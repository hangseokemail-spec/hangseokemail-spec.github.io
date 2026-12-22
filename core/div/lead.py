"""앞섬을 재는 자. 먼저 움직였다고 상을 주지 않는다. 먼저, 그리고 맞게 움직인 만큼만 센다.

세 물음에 하나씩:
  early      같은 일을 매주 다시 물었을 때, 결과가 나오기까지 누가 더 일찍 맞는 쪽에 있었나
  followed   남들이 나중에 이 사람 쪽으로 따라왔나 (결과를 기다리지 않고 볼 수 있는 이른 신호. 상은 아님)
  alarms     방아쇠가 켜진 날들이 큰 움직임보다 얼마나 앞섰고, 헛경보는 얼마나 되나
"""
import datetime as dt
import math
import numpy as np

STEP = .10   # 과거 비율에서 이만큼 맞는 쪽으로 옮겨 끝까지 지킨 날을 '안 날'로 본다


def _knew(days, p, base, y, step=STEP):
    """맞는 쪽으로 step 넘게 옮긴 뒤 끝까지 되돌리지 않은 첫날. 없으면 None"""
    s, first = 1 if y else -1, None
    for d, x in zip(days, p):
        if x is not None and s * (x - base) >= step:
            first = d if first is None else first
        elif x is not None:
            first = None
    return first


def early(track, base, y):
    """track: {이름: {날짜: 확률}} 결과가 정해진 한 가지 일을 날마다/주마다 다시 물은 답. y: 0/1
    돌려줌 {이름: {'gain','lead','knew'}}
      gain  날마다의 (동료 점수 평균 - 내 점수)를 모두 더해 날 수로 나눔. 일찍 맞는 쪽에 선 날이 길수록 크다
      lead  동료 가운데 절반이 알기 며칠 전에 알았나(+가 먼저). 동료 절반이 끝내 몰랐으면 결과 나기 전 마지막 답까지로 셈"""
    days = sorted({d for v in track.values() for d in v})
    knew = {k: _knew(days, [v.get(d) for d in days], base, y) for k, v in track.items()}
    out = {}
    for k, v in track.items():
        g = []
        for d in days:
            o = [(u[d] - y) ** 2 for n, u in track.items() if n != k and u.get(d) is not None]
            if v.get(d) is not None and o:
                g.append(np.mean(o) - (v[d] - y) ** 2)
        o = sorted(x for n, x in knew.items() if n != k and x is not None)
        need = math.ceil((len(track) - 1) / 2)
        half = o[need - 1] if need and len(o) >= need else days[-1]
        lead = None if knew[k] is None else (dt.date.fromisoformat(half) - dt.date.fromisoformat(knew[k])).days
        out[k] = dict(gain=round(float(np.mean(g)), 4) if g else 0., lead=lead, knew=knew[k])
    return out


def followed(D, i, h=1):
    """D: 때 × 기자, 과거 비율에서 벗어난 값. i번 기자와 나머지 평균이 벌어진 만큼 h때 뒤 나머지가 따라온 비율과 z.
    나머지가 스스로 제자리로 돌아가는 몫은 뺀다. 둘 다 같은 자료를 늦게 보면 헛것이 나오니 채점에는 쓰지 않는다."""
    r = np.nanmean(np.delete(D, i, 1), 1)
    x, y = (D[:, i] - r)[:-h], r[h:] - r[:-h]
    k = np.isfinite(x + y)
    X, y = np.c_[np.ones(k.sum()), r[:-h][k], x[k]], y[k]
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = X * (y - X @ b)[:, None]
    S = e.T @ e
    for j in range(1, h + 3):
        G = e[j:].T @ e[:-j]
        S += (1 - j / (h + 3)) * (G + G.T)
    V = np.linalg.inv(X.T @ X)
    return float(b[2]), float(b[2] / math.sqrt((V @ S @ V)[2, 2] + 1e-18))


def alarms(fired, moves, n, window, gap=None, runs=2000, seed=0):
    """fired: 방아쇠가 켜진 날의 번호들, moves: 큰 움직임이 시작된 날의 번호들, n: 전체 날 수
    window: 켜진 뒤 며칠 안에 움직이면 맞은 것으로 보나. gap 안에 이어 켜진 것은 한 번으로 센다.
    돌려줌: 켜진 횟수, 맞은 비율(hit), 잡은 움직임 비율(caught), 앞선 날 가운데값(lead), p(아무 날이나 켰을 때도 이만큼 맞을 확률)
    p는 켜진 날들의 간격을 그대로 두고 통째로 빙 돌려 센다. 후보를 m개 시험했으면 p에 m을 곱해 본다."""
    gap, on = window if gap is None else gap, []
    for d in sorted(fired):
        if not on or d - on[-1] > gap:
            on.append(d)
    on, mv = np.array(on, int), np.array(sorted(moves), int)
    if not len(on) or not len(mv):
        return dict(fired=len(on), hit=None, caught=None, lead=None, p=None)

    def hits(a):
        i = np.searchsorted(mv, a, side='right')
        d = np.where(i < len(mv), mv[np.minimum(i, len(mv) - 1)] - a, n)
        return d <= window, d
    ok, d = hits(on)
    r = np.random.default_rng(seed)
    f = [hits(np.sort((on + s) % n))[0].mean() for s in r.integers(0, n, runs)]
    return dict(fired=len(on), hit=round(float(ok.mean()), 3), chance=round(float(np.mean(f)), 3),
                caught=round(float(np.mean([((on < m) & (m - on <= window)).any() for m in mv])), 3),
                lead=float(np.median(d[ok])) if ok.any() else None, p=round((1 + sum(x >= ok.mean() for x in f)) / (runs + 1), 4))
