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
  a_handoff.py close [--hub .] [--now ISO]   창 끝 마무리만 판단해 보여 줌(시험, 쓰지 않음)

창 끝 마무리(12/24 석스님 "서버 코드로" — 예약 세션은 허브에 못 써서 쓰는 일은 서버가): LIMIT.json until 이 지나면 한 번
① until 뒤 시각인데 아직 안 잡힌 A한도 일감을 '처리: … A 복귀로 취소'로 닫아 inbox/done/ 으로, ② 그 창에 B가 대신 한 결과
(core/b/results/<날짜>/A한도-*.md)에서 A가 받을 줄('제 안: A'·'전략실 몫')만 모아 hq 편지 한 장(없으면 안 씀),
③ core/a/duet_log.md 에 한 줄, ④ LIMIT.json closed_for = until(같은 창은 다시 안 함). 공개 허브라 보유·비중·계좌·가족·건강 낱말이나
키 모양이 든 줄은 옮기지 않고 파일 이름만 남긴다. 창이 끝난 지 72시간 넘은 표시는 건드리지 않는다.

자동 표시(12/20 석스님 "계정 a의 연산이 다 떨어지면 자연스럽게 계정 b가 이어받을 수 있게 … 월욜 오후 8시이후로는 다시 계정 a",
"매주 토,일, 월 … 이건 매주"): core/a/WATCH.json 의 창(기본 토 00:00 ~ 월 20:00) 안에서 A 맥박 예약이 쓰는
core/a/pulse.json 의 at 이 stale_min(기본 130분 = 한 시간마다 두 번 놓침)보다 오래되면 LIMIT.json 을
until = 창 끝(월 20:00), since = 마지막 맥박, set_by = auto 로 채운다. 맥박이 다시 오면(set_at 뒤) 자동 표시만 스스로 지운다
(손 표시는 건드리지 않음). pulse.json 이 아예 없으면(맥박 예약 전) 자동 판단은 하지 않는다. 월 20:00 이 지나면 until 이 지나 저절로 꺼진다.

매주 정해진 넘김(12/20 10:02 석스님 "매주 이맘 때 a일 넘겨 받아야 할것 같은데 일할 세팅을 정확하게 해놔"): WATCH.json `weekly`
({"from": [6, "09:45"], "to": [0, "20:00"]} = 일 09:45 ~ 월 20:00)이 있으면 그 창이 열릴 때 맥박과 상관없이 한 번 LIMIT.json을
켠다(set_by = weekly, since = 창 시작). 맥박 파일이 없어도 된다. 창마다 한 번만(`weekly_on`에 창 시작을 적음) — 손으로 clear 하면
그 주엔 다시 켜지지 않는다. 쉬는 주는 WATCH.json `weekly_skip`에 그 일요일 날짜("2026-12-27")를 넣는다.

남은 양으로 넘김(12/29 20:04 석스님 "너 연산 끝나면 계정 b가 자연스럽게 이어서 할 수 있도록 항상 대비해 … 10% 이하로 연산이 남으면 대비해",
12/26 "한도 확인 아예 하지마"를 대신함): 집 PC가 30분마다 재는 core/ops/ai_usage_pc.json의 클로드 A 주간 값이 WATCH `usage_out`(2%) 이하면
LIMIT.json을 until = A 초기화 시각, set_by = usage로 켠다. 마지막 값이 10% 이하인 채 세 시간 넘게 새로 재지 못해도 켠다. 10% 넘는 묵은 값으로는 켜지 않는다. 다시 10% 넘게 재지면 스스로 끈다.
job의 "if": "a_low" = A가 10% 이하일 때만 쓰는 몫(일요일 정해진 넘김만으로는 쓰지 않음, A가 하고 있는 일을 B가 또 하지 않게). "run" = 실행 칸을 그대로 정함.
이어받을 글은 비공개 장부 command/twin/이어받기.md, 갱신과 확인은 core/a/twin.py.
job의 share_from과 share_until을 함께 두면 그 사이에는 A에 연산이 남아 있어도 B가 한다(12/30 15:11 석스님 "내일 아침에 b계정이 깨어나면 지금 하는일들 바로 이어서").

