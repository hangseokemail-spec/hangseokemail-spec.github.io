#!/usr/bin/env python3
"""후보 찾기 — S&P 500 전체를 석스님 기준 여섯 가지로 훑어 계좌 목적마다 읽어 볼 회사를 고른다(JUDGE.md 22절).

여기서 나온 순서는 추천이 아니다. 협의체가 원문을 읽고 따질 회사의 명단이다. 점수가 앞날을 맞힌다는 증거는 아직 없어서
날마다 명단을 적어 두고(scout_log.jsonl) 시장·석스님의 실제 계좌와 견주어 나중에 채점한다.

여섯 가지(12/25 석스님): 추세 · 최근 흐름 · 해자를 지키는 힘 · 돈이 몰리는 곳 · 이익이 날 개연성 · 튼튼한 재무.
값은 모두 S&P 500 안의 순위(0~100)로 바꾼다. 자료가 없는 칸은 0점이 아니라 빈칸이고, 빈칸이 많으면 명단에 '자료 부족'으로 따로 둔다.
Finviz 원값은 공개할 수 없으므로 결과는 비공개 장부에만 쓴다.

    python3 core/wealth/scout.py run  --ledger <장부>            # wealth/acct/scout.json
    python3 core/wealth/scout.py pack --ledger <장부> LLY NOW …  # 다른 앱이 그 회사를 두고 한 말을 한데 모음
"""
import argparse
import csv
import datetime as dt
import glob
import json
import math
import os
import random
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
KST = dt.timezone(dt.timedelta(hours=9))
AXES = {'trend': '추세', 'shift': '최근 흐름', 'moat': '해자를 지키는 힘', 'money': '돈이 몰리는 곳', 'profit': '이익이 날 개연성', 'solid': '튼튼한 재무'}
# 칸: (축, 이름, 원천, 큰 쪽이 좋은가)
QUOTE_N = 15      # 계좌마다 글을 붙일 후보 수(acct_watch.SCOUT_N과 같게)
COLS = {
    'half': ('trend', '반년 수익률', 'finviz', 1), 'year': ('trend', '1년 수익률', 'finviz', 1),
    'sma200': ('trend', '200일선과의 거리', 'finviz', 1), 'high': ('trend', '1년 최고가와의 거리', 'finviz', 1),
    'est90': ('shift', '내년 이익 추정이 90일 동안 바뀐 폭', 'est', 1), 'rev30': ('shift', '30일 동안 올린 증권사와 내린 증권사의 차', 'est', 1),
    'qtr': ('shift', '석 달 수익률', 'finviz', 1), 'guide': ('shift', '회사가 전망을 올린 수와 내린 수의 차', 'radar', 1),
    'roic': ('moat', '투자한 자본으로 번 비율', 'finviz', 1), 'gross': ('moat', '매출총이익률', 'finviz', 1),
    'keep': ('moat', '이익률이 5년 평균보다 높은 정도', 'fund', 1), 'dm': ('moat', '1년 동안 이익률이 바뀐 폭', 'fund', 1),
    'guru': ('money', '구루가 산 곳과 판 곳의 차', 'guru', 1), 'etf': ('money', '액티브 ETF가 늘린 수와 줄인 수의 차', 'etf', 1),
    'inst': ('money', '기관 보유가 바뀐 폭', 'finviz', 1), 'indmom': ('money', '같은 업종의 반년 수익률', 'finviz', 1),
    'insider': ('money', '내부자가 산 정도', 'insider', 1),
    'epsg': ('profit', '내년 이익 성장률 추정', 'est', 1), 'salesg': ('profit', '지난 1년 매출 성장률', 'fund', 1),
    'g5': ('profit', '앞으로 5년 매출 성장 추정', 'fund', 1), 'spread': ('profit', '증권사 추정이 벌어진 정도', 'est', 0),
    'fcfm': ('solid', '매출에서 남는 현금 비율', 'fund', 1), 'debt': ('solid', '자기자본에 견준 빚', 'finviz', 0),
    'checks': ('solid', '재무 점검을 통과한 비율', 'fund', 1), 'opm': ('solid', '영업이익률', 'finviz', 1),
}
# 계좌 목적마다 무게가 다르다. 오래 묻어 둘 돈은 해자와 이익, 짧게 공격할 돈은 추세와 최근 흐름에 더 싣는다.
PROFILES = {
    'long': {'name': '오래 묻어 둘 아이들 돈', 'accounts': ['a2', 'a3'], 'w': {'trend': 10, 'shift': 15, 'moat': 25, 'money': 10, 'profit': 30, 'solid': 10}},
    'fast': {'name': '짧게 보고 더 공격적으로 불릴 돈', 'accounts': ['a4'], 'w': {'trend': 25, 'shift': 25, 'moat': 5, 'money': 15, 'profit': 20, 'solid': 10}},
    'core': {'name': '시장보다 크게 불릴 돈', 'accounts': ['a1'], 'w': {'trend': 15, 'shift': 20, 'moat': 20, 'money': 10, 'profit': 25, 'solid': 10}},
}
TOP, DRAWS, NEED = 25, 200, 4   # 명단 크기, 무게를 흔들어 보는 횟수, 채워져야 하는 축


