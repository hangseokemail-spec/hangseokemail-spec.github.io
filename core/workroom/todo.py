#!/usr/bin/env python3
"""상황실에 이 스레드의 이름을 한 번 알리고, 「석스님이 하실 일」에 한 줄 더하고 지우기(1/1 고침).

  python3 core/workroom/todo.py on "스레드 제목"   스레드를 시작할 때 한 번. 감시기가 함께 떠서, 그 뒤로는 일하는 중과 멈춤을 코드가 스스로 보낸다
  python3 core/workroom/todo.py off              일이 다 끝나 스레드를 닫을 때. 다시 일하면 저절로 다시 「하는 중」이 된다

석스님께 여쭙고 멈출 때는 아래 add를 쓴다. 답을 받아 다시 일하기 시작하면 그 줄은 저절로 빠지고, 이 스레드의 상태도 「석스님 기다림」으로 바뀐다.

  python3 core/workroom/todo.py add <번호> "석스님이 하실 일 한 줄" --why "왜 필요한지" --then "하시면 달라지는 것" --rec "우리 추천" [--url https://... 또는 --where "어디서 하는지"] [--check key:openai]
                                             새 번호면 석스님 텔레그램에도 이 내용이 바로 간다(core/notify/gate.py, 12/31). 그래서 셋을 꼭 적는다.
                                             같은 번호면 고쳐 쓴다. --keep-at을 붙이면 처음 적은 시각을 지킨다.
  python3 core/workroom/todo.py add <번호> "브로드컴 글 읽고 좋다고 하시거나 고칠 곳 말씀하시기" --day 2027-01-03 --url … --why … --then … --rec …
                                             그날만 보이는 일(1/1 석스님 "그 날짜 되어 글이 준비되면 바로 올려줘"). 미리 걸어 두면 그날 09:00에 저절로 상황실에 오르고
                                             텔레그램이 함께 간다. 09:00이 지나 걸면 바로 오른다. 마감은 14:00이고 제목 끝에 저절로 붙는다. 13:00까지 답이 없으면 한 번 더 알린다.
                                             때를 바꾸려면 --show 10:00 --until 16:00. 읽을거리처럼 승인할 것이 아니면 --board(상황실에만, 텔레그램은 안 감). 글이 다 된 뒤에만 건다. 답을 받으면 바로 done.
  python3 core/workroom/todo.py done <번호>     석스님이 하셨거나 필요 없어졌을 때
  python3 core/workroom/todo.py list

하셨는지 서버가 알 수 있는 일에는 --check를 꼭 붙인다. 1분 안에 저절로 빠진다(core/workroom/extra.py did()).
  key:<AI 통로의 번호>          그 키로 답이 오면 (openai, google, claude-a)
  wealth, wealth:one,council    자산관리사에 물어 답을 받으면(one 빠른 답, council 여럿이 의논)
  ask:<카드 번호>               상황실 카드에 답하시면
그 밖의 일은 석스님이 화면의 동그라미를 누르면 바로 빠진다. 그래도 하신 것을 알면 done을 부른다.

비공개 장부 seoks-ledger의 command/workroom/todo.json을 갈래와 PR로 고치고 바로 합친다(받아 둔 장부가 없어도 됨. 저장소가 안 열리면 add_repo로 붙인다).
끝난 일은 done을 부르는 즉시 빠진다. 사흘 동안 다시 적지 않은 줄은 화면에서 숨는다. 비밀값, 종목, 금액, 가족, 건강, 학생 이야기는 제목에 쓰지 않고 '자산관리사에서 확인할 것 하나'처럼 적는다.
"""
import argparse, datetime as dt, json, os, re, secrets, shutil, subprocess, sys, tempfile

REPO, F = 'hangseokemail-spec/seoks-ledger', 'command/workroom/todo.json'
ABOUT = '상황실 「석스님이 하실 일」. 허브 core/workroom/todo.py로 고친다'


def edit(items, cmd, i, t=None, url=None, at='', where=None, check=None, keep_at=False, more=None):
    """목록에서 번호 i를 더하거나(고쳐 쓰거나) 지운 새 목록. 고쳐 써도 자리는 그대로."""
    if cmd == 'done':
        return [x for x in items if x.get('id') != i]
    old = next((x for x in items if x.get('id') == i), None)
    if keep_at and old and old.get('at'):
        at = old['at']
    new = {'id': i, 't': t, **({'url': url} if url else {}), **({'where': where} if where else {}), **({'check': check} if check else {}), **(more or {}), 'at': at}
    return [new if x.get('id') == i else x for x in items] if old else items + [new]


