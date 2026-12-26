#!/usr/bin/env python3
"""근거로 설득하는 전망 글(석스님, 2026-12-23). 방향 하나를 먼저 정하고, 그렇게 정한 까닭을 숫자와 그림으로 보인다.

  FORE_ZIP=시세.zip python3 core/fore/case/case.py 2026-12-21     core/fore/case/<기준일>.json(원고) → outlook/case/<기준일>.json(화면이 읽는 것)

원고의 숫자는 {이름} 자리표시로만 쓴다. 채우는 곳은 셋뿐이다.
  시세와 공식 통계에서 이 코드가 센 값(count) / 낸 예보의 확률(p_물음_기한, b_는 평소 비율) / 원고의 facts(남이 발표한 값, 출처 번호와 함께)
모르는 이름이 나오면 멈춘다. 낸 확률은 여기서 바꾸지 못한다.
"""
import csv, io, json, os, re, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
Z = zipfile.ZipFile(os.environ.get('FORE_ZIP', '/mnt/project-files/fore_data.zip'))
# 미국의 침체(NBER가 정한 시작 달과 끝 달). 침체가 아니었다는 것은 지나고 나서야 안다
NBER = ['1953-07 1954-05', '1957-08 1958-04', '1960-04 1961-02', '1969-12 1970-11', '1973-11 1975-03', '1980-01 1980-07', '1981-07 1982-11', '1990-07 1991-03', '2001-03 2001-11', '2007-12 2009-06', '2020-02 2020-04']
REC = [(np.datetime64(a + '-01'), np.datetime64(b + '-01')) for a, b in (x.split() for x in NBER)]
YEAR = np.timedelta64(365, 'D')


def josa(s):
    """숫자 뒤의 토씨를 읽는 소리에 맞춘다(17로, 36으로, 8,400을, 7,819를)."""
    def one(m):
        n, w = m[1], m[2]; end = n in '013678'
        pair = {'으로': ('으로', '로'), '로': ('으로', '로'), '이': ('이', '가'), '가': ('이', '가'), '을': ('을', '를'), '를': ('을', '를'), '은': ('은', '는'), '는': ('은', '는'), '과': ('과', '와'), '와': ('과', '와')}[w]
        return n + pair[0 if end and not (pair[1] == '로' and n in '178') else 1]
    return re.sub(r'(\d)(으로|로|이|가|을|를|은|는|과|와)(?=[\s,.]|$)', one, s)


def px(name, asof, col='close'):
    """→ (날짜, 값). 기준일 뒤의 값은 읽지 않는다."""
    R = [(r['date'], float(r[col])) for r in csv.DictReader(io.TextIOWrapper(Z.open(f'y/{name}.csv'))) if r['date'] <= asof and r[col]]
    return np.array([a for a, _ in R], 'datetime64[D]'), np.array([b for _, b in R])


def fred(name, asof):
    R = [r for r in csv.reader(io.TextIOWrapper(Z.open(f'f/{name}.csv')))][1:]; R = [(a, float(b)) for a, b in R if a <= asof and b not in ('', '.')]
    return np.array([a for a, _ in R], 'datetime64[D]'), np.array([b for _, b in R])


def rebounds(d, x):
    """1950년부터, 옛 최고에서 10% 넘게 빠진 뒤 빠진 폭의 절반(49%)을 되찾은 날. 그 뒤 저점을 다시 깨면 새 반등으로 다시 센다."""
    i0 = int(np.searchsorted(d, np.datetime64('1950-01-01'))); pk, low, st, out = x[i0], None, 0, []
    for i in range(i0, len(x)):
        v = x[i]
        if v >= pk:
            pk, low, st = v, None, 0; continue
        if low is None or v < low:
            low = v; st = (1 if low / pk - 1 <= -.10 else 0) if st == 2 else st
        if st == 0 and low / pk - 1 <= -.10:
            st = 1
        if st == 1 and v >= low + (pk - low) * .49:
            out.append((i, pk, low)); st = 2
    return out


