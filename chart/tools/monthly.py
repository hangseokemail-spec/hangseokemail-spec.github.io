"""월간 작업의 코드 부분: 모델 재학습(채택 규칙 포함) · 지표 예측력(IC) · 판정자 가중치 조정 · 논문 후보 찾기.
  python3 monthly.py <시세 폴더> <작업 폴더>
채택 규칙(과최적화 방지): 새 모델의 걷어가기 검증이 기존 모델 기록보다
  전체 AUC가 0.003 넘게 낮거나, 최근 3년 AUC가 0.005 넘게 낮으면 바꾸지 않는다. 바꾸면 이전 모델 정보는 db/model_history/에 남긴다.
판정자 가중치: 20일 채점 60건 이상일 때만, w = 1 + (적중률−50)/100 × 2 × n/(n+120), 0.7~1.3로 제한.
"""
import os, sys, json, shutil, datetime as dt, pandas as pd
import universe, fetch, features as F, model as M, grade, papers, ic

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DB = os.path.join(ROOT, "db")


def run(px, work):
    os.makedirs(work, exist_ok=True)
    universe.build()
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
    adopt = (n_all >= o_all - 0.003) and (n_3y >= o_3y - 0.005)
    decision = {"date": str(dt.date.today()), "old": old["version"], "old_auc": o_all, "new_auc": n_all, "old_auc_3y": o_3y, "new_auc_3y": n_3y, "adopted": adopt}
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


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
