#!/usr/bin/env python3
"""미국 핵심 매크로 보조판(O-hq-핵심매크로-즉시, 2026-12-03) — 키 없는 무료 원천, 표준 라이브러리만.

선생님 12/3 05:26~05:27 "핵심 정보면 바로바로 넣자 … 넣고 검증하자 … 대신 시뮬레이션은 해보자".
화면·해석에는 바로 쓰고, 풍향계 점수에는 시뮬레이션을 통과한 것만(core/factors/macro_trial_2026-12-03.md — 12/3 시험은 통과 0개, 모두 점수 밖).

  python3 core/data/macro_us.py series --hub .   # 시계열 6묶음 + 보조판 → core/series/us_*.json, us_macro_board.json
  python3 core/data/macro_us.py odds --hub .     # 사건 확률판 → core/data/odds.json (읽기만 — 거래·지갑·계정 없음)
  python3 core/data/macro_us.py all --hub .

원천(모두 키 없음): FRED fredgraph CSV · 야후 v8(^MOVE, VIX 기간구조 — 풀 bars가 최신이면 풀) · CFTC TFF 공개 API ·
뉴욕 연준 Markets API(상설레포 SRF·역레포) · 재무부 FiscalData(Debt to the Penny) · TreasuryDirect(입찰 결과) ·
Kalshi trade-api/v2 · Polymarket gamma-api.
실패해도 다른 작업에 영향 없게 — 묶음마다 따로 잡고 status에 적고 끝 상태 0. 남의 파일은 읽기만(event_odds.json·us_cmdty.json).
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger  # noqa: E402
import once  # noqa: E402
KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0'
CALLS = {}
WIN = 756          # 3년(영업일)
WIN_W = 156        # 3년(주)
FLOOR_24H = 20000  # 사건 확률판: 24시간 거래대금 하한(달러) — 주문 예시는 5만, 12/3 첫 회차에 5만이면 6개만 남아(지표 발표 전 Kalshi 시장이 얇음) 2만으로


def now_kst():
    return dt.datetime.now(KST)


def jload(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    os.replace(tmp, p)


def get(url, src, timeout=40, tries=3, ua=UA):
    err = None
    for i in range(tries):
        try:
            CALLS[src] = CALLS.get(src, 0) + 1
            req = urllib.request.Request(url, headers={'User-Agent': ua})  # FRED는 Accept 머리말이 있으면 끊음(12/3 확인)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 + 4 * i)
    raise RuntimeError(f'{src}: {err}')


def gj(url, src, **kw):
    if src in ('kalshi', 'polymarket'):   # 몇 분 뒤에 도는 macro-event-odds와 같은 원문을 함께 쓴다
        return json.loads(once.fetch(url, lambda: get(url, src, **kw), 1200))
    return json.loads(get(url, src, **kw))


def fnum(x):
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ 시계열 도구
def fred(sid, since):
    t = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}', 'fred', ua='seoks-macro/1.0').decode()  # FRED는 'Mozilla/5.0' UA를 막음(12/3 확인)
    out = []
    for row in list(csv.reader(io.StringIO(t)))[1:]:
        v = fnum(row[1]) if len(row) > 1 else None
        if v is not None:
            out.append((row[0], v))
    return out


def fred_pool(sid, since):
    """feed-macro가 장부에 넣은 FRED 값을 먼저 쓰고, 장부가 짧거나 닷새 넘게 묵었으면 직접 받는다."""
    rows = [(r['date'], r['value']) for r in ledger.get_series([f'fred:{sid}'], since=since)[f'fred:{sid}'] if fnum(r['value']) is not None]
    near = (dt.date.fromisoformat(since) + dt.timedelta(days=10)).isoformat()
    fresh = (now_kst().date() - dt.timedelta(days=5)).isoformat()
    return rows if rows and rows[0][0] <= near and rows[-1][0] >= fresh else fred(sid, since)


def yahoo(sym, rng='5y'):
    j = gj(f'https://query2.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range={rng}&interval=1d', 'yahoo')
    r = j['chart']['result'][0]
    ts, cl = r.get('timestamp') or [], r['indicators']['quote'][0].get('close') or []
    d = {}
    for t, c in zip(ts, cl):
        if c is not None:
            d[dt.datetime.fromtimestamp(t, dt.timezone(dt.timedelta(hours=-5))).date().isoformat()] = round(c, 4)
    # 12/12 VIX 한 원천(core/data/VIX.md): 끝나지 않은 그날 봉은 버린다. 야후는 VIX를 03:00 ET부터 그날 봉으로 내놓아
    # 한국 19:21(미국 05:21 ET)에 받은 진행 중 값 26.95가 12/11 종가로 적혔다(정산값 23.25). VIX 계열은 16:15 ET 정산 + 5분 뒤에만.
    try:
        sys.path.insert(0, HERE)
        import prices as P  # noqa: E402
        import settle as S  # noqa: E402  굳는 시각표(core/data/SETTLE.md)
        cut = P.last_us_session(grace_min=P.settle_grace(sym)).isoformat()
        return [(k, v) for k, v in sorted(d.items()) if k <= cut and S.is_final(sym, k)]
    except Exception:  # noqa: BLE001
        cut = (dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date() - dt.timedelta(days=1)).isoformat()
    return sorted((k, v) for k, v in d.items() if k <= cut)


def pool_or_yahoo(sym):
    """공동 시세 풀 bars가 어제(KST)까지 있으면 풀, 아니면 야후(풀은 06:12에 채워져 06:05 회차는 보통 야후)."""
    try:
        sys.path.insert(0, HERE)
        import pool  # noqa: E402
        p = os.path.join(pool.pool_root(create=False), 'bars', f'{sym}.csv')
        rows = []
        with open(p, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                v = fnum(r.get('close'))
                if v is not None:
                    rows.append((r['date'], v))
        import prices as P  # noqa: E402
        want = P.expected_date(sym).isoformat() if sym in P.VIX_FAMILY else (now_kst().date() - dt.timedelta(days=1)).isoformat()
        if rows and rows[-1][0] >= want:   # 12/12: VIX 계열은 풀과 같은 기준(정산 뒤), 나머지는 예전대로 '어제(KST)'
            return rows[-WIN - 80:], 'pool'
    except Exception:  # noqa: BLE001
        pass
    return yahoo(sym), 'yahoo'


def pct_rank(vals, x):
    v = [a for a in vals if a is not None]
    if len(v) < 30 or x is None:
        return None
    return round(100 * sum(1 for a in v if a <= x) / len(v), 1)


def card(rows, win=WIN, back=5, lvl_digits=2, chg='abs'):
    """rows [(날짜, 값)] → 값·날짜·1주 변화·3년 위치(수준 백분위)."""
    if not rows:
        return None
    d, v = rows[-1]
    prev = rows[-1 - back][1] if len(rows) > back else None
    c = None
    if prev is not None:
        c = round(v - prev, lvl_digits) if chg == 'abs' else (round((v / prev - 1) * 100, 2) if prev else None)
    return {'date': d, 'value': round(v, lvl_digits), 'chg_1w': c, 'chg_1w_kind': '%' if chg == 'pct' else '차', 'pos_3y': pct_rank([x for _, x in rows[-win:]], v)}


def week_prev(rows, lo=6, hi=8):
    """마지막 줄에서 lo~hi일 앞선 줄 가운데 7일에 가장 가까운 줄(같으면 더 앞선 줄). 없으면 None — 빠진 주를 1주 변화로 속이지 않게."""
    d1 = dt.date.fromisoformat(rows[-1][0])
    c = [(abs((d1 - dt.date.fromisoformat(d)).days - 7), d, v) for d, v in rows[:-1] if lo <= (d1 - dt.date.fromisoformat(d)).days <= hi]
    return min(c)[1:] if c else None


def cot_weeks(rows, years=3):
    """3년 위치 표본 — 달력 3년(2월 29일의 대응일은 2월 28일) 하한을 넘는 날부터 끝 줄까지, ISO 주마다 마지막 보고 하나.
    주 2회 공개(2026-12~) 구간이 주 1회 구간보다 두 배로 세어지지 않게(12/22 다8 두 번째). 끝 줄은 그 주의 마지막 보고라 늘 들어간다."""
    d1 = dt.date.fromisoformat(rows[-1][0])
    try:
        lo = d1.replace(year=d1.year - years).isoformat()
    except ValueError:
        lo = d1.replace(year=d1.year - years, day=28).isoformat()
    wk = {}
    for d, v in rows:
        if lo < d <= rows[-1][0]:
            wk[dt.date.fromisoformat(d).isocalendar()[:2]] = v
    return list(wk.values())


COT_3Y = 'v1'   # 3년 위치: v1 = 보고 건마다(1096일), v2 = 주마다 한 표본(cot_weeks). 아침 묶음 글에 들어가는 값이라 한 달 평가(12/22~1/21) 동안 v1, 1/22에 'v2'로. 둘 다 core/series로 언제든 다시 계산된다(12/22 다8)
COT_MIN_WEEKS = 52   # 이보다 짧으면 '3년 중 위치'를 비움


def cot_card(rows, years=3):
    """COT 카드 — 날짜로 센다. CFTC가 2026년 12월부터 주 2회(월요일 기준 수요일·수요일 기준 금요일 공개)로 바꿔 '바로 앞 줄'은 이틀·닷새 전이다(12/22 다8)."""
    if not rows:
        return None
    if COT_3Y == 'v1':
        cut = (dt.date.fromisoformat(rows[-1][0]) - dt.timedelta(days=365 * years + 1)).isoformat()
        c = card([r for r in rows if r[0] > cut], win=len(rows), back=len(rows))
    else:
        w = cot_weeks(rows, years)
        c = card(rows, back=len(rows))
        c['pos_3y'] = pct_rank(w, rows[-1][1]) if len(w) >= COT_MIN_WEEKS else None
    p = week_prev(rows)
    c.update(chg_1w=round(rows[-1][1] - p[1], 2) if p else None, chg_from=p[0] if p else None)
    return c


def ffill_join(a, b, fn):
    """두 시계열을 a 날짜에 맞춰(b는 직전 값) fn(a, b)."""
    out, j, last = [], 0, None
    for d, x in a:
        while j < len(b) and b[j][0] <= d:
            last = b[j][1]
            j += 1
        if last is not None:
            y = fn(x, last)
            if y is not None:
                out.append((d, y))
    return out


def change(rows, n, pct=False):
    out = []
    for i in range(n, len(rows)):
        a, b = rows[i - n][1], rows[i][1]
        out.append((rows[i][0], (b / a - 1) * 100 if pct and a else (b - a)))
    return out


def tail(rows, n=WIN + 10):
    return [[d, round(v, 4)] for d, v in rows[-n:]]


# ------------------------------------------------------------------ 묶음
def b_vol(since):
    syms = {'move': '^MOVE', 'vix9d': '^VIX9D', 'vix': '^VIX', 'vix3m': '^VIX3M', 'vix6m': '^VIX6M'}
    S, src = {}, {}
    for k, s in syms.items():
        S[k], src[k] = pool_or_yahoo(s)
        time.sleep(0.6)
    r93 = ffill_join(S['vix9d'], S['vix3m'], lambda a, b: a / b if b else None)
    r3 = ffill_join(S['vix'], S['vix3m'], lambda a, b: a / b if b else None)
    board = {
        'move': dict(card(S['move']), name='채권 변동성 MOVE', unit='지수', src=src['move'],
                     read='국채 금리가 얼마나 출렁일지 시장이 매기는 값. 오르면 채권발 불안 — 100 넘으면 높은 편, 60일 변화가 크게 오르면 조심'),
        'vix_term': dict(card(r93, lvl_digits=3), name='VIX 기간구조(9일÷3개월)', unit='배', src=src['vix9d'],
                         read='1보다 크면 당장의 공포가 석 달 뒤보다 큼(역전 = 단기 공황). 보통 0.85~0.95',
                         extra={'vix_vix3m': card(r3, lvl_digits=3), 'vix': card(S['vix']), 'vix9d': card(S['vix9d']), 'vix3m': card(S['vix3m']), 'vix6m': card(S['vix6m'])}),
    }
    hist = {k: tail(v) for k, v in S.items()}
    hist['vix9d_vix3m'] = tail(r93)
    return {'about': '채권 변동성 MOVE·VIX 기간구조 (O-hq-핵심매크로-즉시) — 점수 밖', 'board': board, 'hist': hist}


def b_infl(since):
    S = {k: fred(k, since) for k in ('T5YIE', 'T5YIFR', 'DFII10')}
    board = {
        't5yie': dict(card(S['T5YIE']), name='5년 기대인플레(BEI)', unit='%', read='국채와 물가연동채 금리 차 — 시장이 보는 앞으로 5년 평균 물가. 오르면 금리 인하 여지가 줄어듦'),
        't5yifr': dict(card(S['T5YIFR']), name='5년 뒤 5년 기대인플레', unit='%', read='연준이 가장 챙기는 장기 기대인플레. 2.0~2.5%면 안정, 크게 벗어나면 연준 신뢰 문제'),
        'dfii10': dict(card(S['DFII10']), name='10년 실질금리(TIPS)', unit='%', read='물가를 뺀 진짜 금리. 오르면 성장주·금에 부담, 2% 넘으면 높은 편'),
    }
    return {'about': '기대인플레·실질금리(FRED) — 점수 밖', 'board': board, 'hist': {k.lower(): tail(v) for k, v in S.items()}}


def b_nowcast(since, old):
    rows = fred('GDPNOW', since)
    q, v = rows[-1] if rows else (None, None)
    snap = (old or {}).get('snap', [])
    today = now_kst().date().isoformat()
    if v is not None and (not snap or snap[-1][1] != q or snap[-1][2] != v):
        snap.append([today, q, round(v, 3)])
    snap = snap[-400:]
    same_q = [s for s in snap if s[1] == q]
    c4 = None
    wk4 = (now_kst().date() - dt.timedelta(days=28)).isoformat()
    base = [s for s in same_q if s[0] <= wk4]
    if base and v is not None:
        c4 = round(v - base[-1][2], 2)
    board = {'gdpnow': {'name': '애틀랜타 연준 GDPNow', 'unit': '% (연율)', 'date': today, 'quarter': q, 'value': None if v is None else round(v, 2),
                        'chg_4w': c4, 'pos_3y': pct_rank([x for _, x in rows[-12:]], v),
                        'read': '이번 분기 미국 성장률을 지금까지 나온 지표로 실시간 추정. 4주 새 오르면 경기 쪽 바람이 좋아지는 중(분기가 바뀌면 처음부터)',
                        'note': '뉴욕 연준 Staff Nowcast는 공개 API·내려받기 파일이 없어(12/3 확인, 화면만) 받지 않음'}}
    return {'about': 'GDPNow(FRED GDPNOW 분기별 최신값 + 날마다 찍어 둔 판, 2016~ 매주 판별은 core/factors 시험에만)', 'board': board,
            'hist': {'gdpnow_q': tail(rows, 40)}, 'snap': snap}


COT = {'es': ('13874A', 'S&P500 E-mini'), 'nq': ('209742', '나스닥100 E-mini'), 'ty': ('043602', '미 10년 국채선물'), 'dx': ('098662', '달러지수(ICE)')}


def b_cot(since):
    board, hist = {}, {}
    for k, (code, nm) in COT.items():
        u = ('https://publicreporting.cftc.gov/resource/gpe5-46if.json?' + urllib.parse.urlencode({
            '$where': f"cftc_contract_market_code='{code}' AND report_date_as_yyyy_mm_dd >= '{since}'",
            '$order': 'report_date_as_yyyy_mm_dd', '$limit': 2000,
            '$select': 'report_date_as_yyyy_mm_dd,open_interest_all,lev_money_positions_long,lev_money_positions_short,asset_mgr_positions_long,asset_mgr_positions_short'}))
        rows = gj(u, 'cftc')
        lev, am = [], []
        for r in rows:
            oi = fnum(r.get('open_interest_all'))
            if not oi:
                continue
            d = r['report_date_as_yyyy_mm_dd'][:10]
            lev.append((d, (fnum(r['lev_money_positions_long']) - fnum(r['lev_money_positions_short'])) / oi * 100))
            am.append((d, (fnum(r['asset_mgr_positions_long']) - fnum(r['asset_mgr_positions_short'])) / oi * 100))
        cl, ca = cot_card(lev), cot_card(am)
        board[k] = {'name': f'COT {nm}', 'unit': '미결제약정 대비 %', 'report_date': cl and cl['date'],
                    'lev_net_pct': cl, 'am_net_pct': ca,
                    'read': '레버리지 펀드(헤지펀드)·자산운용사 순포지션. 3년 중 위치가 90 넘거나 10 밑이면 한쪽 쏠림 — 쏠림이 클수록 되돌림 위험(12/3 시험에서 S&P500 역발상 점수는 앞날 관계 약함)',
                    'note': '주 2회 공개(미 동부 15:30) — 수요일에 월요일 기준, 금요일에 수요일 기준(2026-12부터, 전에는 화요일 기준 금요일). 1주 변화는 6~8일 앞 보고와 견줌'}
        hist[k] = {'lev': tail(lev, 2 * WIN_W + 20), 'am': tail(am, 2 * WIN_W + 20)}
        time.sleep(0.5)
    return {'about': 'CFTC 금융선물 포지션(TFF, 수·금 공개) — 점수 밖', 'board': board, 'hist': hist}


def b_liq(since):
    res = fred('WRESBAL', since)              # 백만 달러, 수요일
    rrp = fred_pool('RRPONTSYD', since)       # 10억 달러, 일별(feed-macro가 받은 것)
    ecb = fred('ECBASSETSW', since)           # 백만 유로, 주간
    eur = fred('DEXUSEU', since)
    boj = fred('JPNASSETS', since)            # 억 엔, 월간
    jpy = fred('DEXJPUS', since)
    resb = [(d, v / 1000) for d, v in res]   # → 10억 달러
    ecb_usd = ffill_join(ecb, eur, lambda a, b: a * b / 1000)          # 10억 달러
    boj_usd = ffill_join(boj, jpy, lambda a, b: a * 100 / b / 1000)    # 억 엔 → 백만 엔(×100)/엔·달러 → 백만 달러 → 10억 달러
    cb = ffill_join(ecb_usd, boj_usd, lambda a, b: a + b)
    # 상설레포(SRF) 사용액 — 뉴욕 연준 Markets API, 날마다 합(10억 달러)
    srf = {}
    try:
        st = (now_kst().date() - dt.timedelta(days=120)).isoformat()
        ops = gj(f'https://markets.newyorkfed.org/api/rp/repo/all/results/search.json?startDate={st}', 'nyfed')['repo']['operations']
    except Exception:  # noqa: BLE001
        ops = gj('https://markets.newyorkfed.org/api/rp/repo/all/results/lastTwoWeeks.json', 'nyfed')['repo']['operations']
    for o in ops:
        if o.get('operationType') == 'Repo':
            srf[o['operationDate']] = srf.get(o['operationDate'], 0) + (o.get('totalAmtAccepted') or 0) / 1e9
    srf_rows = sorted(srf.items())
    c_res = card(resb, win=WIN_W, back=1, chg='abs')
    c13 = change(resb, 13, pct=True)
    board = {
        'reserves': dict(c_res, name='은행 지준(WRESBAL)', unit='10억 달러', chg_13w_pct=None if not c13 else round(c13[-1][1], 2),
                         read='은행이 연준에 맡긴 돈 — 시스템 유동성의 바닥. 13주 새 늘면 돈이 풀리는 쪽(12/3 시험: 앞날 방향은 맞으나 풍향계에 더해도 현행 개선 없음)'),
        'rrp': dict(card(rrp, back=5), name='역레포 잔액', unit='10억 달러', read='MMF가 연준에 맡기는 남는 돈. 0 근처면 완충이 바닥 — 그 뒤 유동성 흡수는 지준에서 빠짐'),
        'srf': {'name': '상설레포(SRF) 사용액', 'unit': '10억 달러', 'date': srf_rows[-1][0] if srf_rows else None,
                'value': round(srf_rows[-1][1], 2) if srf_rows else None, 'max_60d': round(max([v for _, v in srf_rows[-60:]] or [0]), 2),
                'days_used_20d': sum(1 for _, v in srf_rows[-20:] if v > 0.5),
                'read': '은행이 연준에서 하루짜리 돈을 빌린 액수. 평소 0 근처 — 월말·분기말 말고도 며칠씩 수십억 달러면 자금시장이 빠듯하다는 신호'},
        'global_cb': dict(card(cb, win=WIN_W, back=1, chg='pct'), name='세계 유동성(ECB+BOJ 자산, 달러)', unit='10억 달러',
                          chg_13w_pct=(lambda c: None if not c else round(c[-1][1], 2))(change(cb, 13, pct=True)),
                          read='유럽·일본 중앙은행 자산을 달러로 더한 값. 13주 새 늘면 세계 돈이 풀리는 쪽(환율 효과 포함, BOJ는 월값)'),
    }
    return {'about': '지준·역레포·상설레포·세계 중앙은행 자산 — 점수 밖', 'board': board,
            'hist': {'reserves': tail(resb, 200), 'rrp': tail(rrp), 'srf': [[d, round(v, 3)] for d, v in srf_rows], 'global_cb': tail(cb, 200)}}


def b_treasury(since):
    u = ('https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?'
         f'fields=record_date,debt_held_public_amt&filter=record_date:gte:{since}&sort=record_date&page%5Bsize%5D=10000')
    dp = [(r['record_date'], fnum(r['debt_held_public_amt']) / 1e9) for r in gj(u, 'fiscal')['data'] if fnum(r.get('debt_held_public_amt'))]
    net4 = change(dp, 20)
    auc = []
    try:
        for a in gj('https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&days=21', 'treasurydirect'):
            auc.append({'date': (a.get('auctionDate') or a.get('competitiveAuctionCloseDate') or a.get('issueDate') or '')[:10], 'type': a.get('securityType'), 'term': a.get('securityTerm'),
                        'offering_bn': (lambda x: None if x is None else round(x / 1e9, 1))(fnum(a.get('offeringAmount'))),
                        'bid_to_cover': fnum(a.get('bidToCoverRatio')), 'high_yield': fnum(a.get('highYield')) or fnum(a.get('highDiscountRate'))})
        auc.sort(key=lambda x: x['date'], reverse=True)
    except Exception as e:  # noqa: BLE001
        auc = [{'error': str(e)[:160]}]
    coupons = [a for a in auc if a.get('type') in ('Note', 'Bond') and a.get('bid_to_cover')]
    board = {'net_issue_4w': dict(card(net4, back=5, lvl_digits=1), name='재무부 4주 순발행', unit='10억 달러',
                                  read='대중이 가진 국채가 4주 새 늘어난 양 — 크면 시장의 돈을 국채가 빨아들임(부채한도 시기엔 왜곡). 12/3 시험: 앞날 관계 약함, 표시 전용'),
             'auctions': {'name': '최근 국채 입찰(쿠폰채)', 'items': coupons[:6],
                          'read': '응찰률(bid-to-cover)이 평소(10년물 2.4~2.6배)보다 낮으면 수요가 약함. 테일(발행 직전 금리 대비)은 공개 원천이 없어 생략'}}
    return {'about': '재무부 순발행(Debt to the Penny)·입찰 결과(TreasuryDirect) — TGA 일별은 tga_daily.json', 'board': board,
            'hist': {'net_issue_4w': tail(net4, 300)}, 'auctions_all': auc[:30]}


BUNDLES = [('us_vol', b_vol), ('us_infl', b_infl), ('us_nowcast', b_nowcast), ('us_cot', b_cot), ('us_liq', b_liq), ('us_treasury', b_treasury)]
ORDER = [('us_vol', 'move'), ('us_vol', 'vix_term'), ('us_infl', 't5yie'), ('us_infl', 't5yifr'), ('us_infl', 'dfii10'), ('us_nowcast', 'gdpnow'),
         ('us_cot', 'es'), ('us_cot', 'nq'), ('us_cot', 'ty'), ('us_cot', 'dx'), ('us_liq', 'reserves'), ('us_liq', 'srf'), ('us_liq', 'rrp'),
         ('us_liq', 'global_cb'), ('us_treasury', 'net_issue_4w'), ('us_treasury', 'auctions')]


def series(hub):
    since = (now_kst().date() - dt.timedelta(days=int(365 * 3.4))).isoformat()
    st = {'ok': [], 'fail': {}}
    out = {}
    for name, fn in BUNDLES:
        p = os.path.join(hub, 'core', 'series', f'{name}.json')
        try:
            o = fn(since, jload(p)) if name == 'us_nowcast' else fn(since)
            o['updated'] = now_kst().strftime('%Y-%m-%d %H:%M KST')
            jsave(p, o)
            out[name] = o
            st['ok'].append(name)
        except Exception as e:  # noqa: BLE001
            st['fail'][name] = str(e)[:200]
            out[name] = jload(p) or {}
    # 보조판 한 장(화면·brief가 읽음)
    cards = []
    for b, k in ORDER:
        c = (out.get(b) or {}).get('board', {}).get(k)
        if c:
            cards.append(dict(c, id=f'{b}.{k}'))
    cm = jload(os.path.join(hub, 'core', 'series', 'us_cmdty.json')) or {}
    tga = jload(os.path.join(hub, 'core', 'series', 'tga_daily.json')) or {}
    t = now_kst().strftime('%Y-%m-%d %H:%M KST')
    board = {'about': '매크로 보조판 — Wind 유동성 탭·Bridge·brief.py가 읽음. 모두 풍향계 점수 밖(점수 반영은 시뮬레이션 통과분만, core/factors/macro_trial_2026-12-03.md)',
             # 12/25: 묶음이 하나도 안 되면 새 시각을 찍지 않는다(노선도·전파가 이 칸의 나이만 봄) — 해 본 시각은 tried
             'updated': t if st['ok'] else (jload(os.path.join(hub, 'core', 'series', 'us_macro_board.json')) or {}).get('updated'), 'tried': t, 'cards': cards,
             'more': {'원자재': 'core/series/us_cmdty.json board', 'TGA 일별': 'core/series/tga_daily.json', '사건 확률판': 'core/data/odds.json'},
             'cmdty_brief': {k: {kk: v.get(kk) for kk in ('name', 'value', 'unit', 'chg_1w_pct', 'pos_3y', 'date')} for k, v in (cm.get('board') or {}).items() if k in ('wti', 'brent', 'gold', 'copper', 'natgas')},
             'tga_last': (tga.get('rows') or tga.get('data') or [None])[-1] if isinstance(tga.get('rows') or tga.get('data'), list) else None,
             'trial': {'date': '2026-12-03', 'result': '9후보 중 잣대 1~4와 풍향계 개선을 모두 통과한 것 없음 — GDPNow·지준·세계 CB 자산은 방향 통과(1월 재시험)', 'doc': 'core/factors/macro_trial_2026-12-03.md'},
             'status': st}
    # EIA 원유 상업 재고(O-hq-EIA 12/3) — 원자재 줄에 '5년 같은 주 평균 대비 %·전주 대비 %' 한 칸(값이 없으면 안 넣음)
    try:
        ew = (((jload(os.path.join(hub, 'core', 'series', 'us_eia.json')) or {}).get('series') or {}).get('WCESTUS1') or {}).get('last') or {}
        if ew.get('vs5_pct') is not None:
            prev = (ew.get('value') or 0) - (ew.get('wow') or 0)
            board['cmdty_brief']['oil_stock'] = {
                'name': '원유 재고 5년 평균 대비(%)', 'value': ew['vs5_pct'], 'unit': '%',
                'chg_1w_pct': round(ew['wow'] / prev * 100, 2) if ew.get('wow') is not None and prev else None,
                'pos_3y': None, 'date': ew.get('week')}
            board['more']['EIA 석유 재고'] = 'core/series/us_eia.json'
    except Exception as e:  # noqa: BLE001
        st['fail']['eia_brief'] = str(e)[:120]
    try:
        board['more_brief'] = extra_brief(hub)
        board['more']['시장 폭·신용·옵션'] = 'core/series/us_breadth·us_ratios·us_cboe·us_margin.json (macro_more.py)'
    except Exception as e:  # noqa: BLE001
        st['fail']['more_brief'] = str(e)[:120]
    jsave(os.path.join(hub, 'core', 'series', 'us_macro_board.json'), board)
    return st



def extra_brief(hub):
    """시장 폭·신용·옵션 한 줄(O-hq-핵심매크로-보탬 남은 것 1, 12/4) — 모두 표시 전용(점수 밖, M10~M12 시험 탈락).
    core/data/macro_more.py가 쌓은 us_breadth·us_ratios·us_cboe·us_margin의 마지막 값만 옮긴다."""
    out = []

    def last(name):
        d = (jload(os.path.join(hub, 'core', 'series', name + '.json')) or {}).get('data') or {}
        ks = sorted(d)
        return (ks[-1], d[ks[-1]], ks[-2] if len(ks) > 1 else None, d[ks[-2]] if len(ks) > 1 else None) if ks else (None, {}, None, None)
    try:
        dt, r, _, _ = last('us_breadth')
        sp = (r or {}).get('spx') or {}
        if sp.get('a200') is not None:
            out.append({'name': 'S&P500 200일선 위', 'value': sp['a200'], 'unit': '%', 'chg': sp.get('m10'), 'chg_label': '60일', 'chg_unit': '%p', 'date': dt})
        if sp.get('nhnl') is not None:
            out.append({'name': 'S&P500 신고가−신저가', 'value': sp['nhnl'], 'unit': '개', 'note': f"신고가 {sp.get('nh')} · 신저가 {sp.get('nl')}", 'date': dt})
    except Exception:  # noqa: BLE001
        pass
    try:
        dt, r, _, _ = last('us_ratios')
        if (r or {}).get('m11') is not None:
            out.append({'name': 'HYG÷IEF 60일 변화', 'value': r['m11'], 'unit': '%', 'signed': True, 'date': dt})
        if (r or {}).get('m12') is not None:
            out.append({'name': '구리÷금 60일 변화', 'value': r['m12'], 'unit': '%', 'signed': True, 'date': dt})
    except Exception:  # noqa: BLE001
        pass
    try:
        d = (jload(os.path.join(hub, 'core', 'series', 'us_cboe.json')) or {}).get('data') or {}
        pcd = [k for k in sorted(d) if (d[k].get('pc') or {}).get('total') is not None]
        if pcd:
            pc = d[pcd[-1]]['pc']
            out.append({'name': '풋콜 전체', 'value': pc['total'], 'unit': '', 'note': f"주식 {pc.get('equity')}", 'date': pcd[-1]})
        skd = [k for k in sorted(d) if d[k].get('skew') is not None]
        if skd:
            out.append({'name': 'SKEW', 'value': d[skd[-1]]['skew'], 'unit': '', 'date': skd[-1]})
    except Exception:  # noqa: BLE001
        pass
    try:
        dt, r, _, pr = last('us_margin')
        if (r or {}).get('debit_mn'):
            chg = round((r['debit_mn'] / pr['debit_mn'] - 1) * 100, 2) if (pr or {}).get('debit_mn') else None
            out.append({'name': 'FINRA 신용잔고', 'value': round(r['debit_mn'] / 1e6, 3), 'unit': '조 달러', 'chg': chg, 'chg_label': '전월', 'chg_unit': '%', 'date': (dt or '')[:7]})
    except Exception:  # noqa: BLE001
        pass
    return out

# ------------------------------------------------------------------ 사건 확률판
KAL = 'https://api.elections.kalshi.com/trade-api/v2'
POLY = 'https://gamma-api.polymarket.com'


def k_markets(series_t):
    return gj(f'{KAL}/markets?' + urllib.parse.urlencode({'series_ticker': series_t, 'status': 'open', 'limit': 200}), 'kalshi').get('markets') or []


def k_prob(m, prev=False):
    if prev:
        return fnum(m.get('previous_price_dollars'))
    b, a, last = fnum(m.get('yes_bid_dollars')), fnum(m.get('yes_ask_dollars')), fnum(m.get('last_price_dollars'))
    if b is not None and a is not None and a > 0 and a - b <= 0.10:
        return (a + b) / 2
    return last


def k_vol24(ms):
    """Kalshi 24시간 거래(계약 수 × 체결가 ≈ 달러)."""
    return round(sum((fnum(m.get('volume_24h_fp')) or 0) * (k_prob(m) or 0) for m in ms))


def nearest_event(ms):
    ev = {}
    for m in ms:
        ev.setdefault(m['event_ticker'], []).append(m)
    if not ev:
        return None, []
    key = min(ev, key=lambda e: min(x.get('close_time') or '9' for x in ev[e]))
    return key, ev[key]


def implied_median(ms, prev=False):
    """'Above X' 문턱 시장들 → P(>X)가 50%를 지나는 X(선형 보간)."""
    pts = sorted(((fnum(m.get('floor_strike')), k_prob(m, prev)) for m in ms), key=lambda t: (t[0] is None, t[0]))
    pts = [(x, p) for x, p in pts if x is not None and p is not None]
    for (x1, p1), (x2, p2) in zip(pts, pts[1:]):
        if p1 >= 0.5 >= p2 and p1 != p2:
            return round(x1 + (p1 - 0.5) / (p1 - p2) * (x2 - x1), 3)
    return None


def p_event(slug):
    r = gj(f'{POLY}/events?slug={slug}', 'polymarket')
    return r[0] if r else None


def p_find(prefix, tag=None, active=True):
    q = {'active': 'true', 'closed': 'false', 'limit': 50, 'order': 'volume24hr', 'ascending': 'false'}
    if tag:
        q['tag_slug'] = tag
    for e in gj(f'{POLY}/events?' + urllib.parse.urlencode(q), 'polymarket'):
        if e.get('slug', '').startswith(prefix):
            once.put(f"{POLY}/events?slug={e['slug']}", json.dumps([e]).encode())
            return e
    return None


def p_yes(m, ago=None):
    try:
        p = float(json.loads(m.get('outcomePrices') or '[]')[0])
    except (ValueError, IndexError, TypeError):
        return None
    if ago == '1d':
        c = fnum(m.get('oneDayPriceChange'))
        return None if c is None else p - c
    if ago == '1w':
        c = fnum(m.get('oneWeekPriceChange'))
        return None if c is None else p - c
    return p


MON = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], 1)}


def ko_when(s):
    """'December 31' · 'December 3, 2026' → '12월 31일까지'(못 바꾸면 그대로)."""
    m = re.match(r'([A-Z][a-z]+) (\d{1,2})(?:, (\d{4}))?$', (s or '').strip())
    return f'{MON[m.group(1)]}월 {int(m.group(2))}일까지' if m and m.group(1) in MON else s


def ko_fed(s):
    s = (s or '').strip()
    m = re.match(r'(Hike|Cut) (\d+) ?bps', s, re.I)
    if m:
        return f"{int(m.group(2)) / 100:.2f}%p {'인상' if m.group(1).lower() == 'hike' else '인하'}"
    if re.search(r'hold|no change|maintain', s, re.I):
        return '동결'
    return s


def p_nearest_open(e):
    """'…by <날짜>?' 사건에서 아직 열린, 마감이 가장 가까운 시장 — 일주일 안에 끝나는 시장은 건너뜀(그날 끝나는 시장은 확률이 0·1로 쏠림)."""
    lim = (now_kst() + dt.timedelta(days=7)).strftime('%Y-%m-%d')
    ms = [m for m in e.get('markets', []) if m.get('active') and not m.get('closed') and (m.get('endDate') or '9') >= lim]
    ms.sort(key=lambda m: m.get('endDate') or '9')
    return ms[0] if ms else None


def q_poly_binary(qid, title, slug_or_prefix, tag=None, nearest=False, kind='지정학'):
    e = p_event(slug_or_prefix) if not nearest else p_find(slug_or_prefix, tag)
    if not e:
        return None
    m = p_nearest_open(e) if nearest else (e.get('markets') or [None])[0]
    if not m:
        return None
    v24 = fnum(m.get('volume24hr')) or 0
    return {'id': qid, 'q': title + (f" — {ko_when(m.get('groupItemTitle'))}" if nearest and m.get('groupItemTitle') else ''), 'kind': kind,
            'unit': '확률', 'poly': {'now': p_yes(m), '1d': p_yes(m, '1d'), '1w': p_yes(m, '1w'), 'vol24': round(v24), 'slug': e.get('slug')},
            'vol24': round(v24)}


def q_fomc(ev_odds):
    out = []
    for key, qid in (('fomc_next', 'fomc_next'),):
        e = (ev_odds.get('events') or {}).get(key) if isinstance(ev_odds.get('events'), dict) else None
        if e:
            out.append(('from_event_odds', qid, e))
    return out


def k_bucket_q(qid, title, series_t, kind, unit, transform=None):
    ms = k_markets(series_t)
    ek, em = nearest_event(ms)
    if not em:
        return None
    med, med1 = implied_median(em), implied_median(em, prev=True)
    if transform:
        med, med1 = transform(med), transform(med1)
    return {'id': qid, 'q': f'{title} ({ek})', 'kind': kind, 'unit': unit, 'kalshi': {'now': med, '1d': med1, '1w': None, 'vol24': k_vol24(em), 'event': ek},
            'vol24': k_vol24(em)}


def q_fed_decision_k(month_idx=0):
    ms = k_markets('KXFEDDECISION')
    ev = {}
    for m in ms:
        ev.setdefault(m['event_ticker'], []).append(m)
    keys = sorted(ev, key=lambda e: min(x.get('close_time') or '9' for x in ev[e]))
    if len(keys) <= month_idx:
        return None
    em = ev[keys[month_idx]]
    best = max(em, key=lambda m: k_prob(m) or 0)
    return keys[month_idx], best, em


def q_cuts(year):
    """연내 인하 횟수 기대 — Kalshi KXRATECUTCOUNT(정확히 N번)와 Polymarket 'How many Fed rate cuts in <해>?'."""
    o = {'id': f'cuts_{year}', 'q': f'{year}년 연준 금리 인하 횟수(기대값)', 'kind': '연준', 'unit': '번'}
    try:
        ms = [m for m in k_markets('KXRATECUTCOUNT') if f'-{str(year)[2:]}DEC' in m['event_ticker']]
        if ms:
            def ev_k(prev):
                w = [(int(re.sub(r'\D', '', m['ticker'].split('-')[-1]) or 0), k_prob(m, prev) or 0) for m in ms]
                s = sum(p for _, p in w)
                return round(sum(n * p for n, p in w) / s, 2) if s else None
            o['kalshi'] = {'now': ev_k(False), '1d': ev_k(True), '1w': None, 'vol24': k_vol24(ms), 'event': ms[0]['event_ticker']}
    except Exception:  # noqa: BLE001
        pass
    try:
        e = p_event(f'how-many-fed-rate-cuts-in-{year}')
        if e:
            def ev_p(ago):
                w = []
                for m in e['markets']:
                    n = re.match(r'\d+', m.get('groupItemTitle') or '')
                    p = p_yes(m, ago)
                    if n and p is not None:
                        w.append((int(n.group()), p))
                s = sum(p for _, p in w)
                return round(sum(n * p for n, p in w) / s, 2) if s else None
            o['poly'] = {'now': ev_p(None), '1d': ev_p('1d'), '1w': ev_p('1w'), 'vol24': round(sum(fnum(m.get('volume24hr')) or 0 for m in e['markets'])), 'slug': e['slug']}
    except Exception:  # noqa: BLE001
        pass
    if 'kalshi' not in o and 'poly' not in o:
        return None
    o['vol24'] = (o.get('kalshi') or {}).get('vol24', 0) + (o.get('poly') or {}).get('vol24', 0)
    return o


def odds(hub):
    t0 = now_kst()
    p = os.path.join(hub, 'core', 'data', 'odds.json')
    old = jload(p) or {}
    ev_odds = jload(os.path.join(hub, 'core', 'series', 'event_odds.json')) or {}
    Q, errs = [], {}

    def tryq(name, fn):
        try:
            r = fn()
            if r:
                Q.extend(r if isinstance(r, list) else [r])
        except Exception as e:  # noqa: BLE001
            errs[name] = str(e)[:160]

    def fomc(idx, qid, label):
        def f():
            r = q_fed_decision_k(idx)
            if not r:
                return None
            ek, best, em = r
            o = {'id': qid, 'q': f"{label} 연준 결정 — 가장 유력: {ko_fed(best.get('yes_sub_title') or best.get('subtitle'))} ({ek})", 'kind': '연준', 'unit': '확률',
                 'kalshi': {'now': k_prob(best), '1d': k_prob(best, True), '1w': None, 'vol24': k_vol24(em), 'event': ek}, 'vol24': k_vol24(em)}
            mon = {'JAN': 'january', 'FEB': 'february', 'MAR': 'march', 'APR': 'april', 'MAY': 'may', 'JUN': 'june', 'JUL': 'july',
                   'AUG': 'august', 'SEP': 'september', 'OCT': 'october', 'NOV': 'november', 'DEC': 'december'}.get(ek[-3:])
            if mon:
                e = p_find(f'fed-decision-in-{mon}', 'fed')
                if e:
                    sub = (best.get('yes_sub_title') or '').lower()
                    pick = None
                    for m in e['markets']:
                        g = (m.get('groupItemTitle') or '').lower()
                        if ('hike' in sub and 'increase' in g) or ('cut' in sub and 'decrease' in g) or (('hold' in sub or 'no change' in sub or 'maintain' in sub) and 'no change' in g):
                            if (('25' in sub) == ('25' in g)) or 'no change' in g:
                                pick = m
                                break
                    if pick:
                        o['poly'] = {'now': p_yes(pick), '1d': p_yes(pick, '1d'), '1w': p_yes(pick, '1w'), 'vol24': round(sum(fnum(m.get('volume24hr')) or 0 for m in e['markets'])), 'slug': e['slug'], 'outcome': pick.get('groupItemTitle')}
                        o['vol24'] += o['poly']['vol24']
            return o
        return f

    yr = t0.year if t0.month < 12 else t0.year + 1
    tryq('fomc_next', fomc(0, 'fomc_next', '다음 FOMC'))
    tryq('fomc_after', fomc(1, 'fomc_after', '그다음 FOMC'))
    tryq('cuts', lambda: q_cuts(yr) or q_cuts(t0.year))

    def recession():
        e = p_event(f'us-recession-by-end-of-{yr}') or p_event(f'us-recession-in-{yr}')
        o = {'id': f'recession_{yr}', 'q': f'미국 경기침체({yr}년)', 'kind': '경기', 'unit': '확률', 'vol24': 0}
        km = [m for m in k_markets('KXRECSSNBER') if m['event_ticker'].endswith(str(yr)[2:])]
        if km:
            o['kalshi'] = {'now': k_prob(km[0]), '1d': k_prob(km[0], True), '1w': None, 'vol24': k_vol24(km), 'event': km[0]['event_ticker']}
            o['vol24'] += o['kalshi']['vol24']
        if e:
            m = e['markets'][0]
            o['poly'] = {'now': p_yes(m), '1d': p_yes(m, '1d'), '1w': p_yes(m, '1w'), 'vol24': round(fnum(m.get('volume24hr')) or 0), 'slug': e['slug']}
            o['vol24'] += o['poly']['vol24']
        return o if ('kalshi' in o or 'poly' in o) else None
    tryq('recession', recession)
    tryq('cpi_yoy', lambda: k_bucket_q('cpi_yoy', 'CPI 전년비 — 시장 중앙 예상', 'KXCPIYOY', '물가', '%'))
    tryq('cpi_mom', lambda: k_bucket_q('cpi_mom', 'CPI 전월비 — 시장 중앙 예상', 'KXCPI', '물가', '%'))
    tryq('unrate', lambda: k_bucket_q('unrate', '실업률 — 시장 중앙 예상', 'KXU3', '고용', '%'))
    tryq('payrolls', lambda: k_bucket_q('payrolls', '비농업 고용 — 시장 중앙 예상', 'KXPAYROLLS', '고용', '천 명', lambda x: None if x is None else round(x / 1000)))
    tryq('gdp', lambda: k_bucket_q('gdp', 'GDP 성장률(다음 발표) — 시장 중앙 예상', 'KXGDP', '경기', '%'))
    tryq('oil_ath', lambda: q_poly_binary('oil_ath', '유가 사상 최고 경신', 'crude-oil-all-time-high-by', 'oil', nearest=True, kind='유가'))
    tryq('hormuz', lambda: q_poly_binary('hormuz', '호르무즈 해협 통행 정상화', 'strait-of-hormuz-traffic-returns-to-normal', 'oil', nearest=True))
    tryq('us_iran', lambda: q_poly_binary('us_iran', '미국·이란 휴전 유지', 'us-iran-effective-ceasefire-continues', 'geopolitics', nearest=True))
    tryq('ru_ua', lambda: q_poly_binary('ru_ua', '러시아·우크라이나 휴전 합의', 'russia-x-ukraine-ceasefire-agreement-by', 'geopolitics', nearest=True))
    tryq('taiwan', lambda: q_poly_binary('taiwan', '중국의 대만 침공', 'will-china-invade-taiwan', 'geopolitics', nearest=True))

    # 하한·두 곳 차이·기록
    hist = old.get('hist') or {}
    # 12/19 O-hq-편지묶음-1219 ③(편지 20261216-0723): 'fomc_next'처럼 같은 id 아래 질문(회의·가장 유력한 답)이 바뀌면
    # 지난 값과 비교하지 않는다 — 12월 회의 98.5% → 1월 회의 66.5%를 '한 주 새 20%p 내림'으로 읽던 착시. 날짜별 질문 열쇠는 hist_q.
    hist_q = old.get('hist_q') or {}
    today = t0.date().isoformat()
    keep, dropped = [], []
    for q in Q:
        if (q.get('vol24') or 0) < FLOOR_24H:
            dropped.append({'id': q['id'], 'vol24': q.get('vol24')})
            continue
        main = q.get('kalshi') if q['kind'] in ('연준', '물가', '고용', '경기') and q.get('kalshi') else (q.get('poly') or q.get('kalshi'))
        q['main'] = 'Kalshi' if main is q.get('kalshi') else 'Polymarket'
        q['now'] = main.get('now')
        h = hist.setdefault(q['id'], {})
        hq = hist_q.setdefault(q['id'], {})
        qkey = q.get('q') or ''
        if q['now'] is not None:
            h[today] = round(q['now'], 4)
            hq[today] = qkey
        for k in sorted(h)[:-60]:
            h.pop(k, None)
        for k in [k for k in hq if k not in h]:
            hq.pop(k, None)
        dts = [d for d in sorted(h) if hq.get(d, qkey) == qkey]   # 열쇠 없는 옛 줄은 같은 질문으로 봄
        def ago(days):
            lim = (t0.date() - dt.timedelta(days=days)).isoformat()
            c = [d for d in dts if d <= lim]
            return h[c[-1]] if c else None
        q['1d'] = main.get('1d') if main.get('1d') is not None else ago(1)
        q['1w'] = main.get('1w') if main.get('1w') is not None else ago(7)
        if q['kind'] == '연준' and hq and any(v != qkey for d, v in hq.items() if d >= (t0.date() - dt.timedelta(days=7)).isoformat()):
            # 이 한 주 안에 회의·유력 답이 바뀜 — 코멘트가 '한 주 새 몇 %p'를 쓰지 않게 표시(1w는 같은 질문 값만)
            q['q_changed'] = True
        for k in ('now', '1d', '1w'):
            if q.get(k) is not None:
                q[k] = round(q[k], 4)
        if q['unit'] == '확률' and q['now'] is not None:
            q['chg_1d_pp'] = None if q['1d'] is None else round((q['now'] - q['1d']) * 100, 1)
            q['chg_1w_pp'] = None if q['1w'] is None else round((q['now'] - q['1w']) * 100, 1)
            q['big_move'] = q['chg_1d_pp'] is not None and abs(q['chg_1d_pp']) >= 10
        else:
            q['chg_1d'] = None if q['1d'] is None or q['now'] is None else round(q['now'] - q['1d'], 3)
            q['chg_1w'] = None if q['1w'] is None or q['now'] is None else round(q['now'] - q['1w'], 3)
        kn, pn = (q.get('kalshi') or {}).get('now'), (q.get('poly') or {}).get('now')
        if kn is not None and pn is not None and q['unit'] == '확률':
            q['gap_pp'] = round((kn - pn) * 100, 1)
        keep.append(q)
    if not keep and old.get('questions'):   # 12/25: 한 질문도 못 받으면 지난 판을 빈 판으로 덮지 않고 실패만 적는다
        jsave(p, {**old, 'errors': errs, 'tried': t0.strftime('%Y-%m-%d %H:%M KST')})
        return {'n': 0, 'dropped': len(dropped), 'errors': errs, 'kept_old': True}
    out = {'about': '사건 확률판 — 시장이 매기는 확률(Kalshi·Polymarket 공개 읽기 API, 거래·지갑·계정 없음). 24시간 거래대금 2만 달러 미만 질문은 뺌. '
                    '연준·물가·고용·경기는 Kalshi가 주, 지정학·유가는 Polymarket이 주. 둘 다 있으면 나란히. 점수에 안 씀(12/3 시험: 침체 확률·인하 기대 5일 변화는 앞날 관계 0 근처)',
           'updated': t0.strftime('%Y-%m-%d %H:%M KST'), 'floor_24h_usd': FLOOR_24H, 'questions': keep, 'dropped_low_volume': dropped,
           'big_moves': [q['id'] for q in keep if q.get('big_move')], 'errors': errs, 'hist': hist, 'hist_q': hist_q}
    jsave(p, out)
    return {'n': len(keep), 'dropped': len(dropped), 'errors': errs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['series', 'odds', 'all'])
    ap.add_argument('--hub', default='.')
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    res = {}
    if a.what in ('series', 'all'):
        res['series'] = series(hub)
    if a.what in ('odds', 'all'):
        try:
            res['odds'] = odds(hub)
        except Exception as e:  # noqa: BLE001
            res['odds'] = {'error': str(e)[:200]}
    stp = os.path.join(hub, 'core', 'data', 'macro_us_status.json')
    st = jload(stp) or {}
    st.update({'updated': now_kst().strftime('%Y-%m-%d %H:%M KST'), 'last': res, 'calls': CALLS})
    jsave(stp, st)
    print(json.dumps(res, ensure_ascii=False))
    print('외부 호출', json.dumps(CALLS))
    return 0


if __name__ == '__main__':
    sys.exit(main())
