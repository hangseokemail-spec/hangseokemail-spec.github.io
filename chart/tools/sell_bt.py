"""1차 매도가 규칙 겨루기(2026-12-24 협의체 안건 core/council/2026-12-24-chart-sell-line). 화면·판정은 바꾸지 않고 결과만 적는다.
  python3 sell_bt.py <시세 폴더> <결과 JSON>      무거운 계산이라 core/heavy(이름 chart-sell-bt)로 돌린다.
신호: 해마다 과거로만 학습한 표본 밖 판정(model.walkforward와 같은 나눔)에서 매수·분할매수, 5거래일마다.
겨루는 것은 매도가뿐이고 매수가·손절가는 모든 규칙이 같다. 규칙·기간·고르는 법은 안건 문서에 돌리기 전에 적었다."""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd
import talib

import engine as E
import features as F
import model as M

SPLIT = "2023-01-01"      # 앞 = 고르기, 뒤 = 마지막 확인
COST = 0.0005             # 사고팔 때마다
RULES = ["now", "gap0", "gap0.3", "gap0.5", "gap1", "gap1.5", "gap2", "floor0.3", "floor0.5", "floor1", "next", "rr0.5", "rr1", "rrb1", "only2", "hide", "none"]     # rrb1·only2(지금 규칙에서 1차를 없애고 2차에서 모두 팜)는 첫 결과를 본 뒤 더한 것이라 고르기에서 뺀다
SEEDS = (7, 11, 23, 41)     # 모델을 다시 학습할 때마다 매수 신호가 조금씩 달라진다 — 결과가 그 흔들림보다 큰지 본다(첫 값 7이 화면 모델과 같은 씨앗)


def sells(rule, price, a, res, hi, stop):
    """규칙마다 (1차, 2차) 매도가. now는 engine.build_levels와 같다."""
    if rule == "none": return (np.inf, np.inf)
    if rule == "hide":     # 틀린 1차를 가리고 2차에서 모두 판다
        s = sells("now", price, a, res, hi, stop)
        return (s[1], s[1]) if s[0] <= price else s
    if rule == "only2": return (sells("now", price, a, res, hi, stop)[1],) * 2
    kind = rule.rstrip("0123456789.")
    k = float(rule[len(kind):] or 0)
    gap = {"gap": k * a, "rr": k * (price - stop), "rrb": k * (price - stop)}.get(kind)
    c = [round(x["price"] - 0.15 * a, 2) for x in res]
    if gap is None: c = c[1:3] if kind == "next" else c[:2]
    else: c = [x for x in c if x > price and x >= price + gap][:2]
    top = round(hi - 0.15 * a, 2)
    if len(c) < 2 and hi > price * 1.005 and all(abs(hi - s) > a for s in c) and (gap is None or (top > price and top >= price + gap)): c.append(top)
    if kind == "rrb" and not c: c = [round(max(max(price, hi) + 2 * a, price + gap), 2)]     # 저항선이 없을 때 고가에 폭을 또 더하지 않고 종가에서 잼
    while len(c) < 2: c.append(round((c[-1] if c else max(price, hi)) + max(2 * a, 0 if c or gap is None else gap), 2))
    s1, s2 = sorted(c)
    if kind == "floor": s1 = max(s1, round(price + k * a, 2)); s2 = max(s2, round(s1 + a, 2))
    return s1, s2


def first(mask, start):
    """mask가 start일부터 처음 참인 날(1부터 셈), 없으면 아주 큰 수."""
    i = max(start, 1) - 1
    j = np.flatnonzero(mask[i:])
    return i + int(j[0]) + 1 if len(j) else 10 ** 6


