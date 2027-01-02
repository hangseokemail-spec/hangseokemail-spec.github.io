#!/usr/bin/env python3
"""생존 감시(0토큰) — 조용히 멈추는 일을 매시간 서버 코드가 본다(12/9 제미나이 기획 검토 5① 채택).

12/3~12/7 논리 카드 6일 멈춤·소화 카드 4일 0장을 아무도 몰랐다. 서버 작업 watchdog(매시 23분)이 셋을 보고,
이상이면 core/signal/hq/inbox/<시각>-감시-<무엇>.md 편지(급함 즉시)를 쓴다. 같은 일은 하루 한 장. 고쳐지면 다시 조용.
  ① 논리 카드 나이 > 26시간(매일 06:45 → 하루 + 2시간 여유) — 공개 core/thesis/status.json의 축별 made
  ② 소화 카드 지난 24시간 0장 — 서버 장부 cards(digest.get_cards). 장부가 없는 자리(클라우드)면 '확인 못 함'으로 건너뜀
  ③ 성적표 안 생김 — core/fusion/scorecard.json updated가 마지막 23:40 회차(늦게 줍기 포함 03:00까지)보다 옛것
  ④ 외부 자리 멈춤(12/15 B 일감 외부자리-통로-멈춤) — 요청이 30분 넘게 기다리는데 마지막 결과가 6시간 넘게 없음.
     공개 agent-tasks(core/agents/tasks/req→out)와 비공개 협의체(--ledger 장부 wealth/council-req→council-out) 둘.
     편지엔 건수·시간만(요청 id·종목·보유 0). 매시 23·53분(30분 안에 알림).
  ⑤ 정시 칸 안 돔(12/22 알고리즘 일감) — 작업표에 miss_alert: true인 작업의 정시 칸이 늦음 한도(late_ok_min)까지 시작조차 안 했으면
     서버 실행 기록(state/log)에 status 'missed' 한 줄 + 편지. 작업마다 하루 한 장. 실행기는 이런 칸을 기록 없이 버린다.
  ⑥ 금융 자료 받기가 꺼짐(12/30) — core/ops/fin_stop/feeds.json의 작업이 작업표에 없거나 꺼져 있으면 편지와 텔레그램 한 통.
     12/29에 앱을 멈추며 미국 종가 받기까지 꺼져 다음 날 브리프가 막힌 일. 켜져 있는데 안 도는 것은 ⑤와 check_silent가 본다.

    python3 core/tools/watchdog.py run  [--state DIR] [--hub DIR] [--ledger DIR] [--now 2026-12-09T10:23+09:00] [--dry]
    python3 core/tools/watchdog.py selftest
"""
import datetime as dt
import glob
import json
import os
import re
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB0 = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CARD_MAX_H = 26
DIGEST_H = 24
SCORE_GRACE = dt.time(3, 0)   # 23:40 회차를 03:00까지 기다림(late_ok_min 180)


def _ts(s):
    try:
        t = dt.datetime.fromisoformat(str(s))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except (TypeError, ValueError):
        return None


