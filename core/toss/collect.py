"""토스증권 수집기 — 서버가 시각표대로 한 번씩 부르고, 앱들은 결과 파일만 읽는다(core/toss/README.md).

  python3 collect.py <판> [--ledger 원장폴더] [--share 서버공유폴더] [--hub 허브폴더]

판(시각은 KST, 서버 작업표 core/runner/jobs.json 의 toss-*):
  master    매일 05:20     종목 마스터(KOSPI·KOSDAQ·NYSE·NASDAQ·AMEX) + 장 운영 캘린더(KR·US) + (일요일) 섹터 목록
  us-close  화~토 06:07·06:20(확정)·07:05(예비)  미국 장 마감: 유니버스 현재가·일봉(최근 5개)·랭킹·섹터 랭킹·환율·캘린더
                06:15 뒤에 받은 확정 판이 있으면 예비 시각은 아무것도 안 함
  us-live   장중 30분마다   미국 장중 현재가·환율(서버 공유 폴더에만 — 원장에 커밋 안 함)
  kr-close  월~금 15:45    국내 장 마감: 코스피·코스닥·국채 지표 현재가·일봉, 국내 랭킹·섹터 랭킹, 환율
  kr-flow   월~금 18:30    국내 투자자별 매매대금(코스피·코스닥, 18:10 반영분)·투자자별 순매수 랭킹
  ping      손으로         토큰 받고 환율 한 번(연결 시험)

쓰는 곳
  서버 공유  <share>/latest/<종류>.json  — 서버의 다른 작업(풍향계·Picker·TOP100·Stock·Bridge·Paper 수집)이 바로 읽음
  원장       <ledger>/snap/toss/latest/<종류>.json + snap/toss/<날짜>/<종류>.json — Claude 예약·기록·채점용(비공개)
모든 파일 모양: {"source":"toss","kind","asof_kst","date","n","failed":[...],"data":...}
"""
import argparse, datetime as dt, json, os, sys, time
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toss import Toss, TossError  # noqa: E402

KST = ZoneInfo('Asia/Seoul')
HERE = os.path.dirname(os.path.abspath(__file__))
MARKET_ETF = ['SPY', 'QQQ', 'DIA', 'IWM', 'RSP', 'HYG', 'IEF', 'TLT', 'GLD', 'SLV', 'USO', 'UUP',
              'XLK', 'XLF', 'XLV', 'XLY', 'XLP', 'XLE', 'XLI', 'XLB', 'XLU', 'XLRE', 'XLC', 'SMH', 'SOXX']
KR_IND = ['KOSPI', 'KOSDAQ', 'KR_BOND_2Y', 'KR_BOND_3Y', 'KR_BOND_5Y', 'KR_BOND_10Y', 'KR_BOND_20Y', 'KR_BOND_30Y']
RANK_TYPES = ['MARKET_TRADING_AMOUNT', 'TOP_GAINERS', 'TOP_LOSERS', 'TOSS_SECURITIES_TRADING_AMOUNT']


def now():
    return dt.datetime.now(KST)


