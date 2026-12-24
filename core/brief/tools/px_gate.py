#!/usr/bin/env python3
"""옛 시세 관문 — 시세의 마지막 날짜가 판 기준일(직전 미국 거래일)과 다르면 잠그지 않는다.

12/24 제13호가 12/22 종가로 잠겼다. numfill.stale()은 하루 늦은 값을 봐주고(FRED 때문) 잠금은 그 표시를 막지 않았다.
- 대표 지수(ANCHORS)가 늦거나 비면 풀 전체가 옛 것 → 언제나 막음. 시세가 들어오면 brief-lock 재시도(3분)가 잠근다.
- VIX나 종목 하나만 늦거나 가운데 거래일이 빠졌으면(거래정지·원천 빈칸) SINGLE_UNTIL까지 막고, 그 뒤에는 그 칸만 '확인 중'으로 비워 잠근다.
- 휴장일·반일장은 core/calendar.json. 반일장도 거래일이라 그날 종가가 있어야 한다.
- 채권만 쉬는 날(콜럼버스·재향군인의 날)의 금리 지수는 보지 않는다. 한국·환율·선물·해외 지수는 거래일이 달라 여기서 보지 않는다.
시험: python3 core/brief/tools/test_px_gate.py
"""
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', '..', 'data')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import numfill as N  # noqa: E402
import prices  # noqa: E402

HARD = '옛 시세'                # lock.HARD에 든 접두어
HOLD = '확인 중'
ANCHORS = ('^GSPC', '^NDX')   # ^VIX는 넣지 않는다 — 야후가 그날만 비우면 CBOE 공식값이 하루 늦어 판이 끝까지 막힌다(전략팀 검토)
BOND = ('^TNX', '^FVX', '^TYX', '^IRX')
SPAN = {'last': 0, 'date': 0, 'prev': 1, 'd1': 1, 'd5': 5, 'd20': 20}   # 끝에서 몇 거래일이 이어져 있어야 하는 값인가
PINS = ('spx', 'ndx', 'vix', 'us10y')
SINGLE_UNTIL = '08:40'
WAKE_FROM, WAKE_UNTIL, WAKE_EVERY = '07:45', '11:58', 15   # 07:40 정시 회차와 겹치지 않게, 15분에 한 번만


def is_us(sym):
    return '.' not in sym and prices.market_of(sym) == 'us'


def bond_only_closed(d):
    return (d.month == 10 and d.weekday() == 0 and 8 <= d.day <= 14) or (d.month == 11 and d.day == 11)


def expected(edition):
    """판 발행일(KST) 앞의 마지막 미국 거래일."""
    d = dt.date.fromisoformat(edition) - dt.timedelta(days=1)
    while not prices.us_open(d):
        d -= dt.timedelta(days=1)
    return d.isoformat()


def problem(sym, asof, span=0):
    """끝 날짜가 asof가 아니거나 끝에서 span 거래일 안에 빠진 날이 있으면 까닭 한 줄, 아니면 None."""
    if sym in BOND and bond_only_closed(dt.date.fromisoformat(asof)):
        return None
    rows = N.load_rows('px:' + sym, asof)[0]
    last = rows[-1][0] if rows else None
    if last != asof:
        return f'{sym} {last or "없음"}'
    lost = prices.lost_days([r[0] for r in rows], 'us', span + 1) if span else []
    if sym in BOND:
        lost = [d for d in lost if not bond_only_closed(dt.date.fromisoformat(d))]
    return f'{sym} {"·".join(lost)} 빠짐' if lost else None


def pool_late(asof):
    """대표 지수 가운데 끝 날짜가 asof가 아닌 것."""
    return [p for p in (problem(s, asof) for s in ANCHORS) if p]


def check(nums, asof):
    """→ (pool, single). pool = 대표 지수가 늦은 까닭 목록, single = {nums 키: 까닭}."""
    single = {}
    for k, n in (nums or {}).items():
        parts = [x.strip() for x in str((n or {}).get('tok') or '').split('|')] if isinstance(n, dict) else []
        spec = N.spec_of(parts[0]) if len(parts) > 1 else None
        if not spec or not spec['series'].startswith('px:') or not is_us(spec['series'][3:]):
            continue
        p = problem(spec['series'][3:], asof, SPAN.get(parts[1], 0))
        if p:
            single[k] = p
    return pool_late(asof), single


