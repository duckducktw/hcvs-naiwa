"""量測站上 API（或任何 URL）的耗時 / 大小 / CDN 快取狀態 —— 不要再用 curl 手動拼。

用法：
    python3 scripts/probe_api.py                      # 打線上 /api/nindex?uid=<消息公佈欄>
    python3 scripts/probe_api.py http://127.0.0.1:8787 # 打本機（dev.mjs 起的站）
    python3 scripts/probe_api.py https://hcvs.gdtw.qzz.io /api/nindex?uid=WID_... /api/ct?op=terms
    python3 scripts/probe_api.py <base> <path> -n 3 -s 1.5   # 重複 3 次、間隔 1.5 秒看 CDN 有沒有 HIT

每個 URL 會打兩次：第二次是看 CDN／實例快取是否生效（age 應該變大、x-vercel-cache 應該 HIT）。
"""
import sys, time, gzip, urllib.request

MAIN_UID = 'WID_0_2_9cde0cbcd39f55a57cb0d83c8a664cfd68a38895'  # 消息公佈欄（7065 則）
DEFAULT = [f'/api/nindex?uid={MAIN_UID}']


def hit(url, nbytes=True):
    req = urllib.request.Request(url, headers={
        'accept-encoding': 'gzip',
        'user-agent': 'hcvs-probe/1.0',
    })
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as r:
        raw = r.read()
        dt = time.time() - t0
        h = {k.lower(): v for k, v in r.headers.items()}
        code = r.status
    body = raw
    if h.get('content-encoding') == 'gzip':
        try:
            body = gzip.decompress(raw)
        except Exception:
            pass
    return dict(url=url, code=code, sec=dt, wire=len(raw), body=len(body), h=h)


def main(argv):
    n, gap = 2, 1.0
    args = []
    it = iter(range(len(argv)))
    skip = set()
    for i in it:
        a = argv[i]
        if a == '-n':
            n = int(argv[i + 1]); skip.add(i + 1)
        elif a == '-s':
            gap = float(argv[i + 1]); skip.add(i + 1)
    args = [a for i, a in enumerate(argv) if i not in skip and a not in ('-n', '-s')]

    base = 'https://hcvs.gdtw.qzz.io'
    paths = list(DEFAULT)
    if args:
        if args[0].startswith('http'):
            base = args.pop(0)
        if args:
            paths = args

    print(f'base={base}  次數={n}')
    for p in paths:
        url = p if p.startswith('http') else base + p
        print(f'\n== {url}')
        for i in range(n):
            try:
                r = hit(url)
            except Exception as e:
                print(f'  #{i+1} FAIL {type(e).__name__}: {e}')
                break
            h = r['h']
            print(f"  #{i+1} {r['sec']:.2f}s  wire={r['wire']/1024:.0f}KB  body={r['body']/1024:.0f}KB"
                  f"  age={h.get('age','-')}  cache={h.get('x-vercel-cache','-')}"
                  f"  cc={h.get('cache-control','-')}")
            if i == 0 and r['code'] != 200:
                print(f'  HTTP {r["code"]} — 後面不用測了')
                break
            if i + 1 < n:
                time.sleep(gap)


if __name__ == '__main__':
    main(sys.argv[1:])
