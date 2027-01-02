#!/usr/bin/env python3
"""석스뱅크: 만들고 모은 모든 자료를 드라이브에 넣고 목록 한 장으로 찾게 한다. 규칙은 core/storage/README.md 맨 위.

자료를 만든 AI가 쓰는 것(어디서든)
  bank.py add <파일이나 폴더> --kind <종류> --name <이름> --what <무엇인지> --use <쓸 곳> [--tags 낱말,낱말] [--from 어디서 왔나]
  bank.py find <낱말> [낱말]                    목록에서 찾기(원본을 열지 않는다)
  bank.py used <번호> <쓴 곳>                   가져다 썼으면 한 번
프로젝트 폴더가 있는 클라우드에서
  bank.py left                                  설명 없이 놓인 것
  bank.py send --ledger <장부 사본> --branch <가지>   새것을 서버에 넘김(가지로 올리면 서버가 드라이브에 넣고 그 가지를 지움)
서버에서
  bank.py idle | take | board | save | survey  --ledger <장부>

자리: 비공개 장부 bank/ 에 목록.jsonl(하나에 한 줄), 자리.json(날마다 쌓이는 자료의 갈래), 올림/<프로젝트>.json(드라이브에 넣은 파일), 상태.json(마지막으로 잰 것).
드라이브의 것은 지우지 않는다. 같은 이름이 바뀌면 옛것은 「지난판」 폴더로 간다. 키로 보이는 파일은 넣지 않는다."""
import argparse, collections, datetime as dt, glob, gzip, hashlib, html, io, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.request, zipfile

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(HUB, 'core/runner'), os.path.join(HUB, 'core/reports')]
KST = dt.timezone(dt.timedelta(hours=9))
REPO = 'hangseokemail-spec/seoks-ledger'
BOX = '/mnt/project-files/'                     # 클라우드 프로젝트 폴더
SERVER_IN = '/srv/seoks/share/bank-in'          # 서버 작업과 CLI가 넣는 곳
ROOT = 'AI/원장 보관/만든 자료'                  # 드라이브
AI_ID = '1z62uCMR2lZIdR86Sg-S5FM2s1kGIP13f'     # 드라이브 AI 폴더
KINDS = ['시험 결과', '글', '화면 그림', '디자인 시안', '방법과 규칙', '자료표', '코드', '주고받은 물음', '석스님이 올리신 것', '그림', '소리', '영상', '리포트', '원자료']
PART = 45 << 20
SKIP = re.compile(r'(^|/)(\.|__pycache__|node_modules)|\.tmp$|^석스뱅크/')


def now():
    return dt.datetime.now(KST)


def stamp():
    return now().isoformat(timespec='minutes')


def load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def save(p, o):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')
    os.replace(p + '.tmp', p)


def rows(led):
    out = []
    try:
        with open(os.path.join(led, 'bank/목록.jsonl'), encoding='utf-8') as f:
            for l in f:
                if l.strip():
                    out.append(json.loads(l))
    except OSError:
        pass
    return out


