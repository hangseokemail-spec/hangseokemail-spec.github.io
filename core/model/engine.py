#!/usr/bin/env python3
"""Seok's Bridge 모델 포트 엔진 (토큰 0, 코드만).

하는 일
  1. 새 주문 받기:   core/bridge/orders/<날짜>.json 의 주문을 state.json 대기 주문으로 옮긴다(비중 → 주식 수 계산).
  2. 거래일마다:     배당 반영 → 대기 주문 체결(시가·지정가) → 종가 평가 → 조건 주문 판정(다음 장 시가 주문으로 바꿈).
  3. 기록:           nav.json(모델 둘 + S&P 500·나스닥 100), trades.jsonl(추가만), state.json,
                     holdings.json(날마다 보유·들고 난 종목·이유 — holdings.py, 덧붙이기만).

체결 규칙 (PLAN 7절, 바꾸면 Brief '모델 규칙'도 같이 고친다)
  - 시장가: 다음 정규장 시가. 지정가 매수: 시가 ≤ 지정가면 시가, 아니면 저가 ≤ 지정가면 지정가. 지정가 매도는 반대.
  - 비용: 거래 금액의 0.05%.
  - 조건 주문은 종가로 판정하고 다음 거래일 시가에 집행한다(손절 포함).
  - 배당은 배당락일에 그 전날 보유 주식 수만큼 현금으로 넣는다. 지수(SPY·QQQ)는 배당을 그날 종가로 재투자한다.
  - 시세는 야후 일봉(분할 반영, 배당 미반영 종가). 배당·분할은 이벤트로 따로 반영.

사용: python3 core/model/engine.py            (실행)
      python3 core/model/engine.py --dry      (파일 쓰지 않고 결과만 출력)
"""
import json, math, os, sys, time, glob, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MD = os.path.join(ROOT, 'core', 'model')
OD = os.path.join(ROOT, 'core', 'bridge', 'orders')
NY = ZoneInfo('America/New_York')
COST = 0.0005
BENCH = {'spy': 'SPY', 'qqq': 'QQQ'}
DRY = '--dry' in sys.argv


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def jsave(p, obj):
    if DRY:
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


# ---------------------------------------------------------------- 휴장일
CAL = jload(os.path.join(ROOT, 'core', 'calendar.json'))['us']


def is_open(d):
    return d.weekday() < 5 and d.isoformat() not in CAL['closed']


def next_open(d):
    d = d + dt.timedelta(days=1)
    while not is_open(d):
        d += dt.timedelta(days=1)
    return d


def close_time(d):
    hm = CAL['half_close'] if d.isoformat() in CAL.get('half_days', []) else CAL['close']
    h, m = map(int, hm.split(':'))
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=NY)


# ---------------------------------------------------------------- 시세
_px = {}


def bars(t, start):
    """야후 일봉: {날짜: {o,h,l,c}}, 배당 {날짜: 금액}, 분할 {날짜: 비율}. 끝난 거래일만."""
    if t in _px:
        return _px[t]
    p1 = int(dt.datetime.combine(START - dt.timedelta(days=420), dt.time(), tzinfo=NY).timestamp())  # 이동평균용 여유
    p2 = int(time.time()) + 86400
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}'
           '&interval=1d&events=div%2Csplits&includePrePost=false')
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            r = json.load(urllib.request.urlopen(req, timeout=30))['chart']['result'][0]
            break
        except Exception as e:  # noqa
            last = e
            time.sleep(3)
    else:
        raise RuntimeError(f'{t} 시세를 못 받음: {last}')
    q = r['indicators']['quote'][0]
    now = dt.datetime.now(NY)
    out = {}
    for i, ts in enumerate(r.get('timestamp') or []):
        d = dt.datetime.fromtimestamp(ts, NY).date()
        if not is_open(d) or now < close_time(d) + dt.timedelta(minutes=20):
            continue
        o, h, l, c = (q[k][i] for k in ('open', 'high', 'low', 'close'))
        if None in (o, h, l, c):
            continue
        out[d.isoformat()] = {'o': round(o, 4), 'h': round(h, 4), 'l': round(l, 4), 'c': round(c, 4)}
    ev = r.get('events') or {}
    div = {dt.datetime.fromtimestamp(int(k), NY).date().isoformat(): v['amount'] for k, v in (ev.get('dividends') or {}).items()}
    spl = {dt.datetime.fromtimestamp(int(k), NY).date().isoformat(): v['numerator'] / v['denominator'] for k, v in (ev.get('splits') or {}).items()}
    _px[t] = (out, div, spl)
    return _px[t]


