#!/usr/bin/env python3
"""약정(장부 wealth/why/<티커>.json)의 깨지는 조건을 날마다 재는 코드. triggers.py가 매시 5·35분에 부른다(JUDGE.md 4절).

  python3 core/wealth/pledges.py show --ledger <seoks-ledger>     지금 상태를 보기만 함(아무것도 쓰지 않음)

12/25에 새로 씀: 앞 코드는 status·conditions 칸을 읽었는데 실제 약정은 state·breaks로 적혀 있어 12/10 뒤로 한 건도 재지 않았다.
그래서 이 코드는 **재지 못하는 것을 조용히 넘기지 않는다** — 칸이 비었거나 모르는 모양이면 '못 잼'으로 적고 전략실에 알린다.

breaks[] 한 줄 = {text 석스님이 확정한 문장, 그리고 아래 가운데 하나}
  verify: [[잴 것, …], …]   안쪽은 모두 맞아야, 바깥은 하나라도 맞으면 닿음
  hand: {when: 'YYYY-MM-DD', why}   숫자로 잴 수 없어 그날 협의체가 직접 확인(그날부터 '볼 때가 됨')
  handled: {at, until, by, hits}   협의체가 이 조건을 이미 다뤘음. until까지는 새로 알리지 않음(상태에는 닿음으로 그대로 보임).
           끝난 것으로 치는 기록은 hits에 적은 번호, 적지 않았으면 at보다 앞서 닿은 것(at이 날짜뿐이면 전날까지)
잴 것: close{ticker, op, value, days} · from_high{ticker, value, days} · ma{ticker, ma, op} · lag{ticker, vs, since, value}
     eps{ticker, period, days, op, value} · eps_level{ticker, period, op, value} · eps_net{ticker, period, value} · thesis{axis, id, is} · weight{account, tickers, op, value}
     어느 것이든 since(이날부터)·until(이날까지만 뜻이 있음)을 붙일 수 있음. 새로 상장한 회사의 ma·from_high에는 listed(상장일)를 적어야 '아직 잴 때가 아님'으로 봄

닿을 때마다 장부 wealth/turn/pledge_hits.jsonl에 되쓰지 않는 번호, 그때 그 종목을 들고 있던 계좌를 한 줄로 덧붙인다. 회의(acct_watch.signals)와 매수 안내(acct.unpledged)는 이 줄을 본다.
상태 파일(pledge_state.json)이 사라지거나, 약정 문장이 고쳐지거나, 닿았다가 풀려도 이 줄은 남는다.

닿아도 **휴대폰에 매매 글을 보내지 않는다.** 숫자 하나로는 팔 이유가 되지 않으므로 협의체가 둘째 원천으로 확인하고 정한다.
"""
import argparse, datetime as dt, glob, hashlib, json, math, os, re, sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

EST_DAYS = 4          # 이익 추정 자료가 이보다 묵으면 모름
CLOSE_DAYS = 5        # 마지막 종가가 이보다 묵으면 모름(연휴 포함)
GRACE_D = 7           # 새로 산 것이 확인된 종목에 약정을 적을 말미(일). 그 안에는 편지로만 알림
LATE_H = 6            # 장이 끝나고 이만큼 지났는데 그날 종가가 없으면 모름
NAME = r'[A-Z0-9][A-Z0-9.^=-]*'
OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
PERIOD = {'0y': '올해', '+1y': '내년'}
NEED = {'close': 'ticker op value', 'from_high': 'ticker value', 'ma': 'ticker ma op', 'lag': 'ticker vs since value', 'eps': 'ticker period days op value',
        'eps_level': 'ticker period op value', 'eps_net': 'ticker period value', 'thesis': 'axis id is', 'weight': 'account tickers op value'}


class Unknown(Exception):
    """잴 수 없음 — 이유가 그대로 상태에 적힌다. 이러면 그 종목을 든 계좌의 매수 안내가 멈춘다(acct.py)."""


class NotYet(Unknown):
    """고장이 아니라 아직 잴 때가 아님(상장한 지 얼마 안 된 종목의 이동평균처럼). 매수 안내를 멈추지 않는다."""


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e15 else None      # 무한대와 숫자가 아닌 값(nan)도 걸러짐


