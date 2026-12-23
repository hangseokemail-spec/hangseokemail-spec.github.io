"""큰 변화의 가설을 날짜와 확률로 잠그고, 증거가 나올 때마다 확률을 고치고, 채점한다. 쓰는 법은 README.md.

  python3 core/fore/hyp/hyp.py add 카드.json      가설 카드나 확인할 일을 잠근다(한 번 적은 줄은 고치지 않는다)
                                                  {"hyp": "가설 id", "traces": [...]}만 넣으면 나중에 찾은 흔적을 더한다
  python3 core/fore/hyp/hyp.py settle [손.json]   기한이 된 것을 가른다. 주가는 저절로, 나머지는 손.json {"id": {"hit":0/1,"at":"날짜","value":..,"src":"주소"}}
                                                  확인할 자료가 없으면 {"hit": null, "why": "이유", ...}로 닫는다. 안 일어난 것과 섞지 않는다
  python3 core/fore/hyp/hyp.py show               가설마다 처음 확률, 고친 확률, 남은 확인 날짜와 성적표 셋
"""
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.environ.get('HYP_LOG') or os.path.join(HERE, 'log.jsonl')
PX = os.environ.get('HYP_PX') or os.path.join(HERE, '..', '..', '..', 'stock', 'data', 'px')
CARD = ('id', 'by', 'follows', 'claim', 'until', 'true_if', 'true_src', 'p', 'base', 'base_src', 'past', 'traces', 'habit', 'ai_shift',
        'denominator', 'retention', 'replacement', 'money', 'moat', 'per_share', 'first', 'fund', 'losers', 'unseen', 'counter', 'wrong_if', 'sources')
TRACE = ('when', 'where', 'what', 'url', 'other')
CHECK = ('id', 'hyp', 'q', 'due', 'src', 'resolve', 'if_true', 'if_false', 'basis', 'base', 'group', 'shares', 'by')
SOLID, HUNCH = ('빈도', '사례'), '판단'      # 확률을 어디서 얻었나. 판단만으로 적은 것은 시험 확률만 움직인다
MIN_N = {'빈도': 10, '사례': 3}
RATIO = 1.5
KINDS = ('beat', 'end_up', 'touch_up', 'touch_dn')


def lines(path=None):
    """장부를 읽으며 앞줄의 지문이 맞는지 본다. 한 글자라도 고쳤으면 멈춘다."""
    path = path or LOG; out, prev = [], ''
    for n, s in enumerate(open(path, encoding='utf-8').read().splitlines() if os.path.exists(path) else [], 1):
        x = json.loads(s)
        if x['prev'] != prev:
            raise SystemExit(f'{path} {n}줄: 앞줄이 바뀌었다. 깃 기록에서 되살릴 것')
        prev = hashlib.sha256(s.encode()).hexdigest()[:16]; out.append(x)
    return out, prev


def write(x):
    _, prev = lines()
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps({**x, 'prev': prev}, ensure_ascii=False) + '\n')


def need(x, keys):
    miss = [k for k in keys if x.get(k) in (None, '', [], {})]
    if miss:
        raise SystemExit(f'{x.get("id")}: 빈칸 {", ".join(miss)}')


def traces(x, now):
    for t in x:
        need({'id': t.get('what'), **t}, TRACE)
        assert re.fullmatch(r'\d{4}-\d\d-\d\d', t['when']) and t['when'] <= now[:10] and t['url'].startswith('http'), '흔적은 이미 나온 것만. 날짜와 원문 주소가 있어야 한다'


def grounds(x):
    """두 확률이 어디서 나왔는지. 센 것(빈도)과 비슷한 사례는 비교한 집단과 수를 적고, 판단이면 판단이라고 적는다."""
    for k in ('if_true', 'if_false'):
        b, v = x['basis'].get(k) or {}, x[k]; kind = b.get('kind')
        assert kind in (*SOLID, HUNCH), f'{x["id"]} {k}: 근거의 종류는 빈도, 사례, 판단 가운데 하나'
        need({'id': f'{x["id"]} {k}', **b}, ('ref', 'range'))
        lo, hi = b['range']; edge = .05 if kind == HUNCH else .001
        assert edge <= lo <= v <= hi <= 1 - edge, f'{x["id"]} {k}: 확률이 범위 안에 있어야 하고, 범위는 {edge}에서 {1 - edge} 사이'
        if kind in SOLID:
            assert b.get('n', 0) >= MIN_N[kind] and 0 <= b.get('k', -1) <= b['n'], f'{x["id"]} {k}: {kind}는 표본 {MIN_N[kind]}개 이상과 그 가운데 일어난 수가 있어야 한다'
    a, b = x['if_true'], x['if_false']
    assert max(abs(math.log(a / b)), abs(math.log((1 - a) / (1 - b)))) >= math.log(RATIO) - 1e-9, f'가설이 맞든 틀리든 비슷하게 일어날 일은 증거가 아니다(두 확률의 비가 {RATIO}배 이상)'