def trade(o, h, l, c, spy, price, buys, stop, s1, s2, H):
    """o·h·l·c[0]이 신호 다음 날, spy[0]이 신호 날. buys = [(몫, 가격 또는 None=종가에 바로)].
    매도 주문은 산 다음 날부터, 손절은 종가로 깨진 다음 날 시가. 쉬는 돈은 S&P 500(SPY)에 둔 것으로 치고, 처음부터 끝까지 SPY에 둔 것과의 차이를 낸다."""
    fills = []
    for w, b in buys:
        d = 0 if b is None else first(l[:H] <= b, 1)
        if d <= H: fills.append((d, w, price if b is None else min(o[d - 1], b)))
    if not fills: return None
    f0 = min(f[0] for f in fills)
    ds = first(c[:H] < stop, f0)
    out = ds + 1 if ds < H else 10 ** 6
    d1 = first(h[:H] >= s1, f0 + 1); d2 = first(h[:H] >= s2, max(f0 + 1, d1))
    if d1 >= out: d1 = 10 ** 6
    if d2 >= out: d2 = 10 ** 6
    fills = [f for f in fills if f[0] < d1 and f[0] < out]
    q = sum(w / p for _, w, p in fills)
    flow = [(d, -w * (1 + COST)) for d, w, _ in fills]
    left = q
    if d1 <= H: flow.append((d1, q / 2 * max(o[d1 - 1], s1) * (1 - COST))); left -= q / 2
    if d2 <= H: flow.append((d2, left * max(o[d2 - 1], s2) * (1 - COST))); left = 0
    if left > 0:
        d, p = (out, o[out - 1]) if out <= H else (H, c[H - 1])
        flow.append((d, left * p * (1 - COST)))
    return (sum(x * spy[H] / spy[d] for d, x in flow), sum(x for _, x in flow), d1 <= H, ds <= H and d2 > ds)


def one(job):
    """종목 하나의 모든 신호 × 규칙."""
    t, tid, px_dir, sig = job
    df = F.load_px(px_dir, t); spy = F.load_px(px_dir, "SPY").close.reindex(df.index).ffill().values
    c = df.close; atr = talib.ATR(df.high.values, df.low.values, c.values, 14)
    ma = {n: c.rolling(n).mean().values for n in (20, 50, 200)}
    O, Hh, L, C = (df[k].values for k in ("open", "high", "low", "close"))
    pos = {d: i for i, d in enumerate(df.index)}
    rows = []
    for d, v in sig:
        i = pos.get(d)
        if i is None or i < 260 or i + 20 >= len(df) or not atr[i] > 0: continue
        part, price, a = df.iloc[i - 259:i + 1], float(C[i]), float(atr[i])
        lv = E.build_levels(part, price, a, v, [ma[n][i] for n in ma])
        res, hi, b, stop = lv["resistances"], float(part.high.iloc[-252:].max()), lv["buy"], lv["stop"]
        assert tuple(lv["sell"]) == sells("now", price, a, res, hi, stop), (t, d, lv)
        w = ([.3, .3, .4] if v == "매수" and len(b) == 2 else [.3, .3] if v == "매수" and b else [.3] if v == "매수" else [.4, .6] if len(b) == 2 else [1.0])
        plan = list(zip(w, ([None] if v == "매수" else []) + b)) if b or v == "매수" else [(1.0, None)]
        S = {r: sells(r, price, a, res, hi, stop) for r in RULES}
        for H in (20, 60):
            if i + H >= len(df): continue
            sl = slice(i + 1, i + 1 + H)
            for mode, buys in (("plan", plan), ("full", [(1.0, None)])):
                memo = {}
                for r, s in S.items():
                    if s not in memo: memo[s] = trade(O[sl], Hh[sl], L[sl], C[sl], spy[i:i + H + 1], price, buys, stop, *s, H)
                    if memo[s]: rows.append((d, tid, v == "매수", H, mode, r, *memo[s], s != S["now"], S["now"][0] <= price, (res[0]["price"] - price) / a if res else np.nan, a / price * 100))
    R = pd.DataFrame(rows, columns=["date", "t", "buy", "H", "mode", "rule", "ex", "pnl", "hit", "stopped", "chg", "low", "room", "atr"])
    return R.astype({"t": "int16", "H": "int8", "mode": pd.CategoricalDtype(["plan", "full"]), "rule": pd.CategoricalDtype(RULES), "room": "float32", "atr": "float32"})


