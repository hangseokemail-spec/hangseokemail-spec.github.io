#!/usr/bin/env python3
"""약정(장부 wealth/why/<티커>.json)의 깨지는 조건을 날마다 재는 코드. triggers.py가 매시 5·35분에 부른다(JUDGE.md 4절).

  python3 core/wealth/pledges.py show --ledger <seoks-ledger>     지금 상태를 보기만 함(아무것도 쓰지 않음)

12/25에 새로 씀: 앞 코드는 status·conditions 칸을 읽었는데 실제 약정은 state·breaks로 적혀 있어 12/10 뒤로 한 건도 재지 않았다.
그래서 이 코드는 **재지 못하는 것을 조용히 넘기지 않는다** — 칸이 비었거나 모르는 모양이면 '못 잼'으로 적고 전략실에 알린다.

breaks[] 한 줄 = {text 석스님이 확정한 문장, 그리고 아래 가운데 하나}
  verify: [[잴 것, …], …]   안쪽은 모두 맞아야, 바깥은 하나라도 맞으면 닿음
  hand: {when: 'YYYY-MM-DD', why}   숫자로 잴 수 없어 그날 협의체가 직접 확인(그날부터 '볼 때가 됨')
  handled: {at, until, by}   협의체가 이 조건을 이미 다뤘음. until까지는 새로 알리지 않음(상태에는 닿음으로 그대로 보임)
잴 것: close{ticker, op, value, days} · from_high{ticker, value, days} · ma{ticker, ma, op} · lag{ticker, vs, since, value}
     eps{ticker, period, days, op, value} · eps_level{ticker, period, op, value} · eps_net{ticker, period, value} · thesis{axis, id, is} · weight{account, tickers, op, value}
     어느 것이든 since(이날부터)·until(이날까지만 뜻이 있음)을 붙일 수 있음

닿아도 **휴대폰에 매매 글을 보내지 않는다.** 숫자 하나로는 팔 이유가 되지 않으므로 협의체가 둘째 원천으로 확인하고 정한다.
"""
import argparse, datetime as dt, glob, hashlib, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

EST_DAYS = 4          # 이익 추정 자료가 이보다 묵으면 모름
CLOSE_DAYS = 5        # 마지막 종가가 이보다 묵으면 모름(연휴 포함)
OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
PERIOD = {'0y': '올해', '+1y': '내년'}
NEED = {'close': 'ticker op value', 'from_high': 'ticker value', 'ma': 'ticker ma op', 'lag': 'ticker vs since value', 'eps': 'ticker period days op value',
        'eps_level': 'ticker period op value', 'eps_net': 'ticker period value', 'thesis': 'axis id is', 'weight': 'account tickers op value'}


class Unknown(Exception):
    """잴 수 없음 — 이유가 그대로 상태에 적힌다."""


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def day(s):
    return dt.date.fromisoformat(str(s)[:10])


def shape(b):
    """조건 한 줄의 모양이 맞나 → 틀린 점들."""
    if not isinstance(b, dict) or not str(b.get('text') or '').strip():
        return ['문장(text)이 없음']
    bad = []
    h = b.get('handled')
    if h is not None:
        try:
            day(h['at']), day(h['until'])
            if not str(h.get('by') or '').strip():
                bad.append('handled에 근거(by)가 없음')
        except (KeyError, TypeError, ValueError):
            bad.append('handled는 at·until·by가 있어야 함')
    if 'verify' not in b:
        try:
            day(b['hand']['when'])
        except (KeyError, TypeError, ValueError):
            bad.append('잴 것(verify)도 직접 볼 날(hand.when)도 없음')
        return bad
    v = b['verify']
    if not isinstance(v, list) or not v or not all(isinstance(g, list) and g for g in v):
        return bad + ['verify는 [[…], …] 모양이어야 함']
    for x in (x for g in v for x in g):
        ty = x.get('type') if isinstance(x, dict) else None
        if ty not in NEED:
            bad.append(f'모르는 종류 {ty}')
            continue
        lack = [k for k in NEED[ty].split() if x.get(k) in (None, '', [])]
        if lack:
            bad.append(f'{ty}: {", ".join(lack)} 없음')
        if 'op' in NEED[ty].split() and x.get('op') not in OPS:
            bad.append(f'{ty}: op가 틀림')
        if any(k in NEED[ty].split() and num(x.get(k)) is None for k in ('value', 'days', 'ma')) or 'days' in x and (num(x['days']) is None or x['days'] < 1):
            bad.append(f'{ty}: 숫자가 아닌 칸이 있음')
        if ty.startswith('eps') and x.get('period') not in PERIOD:
            bad.append(f'{ty}: period는 0y 또는 +1y')
        for k in ('since', 'until'):
            try:
                x.get(k) and day(x[k])
            except ValueError:
                bad.append(f'{ty}: {k} 날짜가 틀림')
    return bad


