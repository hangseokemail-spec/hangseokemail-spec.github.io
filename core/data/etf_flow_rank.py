#!/usr/bin/env python3
"""액티브 ETF 테마별 5일 순유입 순위 — 장기기억 고리 L-kr-4의 재료 (2026-12-25, 편지 20261225-1054-뇌틀-kr-etfflow).

- 원천: 공공데이터포털 증권상품시세(feed_krx_etf.py와 같은 자료, T+1). 하루 순유입 = (상장좌수 오늘 − 앞 거래일) × 오늘 NAV.
- 대상: 허브 액티브 ETF 판(core/etf/board.json)의 ETF. 이름으로 테마를 나눈다(THEMES, 위에서부터 먼저 걸리는 것).
- 순위: 테마마다 최근 5거래일 순유입 합(억원)이 큰 차례. 순유입이 0 이하인 테마는 '유입 상위'가 아니므로 맨 뒤(테마 수)로 적는다.
- 고리에 쓰는 값은 AI·반도체 묶음 하나(etfflow:rank_ai_semi). "아무 테마나 3위 안"은 늘 참이라 판정이 되지 않기 때문이다.
- 지난 1년: 좌수·NAV만 추린 표를 서버 data/krx_etf_units/units.json에 쌓고, 빈 거래일을 회차마다 시간 안에서 거꾸로 채운다.

    python3 core/data/etf_flow_rank.py backfill [--sec 1200]   # 지난날 채우기(DATA_GO_KR_KEY) → 순위 다시 계산
    python3 core/data/etf_flow_rank.py selftest
평소에는 feed_krx_etf.py daily 끝에서 불린다. 값은 서버 장부에만(공공누리 4유형), 허브에는 날짜와 개수만.
"""
import datetime as dt
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

THEMES = [   # (키, 이름, 이름에 이 말이 있으면) — 위에서부터
    ('power', '전력·에너지', r'전력|천연가스|원자력'),
    ('bio', '바이오·헬스케어', r'바이오|헬스케어|치매|시니어'),
    ('robot_space', '로봇·우주·방산·자율주행', r'로봇|우주|방산|자율주행|테슬라|피지컬'),
    ('ai_semi', 'AI·반도체', r'AI|인공지능|LLM|반도체|양자|엔비디아|브로드컴|팔란티어|테크TOP'),
    ('dividend_value', '배당·가치', r'배당|가치주'),
    ('consumer', '소비·콘텐츠·플랫폼', r'소비|컬처|저작권|영에이지|플랫폼|구글|마이크로소프트|핀테크|금융테크'),
    ('broad', '대표지수·성장', r'S&P|나스닥|NYSE|월드|성장|일등기업|대장장이'),
]
NAMES = {k: n for k, n, _ in THEMES}
KEEP_DAYS = 420      # 달력일 — 거래일 약 280개(순위 1년 + 5일)
WIN = 5


def theme_of(name):
    for k, _, pat in THEMES:
        if re.search(pat, name):
            return k
    return None


def num(v):
    try:
        return float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return None


def day_flow(a, b):
    """앞 거래일 [좌수, NAV] → 오늘 [좌수, NAV]의 순유입(억원). 병합·분할(좌수와 NAV가 반대로 같은 배수)은 흐름이 아니므로 0."""
    if not a or not b or not a[0] or not b[0] or not a[1] or not b[1]:
        return None
    u, p = b[0] / a[0], b[1] / a[1]
    if (u > 1.5 or u < 0.67) and abs(u * p - 1) < 0.15:
        return 0.0
    return (b[0] - a[0]) * b[1] / 1e8


def ranks(units, themes):
    """units {날짜: {코드: [좌수, NAV]}}, themes {코드: 테마} → [(날짜, {테마: (5일 합, 순위)})] — 5일이 다 있는 날만."""
    days = sorted(units)
    flows = []
    for d0, d1 in zip(days, days[1:]):
        t = {}
        for c, th in themes.items():
            f = day_flow(units[d0].get(c), units[d1].get(c))
            if f is not None:
                t[th] = t.get(th, 0.0) + f
        flows.append((d1, t))
    out = []
    for i in range(WIN - 1, len(flows)):
        w = flows[i - WIN + 1:i + 1]
        if (dt.date.fromisoformat(w[-1][0]) - dt.date.fromisoformat(w[0][0])).days > 14:
            continue   # 사이에 못 받은 날이 많으면 5일 합이 아님(긴 연휴는 14일 안)
        ths = [th for th in NAMES if all(th in t for _, t in w)]
        if len(ths) < 4:
            continue
        s = {th: sum(t[th] for _, t in w) for th in ths}
        order = sorted(ths, key=lambda th: -s[th])
        out.append((flows[i][0], {th: (round(s[th], 1), order.index(th) + 1 if s[th] > 0 else len(ths)) for th in ths}))
    return out


