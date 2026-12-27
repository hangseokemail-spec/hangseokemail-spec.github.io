#!/usr/bin/env python3
"""걸어 둔 트리거의 약속을 **전부** 코드로 확인 (2026-12-22 석스님 "제대로 로직 만들고, 항상 검증하고").

장부 wealth/triggers.json 항목의 `verify` 칸(목록 — 모두 맞아야 함)을 재서 항목마다 True·False·None(모름)을 낸다.
하나라도 False면 '아직 아님', False는 없고 None이 있으면 '조건 확인 필요', 모두 True일 때만 매수·매도 알림이 나간다(모르면 막는다).

항목 type
  close     {ticker, op, value, days=1, since?, until?}   확정 종가가 days 거래일 연속. since·until = 세는 종가의 날짜 범위
  ma        {ticker, ma, op, pct, days=1, since?}          확정 종가의 이동평균 이격 %가 days일 연속(그날그날의 이동평균)
  from_high {ticker, pct, days=1}                          최근 252거래일 종가 고점보다 pct% 이상 아래
  roll_high {ticker, window}                               종가가 그 전 window일 최고 종가 위
  rev       {ticker, want: up|down, period='+1y'}          30일 추정 상향 수와 하향 수 비교
  eps       {ticker, period='+1y', days: 7|30|60|90, op, value}   EPS 추정 변화 %
  ind       {series: fg|a50|margin_dd|dgs10|hy, op, value}
  held / not_held {ticker}                                 그 계좌가 지금 갖고 있나(장부 보유)
  weight    {ticker, op, value}                            그 계좌 안 비중 %(확정 종가 기준)
  any / all {of: [항목…]}                                  겹조건
  released  {series: 'fred:…', period: YYYY-MM-DD, text, due?}  바로 그 달 수치가 실제로 들어왔나(날짜만 믿지 않음 — 발표가 밀릴 수 있음). due = 발표 예정 때(한국 시각) — 지났는데 값이 없으면 '아직'이 아니라 모름. 풀림 조건에 쓸 땐 꼭
  stance    {is: [수비, …]}                                 지금 대세 방향
  human     {text}                                         코드가 못 재는 약속 — 늘 모름(사람이 확인)

`verify`에 적지 않아도 늘 더해지는 것(빠뜨릴 수 없게): 기한 · 계좌가 바뀌어 새 판단 전인지 · 같은 계좌·종목에 더 새 판단이 있는지 ·
대세 판단이 유효한지와 무효선(대세에 따라 달라지는 행동만) · 화면용 선(cond)이 verify에 들어 있는지(다르면 cond도 맞아야 함) ·
풀림 조건(release)이 안 닿았는지 · 글과 verify의 짝(lint). 못 재면 모두 '모름'.

확정 종가 = 끝난 마지막 거래일의 봉. 마감 뒤 20분이 안 됐거나 그날 봉이 아직 없으면 **모름**(전날 종가로 대신하지 않음 —
12/22 06:04 오발동의 원인). 종가는 **판단한 뒤(발표 조건이 있으면 그 발표가 들어온 뒤)에 나온 것만** 센다 —
'이틀 연속'이면 그 뒤 종가 둘. 장중 값은 절대 쓰지 않는다. 이틀 연속은 거래일 달력으로 빠진 날이 없어야 인정.
"""
import datetime as dt, hashlib, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from zoneinfo import ZoneInfo
import wbase as B  # noqa: E402
sys.path.insert(0, os.path.join(B.HUB, 'core', 'data'))
import prices as P  # noqa: E402

ET = ZoneInfo('America/New_York')
SETTLE_MIN = 20       # 마감 뒤 이만큼 지나야 종가를 확정으로 봄
JUMP = 0.30           # 하루에 이보다 크게 움직인 종가는 자료 오류일 수 있어 사람이 확인
EST_MAX_DAYS = 4      # 이익 추정 자료 나이
EST_TWICE = True      # 이익 추정은 수집 두 번(다른 날) 이어서 같은 쪽일 때만 — 하루 틀린 값으로 울리지 않게(12/22 페이블)
SIGN = True   # 할 일 글과 조건을 쓴 쪽이 아닌 자리가 맞춰 본 장(trigger_read.py)만 코드가 매매 글을 냄 — 시험만 끔
HAND = True   # 믿고 잴 수 없는 조건(by_hand)이 든 장은 코드가 매매 글을 내지 않고 협의체로 넘김 — 시험만 끔
IND_MAX_DAYS = {'fg': 2, 'a50': 2, 'dgs10': 3, 'hy': 3}   # 그 값 뒤로 지난 미국 거래일 수(연휴에 달력 날짜로 세면 멀쩡한 값이 막힘)
MARGIN_MAX_DAYS = 70
OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
OPKO = {'>': '위', '>=': '이상', '<': '아래', '<=': '이하'}
IND_KO = {'fg': '공포탐욕', 'a50': '50일선 위 종목 비율', 'dgs10': '미 10년물 금리', 'hy': '하이일드 가산금리', 'margin_dd': '신용잔고 고점 대비'}
RATES = ('^TNX', '^FVX', '^TYX', '^IRX')
DEFENSE = ('공격', '중립', '수비')
LATE_H = 4               # 마감 뒤 이만큼 지나도 종가가 없으면 기다림이 아니라 자료 고장
EST_WAIT = '이익 추정이 다음 수집에도 같은지 기다리는 중'
EST_ASK = '협의체 확인을 기다리는 중'
ALT_WAIT, ALT_MISS, ALT_DIFF = '둘째 원천의 종가를 기다림', '둘째 원천의 종가가 빠짐 — 시세 수집 확인', '두 원천으로 답이 안 정해짐 — 선에 아주 가깝거나 종가가 서로 다름'
ALT_LATE_H = 8           # 알파카 일봉은 07:52~08:40에 들어옴 — 마감 뒤 이만큼 지나도 없으면 기다림이 아니라 고장
LATE = (EST_WAIT, EST_ASK, ALT_WAIT, '확정 전', '아직 안 들어옴', '첫 종가를 기다림')      # 기다리면 풀리는 모름(마감 직후) — 할 일이 틀어진 것이 아님


def norm(k):
    """종목 이름 하나로 — 'KRX:390390'·'390390.KS'·'390390' → '390390'."""
    k = str(k or '').split(':')[-1].strip().upper()
    return k[:-3] if re.match(r'^\d[0-9A-Z]{5}\.K[SQ]$', k) else k


def sym_market(p):
    """풀 기호 → us·kr, 정규장 종가 개념이 다른 것(환율·선물·코인·해외 지수)은 'none' = 확정 종가를 못 잼."""
    m = P.market_of(p)
    return m if m in ('us', 'kr') else 'none'


# 휴장일 표(core/calendar.json)에 없는 지난해 — 1년 고점·긴 이동평균의 옛 구간을 셀 때만
CLOSED_2025 = {'us': '01-01 01-09 01-20 02-17 04-18 05-26 06-19 07-04 09-01 11-27 12-25'.split(),
               'kr': '01-01 01-27 01-28 01-29 01-30 03-03 05-01 05-05 05-06 06-03 06-06 08-15 10-03 10-06 10-07 10-08 10-09 12-25 12-31'.split()}


# ───────────── 거래일 ─────────────
def is_open(market, d):
    """그날 정규장이 열렸나. 휴장일을 모르는 해면 ValueError(모름)."""
    if d.weekday() >= 5:
        return False
    if d.year == 2025:
        return f'{d:%m-%d}' not in CLOSED_2025[market]
    cal = P.calendar()
    if d.year not in (cal.get('years') or []):
        raise ValueError('휴장일 표 없음')
    return d.isoformat() not in ((cal.get('kr') or {}).get('closed') or {}) if market == 'kr' else P.us_open(d)


def session(market, t):
    """→ (마감이 지난 마지막 거래일, 그 종가가 확정됐나). 휴장일 표가 없거나 그 해가 표에 없으면 ValueError(모름)."""
    cal = P.calendar()
    if t.year not in (cal.get('years') or []) or not (cal.get('us') or {}).get('closed') or not (cal.get('kr') or {}).get('closed'):
        raise ValueError('휴장일 표 없음')
    if market == 'kr':
        closed = (P.calendar().get('kr') or {}).get('closed') or {}
        d = t.date()
        while d.weekday() >= 5 or d.isoformat() in closed or (d == t.date() and t.hour * 60 + t.minute < 15 * 60 + 30):
            d -= dt.timedelta(days=1)
        return d, not (d == t.date() and t.hour * 60 + t.minute < 16 * 60)
    d = P.last_us_session(t, grace_min=0)
    return d, t >= P.us_close_kst(d) + dt.timedelta(minutes=SETTLE_MIN)


def prev_session(market, d):
    d -= dt.timedelta(days=1)
    while not is_open(market, d):
        d -= dt.timedelta(days=1)
    return d


def close_ts(market, d):
    """그 거래일이 마감한 시각(한국)."""
    return dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=B.KST) if market == 'kr' else P.us_close_kst(d)


def ind_fresh(s, day, t):
    d = dt.date.fromisoformat(day)
    if s == 'margin_dd':
        return 0 <= (t.date() - d).days <= MARGIN_MAX_DAYS
    try:
        last, final = session('us', t)
        last = last if final else prev_session('us', last)
        if d > t.date() or (last - d).days > 14 or any(is_open('us', last + dt.timedelta(days=i)) for i in range(1, (d - last).days + 1)):
            return False   # 아직 안 끝난 거래일의 값(장중 값)은 쓰지 않음
        return sum(is_open('us', d + dt.timedelta(days=i)) for i in range(1, (last - d).days + 1)) <= IND_MAX_DAYS[s]
    except ValueError:
        return False


# ───────────── 자료 묶음 ─────────────
def leaves(items):
    """verify 목록을 낱개로 펼침(any·all 안까지). 모양이 틀린 것은 건너뜀."""
    for v in items if isinstance(items, list) else []:
        if isinstance(v, dict):
            yield v
            yield from leaves(v.get('of'))


def must(items):
    """꼭 맞아야 하는 항목만 — '또는'(any) 안에 든 것은 뺀다."""
    for v in items if isinstance(items, list) else []:
        if isinstance(v, dict):
            yield v
            if v.get('type') == 'all':
                yield from must(v.get('of'))


def tickers_of(items):
    return {str(v['ticker']) for v in leaves(items) if v.get('type') in ('close', 'ma', 'from_high', 'roll_high') and v.get('ticker')}


COND_KEYS = {'type', 'series', 'ticker', 'op', 'value', 'lo', 'hi', 'ma', 'period', 'conds', 'days', 'since', 'until',
             'text', 'note', 'by', 'was_manual', 'label', 'src', 'why'}   # 마지막 줄은 설명 칸


def from_cond(c, target):
    """화면용 조건(cond)·풀림 조건(release) → verify 항목. 못 바꾸면 None."""
    if not isinstance(c, dict):
        return None
    ty, k = c.get('type'), c.get('series') or target
    if set(c) - COND_KEYS or c.get('ticker') not in (None, k):   # 모르는 제한을 버리고 옮기면 '이틀 연속'이 '하루'가 됨(12/23 아스트라)
        return None
    keep = {z: c[z] for z in ('days', 'since', 'until') if c.get(z) is not None}
    if keep and (ty not in ('price_above', 'price_below', 'price_range', 'indicator') or str(k) in ('fg', 'a50', 'margin_dd')):   # 지표는 날마다 되짚지 못함
        return None
    try:
        if ty == 'all':
            sub = [from_cond(x, target) for x in c['conds']]
            return None if not sub or None in sub else {'type': 'all', 'of': sub}
        if str(k) in ('fg', 'a50', 'margin_dd', 'vix'):
            way = {'price_above': '>', 'price_below': '<', 'indicator': ''}.get(ty)   # 종류가 없거나 모르는 종류면 못 읽는 것
            op = c.get('op') or {'>': '>=', '<': '<='}.get(way)
            if way is None or not op or op not in ('<', '<=', '>', '>=') or not op.startswith(way):   # 방향이 없거나 종류와 어긋남
                return None
            return {'type': 'close', 'ticker': '^VIX', 'op': op, 'value': c['value'], **keep} if k == 'vix' else {'type': 'ind', 'series': k, 'op': op, 'value': c['value']}
        if ty in ('price_above', 'price_below'):
            way = '>' if ty == 'price_above' else '<'
            op = c.get('op') or way + '='
            return {'type': 'close', 'ticker': k, 'op': op, 'value': c['value'], **keep} if op in (way, way + '=') else None   # 종류와 방향이 어긋나면 못 읽는 것
        if ty == 'price_range':
            return {'type': 'all', 'of': [{'type': 'close', 'ticker': k, 'op': '>=', 'value': c['lo'], **keep}, {'type': 'close', 'ticker': k, 'op': '<=', 'value': c['hi'], **keep}]}
        if ty == 'ma_gap':
            return {'type': 'ma', 'ticker': k, 'ma': c.get('ma', 200), 'op': c.get('op', '>='), 'pct': c['value']}
        if ty == 'from_high':
            return {'type': 'from_high', 'ticker': k, 'pct': c['value']}
        if ty == 'eps_cut':
            return {'type': 'eps', 'ticker': k, 'days': 30, 'op': '<=', 'value': -abs(float(c['value'])), 'period': c.get('period') or '0y', 'any_period': not c.get('period')}
    except (KeyError, TypeError, ValueError):
        pass
    return None


