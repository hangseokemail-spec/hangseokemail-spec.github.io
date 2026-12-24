"""차트 시그널 단계 경계 2차 시험(2026-12-24, 아스트라 1차 검증이 요구한 네 가지). 안건 core/council/2026-12-24-chart-bands.
  python3 band_bt2.py <시세 폴더> <결과 JSON>      core/heavy(이름 chart-band-bt2). 화면·판정은 바꾸지 않는다."""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

import band_bt as B
import engine as E
import features as F
import model as M
from sell_bt import nw_t

PER = {"앞 2015~2022": (2015, 2022), "뒤 2023~": (2023, 2100)}
MARKET = [k for k, v in F.FEATURES.items() if v[0] == "시장" and not k.startswith("sec_")]      # 모든 종목이 같은 값을 받는 특징(업종 값은 뺌)


def moved(g):
    """now의 매도를 남는 것과 빠지는 것으로 가르고, 원래 분할매도였던 것과 견준다. 성적은 날짜마다 고르게(day)와 종목마다 고르게(each)."""
    old, new = g.v_now, g.v_fix
    sets = {"남는 매도": (old == "매도") & (new == "매도"), "매도에서 빠짐": (old == "매도") & (new != "매도"), "원래 분할매도": old == "분할매도", "분할매도에서 관망으로": (old == "분할매도") & (new == "관망"),
            "매수·분할매수에서 내려감": old.isin(["매수", "분할매수"]) & (new.map(B.DIR) < old.map(B.DIR)), "now 관망": old == "관망"}
    out, day = {}, {}
    for k, m in sets.items():
        q = g[m]; day[k] = q.groupby("date").rel.mean()
        d = q.groupby("date").ex20.mean()
        out[k] = {"n": len(q), "days": len(d), "each": q.ex20.mean() * 100, "beat": q.up20.mean() * 100, "each_rel": q.rel.mean() * 100, "day": d.mean() * 100, "day_rel": day[k].mean() * 100}
    for a, b in (("매도에서 빠짐", "남는 매도"), ("매도에서 빠짐", "원래 분할매도")):
        d = (day[a] - day[b]).dropna(); out[f"{a} − {b}"] = {"days": len(d), "day": d.mean() * 100, "t": {L: nw_t(d, L) for L in (4, 8, 12)}}
    return out


def versus(g):
    """fix − now 판단 수익의 차이를 날짜마다 고르게 센다."""
    w = {k: g["v_" + k].map(B.DIR).astype(float) for k in ("now", "fix")}
    day = ((w["fix"] - w["now"]) * g.ex20).groupby(g.date).mean()
    one = [day.iloc[i::4] for i in range(4)]
    base = (w["now"] * g.ex20).groupby(g.date).mean().mean() * 100
    return {"now": base, "diff": day.mean() * 100, "t": {L: nw_t(day, L) for L in (4, 8, 12)}, "apart": [{"n": len(x), "diff": x.mean() * 100, "t": x.mean() / x.std(ddof=1) * len(x) ** .5} for x in one]}


def crowd(g, spy):
    """그날 '매도'의 비율에 따라 그 뒤 20거래일. stock = 종목 평균의 수익, spy = S&P 500의 수익, ex = 둘의 차이."""
    out = {}
    for k in ("now", "fix"):
        s = (g["v_" + k] == "매도").groupby(g.date).mean(); ex = g.groupby("date").ex20.mean(); f = spy.reindex(s.index)
        b = pd.cut(s, [-1, .1, 1 / 3, .5, 1], labels=["10% 이하", "10~33%", "33~50%", "50% 초과"])
        out[k] = {x: {"days": int(len(i)), "ex": ex[i].mean() * 100, "ex_plus": (ex[i] > 0).mean() * 100, "spy": f[i].mean() * 100, "spy_plus": (f[i] > 0).mean() * 100, "stock": (ex[i] + f[i]).mean() * 100}
                  for x, i in ((x, b.index[b == x]) for x in b.cat.categories) if len(i)}
    return out


