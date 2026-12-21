#!/usr/bin/env python3
"""걸어 둔 트리거의 약속을 **전부** 코드로 확인 (2026-12-22 석스님 "제대로 로직 만들고, 항상 검증하고").

장부 wealth/triggers.json 항목의 `verify` 칸(목록 — 모두 맞아야 함)을 재서 항목마다 True·False·None(모름)을 낸다.
하나라도 False면 '아직 아님', False는 없고 None이 있으면 '조건 확인 필요', 모두 True일 때만 매수·매도 알림이 나간다(모르면 막는다).

항목 type
  close     {ticker, op, value, days=1, since?, until?}   확정 종가가 days 거래일 연속. since·until = 세는 종가의 날짜 범위
  ma        {ticker, ma, op, pct, days=1, since?}          확정 종가의 이동평균 이격 %가 days일 연속(그날그날의 이동평균)
  from_high {ticker, pct, days=1}                          최근 252거래일 종가 고점보다 pct% 이상 아래
  roll_high {ticker, window}                               종가가 그 전 window일 최고 종가 위
  rev       {ticker, want: up|down, period='+1y'}          30일 추정 상향 수와 하향 수 비교
  eps       {ticker, period='+1y', days: 7|30|60|90, op, value}   EPS 추정 변화 %
  ind       {series: fg|a50|margin_dd|dgs10|hy, op, value}
  held / not_held {ticker}                                 그 계좌가 지금 갖고 있나(장부 보유)
  weight    {ticker, op, value}                            그 계좌 안 비중 %(확정 종가 기준)
  any / all {of: [항목…]}                                  겹조건
  human     {text}                                         코드가 못 재는 약속 — 늘 모름(사람이 확인)

`verify`에 적지 않아도 늘 더해지는 것(빠뜨릴 수 없게): 기한 · 계좌가 바뀌어 새 판단 전인지 · 같은 계좌·종목에 더 새 판단이 있는지 ·
대세 판단이 유효한지와 무효선(대세에 따라 달라지는 행동만).

확정 종가 = 끝난 마지막 거래일의 봉. 마감 뒤 20분이 안 됐거나 그날 봉이 아직 없으면 **모름**(전날 종가로 대신하지 않음 —
12/22 06:04 오발동의 원인). 장중 값은 절대 쓰지 않는다. 이틀 연속은 거래일 달력으로 빠진 날이 없어야 인정.
"""
import datetime as dt, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
sys.path.insert(0, os.path.join(B.HUB, 'core', 'data'))
import prices as P  # noqa: E402

SETTLE_MIN = 20       # 마감 뒤 이만큼 지나야 종가를 확정으로 봄
JUMP = 0.30           # 하루에 이보다 크게 움직인 종가는 자료 오류일 수 있어 사람이 확인
EST_MAX_DAYS = 4      # 이익 추정 자료 나이
IND_MAX_DAYS = {'fg': 4, 'a50': 4, 'dgs10': 5, 'hy': 5, 'margin_dd': 70}
OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
OPKO = {'>': '위', '>=': '이상', '<': '아래', '<=': '이하'}
IND_KO = {'fg': '공포탐욕', 'a50': '50일선 위 종목 비율', 'dgs10': '미 10년물 금리', 'hy': '하이일드 가산금리', 'margin_dd': '신용잔고 고점 대비'}
DEFENSE = ('공격', '중립', '수비')


# ───────────── 거래일 ─────────────
def session(market, t):
    """→ (마감이 지난 마지막 거래일, 그 종가가 확정됐나)."""
    if market == 'kr':
        closed = (P.calendar().get('kr') or {}).get('closed') or {}
        d = t.date()
        while d.weekday() >= 5 or d.isoformat() in closed or (d == t.date() and t.hour * 60 + t.minute < 15 * 60 + 30):
            d -= dt.timedelta(days=1)
        return d, not (d == t.date() and t.hour * 60 + t.minute < 16 * 60)
    d = P.last_us_session(t, grace_min=0)
    return d, t >= P.us_close_kst(d) + dt.timedelta(minutes=SETTLE_MIN)