# ---------------------------------------------------------------- 상태
def load_state():
    st = jload(os.path.join(MD, 'state.json'))
    if st:
        return st
    cfg = jload(os.path.join(MD, 'models.json'))
    base = cfg['base']
    st = {'base': base, 'last_date': base['date'], 'seen_orders': [], 'models': {}, 'bench': {}}
    for m in cfg['models']:
        st['models'][m['id']] = {'cash': base['cash'], 'pos': {}, 'orders': []}
    return st


def nav_of(m, close):
    return m['cash'] + sum(p['sh'] * close[t] for t, p in m['pos'].items())


def last_close(t, upto):
    b = bars(t, START)[0]
    ks = [k for k in b if k <= upto]
    return b[max(ks)]['c'] if ks else None


def ingest_orders(st, trades):
    """core/bridge/orders/*.json 에서 아직 안 받은 주문을 대기 주문으로."""
    for f in sorted(glob.glob(os.path.join(OD, '*.json'))):
        doc = jload(f)
        key = os.path.basename(f)
        if key in st['seen_orders']:
            continue
        asof = doc['asof']  # 판단에 쓴 마지막 미국 종가 날짜
        elig = next_open(dt.date.fromisoformat(asof)).isoformat()
        for o in doc['orders']:
            m = st['models'][o['model']]
            o = dict(o)
            o.setdefault('type', 'market')
            o['eligible'] = max(elig, o.get('not_before') or elig)
            o['edition'] = doc['edition']
            o['status'] = 'open'
            if o.get('cancel'):
                m['orders'] = [x for x in m['orders'] if x['id'] != o['cancel']]
                continue
            if o['side'] == 'buy' and 'w' in o and 'shares' not in o and not o.get('cond'):
                close = {t: last_close(t, asof) for t in set(list(m['pos']) + [o['t']])}
                nav = nav_of(m, close)
                ref = o.get('limit') or close[o['t']]
                o['shares'] = max(0, math.floor(o['w'] * nav / ref))
            m['orders'].append(o)
        st['seen_orders'].append(key)


def cond_hit(c, d, ctx):
    k = c['kind']
    if k in ('close_below', 'close_above'):
        px = bars(c['t'], START)[0].get(d)
        if not px:
            return False
        return px['c'] < c['level'] if k == 'close_below' else px['c'] > c['level']
    if k in ('sma_below', 'sma_above'):
        b = bars(c['t'], START)[0]
        ks = sorted(x for x in b if x <= d)[-c['n']:]
        if len(ks) < c['n'] or d not in b:
            return False
        sma = sum(b[x]['c'] for x in ks) / len(ks)
        return b[d]['c'] < sma if k == 'sma_below' else b[d]['c'] > sma
    if k == 'nav_dd_ge':  # 모델 총자산이 고점 대비 value% 이상 빠짐
        h = ctx['nav_hist'].get(ctx['mid']) or []
        return bool(h) and (1 - h[-1] / max(h)) * 100 >= c['value']
    if k == 'picker_band':
        return ctx.get('top_band') in c['bands'] and ctx.get('asof') == d
    if k == 'wind_pct_ge':
        return ctx.get('wind_pct') is not None and ctx.get('wind_asof') == d and ctx['wind_pct'] >= c['value']
    if k in ('wind_score_ge', 'wind_score_le'):
        v = ctx.get('wind_score')
        if v is None or ctx.get('wind_asof') != d:
            return False
        return v >= c['value'] if k == 'wind_score_ge' else v <= c['value']
    if k == 'wind_pct_le':
        return ctx.get('wind_pct') is not None and ctx.get('wind_asof') == d and ctx['wind_pct'] <= c['value']
    return False


