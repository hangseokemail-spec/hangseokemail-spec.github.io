"""장중 15분마다 지금 가격(토큰 없음) — 선생님 지시(2026-11-26): "시세를 15분 단위로 업데이트 하는데 토큰 사용이 없고 알아서 가능하게 깃허브액션으로".
까닭: 이 저장소의 GitHub 예약 실행은 1~7시간씩 늦고 잦은 예약은 거의 버려진다(2026-11-24~25 확인: 15분 예약 이틀에 2번, 07:10 매일 갱신이 13:52에 돎).
그래서 하루 한 번만 켜지면(아침 예약 여러 개 중 아무거나) 이 스크립트가 장 끝까지 스스로 15분마다 돈다.
  - 장 열리기 전이면 기다렸다가(최대 3시간), 장중에는 매 정각·15·30·45분 + 2분에 live.py → 바뀌었으면 커밋·푸시
  - 장 마감 + 20분에 마지막 가격을 쓰고 **매일 갱신(chart-daily)을 바로 켠다** — 늦은 예약을 기다리지 않게
  - GitHub 작업 한도(6시간) 전에 5시간 40분이 되면 자기 다음 실행을 켜고 끝낸다(workflow_dispatch는 늦지 않음)
  - 휴장일·주말이면 바로 끝, 반일장은 13:00 마감 — 둘 다 core/calendar.json(Seoks 통합 휴장일 표)에서 읽는다
사용(Actions): python chart/tools/live_loop.py   (GH_TOKEN 필요 — 다음 실행 켜기)
"""
import os, sys, time, json, subprocess, datetime as dt
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NY = ZoneInfo("America/New_York")
MAX_RUN = 5 * 3600 + 40 * 60
MAX_WAIT_OPEN = 3 * 3600


def _cal():
    """미국 휴장일·반일장 — Seoks 통합 휴장일 표 core/calendar.json 하나만 쓴다(core/PLAN.md 3절, W-K-2)."""
    try:
        return json.load(open(os.path.join(REPO, "core", "calendar.json"))).get("us") or {}
    except Exception:
        return {}


def holidays():
    return set((_cal().get("closed") or {}).keys())


def early_close(d):
    return d.isoformat() in set(_cal().get("half_days") or [])


def session(d):
    if d.weekday() >= 5 or d.isoformat() in holidays():
        return None
    op = dt.datetime.combine(d, dt.time(9, 30), NY)
    cl = dt.datetime.combine(d, dt.time(13, 0) if early_close(d) else dt.time(16, 0), NY)
    return op, cl


def sh(cmd):
    print("$", cmd, flush=True)
    return subprocess.run(cmd, shell=True, cwd=REPO).returncode


def push():
    sh("git add chart/data/live.json")
    if subprocess.run("git diff --cached --quiet", shell=True, cwd=REPO).returncode == 0:
        print("변경 없음", flush=True); return
    sh(f'git commit -q -m "차트: 지금 가격 {dt.datetime.now(dt.timezone.utc).strftime("%H:%MZ")}"')
    for i in range(5):
        if sh("git pull -q --rebase origin main") == 0 and sh("git push -q origin HEAD:main") == 0:
            return
        time.sleep(5 * (i + 1))


def tick():
    sh("python chart/tools/live.py")
    push()


def next_slot(now):
    m = (now.minute // 15 + 1) * 15
    base = now.replace(minute=0, second=0, microsecond=0) + dt.timedelta(minutes=m + 2)
    return base


def main():
    t0 = time.time()
    now = dt.datetime.now(NY)
    s = session(now.date())
    if not s:
        print("오늘은 미국 휴장(주말·휴일) — 끝"); return
    op, cl = s
    end = cl + dt.timedelta(minutes=20)
    if now > end + dt.timedelta(minutes=40):
        print("오늘 장은 이미 끝 — 끝"); return
    if (op - now).total_seconds() > MAX_WAIT_OPEN:
        print("장 시작까지 3시간 넘게 남음 — 뒤 예약이 켠다"); return
    print(f"장 {op:%H:%M}~{cl:%H:%M} ET, 지금 {now:%H:%M} ET", flush=True)
    while True:
        now = dt.datetime.now(NY)
        if now >= op - dt.timedelta(minutes=5):
            tick()
        if now >= end:
            print("장 마감 — 매일 갱신(chart-daily)을 켠다", flush=True)
            sh("gh workflow run chart-daily.yml --ref main"); return
        if time.time() - t0 > MAX_RUN:
            print("5시간 40분 — 다음 실행을 켜고 끝", flush=True)
            sh("gh workflow run chart-live.yml --ref main"); return
        nxt = max(next_slot(now), op - dt.timedelta(minutes=5)) if now < op else next_slot(now)
        nxt = min(nxt, end) if now < end else nxt
        wait = max(30, (nxt - dt.datetime.now(NY)).total_seconds())
        print(f"다음 {nxt:%H:%M} ET까지 {wait / 60:.0f}분 기다림", flush=True)
        time.sleep(wait)


if __name__ == "__main__":
    main()
