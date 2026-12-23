#!/usr/bin/env python3
"""이미 본 곳인지 확인한다. 같은 것을 또 하지 않게 새 작품을 고르기 전에 돌린다.
  seen.py                요소와 틀이 본 곳을 도메인별로 묶어 보여 준다
  seen.py 비핸스 uber …  이름, 본 곳, 주소에 그 말이 든 카드·틀·방법·소스 줄
  seen.py --dup          주소가 같은데 다른 팀이 따로 만든 카드와 소스 줄
이 폴더에 있는 것과 함께, 하루 안에 올라온 다른 스레드의 갈래(claude/project-thread-…)까지 본다. 갈래를 못 받으면 그렇다고 적고 이 폴더만 본다.
"""
import collections, glob, json, os, re, subprocess, sys, tempfile, time
from urllib.parse import urlsplit

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = 'core/design/study/'


def read(root, team=''):
    """root 밑의 카드와 줄. (갈래, 어디, 내용)"""
    for kind in ('elements', 'frames'):
        for p in sorted(glob.glob(os.path.join(root, kind, '*', 'card.json'))):
            try:
                yield team, kind, json.load(open(p, encoding='utf-8'))
            except (OSError, ValueError):  # 다른 자리가 쓰는 중
                pass
    lines = [os.path.join(root, 'methods.jsonl')] + sorted(glob.glob(os.path.join(root, 'sources', '*.jsonl')) + glob.glob(os.path.join(root, 'teams', '*', 'methods.jsonl')))
    for p in lines:
        if os.path.exists(p):
            for line in open(p, encoding='utf-8'):
                try:
                    yield team, os.path.relpath(p, root)[:-6], json.loads(line)
                except ValueError:
                    pass


def others():
    """하루 안에 올라온 스레드 갈래의 카드와 소스 줄. 글만 받아 임시 자리에 푼다(이 저장소의 설정은 건드리지 않는다)."""
    def git(*a, **k):
        return subprocess.run(('git', '-C', box) + a, capture_output=True, text=True, timeout=60, check=True, **k).stdout
    url = subprocess.run(['git', '-C', H, 'remote', 'get-url', 'origin'], capture_output=True, text=True, check=True).stdout.strip()
    box = os.path.join(tempfile.gettempdir(), 'seen-refs')
    os.makedirs(box, exist_ok=True)
    git('init', '-q')
    git('config', 'remote.origin.url', url)
    git('fetch', '-q', '--prune', '--depth=1', '--filter=blob:none', 'origin', '+refs/heads/claude/project-thread-*:refs/remotes/o/*')
    out, had = [], set(subprocess.run(['git', '-C', H, 'ls-tree', '-r', '--format=%(objectname)', 'HEAD', '.'], capture_output=True, text=True).stdout.split())
    for row in git('for-each-ref', '--format=%(refname) %(committerdate:unix)', 'refs/remotes/o').splitlines():
        ref, at = row.split()
        if time.time() - int(at) > 86400:
            continue
        names = []
        for r in git('ls-tree', '-r', '-z', ref, '--', IN + 'elements', IN + 'frames', IN + 'sources', IN + 'teams', IN + 'methods.jsonl').split('\0'):
            sha, _, n = r.partition(' blob ')[2].partition('\t')
            if n.endswith(('/card.json', '.jsonl')) and sha not in had:  # 이 폴더나 앞 갈래에 똑같은 파일이 있으면 건너뛴다
                had.add(sha)
                names.append(n)
        if not names:
            continue
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(d, 'index'))
            git('--work-tree=' + d, 'checkout', '-q', '--pathspec-from-file=-', '--pathspec-file-nul', ref, input='\0'.join(names), env=env)
            out += list(read(os.path.join(d, IN), ref.rsplit('/', 1)[1]))
    return out


def every():
    got = list(read(H))
    try:
        far = others()
    except (subprocess.SubprocessError, OSError) as e:
        print(f'※ 다른 팀 갈래를 못 받아 이 폴더만 봄: {str(getattr(e, "stderr", None) or e).strip()[-120:]}')
        far = []
    seen = {(k.split('/')[0], json.dumps(c, sort_keys=True)) for _, k, c in got}
    for t, k, c in far:  # 갈래마다 main의 카드가 함께 들어 있으니 새것만
        key = (k.split('/')[0], json.dumps(c, sort_keys=True))
        if key not in seen:
            seen.add(key)
            got.append((t, k, c))
    return got


def place(c):
    """견줄 주소. 물음표 뒤와 끝의 /는 뺀다. 도메인만 있으면 작품을 가리키지 못하니 빈칸."""
    u = urlsplit(str(c.get('url') or ''))
    path = re.sub(r'/(index\.html?)?$', '', u.path)
    q = u.query if re.search(r'(^|&)(v|id|p|no|idx|seq)=', u.query) else ''  # 이런 주소는 물음표 뒤가 작품 번호
    return f"{u.netloc.removeprefix('www.')}{path}{'?' + q if q else ''}".lower() if path or q else ''


def line(t, k, c):
    return f"{k} [{c.get('id') or '-'}] {str(c.get('site') or c.get('who') or c.get('name'))[:60]} {str(c.get('url', ''))[:110]}{f' (갈래 {t})' if t else ''}"


def main(words):
    got = every()
    if words == ['--dup']:
        by = collections.defaultdict(dict)
        for t, k, c in got:
            if place(c) and k.split('/')[0] in ('elements', 'frames', 'sources'):
                who = str(c.get('id') or k).split('-')[0] if k in ('elements', 'frames') else k
                by[place(c)].setdefault(who.split('/')[-1].lower(), line(t, k, c))
        dup = {u: v for u, v in by.items() if len(v) > 1 and any(re.fullmatch('[m-z]', w) for w in v)}
        for u, v in sorted(dup.items()):
            print(u, *v.values(), sep='\n  ')
        print(f'새 팀이 낀 겹침 {len(dup)}곳')
    elif words:
        hit = [x for x in got if any(w.lower() in ' '.join(str(x[2].get(k, '')) for k in ('id', 'name', 'site', 'who', 'url')).lower() for w in words)]
        for x in hit:
            print(line(*x))
        print(f'{len(hit)}줄' if hit else '아직 아무도 안 봄')
    else:
        dom = collections.defaultdict(list)
        for t, k, c in got:
            if k in ('elements', 'frames'):
                dom[urlsplit(str(c.get('url', ''))).netloc.removeprefix('www.') or '주소 없음'].append(c.get('id'))
        for d, ids in sorted(dom.items(), key=lambda x: -len(x[1])):
            print(d, len(ids), ' '.join(map(str, ids[:4])))


if __name__ == '__main__':
    main(sys.argv[1:])
