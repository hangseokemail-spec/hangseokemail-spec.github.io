#!/usr/bin/env python3
"""어닝콜 카드의 회사 전망(가이던스)을 분기 재무와 맞춰 성장률로 바꾼다. 못 맞추면 쓰지 않는다."""
import re, datetime as dt, statistics as st
from panel import yago
D = dt.date.fromisoformat
SKIP = ('제품 매출', '구독', '서비스 매출', '기본 사업', '부문', '데이터센터', '클라우드', '제외', '유기적', '자체', '핵심', '역풍', 'AI ', '반도체 매출', '조정 매출', '핵심')
GROW = {'revenue_growth', 'revenue_yoy', 'revenue_growth_yoy', 'organic_revenue_growth', 'net_sales_growth', 'sales_growth', 'total_revenue_growth'}

def qi(p):
    m = re.fullmatch(r'FY(\d{4})Q([1-4])', p or ''); return int(m[1]) * 4 + int(m[2]) - 1 if m else None
def fy(p):
    m = re.fullmatch(r'FY(\d{4})', p or ''); return int(m[1]) if m else None

def anchor(R, card):
    """카드의 회계 분기가 재무표의 몇 번째 줄인가. 아직 공시 전이면 len(R)."""
    k = max((i for i, r in enumerate(R) if r['end'] < card['call_date']), default=None)
    if k is None: return None
    gap = (D(card['call_date']) - D(R[k]['end'])).days
    return k if gap <= 82 else k + 1 if gap <= 175 else None

def fact(card, i): return next((f for f in card.get('facts') or [] if f['id'] == i), None)

def rev_items(R, card):
    """[(줄 번호, 전년 대비 성장률, 매출 달러 또는 None, 항목)] 분기 전망과 회계연도 전망."""
    a, q0 = anchor(R, card), qi(card.get('fiscal_q')); out = []
    if a is None or q0 is None: return out
    idx = lambda q: a + (q - q0)
    for g in sorted(card.get('guide') or [], key=lambda g: 'Q' not in (g.get('period') or '')):
        m, lo, hi = g.get('metric'), g.get('lo'), g.get('hi'); k_ = {'USD_B': 1e9, 'USD_M': 1e6}.get(g.get('unit')); usd = m == 'revenue' and k_; pct = (m in GROW or m == 'revenue') and g.get('unit') == '%'
        if not (usd or pct) or lo is None and hi is None: continue
        soft = any(w in (g.get('item') or '') for w in SKIP)
        if soft and not (pct and any(w in g['item'] for w in ('유기적', '자체'))): continue
        mid = st.mean([x for x in (lo, hi) if x is not None]); Q, Y = qi(g['period']), fy(g['period'])
        def rv(i): return R[i]['rev'] if 0 <= i < len(R) else None
        if Q is not None:
            i = idx(Q); b = rv(i - 4)
            if i < len(R) - 0 and i <= a or not b: continue
            y = mid * k_ / b - 1 if usd else mid / 100; out.append(dict(kind='q', i=i, y=y, usd=mid * k_ if usd else b * (1 + y), g=g, lo=lo, hi=hi))
        elif Y is not None:
            s = idx(Y * 4); fill = {o['i']: o['usd'] for o in out if o['kind'] == 'q'}; prev = [rv(i) or fill.get(i) for i in range(s - 4, s)]; cur = [rv(i) for i in range(s, s + 4)]
            if None in prev:
                # 지난 회계연도 일부가 아직 안 끝났고 성장률로 말한 경우만 그대로 쓴다
                if pct and s >= len(R): out.append(dict(kind='next', i=s, y=mid / 100, usd=None, g=g, lo=lo, hi=hi, left=4))
                continue
            tot = mid * k_ if usd else sum(prev) * (1 + mid / 100); known = [x for x in cur if x is not None]; left = 4 - len(known)
            if left == 0 or soft: continue
            base = sum(prev[4 - left:]); y = (tot - sum(known)) / base - 1
            out.append(dict(kind='fy', i=s, y=y, usd=tot, g=g, lo=lo, hi=hi, left=left, full=tot / sum(prev) - 1))
    return [o for o in out if -.6 < o['y'] < 4]

def track(R, cards):
    """지난 분기 전망 중간값 대비 실제 매출. [{분기, 전망, 실제, 차이}]"""
    o = []
    for c in cards:
        for x in rev_items(R[:(anchor(R, c) or -1) + 1], c):
            if x['kind'] == 'q' and x['i'] < len(R) and R[x['i']]['rev']:
                o.append(dict(end=R[x['i']]['end'], guide=x['usd'], actual=R[x['i']]['rev'], gap=R[x['i']]['rev'] / x['usd'] - 1, said=c['call_date']))
    seen = {}
    for x in o: seen.setdefault(x['end'], x)
    return [v for k, v in sorted(seen.items()) if abs(v['gap']) < .3]

def summary(R, cards, asof):
    """성장 추정에 넣을 회사 전망. y0 = 다음에 확인될 분기의 성장률(지난 전망을 넘긴 습관을 절반만 반영), g = 앞으로 1년 성장률."""
    if not cards or (D(asof) - D(cards[-1]['call_date'])).days > 130: return None
    c = cards[-1]; it = rev_items(R, c); tr = track(R, cards[:-1] or []); a = anchor(R, c); o = dict(call=c['call_date'], track=tr, items=it, y0=None, g=None)
    beat = max(-.03, min(.06, st.median([x['gap'] for x in tr]))) * .5 if len(tr) >= 2 else 0
    o['beat'] = beat
    q = [x for x in it if x['kind'] == 'q' and x['i'] == len(R)]; F = sorted([x for x in it if x['kind'] in ('fy', 'next')], key=lambda x: x['i'])
    if q: o['y0'] = (1 + q[0]['y']) * (1 + beat) - 1; o['src'] = q[0]
    elif a == len(R):  # 발표는 했지만 공시 전인 분기: 콜에서 말한 실적
        f = next((f for f in c['facts'] if f.get('kind') == 'num' and f.get('metric') == 'revenue' and f.get('unit') == 'USD_B' and f.get('period') == c['fiscal_q'] and f.get('value')), None); b = R[len(R) - 4]['rev']
        if f and b and -.6 < f['value'] * 1e9 / b - 1 < 4: o['y0'] = f['value'] * 1e9 / b - 1; o['src'] = dict(kind='act', y=o['y0'], g=dict(item='방금 발표한 분기 매출', value=f"{f['value']}B 달러", fact=f['id']))
    for x in F:
        if x['left'] >= 3 and x['i'] <= len(R) + 1: o['g'] = x['y']; o['gsrc'] = x; break
        if o['y0'] is None and x['kind'] == 'fy' and x['left'] < 3: o['y0'] = x['y'] if x['left'] > 1 else (x['y'] + R[-1]['rev'] / yago(R, len(R) - 1, 'rev') - 1) / 2 if yago(R, len(R) - 1, 'rev') else None; o['src'] = x  # 한 분기만 남으면 반올림 오차가 커서 최근 분기와 반씩
    return o
