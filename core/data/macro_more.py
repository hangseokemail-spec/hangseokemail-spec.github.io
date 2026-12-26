#!/usr/bin/env python3
"""무료·키 없는 시장 내부 자료 — 공동 데이터 풀 (O-hq-핵심매크로-보탬, 2026-12-03).

선생님 12/3 05:29 "시뮬레이션 결과가 조금이라도 좋다면 바로 넣어.. 그리고 추적하자. 다른 필요한 데이터 있으면 말해."
앱은 이 원천들을 직접 부르지 않는다 — 이 파일이 받고 계산해 허브 `core/series/us_*.json`(작은 시계열)과
`core/data/macro_more/status.json`에 둔다. 점수 반영은 시뮬레이션(core/factors/macro_trial_2026-12-03_*) 통과분만.

  python3 core/data/macro_more.py breadth --hub .   # 공동 시세 풀 일봉으로 S&P500·나스닥100 시장 폭(200일선·50일선 위 비율, 등락선, 신고가−신저가) + M10
  python3 core/data/macro_more.py ratios --hub .    # 풀 일봉 HYG÷IEF(신용 위험 가격)·구리÷금 + M11·M12
  python3 core/data/macro_more.py cboe --hub .      # CBOE 일별 풋콜(전체·주식·지수·SPX·VIX) + SKEW
  python3 core/data/macro_more.py short --hub .     # FINRA Reg SHO 일별 공매도 거래 비중(시장 전체·TOP100 종목)
  python3 core/data/macro_more.py margin --hub .    # FINRA 신용잔고(월간 공개 엑셀)
  python3 core/data/macro_more.py aaii --hub .      # AAII 투자심리(주간) — 막히면 손 입력 그대로
  python3 core/data/macro_more.py ici --hub .       # ICI 주간 MMF 자산(표시 전용) — 막히면 기록만
  python3 core/data/macro_more.py daily --hub .     # breadth·ratios·cboe 한 번에(서버 macro-more 화~토 06:32)

지킬 것: 키 없음, 표준 라이브러리만. 남의 파일은 건드리지 않음. 한 원천이 실패해도 나머지는 계속 —
오류는 status.json에 적고 끝 상태는 '전부 실패'일 때만 1.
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
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
KST = dt.timezone(dt.timedelta(hours=9))
UA = 'Mozilla/5.0'
SEC_UA = 'seoks hangseokemail-spec@users.noreply.github.com'
KEEP_FROM = '2023-01-01'        # 허브에 두는 시계열 시작(풍향계 series.json과 같은 구간)
CALLS = {}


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


def get(url, headers=None, timeout=40, tries=3, kind='web'):
    h = {'User-Agent': UA}
    h.update(headers or {})
    err = None
    for i in range(tries):
        CALLS[kind] = CALLS.get(kind, 0) + 1
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}'
            if e.code in (403, 404):
                break
        except Exception as e:  # noqa: BLE001
            err = str(e)[:120]
        time.sleep(2 * (i + 1))
    raise RuntimeError(err)


def series_path(hub, name):
    return os.path.join(hub, 'core', 'series', name)


def put_series(hub, name, meta, rows):
    """rows: {date: {...}} — 기존 파일과 합쳐 날짜순으로."""
    p = series_path(hub, name)
    old = jload(p, {}) or {}
    data = old.get('data', {}) if isinstance(old.get('data'), dict) else {}
    data.update(rows)
    data = {k: data[k] for k in sorted(data) if k >= KEEP_FROM}
    jsave(p, {**meta, 'updated': now_kst().isoformat(timespec='minutes'), 'n': len(data),
              'last': max(data) if data else None, 'data': data})
    return len(data)


# ───────────── 1. 시장 폭(풀 일봉) ─────────────
def _universe_spx(hub=HUB):
    """S&P 500 실제 명단(index_members.json). 500개 안팎이 아니면 빈 목록. 12/26까지는 chart/db/universe.json이라 해외 상장 23개를 포함한 27개가 더 들고 4개가 빠졌다"""
    v = [str(t).replace('.', '-') for t in (jload(os.path.join(hub, 'core', 'data', 'index_members.json'), {}) or {}).get('sp500') or []]
    v = list(dict.fromkeys(v))
    return v if 495 <= len(v) <= 510 else []


def _universe_ndx():
    try:
        d = json.loads(get('https://api.nasdaq.com/api/quote/list-type/nasdaq100', tries=2, timeout=20, kind='nasdaq'))
        v = [r['symbol'].replace('.', '-') for r in d['data']['data']['rows']]
        if len(v) >= 90:
            return v
    except Exception:  # noqa: BLE001
        pass
    # 서버에서는 nasdaq.com이 시간 초과(12/22 확인) → stockanalysis 목록 표
    try:
        html = get('https://stockanalysis.com/list/nasdaq-100-stocks/', headers={'User-Agent': 'seoks-pool (https://seoks.app)'},
                   tries=2, kind='stockanalysis').decode('utf-8', 'replace')
        return _table_syms(html)
    except Exception:  # noqa: BLE001
        return []


def _table_syms(html):
    body = re.search(r'<tbody.*?</tbody>', html, re.S)
    v = list(dict.fromkeys(x.upper().replace('.', '-') for x in re.findall(r'href="/stocks/([a-z0-9.\-]+)/"', body.group(0) if body else '')))
    return v if 90 <= len(v) <= 110 else []


def _bars(syms, since):
    import prices as P
    res = P.get_daily(syms, since=since, app='wind', allow_fetch=False)
    out = {}
    for s, b in res.items():
        out[s] = [(r['date'], r['close'], r.get('adjclose')) for r in b if r.get('close')]
    return out, res.meta


def _breadth_of(bars):
    """{sym: [(date, close, adj)]} → {date: {a200, a50, adv, dec, nh, nl, n}}"""
    per = {}
    for rows in bars.values():
        cl = [c for _, c, _ in rows]
        for i, (d, c, _) in enumerate(rows):
            if d < KEEP_FROM or i < 1:
                continue
            x = per.setdefault(d, {'a200': 0, 'n200': 0, 'a50': 0, 'n50': 0, 'adv': 0, 'dec': 0, 'nh': 0, 'nl': 0, 'n252': 0})
            if i >= 199:
                x['n200'] += 1; x['a200'] += c > sum(cl[i - 199:i + 1]) / 200
            if i >= 49:
                x['n50'] += 1; x['a50'] += c > sum(cl[i - 49:i + 1]) / 50
            if c > cl[i - 1]:
                x['adv'] += 1
            elif c < cl[i - 1]:
                x['dec'] += 1
            if i >= 251:
                w = cl[i - 251:i + 1]; x['n252'] += 1
                x['nh'] += c >= max(w); x['nl'] += c <= min(w)
    out, ad = {}, 0
    for d in sorted(per):
        x = per[d]
        if x['n200'] < 50:
            continue
        ad += x['adv'] - x['dec']
        out[d] = {'a200': round(100 * x['a200'] / x['n200'], 2), 'a50': round(100 * x['a50'] / max(x['n50'], 1), 2),
                  'ad': ad, 'adv': x['adv'], 'dec': x['dec'], 'nhnl': x['nh'] - x['nl'], 'nh': x['nh'], 'nl': x['nl'], 'n': x['n200']}
    ds = sorted(out)
    for i, d in enumerate(ds):   # M10 원값: 200일선 위 비율 60거래일 변화(%p)
        if i >= 60:
            out[d]['m10'] = round(out[d]['a200'] - out[ds[i - 60]]['a200'], 2)
    return out


def breadth(hub):
    since = (dt.date.fromisoformat(KEEP_FROM) - dt.timedelta(days=420)).isoformat()
    ndx = _universe_ndx()
    uni_d = jload(os.path.join(HUB, 'chart', 'db', 'universe.json'), {}) or {}
    spx_flag = [x['t'].replace('.', '-') for x in uni_d.get('list', []) if x.get('t') and x.get('sp500')]   # 파일에는 S&P 500 표시가 있는 것만
    spx_now, spx_asof = spx_today(hub, spx_flag, uni_d.get('asof'))
    save_members(hub, spx_now, ndx, spx_asof)
    spx = _universe_spx(hub)
    if not spx:                                                  # 명단이 이상하면 앞 값을 지키고 멈춘다
        return {'ok': False, 'error': 'S&P 500 명단이 500개 안팎이 아님(index_members.json). 시장 폭은 앞 값 그대로'}
    bars, meta = _bars(list(dict.fromkeys(spx + ndx)), since)
    res = {}
    for name, uni in (('spx', spx), ('ndx', ndx)):
        b = {s: bars[s] for s in uni if s in bars}
        res[name] = {'uni': len(uni), 'have': len(b), 'rows': _breadth_of(b) if b else {}}
    if res['spx']['have'] < 480:
        return {'ok': False, 'error': f"시세가 있는 S&P 500 종목이 {res['spx']['have']}개뿐. 시장 폭은 앞 값 그대로"}
    rows = {}
    for name in res:
        for d, v in res[name]['rows'].items():
            rows.setdefault(d, {})[name] = v
    n = put_series(hub, 'us_breadth.json', {
        'what': '미국 시장 폭 — 공동 시세 풀 일봉으로 직접 계산(S&P500 = core/data/index_members.json, 나스닥100 = nasdaq.com 목록 중 풀에 있는 종목)',
        'cols': {'a200': '200일선 위 비율 %', 'a50': '50일선 위 비율 %', 'ad': '등락선(상승−하락 누적, 2023-01 시작)', 'nhnl': '52주 신고가−신저가 개수(종가 기준)',
                 'm10': '후보 M10 원값 — a200의 60거래일 변화 %p(부호 +, 시험 core/factors/macro_trial_2026-12-03_사전등록_보탬.md)', 'n': '계산에 든 종목 수'},
        'caveat': '지금 구성 종목으로 과거를 계산(생존 편향) — 최근 흐름 비교용',
        'by': 'core/data/macro_more.py breadth (O-hq-핵심매크로-보탬)'}, rows)
    return {'ok': n > 0, 'rows': n, 'spx': f"{res['spx']['have']}/{res['spx']['uni']}", 'ndx': f"{res['ndx']['have']}/{res['ndx']['uni']}",
            'stale': len(meta.get('stale', [])), 'missing': len(meta.get('missing', []))}


SPX_CHANGES = 'https://stockmarketwatch.com/indices/sp500/changes'


def parse_spx_changes(html):
    """들어오고 나간 표 → [(시행일, 티커, 들어옴?)] 새것 먼저. 표 모양이 바뀌면 빈 목록."""
    out = []
    for r in re.findall(r'<tr>(.*?)</tr>', html, re.S):
        c = [re.sub(r'<!--.*?-->|<[^>]+>', ' ', x).split() for x in re.findall(r'<t[hd][^>]*>(.*?)</t[hd]>', r, re.S)]
        if len(c) < 2 or len(c[0]) != 2 or c[0][1] not in ('Added', 'Removed') or not re.fullmatch(r'[A-Z][A-Z.\-]{0,6}', c[0][0]):
            continue
        try:
            d = dt.datetime.strptime(' '.join(c[1]), '%b %d, %Y').date().isoformat()
        except ValueError:
            continue
        out.append((d, c[0][0].replace('.', '-'), c[0][1] == 'Added'))
    return out


def spx_members(base, asof, changes, today):
    """base(asof 날짜의 명단)에 그 뒤 시행된 변경을 얹음 → (명단, 확인한 날). 표가 asof까지 거슬러 닿지 않거나
    결과가 500개 안팎이 아니면 base 그대로(날짜도 그대로)."""
    if not changes or not asof or min(c[0] for c in changes) > asof:
        return base, asof
    names = set(base)
    for d, t, add in sorted(changes, key=lambda c: c[0]):
        if asof <= d <= today:   # 그날 것은 이미 들어 있을 수 있어 넣고 빼기를 되풀이해도 같은 집합으로
            (names.add if add else names.discard)(t)
    return (sorted(names), today) if 495 <= len(names) <= 510 else (base, asof)


def spx_today(hub, flag, flag_asof):
    """S&P 500 명단을 날마다(12/22 — 원천 chart/db/universe.json이 12/2에 멈춤). 지난 명단과 원천 가운데 새것에 변경 표를 얹는다."""
    old = jload(os.path.join(hub, 'core', 'data', 'index_members.json'), {}) or {}
    base, asof = flag, flag_asof or ''
    if len(old.get('sp500') or []) >= 480 and str(old.get('sp500_asof') or '') > asof:
        base, asof = old['sp500'], old['sp500_asof']
    try:
        ch = parse_spx_changes(get(SPX_CHANGES, tries=2, timeout=20, kind='stockmarketwatch').decode('utf-8', 'replace'))
    except Exception:  # noqa: BLE001
        ch = []
    us = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5)).date().isoformat()
    return spx_members(base, asof, ch, us)


def save_members(hub, spx, ndx, spx_asof):
    """core/data/index_members.json — ta·fund가 거르기에 씀. 한쪽을 못 받은 날은 지난 값을 그대로(그 값의 날짜도 그대로)."""
    path = os.path.join(hub, 'core', 'data', 'index_members.json')
    out = jload(path, {}) or {}
    today = now_kst().date().isoformat()
    if len(ndx) >= 90:
        out.update(ndx100=sorted(ndx), ndx100_asof=today)
    if len(spx) >= 480:
        out.update(sp500=sorted(spx), sp500_asof=spx_asof or today)
    if not (out.get('ndx100') or out.get('sp500')):
        return
    out['asof'] = min(v for v in (out.get('ndx100_asof'), out.get('sp500_asof')) if v)   # 둘 중 오래된 날(새것처럼 보이지 않게)
    jsave(path, out)


# ───────────── 2. 신용 위험·경기 가격(풀 일봉) ─────────────
RATIO_SYMS = ['HYG', 'IEF', 'HG=F', 'GC=F']


def ratios(hub):
    bars, meta = _bars(RATIO_SYMS, (dt.date.fromisoformat(KEEP_FROM) - dt.timedelta(days=120)).isoformat())
    miss = [s for s in RATIO_SYMS if s not in bars]
    if miss:
        return {'ok': False, 'error': f'풀에 없음: {miss} — consumers.json wind static에 넣었는지(다음 prices-daily 뒤 생김)'}
    def m(sym, adj):
        return {d: (a if adj and a else c) for d, c, a in bars[sym]}
    hyg, ief, cu, au = m('HYG', True), m('IEF', True), m('HG=F', False), m('GC=F', False)
    ds = sorted(set(hyg) & set(ief) | (set(cu) & set(au)))
    rows, hist = {}, {'hi': [], 'ca': []}
    for d in ds:
        r = {}
        if d in hyg and d in ief and ief[d]:
            r['hyg_ief'] = round(hyg[d] / ief[d], 5); hist['hi'].append(r['hyg_ief'])
            if len(hist['hi']) > 60:
                r['m11'] = round((hist['hi'][-1] / hist['hi'][-61] - 1) * 100, 3)
        if d in cu and d in au and au[d]:
            r['cu_au'] = round(cu[d] / au[d] * 1000, 5); hist['ca'].append(r['cu_au'])
            if len(hist['ca']) > 60:
                r['m12'] = round((hist['ca'][-1] / hist['ca'][-61] - 1) * 100, 3)
        if r and d >= KEEP_FROM:
            rows[d] = r
    n = put_series(hub, 'us_ratios.json', {
        'what': '시장 가격으로 본 신용 위험·경기 — HYG÷IEF(수정종가, 하이일드가 국채보다 강하면 위험 선호), 구리÷금(×1000, 경기 기대)',
        'cols': {'hyg_ief': 'HYG÷IEF', 'm11': '후보 M11 — HYG÷IEF 60거래일 변화율 %(부호 +)', 'cu_au': '구리(HG=F)÷금(GC=F)×1000', 'm12': '후보 M12 — 구리÷금 60거래일 변화율 %(부호 +)'},
        'by': 'core/data/macro_more.py ratios (O-hq-핵심매크로-보탬)'}, rows)
    return {'ok': n > 0, 'rows': n, 'stale': meta.get('stale', [])}


# ───────────── 3. CBOE 풋콜·SKEW ─────────────
PC_NAMES = {'TOTAL PUT/CALL RATIO': 'total', 'EQUITY PUT/CALL RATIO': 'equity', 'INDEX PUT/CALL RATIO': 'index',
            'SPX + SPXW + SPXO PUT/CALL RATIO': 'spx', 'CBOE VOLATILITY INDEX (VIX) PUT/CALL RATIO': 'vix',
            'EXCHANGE TRADED PRODUCTS PUT/CALL RATIO': 'etp'}
CBOE_H = {'Origin': 'https://www.cboe.com', 'Referer': 'https://www.cboe.com/'}


def _us_sessions(n=6):
    try:
        import prices as P
        d = P.last_us_session()
    except Exception:  # noqa: BLE001
        d = (now_kst() - dt.timedelta(hours=14)).date()
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def cboe(hub):
    p = series_path(hub, 'us_cboe.json')
    have = (jload(p, {}) or {}).get('data', {})
    rows, errs = {}, []
    for d in _us_sessions(6):
        k = d.isoformat()
        if k in have and have[k].get('total') is not None:
            continue
        try:
            j = json.loads(get(f'https://cdn.cboe.com/data/us/options/market_statistics/daily/{k}_daily_options', CBOE_H, kind='cboe'))
            r = {}
            for x in j.get('ratios', []):
                nm = PC_NAMES.get(str(x.get('name', '')).strip())
                if nm:
                    try:
                        r[nm] = float(x['value'])
                    except (TypeError, ValueError):
                        pass
            if r.get('total'):
                rows[k] = {**have.get(k, {}), 'pc': r}
        except Exception as e:  # noqa: BLE001 — 휴장일·아직 안 올라온 날
            errs.append(f'{k}: {e}')
    try:
        raw = get('https://cdn.cboe.com/api/global/us_indices/daily_prices/SKEW_History.csv', kind='cboe').decode('utf-8', 'replace')
        for line in raw.splitlines()[1:]:
            a = line.split(',')
            if len(a) >= 2:
                try:
                    d = dt.datetime.strptime(a[0].strip(), '%m/%d/%Y').date().isoformat()
                    if d >= KEEP_FROM:
                        rows.setdefault(d, {**have.get(d, {})})['skew'] = round(float(a[-1]), 2)
                except ValueError:
                    pass
    except Exception as e:  # noqa: BLE001
        errs.append(f'SKEW: {e}')
    # 12/10 B 일감(차트신호-그림자 '같이 처리'): VIX 공식 종가도 CBOE에서 — 브리프 numfill이 판 안 VIX를 이 값으로 맞춤(야후 풀 값과 0.3%↑ 다를 때)
    try:
        raw = get('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv', kind='cboe').decode('utf-8', 'replace')
        for line in raw.splitlines()[1:]:
            a = line.split(',')
            if len(a) >= 5:
                try:
                    d = dt.datetime.strptime(a[0].strip(), '%m/%d/%Y').date().isoformat()
                    if d >= KEEP_FROM:
                        rows.setdefault(d, {**have.get(d, {})})['vix'] = round(float(a[4]), 2)
                except ValueError:
                    pass
    except Exception as e:  # noqa: BLE001
        errs.append(f'VIX: {e}')
    for d, v in rows.items():   # 위에서 덮지 않게 pc 다시 합침
        if 'pc' not in v and have.get(d, {}).get('pc'):
            v['pc'] = have[d]['pc']
    n = put_series(hub, 'us_cboe.json', {
        'what': 'CBOE 옵션 심리 — 일별 풋콜(전체·주식·지수·SPX·VIX·ETP)과 SKEW(꼬리 위험 가격). 풍향계 손 입력 pc는 대조용으로 남김',
        'cols': {'pc.total': '전체 풋콜', 'pc.equity': '주식 풋콜', 'pc.index': '지수 풋콜', 'pc.spx': 'SPX 풋콜', 'pc.vix': 'VIX 풋콜', 'skew': 'CBOE SKEW', 'vix': 'VIX 종가(CBOE 공식)'},
        'note': '풋콜은 그날 장 뒤 CBOE가 올림 — 매 회차 최근 6거래일 중 빈 날만 다시 받는다(과거 풋콜 일괄 파일 없음, 오늘부터 쌓임)',
        'by': 'core/data/macro_more.py cboe (O-hq-핵심매크로-보탬)'}, rows)
    got = sum(1 for v in rows.values() if v.get('pc'))
    return {'ok': n > 0, 'rows': n, 'pc_new': got, 'errors': errs[:4]}


# ───────────── 4. FINRA 공매도(Reg SHO 일별) ─────────────
def _top100():
    try:
        import pool
        d = pool._gh_json('hangseokemail-spec/top100', 'data', 'meta.json')
        t = d.get('top', []) if isinstance(d, dict) else []
        return [str(x if isinstance(x, str) else x.get('t') or x.get('ticker') or x.get('symbol')).replace('.', '-') for x in t][:100]
    except Exception:  # noqa: BLE001
        return []


def short(hub):
    p = series_path(hub, 'us_short.json')
    have = (jload(p, {}) or {}).get('data', {})
    top = set(_top100())
    rows, errs = {}, []
    for d in _us_sessions(6):
        k = d.isoformat()
        if k in have:
            continue
        try:
            raw = get(f'https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt', kind='finra').decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            errs.append(f'{k}: {e}'); continue
        sv = tv = 0.0; per = {}
        for r in csv.DictReader(io.StringIO(raw), delimiter='|'):
            try:
                s, t = float(r['ShortVolume']), float(r['TotalVolume'])
            except (KeyError, TypeError, ValueError):
                continue
            sv += s; tv += t
            sym = str(r.get('Symbol', '')).replace('.', '-')
            if sym in top and t > 0:
                per[sym] = round(100 * s / t, 1)
        if tv > 0:
            rows[k] = {'mkt': round(100 * sv / tv, 2), 'vol_bn': round(tv / 1e9, 3), 'top': per}
    # 종목별 칸은 최근 120거래일만(파일 크기)
    allk = sorted(set(have) | set(rows))
    for k in allk[:-120]:
        (rows.get(k) or have.get(k) or {}).pop('top', None)
        if k in have and k not in rows:
            rows[k] = have[k]
    n = put_series(hub, 'us_short.json', {
        'what': 'FINRA Reg SHO 일별 공매도 거래 비중(장외 보고분 합계, 거래량 중 공매도 %) — 시장 전체와 TOP100 종목',
        'cols': {'mkt': '시장 전체 공매도 거래 비중 %', 'vol_bn': '보고 거래량(십억 주)', 'top': 'TOP100 종목별 %(최근 120거래일만)'},
        'caveat': '공매도 잔고(short interest)가 아니라 그날 거래 중 공매도 비중 — 시장 조성 몫이 커서 수준보다 변화로 본다',
        'by': 'core/data/macro_more.py short (O-hq-핵심매크로-보탬)'}, rows)
    return {'ok': n > 0, 'rows': n, 'new': len(rows), 'top100': len(top), 'errors': errs[:3]}


# ───────────── 5. FINRA 신용잔고(월간) ─────────────
def _xlsx_rows(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        x = z.read('xl/sharedStrings.xml').decode('utf-8')
        for si in re.findall(r'<si>(.*?)</si>', x, re.S):
            ss.append(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S)))
    sheet = sorted(n for n in z.namelist() if n.startswith('xl/worksheets/sheet'))[0]
    x = z.read(sheet).decode('utf-8')
    out = []
    for row in re.findall(r'<row[^>]*>(.*?)</row>', x, re.S):
        cells = []
        for attrs, body in re.findall(r'<c([^>]*)>(.*?)</c>', row, re.S):
            v = re.search(r'<v>(.*?)</v>', body, re.S)
            v = v.group(1) if v else ''
            if 't="inlineStr"' in attrs:   # 12/11: FINRA 엑셀이 문자열을 sharedStrings 대신 <is><t>로 저장하도록 바뀜(날짜 칸이 비어 '엑셀 모양이 바뀜'으로 12/4 이후 11월을 못 받음)
                v = ''.join(re.findall(r'<t[^>]*>(.*?)</t>', body, re.S))
            elif 't="s"' in attrs and v:
                v = ss[int(v)]
            cells.append(v)
        out.append(cells)
    return out


def margin(hub):
    page = get('https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics', kind='finra').decode('utf-8', 'replace')
    m = re.search(r'href="([^"]*margin-statistics[^"]*\.xlsx)"', page)
    if not m:
        return {'ok': False, 'error': '엑셀 링크를 못 찾음 — 손 입력 그대로'}
    url = m.group(1) if m.group(1).startswith('http') else 'https://www.finra.org' + m.group(1)
    rows = {}
    for cells in _xlsx_rows(get(url, kind='finra')):
        if len(cells) < 2:
            continue
        a = cells[0].strip()
        try:
            if re.match(r'^\d{4}-\d{2}$', a):
                key = a
            elif re.match(r'^\d+(\.\d+)?$', a):   # 엑셀 날짜 번호
                key = (dt.date(1899, 12, 30) + dt.timedelta(days=int(float(a)))).strftime('%Y-%m')
            else:
                key = dt.datetime.strptime(a, '%b-%y').strftime('%Y-%m')
            nums = [float(c) for c in cells[1:4] if re.match(r'^-?\d+(\.\d+)?$', str(c).strip())]
        except (ValueError, IndexError):
            continue
        if nums and key >= '2018-01':
            rows[key + '-01'] = {'debit_mn': nums[0], **({'free_cash_mn': nums[1]} if len(nums) > 1 else {}), **({'free_margin_mn': nums[2]} if len(nums) > 2 else {})}
    if not rows:
        return {'ok': False, 'error': '엑셀 모양이 바뀜 — 손 입력 그대로'}
    global KEEP_FROM
    keep, KEEP_FROM = KEEP_FROM, '2018-01-01'
    try:
        n = put_series(hub, 'us_margin.json', {
            'what': 'FINRA 신용잔고(고객 증거금 계좌 차변 잔고, 백만 달러, 월간) — 풍향계 손 입력 margin 자동화(손 입력은 대조용)',
            'cols': {'debit_mn': '증거금 계좌 차변 잔고(백만 달러)', 'free_cash_mn': '현금 계좌 여유 잔고', 'free_margin_mn': '증거금 계좌 여유 잔고'},
            'src': url, 'by': 'core/data/macro_more.py margin (O-hq-핵심매크로-보탬)'}, rows)
    finally:
        KEEP_FROM = keep
    return {'ok': True, 'rows': n, 'last': max(rows)}


# ───────────── 6. AAII·ICI(봇 차단이 잦음 — 실패하면 기록만) ─────────────
def aaii(hub):
    try:
        blob = get('https://www.aaii.com/files/surveys/sentiment.xls', kind='aaii', tries=1)
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'blocked': True, 'error': f'{e} — 손 입력(manual.json aaii) 그대로'}
    if blob[:4] != b'\xd0\xcf\x11\xe0':
        return {'ok': False, 'blocked': True, 'error': '엑셀 대신 봇 확인 화면 — 손 입력 그대로'}
    return {'ok': False, 'error': '옛 .xls 형식 — 표준 라이브러리로 못 읽음(파일은 받힘). 다음 판에서 읽기 추가'}


def ici(hub):
    try:
        page = get('https://www.ici.org/research/stats/mmf', kind='ici', tries=1).decode('utf-8', 'replace')
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'blocked': True, 'error': f'{e} — 표시 전용이라 빈 채로 둠'}
    m = re.search(r'Total money market fund assets[^$]*\$([\d.,]+)\s*trillion', page, re.I)
    if not m:
        return {'ok': False, 'error': '쪽 모양이 바뀜'}
    d = now_kst().date().isoformat()
    n = put_series(hub, 'us_mmf.json', {'what': 'ICI 주간 MMF 총자산(조 달러) — 표시 전용(매크로 보조판 한 줄, 머니마켓 카드는 다시 넣지 않음)',
                                        'by': 'core/data/macro_more.py ici (O-hq-핵심매크로-보탬)'}, {d: {'tn': float(m.group(1).replace(',', ''))}})
    return {'ok': True, 'rows': n}


JOBS = {'breadth': breadth, 'ratios': ratios, 'cboe': cboe, 'short': short, 'margin': margin, 'aaii': aaii, 'ici': ici}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=list(JOBS) + ['daily'])
    ap.add_argument('--hub', default=HUB)
    a = ap.parse_args()
    hub = os.path.abspath(a.hub)
    todo = ['breadth', 'ratios', 'cboe'] if a.what == 'daily' else [a.what]
    stp = os.path.join(hub, 'core', 'data', 'macro_more', 'status.json')
    st = jload(stp, {}) or {}
    oks = []
    for w in todo:
        t0 = time.time()
        try:
            r = JOBS[w](hub)
        except Exception as e:  # noqa: BLE001
            r = {'ok': False, 'error': str(e)[:200]}
        r['at'] = now_kst().isoformat(timespec='minutes'); r['sec'] = round(time.time() - t0, 1)
        st[w] = r; oks.append(bool(r.get('ok')) or bool(r.get('blocked')))
        print(w, json.dumps(r, ensure_ascii=False))
    st['calls'] = {**st.get('calls', {}), **{f'{k}@{now_kst():%m-%d %H:%M}': v for k, v in CALLS.items()}}
    st['calls'] = dict(list(st['calls'].items())[-40:])
    jsave(stp, st)
    return 0 if any(oks) else 1


if __name__ == '__main__':
    sys.exit(main())
