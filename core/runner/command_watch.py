#!/usr/bin/env python3
"""지휘 우편함 감시 — 비공개 seoks-ledger command/ 의 board.json(상태 장부)을 서버만 고친다.
주문 O-hq-지휘우편함(2026-12-12 선생님 지시서 20261212-0630-duet-에이전트-지휘-우편함-서버-연결). 표준 라이브러리만, 토큰 0(깨우기 호출만).

  command_watch.py run --ledger <seoks-ledger 체크아웃> [--dry] [--now ISO]

하는 일(command/README.md):
  1. 받는 곳 b-duet 편지가 '새편지'면 루틴(board.json agents.b-duet.routine)을 SIG_TOKEN_bduet 로 깨우고 상태를 '가져감'(기한 = 마감 또는 24시간)으로.
     토큰·루틴 번호가 없으면 건너뜀(다음 번에 다시 봄).
  2. 받는 곳 dot·muse·pickle(지메일 길) '새편지'는 Duet 쪽이 메일을 직접 보내므로 서버는 '가져감'으로만 적는다.
  3. '가져감'이 기한을 넘기면 풀어 '새편지'로(시도 +1, b-duet면 한 번 더 내보냄). 시도 2번 넘으면 '막힘'.
  4. outbox/<id>.md 가 생기고 첫 줄이 끝남·막힘·실패면 board를 그 상태로 고치고 PR 깨우기 댓글 한 줄(토큰 GH_TOKEN 이 있고 board wake_pr 가 있을 때만).
키·토큰 값은 출력·기록하지 않는다. command/ 내용은 공개 허브로 옮기지 않는다(건수·상태만 출력).
"""
import argparse, datetime as dt, json, os, re, subprocess, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
API = 'https://api.anthropic.com/v1/claude_code/routines/{rid}/fire'
BETA = 'experimental-cc-routine-2026-04-01'


def now(a):
    if a.now:
        t = dt.datetime.fromisoformat(a.now)
        return t if t.tzinfo else t.replace(tzinfo=KST)
    return dt.datetime.now(KST)


def parse_t(s):
    s = (s or '').strip().replace(' ', 'T')
    try:
        t = dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=KST)


