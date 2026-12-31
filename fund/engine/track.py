#!/usr/bin/env python3
"""네 방법에 같은 돈을 넣었다면 어땠을지 날마다 잰다. 기준은 fund/SCORING.md에 결과가 나오기 전에 적어 두었다.
  old  가격과 확인 항목만 본 옛 규칙      me  옛 규칙 + 클로드 혼자 통과
  as_  옛 규칙 + 아스트라 혼자 통과       both 공개한 답(두 AI 모두 통과)
record/<날짜>.json만 읽고, 산 가격은 그날부터 처음 열리는 장의 시가다. 시가가 든 시세 풀은 서버에만 있어 다른 곳에서는 회사 수만 센다.
  python3 track.py    track.json을 새로 쓴다"""
import datetime as dt, json, os, random, re, sys, urllib.request, zoneinfo
HERE = os.path.dirname(os.path.abspath(__file__)); FUND = os.path.dirname(HERE)
START, LINE = '2026-12-24', '2027-01-04'   # 회사별 기록을 시작한 날, 네 계좌를 시작하는 날
WAYS = ('old', 'me', 'as_', 'both'); PASS = ['pass'] * 3
CAP, FEE = .05, .001                       # 한 회사에 넣는 몫의 한도와 사고판 금액에서 빼는 비용. 근거가 있는 값이 아니라 결과 전에 정한 가정이다
DRAWS, SEED, MIN = 10000, 20270104, 5      # 옛 기준에서 같은 수를 무작위로 뽑는 횟수, 난수 씨앗, 견주기 시작하는 회사 수
SOFR = HERE + '/sofr.json'                 # 뉴욕 연은 SOFR 지수 {날짜: 지수}. 서버에서만 새로 받는다


def day(now=None):
    """그날의 기록에 붙일 날짜. 미국 동부 오전 9시에 목록을 잠그므로 그 뒤에 낸 답은 다음 날 것이다. 이미 열린 장의 시가로 샀다고 치지 않으려는 것."""
    now = now or dt.datetime.now(dt.timezone.utc); k, e = (now.astimezone(zoneinfo.ZoneInfo(z)) for z in ('Asia/Seoul', 'America/New_York'))
    return (k.date() + dt.timedelta(days=int(e.date() == k.date() and e.hour >= 9))).isoformat()


def picks(v):
    """하루치 기록에서 네 방법이 고른 회사. 옛 어닝콜로 낸 답(a가 old)은 읽지 않은 것으로 친다."""
    out = {w: [] for w in WAYS}
    for t, x in sorted(v.items()):
        if x.get('p') != 'buy' or x.get('est'): continue
        out['old'].append(t); r = x.get('rd') or {}
        if r.get('a') not in (None, 'none', 'old'):
            for w in ('me', 'as_'):
                if r.get(w) == PASS: out[w].append(t)
        if x.get('entry') == 'buy': out['both'].append(t)
    return out


def counts(v):
    p = picks(v); n = {w: len(p[w]) for w in WAYS}
    n['read'] = sum((v[t].get('rd') or {}).get('a') not in (None, 'none', 'old') for t in p['old'])
    return n


def records(folder):
    for f in sorted(os.listdir(folder)):
        if re.fullmatch(r'\d{4}-\d\d-\d\d\.json', f) and f[:10] >= START: yield f[:10], json.load(open(f'{folder}/{f}'))['v']


def bars(tickers):
    """서버 시세 풀의 일봉. 풀이 없으면 None(밖에서 받지 않는다)."""
    hub = os.environ.get('HUB') or os.path.dirname(FUND); sys.path.insert(0, hub + '/core/data')
    import prices
    if not prices.pool_dir(): return None
    return {t: [r for r in b if r['open'] and r['close'] and r['adjclose']] for t, b in prices.get_daily(tickers, since=START, app='fund', allow_fetch=False).items()}


