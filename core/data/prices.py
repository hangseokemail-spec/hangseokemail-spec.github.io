"""공동 시세 풀 읽기 함수 (O-hq-공동시세풀, 2026-12-01).

앱은 시세를 직접 받지 않고 이 파일의 두 함수만 쓴다.
    get_daily(tickers, since=None)      -> {종목: Bars}, 그리고 결과.meta(asof·stale·missing)
    get_quote(tickers, max_age_min=10)  -> {종목: {price, chg_pct, prev_close, time, volume, age_min, stale}}

- 풀 자리: $PRICE_POOL_DIR → $RUNNER_ROOT/data/prices → /srv/seoks/data/prices (서버). 서버 밖(클라우드 대화)에서는
  풀이 없으므로 allow_fetch=True(기본)면 야후에서 바로 받는다 — 결과 src='direct'로 표시.
- 가격 날짜 검사는 이 안에서 공통으로: 미국 종목은 core/calendar.json으로 '마지막으로 끝난 미국 거래일'(반일장 포함)과 비교,
  한국 종목은 평일·15:30+30분, 24시간 상품(환율·선물·코인)은 4일. 묵었으면 meta['stale']에 넣고 Bars.stale=True —
  앱은 판정을 미루거나 '묵음'으로 표시한다(묵은 값으로 새 판정을 내지 않는다).
- 풀은 pool.py(서버 작업 prices-*)만 쓴다. 이 파일은 읽기만(+ 풀 밖에서 받은 횟수를 misses/에 한 줄).
규칙 원본: core/data/PRICES.md
"""
import csv, datetime as dt, gzip, io, json, os, random, ssl, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0'  # 브라우저 흉내 긴 UA는 야후가 429(쿠키·crumb 요구) — 짧게
COLS = ['date', 'open', 'high', 'low', 'close', 'adjclose', 'volume', 'div', 'split']


def pool_dir():
    for p in (os.environ.get('PRICE_POOL_DIR'),
              os.path.join(os.environ['RUNNER_ROOT'], 'data', 'prices') if os.environ.get('RUNNER_ROOT') else None,
              os.path.join(os.environ['RUNNER_ROOT'], 'cache', 'prices') if os.environ.get('RUNNER_ROOT') else None,
              '/srv/seoks/data/prices', '/srv/seoks/cache/prices'):
        if p and os.path.isdir(p):
            return p
    return None


def now_kst():
    s = os.environ.get('PRICES_NOW')  # 시험용: '2026-12-01 06:30'
    if s:
        return dt.datetime.strptime(s, '%Y-%m-%d %H:%M').replace(tzinfo=KST)
    return dt.datetime.now(KST)


# ───────────── 달력 ─────────────
_CAL = None


def calendar():
    global _CAL
    if _CAL is None:
        for p in (os.path.join(HERE, '..', 'calendar.json'),
                  os.path.join(os.environ.get('RUNNER_HUB', ''), 'core', 'calendar.json')):
            if os.path.exists(p):
                _CAL = json.load(open(p, encoding='utf-8'))
                break
        else:
            _CAL = {}
    return _CAL


def _ny_offset(d):
    """미국 동부 UTC 차이(시간): 3월 둘째 일요일 ~ 11월 첫째 일요일은 -4, 아니면 -5."""
    y = d.year
    mar = dt.date(y, 3, 8); mar += dt.timedelta(days=(6 - mar.weekday()) % 7)
    nov = dt.date(y, 11, 1); nov += dt.timedelta(days=(6 - nov.weekday()) % 7)
    return -4 if mar <= d < nov else -5


def us_open(d):
    us = calendar().get('us', {})
    return d.weekday() < 5 and d.isoformat() not in us.get('closed', {})


def us_close_kst(d):
    """그 미국 거래일의 마감 시각(KST)."""
    us = calendar().get('us', {})
    half = d.isoformat() in (us.get('half_days') or us.get('half') or {})
    hm = us.get('half_close', '13:00') if half else us.get('close', '16:00')
    h, m = map(int, hm.split(':'))
    return (dt.datetime(d.year, d.month, d.day, h, m) - dt.timedelta(hours=_ny_offset(d))).replace(tzinfo=dt.timezone.utc).astimezone(KST)