def prev_session(market, d):
    d -= dt.timedelta(days=1)
    if market == 'kr':
        closed = (P.calendar().get('kr') or {}).get('closed') or {}
        while d.weekday() >= 5 or d.isoformat() in closed:
            d -= dt.timedelta(days=1)
        return d
    while not P.us_open(d):
        d -= dt.timedelta(days=1)
    return d


# ───────────── 자료 묶음 ─────────────
def tickers_of(items):
    out = set()
    for v in items or []:
        if isinstance(v, dict):
            if v.get('type') in ('close', 'ma', 'from_high', 'roll_high') and v.get('ticker'):
                out.add(str(v['ticker']))
            out |= tickers_of(v.get('of'))
    return out


def _num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float('inf') else None


def facts(hub, L, syms, t, pool_sym=lambda s, h=None: s):
    """실제 자료. bars = {대상: [(날짜, 종가, 분할)]}, 풀에 있는 것만(바깥 호출 없음)."""
    F = {'t': t, 'bars': {}, 'market': {}, 'est': {}, 'ind': {}, 'hold': B.holdings(L), 'cash': {}, 'stance': None}
    H = B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}
    for a, x in (H.get('accounts') or {}).items() if isinstance(H, dict) else ():
        F['cash'][a] = x.get('cash') if isinstance(x, dict) else None
    want = set(syms) | {'^GSPC'} | {k for r in F['hold'].values() for k in r}
    ps = {s: pool_sym(s, hub) for s in want}
    try:
        r = P.get_daily(sorted(set(ps.values())), since=(t.date() - dt.timedelta(days=420)).isoformat(), app='wealth', allow_fetch=False, now=t)
    except Exception as e:  # noqa: BLE001 — 못 읽으면 모두 '모름'
        print(f'확정 종가 못 읽음: {type(e).__name__}', file=sys.stderr)
        r = {}
    for s, p in ps.items():
        F['market'][s] = 'kr' if P.market_of(p) == 'kr' else 'us'
        F['bars'][s] = [(str(b.get('date'))[:10], _num(b.get('close')), _num(b.get('split'))) for b in (r.get(p) or [])]
    e = B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    F['est'] = {'at': str(e.get('at') or '')[:10], 'fail': e.get('fail') or [], 'data': e.get('data') or {}}
    for k, fn, get in (('fg', 'us_sentiment.json', lambda v: v.get('fg')), ('a50', 'us_breadth.json', lambda v: (v.get('spx') or {}).get('a50'))):
        d = (B.load(os.path.join(hub, 'core', 'series', fn), {}) or {}).get('data') or {}
        for day in sorted(d, reverse=True):
            if isinstance(d[day], dict) and _num(get(d[day])) is not None:
                F['ind'][k] = (str(day)[:10], _num(get(d[day])))
                break
    mg = (B.load(os.path.join(hub, 'core', 'series', 'us_margin.json'), {}) or {}).get('data') or {}
    mk = sorted(k for k in mg if isinstance(mg.get(k), dict) and _num(mg[k].get('debit_mn')))
    if len(mk) >= 12:
        F['ind']['margin_dd'] = (mk[-1][:10], (float(mg[mk[-1]]['debit_mn']) / max(float(mg[k]['debit_mn']) for k in mk[-24:]) - 1) * 100)
    try:
        import ledger as LG
        ids = {'dgs10': 'fred:DGS10', 'hy': 'fred:BAMLH0A0HYM2'}
        got = LG.get_series(list(ids.values()))
        for k, i in ids.items():
            rows = [x for x in got.get(i) or [] if _num(x.get('value')) is not None]
            if rows:
                F['ind'][k] = (rows[-1]['date'][:10], float(rows[-1]['value']))
    except Exception as ex:  # noqa: BLE001
        print(f'금리 자료 못 읽음: {type(ex).__name__}', file=sys.stderr)
    F['stance'] = B.load(os.path.join(hub, 'core', 'stance', 'current.json'), None)
    return F


