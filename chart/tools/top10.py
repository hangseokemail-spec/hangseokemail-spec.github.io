"""오늘의 TOP10: 기술 지표만 보고 '지금 당장 산다면' 고를 종목(최대 10개, 없으면 0개).
선생님 지시(2026-11-25): "기술적 지표를 고려했을 때 지금 당장 내가 산다면 이것이라는 개념에서 최대 10개..
기술적으로 살 기업이 없다면 반드시 10개를 표기해야 하는게 아니라서 있는 것만 하거나 한개도 없다면 오늘은 살 기업이 없네요"

매일(engine이 index.json을 쓴 뒤) data/top10.json을 쓴다. 토큰 없음, 코드만.
조건 — 시총 상위 100 + 요청 종목 가운데
  1) 화면 판정(AI 판정이 있으면 그것, 없으면 다각도 모델)이 매수 또는 분할매수
  2) 국면이 상승 추세 또는 상승 추세 중 조정(하락 추세·조정이 깊어짐·반등은 뺌)
  3) RSI(14) 70 미만(과열 추격 매수 안 함)
  4) 지금 가격이 1차 매수가 + 하루 평균 변동폭(ATR 1배) 이하이고 손절가보다 위
     — 가격 조건은 화면이 '지금 가격'(15~30분 지연)으로 다시 따진다. 그래서 1)~3)을 통과한 후보(pool)를 모두 적는다.
정렬: 다각도 모델 점수 백분위가 높은 순. 최대 10개.
사용: python3 top10.py   (engine이 부른다)
"""
import os, json, glob, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OK_VERDICT = ("매수", "분할매수")
OK_PHASE = ("상승 추세", "상승 추세 중 조정")
RSI_MAX = 70
ATR_K = 1.0
MAX_N = 10


def build():
    ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
    watch = set(json.load(open(os.path.join(ROOT, "db", "watch.json")))["tickers"])
    meta = {}
    try:
        meta = json.load(open(os.path.join(ROOT, "data", "model", "meta.json")))
    except Exception:
        pass
    base = [x for x in ix["list"] if x.get("top") or x["t"] in watch]
    pool, cnt = [], {"base": len(base), "buy_side": 0, "phase_ok": 0, "rsi_ok": 0}
    for x in base:
        try:
            d = json.load(open(os.path.join(ROOT, "data", "t", f"{x['t']}.json")))
        except Exception:
            continue
        v, L, t = d["view"], d["levels"], d["trend"]
        if v.get("verdict") not in OK_VERDICT:
            continue
        cnt["buy_side"] += 1
        phase = v.get("phase_label") or d.get("phase")
        if phase not in OK_PHASE:
            continue
        cnt["phase_ok"] += 1
        if t.get("rsi14") is None or t["rsi14"] >= RSI_MAX:
            continue
        cnt["rsi_ok"] += 1
        fl = (d.get("ai") or {}).get("final", {}).get("levels") if v.get("src") == "ai" else None
        lv = fl or L
        buys = [b for b in (lv.get("buy") or []) if b]
        now_buy = any(r.get("when") == "지금" and "매수" in r.get("do", "") for r in (v.get("plan") or []))
        pool.append({
            "t": d["ticker"], "n": d["name"], "s": d.get("sector"), "rk": d.get("rank"), "v": v["verdict"], "src": v.get("src"),
            "conf": v.get("confidence"), "p": phase, "pct": d["model"].get("pct"), "dec": d["model"].get("dec_up"),
            "rsi": round(t["rsi14"], 1), "atr": round(t["atr14"], 2), "close": d["price"], "asof": d["asof"],
            "buy": buys, "stop": lv.get("stop"), "sell": [s for s in (lv.get("sell") or []) if s], "now_buy": now_buy,
            "headline": v.get("headline", ""),
        })
    pool.sort(key=lambda z: -(z["pct"] or 0))
    # 종가 기준으로 미리 한 번 고른 결과(화면은 지금 가격으로 다시 고른다)
    def ok_at(z, px):
        b1 = z["buy"][0] if z["buy"] else None
        if z["stop"] is not None and px <= z["stop"]:
            return False
        return z["now_buy"] or (b1 is not None and px <= b1 + ATR_K * z["atr"])
    picks = [z["t"] for z in pool if ok_at(z, z["close"])][:MAX_N]
    tail = (meta.get("calibration", {}).get("up20", {}) or {}).get("tail", {})
    out = {
        "asof": ix["asof"], "made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "market": ix.get("market", {}),
        "rule": {"verdict": list(OK_VERDICT), "phase": list(OK_PHASE), "rsi_max": RSI_MAX, "atr_k": ATR_K, "max": MAX_N},
        "counts": cnt, "pool": pool, "picks_close": picks,
        "hist": {"상위 10%": tail.get("상위 10%"), "상위 2%": tail.get("상위 2%")},
    }
    json.dump(out, open(os.path.join(ROOT, "data", "top10.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    return out


if __name__ == "__main__":
    o = build()
    print("오늘의 TOP10(종가 기준):", o["picks_close"], "| 후보", [z["t"] for z in o["pool"]], "| 단계별", o["counts"])