def units_path():
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    return os.path.join(os.environ.get('KRX_ETF_UNITS_DIR') or os.path.join(root, 'data', 'krx_etf_units'), 'units.json')


def load_units():
    try:
        return json.load(open(units_path(), encoding='utf-8'))
    except FileNotFoundError:
        return {'days': {}, 'closed': []}


def save_units(u):
    p = units_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(u, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def pick(rows):
    """원천 줄(dict) → {코드: [좌수, NAV]} — 이름에 '액티브'가 든 ETF만(판에 나중에 드는 ETF도 지난날이 있게)."""
    out = {}
    for r in rows:
        if '액티브' in str(r.get('itmsNm') or ''):
            u, v = num(r.get('stLstgCnt')), num(r.get('nav'))
            if u and v:
                out[str(r.get('srtnCd') or '').lstrip('A')] = [u, v]
    return out


def fill(units, fetch, today, sec):
    """빈 평일을 가까운 날부터 채운다. fetch(date) → 줄 목록, 빈 목록(휴장), None(실패). 돌려주는 값: 받은 날 수."""
    t0, got, bad = time.time(), 0, 0
    closed = set(units.setdefault('closed', []))
    d, floor = today - dt.timedelta(days=1), today - dt.timedelta(days=KEEP_DAYS)
    while d >= floor and time.time() - t0 < sec and bad < 3:
        k = d.isoformat()
        if d.weekday() < 5 and k not in units['days'] and k not in closed:
            rows = fetch(d)
            if rows is None:
                bad += 1
            elif rows:
                bad = 0
                units['days'][k] = pick(rows)
                got += 1
            elif (today - d).days > 5:   # 최근 며칠은 아직 안 올라온 것일 수 있어 휴장으로 굳히지 않음
                closed.add(k)
        d -= dt.timedelta(days=1)
    units['closed'] = sorted(c for c in closed if c >= floor.isoformat())
    units['days'] = {k: v for k, v in units['days'].items() if k >= floor.isoformat()}
    return got


def weekday_gap(units, d0, d1):
    """두 거래일 사이에 못 받은 평일(휴장으로 확인되지 않은)이 있나."""
    closed = set(units.get('closed') or [])
    d, end = dt.date.fromisoformat(d0) + dt.timedelta(days=1), dt.date.fromisoformat(d1)
    while d < end:
        if d.weekday() < 5 and d.isoformat() not in closed:
            return True
        d += dt.timedelta(days=1)
    return False


def update(day_rows, fetch=None, today=None, sec=120):
    """day_rows {날짜: 줄 목록}을 더하고 빈 날을 채운 뒤 순위를 장부에 쓴다 → 상태(값 없음)."""
    import feed
    import ledger
    today = today or feed.now().date()
    u = load_units()
    for k, rows in day_rows.items():
        got = pick(rows)
        if got:
            u['days'][k] = got
    n = fill(u, fetch, today, sec) if fetch else 0
    save_units(u)
    board = json.load(open(os.path.join(HUB, 'core', 'etf', 'board.json'), encoding='utf-8'))
    themes = {e['code']: theme_of(e['name']) for e in board.get('etfs', [])}
    unknown = sorted(c for c, t in themes.items() if not t)
    # 가장 최근의 끊기지 않은 구간만 쓴다 — 빈 날을 건너뛴 차이는 하루 흐름이 아니다
    days = sorted(u['days'])
    start = 0
    for i in range(1, len(days)):
        if weekday_gap(u, days[i - 1], days[i]) and (today - dt.date.fromisoformat(days[i])).days > 7:
            start = i
    res = ranks({k: u['days'][k] for k in days[start:]}, {c: t for c, t in themes.items() if t})
    added = 0
    for th in NAMES:
        rk = [{'date': d, 'value': t[th][1]} for d, t in res if th in t]
        fl = [{'date': d, 'value': t[th][0]} for d, t in res if th in t]
        added += ledger.put_series(f'etfflow:rank_{th}', rk) + ledger.put_series(f'etfflow:f5_{th}', fl)
    return {'days': len(days), 'from': days[0] if days else None, 'filled': n, 'rank_days': len(res),
            'rank_from': res[0][0] if res else None, 'rank_to': res[-1][0] if res else None, 'rows_added': added, 'no_theme': unknown}


def api_fetch():
    """공공데이터 하루치 받기 → fill용 함수(하루 2쪽 안팎)."""
    import feed_krx_etf as fk
    api = fk.Api(fk.ETF_OPS)

    def fetch(d):
        r = api.call(basDt=d.strftime('%Y%m%d'), numOfRows=1000, pageNo=1)
        if r is None:
            return None
        if r['total'] == 0:
            return []
        rows = fk.fetch_day(api, d, r)
        time.sleep(0.2)
        return rows if rows and len(rows) >= r['total'] else None   # 쪽이 빠진 날은 실패로 — 반쪽 자료를 쌓지 않음
    return fetch


def selftest():
    import tempfile
    board = json.load(open(os.path.join(HUB, 'core', 'etf', 'board.json'), encoding='utf-8'))
    miss = [e['name'] for e in board['etfs'] if not theme_of(e['name'])]
    assert not miss, miss
    assert theme_of('TIGER 글로벌AI전력인프라액티브') == 'power' and theme_of('KoAct 글로벌AI메모리반도체액티브') == 'ai_semi'
    assert theme_of('KODEX 미국S&P500액티브') == 'broad' and theme_of('KoAct 미국로봇피지컬AI액티브') == 'robot_space'
    assert day_flow([100, 1e8], [110, 1e8]) == 10.0 and day_flow([100, 1e8], [200, 5e7]) == 0.0   # 2대 1 분할은 흐름이 아님
    assert day_flow([100, 1e8], [200, 1e8]) == 100.0 and day_flow(None, [1, 1]) is None
    th = {'a': 'ai_semi', 'b': 'bio', 'c': 'broad', 'd': 'power'}
    days = ['2026-12-0%d' % i for i in (1, 2, 3, 4, 7, 8)]
    un = {k: {'a': [100 + i, 1e8], 'b': [100 + 3 * i, 1e8], 'c': [100 - i, 1e8], 'd': [100, 1e8]} for i, k in enumerate(days)}
    r = ranks(un, th)
    assert len(r) == 1 and r[0][0] == '2026-12-08' and r[0][1]['bio'] == (15.0, 1) and r[0][1]['ai_semi'] == (5.0, 2)
    assert r[0][1]['broad'][1] == 4 and r[0][1]['power'][1] == 4   # 순유입이 아니면 맨 뒤
    # 채우기: 휴장·실패·빈 날
    u = {'days': {}, 'closed': []}
    today = dt.date(2026, 12, 9)

    def fetch(d):
        return [] if d.isoformat() == '2026-11-30' else [{'itmsNm': 'X액티브', 'srtnCd': 'Aa', 'stLstgCnt': '10', 'nav': '5'}, {'itmsNm': 'Y', 'srtnCd': 'b', 'stLstgCnt': '1', 'nav': '1'}]
    n = fill(u, fetch, today, 60)
    assert n > 280 and u['closed'] == ['2026-11-30'] and u['days']['2026-12-08'] == {'a': [10.0, 5.0]}
    assert fill(u, fetch, today, 60) == 0
    assert fill({'days': {}}, lambda d: None, today, 60) == 0   # 내리 실패면 바로 멈춤
    assert weekday_gap(u, '2026-11-27', '2026-12-01') is False and weekday_gap({}, '2026-12-01', '2026-12-03') is True
    tmp = tempfile.mkdtemp()
    os.environ['KRX_ETF_UNITS_DIR'], os.environ['SEOKS_DATA_DIR'] = tmp, tmp
    codes = [e['code'] for e in board['etfs']]
    k = [0]

    def fetch2(d):
        k[0] += 1
        return [{'itmsNm': 'Z액티브', 'srtnCd': c, 'stLstgCnt': 1000 - k[0] + (i % 5), 'nav': 10000} for i, c in enumerate(codes)]
    st = update({}, fetch2, today, 60)
    import ledger
    rows = ledger.get_series(['etfflow:rank_ai_semi'])['etfflow:rank_ai_semi']
    assert st['no_theme'] == [] and len(rows) == st['rank_days'] > 250 and rows[-1]['date'] == '2026-12-08', st
    print('etf_flow_rank selftest 통과')
    return 0


def main():
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        return selftest()
    if a[:1] == ['backfill']:
        import feed_krx_etf as fk
        if not fk.key_forms():
            print('DATA_GO_KR_KEY 없음')
            return 1
        st = update({}, api_fetch(), sec=int(a[a.index('--sec') + 1]) if '--sec' in a else 1200)
        st['calls'] = fk.CALLS['n']
        import feed
        feed.report('etf-flow-rank', st['rank_days'] > 0, **st)
        print(json.dumps(st, ensure_ascii=False))
        return 0 if st['rank_days'] else 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