def add(x, now=None):
    now = now or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    L, _ = lines(); cards = {r['id'] for r in L if r['t'] == 'card'}; ids = cards | {r['id'] for r in L if r['t'] == 'check'}
    if 'traces' in x and 'claim' not in x:
        assert x['hyp'] in cards and x['traces'], '없는 가설이거나 흔적이 없다'
        traces(x['traces'], now); write({'t': 'trace', 'at': now, 'hyp': x['hyp'], 'traces': x['traces']}); return
    if x.get('id') in ids:
        raise SystemExit(f'{x["id"]}: 이미 있다. 생각이 바뀌면 새 이름으로 적고 follows에 옛 이름을 적는다')
    if 'claim' in x:
        need(x, CARD); assert .02 <= x['p'] <= .98 and 0 < x['base'] < 1, '확률은 0.02에서 0.98'
        assert x['follows'] == '없음' or x['follows'] in cards, 'follows에는 이어받은 옛 가설의 이름이나 "없음"'
        traces(x['traces'], now); assert len({t['where'] for t in x['traces']}) >= 2, '흔적은 서로 다른 두 곳 이상에서'
        assert dt.date.fromisoformat(x['until']).isoformat() > now[:10], '기한이 지났다'
        write({'t': 'card', 'at': now, **x}); return
    need(x, CHECK); H = state(L)
    assert x['hyp'] in H, '없는 가설'
    h = H[x['hyp']]; assert h['done'] is None, '이미 끝난 가설'
    assert dt.date.fromisoformat(x['due']).isoformat() > now[:10], '기한이 지났다'
    assert 0 < x['base'] < 1; grounds(x)
    r = x['resolve']
    assert r['type'] == 'hand' and r.get('how') or r['type'] == 'px' and r['kind'] in KINDS and re.fullmatch(r'[A-Z.\-]+', r['s']) and (r.get('b') if r['kind'] == 'beat' else r.get('pct') is not None), '가르는 법이 모자란다'
    assert isinstance(x.get('lead'), bool), 'lead(묶음의 대표인가)를 참이나 거짓으로 적는다'
    if x['lead']:
        assert r['type'] == 'hand', '주가는 세상이 바뀌었다는 증거가 아니다. 대표가 될 수 없다'
        assert not any(c['t'] == 'check' and c['hyp'] == x['hyp'] and c['group'] == x['group'] and (c['lead'] or c['id'] in {o['id'] for o in L if o['t'] == 'out'}) for c in L), '이 묶음에는 이미 대표가 있거나, 결과가 나온 일이 있다'
    q = lambda p: round(p * x['if_true'] + (1 - p) * x['if_false'], 4)
    write({**{k: v for k, v in x.items() if k not in ('p', 'p_first', 'p_hyp')}, 't': 'check', 'at': now, 'p_hyp': round(h['p'], 4), 'p': q(h['p']), 'p_first': q(h['first'])})


def odds(p, r):
    z = p / (1 - p) * r; return min(max(z / (1 + z), .001), .999)


def state(L):
    """가설마다 확률 셋. first는 처음 확률(고치지 않는다), firm은 근거를 센 증거로만 고친 것, p는 판단까지 넣어 고친 시험 확률.
    묶음마다 미리 정한 대표 하나만 확률을 움직인다. span은 두 확률의 범위 양 끝으로 셈한 시험 확률의 범위."""
    H = {r['id']: {'card': r, 'first': r['p'], 'firm': r['p'], 'p': r['p'], 'span': [r['p']] * 2, 'path': [(r['at'][:10], r['p'], r['p'])], 'done': None} for r in L if r['t'] == 'card'}
    C = {r['id']: r for r in L if r['t'] == 'check'}
    for o in (r for r in L if r['t'] == 'out'):
        if o['id'] in H:
            H[o['id']]['done'] = o; continue
        c = C[o['id']]; h = H[c['hyp']]
        if o['hit'] is None or not c['lead']:
            continue
        f = (lambda v: v) if o['hit'] else (lambda v: 1 - v); g = c['basis']
        r = f(c['if_true']) / f(c['if_false'])
        (a0, a1), (b0, b1) = (sorted(map(f, g[k]['range'])) for k in ('if_true', 'if_false'))
        h['p'] = odds(h['p'], r); h['span'] = [odds(h['span'][0], a0 / b1), odds(h['span'][1], a1 / b0)]
        if all(g[k]['kind'] in SOLID for k in g):
            h['firm'] = odds(h['firm'], r)
        h['path'].append((o['at'], round(h['firm'], 4), round(h['p'], 4)))      # 결과를 장부에 적은 날부터 고친 확률이다
    return H