# 굳는 시각표(core/data/settle.py · SETTLE.md — 12/12 석스님 "시각 제대로 정리해서 이런 문제 안 생기게").
# VIX 16:15 ET, 금리 지수 15:00 ET, 선물·달러인덱스 17:00 ET, 주식 16:00 ET — 굳기 전 봉은 그 날짜 종가로 받지 않는다.
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settle as SETTLE  # noqa: E402
VIX_FAMILY = SETTLE.VIX_FAMILY
VIX_SETTLE_GRACE = 20   # 마감(16:00) 뒤 분 = 정산 16:15 + 5분


def settle_grace(sym, default=10):
    """그 종목의 '그날 봉이 끝났다'고 볼 미국 마감(16:00 ET) 뒤 분 — last_us_session용. VIX 계열은 정산 + 5분."""
    return VIX_SETTLE_GRACE if str(sym).upper() in VIX_FAMILY else default


def last_us_session(now=None, grace_min=15):
    """마감 뒤 grace_min분이 지나 '끝난' 마지막 미국 거래일."""
    now = now or now_kst()
    d = (now - dt.timedelta(hours=14)).date() + dt.timedelta(days=1)
    for _ in range(10):
        if us_open(d) and now >= us_close_kst(d) + dt.timedelta(minutes=grace_min):
            return d
        d -= dt.timedelta(days=1)
    return d


def us_market_open(now=None):
    now = now or now_kst()
    d = (now - dt.timedelta(hours=14)).date() + dt.timedelta(days=1)
    us = calendar().get('us', {})
    for dd in (d, d - dt.timedelta(days=1)):
        if us_open(dd):
            c = us_close_kst(dd)
            half = dd.isoformat() in (us.get('half_days') or us.get('half') or {})
            o = c - (dt.timedelta(hours=3, minutes=30) if half else dt.timedelta(hours=6, minutes=30))
            if o <= now <= c:
                return True
    return False


def market_of(sym):
    s = sym.upper()
    if s.endswith(('.KS', '.KQ')) or s in ('^KS11', '^KQ11', '^KS200'):
        return 'kr'
    if s.endswith(('=X', '=F', '-USD')) or s in ('DX-Y.NYB',):
        return '24h'
    if s.startswith('^') and s not in ('^GSPC', '^IXIC', '^DJI', '^NDX', '^RUT', '^SOX', '^VIX', '^TNX', '^FVX', '^TYX', '^IRX'):
        return 'other'
    if '.' in s and not s.endswith(('-A', '-B')) and s.split('.')[-1] in ('T', 'HK', 'L', 'PA', 'DE', 'TO', 'AX', 'SS', 'SZ', 'TW'):
        return 'other'
    return 'us'


def expected_date(sym, now=None):
    """이 종목의 마지막 봉이 적어도 이 날짜여야 '안 묵음'."""
    now = now or now_kst()
    m = market_of(sym)
    if str(sym).upper() in VIX_FAMILY:
        return last_us_session(now, grace_min=VIX_SETTLE_GRACE)
    if m == 'us':
        return last_us_session(now)
    if m == 'kr':
        d = now.date() if now.hour * 60 + now.minute >= 16 * 60 else now.date() - dt.timedelta(days=1)
        kr = calendar().get('kr', {}).get('closed', {})
        while d.weekday() >= 5 or d.isoformat() in kr:
            d -= dt.timedelta(days=1)
        return d
    return now.date() - dt.timedelta(days=4)


# ───────────── 야후 ─────────────
def _ctx():
    ca = os.environ.get('SSL_CERT_FILE') or ('/root/.ccr/ca-bundle.crt' if os.path.exists('/root/.ccr/ca-bundle.crt') else None)
    return ssl.create_default_context(cafile=ca) if ca else None


