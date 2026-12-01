"""'사요? 마요?'를 Claude API로 판정한다(선생님 지시 2026-11-27 "사요 마요 바로 다시 판정하기.. 각 섹터별로 모델 선택할 수 있게").
절차·판정 팀·검증은 SAYO.md·sayo.py와 똑같다 — 하위 에이전트 대신 API를 부를 뿐이다.
담당별 모델은 화면 설정 창(chart/db/api/config.json), 기본은 지금까지와 같다(담당 셋 오퍼스 · 자산관리사 페이블 · 갱신 담당 오퍼스 · 검토자 페이블).

  python3 sayo_api.py one <티커> [auto|panel4|full|urgent] ["긴급 이유"]   화면 단추(GitHub Actions chart-api가 부름)
        재판정 기본(선생님 결정 11/28): 지금 판정·기록·채점하고 화면 판정은 다음 정시 관문(06:35)에 반영
        urgent: 긴급 심사(코드 1차 + Opus 1명 2차) 통과면 즉시 화면 갱신, 거절이면 이유를 남기고 정시 반영
  python3 sayo_api.py auto [daily|weekend|seed]      자동 갱신 — '항상 최신'(11/29 결정): daily = 50위 안 넷 모두 + 50위 밖 넷은 한 명+검토 임시 갱신 + 한 명 4 ·
                                                     weekend = 주말 네 명 확정 하루 2 + 처음 판정 하루 6 · seed = 상위 100 빈 종목 처음 판정 한꺼번에
  python3 sayo_api.py status                         오늘 자동 갱신 상태 출력(예약 「사요? 마요? 자동 갱신」이 먼저 본다)
"""
import os, sys, re, json, glob, subprocess, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import claude_api as C

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
WORK = "/tmp/sayo"
KST = C.KST
PROMPT = open(os.path.join(ROOT, "prompts", "sayo.md"), encoding="utf-8").read()
API_NOTE = ("[API로 부를 때의 약속] 이 호출에는 파일 도구가 없다. 지시문의 '파일을 Read로 읽는다·파일에 저장한다'는 "
            "'아래에 붙인 자료를 읽는다·답으로 낸다'로 바꿔 읽는다. 답은 지정한 형식의 JSON 하나만 낸다(앞뒤 설명·코드 울타리 없이). "
            "모든 글은 한국어로만 쓴다. 웹 검색은 하지 않는다.")
ROLE_KEY = {"tech": "sayo_tech", "biz": "sayo_biz", "macro": "sayo_macro"}
ROLE_NAME = {"tech": "기술 담당", "biz": "기업 담당", "macro": "시장 담당"}
STATUS = os.path.join(ROOT, "db", "api", "sayo_auto.json")


def today():
    return dt.datetime.now(KST).strftime("%Y-%m-%d")


def model(k):
    return C.config()["models"][k]


def sys_blocks():
    return [PROMPT, API_NOTE]


MACRO_KEY = "매크로(증시 풍향계·현황판)"
# 자산관리사·갱신 담당·검토자·고쳐 쓰기의 답 칸(12/1 지휘 본부 결정 ⑥ — O-hq-12월1일판단). 11/27~12/1 실측: 자산관리사 출력(생각 포함) 정상 최대 17,550
# (51건, 중앙 약 1.2만)·갱신 담당 16,336인데 한도 20,000에서 TSLA 자산관리사 두 번·갱신 담당 한 번이 끊겨 돈만 쓰고 실패했다.
# max_tokens는 '끊는 곳'일 뿐 답 길이를 바꾸지 않으므로(쓴 만큼만 냄) 정상 최대의 약 1.8배로 올려 끊김을 없애고, 폭주 상한(자산관리사 한 번 최대 약 1.6달러)은 남긴다.
# 'enabled' 방식으로 바뀔 때의 생각 예산은 예전(20000의 절반) 그대로 1만 — 생각 길이는 늘리지도 줄이지도 않는다.
ANSWER_MAX, ANSWER_THINK = 32000, 10000