def J(path, default=None):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def num(v):
    try:
        return float(str(v).replace('%', '').replace(',', ''))
    except ValueError:
        return None


OLD = dt.datetime.min.replace(tzinfo=KST)


def _when(s):
    """'2026-12-24' · '2026-12-24 11:10 KST' · 시간대가 붙은 시각 → 견줄 수 있는 때. 못 읽으면 None."""
    try:
        d = dt.datetime.fromisoformat(str(s).replace(' KST', ''))
        return (d if d.tzinfo else d.replace(tzinfo=KST)).astimezone(KST)
    except (ValueError, OverflowError):
        return None


def load(hub, L):
    """원천을 한 번씩 읽어 {티커: {칸: 값}}과 원천 상태를 돌려준다. 못 읽은 원천은 숨기지 않고 상태에 적는다."""
    sp = (J(f'{hub}/core/data/index_members.json') or {}).get('sp500') or []
    row, src = {t: {} for t in sp}, {}

    def note(key, at, n):
        src[key] = {'at': at, 'n': n, 'ok': n > 0}

    def put(t, k, v):
        if t in row and v is not None:
            row[t][k] = v

    fz = {}
    try:
        with open(f'{L}/snap/finviz/screener.csv', encoding='utf-8') as f:
            fz = {r['Ticker'].replace('.', '-'): r for r in csv.DictReader(f)}
    except OSError:
        pass
    pick = {'half': 'Performance (Half Year)', 'year': 'Performance (Year)', 'sma200': '200-Day Simple Moving Average', 'high': '52-Week High',
            'qtr': 'Performance (Quarter)', 'roic': 'Return on Invested Capital', 'gross': 'Gross Margin', 'inst': 'Institutional Transactions',
            'debt': 'Total Debt/Equity', 'opm': 'Operating Margin'}
    ind = {}
    for t in sp:
        r = fz.get(t.replace('.', '-'))
        if not r:
            continue
        for k, c in pick.items():
            put(t, k, num(r.get(c)))
        row[t]['_'] = {'name': r['Company'], 'sector': r['Sector'], 'industry': r['Industry'], 'fpe': num(r.get('Forward P/E')), 'mcap': num(r.get('Market Cap'))}
        ind.setdefault(r['Industry'], []).append(row[t].get('half'))
    for t in sp:
        x = [v for v in ind.get(row[t].get('_', {}).get('industry'), []) if v is not None]
        if len(x) >= 3:
            put(t, 'indmom', st.median(x))
    note('finviz', (J(f'{L}/snap/finviz/meta.json') or {}).get('fetched_at_kst'), sum('_' in v for v in row.values()))

    est, at = {}, None
    for name in ('yf_est_sp500', 'yf_est'):      # 두 파일에 다 있는 회사는 더 늦게 받은 쪽 하나만
        d = J(f'{hub}/core/data/{name}.json') or {}
        at = min(filter(None, [at, d.get('at')]), default=None)
        for t, v in (d.get('data') or {}).items():
            if t not in row or not isinstance(v, dict):
                continue
            when = _when(v.get('got')) or _when(d.get('at')) or OLD, _when(d.get('at')) or OLD
            if (t not in est or when >= est[t][0]):
                est[t] = when, v
    for t, (_, v) in est.items():
        tr, rv, ee = ((v.get(k) or {}).get('+1y') or {} for k in ('eps_trend', 'eps_revisions', 'earnings_estimate'))
        now, old, an = tr.get('current'), tr.get('90daysAgo'), ee.get('numberOfAnalysts') or 0
        if now is not None and old and old > 0:
            put(t, 'est90', max(-60, min(60, (now / old - 1) * 100)))
        if an >= 3:
            if rv.get('upLast30days') is not None and rv.get('downLast30days') is not None:      # 기록이 없는 것과 아무도 안 바꾼 것은 다르다
                put(t, 'rev30', (rv['upLast30days'] - rv['downLast30days']) / an)
            if ee.get('avg') and ee['avg'] > 0 and ee.get('high') is not None and ee.get('low') is not None:
                put(t, 'spread', (ee['high'] - ee['low']) / ee['avg'])
        # 지난해 이익이 0에 가까우면 성장률이 뜻을 잃는다 → 지난해가 흑자일 때만, 150%까지만 센다
        if ee.get('growth') is not None and (ee.get('yearAgoEps') or 0) > 0:
            put(t, 'epsg', min(1.5, ee['growth']))
            row[t].setdefault('_', {})['epsg_raw'] = ee['growth']      # 지수 전체 성장률은 자르지 않은 값으로 센다
    note('est', at, len(est))

    n, at = 0, None
    for f in sorted(glob.glob(f'{hub}/fund/g*.json')):
        for t, v in (J(f) or {}).items():
            if t not in row or v.get('status') != 'ok':
                continue
            n += 1
            at = max(filter(None, [at, v.get('price_d')]), default=None)
            put(t, 'salesg', v.get('g_ttm'))
            put(t, 'g5', v.get('g5'))
            put(t, 'dm', v.get('dm'))
            if v.get('m') is not None and v.get('mb') is not None:
                put(t, 'keep', v['m'] - v['mb'])
            if v.get('fcf') is not None and v.get('rev'):
                put(t, 'fcfm', v['fcf'] / v['rev'])
            c = [x.get('ok') for x in v.get('checks') or [] if x.get('ok') is not None]
            if c:
                put(t, 'checks', sum(c) / len(c))
            row[t].setdefault('_', {}).update(ko=v.get('name'), rev=v.get('rev'), er=v.get('er'), er_lo=v.get('er_lo'), fund=v.get('label'), read=(v.get('read') or {}).get('say'))
    note('fund', at, n)

    n = 0
    stk = J(f'{L}/snap/guru13f/data/stocks.json') or []
    for s in stk:
        t = s.get('k')
        if t not in row:
            continue
        last = [a[-1] for a in (s.get('a') or {}).values() if a]
        buy, sell = sum(x in 'NA' for x in last), sum(x in 'RS' for x in last)
        if buy + sell >= 3:
            put(t, 'guru', (buy - sell) / (buy + sell) * min(1, (buy + sell) / 8))
            n += 1
    stats = J(f'{L}/snap/guru13f/data/stats.json') or []
    note('guru', next((x.get('latest') for x in stats if x.get('sec') == 'info'), None) if isinstance(stats, list) else None, n)

    n, days = 0, sorted(glob.glob(f'{L}/snap/etf/us_changes/20*.json'))[-10:]
    net = {}
    for f in days:
        d = J(f) or {}
        for k, s in (('new', 1), ('up', 1), ('down', -1), ('out', -1)):
            for x in d.get(k) or []:
                net[x['ticker']] = net.get(x['ticker'], 0) + s
    for t, v in net.items():
        put(t, 'etf', v)
        n += t in row
    note('etf', os.path.basename(days[-1])[:10] if days else None, n)

    d = J(f'{hub}/core/data/insider_signal.json') or {}
    for t, v in (d.get('data') or {}).items():
        if (v.get('buy_usd') or 0) > 0:      # 파는 이유는 여럿이라 산 것만 센다
            put(t, 'insider', v.get('buy_pts'))
    note('insider', d.get('at'), sum('insider' in v for v in row.values()))

    d, g = J(f'{hub}/core/share/detail.json') or {}, {}
    for x in d.get('notes') or []:
        if x.get('app') == 'radar':
            for s in x.get('more') or []:
                g[x['on']] = g.get(x['on'], 0) + ('비교: 올림)' in s) - ('비교: 내림)' in s)
    for t, v in g.items():
        put(t, 'guide', v)
    note('radar', d.get('made'), sum(t in row for t in g))
    return row, src


