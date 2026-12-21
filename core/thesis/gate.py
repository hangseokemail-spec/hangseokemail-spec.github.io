#!/usr/bin/env python3
"""뇌 로직 일감 7 — 빠른 트랙 '새 문'·고리 강도(로그오즈)·에피소드 Beta 판정·국면 CUSUM·M5 모의
(설계 원본 core/council/2026-12-09-brain/final.md 3-2·3-4·3-5 '다른 층', 10절 앞보기 상한. 결정 D-hq-2026-12-09-4·5)

표준 라이브러리만, 토큰 0. memory.py가 불러 쓴다(밤 재생 fast_test·장기 강도·놓침).

새 문(사전등록 — 결과를 본 뒤 바꾸지 않음)
  1. 대리 계열 500개: 계열마다 AR(1)을 맞춘다 — 수준값 φ ≤ 0.9면 수준에서, 아니면 하루 변화(금리·비율류 차이, 가격류 로그수익)에서.
     φ > 0.9 수준값은 '수준' 변환을 쓰지 않고 변화값으로만 본다.
  2. 사전등록 모든 조합(방향 둘 × 변환(20관측 변화 [+ 수준, φ≤0.9일 때]) × 시차 5·20·40관측 = 1·4·8주)의 최대 |ρ|가
     대리 최대값 분포에서 차지하는 자리 = 가족 p = (1 + #{대리 최대 ≥ 관측 최대}) / (1 + 500).
  3. 두 단계: 그림자 = 가족 p ≤ 0.09(설계 0.10을 M5 뒤 동결 전에 조임) & 최대 조합의 앞·뒤 절반 부호 같음 & 기전·맞수 한 줄(memory.py pending이 지킴)
              공식 = 가족 p ≤ 0.05 & σ(s) ≥ 0.5 & 그림자 6주(memory.py replay가 지킴, 동결 중엔 회차 판정일에만)
  4. 모든 시도는 core/thesis/memory/trials.jsonl(memory.py가 씀). 달별 통과율은 감시만 한다 — '월 통과 ≤ 시도×0.10이면 강등' 줄은
     12/13 GPT 검토 결정 3으로 지움(낮은 통과율을 벌하고 높은 통과율을 허용하던 부등식). 거짓 통과는 M5로만 잰다.
  5. M5 = 문턱 조정에 안 쓴 난수 씨앗(TUNE_SEEDS 밖)으로 사전등록 조합 전체 탐색을 되풀이한 거짓 통과율. 0.09 결정 씨앗(5·6·7)으로 잰 값은
     판정에 쓰지 않는다. 확인용 결과를 본 뒤 문턱을 다시 바꾸면 새 씨앗(USED_SEEDS 밖)으로 다시 잰다.
고리 강도 s = '실제일 확률'의 로그오즈
  s0 = logit(π0): 통계 쌍 0.03 / 판 안 기전 0.10 / 독립 뿌리 둘의 인과 주장 0.15 / 사람이 쓴 고리 0.5. 판과 같은 방향 +0.7, 어긋남 −0.7.
  증거 s += ln BF, BF = min(20, 1/(−e·p·ln p)) — p < 1/e에서만. p ≥ 1/e면 BF = 1(가산 0) — 식을 그대로 쓰면 p=0.99에서 약 37이
  상한 20으로 잘려 약한 결과가 최강 지지가 된다(12/13 GPT 검토 결정 1). 자료 구간이 앞 증거 끝에서 20영업일(28일) 이상 떨어진 것만.
  에피소드(켜짐→lag 지남 1회 = 1건) 적중 s += ln(0.65/p0), 실패 s += ln(0.35/(1−p0)). 감쇠 s ← s0 + (s−s0)·e^(−Δ/τ), τ = 26주.
  판정 Beta(10p0+적중, 10(1−p0)+실패): P(률 > p0) ≥ 0.8 신뢰, < 0.2 쉼, 12건 전 '참고'. ('6주 연속' 쉼 규칙은 폐지 — lines.py 몫)
국면: 고리 예측 오차 CUSUM S = max(0, S + e − 0.5)(적중 e=0, 실패 e=1) > 4, 또는 '늦음' 2주 5건 초과 → regime_flag 4주.

    python3 core/thesis/gate.py m5 [--runs 1000] [--surr 500] [--old 200] [--out core/thesis/memory/m5.json]
    python3 core/thesis/gate.py selftest
"""
import argparse
import datetime as dt
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

