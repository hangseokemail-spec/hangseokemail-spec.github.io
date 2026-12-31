#!/usr/bin/env python3
"""매매기록과 매달 셈 (2027-01-01 석스님 "내 매매기록 알아서 잘 만들어서 한달마다 피드백 줘").

석스님은 계좌 화면만 보내신다. 앞뒤 장부의 차이로 매매를 되살리고, 그날 우리 앱이 한 말과 석스님 말씀을 붙인다. AI를 부르지 않는다.
공개 허브라 코드만 있다. 기록은 비공개 장부에만 쓰고 출력에는 건수만 찍는다. 보유(holdings.json)와 바뀐 기록(changes.jsonl)은 읽기만 한다.

  python3 core/wealth/trades.py build --ledger <L>                    # wealth/db/trades.jsonl
  python3 core/wealth/trades.py month --ledger <L> [--month YYYY-MM]  # wealth/review/<달>.json (기본은 지난달, 4일부터는 있는 것을 고치지 않음)

가격의 종류(price_kind)
  확인    wealth/db/fills.jsonl에 적힌 체결가
  되짚음  산 뒤 평균단가가 움직인 만큼으로 거꾸로 셈. 그 사이 실제로 거래된 범위 안일 때만
  맞춤    판 뒤 알려 주신 대금(trade_notes.jsonl의 proceeds)에 어림값을 비례로 맞춤
  어림    두 화면 사이에 끝난 마지막 장의 종가. lo와 hi는 그 사이의 가장 낮은 값과 높은 값
판 것인지(status)
  말씀    석스님이 사고팔았다고 하심(trade_notes.jsonl)        화면  수량이 바뀐 것이 화면에 그대로 보임
  사라짐  화면에서 없어졌을 뿐, 파셨다는 말씀은 없음            바로잡음  매매가 아니라 늦은 반영이나 오타
손으로 더하는 것은 wealth/db/trade_notes.jsonl 한 줄: {"capture": <changes.jsonl의 ts>, "account": "a1", "ticker": "XXX"(없으면 그때 전부),
  "status": …, "said": 석스님 말씀, "from": 매매가 시작될 수 있던 시각, "proceeds": 그때 판 돈 전부(원)}

달의 셈: 달 첫날 08:00부터 다음 달 첫날 08:00까지. 매매 하나의 덕 = 바뀐 수량 × (달 끝 값 − 매매 값), 원화.
모두 더하면 '실제로 번 돈 − 달 첫날 것을 그대로 들고 있었을 때 번 돈'과 꼭 같다. 배당은 다시 넣은 것으로, 비용은 사고판 돈의 0.1%로 어림, 세금은 뺐다.
국내 상장 ETF는 미국장을 늦게 따라가므로 마지막 종가에 그 뒤 미국 지수의 움직임을 더해 시각을 맞춘다(짝은 wealth/review/proxy.json). 이 값은 어림이다.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'data')]
import duel as D  # noqa: E402
import wbase as B  # noqa: E402
import prices as PR  # noqa: E402

FIX = re.compile(r'바로잡|정정|오타|늦은 반영|잘못 읽')
RANK = {'어림': 0, '맞춤': 1, '되짚음': 1, '확인': 2}
REBUY_DAYS, QUICK_DAYS = 30, 7
HABIT_N, HABIT_WEEKS = 20, 12      # 매매 일기(diary.py)와 같은 기준. 이만큼 모이기 전에는 버릇이라고 부르지 않는다
SKIP = ('import', 'merge', 'pledge')


def j(*p):
    return os.path.join(*p)


def moves(L):
    """changes.jsonl에서 수량이 바뀐 줄만 → [(시각, 앞 확인 시각, 계좌, {티커: (전, 후)}, 줄)] 오래된 것부터."""
    seen, out = {}, []
    ch = B.read_jsonl(j(L, 'wealth', 'db', 'changes.jsonl'))
    first = min((D.ts_of(c['ts']) for c in ch), default=B.now())
    for c in sorted(D.active_changes(ch), key=lambda c: D.ts_of(c['ts'])):
        a, t = c.get('account'), D.ts_of(c['ts'])
        if a in (None, '*') or c.get('import') or c.get('kind') in SKIP:
            continue
        mv = {x['ticker']: (float(x.get('before', x.get('from', 0))), float(x.get('after', x.get('to', 0)))) for x in c.get('diff') or [] if x.get('ticker')}
        mv = {k: v for k, v in mv.items() if v[0] != v[1]}
        if mv:
            out.append((t, seen.get(a, first), a, mv, c))
        seen[a] = max(seen.get(a, t), t)
    return out


def avgs_of(L):
    """계좌별 (수량, 평균단가)의 흐름. 하루 한 장보다 앞선 화면 기록(wealth/snapshots)도 앞에 붙인다."""
    out = D.load_avgs(L)
    ids = {a['name']: a['id'] for a in (B.load(j(L, 'wealth', 'db', 'accounts.json'), {}) or {}).get('accounts') or []}
    old = {}
    for p in sorted(glob.glob(j(L, 'wealth', 'snapshots', '*.json'))):
        one = {}
        for h in (B.load(p, {}) or {}).get('holdings') or []:
            a = ids.get(h.get('account'))
            if a and h.get('ticker'):
                one.setdefault(a, {})[h['ticker']] = (float(h.get('quantity') or 0), float(h.get('avgPrice') or 0))
        for a, v in one.items():
            old.setdefault(a, []).append(v)
    return {a: old.get(a, []) + out.get(a, []) for a in {*old, *out}}


def names_of(L, hub):
    n = {k: v for k, v in (B.load(j(hub, 'ta', 'names.json'), {}) or {}).items() if isinstance(v, str)}
    for h in ((B.load(j(L, 'wealth', 'db', 'holdings.json'), {}) or {}).get('accounts') or {}).values():
        n.update({x['ticker']: x['name'] for x in h.get('holdings') or [] if x.get('name')})
    return n


# ───────────── 그날 우리 앱이 한 말 ─────────────
def said_apps(L, hub, acc, t, name, ts, ports=None):
    """매매 시각 앞에 나와 있던 것만. 날짜가 없는 화면(기술적 분석, 레이더)은 매매를 적는 그때 떠 둔다."""
    out = []

    def near(v, days):
        try:
            x = D.ts_of(v)
        except (TypeError, ValueError):
            return False
        return dt.timedelta(0) <= ts - x <= dt.timedelta(days=days)

    for p in sorted(glob.glob(j(L, 'wealth', 'judgments', acc, '*.json')), reverse=True):
        d = B.load(p, {}) or {}
        if near(d.get('at'), 10):
            s = next((s for s in d.get('stocks') or [] if s.get('ticker') == t), None)
            if s:
                out.append({'app': '자산관리사 계좌 판단', 'at': d['at'][:16], 'call': s.get('call'), 'line': str(s.get('line') or s.get('me') or '')[:200]})
            break
    key = re.compile('|'.join(re.escape(x) for x in {t, name} if x and len(x) > 1), re.I)
    for p in sorted(glob.glob(j(L, 'wealth', 'qa', '*.json'))):
        d = B.load(p, {}) or {}
        a = d.get('answer') if isinstance(d.get('answer'), dict) else {}
        q = str(d.get('q') or '')
        if near(d.get('at'), 3) and (key.search(q) or key.search(json.dumps([a.get('line'), a.get('remove')], ensure_ascii=False))):
            out.append({'app': '물어보기', 'at': d['at'][:16], 'ask': q[:200], 'call': a.get('conclusion'), 'line': str(a.get('line') or '')[:200]})
    w = {p: next((m for d, m, _ in reversed(es) if PR.us_close_kst(dt.date.fromisoformat(d)) <= ts), None) for p, es in (ports or {}).items()}
    w = {p: m for p, m in w.items() if m}
    if w and not D.is_kr(t):
        out.append({'app': '추천 포트', 'at': ts.isoformat()[:16], 'call': ', '.join(f'{p} {m[t] * 100:.0f}%' for p, m in w.items() if m.get(t)) or '어디에도 없음', 'line': ''})
    day = ts.date().isoformat()
    x = B.load(j(hub, 'tech', 'data', 't', f'{t}.json'), {}) or {}
    if x.get('asof') and x['asof'] < day and (ts.date() - dt.date.fromisoformat(x['asof'])).days <= 5:
        out.append({'app': '지금 사?', 'at': x['asof'], 'call': x.get('action'), 'line': str(x.get('say') or '')[:200]})
    g = B.load(j(hub, 'core', 'data', 'gap.json'), {}) or {}
    if near(g.get('at'), 7):
        for r in (g.get('up') or []) + (g.get('down') or []):
            if r.get('t') == t:
                out.append({'app': '실적 레이더', 'at': g['at'][:16], 'call': '이익 예상은 올랐는데 주가는 뒤처짐' if r.get('side') == 'up' else '이익 예상은 내렸는데 주가는 앞섬', 'line': f"이익 예상 {r.get('eps')}%, 시장과 견준 주가 {r.get('rel')}%"})
    for p in sorted(glob.glob(j(L, 'daily', '20*.json'))):
        d = B.load(p, {}) or {}
        if near(f"{d.get('date')}T07:00:00+09:00", 3):
            for a in d.get('articles') or []:
                s = json.dumps(a, ensure_ascii=False)
                if name and name in s:
                    out.append({'app': 'Seoks Daily', 'at': d['date'], 'call': a.get('h'), 'line': str(a.get('ans') or '')[:200]})
    return out


# ───────────── 매매기록 ─────────────
def build(L, hub, bars=None, fetch=True):
    mv = moves(L)
    path = j(L, 'wealth', 'db', 'trades.jsonl')
    old = {r['id']: r for r in B.read_jsonl(path)}
    notes = B.read_jsonl(j(L, 'wealth', 'db', 'trade_notes.jsonl'))
    fills = B.read_jsonl(j(L, 'wealth', 'db', 'fills.jsonl'))
    if not mv:
        if old:
            raise SystemExit('바뀐 기록이 비어 있어 매매기록을 그대로 둠')      # 자료가 깨진 날 쌓인 것을 잃지 않게
        return []
    since = (mv[0][1].date() - dt.timedelta(days=10)).isoformat()
    bars = bars if bars is not None else D.load_bars(hub, {t for m in mv for t in m[3]} | {'KRW=X'}, since, fetch)
    avgs, names, out = avgs_of(L), names_of(L, hub), []
    d0, d1 = mv[0][1].date(), B.now().date()
    ports = D.port_events(L, [x.isoformat() for x in (d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)) if PR.us_open(x)])
    for ts, seen, acc, ch, c in mv:
        key = str(c['ts'])
        for t, (b, a) in sorted(ch.items()):
            mine = [n for n in notes if n.get('capture') == key and n.get('account') == acc and n.get('ticker') in (None, t)]
            nt = {k: v for n in mine for k, v in n.items()}
            frm = D.ts_of(nt['from']) if nt.get('from') else seen
            w = D.window(bars, t, frm, ts)
            p, kind = None, '어림'
            f = next((f for f in fills if f.get('capture') == key and f.get('account') == acc and f.get('ticker') == t), None)
            if f:
                p, kind = float(f['price']), '확인'
            elif a > b:
                x = D.buy_price(avgs.get(acc) or [], t, b, a)
                if x and w and w[1] * .98 <= x <= w[2] * 1.02:
                    p, kind = x, '되짚음'
            if p is None and w:
                p = w[0]
            fix = nt.get('status') == '바로잡음' or bool(FIX.search(c.get('note') or ''))
            r = {'id': f'{acc}|{key}|{t}', 'at': key, 'from': frm.isoformat(), 'account': acc, 'ticker': t, 'name': names.get(t, t), 'cur': 'KRW' if D.is_kr(t) else 'USD',
                 'side': 'buy' if a > b else 'sell', 'qty': abs(a - b), 'before': b, 'after': a, 'price': p and round(p, 4), 'price_kind': kind if p else '모름',
                 **({'lo': round(w[1], 4), 'hi': round(w[2], 4)} if w and kind == '어림' else {}),
                 'status': '바로잡음' if fix else nt.get('status') or ('사라짐' if a == 0 and c.get('source') != 'edit' else '화면'),
                 **({'said': nt['said']} if nt.get('said') else {}), 'via': c.get('source')}
            o = old.get(r['id'])
            if o and o.get('price_kind') != '맞춤' and RANK.get(o.get('price_kind'), -1) > RANK.get(r['price_kind'], -1):     # 하루 한 장 사이의 평균단가는 지나면 다시 못 셈
                r.update({k: o[k] for k in ('price', 'price_kind')})
                r.pop('lo', None), r.pop('hi', None)
            elif o and o.get('price') and not w and kind == '어림':      # 시세가 끊긴 날에도 앞서 센 값과 폭을 잃지 않게
                r.update({k: o[k] for k in ('price', 'price_kind', 'lo', 'hi') if k in o})
            r['apps'] = o['apps'] if o and 'apps' in o else said_apps(L, hub, acc, t, names.get(t, ''), ts, ports)
            out.append(r)
        cash = next((n['proceeds'] for n in notes if n.get('capture') == key and n.get('account') == acc and n.get('proceeds')), None)
        sold = [r for r in out if r['at'] == key and r['account'] == acc and r['side'] == 'sell' and r['price_kind'] in ('어림', '맞춤', '확인')]
        if cash and sold and all(r['cur'] == 'KRW' and r['price'] for r in sold):
            cash -= sum(r['qty'] * r['price'] for r in sold if r['price_kind'] == '확인')
            sold = [r for r in sold if r['price_kind'] != '확인']
            k = cash / sum(r['qty'] * r['price'] for r in sold) if sold else 0
            if .95 < k < 1.05:
                for r in sold:
                    r.update(price=round(r['price'] * k, 4), price_kind='맞춤')
                    r.pop('lo', None), r.pop('hi', None)
    if len(out) < len(old) * .8:
        raise SystemExit(f'매매기록이 {len(old)}줄에서 {len(out)}줄로 줄어 그대로 둠. 바뀐 기록이 빠졌는지 볼 것')
    with open(path + '.new', 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in out)
    os.replace(path + '.new', path)
    return out


def loops(rows):
    """같은 계좌에서 같은 종목을 팔았다가 30일 안에 되산 것, 산 지 7일 안에 판 것. 값의 차이는 %, 되산 것은 +면 더 비싸게 산 것이고 바로 판 것은 −면 밑지고 판 것."""
    back, quick, last, left = [], [], {}, {}
    for r in sorted((r for r in rows if r['status'] != '바로잡음' and r.get('price')), key=lambda r: D.ts_of(r['at'])):
        k = (r['account'], r['ticker'])
        o, t = last.get((*k, 'sell' if r['side'] == 'buy' else 'buy')), D.ts_of(r['at'])
        n = o and min(left.get(o['id'], o['qty']), r['qty'])
        if n and t - D.ts_of(o['at']) <= dt.timedelta(days=REBUY_DAYS if r['side'] == 'buy' else QUICK_DAYS):
            left[o['id']] = left.get(o['id'], o['qty']) - n      # 10주를 판 뒤 8주씩 두 번 사면 되산 것은 10주
            (back if r['side'] == 'buy' else quick).append({'account': k[0], 'ticker': k[1], 'name': r['name'], 'first': o['at'], 'then': r['at'], 'qty': n,
                                                          'p0': o['price'], 'p1': r['price'], 'pct': round((r['price'] / o['price'] - 1) * 100, 1)})
        last[(*k, r['side'])] = r
    return back, quick


# ───────────── 달의 셈 ─────────────
def edge(month, k=0):
    y, m = map(int, month.split('-'))
    m += k
    return dt.datetime(y + (m - 1) // 12, (m - 1) % 12 + 1, 1, 8, tzinfo=B.KST)


def us_day(t):
    d = t.date()
    while not PR.us_open(d) or PR.us_close_kst(d) > t:
        d -= dt.timedelta(days=1)
    return d.isoformat()


def month(L, hub, mon, bars=None, now=None, fetch=True):
    now = now or B.now()
    rows = B.read_jsonl(j(L, 'wealth', 'db', 'trades.jsonl'))
    ch = B.read_jsonl(j(L, 'wealth', 'db', 'changes.jsonl'))
    first = min(D.ts_of(c['ts']) for c in ch)
    t0, t1 = max(edge(mon), first), min(edge(mon, 1), now)
    proxy = B.load(j(L, 'wealth', 'review', 'proxy.json'), {}) or {}
    hold = {a: {t: float(r['qty']) for t, r in v.items()} for a, v in B.holdings(L).items()}
    for r in rows:
        hold.setdefault(r['account'], {})
    after = [r for r in rows if D.ts_of(r['at']) >= t1]
    mine = [r for r in rows if (t0 if t0 > first else t0 + dt.timedelta(microseconds=1)) <= D.ts_of(r['at']) < t1]
    seen, broken = {}, set()      # 앞 매매의 뒤 수량과 다음 매매의 앞 수량이 다르면 그 사이에 못 본 매매가 있다
    for r in sorted(rows, key=lambda r: D.ts_of(r['at'])):
        k = (r['account'], r['ticker'])
        if k in seen and abs(seen[k] - r['before']) > 1e-6:
            broken.add(k[0])
        seen[k] = r['after']
    broken |= {a for (a, t), v in seen.items() if abs(hold[a].get(t, 0) - v) > 1e-6}
    end = {a: dict(q) for a, q in hold.items()}
    for r in after:
        q = end[r['account']]
        q[r['ticker']] = q.get(r['ticker'], 0) - (r['after'] - r['before'])
    beg = {a: dict(q) for a, q in end.items()}
    for r in mine:
        if r['status'] != '바로잡음':        # 바로잡은 것은 처음부터 그랬던 것으로 본다
            q = beg[r['account']]
            q[r['ticker']] = q.get(r['ticker'], 0) - (r['after'] - r['before'])
    bad = sorted({a for d in (beg, end) for a, q in d.items() if any(v < -1e-6 for v in q.values())})
    names = {t for d in (beg, end) for q in d.values() for t, v in q.items() if v} | {r['ticker'] for r in mine} | {'SPY', 'QQQ', 'KRW=X'} | set(proxy.values())
    bars = bars if bars is not None else D.load_bars(hub, names, (t0.date() - dt.timedelta(days=12)).isoformat(), fetch)
    miss = sorted(t for t in names if t not in bars)
    u0, u1 = us_day(t0), us_day(t1)

    def last(t, d):
        k = max((x for x in bars.get(t) or {} if x <= d), default=None)
        return k and (k, bars[t][k])

    def fx(d):
        return last('KRW=X', d)[1]['c']

    def close_day(t, at):
        """그 시각까지 끝난 마지막 장."""
        if not D.is_kr(t):
            return us_day(at)
        return (at.date() if at.hour * 60 + at.minute >= 15 * 60 + 30 else at.date() - dt.timedelta(days=1)).isoformat()

    guess = {}

    def end_px(t):
        k, b = last(t, close_day(t, t1))
        p = b['a'] / b['c']            # 배당을 다시 넣은 값의 비율
        if not D.is_kr(t):
            return b['c'], p
        g, u = proxy.get(t), us_day(dt.datetime.fromisoformat(k + 'T15:30:00').replace(tzinfo=B.KST))
        m = 1.0
        if g and u < u1:
            m = last(g, u1)[1]['a'] / last(g, u)[1]['a'] * fx(u1) / fx(u)
            guess[t] = round((m - 1) * 100, 2)
        return b['c'] * m, p

    stale = sorted(t for t in names if t in bars and (last(t, close_day(t, t1)) or ('0001-01-01',))[0] < (t1.date() - dt.timedelta(days=7)).isoformat())
    ep = {t: end_px(t) for t in names if t in bars and t != 'KRW=X' and last(t, close_day(t, t1))}
    won = lambda t, d: 1.0 if D.is_kr(t) else fx(d)

    def unit(t, d, price):
        """그날 그 값으로 산 한 주를, 달 끝 값과 견줄 수 있게 배당까지 맞춘 원화로."""
        b = last(t, d)[1]
        return price * (b['a'] / b['c']) / ep[t][1] * won(t, d)

    E = {t: v[0] * won(t, u1) for t, v in ep.items()}
    start = lambda t: unit(t, close_day(t, t0), last(t, close_day(t, t0))[1]['c'])
    accs, trades = {}, []
    for r in mine:
        if r['status'] == '바로잡음' or not r.get('price') or r['ticker'] not in E:
            continue
        t, dq = r['ticker'], r['after'] - r['before']
        d = close_day(t, D.ts_of(r['at']))
        g = lambda p: dq * (E[t] - unit(t, d, p))
        x = {**{k: r[k] for k in ('id', 'at', 'from', 'account', 'ticker', 'name', 'side', 'qty', 'price', 'price_kind', 'status')},
             'won': round(abs(dq) * r['price'] * won(t, d)), 'gain': round(g(r['price'])), 'since_pct': round((E[t] / unit(t, d, r['price']) - 1) * 100, 1),
             'spy_pct': round((E['SPY'] / unit('SPY', us_day(D.ts_of(r['at'])), last('SPY', us_day(D.ts_of(r['at'])))[1]['c']) - 1) * 100, 1), 'cost': round(abs(dq) * r['price'] * won(t, d) * D.COST)}
        if 'lo' in r:
            x['gain_lo'], x['gain_hi'] = sorted((round(g(r['lo'])), round(g(r['hi']))))
        trades.append(x)
    ids = {a['id']: a for a in (B.load(j(L, 'wealth', 'db', 'accounts.json'), {}) or {}).get('accounts') or []}
    if not ids:
        raise SystemExit('계좌 목록이 비어 셈하지 않음')
    for a in ids:
        q0 = {t: v for t, v in beg.get(a, {}).items() if v > 1e-9}
        mt = [x for x in trades if x['account'] == a]
        if a in bad or a in broken or any(t in stale for t in {*q0, *(x['ticker'] for x in mt)}) or any(t not in E for t in q0):
            accs[a] = {'name': ids[a]['name'], 'bad': True}
            continue
        v0 = sum(v * start(t) for t, v in q0.items())
        stay = sum(v * (E[t] - start(t)) for t, v in q0.items())
        got, cost = sum(x['gain'] for x in mt), sum(x['cost'] for x in mt)
        accs[a] = {'name': ids[a]['name'], 'start': round(v0), 'stay': round(stay), 'trade': round(got - cost), 'real': round(stay + got - cost), 'cost': round(cost),
                   'trade_lo': round(sum(x.get('gain_lo', x['gain']) for x in mt) - cost), 'trade_hi': round(sum(x.get('gain_hi', x['gain']) for x in mt) - cost),
                   'stay_pct': v0 and round(stay / v0 * 100, 2), 'real_pct': v0 and round((stay + got - cost) / v0 * 100, 2),
                   'buy': sum(x['won'] for x in mt if x['side'] == 'buy'), 'sell': sum(x['won'] for x in mt if x['side'] == 'sell'), 'n': len(mt)}
    ok = [v for v in accs.values() if not v.get('bad')]
    tot = {k: sum(v[k] for v in ok) for k in ('start', 'stay', 'trade', 'real', 'cost', 'trade_lo', 'trade_hi', 'buy', 'sell', 'n')}
    tot['stay_pct'], tot['real_pct'] = (round(tot[k] / tot['start'] * 100, 2) if tot['start'] else None for k in ('stay', 'real'))
    steps = []
    for k in sorted({(x['at'], x['account']) for x in trades}):
        s = [x for x in trades if (x['at'], x['account']) == k]
        b, c = sum(x['won'] for x in s if x['side'] == 'buy'), sum(x['won'] for x in s if x['side'] == 'sell')
        steps.append({'at': k[0], 'account': k[1], 'buy': b, 'sell': c, 'gain': sum(x['gain'] for x in s), 'cost': sum(x['cost'] for x in s),
                      'fit': round(b / c, 3) if b and c else None, 'out': [x['ticker'] for x in s if x['side'] == 'sell'], 'in': [x['ticker'] for x in s if x['side'] == 'buy']})
    by = {}
    for x in trades:
        by[x['ticker']] = by.get(x['ticker'], 0) + x['gain']
    upto = [r for r in rows if D.ts_of(r['at']) < t1]
    back, quick = loops(upto)
    here = lambda xs: [x for x in xs if D.ts_of(x['then']) > t0]
    weeks = lambda xs: len({D.ts_of(x['then']).isocalendar()[:2] for x in xs})
    one = lambda xs: len({(x['ticker'], x['then'][:10]) for x in xs})      # 여러 계좌에서 같은 날 같은 종목은 판단 하나
    habit = lambda xs: {'n': one(xs), 'weeks': weeks(xs), 'enough': one(xs) >= HABIT_N and weeks(xs) >= HABIT_WEEKS}
    spy = {b: round((E[b] / start(b) - 1) * 100, 2) for b in ('SPY', 'QQQ')}
    doc = {'v': 1, 'month': mon, 'made': B.stamp(now), 'from': t0.isoformat(), 'to': t1.isoformat(), 'us': [u0, u1], 'whole': t0 == edge(mon) and t1 == edge(mon, 1),
           'total': tot, 'bench_pct': spy, 'accounts': accs, 'steps': steps, 'trades': trades, 'by_ticker': dict(sorted(by.items(), key=lambda x: x[1])),
           'rebuy': here(back), 'quick_sell': here(quick), 'habit': {'rebuy': habit(back), 'quick_sell': habit(quick)},
           'gone': [x['id'] for x in trades if x['status'] == '사라짐'], 'fixed': [r['id'] for r in mine if r['status'] == '바로잡음'],
           'skipped': [r['id'] for r in mine if r['status'] != '바로잡음' and not any(x['id'] == r['id'] for x in trades)], 'bad': sorted({*bad, *broken, *(a for a, v in accs.items() if v.get('bad'))}), 'miss': miss, 'stale': stale, 'kr_guess_pct': guess}
    B.write(j(L, 'wealth', 'review', f'{mon}.json'), doc, mode=0o644)
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'month'])
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--month')
    ap.add_argument('--no-fetch', action='store_true')
    a = ap.parse_args()
    L, hub = os.path.realpath(a.ledger), os.path.realpath(a.hub)
    if a.cmd == 'build':
        r = build(L, hub, fetch=not a.no_fetch)
        print(f"매매기록 {len(r)}줄 · 되짚은 값 {sum(x['price_kind'] == '되짚음' for x in r)} · 어림 {sum(x['price_kind'] == '어림' for x in r)} · 값 모름 {sum(x['price_kind'] == '모름' for x in r)} · 사라짐 {sum(x['status'] == '사라짐' for x in r)}")
    else:
        mon = a.month or (B.now().date().replace(day=1) - dt.timedelta(days=1)).strftime('%Y-%m')
        if not a.month and B.now().day > 3 and os.path.exists(j(L, 'wealth', 'review', f'{mon}.json')):
            return print(f'{mon} 셈은 이미 끝남')      # 드린 피드백의 숫자가 나중에 바뀌지 않게
        d = month(L, hub, mon, fetch=not a.no_fetch)
        print(f"{d['month']} 셈 · 매매 {d['total']['n']} · 시세 없음 {len(d['miss'])} · 시세 묵음 {len(d['stale'])} · 안 맞는 계좌 {len(d['bad'])} · 값을 몰라 뺀 매매 {len(d['skipped'])}")


if __name__ == '__main__':
    main()
