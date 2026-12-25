#!/usr/bin/env python3
"""정시 발행 기록 (11/28 선생님 요청 — Paper·SEOKONOMY가 제시간에 나왔는지 매번 남긴다).

각 신문의 목록 파일(index.json)을 처음으로 그날 호로 바꾼 커밋 시각을 '올린 시각'으로 보고,
공개 시각은 서버 deploy-site가 그 뒤 처음 성공한 배포의 끝난 시각(seoks.app 200 확인까지 — live_src "deploy-site")으로 잡아
약속 시각과 비교한다(O-hq-12월2일준비 ⑧, 12/1). 실행 기록은 서버 $RUNNER_ROOT/state/log/<날짜>.jsonl(그날 바로) →
허브 core/ops/runner_log.jsonl(하루 한 번 23:57) 순서로 읽는다. 아직 기록이 없으면 커밋 + 30초 어림(live_src "어림")으로 적고,
다음 회차가 실제 배포 시각을 찾으면 그 줄을 고친다. 결과는 core/fresh/punctuality.jsonl 에 호마다 한 줄.

사용: python3 core/fresh/punctuality.py [--days 21]
"""
import argparse
import datetime as dt
import json
import os
import urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "punctuality.jsonl")
PAGES_LAG_S = 30
APPS = [
    {"app": "paper", "name": "Seok's Paper", "repo": "hangseokemail-spec/news", "path": "data/index.json",
     "index": "https://hangseokemail-spec.github.io/news/data/index.json", "list": "editions"},
    {"app": "seokonomy", "name": "SEOKONOMY", "repo": "hangseokemail-spec/news", "path": "seokonomy/data/index.json",
     "index": "https://hangseokemail-spec.github.io/news/seokonomy/data/index.json", "list": "issues"},
    # 풍향계는 호 목록이 없어 '그날(한국 날짜) 첫 latest.json 커밋'을 발행으로 본다(화~토, 04~12시)
    {"app": "bridge", "name": "Seok's Bridge", "repo": "hangseokemail-spec/hangseokemail-spec.github.io", "path": "core/bridge/editions/index.json",
     "index": "https://hangseokemail-spec.github.io/core/bridge/editions/index.json", "list": "list"},
    {"app": "wind", "name": "증시 풍향계", "repo": "hangseokemail-spec/seoks", "path": "data/latest.json", "index": None, "list": None},
]


