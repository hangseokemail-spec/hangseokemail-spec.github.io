#!/usr/bin/env python3
"""python3 core/fore/tests/test_fore.py : 지어낸 시세로 예보·채점·몫 계산을 끝까지 돌려 본다. 바깥 자료를 쓰지 않는다."""
import copy, json, math, os, re, sys, tempfile, warnings
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import engine as e, odds  # noqa: E401,E402
warnings.simplefilter('ignore')


def fake(seed=0, end='2027-07-30'):
    r = np.random.default_rng(seed); d = np.arange('1998-01-01', end, dtype='datetime64[D]'); d = d[np.is_busday(d)]; n = len(d)
    v = .009 * np.exp(np.convolve(r.normal(0, .12, n), .97 ** np.arange(300))[:n]); m = r.standard_t(5, n) * v * .75 + .0003
    px = {t: 100 * np.exp(np.cumsum(m + (0 if t in ('^GSPC', 'SPY') else 1) * r.normal(0, .008, n))) for t in e.tickers()}
    px['^VIX'] = v * math.sqrt(252) * 100; px['^TNX'] = 4 + np.sin(np.arange(n) / 400) + np.cumsum(r.normal(0, .02, n)) * .1; px['^IRX'] = px['^TNX'] - 1
    w = odds.World(d, px); w.stale = []
    return w


def cut(w, day):
    k = w.d <= np.datetime64(day); x = odds.World(w.d[k], {t: v[k] for t, v in w.px.items()}); x.stale = []
    return x