def count(asof, F):
    """코드가 세는 값과 그림. F: 원고의 facts(숫자만)."""
    N, G = {}, {}; d, x = px('_GSPC', asof); last = x[-1]; f = lambda v, k=0: f'{v:,.{k}f}'  # noqa: E731
    N['spx'] = f(last); pk = x[-252:].max(); N['peak'] = f(pk); N['to_peak'] = f((pk / last - 1) * 100, 1); low = x[int(np.argmax(x == pk)):].min(); N['low'] = f(low); N['half'] = f((last - low) / (pk - low) * 100)
    # 1. 반등 뒤의 1년: 침체가 있었나
    E = [(i, p, l) for i, p, l in rebounds(d, x) if i + 252 < len(x)]; R = []
    for i, p, l in E:
        w = x[i + 1:i + 253]; a, b = d[i], d[i + 252]
        kind = 'in' if any(s <= a <= e for s, e in REC) else 'new' if any(a < s <= b for s, _ in REC) else 'no'
        hi = np.nonzero(x[i:] > p)[0]; R.append({'t': str(a), 'v': round(float(w[-1] / x[i] - 1) * 100, 1), 'k': kind, 'broke': bool(w.min() < l), 'to_high': int(hi[0]) if len(hi) else 10 ** 6})
    N['reb_n'] = f(len(R))
    for k in ('no', 'in', 'new'):
        S = [r for r in R if r['k'] == k]; N[f'reb_{k}_n'], N[f'reb_{k}_up'], N[f'reb_{k}_broke'] = f(len(S)), f(sum(r['v'] > 0 for r in S)), f(sum(r['broke'] for r in S)); N[f'reb_{k}_med'] = f(np.median([r['v'] for r in S]), 0)
        F[f'q_{k}'] = sum(r['v'] > 0 for r in S) / len(S)
    G['rebound'] = {'kind': 'dots', 'unit': '%', 'zero': 0, 'xlabel': '1년 뒤 S&P 500', 'groups': [{'name': n, 'hot': h, 'n': int(N[f'reb_{k}_n']), 'up': int(N[f'reb_{k}_up']), 'items': [{'t': r['t'], 'v': r['v']} for r in R if r['k'] == k]} for k, n, h in (('no', '침체가 오지 않은 때', False), ('in', '이미 침체 중이던 때', False), ('new', '1년 안에 침체가 온 때', True))]}
    H = {k: sum(r['to_high'] <= n for r in R) for k, n in (('1m', 21), ('3m', 61), ('6m', 126), ('1y', 252))}
    for k, v in H.items():
        N[f'high_{k}'] = f(v)
    G['newhigh'] = {'kind': 'bars', 'unit': '번', 'of': len(R), 'items': [{'k': n, 'v': H[k], 'hot': k == '3m'} for k, n in (('1m', '한 달 안'), ('3m', '석 달 안'), ('6m', '여섯 달 안'), ('1y', '1년 안'))]}
    # 2. 해고: 침체가 시작된 달의 신규 실업수당(4주 평균)이 지난 2년 최저보다 얼마나 늘어 있었나
    t, c = fred('ICSA', asof); m = np.convolve(c, np.ones(4) / 4, 'valid'); t = t[3:]; lo = np.array([m[max(0, i - 103):i + 1].min() for i in range(len(m))]); g = m / lo - 1
    B = []
    for s, _ in REC:
        i = int(np.searchsorted(t, s, 'right')) - 1
        if i >= 103:
            B.append({'k': str(s)[:4], 'v': round(float(g[i]) * 100, 1)})
    N['claims'] = f(m[-1] / 1e4, 1); N['claims_up'] = f(g[-1] * 100); N['claims_min'], N['claims_max'] = f(min(b['v'] for b in B)), f(max(b['v'] for b in B)); N['claims_rec_n'] = f(len(B)); N['claims_line'] = f(m[-1] * 1.15 / 1e4, 1); N['claims_pct'] = f((m <= m[-1]).mean() * 100, 1)
    G['claims'] = {'kind': 'bars', 'unit': '%', 'items': B + [{'k': '지금', 'v': round(float(g[-1]) * 100, 1), 'hot': True}]}
    near = [(a, any(a < s <= a + YEAR for s, _ in REC)) for a, v in zip(t[103:], g[103:]) if v <= .03 and a <= t[-1] - YEAR]; every = [any(a < s <= a + YEAR for s, _ in REC) for a in t[103:] if a <= t[-1] - YEAR]
    N['rec_near'], N['rec_all'] = f(np.mean([y for _, y in near]) * 100), f(np.mean(every) * 100)
    ev, prev = [], None
    for i in range(104, len(t)):
        if g[i] >= .15 > g[i - 1] and t[i] <= t[-1] - YEAR and (prev is None or t[i] - prev > YEAR):
            ev.append(t[i]); prev = t[i]
    hit = sum(any(-90 <= int((s - a) / np.timedelta64(1, 'D')) <= 365 for s, _ in REC) for a in ev); N['cross_n'], N['cross_hit'] = f(len(ev)), f(hit); F['q_cross'] = hit / len(ev)
    # 3. 이익은 늘고 금리는 오른 해
    e = json.load(open(os.path.join(HERE, 'eps.json')))['dec']; Y = np.array([str(a)[:4] for a in d]); yr = {y: float(x[Y == y][-1]) for y in sorted(set(Y))}; ft, fv = fred('FEDFUNDS', asof); ff = {str(a)[:4]: b for a, b in zip(ft, fv) if str(a)[5:7] == '12'}; P = {'hike': [], 'free': []}
    for y in range(1955, int(asof[:4])):
        a, b = str(y - 1), str(y)
        if a in e and b in e and e[b] / e[a] - 1 >= .08:
            P['hike' if ff[b] - ff[a] >= .5 else 'free'].append({'k': b, 'a': round((e[b] / e[a] - 1) * 100, 1), 'b': round((yr[b] / yr[a] - 1) * 100, 1)})
    for k, S in P.items():
        N[f'{k}_n'], N[f'{k}_up'], N[f'{k}_less'], N[f'{k}_med'], N[f'{k}_eps'] = f(len(S)), f(sum(s['b'] > 0 for s in S)), f(sum(s['b'] < s['a'] for s in S)), f(np.median([s['b'] for s in S])), f(np.median([s['a'] for s in S]))
    N['hike_more'] = f(len(P['hike']) - int(N['hike_less']))
    F['q_hike'] = sum(s['b'] > 0 for s in P['hike']) / len(P['hike']); G['hike'] = {'kind': 'pair', 'unit': '%', 'al': '이익', 'bl': '주가', 'items': [{'name': f'{n} {len(P[k])}번', 'a': round(float(np.median([s['a'] for s in P[k]])), 1), 'b': round(float(np.median([s['b'] for s in P[k]])), 1), 'hot': k == 'hike'} for k, n in (('hike', '금리 인상'), ('free', '그 밖의'))]}
    # 4. 내년 말 지수 = 그때 보는 다음 해 이익 × 값(PER)
    fwd = F['fs_px'] / F['pe_now']; pe = last / fwd; N['fwd'] = f(fwd); N['pe_today'] = f(pe, 1); N['pe_even'] = f(last / F['eps28'], 1); N['pe_even_drop'] = f((1 - last / F['eps28'] / pe) * 100); tgt = F['eps28'] * pe; N['target'] = f(round(tgt, -2)); N['target_up'] = f((round(tgt, -2) / last - 1) * 100, 0)
    rows = [F['eps27'], (F['eps27'] + F['eps28']) // 2, F['eps28']]; cols = [15, 16, round(pe, 1), 19]
    G['grid'] = {'kind': 'grid', 'unit': '', 'base': round(last), 'rows': [f'{n} {r:.0f}달러' for r, n in zip(rows, ('증가 멈춤', '절반만 증가', '전망치 달성'))], 'cols': [f'{n} {c_:g}배' for c_, n in zip(cols, ('크게 하락', '소폭 하락', '현재', '9월 말'))], 'cells': [[int(round(r * (pe if j == 2 else c_), -1)) for j, c_ in enumerate(cols)] for r in rows], 'mark': {'row': 2, 'col': 2}, 'corner': '2028년 이익 / PER'}
    # 도중에 저점을 다시 깬 비율, 빌리는 값, 공포지수의 두 달
    G['broke'] = {'kind': 'bars', 'unit': '%', 'items': [{'k': n, 'v': round(100 * int(N[f'reb_{k}_broke']) / int(N[f'reb_{k}_n'])), 'hot': k == 'no'} for k, n in (('no', '침체가 오지 않은 때'), ('in', '이미 침체 중이던 때'), ('new', '1년 안에 침체가 온 때'))], 'cap': '절반을 회복한 뒤 1년 안에 직전 저점을 다시 깬 비율'}
    rt, rv = fred('DFII10', asof); ym = {}
    for a, b in zip(rt, rv):
        ym.setdefault(str(a)[:7], []).append(b)
    if rv[(rt >= np.datetime64('2009-01-01')) & (rt < np.datetime64('2026-01-01'))].max() >= rv[-1]:
        raise SystemExit('물가를 뺀 금리: 2009~2025년 최고라는 문장을 고칠 것')
    N['real10'] = f(rv[-1], 2); G['real'] = {'kind': 'line', 'unit': '%', 'series': [{'name': '10년 만기 실질금리', 'hot': True, 'points': [[k, round(float(np.mean(v)), 2)] for k, v in ym.items()]}], 'cap': '월평균, 2003년부터'}
    N['y10'] = f(fred('DGS10', asof)[1][-1], 2)
    # 5. 확률의 셈
    r = F['rec27'] / 100; hi, lo_ = r * F['q_new'] + (1 - r) * F['q_no'], r * F['q_new'] + (1 - r) * F['q_hike']; N['m_hi'], N['m_lo'] = f(hi * 100), f(lo_ * 100); k = F['q_cross']; N['m_cross'] = f((k * F['q_new'] + (1 - k) * (F['q_no'] + F['q_hike']) / 2) * 100)
    # 6. 9월 말부터 누가 내렸나
    I = []
    for s, n in (('SMH', '반도체'), ('SPY', 'S&P 500'), ('RSP', 'S&P 500 동일가중'), ('XLP', '필수소비재')):
        dd, a = px(s, asof, 'adjclose'); b = a[dd <= np.datetime64(F['q_start'])][-1]; v = (a[-1] / b - 1) * 100; I.append({'k': n, 'v': round(float(v), 1), 'hot': s == 'SMH'}); N['since_' + s] = f(abs(v), 1); _, c_ = px(s, asof); N['back_' + s] = f((c_[-252:].max() / c_[-1] - 1) * 100)
    G['who'] = {'kind': 'bars', 'unit': '%', 'items': I}
    # 7. 공포지수: 막 가라앉은 뒤와 줄곧 잔잔하던 뒤
    dv, v = px('_VIX', asof); mid = int(v[-1] + .5); N['vix_lo'], N['vix_hi'] = f(mid - 1), f(mid + 1); ok = [i for i in range(22, len(v) - 21) if mid - 1 <= v[i] <= mid + 1 and dv[i] >= np.datetime64('1990-02-01')]; hitv = lambda S: 100 * np.mean([v[i + 1:i + 22].max() >= 20 for i in S]); hot = [i for i in ok if v[i - 21:i].max() >= 24]; calm = [i for i in ok if v[i - 21:i].max() < 20]  # noqa: E731
    if v[-22:-1].max() < 24:
        raise SystemExit('공포지수가 막 가라앉았다는 문장을 고칠 것')
    clumps = lambda S: sum(1 for j, i in enumerate(S) if j == 0 or dv[i] - dv[S[j - 1]] > np.timedelta64(30, 'D'))  # noqa: E731
    N['vix'] = f(v[-1]); N['vix_top'] = f(v[-24:].max()); N['vix_hot'], N['vix_calm'], N['vix_n'] = f(hitv(hot)), f(hitv(calm)), f(clumps(hot))
    G['vixline'] = {'kind': 'line', 'unit': '', 'series': [{'name': '공포지수', 'hot': True, 'points': [[str(a), round(float(b), 1)] for a, b in zip(dv[-45:], v[-45:])]}], 'lines': [{'name': '20', 'v': 20}]}
    G['vix'] = {'kind': 'bars', 'unit': '%', 'items': [{'k': '한 달 내내 안정된 뒤', 'v': round(hitv(calm))}, {'k': '급락한 직후(현재)', 'v': round(hitv(hot)), 'hot': True}]}
    return N, G


def build(asof):
    src = json.load(open(os.path.join(HERE, asof + '.json'), encoding='utf-8')); log = json.load(open(os.path.join(HUB, 'core', 'fore', 'log', asof + '.json'), encoding='utf-8')); F = {k: v['v'] for k, v in src['facts'].items()}; N, G = count(asof, F)
    for k, v in src['facts'].items():
        N[k] = N.get(k) if k == 'real10' else v.get('s') or (f'{v["v"]:,}' if isinstance(v['v'], (int, float)) else v['v'])
    P = {}
    for it in log['items']:
        P[it['id'].split('/')[-1]] = it; n = it['id'].split('/')[-1].replace('.', '_'); N['p_' + n], N['n_' + n] = f'{it["p"] * 100:.0f}', f'{(1 - it["p"]) * 100:.0f}'
        if it.get('base') is not None:
            N['b_' + n] = f'{it["base"] * 100:.0f}'
    # 이번 호에서 기자에게 다시 묻지 않은 전망은 앞 호의 확률을 그대로 쓴다(원고의 keep: 앞 호의 날짜). 이름은 p0_, b0_로 시작한다
    K = {}
    if src.get('keep'):
        for it in json.load(open(os.path.join(HUB, 'core', 'fore', 'log', src['keep'] + '.json'), encoding='utf-8'))['items']:
            q = it['id'].split('/')[-1]; K[q] = it; n = q.replace('.', '_'); N['p0_' + n] = f'{it["p"] * 100:.0f}'
            if it.get('base') is not None:
                N['b0_' + n] = f'{it["base"] * 100:.0f}'
    used = set()

    def fill(o):
        if isinstance(o, str):
            def one(m):
                if m[1] not in N:
                    raise SystemExit(f'모르는 숫자 이름: {m[1]} (글: {o[:40]})')
                used.add(m[1]); return N[m[1]]
            return josa(re.sub(r'\{(\w+)\}', one, o))
        return [fill(v) for v in o] if isinstance(o, list) else {k: fill(v) for k, v in o.items()} if isinstance(o, dict) else o
    out = []
    ids = {k: i + 1 for i, k in enumerate(src['sources'])}

    def figure(g):
        g = {**(G[g['use']] if 'use' in g else {}), **{k: v for k, v in g.items() if k != 'use'}}; cap = g.pop('cap', None)
        if cap:
            g['sub'] = cap
        for it in g.get('items', []):
            if 'k' in it:
                it['name'] = it.pop('k')
            if isinstance(it.get('v'), str):
                it['v'] = float(it['v'])
        return {**g, 'asof': g.get('asof', asof)}
    G = json.loads(json.dumps(G))
    for r in src['reports']:
        r = fill(r); st = r['stance']; q = (K if st.pop('keep', False) else P)[st.pop('q')]; st.update(p=q['p'], base=q.get('base'), due=q['due'], id=q['id'])
        for x in [*r['reasons'], r.get('road'), r['other']]:
            if x:
                x['src'] = [ids[k] for k in x['src']]; x['fig'] = figure(x['fig'])
        if r.get('math'):
            r['math'] = {'claim': r['math']['title'], 'rows': [{'what': m['k'], 'v': m['v'], 'how': m['how']} for m in r['math']['rows']], 'text': ['%s: %s.' % (m['k'], m['how']) for m in r['math']['rows']]}
        r['turn'] = [{'what': t['what'], 'now': t['now'], 'line': t['line'], 'p': int(t['then']) / 100, 'text': t['why'] + '.'} for t in r['turn']]
        if r['kind'] == 'year':
            r['views'] = [{'name': v['name'], 'num': f'{v["num"]:,}', 'date': v['date'], 'view': '%.0f%% %s' % (abs(v['num'] / float(N['spx'].replace(',', '')) - 1) * 100, '상승' if v['num'] > float(N['spx'].replace(',', '')) else '하락')} for v in src['views']]; r['views_text'] = fill(src['views_text'])
        r['sources'] = [{'name': s['name'], 'url': s['url']} for s in src['sources'].values()]; out.append(r)
    dst = os.path.join(HUB, 'outlook', 'case', asof + '.json'); os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump({'schema': 'fore.case/1', 'asof': asof, 'cases': out}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(dst, len(out), '편'); idle = [k for k in src['facts'] if k not in used and k not in ('fs_px', 'pe_now', 'q_start', 'real10')]
    if idle:
        print('글에 쓰지 않은 facts:', idle)
    return N


if __name__ == '__main__':
    N = build(sys.argv[1] if len(sys.argv) > 1 else '2026-12-21')
    if '-v' in sys.argv:
        print(json.dumps({k: v for k, v in N.items() if k[:2] not in ('p_', 'b_', 'n_')}, ensure_ascii=False))
