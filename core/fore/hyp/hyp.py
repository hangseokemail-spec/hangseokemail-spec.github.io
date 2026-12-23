"""큰 변화의 가설을 날짜와 확률로 잠그고, 증거가 나올 때마다 확률을 고치고, 채점한다. 쓰는 법은 README.md.

  python3 core/fore/hyp/hyp.py add 카드.json      가설 카드나 확인할 일을 잠근다(한 번 적은 줄은 고치지 않는다)
                                                  {"hyp": "가설 id", "traces": [...]}만 넣으면 나중에 찾은 흔적을 더한다
  python3 core/fore/hyp/hyp.py settle [손.json]   기한이 된 것을 가른다. 주가는 저절로, 나머지는 손.json {"id": {"hit":0/1,"at":"날짜","value":..,"src":"주소"}}
  python3 core/fore/hyp/hyp.py show               가설마다 처음 확률, 지금 확률, 남은 확인 날짜와 성적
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
CARD = ('id', 'by', 'claim', 'until', 'true_if', 'p', 'past', 'traces', 'habit', 'ai_shift', 'money', 'moat', 'first', 'fund', 'losers', 'unseen', 'counter', 'wrong_if', 'sources')
TRACE = ('when', 'where', 'what', 'url', 'other')
CHECK = ('id', 'hyp', 'q', 'due', 'src', 'resolve', 'if_true', 'if_false', 'base', 'group', 'by')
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


def add(x, now=None):
    now = now or dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    L, _ = lines(); ids = {r['id'] for r in L if r['t'] in ('card', 'check')}
    if 'traces' in x and 'claim' not in x:
        assert x['hyp'] in {r['id'] for r in L if r['t'] == 'card'} and x['traces'], '없는 가설이거나 흔적이 없다'
        traces(x['traces'], now); write({'t': 'trace', 'at': now, 'hyp': x['hyp'], 'traces': x['traces']}); return
    if x.get('id') in ids:
        raise SystemExit(f'{x["id"]}: 이미 있다. 생각이 바뀌면 새 이름으로 적는다')
    if 'claim' in x:
        need(x, CARD); assert .02 <= x['p'] <= .98, '확률은 0.02에서 0.98'
        traces(x['traces'], now); assert len({t['where'] for t in x['traces']}) >= 2, '흔적은 서로 다른 두 곳 이상에서'
        assert dt.date.fromisoformat(x['until']).isoformat() > now[:10], '기한이 지났다'
        write({'t': 'card', 'at': now, **x}); return
    need(x, CHECK); P = state(L)
    assert x['hyp'] in P, '없는 가설'
    assert P[x['hyp']]['done'] is None, '이미 끝난 가설'
    assert dt.date.fromisoformat(x['due']).isoformat() > now[:10], '기한이 지났다'
    a, b = x['if_true'], x['if_false']
    assert all(.05 <= v <= .95 for v in (a, b)) and 0 < x['base'] < 1, '두 확률은 0.05에서 0.95'
    assert abs(a - b) >= .1, '가설이 맞든 틀리든 비슷하게 일어날 일은 증거가 아니다(차이 10%포인트 이상)'
    r = x['resolve']
    assert r['type'] == 'hand' and r.get('how') or r['type'] == 'px' and r['kind'] in KINDS and re.fullmatch(r'[A-Z.\-]+', r['s']) and (r.get('b') if r['kind'] == 'beat' else r.get('pct') is not None), '가르는 법이 모자란다'
    p = P[x['hyp']]['p']
    write({'t': 'check', 'at': now, 'p_hyp': round(p, 4), 'p': round(p * a + (1 - p) * b, 4), **{k: v for k, v in x.items() if k not in ('p', 'p_hyp')}})


def state(L):
    """가설마다 지금 확률. 확인이 끝날 때마다 미리 적은 두 확률로 고친다. 같은 묶음(group)의 두 번째부터는 증거의 무게를 반씩 줄인다."""
    H = {r['id']: {'card': r, 'p': r['p'], 'path': [(r['at'][:10], r['p'], '처음')], 'seen': {}, 'done': None} for r in L if r['t'] == 'card'}
    C = {r['id']: r for r in L if r['t'] == 'check'}
    for o in (r for r in L if r['t'] == 'out'):
        if o['id'] in H:
            H[o['id']]['done'] = o; continue
        c = C[o['id']]; h = H[c['hyp']]
        a, b = (c['if_true'], c['if_false']) if o['hit'] else (1 - c['if_true'], 1 - c['if_false'])
        k = h['seen'][c['group']] = h['seen'].get(c['group'], 0) + 1
        z = math.log(h['p'] / (1 - h['p'])) + math.log(a / b) * .5 ** (k - 1)
        h['p'] = min(max(1 / (1 + math.exp(-z)), .02), .98); h['path'].append((o['when'], round(h['p'], 4), c['id']))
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


def score(L, today):
    """벌점 = (확률 - 결과)의 제곱 × 100. 0이 가장 좋다. 일찍 일어난 일만 먼저 세지 않도록 기한이 지난 것만 센다."""
    C = {r['id']: r for r in L if r['t'] == 'check'}
    R = [(C[o['id']], o['hit']) for o in L if o['t'] == 'out' and o['id'] in C and C[o['id']]['due'] < today]
    br = lambda k: round(100 * sum((c[k] - h) ** 2 for c, h in R) / len(R), 1) if R else None
    return {'n': len(R), 'days': len({c['due'] for c, _ in R}), 'ours': br('p'), 'base': br('base')}


def show(today):
    L, _ = lines(); H = state(L); done = {r['id'] for r in L if r['t'] == 'out'}
    for i, h in sorted(H.items(), key=lambda v: -v[1]['p']):
        print(f'{h["p"]:.0%} (처음 {h["card"]["p"]:.0%})  {h["card"]["claim"]}  ~{h["card"]["until"]}' + (f'  끝남: {"맞음" if h["done"]["hit"] else "틀림"}' if h['done'] else ''))
        T = [t for r in L if r['t'] == 'trace' and r['hyp'] == i for t in r['traces']] + h['card']['traces']
        print(f'    흔적 {len(T)}개({len({t["where"] for t in T})}곳), 가장 최근 {max(t["when"] for t in T)}')
        for c in sorted((r for r in L if r['t'] == 'check' and r['hyp'] == i and r['id'] not in done), key=lambda r: r['due']):
            print(f'    {c["due"]}  {c["p"]:.0%}  {c["q"]}' + ('  ← 기한 지남, 갈라야 함' if c['due'] < today else ''))
    print('성적', score(L, today))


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
