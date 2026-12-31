#!/usr/bin/env python3
"""Seoks Daily 「유동성과 심리」 칸(flow)을 코드로 만든다(AI 안 부름). 화면은 daily/flow.js.

  python3 core/daily/flow.py --hub . --out <flow.json> [--fred <폴더>]     칸 하나를 만든다
  python3 core/daily/flow.py --merge <판.json> --flow <flow.json> --out <합친 판.json>     판에 끼운다

석스님 12/31 10:31 "다양한 지표들을 바탕으로 유동성과 심리를 확인할 수 있는 정량 데이터들을 잘 엮고 분석해서 한 탭으로 변화를 확인할 수 있게".
지도의 가로는 은행 지급준비금(주간 평균)의 13주 변화율, 세로는 VIX÷석 달 VIX(닷새 평균). 둘 다 지난 3년 가운데 몇 번째인지(0~100)로 둔다.
칸마다 적는 지난 기록은 돌릴 때마다 2010년부터 다시 센다. 그래서 새 주가 지나면 저절로 채점에 들어간다. 고른 까닭과 시험은 FLOW.md.
합친 점수는 만들지 않는다. 못 받은 값은 빼고 bad에 적는다. 하이일드 스프레드가 들어 있어 결과는 비공개 장부에만 둔다.
"""
import argparse
import bisect
import csv
import datetime as dt
import io
import json
import os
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
    got, runs, prev = {}, {}, None
    for d, x, y in zip(days, xs, ys):
        k = spx.i(d) + 1
        if x is None or y is None or k + AHEAD >= len(spx.v):
            continue
        r, low = spx.v[k + AHEAD] / spx.v[k] - 1, min(spx.v[k:k + AHEAD + 1]) / spx.v[k] - 1
        c = cell(x, y)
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
    return out


def why(folder):
    """지준이 13주 동안 왜 움직였나. 모두 같은 표(H.4.1)의 주간 평균이라 더하면 꼭 맞는다. 단위 억 달러."""
    s = {k: dict(fred(i, folder, '2026-01-01')) for k, i in (('res', 'WRESBAL'), ('tga', 'WTREGEN'), ('cash', 'WCURCIR'), ('abroad', 'WREPOFOR'))}
    to = max(set.intersection(*(set(v) for v in s.values())))
    fr = add(to, -91)
    c = {k: round((v[to] - v[fr]) / 100) for k, v in s.items()}
    parts = [{'id': 'tga', 'n': '재무부 통장', 'v': -c['tga']}, {'id': 'cash', 'n': '시중 현금', 'v': -c['cash']}, {'id': 'abroad', 'n': '해외 중앙은행 예치', 'v': -c['abroad']}]
    parts.append({'id': 'fed', 'n': '연준 자산과 그 밖', 'v': c['res'] - sum(p['v'] for p in parts)})
    return {'from': fr, 'to': to, 'level': round(s['res'][to] / 100), 'sum': c['res'], 'm4': round((s['res'][to] - s['res'][add(to, -28)]) / 100), 'parts': parts}


def row(i, n, what, line, unit, dp, f=None, up=1, gap=28, show=None, every='날마다', est=None):
    """한 줄: 한 달 전 자리와 지금 자리. up=1이면 값이 클수록 오른쪽(풀림, 욕심)."""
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


def josa(w, a, b):
    c = ord(w[-1]) - 0xac00
    return w + (a if 0 <= c < 11172 and c % 28 else b)


