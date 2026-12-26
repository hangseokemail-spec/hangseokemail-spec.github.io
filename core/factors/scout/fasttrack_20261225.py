"""새 지표 탐사 20261225 시험 — 사전등록 `20261225-사전등록.md` 그대로.
사용: python3 fasttrack_20261225.py <자료 폴더>
  d930.json = {"PJM|YYYY-MM-DD": {gas, ng}} (EIA-930 여섯 달 묶음의 하루 합, ng = 값이 있는 시각 수)
  gis.json = {관측월: {pub, ia}} (ERCOT GIS Report 첫 판의 공개일, IA 체결 가스 MW)
틀은 fasttrack_20261222_server.py와 같다(대리 500개, 18칸 최대 |rho|의 가족 p).
"""
import csv, datetime as dt, json, math, os, random, sys
import numpy as np
from scipy.stats import rankdata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'thesis'))
import gate as G  # noqa: E402

START, SEED = dt.date(2024, 12, 1), 20261225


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


if __name__ == '__main__':
    D = sys.argv[1]
    PX = {t: px(t) for t in ('VST', 'NRG', 'XLU', 'GEV', 'PWR', 'ETN')}
    res = {'px_end': str(PX['XLU'][0][-1])}
    w = {}
    for k, v in json.load(open(f'{D}/d930.json')).items():
        if k.startswith('PJM|') and v['ng'] >= 23:   # 서머타임 바뀌는 날은 23시간
            d = dt.date.fromisoformat(k[4:])
            w.setdefault(d - dt.timedelta(days=d.weekday()), []).append(v['gas'])
    ks = sorted(k for k in w if len(w[k]) == 7)
    assert all((b - a).days == 7 for a, b in zip(ks, ks[1:])), '빠진 주'
    lg = [math.log(sum(w[k])) for k in ks]
    res['PJMGAS'] = run([a - b for a, b in zip(lg[52:], lg)], [k + dt.timedelta(days=8) for k in ks[52:]],
                        lambda v: (v, diff_k(v, 4)), ['VST', 'NRG', 'XLU'], (5, 20, 40), True)
    g = json.load(open(f'{D}/gis.json'))
    ms = sorted(g)
    assert all(int(b[:4]) * 12 + int(b[5:]) - int(a[:4]) * 12 - int(a[5:]) == 1 for a, b in zip(ms, ms[1:])), '빠진 달'
    res['ERGIS'] = run([math.log(g[m]['ia']) for m in ms], [dt.date.fromisoformat(g[m]['pub']) + dt.timedelta(days=1) for m in ms],
                       lambda v: (diff_k(v, 1), diff_k(v, 3)), ['GEV', 'PWR', 'ETN'], (21, 42, 63), True)
    print(json.dumps(res, ensure_ascii=False))