def covered(want, items):
    """화면용 선이 verify의 꼭 맞아야 하는 항목에 (같은 종류·종목·방향·값으로) 들어 있나. '또는' 안에 있으면 안 든 것."""
    if want['type'] == 'all':
        return all(covered(w, items) for w in want['of'])
    for v in must(items):
        try:
            if v.get('type') != want['type'] or norm(v.get('ticker')) != norm(want.get('ticker')) or v.get('series') != want.get('series'):
                continue
            key = 'pct' if want['type'] in ('ma', 'from_high') else 'value'
            if want['type'] != 'eps' and (int(v.get('days') or 1) < int(want.get('days') or 1) or any(v.get(z) != want.get(z) for z in ('since', 'until') if want.get(z))):
                continue
            if float(v[key]) == float(want[key]) and str(v.get('op') or '')[:1] == str(want.get('op') or '')[:1] and (len(str(v.get('op') or '')) == 1 or len(str(want.get('op') or '')) != 1) and v.get('ma') == want.get('ma') \
                    and (want['type'] != 'eps' or int(v['days']) == want['days'] and (want.get('any_period') or (v.get('period') or '+1y') == want['period'])):
                return True
        except (KeyError, TypeError, ValueError):
            continue
    return False


def needs(trs):
    """감시에 필요한 종가 대상 전부 — verify·화면용 선·풀림 조건."""
    out = set()
    for x in trs if isinstance(trs, list) else []:
        if isinstance(x, dict):
            out |= tickers_of(x.get('verify')) | tickers_of(x.get('release_verify')) | tickers_of([v for v in (from_cond(x.get('cond'), x.get('target')), from_cond(x.get('release'), x.get('target'))) if v])
    return out


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float('inf') else None


def known(LG, r):
    """그 값이 들어온 시각. 날짜만 적힌 known_at은 0시로 읽히므로 실제로 받은 때(got_at)를 쓰고, 그것도 없으면 그날이 다 간 뒤로(12/22 아스트라)."""
    k = LG._ts(r['known_at'])
    if len(str(r['known_at'])) > 10:
        return k
    got = LG._ts(r['got_at']) if len(str(r.get('got_at') or '')) > 10 else None
    return max(k, got) if got else k + dt.timedelta(days=2)   # 미국 날짜라 한국 시간으로 하루가 더 갈 수 있음


def facts(hub, L, syms, t, pool_sym=lambda s, h=None: s, series=(), oldest=None):
    """실제 자료. bars = {대상: [(날짜, 종가, 분할)]}, 풀에 있는 것만(바깥 호출 없음)."""
    F = {'t': t, 'bars': {}, 'market': {}, 'est': {}, 'ind': {}, 'ind_hist': {}, 'hold': {}, 'cash': {}, 'stance': B.load(os.path.join(hub, 'core', 'stance', 'current.json'), None), 'rel': {}, 'rel_day': {}, 'read': B.load(os.path.join(L, 'wealth', 'trigger_read.json'), {}) or {}}
    F['jump_ok'] = B.load(os.path.join(L, 'wealth', 'jump_ok.json'), {})
    H = B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}
    F['hold'] = B.holdings(L, H)   # 한 번 읽은 것으로 유효성과 수량을 함께 — 두 번 읽다 한쪽만 실패하면 멀쩡한 계좌가 빈 계좌가 됨
    for a, x in (H.get('accounts') or {}).items() if isinstance(H, dict) else ():
        F['cash'][a] = isinstance(x, dict) and (x.get('cash') or any(str(r.get('ticker') or r.get('sym') or r.get('key') or r.get('code') or '').upper().startswith('CASH')
                                                                       for r in B._rows_of(x) if isinstance(r, dict)))   # 현금 행이 있으면 비중은 모름
        if not B.rows_ok(x):   # 칸이 깨진 계좌 — 있는 종목을 '없음'으로 보지 않게
            F['hold'].pop(str(a), None)
            continue
        F['hold'].setdefault(str(a), {})   # 종목이 하나도 없는 계좌도 '읽은 계좌' — 자료 없음과 구분
    if not isinstance(H, dict) or not isinstance(H.get('accounts'), dict):   # 다른 모양의 장부 — 현금이 따로 있는지 알 수 없음
        F['cash'] = {a: True for a in F['hold']}
    want = set(syms) | {'^GSPC'} | {k for r in F['hold'].values() for k in r}
    want |= {str(c.get('what')) for c in (F['stance'] or {}).get('invalid_if') or [] if isinstance(c, dict) and str(c.get('what') or '').lower() not in IND_KO}
    ps = {s: pool_sym(s, hub) for s in want}
    since = t.date() - dt.timedelta(days=420)
    try:   # 풀림을 판단한 날까지 되짚을 때 그날의 52주 고점·200일선도 셀 수 있게
        since = min(since, dt.date.fromisoformat(str(oldest)[:10]) - dt.timedelta(days=400)) if oldest else since
    except ValueError:
        pass
    try:
        r = P.get_daily(sorted(set(ps.values())), since=since.isoformat(), app='wealth', allow_fetch=False, now=t)
    except Exception as e:  # noqa: BLE001 — 못 읽으면 모두 '모름'
        print(f'확정 종가 못 읽음: {type(e).__name__}', file=sys.stderr)
        r = {}
    for s, p in ps.items():
        F['market'][s] = sym_market(p)
        if p not in r:   # 상장한 지 1년이 안 된 종목 — get_daily는 통째로 빼므로 풀 파일에 있는 만큼 읽음(모자라면 항목별로 모름)
            try:
                r[p] = P.read_bars(os.path.join(P.pool_dir(), 'bars', P.fname(p) + '.csv'))
            except Exception:  # noqa: BLE001
                r[p] = []
        F['bars'][s] = [(str(b.get('date'))[:10], _pos(b.get('close')), _num(b.get('split'))) for b in (r.get(p) or [])]
    try:
        F['alt'] = {k: {d: c for d, c in z.items() if _pos(c)} for k, z in alt_closes(hub, ps, t).items()}
    except Exception as ex:  # noqa: BLE001 — 못 읽으면 종가 조건은 모두 '모름'
        print(f'둘째 원천 종가 못 읽음: {type(ex).__name__}', file=sys.stderr)
        F['alt'] = {}
    e = B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    F['est'] = {'at': str(e.get('at') or '')[:10], 'fail': e.get('fail') or [], 'data': e.get('data') or {}}
    for k, fn, get in (('fg', 'us_sentiment.json', lambda v: v.get('fg')), ('a50', 'us_breadth.json', lambda v: (v.get('spx') or {}).get('a50'))):
        d = (B.load(os.path.join(hub, 'core', 'series', fn), {}) or {}).get('data') or {}
        F['ind_hist'][k] = {str(z)[:10]: _num(get(w)) if isinstance(w, dict) else None for z, w in d.items()}   # 지난 날을 되짚을 때 그날 값을 직접
        day = max(d, default=None)   # 가장 새 날만 — 그날 값이 비었으면 모름(옛 값으로 대신하지 않음)
        if day and isinstance(d[day], dict):
            F['ind'][k] = (str(day)[:10], _num(get(d[day])))
    mg = (B.load(os.path.join(hub, 'core', 'series', 'us_margin.json'), {}) or {}).get('data') or {}
    mk = sorted(k for k in mg if isinstance(mg.get(k), dict) and _num(mg[k].get('debit_mn')))
    if len(mk) >= 24:
        F['ind']['margin_dd'] = (mk[-1][:10], _pct(float(mg[mk[-1]]['debit_mn']), max(float(mg[k]['debit_mn']) for k in mk[-24:])))
    try:
        import ledger as LG
        ids = {'dgs10': 'fred:DGS10', 'hy': 'fred:BAMLH0A0HYM2'}
        got = LG.get_series(list(ids.values()))
        for i in sorted(series):   # {관측 달: 우리가 처음 안 시각} — 고친 값이 나중에 와도 처음 발표 때로
            first, day_ = {}, {}
            try:
                got_ = LG._read_series(i)
            except Exception:  # noqa: BLE001  이름 하나가 틀려도 나머지 자료는 읽음
                continue
            for x in got_:
                if _num(x.get('value')) is not None and x.get('known_at'):
                    try:
                        k_ = known(LG, x)
                    except (TypeError, ValueError):
                        continue
                    first[str(x['date'])[:10]] = min(k_, first.get(str(x['date'])[:10], k_))
                    day_[str(x['date'])[:10]] = min(str(x['known_at'])[:10], day_.get(str(x['date'])[:10], '9'))   # 실제로 발표된 날(수집이 늦어도 그대로)
            F['rel'][i], F['rel_day'][i] = first, day_
        for k, i in ids.items():
            F['ind_hist'][k] = {str(x['date'])[:10]: _num(x.get('value')) for x in got.get(i) or [] if x.get('date')}
            rows = [x for x in got.get(i) or [] if _num(x.get('value')) is not None]
            if rows:
                F['ind'][k] = (rows[-1]['date'][:10], float(rows[-1]['value']))
    except Exception as ex:  # noqa: BLE001
        print(f'금리 자료 못 읽음: {type(ex).__name__}', file=sys.stderr)
    return F


def alt_closes(hub, ps, t, days_back=140):
    """둘째 원천의 확정 종가 {대상: {날짜: 종가}}(분할 반영 전 값) — 종가 하나가 틀려 매수·매도 글이 나가거나 장이 닫히지 않게 대조용(12/23 아스트라 19·20차).
    미국 종목·ETF = 서버에 이미 받아 둔 알파카 일봉(SIP만, 없는 날은 키움), ^VIX = CBOE 공식값. ^GSPC는 독립 종가가 없어 SPY 등락으로 견줌(_two). 바깥 호출 없음."""
    want, got = set(ps.values()) | {'SPY'}, {}
    for src in ('alpaca', 'kiwoom'):
        base, mine, sat = P.alt_root(src), {}, False
        for i in range(days_back + 1) if base else ():
            d = t.date() - dt.timedelta(days=i)
            sat = False if d.weekday() == 6 else sat
            if i > 7 and sat:   # 파일마다 최근 5거래일이 들어 있어 지난 주는 토요일 것 하나면 됨
                continue
            j = B.load(os.path.join(base, d.isoformat(), 'us_daily.json'), None)   # 새 파일부터 — 고쳐진 값이 이김
            syms = j.get('syms') if isinstance(j, dict) and (src != 'alpaca' or j.get('feed') == 'sip') else None   # 거래소 한 곳(iex) 값은 공식 종가와 달라 안 씀
            sat = sat or bool(syms) and d.weekday() == 5
            for p in want if isinstance(syms, dict) else ():
                for r in syms.get(p) or syms.get(p.replace('.', '-')) or []:
                    if isinstance(r, list) and len(r) > 4 and _num(r[4]):
                        mine.setdefault(p, {}).setdefault(str(r[0])[:10], _num(r[4]))
        for p, z in mine.items():
            got[p] = {**z, **got.get(p, {})}
    cb = (B.load(os.path.join(hub, 'core', 'series', 'us_cboe.json'), {}) or {}).get('data')
    got['^VIX'] = {str(d)[:10]: _num(v.get('vix')) for d, v in cb.items() if isinstance(v, dict) and _num(v.get('vix'))} if isinstance(cb, dict) else {}
    return {**{s: got.get(p) or {} for s, p in ps.items()}, 'SPY': got.get('SPY') or {}}