def pk_blocks(tk, cache):
    """자료 묶음을 [공통 앞부분, 종목 뒷부분] 두 블록으로(12/1 지휘 본부 결정 ⑥ — 공통 블록 캐시).
    묶음 JSON의 칸 순서만 바꿔 '매크로' 칸(모든 종목에 똑같음, 묶음의 약 1/4)을 맨 앞에 두고 그 앞부분에 캐시 표시를 붙인다 —
    두 블록을 이으면 같은 packet.json 내용 그대로(칸 순서만 다름)라 모델이 받는 자료는 같고, 같은 모델의 다음 종목부터 앞부분을 1/10 값으로 읽는다."""
    raw = open(os.path.join(WORK, tk, "packet.json"), encoding="utf-8").read()
    try:
        pk = json.loads(raw)
    except Exception:
        return [("자료 묶음(packet.json):\n" + raw, cache)]
    if not isinstance(pk, dict) or MACRO_KEY not in pk:
        return [("자료 묶음(packet.json):\n" + raw, cache)]
    full = json.dumps({MACRO_KEY: pk[MACRO_KEY], **{k: v for k, v in pk.items() if k != MACRO_KEY}}, ensure_ascii=False, indent=1)
    head = json.dumps({MACRO_KEY: pk[MACRO_KEY]}, ensure_ascii=False, indent=1)[:-2] + ",\n"
    if len(pk) < 2 or not full.startswith(head):
        return [("자료 묶음(packet.json):\n" + raw, cache)]
    return [("자료 묶음(packet.json):\n" + head, True), (full[len(head):], cache)]


# ───────────────────────── 요청 만들기 ─────────────────────────
def req_role(tk, role, cache=True):
    return (f"{tk}:{role}", f"{tk} {ROLE_NAME[role]}", model(ROLE_KEY[role]), sys_blocks(),
            [*pk_blocks(tk, cache), f"너는 '{ROLE_NAME[role]}'이다. 지시문의 '공통'(점검 항목·갱신 판정 포함)과 '{ROLE_NAME[role]}' 부분을 그대로 따른다. "
             "다른 담당의 답은 보지 않고 혼자 판단한다. 답은 '담당 셋의 답 형식' JSON 하나."], 16000)


def req_final(tk, ops):
    o = "\n".join(f"{ROLE_NAME[k]}의 답(opinion_{k}.json):\n{json.dumps(ops[k], ensure_ascii=False)}" for k in ("tech", "biz", "macro") if k in ops)
    extra = "손절 폭: 평균 단가에서 손절까지 −15%를 넘기지 않는다(넘으면 2차 매수를 빼거나 차수마다 손절)."
    return (f"{tk}:final", f"{tk} 자산관리사", model("sayo_final"), sys_blocks(),
            [*pk_blocks(tk, False), o, f"너는 '자산관리사'다. 지시문의 '공통'과 '자산관리사' 부분을 그대로 따른다. {extra} 답은 '최종 답 형식' JSON 하나."], ANSWER_MAX, ANSWER_THINK)


def req_update(tk):
    return (f"{tk}:update", f"{tk} 갱신 담당", model("sayo_update"), sys_blocks(),
            [*pk_blocks(tk, False), "너는 '갱신 담당'(한 명)이다. 지시문의 '공통'과 '갱신 담당' 부분을 그대로 따른다. 답은 '최종 답 형식' JSON에 views를 더한 것 하나."], ANSWER_MAX, ANSWER_THINK)


def req_review(tk, F):
    return (f"{tk}:review", f"{tk} 검토자", model("sayo_review"), sys_blocks(),
            [*pk_blocks(tk, False), "갱신 담당의 답(final.json):\n" + json.dumps(F, ensure_ascii=False),
             "너는 '검토자'다. 지시문의 '공통'과 '검토자' 부분을 그대로 따른다. 답은 JSON 하나: "
             '{"final": 고친 최종본(views 포함, 최종 답 형식), "review": {"changed": [...], "kept": "..."}}'], ANSWER_MAX, ANSWER_THINK)


def req_fix(tk, who_key, label, F, problems):
    return (f"{tk}:fix", f"{tk} {label} 고쳐 쓰기", model(who_key), sys_blocks(),
            [*pk_blocks(tk, False), "네가 낸 답(final.json):\n" + json.dumps(F, ensure_ascii=False),
             "코드 검증에서 걸린 것:\n- " + "\n- ".join(problems) +
             f"\n\n너는 '{label}'다. 위 문제만 고쳐 같은 형식의 전체 JSON 하나를 다시 낸다(판단 내용은 문제와 관계없으면 그대로)."], ANSWER_MAX, ANSWER_THINK)


