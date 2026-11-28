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
