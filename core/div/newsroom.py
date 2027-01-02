"""편집국의 자연선택: 몫, 쉬게 하기, 다시 부르기, 새로 뽑기, 소수 의견.

기록 한 줄: {'who','q','week','p','base','y'}
  q 물음 id, week 정수(발행한 주), p 확률, base 과거 비율, y 0/1(끝난 것만, 아니면 None)
물음 종류(방향·급락…)와 기한마다 따로 부른다. 쉬게 하기는 기한 4주 이하의 물음으로만 정한다. 까닭은 RULES.md.
"""
import math
import numpy as np

import ruler

RULE = dict(
    first=26,       # 이만큼 채점된 주가 쌓이기 전에는 아무도 자르지 않는다
    every=13,       # 심사 간격(주)
    horizon=4,      # 겹치는 기한(주)
    line=-2.9,      # 해고선. 실력이 모두 같은 열넷 600벌에서 3년 동안 한 명이라도 억울하게 잘릴 확률 10%
    unfair=.10,     # 실제 기록의 이름을 섞어 해고선을 다시 잴 때 허용할 억울한 해고
    step=.03, fam_floor=.03, cap=.25,   # 몫: 한 번에 움직이는 폭, 자료 묶음의 바닥, 한 사람의 천장
    prior=60.,      # 똑같은 몫 쪽으로 당기는 힘(물음 수로)
    trial=13,       # 점찍은 후보를 새 물음으로 겨루는 주 수
    lone=1.5,       # 소수 의견: 평소 벌어지는 폭의 이 배수
)


def table(recs):
    who = sorted({r['who'] for r in recs})
    qs = sorted({(r['week'], r['q']) for r in recs})
    qi, wi = {q: i for i, q in enumerate(qs)}, {w: i for i, w in enumerate(who)}
    P = np.full((len(qs), len(who)), np.nan)
    b, y = np.full(len(qs), np.nan), np.full(len(qs), np.nan)
    for r in recs:
        i = qi[(r['week'], r['q'])]
        P[i, wi[r['who']]], b[i] = r['p'], r['base']
        y[i] = np.nan if r.get('y') is None else r['y']
    return dict(who=who, week=np.array([q[0] for q in qs]), q=[q[1] for q in qs], P=P, b=b, y=y)


def _cols(t, names):
    return [t['who'].index(k) for k in names]


def weekly(t, team):
    """주 × 기자: 같은 물음에 답한 동료들 '점수의 평균'보다 얼마나 나았나(+가 나음).
    동료의 평균 '의견'과 견주면 실력이 같아도 늘 지므로 쓰지 않는다."""
    ok = np.isfinite(t['y'])
    L = (t['P'][ok][:, _cols(t, team)] - t['y'][ok][:, None]) ** 2
    have = np.isfinite(L)
    n, s = have.sum(1, keepdims=True), np.nansum(L, 1, keepdims=True)
    with np.errstate(all='ignore'):
        d = np.where(have & (n > 1), (s - np.nan_to_num(L)) / np.maximum(n - 1, 1) - L, np.nan)
    wk = t['week'][ok]
    ws = np.array(sorted(set(wk)))
    out = np.full((len(ws), len(team)), np.nan)
    for i, w in enumerate(ws):
        x = d[wk == w]
        c = np.isfinite(x).sum(0)
        out[i] = np.where(c > 0, np.nansum(x, 0) / np.maximum(c, 1), np.nan)
    return ws, out


