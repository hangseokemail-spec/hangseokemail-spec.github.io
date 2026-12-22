"""지금의 S&P 500 명단. 석스님은 S&P 500 밖의 회사는 사지 않는다(2026-12-22). 순위와 추천은 이 안에서만 고른다."""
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
