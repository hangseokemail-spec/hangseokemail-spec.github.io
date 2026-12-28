#!/usr/bin/env python3
"""추천 포트 종목마다 '빼는 조건'을 숫자로 — break_rule (석스님 2026-12-16 01:44, 서버 코드, 토큰 0).

"4가지 버전 추천 포트 안에 있는 종목 교체는 어떤 주기 혹은 판단에 맞춰서 변경되는 거지? 각자의 명확한 기준과 교체 논리는 확실한거지?"

종목마다 코드가 잴 수 있는 조건 둘 이상(말로 된 까닭은 `why`에 그대로):
  eps_rev  내년(+1y) EPS 추정 60일 변화 ≤ −5%                 — core/data/yf_est.json eps_trend(+1y current vs 60daysAgo)
  guide    실적 발표 뒤 7일 안, 내년 매출 추정이 발표 전보다 ≤ −3% — 가이던스가 컨센서스보다 낮을 때 추정치가 따라 내려가는 것으로 잼
           (yf_est revenue_estimate +1y avg, 발표 전 값은 장부 wealth/ports/est_snap.json — ports_watch가 날마다 적어 둠)
  trend    200일선 아래 20거래일 연속 + SPY 대비 63거래일 −15%p — stock/data/px 조정 종가
  rate     단기 금리(연방기금 실효 fred:DFF, 없으면 SGOV 63일 연환산 수익) < 3%  — 현금 자리(SGOV 등)
  rate_up  단기 금리 63일 +0.75%p 넘게 급등                       — 단기 국채(SHY)
  dd       1년 고점 대비 낙폭 ≤ 기준(SHY −5% · SGOV −1%)        — 국채 ETF가 제 역할을 못 함

판단 파일 칸: picks[].holdings[] · model_ports[].holdings[] 에 `break_rule` = {v, rules[{kind, …, text}], line, why}.
`line`은 화면 종목 줄의 '빼는 조건' 한 줄. 칸이 비면 ports_watch P9는 default_rule()로 잰다(새 종목도 빠짐없이).

  python3 core/wealth/break_rules.py fill --ledger <seoks-ledger> [--file <판단 json>] [--dry]   # 빈 break_rule만 채움
  python3 core/wealth/break_rules.py check --ledger <seoks-ledger> --hub <허브>                  # 지금 깨진 조건 개수만
  python3 core/wealth/break_rules.py selftest
"""
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import perf as PF  # noqa: E402

EPS_REV = -5.0
GUIDE = -3.0
TREND_DAYS, TREND_REL = 20, -15.0
GUIDE_WINDOW = 7          # 실적 발표 뒤 며칠 안만 guide를 본다(달력 날짜)
CASH_ETF = {'SGOV', 'BIL', 'SHV'}
SHORT_BOND = {'SHY', 'VGSH', 'SCHO'}
ETF_KIND = ('ETF', '국채', '채권')


def _r(kind, text, **kw):
    return dict({'kind': kind, 'text': text}, **kw)


def default_rule(ticker, kind='', why=''):
    """종목 → break_rule. 기업 셋(eps_rev·guide·trend), 현금 ETF(rate·dd), 단기 국채(dd·rate_up), 그 밖 ETF(trend·dd)."""
    t = str(ticker or '').upper()
    if t in CASH_ETF:
        rules = [_r('rate', '단기 금리 3% 밑', lt=3.0), _r('dd', '1년 고점 대비 −1%', le=-1.0)]
    elif t in SHORT_BOND:
        rules = [_r('dd', '1년 고점 대비 −5%', le=-5.0), _r('rate_up', '단기 금리 63일 +0.75%p 급등', ge=0.75, win=63)]
    elif any(k in str(kind or '') for k in ETF_KIND) or t in {'QQQ', 'SPY', 'SMH', 'SOXX', 'XLE', 'XLV', 'XLP', 'RSP', 'SCHD', 'USMV', 'GLD', 'IAU', 'IEF', 'TLT', 'TIP'}:
        rules = [_r('trend', '200일선 밑 20일 + SPY 대비 63일 −15%p', ma=200, days=TREND_DAYS, rel63=TREND_REL),
                 _r('dd', '1년 고점 대비 −20%', le=-20.0)]
    else:
        rules = [_r('eps_rev', '내년 EPS 추정 60일 −5%', win=60, le=EPS_REV),
                 _r('guide', '실적 뒤 내년 매출 추정 −3%', le=GUIDE, days=GUIDE_WINDOW),
                 _r('trend', '200일선 밑 20일 + SPY 대비 63일 −15%p', ma=200, days=TREND_DAYS, rel63=TREND_REL)]
    return {'v': 1, 'rules': rules, 'line': ' · '.join(r['text'] for r in rules), 'why': str(why or ''), 'by': 'code:break_rules'}


