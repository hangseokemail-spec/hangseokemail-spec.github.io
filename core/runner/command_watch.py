#!/usr/bin/env python3
"""지휘 우편함 b-duet 깨우기 — signal_watch.py 가 부른다(2026-12-12 석스님 "지휘 우편함 자동화를 지금 바로 끝내 줘").

비공개 seoks-ledger `command/b-duet/inbox/*.md` 중 `상태: 새편지`인 편지가 있으면
board.json `agents.b-duet.routine`(계정 B 듀엣 루틴 「지휘 편지 확인」)을 fire API로 한 번 깨운다.
  · 토큰: 서버 비밀값 `SIG_TOKEN_bduet`(board.json `agents.b-duet.token_name`). 없으면 부르지 않고 한 줄 기록만 — 루틴의 3시간 정기가 줍는다.
  · 편지 하나는 한 번만 부른다(서버 장부 state/command_fired.json). 같은 루틴은 10분에 한 번, 하루 12번까지.
  · 401·403·404·400이면 다시 부르지 않고 허브 core/signal/hq/inbox/ 에 실패 편지(편지 이름·내용 없이 — 공개 허브라서).
  · outbox/<id>.md 가 이미 있거나 상태가 새편지가 아니면 부르지 않는다.
편지 내용은 출력·기록하지 않는다(경로·상태만). 토큰 값도 마찬가지.
  · 12/20 보고길 덧붙임(ai-link): 루틴 번호·토큰이 없거나 4xx(12/12부터 401)면 3시간 정기를 기다리지 않고
    허브 core/b/inbox/ 에 '대신 줍기' 일감 한 장(편지 이름·내용 없이 장 수만) → 같은 signal-watch가 다음 차례에
    B 즉시 루틴(SIG_TOKEN_b, 살아 있음)을 깨운다. B 즉시는 장부를 붙여 새편지를 b-duet 규칙대로 처리. 상태 줄(가져감)로 겹침을 막는다.
  · 12/23 묵은 편지(전략실 1007-4): b-duet 말고 다른 동료(지메일로 받는 dot·muse·pickle·vooy 등) 편지가 '새편지'인 채
    답 기록(outbox) 없이 48시간 지나면 장 수만 hq에 한 장. 같은 편지로 두 번 알리지 않는다(state/command_stale.json).
"""
import datetime as dt, glob, json, os, re

KST = dt.timezone(dt.timedelta(hours=9))
AGENT = 'b-duet'
GAP_MIN = 10
DAY_CAP = 12


def _jload(p, d):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _state_of(path):
    try:
        head = open(path, encoding='utf-8', errors='replace').read(1500)
    except OSError:
        return ''
    m = re.search(r'^\s*-?\s*상태\s*:\s*(\S+)', head, re.M)
    return m.group(1) if m else ''


def candidates(ledger):
    """(경로, id) — 새편지이고 결과가 아직 없는 b-duet 편지."""
    out = []
    if not ledger or not os.path.isdir(os.path.join(ledger, 'command')):
        return out
    for fp in sorted(glob.glob(os.path.join(ledger, 'command', AGENT, 'inbox', '*.md'))):
        lid = os.path.basename(fp)[:-3]
        if lid.lower() == 'readme':
            continue
        if os.path.exists(os.path.join(ledger, 'command', AGENT, 'outbox', lid + '.md')):
            continue
        if _state_of(fp) in ('새편지', ''):   # 상태 줄을 빠뜨린 편지도 새 편지로(12/22 — 영영 안 보이던 것)
            out.append((fp, lid))
    return out


def _cfg(ledger):
    b = _jload(os.path.join(ledger, 'command', 'board.json'), {}) or {}
    a = (b.get('agents') or {}).get(AGENT) or {}
    return a.get('routine') or '', a.get('token_name') or 'SIG_TOKEN_bduet'


