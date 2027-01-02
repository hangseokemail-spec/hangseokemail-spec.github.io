"""서버 디스크 살피기·임시 파일 정리·감시 (O-hq-서버공간, 2026-12-03 선생님 "급하게 쓸거 아니면 구글 드라이브에 넣어서 보관해.
룰을 바꾸고 이 공간을 효율적으로 쓰자"). 서버 실행기 작업 disk-survey-1203(한 번)·disk-watch(하루 여섯 번)가 부른다. 클로드 토큰 0.

  disk.py survey --out core/ops/disk_survey.json        df + /tmp·/srv/seoks 큰 것 목록(이름·크기·주인·이름 갈래별 개수)
  disk.py clean  --hours 48 [--dry]                      실행기 사용자 몫 /tmp·<뿌리>/tmp 항목 중 그 시간 넘게 안 바뀐 것 지움
                                                          (지금 열린 파일이 있는 항목은 건너뜀 — /proc/*/fd 확인)
  disk.py dedupe                                          같은 저장소 사본끼리 똑같은 git 객체를 하드 링크로 합침(watch도 매번)
  disk.py share [--dry]                                   저장소 사본이 백업 거울의 git 객체를 빌려 쓰게 해 겹친 몫을 비움(watch도 매번)
  disk.py rest [--dry]                                    드물게 도는 작업의 따로 사본에서 작업 파일을 치움(.git은 남김 — 다음 회차가 다시 펼침)
  disk.py growth                                          쌓이는 원인별 크기를 하루 한 번 적고 하루에 얼마나 느는지 계산(core/ops/disk_growth.json)
  disk.py offload [--dry] [--urgent]                       core/ops/offload.json 목록만 드라이브로 옮기고 확인된 것만 비움(70%·90%·목표 50%)
  disk.py watch  --out core/ops/disk.json                매시 df. 80% 넘으면 휴대폰 한 줄(하루 한 번), 90% 넘으면 72시간 지난
                                                          임시 파일 정리 + 허브 core/signal/hq/inbox/ 에 '즉시' 편지(하루 한 번)

키·본문은 다루지 않는다. 기록에는 경로·크기만(긴 글자열은 가림)."""
import argparse, datetime as dt, filecmp, json, os, pwd, re, shutil, subprocess, sys, tarfile, tempfile, time

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
# 편지·조사·깨우기 파일은 '지금 도는 저장소 사본'(이 파일이 든 곳)에 쓴다. RUNNER_HUB는 조종 사본이라 거기 쓰면 커밋되지 않고 곧 지워진다(12/22)
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP_DIRS = ['/tmp', os.path.join(ROOT, 'tmp')]
GB = 1024 ** 3


def now():
    return dt.datetime.now(KST)


def mask(s):
    return re.sub(r'[A-Za-z0-9_\-]{24,}', '[가림]', s)


def df(path='/'):
    u = shutil.disk_usage(path)
    return {'total_gb': round(u.total / GB, 1), 'used_gb': round(u.used / GB, 1), 'free_gb': round(u.free / GB, 1),
            'pct': round(u.used / u.total * 100, 1)}


DEADLINE = [None]   # watch가 정한 끝낼 시각(time.time). 실행기 한도(45분)에 끊기면 '오늘 했음'과 기록이 통째로 사라지므로 그 전에 스스로 멈춘다(12/31)
WATCH_S = 25 * 60


def left():
    """watch가 더 쓸 수 있는 초. 손으로 부른 명령은 한도가 없다."""
    return 1e9 if DEADLINE[0] is None else DEADLINE[0] - time.time()


def du_k(path, depth=1):
    """du -x -k -d N → [(크기KB, 경로)] (못 읽는 곳은 건너뜀, 시간이 모자라면 빈 목록)"""
    if left() <= 0:
        return []
    try:
        r = subprocess.run(['du', '-x', '-k', '-d', str(depth), path], capture_output=True, text=True, timeout=min(600, left()))
    except Exception:
        return []
    out = []
    for line in r.stdout.splitlines():
        p = line.split('\t', 1)
        if len(p) == 2 and p[0].isdigit():
            out.append((int(p[0]), p[1]))
    return out


SPLIT = ('/', '/srv', ROOT, os.path.join(ROOT, 'repos'), os.path.join(ROOT, 'repos', 'all'))   # 이 폴더들은 통째로 재지 않고 안의 폴더마다 따로 잰다


def pieces():
    """디스크 전체를 나눈 조각 폴더 [경로]와 나눈 폴더에 바로 든 파일 크기 {폴더: KB}. 다른 디스크(/proc 등)와 링크는 뺀다."""
    dev, out, loose = os.lstat(SPLIT[0]).st_dev, [], {}
    for base in dict.fromkeys(SPLIT):
        for n in (sorted(os.listdir(base)) if os.path.isdir(base) else []):
            p = os.path.join(base, n)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if st.st_dev != dev or os.path.islink(p) or p in SPLIT:
                continue
            if os.path.isdir(p):
                out.append(p)
            else:
                loose[base] = loose.get(base, 0) + st.st_blocks // 2
    return out, loose


def tree_path():
    return os.path.join(ROOT, 'state', 'disk_tree.json')