# ---------------------------------------------------------------- 재기

def _yf(hub):
    y = B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    try:      # 야후가 빈 종목은 서버의 예비 추정치로(12/28)
        import yf_est
        rows = yf_est.with_private(dict(y.get('data') or {}))
    except ImportError:
        rows = y.get('data') or {}
    return over_now(hub, rows, str(y.get('at') or '')[:10])


def over_now(hub, Y, at):
    """추천 포트에 담은 종목은 아침 판단 직전에 받은 추정(ports/est_now.json)이 더 새것이면 그것으로 — 전 종목 수집은 11시쯤이라 아침에는 하루 묵음(12/25)."""
    n = B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'est_now.json'), {}) or {}
    new = str(n.get('at') or '')[:10]
    if not n.get('data') or new <= at:
        return Y, at
    return {**Y, **n['data']}, at if n.get('fail') else new


def eps_rev_pct(Y, t, win=60):
    tr = ((Y.get(t) or {}).get('eps_trend') or {}).get('+1y') or {}
    cur, old = tr.get('current'), tr.get(f'{win}daysAgo')
    try:
        return (float(cur) / float(old) - 1) * 100 if cur and old and float(old) > 0 else None
    except (TypeError, ValueError):
        return None


def rev_now(Y, t):
    v = (((Y.get(t) or {}).get('revenue_estimate') or {}).get('+1y') or {}).get('avg')
    try:
        return float(v) if v else None
    except (TypeError, ValueError):
        return None


def snap_update(snap, Y, day, keep=40):
    """장부 est_snap {티커: {날짜: 내년 매출 추정}} — 날마다 한 점, keep일 넘은 점은 버림."""
    cut = (dt.date.fromisoformat(day) - dt.timedelta(days=keep)).isoformat()
    for t in Y:
        v = rev_now(Y, t)
        if v:
            s = snap.setdefault(t, {})
            s[day] = v
    for t in list(snap):
        snap[t] = {d: v for d, v in snap[t].items() if d >= cut}
        if not snap[t]:
            snap.pop(t)
    return snap


def last_earn(hub, t, today):
    """오늘(미국 날짜) 이전 가장 최근 실적 발표일 — earnings_cal(지난 줄 포함)."""
    d = B.load(os.path.join(hub, 'core', 'data', 'earnings_cal.json'), {}) or {}
    cols = d.get('cols') or ['date', 'symbol']
    ix = {c: i for i, c in enumerate(cols)}
    best = None
    for r in d.get('rows') or []:
        try:
            if r[ix['symbol']] == t and r[ix['date']] <= today and (best is None or r[ix['date']] > best):
                best = r[ix['date']]
        except (IndexError, KeyError, TypeError):
            continue
    return best


def guide_pct(snap, Y, t, earn_day, today, days=GUIDE_WINDOW):
    if not earn_day:
        return None
    if (dt.date.fromisoformat(today) - dt.date.fromisoformat(earn_day)).days > days:
        return None
    pre = [d for d in (snap.get(t) or {}) if d < earn_day]
    now = rev_now(Y, t)
    if not pre or not now:
        return None
    v0 = snap[t][max(pre)]
    return (now / v0 - 1) * 100 if v0 else None


def trend_stat(ser, spy, ma=200, days=TREND_DAYS):
    """(200일선 밑 연속 거래일 수, SPY 대비 63일 %p)."""
    ks = sorted(ser)
    if len(ks) < ma + 1:
        return None, None
    c = [ser[k] for k in ks]
    run = 0
    for i in range(len(c) - 1, ma - 2, -1):
        m = sum(c[i - ma + 1:i + 1]) / ma
        if c[i] < m:
            run += 1
            if run > days + 5:
                break
        else:
            break
    rel = None
    if len(ks) > 63:
        k0, k1 = ks[-64], ks[-1]
        if k0 in spy and k1 in spy:
            rel = ((c[-1] / c[-64]) - (spy[k1] / spy[k0])) * 100
    return run, rel


def dd_1y(ser):
    ks = sorted(ser)[-252:]
    if len(ks) < 2:
        return None
    hi = max(ser[k] for k in ks)
    return (ser[ks[-1]] / hi - 1) * 100


