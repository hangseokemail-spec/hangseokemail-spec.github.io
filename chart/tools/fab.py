"""석스 Fab·주도주 준비 — 맥박 탭 '주도주 준비' 칸(주문 O-picker-주도주준비도, 2026-12-19 석스님 04:33·04:45).
칸 정의는 사전 등록 core/factors/fab/prereg.md 2·3절 그대로(시험 코드 core/factors/fab/fab_test.py와 같은 식). 칸을 더하면 새 사전 등록.
판정(core/factors/fab/결과.md): 종목 점수 SF1(실적 가속 2·수축 1)은 약하게 통과, 시장 준비도는 방향 신호 기각·급락 보강 H2 실패
→ 화면에는 사실 숫자 + 명단만, 준비도 C0와 H2 결합 확률은 그림자 기록(chart/data/shadow/fab_readiness.jsonl, 화면 0).

쓰는 곳
  engine.py _finish(전 종목 판, 장중 아님) → attach(...) → market_turn.json turn.fab (판 잠금이 snap.turn으로 함께 찍음)
  python3 fab.py backfill [--px <시세 폴더>]   # 첫 채움: chart/data/fab_series.json(2017~ 날짜별 M1~M6·M3n). 기본은 공동 시세 풀(prices.get_daily)
  python3 fab.py attach   [--px <시세 폴더>]   # 엔진을 돌리지 않고 지금 market_turn.json(turn.asof)에 fab만 붙임(첫 채움 직후 한 번)
  python3 fab.py selftest                     # 166종목 시험판(stock/data/px)으로 다시 계산해 core/factors/fab/market_series.csv와 맞는지
"""
import os, sys, json, math, datetime as dt
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(CH, ".."))
SERIES = os.path.join(CH, "data", "fab_series.json")
SHADOW = os.path.join(CH, "data", "shadow", "fab_readiness.jsonl")
FUND = os.path.join(ROOT, "stock", "data", "fund", "US_STOCK.json")
FAB = os.path.join(ROOT, "core", "factors", "fab")
W_SF1 = {"ESR": 2, "VCP": 1}          # result.json SF1_가중(TPR·RPR·BR 0) — 학습 구간에서 고른 값, 바꾸지 않음
COMP = ["M1", "M2", "M3", "M4", "M5", "M6"]
SERIES_FROM = "2017-01-01"           # 3년 백분위의 3년 백분위(C0)가 2023-01에 온전하려면 M이 2017부터 필요
TAIL = 520                           # 매일 계산에 쓰는 마지막 거래일 수(가장 긴 창 252+21보다 넉넉히)
NOTE = "사실 숫자·예측 아님 — 준비도(c0)는 방향 신호 시험에서 기각, 급락 보강(H2)은 기준 미달이라 기록만"


def _r(x, n=1):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else round(x, n)


# ---------------- 실적(공시일 기준) ----------------
def fund_frames(cal, cols, fund=None):
    """gr(매출 YoY)·ge(EPS YoY)·acc(매출 YoY 가속) — filed ≤ 그날 분기만, 공시 뒤 200일 넘게 새 분기 없으면 버림(fab_test.py 그대로)."""
    F = fund or json.load(open(FUND))
    fl = F["fields"]; iE, iF, iR, iEPS = fl.index("end"), fl.index("filed"), fl.index("rev"), fl.index("eps")
    gr = pd.DataFrame(np.nan, index=cal, columns=cols); ge = gr.copy(); acc = gr.copy()
    calS = pd.Series(cal, index=cal)
    for t, v in F["t"].items():
        if t not in gr.columns:
            continue
        q = sorted([r for r in v["q"] if r[iE] and r[iF]], key=lambda r: r[iE])
        ends = [pd.Timestamp(str(r[iE])) for r in q]
        rows = []
        for k, r in enumerate(q):
            e = ends[k]
            prev = [q[j] for j in range(k) if 340 <= (e - ends[j]).days <= 390]
            if not prev:
                continue
            p = prev[-1]
            g_r = (r[iR] / p[iR] - 1) if (r[iR] and p[iR] and p[iR] > 0) else np.nan
            g_e = ((r[iEPS] - p[iEPS]) / abs(p[iEPS])) if (r[iEPS] is not None and p[iEPS] not in (None, 0)) else np.nan
            rows.append((pd.Timestamp(str(r[iF])), e, g_r, g_e))
        if not rows:
            continue
        df = pd.DataFrame(rows, columns=["filed", "end", "gr", "ge"]).sort_values("end")
        df["acc"] = df["gr"].diff()
        df = df.sort_values("filed").drop_duplicates("filed", keep="last").set_index("filed")
        u = cal.union(df.index)
        last = pd.Series(df.index, index=df.index).reindex(u).ffill().reindex(cal)
        stale = (calS - last).dt.days > 200
        for col, M in (("gr", gr), ("ge", ge), ("acc", acc)):
            s = df[col].reindex(u).ffill().reindex(cal)
            s[stale] = np.nan
            M[t] = s.values
    return gr, ge, acc