def drop_moves(nums, asof):
    """1일·1주·1개월 창(mv)은 거래일이 빠졌거나 늦은 계열에서는 틀린 폭이 되므로 뺀다. → 뺀 계열."""
    out = set()
    for n in (nums or {}).values():
        if not isinstance(n, dict) or not n.get('mv'):
            continue
        spec = N.spec_of(str(n.get('tok') or '').split('|')[0].strip())
        if spec and spec['series'].startswith('px:') and is_us(spec['series'][3:]) and problem(spec['series'][3:], asof, SPAN['d20']):
            n['mv'] = None   # 칸을 지우면 화면(lib.js mvOf)이 다른 파일로 다시 계산한다 — None은 '창을 열지 않음'
            out.add(spec['series'][3:])
    return sorted(out)


def pin(nums, asof):
    """화면 숫자 칸이 판에 잠긴 값으로 그리는 계열(brief/desk.js LOCKTOK)인데 글에 토큰이 없으면 숫자만 하나 넣는다.
    12/24 판은 글에 10년물이 없어 그 칸이 하루 늦은 풍향계 값으로 그려졌다. → 넣은 계열."""
    out = []
    for name in PINS:
        if any(isinstance(n, dict) and str(n.get('tok') or '').startswith(name + '|last') and isinstance(n.get('v'), (int, float)) for n in nums.values()):
            continue
        spec, tok = N.spec_of(name), f'{name}|last|num2'
        if not spec or problem(spec['series'][3:], asof):
            continue
        num, err = N.resolve(tok, asof)
        if err or not num:
            continue
        k = max([int(x[1:]) for x in nums if x[1:].isdigit()] or [0]) + 1
        nums[f'n{k}'] = dict(num, tok=tok, pin=True)
        N.attach_moves({'x': nums[f'n{k}']}, asof)
        out.append(name)
    return out


def hold(nums, single):
    for k, why in single.items():
        n = nums[k]
        nums[k] = {**{x: n[x] for x in ('tok', 'fmt', 'label', 'src') if x in n}, 'v': None, 'd': HOLD, 'hold': True, 'mv': None, 'why': f'{HARD} {why}'}


def held_lines(doc, single):
    """비운 칸이 괄호 밖에서 문장 뼈대로 쓰인 자리 — '확인 중'이 끼면 뜻이 흔들리므로 편집 진행이 고칠 곳. → [path]"""
    out = []

    def walk(o, p):
        if isinstance(o, str):
            if o.strip('{} ') in single:
                return   # 숫자 칸 하나 — '확인 중'만 적히면 된다
            left = re.sub(r'\(\s*\{\{n\d+\}\}\s*\)', '', o)
            if any('{{%s}}' % k in left for k in single):
                out.append(p)
        elif isinstance(o, dict):
            for k, v in o.items():
                walk(v, f'{p}.{k}' if p else k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{p}[{i}]')
    walk({'front': doc.get('front'), 'brief': doc.get('brief')}, '')
    return out


def wake(now):
    """서버 실행기 안에서만: prices-daily를 한 번 더 줄 세운다. → 깨웠으면 True."""
    rr = os.environ.get('RUNNER_ROOT')
    if not rr or not WAKE_FROM <= now.strftime('%H:%M') <= WAKE_UNTIL:
        return False
    q, mark = os.path.join(rr, 'state', 'queue', 'prices-daily'), os.path.join(rr, 'state', 'brief-px-wake')
    try:
        if os.path.exists(q) or (os.path.exists(mark) and now.timestamp() - os.path.getmtime(mark) < WAKE_EVERY * 60):
            return False
        os.makedirs(os.path.dirname(q), exist_ok=True)
        for p in (q, mark):
            with open(p, 'w', encoding='utf-8') as f:
                f.write(now.isoformat())
        return True
    except OSError:
        return False
