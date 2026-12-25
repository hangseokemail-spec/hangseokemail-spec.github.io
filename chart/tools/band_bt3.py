"""차트 시그널 매도 쏠림 3차 겨루기(2026-12-25). 시장 값을 자르는 판, 시장 값을 빼고 종목 순위로 나누는 판, 경계를 같은 모델로 맞춘 판.
규칙 core/b/results/20261225/노선도-차트-매도쏠림과-단계경계-규칙.md (성적을 보기 전에 커밋). 화면에 나가는 모델과 자료는 읽기만 한다.
  python3 fetch.py <시세 폴더> --full
  python3 band_bt3.py selftest
  python3 band_bt3.py data  <시세 폴더> <작업 폴더>          특징 표(5거래일마다 + 최근 275거래일 매일)
  python3 band_bt3.py fit   <작업 폴더> <raw|clip|nomkt> <씨앗>   해마다 학습해 예측을 남긴다. 끊기면 남은 해부터 잇는다
  python3 band_bt3.py score <작업 폴더> <결과 JSON>
  python3 band_bt3.py show  <결과 JSON>                      표로 찍는다
  python3 band_bt3.py extra <작업 폴더>                       성적을 본 뒤에 더한 풀이(합격 여부에 쓰지 않음)
"""
import json
import os
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import features as F
import model as M
from sell_bt import nw_t

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = (7, 11, 23)
FIRST, SCORE, HZN = 2012, 2015, 20
GAP = 35                          # 달력일. 20거래일(최대 31일 안팎)보다 길다 — gap_ok가 실제 거래일로 확인
DIR = {"매수": 1, "분할매수": .5, "관망": 0, "분할매도": -.5, "매도": -1}
MARKET = [k for k, v in F.FEATURES.items() if v[0] == "시장"]
# 이름 → (모델, 점수 칸, 경계를 정한 점수 칸 또는 "rank")
RULES = {"now": ("raw", "p300", "p150"), "same": ("raw", "p300", "p300"),
         "cut_in": ("raw", "c300", "p150"), "clip_150": ("clip", "p300", "p150"), "clip": ("clip", "p300", "p300"),
         "nomkt_rank": ("nomkt", "p300", "rank"), "nomkt": ("nomkt", "p300", "p300"), "rank": ("raw", "p300", "rank")}
TEST = ("2023-01-01", "2100-01-01")
BLOCKS = {"앞 2015~2022": ("2015-01-01", "2023-01-01"), "시험 2023~": TEST}
BLOCKS.update({f"{a}~{a + 1}": (f"{a}-01-01", f"{a + 2}-01-01") for a in range(2015, 2027, 2)})


def feats(kind):
    return [k for k in M.FEATS if kind != "nomkt" or k not in MARKET]


def bounds(tr):
    """학습 기간의 날짜마다 한 번씩 센 시장 값의 1%와 99% 자리."""
    q = tr.groupby("date")[MARKET].first().quantile([.01, .99])
    return {k: (float(q[k].iloc[0]), float(q[k].iloc[1])) for k in MARKET}


def clip(x, b):
    return x.assign(**{k: x[k].clip(lo, hi).astype("float32") for k, (lo, hi) in b.items()})


def split(ds, Y):
    """Y해를 시험하는 학습 자료. Y=0이면 전부(오늘 화면에 놓을 때의 모습을 보는 용도, 성적에는 쓰지 않음)."""
    return ds if Y == 0 else ds[ds.date < pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=GAP)]


def gap_ok(tr, Y, cal):
    """마지막 학습일의 20거래일 뒤가 시험하는 해의 첫 거래일보다 앞서는가."""
    i = cal.get_loc(tr.date.max())
    return cal[min(i + HZN, len(cal) - 1)] < pd.Timestamp(f"{Y}-01-01")


