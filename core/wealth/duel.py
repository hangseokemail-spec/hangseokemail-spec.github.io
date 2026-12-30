#!/usr/bin/env python3
"""추천 포트와 내 계좌 수익률 비교 자료(석스님 12/23 "추천포트와 내 계좌랑 수익률 비교 … 선택해서 … 계좌별 선택, 모아보기").

  python3 core/wealth/duel.py run --ledger <seoks-ledger> [--hub <허브>] [--no-fetch] [--out <파일>]

쓰는 곳은 비공개 장부 wealth/score/duel.json 하나. 거울(book.py _perf)이 화면 wealth/duel.js로 넘긴다. 출력에 종목·비중·금액을 찍지 않는다.

견주는 규칙 — 석스님이 추천을 따를지 정하는 근거라 추천 쪽에 유리한 셈을 하지 않는다.
- 시계 하나: 한국 거래일 15:30. 국내 종목은 그날 종가, 미국 종목·추천 포트·지수는 그 시각까지 끝난 마지막 미국장 종가. 환율도 그 미국장 날짜 종가.
  (국내에 상장된 미국 ETF는 전날 밤 미국장을 다음 날 따라간다. 날짜 이름만 맞추면 하루 어긋난다.)
- 통화 하나: 전부 원화.
- 추천 포트: 판단에 적힌 공개 시각(at) 뒤 처음 끝나는 미국장 종가에 산다. fill_at(이미 지난 종가로 산 셈 치기)은 쓰지 않는다.
  그래서 처음 판의 시작이 ports/track.json(12/10)보다 하루 늦다. 갈아타기·분기 되돌리기는 ports_track.simulate 그대로.
- 내 계좌: 날마다 (들고 있던 것의 값 변화) ÷ (들고 있던 값). 넣고 뺀 돈과 계좌 사이 이체는 값 변화가 아니라 수익에 안 잡힌다.
  산 날은 평균단가 변화로 산 가격을 되짚어 그 가격부터 센다. 판 가격은 평균단가에 안 남으므로 장부 wealth/db/fills.jsonl에 있으면 그 값,
  없으면 마지막 장 종가로 두고 그 사이 고가·저가로 벌어질 수 있는 폭(lo·hi)을 함께 낸다.
- 비용: 사고판 금액의 COST를 양쪽 똑같이 뺀다(추천 포트는 처음 사는 값까지). 세금은 양쪽 모두 셈에 넣지 않는다. 캡처에 없는 현금은 안 들어간다.
fills.jsonl 한 줄: {"account":"a1","ticker":"XXX","side":"sell","qty":10,"price":123.4,"capture":"<그 매매를 담은 changes.jsonl 줄의 ts>"}
"""
import argparse, datetime as dt, glob, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import wbase as B  # noqa: E402
import perf as PF  # noqa: E402
import ports_track as PT  # noqa: E402
import prices as PR  # noqa: E402

COST = 0.001
ENOUGH = 63   # 추천을 따를지 판단하는 데 필요한 거래일(화면 wealth/duel.js의 ENOUGH와 같게)
BENCH = (('SPY', 'S&P500'), ('QQQ', '나스닥100'))
ID = {'공격': 'atk', '방어': 'def', '노후': 'ret', '올라운드': 'all'}
EPS = 1e-9


def ts_of(s):
    t = dt.datetime.fromisoformat(str(s))
    return t if t.tzinfo else t.replace(tzinfo=B.KST)


KR6 = re.compile(r'[0-9][0-9A-Z]{5}')


def is_kr(t):
    return t[:1].isdigit()


