#!/usr/bin/env python3
"""두 계정(A, B)의 기억을 비공개 장부에서 맞춘다(2026-12-31 15:04 석스님 "둘은 그냥 클론으로 해").

두 계정은 서로 말할 수 없어 장부 command/twin/기억/ 을 함께 쓰는 원본으로 삼는다. 이 저장소는 공개라 여기에는 코드만 둔다.
기억은 도구로만 읽히므로, 세션이 바뀐 문서를 작업 폴더에 원문 그대로 적고 이 코드가 견주고 합친다. 모델을 부르지 않는다.

  status --me B            상대가 고쳐서 내 기억에 넣을 것(내가 마지막에 맞춘 뒤의 차이)
  work   --me B 이름...     원본을 작업 폴더로 꺼냄(달라진 줄만 고치면 됨)
  put    --me B [이름=바이트...]  작업 폴더의 글을 원본에 넣음. 둘 다 고쳤으면 합치고, 같은 줄이 부딪히면 덮지 않고 갈림/에 따로 둠
  seen   --me B 이름...     상대가 고친 것을 내 기억에 다 넣은 뒤 표시(all이면 status에 나온 것 모두)
  files  --me B            공용 폴더(/mnt/project-files)의 글을 command/twin/files/ 와 양쪽으로 맞춤
  ship   --me B            지금 가지로 올리고 PR을 만들어 합침. 바뀐 것이 없으면 아무것도 안 함
  skills --me B            두 계정이 똑같이 갖는 스킬이 허브 원본과 같은지. 다르면 저장 카드로 띄울 것을 보임. 띄운 뒤 이름을 붙여 부르면 그 판은 다시 띄우지 않음
  check                    키처럼 보이는 글, 풀리지 않은 갈림
공통: --ledger <장부>(기본은 옆 폴더 seoks-ledger), --dir <작업 폴더>(기본 /tmp/twin)
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, subprocess, sys, tempfile

KST = dt.timezone(dt.timedelta(hours=9))
KEYS = re.compile(r'(?<![A-Za-z])sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{16,}|github_pat_\w{16,}|AKIA[0-9A-Z]{12,}|AIza[\w-]{20,}|xox[bp]-[\w-]{10,}|\d{8,10}:AA[\w-]{30,}|-----BEGIN [A-Z ]*PRIVATE')
TEXT, BIG = ('.md', '.txt', '.json', '.py', '.csv'), 200_000
SKIP = ('uploads/', 'wealth-review/')   # 올리신 파일, 그리고 장부의 제자리에 이미 있는 비공개 글
REPO = 'hangseokemail-spec/seoks-ledger'


class Box:
    def __init__(s, ledger, me, work='/tmp/twin', team=''):
        s.L, s.me, s.work = os.path.abspath(ledger), me, work
        s.T = os.path.join(s.L, 'command', 'twin', team)
        s.mem, s.fork, s.fil = (os.path.join(s.T, x) for x in ('기억', '갈림', 'files'))
        s.jp = os.path.join(s.T, '맞춤', me + '.json')
        s.J = json.load(open(s.jp, encoding='utf-8')) if os.path.exists(s.jp) else {}
        s.J.setdefault('기억', {}); s.J.setdefault('files', {})

    def git(s, *a, data=None, ok=False):
        r = subprocess.run(['git', '-C', s.L, *a], input=data, capture_output=True)
        if r.returncode and not ok:
            raise SystemExit(f'git {a[0]}: {r.stderr.decode()[:300]}')
        return r

    def sha(s, b):
        return s.git('hash-object', '-w', '--stdin', data=b).stdout.decode().strip()

    def blob(s, h):
        """맞춘 때의 글. 얕은 사본에 없으면 깃허브에서 받는다."""
        if not h:
            return None
        r = s.git('cat-file', 'blob', h, ok=True)
        if r.returncode == 0:
            return r.stdout
        r = subprocess.run(['gh', 'api', f'repos/{REPO}/git/blobs/{h}', '-H', 'Accept: application/vnd.github.raw'], capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def save(s):
        # 기억을 읽기 시작한 때(status)를 적는다. 읽는 동안 고쳐진 문서를 다음에 놓치지 않게
        old = rd(s.work + '-읽기시작')
        s.J['때'] = old.decode() if old else now()
        os.makedirs(os.path.dirname(s.jp), exist_ok=True)
        with open(s.jp, 'w', encoding='utf-8') as f:
            json.dump(s.J, f, ensure_ascii=False, indent=1, sort_keys=True)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def rd(p):
    try:
        return open(p, 'rb').read()
    except FileNotFoundError:
        return None


def wr(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(b)


def merge(mine, base, theirs):
    """(합친 글, 부딪힘). 부딪히면 합친 글은 None."""
    with tempfile.TemporaryDirectory() as d:
        ps = []
        for n, b in (('m', mine), ('b', base or b''), ('t', theirs)):
            ps.append(os.path.join(d, n)); wr(ps[-1], b)
        r = subprocess.run(['git', 'merge-file', '-p', *ps], capture_output=True)
        return (r.stdout, False) if r.returncode == 0 else (None, True)


def join(box, kind, root, name, mine):
    """내 글 하나를 원본에 넣는다. 돌려주는 것: (말, 원본에 남은 글)."""
    p, book = os.path.join(root, name), box.J[kind]
    top, base = rd(p), book.get(name)
    if KEYS.search(mine.decode('utf-8', 'replace')):
        return '키처럼 보여 넣지 않음', top
    h = box.sha(mine)
    if top is None:
        wr(p, mine); book[name] = h
        return '새로 넣음', mine
    t = box.sha(top)
    if h == t:
        book[name] = h
        return '같음', top
    if h == base:
        return '상대만 고침', top
    if t == base:
        wr(p, mine); book[name] = h
        return '넣음', mine
    old = box.blob(base)
    out, clash = merge(mine, old, top) if old is not None else (None, True)
    if clash:
        wr(os.path.join(box.fork, box.me, kind, name), mine)
        return '갈림', top
    wr(p, out)
    return '합침', out   # 내 기억에는 아직 상대 몫이 없으므로 표시는 seen에서


def names(root):
    return sorted(os.path.relpath(os.path.join(d, n), root) for d, _, ns in os.walk(root) for n in ns)


def theirs(box):
    return [n for n in names(box.mem) if n.endswith('.md') and box.sha(rd(os.path.join(box.mem, n))) != box.J['기억'].get(n)]


def status(box):
    out = [f"마지막으로 맞춘 때 {box.J.get('때', '없음')}(UTC). 내 기억에서 이보다 뒤에 고친 문서가 내보낼 것"]
    for n in theirs(box):
        new, old = rd(os.path.join(box.mem, n)), box.blob(box.J['기억'].get(n))
        if old is None:
            out.append(f'\n[새 문서] {n} {len(new)}바이트: {os.path.join(box.mem, n)}')
            continue
        with tempfile.TemporaryDirectory() as d:
            wr(d + '/a', old); wr(d + '/b', new)
            r = subprocess.run(['diff', '-U0', d + '/a', d + '/b'], capture_output=True, text=True)
        out.append(f'\n[고친 문서] {n}\n' + '\n'.join(x for x in r.stdout.splitlines()[2:] if not x.startswith('\\')))
    if len(out) == 1:
        out.append('상대가 고친 것 없음')
    f = names(box.fork)
    if f:
        out.append('\n풀 것(두 글을 읽고 합쳐 put, 그 뒤 갈림 파일을 지움): ' + ', '.join(f))
    return '\n'.join(out)


def put(box, sizes):
    rows = []
    for n in names(box.work):
        b = rd(os.path.join(box.work, n))
        if n in sizes and not 0 <= len(b) - sizes[n] <= 1:   # 기억의 바이트 수에는 끝 줄바꿈이 빠져 있다
            rows.append((n, f'크기 다름({len(b)}, 기억은 {sizes[n]}). 옮겨 적다 빠진 것이 있으니 넣지 않음', None))
            continue
        w, left = join(box, '기억', box.mem, n, b)
        rows.append((n, w, left))
        if w == '합침':
            wr(os.path.join(box.work + '-내기억에', n), left)
    return rows


def files(box, src):
    """양쪽 모두 디스크라 코드만으로 끝난다."""
    here, rows = {}, []
    for n in names(src):
        p = os.path.join(src, n)
        if n.startswith(SKIP) or not n.endswith(TEXT):
            continue
        if os.path.getsize(p) > BIG:
            rows.append((n, '커서 자리만 봄')); continue
        here[n] = rd(p)
    for n in sorted(set(here) | set(names(box.fil))):
        if n not in here:
            b = rd(os.path.join(box.fil, n)); h = box.sha(b)
            if box.J['files'].get(n) == h:
                continue      # 내가 지운 것. 상대 자리까지 지우지는 않는다
            wr(os.path.join(src, n), b); box.J['files'][n] = h
            rows.append((n, '받음')); continue
        w, left = join(box, 'files', box.fil, n, here[n])
        if w in ('상대만 고침', '합침'):
            wr(os.path.join(src, n), left); box.J['files'][n] = box.sha(left)
        if w != '같음':
            rows.append((n, w))
    return rows


def ship(box, title, body='', tail=''):
    if not box.git('status', '--porcelain', '--', 'command/twin').stdout.strip():
        return '올릴 것 없음'
    bad = check(box)
    if any(x.startswith('키') for x in bad):
        raise SystemExit('\n'.join(bad))
    br = box.git('branch', '--show-current').stdout.decode().strip()
    if not br.startswith('claude/'):
        raise SystemExit(f'가지 {br}: claude/ 로 시작하는 내 가지에서 올릴 것')
    who = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']
    box.git('add', '-A', '--', 'command/twin')
    box.git(*who, 'commit', '-q', '-m', title, *(['-m', tail] if tail else []))
    box.git('fetch', '-q', 'origin', 'main')
    if box.git(*who, 'rebase', '-q', 'origin/main', ok=True).returncode:
        box.git('rebase', '--abort', ok=True)
        raise SystemExit('그사이 상대가 같은 글을 올림. main을 새로 받아 put부터 다시')
    far = box.git('ls-remote', 'origin', 'refs/heads/' + br).stdout.decode().split()
    if far and box.git('merge-base', '--is-ancestor', far[0], 'HEAD', ok=True).returncode:   # 같은 이름의 가지에 남의 커밋이 있으면 덮지 않는다
        br += dt.datetime.now(KST).strftime('-%m%d%H%M%S')
    box.git('push', '-q', 'origin', 'HEAD:refs/heads/' + br)

    def api(*a):
        r = subprocess.run(['gh', 'api', *a], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('깃허브: ' + (r.stdout + r.stderr)[:400])
        return json.loads(r.stdout)
    pr = api(f'repos/{REPO}/pulls', '-f', f'title={title}', '-f', f'head={br}', '-f', 'base=main', '-f', 'body=' + (body or '두 계정의 기억 맞추기(허브 core/a/memory_sync.py).'))
    m = api('-X', 'PUT', f"repos/{REPO}/pulls/{pr['number']}/merge", '-f', 'merge_method=squash')
    if m.get('merged'):
        box.git('push', '-q', 'origin', '--delete', br, ok=True)
    box.git('fetch', '-q', 'origin', 'main'); box.git('reset', '-q', '--hard', 'origin/main')
    return f"올림 PR {pr['number']} {'합침' if m.get('merged') else m}"


def check(box):
    out = [f'키처럼 보임: {n}' for n in names(box.T) if KEYS.search((rd(os.path.join(box.T, n)) or b'').decode('utf-8', 'replace'))]
    return out + [f'갈림 남음: {n}' for n in names(box.fork)]


SKILLS = ('seoks-storage', 'seoks-filings')   # 두 계정이 글자까지 똑같이 갖는 스킬(12/31 22:20 석스님)


def body(b):
    """앞머리(이름, 설명)와 끝 줄바꿈은 저장할 때 바뀌므로 빼고 견준다."""
    return re.sub(r'\A---\n.*?\n---\n', '', b.decode('utf-8').replace('\r\n', '\n'), flags=re.S).strip()


def skills(box, hub, home, shown=()):
    out, seen = [], box.J.setdefault('스킬', {})
    for n in SKILLS:
        src = os.path.join(hub, 'core', 'skills', n, 'SKILL.md')
        have = [rd(p) for p in glob.glob(os.path.join(home, '.claude', 'skills', 'synced', '*', n, 'SKILL.md'))]
        h = hashlib.md5(body(rd(src)).encode()).hexdigest()
        if n in shown:
            seen[n] = h
        elif seen.get(n) != h and body(rd(src)) not in [body(b) for b in have]:
            out.append((n, src, '다름' if have else '없음'))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('status', 'work', 'put', 'seen', 'files', 'ship', 'skills', 'check'))
    ap.add_argument('names', nargs='*')
    ap.add_argument('--me', choices=('A', 'B'), required=True)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--ledger', default=os.path.join(os.path.dirname(here), 'seoks-ledger'))
    ap.add_argument('--dir', default='/tmp/twin')
    ap.add_argument('--from', dest='src', default='/mnt/project-files')
    ap.add_argument('--team', default='', help='통합 전략팀이 아닌 팀의 폴더 이름')
    ap.add_argument('--title')
    ap.add_argument('--body', default='', help='PR 본문')
    ap.add_argument('--tail', default='', help='커밋 끝줄')
    a = ap.parse_args()
    box = Box(a.ledger, a.me, a.dir, a.team)
    if a.cmd == 'status':
        wr(box.work + '-읽기시작', now().encode())
        print(status(box))
    elif a.cmd == 'work':
        for n in a.names:
            b = rd(os.path.join(box.mem, n))
            wr(os.path.join(box.work, n), b or b'')
            print(os.path.join(box.work, n), '새 문서' if b is None else f'{len(b)}바이트')
    elif a.cmd == 'put':
        rows = put(box, {k: int(v) for k, v in (x.rsplit('=', 1) for x in a.names)})
        for n, w, _ in rows:
            print(f'{w}: {n}')
        box.save()
        if any(w == '합침' for _, w, _ in rows):
            print(f'합친 글은 {box.work}-내기억에/ 에 있음. 내 기억에 그대로 쓰고 seen')
        sys.exit(1 if any(w[:2] in ('갈림', '크기', '키처') for _, w, _ in rows) else 0)
    elif a.cmd == 'seen':
        for n in (theirs(box) if a.names == ['all'] else a.names):
            box.J['기억'][n] = box.sha(rd(os.path.join(box.mem, n)))
        box.save()
    elif a.cmd == 'files':
        rows = files(box, a.src.rstrip('/') + '/')
        print('\n'.join(f'{w}: {n}' for n, w in rows) or '글 파일 모두 같음')
        box.save()
    elif a.cmd == 'skills':
        rows = skills(box, here, os.path.expanduser('~'), a.names)
        if a.names:
            box.save()
        for n, p, w in rows:
            print(f'{w}: {n}. 원본 {p} 의 전문을 그대로 propose_skills로 띄움')
        if not rows:
            print('띄울 스킬 없음')
    elif a.cmd == 'ship':
        print(ship(box, a.title or f'기억 맞추기 {a.me} {dt.datetime.now(KST):%m/%d %H:%M}', a.body, a.tail))
    else:
        b = check(box)
        print('\n'.join(b) or '이상 없음'); sys.exit(1 if b else 0)


if __name__ == '__main__':
    main()