class Px:
    """배당을 다시 넣은 값. 시가는 그날의 조정 비율을 곱해 종가와 같은 자로 맞춘다. 상장폐지 정산금은 settle.json에 적는다."""
    def __init__(s, B, settle):
        s.B = {t: {r['date']: (r['open'] * r['adjclose'] / r['close'], r['adjclose']) for r in b} for t, b in B.items() if b}; s.days = sorted({d for b in s.B.values() for d in b}); s.settle = settle
    def first(s, t, d): return next((x for x in s.days if x >= d and x in s.B.get(t, {})), None)
    def open(s, t, d): return s.B[t][d][0] if d in s.B.get(t, {}) else s.close(t, d)
    def close(s, t, d):
        q = s.settle.get(t); k = [x for x in s.B[t] if x <= d]
        if q and d >= q['d']: return s.B[t][max(k)][1] * q['cash'] / q['last']   # 마지막 종가 last 대신 실제로 받은 돈 cash
        return s.B[t][max(k)][1]


def firsts(R):
    """방법마다 그 회사를 처음 고른 날. 같은 회사가 다시 골라져도 한 번만 센다."""
    F = {w: {} for w in WAYS}
    for d, v in R:
        for w, T in picks(v).items():
            for t in T: F[w].setdefault(t, d)
    return F


def held(F, P):
    """처음 고른 뒤 그대로 갖고 있을 때의 수익."""
    out = {}; last = P.days[-1]
    for w in WAYS:
        X = {t: (d, P.first(t, d)) for t, d in F[w].items() if P.first(t, d)}
        out[w] = {t: dict(d=e, r=round(P.close(t, last) / P.open(t, e) - 1, 4)) for t, (d, e) in X.items()}
    return out


