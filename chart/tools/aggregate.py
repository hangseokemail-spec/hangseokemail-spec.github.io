"""판정자 A·B·C 판정 집계와 판정자 D(중재) 결과 반영.

화면에는 A·B·C·D로만 표시한다(모델 이름을 쓰지 않음).
- 집계: 판정자별 가중치(db/weights.json, 매달 성적으로 조정) 가중 평균 → 다섯 단계 판정
- D 호출: 판정이 두 칸 이상 벌어짐, 1:1:1, 평균 확신도 50 미만, (요청 종목만) 처음 보는 종목 또는 시장 조정·반등 국면에서 갈림
사용
  주간 묶음: python3 aggregate.py week <작업 폴더> <판정일>    (작업 폴더의 A_*.json B_*.json C_*.json [D_*.json])
  종목 하나:  python3 aggregate.py one <티커> <판정 폴더> <판정일> [D 이유 ...]
"""
import os, sys, json, glob, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCALE = {"매수": 2, "분할매수": 1, "관망": 0, "분할매도": -1, "매도": -2}
NAME = {v: k for k, v in SCALE.items()}
LABELS = ["상승 추세 중 조정", "하락 추세 중 반등", "조정이 깊어짐", "상승 추세", "하락 추세"]
ROLE = {"A": "추세·국면", "B": "패턴·매매 가격", "C": "위험·반대 근거", "D": "의견 종합"}


# ── AI 판정과 다각도 모델이 크게 엇갈릴 때(2026-12-02 판정 점검, 근거 수치는 engine.py apply_ai 주석과 db/reviews/verdict_check_2026-12-02.json)
CONFLICT_DEC_DOWN = 1    # AI가 매수 쪽인데 모델이 10단계 중 이 단계 이하면 화면 판정을 관망으로 낮춘다(2단계는 뒤 기간에서 나쁘지 않아 뺌)
CONFLICT_DEC_UP = 8      # AI가 매수 쪽이 아닌데 모델이 이 단계 이상이고 모델 판정이 매수 쪽이면 '엇갈림' 표시(판정은 그대로)
BUY_SIDE = ("매수", "분할매수")


def reconcile(view, model):
    """AI 판정으로 만든 화면 판정(view)을 다각도 모델과 맞춰 본다. view를 고쳐서 돌려준다.
    - 낮춤(down): AI 매수 쪽 + 모델 1단계 → 화면 판정 '관망', 원래 AI 판정은 view.ai_verdict에 남긴다(AI 기록·채점은 db/judgments 그대로).
    - 올림(up): AI 관망·파는 쪽 + 모델 8단계 이상(모델 판정 매수 쪽) → 여기선 view.conflict만 붙이고, engine.apply_ai가 화면을 모델 판정으로 바꾼다(12/02 선생님 결정).
    """
    if not view or view.get("src") != "ai" or not model: return view
    dec, mv, av = model.get("dec_up"), model.get("verdict"), view.get("verdict")
    if dec is None: return view
    if av in BUY_SIDE and dec <= CONFLICT_DEC_DOWN:
        view["ai_verdict"] = av; view["ai_headline"] = view.get("headline")
        view["verdict"] = "관망"
        view["conflict"] = {"kind": "down", "ai": av, "model": mv, "dec": dec,
                            "note": f"판정자는 {av}였지만 다각도 모델이 10단계 중 {dec}단계(시장보다 약할 쪽)라 관망으로 낮췄습니다. 모델이 {CONFLICT_DEC_DOWN + 1}단계 이상으로 올라오면 판정자 판정으로 돌아갑니다."}
        view["headline"] = f"판정자 {av} · 모델 {dec}단계로 엇갈려 관망 — " + (view.get("ai_headline") or "")
        # 계획: '지금 매수'는 빼고 'N차 매수'는 '분할매수 검토'로 바꾼다(새 목록 — ai.final의 원래 계획은 건드리지 않음)
        view["plan"] = [dict(r, do="분할매수 검토") if "매수" in (r.get("do") or "") else dict(r)
                        for r in (view.get("plan") or []) if not (r.get("when") == "지금" and "매수" in (r.get("do") or ""))]
    elif av not in BUY_SIDE and dec >= CONFLICT_DEC_UP and mv in BUY_SIDE:
        view["conflict"] = {"kind": "up", "ai": av, "model": mv, "dec": dec,
                            "note": f"판정자는 {av}이지만 다각도 모델은 {mv}(10단계 중 {dec}단계)로 엇갈립니다. 판정은 판정자 것을 그대로 보여 줍니다."}
    return view