# ───────────────────────── 실행 ─────────────────────────
def run_reqs(meter, reqs, use_batch=False):
    """요청들을 부르고 {id: JSON}을 돌려준다. 같은 종목의 첫 요청을 먼저 보내 캐시를 만든 뒤 나머지를 동시에(바로 부르기)."""
    out = {}
    if not reqs: return out
    texts = {}
    if use_batch:
        texts = C.batch(meter, reqs)
    todo = [r for r in reqs if not texts.get(r[0])]
    if todo:
        first, seen = [], set()
        for r in todo:
            t = r[0].split(":")[0]
            if t not in seen: first.append(r); seen.add(t)
        rest = [r for r in todo if r not in first]
        def go(r):
            return r[0], C.call(meter, r[1], r[2], r[3], r[4], r[5], think_budget=r[6] if len(r) > 6 else None)
        with ThreadPoolExecutor(4) as ex:
            for cid, t in ex.map(go, first): texts[cid] = t
            for cid, t in ex.map(go, rest): texts[cid] = t
    for cid, t in texts.items():
        try:
            out[cid] = C.parse_json(t)
        except Exception as e:
            # 12/1 08:45 자동 갱신: TSLA 자산관리사 답이 길이 한도(20000)에서 두 번 끊겨 여기서 예외가 나며 다른 다섯 종목 판정(약 7달러)까지 함께 버려졌다
            # → 다시 부를 때는 길이 한도를 늘리고, 그래도 안 되면 그 요청만 빼고 돌려준다(그 종목만 실패, O-hq-시세판정점검).
            print(f"  {cid}: JSON 읽기 실패({e}) — 길이 한도를 늘려 한 번 더 부름")
            r = next(x for x in reqs if x[0] == cid)
            try:
                out[cid] = C.parse_json(C.call(meter, r[1] + "(다시)", r[2], r[3], r[4] + ["앞선 답이 JSON 형식이 아니었다(길이에서 끊겼을 수 있음). 생각은 짧게, 이번에는 JSON 하나만."],
                                               max(r[5], min(int(r[5] * 1.6), ANSWER_MAX)), think_budget=r[6] if len(r) > 6 else None))
            except Exception as e2:
                print(f"  {cid}: 다시 불러도 JSON을 못 읽음({e2}) — 이 요청만 빼고 계속")
    return out


def save(tk, name, obj):
    json.dump(obj, open(os.path.join(WORK, tk, name), "w"), ensure_ascii=False, indent=1)


def sayo(*args):
    r = subprocess.run([sys.executable, os.path.join(HERE, "sayo.py"), *args], capture_output=True, text=True, cwd=HERE)
    print(r.stdout.strip()); r.stderr.strip() and print(r.stderr.strip()[-1500:])
    return r.returncode, r.stdout


def team_of(tk):
    return (json.load(open(os.path.join(WORK, tk, "packet.json"))).get("판정 팀") or {}).get("team", "넷")


def writer_of(team):
    return {"넷": ("sayo_final", "자산관리사"), "하나": ("sayo_update", "갱신 담당"), "하나+검토": ("sayo_review", "검토자")}[team]


def stage1(tk):
    t = team_of(tk)
    if t == "넷": return [req_role(tk, k) for k in ("tech", "biz", "macro")]
    return [req_update(tk)]


def after1(tk, res):
    """1단계 답을 파일로 남기고 2단계 요청(자산관리사·검토자)을 돌려준다."""
    t = team_of(tk)
    if t == "넷":
        ops = {k: res[f"{tk}:{k}"] for k in ("tech", "biz", "macro")}
        for k, o in ops.items(): save(tk, f"opinion_{k}.json", o)
        return [req_final(tk, ops)]
    save(tk, "final.json", res[f"{tk}:update"])
    return [req_review(tk, res[f"{tk}:update"])] if t == "하나+검토" else []


def after2(tk, res):
    t = team_of(tk)
    if t == "넷": save(tk, "final.json", res[f"{tk}:final"])
    elif t == "하나+검토":
        R = res[f"{tk}:review"]
        save(tk, "final.json", R.get("final") or R); save(tk, "review.json", R.get("review") or {})


