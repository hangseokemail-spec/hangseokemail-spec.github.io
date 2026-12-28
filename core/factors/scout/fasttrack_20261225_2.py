"""새 지표 탐사 20261225 둘째 묶음 시험 — 사전등록 `20261225-사전등록.md`(둘째 묶음) 그대로.
사용: python3 fasttrack_20261225_2.py <허브 폴더> <값 파일 20261226-gpt-새지표-과거값.gpt.json>
틀은 fasttrack_20261225.py와 같다. 다른 곳은 scipy가 없어 순위 함수를 numpy로 쓴 것뿐이다(ERGIS 재현으로 확인).
결과를 보기 전에 정한 것(사전등록에 글자로 없어 앞 틀을 따른 것)
  - 표본: 공개 다음 날이 2024-12-01 이후인 달(README 5절 최근 1~2년, 앞 틀의 START)
  - 1·2·3개월 = 21·42·63거래일, 신호일 = 공개일 뒤 첫 거래일 종가
  - 전년 같은 달 대비·석 달 변화는 로그 차(순위상관이라 % 변화와 같은 답)
  - 두 달이 같은 날 공개되면 앞 틀대로 둘 다 두고, 늦은 달만 남긴 판은 덧붙임으로만 본다
"""
import csv, datetime as dt, json, math, os, random, sys
import numpy as np

ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, 'core', 'thesis'))
import gate as G  # noqa: E402

START, SEED = dt.date(2024, 12, 1), 20261225
TARGETS = {'PCU335311335311': ['GEV', 'ETN', 'PWR'], 'TLPWRCONS': ['GEV', 'ETN', 'PWR'], 'N3045US2': ['GEV', 'VST', 'NRG']}


def rankdata(a, axis=None):
    """scipy rankdata(average)와 같은 값."""
    a = np.asarray(a, float)
    if a.ndim == 2:
        return np.array([rankdata(r) for r in a])
    _, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    end = np.cumsum(cnt)
    return (end - (cnt - 1) / 2.0)[inv]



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


def run(vals, avail, tfs, targets, lags, diff, post=lambda v: v, seed=SEED, keep=None):
    """vals 원계열, avail 알 수 있는 날(그날 이후 첫 거래일이 신호일)."""
    vals = np.array(vals, float)
    cells = []
    for t in targets:
        days, lv = PX[t]
        arr = np.array([d.toordinal() for d in days])
        pos = np.searchsorted(arr, [a.toordinal() for a in avail])
        for h in lags:
            ok = np.array([i for i in range(len(vals)) if avail[i] >= START and (keep is None or i in keep) and pos[i] + h < len(lv)], int)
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
    model, rnd = G.Model(list(vals), diff), random.Random(seed)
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


YOY3 = lambda v: (diff_k(v, 12), diff_k(v, 3))  # A 전년 같은 달 대비, B 석 달 변화
LAGS = (21, 42, 63)

if __name__ == '__main__':
    PX = {t: px(t) for t in ('GEV', 'ETN', 'PWR', 'VST', 'NRG')}
    res = {'px_end': str(PX['ETN'][0][-1])}
    # 틀 확인: 앞 회차 ERGIS가 같은 숫자로 나오는지
    g = json.load(open(os.path.join(ROOT, 'core/factors/scout/20261225-ergis.json')))['rows']
    ms = sorted(g)
    e = run([math.log(g[m]['ia']) for m in ms], [dt.date.fromisoformat(g[m]['pub']) + dt.timedelta(days=1) for m in ms],
            lambda v: (diff_k(v, 1), diff_k(v, 3)), ['GEV', 'PWR', 'ETN'], LAGS, True)
    res['틀확인_ERGIS'] = {'p': e['p'], 'top': e['top']}
    S = {s['id']: s for s in json.load(open(sys.argv[2]))['result']['series']}
    for sid, tg in TARGETS.items():
        v, r = S[sid]['values'], [dt.date.fromisoformat(x) for x in S[sid]['release_dates']]
        assert all(int(b[0][:4]) * 12 + int(b[0][5:]) - int(a[0][:4]) * 12 - int(a[0][5:]) == 1 for a, b in zip(v, v[1:])), '빠진 달'
        assert all(d.isoformat()[:7] > m for (m, _), d in zip(v, r)), '공개일이 관측월보다 앞'
        lg, av = [math.log(x) for _, x in v], [d + dt.timedelta(days=1) for d in r]
        res[sid] = run(lg, av, YOY3, tg, LAGS, True)
        last = {i for i in range(len(r)) if i + 1 == len(r) or r[i + 1] != r[i]}
        if len(last) < len(r):
            a = run(lg, av, YOY3, tg, LAGS, True, keep=last)
            res[sid]['덧붙임_같은날공개는_늦은달만'] = {k: a[k] for k in ('p', 'top', 'halves')}
    print(json.dumps(res, ensure_ascii=False, indent=1))
