"""새 지표 탐사 20261222 서버 원천 시험 — 사전등록 `20261222-사전등록.md` 그대로.
사용: python3 fasttrack_20261222_server.py <자료 폴더>
  msrc/<YYYY-Mon>.json = {ex:[[CVE, 날짜, 표시]]} · npm_a|b|c.json = npm API · vllm.csv = 날짜,건수 · ncc.json(있으면) = {YYYY-MM: 건수}
통계: core/factors/README.md 5절 지금 문 — AR(1) 대리 500개, 후보마다 18칸(변환 2 × 대상 3 × 시차 3) 최대 |ρ|의 가족 p.
"""
import csv, datetime as dt, json, math, os, random, sys
import numpy as np
from scipy.stats import rankdata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'thesis'))
import gate as G  # noqa: E402

START, SEED = dt.date(2024, 12, 1), 20261222


def px(t):
    """종가 + 배당 → 배당 재투자 로그 지수(날짜 목록, 값)."""
    d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', f'{t}.json')))
    d0 = dt.datetime.strptime(str(d['d0']), '%Y%m%d').date()
    days = [d0 + dt.timedelta(days=int(x)) for x in np.concatenate([[0], np.cumsum(d['dd'])])]
    dv = {dt.datetime.strptime(str(k), '%Y%m%d').date(): v for k, v in d.get('dv', [])}
    lv = [0.0]
    for i in range(1, len(days)):
        lv.append(lv[-1] + math.log((d['c'][i] + dv.get(days[i], 0)) / d['c'][i - 1]))
    return days, np.array(lv)


def rho(x, y):
    a, b = rankdata(x), rankdata(y)
    a, b = a - a.mean(), b - b.mean()
    s = math.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / s) if s else 0.0


def rho_rows(X, y):
    """행마다 rho(X[i], y) — 대리 500개를 한 번에(값은 rho와 같음)."""
    a, b = rankdata(X, axis=1), rankdata(y)
    a, b = a - a.mean(axis=1, keepdims=True), b - b.mean()
    s = np.sqrt((a * a).sum(axis=1) * (b * b).sum())
    return np.divide(a @ b, s, out=np.zeros(len(X)), where=s > 0)


def diff_k(v, k):
    out = np.full(v.shape, np.nan)
    out[..., k:] = v[..., k:] - v[..., :-k]
    return out


def tf_msrc(v):
    s3 = np.full(v.shape, np.nan)
    s3[..., 2:] = v[..., 2:] + v[..., 1:-1] + v[..., :-2]
    return v.astype(float), diff_k(s3, 3)


def run(vals, avail, tfs, targets, lags, diff, post=lambda v: v):
    """vals 원계열, avail 알 수 있는 날(그날 이후 첫 거래일이 신호일)."""
    vals = np.array(vals, float)
    cells = []
    for t in targets:
        days, lv = PX[t]
        arr = np.array([d.toordinal() for d in days])
        pos = np.searchsorted(arr, [a.toordinal() for a in avail])
        for h in lags:
            ok = np.array([i for i in range(len(vals)) if avail[i] >= START and pos[i] + h < len(lv)], int)
            cells.append((t, h, ok, lv[pos[ok] + h] - lv[pos[ok]]))

    def table(v):
        X = tfs(v)
        out = []
        for nm, x in zip('AB', X):
            for t, h, ok, y in cells:
                k = np.isfinite(x[ok])
                out.append((nm, t, h, x[ok][k], y[k]))
        return out
    rows = []
    for nm, t, h, x, y in table(vals):
        m = len(x) // 2
        rows.append({'tf': nm, 'to': t, 'lag': h, 'n': len(x), 'rho': round(rho(x, y), 3),
                     'h1': round(rho(x[:m], y[:m]), 3), 'h2': round(rho(x[m:], y[m:]), 3)})
    model, rnd = G.Model(list(vals), diff), random.Random(SEED)
    S = post(np.array([model.sample(rnd) for _ in range(G.N_SURR)]))
    best = np.zeros(G.N_SURR)
    for x in tfs(S):
        for t, h, ok, y in cells:
            k = np.isfinite(x[0, ok])
            best = np.maximum(best, np.abs(rho_rows(x[:, ok[k]], y[k])))
    null = sorted(best.tolist())
    top = max(rows, key=lambda r: abs(r['rho']))
    p = G.family_p(abs(top['rho']), null)
    half = top['h1'] * top['rho'] > 0 and top['h2'] * top['rho'] > 0
    return {'p': round(p, 4), 'top': top, 'halves': half, 'pass': bool(p <= G.P_SHADOW and half),
            'model': [model.mode, round(model.phi, 3), round(model.level_phi, 3)], 'null_p91': round(null[int(.91 * len(null))], 3), 'rows': rows}


