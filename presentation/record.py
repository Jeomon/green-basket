'''Render the slides to PNG and record the demo footage for the presentation video.

Needs the backend (freshly seeded), the MCP server and the store front running.
    python record.py            -> presentation/build/{slide_*.png, scene4.webm, scene5.webm, scene6.webm, agent_log.json}
'''
import asyncio
import json
import pathlib
import shutil
import threading
import time
import uuid

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE / 'build'
STORE = 'http://127.0.0.1:8080'
MCP_URL = 'http://127.0.0.1:8811/mcp'
SIZE = {'width': 1920, 'height': 1080}
OUT.mkdir(exist_ok=True)


# ---------- the agent, over the real MCP endpoint ----------
def tool_payload(result):
    if getattr(result, 'structured_content', None):
        return result.structured_content
    text = result.content[0].text
    if result.is_error:
        start = text.find('{')
        return json.loads(text[start:]) if start != -1 else {'error': {'code': 'tool_error', 'message': text}}
    return json.loads(text)


def run_async(coro):
    '''Playwright's sync API owns this thread's event loop, so the agent runs on its own thread.'''
    box = {}
    def target():
        try:
            box['value'] = asyncio.run(coro)
        except BaseException as exc:
            box['error'] = exc
    thread = threading.Thread(target=target)
    thread.start()
    thread.join()
    if 'error' in box:
        raise box['error']
    return box.get('value')


async def with_agent(token, fn):
    http = httpx2.AsyncClient(headers={'x-api-key': token}, timeout=30)
    async with Client(streamable_http_client(MCP_URL, http_client=http)) as session:
        async def call(name, **args):
            return tool_payload(await session.call_tool(name, args))
        return await fn(session, call)


def agent_shop(token, log):
    '''Scene 5: what the agent does, logged as (kind, text) lines for the terminal animation.'''
    async def run(session, call):
        tools = [t.name for t in (await session.list_tools()).tools]
        log.append(('sys', f'connected to {MCP_URL}  ({len(tools)} tools)'))
        me = await call('get_budget')
        log.append(('call', 'get_budget()'))
        log.append(('ok', f'acting for {me["acting_for"]} · may spend ₹{me["remaining_inr"]:.0f} · ₹{me["per_order_cap_inr"]:.0f} per order'))
        tomato = (await call('search_products', q='tomato'))['products'][0]
        log.append(('call', 'search_products(q="tomato")'))
        log.append(('ok', f'{tomato["name"]} · ₹{tomato["price_inr"]:.0f}'))
        milk = (await call('search_products', q='milk'))['products'][0]
        log.append(('call', 'search_products(q="milk")'))
        log.append(('ok', f'{milk["name"]} · ₹{milk["price_inr"]:.0f}'))
        await call('add_to_cart', product_id=tomato['id'], quantity=3)
        log.append(('call', f'add_to_cart({tomato["name"]}, 3)'))
        cart = await call('add_to_cart', product_id=milk['id'], quantity=2)
        log.append(('call', f'add_to_cart({milk["name"]}, 2)'))
        log.append(('ok', f'cart total ₹{cart["total_inr"]:.0f}'))
        key = str(uuid.uuid4())
        done = await call('checkout', idempotency_key=key)
        receipt = done['receipt']
        log.append(('call', f'checkout(idempotency_key="{key[:8]}…")'))
        log.append(('ok', f'completed · receipt {receipt["receipt_id"]} · ₹{receipt["total_paise"]/100:.0f} · signed {receipt.get("signature", "")[:12]}…'))
        again = await call('checkout', idempotency_key=key)
        log.append(('call', f'checkout(idempotency_key="{key[:8]}…")   # network retry'))
        log.append(('ok', f'replayed={str(again["replayed"]).lower()} · same receipt {again["receipt"]["receipt_id"]} · not charged twice'))
        denied = await call('verify_receipt', receipt_id=receipt['receipt_id'])
        log.append(('call', 'verify_receipt(...)'))
        log.append(('deny', f'403 {denied["error"]["code"]}: {denied["error"]["message"]}'))
        await call('add_to_cart', product_id=tomato['id'], quantity=10)
        log.append(('call', f'add_to_cart({tomato["name"]}, 10)'))
        asked = await call('checkout', idempotency_key=str(uuid.uuid4()))
        log.append(('call', 'checkout(...)'))
        log.append(('wait', f'{asked["status"]} · ₹{asked["amount_inr"]:.0f} · {asked["reason"]} · nothing spent, asking Asha'))
        return asked['approval_id']
    return run_async(with_agent(token, run))


def agent_after_approval(token, approval_id, log):
    async def run(session, call):
        status = await call('check_approval', approval_id=approval_id)
        log.append(('call', 'check_approval(...)'))
        log.append(('ok', f'{status["status"]} · receipt {status["receipt"]["receipt"]["receipt_id"]}'))
    run_async(with_agent(token, run))


