'''Play the Green Basket demo end to end through the real MCP endpoint, asserting each step.

    GB_API_URL=http://127.0.0.1:5000 GB_MCP_URL=http://127.0.0.1:8811/mcp python demo.py

The agent here is scripted so the run is repeatable; an LLM client such as Claude would make the
same tool calls. Needs the backend (seeded) and server.py running.
'''
import asyncio
import json
import os
import uuid

import base64

import httpx2
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

API=os.environ.get('GB_API_URL','http://127.0.0.1:5000')
MCP_URL=os.environ.get('GB_MCP_URL','http://127.0.0.1:8811/mcp')

def say(step,text):
    print(f'\n[{step}] {text}')

def payload(result):
    '''A tool result as a dict. A failed call arrives as "Error executing tool X: {json}", which
    is wrapped here as {"error": <the API's error>} so a caller can read the error code.'''
    if getattr(result,'structured_content',None):
        return result.structured_content
    text=result.content[0].text
    if result.is_error:
        start=text.find('{')
        return json.loads(text[start:]) if start!=-1 else {'error':{'code':'tool_error','message':text}}
    return json.loads(text)

def b64(text):
    return base64.urlsafe_b64decode(text+'='*(-len(text)%4))

def verify_offline(payload,signature,jwks):
    '''What a bank or auditor does: check the signature with the published key only.'''
    key=next(k for k in jwks['keys'] if k['kid']==signature['kid'])
    canonical=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
    try:
        Ed25519PublicKey.from_public_bytes(b64(key['x'])).verify(b64(signature['value']),canonical)
        return True
    except Exception:
        return False

shown_links=[]

async def on_elicit(context,params):
    '''A client that supports URL elicitation shows the person the link; here it is recorded and accepted.'''
    from mcp import types
    shown_links.append(params.url)
    return types.ElicitResult(action='accept')

async def agent_call(client,name,**arguments):
    result=await client.call_tool(name,arguments)
    return result.is_error,payload(result)

