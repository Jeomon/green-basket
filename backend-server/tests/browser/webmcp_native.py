'''Drive the WebMCP tools in Chrome. A stand-in for document.modelContext records registrations the way
the draft spec describes (registerTool(tool, {signal}); aborting the signal unregisters), and the test
plays the browser's agent by calling the registered tools' execute().'''
import re, sys, uuid
import httpx
from playwright.sync_api import sync_playwright, expect

WEB='http://127.0.0.1:8081'
API='http://127.0.0.1:5056'
results=[]

def check(name, fn):
    try: fn(); results.append((name, True, ''))
    except Exception as exc: results.append((name, False, str(exc).splitlines()[0][:220]))

NATIVE_HELPERS='''
window.__names = async () => (await document.modelContext.getTools()).map(t => t.name).sort();
window.__tool = async (name) => (await document.modelContext.getTools()).find(t => t.name === name);
window.runTool = async (name, input) => {
  const tool = await window.__tool(name);
  if (!tool) return { missing: name };
  try {
    const out = await document.modelContext.executeTool(tool, input || {});
    try { return { ok: JSON.parse(out) } } catch { return { ok: out } }
  } catch (e) { try { return { error: JSON.parse(e.message) } } catch { return { error: { message: String(e.message||e) } } } }
};
'''

api=httpx.Client(base_url=API, timeout=20)
human={'Authentication-Token':api.post('/user/customer/signin',json={'email':'asha@greenbasket.local','password':'demo123'}).json()['token']}
def balance(): return api.get('/me/wallet',headers=human).json()['balance_inr']
def delegations(): return api.get('/me/delegations',headers=human).json()['delegations']

