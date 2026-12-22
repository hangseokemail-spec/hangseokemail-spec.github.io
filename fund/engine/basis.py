#!/usr/bin/env python3
"""같은 기준의 매출끼리만 견주기 위한 자료 점검. 표준 라이브러리만.

사업을 떼어 낸 회사는 지난 분기를 새 기준으로 다시 공시한다. 처음 낸 값과 다시 낸 값을 섞어 빼거나 견주면 없는 성장·감소가 생긴다.
 - 기준이 바뀐 날(break): 같은 기간 값이 전보다 CUT 넘게 달라져 다시 공시된 날
 - 분기 값마다 어느 기준인지 표시하고, 뺄셈(연간 - 9개월 등)은 같은 기준끼리만 한다. 짝이 없으면 비운다
 - 매출 항목 이름은 한 회사에서 하나만 쓴다(끝날마다 큰 값을 고르면 항목이 섞인다)
입력은 {항목: [[시작, 끝, 값, 공시일, 서식], ...]}. asof를 주면 그날까지 공시된 것만 본다."""
import datetime as dt
import json, os
D = dt.date.fromisoformat
CUT, BIG, FAR = .015, .05, .15     # CUT 넘게 달라지면 서로 빼지 않는다 / BIG 넘게 달라지면 다른 회사처럼 보고 성장률을 견주지 않는다
REV = ['RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'Revenues', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'RevenuesNetOfInterestExpense']
KEEP = 13                # 최근 몇 분기를 남기나
gap = lambda a, b: (D(b) - D(a)).days


def periods(rows, asof):
    P = {}
    for s, e, v, f, form in rows:
        if s is None or v is None or f > asof: continue
        if 330 <= gap(s, e) <= 390 and not form.startswith('10-K'): continue   # 분기보고서에 1년 기간으로 잘못 적힌 값
        P.setdefault((s, e), {})[f] = v
    return {k: sorted(x.items()) for k, x in P.items()}


def breaks(P):
    """기준이 바뀐 날들 [날, 변화율]. 앞서 찾은 날의 전과 후를 견준 차이는 같은 사건으로 보되, 폭이 크게 다르면(FAR) 새 사건이다.
    연간 값이 바뀌었거나 두 기간 이상이 함께 바뀐 보고서만 센다(한 칸만 다르면 잘못 적은 값일 수 있다)."""
    G = {}
    for (s, e), x in P.items():
        for (f1, v1), (f2, v2) in zip(x, x[1:]):
            if v1 > 0 and v2 > 0 and abs(v2 / v1 - 1) > CUT: G.setdefault(f2, []).append((f1, v2 / v1 - 1, 2 if 330 <= gap(s, e) <= 390 else 1))
    B = []
    for f2 in sorted(G):
        known = lambda f1, k: any(f1 < b[0] and abs(k - b[1]) < FAR for b in B)
        if all(known(f1, k) for f1, k, _ in G[f2]) or sum(n for *_, n in G[f2]) < 2: continue
        k = sorted(k for f1, k, _ in G[f2] if not known(f1, k)); B.append([f2, k[len(k) // 2]])
    return B


def quarters(rows, asof='9999-12-31', B=None, neg=False):
    """{분기 끝: (값, 그 값의 공시일, 기준 번호)}. 기준 번호 = 공시일까지 있었던 break 수. 가장 새 기준의 값을 쓴다."""
    P = periods(rows, asof); B = breaks(P) if B is None else B
    basis = lambda f: sum(b[0] <= f for b in B)
    V = {}                                           # (시작, 끝) -> {기준: (값, 공시일)}
    for k, x in P.items():
        for f, v in x: V.setdefault(k, {})[basis(f)] = (v, f)
    q = {}
    def put(e, b, v, f):
        if neg or v > 0: q.setdefault(e, {}).setdefault(b, (v, f))
    for (s, e), m in V.items():
        if 75 <= gap(s, e) <= 105:
            for b, (v, f) in m.items(): put(e, b, v, f)
    by = {}
    for s, e in V: by.setdefault(s, []).append(e)
    for s, L in by.items():
        L.sort()
        for e1, e2 in zip(L, L[1:]):                  # 누적끼리 빼기: 같은 기준만
            if 75 <= gap(e1, e2) <= 105:
                for b in V[s, e1].keys() & V[s, e2].keys(): put(e2, b, V[s, e2][b][0] - V[s, e1][b][0], max(V[s, e2][b][1], V[s, e1][b][1]))
    for _ in (0, 1):                                  # 누적 - 뒤쪽 3개월 = 앞쪽 3개월, 연간 - 세 분기 = 남은 분기
        for (s, e), m in V.items():
            n = round(gap(s, e) / 91.3)
            if n not in (2, 3, 4) or abs(gap(s, e) - n * 91.3) > 16: continue
            for b, (v, f) in m.items():
                got = [k for k in q if s < k <= e and b in q[k]]
                if len(got) != n - 1: continue
                ends = [e] + [k for k in q if s < k < e] + [x for x in {k[1] for k in V} if s < x < e]
                miss = next((x for x in sorted(set(ends)) if all(abs(gap(x, g)) > 40 for g in got)), None)
                if miss: put(miss, b, v - sum(q[k][b][0] for k in got), max([f] + [q[k][b][1] for k in got]))
    return {e: (*m[max(m)], max(m)) for e, m in q.items()}, B


def best_tag(F, tags, asof='9999-12-31'):
    """최근 아홉 분기를 가장 많이 담은 항목 하나. 같으면 큰 쪽(전체 매출)."""
    o = []
    for t in tags:
        if not F.get(t): continue
        q, B = quarters(F[t], asof)
        if q: o.append((t, q, B))
    if not o: return None
    last = max(max(q) for _, q, _ in o); near = lambda q: [e for e in q if gap(e, last) < 760]
    return max(o, key=lambda x: (len(near(x[1])), sum(x[1][e][0] for e in near(x[1]))))


def snap(F, at, asof='9999-12-31'):
    """한 회사의 최근 분기를 같은 기준으로: {at, tag, brk: 큰 break 날, q: {끝: [매출, 영업이익, 매출총이익, 옛 기준인가]}}. 못 만든 분기는 넣지 않는다."""
    x = best_tag(F, REV, asof)
    if not x: return None
    tag, q, B = x; big = [n for n, b in enumerate(B) if abs(b[1]) > BIG]; old = lambda n: any(n <= k for k in big)
    other = {k: quarters(F.get(t, []), asof, B, True)[0] for k, t in (('oi', 'OperatingIncomeLoss'), ('gp', 'GrossProfit'))}
    o = {}
    for e in sorted(q)[-KEEP:]:
        g = lambda k: other[k][e][0] if e in other[k] and other[k][e][2] == q[e][2] else None
        o[e] = [q[e][0], g('oi'), g('gp'), int(old(q[e][2]))]
    return dict(at=at, tag=tag, brk=[B[n][0] for n in big if B[n][0] >= min(o)], q=o)


def convert(cf):
    """SEC companyfacts 응답 → 이 파일이 읽는 모양"""
    g = (cf.get('facts') or {}).get('us-gaap') or {}; o = {}
    for t in REV + ['OperatingIncomeLoss', 'GrossProfit']:
        L = (g.get(t) or {}).get('units', {}).get('USD') or []
        if L: o[t] = [[x.get('start'), x['end'], x.get('val'), x['filed'], x.get('form') or ''] for x in L if (x.get('form') or '')[:4] in ('10-Q', '10-K')]
    return o


if __name__ == '__main__':   # python3 basis.py <facts 폴더> <나갈 파일> 티커...
    import gzip, sys
    d, out, T = sys.argv[1], sys.argv[2], sys.argv[3:]; o = {}
    for t in T:
        p = f'{d}/{t}.json.gz'
        if os.path.exists(p):
            j = json.load(gzip.open(p)); s = snap(j['facts'], j['at'][:10])
            if s: o[t] = s
    json.dump(dict(src='SEC EDGAR companyfacts', t=o), open(out, 'w'), separators=(',', ':')); print(len(o), '곳')
