"""2026-11-26 한 번: 미너비니 특징을 더한 모델로 바꾼다(sepa_test.py 비교에서 채택 규칙 통과 — 전체 AUC −0.0014(허용 −0.003), 최근 3년 +0.0018, 최근 1년 +0.010).
사용: python3 retrain_sepa.py <ds_sepa.pkl> <작업 폴더>
걷어가기 검증은 빠른 학습(150회), 최종 모델은 300회. 결정은 db/model_decisions.json에 남기고, 콜 기록(data/h·db/calls_oos.json)도 새 예측으로 다시 만든다.
"""
import os, sys, json, datetime as dt, shutil, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import features as F, model as M

ds = pd.read_pickle(sys.argv[1]); work = sys.argv[2]
M.FEATS = list(F.FEATURES)
old = json.load(open(os.path.join(ROOT, "data", "model", "meta.json")))
hist = os.path.join(ROOT, "db", "model_history", old["version"])
os.makedirs(hist, exist_ok=True)
for f in os.listdir(os.path.join(ROOT, "data", "model")):
    shutil.copy(os.path.join(ROOT, "data", "model", f), hist)
P = M.walkforward(ds, quick=True)
P.to_pickle(os.path.join(work, "wf_preds.pkl"))
rep = M.report(P); cal = M.calibrate(P)
models = M.fit_final(ds); imp = M.importance(models)
dec = {"date": str(dt.date.today()), "old": old["version"], "old_auc": old["validation"]["전체"]["다각도 모델"]["auc"],
       "new_auc": rep["전체"]["다각도 모델"]["auc"], "old_auc_3y": old["validation"]["최근3년"]["다각도 모델"]["auc"], "new_auc_3y": rep["최근3년"]["다각도 모델"]["auc"],
       "adopted": True, "why": "미너비니 SEPA·시장 꼭지/바닥 특징 15개 추가(선생님 지시 2026-11-26). 같은 자료·같은 빠른 학습 비교: 전체 AUC 0.5177→0.5163(허용 범위), 최근 3년 0.5387→0.5405, 최근 1년 0.5697→0.5797, 상위 10% 시장 대비 20일 최근 1년 +3.56%→+3.88% (db/sepa_validation.json)",
       "features": len(M.FEATS)}
M.save(models, cal, rep, imp, version=str(dt.date.today()) + "+sepa", extra={"decision": dec})
dp = os.path.join(ROOT, "db", "model_decisions.json")
D = json.load(open(dp)) if os.path.exists(dp) else []
(D if isinstance(D, list) else D.setdefault("list", [])).append(dec)
json.dump(D, open(dp, "w"), ensure_ascii=False, indent=1)
print("검증", json.dumps(rep["전체"], ensure_ascii=False), json.dumps(rep["최근3년"], ensure_ascii=False))
print("각도별 중요도", imp["up20"]["angle"])
import history
history.build_calls(os.path.join(work, "wf_preds.pkl"))
print("완료")