# ───────────── 시세 ─────────────
def load_bars(hub, tickers, since, fetch=True):
    """{티커: {날짜: {c 종가, a 배당 재투자 종가, lo, hi, o}}} — 공동 풀 먼저, 없는 날은 허브 stock/data/px로 이어 붙임."""
    out = {}
    # 공동 풀은 국내 종목을 .KS·.KQ로 적는다. 여섯 자리 그대로 물으면 늘 비어 stock/data/px로만 갔고, 그 파일이 멈추자 연금·ISA 계좌가 12/24에서 멈췄다(12/30)
    def ask(end, only):
        if not only:
            return {}
        res = PR.get_daily(sorted(t + end for t in only), since=since, app='wealth-duel', allow_fetch=fetch)
        return {t: res[t + end] for t in only if res.get(t + end)}
    kr = {t for t in tickers if KR6.fullmatch(t)}
    got = {**ask('', set(tickers) - kr), **ask('.KS', kr)}
    got.update(ask('.KQ', kr - set(got)))
    for t in tickers:
        s = {}
        for b in got.get(t) or []:
            if b.get('close'):
                c = b['close']
                s[b['date']] = {'c': c, 'a': b.get('adjclose') or c, 'lo': b.get('low') or c, 'hi': b.get('high') or c, 'o': b.get('open') or c}
        if not s:
            raw, adj = _px_raw(hub, t), PF._px_series(hub, t)
            k = raw[max(raw)] / adj[max(adj)] if raw and adj else 1   # 허브 지수는 상장일부터 불어난 값이라 마지막 종가에 맞춤
            ds = sorted(d for d in raw if d >= since and d in adj)
            m = max((abs(raw[b] / raw[a] - 1) for a, b in zip(ds, ds[1:])), default=0.05)   # 고가·저가가 없는 원천: 요즘 가장 크게 움직인 하루만큼 넉넉히
            s = {d: {'c': raw[d], 'a': adj[d] * k, 'lo': raw[d] * (1 - m), 'hi': raw[d] * (1 + m), 'o': raw[d]} for d in ds}
        if s:
            out[t] = s
    return out


def _px_raw(hub, t):
    o = B.load(os.path.join(hub, 'stock', 'data', 'px', f'{t}.json'))
    if not isinstance(o, dict) or not o.get('c'):
        return {}
    s = str(o['d0']).replace('-', '')
    d = dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    days = [d]
    for x in o.get('dd') or []:
        d += dt.timedelta(days=int(x))
        days.append(d)
    return {a.isoformat(): float(c) for a, c in zip(days, o['c'])}


# ───────────── 시계 ─────────────
def clock(d0, now):
    """d0부터 지금까지 [(한국 거래일, 그날 15:30까지 끝난 마지막 미국 거래일, 국내 종가가 굳었나)]."""
    closed = PR.calendar().get('kr', {}).get('closed', {})
    out, d = [], dt.date.fromisoformat(d0)
    last_us = PR.last_us_session(now)
    while d <= now.date():
        if d.weekday() < 5 and d.isoformat() not in closed:
            at = dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=B.KST)
            u = d
            while not PR.us_open(u) or PR.us_close_kst(u) > at:
                u -= dt.timedelta(days=1)
            if u <= last_us:
                out.append((d.isoformat(), u.isoformat(), now >= at + dt.timedelta(minutes=30)))
        d += dt.timedelta(days=1)
    return out


# ───────────── 계좌 ─────────────
def ahead(last, n):
    """마지막 칸 다음에 열리는 한국 거래일 n개 — 화면이 기록이 다 쌓이는 날을 이 표에서 고른다."""
    closed, out, d = PR.calendar().get('kr', {}).get('closed', {}), [], dt.date.fromisoformat(last)
    while len(out) < n:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d.isoformat() not in closed:
            out.append(d.isoformat())
    return out


def active_changes(changes):
    """되돌린 두 줄은 보유 이력과 매매에서 함께 뺀다."""
    undone = {(c.get('account'), c['undo_of']) for c in changes if c.get('undo_of')}
    return [c for c in changes if not c.get('undo_of') and (c.get('account'), c.get('eid')) not in undone]