def bars(F, t):
    r = F['bars'].get(t) or []
    if not r:
        raise Unknown(f'{t} 종가가 없음')
    if (F['today'] - day(r[-1][0])).days > CLOSE_DAYS:
        raise Unknown(f'{t} 종가가 {r[-1][0]}에서 멈춤')
    return r


def est(F, x, what):
    if F['est_at'] is None or not 0 <= (F['today'] - F['est_at']).days <= EST_DAYS:
        raise Unknown('이익 추정 자료가 없거나 묵음')
    e = ((F['est'].get(x['ticker']) or {}).get(what) or {}).get(x['period'])
    if not isinstance(e, dict):
        raise Unknown(f"{x['ticker']} 이익 추정이 없음")
    return e


def one(x, F):
    """잴 것 하나 → (맞나, 지금 값). 못 재면 Unknown."""
    ty, today = x['type'], F['today']
    if x.get('since') and ty != 'lag' and today < day(x['since']):
        return False, f"{x['since']}부터 봄"
    if x.get('until') and today > day(x['until']):
        raise Unknown(f"{x['until']}에 뜻이 끝난 조건 — 새로 정해야 함")
    op, v = OPS.get(x.get('op')), num(x.get('value'))
    if ty == 'close':
        n, r = int(x.get('days') or 1), bars(F, x['ticker'])
        if len(r) < n:
            raise Unknown(f'종가가 {len(r)}일치뿐')
        return all(op(c, v) for _, c in r[-n:]), f'종가 {r[-1][1]:g} ({r[-1][0]})'
    if ty == 'from_high':
        n, r = int(x.get('days') or 1), [c for _, c in bars(F, x['ticker'])]
        if len(r) < n:
            raise Unknown(f'종가가 {len(r)}일치뿐')
        dd = [(r[i] / max(r[max(0, i - 251):i + 1]) - 1) * 100 for i in range(len(r) - n, len(r))]
        return all(d <= -abs(v) for d in dd), f'고점보다 {dd[-1]:.1f}%'
    if ty == 'ma':
        n, r = int(x['ma']), [c for _, c in bars(F, x['ticker'])]
        if len(r) < n:
            raise Unknown(f'상장한 지 {len(r)}거래일이라 {n}일선이 아직 없음')
        m = sum(r[-n:]) / n
        return op(r[-1], m), f'종가 {r[-1]:g} · {n}일선 {m:.2f}'
    if ty == 'lag':
        a, b = dict(bars(F, x['ticker'])), dict(bars(F, x['vs']))
        both = sorted(d for d in set(a) & set(b) if d >= x['since'])
        if len(both) < 2 or (day(both[0]) - day(x['since'])).days > CLOSE_DAYS:
            raise Unknown('두 종목을 견줄 날이 모자람')
        g = ((a[both[-1]] / a[both[0]]) - (b[both[-1]] / b[both[0]])) * 100
        return g <= v, f'차이 {g:+.1f}%p ({both[0]}부터)'
    if ty == 'eps':
        e = est(F, x, 'eps_trend')
        a, b = num(e.get('current')), num(e.get(f"{int(x['days'])}daysAgo"))
        if a is None or b is None or b == 0:      # 야후는 값이 없던 때를 0으로 적음
            raise Unknown(f"{int(x['days'])}일 전 추정이 없음")
        now = f"{PERIOD[x['period']]} 주당이익 {b:g} → {a:g}"
        if b < 0:      # 적자에서는 %의 뜻이 달라짐 — 적자가 줄면 아님, 커지면 사람이 봄
            if v < 0 and a >= b:
                return False, now
            raise Unknown(now + ' (앞 값이 적자라 %로 견줄 수 없음)')
        return op((a - b) / b * 100, v), f'{now} ({(a - b) / b * 100:+.0f}%)'
    if ty == 'eps_level':
        a = num(est(F, x, 'eps_trend').get('current'))
        if a is None:
            raise Unknown('이익 추정이 없음')
        return op(a, v), f"{PERIOD[x['period']]} 주당이익 {a:g}"
    if ty == 'eps_net':
        e = est(F, x, 'eps_revisions')
        u, d = num(e.get('upLast30days')), num(e.get('downLast30days'))
        if u is None or d is None:
            raise Unknown('추정을 바꾼 건수가 없음')
        return d - u >= v, f'30일 올림 {u:g} · 내림 {d:g}'
    if ty == 'thesis':
        s = next((i.get('status') for i in (F['axes'].get(x['axis']) or {}).get('indicators') or [] if i.get('id') == x['id']), None)
        if s in (None, '', '자료 없음'):
            raise Unknown('논리 카드에 그 지표가 없음')
        return s == x['is'], f'지금 {s}'
    rows = F['hold'].get(x['account'])
    if not rows:
        raise Unknown('그 계좌의 보유를 읽지 못함')
    if len({t.isdigit() or t[:1].isdigit() for t in rows}) > 1:
        raise Unknown('달러와 원이 섞인 계좌라 비중을 셀 수 없음')
    val = {t: q * bars(F, t)[-1][1] for t, q in rows.items()}
    w = sum(val.get(t, 0) for t in x['tickers']) / sum(val.values()) * 100
    return op(w, v), f'비중 {w:.1f}% (현금 빼고)'