N_SURR = 500
LAGS = [5, 20, 40]          # 1·4·8주(관측) — 10절 앞보기 기본 2개월
CHG = 20                    # 변환: 20관측 변화
LEVEL_PHI_MAX = 0.9         # 이 위 수준값은 변화값으로만
P_SHADOW, P_FORMAL = 0.09, 0.05   # 그림자 문턱: 설계 0.10 → M5(12/9 씨앗 5·6, 0.093·0.106)에서 10% 경계라 동결 전 0.09로 조임(씨앗 5·6·7 = 0.083·0.097·0.090)
SHADOW_WEEKS = 6
MONTH_CAP = 0.10            # 감시용 비교 값만(강등에 안 씀 — 결정 3)
TUNE_SEEDS = (5, 6, 7)      # 그림자 문턱 0.09를 정할 때 본 씨앗(12/9) — M5 판정에 쓰지 않음
USED_SEEDS = TUNE_SEEDS + (12,)   # 12 = 12/12 실제 풀 확인(m5_real, 0.088). 문턱을 또 바꾸면 이 밖의 씨앗으로
M5_SEED = 20261213          # 다음 확인용 기본 씨앗(조정에 안 씀)
MIN_N = 8
PI0 = {'stat': 0.03, 'mech': 0.10, 'roots2': 0.15, 'hand': 0.5}
FRAME_ADJ = 0.7
BF_MAX = 20.0
EV_GAP_D = 28               # 20영업일
TAU_D = 182.0               # 26주
HIT_P, MISS_P = 0.65, 0.35
BETA_K = 10.0
BETA_MIN = 12
BETA_TRUST, BETA_REST = 0.8, 0.2
CUSUM_K, CUSUM_H = 0.5, 4.0
LATE_N, LATE_DAYS = 5, 14
REGIME_DAYS = 28


# ── 순위상관 ──
def _ranks(x):
    o = sorted(range(len(x)), key=x.__getitem__)
    r = [0.0] * len(x)
    i, n = 0, len(o)
    while i < n:
        j = i
        xi = x[o[i]]
        while j + 1 < n and x[o[j + 1]] == xi:
            j += 1
        v = (i + j) / 2.0
        for k in range(i, j + 1):
            r[o[k]] = v
        i = j + 1
    return r


def spearman(x, y):
    n = len(x)
    if n < 3:
        return None
    a, b = _ranks(x), _ranks(y)
    m = (n - 1) / 2.0
    sab = saa = sbb = 0.0
    for i in range(n):
        da, db = a[i] - m, b[i] - m
        sab += da * db
        saa += da * da
        sbb += db * db
    if not saa or not sbb:
        return None
    return sab / math.sqrt(saa * sbb)


# ── AR(1) ──
def ar1(xs):
    n = len(xs)
    if n < 10:
        return 0.0, 1.0, 0.0
    m = sum(xs) / n
    d = [v - m for v in xs]
    den = sum(v * v for v in d)
    if not den:
        return 0.0, 0.0, m
    phi = sum(d[i] * d[i - 1] for i in range(1, n)) / den
    phi = max(-0.99, min(0.999, phi))
    res = [d[i] - phi * d[i - 1] for i in range(1, n)]
    sd = math.sqrt(sum(r * r for r in res) / max(1, len(res)))
    return phi, sd, m


def increments(vals, diff):
    if diff:
        return [vals[i] - vals[i - 1] for i in range(1, len(vals))]
    return [math.log(vals[i] / vals[i - 1]) if vals[i] > 0 and vals[i - 1] > 0 else 0.0 for i in range(1, len(vals))]