def finish(meter, tk, use_batch=False, depth=0):
    """sayo.py write → 형식 오류면 고쳐 쓰기, 올림이면 네 명, 손절 폭 주의면 한 번 다시 짜기."""
    fixed = redone = False
    while True:
        code, out = sayo("write", tk, WORK)
        if code == 0:
            m = re.search(r"평균 단가에서 손절까지 ([−-]?\d+(?:\.\d+)?)%", out)
            if m and float(m.group(1).replace("−", "-")) < -15 and not redone:   # SAYO.md 4-1: −15%보다 넓으면 한 번 다시 짜게
                redone = True
                F = json.load(open(os.path.join(WORK, tk, "final.json")))
                k, lab = writer_of(team_of(tk))
                save(tk, "final.json", run_reqs(meter, [req_fix(tk, k, lab, F, [f"평균 단가에서 손절까지 {m.group(1)}%",
                     "손절 폭 규칙(평균 단가에서 −15%를 넘지 않기 — 넘으면 2차 매수를 빼거나 차수마다 손절)대로 계획을 다시 짠다"])])[f"{tk}:fix"])
                continue
            return True, out
        if code == 2:
            errs = [l.strip(" -") for l in out.splitlines() if l.startswith(" -")]
            F = json.load(open(os.path.join(WORK, tk, "final.json")))
            k, lab = writer_of(team_of(tk))
            if not fixed:
                fixed = True
                save(tk, "final.json", run_reqs(meter, [req_fix(tk, k, lab, F, errs)])[f"{tk}:fix"]); continue
            code, out = sayo("write", tk, WORK, "--force")   # 두 번째도 형식 오류면 그대로 기록(주의에 남음)
            return code == 0, out
        if code == 3 and depth == 0:
            sayo("escalate", tk, WORK)
            print(f"{tk}: 네 명으로 올려 다시 판정")
            r1 = run_reqs(meter, stage1(tk), False)
            after2(tk, run_reqs(meter, after1(tk, r1), False))
            return finish(meter, tk, False, depth + 1)
        return False, out


RUN_START = dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")


def done_elsewhere(tk):
    """다른 실행(아침 자동 갱신·화면 단추)이 이 실행이 시작된 뒤 이미 이 종목을 다시 판정해 올렸으면 True — 같은 종목을 두 번 판정하지 않게(2026-11-28 겹침 사고 뒤)."""
    try:
        subprocess.run(["git", "fetch", "-q", "origin", "main"], cwd=ROOT, check=True, timeout=60)
        r = subprocess.run(["git", "show", f"origin/main:chart/data/sayo/{tk}.json"], cwd=ROOT, capture_output=True, text=True, timeout=30)
        if r.returncode: return False
        made = (json.loads(r.stdout).get("history") or [{}])[0].get("made", "")
        return made >= RUN_START
    except Exception:
        return False


def source_gap(tk, pk):
    """기업 보고서·신문을 못 읽은 채 판정하지 않게(2026-11-29: 깃허브 주소가 닫힌 뒤 11/28~29 판정 여럿이 기업 상세·신문 없이 나가고,
    빈 기록 때문에 같은 종목이 하루 몇 번씩 다시 판정됨). 문제가 있으면 이유 글, 없으면 빈 글."""
    import importlib
    if HERE not in sys.path: sys.path.insert(0, HERE)
    S = importlib.import_module("sayo")
    reps = S.web("/top100/data/reports.json")
    if reps is None: return "TOP100 보고서 목록을 못 읽음"
    if S.web("/news/data/index.json") is None: return "석스 페이퍼 목록을 못 읽음"
    det = (pk.get("기업 분석(미국 초거대 기업 TOP100)") or {}).get("상세 분석")
    if tk in reps and isinstance(det, str) and det.startswith("없음"): return "TOP100 상세 보고서를 못 읽음"
    return ""


def price_gap(pk):
    """가격 신선도 검사(12/1 장중 판 사고, O-hq-시세판정점검): 종목 분석 기준일이 마지막으로 끝난 미국 거래일(마감 + 15분, 반일장 반영)과
    다르면(앞서면 묵음, 뒤면 장중 값) 이유 글, 같으면 빈 글. 처음 판정·갱신 묶음 모두 '기술적 분석(Seok's Chart)'.기준일을 본다."""
    if HERE not in sys.path: sys.path.insert(0, HERE)
    import us_session
    T = pk.get("기술적 분석(Seok's Chart)")
    if not isinstance(T, dict) or not T.get("기준일"): return ""
    want = us_session.last_session()
    a = str(T["기준일"])[:10]
    if a < want.isoformat():
        return f"가격 기준일 {a} < 마지막으로 끝난 미국 거래일 {want}"
    if a > want.isoformat():   # 아직 안 끝난 날이 기준일 = 장중 값이 종가로 들어간 판
        return f"가격 기준일 {a}이 아직 끝나지 않은 날(마지막으로 끝난 미국 거래일 {want}) — 장중 값"
    return ""


