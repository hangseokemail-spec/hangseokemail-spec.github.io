# -*- coding: utf-8 -*-
"""토스증권 자료로 Seok's Stock 시세·종목 목록을 교차 확인한다(1단계 — 기록만, 그림자).

지휘 본부 공지(2026-11-29 17:35, core/signal/stock/inbox/…-공지-토스·한투-자료-통합.md):
- 토스·한투는 직접 부르지 않고 허브 core/toss/read.py 로만 읽는다(키를 묻지 않음).
- read.py 가 None 이면 아무것도 하지 않고 끝난다 — 시세 갱신(fetch_data.py)은 원래 원천(야후·네이버) 그대로.
- 첫 달은 두 번째 원천으로만: 시세 파일(px/·universe.json)은 고치지 않고, 결과만 data/shadow/toss_check.jsonl 에 한 줄.
- 공개 저장소에는 계산 결과(일치율·차이 난 종목과 차이 %·목록에 없는 종목 기호)만 — 토스 원자료는 올리지 않는다. 출처 "토스증권".

사용: python3 stock/tools/toss_check.py   (stock-data 워크플로가 fetch 뒤 실행, 실패해도 시세 갱신은 계속)
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "shadow", "toss_check.jsonl")
sys.path.insert(0, os.path.abspath(os.path.join(ROOT, "..", "core", "toss")))
TOL = 0.005  # 0.5% 넘게 다르면 기록
KEEP = 400   # 기록 줄 수 상한


def norm(s):
    return str(s).upper().replace("-", ".").replace("/", ".")


def main():
    try:
        from read import load  # 허브 core/toss/read.py
    except Exception as e:  # noqa: BLE001
        print("toss_check: read.py 못 읽음 —", e)
        return
    daily = load("us_daily", max_age_h=30)
    masters = {m: load("master_" + m, max_age_h=48) for m in ("nyse", "nasdaq", "amex", "kospi", "kosdaq")}
    if daily is None and not any(masters.values()):
        print("toss_check: 토스 자료 없음 — 원래 원천 그대로(기록 없음)")
        return
    items = json.load(open(os.path.join(DATA, "universe.json"), encoding="utf-8"))["items"]
    rec = {"ts": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%MZ"), "source": "토스증권"}

    # ① 미국 종가 교차 확인 — 같은 날짜 종가만 비교
    if daily is not None:
        tc = {}
        for s, bars in (daily.get("data") or {}).items():
            for b in bars or []:
                try:
                    tc.setdefault(norm(s), {})[b["d"].replace("-", "")] = float(b["c"])
                except (KeyError, TypeError, ValueError, AttributeError):
                    pass
        both, diff, stale = 0, [], 0
        for it in items:
            if it.get("m") != "US" or it.get("t") == "index" or not it.get("p"):
                continue
            t = tc.get(norm(it.get("y") or it["k"]))
            if not t:
                continue
            c = t.get(str(it.get("e")))
            if c is None:
                stale += 1  # 날짜가 달라 비교 못 함(우리 쪽이 늦거나 토스가 늦음)
                continue
            both += 1
            r = it["p"] / c - 1 if c else 0
            if abs(r) > TOL:
                diff.append([it["k"], round(r * 100, 2)])
        diff.sort(key=lambda x: -abs(x[1]))
        rec["us_close"] = {"date": daily.get("date"), "toss_n": daily.get("n"), "compared": both,
                           "match_pct": round(100 * (both - len(diff)) / both, 2) if both else None,
                           "over_0_5pct": diff[:30], "date_mismatch": stale}

    # ② 종목 목록 위생 — 우리 유니버스에 있는데 토스 종목 목록에 없는 기호(상장폐지·기호 변경 후보)
    us = set()
    for m in ("nyse", "nasdaq", "amex"):
        us |= {norm(x.get("symbol")) for x in ((masters[m] or {}).get("data") or [])}
    kr = set()
    for m in ("kospi", "kosdaq"):
        kr |= {str(x.get("symbol")) for x in ((masters[m] or {}).get("data") or [])}
    miss_us, miss_kr = [], []
    for it in items:
        if it.get("t") in ("index", "fund"):
            continue
        if it.get("m") == "US" and us:
            if norm(it.get("y") or it["k"]) not in us:
                miss_us.append(it["k"])
        elif it.get("m") == "KR" and kr:
            if str(it["k"]) not in kr:
                miss_kr.append(it["k"])
    rec["master"] = {"us_n": len(us), "kr_n": len(kr),
                     "missing_us": sorted(miss_us)[:60], "missing_us_n": len(miss_us),
                     "missing_kr": sorted(miss_kr)[:60], "missing_kr_n": len(miss_kr)}

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = open(OUT, encoding="utf-8").read().splitlines() if os.path.exists(OUT) else []
    lines.append(json.dumps(rec, ensure_ascii=False, separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines[-KEEP:]) + "\n")
    u = rec.get("us_close") or {}
    print(f"toss_check: 종가 비교 {u.get('compared')}개 · 일치 {u.get('match_pct')}% · 0.5% 넘음 {len(u.get('over_0_5pct') or [])}"
          f" · 목록에 없음 미국 {len(miss_us)}·국내 {len(miss_kr)}")


if __name__ == "__main__":
    main()
