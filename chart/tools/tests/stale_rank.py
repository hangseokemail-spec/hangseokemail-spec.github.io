"""늦은 시세가 순위에 못 오르는지: cd chart/tools && python tests/stale_rank.py"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine as E  # noqa: E402
import top10  # noqa: E402

day = dt.date(2026, 12, 23)
asof = {"AAPL": "2026-12-23", "AES": "2026-12-04", "TECH": "2026-12-01", "LATE": "2026-12-22", "NOFILE": None}
drop = [{"t": "TECH", "asof": "2026-12-01"}]
out = E.merge_index([{"t": t} for t in ("AAPL", "AES", "TECH", "LATE", "NOFILE")], [{"t": "AAPL", "v": "매수"}, {"t": "NEW"}], drop, day, asof.get)
assert out == [{"t": "AAPL", "v": "매수"}, {"t": "LATE", "old": "2026-12-22"}, {"t": "NEW"}], out
assert [x["t"] for x in drop] == ["TECH", "AES", "NOFILE"]
assert E.merge_index(out, [{"t": "LATE", "v": "매도"}], [], day, lambda t: str(day))[1] == {"t": "LATE", "v": "매도"}   # 시세가 들어오면 표시가 사라짐
assert [x["t"] for x in E.merge_index([{"t": "AAPL"}, {"t": "E"}], [], [], day, lambda t: str(day), keep={"AAPL"})] == ["AAPL"]   # 명단에서 뺀 종목은 목록에서도 바로 빠짐
assert not E.too_old(dt.date(2026, 12, 18), day) and E.too_old(dt.date(2026, 12, 17), day)

# TOP10: 매수 후보 하나의 기준일만 하루 늦추면 후보에서 빠진다
root = top10.ROOT
tmp = tempfile.mkdtemp()
ix = json.load(open(os.path.join(root, "data", "index.json")))
for d in ("data/t", "data/model", "db"):
    os.makedirs(os.path.join(tmp, d))
for f in ("data/index.json", "data/model/meta.json", "db/watch.json"):
    shutil.copy(os.path.join(root, f), os.path.join(tmp, f))
for x in ix["list"]:
    shutil.copy(os.path.join(root, "data", "t", x["t"] + ".json"), os.path.join(tmp, "data", "t"))
top10.ROOT = tmp
a = top10.build()
t = a["pool"][0]["t"]
p = os.path.join(tmp, "data", "t", t + ".json")
d = json.load(open(p)); d["asof"] = "2026-12-01"; json.dump(d, open(p, "w"))
b = top10.build()
assert t not in [z["t"] for z in b["pool"]] and len(b["pool"]) == len(a["pool"]) - 1 and b["counts"]["late"] == a["counts"]["late"] + 1
shutil.rmtree(tmp)
print("늦은 시세 순위 시험 통과")