def _token(name):
    for c in (name, name.upper(), name.lower()):
        if os.environ.get(c):
            return os.environ[c]
    return None


def _book(state):
    return os.path.join(state, 'command_fired.json')


def _open_job(hub, now):
    """아직 아무도 안 잡은 듀엣 대신줍기 일감(처리 줄 없음, 살아 있는 선점 없음)의 이름, 없으면 ''.

    일감은 '그때 새편지인 것 전부'를 하라는 뜻이라 안 잡힌 한 장이면 넉넉하다. 이미 잡힌 일감은 편지함을 벌써 읽었을 수
    있어 치지 않는다(새 편지가 빠지지 않게)."""
    for p in sorted(glob.glob(os.path.join(hub, 'core', 'b', 'inbox', '*-b듀엣편지-대신줍기.md')), reverse=True):
        try:
            text = open(p, encoding='utf-8').read()
        except OSError:
            continue
        if re.search(r'^\s*(?:[-*>]\s*)?\**처리\**\s*:', text, re.M):
            continue
        name = os.path.basename(p)[:-3]
        c = _jload(os.path.join(hub, 'core', 'claims', f'b-{name}.json'), {}) or {}
        try:
            if dt.datetime.fromisoformat(c['until']) > now:
                continue
        except (KeyError, TypeError, ValueError):
            pass
        return name
    return ''


def _handoff(hub, now, n, why, say):
    """b-duet 루틴을 못 깨울 때 B 즉시 일감으로 넘김(공개 허브 — 편지 이름·내용 없이 장 수·까닭만)."""
    if not hub:
        return False
    if _open_job(hub, now):   # 12/31 편지마다 한 장씩 생겨 즉시 회차 셋이 같은 편지함을 열었다
        say(f'지휘 우편함: b-duet 못 깨움({why}) — 안 잡힌 일감이 이미 있어 새로 만들지 않음({n}장도 그 일감이 함께)')
        return True
    p = os.path.join(hub, 'core', 'b', 'inbox', f'{now:%Y%m%d-%H%M}-b듀엣편지-대신줍기.md')
    if os.path.exists(p):
        return True
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(
        '# b-duet 지휘 편지 대신 줍기(서버 signal-watch 자동)\n'
        '- 보낸 곳: 서버 signal-watch(command_watch.py)\n- 할 때: 바로\n- 급함: 즉시\n'
        '- 실행: B만(비공개 장부 seoks-ledger를 add_repo로 붙일 수 있는 즉시 회차)\n- 모델: work\n- 상한: 계정 B 사용량 약 3% 안\n'
        '- 결과 둘 곳: 장부 command/b-duet/outbox/<id>.md(b-duet 규칙 그대로) · 허브엔 장 수·상태만\n'
        f'- 할 일: 장부 command/b-duet/inbox/ 에 상태 \'새편지\' 편지 {n}장이 있는데 b-duet 루틴 「지휘 편지 확인」을 못 깨움({why}). '
        '장부를 붙여 command/README.md·NOTICES.md 계정 B 듀엣 절대로 아직 \'새편지\'인 것만(이미 가져감·끝남이면 건너뜀) 상태를 \'가져감\'으로 바꾸고 처리, '
        '결과를 outbox/<id>.md에. 작업실 한 줄은 curl이 403이면 `python3 core/workroom/beat.py cb start|done|wait "<할 일만>" --project "지휘 편지 확인" --push`.\n'
        '- 지킬 것: 편지 이름·내용·종목·가족 내용을 허브(결과 편지 포함)에 쓰지 않음. 키·토큰 어디에도 안 씀.\n- 예약 만들기: 없음\n')
    say(f'지휘 우편함: b-duet 못 깨움({why}) — B 즉시 일감으로 넘김 {n}장')
    return True


STALE_H = 48