def prep(tk, mode, deliver=None, reason=None, extra=()):
    flag = {"full": ["--full"], "panel4": ["--panel4"]}.get(mode, []) + list(extra)
    flag += ([f"--deliver={deliver}"] if deliver else []) + ([f"--reason={reason}"] if reason else [])
    code, out = sayo("prep", tk, WORK, *flag)
    if code != 0 or not os.path.exists(os.path.join(WORK, tk, "packet.json")):
        raise SystemExit(f"{tk}: 자료 묶음을 만들지 못함")
    pk = json.load(open(os.path.join(WORK, tk, "packet.json")))
    blind = source_gap(tk, pk)
    if blind: raise SystemExit(f"{tk}: {blind} — 자료 없이 판정하지 않고 미룸(다음 실행 때 다시)")
    stale = price_gap(pk)
    if stale: raise SystemExit(f"{tk}: {stale} — 묵은 가격으로 판정하지 않고 미룸(다음 실행 때 다시)")
    if not isinstance(pk.get("기술적 분석(Seok's Chart)"), dict) and pk.get("mode") != "갱신":
        raise SystemExit(f"{tk}: 이 앱의 차트 분석 자료가 없어요(먼저 분석 대상에 넣어야 함)")
    return pk


EST = {"넷": 1.5, "하나": 0.2, "하나+검토": 0.4, "긴급 심사": 0.15}   # 한 종목 예상 달러(바로 부르기, 배치는 절반) — 11월 실제 호출 91회 평균으로 맞춤(11/29)


def urgent_screen(meter, tk, reason):
    """긴급 재판정 심사(REMODEL 7절): 코드 1차 → Opus 1명 2차. 돌려주는 값: '긴급'(즉시 가동) 또는 '정시'(거절)."""
    code, _ = sayo("urgent-check", tk, reason, WORK)
    if code == 6: raise SystemExit("긴급 재판정에는 이유 한 줄이 필요해요")
    if code != 0: return "정시"          # 4 사건 없음 · 5 오늘 이미 씀 → 거절, 정시 반영
    U = json.load(open(os.path.join(WORK, tk, "urgent.json")))
    if not U.get("original", {}).get("made"): return "긴급"
    hp = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
    H = (json.load(open(hp)).get("history") or [{}])[0]
    orig = {k: H.get(k) for k in ("date", "verdict", "confidence", "headline", "why", "risks", "flip", "price")}
    txt = C.call(meter, f"{tk} 긴급 심사", model("sayo_urgent"), [API_NOTE,
            "너는 사요? 마요? 긴급 재판정 심사자다. 원판정을 지금 당장 뒤집거나 등급을 바꿀 만한 '새 근거'가 원판정 뒤에 생겼는지만 가린다. "
            "원판정이 이미 알고 반영한 일, 가격이 판정표 안에서 움직인 것, 막연한 걱정은 새 근거가 아니다. 판정 자체는 하지 않는다."],
           [f"원판정:\n{json.dumps(orig, ensure_ascii=False)}\n\n요청 이유: {reason}\n\n코드가 찾은 사건(원판정 뒤):\n- " + "\n- ".join(U["code"]["events"]),
            '답은 JSON 하나: {"pass": true 또는 false, "why": "한두 문장 이유"}'], 3000)
    try:
        J = C.parse_json(txt)
    except Exception:
        J = {"pass": False, "why": "심사 답을 읽지 못해 거절(정시 반영)"}
    ok = bool(J.get("pass"))
    sayo("urgent-judge", tk, "pass" if ok else "reject", (J.get("why") or "")[:300], WORK)
    return "긴급" if ok else "정시"