def http_json(url, timeout=30, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=timeout, context=_ctx()) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 404):
                break
            time.sleep((2 + 3 * i) if e.code == 429 else (1 + i) + random.random())
        except Exception as e:  # 연결 끊김 등
            last = e
            time.sleep(1 + i + random.random())
    raise RuntimeError(f'{url.split("?")[0][-40:]}: {last}')


def yahoo_daily(sym, start=None, hosts=('query2', 'query1')):
    """야후 v8 일봉: 분할 반영 OHLC(close) + 조정가(adjclose, 분할·배당) + 배당·분할. 끝나지 않은 오늘 봉은 뺀다.
    반환 [{'date','open','high','low','close','adjclose','volume','div','split'}], meta"""
    p1 = int(dt.datetime.combine(start or dt.date(1985, 1, 1), dt.time(), dt.timezone.utc).timestamp())
    p2 = int(time.time()) + 86400
    q = urllib.parse.urlencode({'period1': p1, 'period2': p2, 'interval': '1d', 'events': 'div,split',
                                'includeAdjustedClose': 'true'})
    j, err = None, None
    for host in hosts:  # 한 곳이 429면 다른 곳
        try:
            j = http_json(f'https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?{q}', tries=2)
            break
        except Exception as e:
            err = e
    if j is None:
        raise RuntimeError(str(err))
    res = (j.get('chart') or {}).get('result') or []
    if not res:
        raise RuntimeError(f'{sym}: 빈 응답 {((j.get("chart") or {}).get("error") or {}).get("code", "")}')
    r = res[0]; meta = r.get('meta', {})
    ts = r.get('timestamp') or []
    qd = (r.get('indicators', {}).get('quote') or [{}])[0]
    adj = ((r.get('indicators', {}).get('adjclose') or [{}])[0]).get('adjclose') or [None] * len(ts)
    off = meta.get('gmtoffset', 0) or 0
    ev = r.get('events') or {}
    divs, splits = {}, {}
    for e in (ev.get('dividends') or {}).values():
        divs[dt.datetime.fromtimestamp(e['date'] + off, dt.timezone.utc).date().isoformat()] = e.get('amount')
    for e in (ev.get('splits') or {}).values():
        if e.get('denominator'):
            splits[dt.datetime.fromtimestamp(e['date'] + off, dt.timezone.utc).date().isoformat()] = e['numerator'] / e['denominator']
    now = now_kst(); mk = market_of(sym)
    reg = ((meta.get('currentTradingPeriod') or {}).get('regular') or {})
    reg_day = dt.datetime.fromtimestamp(reg['start'] + off, dt.timezone.utc).date() if reg.get('start') else None
    rows = []
    for i, t in enumerate(ts):
        d = dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()
        c = qd.get('close', [None] * len(ts))[i]
        if SETTLE.kind_of(sym) in ('vix', 'us_rate', 'futures') and not SETTLE.is_final(sym, d, now):
            continue  # 굳는 시각표: VIX 정산(16:15 ET)·금리 지수(15:00)·선물(17:00) 전 봉 — 12/11 VIX 26.95 사고
        if mk == 'us' and d > last_us_session(now, grace_min=10):
            continue  # 장중·마감 직후의 덜 끝난 봉
        if mk == 'kr' and d >= now.date() and now.hour * 60 + now.minute < 16 * 60:
            continue
        if mk in ('kr', 'other') and reg and d == reg_day and time.time() < reg.get('end', 0) + 900:
            continue  # 아시아·유럽 지수 등: 그 거래소의 오늘 장이 끝나기 전 봉(12/1 ^N225 장중 봉이 들어온 일)
        if c is None:
            if i == len(ts) - 1 and meta.get('regularMarketPrice') and dt.datetime.fromtimestamp((meta.get('regularMarketTime') or 0) + off, dt.timezone.utc).date() == d \
                    and (mk != 'us' or (meta.get('regularMarketTime') or 0) >= us_close_kst(d).timestamp() + (15 * 60 if SETTLE.kind_of(sym) == 'vix' else 0)) \
                    and (mk != 'kr' or (meta.get('regularMarketTime') or 0) >= dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=KST).timestamp()):
                # 마감 시각에 찍힌 값만 — 장중 값이 종가로 굳지 않게(12/22 아스트라)
                c = meta['regularMarketPrice']  # 반일장 등 마지막 봉 종가가 빈 날
            else:
                continue
        ds = d.isoformat()
        rows.append({'date': ds, 'open': qd.get('open', [None])[i] if i < len(qd.get('open', [])) else None,
                     'high': qd['high'][i] if qd.get('high') else None, 'low': qd['low'][i] if qd.get('low') else None,
                     'close': c, 'adjclose': adj[i] if i < len(adj) and adj[i] is not None else c,
                     'volume': (qd.get('volume') or [None] * len(ts))[i] or 0,
                     'div': divs.get(ds, 0) or 0, 'split': splits.get(ds, 0) or 0})
    # 같은 날짜가 둘이면(거래소 시각 문제) 뒤의 것
    out = {}
    for x in rows:
        out[x['date']] = x
    return [out[k] for k in sorted(out)], meta


