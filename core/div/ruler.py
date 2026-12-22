"""다양성의 자 — 이름이 아니라 드러난 행동이 얼마나 다른지 잰다. 모든 앱이 함께 쓴다.

어떤 후보든 '행동 줄'(숫자 한 줄)로 바꾸고, 누구나 하는 몫(바탕)을 뺀 뒤 견준다.
  예보     forecast_row  : 물음마다 확률, 바탕 = 과거 비율
  종목 순위 picks_row     : 뽑은 종목, 바탕 = 아무거나 뽑을 비율
  매매 규칙 returns_row   : 날마다 번 돈, 바탕 = 시장
  국면 이름 state_row     : 날마다 부른 이름, 바탕 = 그 이름이 불리는 평소 비율
그다음은 모두 같다: report(줄들) → 닮음 표, 실효 수, 거의 같은 묶음.
"""
import numpy as np

SAME = .8        # 화면에 '거의 같은 묶음'으로 보일 때만 쓴다. 자르거나 합치는 선이 아니다
APART = 1.5      # 남과의 차이가 되풀이 차이의 이 배수는 넘어야 다른 사람이다
MIN_SHARED = 20  # 함께 답한 것이 이보다 적으면 재지 않는다
DAYS = 5         # 닮아서 떨어뜨리려면 서로 다른 날의 자료가 이만큼 있어야 한다
SHARED = 20      # 남과의 거리는 함께 받은 물음이 이만큼은 있어야 잰다
READS = .5       # 의견 가운데 자료에서 나온 몫(follows)의 선. 뒤집은 자료면 두 배


def _logit(p):
    p = np.clip(np.asarray(p, float), .01, .99)
    return np.log(p / (1 - p))


def forecast_row(probs, base):
    """probs, base: {물음 id: 확률}. 바탕이 없는 물음은 뺀다."""
    return {q: float(_logit(p) - _logit(base[q])) for q, p in probs.items() if p is not None and base.get(q) is not None}


def picks_row(picked, universe):
    """picked: 뽑은 종목들, universe: 고를 수 있던 종목 전부."""
    s, u = set(picked), list(universe)
    k = len(s & set(u)) / len(u)
    return {t: (1. if t in s else 0.) - k for t in u}


def returns_row(returns, market):
    """returns, market: {날짜: 수익}. 시장이 만든 몫(기울기까지)을 뺀다."""
    d = [x for x in returns if x in market]
    r, m = np.array([returns[x] for x in d], float), np.array([market[x] for x in d], float)
    v = ((m - m.mean()) ** 2).sum()
    b = ((r - r.mean()) * (m - m.mean())).sum() / v if v > 0 else 0.
    return dict(zip(d, (r - r.mean() - b * (m - m.mean())).tolist()))


def state_row(states, usual):
    """states: {날짜: 이름}, usual: {이름: 평소 비율}."""
    return {(d, n): (1. if s == n else 0.) - usual[n] for d, s in states.items() for n in usual}


def alike(a, b):
    """두 행동 줄의 닮음(-1~1). 함께 답한 것이 적거나 한쪽이 늘 바탕 그대로면 None."""
    k = [x for x in a if x in b]
    if len(k) < MIN_SHARED:
        return None
    x, y = np.array([a[i] for i in k]), np.array([b[i] for i in k])
    if x.std() < 1e-9 or y.std() < 1e-9:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def report(rows):
    """rows: {이름: 행동 줄} → {'names','alike','heads','groups','near'}
    heads  실효 수. 14명이 모두 같으면 1, 모두 남남이면 14
    mean   짝마다의 닮음 평균
    groups SAME보다 닮은 이들을 이은 묶음(보기용)
    near   이름마다 가장 닮은 상대와 그 값
    """
    n = list(rows)
    c = np.eye(len(n))
    for i in range(len(n)):
        for j in range(i):
            v = alike(rows[n[i]], rows[n[j]])
            c[i, j] = c[j, i] = np.nan if v is None else v
    f = np.nan_to_num(c)
    lam = np.clip(np.linalg.eigvalsh(f), 0, None) if len(n) else np.array([])
    heads = float(lam.sum() ** 2 / (lam ** 2).sum()) if len(n) else 0.
    left, groups = set(range(len(n))), []
    while left:
        g, todo = set(), [min(left)]
        while todo:
            i = todo.pop()
            if i in g:
                continue
            g.add(i)
            todo += [j for j in left if j not in g and f[i, j] > SAME]
        left -= g
        groups.append([n[i] for i in sorted(g)])
    near, off = {}, c[np.triu_indices(len(n), 1)]
    off = off[np.isfinite(off)]
    for i, a in enumerate(n):
        o = [(c[i, j], n[j]) for j in range(len(n)) if j != i and np.isfinite(c[i, j])]
        near[a] = (max(o)[1], round(float(max(o)[0]), 3)) if o else None
    return dict(names=n, alike=[[None if not np.isfinite(v) else round(float(v), 3) for v in r] for r in c],
                heads=round(heads, 2), mean=round(float(off.mean()), 3) if len(off) else None, groups=groups, near=near)


