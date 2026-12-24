#!/usr/bin/env python3
"""전망 탭의 「확률」「기자단과 채점」에 들어갈 글(석스님, 2026-12-23 "이해가 되고 설득이 되어야 의미를 가진다").

  FORE_ZIP=시세.zip python3 core/fore/case/why.py 2026-12-21     why-<기준일>.json(원고) → outlook/case/why-<기준일>.json

낸 확률과 평소 비율은 로그에서만 읽고, 과거 비율은 여기서 센다. 원고의 {이름}이 모르는 이름이면 멈춘다.
과거 비율은 이유를 보여 주려고 센 것이지 확률을 만든 식이 아니다. "이 근거가 몇 %포인트 올렸다"고 쓰지 않는다.
"""
import json, os, re, sys
import numpy as np
from case import HUB, josa, px, rebounds

sys.path.insert(0, os.path.join(HUB, 'core', 'fore'))
from engine import sessions  # noqa: E402
START = np.datetime64('1985-01-01')
f = lambda v, k=0: f'{v:,.{k}f}'  # noqa: E731


def times(d, S, gap=90):
    """가까운 날끼리 묶어 서로 다른 때가 몇 번인지."""
    return sum(1 for j, i in enumerate(S) if j == 0 or d[i] - d[S[j - 1]] > np.timedelta64(gap, 'D'))


def drops(d, x, days, level):
    """아무 날에나 출발해 days 거래일 안에 level(-.062 같은 비율)까지 내려간 비율. 변동성과 200일 평균으로 나눠 센다."""
    r = np.diff(np.log(x), prepend=np.nan); vol = np.full(len(x), np.nan); gap = np.full(len(x), np.nan)
    for i in range(199, len(x)):
        vol[i] = r[i - 59:i + 1].std() * 252 ** .5 * 100; gap[i] = x[i] / x[i - 199:i + 1].mean() - 1
    I = [i for i in range(260, len(x) - days) if d[i] >= START]; hit = {i: x[i + 1:i + days + 1].min() / x[i] - 1 <= level for i in I}
    p = lambda S: 100 * np.mean([hit[i] for i in S]); a, b = np.quantile([vol[i] for i in I], [1 / 3, 2 / 3])  # noqa: E731
    hold = [i for i in I if (gap[i - 4:i + 1] >= .01).all()]   # 닷새 내리 200일 평균보다 1% 넘게 위(하루 이틀의 등락에 흔들리지 않게)
    near = [i for i in I if abs(vol[i] / vol[-1] - 1) < .2]
    return {'all': p(I), 'calm': p([i for i in I if vol[i] < a]), 'mid': p([i for i in I if a <= vol[i] < b]), 'rough': p([i for i in I if vol[i] >= b]), 'above': p([i for i in I if gap[i] >= 0]), 'below': p([i for i in I if gap[i] < 0]),
            'hold': p(hold), 'near': p(near), 'near_n': times(d, near), 'top': 100 * np.mean([vol[i] >= vol[-1] for i in I]), 'ma': x[-200:].mean(), 'is_rough': bool(vol[-1] >= b), 'is_below': bool(gap[-1] < 0), 'near_years': sorted({str(d[i])[:4] for i in near})}


