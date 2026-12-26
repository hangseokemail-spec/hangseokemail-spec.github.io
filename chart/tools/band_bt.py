"""차트 시그널 10단계를 나누는 법 겨루기(2026-12-24 안건 core/council/2026-12-24-chart-bands). 화면·판정은 바꾸지 않고 결과만 적는다.
  python3 band_bt.py <시세 폴더> <결과 JSON>      무거운 계산이라 core/heavy(이름 chart-band-bt)로 돌린다.
화면 모델은 나무 300그루인데 단계 경계는 150그루 모델의 예측으로 정해져 있다(retrain_sepa.py). 같은 자료로 그 영향을 재고,
그날 종목끼리 순위로 나눈 판과 견준다. 경계는 늘 시험하는 해보다 앞선 해의 예측으로만 정한다."""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

import engine as E
import features as F
import model as M
from sell_bt import nw_t

SEEDS = (7, 11, 23)
FIRST, SCORE = 2012, 2015        # 예측을 내기 시작하는 해, 채점을 시작하는 해(경계를 정할 앞선 예측이 세 해는 있어야 함)
RULES = ["now", "fix", "rank", "both"]
DIR = {"매수": 1, "분할매수": .5, "관망": 0, "분할매도": -.5, "매도": -1}      # grade.py와 같다
PER = {"앞-1 2015~2018": (2015, 2018), "앞-2 2019~2022": (2019, 2022), "앞 2015~2022": (2015, 2022), "뒤 2023~": (2023, 2100)}
LAG = 4                          # 5거래일마다 매긴 20거래일 성적이라 네 번이 겹친다


def cuts(p):
    return np.quantile(p, np.linspace(.1, .9, 9))


def step(c, p):
    return np.searchsorted(c, p, side="right") + 1


def predict(ds):
    """해마다 그 전 해까지로만 학습한 점수. 같은 모델의 앞 150그루만 쓴 점수(p150)와 전부 쓴 점수(p300)를 함께 낸다."""
    out = []
    for Y in range(FIRST, ds.date.max().year + 1):
        te, tr = ds[ds.date.dt.year == Y], ds[ds.date < pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=35)]
        if not len(te): continue
        x = te[["date", "t", "r12_1", "r21", "ex20", "up20"]].copy()
        m = M.fit(tr, tr.up20)
        x["p300"], x["p150"] = m.predict(te[M.FEATS]), m.predict(te[M.FEATS], num_iteration=150)
        out.append(x); print(Y, len(te), flush=True)
    return pd.concat(out, ignore_index=True)


def steps(P):
    """규칙마다 단계(1~10)와 다섯 판정을 붙인다."""
    P = P.copy(); y = P.date.dt.year
    for k in RULES: P[k] = 0
    for Y in range(SCORE, y.max() + 1):
        at, past = y == Y, P[y < Y]
        P.loc[at, "now"] = step(cuts(past.p150), P.p300[at])
        P.loc[at, "fix"] = step(cuts(past.p300), P.p300[at])
    P = P[y >= SCORE].copy()
    P["rank"] = np.ceil(P.groupby("date").p300.rank(method="first", pct=True) * 10).clip(1, 10).astype(int)
    P["both"] = np.where((P.fix == 1) & (P["rank"] > 1), 2, P.fix)
    down = ((P.r12_1.fillna(0) < 0) & (P.r21.fillna(0) < 0)).values
    for k in RULES: P["v_" + k] = M.verdict_from(P[k].values, down)
    P["rel"] = P.ex20 - P.groupby("date").ex20.transform("mean")      # 그날 종목 평균과의 차이 = 종목을 고른 몫
    return P


