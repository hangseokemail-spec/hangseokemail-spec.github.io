#!/usr/bin/env python3
"""알파카(alpaca.markets) 시세 data API — 공동 시세 풀의 미국 일봉·장중 **그림자** 원천 (O-hq-알파카, 2026-12-03).

선생님 12/3 05:02 "알파카 오케이. 확인해보고". 앱은 알파카를 직접 부르지 않는다 — 이 파일 하나가 부르고, 결과는
서버 `$RUNNER_ROOT/data/alpaca/<날짜>/`(90일)와 허브 `core/data/alpaca/` 작은 요약에만 둔다. 지금은 쌓고 비교만(점수·화면에 안 씀).

  python3 core/data/alpaca.py daily --hub .   # 미국 일봉(SIP, 15분 지난 값은 무료) vs 풀(야후) 같은 날 종가 — 0.3% 넘으면 표시
  python3 core/data/alpaca.py live --hub .    # 장중 스냅샷(IEX) vs 풀 quote.json — 서버에만 쌓고 허브 요약은 daily가 묶음
  python3 core/data/alpaca.py news --hub .    # 뉴스(Benzinga 등) → 사건 장부 kind 'alpaca_news'(비공개 그림자, 지금 화면·앱에 안 씀)

지킬 것: 키 ALPACA_API_KEY_ID·ALPACA_API_SECRET은 서버 /etc/seoks/secrets.env에만. 시세 주소 data.alpaca.markets만 —
주문·계좌(api.alpaca.markets·paper-api.alpaca.markets)는 코드가 부르지 않고 막는다. 무료 한도 분당 200회(머리말로 확인).
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
DATA = 'https://data.alpaca.markets'
READ_PATHS = ('/v2/stocks/bars', '/v2/stocks/snapshots', '/v1beta1/news')  # 조회 주소만
FLAG = 0.003      # 0.3% 넘으면 '다름'
NEAR = 0.0005     # 0.05% 안이면 '같음'


def now_kst():
    return dt.datetime.now(KST)


def jload(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def jsave(p, obj, indent=1):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.write('\n')
    os.replace(tmp, p)


def data_root(day=None):
    base = (os.path.join(os.environ['RUNNER_ROOT'], 'data', 'alpaca') if os.environ.get('RUNNER_ROOT')
            else os.path.join(HUB, 'core', 'data', 'store', 'alpaca'))
    return os.path.join(base, day) if day else base


def hub_dir(hub):
    d = os.path.join(hub, 'core', 'data', 'alpaca')
    os.makedirs(d, exist_ok=True)
    return d


def prune(base, keep_days=90):
    cut = (now_kst().date() - dt.timedelta(days=keep_days)).isoformat()
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if len(n) == 10 and n[4] == '-' and n < cut:
            shutil.rmtree(os.path.join(base, n), ignore_errors=True)


def to_alp(sym):
    return sym.replace('-', '.')    # 야후 BRK-B → 알파카 BRK.B


class Client:
    def __init__(self):
        self.key = os.environ.get('ALPACA_API_KEY_ID', '').strip()
        self.sec = os.environ.get('ALPACA_API_SECRET', '').strip()
        self.calls, self.errors, self.rate = 0, [], {}

    def has_keys(self):
        return bool(self.key and self.sec)

    def get(self, path, params, tries=3):
        if path not in READ_PATHS:
            raise ValueError('허용되지 않은 알파카 주소(시세 조회만)')
        url = DATA + path + '?' + urllib.parse.urlencode(params)
        last = None
        for i in range(tries):
            if self.rate.get('remaining') is not None and self.rate['remaining'] < 5:
                wait = max(1, min(60, self.rate.get('reset', 0) - time.time()))
                time.sleep(wait)
            req = urllib.request.Request(url, headers={'APCA-API-KEY-ID': self.key, 'APCA-API-SECRET-KEY': self.sec,
                                                       'Accept': 'application/json', 'User-Agent': 'seoks-pool/1'})
            self.calls += 1
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    self._rate(r.headers)
                    return 200, json.loads(r.read().decode('utf-8') or 'null')
            except urllib.error.HTTPError as e:
                self._rate(e.headers or {})
                last = e.code
                if e.code == 429 or e.code >= 500:
                    time.sleep(10 * (i + 1))
                    continue
                return e.code, None
            except Exception as e:  # 연결 — 종류 이름만
                last = type(e).__name__
                time.sleep(3)
        self.errors.append(f'{path} {last}')
        return last, None

    def _rate(self, h):
        try:
            low = {k.lower(): v for k, v in dict(h).items()}
            if 'x-ratelimit-limit' in low:
                self.rate = {'limit': int(low['x-ratelimit-limit']), 'remaining': int(low.get('x-ratelimit-remaining', 0)),
                             'reset': int(low.get('x-ratelimit-reset', 0))}
        except Exception:
            pass

    def brief(self):
        return {'calls': self.calls, 'rate_limit_per_min': self.rate.get('limit'), 'errors': self.errors[:5]}


def bars(c, syms, start, end, feed):
    """{알파카 기호: [bar…]} — 100개씩, next_page_token으로 끝까지. (상태 코드, 결과)."""
    out, code = {}, 200
    for i in range(0, len(syms), 100):
        chunk = syms[i:i + 100]
        tok = None
        for _ in range(50):
            p = {'symbols': ','.join(chunk), 'timeframe': '1Day', 'start': start, 'feed': feed,
                 'adjustment': 'raw', 'limit': 10000}
            if end:  # 무료 계정 SIP는 end를 빼야 '15분 전까지'로 알아서 맞춤(날짜만 주면 그날 끝으로 읽혀 403 — 12/3 첫 실행)
                p['end'] = end
            if tok:
                p['page_token'] = tok
            code, j = c.get('/v2/stocks/bars', p)
            if code != 200 or j is None:
                return code, out
            for s, bs in (j.get('bars') or {}).items():
                out.setdefault(s, []).extend(bs or [])
            tok = j.get('next_page_token')
            if not tok:
                break
    return code, out


def us_universe(pool):
    import prices as P
    uni = (jload(os.path.join(pool, 'universe.json'), {}) or {}).get('syms', {}) if pool else {}
    return sorted(s for s in uni if P.market_of(s) == 'us' and not s.startswith('^'))


def write_part(hub, part, obj):
    d = hub_dir(hub)
    jsave(os.path.join(d, part + '.json'), obj)
    st = jload(os.path.join(d, 'status.json'), {}) or {}
    st['_설명'] = ('알파카 시세 data API 원천 요약(O-hq-알파카). 값은 서버 /srv/seoks/data/alpaca/<날짜>/에만 — 여기는 개수·일치율·시각. '
                 'mode shadow = 쌓고 비교만. core/data/PRICES.md 10절')
    head = {k: obj.get(k) for k in ('made', 'ok', 'asof', 'feed', 'error') if obj.get(k) is not None}
    head.update(obj.get('summary') or {})
    st[part] = head
    st['updated'] = obj.get('made')
    jsave(os.path.join(d, 'status.json'), st)


# ───────────── ① 미국 일봉 그림자(daily) ─────────────
def daily(hub, limit=None):
    sys.path.insert(0, HERE)
    import prices as P
    c = Client()
    out = {'made': now_kst().isoformat(timespec='minutes'), 'ok': False,
           'src': '알파카 /v2/stocks/bars 1Day raw(SIP, 무료는 15분 지난 값) vs 공동 시세 풀 close(야후, 분할 반영 체결가)'}
    if not c.has_keys():
        out['error'] = '키 없음 — 건너뜀'; write_part(hub, 'daily', out); print(out['error']); return 0
    pool = P.pool_dir()
    syms = us_universe(pool)
    if limit:
        syms = syms[:limit]
    exp = P.expected_date('SPY')
    start = (exp - dt.timedelta(days=10)).isoformat()
    end = None
    amap = {to_alp(s): s for s in syms}
    feed = 'sip'
    code, got = bars(c, list(amap), start, end, feed)
    if code != 200 or not got:
        out['sip_fail'] = code
        feed = 'iex'
        code, got = bars(c, list(amap), start, end, feed)
    out['feed'] = feed
    for a in got:   # 기대 날짜 뒤(장중 덜 끝난 봉)는 버림
        got[a] = [b for b in got[a] if b['t'][:10] <= exp.isoformat()]
    keep, cmp_rows, diffs, near, backup, no_alp, vol_ratio = {}, 0, [], 0, [], [], []
    for a, s in amap.items():
        bs = sorted(got.get(a) or [], key=lambda b: b['t'])
        if not bs:
            no_alp.append(s); continue
        keep[s] = [[b['t'][:10], b.get('o'), b.get('h'), b.get('l'), b.get('c'), b.get('v')] for b in bs[-5:]]
        ad = {b['t'][:10]: b for b in bs}
        pb = P.read_bars(os.path.join(pool, 'bars', P.fname(s) + '.csv'))[-12:] if pool else []
        pd_ = {b['date']: b for b in pb}
        if exp.isoformat() in ad and exp.isoformat() not in pd_:
            backup.append(s)             # 풀(야후)엔 없고 알파카엔 있는 날 — 대체 원천 후보
        common = sorted(set(ad) & set(pd_))
        if not common:
            continue
        d0 = common[-1]
        pc, ac = pd_[d0].get('close'), ad[d0].get('c')
        if not pc or not ac:
            continue
        cmp_rows += 1
        dc = ac / pc - 1
        if abs(dc) <= NEAR:
            near += 1
        if abs(dc) > FLAG:
            diffs.append({'sym': s, 'd': d0, 'alpaca': ac, 'pool': round(pc, 4), 'pct': round(dc * 100, 3), 'src': pd_[d0].get('src') or ''})
        pv, av = pd_[d0].get('volume'), ad[d0].get('v')
        if pv and av:
            vol_ratio.append(av / pv)
    day = now_kst().strftime('%Y-%m-%d')
    dr = data_root(day)
    jsave(os.path.join(dr, 'us_daily.json'), {'made': out['made'], 'feed': feed, 'rows': 'd,o,h,l,c,v', 'syms': keep}, indent=None)
    jsave(os.path.join(dr, 'us_shadow.json'), {'made': out['made'], 'diffs': diffs, 'backup': backup, 'no_alpaca': no_alp}, indent=None)
    match = cmp_rows - len(diffs)
    rate = round(match / cmp_rows, 4) if cmp_rows else None
    logp = os.path.join(hub_dir(hub), 'daily_log.jsonl')
    hist = []
    try:
        hist = [json.loads(x) for x in open(logp, encoding='utf-8') if x.strip()]
    except OSError:
        pass
    hist = [h for h in hist if h.get('day') != day] + [{'day': day, 'asof': exp.isoformat(), 'feed': feed, 'n': cmp_rows,
                                                         'match': match, 'near': near, 'backup': len(backup)}]
    hist = hist[-120:]
    with open(logp, 'w', encoding='utf-8') as f:
        for h in hist:
            f.write(json.dumps(h, ensure_ascii=False) + '\n')
    cut = (now_kst().date() - dt.timedelta(days=14)).isoformat()
    h14 = [h for h in hist if h['day'] >= cut and h.get('n')]
    n14, m14 = sum(h['n'] for h in h14), sum(h['match'] for h in h14)
    rate14 = round(m14 / n14, 4) if n14 else None
    vol_ratio.sort()
    out.update(ok=bool(keep), asof=exp.isoformat(), summary={
        'universe': len(syms), 'got': len(keep), 'compared': cmp_rows, 'match': match, '알파카 일치율': rate,
        'near_rate': round(near / cmp_rows, 4) if cmp_rows else None, 'diff_n': len(diffs),
        'backup_n': len(backup), 'no_alpaca_n': len(no_alp),
        'vol_ratio_median': round(vol_ratio[len(vol_ratio) // 2], 3) if vol_ratio else None,
        'rate_14d': rate14, 'days_14d': len(h14),
        'backup_candidate': bool(rate14 is not None and rate14 >= 0.99 and len(h14) >= 10)},
        top_diffs=sorted(diffs, key=lambda x: -abs(x['pct']))[:12], no_alpaca_sample=no_alp[:15],
        rule='같은 날 종가: 알파카 raw close vs 풀 close가 0.3% 넘게 다르면 다름(0.05% 안은 near). 분할 당일은 다를 수 있음. '
             'IEX 피드면 거래소 한 곳 체결이라 종가·거래량이 다를 수 있음 — SIP를 먼저 씀',
        **c.brief())
    write_part(hub, 'daily', out)
    prune(data_root())
    print(f"알파카 미국 일봉 그림자({feed}): 받음 {len(keep)}/{len(syms)} · 비교 {cmp_rows} · 일치 {match} ({rate}) · "
          f"대체 후보 {len(backup)} · 알파카 없음 {len(no_alp)} · 호출 {c.calls} · 한도 {c.rate.get('limit')}/분")
    return 0


# ───────────── ② 장중 그림자(live) ─────────────
def live(hub):
    sys.path.insert(0, HERE)
    import prices as P
    c = Client()
    if not c.has_keys():
        print('키 없음 — 건너뜀'); return 0
    pool = P.pool_dir()
    q = (jload(os.path.join(pool, 'quote.json'), {}) or {}) if pool else {}
    quotes = q.get('q') or {}          # {종목: [가격, 등락%, 시각(초), 전일종가, 거래량]} — pool.live
    syms = sorted(s for s in quotes if P.market_of(s) == 'us' and not s.startswith('^'))
    amap = {to_alp(s): s for s in syms}
    snaps = {}
    for i in range(0, len(amap), 100):
        code, j = c.get('/v2/stocks/snapshots', {'symbols': ','.join(list(amap)[i:i + 100]), 'feed': 'iex'})
        if code == 200 and j:
            snaps.update(j)
    rows, diffs = 0, []
    for a, s in amap.items():
        lt = ((snaps.get(a) or {}).get('latestTrade') or {})
        qv = quotes.get(s) or []
        pv = qv[0] if qv else None
        if not lt.get('p') or not pv:
            continue
        rows += 1
        d = lt['p'] / pv - 1
        if abs(d) > FLAG:
            diffs.append({'sym': s, 'alpaca': lt['p'], 'pool': pv, 'pct': round(d * 100, 3), 't': lt.get('t')})
    rec = {'at': now_kst().isoformat(timespec='minutes'), 'pool_quote_at': q.get('at'), 'asked': len(amap),
           'got': len(snaps), 'compared': rows, 'diff_n': len(diffs), 'top': sorted(diffs, key=lambda x: -abs(x['pct']))[:5],
           **c.brief()}
    day = now_kst().strftime('%Y-%m-%d')
    p = os.path.join(data_root(day), 'live.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    print(f"알파카 장중 그림자: 받음 {len(snaps)}/{len(amap)} · 비교 {rows} · 0.3% 넘음 {len(diffs)} · 호출 {c.calls}")
    return 0


def live_summary():
    """최근 장중 기록(서버) → daily 요약에 붙일 머리."""
    base = data_root()
    days = sorted(n for n in os.listdir(base) if len(n) == 10)[-3:] if os.path.isdir(base) else []
    recs = []
    for d in days:
        try:
            recs += [json.loads(x) for x in open(os.path.join(base, d, 'live.jsonl'), encoding='utf-8') if x.strip()]
        except OSError:
            pass
    if not recs:
        return None
    n = sum(r.get('compared', 0) for r in recs)
    bad = sum(r.get('diff_n', 0) for r in recs)
    return {'rounds': len(recs), 'last': recs[-1].get('at'), 'compared': n, 'diff_n': bad,
            '장중 일치율': round((n - bad) / n, 4) if n else None}


# ───────────── ③ 뉴스 그림자(news) ─────────────
NEWS_PAGES = 60


def _pub(url):
    """기사 매체 = 주소 도메인(www. 뺌). metrics.source는 모두 'fiscal.ai'(중계처)라 매체를 셀 때는 이것을 쓴다(12/13 알파카 대조·대행 H4)."""
    m = re.match(r'https?://([^/]+)', str(url or ''))
    d = m.group(1).lower() if m else ''
    return d[4:] if d.startswith('www.') else d


def news(hub):
    sys.path.insert(0, HERE)
    import feed as F
    import ledger as L
    c = Client()
    if not c.has_keys():
        F.report('feed-alpaca-news', True, skipped='키 없음'); return 0
    stp = os.path.join(data_root(), 'news_state.json')
    st = jload(stp, {}) or {}
    since = st.get('last') or (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)).strftime('%Y-%m-%dT%H:%M:%SZ')
    tok, items = None, []
    # 한 회차 50×NEWS_PAGES건 — 10쪽(500건)·하루 2번이면 하루 보도 1,500건 안팎을 못 따라가 12/7에서 멈춰 있었다
    # (P_crowd가 늘 0건→1.0, 12/10 뇌 로직 검수 8). 60쪽(3,000건)이면 밀린 몫을 하루 안에 따라잡고 그 뒤엔 일찍 끝남.
    for _ in range(NEWS_PAGES):
        p = {'start': since, 'limit': 50, 'sort': 'asc', 'include_content': 'false'}
        if tok:
            p['page_token'] = tok
        code, j = c.get('/v1beta1/news', p)
        if code != 200 or not j:
            break
        items += j.get('news') or []
        tok = j.get('next_page_token')
        if not tok:
            break
    ev = []
    for n in items:
        if not n.get('id') or not n.get('created_at'):
            continue
        ev.append({'id': f"alpaca-news-{n['id']}", 'src': 'alpaca', 'kind': 'alpaca_news', 'known_at': n['created_at'],
                   'grade': 'C', 'syms': [s.replace('.', '-') for s in (n.get('symbols') or [])][:20],
                   'title': (n.get('headline') or '')[:300], 'summary': (n.get('summary') or '')[:600],
                   'url': n.get('url'), 'metrics': {'source': n.get('source'), 'pub': _pub(n.get('url')), 'author': n.get('author'), 'shadow': True}})
    added = L.put_events(ev) if ev else 0
    if items:
        st['last'] = max(n['created_at'] for n in items if n.get('created_at'))
    st['at'] = now_kst().isoformat(timespec='minutes')
    jsave(stp, st)
    srcs = sorted({(n.get('source') or '') for n in items})
    F.report('feed-alpaca-news', not c.errors, got=len(items), events_added=added, sources=srcs[:8], calls=c.calls,
             note='알파카 뉴스 그림자(O-hq-알파카) — 사건 장부 kind alpaca_news(비공개), 지금 앱·화면에 안 씀',
             error_sample=c.errors[:3], errors=len(c.errors))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['daily', 'live', 'news'])
    ap.add_argument('--hub', default=os.getcwd() if os.path.isdir(os.path.join(os.getcwd(), 'core', 'data')) else HUB)
    ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    if a.what == 'daily':
        r = daily(a.hub, a.limit)
        ls = live_summary()
        if ls:
            st = jload(os.path.join(hub_dir(a.hub), 'status.json'), {}) or {}
            st['live'] = ls
            jsave(os.path.join(hub_dir(a.hub), 'status.json'), st)
        return r
    if a.what == 'live':
        return live(a.hub)
    return news(a.hub)


if __name__ == '__main__':
    sys.exit(main())
