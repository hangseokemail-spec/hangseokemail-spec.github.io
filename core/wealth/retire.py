#!/usr/bin/env python3
"""은퇴 목표 — 얼마가 있어야 하고, 지금 몇 %이고, 해마다 몇 %로 불려야 하나(JUDGE.md 23절). 식만 여기 있고 사람과 돈의 숫자는 모두 비공개 장부 wealth/acct/goals.json의 plan 칸에서 읽는다.

    python3 core/wealth/retire.py --ledger <장부> [--pool <지금 자산 만 원>]

셈의 뜻(모두 만 원. '지금 가치'는 plan.base 때의 돈으로 되돌린 값):
- 목표는 은퇴한 뒤 다달이 쓸 돈 need(지금 가치, 세금 뗀 뒤)다. 물가만큼 해마다 오른다.
- 공적연금 pensions[].then은 받기 시작하는 그때의 금액이다. 세금과 건강보험료로 빠지는 pension_cut%를 떼고 지금 가치로 되돌려 쓰며, 받은 뒤로는 물가를 따라 오른다(공무원연금법 35조).
- 평생 모자라는 몫은 원금을 건드리지 않고 배당 div%로 낸다. 배당에서 세금과 건강보험료로 빠지는 몫이 tax%다. 배당도 물가만큼 늘어야 하므로 원금은 배당을 주고도 물가만큼은 자란다고 본다.
- 은퇴할 때 배당 자산으로 옮기며 내는 세금은 cut%로 잡아 그만큼 더 모은다.
- 공적연금이 나오기 전에만 더 드는 돈(다리)은 따로 떼어 두고 다 쓴다. 떼어 둔 돈은 물가만큼만 자란다고 본다. 원금을 꺼낼 때 떼이는 몫은 out_tax%다(연금 계좌는 꺼내는 돈 전체에 연금소득세가 붙는다. 적지 않으면 0).
"""
import argparse, json, math, os, random


def ym(s):
    y, m = str(s)[:7].split('-')
    return int(y) * 12 + int(m) - 1


def text(i):
    return f'{i // 12}-{i % 12 + 1:02d}'


def grow(p, m):
    """base 때의 1만 원이 m달의 돈으로 얼마인가."""
    return (1 + p['infl'] / 100) ** ((m - ym(p['base'])) / 12)


def real_pension(p, m):
    """m달에 받는 공적연금의 지금 가치. 받기 시작한 뒤에는 물가를 따라 올라 지금 가치가 그대로다."""
    return sum(x['then'] / grow(p, ym(x['from'])) for x in p['pensions'] if m >= ym(x['from'])) * (1 - p.get('pension_cut', 0) / 100)


def goal(p, end=None):
    """은퇴하는 달에 있어야 할 돈(지금 가치) → {forever 평생 모자라는 다달의 돈, keep 원금, bridge 다리, all}. end를 주면 원금을 남기지 않고 그때까지 나눠 쓰는 길도(spend)."""
    a = ym(p['retire'])
    last = max([a] + [ym(x['from']) for x in p['pensions']])
    left, tax, out_tax = max(0, p['need'] - real_pension(p, last)), 1 - p['tax'] / 100, 1 - p.get('out_tax', 0) / 100
    keep = left * 12 / tax / (p['div'] / 100)
    bridge = sum(max(0, p['need'] - real_pension(p, m) - left) for m in range(a, last)) / out_tax
    more = 1 / (1 - p.get('cut', 0) / 100)
    out = {'forever': left, 'keep': keep * more, 'bridge': bridge * more, 'all': (keep + bridge) * more}
    if end:
        r = (1 + p['spend_real'] / 100) ** (1 / 12)
        out['spend'] = more * sum(max(0, p['need'] - real_pension(p, m)) / out_tax / r ** (m - a) for m in range(a, ym(end)))
    return out


def added(p, m):
    """m달에 새로 넣는 돈(그때 금액)."""
    return sum(x['per_year'] / 12 for x in p['adds'] if ym(x['from']) <= m < ym(x['to']))


def final(p, pool, rate, at, start):
    """지금 pool을 해마다 rate%로 불리며 약속한 돈을 넣으면 at달에 얼마(그때 금액)."""
    r, v = (1 + rate / 100) ** (1 / 12), pool
    for m in range(start, at):
        v = v * r + added(p, m)
    return v


def rate_for(p, pool, want, at, start):
    """at달에 want(그때 금액)가 되려면 해마다 몇 %. 100%로도 안 되면 None."""
    lo, hi = -99.9, 100.0
    if at <= start or final(p, pool, hi, at, start) < want:
        return None
    while hi - lo > 1e-6:
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if final(p, pool, mid, at, start) >= want else (mid, hi)
    return hi


def chance(p, pool, want, at, start, rate, sd, n=4000, seed=7):
    """보통의 해 수익이 rate%(중앙값), 한 해의 흔들림이 위로 sd%일 때(로그로 셈) want에 닿는 비율(%). 앞날을 맞히는 값이 아니라 여유가 얼마나 되는지 보는 자."""
    g, s, rnd, hit = math.log(1 + rate / 100) / 12, math.log(1 + sd / 100) / math.sqrt(12), random.Random(seed), 0
    for _ in range(n):
        v = pool
        for m in range(start, at):
            v = v * math.exp(g + s * rnd.gauss(0, 1)) + added(p, m)
        hit += v >= want
    return 100 * hit / n


def monthly(p, today):
    """은퇴할 때 지금 가치로 today만큼 있으면 평생 다달이 얼마를 쓸 수 있나(지금 가치, 공적연금 포함)."""
    lo, hi = 0.0, 1e5
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if goal({**p, 'need': mid})['all'] <= today else (lo, mid)
    return lo