def closes(F, k, need=1, since_made=None):
    """→ (확정 종가 [(날짜, 값)…], None) 또는 (None, 까닭). 마지막은 반드시 끝난 마지막 거래일, 뒤에서 need일은 빠진 날 없이."""
    m = F['market'].get(k, 'us')
    s, final = session(m, F['t'])
    if not final:
        return None, f'{s.month}/{s.day} 종가 확정 전'
    rows = [r for r in F['bars'].get(k) or [] if r[0] <= s.isoformat()]
    if not rows or rows[-1][0] != s.isoformat():
        return None, f'{k} {s.month}/{s.day} 종가가 아직 안 들어옴'
    d = s
    if len(rows) < need:
        return None, f'{k} 일봉이 모자람({len(rows)}/{need}일)'
    for r in rows[::-1][:need]:
        if r[0] != d.isoformat() or r[1] is None or r[1] <= 0:
            return None, f'{k} {d.month}/{d.day} 종가가 비었음'
        d = prev_session(m, d)
    if len(rows) >= 2 and rows[-2][1] and abs(rows[-1][1] / rows[-2][1] - 1) > JUMP:
        return None, f'{k} 하루 {(rows[-1][1] / rows[-2][1] - 1) * 100:+.0f}% — 자료 오류인지 확인'
    if since_made and any(r[2] not in (None, 0, 1) for r in rows if r[0] >= since_made):
        return None, f'{k} 판단 뒤 주식 분할 — 기준 가격 다시 정함'
    return [(r[0], r[1]) for r in rows], None


def _md(d):
    return f'{int(d[5:7])}/{int(d[8:10])}'


def _streak(vals, op, lim, days, fmt):
    """vals = 최근 days개 [(날짜, 값)] → (ok, 글)."""
    ok = len(vals) >= days and all(OPS[op](v, lim) for _, v in vals)
    return ok, ' · '.join(f'{_md(d)} {fmt(v)}' for d, v in vals)


