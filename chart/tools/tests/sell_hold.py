"""종가보다 높지 않은 매도가가 화면에 안 나가는지: cd chart/tools && python tests/sell_hold.py"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import engine as E  # noqa: E402

lv = lambda *s: {"buy": [90.0], "sell": list(s), "stop": 85.0, "supports": [{"price": 90.0}], "resistances": [{"price": 100.6}], "recheck": 100.6}
D = {"phase": "상승 추세", "asof": "2026-12-23"}
for v in ("매수", "분할매수", "관망", "분할매도", "매도"):
    for low in (99.7, 100.0):   # 아래, 그리고 같은 값
        L = E.hold_low_sells(lv(low, 110.0), 100.001)
        assert L["sell"] == [] and L["sell_hold"] == [low, 110.0]
        w = E.make_view_model(D, {"verdict": v, "angles": []}, L, 100.001, 3.0)
        got = [(p["do"], p["price"]) for p in w["plan"] if "차 매도" in p["do"]]
        assert got == ([] if v == "관망" else [("1차 매도(확인 중)", None), ("2차 매도", 110.0)]), (v, got)
        assert f"{low:,.2f}" not in w["headline"]
    L = E.hold_low_sells(lv(100.5, 110.0), 100.0)
    assert L["sell"] == [100.5, 110.0] and "sell_hold" not in L
    w = E.make_view_model(D, {"verdict": v, "angles": []}, L, 100.0, 3.0)
    assert not any("확인 중" in p["do"] for p in w["plan"])
w = E.make_view_model(D, {"verdict": "분할매도", "angles": []}, E.hold_low_sells(lv(99.0, 99.5), 100.0), 100.0, 3.0)
assert "반등 때 나눠 팝니다" in w["headline"]

for f in glob.glob(os.path.join(HERE, "..", "..", "data", "t", "*.json")):   # 지금 올라가 있는 자료
    d = json.load(open(f))
    assert all(x > d["price"] for x in d["levels"]["sell"]), f
    assert all(p["price"] is None or p["price"] > d["price"] for p in d["view"]["plan"] if "차 매도" in p["do"]), f
print("ok")
