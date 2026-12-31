#!/usr/bin/env python3
"""실적 레이더 현금 칸: 이익은 늘었는데 영업으로 번 현금은 따라오지 않은 회사를 가린다(12/30 석스님 "현금 칸만 넣기").

정의는 12/30 검증 때 그대로다. 바꾸면 cash_gap_test.py의 숫자(켜짐 738건)가 어긋난다.
  최근 네 분기 합을 1년 전 네 분기 합과 견준다.
  켜짐 = 순이익이 두 번 다 흑자이고 10% 넘게 늘었는데, 영업현금은 5%보다 적게 늘었거나 줄었다.
  은행, 보험, 자산운용은 영업현금의 뜻이 달라 셈하지 않는다.
실적을 다시 살펴볼 표시일 뿐이다. 매도 신호, 추천 점수, 판단 기준에 넣지 않는다(1년 주가는 차이가 없었다).

  gap(분기 목록, 티커, 오늘) → {'lit': True|False|None, 'why': None일 때 이유, 'end', 'ni', 'ni_p', 'cfo', 'cfo_p'}
  say(gap 결과) → 화면에 놓을 세 문장(켜졌을 때만)
분기 목록은 장부 radar/v2/numbers.json의 quarters 모양(end, net_income, net_any, op_cash, 달러).
"""
import datetime as D

FIN = {'AXP', 'BAC', 'BLK', 'BRK-A', 'BRK-B', 'BX', 'C', 'CB', 'COIN', 'GS', 'HOOD', 'HSBC', 'JPM', 'KKR', 'MS', 'MUFG', 'PGR', 'RY', 'SAN',
       'SCHW', 'SOFI', 'TD', 'WFC'}
NI_UP, CFO_UP = .10, .05
STALE = 200      # 마지막 분기가 이보다 오래됐으면 켜지 않고 모름으로 둔다
PAST = {'n': 738, 'lit': 32, 'rest': 20}   # 2009~2026년 미국 159곳: 켜진 뒤 1년 안에 이익이 20% 넘게 줄거나 적자가 된 비율(%)


def _t(s):
    return s if isinstance(s, D.date) else D.date.fromisoformat(str(s)[:10])


def _sum4(q, i, k):
    if i is None or i < 3:
        return None
    if not 250 < (_t(q[i]['end']) - _t(q[i - 3]['end'])).days < 300:   # 분기가 빠졌으면 네 분기 합이 아니다
        return None
    x = [q[j].get(k) for j in range(i - 3, i + 1)]
    return None if any(v is None for v in x) else sum(x)


def gap(quarters, ticker=None, today=None, at=None):
    q = sorted((x for x in quarters or [] if x.get('end')), key=lambda x: str(x['end']))
    no = lambda w, **k: {'lit': None, 'why': w, **k}
    if ticker in FIN:
        return no('금융사')
    if not q:
        return no('분기 숫자 없음')
    i = len(q) - 1 if at is None else at
    end = _t(q[i]['end'])
    if today and (_t(today) - end).days > STALE:
        return no('숫자가 오래됨', end=str(end))
    want = end - D.timedelta(days=round(91.31 * 4))
    p = next((j for j in range(len(q)) if abs((_t(q[j]['end']) - want).days) <= 20), None)
    # 순이익 칸이 하나라도 비면 여덟 분기 모두 같은 다른 칸(net_any)으로 셈한다. 두 칸을 섞지 않는다
    ni, ni_p = next(((a, b) for a, b in ((_sum4(q, i, k), _sum4(q, p, k)) for k in ('net_income', 'net_any')) if a is not None and b is not None), (None, None))
    cfo, cfo_p = _sum4(q, i, 'op_cash'), _sum4(q, p, 'op_cash')
    if None in (ni, ni_p, cfo, cfo_p):
        return no('여덟 분기가 다 있지 않음', end=str(end))
    v = {'end': str(end), 'ni': ni, 'ni_p': ni_p, 'cfo': cfo, 'cfo_p': cfo_p}
    if ni <= 0 or ni_p <= 0 or cfo_p <= 0:
        return no('적자가 섞여 견줄 수 없음', **v)
    return {'lit': bool((ni - ni_p) / ni_p > NI_UP and (cfo - cfo_p) / cfo_p < CFO_UP), 'why': None, **v}


def usd(v):
    a = abs(v)
    return f'{a / 1e8:,.0f}억 달러' if a >= 1e10 else f'{a / 1e8:.1f}억 달러' if a >= 1e8 else f'{round(a / 1e6) * 100:,}만 달러'


def say(g):
    if not g or not g.get('lit'):
        return None
    a, b = g['cfo_p'], g['cfo']
    cash = (f'영업으로 번 현금은 {usd(a)}였는데, 이제는 영업에서 {usd(b)}가 빠져나갔다' if b < 0 else
            f'영업으로 번 현금은 {usd(a)}에서 {usd(b)}로 줄었다' if b < a * .995 and usd(a) != usd(b) else
            f'영업으로 번 현금은 {usd(b)}로 1년 전과 비슷하다')
    return {'head': '이익은 늘었는데 영업으로 번 현금은 따라오지 않았다',
            'now': f"최근 네 분기 순이익은 {usd(g['ni_p'])}에서 {usd(g['ni'])}로 늘었다. {cash}.",
            'past': f"팔라는 신호는 아니다. 예전에 이랬던 회사는 100곳 중 {100 - PAST['lit']}곳이 1년 뒤에도 이익이 크게 줄지 않았다. 다른 회사는 {100 - PAST['rest']}곳이었다. 대금을 늦게 받거나 재고를 미리 쌓아도 이렇게 보이니 이유부터 확인한다."}