IND_SURE = ('fg', 'margin_dd')   # 발표 기관이 하나뿐이라 그 값을 믿기로 한 지표 — 새 지표는 여기 이름을 적어야 코드가 씀
SPY_GAP = .015   # SPY와 S&P500의 하루 등락 차이는 2009년 뒤 가장 큰 날이 1.13%p(2009-07-17) — 선에서 이보다 가까우면 SPY로는 못 가려 모름


def _seen(F, k, rows, gap=0.0):
    """둘째 원천의 종가를 첫 원천과 같은 기준으로 {날짜: 값} — 분할 전 날은 분할 비율로 나눔. ^GSPC는 앞날 종가 × (SPY 등락 + gap)."""
    A = F['alt'].get(k) or {}
    if k == '^GSPC' and not A:
        spy = _seen(F, 'SPY', F['bars'].get('SPY') or [(d, 1, None) for d in sorted(F['alt'].get('SPY') or {})])
        near = lambda a, b: prev_session('us', dt.date.fromisoformat(b)).isoformat() == a   # 중간 일봉이 빠진 날은 하루짜리 폭으로 못 견줌
        return {b[0]: a[1] * (spy[b[0]] / spy[a[0]] + gap) for a, b in zip(rows, rows[1:]) if a[1] and spy.get(a[0]) and spy.get(b[0]) and near(a[0], b[0])}   # gap은 %포인트라 더함
    out, f = {}, 1.0
    for d, _, sp in reversed(rows):
        if A.get(d):
            out[d] = A[d] / f
        if sp not in (None, 0, 1):
            f *= sp
    return out


OWN_KEYS = {'close': 'ticker op value days since until', 'held': 'ticker account', 'not_held': 'ticker account', 'ind': 'series op value'}   # 코드가 스스로 보는 조건 종류와 읽는 칸 — 지금 걸린 장이 실제로 쓰는 것만. 다른 종류(묶음·발표·대세 등)나 다른 칸(지표의 days 등)은 협의체로


def rel_hand(v, F):
    """풀림 한 줄을 코드가 스스로 못 보나 — 지난 날까지 두 원천으로 되짚을 수 있는 것은 종가뿐이라, 지표·보유·발표·대세가 섞이면 협의체로(12/23 아스트라 24차)."""
    return any(by_hand(z, F) or z.get('type') != 'close' for z in leaves([v]))


def by_hand(v, F):
    """코드가 매매 글을 내거나 장을 닫을 만큼 믿지 못하는 조건인가 — 이런 조건이 하나라도 든 장은 협의체가 확인해 새 판단으로 냄(12/23 아스트라 21차 뒤 정한 선).
    코드가 직접 정하는 것은 미국 종목·ETF·^VIX의 확정 종가를 정한 가격과 견주는 것(두 원천 같은 답)과 보유 확인, 발표 확인, 발표 기관이 하나뿐인 지표, 대세뿐."""
    ty, k = v.get('type'), str(v.get('ticker') or '')
    if ty not in OWN_KEYS or set(v) - {'type', 'text', 'note'} - set(OWN_KEYS[ty].split()):
        return True
    if ty == 'close':
        us = 'us' if re.fullmatch(r'\^VIX|[A-Z]{1,5}(?:[.-][A-Z])?', k) else None   # 시장을 못 읽었으면 미국 기호 모양만 미국으로(국내 코드가 섞이지 않게)
        return (F.get('market') or {}).get(k, us) != 'us' or k.startswith('^') and k != '^VIX'
    return ty == 'ind' and v.get('series') not in IND_SURE


UNREAD = '할 일 글과 조건을 아직 맞춰 보지 않음'


def hand_why(x, F):
    """이 장을 협의체가 직접 확인해야 하는 이유(없으면 None) — 조건 하나하나(by_hand)와, 코드가 헷갈릴 수 있는 장의 모양."""
    items, rel, cond = x.get('verify') if isinstance(x.get('verify'), list) else [], _rel_items(x), x.get('cond') or {}
    if not isinstance(cond, dict):
        return '화면용 선을 못 읽음'
    line = from_cond(cond, x.get('target'))
    lines = [v for v in leaves([line] if line else []) if v.get('type') != 'all']   # 화면용 선은 약속에 든 것과 견주기만 함 — '모두'는 낱개로 풀어 봄
    if any(by_hand(v, F) for k in (items, rel, lines) for v in leaves(k)):
        return '코드가 두 원천으로 못 가리는 조건'
    if cond and not line and cond.get('type') != 'manual':
        return '화면용 선을 못 읽음'
    if any(rel_hand(v, F) for v in rel):
        return '풀림에 종가 말고 다른 조건이 있음'
    if isinstance(x.get('say'), dict) and x['say'].get('past'):   # 울린 뒤 '다시 알림'의 말이 지금 값 하나로 바뀔 수 있음(페이블 22차)
        return '지나친 때의 말이 따로 있음'
    if any(v.get('until') and str(v['until'])[:10] != str(x.get('until'))[:10] for k in (items, rel, lines) for v in leaves(k)):   # 조건의 기한이 먼저 끝나면 풀리지 않았는데 '풀렸습니다'가 나감(페이블 22차)
        return '조건의 기한과 장의 기한이 다름'
    if not timed(x):   # 시각을 모르면 그 무렵 굳은 종가를 셀지 말지 어림하게 됨(12/23 아스트라 26차)
        return '판단한 시각(시간대까지)이 없음 — confirmed_at을 적음'
    if any(not (type(v.get('days', 1)) is int and v.get('days', 1) >= 1) for k in (items, rel, lines) for v in leaves(k)):
        return '연속일이 1 이상의 정수가 아님'
    return UNREAD if unread(x, F) else None


def timed(x):
    """판단(다시 확인한 것이 있으면 그것)에 시각과 시간대가 모두 적혀 있나."""
    try:
        s = str(x.get('confirmed_at') or x.get('made') or '')
        return 'T' in s and made_ts(x) is not None and dt.datetime.fromisoformat(s).tzinfo is not None
    except ValueError:
        return False


READ_KEYS = ('id', 'made', 'confirmed_at', 'account', 'accounts', 'target', 'side', 'action', 'label', 'from_pct', 'to_pct', 'legs', 'say', 'basis', 'if_not', 'level',
             'cond', 'cond_role', 'verify', 'release', 'release_verify', 'until', 'stance_gate', 'past_pct')