def write_rows(led, rs):
    p = os.path.join(led, 'bank/목록.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        for r in sorted(rs, key=lambda r: (r.get('만든날', ''), r['번호'])):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(p + '.tmp', p)


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def secret(p):
    from disk import looks_secret
    return looks_secret(p)


def only_private(led):
    """넘기는 곳은 비공개 장부 하나뿐이다. 공개 저장소 사본을 주면 멈춘다."""
    u = subprocess.run(['git', '-C', led, 'remote', 'get-url', '--push', 'origin'], capture_output=True, text=True).stdout.strip()
    if not re.search(r'[/:]' + re.escape(REPO) + r'(\.git)?/?$', u):
        sys.exit(f'멈춤: 비공개 장부 {REPO}의 사본이 아닙니다. 다른 저장소로는 넘기지 않습니다.')
    return u


def find_ledger(a):
    for p in (getattr(a, 'ledger', None), os.environ.get('SEOKS_LEDGER'), os.path.join(HUB, '../seoks-ledger'), '/home/user/seoks-ledger', 'C:/Claude/seoks-ledger'):
        if p and os.path.isdir(os.path.join(p, 'bank')):
            return os.path.abspath(p)
    sys.exit('비공개 장부 seoks-ledger 사본이 없습니다. --ledger로 알려 주세요.')


# ── 넣기(적지 않으면 받지 않음) ──────────────────────────────────────────────
def check_note(n):
    """모자란 것의 목록. 비어 있으면 받는다."""
    bad = []
    if n.get('종류') not in KINDS:
        bad.append('--kind는 다음 가운데 하나: ' + ', '.join(KINDS))
    if len((n.get('이름') or '').strip()) < 3:
        bad.append('--name: 이름')
    if len((n.get('무엇') or '').strip()) < 12:
        bad.append('--what: 무엇이 들었고 무엇을 알아냈나(열두 글자 넘게, 원본을 안 열어도 알게)')
    if len((n.get('쓸곳') or '').strip()) < 5:
        bad.append('--use: 다음에 무슨 일을 할 때 꺼내 쓰나')
    return bad


def make_note(kind, name, what, use, tags='', src='', made=''):
    return {'종류': kind, '이름': name.strip(), '무엇': re.sub(r'\s+', ' ', what).strip(), '쓸곳': re.sub(r'\s+', ' ', use).strip(),
            '태그': [t.strip() for t in tags.split(',') if t.strip()], '출처': src, '만든날': made or f'{now():%Y-%m-%d}', '적은때': stamp()}


def put_note(base, rel, n):
    n = dict(n, 경로=rel)
    os.makedirs(os.path.join(base, '석스뱅크/적기'), exist_ok=True)
    p = os.path.join(base, '석스뱅크/적기', hashlib.sha1(rel.encode()).hexdigest()[:12] + '.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(n, f, ensure_ascii=False, indent=1)
    return p


def cmd_add(a):
    n = make_note(a.kind, a.name, a.what, a.use, a.tags, a.src)
    bad = check_note(n)
    if not os.path.exists(a.path):
        bad.insert(0, '그런 파일이 없습니다: ' + a.path)
    if bad:
        print('받지 않았습니다. 설명이 있어야 석스뱅크에 들어갑니다.\n- ' + '\n- '.join(bad))
        return 2
    p = os.path.realpath(a.path)
    if os.path.isfile(p) and secret(p):
        print('받지 않았습니다. 키나 비밀번호로 보이는 것이 들어 있습니다.')
        return 2
    base = next((os.path.realpath(b) for b in (a.box, BOX, SERVER_IN) if b and os.path.isdir(b)), None)
    if base is None and os.path.isdir('/srv/seoks/share'):
        os.makedirs(SERVER_IN, exist_ok=True)
        base = SERVER_IN
    if base is None:
        led = find_ledger(a)
        size = sum(os.path.getsize(f) for f in walk(p))
        if size > 5 << 20:
            print('이 컴퓨터에는 넣는 곳이 없고 5MB가 넘습니다. 드라이브 「AI/공용 자료실/00 넣는 곳」에 두고 전략실에 이 설명을 보내 주세요.')
            return 2
        only_private(led)
        base = os.path.join(led, 'bank/넣는곳')
        os.makedirs(base, exist_ok=True)
    rel = os.path.relpath(p, base)
    if rel.startswith('..'):
        rel = f"{a.kind}/{now():%Y%m%d}-{os.path.basename(p)}"
        dest = os.path.join(base, rel)
        if os.path.exists(dest):
            print('같은 이름이 이미 있습니다:', rel)
            return 2
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        (shutil.copytree if os.path.isdir(p) else shutil.copyfile)(p, dest)
    put_note(base, rel, n)
    print('적었습니다:', rel, '(드라이브에는 다음 회차에 들어갑니다)')
    return 0


def walk(p):
    if os.path.isfile(p):
        return [p]
    return [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]


def fresh_ledger(a):
    """목록은 깃허브에서 새로 읽는다(옛 사본을 보고 없다고 하지 않게). 못 읽으면 가진 사본."""
    if a.ledger:
        return find_ledger(a)
    t = os.path.join(tempfile.gettempdir(), 'bank-list')
    os.makedirs(os.path.join(t, 'bank'), exist_ok=True)
    try:
        for n in ('목록.jsonl', '자리.json', '상태.json'):
            r = subprocess.run(['gh', 'api', '-H', 'Accept: application/vnd.github.raw+json', f'repos/{REPO}/contents/bank/' + urllib.parse.quote(n)], capture_output=True, timeout=60)
            if r.returncode and n == '목록.jsonl':
                raise OSError('목록을 못 받음')
            if not r.returncode:
                with open(os.path.join(t, 'bank', n), 'wb') as f:
                    f.write(r.stdout)
        return t
    except (OSError, subprocess.SubprocessError):
        return find_ledger(a)


def cmd_find(a):
    led, words = fresh_ledger(a), [w.lower() for w in a.words]
    hit = [r for r in rows(led) + feeds(led) if all(w in json.dumps(r, ensure_ascii=False).lower() for w in words)]
    for r in hit[:a.max]:
        print(f"[{r['번호']}] {r['이름']} ({r['종류']}, {r.get('만든날') or r.get('마지막', '')})\n  무엇: {r['무엇']}\n  쓸 곳: {r['쓸곳']}\n  자리: {r['자리']}" + (f"\n  쓴 곳: {', '.join(r['쓴곳'])}" if r.get('쓴곳') else ''))
    print(f'{len(hit)}개' + (f' 가운데 {a.max}개' if len(hit) > a.max else ''))
    return 0


def cmd_used(a):
    led = find_ledger(a)
    rs = rows(led)
    for r in rs:
        if r['번호'] == a.id:
            if a.where not in r.setdefault('쓴곳', []):
                r['쓴곳'].append(a.where)
            write_rows(led, rs)
            print('적었습니다. 장부를 올려 주세요:', r['이름'])
            return 0
    print('그런 번호가 없습니다')
    return 1


# ── 프로젝트 폴더 → 가지 ─────────────────────────────────────────────────────
def stays(base):
    """여기에만 두고 넘기지 않는 파일(계좌 화면 등)과 까닭."""
    return load(os.path.join(base, '석스뱅크/안넘김.json'), {})


def cmd_stay(a):
    rel = os.path.relpath(os.path.abspath(a.path), os.path.abspath(a.box)).replace(os.sep, '/')
    if rel.startswith('..') or not os.path.exists(a.path) or len(a.why.strip()) < 4:
        print('폴더 안에 있는 파일과 까닭을 적어 주세요')
        return 2
    d = stays(a.box)
    d[rel] = a.why.strip()
    save(os.path.join(a.box, '석스뱅크/안넘김.json'), d)
    print('넘기지 않고 여기에만 둠:', rel)
    return 0


def scan(base):
    out, stay = {}, stays(base)
    for f in walk(base):
        rel = os.path.relpath(f, base).replace(os.sep, '/')
        if not SKIP.search(rel) and rel not in stay and os.path.getsize(f):
            out[rel] = f
    return out


def notes_in(base):
    out = [load(p, None) for p in sorted(glob.glob(os.path.join(glob.escape(base), '석스뱅크/적기/*.json')))]
    return [n for n in out if n and n.get('경로') and not check_note(n)]


def bare(paths, notes):
    """설명이 하나도 걸리지 않은 파일. 폴더에 적은 설명은 그 아래 모두에 걸린다."""
    keys = [n['경로'].rstrip('/') for n in notes]
    return [p for p in paths if not any(p == k or p.startswith(k + '/') for k in keys)]


def cmd_left(a):
    b = bare(sorted(scan(a.box)), notes_in(a.box) + (rows(a.ledger) if a.ledger else []))
    for p in b:
        print(p)
    print(f'설명 없는 파일 {len(b)}개')
    return 0


def changed(base, led, src):
    old = load(os.path.join(led, f'bank/올림/{src}.json'), {})
    new, held = {}, []
    cp = os.path.join(tempfile.gettempdir(), 'bank-md5.json')      # 네트워크 폴더를 회차마다 다시 읽지 않게
    memo = load(cp, {})
    for rel, f in sorted(scan(base).items()):
        st = os.stat(f)
        o = old.get(rel)
        if o and o['크기'] == st.st_size and o.get('고친때') == int(st.st_mtime):
            continue
        k = f'{f}|{st.st_size}|{int(st.st_mtime)}'
        if k not in memo:
            memo[k] = '' if secret(f) else md5(f)
        m = memo[k]
        if not m:
            held.append(rel)
            continue
        if o and o['md5'] == m:
            continue
        new[rel] = {'크기': st.st_size, 'md5': m, '고친때': int(st.st_mtime)}
    save(cp, memo)
    return new, held


def cmd_send(a):
    """바뀐 파일을 묶어 장부의 한 가지에 올린다. 뿌리가 없는 커밋이라 가지를 지우면 저장소에 남지 않는다. 한 번에 --mb까지, 남으면 3으로 끝난다."""
    led, base = os.path.abspath(a.ledger), a.box
    url = only_private(led)
    if not a.branch.startswith('claude/'):
        sys.exit('가지 이름은 claude/로 시작해야 합니다')
    new, held = changed(base, led, a.source)
    # 석스님이 채팅에 올리신 것은 계좌 화면일 수 있어, 열어 보고 적기 전에는 넘기지 않는다(12/31)
    wait = [p for p in bare(sorted(new), notes_in(base)) if p.startswith('uploads/')]
    for p in wait:
        del new[p]
    if wait:
        print('열어 보고 add나 stay로 적어야 넘어감:', ', '.join(wait))
    pick, size = {}, 0
    for rel, v in sorted(new.items(), key=lambda x: (x[1]['크기'], x[0])):
        if v['크기'] > 95 << 20:
            print('95MB가 넘어 못 넘김(나눠서 저장해 주세요):', rel)
            continue
        if size and size + v['크기'] > a.mb << 20:
            break
        pick[rel], size = v, size + v['크기']
    known = {(r['경로'], r.get('적은때')) for r in rows(led) if r.get('프로젝트') == a.source}
    notes = [n for n in notes_in(base) if (n['경로'], n.get('적은때')) not in known]
    if held:
        print('키로 보여 넣지 않음:', ', '.join(held))
    if not pick and not notes:
        print('새것 없음')
        return 0
    was = subprocess.run(['git', '-C', led, 'ls-remote', '--heads', 'origin', a.branch], capture_output=True, text=True).stdout.split('\t')[0]
    if was and was != a.over:
        print('앞에 넘긴 가지를 서버가 아직 가져가지 않았습니다. 이미 합친 가지라면 --over', was)
        return 4
    with tempfile.TemporaryDirectory() as t:
        d = os.path.join(t, 'bank-in')
        os.makedirs(d)
        parts, cur, n = [], None, 0
        for rel, v in pick.items():
            if cur is None or n + v['크기'] > PART:
                if cur:
                    cur.close()
                name = f'{len(parts):03}.tar'
                parts.append(name)
                cur, n = tarfile.open(os.path.join(d, name), 'w'), 0
            cur.add(os.path.join(base, rel), rel)
            n += v['크기']
        if cur:
            cur.close()
        save(os.path.join(d, 'manifest.json'), {'프로젝트': a.source, 'files': pick, 'notes': notes, 'parts': parts, '남음': len(new) - len(pick), '설명없음': bare(sorted(scan(base)), notes_in(base)), '때': stamp()})
        g = ['git', '-C', t, '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com', '-c', 'commit.gpgsign=false', '-c', 'core.bigFileThreshold=1m']
        subprocess.run(['git', 'init', '-q', '-b', 'x', t], check=True)
        subprocess.run(g + ['add', '-A'], check=True)
        subprocess.run(g + ['commit', '-qm', f'석스뱅크로 넘기는 것 {len(pick)}개(서버가 넣고 지움)'], check=True)
        subprocess.run(g + ['push', '-q', f'--force-with-lease=refs/heads/{a.branch}:{was}', url, f'x:refs/heads/{a.branch}'], check=True)
    print(f'넘김: 파일 {len(pick)}개 {size / 1e6:.1f}MB, 설명 {len(notes)}개, 남은 파일 {len(new) - len(pick)}개')
    return 3 if len(new) > len(pick) else 0


# ── 서버: 가지 → 드라이브 ───────────────────────────────────────────────────
def gh(path, raw=False, method='GET'):
    req = urllib.request.Request('https://api.github.com/' + path, method=method, headers={
        'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'], 'Accept': 'application/vnd.github.raw+json' if raw else 'application/vnd.github+json', 'User-Agent': 'seoks-bank'})
    r = urllib.request.urlopen(req, timeout=300)
    return r if raw else json.loads(r.read() or b'{}')


def heads():
    r = subprocess.run(['git', 'ls-remote', '--heads', f'https://github.com/{REPO}.git'], capture_output=True, text=True, timeout=60, env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
    if r.returncode:
        raise RuntimeError('가지 목록을 못 봄')
    return dict(reversed(l.split('\trefs/heads/')) for l in r.stdout.splitlines() if '\trefs/heads/claude/' in l)


def seen_path():
    return os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'state/bank_seen.json')


def local_in(led):
    return [(s, b) for s, b in (('서버', SERVER_IN), ('컴퓨터', os.path.join(led, 'bank/넣는곳'))) if os.path.isdir(b) and (scan(b) or notes_in(b))]


def cmd_idle(a):
    """0 = 할 일 없음(실행기 skip_if)."""
    try:
        seen = set(load(seen_path(), []))
        return 1 if any(s not in seen for s in heads().values()) or local_in(a.ledger) else 0
    except Exception as e:
        print(type(e).__name__, str(e)[:100])
        return 0


def D():
    import drive
    return drive


def rc(args, timeout=1800):
    r = D().rclone(args, box=False, timeout=timeout)
    if r.returncode:
        raise RuntimeError('드라이브: ' + D().err(r))
    return r.stdout


def listing(path, timeout=1800):
    return json.loads(rc(['lsjson', '@R:' + path, '-R', '--files-only', '--no-mimetype', '--hash', '--hash-type', 'md5', '--fast-list'], timeout) or '[]')


def push_drive(stage, src, files):
    """stage 아래 파일을 드라이브에 넣고 지문을 맞춘다. 맞은 파일의 {경로: 값}을 돌려준다."""
    dest = f'{ROOT}/{src}'
    lst = os.path.join(stage, '..', 'list.txt')
    with open(lst, 'w', encoding='utf-8') as f:
        f.write('\n'.join(files) + '\n')
    rc(['copy', stage, '@R:' + dest, '--checksum', '--files-from-raw', lst, '--backup-dir', f'@R:{ROOT}/지난판/{src}/{now():%Y%m%d-%H%M}', '--transfers', '3', '--drive-chunk-size', '16M'])
    got = json.loads(rc(['lsjson', '@R:' + dest, '-R', '--files-only', '--no-mimetype', '--hash', '--hash-type', 'md5', '--files-from-raw', lst]) or '[]')
    have = {g['Path']: g for g in got}
    ok = {}
    for rel, v in files.items():
        g = have.get(rel)
        if g and g['Size'] == v['크기'] and (g.get('Hashes') or {}).get('md5') == v['md5']:
            ok[rel] = dict(v, 때=stamp(), id=g.get('ID', ''))
    return ok


def merge_notes(led, src, notes, up):
    rs = {r['번호']: r for r in rows(led)}
    for n in notes:
        if check_note(n):
            continue
        no = hashlib.sha1(f"{src}/{n['경로']}".encode()).hexdigest()[:8]
        fs = {k: v for k, v in up.items() if k == n['경로'] or k.startswith(n['경로'].rstrip('/') + '/')}
        old = rs.get(no, {})
        rs[no] = {**old, **n, '번호': no, '프로젝트': src, '자리': f"{ROOT}/{src}/{n['경로']}", '개수': len(fs), '크기': sum(v['크기'] for v in fs.values()),
                  '쓴곳': old.get('쓴곳', []), 'id': next(iter(fs.values())).get('id', '') if len(fs) == 1 else ''}
    write_rows(led, rs.values())


def cmd_take(a):
    led, done, bad = a.ledger, 0, []
    seen = set(load(seen_path(), []))
    for name, sha in heads().items():
        if sha in seen:
            continue
        try:
            tree = {x['path']: x for x in gh(f'repos/{REPO}/git/trees/{sha}')['tree']}
        except urllib.error.HTTPError:
            continue
        if set(tree) != {'bank-in'}:
            seen.add(sha)
            continue
        sub = {x['path']: x for x in gh(f"repos/{REPO}/git/trees/{tree['bank-in']['sha']}")['tree']}
        man = json.loads(gh(f"repos/{REPO}/git/blobs/{sub['manifest.json']['sha']}", raw=True).read())
        src = re.sub(r'[\\/:*?"<>|]', ' ', man['프로젝트']).strip()[:40]
        up = load(os.path.join(led, f'bank/올림/{src}.json'), {})
        todo = {k: v for k, v in man['files'].items() if up.get(k, {}).get('md5') != v['md5']}
        for part in man['parts']:
            with tempfile.TemporaryDirectory() as t:
                stage = os.path.join(t, 'in')
                os.makedirs(stage)
                if shutil.disk_usage(t).free < 3 << 30:
                    raise RuntimeError('서버 자리가 3GB보다 적어 쉼')
                with gh(f"repos/{REPO}/git/blobs/{sub[part]['sha']}", raw=True) as r, tarfile.open(fileobj=r, mode='r|') as tf:
                    tf.extractall(stage, filter='data')
                here = {k: v for k, v in todo.items() if os.path.isfile(os.path.join(stage, k)) and md5(os.path.join(stage, k)) == v['md5']}
                if here:
                    ok = push_drive(stage, src, here)
                    up.update(ok)
                    done += len(ok)
                    save(os.path.join(led, f'bank/올림/{src}.json'), up)
        miss = [k for k, v in man['files'].items() if up.get(k, {}).get('md5') != v['md5']]
        merge_notes(led, src, man['notes'], up)
        st = load(os.path.join(led, 'bank/상태.json'), {})
        st.setdefault('프로젝트', {})[src] = {'때': stamp(), '파일': len(up), '크기': sum(v['크기'] for v in up.values()), '설명없음': man.get('설명없음', []), '남음': man.get('남음', 0), '못넣음': miss}
        save(os.path.join(led, 'bank/상태.json'), st)
        print(f"{src}: 드라이브에 {done}개, 지문 안 맞음 {len(miss)}개, 설명 {len(man['notes'])}개")
        if miss:
            bad += miss
        else:
            # 넘기는 가지에는 bank-in만 있다(위에서 확인). 그 사이 바뀌지 않았을 때만 지운다
            r = subprocess.run(['git', 'push', '-q', f'--force-with-lease=refs/heads/{name}:{sha}', f'https://github.com/{REPO}.git', f':refs/heads/{name}'], capture_output=True, text=True, timeout=90)
            print('가지 지움' if r.returncode == 0 else '가지를 못 지움: ' + r.stderr[-150:])
            seen.add(sha)
    save(seen_path(), sorted(seen)[-600:] if len(seen) > 600 else sorted(seen))
    for src, base in local_in(led):
        new, _ = changed(base, led, src)
        up = load(os.path.join(led, f'bank/올림/{src}.json'), {})
        ns = notes_in(base)
        told = {k: v for k, v in new.items() if not bare([k], ns)}
        with tempfile.TemporaryDirectory() as t:
            stage = os.path.join(t, 'in')
            for k in told:
                os.makedirs(os.path.dirname(os.path.join(stage, k)), exist_ok=True)
                shutil.copyfile(os.path.join(base, k), os.path.join(stage, k))
            if told:
                up.update(push_drive(stage, src, told))
        save(os.path.join(led, f'bank/올림/{src}.json'), up)
        merge_notes(led, src, ns, up)
        for k, f in scan(base).items():          # 드라이브에 지문까지 맞은 것만 넣는 곳에서 비운다
            if up.get(k, {}).get('md5') == md5(f):
                os.remove(f)
        for p in glob.glob(os.path.join(glob.escape(base), '석스뱅크/적기/*.json')):
            n = load(p, {})
            if not bare([k for k in [n.get('경로', '')]], [{'경로': r['경로']} for r in rows(led)]):
                os.remove(p)
        print(f'{src}: 드라이브에 {len(told)}개')
    return 1 if bad else 0


# ── 서버: 재기와 목록 한 장 ─────────────────────────────────────────────────
def feeds(led):
    """날마다 쌓이는 자료(자료 지도와 장부 자리.json)를 만든 것과 같은 칸으로."""
    out = []
    st = load(os.path.join(led, 'bank/상태.json'), {}).get('갈래', {})
    for g in load(os.path.join(led, 'bank/자리.json'), {}).get('갈래', []):
        m = st.get(g['번호'], {})
        out.append({**{k: g.get(k, '') for k in ('번호', '이름', '무엇', '쓸곳', '자리')}, '종류': '모으는 것', '쓴곳': g.get('쓴곳', []), '마지막': m.get('마지막', ''), '상태': m.get('상태', '')})
    for d, w in load(os.path.join(led, 'bank/자리.json'), {}).get('자료실폴더', {}).items():
        out.append({'번호': 'shelf/' + d, '종류': '그림, 소리, 영상', '이름': d, '무엇': w, '쓸곳': '앱이나 글에 넣을 그림, 소리가 필요할 때', '자리': '드라이브 AI/공용 자료실/' + d, '쓴곳': []})
    for i in load(os.path.join(HUB, 'core/data/catalog.json'), {}).get('items', []):
        out.append({'번호': i['id'], '종류': '모으는 것', '이름': i['name'], '무엇': ' '.join(x for x in (i.get('cat'), i.get('source'), i.get('note')) if x), '쓸곳': i.get('read', ''),
                    '쓴곳': [x['name'] for x in i.get('apps', [])], '자리': i.get('where', ''), '마지막': i.get('last', ''), '상태': '멈춤' if i.get('fresh') == '쉼' else i.get('status', '')})
    return out


def tree_sum(items, depth):
    """[(경로, 크기, 때)] → 폴더마다 {개수, 크기, 마지막}"""
    out = {}
    for p, size, at in items:
        parts = p.split('/')[:-1]
        for k in range(1, min(depth, len(parts)) + 1):
            o = out.setdefault('/'.join(parts[:k]), [0, 0, ''])
            o[0] += 1
            o[1] += size
            o[2] = max(o[2], at)
    return {k: {'개수': v[0], '크기': v[1], '마지막': v[2]} for k, v in out.items()}


def drive_tree(depth=4):
    r = rc(['lsf', '@R:', '-R', '--files-only', '--format', 'pst', '--separator', '\t', '--fast-list', '--drive-root-folder-id', AI_ID], 3000)
    items = []
    for l in r.splitlines():
        p = l.rsplit('\t', 2)
        if len(p) == 3:
            items.append((p[0], max(0, int(p[1] or 0)), p[2][:16]))
    return tree_sum(items, depth), items


def disk_sum(base):
    """폴더 하나를 통째로. 폴더 바로 아래 파일도 센다(사건 장부가 비었다고 나왔던 까닭, 1/1)."""
    t = disk_tree(os.path.dirname(base.rstrip('/')) or '/', 1, os.path.basename(base.rstrip('/')))
    return t


def disk_tree(base, depth=3, only=''):
    items = []
    for f in walk(os.path.join(base, only) if only else base):
        try:
            s = os.stat(f)
            items.append((os.path.relpath(f, base), s.st_size, f'{dt.datetime.fromtimestamp(s.st_mtime, KST):%Y-%m-%d %H:%M}'))
        except OSError:
            pass
    return tree_sum(items, depth)


def cmd_survey(a):
    t, items = drive_tree(4)
    # 학교와 가족 폴더는 이름만 세고 속은 적지 않는다
    t = {k: v for k, v in t.items() if k.count('/') == 0 or not re.search(r'학교|가족|앨범|사진', k)}
    out = {'때': stamp(), '드라이브': t, '파일수': len(items), '서버': {}}
    for p in ('/srv/seoks/data', '/srv/seoks/share', '/srv/seoks/state', '/srv/seoks/cache'):
        if os.path.isdir(p):
            top = [f for f in os.listdir(p) if os.path.isfile(os.path.join(p, f))]
            out['서버'][p] = {'폴더': disk_tree(p, 2), '낱개': len(top), '낱개크기': sum(os.path.getsize(os.path.join(p, f)) for f in top)}
    save(os.path.join(a.ledger, 'bank/조사.json'), out)
    print('드라이브 파일', len(items), '개')
    return 0


def cmd_save(a):
    """서버에만 있는 자료를 통째로 묶어 드라이브로 흘려보낸다(서버 자리를 쓰지 않음). 지문이 맞아야 했다고 적는다."""
    st = load(os.path.join(a.ledger, 'bank/상태.json'), {})
    fail = 0
    for g in load(os.path.join(a.ledger, 'bank/자리.json'), {}).get('서버묶음', []):
        base = g['경로']
        if not os.path.isdir(base):
            continue
        dest = f"AI/원장 보관/서버 자료/{now():%Y}/{now():%m}/{now():%Y%m%d}_{g['번호']}.tar.gz"
        rem, env = D().remote()
        h, n, size, held = hashlib.md5(), 0, 0, 0
        p = subprocess.Popen(['rclone', 'rcat', rem + dest, '--drive-chunk-size', '16M', '--timeout', '120s', '-q'], stdin=subprocess.PIPE, env=env)

        class Out:
            def write(self, b):
                nonlocal size
                h.update(b)
                size += len(b)
                p.stdin.write(b)
                return len(b)

            def flush(self):
                pass
        try:
            with gzip.GzipFile(fileobj=Out(), mode='wb', compresslevel=1) as z, tarfile.open(fileobj=z, mode='w|') as tf:
                for f in sorted(walk(base)):
                    rel = os.path.relpath(f, base)
                    if any(re.search(x, rel) for x in g.get('빼기', [])) or os.path.islink(f):
                        continue
                    if secret(f):
                        held += 1
                        continue
                    try:
                        tf.add(f, rel)
                        n += 1
                    except (FileNotFoundError, PermissionError):
                        pass
        finally:
            p.stdin.close()
            code = p.wait()
        got = json.loads(rc(['lsjson', '@R:' + dest, '--hash', '--hash-type', 'md5', '--no-mimetype']) or '[]') if code == 0 else []
        ok = bool(got) and got[0]['Size'] == size and got[0]['Hashes'].get('md5') == h.hexdigest()
        fail += not ok
        if ok:
            st.setdefault('서버묶음', {})[g['번호']] = {'때': stamp(), '파일': n, '크기': size, '자리': dest, '키로 보여 뺌': held}
        print(g['번호'], '드라이브에 넣음' if ok else '실패', n, '개', f'{size / 1e6:.0f}MB', '뺌', held)
        save(os.path.join(a.ledger, 'bank/상태.json'), st)
    return 1 if fail else 0


def hours(at):
    try:
        t = dt.datetime.fromisoformat(at.replace(' ', 'T'))
        return (now() - (t if t.tzinfo else t.replace(tzinfo=KST))).total_seconds() / 3600
    except (ValueError, AttributeError):
        return None


def measure(led, tree, jobs, runs, st):
    """갈래마다 마지막 날짜와 상태. 일부러 끈 것은 멈춤이고 늦음으로 세지 않는다."""
    out = {}
    for g in load(os.path.join(led, 'bank/자리.json'), {}).get('갈래', []):
        m, last = {'개수': 0, '크기': 0}, []
        for p in g.get('드라이브', []):
            t = tree.get(p)
            if t:
                m['개수'] += t['개수']
                m['크기'] += t['크기']
                last.append(t['마지막'])
        for p in g.get('장부', []) + g.get('허브', []):
            b = os.path.join(led if p in g.get('장부', []) else HUB, p)
            for f in walk(b) if os.path.exists(b) else []:
                m['개수'] += 1
                m['크기'] += os.path.getsize(f)
                d = re.findall(r'(20\d\d)-?([01]\d)-?([0-3]\d)', os.path.relpath(f, b) if f != b else os.path.basename(f))
                last += ['-'.join(x) for x in d if '-'.join(x) <= f'{now():%Y-%m-%d}']
        for p in g.get('서버', []):
            t = disk_sum(p) if os.path.isdir(p) else {}
            m['개수'] += sum(v['개수'] for v in t.values())
            m['크기'] += sum(v['크기'] for v in t.values())
            last += [v['마지막'] for v in t.values()]
        js = [jobs[j] for j in g.get('작업', []) if j in jobs]
        ran = [(runs.get(j['name'], {}).get('last_ok') or '')[:16] for j in js]
        m['마지막'] = max(last + ([] if g.get('드라이브') and last else ran) + [''])
        m['작업'] = max(ran + [''])
        off = bool(js) and all(j.get('enabled') is False for j in js)
        old = hours(m['작업'] if js else m['마지막'])
        m['상태'] = ('멈춤' if g.get('멈춤') or off else '비었음' if not m['개수'] else '늦음' if g.get('시간') and (old is None or old > g['시간']) else '정상')
        k = g.get('서버묶음')
        m['드라이브'] = ('있음' if g.get('드라이브') else (st.get('서버묶음', {}).get(k, {}).get('때', '')[:10] or '없음') if k else (st.get('백업', '')[:10] or '없음'))
        out[g['번호']] = m
    return out


def unknown(led, tree):
    """목록의 어느 갈래에도 걸리지 않은 폴더. 새 자리가 생기면 여기에 저절로 나온다."""
    conf = load(os.path.join(led, 'bank/자리.json'), {})
    gs = conf.get('갈래', [])
    known = {k: [p for g in gs for p in g.get(k, [])] + conf.get('안셈', {}).get(k, []) for k in ('드라이브', '장부')}
    def off(p, ks):
        return not any(p == k or p.startswith(k + '/') or k.startswith(p + '/') for k in ks)
    d = [p for p in tree if p.count('/') <= 1 and off(p, known['드라이브'])]
    d = [p for p in d if not any(p.startswith(q + '/') for q in d)]
    l = [p for p in sorted(os.listdir(led)) if os.path.isdir(os.path.join(led, p)) and not p.startswith('.') and off(p, known['장부'])]
    return ['드라이브 AI/' + p for p in sorted(d)] + ['장부 ' + p for p in l]


def peek(items, folder):
    """설명을 적을 사람이 드라이브를 다시 뒤지지 않게 개수와 파일 이름 몇 개."""
    fs = [p for p, _, _ in items if p.startswith(folder + '/')]
    return {'개수': len(fs), '보기': [p[len(folder) + 1:] for p in fs[::max(1, len(fs) // 6)][:6]]}


def shelf_missing(items, said=()):
    """공용 자료실에 파일은 있는데 목록 시트에 줄이 없는 것. 장부 자리.json의 「자료실폴더」에 폴더째 적은 것은 뺀다."""
    sys.path.insert(0, os.path.join(HUB, 'core/assets'))
    import shelf
    text = '\n'.join(' '.join(r) for r in shelf.read_list())
    fs = [p for p, _, _ in items if p.startswith('공용 자료실/') and not re.search(r'미리보기|지난 모음|00 넣는 곳', p)]
    ok = tuple('공용 자료실/' + d + '/' for d in said)
    return [p for p in fs if not p.startswith(ok or ('\0',)) and os.path.basename(p) not in text and os.path.dirname(p)[len('공용 자료실/'):] + '/' not in text], len(fs)


def book(sheets):
    """[(탭 이름, [칸 너비], [[칸]])]. 칸은 글자나 숫자나 ('링크', 주소, 글자)나 ('굵게', 글자)나 ('빨강', 글자). 첫 굵은 줄이 머리줄."""
    ns = 'http://schemas.openxmlformats.org/'
    head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

    def esc(v):
        return html.escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', '', str(v)))

    def cell(v):
        if v is None or v == '':
            return '<c s="1"/>'
        if isinstance(v, (int, float)):
            return f'<c s="1"><v>{v}</v></c>'
        s = 1
        if isinstance(v, tuple):
            if v[0] == '링크':
                q = lambda x: str(x).replace('"', '""')
                return f'<c s="4" t="str"><f>{esc("HYPERLINK(" + chr(34) + q(v[1]) + chr(34) + "," + chr(34) + q(v[2]) + chr(34) + ")")}</f><v>{esc(v[2])}</v></c>'
            s, v = {'굵게': 2, '빨강': 3, '제목': 5}[v[0]], v[1]
        return f'<c s="{s}" t="inlineStr"><is><t xml:space="preserve">{esc(v)}</t></is></c>'
    al = '<alignment vertical="top" wrapText="1"/>'
    style = (f'<styleSheet xmlns="{ns}spreadsheetml/2006/main"><fonts count="5"><font><sz val="10"/><name val="Arial"/></font><font><b/><sz val="10"/><name val="Arial"/></font>'
             '<font><b/><sz val="10"/><color rgb="FFB3261E"/><name val="Arial"/></font><font><u/><sz val="10"/><color rgb="FF1155CC"/><name val="Arial"/></font><font><b/><sz val="14"/><name val="Arial"/></font></fonts>'
             '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFEFEFEF"/></patternFill></fill></fills>'
             '<borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="6"><xf/>'
             + ''.join(f'<xf fontId="{f}" fillId="{b}" applyFont="1" applyFill="1" applyAlignment="1">{al if i != 5 else "<alignment vertical=%scenter%s/>" % (chr(34), chr(34))}</xf>' for i, f, b in ((1, 0, 0), (2, 1, 2), (3, 2, 0), (4, 3, 0), (5, 4, 0)))
             + '</cellXfs></styleSheet>')
    parts = {'_rels/.rels': f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="r1" Type="{ns}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>', 'xl/styles.xml': style}
    ct = rel = tabs = ''
    for i, (name, widths, data) in enumerate(sheets, 1):
        top = next((k for k, r in enumerate(data, 1) if r and isinstance(r[0], tuple) and r[0][0] == '굵게'), 0)
        pane = f'<sheetViews><sheetView workbookViewId="0"><pane ySplit="{top}" topLeftCell="A{top + 1}" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>' if top else ''
        cols = '<cols>' + ''.join(f'<col min="{k}" max="{k}" width="{w}" customWidth="1"/>' for k, w in enumerate(widths, 1)) + '</cols>'
        parts[f'xl/worksheets/sheet{i}.xml'] = f'<worksheet xmlns="{ns}spreadsheetml/2006/main">{pane}{cols}<sheetData>' + ''.join('<row>' + ''.join(map(cell, r)) + '</row>' for r in data) + '</sheetData></worksheet>'
        ct += f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        rel += f'<Relationship Id="r{i}" Type="{ns}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        tabs += f'<sheet name="{esc(name)}" sheetId="{i}" r:id="r{i}"/>'
    parts['[Content_Types].xml'] = (f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                                    f'<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>{ct}</Types>')
    parts['xl/workbook.xml'] = f'<workbook xmlns="{ns}spreadsheetml/2006/main" xmlns:r="{ns}officeDocument/2006/relationships"><sheets>{tabs}</sheets></workbook>'
    parts['xl/_rels/workbook.xml.rels'] = f'<Relationships xmlns="{ns}package/2006/relationships">{rel}<Relationship Id="r99" Type="{ns}officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, x in parts.items():
            z.writestr(n, head + x)
    return b.getvalue()


def mb(n):
    return f'{n / 1e9:.1f}GB' if n >= 1e9 else f'{n / 1e6:.0f}MB' if n >= 1e6 else f'{n / 1e3:.0f}KB' if n else ''


def go(r):
    if r.get('id'):
        return ('링크', f"https://drive.google.com/file/d/{r['id']}/view", '열기')
    if r.get('폴더id'):
        return ('링크', f"https://drive.google.com/drive/folders/{r['폴더id']}", '폴더 열기')
    return ''


def pool_tab(ix):
    """금융 앱이 만들어 창구에 낸 정보(core/data/POOL.md). 공개 목록과 비공개 목록을 한 표로. 시트는 석스님만 보신다"""
    apps, out = [a for d in ix for a in d.get('apps', [])], []
    if not apps:
        return out
    name = {a['app']: a['name'] for a in apps}
    out += [[('제목', '앱이 만든 정보')], ['금융 앱이 분석해서 만든 것을 다른 앱이 가져다 쓰도록 모은 목록입니다. 회사 기호나 주제로 찾으시면 됩니다.'], [], ['만든 앱', '쓸 수 있는 것', '가져다 쓰는 앱', '마지막으로 낸 때']]
    out += [[a['name'], a['live'], ', '.join(name.get(r, r) for r in a['readers']) or ('빨강', '아직 없음'), str(a['at'])[:16].replace('T', ' ')] for a in apps]
    fix = [f for d in ix for f in d.get('fix', [])]
    out += [[], ['틀린 것을 거둬 다시 만들어야 하는 정보', len(fix), ', '.join(sorted({name.get(f['app'], f['app']) for f in fix})) or '없음'], []]
    out.append([('굵게', h) for h in ('제목', '만든 앱', '회사', '주제', '만든 날', '쓸 수 있는 날', '종류', '보는 쪽', '쓰인 횟수')])
    see = {'up': '좋게 봄', 'down': '나쁘게 봄', 'mixed': '엇갈림'}
    for r in sorted((dict(zip(d['cols'], r)) for d in ix for r in d.get('rows', [])), key=lambda r: (r['day'], r['id']), reverse=True):
        s = r['side']
        s = '회사마다 다름' if isinstance(s, dict) and len(set(s.values())) > 1 else see.get(next(iter(s.values()), None) if isinstance(s, dict) else s, '')
        out.append([r['h'], name.get(r['app'], r['app']), ', '.join(r['firms']), ', '.join(r['topic']), r['day'], r['until'], r['kind'], s, r['used']])
    return out


def sheets(led, st):
    conf = load(os.path.join(led, 'bank/자리.json'), {})
    gs, ms, made = conf.get('갈래', []), st.get('갈래', {}), rows(led)
    pr = st.get('프로젝트', {})
    empty = sum(len(v.get('설명없음', [])) for v in pr.values()) + st.get('자료실설명없음', 0)
    late = [g for g in gs if ms.get(g['번호'], {}).get('상태') in ('늦음', '비었음')]
    nod = [g for g in gs if ms.get(g['번호'], {}).get('드라이브') == '없음' and ms[g['번호']]['상태'] != '멈춤']
    stop = [g for g in gs if ms.get(g['번호'], {}).get('상태') == '멈춤']
    say = lambda x: ', '.join(g['이름'] for g in x) or '없음'
    one = [[('제목', '석스뱅크')], [f"{st.get('잰때', '')[:16].replace('T', ' ')}에 잰 것입니다. 날마다 저절로 새로 씁니다."], [],
           [('굵게', '빠진 것'), ('굵게', '몇 개'), ('굵게', '무엇')],
           ['들어오지 않거나 늦은 자료', len(late), ('빨강', say(late)) if late else '없음'],
           ['드라이브에 아직 없는 자료', len(nod), ('빨강', say(nod)) if nod else '없음'],
           ['설명 없이 들어온 파일', empty, '무엇인지 한 줄을 적어야 합니다' if empty else '없음'],
           ['목록에 없는 새 폴더', len(st.get('모름', [])), ', '.join(st.get('모름', [])) or '없음'],
           ['일부러 멈춘 자료', len(stop), say(stop)], [],
           [('굵게', h) for h in ('자료', '상태', '무엇이 있나', '언제 꺼내 쓰나', '마지막으로 들어온 때', '드라이브에 넣은 때', '개수', '크기', '여는 곳')]]
    for g in gs:
        m = ms.get(g['번호'], {})
        s = m.get('상태', '')
        one.append([g['이름'], ('빨강', s) if s in ('늦음', '비었음') else s, g['무엇'], g['쓸곳'], m.get('마지막', '')[:16].replace('T', ' '), m.get('드라이브', ''), m.get('개수', ''), mb(m.get('크기', 0)),
                    ('링크', g['주소'], '열기') if g.get('주소') else g.get('자리', '')])
    two = [[('굵게', h) for h in ('이름', '종류', '무엇이 들었나', '언제 꺼내 쓰나', '쓴 곳', '만든 날', '여는 곳', '개수', '크기', '태그', '번호')]]
    for r in sorted(made, key=lambda r: (r.get('만든날', ''), r['이름']), reverse=True):
        two.append([r['이름'], r['종류'], r['무엇'] + ('' if r.get('확실', True) else ' (이름만 보고 적음)'), r['쓸곳'], ', '.join(r.get('쓴곳', [])), r.get('만든날', ''), go(r) or r['자리'], r.get('개수', ''), mb(r.get('크기', 0)), ', '.join(r.get('태그', [])), r['번호']])
    three = [[('굵게', h) for h in ('이름', '갈래와 원천', '상태', '마지막으로 들어온 때', '쓰는 앱', '있는 자리', '읽는 법')]]
    for i in load(os.path.join(HUB, 'core/data/catalog.json'), {}).get('items', []):
        three.append([i['name'], f"{i.get('cat', '')}, {i.get('source', '')}", '멈춤' if i.get('fresh') == '쉼' else i.get('status', ''), i.get('last', ''), ', '.join(x['name'] for x in i.get('apps', [])), i.get('where', ''), i.get('read', '')])
    four = [[('굵게', h) for h in ('제목', '낸 곳', '날짜', '요지', '회사', '주제', '쪽')]]
    for c in sorted(load(os.path.join(led, 'reports/cards/index.json'), {}).get('cards', {}).values(), key=lambda c: c.get('date', ''), reverse=True):
        four.append([c.get('title', ''), c.get('broker', ''), c.get('date', ''), c.get('thesis', ''), ', '.join(c.get('tickers') or []), ', '.join(c.get('tags') or []), c.get('pages', '')])
    five = pool_tab([load(os.path.join(HUB, 'core/data/pool/index.json'), {}), load(os.path.join(led, 'pool/index.json'), {})])
    return [('한눈에', [26, 9, 46, 40, 18, 16, 8, 9, 22], one), ('만든 것', [30, 13, 60, 38, 22, 12, 22, 7, 9, 26, 10], two),
            ('날마다 모으는 것', [40, 36, 10, 17, 30, 50, 50], three), ('읽은 리포트', [44, 16, 11, 80, 26, 34, 6], four)] + ([('앱이 만든 정보', [56, 20, 24, 30, 11, 11, 12, 10, 10], five)] if five else [])


def publish(st, data):
    """시트 하나를 통째로 새로 쓴다. 주소는 바뀌지 않는다. 석스님만 보신다(드라이브의 기본, 공유하지 않음)."""
    sys.path.insert(0, os.path.join(HUB, 'core/assets'))
    import shelf
    kind = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    if not st.get('시트'):
        meta = json.dumps({'name': '석스뱅크 목록', 'mimeType': 'application/vnd.google-apps.spreadsheet', 'parents': [AI_ID]}).encode()
        b = b'bank-part'
        body = b'--' + b + b'\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n' + meta + b'\r\n--' + b + b'\r\nContent-Type: ' + kind.encode() + b'\r\n\r\n' + data + b'\r\n--' + b + b'--'
        st['시트'] = json.loads(shelf.api('upload/drive/v3/files?uploadType=multipart&fields=id', 'POST', body, 'multipart/related; boundary=bank-part'))['id']
    else:
        shelf.api(f"upload/drive/v3/files/{st['시트']}?uploadType=media&fields=id", 'PATCH', data, kind)


def folder_ids(led):
    """폴더로 적힌 줄에 여는 주소를 붙인다."""
    rs = rows(led)
    need = [r for r in rs if not r.get('id') and not r.get('폴더id') and r.get('개수')]
    if not need:
        return
    ids = {ROOT + '/' + d['Path']: d['ID'] for d in json.loads(rc(['lsjson', '@R:' + ROOT, '-R', '--dirs-only', '--no-mimetype', '--fast-list']) or '[]')}
    for r in need:
        if ids.get(r['자리']):
            r['폴더id'] = ids[r['자리']]
    write_rows(led, rs)


def cmd_board(a):
    led = a.ledger
    if not os.path.exists(os.path.join(led, 'bank/자리.json')):
        return cmd_survey(a)
    st = load(os.path.join(led, 'bank/상태.json'), {})
    tree, items = drive_tree(4)
    jobs = {j['name']: j for j in load(os.path.join(HUB, 'core/runner/jobs.json'), {}).get('jobs', [])}
    runs = load(os.path.join(HUB, 'core/ops/runner_status.json'), {}).get('jobs', {})
    st['백업'] = (runs.get('backup-drive', {}).get('last_ok') or st.get('백업', ''))[:16]
    st['갈래'] = measure(led, tree, jobs, runs, st)
    st['모름'] = unknown(led, tree)
    st['모름살핌'] = {p: peek(items, p[len('드라이브 AI/'):]) for p in st['모름'] if p.startswith('드라이브 AI/')}
    try:
        miss, n = shelf_missing(items, load(os.path.join(led, 'bank/자리.json'), {}).get('자료실폴더', {}))
        st['자료실설명없음'], st['자료실파일'] = len(miss), n
        st['자료실설명없는것'] = {d: peek(items, d) | {'빠짐': k} for d, k in sorted(collections.Counter(os.path.dirname(p) for p in miss).items())}
    except Exception as e:
        print('자료실 목록을 못 읽음:', type(e).__name__, str(e)[:120])
    st['잰때'] = stamp()
    folder_ids(led)
    publish(st, book(sheets(led, st)))
    save(os.path.join(led, 'bank/상태.json'), st)
    if not a.quiet:
        alarm(led, st)
    print('석스뱅크 목록 새로 씀 https://docs.google.com/spreadsheets/d/' + st['시트'], {k: v['상태'] for k, v in st['갈래'].items() if v['상태'] != '정상'}, '모름', st['모름'])
    return 0


def alarm(led, st):
    """이틀 이어서 늦으면 한 번 알리고, 들어오면 풀렸다고 알린다(core/notify/gate.py 고장)."""
    sys.path.insert(0, os.path.join(HUB, 'core/notify'))
    import gate
    was = st.setdefault('늦은날', {})
    for g in load(os.path.join(led, 'bank/자리.json'), {}).get('갈래', []):
        no, s = g['번호'], st['갈래'][g['번호']]
        if s['상태'] in ('늦음', '비었음'):
            was.setdefault(no, f'{now():%Y-%m-%d}')
            if g.get('알림') and was[no] < f'{now():%Y-%m-%d}':
                gate.outage('bank-' + no, {'무엇': f"석스뱅크에 {g['이름']} 자료가 들어오지 않고 있습니다", '영향': f"마지막으로 들어온 때는 {s['마지막'][:10] or '없음'}입니다. 앞에 모은 것은 그대로 있습니다.",
                                           '하는 중': '서버가 다음 회차에 다시 받아 봅니다.', '하실 일': '급하지 않습니다. 채팅에 「석스뱅크 빠진 것 채워」라고 쓰시면 됩니다.'})
        elif was.pop(no, None):
            gate.clear('bank-' + no, '빠진 자료가 다시 들어왔습니다.')


def main():
    ap = argparse.ArgumentParser(description='석스뱅크')
    s = ap.add_subparsers(dest='cmd', required=True)
    p = s.add_parser('add'); p.add_argument('path')
    for k in ('kind', 'name', 'what', 'use', 'tags'):
        p.add_argument('--' + k, default='')
    p.add_argument('--from', dest='src', default=''); p.add_argument('--box'); p.add_argument('--ledger')
    p = s.add_parser('find'); p.add_argument('words', nargs='+'); p.add_argument('--max', type=int, default=15); p.add_argument('--ledger')
    p = s.add_parser('used'); p.add_argument('id'); p.add_argument('where'); p.add_argument('--ledger')
    p = s.add_parser('stay'); p.add_argument('path'); p.add_argument('--why', required=True); p.add_argument('--box', default=BOX)
    p = s.add_parser('left'); p.add_argument('--box', default=BOX); p.add_argument('--ledger')
    p = s.add_parser('send'); p.add_argument('--box', default=BOX); p.add_argument('--ledger', required=True); p.add_argument('--branch', required=True); p.add_argument('--source', required=True); p.add_argument('--mb', type=int, default=110); p.add_argument('--over', default='')
    for k in ('idle', 'take', 'save', 'survey', 'board'):
        p = s.add_parser(k); p.add_argument('--ledger', required=True)
        if k == 'board':
            p.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    return globals()['cmd_' + a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
