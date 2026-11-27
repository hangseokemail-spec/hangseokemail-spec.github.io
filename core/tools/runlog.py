#!/usr/bin/env python3
"""측정 장부 — 모든 Claude 작업과 외부 API 사용을 한 줄씩 (선생님 지시 2026-11-28 08:46).

  python3 core/tools/runlog.py add <앱> <작업> "<역할|모델|토큰|도구수|밀리초>" ...   # Claude 일꾼(하위 에이전트) 사용량
  python3 core/tools/runlog.py run <앱> <작업> --start HH:MM --end HH:MM [--edition 정식|축소|비상|자동] [--late 분] [--missing 0] [--note ...]
  python3 core/tools/runlog.py api <앱> <서비스> <모델> --in N --out N [--usd 0.0] [--units N] [--note ...]
  python3 core/tools/runlog.py week <시작 YYYY-MM-DD> <끝 YYYY-MM-DD>               # 합계 표(마크다운)

규칙(core/ops/README.md):
- 토큰 숫자는 도구가 알려 준 값만 적는다(하위 에이전트 완료 알림의 subagent_tokens/total_tokens, API 응답의 usage).
  추측해 적지 않는다. 주 세션(진행 담당) 토큰은 재는 길이 없어 `run` 줄로 시간·판 단계만 남긴다.
- 서비스 이름: claude_api · openai · gemini · finviz · higgsfield · claude_sub(구독 일꾼).
- 파일은 추가만 한다. 같은 일을 두 번 적었으면 지우지 말고 --note "정정: …" 줄을 더한다.
"""
import datetime as dt
import json
import os
import sys
from collections import defaultdict

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "ops", "run_log.jsonl")


def now():
    return dt.datetime.now(KST)


def opt(args, name, default=None, cast=str):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return cast(v)
    return default


def write(rows):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"적음 {len(rows)}줄 → core/ops/run_log.jsonl")


def base(kind, app, task):
    t = now()
    return {"kind": kind, "date": t.strftime("%Y-%m-%d"), "at": t.strftime("%H:%M:%S"), "app": app, "task": task}


def cmd_add(a):
    app, task, *items = a
    rows = []
    for it in items:
        p = it.split("|")
        if len(p) < 3 or not p[2].strip().isdigit():
            print(f"건너뜀(토큰 숫자 없음): {it}")
            continue
        r = base("agent", app, task)
        r.update(role=p[0], model=p[1], tokens=int(p[2]),
                 tools=int(p[3]) if len(p) > 3 and p[3].isdigit() else None,
                 ms=int(p[4]) if len(p) > 4 and p[4].isdigit() else None, service="claude_sub")
        rows.append(r)
    write(rows)


def cmd_run(a):
    a = list(a)
    start, end = opt(a, "--start"), opt(a, "--end")
    edition, late = opt(a, "--edition"), opt(a, "--late", None, float)
    missing, note = opt(a, "--missing", None, int), opt(a, "--note")
    app, task = a[0], a[1]
    r = base("run", app, task)
    r.update(start=start, end=end, edition=edition, late_min=late, missing=missing, note=note)
    write([r])


def cmd_api(a):
    a = list(a)
    tin, tout = opt(a, "--in", 0, int), opt(a, "--out", 0, int)
    usd, units, note = opt(a, "--usd", None, float), opt(a, "--units", None, float), opt(a, "--note")
    app, service, model = a[0], a[1], a[2]
    r = base("api", app, a[3] if len(a) > 3 else "")
    r.update(service=service, model=model, tokens_in=tin, tokens_out=tout, usd=usd, units=units, note=note)
    write([r])


def load(start, end, extra=()):
    rows = []
    for path in (LOG, *extra):
        if not os.path.exists(path):
            continue
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if start <= r.get("date", "") <= end:
                    rows.append(r)
    return rows


def cmd_week(a):
    start, end = a[0], a[1]
    rows = load(start, end, a[2:])
    by = defaultdict(lambda: [0, 0])
    api = defaultdict(lambda: [0, 0, 0.0, 0.0, 0])
    runs = defaultdict(int)
    for r in rows:
        if r["kind"] == "agent":
            k = (r["app"], r["task"])
            by[k][0] += r.get("tokens") or 0
            by[k][1] += 1
        elif r["kind"] == "api":
            k = (r["app"], r["service"], r.get("model") or "")
            x = api[k]
            x[0] += r.get("tokens_in") or 0
            x[1] += r.get("tokens_out") or 0
            x[2] += r.get("usd") or 0
            x[3] += r.get("units") or 0
            x[4] += 1
        elif r["kind"] == "run":
            runs[(r["app"], r["task"])] += 1
    out = [f"# 측정 합계 {start} ~ {end}", "", "## Claude 일꾼(구독) 토큰", "| 앱 | 작업 | 토큰 | 일꾼 수 |", "|---|---|---:|---:|"]
    for (app, task), (tok, n) in sorted(by.items(), key=lambda x: -x[1][0]):
        out.append(f"| {app} | {task} | {tok:,} | {n} |")
    out += ["", "## 외부 API", "| 앱 | 서비스 | 모델 | 입력 | 출력 | 달러 | 단위 | 호출 |", "|---|---|---|---:|---:|---:|---:|---:|"]
    for (app, svc, model), (i, o, usd, u, n) in sorted(api.items()):
        out.append(f"| {app} | {svc} | {model} | {i:,} | {o:,} | {usd:.2f} | {u:g} | {n} |")
    out += ["", "## 실행 횟수(주 세션)", "| 앱 | 작업 | 횟수 |", "|---|---|---:|"]
    for (app, task), n in sorted(runs.items()):
        out.append(f"| {app} | {task} | {n} |")
    print("\n".join(out))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("add", "run", "api", "week"):
        print(__doc__)
        sys.exit(1)
    {"add": cmd_add, "run": cmd_run, "api": cmd_api, "week": cmd_week}[sys.argv[1]](sys.argv[2:])