def X(v):
    """적힌 숫자 그대로 셈한다. 소수를 그냥 나누면 1.0 → 0.8이 −19.999…%가 되어 −20%에 안 닿고, 반올림하면 문턱을 조금 넘은 것을 놓친다."""
    return Fraction(str(v))


def day(s):
    return dt.date.fromisoformat(str(s)[:10])


def moment(s):
    """시각까지 적힌 때만 받는다. 날짜뿐이면 같은 날 무엇이 먼저였는지 알 수 없다."""
    if not isinstance(s, str) or len(s) < 16:
        raise ValueError('시각이 없음')
    return dt.datetime.fromisoformat(s)


def K(t):
    """티커를 한 모양으로. 약정의 BRK.B와 보유의 BRK-B는 같은 회사다."""
    return str(t).strip().upper().replace('.', '-')


def after(a, b):
    """때 a가 b보다 뒤인가. 둘 다 시각까지 적혔으면 시각으로, 하나라도 날짜뿐이면 날짜로 견준다."""
    if len(str(a)) > 10 and len(str(b)) > 10:
        a, b = (x if x.tzinfo else x.replace(tzinfo=B.KST) for x in (dt.datetime.fromisoformat(str(t)) for t in (a, b)))
        return a > b
    return day(a) > day(b)


def handled_error(b, now=None):
    """이미 다뤘다는 표시(handled)가 틀렸나 → 틀린 점. 틀리면 그 표시만 없는 것으로 보고 조건은 그대로 잰다."""
    h = b.get('handled') if isinstance(b, dict) else None
    if h is None:
        return ''
    try:
        if after(h['at'], h['until']) or now and after(h['at'], now):
            return 'handled의 날짜가 앞날이거나 뒤바뀜'
        if not isinstance(h.get('hits', []), list):
            return 'handled의 hits는 기록 번호의 목록이어야 함'
        return '' if str(h.get('by') or '').strip() else 'handled에 근거(by)가 없음'
    except (KeyError, TypeError, ValueError, AttributeError):
        return 'handled는 at·until·by가 있어야 함'


def shape(b):
    """조건 한 줄의 모양이 맞나 → 틀린 점들."""
    try:
        return _shape(b)
    except (TypeError, ValueError, AttributeError) as e:      # 글자가 올 자리에 목록이 온 것처럼 견줄 수조차 없는 모양
        return [f'모양이 틀림({type(e).__name__})']


def _shape(b):
    if not isinstance(b, dict) or not isinstance(b.get('text'), str) or not b['text'].strip():
        return ['문장(text)이 없음']
    bad = []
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
        if not isinstance(ty, str) or ty not in NEED:
            bad.append(f'모르는 종류 {ty}')
            continue
        lack = [k for k in NEED[ty].split() if x.get(k) in (None, '', [])]
        if lack:
            bad.append(f'{ty}: {", ".join(lack)} 없음')
        if 'op' in NEED[ty].split() and x.get('op') not in OPS:
            bad.append(f'{ty}: op가 틀림')
        count = [x[k] for k in ('days', 'ma') if k in x]
        if 'value' in NEED[ty].split() and num(x.get('value')) is None or any(num(n) is None or n < 1 or n != int(n) for n in count):
            bad.append(f'{ty}: 숫자가 아니거나 1보다 작은 칸이 있음')
        if any(not isinstance(x.get(k), str) for k in ('axis', 'id', 'is', 'account') if k in NEED[ty].split()) or ty == 'weight' and not (isinstance(x.get('tickers'), list) and len({K(t) for t in x['tickers']}) == len(x['tickers'])):
            bad.append(f'{ty}: 이름이 글자(겹치지 않는 목록)가 아님')
        if any(not isinstance(t, str) or not re.fullmatch(NAME, t) for t in [x[k] for k in ('ticker', 'vs') if k in x] + (x['tickers'] if ty == 'weight' and isinstance(x.get('tickers'), list) else [])):
            bad.append(f'{ty}: 티커가 아닌 것이 있음')
        if ty.startswith('eps') and x.get('period') not in PERIOD:
            bad.append(f'{ty}: period는 0y 또는 +1y')
        for k in ('since', 'until', 'listed'):
            try:
                x.get(k) and day(x[k])
            except ValueError:
                bad.append(f'{ty}: {k} 날짜가 틀림')
    return bad