def count(asof, L, sure=None, ask=None):
    """sure: 원고가 서 있는 전제 {spx: above|below, semi: above|below}. 시세와 다르면 멈춘다(문장이 틀린 채 나가지 않게)."""
    sure = {'spx': 'below', 'semi': 'below', **(sure or {})}
    N = {}; d, x = px('_GSPC', asof); ds, xs = px('SMH', asof)
    # ask: 어느 물음의 하락 폭과 기간으로 셀지. 원고에 없으면 첫 호의 물음(여섯 달 저점, 석 달 20%)
    if ask:
        def one(day, p, q):
            q = L[q]; return drops(day, p, sessions(asof, q['due']), q['resolve']['level'] / p[-1] - 1)
        A, B = one(d, x, ask['spx']), one(ds, xs, ask['semi'])
        for n, p, q in (('nl', x, ask['spx']), ('sd', xs, ask['semi'])):
            N[n + '_drop'] = f(-(L[q]['resolve']['level'] / p[-1] - 1) * 100)
    else:
        A = drops(d, x, 126, L['spx_newlow.6m']['resolve']['level'] / x[-1] - 1); B = drops(ds, xs, 63, -.2)
    if not A['is_rough'] or any(S['is_below'] != (sure[k] == 'below') for k, S in (('spx', A), ('semi', B))):
        raise SystemExit(f'변동성이나 200일 평균의 위아래가 원고의 전제({sure})와 다르다. 문장을 고칠 것')
    for n, S in (('nl', A), ('sd', B)):
        N.update({f'{n}_{k}': f(v) for k, v in S.items() if isinstance(v, (int, float, np.floating))})
    E = [(i, l) for i, _, l in rebounds(d, x) if i + 126 < len(x)]; k = sum(x[i + 1:i + 127].min() < l for i, l in E); N['reb_n'], N['reb_broke'], N['reb_pct'] = f(len(E)), f(k), f(100 * k / len(E))
    # 석 달 동안 시장보다 10% 넘게 뒤진 뒤의 석 달(배당 포함)
    a, xa = px('SMH', asof, 'adjclose'); b, xb = px('SPY', asof, 'adjclose'); m = dict(zip(b, xb)); r = np.array([v / m[t] for t, v in zip(a, xa)]); I = [i for i in range(63, len(r) - 63) if r[i] / r[i - 63] - 1 < -.10]
    if r[-1] / r[-64] - 1 >= -.10:
        raise SystemExit('반도체가 석 달 동안 크게 뒤졌다는 문장을 고칠 것')
    F = np.array([r[i + 63] / r[i] - 1 for i in I]); N['lag_win'], N['lag_n'], N['lag_lo'], N['lag_hi'] = f(100 * np.mean(F > 0)), f(times(a, I)), f(-100 * np.quantile(F, .1)), f(100 * np.quantile(F, .9))
    G = {'rough': [('변동성 낮음', A['calm'], 0), ('중간', A['mid'], 0), ('높음(현재)', A['rough'], 1)], **{n: [('200일 평균 위' + '(현재)' * (not S['is_below']), S['above'], not S['is_below']), ('200일 평균 아래' + '(현재)' * S['is_below'], S['below'], S['is_below'])] for n, S in (('spx200', A), ('semi200', B))}}
    return N, {k: {'kind': 'bars', 'unit': '%', 'asof': asof, 'items': [{'name': n, 'v': round(float(v)), **({'hot': True} if h else {})} for n, v, h in S]} for k, S in G.items()}, B['near_years']


