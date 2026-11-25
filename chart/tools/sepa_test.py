"""미너비니 SEPA·시장 꼭지/바닥 — 표본 밖 시뮬레이션(선생님 지시 2026-11-26: "하나의 지표나 스타일로 간주하고, 비중이나 가중치를 시뮬레이션으로 확인해서 최적의 효과").
사용: python3 sepa_test.py <시세 폴더> <작업 폴더> [--reuse] [--apply]   (--apply: 권고를 db/sepa_policy.json에 적용 — 월간 작업)
  1) 신호 단독 성적(2007~): 트렌드 템플릿·스테이지·VCP·돌파·SEPA 점수 구간별 20·60거래일 시장 대비 수익·적중
  2) 모델 비교(2012~ 해마다 과거로만 학습 → 그 해 시험): 기존 86개 특징 vs + 미너비니 특징 → AUC(전체·최근 3년·최근 1년)·상위 10% 적중
  3) 섞는 비중: 최종 점수 = (1−w)·모델 순위 + w·SEPA 순위, w를 앞 기간(2012~2020)에서 고르고 뒤 기간(2021~)에서 확인
  4) 시장 점수로 노출 조절: SPY·모델 상위 10% 바구니를 노출 100% vs 꼭지·바닥 점수 노출 vs 단순 200일선 규칙 — 연수익·최대 낙폭·샤프
결과: db/sepa_validation.json (월간 작업이 다시 돌려 비중을 고친다)
"""
import os, sys, json, time, datetime as dt, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import features as F, model as M


def r(x, n=3):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def bucket_stats(d, key, bins=None, labels=None):
    g = d.copy()
    g["_b"] = pd.cut(g[key], bins=bins, labels=labels, include_lowest=True) if bins is not None else g[key]
    t = g.groupby("_b", observed=True).agg(n=("ex20", "size"), hit20=("up20", "mean"), ex20=("ex20", "mean"), ex60=("ex60", "mean"))
    return {str(k): {"n": int(v.n), "적중20%": r(v.hit20 * 100, 1), "시장대비20%": r(v.ex20 * 100, 2), "시장대비60%": r(v.ex60 * 100, 2)} for k, v in t.iterrows()}


def signal_study(ds):
    d = ds[ds.ex20.notna()]
    out = {"기간": f"{d.date.min().date()}~{d.date.max().date()}", "전체 평균": {"n": len(d), "적중20%": r(d.up20.mean() * 100, 1), "시장대비20%": r(d.ex20.mean() * 100, 2)}}
    out["트렌드 템플릿 8"] = bucket_stats(d, "tt8")
    out["스테이지"] = bucket_stats(d, "stage")
    out["SEPA 점수"] = bucket_stats(d, "sepa", bins=[-1, 20, 40, 60, 80, 101], labels=["0~20", "20~40", "40~60", "60~80", "80~100"])
    out["RS 등급"] = bucket_stats(d, "rs_rating", bins=[0, 30, 50, 70, 80, 90, 100], labels=["~30", "30~50", "50~70", "70~80", "80~90", "90+"])
    sets = {
        "트렌드 템플릿 8/8": d.tt8 >= 8,
        "8/8 + 스테이지 2": (d.tt8 >= 8) & (d.stage == 2),
        "VCP 셋업(2단계·수축 2회+·최근 폭 10%↓·거래량 마름·피벗 −5%~0)": (d.stage == 2) & (d.vcp_cnt >= 2) & (d.vcp_last <= 0.10) & (d.vol_dry < 1) & (d.piv_dist > -0.05) & (d.piv_dist <= 0),
        "거래량 실은 돌파(최근 1주, 템플릿 7+)": (d.bo5 > 0) & (d.tt8 >= 7),
        "돌파 + 시장 노출 60%↑": (d.bo5 > 0) & (d.tt8 >= 7) & (d.expo >= 60),
        "돌파 + 시장 노출 40%↓": (d.bo5 > 0) & (d.tt8 >= 7) & (d.expo <= 40),
        "추격(피벗 +5% 넘음, 템플릿 8)": (d.tt8 >= 8) & (d.piv_dist > 0.05),
        "소진형 급등": d.climax > 0, "큰 거래량 50일선 이탈": d.sell50v > 0, "스테이지 4": d.stage == 4,
    }
    out["셋업별"] = {k: {"n": int(m.sum()), "적중20%": r(d[m].up20.mean() * 100, 1), "시장대비20%": r(d[m].ex20.mean() * 100, 2), "시장대비60%": r(d[m].ex60.mean() * 100, 2)} for k, m in sets.items()}
    return out