def load_books(L):
    """→ {계좌: {'first': (시각, {티커: 수량}), 'steps': [(시각, 앞 확인 시각, {티커: (전, 후)}, 줄 ts)]}}, 맞지 않는 계좌 목록.
    첫 장부(db/daily 첫 장)에서 changes.jsonl을 차례로 더해 지금 holdings.json과 같아야 쓴다.
    모두 판 줄(지문이 빈 줄)도 늘 읽는다 — 건너뛰면 다 팔았다가 다시 산 계좌가 '기록 안 맞음'으로 영영 빠지고,
    옮긴 돈의 손익도 반쪽만 남는다(12/30)."""
    ids = [a['id'] for a in (B.load(os.path.join(L, 'wealth', 'db', 'accounts.json'), {}) or {}).get('accounts') or []]
    snaps = PF.snapshots(L)
    if not snaps:
        return {}, ids
    day0, s0 = snaps[0]
    t0 = dt.datetime.fromisoformat(day0 + 'T09:00').replace(tzinfo=B.KST)
    ch = active_changes(B.read_jsonl(os.path.join(L, 'wealth', 'db', 'changes.jsonl')))
    ch = [c for c in ch if c.get('fp_after') is not None]
    now_h = {k: {t: float(r.get('qty') or 0) for t, r in v.items()} for k, v in B.holdings(L).items()}
    out, bad = {}, []
    for a in ids:
        q = dict((s0.get(a) or {}).get('rows') or {})
        b = {'first': (t0, dict(q)), 'steps': []}
        seen, ok = t0, True
        for c in sorted((c for c in ch if c.get('account') == a), key=lambda c: ts_of(c['ts'])):
            t = ts_of(c['ts'])
            mv = {}
            for x in c.get('diff') or []:
                old, new = float(x['before']), float(x['after'])
                ok = ok and abs(q.get(x['ticker'], 0) - old) < EPS
                mv[x['ticker']] = (old, new)
                q[x['ticker']] = new
            if mv:
                b['steps'].append((t, seen, mv, str(c['ts'])))
            seen = max(seen, t)
        q = {k: v for k, v in q.items() if v > 0}
        if ok and q == {k: v for k, v in now_h.get(a, {}).items() if v > 0}:
            out[a] = b
        else:
            bad.append(a)
    return out, bad


def load_avgs(L):
    """{계좌: [(장부 만든 시각, {티커: (수량, 평균단가)})]} — 산 가격을 되짚는 데만."""
    out = {}
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'db', 'daily', '*.json'))):
        j = B.load(p, {}) or {}
        for a, v in ((j.get('book') or j).get('accounts') or {}).items():
            out.setdefault(a, []).append({h['ticker']: (float(h.get('qty') or 0), float(h.get('avg') or 0)) for h in v.get('holdings') or v.get('rows') or [] if h.get('ticker')})
    h = B.load(os.path.join(L, 'wealth', 'db', 'holdings.json'), {}) or {}
    for a, v in (h.get('accounts') or {}).items():
        out.setdefault(a, []).append({x['ticker']: (float(x.get('qty') or 0), float(x.get('avg') or 0)) for x in v.get('holdings') or []})
    return out


def buy_price(avgs, t, old, new):
    """수량이 old → new로 는 자리의 앞뒤 평균단가로 산 가격 하나. 같은 수량 변화가 여러 번이고 값이 서로 다르면 어느 것인지 몰라 None."""
    prev, got = None, set()
    for s in avgs:
        q, a = s.get(t, (0.0, 0.0))
        if q == new and prev and prev[0] == old and a > 0:
            got.add(round((new * a - old * prev[1]) / (new - old), 6))
        prev = (q, a)
    return got.pop() if len(got) == 1 else None


def window(bars, t, seen, ts):
    """앞 확인(seen)과 이번 확인(ts) 사이에 거래될 수 있던 가격 → (어림 가격, 가장 낮은, 가장 높은). 장 밖이면 다음 장 시가까지."""
    s, kr = bars.get(t) or {}, is_kr(t)
    lo, hi, mid, nxt = [], [], None, None
    for d in sorted(s):
        x = dt.date.fromisoformat(d)
        end = dt.datetime(x.year, x.month, x.day, 15, 30, tzinfo=B.KST) if kr else PR.us_close_kst(x)
        start = end - dt.timedelta(hours=6.5)
        if end <= seen:
            continue
        if start <= ts:
            lo.append(s[d]['lo']); hi.append(s[d]['hi']); mid = s[d]['c']
            nxt = end < ts
        else:
            if (nxt or mid is None) and not kr:
                lo.append(s[d]['o']); hi.append(s[d]['o'])
                mid = s[d]['o'] if mid is None else mid
            break
    return (mid, min(lo), max(hi)) if lo else None