def market_ctx():
    ctx = {}
    mt = jload(os.path.join(ROOT, 'chart', 'data', 'market_turn.json'), {}) or {}
    tr = mt.get('turn') or {}
    ctx['top_band'], ctx['asof'] = tr.get('top_band'), tr.get('asof')
    # 장중에 만든 Picker 판은 쓰지 않는다(O-hq-시세판정점검 12/1: 11/30 뉴욕 15:04에 만든 판이 asof만 그날이라 07:25 엔진이 그 띠로 판정함).
    # 만든 시각이 그날 미국 마감 + 3분 전이면 asof를 비워 그날 판정을 다음 실행으로 미룬다(Picker 조건이 걸려 있을 때만 그날 전체가 미뤄짐).
    made = mt.get('made') or tr.get('made') or (jload(os.path.join(ROOT, 'chart', 'data', 'top10.json'), {}) or {}).get('made')
    if ctx['asof'] and made:
        try:
            mdt = dt.datetime.fromisoformat(str(made).replace('Z', '+00:00'))
            if mdt < close_time(dt.date.fromisoformat(ctx['asof'])) + dt.timedelta(minutes=3):
                print(f"Picker 판이 장중(만든 때 {made})이라 {ctx['asof']} Picker 판정은 미룸")
                ctx['picker_intraday'], ctx['asof'] = made, None
        except ValueError:
            pass
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'tools'))
        import ghfetch  # Pages가 막혀도 GitHub API로 읽는다(O-hq-5)
        # 2026-12-01: github.io 풍향계가 404라 seoks.app(Cloudflare)을 먼저 읽는다. 묶음(core/bridge/bundle.py)과
        # 같은 곳을 읽게 SEOKS_SITE 하나로 묶음(Bridge 편지 12/1 1번 대안 나 — 둘이 다른 곳을 읽어 묶음은 '정상', 엔진은 '값 없음'이던 것)
        site = os.environ.get('SEOKS_SITE', 'https://seoks.app').rstrip('/')
        try:
            req = urllib.request.Request(f'{site}/seoks/data/wind.json', headers={'User-Agent': 'seoks-engine'})
            w = json.load(urllib.request.urlopen(req, timeout=40))
        except Exception:  # noqa
            w = ghfetch.get_json('https://hangseokemail-spec.github.io/seoks/data/wind.json')
        ctx['wind_pct'], ctx['wind_asof'], ctx['wind_score'] = w['pct3y'][-1], w['dates'][-1], w['w'][-1]
    except Exception as e:  # noqa
        ctx['wind_error'] = f'{type(e).__name__}: {e}'[:200]
    return ctx


def trade(trades, mid, m, d, o, sh, px, why):
    val = sh * px
    fee = round(val * COST, 2)
    if o['side'] == 'buy':
        p = m['pos'].setdefault(o['t'], {'sh': 0, 'cost': 0.0, 'since': d})
        p['cost'] = (p['cost'] * p['sh'] + val) / (p['sh'] + sh)
        p['sh'] += sh
        m['cash'] -= val + fee
        pnl = None
    else:
        p = m['pos'][o['t']]
        pnl = round((px - p['cost']) * sh - fee, 2)
        p['sh'] -= sh
        m['cash'] += val - fee
        if p['sh'] <= 0:
            del m['pos'][o['t']]
    trades.append({'date': d, 'model': mid, 't': o['t'], 'side': o['side'], 'shares': sh, 'price': round(px, 4),
                   'value': round(val, 2), 'fee': fee, 'pnl': pnl, 'type': o['type'], 'order': o['id'],
                   'edition': o.get('edition'), 'reason': o.get('reason', ''), 'links': o.get('links', []), 'note': why})


