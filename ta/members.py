"""목록 거르기에 쓰는 구성 종목: 나스닥100, S&P 500, 시가총액 50위. 결과는 ta/data/members.json이며 다른 앱도 함께 읽는다.

화면에서 거르는 데만 쓴다. 지금의 구성 종목이므로 과거 시험에 쓰면 살아남은 종목만 고르는 잘못이 된다.
S&P 500은 통합 PB와 같은 core/pb/sp500.py를 쓴다(공용 명단에 그 뒤의 편입과 제외를 얹은 것).
나머지 지수 목록은 core/data/index_members.json(서버가 받는 파일)이 있으면 그것을, 없으면 회사 정보 표와 종목 명부를 쓴다.
"""
import importlib.util
import json
import os
import sys

import data as D

SAME = {'GOOG': 'GOOGL', 'BRK-A': 'BRK-B', 'FOX': 'FOXA', 'NWS': 'NWSA'}      # 한 회사의 두 주식


def _read(*p):
    try:
        with open(os.path.join(D.HUB, *p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def sp500():
    """(티커 집합, 확인한 날). 공용 코드를 읽지 못하면 (빈 집합, None)이고, 부르는 쪽이 예전 길로 간다."""
    try:
        s = importlib.util.spec_from_file_location('pb_sp500', os.path.join(D.HUB, 'core', 'pb', 'sp500.py'))
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        return m.members()
    except Exception as e:                       # 남의 파일이 깨져도 타점의 매일 갱신은 멈추지 않는다
        print(f'공용 S&P 500 명단을 읽지 못했습니다: {e!r}', file=sys.stderr)
        return set(), None


def members():
    prof, uni, live = _read('core', 'data', 'companies', 'us_profile.json'), _read('chart', 'db', 'universe.json'), _read('core', 'data', 'index_members.json')
    rows = [dict(zip(prof.get('cols', []), r)) for r in prof.get('rows', [])]
    ndx, spx = live.get('ndx100') or [], live.get('sp500') or []
    src = dict(ndx100=(live.get('ndx100_asof') or live.get('asof')) if ndx else (prof.get('asof_range') or [None])[-1], sp500=(live.get('sp500_asof') or live.get('asof')) if spx else uni.get('asof'), top50=(prof.get('asof_range') or [None])[-1])
    if len(ndx) < 90:
        ndx = [r['t'] for r in rows if 'NDX' in (r['index'] or '') and not r['etf']]
    same, day = sp500()
    if same:
        spx, src['sp500'] = same, day
    elif len(spx) < 480:
        spx = [r['t'] for r in uni.get('list', []) if r.get('sp500')]
    big, seen = [], []
    for r in sorted((r for r in rows if r['mcap'] and not r['etf']), key=lambda r: -r['mcap']):
        one = SAME.get(r['t'], r['t'])
        if one not in seen:
            if len(seen) == 50:
                break
            seen.append(one)
        big.append(r['t'])
    return dict(asof=max((v for v in src.values() if v), default=None), source=src, ndx100=sorted(ndx), sp500=sorted(spx), top50=big)
