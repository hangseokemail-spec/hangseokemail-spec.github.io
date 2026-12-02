"""새 원천 수집기 공통 (새 판 3번, 2026-12-02) — HTTP·상태 기록·종목 키.

수집기(feed_sec·feed_macro·feed_industry·feed_reports)는 값을 ledger 장부에만 쓰고,
허브에는 상태 요약 core/data/feeds/status.json 한 장만 남긴다(값은 서버에만 — 리포트·화면 긁기 값 보호).
"""
import datetime as dt
import json
import os
import ssl
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
BROWSER = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def now():
    return dt.datetime.now(KST)


def _ctx():
    ca = os.environ.get('SSL_CERT_FILE') or next((p for p in ('/root/.ccr/ca-bundle.crt',) if os.path.exists(p)), None)
    return ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()


def get(url, headers=None, tries=3, timeout=40, raw=False):
    """본문(bytes 또는 JSON). 429·5xx는 쉬었다 다시, 4xx는 바로 실패."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=dict({'User-Agent': BROWSER, 'Accept-Encoding': 'identity'}, **(headers or {})))
            with urllib.request.urlopen(req, timeout=timeout, context=_ctx()) as r:
                b = r.read()
            return b if raw else json.loads(b.decode('utf-8-sig'))
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code not in (429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, OSError, ValueError) as e:
            last = type(e).__name__
        time.sleep(2 * (i + 1))
    raise RuntimeError(f'{last} · {url.split("?")[0]}')


def symbols():
    p = os.path.join(HERE, 'symbols.json')
    return json.load(open(p, encoding='utf-8')).get('symbols', []) if os.path.exists(p) else []


def save_symbols(rows):
    p = os.path.join(HERE, 'symbols.json')
    doc = json.load(open(p, encoding='utf-8'))
    doc['symbols'] = sorted(rows, key=lambda s: s['sym'])
    open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1) + '\n')


def axis_of(sym):
    for s in symbols():
        if s['sym'] == sym:
            return s.get('axis') or []
    return []


def report(feed, ok, **kw):
    """core/data/feeds/status.json의 그 수집기 줄을 바꾼다(값 없이 개수·오류·시각만)."""
    p = os.path.join(HERE, 'feeds', 'status.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    st = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    prev = st.get(feed, {})
    row = dict(kw, at=now().isoformat(timespec='seconds'), ok=ok)
    row['last_ok'] = row['at'] if ok else prev.get('last_ok')
    row['fail_streak'] = 0 if ok else prev.get('fail_streak', 0) + 1
    st[feed] = row
    st['_설명'] = '새 원천 수집기 상태(새 판 3번). 값은 서버 장부에만 — 여기는 개수·오류·시각. fail_streak 3 이상이면 지휘 본부가 본다.'
    open(p, 'w', encoding='utf-8').write(json.dumps(st, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    print(feed, '정상' if ok else '실패', json.dumps(kw, ensure_ascii=False)[:600])