def ranks(row):
    """칸마다 순위를 0~100으로 바꾸고 축마다 평균낸다."""
    pct = {t: {} for t in row}
    for k, (_, _, _, up) in COLS.items():
        have = sorted(v[k] for v in row.values() if k in v)
        if len(have) < 5:
            continue
        for t, v in row.items():
            if k in v:
                lo, hi = _bis(have, v[k])
                p = (lo + hi) / 2 / len(have) * 100
                pct[t][k] = p if up else 100 - p
    ax = {}
    for t, p in pct.items():
        ax[t] = {}
        for a in AXES:
            x = [p[k] for k in p if COLS[k][0] == a]
            if len(x) >= 2:
                ax[t][a] = sum(x) / len(x)
    return pct, ax


def _bis(a, v):
    import bisect
    return bisect.bisect_left(a, v), bisect.bisect_right(a, v)


def score(ax, w):
    out = {}
    for t, x in ax.items():
        if len(x) >= NEED:
            s = sum(w[a] for a in x)
            out[t] = sum(w[a] * v for a, v in x.items()) / s
    return out


def top(sc, n=TOP):
    return sorted(sc, key=lambda t: (-sc[t], t))[:n]


def _raw(v, k):
    """순위를 매기려고 150%에서 자른 값 말고 실제 성장률. 지수도 회사도 이 값으로 견준다."""
    x = v.get('_', {}).get(k + '_raw')
    return v[k] if x is None else x


