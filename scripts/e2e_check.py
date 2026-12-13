"""通用頁面斷言（取代每次手打 playwright heredoc）。

用法：
    python3 scripts/e2e_check.py <url> [規格 ...] [--gate '#agree'] [--wait '#nbody tr td.d']
                                 [--shot /tmp/x.png] [--width 1440]

規格：
    '選擇器'                 → 印出該元素 inner_text（前 120 字）
    '選擇器::預期子字串'      → 讀 inner_text，含預期字串才算 PASS
    '選擇器::~正則'          → 不含此字串才算 PASS（抓殘留舊文案）

例：
    python3 scripts/e2e_check.py http://127.0.0.1:8787 '#st-age::34' '--wait=#nbody tr td.d'
    python3 scripts/e2e_check.py https://cphs.gdtw.qzz.io '#st-age::35' '.stat small::~三十年'

離開碼：全部 PASS=0，任一 FAIL=1，頁面起不來=2。會順便印 pageerror / console error / HTTP>=400。
"""
import sys, time
from playwright.sync_api import sync_playwright
from pw import launch, page


def parse(argv):
    base, specs, opt = None, [], {'gate': '#agree', 'wait': None, 'shot': None, 'width': 1440}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a.startswith('--'):
            k, _, v = a[2:].partition('=')
            if k not in opt:
                sys.exit(f'[e2e_check] 未知參數 --{k}')
            opt[k] = int(v) if k == 'width' else v
        elif base is None:
            base = a
        else:
            specs.append(a)
        i += 1
    if not base:
        sys.exit(__doc__)
    return base, specs, opt


BASE, SPECS, OPT = parse(sys.argv[1:])

with sync_playwright() as p:
    b = launch(p)
    errs = []
    pg = page(b, {'width': OPT['width'], 'height': 900}, errs)
    pg.goto(BASE.rstrip('/') + '/?t=' + str(int(time.time())), wait_until='load')
    g = OPT['gate']
    if g and pg.locator(g).count() and pg.locator(g).is_visible():
        pg.click(g)
    if OPT['wait']:
        try:
            pg.wait_for_selector(OPT['wait'], timeout=40000)
        except Exception:
            print(f'FAIL 等不到 {OPT["wait"]}（站掛了／dev server 沒重啟／gate 沒點到）')
            b.close()
            raise SystemExit(2)
    pg.wait_for_timeout(600)

    fails = 0
    for spec in SPECS:
        sel, sep, exp = spec.partition('::')
        try:
            txt = pg.inner_text(sel).strip().replace('\n', ' ')
        except Exception as e:
            print(f'FAIL {sel} → 讀不到元素：{str(e).splitlines()[0][:90]}')
            fails += 1
            continue
        shown = txt[:120]
        if not sep:
            print(f'INFO {sel} → {shown}')
        elif exp.startswith('~'):
            if exp[1:] in txt:
                print(f'FAIL {sel} → 仍有殘留「{exp[1:]}」：{shown}')
                fails += 1
            else:
                print(f'PASS {sel} → 無殘留「{exp[1:]}」')
        elif exp in txt:
            print(f'PASS {sel} → {shown}')
        else:
            print(f'FAIL {sel} → 期望含「{exp}」，實際：{shown}')
            fails += 1

    if OPT['shot']:
        pg.screenshot(path=OPT['shot'])
        print(f'SHOT {OPT["shot"]}')
    print('errors:', errs[:5] if errs else 'none')
    b.close()
    raise SystemExit(1 if fails else 0)
