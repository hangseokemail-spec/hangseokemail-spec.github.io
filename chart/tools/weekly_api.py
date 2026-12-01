"""주간 판정자 A·B·C·D를 Claude API로(선생님 지시 2026-11-27 "예약 작업 옮기는 것도 하고"). 절차는 WEEKLY.md와 같다.
코드 단계(weekly.py prep)는 GitHub Actions가 먼저 돌리고, 여기서는 2~4단계(판정·집계·D·보고서)만 한다.
담당별 모델은 화면 설정 창(chart/db/api/config.json — week_a·week_b·week_c·week_d), 기본은 지금과 같다(A·B·C 오퍼스, D 페이블).

  python3 weekly_api.py claim                 시작 표시(예약과 겹치지 않게 — WEEKLY.md 맨 위가 이것을 본다)
  python3 weekly_api.py run <작업 폴더>        판정 → aggregate → D(최대 12종목) → aggregate → report
"""
import os, sys, re, json, glob, subprocess, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import claude_api as C

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
KST = C.KST
STATUS = os.path.join(ROOT, "db", "api", "weekly.json")
J = open(os.path.join(ROOT, "prompts", "judges.md"), encoding="utf-8").read()
COMMON = J.split("```")[1].strip()
ROLE = {x: re.search(rf"^- \*\*{x} ·.*$", J, re.M).group(0) for x in "ABCD"}
TAIL = J.strip().splitlines()[-1]
API_NOTE = ("[API로 부를 때의 약속] 이 호출에는 파일 도구가 없다. 위 지시의 '{작업 폴더}의 파일을 Read로 읽는다'는 '아래에 붙인 자료를 읽는다'로, "
            "'Write로 저장하고 저장 완료만 답한다'는 '그 JSON 배열 하나만 답으로 낸다(앞뒤 설명·코드 울타리 없이)'로 바꿔 읽는다. 모든 글은 한국어로만.")
REQ = ("t", "verdict", "confidence", "headline", "plan", "levels", "summary")


def now():
    return dt.datetime.now(KST)


def status(**kw):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    s = json.load(open(STATUS)) if os.path.exists(STATUS) else {}
    s.update(kw, at=now().strftime("%Y-%m-%d %H:%M KST"))
    json.dump(s, open(STATUS, "w"), ensure_ascii=False, indent=1)


def system(x):
    return [COMMON.replace("{X}", x).replace("판정자 {X}", f"판정자 {x}"), API_NOTE]


def data_text(work, k=None, tickers=None):
    mk = open(os.path.join(work, "market.json"), encoding="utf-8").read()
    if k is not None:
        b = open(os.path.join(work, f"batch_{k}.json"), encoding="utf-8").read()
    else:
        rows = []
        for p in sorted(glob.glob(os.path.join(work, "batch_*.json"))):
            rows += [x for x in json.load(open(p)) if x.get("t") in tickers]
        b = json.dumps(rows, ensure_ascii=False)
    return f"market.json(시장 공통):\n{mk}\n\n자료 묶음(종목별):\n{b}"


def data_blocks(work, k=None, tickers=None, cache_rest=False):
    """data_text와 같은 글을 [시장 공통, 종목별] 두 블록으로(12/1 지휘 본부 결정 ⑥ — 공통 블록 캐시).
    이으면 data_text와 글자 하나까지 같고, 시장 공통 앞부분에 캐시 표시를 붙여 묶음이 바뀌어도(다음 묶음·D) 같은 모델은 1/10 값으로 읽는다."""
    t = data_text(work, k, tickers)
    i = t.index("자료 묶음(종목별):\n")
    return [(t[:i], True), (t[i:], cache_rest)]


def check(arr, want):
    if not isinstance(arr, list): return list(want)
    got = {x.get("t"): x for x in arr if isinstance(x, dict)}
    return [t for t in want if t not in got or any(k not in got[t] for k in REQ)]