class Model:
    """대리 계열을 만드는 AR(1) 틀. mode 'level'(수준 AR) | 'incr'(변화 AR을 쌓음)."""

    def __init__(self, vals, diff):
        self.n = len(vals)
        self.diff = diff
        lphi, lsd, lm = ar1(vals)
        self.level_phi = lphi
        if lphi <= LEVEL_PHI_MAX:
            self.mode, self.phi, self.sd, self.m = 'level', lphi, lsd or 1.0, lm
        else:
            inc = increments(vals, diff)
            phi, sd, m = ar1(inc)
            self.mode, self.phi, self.sd, self.m = 'incr', phi, sd or 1e-3, m
        self.v0 = vals[0] if vals else 1.0

    def key(self):
        return (self.mode, round(self.phi * 20) / 20.0, self.n)

    def sample(self, rnd):
        n, phi = self.n, self.phi
        s = self.sd * math.sqrt(max(1e-9, 1 - phi * phi))
        if self.mode == 'level':
            e = rnd.gauss(0, self.sd)
            out = [self.m + e]
            for _ in range(n - 1):
                e = phi * e + rnd.gauss(0, s)
                out.append(self.m + e)
            return out
        e = rnd.gauss(0, self.sd)
        out = [self.v0 if self.v0 else 1.0]
        for _ in range(n - 1):
            e = phi * e + rnd.gauss(0, s)
            inc = self.m + e
            out.append(out[-1] + inc if self.diff else out[-1] * math.exp(inc))
        return out