def judge(b, F):
    """조건 한 줄 → {'ok': True 닿음 | False 아님 | None 못 잼, 'now'}. 못 재는 것이 섞여도 나머지로 답이 정해지면 그 답."""
    bad = shape(b)
    if bad:
        return {'ok': None, 'now': ' · '.join(bad), 'broken': True}
    if 'verify' not in b:
        d = day(b['hand']['when'])
        return {'ok': F['today'] >= d, 'now': f"{d}에 직접 볼 조건", 'hand': True}
    ors, said = [], []
    for g in b['verify']:
        got = []
        for x in g:
            try:
                ok, now = one(x, F)
            except Unknown as e:
                ok, now = None, str(e)
            got.append(ok)
            said.append(now)
        ors.append(False if False in got else None if None in got else True)
    return {'ok': True if True in ors else None if None in ors else False, 'now': ' / '.join(dict.fromkeys(said))}


def facts(L, hub, want, now):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import cond_check as CC
    import prices as P
    from trigger_watch import pool_sym
    e = B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
    try:
        at = day(e.get('at'))
    except ValueError:
        at = None
    got = {}
    for t in want:
        k = pool_sym(t, hub)
        try:      # 상장한 지 1년이 안 된 종목도 있어 풀 파일을 그대로 읽고, 장이 끝나 굳은 종가만 씀
            r = P.read_bars(os.path.join(P.pool_dir(), 'bars', P.fname(k) + '.csv'))
            got[t] = [(str(x['date'])[:10], float(x['close'])) for x in r if num(x.get('close')) and x['close'] > 0
                      and CC.close_ts(CC.sym_market(k), day(x['date'])) + dt.timedelta(minutes=CC.SETTLE_MIN) <= now]
        except Exception:  # noqa: BLE001 — 없으면 그 조건만 '못 잼'
            got[t] = []
    return {'today': now.date(), 'bars': got, 'est': e.get('data') or {}, 'est_at': at,
            'axes': (B.load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}).get('axes') or {},
            'hold': {a: {t: r['qty'] for t, r in v.items()} for a, v in B.holdings(L).items()}}


def cards(L, held):
    """들고 있는 종목의 약정들 → [(파일 이름, 약정)]. 읽지 못한 파일은 약정 자리에 None."""
    out = []
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'why', '*.json'))):
        j, n = B.load(f, None), os.path.basename(f)[:-5]
        if not isinstance(j, dict):
            out.append((n, None))
        elif j.get('ticker') in held and not n.startswith('_'):
            out.append((n, j))
    return out


def tickers(js, hold):
    s = set()
    for j in js:
        for b in (j or {}).get('breaks') or []:
            for g in (b.get('verify') if isinstance(b, dict) and isinstance(b.get('verify'), list) else []):
                for x in g if isinstance(g, list) else []:
                    if isinstance(x, dict):
                        s |= {x[k] for k in ('ticker', 'vs') if isinstance(x.get(k), str)}
                        if x.get('type') == 'weight':
                            s |= set(hold.get(x.get('account')) or {})
    return s


