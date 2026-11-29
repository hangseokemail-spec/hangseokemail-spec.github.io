#!/usr/bin/env python3
"""사요? 마요? 다시 판정·처음 판정 묶음 — 주문 O-picker-자료없는판정(2026-11-29, 지휘 본부 바로 실행).

자료(TOP100 상세·석스 페이퍼)를 못 읽은 채 나간 판정을 고친 코드(커밋 60a63cf, sayo_api.py source_gap)로 다시 판정하고,
상위 100인데 판정이 없는 종목을 처음 판정한다. 하루 비용 상한을 넘기 전에 멈추고 나머지는 미룬다.

  cd chart/tools && python3 ../../core/runner/picker/sayo_redo.py --cap 26.9 --redo V,AMAT,… --seed APH,KLAC,… --fixed "2026-11-29 13:04"

- 서버 작업 chart-api-sayo-redo(깨우기 core/runner/kick/chart-api-sayo-redo.txt로만)가 부른다. 종목마다 `sayo_api.py list <종목> 1`
  (판정 → api_commit.py로 바로 올림, 다른 실행이 이미 했으면 건너뜀).
- --cap: 오늘(KST) chart/db/api/runs 사용액 합계 상한(달러). 다음 종목 예상액을 더해 넘으면 그 종목부터 미룸.
  --cap-day YYYY-MM-DD를 함께 주면 --cap은 그날만이고, 다른 날에는 --cap-else(기본 15달러 — 11/29 지휘 본부 하루 상한)를 쓴다
  (O-picker-상한, 선생님 11/29 13:19 "올려" — 그날만 75달러, 다음 날부터 원래 상한). 월 한도 100달러(budget_ok)는 sayo_api.py가 그대로 본다.
- --redo 종목은 판정 기록 맨 위 made가 --fixed 이후면(이미 고친 코드로 다시 판정됨) 건너뜀. --seed 종목은 판정 파일이 있으면 건너뜀.
- '미룸'(자료를 못 읽어 판정하지 않음)이 나오면 끝에 5분 쉬고 한 번 더 돌린다.
- 화~토 04:20~08:45 KST(아침 발행 창)에는 새 종목을 시작하지 않는다.
- 결과는 chart/db/api/sayo_redo.json(작업 finally의 api_commit.py가 올림).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, time

KST = dt.timezone(dt.timedelta(hours=9))
EST = {"넷": 1.5, "하나": 0.6, "seed": 1.5}   # 바로 부르기 한 종목 예상(달러) — 11/29 실제(하나+검토 약 0.6)에 맞춰 넉넉히


def now():
    return dt.datetime.now(KST)


def spent_today():
    d = now()
    tot = 0.0
    for p in glob.glob(os.path.join("..", "db", "api", "runs", d.strftime("%Y-%m"), d.strftime("%d") + "*.json")):
        m = re.search(r"-(\d+\.\d+)\.json$", p)
        if m:
            tot += float(m.group(1))
    return round(tot, 3)


def morning_hold():
    n = now()
    return n.isoweekday() in (2, 3, 4, 5, 6) and "04:20" <= n.strftime("%H:%M") < "08:45"


def made_of(tk):
    p = os.path.join("..", "data", "sayo", f"{tk}.json")
    if not os.path.exists(p):
        return None
    try:
        return ((json.load(open(p, encoding="utf-8")).get("history") or [{}])[0]).get("made", "") or ""
    except Exception:
        return ""


def level_of(tk):
    try:
        return ((json.load(open(os.path.join("..", "data", "sayo", "flags.json"), encoding="utf-8")).get("list") or {}).get(tk) or {}).get("level") or "하나"
    except Exception:
        return "하나"


def pull():
    subprocess.run(["git", "pull", "-q", "--rebase", "--autostash", "origin", "main"], cwd=os.path.join("..", ".."), check=False, timeout=120)


def run_one(tk):
    r = subprocess.run([sys.executable, "sayo_api.py", "list", tk, "1"], capture_output=True, text=True, timeout=3600)
    out = (r.stdout or "") + (r.stderr or "")
    print(out[-1500:], flush=True)
    if "미룸" in out:
        return "미룸"
    if "건너뜀" in out:
        return "건너뜀"
    return "완료" if r.returncode == 0 and "완료" in out else "실패"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=float, required=True)
    ap.add_argument("--redo", default="")
    ap.add_argument("--seed", default="")
    ap.add_argument("--fixed", default="2026-11-29 13:04")
    ap.add_argument("--cap-day", default="")
    ap.add_argument("--cap-else", type=float, default=15.0)
    A = ap.parse_args()
    if A.cap_day and now().strftime("%Y-%m-%d") != A.cap_day:
        print(f"상한 {A.cap}달러는 {A.cap_day} 하루만 — 오늘은 {A.cap_else}달러", flush=True)
        A.cap = A.cap_else
    redo = [t.strip().upper() for t in A.redo.split(",") if t.strip()]
    seed = [t.strip().upper() for t in A.seed.split(",") if t.strip()]
    res = {"order": "O-picker-자료없는판정", "started": now().strftime("%Y-%m-%d %H:%M KST"), "cap_usd_today": A.cap,
           "spent_at_start": spent_today(), "done": [], "skipped": [], "held": [], "failed": [], "later": []}
    queue = [(t, "redo") for t in redo] + [(t, "seed") for t in seed]
    retry = []

    def go(items, final=False):
        for i, (tk, kind) in enumerate(items):
            pull()
            if morning_hold():
                res["later"] += [f"{t}(아침 창)" for t, _ in items[i:]]
                return
            m = made_of(tk)
            if kind == "redo" and m and m >= A.fixed:
                res["skipped"].append(f"{tk}(이미 다시 판정 {m})"); continue
            if kind == "seed" and m is not None:
                res["skipped"].append(f"{tk}(이미 판정 있음)"); continue
            est = EST["seed"] if kind == "seed" else EST.get(level_of(tk), 0.6)
            s = spent_today()
            if s + est > A.cap:
                res["later"] += [t for t, _ in items[i:]]
                print(f"오늘 사용 ${s:.2f} + {tk} 예상 ${est:.2f} > 상한 ${A.cap:.2f} — {tk}부터 미룸", flush=True)
                return
            print(f"── {tk}({'다시' if kind == 'redo' else '처음'} 판정) 오늘 사용 ${s:.2f}", flush=True)
            r = run_one(tk)
            if r == "완료": res["done"].append(f"{tk}({'다시' if kind == 'redo' else '처음'})")
            elif r == "건너뜀": res["skipped"].append(f"{tk}(다른 실행이 함)")
            elif r == "미룸" and not final: retry.append((tk, kind))
            elif r == "미룸": res["held"].append(tk)
            else: res["failed"].append(tk)

    go(queue)
    if retry:
        print(f"미룸 {len(retry)}종목 — 5분 뒤 한 번 더", flush=True)
        time.sleep(300)
        go(retry, final=True)
    res.update(ended=now().strftime("%Y-%m-%d %H:%M KST"), spent_at_end=spent_today())
    json.dump(res, open(os.path.join("..", "db", "api", "sayo_redo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