def weights():
    p = os.path.join(ROOT, "db", "weights.json")
    w = json.load(open(p)) if os.path.exists(p) else {}
    return w.get("judges", {"A": 1.0, "B": 1.0, "C": 1.0})


def phase_label(text):
    for lb in LABELS:
        if lb in (text or ""): return lb
    return None


def aggregate(votes, w=None, watch=False, market_state=None, first_seen=False):
    """votes: {'A': {verdict, confidence}, ...} → 집계 결과와 D 호출 이유."""
    w = w or weights()
    vs = {k: SCALE[v["verdict"]] for k, v in votes.items()}
    confs = [v.get("confidence", 50) for v in votes.values()]
    avg = sum(confs) / len(confs)
    tw = sum(w.get(k, 1.0) for k in vs)
    score = sum(w.get(k, 1.0) * s for k, s in vs.items()) / tw
    uniq = set(vs.values())
    spread = max(vs.values()) - min(vs.values())
    why = []
    if spread >= 2: why.append("판정이 두 칸 이상 벌어짐")
    if len(uniq) == 3: why.append("세 판정이 모두 다름")
    if avg < 50: why.append("평균 확신도 50 미만")
    if watch and first_seen: why.append("처음 보는 요청 종목")
    if watch and market_state in ("조정", "반등") and len(uniq) > 1: why.append(f"시장 {market_state} 국면에서 판정이 갈림")
    if len(uniq) == 1:
        rule, conf = "만장일치", round(avg)
    elif len(uniq) == 2:
        maj = max(uniq, key=lambda s: sum(1 for x in vs.values() if x == s))
        rule, conf = f"2:1 ({NAME[maj]} 2, {NAME[[x for x in uniq if x != maj][0]]} 1)", round(avg - 10)
    else:
        rule, conf = "1:1:1", round(avg - 20)
    verdict = NAME[int(round(score))] if len(uniq) > 1 else NAME[list(uniq)[0]]
    return {"rule": rule, "verdict": verdict, "score": round(score, 3), "confidence": conf, "needs_d": bool(why), "why": why}


def final_from(agg, judges, d_out, levels_default):
    if d_out:
        f = {k: d_out.get(k) for k in ("verdict", "confidence", "headline", "watch", "plan", "phase", "levels", "triggers", "review", "levels_note")}
        f["summary"] = d_out.get("summary") or d_out.get("headline")
    else:
        same = [j for j in judges.values() if j["verdict"] == agg["verdict"]] or list(judges.values())
        best = max(same, key=lambda j: j.get("confidence", 0))
        f = {"verdict": agg["verdict"], "confidence": agg["confidence"], "headline": best.get("headline") or best.get("summary"),
             "watch": best.get("watch") or [], "plan": best.get("plan") or [], "phase": best.get("phase"),
             "levels": best.get("levels") or levels_default, "summary": best.get("summary")}
    f["phase_label"] = phase_label(f.get("phase") or "")
    if not f.get("levels"): f["levels"] = levels_default
    return f