def swap(models, meta, last, m, ds, c300):
    """12/23의 종목 값은 그대로 두고 시장 값만 다른 날의 것으로 바꿔 화면 모델의 '매도'를 센다."""
    day = last.date.max(); now = last[last.date == day]; screen = np.array(meta["calibration"]["up20"]["cuts"])
    def n(x):
        p = models["up20"].predict(x[M.FEATS]); return {"screen": int((B.step(screen, p) == 1).sum()), "fix": int((B.step(c300, p) == 1).sum()), "median": float(np.median(p))}
    cols = [k for k in MARKET if k in M.FEATS]; mk = ds.groupby("date")[cols].first()
    out = {"day": str(day.date()), "n": len(now), "real": n(now), "cols": cols, "one": {}, "other_days": {}}
    for k in cols: out["one"][k] = n(now.assign(**{k: float(mk[k].median())}))          # 하나만 과거의 가운데 값으로
    lastdays = last.groupby("date")[cols].first()
    for d, r in lastdays.iterrows(): out["other_days"][str(d.date())] = n(now.assign(**r.to_dict()))      # 최근 다른 날의 시장 값 전체로
    got = [n(now.assign(**r.to_dict())) for _, r in mk.iloc[::10].iterrows()]            # 2006년부터 과거 날의 시장 값 전체로
    out["history"] = {"days": len(got), **{k: {str(q): float(np.quantile([x[k] for x in got], q)) for q in (.1, .25, .5, .75, .9)} for k in ("screen", "fix")}, "as_many_screen": float(np.mean([x["screen"] >= out["real"]["screen"] for x in got]))}
    d = lastdays.index; a, b = pd.Timestamp("2026-12-01"), pd.Timestamp("2026-12-02")      # 12/1에서 12/2로 넘어가며 무엇이 바꿨나
    if a in d and b in d:
        x = last[last.date == b]
        out["dec2"] = {"real": n(x), "ew63만 12/1 값": n(x.assign(ew63=float(lastdays.ew63[a]))), "시장 값 모두 12/1 값": n(x.assign(**lastdays.loc[a].to_dict())), "12/1 실제": n(last[last.date == a])}
    return out


def verdict(seeds):
    z = [s["moved"]["뒤 2023~"] for s in seeds]; a, k, p = (np.mean([x[n]["day_rel"] for x in z]) for n in ("매도에서 빠짐", "남는 매도", "원래 분할매도"))
    ts = [s["versus"]["뒤 2023~"]["t"][L] for s in seeds for L in (4, 8, 12)]
    near, ok = bool(abs(a - p) < abs(a - k)), all(t is not None and t > -1.65 for t in ts)
    return {"빠짐": a, "남는 매도": k, "원래 분할매도": p, "분할매도에 가까움": near, "t": ts, "t 통과": ok, "fix 추천": near and ok}


def main(px, out):
    t0 = time.time(); uni = json.load(open(os.path.join(E.ROOT, "db", "universe.json")))["list"]
    models, meta = M.load(); ds, m = F.build(px, uni, dates="sample", step=5); ds = ds[ds.up20.notna()]; last, _ = F.build(px, uni, dates="last:25")
    res = {"made": pd.Timestamp.now(tz="Asia/Seoul").isoformat(timespec="minutes"), "last": str(ds.date.max().date()), "seeds": {}}
    for seed in B.SEEDS:
        M.PARAMS["seed"] = seed; P = B.predict(ds); S = B.steps(P); per = {k: S[S.date.dt.year.between(*v)] for k, v in PER.items()}
        if seed == 7: res["swap"] = swap(models, meta, last, m, ds, B.cuts(P.p300))
        res["seeds"][seed] = {"sd": {k: float(P[k].std()) for k in ("p150", "p300")}, "moved": {k: moved(g) for k, g in per.items()}, "versus": {k: versus(g) for k, g in per.items()}, "crowd": {k: crowd(g, m.spy_r20f) for k, g in per.items()}}
        print(seed, f"{time.time() - t0:.0f}s", flush=True)
    res["decide"] = verdict(list(res["seeds"].values()))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float); print(res["decide"]["fix 추천"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