def grows(row, bar):
    """석스님 12/23 "이 모든 것의 성장성이 지수 평균 성장률보다는 큰 것만 선정" — 내년 이익이나 지난 1년 매출이 지수보다 빨리 느는가."""
    return {t for t, v in row.items() if any(v.get(k) is not None and bar[k] is not None and _raw(v, k) > bar[k] for k in ('epsg', 'salesg'))}


META = {'finviz': ('mcap', 'fpe'), 'fund': ('rev',), 'est': ('epsg_raw',)}      # 지수 성장률을 세는 데 쓰는 바탕값이 온 곳


def without(row, s):
    """그 원천에서 온 값을 모두 뺀 표. 순위만이 아니라 성장 문턱까지 다시 재려고."""
    return {t: {**{k: x for k, x in v.items() if k != '_' and COLS[k][2] != s}, '_': {k: x for k, x in v.get('_', {}).items() if k not in META.get(s, ())}} for t, v in row.items()}


def index_growth(row):
    """지수 회사들을 한 회사로 합쳤을 때의 성장률. 시가총액으로 평균내면 비싸고 빠른 회사 몇 곳이 문턱을 끌어올려, 작년 매출과 올해 이익의 크기로 잰다."""
    def total(k, base):
        x = [(g, b) for v in row.values() if k in v and (g := _raw(v, k)) is not None and (b := base(v.get('_', {}), g)) and b > 0]
        return sum(g * b for g, b in x) / sum(b for _, b in x) if x else None
    return {'epsg': total('epsg', lambda m, g: m['mcap'] / m['fpe'] / (1 + g) if m.get('mcap') and m.get('fpe') and g > -1 else None),
            'salesg': total('salesg', lambda m, g: m['rev'] / (1 + g) if m.get('rev') and g > -1 else None)}


# 앱의 답 가운데 '사는 쪽'만. 사도 됨·분할매수처럼 늘 많은 답은 요 며칠 새로 바뀐 것만 받는다
SAYS = {'pb': ('석스 콜', lambda n: n.get('k') == '사세요', 0), 'fund': ('펀더멘털 저울', lambda n: n.get('k') == '사세요', 0),
        'ta': ('타점', lambda n: n.get('k') == '사도 됨', 3), 'chart': ('차트 시그널', lambda n: n.get('k') in ('매수', '분할매수'), 3),
        'guru': ('구루들의 생각', lambda n: str(n.get('k')).endswith(' inflow'), 0), 'etf': ('액티브 ETF', lambda n: re.match(r'늘림 [1-9]\d* 줄임 0$', str(n.get('k'))), 0)}