def straight(F, t, r):
    """종가들이 장이 열린 날을 하나도 빠뜨리지 않고 이어지나. 빠진 날이 있으면 '며칠 연속'이나 이동평균을 잴 수 없다."""
    is_open = F.get('open')
    if is_open:
        a, z, have = day(r[0][0]), day(r[-1][0]), {d for d, _ in r}
        gone = [d for i in range((z - a).days) if (d := (a + dt.timedelta(days=i)).isoformat()) not in have and is_open(t, d)]
        if gone:
            raise Unknown(f'{t} {gone[-1]} 종가가 빠짐')
    return [c for _, c in r]


def young(F, x, r):
    """종가가 모자란 것이 상장한 지 얼마 안 돼서인가. 그 조건에 상장일(listed)이 적혀 있고 종가가 그날부터 있을 때만 그렇다고 본다. 아니면 자료의 앞부분이 사라진 것일 수 있어 못 잰 것으로 친다."""
    straight(F, x['ticker'], r)
    if not x.get('listed') or not 0 <= (day(r[0][0]) - day(x['listed'])).days <= CLOSE_DAYS:
        raise Unknown(f"{x['ticker']} 종가가 {r[0][0]}부터 {len(r)}일치뿐(새로 상장한 회사면 조건에 listed로 상장일을 적음)")


def bars(F, t):
    r = F['bars'].get(t) or []
    if not r:
        raise Unknown(f'{t} 종가가 없음')
    if (F['today'] - day(r[-1][0])).days > CLOSE_DAYS:
        raise Unknown(f'{t} 종가가 {r[-1][0]}에서 멈춤')
    want = F['last'](t) if F.get('last') else None
    if want and r[-1][0] < want:
        raise Unknown(f'{t} {want} 종가가 아직 없음')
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
        return all(op(c, v) for c in straight(F, x['ticker'], r[-n:])), f'종가 {r[-1][1]:g} ({r[-1][0]})'
    if ty == 'from_high':
        n, r = int(x.get('days') or 1), bars(F, x['ticker'])
        if len(r) < n:
            raise Unknown(f'종가가 {len(r)}일치뿐')
        if len(r) < n + 251:
            young(F, x, r)
        r = straight(F, x['ticker'], r[-n - 251:])
        dd = [(X(r[i]) / X(max(r[max(0, i - 251):i + 1])) - 1) * 100 for i in range(len(r) - n, len(r))]
        return all(d <= -abs(X(v)) for d in dd), f'고점보다 {float(dd[-1]):.1f}%'
    if ty == 'ma':
        n, r = int(x['ma']), bars(F, x['ticker'])
        if len(r) < n:
            young(F, x, r)
            raise NotYet(f'상장한 지 {len(r)}거래일이라 {n}일선이 아직 없음')
        r = straight(F, x['ticker'], r[-n:])
        m = sum(map(X, r)) / n
        return op(X(r[-1]), m), f'종가 {r[-1]:g} · {n}일선 {float(m):.2f}'
    if ty == 'lag':
        a, b = dict(bars(F, x['ticker'])), dict(bars(F, x['vs']))
        both = sorted(d for d in set(a) & set(b) if d >= x['since'])
        if len(both) < 2 or (day(both[0]) - day(x['since'])).days > CLOSE_DAYS or (today - day(both[-1])).days > CLOSE_DAYS:
            raise Unknown('두 종목을 견줄 날이 모자람')
        g = (X(a[both[-1]]) / X(a[both[0]]) - X(b[both[-1]]) / X(b[both[0]])) * 100
        return g <= X(v), f'차이 {float(g):+.1f}%p ({both[0]}부터)'
    if ty == 'eps':
        e = est(F, x, 'eps_trend')
        a, b = num(e.get('current')), num(e.get(f"{int(x['days'])}daysAgo"))
        if a is None or b is None or b == 0:      # 야후는 값이 없던 때를 0으로 적음
            raise Unknown(f"{int(x['days'])}일 전 추정이 없음")
        now = f"{PERIOD[x['period']]} 주당이익 {b:g} → {a:g}"
        if b < 0:      # 적자에서는 %의 뜻이 달라짐 — 적자가 줄면 아님, 커지면 사람이 봄
            if v < 0 <= a - b or a < b and v > 0:      # 나아졌으면 % 는 0 이상, 나빠졌으면 0 아래라 답이 정해지는 때
                return op(0, v), now
            raise Unknown(now + ' (앞 값이 적자라 %로 견줄 수 없음)')
        return op((X(a) - X(b)) / X(b) * 100, X(v)), f'{now} ({(a - b) / b * 100:+.0f}%)'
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
    val = {t: X(q) * X(bars(F, t)[-1][1]) for t, q in rows.items()}
    w = sum(val.get(K(t), 0) for t in x['tickers']) / sum(val.values()) * 100
    return op(w, X(v)), f'비중 {float(w):.1f}% (현금 빼고)'