def fit(work, kind, seed):
    ds, rec = pd.read_pickle(f"{work}/ds.pkl"), pd.read_pickle(f"{work}/recent.pkl")
    cal = pd.read_pickle(f"{work}/m.pkl").index
    ds = ds[ds.up20.notna()]
    use, par = feats(kind), dict(M.PARAMS, seed=seed)
    for Y in list(range(FIRST, ds.date.max().year + 1)) + [0]:
        path = f"{work}/{kind}_{seed}_{Y}.pkl"
        if os.path.exists(path): continue
        tr = split(ds, Y); b = bounds(tr)
        assert Y == 0 or gap_ok(tr, Y, cal), (Y, tr.date.max())
        if kind == "clip": tr = clip(tr, b)
        m = lgb.train(par, lgb.Dataset(tr[use], tr.up20), M.ROUNDS)
        def pred(x):
            o = x[["date", "t", "r12_1", "r21", "ex20", "up20"]].copy()
            z = clip(x, b)
            a = z if kind == "clip" else x
            o["p300"], o["p150"] = m.predict(a[use]), m.predict(a[use], num_iteration=150)
            if kind == "raw": o["c300"] = m.predict(z[use])
            return o
        out = {"bounds": b, "test": pred(ds[ds.date.dt.year == Y]) if Y else None,
               "daily": pred(rec if Y == 0 else rec[rec.date.dt.year == Y]) if Y == 0 or (rec.date.dt.year == Y).any() else None}
        pd.to_pickle(out, path + ".tmp"); os.replace(path + ".tmp", path); print(kind, seed, Y, len(tr), flush=True)


def cuts(p):
    return np.quantile(p, np.linspace(.1, .9, 9))


def day_rank(x, col):
    return x.groupby("date")[col].rank(method="first", pct=True)


def judge(x, name, past):
    """규칙 하나로 단계를 나누고 판정을 붙인다. past는 시험하는 해보다 앞선 해의 예측(경계는 여기서만 정한다)."""
    _, col, how = RULES[name]
    if how == "rank": dec = np.ceil(day_rank(x, col).values * 10 - 1e-9).clip(1, 10).astype(int)
    else: dec = np.searchsorted(cuts(past[how]), x[col].values, side="right") + 1
    down = ((x.r12_1.fillna(0) < 0) & (x.r21.fillna(0) < 0)).values
    return M.verdict_from(dec, down)


def table(work, name, seed):
    """→ (5거래일마다 채점할 줄, 최근 매일 줄, 전부 학습한 모델의 최근 매일 줄). 칸 v = 판정, s = 이 판이 쓰는 점수."""
    kind, col, how = RULES[name]
    got = {Y: pd.read_pickle(f"{work}/{kind}_{seed}_{Y}.pkl") for Y in [0] + list(range(FIRST, 2027))}
    all_ = pd.concat([got[Y]["test"] for Y in got if Y]); y = all_.date.dt.year
    test, daily = [], []
    for Y in range(SCORE, 2027):
        past = all_[y < Y]
        for src, box in ((got[Y]["test"], test), (got[Y]["daily"], daily)):
            if src is not None: box.append(src.assign(v=judge(src, name, past)))
    end = got[0]["daily"]; end = end.assign(v=judge(end, name, all_))
    test, daily = pd.concat(test), pd.concat(daily)
    test["s"] = day_rank(test, col) if how == "rank" else test[col]
    return test, daily, end


def cut_block(g, a, b, cal):
    """[a, b) 구간. 20거래일 뒤 성적이 다음 구간에 걸치는 끝날들은 뺀다."""
    g = g[(g.date >= a) & (g.date < b)]
    if pd.Timestamp(b) > cal[-1]: return g
    return g[g.date < cal[cal.searchsorted(pd.Timestamp(b)) - HZN]]


def daymean(x, g):
    return x.groupby(g.date).mean()