def main():
    e.LOG = tempfile.mkdtemp(); e.HERE = tempfile.mkdtemp(); full = fake(); w = cut(full, '2026-12-21'); today = '2026-12-22'
    # 1. 앞날을 보지 않는다: 뒤의 시세를 잘라도 그날의 확률이 같다
    t = [len(w.d) - 1]
    for q in e.BANK['questions']:
        for g in (odds.CLIMO, odds.SCALED, {'gamma': .5, 'vol': 'mix', 'feats': ['fear', 'mkt_dd'], 'bw': .7, 'half': 15., 'lam': .15}):
            a, b = odds.prob(w, q, 63, t, g)[0][0], odds.prob(full, q, 63, t, g)[0][0]
            assert abs(a - b) < 1e-6, (q['id'], a, b)
    # 2. 예보를 내면 확률이 0과 1 사이, 닿는 예보는 기한이 길수록 줄지 않고, 시나리오의 합은 1
    x = {'kind': '정식', 'headline': '저점 {spx_newlow.6m}, 평소 {spx_up.1w:평소}', 'press': {'a': {'p': {'ev': .2, 'spx_up.1m': .7}}, 'b': {'p': {'ev': .4, 'spx_up.1m': .5}}}, 'void': {'gone': {'why': '이미 끝난 일', 'at': '2026-12-09'}},
         'events': [{'id': 'ev', 'title': '사건', 'short': '사건', 'due': '2027-01-13', 'h': '1m', 'group': '경기', 'tone': 'bad', 'impact': 3, 'resolve': {'type': 'hand', 'how': ''}, 'market': .4, 'why': '', 'prepare': '', 'flip': ''}]}
    x['events'].append({**x['events'][0], 'id': 'gone', 'short': '끝난 일'})
    d = e.issue(w, today, x); by = {i['id'].split('/')[1]: i for i in d['items']}
    assert all(0 < i['p'] < 1 for i in d['items']) and '{' not in d['headline']
    for q in {i['q'] for i in d['items'] if i['fam'] == 'touch'}:
        p = [by[f'{q}.{h}']['p'] for h in ('1w', '1m', '3m', '6m', 'ye') if f'{q}.{h}' in by]; assert p == sorted(p), (q, p)
    assert abs(sum(s['p'] for s in d['scenarios']) - 1) < .005 and 'ev' in by and .3 < by['ev']['p'] < .4 and 'gone' not in by and by['ev']['by']['a'] == .2
    assert [i['score'] for i in d['items']] == sorted((i['score'] for i in d['items']), reverse=True)
    # 3. 낸 예보는 다시 낼 수 없다
    try:
        e.issue(w, today); raise AssertionError('두 번 냄')
    except SystemExit:
        pass
    # 4. 기한 전에는 가르지 않고, 지나면 손으로 센 것과 같다
    before = e.settle(w, today); assert not before
    json.dump({f'{d["asof"]}/ev': {'hit': 0, 'at': '2027-01-13', 'value': 3.2}}, open(os.path.join(e.HERE, 'manual.json'), 'w'))
    got = {r['id'].split('/')[1]: r for r in e.settle(full, '2027-07-30')}; ripe = sum(i['due'] <= '2027-07-30' for i in d['items']); early = [r for r in got.values() if r['due'] > '2027-07-30']
    assert len(got) - len(early) == ripe + 2 * len(d['sectors']) and all(r['hit'] == 1 for r in early)     # 기한 전에는 닿은 것만
    s = full.px['^GSPC'][(full.d > np.datetime64('2026-12-21')) & (full.d <= np.datetime64('2027-06-21'))]; now = w.px['^GSPC'][-1]
    assert got['spx_dd10.6m']['hit'] == int(s.min() <= now * .9 + 1e-3) and got['spx_up.6m']['hit'] == int(s[-1] > now) and got['ev']['hit'] == 0
    assert not e.settle(full, '2027-07-30')     # 한 번 가른 것은 다시 세지 않는다
    # 5. 잘 맞힌 예보자의 몫이 커지고, 일찍 닿은 것은 기한 전에 세지 않는다
    rows = [{'id': str(i), 'q': f'q{i}', 'h': '1m', 'fam': 'event', 'issued': '2026-12-21', 'due': '2027-01-21', 'at': '2027-01-05', 'hit': 1, 'p': .6, 'base': None, 'by': {'avg': .9, 'market': .3}} for i in range(3)]
    c = e.weigh(rows, '2027-01-22')['event']; assert abs(c['market'] / c['avg'] - 2.5) < .01     # 26호가 채점되기 전에는 처음 몫 그대로
    keep, e.RULES['wait'] = e.RULES['wait'], 0
    a, b = e.weigh(rows, '2027-01-10')['event'], e.weigh(rows, '2027-01-22')['event']
    assert abs(a['market'] / a['avg'] - 2.5) < .01 and b['market'] / b['avg'] < 1 and abs(sum(b.values()) - 1) < .01; e.RULES['wait'] = keep
    # 6. 화면 자료와 통합 PB 자료
    e.OUT = tempfile.mkdtemp(); e.PAPER = tempfile.mkdtemp(); D = e.build(full, '2027-07-30'); S = json.load(open(os.path.join(e.OUT, 'list.json')))
    assert D['record']['n'] == ripe and D['record']['sectors']['n'] == 2 * len(d['sectors']) and S['schema'] == 'pb.forecast/1' and len(S['rows']) == len(d['items'])
    assert copy.deepcopy(d['items'][0])['id'] == D['issue']['items'][0]['id']
    # 6-2. 남보다 먼저: 다른 이들이 과거 비율에 머물 때 혼자 옮긴 말만 세고, 헛경보는 벌점이 된다
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'desk')); sys.modules.pop('desk', None); import desk as dk  # noqa: E702
    a, b, c = [x['id'] for x in dk.staff()['staff']][:3]; mk = lambda p, hit: {'by': {a: p, b: .3, c: .3}, 'base': .3, 'fam': 'event', 'hit': hit}  # noqa: E731
    g = dk.ahead([mk(.6, 1), mk(.6, 0), mk(.35, 1)], a); assert g['first'] == 2 and g['right'] == 1 and abs(g['gain'] - (.33 - .27) / 2) < 1e-6 and dk.ahead([mk(.6, 1)], b)['first'] == 0
    t = {'id': 'q', 'why': '.', 'flip': '.', 'by': '2027-01-13', 'then': .3}; press = {a: {'p': {'q': .7, 'z': .3}, 'turns': [t]}, b: {'p': {'q': .3, 'z': .3}, 'turns': [t]}, **{x: {'p': {'q': .3, 'z': .3}} for x in (c, 'd', 'e')}}
    assert [x['who'] for x in dk.lone(press)] == [a]
    # 6-3. 못 박은 물음: 날이 가도 값과 기한이 그대로이고, 기한이 지났거나 이미 닿은 것은 묻지 않는다
    A, B = ({q['id']: (q['k'], due) for q, _, due in e.pinned(x, a)} for x, a in ((w, '2026-12-21'), (cut(full, '2027-01-29'), '2027-01-29')))
    assert A and set(B) <= set(A) and all(B[k] == A[k] for k in B) and 'pin_spx_up_2027q1' in B and not e.pinned(w, '2026-12-01')
    # 7. 옛 시세에 새 시세를 이으면 배당으로 조정된 만큼 옛 값도 맞춰진다
    past = {'dates': np.array(['2026-12-17', '2026-12-18', '2026-12-21'], dtype='datetime64[D]'), 'names': np.array(['^GSPC', 'SMH', '^TNX']), 'px': np.array([[1, 10, 4], [2, 20, 4.1], [3, 40, 4.2]], dtype=np.float32)}
    ds = ['2026-12-18', '2026-12-21', '2026-12-22']; dd, pp = e.splice(past, {'^GSPC': list(zip(ds, [2, 3, 4])), 'SMH': list(zip(ds, [19, 38, 39])), '^TNX': list(zip(ds, [4.1, 4.2, 4.3]))})
    assert len(dd) == 4 and np.allclose(pp['SMH'], [9.5, 19, 38, 39]) and np.allclose(pp['^TNX'], [4, 4.1, 4.2, 4.3])
    # 8. 통과한 기자의 답: 한 번만 남기고, 모자란 답은 원고 없음, 낸 확률에는 섞이지 않는다
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'desk')); import seats
    keep, seats.HERE = seats.HERE, tempfile.mkdtemp(); f = tempfile.mkdtemp(); ids = [f'q{i}' for i in range(10)]
    json.dump({'asof': '2030-01-04', 'model': {'mulgil': 'claude', 'jigap': 'neon'}, 'asks': {'mulgil': ids, 'jigap': ids}, 'own': {}, 'who': {}}, open(os.path.join(f, 'seats.json'), 'w'))
    json.dump({'read': '', 'p': {q: 1.0 for q in ids}}, open(os.path.join(f, 'mulgil.json'), 'w')); json.dump({'read': '', 'p': {'q0': .5}}, open(os.path.join(f, 'jigap.json'), 'w'))
    S = seats.file(f); assert set(S) == {'mulgil'} and S['mulgil']['p']['q0'] == .99
    try:
        seats.file(f); raise AssertionError('두 번 남김')
    except SystemExit:
        pass
    seats.HERE = keep
    # 9. 설득하는 글: 낸 확률과 같고, 빈 자리표시가 없고, 근거마다 약한 곳과 출처와 그림이 있다
    hub = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
    locked = lambda day: {x['id']: x for d in {day, *kept(day)} for x in json.load(open(os.path.join(hub, 'core', 'fore', 'log', f'{d}.json'), encoding='utf-8'))['items']}  # noqa: E731  앞 호를 그대로 둔 글은 앞 호에 잠근 확률과 견준다
    kept = lambda day: {k for m in ('', 'why-') if (k := json.load(open(os.path.join(hub, 'core', 'fore', 'case', f'{m}{day}.json'), encoding='utf-8')).get('keep'))}  # noqa: E731
    for n in sorted(f for f in os.listdir(os.path.join(hub, 'outlook', 'case')) if f[0] == '2'):  # 깊은 글과 확률의 이유는 아래에서 따로
        raw = open(os.path.join(hub, 'outlook', 'case', n), encoding='utf-8').read(); C = json.loads(raw); L = locked(n[:10])
        assert not re.search(r'\{\w+\}', raw) and '—' not in raw
        for c in C['cases']:
            assert c['stance']['p'] == L[c['stance']['id']]['p'] and 3 <= len(c['reasons']) <= 5 and c['other']['why_not'] and c['wrong_if'] and c['turn']
            assert all(x['src'] and x['fig'].get('title') and x['weak'] and x['so'] and all(1 <= s <= len(c['sources']) for s in x['src']) for x in c['reasons'])
    for n in sorted(f for f in os.listdir(os.path.join(hub, 'outlook', 'case')) if f.startswith('deep-')):
        raw = open(os.path.join(hub, 'outlook', 'case', n), encoding='utf-8').read(); c = json.loads(raw)['cases'][0]
        assert not re.search(r'\{\w+\}', raw) and '—' not in raw and 0 < c['stance']['p'] < 1 and c['stance']['due'] and c['plan'] and c['stop'] and len(c['eyes']) == 5
        assert all(x['so'] and x['weak'] and x['fig'].get('title') and (x['fig'].get('items') or x['fig'].get('series')) and x['src'] and all(1 <= s <= len(c['sources']) for s in x['src']) for x in [*c['steps'], c['against']])
    for n in sorted(f for f in os.listdir(os.path.join(hub, 'outlook', 'case')) if f.startswith('why-')):   # 확률의 이유, 갈린 물음, 채점
        raw = open(os.path.join(hub, 'outlook', 'case', n), encoding='utf-8').read(); c = json.loads(raw); L = {x['id'].split('/')[-1]: x for x in json.load(open(os.path.join(hub, 'core', 'fore', 'log', n[4:]), encoding='utf-8'))['items']}; ok = {s['n'] for s in c['src']}
        assert not re.search(r'\{\w+\}', raw) and '—' not in raw and 3 <= len(c['odds']) <= 5 and len(c['split']) == 3 and sum(d['n'] for d in c['trust']['due']) == len(L)
        for x in c['odds']:
            h, q = x['id'].split('/'); i = locked(n[4:14])[f"{x.get('keep') or n[4:14]}/{q}.{h}"]
            assert x['why'] and x['against'] and x['act'] and x['flip']['line'] and x['same'] == (abs(i['p'] - i['base']) < .05) and set(x['against_src']).union(*(w['src'] for w in x['why'])) <= ok and f'{int(i["p"] * 100 + .5)}%' in x['h']
        assert all(s['lo']['p'] < s['p'] < s['hi']['p'] and s['due'] and s['tell'] for s in c['split'])
    sys.path.insert(0, os.path.join(hub, 'core', 'fore', 'case')); from case import josa
    assert josa('36에서 17으로, 7,819을 8,400를') == '36에서 17로, 7,819를 8,400을'
    print('모두 통과')


if __name__ == '__main__':
    main()