def nw_t(x, lag):
    """겹치는 기간을 감안한 t값(뉴이-웨스트)."""
    x = np.asarray(x, float); n = len(x)
    if n < 10: return None
    e = x - x.mean(); s = e @ e / n
    for k in range(1, min(lag, n - 1) + 1): s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return round(float(x.mean() / np.sqrt(s / n)), 2) if s > 0 else None


def by_signal(dif, lag):
    """신호마다 똑같이 센 평균 차이와 t값(같은 날 신호는 한 묶음). 날짜를 고르게 세면 신호가 한두 개뿐인 날이 결과를 좌우할 수 있어 함께 본다."""
    d = dif.groupby("date").agg(["sum", "size"]); m = d["sum"].sum() / d["size"].sum()
    u = d["sum"] - m * d["size"]
    z = nw_t(u / d["size"].mean() + m, lag)     # 날짜 묶음의 흔들림으로 잰 t값
    return round(m * 100, 4), z


def summary(g, H):
    """같은 신호끼리 지금 규칙과 견준다. 날짜마다 평균을 낸 뒤 날짜를 고르게 센다."""
    base = g[g.rule == "now"].set_index(["date", "t"]).ex
    out = {}
    for r, x in g.groupby("rule", observed=True):
        x = x.set_index(["date", "t"]); dif = (x.ex - base).dropna(); day = dif.groupby("date").mean(); cnt = dif.groupby("date").size(); ch = x.chg.reindex(dif.index)
        yr = day.groupby(day.index.year).mean()
        out[r] = {"n": len(x), "ex": round(x.ex.groupby("date").mean().mean() * 100, 3), "pnl": round(x.pnl.mean() * 100, 3), "median": round(x.pnl.median() * 100, 3),
                  "win": round((x.pnl > 0).mean() * 100, 1), "hit1": round(x.hit.mean() * 100, 1), "stop": round(x.stopped.mean() * 100, 1),
                  "p5": round(x.pnl.quantile(.05) * 100, 2), "diff": round(day.mean() * 100, 4), "t": nw_t(day, H // 5), "sig": by_signal(dif, H // 5), "diff10": round(day[cnt >= 10].mean() * 100, 4) if (cnt >= 10).any() else None, "days": [len(cnt), int((cnt >= 10).sum())],
                  "changed": round(ch.mean() * 100, 1),
                  "diff_changed": round(dif[ch].mean() * 100, 3) if ch.any() else None, "years_up": f"{int((yr > 0).sum())}/{len(yr)}"}
    return out


def play(ds, px, uni, t0):
    """모델 한 벌을 학습해 매수 신호를 내고 모든 규칙을 겨룬다."""
    P = []
    for Y in range(2012, ds.date.max().year + 1):
        te, tr = ds[ds.date.dt.year == Y], ds[ds.date < pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=35)]
        if not len(te): continue
        x = te[["date", "t", "r12_1", "r21", "ex20"]].copy(); x["p"] = M.fit(tr, tr.up20).predict(te[M.FEATS]); P.append(x)
        print(Y, len(te), f"{time.time() - t0:.0f}s", flush=True)
    P = pd.concat(P)
    dec = np.searchsorted(np.quantile(P.p, np.linspace(.1, .9, 9)), P.p, side="right") + 1
    P["v"] = M.verdict_from(dec, ((P.r12_1.fillna(0) < 0) & (P.r21.fillna(0) < 0)).values)
    B = P[P.v.isin(["매수", "분할매수"])]
    with Pool() as pool:
        got = pool.map(one, [(t, i, px, list(zip(g.date, g.v))) for i, (t, g) in enumerate(B.groupby("t"))], chunksize=4)
    R = pd.concat([x for x in got if len(x)], ignore_index=True)     # 상장한 지 얼마 안 돼 셀 것이 없는 종목은 빈 표라 날짜 칸이 글자로 바뀜
    R["date"] = pd.to_datetime(R.date); print("신호 계산 끝", len(R), f"{time.time() - t0:.0f}s", flush=True)
    per = {"앞 2012~2022": ("2012", SPLIT), "앞-1 2012~2017": ("2012", "2018-01-01"), "앞-2 2018~2022": ("2018-01-01", SPLIT), "뒤 2023~": (SPLIT, "2100")}
    res = {"made": pd.Timestamp.now(tz="Asia/Seoul").isoformat(timespec="minutes"), "last": str(R.date.max().date()), "tickers": int(R.t.nunique()), "universe": len(uni),
           "signals": int(len(R.drop_duplicates(["date", "t"]))), "low_now_pct": round(R.drop_duplicates(["date", "t"]).low.mean() * 100, 2), "table": {}, "low_only": {}, "wild": {}, "room": {}}
    for (H, mode), g in R.groupby(["H", "mode"], observed=True):
        for name, (lo, hi) in per.items():
            k = f"{mode}-{H}일-{name}"; q = g[(g.date >= lo) & (g.date < hi)]
            res["table"][k] = summary(q, H)
            if (q.atr > 3.33).any(): res["wild"][k] = summary(q[q.atr > 3.33], H)     # 하루 변동폭 3.3% 넘는 종목 — 매도가가 종가 밑으로 내려갈 수 있는 쪽, 요즘 매수 목록의 다섯에 넷
            if q.low.any(): res["low_only"][k] = summary(q[q.low], H)
            if mode == "full":     # 저항선까지 남은 폭(변동폭의 배수)에 따라 지금 사는 것이 나은가 — 매도가 없이 본 값
                z = q[q.rule == "none"]; cut = pd.cut(z.room, [0, .3, .5, 1, 2, 4, 99]).astype(str)
                res["room"][k] = {b: {"n": len(x), "ex": round(x.ex.mean() * 100, 3), "pnl": round(x.pnl.mean() * 100, 3), "stop": round(x.stopped.mean() * 100, 1)} for b, x in z.groupby(cut)}
    z = R.drop_duplicates(["date", "t"]); y = z.groupby(z.date.dt.year)
    res["years"] = {int(k): {"n": len(x), "wild": round((x.atr > 3.33).mean() * 100, 1), "low": round(x.low.mean() * 100, 2)} for k, x in y}
    T = res["table"]     # 고르기: 앞 기간 계획 그대로 20일, 두 토막 모두 나아야 함. 대조용(hide·none)은 고르지 않는다
    ok = [r for r in RULES[1:-4] if T["plan-20일-앞-1 2012~2017"][r]["diff"] > 0 and T["plan-20일-앞-2 2018~2022"][r]["diff"] > 0]
    res["pick"] = max(ok, key=lambda r: T["plan-20일-앞 2012~2022"][r]["diff"]) if ok else None
    return res


def main(px, out):
    t0 = time.time()
    uni = json.load(open(os.path.join(E.ROOT, "db", "universe.json")))["list"]
    ds, _ = F.build(px, uni, dates="sample", step=5)
    ds = ds[ds.up20.notna()]; res = None
    for seed in SEEDS:
        M.PARAMS["seed"] = seed
        x = play(ds, px, uni, t0)
        if res is None: res = dict(x, seeds={})
        res["seeds"][seed] = {"pick": x["pick"], "signals": x["signals"], "diff": {k: {r: [v["diff"], v["t"], *v["sig"], v["diff10"]] for r, v in t.items()} for k, t in x["table"].items()}}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1, default=float)
    print("고른 규칙", res["pick"], "신호", res["signals"], f"{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