def sofr(fetch=False):
    """SOFR 지수. 받지 못하면 가진 값만 쓴다. 다른 금리로 몰래 바꾸지 않는다."""
    S = json.load(open(SOFR)) if os.path.exists(SOFR) else {}
    if fetch:
        try:
            q = urllib.request.Request(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id=SOFRINDEX&cosd={max(S, default="2026-12-01")}', headers={'User-Agent': 'seoks-macro/1.0'})
            new = {r[0]: float(r[1]) for r in (x.split(',') for x in urllib.request.urlopen(q, timeout=20).read().decode().splitlines()[1:]) if len(r) == 2 and re.fullmatch(r'[\d.]+', r[1])}
            if new: S |= new; json.dump(S, open(SOFR, 'w'), indent=0, sort_keys=True)
        except Exception as e: print('SOFR 지수를 새로 받지 못함:', repr(e))
    return S


class Acct:
    """계좌 하나. 달마다 몫을 다시 맞추고 나머지는 현금으로 둔다."""
    def __init__(s, P, fee, rate): s.P, s.fee, s.rate, s.own, s.cash, s.at, s.traded, s.n = P, fee, rate, {}, 1.0, None, 0.0, 0
    def grow(s, d):   # 현금 이자. 그날까지 발표된 가장 새 지수를 쓴다
        i = max((x for x in s.rate if x <= d), default=None)
        if i: s.cash *= s.rate[i] / s.rate[s.at] if s.at else 1; s.at = i
    def value(s, px): return s.cash + sum(n * px(t) for t, n in s.own.items())
    def rebalance(s, d, T, w):
        px = lambda t: s.P.open(t, d); s.grow(d); V = s.value(px); old = {t: n * px(t) for t, n in s.own.items()}; cost = 0
        for _ in range(20): new = {t: w * (V - cost) for t in T}; gross = sum(abs(new.get(t, 0) - old.get(t, 0)) for t in {*new, *old}); cost = gross * s.fee   # 비용을 뺀 돈으로 몫을 정한다
        s.traded += gross / V; s.n += sum(abs(new.get(t, 0) - old.get(t, 0)) > 1e-12 for t in {*new, *old}); s.own = {t: v / px(t) for t, v in new.items()}; s.cash = V - cost - sum(new.values())
    def close(s, d): s.grow(d); return s.value(lambda t: s.P.close(t, d))


def lucky(T, U, ret, key):
    """옛 기준 U에서 같은 수를 무작위로 DRAWS번 뽑았을 때, T의 평균보다 낮은 결과의 비율(같으면 반). 1에 가까울수록 잘 골랐다."""
    g = random.Random(f'{SEED}-{key}'); U = sorted(U); mean = lambda X: sum(ret[t] for t in sorted(X)) / len(X); me = mean(T); lo = 0.0
    for _ in range(DRAWS): x = mean(g.sample(U, len(T))); lo += 1 if x < me - 1e-12 else .5 if x <= me + 1e-12 else 0
    return round(lo / DRAWS, 4)


def line(R, P, rate=None, done=None):
    """달마다 첫 거래일 시가에 그날의 목록으로 갈아탄다. 한 회사에 최대 CAP, 나머지는 SOFR 이자를 받는 현금이다.
    net 비용을 뺀 성적, gross 빼기 전, zero 이자까지 없는 성적. month는 달마다 같은 주식 몫을 옛 기준 전체에 나눠 넣은 계좌와 견준 것(둘 다 비용 전)."""
    rate = rate or {}; R = list(R); D = [d for d in P.days if d >= LINE]; K = dict(net=(FEE, rate), gross=(0, rate), zero=(FEE, {})); A = {k: {w: Acct(P, *x) for w in WAYS} for k, x in K.items()}
    out = {k: {} for k in K}; M = []; done = {m['d']: m for m in done or [] if m.get('end')}
    heads = [d for i, d in enumerate(D) if i == 0 or d[:7] != D[i - 1][:7]]
    for d in D:
        if d in heads:
            v = next((v for x, v in reversed(R) if x <= d), None); L = {w: [t for t in T if d in P.B.get(t, {})] for w, T in (picks(v) if v else {w: [] for w in WAYS}).items()}
            for w in WAYS:
                for k in K: A[k][w].rebalance(d, L[w], min(CAP, 1 / len(L[w])) if L[w] else 0)
            i = heads.index(d); end = heads[i + 1] if i + 1 < len(heads) else None; m = done.get(d)
            if not m:
                last = end or D[-1]; ret = {t: (P.open(t, end) if end else P.close(t, last)) / P.open(t, d) - 1 for t in {t for T in L.values() for t in T}}
                U = L['old']; m = dict(d=d, end=end, read=counts(v)['read'] if v else 0, of=len(U), w={})
                for w in WAYS[1:]:   # 추천이 없으면 고른 성적은 빈칸
                    T = L[w]; x = dict(n=len(T))
                    if T and U: s = len(T) * min(CAP, 1 / len(T)); r = sum(ret[t] for t in T) / len(T); b = sum(ret[t] for t in U) / len(U); x |= dict(stock=round(s, 4), pick=round(s * r, 5), same=round(s * b, 5)) | (dict(rank=lucky(T, U, ret, f'{w}-{d}')) if MIN <= len(T) < len(U) and set(T) <= set(U) else {})
                    m['w'][w] = x
            M.append(m)
        for k in K: out[k][d] = [round(A[k][w].close(d), 5) for w in WAYS]
    return out, dict(month=M, trades={w: A['net'][w].n for w in WAYS}, traded={w: round(A['net'][w].traded, 4) for w in WAYS}, sofr=max((x for x in rate if D and x <= D[-1]), default=None))


def brief(J):
    """화면에 싣는 요약. acct는 계좌가 시작된 뒤에만: 비용을 뺀 수익, 빼기 전, 이자 없이, 그리고 고른 회사와 같은 몫을 옛 기준 전체에 나눠 넣은 몫의 누적."""
    o = dict(n=J['days'][J['at']], since=J['start'], px=J.get('px'), sum=J.get('sum'), missed=J.get('missed'), rule=J['rule']); L = J.get('line') or {}
    if L.get('net'):
        d = max(L['net']); X = J['acct']; vs = {}
        for w in WAYS[1:]:
            a = b = 1.0; n = 0
            for m in X['month']:
                x = m['w'][w]
                if 'pick' in x: a *= 1 + x['pick']; b *= 1 + x['same']; n += 1
            vs[w] = dict(pick=round(a - 1, 4), same=round(b - 1, 4), one=all(m['w'][w]['n'] == 1 for m in X['month'] if m['w'][w]['n'])) | ({'rank': X['month'][-1]['w'][w]['rank']} if 'rank' in X['month'][-1]['w'][w] else {}) if n else None
        o['acct'] = dict(at=d, since=LINE, sofr=X['sofr'], vs=vs) | {k: {w: round(v - 1, 4) for w, v in zip(WAYS, L[k][d])} for k in ('net', 'gross', 'zero')}
    return o


def wait(R):
    """옛 기준의 후보마다 처음 후보에 든 날, 두 AI의 답이 처음 실린 날, 읽기 전에 후보에서 빠진 날. 읽지 못한 것과 읽고 탈락한 것을 가른다."""
    C = {}
    for d, v in R:
        now = set(picks(v)['old'])
        for t in now | {t for t, c in C.items() if not c.get('read')}:
            if t in now:
                c = C.setdefault(t, dict(since=d)); c.pop('left', None); r = v[t].get('rd') or {}
                if not c.get('read') and r.get('a') not in (None, 'none', 'old'): c |= dict(read=d, call=r.get('call'), a=r['a'])
            else: C[t].setdefault('left', d)
    return C


def summary(H):
    n = len(H); r = [x['r'] for x in H.values()]
    return dict(n=n, mean=round(sum(r) / n, 4) if n else 0.0, big=round(sum(x <= -.3 for x in r) / n, 4) if n else None)


def update(folder=FUND + '/record', out=FUND + '/track.json', B=None, rate=None):
    R = list(records(folder))
    if not R: return None
    F = firsts(R); old = json.load(open(out)) if os.path.exists(out) else {}
    J = dict(start=START, line_start=LINE, at=R[-1][0], days={d: counts(v) for d, v in R}, first=F, cand=wait(R), rule=dict(cap=CAP, fee=FEE, draws=DRAWS, seed=SEED))
    if B is None:
        B = bars(sorted(F['old'].keys() | F['both'].keys())); rate = sofr(fetch=B is not None)
    s = HERE + '/settle.json'; P = Px(B, json.load(open(s)) if os.path.exists(s) else {}) if B else None
    if P and P.days:
        H = held(F, P); S = {w: summary(H[w]) for w in WAYS}; L, X = line(R, P, rate, (old.get('acct') or {}).get('month'))
        lag = (dt.date.fromisoformat(P.days[-1]) - dt.timedelta(days=10)).isoformat()
        # missed: 옛 규칙대로 모두 샀을 때의 평균 수익에서 공개한 답의 평균 수익(추천이 없으면 현금 0)을 뺀 것. 양수면 놓친 수익, 음수면 피한 손실
        J |= dict(px=P.days[-1], held=H, sum=S, missed=round(S['old']['mean'] - S['both']['mean'], 4), line=L, acct=X, halt=sorted(t for t, b in P.B.items() if max(b) < lag and t not in P.settle), nopx=sorted(F['old'].keys() - P.B.keys()))
    else: J |= {k: old[k] for k in ('px', 'held', 'sum', 'missed', 'line', 'acct', 'halt', 'nopx') if k in old}   # 시세 풀이 없는 곳에서는 서버가 잰 값을 그대로 둔다
    json.dump(J, open(out, 'w'), ensure_ascii=False, separators=(',', ':')); return J


if __name__ == '__main__':
    J = update(); print({k: J.get(k) for k in ('at', 'px', 'sum', 'missed')}, J['days'][J['at']])
