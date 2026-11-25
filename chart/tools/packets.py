"""주간 AI 검토용 자료 묶음 만들기: 시총 상위 100 + 요청 종목을 묶음 크기(주간 34개)씩 나눠 판정자 A·B·C에게 줄 파일을 만든다.
사용: python3 packets.py <작업 폴더> [--size 25]
결과: <작업 폴더>/market.json, batch_1.json … (종목별 요약 자료), list.json
"""
import os, sys, json, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def last_ai(tk):
    """지난 AI 판정과 그 뒤 결과(채점) 요약."""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "db", "judgments", "*.json")))[-4:]:
        J = json.load(open(p))
        for x in J["rows"]:
            if x["t"] == tk:
                out.append({"date": J["basis_date"], "final": x["final"]["verdict"], "conf": x["final"].get("confidence")})
    return out


def packet(tk):
    d = json.load(open(os.path.join(ROOT, "data", "t", f"{tk}.json")))
    c = d["chart"]
    n = len(c["t"])
    bars = [[c["t"][i], c["o"][i], c["h"][i], c["l"][i], c["c"][i], c["v"][i]] for i in range(max(0, n - 15), n)]
    m = d["model"]
    key_ind = {x["name"]: f"{x['value']} ({x['state']})" for x in d["indicators"]
               if x["key"] in ("rsi14", "macd_h", "adx", "ichi_cloud", "supertrend", "cmf", "mfi", "z20", "bbw_rk", "sqz_on", "wk_rsi", "obv20")}
    return {
        "t": tk, "name": d["name"], "sector": d["sector"], "price": d["price"], "chg1d": d["chg1d"], "asof": d["asof"],
        "short_history": d["short_history"], "phase": d["phase"], "stock_state": d["stock_state"], "sector_state": d["sector_state"],
        "trend": d["trend"],
        "model": {"verdict": m["verdict"], "p_up20": m["p_up"], "decile": m["dec_up"], "hist_hit": m["hist"]["hit"], "hist_ex20": m["hist"]["ex20"],
                  "p_bottom": m["p_bottom"], "p_top": m["p_top"], "base_bottom": m["base_bottom"], "base_top": m["base_top"],
                  "angles": {a["angle"]: {"score": a["score"], "plus": a["pos"], "minus": a["neg"]} for a in m["angles"]}},
        "indicators": key_ind,
        "patterns_valid": [f"{p['date']} {p['name']} ({p['effect']}, t {p['stat']['t']:+.1f})" for p in d["patterns"] if p["valid"]],
        "patterns_all": [f"{p['date']} {p['name']}" for p in d["patterns"]][:8],
        "levels": {k: d["levels"][k] for k in ("buy", "stop", "sell", "trail", "recheck")} | {
            "supports": [s["price"] for s in d["levels"]["supports"]], "resistances": [s["price"] for s in d["levels"]["resistances"]]},
        "last15": bars, "prev_ai": last_ai(tk),
        "sepa": ({k: d["sepa"].get(k) for k in ("verdict", "stage", "stage_note", "tt_pass", "tt_missing", "rs_rating", "vcp", "sell_signals", "plan", "market_exposure")}
                 if (d.get("sepa") or {}).get("ok") else (d.get("sepa") or {}).get("why")),
    }


def run(work, size=25):
    os.makedirs(work, exist_ok=True)
    ix = json.load(open(os.path.join(ROOT, "data", "index.json")))
    watch = json.load(open(os.path.join(ROOT, "db", "watch.json")))["tickers"]
    lst = [x["t"] for x in sorted([x for x in ix["list"] if x.get("top")], key=lambda x: x["rk"])]
    lst += [t for t in watch if t not in lst and os.path.exists(os.path.join(ROOT, "data", "t", f"{t}.json"))]
    json.dump({"market": ix["market"], "model": ix["model"], "asof": ix["asof"]}, open(os.path.join(work, "market.json"), "w"), ensure_ascii=False, indent=1)
    batches = [lst[i:i + size] for i in range(0, len(lst), size)]
    for k, b in enumerate(batches, 1):
        json.dump([packet(t) for t in b], open(os.path.join(work, f"batch_{k}.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"tickers": lst, "watch": watch, "batches": len(batches)}, open(os.path.join(work, "list.json"), "w"), ensure_ascii=False)
    print("종목", len(lst), "묶음", len(batches))


if __name__ == "__main__":
    size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 25
    run(sys.argv[1], size)