BOARD_H = 26      # 앱끼리 나누는 게시판이 이보다 묵으면 쓰지 않음


def young(made, now, hours):
    """만든 때가 이 시간 안인가. 앞날로 적힌 것, 못 읽는 날짜는 아니다."""
    try:
        return dt.timedelta() <= now - dt.datetime.fromisoformat(made) < dt.timedelta(hours=hours)
    except (TypeError, ValueError):
        return False


def says(hub, sp, now):
    """다른 금융 앱이 사는 쪽으로 답한 S&P 500 회사 → ({티커: [{app, name, say, why, since}]}, 상태). 읽어 볼 후보로만 올리고 점수에는 넣지 않는다."""
    b, out = J(f'{hub}/core/share/board.json') or {}, {}
    ok = young(b.get('made'), now, BOARD_H)
    count = dict.fromkeys(SAYS, 0)
    for n in b.get('notes') or [] if ok else []:
        t = n.get('on')
        if n.get('app') not in SAYS or t not in sp:
            continue
        name, hit, days = SAYS[n['app']]
        since = _when(n.get('since'))
        if since is None or since > now:      # 언제부터인지 모르거나 앞날로 적힌 답은 쓰지 않음
            continue
        new = bool(n.get('was')) and (now.date() - since.date()).days <= days      # was가 없으면 바뀐 것이 아니라 처음 적힌 답
        if hit(n) and (not days or new):
            count[n['app']] += 1
            out.setdefault(t, []).append({'app': n['app'], 'name': name, **{k: n.get(k) for k in ('say', 'why', 'since')}})
    return out, {'ok': ok, 'made': b.get('made'), 'n': count}


def ahead(hub, L, sp):
    """판을 바꿀 변화에서 돈을 버는 자리에 선 S&P 500 회사 → ({티커: [자리]}, 상태). 밀려나는 자리와 관심 없는 변화는 뺀다(core/future/firms.py). 읽어 볼 후보로만 올리고 점수에는 넣지 않는다."""
    sys.path.insert(0, os.path.join(hub, 'core', 'future'))
    try:
        import firms as F
        d = J(f'{L}/future/firms.json')
        wrong = F.check(d)
        if wrong:
            return {}, {'ok': False, 'why': wrong[0]}
        every = F.names(L)
        out = {t: [{k: x.get(k) for k in ('piece', 'verdict', 'seat', 'role', 'share', 'share_at', 'against')} for x in v] for t, v in every.items() if t in sp}
        return out, {'ok': bool(out), 'made': d.get('made'), 'n': len(out), 'outside': len(every) - len(out)}
    except Exception as e:  # noqa: BLE001 못 읽어도 명단은 나가고, 회의 자료에 못 읽었다고 적힘
        return {}, {'ok': False, 'why': type(e).__name__}


