#!/usr/bin/env python3
"""알파카(alpaca.markets) 시세 data API 시험 — O-hq-알파카(2026-12-03).

서버에서 한 번 돈다(jobs.json probe-alpaca). 비밀값 ALPACA_API_KEY_ID·ALPACA_API_SECRET이 있는지 보고,
data.alpaca.markets 의 일봉·스냅샷·뉴스를 한 번씩 불러 상태 코드·건수·마지막 날짜·피드(IEX/SIP)·한도 머리말만
core/ops/probe_alpaca.json 에 적는다. 키 값·응답 본문은 적지 않는다.

주문·계좌 API(api.alpaca.markets, paper-api.alpaca.markets)는 부르지 않는다 — 아래 ALLOWED 밖 주소는 코드가 막는다.
키가 없으면 '없음'만 적고 정상 종료(실패 아님).
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

ALLOWED = 'https://data.alpaca.markets/'
SYMS = ['SPY', 'QQQ', 'NVDA']


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def call(path, params, key, sec):
    url = ALLOWED + path.lstrip('/') + '?' + urllib.parse.urlencode(params)
    if not url.startswith(ALLOWED):  # 시세 주소만
        raise ValueError('허용되지 않은 주소')
    req = urllib.request.Request(url, headers={
        'APCA-API-KEY-ID': key, 'APCA-API-SECRET-KEY': sec,
        'Accept': 'application/json', 'User-Agent': 'seoks-probe/1'})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            code, hdr, body = r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        code, hdr, body = e.code, dict(e.headers or {}), e.read()
    except Exception as e:  # 연결 실패 — 종류 이름만
        return {'code': None, 'error': type(e).__name__, 'sec': round(time.time() - t0, 2)}
    out = {'code': code, 'sec': round(time.time() - t0, 2)}
    low = {k.lower(): v for k, v in hdr.items()}
    for h in ('x-ratelimit-limit', 'x-ratelimit-remaining', 'x-ratelimit-reset'):
        if h in low:
            out[h.replace('x-ratelimit-', 'rate_')] = low[h]
    try:
        j = json.loads(body.decode('utf-8', 'replace') or 'null')
    except Exception:
        j = None
    if code != 200:
        msg = j.get('message') if isinstance(j, dict) else None
        raw = body[:160].decode('utf-8', 'replace')
        out['message'] = (str(msg) if msg else ('HTML 오류 쪽' if '<html' in raw.lower() else raw))[:160]
        return out, None
    return out, j


def run(out_path):
    key = os.environ.get('ALPACA_API_KEY_ID', '').strip()
    sec = os.environ.get('ALPACA_API_SECRET', '').strip()
    res = {'at': kst_now().strftime('%Y-%m-%d %H:%M KST'), 'order': 'O-hq-알파카',
           'key': '있음' if key and sec else '없음',
           'note': '시세 data API만 부름(주문·계좌 주소 없음). 값·본문은 안 적음'}
    if not (key and sec):
        res['missing'] = [n for n, v in (('ALPACA_API_KEY_ID', key), ('ALPACA_API_SECRET', sec)) if not v]
        json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('알파카 키 없음 — 기록만')
        return
    start = (dt.date.today() - dt.timedelta(days=15)).isoformat()
    tests = {}

    # 1) 일봉 — IEX(무료 기본)와 SIP(무료는 15분 지난 것만) 둘 다
    closes = {}
    for feed in ('iex', 'sip'):
        r = call('/v2/stocks/bars', {'symbols': ','.join(SYMS), 'timeframe': '1Day', 'limit': 5 * len(SYMS),
                                      'start': start, 'feed': feed, 'adjustment': 'raw'}, key, sec)
        if isinstance(r, dict):
            tests['bars_' + feed] = r
            continue
        info, j = r
        if j is None:
            tests['bars_' + feed] = info
            continue
        bars = (j or {}).get('bars') or {}
        info['symbols'] = {s: len(bars.get(s) or []) for s in SYMS}
        last = sorted({b['t'][:10] for s in bars for b in (bars.get(s) or [])})
        info['last_date'] = last[-1] if last else None
        closes[feed] = {s: (bars.get(s) or [{}])[-1].get('c') for s in SYMS if bars.get(s)}
        info['last_close'] = closes[feed]
        info['last_volume'] = {s: (bars.get(s) or [{}])[-1].get('v') for s in SYMS if bars.get(s)}
        tests['bars_' + feed] = info
    if closes.get('iex') and closes.get('sip'):
        res['iex_vs_sip_close_pct'] = {s: round((closes['iex'][s] / closes['sip'][s] - 1) * 100, 3)
                                       for s in SYMS if closes['iex'].get(s) and closes['sip'].get(s)}

    # 2) 스냅샷(장중·최근 체결)
    r = call('/v2/stocks/snapshots', {'symbols': ','.join(SYMS), 'feed': 'iex'}, key, sec)
    if isinstance(r, dict):
        tests['snapshots_iex'] = r
    else:
        info, j = r
        j = j or {}
        info['count'] = len(j) if info['code'] == 200 else 0
        info['latest_trade_t'] = {s: ((j.get(s) or {}).get('latestTrade') or {}).get('t') for s in SYMS}
        info['daily_bar_t'] = {s: ((j.get(s) or {}).get('dailyBar') or {}).get('t') for s in SYMS}
        tests['snapshots_iex'] = info

    # 3) 뉴스(벤징가 원천)
    r = call('/v1beta1/news', {'symbols': 'NVDA', 'limit': 3}, key, sec)
    if isinstance(r, dict):
        tests['news'] = r
    else:
        info, j = r
        news = (j or {}).get('news') or []
        info['count'] = len(news)
        info['last_created'] = max((n.get('created_at') or '' for n in news), default=None)
        info['sources'] = sorted({n.get('source') or '' for n in news})
        tests['news'] = info

    res['tests'] = tests
    ok = [k for k, v in tests.items() if v.get('code') == 200]
    res['summary'] = f'200 응답 {len(ok)}/{len(tests)}: ' + ', '.join(ok)
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(res['summary'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='core/ops/probe_alpaca.json')
    run(ap.parse_args().out)