def same_answer(states):
    """states: {앱: {날짜: 이름}} → {날짜: 같은 답을 낸 짝의 비율}. 기록이 며칠뿐일 때, 또는 합치기 전후를 견줄 때 쓴다.
    날마다 오르면 보는 눈이 좁아지는 것이다. 이름은 부르기 전에 한 표로 맞춘다(오름세·상승장 → 오름)."""
    out = {}
    for d in sorted({d for s in states.values() for d in s}):
        v = [s[d] for s in states.values() if s.get(d) is not None]
        n = len(v) * (len(v) - 1) / 2
        if n:
            out[d] = round(sum(v[i] == v[j] for i in range(len(v)) for j in range(i)) / n, 3)
    return out


def gap(a, b):
    """두 답의 확률 차이 평균(%p). a, b: {물음: 확률}"""
    k = [q for q in a if q in b and a[q] is not None and b[q] is not None]
    return float(np.mean([abs(a[q] - b[q]) for q in k]) * 100) if k else None


def follows(first, again, swapped, base):
    """의견 가운데 자료에서 나온 몫. base: {물음: 과거 비율}
    자료를 바꿔도 과거 비율에서 같은 쪽으로 같은 만큼 벗어나면 0, 아무 상관 없는 의견이 되면 1, 정반대가 되면 2.
    몇 %p 움직였는지로는 가를 수 없다. 늘 같은 말을 하는 기자도 되풀이가 고르면 두 배는 쉽게 넘는다."""
    k = [q for q in first if all(q in d and d[q] is not None for d in (again, swapped, base)) and first[q] is not None]
    if not k:
        return None
    a, b, c, u = (np.array([float(d[q]) for q in k]) for d in (first, again, swapped, base))
    m = (a + b) / 2
    size = ((m - u) ** 2).mean() + ((c - u) ** 2).mean()
    return float((((m - c) ** 2).mean() - .75 * ((a - b) ** 2).mean()) / size) if size > 1e-9 else 0.


def entry_exam(first, again, swapped, others, base, flipped=False, days=DAYS, rule=None):
    """들어오기 전 시험 셋. first/again 같은 문제지 두 번, swapped 자기 자료를 바꿔 준 답, base 과거 비율,
    others: {이름: 답} 지금 앞자리들의 같은 문제지 답.
    flipped: 다른 날의 자료로 바꿨으면 False(선 0.5), 좋고 나쁨을 뒤집은 자료면 True(선 1.0). 안 읽는 이와 다 읽는 이의 한가운데다.
    다른 날 자료로 떨어졌는데 두 날의 자료가 비슷했을 수 있으므로(retry) 뒤집은 자료로 한 번 더 본다. 거기서도 떨어지면 들이지 않는다.
    같은 사람인지는 상관이 아니라 '되풀이해도 나는 차이보다 더 다른가'로 가린다(닮아도 서로 못 메우는 짝이 있다).
    days는 견준 답이 며칠치 자료에서 나왔는지. 하루치로는 '닮은 눈'과 '그날 같은 쪽을 가리킨 자료'를 가를 수 없어,
    DAYS보다 적으면 닮아 보여도 떨어뜨리지 않고 채점만 하며 기다린다(wait).
    함께 받은 물음이 SHARED보다 적은 자리와는 견주지 않고 unmet에 적는다. 몇 안 되는 물음에서는 둘 다 과거 비율 가까이 있어 늘 닮아 보인다.
    rule: 문제지에 적힌 규칙을 코드로 그대로 돌린 답. 기자의 답이 여기서 APART보다 멀지 않으면 표를 옮겨 적은 것(copies)이라 떨어진다.
    그런 자리는 기자가 아니라 코드로 채점한다.
    자료를 바꿔 움직였다고 실력이 있는 것은 아니다. 실력은 들어온 뒤 blind_twin으로 잰다."""
    noise, move, share = gap(first, again), gap(first, swapped), follows(first, again, swapped, base)
    far = {k: gap(first, v) for k, v in others.items() if sum(q in first and first[q] is not None and v[q] is not None for q in v) >= SHARED}
    near = min(far.items(), key=lambda x: x[1]) if far else None
    n = max(noise or 0., 1.)
    out = dict(noise=noise, move=move, follows=share, near=near, steady=noise is not None and noise <= 4.,
               reads=share is not None and share >= READS * (2 if flipped else 1),
               distinct=near is None or near[1] >= APART * n)
    out['retry'] = not out['reads'] and not flipped
    out['unmet'] = sorted(set(others) - set(far))
    out['wait'] = not out['distinct'] and days < DAYS
    d = gap(first, rule) if rule else None
    out['copies'] = d is not None and d < APART * n
    out['ok'] = out['steady'] and out['reads'] and out['distinct'] and not out['copies']
    return out


def blind_twin(real, shuffled, y):
    """진짜 자료를 준 답과 날짜를 섞은 자료를 준 답의 점수 차이. +면 그 자료가 실력을 보탰다. (평균, z, 개수)"""
    k = [q for q in real if q in shuffled and y.get(q) is not None]
    d = np.array([(shuffled[q] - y[q]) ** 2 - (real[q] - y[q]) ** 2 for q in k])
    if len(d) < 2:
        return dict(edge=0., z=0., n=len(d))
    return dict(edge=float(d.mean()), z=float(d.mean() / (d.std(ddof=1) / len(d) ** .5 + 1e-12)), n=len(d))