with sync_playwright() as p:
    browser=p.chromium.launch(channel='chrome', headless=False, args=['--enable-features=WebMCP,WebMCPTesting','--enable-experimental-web-platform-features'])

    # Without WebMCP: the section explains, nothing is registered.
    plainb=p.chromium.launch(channel='chrome', headless=True)
    plain=plainb.new_page()
    def unsupported():
        plain.goto(f'{WEB}/user/customer/signin')
        plain.fill('#email','asha@greenbasket.local'); plain.fill('#password','demo123'); plain.click('input[type=submit]')
        plain.wait_for_url(lambda u: '/signin' not in u)
        plain.goto(f'{WEB}/user/customer/dashboard/agents')
        expect(plain.locator('#browser-agent')).to_contain_text('does not offer WebMCP', timeout=8000)
    check('Browser without WebMCP: the section says so and offers no switch', unsupported)
    plain.close(); plainb.close()

    context=browser.new_context(viewport={'width':1280,'height':900})
    context.add_init_script(NATIVE_HELPERS)
    page=context.new_page()
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(f'{WEB}/user/customer/signin')
    page.fill('#email','asha@greenbasket.local'); page.fill('#password','demo123'); page.click('input[type=submit]')
    page.wait_for_url(lambda u: '/signin' not in u)
    page.goto(f'{WEB}/user/customer/dashboard/agents')
    section=page.locator('#browser-agent')

    def nothing_before_switch_on():
        expect(section.get_by_role('button', name='Turn on')).to_be_visible(timeout=8000)
        assert page.evaluate('window.__names().then(n=>n.length)')==0
    check('Before the person switches it on, no tools are registered', nothing_before_switch_on)

    def switch_on():
        page.fill('#ba-order','200'); page.fill('#ba-total','400')
        section.get_by_role('button', name='Turn on').click()
        expect(section).to_contain_text('8 tools offered', timeout=6000)
        names=page.evaluate('window.__names()')
        assert names==sorted(['get_budget','search_products','view_cart','add_to_cart','remove_from_cart','checkout','check_approval','get_preferences']), names
        ann=page.evaluate('Promise.all([window.__tool("search_products"),window.__tool("checkout")]).then(([a,b])=>({s:a.annotations,c:b.annotations}))')
        assert ann['s']['untrustedContentHint'] and ann['c']['consequentialHint'], ann
        mine=[d for d in delegations() if d['agent_name']=='Browser agent (this tab)']
        assert len(mine)==1 and mine[0]['per_order_cap_inr']==200 and mine[0]['status']=='active', mine
    check('Turn on: 8 tools registered with hints, backed by its own capped delegation', switch_on)
    page.screenshot(path='/tmp/gb-e2e/webmcp-on.png', full_page=True)

    def uses_own_limits_not_the_persons_login():
        me=page.evaluate('runTool("get_budget")')['ok']
        assert me['agent_name']=='Browser agent (this tab)' and me['per_order_cap_inr']==200, me
    check('Tools act as the browser agent with its own limits, not as the person', uses_own_limits_not_the_persons_login)

    found={}
    def shop_and_basket_updates():
        found['tomato']=page.evaluate('runTool("search_products",{q:"tomato"})')['ok']['products'][0]
        found['milk']=page.evaluate('runTool("search_products",{q:"milk"})')['ok']['products'][0]
        page.evaluate('runTool("add_to_cart",{product_id:%r,quantity:1.5})' % found['tomato']['id'])
        cart=page.evaluate('runTool("add_to_cart",{product_id:%r,quantity:2})' % found['milk']['id'])['ok']
        assert cart['total_inr']==172, cart
        badge=page.locator('nav, header').get_by_text(re.compile(r'^2$')).first
        expect(badge).to_be_visible(timeout=5000)
    check('Agent fills the basket (1.5 Kg tomatoes, 2 L milk) and the basket badge on screen updates', shop_and_basket_updates)
    page.screenshot(path='/tmp/gb-e2e/webmcp-basket.png')

    def pays_within_limit():
        start=balance()
        result=page.evaluate('runTool("checkout",{idempotency_key:%r})' % str(uuid.uuid4()))['ok']
        assert result['status']=='completed' and result['receipt']['authorized_by']['kind']=='intent', result
        assert balance()==start-172
    check('Checkout within its limit pays and returns a signed receipt', pays_within_limit)

    approval={}
    def over_limit_waits_for_person():
        start=balance()
        page.evaluate('runTool("add_to_cart",{product_id:%r,quantity:7.5})' % found['tomato']['id'])   # 300 > 200
        result=page.evaluate('runTool("checkout",{idempotency_key:%r})' % str(uuid.uuid4()))['ok']
        assert result['status']=='approval_required' and balance()==start, result
        approval.update(result)
        expect(page.get_by_text(re.compile('Your browser agent wants to spend'))).to_be_visible(timeout=4000)
    check('Over its limit: nothing spent, the page tells the person to approve', over_limit_waits_for_person)

    def cannot_approve_itself():
        r=page.evaluate('async (id)=>{const s=JSON.parse(sessionStorage.getItem("webmcp_agent")); '
                        'const res=await fetch("%s/me/approvals/"+id+"/approve",{method:"POST",headers:{"Authorization":"Bearer "+s.token,"Authentication-Token":s.token}}); return res.status}' % API,
                        approval['approval_id'])
        assert r in (401,403), r
        assert page.evaluate('runTool("check_approval",{approval_id:%r})' % approval['approval_id'])['ok']['status']=='pending'
    check('The in-page agent\'s token cannot approve its own purchase', cannot_approve_itself)

    def person_approves():
        page.goto(f'{WEB}/user/customer/dashboard/agents')
        page.locator(f'#approval-{approval["approval_id"]}').get_by_role('button', name='Approve and pay').click()
        expect(page.locator(f'#approval-{approval["approval_id"]}')).to_have_count(0, timeout=6000)
        status=page.evaluate('runTool("check_approval",{approval_id:%r})' % approval['approval_id'])['ok']
        assert status['status']=='approved', status
    check('Person approves on the page; the agent sees it approved (tools survive a reload)', person_approves)

    def turn_off():
        section.get_by_role('button', name='Turn off').click()
        expect(section.get_by_role('button', name='Turn on')).to_be_visible(timeout=6000)
        assert page.evaluate('window.__names().then(n=>n.length)')==0
        mine=[d for d in delegations() if d['agent_name']=='Browser agent (this tab)']
        assert mine[0]['status']=='revoked', mine
    check('Turn off: tools unregistered and its access revoked', turn_off)

    def revoke_from_list_unregisters():
        page.fill('#ba-order','200'); page.fill('#ba-total','400')
        section.get_by_role('button', name='Turn on').click()
        expect(section).to_contain_text('8 tools offered', timeout=6000)
        new=[d for d in delegations() if d['agent_name']=='Browser agent (this tab)' and d['status']=='active'][0]
        api.post(f"/me/delegations/{new['id']}/revoke",headers=human)   # revoked elsewhere (another tab, the list)
        expect(section.get_by_role('button', name='Turn on')).to_be_visible(timeout=8000)
        assert page.evaluate('window.__names().then(n=>n.length)')==0
    check('Revoked elsewhere: the page notices within one refresh and removes the tools', revoke_from_list_unregisters)

    def signout_revokes():
        page.fill('#ba-order','200'); page.fill('#ba-total','400')
        section.get_by_role('button', name='Turn on').click()
        expect(section).to_contain_text('8 tools offered', timeout=6000)
        page.goto(f'{WEB}/user/customer/signout')
        page.wait_for_timeout(1500)
        active=[d for d in delegations() if d['agent_name']=='Browser agent (this tab)' and d['status']=='active']
        assert not active, active
        assert page.evaluate('window.__names().then(n=>n.length)')==0
    check('Sign out revokes the browser agent and removes its tools', signout_revokes)

    def no_js_errors(): assert not errors, errors[:2]
    check('No JavaScript errors', no_js_errors)
    browser.close()

for name, ok, why in results:
    print(f'  {"PASS" if ok else "FAIL"}  {name}' + (f'\n        {why}' if why else ''))
print(f'\n  {sum(ok for _,ok,_ in results)}/{len(results)} passed')
sys.exit(0 if all(ok for _,ok,_ in results) else 1)