def measure(g):
    w = g.v.map(DIR).astype(float); buy, sell = w > 0, g.v == "매도"
    rel = g.ex20 - g.groupby("date").ex20.transform("mean")
    ret = daymean(w * g.ex20, g)
    auc_day = g.groupby("date").apply(lambda q: roc_auc_score(q.up20, q.s) if q.up20.nunique() > 1 else np.nan)
    return {"edge": ret.mean() * 100, "edge_t": nw_t(ret, 8), "edge_rel": daymean(w * rel, g).mean() * 100, "per_call": (w * g.ex20).sum() / w.abs().sum() * 100,
            "auc": roc_auc_score(g.up20, g.s), "auc_day": auc_day.mean(), "sell_share": sell.mean() * 100, "buy_share": buy.mean() * 100,
            "buy": (w * g.ex20)[buy].sum() / w[buy].sum() * 100, "buy_rel": (w * rel)[buy].sum() / w[buy].sum() * 100, "buy_hit": g.up20[buy].mean() * 100,
            "sell": g.ex20[sell].mean() * 100, "sell_rel": rel[sell].mean() * 100, "sell_hit": g.up20[sell].mean() * 100}, ret


def spread(x):
    """매일 '매도' 비율이 얼마나 고른가."""
    s = (x.v == "매도").groupby(x.date).mean() * 100
    return {"days": len(s), "mean": s.mean(), "sd": s.std(), "max": s.max(), "min": s.min(), "over50": int((s > 50).sum()), "jump": s.diff().abs().mean()}


def members(g):
    """그날 이미 S&P 500에 들어 있던 종목만(지금 명단의 편입일). 빠져나간 회사는 되살리지 못한다."""
    c = pd.read_csv(os.path.join(HERE, "..", "db", "sp500.csv")); d = pd.to_datetime(c["Date added"].astype(str).str[:10], errors="coerce")
    add = dict(zip(c.Symbol.str.replace(".", "-"), d))
    return g[g.date >= g.t.str.replace(".", "-").map(add)]


def decide(R):
    """규칙 파일 4절. R[이름][씨앗]."""
    out = {}
    B = "시험 2023~"
    for k in RULES:
        if k == "now": continue
        d = lambda f: [f(R[k][s]) - f(R["now"][s]) for s in SEEDS]
        good = lambda x: bool(np.mean(x) >= -1e-9 and sum(v >= -1e-9 for v in x) >= 2)
        edge, auc, buy = d(lambda r: r[B]["edge"]), d(lambda r: r[B]["auc"]), d(lambda r: r[B]["buy"])
        many = np.mean([R[k][s][B]["buy_share"] for s in SEEDS]) >= .5 * np.mean([R["now"][s][B]["buy_share"] for s in SEEDS])
        sd, over = d(lambda r: r["year"]["sd"]), d(lambda r: r["year"]["over50"])
        c = {"판단 수익": good(edge), "AUC": good(auc), "매도 비율이 고름": bool(np.mean(sd) < 0 and np.mean(over) <= 0), "매수 쪽": bool(good(buy) and many)}
        out[k] = {**c, "후보": all(c.values()), "앞 구간도 낮지 않음": good(d(lambda r: r["앞 2015~2022"]["edge"])),
                  "차이": {"edge": edge, "auc": auc, "buy": buy, "sd": sd, "over50": over}}
    return out


def score(work, out):
    m = pd.read_pickle(f"{work}/m.pkl"); cal = m.index
    R, rets = {k: {} for k in RULES}, {}
    for k in RULES:
        for s in SEEDS:
            g, daily, end = table(work, k, s); r = R[k][s] = {}
            for b, (a, z) in BLOCKS.items():
                r[b], ret = measure(cut_block(g, a, z, cal)); rets[k, s, b] = ret
            r["그때 구성원만"] = {b: measure(members(cut_block(g, *BLOCKS[b], cal)))[0] for b in list(BLOCKS)[:2]}
            r["year"] = spread(daily[daily.date > cal[-253]]) ; r["today"] = {str(d.date()): int((q.v == "매도").sum()) for d, q in end.groupby("date") if d >= cal[-24]}
            for b in list(BLOCKS)[:2]:
                x = rets[k, s, b] - rets["now", s, b]; one = [x.iloc[i::4] for i in range(4)]
                r[b]["vs_now"] = {"diff": x.mean() * 100, "t": {L: nw_t(x, L) if x.abs().sum() else None for L in (4, 8, 12)},
                                  "apart_t": [float(o.mean() / o.std(ddof=1) * len(o) ** .5) if o.std() else None for o in one]}
        print(k, flush=True)
    e = m.ew63.dropna(); past = e[e.index <= "2026-10-31"]
    info = {"last": str(cal[-1].date()), "ew63": {"now": e.iloc[-1], "min": past.min(), "p1": past.quantile(.01), "p99": past.quantile(.99), "max": past.max(), "rank_now": (past < e.iloc[-1]).mean() * 100,
            "year": {q: float(e.iloc[-252:].quantile(q)) for q in (.1, .5, .9, 1)}, "over_p99_days": int((e.iloc[-252:] > past.quantile(.99)).sum())}}
    res = {"info": info, "decide": decide(R), "rules": R, "screen": screen(work, m)}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