def yahoo_spark(syms, rng='1d', interval='5m'):
    """야후 spark 묶음(20개씩) — 지금 가격. {종목: [가격, 등락%, 시각(초), 전일종가, 거래량]}"""
    out = {}
    for i in range(0, len(syms), 20):
        part = syms[i:i + 20]
        q = urllib.parse.urlencode({'symbols': ','.join(part), 'range': rng, 'interval': interval})
        try:
            j = http_json(f'https://query1.finance.yahoo.com/v8/finance/spark?{q}', timeout=15, tries=3)
        except Exception:
            continue
        for s, v in (j.items() if isinstance(j, dict) and 'spark' not in j else []):
            try:
                closes = [c for c in (v.get('close') or []) if c is not None]
                p = closes[-1] if closes else None
                pc = v.get('chartPreviousClose') or v.get('previousClose')
                ts = (v.get('timestamp') or [None])[-1]
                if p is None:
                    continue
                out[s] = [round(p, 4), round((p / pc - 1) * 100, 3) if pc else None, ts, pc, None]
            except Exception:
                continue
        if 'spark' in (j or {}):  # 예전 모양
            for r in (j['spark'].get('result') or []):
                try:
                    m = r['response'][0]['meta']
                    out[r['symbol']] = [m['regularMarketPrice'], round((m['regularMarketPrice'] / m['chartPreviousClose'] - 1) * 100, 3),
                                        m.get('regularMarketTime'), m.get('chartPreviousClose'), m.get('regularMarketVolume')]
                except Exception:
                    continue
    return out


# ───────────── 풀 파일 ─────────────
def fname(sym):
    return sym.replace('^', '_').replace('/', '-').replace('=', '~')


def read_bars(path):
    if not os.path.exists(path):
        return []
    op = gzip.open if path.endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8', newline='') as f:
        rows = []
        for r in csv.DictReader(f):
            for k in COLS[1:]:
                v = r.get(k, '')
                r[k] = float(v) if v not in ('', None) else None
            rows.append(r)
        return rows


def write_bars(path, rows):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in rows:
            w.writerow([r['date']] + ['' if r.get(k) is None else (round(r[k], 6) if isinstance(r[k], float) else r[k]) for k in COLS[1:]])
    os.replace(tmp, path)


class Bars(list):
    """행 목록(dict) + .sym .src .last .stale .expected"""
    def col(self, k):
        return [r[k] for r in self]


class Result(dict):
    meta = None


def _miss_log(kind, app, syms):
    p = pool_dir()
    if not p or not syms:
        return
    try:
        os.makedirs(os.path.join(p, 'misses'), exist_ok=True)
        with open(os.path.join(p, 'misses', now_kst().strftime('%Y-%m-%d') + '.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': now_kst().strftime('%H:%M:%S'), 'kind': kind, 'app': app, 'n': len(syms), 'syms': syms[:30]}, ensure_ascii=False) + '\n')
    except Exception:
        pass