def market_study(m):
    x = m[m.spy_r20f.notna() & m.top_score.notna()].copy()
    x = x[x.index >= "2007-01-01"]
    def tab(key, bins, labels):
        b = pd.cut(x[key], bins=bins, labels=labels, include_lowest=True)
        g = x.groupby(b, observed=True)
        return {str(k): {"일수": int(len(v)), "SPY 20일 뒤 평균%": r(v.spy_r20f.mean() * 100, 2), "오른 비율%": r((v.spy_r20f > 0).mean() * 100, 1),
                         "SPY 60일 뒤 평균%": r(v.spy_r60f.mean() * 100, 2)} for k, v in g}
    return {"꼭지 점수": tab("top_score", [-1, 20, 40, 60, 80, 100], ["0~20 정상", "21~40 주의", "41~60 경계", "61~80 위험", "81~100 심각"]),
            "바닥 점수": tab("bot_score", [-1, 25, 50, 75, 100], ["0~25 미확인", "26~50 시도", "51~75 가능성 높음", "76~100 새 상승"]),
            "국면": tab("mkt_phase", [0, 1, 2, 3], ["상승", "압력", "조정"])}


def wf_up20(ds, feats, years, rounds=150):
    M.FEATS = feats
    ds = ds[ds.up20.notna()]
    out = []
    for Y in years:
        te = ds[ds.date.dt.year == Y]
        if not len(te): continue
        tr = ds[ds.date < pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=35)]
        mdl = M.fit(tr, tr.up20, rounds)
        o = te[["date", "t", "up20", "ex20", "ex5", "sepa", "expo", "spy_d200"]].copy(); o["p"] = mdl.predict(te[feats])
        out.append(o); print(" ", Y, len(te), round(roc_auc_score(o.up20, o.p), 4), flush=True)
    return pd.concat(out)


def metr(P, col):
    res = {}
    for name, g in (("전체", P), ("최근3년", P[P.date >= P.date.max() - pd.Timedelta(days=3 * 365)]), ("최근1년", P[P.date >= P.date.max() - pd.Timedelta(days=365)])):
        q = g.groupby("date")[col].rank(pct=True)
        top, bot = g[q >= 0.9], g[q <= 0.1]
        res[name] = {"auc": r(roc_auc_score(g.up20, g[col]), 4), "상위10% 적중": r(top.up20.mean() * 100, 1), "상위10% 시장대비20%": r(top.ex20.mean() * 100, 2),
                     "하위10% 적중": r(bot.up20.mean() * 100, 1)}
    return res


def blend(P, split="2021-01-01"):
    P = P.copy()
    P["rp"] = P.groupby("date")["p"].rank(pct=True); P["rs"] = P.groupby("date")["sepa"].rank(pct=True)
    rows = []
    for w in np.round(np.arange(0, 1.01, 0.1), 1):
        P["b"] = (1 - w) * P.rp + w * P.rs
        a, b = P[P.date < split], P[P.date >= split]
        def top_ex(g):
            q = g.groupby("date")["b"].rank(pct=True); return g[q >= 0.9].ex20.mean()
        rows.append({"w": float(w), "앞 AUC": r(roc_auc_score(a.up20, a.b), 4), "앞 상위10% 시장대비20%": r(top_ex(a) * 100, 2),
                     "뒤 AUC": r(roc_auc_score(b.up20, b.b), 4), "뒤 상위10% 시장대비20%": r(top_ex(b) * 100, 2)})
    best = max(rows, key=lambda z: (z["앞 AUC"], z["앞 상위10% 시장대비20%"]))
    return {"표": rows, "앞 기간에서 고른 w": best["w"], "그 w의 뒤 기간": {k: best[k] for k in ("뒤 AUC", "뒤 상위10% 시장대비20%")},
            "w=0(모델만) 뒤 기간": {k: rows[0][k] for k in ("뒤 AUC", "뒤 상위10% 시장대비20%")}, "나눈 날": split}


