#!/usr/bin/env python3
"""네 방법에 같은 돈을 넣었다면 어땠을지 날마다 잰다. 기준은 fund/SCORING.md에 결과가 나오기 전에 적어 두었다.
  old  가격과 확인 항목만 본 옛 규칙      me  옛 규칙 + 클로드 혼자 통과
  as_  옛 규칙 + 아스트라 혼자 통과       both 공개한 답(두 AI 모두 통과)
record/<날짜>.json만 읽고, 산 가격은 그날부터 처음 열리는 장의 시가다. 시가가 든 시세 풀은 서버에만 있어 다른 곳에서는 회사 수만 센다.
  python3 track.py    track.json을 새로 쓴다"""
import datetime as dt, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FUND = os.path.dirname(HERE)
START, LINE = '2026-12-24', '2027-01-04'   # 회사별 기록을 시작한 날, 네 계좌를 시작하는 날
WAYS = ('old', 'me', 'as_', 'both'); PASS = ['pass'] * 3


def picks(v):
    """하루치 기록에서 네 방법이 고른 회사. 옛 어닝콜로 낸 답(a가 old)은 읽지 않은 것으로 친다."""
    out = {w: [] for w in WAYS}
    for t, x in sorted(v.items()):
        if x.get('p') != 'buy': continue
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


def line(R, P):
    """달마다 첫 거래일 시가에 그날의 목록으로 똑같이 나눠 갈아탄다. 목록이 비면 현금(이자 0)."""
    D = [d for d in P.days if d >= LINE]; val = {w: 1.0 for w in WAYS}; own = {w: {} for w in WAYS}; out = {}; turn = {w: 0 for w in WAYS}; R = list(R)
    for i, d in enumerate(D):
        if i == 0 or d[:7] != D[i - 1][:7]:
            v = next((v for x, v in reversed(R) if x <= d), None); L = picks(v) if v else {w: [] for w in WAYS}
            for w in WAYS:
                if own[w]: val[w] = sum(n * P.open(t, d) for t, n in own[w].items())
                T = [t for t in L[w] if d in P.B.get(t, {})]; turn[w] += len(set(T) ^ set(own[w])); own[w] = {t: val[w] / len(T) / P.open(t, d) for t in T}
        for w in WAYS:
            if own[w]: val[w] = sum(n * P.close(t, d) for t, n in own[w].items())
        out[d] = [round(val[w], 5) for w in WAYS]
    return out, turn


def summary(H):
    n = len(H); r = [x['r'] for x in H.values()]
    return dict(n=n, mean=round(sum(r) / n, 4) if n else 0.0, big=round(sum(x <= -.3 for x in r) / n, 4) if n else None)


def update(folder=FUND + '/record', out=FUND + '/track.json', B=None):
    R = list(records(folder))
    if not R: return None
    F = firsts(R); old = json.load(open(out)) if os.path.exists(out) else {}
    J = dict(start=START, line_start=LINE, at=R[-1][0], days={d: counts(v) for d, v in R}, first=F)
    if B is None: B = bars(sorted(F['old'].keys() | F['both'].keys()))
    s = HERE + '/settle.json'; P = Px(B, json.load(open(s)) if os.path.exists(s) else {}) if B else None
    if P and P.days:
        H = held(F, P); S = {w: summary(H[w]) for w in WAYS}; L, turn = line(R, P)
        lag = (dt.date.fromisoformat(P.days[-1]) - dt.timedelta(days=10)).isoformat()
        # missed: 옛 규칙대로 모두 샀을 때의 평균 수익에서 공개한 답의 평균 수익(추천이 없으면 현금 0)을 뺀 것. 양수면 놓친 수익, 음수면 피한 손실
        J |= dict(px=P.days[-1], held=H, sum=S, missed=round(S['old']['mean'] - S['both']['mean'], 4), line=L, turn=turn, halt=sorted(t for t, b in P.B.items() if max(b) < lag and t not in P.settle), nopx=sorted(F['old'].keys() - P.B.keys()))
    else: J |= {k: old[k] for k in ('px', 'held', 'sum', 'missed', 'line', 'turn', 'halt', 'nopx') if k in old}   # 시세 풀이 없는 곳에서는 서버가 잰 값을 그대로 둔다
    json.dump(J, open(out, 'w'), ensure_ascii=False, separators=(',', ':')); return J


if __name__ == '__main__':
    J = update(); print({k: J.get(k) for k in ('at', 'px', 'sum', 'missed')}, J['days'][J['at']])
