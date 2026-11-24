"""차트 분석 엔진: 종목 하나의 국면·추세·패턴·가격대·규칙 점수를 계산해 JSON으로 만든다.
사용: python3 engine.py <시세 CSV 폴더> <출력 폴더> [티커 ...]
시세 CSV 형식: ts,open,high,low,close,adjclose,volume (야후 차트 API 일봉)
"""
import os, sys, json, csv, math, numpy as np, pandas as pd, talib
from signals import load_csv, detect

HERE = os.path.dirname(os.path.abspath(__file__))
STATS = json.load(open(os.path.join(HERE, "..", "data", "stats.json")))
VOL_CUT = STATS["meta"]["vol_cut"]
SECTOR_ETF = {"Information Technology": "XLK", "Financials": "XLF", "Health Care": "XLV", "Consumer Discretionary": "XLY",
              "Consumer Staples": "XLP", "Energy": "XLE", "Industrials": "XLI", "Materials": "XLB", "Utilities": "XLU",
              "Real Estate": "XLRE", "Communication Services": "XLC"}
SECTOR_KO = {"Information Technology": "정보기술", "Financials": "금융", "Health Care": "헬스케어", "Consumer Discretionary": "경기소비재",
             "Consumer Staples": "필수소비재", "Energy": "에너지", "Industrials": "산업재", "Materials": "소재", "Utilities": "유틸리티",
             "Real Estate": "부동산", "Communication Services": "커뮤니케이션"}
CHART_BARS = 320


def r(x, n=2):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(float(x), n)


def state4(r12, r1):
    if r12 is None or r1 is None: return None
    if r12 >= 0: return "상승" if r1 >= 0 else "조정"
    return "반등" if r1 >= 0 else "하락"


def series_state(c):
    r12 = c.iloc[-1] / c.iloc[-253] - 1 if len(c) > 253 else None
    r1 = c.iloc[-1] / c.iloc[-22] - 1 if len(c) > 22 else None
    return r12, r1, state4(r12, r1)


def vol_group(v):
    if v is None: return None
    return "저변동" if v < VOL_CUT[0] else ("중변동" if v <= VOL_CUT[1] else "고변동")


def stat_for(sig, st, vg):
    s = STATS["signals"].get(sig)
    if not s: return None
    for key, lab in ((f"{st}|{vg}", f"{st} 국면·{vg}"), (st, f"{st} 국면"), (None, "전체")):
        if key is None:
            c = s["all"]
        elif "|" in key:
            c = s["state_vol"].get(key)
        else:
            c = s["state"].get(key)
        if c and c["n"] >= 300:
            return {"cond": lab, **c}
    return {"cond": "전체", **s["all"]}


def levels(df, price, atr):
    """스윙 고점·저점 군집으로 지지·저항 가격대."""
    h, l = df.high.values[-260:], df.low.values[-260:]
    k = 5; piv = []
    for i in range(k, len(h) - k):
        if h[i] == h[i - k:i + k + 1].max(): piv.append((h[i], i))
        if l[i] == l[i - k:i + k + 1].min(): piv.append((l[i], i))
    piv.sort()
    tol = max(0.6 * atr, price * 0.012)
    clusters = []
    for p, i in piv:
        if clusters and p - clusters[-1]["hi"] <= tol:
            cl = clusters[-1]; cl["ps"].append(p); cl["hi"] = p; cl["last"] = max(cl["last"], i)
        else:
            clusters.append({"ps": [p], "hi": p, "last": i})
    out = []
    n = len(h)
    for cl in clusters:
        lvl = float(np.mean(cl["ps"]))
        out.append({"price": r(lvl), "touches": len(cl["ps"]), "days_ago": int(n - 1 - cl["last"])})
    sup = sorted([x for x in out if x["price"] < price * 0.995], key=lambda x: -x["price"])[:4]
    res = sorted([x for x in out if x["price"] > price * 1.005], key=lambda x: x["price"])[:4]
    return sup, res