def account_rows(book, avgs, fills, bars, clk, fxs, raw=False):
    """계좌 하나 → {base 들고 있던 값, flow 그날 산 돈 − 판 돈, pnl 번 돈, lo·hi 폭}(원화, clk[1:]와 같은 칸), 판 가격을 모르는 매매 목록. 시세가 빠진 첫 칸에서 끊는다.
    raw: 들고 있던 값을 실제 종가로 세고 번 돈만 배당을 다시 넣은 비율로 센다(현금과 함께 셀 때 비중이 어긋나지 않게 — acct.py가 씀)."""
    q = dict(book['first'][1])
    steps = list(book['steps'])

    def apply_until(t):
        done = []
        while steps and steps[0][0] <= t:
            done.append(steps.pop(0))
        return done

    at = [dt.datetime.fromisoformat(k + 'T15:30').replace(tzinfo=B.KST) for k, _, _ in clk]
    for st in apply_until(at[0]):
        q.update({t: n for t, (_, n) in st[2].items()})
    out, unknown, by = {'base': [], 'flow': [], 'pnl': [], 'lo': [], 'hi': [], 'edge': [], 'usd': [], 'blind': []}, [], {}   # blind = 산 값도 가격 범위도 모르는 매매가 있는 칸 · edge = 실제로 사고판 값과 그날 종가의 차이(값을 아는 매매만) · usd = 달러로 산 돈 − 판 돈

    def val(t, i, f='a'):
        k, u, settled = clk[i]
        if is_kr(t) and not settled:
            return None
        d = k if is_kr(t) else u
        b = (bars.get(t) or {}).get(d)
        return b and b[f] * (1 if is_kr(t) else fxs[u])

    for i in range(1, len(clk)):
        q0, moves = dict(q), apply_until(at[i])
        need = [t for t, n in q0.items() if n > 0] + [t for m in moves for t in m[2]]
        if any(val(t, i) is None or val(t, i - 1) is None for t in need):
            break
        start = {t: n * val(t, i - 1, 'c' if raw else 'a') for t, n in q0.items() if n > 0}
        base = sum(start.values())
        got = {t: x * (val(t, i) / val(t, i - 1) - 1) for t, x in start.items()}
        lo = hi = flow = edge = usd = 0.0
        blind = False
        for ts, seen, mv, key in moves:
            for t, (old, new) in mv.items():
                k = 1 if is_kr(t) else fxs[clk[i][1]]
                dq, end = new - old, val(t, i, 'c')
                w = window(bars, t, seen, ts)
                p, known = None, False
                f = next((f for f in fills if f.get('account') == book['id'] and f.get('ticker') == t and f.get('capture') == key), None)
                if f:
                    p, known = float(f['price']), True
                elif dq > 0:
                    p = buy_price(avgs, t, old, new)
                    known = bool(p and w and w[1] * 0.98 <= p <= w[2] * 1.02)
                if not known:
                    p = w[0] if w else end / k
                    blind |= not w
                    if w:
                        a, b = sorted((dq * (w[0] - w[1]) * k, dq * (w[0] - w[2]) * k))
                        lo += a
                        hi += b
                    unknown.append({'account': book['id'], 'ticker': t, 'side': 'sell' if dq < 0 else 'buy', 'qty': abs(dq), 'from': seen.isoformat()[:10], 'to': ts.isoformat()[:10], 'capture': key})
                got[t] = got.get(t, 0) + dq * (end - p * k)
                edge += dq * (end - p * k) if known else 0
                got['비용'] = got.get('비용', 0) - abs(dq) * p * k * COST
                flow += dq * p * k
                usd += 0 if is_kr(t) else dq * p
                q[t] = new
        out['base'].append(round(base))
        out['flow'].append(round(flow))
        out['edge'].append(round(edge))
        out['usd'].append(round(usd, 2))
        out['blind'].append(blind)
        out['pnl'].append(round(sum(got.values())))
        for t, x in got.items():
            by.setdefault(t, {})[i - 1] = round(x)
        out['lo'].append(round(lo))
        out['hi'].append(round(hi))
    out['by'] = {t: [m.get(i, 0) for i in range(len(out['pnl']))] for t, m in by.items()}
    return out, unknown