# ---------------- 종목 칸·시장 집계 ----------------
def frames(C, fund=None):
    """C: 날짜 × 종목 종가(분할·배당 반영). 반환 dict — 시장 집계 M(날짜별)과 마지막 날 종목 칸."""
    cal = C.index
    gr, ge, acc = fund_frames(cal, C.columns, fund)
    ma50, ma150, ma200 = C.rolling(50).mean(), C.rolling(150).mean(), C.rolling(200).mean()
    hi, lo = C.rolling(252).max(), C.rolling(252).min()
    valid = C.notna() & C.shift(252).notna()
    r = lambda n: C / C.shift(n) - 1
    rpr_raw = 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)
    pct = lambda X: X.where(valid).rank(axis=1, pct=True) * 98 + 1
    RPR = pct(rpr_raw)
    conds = [(C > ma150) & (C > ma200), ma150 > ma200, ma200 > ma200.shift(21), (ma50 > ma150) & (ma50 > ma200),
             C > ma50, C >= 1.3 * lo, C >= 0.75 * hi, RPR >= 70]
    TPRn = sum(c.astype(int) for c in conds).where(valid)
    TT = (TPRn == 8)
    tight = (C.rolling(10).max() - C.rolling(10).min()) / (C.rolling(60).max() - C.rolling(60).min())
    ext = C / ma50 - 1
    ESR = ((pct(gr).fillna(50) + pct(ge).fillna(50) + pct(acc).fillna(50)) / 3).where(valid)
    VCP = pct(1 - tight)
    parts = {"ESR": ESR, "VCP": VCP}
    SF1 = sum(parts[k] * w for k, w in W_SF1.items()) / sum(W_SF1.values())
    n = valid.sum(axis=1)
    share = lambda X: (X & valid).sum(axis=1) / n
    M = pd.DataFrame(index=cal)
    M["M1"] = share(TT)
    M["M2"] = share((C > ma50) & (C > ma200))
    setup = TT & (tight <= 0.40) & (C >= 0.90 * hi) & (ext <= 0.10)
    M["M3"] = share(setup)
    M["M3n"] = (setup & valid).sum(axis=1)
    newhi = (C >= hi) & valid
    recent = newhi.shift(5).rolling(16).max().fillna(0).astype(bool)   # t−20~t−5
    hold = recent & (C >= 0.95 * hi.shift(5)) & (C > ma50)
    cnt = (recent & valid).sum(axis=1)
    M["M4"] = ((hold & valid).sum(axis=1) / cnt).where(cnt >= 5)
    hasf = ge.notna() & gr.notna() & valid
    M["M5"] = (TT & hasf & (ge >= 0.20) & (gr >= 0.10)).sum(axis=1) / hasf.sum(axis=1)
    top = RPR >= RPR.quantile(0.8, axis=1).values[:, None]
    M["M6"] = ((top & (C > ma50) & valid).sum(axis=1) / (top & valid).sum(axis=1))
    M["n"] = n
    M = M[n >= 60]
    t = cal[-1]
    last = {"SF1": SF1.loc[t], "TT": TT.loc[t], "setup": setup.loc[t].fillna(False).astype(bool), "ext": ext.loc[t], "tight": tight.loc[t],
            "valid": valid.loc[t]}
    return M, last


def pc3(s):
    """최근 3년(756영업일, 최소 252) 안에서 오늘 값보다 낮은 날의 비율(0~100) — fab_test.py pc3 그대로."""
    return s.rolling(756, min_periods=252).apply(lambda x: (x[-1] > x[:-1]).mean() * 100 if not np.isnan(x[-1]) else np.nan, raw=True)