# ── 조합 틀(날짜 맞춤은 한 번, 값은 갈아 끼움) ──
def _maps(rx, ry, lag, chg=CHG):
    """x 관측 i(i≥chg)마다 (i, j0, j1): y0 = d 이하 마지막 y, y1 = d 뒤 첫 y에서 lag−1 칸 뒤. 시차 절반 간격으로 솎음."""
    out = []
    j0 = -1
    nY = len(ry)
    for i in range(chg, len(rx)):
        d = rx[i][0]
        while j0 + 1 < nY and ry[j0 + 1][0] <= d:
            j0 += 1
        if j0 < 0:
            continue
        yi = j0 + 1
        if yi + lag - 1 >= nY:
            continue
        out.append((i, j0, yi + lag - 1))
    step = max(1, lag // 2)
    return out[::step]


def _xval(v, i, diff, tf, chg=CHG):
    if tf == 'level':
        return v[i]
    b0 = v[i - chg]
    if diff:
        return v[i] - b0
    return (v[i] / b0 - 1) if b0 else None


def _yval(v, j0, j1, diff):
    if diff:
        return v[j1] - v[j0]
    return (v[j1] / v[j0] - 1) if v[j0] else None


class Pair:
    """한 쌍(a, b)의 사전등록 조합 전부. 값 배열(va, vb)을 갈아 끼워 관측·대리 모두 같은 틀로 잰다."""

    def __init__(self, ra, rb, diff_a, diff_b, lags=LAGS):
        self.ra, self.rb, self.da, self.db = ra, rb, diff_a, diff_b
        self.ma, self.mb = Model([v for _, v in ra], diff_a), Model([v for _, v in rb], diff_b)
        self.specs = []   # (방향, 변환, 시차, maps)
        for x, (rx, ry, mx) in (('a', (ra, rb, self.ma)), ('b', (rb, ra, self.mb))):
            tfs = ['chg'] + (['level'] if mx.mode == 'level' else [])
            for lag in lags:
                mp = _maps(rx, ry, lag)
                for tf in tfs:
                    self.specs.append((x, tf, lag, mp))

    def combos(self, va, vb, full=False):
        out = []
        best = 0.0
        for x, tf, lag, mp in self.specs:
            vx, vy, dx, dy = (va, vb, self.da, self.db) if x == 'a' else (vb, va, self.db, self.da)
            xs, ys = [], []
            for i, j0, j1 in mp:
                xv = _xval(vx, i, dx, tf)
                yv = _yval(vy, j0, j1, dy)
                if xv is None or yv is None:
                    continue
                xs.append(xv)
                ys.append(yv)
            if len(xs) < MIN_N:
                if full:
                    out.append({'dir': x, 'tf': tf, 'lag_obs': lag, 'n': len(xs), 'rho': None})
                continue
            r = spearman(xs, ys)
            if r is None:
                continue
            if abs(r) > best:
                best = abs(r)
            if full:
                h = len(xs) // 2
                r1 = spearman(xs[:h], ys[:h]) if h >= 3 else None
                r2 = spearman(xs[h:], ys[h:]) if h >= 3 else None
                out.append({'dir': x, 'tf': tf, 'lag_obs': lag, 'n': len(xs), 'rho': round(r, 4),
                            'half1': None if r1 is None else round(r1, 4), 'half2': None if r2 is None else round(r2, 4)})
        return best, out


_NULL = {}


def null_max(pair, n_surr=N_SURR, seed=20261209, cache_key=None):
    """대리 최대 |ρ| 목록. cache_key가 같으면 다시 쓴다(M5 모의 — 같은 날짜 틀·같은 AR 칸)."""
    if cache_key is not None and cache_key in _NULL:
        return _NULL[cache_key]
    rnd = random.Random(seed)
    out = []
    for _ in range(n_surr):
        sa, sb = pair.ma.sample(rnd), pair.mb.sample(rnd)
        m, _ = pair.combos(sa, sb)
        out.append(m)
    out.sort()
    if cache_key is not None:
        _NULL[cache_key] = out
    return out


def family_p(obs, null):
    ge = len(null) - _bisect_left(null, obs - 1e-12)
    return (1 + ge) / (1 + len(null))


def _bisect_left(a, x):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def test_pair(ra, rb, diff_a, diff_b, n_surr=N_SURR, seed=20261209, cache=False, names=('a', 'b')):
    """새 문 한 번. → dict(verdict '통과'|'탈락'|'표본 부족', p, max_rho, top{…}, stage 'shadow'|None, formal_p_ok)"""
    pair = Pair(ra, rb, diff_a, diff_b)
    obs, cs = pair.combos([v for _, v in ra], [v for _, v in rb], full=True)
    ok = [c for c in cs if c.get('rho') is not None]
    if not ok:
        return {'verdict': '표본 부족', 'why': f'쓸 수 있는 조합 없음(n<{MIN_N})', 'p': None, 'combos': cs,
                'models': {names[0]: pair.ma.mode, names[1]: pair.mb.mode}}
    top = max(ok, key=lambda c: abs(c['rho']))
    # 12/21 고침(제미나이 B-06): 차이 여부·조합마다 쓸 수 있는 표본 수·대리 수·씨앗까지 키에 — 다른 날짜 틀의 대리 분포가 섞이지 않게
    key = ((pair.ma.key(), pair.mb.key(), pair.da, pair.db, n_surr, seed,
            tuple((d, tf, lag, len(mp)) for d, tf, lag, mp in pair.specs)) if cache else None)
    null = null_max(pair, n_surr, seed, key)
    p = family_p(obs, null)
    sg = 1 if top['rho'] > 0 else -1
    halves = top.get('half1') is not None and top.get('half2') is not None and top['half1'] * sg > 0 and top['half2'] * sg > 0
    passed = p <= P_SHADOW and halves
    x, y = (names[0], names[1]) if top['dir'] == 'a' else (names[1], names[0])
    why = (f'가족 p={p:.3f}(조합 {len(ok)}개 최대 |ρ|={abs(top["rho"]):.3f}, 대리 {len(null)}), '
           f'{x}→{y} {top["tf"]} 시차 {top["lag_obs"]}관측, 절반 {"일치" if halves else "어긋남"}')
    return {'verdict': '통과' if passed else '탈락', 'why': why, 'p': round(p, 4), 'max_rho': round(abs(top['rho']), 4),
            'top': dict(top, x=x, y=y), 'sign': '+' if sg > 0 else '-', 'halves': halves, 'n_combos': len(ok),
            'formal_p_ok': p <= P_FORMAL, 'models': {names[0]: [pair.ma.mode, round(pair.ma.phi, 3), round(pair.ma.level_phi, 3)],
                                                     names[1]: [pair.mb.mode, round(pair.mb.phi, 3), round(pair.mb.level_phi, 3)]},
            'n_surr': len(null), 'combos': cs}


# ── 고리 강도(로그오즈) ──
def logit(p):
    p = min(1 - 1e-9, max(1e-9, p))
    return math.log(p / (1 - p))


def sigmoid(s):
    return 1 / (1 + math.exp(-s)) if s > -50 else 0.0


def bf(p):
    if p is None or p <= 0:
        return BF_MAX
    if p >= 1 / math.e:        # 이 위에선 1/(−e·p·ln p) ≤ 1, p→1이면 다시 커져 상한 20에 닿음 — 증거 없음(가산 0, 결정 1)
        return 1.0
    return min(BF_MAX, 1.0 / (-math.e * p * math.log(p)))


def strength_init(kind='stat', frame_dir=0):
    """kind: stat|mech|roots2|hand, frame_dir: +1 판과 같은 방향, −1 어긋남, 0 모름."""
    s0 = logit(PI0[kind]) + FRAME_ADJ * (1 if frame_dir > 0 else -1 if frame_dir < 0 else 0)
    return {'lo0': round(s0, 4), 'lo': round(s0, 4), 'pi0': PI0[kind], 'kind': kind, 'ev': [], 'ep': {'hit': 0, 'miss': 0, 'p0s': []}}


def add_evidence(e, p, day, data_start, data_end=None):
    """자료 구간이 앞 증거 끝 + 28일 이후에 시작할 때만 별개 증거. → 더했으면 True"""
    data_end = data_end or day
    evs = e.setdefault('ev', [])
    if evs:
        last_end = max(x['end'] for x in evs)
        if (dt.date.fromisoformat(data_start) - dt.date.fromisoformat(last_end)).days < EV_GAP_D:
            return False
    b = bf(p)
    e['lo'] = round(e['lo'] + math.log(b), 4)
    evs.append({'day': day, 'p': p, 'lnBF': round(math.log(b), 4), 'start': data_start, 'end': data_end})
    return True


def episode(e, hit, p0, day=None):
    p0 = min(0.95, max(0.05, p0 if p0 is not None else 0.5))
    e['lo'] = round(e['lo'] + (math.log(HIT_P / p0) if hit else math.log(MISS_P / (1 - p0))), 4)
    ep = e.setdefault('ep', {'hit': 0, 'miss': 0, 'p0s': []})
    ep['hit' if hit else 'miss'] += 1
    ep.setdefault('p0s', []).append(round(p0, 3))
    ep['p0s'] = ep['p0s'][-60:]
    if day:
        ep['last'] = day
    e['beta'] = beta_verdict(ep)
    return e


def decay_lo(e, days):
    if days <= 0:
        return e
    e['lo'] = round(e['lo0'] + (e['lo'] - e['lo0']) * math.exp(-days / TAU_D), 4)
    return e


def _betacdf_gt(x, a, b, steps=4000):
    """P(X > x), X ~ Beta(a, b) — 중점 적분(a, b ≥ 0.5 가정)."""
    if x <= 0:
        return 1.0
    if x >= 1:
        return 0.0
    lB = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    h = (1 - x) / steps
    tot = 0.0
    for i in range(steps):
        t = x + (i + 0.5) * h
        tot += math.exp((a - 1) * math.log(t) + (b - 1) * math.log(1 - t) - lB)
    return min(1.0, tot * h)


def beta_verdict(ep):
    h, m = ep.get('hit', 0), ep.get('miss', 0)
    p0s = ep.get('p0s') or [0.5]
    p0 = sum(p0s) / len(p0s)
    pr = _betacdf_gt(p0, BETA_K * p0 + h, BETA_K * (1 - p0) + m)
    n = h + m
    if n < BETA_MIN:
        v = '참고'
    elif pr >= BETA_TRUST:
        v = '신뢰'
    elif pr < BETA_REST:
        v = '쉼'
    else:
        v = '보통'
    return {'n': n, 'hit': h, 'p0': round(p0, 3), 'p_gt_p0': round(pr, 3), 'verdict': v}


# ── 국면 ──
def cusum(state, errs, day):
    """state {'S','flag','since','until'} · errs [0|1 …] → state(고침)."""
    s = float(state.get('S') or 0.0)
    for e in errs:
        s = max(0.0, s + e - CUSUM_K)
    state['S'] = round(s, 3)
    state['updated'] = day
    return state


def regime(state, day, late_14d=None):
    """CUSUM > 4 또는 늦음 2주 5건 초과 → 깃발 4주(그동안 다시 걸려도 늘리지 않음, 끝나면 S=0)."""
    on = state.get('flag') and state.get('until') and day <= state['until']
    if state.get('flag') and not on:
        state.update(flag=False, ended=day, S=0.0)
    why = []
    if (state.get('S') or 0) > CUSUM_H:
        why.append(f'CUSUM {state["S"]} > {CUSUM_H}')
    if late_14d is not None and late_14d > LATE_N:
        why.append(f'늦음 2주 {late_14d}건 > {LATE_N}')
    if why and not on:
        until = (dt.date.fromisoformat(day) + dt.timedelta(days=REGIME_DAYS)).isoformat()
        state.update(flag=True, since=day, until=until, why=why)
    return state


# ── M5 모의: 서로 관계없는 계열 쌍에 새 문·옛 문 ──
def _bdays(end, n):
    d = dt.date.fromisoformat(end)
    out = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return out[::-1]


PHI_RET = [0.0, 0.05, 0.1, 0.2]
PHI_LEV = [0.7, 0.85, 0.95, 0.99]


def _sim_series(rnd, days, kind):
    """kind 'px'(가격 — 로그수익 AR) | 'rate'(금리류 — 수준 AR, 차이로 셈)."""
    n = len(days)
    if kind == 'px':
        phi = rnd.choice(PHI_RET)
        s = 0.015 * math.sqrt(1 - phi * phi)
        e, v, out = 0.0, 100.0, []
        for _ in range(n):
            e = phi * e + rnd.gauss(0, s)
            v *= math.exp(e)
            out.append(v)
    else:
        phi = rnd.choice(PHI_LEV)
        s = 0.1 * math.sqrt(1 - phi * phi)
        e, out = 0.0, []
        for _ in range(n):
            e = phi * e + rnd.gauss(0, s)
            out.append(4.0 + e)
    return list(zip(days, out))


def m5(runs=1000, n_surr=N_SURR, old_runs=200, seed=M5_SEED, today='2026-12-09', log=None):
    """무작위 쌍 runs번 → 새 문 그림자 통과율(가족 p≤문턱 & 절반) · 공식 p 통과율 · 옛 문(NW 1σ 류) 통과율(old_runs번).
    쌍마다 사전등록 조합 전체(변환×대상×시차)의 최대 |ρ|로 한 번 판정 = '전체 탐색' 1회. 판정용(m5_ok)은 TUNE_SEEDS 밖 씨앗만."""
    rnd = random.Random(seed)
    days = _bdays(today, 520)   # 약 2년
    t0 = time.time()
    new_pass = formal = 0
    ps = []
    for k in range(runs):
        ka, kb = rnd.choice(['px', 'px', 'rate']), rnd.choice(['px', 'px', 'rate'])
        ra, rb = _sim_series(rnd, days, ka), _sim_series(rnd, days, kb)
        r = test_pair(ra, rb, ka == 'rate', kb == 'rate', n_surr=n_surr, cache=True, names=('sa', 'sb'))
        if r.get('p') is None:
            continue
        ps.append(r['p'])
        if r['verdict'] == '통과':
            new_pass += 1
            if r['formal_p_ok']:
                formal += 1
        if log and (k + 1) % 100 == 0:
            log(f'  M5 {k + 1}/{runs} — 새 문 통과 {new_pass}, {time.time() - t0:.0f}초, 대리 칸 {len(_NULL)}')
    old = old_gate_rate(old_runs, seed + 1, today) if old_runs else None
    n = len(ps)
    unif = sum(1 for p in ps if p <= P_SHADOW) / n if n else None
    return {'runs': n, 'n_surr': n_surr, 'new_shadow_pass': round(new_pass / n, 4) if n else None,
            'new_formal_p_pass': round(formal / n, 4) if n else None, 'p_le_shadow': round(unif, 4) if unif is not None else None, 'p_shadow': P_SHADOW,
            'old_gate': old, 'cache_cells': len(_NULL), 'sec': round(time.time() - t0, 1), 'seed': seed,
            'ok': (new_pass / n <= 0.10) if (n and seed not in TUNE_SEEDS) else None, 'at': today, 'tuning_seed': seed in TUNE_SEEDS}


def old_gate_rate(runs, seed, today):
    """옛 빠른 트랙(memory.py fast_test_old: 같은 부호 둘·|ρ|≥0.2 & |ρ|>블록 부트스트랩 σ·절반) — 그림자 병행용 비교."""
    sys.path.insert(0, HERE)
    import lines as L
    import memory as M
    rnd = random.Random(seed)
    days = _bdays(today, 520)
    old_fix = L._FIX
    passed = n = 0
    try:
        for _ in range(runs):
            ka, kb = rnd.choice(['px', 'px', 'rate']), rnd.choice(['px', 'px', 'rate'])
            a = 'fred:SA' if ka == 'rate' else 'px:SA'
            b = 'fred:SB' if kb == 'rate' else 'px:SB'
            L._FIX = dict(old_fix or {}, **{a: _sim_series(rnd, days, ka), b: _sim_series(rnd, days, kb)})
            L._RC.clear()
            v = M.fast_test_old(a, b, today)[0]
            if v in ('통과', '탈락'):
                n += 1
                passed += v == '통과'
    finally:
        L._FIX = old_fix
        L._RC.clear()
    return {'runs': n, 'pass': round(passed / n, 4) if n else None}


def m5_rate(doc):
    """M5 결과 두 꼴(m5_real.py의 adopted_p_shadow_0.09.mean · gate.py m5의 new_shadow_pass)을 한 모양으로.
    → {'rate', 'seed'(정수 또는 None), 'tuning'(조정 씨앗이거나 씨앗 모름이면 True), 'runs', 'p_shadow'}. 꼴이 아니면 None."""
    if not isinstance(doc, dict):
        return None
    a = doc.get('adopted_p_shadow_0.09')
    v = a.get('mean') if isinstance(a, dict) else doc.get('new_shadow_pass')
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return None
    sd = doc.get('seed')
    sd = sd if isinstance(sd, int) and not isinstance(sd, bool) else (int(sd) if isinstance(sd, str) and sd.strip().isdigit() else None)
    return {'rate': float(v), 'seed': sd, 'tuning': sd is None or sd in TUNE_SEEDS, 'runs': doc.get('runs'), 'p_shadow': doc.get('p_shadow', P_SHADOW)}


def m5_ok(doc):
    """M5 판정 — 씨앗을 모르거나 문턱 조정에 쓴 씨앗(TUNE_SEEDS)으로 잰 값은 None(보류). 값 ≤ 0.10이면 True."""
    r = m5_rate(doc)
    if r is None or r['tuning']:
        return None
    return r['rate'] <= 0.10


# ── 시험 ──
def selftest():
    rnd = random.Random(11)
    days = _bdays('2026-12-09', 520)
    # 진짜 앞섬: b가 a를 5관측 늦게 따라감 → 통과, p 작음
    sh = [rnd.gauss(0, 0.02) for _ in days]
    a, b = [100.0], [100.0]
    for i in range(1, len(days)):
        a.append(a[-1] * (1 + sh[i]))
        b.append(b[-1] * (1 + (0.9 * sum(sh[max(0, i - 24):i - 4]) / 20 if i >= 5 else 0) + rnd.gauss(0, 0.004)))
    r = test_pair(list(zip(days, a)), list(zip(days, b)), False, False, n_surr=200, names=('px:A', 'px:B'))
    assert r['verdict'] == '통과' and r['p'] <= 0.01 and r['top']['x'] == 'px:A', {k: r[k] for k in ('verdict', 'p', 'why')}
    # 관계없음: 대부분 탈락
    fails = 0
    for k in range(20):
        ra, rb = _sim_series(rnd, days, 'px'), _sim_series(rnd, days, 'rate')
        fails += test_pair(ra, rb, False, True, n_surr=100, cache=True)['verdict'] != '통과'
    assert fails >= 16, fails
    # 12/21 B-06 — 대리 분포 캐시는 대리 수·표본 틀이 다르면 다시 뽑음(전에는 앞 쌍의 분포를 그대로 씀)
    rc1, rc2 = _sim_series(random.Random(5), days, 'px'), _sim_series(random.Random(6), days, 'px')
    assert [test_pair(rc1, rc2, False, False, n_surr=k, cache=True)['n_surr'] for k in (20, 40)] == [20, 40]
    n0 = len(_NULL)
    test_pair(rc1, rc2, False, False, n_surr=40, cache=True)
    assert len(_NULL) == n0                                                                 # 같은 틀이면 다시 씀
    # φ>0.9 수준값은 수준 변환을 쓰지 않음
    lv = _sim_series(random.Random(3), days, 'rate')
    m = Model([v for _, v in lv], True)
    assert (m.mode == 'level') == (m.level_phi <= LEVEL_PHI_MAX)
    # 로그오즈
    e = strength_init('stat', +1)
    assert abs(e['lo'] - (logit(0.03) + 0.7)) < 1e-3
    assert add_evidence(e, 0.002, '2026-01-01', '2024-01-01', '2026-01-01')
    assert not add_evidence(e, 0.002, '2026-01-10', '2024-01-10', '2026-01-10')       # 겹침 — 별개 증거 아님
    assert add_evidence(e, 0.04, '2026-03-01', '2026-02-01', '2026-03-01')
    assert bf(0.5) == 1.0 and bf(1e-6) == BF_MAX
    # 결정 1(12/13): p ≥ 1/e → 가산 0. 시험 p = 0.05·0.5·0.99·1
    assert abs(bf(0.05) - 1 / (math.e * 0.05 * -math.log(0.05))) < 1e-9 and 2.4 < bf(0.05) < 2.5
    assert bf(0.5) == 1.0 and bf(0.99) == 1.0 and bf(1.0) == 1.0 and bf(1 / math.e) == 1.0
    assert math.log(bf(0.99)) == 0.0 and bf(0.99) < bf(0.05) < bf(0.001)                   # 약한 결과가 강한 지지보다 커지지 않음
    assert min(BF_MAX, 1.0 / (-math.e * 0.99 * math.log(0.99))) == BF_MAX                  # 옛 식이면 p=0.99가 상한 20 — 고친 까닭
    assert m5_ok({'seed': 12, 'adopted_p_shadow_0.09': {'mean': 0.088}}) is True and m5_ok({'seed': 6, 'new_shadow_pass': 0.097}) is None
    assert m5_ok({'seed': 20261213, 'new_shadow_pass': 0.12}) is False and m5_ok({'new_shadow_pass': 0.05}) is None   # gate.py 꼴도 읽음 · 씨앗 모름 = 보류
    assert m5_ok({'seed': '6', 'adopted_p_shadow_0.09': {'mean': 0.05}}) is None and m5_rate({'seed': '12', 'new_shadow_pass': 0.05})['seed'] == 12
    lo = e['lo']
    episode(e, True, 0.5)
    assert e['lo'] > lo
    decay_lo(e, 182)
    assert e['lo0'] < e['lo'] < lo + 1
    # Beta
    ep = {'hit': 10, 'miss': 2, 'p0s': [0.5] * 12}
    assert beta_verdict(ep)['verdict'] == '신뢰'
    assert beta_verdict({'hit': 2, 'miss': 10, 'p0s': [0.5] * 12})['verdict'] == '쉼'
    assert beta_verdict({'hit': 5, 'miss': 1, 'p0s': [0.5] * 6})['verdict'] == '참고'
    assert abs(_betacdf_gt(0.5, 3, 3) - 0.5) < 1e-3
    # CUSUM·국면
    st = cusum({}, [1] * 9, '2026-12-20')
    assert st['S'] == 4.5
    regime(st, '2026-12-20')
    assert st['flag'] and st['until'] == '2027-01-17'
    regime(st, '2027-01-18')
    assert not st['flag'] and st['S'] == 0.0
    regime(st, '2027-01-19', late_14d=6)
    assert st['flag']
    print('gate.py selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    m = sub.add_parser('m5')
    m.add_argument('--runs', type=int, default=1000)
    m.add_argument('--surr', type=int, default=N_SURR)
    m.add_argument('--old', type=int, default=200)
    m.add_argument('--seed', type=int, default=M5_SEED)
    m.add_argument('--out')
    sub.add_parser('selftest')
    x = ap.parse_args()
    if x.cmd == 'selftest':
        return selftest()
    r = m5(x.runs, x.surr, x.old, x.seed, log=lambda s: print(s, file=sys.stderr, flush=True))
    print(json.dumps(r, ensure_ascii=False))
    if x.out:
        os.makedirs(os.path.dirname(os.path.abspath(x.out)), exist_ok=True)
        tmp = x.out + '.tmp'                     # 12/21 B-05: 임시 파일 → 바꿔 끼우기(도중에 죽어도 옛 m5.json 그대로)
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(dict(r, _설명='M5 — 서로 관계없는 무작위 쌍에 새 빠른 트랙 문(가족 p≤0.10·절반 일치)과 옛 문을 돌린 거짓 통과율. 문턱 0.10(final.md 5절). core/thesis/gate.py m5'),
                      f, ensure_ascii=False, indent=1)
        os.replace(tmp, x.out)


if __name__ == '__main__':
    main()