def perf(ret, per_year):
    eq = (1 + ret.fillna(0)).cumprod()
    yrs = len(ret) / per_year
    cagr = eq.iloc[-1] ** (1 / yrs) - 1 if yrs > 0 else np.nan
    dd = (eq / eq.cummax() - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(per_year) if ret.std() > 0 else np.nan
    return {"연수익%": r(cagr * 100, 2), "최대 낙폭%": r(dd * 100, 1), "샤프": r(sh, 2)}


def exposure_sim(m, P, start="2012-01-01"):
    """5거래일마다(표본 날짜) 노출을 정하고 다음 5일을 든다. 노출 = 그날 종가로 정한 값(미래 정보 없음)."""
    dates = sorted(P.date.unique())
    x = m.loc[m.index.isin(dates)].copy()
    x = x[x.index >= start]
    spy5 = x.spy_r5f
    e_score = x.expo / 100
    e_200 = (x.spy_d200 > 0).astype(float)   # 비교: 단순 200일선 규칙(위면 100%, 아래면 0%)
    e_mix = np.where(x.spy_d200 > 0, np.maximum(e_score, 0.5), e_score)
    out = {"SPY": {"늘 100%": perf(spy5, 50.4), "꼭지·바닥 점수 노출": perf(e_score * spy5, 50.4), "200일선 위·아래(100/0)": perf(e_200 * spy5, 50.4),
                   "200일선 위면 최소 50% + 점수": perf(pd.Series(e_mix, index=x.index) * spy5, 50.4)}}
    P = P[P.date >= start].copy()
    q = P.groupby("date")["p"].rank(pct=True)
    bas = P[q >= 0.9].groupby("date").apply(lambda g: (g.ex5 + 0).mean())     # 시장 대비 5일
    bas = bas.reindex(x.index) + spy5                                              # 실제 5일 수익 = 시장 대비 + SPY
    out["모델 상위 10% 바구니"] = {"늘 100%": perf(bas, 50.4), "꼭지·바닥 점수 노출": perf(e_score * bas, 50.4), "200일선 위·아래(100/0)": perf(e_200 * bas, 50.4),
                             "200일선 위면 최소 50% + 점수": perf(pd.Series(e_mix, index=x.index) * bas, 50.4)}
    return out


def floor_grid(m, P, split="2021-01-01"):
    """노출 최소값 고르기: 노출 = f + (1−f)×점수 노출. 앞 기간 샤프 최고 f, 뒤 기간 확인."""
    dates = sorted(P.date.unique()); x = m.loc[m.index.isin(dates)]; x = x[x.index >= "2012-01-01"]
    spy5 = x.spy_r5f; q = P.groupby("date")["p"].rank(pct=True)
    bas = P[q >= 0.9].groupby("date")["ex5"].mean().reindex(x.index) + spy5
    e = x.expo / 100; rows = []
    for fl in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0):
        ee = fl + (1 - fl) * e
        a, b = (ee * bas)[x.index < split], (ee * bas)[x.index >= split]
        rows.append({"최소": fl, "앞": perf(a, 50.4), "뒤": perf(b, 50.4)})
    best = max(rows, key=lambda z: z["앞"]["샤프"] or 0)
    return {"표": rows, "고른 최소": best["최소"], "나눈 날": split}


