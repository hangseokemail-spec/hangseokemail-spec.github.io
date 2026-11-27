#!/usr/bin/env python3
"""정시 발행 기록 (11/28 선생님 요청 — Paper·SEOKONOMY가 제시간에 나왔는지 매번 남긴다).

각 신문의 목록 파일(index.json)을 처음으로 그날 호로 바꾼 커밋 시각을 '올린 시각'으로 보고,
공개 주소 반영(Pages 배포 약 30초)을 더해 약속 시각과 비교한다. 결과는 core/fresh/punctuality.jsonl 에
호마다 한 줄(추가 전용). 이미 있는 호는 건너뛴다.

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
]


def get(url):
    h = {"User-Agent": "seoks-core", "Accept": "application/vnd.github+json"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "api.github.com" in url:
        h["Authorization"] = f"Bearer {tok}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def due_of(app, date):
    """약속 시각(KST). projects.json schedule 을 따른다."""
    try:
        pj = json.load(open(os.path.join(HERE, "..", "..", "projects.json"), encoding="utf-8"))
        for p in pj["projects"]:
            if p["id"] == ("news" if app == "paper" else app):
                hh, mm = map(int, p["schedule"]["time"].split(":"))
                break
    except Exception:
        hh, mm = (6, 20) if app == "paper" else (7, 30)
    if app == "seokonomy" and date < "2026-11-28":
        hh, mm = 8, 0  # 11/28 전에는 08:00
    y, m, d = map(int, date.split("-"))
    return dt.datetime(y, m, d, hh, mm, tzinfo=KST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=21)
    a = ap.parse_args()
    seen = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                seen.add((r["app"], r["date"]))
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    new = []
    for s in APPS:
        try:
            idx = get(s["index"])
            dates = sorted({e["date"] for e in idx.get(s["list"], []) if e.get("date")})
            commits = get(f"https://api.github.com/repos/{s['repo']}/commits?path={s['path']}&since={since}&per_page=100")
        except Exception as e:
            print(f"[건너뜀] {s['name']}: {e}")
            continue
        times = sorted(dt.datetime.fromisoformat(c["commit"]["committer"]["date"].replace("Z", "+00:00")) for c in commits)
        for date in dates:
            # 06:20 약속은 11/20 선생님 지시부터(그 전 호는 07:30 발행이 정상) — 그 전은 세지 않는다
            if (s["app"], date) in seen or date < since[:10] or date < "2026-11-20":
                continue
            due = due_of(s["app"], date)
            # 그날 호를 올린 첫 커밋: 약속 시각 3시간 전 ~ 그날 밤 사이의 첫 index 커밋
            win = [t for t in times if due - dt.timedelta(hours=3) <= t <= due + dt.timedelta(hours=18)]
            if not win:
                continue
            pushed = win[0].astimezone(KST)
            live = pushed + dt.timedelta(seconds=PAGES_LAG_S)
            late = round((live - due).total_seconds() / 60, 1)
            new.append({"app": s["app"], "date": date, "due": due.strftime("%H:%M"),
                        "pushed_at": pushed.strftime("%H:%M:%S"), "live_est": live.strftime("%H:%M:%S"),
                        "late_min": late, "on_time": late <= 0})
    if new:
        with open(OUT, "a", encoding="utf-8") as fh:
            for r in sorted(new, key=lambda x: (x["date"], x["app"])):
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"[기록] {r['app']} {r['date']} 약속 {r['due']} · 올림 {r['pushed_at']} · {'제시간' if r['on_time'] else str(r['late_min'])+'분 늦음'}")
    else:
        print("새 기록 없음")


if __name__ == "__main__":
    main()