def fill_day(st, d, trades):
    for mid, m in st['models'].items():
        if mid in RETIRED and d > RETIRED[mid]:
            continue
        # 배당(그 전날 보유분)
        for t, p in list(m['pos'].items()):
            _, div, spl = bars(t, START)
            if d in spl:
                p['sh'] = round(p['sh'] * spl[d], 6)
                p['cost'] /= spl[d]
            if d in div:
                amt = round(div[d] * p['sh'], 2)
                m['cash'] += amt
                trades.append({'date': d, 'model': mid, 't': t, 'side': 'div', 'shares': p['sh'], 'price': div[d],
                               'value': amt, 'fee': 0, 'pnl': None, 'type': 'dividend', 'order': None, 'reason': '배당'})
        # 매도 먼저, 그다음 매수
        live = [o for o in m['orders'] if o['status'] == 'open' and not o.get('cond') and o['eligible'] <= d]
        for o in sorted(live, key=lambda x: x['side'] != 'sell'):
            b = bars(o['t'], START)[0].get(d)
            if not b:
                continue
            px = None
            if o['type'] == 'market':
                px, why = b['o'], '시가 체결'
            elif o['side'] == 'buy':
                if b['o'] <= o['limit']:
                    px, why = b['o'], '시가가 지정가 아래라 시가 체결'
                elif b['l'] <= o['limit']:
                    px, why = o['limit'], '지정가 체결'
            else:
                if b['o'] >= o['limit']:
                    px, why = b['o'], '시가가 지정가 위라 시가 체결'
                elif b['h'] >= o['limit']:
                    px, why = o['limit'], '지정가 체결'
            if px is None:
                continue
            if o['side'] == 'sell':
                held = m['pos'].get(o['t'], {}).get('sh', 0)
                sh = held if o.get('shares') in (None, 'all') else min(int(o['shares']), held)
                if o.get('frac'):
                    sh = math.floor(held * o['frac'])
                if sh <= 0:
                    o['status'] = 'void'
                    continue
            else:
                sh = int(o['shares'])
                need = sh * px * (1 + COST) - m['cash']
                if need > 0:  # 현금이 모자라면 현금성 ETF(SGOV 등)를 그날 시가로 팔아 메운다
                    for ct in [c for c in CASH_LIKE if c in m['pos'] and c != o['t']]:
                        cb = bars(ct, START)[0].get(d)
                        if not cb or need <= 0:
                            continue
                        n = min(m['pos'][ct]['sh'], math.ceil(need / (cb['o'] * (1 - COST))))
                        so = {'t': ct, 'side': 'sell', 'type': 'market', 'id': o['id'] + '-fund', 'edition': o.get('edition'),
                              'reason': f"{o['t']} 매수 자금 마련(현금성 자산 매도)"}
                        trade(trades, mid, m, d, so, n, cb['o'], '시가 체결')
                        need = sh * px * (1 + COST) - m['cash']
                afford = math.floor(m['cash'] / (px * (1 + COST)))
                if sh > afford:
                    sh, why = afford, why + f" · 현금 부족으로 {o['shares']}주 → {afford}주"
                if sh <= 0:
                    o['status'] = 'void'
                    continue
            trade(trades, mid, m, d, o, sh, px, why)
            o['status'] = 'filled'
            o['filled'] = d
        # 기한 지난 지정가
        for o in m['orders']:
            if o['status'] == 'open' and o.get('valid_until') and o['valid_until'] < d:
                o['status'] = 'expired'


def cond_text(c):
    """조건 주문의 조건을 사람 말로(보유 변화 이유창에 그대로 보인다 — O-bridge-보유변화)."""
    k, f = c.get('kind'), lambda x: f'{x:,.2f}'
    return {
        'close_below': lambda: f"{c.get('t')} 종가가 ${f(c['level'])} 아래로 내려감",
        'close_above': lambda: f"{c.get('t')} 종가가 ${f(c['level'])} 위로 올라감",
        'sma_below': lambda: f"{c.get('t')} 종가가 {c.get('n')}일 이동평균 아래로 내려감",
        'sma_above': lambda: f"{c.get('t')} 종가가 {c.get('n')}일 이동평균 위로 올라섬",
        'nav_dd_ge': lambda: f"모델 총자산이 고점보다 {c.get('value')}% 이상 빠짐",
        'picker_band': lambda: f"Picker 위험 바늘이 '{'·'.join(c.get('bands') or [])}'",
        'wind_pct_ge': lambda: f"풍향계 방향 바늘 {c.get('value')} 이상",
        'wind_pct_le': lambda: f"풍향계 방향 바늘 {c.get('value')} 이하",
        'wind_score_ge': lambda: f"풍향계 점수 {c.get('value')} 이상",
        'wind_score_le': lambda: f"풍향계 점수 {c.get('value')} 이하",
    }.get(k, lambda: str(k))()


def trigger_day(st, d, ctx):
    nxt = next_open(dt.date.fromisoformat(d)).isoformat()
    for mid, m in st['models'].items():
        if mid in RETIRED and d > RETIRED[mid]:
            continue
        ctx['mid'] = mid
        for o in m['orders']:
            if o['status'] != 'open' or not o.get('cond'):
                continue
            if o['side'] == 'sell' and o['t'] not in m['pos']:
                continue
            # not_before 전에는 조건을 판정하지 않는다 — not_before 앞 거래일 종가부터 본다(11/30 리허설 6번, 먼저 발동해 그날 조건이 깨졌는데도 사는 함정)
            if o.get('not_before') and nxt < o['not_before']:
                continue
            if cond_hit(o['cond'], d, ctx):
                o['status'] = 'triggered'
                o['triggered'] = d
                n = {k: v for k, v in o.items() if k not in ('cond', 'status', 'triggered')}
                n.update({'id': o['id'] + '-go', 'type': 'market', 'eligible': max(nxt, o.get('not_before') or nxt), 'status': 'open',
                          'reason': f"[조건 발동 {d}: {cond_text(o['cond'])}] " + o.get('reason', '')})
                if n['side'] == 'buy' and 'w' in n:
                    close = {t: last_close(t, d) for t in set(list(m['pos']) + [n['t']])}
                    n['shares'] = max(0, math.floor(n['w'] * nav_of(m, close) / close[n['t']]))
                m['orders'].append(n)