def judge(b, F):
    """조건 한 줄 → {'ok': True 닿음 | False 아님 | None 못 잼, 'now'}. 못 재는 것이 섞여도 나머지로 답이 정해지면 그 답."""
    bad = shape(b)
    if bad:
        return {'ok': None, 'now': ' · '.join(bad), 'broken': True, 'blind': True}
    if 'verify' not in b:
        d = day(b['hand']['when'])
        return {'ok': F['today'] >= d, 'now': f"{d}에 직접 볼 조건", 'hand': True}
    ors, said, soft = [], [], True
    for g in b['verify']:
        got = []
        for x in g:
            try:
                ok, now = one(x, F)
            except Unknown as e:
                ok, now, soft = None, str(e), soft and isinstance(e, NotYet)
            except Exception as e:  # noqa: BLE001 — 한 줄이 틀려도 나머지 약정은 재야 함
                ok, now, soft = None, f'재다가 멈춤({type(e).__name__})', False
            got.append(ok)
            said.append(now)
        ors.append(False if False in got else None if None in got else True)
    ok = True if True in ors else None if None in ors else False
    return {'ok': ok, 'now': ' / '.join(dict.fromkeys(said)), **({'blind': True} if ok is None and not soft else {})}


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
    def is_open(t, d):
        try:
            return CC.is_open(CC.sym_market(pool_sym(t, hub)), day(d))
        except Exception as e:  # noqa: BLE001 — 쉬는 날인지 모르면 쉬는 날로 치지 않고 못 잰 것으로
            raise Unknown(f'{t} {d}이 쉬는 날인지 알 수 없음') from e

    def last(t):
        """지금쯤이면 종가가 들어와 있어야 할 마지막 거래일."""
        m = CC.sym_market(pool_sym(t, hub))
        for i in range(15):
            d = now.date() - dt.timedelta(days=i)
            if is_open(t, d.isoformat()) and CC.close_ts(m, d) + dt.timedelta(minutes=CC.SETTLE_MIN, hours=LATE_H) <= now:
                return d.isoformat()
        raise Unknown(f'{t}의 마지막 거래일을 알 수 없음')
    return {'today': now.date(), 'open': is_open, 'last': last,
            'bars': got, 'est': e.get('data') or {}, 'est_at': at,
            'axes': (B.load(os.path.join(hub, 'core', 'thesis', 'status.json'), {}) or {}).get('axes') or {},
            'hold': {a: {t: r['qty'] for t, r in v.items()} for a, v in books(L).items()}}


def books(L):
    """장부의 보유 → {계좌: {티커: 줄}}. 티커는 한 모양으로."""
    return {a: {K(t): r for t, r in v.items()} for a, v in B.holdings(L).items()}


def cards(L, held):
    """들고 있는 종목의 약정들 → [(파일 이름, 약정)]. 읽지 못하거나 파일 이름과 다른 티커가 적힌 것은 약정 자리에 None."""
    out, held = [], {K(t) for t in held}
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'why', '*.json'))):
        j, n = B.load(f, None), os.path.basename(f)[:-5]
        if not isinstance(j, dict) or not isinstance(j.get('ticker'), str):
            if not n.startswith('_'):
                out.append((n, None))
        elif K(n) in held and K(j['ticker']) != K(n):
            out.append((n, None))
        elif K(j['ticker']) in held and not n.startswith('_'):
            out.append((n, j))
    return out


def tickers(js, hold):
    s = set()
    for j in js:
        for b in j['breaks'] if isinstance((j or {}).get('breaks'), list) else []:
            for g in (b.get('verify') if isinstance(b, dict) and isinstance(b.get('verify'), list) else []):
                for x in g if isinstance(g, list) else []:
                    if isinstance(x, dict):
                        s |= {x[k] for k in ('ticker', 'vs') if isinstance(x.get(k), str)}
                        if x.get('type') == 'weight' and isinstance(x.get('account'), str):
                            s |= set(hold.get(x.get('account')) or {})
    return s