def load_tree():
    try:
        with open(tree_path(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def sweep(budget=1e9, fresh=False):
    """디스크 전체를 조각마다 재서 하나 끝날 때마다 적어 둔다. budget초를 쓰면 멈추고 다음 회차가 남은 조각부터 잇는다. 다 재서 새 표가 생기면 참.
    12/31: 한 번에 재던 것이 느린 날 25분 안에 안 끝나 조사가 하루도 완성되지 못했다. 조각 사이의 하드 링크는 조각마다 따로 센다."""
    day, t0, j = now().strftime('%Y-%m-%d'), time.time(), load_tree()
    w = j.get('work') or {}
    if j.get('day') == day and not fresh:
        return False
    if fresh:
        j.pop('day', None)   # 오늘 것이 있어도 새로 재고, 다 못 재면 다음 회차가 잇게
    if fresh or w.get('day') != day:   # 어제 못 끝낸 것은 버리고 새로
        w = {'day': day, 'got': {}, 'bad': {}}
    todo, loose = pieces()
    for p in sorted(todo, key=lambda x: w['bad'].get(x, 0)):   # 지난번에 시간 안에 못 잰 조각은 뒤로
        if p in w['got'] or w['bad'].get(p, 0) >= 3:
            continue
        if time.time() - t0 > budget or left() <= 60:
            print(f"디스크 조사 {len(w['got'])}/{len(todo)}조각 — 나머지는 다음 회차에")
            write(tree_path(), {**j, 'work': w})
            return False
        r = du_k(p, max(0, 6 - p.count('/')))
        if r:
            w['got'][p] = [[k, q] for k, q in r if k >= 1024 or q == p]
        elif os.path.isdir(p):
            w['bad'][p] = w['bad'].get(p, 0) + 1
        write(tree_path(), {**j, 'work': w})
    if any(p not in w['got'] and w['bad'].get(p, 0) < 3 and os.path.isdir(p) for p in todo):
        return False
    rows = [r for p in todo for r in w['got'].get(p, [])]
    size = {p: w['got'][p][-1][0] for p in todo if w['got'].get(p)}
    for base in sorted(set(SPLIT), key=len, reverse=True):   # 안쪽 폴더부터 더해 올라간다
        if os.path.isdir(base):
            size[base] = loose.get(base, 0) + sum(k for p, k in size.items() if p != base and os.path.dirname(p) == base)
            rows.append([size[base], base])
    write(tree_path(), {'day': day, 'all': rows, 'miss': [p for p in todo if p not in w['got']]})
    return True


def packs(d):
    """[팩 전체 MB, 다른 곳과 하드 링크로 함께 쓰는 MB, 팩 수]"""
    st = [os.lstat(os.path.join(d, n)) for n in (os.listdir(d) if os.path.isdir(d) else [])]
    return [sum(x.st_blocks for x in st) // 2048, sum(x.st_blocks for x in st if x.st_nlink > 1) // 2048, sum(n.endswith('.pack') for n in (os.listdir(d) if os.path.isdir(d) else []))]


def peek(out):
    """재다 만 것까지 그대로 적는다(디스크를 더 읽지 않음, 몇 초). 저장소 사본은 마지막으로 쓴 지 몇 시간인지도."""
    j = load_tree()
    w = j.get('work') or {}
    got = {p: r for p, r in (w.get('got') or {}).items()}
    rows = [x for r in got.values() for x in r] if got else (j.get('all') or [])
    rep = {'at': now().strftime('%Y-%m-%d %H:%M'), 'df': df('/'), 'day': w.get('day') or j.get('day'), 'done': len(got), 'bad': w.get('bad'),
           'left': [mask(p) for p in pieces()[0] if got and p not in got],
           'top': [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p)} for k, p in sorted(rows, key=lambda x: -x[0])[:150] if k > 100 * 1024]}
    base = os.path.join(ROOT, 'repos', 'all')
    rep['clones'] = {}
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        g = os.path.join(base, n, '.git')
        t = max((os.path.getmtime(q) for q in (os.path.join(g, x) for x in ('index', 'HEAD', 'FETCH_HEAD', 'logs/HEAD')) if os.path.exists(q)), default=0)
        rep['clones'][n] = {'쉰 시간': round((time.time() - t) / 3600, 1) if t else None, '비움': os.listdir(os.path.join(base, n)) == ['.git'],
                             '팩MB': packs(os.path.join(g, 'objects', 'pack'))[0]}
    rep['packs'] = {p: packs(os.path.join(ROOT, p, 'objects', 'pack')) for p in ['hub/.git'] + ['backup/mirror/' + n for n in (sorted(os.listdir(os.path.join(ROOT, 'backup', 'mirror'))) if os.path.isdir(os.path.join(ROOT, 'backup', 'mirror')) else [])]}
    rep['tmp'] = [tmp_repo(p) for p in tmp_repos()]
    write(out, rep)


def tmp_repos():
    """임시 폴더의 git 사본 자리(내 것만)."""
    out = []
    for base in TMP_DIRS:
        for dp, dns, fns in os.walk(base) if os.path.isdir(base) else []:
            if '.git' in dns or '.git' in fns:
                dns[:] = []
                if os.stat(dp).st_uid == os.getuid():
                    out.append(dp)
            elif dp[len(base):].count(os.sep) >= 3:
                dns[:] = []
    return out


def tmp_repo(p):
    """누가 언제 만든 임시 사본이고 왜 저절로 안 지워졌나. 파일 이름과 커밋 글은 적지 않는다(공개 저장소)."""
    def g(*a):
        r = subprocess.run(['git', '--no-optional-locks', '-C', p, *a], capture_output=True, text=True, timeout=120)
        return r.stdout.rstrip() if r.returncode == 0 else None
    n = lambda t: None if t is None else len(t.splitlines())
    try:
        return {'path': mask(p), '만든 때': dt.datetime.fromtimestamp(os.stat(os.path.join(p, '.git')).st_ctime, now().tzinfo).strftime('%m-%d %H:%M'), '첫 기록': (g('log', '-g', '--format=%gd', '--date=format:%m-%d %H:%M') or '').splitlines()[-1:],
                '쉰 시간': round((time.time() - (newest_mtime(p) or time.time())) / 3600, 1), '저장소': (g('config', 'remote.origin.url') or '').split('/')[-1], '가지': g('rev-parse', '--abbrev-ref', 'HEAD'),
                '커밋 안 한 파일': n(g('status', '--porcelain')), '안 올린 커밋': n(g('log', '--oneline', 'HEAD', '--branches', '--not', '--remotes')), '따로 둔 것': n(g('stash', 'list')),
                '쓰는 중': any(o == p or o.startswith(p + '/') for o in open_paths()),
                '남은 것': [{'표시': x[:2], '자리': '/'.join(x[3:].strip('"').split('/')[:2])[:60], '끝': os.path.splitext(x.strip('"'))[1], 'KB': sum(k for k, _ in du_k(os.path.join(p, x[3:].strip('"')), 0)[-1:])} for x in (g('-c', 'core.quotepath=off', 'status', '--porcelain') or '').splitlines()[:5]]}
    except (OSError, subprocess.SubprocessError) as e:
        return {'path': mask(p), '못 봄': type(e).__name__}


def tree():
    """마지막으로 다 잰 [(KB, 경로)]. 한 번도 못 쟀으면 빈 목록."""
    return [(k, p) for k, p in load_tree().get('all') or []]


def under(base, depth):
    """tree()에서 base 아래 depth 깊이까지. 못 쟀으면 빈 목록."""
    pre = base.rstrip('/') + '/'
    return [(k, p) for k, p in tree() if p.startswith(pre) and p != '/' and p[len(pre):].count('/') < depth]


def owner(path):
    try:
        return pwd.getpwuid(os.lstat(path).st_uid).pw_name
    except Exception:
        return '?'


def newest_mtime(path, cap=20000):
    """항목 안에서 가장 최근에 바뀐 시각(파일 cap개까지만 봄)"""
    try:
        m = os.lstat(path).st_mtime
    except Exception:
        return None
    if os.path.isdir(path) and not os.path.islink(path):
        n = 0
        for dp, dns, fns in os.walk(path):
            for f in dns + fns:
                try:
                    m = max(m, os.lstat(os.path.join(dp, f)).st_mtime)
                except Exception:
                    pass
                n += 1
                if n >= cap:
                    return m
    return m


def open_paths():
    """지금 열린 파일·작업 폴더(읽을 수 있는 프로세스만)"""
    s = set()
    for pid in os.listdir('/proc'):
        if not pid.isdigit():
            continue
        for sub in ('cwd',):
            try:
                s.add(os.readlink(f'/proc/{pid}/{sub}'))
            except Exception:
                pass
        try:
            for fd in os.listdir(f'/proc/{pid}/fd'):
                try:
                    s.add(os.readlink(f'/proc/{pid}/fd/{fd}'))
                except Exception:
                    pass
        except Exception:
            pass
    return s


def group_name(n):
    """seoks-site-abc123 → seoks-site-*, tmpXyz → tmp*"""
    m = re.match(r'(.+?-)[A-Za-z0-9_]{6,10}$', n)
    if m:
        return m.group(1) + '*'
    g = re.sub(r'[-_.]?[A-Za-z0-9]{6,}$', '*', n)
    return g if g != n else re.sub(r'\d+', '#', n)


def survey(a):
    rep = {'at': now().strftime('%Y-%m-%d %H:%M'), 'df': df('/'), 'tmp_top': [], 'tmp_groups': [], 'srv_top': [], 'other': {}}
    items = []
    for base in TMP_DIRS:
        if not os.path.isdir(base):
            continue
        for k, p in du_k(base, 2):
            if p != base:
                items.append((k, p))
    items.sort(reverse=True)
    rep['tmp_top'] = [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p), 'owner': owner(p),
                       'age_h': round((time.time() - (newest_mtime(p, 3000) or time.time())) / 3600, 1)}
                      for k, p in items[:20]]
    groups = {}
    for base in TMP_DIRS:
        for k, p in du_k(base, 1):
            if p == base:
                continue
            g = (base, group_name(os.path.basename(p)), owner(p))
            c = groups.setdefault(g, [0, 0])
            c[0] += 1
            c[1] += k
    rep['tmp_groups'] = sorted(({'dir': b, 'name': mask(n), 'owner': o, 'count': c, 'gb': round(kb / 1024 / 1024, 2)}
                                for (b, n, o), (c, kb) in groups.items()), key=lambda x: -x['gb'])[:20]
    srv = under(ROOT, 4)   # 깊이 4 — 저장소 사본·집 폴더 어느 것이 큰지까지(12/23)
    srv.sort(reverse=True)
    rep['srv_top'] = [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p)} for k, p in srv[:60]]
    # 디스크 전체에서 큰 것(12/22 — 82%인데 /srv/seoks·/tmp를 다 더해도 절반이 안 됐음). 못 읽는 폴더는 빠지니 합이 used_gb보다 작다
    whole = sorted(((k, p) for k, p in under('/', 3) if k > 300 * 1024), reverse=True)
    rep['root_top'] = [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p)} for k, p in whole[:40]]
    rep['root_files'] = [{'gb': round(os.lstat(p).st_size / GB, 2), 'path': p} for p in (os.path.join('/', n) for n in os.listdir('/'))
                         if os.path.isfile(p) and not os.path.islink(p) and os.lstat(p).st_size > GB // 4]
    size = {p: k for k, p in tree()}
    for p in ('/var/log/journal', '/var/cache', '/home/seoks-agent'):
        rep['other'][p] = round(size[p] / 1024 / 1024, 2) if p in size else '못 읽음'
    if not size:
        print('디스크 전체를 아직 다 못 잼 — 지난 조사 파일을 그대로 둠')
        return
    if load_tree().get('miss'):
        rep['missed'] = [mask(p) for p in load_tree()['miss']]
    write(a.out, rep)
    print(f"디스크 {rep['df']['pct']}% · /tmp 큰 것 {len(rep['tmp_top'])}개 기록 → {a.out}")


def clean(hours, dry=False, prefix=None):
    me = os.getuid()
    cut = time.time() - hours * 3600
    opened = open_paths()
    freed, n, skipped = 0, 0, 0
    for base in TMP_DIRS:
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            p = os.path.join(base, name)
            try:
                st = os.lstat(p)
            except Exception:
                continue
            if st.st_uid != me or name.startswith(('.X', '.ICE', 'systemd-', 'snap-')):
                continue
            if prefix and not name.startswith(tuple(prefix)):
                continue
            m = newest_mtime(p)
            if m is None or m > cut:
                continue
            if any(o == p or o.startswith(p + '/') for o in opened):
                skipped += 1
                continue
            size = sum(k for k, _ in du_k(p, 0)[-1:]) * 1024
            if not dry:
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    try:
                        os.remove(p)
                    except Exception:
                        continue
            freed += size
            n += 1
    msg = f"{'(시험) ' if dry else ''}{hours}시간 지난 임시 항목 {n}개 {round(freed / GB, 2)}GB 지움 · 열려 있어 건너뜀 {skipped}"
    print(msg)
    return {'n': n, 'gb': round(freed / GB, 2), 'skipped_open': skipped}


def dedupe_clones():
    """같은 저장소 사본끼리(repos/all/<저장소>@…, 허브는 조종 사본 hub 포함) 똑같은 git 객체 파일을 하드 링크 한 벌로 합침.
    객체·팩은 한번 쓰면 안 바뀌고 지울 때도 그 사본의 이름만 빠지므로, 다른 사본과 서로 영향이 없다.
    12/24: 작업마다 따로 두는 사본(own_clone)이 늘어 저장소 사본이 10GB → 22GB, 디스크 90%를 넘겼다."""
    base, groups = os.path.join(ROOT, 'repos', 'all'), {}
    for n in (sorted(os.listdir(base)) if os.path.isdir(base) else []):
        groups.setdefault(n.split('@')[0], []).append(os.path.join(base, n))
    hub = 'hangseokemail-spec.github.io'
    if hub in groups:
        groups[hub].append(os.path.join(ROOT, 'hub'))
    n, freed = 0, 0
    for dirs in groups.values():
        seen = {}   # 객체 폴더 안 경로 → [먼저 본 파일들]
        for d in dirs:
            objs = os.path.join(d, '.git', 'objects')
            for dp, dns, fns in os.walk(objs):
                if dp == objs and 'info' in dns:
                    dns.remove('info')
                for f in fns:
                    if f.startswith('tmp_') or f.endswith(('.lock', '.keep', '.dedup')):
                        continue
                    p = os.path.join(dp, f)
                    firsts = seen.setdefault(os.path.relpath(p, objs), [])
                    try:
                        st = os.lstat(p)
                        for q in firsts:
                            sq = os.lstat(q)
                            if sq.st_ino == st.st_ino:
                                break
                            if sq.st_size == st.st_size and filecmp.cmp(q, p, shallow=False):
                                os.link(q, p + '.dedup')
                                os.replace(p + '.dedup', p)
                                n += 1
                                freed += st.st_size if st.st_nlink == 1 else 0
                                break
                        else:
                            firsts.append(p)
                    except OSError:   # 그 사이 git이 지우거나 옮김 — 다음 회차에
                        continue
    print(f'사본끼리 같은 git 객체 {n}개를 한 벌로 합침 · {round(freed / GB, 2)}GB')
    return {'n': n, 'gb': round(freed / GB, 2)}


def trim_control(min_mb=700):
    """조종 사본(<뿌리>/hub)은 실행기 자체가 읽으므로 거울에 기대지 않는다 — 이틀 지난 옛 객체만 덜어 냄. 비운 KB를 돌려줌."""
    import fcntl
    d = os.path.join(ROOT, 'hub')
    objs = os.path.join(d, '.git', 'objects')
    before = sum(k for k, _ in du_k(objs, 0)[-1:])
    stamp = os.path.join(ROOT, 'state', 'trim_control.stamp')   # 덜어도 큰 사본을 매시간 다시 묶지 않게 일주일에 한 번만
    if before < min_mb * 1024 or (os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < 7 * 86400):
        return 0
    with open(os.path.join(ROOT, 'state', 'locks', 'control.lock'), 'w') as lf:
        try:
            fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            g = ['git', '-C', d, '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'core.bigFileThreshold=16m']
            for a in (['reflog', 'expire', '--expire=2.days', '--expire-unreachable=2.days', '--all'], ['gc', '-q', '--prune=2.days.ago']):
                subprocess.run(g + a, check=True, capture_output=True, timeout=900)
        except (OSError, subprocess.SubprocessError) as e:
            print(f'조종 사본 덜기는 다음에({type(e).__name__})')
            return 0
    after = sum(k for k, _ in du_k(objs, 0)[-1:])
    open(stamp, 'w').close()
    print(f'조종 사본 .git 객체 {before // 1024}MB → {after // 1024}MB', flush=True)
    return before - after


def load_conf(path=None):
    with open(path or os.path.join(HUB, 'core', 'ops', 'offload.json'), encoding='utf-8') as f:
        return json.load(f)


PACKS = (40, 150)   # 거울 팩이 이만큼 넘으면 합침: 백업 앞(01~02시대), 그 밖


BANK = ('^refs/heads/claude/bank-*', '^refs/heads/claude/*-bank')   # bank.py send가 잠깐 올리는 짐 가지. 드라이브에 넣고 지우므로 거울에 둘 까닭이 없다


def skip_bank(d, g):
    """석스뱅크로 넘기는 짐 가지는 거울이 받지 않게(1/1: 하루 1.5GB가 거울에 들어와 가지를 지운 뒤에도 남음)."""
    run = lambda *a, **k: subprocess.run(g + ['-C', d, *a], capture_output=True, text=True, timeout=60, **k)
    had = run('config', '--get-all', 'remote.origin.fetch').stdout.split()
    for b in BANK:
        if b not in had:
            run('config', '--add', 'remote.origin.fetch', b, check=True)
    refs = [r for r in run('for-each-ref', '--format=%(refname)', 'refs/heads/claude').stdout.split() if re.fullmatch(r'refs/heads/claude/(bank-.*|[^/]*-bank)', r)]
    if refs:
        run('update-ref', '--stdin', input=''.join(f'delete {r}\n' for r in refs), check=True)


def drop_bank(d, g, big=5 << 20):
    """거울에 이미 들어온 짐(어느 가지에서도 안 가리키는 5MB 넘는 tar)만 뺀다. 그 밖의 객체는 안 가리켜도 그대로 둔다. 비운 MB.
    백업 스냅숏과 함께 쓰는 팩은 다시 써도 두 벌이 될 뿐이라 백업 바로 앞(01~02시대)에만 손댄다."""
    pack, freed, live = os.path.join(d, 'objects', 'pack'), 0, None
    for n in sorted(os.listdir(pack)):
        p = os.path.join(pack, n)
        if not n.endswith('.pack') or os.path.getsize(p) < big or os.stat(p).st_nlink > 1 and now().hour not in (1, 2):
            continue
        with open(p[:-5] + '.idx', 'rb') as f:
            rows = sorted((int(x.split()[0]), x.split()[1]) for x in subprocess.run(g + ['show-index'], stdin=f, check=True, capture_output=True, text=True, timeout=120).stdout.splitlines())
        ends = [o for o, _ in rows[1:]] + [os.path.getsize(p)]
        load = set()
        for (o, h), e in zip(rows, ends):
            if e - o < big:
                continue
            c = subprocess.Popen(g + ['-C', d, 'cat-file', 'blob', h], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            head = c.stdout.read(262)
            c.kill(); c.stdout.close(); c.wait()
            if head[257:262] == b'ustar':
                load.add(h)
        if load and live is None:
            live = {x.split(' ', 1)[0] for x in subprocess.run(g + ['-C', d, 'rev-list', '--objects', '--all'], check=True, capture_output=True, text=True, timeout=600).stdout.splitlines()}
        load -= live or set()
        if not load:
            continue
        keep = ''.join(h + '\n' for _, h in rows if h not in load)
        new = subprocess.run(g + ['-C', d, 'pack-objects', '-q', '--delta-base-offset', os.path.join(pack, 'pack')], input=keep, check=True, capture_output=True, text=True, timeout=900).stdout.strip() if keep else ''
        if keep:   # 새 팩에 다 들어갔는지 세어 본 뒤에만 옛 팩을 지운다
            with open(os.path.join(pack, f'pack-{new}.idx'), 'rb') as f:
                got = subprocess.run(g + ['show-index'], stdin=f, check=True, capture_output=True, text=True, timeout=120).stdout.splitlines()
            if {x.split()[1] for x in got} != set(keep.split()):
                raise subprocess.SubprocessError('짐을 뺀 팩이 모자람')
        size = os.path.getsize(p)
        for ext in ('.idx', '.rev', '.bitmap', '.keep', '.pack'):   # idx부터 지워야 다른 git이 반쪽 팩을 보지 않는다
            if os.path.exists(p[:-5] + ext):
                os.remove(p[:-5] + ext)
        freed += size - (os.path.getsize(os.path.join(pack, f'pack-{new}.pack')) if keep else 0)
    if freed:
        print(f'거울 {os.path.basename(d)}: 석스뱅크 짐 {freed >> 20}MB 뺌', flush=True)
    return freed >> 20


def refresh_mirrors(repos):
    """사본이 빌려 쓰는 거울을 매시간 최신으로 — 거울이 하루 묵으면 그날 새 커밋이 사본마다 한 벌씩 쌓인다(12/24: 허브 하루 0.2GB × 사본 11개).
    거울에서는 아무것도 버리지 않는다(기하 묶기는 작은 팩을 합치기만 함). 03시 백업이 도는 때는 건너뜀."""
    g = ['git', '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'core.packedGitLimit=128m', '-c', 'core.bigFileThreshold=16m',
         '-c', 'gc.auto=0', '-c', 'maintenance.auto=false']
    bad = []
    if now().hour == 3:
        return bad
    for r in repos:
        d = os.path.join(ROOT, 'backup', 'mirror', r + '.git')
        if not os.path.isdir(d):
            continue
        try:
            # 낱개로 풀지 않고 팩으로 받아야 사본 쪽 낱개가 덜린다(prune-packed는 팩에 든 것만 봄)
            subprocess.run(g + ['-C', d, 'config', 'fetch.unpackLimit', '1'], check=True, capture_output=True, timeout=30)
            skip_bank(d, g)
            subprocess.run(g + ['-C', d, 'remote', 'update', '--prune'], check=True, capture_output=True, timeout=300, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
            # 합치면 백업 스냅숏이 붙잡은 옛 팩이 다음 백업까지 두 벌로 남으므로 03시 백업 바로 앞에만 한다. 팩이 아주 많아지면 아무 때나(1/1)
            drop_bank(d, g)
            packs = sum(n.endswith('.pack') for n in os.listdir(os.path.join(d, 'objects', 'pack')))
            if packs > PACKS[now().hour not in (1, 2)]:
                subprocess.run(g + ['-C', d, 'repack', '-d', '-q', '--geometric=2'], check=True, capture_output=True, timeout=600)
        except (OSError, subprocess.SubprocessError):
            bad.append(r)
    if bad:
        print('거울 새로 고침 못 함:', ', '.join(bad))
    return bad


def cpu_steal(sec=10):
    """서버가 CPU를 다 써서 빼앗기는 몫(%). Lightsail은 버스트를 다 쓰면 이 값이 50~80%로 오르고 모든 작업이 느려진다. 알 수 없으면 0."""
    def read():
        with open('/proc/stat') as f:
            v = [int(x) for x in f.readline().split()[1:9]]
        return sum(v), v[7]
    try:
        a = read(); time.sleep(sec); b = read()
        return round(100 * (b[1] - a[1]) / max(1, b[0] - a[0]))
    except (OSError, ValueError, IndexError):
        return 0


def fit_mirror(repo, grow_mb=500, force=False):
    """거울을 깃허브가 묶어 준 팩으로 갈아 끼운다(12/24: 허브 거울 2.2GB인데 새로 받으면 1.2GB). 서버에서 gc를 돌리면 CPU를 다 써 다른 작업이 밀리므로
    묶는 셈은 깃허브에 맡기고 여기서는 받기만 한다. 지난번에 갈아 끼운 뒤 grow_mb 넘게 커졌을 때만. 깃허브에 없는 객체(지운 갈래)도 버리지 않는다.
    옛 팩은 하드링크 스냅숏(backup/<날짜>)이 03시 백업에서 바뀌어야 디스크에서 빠진다. 새 팩 이름을 돌려줌(안 했으면 None)."""
    d = os.path.join(ROOT, 'backup', 'mirror', repo + '.git')
    pack = os.path.join(d, 'objects', 'pack')
    stamp = os.path.join(ROOT, 'state', f'fit_mirror.{repo}.json')
    if not os.path.isdir(pack):
        return None
    size = lambda: sum(k for k, _ in du_k(os.path.join(d, 'objects'), 0)[-1:]) // 1024
    before = size()
    try:
        with open(stamp, encoding='utf-8') as f:
            last = json.load(f)['mb']
    except (OSError, ValueError, KeyError):
        last = 0
    if not force and (before < 600 or before - last < grow_mb) or df('/')['free_gb'] * 1024 < before * 1.4 + 1536:   # 새로 받는 한 벌과 나머지를 묶을 자리. 2배에 3GB는 디스크가 찰수록 거울을 못 줄이는 고리가 됐다(1/1)
        return None
    g = ['git', '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'pack.deltaCacheSize=32m', '-c', 'core.packedGitLimit=128m',
         '-c', 'core.bigFileThreshold=16m', '-c', 'gc.auto=0', '-c', 'maintenance.auto=false']
    env, tmp = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, d + '.fit'
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        url = subprocess.run(g + ['-C', d, 'config', 'remote.origin.url'], check=True, capture_output=True, text=True, timeout=30).stdout.strip()
        subprocess.run(g + ['clone', '-q', '--mirror', '--no-local', url, tmp], check=True, capture_output=True, timeout=1500, env=env)
        src = os.path.join(tmp, 'objects', 'pack')
        names = [n[:-5] for n in os.listdir(src) if n.endswith('.pack')]
        if len(names) != 1:   # 팩 하나로 오지 않으면 다음에
            return None
        name = names[0]
        for n in os.listdir(pack):
            if n.endswith('.keep'):
                os.remove(os.path.join(pack, n))
        open(os.path.join(pack, name + '.keep'), 'w').close()
        for ext in ('.pack', '.rev', '.idx'):   # idx가 마지막이어야 다른 git이 반쪽 팩을 보지 않는다
            if os.path.exists(os.path.join(src, name + ext)):
                os.replace(os.path.join(src, name + ext), os.path.join(pack, name + ext))
        # keep 붙은 새 팩에 든 것은 빼고 나머지만 한 팩으로. 아무 데서도 안 가리키는 객체도 남긴다(-k)
        subprocess.run(g + ['-C', d, 'repack', '-a', '-d', '-k', '-q'], check=True, capture_output=True, timeout=1500)
        subprocess.run(g + ['-C', d, 'rev-list', '--objects', '--all', '--quiet'], check=True, capture_output=True, timeout=900)
    except (OSError, subprocess.SubprocessError) as e:
        print(f'거울 {repo} 갈아 끼우기 못 함: {type(e).__name__}', flush=True)
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    after = size()
    write(stamp, {'mb': after, 'pack': name, 'at': now().strftime('%Y-%m-%d %H:%M')})
    print(f'거울 {repo}: {before}MB → {after}MB', flush=True)
    return name


def link_control():
    """조종 사본(<뿌리>/hub)이 거울의 큰 팩을 하드 링크로 함께 쓰게 함. 빌려 쓰기(alternates)와 달리 거울이 지워져도 조종 사본에는 파일이 남는다. 비운 KB."""
    import fcntl
    src = os.path.join(ROOT, 'backup', 'mirror', 'hangseokemail-spec.github.io.git', 'objects', 'pack')
    objs = os.path.join(ROOT, 'hub', '.git', 'objects')
    dst = os.path.join(objs, 'pack')
    name = next((n[:-5] for n in sorted(os.listdir(src)) if n.endswith('.keep')), None) if os.path.isdir(src) and os.path.isdir(dst) else None
    try:
        if not name or os.path.samefile(os.path.join(src, name + '.pack'), os.path.join(dst, name + '.pack')):
            return 0
    except OSError:
        pass   # 조종 사본에 아직 없음
    before = sum(k for k, _ in du_k(objs, 0)[-1:])
    os.makedirs(os.path.join(ROOT, 'state', 'locks'), exist_ok=True)
    with open(os.path.join(ROOT, 'state', 'locks', 'control.lock'), 'w') as lf:
        try:
            fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for n in os.listdir(dst):
                if n.endswith('.keep'):
                    os.remove(os.path.join(dst, n))
            open(os.path.join(dst, name + '.keep'), 'w').close()
            for ext in ('.pack', '.rev', '.idx'):
                if os.path.exists(os.path.join(src, name + ext)):
                    q = os.path.join(dst, 'tmp_' + name + ext)
                    os.path.exists(q) and os.remove(q)
                    os.link(os.path.join(src, name + ext), q)
                    os.replace(q, os.path.join(dst, name + ext))   # 이름이 같은 제 팩이 있으면 바꿔 끼움
            subprocess.run(['git', '-C', os.path.dirname(os.path.dirname(objs)), '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'core.packedGitLimit=128m',
                            '-c', 'core.bigFileThreshold=16m', 'repack', '-a', '-d', '-k', '-q'], check=True, capture_output=True, timeout=900)
        except (OSError, subprocess.SubprocessError) as e:
            print(f'조종 사본 팩 함께 쓰기는 다음에({type(e).__name__})')
            return 0
    own = sum(os.lstat(os.path.join(dst, n)).st_blocks // 2 for n in os.listdir(dst) if os.lstat(os.path.join(dst, n)).st_nlink == 1)
    print(f'조종 사본: 거울과 큰 팩을 함께 씀, 따로 가진 팩 {before // 1024}MB → {own // 1024}MB', flush=True)
    return before - own


def rest_clones(conf, dry=False):
    """드물게 도는 작업의 따로 사본(own_clone)에서 작업 파일만 치운다. .git(거울을 빌려 써서 작음)은 남으므로 다음 회차에 runner.ensure_repo가
    그대로 다시 펼친다. conf['rest']에 적힌 이름은 그 시간 넘게, 쓰는 작업이 모두 꺼진 이름은 3시간, 작업표에 없는 이름은 하루 넘게 쉰 것만. 안 올린 커밋·바뀐 파일이 있으면 손대지 않는다."""
    import fcntl
    base, rep = os.path.join(ROOT, 'repos', 'all'), {'n': 0, 'gb': 0, 'kept': []}
    with open(os.path.join(HUB, 'core', 'runner', 'jobs.json'), encoding='utf-8') as f:
        jobs = json.load(f)['jobs']
    known = {j.get('own_clone') for j in jobs} | {c.get('own') for j in jobs for c in j.get('checkouts', [])}
    alive = {x for j in jobs if j.get('enabled', True) for x in [j.get('own_clone'), *(c.get('own') for c in j.get('checkouts', []))]}
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        d, own = os.path.join(base, n), n.rpartition('+')[2]
        g = os.path.join(d, '.git')
        if '+' not in n or n.endswith('.new') or os.path.realpath(d) == os.path.realpath(HUB) or not os.path.isdir(g) or os.listdir(d) == ['.git']:
            continue
        hours = (conf['rest'].get(own) if own in alive else 3) if own in known else 24   # 쓰는 작업이 모두 꺼진 사본은 목록에 없어도 치움
        used = max((os.path.getmtime(p) for p in (os.path.join(g, x) for x in ('index', 'HEAD', 'FETCH_HEAD', 'logs/HEAD')) if os.path.exists(p)), default=time.time())
        if not hours or used > time.time() - hours * 3600:
            continue
        os.makedirs(os.path.join(ROOT, 'state', 'locks'), exist_ok=True)
        with open(os.path.join(ROOT, 'state', 'locks', 'repo-' + n.replace('/', '_') + '.lock'), 'w') as lf:
            try:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                continue
            # stash는 .git에 남으므로 막지 않는다(12/30: 옛 autostash 때문에 꺼진 작업의 사본 1GB가 계속 펼쳐져 있었음)
            if not pushed_clean(d, ignored=True, stash=False) or any(o == d or o.startswith(d + '/') for o in open_paths()):
                rep['kept'].append(n)
                continue
            kb = 0
            for x in os.listdir(d):
                if x == '.git':
                    continue
                p = os.path.join(d, x)
                kb += sum(k for k, _ in du_k(p, 0)[-1:])
                if not dry:
                    shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
            rep['n'] += 1
            rep['gb'] += kb / 1024 / 1024
            print(f"{'(시험) ' if dry else ''}쉬는 사본 {n}: 작업 파일 {kb // 1024}MB 치움", flush=True)
    rep['gb'] = round(rep['gb'], 2)
    print(f"쉬는 사본 {rep['n']}개 · {rep['gb']}GB · 바뀐 것이 있어 남김 {rep['kept']}")
    return rep


def growth(conf, out, tree_=None):
    """쌓이는 원인별 크기를 날짜마다 한 줄(60일). 최근 7일로 하루에 얼마나 느는지와 70%까지 며칠 남았는지를 계산해 빨리 느는 것을 돌려준다."""
    try:
        with open(out, encoding='utf-8') as f:
            old = json.load(f)
        days = old['days']
    except (OSError, ValueError, KeyError):
        old, days = {}, {}
    d, row = df('/'), {}
    for c in conf['causes']:
        ps = [os.path.join(ROOT, p) for p in c['paths']]
        if tree_:   # 나눠 잰 표에서. 1MB보다 작아 표에 없는 폴더는 0
            if any(q == m or q.startswith(m + '/') for q in ps for m in load_tree().get('miss', [])):
                continue
            got = [(q, [(tree_.get(q, 0), q)]) for q in ps]
        else:
            got = [(q, du_k(q, 0)) for q in ps]
        if any(not x and os.path.isdir(q) for q, x in got):   # 시간 안에 못 잼 — 0으로 적으면 줄어든 것처럼 보인다
            continue
        row[c['name']] = round(sum(k for _, x in got for k, _ in x[-1:]) / 1024 / 1024, 2)
    row['전체'] = d['used_gb']
    days[f'{now():%Y-%m-%d}'] = {**days.get(f'{now():%Y-%m-%d}', {}), **row}
    days = dict(sorted(days.items())[-60:])
    since = old.get('since') or (f'{now():%Y-%m-%d}' if tree_ else '')   # 나눠 재기 시작한 날. 그 앞은 사본끼리 함께 쓰는 파일을 한 번만 세어 바로 견줄 수 없다
    keys = [k for k in days if k >= since]
    first = next(k for k in keys if (dt.date.fromisoformat(keys[-1]) - dt.date.fromisoformat(k)).days <= 7)
    span = (dt.date.fromisoformat(keys[-1]) - dt.date.fromisoformat(first)).days
    per = {k: round((v - days[first][k]) / span, 2) for k, v in row.items() if k in days[first]} if span else {}
    room, all_ = d['total_gb'] * conf['start_pct'] / 100 - d['used_gb'], per.get('전체', 0)
    rec = {'at': now().strftime('%Y-%m-%d %H:%M'), 'per_day_gb': per, 'days_to_start': max(0, round(room / all_)) if all_ > 0.01 else None, 'days': days}
    if since:
        rec['since'] = since
    write(out, rec)
    lim = {c['name']: c for c in conf['causes']}
    return [f"{k} {row[k]}GB(하루 {per.get(k, 0):+}GB, 한도 {lim[k]['limit_gb']}GB) — {lim[k]['rule']}" for k in lim if row.get(k, 0) > lim[k]['limit_gb']]


def share_objects(min_mb=60, dry=False, budget=None):
    """저장소 사본들이 백업 거울(<뿌리>/backup/mirror/<저장소>.git)의 git 객체를 빌려 쓰게 함(objects/info/alternates).
    거울에 있는 객체는 사본에서 덜어 내고, 거울에 없는 것(아직 못 올린 커밋 포함)은 사본에 그대로 남긴다.
    하드 링크(dedupe_clones)는 묶음(pack)이 똑같아야만 합쳐지는데 사본마다 다르게 받아 거의 안 합쳐졌다(12/24: 사본 22GB 중 절반이 .git).
    사본을 쓰는 작업이 있으면(저장소 잠금) 건너뛰고 다음 시각에 다시 본다. 거울이 사라지면 runner.ensure_repo가 사본을 새로 받는다."""
    import fcntl
    base, rep = os.path.join(ROOT, 'repos', 'all'), {'n': 0, 'gb': 0, 'busy': 0, 'bad': []}
    todo = [(os.path.join(base, n), n.split('@')[0], 'repo-' + n) for n in (sorted(os.listdir(base)) if os.path.isdir(base) else [])
            if '@' in n and not n.endswith('.new')]
    freed = 0 if dry else trim_control()
    t0 = time.time()
    if budget:   # 이름 차례로 하면 시간이 다해 뒤쪽(장부) 사본은 늘 못 줄인다(1/1 86%). 가장 많이 겹친 것부터
        todo.sort(key=lambda x: -sum(k for k, _ in du_k(os.path.join(x[0], '.git', 'objects'), 0)[-1:]))
    for d, repo, lock in todo:
        if budget and time.time() - t0 > budget:   # 매시간 도는 watch는 이만큼만 — 나머지는 다음 시각에
            break
        objs = os.path.join(d, '.git', 'objects')
        src = os.path.join(ROOT, 'backup', 'mirror', repo + '.git', 'objects')
        if not os.path.isdir(objs) or not os.path.isdir(src):
            continue
        alt = os.path.join(objs, 'info', 'alternates')
        try:
            with open(alt, encoding='utf-8') as f:
                linked = src in f.read().split('\n')
        except OSError:
            linked = False
        before = sum(k for k, _ in du_k(objs, 0)[-1:])
        if before < min_mb * 1024:
            continue
        if dry:
            print(f'(시험) {os.path.basename(d)}: .git 객체 {before // 1024}MB · 거울 빌려 쓰기 {"이미 함" if linked else "아직"}')
            rep['n'] += 1
            continue
        os.makedirs(os.path.join(ROOT, 'state', 'locks'), exist_ok=True)
        with open(os.path.join(ROOT, 'state', 'locks', lock.replace('/', '_') + '.lock'), 'w') as lf:
            # 실행기 작업으로 돌 때 이 파일이 든 사본의 잠금은 실행기가 우리 몫으로 이미 쥐고 있다
            if not (os.environ.get('RUNNER_TMP') and os.path.realpath(d) == os.path.realpath(HUB)):
                try:
                    fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    rep['busy'] += 1
                    continue
            try:
                # 거울이 정리(gc)될 때도 사본이 기대는 객체를 지우지 않게
                subprocess.run(['git', '-C', os.path.dirname(src), 'config', 'gc.pruneExpire', 'never'], check=True, capture_output=True)
                for n in os.listdir(os.path.join(objs, 'pack')):   # 지난번에 끊긴 묶기가 남긴 임시 파일
                    q = os.path.join(objs, 'pack', n)
                    if n.startswith(('tmp_', '.tmp-')) and os.lstat(q).st_mtime < time.time() - 3600:
                        os.remove(q)
                if not linked:
                    os.makedirs(os.path.dirname(alt), exist_ok=True)
                    with open(alt, 'a', encoding='utf-8') as f:
                        f.write(src + '\n')
                r = subprocess.run(['git', '-C', d, '-c', 'pack.threads=1', '-c', 'pack.windowMemory=64m', '-c', 'core.packedGitLimit=128m',
                                    '-c', 'core.bigFileThreshold=16m', 'repack', '-a', '-d', '-l', '-q'], capture_output=True, text=True, timeout=1200)
                ok = r.returncode == 0 and subprocess.run(['git', '-C', d, 'rev-list', '--objects', '--quiet', 'HEAD'], capture_output=True, timeout=600).returncode == 0
            except (OSError, subprocess.SubprocessError):
                ok = False
        after = sum(k for k, _ in du_k(objs, 0)[-1:])
        freed += before - after
        rep['n'] += 1
        if not ok:
            rep['bad'].append(os.path.basename(d))
        print(f'{os.path.basename(d)}: .git 객체 {before // 1024}MB → {after // 1024}MB{"" if ok else " (끝까지 못 함)"}', flush=True)
    rep['gb'] = round(freed / 1024 / 1024, 2)
    print(f"거울 빌려 쓰기 {rep['n']}개 · {rep['gb']}GB 비움 · 쓰는 중이라 건너뜀 {rep['busy']} · 못 함 {len(rep['bad'])}")
    return rep


def pushed_clean(repo, ignored=False, stash=True):
    """커밋 안 한 파일·안 올린 커밋·stash가 하나도 없는 사본인가(확인이 안 되면 거짓). ignored면 git이 무시하는 파일(__pycache__ 말고)도 본다."""
    def out(*a):
        r = subprocess.run(['git', '--no-optional-locks', '-C', repo, *a], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(a[0])
        return r.stdout.strip()
    try:
        if ignored and any(x.startswith('!!') and '__pycache__' not in x for x in out('status', '--porcelain', '--ignored').splitlines()):
            return False
        return not (out('status', '--porcelain') or out('log', '--oneline', '-1', 'HEAD', '--branches', '--not', '--remotes')
                    or (stash and out('stash', 'list')))
    except Exception:
        return False


def clean_clones(hours=3):
    """임시 폴더에 남은 git 사본 중 그 시간 넘게 안 바뀌고 모두 원격에 올라간 것만 지움(사본 폴더만 — 옆 파일은 48시간 규칙).
    12/23: API 실행기 일감이 장부 사본(1.5GB 안팎)을 /tmp에 받고 남겨 하루 만에 90%를 넘었다."""
    me, cut, opened, n, freed = os.getuid(), time.time() - hours * 3600, open_paths(), 0, 0
    for base in TMP_DIRS:
        if not os.path.isdir(base):
            continue
        repos = []
        for dp, dns, fns in os.walk(base):
            if '.git' in dns or '.git' in fns:
                repos.append(dp)
                dns[:] = []
            elif dp[len(base):].count(os.sep) >= 3:
                dns[:] = []
        for p in repos:
            try:
                if p == base or os.lstat(p).st_uid != me or (newest_mtime(p) or time.time()) > cut:
                    continue
            except OSError:
                continue
            if any(o == p or o.startswith(p + '/') for o in opened) or not pushed_clean(p):
                continue
            size = sum(k for k, _ in du_k(p, 0)[-1:]) * 1024
            shutil.rmtree(p, ignore_errors=True)
            n, freed = n + 1, freed + size
            print(f'올라간 임시 사본 지움: {mask(p)}')
    return {'n': n, 'gb': round(freed / GB, 2)}


def dead_bundles(hours=3):
    """끊긴 backup-drive가 남긴 <뿌리>/backup/drive-<날짜>/ (저장소 묶음 — 거울에서 언제든 다시 만드는 임시물).
    backup-drive 한도가 60분이라 3시간 넘게 안 바뀐 것은 죽은 회차의 것."""
    base, gb = os.path.join(ROOT, 'backup'), 0
    for n in (os.listdir(base) if os.path.isdir(base) else []):
        p = os.path.join(base, n)
        if re.fullmatch(r'drive-20\d\d-\d\d-\d\d', n) and (newest_mtime(p) or time.time()) < time.time() - hours * 3600:
            gb += sum(k for k, _ in du_k(p, 0)[-1:]) / 1024 / 1024
            shutil.rmtree(p, ignore_errors=True)
            print(f'끊긴 백업 묶음 지움: {n}')
    return round(gb, 2)


SECRET_NAME = re.compile(r'(^|[._-])(env|secret|secrets|token|tokens|credential|credentials|passwd|password|cookie|cookies)([._-]|$)|'
                         r'(^auth\.json|^rclone\.conf|^id_(rsa|ed25519|ecdsa)|\.(key|pem|p12|pfx))$', re.I)
# 기사 주소의 risk-of-death-by-…, musk-hints-at-…가 오픈AI 키로 잡혀 잡지 글 18개가 빠졌다(1/2). 앞 글자로 가리면 \n이나 %3D 뒤의 진짜 키를 놓치므로,
# sk- 뒤 서른두 글자에 대문자가 있거나 줄표 없이 스무 글자가 이어질 때만 키로 본다(주소는 짧은 소문자 낱말의 이음).
SECRET_BODY = re.compile(rb'-----BEGIN [A-Z ]*PRIVATE KEY|sk-ant-[A-Za-z0-9_-]{20}|sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{32}|'
                         rb'sk-(proj-)?(?=[A-Za-z0-9_-]{32})([A-Za-z0-9_-]{0,31}[A-Z]|[A-Za-z0-9_-]{0,31}[A-Za-z0-9]{20})|gh[pousr]_[A-Za-z0-9]{30}|github_pat_[A-Za-z0-9_]{30}|'
                         rb'AIza[A-Za-z0-9_-]{30}|xox[abp]-[A-Za-z0-9-]{20}|"refresh_token"|\d{8,10}:AA[A-Za-z0-9_-]{30}')
DB_NAME = re.compile(r'\.(db|sqlite|sqlite3)(-wal|-shm|-journal)?$', re.I)


def looks_secret(path):
    """키·토큰이 든 것으로 보이는 파일(이름 또는 앞 2MB 안 글자) — 드라이브로 옮기지 않는다. 못 읽으면 그렇다고 본다."""
    if SECRET_NAME.search(os.path.basename(path)):
        return True
    if path.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg', '.webp', '.mp4', '.mp3')):
        return False
    try:
        with open(path, 'rb') as f:
            return bool(SECRET_BODY.search(f.read(2 * 1024 * 1024)))
    except OSError:
        return True


def old_versions(conf, dry=False):
    """conf['versions']: 새 판을 받을 때마다 옛 판이 그대로 남는 프로그램 자리. 실행 링크가 가리키는 것과 하루 안 된 것, 열린 것은 남기고 지운다(다시 받을 수 있음)."""
    gb, opened = 0, open_paths()
    for v in conf.get('versions', []):
        p, links = os.path.join(ROOT, v['path']), os.path.join(ROOT, v['links'])
        if not os.path.isdir(p) or not os.path.isdir(links):
            continue
        used = {os.path.realpath(os.path.join(links, n)) for n in os.listdir(links)}
        if not any(u.startswith(os.path.realpath(p) + os.sep) and os.path.isfile(u) for u in used):   # 지금 판을 못 찾으면 손대지 않음
            continue
        for n in os.listdir(p):
            q = os.path.realpath(os.path.join(p, n))
            if os.path.isfile(q) and n.startswith(v['prefix']) and q not in used and q not in opened and os.path.getmtime(q) < time.time() - 86400:
                gb += os.path.getsize(q) / GB
                dry or os.remove(q)
                print(f"{'(시험) ' if dry else ''}옛 판 지움: {n}")
    return round(gb, 2)


def has_pair(q):
    """데이터베이스와 그 짝(-wal, -shm, -journal)은 따로 떼면 상한다. 짝이 남아 있으면 둘 다 그대로 둔다."""
    return bool(re.search(r'-(wal|shm|journal)$', q)) or any(os.path.exists(q + x) for x in ('-wal', '-shm', '-journal'))


def same(st):
    """올린 그 파일이 맞는지: 크기, 고친 때, 자리 번호, 바뀐 때. 앞의 둘은 크기 셈에도 쓴다."""
    return st.st_size, st.st_mtime_ns, st.st_dev, st.st_ino, st.st_ctime_ns


def offload(dry=False, urgent=None, conf_path=None, routine=False):
    """core/ops/offload.json 목록만: 캐시는 비우고, 오래된 파일은 드라이브로 옮긴다(올림 → md5 대조가 맞은 것만 서버에서 지움).
    70%를 넘으면 시작하고 90%면 더 가까운 날짜까지. 50% 아래로 내려가면 멈춘다. 확인이 안 된 파일은 하나도 지우지 않는다.
    routine(하루 한 번): 사용률과 상관없이 days 지난 것을 옮기고, 캐시는 cache_keep_mb를 넘은 것만 비운다 — 차고 나서 치우지 않게."""
    conf = load_conf(conf_path)
    pct = df('/')['pct']
    rep = {'pct': pct, 'urgent': pct >= conf['urgent_pct'] if urgent is None else urgent, 'moved': 0, 'gb': 0, 'kept_secret': 0, 'unverified': 0, 'items': []}
    if pct < conf['start_pct'] and not dry and not routine:
        return rep
    opened, me, total, held = open_paths(), os.getuid(), 0, []

    def inside(rel):
        p = os.path.realpath(os.path.join(ROOT, rel))
        if os.path.isabs(rel) or not p.startswith(os.path.realpath(ROOT) + os.sep) or not os.path.isdir(p):
            return None
        return p
    for c in conf['caches']:
        p = inside(c['path'])
        if not p or any(o == p or o.startswith(p + '/') for o in opened):
            continue
        size = sum(k for k, _ in du_k(p, 0)[-1:]) * 1024
        if pct < conf['start_pct'] and size < conf.get('cache_keep_mb', 0) * 1024 ** 2:
            continue
        if not dry:
            shutil.rmtree(p, ignore_errors=True)
        total += size
        rep['items'].append({'path': c['path'], 'cache': True, 'gb': round(size / GB, 2)})
    for m in conf['move']:
        if not dry and not routine and df('/')['pct'] < conf['goal_pct']:
            break
        p = inside(m['path'])
        if not p:
            continue
        days, kept, at = (m['urgent_days'] if rep['urgent'] else m['days']), set(), None
        if m.get('keep'):   # 아직 쓸 차례가 안 온 파일의 목록(만드는 작업이 적음). 목록이 없거나 상했으면 예전 기한대로
            try:
                with open(os.path.join(ROOT, m['keep']), encoding='utf-8') as f:
                    k = json.load(f)
                if not isinstance(k['files'], list) or not all(isinstance(x, str) for x in k['files']) or not 0 < float(k['at']) < time.time() + 86400:
                    raise ValueError
                kept, at = set(k['files']), float(k['at'])
            except (OSError, ValueError, KeyError, TypeError):
                days = m['days_no_keep']
        cut, files = time.time() - days * 86400, {}
        for dp, _, fns in os.walk(p):
            for n in fns:
                q = os.path.join(dp, n)
                try:
                    st = os.lstat(q)
                except OSError:
                    continue
                if not os.path.isfile(q) or os.path.islink(q) or st.st_uid != me or st.st_mtime > cut or not st.st_size or q in opened or (DB_NAME.search(n) and not m.get('db')) or has_pair(q) or '\n' in q:
                    continue
                if m.get('keep') and (q in kept or st.st_ctime > (cut if at is None else min(cut, at))):   # 드라이브에서 받은 파일은 고친 날이 옛날이라 서버에 놓인 때로 잰다. 목록을 적은 뒤에 온 것은 아직 안 본 것
                    continue
                if looks_secret(q):
                    rep['kept_secret'] += 1
                    held.append(os.path.relpath(q, ROOT))
                    continue
                files[os.path.relpath(q, p)] = same(st)
        size = sum(x[0] for x in files.values())
        item = {'path': m['path'], 'files': len(files), 'gb': round(size / GB, 2)}
        rep['items'].append(item)
        if not files or dry:
            total += size
            continue
        work = tempfile.mkdtemp(prefix='offload-')
        try:
            src, send, dst = p, sorted(files), f"{conf['dest']}/{m['path']}"
            if m.get('pack'):   # 작은 파일이 수천 개인 자리는 한 묶음으로(드라이브는 파일마다 느리다)
                src = os.path.join(work, 'up')
                os.makedirs(src)
                send = [f'{now():%Y%m%d-%H%M%S}.tar.gz']
                with tarfile.open(os.path.join(src, send[0]), 'w:gz') as tar:
                    for rel in sorted(files):
                        tar.add(os.path.join(p, rel), rel, recursive=False)
                with tarfile.open(os.path.join(src, send[0])) as tar:   # 다시 읽어 크기까지 맞는 것만 옮긴 것으로 친다
                    packed = {x.name for x in tar if x.name in files and x.size == files[x.name][0]}
            lst, ok = os.path.join(work, 'files'), os.path.join(work, 'match')
            with open(lst, 'w', encoding='utf-8') as f:
                f.write('\n'.join(send) + '\n')
            subprocess.run(['rclone', 'copy', src, dst, '--files-from-raw', lst, '--transfers', '4', '--drive-chunk-size', '8M', '--low-level-retries', '5', '-q'],
                           capture_output=True, timeout=1500)
            # 올리기가 일부 실패해도 아래 대조에서 맞은 파일만 지운다
            subprocess.run(['rclone', 'check', src, dst, '--files-from-raw', lst, '--one-way', '--match', ok, '-q'], capture_output=True, timeout=600)
            try:
                with open(ok, encoding='utf-8') as f:
                    match = set(f.read().split('\n')) & set(send)
            except OSError:
                match = set()
            if m.get('pack'):
                match = packed if match else set()
        except (OSError, tarfile.TarError, subprocess.SubprocessError) as e:
            item['err'] = type(e).__name__
            match = set()
        finally:
            shutil.rmtree(work, ignore_errors=True)
        seen_at, late_kept = 0, set()
        if m.get('keep') and days != m.get('days_no_keep'):   # 올리는 사이 새로 적힌 것도 남긴다. 다시 못 읽으면 이번에는 지우지 않는다
            try:
                with open(os.path.join(ROOT, m['keep']), encoding='utf-8') as f:
                    late_kept = set(json.load(f)['files'])
            except (OSError, ValueError, KeyError, TypeError):
                match = set()
        for rel in match:
            q = os.path.join(p, rel)
            if time.time() - seen_at > 1:      # 올리거나 지우는 사이에 열린 것은 남긴다(1초마다 다시 봄)
                opened, seen_at = open_paths(), time.time()
            if q in opened or has_pair(q) or q in late_kept:
                continue
            try:
                st = os.lstat(q)
                if same(st) != files[rel]:   # 올리는 사이 바뀌거나 다른 파일로 갈림 — 남긴다
                    continue
                os.remove(q)
                rep['moved'] += 1
                total += files[rel][0]
            except OSError:
                pass
        item['moved'] = len(match)
        rep['unverified'] += len(files) - len(match)
    if not dry:   # 키로 보여 안 올리고 남긴 파일의 이름. 허브는 공개라 서버에만 적고, 석스뱅크(core/storage/day.py)가 비공개 장부로 옮긴다
        hp = os.path.join(ROOT, 'state', 'offload_held.json')
        try:
            with open(hp, encoding='utf-8') as f:
                held += [x for x in json.load(f) if os.path.exists(os.path.join(ROOT, x))]
        except (OSError, ValueError, TypeError):
            pass
        write(hp, sorted(set(held)))
    rep['gb'] = round(total / GB, 2)
    rep['after'] = df('/')['pct']
    print(('(시험) ' if dry else '') + f"서버 보관: {pct}% → {rep['after']}% · {rep['gb']}GB · 드라이브로 옮김 {rep['moved']}개 · 키로 보여 남김 {rep['kept_secret']} · 확인 안 돼 남김 {rep['unverified']}")
    for i in rep['items']:
        print('  ', json.dumps(i, ensure_ascii=False))
    return rep


def backup_age_days():
    """마지막으로 끝까지 성공한 드라이브 백업이 며칠 전인가(기록이 없으면 아주 오래된 것으로)."""
    try:
        with open(os.path.join(ROOT, 'backup', 'drive_last.json'), encoding='utf-8') as f:
            return (now().date() - dt.date.fromisoformat(json.load(f)['date'])).days
    except (OSError, ValueError, KeyError):
        return 999


def notify(text):
    sys.path.insert(0, os.path.join(HUB, 'core', 'notify'))
    try:
        import send as notify_send
        r = notify_send.send(text)
        print(f'휴대폰 알림: {r}')
    except Exception as e:
        print(f'휴대폰 알림 못 보냄: {type(e).__name__}')


def write(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def stuck_letter(t, moved, d):
    big = sorted(((k, p) for k, p in under(ROOT, 2) if p.count('/') - ROOT.count('/') == 2), reverse=True)[:8]
    lines = '\n'.join(f'  - {mask(p)} {round(k / 1024 / 1024, 1)}GB' for k, p in big)
    goal = '50% 아래' if moved['urgent'] else '70% 아래'
    text = f"서버 디스크 {moved['pct']}% — 정해 둔 것을 드라이브로 옮긴 뒤 {d['pct']}%({goal} 목표). 더 비울 곳을 전략실이 봅니다"
    notify(text)
    p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f"{t:%Y%m%d-%H%M}-서버-보관-{int(d['pct'])}.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(f"# {text}\n\n- 보낸 곳: 서버 disk-watch\n- 받는 곳: hq\n- 급함: 즉시\n"
                f"- 할 일: core/ops/offload.json 목록만으로 {goal}가 안 됐다. 아래 큰 자리 가운데 당장 안 쓰는 것을 찾아 목록에 더하거나 원인 작업을 고친다. 목록 밖은 자동으로 지우지 않았다.\n"
                f"- 큰 자리:\n{lines}\n- 읽을 파일: core/ops/disk.json, core/ops/offload.json, core/storage/README.md 1-1절\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n")


def growth_letter(conf, state, t):
    """원인별 크기를 적고, 한도를 넘은 것이 있으면 한 주에 한 번 편지."""
    over = growth(conf, os.path.join(HUB, 'core', 'ops', 'disk_growth.json'), {p: k for k, p in tree()})
    week = t.strftime('%G-%V')
    if over and state.get('grow_week') != week:   # 규칙이 있는데도 한도를 넘은 원인 — 한 주에 한 번만 편지(휴대폰은 안 울림)
        state['grow_week'] = week
        p = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f'{t:%Y%m%d-%H%M}-서버-쌓이는-원인.md')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write('# 서버에서 정한 크기를 넘어 쌓이는 자리가 있습니다\n\n- 보낸 곳: 서버 disk-watch\n- 받는 곳: hq\n- 급함: 다음 정기\n'
                    '- 할 일: 아래 자리를 만드는 작업을 고치거나, 정말 필요한 크기면 core/ops/offload.json의 limit_gb를 올린다.\n'
                    + ''.join(f'  - {x}\n' for x in over) + '- 읽을 파일: core/ops/disk_growth.json, core/storage/README.md 1-1절\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n')


def io_full(path='/proc/pressure/io'):
    """최근 5분 동안 모든 일이 디스크만 기다린 시간의 비율(%). 못 읽으면 0."""
    try:
        for x in open(path):
            if x.startswith('full '):
                return float(x.split('avg300=')[1].split()[0])
    except (OSError, IndexError, ValueError):
        pass
    return 0.0


def watch(a):
    t = now()
    DEADLINE[0] = time.time() + WATCH_S
    # 디스크가 막혀 다른 작업이 밀릴 때는 급하지 않은 훑기(같은 객체 합치기, 전체 조사)를 다음 회차로(12/31 11:25 디스크 기다림 82%, 줄 19건)
    # 1/1: 80%를 넘으면 막혀 있어도 다 훑게 돼 있어, 하필 가장 막힌 때 매시간 13~40분씩 디스크를 더 읽었다. 90% 아래면 막혔을 때는 쉬는 사본만 치운다
    busy = io_full() >= 50 and df('/')['pct'] < 90
    if busy:
        print(f'디스크가 막혀 있어(최근 5분 {io_full():.0f}%) 합치기와 전체 조사는 다음 회차에')
    gb = dead_bundles()
    clones = clean_clones()
    conf = load_conf()
    old = old_versions(conf)
    linked, shared, rested = {'gb': 0}, {'gb': 0, 'bad': []}, {'n': 0}
    if busy and not 5 <= t.hour < 9 and df('/')['pct'] >= conf['start_pct']:
        rested = rest_clones(conf)
        if df('/')['pct'] >= 80:   # 1/1: 막혔다고 건너뛰는 동안 사본마다 새로 받은 객체가 쌓여 두 시간에 82%에서 89%로 오름
            refresh_mirrors(conf['mirror_hourly'])
            shared = share_objects(budget=300)
    elif not busy and (not 5 <= t.hour < 9 or df('/')['pct'] >= 85):   # 아침 발행 때는 작은 자리를 오래 쥐지 않는다(급할 때만)
        refresh_mirrors(conf['mirror_hourly'])
        if t.hour in (10, 16, 22) or df('/')['pct'] >= 85:   # 모든 사본의 객체를 다 읽는데 한 번에 0.01~0.1GB뿐(12/30 기록) — 하루 세 번만
            linked = dedupe_clones()
        shared = share_objects(budget=900 if df('/')['pct'] >= 75 else 300)
        rested = rest_clones(conf)
    fitted = []
    if t.hour in (1, 2) and cpu_steal() < 20:   # 03시 백업 바로 앞. 갈아 끼우면 옛 팩이 다음 백업까지 날짜 스냅숏에 남아 두 벌이 된다(12/29 18:13에 해서 밤새 2.4GB가 겹침)
        fitted = [r for r in conf['mirror_hourly'] if fit_mirror(r)]
        link_control()
    state_p = os.path.join(ROOT, 'state', 'disk_watch.json')
    try:
        state = json.load(open(state_p))
    except Exception:
        state = {}
    today = t.strftime('%Y-%m-%d')
    routine = state.get('routine') != today   # 하루 한 번은 덜 찼어도 날짜 지난 것을 옮긴다
    state['routine'] = today
    write(state_p, state)   # 하기 전에 적는다. 끝나고 적으면 중간에 끊긴 날 매시간 처음부터 되풀이한다(12/31 00:13~06:24 일곱 번)
    moved = offload(routine=routine) if routine or df('/')['pct'] >= conf['start_pct'] else None
    d = df('/')
    rec = {'at': t.strftime('%Y-%m-%d %H:%M'), **d, 'level': 'ok'}
    if gb:
        rec['dead_bundles_gb'] = gb
    if clones['n']:
        rec['clones'] = clones
    if old:
        rec['old_versions_gb'] = old
    if linked['gb']:
        rec['dedupe'] = linked
    if shared['gb'] or shared['bad']:
        rec['share'] = shared
    if rested['n']:
        rec['rest'] = rested
    if moved:
        rec['offload'] = moved
        if (moved['urgent'] and d['pct'] >= 50 or d['pct'] >= 70) and state.get('offload_stuck') != today and not fitted:   # 방금 거울을 갈아 끼웠으면 03시 백업까지 두 벌이라 부푼 값(1/2 89.4% 가운데 4GB). 편지는 백업 뒤 회차가 씀
            # 목록만으로 못 내려감 — 억지로 지우지 않고 무엇이 큰지 알린다(하루 한 번)
            state['offload_stuck'] = today
            write(state_p, state)
            stuck_letter(t, moved, d)
    if d['pct'] >= 90:
        rec['level'] = 'high'
        rec['clean'] = clean(72)
        after = df('/')
        rec['after'] = after
        box = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
        sent = [n for d_ in (box, os.path.join(box, 'done')) if os.path.isdir(d_) for n in os.listdir(d_) if n.startswith(f'{t:%Y%m%d}-') and '-서버-디스크-' in n]
        if not sent:   # 장부가 아니라 허브에 오늘 편지가 있는지로 본다 — 푸시가 실패한 편지는 다음 시각에 다시 쓴다(12/22)
            first, state['high'] = state.get('high') != today, today
            first and notify(f"서버 디스크 {d['pct']}% — 72시간 지난 임시 파일 정리 뒤 {after['pct']}%. 지휘 본부에 즉시 편지")
            letter = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f"{t:%Y%m%d-%H%M}-서버-디스크-{int(d['pct'])}.md")
            os.makedirs(os.path.dirname(letter), exist_ok=True)
            open(letter, 'w', encoding='utf-8').write(
                f"# 서버 디스크 {d['pct']}% — 자동 정리 뒤 {after['pct']}%\n\n"
                f"- 보낸 곳: 서버 disk-watch\n- 받는 곳: hq\n- 급함: 즉시\n"
                f"- 할 일: 서버 디스크가 90%를 넘었다. 72시간 지난 임시 파일을 지웠고(약 {rec['clean']['gb']}GB) 지금 {after['pct']}%다. "
                f"core/ops/disk.json을 보고 큰 것을 찾아(disk-survey 작업의 once 값을 바꿔 다시 돌리면 core/ops/disk_survey.json) 원인 작업을 고친다.\n"
                f"- 읽을 파일: core/ops/disk.json, core/runner/disk.py, core/skills/seoks-storage/SKILL.md\n- 마감: 없음\n"
                f"- 회신 받을 곳: core/orders/replies/\n")
        if after['pct'] >= 95 and state.get('high95') != today:
            # 12/24 금융 신선도: 90% 편지는 하루 한 통이라 더 차도 알림이 없었다 — 95%를 넘으면 그날 한 통 더(모든 작업이 멈추기 직전)
            state['high95'] = today
            notify(f"서버 디스크 {after['pct']}%(남은 {after['free_gb']}GB) — 95% 넘음, 곧 모든 작업이 멈춤")
            p95 = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox', f"{t:%Y%m%d-%H%M}-서버-디스크95-{int(after['pct'])}.md")
            os.makedirs(os.path.dirname(p95), exist_ok=True)
            open(p95, 'w', encoding='utf-8').write(
                f"# 서버 디스크 {after['pct']}% — 95% 넘음(남은 {after['free_gb']}GB)\n\n- 보낸 곳: 서버 disk-watch\n- 받는 곳: hq\n- 급함: 즉시\n"
                f"- 할 일: 가득 차면 실행기·배포·브리프가 모두 멈춘다. core/ops/disk.json·disk_survey.json에서 큰 자리를 보고, 다시 받을 수 있는 것(저장소 사본·캐시)부터 비운다. 원본은 지우지 않는다.\n"
                f"- 읽을 파일: core/ops/disk.json, core/runner/disk.py\n- 마감: 1시간 안\n- 회신 받을 곳: core/orders/replies/\n")
    elif d['pct'] >= 80:
        rec['level'] = 'warn'
        if state.get('warn') != today:
            state['warn'] = today
            notify(f"서버 디스크 {d['pct']}%(남은 {d['free_gb']}GB) — 80% 넘음. 90%가 되면 자동 정리")
    if d['pct'] >= 50 and state.get('over50') != today:
        # 12/17 20:28 석스님 "필요없는건 바로바로 정리 … 50% 넘으면" — 하루 한 번: 48시간 지난 임시 파일 정리 +
        # 드라이브 백업(backup-drive) 깨우기. 남는 게 50% 넘으면 조사 결과를 보고 원인 작업을 전략실이 고친다(편지 없음 — disk.json·disk_survey.json으로).
        state['over50'] = today
        write(state_p, state)
        if rec['level'] == 'ok':
            rec['level'] = 'over50'
        if rec['level'] != 'high':   # 90%를 넘은 회차는 위에서 이미 정리함 — 조사는 급할 때도 한다
            rec['clean'] = clean(48)
        rec['after'] = df('/')
        try:   # 12/17 석스님 "주기적으로 하거나 50% 넘으면 하거나" — 6일 안에 성공한 백업이 있으면 또 하지 않음(드라이브 4벌이 4일치로 줄어들던 것, 12/22)
            k = os.path.join(HUB, 'core', 'runner', 'kick', 'backup-drive.txt')
            os.makedirs(os.path.dirname(k), exist_ok=True)
            if backup_age_days() > 6:
                open(k, 'w', encoding='utf-8').write(f"{rec['at']} 디스크 {d['pct']}% — 50% 넘어 드라이브 백업(disk-watch)\n")
        except Exception:
            pass
    if not busy and not 5 <= t.hour < 9:   # 무엇이 큰지 하루 한 번 — 회차마다 5분씩 나눠 재고 다 되면 표를 쓴다(아침 발행 때는 쉼)
        try:
            if sweep(300):
                growth_letter(conf, state, t)
                survey(argparse.Namespace(out=os.path.join(HUB, 'core', 'ops', 'disk_survey.json')))
        except Exception as e:  # noqa
            rec['survey_err'] = str(e)[:120]
    write(state_p, state)
    if d['pct'] >= 75:   # 무엇이 큰지 바로 보이게(잰 것만 적음, 몇 초)
        try:
            peek(os.path.join(os.path.dirname(os.path.abspath(a.out)), 'disk_now.json'))
        except Exception as e:  # noqa
            rec['peek_err'] = str(e)[:120]
    try:
        hist = json.load(open(a.out)).get('hist', [])
    except Exception:
        hist = []
    # 허브 커밋을 줄이려고: 괜찮을 때는 6시간마다(0·6·12·18시)와 단계가 바뀔 때만 파일을 고친다
    prev = state.get('last_level')
    state['last_level'] = rec['level']
    write(state_p, state)
    if rec['level'] == 'ok' and prev == 'ok' and t.hour % 6 != 0 and os.path.exists(a.out):
        print(f"디스크 {d['pct']}% (ok) — 기록 안 고침")
        return
    hist = (hist + [{'at': rec['at'], 'pct': d['pct']}])[-48:]
    write(a.out, {**rec, 'goal': '50% 아래(12/17 석스님)', 'hist': hist})
    print(f"디스크 {d['pct']}% ({rec['level']})")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('survey'); s.add_argument('--out', required=True)
    c = sp.add_parser('clean'); c.add_argument('--hours', type=float, default=48); c.add_argument('--dry', action='store_true'); c.add_argument('--prefix', action='append', help='이 이름으로 시작하는 항목만(여러 번)')
    w = sp.add_parser('watch'); w.add_argument('--out', required=True)
    sp.add_parser('dedupe')
    k = sp.add_parser('peek'); k.add_argument('--out', required=True)
    o = sp.add_parser('offload'); o.add_argument('--dry', action='store_true'); o.add_argument('--urgent', action='store_true')
    r = sp.add_parser('rest'); r.add_argument('--dry', action='store_true')
    sp.add_parser('growth')
    m = sp.add_parser('fit'); m.add_argument('repo', nargs='*')
    h = sp.add_parser('share'); h.add_argument('--dry', action='store_true'); h.add_argument('--min-mb', type=int, default=60)
    a = ap.parse_args()
    if a.cmd == 'survey':
        sweep(fresh=True)
        survey(a)
    elif a.cmd == 'clean':
        clean(a.hours, a.dry, a.prefix)
    elif a.cmd == 'peek':
        peek(a.out)
    elif a.cmd == 'dedupe':
        dedupe_clones()
    elif a.cmd == 'offload':
        offload(a.dry, True if a.urgent else None)
    elif a.cmd == 'rest':
        rest_clones(load_conf(), a.dry)
    elif a.cmd == 'fit':
        for x in a.repo:
            fit_mirror(x, force=True)
        link_control()
    elif a.cmd == 'growth':
        print(growth(load_conf(), os.path.join(HUB, 'core', 'ops', 'disk_growth.json')) or '한도를 넘은 자리 없음')
    elif a.cmd == 'share':
        share_objects(a.min_mb, a.dry)
    else:
        watch(a)


if __name__ == '__main__':
    main()