def short_rate(hub):
    """(지금 단기 금리 %, 63일 전 %) — fred:DFF(서버 장부) 먼저, 없으면 SGOV 63일 연환산 조정 수익."""
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import ledger as LG  # noqa: E402
        rows = (LG.get_series(['fred:DFF']).get('fred:DFF') or [])
        rows = [r for r in rows if isinstance(r.get('value'), float)]
        if len(rows) > 70:
            return rows[-1]['value'], rows[-64]['value']
    except Exception:  # noqa: BLE001
        pass
    s = PF._px_series(hub, 'SGOV') or {}
    ks = sorted(s)
    if len(ks) > 127:
        now = ((s[ks[-1]] / s[ks[-64]]) ** (252 / 63) - 1) * 100
        old = ((s[ks[-64]] / s[ks[-127]]) ** (252 / 63) - 1) * 100
        return now, old
    return None, None


class Ctx:
    """한 번 읽은 자료를 여러 종목에 나눠 씀."""

    def __init__(self, hub, snap=None, today=None):
        self.hub = hub
        self.Y, self.yat = _yf(hub)
        self.snap = snap or {}
        self._px = {}
        self.spy = self.px('SPY')
        self.today = today or (max(self.spy) if self.spy else dt.date.today().isoformat())
        self._rate = None

    def px(self, t):
        if t not in self._px:
            self._px[t] = PF._px_series(self.hub, t) or {}
        return self._px[t]

    def last_earn(self, t):
        return last_earn(self.hub, t, self.today)

    def rate(self):
        if self._rate is None:
            self._rate = short_rate(self.hub)
        return self._rate


def evaluate(rule, t, C):
    """break_rule → [{kind, hit, val, text}] — 값을 못 재면 hit False·val None."""
    out = []
    for r in (rule or {}).get('rules') or []:
        k, hit, val = r.get('kind'), False, None
        if k == 'eps_rev':
            val = eps_rev_pct(C.Y, t, int(r.get('win') or 60))
            hit = val is not None and val <= float(r.get('le', EPS_REV))
        elif k == 'guide':
            val = guide_pct(C.snap, C.Y, t, C.last_earn(t), C.today, int(r.get('days') or GUIDE_WINDOW))
            hit = val is not None and val <= float(r.get('le', GUIDE))
        elif k == 'trend':
            run, rel = trend_stat(C.px(t), C.spy, int(r.get('ma') or 200))
            val = None if run is None else {'below_days': run, 'rel63': None if rel is None else round(rel, 1)}
            hit = run is not None and rel is not None and run >= int(r.get('days') or TREND_DAYS) and rel <= float(r.get('rel63', TREND_REL))
        elif k == 'rate':
            now, _ = C.rate()
            val = None if now is None else round(now, 2)
            hit = now is not None and now < float(r.get('lt', 3.0))
        elif k == 'rate_up':
            now, old = C.rate()
            val = None if now is None or old is None else round(now - old, 2)
            hit = val is not None and val >= float(r.get('ge', 0.75))
        elif k == 'dd':
            val = dd_1y(C.px(t))
            hit = val is not None and val <= float(r.get('le', -5))
        out.append({'kind': k, 'hit': bool(hit), 'val': round(val, 2) if isinstance(val, float) else val, 'text': r.get('text', k)})
    return out


def say(res):
    """깨진 조건 → 한 줄."""
    parts = []
    for x in res:
        if not x['hit']:
            continue
        v = x['val']
        if isinstance(v, dict):
            v = f"200일선 밑 {v.get('below_days')}일·SPY 대비 {v.get('rel63')}%p"
        elif isinstance(v, float):
            v = f'{v:+.1f}' + ('%' if x['kind'] not in ('rate_up',) else '%p')
        parts.append(f"{x['text']} 닿음({v})")
    return ' · '.join(parts)


# ---------------------------------------------------------------- 채우기

def fill_doc(j):
    """판단 dict 안 picks[].holdings·model_ports[].holdings에 빈 break_rule만 채움 → 채운 개수."""
    n = 0
    why_of = {}
    for p in j.get('picks') or []:
        pw = str(p.get('break') or '')
        for h in p.get('holdings') or []:
            if not isinstance(h, dict) or not h.get('ticker'):
                continue
            if not h.get('break_rule'):
                h['break_rule'] = default_rule(h['ticker'], h.get('kind', ''), pw)
                n += 1
            why_of[(p.get('direction') or p.get('title'), h['ticker'])] = h['break_rule']
    for m in j.get('model_ports') or []:
        for h in m.get('holdings') or []:
            if not isinstance(h, dict) or not h.get('ticker') or h.get('break_rule'):
                continue
            h['break_rule'] = why_of.get((m.get('direction'), h['ticker'])) or default_rule(h['ticker'], h.get('kind', ''), m.get('break') or '')
            n += 1
    return n


