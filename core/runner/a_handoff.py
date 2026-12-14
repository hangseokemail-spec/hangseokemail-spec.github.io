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
  · 오늘(KST) 그 job 시각이 지났고(at ≤ 지금) until 보다 앞이며 days 에 오늘이 들면 대상 — 아직 안 온 몫은 그 시각이 되어야 쓴다
    (미리 쓰면 즉시 깨운 B가 할 일이 없고 제 시각엔 다시 안 깨움 — 12/14 두 번째 시각). 이미 지난 시각도 넣는다
    (한도는 보통 실패를 본 뒤에 표시되므로, 12/14처럼 새벽 몫을 아침에 넘김). LIMIT.json `since`가 있으면 그보다 앞선 몫은 뺀다
    (오후에 한도가 걸려도 아침에 A가 끝낸 몫을 다시 안 넘기게).
  · signal-watch는 이 일감을 _run 뒤에 쓴다 → 커밋·푸시된 다음 회차가 B를 깨움(푸시 전에 B가 깨어 못 보는 일 막기).
  · 같은 이름 파일이 core/b/inbox · inbox/done · inbox/hold 어디든 있으면 다시 쓰지 않는다.
  · job "at"은 "HH:MM" 하나 또는 목록(하루 여러 번 — 시각마다 한 장, 파일 이름에 시각이 들어 겹치지 않음).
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
    s = str(s).strip().replace('KST', '').strip().replace(' ', 'T')
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def limit(hub):
    """(until, since, 경고) — 파일이 깨졌거나 until 글자를 못 읽으면 경고 글."""
    p = os.path.join(hub, 'core', 'a', 'LIMIT.json')
    if not os.path.exists(p):
        return None, None, ''
    d = _load(p, None)
    if not isinstance(d, dict):
        return None, None, 'core/a/LIMIT.json을 JSON으로 못 읽음 — A 몫 넘김 꺼짐'
    raw = str(d.get('until') or '').strip()
    u = parse_t(raw)
    if raw and not u:
        return None, None, f'core/a/LIMIT.json until 시각을 못 읽음({raw[:40]}) — 예 2026-12-15T20:00+09:00'
    return u, parse_t(d.get('since')), ''


def limit_until(hub, now):
    u = limit(hub)[0]
    return u if u and now < u else None


def fname(day, job):
    return f'{day:%Y%m%d}-{job["at"].replace(":", "")}-A한도-{job["id"]}.md'


def exists(hub, name):
    base = os.path.join(hub, 'core', 'b', 'inbox')
    return any(os.path.exists(os.path.join(base, sub, name)) for sub in ('', 'done', 'hold'))


def expand(jobs):
    """"at"이 목록이면(하루 여러 번 도는 A 예약 — 지휘 결과 줍기·주문서 실행기 등, 12/14 A인계 ④-1) 시각마다 한 장으로 편다."""
    out = []
    for job in jobs if isinstance(jobs, list) else []:
        if isinstance(job, dict) and isinstance(job.get('at'), list):
            out += [dict(job, at=a) for a in job['at'] if isinstance(a, str)]
        else:
            out.append(job)
    return out


def plan(hub, now):
    """[(파일 이름, job, job 시각)] — 지금 써야 할 일감."""
    until = limit_until(hub, now)
    if not until:
        return []
    since = limit(hub)[1]
    now = now.astimezone(KST)
    day = now.date()
    out = []
    for job in expand(_load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', [])):
        try:
            hh, mm = (int(x) for x in job['at'].split(':'))
            jid = job['id']
        except Exception:  # noqa: BLE001
            continue
        days = job.get('days')
        if days is not None and day.weekday() not in days:
            continue
        at = dt.datetime.combine(day, dt.time(hh, mm), KST)
        if at >= until or at > now or (since and at < since):
            continue
        name = fname(day, job)
        if not jid or exists(hub, name):
            continue
        out.append((name, job, at))
    return out


def body(job, at, now, lim):
    day = at.strftime('%Y%m%d')
    when = '바로'
    hm = at.strftime('%H%M')   # <시각> — 하루 여러 번 도는 몫의 회차별 결과 파일(두 번째 시각 8)
    todo = '\n'.join(f'  {i}. {t.replace("<날짜>", day).replace("<날짜-iso>", at.date().isoformat()).replace("<시각>", hm)}' for i, t in enumerate(job.get('todo', []), 1))
    return (f'# A한도 넘김 — {job.get("name", job["id"])} ({at:%m/%d})\n'
            f'- 보낸 곳: hq(서버 signal-watch · a_handoff.py)\n'
            f'- 할 때: {when}\n'
            f'- 급함: 즉시\n'
            f'- 실행: B 먼저(막히면 API 실행기)\n'
            f'- 모델: {job.get("model", "judge")}\n'
            f'- 결과 둘 곳: {job.get("result", "core/b/results/<날짜>/").replace("<날짜>", day).replace("<시각>", hm)}\n'
            f'- 까닭: core/a/LIMIT.json 계정 A 한도 표시(until {lim:%m/%d %H:%M}) — 원래 A 예약 {job["at"]} 몫. '
            f'A 예약이 이미 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.\n'
            f'- 할 일:\n{todo}\n'
            f'- 하지 않을 것: A 예약 고치거나 끄지 않음. 키·토큰·보유 종목·비중 쓰지 않음. 비공개 결과는 장부·드라이브에만.\n')


def run(hub, now, dry=False, say=print):
    wrote = []
    warn = limit(hub)[2]
    if warn:
        say('A한도 넘김 경고:', warn)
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