def stale(ledger, now):
    """{동료: [id…]} — 답 기록 없이 48시간 넘게 '새편지'인 편지. 보낸 때는 파일 이름 앞 YYYYMMDD-HHMM."""
    out = {}
    for fp in sorted(glob.glob(os.path.join(ledger or '', 'command', '*', 'inbox', '*.md'))):
        who = fp.split(os.sep)[-3]
        lid = os.path.basename(fp)[:-3]
        m = re.match(r'(\d{8}-\d{4})', lid)
        if who == AGENT or not m or _state_of(fp) != '새편지':
            continue
        if os.path.exists(os.path.join(ledger, 'command', who, 'outbox', lid + '.md')):
            continue
        try:
            at = dt.datetime.strptime(m.group(1), '%Y%m%d-%H%M').replace(tzinfo=KST)
        except ValueError:
            continue
        if (now - at).total_seconds() > STALE_H * 3600:
            out.setdefault(who, []).append(lid)
    return out


def stale_new(ledger, state, now):
    """아직 안 알린 묵은 편지가 있으면 지금 묵은 것 전부, 없으면 {}."""
    seen = set(_jload(os.path.join(state, 'command_stale.json'), []) or [])
    cur = stale(ledger, now)
    return cur if any(f'{w}/{i}' not in seen for w, v in cur.items() for i in v) else {}


def stale_notice(ledger, state, hub, now, dry=False, say=print):
    cur = stale_new(ledger, state, now)
    if not cur or not hub:
        return
    n = sum(len(v) for v in cur.values())
    say(f'지휘 우편함: 48시간 넘게 답 없는 동료 편지 {n}장')
    if dry:
        return
    p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-지휘우편함-묵은편지.md')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(f'# 답 없는 동료 편지 {n}장\n- 보낸 곳: 서버 signal-watch(지휘 우편함)\n- 받는 곳: hq\n- 급함: 다음 정기\n- 종류: 알림\n'
                f'- {STALE_H}시간 넘게 \'새편지\'이고 답 기록이 없는 편지: ' + ' · '.join(f'{w} {len(v)}장' for w, v in sorted(cur.items())) + '\n'
                '- 할 일: 장부 command/<동료>/inbox/에서 아직 필요한 것만 다시 보내고, 때가 지난 것은 상태를 \'끝남\'으로 닫는다. '
                '내용은 비공개라 여기 적지 않음. 같은 편지로 다시 알리지 않는다.\n')
    _save(os.path.join(state, 'command_stale.json'), state, sorted(f'{w}/{i}' for w, v in cur.items() for i in v))


def todo(ledger, state):
    """idle용: 아직 부르지도 넘기지도 않은 새편지가 있으면 True(토큰이 없어도 B 즉시로 넘기므로)."""
    rid, tname = _cfg(ledger) if ledger else ('', '')
    seen = _jload(_book(state), {}) or {}
    if ledger and stale_new(ledger, state, dt.datetime.now(KST)):
        return True
    return any(lid not in seen for _, lid in candidates(ledger))