def measure(L, hub, now, F=None):
    H = B.holdings(L)
    held = B.held_tickers(H)
    cs = cards(L, held)
    F = F or facts(L, hub, tickers([j for _, j in cs], H), now)
    rows, bad = [], []
    for t in sorted(set(held) - {j['ticker'] for _, j in cs if j}):
        bad.append({'ticker': t, 'why': '약정이 없음'})
    for n, j in cs:
        if j is None or not isinstance(j.get('breaks'), list) or not j['breaks']:
            bad.append({'ticker': n, 'why': '약정 파일을 읽지 못하거나 깨지는 조건이 없음'})
            continue
        for b in j['breaks']:
            r = judge(b, F)
            text = b.get('text') if isinstance(b, dict) else ''
            rid = hashlib.sha256(json.dumps([n, text], ensure_ascii=False).encode()).hexdigest()[:12]
            h = b.get('handled') if isinstance(b, dict) and not r.get('broken') else None
            rows.append({'id': rid, 'ticker': j['ticker'], 'accounts': held[j['ticker']], 'state': j.get('state') or '초안', 'text': text, **r,
                         **({'handled': h} if h and now.date() <= day(h['until']) else {})})
            if r.get('broken'):
                bad.append({'ticker': j['ticker'], 'why': f'{text}: {r["now"]}'})
    return rows, bad


def run(L, hub, now=None, dry=False, F=None):
    """재고, 상태를 적고, 새로 닿은 것과 재지 못하는 것을 전략실에 알린다 → (새로 닿은 줄들, 못 재는 것들)."""
    now = now or B.now()
    p = os.path.join(L, 'wealth', 'turn', 'pledge_state.json')
    old = {r['id']: r for r in (B.load(p, {}) or {}).get('rows') or []}
    rows, bad = measure(L, hub, now, F)
    new = []
    for r in rows:
        o = old.get(r['id']) or {}
        if r['ok'] is None and o.get('since'):      # 잠깐 못 잰 사이에 풀린 것으로 보지 않음
            r['since'], r['told'] = o['since'], o.get('told', False)
        elif r['ok']:
            r['since'] = o.get('since') or B.stamp(now)
            r['told'] = o.get('told', False)
        if r['ok'] and r.get('handled'):      # 다룬 기한이 지나도 닿아 있으면 다시 알림
            r['told'] = False
        elif r['ok'] and not r['told']:
            r['told'] = True
            new.append(r)
    if not dry:
        B.write(p, {'at': B.stamp(now), 'rows': rows, 'bad': bad}, mode=0o644)
        say = '장부 wealth/turn/pledge_state.json'
        if new:      # 공개 편지라 종목 이름은 적지 않음
            B.task_file(hub, 'hq', f'자산관리사-약정닿음-{new[0]["id"]}', B.alarm_body(f'약정 조건 {len(new)}개에 새로 닿음', f'{say}에서 since가 {new[0]["since"]}인 줄을 보고, 숫자를 둘째 원천으로 확인한 뒤 그 계좌의 협의체를 엶(acct_watch.py open). 휴대폰 알림은 나가지 않았고, 사고파는 것은 협의체만 정함. 이미 다룬 조건이면 그 약정 줄에 handled를 적음', now), now)
        if bad:
            B.task_file(hub, 'hq', f'자산관리사-약정못잼-{now:%G-W%V}', B.alarm_body(f'재지 못하는 약정 {len(bad)}개', f'{say}의 bad를 보고 장부 wealth/why/의 그 줄을 채움(모양은 core/wealth/pledges.py 머리)', now), now)
    return new, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['show'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    a = ap.parse_args()
    rows, bad = measure(os.path.abspath(a.ledger), os.path.abspath(a.hub), B.now())
    for r in rows:
        print({True: '닿음', False: '아님', None: '못 잼'}[r['ok']], r['ticker'], r['state'], '|', r['text'], '|', r['now'], '| 이미 다룸' if r.get('handled') else '')
    for b in bad:
        print('고칠 것', b['ticker'], b['why'])


if __name__ == '__main__':
    main()
