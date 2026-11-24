"""종목별 긴 기록 파일 data/h/{티커}.json: 주봉·월봉 + 과거 매수·매도 콜(화살표)과 그 성적.

- 과거 콜(2012~): 걷어가기 검증의 표본 밖 예측(그때까지의 자료로만 학습한 모델)에서 확률 상위 2%를 매수 콜, 하위 2%를 매도 콜로 본다.
  같은 종류 콜이 15거래일 안에 이어지면 첫 번째만. 성공 = 20거래일 뒤 시장(SPY) 대비 매수 콜은 앞섬, 매도 콜은 뒤처짐.
- 최근 콜: db/log 의 매일·매주 모델 판정에서 같은 기준으로.
사용(모듈): build_calls(wf_preds 경로) → db/calls_oos.json (월간 재학습 뒤)
            write_all(시세 폴더, 티커 목록) → data/h/*.json (전 종목 갱신 때)
"""
import os, json, glob, numpy as np, pandas as pd
import features as F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BUY_Q, SELL_Q, GAP = 0.98, 0.02, 15


def build_calls(wf_path):
    P = pd.read_pickle(wf_path)
    P["pct"] = P.p_up20.rank(pct=True)
    out = {}
    for t, g in P.sort_values("date").groupby("t"):
        rows, last = [], {}
        for r in g.itertuples():
            k = "buy" if r.pct > BUY_Q else ("sell" if r.pct < SELL_Q else None)
            if not k: continue
            if k in last and (r.date - last[k]).days < GAP * 1.45: continue
            last[k] = r.date
            ok = (r.ex20 > 0) if k == "buy" else (r.ex20 < 0)
            rows.append([str(r.date.date()), k, round(float(r.pct) * 100, 1), round(float(r.ex20) * 100, 2), bool(ok)])
        if rows: out[t] = rows
    json.dump({"rule": f"표본 밖 예측 상위 {round((1-BUY_Q)*100)}% 매수 콜, 하위 {round(SELL_Q*100)}% 매도 콜, {GAP}거래일 안 중복 제외, 20거래일 뒤 시장 대비로 채점",
               "calls": out}, open(os.path.join(ROOT, "db", "calls_oos.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    return out


def recent_calls(t, qs, px, spy):
    """db/log 기록에서 최근 콜(표본 밖 기간 뒤)."""
    rows, last = [], {}
    for p in sorted(glob.glob(os.path.join(ROOT, "db", "log", "*.json"))):
        L = json.load(open(p))
        x = next((r for r in L["rows"] if r["t"] == t), None)
        if not x or x.get("p_up") is None: continue
        pct = float(np.searchsorted(qs, x["p_up"] / 100) + 1) / (len(qs) + 1)
        k = "buy" if pct > BUY_Q else ("sell" if pct < SELL_Q else None)
        if not k: continue
        d = pd.Timestamp(L["date"])
        if k in last and (d - last[k]).days < GAP * 1.45: continue
        last[k] = d
        ex, ok = None, None
        if px is not None and d in px.index:
            i = px.index.get_loc(d)
            if i + 20 < len(px):
                d1 = px.index[i + 20]
                ex = float((px.close.iloc[i + 20] / px.close.iloc[i] - 1) - (spy.loc[:d1].iloc[-1] / spy.loc[:d].iloc[-1] - 1)) * 100
                ok = ex > 0 if k == "buy" else ex < 0
        rows.append([L["date"], k, round(pct * 100, 1), None if ex is None else round(ex, 2), ok])
    return rows


def bars(df, rule, n):
    g = df.resample(rule).agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    g = g.iloc[-n:]
    r = lambda s: [round(float(x), 2) for x in s]
    return {"t": [str(x.date()) for x in g.index], "o": r(g.open), "h": r(g.high), "l": r(g.low), "c": r(g.close), "v": [int(x) for x in g.volume]}


def stats(rows):
    out = {}
    for k in ("buy", "sell"):
        z = [r for r in rows if r[1] == k and r[4] is not None]
        if z:
            out[k] = {"n": len(z), "hit": round(sum(1 for r in z if r[4]) / len(z) * 100, 1), "avg": round(float(np.mean([r[3] for r in z])), 2)}
    return out


def write_all(px_dir, tickers):
    cp = os.path.join(ROOT, "db", "calls_oos.json")
    oos = json.load(open(cp))["calls"] if os.path.exists(cp) else {}
    meta = json.load(open(os.path.join(ROOT, "data", "model", "meta.json")))
    qs = meta["calibration"]["up20"]["qs"]
    spy = F.load_px(px_dir, "SPY").close
    os.makedirs(os.path.join(ROOT, "data", "h"), exist_ok=True)
    for t in tickers:
        df = F.load_px(px_dir, t)
        if df is None or len(df) < 60: continue
        old = oos.get(t, [])
        last_oos = old[-1][0] if old else "0000"
        rec = [r for r in recent_calls(t, qs, df, spy) if r[0] > last_oos]
        rows = old + rec
        out = {"t": t, "w": bars(df, "W-FRI", 300), "m": bars(df, "ME", 240),
               "calls": [r for r in rows if r[0] >= str((df.index[-1] - pd.Timedelta(days=365 * 6)).date())],
               "stats": stats(rows), "stats_since": rows[0][0] if rows else None}
        json.dump(out, open(os.path.join(ROOT, "data", "h", f"{t}.json"), "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    import sys
    if sys.argv[1] == "calls":
        o = build_calls(sys.argv[2]); print("콜 종목", len(o), "콜 수", sum(len(v) for v in o.values()))
    else:
        uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
        write_all(sys.argv[2], [x["t"] for x in uni]); print("완료")
