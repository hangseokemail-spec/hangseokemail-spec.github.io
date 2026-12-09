"""Picker 키움 교차 확인 그림자 — 기록만(판정·순위·화면 그대로). 주문 O-picker-키움교차(2026-12-09 B 실행기).

허브 core/data/kiwoom/us.json(서버 kiwoom-us 06:20)의 신고가 목록·업종별 기간 수익률(usa23000)을 Picker
chart/data/hilo.json(52주 고점·저점 거리)·chart/data/sectors.json(섹터 흐름 탭 기간 수익률)과 같은 날 나란히
chart/data/shadow/kiwoom_xcheck.jsonl에 하루 한 줄(같은 날 다시 돌면 그 줄을 바꿈). 원천(키움)은 부르지 않는다 — 풀 파일만.
why.json 대상 고르기에는 키움 신고가 목록을 참고 칸(kiwoom_high_list)으로만 — 지금은 그 TR이 꺼져 있어 비어 있음.
서버 작업 chart-kiwoom-xcheck 화~토 08:55(토큰 0).
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HUB, "chart", "data", "shadow", "kiwoom_xcheck.jsonl")
KST = dt.timezone(dt.timedelta(hours=9))
NEAR = -0.5   # kiwoom.py us_compare와 같은 잣대: 52주 고점 0.5% 안 = 신고가 근처


def jload(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def put(row):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = []
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            lines = [x for x in f.read().splitlines() if x.strip()]
    lines = [x for x in lines if json.loads(x).get("day") != row["day"]]
    lines.append(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    day = dt.datetime.now(KST).date().isoformat()
    k = jload(os.path.join(HUB, "core", "data", "kiwoom", "us.json")) or {}
    hl = jload(os.path.join(HUB, "chart", "data", "hilo.json")) or {}
    sc = jload(os.path.join(HUB, "chart", "data", "sectors.json")) or {}
    res = k.get("result") or {}
    kc = (k.get("summary") or {}).get("kiwoom") or {}
    L = hl.get("list") or {}
    highs = sorted(t for t, x in L.items() if x.get("h") is not None and x["h"] >= NEAR)
    lows = sorted(t for t, x in L.items() if x.get("l") is not None and x["l"] <= -NEAR)
    row = {"day": day, "kiwoom_asof": k.get("asof"), "picker_d": hl.get("asof"),
           "picker_high_n": len(highs), "picker_low_n": len(lows), "picker_of": len(L),
           "picker_high": highs[:60],
           "kiwoom_nh": kc.get("nh"), "kiwoom_nl": kc.get("nl"),
           "kiwoom_high_list": None}
    kh = res.get("usa24100") or res.get("usa24101") or {}
    if isinstance(kh, dict) and kh.get("syms"):
        ks = sorted(set(kh["syms"]))
        row["kiwoom_high_list"] = ks[:100]
        row["both_high"] = sorted(set(ks) & set(highs))
        row["only_picker_high"] = sorted(set(highs) - set(ks))[:60]
    row["picker_sectors"] = {x["etf"]: {p: x.get(p) for p in ("w1", "m1", "m3", "m6", "ytd")} for x in (sc.get("list") or []) if x.get("etf")}
    row["picker_sectors_d"] = sc.get("asof")
    ks = res.get("usa23000")
    row["kiwoom_sectors"] = ks if isinstance(ks, dict) and ks else None
    notes = []
    if not kc and not kh:
        notes.append("키움 미국 신고가 TR(usa24100·usa24101) 정기 실행 꺼짐 — 본문 칸 미확인(core/data/kiwoom_trs.json)")
    if row["kiwoom_sectors"] is None:
        notes.append("키움 업종별 기간 수익률(usa23000) 아직 안 받음 — Picker 값만 쌓음")
    if notes:
        row["note"] = " · ".join(notes)
    put(row)
    print(json.dumps({"day": day, "Picker 신고가 근처": len(highs), "신저가 근처": len(lows), "키움": kc or "없음",
                      "note": row.get("note", "")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
