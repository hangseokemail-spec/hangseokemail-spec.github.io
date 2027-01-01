#!/usr/bin/env python3
"""Seoks Daily 「유동성과 심리」 칸(flow)을 코드로 만든다(AI 안 부름). 화면은 daily/flow.js.

  python3 core/daily/flow.py --hub . --out <flow.json> [--fred <폴더>]     칸 하나를 만든다
  python3 core/daily/flow.py --merge <판.json> --flow <flow.json> --out <합친 판.json>     판에 끼운다

석스님 12/31 10:31 "다양한 지표들을 바탕으로 유동성과 심리를 확인할 수 있는 정량 데이터들을 잘 엮고 분석해서 한 탭으로 변화를 확인할 수 있게".
지도의 가로는 은행 지급준비금(주간 평균)의 13주 변화율, 세로는 VIX÷석 달 VIX(닷새 평균). 둘 다 지난 3년 가운데 몇 번째인지(0~100)로 둔다.
칸마다 적는 지난 기록은 돌릴 때마다 다시 센다(앞의 두 해는 자리를 재는 데 쓰여 첫 주는 2012년 1월, cells.all.since). 그래서 새 주가 지나면 저절로 채점에 들어간다. 고른 이유와 시험은 FLOW.md.
합친 점수는 만들지 않는다. 못 받은 값은 빼고 bad에 적는다. 하이일드 스프레드가 들어 있어 결과는 비공개 장부에만 둔다.
"""
import argparse
import bisect
import csv
import datetime as dt
import io
import json
import os
import random
import statistics as st
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

START = '2010-01-08'
LIVE = '2027-01-01'   # 이날부터의 주는 시험에 쓰지 않은 새 주다
AHEAD = 63            # 13주(거래일)


def get(u, ua=None):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': ua} if ua else {}), timeout=15) as r:
                return r.read().decode('utf-8', 'replace')
        except OSError:
            if k == 2:
                raise


class Line:
    """날짜 순서로 선 값. at(d)는 d까지 알려진 마지막 값."""
    def __init__(self, rows):
        rows = sorted(rows)
        self.d, self.v = [r[0] for r in rows], [r[1] for r in rows]
        if not rows:
            raise ValueError('값이 없음')

    def i(self, d):
        return bisect.bisect_right(self.d, d) - 1

    def at(self, d):
        i = self.i(d)
        return self.v[i] if i >= 0 else None

    def day(self, d):
        return self.d[self.i(d)]


def fred(sid, folder=None, since='2009-01-01'):
    p = folder and os.path.join(folder, sid + '.csv')
    # FRED는 접속 이름을 바꾸면 끊는다. 파이썬 기본 이름 그대로 부른다
    t = open(p, encoding='utf-8').read() if p and os.path.exists(p) else get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}')
    out = []
    for r in list(csv.reader(io.StringIO(t)))[1:]:
        try:
            out.append((dt.date.fromisoformat(r[0]).isoformat(), float(r[1])))
        except (ValueError, IndexError):
            pass
    return out


def yahoo(sym):
    """마감이 끝난 날의 종가만. 장중 값과 정산 전 값은 버린다."""
    now = dt.datetime.now(dt.timezone.utc)
    j = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1=1230768000&period2={int(now.timestamp())}&interval=1d', 'Mozilla/5.0'))['chart']['result'][0]
    q = (j['indicators'].get('adjclose') or [{}])[0].get('adjclose') or j['indicators']['quote'][0]['close']
    off, out = j['meta'].get('gmtoffset', -18000), {}
    ny = now + dt.timedelta(seconds=off)
    for t, c in zip(j['timestamp'], q):
        d = dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()
        if c and (d < ny.date() or ny.hour * 60 + ny.minute >= 16 * 60 + 25):
            out[d.isoformat()] = c
    return sorted(out.items())


def hub(path, name):
    with open(os.path.join(path, 'core', 'series', name), encoding='utf-8') as f:
        return json.load(f)