def screen(work, m):
    """지금 화면 모델과 경계를 읽어, 넣는 시장 값만 잘랐을 때 '매도' 수. 성적이 아니라 설명."""
    models, meta = M.load(); rec, ds = pd.read_pickle(f"{work}/recent.pkl"), pd.read_pickle(f"{work}/ds.pkl")
    b = bounds(ds[ds.date <= "2026-10-26"]); c = np.array(meta["calibration"]["up20"]["cuts"])
    n = lambda x: int((np.searchsorted(c, models["up20"].predict(x[M.FEATS]), side="right") == 0).sum())
    out = {"bounds_ew63": b["ew63"], "days": {}, "grid": {}}
    for d in m.index[-24:]:
        x = rec[rec.date == d]
        if len(x): out["days"][str(d.date())] = {"n": len(x), "now": n(x), "cut_in": n(clip(x, b)), "ew63": float(m.ew63[d])}
    x = rec[rec.date == rec.date.max()]
    for v in np.arange(-.06, .1001, .01): out["grid"][f"{v * 100:.0f}"] = n(x.assign(ew63=np.float32(v)))
    return out


def show(path):
    r = json.load(open(path, encoding="utf-8")); R, S = r["rules"], [str(x) for x in SEEDS]; one = lambda k, b, f: [R[k][x][b][f] for x in S]
    for b in list(BLOCKS)[:2]:
        print(f"[{b}] 씨앗 셋 평균\n판         판단수익  한번당  AUC    그날AUC 매도%  매수%  매수쪽  매도뒤 | now와의 차이(씨앗 7/11/23), 시차 8의 t")
        for k in RULES:
            a = {f: np.mean(one(k, b, f)) for f in ("edge", "per_call", "auc", "auc_day", "sell_share", "buy_share", "buy", "sell")}; v = one(k, b, "vs_now")
            print(f"{k:<10} {a['edge']:+.3f}  {a['per_call']:+.3f}  {a['auc']:.4f} {a['auc_day']:.4f} {a['sell_share']:5.1f}  {a['buy_share']:5.1f}  {a['buy']:+.3f}  {a['sell']:+.3f} | "
                  + ("" if k == "now" else "/".join(f"{x['diff']:+.3f}" for x in v) + "  t " + "/".join(str(x["t"]["8"]) for x in v)))
    print("[두 해씩 판단 수익] " + " ".join(list(BLOCKS)[2:]))
    for k in RULES: print(f"{k:<10}", " ".join(f"{np.mean(one(k, b, 'edge')):+.3f}" for b in list(BLOCKS)[2:]))
    print("[S&P 500 편입일 뒤만, 시험 2023~] 판단수익 AUC 매수쪽 매도뒤")
    for k in RULES: print(f"{k:<10}", " ".join(f"{np.mean([R[k][x]['그때 구성원만']['시험 2023~'][f] for x in S]):+.4f}" for f in ("edge", "auc", "buy", "sell")))
    print("[최근 252거래일의 매도 비율] 평균 표준편차 최고 절반넘은날 하루변화 | 전부 학습했을 때 마지막 날 매도 수(씨앗 7/11/23)")
    for k in RULES: print(f"{k:<10}", " ".join(f"{np.mean(one(k, 'year', f)):.1f}" for f in ("mean", "sd", "max", "over50", "jump")), "|", "/".join(str(list(R[k][x]["today"].values())[-1]) for x in S))
    print("[합격 여부]")
    for k, d in r["decide"].items(): print(f"{k:<10}", " · ".join(f"{a} {'예' if v else '아니오'}" for a, v in d.items() if a != "차이"))
    print("[ew63]", {k: round(v, 4) for k, v in r["info"]["ew63"].items() if not isinstance(v, dict)}, "1~99% 밖", [round(x, 4) for x in r["screen"]["bounds_ew63"]])
    print("[화면 모델 매도 수: 그대로/자름]", " ".join(f"{d[5:]} {x['now']}/{x['cut_in']}" for d, x in r["screen"]["days"].items()))
    print("[화면 모델, 마지막 날 종목에 ew63만 바꿔 넣음] %값:매도 수", r["screen"]["grid"])


