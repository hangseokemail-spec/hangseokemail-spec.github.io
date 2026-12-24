"""서버 디스크 살피기·임시 파일 정리·감시 (O-hq-서버공간, 2026-12-03 선생님 "급하게 쓸거 아니면 구글 드라이브에 넣어서 보관해.
룰을 바꾸고 이 공간을 효율적으로 쓰자"). 서버 실행기 작업 disk-survey-1203(한 번)·disk-watch(매시)가 부른다. 클로드 토큰 0.

  disk.py survey --out core/ops/disk_survey.json        df + /tmp·/srv/seoks 큰 것 목록(이름·크기·주인·이름 갈래별 개수)
  disk.py clean  --hours 48 [--dry]                      실행기 사용자 몫 /tmp·<뿌리>/tmp 항목 중 그 시간 넘게 안 바뀐 것 지움
                                                          (지금 열린 파일이 있는 항목은 건너뜀 — /proc/*/fd 확인)
  disk.py dedupe                                          같은 저장소 사본끼리 똑같은 git 객체를 하드 링크로 합침(watch도 매번)
  disk.py share [--dry]                                   저장소 사본이 백업 거울의 git 객체를 빌려 쓰게 해 겹친 몫을 비움(watch도 매번)
  disk.py watch  --out core/ops/disk.json                매시 df. 80% 넘으면 휴대폰 한 줄(하루 한 번), 90% 넘으면 72시간 지난
                                                          임시 파일 정리 + 허브 core/signal/hq/inbox/ 에 '즉시' 편지(하루 한 번)

키·본문은 다루지 않는다. 기록에는 경로·크기만(긴 글자열은 가림)."""
import argparse, datetime as dt, filecmp, json, os, pwd, re, shutil, subprocess, sys, time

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