def one(tk, mode="auto", reason=""):
    tk = tk.upper().replace(".", "-")
    # 12/02 선생님: 처음 판정은 시총 상위 100 안 종목만(그 밖은 화면에서도 단추를 없앰). 이미 판정한 종목의 재판정·긴급은 그대로.
    top, have = scope()
    if tk not in top and tk not in have:
        raise SystemExit(f"{tk}: 시총 상위 100 밖이라 처음 판정을 하지 않음")
    meter = C.Meter("sayo", tk)
    deliver = "정시"   # 재판정 기본(처음 판정이면 sayo.py prep이 즉시로 바꿈)
    if mode == "urgent":
        ok, why = C.budget_ok(EST["긴급 심사"])
        if not ok: raise SystemExit("월 한도: " + why)
        deliver = urgent_screen(meter, tk, reason)
        print(f"{tk}: 긴급 심사 → {'즉시 가동' if deliver == '긴급' else '거절 — 정시 반영'}")
        mode = "auto"
    pk = prep(tk, mode, deliver, reason if deliver == "긴급" else None)
    team = pk["판정 팀"]["team"]
    ok, why = C.budget_ok(EST.get(team, 1.6))
    if not ok: raise SystemExit("월 한도: " + why)
    print(f"{tk}: 판정 팀 {team} · 반영 {pk['반영']['how']} — {'; '.join(pk['판정 팀']['reasons'])}")
    try:
        r1 = run_reqs(meter, stage1(tk))
        after2(tk, run_reqs(meter, after1(tk, r1)))
        ok, out = finish(meter, tk)
    finally:
        meter.save(f"{team} · {mode}")
    summary(tk, ok, meter)
    if not ok: raise SystemExit(f"{tk}: 기록 실패")


def summary(tk, ok, meter):
    p = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
    pp = os.path.join(ROOT, "data", "sayo", "pending", f"{tk}.json")
    H = (json.load(open(p)).get("history") or [{}])[0] if os.path.exists(p) else {}
    if os.path.exists(pp):   # 정시 반영 대기 중인 재판정이면 그것을 보여 준다
        Hp = json.load(open(pp)).get("rec") or {}
        if (Hp.get("made") or "") > (H.get("made") or ""): H = Hp
    line = f"{tk} {'기록됨' if ok else '실패'} · {H.get('verdict', '–')}({H.get('team', '–')}) · {H.get('headline', '')} · 약 ${meter.usd:.2f}"
    print(line)
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s: open(s, "a").write(f"- {line}\n")
    return H


NOW_TOP = 50   # 선생님 결정 11/29: 시총 50위 안은 네 명 사건이 나오는 대로 그날 바로(한도 없음)


def ranks():
    try:
        return {x["t"]: x.get("rk") for x in json.load(open(os.path.join(ROOT, "data", "index.json"))).get("list", [])}
    except Exception:
        return {}


def scope():
    """늘 판정해 두는 범위(11/29 선생님 '100위 안은 항상 판정해 두고 … 항상 최신'): 시총 상위 100 + 이미 판정한 종목(의뢰했던 것)."""
    top = [x["t"] for x in sorted([x for x in json.load(open(os.path.join(ROOT, "data", "index.json"))).get("list", []) if x.get("top")], key=lambda x: x.get("rk") or 999)]
    have = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "data", "sayo", "*.json"))} - {"index", "flags"}
    return top, have


