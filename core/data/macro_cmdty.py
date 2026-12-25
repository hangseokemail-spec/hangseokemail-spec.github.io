#!/usr/bin/env python3
"""원자재 매크로 수집(O-hq-핵심매크로-원자재, 2026-12-03) — 키 없는 무료 원천, 표준 라이브러리만.

야후 일봉: WTI(CL=F)·브렌트(BZ=F)·천연가스(NG=F)·금(GC=F)·은(SI=F)·구리(HG=F)·DBC·DBA·BDRY
CFTC 분해 보고서(72hh-3qpy): 원유(WTI-PHYSICAL 067651)·금(088691)·구리(085692) 관리 자금 순포지션 ÷ 미결제약정

결과 core/series/us_cmdty.json
  - board: 항목마다 값·날짜·1주 변화·60일 변화·3년 위치(수준 백분위)
  - derived: 금/은 비율, 브렌트−WTI, 후보 M14(WTI 60일 변화율)·M15(공급형 유가 충격)·M16(DBC 60일 변화율) 원값과 3년 백분위
  - cot: 시장마다 최근 순포지션 %·3년 백분위
  - hist: 2021년부터 종가(시뮬레이션·차트용)
점수에는 쓰지 않는다 — 후보 시험은 core/factors/macro_trial_2026-12-03_사전등록_원자재.md.
실패해도 끝 상태 0(status에 오류를 적음).

쓰는 법: python3 core/data/macro_cmdty.py [--hub .] [--out 파일]
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from macro_us import COT_3Y, cot_weeks, week_prev  # noqa: E402  1주 전 보고 고르기·3년 위치 주마다 한 표본(주 2회 COT, 12/22)

UA = "Mozilla/5.0 (seoks macro_cmdty)"
SYMS = [
    ("wti", "CL=F", "WTI 원유", "달러/배럴"),
    ("brent", "BZ=F", "브렌트 원유", "달러/배럴"),
    ("natgas", "NG=F", "천연가스", "달러/MMBtu"),
    ("gold", "GC=F", "금", "달러/온스"),
    ("silver", "SI=F", "은", "달러/온스"),
    ("copper", "HG=F", "구리", "달러/파운드"),
    ("dbc", "DBC", "원자재 ETF DBC", "달러"),
    ("dba", "DBA", "농산물 ETF DBA", "달러"),
    ("bdry", "BDRY", "건화물 운임 ETF BDRY", "달러"),
]
COT = [("crude", "067651", "원유(WTI)"), ("gold", "088691", "금"), ("copper", "085692", "구리")]
HIST_FROM = "2023-06-01"
WIN = 756
MINW = 252
KST = dt.timezone(dt.timedelta(hours=9))


def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 + 3 * i)
    raise last


def yahoo(sym, rng="10y"):
    """[(날짜, 종가)] — 수정종가가 있으면 수정종가. 0 이하·빈값은 뺀다."""
    for host in ("query2", "query1"):
        try:
            j = get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
                    f"?range={rng}&interval=1d&events=div,splits")
            break
        except Exception:  # noqa: BLE001
            j = None
    if not j:
        raise RuntimeError(f"야후 {sym} 못 받음")
    r = j["chart"]["result"][0]
    ts = r.get("timestamp") or []
    q = r["indicators"]
    adj = (q.get("adjclose") or [{}])[0].get("adjclose")
    cl = adj or q["quote"][0]["close"]
    tz = dt.timezone(dt.timedelta(seconds=r["meta"].get("gmtoffset", -18000)))
    out = {}
    for t, v in zip(ts, cl):
        if v is None or v <= 0:
            continue
        out[dt.datetime.fromtimestamp(t, tz).date().isoformat()] = round(float(v), 4)
    # 12/12 굳는 시각표(core/data/SETTLE.md): 선물은 17:00 ET 세션 끝, ETF는 16:00 ET 뒤에야 그날 값 — 그 전 봉은 버린다
    # (06:05 회차 = 16:05 ET는 선물 거래 중, 18:30 회차 = 04:30 ET는 다음 날 세션 값이 그날 종가 자리에 들어옴).
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import settle as S  # noqa: E402
        return [(k, v) for k, v in sorted(out.items()) if S.is_final(sym, k)]
    except Exception:  # noqa: BLE001
        return sorted(out.items())


def cot(code):
    q = urllib.parse.urlencode({
        "$where": f"cftc_contract_market_code='{code}' AND report_date_as_yyyy_mm_dd >= '2019-01-01'",
        "$order": "report_date_as_yyyy_mm_dd",
        "$limit": "2000",
        "$select": "report_date_as_yyyy_mm_dd,open_interest_all,m_money_positions_long_all,m_money_positions_short_all",
    })
    rows = get("https://publicreporting.cftc.gov/resource/72hh-3qpy.json?" + q)
    out = []
    for r in rows:
        try:
            oi = float(r["open_interest_all"])
            net = float(r["m_money_positions_long_all"]) - float(r["m_money_positions_short_all"])
        except (KeyError, ValueError, TypeError):
            continue
        if oi > 0:
            out.append((r["report_date_as_yyyy_mm_dd"][:10], round(100 * net / oi, 2)))
    return out


def pct_rank(vals, i, win=WIN, minw=MINW):
    """vals[i]의 최근 win개(자기 포함) 안 백분위(0~100). 자료가 minw보다 적으면 None."""
    lo = max(0, i - win + 1)
    w = [v for v in vals[lo:i + 1] if v is not None]
    x = vals[i]
    if x is None or len(w) < minw:
        return None
    below = sum(1 for v in w if v < x)
    eq = sum(1 for v in w if v == x)
    return round(100 * (below + 0.5 * (eq - 1)) / (len(w) - 1), 1) if len(w) > 1 else None


def chg(vals, i, n):
    j = i - n
    if j < 0 or vals[i] is None or vals[j] is None or vals[j] == 0:
        return None
    return vals[i] / vals[j] - 1


def board_row(dates, vals, name, unit):
    i = len(vals) - 1
    c5, c60 = chg(vals, i, 5), chg(vals, i, 60)
    return {"name": name, "unit": unit, "date": dates[i], "value": vals[i],
            "chg_1w_pct": None if c5 is None else round(100 * c5, 2),
            "chg_60d_pct": None if c60 is None else round(100 * c60, 2),
            "pos_3y": pct_rank(vals, i)}


def align(series_map, keys):
    """여러 [(날짜,값)]을 공통 날짜(첫 키의 날짜 기준, 다른 것은 그날 또는 직전 값)로."""
    base = [d for d, _ in series_map[keys[0]]]
    out = {k: [] for k in keys}
    for k in keys:
        src = series_map[k]
        j, last = 0, None
        for d in base:
            while j < len(src) and src[j][0] <= d:
                last = src[j][1]
                j += 1
            out[k].append(last)
    return base, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hub", default=".")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out_path = a.out or os.path.join(a.hub, "core/series/us_cmdty.json")
    now = dt.datetime.now(KST)
    errs, data = [], {}
    for key, sym, name, unit in SYMS:
        try:
            data[key] = yahoo(sym)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{sym}: {e}")
        time.sleep(0.6)
    board = {}
    for key, sym, name, unit in SYMS:
        if key in data and len(data[key]) > 70:
            d = [x for x, _ in data[key]]
            v = [y for _, y in data[key]]
            board[key] = dict(board_row(d, v, name, unit), symbol=sym)

    derived = {}
    if {"gold", "silver"} <= data.keys():
        dts, al = align(data, ["gold", "silver"])
        r = [None if (g is None or s in (None, 0)) else round(g / s, 3) for g, s in zip(al["gold"], al["silver"])]
        derived["gold_silver"] = board_row(dts, r, "금/은 비율", "배")
    if {"brent", "wti"} <= data.keys():
        dts, al = align(data, ["brent", "wti"])
        sp = [None if (b is None or w is None) else round(b - w, 3) for b, w in zip(al["brent"], al["wti"])]
        row = board_row(dts, sp, "브렌트−WTI", "달러/배럴")
        i = len(sp) - 1
        row["chg_1w"] = None if sp[i - 5] is None else round(sp[i] - sp[i - 5], 2)
        row.pop("chg_1w_pct", None)
        row.pop("chg_60d_pct", None)
        derived["brent_wti"] = row
    cand = {}
    if "wti" in data:
        d = [x for x, _ in data["wti"]]
        v = [y for _, y in data["wti"]]
        m14 = [chg(v, i, 60) for i in range(len(v))]
        i = len(v) - 1
        cand["M14"] = {"name": "WTI 60영업일 변화율", "sign": "-", "date": d[i],
                       "raw_pct": None if m14[i] is None else round(100 * m14[i], 2),
                       "pct_3y": pct_rank(m14, i)}
    if {"wti", "copper"} <= data.keys():
        dts, al = align(data, ["wti", "copper"])
        w60 = [chg(al["wti"], i, 60) for i in range(len(dts))]
        c60 = [chg(al["copper"], i, 60) for i in range(len(dts))]
        pw = [pct_rank(w60, i) for i in range(len(dts))]
        pc = [pct_rank(c60, i) for i in range(len(dts))]
        m15 = [None if (x is None or y is None) else round(x - y, 1) for x, y in zip(pw, pc)]
        i = len(dts) - 1
        cand["M15"] = {"name": "공급형 유가 충격(WTI 60일 백분위 − 구리 60일 백분위)", "sign": "-", "date": dts[i],
                       "raw": m15[i], "wti_pct": pw[i], "copper_pct": pc[i], "pct_3y": pct_rank(m15, i)}
    if "dbc" in data:
        d = [x for x, _ in data["dbc"]]
        v = [y for _, y in data["dbc"]]
        m16 = [chg(v, i, 60) for i in range(len(v))]
        i = len(v) - 1
        cand["M16"] = {"name": "DBC 60영업일 변화율", "sign": "-", "date": d[i],
                       "raw_pct": None if m16[i] is None else round(100 * m16[i], 2),
                       "pct_3y": pct_rank(m16, i)}

    cotd = {}
    for key, code, name in COT:
        try:
            rows = cot(code)
            vals = [y for _, y in rows]
            i = len(vals) - 1
            wp, wv = week_prev(rows), cot_weeks(rows) if COT_3Y == "v2" else None   # v2 셈은 v2일 때만 — v1(1/21까지 공식) 카드가 안 쓰는 계산의 예외로 멈추지 않게(12/22 다8 세 번째)
            cotd[key] = {"name": name, "date": rows[i][0], "mm_net_pct_oi": vals[i],
                         "pct_3y": pct_rank(wv, len(wv) - 1, win=len(wv), minw=52) if COT_3Y == "v2" else pct_rank(vals, i, win=sum(d > (dt.date.fromisoformat(rows[i][0]) - dt.timedelta(days=1096)).isoformat() for d, _ in rows), minw=52),   # 12/22 — 달력 3년, 주마다 마지막 보고 하나(주 2회 공개 구간이 두 배로 세어지지 않게)
                         "chg_1w": round(vals[i] - wp[1], 2) if wp else None, "chg_from": wp[0] if wp else None,
                         "hist": [[d, y] for d, y in rows if d >= HIST_FROM]}
        except Exception as e:  # noqa: BLE001
            errs.append(f"COT {code}: {e}")
        time.sleep(0.5)

    old = {}
    if os.path.exists(out_path):
        try:
            old = json.load(open(out_path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            old = {}
    hist = old.get("hist", {})
    for key in data:
        hist[key] = [[d, v] for d, v in data[key] if d >= HIST_FROM]
    res = {
        "about": "원자재 매크로(표시·후보 시험용, 점수 밖) — O-hq-핵심매크로-원자재. 원천 야후 일봉·CFTC 분해 보고서(관리 자금). "
                 "pos_3y = 최근 756영업일 수준 백분위, COT pct_3y = 최근 156주. 후보 M14~M16 부호 −(오를수록 위험 쪽). "
                 "금·은·천연가스·브렌트·DBA·BDRY·금/은·브렌트−WTI·COT는 표시 전용.",
        # 12/25: 하나도 못 받으면 옛 값에 새 시각을 붙이지 않는다 — 해 본 시각은 status.at
        "updated": now.strftime("%Y-%m-%d %H:%M KST") if board or cotd else old.get("updated"),
        "board": board or old.get("board", {}),
        "derived": derived or old.get("derived", {}),
        "candidates": cand or old.get("candidates", {}),
        "cot": cotd or old.get("cot", {}),
        "hist": hist,
        "status": {"ok": not errs, "errors": errs, "at": now.strftime("%Y-%m-%d %H:%M KST")},
    }
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    print(f"원자재: 항목 {len(board)}·파생 {len(derived)}·후보 {len(cand)}·COT {len(cotd)} · 오류 {len(errs)}")
    for e in errs:
        print("  오류:", e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
