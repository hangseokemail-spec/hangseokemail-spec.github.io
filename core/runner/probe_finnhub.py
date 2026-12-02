#!/usr/bin/env python3
"""Finnhub(finnhub.io) 무료 API 시험 — O-hq-핀허브(2026-12-03).

서버에서 한 번 돈다(jobs.json probe-finnhub-1203). 비밀값 이름 FINNHUB_API_KEY(없으면 FINNHUB_KEY·FINNHUB_TOKEN)를 찾고,
무료 범위 네 가지(/quote · /calendar/earnings · /stock/recommendation · /stock/insider-transactions)를 1초 간격으로
한 번씩 불러 HTTP 코드·건수·첫 항목 필드 이름만 적는다. 키 값·응답 값은 적지 않는다.
403이면 그 항목은 '유료'. 키가 없으면 '없음'만 적고 정상 종료(실패 아님).

결과: --out 파일(core/ops/probe_finnhub_1203.json) + --merge 파일(core/ops/probe_keys_1203.json)의 finnhub 칸.
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = 'https://finnhub.io/api/v1/'
NAMES = ('FINNHUB_API_KEY', 'FINNHUB_KEY', 'FINNHUB_TOKEN')


def kst_now():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def call(path, params, key):
    url = BASE + path.lstrip('/') + '?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'X-Finnhub-Token': key, 'Accept': 'application/json',
                                               'User-Agent': 'seoks-probe/1'})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            code, hdr, body = r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        code, hdr, body = e.code, dict(e.headers or {}), e.read()
    except Exception as e:  # 연결 실패 — 종류 이름만
        return {'code': None, 'error': type(e).__name__, 'sec': round(time.time() - t0, 2)}, None
    out = {'code': code, 'sec': round(time.time() - t0, 2)}
    low = {k.lower(): v for k, v in hdr.items()}
    for h in ('x-ratelimit-limit', 'x-ratelimit-remaining'):
        if h in low:
            out[h.replace('x-ratelimit-', 'rate_')] = low[h]
    try:
        j = json.loads(body.decode('utf-8', 'replace') or 'null')
    except Exception:
        j = None
    if code != 200:
        if code == 403:
            out['plan'] = '유료'
        msg = j.get('error') if isinstance(j, dict) else None
        raw = body[:160].decode('utf-8', 'replace')
        out['message'] = (str(msg) if msg else ('HTML 오류 쪽' if '<html' in raw.lower() else raw))[:160]
        return out, None
    return out, j


def fields(x):
    return sorted(x.keys()) if isinstance(x, dict) else None


def run(out_path, merge_path):
    name = next((n for n in NAMES if os.environ.get(n, '').strip()), None)
    key = os.environ.get(name, '').strip() if name else ''
    res = {'at': kst_now().strftime('%Y-%m-%d %H:%M KST'), 'order': 'O-hq-핀허브',
           'key': '있음' if key else '없음', 'key_name': name,
           'note': '무료 범위 4가지만 1초 간격. 키 값·응답 값은 안 적음(코드·건수·필드 이름만)'}
    if key:
        today = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date()  # 미국 동부 기준 날짜
        tests = {}
        info, j = call('/quote', {'symbol': 'AAPL'}, key)
        if j is not None:
            info['fields'] = fields(j)
            info['has_price'] = bool(isinstance(j, dict) and j.get('c'))
        tests['quote'] = info
        time.sleep(1)
        info, j = call('/calendar/earnings', {'from': today.isoformat(),
                                               'to': (today + dt.timedelta(days=7)).isoformat()}, key)
        if j is not None:
            rows = (j or {}).get('earningsCalendar') or []
            info['count'] = len(rows)
            info['fields'] = fields(rows[0]) if rows else None
            info['dates'] = sorted({r.get('date') for r in rows if r.get('date')})[:8]
        tests['earnings_calendar'] = info
        time.sleep(1)
        info, j = call('/stock/recommendation', {'symbol': 'NVDA'}, key)
        if j is not None:
            rows = j if isinstance(j, list) else []
            info['count'] = len(rows)
            info['fields'] = fields(rows[0]) if rows else None
            info['last_period'] = rows[0].get('period') if rows else None
        tests['recommendation'] = info
        time.sleep(1)
        info, j = call('/stock/insider-transactions', {'symbol': 'AAPL'}, key)
        if j is not None:
            rows = (j or {}).get('data') or []
            info['count'] = len(rows)
            info['fields'] = fields(rows[0]) if rows else None
            info['last_filing'] = max((r.get('filingDate') or '' for r in rows), default=None)
        tests['insider_transactions'] = info
        res['tests'] = tests
        res['ok'] = [k for k, v in tests.items() if v.get('code') == 200]
        res['paid'] = [k for k, v in tests.items() if v.get('code') == 403]
    else:
        res['missing'] = list(NAMES)
    os.makedirs(os.path.dirname(out_path) or '.', exist_ok=True)
    json.dump(res, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if merge_path:
        try:
            m = json.load(open(merge_path, encoding='utf-8'))
            if not isinstance(m, dict):
                m = {}
        except Exception:
            m = {}
        m['finnhub'] = res
        json.dump(m, open(merge_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('Finnhub 시험:', res['key'], res.get('ok'), res.get('paid'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='core/ops/probe_finnhub_1203.json')
    ap.add_argument('--merge', default='core/ops/probe_keys_1203.json')
    a = ap.parse_args()
    run(a.out, a.merge)