def c0_series(S):
    """S: 날짜별 M1~M6 → 준비도 C0(여섯 백분위 같은 비중 → 다시 3년 백분위)."""
    P = pd.DataFrame({k: pc3(S[k].astype(float)) for k in COMP})
    comp = sum(P[k].fillna(50) for k in COMP) / len(COMP)
    return pc3(comp)


# ---------------- 시계열 파일 ----------------
SER_COLS = COMP + ["M3n", "n"]


def load_series(path=SERIES):
    try:
        d = json.load(open(path))
        df = pd.DataFrame(d["rows"], columns=d["cols"], index=pd.to_datetime(d["dates"]))
        return df.astype(float)
    except Exception:
        return pd.DataFrame(columns=SER_COLS, dtype=float)


def save_series(df, path=SERIES, src=""):
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]
    rows = [[(None if pd.isna(v) else (int(v) if k in ("M3n", "n") else round(float(v), 4))) for k, v in zip(SER_COLS, row)]
            for row in df[SER_COLS].itertuples(index=False)]
    json.dump({"note": "석스 Fab 시장 집계(prereg.md 3절) — 날짜별 M1 리더 비율·M2 50·200일선 위·M3 매수 조건·M4 돌파 지속·M5 실적 주도·M6 주도주 건강(비율), M3n 매수 조건 종목 수, n 우주 수. C0(3년 백분위)는 이 시계열로 계산 — chart/tools/fab.py",
               "universe": "S&P 500 + 시총 상위 100(auto 제외) — chart/db/universe.json", "src": src,
               "cols": SER_COLS, "dates": [d.strftime("%Y-%m-%d") for d in df.index], "rows": rows},
              open(path, "w"), ensure_ascii=False, separators=(",", ":"))


# ---------------- FTD 두 판 ----------------
def _ftd_dict(F, idx_last):
    last = F.iloc[-1]
    if pd.isna(last.ftd_ago):
        return None
    ago = int(last.ftd_ago)
    return {"ago": ago, "date": str(F.index[-1 - ago].date()), "day_no": int(last.ftd_no), "gain_pct": _r(last.ftd_gain * 100, 2),
            "volx": _r(last.ftd_volx, 2), "failed": bool(last.ftd_failed == 1)}


def ftd_pair(da, db):
    """두 지수 중 FTD가 더 최근인 쪽(minervini.market_series·ftd_test.py와 같은 규칙)."""
    from minervini import ftd_frame
    idx = da.index.intersection(db.index)
    fa, fb = ftd_frame(da.reindex(idx)), ftd_frame(db.reindex(idx))
    use = fb.ftd_ago.fillna(99) < fa.ftd_ago.fillna(99)
    return fa.where(~use, fb)


def _bars_df(b):
    df = pd.DataFrame(list(b))
    df["date"] = pd.to_datetime(df["date"]); df = df.set_index("date").sort_index()
    for k in ("open", "high", "low", "close", "volume"):
        df[k] = pd.to_numeric(df[k], errors="coerce")
    return df.dropna(subset=["close", "low"])


def ftd_v2(asof):
    """V2 = S&P 500 지수(^GSPC)·나스닥 종합(^IXIC) 거래량(거래소 합산) — 공동 시세 풀(prices.get_daily)로만. 기준일이 다르면 None."""
    sys.path.insert(0, os.path.join(ROOT, "core", "data"))
    import prices
    since = (pd.Timestamp(asof) - pd.Timedelta(days=500)).date()
    res = prices.get_daily(["^GSPC", "^IXIC"], since=since, app="picker")
    if "^GSPC" not in res or "^IXIC" not in res:
        return None, "지수 시세 없음"
    a, b = _bars_df(res["^GSPC"]), _bars_df(res["^IXIC"])
    a, b = a[a.index <= asof], b[b.index <= asof]
    if not len(a) or not len(b) or str(a.index[-1].date()) != asof or str(b.index[-1].date()) != asof:
        return None, f"지수 기준일 {a.index[-1].date() if len(a) else '-'}·{b.index[-1].date() if len(b) else '-'} ≠ {asof}"
    F = ftd_pair(a, b)
    return _ftd_dict(F, asof), "ok"