def day(d, show, until, t):
    """그날 보일 때와 마감, 마감을 붙인 제목."""
    kst, d = dt.timezone(dt.timedelta(hours=9)), dt.date.fromisoformat(d)
    a, b = (dt.datetime.combine(d, dt.time.fromisoformat(x), kst) for x in (show, until))
    if a >= b:
        raise ValueError('보일 때가 마감보다 늦음')
    return {'show': a.isoformat(), 'until': b.isoformat()}, t if t.endswith('까지)') else f'{t} ({d.month}월 {d.day}일 {until}까지)'


CARD = os.path.expanduser('~/.seoks-thread.json')


def me():
    return re.sub(r'\W', '', re.sub(r'^(cse|session)_', '', os.environ.get('CLAUDE_CODE_REMOTE_SESSION_ID', '')))[:40]


def card(st, t=None):
    """이 스레드의 이름과 상태를 컨테이너에 적고, 감시기가 안 떠 있으면 띄운다(watch.py가 5초 안에 보낸다). 스레드가 아니면 아무것도 하지 않는다."""
    if not me():
        return False
    try:
        with open(CARD, encoding='utf-8') as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    old = old if old.get('sid') == me() else {}
    with open(CARD + '.new', 'w', encoding='utf-8') as f:
        json.dump({'sid': me(), 't': t or old.get('t') or '', 'st': st, 'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')}, f, ensure_ascii=False)
    os.replace(CARD + '.new', CARD)
    d = os.path.expanduser('~/.seoks-watch')   # 저장소 갈래를 바꿔도 감시기가 흔들리지 않게 따로 둔다
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'watch.py'), os.path.join(d, 'watch.py'))
    subprocess.Popen([sys.executable, os.path.join(d, 'watch.py'), 'loop', '--cloud', '--alone'], cwd=d, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return True


def run(*a, cwd=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=90)
    if r.returncode:
        raise RuntimeError(' '.join(a[:3]) + ': ' + (r.stderr or r.stdout).strip()[-300:])
    return r.stdout


def once(a, d):
    run('git', 'clone', '-q', '--depth', '1', '--filter=blob:none', '--no-checkout', f'https://github.com/{REPO}', d)
    run('git', 'sparse-checkout', 'set', '--no-cone', F, cwd=d); run('git', 'checkout', '-q', cwd=d)
    p = os.path.join(d, F)
    with open(p, encoding='utf-8') as f:
        old = json.load(f).get('items') or []
    if a.cmd == 'list':
        return '\n'.join(f"{x['id']}  {x['t']}  ({x['at'][5:16]})" for x in old) or '없음'
    new = edit(old, a.cmd, a.id, a.text, a.url, dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'), a.where, a.check, a.keep_at, {k: v for k, v in (('why', a.why), ('then', a.then), ('rec', a.rec), ('sid', me())) if v} | (a.when or {}) | ({'tel': False} if a.board else {}))
    if new == old:
        return '바뀐 것 없음'
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps({'about': ABOUT, 'items': new}, ensure_ascii=False, indent=1) + '\n')
    msg, br = f'상황실 하실 일 {"지움" if a.cmd == "done" else "적음"}: {a.id}', 'claude/todo-' + secrets.token_hex(4)
    run('git', '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com', 'commit', '-qam', msg, cwd=d)
    run('git', 'push', '-q', 'origin', 'HEAD:refs/heads/' + br, cwd=d)
    n = run('gh', 'api', f'repos/{REPO}/pulls', '-f', 'title=' + msg, '-f', 'head=' + br, '-f', 'base=main', '-f', 'body=core/workroom/todo.py가 올림', '-q', '.number').strip()
    try:
        run('gh', 'api', '-X', 'PUT', f'repos/{REPO}/pulls/{n}/merge', '-f', 'merge_method=squash')
    except RuntimeError:   # 다른 스레드와 겹쳐 못 합치면 새로 읽고 다시 한다. 못 쓰게 된 PR은 남기지 않는다
        run('gh', 'api', '-X', 'PATCH', f'repos/{REPO}/pulls/{n}', '-f', 'state=closed')
        raise
    return f'적음: {len(new)}줄'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['on', 'off', 'add', 'done', 'list', 'selftest']); p.add_argument('id', nargs='?'); p.add_argument('text', nargs='?'); p.add_argument('--url'); p.add_argument('--where'); p.add_argument('--check')
    p.add_argument('--why'); p.add_argument('--then'); p.add_argument('--rec')
    p.add_argument('--day', help='그날만 보이게. 2027-01-03'); p.add_argument('--show', default='09:00'); p.add_argument('--until', default='14:00')
    p.add_argument('--keep-at', action='store_true', help='같은 번호를 고쳐 쓸 때 처음 적은 시각 유지')
    p.add_argument('--board', action='store_true', help='상황실에만. 텔레그램으로는 보내지 않음')
    a = p.parse_args()
    a.when = None
    if a.cmd == 'selftest':
        L = edit(edit([], 'add', 'a', '가', at='1'), 'add', 'b', '나', 'https://x', '2')
        assert edit(L, 'add', 'a', '다', at='3', keep_at=True) == [dict(L[0], t='다'), L[1]]
        assert edit(L, 'add', 'a', '다', at='3')[0]['at'] == '3'
        assert edit(L, 'add', 'c', '다', at='3', keep_at=True)[-1]['at'] == '3'
        assert [x['t'] for x in edit(L, 'add', 'a', '다', at='3')] == ['다', '나'] and edit(L, 'done', 'a') == L[1:] and edit(L, 'done', '없음') == L
        w, t = day('2027-01-03', '09:00', '14:00', '글 읽기')
        assert w == {'show': '2027-01-03T09:00:00+09:00', 'until': '2027-01-03T14:00:00+09:00'} and t == '글 읽기 (1월 3일 14:00까지)' and day('2027-01-03', '09:00', '14:00', t)[1] == t
        return print('통과')
    if a.cmd in ('on', 'off'):
        if a.cmd == 'on' and not (a.id and len(a.id) <= 60 and re.search('[가-힣]', a.id)):
            p.error('on에는 60자 안의 우리말 제목이 필요합니다. 스레드에 보이는 제목 그대로')
        return print('상황실에 알림' if card(a.cmd, a.id if a.cmd == 'on' else None) else '스레드가 아니라 알릴 것이 없음(컴퓨터는 감시기가 스스로 봄)')
    if a.cmd == 'add' and a.day:
        try:
            a.when, a.text = day(a.day, a.show, a.until, a.text or '')
        except ValueError as e:
            p.error(f'--day는 2027-01-03, --show와 --until은 09:00 꼴로 적습니다. {e}')
    if a.cmd == 'add' and not (a.id and a.text and len(a.text) <= 80 and re.search('[가-힣]', a.text)) or a.cmd == 'done' and not a.id:
        p.error('add는 번호와 80자 안의 우리말 한 줄, done은 번호가 필요합니다')
    if a.cmd == 'add' and not (a.why and a.then and a.rec):
        p.error('add에는 --why, --then, --rec이 필요합니다. 석스님 텔레그램에 그대로 가는 글입니다(12/31 "링크만 보내지 말고 내용을 알려줘")')
    if a.check and not re.fullmatch(r'key:[\w-]+|wealth(:[a-z,]+)?|ask:[\w-]+', a.check):
        p.error('check는 key:<번호>, wealth, wealth:one,council, ask:<번호> 가운데 하나')
    if a.url and not a.url.startswith('https://'):
        p.error('주소는 https로')
    for k in range(3):   # 여러 스레드가 함께 고쳐 겹치면 새로 읽고 다시 한다
        try:
            with tempfile.TemporaryDirectory() as d:
                print(once(a, d))
            if a.cmd != 'list':
                card('ask' if a.cmd == 'add' and not (a.when and dt.datetime.fromisoformat(a.when['show']) > dt.datetime.now(dt.timezone.utc)) else 'on')
            if a.cmd == 'add':
                print(f'답을 받으면 바로: python3 core/workroom/todo.py done {a.id}')
            return
        except RuntimeError as e:
            why = e
    sys.exit(f'세 번 다 못 함. {why}')


if __name__ == '__main__':
    main()