def score(P):
    out = {}
    for name, (a, b) in PER.items():
        g = P[P.date.dt.year.between(a, b)]; res = {}
        for k in RULES:
            v = g["v_" + k]; w = v.map(DIR).astype(float); sell = v == "매도"; share = sell.groupby(g.date).mean()
            many = share.index[share > .5]; h = g[g.date.isin(many)]; day = h.groupby("date").ex20.mean()
            # 절반이 넘는 날이 20거래일(표본 네 번) 넘게 끊기면 다른 때로 센다
            order = {d: i for i, d in enumerate(share.index)}; at = [order[d] for d in many]
            res[k] = {"grade": {x: {"n": int(len(q)), "share": round(len(q) / len(g) * 100, 1), "ex20": round(q.ex20.mean() * 100, 3), "beat": round(q.up20.mean() * 100, 1), "rel": round(q.rel.mean() * 100, 3)} for x, q in g.groupby(v)},
                      "edge": round((w * g.ex20).mean() * 100, 4), "edge_rel": round((w * g.rel).mean() * 100, 4), "per_call": round((w * g.ex20).sum() / w.abs().sum() * 100, 4),
                      "sell_day": nw_t(g[sell].groupby("date").ex20.mean(), LAG), "sell_rel_t": nw_t(g[sell].groupby("date").rel.mean(), LAG),
                      "many": {"days": len(many), "of": len(share), "times": int(sum(i == 0 or at[i] - at[i - 1] > 4 for i in range(len(at)))), "avg_stock": round(day.mean() * 100, 3) if len(day) else None, "t": nw_t(day, LAG)}}
        for k, base in (("fix", "now"), ("rank", "now"), ("rank", "fix"), ("both", "now"), ("both", "fix")):
            d = (g["v_" + k].map(DIR).astype(float) - g["v_" + base].map(DIR).astype(float)) * g.ex20
            day = d.groupby(g.date).mean(); yr = day.groupby(day.index.year).mean()
            res[k][f"vs_{base}"] = {"diff": round(d.mean() * 100, 4), "t": nw_t(day, LAG), "years_up": f"{int((yr > 0).sum())}/{len(yr)}"}
        out[name] = res
    return out


def pick(S):
    """안건에 미리 적은 대로 고른다."""
    e = lambda k, p: S[p][k]["edge"]
    ok = {"fix": (S["뒤 2023~"]["fix"]["vs_now"]["t"] or 0) > -2}
    for k in ("rank", "both"): ok[k] = all(e(k, p) > e("fix", p) for p in ("앞-1 2015~2018", "앞-2 2019~2022", "뒤 2023~"))
    return ok


def main(px, out):
    t0 = time.time()
    uni = json.load(open(os.path.join(E.ROOT, "db", "universe.json")))["list"]
    models, meta = M.load()
    ds, _ = F.build(px, uni, dates="sample", step=5); ds = ds[ds.up20.notna()]
    last, m = F.build(px, uni, dates="last:25")
    res = {"made": pd.Timestamp.now(tz="Asia/Seoul").isoformat(timespec="minutes"), "last": str(ds.date.max().date()), "tickers": int(ds.t.nunique()), "rows": len(ds), "features": len(M.FEATS), "seeds": {}}
    live = last[["date", "t"]].copy(); live["p"] = models["up20"].predict(last[M.FEATS]); live["p150"] = models["up20"].predict(last[M.FEATS], num_iteration=150)
    res["market"] = {str(d.date()): {k: round(float(m[k].loc[d]), 4) for k in ("ew63", "defensive63", "spy_d200", "vix")} for d in m.index[-25:]}
    e = m.ew63[m.index >= "2006-01-01"].dropna(); res["ew63"] = {"over4_pct": round((e > .04).mean() * 100, 2), "over7_pct": round((e > .07).mean() * 100, 2), "by_year": {int(k): int(v) for k, v in (e > .04).groupby(e.index.year).sum().items() if v}}
    for seed in SEEDS:
        M.PARAMS["seed"] = seed
        P = predict(ds); S = steps(P); T = score(S)
        c3, c1 = cuts(P.p300), cuts(P.p150)
        days = {}
        for d, g in live.groupby("date"):
            r = np.ceil(g.p.rank(method="first", pct=True) * 10)
            days[str(d.date())] = {"screen": int((step(np.array(meta["calibration"]["up20"]["cuts"]), g.p) == 1).sum()), "now": int((step(c1, g.p) == 1).sum()), "fix": int((step(c3, g.p) == 1).sum()), "p150": int((step(c1, g.p150) == 1).sum()), "rank": int((r == 1).sum()), "n": len(g)}
        res["seeds"][seed] = {"cuts150": [round(x, 5) for x in c1], "cuts300": [round(x, 5) for x in c3], "pick": pick(T), "table": T, "recent": days,
                              "sell_share_by_year": {k: {int(y): round(float(v) * 100, 1) for y, v in (S["v_" + k] == "매도").groupby(S.date.dt.year).mean().items()} for k in RULES}}
        print(seed, res["seeds"][seed]["pick"], f"{time.time() - t0:.0f}s", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
