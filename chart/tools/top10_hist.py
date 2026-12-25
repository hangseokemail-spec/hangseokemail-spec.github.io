"""오늘의 TOP10 기록과 그 뒤 성적 — 달력에서 지난 날을 눌러 그날 화면과 결과를 본다(토큰 없음, 코드만).
선생님 지시(2026-11-26): "이것도 매일 기록 남기고 db에 넣고.. 지난 날 다시 볼 수 있게 해줘. 달력에서 그 날 클릭하면
그 날의 화면으로.. 그래야 이걸 얼마나 신뢰할 수 있는지 직관적으로 알 듯"

두 가지 기록
  실제(real) — 매일 engine이 쓴 data/top10.json을 그대로 db/top10/{기준일}.json에 남긴다(그날 시장 꼭지·바닥 점검·SEPA 결론도 함께).
                그 뒤 성적은 매일 시세로 다시 계산: 고른 날 종가에 샀다면 5·20·60거래일 뒤(아직이면 지금까지) 수익과 SPY 대비.
  모의(sim)  — 기록이 쌓이기 전에도 믿을 만한지 보려고, 같은 규칙을 지난 3년 매주(표본 밖 모델 예측) 다시 돌린 결과.
                월간 재학습 뒤 wf_all.pkl(그 달 표본 밖 예측)로 다시 만든다. 지금 시총 상위 100으로 과거를 본 것이라 생존 편향이 있다.
화면 파일: data/top10_hist.json(달력 요약·성적), 하루 화면: db/top10/{날짜}.json(실제), db/top10/sim.json(모의 전부)

사용: python3 top10_hist.py daily PX_DIR              (매일, engine 뒤 — 기록 + 성적)
      python3 top10_hist.py sim PX_DIR WF_ALL.pkl [년]  (월간 재학습 뒤 — 모의 다시 만들기, 기본 3년)
      python3 top10_hist.py backfill                    (git 기록에서 지난 top10.json을 꺼내 실제 기록 채우기, 한 번)
"""
import os, sys, json, glob, subprocess
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
DB = os.path.join(ROOT, "db", "top10")
OUT = os.path.join(ROOT, "data", "top10_hist.json")
HZ = (5, 20, 60)


