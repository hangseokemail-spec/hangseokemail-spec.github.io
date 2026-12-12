#!/usr/bin/env python3
"""지휘 우편함 b-duet 깨우기 — signal_watch.py 가 부른다(2026-12-12 석스님 "지휘 우편함 자동화를 지금 바로 끝내 줘").

비공개 seoks-ledger `command/b-duet/inbox/*.md` 중 `상태: 새편지`인 편지가 있으면
board.json `agents.b-duet.routine`(계정 B 듀엣 루틴 「지휘 편지 확인」)을 fire API로 한 번 깨운다.
  · 토큰: 서버 비밀값 `SIG_TOKEN_bduet`(board.json `agents.b-duet.token_name`). 없으면 부르지 않고 한 줄 기록만 — 루틴의 3시간 정기가 줍는다.
  · 편지 하나는 한 번만 부른다(서버 장부 state/command_fired.json). 같은 루틴은 10분에 한 번, 하루 12번까지.
  · 401·403·404·400이면 다시 부르지 않고 허브 core/signal/hq/inbox/ 에 실패 편지(편지 이름·내용 없이 — 공개 허브라서).
  · outbox/<id>.md 가 이미 있거나 상태가 새편지가 아니면 부르지 않는다.
편지 내용은 출력·기록하지 않는다(경로·상태만). 토큰 값도 마찬가지.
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
        if _state_of(fp) == '새편지':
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


def todo(ledger, state):
    """idle용: 부를 편지가 있고 토큰·루틴이 있으면 True."""
    rid, tname = _cfg(ledger) if ledger else ('', '')
    if not rid or not _token(tname):
        return False
    seen = _jload(_book(state), {}) or {}
    return any(lid not in seen for _, lid in candidates(ledger))


def run(ledger, state, hub, now, fire, dry=False, say=print):
    """signal_watch.run 끝에서 부름. fire(rid, token, text) → (code, body, retry_after)."""
    if not ledger or not os.path.isdir(os.path.join(ledger, 'command')):
        return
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
    if not rid:
        say(f'지휘 우편함: b-duet 새편지 {len(new)}장 — board.json 루틴 번호 없음, 부르지 않음')
        return
    if not tok:
        say(f'지휘 우편함: b-duet 새편지 {len(new)}장 — {tname} 없음, 루틴 정기(3시간)가 가져감')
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
    ids = [lid for _, lid in new]
    text = ('[지휘 편지] seoks-ledger command/b-duet/inbox/ 에 상태 "새편지" 편지 %d장: %s\n'
            '지휘 규칙(command/README.md·NOTICES.md 계정 B 듀엣 절)대로 새편지만 가져가 처리하고 결과를 command/b-duet/outbox/<id>.md에 쓰세요.'
            % (len(ids), ', '.join('command/b-duet/inbox/%s.md' % i for i in ids)))[:4000]
    if dry:
        say(f'[시험] 지휘 우편함: 루틴 {rid} 부를 편지 {len(ids)}장')
        return
    code, d, _ = fire(rid, tok, text)
    if code in (500, 502, 503, 504, 0, 429):
        code, d, _ = fire(rid, tok, text)
    at = now.isoformat(timespec='seconds')
    if 200 <= code < 300:
        for lid in ids:
            seen[lid] = {'at': at, 'result': 'fired', 'session': d.get('claude_code_session_url', '')}
        say(f'지휘 우편함: b-duet 루틴 깨움({len(ids)}장, 코드 {code})')
    elif code in (400, 401, 403, 404):
        for lid in ids:
            seen[lid] = {'at': at, 'result': 'failed', 'code': code}
        say(f'지휘 우편함: b-duet 루틴 깨우기 실패 코드 {code} — 다시 부르지 않음, hq 편지')
        if hub:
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
    os.makedirs(state, exist_ok=True)
    tmp = bp + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(seen, f, ensure_ascii=False, indent=1)
    os.replace(tmp, bp)
