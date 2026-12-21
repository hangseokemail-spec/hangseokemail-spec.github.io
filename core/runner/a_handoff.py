#!/usr/bin/env python3
"""A 한도 → A 몫 자동 넘김 — 2026-12-14 수신기 판정(B 편지 20261214-1341 채택 1).

core/a/LIMIT.json 의 until(KST)이 지금 뒤면, 그 사이에 도는 A 몫(core/a/HANDOFF.json jobs)을
계정 B 일감 core/b/inbox/<YYYYMMDD>-<HHMM>-A한도-<id>.md 로 하루 한 장씩 쓴다.
그 일감은 같은 signal-watch 회차가 B 실행기(즉시)를 깨워 처리한다(B가 막히면 API 실행기가 이어받음).
표준 라이브러리만, 토큰 0. A 예약 자체는 고치지 않는다(전략실 채팅 몫).

  a_handoff.py plan  [--hub .] [--now ISO]   쓸 일감 목록만(시험)
  a_handoff.py run   [--hub .] [--now ISO]   (자동 표시 판단 뒤) 일감 쓰기
  a_handoff.py auto  [--hub .] [--now ISO]   자동 표시만 판단해 보여 줌(시험, 쓰지 않음)
  a_handoff.py set   --until ISO [--since ISO] [--why 글] [--by 이름]   손 표시(세션·예약이 한도를 봤을 때)
  a_handoff.py clear [--by 이름]                                   표시 끄기

자동 표시(12/20 석스님 "계정 a의 연산이 다 떨어지면 자연스럽게 계정 b가 이어받을 수 있게 … 월욜 오후 8시이후로는 다시 계정 a",
"매주 토,일, 월 … 이건 매주"): core/a/WATCH.json 의 창(기본 토 00:00 ~ 월 20:00) 안에서 A 맥박 예약이 쓰는
core/a/pulse.json 의 at 이 stale_min(기본 130분 = 한 시간마다 두 번 놓침)보다 오래되면 LIMIT.json 을
until = 창 끝(월 20:00), since = 마지막 맥박, set_by = auto 로 채운다. 맥박이 다시 오면(set_at 뒤) 자동 표시만 스스로 지운다
(손 표시는 건드리지 않음). pulse.json 이 아예 없으면(맥박 예약 전) 자동 판단은 하지 않는다. 월 20:00 이 지나면 until 이 지나 저절로 꺼진다.

매주 정해진 넘김(12/20 10:02 석스님 "매주 이맘 때 a일 넘겨 받아야 할것 같은데 일할 세팅을 정확하게 해놔"): WATCH.json `weekly`
({"from": [6, "09:45"], "to": [0, "20:00"]} = 일 09:45 ~ 월 20:00)이 있으면 그 창이 열릴 때 맥박과 상관없이 한 번 LIMIT.json을
켠다(set_by = weekly, since = 창 시작). 맥박 파일이 없어도 된다. 창마다 한 번만(`weekly_on`에 창 시작을 적음) — 손으로 clear 하면
그 주엔 다시 켜지지 않는다. 쉬는 주는 WATCH.json `weekly_skip`에 그 일요일 날짜("2026-12-27")를 넣는다.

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


WATCH_DEF = {'window': {'from': [5, '00:00'], 'to': [0, '20:00']}, 'pulse': 'core/a/pulse.json', 'stale_min': 130, 'stale_min_hours': None, 'weekly': None, 'weekly_skip': None}


def watch_conf(hub):
    w = _load(os.path.join(hub, 'core', 'a', 'WATCH.json'), {})
    c = dict(WATCH_DEF)
    if isinstance(w, dict):
        c.update({k: v for k, v in w.items() if k in WATCH_DEF and v})
    return c


def window(conf, now):
    """지금이 창 안이면 (창 시작, 창 끝), 아니면 None. from/to = [요일 0=월…6=일, 'HH:MM'] — 창은 요일을 넘어 이어짐(토→월)."""
    try:
        (fd, ft), (td, tt) = conf['window']['from'], conf['window']['to']
        fh, fm = (int(x) for x in ft.split(':'))
        th, tm = (int(x) for x in tt.split(':'))
    except Exception:  # noqa: BLE001
        return None
    now = now.astimezone(KST)
    # 지금 이전의 가장 가까운 '창 시작'
    back = (now.weekday() - int(fd)) % 7
    start = dt.datetime.combine(now.date() - dt.timedelta(days=back), dt.time(fh, fm), KST)
    if start > now:
        start -= dt.timedelta(days=7)
    span = (int(td) - int(fd)) % 7
    end = dt.datetime.combine(start.date() + dt.timedelta(days=span), dt.time(th, tm), KST)
    if end <= start:
        end += dt.timedelta(days=7)
    return (start, end) if start <= now < end else None


def weekly_check(conf, lim, now):
    """매주 정해진 넘김 창 안이고 이번 창에 아직 안 켰으면 ('set', 끝, 시작, 까닭, 'weekly')."""
    if not conf.get('weekly'):
        return None
    win = window({'window': conf['weekly']}, now)
    if not win:
        return None
    start, end = win
    if start.date().isoformat() in (conf.get('weekly_skip') or []) or lim.get('weekly_on') == start.isoformat(timespec='minutes'):
        return None
    if (parse_t(lim.get('set_at')) or start - dt.timedelta(days=1)) >= start:   # 이 창 안에서 손·자동으로 이미 만진 표시(끔 포함)는 그대로
        return None
    return ('set', end, start, f'매주 정해진 넘김({start:%m/%d %H:%M} ~ {end:%m/%d %H:%M}) — 석스님 12/20 "매주 이맘 때 a일 넘겨 받아야"', 'weekly')


def stale_for(conf, now):
    """끊김 기준(분). stale_min_hours = {"from": "04:00", "to": "11:00", "min": 130} 이면 그 시각(KST) 안에서는 더 짧게
    — 아침 사슬(브리프·금융 점검) 앞에서 맥박을 매시로 촘촘히 두고 한 번 놓치면 바로 넘긴다(12/21 금융 프로젝트, 아스트라·네온 검토)."""
    base = int(conf.get('stale_min') or 130)
    h = conf.get('stale_min_hours')
    if isinstance(h, dict):
        try:
            t = now.astimezone(KST).strftime('%H:%M')
            if str(h['from']) <= t < str(h['to']):
                return int(h['min'])
        except Exception:  # noqa: BLE001
            pass
    return base


def pulse_at(hub, conf):
    p = os.path.join(hub, conf['pulse'])
    if not os.path.exists(p):
        return None, False
    d = _load(p, {})
    return (parse_t(d.get('at')) if isinstance(d, dict) else None), True


def auto_check(hub, now):
    """('set', until, since, 까닭) | ('clear', 까닭) | None."""
    conf = watch_conf(hub)
    p = os.path.join(hub, 'core', 'a', 'LIMIT.json')
    lim = _load(p, {}) if os.path.exists(p) else {}
    if not isinstance(lim, dict):
        return None
    pat, has = pulse_at(hub, conf)
    u = parse_t(lim.get('until'))
    active = bool(u and now < u)
    if active:
        if lim.get('set_by') == 'auto' and pat and parse_t(lim.get('set_at')) and pat > parse_t(lim.get('set_at')):
            return ('clear', f'A 맥박이 다시 옴({pat.astimezone(KST):%m/%d %H:%M}) — 자동 표시 끔')
        return None
    wk = weekly_check(conf, lim, now)
    if wk:
        return wk
    if not has:
        return None
    win = window(conf, now)
    if not win:
        return None
    start, end = win
    stale = dt.timedelta(minutes=stale_for(conf, now))
    ref = max(pat, start) if pat else start   # 창이 막 열렸을 때 지난주 맥박으로 바로 켜지지 않게
    if now - ref < stale:
        return None
    last = pat.astimezone(KST).strftime('%m/%d %H:%M') if pat else '기록 없음'
    pat = ref
    return ('set', end, pat, f'자동: A 맥박 {int(stale.total_seconds() // 60)}분 넘게 끊김(마지막 {last}) — 계정 A 한도로 보고 B가 이어받음')


def write_limit(hub, until, since, why, by, now):
    p = os.path.join(hub, 'core', 'a', 'LIMIT.json')
    d = _load(p, {}) if os.path.exists(p) else {}
    if not isinstance(d, dict):
        d = {}
    d.update({'until': until.astimezone(KST).isoformat(timespec='minutes') if until else '',
              'since': since.astimezone(KST).isoformat(timespec='minutes') if since else '',
              'set_by': by, 'set_at': now.astimezone(KST).isoformat(timespec='minutes'), 'why': why})   # 끌 때도 시각을 남김 — 그 주 정해진 넘김이 다시 켜지 않게
    if by == 'weekly':
        d['weekly_on'] = d['since']
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write('\n')


def auto(hub, now, dry=False, say=print):
    r = auto_check(hub, now)
    if not r:
        return None
    if r[0] == 'set':
        say('A한도 자동 표시:', r[3])
        if not dry:
            write_limit(hub, r[1], r[2], r[3], r[4] if len(r) > 4 else 'auto', now)
    else:
        say('A한도 자동 해제:', r[1])
        if not dry:
            write_limit(hub, None, None, r[1], 'auto', now)
    return r


def run(hub, now, dry=False, say=print):
    wrote = []
    try:
        auto(hub, now, dry, say)
    except Exception as e:  # noqa: BLE001 — 자동 판단이 깨져도 손 표시 넘김은 그대로
        say('A한도 자동 판단 오류:', e.__class__.__name__, str(e)[:120])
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
    ap.add_argument('what', choices=['plan', 'run', 'auto', 'set', 'clear'])
    ap.add_argument('--until')
    ap.add_argument('--since')
    ap.add_argument('--why', default='')
    ap.add_argument('--by', default='손')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--now', help='시험용 지금 시각(ISO, KST)')
    a = ap.parse_args()
    now = parse_t(a.now) if a.now else dt.datetime.now(KST)
    hub = os.path.abspath(a.hub)
    if a.what == 'auto':
        print(auto_check(hub, now) or '할 것 없음')
        return
    if a.what == 'set':
        u = parse_t(a.until)
        if not u:
            sys.exit('--until 시각을 못 읽음(예 2026-12-21T20:00+09:00)')
        write_limit(hub, u, parse_t(a.since), a.why or '손 표시', a.by, now)
        print('표시함:', u.isoformat(timespec='minutes'))
        return
    if a.what == 'clear':
        write_limit(hub, None, None, '손 해제', a.by, now)
        print('표시 끔')
        return
    if a.what == 'plan':
        for name, _, at in plan(hub, now):
            print(name, at.isoformat(timespec='minutes'))
        return
    run(hub, now)


if __name__ == '__main__':
    sys.exit(main())
