#!/usr/bin/env python3
"""판단 기록 도구 (core/decisions/README.md).

  check [--base REF]   모양 검사 + 추가 전용 검사(REF 시점의 파일이 지금 파일의 앞부분 그대로인지)
  add '<JSON>'         모양 검사 후 그달 파일 끝에 붙인다(known_at 자동)
  due                  due.json: 채점할 날이 지난 결정, 답 기한이 지난 권고
  board                scoreboard.json: 판단자·앱·종류별 성적
  all                  check + due + board
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIR = os.path.join(ROOT, "core", "decisions")
KST = dt.timezone(dt.timedelta(hours=9))
APPS = {"hq", "paper", "seokonomy", "seoks", "picker", "top100", "etf", "stock", "guru13f",
        "editorial", "model_book", "my_book",
        "brief"}  # 12/19 — 석스 브리프(12/8 창간) 정정 줄을 받아 줌
KINDS = {"review", "advice", "decision", "grade", "correction", "pointer"}
TYPES = {"weight", "factor_add", "factor_add_trial", "factor_drop", "model_swap", "rule_change", "keep",
         "editorial", "model_book", "my_book",
         "rule", "source", "job"}  # 12/13 W50 결정 줄(D-hq-2026-12-13-1~6)이 쓰는 종류 — 받아 줌
VERDICTS = {"맞음", "틀림", "판단불가"}
ANSWERS = {"받아들임", "고쳐 받아들임", "거절"}
NEED = {
    "review": ["minutes", "summary"],
    "advice": ["review", "target", "proposal", "reason", "answer_by"],
    "decision": ["type", "target", "chosen", "reason", "prediction", "review_on", "confidence"],
    "grade": ["ref", "verdict", "note"],
    "correction": ["ref", "fix"],
    "pointer": ["ref"],
}
PRED_NEED = ["metric", "baseline", "success_if", "fail_if", "horizon_days"]


def today():
    return dt.datetime.now(KST).date().isoformat()


def load_all():
    rows = []
    # 달 장부(YYYY-MM.jsonl)만 읽는다 — pins.jsonl(결정 대조 고정 줄, decision_guard.py 몫)은 kind가 없어
    # 12/3 13:50부터 core-decisions가 KeyError로 매일 실패했다(2026-12-07 전략실 편지 1조 고침)
    for f in sorted(glob.glob(os.path.join(DIR, "[0-9][0-9][0-9][0-9]-[0-9][0-9].jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except ValueError as e:
                    rows.append({"_err": f"{os.path.basename(f)}:{i} JSON 아님: {e}"})
                    continue
                r["_at"] = f"{os.path.basename(f)}:{i}"
                rows.append(r)
    return normalize(rows)


def normalize(rows):
    """옛 줄은 고치지 않고 읽을 때만 맞춘다(2026-12-13 W50 — 모양 다른 줄 때문에 12/9 16:13부터 core-decisions가 매일 실패).
    - 같은 뜻 다른 이름: date←at[:10], correction의 ref←of, fix←fixed·what·to, 0~100 confidence → 0~1, shadow true → {kept:true}
    - correction이 결정과 같은 id를 다시 쓴 경우(D-hq-2026-12-09-4·6): 그 id를 ref로 본다(id 겹침 아님)
    - correction 줄의 patch{…}: ref 줄에 **빈 칸만** 채운다(있는 값은 안 바꿈) — kind·date 없는 줄, 예측 없이 적힌 결정(no_grade)을 정정하는 길
    - correction의 app이 비면 ref 줄의 app"""
    first = {}
    for r in rows:
        if "_err" in r:
            continue
        if not r.get("date") and isinstance(r.get("at"), str) and len(r["at"]) >= 10:
            r["date"] = r["at"][:10]
        if not r.get("date"):   # date를 빠뜨린 줄은 id 속 날짜로(12/19 D-hq-2026-12-19-c뇌비상해제)
            m = re.search(r"(\d{4}-\d{2}-\d{2})", str(r.get("id") or ""))
            if m:
                r["date"] = m.group(1)
        if r.get("kind") == "correction":
            if not r.get("ref"):
                if r.get("of"):
                    r["ref"] = r["of"]
                elif r.get("id") in first and first[r["id"]].get("kind") != "correction":
                    r["ref"] = r["id"]
                    r["_same_id"] = True
            if r.get("fix") in (None, "", []):
                for k in ("fixed", "what", "to"):
                    if r.get(k) not in (None, "", []):
                        r["fix"] = r[k]
                        break
        first.setdefault(r.get("id"), r)
    for r in rows:
        if "_err" in r or r.get("kind") != "correction" or not isinstance(r.get("patch"), dict):
            continue
        t = first.get(r.get("ref"))
        if t is None:
            continue
        for k, v in r["patch"].items():
            if t.get(k) in (None, "", []):
                t[k] = v
        if not t.get("date") and isinstance(t.get("at"), str):
            t["date"] = t["at"][:10]
    for r in rows:
        if "_err" in r:
            continue
        if r.get("kind") == "correction" and not r.get("app") and r.get("ref") in first:
            r["app"] = first[r["ref"]].get("app")
        cf = r.get("confidence")
        if isinstance(cf, (int, float)) and not isinstance(cf, bool) and 1 < cf <= 100:
            r["confidence"] = cf / 100
        if r.get("shadow") is True:
            r["shadow"] = {"kept": True}
        elif r.get("shadow") is False:
            r["shadow"] = {"why_not": "기록에 false로 적힘"}
    return rows


def problems_of(r, ids):
    p = []
    k = r.get("kind")
    if k not in KINDS:
        return [f"kind '{k}' 모름"]
    for c in ["id", "date", "app", "by"]:
        if not r.get(c):
            p.append(f"'{c}' 없음")
    if r.get("app") and r["app"] not in APPS:
        p.append(f"app '{r['app']}' 모름")
    nogr = k == "decision" and r.get("no_grade")   # 미리 적은 예측 없이 기록된 결정 — 채점하지 않음(정정 줄 patch로만 붙음)
    for c in NEED[k]:
        if nogr and c not in ("type", "target"):
            continue
        if r.get(c) in (None, "", []):
            p.append(f"'{c}' 없음")
    if k == "decision":
        if r.get("type") not in TYPES:
            p.append(f"type '{r.get('type')}' 모름")
        pr = r.get("prediction") or {}
        for c in ([] if nogr else PRED_NEED):
            if pr.get(c) in (None, ""):
                p.append(f"prediction.{c} 없음(미리 적은 예측이 있어야 채점할 수 있다)")
        cf = r.get("confidence")
        if not nogr and (not isinstance(cf, (int, float)) or not 0 <= cf <= 1):
            p.append("confidence는 0~1 숫자")
        if not nogr and r.get("type") in {"weight", "model_swap", "rule_change"}:
            sh = r.get("shadow") or {}
            if not sh.get("kept"):
                p.append("shadow.kept 필요(바꾸기 전 판을 그림자로 계속 계산) — 못 하면 shadow.why_not")
                if sh.get("why_not"):
                    p.pop()
        for a in r.get("answers", []):
            if a.get("verdict") not in ANSWERS:
                p.append(f"answers.verdict '{a.get('verdict')}'는 {sorted(ANSWERS)} 중 하나")
            if a.get("advice") not in ids:
                p.append(f"answers.advice '{a.get('advice')}' 없는 권고")
    if k == "grade":
        if r.get("verdict") not in VERDICTS:
            p.append(f"verdict '{r.get('verdict')}'는 맞음·틀림·판단불가 중 하나")
    if k in {"grade", "correction"} and r.get("ref") not in ids and not (k == "correction" and (state_ref(r.get("ref")) or str(r.get("ref") or "").split(" ")[0] in ids)):   # 'D-… 덧붙인 말'도 그 결정을 가리킨 것
        p.append(f"ref '{r.get('ref')}' 없는 기록")
    if k == "advice" and r.get("review") not in ids:
        p.append(f"review '{r.get('review')}' 없는 합동 검토")
    return p


def state_ref(ref):
    """정정이 결정 줄이 아니라 운용 상태 파일을 가리키는 경우 — '<이름> <날짜>'이고 core/thesis/<이름>.json이 있으면 인정(12/19 brain_fallback)."""
    m = re.fullmatch(r"([a-z0-9_]+) \d{4}-\d{2}-\d{2}", str(ref or ""))
    return bool(m and os.path.exists(os.path.join(ROOT, "core", "thesis", m.group(1) + ".json")))


def git_show(ref, path):
    r = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def check(base=None):
    errs = []
    rows = load_all()
    ids = set()
    for r in rows:
        if "_err" in r:
            errs.append(r["_err"])
            continue
        if r.get("id") in ids and not r.get("_same_id"):
            errs.append(f"{r['_at']} id '{r['id']}' 겹침")
        ids.add(r.get("id"))
    for r in rows:
        if "_err" in r:
            continue
        for p in problems_of(r, ids):
            errs.append(f"{r['_at']} {r.get('id', '?')}: {p}")
    if base:
        for f in sorted(glob.glob(os.path.join(DIR, "*.jsonl"))):
            rel = os.path.relpath(f, ROOT)
            old = git_show(base, rel)
            if old is None:
                continue
            with open(f, encoding="utf-8") as fh:
                new = fh.read()
            if not new.startswith(old.rstrip("\n")):
                errs.append(f"{rel}: 예전 줄이 바뀌거나 지워졌다(추가 전용 위반). 고치려면 correction 줄을 덧붙인다")
        out = subprocess.run(["git", "-C", ROOT, "diff", "--name-status", base, "--", "core/decisions"],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            st, path = line.split("\t", 1)
            if st.startswith("D") and path.endswith(".jsonl"):
                errs.append(f"{path}: 기록 파일이 지워졌다")
    return errs


def add(js):
    r = json.loads(js)
    now = dt.datetime.now(dt.timezone.utc)
    r.setdefault("known_at", now.strftime("%Y-%m-%dT%H:%MZ"))
    r.setdefault("date", today())
    ids = {x.get("id") for x in load_all()}
    if r.get("id") in ids:
        sys.exit(f"id '{r['id']}' 이미 있음")
    ps = problems_of(r, ids | {r.get("id")})
    if ps:
        sys.exit("모양이 맞지 않아 적지 않았다:\n- " + "\n- ".join(ps))
    path = os.path.join(DIR, r["date"][:7] + ".jsonl")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"적음: {os.path.relpath(path, ROOT)} {r['id']}")


def due():
    rows = [r for r in load_all() if "_err" not in r]
    t = today()
    rows = [r for r in rows if r.get("kind") in KINDS]   # 모양 틀린 줄 하나로 채점 대기 전체가 멈추지 않게(12/13)
    graded = {r.get("ref") for r in rows if r["kind"] == "grade"}
    answered = {a.get("advice") for r in rows if r["kind"] == "decision" for a in r.get("answers", [])}
    out = {"_설명": "채점할 날이 지난 결정과 답 기한이 지난 권고. core-decisions 액션이 매일 다시 만든다.",
           "made": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
           "to_grade": [{"id": r["id"], "app": r.get("app"), "review_on": r["review_on"], "metric": (r.get("prediction") or {}).get("metric")}
                        for r in rows if r["kind"] == "decision" and not r.get("no_grade") and str(r.get("review_on") or "9999") <= t
                        and r["id"] not in graded],
           "unanswered_advice": [{"id": r["id"], "app": r.get("app"), "answer_by": r.get("answer_by"), "proposal": r.get("proposal")}
                                 for r in rows if r["kind"] == "advice" and str(r.get("answer_by") or "9999") < t and r["id"] not in answered]}
    with open(os.path.join(DIR, "due.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return out


def board():
    rows = [r for r in load_all() if "_err" not in r and r.get("kind") in KINDS]
    byid = {}
    for r in rows:
        byid.setdefault(r.get("id"), r)
    stats = {}

    def bump(key, verdict, conf):
        s = stats.setdefault(key, {"n": 0, "맞음": 0, "틀림": 0, "판단불가": 0, "brier_sum": 0.0, "brier_n": 0})
        s["n"] += 1
        s[verdict] += 1
        if verdict in ("맞음", "틀림") and isinstance(conf, (int, float)):
            s["brier_sum"] += (conf - (1.0 if verdict == "맞음" else 0.0)) ** 2
            s["brier_n"] += 1

    advice_side = {"권고를 따름": 0, "권고를 따름·맞음": 0, "권고를 거스름": 0, "권고를 거스름·맞음": 0}
    for g in rows:
        if g["kind"] != "grade" or g.get("ref") not in byid:
            continue
        d = byid[g["ref"]]
        conf = d.get("confidence")
        for key in [f"앱:{d.get('app', '?')}", f"판단자:{d.get('by', '?')}", f"종류:{d.get('type', d.get('kind'))}"]:
            bump(key, g["verdict"], conf)
        for a in d.get("answers", []):
            side = "권고를 거스름" if a.get("verdict") == "거절" else "권고를 따름"
            if g["verdict"] in ("맞음", "틀림"):
                advice_side[side] += 1
                if g["verdict"] == "맞음":
                    advice_side[side + "·맞음"] += 1
    for s in stats.values():
        s["적중률"] = round(s["맞음"] / (s["맞음"] + s["틀림"]), 3) if s["맞음"] + s["틀림"] else None
        s["브라이어"] = round(s["brier_sum"] / s["brier_n"], 3) if s["brier_n"] else None
        del s["brier_sum"], s["brier_n"]
    out = {"_설명": "판단자·앱·종류별 성적(채점 줄 기준). 브라이어는 낮을수록 좋다(자신감과 결과가 맞음). 표본 30건 미만은 참고만.",
           "made": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
           "counts": {k: sum(1 for r in rows if r["kind"] == k) for k in sorted(KINDS)},
           "stats": dict(sorted(stats.items())), "advice": advice_side}
    with open(os.path.join(DIR, "scoreboard.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return out


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd in ("check", "all"):
        base = a[a.index("--base") + 1] if "--base" in a else None
        errs = check(base)
        for e in errs:
            print("✗", e)
        print(f"검사: 문제 {len(errs)}건")
        if cmd == "check":
            sys.exit(1 if errs else 0)
        if errs:
            due(); board()
            sys.exit(1)
    if cmd == "add":
        add(a[1])
    if cmd in ("due", "all"):
        o = due()
        print(f"채점 대기 {len(o['to_grade'])} · 답 늦은 권고 {len(o['unanswered_advice'])}")
    if cmd in ("board", "all"):
        o = board()
        print(f"성적표: {o['counts']}")


if __name__ == "__main__":
    main()
