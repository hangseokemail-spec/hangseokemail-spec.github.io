"""장중 시세 지연 재기(2026-12-23, 석스님 "최대한 땡겨.. 모든 금융앱 동일") — 서버에서만. 토큰 0.

토스 웹소켓·토스 현재가(REST 200종목 한 번)·야후 묶음·서버 창구(/quote)를 같은 순간에 받아 '마지막 체결이 몇 초 전인가'를 잰다.
공개 파일이라 종목은 아래 큰 종목만 적고, 자산관리사 구독 목록은 개수도 이름도 적지 않는다.

  python3 live_probe.py [--rounds 4] [--gap 15]     → core/toss/live_probe.json
"""
import argparse, datetime as dt, json, os, statistics as st, sys, time, urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
HUB = os.environ.get('RUNNER_HUB', os.path.normpath(os.path.join(HERE, '..', '..')))
KST = ZoneInfo('Asia/Seoul')
US = ['NVDA', 'AAPL', 'MSFT', 'AMZN', 'TSLA', 'AVGO', 'SPY', 'QQQ', 'BRK-B', 'LLY', 'KO', 'TLT']
KR = ['005930', '000660', '069500', '005380', '035420']


def jload(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def sec(iso):
    try:
        return dt.datetime.fromisoformat(str(iso).replace('Z', '+00:00')).timestamp()
    except ValueError:
        return None


def summ(ages):
    a = sorted(x for x in ages if x is not None)
    return {'n': len(a), 'mid': round(st.median(a), 1), 'p95': round(a[max(0, int(len(a) * .95) - 1)], 1), 'max': round(a[-1], 1)} if a else {'n': 0}


def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.load(urllib.request.urlopen(r, timeout=10))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rounds', type=int, default=4)
    ap.add_argument('--gap', type=int, default=15)
    ap.add_argument('--out', default=os.path.join(HUB, 'core/toss/live_probe.json'))
    A = ap.parse_args()
    from toss import Toss
    from collect import us_universe
    t = Toss(os.path.join(ROOT, 'state', 'toss'))
    live = os.path.join(ROOT, 'share', 'toss', 'live')
    s0 = jload(os.path.join(live, 'status.json')) or {}
    doc = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'),
           'stream': {k: s0.get(k) for k in ('at', 'connected', 'subs', 'declared', 'last_msg', 'msgs', 'reconnects', 'last_err', 'started', 'connected_at', 'n_quotes', 'sleeping')},
           'perm': {}, 'rounds': []}
    for p in (os.path.join(ROOT, 'share'), os.path.join(ROOT, 'share', 'toss'), live, os.path.join(live, 'quotes.json')):
        try:
            doc['perm'][p.replace(ROOT, '')] = oct(os.stat(p).st_mode & 0o7777)
        except OSError as e:
            doc['perm'][p.replace(ROOT, '')] = type(e).__name__
    uni = [x.replace('-', '.') for x in us_universe(HUB)]
    for i in range(A.rounds):
        r, now = {}, time.time()
        q = (jload(os.path.join(live, 'quotes.json')) or {})
        r['ws_file_age'] = round(now - (sec(q.get('at')) or 0), 1) if q.get('at') else None
        r['ws'] = summ([now - sec(v['t']) for v in (q.get('q') or {}).values() if sec(v.get('t'))])
        pool = jload(os.path.join(ROOT, 'data', 'prices', 'quote.json')) or {}
        r['pool_at'] = pool.get('at') or pool.get('asof') or pool.get('asof_kst')
        rest = {}
        try:
            b = time.time()
            for k in range(0, len(uni), 200):
                for x in t.get('/api/v1/prices', {'symbols': ','.join(uni[k:k + 200])}) or []:
                    rest[x['symbol']] = (float(x['lastPrice']), sec(x.get('timestamp')))
            r['rest_sec'] = round(time.time() - b, 2)
            r['rest'] = summ([time.time() - v[1] for v in rest.values() if v[1]])
            r['rest_asked'] = len(uni)
        except Exception as e:  # noqa — 재기만
            r['rest_err'] = f'{type(e).__name__} {e}'[:160]
        try:
            now = time.time()
            d = get('https://query1.finance.yahoo.com/v8/finance/spark?range=1d&interval=5m&symbols=' + ','.join(US))
            y = {}
            for k, v in d.items():
                c = [x for x in v.get('close') or [] if x is not None]
                if c:
                    y[k] = (c[-1], v['timestamp'][-1])
            r['yahoo'] = summ([now - v[1] for v in y.values()])
        except Exception as e:  # noqa
            y = {}
            r['yahoo_err'] = f'{type(e).__name__} {e}'[:160]
        try:
            now = time.time()
            g = get('http://127.0.0.1:8795/quote?t=' + ','.join(US + [k + '.KS' for k in KR]))['q']
            r['gate'] = summ([now - v[2] for k, v in g.items() if not k.endswith('.KS')])
            r['gate_kr'] = {k: round(now - v[2]) for k, v in g.items() if k.endswith('.KS')}     # 화면이 받는 국내 값이 몇 초 전 체결인가
            r['gate_sec'] = round(time.time() - now, 2)
        except Exception as e:  # noqa
            g = {}
            r['gate_err'] = f'{type(e).__name__} {e}'[:160]
        w = jload(os.path.join(live, 'sweep.json')) or {}
        r['sweep'] = {'file_age': round(time.time() - w['at'], 1) if w.get('at') else None, 'st': w.get('st'),
                      **{m: summ([time.time() - v[1] for k, v in (w.get('q') or {}).items() if k.endswith(('.KS', '.KQ')) == (m == 'kr')]) for m in ('us', 'kr')}}
        r['one'] = {}
        for s in US:
            w = (q.get('q') or {}).get(s) or (q.get('q') or {}).get(s.replace('-', '.')) or {}
            z = rest.get(s.replace('-', '.')) or (None, None)
            r['one'][s] = {'ws': w.get('p'), 'rest': z[0], 'yahoo': (y.get(s) or [None])[0], 'gate': (g.get(s) or [None])[0]}
        doc['rounds'].append(r)
        if i < A.rounds - 1:
            time.sleep(A.gap)
    try:
        doc['kr'] = t.get('/api/v1/prices', {'symbols': ','.join(KR)})
    except Exception as e:  # noqa
        doc['kr'] = f'{type(e).__name__} {e}'[:160]
    try:                                   # 한투 예비 길이 되는지와 야후 국내 지연(12/23)
        sys.path.append(os.path.join(HERE, '..', 'kis'))
        from kis import Kis
        from sweep import kis_rows
        prm = {}
        for i, c in enumerate(KR, 1):
            prm[f'FID_COND_MRKT_DIV_CODE_{i}'], prm[f'FID_INPUT_ISCD_{i}'] = 'J', c
        b = time.time()
        rows = Kis(os.path.join(ROOT, 'state', 'kis')).get('FHKST11300006', prm).get('output')
        doc['kis_kr'] = {'sec': round(time.time() - b, 2), 'q': kis_rows(rows, {c: c for c in KR}, time.time()), 'keys': sorted((rows or [{}])[0])}
    except BaseException as e:  # noqa
        doc['kis_kr'] = f'{type(e).__name__} {e}'[:160]
    try:
        now = time.time()
        d = get('https://query1.finance.yahoo.com/v8/finance/spark?range=1d&interval=1m&symbols=' + ','.join(k + '.KS' for k in KR))
        doc['yahoo_kr_late_sec'] = {k: round(now - v['timestamp'][-1]) for k, v in d.items() if v.get('timestamp')}
    except Exception as e:  # noqa
        doc['yahoo_kr_late_sec'] = f'{type(e).__name__} {e}'[:160]
    try:                                   # 종목 60개짜리 화면을 처음 열 때 창구가 답하는 시간 — 묶음을 차례로 받던 옛 방식과 나란히 받는 지금 방식(12/25), 환율이 몇 초 전 값인지
        sys.path.append(os.path.join(HERE, '..', 'runner'))
        import picker_api as P
        syms = [x.replace('.', '-') for x in uni[:59]] + ['KRW=X']
        q, b = P.Quotes(), time.time()
        for i in range(0, 60, 20):
            q._spark(syms[i:i + 20])
        one, b = round(time.time() - b, 2), time.time()
        got = P.Quotes().get(syms)
        two, b = round(time.time() - b, 2), time.time()
        g1 = get('http://127.0.0.1:8795/quote?t=' + ','.join(syms))['q']
        first, b = round(time.time() - b, 2), time.time()
        get('http://127.0.0.1:8795/quote?t=' + ','.join(syms))
        doc['speed'] = {'n': len(syms), 'got': len(got), 'in_turn': one, 'together': two, 'gate_first': first, 'gate_again': round(time.time() - b, 2),
                        'fx': g1.get('KRW=X'), 'fx_age': round(time.time() - g1['KRW=X'][2]) if g1.get('KRW=X') else None}
    except Exception as e:  # noqa
        doc['speed'] = f'{type(e).__name__} {e}'[:160]
    try:                                   # 데몬이 장중 5분마다 스스로 잰 지연 — 이 작업이 장이 끝난 뒤 돌아도 남는다
        with open(os.path.join(live, 'lag.jsonl'), encoding='utf-8') as f:
            lag = [json.loads(x) for x in f.read().splitlines() if x]
        doc['lag'] = {m: [x for x in lag if x.get('mk') == m][-30:] for m in ('us', 'kr')}
    except (OSError, ValueError) as e:
        doc['lag'] = type(e).__name__
    json.dump(doc, open(A.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(doc, ensure_ascii=False)[:1500])


if __name__ == '__main__':
    main()