def latest(L):
    fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json')))
    return fs[-1] if fs else None


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def selftest():
    r = default_rule('NVDA', '기업', '가이던스 하향')
    assert [x['kind'] for x in r['rules']] == ['eps_rev', 'guide', 'trend'] and r['why'] == '가이던스 하향'
    assert [x['kind'] for x in default_rule('SGOV', 'ETF')['rules']] == ['rate', 'dd']
    assert [x['kind'] for x in default_rule('SHY', 'ETF')['rules']] == ['dd', 'rate_up']
    j = {'picks': [{'direction': '공격', 'break': 'x', 'holdings': [{'ticker': 'AAA', 'kind': '기업'}, {'ticker': 'SGOV', 'kind': 'ETF', 'break_rule': {'v': 1, 'rules': []}}]}],
         'model_ports': [{'direction': '공격', 'holdings': [{'ticker': 'AAA'}, {'ticker': 'SGOV'}]}]}
    assert fill_doc(j) == 3 and j['model_ports'][0]['holdings'][0]['break_rule']['why'] == 'x'
    assert fill_doc(j) == 0
    # 가짜 자료로 재기
    days = [(dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(260)]

    class FC(Ctx):
        def __init__(self):
            self.hub, self.snap, self._rate = '/nope', {}, (2.5, 4.0)
            self.Y = {'AAA': {'eps_trend': {'+1y': {'current': 9.0, '60daysAgo': 10.0}}, 'revenue_estimate': {'+1y': {'avg': 95.0}}}}
            self.spy = {d: 100 + i * 0.1 for i, d in enumerate(days)}
            self._px = {'AAA': {d: (200 - i * 0.5) for i, d in enumerate(days)}, 'SGOV': {d: 100.0 for d in days}, 'SPY': self.spy}
            self.today = days[-1]
            self.snap = {'AAA': {days[-5]: 100.0}}

        def last_earn(self, t):
            return days[-3]
    C = FC()
    res = evaluate(default_rule('AAA', '기업'), 'AAA', C)
    hit = {x['kind']: x['hit'] for x in res}
    assert hit == {'eps_rev': True, 'guide': True, 'trend': True}, res
    assert '닿음' in say(res)
    res = evaluate(default_rule('SGOV', 'ETF'), 'SGOV', C)
    assert [x['hit'] for x in res] == [True, False], res
    C.Y['AAA']['eps_trend']['+1y']['current'] = 10.2
    res = evaluate({'rules': [default_rule('AAA')['rules'][0]]}, 'AAA', C)
    assert res[0]['hit'] is False
    s = snap_update({}, {'AAA': {'revenue_estimate': {'+1y': {'avg': 1.0}}}}, '2026-12-16')
    assert s == {'AAA': {'2026-12-16': 1.0}}
    print('selftest ok')


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'selftest':
        selftest(); return 0
    if cmd == 'fill':
        f = arg('--file') or latest(arg('--ledger', '.'))
        if not f:
            print('판단 없음'); return 0
        j = B.load(f, {}) or {}
        n = fill_doc(j)
        if n and '--dry' not in sys.argv:
            B.write(f, j, mode=0o644)
        print('break_rule 채움', n, '(시험)' if '--dry' in sys.argv else '')
        return 0
    if cmd == 'check':
        L = arg('--ledger', '.')
        hub = arg('--hub', os.path.abspath(os.path.join(HERE, '..', '..')))
        f = latest(L)
        j = B.load(f, {}) or {} if f else {}
        C = Ctx(hub, B.load(os.path.join(L, 'wealth', 'ports', 'est_snap.json'), {}) or {})
        n = m = 0
        for p in j.get('model_ports') or []:
            for h in p.get('holdings') or []:
                res = evaluate(h.get('break_rule') or default_rule(h.get('ticker'), h.get('kind', '')), h.get('ticker'), C)
                k = sum(1 for x in res if x['hit'])
                n += 1
                m += 1 if k else 0
        print('종목', n, '· 조건 깨짐', m)
        return 0
    print(__doc__); return 2


if __name__ == '__main__':
    sys.exit(main())