def price(t):
    """[(날짜, 종가, 배당까지 넣은 값)]. 허브 stock/data/px의 꼴. c는 분할만 고친 종가, dv는 배당락일과 금액."""
    d = json.load(open(os.path.join(PX, t + '.json'), encoding='utf-8'))
    s = str(d['d0']); day = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); dv = dict(map(tuple, d.get('dv') or [])); out, tr = [], 1.0
    for i, c in enumerate(d['c']):
        if i:
            day += dt.timedelta(d['dd'][i - 1]); tr *= (c + dv.get(int(day.strftime('%Y%m%d')), 0)) / d['c'][i - 1]
        out.append((day.isoformat(), c, tr))
    return out


def judge(c, today):
    """주가로 가르는 일. 출발은 잠근 뒤 처음 나온 종가다. 기한이 되기 전에는 닿았어도 세지 않는다."""
    r = c['resolve']; start = c['at'][:10] if c['at'][11:13] < '18' else (dt.date.fromisoformat(c['at'][:10]) + dt.timedelta(1)).isoformat()
    x = [v for v in price(r['s']) if v[0] >= start]
    if today <= c['due'] or not x or x[-1][0] < c['due']:
        return None
    x = [v for v in x if v[0] <= c['due']]; e = x[-1]
    if r['kind'] == 'beat':
        y = {v[0]: v[2] for v in price(r['b'])}
        if x[0][0] not in y or e[0] not in y:
            return None
        v = e[2] / x[0][2] - y[e[0]] / y[x[0][0]]; return {'hit': int(v > 0), 'when': e[0], 'value': round(v * 100, 2)}
    m = [(d, round((v / x[0][1] - 1) * 100, 6)) for d, v, _ in x]
    if r['kind'] == 'end_up':
        return {'hit': int(m[-1][1] > r['pct']), 'when': e[0], 'value': round(m[-1][1], 2)}
    hit = next(((d, v) for d, v in m if (v >= r['pct'] if r['kind'] == 'touch_up' else v <= r['pct'])), None)
    return {'hit': int(bool(hit)), 'when': (hit or m[-1])[0], 'value': round((hit or m[-1])[1], 2)}


def settle(hand, today):
    L, _ = lines(); done = {r['id'] for r in L if r['t'] == 'out'}; new = []
    for c in sorted((r for r in L if r['t'] in ('card', 'check') and r['id'] not in done), key=lambda r: r.get('due') or r['until']):
        if c['id'] in hand:
            h = hand[c['id']]
            if h['hit'] is None:
                assert h.get('why') and today > (c.get('due') or c['until']), f'{c["id"]}: 확인할 자료가 없다고 닫으려면 기한이 지나고 이유가 있어야 한다'
                write({'t': 'out', 'id': c['id'], 'at': today, 'when': today, 'hit': None, 'why': h['why']}); new.append((c['id'], h)); continue
            assert h.get('src') and h['hit'] in (0, 1), f'{c["id"]}: 출처가 있어야 한다'
            assert c['at'][:10] <= h['at'] <= today and (h['hit'] or today > (c.get('due') or c['until'])), f'{c["id"]}: 기한 전에 안 일어났다고 적을 수 없다'
            o = {'hit': h['hit'], 'when': h['at'], 'value': h.get('value'), 'src': h['src']}
        elif c['t'] == 'check' and c['resolve']['type'] == 'px':
            o = judge(c, today)
        else:
            o = None
        if o:
            write({'t': 'out', 'id': c['id'], 'at': today, **o}); new.append((c['id'], o))
    return new


def duel(rows):
    """rows: (묶음 이름, 우리 벌점, 상대 벌점). 같은 묶음은 함께 맞고 함께 틀리므로 묶음마다 평균한 뒤 차이와 그 오차를 낸다. 양수면 우리가 낫다."""
    G = {}
    for g, ours, other in rows:
        G.setdefault(g, []).append(other - ours)
    d = [sum(v) / len(v) for v in G.values()]; n = len(d); m = sum(d) / n if n else None
    se = (sum((v - m) ** 2 for v in d) / (n - 1) / n) ** .5 if n > 2 else None
    return {'묶음': n, '차이': m if m is None else round(m, 1), '오차': se if se is None else round(se, 1)}


