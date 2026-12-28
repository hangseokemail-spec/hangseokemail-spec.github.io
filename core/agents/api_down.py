#!/usr/bin/env python3
"""서버 Claude 키가 모두 막힌 동안(api_budget.json의 api_down) '- 실행: API' 일감을 B 즉시 회차가 잡게 하는 판정.

12/25 19:25 계정 A 편지(core/signal/a-takeover/inbox/20261225-1925-서버키-막힘-API일감-B로.md): A·B 키가 12월 한도라 1/1까지
API 실행기가 아무것도 못 한다. until이 지나면 코드가 저절로 원래 길(API 실행기 몫)로 돌아간다 — 지울 것 없음.

  live(now)        살아 있는 api_down 칸(dict) 또는 None
  web(name, txt)   B 클라우드가 못 닿는 SEC·Finviz가 필요한 일감인가(co_need 새 보고서·비공개 보고서, 본문에 sec.gov·finviz)
  route(name, txt, now)  'B'(B가 잡음) · '집 PC'(키 없음 — 집 PC Remote Control 길) · None(평소대로 API 실행기)
"""
import datetime as dt
import json
import os
import re

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
BUDGET = os.path.join(HERE, 'api_budget.json')
API = re.compile(r'^\s*[-*]\s*\**실행\**\s*:\s*API', re.M)
WEB = re.compile(r'TOP100-[A-Z.\-]{1,8}-새보고서|자산관리사-비공개보고서|sec\.gov|finviz|eia\.gov|프록시 403', re.I)      # 12/25 지표 탐사: eia.gov는 B 클라우드에서 403


def live(now=None, path=BUDGET):
    try:
        d = (json.load(open(path, encoding='utf-8')) or {}).get('api_down') or {}
        until = dt.datetime.fromisoformat(d['until'])
    except Exception:  # noqa: BLE001 — 칸이 없거나 틀리면 평소대로
        return None
    now = now or dt.datetime.now(KST)
    return d if now < until else None


def web(name, txt):
    return bool(WEB.search(name or '') or WEB.search(txt or ''))


def route(name, txt, now=None, path=BUDGET):
    if not API.search(txt or '') or not live(now, path):
        return None
    return '집 PC' if web(name, txt) else 'B'


def selftest():
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), 'b.json')
    json.dump({'api_down': {'until': '2027-01-01T00:00+09:00', 'why': 't'}}, open(p, 'w'))
    t0, t1 = dt.datetime(2026, 12, 25, 20, 0, tzinfo=KST), dt.datetime(2027, 1, 1, 0, 1, tzinfo=KST)
    T = [route('x', '- 실행: API\n', t0, p) == 'B', route('x', '- 실행: API\n', t1, p) is None,
         route('20261225-TOP100-NVDA-새보고서', '- 실행: API\n', t0, p) == '집 PC', route('x', '- 실행: API\nhttps://www.sec.gov/x', t0, p) == '집 PC',
         route('x', '- 실행: B만\n', t0, p) is None, route('x', '- 실행: API (eia.gov — B 클라우드에서 프록시 403)\n', t0, p) == '집 PC', live(t0, '/없음') is None]
    print('api_down selftest', '통과' if all(T) else f'실패 {T}')
    return all(T)


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['down']:     # 실행기 skip_if용: 키가 모두 막힌 동안 0(건너뜀) — Claude API만 쓰는 작업이 자리를 헛되이 쥐지 않게(12/26 report-lens 새벽 4번 실패)
        raise SystemExit(0 if live() else 1)
    raise SystemExit(0 if selftest() else 1)
