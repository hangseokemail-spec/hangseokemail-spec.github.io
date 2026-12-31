#!/usr/bin/env python3
"""Seoks Daily 경제 지표 카드 다섯을 코드로 만든다(AI 안 부름, 12/31 석스님 "중요한 경제 지표들은 카드형태로").

  python3 core/daily/indic.py --hub . --out <indic.json> [--fred <폴더>] [--old <앞 indic.json>]

원천: 하이일드 스프레드 FRED BAMLH0A0HYM2, 달러와 10년물 야후(DX-Y.NYB, ^TNX), 공포와 탐욕 core/series/us_sentiment.json, VIX core/series/vix.json.
--fred는 <시리즈>.csv를 미리 받아 둔 폴더(FRED가 막힌 자리에서 쓴다). 못 받은 카드는 --old의 지난 값과 날짜를 그대로 두고, 그것도 없으면 뺀다. 값은 지어내지 않는다.
`stat`은 글 쓰는 이가 "지금 어떤 수준이고 무엇이 바뀌었나"를 셈하지 않고 쓰게 하는 숫자다(화면에는 안 나온다).
비공개 장부에만 쓴다. 하이일드 스프레드는 권리자(ICE)가 공개를 막아 둔 자료다.
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import sys
import urllib.request

N = 120   # 그림에 쓰는 날 수(약 여섯 달)


def get(u):
    h = {} if 'stlouisfed' in u else {'User-Agent': 'Mozilla/5.0'}   # FRED는 브라우저 이름을 대면 끊는다
    for k in range(3):   # FRED는 이름이 맞아도 가끔 끊는다
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=25) as r:
                return r.read().decode('utf-8', 'replace')
        except OSError:
            if k == 2:
                raise


def fred(sid, folder):
    p = folder and os.path.join(folder, sid + '.csv')
    since = (dt.date.today() - dt.timedelta(days=1130)).isoformat()
    t = open(p, encoding='utf-8').read() if p and os.path.exists(p) else get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}')
    out = []
    for r in list(csv.reader(io.StringIO(t)))[1:]:
        try:
            out.append((dt.date.fromisoformat(r[0]).isoformat(), float(r[1])))
        except (ValueError, IndexError):
            pass
    return out


def yahoo(sym):
    j = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=3y&interval=1d'))['chart']['result'][0]
    off, d = j['meta'].get('gmtoffset', -18000), {}
    for t, c in zip(j['timestamp'], j['indicators']['quote'][0]['close']):
        if c is not None:
            d[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date().isoformat()] = round(c, 3)
    return sorted(d.items())


def hub(path, name):
    with open(os.path.join(path, 'core', 'series', name), encoding='utf-8') as f:
        return json.load(f)


def fg(h):
    return sorted((d, r['fg']) for d, r in hub(h, 'us_sentiment.json')['data'].items() if r.get('fg') is not None)


def vix(h):
    j = hub(h, 'vix.json')
    d = {r[0]: r[1] for r in j['hist']}
    d[j['last']['date']] = j['last']['close']
    return sorted(d.items())


# 이름, 단위, 바뀐 폭의 단위, 소수 자리, 받는 법
CARDS = [
    ('hy', '하이일드 스프레드', '%', '%p', 2, lambda a: fred('BAMLH0A0HYM2', a.fred)),
    ('usd', '달러 지수', '', '', 2, lambda a: yahoo('DX-Y.NYB')),
    ('fg', '공포와 탐욕', '점', '점', 0, lambda a: fg(a.hub)),
    ('t10', '미국 10년물 금리', '%', '%p', 2, lambda a: yahoo('%5ETNX')),
    ('vix', 'VIX', '', '', 2, lambda a: sorted({**dict(yahoo('%5EVIX')), **dict(vix(a.hub))}.items())),
]


def ago(s, n=28):
    """n일 전까지 나온 마지막 값"""
    d = (dt.date.fromisoformat(s[-1][0]) - dt.timedelta(days=n)).isoformat()
    return next((r for r in reversed(s) if r[0] <= d), None)


def month(s, dp):
    a = ago(s)
    return a and [a[0], round(s[-1][1] - a[1], dp)]


def stat(s, dp):
    """그린 기간 안의 자리, 5거래일과 한 달(28일, 유동성과 심리 탭과 같은 날) 전, 가장 높은 날과 낮은 날"""
    v = [x for _, x in s]
    far = lambda k: [s[-1 - k][0], round(v[-1] - v[-1 - k], dp)] if len(s) > k else None
    hi, lo = max(s, key=lambda r: r[1]), min(s, key=lambda r: r[1])
    return {'rank': round(100 * sum(x <= v[-1] for x in v) / len(v)), 'd5': far(5), 'm1': month(s, dp), 'hi': hi, 'lo': lo, 'avg': round(sum(v) / len(v), max(dp, 1))}


MOVE = 10   # 3년 자리가 28일 새 이만큼 넘게 움직여야 달라졌다고 본다. 유동성과 심리 탭(flow.py)과 같은 값


def side(i, v, t):
    """주식에 부담인가. 수준이 먼저고, 한 달 변화는 뚜렷할 때만 판정을 누그러뜨린다. 견주는 기간(3년), 한 달(28일), 뚜렷함(10)은 유동성과 심리 탭과 같다.
    부담: 3년 가운데 위쪽 4분의 1에 있고, 한 달 새 자리가 10 넘게 내려오지 않음. VIX는 20 이상도 부담.
    안심: 3년의 가운데 아래에 있고, 한 달 새 자리가 10 넘게 오르지 않음. 나머지는 가운데.
    공포와 탐욕은 이미 1년과 견준 점수라 25 이하와 75 이상만 부담. 3년 자료가 없으면 가운데."""
    if i == 'fg':
        return '부담' if v <= 25 or v >= 75 else '가운데'
    if i == 'vix' and v >= 20:
        return '부담'
    r, was = t['rank3y'], t['was3y']
    if r is None:
        return '가운데'
    return '부담' if r >= 75 and r - was > -MOVE else '안심' if r <= 50 and r - was < MOVE else '가운데'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--out', required=True)
    ap.add_argument('--fred')
    ap.add_argument('--old')
    a = ap.parse_args()
    old = {}
    if a.old and os.path.exists(a.old):
        with open(a.old, encoding='utf-8') as f:
            old = {c['id']: c for c in json.load(f)['cards']}
    cards, bad = [], []
    for i, n, u, cu, dp, src in CARDS:
        try:
            full = src(a)
            s = full[-N:]
            if len(s) < 2:
                raise ValueError(f'값이 {len(s)}개뿐')
            (_, p), (d, v) = s[-2:]
            c = {'id': i, 'n': n, 'v': f'{v:.{dp}f}', 'u': u, 'chg': round(v - p, dp), 'cu': cu, 'dp': dp, 'date': d, 'hist': s, 'stat': stat(s, dp)}
            y3 = [x for _, x in full[-756:]]
            c['stat']['rank3y'] = round(100 * sum(x <= v for x in y3) / len(y3)) if len(y3) > 600 else None
            m = ago(full)
            c['stat']['was3y'] = round(100 * sum(x <= m[1] for x in y3) / len(y3)) if len(y3) > 600 and m else None
            c['side'] = side(i, v, c['stat'])
            if i in old and old[i]['date'] > d:   # 받은 것이 앞 판보다 옛것이면 앞 판을 둔다
                c = old[i]
        except Exception as e:  # noqa: BLE001  한 카드가 막혀도 나머지는 나간다
            bad.append(f'{n}: {type(e).__name__} {e}')
            c = old.get(i)
        if c:
            cards.append(c)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump({'cards': cards, 'bad': bad}, f, ensure_ascii=False, indent=1)
    for c in cards:
        print(c.get('side'), c['n'], c['v'] + c['u'], c['chg'], c['date'], len(c['hist']), json.dumps(c.get('stat'), ensure_ascii=False))
    print('\n'.join('못 받음 ' + b for b in bad))
    return 0 if cards else 1


if __name__ == '__main__':
    sys.exit(main())