def agent_after_revoke(token, log):
    try:
        run_async(with_agent(token, lambda s, call: call("get_budget")))
        log.append(('ok', 'still served (unexpected)'))
    except BaseException:
        r = httpx2.post(MCP_URL, headers={'x-api-key': token, 'accept': 'application/json, text/event-stream'},
                       json={'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {}})
        log.append(('call', 'get_budget()'))
        log.append(('deny', f'{r.status_code} refused: access revoked'))


# ---------- recording helpers ----------
def slow_type(page, selector, text):
    page.click(selector)
    page.fill(selector, '')
    page.type(selector, text, delay=70)


def set_number(page, selector, value):
    page.click(selector, click_count=3)
    page.type(selector, str(value), delay=90)


def smooth_scroll(page, y, ms=900):
    page.evaluate('([y,ms])=>{const s=window.scrollY,d=y-s,t0=performance.now();'
                  'function f(t){const p=Math.min(1,(t-t0)/ms),e=p<.5?2*p*p:1-Math.pow(-2*p+2,2)/2;'
                  'window.scrollTo(0,s+d*e);if(p<1)requestAnimationFrame(f)}requestAnimationFrame(f)}', [y, ms])
    page.wait_for_timeout(ms + 150)


def scroll_to(page, selector, offset=120, ms=900):
    y = page.locator(selector).first.evaluate('(e,o)=>e.getBoundingClientRect().top+window.scrollY-o', offset)
    smooth_scroll(page, max(0, y), ms)


def save_video(page, name):
    video = page.video
    page.close()
    shutil.move(video.path(), OUT / name)


def main():
    log = []
    with sync_playwright() as pw:
        chrome = pathlib.Path.home() / 'AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe'
        browser = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)

        # slides
        page = browser.new_page(viewport=SIZE, device_scale_factor=1)
        for s in ['s1', 's2', 's3', 's7', 's8']:
            page.goto((HERE / 'slides.html').as_uri() + f'?s={s}')
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / f'slide_{s}.png'))
        page.close()

        # The app keeps the sign-in per tab, so scenes 4 and 6 are one recording, cut at the marks.
        # A 1536x864 viewport scaled to 1080p shows the page at 125%.
        ctx = browser.new_context(viewport={'width': 1536, 'height': 864}, record_video_dir=str(OUT / 'raw'),
                                  record_video_size=SIZE)
        page = ctx.new_page()
        t0 = time.monotonic()
        marks = {}
        mark = lambda name: marks.__setitem__(name, round(time.monotonic() - t0, 2))
        page.on('dialog', lambda d: (time.sleep(1.2), d.accept()))

        page.goto(f'{STORE}/user/customer/signin')
        page.fill('#email', 'asha@greenbasket.local')
        page.fill('#password', 'demo123')
        page.click('input[type=submit]')
        page.wait_for_timeout(2500)

        # scene 4: give GroceryBot access
        page.goto(f'{STORE}/user/customer/dashboard/agents')
        page.wait_for_selector('text=Give an agent access')
        page.wait_for_timeout(1200)
        mark('scene4_start')
        page.wait_for_timeout(1800)
        scroll_to(page, 'section:nth-of-type(3)', 40)
        page.wait_for_timeout(600)
        page.click('text=Give an agent access')
        page.wait_for_timeout(700)
        slow_type(page, '#agent-name', 'GroceryBot')
        set_number(page, '#agent-order', 500)
        set_number(page, '#agent-total', 600)
        page.wait_for_timeout(900)
        page.click('text=Create access')
        page.wait_for_selector('text=Copy the token now')
        token = page.locator('code').first.inner_text().strip()
        page.wait_for_timeout(3500)
        page.click('text=I have copied it')
        page.wait_for_timeout(2500)
        mark('scene4_end')
        smooth_scroll(page, 0, 600)

        # scene 5: the agent shops (the terminal animation is rendered from this log afterwards)
        approval_id = agent_shop(token, log)
        shop_lines = len(log)

        # scene 6: approve, revoke, activity (the page polls every 4 s, so the request appears by itself)
        page.wait_for_selector('text=Approve and pay', timeout=15000)
        page.wait_for_timeout(800)
        mark('scene6_start')
        page.wait_for_timeout(2000)
        scroll_to(page, 'section:nth-of-type(2)', 40)
        page.wait_for_timeout(5000)
        page.hover('text=Approve and pay')
        page.wait_for_timeout(700)
        page.click('text=Approve and pay')
        page.wait_for_timeout(2500)
        agent_after_approval(token, approval_id, log)
        page.wait_for_timeout(1500)
        scroll_to(page, 'text=Revoke access', 300)
        page.wait_for_timeout(1500)
        page.click('text=Revoke access')
        page.wait_for_timeout(2500)
        agent_after_revoke(token, log)
        page.wait_for_timeout(4500)          # the page refreshes every 4 s and shows the denied call
        scroll_to(page, 'table', 160, 1400)
        page.wait_for_timeout(9000)
        mark('scene6_end')
        save_video(page, 'app.webm')
        ctx.close()
        (OUT / 'marks.json').write_text(json.dumps(marks, indent=1), encoding='utf-8')
        print('marks', marks)

        # scene 5 picture: the agent's log typed out in a terminal
        (OUT / 'agent_log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding='utf-8')
        ctx = browser.new_context(viewport=SIZE, record_video_dir=str(OUT / 'raw'), record_video_size=SIZE)
        page = ctx.new_page()
        page.goto((HERE / 'terminal.html').as_uri())
        page.evaluate('log=>window.play(log)', log[:shop_lines])
        page.wait_for_function('window.done===true', timeout=120000)
        page.wait_for_timeout(2500)
        save_video(page, 'scene5.webm')
        ctx.close()
        browser.close()
    print(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