def many(by, log):
    """실제로 답한 기자의 수를 '여섯 명'처럼. 빠진 기자가 있는 물음에 여덟이라고 쓰지 않는다."""
    n = len({s['id'] for s in log['staff']} & set(by)); w = ('없음', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열'); return f'{w[n]} 명' if 0 < n < len(w) else f'{n}명'


def build(asof):
    here = os.path.dirname(os.path.abspath(__file__)); src = json.load(open(os.path.join(here, f'why-{asof}.json'), encoding='utf-8')); log = json.load(open(os.path.join(HUB, 'core', 'fore', 'log', asof + '.json'), encoding='utf-8'))
    L = {i['id'].split('/')[-1]: i for i in log['items']}; N, G, years = count(asof, L, src.pop('assume', None), src.pop('ask', None)); half = lambda v: f(int(v * 100 + .5))  # noqa: E731
    if src.get('keep'):      # 이번 호에서 다시 묻지 않은 전망은 앞 호의 확률을 그대로 쓴다(p0_, b0_)
        for i in json.load(open(os.path.join(HUB, 'core', 'fore', 'log', src.pop('keep') + '.json'), encoding='utf-8'))['items']:
            k = i['id'].split('/')[-1].replace('.', '_'); N['p0_' + k] = half(i['p'])
            if i.get('base') is not None:
                N['b0_' + k] = half(i['base'])
    for k, i in L.items():
        N['p_' + k.replace('.', '_')] = half(i['p'])
        N['n_' + k.replace('.', '_')] = many(i['by'], log)
        if i.get('base') is not None:
            N['b_' + k.replace('.', '_')] = half(i['base'])
        for w, v in i['by'].items():
            N[f'{w}_' + k.replace('.', '_')] = half(v); N[f'hit_{w}_' + k.replace('.', '_')], N[f'miss_{w}_' + k.replace('.', '_')] = f(100 * (1 - v) ** 2), f(100 * v ** 2)

    F = src['trust']['first']; done = [json.loads(x) for x in open(os.path.join(HUB, 'core', 'fore', 'settled.jsonl'), encoding='utf-8')] if src['trust']['scored'] else []; r = next((x for x in done if x['id'] == (F['id'] if F['id'][:4].isdigit() else f"{asof}/{F['id'].split('/')[-1]}")), None)
    if src['trust']['scored']:      # 첫 채점: 벌점은 채점 기록에서만 센다
        if r is None:
            raise SystemExit(f'채점 기록에 없는 예보: {F["id"]}. 앞 호의 것이면 "2026-12-21/pce_nov"처럼 호의 날짜까지 적을 것')
        old = json.load(open(os.path.join(HUB, 'core', 'fore', 'log', r['issued'] + '.json'), encoding='utf-8')); N['first_n'] = many(r['by'], old)      # 채점한 호의 명단으로 센다
        name = {'desk': '데스크', 'avg': N['first_n'] + '의 평균', **{x['id']: x['name'] for x in old['staff']}}; P = {'desk': r['p'], **r['by']}
        F.update(hit=r['hit'], value=r['value'], scores=sorted(({'by': k, 'name': name[k], 'p': v, 'score': round(100 * (v - r['hit']) ** 2, 1)} for k, v in P.items() if k in name), key=lambda x: x['score'])); N.update({'first_' + x['by']: f(x['score'], 1) for x in F['scores']})

    def fill(o):
        if isinstance(o, dict):
            if 'fig' in o and isinstance(o['fig'], dict) and 'use' in o['fig']:
                g = o['fig']; o = {**o, 'fig': {**G[g['use']], **{k: v for k, v in g.items() if k != 'use'}}}
            return {k: fill(v) for k, v in o.items()}
        if isinstance(o, list):
            return [fill(v) for v in o]
        if isinstance(o, str) and '{' in o:
            return josa(re.sub(r'\{(\w+)\}', lambda m: N[m[1]], o))
        return o
    out = fill(src); ids = [s['id'] for s in out['split']]
    for s in out['split']:
        i = L[s.pop('key')]; w = {k: v for k, v in i['by'].items() if k in {r['id'] for r in log['staff']}}; s['p'] = i['p']; s['all'] = [{'by': k, 'p': v} for k, v in sorted(w.items(), key=lambda t: t[1])]
        for side in ('lo', 'hi'):
            s[side]['p'] = w[s[side]['by']]
    due = {}
    for i in log['items']:
        due[i['due']] = due.get(i['due'], 0) + 1
    out['trust']['due'] = [{'d': k, 'n': v} for k, v in sorted(due.items())]; assert len(set(ids)) == len(ids)
    p = os.path.join(HUB, 'outlook', 'case', f'why-{asof}.json'); json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return out, N, years


if __name__ == '__main__':
    o, N, y = build(sys.argv[1])
    print('만듦', len(o['odds']), len(o['split']))
    if '-v' in sys.argv:
        print({k: v for k, v in N.items() if k[:3] in ('nl_', 'sd_', 'reb', 'lag')}, y)