# ───────────── 추천 포트 ─────────────
def port_events(L, us_days):
    """ports_track.events와 같되 체결은 공개 시각(at) 기준 — 같은 구성이 이어지면 한 번만."""
    ev = {p: [] for p in PT.PORTS}
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json'))):
        j = B.load(f, {}) or {}
        at = PF._at_of(j, f)
        for m in j.get('model_ports') or []:
            p, w = m.get('direction'), PF._norm_w({h.get('ticker'): h.get('weight') for h in m.get('holdings') or []})
            d = PF.trade_day(at, us_days) if p in ev and w else None
            if not d or (ev[p] and ev[p][-1][1] == w):
                continue
            if ev[p] and d <= ev[p][-1][0]:
                if len(ev[p]) > 1 and ev[p][-2][1] == w:      # 종가를 받기 전에 되돌린 변경은 없던 일
                    ev[p].pop()
                else:
                    ev[p][-1] = (ev[p][-1][0], w, os.path.basename(f))
            else:
                ev[p].append((d, w, os.path.basename(f)))
    return ev


def changes(L, hub, now=None, days=14):
    """요즘 바뀐 추천, 새것 먼저 — [{port, id, from 판단 파일, at 정한 시각, d 새 구성으로 갈아타는 미국 거래일, close 그 마감(KST), day 그 종가가 들어가는 칸,
    moves[{t, a 전 %, b 후 %, why}], now{바뀐 뒤 전체 %}, why, check 다른 의견, check_at 그 글을 더한 날}]. 시세를 쓰지 않아 거울(book.py)이 판단 파일을 받자마자 부른다.
    「추천」 탭의 새 소식(wealth/duel.js chgStrip)도 이 모양을 읽는다. 쉬운 글은 허브 core/wealth/ports/words.json의 say["<포트>|<판단 파일 이름>"]."""
    now = now or B.now()
    d0 = now.date() - dt.timedelta(days=60)
    us = [d.isoformat() for d in (d0 + dt.timedelta(days=i) for i in range(75)) if PR.us_open(d)]
    closed = PR.calendar().get('kr', {}).get('closed', {})
    say = (B.load(os.path.join(hub, 'core', 'wealth', 'ports', 'words.json'), {}) or {}).get('say') or {}
    out = []
    for p, es in port_events(L, us).items():
        for (_, w0, _), (d, w1, f) in zip(es, es[1:]):
            j = B.load(os.path.join(L, 'wealth', 'judgments', 'all', f), {}) or {}
            at = ts_of(PF._at_of(j, f))
            if now - at > dt.timedelta(days=days):
                continue
            c = next((c for c in reversed(j.get('port_changes') or []) if c.get('port') == p), {})
            w = say.get(f'{p}|{f[:-5]}') or {}
            why = {x.get('ticker'): x.get('why') for x in (c.get('out') or []) + (c.get('in') or [])} | {t: x for t, x in (w.get('moves') or {}).items() if x}
            end = PR.us_close_kst(dt.date.fromisoformat(d))
            k = end.date()
            while k.weekday() > 4 or k.isoformat() in closed or dt.datetime(k.year, k.month, k.day, 15, 30, tzinfo=B.KST) < end:
                k += dt.timedelta(days=1)
            pct = lambda m, t: round(m.get(t, 0) * 100, 1)
            mv = [{'t': t, 'a': pct(w0, t), 'b': pct(w1, t), 'why': why.get(t) or ''} for t in {**w0, **w1} if pct(w0, t) != pct(w1, t)]
            out.append({'port': p, 'id': ID[p], 'from': f, 'at': at.isoformat(timespec='minutes'), 'd': d, 'close': end.isoformat(timespec='minutes'), 'day': k.isoformat(),
                        'moves': sorted(mv, key=lambda m: m['a'] - m['b']), 'now': {t: pct(w1, t) for t in sorted(w1, key=lambda t: -w1[t])},
                        'why': w.get('why') or c.get('summary') or '', **{k: w[k] for k in ('check', 'check_at') if w.get(k)}})
    return sorted(out, key=lambda x: x['at'], reverse=True)