def check_cards(hub, now):
    try:
        st = json.load(open(os.path.join(hub, 'core', 'thesis', 'status.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {'kind': '논리카드', 'ok': False, 'why': 'core/thesis/status.json 없음·깨짐'}
    made = [t for t in (_ts(a.get('made')) for a in (st.get('axes') or {}).values()) if t]
    if not made:
        return {'kind': '논리카드', 'ok': False, 'why': 'status.json에 made 없음'}
    age = (now - max(made)).total_seconds() / 3600
    return {'kind': '논리카드', 'ok': age <= CARD_MAX_H, 'why': f'마지막 갱신 {max(made).isoformat(timespec="minutes")} — {age:.0f}시간 전',
            'fix': '서버 thesis-cards(06:45)·thesis-status 실행 기록(runner_log) 확인 → 실패면 다시 돌리기(core/runner/kick)'}


def digest_due(now):
    """지난 DIGEST_H시간 안에 끝난 소화 회차 중 발행 있는 것 — today.py 판정 그대로(12/14 H9). 못 불러오면 None(그대로 셈)."""
    try:
        sys.path.insert(0, os.path.join(HUB0, 'core', 'brief', 'tools'))
        import today
        return today.digest_due_between(now - dt.timedelta(hours=DIGEST_H), now)
    except Exception:  # noqa: BLE001
        return None


def check_digest(now, cards_fn=None):
    if cards_fn is None:
        sys.path.insert(0, os.path.join(HUB0, 'core', 'data'))
        try:
            import ledger
            import digest
        except Exception as e:  # noqa: BLE001
            return {'kind': '소화카드', 'ok': None, 'why': f'확인 못 함(가져오기 {type(e).__name__})'}
        if not glob.glob(os.path.join(ledger.root(), 'cards', '*.jsonl')):
            return {'kind': '소화카드', 'ok': None, 'why': '확인 못 함(이 자리에 카드 장부 없음)'}
        cards_fn = digest.get_cards
    due = digest_due(now)
    if due is not None and not due:
        return {'kind': '소화카드', 'ok': None, 'why': f'지난 {DIGEST_H}시간 발행 있는 소화 회차 없음(today.py --slot digest = none — 토 pm·일·월 am·휴장 다음 날)'}
    since = (now - dt.timedelta(hours=DIGEST_H)).isoformat(timespec='seconds')
    n = len(cards_fn(since=since))
    return {'kind': '소화카드', 'ok': n > 0, 'why': f'지난 {DIGEST_H}시간 새 카드 {n}장',
            'fix': '카드 쓰기 회차(소화 am·pm)가 돌았는지·seoks-ledger digest/inbox 푸시(inbox/bad 포함) 확인 → 빠진 묶음은 메움 카드(backfill_for)'}


def expected_score_day(now):
    """지금 있어야 할 성적표 날짜(마지막 23:40 회차 날)."""
    d = now.date()
    if now.time() >= SCORE_GRACE:
        return d - dt.timedelta(days=1)
    return d - dt.timedelta(days=2)


def check_score(hub, now):
    p = os.path.join(hub, 'core', 'fusion', 'scorecard.json')
    try:
        sc = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return {'kind': '성적표', 'ok': False, 'why': 'core/fusion/scorecard.json 없음·깨짐'}
    want = expected_score_day(now).isoformat()
    got = str(sc.get('updated') or '')[:10]
    last = sc.get('last_ok') or '기록 없음'
    return {'kind': '성적표', 'ok': got >= want, 'why': f'성적표 날짜 {got or "없음"}(있어야 할 날 {want}) · 마지막 성공 {last}',
            'fix': '서버 fusion-score(23:40) 실행 기록 확인 → 실패면 로그의 첫 오류(풀·장부 체크아웃)부터, 다시 돌리기'}


SEAT_QUIET_H = 6      # 마지막 결과가 이만큼 없고
SEAT_WAIT_MIN = 30    # 요청이 이만큼 넘게 기다리면 경보


def _jtime(p):
    """결과 파일 시각 — json의 at(있으면) 아니면 파일 시각(서버 체크아웃은 pull 시각이 될 수 있어 at 먼저)."""
    if p.endswith('.json'):
        try:
            t = _ts(json.load(open(p, encoding='utf-8')).get('at'))
            if t:
                return t
        except (OSError, ValueError, AttributeError):
            pass
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(p), KST)
    except OSError:
        return None


def _req_time(p, r):
    """요청 시각 — at·created, 없으면 id 앞머리 YYYYMMDD-HHMM(장부 요청엔 at이 없음), 그래도 없으면 파일 시각."""
    t = _ts(r.get('at')) or _ts(r.get('created'))
    if t:
        return t
    m = re.match(r'(\d{8})-(\d{4})', str(r.get('id') or os.path.basename(p)))
    if m:
        try:
            return dt.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M').replace(tzinfo=KST)
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(os.path.getmtime(p), KST)


def morning_hold_window(now):
    """agent-tasks 아침 발행 창(화~토 04:40~08:50) — 그동안 발행 외 일감은 일부러 미루므로 대기로 세지 않음."""
    return now.weekday() in (1, 2, 3, 4, 5) and dt.time(4, 40) <= now.time() < dt.time(8, 50)


def check_seat(kind, req_dir, out_dir, now, done_fn, skip=None):
    if not os.path.isdir(req_dir):
        return {'kind': kind, 'ok': None, 'why': '확인 못 함(이 자리에 요청 폴더 없음)'}
    if skip:
        return {'kind': kind, 'ok': None, 'why': skip}
    waiting = []
    for p in glob.glob(os.path.join(req_dir, '*.json')):
        try:
            r = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        rid = str(r.get('id') or os.path.basename(p)[:-5])
        if str(r.get('to') or '').lower() == 'grok':   # 그록은 로그인 전엔 일부러 안 돎(run.py grok_ready) — 멈춤 아님
            continue
        nb = _ts(r.get('not_before'))
        if nb and nb > now:
            continue
        if done_fn(rid, r):
            continue
        t = _req_time(p, r)
        if t and (now - t).total_seconds() / 60 >= SEAT_WAIT_MIN:
            waiting.append(t)
    outs = [t for t in (_jtime(p) for p in glob.glob(os.path.join(out_dir, '*')) if not os.path.basename(p).startswith('_')) if t]
    last = max(outs) if outs else None
    quiet = (now - last).total_seconds() / 3600 if last else None
    why = (f'{SEAT_WAIT_MIN}분 넘게 기다리는 요청 {len(waiting)}건'
           + (f'(가장 오래된 것 {(now - min(waiting)).total_seconds() / 3600:.1f}시간)' if waiting else '')
           + ' · 마지막 결과 ' + (f'{last.isoformat(timespec="minutes")} — {quiet:.1f}시간 전' if last else '없음'))
    bad = bool(waiting) and (quiet is None or quiet > SEAT_QUIET_H)
    return {'kind': kind, 'ok': not bad, 'why': why,
            'fix': '서버 runner_log에서 그 작업(skip_if·잠금·lane codex 대기열·예외) 확인 → 원인 고치고 core/runner/kick/<작업>.txt로 깨우기. '
                   '--check가 0인데 요청이 남으면 요청 id 꼴·판정 코드(council.py ID_RE 같은 것)부터'}


def check_agent_tasks(hub, now):
    base = os.path.join(hub, 'core', 'agents', 'tasks')
    out = os.path.join(base, 'out')

    def done(rid, r):
        return bool(glob.glob(os.path.join(out, glob.escape(rid) + '.*')))
    return check_seat('외부자리-일감통로', os.path.join(base, 'req'), out, now, done,
                      '아침 발행 창(화~토 04:40~08:50) — 미룬 일감이 있어 세지 않음' if morning_hold_window(now) else None)


def check_council(ledger, now):
    if not ledger:
        return {'kind': '외부자리-협의체', 'ok': None, 'why': '확인 못 함(--ledger 없음)'}
    rq, out = os.path.join(ledger, 'wealth', 'council-req'), os.path.join(ledger, 'wealth', 'council-out')
    try:
        st = json.load(open(os.path.join(out, '_state.json'), encoding='utf-8'))
    except (OSError, ValueError):
        st = {}
    chat = st.get('chat') or {}

    def done(rid, r):
        who = 'gpt' if str(r.get('to') or '').strip().lower() == 'gpt' else 'gemini'
        return rid in chat or any(os.path.exists(os.path.join(out, f'{rid}.{who}.{e}')) for e in ('json', 'md', 'err.json'))
    return check_seat('외부자리-협의체', rq, out, now, done)


MISS_BACK_H = 3   # 이만큼 앞의 칸까지 봄(watchdog이 밀려도 놓치지 않게)


def _log_rows(state, now):
    rows = []
    for d in (now - dt.timedelta(days=1), now):
        try:
            with open(os.path.join(state, 'log', f'{d.date().isoformat()}.jsonl'), encoding='utf-8') as f:
                for line in f:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(r, dict):
                        rows.append(r)
        except OSError:
            pass
    return rows


def check_slots(hub, state, now, dry=False):
    """miss_alert 작업마다 하나 — 놓친 칸이 있으면 ok False. 새로 본 칸은 state/log에 'missed' 한 줄(같은 칸은 한 번만)."""
    if not state or not os.path.isdir(os.path.join(state, 'log')):
        return []
    try:
        jobs = [j for j in json.load(open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']
                if j.get('miss_alert') and j.get('cron') and j.get('enabled', True)]
    except (OSError, ValueError, KeyError):
        return []
    sys.path.insert(0, os.path.join(HUB0, 'core', 'tools'))
    import slot_audit
    rows = _log_rows(state, now)
    sts = {}
    for p in glob.glob(os.path.join(state, 'state-*.json')):   # 지금 도는 중(기록은 끝나야 적힘)·log_skip 작업은 상태의 시작 시각으로
        try:
            for n, s in (json.load(open(p, encoding='utf-8')).get('jobs') or {}).items():
                t = _ts((s or {}).get('last_start'))
                if t:
                    sts.setdefault(n, []).append(t)
        except (OSError, ValueError, AttributeError):
            continue
    out = []
    for j in jobs:
        n, late = j['name'], dt.timedelta(minutes=j.get('late_ok_min', 90))
        st = sts.get(n, []) + [t for t in (_ts(r.get('start')) for r in rows if r.get('job') == n and r.get('status') != 'missed') if t]
        seen = {str(r.get('slot_at')) for r in rows if r.get('job') == n and r.get('status') == 'missed'}
        # 칸 뒤 한 번이라도 시작했으면(늦었어도) 돈 것 — 뒤 칸이 메움
        miss = [s for s in slot_audit.slots(j, now - late - dt.timedelta(hours=MISS_BACK_H), now - late - dt.timedelta(minutes=1)) if not any(t >= s for t in st)]
        new = [s for s in miss if s.isoformat() not in seen]
        if new and not dry:
            with open(os.path.join(state, 'log', f'{now.date().isoformat()}.jsonl'), 'a', encoding='utf-8') as f:
                for s in new:
                    f.write(json.dumps({'job': n, 'lane': j.get('lane', 'main'), 'why': 'cron', 'slot': f'{s:%H:%M}', 'slot_at': s.isoformat(), 'start': now.isoformat(timespec='seconds'),
                                        'end': now.isoformat(timespec='seconds'), 'sec': 0, 'status': 'missed', 'pushed': False, 'note': '안 돔 — 정시 칸이 늦음 한도까지 시작 못 함(watchdog)'}, ensure_ascii=False) + '\n')
        out.append({'kind': f'안돔-{n}', 'ok': not miss,
                    'why': f'{n} 정시 칸 ' + (', '.join(f'{s:%m-%d %H:%M}' for s in miss) + ' 시작 안 함(기록 없이 사라짐)' if miss else '이상 없음'),
                    'fix': f'그 시각 core/ops/runner_log.jsonl에서 큰·작은 자리를 쥔 작업 확인 → 아직 쓸모 있으면 core/runner/kick/{n}.txt로 한 번 깨우기. '
                           '줄(lane)은 자리와 상관없다 — mem_mb가 light_mb(100) 아래여야 작은 자리에서도 돈다'})
    return out


def last_slots(job, now, n=4, days=95):
    """이 작업의 지난 정시 칸 가운데 최근 n개(새것 먼저). 하루씩 거슬러 올라가 분 단위로 훑지 않는다."""
    import slot_audit
    cs, out = [slot_audit.cron_parse(e) for e in job.get('cron') or []], []
    for k in range(days):
        d = (now - dt.timedelta(days=k)).replace(hour=0, minute=0, second=0, microsecond=0)
        ts = {d.replace(hour=h, minute=m) for c in cs for h in c[1] for m in c[0] if slot_audit.match(c, d.replace(hour=h, minute=m))}
        out += sorted((t for t in ts if t <= now), reverse=True)
        if len(out) >= n:
            return out[:n]
    return out


SILENT_MIN_H = 6      # 실패·기록 없음 — 몇 분마다 도는 작업도 이만큼은 조용해야 알림
SILENT_WAIT_H = 24    # 마지막 결과가 성공(ok·skip)인 작업 — 하루 안쪽은 자리가 차서 밀린 것(12/23 헛경보 21개 중 13개: 아침 창·낮 밀림에 잠깐 못 돈 잦은 작업)
SILENT_AGAIN_D = 7    # 같은 작업만 남아 있으면 이 날마다 다시


def check_silent(hub, state, now, memo):
    """켜져 있는데 정시 칸 셋이 지나도록(주기의 3배 넘게) 성공이 없는 작업 — 모아서 하루 한 장(12/22 오퍼스 5.6 점검 나).
    '이미 됨'(skip)은 성공으로 친다. 상태가 아예 없는 새 작업은 watchdog이 처음 본 때부터 센다. memo = 지난번 알린 것(고쳐 씀)."""
    if not state or not glob.glob(os.path.join(state, 'state-*.json')):
        return None
    jobs = {j['name']: j for j in json.load(open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']}
    try:
        lanes = set(open(os.path.join(state, 'lanes.txt'), encoding='utf-8').read().split())
    except OSError:
        lanes = None
    sts = {}
    for p in glob.glob(os.path.join(state, 'state-*.json')):
        try:
            sts[os.path.basename(p)[6:-5]] = json.load(open(p, encoding='utf-8')).get('jobs') or {}
        except (OSError, ValueError, AttributeError):
            continue
    sys.path.insert(0, os.path.join(HUB0, 'core', 'tools'))
    first, bad = memo.setdefault('first', {}), []
    for n, j in jobs.items():
        if not j.get('enabled', True) or not j.get('cron') or j.get('once') or j.get('where', 'server') == 'cloud':
            continue
        seen = _ts(first.setdefault(n, now.isoformat(timespec='seconds')))
        lane = j.get('lane', 'main')
        s = sts.get(lane if lanes is None or lane in lanes else 'main', {}).get(n) or {}
        ok = _ts(s.get('last_ok')) or _ts(s.get('init')) or seen
        sl = last_slots(j, now)
        if n == 'watchdog':
            continue   # 이 검사가 도는 것 자체가 살아 있다는 뜻
        wait = SILENT_WAIT_H if s.get('last_ok') and s.get('last_status') in ('ok', 'skip') else SILENT_MIN_H
        if len(sl) == 4 and ok < sl[3] and now - ok > dt.timedelta(hours=wait):
            bad.append((n, f'{ok:%m-%d %H:%M}' if s.get('last_ok') else '없음', s.get('last_status') or '기록 없음'))
    names = [b[0] for b in bad]
    for n in [x for x in first if x not in jobs]:
        first.pop(n)
    told = memo.get('names', [])
    again = memo.get('at', '') <= (now - dt.timedelta(days=SILENT_AGAIN_D)).date().isoformat()
    tell = bool(set(names) - set(told)) or bool(names and again)
    if tell:
        memo.update(names=names, at=now.date().isoformat())
    else:
        memo['names'] = [n for n in told if n in names]   # 고쳐진 것은 지움 — 다시 멈추면 새로 알림
    return {'kind': '오래-성공없음', 'ok': not tell, 'urgent': False,
            'why': (f'켜져 있는데 정시 칸 셋이 지나도록 성공이 없는 작업 {len(bad)}개: ' + ', '.join(f'{n}(마지막 성공 {t}, 상태 {st})' for n, t, st in bad)) if bad else '이상 없음',
            'fix': '작업마다 core/ops/runner_log.jsonl의 마지막 실패 메모를 보고 고치거나, 더는 필요 없으면 enabled를 false로. 새로 멈춘 것이 있을 때만(그대로면 7일마다) 온다'}


def check_feeds(hub):
    """꺼지면 안 되는 자료 받기(feeds.json)가 꺼져 있나."""
    try:
        with open(os.path.join(hub, 'core', 'ops', 'fin_stop', 'feeds.json'), encoding='utf-8') as f:
            need = json.load(f)['jobs']
        with open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8') as f:
            on = {j['name'] for j in json.load(f)['jobs'] if j.get('enabled', True)}
    except (OSError, ValueError, KeyError) as e:
        return {'kind': '자료받기-꺼짐', 'ok': None, 'why': f'확인 못 함({type(e).__name__})'}
    off = [n for n in need if n not in on]
    return {'kind': '자료받기-꺼짐', 'ok': not off,
            'why': (f'꺼진 자료 받기 {len(off)}개: ' + ', '.join(f'{n}({need[n]})' for n in off)) if off else f'{len(need)}개 모두 켜져 있음',
            'fix': '되살리기 python3 core/tools/fin_stop.py on --names 이름. 석스님 말씀으로 끈 것이면 core/ops/fin_stop/feeds.json에서 그 줄을 지운다',
            'tell': '종류: 고장\n열쇠: feeds-off\n무엇: 금융 자료 받기가 꺼져 있습니다\n영향: 앱에 이 자료가 새로 들어오지 않습니다.\n' + '\n'.join(f'· {need[n]}' for n in off[:8])
                    + '\n하는 중: 30분마다 다시 켜졌는지 보고 있습니다.\n하실 일: 통합 전략팀 채팅에 "자료 받기 다시 켜"라고 쓰시면 바로 켭니다.'}


def tell(hub, now, r, dry=False):
    """편지함은 늦게 읽히므로 텔레그램 중계로도 한 통(core/notify/out)."""
    p = os.path.join(hub, 'core', 'notify', 'out', now.strftime('%Y%m%d-%H%M') + f'-{r["kind"]}.md')
    if not dry:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(r['tell'] + '\n')
    return p


def check_deferred(state, now):
    """아침 창에서 끊겨 미뤄진 큰 작업 — 실패로 세지 않아 알림이 없던 것(12/22). 작업마다 하루 한 장."""
    out = {}
    for r in _log_rows(state, now) if state else []:
        if r.get('deferred') and str(r.get('start'))[:10] == now.date().isoformat():
            out[r['job']] = {'kind': f'미룸-{r["job"]}', 'ok': False, 'urgent': False,
                             'why': f'{r["job"]}이(가) {str(r["start"])[11:16]}에 시작해 {round((r.get("sec") or 0) / 60)}분 만에 아침 창 한도로 끊기고 {str(r.get("retry_at"))[11:16]}로 미뤄짐',
                             'fix': '되풀이되면 그 작업이 오래 걸리는 까닭을 본다. 그때까지는 앞 회차 자료가 쓰인다'}
    return list(out.values())


def letter(hub, now, r, dry=False):
    box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    os.makedirs(box, exist_ok=True)
    p = os.path.join(box, now.strftime('%Y%m%d-%H%M') + f'-감시-{r["kind"]}.md')
    body = (f'# 생존 감시 — {r["kind"]} 멈춤 의심\n\n- 보낸 곳: 서버(watchdog)\n- 받는 곳: hq\n- 급함: {"즉시" if r.get("urgent", True) else "다음 정기"}\n- 종류: 경보\n'
            f'- 본 것: {r["why"]}\n- 할 일: {r.get("fix", "")}\n- 같은 일은 하루 한 장 — 고쳐지면 감시가 조용해진다(core/tools/watchdog.py).\n')
    if not dry:
        open(p, 'w', encoding='utf-8').write(body)
    return p


def stopped_jobs(hub):
    """금융 멈춤 표시(fin_stop, core/tools/fin_stop.py)가 붙은 작업 이름."""
    try:
        with open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8') as f:
            return {j['name'] for j in json.load(f)['jobs'] if j.get('fin_stop')}
    except (OSError, ValueError, KeyError):
        return set()


def run(hub=HUB0, state=None, now=None, dry=False, cards_fn=None, ledger=None):
    now = now or dt.datetime.now(KST)
    sp = os.path.join(state, 'watchdog.json') if state else None
    st = {}
    if sp and os.path.exists(sp):
        try:
            st = json.load(open(sp, encoding='utf-8'))
        except ValueError:
            st = {}
    today = now.date().isoformat()
    off = stopped_jobs(hub)   # 12/28 금융 멈춤 — 일부러 끈 작업의 결과가 없다고 전략실을 부르지 않는다
    res = [f() for job, f in (('thesis-cards', lambda: check_cards(hub, now)), ('digest-build', lambda: check_digest(now, cards_fn)),
                              ('fusion-score', lambda: check_score(hub, now)), ('', lambda: check_agent_tasks(hub, now)),
                              ('wealth-council-gemini', lambda: check_council(ledger, now))) if job not in off]
    try:
        res += check_slots(hub, state, now, dry)
    except Exception as e:  # noqa: BLE001 — 칸 점검이 깨져도 앞 감시 편지는 나가게
        res.append({'kind': '안돔', 'ok': None, 'why': f'확인 못 함({type(e).__name__})'})
    try:
        memo = json.loads(json.dumps(st.get('_silent') or {}))
        r = check_silent(hub, state, now, memo)
        res += ([r] if r else []) + check_deferred(state, now)
        if r:
            st['_silent'] = memo
    except Exception as e:  # noqa: BLE001
        res.append({'kind': '오래-성공없음', 'ok': None, 'why': f'확인 못 함({type(e).__name__})'})
    res.append(check_feeds(hub))
    sent = []
    for r in res:
        if r['ok'] is False:
            box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
            dup = st.get(r['kind']) == today or glob.glob(os.path.join(box, now.strftime('%Y%m%d') + f'-*-감시-{r["kind"]}.md')) \
                or glob.glob(os.path.join(box, 'done', now.strftime('%Y%m%d') + f'-*-감시-{r["kind"]}.md'))
            if not dup:
                sent.append(letter(hub, now, r, dry))
                if r.get('tell'):
                    tell(hub, now, r, dry)
                st[r['kind']] = today
        elif r['ok'] is True and r['kind'] in st:
            st.pop(r['kind'], None)
    if sp and not dry:
        os.makedirs(state, exist_ok=True)
        json.dump(st, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    for r in res:
        print(f"{r['kind']}: {'정상' if r['ok'] else ('확인 못 함' if r['ok'] is None else '이상')} — {r['why']}")
    for s in sent:
        print('편지', s)
    return res, sent


def selftest():
    import tempfile
    hub = tempfile.mkdtemp()
    stdir = tempfile.mkdtemp()
    os.makedirs(os.path.join(hub, 'core', 'thesis'))
    os.makedirs(os.path.join(hub, 'core', 'fusion'))
    now = dt.datetime(2026, 12, 9, 10, 23, tzinfo=KST)
    json.dump({'axes': {'ai': {'made': '2026-12-09T06:46+09:00'}, 'semi': {'made': '2026-12-09T06:46+09:00'}}},
              open(os.path.join(hub, 'core', 'thesis', 'status.json'), 'w'))
    json.dump({'updated': '2026-12-08', 'last_ok': '2026-12-08T23:41+09:00'}, open(os.path.join(hub, 'core', 'fusion', 'scorecard.json'), 'w'))
    good = lambda since: [{'id': 'c1'}]
    res, sent = run(hub, stdir, now, cards_fn=good)
    assert all(r['ok'] for r in res[:3]) and not sent, res
    # 카드 6일 멈춤 · 소화 0장 · 성적표 이틀 전
    json.dump({'axes': {'ai': {'made': '2026-12-03T06:46+09:00'}}}, open(os.path.join(hub, 'core', 'thesis', 'status.json'), 'w'))
    json.dump({'updated': '2026-12-07'}, open(os.path.join(hub, 'core', 'fusion', 'scorecard.json'), 'w'))
    res, sent = run(hub, stdir, now, cards_fn=lambda since: [])
    assert [r['ok'] for r in res[:3]] == [False, False, False] and len(sent) == 3, (res, sent)
    assert '144시간' in res[0]['why'] or '148시간' in res[0]['why'] or '시간 전' in res[0]['why']
    res, sent = run(hub, stdir, now + dt.timedelta(hours=1), cards_fn=lambda since: [])
    assert sent == [], '같은 날 두 번째 편지 없음'
    res, sent = run(hub, stdir, now + dt.timedelta(days=1), cards_fn=lambda since: [])
    assert len(sent) == 3, '다음 날 다시'
    # 새벽 01시엔 그제 성적표면 정상(23:40 회차 늦게 줍기 03:00까지)
    assert expected_score_day(dt.datetime(2026, 12, 10, 1, 0, tzinfo=KST)).isoformat() == '2026-12-08'
    assert expected_score_day(dt.datetime(2026, 12, 10, 3, 30, tzinfo=KST)).isoformat() == '2026-12-09'
    txt = open(sent[0], encoding='utf-8').read()
    assert '급함: 즉시' in txt and '받는 곳: hq' in txt
    assert check_digest(now, None)['ok'] in (None, True, False)
    # 12/14 H9 — 발행 없는 회차(토 pm·일 am/pm·월 am)만 낀 24시간은 0장이어도 경보 없음
    sun = dt.datetime(2026, 12, 13, 8, 23, tzinfo=KST)   # 토 08:23~일 08:23: 토 pm·일 am 모두 none
    mon = dt.datetime(2026, 12, 14, 8, 23, tzinfo=KST)   # 일 pm·월 am none
    for t in (sun, mon):
        r = check_digest(t, lambda since: [])
        assert r['ok'] is None and '발행 있는 소화 회차 없음' in r['why'], r
    assert check_digest(dt.datetime(2026, 12, 14, 19, 23, tzinfo=KST), lambda since: [])['ok'] is False, '월 pm은 셈'
    assert check_digest(dt.datetime(2026, 12, 12, 7, 23, tzinfo=KST), lambda since: [])['ok'] is False, '토 am은 셈'
    # 12/15 ④ 외부 자리 — 요청 대기 + 6시간 조용 = 경보, 결과 최근이면 정상, 막 들어온 요청은 셈 안 함
    led = tempfile.mkdtemp()
    rq, out = os.path.join(led, 'wealth', 'council-req'), os.path.join(led, 'wealth', 'council-out')
    os.makedirs(rq); os.makedirs(out)
    t0 = dt.datetime(2026, 12, 15, 7, 23, tzinfo=KST)
    json.dump({'id': '20261215-0645-가-gem', 'at': '2026-12-15T06:45+09:00'}, open(os.path.join(rq, '20261215-0645-가-gem.json'), 'w'))
    json.dump({'id': '20261211-x', 'at': '2026-12-11T23:24+09:00'}, open(os.path.join(out, '20261211-x.gemini.json'), 'w'))
    json.dump({'last_run': '2026-12-11T23:24+09:00'}, open(os.path.join(out, '_state.json'), 'w'))
    r = check_council(led, t0)
    assert r['ok'] is False and '1건' in r['why'] and '가-gem' not in r['why'], r
    assert check_council(led, dt.datetime(2026, 12, 15, 7, 0, tzinfo=KST))['ok'] is True, '15분 된 요청은 아직'
    json.dump({'id': '20261215-0645-가-gem', 'at': '2026-12-15T07:10+09:00'}, open(os.path.join(out, '20261215-0645-가-gem.gemini.json'), 'w'))
    assert check_council(led, t0)['ok'] is True
    assert check_council(None, t0)['ok'] is None
    os.remove(os.path.join(out, '20261215-0645-가-gem.gemini.json'))
    json.dump({'id': '20261215-0645-가-gem'}, open(os.path.join(rq, '20261215-0645-가-gem.json'), 'w'))
    assert check_council(led, t0)['ok'] is False, 'at 없으면 id 앞머리 시각'
    hub2 = tempfile.mkdtemp()
    os.makedirs(os.path.join(hub2, 'core', 'agents', 'tasks', 'req')); os.makedirs(os.path.join(hub2, 'core', 'agents', 'tasks', 'out'))
    json.dump({'id': 'q1', 'at': '2026-12-15T00:00+09:00'}, open(os.path.join(hub2, 'core', 'agents', 'tasks', 'req', 'q1.json'), 'w'))
    assert check_agent_tasks(hub2, dt.datetime(2026, 12, 15, 7, 0, tzinfo=KST))['ok'] is None, '아침 창은 셈 안 함'
    assert check_agent_tasks(hub2, dt.datetime(2026, 12, 15, 9, 23, tzinfo=KST))['ok'] is False
    # 12/30 ⑥ 자료 받기가 꺼지면 편지와 텔레그램 한 통, 켜면 조용
    hub6, st6 = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(hub6, 'core', 'runner')); os.makedirs(os.path.join(hub6, 'core', 'ops', 'fin_stop'))
    json.dump({'jobs': {'prices-daily': '미국 종가', 'x': '없는 작업'}}, open(os.path.join(hub6, 'core', 'ops', 'fin_stop', 'feeds.json'), 'w'))
    jp6 = os.path.join(hub6, 'core', 'runner', 'jobs.json')
    json.dump({'jobs': [{'name': 'prices-daily', 'enabled': False}]}, open(jp6, 'w'))
    for k in (0, 1):
        run(hub6, st6, now + dt.timedelta(hours=k), cards_fn=good)
    out6 = glob.glob(os.path.join(hub6, 'core', 'notify', 'out', '*자료받기*'))
    assert len(out6) == 1 and '미국 종가' in open(out6[0], encoding='utf-8').read(), '하루 한 통'
    json.dump({'jobs': [{'name': 'prices-daily'}, {'name': 'x'}]}, open(jp6, 'w'))
    assert check_feeds(hub6)['ok'] is True and check_feeds(HUB0)['ok'] is True
    # 12/22 ⑤ 정시 칸 안 돔 — 12/22 brain-imp 재현: 05:42·05:47이 시작조차 안 함 → 한 줄 + 편지 한 장, 되풀이 없음
    hub3, st3 = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(hub3, 'core', 'runner')); os.makedirs(os.path.join(st3, 'log'))
    jb = {'name': 'b', 'cron': ['42 5 * * 2-6', '47 5 * * 2-6'], 'late_ok_min': 13, 'miss_alert': True}
    json.dump({'jobs': [jb, {'name': 'c', 'cron': ['0 5 * * *']}]}, open(os.path.join(hub3, 'core', 'runner', 'jobs.json'), 'w'))
    lg = os.path.join(st3, 'log', '2026-12-22.jsonl')
    t6 = dt.datetime(2026, 12, 22, 6, 23, tzinfo=KST)
    assert check_slots(hub3, st3, t6.replace(hour=5, minute=53))[0]['ok'] is True, '아직 늦음 한도 안'
    r = check_slots(hub3, st3, t6)
    assert len(r) == 1 and r[0]['ok'] is False and '05:42' in r[0]['why'] and '05:47' in r[0]['why'], r
    assert len(open(lg, encoding='utf-8').readlines()) == 2
    assert check_slots(hub3, st3, t6 + dt.timedelta(minutes=30))[0]['ok'] is False and len(open(lg, encoding='utf-8').readlines()) == 2, '같은 칸은 한 줄만'
    open(lg, 'w').write(json.dumps({'job': 'b', 'start': '2026-12-22T05:48:00+09:00', 'status': 'ok'}) + '\n')
    assert check_slots(hub3, st3, t6)[0]['ok'] is True, '뒤 칸이 메움'
    os.remove(lg)
    json.dump({'jobs': {'b': {'last_start': '2026-12-22T05:49:00+09:00'}}}, open(os.path.join(st3, 'state-quick.json'), 'w'))
    assert check_slots(hub3, st3, t6)[0]['ok'] is True, '도는 중이면 상태로 봄'
    # 12/22 ⑥ 오래 성공 없음 — 지금 줄의 상태만, 새 이름이 있을 때만, 새 작업은 처음 본 때부터
    hub4, st4 = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(hub4, 'core', 'runner')); os.makedirs(os.path.join(st4, 'log'))
    J = lambda n, c, **k: dict({'name': n, 'cron': [c]}, **k)
    json.dump({'jobs': [J('d', '30 6 * * *'), J('wk', '0 9 * * 1'), J('off', '30 6 * * *', enabled=False), J('new', '30 6 * * *'), J('q', '*/2 * * * *'), J('mv', '30 6 * * *', lane='x')]},
              open(os.path.join(hub4, 'core', 'runner', 'jobs.json'), 'w'))
    S = lambda d: {'last_ok': d + 'T06:31:00+09:00', 'last_status': 'fail'}
    json.dump({'jobs': {'d': S('2026-12-18'), 'wk': S('2026-12-07'), 'off': S('2026-12-01'), 'q': S('2026-12-22'), 'mv': S('2026-12-01')}}, open(os.path.join(st4, 'state-main.json'), 'w'))
    json.dump({'jobs': {'mv': S('2026-12-22')}}, open(os.path.join(st4, 'state-x.json'), 'w'))
    t7, memo = dt.datetime(2026, 12, 22, 10, 23, tzinfo=KST), {}
    r = check_silent(hub4, st4, t7, memo)
    assert r['ok'] is False and memo['names'] == ['d'], (r, memo)
    assert check_silent(hub4, st4, t7 + dt.timedelta(hours=1), memo)['ok'] is True, '같은 것은 되풀이 안 함'
    r = check_silent(hub4, st4, t7 + dt.timedelta(days=5), memo)
    assert r['ok'] is False and set(memo['names']) == {'d', 'new', 'q', 'mv'}, memo
    # 12/23 헛경보 — 마지막이 성공이면 하루까지는 밀린 것, 실패면 6시간, watchdog 자신은 안 셈
    hub5, st5 = tempfile.mkdtemp(), tempfile.mkdtemp()
    os.makedirs(os.path.join(hub5, 'core', 'runner'))
    json.dump({'jobs': [J('late', '*/2 * * * *'), J('skp', '*/10 * * * *'), J('bad', '*/2 * * * *'), J('watchdog', '23,53 * * * *')]}, open(os.path.join(hub5, 'core', 'runner', 'jobs.json'), 'w'))
    S5 = lambda x: {'last_ok': '2026-12-23T04:28:00+09:00', 'last_status': x}
    json.dump({'jobs': {'late': S5('ok'), 'skp': S5('skip'), 'bad': S5('fail'), 'watchdog': S5('ok')}}, open(os.path.join(st5, 'state-main.json'), 'w'))
    t8, memo = dt.datetime(2026, 12, 23, 14, 40, tzinfo=KST), {}
    assert check_silent(hub5, st5, t8, memo)['ok'] is False and memo['names'] == ['bad'], memo
    check_silent(hub5, st5, t8 + dt.timedelta(hours=15), memo)
    assert set(memo['names']) == {'bad', 'late', 'skp'}, '하루가 넘으면 진짜 멈춤으로 봄'
    with open(os.path.join(st4, 'log', '2026-12-22.jsonl'), 'w') as f:
        f.write(json.dumps({'job': 'd', 'start': '2026-12-22T06:38:00+09:00', 'sec': 1800, 'status': 'fail', 'deferred': True, 'retry_at': '2026-12-22T08:45+09:00'}) + '\n')
    res, sent = run(hub4, st4, t7, cards_fn=good)
    txt = [open(p, encoding='utf-8').read() for p in sent if '미룸-d' in p]
    assert len(txt) == 1 and '08:45로 미뤄짐' in txt[0] and '급함: 다음 정기' in txt[0], sent
    assert not run(hub4, st4, t7 + dt.timedelta(minutes=30), cards_fn=good)[1], '하루 한 장'
    print('watchdog selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        selftest()
    elif a[:1] == ['run']:
        g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
        nw = _ts(g('--now')) if g('--now') else None
        run(g('--hub', HUB0), g('--state'), nw, '--dry' in a, ledger=g('--ledger'))
    else:
        print(__doc__)