def market_open(ds, mk):
    """그 날짜가 그 시장 거래일인가(국내·미국만 안다)."""
    d = dt.date.fromisoformat(ds)
    return us_open(d) if mk == 'us' else d.weekday() < 5 and ds not in calendar().get('kr', {}).get('closed', {})


def lost_days(dates, mk, last=20):
    """받은 줄 안쪽에서 빠진 거래일(뒤에서 last 거래일만). 거래일이 뚜렷한 국내·미국만."""
    if mk not in ('kr', 'us') or len(dates) < 2:
        return []
    have, d, out, seen = set(dates), dt.date.fromisoformat(dates[-1]), [], 0
    while seen < last and d.isoformat() > dates[0]:
        ds = d.isoformat()
        if market_open(ds, mk):
            seen += 1
            if ds not in have:
                out.append(ds)
        d -= dt.timedelta(days=1)
    return out[::-1]


def lost_rows(old, new, mk):
    """원천이 뒤늦게 비운 거래일(12/23 코스피 12/22, 12/24 미국 12/22를 야후가 null로 줌) — 받아 둔 옛 줄을 살려 돌려준다.
    새로 받은 구간 안쪽이고, 그 시장 거래일이며, 종가가 있는 줄만(환율·선물·해외 지수는 빼고).
    그사이 분할·배당으로 새 줄의 값이 다시 매겨졌으면 바로 앞 겹친 날의 비율로 옛 줄도 맞춘다."""
    if mk not in ('kr', 'us') or not new:
        return []
    have, a, z, om, out = {r['date'] for r in new}, new[0]['date'], new[-1]['date'], {r['date']: r for r in old}, []
    for o in old:
        if not (a < o['date'] < z) or o['date'] in have or not o.get('close') or not market_open(o['date'], mk):
            continue
        n = next((r for r in reversed(new) if r['date'] < o['date'] and r.get('close') and (om.get(r['date']) or {}).get('close')), None)
        m = om[n['date']] if n else None
        k = n['close'] / m['close'] if n else 1
        ka = n['adjclose'] / m['adjclose'] if n and n.get('adjclose') and m.get('adjclose') else k
        r = dict(o)
        if abs(k - 1) > 0.002:
            r.update({c: r[c] * k for c in ('open', 'high', 'low', 'close') if r.get(c)})
            if r.get('volume'):
                r['volume'] = round(r['volume'] / k)
        if abs(ka - 1) > 1e-6 and r.get('adjclose'):
            r['adjclose'] *= ka
        out.append(r)
    return out


def get_daily(tickers, since=None, app=None, allow_fetch=True, workers=6, now=None):
    """일봉. since(date 또는 'YYYY-MM-DD')부터. 풀에 없거나 묵었으면 allow_fetch면 야후에서 바로(src='direct')."""
    now = now or now_kst()
    if isinstance(since, str):
        since = dt.date.fromisoformat(since)
    p = pool_dir()
    res = Result(); res.meta = {'pool': p, 'stale': [], 'missing': [], 'direct': [], 'asof_us': last_us_session(now).isoformat()}
    need, olds = [], {}
    for t in dict.fromkeys(tickers):
        rows = read_bars(os.path.join(p, 'bars', fname(t) + '.csv')) if p else []
        exp = expected_date(t, now)
        if rows and (since is None or rows[0]['date'] <= (since + dt.timedelta(days=7)).isoformat()):
            b = Bars([r for r in rows if since is None or r['date'] >= since.isoformat()])
            b.sym, b.src, b.last, b.expected = t, 'pool', rows[-1]['date'], exp.isoformat()
            b.stale = rows[-1]['date'] < exp.isoformat()
            if not b.stale or not allow_fetch:
                res[t] = b
                if b.stale:
                    res.meta['stale'].append(t)
                continue
        need.append(t)
        olds[t] = rows
    if need and allow_fetch:
        _miss_log('daily', app, need)
        def one(t):
            try:
                rows, _ = yahoo_daily(t, since)
                return t, rows
            except Exception:
                return t, None
        with ThreadPoolExecutor(workers) as ex:
            for t, rows in ex.map(one, need):
                if not rows:
                    res.meta['missing'].append(t); continue
                rows = sorted(rows + lost_rows(olds.get(t) or [], rows, market_of(t)), key=lambda r: r['date'])   # 풀처럼 비운 날을 메움
                b = Bars(rows); b.sym, b.src, b.last = t, 'direct', rows[-1]['date']
                b.expected = expected_date(t, now).isoformat(); b.stale = b.last < b.expected
                res[t] = b; res.meta['direct'].append(t)
                if b.stale:
                    res.meta['stale'].append(t)
    elif need:
        res.meta['missing'].extend(need)
    return res