job의 "a_need"(%) = A 남은 양이 이보다 적으면 넘김 표시가 없어도 B가 한다(브리프는 한 호에 약 10%를 써서, 중간에 멈추지 않게 시작 전에 가른다. twin.py brief로 확인).

규칙:
  · until 이 비었거나 지났으면 아무것도 안 함.
  · 오늘(KST) 그 job 시각이 지났고(at ≤ 지금) until 보다 앞이며 days 에 오늘이 들면 대상 — 아직 안 온 몫은 그 시각이 되어야 쓴다
    (미리 쓰면 즉시 깨운 B가 할 일이 없고 제 시각엔 다시 안 깨움 — 12/14 두 번째 시각). 이미 지난 시각도 넣는다
    (한도는 보통 실패를 본 뒤에 표시되므로, 12/14처럼 새벽 몫을 아침에 넘김). LIMIT.json `since`가 있으면 그보다 앞선 몫은 뺀다
    (오후에 한도가 걸려도 아침에 A가 끝낸 몫을 다시 안 넘기게).
  · signal-watch는 이 일감을 _run 뒤에 쓴다 → 커밋·푸시된 다음 회차가 B를 깨움(푸시 전에 B가 깨어 못 보는 일 막기).
  · 같은 이름 파일이 core/b/inbox · inbox/done · inbox/hold 어디든 있으면 다시 쓰지 않는다.
  · 늘 B가 하는 몫(12/24 석스님 "지금 연산을 b와 잘 나눠서 쓰도록.. 무거운거 혼자 다하지 말고"): job에 "share_from"(KST 시각)이 있으면
    A 한도 표시와 상관없이 그 시각 뒤 회차부터 제시각에 B 일감으로 쓴다. 그 A 예약은 꺼 둔다. 되돌리기 = share_from을 지우고 A 예약을 켠다.
    창 끝 마무리(A 복귀)도 이 몫은 취소하지 않는다.
    '실행: B만'으로 써서 유료 API 실행기가 대신 하지 않는다(12/24 — 급하지 않은 몫이라 B가 막히면 기다린다).
  · job "at"은 "HH:MM" 하나 또는 목록(하루 여러 번 — 시각마다 한 장, 파일 이름에 시각이 들어 겹치지 않음).