def run(work):
    cfg = C.config()
    if not cfg.get("auto_weekly", True):
        print("설정에서 API 주간 판정이 꺼져 있음 — 예약(Claude)이 한다"); return
    mk = json.load(open(os.path.join(work, "market.json")))
    asof = mk.get("asof")
    jp = os.path.join(ROOT, "db", "judgments", f"{asof}.json")
    lst = json.load(open(os.path.join(work, "list.json")))
    if os.path.exists(jp) and len(json.load(open(jp))["rows"]) >= 0.9 * len(lst["tickers"]):
        status(status="done", basis_date=asof, note="이미 이 기준일 판정이 있음(휴장 주간이거나 예약이 먼저 함)")
        print(f"기준일 {asof} 판정이 이미 있어 끝(휴장 주간이거나 예약이 먼저 함)"); return
    ks = sorted(int(re.search(r"batch_(\d+)", p).group(1)) for p in glob.glob(os.path.join(work, "batch_*.json")))
    use_batch = bool(cfg.get("batch_scheduled"))
    ok, why = C.budget_ok(len(ks) * 2.2 * (0.5 if use_batch else 1))
    if not ok:
        status(status="skipped", basis_date=asof, note=why); print("월 한도로 건너뜀 —", why); return
    status(status="running", basis_date=asof)
    meter = C.Meter("weekly", asof or "")
    M = cfg["models"]
    try:
        # 2. 판정자 A·B·C — 같은 묶음을 앞에 두고(캐시) 역할 지시는 뒤에
        reqs = []
        for k in ks:
            for x in "ABC":
                reqs.append((f"{x}_{k}", f"판정자 {x} 묶음 {k}", M[f"week_{x.lower()}"], [COMMON.replace("{X}", "A·B·C 중 하나"), API_NOTE],
                             [*data_blocks(work, k, cache_rest=True), f"너는 판정자 {x}다. 역할:\n{ROLE[x]}\n\n{TAIL}\n\n묶음의 모든 종목({len(json.load(open(os.path.join(work, f'batch_{k}.json'))))}개)을 빠짐없이 판정한 JSON 배열 하나."], 48000))
        texts = C.batch(meter, reqs) if use_batch else {}
        def go(r): return r[0], C.call(meter, r[1], r[2], r[3], r[4], r[5])
        todo = [r for r in reqs if not texts.get(r[0])]
        first = [r for r in todo if r[0].startswith("A_")]; rest = [r for r in todo if r not in first]
        with ThreadPoolExecutor(3) as ex:
            for cid, t in ex.map(go, first): texts[cid] = t
        with ThreadPoolExecutor(6) as ex:
            for cid, t in ex.map(go, rest): texts[cid] = t
        for r in reqs:
            cid = r[0]; k = int(cid.split("_")[1]); x = cid[0]
            want = [p["t"] for p in json.load(open(os.path.join(work, f"batch_{k}.json")))]
            try: arr = C.parse_json(texts[cid])
            except Exception as e: print(f"{cid}: JSON 읽기 실패 {e}"); arr = []
            miss = check(arr, want)
            if miss:   # 빠진 종목·형식 오류만 그 판정자에게 다시
                print(f"{cid}: 빠졌거나 형식이 틀린 {len(miss)}종목 다시 — {' '.join(miss[:12])}")
                t2 = C.call(meter, f"판정자 {x} 묶음 {k} 보충", r[2], r[3],
                            [*data_blocks(work, None, set(miss)), f"너는 판정자 {x}다. 역할:\n{ROLE[x]}\n\n{TAIL}\n\n이 {len(miss)}종목을 판정한 JSON 배열 하나."], 32000)
                try: add = C.parse_json(t2)
                except Exception: add = []
                arr = [a for a in (arr if isinstance(arr, list) else []) if a.get("t") not in miss] + [a for a in add if isinstance(a, dict)]
            json.dump(arr, open(os.path.join(work, f"{cid}.json"), "w"), ensure_ascii=False, indent=1)
        # 3. 집계 → D(요청 종목 먼저, 차이 큰 순, 최대 12종목, 한 번에 4종목)
        date = now().strftime("%Y-%m-%d")
        agg = lambda: subprocess.run([sys.executable, "aggregate.py", "week", work, date], cwd=HERE, check=True)
        agg()
        need = json.load(open(os.path.join(work, "d_needed.json")))
        pick = [n["t"] for n in need][:12]
        json.dump([n["t"] for n in need][12:], open(os.path.join(work, "skip_d.json"), "w"))
        if pick:
            A = {x: {o["t"]: o for p in glob.glob(os.path.join(work, f"{x}_*.json")) for o in json.load(open(p))} for x in "ABC"}
            dreq = []
            for i in range(0, len(pick), 4):
                g = pick[i:i + 4]
                abc = {t: {x: A[x].get(t) for x in "ABC"} for t in g}
                dreq.append((f"D_{i // 4 + 1}", f"의견 종합 {i // 4 + 1}", M["week_d"], system("D"),
                             [*data_blocks(work, None, set(g)), "판정자 A·B·C의 출력(종목별):\n" + json.dumps(abc, ensure_ascii=False),
                              f"너는 판정자 D(의견 종합)다. 역할:\n{ROLE['D']}\n\n{TAIL}\n\n이 {len(g)}종목({' '.join(g)})을 판정한 JSON 배열 하나."], 24000))
            dt_ = C.batch(meter, dreq) if use_batch else {}
            for r in dreq:
                t = dt_.get(r[0]) or C.call(meter, r[1], r[2], r[3], r[4], r[5])
                try: arr = C.parse_json(t)
                except Exception: arr = []
                json.dump(arr if isinstance(arr, list) else [], open(os.path.join(work, f"{r[0]}.json"), "w"), ensure_ascii=False, indent=1)
        agg()
        left = json.load(open(os.path.join(work, "d_needed.json")))
        if left:   # D 답이 빠진 종목은 D 없이 확정
            json.dump(json.load(open(os.path.join(work, "skip_d.json"))) + [n["t"] for n in left], open(os.path.join(work, "skip_d.json"), "w")); agg()
        subprocess.run([sys.executable, "weekly.py", "report", work], cwd=HERE, check=True)
    except Exception as e:
        status(status="failed", basis_date=asof, note=str(e)[:300], usd=meter.usd); meter.save("주간 실패"); raise
    meter.save(f"주간 A·B·C {len(ks)}묶음 · D {len(pick)}종목" + (" · 배치" if use_batch else ""))
    status(status="done", basis_date=asof, d=len(pick), usd=meter.usd)
    line = f"주간 판정 {asof}: 묶음 {len(ks)} × A·B·C, D {len(pick)}종목, 약 ${meter.usd:.2f}"
    print(line)
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s: open(s, "a").write(f"- {line}\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "claim": status(status="started", basis_date=None)
    elif len(sys.argv) > 2 and sys.argv[1] == "run": run(sys.argv[2])
    else: print(__doc__); sys.exit(1)