async def main():
    person=httpx2.Client(base_url=API,timeout=20)
    signin=person.post('/user/customer/signin',json={'email':'asha@greenbasket.local','password':'demo123'}).json()
    human={'Authentication-Token':signin['token']}
    # Start from a known state: a funded wallet, an empty cart.
    balance=person.get('/me/wallet',headers=human).json()['balance_inr']
    if balance<2000:
        person.post('/me/wallet/topup',headers=human,json={'amount_inr':2000-balance})

    say('person','creates a delegation for GroceryBot: cap 500 per order, 600 in total, memory, no order history access')
    delegation=person.post('/me/delegations',headers=human,json={
        'agent_name':'GroceryBot','scopes':['catalog:read','cart:read','cart:write','order:place','memory:read','memory:write'],
        'per_order_cap_inr':500,'total_cap_inr':600,'expires_in_hours':2}).json()
    token=delegation['token']
    jwks=httpx2.get(f'{API}/.well-known/jwks.json').json()
    intent=delegation['intent_mandate']
    assert verify_offline(intent['mandate'],intent['signature'],jwks)
    say('person',f'got a signed intent mandate {intent["mandate"]["mandate_id"]}, verified with the public key alone')

    http=httpx2.AsyncClient(headers={'x-api-key':token},timeout=30)   # the header Claude's connector can send
    async with Client(streamable_http_client(MCP_URL,http_client=http),elicitation_callback=on_elicit) as agent:
        tools=[t.name for t in (await agent.list_tools()).tools]
        say('agent',f'connected, {len(tools)} tools: {", ".join(tools)}')

        _,me=await agent_call(agent,'get_budget')
        say('agent',f'acting for {me["acting_for"]}, may still spend {me["remaining_inr"]} INR (cap {me["per_order_cap_inr"]} per order)')

        _,saved=await agent_call(agent,'save_preference',key='diet',value='vegetarian')
        _,prefs=await agent_call(agent,'get_preferences')
        assert prefs['entries'][0]['written_by']=='GroceryBot'
        say('agent',f'remembered diet={saved["value"]}; the person can see and delete it')

        _,found=await agent_call(agent,'search_products',q='tomato')
        tomato=found['products'][0]
        _,found=await agent_call(agent,'search_products',q='milk')
        milk=found['products'][0]
        say('agent',f'found {tomato["name"]} at {tomato["price_inr"]} and {milk["name"]} at {milk["price_inr"]}')

        await agent_call(agent,'add_to_cart',product_id=tomato['id'],quantity=3)
        _,cart=await agent_call(agent,'add_to_cart',product_id=milk['id'],quantity=2)
        say('agent',f'cart total {cart["total_inr"]} INR')

        key=str(uuid.uuid4())
        _,done=await agent_call(agent,'checkout',idempotency_key=key)
        assert done['status']=='completed',done
        say('agent',f'checkout ok, receipt {done["receipt"]["receipt_id"]}, total {done["receipt"]["total_paise"]/100} INR')

        _,again=await agent_call(agent,'checkout',idempotency_key=key)
        assert again['replayed'] is True and again['receipt']['receipt_id']==done['receipt']['receipt_id']
        say('agent','retried the same checkout: same receipt, replayed=true, not charged twice')

        assert verify_offline(done['receipt'],done['signature'],jwks)
        assert not verify_offline(dict(done['receipt'],total_paise=1),done['signature'],jwks)
        cited=done['receipt']['authorized_by']['mandate_id']
        _,mandate=await agent_call(agent,'get_mandate',mandate_id=cited)
        assert cited==intent['mandate']['mandate_id'] and verify_offline(mandate['mandate'],mandate['signature'],jwks)
        say('guard',f'receipt verified offline (Ed25519); it cites mandate {cited}; a tampered copy fails')

        _,receipt=await agent_call(agent,'verify_receipt',receipt_id=done['receipt']['receipt_id'])
        say('agent','verify_receipt needs order:read, which was not granted' if 'error' in receipt else 'receipt verified')
        assert 'error' in receipt and receipt['error']['code']=='insufficient_scope'
        say('guard',f'denied as expected: {receipt["error"]["message"]}')

        await agent_call(agent,'add_to_cart',product_id=tomato['id'],quantity=10)   # 400 INR, only ~ 0 left of the total cap
        _,asked=await agent_call(agent,'checkout',idempotency_key=str(uuid.uuid4()))
        assert asked['status']=='approval_required',asked
        assert asked['approval_url'].endswith(asked['approval_id'])
        say('guard',f'{asked["amount_inr"]} INR is over the limit ({asked["reason"]}): nothing spent')
        assert asked['person_was_shown_link'] is True and shown_links==[asked['approval_url']]
        say('client',f'showed the person the approval page directly (URL elicitation): {asked["approval_url"]}')

    approval_id=asked['approval_id']
    pending=person.get('/me/approvals',headers=human).json()['approvals'][0]
    assert pending['id']==approval_id and pending['status']=='pending'
    say('person',f'sees the request from {pending["agent"]}: {pending["amount_inr"]} INR for {", ".join(i["name"] for i in pending["items"])}')
    approved=person.post(f'/me/approvals/{approval_id}/approve',headers=human).json()
    assert approved['status']=='approved'
    say('person','approves it')

    async with Client(streamable_http_client(MCP_URL,http_client=http)) as agent:
        _,status=await agent_call(agent,'check_approval',approval_id=approval_id)
        assert status['status']=='approved'
        approved_receipt=status['receipt']['receipt']
        assert approved_receipt['authorized_by']['kind']=='cart'
        _,cart_mandate=await agent_call(agent,'get_mandate',mandate_id=approved_receipt['authorized_by']['mandate_id'])
        assert cart_mandate['mandate']['amount_paise']==approved_receipt['total_paise']
        say('agent',f'check_approval: approved, receipt {approved_receipt["receipt_id"]} cites the signed cart mandate the person gave')

    revoked=person.post(f'/me/delegations/{delegation["id"]}/revoke',headers=human).json()
    say('person',f'revokes GroceryBot ({revoked["status"]})')
    try:
        async with Client(streamable_http_client(MCP_URL,http_client=http)) as agent:
            await agent_call(agent,'get_budget')
        raise AssertionError('a revoked agent was still served')
    except AssertionError:
        raise
    except Exception as exc:
        say('guard',f'revoked agent is refused ({exc.__class__.__name__})')

    events=person.get('/me/audit',headers=human,params={'delegation_id':delegation['id']}).json()['events']
    say('person',f'audit log has {len(events)} events for this agent:')
    for event in reversed(events):
        amount=f' {event["amount_inr"]} INR' if event['amount_inr'] is not None else ''
        print(f'    {event["time"][11:19]}  {event["actor"]:5} {event["action"]:18} {event["outcome"]}{amount}')
    print('\ndemo finished: every guard held')

asyncio.run(main())