def path(evs, px, rows, reb):
    """simulate와 같은 길을 종목별로 → {날짜: {'w': 그날 종가 뒤 종목별 비중, 'g': 그날 종목별 번 몫(전날 포트 값 = 1), 'tv': 사고판 금액 몫}}."""
    out, hold, k, prev = {}, {}, 0, None
    back = {r['d'] for r in reb}
    for d, _ in rows:
        g = {}
        if hold:
            for t, w in hold.items():
                p0, p1 = PT.base_px(px[t], prev), px[t].get(d)
                g[t] = w * (p1 / p0 - 1) if p0 and p1 else 0.0
            s = 1 + sum(g.values())
            hold = {t: (w + g[t]) / s for t, w in hold.items()}
        tv = 0.0
        new = dict(evs[k][1]) if k < len(evs) and evs[k][0] == d else dict(evs[k - 1][1]) if d in back else None
        if new is not None:
            k += k < len(evs) and evs[k][0] == d
            tv = sum(abs(new.get(t, 0) - hold.get(t, 0)) for t in set(new) | set(hold))
            hold = new
        out[d], prev = {'w': hold, 'g': g, 'tv': tv}, d
    return out


def port_on_clock(evs, bars, us_days, clk, fxs):
    """추천 포트 하나 → {i0, v(원화 지수, 처음 = 100), by{종목: 칸마다 번 몫}, chg[바뀐 날]}. 시세 빠진 종목이 있으면 None."""
    px = {t: {d: b['a'] for d, b in (bars.get(t) or {}).items()} for _, w, _ in evs for t in w}
    cut = next((i for i, (d, w, _) in enumerate(evs) if any(d not in px[t] for t in w)), None)
    last = evs[cut][0] if cut is not None else None      # 갈아탄 날 시세가 아직 없으면 그 앞날까지만
    evs = evs[:cut] if cut is not None else evs
    if not evs:
        return None
    us_days = [d for d in us_days if last is None or d < last]
    reb = []
    rows = PT.simulate(evs, px, us_days, reb)
    P, nav = path(evs, px, rows, reb), dict(rows)
    i0 = next((i for i, c in enumerate(clk) if c[1] >= evs[0][0]), None)
    if i0 is None or clk[i0][1] != evs[0][0]:
        return None
    days = [d for d, _ in rows]
    c, v, by = 1.0, [100.0], {}
    for i in range(i0 + 1, len(clk)):
        u0, u1 = clk[i - 1][1], clk[i][1]
        if u1 not in nav:
            break
        step = [d for d in days if u0 < d <= u1]
        if any(d not in px[t] for a, d in zip([u0] + step, step) for t in P[a]['w']):   # 빈 시세를 0%로 메우지 않고 계좌처럼 거기서 끊는다
            break
        fx = fxs[u1] / fxs[u0]
        grown, got, cost = 1.0, {}, COST * P[u0]['tv'] if i == i0 + 1 else 0.0   # 처음 사는 비용은 첫 칸에서 뺀다
        for d in step:
            for t, x in P[d]['g'].items():
                got[t] = got.get(t, 0) + grown * x
            grown *= 1 + sum(P[d]['g'].values())
            cost += COST * P[d]['tv']
        for t, w in P[u0]['w'].items():
            got[t] = got.get(t, 0) * fx + w * (fx - 1)
        for t in got:
            if t not in P[u0]['w']:
                got[t] *= fx
        r = grown * fx * (1 - cost)
        got['비용'] = r - grown * fx
        c *= r
        v.append(round(c * 100, 4))
        for t, x in got.items():
            by.setdefault(t, {})[i - i0 - 1] = round(x, 6)
    assert abs(math.prod(1 + sum(m.get(i, 0) for m in by.values()) for i in range(len(v) - 1)) * 100 - v[-1]) < 0.05   # 종목 몫과 전체가 맞물리는지
    u2k = {}
    for k, u, _ in clk:
        u2k.setdefault(u, k)
    at = lambda d: next((u2k[u] for u in sorted(u2k) if u >= d), d)
    return {'i0': i0, 'v': v, 'by': {t: [m.get(i, 0) for i in range(len(v) - 1)] for t, m in by.items()},
            'chg': [at(e[0]) for e in evs[1:]] + [at(r['d']) for r in reb]}