def pick_auto(mode="daily"):
    """SAYO.md 6절 — '항상 최신'(선생님 결정 11/29). 돌려주는 값: ([(종목, 방식)], 미룬 종목, flags 시각, {종목: 예상 팀}).
    방식: auto(코드가 팀을 정함) · light(50위 밖 네 명 조건 → 오늘 한 명 + 검토로 임시 갱신, 주말 확정) · council(주말 네 명 확정) · seed(처음 판정 — 상위 100인데 판정이 없음)
    - daily(화~토 06:35 직후): 50위 안 넷 = 모두 · 50위 밖 넷 = light 모두(바로 최신으로) · 하나(한 명+검토) = 하루 one개
    - weekend(토·일 13:17): 주말 확정(council) 하루 four개 → 처음 판정(seed) 하루 seed개 → 50위 안 넷 남은 것
    - seed: 처음 판정만, 한도 없이(예산 안에서) — 범위에 새로 들어온 종목·빈 종목 한꺼번에 채울 때
    순서 안에서는 priority 높은 순 → 판정이 오래된 순 → since 오래된 순. 오늘 이미 다시 본 종목은 건너뜀."""
    F = json.load(open(os.path.join(ROOT, "data", "sayo", "flags.json")))
    rk = ranks(); top, have = scope()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sayo as S
    due = S.council_due()
    lim = C.config()["daily_limit"]
    L = []
    for tk, f in (F.get("list") or {}).items():
        if not f.get("level") or tk in due: continue
        hp = os.path.join(ROOT, "data", "sayo", f"{tk}.json")
        last = ((json.load(open(hp)).get("history") or [{}])[0] if os.path.exists(hp) else {}).get("date")
        if last == today(): continue
        t50 = (rk.get(tk) or 999) <= NOW_TOP
        L.append((0 if f["level"] == "넷" else 1, 0 if t50 else 1, -(f.get("priority") or 0), f.get("judged") or "9999", f.get("since") or "9999", tk, f["level"], t50))
    L.sort()
    picks, team = [], {}
    def add(tk, how, t):
        if tk not in team: picks.append((tk, how)); team[tk] = t
    seeds = [t for t in top if t not in have]
    if mode in ("daily",):
        for *_, tk, lv, t50 in L:
            if lv == "넷": add(tk, "auto" if t50 else "light", "넷" if t50 else "하나+검토")
        n1 = 0
        for *_, tk, lv, t50 in L:
            if lv != "넷" and n1 < lim.get("one", 4): add(tk, "auto", "하나+검토"); n1 += 1
    elif mode == "weekend":
        for tk in sorted(due, key=lambda k: due[k].get("since") or "")[:lim.get("four", 2)]: add(tk, "council", "넷")
        for tk in seeds[:lim.get("seed", 6)]: add(tk, "seed", "넷")
        for *_, tk, lv, t50 in L:
            if lv == "넷" and t50: add(tk, "auto", "넷")
    elif mode == "seed":
        for tk in seeds: add(tk, "seed", "넷")
    rest = [x[5] for x in L if x[5] not in team] + [t for t in due if t not in team] + [t for t in seeds if t not in team]
    return picks, rest, F.get("updated"), team