def zscore(x, horizon):
    """한 사람의 주별 차이 → (주 수, 평균, z). 기한이 겹쳐 이어지는 만큼 오차를 넓힌다."""
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2:
        return n, 0., 0.
    e, h = x - x.mean(), min(max(horizon - 1, 0), n // 3)
    v = (e @ e + 2 * sum((1 - k / (h + 1)) * (e[k:] @ e[:-k]) for k in range(1, h + 1))) / n
    v = max(v, (e @ e) / n * .25) * n / (n - 1)
    return n, float(x.mean()), float(x.mean() / math.sqrt(v / n + 1e-18))


def strict(z, weeks):
    """기록이 짧을수록 더 엄하게 본다."""
    return z / math.sqrt(1 + 52 / max(weeks, 1))


def fire_line(D, rule=RULE, runs=500, seed=0):
    """실제 기록에서 13주 덩어리마다 이름을 섞은 가짜 편집국을 runs벌 만들어, 지금까지와 똑같이 되풀이 심사했을 때
    가장 나쁜 점수가 어디까지 내려가는지 본다. 미리 센 선(rule['line'])보다 느슨해지지는 않는다."""
    r, (W, n), low = np.random.default_rng(seed), D.shape, []
    for _ in range(runs):
        X = D.copy()
        for a in range(0, W, rule['every']):
            X[a:a + rule['every']] = D[a:a + rule['every']][:, r.permutation(n)]
        m = 0.
        for e in range(max(rule['first'], 2), W + 1, rule['every']):
            for j in range(n):
                k, _, z = zscore(X[:e, j], rule['horizon'])
                m = min(m, strict(z, k))
        low.append(m)
    return min(rule['line'], float(np.quantile(low, rule['unfair'])))


def halves(t, team):
    """기록의 앞 절반과 뒤 절반에서 기자 순위가 얼마나 같은가(-1~1). 0 근처면 순위가 아직 실력보다 운이다."""
    ws, D = weekly(t, team)
    h = len(ws) // 2
    if h < 2 or len(team) < 3:
        return None
    a, b = np.nanmean(D[:h], 0), np.nanmean(D[h:], 0)
    ok = np.isfinite(a) & np.isfinite(b)
    r = lambda x: np.argsort(np.argsort(x[ok]))  # noqa: E731
    return round(float(np.corrcoef(r(a), r(b))[0, 1]), 2) if ok.sum() > 2 else None


def rows(t, names, last=None):
    """닮음을 잴 행동 줄. 결과가 나오기 전의 답도 쓴다."""
    use = np.ones(len(t['q']), bool) if last is None else t['week'] > t['week'].max() - last
    out = {}
    for k in names:
        p = t['P'][:, t['who'].index(k)]
        i = np.where(use & np.isfinite(p))[0]
        out[k] = ruler.forecast_row({x: p[x] for x in i}, {x: t['b'][x] for x in i})
    return out


def fair_start(team):
    """채점 전에는 과거 비율까지 모두 똑같은 몫.
    닮은 만큼 몫을 깎아 시작하는 방법은 시험에서 오히려 나빴다(3.4절). 닮은 사람은 입단 시험에서 거른다."""
    eq = round(1. / (len(team) + 1), 4)
    return {**{k: eq for k in team}, 'base': round(1 - eq * len(team), 4)}


def shares(t, now, team, prev=None, seats=None, rule=RULE):
    """몫 = 팀에 보탠 만큼. 과거 비율에서 벗어난 값의 0 이상 회귀를 fair_start 쪽으로 당기고, 한 달에 step만 움직인다.
    바닥은 사람이 아니라 자료 묶음(seats)에 준다. 과거 비율도 늘 한 구성원('base')이다."""
    start = fair_start(team)
    ok = np.isfinite(t['y']) & (t['week'] < now)
    if len(set(t['week'][ok])) < rule['first']:
        return start
    n, j = len(team), _cols(t, team)
    X = np.nan_to_num(t['P'][ok][:, j] - t['b'][ok][:, None])
    r = t['y'][ok] - t['b'][ok]
    s, w0 = max(float((X ** 2).mean()), 1e-9), np.array([start[k] for k in team])
    A, c = X.T @ X + rule['prior'] * s * np.eye(n), X.T @ r + rule['prior'] * s * w0
    w = w0.copy()
    for _ in range(300):
        for i in range(n):
            w[i] = max(0., (c[i] - A[i] @ w + A[i, i] * w[i]) / A[i, i])
    p = np.array([(prev or start).get(k, w0[i]) for i, k in enumerate(team)])
    w = np.clip(np.clip(w, p - rule['step'], p + rule['step']), 0., rule['cap'])
    fam = np.array([(seats or {}).get(k, k) for k in team])
    top = 1 - rule['fam_floor']
    if w.sum() > top:
        w *= top / w.sum()
    for f in set(fam):
        g = fam == f
        if w[g].sum() < rule['fam_floor']:
            w[g] += (rule['fam_floor'] - w[g].sum()) / g.sum()
    if w.sum() > top:
        w *= top / w.sum()
    return {**dict(zip(team, w.round(4).tolist())), 'base': round(float(1 - w.sum()), 4)}


def blend(probs, base, share):
    """내보내는 확률. 답하지 않은 기자의 몫은 과거 비율로 간다."""
    return float(base + sum(share.get(k, 0.) * (p - base) for k, p in probs.items() if p is not None))


def team_loss(t, team, since=None, until=None):
    ok = np.isfinite(t['y'])
    ok &= True if since is None else t['week'] >= since
    ok &= True if until is None else t['week'] < until
    x = t['P'][ok][:, _cols(t, team)]
    c = np.isfinite(x).sum(1)
    m = np.where(c > 0, np.nansum(x, 1) / np.maximum(c, 1), t['b'][ok])
    return t['week'][ok], (m - t['y'][ok]) ** 2


def nominate(t, stay, bench, rule=RULE):
    """뒤에서 채점받던 이 가운데 넣으면 팀 점수가 가장 좋아질 이를 점찍는다. 바로 앉히지 않고 trial로 보낸다."""
    base, out = team_loss(t, stay)[1].mean(), []
    for k in bench:
        if k in t['who'] and len(set(t['week'][np.isfinite(t['y']) & np.isfinite(t['P'][:, t['who'].index(k)])])) >= rule['every']:
            out.append((float(base - team_loss(t, stay + [k])[1].mean()), k))
    out = [x for x in sorted(out, reverse=True) if x[0] > 0]
    return out[0][1] if out else None


def trial(t, stay, old, new, since, rule=RULE):
    """점찍은 뒤의 새 물음에서만, 옛 사람이 앉은 팀과 후보가 앉은 팀을 겨룬다. 돌려줌: 주 수, 교체 이득, z, seat(누가 앉나)"""
    wk, a = team_loss(t, stay + [old], since)
    _, b = team_loss(t, stay + [new], since)
    d = np.array([(a - b)[wk == w].mean() for w in sorted(set(wk))])
    n, m, z = zscore(d, rule['horizon']) if len(d) else (0, 0., 0.)
    return dict(weeks=n, gain=m, z=z, done=n >= rule['trial'], seat=new if n >= rule['trial'] and m > 0 else old)


def blind_spots(t, team, k=5):
    """모두가 함께 크게 틀린 물음. 새 기자는 이 물음들을 다룰 자료나 순서로 짓는다."""
    ok = np.where(np.isfinite(t['y']))[0]
    L = (t['P'][ok][:, _cols(t, team)] - t['y'][ok][:, None]) ** 2
    with np.errstate(all='ignore'):
        best = np.nanmin(np.where(np.isfinite(L), L, np.inf), 1)
    o = np.argsort(-np.where(np.isfinite(best), best, -1))[:k]
    return [dict(q=t['q'][ok[i]], week=int(t['week'][ok[i]]), closest=round(float(best[i]), 3)) for i in o]


def review(t, team, bench, now, last_fire=None, cheats=(), rule=RULE, line=None):
    """석 달에 한 번의 인사.
    돌려줌: rest 바로 쉴 이(과정 위반), weak 뚜렷이 못한 이, nominee 점찍은 후보, why 까닭, scores, line"""
    ws, D = weekly(t, team)
    s = {k: dict(zip(('weeks', 'edge', 'z'), zscore(D[:, i], rule['horizon']))) for i, k in enumerate(team)}
    rest = [k for k in cheats if k in team]
    why, weak = [f'{k}: 과정 위반. 점수와 상관없이 바로 쉼' for k in rest], None
    line = rule['line'] if line is None else line
    if not rest and len(ws) >= rule['first'] and (last_fire is None or now - last_fire >= rule['every']):
        z, k = min((strict(v['z'], v['weeks']), k) for k, v in s.items())
        if z < line:
            weak = k
            why.append(f"{k}: {s[k]['weeks']}주 동안 동료보다 뚜렷이 못함(보정 점수 {z:.1f}, 해고선 {line:.1f})")
    out = rest or ([weak] if weak else [])
    stay = [k for k in team if k not in out]
    nominee = nominate(t, stay, [b for b in bench if b not in out], rule) if out else None
    if not out:
        why.append('아무도 쉬지 않음. 차이가 운으로 설명된다')
    elif nominee:
        why.append(f'{nominee}: 후보로 점찍음. 새 물음 {rule["trial"]}주를 겨룬 뒤 앉힌다')
    else:
        why.append('뒤에 알맞은 이가 없음. 모두가 함께 틀린 물음을 다룰 새 기자를 짓는다')
    return dict(rest=rest, weak=weak, nominee=nominee, spots=blind_spots(t, team) if out and not nominee else [], why=why, scores=s, line=line)


def lone_voices(probs, base, reasons, share, usual, rule=RULE):
    """따로 실을 소수 의견. usual: 같은 종류·기한에서 기자와 합친 값이 평소 벌어지는 폭(확률).
    자기 자료의 까닭(why), 마음을 바꿀 관측(flip), 확인할 날(by), 그때 고칠 확률(then)을 다 적은 것만."""
    m, need = blend(probs, base, share), ('why', 'flip', 'by', 'then')
    out = [dict(who=k, p=p, desk=round(m, 3), **{x: (reasons.get(k) or {}).get(x) for x in need})
           for k, p in probs.items() if p is not None and abs(p - m) >= rule['lone'] * usual]
    return sorted([v for v in out if all(v[x] is not None for x in need)], key=lambda v: -abs(v['p'] - m))


def versus(t, live, other):
    """두 편집국의 점수 견줌. live/other: {물음 줄 번호: 합친 확률}. +면 live가 나음"""
    d = {}
    for i in live:
        if i in other and np.isfinite(t['y'][i]):
            d.setdefault(int(t['week'][i]), []).append((other[i] - t['y'][i]) ** 2 - (live[i] - t['y'][i]) ** 2)
    n, m, z = zscore(np.array([np.mean(d[w]) for w in sorted(d)]), RULE['horizon']) if d else (0, 0., 0.)
    return dict(weeks=n, edge=m, z=z)