def one(v, x, F):
    """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
    ty = v.get('type') if isinstance(v, dict) else None
    acc = str(v.get('account') or x.get('account') or '') if isinstance(v, dict) else ''
    made = made_of(x)

    def out(text, ok, now='', asof=None):
        return {'text': text, 'ok': ok, 'now': now, 'asof': asof}
    try:
        if ty in ('any', 'all'):
            sub = [one(s, x, F) for s in v['of']]
            if not sub:
                raise ValueError
            oks = [s['ok'] for s in sub]
            if ty == 'all':
                ok = False if False in oks else None if None in oks else True
            else:
                ok = True if True in oks else None if None in oks else False
            return {**out((' 또는 ' if ty == 'any' else ' 그리고 ').join(s['text'] for s in sub), ok,
                          ' / '.join(str(s['now']) for s in sub if s['now'])), 'of': sub}
        if ty == 'human':
            return out(str(v['text']), None, '코드가 잴 수 없어 사람이 확인')
        k = str(v.get('ticker') or '')
        n = int(v.get('days', 1))
        if ty in ('close', 'ma', 'from_high', 'roll_high') and n < 1:
            raise ValueError
        if ty in ('close', 'ma'):
            lim, op = float(v['value'] if ty == 'close' else v['pct']), v['op']
            OPS[op]
            w = int(v['ma']) if ty == 'ma' else 1
            text = (f'{k} 종가 {lim:g} {OPKO[op]}' if ty == 'close' else f'{k} 종가가 {w}일선 대비 {lim:+g}% {OPKO[op]}') + (f' {n}일 연속' if n > 1 else '')
            if v.get('since'):
                text += f"({_md(v['since'])}{'~' + _md(v['until']) if v.get('until') else '부터'})"
            c, why = closes(F, k, w + n - 1, made if ty == 'close' else None)
            if why:
                return out(text, None, why)
            if v.get('until') and c[-1][0] > v['until']:
                return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남", c[-1][0])
            idx = range(len(c) - n, len(c))
            vals = [(c[i][0], c[i][1] if ty == 'close' else (c[i][1] / (sum(z for _, z in c[i - w + 1:i + 1]) / w) - 1) * 100) for i in idx]
            vals = [z for z in vals if not v.get('since') or z[0] >= v['since']]
            if not vals:
                return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전", c[-1][0])
            ok, now = _streak(vals, op, lim, n, (lambda z: f'{z:g}') if ty == 'close' else (lambda z: f'{z:+.1f}%'))
            return out(text, ok, now, c[-1][0])
        if ty == 'from_high':
            text = f"{k} 1년 고점보다 {abs(float(v['pct'])):g}% 이상 아래"
            c, why = closes(F, k, max(n, 60), made)
            if why:
                return out(text, None, why)
            hi = max(z for _, z in c[-252:])
            ok, now = _streak([(d, (z / hi - 1) * 100) for d, z in c[-n:]], '<=', -abs(float(v['pct'])), n, lambda z: f'{z:+.1f}%')
            return out(text, ok, now, c[-1][0])
        if ty == 'roll_high':
            w = int(v['window'])
            c, why = closes(F, k, w + 1)
            text = f'{k} 종가가 그 전 {w}일 최고 종가 위'
            if why:
                return out(text, None, why)
            hi = max(z for _, z in c[-w - 1:-1])
            return out(text, c[-1][1] > hi, f'{_md(c[-1][0])} {c[-1][1]:g} (최고 {hi:g})', c[-1][0])
        if ty in ('rev', 'eps'):
            pe = v.get('period') or '+1y'
            pko = {'0y': '올해', '+1y': '내년', '0q': '이번 분기', '+1q': '다음 분기'}[pe]
            text = (f"{k} {pko} 이익 추정 30일 {'상향이 하향보다 많음' if v['want'] == 'up' else '하향이 상향보다 많음'}" if ty == 'rev'
                    else f"{k} {pko} 이익 추정 {int(v['days'])}일 변화 {float(v['value']):g}% {OPKO[v['op']]}")
            E = F['est']
            age = (F['t'].date() - dt.date.fromisoformat(E['at'])).days if E.get('at') else 999
            if not 0 <= age <= EST_MAX_DAYS or k in [str(z.get('ticker') if isinstance(z, dict) else z) for z in (E.get('fail') or [])] or k not in E['data']:
                return out(text, None, '이익 추정 자료가 없거나 오래됨', E.get('at'))
            if ty == 'rev':
                r = (E['data'][k].get('eps_revisions') or {}).get(pe) or {}
                u, d = _num(r.get('upLast30days')), _num(r.get('downLast30days'))
                if u is None or d is None or u + d == 0:
                    return out(text, None, '추정을 바꾼 곳이 없음', E['at'])
                return out(text, u > d if v['want'] == 'up' else d > u, f'상향 {u:g} · 하향 {d:g}', E['at'])
            r = (E['data'][k].get('eps_trend') or {}).get(pe) or {}
            a, b = _num(r.get('current')), _num(r.get(f"{int(v['days'])}daysAgo"))
            if a is None or not b or b <= 0:   # 적자에서 % 변화는 방향이 뒤집힘
                return out(text, None, '추정 자료 없음(또는 적자라 % 비교가 안 됨)', E['at'])
            g = (a / b - 1) * 100
            return out(text, OPS[v['op']](g, float(v['value'])), f'{g:+.1f}%', E['at'])
        if ty == 'ind':
            s = v['series']
            lim = float(v['value'])
            text = f'{IND_KO[s]} {lim:g} {OPKO[v["op"]]}'
            got = F['ind'].get(s)
            if not got or got[1] is None or not 0 <= (F['t'].date() - dt.date.fromisoformat(got[0])).days <= IND_MAX_DAYS[s]:
                return out(text, None, '자료가 없거나 오래됨', got and got[0])
            return out(text, OPS[v['op']](got[1], lim), f'{got[1]:g}', got[0])
        if ty in ('held', 'not_held'):
            if acc not in F['hold']:
                return out(f'{k} 보유 확인', None, '계좌 보유 자료 없음')
            has = k in F['hold'][acc]
            return out(f"{k}를 {'갖고 있음' if ty == 'held' else '아직 사지 않음'}", has if ty == 'held' else not has, '보유' if has else '없음')
        if ty == 'weight':
            lim = float(v['value'])
            text = f'{k} 비중 {lim:g}% {OPKO[v["op"]]}'
            row = F['hold'].get(acc)
            if not row or F['cash'].get(acc):   # 현금이 있으면 환율까지 있어야 해서 모름으로
                return out(text, None, '비중을 잴 수 없음')
            if len({r.get('cur') for r in row.values()}) > 1:
                return out(text, None, '통화가 섞여 비중을 못 잼')
            val = {}
            for s, r in row.items():
                c, why = closes(F, s)
                if why:
                    return out(text, None, why)
                val[s] = r['qty'] * c[-1][1]
            w = val.get(k, 0) / sum(val.values()) * 100
            return out(text, OPS[v['op']](w, lim), f'{w:.1f}%')
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        pass
    return out('약속을 읽지 못함', None, '조건 모양 틀림')


# ───────────── 늘 더해지는 약속 ─────────────
def made_of(x):
    """이 조건을 만든(또는 새 판단이 다시 확인한) 날 — YYYY-MM-DD."""
    c = str(x.get('confirmed_at') or x.get('made') or '')[:10]
    if re.match(r'^\d{4}-\d\d-\d\d$', c):
        return c
    m = re.match(r'^t-?(\d{4})(\d\d)(\d\d)-', str(x.get('id') or ''))
    return f'{m[1]}-{m[2]}-{m[3]}' if m else None


def _tick(s):
    return str(s or '').split(':')[-1].strip().upper()


def always(x, F, trs, stale_acc):
    rows = []
    today = F['t'].date().isoformat()

    def add(text, ok, now=''):
        rows.append({'text': text, 'ok': ok, 'now': now, 'asof': today})
    if x.get('until'):
        add('기한 안', str(x['until'])[:10] >= today, str(x['until'])[:10])
    acc = str(x.get('account') or '')
    if acc and acc in stale_acc:
        add('지금 보유를 본 판단', None, '계좌가 바뀐 뒤 새 판단이 아직 없음')
    mine = made_of(x)
    if mine is None:
        add('판단 날짜', None, '언제 정한 조건인지 모름')
    else:
        newer = [y for y in trs if isinstance(y, dict) and y is not x and y.get('account') == x.get('account') and _tick(y.get('target')) == _tick(x.get('target'))
                 and (made_of(y) or '') > mine and str(y.get('state') or '대기') not in ('대체됨', '닫음')]
        if newer:
            add('가장 새 판단', None, f'같은 종목에 더 새 판단이 있음({max(made_of(y) for y in newer)})')
    gate = x.get('stance_gate')
    gate = [gate] if isinstance(gate, str) else list(gate or [])
    if not set(DEFENSE) <= set(gate):   # 대세에 따라 달라지는 행동 — 대세가 유효하고 무효선이 안 닿았을 때만
        s = F.get('stance') or {}
        if not s.get('direction') or not s.get('valid_until') or str(s['valid_until'])[:10] < today:
            add('대세 판단이 유효함', None, '대세 판단 기간이 지남')
        elif not gate:
            add('어느 대세에서 하는 행동인지', None, '적혀 있지 않음')
        elif s.get('direction') not in gate and s.get('phase') not in gate:
            add(f"대세가 {'·'.join(map(str, gate))}", False, str(s.get('direction')))
        else:
            add(f"대세가 {'·'.join(map(str, gate))}", True, f"{s.get('direction')}({s.get('day')})")
            for c in s.get('invalid_if') or []:
                w = str((c or {}).get('what') or '')
                key = w.lower()
                if key in IND_KO:
                    r = one({'type': 'ind', 'series': key, 'op': c.get('op'), 'value': c.get('value')}, x, F)
                else:
                    r = one({'type': 'close', 'ticker': w, 'op': c.get('op'), 'value': c.get('value')}, {}, F)
                # 닿음 = 대세를 다시 정해야 함 → 모름(행동하지 않음), 안 닿음 = 통과
                rows.append({'text': f"대세 무효선 안 닿음 — {r['text']}", 'ok': True if r['ok'] is False else None,
                             'now': r['now'] + ('' if r['ok'] is not True else ' — 닿음, 대세부터 다시'), 'asof': r['asof']})
    return rows


def verify(x, F, trs=(), stale_acc=()):
    """→ {'ok': True|False|None, 'rows': […], 'at', 'left': 아직·모름 글}. verify 칸이 없거나 비면 None."""
    items = x.get('verify')
    rows = always(x, F, trs, set(stale_acc))
    if not isinstance(items, list) or not items:
        rows.append({'text': '함께 약속한 조건', 'ok': None, 'now': '코드가 확인할 모양으로 적혀 있지 않음', 'asof': None})
    else:
        rows = [one(v, x, F) for v in items] + rows
    oks = [r['ok'] for r in rows]
    ok = False if False in oks else True if oks and all(o is True for o in oks) else None
    return {'ok': ok, 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True]}


def lint(x):
    """verify 칸 모양 검사 — 문제 글 목록(빈 목록이면 통과)."""
    bad = []

    def walk(v):
        if not isinstance(v, dict):
            bad.append('항목이 글')
            return
        ty = v.get('type')
        need = {'close': ('ticker', 'op', 'value'), 'ma': ('ticker', 'ma', 'op', 'pct'), 'from_high': ('ticker', 'pct'), 'roll_high': ('ticker', 'window'),
                'rev': ('ticker', 'want'), 'eps': ('ticker', 'days', 'op', 'value'), 'ind': ('series', 'op', 'value'), 'held': ('ticker',),
                'not_held': ('ticker',), 'weight': ('ticker', 'op', 'value'), 'any': ('of',), 'all': ('of',), 'human': ('text',)}.get(ty)
        if need is None:
            bad.append(f'모르는 type {ty}')
            return
        miss = [k for k in need if v.get(k) in (None, '', [])]
        if miss:
            bad.append(f"{ty}: {'·'.join(miss)} 없음")
        if 'op' in need and v.get('op') not in OPS:
            bad.append(f'{ty}: op 틀림')
        if ty == 'rev' and v.get('want') not in ('up', 'down'):
            bad.append('rev: want는 up|down')
        if ty == 'ind' and v.get('series') not in IND_KO:
            bad.append('ind: 모르는 지표')
        for s in v.get('of') or []:
            walk(s)
    items = x.get('verify')
    if not isinstance(items, list) or not items:
        return ['verify 칸 없음 — 매수·매도 알림으로 나갈 수 없음']
    for v in items:
        walk(v)
    text = ' '.join(str(x.get(k) or '') for k in ('action', 'label')) + ' ' + str((x.get('cond') or {}).get('text') if isinstance(x.get('cond'), dict) else '')
    flat = repr(items)
    if 'human' not in flat:   # 글에 적은 약속이 구조에 빠지면 막음(12/22 오발동의 원인)
        if re.search(r'(2일|이틀|3거래일|3일) ?(연속|유지|위|아래|확인|안착)|이틀|연속', text) and not re.search(r"'days': [2-9]", flat):
            bad.append("글에는 '며칠 연속'이 있는데 verify에 days가 없음")
        if re.search(r'상향|하향|추정|EPS', text) and not re.search(r"'type': '(rev|eps)'", flat):
            bad.append('글에는 이익 추정 조건이 있는데 verify에 없음')
        if re.search(r'(PCE|FOMC|실적|CPI|고용) ?(발표 )?(뒤|후)', text) and "'since'" not in flat:
            bad.append("글에는 '발표 뒤'가 있는데 verify에 since 날짜가 없음")
    return bad
