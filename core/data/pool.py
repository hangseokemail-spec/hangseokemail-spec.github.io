"""공동 시세 풀 수집기 (O-hq-공동시세풀, 2026-12-01) — 서버 작업 prices-daily·prices-kr·prices-live·prices-backfill이 부른다.

    python3 core/data/pool.py daily --group us [--only-stale] [--max-new 150] [--deadline 06:33]
    python3 core/data/pool.py daily --group kr ...
    python3 core/data/pool.py live                      # 장중 지금 가격(장 밖이면 건너뜀, --force)
    python3 core/data/pool.py status --hub .            # 허브 core/data/prices/status.json(작은 요약 — 화면·감사용)
    python3 core/data/pool.py universe                  # 앱별·합집합 종목 수

받는 것은 consumers.json의 합집합 하나뿐. 쓰는 곳(서버, 깃허브에 안 올림):
    bars/<종목>.csv        분할 반영 OHLC·조정가·거래량·배당·분할(긴 역사 — 앱 판정용 작업 시계열, 야후에서 언제든 다시 지음)
    bars/_index.json       종목마다 first·last·fetched·src·rows·fail
    journal/<KST날짜>.csv  그 회차에 새로 들어오거나 바뀐 봉(종목·날짜·OHLCV·조정가·출처·받은 시각) — 90일 뒤 드라이브
    quote.json             장중 마지막 가격 {at, q:{종목:[가격, 등락%, 시각, 전일종가, 거래량]}}
    intraday/<KST날짜>.jsonl  장중 회차마다 바뀐 가격 — 90일 뒤 드라이브
    manifest.json          회차 기록(일봉 asof·성공·실패·묵음, 장중 마지막 시각) — 아침 감사·신선도 감시가 읽음
    universe.json          마지막으로 본 종목 목록(원천을 못 읽은 날에도 30일 유지)
"""
import argparse, csv, datetime as dt, glob, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
TICK = re.compile(r'^[\^A-Z0-9][A-Z0-9.\-=^]{0,14}$')


def pool_root(create=True):
    root = os.environ.get('RUNNER_ROOT', '/srv/seoks')
    cands = [os.environ.get('PRICE_POOL_DIR')] if os.environ.get('PRICE_POOL_DIR') else [os.path.join(root, 'data', 'prices'), os.path.join(root, 'cache', 'prices')]
    for p in cands:  # data/가 쓸 수 없는 서버면 실행기 캐시 자리(cache/prices)로 — prices.pool_dir()도 같은 순서로 찾음
        try:
            if create:
                for s in ('bars', 'journal', 'intraday', 'misses'):
                    os.makedirs(os.path.join(p, s), exist_ok=True)
                t = os.path.join(p, '.w'); open(t, 'w').close(); os.remove(t)
            return p
        except OSError as e:
            print(f'풀 자리 못 씀: {p} ({e})')
    raise SystemExit('풀 자리를 만들 수 없음')


def jload(path, default=None):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return default


def jsave(path, obj, indent=None):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'))
    os.replace(tmp, path)


# ───────────── 종목 목록 ─────────────
def _repo_file(repo, branch, path):
    """서버 저장소 한 벌 → 허브 작업본 → 깃허브(공개는 raw, 비공개는 토큰)."""
    branch = branch or 'main'
    cands = []
    if repo.endswith('hangseokemail-spec.github.io') and branch == 'main':
        cands += [os.environ.get('RUNNER_HUB', ''), HUB]
    if os.environ.get('RUNNER_ROOT'):
        for r in (repo.split('/')[-1], repo):  # 실행기는 짧은 이름(top100@data)으로 한 벌
            cands.append(os.path.join(os.environ['RUNNER_ROOT'], 'repos', 'all', f'{r}@{branch}'))
    for c in cands:
        if c and os.path.exists(os.path.join(c, path)):
            return os.path.join(c, path)
    return None


def _gh_json(repo, branch, path):
    url = f'https://raw.githubusercontent.com/{repo}/{branch or "main"}/{path}'
    hdr = {'User-Agent': 'seoks-pool'}
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if tok:
        hdr['Authorization'] = 'token ' + tok
    urls = [(url, hdr)]
    if tok:  # 비공개·raw가 안 되는 갈래는 API로
        urls.append((f'https://api.github.com/repos/{repo}/contents/{path}?ref={branch or "main"}', {**hdr, 'Accept': 'application/vnd.github.raw'}))
    for u_, h_ in urls:
        try:
            with urllib.request.urlopen(urllib.request.Request(u_, headers=h_), timeout=20, context=P._ctx()) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            continue
    return None


