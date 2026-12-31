#!/usr/bin/env python3
"""stock/data/px를 공동 시세 풀에서 잇는다. 바깥에서 새로 받지 않는다(12/29 석스님 "같은걸 다른 곳에서 2번 모으게 하지마").

stock-data(야후 1,648종목)가 12/28부터 쉬는 동안 px가 12/24에 멈춰, 자산관리사의 과거 성과와 흔들림이 옛값이었다.
풀에 이미 있는 일봉의 끝 부분만 읽어 새 날짜를 붙인다. 겹치는 날 종가가 0.2% 넘게 다르면(분할, 정정) 풀 전체로 다시 만들고,
풀이 더 짧으면 그 종목은 건드리지 않고 이름만 알린다. 종목 목록(universe.json)에 있는 것 모두를 똑같이 다룬다.

  python3 stock/tools/from_pool.py [--dry]     풀이 없으면 아무것도 바꾸지 않고 1로 끝난다
"""
import csv
import datetime as dt
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data as F  # noqa: E402

sys.path.insert(0, os.path.join(F.ROOT, "..", "core", "data"))
import prices as P  # noqa: E402

TAIL = 16_000  # 끝에서 이만큼(약 150일)만 읽는다. 1,648개를 통째로 읽지 않게


def tail_rows(path, size=TAIL):
    with open(path, "rb") as f:
        n = f.seek(0, 2)
        f.seek(max(0, n - size))
        t = f.read().decode("utf-8", "ignore")
    if n > size:
        t = t.split("\n", 1)[1]
    else:
        t = t.split("\n", 1)[1] if t.startswith("date") else t
    return [dict(zip(P.COLS, r)) for r in csv.reader(io.StringIO(t)) if len(r) == len(P.COLS)]


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def raw_of(rows, last):
    rows = [r for r in rows if r["date"] <= last and (num(r["close"]) or 0) > 0]
    d = [int(r["date"].replace("-", "")) for r in rows]
    return {"dates": d, "close": [num(r["close"]) for r in rows], "adj": [None] * len(d),
            "divs": [[x, F.sig(num(r["div"]))] for x, r in zip(d, rows) if num(r.get("div"))]}


def last_done(sym, now):
    """다 끝난 날까지만. 환율처럼 쉬지 않는 것은 마지막 미국 거래일까지."""
    m = P.market_of(sym)
    d = P.expected_date(sym, now) if m in ("us", "kr") else P.last_us_session(now)
    return d.isoformat()


def one(u, pool, now, dry=False):
    """(결과, 새 메타) — 결과는 same, add, full, nopool, nofile, short"""
    key = u["k"]
    path = os.path.join(pool, "bars", P.fname(u["y"]) + ".csv")
    if not os.path.exists(path):
        return "nopool", None
    old = F.load_existing(key)
    if not old or not old["dates"]:
        return "nofile", None
    last = last_done(u["y"], now)
    new = raw_of(tail_rows(path), last)
    if not new["dates"] or new["dates"][-1] <= old["dates"][-1]:
        return "same", None
    how, raw = "add", None
    if new["dates"][0] <= old["dates"][-1]:   # 겹치는 날이 있어야 같은 값인지 안다
        raw = F.merge_incremental(old, new)
    if raw is None:
        how, raw = "full", raw_of([{k: str(v) if v is not None else "" for k, v in r.items()} for r in P.read_bars(path)], last)
        a, b = (dt.datetime.strptime(str(x), "%Y%m%d") for x in (raw["dates"][0], old["dates"][0]))
        if (a - b).days > 7:
            return "short", None
    raw, _ = F.clean_series(raw, u)
    obj = F.encode(key, raw, old["sh"], old["src"])
    if old["p1"] != F.START_TS:
        obj["p1"] = old["p1"]
    if not dry:
        F.write_json(os.path.join(F.PX, f"{key}.json"), obj)
    c = raw["close"]
    return how, {"e": raw["dates"][-1], "p": F.sig(c[-1]), "pp": F.sig(c[-2]) if len(c) > 1 else None}


def main(argv=None, now=None):
    dry = "--dry" in (sys.argv[1:] if argv is None else argv)
    now = now or P.now_kst()
    pool = P.pool_dir()
    if not pool:
        print("공동 시세 풀이 없음. 아무것도 바꾸지 않음")
        return 1
    upath = os.path.join(F.DATA, "universe.json")
    doc = json.load(open(upath, encoding="utf-8"))
    n, odd = {}, []
    for u in doc["items"]:
        try:
            how, meta = one(u, pool, now, dry)
        except Exception as e:  # noqa: BLE001  한 종목이 깨져도 나머지는 잇는다
            how, meta = "error", None
            odd.append(f"{u['k']} {type(e).__name__}")
        n[how] = n.get(how, 0) + 1
        if how in ("short", "full"):
            odd.append(f"{u['k']} {how}")
        if meta:
            u.update(meta)
    if not dry and (n.get("add") or n.get("full")):
        doc["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        F.write_json(upath, doc)
    print("px 잇기", json.dumps(n, ensure_ascii=False), "살펴볼 것", odd[:20])
    return 1 if n.get("error", 0) > len(doc["items"]) * 0.05 else 0


if __name__ == "__main__":
    sys.exit(main())