def extra(work):
    """판단 수익을 매수 쪽과 매도 쪽 몫으로 가르고, 매수 쪽 성적 차이가 우연과 구별되는지 날짜마다 짝지어 본다."""
    cal = pd.read_pickle(f"{work}/m.pkl").index
    for s in SEEDS:
        base = None
        for k in ("now", "same", "nomkt_rank", "nomkt", "rank"):
            g = cut_block(table(work, k, s)[0], *TEST, cal); w = g.v.map(DIR).astype(float); x = w * g.ex20; n = g.date.nunique()
            part = [daymean(x.where(c, 0.), g).mean() * 100 for c in (w > 0, w < 0)]
            b = w > 0; day = x[b].groupby(g.date[b]).sum() / w[b].groupby(g.date[b]).sum()
            if base is None: base = day
            d = (day - base).dropna()
            print(s, f"{k:<10} 매수 몫 {part[0]:+.3f} 매도 몫 {part[1]:+.3f} | 매수가 있던 날 {len(day)}/{n}, 날짜 고르게 {day.mean() * 100:+.3f}, 짝지은 {len(d)}일 차이 {d.mean() * 100:+.3f} t {nw_t(d, 8) if d.abs().sum() else None}")


def selftest():
    rng = np.random.default_rng(1); days = pd.bdate_range("2020-01-01", periods=300)
    x = pd.DataFrame([(d, f"T{i}") for d in days for i in range(20)], columns=["date", "t"])
    for k in MARKET: x[k] = np.repeat(np.arange(300.), 20)
    x["p300"], x["p150"], x["r12_1"], x["r21"] = rng.normal(size=len(x)), rng.normal(size=len(x)), 1., 1.
    b = bounds(x[x.date < days[200]]); z = clip(x, b)
    assert abs(b["ew63"][1] - np.quantile(np.arange(200), .99)) < 1e-9 and z.ew63.max() <= b["ew63"][1] + 1e-4      # 뒤 날짜 값은 경계에 쓰지 않는다
    v = judge(x, "rank", None); s = pd.Series(v == "매도").groupby(x.date.values).mean()
    assert (s == .1).all()                                                                     # 순위 판은 날마다 10%
    v = judge(x, "same", x); assert abs((v == "매도").mean() - .1) < .002
    g = cut_block(x, "2020-01-01", str(days[100].date()), days); assert g.date.max() == days[79]    # 20거래일 뒤가 다음 구간에 닿지 않는다
    assert not set(feats("nomkt")) & set(MARKET) and set(MARKET) <= set(feats("raw")) and "ew63" in MARKET
    assert gap_ok(x[x.date < "2020-11-20"], 2021, days) and not gap_ok(x[x.date < "2020-12-20"], 2021, days)
    print("selftest 통과")


def data(px, work):
    uni = json.load(open(os.path.join(HERE, "..", "db", "universe.json")))["list"]
    ds, _ = F.build(px, uni, dates="sample", step=5); ds.to_pickle(f"{work}/ds.pkl")
    d, m = F.build(px, [x for x in uni if not x.get("auto")], dates="last:275"); d.to_pickle(f"{work}/recent.pkl"); m.to_pickle(f"{work}/m.pkl")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"selftest": selftest, "data": data, "fit": lambda w, k, s: fit(w, k, int(s)), "score": score, "show": show, "extra": extra}[a[0]](*a[1:])
