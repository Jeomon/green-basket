'''Record the remade video's footage: the store dashboard and the Claude chat, in one run.

Needs a freshly seeded backend, the MCP server, the store front and the chat server (chat/server.py, with
Claude credentials) running.
    python record2.py   -> build/{slide_*.png, app.webm, chat.webm, marks.json}

Story: Asha gives GroceryBot access (scene 4). In the chat, Claude buys tomatoes and milk (scene 5), then
asks for 15 kg of tomatoes and gets "approval required" (scene 6). On her dashboard Asha approves Claude's
request, revokes Claude's access and reads the activity log (scene 7).
'''
import json
import pathlib
import time

import httpx2
from playwright.sync_api import sync_playwright

from record import OUT, SIZE, STORE, save_video, scroll_to, set_number, slow_type, smooth_scroll

HERE = pathlib.Path(__file__).parent
CHAT = 'http://127.0.0.1:8090'
VIEW = {'width': 1536, 'height': 864}          # scaled to 1080p: the page at 125%


def ask(page, text):
    '''Type a message in the chat like a person would, send it, and wait for Claude to finish.'''
    page.click('#input')
    page.type('#input', text, delay=55)
    page.wait_for_timeout(500)
    page.click('#send')
    page.wait_for_function('document.getElementById("send").disabled === true', timeout=10000)
    page.wait_for_function('document.getElementById("send").disabled === false', timeout=180000)


def main():
    with httpx2.Client(timeout=60) as http:      # a fresh delegation for Claude in the fresh database
        http.post(f'{CHAT}/api/reset').raise_for_status()

    with sync_playwright() as pw:
        chrome = pathlib.Path.home() / 'AppData/Local/ms-playwright/chromium-1243/chrome-win64/chrome.exe'
        browser = pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None)

        page = browser.new_page(viewport=SIZE, device_scale_factor=1)
        for s in ['s1', 's2', 's3', 's7', 's8', 's9']:
            page.goto((HERE / 'slides.html').as_uri() + f'?s={s}')
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / f'slide_{s}.png'))
        page.close()

        store_ctx = browser.new_context(viewport=VIEW, record_video_dir=str(OUT / 'raw'), record_video_size=SIZE)
        store = store_ctx.new_page()
        t0 = time.monotonic()
        marks = {}
        mark = lambda name: marks.__setitem__(name, round(time.monotonic() - t0, 2))
        store.on('dialog', lambda d: (time.sleep(1.2), d.accept()))

        store.goto(f'{STORE}/user/customer/signin')
        store.fill('#email', 'asha@greenbasket.local')
        store.fill('#password', 'demo123')
        store.click('input[type=submit]')
        store.wait_for_timeout(2500)

        # scene 4: Asha gives GroceryBot access
        store.goto(f'{STORE}/user/customer/dashboard/agents')
        store.wait_for_selector('text=Give an agent access')
        store.wait_for_timeout(1200)
        mark('scene4_start')
        store.wait_for_timeout(1800)
        scroll_to(store, 'section:nth-of-type(3)', 40)
        store.wait_for_timeout(600)
        store.click('text=Give an agent access')
        store.wait_for_timeout(700)
        slow_type(store, '#agent-name', 'GroceryBot')
        set_number(store, '#agent-order', 500)
        set_number(store, '#agent-total', 600)
        store.wait_for_timeout(900)
        store.click('text=Create access')
        store.wait_for_selector('text=Copy the token now')
        store.wait_for_timeout(3500)
        store.click('text=I have copied it')
        store.wait_for_timeout(2500)
        mark('scene4_end')
        smooth_scroll(store, 0, 600)

        # scenes 5 and 6: Claude in the chat, recorded in its own context (its own clock)
        chat_ctx = browser.new_context(viewport=VIEW, record_video_dir=str(OUT / 'raw'), record_video_size=SIZE)
        chat = chat_ctx.new_page()
        c0 = time.monotonic()
        cmark = lambda name: marks.__setitem__(name, round(time.monotonic() - c0, 2))
        chat.goto(CHAT)
        chat.wait_for_selector('text=Connected over MCP', timeout=30000)
        chat.wait_for_timeout(1500)
        cmark('scene5_start')
        ask(chat, 'Buy 1.5 kg tomatoes and 2 litres of milk')
        chat.wait_for_timeout(2500)
        cmark('scene5_end')
        cmark('scene6_start')
        ask(chat, 'Now get me 15 kg of tomatoes')
        chat.wait_for_timeout(1500)
        chat.hover('a.btn')
        chat.wait_for_timeout(2500)
        cmark('scene6_end')
        save_video(chat, 'chat.webm')
        chat_ctx.close()

        # scene 7: approve Claude's request, revoke Claude, read the activity log
        store.wait_for_selector('text=Approve and pay', timeout=20000)
        store.wait_for_timeout(800)
        mark('scene7_start')
        store.wait_for_timeout(1500)
        scroll_to(store, 'section:nth-of-type(2)', 40)
        store.wait_for_timeout(4000)
        store.hover('text=Approve and pay')
        store.wait_for_timeout(700)
        store.click('text=Approve and pay')
        store.wait_for_timeout(3000)
        card = store.locator('div.card-pad', has_text='Claude (chat)').filter(has=store.locator('text=Revoke access'))
        y = card.first.evaluate('e=>e.getBoundingClientRect().top+window.scrollY-200')
        smooth_scroll(store, max(0, y))
        store.wait_for_timeout(1500)
        card.first.locator('text=Revoke access').click()
        store.wait_for_timeout(2500)
        httpx2.get(f'{CHAT}/api/status', timeout=30)     # Claude's next call, with the revoked token: refused
        store.wait_for_timeout(4500)                   # the page refreshes every 4 s and shows the denied call
        scroll_to(store, 'table', 160, 1400)
        store.wait_for_timeout(9000)
        mark('scene7_end')
        save_video(store, 'app.webm')
        store_ctx.close()
        browser.close()

    (OUT / 'marks.json').write_text(json.dumps(marks, indent=1), encoding='utf-8')
    print('marks', marks)


if __name__ == '__main__':
    main()
