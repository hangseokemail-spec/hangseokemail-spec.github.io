"""판정 채점: 기록된 판정(db/log 모델 판정, db/judgments AI 판정)을 5·20·60거래일 뒤 실제 결과와 비교한다.
사용: python3 grade.py <시세 폴더>   → db/grades.json (출처·판정·국면·기간별 성적, 판정자별 성적, 최근 판정 목록)

채점 기준
- 방향 점수: 매수 +1, 분할매수 +0.5, 관망 0, 분할매도 −0.5, 매도 −1 을 시장 대비 수익(ex)에 곱한 값(판단 수익)
- 적중: 매수 쪽은 ex>0, 매도 쪽은 ex<0. 관망은 적중률을 매기지 않고 평균 ex만 본다.
- 가격 계획: 20거래일 안에 1차 매수가 체결(저가 ≤ 매수가)됐는지, 손절가를 종가로 깼는지, 1차 매도가에 닿았는지
"""
import os, sys, json, glob, datetime as dt, numpy as np, pandas as pd
import features as F

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "db")
DIR = {"매수": 1, "분할매수": 0.5, "관망": 0, "분할매도": -0.5, "매도": -1}


def outcome(px, spy, t, date, row, raw=None, rec=None):
    """raw = 원시 봉(분할만 반영), rec = 기준일 기록 종가. 초과수익은 조정 종가끼리, 가격선 도달은 원시 봉끼리."""
    df = px.get(t)
    if df is None: return None
    d0 = pd.Timestamp(date)
    if d0 not in df.index:
        prior = df.index[df.index <= d0]
        if not len(prior): return None
        d0 = prior[-1]
    i = df.index.get_loc(d0)
    c0 = df.close.iloc[i]
    s0 = spy.loc[:d0].iloc[-1]
    res = {"days": int(len(df) - 1 - i)}
    for hzn in (5, 20, 60):
        if i + hzn < len(df):
            d1 = df.index[i + hzn]
            res[f"ex{hzn}"] = float((df.close.iloc[i + hzn] / c0 - 1) - (spy.loc[:d1].iloc[-1] / s0 - 1))
    k = F.line_scale(raw, date, rec)
    w = raw[raw.index > d0].iloc[:20] if k else []
    if len(w):
        b = (row.get("buy") or [None])[0]; s = (row.get("sell") or [None])[0]; st = row.get("stop")
        for name, line, col, hit in (("buy_fill", b, "low", lambda x: (w.low <= x).any()), ("sell_hit", s, "high", lambda x: (w.high >= x).any()), ("stop_hit", st, "close", lambda x: (w.close < x).any())):
            if line and w[col].notna().any() and (hit(line * k) or len(w) == 20): res[name] = bool(hit(line * k))   # 20거래일이 안 찼는데 아직 안 닿음은 비워 둠. 견줄 값이 모두 빈 창도 보류
    return res


def summarize(rows, key):
    out = {}
    g = pd.DataFrame(rows)
    if g.empty: return out
    for k, gg in g.groupby(key):
        e = {"n": int(len(gg))}
        for hzn in (5, 20, 60):
            col = f"ex{hzn}"
            if col not in gg or gg[col].notna().sum() == 0: continue
            x = gg[gg[col].notna()]
            dirs = x.verdict.map(DIR)
            e[f"n{hzn}"] = int(len(x))
            e[f"avg_ex{hzn}"] = round(float(x[col].mean()) * 100, 2)
            e[f"edge{hzn}"] = round(float((dirs * x[col]).mean()) * 100, 3)
            act = x[dirs != 0]
            if len(act):
                e[f"hit{hzn}"] = round(float(((np.sign(act.verdict.map(DIR)) * act[col]) > 0).mean()) * 100, 1)
        for k2 in ("buy_fill", "sell_hit", "stop_hit"):
            if k2 in gg and gg[k2].notna().any(): e[k2] = round(float(gg[k2].dropna().mean()) * 100, 1)
        out[str(k)] = e
    return out


def run(px_dir):
    logs = sorted(glob.glob(os.path.join(DB, "log", "*.json")))
    judg = sorted(glob.glob(os.path.join(DB, "judgments", "*.json")))
    tick = set()
    recs, rec = [], {}   # rec = 기준일 기록 종가(AI 판정 줄에는 없어 그날 모델 기록에서)
    for p in logs:
        L = json.load(open(p))
        rec.update({(L["date"], x["t"]): x.get("close") for x in L["rows"]})
        for x in L["rows"]:
            recs.append({"src": "모델", "date": L["date"], "t": x["t"], "verdict": x["verdict"], "phase": x.get("phase"), "row": x})
            tick.add(x["t"])
    for p in judg:
        J = json.load(open(p))
        for x in J["rows"]:
            for who, v in x.get("votes", {}).items():
                recs.append({"src": f"판정자 {who}", "date": J["basis_date"], "t": x["t"], "verdict": v["verdict"], "phase": x.get("phase"), "row": x})
            recs.append({"src": "AI 최종", "date": J["basis_date"], "t": x["t"], "verdict": x["final"]["verdict"], "phase": x.get("phase"), "row": x["final"].get("levels") or {}})
            tick.add(x["t"])
    px = {t: F.load_px(px_dir, t) for t in tick}
    raw = {t: F.load_px(px_dir, t, raw=True) for t in tick}
    spy = F.load_px(px_dir, "SPY").close
    rows = []
    for r_ in recs:
        o = outcome(px, spy, r_["t"], r_["date"], r_["row"], raw.get(r_["t"]), rec.get((r_["date"], r_["t"])))
        if not o: continue
        rows.append({"src": r_["src"], "date": r_["date"], "t": r_["t"], "verdict": r_["verdict"], "phase": r_["phase"], **o})
    today = dt.date.today()
    def since(days): return [x for x in rows if (today - dt.date.fromisoformat(x["date"])).days <= days]
    out = {"asof": str(today), "n_records": len(rows),
           "by_src": {"전체": summarize(rows, "src"), "최근13주": summarize(since(92), "src"), "최근4주": summarize(since(31), "src")},
           "by_verdict": {s: summarize([x for x in rows if x["src"] == s], "verdict") for s in sorted({x["src"] for x in rows})},
           "by_phase": summarize([x for x in rows if x["src"] == "모델"], "phase"),
           "recent": sorted([x for x in rows if x["src"] in ("AI 최종", "모델") and "ex5" in x], key=lambda x: x["date"], reverse=True)[:400]}
    json.dump(out, open(os.path.join(DB, "grades.json"), "w"), ensure_ascii=False, indent=0)
    return out


if __name__ == "__main__":
    o = run(sys.argv[1])
    print("채점 기록", o["n_records"]); print(json.dumps(o["by_src"]["전체"], ensure_ascii=False, indent=1))