"""
import argparse, datetime as dt, json, os, re, sys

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


def a_usage(hub, now):
    """클로드 A 주간 남은 양 (left_pct, 잰 시각, 초기화 시각). 못 쟀거나 초기화가 지난 값이면 None."""
    for r in _load(os.path.join(hub, 'core', 'ops', 'ai_usage_pc.json'), {}).get('ais') or []:
        if r.get('id') != 'claude-a':
            continue
        for w in r.get('windows') or []:
            at, reset = parse_t(r.get('at')), parse_t(w.get('reset'))
            if w.get('name') == '주간' and at and reset and w.get('left_pct') is not None and now < reset and at > reset - dt.timedelta(days=7):
                return float(w['left_pct']), at, reset
    return None


USAGE_FRESH = dt.timedelta(hours=3)


def a_low(hub, now):
    """A가 10% 이하인가. 최근 값이 없으면 손이나 남은 양으로 켠 표시일 때만 그렇다고 본다."""
    u, low = a_usage(hub, now), float(watch_conf(hub)['usage_low'])
    if u and u[0] <= low:
        return True
    if u and now - u[1] < USAGE_FRESH:
        return False
    d = _load(os.path.join(hub, 'core', 'a', 'LIMIT.json'), {})
    return bool(limit_until(hub, now)) and d.get('set_by') != 'weekly'


def a_short(hub, job, now):
    """한 번에 연산을 많이 쓰는 몫(job의 a_need, %)을 A가 끝까지 못 할 만큼 남았나. 초기화 전에는 줄기만 하니 묵은 값도 믿고,
    여섯 시간 넘게 못 쟀으면(집 PC가 꺼짐) 그 사이 한 번 더 썼다고 보고 두 배를 요구한다."""
    u = a_usage(hub, now)
    if not job.get('a_need') or not u or b_hold(hub, now):
        return False
    return u[0] < float(job['a_need']) * (2 if now - u[1] > dt.timedelta(hours=6) else 1)


def brief_turn(hub, now):
    """오늘 아침 브리프를 누가 내나(12/30). 'A' 또는 'B'. A 회차와 B 일감이 같은 값을 보고 가른다."""
    job = next((j for j in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', []) if j.get('id') == 'brief-daily'), {})
    return 'B' if (limit_until(hub, now) and a_low(hub, now) and not b_hold(hub, now)) or a_short(hub, job, now) or shared(job, now) else 'A'


def usage_check(hub, conf, lim, active, now):
    u = a_usage(hub, now)
    if not u:
        return None
    left, at, reset = u
    old = now - at >= USAGE_FRESH
    if old and left > float(conf['usage_low']):   # 묵은 값은 10% 이하였을 때만 믿는다(그 뒤 집 PC가 꺼져 0%를 못 잰 경우)
        return None
    if active:
        if lim.get('set_by') == 'usage' and left > float(conf['usage_low']):
            return ('clear', f'A 남은 양이 다시 {left:.0f}% — 자동 표시 끔')
        return None
    if left > float(conf['usage_out']) and not old:
        return None
    t = parse_t(lim.get('set_at'))
    if t and t > reset - dt.timedelta(days=7) and not lim.get('until') and lim.get('set_by') not in ('auto', 'usage'):   # 이번 주에 손으로 끈 표시는 존중
        return None
    return ('set', reset, at, f'A 주간 남은 양 {left:.0f}%({at.astimezone(KST):%m/%d %H:%M}에 잼) — 석스님 12/29 "너 연산 끝나면 계정 b가 자연스럽게 이어서"', 'usage')


def limit_until(hub, now):
    u = limit(hub)[0]
    return u if u and now < u else None


def letters_until(hub, now):
    """hq 편지만 B가 받는 기한(LIMIT.json letters_until). A 예약은 그대로 도는 중이라 A 몫은 넘기지 않는다(12/25)."""
    d = _load(os.path.join(hub, 'core', 'a', 'LIMIT.json'), {})
    u = parse_t(d.get('letters_until')) if isinstance(d, dict) else None
    return u if u and now < u else None


def b_hold(hub, now=None):
    """계정 B 쉼 창(12/25 22:09 석스님 "월욜 오후 8시까지는 계정b도 연산이 안남아서") — LIMIT.json b_hold {since, until}. now를 주면 창 안일 때만.
    창 안에서는 hold: run 몫만 B 일감으로 쓰고, 나머지는 창이 끝난 뒤 일마다 가장 최근 회차 한 장으로 쓴다(plan). 끝나면 저절로 풀린다."""
    d = _load(os.path.join(hub, 'core', 'a', 'LIMIT.json'), {})
    h = d.get('b_hold') if isinstance(d, dict) else None
    s, u = (parse_t(h.get('since')), parse_t(h.get('until'))) if isinstance(h, dict) else (None, None)
    if not s or not u or (now and not s <= now < u):
        return None
    return s, u


def hold_letter(hub, now, rel, text='', urgent=''):
    """B 쉼 창 안에서 B를 깨우지 않고 미룰 편지면 창 끝 시각, 아니면 None. 마감 있는 몫(hold: run)과 '보류 중에도: 예' 일감은 그대로 깨운다."""
    h = b_hold(hub, now)
    if rel.replace(os.sep, '/').startswith('core/signal/hq/') and not letters_until(hub, now):   # 본부 편지를 A가 받는 때(12/28)는 B가 쉬어도 미루지 않는다
        return None
    if not h or '-안끝남-' in rel or re.search('고장|장애', os.path.basename(rel)) or '선생님' in urgent or re.search(r'^- 보류 중에도: 예', text, re.M):
        return None
    m = re.match(r'\d{8}-\d{4}-A한도-(.+)\.md$', os.path.basename(rel))
    if m and any(j.get('id') == m.group(1) and j.get('hold') == 'run' for j in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', [])):
        return None
    return h[1]


def catch_up(hub, now):
    """B 쉼 창에 걸러진 '늘 B가 하는 몫' — 창이 끝난 뒤 24시간 안에 일마다 가장 최근 회차 하나 [(이름, job, 시각)]."""
    h = b_hold(hub)
    if not h or not h[1] <= now < h[1] + dt.timedelta(hours=24):
        return []
    last = {}
    for job in expand(_load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', [])):
        if not isinstance(job, dict) or not job.get('id') or job.get('hold') or not job.get('share_from'):
            continue
        day = h[0].astimezone(KST).date()
        while day <= h[1].astimezone(KST).date():
            try:
                at = dt.datetime.combine(day, dt.time(*(int(x) for x in job['at'].split(':'))), KST)
            except (KeyError, ValueError, TypeError):
                break
            if h[0] <= at < h[1] and shared(job, at) and (job.get('days') is None or day.weekday() in job['days']):
                if job['id'] not in last or at > last[job['id']][2]:
                    last[job['id']] = (fname(day, job), job, at)
            day += dt.timedelta(days=1)
    return sorted((x for x in last.values() if not exists(hub, x[0])), key=lambda x: x[2])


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


def shared(job, at):
    """A 한도와 상관없이 B가 하는 몫인가 — share_from 뒤 회차(share_until이 있으면 그 앞까지만)."""
    f, u = parse_t(job.get('share_from')), parse_t(job.get('share_until'))
    return bool(f and at >= f and not (u and at >= u))


def twin_until(hub, now):
    """A에 연산이 남아 있어도 B가 하던 일을 잇는 때(12/30 15:11 석스님)면 그 끝 시각, 아니면 None."""
    for job in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', []):
        if job.get('id') == 'twin' and job.get('share_until') and shared(job, now):
            return parse_t(job['share_until'])
    return None


def plan(hub, now):
    """[(파일 이름, job, job 시각)] — 지금 써야 할 일감."""
    until = limit_until(hub, now)
    since = limit(hub)[1]
    now = now.astimezone(KST)
    day = now.date()
    out = catch_up(hub, now)
    hold = b_hold(hub)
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
        if at > now:
            continue
        if hold and hold[0] <= at < hold[1] and job.get('hold') != 'run':   # B 쉼 창의 회차 — 창이 끝나면 catch_up이 한 장으로
            continue
        low = job.get('if') == 'a_low'   # 이어받기 몫은 A가 멈추기 조금 전 회차도 쓴다(07:17에 켜져도 07:05 브리프가 빠지지 않게). 끝난 일이면 B가 보고 닫는다
        short = a_short(hub, job, now) and now - at <= USAGE_FRESH
        if not shared(job, at) and not short and (not until or at >= until or (since and at < since and not low) or (low and now - at > USAGE_FRESH)):
            continue
        if job.get('if') == 'duet_down' and not duet_down(hub, now):   # 12/24 듀엣 A 몫은 듀엣 A가 멈췄을 때만
            continue
        if low and not shared(job, at) and not short and not a_low(hub, now):   # 12/29 이어받기 몫은 A가 정말 바닥일 때만
            continue
        name = fname(day, job)
        if not jid or exists(hub, name):
            continue
        out.append((name, job, at))
    return out


def duet_down(hub, now):
    """듀엣 A가 멈췄나(12/24). 듀엣 A는 계정 A 사용량을 같이 쓰므로(12/20 밤 채널 루틴이 플랜 한도로 멈춤) 듀엣 맥박
    (WATCH duet_pulse)이 duet_stale_h 안이면 살아 있음, 없거나 오래됐으면 A 맥박(pulse)으로 판단 — A 맥박이 끊김 기준
    (stale_for)보다 오래됐으면 멈춤, 살아 있으면 살아 있음. A 맥박 파일도 없으면 모름 → 깨우지 않음(헛걸음보다 안전)."""
    conf = watch_conf(hub)
    now = now.astimezone(KST)
    dp = conf.get('duet_pulse')
    if dp:
        d = _load(os.path.join(hub, dp), {}) if os.path.exists(os.path.join(hub, dp)) else {}
        t = parse_t(d.get('at')) if isinstance(d, dict) else None
        if t and now - t < dt.timedelta(hours=float(conf.get('duet_stale_h') or 7)):
            return False
    pat, has = pulse_at(hub, conf)
    if not has:
        return False
    return not pat or now - pat >= dt.timedelta(minutes=stale_for(conf, now))


def body(job, at, now, lim, late=()):
    day = at.strftime('%Y%m%d')
    when = f'{now:%Y-%m-%d %H:%M} (B 쉼 창에 미룬 회차)' if any(j[0] == fname(at.date(), job) for j in late) else '바로'
    hm = at.strftime('%H%M')   # <시각> — 하루 여러 번 도는 몫의 회차별 결과 파일(두 번째 시각 8)
    todo = '\n'.join(f'  {i}. {t.replace("<날짜>", day).replace("<날짜-iso>", at.date().isoformat()).replace("<시각>", hm)}' for i, t in enumerate(job.get('todo', []), 1))
    why = (f'core/a/LIMIT.json 계정 A 한도 표시(until {lim:%m/%d %H:%M}) — 원래 A 예약 {job["at"]} 몫. ' if lim else
           f'{job["why"]} — {job["at"]} 회차. ' if job.get('why') else
           f'늘 계정 B가 하는 몫(HANDOFF.json share_from, 12/24 석스님 "b와 잘 나눠서") — {job["at"]} 회차, A 예약은 꺼 둠. ')
    return (f'# A한도 넘김 — {job.get("name", job["id"])} ({at:%m/%d})\n'
            f'- 보낸 곳: hq(서버 signal-watch · a_handoff.py)\n'
            f'- 할 때: {when}\n'
            f'- 급함: 즉시\n'
            f'- 실행: {job["run"] if job.get("run") else "B 먼저(막히면 API 실행기)" if lim or not shared(job, at) else "B만"}\n'
            f'- 모델: {job.get("model", "judge")}\n'
            f'- 선점: 90분까지(claim.py가 자름, 30분마다 늘림). 이 회차에서 끝낸다. 시작 전에 열린 PR에 이 일감의 결과가 이미 있는지 본다. main에 못 올리면 초안 PR 제목에 이 일감 이름을 넣고 main만 받은 깨끗한 사본에서 같은 선점 이름 뒤에 " · 끝남, 허브 PR #번호"를 붙여 한 번 더 take 한다 — 서버가 끝난 일로 다시 깨우거나 유료 API로 다시 하지 않는다. 합치기는 마무리 알림 첫 문장에 적는다.\n'
            f'- 결과 둘 곳: {job.get("result", "core/b/results/<날짜>/").replace("<날짜>", day).replace("<시각>", hm)}\n'
            f'- 까닭: {why}'
            f'A 예약이 이미 해냈으면(결과가 있으면) 처리 줄만 달고 닫는다.\n'
            f'- 할 일:\n{todo}\n'
            f'- 하지 않을 것: A 예약 고치거나 끄지 않음. 키·토큰·보유 종목·비중 쓰지 않음. 비공개 결과는 장부·드라이브에만.\n')


WATCH_DEF = {'window': {'from': [5, '00:00'], 'to': [0, '20:00']}, 'pulse': 'core/a/pulse.json', 'stale_min': 130, 'stale_min_hours': None, 'weekly': None, 'weekly_skip': None,
             'duet_pulse': 'core/a/duet_pulse.json', 'duet_stale_h': 7, 'usage_low': 10, 'usage_out': 2}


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
    us = usage_check(hub, conf, lim, active, now)
    if us:
        return us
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
            write_limit(hub, None, None, r[1], 'usage' if 'A 남은 양' in r[1] else 'auto', now)
    return r


CLOSE_TAGS = ('제 안: A', '제 안:A', '전략실 몫')
NOISE = ('몫: 없음', '고치기 없음', '손대지 않음', '하지 않음')   # '전략실 몫: 없음' 같은 빈 줄은 안 옮김
SECRET_WORDS = ('보유 종목', '보유종목', '보유 비중', '비중', '계좌', '평단', '수량', '자산관리사', '장부', '가족', '아이 ', '자녀',
                '건강', '병원', '진료', '법률', '소송', '비밀번호', '토큰', 'token', 'password', 'api_key', 'API 키')
SECRET_RE = re.compile(r'(sk-[A-Za-z0-9_-]{8,}|ghp_[A-Za-z0-9]{8,}|github_pat_[A-Za-z0-9_]{8,}|AKIA[0-9A-Z]{12,}|[A-Za-z0-9+/_-]{40,})')


def safe_line(line):
    """공개 허브에 옮겨도 되는 줄이면 True — 보유·계좌·가족·건강 낱말, 키 모양이 없을 때만."""
    low = line.lower()
    return not any(w.lower() in low for w in SECRET_WORDS) and not SECRET_RE.search(line)


def close_due(hub, now):
    """창 끝 마무리를 할 때면 (until, since, LIMIT dict), 아니면 None."""
    p = os.path.join(hub, 'core', 'a', 'LIMIT.json')
    if not os.path.exists(p):
        return None
    d = _load(p, None)
    if not isinstance(d, dict):
        return None
    u = parse_t(d.get('until'))
    if not u or now < u or now - u > dt.timedelta(hours=72):
        return None
    if d.get('closed_for') == u.astimezone(KST).isoformat(timespec='minutes'):
        return None
    return u, parse_t(d.get('since')), d


def _job_time(name):
    m = re.match(r'(\d{8})-(\d{4})-A한도-', name)
    if not m:
        return None
    try:
        return dt.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST)
    except ValueError:
        return None


def close_plan(hub, now):
    """(취소할 일감 이름들, [(결과 파일, 줄)], 빼낸 줄 수, 본 결과 파일 수, until, since) 또는 None."""
    due = close_due(hub, now)
    if not due:
        return None
    until, since, _ = due
    inbox = os.path.join(hub, 'core', 'b', 'inbox')
    cancel = []
    jobs = {j.get('id'): j for j in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', []) if isinstance(j, dict)}
    for n in sorted(os.listdir(inbox)) if os.path.isdir(inbox) else []:
        t = _job_time(n)
        if not t or t < until or not n.endswith('.md') or shared(jobs.get(n[:-3].split('-A한도-', 1)[1]) or {}, t):
            continue
        try:
            txt = open(os.path.join(inbox, n), encoding='utf-8').read()
        except OSError:
            continue
        if not re.search(r'^\s*(?:[-*>]\s*)?\**처리\**\s*:', txt, re.M):
            cancel.append(n)
    first = (since or until - dt.timedelta(days=2)).astimezone(KST).date()
    last = until.astimezone(KST).date()
    items, hidden, files = [], 0, 0
    day = first
    while day <= last:
        d = os.path.join(hub, 'core', 'b', 'results', day.strftime('%Y%m%d'))
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not (n.startswith('A한도-') and n.endswith('.md')):
                continue
            files += 1
            try:
                lines = open(os.path.join(d, n), encoding='utf-8').read().splitlines()
            except OSError:
                continue
            rel = f'core/b/results/{day:%Y%m%d}/{n}'
            for ln in lines:
                if any(tag in ln for tag in CLOSE_TAGS) and not (len(ln) < 90 and any(w in ln for w in NOISE)):
                    if safe_line(ln):
                        items.append((rel, ln.strip()[:240]))
                    else:
                        hidden += 1
                        items.append((rel, '(옮기지 않은 줄 — 원문에서 확인)'))
        day += dt.timedelta(days=1)
    return cancel, items[:40], hidden, files, until, since


def close(hub, now, dry=False, say=print):
    """창 끝 마무리. 쓴 파일 경로 목록."""
    cp = close_plan(hub, now)
    if not cp:
        return []
    cancel, items, hidden, files, until, since = cp
    now = now.astimezone(KST)
    wrote = []
    stamp = now.strftime('%Y-%m-%d %H:%M')
    inbox = os.path.join(hub, 'core', 'b', 'inbox')
    for n in cancel:
        say('A 복귀 취소:', n)
        if dry:
            continue
        src = os.path.join(inbox, n)
        txt = open(src, encoding='utf-8').read()
        os.makedirs(os.path.join(inbox, 'done'), exist_ok=True)
        with open(os.path.join(inbox, 'done', n), 'w', encoding='utf-8') as f:
            f.write(f'처리: {stamp} A 복귀로 취소(서버 a_handoff close — 원래 시각이 표시 끝 {until:%m/%d %H:%M} 뒤)\n' + txt)
        os.remove(src)
        wrote += [f'core/b/inbox/done/{n}']
    letter = ''
    if items:
        letter = f'{now:%Y%m%d-%H%M}-duet-A복귀-넘겨받을것.md'
        body_lines = [f'- [{rel}] {ln}' for rel, ln in items]
        text = (f'- 보낸 곳: 서버 signal-watch(a_handoff close)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 결과\n\n'
                f'계정 A 한도 표시가 {until:%m/%d %H:%M}에 끝났습니다(since {since:%m/%d %H:%M}). ' if since else
                f'- 보낸 곳: 서버 signal-watch(a_handoff close)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 결과\n\n'
                f'계정 A 한도 표시가 {until:%m/%d %H:%M}에 끝났습니다. ')
        text += (f'그동안 B가 대신 한 결과 {files}장 중 A가 판단하거나 고칠 줄만 모았습니다. 이미 처리했으면 이 편지에 처리 줄만 다세요.\n\n'
                 + '\n'.join(body_lines) + '\n')
        if hidden:
            text += f'\n- 공개 허브라 옮기지 않은 줄 {hidden}개 — 위 파일 원문에서 보세요.\n'
        text += '\n막힌 것: 없음\n'
        say('A 복귀 편지:', letter)
        if not dry:
            d = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, letter), 'w', encoding='utf-8') as f:
                f.write(text)
            wrote.append(f'core/signal/hq/inbox/{letter}')
    line = (f'- {stamp} KST A 복귀(서버) — 표시 끝 {until:%m/%d %H:%M}, 취소한 일감 {len(cancel)}, '
            f'B 결과 {files}장, 편지 {letter or "없음"}\n')
    say('A 복귀 기록:', line.strip())
    if not dry:
        lp = os.path.join(hub, 'core', 'a', 'duet_log.md')
        new = not os.path.exists(lp)
        with open(lp, 'a', encoding='utf-8') as f:
            if new:
                f.write('# 듀엣 A 넘김 기록\n')
            f.write(line)
        p = os.path.join(hub, 'core', 'a', 'LIMIT.json')
        d = _load(p, {})
        d['closed_for'] = until.astimezone(KST).isoformat(timespec='minutes')
        d['closed_at'] = now.isoformat(timespec='minutes')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
            f.write('\n')
        wrote += ['core/a/duet_log.md', 'core/a/LIMIT.json']
    return wrote


LATE_MIN = 150


def unfinished(hub, now):
    """늘 B가 하는 몫인데 LATE_MIN분이 지나도 안 닫힌 것 [(편지 이름, 일감 이름, 선점)] — 한 일감에 편지 한 장.
    12/25 그록: B가 평가를 다 썼지만 main에 못 올려 초안 PR로만 두었고, 알리는 편지도 PR 안에 있어 아침까지 아무도 몰랐다."""
    held, win = b_hold(hub, now), b_hold(hub)
    ids = {j.get('id'): j for j in _load(os.path.join(hub, 'core', 'a', 'HANDOFF.json'), {}).get('jobs', [])}
    base, hq = os.path.join(hub, 'core', 'b', 'inbox'), os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    out = []
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        m = re.match(r'\d{8}-\d{4}-A한도-(.+)\.md$', n)
        at = _job_time(n) if m else None
        if not at or not shared(ids.get(m.group(1)) or {}, at):
            continue
        if held and (ids.get(m.group(1)) or {}).get('hold') != 'run':   # B 쉼 창 — 늦은 것이 아니라 미룬 것
            continue
        if win and not held and win[0] - dt.timedelta(hours=24) <= at < win[1] <= now:   # 쉼 창에 미룬 몫·창 전에 못 끝낸 몫은 창이 끝난 때부터 센다(아스트라 검토)
            at = win[1]
        if not dt.timedelta(minutes=LATE_MIN) <= now - at < dt.timedelta(hours=24):
            continue
        letter = n.replace('-A한도-', '-안끝남-')
        if any(os.path.exists(os.path.join(hq, sub, letter)) for sub in ('', 'done')):
            continue
        with open(os.path.join(base, n), encoding='utf-8') as f:
            if re.search(r'^(?:- )?처리:', f.read(), re.M):
                continue
        c = _load(os.path.join(hub, 'core', 'claims', f'b-{n[:-3]}.json'), {})
        if '· 끝남' in str(c.get('by') or '') and limit_until(hub, now):   # 끝났고 PR 합치기만 남음. A가 없는 동안 이 편지는 합칠 수 없는 B만 다시 깨운다(1/1)
            continue
        out.append((letter, n, f'{c.get("by")}({c.get("at")}부터)' if c.get('by') else '없음'))
    return out


def tell_unfinished(hub, now, dry=False, say=print):
    for letter, n, by in unfinished(hub, now):
        say('B 몫이 안 끝남:', n)
        if dry:
            continue
        d = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, letter), 'w', encoding='utf-8') as f:
            f.write(f'# 계정 B로 옮긴 일이 {LATE_MIN}분이 지나도 안 끝남\n\n'
                    '- 보낸 곳: 서버 signal-watch(a_handoff)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 막힘\n'
                    f'- 일감: core/b/inbox/{n}\n- 선점: {by}\n\n'
                    f'1. 열린 초안 PR 가운데 이 일감의 결과가 있으면 내용을 보고 합친다(B 회차가 main에 못 올린 경우).\n'
                    '2. 없으면 선점을 풀고 일감을 다시 낸다. 마감이 가까우면 바로 대신 한다.\n')


def run(hub, now, dry=False, say=print):
    wrote = []
    try:  # 12/24 창 끝 마무리 — 자동 판단보다 먼저(같은 회차에 새 표시가 켜져도 지난 창 마무리는 한 번)
        close(hub, now, dry, say)
    except Exception as e:  # noqa: BLE001
        say('A 복귀 마무리 오류:', e.__class__.__name__, str(e)[:120])
    try:
        auto(hub, now, dry, say)
    except Exception as e:  # noqa: BLE001 — 자동 판단이 깨져도 손 표시 넘김은 그대로
        say('A한도 자동 판단 오류:', e.__class__.__name__, str(e)[:120])
    try:
        tell_unfinished(hub, now, dry, say)
    except Exception as e:  # noqa: BLE001
        say('안 끝난 몫 보기 오류:', e.__class__.__name__, str(e)[:120])
    warn = limit(hub)[2]
    if warn:
        say('A한도 넘김 경고:', warn)
    lim = limit_until(hub, now)
    late = catch_up(hub, now)
    for name, job, at in plan(hub, now):
        p = os.path.join(hub, 'core', 'b', 'inbox', name)
        if dry:
            say('A한도 넘김(시험):', name)
        else:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(body(job, at, now.astimezone(KST), lim, late))
            say('A한도 넘김:', name)
        wrote.append(name)
    return wrote


def main():
    ap = argparse.ArgumentParser(description='A 한도 → A 몫 B 일감 넘김')
    ap.add_argument('what', choices=['plan', 'run', 'auto', 'set', 'clear', 'close'])
    ap.add_argument('--until')
    ap.add_argument('--since')
    ap.add_argument('--why', default='')
    ap.add_argument('--by', default='손')
    ap.add_argument('--hub', default='.')
    ap.add_argument('--now', help='시험용 지금 시각(ISO, KST)')
    a = ap.parse_args()
    now = parse_t(a.now) if a.now else dt.datetime.now(KST)
    hub = os.path.abspath(a.hub)
    if a.what == 'close':
        cp = close_plan(hub, now)
        print('할 것 없음' if not cp else f'취소 {len(cp[0])} · 모을 줄 {len(cp[1])}(옮기지 않음 {cp[2]}) · B 결과 {cp[3]}장 · 표시 끝 {cp[4]:%m/%d %H:%M}')
        return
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
