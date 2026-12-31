"""다각도 확률 모델: 학습·걷어가기 검증·저장.

- 목표 1 up20: 앞으로 20거래일 동안 시장(SPY)보다 잘 갈 확률
- 목표 2 bottom20: 지금이 앞으로 20거래일의 바닥 근처(아래로 ATR 0.5 이내, 위로 ATR 1.5 이상)일 확률 → 매수 변곡점
- 목표 3 top20: 지금이 앞으로 20거래일의 고점 근처일 확률 → 매도 변곡점
검증: 해마다 그 전 해까지의 자료로만 학습하고(목표 기간이 겹치지 않게 35일 띄움) 그 해를 시험한다.
사용: python3 model.py <데이터셋 pkl> [--quick]   → data/model/ 에 모델·보정표·검증 보고 저장
"""
import os, sys, json, time, datetime as dt, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import features as F

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "model")
FEATS = list(F.FEATURES) if F.USE_SEPA else list(F.FEATURES_BASE)   # 학습용 기본값(저장된 모델로 예측할 때는 load()가 그 모델의 목록으로 바꿈)
TGT = ["up20", "bottom20", "top20"]
PARAMS = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_data_in_leaf=2000, feature_fraction=0.7,
              bagging_fraction=0.7, bagging_freq=1, lambda_l2=10.0, verbose=-1, num_threads=2, seed=7)
ROUNDS = 300


def rule_score(d):
    """지금(v0.1) 규칙 점수를 같은 자료로 다시 계산(비교 기준)."""
    s = np.where(d.spy_r12 >= 0, np.where(d.spy_r1 >= 0, 2, 0), np.where(d.spy_r1 >= 0, -1, -2)).astype(float)
    s += np.where(d.sec_d200 > 0, np.where(d.sec_r6 > 0, 0.5, 0), np.where(d.sec_r6 < 0, -0.5, 0))
    s += np.where(d.d200 > 0, 1, -1) + np.where(d.slope200 > 0, 0.5, -0.5) + np.where(d.r12_1 > 0, 1, -1)
    s += np.where(d.near52 >= 0.9, 1, np.where(d.near52 >= 0.75, 0, -1))
    s += np.where(d.d50 > 0, 0.5, -0.5)  # 21/200 괴리 대용
    s += np.where(d.max1m > 0.08, -0.5, 0)
    return s


def fit(tr, y, rounds=ROUNDS):
    return lgb.train(PARAMS, lgb.Dataset(tr[FEATS], y, free_raw_data=False), rounds)


def decile_table(p, y, ex, q=10):
    b = pd.qcut(pd.Series(p).rank(method="first"), q, labels=False)
    t = pd.DataFrame({"b": b.values, "y": y, "ex": ex}).groupby("b").agg(n=("y", "size"), hit=("y", "mean"), ex=("ex", "mean"))
    return t


def walkforward(ds, years=range(2012, 2027), quick=False):
    ds = ds[ds.up20.notna()].copy()
    ds["year"] = ds.date.dt.year
    preds = []
    t0 = time.time()
    for Y in years:
        te = ds[ds.year == Y]
        if not len(te): continue
        cut = pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=35)
        tr = ds[ds.date < cut]
        out = te[["date", "t", "ex20", "ex5", "ex60", "up20", "bottom20", "top20", "d200", "r12_1", "r21", "spy_r12", "spy_r1"]].copy()
        out["rule"] = rule_score(te)
        for tg in TGT:
            ytr = tr[tg]; ok = ytr.notna()
            m = fit(tr[ok], ytr[ok], 150 if quick else ROUNDS)
            out["p_" + tg] = m.predict(te[FEATS])
        # 로지스틱(선형) 비교: 중앙값 채움 + 표준화
        med = tr[FEATS].median()
        sc = StandardScaler().fit(tr[FEATS].fillna(med))
        lr = LogisticRegression(C=0.05, max_iter=300).fit(sc.transform(tr[FEATS].fillna(med)), tr.up20)
        out["p_lin"] = lr.predict_proba(sc.transform(te[FEATS].fillna(med)))[:, 1]
        preds.append(out)
        print(Y, "시험", len(te), "학습", len(tr), f"{time.time() - t0:.0f}s", flush=True)
    P = pd.concat(preds)
    P.attrs["rounds"] = 150 if quick else ROUNDS   # 경계를 정한 모델의 나무 수 — save()가 화면 모델과 같은지 본다
    return P


