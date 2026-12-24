"""월간 작업의 코드 부분: 시총 순위 확인(상위 100 구성) · 모델 재학습(채택 규칙 포함) · 지표 예측력(IC) · 판정자 가중치 조정 · 논문 후보 찾기.
  python3 monthly.py <시세 폴더> <작업 폴더>
채택 규칙(과최적화 방지): 새 모델의 걷어가기 검증이 기존 모델 기록보다
  전체 AUC가 0.003 넘게 낮거나, 최근 3년 AUC가 0.005 넘게 낮으면 바꾸지 않는다. 바꾸면 이전 모델 정보는 db/model_history/에 남긴다.
  AUC는 단계 경계를 보지 못하므로 band_change도 통과해야 한다(12/24 core/council/2026-12-24-chart-bands). 못 넘으면 지금 모델과 경계를 함께 둔다.
판정자 가중치: 20일 채점 60건 이상일 때만, w = 1 + (적중률−50)/100 × 2 × n/(n+120), 0.7~1.3로 제한.
시총 순위: 나스닥 전 종목 목록으로 미국 상장(ADR 포함) 시총 상위 100을 다시 뽑는다(2026-11-25 선생님 결정: 한 달마다 확인, 바뀌면 맞춰 바꿈).
  들어온·나간 종목은 db/universe_changes.json과 <작업 폴더>/universe_changes.json에 남고, 구성이 바뀌었거나 모델이 바뀌었으면 끝에 전 종목을 다시 계산한다.
  상위에서 빠지고 S&P 500·요청 종목도 아닌 종목은 분석 대상에서 빠지므로 data/t·data/h 파일을 지운다(오래된 판정이 남지 않게).
"""
import os, sys, json, shutil, datetime as dt, pandas as pd
import universe, fetch, features as F, model as M, grade, papers, ic

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DB = os.path.join(ROOT, "db")


def band_change(P, old_cuts, new_cuts, since="2023-01-01", drop=0.10, shift=20):
    """같은 점수에 지금 경계와 새 경계를 대어, 판단 수익(날짜 고르게)이 10% 넘게 줄거나 매수 쪽·매도의 비율이 20%p 넘게 달라지면 막는다."""
    g = P[P.date >= since]; down = ((g.r12_1.fillna(0) < 0) & (g.r21.fillna(0) < 0)).values; edge, share = [], []
    for c in (old_cuts, new_cuts):
        v = pd.Series(M.verdict_from(M.np.searchsorted(c, g.p_up20.values, side="right") + 1, down), index=g.index)
        edge.append(float((v.map(grade.DIR).astype(float) * g.ex20).groupby(g.date).mean().mean()) * 100)
        share.append([float((v == "매도").mean()) * 100, float(v.isin(["매수", "분할매수"]).mean()) * 100])
    ok = edge[1] >= edge[0] - drop * abs(edge[0]) and all(abs(a - b) <= shift for a, b in zip(*share))     # 값이 비면(NaN) 거짓이라 막힘
    return {"ok": bool(ok), "edge_old": round(edge[0], 4), "edge_new": round(edge[1], 4), "sell_buy_old": [round(x, 1) for x in share[0]], "sell_buy_new": [round(x, 1) for x in share[1]]}