class Out:
    def __init__(self, a):
        self.share = a.share
        self.ledger = a.ledger
        self.written = []
        self.failed = []

    def put(self, kind, date, data, n=None, failed=(), history=True, ledger=True):
        doc = {'source': 'toss', 'kind': kind, 'asof_kst': now().strftime('%Y-%m-%dT%H:%M:%S+09:00'),
               'date': date, 'n': n if n is not None else (len(data) if hasattr(data, '__len__') else None),
               'failed': list(failed), 'data': data}
        targets = [os.path.join(self.share, 'latest')]
        if self.ledger and ledger:
            targets.append(os.path.join(self.ledger, 'snap', 'toss', 'latest'))
            if history and date:
                targets.append(os.path.join(self.ledger, 'snap', 'toss', date))
        for d in targets:
            os.makedirs(d, exist_ok=True)
            tmp = os.path.join(d, f'.{kind}.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
            os.replace(tmp, os.path.join(d, kind + '.json'))
        self.written.append(kind)
        self.failed += [f'{kind}:{x}' for x in failed][:20]
        meta_p = os.path.join(self.share, 'latest', '_meta.json')
        try:
            meta = json.load(open(meta_p))
        except (OSError, ValueError):
            meta = {}
        meta[kind] = {'asof_kst': doc['asof_kst'], 'date': date, 'n': doc['n'], 'failed': len(doc['failed'])}
        for d in targets[:2]:
            with open(os.path.join(d, '_meta.json'), 'w', encoding='utf-8') as f:
                json.dump(meta, f, ensure_ascii=False, indent=1, sort_keys=True)


def us_universe(hub):
    """Picker 유니버스(약 520종목, 시총 상위 100 포함) + 모델 포트 ETF + 시장 비교 ETF. 지수(^VIX 등)는 토스에 없음."""
    syms = list(MARKET_ETF)
    try:
        syms += [x['t'] for x in json.load(open(os.path.join(hub, 'chart/db/universe.json')))['list']]
    except (OSError, ValueError, KeyError):
        pass
    try:
        syms += json.load(open(os.path.join(hub, 'core/model/universe.json')))['etf']
    except (OSError, ValueError, KeyError):
        pass
    extra = os.path.join(HERE, 'extra_us.txt')        # 앱이 더 받고 싶은 종목(한 줄에 하나) — 아래 README 3절
    if os.path.exists(extra):
        syms += [s.split('#')[0].strip() for s in open(extra, encoding='utf-8')]
    out, seen = [], set()
    for s in syms:
        s = (s or '').strip().upper().replace('/', '.')
        if s and not s.startswith('^') and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def tsym(s):
    """야후식 표기(BRK-B) → 토스식(BRK.B). 파일 열쇠는 앱이 쓰는 원래 표기 그대로 둔다."""
    return s.replace('-', '.')


def prices(t, syms):
    got, bad = {}, []
    back = {tsym(s): s for s in syms}

    def ask(part):
        try:
            for r in t.get('/api/v1/prices', {'symbols': ','.join(tsym(x) for x in part)}) or []:
                got[back.get(r['symbol'], r['symbol'])] = {'p': r.get('lastPrice'), 'ts': r.get('timestamp'), 'cur': r.get('currency')}
        except TossError as e:
            if (e.code == 'stock-not-found' or e.status in (400, 404)) and len(part) > 1:   # 한 종목 탓이면 반씩 나눠 찾기
                h = len(part) // 2
                ask(part[:h])
                ask(part[h:])
            else:
                bad.extend(part)

    for i in range(0, len(syms), 200):
        ask(syms[i:i + 200])
    bad += [s for s in syms if s not in got and s not in bad]
    return got, bad


def candles(t, sym, n=5, interval='1d', path='/api/v1/candles'):
    r = t.get(path, {'symbol': sym, 'interval': interval, 'count': n, 'adjusted': 'true' if path == '/api/v1/candles' else None})
    return [{'d': c['timestamp'][:10], 'o': c.get('openPrice'), 'h': c.get('highPrice'), 'l': c.get('lowPrice'),
             'c': c.get('closePrice'), 'v': c.get('volume')} for c in (r or {}).get('candles', [])]


def safe(fn, failed, label):
    try:
        return fn()
    except TossError as e:
        failed.append(f'{label} {e.status} {e.code}')
        return None


def fx(t, failed):
    return safe(lambda: t.get('/api/v1/exchange-rate', {'baseCurrency': 'USD', 'quoteCurrency': 'KRW'}), failed, 'fx')


def rankings(t, country, durations=('1d',)):
    out, failed = {}, []
    for d in durations:
        for ty in RANK_TYPES:
            r = safe(lambda: t.get('/api/v1/rankings', {'type': ty, 'marketCountry': country, 'duration': d, 'count': 100}), failed, f'{ty}/{d}')
            if r is not None:
                out[f'{ty}/{d}'] = r
        for ty in ('MARKET_TRADING_AMOUNT', 'TOP_GAINERS'):
            r = safe(lambda: t.get('/api/v1/sectors/rankings', {'type': ty, 'marketCountry': country, 'duration': d}), failed, f'sector {ty}/{d}')
            if r is not None:
                out[f'sector:{ty}/{d}'] = r
    return out, failed


def last_meta(out, kind):
    try:
        return json.load(open(os.path.join(out.share, 'latest', '_meta.json'))).get(kind) or {}
    except (OSError, ValueError):
        return {}


# ── 판 ──
def run_master(t, o):
    today = now().strftime('%Y-%m-%d')
    f = []
    for m in ('KOSPI', 'KOSDAQ', 'NYSE', 'NASDAQ', 'AMEX'):
        r = safe(lambda: t.get('/api/v1/stocks/all', {'market': m}), f, m)
        if r is not None:
            o.put(f'master_{m.lower()}', today, r, history=False)
    cal = {}
    for c in ('KR', 'US'):
        r = safe(lambda: t.get(f'/api/v1/market-calendar/{c}'), f, f'calendar {c}')
        if r is not None:
            cal[c] = r
    o.put('calendar', today, cal, failed=f)
    if now().isoweekday() == 7:
        r = safe(lambda: t.get('/api/v1/sectors'), f, 'sectors')
        if r is not None:
            o.put('sectors', today, r, history=False)


def run_us_close(t, o, hub):
    f = []
    spy = safe(lambda: candles(t, 'SPY', 5), f, 'SPY')
    if not spy:
        raise SystemExit('SPY 일봉을 못 받음: ' + '; '.join(f))
    day = spy[0]['d']                                   # 최신 봉 = 방금 끝난 미국 거래일
    # 06:07 첫 판 → 06:20 확정 판(마감 직후 값이 흔들릴 수 있어 한 번 더) → 그 뒤 예비 시각은 건너뜀
    prev = last_meta(o, 'us_daily')
    if (prev.get('date') == day and prev.get('asof_kst', '')[11:16] >= '06:15' and prev.get('asof_kst', '')[:10] == now().strftime('%Y-%m-%d')
            and os.environ.get('RUNNER_WHY') == 'cron' and os.environ.get('TOSS_FORCE') != '1'):
        print(f'미국 {day} 확정 판 이미 받음 — 건너뜀')
        return
    syms = us_universe(hub)
    px, bad = prices(t, syms)
    o.put('us_prices', day, px, failed=bad)
    daily, cbad = {'SPY': spy}, []
    for s in syms:
        if s == 'SPY':
            continue
        try:
            daily[s] = candles(t, tsym(s), 5)
        except TossError as e:
            cbad.append(f'{s} {e.code}')
    o.put('us_daily', day, daily, failed=cbad)
    durs = ('1d', '1w') if now().isoweekday() == 6 else ('1d',)
    rk, rf = rankings(t, 'US', durs)
    o.put('us_rank', day, rk, failed=rf, n=len(rk))
    o.put('fx', now().strftime('%Y-%m-%d'), fx(t, f), n=1, failed=f)
    cal = safe(lambda: t.get('/api/v1/market-calendar/US'), f, 'calendar US')
    if cal:
        o.put('calendar_us', now().strftime('%Y-%m-%d'), cal, n=1, history=False)
    print(f'미국 {day}: 현재가 {len(px)}/{len(syms)} · 일봉 {len(daily)} · 랭킹 {len(rk)} · 못 받음 {len(bad) + len(cbad)}')


def run_us_live(t, o, hub):
    syms = us_universe(hub)
    px, bad = prices(t, syms)
    f = []
    o.put('us_live', now().strftime('%Y-%m-%d'), {'prices': px, 'fx': fx(t, f)}, n=len(px), failed=bad + f, ledger=False)
    print(f'장중 현재가 {len(px)}/{len(syms)}')


def run_kr_close(t, o):
    today = now().strftime('%Y-%m-%d')
    f = []
    k = safe(lambda: candles(t, 'KOSPI', 5, path='/api/v1/market-indicators/KOSPI/candles'), f, 'KOSPI')
    if not k or k[0]['d'] != today:
        print(f'국내 {today} 장이 없었음(최신 봉 {k[0]["d"] if k else "없음"}) — 건너뜀')
        return
    ind = {}
    r = safe(lambda: t.get('/api/v1/market-indicators/prices', {'symbols': ','.join(KR_IND)}), f, 'indicators')
    for x in r or []:
        ind[x['symbol']] = {'p': x.get('lastPrice'), 'ts': x.get('timestamp')}
    hist = {'KOSPI': k}
    for s in KR_IND[1:]:
        c = safe(lambda: candles(t, s, 5, path=f'/api/v1/market-indicators/{s}/candles'), f, s)
        if c:
            hist[s] = c
    o.put('kr_index', today, {'now': ind, 'daily': hist}, n=len(ind), failed=f)
    rk, rf = rankings(t, 'KR', ('1d', '1w') if now().isoweekday() == 5 else ('1d',))
    o.put('kr_rank', today, rk, failed=rf, n=len(rk))
    f2 = []
    o.put('fx', today, fx(t, f2), n=1, failed=f2)
    print(f'국내 {today}: 지표 {len(ind)} · 랭킹 {len(rk)}')


def run_kr_flow(t, o):
    today = now().strftime('%Y-%m-%d')
    f, data = [], {}
    for m in ('KOSPI', 'KOSDAQ'):
        r = safe(lambda: t.get(f'/api/v1/market-indicators/{m}/investor-trading', {'interval': '1d', 'count': 5}), f, m)
        if r is not None:
            data[m] = r
    r = safe(lambda: t.get('/api/v1/rankings/investor-trading', {'count': 50}), f, 'net-buy rank')
    if r is not None:
        data['net_rank'] = r
    recs = (data.get('KOSPI') or {}).get('records') or []
    day = recs[0].get('date') if recs else today          # 파일 날짜 = 실제 국내 거래일
    if day != today:
        print(f'투자자별 매매대금 최신이 {day} — 그날 것으로 씀')
    o.put('kr_flow', day, data, n=len(data), failed=f)


def run_ping(t, o):
    r = t.get('/api/v1/exchange-rate', {'baseCurrency': 'USD', 'quoteCurrency': 'KRW'})
    print('토스 연결 됨 — USD/KRW', (r or {}).get('rate'))


def api_log(o, t, mode, sec):
    if not o.ledger:
        return
    p = os.path.join(o.ledger, 'data', 'ops', 'api_log.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'ts': now().strftime('%Y-%m-%dT%H:%M:%S+09:00'), 'app': 'core', 'job': f'toss-{mode}',
                            'api': 'tossinvest', 'units': sum(t.calls.values()), 'by_group': t.calls,
                            'errors': t.errors, 'sec': round(sec, 1), 'note': '무료(토스증권 Open API, 조회만)'},
                           ensure_ascii=False) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['master', 'us-close', 'us-live', 'kr-close', 'kr-flow', 'ping'])
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    ap.add_argument('--share', default=os.path.join(root, 'share', 'toss'))
    ap.add_argument('--state', default=os.path.join(root, 'state', 'toss'))
    ap.add_argument('--ledger', default=None)
    ap.add_argument('--hub', default=os.environ.get('RUNNER_HUB', os.path.join(HERE, '..', '..')))
    a = ap.parse_args()
    t0 = time.time()
    t, o = Toss(a.state), Out(a)
    try:
        {'master': lambda: run_master(t, o), 'us-close': lambda: run_us_close(t, o, a.hub),
         'us-live': lambda: run_us_live(t, o, a.hub), 'kr-close': lambda: run_kr_close(t, o),
         'kr-flow': lambda: run_kr_flow(t, o), 'ping': lambda: run_ping(t, o)}[a.mode]()
    except TossError as e:
        print('토스 오류:', e)
        api_log(o, t, a.mode, time.time() - t0)
        return 1
    api_log(o, t, a.mode, time.time() - t0)
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho:
        with open(gho, 'a') as f:
            f.write(f'failed={len(o.failed) or "없음"}\n')
    if o.failed:
        print('못 받은 것', len(o.failed), '예:', '; '.join(o.failed[:5]))
    print(f'토스 {a.mode} 끝 — 파일 {len(o.written)}개, 호출 {sum(t.calls.values())}번, {time.time() - t0:.0f}초')
    return 0


if __name__ == '__main__':
    sys.exit(main())
