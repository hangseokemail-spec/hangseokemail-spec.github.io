#!/usr/bin/env python3
"""증권사(애널리스트)별 적중률 채점 → 우리 판 '적중률 상위 의견' 그림자 (O-hq-팁랭크스 대안, B 일감 20261212-0940).

  python3 core/data/analyst_score.py run   --hub . [--gap 3] [--max 200] [--no-fetch]
  python3 core/data/analyst_score.py check --hub .          # 팁랭크스 tr_assets.json과 일치율만 다시
  python3 core/data/analyst_score.py selftest

석스님 12/12 09:33: 팁랭크스의 핵심("적중률 높은 애널리스트가 뭐라 하나")을 우리 자료로 직접 만든다.
팁랭크스 키를 여러 개 합치는 길은 약관 3절 위반이라 안 쓰고, 팁랭크스 호출은 0회(검증은 이미 받은 tr_assets.json만 읽음).

원천: 야후 등급 변경 이력(yfinance Ticker.upgrades_downgrades — 날짜·증권사·이전/새 등급·action·목표가).
  종목당 gap초 쉬고 429가 3번 이어지면 그날 멈춤 → 받은 종목만 갱신, 나머지는 서버 캐시의 지난 이력으로 채점.
  이력 캐시: $RUNNER_ROOT/data/analyst/events/<티커>.json (서버 작업용, 커밋 안 함 — 야후에서 언제든 다시 받음).
주가: 공동 풀 core/data/prices.py get_daily(조정가, 새로 받지 않음 — allow_fetch=False). 기준 = SPY 조정가(배당 포함 S&P500).

채점(처음 판 — 숫자는 아래 상수, 1달 뒤 고침):
  등급 변경 하나 = 한 번의 '맞히기'. 상향·매수 개시 = 강세 판정, 하향·매도 개시 = 약세 판정(유지·반복·중립 개시는 채점 밖).
  진입 = 발표일(장 마감 뒤 발표일 수 있어 그날 종가) 종가, H거래일 뒤 (종목 − SPY) 초과수익. 강세면 >0, 약세면 <0이 맞음.
  부호 초과수익 = 강세 +초과, 약세 −초과(맞힐수록 +). 3개월(63)·6개월(126) 둘 다 남기고 순위는 3개월.
  증권사마다 최근 3년 · 건수 20 미만 '표본 부족'(순위 밖) · 상위 = 적중률·평균 부호 초과수익 둘 다 상위 30%.
의견(종목마다): 최근 90일(팁랭크스 컨센서스와 같은 창) 증권사마다 마지막 등급 하나 → 매수·보유·매도 분포·평균 목표가·라벨.
  라벨 = 평균 점수(매수 1·보유 0·매도 −1) ≥0.6 StrongBuy · ≥0.2 Buy · >−0.2 Neutral · >−0.6 Sell · 그 밖 StrongSell(tr_assets와 같은 낱말).
  갈림 = 상위 증권사 의견이 2곳 이상이고 라벨이 전체와 다름.

출력(공개 허브, 보유·비중 낱말 없음): core/data/analyst_firms.json(증권사 점수표) · core/data/analyst_view.json(종목 의견).
표준 라이브러리 + yfinance(서버 venv). yfinance가 없거나 받은 것이 하나도 없으면 캐시만으로 채점, 캐시도 없으면 파일 그대로.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

# ── 채점 상수(처음 판 — 2027-01 고침) ──
H_MAIN = 63            # 3개월 거래일
H_ALT = 126            # 6개월 거래일
LOOKBACK_YEARS = 3     # 증권사 점수 창
MIN_N = 20             # 표본 부족 기준
TOP_PCT = 0.30         # 상위 30%(적중률·초과수익 둘 다)
VIEW_DAYS = 90         # 종목 의견 창(팁랭크스 컨센서스와 같게)
CHG_DAYS = 90          # 최근 변경 건수 창
BENCH = 'SPY'
LABELS = ((0.6, 'StrongBuy'), (0.2, 'Buy'), (-0.2 + 1e-9, 'Neutral'), (-0.6 + 1e-9, 'Sell'))
LEVEL = {'StrongSell': -2, 'Sell': -1, 'Neutral': 0, 'Hold': 0, 'Buy': 1, 'ModerateBuy': 1, 'StrongBuy': 2}

BUY = {'buy', 'strong buy', 'outperform', 'overweight', 'positive', 'accumulate', 'add', 'market outperform',
       'sector outperform', 'conviction buy', 'top pick', 'long-term buy', 'speculative buy', 'moderate buy',
       'outperformer', 'above average', 'trading buy', 'long term buy', 'buy+', 'strong-buy', 'sector overweight'}
SELL = {'sell', 'strong sell', 'underperform', 'underweight', 'reduce', 'negative', 'market underperform',
        'sector underperform', 'moderate sell', 'below average', 'underperformer', 'sector underweight', 'trim'}
HOLD = {'hold', 'neutral', 'equal-weight', 'equal weight', 'market perform', 'sector perform', 'peer perform',
        'in-line', 'in line', 'sector weight', 'market weight', 'perform', 'mixed', 'fair value', 'average',
        'cautious', 'equalweight', 'inline', 'mkt perform', 'sector neutral'}

FIRM_ALIAS = {'jp morgan': 'JPMorgan', 'jpmorgan': 'JPMorgan', 'j.p. morgan': 'JPMorgan',
              'bofa securities': 'BofA Securities', 'bank of america': 'BofA Securities', 'b of a securities': 'BofA Securities',
              'merrill lynch': 'BofA Securities', 'citi': 'Citigroup', 'citigroup': 'Citigroup',
              'morgan stanley': 'Morgan Stanley', 'goldman sachs': 'Goldman Sachs', 'credit suisse': 'Credit Suisse',
              'keybanc': 'KeyBanc', 'key banc': 'KeyBanc', 'rbc capital': 'RBC Capital', 'rbc capital markets': 'RBC Capital',
              'deutsche bank': 'Deutsche Bank', 'ubs': 'UBS', 'barclays': 'Barclays', 'jefferies': 'Jefferies',
              'evercore isi group': 'Evercore ISI', 'evercore isi': 'Evercore ISI', 'evercore': 'Evercore ISI',
              'bernstein': 'Bernstein', 'sanford c. bernstein': 'Bernstein', 'societe generale': 'Societe Generale',
              'wells fargo': 'Wells Fargo', 'td cowen': 'TD Cowen', 'cowen & co.': 'TD Cowen', 'cowen': 'TD Cowen',
              'piper sandler': 'Piper Sandler', 'raymond james': 'Raymond James', 'stifel nicolaus': 'Stifel',
              'stifel': 'Stifel', 'oppenheimer': 'Oppenheimer', 'mizuho': 'Mizuho', 'needham': 'Needham',
              'bmo capital': 'BMO Capital', 'bmo capital markets': 'BMO Capital', 'truist securities': 'Truist Securities',
              'hsbc': 'HSBC', 'macquarie': 'Macquarie', 'wedbush': 'Wedbush', 'baird': 'Baird', 'rw baird': 'Baird',
              'william blair': 'William Blair', 'loop capital': 'Loop Capital', 'rosenblatt': 'Rosenblatt',
              'benchmark': 'Benchmark', 'guggenheim': 'Guggenheim', 'scotiabank': 'Scotiabank', 'tigress financial': 'Tigress Financial'}


def now_kst():
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, p)


def cache_dir():
    root = os.environ.get('ANALYST_CACHE') or (os.path.join(os.environ['RUNNER_ROOT'], 'data', 'analyst')
                                               if os.environ.get('RUNNER_ROOT') else os.path.expanduser('~/.cache/seoks/analyst'))
    return os.path.join(root, 'events')


def roster(hub):
    """대상 = core/data/tr_assets.json 명부(받은 것 + 못 받은 것)와 같게. 없으면 tipranks.universe()."""
    try:
        d = json.load(open(os.path.join(hub, 'core', 'data', 'tr_assets.json'), encoding='utf-8'))
        rows = d.get('data') or {}
        out = list(rows) if isinstance(rows, dict) else [r[0] for r in rows]
        out += [t for t in d.get('fail') or [] if t not in out]
        if out:
            return out
    except Exception:  # noqa: BLE001
        pass
    sys.path.insert(0, HERE)
    import tipranks  # noqa: E402
    return tipranks.universe(hub)[0]


def ysym(t):
    return t.replace('.', '-')


def bucket(g):
    g = (g or '').strip().lower()
    if not g:
        return None
    if g in BUY:
        return 1
    if g in SELL:
        return -1
    if g in HOLD:
        return 0
    if 'under' in g or 'sell' in g or 'reduce' in g or 'negative' in g:
        return -1
    if 'buy' in g or 'outperform' in g or 'overweight' in g or 'positive' in g:
        return 1
    if 'hold' in g or 'neutral' in g or 'perform' in g or 'weight' in g:
        return 0
    return None


def firm_name(f):
    f = re.sub(r'\s+', ' ', (f or '').strip())
    k = f.lower().rstrip('.')
    for suf in (' & co', ' & company', ' inc', ' llc', ' securities llc', ' capital markets'):
        if k.endswith(suf) and k[:-len(suf)] in FIRM_ALIAS:
            k = k[:-len(suf)]
    return FIRM_ALIAS.get(k, f)


def call_of(e):
    """강세 +1 / 약세 −1 / 채점 밖 0."""
    a = (e.get('action') or '').lower()
    to = bucket(e.get('to'))
    if a == 'up':
        return 1
    if a == 'down':
        return -1
    if a == 'init':
        return to if to in (1, -1) else 0
    return 0


# ── 받기 ──
def _num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) and x > 0 else None
    except Exception:  # noqa: BLE001
        return None


def fetch_one(yf, t):
    df = yf.Ticker(ysym(t)).upgrades_downgrades
    if df is None or len(df) == 0:
        return []
    df = df.reset_index()
    out = []
    for r in df.to_dict('records'):
        d = r.get('GradeDate') or r.get('Date') or r.get('index')
        try:
            day = d.date().isoformat() if hasattr(d, 'date') else str(d)[:10]
        except Exception:  # noqa: BLE001
            continue
        out.append({'d': day, 'firm': firm_name(r.get('Firm')), 'from': r.get('FromGrade') or '', 'to': r.get('ToGrade') or '',
                    'action': (r.get('Action') or '').lower(), 'pt': _num(r.get('currentPriceTarget')),
                    'pt0': _num(r.get('priorPriceTarget')), 'pta': r.get('priceTargetAction') or ''})
    return out


def merge(old, new):
    seen, out = set(), []
    for e in (new or []) + (old or []):
        k = (e['d'], e['firm'], e.get('action'), e.get('to'), e.get('pt'))
        if k not in seen:
            seen.add(k)
            out.append(e)
    return sorted(out, key=lambda e: e['d'])


def fetch(tickers, gap=3.0, mx=200):
    try:
        import yfinance as yf
    except Exception:  # noqa: BLE001
        print('yfinance 없음 — 캐시로만 채점')
        return {'ok': 0, 'fail': [], 'stopped': 'yfinance 없음'}
    cd = cache_dir()
    os.makedirs(cd, exist_ok=True)
    ok, fail, streak, stopped = 0, [], 0, None
    for i, t in enumerate(tickers[:mx]):
        p = os.path.join(cd, t + '.json')
        try:
            ev = fetch_one(yf, t)
            old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else []
            jsave(p, merge(old, ev))
            ok += 1 if ev else 0
            if not ev:
                fail.append(t)
            streak = 0
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            fail.append(t)
            streak = streak + 1 if ('RateLimit' in msg or '429' in msg or 'Too Many' in msg) else 0
            if streak >= 3:
                stopped = f'야후 429 3번 — {i + 1}번째에서 멈춤(나머지는 캐시)'
                print(stopped)
                break
        time.sleep(gap)
    return {'ok': ok, 'fail': fail, 'stopped': stopped}


def load_events(tickers):
    cd, ev = cache_dir(), {}
    for t in tickers:
        p = os.path.join(cd, t + '.json')
        if os.path.exists(p):
            try:
                ev[t] = json.load(open(p, encoding='utf-8'))
            except Exception:  # noqa: BLE001
                pass
    return ev


def load_px(tickers, since):
    sys.path.insert(0, HERE)
    import prices  # noqa: E402
    r = prices.get_daily(list(tickers) + [BENCH], since=since, app='analyst', allow_fetch=False)
    px = {}
    for t, bars in r.items():
        s = [(b['date'], float(b.get('adjclose') or b.get('close') or 0)) for b in bars]
        s = [(d, v) for d, v in s if v > 0]
        if s:
            px[t] = s
    return px


# ── 채점 ──
def fwd(series, day, h):
    """day(포함) 이후 첫 거래일 종가 → h거래일 뒤 수익률. 아직 안 익었으면 None. series = [(날짜, 값)] 오름차순."""
    import bisect
    ds = [d for d, _ in series] if not isinstance(series, tuple) else series[0]
    vs = [v for _, v in series] if not isinstance(series, tuple) else series[1]
    i = bisect.bisect_left(ds, day)
    if i >= len(ds) or i + h >= len(ds):
        return None, None
    return vs[i + h] / vs[i] - 1, ds[i + h]


def score_events(events, px, today):
    cut = (today - dt.timedelta(days=365 * LOOKBACK_YEARS)).isoformat()
    cols = {t: ([d for d, _ in s], [v for _, v in s]) for t, s in px.items()}
    bench = cols.get(BENCH)
    firms, src = {}, {'events': 0, 'calls': 0, 'scored': 0, 'with_pt': 0, 'first': None, 'last': None, 'tickers': 0}
    for t, evs in events.items():
        if evs:
            src['tickers'] += 1
        for e in evs:
            src['events'] += 1
            src['with_pt'] += 1 if e.get('pt') else 0
            src['first'] = min(src['first'] or e['d'], e['d'])
            src['last'] = max(src['last'] or e['d'], e['d'])
            c = call_of(e)
            if not c or e['d'] < cut:
                continue
            src['calls'] += 1
            f = firms.setdefault(e['firm'], {'n': 0, 'hit': 0, 'ex': 0.0, 'n6': 0, 'hit6': 0, 'ex6': 0.0, 'pend': 0, 'tk': set()})
            if t not in cols or bench is None:
                continue
            r, _ = fwd(cols[t], e['d'], H_MAIN)
            b, _ = fwd(bench, e['d'], H_MAIN)
            if r is None or b is None:
                f['pend'] += 1
                continue
            sx = c * (r - b)
            f['n'] += 1; f['hit'] += 1 if sx > 0 else 0; f['ex'] += sx; f['tk'].add(t)
            src['scored'] += 1
            r6, _ = fwd(cols[t], e['d'], H_ALT)
            b6, _ = fwd(bench, e['d'], H_ALT)
            if r6 is not None and b6 is not None:
                s6 = c * (r6 - b6)
                f['n6'] += 1; f['hit6'] += 1 if s6 > 0 else 0; f['ex6'] += s6
    rows = []
    for name, f in firms.items():
        n = f['n']
        rows.append({'firm': name, 'n': n, 'hit': round(f['hit'] / n, 4) if n else None,
                     'ex': round(f['ex'] / n, 4) if n else None, 'n6': f['n6'],
                     'hit6': round(f['hit6'] / f['n6'], 4) if f['n6'] else None,
                     'ex6': round(f['ex6'] / f['n6'], 4) if f['n6'] else None,
                     'pending': f['pend'], 'tickers': len(f['tk']), 'ok': n >= MIN_N})
    elig = [r for r in rows if r['ok']]
    if elig:
        def pct(key):
            vals = sorted(r[key] for r in elig)
            return lambda x: sum(1 for v in vals if v <= x) / len(vals)
        ph, pe = pct('hit'), pct('ex')
        for r in elig:
            r['hit_pct'] = round(ph(r['hit']), 3)
            r['ex_pct'] = round(pe(r['ex']), 3)
            r['top'] = r['hit_pct'] > 1 - TOP_PCT and r['ex_pct'] > 1 - TOP_PCT
    rows.sort(key=lambda r: (not r['ok'], -(r['hit'] or 0), -(r['ex'] or 0), -r['n']))
    rank = 0
    for r in rows:
        if r['ok']:
            rank += 1
            r['rank'] = rank
        else:
            r['note'] = '표본 부족'
            r['top'] = False
    return rows, src


def label(scores):
    if not scores:
        return None
    m = sum(scores) / len(scores)
    for th, lab in LABELS:
        if m >= th:
            return lab
    return 'StrongSell'


def opinion(evs, today, firms=None):
    cut = (today - dt.timedelta(days=VIEW_DAYS)).isoformat()
    last = {}
    for e in evs:
        if e['d'] >= cut and (firms is None or e['firm'] in firms):
            b = bucket(e.get('to'))
            if b is not None:
                last[e['firm']] = (e['d'], b, e.get('pt'))
    if not last:
        return None
    sc = [b for _, b, _ in last.values()]
    pts = [p for _, _, p in last.values() if p]
    return {'n': len(sc), 'buy': sc.count(1), 'hold': sc.count(0), 'sell': sc.count(-1), 'label': label(sc),
            'pt': round(sum(pts) / len(pts), 2) if pts else None, 'pt_n': len(pts)}


def views(events, top, today):
    out = {}
    chg_cut = (today - dt.timedelta(days=CHG_DAYS)).isoformat()
    for t, evs in events.items():
        a = opinion(evs, today)
        b = opinion(evs, today, top)
        div = bool(a and b and b['n'] >= 2 and a['label'] != b['label'])
        out[t] = {'all': a, 'top': b, 'diverge': div,
                  'chg90': sum(1 for e in evs if e['d'] >= chg_cut and e.get('action') in ('up', 'down', 'init')),
                  'last': evs[-1]['d'] if evs else None}
    return out


def check(hub, view):
    """팁랭크스 tr_assets.json(이미 받은 것 — 호출 0)과 맞춰 보기. 같음 = 라벨 같음, 근접 = 한 칸 안."""
    try:
        d = json.load(open(os.path.join(hub, 'core', 'data', 'tr_assets.json'), encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return None
    cols = d.get('cols') or []
    ia, ib = cols.index('analystConsensus'), cols.index('bestAnalystConsensus')
    rows = d.get('data') or {}
    res = {'tr_at': d.get('at'), 'all': {'n': 0, 'same': 0, 'near': 0}, 'top': {'n': 0, 'same': 0, 'near': 0},
           'diverge_tr': 0, 'diverge_ours': 0, 'diverge_both': 0, 'miss': []}
    for t, r in (rows.items() if isinstance(rows, dict) else []):
        r = [t] + list(r) if len(r) == len(cols) - 1 else r
        v = view.get(t) or {}
        tra, trb = r[ia], r[ib]
        for k, trv in (('all', tra), ('top', trb)):
            ours = (v.get(k) or {}).get('label')
            if trv in LEVEL and ours in LEVEL:
                res[k]['n'] += 1
                res[k]['same'] += LEVEL[trv] == LEVEL[ours]
                res[k]['near'] += abs(LEVEL[trv] - LEVEL[ours]) <= 1
            elif trv in LEVEL and k == 'all':
                res['miss'].append(t)
        dt_ = tra in LEVEL and trb in LEVEL and tra != trb
        do = bool(v.get('diverge'))
        res['diverge_tr'] += dt_; res['diverge_ours'] += do; res['diverge_both'] += dt_ and do
    for k in ('all', 'top'):
        n = res[k]['n']
        res[k]['same_pct'] = round(res[k]['same'] / n, 3) if n else None
        res[k]['near_pct'] = round(res[k]['near'] / n, 3) if n else None
    return res


def run(hub, gap=3.0, mx=200, do_fetch=True):
    today = now_kst().date()
    tickers = roster(hub)
    got = fetch(tickers, gap, mx) if do_fetch else {'ok': 0, 'fail': [], 'stopped': '받기 건너뜀(--no-fetch)'}
    events = load_events(tickers)
    if not events:
        print('이력 없음(야후·캐시 모두) — 파일 그대로')
        return 0
    since = (today - dt.timedelta(days=365 * LOOKBACK_YEARS + 20)).isoformat()
    px = load_px(list(events), since)
    firms, src = score_events(events, px, today)
    top = {r['firm'] for r in firms if r.get('top')}
    view = views(events, top, today)
    chk = check(hub, view)
    at = now_kst().strftime('%Y-%m-%d %H:%M KST')
    rules = {'h_main': H_MAIN, 'h_alt': H_ALT, 'years': LOOKBACK_YEARS, 'min_n': MIN_N, 'top_pct': TOP_PCT,
             'view_days': VIEW_DAYS, 'bench': BENCH, 'entry': '발표일 종가(그날이 휴장이면 다음 거래일)'}
    src.update({'roster': len(tickers), 'fetched': got['ok'], 'fetch_fail': got['fail'][:30], 'stopped': got['stopped'],
                'px_missing': sorted(set(events) - set(px))[:30], 'bench_ok': BENCH in px,
                'origin': '야후 upgrades_downgrades(yfinance)'})
    note = ('그림자 — 화면·점수 반영은 각 앱 규칙. 원천을 직접 부르지 말고 이 파일을 읽는다. hit = 3개월(63거래일) SPY 대비 맞힌 비율, '
            'ex = 평균 부호 초과수익(강세 +, 약세 −로 뒤집어 맞힐수록 +, 소수 0.05=5%), *6 = 6개월. top = 적중률·초과수익 둘 다 상위 30%')
    jsave(os.path.join(hub, 'core', 'data', 'analyst_firms.json'),
          {'at': at, 'kind': 'analyst_firms', 'mode': 'shadow', 'order': 'O-hq-팁랭크스 대안(B 20261212-0940)', 'note': note,
           'rules': rules, 'src': src, 'top_n': len(top), 'eligible_n': sum(1 for r in firms if r['ok']), 'firms': firms,
           'tr_check': chk})
    jsave(os.path.join(hub, 'core', 'data', 'analyst_view.json'),
          {'at': at, 'kind': 'analyst_view', 'mode': 'shadow', 'order': 'O-hq-팁랭크스 대안(B 20261212-0940)',
           'note': '종목마다 최근 90일 증권사별 마지막 등급 — all = 전체, top = 상위 증권사(analyst_firms.json top)만. '
                   'label 낱말은 tr_assets.json과 같음. diverge = 상위 2곳 이상이고 라벨이 전체와 다름(신호). chg90 = 최근 90일 상향·하향·개시 건수. pt = 평균 목표가',
           'rules': rules, 'top_firms': sorted(top), 'n': len(view), 'diverge_n': sum(1 for v in view.values() if v['diverge']),
           'data': view})
    print(f"채점 끝: 종목 {len(events)} · 사건 {src['events']} · 채점 {src['scored']} · 순위 증권사 {sum(1 for r in firms if r['ok'])} · 상위 {len(top)}"
          + (f" · TR 일치 전체 {chk['all']['same_pct']} 상위 {chk['top']['same_pct']}" if chk else ''))
    return 0


def selftest():
    import random
    import tempfile
    random.seed(7)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['ANALYST_CACHE'] = tmp
        today = dt.date(2026, 12, 12)
        days = [today - dt.timedelta(days=i) for i in range(1200, 0, -1)]
        days = [d.isoformat() for d in days if d.weekday() < 5]
        px = {BENCH: [(d, 100 * (1.0003 ** i)) for i, d in enumerate(days)]}
        events = {}
        for k, t in enumerate(['AAA', 'BBB', 'CCC', 'DDD']):
            drift = [0.002, -0.001, 0.0005, -0.002][k]
            px[t] = [(d, 50 * ((1 + drift) ** i)) for i, d in enumerate(days)]
            evs = []
            for j in range(0, len(days) - 10, 9):
                good = 'Good' if j % 2 else 'Bad'
                up = drift > 0.0003
                act = ('up' if up else 'down') if good == 'Good' else ('down' if up else 'up')
                evs.append({'d': days[j], 'firm': good, 'from': '', 'to': 'Buy' if act == 'up' else 'Sell', 'action': act, 'pt': 60.0})
            evs.append({'d': days[-5], 'firm': 'Good', 'to': 'Overweight', 'action': 'main', 'pt': 70.0})
            evs.append({'d': days[-4], 'firm': 'Bad', 'to': 'Underweight', 'action': 'main', 'pt': 40.0})
            evs.append({'d': days[-3], 'firm': 'Good2', 'to': 'Outperform', 'action': 'reit', 'pt': 80.0})
            events[t] = evs
        firms, src = score_events(events, px, today)
        f = {r['firm']: r for r in firms}
        assert f['Good']['hit'] == 1.0 and f['Bad']['hit'] == 0.0, f
        assert f['Good']['ex'] > 0 > f['Bad']['ex'], f
        assert f['Good']['n'] >= MIN_N and f['Good'].get('rank') == 1, f
        assert f['Good']['top'] and not f['Bad']['top']
        assert src['scored'] > 0 and src['with_pt'] > 0
        v = views(events, {'Good', 'Good2'}, today)
        assert v['AAA']['all']['n'] == 3 and v['AAA']['top']['label'] == 'StrongBuy', v['AAA']
        assert v['AAA']['all']['label'] == 'Buy' and v['AAA']['diverge'], v['AAA']
        assert bucket('Market Perform') == 0 and bucket('Sector Outperform') == 1 and bucket('Underweight') == -1
        assert call_of({'action': 'init', 'to': 'Hold'}) == 0 and call_of({'action': 'init', 'to': 'Sell'}) == -1
        assert firm_name('J.P. Morgan') == 'JPMorgan' and firm_name('Citi') == 'Citigroup'
        assert fwd([(days[-1], 1.0)], days[-1], 63) == (None, None)
    print('selftest 통과')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run', 'check', 'selftest'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--gap', type=float, default=3.0)
    ap.add_argument('--max', type=int, default=200)
    ap.add_argument('--no-fetch', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'check':
        p = os.path.join(a.hub, 'core', 'data', 'analyst_view.json')
        v = json.load(open(p, encoding='utf-8')).get('data') or {}
        print(json.dumps(check(a.hub, v), ensure_ascii=False))
        return 0
    return run(a.hub, a.gap, a.max, not a.no_fetch)


if __name__ == '__main__':
    sys.exit(main())