def add(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def place(x, past):
    """past(지난 3년) 가운데 x보다 작은 것의 비율, 0~100. 같은 값은 반만 센다."""
    return 100 * (sum(p < x for p in past) + .5 * sum(p == x for p in past)) / len(past) if past else None


def spots(f, days, need=104, win=156):
    """날마다 그때까지의 3년(156주) 안 자리. 앞날의 값은 쓰지 않는다."""
    raw = [f(d) for d in days]
    out = []
    for i, x in enumerate(raw):
        past = [r for r in raw[max(0, i - win):i] if r is not None]
        out.append(place(x, past) if x is not None and len(past) >= need else None)
    return out, raw


def axes(res, ratio):
    """지도의 두 축. 지준은 다음 날(목요일) 나오므로 하루 뒤부터 안다."""
    known = Line([(add(d, 1), v) for d, v in res])

    def money(d):
        a, b = known.at(d), known.at(add(d, -91))
        return a / b - 1 if a and b else None

    def fear(d):
        i = ratio.i(d)
        return sum(ratio.v[i - 4:i + 1]) / 5 if i >= 4 else None
    return money, fear


def cell(x, y):
    return ('more' if x >= 50 else 'less') + '-' + ('fear' if y >= 50 else 'calm')


def record(days, xs, ys, spx):
    """칸마다 그 칸이던 주의 13주 뒤 S&P 500(다음 거래일 종가에 들어감). 아직 13주가 안 지난 주는 세지 않는다."""
    got, runs, prev, where = {}, {}, None, {}
    for d, x, y in zip(days, xs, ys):
        k = spx.i(d) + 1
        if x is None or y is None or k + AHEAD >= len(spx.v):
            continue
        r, low = spx.v[k + AHEAD] / spx.v[k] - 1, min(spx.v[k:k + AHEAD + 1]) / spx.v[k] - 1
        c = where[d] = cell(x, y)
        runs[c] = runs.get(c, 0) + (c != prev)
        prev = c
        for c in (c, 'all'):
            got.setdefault(c, []).append((d, r, low))

    def sums(c, L):
        return {'n': len(L), 'runs': runs.get(c), 'avg': round(100 * st.mean(q[1] for q in L), 1), 'up': round(100 * st.mean(q[1] > 0 for q in L)), 'dip': round(100 * st.mean(q[2] <= -.05 for q in L))}
    out = {c: sums(c, L) for c, L in got.items()}
    for c, L in got.items():
        new = [q for q in L if q[0] >= LIVE]
        if new:
            out[c]['live'] = sums(None, new)
    if 'all' in out:
        out['all']['since'] = got['all'][0][0]
        for c, z in gap([(k, q[1]) for q in got['all'] for k in [where[q[0]]]]).items():
            out[c]['gap'] = z
            out[c]['tip'] = TIP[z]
    return out


TIP = {1: '나눠 사기 좋았던 자리', -1: '새로 사기를 늦출 자리', 0: '평소와 비슷한 자리'}


def gap(rows, times=600, block=26):
    """칸마다 나머지 때보다 높았나(1), 낮았나(-1), 뚜렷하지 않나(0). 13주가 겹치므로 26주씩 묶어 다시 뽑고, 90% 구간이 0을 비켜 갈 때만 뚜렷하다고 한다."""
    n, rnd, got = len(rows), random.Random(1), {c: [] for c, _ in rows}
    for _ in range(times):
        S = {c: [0, 0.0] for c in got}
        for _ in range(max(1, n // block)):
            i = rnd.randrange(n)
            for c, v in (rows[(i + j) % n] for j in range(block)):
                S[c][0] += 1
                S[c][1] += v
        N, V = sum(q[0] for q in S.values()), sum(q[1] for q in S.values())
        for c, (k, v) in S.items():
            if 0 < k < N:
                got[c].append(v / k - (V - v) / (N - k))
    out = {}
    for c, L in got.items():
        L.sort()
        out[c] = 0 if len(L) < times * .9 else 1 if L[len(L) // 20] > 0 else -1 if L[-1 - len(L) // 20] < 0 else 0
    return out


# 막대는 은행 돈에 보탠 몫(+)과 뺀 몫(-)이다. 통장이나 현금이 준 것은 보탠 몫이라, 이름이 방향을 말해야 거꾸로 읽히지 않는다. (잔액이 줄었을 때, 늘었을 때)
NAMES = {'tga': ('재무부가 통장에서 푼 돈', '재무부가 통장에 쌓은 돈'), 'cash': ('시중 현금에서 돌아온 돈', '시중 현금으로 나간 돈'), 'abroad': ('해외 중앙은행이 찾아간 돈', '해외 중앙은행이 더 맡긴 돈')}


def why(folder, res=None):
    """지준이 13주 동안 왜 움직였나. 모두 같은 표(H.4.1)의 주간 평균이다. 단위 억 달러."""
    s = {k: dict(fred(i, folder, '2026-01-01')) for k, i in (('res', 'WRESBAL'), ('tga', 'WTREGEN'), ('cash', 'WCURCIR'), ('abroad', 'WREPOFOR')) if not (k == 'res' and res)}
    if res:   # 지도에 쓴 바로 그 지준. 두 번 받으면 발표 직후에는 서로 다른 주가 오기도 한다
        s['res'] = dict(res)
    to = max(set.intersection(*(set(v) for v in s.values())))
    fr = add(to, -91)
    raw = {k: (v[to] - v[fr]) / 100 for k, v in s.items()}
    c = {k: round(v) for k, v in raw.items()}
    parts = [{'id': i, 'n': NAMES[i][c[i] > 0], 'v': -c[i]} for i in ('tga', 'cash', 'abroad')]
    parts.append({'id': 'fed', 'n': '연준 자산과 그 밖', 'v': round(raw['res'] + raw['tga'] + raw['cash'] + raw['abroad'])})   # 반올림 전 값으로 뺀다. 그래서 막대의 합이 1억쯤 다를 수 있다
    return {'from': fr, 'to': to, 'tga': round(s['tga'][to] / 100), 'level': round(s['res'][to] / 100), 'sum': c['res'], 'm4': round((s['res'][to] - s['res'][add(to, -28)]) / 100), 'parts': parts}


def row(i, n, what, line, unit, dp, f=None, up=1, gap=28, show=None, every='날마다', est=None):
    """한 줄: 한 달 전 자리와 지금 자리. up=1이면 값이 클수록 오른쪽(풀림, 탐욕)."""
    f = f or line.at
    d = line.d[-1]
    m = add(d, -gap)
    v, w = f(d), f(m)
    if est:
        pos = [100 * st.NormalDist(*est).cdf(q) for q in (v, w)]
    else:
        past = [q for q in (f(add(d, -7 * k)) for k in range(1, 157)) if q is not None]
        if len(past) < 104:
            raise ValueError(f'지난 기록이 {len(past)}주뿐')
        pos = [place(q, past) for q in (v, w)]
    a, b = [round(p if up > 0 else 100 - p) for p in pos]
    show = show or (lambda q: f'{q:.{dp}f}'.replace('-', '−'))
    return {'id': i, 'n': n, 'what': what, 'v': show(v), 'was': show(w), 'u': unit, 'pos': a, 'pwas': b, 'date': d, 'wasd': line.day(m), 'every': every}


def won(v):
    """억 달러를 조와 억으로."""
    v = abs(round(v))
    return (f'{v // 10000}조' + (f' {v % 10000:,}억' if v % 10000 else '') if v >= 10000 else f'{v:,}억') + ' 달러'


MOVE = 10   # 자리가 한 달 새 이만큼 넘게 움직여야 달라졌다고 말한다. 화면의 이름표(flow.js)도 같은 값
TURN = {'options': ('VIX가 석 달 VIX보다 더 ', '내려가고', '내려가야', '내려가면'), 'credit': ('하이일드 스프레드가 ', '내려오고', '내려와야', '내려오면'),
        'survey': ('설문의 낙관이 ', '늘고', '늘어야', '늘면'), 'breadth': ('오름세 종목이 다시 ', '늘고', '늘어야', '늘면')}   # 겁이 걷혔다고 말하려면 더 있어야 할 것


def day(d):
    return f'{int(d[5:7])}월 {int(d[8:10])}일'


def mind(o):
    """네 심리를 같은 자로: pos는 0 공포, 100 탐욕. d는 한 달 새 겁이 줄어든 만큼."""
    a, b = o['map']['now'], o['map']['month']
    L = [{'id': 'options', 'n': '옵션 시장', 'pos': 100 - a['y'], 'pwas': 100 - b['y']}] + o['mood']
    return [dict(r, d=r['pos'] - r['pwas']) for r in L]


def mood_head(L):
    """제목의 겁은 네 심리 가운데 몇이 줄고 몇이 커졌는지로만 정한다."""
    n, less, more = len(L), sum(r['d'] >= MOVE for r in L), sum(r['d'] <= -MOVE for r in L)
    calm = sum(r['pos'] >= 50 for r in L)   # 지금 태연한 쪽에 있는 수. 줄었어도 아직 공포 쪽이면 걷혔다고 하지 않는다
    if more and more == less:
        return '심리는 엇갈린다'
    if more > less and calm * 2 > n:
        return '겁이 커지기 시작했다'
    if more > less:
        return '겁은 다시 커졌다' if more * 2 >= n else '겁이 조금 커졌다'
    if less > more and any(r['d'] >= MOVE and r['pos'] < 50 for r in L):
        return '겁은 줄어드는 중이다'
    if less == n:
        return '겁은 걷혔다'
    if less * 2 > n:
        return '겁은 거의 걷혔다'
    if less * 2 == n:
        return '겁은 반만 걷혔다'
    return '시장은 태연하다' if sum(r['pos'] >= 50 for r in L) * 2 > n else '겁은 아직 남았다'


SPOT = {'more-fear': '은행 돈은 빨리 느는데 시장은 겁을 먹은 자리다.', 'more-calm': '은행 돈이 빨리 늘고 시장도 태연한 자리다.',
        'less-fear': '은행 돈이 더딘데 시장까지 겁을 먹은 자리다.', 'less-calm': '은행 돈은 더딘데 시장은 태연한 자리다.'}


def act(c, C, up):
    """지금 자리의 뜻과 어떻게 움직이면 좋을지(1/1 석스님). 지난 기록에 뚜렷한 차이가 있을 때만 사는 속도를 말하고, 없으면 없다고 한다. 팔라는 말은 하지 않는다."""
    q, a, z = C[c], C['all'], C[c].get('gap', 0)
    num = lambda v: f'{v}%'.replace('-', '−')
    spot = SPOT[c] if up else SPOT[c].replace('빨리 느는데', '덜 주는데').replace('빨리 늘고', '덜 줄고').replace('더딘데', '빨리 주는데')
    mean = f"{spot} {a.get('since', '2012')[:4]}년부터 이런 때가 {q['n']}주 있었고, 13주 뒤 S&P 500은 평균 {num(abs(q['avg']))} {'올랐다' if q['avg'] >= 0 else '내렸다'}. 아무 때나 샀을 때({num(a['avg'])})"
    mean += {1: '보다 뚜렷이 높았다.', -1: '보다 뚜렷이 낮았다.', 0: '와 뚜렷한 차이는 없었다.'}[z]
    if z > 0:
        do = f"겁이 난다고 팔기보다 사려던 회사를 나눠 사기 시작하는 것이 좋다고 생각한다. 다만 100번에 {q['dip']}번은 도중에 5% 넘게 빠졌으니 한 번에 다 사지는 않는 것이 좋다." if c.endswith('fear') else f"사려던 회사가 있다면 나눠 사기를 미루지 않는 것이 좋다고 생각한다. 다만 100번에 {q['dip']}번은 도중에 5% 넘게 빠졌다."
    elif z < 0:
        do = f"새로 사는 속도를 늦추고 현금을 조금 남겨 두는 것이 좋다고 생각한다. 그래도 100번에 {q['up']}번은 올랐으니, 가진 주식을 이 그림만 보고 팔 까닭은 없다고 생각한다."
    else:
        do = '이 자리만 보고 더 사거나 팔 까닭은 없다고 생각한다.'
        # 옆자리 가운데 기록이 뚜렷한 곳으로 옮겨 가면 무엇을 바꿀지 미리 말한다
        money, mood = c.split('-')
        near = [(money + ('-calm' if mood == 'fear' else '-fear'), '겁이 걷히면' if mood == 'fear' else '시장이 겁을 먹으면'),
                (('less-' if money == 'more' else 'more-') + mood, '은행 돈이 ' + (('더뎌지면' if up else '더 빨리 줄면') if money == 'more' else ('빨리 늘면' if up else '덜 줄면')))]
        todo = [f"{when} {'나눠 사기를 시작하' if C[t]['gap'] > 0 else '새로 사는 속도를 늦추'}" for t, when in near if C.get(t, {}).get('gap')]
        do += f" {'고, '.join(todo)}는 것이 좋다고 생각한다." if todo else ' 살 회사는 실적과 주가를 보고 평소처럼 고르는 것이 좋다.'
    return {'mean': mean, 'do': do}


def words(o):
    """화면에 나갈 글(p는 돈, 심리, 그래서). 값이 바뀌면 글도 바뀐다. 사람이나 AI가 쓴 글(say)이 같은 key로 판에 있으면 그것이 앞선다."""
    m, now, w = o['map'], o['map']['now'], o['why']
    x, y, up, L = now['x'], now['y'], w['sum'] > 0, mind(o)
    big = max((p for p in w['parts'] if p['v'] * w['sum'] > 0), key=lambda p: abs(p['v']), default=None)
    o['h'] = ('돈은 빠르게 늘고, ' if x >= 75 and up else '돈은 조금 늘고, ' if x >= 50 and up else '돈은 더디게 늘고, ' if up else '돈은 줄고, ') + mood_head(L)
    o['here'] = ('돈은 늘고 ' if up and x >= 50 else '돈은 더디고 ' if up else '돈은 줄고 ') + ('겁은 크다' if y >= 50 else '태연하다')
    # 돈
    money = f"은행들이 연준에 맡겨 둔 돈(지준)이 13주 동안 {won(w['sum'])} {'늘었다' if up else '줄었다'}."
    if big:
        t = big['v'] > 0
        money += {'tga': f" 재무부가 통장에{'서' if t else ''} {won(big['v'])}를 {'푼' if t else '쌓은'} 몫이 가장 크다.",
                  'fed': f" 연준 자산과 그 밖에서 {won(big['v'])}가 {'들어온' if t else '빠진'} 몫이 가장 크다.",
                  'cash': f" 시중 현금{'에서' if t else '으로'} {won(big['v'])}가 {'돌아온' if t else '나간'} 몫이 가장 크다.",
                  'abroad': f" 해외 중앙은행이 {won(big['v'])}를 {'찾아간' if t else '더 맡긴'} 몫이 가장 크다."}[big['id']]
    if w['m4'] * w['sum'] < 0:
        money += f" 다만 최근 4주는 {won(w['m4'])} {'늘었다' if w['m4'] > 0 else '줄었다'}."
    # 심리: 지도의 겁이 언제 움직였는지, 나머지는 어느 쪽인지
    T, dy = [q for q in m['trail'] if q['d'] >= m['month']['d']], y - m['month']['y']
    step = max(zip(T, T[1:]), key=lambda q: (q[0]['y'] - q[1]['y']) * (1 if dy < 0 else -1), default=None)
    if abs(dy) < MOVE:
        mood = "VIX로 잰 겁은 한 달 전과 거의 같다."
    elif step and abs(step[0]['y'] - step[1]['y']) >= .7 * abs(dy):
        mood = f"VIX로 잰 겁은 {day(step[0]['d'])} 뒤 한 주 사이에 크게 {'줄었다' if dy < 0 else '커졌다'}."
    else:
        mood = f"VIX로 잰 겁은 한 달 동안 {'줄었다' if dy < 0 else '커졌다'}."
    wk = y - m['week']['y']   # 한 달은 줄었어도 이번 주에 다시 커졌으면 말한다(1/1: VIX가 12/31 하루에 16.8에서 18.0으로)
    if abs(wk) >= MOVE and (abs(dy) < MOVE or wk * dy < 0):
        mood += f" 다만 최근 한 주는 {'커졌다' if abs(dy) < MOVE and wk > 0 else '줄었다' if abs(dy) < MOVE else '다시 커졌다' if wk > 0 else '다시 줄었다'}."
    say = []
    for q in L[1:]:
        same = abs(q['d']) < MOVE
        if q['id'] == 'breadth':
            say.append(f"50일 평균 위에 있는 종목은 {q['was']}%에서 {q['v']}%로 {'늘' if float(q['v']) > float(q['was']) else '줄'}었" if q['v'] != q['was'] else f"50일 평균 위에 있는 종목은 {q['v']}% 그대로였")
        elif q['id'] == 'credit':
            say.append('회사채 투자자는 ' + (('한 달 전처럼 조심하고 있' if q['pos'] < 40 else '한 달 전처럼 태연했' if q['pos'] > 60 else '한 달 전과 비슷했') if same else ('마음을 놓았' if q['pos'] >= 50 else '한 달 전보다 덜 조심하고 있') if q['d'] > 0 else '더 조심하게 됐'))
        elif not same and (q['d'] > 0) != (dy < 0):   # 설문은 지도와 엇갈릴 때만 적는다. 같은 쪽이면 이름표로 넉넉하다
            say.append(f"개인 투자자 설문은 {'낙관' if q['d'] > 0 else '비관'}으로 기울었")
    if say:
        mood += ' ' + '고, '.join(say) + '다.'
    # 그래서
    num, C = (lambda q: f'{q}%'.replace('-', '−')), m['cells']
    less, more = [r for r in L if r['d'] >= MOVE], [r for r in L if r['d'] <= -MOVE]
    wait = [TURN[r['id']] for r in L if r['pos'] < 50 or r['d'] <= -MOVE]

    def need(k):   # k는 마지막 말끝: 2 해야, 3 하면
        return ' '.join(t[0] + t[k if t is wait[-1] else 1] for t in wait)
    if not wait:
        a, b = C['more-calm' if x >= 50 else 'less-calm']['avg'], C['more-fear' if x >= 50 else 'less-fear']['avg']
        so = '네 심리가 모두 태연한 쪽이다.' if len(L) == 4 else '심리가 모두 태연한 쪽이다.'
        so += f" 돈 사정이 비슷할 때 13주 뒤 S&P 500은 이렇게 태연할 때({num(a)})보다 겁이 클 때({num(b)}) 더 올랐다. 태연하다는 것이 더 오른다는 신호는 아니었다." if b > a else ' 하나라도 먼저 겁으로 돌아서는지 본다.'
    elif less and len(less) >= len(more):
        so = f"겁이 줄었다는 신호는 아직 {'반쪽이다' if len(less) * 2 <= len(L) else '다가 아니다'}. {need(2)} 시장 전체가 마음을 놓은 것이다."
    elif more:
        a, b = C['more-fear']['avg'], C['less-fear']['avg']
        so = '겁이 커지는 쪽이다.' + (f" 지난 기록에서 겁이 클 때의 13주 뒤 S&P 500은 은행 돈이 빨리 늘 때({num(a)})가 더딜 때({num(b)})보다 나았다. 지금 돈은 {'빨리 느는' if x >= 50 and up else '더딘' if up else '줄어드는'} 쪽이다." if a > b and y >= 50 else f' {need(2)} 겁이 걷힌 것이다.')
    else:
        so = f'한 달 새 크게 달라진 심리가 없다. {need(3)} 겁이 걷히는 첫 신호다.'
    o['p'] = [money, mood, so]
    o['act'] = act(('more' if x >= 50 else 'less') + '-' + ('fear' if y >= 50 else 'calm'), C, up)
    n = o.get('next')
    if n and abs(n['v']) >= 50:
        fill = n['v'] > 0
        o['watch'] = f"재무부 통장은 {day(n['to'])} {won(n['level'])}로 {day(n['from'])}보다 {won(n['v'])} {'늘었다' if fill else '줄었다'}. "
        # 하루 잔액이 움직여도 주 평균은 늦게 따라온다. 다음 평균까지 같은 쪽일 때만 다음 발표를 말한다
        soon = n['week'] * n['v'] > 0 and abs(n['week']) >= 100
        o['watch'] += (f"다음 발표에서 은행들의 돈을 {'누르는' if fill else '늘리는'} 쪽이다." if soon else f"다음 발표에는 덜 보여도, 이 수준이 이어지면 그다음부터 은행들의 돈을 {'누를' if fill else '늘릴'} 수 있다.")
    return o


def build(a):
    bad, day = [], (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date().isoformat()
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(fred, 'WRESBAL', a.fred)] + [ex.submit(yahoo, q) for q in ('%5EGSPC', '%5EVIX', '%5EVIX3M')]
        res, spx, v, v3 = [j.result() for j in jobs]
    # 목요일 발표는 시리즈마다 몇 분씩 다르게 올라온다. 네 가지가 모두 나온 주까지만 써서 지도와 막대와 글이 같은 주를 말하게 한다(1/1 아침에 지준만 먼저 올라와 어긋났다)
    w = why(a.fred, res)
    res = [q for q in res if q[0] <= w['to']]
    spx, v, v3 = Line(spx), dict(v), dict(v3)
    ratio = Line([(d, v[d] / v3[d]) for d in v if d in v3])
    money, fear = axes(res, ratio)
    last = ratio.d[-1]
    days, d = [], START
    while d < last:
        days.append(d)
        d = add(d, 7)
    days.append(last)
    xs, rawx = spots(money, days)
    ys, rawy = spots(fear, days)
    P = [{'d': q, 'x': round(x), 'y': round(y)} for q, x, y in zip(days, xs, ys) if x is not None and y is not None]
    end = dt.date.fromisoformat(last)

    def ago(n):   # n일 전에 가장 가까운 발자국
        return min(P[:-1], key=lambda p: abs((end - dt.date.fromisoformat(p['d'])).days - n))
    cells = record(days[:-1], xs, ys, spx)
    o = {'date': day, 'asof': {'money': res[-1][0], 'mood': last},
         'map': {'trail': P[-14:], 'now': P[-1], 'week': ago(7), 'month': ago(28), 'cells': cells,
                 'x13': round(100 * rawx[-1], 1), 'ratio': round(rawy[-1], 2), 'vix': round(v[last], 2)},
         'why': w, 'money': [], 'mood': []}

    def put(where, *k, **kw):
        try:
            o[where].append(row(*k, **kw))
        except Exception as e:  # noqa: BLE001  한 줄이 막혀도 나머지는 나간다
            bad.append(f'{k[1]}: {type(e).__name__} {e}')

    def tryit(n, f):
        try:
            return f()
        except Exception as e:  # noqa: BLE001
            bad.append(f'{n}: {type(e).__name__} {e}')
    # 돈의 값: 은행끼리 하루 빌리는 이자가 연준이 주는 이자보다 얼마나 비싼가(닷새 평균)

    def cost():
        so, io_ = fred('SOFR', a.fred, '2023-06-01'), Line(fred('IORB', a.fred, '2023-06-01'))
        s = Line([(q, 100 * (z - io_.at(q))) for q, z in so if io_.at(q) is not None])
        return s, lambda q: (lambda i: sum(s.v[i - 4:i + 1]) / 5 if i >= 4 else None)(s.i(q))
    c = tryit('하루짜리 돈값', cost)
    if c:
        put('money', 'cost', '하루짜리 돈값', '은행끼리 하루 빌리는 이자에서 연준 이자를 뺀 값, 낮을수록 넉넉', c[0], '%p', 2, f=c[1], up=-1, show=lambda q: f'{q / 100:+.2f}'.replace('-', '−'))
    s = tryit('회사채', lambda: Line(fred('BAMLH0A0HYM2', a.fred, '2023-01-01')))
    if s:
        put('mood', 'credit', '회사채 투자자', '하이일드 스프레드', s, '%', 2, up=-1)
    z = tryit('개인 설문', lambda: Line([(q, r['aaii']['bull'] - r['aaii']['bear']) for q, r in hub(a.hub, 'us_sentiment.json')['data'].items() if r.get('aaii')]))
    if z:
        k = hub(a.hub, 'sent_mix.json')['z']
        put('mood', 'survey', '개인 투자자 설문', '낙관 빼기 비관(AAII)', z, '%p', 1, est=(k['aa_mu'], k['aa_sd']), every='매주', show=lambda q: f'{q:+.1f}'.replace('-', '−'))
    b = tryit('오르는 종목', lambda: Line([(q, r['spx']['a50']) for q, r in hub(a.hub, 'us_breadth.json')['data'].items() if (r.get('spx') or {}).get('a50') is not None]))
    if b:
        put('mood', 'breadth', '오름세 종목 수', '50일 평균 위 비율', b, '%', 0)

    def tga():
        r = Line([tuple(q) for q in hub(a.hub, 'tga_daily.json')['rows']])
        fr = res[-1][0]
        if r.d[-1] <= fr:
            return None
        # 지준은 목요일부터 수요일까지의 평균으로 발표된다. 남은 날은 마지막 잔액이 이어진다고 보고 다음 평균을 미리 셈한다
        week = 10 * sum(r.at(add(fr, k)) for k in range(1, 8)) / 7
        return {'from': r.day(fr), 'to': r.d[-1], 'level': round(10 * r.v[-1]), 'v': round(10 * (r.v[-1] - r.at(fr))), 'week': round(week - o['why']['tga'])}
    o['next'] = tryit('재무부 통장', tga)
    o['key'] = f"{cell(P[-1]['x'], P[-1]['y'])}|{o['asof']['money']}|{last}"
    o['bad'] = bad
    return words(o)


def merge(a):
    """판에 끼운다. 판에 사람이나 AI가 쓴 글(flow.say)이 있고 같은 자료(key)를 보고 쓴 것이면 그 글을 쓴다."""
    with open(a.merge, encoding='utf-8') as f:
        d = json.load(f)
    try:
        with open(a.flow, encoding='utf-8') as f:
            n = json.load(f)
        say = (d.get('flow') or {}).get('say') or {}
        if say.get('key') == n['key']:
            n.update({k: say[k] for k in ('h', 'p') if say.get(k)})
        if say:
            n['say'] = say
        d['flow'] = n
    except (OSError, ValueError, KeyError) as e:   # 이 칸이 없어도 판은 나간다
        print(f'flow 없음: {e}')
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--out', required=True)
    ap.add_argument('--fred')
    ap.add_argument('--merge')
    ap.add_argument('--flow')
    a = ap.parse_args()
    o = merge(a) if a.merge else build(a)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(a.out + '.tmp', a.out)
    if not a.merge:
        print(o['key'], o['h'], *o['p'], o.get('watch', ''), *('못 받음 ' + b for b in o['bad']), sep='\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