def score(L, today):
    """성적표 셋. 벌점 = (확률 - 결과)의 제곱 × 100, 0이 가장 좋다. 일찍 일어난 일만 먼저 세지 않도록 기한이 지난 것만 센다."""
    C = {r['id']: r for r in L if r['t'] == 'check'}; H = state(L); b = lambda p, h: 100 * (p - h) ** 2; mean = lambda v: round(sum(v) / len(v), 1) if v else None
    O = [(C[o['id']], o) for o in L if o['t'] == 'out' and o['id'] in C and C[o['id']]['due'] < today]
    S = [(c, o['hit']) for c, o in O if o['hit'] is not None and c['resolve']['type'] == 'hand']; g = lambda c: (c['hyp'], c['group'])
    short = {'수': len(S), '미확인': sum(o['hit'] is None for _, o in O), **{k: mean([b(c[v], h) for c, h in S]) for k, v in (('우리', 'p'), ('고치지 않은 가설', 'p_first'), ('평범한 예상', 'base'))},
             '평범한 예상과': duel([(g(c), b(c['p'], h), b(c['base'], h)) for c, h in S]), '고치지 않은 가설과': duel([(g(c), b(c['p'], h), b(c['p_first'], h)) for c, h in S])}
    T = []
    for h in H.values():
        o = h['done']
        if o and o['hit'] is not None and h['card']['until'] < today:        # 카드를 낸 날부터 끝난 날까지 하루하루의 벌점을 평균한다. 일찍 옳게 고칠수록 좋다
            end = dt.date.fromisoformat(o['when']); P = [(dt.date.fromisoformat(d), f, t) for d, f, t in h['path'] if d <= o['when']]; days = max((end - P[0][0]).days, 1)
            w = [((P[i + 1][0] if i + 1 < len(P) else end) - P[i][0]).days or (len(P) == 1) for i in range(len(P))]
            T.append((h['card'], b(h['first'], o['hit']), sum(k * b(v[1], o['hit']) for k, v in zip(w, P)) / days, sum(k * b(v[2], o['hit']) for k, v in zip(w, P)) / days, b(h['card']['base'], o['hit'])))
    root = {}
    for i, h in H.items():        # 이름을 바꿔 다시 낸 가설은 한 묶음
        f = h['card']['follows']; root[i] = root.get(f, i)
    long = {'수': len(T), '처음 확률': mean([t[1] for t in T]), '근거를 센 증거로 고침': mean([t[2] for t in T]), '시험(판단까지 넣어 고침)': mean([t[3] for t in T]), '평범한 예상': mean([t[4] for t in T]),
            '고친 것이 처음보다': duel([(root[t[0]['id']], t[2], t[1]) for t in T]), '시험이 처음보다': duel([(root[t[0]['id']], t[3], t[1]) for t in T])}
    B = [(c, o['value']) for c, o in O if o['hit'] is not None and c['resolve']['type'] == 'px' and c['resolve']['kind'] == 'beat']
    return {'단기 예측': short, '장기 가설': long, '투자': {'수': len(B), '이긴 비율': mean([100 * (v > 0) for _, v in B]), '견준 것보다 더 번 %포인트': mean([v for _, v in B])}}


def show(today):
    L, _ = lines(); H = state(L); done = {r['id'] for r in L if r['t'] == 'out'}
    for i, h in sorted(H.items(), key=lambda v: -v[1]['p']):
        c = h['card']; end = h['done']
        print(f'{c["claim"]}  ~{c["until"]}' + (f'  (앞선 가설 {c["follows"]})' if c['follows'] != '없음' else '') + (f'  끝남: {"미확인" if end["hit"] is None else "맞음" if end["hit"] else "틀림"}' if end else ''))
        print(f'    처음 {h["first"]:.0%}, 근거를 센 증거로 고친 확률 {h["firm"]:.0%}, 시험 {h["p"]:.0%}(범위 {h["span"][0]:.0%}~{h["span"][1]:.0%}), 평범한 예상 {c["base"]:.0%}')
        T = [t for r in L if r['t'] == 'trace' and r['hyp'] == i for t in r['traces']] + c['traces']
        print(f'    흔적 {len(T)}개({len({t["where"] for t in T})}곳), 가장 최근 {max(t["when"] for t in T)}')
        for k in sorted((r for r in L if r['t'] == 'check' and r['hyp'] == i and r['id'] not in done), key=lambda r: r['due']):
            print(f'    {k["due"]}  {k["p"]:.0%}  {k["q"]}' + ('  [대표]' if k['lead'] else '') + ('  ← 기한 지남, 갈라야 함' if k['due'] < today else ''))
    for k, v in score(L, today).items():
        print(k, json.dumps(v, ensure_ascii=False))


def main():
    today = dt.datetime.now(dt.timezone.utc).date().isoformat(); a = sys.argv[1:] or ['show']
    if a[0] == 'add':
        x = json.load(open(a[1], encoding='utf-8'))
        for v in x if isinstance(x, list) else [x]:
            add(v)
    elif a[0] == 'settle':
        for i, o in settle(json.load(open(a[1], encoding='utf-8')) if len(a) > 1 else {}, today):
            print(i, o)
    elif a[0] != 'show':
        raise SystemExit(__doc__)
    show(today)


if __name__ == '__main__':
    main()
