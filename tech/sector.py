#!/usr/bin/env python3
"""섹터별 한눈 화면(tech/sector.html)의 자료. 이미 셈한 data/t/*.json만 읽는다. engine.py build가 끝에 부른다.
  python3 tech/sector.py      data/s/index.json(섹터 견줌)과 data/s/<섹터>.json(회사 칸)을 다시 쓴다
위, 근처, 아래는 지금 종가가 200일선에서 얼마나 떨어졌는지만 말한다. 5년 자료로 세어 보니 앞을 맞히는 힘이 없어(past) 화면에 그대로 적는다."""
import csv
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.environ.get('RUNNER_HUB') or os.path.dirname(HERE)
OUT = os.path.join(HERE, 'data')
NEAR = 3        # 200일선에서 3% 안쪽이면 '근처'
STEP = 3        # 칸 그림은 사흘에 한 점(마지막 날은 꼭 넣음)
AHEAD = 13      # 신호 뒤 13주를 S&P 500과 견준다
BIG = ['AAPL', 'GOOGL', 'MSFT', 'NVDA', 'AMZN', 'SPCX', 'ANT', 'META', 'TSLA']   # 12/31 석스님이 주신 그림의 아홉 회사
TWIN = {'GOOG', 'FOX', 'NWS', 'BRK-A', 'PSTG'}     # 같은 회사의 다른 주식과 옛 티커는 한 번만 센다
KEYS = [('big', '빅테크'), ('tech', '기술'), ('comm', '통신'), ('disc', '경기소비재'), ('stap', '필수소비재'), ('heal', '헬스케어'),
        ('fina', '금융'), ('indu', '산업재'), ('ener', '에너지'), ('mate', '소재'), ('util', '유틸리티'), ('real', '부동산')]
GICS = {'Information Technology': '기술', 'Communication Services': '통신', 'Consumer Discretionary': '경기소비재', 'Consumer Staples': '필수소비재',
        'Health Care': '헬스케어', 'Financials': '금융', 'Industrials': '산업재', 'Energy': '에너지', 'Materials': '소재', 'Utilities': '유틸리티', 'Real Estate': '부동산'}
EXTRA = {'ANT': '기술'}


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return json.load(f)


def book():
    """→ {티커: 섹터}, {티커: 시가총액}. TOP100과 같은 나눔(Finviz)이 먼저, 없으면 S&P 500 명단의 섹터."""
    d = read(HUB, 'core', 'data', 'companies', 'us_profile.json')
    i = {c: k for k, c in enumerate(d['cols'])}
    sec = {r[i['t']]: r[i['sector']] for r in d['rows']}
    cap = {r[i['t']]: r[i['mcap']] or 0 for r in d['rows']}
    with open(os.path.join(HUB, 'chart', 'db', 'sp500.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            t = r['Symbol'].replace('.', '-')
            sec[t] = sec.get(t) or GICS.get(r['GICS Sector'])
    return {**EXTRA, **{t: s for t, s in sec.items() if s}}, cap


def light(c, m):
    if not m:
        return None
    g = (c / m - 1) * 100
    return 'up' if g >= NEAR else 'down' if g <= -NEAR else 'near'


def cell(o):
    """회사 한 칸. 선은 그 회사의 최저와 최고를 0~999로 고른 값이라 파일이 작다."""
    d = o['d']
    c, m, r, n = d['c'], d['b'], d['i']['r'], len(d['c'])
    at = sorted({*range(n - 1, -1, -(STEP if n > 120 else 1)), 0})
    lo = min([c[i] for i in at] + [m[i] for i in at if m[i]])
    hi = max([c[i] for i in at] + [m[i] for i in at if m[i]])
    q = lambda v: None if v is None else round((v - lo) / ((hi - lo) or 1) * 999)
    whole = n >= 250
    return {'t': o['t'], 'n': o['n'], 'px': c[-1], 'light': light(c[-1], m[-1]), 'gap': round((c[-1] / m[-1] - 1) * 100, 1) if m[-1] else None,
            'rsi': round(r[-1]) if r[-1] is not None else None, 'ret': round((c[-1] / c[0] - 1) * 100, 1), 'whole': whole, 'from': d['t'][0],
            'c': [q(c[i]) for i in at], 'm': [q(m[i]) for i in at], 'r': [None if r[i] is None else round(r[i]) for i in at],
            's': ''.join('-' if not m[i] else '0' if c[i] >= m[i] else '3' for i in at)}


def past(all_):
    """지난 5년, 매주 신호마다 13주 뒤에 S&P 500보다 나았던 비율. 지금 명단으로 세어 사라진 회사가 빠진다."""
    spy = dict(zip(all_['SPY']['w']['t'], all_['SPY']['w']['c']))
    n, win = defaultdict(int), defaultdict(int)
    for t, o in all_.items():
        w = o['w']
        if t in ('SPY', 'QQQ') or t in TWIN:
            continue
        for i in range(len(w['t']) - AHEAD):
            k, a, b = light(w['c'][i], w['b'][i]), spy.get(w['t'][i]), spy.get(w['t'][i + AHEAD])
            if k and a and b:
                n[k] += 1
                win[k] += w['c'][i + AHEAD] / w['c'][i] > b / a
    return {k: [round(100 * win[k] / n[k]), n[k]] for k in ('up', 'near', 'down') if n[k]}


def share(firms, day):
    """그날 200일선 위에 있던 회사 수와 200일선이 있던 회사 수."""
    on = have = 0
    for o, at in firms:
        i = at.get(day)
        if i is not None and o['d']['b'][i]:
            have += 1
            on += o['d']['c'][i] >= o['d']['b'][i]
    return on, have


def build():
    ix = read(OUT, 'index.json')
    all_ = {r[0]: read(OUT, 't', r[0] + '.json') for r in ix['rows']}
    sec, cap = book()
    days = all_['SPY']['d']['t']
    asof, week = days[-1], days[-6]
    dst = os.path.join(OUT, 's')
    os.makedirs(dst, exist_ok=True)
    out, lost = [], [t for t in all_ if t not in sec and t not in TWIN and t not in ('SPY', 'QQQ')]
    for key, name in KEYS:
        ts = [t for t in BIG if t in all_] if key == 'big' else sorted((t for t in all_ if sec.get(t) == name and t not in TWIN), key=lambda t: -cap.get(t, 0))
        firms = [(all_[t], {d: i for i, d in enumerate(all_[t]['d']['t'])}) for t in ts]
        on, have = share(firms, asof)
        was, had = share(firms, week)
        line = [round(100 * a / b) if b else None for a, b in (share(firms, d) for d in days[::-STEP][::-1])]
        out.append({'k': key, 'n': name, 'all': len(ts), 'on': on, 'have': have, 'was': was if had == have else None, 'line': line})
        dump(os.path.join(dst, key + '.json'), {'k': key, 'n': name, 'asof': asof, 'rows': [cell(all_[t]) for t in ts]})
    dump(os.path.join(dst, 'index.json'), {'asof': asof, 'week': week, 'from': days[0], 'near': NEAR, 'past': past(all_), 'rows': out, 'lost': lost})
    print('섹터', len(out), '회사', sum(r['all'] for r in out[1:]), '섹터를 모르는 곳', lost)


def dump(path, o):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.tmp', path)


if __name__ == '__main__':
    build()
