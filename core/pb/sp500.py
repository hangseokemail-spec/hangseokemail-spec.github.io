"""지금의 S&P 500 명단. 석스님은 S&P 500 밖의 회사는 사지 않는다(2026-12-22). 순위와 추천은 이 안에서만 고른다."""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.abspath(os.path.join(HERE, '..', 'data', 'index_members.json'))
LEAST = 480


def members(path=LIST, extra=os.path.join(HERE, 'sp500.json')):
    """→ (티커 집합, 명단을 확인한 날). 공용 명단에 그 뒤의 편입과 제외를 얹는다. 명단이 온전하지 않으면 ValueError"""
    with open(path, encoding='utf-8') as f:
        base = json.load(f)
    with open(extra, encoding='utf-8') as f:
        more = json.load(f)
    names, asof = set(base.get('sp500') or []), base.get('sp500_asof') or ''
    if len(names) < LEAST:
        raise ValueError(f'S&P 500 명단이 {len(names)}개뿐입니다')
    for x in more['changes']:
        if x['date'] >= asof:
            names = names - set(x['out']) | set(x['in'])
    return names, max(asof, more['checked'])


HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
PAIR = {'GOOG': 'GOOGL', 'FOX': 'FOXA', 'NWS': 'NWSA', 'BRK-A': 'BRK-B'}      # 한 회사의 두 주식은 한 자리로 센다


def biggest(inside, n=200, hub=HUB):
    """미국에 상장된 회사 전체의 시가총액 n위 안에 드는 S&P 500 회사의 티커 집합(석스님 2026-12-22: 너무 작은 기업은 관심이 없다).
    날마다 새로 재는 펀더멘털의 값을 먼저 쓰고, 없는 회사는 회사 정보 표로 채운다.
    펀더멘털은 주식이 두 종류인 회사를 한 종류만 세어 작게 잴 때가 있어, 표의 4분의 3에 못 미치면 표를 믿는다."""
    with open(os.path.join(hub, 'core', 'data', 'companies', 'us_profile.json'), encoding='utf-8') as g:
        prof = json.load(g)
    rows = (dict(zip(prof['cols'], r)) for r in prof['rows'])
    cap = {r['t']: r['mcap'] for r in rows if r['mcap'] and not r['etf']}
    for f in glob.glob(os.path.join(hub, 'fund', 'g[0-9].json')):
        with open(f, encoding='utf-8') as g:
            for t, x in json.load(g).items():
                v = (x.get('mc') or 0) / 1e6
                if v and v >= .75 * cap.get(t, 0):
                    cap[t] = v
    if len(inside & set(cap)) < LEAST:
        raise ValueError(f'시가총액을 아는 S&P 500 회사가 {len(inside & set(cap))}곳뿐입니다')
    firms = set(sorted((t for t in cap if PAIR.get(t) not in cap), key=lambda t: -cap[t])[:n])
    return (firms | {t for t, one in PAIR.items() if one in firms}) & inside