def measure(L, hub, now, F=None, mem=None):
    """mem = 회차를 넘어 기억할 것(run이 상태 파일에 적음): pairs 계좌와 종목을 처음 본 날('' = 재기 시작할 때부터 있던 것), had 약정을 재던 종목, void 앞날이 적혀 버린 표시."""
    mem = {} if mem is None else mem
    H = books(L)
    held = B.held_tickers(H)
    cs = cards(L, held)
    F = F or facts(L, hub, tickers([j for _, j in cs], H), now)
    pairs, seen = mem.get('pairs'), {}
    for t, x in held.items():
        for a in x:
            seen[f'{a}|{t}'] = (pairs or {}).get(f'{a}|{t}', '' if pairs is None else now.date().isoformat())
    mem.update(pairs={**(pairs or {}), **seen})
    rows, bad, used, lost = [], [], {}, set(mem.get('had') or [])
    for t in sorted(set(held) - {K(j['ticker']) for _, j in cs if j} - {K(n) for n, j in cs if not j}):
        late = [a for a in held[t] if t in lost or not (d := seen[f'{a}|{t}']) or (now.date() - day(d)).days > GRACE_D]
        if late:
            bad.append({'ticker': t, 'why': GONE if t in lost else NONE, 'accounts': late, 'blind': True})
        if len(late) < len(held[t]):      # 새로 산 것이 확인된 계좌만 말미를 줌. 추천을 나눠 사는 중에 막히지 않게
            bad.append({'ticker': t, 'why': f'새로 산 종목에 약정이 없음({GRACE_D}일 안에 적음)', 'accounts': [a for a in held[t] if a not in late]})
    everyone = sorted({a for x in held.values() for a in x})
    for n, j in cs:
        if j is None or not isinstance(j.get('breaks'), list) or not j['breaks']:
            bad.append({'ticker': n, 'why': '약정 파일을 읽지 못하거나 깨지는 조건이 없음', 'blind': True, 'accounts': held.get(K(j['ticker'] if j else n)) or everyone})
            continue
        for b in j['breaks']:
            r = judge(b, F)
            text = b.get('text') if isinstance(b, dict) else ''
            rid = hashlib.sha256(json.dumps([n, text, *[b.get(k) for k in ('verify', 'hand')]] if isinstance(b, dict) else [n, str(b)], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]      # 문장이 같아도 재는 것이 다르면 다른 줄
            used[rid] = used.get(rid, 0) + 1
            rid += f'-{used[rid]}' if used[rid] > 1 else ''
            wrong, mark = handled_error(b, B.stamp(now)), hashlib.sha256(json.dumps([rid, b.get('handled') if isinstance(b, dict) else None], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
            if mark in (mem.get('void') or []):
                wrong = '앞날로 잘못 적었던 handled를 고치지 않음'
            elif wrong and not handled_error(b):      # 앞날이라는 것만 틀림. 그날이 와도 저절로 살아나지 않게 기억함
                mem.setdefault('void', []).append(mark)
            h = b.get('handled') if isinstance(b, dict) and not r.get('broken') and not wrong else None
            rows.append({'id': rid, 'ticker': K(j['ticker']), 'accounts': held[K(j['ticker'])], 'state': j.get('state') or '초안', 'text': text, **r,
                         **({'handled': h} if h and now.date() <= day(h['until']) else {})})
            if r.get('broken'):
                bad.append({'ticker': j['ticker'], 'why': f'{text}: {r["now"]}'})
            if wrong:
                bad.append({'ticker': j['ticker'], 'why': f'{text}: {wrong}'})
    return rows, bad


def hits(L):
    """약정에 닿은 기록 → ([{hit 번호, id 약정, ticker, accounts 그때 들고 있던 계좌, at, text, now, told, done}], 온전한가). 덧붙이기만 하는 파일이라 읽지 못하는 줄이 있거나, 상태 파일에 적어 둔 수보다 줄이 적으면(파일이 사라지거나 잘림) 온전하지 않다."""
    out, whole, p = {}, True, os.path.join(L, *HITS)
    try:
        with open(p, encoding='utf-8') as f:
            for ln in f:
                if ln.strip():
                    x = json.loads(ln)
                    if 'hit' not in x:      # 앞에 적은 줄에 붙는 표시: told 편지를 보냄 · done 협의체가 그 뒤에 다뤄 handled를 적음
                        if set(x) - {'told', 'done', 'at'} or not all(isinstance(x[k], list) and x[k] for k in ('told', 'done') if k in x):
                            raise ValueError('표시 줄의 모양이 다름')
                        if not {'told', 'done'} & set(x):
                            raise ValueError('무엇을 표시하는지 없음')
                        moment(x['at'])
                        for k in ('told', 'done'):
                            for h in x.get(k, []):
                                if after(out[h]['at'], x['at']):
                                    raise ValueError('닿기 전에 다뤘다고 적힘')
                                out[h][k] = True
                    else:
                        if x['hit'] in out or {'told', 'done'} & set(x) or not x['accounts'] or not isinstance(x['accounts'], list) or not all(isinstance(v, str) and v for v in [x['hit'], x['id'], x['ticker'], *x['accounts']]):
                            raise ValueError('줄의 모양이 다르거나 번호가 겹침')
                        moment(x['at'])
                        out[x['hit']] = {**x, 'told': False}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError):
        whole = False
    want = (B.load(os.path.join(L, 'wealth', 'turn', 'pledge_state.json'), {}) or {}).get('hits') or 0
    return list(out.values()), whole and len(out) >= want


V, NONE, GONE = 2, '약정이 없음', '재던 약정 파일이 사라짐'
HITS = ('wealth', 'turn', 'pledge_hits.jsonl')


def answered(mark, h):
    """처리 표시 mark가 닿은 기록 h까지 다룬 것인가. 회의보다 뒤에 닿은 것을 함께 끝내지 않는다."""
    if 'hits' in mark:
        return h['hit'] in mark['hits']
    return after(mark['at'], h['at']) if len(str(mark['at'])) > 10 else day(h['at']) < day(mark['at'])


def track(o, r):
    """앞 상태 o에 이번에 잰 것 r을 이어 붙인다 → (줄, 이번에 새로 닿았나). live = 지금 닿아 있고 아직 다루지 않음."""
    was = o.get('live', False)
    if r['ok'] is None:      # 잠깐 못 잰 사이에 풀린 것으로 보지 않음
        return {**r, 'live': was, **{k: o[k] for k in ('since', 'touch') if o.get(k)}}, False
    r = {**r, 'live': bool(r['ok'] and not r.get('handled')), **({'touch': True} if r['ok'] else {})}
    if r['ok'] and o.get('touch') and o.get('since'):
        r['since'] = o['since']
    return r, r['live'] and not was


def run(L, hub, now=None, dry=False, F=None):
    """재고, 상태를 적고, 새로 닿은 것과 재지 못하는 것을 전략실에 알린다 → (편지로 새로 알릴 닿음들, 고칠 것과 못 잰 것들)."""
    now = now or B.now()
    p = os.path.join(L, 'wealth', 'turn', 'pledge_state.json')
    past = B.load(p, {}) or {}
    if past and past.get('v') != V:      # 앞 모양은 서버에 올라간 적이 없음. 그래도 보이면 짐작해 옮기지 않고 멈춤(triggers.py가 알리고, 매수 안내는 acct.unpledged가 멈춤)
        raise RuntimeError('pledge_state.json이 앞 모양임')
    old = {r['id']: r for r in past.get('rows') or []}
    mem = {k: past[k] for k in ('pairs', 'void', 'had') if k in past}
    mem['had'] = sorted({K(r['ticker']) for r in old.values()} | {K(b['ticker']) for b in past.get('bad') or [] if b.get('blind') and b.get('why') != NONE} | set(mem.get('had') or []))
    rows, bad = measure(L, hub, now, F, mem)
    fresh = []
    said, whole = hits(L)
    for i, r in enumerate(rows):
        rows[i], new = track(old.get(r['id']) or {}, r)
        if new:
            fresh.append({'hit': f"{r['id']}-{now:%Y%m%d%H%M%S%f}", 'at': B.stamp(now), **{k: r[k] for k in ('id', 'ticker', 'accounts', 'text', 'now')}})
        if rows[i].get('touch'):
            rows[i].setdefault('since', B.stamp(now))
        if whole and rows[i].get('live') and not new:      # 닿아 있는 동안 그 종목을 새로 산 계좌에도 따로 한 줄
            told = {a for h in said if h['id'] == r['id'] and not h.get('done') and not after(rows[i].get('since') or h['at'], h['at']) for a in h['accounts']}
            more = [a for a in r['accounts'] if a not in told]
            if more:
                fresh.append({'hit': f"{r['id']}-{now:%Y%m%d%H%M%S%f}", 'at': B.stamp(now), **{k: r[k] for k in ('id', 'ticker', 'text', 'now')}, 'accounts': more})
    dark = [r for r in rows if r.get('blind') and not r.get('broken') and not r.get('handled')]
    new = [h for h in said if not h['told']] + fresh
    if not whole:
        bad.append({'ticker': '', 'why': '닿은 기록(wealth/turn/pledge_hits.jsonl)이 사라졌거나 읽지 못하는 줄이 있음. 깃의 앞 판에 있던 줄을 지금 파일 앞에 붙여 되살림'})
    if not dry:
        for h in fresh:      # 상태보다 먼저 적음. 여기서 멈추면 다음 회차에 한 번 더 적힐 뿐 빠지지 않음
            B.append_jsonl(os.path.join(L, *HITS), h)
        B.write(p, {'v': V, 'at': B.stamp(now), 'rows': rows, 'bad': bad, 'hits': max(past.get('hits') or 0, len(said)) + len(fresh), **mem}, mode=0o644)
        if not whole:
            B.task_file(hub, 'hq', f'자산관리사-약정기록깨짐-{now:%Y%m%d}', B.alarm_body('약정에 닿은 기록이 사라졌거나 깨져 매수 안내를 모두 멈춤', '장부 wealth/turn/pledge_hits.jsonl을 깃의 앞 판과 견줘 빠진 줄을 지금 파일 앞에 붙임', now), now)
        say = '장부 wealth/turn/pledge_state.json'
        if new and whole:      # 공개 편지라 종목 이름은 적지 않음. 편지를 못 쓰면 told가 남지 않아 풀린 뒤에도 다음 회차에 다시 씀
            B.task_file(hub, 'hq', f'자산관리사-약정닿음-{new[0]["hit"]}', B.alarm_body(f'약정 조건 {len(new)}개에 새로 닿음', '장부 wealth/turn/pledge_hits.jsonl의 마지막 줄들을 보고, 숫자를 둘째 원천으로 확인한 뒤 그 계좌의 협의체를 엶(acct_watch.py open). 휴대폰 알림은 나가지 않았고, 사고파는 것은 협의체만 정함. 이미 다룬 조건이면 그 약정 줄에 handled를 적음', now), now)
            B.append_jsonl(os.path.join(L, *HITS), {'told': [h['hit'] for h in new], 'at': B.stamp(now)})
        seen = {r['id']: r['handled'] for r in rows if r.get('handled')}
        over = [h['hit'] for h in said if not h.get('done') and h['id'] in seen and answered(seen[h['id']], h)]
        if over and whole:
            B.append_jsonl(os.path.join(L, *HITS), {'done': over, 'at': B.stamp(now)})
        if bad:
            B.task_file(hub, 'hq', f'자산관리사-약정못잼-{now:%G-W%V}', B.alarm_body(f'고쳐야 할 약정 {len(bad)}개', f'{say}의 bad를 보고 장부 wealth/why/의 그 줄을 채움(모양은 core/wealth/pledges.py 머리)', now), now)
        if dark:
            B.task_file(hub, 'hq', f'자산관리사-약정자료없음-{now:%Y%m%d}', B.alarm_body(f'자료가 없거나 견줄 수 없어 재지 못한 약정 {len(dark)}개', f'{say}에서 blind가 참인 줄의 now를 보고 시세나 이익 추정을 채우거나, 숫자로 견줄 수 없는 것이면 협의체가 직접 보고 handled를 적음. 그동안 그 종목을 든 계좌의 매수 안내는 멈춤', now), now)
    return new, bad + [{'ticker': r['ticker'], 'why': f"{r['text']}: {r['now']}"} for r in dark]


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
