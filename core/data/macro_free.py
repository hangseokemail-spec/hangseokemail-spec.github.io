#!/usr/bin/env python3
"""가입·키 없는 무료 원천 — 공동 데이터 풀의 매크로 그림자 재료 (O-hq-무료원천3, 2026-12-03).

선생님 12/3 05:12 "1번 바로 진행해". 앱은 이 원천들을 직접 부르지 않는다 — 이 파일 하나가 부르고,
서버 `$RUNNER_ROOT/data/macro/`(90일)와 허브 `core/series/` 작은 시계열·`core/data/macro_free/status.json`에만 둔다.
지금은 쌓고 비교만(점수·화면에 안 씀 — 편입은 검증실 심사 → core/series/registry.json 단계).

  python3 core/data/macro_free.py tga --hub . [--backfill]   # 미국 재무부 TGA 일별 잔고(FiscalData DTS, 2015~)
  python3 core/data/macro_free.py odds --hub .               # 사건 확률: Kalshi·Polymarket 매크로 시장만(FOMC·경기침체·CPI)

지킬 것: 키 없음. 정치·선거·스포츠 시장은 받지 않는다(시리즈·사건 이름을 정해 두고 그것만 찾음).
실패해도 다른 작업에 영향 없게 — 오류는 status.json에 적고(작업표 commit always) 끝 상태 1, 남의 파일은 건드리지 않음.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import once  # noqa: E402
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0 (seoks macro_free)'
FISCAL = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance'
KALSHI = 'https://api.elections.kalshi.com/trade-api/v2'
POLY = 'https://gamma-api.polymarket.com'
# TGA 줄 이름이 시기마다 다름(12/3 확인): ~2021-09 'Federal Reserve Account'(close_today_bal) · 2021-10~2022-04 'Treasury General Account (TGA)'(close)
# · 2022-04-18~ 'Treasury General Account (TGA) Closing Balance'(값이 open_today_bal 칸에 있음). 단위 백만 달러 → 10억 달러(FRED WTREGEN과 같게)
TGA_TYPES = ['Treasury General Account (TGA) Closing Balance', 'Treasury General Account (TGA)', 'Federal Reserve Account']
GAP = 0.10        # 두 곳 확률이 10%p 넘게 다르면 표시
CALLS = {'fiscal': 0, 'kalshi': 0, 'polymarket': 0}


def now_kst():
    return dt.datetime.now(KST)


def jload(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def jsave(p, obj, indent=1):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=(',', ':') if indent is None else None)
        f.write('\n')
    os.replace(tmp, p)


def data_root(part, day=None):
    base = (os.path.join(os.environ['RUNNER_ROOT'], 'data', 'macro', part) if os.environ.get('RUNNER_ROOT')
            else os.path.join(HUB, 'core', 'data', 'store', 'macro', part))
    p = os.path.join(base, day) if day else base
    os.makedirs(p, exist_ok=True)
    return p


def prune(base, keep_days=90):
    cut = (now_kst().date() - dt.timedelta(days=keep_days)).isoformat()
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if len(n) == 10 and n[4] == '-' and n < cut:
            shutil.rmtree(os.path.join(base, n), ignore_errors=True)


def _ctx():
    for p in (os.environ.get('SSL_CERT_FILE'), '/root/.ccr/ca-bundle.crt'):
        if p and os.path.exists(p):
            return ssl.create_default_context(cafile=p)
    return ssl.create_default_context()


def get_json(url, src, timeout=30, tries=3):
    if src in ('kalshi', 'polymarket'):   # 몇 분 앞에 돈 macro-us의 원문이 있으면 그것을 쓴다
        return json.loads(once.fetch(url, lambda: json.dumps(_get_json(url, src, timeout, tries)).encode(), 1200))
    return _get_json(url, src, timeout, tries)


def _get_json(url, src, timeout, tries):
    last = None
    for k in range(tries):
        CALLS[src] = CALLS.get(src, 0) + 1
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=timeout, context=_ctx()) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code not in (429, 500, 502, 503, 504):
                break
        except Exception as e:  # 연결·시간 초과
            last = type(e).__name__
        time.sleep(2 * (k + 1))
    raise RuntimeError(f'{src} 실패: {last}')


def write_status(hub, part, obj):
    p = os.path.join(hub, 'core', 'data', 'macro_free', 'status.json')
    st = jload(p, {}) or {}
    st['_설명'] = '무료 원천 3개(O-hq-무료원천3 12/3) 상태 — 재무부 TGA 일별·사건 확률(Kalshi·Polymarket)·VIX 기간 구조(풀 universe). 규칙 core/data/SOURCES.md 1·2절'
    st[part] = obj
    st['updated'] = now_kst().isoformat(timespec='minutes')
    jsave(p, st)


def log_calls(hub, job):
    p = os.path.join(hub, 'core', 'data', 'macro_free', 'calls.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'at': now_kst().isoformat(timespec='minutes'), 'job': job,
                            'calls': {k: v for k, v in CALLS.items() if v}}, ensure_ascii=False) + '\n')


# ───────────────────────── 1. 재무부 TGA 일별 ─────────────────────────
def tga_rows(since):
    out = {}
    for typ in TGA_TYPES:
        page = 1
        while True:
            q = {'filter': f'account_type:eq:{typ},record_date:gte:{since}',
                 'fields': 'record_date,account_type,close_today_bal,open_today_bal',
                 'sort': 'record_date', 'page[size]': '10000', 'page[number]': str(page)}
            j = get_json(FISCAL + '?' + urllib.parse.urlencode(q, safe=':,()'), 'fiscal')
            for r in j.get('data') or []:
                v = r.get('close_today_bal')
                if typ.endswith('Closing Balance') and (v in (None, '', 'null')):
                    v = r.get('open_today_bal')       # 2022-04 뒤 표: 닫는 잔고가 이 칸에
                try:
                    out[r['record_date']] = round(float(v) / 1000, 3)   # 백만 → 10억 달러
                except (TypeError, ValueError):
                    pass
            tp = (j.get('meta') or {}).get('total-pages') or 1
            if page >= tp:
                break
            page += 1
    return out


def tga(hub, backfill=False):
    p = os.path.join(hub, 'core', 'series', 'tga_daily.json')
    cur = jload(p, {}) or {}
    rows = {d: v for d, v in (cur.get('rows') or [])}
    since = '2015-01-01' if (backfill or not rows) else (dt.date.fromisoformat(max(rows)) - dt.timedelta(days=14)).isoformat()
    st = {'at': now_kst().isoformat(timespec='minutes'), 'ok': False, 'since': since}
    try:
        got = tga_rows(since)
        st['fetched'] = len(got)
        rows.update(got)
        rs = sorted(rows.items())
        jsave(p, {'_설명': '미국 재무부 TGA(재무부 일반계정) 닫는 잔고 일별 — FiscalData DTS operating_cash_balance(키 없음). 단위 10억 달러(FRED WTREGEN 주간과 같은 단위). '
                           '2022-04 전은 Federal Reserve Account / Treasury General Account (TGA) 줄. 그림자 재료(O-hq-무료원천3) — 점수에 안 씀',
                  'id': 'treasury:tga_daily', 'unit': '10억 달러', 'src': 'U.S. Treasury FiscalData — Daily Treasury Statement',
                  'made': st['at'] if got else cur.get('made'), 'tried': st['at'],   # 12/25: 0건이면 새 시각을 찍지 않음
                  'first': rs[0][0] if rs else None, 'last': rs[-1][0] if rs else None, 'n': len(rs),
                  'rows': [[d, v] for d, v in rs]}, indent=None)
        jsave(os.path.join(data_root('tga', now_kst().strftime('%Y-%m-%d')), 'tga.json'),
              {'made': st['at'], 'since': since, 'rows': sorted(got.items())}, indent=None)
        prune(data_root('tga'))
        st.update(ok=bool(got), first=rs[0][0] if rs else None, last=rs[-1][0] if rs else None, n=len(rs),
                  last_value=rs[-1][1] if rs else None)
        if rs:   # 묵음: 마지막 날이 평일 4일 넘게 지났으면
            lag = (now_kst().date() - dt.date.fromisoformat(rs[-1][0])).days
            st['lag_days'] = lag
            st['stale'] = lag > 5
    except Exception as e:
        st['error'] = str(e)[:200]
    st['calls'] = CALLS['fiscal']
    write_status(hub, 'tga', st)
    log_calls(hub, 'macro-tga-daily')
    print('TGA', json.dumps({k: st.get(k) for k in ('ok', 'first', 'last', 'n', 'last_value', 'error', 'calls')}, ensure_ascii=False))
    return 0 if st.get('ok') else 1   # 실패면 실행기 장부에 '실패'(상태 파일은 always 커밋)


# ───────────────────────── 2. 사건 확률 ─────────────────────────
FOMC_KALSHI = {'C26': 'cut50+', 'C25': 'cut25', 'H0': 'hold', 'H25': 'hike25', 'H26': 'hike50+'}
FOMC_POLY = {'50+ bps decrease': 'cut50+', '25 bps decrease': 'cut25', 'No change': 'hold',
             '25 bps increase': 'hike25', '50+ bps increase': 'hike50+'}
MON = {m: i for i, m in enumerate(['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'], 1)}
MON_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def k_prob(m):
    """Kalshi 확률 = 매수·매도 호가 가운데(벌어짐 10센트 안), 아니면 마지막 체결가"""
    b, a, last = fnum(m.get('yes_bid_dollars')), fnum(m.get('yes_ask_dollars')), fnum(m.get('last_price_dollars'))
    if b is not None and a is not None and a > 0 and a - b <= 0.10:
        return round((a + b) / 2, 4)
    return round(last, 4) if last is not None else None


def p_prob(m):
    try:
        return round(float(json.loads(m.get('outcomePrices') or '[]')[0]), 4)
    except (ValueError, IndexError, TypeError):
        return None


def k_markets(series):
    j = get_json(f'{KALSHI}/markets?' + urllib.parse.urlencode({'series_ticker': series, 'status': 'open', 'limit': 200}), 'kalshi')
    return j.get('markets') or []


def k_event_month(ev):
    """KXFEDDECISION-26DEC → (2026, 12)"""
    m = re.search(r'-(\d\d)([A-Z]{3})', ev)
    return (2000 + int(m.group(1)), MON[m.group(2)]) if m and m.group(2) in MON else None


def p_search(q):
    j = get_json(f'{POLY}/public-search?' + urllib.parse.urlencode({'q': q, 'limit_per_type': 20, 'events_status': 'active'}), 'polymarket')
    return j.get('events') or []


def p_event(slug):
    j = get_json(f'{POLY}/events?' + urllib.parse.urlencode({'slug': slug}), 'polymarket')
    return j[0] if j else None


def p_named(query, fits, slug):
    """지난 회차에 찾은 사건 주소부터 보고, 없거나 다른 사건이면 검색한다."""
    e = p_event(slug) if slug else None
    if e and not e.get('closed') and fits(e):
        return e
    c = sorted((x for x in p_search(query) if fits(x)), key=lambda x: x.get('endDate') or '')
    return (p_event(c[0]['slug']) or c[0]) if c else None


def slug_of(old, key):
    return (((old or {}).get(key) or {}).get('polymarket') or {}).get('event')


def compare(kd, pd_):
    rows, flags = [], []
    for k in sorted(set(kd) & set(pd_)):
        if kd[k] is None or pd_[k] is None:
            continue
        g = round(kd[k] - pd_[k], 4)
        rows.append(k)
        if abs(g) > GAP:
            flags.append({'outcome': k, 'kalshi': kd[k], 'polymarket': pd_[k], 'gap_pp': round(g * 100, 1)})
    return rows, flags


def ev_fomc(out, old=None):
    km = [m for m in k_markets('KXFEDDECISION')]
    evs = sorted({m['event_ticker'] for m in km}, key=lambda e: min(x['close_time'] for x in km if x['event_ticker'] == e))
    if not evs:
        return
    ev = evs[0]
    ym = k_event_month(ev)
    kd = {}
    for m in km:
        if m['event_ticker'] == ev:
            suf = m['ticker'].rsplit('-', 1)[-1]
            if suf in FOMC_KALSHI:
                kd[FOMC_KALSHI[suf]] = k_prob(m)
    close = min(x['close_time'] for x in km if x['event_ticker'] == ev)
    o = {'title': f'다음 FOMC 금리 결정({ym[0]}-{ym[1]:02d})' if ym else '다음 FOMC 금리 결정', 'meeting': f'{ym[0]}-{ym[1]:02d}' if ym else None,
         'close': close, 'kalshi': {'event': ev, 'p': kd}}
    if ym:   # Polymarket 'Fed Decision in <Month>?' 같은 달만
        name = f'Fed Decision in {MON_EN[ym[1] - 1]}?'
        yrs = (str(ym[0]), str(ym[0] + 1))   # 12월 회의는 끝나는 날이 다음 해일 수 있음
        e = p_named('fed decision', lambda x: (x.get('title') or '').strip() == name and (x.get('endDate') or '')[:4] in yrs, slug_of(old, 'fomc_next'))
        if e:
            pd_ = {FOMC_POLY[m.get('groupItemTitle')]: p_prob(m) for m in e.get('markets') or []
                   if m.get('groupItemTitle') in FOMC_POLY and not m.get('closed')}
            o['polymarket'] = {'event': e.get('slug'), 'p': pd_}
            o['matched'], o['flags'] = compare(kd, pd_)
    out['fomc_next'] = o


def ev_recession(out, old=None):
    km = k_markets('KXRECSSNBER')
    for m in sorted(km, key=lambda x: x['ticker']):
        mt = re.search(r'-(\d\d)$', m['ticker'])
        if not mt:
            continue
        yr = 2000 + int(mt.group(1))
        o = {'title': f'미국 경기침체 {yr}년', 'close': m.get('close_time'),
             'kalshi': {'market': m['ticker'], 'q': m.get('title'), 'p': {'yes': k_prob(m)}}}
        pe = p_named('US recession', lambda x: (x.get('title') or '').strip() == f'US recession by end of {yr}?', slug_of(old, f'recession_{yr}'))
        if pe:
            mm = (pe.get('markets') or [{}])[0]
            o['polymarket'] = {'event': pe.get('slug'), 'q': mm.get('question'), 'p': {'yes': p_prob(mm)}}
            o['matched'], o['flags'] = compare(o['kalshi']['p'], o['polymarket']['p'])
            o['note'] = 'Kalshi는 NBER 판정 기준 그해 경기침체, Polymarket은 그해 말까지 — 기준이 조금 다름'
        out[f'recession_{yr}'] = o


def p_buckets(e):
    """Polymarket 구간 시장(≤-0.3%·-0.2%·…·≥0.6%) → [(하한, 상한, 확률)]"""
    bs = []
    for m in e.get('markets') or []:
        t = (m.get('groupItemTitle') or '').replace('%', '').strip()
        v = fnum(re.sub(r'[≤≥<>]', '', t))
        if v is None:
            continue
        lo, hi = (-99, v) if t.startswith(('≤', '<')) else ((v, 99) if t.startswith(('≥', '>')) else (v, v))
        bs.append((lo, hi, p_prob(m)))
    return bs


def ev_cpi(out, series, key, poly_kind, label, old=None):
    km = k_markets(series)
    evs = sorted({m['event_ticker'] for m in km}, key=lambda e: min(x['close_time'] for x in km if x['event_ticker'] == e))
    if not evs:
        return
    ev = evs[0]
    ym = k_event_month(ev)
    kd = {}
    for m in km:
        if m['event_ticker'] == ev:
            s = m['ticker'].rsplit('-T', 1)[-1]
            if fnum(s) is not None:
                kd[f'above {fnum(s):+.1f}%'] = k_prob(m)
    o = {'title': f'{label}({ym[0]}-{ym[1]:02d}분)' if ym else label, 'month': f'{ym[0]}-{ym[1]:02d}' if ym else None,
         'close': min(x['close_time'] for x in km if x['event_ticker'] == ev),
         'kalshi': {'event': ev, 'p': dict(sorted(kd.items(), key=lambda kv: fnum(kv[0][6:-1])))}}
    if ym:
        name = f'{MON_EN[ym[1] - 1]} Inflation US - {poly_kind}'
        pe = p_named(f'{MON_EN[ym[1] - 1]} Inflation US', lambda x: (x.get('title') or '').strip() == name, slug_of(old, key))
        if pe:
            bs = p_buckets(pe)
            pd_ = {}
            fin = [x for lo, hi, _ in bs for x in (lo, hi) if abs(x) < 90]
            for k in kd:    # Polymarket 구간을 Kalshi 문턱 '그보다 큼'으로 더함(0.1%p 단위 구간) — 구간 범위 안 문턱만
                th = fnum(k[6:-1])
                if fin and min(fin) - 0.1 - 1e-9 <= th <= max(fin) + 1e-9:
                    pd_[k] = round(sum(p for lo, hi, p in bs if p is not None and lo > th + 1e-9), 4)
            o['polymarket'] = {'event': pe.get('slug'), 'buckets': [[lo, hi, p] for lo, hi, p in bs], 'p': pd_}
            o['matched'], o['flags'] = compare(kd, pd_)
    out[key] = o


def src_at(t0):
    """확률 원문을 실제로 받은 시각(함께 쓴 원문이면 made보다 몇 분 이르다)."""
    at = once.oldest()
    return dt.datetime.fromtimestamp(at, t0.tzinfo).isoformat(timespec='minutes') if at else None


def odds(hub):
    t0 = now_kst()
    out, errs = {}, {}
    p = os.path.join(hub, 'core', 'series', 'event_odds.json')
    cur = jload(p, {}) or {}
    old = cur.get('events') or {}
    for name, fn in (('fomc_next', lambda: ev_fomc(out, old)), ('recession', lambda: ev_recession(out, old)),
                     ('cpi_mom', lambda: ev_cpi(out, 'KXCPI', 'cpi_mom_next', 'Monthly', '미국 CPI 전월비', old)),
                     ('cpi_yoy', lambda: ev_cpi(out, 'KXCPIYOY', 'cpi_yoy_next', 'Annual', '미국 CPI 전년비', old))):
        try:
            fn()
        except Exception as e:
            errs[name] = str(e)[:160]
    day = t0.strftime('%Y-%m-%d')
    jsave(os.path.join(data_root('odds', day), t0.strftime('%H%M') + '.json'), {'made': t0.isoformat(timespec='minutes'), 'events': out, 'errors': errs}, indent=None)
    prune(data_root('odds'))
    hist = cur.get('history') or {}
    for k, o in out.items():   # 날마다 마지막 회차 값만(120일)
        h = [r for r in hist.get(k, []) if r[0] != day]
        h.append([day, (o.get('kalshi') or {}).get('p'), (o.get('polymarket') or {}).get('p')])
        hist[k] = h[-120:]
    if not out and cur.get('events'):   # 12/25: 모두 실패면 지난 확률과 그 시각을 그대로 두고 실패만 적는다
        jsave(p, {**cur, 'errors': errs, 'tried': t0.isoformat(timespec='minutes')}, indent=1)
        write_status(hub, 'odds', {'at': t0.isoformat(timespec='minutes'), 'ok': False, 'events': [], 'errors': errs,
                                   'calls': {'kalshi': CALLS['kalshi'], 'polymarket': CALLS['polymarket']}})
        log_calls(hub, 'macro-event-odds')
        print('사건 확률: 모두 실패 — 지난 판 그대로')
        return 1
    flags = [dict(f, event=k) for k, o in out.items() for f in o.get('flags') or []]
    jsave(p, {'_설명': '시장이 보는 매크로 사건 확률 — Kalshi(trade-api/v2 공개 읽기)·Polymarket(gamma-api) 중 FOMC·미국 경기침체·CPI만(정치·선거·스포츠 안 받음). '
                       '확률 0~1(Kalshi 호가 가운데, Polymarket outcomePrices). 두 곳이 10%p 넘게 다르면 flags. 그림자 재료(O-hq-무료원천3) — 점수에 안 씀',
              'id': 'odds:macro', 'made': t0.isoformat(timespec='minutes'), 'src_at': src_at(t0), 'events': out, 'flags': flags, 'errors': errs,
              'history_cols': ['날짜', 'kalshi', 'polymarket'], 'history': hist}, indent=1)
    st = {'at': t0.isoformat(timespec='minutes'), 'ok': bool(out), 'events': sorted(out), 'flags': len(flags), 'errors': errs,
          'calls': {'kalshi': CALLS['kalshi'], 'polymarket': CALLS['polymarket']}}
    write_status(hub, 'odds', st)
    log_calls(hub, 'macro-event-odds')
    print('사건 확률', json.dumps(st, ensure_ascii=False))
    return 0 if out else 1


def main():
    ap = argparse.ArgumentParser(description='무료 원천(TGA 일별·사건 확률) — O-hq-무료원천3')
    ap.add_argument('what', choices=['tga', 'odds'])
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--backfill', action='store_true')
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    try:
        return tga(hub, a.backfill) if a.what == 'tga' else odds(hub)
    except Exception as e:   # 어떤 경우에도 다른 작업을 막지 않게
        write_status(hub, a.what, {'at': now_kst().isoformat(timespec='minutes'), 'ok': False, 'error': str(e)[:200]})
        print('실패', e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