def report(P):
    """연도별·전체·최근 3년 성적. 기준: 규칙 점수 vs 선형 vs 다각도 모델."""
    rows = []
    def metr(g, col):
        ok = g[col].notna()
        g = g[ok]
        if g.up20.nunique() < 2: return None
        auc = roc_auc_score(g.up20, g[col])
        r = g[col].rank(pct=True)
        top, bot = g[r > 0.9], g[r <= 0.1]
        return {"auc": round(auc, 4), "top10_hit": round(top.up20.mean() * 100, 1), "bot10_hit": round(bot.up20.mean() * 100, 1),
                "spread_ex20": round((top.ex20.mean() - bot.ex20.mean()) * 100, 2)}
    res = {}
    for name, g in (("전체", P), ("최근3년", P[P.date >= "2023-11-01"]), ("최근1년", P[P.date >= "2025-11-01"])):
        res[name] = {"n": int(len(g)), "기준 적중률": round(g.up20.mean() * 100, 1)}
        for col, lab in (("rule", "규칙 점수(v0.1)"), ("p_lin", "선형 모델"), ("p_up20", "다각도 모델")):
            res[name][lab] = metr(g, col)
        for tg in ("bottom20", "top20"):
            r = g["p_" + tg].rank(pct=True)
            res[name][tg] = {"기준율": round(g[tg].mean() * 100, 1), "상위10%": round(g[r > 0.9][tg].mean() * 100, 1),
                             "auc": round(roc_auc_score(g[tg], g["p_" + tg]), 4)}
    yearly = []
    for Y, g in P.groupby(P.date.dt.year):
        yearly.append({"year": int(Y), "rule_auc": round(roc_auc_score(g.up20, g.rule), 4), "model_auc": round(roc_auc_score(g.up20, g.p_up20), 4),
                       "model_top10_hit": round(g[g.p_up20.rank(pct=True) > 0.9].up20.mean() * 100, 1)})
    res["연도별"] = yearly
    return res


def verdict_from(dec, phase_down):
    v = np.select([dec >= 10, dec >= 8, dec >= 4, dec >= 2], ["매수", "분할매수", "관망", "분할매도"], "매도")
    return np.where(phase_down & np.isin(v, ["매수", "분할매수"]), "관망", v)


def calibrate(P):
    """검증 기간 예측값 → 10분위 경계와 분위별 실제 성적(화면 '과거 같은 점수대 성적')."""
    cal = {"rounds": P.attrs.get("rounds")}
    for tg in TGT:
        p = P["p_" + tg].values
        cuts = np.quantile(p, np.linspace(0.1, 0.9, 9)).tolist()
        dec = np.searchsorted(cuts, p, side="right") + 1
        g = pd.DataFrame({"dec": dec, "y": P[tg].values, "ex20": P.ex20.values, "ex5": P.ex5.values, "ex60": P.ex60.values})
        tab = g.groupby("dec").agg(n=("y", "size"), rate=("y", "mean"), ex5=("ex5", "mean"), ex20=("ex20", "mean"), ex60=("ex60", "mean"))
        cal[tg] = {"cuts": [round(x, 5) for x in cuts], "base": round(float(P[tg].mean()), 4),
                   "table": {int(k): {"n": int(r.n), "rate": round(float(r.rate), 4), "ex5": round(float(r.ex5), 4), "ex20": round(float(r.ex20), 4),
                                      "ex60": round(float(r.ex60), 4) if not np.isnan(r.ex60) else None} for k, r in tab.iterrows()}}
    # 확률 백분위(화면 '상위 몇 %')와 강한 신호 구간 성적
    p = P.p_up20.values
    cal["up20"]["qs"] = [round(float(x), 5) for x in np.quantile(p, np.linspace(0.005, 0.995, 199))]
    pct = pd.Series(p).rank(pct=True).values
    tail = {}
    for lab, m in (("상위 0.5%", pct > 0.995), ("상위 1%", pct > 0.99), ("상위 2%", pct > 0.98), ("상위 10%", pct > 0.9),
                   ("하위 10%", pct <= 0.1), ("하위 2%", pct <= 0.02), ("하위 1%", pct <= 0.01)):
        g = P[m]
        tail[lab] = {"n": int(len(g)), "hit": round(float(g.up20.mean()), 4), "ex20": round(float(g.ex20.mean()), 4)}
    cal["up20"]["tail"] = tail
    # 판정 등급별 실제 성적
    dec = np.searchsorted(cal["up20"]["cuts"], P.p_up20.values, side="right") + 1
    phase_down = ((P.r12_1.fillna(0) < 0) & (P.r21.fillna(0) < 0)).values
    v = verdict_from(dec, phase_down)
    g = pd.DataFrame({"v": v, "up": P.up20.values, "ex20": P.ex20.values}).groupby("v").agg(n=("up", "size"), hit=("up", "mean"), ex20=("ex20", "mean"))
    cal["verdicts"] = {k: {"n": int(r.n), "hit": round(float(r.hit), 4), "ex20": round(float(r.ex20), 4)} for k, r in g.iterrows()}
    # 비교: 규칙 점수 판정
    rv = np.select([P.rule >= 4, P.rule >= 1.5, P.rule > -1.5, P.rule > -4], ["매수", "분할매수", "관망", "분할매도"], "매도")
    rv = np.where(phase_down & np.isin(rv, ["매수", "분할매수"]), "관망", rv)
    g = pd.DataFrame({"v": rv, "up": P.up20.values, "ex20": P.ex20.values}).groupby("v").agg(n=("up", "size"), hit=("up", "mean"), ex20=("ex20", "mean"))
    cal["rule_verdicts"] = {k: {"n": int(r.n), "hit": round(float(r.hit), 4), "ex20": round(float(r.ex20), 4)} for k, r in g.iterrows()}
    return cal