def run(ledger, state, hub, now, fire, dry=False, say=print):
    """signal_watch.run 끝에서 부름. fire(rid, token, text) → (code, body, retry_after)."""
    if not ledger or not os.path.isdir(os.path.join(ledger, 'command')):
        return
    try:
        stale_notice(ledger, state, hub, now, dry, say)
    except Exception as e:   # 알림이 틀려도 깨우기는 그대로
        say(f'지휘 우편함: 묵은 편지 보기 실패 {type(e).__name__}')
    cands = candidates(ledger)
    if not cands:
        return
    rid, tname = _cfg(ledger)
    tok = _token(tname)
    bp = _book(state)
    seen = _jload(bp, {}) or {}
    new = [(fp, lid) for fp, lid in cands if lid not in seen]
    if not new:
        return
    ids = [lid for _, lid in new]
    at = now.isoformat(timespec='seconds')
    if not rid or not tok:
        why = 'board.json 루틴 번호 없음' if not rid else f'{tname} 없음'
        if not dry and _handoff(hub, now, len(ids), why, say):
            for lid in ids:
                seen[lid] = {'at': at, 'result': 'handoff', 'why': why}
            _save(bp, state, seen)
        else:
            say(f'지휘 우편함: b-duet 새편지 {len(new)}장 — {why}, 루틴 정기(3시간)가 가져감')
        return
    fired = [dt.datetime.fromisoformat(v['at']) for v in seen.values() if v.get('result') == 'fired' and v.get('at')]
    today = sum(1 for t in fired if t.date() == now.date())
    last = max(fired, default=None)
    if today >= DAY_CAP:
        say(f'지휘 우편함: 오늘 {today}번 깨움 — 상한, 루틴 정기가 가져감')
        return
    if last and (now - last).total_seconds() < GAP_MIN * 60:
        say(f'지휘 우편함: {GAP_MIN}분 안에 이미 깨움 — 다음 차례에')
        return
    text = ('[지휘 편지] seoks-ledger command/b-duet/inbox/ 에 상태 "새편지" 편지 %d장: %s\n'
            '지휘 규칙(command/README.md·NOTICES.md 계정 B 듀엣 절)대로 새편지만 가져가 처리하고 결과를 command/b-duet/outbox/<id>.md에 쓰세요.'
            % (len(ids), ', '.join('command/b-duet/inbox/%s.md' % i for i in ids)))[:4000]
    if dry:
        say(f'[시험] 지휘 우편함: 루틴 {rid} 부를 편지 {len(ids)}장')
        return
    code, d, _ = fire(rid, tok, text)
    if code in (500, 502, 503, 504, 0, 429):
        code, d, _ = fire(rid, tok, text)
    if 200 <= code < 300:
        for lid in ids:
            seen[lid] = {'at': at, 'result': 'fired', 'session': d.get('claude_code_session_url', '')}
        say(f'지휘 우편함: b-duet 루틴 깨움({len(ids)}장, 코드 {code})')
    elif code in (400, 401, 403, 404):
        handed = _handoff(hub, now, len(ids), f'토큰 거절 코드 {code}', say)
        for lid in ids:
            seen[lid] = {'at': at, 'result': 'handoff' if handed else 'failed', 'code': code}
        say(f'지휘 우편함: b-duet 루틴 깨우기 실패 코드 {code} — 다시 부르지 않음, hq 편지(하루 한 번)')
        today_fail = glob.glob(os.path.join(hub or '', 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d}-*-지휘우편함-깨우기실패.md'))
        if hub and not today_fail:
            p = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-지휘우편함-깨우기실패.md')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(
                '보낸 곳: 서버 signal-watch(지휘 우편함)\n받는 곳: hq\n급함: 다음 정기\n종류: 실패\n'
                f'- 할 일: 계정 B 듀엣 루틴 「지휘 편지 확인」을 깨우지 못함 — 코드 {code}. 토큰 {tname}(계정 B 루틴 페이지에서 새로 만들어 '
                f'sudo seoks-secret {tname})과 board.json agents.b-duet.routine 을 확인. 그동안 루틴 3시간 정기가 가져감.\n'
                f'- 토큰 모양(값 아님): 길이 {len(tok)}자, 앞 7자 {"sk-ant-" if tok.startswith("sk-ant-") else "다름"}, '
                f'공백·따옴표·Bearer 글자 {"있음" if (tok != tok.strip() or "Bearer" in tok or chr(34) in tok or chr(39) in tok or " " in tok) else "없음"}.\n')
    else:
        say(f'지휘 우편함: b-duet 루틴 깨우기 일시 실패 코드 {code} — 다음 차례에 다시')
        return
    _save(bp, state, seen)


def _save(bp, state, seen):
    os.makedirs(state, exist_ok=True)
    tmp = bp + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(seen, f, ensure_ascii=False, indent=1)
    os.replace(tmp, bp)
