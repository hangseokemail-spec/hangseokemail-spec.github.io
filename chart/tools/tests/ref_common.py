# 참고 표시(xref) 검사 공용 자료 — 이 저장소 안 자료만(야후 없이): 종목·SPY OHLCV = chart/data/t/<티커>.json 'chart'(최근 320봉),
# VIX = stock/data/px/IDX_VIX.json(종가). 운영(서버 시세 캐시 420봉)보다 짧지만 같은 함수에 같은 자료를 넣어 비교하는 데는 충분하다.
import json, os, sys, datetime as dt
import pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))


def ohlcv(t):
    p = os.path.join(ROOT, 'chart', 'data', 't', f'{t}.json')
    if not os.path.exists(p):
        return None
    ch = json.load(open(p))['chart']
    df = pd.DataFrame({'o': ch['o'], 'h': ch['h'], 'l': ch['l'], 'c': ch['c'], 'v': ch['v']}, index=pd.to_datetime(ch['t'])).astype('float64')
    df.index = df.index.normalize()
    return df[~df.index.duplicated()].dropna()


def px(name):
    p = os.path.join(ROOT, 'stock', 'data', 'px', f'{name}.json')
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    s = str(d['d0']); cur = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); dates = [cur]
    for g in d['dd'][:len(d['c']) - 1]:
        cur += dt.timedelta(days=g); dates.append(cur)
    return pd.Series(d['c'], index=pd.to_datetime(dates), dtype='float64')


def load():
    U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
    tick = [x['t'] for x in U['list'] if not x.get('auto')]
    sectors = {x['t']: x.get('sector', '?') for x in U['list']}
    data = {}
    for t in tick:
        d = ohlcv(t)
        if d is not None and len(d) >= 200:
            data[t] = d
    return data, ohlcv('SPY'), px('IDX_VIX'), sectors