def importance(models):
    imp = {}
    for tg, m in models.items():
        g = pd.Series(m.feature_importance("gain"), index=FEATS)
        g = g / g.sum()
        imp[tg] = {"feature": {k: round(float(v), 4) for k, v in g.sort_values(ascending=False).items()},
                   "angle": {a: round(float(g[[k for k in FEATS if F.FEATURES[k][0] == a]].sum()), 4) for a in F.ANGLES}}
    return imp


def fit_final(ds):
    models = {}
    for tg in TGT:
        d = ds[ds[tg].notna()]
        models[tg] = fit(d, d[tg])
    return models


def clean(o):
    """NaN·무한대를 null로(브라우저 JSON이 읽을 수 있게)."""
    if isinstance(o, float) and (np.isnan(o) or np.isinf(o)): return None
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating,)): return clean(float(o))
    return o


def save(models, cal, rep, imp, version=None, extra=None):
    # 12/24: 화면 모델은 300그루인데 단계 경계는 150그루 예측으로 정해져 '매도'가 두 배 가까이 나왔다(core/council/2026-12-24-chart-bands)
    used = {tg: m.num_trees() for tg, m in models.items()}
    if any(n != cal.get("rounds") for n in used.values()):
        raise SystemExit(f"점수를 내는 모델의 나무 수 {used}와 단계 경계를 정한 나무 수 {cal.get('rounds')}가 달라 저장하지 않음")
    os.makedirs(OUT, exist_ok=True)
    version = version or dt.date.today().isoformat()
    for tg, m in models.items():
        m.save_model(os.path.join(OUT, f"{tg}.txt"))
    meta = {"version": version, "features": FEATS, "targets": TGT, "params": PARAMS, "rounds": ROUNDS,
            "calibration": cal, "validation": rep, "importance": imp}
    if extra: meta.update(extra)
    json.dump(clean(meta), open(os.path.join(OUT, "meta.json"), "w"), ensure_ascii=False, indent=1, default=float)
    return meta


def _model_text(tg):
    with open(os.path.join(OUT, f"{tg}.txt"), encoding="utf-8") as f:   # newline 기본값 — CRLF도 LF로 읽힘
        return f.read()


def load():
    """저장된 모델과 그 모델이 배운 특징 목록(FEATS)을 함께 맞춘다 — features.py에 특징을 더해도 지금 모델은 그대로 돈다."""
    global FEATS
    meta = json.load(open(os.path.join(OUT, "meta.json")))
    # 파일 이름을 넘기지 않고 글자로 읽어 넘긴다 — 윈도우 사본(집 PC)에서 줄바꿈이 CRLF로 바뀌면 LightGBM이 "Model format error"로 죽는다(12/24 heavy 두 번 실패)
    models = {tg: lgb.Booster(model_str=_model_text(tg)) for tg in meta["targets"]}
    FEATS = list(meta["features"])
    return models, meta


if __name__ == "__main__":
    ds = pd.read_pickle(sys.argv[1])
    quick = "--quick" in sys.argv
    pp = os.path.join(os.path.dirname(sys.argv[1]), "wf_preds.pkl")
    if "--from-preds" in sys.argv and os.path.exists(pp):
        P = pd.read_pickle(pp)
    else:
        P = walkforward(ds, quick=quick)
        P.to_pickle(pp)
    rep = report(P)
    cal = calibrate(P)
    print(json.dumps(rep, ensure_ascii=False, indent=1, default=float))
    print(json.dumps(cal["verdicts"], ensure_ascii=False, default=float), json.dumps(cal["rule_verdicts"], ensure_ascii=False, default=float))
    print(json.dumps({tg: cal[tg]["table"] for tg in TGT}, ensure_ascii=False, default=float))
    models = fit_final(ds)
    imp = importance(models)
    save(models, cal, rep, imp)
    print("각도별 중요도", imp["up20"]["angle"])