def du_k(path, depth=1):
    """du -x -k -d N → [(크기KB, 경로)] (못 읽는 곳은 건너뜀)"""
    try:
        r = subprocess.run(['du', '-x', '-k', '-d', str(depth), path], capture_output=True, text=True, timeout=600)
    except Exception:
        return []
    out = []
    for line in r.stdout.splitlines():
        p = line.split('\t', 1)
        if len(p) == 2 and p[0].isdigit():
            out.append((int(p[0]), p[1]))
    return out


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
    srv = [(k, p) for k, p in du_k(ROOT, 4) if p != ROOT]   # 깊이 4 — 저장소 사본·집 폴더 어느 것이 큰지까지(12/23)
    srv.sort(reverse=True)
    rep['srv_top'] = [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p)} for k, p in srv[:60]]
    # 디스크 전체에서 큰 것(12/22 — 82%인데 /srv/seoks·/tmp를 다 더해도 절반이 안 됐음). 못 읽는 폴더는 빠지니 합이 used_gb보다 작다
    whole = sorted(((k, p) for k, p in du_k('/', 3) if p != '/' and k > 300 * 1024), reverse=True)
    rep['root_top'] = [{'gb': round(k / 1024 / 1024, 2), 'path': mask(p)} for k, p in whole[:40]]
    rep['root_files'] = [{'gb': round(os.lstat(p).st_size / GB, 2), 'path': p} for p in (os.path.join('/', n) for n in os.listdir('/'))
                         if os.path.isfile(p) and not os.path.islink(p) and os.lstat(p).st_size > GB // 4]
    for p in ('/var/log/journal', '/var/cache', '/home/seoks-agent'):
        t = du_k(p, 0)
        rep['other'][p] = round(t[-1][0] / 1024 / 1024, 2) if t else '못 읽음'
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
    if before < min_mb * 1024:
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
    print(f'조종 사본 .git 객체 {before // 1024}MB → {after // 1024}MB', flush=True)
    return before - after


def share_objects(min_mb=60, dry=False):
    """저장소 사본들이 백업 거울(<뿌리>/backup/mirror/<저장소>.git)의 git 객체를 빌려 쓰게 함(objects/info/alternates).
    거울에 있는 객체는 사본에서 덜어 내고, 거울에 없는 것(아직 못 올린 커밋 포함)은 사본에 그대로 남긴다.
    하드 링크(dedupe_clones)는 묶음(pack)이 똑같아야만 합쳐지는데 사본마다 다르게 받아 거의 안 합쳐졌다(12/24: 사본 22GB 중 절반이 .git).
    사본을 쓰는 작업이 있으면(저장소 잠금) 건너뛰고 다음 시각에 다시 본다. 거울이 사라지면 runner.ensure_repo가 사본을 새로 받는다."""
    import fcntl
    base, rep = os.path.join(ROOT, 'repos', 'all'), {'n': 0, 'gb': 0, 'busy': 0, 'bad': []}
    todo = [(os.path.join(base, n), n.split('@')[0], 'repo-' + n) for n in (sorted(os.listdir(base)) if os.path.isdir(base) else [])
            if '@' in n and not n.endswith('.new')]
    freed = 0 if dry else trim_control()
    for d, repo, lock in todo:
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


def pushed_clean(repo):
    """커밋 안 한 파일·안 올린 커밋·stash가 하나도 없는 사본인가(확인이 안 되면 거짓)."""
    def out(*a):
        r = subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            raise RuntimeError(a[0])
        return r.stdout.strip()
    try:
        return not (out('status', '--porcelain') or out('log', '--oneline', '-1', 'HEAD', '--branches', '--not', '--remotes')
                    or out('stash', 'list'))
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


def watch(a):
    t = now()
    gb = dead_bundles()
    clones = clean_clones()
    linked = dedupe_clones()
    shared = share_objects()
    if df('/')['pct'] >= 85:   # npm 내려받기 캐시는 다시 받으면 되는 것(12/23 약 1GB)
        cache = os.path.join(ROOT, 'home', '.npm', '_cacache')
        if os.path.isdir(cache) and not any(o.startswith(cache) for o in open_paths()):
            shutil.rmtree(cache, ignore_errors=True)
    d = df('/')
    state_p = os.path.join(ROOT, 'state', 'disk_watch.json')
    try:
        state = json.load(open(state_p))
    except Exception:
        state = {}
    today = t.strftime('%Y-%m-%d')
    rec = {'at': t.strftime('%Y-%m-%d %H:%M'), **d, 'level': 'ok'}
    if gb:
        rec['dead_bundles_gb'] = gb
    if clones['n']:
        rec['clones'] = clones
    if linked['gb']:
        rec['dedupe'] = linked
    if shared['gb'] or shared['bad']:
        rec['share'] = shared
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
    elif d['pct'] >= 80:
        rec['level'] = 'warn'
        if state.get('warn') != today:
            state['warn'] = today
            notify(f"서버 디스크 {d['pct']}%(남은 {d['free_gb']}GB) — 80% 넘음. 90%가 되면 자동 정리")
    if d['pct'] >= 50 and state.get('over50') != today:
        # 12/17 20:28 석스님 "필요없는건 바로바로 정리 … 50% 넘으면" — 하루 한 번: 48시간 지난 임시 파일 정리 + 무엇이 큰지 조사 +
        # 드라이브 백업(backup-drive) 깨우기. 남는 게 50% 넘으면 조사 결과를 보고 원인 작업을 전략실이 고친다(편지 없음 — disk.json·disk_survey.json으로).
        state['over50'] = today
        if rec['level'] == 'ok':
            rec['level'] = 'over50'
        if rec['level'] != 'high':   # 90%를 넘은 회차는 위에서 이미 정리함 — 조사는 급할 때도 한다
            rec['clean'] = clean(48)
        rec['after'] = df('/')
        try:
            survey(argparse.Namespace(out=os.path.join(HUB, 'core', 'ops', 'disk_survey.json')))
        except Exception as e:  # noqa
            rec['survey_err'] = str(e)[:120]
        try:   # 12/17 석스님 "주기적으로 하거나 50% 넘으면 하거나" — 6일 안에 성공한 백업이 있으면 또 하지 않음(드라이브 4벌이 4일치로 줄어들던 것, 12/22)
            k = os.path.join(HUB, 'core', 'runner', 'kick', 'backup-drive.txt')
            os.makedirs(os.path.dirname(k), exist_ok=True)
            if backup_age_days() > 6:
                open(k, 'w', encoding='utf-8').write(f"{rec['at']} 디스크 {d['pct']}% — 50% 넘어 드라이브 백업(disk-watch)\n")
        except Exception:
            pass
    write(state_p, state)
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
    h = sp.add_parser('share'); h.add_argument('--dry', action='store_true'); h.add_argument('--min-mb', type=int, default=60)
    a = ap.parse_args()
    if a.cmd == 'survey':
        survey(a)
    elif a.cmd == 'clean':
        clean(a.hours, a.dry, a.prefix)
    elif a.cmd == 'dedupe':
        dedupe_clones()
    elif a.cmd == 'share':
        share_objects(a.min_mb, a.dry)
    else:
        watch(a)


if __name__ == '__main__':
    main()
