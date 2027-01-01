"""저절로 긋는 지지선과 저항선(1/1 석스님 "finviz처럼 이런 지지선 그려줄 수 있어?").

보는 그림이고 사고파는 점수에는 넣지 않는다. 그날까지의 값만 쓴다.
- 고점과 저점은 앞뒤 5거래일 가운데 가장 높거나 낮은 날. 5거래일이 지나야 확인된 것으로 친다.
- 기운 선은 고점끼리(저항), 저점끼리(지지) 둘을 이은 것. 셋 이상 닿아야 긋고, 종가가 하루 변동 폭보다 더 넘어서면 지운다.
- 가로선은 고점과 저점이 셋 이상 모인 값. 마지막으로 뚫린 뒤에 닿은 것만 센다.
- 하루씩 차례로 셈해, 그은 선은 깨지거나 두 번 이상 더 닿은 선이 나올 때까지 바꾸지 않는다.
"""
W, NEAR, GAP = 5, .15, 15   # 세 번 이상 닿은 선만 긋는다. 확인에 드는 날, 지금 값에서 이보다 멀면 안 그음, 이은 두 점의 가장 짧은 간격


def pivots(h, l):
    n = len(h)
    top = [i for i in range(W, n - W) if h[i] == max(h[i - W:i + W + 1]) and h[i] > max(h[i - W:i])]
    low = [i for i in range(W, n - W) if l[i] == min(l[i - W:i + W + 1]) and l[i] < min(l[i - W:i])]
    return top, low


def width(h, l, c, n=14):
    """하루에 움직이는 폭의 반. 그날까지의 평균."""
    tr, out = [h[0] - l[0]], []
    for i in range(1, len(c)):
        tr.append(max(h[i], c[i - 1]) - min(l[i], c[i - 1]))
    for i in range(len(c)):
        w = tr[max(0, i - n + 1):i + 1]
        out.append(sum(w) / len(w) / 2)
    return out


def slanted(P, v, c, tol, up):
    """→ [(태어난 날, 깨진 날, 첫 점, 둘째 점, 하루 기울기, 닿은 점들)]. up이면 저항(고점)."""
    n, s, out = len(c), 1 if up else -1, []
    for a, i in enumerate(P):
        for j in P[a + 1:]:
            if j - i < GAP:
                continue
            k, t = (v[j] - v[i]) / (j - i), tol[j]
            born, end = j + W, n
            for d in range(i + 1, n):
                if s * (c[d] - v[i] - k * (d - i)) > 2 * tol[d]:
                    end = d
                    break
            if end > born:
                out.append((born, end, i, j, k, [p for p in P if p >= i and abs(v[p] - v[i] - k * (p - i)) <= t]))
    return out


def follow(C, v, c):
    """하루씩 따라가며 선 하나를 고른다."""
    now = None
    for d in range(W, len(c)):
        live = [(sum(p + W <= d for p in x[5]), x) for x in C if x[0] <= d < x[1] and abs((v[x[2]] + x[4] * (d - x[2])) / c[d] - 1) <= NEAR]
        if now and not any(x is now for _, x in live):
            now = None
        if live:
            had = next((n for n, x in live if x is now), 0)
            n, _, _, x = max(((n, max(p for p in x[5] if p + W <= d), x[3] - x[2], x) for n, x in live), key=lambda q: q[:3])
            if n >= 3 and (not now or n >= had + 2):
                now = x
    return now


def flat(H, L, h, l, c, tol):
    """가로선. 지금 값 위와 아래에 하나씩까지."""
    P = sorted([(i, h[i]) for i in H] + [(i, l[i]) for i in L])
    now = {1: None, -1: None}
    for d in range(W, len(c)):
        seen = [p for p in P if p[0] + W <= d]
        fresh = bool(seen) and seen[-1][0] + W == d
        for s in now:
            if now[s] and (s * (c[d] - now[s][0]) > 2 * tol[d] or abs(now[s][0] / c[d] - 1) > NEAR):
                now[s] = None
            if now[s] and not fresh:
                continue
            best = None
            for _, lv in seen:
                if s * (lv - c[d]) <= 0 or abs(lv / c[d] - 1) > NEAR:
                    continue
                # 종가가 마지막으로 이 값을 뚫은 뒤에 닿은 점만 센다. 뚫린 선이 옛 점 덕에 되살아나지 않게
                cut = next((j for j in range(d, -1, -1) if s * (c[j] - lv) > 2 * tol[j]), -1)
                T = [p for p in seen if p[0] > cut and abs(p[1] - lv) <= tol[d]]
                if len(T) >= 3 and (best is None or (len(T), -abs(lv - c[d])) > (len(best[1]), -abs(best[0] - c[d]))):
                    best = (lv, T)
            if best and (not now[s] or len(best[1]) >= len(now[s][1]) + 2):
                now[s] = best
    return now


def lines(t, h, l, c):
    """→ [[갈래 r|s, 모양 slope|flat, 첫날, 첫 값, 마지막 날의 값, [닿은 날들]]]"""
    if len(c) < 60:
        return []
    H, L = pivots(h, l)
    tol, out, e = width(h, l, c), [], len(c) - 1
    for kind, P, v in (('r', H, h), ('s', L, l)):
        x = follow(slanted(P, v, c, tol, kind == 'r'), v, c)
        if x:
            out.append([kind, 'slope', t[x[2]], round(v[x[2]], 2), round(v[x[2]] + x[4] * (e - x[2]), 2), [t[p] for p in x[5]]])
    for s, x in flat(H, L, h, l, c, tol).items():
        k = 'r' if s > 0 else 's'
        if x and not any(q[0] == k and abs(q[4] - x[0]) <= 2 * tol[-1] for q in out):   # 기운 선과 거의 같은 자리면 하나만
            out.append([k, 'flat', t[x[1][0][0]], round(x[0], 2), round(x[0], 2), [t[p[0]] for p in x[1]]])
    return out