def build(hub, L, held=(), now=None):
    now = now or dt.datetime.now(KST)
    row, src = load(hub, L)
    pct, ax = ranks(row)
    bar = index_growth(row)
    ok = grows(row, bar)
    cut = {t: v for t, v in ax.items() if t in ok}
    # 원천을 하나씩 빼고 다시 매겨, 어느 정보가 누구를 명단에 올렸는지 본다
    loo = {}
    for s in list(src):
        less = without(row, s)
        left = grows(less, index_growth(less))
        loo[s] = {t: v for t, v in ranks(less)[1].items() if t in left}
    out = {'made': now.isoformat(timespec='seconds'), 'src': src, 'index_growth': bar, 'n': len(row), 'n_grow': len(ok),
           'thin': sorted(t for t, v in ax.items() if len(v) < NEED), 'profiles': {}, 'rows': {}, 'held': {}}
    # 글에서 올라온 곳(words.py): 숫자 순위에 없어도 위원이 읽는다. 말이 많은 것은 점수가 아니다
    w = J(f'{L}/wealth/acct/words.json') or {}
    fresh = young(w.get('made'), now, 48)
    src['words'] = {'ok': fresh, 'made': w.get('made'), 'n': len(w.get('names') or {})}
    out['words'] = {'made': w.get('made'), 'fresh': fresh, 'names': [{'t': t, 'grows': t in ok, **w['names'][t]} for t in (w.get('up') or []) if fresh]}
    # 다른 앱의 답에서 올라온 곳: 같은 자료를 여러 앱이 나눠 쓰므로(석스 콜은 저울·타점을 합친 답) 앱 수를 표로 세지 않는다
    app, src['apps'] = says(hub, set(row), now)
    out['apps'] = {'made': src['apps']['made'], 'fresh': src['apps']['ok'], 'names': [{'t': t, 'grows': t in ok, 'said': v} for t, v in sorted(app.items())]}
    # 판을 바꿀 변화에서 올라온 곳: 지금 이익의 순위에 없어도 위원이 읽는다
    fut, src['future'] = ahead(hub, L, set(row))
    out['future'] = {'made': src['future'].get('made'), 'names': [{'t': t, 'grows': t in ok, 'seats': v} for t, v in sorted(fut.items())]}
    call = {n.get('on'): n.get('say') for n in (J(f'{hub}/core/share/board.json') or {}).get('notes') or [] if n.get('app') == 'pb'} if src['apps']['ok'] else {}      # 석스 콜의 답. 사지 말라는 답도 후보 옆에 적는다
    seen = set(held) | {x['t'] for x in out['words']['names']} | set(app) | set(fut)
    for key, pf in PROFILES.items():
        sc = score(cut, pf['w'])
        names = top(sc)
        rnd, hit = random.Random(7), dict.fromkeys(names, 0)
        for _ in range(DRAWS):
            shaken = {a: v * rnd.uniform(.4, 1.6) for a, v in pf['w'].items()}
            for t in top(score(cut, shaken)):
                if t in hit:
                    hit[t] += 1
        by = {s: sorted(set(names) - set(top(score(a, pf['w'])))) for s, a in loo.items()}
        out['profiles'][key] = {'name': pf['name'], 'accounts': pf['accounts'], 'w': pf['w'], 'by_source': by,
                                'names': [{'t': t, 's': round(sc[t], 1), 'steady': round(hit[t] / DRAWS, 2)} for t in names]}
        seen.update(names)
        allsc = score(ax, pf['w'])
        order = top(allsc, len(allsc))      # 성장 문턱과 상관없이 전체에서의 자리(후보 명단의 순서와 다르다)
        out['held'][key] = {t: {'s': round(allsc[t], 1), 'rank': order.index(t) + 1, 'of': len(order), 'grows': t in ok} if t in allsc else None for t in held}
    for t in sorted(seen & set(row)):
        best = sorted(pct[t], key=lambda k: -pct[t][k])
        out['rows'][t] = {**row[t].get('_', {}), 'pb': call.get(t), 'axes': {a: round(v) for a, v in ax[t].items()},
                          'good': [[COLS[k][1], round(pct[t][k])] for k in best[:4]], 'words': (w.get('names') or {}).get(t) if fresh else None, 'bad': [[COLS[k][1], round(pct[t][k])] for k in best[::-1][:3]],
                          'raw': {k: round(v, 4) for k, v in row[t].items() if k != '_'}}
    return out


def held_names(L):
    """지금 가진 것과 지금 추천에 든 것. 후보는 늘 이들과 나란히 놓고 본다."""
    out = {h['ticker'] for a in ((J(f'{L}/wealth/db/holdings.json') or {}).get('accounts') or {}).values() for h in a.get('holdings') or [] if h.get('cur') == 'USD'}
    for a in ((J(f'{L}/wealth/acct/view.json') or {}).get('accounts') or {}).values():
        for r in (a.get('gap') or {}).get('rows') or []:
            if r.get('t') and r['t'].isascii() and not r['t'][:1].isdigit():
                out.add(r['t'])
    return sorted(out)


def held_kr(L):
    """지금 가진 것과 추천에 든 국내 상장 상품."""
    return sorted({r['t'] for a in ((J(f'{L}/wealth/acct/view.json') or {}).get('accounts') or {}).values() for r in (a.get('gap') or {}).get('rows') or [] if re.fullmatch(r'\d[0-9A-Z]{5}', str(r.get('t')))})


