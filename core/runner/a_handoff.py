#!/usr/bin/env python3
"""A 한도 → A 몫 자동 넘김 — 2026-12-14 수신기 판정(B 편지 20261214-1341 채택 1).

core/a/LIMIT.json 의 until(KST)이 지금 뒤면, 그 사이에 도는 A 몫(core/a/HANDOFF.json jobs)을
계정 B 일감 core/b/inbox/<YYYYMMDD>-<HHMM>-A한도-<id>.md 로 하루 한 장씩 쓴다.
그 일감은 같은 signal-watch 회차가 B 실행기(즉시)를 깨워 처리한다(B가 막히면 API 실행기가 이어받음).
표준 라이브러리만, 토큰 0. A 예약 자체는 고치지 않는다(전략실 채팅 몫).

  a_handoff.py plan  [--hub .] [--now ISO]   쓸 일감 목록만(시험)
  a_handoff.py run   [--hub .] [--now ISO]   일감 쓰기

규칙:
  · until 이 비었거나 지났으면 아무것도 안 함.
  · 오늘(KST) 그 job 시각이 until 보다 앞이고 days 에 오늘이 들면 대상 — 이미 지난 시각도 넣는다
    (한도는 보통 실패를 본 뒤에 표시되므로, 12/14처럼 새벽 몫을 아침에 넘김).
  · 같은 이름 파일이 core/b/inbox · inbox/done · inbox/hold 어디든 있으면 다시 쓰지 않는다.
  · job 시각이 아직 안 왔으면 '할 때'를 그 시각으로 둬 B가 미리 하지 않게 한다.
"""
import argparse, datetime as dt, json, os, sys

KST = dt.timezone(dt.timedelta(hours=9))


def _load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def parse_t(s):
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(str(s).strip().replace(' ', 'T'))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def limit_until(hub, now):
    u = parse_t(_load(os.path.join(hub, 'core', 'a', 'LIMIT.json'), {}).get('until'))
    return u if u and now < u else None


def fname(day, job):
    return f'{day:%Y%m%d}-{job["at"].replace(":", "")}-A한도-{job["id"]}.md'


def exists(hub, name):
    base = os.path.join(hub, 'core', 'b', 'inbox')
    return any(os.path.exists(os.path.join(base, sub, name)) for sub in ('', 'done', 'hold'))


def plan(hub, now):
    """[(파일 이름, job, job 시각)] — 지금 써야 할 일감."""
    until = limit_until(hub, now)
    if not until:
        return []
    now = now.astimezone(KST)
    day = now.date()
    out = []
    for job in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', []):
        try:
            hh, mm = (int(x) for x in job['at'].split(':'))
            jid = job['id']
        except Exception:  # noqa: BLE001
            continue
        days = job.get('days')
        if days and day.weekday() not in days:
            continue
        at = dt.datetime.combine(day, dt.time(hh, mm), KST)
        if at >= until:
            continue
        name = fname(day, job)
        if not jid or exists(hub, name):
            continue
        out.append((name, job, at))
    return out


def body(job, at, now, lim):
    day = at.strftime('%Y%m%d')
    when = '바로' if at <= now else f'{at:%Y-%m-%d %H:%M} KST 이후'
    todo = '\n'.join(f'  {i}. {t.replace("<날짜>", day)}' for i, t in enumerate(job.get('todo', []), 1))
    return (f'# A한도 넘김 — {job.get("name", job["id"])} ({at:%m/%d})\n'
            f'- 보낸 곳: hq(서버 signal-watch · a_handoff.py)\n'
            f'- 할 때: {when}\n'
            f'- 급함: 즉시\n'
            f'- 실행: B 먼저(막히면 API 실행기)\n'
            f'- 모델: {job.get("model", "judge")}\n'
            f'- 결과 둘 곳: {job.get("result", "core/b/results/<날짜>/").replace("<날짜>", day)}\n'
            f'- 까닭: core/a/LIMIT.json 계정 A 한도 표시(until {lim:%m/%d %H:%M}) — 원래 A 예약 {job["at"]} 몫. '
            f'A 예약이 이미 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.\n'
            f'- 할 일:\n{todo}\n'
            f'- 하지 않을 것: A 예약 고치거나 끄지 않음. 키·토큰·보유 종목·비중 쓰지 않음. 비공개 결과는 장부·드라이브에만.\n')


def run(hub, now, dry=False, say=print):
    wrote = []
    lim = limit_until(hub, now)
    for name, job, at in plan(hub, now):
        p = os.path.join(hub, 'core', 'b', 'inbox', name)
        if dry:
            say('A한도 넘김(시험):', name)
        else:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(body(job, at, now.astimezone(KST), lim))
            say('A한도 넘김:', name)
        wrote.append(name)
    return wrote


def main():
    ap = argparse.ArgumentParser(description='A 한도 → A 몫 B 일감 넘김')
    ap.add_argument('what', choices=['plan', 'run'])
    ap.add_argument('--hub', default='.')
    ap.add_argument('--now', help='시험용 지금 시각(ISO, KST)')
    a = ap.parse_args()
    now = parse_t(a.now) if a.now else dt.datetime.now(KST)
    hub = os.path.abspath(a.hub)
    if a.what == 'plan':
        for name, _, at in plan(hub, now):
            print(name, at.isoformat(timespec='minutes'))
        return
    run(hub, now)


if __name__ == '__main__':
    sys.exit(main())