def analyze(tk, data_dir, meta, mkt, sector_states):
    df = load_csv(os.path.join(data_dir, f"{tk}.csv"))
    if len(df) < 300: return None
    c, h, l, v = df.close, df.high, df.low, df.volume
    price = float(c.iloc[-1]); prev = float(c.iloc[-2])
    ma20, ma50, ma200 = c.rolling(20).mean(), c.rolling(50).mean(), c.rolling(200).mean()
    atr = talib.ATR(h.values, l.values, c.values, 14)
    rsi = talib.RSI(c.values, 14)
    ret = c.pct_change()
    vol60 = float(ret.iloc[-60:].std() * np.sqrt(252))
    vg = vol_group(vol60)
    r12, r1, st = series_state(c)
    r12_1 = c.iloc[-22] / c.iloc[-253] - 1 if len(c) > 253 else None
    hi252 = float(h.iloc[-252:].max()); lo252 = float(l.iloc[-252:].min())
    near52 = price / hi252
    mad = float(ma20.iloc[-1] / ma200.iloc[-1]) if ma200.iloc[-1] else None
    slope200 = float(ma200.iloc[-1] / ma200.iloc[-21] - 1)
    above200 = price > ma200.iloc[-1]
    max1m = float(ret.iloc[-21:].max())
    relvol = float(v.iloc[-1] / v.iloc[-51:-1].mean()) if v.iloc[-51:-1].mean() > 0 else None
    a = float(atr[-1])

    # 국면 해석: 상승 추세 중 조정인가, 하락 추세인가
    if st == "상승":
        phase = "상승 추세"; phase_note = "12개월·1개월 수익률이 모두 플러스"
    elif st == "조정":
        if above200:
            phase = "상승 추세 중 조정"; phase_note = "장기 상승 추세가 살아 있고 최근 1개월만 밀림(200일선 위)"
        else:
            phase = "조정이 깊어짐"; phase_note = "장기 수익률은 플러스지만 200일선 아래로 내려옴"
    elif st == "반등":
        phase = "하락 추세 중 반등"; phase_note = "12개월 수익률은 마이너스, 최근 1개월만 반등"
    else:
        phase = "하락 추세"; phase_note = "12개월·1개월 수익률이 모두 마이너스, 매수 보류 구간"

    # 최근 10거래일 신호와 검증 통계
    ev = detect(df); n = len(df)
    mstate = mkt["state"]
    pats = []
    for i, nm, d, kind in ev:
        if i < n - 10: continue
        s = stat_for(nm, mstate, vg)
        valid = bool(s and s.get("t") is not None and abs(s["t"]) >= 2 and s["n"] >= 300)
        pats.append({"date": str(df.index[i].date()), "name": nm, "kind": kind, "dir": d, "stat": s, "valid": valid,
                     "effect": ("맞는 편" if s and s["ex"] > 0 else "틀리는 편") if valid else "근거 없음"})
    pats.sort(key=lambda x: (x["date"], x["valid"]), reverse=True)

    # 규칙 점수 (근거 등급 A·B 기법만)
    items = []
    def add(name, val, pts, ev_grade, why):
        items.append({"name": name, "value": val, "points": pts, "grade": ev_grade, "why": why})
    add("시장 국면(SPY)", mkt["state"], {"상승": 2, "조정": 0, "반등": -1, "하락": -2}.get(mkt["state"], 0), "A",
        "시장이 하락 국면 뒤에는 상승 신호의 신뢰도가 떨어짐")
    sec = sector_states.get(meta.get("sector_etf"))
    if sec:
        add(f"섹터 추세({meta.get('sector_etf')})", "200일선 위" if sec["above200"] else "200일선 아래", 0.5 if sec["above200"] and sec["r6"] > 0 else (-0.5 if not sec["above200"] and sec["r6"] < 0 else 0), "A",
            "강한 섹터 안의 종목이 더 잘 감")
    add("200일선 위치", f"{(price / ma200.iloc[-1] - 1) * 100:+.1f}%", 1 if above200 else -1, "B", "200일선 아래는 하락 추세 후보")
    add("200일선 기울기(20일)", f"{slope200 * 100:+.2f}%", 0.5 if slope200 > 0 else -0.5, "B", "장기 추세의 방향")
    if r12_1 is not None:
        add("12개월 수익률(최근 1개월 제외)", f"{r12_1 * 100:+.1f}%", 1 if r12_1 > 0 else -1, "A", "시계열 모멘텀")
    add("52주 고점 근접도", f"{near52 * 100:.1f}%", 1 if near52 >= 0.9 else (0 if near52 >= 0.75 else -1), "A", "고점에 가까울수록 이후 수익이 나음")
    if mad: add("이동평균 괴리(21/200)", f"{mad:.3f}", 0.5 if mad > 1 else -0.5, "B", "단기 평균이 장기 평균 위면 상승 추세")
    vp = [p for p in pats if p["valid"]]
    psum = sum((1 if p["stat"]["ex"] > 0 else -1) * p["dir"] * 0.5 for p in vp)
    if vp:
        add("검증된 최근 패턴", f"{len(vp)}개", max(-1, min(1, psum)), "검증", "현재 국면·변동성 조건에서 |t|≥2인 패턴만")
    if max1m > 0.08:
        add("최근 1개월 하루 급등", f"{max1m * 100:+.1f}%", -0.5, "A", "하루 폭등 직후 추격매수는 이후 수익이 낮음")
    total = round(sum(x["points"] for x in items), 2)
    if total >= 4: verdict = "매수"
    elif total >= 1.5: verdict = "분할매수"
    elif total > -1.5: verdict = "관망"
    elif total > -4: verdict = "분할매도"
    else: verdict = "매도"
    if phase == "하락 추세" and verdict in ("매수", "분할매수"): verdict = "관망"

    # 가격대
    sup, res = levels(df, price, a)
    ma_lv = [("20일선", float(ma20.iloc[-1])), ("50일선", float(ma50.iloc[-1])), ("200일선", float(ma200.iloc[-1]))]
    cands = sorted({round(x["price"], 2) for x in sup} | {round(p, 2) for _, p in ma_lv if p < price}, reverse=True)
    buys = []
    if phase in ("상승 추세", "상승 추세 중 조정", "조정이 깊어짐", "하락 추세 중 반등"):
        for p in cands:
            if p >= price - 0.3 * a: continue
            if buys and buys[-1] - p < 0.8 * a: continue
            buys.append(p)
            if len(buys) == 3: break
    stop = r((buys[-1] if buys else price) - 1.5 * a)
    chand = float(h.iloc[-22:].max()) - 3 * a
    sells = [x["price"] for x in res[:2]]
    if r(hi252) not in sells and hi252 > price * 1.005: sells = sorted(set(sells + [r(hi252)]))[:2]
    while len(sells) < 2:  # 저항이 부족하면 ATR 배수로 다음 목표
        base = sells[-1] if sells else max(price, hi252)
        sells.append(r(base + 2 * a))

    tail = df.iloc[-CHART_BARS:]
    t = [str(x.date()) for x in tail.index]
    def ser(s): return [r(x) for x in s.iloc[-CHART_BARS:].values]
    out = {
        "ticker": tk, "name": meta.get("name", tk), "sector": SECTOR_KO.get(meta.get("sector"), meta.get("sector")),
        "sector_etf": meta.get("sector_etf"), "asof": str(df.index[-1].date()),
        "price": r(price), "chg1d": r((price / prev - 1) * 100),
        "market": mkt, "sector_state": ({"state": sec["state"], "r6": r(sec["r6"] * 100, 1), "r1": r(sec["r1"] * 100, 1), "above200": sec["above200"]} if sec else None),
        "stock_state": {"state": st, "r12": r(r12 * 100 if r12 is not None else None, 1), "r1": r(r1 * 100 if r1 is not None else None, 1)},
        "phase": phase, "phase_note": phase_note,
        "trend": {"ma20": r(ma20.iloc[-1]), "ma50": r(ma50.iloc[-1]), "ma200": r(ma200.iloc[-1]), "dist200": r((price / ma200.iloc[-1] - 1) * 100, 1),
                  "slope200": r(slope200 * 100), "r12_1": r(r12_1 * 100 if r12_1 is not None else None, 1), "near52": r(near52 * 100, 1),
                  "hi52": r(hi252), "lo52": r(lo252), "mad": r(mad, 3), "rsi14": r(rsi[-1], 1), "atr14": r(a), "atr_pct": r(a / price * 100),
                  "vol60": r(vol60 * 100, 1), "vol_group": vg, "max1m": r(max1m * 100, 1), "relvol": r(relvol)},
        "patterns": pats,
        "levels": {"supports": sup, "resistances": res, "buy": buys, "sell": sells, "stop": stop, "trail": r(chand)},
        "score": {"total": total, "items": items}, "verdict": verdict,
        "chart": {"t": t, "o": ser(df.open), "h": ser(h), "l": ser(l), "c": ser(c), "v": [int(x) for x in v.iloc[-CHART_BARS:].values],
                  "ma20": ser(ma20), "ma50": ser(ma50), "ma200": ser(ma200)},
        "ai": None,
    }
    return out


