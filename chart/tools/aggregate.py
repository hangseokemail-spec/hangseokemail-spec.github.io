"""오퍼스 3명 판정을 규칙으로 집계하고, 페이블 중재 결과가 있으면 붙여 종목 JSON의 ai 칸에 넣는다.
사용: python3 aggregate.py <티커> <판정 폴더(judge_A.json, judge_B.json, judge_C.json, fable.json)> <판정일> [페이블 호출 이유 ...]
"""
import sys, os, json

SCALE = {"매수": 2, "분할매수": 1, "관망": 0, "분할매도": -1, "매도": -2}
NAME = {v: k for k, v in SCALE.items()}


LABELS = ["상승 추세 중 조정", "하락 추세 중 반등", "조정이 깊어짐", "상승 추세", "하락 추세"]


def phase_label(text):
    """AI가 쓴 국면 문장에서 화면 큰 글씨용 국면 이름을 찾는다(긴 이름 먼저)."""
    for lb in LABELS:
        if lb in (text or ""): return lb
    return None


def aggregate(judges):
    vs = [SCALE[j["verdict"]] for j in judges]
    confs = [j["confidence"] for j in judges]
    avg = sum(confs) / len(confs)
    counts = {}
    for v in vs: counts[v] = counts.get(v, 0) + 1
    top = max(counts.values())
    if top == 3:
        return {"rule": "만장일치", "verdict": NAME[vs[0]], "confidence": round(avg), "needs_fable": avg < 50, "why": [] if avg >= 50 else ["평균 확신도 50 미만"]}
    if top == 2:
        maj = [v for v, c in counts.items() if c == 2][0]
        mino = [v for v in vs if v != maj][0]
        gap = abs(maj - mino)
        why = []
        if gap >= 2: why.append("소수 의견이 두 칸 이상 떨어짐")
        if avg < 50: why.append("평균 확신도 50 미만")
        return {"rule": f"2:1 ({NAME[maj]} 2, {NAME[mino]} 1)", "verdict": NAME[maj], "confidence": round(avg - 10), "needs_fable": bool(why), "why": why}
    return {"rule": "1:1:1", "verdict": "관망", "confidence": round(avg - 20), "needs_fable": True, "why": ["세 판정이 모두 다름"]}


if __name__ == "__main__":
    tk, d, date = sys.argv[1], sys.argv[2], sys.argv[3]
    extra = sys.argv[4:]
    judges = [json.load(open(os.path.join(d, f"judge_{x}.json"))) for x in "ABC"]
    agg = aggregate(judges)
    reasons = agg["why"] + extra
    fable = json.load(open(os.path.join(d, "fable.json"))) if os.path.exists(os.path.join(d, "fable.json")) else None
    here = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(here, "..", "data", "t", f"{tk}.json")
    data = json.load(open(p))
    if fable:
        final = {k: fable.get(k) for k in ("verdict", "confidence", "summary", "phase", "levels")}
        final["phase_label"] = phase_label(fable.get("phase", ""))
        path = ["오퍼스 3명 독립 판정", agg["rule"], "페이블 중재"]
    else:
        maj = [j for j in judges if j["verdict"] == agg["verdict"]]
        final = {"verdict": agg["verdict"], "confidence": agg["confidence"], "summary": maj[0]["summary"] if maj else "", "phase": maj[0]["phase"] if maj else "", "levels": maj[0]["levels"] if maj else data["levels"]}
        final["phase_label"] = phase_label(final["phase"])
        path = ["오퍼스 3명 독립 판정", agg["rule"], "합의 확정" if agg["rule"] == "만장일치" else "다수 채택"]
    data["ai"] = {
        "date": date, "basis": f"{data['asof']} 종가 기준",
        "path": path,
        "flow": ["데이터 패킷(코드 계산)", "오퍼스 A·B·C 독립 판정", f"집계: {agg['rule']} → {agg['verdict']}(확신도 {agg['confidence']})"] + ([f"페이블 중재: {' · '.join(reasons)}"] if fable else []),
        "aggregate": agg, "judges": judges, "fable": fable, "fable_reasons": reasons if fable else [], "final": final,
    }
    json.dump(data, open(p, "w"), ensure_ascii=False, separators=(",", ":"))
    ip = os.path.join(here, "..", "data", "index.json")
    if os.path.exists(ip):
        ix = json.load(open(ip))
        for x in ix["list"]:
            if x["t"] == tk: x["ai"] = True; x["v"] = final["verdict"]
        json.dump(ix, open(ip, "w"), ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({"agg": agg, "final": final, "reasons": reasons}, ensure_ascii=False, indent=1))