def pack(hub, L, names):
    """그 회사를 두고 앱들이 한 말(이유·숫자까지), 미래 지도 흔적, 최근 어닝콜 질문을 모은다. 후보를 읽는 사람이 앱을 하나씩 열지 않게."""
    board, det = J(f'{hub}/core/share/board.json') or {}, J(f'{hub}/core/share/detail.json') or {}
    prof, tr = {}, []
    for f in glob.glob(f'{hub}/fund/g*.json'):
        prof.update({t: v.get('name') for t, v in (J(f) or {}).items() if t in names})
    try:
        with open(f'{L}/future/traces.jsonl', encoding='utf-8') as f:
            tr = [json.loads(x) for x in f if x.strip()]
    except OSError:
        pass
    out = {}
    for t in names:
        o = out[t] = {'name': prof.get(t), 'say': [], 'more': [], 'trace': [], 'call': []}
        o['say'] = [{k: n.get(k) for k in ('app', 'say', 'why', 'since')} for n in board.get('notes') or [] if n.get('on') == t]
        o['more'] = [[n['app'], n['more']] for n in det.get('notes') or [] if n.get('on') == t]
        o['trace'] = [[x['day'], x['src'], x['text']] for x in tr if o['name'] and o['name'] in x.get('text', '')][-5:]
        calls = sorted(glob.glob(f'{L}/radar/calls_ko/{t}-*.json'))
        if calls:
            c = J(calls[-1]) or {}
            o['call'] = [c.get('call_date'), [[q.get('q_short'), (q.get('a_ko') or '')[:400]] for q in (c.get('qa') or [])[:8]]]
    return out


US_OF = {'반도체': ['SMH'], '전력·원자력': ['XLU', 'URA', 'GRID'], '우주·방산': ['ITA'], '바이오·의료': ['XLV', 'XBI'], 'AI·소프트웨어': ['IGV', 'CIBR']}      # 국내 ETF의 갈래 → 기억에 적힌 미국 업종 ETF
MEMO = '참고용이다. 효과가 아직 확인되지 않아 판단 근거로 세지 않는다'


def memory(hub, on, now, per=2):
    """장기기억(core/thesis)에서 이어진 것 → {코드: [한 줄]}. on은 {코드: [기억에서 찾을 티커]}. 지나간 일은 그 티커가 적힌 것만, 그 뒤 20거래일이 끝나 결과가 정해진 것만.
    사후에 붙인 교훈은 싣지 않는다. 켜진 연결 고리는 그 티커를 재는 식에 쓰는 것만."""
    sys.path.insert(0, os.path.join(hub, 'core', 'thesis'))
    import brain_read as BR
    import episodes as EP
    done = (J(f'{hub}/core/thesis/episodes/outcomes.json') or {}).get('rows') or {}
    ev, live = EP.load_src(), BR.part_lines()['on']
    if not ev or not done:
        raise ValueError('기억이 비어 있음')
    raw = {x['id']: json.dumps([x.get(k) for k in ('from', 'to', 'trigger')], ensure_ascii=False) for x in (J(f'{hub}/core/thesis/lines.json') or {}).get('lines') or []}
    day, out = now.date().isoformat(), {}
    for t, find in on.items():
        rows = []
        for e in sorted(ev, key=lambda e: e['date'], reverse=True):
            o = done.get(e['id']) or {}
            if not ((o.get('done') or {}).get('h20') or '9') < day:
                continue
            for box, word in (('prep', '미리 준비한 쪽'), ('lose', '타격을 받은 쪽'), ('etf', '업종')):
                hit = next((x for x in find if isinstance(((o.get(box) or {}).get(x) or {}).get('h20'), (int, float))), None)
                if hit:
                    rows.append(f"{e['date']} {e['type']}: {word} {hit}, 20거래일 동안 S&P 500에 견줘 {(math.exp(o[box][hit]['h20']) - 1) * 100:+.1f}%({e['id']})")
                    break
        link = [f"켜진 연결 {x['id']}: {x['why']} (맞서는 풀이: {x['rival']})" for x in live if any(re.search(rf'px:{re.escape(f)}\b', raw.get(x['id'], '')) for f in find)]
        if rows or link:
            out[t] = link[:per] + rows[:per]
    return out