def market_and_sectors(data_dir):
    spy = load_csv(os.path.join(data_dir, "SPY.csv")).close
    r12, r1, st = series_state(spy)
    mkt = {"state": st, "r12": r(r12 * 100, 1), "r1": r(r1 * 100, 1), "above200": bool(spy.iloc[-1] > spy.rolling(200).mean().iloc[-1]),
           "asof": str(spy.index[-1].date())}
    secs = {}
    for etf in SECTOR_ETF.values():
        p = os.path.join(data_dir, f"{etf}.csv")
        if not os.path.exists(p): continue
        s = load_csv(p).close
        r12s, r1s, sts = series_state(s)
        secs[etf] = {"above200": bool(s.iloc[-1] > s.rolling(200).mean().iloc[-1]), "r6": float(s.iloc[-1] / s.iloc[-127] - 1),
                     "r1": float(r1s), "r12": float(r12s), "state": sts}
    return mkt, secs


if __name__ == "__main__":
    data_dir, out_dir = sys.argv[1], sys.argv[2]
    cons = {row["Symbol"].replace(".", "-"): row for row in csv.DictReader(open(os.path.join(data_dir, "..", "constituents.csv")))}
    tickers = sys.argv[3:] or sorted(cons)
    mkt, secs = market_and_sectors(data_dir)
    os.makedirs(os.path.join(out_dir, "t"), exist_ok=True)
    index = []
    for tk in tickers:
        row = cons.get(tk, {})
        meta = {"name": row.get("Security", tk), "sector": row.get("GICS Sector"), "sector_etf": SECTOR_ETF.get(row.get("GICS Sector"))}
        try:
            res = analyze(tk, data_dir, meta, mkt, secs)
        except Exception as e:
            print("실패", tk, e); continue
        if not res: continue
        p = os.path.join(out_dir, "t", f"{tk}.json")
        if os.path.exists(p):  # AI 판정은 보존
            try:
                old = json.load(open(p))
                if old.get("ai"): res["ai"] = old["ai"]
            except Exception:
                pass
        json.dump(res, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
        index.append({"t": tk, "n": res["name"], "s": res["sector"], "v": res["verdict"], "p": res["phase"], "ai": bool(res["ai"])})
    if len(tickers) > 20:
        json.dump({"asof": mkt["asof"], "market": mkt, "list": index}, open(os.path.join(out_dir, "index.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("완료", len(index), "시장", mkt)
