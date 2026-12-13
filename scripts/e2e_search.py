import sys, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8787'

def search(pg, kw, tab=None):
    if tab is not None:
        pg.click(f'#ntabs button[data-i="{tab}"]')
        pg.wait_for_timeout(600)
    pg.fill('#nkw', '')
    pg.locator('#nkw').focus()
    pg.fill('#nkw', kw)
    t0 = time.time()
    pg.locator('#nf button[type=submit], #nf button').first.click()
    pg.wait_for_function(
        "(()=>{const g=document.querySelector('#npager').textContent;const b=document.querySelector('#nbody').textContent;return /模糊比對/.test(g)||/查無此人|被奶龍吃掉/.test(b)})()",
        timeout=60000)
    dt = time.time() - t0
    rows = pg.locator('#nbody tr td.d').count()
    note = pg.inner_text('#npager') if pg.locator('#npager').inner_text().strip() else pg.inner_text('#nbody')
    return dt, rows, note.replace('\n', ' ')[:90]

with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome')
    pg = b.new_page(viewport={'width': 1440, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    pg.on('response', lambda r: errs.append(f'HTTP {r.status} {r.url}') if r.status >= 400 else None)
    pg.goto(BASE + '/?t=' + str(int(time.time())), wait_until='load')
    pg.click('#agree')
    pg.wait_for_selector('#nbody tr td.d', timeout=30000)

    for kw in ['運動會', '獎學金', '段考']:
        dt, rows, note = search(pg, kw)
        print(f'[tab0] {kw}: {dt:.2f}s rows={rows} | {note}')

    dt, rows, note = search(pg, '營隊', tab=1)
    print(f'[tab1] 營隊: {dt:.2f}s rows={rows} | {note}')

    dt, rows, note = search(pg, '段考', tab=0)
    print(f'[tab0 再查] 段考: {dt:.2f}s rows={rows} | {note}')

    # 清空關鍵字回到正常列表
    pg.locator('#nkw').focus(); pg.fill('#nkw', '')
    pg.wait_for_timeout(1200)
    print('清空後列表列數', pg.locator('#nbody tr td.d').count())
    print('errors:', errs[:5] if errs else 'none')
    b.close()
