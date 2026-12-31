"""from_pool 시험: 임시 폴더의 가짜 풀과 가짜 px로만 돈다. python3 stock/tools/test_from_pool.py"""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import from_pool as X  # noqa: E402

F, P = X.F, X.P
T = tempfile.mkdtemp()
F.DATA, F.PX, pool = T, os.path.join(T, "px"), os.path.join(T, "pool")
os.makedirs(F.PX), os.makedirs(os.path.join(pool, "bars"))
os.environ["PRICE_POOL_DIR"] = pool
NOW = dt.datetime(2026, 12, 30, 17, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))
days = [d for i in range(400) if (d := dt.date(2025, 11, 26) + dt.timedelta(days=i)).weekday() < 5 and d <= dt.date(2026, 12, 30)]


def px(key, ds, c, **kw):
    raw = {"dates": [F.ymd(d) for d in ds], "close": c, "divs": []}
    json.dump({**F.encode(key, raw, kw.get("sh")), **({"p1": kw["p1"]} if "p1" in kw else {})}, open(os.path.join(F.PX, key + ".json"), "w"))


def bars(sym, ds, c, div=None):
    P.write_bars(os.path.join(pool, "bars", P.fname(sym) + ".csv"),
                 [{"date": d.isoformat(), "open": v, "high": v, "low": v, "close": v, "adjclose": v, "volume": 1, "div": (div or {}).get(d), "split": None} for d, v in zip(ds, c)])


old = [d for d in days if d <= dt.date(2026, 12, 24)]
val = {d: 100 + i * .1 for i, d in enumerate(days)}
C = lambda ds, k=1: [round(val[d] * k, 4) for d in ds]  # noqa: E731
px("AAA", old, C(old), sh=[[20260101, 5]], p1=F.START_US_TS); bars("AAA", days, C(days), {dt.date(2026, 12, 29): .5})
px("SPL", old, C(old)); bars("SPL", days, C(days, .5))                      # 2대 1 분할
px("SHT", old, C(old)); bars("SHT", days[100:], C(days[100:], .5))          # 분할인데 풀이 짧음
px("111111", old, C(old)); bars("111111.KS", days, C(days))
px("NOP", old, C(old))
bars("NEW", days, C(days))
us = {"m": "US", "t": "stock"}
json.dump({"updated": "", "count": 6, "items": [{"k": k, "y": k, **us} for k in ("AAA", "SPL", "SHT", "NOP", "NEW")] + [{"k": "111111", "y": "111111.KS", "m": "KR", "t": "etf"}]},
          open(os.path.join(T, "universe.json"), "w"))
before = open(os.path.join(F.PX, "SHT.json")).read()
assert X.main(["--dry"], NOW) == 0 and F.load_existing("AAA")["dates"][-1] == 20261224
assert X.main([], NOW) == 0
a = F.load_existing("AAA")
assert a["dates"][-1] == 20261229, "한국 17시에 미국 12/30은 아직 안 끝남"
assert a["dates"] == [F.ymd(d) for d in days if d <= dt.date(2026, 12, 29)] and a["divs"] == [[20261229, .5]] and a["sh"] == [[20260101, 5]] and a["p1"] == F.START_US_TS
s = F.load_existing("SPL")
assert abs(s["close"][0] - 50) < .01 and s["dates"][-1] == 20261229, "분할이면 앞까지 다시"
assert open(os.path.join(F.PX, "SHT.json")).read() == before, "풀이 짧으면 그대로"
assert F.load_existing("111111")["dates"][-1] == 20261230, "국내는 그날 종가까지"
assert not os.path.exists(os.path.join(F.PX, "NEW.json")), "없던 파일은 만들지 않음"
u = {x["k"]: x for x in json.load(open(os.path.join(T, "universe.json")))["items"]}
assert u["AAA"]["e"] == 20261229 and "e" not in u["SHT"]
b4 = {f: open(os.path.join(F.PX, f)).read() for f in os.listdir(F.PX)}
assert X.main([], NOW) == 0 and b4 == {f: open(os.path.join(F.PX, f)).read() for f in os.listdir(F.PX)}, "두 번 돌려도 같음"
os.environ["PRICE_POOL_DIR"] = T + "/none"
print("px 잇기 시험 통과")