def set_status(**kw):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    s = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
    if s.get("date") != today(): s = {"date": today()}
    s.update(kw, at=dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"))
    json.dump(s, open(STATUS, "w"), ensure_ascii=False, indent=1)


def auto(mode="daily"):
    cfg = C.config()
    if not cfg.get("auto_sayo", True):
        print("설정에서 API 자동 갱신이 꺼져 있음 — 예약(Claude)이 한다"); return
    sayo("promote")   # 대기 중인 재판정이 있으면 먼저 화면으로(정시 관문)
    picks, rest, upd, lv = pick_auto(mode)
    how = dict(picks); picks = [t for t, _ in picks]
    if not picks:
        set_status(status="done", tickers=[], note="다시 볼 종목 없음", flags=upd)
        print("사요? 마요? 자동 갱신: 다시 볼 종목 없음"); return
    k = 0.5 if cfg.get("batch_scheduled") else 1
    ok, why = C.budget_ok(sum(EST[lv.get(tk, "넷")] for tk in picks) * k)
    while not ok and picks:   # 월 한도 안에서 우선순위 낮은 것(뒤)부터 다음으로 미룬다
        rest.insert(0, picks.pop())
        ok, why = C.budget_ok(sum(EST[lv.get(tk, "넷")] for tk in picks) * k)
    if not picks:
        set_status(status="skipped", tickers=[], note=why, flags=upd)
        print("월 한도로 건너뜀 —", why); return
    set_status(status="running", tickers=picks, later=rest, flags=upd)
    meter = C.Meter("sayo-auto", "+".join(picks)[:20])
    use_batch = bool(cfg.get("batch_scheduled"))
    done, failed = [], []
    try:
        ready = []
        for tk in picks:
            if done_elsewhere(tk): print(f"{tk}: 다른 실행이 이미 다시 판정함 — 건너뜀"); continue
            ex = {"light": ["--light"], "council": ["--council"]}.get(how.get(tk), [])
            try: prep(tk, "auto", extra=ex); ready.append(tk)
            except SystemExit as e: failed.append(f"{tk}: {e}")
        r1 = run_reqs(meter, [r for tk in ready for r in stage1(tk)], use_batch)
        reqs2, ready2 = [], []
        for tk in ready:   # 한 종목의 1단계 답이 없어도 다른 종목은 계속(12/1)
            try: reqs2 += after1(tk, r1); ready2.append(tk)
            except Exception as e: failed.append(f"{tk}: 1단계 답 없음({e})")
        r2 = run_reqs(meter, reqs2, use_batch)
        for tk in ready2:
            try:
                after2(tk, r2)
                ok, _ = finish(meter, tk)
                H = summary(tk, ok, meter)
                (done if ok else failed).append(f"{tk} {H.get('verdict', '')}({H.get('team', '')})" if ok else f"{tk}: 기록 실패")
            except Exception as e:
                failed.append(f"{tk}: {e}")
    except Exception as e:
        failed.append(f"전체: {e}")
    finally:
        meter.save(f"자동 갱신 {len(done)}종목" + (" · 배치" if use_batch else ""))
    set_status(status="done" if done or not failed else "failed", tickers=picks, done=done, failed=failed, later=rest, usd=meter.usd, flags=upd)
    print("자동 갱신 끝:", "; ".join(done) or "없음", "| 실패:", "; ".join(failed) or "없음", "| 다음 날로:", " ".join(rest) or "없음")
    if failed and not done: raise SystemExit(1)


def rebuild_index():
    """data/sayo/index.json을 종목 파일들로 다시 만든다(동시에 두 판정이 올라와 부딪쳤을 때)."""
    L = []
    for p in glob.glob(os.path.join(ROOT, "data", "sayo", "*.json")):
        if os.path.basename(p) in ("index.json", "flags.json"): continue
        o = json.load(open(p)); h = (o.get("history") or [None])[0]
        if not h: continue
        L.append({"t": o["ticker"], "n": o.get("name"), "date": h["date"], "verdict": h["verdict"], "confidence": h.get("confidence"),
                  "headline": h.get("headline"), "price": h.get("price"), "team": h.get("team"), "valid_until": h.get("valid_until"), "_m": h.get("made", "")})
    L.sort(key=lambda x: x["_m"], reverse=True)
    upd = L[0]["_m"] if L else ""
    for x in L: x.pop("_m")
    json.dump({"list": L, "updated": upd}, open(os.path.join(ROOT, "data", "sayo", "index.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(1)
    if a[0] == "one": one(a[1], a[2] if len(a) > 2 else "auto", a[3] if len(a) > 3 else "")
    elif a[0] == "auto": auto(a[1] if len(a) > 1 else "daily")
    elif a[0] == "list":   # 여러 종목을 묶음(기본 5개)으로 나눠 차례로 — 묶음이 끝날 때마다 올림(선생님 지시 2026-11-28 "20개를 몇 그룹으로 쪼개서 순차적으로")
        tks = [t.strip().upper() for t in a[1].replace(" ", ",").split(",") if t.strip()]
        n = int(a[2]) if len(a) > 2 else 5
        groups = [tks[i:i + n] for i in range(0, len(tks), n)]
        res = []
        for gi, g in enumerate(groups, 1):
            print(f"── 묶음 {gi}/{len(groups)}: {' '.join(g)}")
            for tk in g:
                if done_elsewhere(tk): res.append(f"{tk} 건너뜀(다른 실행이 이미 함)"); print(f"{tk}: 다른 실행이 이미 다시 판정함 — 건너뜀"); continue
                try: one(tk, "auto"); res.append(f"{tk} 완료")
                except BaseException as e: res.append(f"{tk} 실패: {e}"); print(f"{tk} 실패: {e}")
            subprocess.run([sys.executable, "api_commit.py", f"Picker: 사요? 마요? 다시 판정 묶음 {gi}/{len(groups)}({' '.join(g)}) — API", "chart/data/sayo", "chart/db/sayo", "chart/db/watch.json", "chart/db/api"], cwd=HERE)
        print("끝:", "; ".join(res))
        if not any("완료" in r for r in res): sys.exit(1)
    elif a[0] == "claim":   # 시작 표시를 먼저 올려, 같은 날 예약(Claude)이 겹쳐 돌지 않게
        pk_, r, u, _ = pick_auto(a[1] if len(a) > 1 else "daily"); p = [t for t, _ in pk_]
        if C.config().get("auto_sayo", True) and p: set_status(status="running", tickers=p, later=r, flags=u)
        print("다시 볼 종목:", " ".join(f"{t}({h})" for t, h in pk_) or "없음")
    elif a[0] == "status": print(json.dumps(json.load(open(STATUS)) if os.path.exists(STATUS) else {}, ensure_ascii=False))
    elif a[0] == "rebuild-index": rebuild_index()
    else: print(__doc__); sys.exit(1)