def read_sig(x):
    """글과 구조 전체의 지문 — 한 글자·숫자 하나만 바뀌어도 달라져 다시 맞춰 봐야 함."""
    return hashlib.sha256(json.dumps({k: x.get(k) for k in READ_KEYS}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def to_read(trs, F):
    """코드가 낼 수 있는 모양인데 아직 안 읽은 산 장들. 모양이 깨진 장 하나가 회차 전체를 멈추지 않게 장마다 감쌈(12/23 페이블)."""
    out = []
    for x in trs:
        try:
            if x.get('state') not in ('해제', '만료', '대체됨', '닫음') and isinstance(x.get('verify'), list) and x['verify'] and not expired(x, F) and hand_why(x, F) == UNREAD:
                out.append(x)
        except Exception:  # noqa: BLE001 — 깨진 장은 '트리거잴수없음' 일감이 따로 맡음
            continue
    return sorted(out, key=lambda x: str(x.get('id')))


def unread(x, F):
    """할 일 글과 조건이 같은 뜻인지 다른 자리가 읽어 본 적이 없나. 글을 코드가 모두 읽을 수는 없어서(12/23 '사흘'·'열이틀') 읽은 장만 코드가 냄."""
    r = (F.get('read') or {}).get(str(x.get('id'))) if isinstance(F.get('read') or {}, dict) else None
    return SIGN and not (isinstance(r, dict) and r.get('sig') == read_sig(x))


NO_NUM = '(두 자료의 값이 달라 숫자는 뺌)'


def _two(v, x, F, floor):
    """확정 종가를 정한 가격과 견주는 항목을 두 원천으로 — 답이 같을 때만 그 답, 다르면 모름. 답을 정한 날(마지막 days일)마다 둘째 종가가 있어야 하고(되짚는 날도), 아직이면 기다림.
    ^GSPC(대세 무효선)는 SPY 등락 ±SPY_GAP으로 — 선에 가까우면 모름."""
    G, k = {**F, '_alt': True}, str(v.get('ticker') or '')
    r = one(v, x, G, floor)
    if r['ok'] is None or r['ok'] is False and any(w in str(r['now']) for w in ('지남', '아직 시작 전', '기한 안에 못 맞춤')):   # 날짜로 정해진 '아님'은 종가 값과 상관없음
        return r
    m, n, rows = F['market'].get(k, 'us'), int(v.get('days', 1)), F['bars'].get(k) or []
    s = session(m, F['t'])[0].isoformat()
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)
    day = [z[0] for z in [z for z in rows if z[0] <= s][-n:] if z[0] == s or r['ok'] is True or not (v.get('since') and z[0] < v['since']) and (after is None or close_ts(m, dt.date.fromisoformat(z[0])) > after)]
    for g in (SPY_GAP, -SPY_GAP) if k == '^GSPC' and not F['alt'].get(k) else (0.0,):
        A = _seen(F, k, rows, g)
        miss = [d for d in day if d not in A]
        if miss:
            wait = miss == [s] and (F.get('_now_t') or F['t']) - close_ts(m, dt.date.fromisoformat(s)) <= dt.timedelta(hours=ALT_LATE_H)
            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {_md(miss[-1])} {ALT_WAIT if wait else ALT_MISS}", 'seen': r['ok']}
        q = one(v, x, {**G, 'bars': {**F['bars'], k: [(d, A.get(d, c), sp) for d, c, sp in rows]}}, floor)
        if q['ok'] is not r['ok']:
            return {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}", 'seen': r['ok'] or q['ok']}   # seen = 한 원천으로라도 닿음 — 매매 글은 아니어도 '아직 사고팔지 마세요'는 보냄
    mine = {d: c for d, c, _ in rows}
    if k != '^GSPC' and any(mine.get(d) and A.get(d) and abs(mine[d] / A[d] - 1) > .005 for d in day):   # 답은 같지만 값이 다름 — 틀렸을지 모르는 숫자를 휴대폰 글에 싣지 않음
        return {**r, 'now': f"확정 종가가 선에 {'닿음' if r['ok'] else '안 닿음'}{NO_NUM}"}
    return r


def _pos(v):
    """종가로 쓸 수 있는 값(0보다 큼)만 — 아니면 빈 값."""
    c = _num(v)
    return c if c and c > 0 else None


def _spike(rows, i, real=()):
    """i번째 종가가 하루에 크게 튀었다가 다음 날 튀기 전 값에 더 가깝게 돌아왔거나, 아직 다음 종가가 없어 가릴 수 없나 — 자료 오류 의심. real = 사람이 진짜 움직임이라고 확인한 날짜들."""
    a, b = rows[i - 1][1] if i > 0 else None, rows[i][1]
    if not a or not b or round(abs(b / a - 1), 9) <= JUMP or rows[i][0] in real:   # 딱 30%(국내 상한가)는 급변이 아님
        return False
    nxt = rows[i + 1][1] if i + 1 < len(rows) else None   # 다음 종가가 이어지면 오류가 아니라 진짜 움직임
    return not (nxt and round(abs(nxt / b - 1), 9) <= JUMP and abs(math.log(nxt / b)) < abs(math.log(nxt / a)))


def _real(F, k):
    """장부 wealth/jump_ok.json {종목: {날짜: 확인한 종가}} — 하루 급변이 자료 오류가 아니라고 확인한 날. 그 뒤 종가가 달라졌으면 확인은 무효."""
    j = F.get('jump_ok')
    v = next((v for z, v in j.items() if norm(z) == norm(k)), None) if isinstance(j, dict) else None
    now = {r[0]: r[1] for r in F['bars'].get(k) or []}
    return [d for d, c in v.items() if _num(c) and now.get(d) and abs(now[d] / _num(c) - 1) < .001] if isinstance(v, dict) else []


def closes(F, k, need=1, since_made=None, days=1):
    """→ (확정 종가 [(날짜, 값)…], None) 또는 (None, 까닭). 마지막은 반드시 끝난 마지막 거래일, 뒤에서 need일은 빠진 날 없이. 셈에 쓰는 마지막 days일은 급변도 봄."""
    m = F['market'].get(k, 'us')
    if m == 'none':
        return None, f'{k}는 정규장 종가가 없는 대상'
    try:
        s, final = session(m, F['t'])
    except ValueError:
        return None, '휴장일 표가 없어 거래일을 못 정함'
    if not final:
        return None, f'{s.month}/{s.day} 종가 확정 전'
    rows = [r for r in F['bars'].get(k) or [] if r[0] <= s.isoformat()]
    if not rows or rows[-1][0] != s.isoformat():
        slow = (F['t'] - close_ts(m, s)).total_seconds() > LATE_H * 3600
        return None, f'{k} {s.month}/{s.day} 종가가 ' + ('빠짐 — 시세 수집 확인' if slow else '아직 안 들어옴')
    d = s
    if len(rows) < need:
        return None, f'{k} 일봉이 모자람({len(rows)}/{need}일)'
    for r in rows[::-1][:need]:
        if r[0] != d.isoformat() or r[1] is None or r[1] <= 0:
            return None, f'{k} {d.month}/{d.day} 종가가 비었음'
        try:
            d = prev_session(m, d)
        except ValueError:
            return None, '휴장일 표가 없는 해까지 거슬러 가야 함'
    every = F['bars'].get(k) or []
    for i in range(len(rows) - 1, max(len(rows) - 1 - days, 0), -1):   # 연속으로 세는 날마다 — 첫날만 튄 자료로 '이틀 연속'이 맞지 않게(12/22 아스트라 9차)
        if _spike(every, i, _real(F, k)):
            return None, f'{k} {_md(rows[i][0])} 하루 {(rows[i][1] / rows[i - 1][1] - 1) * 100:+.0f}% — 자료 오류인지 확인'
    if since_made and (k in F.get('_split', ()) or any(r[2] not in (None, 0, 1) for r in rows if r[0] >= since_made)):
        return None, f'{k} 판단 뒤 주식 분할 — 기준 가격 다시 정함'
    return [(r[0], r[1]) for r in rows], None


def _md(d):
    return f'{int(d[5:7])}/{int(d[8:10])}'


def _streak(vals, op, lim, days, fmt):
    """vals = 최근 days개 [(날짜, 값)] → (ok, 글)."""
    ok = len(vals) >= days and all(OPS[op](v, lim) for _, v in vals)
    return ok, ' · '.join(f'{_md(d)} {fmt(v)}' for d, v in vals)


def _until(x):
    try:
        return dt.date.fromisoformat(str(x.get('until'))[:10]).isoformat()
    except ValueError:
        return '9'   # 없거나 틀린 날짜 — 틀린 것은 always()가 모름으로 막음


PX = ('close', 'ma', 'from_high', 'roll_high')
NOW_ONLY = ('rev', 'eps', 'ind', 'held', 'not_held', 'weight', 'stance', 'human')


NO_LOG = '그날 추정·보유 기록이 없음'
IND_LATE, IND_GAP = '그날 지표가 아직 안 들어옴', '그날 지표가 빠짐'


def _pct(a, b):
    """b에서 a까지 %, 소수 끝자리 오차 없이 — 정확히 −10%인 날이 −9.999…로 새지 않게(12/22 아스트라 6차)."""
    return round((a / b - 1) * 100, 9)


def _ind_then(v, F, floor):
    """그 거래일(_ind_day)의 지표 값으로 — 앞날 값을 빌리지 않음(12/22 네온 9차·아스트라 6차). 미국 금리만 쉬는 날이면 바로 앞 값.
    아직 안 나왔으면 '기다림', 허용 나이를 넘겨도 없거나 뒤 값은 있는데 그날만 비었으면 '빠짐'."""
    try:
        s, lim, op = v['series'], float(v['value']), OPS[v['op']]
        text, d = f"{IND_KO[s]} {lim:g} {OPKO[v['op']]}", F['_ind_day']
        h = (F.get('ind_hist') or {}).get(s) or ({F['ind'][s][0]: F['ind'][s][1]} if F['ind'].get(s) else {})
        k = d.isoformat()
        if h.get(k) is None:
            newer = k in h or any(z > k and w is not None for z, w in h.items())
            if newer and s in ('dgs10', 'hy'):
                p = d
                for _ in range(IND_MAX_DAYS[s]):
                    p = prev_session('us', p)
                    if h.get(p.isoformat()) is not None:
                        k = p.isoformat()
                        break
            if h.get(k) is None:
                last = session('us', F.get('_now_t') or F['t'])[0]
                late = not newer and sum(is_open('us', d + dt.timedelta(days=i)) for i in range(1, (last - d).days + 1)) <= IND_MAX_DAYS[s]
                return {'text': text, 'ok': None, 'now': IND_LATE if late else IND_GAP, 'asof': None}
        if floor and close_ts('us', dt.date.fromisoformat(k)) <= floor:
            return {'text': text, 'ok': None, 'now': '발표 뒤 값 — 첫 종가를 기다림', 'asof': k}
        return {'text': text, 'ok': op(h[k], lim), 'now': f'{h[k]:g}', 'asof': k}
    except (KeyError, TypeError, ValueError):
        return {'text': '약속을 읽지 못함', 'ok': None, 'now': '조건 모양 틀림', 'asof': None}


def one(v, x, F, floor=None):
    """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
    ty = v.get('type') if isinstance(v, dict) else None
    if ty == 'close' and 'alt' in F and not F.get('_alt') and (not by_hand(v, F) or v.get('ticker') == '^GSPC'):   # 그 밖의 조건은 어차피 협의체가 확인 — 닿았는지만 봄
        return _two(v, x, F, floor)
    acc = str(v.get('account') or x.get('account') or '') if isinstance(v, dict) else ''
    if F.get('_past') is not None and ty in NOW_ONLY and (F.get('_mix') or not F.get('_cur')):   # 지난 날을 다시 볼 때 — 추정·지표·보유의 지난 값은 되짚을 수 없음. 지금 값을 그날 종가와 섞지 않고,
        # 종가와 한 묶음이면 그날 적어 둔 기록(rel_log)으로, 기록이 없으면 모름. 그 밖은 '그때 안 닿음'(지금 값은 released가 따로 잼)
        if not F.get('_mix'):
            return {'text': str(ty), 'ok': False, 'now': '', 'asof': None}
        if _dated(v):
            return _ind_then(v, F, floor)
        ok = F['_past'].get(_leaf_id(v))
        if F.get('_cur'):   # 마지막 거래일 — 앞 회차에 적어 둔 것과 지금 값 가운데 하나라도 맞으면 맞음 — 적어 둔 '아님'은 지금의 '모름'을 덮지 않음(종가만 늦게 온 사이 추정이 뒤집힌 것, 12/22 아스트라 6차)
            c = one(v, x, {**F, '_past': None}, floor)
            return {**c, 'ok': True, 'now': f"{c['now']}(이 거래일에 앞서 잰 기록 맞음)"} if ok is True and c['ok'] is not True else c
        return {'text': str(ty), 'ok': ok, 'now': '그날 잰 기록' if ok is not None else NO_LOG, 'asof': None}
    made = made_of(x)
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)

    def out(text, ok, now='', asof=None):
        return {'text': text, 'ok': ok, 'now': now, 'asof': asof}

    def fresh(k, vals):   # 판단·발표 뒤에 나온 종가만
        m = F['market'].get(k, 'us')
        end = _until(x)   # 기한 뒤에 나온 종가도 안 셈(미국·한국이 섞인 조건)
        if vals and vals[-1][0] > end:
            return []
        early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)   # 금리 지수는 주식보다 한 시간 먼저 끝남
        return [z for z in vals if after is None or close_ts(m, dt.date.fromisoformat(z[0])) - early > after]
    relf = max((z for z in (*rel_ts(x.get('verify'), F), floor) if z), default=None)

    def span(k, n, since=None):
        """뒤에서 실제로 셀 날 수(1~n) — 판단·발표·since 앞이라 안 셀 날의 빠진 일봉 때문에 막히지 않게."""
        m, c = F['market'].get(k, 'us'), 0
        try:
            d = session(m, F['t'])[0]
            early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)
            while c < n and (after is None or close_ts(m, d) - early > after) and (not since or d.isoformat() >= since):
                c, d = c + 1, prev_session(m, d)
        except ValueError:
            return n
        return max(c, 1)

    def wait(text, c):   # 셀 종가가 아직 없음. 기한 뒤 종가만 남았으면 기다려도 안 옴(미국·한국이 섞인 조건)
        if c[-1][0] > _until(x):
            return out(text, False, '기한 안에 못 맞춤', c[-1][0])
        return out(text, None, FIRST_WAIT, c[-1][0])
    try:
        if ty in ('any', 'all'):
            if ty == 'all':   # 이 갈래 안에 발표 조건이 있으면 그 발표 뒤 종가만
                floor = max((z for z in (floor, *rel_ts(v['of'], F)) if z), default=None)
                if F.get('_past') is not None and any(z.get('type') in PX for z in leaves(v['of'])):
                    F = {**F, '_mix': True}
            sub = [one(s, x, F, floor) for s in v['of']]
            if not sub:
                raise ValueError
            oks = [s['ok'] for s in sub]
            if ty == 'all':
                ok = False if False in oks else None if None in oks else True
            else:
                ok = True if True in oks else None if None in oks else False
            return {**out((' 또는 ' if ty == 'any' else ' 그리고 ').join(s['text'] for s in sub), ok,
                          ' / '.join(str(s['now']) for s in sub if s['now'])), 'of': sub, 'seen': (any if ty == 'any' else all)(s['ok'] or s.get('seen') for s in sub)}
        if ty == 'human':
            return {**out(str(v['text']), None, '코드가 잴 수 없어 사람이 확인'), 'free': True}
        k = str(v.get('ticker') or '')
        n = int(v.get('days', 1))
        if ty in ('close', 'ma', 'from_high', 'roll_high') and n < 1:
            raise ValueError
        if ty in ('close', 'ma'):
            lim, op = float(v['value'] if ty == 'close' else v['pct']), v['op']
            OPS[op]
            w = int(v['ma']) if ty == 'ma' else 1
            text = (f'{k} 종가 {lim:g} {OPKO[op]}' if ty == 'close' else f'{k} 종가가 {w}일선 대비 {lim:+g}% {OPKO[op]}') + (f' {n}일 연속' if n > 1 else '')
            if v.get('since'):
                text += f"({_md(v['since'])}{'~' + _md(v['until']) if v.get('until') else '부터'})"
            try:
                if v.get('since') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() < v['since']:   # 되짚는 날이 셈을 시작하기 전 — 그 무렵 빠진 일봉에 막히지 않게
                    return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전")
                if v.get('until') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() > v['until']:
                    return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남")
            except ValueError:
                pass
            e = span(k, n, v.get('since'))
            c, why = closes(F, k, w + e - 1, made if ty == 'close' else None, days=e)
            if why:
                return out(text, None, why)
            if v.get('until') and c[-1][0] > v['until']:
                return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남", c[-1][0])
            idx = range(len(c) - e, len(c))
            vals = [(c[i][0], c[i][1] if ty == 'close' else _pct(c[i][1], sum(z for _, z in c[i - w + 1:i + 1]) / w)) for i in idx]
            vals = fresh(k, vals)
            if not vals:
                return wait(text, c)
            vals = [z for z in vals if not v.get('since') or z[0] >= v['since']]
            if not vals:
                return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전", c[-1][0])
            ok, now = _streak(vals, op, lim, n, (lambda z: f'{z:g}') if ty == 'close' else (lambda z: f'{z:+.1f}%'))
            return out(text, ok, now, c[-1][0])
        if ty == 'from_high':
            text = f"{k} 1년 고점보다 {abs(float(v['pct'])):g}% 이상 아래"
            e = span(k, n)
            c, why = closes(F, k, 252 + e - 1, made, days=e)   # 1년 고점은 빠진 날 없는 252거래일로만, 날마다 그날까지의 고점
            if why:
                return out(text, None, why)
            every = F['bars'].get(k) or []
            if any(_spike(every, max(range(i - 251, i + 1), key=lambda z: c[z][1]), _real(F, k)) for i in range(len(c) - e, len(c))):   # 하루만 튄 값이 1년 고점이 되어 '많이 내렸다'가 되지 않게
                return out(text, None, f'{k} 1년 고점이 하루만 튄 값 — 자료 오류인지 확인')
            vals = fresh(k, [(c[i][0], _pct(c[i][1], max(z for _, z in c[i - 251:i + 1]))) for i in range(len(c) - e, len(c))])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '<=', -abs(float(v['pct'])), n, lambda z: f'{z:+.1f}%')
            return out(text, ok, now, c[-1][0])
        if ty == 'roll_high':
            w = int(v['window'])
            c, why = closes(F, k, w + n, made, days=n)
            text = f'{k} 종가가 그 전 {w}일 최고 종가 위' + (f' {n}일 연속' if n > 1 else '')
            if why:
                return out(text, None, why)
            hi = max(z for _, z in c[-w - n:-n])   # n일 연속이면 넘기 시작한 날 전까지의 최고
            vals = fresh(k, c[-n:])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '>', hi, n, lambda z: f'{z:g}')
            return out(text, ok, f'{now} (최고 {hi:g})', c[-1][0])
        if ty in ('rev', 'eps'):
            pe = v.get('period') or '+1y'
            pko = {'0y': '올해', '+1y': '내년', '0q': '이번 분기', '+1q': '다음 분기'}[pe]
            text = (f"{k} {pko} 이익 추정 30일 {'상향이 하향보다 많음' if v['want'] == 'up' else '하향이 상향보다 많음'}" if ty == 'rev'
                    else f"{k} {pko} 이익 추정 {int(v['days'])}일 변화 {float(v['value']):g}% {OPKO[v['op']]}")
            E = F['est']

            def twice(text, ok, now):   # 풀림도 같음 — 하루 틀린 값으로 매도 장이 닫히지 않게(12/22 페이블). 기다리는 동안은 울리지도 풀리지도 않음
                if not EST_TWICE or F.get('_raw'):
                    return out(text, ok, now, E['at'])
                old = x['est_log'].get(_leaf_id(v)) if isinstance(x.get('est_log'), dict) else None
                old = old if isinstance(old, dict) else {}
                old = {d: o for d, o in old.items() if d < E['at'] and (dt.date.fromisoformat(E['at']) - dt.date.fromisoformat(d)).days <= EST_MAX_DAYS + 3}
                seq = [old[d] for d in sorted(old)] + [ok]
                if seq[-2:] != [ok, ok] and (ok or F.get('_rel') or _sure(seq)):   # 매매를 일으키는 쪽(약속의 맞음, 풀림의 맞음·아님)은 마지막 두 수집이 모두 같을 때만. 약속의 아님은 앞서 두 번 이어 맞았던 것이면 하루 더 기다림(하루 튄 아님으로 '풀렸습니다'가 안 나가게)
                    return out(text, None, f'{now} — {EST_WAIT}', E['at'])
                return out(text, ok, now, E['at'])
            age = (F['t'].date() - dt.date.fromisoformat(E['at'])).days if E.get('at') else 999
            if not 0 <= age <= EST_MAX_DAYS or k in [str(z.get('ticker') if isinstance(z, dict) else z) for z in (E.get('fail') or [])] or k not in E['data']:
                return out(text, None, '이익 추정 자료가 없거나 오래됨', E.get('at'))
            if ty == 'rev':
                r = (E['data'][k].get('eps_revisions') or {}).get(pe) or {}
                u, d = _num(r.get('upLast30days')), _num(r.get('downLast30days'))
                if u is None or d is None or u + d == 0:
                    return out(text, None, '추정을 바꾼 곳이 없음', E['at'])
                return twice(text, u > d if v['want'] == 'up' else d > u, f'상향 {u:g} · 하향 {d:g}')
            r = (E['data'][k].get('eps_trend') or {}).get(pe) or {}
            a, b = _num(r.get('current')), _num(r.get(f"{int(v['days'])}daysAgo"))
            if a is None or not b or b <= 0:   # 적자에서 % 변화는 방향이 뒤집힘
                return out(text, None, '추정 자료 없음(또는 적자라 % 비교가 안 됨)', E['at'])
            g = _pct(a, b)
            return twice(text, OPS[v['op']](g, float(v['value'])), f'{g:+.1f}%')
        if ty == 'ind':
            s = v['series']
            lim = float(v['value'])
            text = f'{IND_KO[s]} {lim:g} {OPKO[v["op"]]}'
            got = F['ind'].get(s)
            if not got or got[1] is None or not ind_fresh(s, got[0], F['t']):
                return out(text, None, '자료가 없거나 오래됨', got and got[0])
            # 신용잔고는 한 달 늦게 나오는 월간 자료라 일부러 뺌 — 발표 뒤 값을 기다리면 한 달 넘게 막힘
            if relf and s != 'margin_dd' and close_ts('us', dt.date.fromisoformat(str(got[0])[:10])) <= relf:
                return out(text, None, '발표 뒤 값 — 첫 종가를 기다림', got[0])   # 발표를 함께 약속했으면 발표 뒤에 끝난 날의 지표만(이익 추정은 거시 발표와 무관해 그대로)
            if s in ('fg', 'a50') and x:   # 매 거래일 나오는 지표 — 전날 값으로 할 일을 말하지 않음(하루 늦게 나오는 금리와 월간 자료는 날짜를 적고 씀. 대세 무효선 {}도 그대로)
                last, final = session('us', F['t'])
                if not final:   # 마감 직후 — 전날 값으로 정하지 않고 오늘 값을 기다림
                    return out(text, None, f'{last.month}/{last.day} 값 확정 전')
                c = _ind_then(v, {**F, '_ind_day': last}, relf)
                return {**c, 'now': f"{c['now']}({_md(c['asof'])})"} if c['ok'] is not None else c
            return out(text, OPS[v['op']](got[1], lim), f'{got[1]:g}({_md(got[0])})', got[0])
        if ty == 'released':
            text = f"{v['series']} {v['period'][:7]}월분 발표됨"
            got = (F.get('rel') or {}).get(v['series'])
            if not got:
                return out(text, None, '발표 자료를 못 읽음')
            at = got.get(v['period'])   # 바로 그 달 값 — 더 새 달이 있어도 대신하지 않음
            if at is None or at > F['t']:
                if at is not None and F.get('_past') is not None:   # 지난 날을 다시 볼 때 — 그날은 아직 발표 전이었음을 이제 앎
                    return out(text, False, '그날은 발표 전', v['period'])
                if v.get('due') and F['t'] >= due_ts(v):   # 예정 때가 지났는데 값이 없음 — 발표가 밀렸는지 수집이 늦는지 모름(풀림 조건이면 '아직 안 풀림'으로 읽히던 길)
                    return out(text, None, '발표 예정 때가 지났는데 값이 안 들어옴', max(got))
                return out(text, False, f'마지막으로 들어온 달 {max(got)[:7]}', max(got))
            return out(text, True, f'{at.astimezone(B.KST):%m/%d %H:%M} 들어옴', v['period'])
        if ty == 'stance':
            s = F.get('stance') or {}
            if not s.get('direction') or str(s.get('valid_until') or '')[:10] < F['t'].date().isoformat():
                return out('대세 방향', None, '대세 판단 기간이 지남')
            return out(f"대세가 {'·'.join(v['is'])}", s['direction'] in v['is'], str(s['direction']))
        if ty in ('held', 'not_held'):
            if acc not in F['hold']:
                return out(f'{k} 보유 확인', None, '계좌 보유 자료 없음')
            has = norm(k) in {norm(h) for h in F['hold'][acc]}
            return out(f"{k}를 {'갖고 있음' if ty == 'held' else '아직 사지 않음'}", has if ty == 'held' else not has, '보유' if has else '없음')
        if ty == 'weight':
            lim = float(v['value'])
            text = f'{k} 비중 {lim:g}% {OPKO[v["op"]]}'
            row = F['hold'].get(acc)
            if not row or F['cash'].get(acc):   # 현금이 있으면 환율까지 있어야 해서 모름으로
                return out(text, None, '비중을 잴 수 없음')
            cur = {r.get('cur') or '' for r in row.values()}
            if len(cur) > 1 or (cur == {''} and len({F['market'].get(s, 'us') for s in row}) > 1):
                return out(text, None, '통화가 섞여 비중을 못 잼')
            val = {}
            for s, r in row.items():
                c, why = closes(F, s)
                if why:
                    return out(text, None, why)
                if not fresh(s, c[-1:]):
                    return wait(text, c)
                val[s] = r['qty'] * c[-1][1]
            w = round(sum(z for s, z in val.items() if norm(s) == norm(k)) / sum(val.values()) * 100, 9)
            return out(text, OPS[v['op']](w, lim), f'{w:.1f}%')
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        pass
    return out('약속을 읽지 못함', None, '조건 모양 틀림')


# ───────────── 늘 더해지는 약속 ─────────────
def made_of(x):
    """이 조건을 만든(또는 새 판단이 다시 확인한) 날 — YYYY-MM-DD."""
    c = str(x.get('confirmed_at') or x.get('made') or '')[:10]
    if re.match(r'^\d{4}-\d\d-\d\d$', c):
        return c
    m = re.match(r'^t-?(\d{4})(\d\d)(\d\d)-', str(x.get('id') or ''))
    return f'{m[1]}-{m[2]}-{m[3]}' if m else None


_tick = norm


def made_ts(x):
    """만든 시각(분까지) — 시각이 없으면 None(같은 날 안에서는 앞뒤를 모름)."""
    c = str(x.get('confirmed_at') or x.get('made') or '')
    try:
        return dt.datetime.fromisoformat(c).astimezone(B.KST) if 'T' in c else None
    except ValueError:
        return None


def due_ts(v):
    """발표 예정 때 — 시각이 없으면 그날 0시."""
    d = dt.datetime.fromisoformat(str(v['due']))
    return d.astimezone(B.KST) if d.tzinfo else d.replace(tzinfo=B.KST)


def _rel(items, F):
    """꼭 필요한 발표마다 들어온 시각(안 들어왔으면 None). '또는'의 갈래가 모두 발표를 기다리면 먼저 채워진 갈래의 것 —
    둘째 발표가 나중에 와도 이미 맞은 종가를 자르지 않게(12/22 네온 5차). 갈래에 발표 말고 다른 조건이 섞이면 어느 갈래로 맞았는지 모르므로 가장 늦은 것(린트가 막음)."""
    out = []
    for v in items if isinstance(items, list) else []:
        if not isinstance(v, dict):
            continue
        if v.get('type') == 'released':
            out.append(((F.get('rel') or {}).get(v.get('series')) or {}).get(v.get('period')))
        elif v.get('type') == 'all':
            out += _rel(v.get('of'), F)
        elif v.get('type') == 'any':
            sub = v.get('of') if isinstance(v.get('of'), list) else []
            if sub and all(any(z.get('type') == 'released' for z in leaves([s])) for s in sub):
                got = [_rel([s], F) for s in sub]
                full = [max(g) for g in got if g and all(g)]
                pure = all(z.get('type') in ('released', 'all', 'any') for z in leaves(sub))
                out.append((min(full) if pure else max(z for g in got for z in g if z)) if full else None)
    return out


def rel_ts(items, F):
    return [z for z in _rel(items, F) if z]


def start_ts(x, F):
    """종가를 세기 시작하는 때 — 판단한 때와, 꼭 필요한 발표가 실제로 들어온 때 가운데 늦은 쪽."""
    d = made_of(x)
    ts = [made_ts(x) or dt.datetime.fromisoformat(d).replace(hour=23, minute=59, tzinfo=B.KST)] if d else []   # 시각이 없으면 그날 끝에 판단한 것으로
    ts += rel_ts(x.get('verify'), F)
    return max(ts) if ts else None


def _rel_early(items, F):
    """풀림에서 쓰는 발표 시각 — 받은 때가 늦어도 실제 발표 뒤의 종가를 빼먹지 않게 예정 때(발표가 밀렸으면 실제 발표된 날의 그 시각)로. 값이 들어온 것만."""
    rel = {k: dict(z) for k, z in (F.get('rel') or {}).items()}
    for v in leaves(items):
        at = rel.get(v.get('series'), {}).get(v.get('period')) if v.get('type') == 'released' else None
        if at is None or at > F['t'] or not v.get('due'):
            continue
        try:
            due = due_ts(v)
            day = ((F.get('rel_day') or {}).get(v['series']) or {}).get(v['period'])
            while day and due.astimezone(ET).date().isoformat() < day:   # 발표된 날(known_at)은 미국 날짜 — 미국 오후 발표는 한국 날짜로 하루 뒤라 어긋남
                due += dt.timedelta(days=1)
        except ValueError:
            continue
        rel[v['series']][v['period']] = min(at, due)
    return {**F, 'rel': rel}


def rel_sig(x):
    return B.alert_id('rel', json.dumps([x.get('release'), x.get('release_verify'), x.get('made'), x.get('confirmed_at'), sorted(all_accounts(x))], ensure_ascii=False, sort_keys=True), '')


def _mixed(items):
    """종가와 all로 묶인, 지난 값을 되짚을 수 없는 항목들(추정·지표·보유·대세)."""
    out = []
    for v in items or []:
        if not isinstance(v, dict) or not isinstance(v.get('of'), list):
            continue
        sub = list(leaves(v['of']))   # 한 번만 훑는 것이라 목록으로 — 종가보다 앞에 적힌 추정이 빠지던 길(12/22 네온 8차)
        if v.get('type') == 'all' and any(z.get('type') in PX for z in sub):
            out += [z for z in sub if z.get('type') in NOW_ONLY]
        else:
            out += _mixed(v['of'])
    return out


EST_MIX = '풀림 조건에서 종가와 이익 추정을 함께(all) 묶음 — 종가만이나 추정만으로 적거나 트리거를 나눔'


def est_mixed(items):
    """풀림에서 종가와 all로 묶인 이익 추정이 있나. 추정은 이틀 뒤에야 가려지는데 종가는 그날 것이라, 지난 날을 되짚으면 틀린 풀림·놓친 풀림이 생김(12/22 아스트라·페이블) — 재지 않고 다시 판단으로 보냄."""
    return any(v.get('type') in ('rev', 'eps') for v in _mixed(items))


def _dated(v):
    """날짜별 값이 자료에 남아 있어 지난 날을 그대로 다시 읽을 수 있는 지표(신용잔고는 월간이라 아님)."""
    return v.get('type') == 'ind' and v.get('series') in IND_MAX_DAYS


def _px_markets(items, F):
    return sorted({(F.get('market') or {}).get(str(v.get('ticker') or ''), 'us') for v in leaves(items) if v.get('type') in PX} - {'none'})


def _leaf_id(v):
    return B.alert_id('leaf', json.dumps(v, ensure_ascii=False, sort_keys=True), '')


def _rel_items(x):
    """풀림 조건 전부 — release_verify와 화면용 release를 옮긴 것. released()와 rel_log()가 같은 목록을 봐야 못 적은 항목 때문에 막히지 않음(12/22 네온 8차)."""
    items = list(x.get('release_verify') or [])
    return items + [from_cond(x['release'], x.get('target')) or {'type': 'human', 'text': '풀림 조건'}] if x.get('release') else items


def est_log(x, F):
    """약속·풀림의 이익 추정 항목마다 수집한 날의 맞음·아님(못 잰 수집은 None) — one()의 twice가 앞 수집과 견줌. 항목이 없으면 None."""
    ask = [v for k in (x.get('verify'), _rel_items(x)) for v in leaves(k) if v.get('type') in ('rev', 'eps')]
    w = from_cond(x.get('cond'), x.get('target'))
    ask += [v for v in leaves([w] if w else []) if v.get('type') in ('rev', 'eps')]
    if not ask:
        return None
    out_, was, at = {}, x.get('est_log') if isinstance(x.get('est_log'), dict) else {}, str((F.get('est') or {}).get('at') or '')[:10]
    for v in ask:
        k, r = _leaf_id(v), one(v, x, {**F, '_raw': True})
        row = {d: o if o is None else bool(o) for d, o in was[k].items()} if isinstance(was.get(k), dict) else {}
        if at and at <= F['t'].date().isoformat() and (r['ok'] is not None or at not in row):
            row[at] = r['ok']
        out_[k] = {d: row[d] for d in sorted(row)[-30:]}
    return out_


def _sure(seq):
    """수집 차례대로 본 값에서 마지막으로 두 번 이어진 값. 없으면 아님. 못 잰 수집(None)은 이어진 것을 끊음."""
    sure = False
    for a, b in zip(seq, seq[1:]):
        sure = b if b is not None and a is b else sure
    return sure


def rel_log(x, F):
    """종가와 묶인 추정·지표·보유를 거래일마다 따로 적은 것 — 그날 종가가 며칠 늦게 와도 그날의 추정과 맞춰 봄(12/22 원격 검토).
    그날 장이 끝나고 다음 장이 끝나기 전까지 잰 값이 그날 것 — 그사이 추정이 갱신되면 앞뒤 어느 쪽이든 한 번이라도 맞으면 맞음(파는·사는 말을 멈추는 쪽). 못 잰 것은 안 적음.
    날짜별 값이 남는 지표(_dated)는 적지 않고 그날 값을 직접 읽음. 적을 것이 없으면 None."""
    items = _rel_items(x)
    ask = [v for v in _mixed(items) if not _dated(v)]
    if not ask:
        return None
    old = x.get('rel_log') if isinstance(x.get('rel_log'), dict) and x['rel_log'].get('sig') == rel_sig(x) else {}
    out = {'sig': rel_sig(x), 'days': {k: dict(v) for k, v in (old.get('days') or {}).items()}}
    got = [(_leaf_id(v), one(v, {**x, 'verify': None}, {**F, '_rel': True})) for v in ask]
    got = [(k, r['ok']) for k, r in got]
    for m in _px_markets(items, F):
        d, final = session(m, F['t'])
        if not final:   # 마감 직후 — 방금 끝난 날의 값인지 전날 값인지 애매하니 적지 않음(다음 회차에 적음)
            continue
        row = out['days'].setdefault(f'{m}:{d.isoformat()}', {})
        for k, ok in got:
            if ok is not None:
                row[k] = bool(ok or row.get(k) is True)
    return out


def released(x, F, sure=False):
    """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차).
    sure = 협의체가 볼 조건(by_hand)이 든 항목을 빼고 봄 — 장을 닫는 것은 코드가 믿고 잴 수 있는 것으로만(12/23 페이블)."""
    items = _rel_items(x)
    if sure:
        items = [] if unread(x, F) else [v for v in items if not rel_hand(v, F)]
    if not items:
        return None
    if not x.get('release_verify') and items[0].get('type') == 'human':
        return {'text': '풀림 조건', 'ok': None, 'now': '코드가 잴 수 없음', 'asof': None}
    if est_mixed(items):
        return {'text': '풀림 조건', 'ok': None, 'now': EST_MIX, 'asof': None, 'stuck': True}
    rel, y, G = {'type': 'any', 'of': items}, {**x, 'verify': None}, {**_rel_early(items, F), '_rel': True}
    px = [v for v in leaves(items) if v.get('type') in PX]
    after = start_ts(y, G)
    log = (x['rel_log'].get('days') or {}) if isinstance(x.get('rel_log'), dict) and x['rel_log'].get('sig') == rel_sig(x) else {}
    G['_split'] = {k for k in {str(v.get('ticker') or '') for v in px} if any(r[2] not in (None, 0, 1) and r[0] >= (made_of(x) or '') for r in (F.get('bars') or {}).get(k) or [])}   # 판단 뒤 분할 — 옛 가격 선과 견줄 수 없음. 다른 갈래는 그대로 되짚음
    ms = _px_markets(items, F)
    try:
        # 마지막 거래일 — 종가와 묶인 것은 그날의 값(적어 둔 것·지금 것, 지표는 그 날짜 값)으로, 따로 적은 것은 지금 값으로
        last, day = {}, None
        for m in ms:
            d, final = session(m, F['t'])
            last.update(log.get(f'{m}:{d.isoformat()}') or {} if final else {})
            u = session('us', close_ts(m, d) + dt.timedelta(minutes=30))[0]
            day = max(day or u, u)
        now = one(rel, y, {**G, '_past': last, '_cur': True, '_ind_day': day} if ms else G)
        if now['ok'] is True or not px or after is None:
            return now
        unk = None
        for m in ms:
            d = prev_session(m, session(m, F['t'])[0])
            while close_ts(m, d) > after:
                T = close_ts(m, d) + dt.timedelta(minutes=max(SETTLE_MIN, 30))
                if d.isoformat() <= _until(x):
                    r = one(rel, y, {**G, 't': T, '_past': log.get(f'{m}:{d.isoformat()}') or {}, '_ind_day': session('us', T)[0], '_now_t': F['t']})
                    if r['ok'] is True:
                        return {**r, 'now': f"{d.month}/{d.day}에 이미 닿음 — {r['now']}"}
                    if r['ok'] is None and unk is None:
                        why = [str(z['now']) for z in _unk(r)]
                        if not all('모자람' in z and px[0].get('type') != 'close' or '첫 종가를 기다림' in z for z in why):
                            unk = (d, why)
                d = prev_session(m, d)
    except ValueError:
        return {'text': '풀림 조건', 'ok': None, 'now': '휴장일 표가 없어 지난 종가를 못 봄', 'asof': None}
    if now['ok'] is False and unk:
        d, why = unk
        if all(z == IND_LATE for z in why):   # 하루 늦게 나오는 금리 — 들어오면 저절로 가려짐
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]}', 'asof': now['asof']}
        if all(z in (NO_LOG, IND_GAP) for z in why):   # 되짚을 수 없음 — 판단을 다시 확인(confirmed_at)하면 그 뒤부터만 봄
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]} — 판단을 다시 확인', 'asof': now['asof']}
        return {'text': now['text'], 'ok': None, 'now': f'지난 종가 때({d.month}/{d.day}) 닿았는지 못 잼 — 시세·자료 수집 확인', 'asof': now['asof']}
    return now


def act_sig(x):
    """할 일의 지문 — 알림을 적은 뒤 누구의 무엇을 얼마나 하라는 말이 바뀌었으면 옛 문구를 보내지 않고 새로 알리게.
    조건·근거·판단 이름은 넣지 않는다: 조건은 보내기 직전 장부의 지금 것으로 다시 재고, 근거의 오타를 고쳤다고 같은 할 일이 두 번 가면 안 됨(12/22 아스트라 4차)."""
    say = x.get('say') if isinstance(x.get('say'), dict) else {}
    return B.alert_id('act', json.dumps({**{k: x.get(k) for k in ('account', 'accounts', 'target', 'side', 'action', 'from_pct', 'to_pct', 'legs')}, 'past': say.get('past')}, ensure_ascii=False, sort_keys=True), '')


def _eps_way(m, after):
    """'추정 하향 5% 이상'·'EPS +5% 이상'·'EPS −5% 이하' → (음수인가, 맞는 부등호들). 못 읽으면 (…, None)."""
    after = re.sub(r'^(를|을|보다)', '', after)
    if re.match(r'.{0,8}?([지진].{0,2}(못|않|안)|안넘|못넘|아니|안되|못미)', after):   # '5%를 넘지 못하면' — 부정은 읽지 않고 다시 쓰게
        return False, None
    up = lambda flip=False: tuple(z.replace('>', '<') if flip else z for z in (('>=',) if after.startswith('이상') else ('>',) if re.match('넘|초과', after) else ('>', '>=')))
    dn = ('<=',) if after.startswith('이하') else ('<',) if after.startswith('미만') else ('<', '<=')
    big, small = re.match(r'이상|넘|초과|위|크', after), re.match(r'이하|미만|밑|아래|작', after)
    minus, plus = re.search('[-−–]', m[2]), '+' in m[2]
    if '하향' in m[0] or '상향' in m[0]:   # 크기로 말함 — '하향 5% 이상' = −5% 이하
        neg = '하향' in m[0]
        if neg and plus or not neg and minus or '하향' in m[0] and '상향' in m[0]:
            return neg, None
        if minus:   # '하향 −5% 이하' — 부호까지 적었으면 값으로 말한 것
            return True, None if big else dn
        return neg, None if small else up(neg)
    neg = bool(minus)
    return neg, up() if big else dn if small else dn if minus else up() if plus else None


def _clauses(s, own=()):
    """글을 약속 조각으로. 'AAA·BBB'처럼 붙여 쓴 종목은 한 조각에, 'AAA, BBB 이틀'처럼 띄어 써서 이름만 남은 조각은 뒤 조각에 붙임(12/22 네온 6차)."""
    out, keep = [], ''
    for c in re.split(r'\+(?!\d)|[,·/&]| 그리고 ', re.sub(r'(?<=[A-Za-z0-9])[·,/](?=[A-Za-z0-9])', '\x00', str(s or ''))):
        c = c.replace('\x00', '&')
        z = c.upper()
        for k in sorted(own, key=len, reverse=True):
            z = z.replace(k, '')
        named = z != c.upper()
        z = re.sub(r'\b(?:ACC|A)\d+\b|[\s&]', '', z)
        if named and not re.search(r'\d|[<>]|위|아래|이상|이하|넘|밑|돌파|회복|상향|하향|추정|EPS|이틀|연속|유지|안착|종가|고점|저점|일선|비중|사자|사기|매수|매도|팔|줄이|줄임|늘리|전부|절반|발표|옮|덜|바꾸|비우|면|자$', z):   # 조건도 할 일도 없이 이름만 꾸민 조각('보유한 AAA')
            keep += c + '&'
            continue
        out.append(keep + c)
        keep = ''
    return out + ([keep] if keep else [])


_AMT = re.compile(r'절반|반씩|전부|전량|모두|(?:\d[\d,.]*|한|두|세|네|다섯|여섯) ?주(?![간일])|\d[\d.]*(?= ?%|→)')


def amounts(s):
    """글에 적힌 크기(절반·전부·N주·N%)."""
    return {{'전량': '전부', '모두': '전부'}.get(z, re.sub(r'[ ,]', '', z)) for z in _AMT.findall(str(s or ''))}


def accounts_of(x):
    a = x.get('accounts')
    a = a if isinstance(a, list) and a else [x.get('account')]
    return [str(v) for v in a if v]


def all_accounts(x):
    """이 할 일이 걸린 계좌 전부 — 조건이 보는 다른 계좌(held·weight의 account)까지."""
    return set(accounts_of(x)) | {str(v['account']) for k in ('verify', 'release_verify') for v in leaves(x.get(k)) if v.get('account')}


_KR = re.compile(r'(?:KRX:)?\d{4}[0-9A-Z]\d(?:\.K[SQ])?$|\^K[SQ]\d*|.*\.K[SQ]$')


def market_of(x, F):
    if any((F.get('market') or {}).get(k) == 'us' for k in tickers_of(x.get('verify'))):   # 섞였으면 늦게 끝나는 미국 기준
        return 'us'
    m = (F.get('market') or {}).get(x.get('target'))
    return m if m in ('us', 'kr') else 'kr' if re.match(r'^\d[0-9A-Z]{5}$', norm(x.get('target'))) else 'us'


def expired(x, F):
    """기한(until = 그 시장 거래일)이 지났나. 미국은 그날 종가가 한국 다음 날 새벽에 굳으니 다음 장이 열리기 전(밤 10시)까지 봄."""
    if not x.get('until'):
        return False
    try:
        d = dt.date.fromisoformat(str(x['until'])[:10])
    except ValueError:
        return False   # 날짜가 틀렸으면 지운 것으로 치지 않되, always()가 '모름'으로 막는다
    end = dt.datetime(d.year, d.month, d.day, tzinfo=B.KST) + (dt.timedelta(days=1) if market_of(x, F) == 'kr' else dt.timedelta(days=1, hours=22))
    return F['t'] >= end


def ticks_of(x):
    """대상 종목들 — 'AAA·BBB'면 둘 다. 하나라도 겹치면 같은 종목의 판단."""
    return {_tick(k) for k in re.split(r'[·,/ ]+', str(x.get('target') or '')) if k}


def newer_than(x, y):
    """y가 x보다 새 판단인가 — True·False·None(같은 날이라 앞뒤를 모름)."""
    a, b = made_ts(x), made_ts(y)
    if a and b:
        return b > a
    da, db = made_of(x) or '', made_of(y) or ''
    if da != db:
        return db > da
    return None if (x.get('judgment') or x.get('confirmed_by')) != (y.get('judgment') or y.get('confirmed_by')) else False


def always(x, F, trs, stale_acc):
    rows = []
    today = F['t'].date().isoformat()

    def add(text, ok, now=''):
        rows.append({'text': text, 'ok': ok, 'now': now, 'asof': today})

    def stick(text, now):   # 기다려도 안 풀림 — 판단 쪽이 고쳐야만(12/22 페이블)
        rows.append({'text': text, 'ok': None, 'now': now, 'asof': today, 'stuck': True})
    if x.get('until'):
        try:
            dt.date.fromisoformat(str(x['until'])[:10])
            add('기한 안', not expired(x, F), str(x['until'])[:10])
        except ValueError:
            add('기한', None, '날짜가 틀림')
    accs = accounts_of(x)
    if not accs:
        stick('어느 계좌의 할 일인지', '적혀 있지 않음')
    elif any(a not in F['hold'] for a in accs):
        add('지금 보유를 읽음', None, '계좌 보유 자료 없음')
    if stale_acc is None:
        add('지금 보유를 본 판단', None, '계좌와 판단을 견주지 못함')
    elif set(accs) & set(stale_acc):
        add('지금 보유를 본 판단', None, '계좌가 바뀐 뒤 새 판단이 아직 없음')
    mine = made_of(x)
    if mine is None:
        stick('판단 날짜', '언제 정한 조건인지 모름')
    elif mine > today or (made_ts(x) and made_ts(x) > F['t']):
        add('판단 날짜', None, '앞날로 적혀 있음')
    else:
        newer = [y for y in trs if isinstance(y, dict) and y.get('id') != x.get('id') and set(accounts_of(y)) & set(accs) and ticks_of(y) & ticks_of(x)
                 and str(y.get('state') or '대기') not in ('대체됨', '닫음') and newer_than(x, y) is not False]
        if newer:
            stick('가장 새 판단', f"같은 종목에 더 새 판단이 있음({max(made_of(y) or '날짜 모름' for y in newer)})")
    gate = x.get('stance_gate')
    gate = [gate] if isinstance(gate, str) else list(gate or [])
    if not set(DEFENSE) <= set(gate):   # 대세에 따라 달라지는 행동 — 대세가 유효하고 무효선이 안 닿았을 때만
        s = F.get('stance') or {}
        if not s.get('direction') or not s.get('valid_until') or str(s['valid_until'])[:10] < today:
            add('대세 판단이 유효함', None, '대세 판단 기간이 지남')
        elif not gate:
            stick('어느 대세에서 하는 행동인지', '적혀 있지 않음')
        elif s.get('direction') not in gate and s.get('phase') not in gate:
            add(f"대세가 {'·'.join(map(str, gate))}", False, str(s.get('direction')))
        else:
            add(f"대세가 {'·'.join(map(str, gate))}", True, f"{s.get('direction')}({s.get('day')})")
            for c in s.get('invalid_if') or []:
                w = str((c or {}).get('what') or '')
                key = w.lower()
                if key in IND_KO:
                    r = one({'type': 'ind', 'series': key, 'op': c.get('op'), 'value': c.get('value')}, {}, F)   # 무효선은 대세의 것 — 이 트리거의 발표 시각과 무관(하루 이틀 늦는 금리 자료로 멀쩡한 신호가 막히지 않게)
                else:
                    r = one({'type': 'close', 'ticker': w, 'op': c.get('op'), 'value': c.get('value')}, {}, F)
                    if HAND and w != '^GSPC' and by_hand({'type': 'close', 'ticker': w}, F) and r['ok'] is False:   # 둘째 원천이 없는 지수 — '안 닿음'을 한 곳만 보고 믿지 않음(12/23 아스트라 22차)
                        r = {**r, 'ok': None, 'now': f"{r['now']} — 둘째 원천이 없는 무효선, 협의체가 확인"}
                # 닿음 = 대세를 다시 정해야 함 → 모름(행동하지 않음), 안 닿음 = 통과
                rows.append({'text': f"대세 무효선 안 닿음 — {r['text']}", 'ok': True if r['ok'] is False else None,
                             'now': r['now'] + ('' if r['ok'] is not True else ' — 닿음, 대세부터 다시'), 'asof': r['asof']})
    return rows


FIRST_WAIT = '판단 뒤 첫 종가를 기다림'


def only_first_wait(rows):
    """모르는 까닭이 판단 뒤 첫 종가가 아직 없는 것뿐인가. 연휴에 새로 건 트리거가 자료 빔으로 알려지던 것(12/26 00:13, 2개)"""
    left = [z for r in rows if r['ok'] is None for z in _unk(r) if not _free(z)]
    return bool(left) and all(z['now'] == FIRST_WAIT for z in left)


def _unk(r):
    """그 줄을 모르게 만든 맨 안쪽 줄들."""
    sub = [z for s in r.get('of') or [] if s['ok'] is None for z in _unk(s)]
    return sub or [r]


SAY_LINT = '적어 둔 글과 확인 조건이 서로 맞지 않음'


def _free(r):
    return bool(r.get('free')) or any(_free(z) for z in r.get('of') or [])


def verify(x, F, trs=(), stale_acc=()):
    """→ {'ok': True|False|None, 'rows': […], 'at', 'left': 아직·모름 글}. verify 칸이 없거나 비면 None."""
    items = x.get('verify')
    rows = always(x, F, trs, stale_acc)
    bad = lint(x)
    if bad and items:
        rows.append({'text': '글과 확인 조건이 맞음', 'ok': None, 'now': '; '.join(bad)[:160], 'asof': None, 'free': True, 'stuck': True})
    if isinstance(items, list) and items and x.get('cond_role') != 'screen':   # cond_role 'screen' = 선은 화면용일 뿐이라고 판단이 밝힘
        w = from_cond(x.get('cond'), x.get('target'))
        if w is None:
            if isinstance(x.get('cond'), dict) and x['cond'].get('type'):
                rows.append({'text': '걸어 둔 선', 'ok': None, 'now': '코드가 잴 수 없는 조건', 'asof': None, 'stuck': True})
        elif not covered(w, items):
            c = one(w, x, F)
            rows.append({**c, 'text': '걸어 둔 선 — ' + c['text']})
    c = released(x, F)   # 풀림 조건은 판단 뒤 한 번도 '안 닿음'이 확인돼야 함(하나라도 맞으면 풀림) — 사는 조건이 기다리는 발표와 무관
    if c:
        rows.append({**c, 'text': '풀림 조건에 안 닿음 — ' + c['text'], 'ok': None if c['ok'] is None else not c['ok'], 'release': True})
    if x.get('release_note') and not x.get('release_verify'):
        rows.append({'text': '글로 적은 풀림 조건', 'ok': None, 'now': '코드가 잴 수 없어 사람이 확인', 'asof': None, 'free': True})
    if not isinstance(items, list) or not items:
        rows.append({'text': '함께 약속한 조건', 'ok': None, 'now': '코드가 확인할 모양으로 적혀 있지 않음', 'asof': None})
    else:
        rows = [one(v, x, F) for v in items] + rows
    if HAND and hand_why(x, F):
        # 이익 추정은 원천이 하나고, 이동평균·고점·비중은 옛 일봉 하나나 여러 종목의 종가에 걸려 있어 틀린 자료 하나로 답이 바뀔 수 있음(12/22~23 아스트라 17~21차)
        # → 이런 장은 코드가 매매 글을 내지 않는다. 나머지가 다 맞으면 협의체에 넘기고, 협의체가 확인해 정한 가격의 새 장·새 판단으로 낸다. 장에 적힌 어떤 표시도 이 줄을 열지 못함
        rows.append({'text': '협의체가 직접 확인', 'why': hand_why(x, F), 'ok': None, 'now': EST_ASK, 'asof': None, 'hand': True})
    oks = [r['ok'] for r in rows]
    ok = False if False in oks else True if oks and all(o is True for o in oks) else None
    unk = [r for r in rows if r['ok'] is None]
    late = ok is None and all(any(w in str(z['now']) for w in LATE) for r in unk for z in _unk(r))
    return {'ok': ok, 'late': late, 'stuck': [r['text'] for r in rows if r.get('stuck')], 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True],
            'safe': [SAY_LINT if r['text'].startswith('글과 확인') else '사람이 확인할 조건이 남음' if _free(r) else f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True]}


DAYS_KO = {'이틀': 2, '사흘': 3, '나흘': 4, '닷새': 5, '엿새': 6, '이레': 7, '여드레': 8, '아흐레': 9, '열흘': 10, '(?:두|양) ?거래일': 2, '세 ?거래일': 3, '네 ?거래일': 4, '다섯 ?거래일': 5}


def lint(x):
    """verify 칸 모양 검사 — 문제 글 목록(빈 목록이면 통과)."""
    bad = []

    def walk(v):
        if not isinstance(v, dict):
            bad.append('항목이 글')
            return
        ty = v.get('type')
        need = {'close': ('ticker', 'op', 'value'), 'ma': ('ticker', 'ma', 'op', 'pct'), 'from_high': ('ticker', 'pct'), 'roll_high': ('ticker', 'window'),
                'rev': ('ticker', 'want'), 'eps': ('ticker', 'days', 'op', 'value'), 'ind': ('series', 'op', 'value'), 'held': ('ticker',),
                'not_held': ('ticker',), 'weight': ('ticker', 'op', 'value'), 'any': ('of',), 'all': ('of',), 'human': ('text',), 'released': ('series', 'period'), 'stance': ('is',)}.get(ty)
        if need is None:
            bad.append(f'모르는 type {ty}')
            return
        miss = [k for k in need if v.get(k) in (None, '', [])]
        if miss:
            bad.append(f"{ty}: {'·'.join(miss)} 없음")
        if 'op' in need and v.get('op') not in OPS:
            bad.append(f'{ty}: op 틀림')
        if ty == 'rev' and v.get('want') not in ('up', 'down'):
            bad.append('rev: want는 up|down')
        if ty == 'released' and not (re.match(r'^[a-z]+:\S+$', str(v.get('series'))) and re.match(r'^\d{4}-\d\d-\d\d$', str(v.get('period')))):
            bad.append('released: series는 fred:이름, period는 YYYY-MM-DD')
        if ty == 'released' and v.get('due'):
            try:
                due_ts(v)
            except (TypeError, ValueError):
                bad.append('released: due 날짜가 틀림')
        if ty == 'ind' and v.get('series') not in IND_KO:
            bad.append('ind: 모르는 지표')
        odd = sorted(k for k in v if ty in ('any', 'all') and k not in ('type', 'of', 'text', 'note'))
        if odd:   # 안에 든 조건을 다른 칸에 적으면 아무도 못 봄(12/23 페이블)
            bad.append(f"{ty}: 모르는 칸 {'·'.join(odd)}")
        for s in v.get('of') or []:
            walk(s)
    items = x.get('verify')
    if not isinstance(items, list) or not items:
        return ['verify 칸 없음 — 매수·매도 알림으로 나갈 수 없음']
    for v in items:
        walk(v)
    text = ' '.join(str(x.get(k) or '') for k in ('action', 'label')) + ' ' + str((x.get('cond') or {}).get('text') if isinstance(x.get('cond'), dict) else '')
    L_ = list(leaves(items))
    if not x.get('stance_gate'):
        bad.append('stance_gate 없음 — 어느 대세에서 하는 행동인지')
    if x.get('release_note') and not x.get('release_verify'):
        bad.append('풀림 조건이 글뿐 — release_verify로 적거나 지움')
    try:
        if x.get('until'):
            dt.date.fromisoformat(str(x['until'])[:10])
    except ValueError:
        bad.append('until 날짜가 틀림')
    for v in x.get('release_verify') or []:
        walk(v)
    if len({bool(_KR.match(str(v.get('ticker') or '').upper())) for v in leaves(x.get('release_verify')) if v.get('type') in PX}) > 1:   # 어느 날끼리 짝인지 정할 수 없음(12/22 아스트라 8차)
        bad.append('풀림 조건에 한국과 미국 종가가 섞임 — 트리거를 둘로 나눔')
    if est_mixed(_rel_items(x)):
        bad.append(EST_MIX)
    if any(v.get('type') == 'released' and not v.get('due') for v in leaves(x.get('release_verify'))):
        bad.append('풀림 조건의 released에 due(발표 예정 때)가 없음')
    if any(v.get('type') == 'any' and any(z.get('type') == 'released' for z in leaves(v.get('of'))) for v in leaves(x.get('release_verify'))):
        bad.append('풀림 조건 안의 또는(any)에 발표를 넣을 수 없음 — 발표마다 release_verify 한 줄씩(all로) 적음')
    for v in leaves(items):
        if v.get('type') == 'any':
            ks = {z.get('type') for z in leaves(v.get('of'))} - {'all', 'any'}
            if 'released' in ks and ks != {'released'}:   # 발표 없는 갈래가 하나라도 있으면 발표 전에 통과함
                bad.append('또는(any)의 갈래에 발표와 다른 조건을 섞음 — 발표끼리만 또는으로 묶고 다른 조건은 밖에 적거나 트리거를 나눔')
    say = x.get('say') if isinstance(x.get('say'), dict) else {}
    for k in ('hit', 'past'):   # 단계 말이 할 일과 다른 크기를 말하면 어느 쪽이 맞는지 모름
        if amounts(say.get(k)) - amounts(x.get('action')):
            bad.append(f"say.{k}의 크기가 action과 다름")
    if x.get('cond_role') != 'screen':   # '또는' 안에만 든 약속은 약속으로 치지 않음. 갈래마다 다른 약속이면 판단이 cond_role로 밝힘
        L_ = list(must(items))
    if not any(v.get('type') == 'human' for v in must(items)):   # 글에 적은 약속이 구조에 빠지면 막음(12/22 오발동의 원인). human이 있으면 어차피 늘 '모름'
        own = {norm(k) for k in re.split(r'[·,/ ]+', str(x.get('target') or '')) if k}   # 약속은 그 종목 조건에 적혀야 함 — 다른 종목의 이틀을 빌려 쓰지 않게
        px = [v for v in L_ if v.get('type') in ('close', 'ma', 'from_high', 'roll_high') and str(v.get('days') or 1).isdigit()]
        said = {k for part in ('action', 'label') for c in _clauses(x.get(part), own) if re.search(r'이틀|연속|유지|안착', c) for k in own if k.upper() in c.upper()} if len(own) > 1 else set()
        if len(own) > 1 and not said and re.search(r'이틀|\d+ ?(?:거래)?일 ?(?:연속|유지|안착)|연속', text):
            said = own   # 어느 종목의 이틀인지 안 적었으면 모두
        mine = [v for v in px if norm(v.get('ticker')) in (said or own)]   # 대상이 둘이면 '이틀'이라고 적은 그 종목. 그 종목의 가격 조건이 없으면 다른 종목 것으로 대신하지 않음
        if any(not any(norm(v.get('ticker')) == k for v in (px if len(said) < 2 else [v for v in must(items) if v.get('type') in PX])) for k in said):
            bad.append("글에는 '며칠 연속'인 종목이 있는데 그 종목의 종가 조건이 verify에 없음")
        days = min([int(v.get('days') or 1) for v in mine] or [1])
        said_n = [int(m[1]) for m in re.finditer(r'(\d+) ?(?:거래)?일 ?(?:간 |동안 )?(?:연속|연달아|유지|안착)', text)]
        said_n += [int(m[1]) for m in re.finditer(r'(?:연속|연달아) ?(\d+) ?(?:거래)?일(?!선| ?이동| ?평균| ?이평)', text)]
        said_n += [n for w, n in DAYS_KO.items() if re.search('(?<![가-힣])' + w, text)]
        want = max(said_n + [2 if re.search(r'연속|연달아', text) else 1])
        if len([1 for _ in re.finditer(r'연속|연달아', text)]) and not said_n:   # 며칠인지 모르는 '연속'은 어림하지 않음
            bad.append("글에 '연속'이 있는데 며칠인지 읽지 못함 — '종가 3일 연속'처럼 숫자로 적음")
        if days < want:
            bad.append(f"글에는 '며칠 연속'({want}일)이 있는데 verify의 종가 조건 days가 모자람")
        if re.search(r'상향|하향|추정|EPS', text) and not any(v.get('type') in ('rev', 'eps') and (norm(v.get('ticker')) in own or not own) for v in L_):
            bad.append('글에는 이익 추정 조건이 있는데 verify에 없음')
        M_ = list(must(items))   # 두 종목을 함께 말했으면 '또는' 갈래로는 둘 다 지켰다고 못 함
        parts = [str(x.get('action') or ''), str(x.get('label') or ''), str((x.get('cond') or {}).get('text') or '') if isinstance(x.get('cond'), dict) else '']
        for c in [c for p_ in parts for c in _clauses(p_, own)]:   # 칸마다 따로 — label의 약속이 action의 종목을 빌리지 않게. '하향>상향'이라고 적고 상향을 재는 것
            c_ = re.sub(r'\s', '', c).replace('상향<하향', '하향>상향').replace('하향<상향', '상향>하향')
            way = 'down' if re.search(r'하향(이|수가)?(>|상향보다많|우세)|순하향', c_) else 'up' if re.search(r'상향(이|수가)?(>|하향보다많|우세)|순상향', c_) else None
            named = {k for k in own if k in c.upper()}   # 종목을 적었으면 그 종목마다, 안 적었으면 대상 가운데
            who = named or own
            E_ = M_ if len(own) > 1 else L_
            m_ = re.search(r'(하향|상향|추정|EPS)([^0-9→,·]{0,8})(\d[\d.]*)%(?!→|씩?만?(?:줄|팔|사|담|덜|늘|매|옮))', c_.split('면')[0])   # '…이면 50% 줄이자'의 50%는 할 일의 크기
            if m_:   # 숫자와 방향까지 — '하향 −5%'라고 적고 −1%나 +5%를 재는 것
                neg, op_ = _eps_way(m_, c_.split('면')[0][m_.end():])
                if op_ is None:   # 부등호 하나만 잘못 적어도 반대로 울림 — 방향을 모르면 통과시키지 않음(12/22 아스트라 10차)
                    bad.append("글의 이익 추정 %가 오르는 쪽인지 내리는 쪽인지 읽지 못함 — '상향 5% 이상'·'하향 5% 이상'처럼 적음")
                    continue
                same = lambda v: abs(abs(float(v.get('value') or 0)) - float(m_[3].rstrip('.'))) < 1e-9 and (float(v['value']) < 0) == neg and v.get('op') in op_
                if not all(any(v.get('type') == 'eps' and norm(v.get('ticker')) == k and same(v) for v in E_) for k in who):
                    bad.append('글에는 이익 추정이 몇 % 바뀌는 조건이 있는데 같은 방향·숫자의 eps가 verify에 없음')
            if len(own) > 1 and not named and re.search(r'상향|하향|추정|EPS', c_):   # 어느 종목 이야기인지 코드는 모름 — 한 종목 것만 재고 지나가지 않게
                bad.append('대상이 둘인데 이익 추정 조건에 종목이 안 적힘 — 어느 종목의 추정인지 적음')
                continue
            if not way and '상향' in c_ and '하향' in c_:
                bad.append('글의 추정 방향을 읽지 못함 — 하향>상향 또는 상향>하향으로 적음')
            if len(own) > 1 and re.search(r'상향|하향|추정|EPS', c_) and not all(any(v.get('type') in ('rev', 'eps') and norm(v.get('ticker')) == k for v in E_) for k in named):
                bad.append('글에 적은 종목의 이익 추정 조건이 verify에 없음')
            if way and not all(any(v.get('type') == 'rev' and v.get('want') == way and norm(v.get('ticker')) == k for v in E_) for k in who):
                bad.append(f"글의 추정 방향({'하향' if way == 'down' else '상향'} 우세)과 verify의 rev가 다름")
        if re.search(r'(PCE|FOMC|실적|CPI|고용) ?(발표 )?(뒤|후)', text) and not any(v.get('type') == 'released' for v in L_):
            bad.append("글에는 '발표 뒤'가 있는데 verify에 released(실제 발표 확인)가 없음")
        if re.search(r'\d+/\d+ ?종가에', text) and not any(v.get('since') and v.get('until') for v in L_):
            bad.append("글에는 '그날 종가에'가 있는데 verify에 since·until이 둘 다 없음")
    return bad