def ftd_base():
    try:
        R = json.load(open(os.path.join(FAB, "ftd_result.json")))["V1_ETF"]
        return {"n": R["사건"], "success": R["성공률"], "late_success": R["늦은FTD_성공률"], "late_n": R["늦은FTD(11일차+)_사건"],
                "src": "core/factors/fab/ftd_result.json V1(2005~, SPY 60일 뒤 > 0 그리고 25일 안 FTD 날 저가 안 깸)"}
    except Exception:
        return None


def h2_coef():
    try:
        return json.load(open(os.path.join(FAB, "h2_result.json")))["계수_학습"]
    except Exception:
        return None


# ---------------- 오늘 블록 ----------------
def build(C, asof, names=None, turn=None, series_path=SERIES, write=True, fund=None, v2=True):
    """C: 날짜 × 종목 종가(마지막 날 = asof). turn: market_now 결과(꼭지 점수·V1 FTD). 시계열에 최근 날을 덧붙이고 fab 블록을 돌려준다."""
    names = names or {}
    C = C[C.index <= asof].iloc[-TAIL:]
    if not len(C) or str(C.index[-1].date()) != asof:
        raise ValueError(f"종가 마지막 날 {C.index[-1].date() if len(C) else '-'} ≠ {asof}")
    M, L = frames(C, fund)
    if str(M.index[-1].date()) != asof:
        raise ValueError("오늘 우주가 60종목 미만")
    S = load_series(series_path)
    if len(S):
        cut = S.index[max(0, len(S) - 10)]
        S = pd.concat([S[S.index < cut], M[M.index >= cut][SER_COLS]])
    else:
        S = M[SER_COLS].copy()
    S = S[~S.index.duplicated(keep="last")].sort_index()
    c0 = None
    if len(S) >= 504 and S.index[0] <= pd.Timestamp(asof) - pd.Timedelta(days=365 * 5):   # 첫 채움(backfill) 전에는 C0를 쓰지 않음
        c0 = _r(c0_series(S).iloc[-1], 1)
    today = M.iloc[-1]
    n20 = M["M3n"].iloc[-21] if len(M) > 20 else None
    sf, setup = L["SF1"], L["setup"]
    st = [{"t": k, "n": names.get(k), "sf": _r(sf[k]), "ext": _r(L["ext"][k] * 100), "tight": _r(L["tight"][k], 2)}
          for k in setup.index[setup.values]]
    st.sort(key=lambda x: -(x["sf"] or 0))
    top = [{"t": k, "n": names.get(k), "sf": _r(sf[k]), "tt": bool(L["TT"][k])} for k in sf.dropna().sort_values(ascending=False).index[:12]]
    fab = {"asof": asof, "n": int(today["n"]), "setup_n": int(today["M3n"]), "setup_n_20d": (None if n20 is None or pd.isna(n20) else int(n20)),
           "leader_share": _r(today["M1"] * 100), "breadth_50_200": _r(today["M2"] * 100), "c0": c0,
           "setup": st[:12], "sf_top": top, "note": NOTE}
    # FTD 두 판(꼭지·바닥 점수의 FTD 계산은 그대로 — 여기선 사실로만 나란히)
    ftd = {"v1": None, "v2": None, "base": ftd_base(), "main": "v1"}
    if turn and turn.get("ftd"):
        f1 = dict(turn["ftd"]); i = len(C) - 1 - int(f1["ago"])
        f1["date"] = str(C.index[i].date()) if i >= 0 else None
        ftd["v1"] = f1
    if v2:
        try:
            ftd["v2"], why = ftd_v2(asof)
            if why != "ok":
                ftd["v2_miss"] = why
        except Exception as e:   # 지수 시세가 안 와도 나머지는 그대로
            ftd["v2_miss"] = repr(e)[:120]
    fab["ftd"] = ftd
    if write:
        save_series(S, series_path, src="engine 매일 덧붙임" if len(load_series(series_path)) else "engine 매일(첫 채움 전)")
        shadow(fab, turn)
    return fab