def toss_live(now=None, max_age_min=3):
    """토스 웹소켓 데몬(core/toss/stream.py)이 10초마다 쓰는 $RUNNER_ROOT/share/toss/live/quotes.json.
    {종목: (가격, 체결 시각, 나이 분)} — max_age_min 안의 값만. 파일이 없거나 묵으면 {} → 원래 경로(풀·야후)."""
    now = now or now_kst()
    path = os.environ.get('TOSS_LIVE') or os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'toss', 'live', 'quotes.json')
    try:
        j = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    out = {}
    for t, v in (j.get('q') or {}).items():
        try:
            at = dt.datetime.fromisoformat(v['t'])
            if at.tzinfo is None:
                at = at.replace(tzinfo=now.tzinfo)
            age = (now - at).total_seconds() / 60
            if -1 <= age <= max_age_min:
                out[t] = (float(v['p']), v['t'], round(max(age, 0), 1))
        except (KeyError, TypeError, ValueError):
            continue
    return out


KR_CLOSE = (15, 30)
KR_CLOSE_GRACE = 20    # 마감 뒤 분 — 무료 시세가 종가로 굳을 때까지


def last_kr_close(now):
    """마지막 국내 마감(+여유) 시각."""
    closed = calendar().get('kr', {}).get('closed', {})
    t = now.astimezone(KST).replace(hour=KR_CLOSE[0], minute=KR_CLOSE[1], second=0, microsecond=0) + dt.timedelta(minutes=KR_CLOSE_GRACE)
    while t > now or t.weekday() >= 5 or t.date().isoformat() in closed:
        t -= dt.timedelta(days=1)
    return t


def fx_open_hours(a, b):
    """a~b 사이 환율·선물이 열린 시간(시간) — 뉴욕 금 17:00~일 18:00을 뺀다."""
    if b <= a:
        return 0.0
    shut = dt.timedelta()
    d = a.date() - dt.timedelta(days=3)
    while d <= b.date():
        if d.weekday() == 4:   # 뉴욕 금요일
            def ny(day, h):
                return (dt.datetime(day.year, day.month, day.day, h) - dt.timedelta(hours=_ny_offset(day))).replace(tzinfo=dt.timezone.utc)
            x, y = ny(d, 17), ny(d + dt.timedelta(days=2), 18)
            shut += max(dt.timedelta(), min(b, y) - max(a, x))
        d += dt.timedelta(days=1)
    return (b - a - shut).total_seconds() / 3600


def pool_stale(sym, at, now, opened, max_age_min=10):
    """풀 값(받은 시각 at)이 묵었나. 미국 장중이면 max_age_min, 닫혀 있으면 시장마다(12/22 — 전에는 미국 것만 봄):
    미국 = 마지막 미국 마감 앞, 국내 = 마지막 국내 마감 앞, 환율·선물 = 주말 뺀 24시간, 코인 = 24시간."""
    if at is None:
        return True
    if opened:
        return (now - at).total_seconds() / 60 > max_age_min
    m, s = market_of(sym), str(sym).upper()
    if m == 'us':
        return at < us_close_kst(last_us_session(now))
    if m == 'kr':
        return at < last_kr_close(now)
    if s.endswith('-USD'):
        return now - at > dt.timedelta(hours=24)
    if m == '24h':
        return fx_open_hours(at, now) > 24
    return False   # 그 밖 나라는 휴장 달력이 없어 예전대로