def segs(p):
    """은퇴 뒤 공적연금이 하나씩 더해지는 구간. 총액을 몰라도 셈할 수 있어 화면이 지금 값으로 이어 셈한다."""
    a = ym(p['retire'])
    seg, cut = [], sorted({a, *(ym(x['from']) for x in p['pensions'] if ym(x['from']) > a)})
    for i, m in enumerate(cut):
        pen = real_pension(p, m)
        seg.append({'from': text(m), 'to': text(cut[i + 1] - 1) if i + 1 < len(cut) else None, 'need': p['need'], 'pension': round(pen), 'own': round(max(0, p['need'] - pen))})
    return seg


def view(p, pool, now):
    """화면과 회의가 함께 읽는 한 벌. pool = 은퇴에 쓸 계좌의 지금 총액(만 원), now = 'YYYY-MM'."""
    s, a = ym(now), ym(p['retire'])
    if not goal(p)['all']:
        return {'now': now, 'pool': round(pool), 'goal_today': 0, 'reason': '공적연금만으로 목표를 채웁니다.'}
    g, up = goal(p, p.get('spend_to')), grow(p, a)
    have, want = pool / grow(p, s), g['all'] * up
    by = {}
    for y in p.get('by') or []:      # 목표 금액(지금 가치)에 그때까지 닿으려면
        by[y] = rate_for(p, pool, g['all'] * grow(p, ym(y)), ym(y), s)
    need = rate_for(p, pool, want, a, s)
    hit = next((text(m) for m in range(s, a + 1) if final(p, pool, p['target'], m, s) >= g['all'] * grow(p, m)), None)      # 목표 수익률로 가면 목표 금액에 닿는 때
    path = [{'at': text(m), 'then': round(v), 'today': round(v / grow(p, m))} for m in range(ym(f'{s // 12 + 1}-01'), a + 1, 12) for v in [final(p, pool, need, m, s)]] if need is not None else []
    rates = [{'rate': r, 'then': round(v), 'today': round(v / up), 'monthly': round(monthly(p, v / up)), 'pct': round(v / want * 100) if want else None} for r in p.get('rates') or [] for v in [final(p, pool, r, a, s)]]
    return {'now': now, 'pool': round(pool), 'goal_today': round(g['all']), 'goal_then': round(want), 'keep_today': round(g['keep']), 'bridge_today': round(g['bridge']),
            'done_pct': round(have / g['all'] * 100, 1), 'left_today': round(max(0, g['all'] - have)), 'need_rate': need and round(need, 1), 'need_rate_no_add': (lambda r: r and round(r, 1))(rate_for({**p, 'adds': []}, pool, want, a, s)), 'rates': rates, 'by': {k: v and round(v, 1) for k, v in by.items()},
            'at_target': {'rate': p['target'], 'hit': hit, 'then': round(final(p, pool, p['target'], a, s)), 'pct': round(final(p, pool, p['target'], a, s) / want * 100)},
            'spend_today': round(g['spend']) if 'spend' in g else None, 'spend_rate': (lambda r: r and round(r, 1))(rate_for(p, pool, g['spend'] * up, a, s)) if 'spend' in g else None,
            'segments': segs(p), 'path': path, 'chance': {str(r): round(chance(p, pool, want, a, s, r, p['sd'])) for r in p.get('medians') or []}}


def kid(k, pool, now):
    """아이 하나의 목표(goal 만 원, at까지). 물가는 셈하지 않는다(석스님이 그때의 금액으로 정하심). 증여는 확정이 아니라 따로 둔다."""
    s, a, g = ym(now), ym(k['at']), k.get('gift')
    rate = lambda adds: (lambda r: r and round(r, 1))(rate_for({'adds': adds}, pool, k['goal'], a, s))   # noqa: E731
    return {'pool': round(pool), 'goal': k['goal'], 'at': k['at'], 'done_pct': round(pool / k['goal'] * 100, 1), 'left': round(max(0, k['goal'] - pool)), 'need_rate': rate([]),
            'with_gift': rate([{'from': g['at'], 'to': text(ym(g['at']) + 1), 'per_year': g['man'] * 12}]) if g else None}


def all_of(goals, worth, now, mute=()):
    """화면에 실을 한 벌. worth = {계좌: 총액(만 원) 또는 None 모름}. 하나라도 모르면 그 셈은 내지 않고 이유를 적는다(일부만 더해 달성률이 낮게 나오지 않게)."""
    p, out = goals['plan'], {}
    gone = [a for a in p['accounts'] if worth.get(a) is None]
    out['retire'] = {'reason': '시세나 환율이 빠졌거나 사고파신 뒤의 현금이 적히지 않은 계좌가 있어 지금 총액을 셈하지 못했습니다.', 'gone': gone, 'segments': segs(p), **({} if mute else {'accounts': p['accounts']})} if gone else {**view(p, sum(worth[a] for a in p['accounts']), now), 'assume': {k: p.get(k) for k in ('base', 'retire', 'need', 'infl', 'div', 'tax', 'pension_cut', 'cut', 'pensions', 'adds')}}
    out['kids'] = {a: kid(k, worth[a], now) if worth.get(a) is not None else {'reason': '총액을 셈하지 못했습니다.'} for a, k in (goals.get('kids_plan') or {}).items()}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--pool', type=float, required=True)
    ap.add_argument('--now', required=True)
    a = ap.parse_args()
    with open(os.path.join(a.ledger, 'wealth', 'acct', 'goals.json'), encoding='utf-8') as f:
        print(json.dumps(view(json.load(f)['plan'], a.pool, a.now), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
