#!/usr/bin/env python3
"""깃허브 옛 가지 청소 (석스님 12/30 06:02 "깃허브 옛날 버전 것들은 다 지우고 필요해 보이는건 구글 드라이브 백업", 06:03 "주기적으로 해").
서버 작업 github-tidy가 매주 부른다. AI를 부르지 않는다.

  python3 core/storage/branch_tidy.py run --hub . --book <비공개 장부>/ops/github_tidy [--dry] [--only 저장소,저장소]
  python3 core/storage/branch_tidy.py restore --book <...> <저장소> <가지>      되살리는 명령을 보여 줌

지우는 것
- 합쳐진 가지: main에 다 들어갔거나, 합쳐진 PR의 마지막 커밋 그대로인 것. 마지막 커밋과 합친 때가 모두 3일 지났을 때
- 안 합쳐진 가지: 마지막 커밋이 7일(claude/ 아닌 이름은 14일) 지났고 열린 PR이 없는 것
남기는 것
- 기본 가지, 작업표와 깃허브 작업이 이름을 부르는 가지, KEEP 목록, 지침과 코드가 이름을 부르는 가지, 열린 PR의 가지(머리와 바탕)
- main과 뿌리가 다른 가지(자료 가지일 수 있음), 키로 보이는 것이 든 가지, 청소하는 사이 움직인 가지
- PR 목록을 못 읽는 저장소(서버 열쇠에 PR 읽기 권한이 없는 비공개 저장소)에서는 PR이 가리키는 커밋과 그 아래에 놓인, main에 없는 가지
지우기 전에 늘: main에 없는 커밋이 하나라도 있는 가지는 묶음(git bundle)으로 만들어 다시 풀어 보고, 드라이브에 올려 md5가 같은 것을 확인한다.
무엇을 지울지 적은 장부도 먼저 드라이브에 둔다. 하나라도 어긋나면 그 저장소는 이번에 지우지 않는다.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'runner'))
from disk import SECRET_BODY, SECRET_NAME  # noqa: E402

OWNER = 'hangseokemail-spec'
KST = dt.timezone(dt.timedelta(hours=9))
REMOTE = 'seoks-drive:AI/Seoks App/백업/깃허브 옛 가지'
KEEP = {'main', 'master', 'data', 'gh-pages', 'stock-kr', 'stable', 'release', 'production', 'live'}
MERGED_DAYS, OPEN_DAYS, OTHER_DAYS = 3, 7, 14
GIT = ['git', '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'core.packedGitLimit=128m', '-c', 'core.bigFileThreshold=16m',
       '-c', 'gc.auto=0', '-c', 'maintenance.auto=false']
ENV = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}


def git(d, *a, check=True, data=None, timeout=1500):
    r = subprocess.run([*GIT, '-C', d, *a], input=data, capture_output=True, text=not isinstance(data, bytes), timeout=timeout, env=ENV)
    if check and r.returncode:
        raise RuntimeError(f'git {a[0]}: {str(r.stderr).strip()[-200:]}')
    return r


def api(path, token):
    """깃허브 목록을 끝 쪽까지. 한 쪽이라도 못 받으면 예외(그 저장소는 지우지 않는다)."""
    out, page = [], 1
    while True:
        q = urllib.request.Request(f'https://api.github.com/{path}{"&" if "?" in path else "?"}per_page=100&page={page}',
                                   headers={'Authorization': f'Bearer {token}', 'Accept': 'application/vnd.github+json', 'User-Agent': 'seoks-runner'})
        with urllib.request.urlopen(q, timeout=40) as r:
            got = json.load(r)
        out += got
        if len(got) < 100:
            return out
        page += 1


def when(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')) if s else None


def job_branches(hub):
    """작업표에 적힌 (저장소 → 가지들)."""
    out = collections.defaultdict(set)
    with open(os.path.join(hub, 'core', 'runner', 'jobs.json'), encoding='utf-8') as f:
        jobs = json.load(f)['jobs']
    for j in jobs:
        cs = j.get('commit') or []
        for x in [j, *j.get('checkouts', []), *(cs if isinstance(cs, list) else [cs])]:
            if isinstance(x, dict) and x.get('branch'):
                out[x.get('repo') or j.get('repo')].add(x['branch'])
                out['*'].add(x['branch'])
    return out


HINT = (b'PRIVATE KEY', b'sk-', b'ghp_', b'gho_', b'ghu_', b'ghs_', b'ghr_', b'github_pat_', b'AIza', b'xox', b'refresh_token', b':AA')   # SECRET_BODY가 찾는 것들의 앞 글자
MEDIA = re.compile(r'\.(png|jpe?g|webp|gif|mp4|mov|mp3|wav|pdf|zip|gz|pptx|woff2?|glb)$', re.I)
TEXT = ['*.md', '*.py', '*.js', '*.mjs', '*.sh', '*.yml', '*.yaml', '*.toml', '*.html', '*jobs.json', '*package.json', '*vercel.json']
RECORDS = ['core/signal', 'core/b/results', 'core/b/inbox', 'core/orders', 'core/agents', 'core/council', 'core/design', 'core/ops', 'core/brief']


def mentioned(d, ref, names):
    """그 저장소의 지침, 코드, 설정이 이름을 부르는 가지. 편지와 결과 같은 지난 기록에 나온 것은 치지 않는다."""
    if not names:
        return set()
    r = git(d, 'grep', '-I', '-h', '-F', '-f', '-', ref, '--', *TEXT, *(':(exclude)' + x for x in RECORDS), check=False, data='\n'.join(names) + '\n')
    words = {re.sub(r'^(origin/|refs/heads/)', '', w).rstrip('.') for x in set(r.stdout.splitlines()) for w in re.split(r'[\s"\'`()<>{}\[\],;:|*=]+', x)}
    return set(names) & words


def maybe_open(d, default):
    """PR 목록을 못 읽을 때: 열린 PR의 머리나 바탕일 수 있는 가지. PR의 머리는 늘 refs/pull/<번호>/head와 같은 커밋이라, 여기 없으면 열린 PR의 머리가 아니다."""
    tips = git(d, 'for-each-ref', 'refs/pull/*/head', f'--no-merged=refs/heads/{default}', '--format=%(objectname)').stdout.split()
    under = set(git(d, 'rev-list', '--stdin', data='\n'.join([*tips, f'^refs/heads/{default}']) + '\n').stdout.split()) if tips else set()
    return {n for sha, n in (x.split(' ', 1) for x in git(d, 'for-each-ref', 'refs/heads', '--format=%(objectname) %(refname:lstrip=2)').stdout.splitlines()) if sha in under}


def decide(refs, default, merged, prs, keep, rooted, now, unsure=()):
    """refs {가지: (sha, 마지막 커밋 때)} → {가지: (지움?, 까닭)}. 깃과 네트워크를 안 쓰는 판단만."""
    by, busy = collections.defaultdict(list), set()
    for p in prs:
        same = ((p['head'].get('repo') or {}).get('full_name') or '') == p['base']['repo']['full_name']
        if same:
            by[p['head']['ref']].append(p)
        if p['state'] == 'open':
            busy.add(p['base']['ref'])
            if same:
                busy.add(p['head']['ref'])
    out = {}
    for n, (sha, at) in refs.items():
        age = (now - at).total_seconds() / 86400
        done = [when(p['merged_at']) for p in by[n] if p.get('merged_at')]
        quiet = min([age] + [(now - t).total_seconds() / 86400 for t in done])
        landed = n in merged or any(p.get('merged_at') and p['head']['sha'] == sha for p in by[n])
        if n == default or n in KEEP or n in keep:
            out[n] = (False, '이름을 부르는 가지')
        elif n in busy:
            out[n] = (False, '열린 PR')
        elif n in unsure:
            out[n] = (False, 'PR이 열렸는지 못 읽음')
        elif landed:
            out[n] = (quiet >= MERGED_DAYS, '합쳐짐' if quiet >= MERGED_DAYS else '합친 지 얼마 안 됨')
        elif n not in rooted:
            out[n] = (False, 'main과 뿌리가 다름')
        else:
            limit = OPEN_DAYS if n.startswith('claude/') else OTHER_DAYS
            out[n] = (age >= limit, '안 합쳐짐, 백업 뒤 지움' if age >= limit else '아직 쓰는 중일 수 있음')
    return out


def secret_branches(d, names, default):
    """main에 없는 커밋에 키나 .env로 보이는 파일이 든 가지."""
    if not names:
        return set()
    r = git(d, 'rev-list', '--objects', '--stdin', data=''.join(f'refs/heads/{n}\n' for n in names) + f'^refs/heads/{default}\n')
    paths, bad = {k: v for k, _, v in (x.partition(' ') for x in r.stdout.splitlines()) if v}, set()
    info = [x.split() for x in git(d, 'cat-file', '--batch-check', data='\n'.join(paths) + '\n').stdout.splitlines()]
    look = []
    for sha, kind, size in info:
        if kind != 'blob':
            continue
        if SECRET_NAME.search(os.path.basename(paths[sha])):
            bad.add(sha)
        elif int(size) <= 5 * 1024 * 1024 and not MEDIA.search(paths[sha]):
            look.append(sha)
    p = subprocess.Popen([*GIT, '-C', d, 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=ENV)
    try:
        for sha in look:
            p.stdin.write(sha.encode() + b'\n')
            p.stdin.flush()
            body = p.stdout.read(int(p.stdout.readline().split()[2]) + 1)
            if any(h in body for h in HINT) and SECRET_BODY.search(body):   # 글자 찾기로 먼저 거른다(정규식은 느림)
                bad.add(sha)
    finally:
        p.stdin.close()
        p.wait()
    out = set()
    for sha in bad:
        for c in git(d, 'log', '--branches', '--not', f'refs/heads/{default}', '-m', f'--find-object={sha}', '--format=%H').stdout.split():
            out |= set(git(d, 'for-each-ref', 'refs/heads', f'--contains={c}', '--format=%(refname:lstrip=2)').stdout.splitlines())
    return out & set(names)


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def put(local, dest):
    """드라이브에 올리고 md5가 같은 것까지 본다."""
    r = subprocess.run(['rclone', 'copyto', local, dest, '--drive-chunk-size', '8M', '--low-level-retries', '5', '-q'], capture_output=True, timeout=1800)
    if r.returncode:
        raise RuntimeError('드라이브에 못 올림')
    r = subprocess.run(['rclone', 'md5sum', dest], capture_output=True, text=True, timeout=300)
    if (r.stdout.split() or [''])[0] != md5(local):
        raise RuntimeError('드라이브 md5가 다름')


def bundle(d, names, refs, default, path):
    """main에 없는 커밋이 든 가지를 한 묶음으로 만들고, 다시 풀어 가지마다 커밋이 같고 빠진 것이 없는지 본다."""
    git(d, 'bundle', 'create', path, '--stdin', data=''.join(f'refs/heads/{n}\n' for n in names) + f'^refs/heads/{default}\n')
    want = git(d, 'rev-list', '--objects', '--stdin', data=''.join(f'refs/heads/{n}\n' for n in names) + f'^refs/heads/{default}\n').stdout
    t = tempfile.mkdtemp(prefix='branch-check-')
    try:
        # 묶음은 main 위에 얹힌 몫이라 풀 때 main의 객체를 거울에서 빌린다(main을 통째로 베끼면 1GB). 묶음 안에 있어야 할 것이 다 있는지는 이름으로 맞춰 본다
        git(t, 'init', '-q', '--bare')
        with open(os.path.join(t, 'objects', 'info', 'alternates'), 'w', encoding='utf-8') as f:
            f.write(os.path.join(os.path.abspath(d), 'objects') + '\n')
        heads = dict(x.split(' ', 1)[::-1] for x in git(t, 'bundle', 'unbundle', path).stdout.splitlines())
        if heads != {f'refs/heads/{n}': refs[n][0] for n in names}:
            raise RuntimeError('묶음을 풀어 보니 커밋이 다름')
        have = set()
        for n in os.listdir(os.path.join(t, 'objects', 'pack')):
            if n.endswith('.idx'):
                with open(os.path.join(t, 'objects', 'pack', n), 'rb') as f:
                    have |= {x.split()[1] for x in git(t, 'show-index', data=f.read()).stdout.decode().splitlines()}
        lack = {x.split(' ', 1)[0] for x in want.splitlines()} - have
        # 거울이 비트맵과 함께 다시 묶인 저장소에서는 git이 main의 옛 기록에 있는 것까지 찾아 묶음에서 뺀다(12/30 첫 회차 omok, seoks, top100). main에서 닿는 것만 없어도 된다
        if lack and lack - {x.split(' ', 1)[0] for x in git(d, 'rev-list', '--objects', f'refs/heads/{default}').stdout.splitlines()}:
            raise RuntimeError('묶음에 빠진 것이 있음')
    finally:
        shutil.rmtree(t, ignore_errors=True)


def tidy(repo, d, url, prs, default, keep, book, remote, dry=False, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    refs = {}
    for x in git(d, 'for-each-ref', 'refs/heads', '--format=%(objectname) %(committerdate:iso-strict) %(refname:lstrip=2)').stdout.splitlines():
        sha, at, n = x.split(' ', 2)
        refs[n] = (sha, when(at))
    if default not in refs:
        raise RuntimeError(f'기본 가지 {default}가 없음')
    merged = set(git(d, 'for-each-ref', 'refs/heads', f'--merged=refs/heads/{default}', '--format=%(refname:lstrip=2)').stdout.splitlines())
    rooted = set(refs)   # main에 없는 뿌리 커밋을 품은 가지는 자료 가지일 수 있어 뺀다
    for x in git(d, 'rev-list', '--max-parents=0', '--branches', '--not', f'refs/heads/{default}').stdout.split():
        rooted -= set(git(d, 'for-each-ref', 'refs/heads', f'--contains={x}', '--format=%(refname:lstrip=2)').stdout.splitlines())
    plan = decide(refs, default, merged, prs or [], keep, rooted, now, maybe_open(d, default) if prs is None else ())
    called = mentioned(d, f'refs/heads/{default}', [n for n, (go, _) in plan.items() if go])
    for n in called:
        plan[n] = (False, '이름을 부르는 가지')
    go = [n for n, (x, _) in plan.items() if x]
    extra = [n for n in go if n not in merged]
    for n in secret_branches(d, extra, default):
        plan[n] = (False, '키로 보이는 것이 듦')
    go = sorted(n for n, (x, _) in plan.items() if x)
    extra = [n for n in go if n not in merged]
    why = collections.Counter(w for _, w in plan.values())
    rep = {'repo': repo, 'before': len(refs), 'planned': len(go), 'why': dict(why), 'deleted': 0, 'moved': 0, 'bundle_mb': 0}
    if dry or not go:
        return rep
    stamp = dt.datetime.now(KST).strftime('%Y%m%d-%H%M')
    work = tempfile.mkdtemp(prefix='branch-tidy-')
    try:
        dest = None
        if extra:
            p = os.path.join(work, f'{repo}-{stamp}.bundle')
            bundle(d, extra, refs, default, p)
            rep['bundle_mb'] = round(os.path.getsize(p) / 1e6, 1)
            dest = f'{remote}/{repo}/{repo}-{stamp}.bundle'
            put(p, dest)
        rows = [{'at': stamp, 'branch': n, 'sha': refs[n][0], 'last': refs[n][1].isoformat(), 'why': plan[n][1],
                 'bundle': dest.split(':', 1)[1] if n in extra else None} for n in go]
        lst = os.path.join(work, 'list.jsonl')
        with open(lst, 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
        put(lst, f'{remote}/{repo}/{repo}-{stamp}.jsonl')
        for i in range(0, len(go), 40):
            part = go[i:i + 40]
            # 적어 둔 커밋에서 움직인 가지는 깃허브가 거절한다
            git(d, 'push', '-q', url, *[f'--force-with-lease=refs/heads/{n}:{refs[n][0]}' for n in part], *[f':refs/heads/{n}' for n in part], check=False)
        left = {x.split('refs/heads/', 1)[1] for x in git(d, 'ls-remote', '--heads', url).stdout.splitlines()}
        gone = [r for r in rows if r['branch'] not in left]
        rep['deleted'], rep['moved'], rep['after'] = len(gone), len(rows) - len(gone), len(left)
        os.makedirs(book, exist_ok=True)
        with open(os.path.join(book, f'{repo}.jsonl'), 'a', encoding='utf-8') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in gone)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return rep


def run(a):
    token, root = os.environ['GITHUB_TOKEN'], os.environ.get('RUNNER_ROOT', '/srv/seoks')
    jobs, reps, bad = job_branches(a.hub), [], 0
    repos = [r for r in api('user/repos?affiliation=owner', token) if r['owner']['login'] == OWNER and not r.get('archived') and not r.get('fork')]
    for r in sorted(repos, key=lambda x: x['name']):
        name, d = r['name'], os.path.join(root, 'backup', 'mirror', r['name'] + '.git')
        if a.only and name not in a.only.split(','):
            continue
        if not os.path.isdir(d):
            print(f'{name}: 거울이 없어 건너뜀')
            continue
        try:
            git(d, 'remote', 'update', '--prune')
            if not git(d, 'for-each-ref', '--count=1', 'refs/heads').stdout:
                continue
            try:
                prs = api(f'repos/{OWNER}/{urllib.parse.quote(name)}/pulls?state=all', token)
            except urllib.error.HTTPError as e:
                if e.code != 403:
                    raise
                prs = None   # 열쇠에 이 저장소의 PR 읽기 권한이 없음. 열렸을 수 있는 것은 모두 남긴다(maybe_open)
            rep = tidy(name, d, f'https://github.com/{OWNER}/{name}.git', prs, r['default_branch'], jobs[name] | jobs['*'], a.book, a.remote, a.dry)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
            bad += 1
            rep = {'repo': name, 'err': f'{type(e).__name__}: {str(e)[:160]}'}
        reps.append(rep)
        print(json.dumps(rep, ensure_ascii=False), flush=True)
    out = {'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'dry': a.dry, 'deleted': sum(x.get('deleted', 0) for x in reps),
           'planned': sum(x.get('planned', 0) for x in reps), 'before': sum(x.get('before', 0) for x in reps), 'repos': [x for x in reps if x.get('err') or x.get('planned')]}
    with open(os.path.join(a.hub, 'core', 'ops', 'github_tidy.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f"가지 {out['before']}개 가운데 지울 것 {out['planned']}개, 지운 것 {out['deleted']}개, 못 한 저장소 {bad}개")
    return 1 if bad else 0


def restore(a):
    with open(os.path.join(a.book, a.repo + '.jsonl'), encoding='utf-8') as f:
        r = [x for x in map(json.loads, f) if x['branch'] == a.branch][-1]
    if r['bundle']:
        print(f"rclone copy 'seoks-drive:{r['bundle']}' /tmp/ && git fetch /tmp/{os.path.basename(r['bundle'])} refs/heads/{a.branch}")
    print(f"git push origin {r['sha']}:refs/heads/{a.branch}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    r = sp.add_parser('run')
    r.add_argument('--hub', default='.')
    r.add_argument('--book', required=True)
    r.add_argument('--remote', default=REMOTE)
    r.add_argument('--only')
    r.add_argument('--dry', action='store_true')
    s = sp.add_parser('restore')
    s.add_argument('--book', required=True)
    s.add_argument('repo')
    s.add_argument('branch')
    a = ap.parse_args()
    sys.exit(run(a) if a.cmd == 'run' else restore(a))


if __name__ == '__main__':
    main()