def fire(rid, token, text):
    req = urllib.request.Request(API.format(rid=rid), data=json.dumps({'text': text}, ensure_ascii=False).encode(),
        method='POST', headers={'Authorization': 'Bearer ' + token, 'anthropic-version': '2023-06-01',
        'anthropic-beta': BETA, 'Content-Type': 'application/json', 'User-Agent': 'seoks-command-watch/1'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def pr_comment(board, text, dry):
    pr = board.get('wake_pr')
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not pr or not tok or dry:
        return False
    repo = board.get('wake_repo', 'hangseokemail-spec/seoks-ledger')
    req = urllib.request.Request(f'https://api.github.com/repos/{repo}/issues/{pr}/comments',
        data=json.dumps({'body': text}).encode(), method='POST',
        headers={'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', 'User-Agent': 'seoks-command-watch/1'})
    try:
        urllib.request.urlopen(req, timeout=20).read()
        return True
    except Exception:
        return False


def set_field(path, key, val):
    """편지 머리의 '키: 값' 줄을 고친다(없으면 그대로)."""
    if not os.path.exists(path):
        return
    s = open(path, encoding='utf-8').read()
    s2 = re.sub(rf'(?m)^{re.escape(key)}:.*$', f'{key}: {val}', s, count=1)
    if s2 != s:
        open(path, 'w', encoding='utf-8').write(s2)


def run(a):
    led = a.ledger
    bp = os.path.join(led, 'command', 'board.json')
    board = json.load(open(bp, encoding='utf-8'))
    t = now(a)
    changed, wake = [], []
    for L in board.get('letters', []):
        agent = L['to']
        inbox = os.path.join(led, 'command', agent, 'inbox', L['id'] + '.md')
        outbox = os.path.join(led, 'command', agent, 'outbox', L['id'] + '.md')
        st = L.get('status')
        # 4. 결과 줍기
        if st in ('새편지', '가져감') and os.path.exists(outbox):
            first = open(outbox, encoding='utf-8').readline().strip()
            if first in ('끝남', '막힘', '실패'):
                L.update(status=first, result=f'command/{agent}/outbox/{L["id"]}.md', done=t.isoformat(timespec='seconds'))
                set_field(inbox, '상태', first)
                wake.append(f'결과 도착: {agent} {L["id"]} {first}')
                changed.append(f'{L["id"]} → {first}')
                continue
        # 3. 선점 기한 풀기
        if st == '가져감':
            due = parse_t(L.get('claim_due'))
            if due and t > due:
                L['tries'] = L.get('tries', 1)
                if L['tries'] >= 2:
                    L['status'] = '막힘'
                    set_field(inbox, '상태', '막힘')
                    wake.append(f'막힘: {agent} {L["id"]} (선점 기한 두 번 넘김)')
                else:
                    L['status'] = '새편지'
                    L['tries'] += 1
                    set_field(inbox, '시도', str(L['tries']))
                    set_field(inbox, '상태', '새편지')
                changed.append(f'{L["id"]} 기한 지남 → {L["status"]}')
                st = L['status']
        # 1·2. 내보내기
        if st == '새편지':
            due = parse_t(L.get('due')) or t + dt.timedelta(hours=24)
            ag = board['agents'].get(agent, {})
            if ag.get('via') == 'ledger':
                rid = ag.get('routine')
                tn = ag.get('token_name') or 'SIG_TOKEN_bduet'
                tok = os.environ.get(tn) or os.environ.get(tn.upper())
                if not rid or not tok:
                    print(f'건너뜀: {L["id"]} — 루틴 번호 또는 {tn} 없음')
                    continue
                if a.dry:
                    print(f'(dry) 깨움: {agent} {L["id"]}')
                    continue
                code = fire(rid, tok, f'[지휘 편지] seoks-ledger command/{agent}/inbox/{L["id"]}.md — 상태를 먼저 보고 command/README.md대로 처리')
                if code not in (200, 201, 202):
                    print(f'깨우기 실패 코드 {code}: {L["id"]}')
                    continue
            L.update(status='가져감', claim_by='서버' if ag.get('via') == 'ledger' else 'Duet 지메일', claim_due=due.isoformat(timespec='seconds'))
            L['tries'] = L.get('tries', 0) + 1
            set_field(inbox, '상태', '가져감')
            set_field(inbox, '가져간 곳·기한', f'{L["claim_by"]} · {due.strftime("%Y-%m-%d %H:%M")}')
            set_field(inbox, '시도', str(L['tries']))
            changed.append(f'{L["id"]} → 가져감')
    if not changed:
        print('바뀐 것 없음')
        return 0
    board['updated'] = t.isoformat(timespec='seconds')
    print(f'바뀐 편지 {len(changed)}건: ' + '; '.join(c.split(' ')[0] + c[len(c.split(' ')[0]):] for c in changed))
    if a.dry:
        return 0
    json.dump(board, open(bp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    g = lambda *x: subprocess.run(['git', '-C', led, '-c', 'user.name=seoks-command-bot',
        '-c', 'user.email=seoks-command-bot@users.noreply.github.com', *x], capture_output=True, text=True)
    g('add', 'command')
    g('commit', '-m', f'지휘 우편함: 상태 장부 {len(changed)}건(서버 command-watch)')
    g('pull', '--rebase', '-q')
    r = g('push', '-q')
    if r.returncode:
        print('푸시 실패 — 다음 회차에 다시')
        return 1
    for w in wake:
        pr_comment(board, w, a.dry)
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['run'])
    p.add_argument('--ledger', required=True)
    p.add_argument('--dry', action='store_true')
    p.add_argument('--now')
    a = p.parse_args()
    sys.exit(run(a))


if __name__ == '__main__':
    main()