def next_month(d, k):
    m = d.year * 12 + d.month - 1 + k
    return dt.date(m // 12, m % 12 + 1, 1)


def weekly(day):
    """일 값 → 월~일 합의 로그. 신호일은 끝난 뒤 화요일."""
    w = {}
    for d, v in day.items():
        w.setdefault(d - dt.timedelta(days=d.weekday()), []).append(v)
    ks = sorted(k for k in w if len(w[k]) == 7)
    assert all((b - a).days == 7 for a, b in zip(ks, ks[1:])), '빠진 주'
    return [math.log(sum(w[k])) for k in ks], [k + dt.timedelta(days=8) for k in ks]


if __name__ == '__main__':
    D = sys.argv[1]
    PX = {t: px(t) for t in ('CIBR', 'CRWD', 'PANW', 'IGV', 'QQQ', 'NET', 'NVDA', 'SMH', 'ORCL')}
    chg = lambda a, b: (lambda v: (diff_k(v, a), diff_k(v, b)))  # noqa: E731
    CY, res = ['CIBR', 'CRWD', 'PANW'], {'px_end': str(PX['QQQ'][0][-1])}
    M = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    ms = [dt.date(y, m, 1) for y in (2024, 2025, 2026) for m in range(1, 13)][:35]   # 12월은 아직 안 끝남
    v = [len({x[0] for x in json.load(open(f'{D}/msrc/{d.year}-{M[d.month - 1]}.json'))['ex']}) for d in ms]
    res['MSRC'] = run(v, [next_month(d, 1) for d in ms], tf_msrc, CY, (21, 42, 63), True, lambda a: np.clip(np.round(a), 0, None))
    day = {}
    for f in 'abc':
        for r in json.load(open(f'{D}/npm_{f}.json'))['downloads']:
            day[dt.date.fromisoformat(r['day'])] = r['downloads']
    nv, na = weekly(day)
    res['NPMAI'] = run(nv, na, chg(4, 13), ['IGV', 'QQQ', 'NET'], (5, 20, 40), True)
    vv, va = weekly({dt.date.fromisoformat(a): float(b) for a, b in csv.reader(open(f'{D}/vllm.csv'))})
    res['VLLM'] = run(vv, va, chg(4, 13), ['NVDA', 'SMH', 'ORCL'], (5, 20, 40), True)
    a, b = dict(zip(na, nv)), dict(zip(va, vv))
    ks = [k for k in sorted(a) if k in b and k >= START]
    for w in (4, 13):
        g = [k for k in ks if k - dt.timedelta(weeks=w) in a and k - dt.timedelta(weeks=w) in b]
        res[f'corr_npm_vllm_{w}w'] = round(rho([a[k] - a[k - dt.timedelta(weeks=w)] for k in g], [b[k] - b[k - dt.timedelta(weeks=w)] for k in g]), 3)
    if os.path.exists(f'{D}/ncc.json'):
        n = json.load(open(f'{D}/ncc.json'))
        ks = sorted(n)
        ds = [dt.date.fromisoformat(k + '-01') for k in ks]
        assert all(next_month(x, 1) == y for x, y in zip(ds, ds[1:])), 'NCC 빠진 달'
        res['NCC'] = run([math.log(n[k]) for k in ks], [next_month(d, 2) for d in ds], chg(1, 3), CY, (21, 42, 63), True)
    print(json.dumps(res, ensure_ascii=False))