def write_ai(tk, judges, agg, d_out, reasons, date, basis_date):
    p = os.path.join(ROOT, "data", "t", f"{tk}.json")
    data = json.load(open(p))
    final = final_from(agg, judges, d_out, {k: data["levels"][k] for k in ("buy", "stop", "sell")})
    path = ["A·B·C 독립 판정", agg["rule"]] + (["의견 종합"] if d_out else ["합의 확정" if agg["rule"] == "만장일치" else "가중 다수 채택"])
    data["ai"] = {"date": date, "basis_date": basis_date, "basis": f"{basis_date} 종가 기준", "path": path,
                  "flow": ["자료 묶음(코드 계산)", "A·B·C 독립 판정", f"집계: {agg['rule']} → {agg['verdict']}"] + ([f"의견 종합: {' · '.join(reasons)}"] if d_out else []),
                  "aggregate": agg, "judges": [dict(j, judge=k, role=ROLE[k]) for k, j in judges.items()],
                  "d": d_out, "d_reasons": reasons if d_out else [], "final": final}
    v = data.get("view") or {}
    data["view"] = {"src": "ai", "verdict": final["verdict"], "confidence": final.get("confidence"),
                    "headline": final.get("headline") or final.get("summary"), "watch": final.get("watch") or [],
                    "plan": final.get("plan") or v.get("plan") or [], "date": date, "phase_label": final.get("phase_label")}
    reconcile(data["view"], data.get("model"))   # 모델과 크게 엇갈리면 낮춤·표시(AI 기록 final은 그대로)
    json.dump(data, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    ip = os.path.join(ROOT, "data", "index.json")
    ix = json.load(open(ip))
    for x in ix["list"]:
        if x["t"] == tk:
            x["ai"] = True; x["v"] = data["view"]["verdict"]; x["src"] = "ai"
            x.pop("cf", None); x.pop("av", None)
            if data["view"].get("conflict"): x["cf"] = data["view"]["conflict"]["kind"]; x["av"] = final["verdict"]
    json.dump(ix, open(ip, "w"), ensure_ascii=False, separators=(",", ":"))
    return {"t": tk, "phase": data["phase"], "votes": {k: {"verdict": j["verdict"], "confidence": j.get("confidence")} for k, j in judges.items()},
            "agg": agg, "d": bool(d_out), "final": {"verdict": final["verdict"], "confidence": final.get("confidence"), "levels": final.get("levels")}}


def load_many(work, who):
    out = {}
    for p in sorted(glob.glob(os.path.join(work, f"{who}_*.json"))):
        for x in json.load(open(p)):
            out[x["t"]] = x
    return out


def week(work, date):
    """1단계(D 전): D가 필요한 종목 목록을 d_needed.json으로. 2단계(D 뒤): 모두 반영하고 db/judgments에 기록."""
    lst = json.load(open(os.path.join(work, "list.json")))
    mk = json.load(open(os.path.join(work, "market.json")))
    A, B, C = load_many(work, "A"), load_many(work, "B"), load_many(work, "C")
    D = load_many(work, "D")
    sp = os.path.join(work, "skip_d.json")
    skip = set(json.load(open(sp))) if os.path.exists(sp) else set()
    seen = set()
    for p in glob.glob(os.path.join(ROOT, "db", "judgments", "*.json")):
        seen |= {x["t"] for x in json.load(open(p))["rows"]}
    need, rows = [], []
    for tk in lst["tickers"]:
        if not (tk in A and tk in B and tk in C): continue
        judges = {"A": A[tk], "B": B[tk], "C": C[tk]}
        agg = aggregate(judges, watch=tk in lst["watch"], market_state=mk["market"]["state"], first_seen=tk not in seen)
        if agg["needs_d"] and tk not in D and tk in skip:
            agg["why"] = agg["why"] + ["D 생략(주간 한도 12종목 초과)"]
        elif agg["needs_d"] and tk not in D:
            need.append({"t": tk, "why": agg["why"], "watch": tk in lst["watch"], "spread": max(SCALE[j["verdict"]] for j in judges.values()) - min(SCALE[j["verdict"]] for j in judges.values())})
            continue
        rows.append(write_ai(tk, judges, agg, D.get(tk), agg["why"], date, mk["asof"]))
    need.sort(key=lambda x: (not x["watch"], -x["spread"]))
    json.dump(need, open(os.path.join(work, "d_needed.json"), "w"), ensure_ascii=False, indent=1)
    if not need:
        os.makedirs(os.path.join(ROOT, "db", "judgments"), exist_ok=True)
        jp = os.path.join(ROOT, "db", "judgments", f"{mk['asof']}.json")
        old = json.load(open(jp))["rows"] if os.path.exists(jp) else []
        keep = {x["t"]: x for x in old}; keep.update({x["t"]: x for x in rows})
        json.dump({"date": date, "basis_date": mk["asof"], "market": mk["market"], "model": mk["model"], "rows": list(keep.values())},
                  open(jp, "w"), ensure_ascii=False, indent=0)
    print("반영", len(rows), "D 필요", len(need))
    return need


if __name__ == "__main__":
    if sys.argv[1] == "week":
        week(sys.argv[2], sys.argv[3])
    else:
        tk, d, date = sys.argv[2], sys.argv[3], sys.argv[4]
        reasons = sys.argv[5:]
        judges = {k: json.load(open(os.path.join(d, f"judge_{k}.json"))) for k in "ABC"}
        agg = aggregate(judges)
        dp = os.path.join(d, "D.json") if os.path.exists(os.path.join(d, "D.json")) else os.path.join(d, "fable.json")
        d_out = json.load(open(dp)) if os.path.exists(dp) else None
        data = json.load(open(os.path.join(ROOT, "data", "t", f"{tk}.json")))
        row = write_ai(tk, judges, agg, d_out, reasons or agg["why"], date, data["asof"])
        jp = os.path.join(ROOT, "db", "judgments", f"{data['asof']}.json")
        os.makedirs(os.path.dirname(jp), exist_ok=True)
        J = json.load(open(jp)) if os.path.exists(jp) else {"date": date, "basis_date": data["asof"], "market": data["market"], "rows": []}
        J["rows"] = [x for x in J["rows"] if x["t"] != tk] + [row]
        json.dump(J, open(jp, "w"), ensure_ascii=False, indent=0)
        print(json.dumps(row, ensure_ascii=False))