def words(o):
    """화면에 나갈 글. 값이 바뀌면 글도 바뀐다. 사람이나 AI가 쓴 글(say)이 같은 key로 판에 있으면 그것이 앞선다."""
    m, now, mon, w = o['map'], o['map']['now'], o['map']['month'], o['why']
    x, y, dy = now['x'], now['y'], now['y'] - mon['y']
    big = max((p for p in w['parts'] if p['v'] * w['sum'] > 0), key=lambda p: abs(p['v']), default=None)
    up = w['sum'] > 0
    head = '돈은 빠르게 늘고, ' if x >= 75 and up else '돈은 조금 늘고, ' if x >= 50 and up else '돈은 더디게 늘고, ' if up else '돈은 줄고, '
    head += '겁은 한 달 새 걷혔다' if dy <= -25 else '겁은 한 달 새 커졌다' if dy >= 25 else '시장은 태연하다' if y < 50 else '겁은 아직 남았다'
    p = [f"은행에 남은 돈(지준)이 13주 동안 {won(w['sum'])} {'늘었습니다' if up else '줄었습니다'}."]
    if big:
        t = big['v']
        p[0] += {'tga': f" 연준이 아니라 재무부가 통장에서 {won(t)}를 꺼내 쓴 덕입니다." if t > 0 else f" 재무부가 통장에 {won(t)}를 쌓은 몫이 가장 큽니다.",
                 'fed': f" 연준 자산 쪽에서 {won(t)}가 {'나왔습니다' if t > 0 else '빠졌습니다'}.",
                 'cash': f" 시중 현금이 {won(t)} {'줄어' if t > 0 else '늘어'} 생긴 변화가 가장 큽니다.",
                 'abroad': f" 해외 중앙은행이 연준에 맡긴 돈이 {won(t)} {'줄어든' if t > 0 else '늘어난'} 몫이 가장 큽니다."}[big['id']]
    if w['m4'] * w['sum'] < 0:
        p[0] += f" 최근 4주만 보면 {won(w['m4'])} {'늘었습니다' if w['m4'] > 0 else '줄었습니다'}."
    move = '크게 내려왔습니다' if dy <= -25 else '크게 올랐습니다' if dy >= 25 else '조금 내려왔습니다' if dy < -5 else '조금 올랐습니다' if dy > 5 else '거의 그대로입니다'
    p.append(f"옵션 시장의 겁은 한 달 새 100 가운데 {mon['y']}에서 {y}{'으로' if str(y)[-1] in '036' else '로'} {move}.")
    # 심리끼리 엇갈리는지: 지도와 반대편에 있는 줄
    calm = y < 50
    odd = [r['n'] for r in o['mood'] if (r['pos'] < 40 if calm else r['pos'] > 60)]
    if odd:
        p[1] += f" 그런데 {josa('과 '.join(odd) if josa(odd[0], '과', '와')[-1] == '과' else '와 '.join(odd), '은', '는')} 아직 {'조심하는' if calm else '욕심내는'} 쪽입니다."
    c, b = m['cells'][cell(x, y)], m['cells']['all']
    other = m['cells'][cell(x, 100 - y if y != 50 else 0)]
    gap = c['avg'] - b['avg']
    num = lambda q: f'{q}%'.replace('-', '−')  # noqa: E731
    p.append(f"지난 16년에 지금 같은 칸이던 {c['n']}주는 13주 뒤 S&P 500이 평균 {num(abs(c['avg']))} {'올랐습니다' if c['avg'] >= 0 else '내렸습니다'}. " + (f"아무 때의 {num(b['avg'])}와 비슷하고, " if abs(gap) < 1 else f"아무 때의 {num(b['avg'])}보다 {'높고' if gap > 0 else '낮고'}, ")
             + f"돈 사정이 같으면서 {'겁이 클' if calm else '태연할'} 때는 {num(other['avg'])}였습니다.")
    o['h'], o['p'] = head, p
    n = o.get('next')
    if n:
        o['watch'] = f"{int(n['from'][5:7])}월 {int(n['from'][8:])}일 뒤 재무부 통장이 {won(n['v'])} {'다시 찼습니다' if n['v'] > 0 else '더 비었습니다'}. 그만큼 다음 발표에서 은행에 남은 돈은 {'줄어드는' if n['v'] > 0 else '늘어나는'} 쪽입니다."
    return o


def build(a):
    bad, day = [], (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date().isoformat()
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(fred, 'WRESBAL', a.fred)] + [ex.submit(yahoo, q) for q in ('%5EGSPC', '%5EVIX', '%5EVIX3M')]
        res, spx, v, v3 = [j.result() for j in jobs]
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
         'why': why(a.fred), 'money': [], 'mood': []}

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
        put('mood', 'breadth', '오름세 종목', '50일 평균 위 비율', b, '%', 0)

    def tga():
        r = Line([tuple(q) for q in hub(a.hub, 'tga_daily.json')['rows']])
        fr = res[-1][0]
        return {'from': r.day(fr), 'to': r.d[-1], 'v': round(10 * (r.v[-1] - r.at(fr)))} if r.d[-1] > fr else None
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