# ───────────── 만들기 ─────────────
def build(L, hub, now=None, fetch=True, bars=None):
    now = now or B.now()
    books, bad = load_books(L)
    for a, b in books.items():
        b['id'] = a
    first = min((b['first'][0] for b in books.values()), default=now - dt.timedelta(days=30))
    since = (first.date() - dt.timedelta(days=15)).isoformat()
    names = {t for b in books.values() for t in b['first'][1]} | {t for b in books.values() for s in b['steps'] for t in s[2]}
    far = [f'{(first.date() + dt.timedelta(days=i)).isoformat()}' for i in range(0, (now.date() - first.date()).days + 1)]
    ev = port_events(L, [d for d in far if PR.us_open(dt.date.fromisoformat(d)) and dt.date.fromisoformat(d) <= PR.last_us_session(now)])
    names |= {t for es in ev.values() for _, w, _ in es for t in w} | {b for b, _ in BENCH}
    bars = bars if bars is not None else load_bars(hub, names | {'KRW=X'}, since, fetch)
    starts = [es[0][0] for es in ev.values() if es]
    if not starts:
        return None
    clk = [c for c in clock(min(starts), now) if c[1] >= min(starts)]
    fx = {d: b['c'] for d, b in (bars.get('KRW=X') or {}).items()}
    fxs = {}
    for _, u, _ in clk:
        k = max((d for d in fx if d <= u), default=None)
        if not k or (dt.date.fromisoformat(u) - dt.date.fromisoformat(k)).days > 4:
            break
        fxs[u] = fx[k]
    clk = [c for c in clk if c[1] in fxs]
    if len(clk) < 2:
        return None
    fills = B.read_jsonl(os.path.join(L, 'wealth', 'db', 'fills.jsonl'))
    avgs = load_avgs(L)
    acc, ask = [], []
    for a, b in books.items():
        r, un = account_rows(b, avgs.get(a) or [], fills, bars, clk, fxs)
        ask += un
        r.pop('edge'), r.pop('usd'), r.pop('blind')      # 계좌별 추천(acct.py)만 씀
        acc.append({'id': a, **r})
    us_days = sorted(d for d in bars.get('SPY') or {} if min(starts) <= d <= clk[-1][1])

    def on_clock(series):
        s = dict(series)
        v = [s[u] * fxs[u] if u in s else None for _, u, _ in clk]
        i0 = next((i for i, x in enumerate(v) if x is not None), None)
        if i0 is None:
            return None
        v = v[i0:]
        v = v[:next((i for i, x in enumerate(v) if x is None), len(v))]
        return {'i0': i0, 'v': [round(x / v[0] * 100, 4) for x in v]}
    ports = [{'id': ID[p], 'name': p, **s} for p, es in ev.items() for s in [port_on_clock(es, bars, us_days, clk, fxs)] if s]
    bench = [{'id': b, 'name': n, **s} for b, n in BENCH for s in [on_clock({d: x['a'] for d, x in (bars.get(b) or {}).items()})] if s]
    return {'v': 1, 'made': B.stamp(now), 'days': [k for k, _, _ in clk], 'ahead': ahead(clk[-1][0], ENOUGH), 'acc': acc, 'ports': ports, 'bench': bench,
            'ask': ask, 'bad': bad, 'cost': COST}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--no-fetch', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()
    d = build(os.path.realpath(a.ledger), os.path.realpath(a.hub), fetch=not a.no_fetch)
    if not d:
        print('수익률 비교: 아직 견줄 날이 모자람')
        return
    B.write(a.out or os.path.join(a.ledger, 'wealth', 'score', 'duel.json'), d, mode=0o644)
    print(f"수익률 비교: {d['days'][0]}~{d['days'][-1]} 거래일 {len(d['days']) - 1} · 계좌 {len(d['acc'])} · 추천 {len(d['ports'])} · 가격 모르는 매매 {len(d['ask'])} · 기록 안 맞는 계좌 {len(d['bad'])}")


if __name__ == '__main__':
    main()