def get_quote(tickers, max_age_min=10, app=None, allow_fetch=True, now=None):
    """지금 가격. 장중이면 토스 웹소켓 live(3분 안)를 먼저, 그다음 풀 quote.json, 묵었거나 없으면 allow_fetch면 spark로 바로."""
    now = now or now_kst()
    p = pool_dir()
    q, at = {}, None
    if p and os.path.exists(os.path.join(p, 'quote.json')):
        try:
            j = json.load(open(os.path.join(p, 'quote.json'), encoding='utf-8'))
            q, at = j.get('q', {}), dt.datetime.fromisoformat(j['at'])
        except Exception:
            q, at = {}, None
    opened = us_market_open(now)
    live = toss_live(now) if opened else {}
    out, need = {}, []
    for t in dict.fromkeys(tickers):
        v = q.get(t)
        lv = live.get(t)
        if lv is not None:      # 토스 웹소켓 실시간(3분 안) 먼저 — O-hq-토스실시간
            prev = v[3] if v is not None else None
            out[t] = {'price': lv[0], 'chg_pct': round((lv[0] / prev - 1) * 100, 2) if prev else (v[1] if v else None),
                      'time': lv[1], 'prev_close': prev, 'volume': v[4] if v is not None and len(v) > 4 else None,
                      'age_min': lv[2], 'stale': False, 'src': 'toss-ws', 'open': opened}
            continue
        age = (now - at).total_seconds() / 60 if at else None
        stale = v is None or pool_stale(t, at, now, opened, max_age_min)   # 장이 닫혀 있으면 마감 뒤에 받은 값은 안 묵음
        if v is not None and (not stale or not allow_fetch):
            out[t] = {'price': v[0], 'chg_pct': v[1], 'time': v[2], 'prev_close': v[3], 'volume': v[4] if len(v) > 4 else None,
                      'age_min': round(age, 1) if age is not None else None, 'stale': stale, 'src': 'pool', 'open': opened}
        else:
            need.append(t)
    if need and allow_fetch:
        _miss_log('quote', app, need)
        got = yahoo_spark(need)
        for t, v in got.items():
            out[t] = {'price': v[0], 'chg_pct': v[1], 'time': v[2], 'prev_close': v[3], 'volume': v[4],
                      'age_min': 0, 'stale': False, 'src': 'direct', 'open': opened}
    return out


# ───────────── 앱 모양으로 바꾸기(전환 때 앱 쪽 고침을 몇 줄로 — PRICES.md 5절) ─────────────
def picker_rows(bars):
    """Picker 캐시 CSV 줄: [ts(그날 UTC 0시 초), open, high, low, close, adjclose, volume]"""
    out = []
    for r in bars:
        d = dt.date.fromisoformat(r['date'])
        ts = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
        out.append([ts, r['open'], r['high'], r['low'], r['close'], r['adjclose'], int(r['volume'] or 0)])
    return out


def top100_bars(bars, n=800):
    """TOP100 hist 모양: [[날짜, 시, 고, 저, 종(체결가), 거래량], …] 최근 n개"""
    return [[r['date'], r['open'], r['high'], r['low'], r['close'], int(r['volume'] or 0)] for r in bars[-n:]]


def stock_series(bars):
    """Stock px 재료: (날짜 목록, 분할 반영 종가, 배당 [[날짜, 금액]])"""
    return [r['date'] for r in bars], [r['close'] for r in bars], [[r['date'], r['div']] for r in bars if r.get('div')]


def bridge_px(bars):
    """Bridge 엔진 모양: ({날짜: {o,h,l,c}}, {날짜: 배당}, {날짜: 분할비})"""
    px = {r['date']: {'o': r['open'], 'h': r['high'], 'l': r['low'], 'c': r['close']} for r in bars}
    return px, {r['date']: r['div'] for r in bars if r.get('div')}, {r['date']: r['split'] for r in bars if r.get('split')}