def _scan(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('t', 'ticker', 'sym', 'symbol') and isinstance(v, str):
                out.add(v)
            elif k in ('holdings', 'pos', 'positions', 'hold') and isinstance(v, dict):
                out.update(x for x in v if isinstance(x, str))
            _scan(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _scan(v, out)


def _pick(d, pick):
    if pick == '{keys}':
        return list(d.keys()) if isinstance(d, dict) else []
    if pick == '{tickers}':
        s = set(); _scan(d, s); return list(s)
    m = re.match(r'^(\w+)\[(\w*)\](?:\.(\w+))?$', pick)
    if not m:
        return []
    key, cond, field = m.groups()
    arr = d.get(key, []) if isinstance(d, dict) else []
    out = []
    for x in arr:
        if cond and not (isinstance(x, dict) and x.get(cond)):
            continue
        v = x.get(field) if field and isinstance(x, dict) else x
        if isinstance(v, str):
            out.append(v)
    return out


def resolve_spec(spec):
    if 'static' in spec:
        return list(spec['static'])
    repo, br, path = spec['repo'], spec.get('branch'), spec['path']
    local = _repo_file(repo, br, path)
    docs = []
    if local and os.path.isdir(local):
        fs = sorted(glob.glob(os.path.join(local, '*.json')))[-int(spec.get('last_files', 10)):]
        docs = [jload(f, {}) for f in fs]
    elif local:
        docs = [jload(local, {})]
    elif not path.endswith('/') and path.endswith('.json'):
        g = _gh_json(repo, br, path)
        docs = [g] if g is not None else []
    if not docs:
        raise RuntimeError(f'못 읽음: {repo}@{br or "main"}:{path}')
    out = []
    for d in docs:
        out += _pick(d, spec['pick'])
    return out


def load_consumers():
    return jload(os.path.join(HERE, 'consumers.json'), {}).get('consumers', {})


def universe(pool=None, save=True):
    """{종목: {'from': 날짜, 'apps': [...], 'live': 분 또는 0}} + 원천 오류 목록. 못 읽은 원천은 지난 목록(30일)으로."""
    pool = pool or pool_root()
    prev = jload(os.path.join(pool, 'universe.json'), {}) or {}
    prev_s = prev.get('syms', {})
    today = P.now_kst().date().isoformat()
    u, errs = {}, []
    for app, c in load_consumers().items():
        if c.get('mode') == 'off':
            continue
        frm = c.get('daily_from', '2020-01-01')
        got, ok = [], True
        for spec in c.get('universe', []):
            try:
                got += resolve_spec(spec)
            except Exception as e:
                ok = False; errs.append(f'{app}: {e}')
        if not ok:  # 지난 목록에서 이 앱 몫을 되살림
            got += [s for s, v in prev_s.items() if app in v.get('apps', []) and v.get('seen', '') >= (P.now_kst().date() - dt.timedelta(days=30)).isoformat()]
        live = c.get('live_min', 0)
        lv = set()
        if live:
            lu = c.get('live_universe')
            if lu == 'universe':
                lv = set(got)
            else:
                for spec in lu or []:
                    try:
                        lv.update(resolve_spec(spec))
                    except Exception as e:
                        errs.append(f'{app} live: {e}')
        for s in got:
            s = s.strip().upper()
            if not TICK.match(s):
                continue
            f = c.get('daily_from_kr', frm) if P.market_of(s) == 'kr' else frm
            e = u.setdefault(s, {'from': f, 'apps': [], 'live': 0, 'seen': today})
            e['from'] = min(e['from'], f)
            if app not in e['apps']:
                e['apps'].append(app)
            if s in lv or s.upper() in lv:
                e['live'] = min([x for x in (e['live'], live) if x]) if e['live'] else live
    if save:
        jsave(os.path.join(pool, 'universe.json'), {'updated': P.now_kst().isoformat(timespec='minutes'), 'errors': errs, 'syms': u})
    return u, errs


# ───────────── 일봉 ─────────────
def _merge(old, new, mk=None):
    """겹친 날짜의 조정가가 0.2% 넘게 바뀌면(분할·배당 재조정) None → 처음부터 다시."""
    om = {r['date']: r for r in old}
    for r in new:
        o = om.get(r['date'])
        if o and o.get('adjclose') and r.get('adjclose') and abs(r['adjclose'] / o['adjclose'] - 1) > 0.002 and r['date'] < new[-1]['date']:
            return None
    # 새로 받은 구간이 기준: 그 앞의 옛 줄 + 새 줄(옛 파일에 남은 덜 끝난 봉·사라진 날짜는 버림)
    # 다만 원천이 비운 거래일은 옛 줄로 메운다(prices.lost_rows)
    return [o for o in old if o['date'] < new[0]['date']] + sorted(list(new) + P.lost_rows(old, new, mk), key=lambda r: r['date'])


def _refill(was, new, mk):
    """처음부터 다시 받은 줄 + 원천이 비운 거래일의 옛 줄."""
    return sorted(list(new) + P.lost_rows(was, new, mk), key=lambda r: r['date'])


def _changed(a, b):
    if not a:
        return True
    for k in ('open', 'high', 'low', 'close', 'adjclose', 'volume'):
        x, y = a.get(k), b.get(k)
        if (x is None) != (y is None) or (x is not None and abs((x or 0) - (y or 0)) > 1e-6 * max(1, abs(y or 0))):
            return True
    return False


def daily(group='us', only_stale=False, max_new=150, deadline=None, workers=6, only=None):
    pool = pool_root()
    u, errs = universe(pool)
    idx_p = os.path.join(pool, 'bars', '_index.json')
    idx = jload(idx_p, {}) or {}
    now = P.now_kst()
    syms = [s for s in sorted(u) if (P.market_of(s) == 'kr') == (group == 'kr')]
    if only:
        syms = [s for s in syms if s in only] or list(only)
    todo, new_n = [], 0
    for s in syms:
        exp = P.expected_date(s, now).isoformat()
        last = (idx.get(s) or {}).get('last')
        if only_stale and last and last >= exp and P.market_of(s) not in ('24h', 'other') and s not in P.VIX_FAMILY:
            # VIX 계열(6개)은 회차마다 다시 받는다 — 정산값·CBOE 공식값으로 마지막 봉이 고쳐질 수 있음(core/data/VIX.md)
            continue  # 환율·선물·코인·해외 지수(25개 안팎)는 날짜 기준이 느슨해 회차마다 다시 받음
        frm = dt.date.fromisoformat((u.get(s) or {}).get('from', '2020-01-01'))
        e0 = idx.get(s) or {}
        first = e0.get('first')
        # 처음이거나, 지금 요구 깊이(from)가 예전에 처음부터 받은 깊이보다 더 앞이고 가진 첫 날도 그보다 늦을 때만 처음부터
        full = not first or (first > (frm + dt.timedelta(days=7)).isoformat() and e0.get('full_from', '9999') > frm.isoformat())
        if full:
            if new_n >= max_new:
                continue
            new_n += 1
        todo.append((s, frm, full))
    stamp = now.isoformat(timespec='seconds')
    jpath = os.path.join(pool, 'journal', now.strftime('%Y-%m-%d') + '.csv')
    jnew = not os.path.exists(jpath)
    jf = open(jpath, 'a', encoding='utf-8', newline='')
    jw = csv.writer(jf)
    if jnew:
        jw.writerow(['sym', 'date', 'open', 'high', 'low', 'close', 'adjclose', 'volume', 'div', 'split', 'src', 'fetched_at'])
    stats = {'n': len(todo), 'ok': 0, 'fail': [], 'full': 0, 'rows_new': 0, 'calls': 0, 'kept': {}}
    stop_at = None
    if deadline:
        h, m = map(int, deadline.split(':'))
        stop_at = now.replace(hour=h, minute=m, second=0, microsecond=0)

    def one(item):
        s, frm, full = item
        if stop_at and P.now_kst() >= stop_at:
            return s, None, 'deadline', 0
        path = os.path.join(pool, 'bars', P.fname(s) + '.csv')
        was = P.read_bars(path)
        old = [] if full else was
        start = frm if (full or not old) else dt.date.fromisoformat(old[-1]['date']) - dt.timedelta(days=20)
        calls = 1
        try:
            new, _ = P.yahoo_daily(s, start)
            if not new:
                return s, None, '빈 응답', calls
            mk = P.market_of(s)
            merged = _merge(old, new, mk) if old else _refill(was, new, mk)
            if merged is None:  # 재조정 → 처음부터
                new, _ = P.yahoo_daily(s, frm); calls += 1
                merged, old = _refill(was, new, mk), []
            om = {r['date']: r for r in old}
            changed = [r for r in new if _changed(om.get(r['date']), r)]
            P.write_bars(path, merged)
            got = {r['date'] for r in new}
            kept = [r['date'] for r in merged if r['date'] > new[0]['date'] and r['date'] not in got]
            was_full = full or not old
            # 줄 전체를 돌려주면 종목 수만큼 메모리에 쌓여 1.3GB까지 감(12/30 서버가 멈춤) → 뒤에서 쓰는 것만
            return s, (merged[0]['date'], merged[-1]['date'], len(merged), len(changed), merged[-1:] if was_full else changed[-5:], was_full, kept), None, calls
        except Exception as e:
            return s, None, str(e)[:120], calls

    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(one, it) for it in todo]
        for fu in as_completed(futs):
            s, res, err, calls = fu.result()
            stats['calls'] += calls
            if err:
                if err != 'deadline':
                    stats['fail'].append(s)
                    e = idx.setdefault(s, {}); e['fail'] = e.get('fail', 0) + 1; e['err'] = err
                continue
            first, last, rows_n, new_rows, tail, was_full, kept = res
            if kept:
                stats['kept'][s] = kept
            stats['ok'] += 1; stats['full'] += int(was_full); stats['rows_new'] += new_rows
            ff = (idx.get(s) or {}).get('full_from')
            if was_full:
                ff = min(ff or '9999', (u.get(s) or {}).get('from', '2020-01-01'))
            idx[s] = {'first': first, 'last': last, 'rows': rows_n, 'fetched': stamp, 'src': 'yahoo', 'fail': 0, 'full_from': ff}
            for r in tail:
                jw.writerow([s, r['date']] + [r.get(k) if r.get(k) is not None else '' for k in P.COLS[1:]] + ['yahoo', stamp])
    jf.close()
    jsave(idx_p, idx)
    # 묵음: 이 회차 대상 전체 기준
    stale = [s for s in syms if (idx.get(s) or {}).get('last', '') < P.expected_date(s, now).isoformat()]
    man_p = os.path.join(pool, 'manifest.json')
    man = jload(man_p, {}) or {}
    asof = P.last_us_session(now).isoformat() if group == 'us' else P.expected_date('005930.KS', now).isoformat()
    rnd = {'at': stamp, 'expected': asof, 'universe': len(syms), 'fetched': stats['n'], 'ok': stats['ok'], 'full': stats['full'],
           'rows_new': stats['rows_new'], 'calls': stats['calls'], 'fail': stats['fail'][:50], 'fail_n': len(stats['fail']),
           'stale_n': len(stale), 'stale': stale[:50], 'only_stale': only_stale, 'source_errors': errs,
           'kept_n': len(stats['kept']), 'kept': dict(sorted(stats['kept'].items())[:20])}   # 원천이 비워 옛 줄로 메운 날
    # asof = 거의 모두(98%)가 기대 날짜에 닿았으면 그 날짜
    rnd['asof'] = asof if len(stale) <= max(2, 0.02 * len(syms)) else None
    man.setdefault('daily', {})[group] = rnd
    hist = man.setdefault('rounds', [])
    hist.append({'kind': 'daily-' + group, **{k: rnd[k] for k in ('at', 'expected', 'asof', 'fetched', 'ok', 'fail_n', 'stale_n', 'calls')}})
    man['rounds'] = hist[-60:]
    jsave(man_p, man, indent=1)
    print(f'일봉 {group}: 대상 {len(syms)} · 받음 {stats["ok"]}/{stats["n"]}(처음부터 {stats["full"]}) · 새 봉 {stats["rows_new"]} · 호출 {stats["calls"]} · 실패 {len(stats["fail"])} · 묵음 {len(stale)} · 옛 줄로 메움 {len(stats["kept"])} · asof {rnd["asof"] or "아직(" + asof + " 기대)"}')
    if errs:
        print('원천 못 읽음(지난 목록 씀):', '; '.join(errs))
    return rnd


# ───────────── 장중 ─────────────
def live(force=False, hub=None, every=30):
    pool = pool_root()
    now = P.now_kst()
    if not force and not P.us_market_open(now) and not (P.us_market_open(now - dt.timedelta(minutes=12))):
        print('장 밖 — 건너뜀'); return None
    u, _ = universe(pool, save=False)
    syms = sorted(s for s, v in u.items() if v.get('live'))
    got = P.yahoo_spark(syms) if syms else {}
    qp = os.path.join(pool, 'quote.json')
    old = (jload(qp, {}) or {}).get('q', {})
    stamp = now.isoformat(timespec='seconds')
    if not got:   # 하나도 못 받았으면 앞 값과 앞 시각을 그대로 둔다(묵은 값에 새 시각이 찍혀 새것처럼 보이던 것 — 편지 20261225-1938)
        man_p = os.path.join(pool, 'manifest.json')
        man = jload(man_p, {}) or {}
        man['live'] = {**(man.get('live') or {}), 'tried': stamp, 'asked': len(syms), 'got': 0}
        jsave(man_p, man, indent=1)
        print(f'장중: 0/{len(syms)}종목 — 받은 것이 없어 앞 값과 시각을 그대로 둠')
        return man['live']
    q = dict(old); q.update(got)
    jsave(qp, {'at': stamp, 'n': len(got), 'asked': len(syms), 'q': q})
    ch = {s: v for s, v in got.items() if old.get(s, [None])[0] != v[0]}
    if ch:
        with open(os.path.join(pool, 'intraday', now.strftime('%Y-%m-%d') + '.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'at': stamp, 'q': ch}, separators=(',', ':')) + '\n')
    man_p = os.path.join(pool, 'manifest.json')
    man = jload(man_p, {}) or {}
    man['live'] = {'at': stamp, 'asked': len(syms), 'got': len(got), 'changed': len(ch), 'calls': (len(syms) + 19) // 20,
                   'missing': sorted(set(syms) - set(got))[:30]}
    jsave(man_p, man, indent=1)
    print(f'장중: {len(got)}/{len(syms)}종목 · 바뀜 {len(ch)} · 호출 {(len(syms) + 19) // 20}')
    if hub:  # 허브 요약은 30분에 한 번만(커밋을 늘리지 않게) — 신선도 감시가 장중 마지막 시각을 봄
        old_st = jload(os.path.join(hub, 'core', 'data', 'prices', 'status.json'), {}) or {}
        try:
            last = dt.datetime.fromisoformat(old_st.get('updated'))
        except Exception:
            last = None
        if not last or (now - last).total_seconds() >= every * 60 - 30:
            status(hub)
    return man['live']


# ───────────── 허브 요약 ─────────────
def status(hub):
    pool = pool_root(create=False)
    man = jload(os.path.join(pool, 'manifest.json'), {}) or {}
    uni = jload(os.path.join(pool, 'universe.json'), {}) or {}
    syms = uni.get('syms', {})
    per = {}
    for s, v in syms.items():
        for a in v.get('apps', []):
            per[a] = per.get(a, 0) + 1
    cons = load_consumers()
    sample = {}
    for s in ('SPY', '^GSPC', '^VIX', 'KRW=X'):
        rows = P.read_bars(os.path.join(pool, 'bars', P.fname(s) + '.csv'))
        if rows:
            sample[s] = {'date': rows[-1]['date'], 'close': round(rows[-1]['close'], 4)}
    out = {'_설명': '공동 시세 풀 요약(서버 pool.py status가 일봉 회차마다 씀). 원본은 서버 /srv/seoks/data/prices — core/data/PRICES.md',
           'updated': P.now_kst().isoformat(timespec='minutes'),
           'daily': {g: {k: r.get(k) for k in ('at', 'expected', 'asof', 'universe', 'ok', 'fail_n', 'stale_n', 'calls')} for g, r in (man.get('daily') or {}).items()},
           'live': {k: (man.get('live') or {}).get(k) for k in ('at', 'asked', 'got')},
           'universe': {'all': len(syms), 'live': sum(1 for v in syms.values() if v.get('live')), 'apps': per, 'errors': uni.get('errors', [])},
           'modes': {a: c.get('mode') for a, c in cons.items()},
           'sample': sample}
    kw = jload(os.path.join(hub, 'core', 'data', 'kiwoom', 'kr_shadow.json'), {}) or {}
    if kw.get('summary'):  # O-hq-키움풀(12/3): 국내 일봉 키움 그림자 — '키움 일치율'(2주 99% 넘으면 국내 1순위 전환 후보)
        s = kw['summary']
        out['kiwoom'] = {'키움 일치율': s.get('match_rate'), '2주 일치율': s.get('rate_14d'), '2주 날 수': s.get('days_14d'),
                         'asof': kw.get('asof'), 'compared': s.get('compared'), 'diff_n': s.get('diff_n'),
                         '전환 후보': s.get('switch_candidate'), 'src': 'core/data/kiwoom/kr_shadow.json'}
    try:  # O-hq-알파카(12/3): 미국 일봉 알파카 그림자 — '알파카 일치율'(2주 99%·10일이면 야후 실패 때 대체 후보)
        al = (jload(os.path.join(hub, 'core', 'data', 'alpaca', 'status.json'), {}) or {}).get('daily') or {}
        if al.get('compared'):
            out['alpaca'] = {'알파카 일치율': al.get('알파카 일치율'), '2주 일치율': al.get('rate_14d'), '2주 날 수': al.get('days_14d'),
                             'asof': al.get('asof'), 'feed': al.get('feed'), 'compared': al.get('compared'), 'diff_n': al.get('diff_n'),
                             '대체 후보': al.get('backup_candidate'), 'src': 'core/data/alpaca/status.json'}
    except Exception:
        pass
    d = os.path.join(hub, 'core', 'data', 'prices')
    os.makedirs(d, exist_ok=True)
    jsave(os.path.join(d, 'status.json'), out, indent=1)
    print('요약:', json.dumps(out['daily'], ensure_ascii=False)[:300])


def doctor(hub):
    """서버 상태를 허브 core/data/prices/doctor.txt로(키·비밀 없음): 풀 자리·파일 수·manifest·작업 기록 끝."""
    lines = [f'점검 {P.now_kst():%Y-%m-%d %H:%M} KST']
    try:
        p = pool_root()
        n = len(glob.glob(os.path.join(p, 'bars', '*.csv')))
        du = sum(os.path.getsize(f) for f in glob.glob(os.path.join(p, 'bars', '*.csv'))) // (1 << 20)
        lines += [f'풀 자리 {p} · 일봉 파일 {n}개 · {du}MB', json.dumps(jload(os.path.join(p, 'manifest.json'), {}), ensure_ascii=False)[:3000]]
        st = os.statvfs(p); lines.append(f'디스크 남음 {st.f_bavail * st.f_frsize // (1 << 30)}GB')
    except BaseException as e:
        lines.append(f'풀 오류: {e}')
    for job in ('prices-backfill', 'prices-daily', 'prices-shadow', 'prices-live'):
        lp = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'logs', job + '.log')
        if os.path.exists(lp):
            tail = open(lp, encoding='utf-8', errors='replace').read().splitlines()[-25:]
            lines += [f'── {job}.log 끝'] + [l for l in tail if 'TOKEN' not in l.upper() and 'KEY' not in l.upper()]
        else:
            lines.append(f'── {job}.log 없음')
    d = os.path.join(hub, 'core', 'data', 'prices'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'doctor.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines[:6]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['daily', 'live', 'status', 'universe', 'doctor'])
    ap.add_argument('--group', default='us', choices=['us', 'kr'])
    ap.add_argument('--only-stale', action='store_true')
    ap.add_argument('--max-new', type=int, default=150)
    ap.add_argument('--deadline')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--status', action='store_true', help='live: 허브 요약도(30분에 한 번)')
    a = ap.parse_args()
    if a.cmd == 'daily':
        daily(a.group, a.only_stale, a.max_new, a.deadline, a.workers, a.only)
    elif a.cmd == 'live':
        live(a.force, a.hub if a.status else None)
    elif a.cmd == 'status':
        status(a.hub)
    elif a.cmd == 'doctor':
        doctor(a.hub)
    else:
        u, errs = universe(save=False)
        per = {}
        for v in u.values():
            for x in v['apps']:
                per[x] = per.get(x, 0) + 1
        print(json.dumps({'all': len(u), 'kr': sum(1 for s in u if P.market_of(s) == 'kr'), 'live': sum(1 for v in u.values() if v['live']),
                          'apps': per, 'errors': errs}, ensure_ascii=False))


if __name__ == '__main__':
    main()