def main(px, work, reuse=False, apply=False):
    os.makedirs(work, exist_ok=True)
    pk = os.path.join(work, "ds_sepa.pkl"); mk = os.path.join(work, "m_sepa.pkl")
    if reuse and os.path.exists(pk):
        ds, m = pd.read_pickle(pk), pd.read_pickle(mk)
    else:
        t = time.time()
        uni = json.load(open(os.path.join(ROOT, "db", "universe.json")))["list"]
        ds, m = F.build(px, uni, dates="sample", step=5)
        ds.to_pickle(pk); m.to_pickle(mk); print("자료", ds.shape, round(time.time() - t), "초", flush=True)
    res = {"date": str(dt.date.today()), "원본 지침": "드라이브 AI/seoks chart: minervini-sepa_SKILL.md · market-turning-points_SKILL.md"}
    res["신호 단독"] = signal_study(ds); print(json.dumps(res["신호 단독"]["셋업별"], ensure_ascii=False, indent=1), flush=True)
    res["시장 점수"] = market_study(m); print(json.dumps(res["시장 점수"], ensure_ascii=False, indent=1), flush=True)
    years = range(2012, 2027)
    base_f = list(F.FEATURES_BASE); all_f = list(F.FEATURES)
    print("모델 비교 — 기존 특징", len(base_f), flush=True); Pb = wf_up20(ds, base_f, years)
    print("모델 비교 — + 미너비니", len(all_f), flush=True); Pa = wf_up20(ds, all_f, years)
    Pb.to_pickle(os.path.join(work, "wf_base.pkl")); Pa.to_pickle(os.path.join(work, "wf_all.pkl"))
    res["모델 비교(20일 시장 대비 상승, 빠른 학습)"] = {"기존 86개": metr(Pb, "p"), "+미너비니": metr(Pa, "p"),
                                          "SEPA 점수만": metr(Pb.assign(p=Pb.sepa), "p")}
    res["섞는 비중(기존 모델 + SEPA 점수)"] = blend(Pb)
    res["섞는 비중(새 모델 + SEPA 점수)"] = blend(Pa)
    res["노출 시뮬레이션(2012~)"] = exposure_sim(m, Pa)
    res["노출 최소값 고르기"] = floor_grid(m, Pa)
    mb, ma = res["모델 비교(20일 시장 대비 상승, 빠른 학습)"]["기존 86개"], res["모델 비교(20일 시장 대비 상승, 빠른 학습)"]["+미너비니"]
    use = (ma["전체"]["auc"] >= mb["전체"]["auc"] - 0.003) and (ma["최근3년"]["auc"] >= mb["최근3년"]["auc"] - 0.002)
    rec = {"use_in_model": bool(use), "blend_w": res["섞는 비중(새 모델 + SEPA 점수)"]["앞 기간에서 고른 w"] if use else res["섞는 비중(기존 모델 + SEPA 점수)"]["앞 기간에서 고른 w"],
           "expo_floor": res["노출 최소값 고르기"]["고른 최소"], "date": str(dt.date.today()),
           "why": f"sepa_test {dt.date.today()}: +미너비니 AUC 전체 {ma['전체']['auc']} vs 기존 {mb['전체']['auc']}, 최근 3년 {ma['최근3년']['auc']} vs {mb['최근3년']['auc']}"}
    res["권고"] = rec
    if apply:
        json.dump(rec, open(os.path.join(ROOT, "db", "sepa_policy.json"), "w"), ensure_ascii=False, indent=1)
        print("정책 적용:", rec, flush=True)
    json.dump(res, open(os.path.join(ROOT, "db", "sepa_validation.json"), "w"), ensure_ascii=False, indent=1, default=float)
    for k in ("모델 비교(20일 시장 대비 상승, 빠른 학습)", "섞는 비중(기존 모델 + SEPA 점수)", "섞는 비중(새 모델 + SEPA 점수)", "노출 시뮬레이션(2012~)"):
        print(k, json.dumps(res[k], ensure_ascii=False, indent=1), flush=True)
    return res


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--reuse" in sys.argv, "--apply" in sys.argv)
