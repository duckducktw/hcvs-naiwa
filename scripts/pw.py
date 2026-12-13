"""Playwright 啟動器：本機 ms-playwright 版本常對不上（bundled chromium 不存在），
一律優先用系統 Chrome（channel='chrome'），真的沒有才退回 bundled。
用法：
    from pw import launch, page
    with sync_playwright() as p:
        b = launch(p)                     # 或 launch(p, headless=False)
        pg = page(b, {'width': 1440, 'height': 900})
        # err hook：pg.on(...) 自己掛；collect(pg) 回傳 errs list
"""
import sys


def launch(p, **kw):
    """回傳 browser。先試系統 Chrome，失敗才用 bundled chromium。"""
    kw.setdefault('headless', True)
    try:
        return p.chromium.launch(channel='chrome', **kw)
    except Exception:
        try:
            return p.chromium.launch(**kw)
        except Exception as e:
            sys.exit(f'[pw] 找不到可用瀏覽器（chrome / bundled 都失敗）：{e}')


def page(b, viewport=None, errs=None):
    """開一個分頁並掛好錯誤收集；errs 傳 list 就會被填入 pageerror/console error/HTTP>=400。"""
    pg = b.new_page(viewport=viewport or {'width': 1440, 'height': 900})
    # 站上沒有 favicon.ico → 每次開頁都噴一個 404 console error，蓋掉真正的錯誤
    pg.route('**/favicon.ico', lambda r: r.fulfill(status=204, body=b''))
    if errs is not None:
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
        pg.on('response', lambda r: errs.append(f'HTTP {r.status} {r.url}') if r.status >= 400 else None)
    return pg