def get(url):
    h = {"User-Agent": "seoks-core", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        h["Authorization"] = f"Bearer {tok}"
    if "api.github.com" not in url:  # Pages·raw가 막혀도 GitHub API로(core/tools/ghfetch.py, O-hq-5)
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
        import ghfetch
        return json.loads(ghfetch.get_bytes(url, 30, h).decode("utf-8"))
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


# 약속 시각 이력(선생님 결정). (그날부터, 시각) — 이 표에 없는 날은 세지 않는다
SCHEDULE = {
    "paper": [("2026-11-20", "06:20"), ("2026-11-29", "07:00")],      # 11/28 결정: 07:00(06:30 풍향계 반영)
    "seokonomy": [("2026-11-21", "08:00"), ("2026-11-28", "07:30")],  # 11/28 결정: 07:30
    "wind": [("2026-11-20", "06:20"), ("2026-11-29", "06:30")],       # 11/28 결정: 06:30
    "bridge": [("2026-12-01", "08:30")],                              # 11/28 결정: 08:30(예전 08:10 '목표'는 약속이 아니었음)
}


def due_of(app, date):
    """약속 시각(KST). 시작 전 날짜면 None."""
    t = None
    for since, hm in SCHEDULE[app]:
        if date >= since:
            t = hm
    if t is None:
        return None
    hh, mm = map(int, t.split(":"))
    y, m, d = map(int, date.split("-"))
    return dt.datetime(y, m, d, hh, mm, tzinfo=KST)


def deploys():
    """deploy-site 성공 실행 [(시작, 끝)] — 서버 그날 기록(있으면) + 허브 runner_log."""
    out = set()
    ops = os.path.join(HERE, "..", "ops")
    old = os.path.join(ops, "runner_log")   # 9일 넘은 기록은 달 파일로(12/22) — 지난달 것까지만
    files = [os.path.join(old, f) for f in sorted(os.listdir(old))[-2:] if f.endswith(".jsonl")] if os.path.isdir(old) else []
    files.append(os.path.join(ops, "runner_log.jsonl"))
    rr = os.environ.get("RUNNER_ROOT")
    if rr:
        d = os.path.join(rr, "state", "log")
        if os.path.isdir(d):
            files += [os.path.join(d, f) for f in sorted(os.listdir(d))[-8:] if f.endswith(".jsonl")]
    for f in files:
        try:
            for line in open(f, encoding="utf-8"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("job") == "deploy-site" and r.get("status") == "ok" and r.get("start") and r.get("end"):
                    out.add((dt.datetime.fromisoformat(r["start"]), dt.datetime.fromisoformat(r["end"])))
        except OSError:
            continue
    return sorted(out)


def live_of(pushed, deps):
    """올린 뒤 처음 시작해 성공한 배포의 끝난 시각(6시간 안). 없으면 None."""
    for st, en in deps:
        if pushed <= st <= pushed + dt.timedelta(hours=6):
            return en.astimezone(KST)
    return None


def stamp(rec, pushed, due, deps):
    live = live_of(pushed, deps)
    rec.pop("live_est", None)
    rec.pop("live_at", None)
    if live:
        rec.update(live_at=live.strftime("%H:%M:%S"), live_src="deploy-site")
    else:
        live = pushed + dt.timedelta(seconds=PAGES_LAG_S)
        rec.update(live_est=live.strftime("%H:%M:%S"), live_src="어림")
    rec["late_min"] = round((live - due).total_seconds() / 60, 1)
    rec["on_time"] = rec["late_min"] <= 0
    return rec


def fix_old(rows, deps, days):
    """어림(또는 예전 형식) 줄 중 최근 days일 안의 것을 실제 배포 시각으로 고친다. 바뀐 수."""
    n = 0
    lim = (dt.datetime.now(KST) - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    for r in rows:
        if r.get("live_src") == "deploy-site" or r.get("date", "") < lim or not r.get("pushed_at"):
            continue
        due = due_of(r["app"], r["date"])
        if not due:
            continue
        pushed = dt.datetime.fromisoformat(f"{r['date']}T{r['pushed_at']}+09:00")
        if pushed < due - dt.timedelta(hours=3):   # 올린 날이 다음 날로 넘어간 줄은 그대로
            continue
        cand = stamp(dict(r), pushed, due, deps)
        if cand.get("live_src") == "deploy-site":   # 실제 배포 시각을 찾았을 때만 고친다(어림 줄·예전 형식은 그대로)
            r.clear(); r.update(cand); n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=21)
    a = ap.parse_args()
    seen, rows = set(), []
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                rows.append(r)
                seen.add((r["app"], r["date"]))
    deps = deploys()
    fixed = fix_old(rows, deps, a.days)
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    new = []
    for s in APPS:
        try:
            commits = get(f"https://api.github.com/repos/{s['repo']}/commits?path={s['path']}&since={since}&per_page=100")
            times = sorted(dt.datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00")) for c in commits)
            if s["index"]:
                idx = get(s["index"])
                dates = sorted({(e if isinstance(e, str) else e.get("date")) for e in idx.get(s["list"], [])} - {None})
            else:
                dates = sorted({t.astimezone(KST).strftime("%Y-%m-%d") for t in times
                                if 4 <= t.astimezone(KST).hour < 12 and t.astimezone(KST).isoweekday() in (2, 3, 4, 5, 6)})
        except Exception as e:
            print(f"[건너뜀] {s['name']}: {e}")
            continue
        for date in dates:
            due = due_of(s["app"], date)  # SCHEDULE 이력 밖(약속 전)이면 None
            if (s["app"], date) in seen or date < since[:10] or due is None:
                continue
            # 그날 호를 올린 첫 커밋: 약속 시각 3시간 전 ~ 그날 밤 사이의 첫 index 커밋
            win = [t for t in times if due - dt.timedelta(hours=3) <= t <= due + dt.timedelta(hours=18)]
            if not win:
                continue
            pushed = win[0].astimezone(KST)
            new.append(stamp({"app": s["app"], "date": date, "due": due.strftime("%H:%M"),
                              "pushed_at": pushed.strftime("%H:%M:%S")}, pushed, due, deps))
    if fixed:  # 고친 줄이 있으면 파일을 통째로 다시 쓴다(순서 그대로)
        with open(OUT, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"[고침] 어림 → 실제 배포 시각 {fixed}줄")
    if new:
        with open(OUT, "a", encoding="utf-8") as fh:
            for r in sorted(new, key=lambda x: (x["date"], x["app"])):
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"[기록] {r['app']} {r['date']} 약속 {r['due']} · 올림 {r['pushed_at']} · 공개 {r.get('live_at') or r.get('live_est')}({r['live_src']}) · {'제시간' if r['on_time'] else str(r['late_min'])+'분 늦음'}")
    elif not fixed:
        print("새 기록 없음")


if __name__ == "__main__":
    main()
