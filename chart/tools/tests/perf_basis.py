#!/usr/bin/env python3
"""TOP10 성적·가격선 도달의 시세 기준 시험(12/22 다4) — python3 chart/tools/tests/perf_basis.py
성적은 조정 종가끼리, 가격선은 원시 봉 × 분할 배수. 가짜 시세만 쓴다."""
import importlib.util, os, sys, tempfile, types
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for m in ("ta", "pandas_ta_classic"):   # 이 시험은 지표를 안 쓴다 — 없는 곳에서도 돌게
    if importlib.util.find_spec(m) is None: sys.modules[m] = types.ModuleType(m)
import features as F, grade as G, top10_hist as T  # noqa: E402

D = pd.bdate_range("2026-10-01", periods=30)
n = 0


def ok(c, what):
    global n
    assert c, what
    n += 1


def put(d, t, close, adj, low=None):
    low = low or close
    with open(os.path.join(d, t + ".csv"), "w") as f:
        f.write("ts,open,high,low,close,adjclose,volume\n")
        for x, c, a, l in zip(D, close, adj, low):
            f.write(f"{int(x.timestamp())},{c},{c},{l},{c},{a},1\n")


with tempfile.TemporaryDirectory() as d:
    d0 = str(D[0].date())
    put(d, "SPY", [100] * 30, [100] * 30)
    # ① 10대1 분할: 기록 종가 1000, 지금 시세는 100 → 끝 102
    put(d, "SPL", [100] * 29 + [102], [100] * 29 + [102])
    # ② 배당 3%: 원시 종가 100 → 97.5, 조정 종가는 97 → 97.5(배당 낀 수익 +0.5%). 손절선 97
    put(d, "DIV", [100] + [97.5] * 29, [97] + [97.5] * 29)
    c = T._closes(d, ["SPL", "DIV"]); raw = {t: F.load_px(d, t, raw=True) for t in ("SPL", "DIV")}
    ok(T._after(c["SPL"], d0)["now"] == 2.0, "분할 뒤 성적 +2%(전에는 −89.8%)")
    ok(T._after(c["DIV"], d0)["now"] == 0.52, "배당 낀 성적은 조정 종가끼리")
    ok(T._after(c["DIV"], "2026-10-03") is None, "기준일 봉 없으면 보류")
    ok(F.line_scale(raw["SPL"], d0, 1000) == 0.1 and F.line_scale(raw["DIV"], d0, 100) == 1.0, "선 배수: 분할 0.1·배당 1")
    ok(F.line_scale(raw["DIV"], "2026-10-03", 100) is None and F.line_scale(None, d0, 100) is None and F.line_scale(raw["DIV"], d0, None) is None, "못 재면 None")
    ok(all(F.line_scale(raw["DIV"], d0, v) is None for v in (float("nan"), -100, float("inf"), 0, "abc")), "이상한 기록 종가는 보류(채점이 멈추지 않음)")
    px = {t: F.load_px(d, t) for t in ("SPL", "DIV")}; spy = F.load_px(d, "SPY").close
    o = lambda t, rec, **row: G.outcome(px, spy, t, d0, row, raw[t], rec)   # noqa: E731
    r = o("SPL", 1000, stop=950, buy=[960], sell=[1100])
    ok(r["stop_hit"] is False and r["buy_fill"] is False and r["sell_hit"] is False, r)
    ok(o("SPL", 1000, stop=1001)["stop_hit"] is True, "분할 뒤에도 진짜 이탈은 잡음")
    ok(o("DIV", 100, stop=97)["stop_hit"] is False, "배당락이 손절선을 옮기지 않음(원시 97.5 > 97)")
    ok(o("DIV", 100, stop=98)["stop_hit"] is True, "원시 종가가 선 아래면 이탈")
    ok(round(o("DIV", 100)["ex20"], 4) == round(97.5 / 97 - 1, 4), "초과수익은 조정 종가 그대로")
    # ③ 20거래일이 안 찬 창: 안 닿음은 빈칸, 이미 닿음은 기록
    k = {t: (px[t].iloc[:13], raw[t].iloc[:13]) for t in px}
    q = G.outcome({"DIV": k["DIV"][0]}, spy, "DIV", d0, {"stop": 90, "buy": [98]}, k["DIV"][1], 100)
    ok("stop_hit" not in q and q["buy_fill"] is True, q)
    ok("stop_hit" not in G.outcome(px, spy, "DIV", d0, {"stop": 97}), "원시 봉이 없으면 판정 보류")
    # ④ 12/22 다4 재검증: 딱 2%는 분할이 아님(102/100 − 1이 0.02보다 조금 큼) · 뒤 봉 종가가 모두 비면 '안 깸'이 아니라 보류
    put(d, "UP2", [102] * 30, [102] * 30); put(d, "DN2", [98] * 30, [98] * 30); put(d, "NAN", [100] + [""] * 29, [100] + [""] * 29); put(d, "GAP", [100, "", 94] + [""] * 27, [100, "", 94] + [""] * 27)
    raw2 = {t: F.load_px(d, t, raw=True) for t in ("UP2", "DN2", "NAN", "GAP")}
    ok(F.line_scale(raw2["UP2"], d0, 100) == 1.0 and F.line_scale(raw2["DN2"], d0, 100) == 1.0, "딱 2%는 선을 안 옮김")
    ok(F.line_scale(raw2["UP2"], d0, 99.9) == 102 / 99.9 and F.line_scale(raw["SPL"], d0, 1000) == 0.1, "2%를 넘으면 그대로 옮김")
    put(d, "UP3", [102.00000005] * 30, [102] * 30); put(d, "UP4", [10.2] * 30, [10.2] * 30); put(d, "DN4", [9.8] * 30, [9.8] * 30)
    raw3 = {t: F.load_px(d, t, raw=True) for t in ("UP3", "UP4", "DN4")}
    ok(F.line_scale(raw3["UP3"], d0, 100) == 102.00000005 / 100, "2%를 조금이라도 넘으면 옮김(전엔 1e-9 여유로 1)")
    ok(F.line_scale(raw3["UP4"], d0, 10) == 1.0 and F.line_scale(raw3["DN4"], d0, 10) == 1.0, "소수 가격도 딱 2%는 안 옮김")
    import json
    db = os.path.join(d, "db"); os.makedirs(db)
    with open(os.path.join(db, d0 + ".json"), "w") as f:
        json.dump({"pool": [{"t": t, "close": 100, "stop": 95} for t in ("NAN", "GAP", "DIV")], "picks_close": ["NAN", "GAP", "DIV"]}, f)
    keep, T.DB = T.DB, db
    try: pk = {p["t"]: p for p in T.real_perf(d)[d0]["picks"]}
    finally: T.DB = keep
    ok("stop_hit" not in pk["NAN"] and pk["GAP"]["stop_hit"] is True and pk["DIV"]["stop_hit"] is False, "종가가 모두 빈 뒤 봉은 보류, 남은 종가로는 판정")
    ok("stop_hit" not in G.outcome({"NAN": F.load_px(d, "NAN")}, spy, "NAN", d0, {"stop": 95}, raw2["NAN"], 100), "채점도 종가가 모두 비면 보류")
print(f"시세 기준 시험 {n}개 통과")