def _j(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return d


def _dump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(o, open(p, "w"), ensure_ascii=False, separators=(",", ":"))


def archive():
    """오늘 top10.json → db/top10/{asof}.json (같은 기준일이면 덮어씀). SEPA 결론·시장 점검을 붙여 그날 화면을 그대로 다시 그릴 수 있게."""
    t = _j(os.path.join(ROOT, "data", "top10.json"))
    if not t: return None
    ix = _j(os.path.join(ROOT, "data", "index.json"), {})
    sv = {x["t"]: {k: x.get(k) for k in ("sv", "st", "tt", "rs")} for x in ix.get("list", [])}
    for z in t["pool"]: z["sepa"] = sv.get(z["t"])
    t["turn"] = (ix.get("market") or {}).get("turn") or t.get("market", {}).get("turn")
    _dump(t, os.path.join(DB, f"{t['asof']}.json"))
    return t["asof"]


def backfill():
    """git 기록에서 기준일별 마지막 top10.json을 꺼내 실제 기록으로(기록을 시작하기 전 날들)."""
    root = os.path.abspath(os.path.join(ROOT, ".."))
    log = subprocess.run(["git", "log", "--format=%H", "--", "chart/data/top10.json"], cwd=root, capture_output=True, text=True).stdout.split()
    seen = set()
    for h in log:   # 최근 것부터 — 기준일마다 마지막 판만
        raw = subprocess.run(["git", "show", f"{h}:chart/data/top10.json"], cwd=root, capture_output=True, text=True).stdout
        try:
            t = json.loads(raw)
        except Exception:
            continue
        if t["asof"] in seen: continue
        seen.add(t["asof"])
        p = os.path.join(DB, f"{t['asof']}.json")
        if not os.path.exists(p):
            t.setdefault("turn", (t.get("market") or {}).get("turn"))
            _dump(t, p)
            print("채움:", t["asof"], t["picks_close"])


def _closes(px_dir, tks):
    import features as F
    out = {}
    for t in set(tks) | {"SPY"}:
        df = F.load_px(px_dir, t)
        if df is not None: out[t] = df.close
    return out


def _after(s, d0):
    """기준일 조정 종가에 샀다면 5·20·60거래일 뒤 수익률, 지금까지 수익률·지난 거래일 수. 기준일 봉이 없으면 None.
    12/22 다4 — 적어 둔 기록 종가를 매수가로 쓰면 그 뒤 배당·분할로 다시 조정된 시세와 섞여 종목만 손해로 잡혔다(SPY는 조정끼리)."""
    if s is None or pd.Timestamp(d0) not in s.index: return None
    s = s[s.index >= pd.Timestamp(d0)]
    if not len(s): return None
    p0 = float(s.iloc[0])
    o = {"n": len(s) - 1, "now": round((float(s.iloc[-1]) / p0 - 1) * 100, 2)}
    for h in HZ:
        o[f"r{h}"] = round((float(s.iloc[h]) / p0 - 1) * 100, 2) if len(s) > h else None
    return o


def _summ(days):
    """고른 종목 하나하나를 표본으로: 20거래일 뒤 SPY보다 잘 간 비율·평균 초과수익(끝난 것만), 5일도."""
    out = {"days": len(days), "days_with_picks": sum(1 for d in days.values() if d["n"]), "picks": sum(d["n"] for d in days.values())}
    for h in (5, 20, 60):
        ex = [p[f"x{h}"] for d in days.values() for p in d["picks"] if p.get(f"x{h}") is not None]
        out[f"n{h}"] = len(ex)
        out[f"hit{h}"] = round(float(np.mean([e > 0 for e in ex])) * 100, 1) if ex else None
        out[f"ex{h}"] = round(float(np.mean(ex)), 2) if ex else None
        out[f"med{h}"] = round(float(np.median(ex)), 2) if ex else None
    xn = [p["xnow"] for d in days.values() for p in d["picks"] if p.get("xnow") is not None and (p.get("since") or 0) > 0]
    if xn: out.update({"n_now": len(xn), "hit_now": round(float(np.mean([e > 0 for e in xn])) * 100, 1), "ex_now": round(float(np.mean(xn)), 2)})
    yr = {}
    for d, x in days.items():
        for p in x["picks"]:
            if p.get("x20") is not None: yr.setdefault(d[:4], []).append(p["x20"])
    out["by_year"] = {y: {"n": len(v), "hit20": round(float(np.mean([e > 0 for e in v])) * 100, 1), "ex20": round(float(np.mean(v)), 2)} for y, v in sorted(yr.items())}
    return out


def real_perf(px_dir):
    files = sorted(glob.glob(os.path.join(DB, "20*.json")))
    snaps = {os.path.basename(f)[:10]: _j(f) for f in files}
    tks = {t for s in snaps.values() for t in s.get("picks_close", [])}
    import features as F
    C = _closes(px_dir, tks)
    R = {t: F.load_px(px_dir, t, raw=True) for t in tks}
    days = {}
    for d, s in snaps.items():
        pool = {z["t"]: z for z in s["pool"]}
        spy = _after(C.get("SPY"), d)
        picks = []
        for t in s.get("picks_close", []):
            z = pool.get(t, {})
            a = _after(C.get(t), d)
            row = {"t": t, "n": z.get("n"), "v": z.get("v"), "p": z.get("p"), "px": z.get("close"), "b1": (z.get("buy") or [None])[0], "stop": z.get("stop"),
                   "sv": (z.get("sepa") or {}).get("sv")}
            if a:
                row.update({"since": a["n"], "now": a["now"], "xnow": round(a["now"] - spy["now"], 2) if spy else None})
                for h in HZ:
                    row[f"r{h}"] = a[f"r{h}"]
                    row[f"x{h}"] = round(a[f"r{h}"] - spy[f"r{h}"], 2) if (a[f"r{h}"] is not None and spy and spy[f"r{h}"] is not None) else None
                # 손절선을 종가로 깬 적이 있나
                k = F.line_scale(R.get(t), d, z.get("close"))
                if z.get("stop") is not None and k:   # 선은 분할만 옮기고 원시 종가와 견줌(grade.py·sayo.py와 같게 '<')
                    ss = R[t].close; ss = ss[ss.index > pd.Timestamp(d)].dropna()   # 종가가 빈 봉은 뺌 — 모두 비면 판정 보류(NaN < 선 = 거짓이 '안 깸'으로 적히던 것)
                    if len(ss): row["stop_hit"] = bool(float(ss.min()) < z["stop"] * k)   # 뒤 봉이 아직 없으면 비워 둠('안 깸'과 구별). 화면 뜻대로 '그 뒤 지금까지'
            picks.append(row)
        tn = s.get("turn") or {}
        days[d] = {"n": len(picks), "picks": picks, "spy": spy, "mkt": (s.get("market") or {}).get("state"),
                   "phase": tn.get("phase"), "expo": tn.get("exposure"), "top": tn.get("top_score"), "bot": tn.get("bottom_score")}
    return days


def sim(px_dir, wf_path, years=3):
    """같은 규칙을 지난 n년 매주 다시 돌린다: 표본 밖 확률 → 10단계(지금 모델 경계) → 판정, 점수 하한, 국면, RSI, 1차 매수가 + ATR 1배 이하·손절 위.
    모의에는 AI 판정이 없어 판정 = 다각도 모델 판정뿐이다(매수 쪽 = 8단계 이상). 그래서 점수 하한(top10.DEC_MIN, 6단계)은 여기서는 늘 통과하고,
    실제 화면에서 'AI 판정은 매수 쪽인데 모델 점수는 낮은' 종목을 막는 데 쓰인다 — 그런 종목의 성적은 모의 기록으로 알 수 없다."""
    import talib, engine as E, model as M, top10 as T
    import features as F
    meta = _j(os.path.join(ROOT, "data", "model", "meta.json"))
    cuts = meta["calibration"]["up20"]["cuts"]
    uni = _j(os.path.join(ROOT, "db", "universe.json"))
    tops = {x["t"]: x for x in uni["list"] if x.get("top100")}
    W = pd.read_pickle(wf_path)
    W = W[W.t.isin(tops)]
    start = W.date.max() - pd.DateOffset(years=years)
    W = W[W.date > start]
    px = {t: F.load_px(px_dir, t) for t in W.t.unique()}
    spy = F.load_px(px_dir, "SPY").close
    days = {}
    for d, g in W.groupby("date"):
        pool = []
        for r_ in g.itertuples():
            df = px.get(r_.t)
            if df is None: continue
            df = df[df.index <= d]
            if len(df) < 260: continue
            dec = int(np.searchsorted(cuts, r_.p, side="right") + 1)
            c = df.close; price = float(c.iloc[-1])
            r12 = float(c.iloc[-1] / c.iloc[-253] - 1); r1 = float(c.iloc[-1] / c.iloc[-22] - 1)
            ma = [float(c.rolling(n).mean().iloc[-1]) for n in (20, 50, 200)]
            phase, _ = E.phase_of(E.state4(r12, r1), price > ma[2])
            v = str(M.verdict_from(np.array([dec]), np.array([phase == "하락 추세"]))[0])
            if v not in T.OK_VERDICT or dec < T.DEC_MIN or phase not in T.OK_PHASE: continue
            rsi = float(talib.RSI(c.values, 14)[-1])
            if rsi >= T.RSI_MAX: continue
            a = float(talib.ATR(df.high.values, df.low.values, c.values, 14)[-1])
            lv = E.build_levels(df, price, a, v, ma)
            b1 = lv["buy"][0] if lv["buy"] else None
            if lv["stop"] is not None and price <= lv["stop"]: continue
            if not (v == "매수" or (b1 is not None and price <= b1 + T.ATR_K * a)): continue
            pool.append({"t": r_.t, "n": tops[r_.t].get("name") or tops[r_.t].get("n"), "v": v, "p": phase, "px": round(price, 2), "b1": b1, "stop": lv["stop"],
                         "rsi": round(rsi, 1), "pct": round(float(r_.p), 4),
                         "x5": round(float(r_.ex5) * 100, 2), "x20": round(float(r_.ex20) * 100, 2)})
        pool.sort(key=lambda z: -z["pct"])
        picks = pool[:T.MAX_N]
        sp = _after(spy, d)
        days[str(d.date())] = {"n": len(picks), "picks": picks, "spy": sp, "expo": float(g.expo.iloc[0]) if "expo" in g else None}
    _dump({"made": pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "model": meta["version"], "years": years,
           "note": "지금 시총 상위 100 종목으로 지난 n년 매주(표본 밖 예측) 같은 규칙을 다시 돌린 모의 기록 — 생존 편향 있음, 종가에 샀다고 보고 거래비용 뺌 없음",
           "days": days}, os.path.join(DB, "sim.json"))
    return days


def write(real):
    S = _j(os.path.join(DB, "sim.json"), {"days": {}})
    sd = S.get("days", {})
    out = {"made": pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
           "real": {d: {"n": x["n"], "picks": [{k: p.get(k) for k in ("t", "v", "sv", "now", "xnow", "x5", "x20", "x60", "since", "stop_hit")} for p in x["picks"]],
                        "spy_now": (x["spy"] or {}).get("now"), "phase": x.get("phase"), "expo": x.get("expo")} for d, x in real.items()},
           "sim": {d: {"n": x["n"], "x20": round(float(np.mean([p["x20"] for p in x["picks"]])), 2) if x["n"] else None,
                       "x5": round(float(np.mean([p["x5"] for p in x["picks"]])), 2) if x["n"] else None} for d, x in sd.items()},
           "summary": {"real": _summ(real), "sim": {**_summ(sd), "years": S.get("years"), "model": S.get("model"), "note": S.get("note")}}}
    _dump(out, OUT)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    if cmd == "backfill":
        backfill()
    elif cmd == "sim":
        d = sim(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
        print("모의:", len(d), "주")
    if cmd in ("daily", "backfill", "sim"):
        px_dir = sys.argv[2] if len(sys.argv) > 2 and cmd != "backfill" else "/tmp/chart_px"
        if cmd == "daily": print("기록:", archive())
        o = write(real_perf(px_dir))
        print("실제:", o["summary"]["real"]); print("모의:", {k: v for k, v in o["summary"]["sim"].items() if k != "note"})