def main():
    global START
    global CASH_LIKE
    global RETIRED
    cfg = jload(os.path.join(MD, 'models.json'))
    CASH_LIKE = cfg.get('cash_like', [])
    RETIRED = cfg.get('retired') or {}
    START = dt.date.fromisoformat(cfg['base']['date'])
    st = load_state()
    trades = []
    nav = jload(os.path.join(MD, 'nav.json')) or {'dates': [], 'spy': [], 'qqq': [], **{m['id']: [] for m in cfg['models']},
                                                    'expo': {m['id']: [] for m in cfg['models']}}
    # 지수 기준 주식 수
    if not st['bench']:
        for k, t in BENCH.items():
            c0 = bars(t, START)[0][cfg['base']['date']]['c']
            st['bench'][k] = {'sh': cfg['base']['cash'] / c0}
    if not nav['dates']:
        nav['dates'].append(cfg['base']['date'])
        for k in list(BENCH) + [m['id'] for m in cfg['models']]:
            nav[k].append(cfg['base']['cash'])
        for m in cfg['models']:
            nav['expo'][m['id']].append(0)
    ingest_orders(st, trades)
    # 은퇴 모델(models.json retired: {id: 은퇴일}) — 남은 대기·조건 주문은 체결하지 않고 void(12/3 Bridge 편지 ①: 은퇴한 m1·m2가 12/2 시가에 체결되던 문제)
    for mid, rd in (cfg.get('retired') or {}).items():
        for o in st['models'].get(mid, {}).get('orders', []):
            if o['status'] == 'open':
                o['status'] = 'void'
                o['void_why'] = f'은퇴({rd} 장 마감)'
    ctx = market_ctx()
    spy_days = sorted(k for k in bars('SPY', START)[0] if k > st['last_date'])
    for d in spy_days:
        # Picker·풍향계 조건이 걸려 있는데 그날 값이 아직 없으면, 그 날은 다음 실행에서 처리한다
        kinds = {o['cond']['kind'] for m in st['models'].values() for o in m['orders'] if o['status'] == 'open' and o.get('cond')}
        if ('picker_band' in kinds and (ctx.get('asof') or '') < d) or (kinds & {'wind_pct_ge', 'wind_pct_le', 'wind_score_ge', 'wind_score_le'} and (ctx.get('wind_asof') or '') < d):
            print(f'{d}: Picker·풍향계 값이 아직 없어 다음 실행에서 처리')
            if ctx.get('wind_error'):  # '아직 없음'과 '못 읽음'을 가른다(12/1 Bridge 편지 1번 대안 다 — 끝 코드 대신 눈에 띄는 경고: 저장·커밋이 끊기지 않게)
                print(f"경고 · 풍향계를 못 읽음({ctx['wind_error']}) — 값이 없는 게 아니라 읽기 실패다. SEOKS_SITE·seoks.app/seoks/data/wind.json 확인", file=sys.stderr)
                print(f"경고 · 풍향계를 못 읽음({ctx['wind_error']})")
            break
        fill_day(st, d, trades)
        for k, t in BENCH.items():
            _, div, _ = bars(t, START)
            c = bars(t, START)[0][d]['c']
            if d in div:
                st['bench'][k]['sh'] += st['bench'][k]['sh'] * div[d] / c
        nav['dates'].append(d)
        for k, t in BENCH.items():
            nav[k].append(round(st['bench'][k]['sh'] * bars(t, START)[0][d]['c'], 2))
        for mid, m in st['models'].items():
            close = {t: last_close(t, d) for t in m['pos']}
            v = nav_of(m, close)
            nav[mid].append(round(v, 2))
            stock = sum(p['sh'] * close[t] for t, p in m['pos'].items() if t not in cfg.get('cash_like', []))
            nav['expo'][mid].append(round(100 * stock / v, 1) if v else 0)
        ctx['nav_hist'] = nav
        trigger_day(st, d, ctx)
        st['last_date'] = d
    # 오늘 보유 평가(화면용)
    view = {'asof': st['last_date'], 'models': {}}
    for mid, m in st['models'].items():
        close = {t: last_close(t, st['last_date']) for t in m['pos']}
        v = nav_of(m, close)
        rows = []
        for t, p in sorted(m['pos'].items(), key=lambda kv: -kv[1]['sh'] * close[kv[0]]):
            val = p['sh'] * close[t]
            rows.append({'t': t, 'sh': p['sh'], 'cost': round(p['cost'], 4), 'px': close[t], 'value': round(val, 2),
                         'w': round(100 * val / v, 2), 'pnl': round(val - p['sh'] * p['cost'], 2),
                         'pnl_pct': round(100 * (close[t] / p['cost'] - 1), 2), 'since': p['since']})
        view['models'][mid] = {'nav': round(v, 2), 'cash': round(m['cash'], 2), 'cash_w': round(100 * m['cash'] / v, 2),
                               'pos': rows, 'orders': [o for o in m['orders'] if o['status'] == 'open']}
    # 가격 신선도(O-hq-시세판정점검 12/1): 엔진 날짜 = 끝난 마지막 미국 거래일(마감 + 20분)인가, 보유 종목 봉이 그날 있나
    now = dt.datetime.now(NY)
    exp = now.date()
    if not (is_open(exp) and now >= close_time(exp) + dt.timedelta(minutes=20)):
        exp -= dt.timedelta(days=1)
        while not is_open(exp):
            exp -= dt.timedelta(days=1)
    exp = exp.isoformat()
    miss = sorted({t for m in st['models'].values() for t in m['pos'] if st['last_date'] not in bars(t, START)[0]})
    view.update(expected=exp, stale=st['last_date'] < exp, missing_bars=miss)
    if ctx.get('picker_intraday'):
        view['picker_intraday'] = ctx['picker_intraday']
    if view['stale'] or miss:
        print(f"가격 묵음: 엔진 {st['last_date']} / 기대 {exp}" + (f" / 그날 봉 없음 {', '.join(miss)}" if miss else ''))
    # 토스증권 종가 교차 확인(두 번째 원천 — core/toss/read.py로만, 값은 바꾸지 않고 경고만. 없으면 건너뜀)
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'bridge'))
        import toss_brief
        px = {r['t']: r['px'] for m in view['models'].values() for r in m['pos']}
        bad = toss_brief.cross_check(px, st['last_date'])
        if bad is None:
            print('토스 교차 확인: 자료 없음 — 야후 그대로')
        else:
            print(f'토스 교차 확인({st["last_date"]}): {len(px)}종목 중 0.5% 넘게 다른 것 {len(bad)}개'
                  + (' — ' + ', '.join(f'{t} 야후 {a} · 토스 {b}' for t, a, b in bad) if bad else ''))
    except Exception as e:  # noqa
        print(f'주의 · 토스 교차 확인 못 함: {e}')
    st['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    if DRY:
        print(json.dumps(view, ensure_ascii=False, indent=1)[:3000])
        print('새 거래', len(trades), json.dumps(trades, ensure_ascii=False)[:1500])
        return
    jsave(os.path.join(MD, 'state.json'), st)
    jsave(os.path.join(MD, 'nav.json'), nav)
    jsave(os.path.join(MD, 'view.json'), view)
    if trades:
        with open(os.path.join(MD, 'trades.jsonl'), 'a', encoding='utf-8') as f:
            for t in trades:
                f.write(json.dumps(t, ensure_ascii=False) + '\n')
    # 보유 변화 장부(core/model/holdings.json) — 빠진 날만 덧붙인다. 실패해도 엔진은 끝까지(O-bridge-보유변화)
    try:
        import holdings
        n, _ = holdings.sync(cfg, nav['dates'], holdings.load_trades(), last_close, lambda t, d: bars(t, START)[2].get(d), st=st)
        print(f'보유 변화: 덧붙인 날 {n}')
    except Exception as e:  # noqa
        print(f'주의 · 보유 변화 장부를 못 씀: {e}')
    print(f"엔진 끝: 마지막 거래일 {st['last_date']}, 새 거래 {len(trades)}건")


START = None
CASH_LIKE = []
RETIRED = {}
if __name__ == '__main__':
    main()