def shadow(fab, turn):
    """그림자 기록 — 화면 0. h2_p = 학습 구간 계수(h2_result.json 계수_학습) × [1, 꼭지 점수, C0]."""
    b = h2_coef(); ts = (turn or {}).get("top_score")
    h2 = None
    if b and fab.get("c0") is not None and ts is not None:
        h2 = round(b[0] + b[1] * float(ts) + b[2] * float(fab["c0"]), 4)
    row = {"date": fab["asof"], "c0": fab.get("c0"), "setup_n": fab["setup_n"], "top_score": ts, "h2_p": h2}
    os.makedirs(os.path.dirname(SHADOW), exist_ok=True)
    old = []
    if os.path.exists(SHADOW):
        old = [l for l in open(SHADOW).read().splitlines() if l.strip() and json.loads(l).get("date") != row["date"]]
    old.append(json.dumps(row, ensure_ascii=False))
    open(SHADOW, "w").write("\n".join(sorted(old, key=lambda l: json.loads(l)["date"])) + "\n")


def universe(uni):
    """S&P 500 + 시총 상위 100, auto(보유·추천 ETF 등) 제외."""
    return [x for x in uni if (x.get("sp500") or x.get("top100")) and not x.get("auto")]


def names_of(tickers, uni=None):
    out = {}
    try:
        sys.path.insert(0, os.path.join(ROOT, "core", "data"))
        import companies
        for t in tickers:
            k = companies.name_ko(t)
            if k: out[t] = k
    except Exception:
        pass
    for x in uni or []:
        if x["t"] in tickers and x["t"] not in out and x.get("name"):
            out[x["t"]] = x["name"]
    return out


def attach(turn, closes_fn, uni, asof, write=True):
    """engine에서 부름. closes_fn(티커) → 종가 Series(분할·배당 반영)."""
    sel = universe(uni)
    C = pd.DataFrame({x["t"]: s for x in sel for s in [closes_fn(x["t"])] if s is not None})
    C = C.sort_index()
    C = C[C.index <= asof]
    cal = C.index[C.notna().sum(axis=1) >= len(C.columns) * 0.5]   # 휴장일 줄 없애기(대부분 비어 있는 날)
    C = C.reindex(cal).ffill(limit=5)
    return build(C, asof, names_of(list(C.columns), uni), turn, write=write)


# ---------------- 손 실행 ----------------
def _px_closes(px_dir):
    from signals import load_csv
    def f(t):
        p = os.path.join(px_dir, t.replace("^", "") + ".csv")
        return load_csv(p)["close"] if os.path.exists(p) else None
    return f


def _pool_closes(tickers, since):
    sys.path.insert(0, os.path.join(ROOT, "core", "data"))
    import prices
    res = prices.get_daily(tickers, since=since, app="picker")
    out = {}
    for t in tickers:
        if t in res and len(res[t]):
            df = pd.DataFrame(list(res[t]))
            out[t] = pd.Series(pd.to_numeric(df["adjclose"], errors="coerce").values, index=pd.to_datetime(df["date"]))
    print("공동 시세 풀:", {k: len(v) for k, v in res.meta.items() if isinstance(v, list)}, "받은 종목", len(out))
    return out


def cmd_backfill(px=None):
    uni = json.load(open(os.path.join(CH, "db", "universe.json")))["list"]
    sel = universe(uni); tick = [x["t"] for x in sel]
    if px:
        f = _px_closes(px); D = {t: s for t in tick for s in [f(t)] if s is not None}; src = f"시세 폴더 {px}"
    else:
        D = _pool_closes(tick, "2015-06-01"); src = "공동 시세 풀 prices.get_daily"
    C = pd.DataFrame(D).sort_index()
    C = C[C.index >= "2015-06-01"]
    cal = C.index[C.notna().sum(axis=1) >= len(C.columns) * 0.5]
    C = C.reindex(cal).ffill(limit=5)
    M, _ = frames(C)
    M = M[M.index >= SERIES_FROM]
    save_series(M[SER_COLS], src=f"첫 채움 {dt.date.today()} — {src}, 종목 {C.shape[1]}")
    c0 = c0_series(M)
    print("시계열", len(M), M.index[0].date(), "~", M.index[-1].date(), "오늘 M3n", int(M["M3n"].iloc[-1]), "C0", _r(c0.iloc[-1]))
    # 166종목 시험판과 겹치는 날 상관
    try:
        T = pd.read_csv(os.path.join(FAB, "market_series.csv"), parse_dates=["date"]).set_index("date")
        j = pd.DataFrame({"a": c0, "b": T["C0"]}).dropna(); j = j[j.index >= "2023-01-01"]
        jm = pd.DataFrame({"a": M["M3"], "b": T["M3"]}).dropna(); jm = jm[jm.index >= "2023-01-01"]
        print(f"시험판(166종목)과 상관 2023-01~: C0 {j.a.corr(j.b):.3f}(n={len(j)}) · M3 {jm.a.corr(jm.b):.3f} · M2 "
              f"{pd.DataFrame({'a': M['M2'], 'b': T['M2']}).dropna().loc['2023':].corr().iloc[0, 1]:.3f}")
    except Exception as e:
        print("시험판 비교 못 함", repr(e)[:120])