def quotes(hub, L, d, now):
    """회의에 이름이 오를 회사(글에서 올라온 곳, 계좌마다의 후보, 지금 가진 곳)의 글 → {티커: {cards, texts}}. 글 자료가 낡았으면 빈 것."""
    import words as W
    if not d['words']['fresh']:
        return {}
    names = W.universe(hub)
    w, seen, cs = W.build(L, names, now)
    held = {t for v in d['held'].values() for t in v}
    return W.said(w, seen, cs, names, sorted({x['t'] for x in d['words']['names']} | {x['t'] for v in d['profiles'].values() for x in v['names'][:QUOTE_N]} | held))


def save(L, d):
    path = f'{L}/wealth/acct/scout.json'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    log = f'{L}/wealth/acct/scout_log.jsonl'
    day = d['made'][:10]
    old = [x for x in (open(log, encoding='utf-8').read().splitlines() if os.path.exists(log) else []) if x.strip()]
    if not any(json.loads(x)['day'] == day for x in old[-3:]):     # 하루에 한 줄, 처음 적은 것이 남는다(나중에 고쳐 채점하지 않게)
        with open(log, 'a', encoding='utf-8') as f:
            f.write(json.dumps({'day': day, 'made': d['made'], 'words': [x['t'] for x in d['words']['names']], 'apps': {x['t']: [y['app'] for y in x['said']] for x in d['apps']['names']}, 'future': [x['t'] for x in d['future']['names']], 'top': {k: [x['t'] for x in v['names']] for k, v in d['profiles'].items()}, 'etf': [x['t'] for x in (d.get('etf') or {}).get('names') or []]}, ensure_ascii=False) + '\n')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=('run', 'pack'))
    p.add_argument('names', nargs='*')
    p.add_argument('--ledger', required=True)
    p.add_argument('--hub', default=HUB)
    a = p.parse_intermixed_args()
    if a.cmd == 'pack':
        print(json.dumps(pack(a.hub, a.ledger, a.names), ensure_ascii=False, indent=1))
        return 0
    d = build(a.hub, a.ledger, held_names(a.ledger))
    bad = [k for k, v in d['src'].items() if not v['ok']]
    if d['n'] < 400 or 'finviz' in bad or 'est' in bad:
        print('후보 찾기: 바탕 자료를 읽지 못해 앞 명단을 그대로 둔다', bad, d['n'])
        return 1
    try:
        d['said'] = quotes(a.hub, a.ledger, d, dt.datetime.now(KST))
        d['src']['quotes'] = {'ok': bool(d['said']), 'n': len(d['said'])}
    except Exception as e:  # noqa: BLE001 글을 못 옮겨도 명단은 나가고, 회의 자료에 못 읽었다고 적힘
        d['said'], d['src']['quotes'] = {}, {'ok': False, 'why': type(e).__name__}
    now = dt.datetime.now(KST)
    try:      # 연금·ISA·IRP가 볼 국내 ETF. 못 만들어도 회사 명단은 나가고, 그 계좌의 회의 자료에 못 읽었다고 적힘
        import scout_kr as K
        d['etf'], d['src']['kr_etf'] = K.build(a.hub, held_kr(a.ledger), now)
    except Exception as e:  # noqa: BLE001
        d['etf'], d['src']['kr_etf'] = None, {'ok': False, 'why': type(e).__name__}
    try:
        names = {x['t'] for v in d['profiles'].values() for x in v['names'][:QUOTE_N]} | {x['t'] for x in d['words']['names']} | {t for v in d['held'].values() for t in v}
        on = {t: [t] for t in names}
        for x in [y for k in ('names', 'mix') for y in (d['etf'] or {}).get(k) or []] + [y for y in ((d['etf'] or {}).get('held') or {}).values() if y]:
            on[x['t']] = US_OF.get(x['group'], [])
        d['memory'] = {'note': MEMO, 'on': memory(a.hub, on, now)}
        d['src']['memory'] = {'ok': True, 'n': len(d['memory']['on'])}
    except Exception as e:  # noqa: BLE001
        d['memory'], d['src']['memory'] = None, {'ok': False, 'why': type(e).__name__}
    bad = [k for k, v in d['src'].items() if not v['ok']]
    save(a.ledger, d)
    print('후보 찾기:', {k: [x['t'] for x in v['names'][:8]] for k, v in d['profiles'].items()}, '못 읽은 원천', bad)
    return 0


if __name__ == '__main__':
    sys.exit(main())