def paper_marker(bars, hist_days=0):
    """Paper markets.json 한 칸: last·prev·week_ago·time(봉 날짜)·hist([[날짜, 종가]] 최근 hist_days일)"""
    if not bars:
        return None
    last = bars[-1]
    wk = [r for r in bars if r['date'] <= (dt.date.fromisoformat(last['date']) - dt.timedelta(days=7)).isoformat()]
    o = {'last': last['close'], 'prev': bars[-2]['close'] if len(bars) > 1 else None,
         'week_ago': wk[-1]['close'] if wk else None, 'time': last['date']}
    if hist_days:
        since = (dt.date.fromisoformat(last['date']) - dt.timedelta(days=hist_days)).isoformat()
        o['hist'] = [[r['date'], r['close']] for r in bars if r['date'] >= since]
    return o


ALT_SRCS = ('alpaca', 'kiwoom')   # 미국 일봉 대체 순서(SOURCES.md 4절). 12/25 시험: 알파카로 바꾸면 차트 11,142개 가운데 6개만 달랐고, 키움은 차트 79개와 타점 2개가 달랐다


def alt_root(src):
    """대체 원천 서버 자리: 키움 core/data/kiwoom.py data_root, 알파카 core/data/alpaca.py data_root와 같게"""
    if src == 'kiwoom' and os.environ.get('KIWOOM_DATA'):
        return os.environ['KIWOOM_DATA']
    for base in (os.environ.get('RUNNER_ROOT'), '/srv/seoks'):
        if base and os.path.isdir(os.path.join(base, 'data', src)):
            return os.path.join(base, 'data', src)
    return None


def alt_daily(tickers, date=None, srcs=ALT_SRCS, days_back=3, now=None):
    """미국 일봉 대체 원천(O-top100-미국일봉대체 12/3) — 야후가 실패한 날 앱이 비교·대체용으로 읽는 자리.
    풀 작업이 이미 받아 둔 서버 파일만 읽는다(원천을 부르지 않음): `<원천 자리>/<KST 날짜>/us_daily.json`
    모양 {'feed', 'rows': 'd,o,h,l,c,v', 'syms': {야후 기호: [[d,o,h,l,c,v], …]}} — 알파카는 alpaca-daily(07:52, SIP),
    키움 usa06012는 규격 확인 뒤 같은 모양으로 쓰면 저절로 읽힌다(없으면 건너뜀).
    돌려줌 {종목: {원천: {'date','open','high','low','close','volume','feed','file'}}} — date를 주면 그날 봉만, 없으면 마지막 봉.
    KST 오늘부터 days_back일 폴더를 새것부터 본다."""
    want = list(dict.fromkeys(tickers))
    out = {}
    today = (now or now_kst()).date()
    for src in srcs:
        base = alt_root(src)
        if not base:
            continue
        left = set(want)
        for k in range(days_back + 1):
            if not left:
                break
            day = (today - dt.timedelta(days=k)).isoformat()
            p = os.path.join(base, day, 'us_daily.json')
            try:
                with open(p, encoding='utf-8') as f:
                    j = json.load(f)
            except (OSError, ValueError):
                continue
            syms = j.get('syms') or {}
            for t in list(left):
                rows = syms.get(t) or syms.get(t.replace('.', '-')) or []
                if date:
                    rows = [r for r in rows if r and r[0] == date]
                if not rows:
                    continue
                r = rows[-1]
                out.setdefault(t, {})[src] = {'date': r[0], 'open': r[1], 'high': r[2], 'low': r[3], 'close': r[4],
                                              'volume': r[5] if len(r) > 5 else None, 'feed': j.get('feed') or '',
                                              'file': f'{src}/{day}/us_daily.json'}
                left.discard(t)
    return out


if __name__ == '__main__':  # 손 점검: python3 prices.py AAPL ^GSPC KRW=X
    ts = sys.argv[1:] or ['SPY']
    r = get_daily(ts, since=dt.date.today() - dt.timedelta(days=10), app='cli')
    print(json.dumps(r.meta, ensure_ascii=False))
    for t, b in r.items():
        print(t, b.src, b.last, '묵음' if b.stale else '', b[-1] if b else None)
    print(json.dumps(get_quote(ts, app='cli'), ensure_ascii=False)[:600])