def cmd_attach(px=None):
    """엔진을 다시 돌리지 않고 지금 market_turn.json(turn.asof)에 fab을 붙인다 — 첫 채움 직후 한 번."""
    p = os.path.join(CH, "data", "market_turn.json")
    mt = json.load(open(p)); turn = mt["turn"]; asof = turn["asof"]
    uni = json.load(open(os.path.join(CH, "db", "universe.json")))["list"]
    if px:
        f = _px_closes(px)
    else:
        D = _pool_closes([x["t"] for x in universe(uni)], "2024-06-01"); f = lambda t: D.get(t)
    turn["fab"] = attach(turn, f, uni, asof)
    json.dump(mt, open(p, "w"), ensure_ascii=False, indent=1)
    fb = turn["fab"]
    print("붙임", asof, {k: fb[k] for k in ("n", "setup_n", "setup_n_20d", "leader_share", "breadth_50_200", "c0")}, "FTD", fb["ftd"]["v1"], fb["ftd"]["v2"])


def cmd_selftest():
    """166종목 시험판(stock/data/px — fab_test.py와 같은 자료)으로 다시 계산해 market_series.csv와 같은지."""
    def load_px(t):
        d = json.load(open(os.path.join(ROOT, "stock", "data", "px", t + ".json")))
        idx = pd.Timestamp(str(d["d0"])) + pd.to_timedelta(np.concatenate([[0], np.cumsum(d["dd"])]), unit="D")
        return pd.Series(d["c"], index=idx, dtype=float)
    U = json.load(open(os.path.join(ROOT, "stock", "data", "universe.json")))["items"]
    tick = [x["k"] for x in U if x.get("m") == "US" and x.get("t") == "stock" and os.path.exists(os.path.join(ROOT, "stock", "data", "px", x["k"] + ".json"))]
    spy = load_px("SPY"); cal = spy.index[spy.index >= "2003-01-01"]
    C = pd.DataFrame({t: load_px(t) for t in tick}).reindex(cal).ffill(limit=5)
    td = json.load(open(os.path.join(FAB, "today.json")))
    C = C.loc[:str(td.get("asof") or C.index[-1])[:10]]   # today.json을 만든 날까지만 — 그 뒤 시세와 견주면 늘 다르다고 나옴(12/22)
    C = C.loc[:, C.notna().sum() > 300]
    M, L = frames(C)
    T = pd.read_csv(os.path.join(FAB, "market_series.csv"), parse_dates=["date"]).set_index("date")
    bad = 0
    for k in COMP + ["M3n"]:
        d = (M[k] - T[k]).abs().dropna()
        print(k, "최대 차이", round(float(d.max()), 5), "날", len(d)); bad += d.max() > 1e-3
    c0 = c0_series(M)
    d = (c0 - T["C0"]).abs().dropna(); print("C0 최대 차이", round(float(d.max()), 3)); bad += d.max() > 0.05
    a = sorted(L["setup"].index[L["setup"].values]); b = sorted(x["t"] for x in td["setup"])
    print("오늘 매수 조건", a, "== today.json" if a == b else f"≠ {b}"); bad += a != b
    s1 = sorted(L["SF1"].dropna().sort_values(ascending=False).index[:8]); s2 = sorted(x["t"] for x in td["sf_top"][:8])
    print("석스 Fab 상위 8", "같음" if s1 == s2 else f"다름 {s1} vs {s2}"); bad += s1 != s2
    print("자체 시험", "통과" if not bad else f"실패 {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    a = sys.argv[1:]
    px = a[a.index("--px") + 1] if "--px" in a else None
    cmd = a[0] if a else ""
    if cmd == "backfill": cmd_backfill(px)
    elif cmd == "attach": cmd_attach(px)
    elif cmd == "selftest": sys.exit(cmd_selftest())
    else: print(__doc__)