def run(px, work):
    os.makedirs(work, exist_ok=True)
    u = universe.build()   # 시총 순위 다시 확인(온라인). 실패하면 지난 목록 그대로
    ch = u["changes"]
    changed = bool(u["rank_asof"] == str(dt.date.today()) and (ch["entered"] or ch["left"]))
    json.dump({"rank_asof": u["rank_asof"], "top_n": u["top_n"], "changed": changed, **ch}, open(os.path.join(work, "universe_changes.json"), "w"), ensure_ascii=False, indent=1)
    print(f"시총 상위 {u['top_n']} 순위 확인({u['rank_asof']}):", "들어옴", [z["t"] for z in ch["entered"]], "나감", [z["t"] for z in ch["left"]], "거래 적어 제외", [z["t"] for z in ch["skipped_low_volume"]])
    for z in ch["left"]:
        if not z["still_in_universe"]:
            for sub in ("t", "h"):
                fp = os.path.join(ROOT, "data", sub, f"{z['t']}.json")
                if os.path.exists(fp): os.remove(fp)
    fetch.main(px, full=not os.path.exists(os.path.join(px, "SPY.csv")))
    uni = json.load(open(os.path.join(DB, "universe.json")))["list"]
    ds, _ = F.build(px, uni, dates="sample", step=5)
    ds.to_pickle(os.path.join(work, "ds.pkl"))
    old = json.load(open(os.path.join(ROOT, "data", "model", "meta.json")))
    P = M.walkforward(ds)
    P.to_pickle(os.path.join(work, "wf_preds.pkl"))
    import history
    history.build_calls(os.path.join(work, "wf_preds.pkl"))  # 차트 화살표(과거 매수·매도 콜)와 성공률
    rep = M.report(P); cal = M.calibrate(P)
    o_all = old["validation"]["전체"]["다각도 모델"]["auc"]; n_all = rep["전체"]["다각도 모델"]["auc"]
    o_3y = old["validation"]["최근3년"]["다각도 모델"]["auc"]; n_3y = rep["최근3년"]["다각도 모델"]["auc"]
    bands = band_change(P, old["calibration"]["up20"]["cuts"], cal["up20"]["cuts"])
    adopt = (n_all >= o_all - 0.003) and (n_3y >= o_3y - 0.005) and bands["ok"]
    decision = {"date": str(dt.date.today()), "old": old["version"], "old_auc": o_all, "new_auc": n_all, "old_auc_3y": o_3y, "new_auc_3y": n_3y, "bands": bands, "adopted": adopt}
    if adopt:
        os.makedirs(os.path.join(DB, "model_history"), exist_ok=True)
        shutil.copy(os.path.join(ROOT, "data", "model", "meta.json"), os.path.join(DB, "model_history", f"meta-{old['version']}.json"))
        models = M.fit_final(ds)
        M.save(models, cal, rep, M.importance(models))
    hist_p = os.path.join(DB, "model_decisions.json")
    hist = json.load(open(hist_p)) if os.path.exists(hist_p) else []
    hist.append(decision); json.dump(hist, open(hist_p, "w"), ensure_ascii=False, indent=1, default=float)
    print("모델 결정", decision)
    # 지표 예측력
    os.system(f"cd {HERE} && python3 ic.py {os.path.join(work, 'ds.pkl')}")
    # 판정자 가중치
    g = grade.run(px)
    wp = os.path.join(DB, "weights.json")
    W = json.load(open(wp)) if os.path.exists(wp) else {"judges": {"A": 1.0, "B": 1.0, "C": 1.0}, "history": []}
    allsrc = g["by_src"]["전체"]
    for k in ("A", "B", "C"):
        e = allsrc.get(f"판정자 {k}", {})
        n, hit = e.get("n20", 0), e.get("hit20")
        if n >= 60 and hit is not None:
            w = 1 + (hit - 50) / 100 * 2 * n / (n + 120)
            W["judges"][k] = round(min(1.3, max(0.7, w)), 3)
    W["history"].append({"date": str(dt.date.today()), "judges": dict(W["judges"]),
                         "basis": {k: allsrc.get(f"판정자 {k}", {}) for k in ("A", "B", "C", "D")} | {"모델": allsrc.get("모델", {}), "AI 최종": allsrc.get("AI 최종", {})}})
    json.dump(W, open(wp, "w"), ensure_ascii=False, indent=1)
    print("판정자 가중치", W["judges"])
    # 논문 후보
    papers.scan(work)
    # 상위 100 구성이 바뀌었거나 모델이 바뀌었으면 전 종목 다시 계산(보드·차트 파일·긴 기록·db/log)
    if changed or adopt:
        import engine
        engine.run(px)
        print("전 종목 다시 계산:", "구성 변경" if changed else "", "모델 교체" if adopt else "")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
