#!/usr/bin/env python3
"""집 PC 3단계 — 서버 작업표(core/runner/jobs.json)의 home_first 작업을 집에서 먼저(core/home/README.md).

start(cfg, st, me): worker.py가 바퀴마다 — 서버가 올린 표시 core/home/run/<작업>-<시각>.json(10분 안) 중 하나를 claim.py로 잡아 뒤에서 돌린다(빈 자리만큼 — config runner_slots, PC마다 devices).
run <일감 파일>   : 서버 runner.py run_job과 같은 차례 — 사본 최신으로 → skip_if → cmd → 커밋·푸시 → 표시 파일에 done·where. 안 되면 home_failed(서버가 다음 바퀴에 돈다).
작업 사본은 seoks-hq/src/<저장소>@<갈래>, 캐시는 seoks-hq/cache, 비밀값은 seoks-hq/secrets.env(그 작업 env에 적힌 이름만 넘김 — 없으면 안 잡음).
서버 작업표의 배포(deploy-site)는 여기서 잡지 않는다(NEVER) — 집 배포는 따로 도는 3순위 바퀴 core/home/deploy.py(12/20 석스님, 12/19 11:15 공지를 바꿈)."""
import datetime as dt, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasks as T  # noqa: E402 — push_files·jload·jdump·자리

HUB, BASE, KST, NOWIN = T.HUB, T.BASE, T.KST, T.NOWIN
WORK = os.path.join(BASE, 'runner')
OWNER, HUB_REPO = 'hangseokemail-spec', 'hangseokemail-spec.github.io'
AUTHOR = {'news-data': ('seoks-paper-bot', 'seoks-paper-bot@users.noreply.github.com'), 'news': ('seoks-paper-bot', 'seoks-paper-bot@users.noreply.github.com')}
NEVER = {'deploy-site'}
FRESH_MIN = 10
HOME_TAKE_S = 70   # 서버는 100초 뒤 이어받음 — 그보다 30초 앞에서만 잡아 두 곳에서 함께 돌지 않게(서버 쪽 원격 선점은 차례 보기를 멈춰 뺌)
# 12/25 석스님 "켜져있는 컴 우선" — 집이 도중에 꺼져도 서버가 몇 분 안에 이어받게: 선점은 짧게 잡고 도는 동안 늘린다
CLAIM_MIN, RENEW_S, RENEW_MISS = 12, 240, 2


def now():
    return dt.datetime.now(KST)


def jobs():
    return {j['name']: j for j in (T.jload(os.path.join(HUB, 'core', 'runner', 'jobs.json')) or {}).get('jobs', [])}


def secrets(job):
    """(그 작업 env에 적힌 값, 빠진 이름)."""
    have = {}
    try:
        for line in open(os.path.join(BASE, 'secrets.env'), encoding='utf-8-sig'):
            m = re.match(r'\s*(?:export\s+)?([A-Z][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$', line)
            if m:
                have[m[1]] = m[2].strip('"\'')
    except OSError:
        pass
    want = list(job.get('env') or [])
    return {k: have[k] for k in want + list(job.get('env_opt') or []) if have.get(k)}, [k for k in want if not have.get(k)]


def actives():
    """지금 이 PC에서 도는 서버 작업 {선점 키: 기록}(제한 시간 지난 것은 버림)."""
    d = os.path.join(WORK, 'active')
    os.makedirs(d, exist_ok=True)
    old = os.path.join(WORK, 'active.json')      # 예전 한 자리 판 — 남아 있으면 같이 셈
    out = {}
    for p in glob.glob(os.path.join(d, '*.json')) + ([old] if os.path.exists(old) else []):
        a = T.jload(p, {})
        if a and time.time() - a.get('t', 0) < a.get('ttl_s', 3600):
            out[a.get('key', p)] = a
        else:
            try:
                os.remove(p)
            except OSError:
                pass
    return out


def repos_of(job):
    return {f"{job.get('repo', HUB_REPO)}@{job.get('branch', 'main')}"} | {f"{c['repo']}@{c.get('branch', 'main')}" for c in job.get('checkouts', [])}


def slots(cfg):
    """동시에 돌릴 서버 작업 수 — config runner_slots, 없으면 CPU 4개마다 하나(1~4)."""
    n = cfg.get('slots') or cfg.get('runner_slots')
    return int(n) if n else max(1, min(4, (os.cpu_count() or 4) // 4))


def load_now():
    """(CPU 사용 %, 남은 메모리 GB) — 윈도우는 GetSystemTimes 0.5초 차이·GlobalMemoryStatusEx, 리눅스는 /proc. 못 재면 (None, None)."""
    try:
        if os.name == 'nt':
            import ctypes
            import time as _t
            k = ctypes.windll.kernel32
            F = ctypes.c_ulonglong

            def tm():
                i, ke, u = F(), F(), F()
                k.GetSystemTimes(ctypes.byref(i), ctypes.byref(ke), ctypes.byref(u))
                return i.value, ke.value + u.value
            i0, t0 = tm(); _t.sleep(0.5); i1, t1 = tm()
            cpu = 100.0 * (1 - (i1 - i0) / max(1, t1 - t0))

            class M(ctypes.Structure):
                _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', F), ('avail', F), ('pt', F), ('pa', F), ('vt', F), ('va', F), ('ve', F)]
            m = M(); m.len = ctypes.sizeof(M)
            k.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(cpu, 1), round(m.avail / 2**30, 1)
        import time as _t

        def st():
            v = [int(x) for x in open('/proc/stat').readline().split()[1:]]
            return v[3] + v[4], sum(v)
        i0, t0 = st(); _t.sleep(0.5); i1, t1 = st()
        av = next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable'))
        return round(100.0 * (1 - (i1 - i0) / max(1, t1 - t0)), 1), round(av / 2**20, 1)
    except Exception:  # noqa: BLE001
        return None, None


def roomy(cfg):
    """새 작업을 더 잡아도 되나 — CPU가 cpu_max_pct(기본 70) 아래이고 남은 메모리가 free_min_gb(기본 6) 위일 때만.
    석스님이 PC를 쓰시는 중에 느려지지 않게(12/25 11:27 "가장 적극적으로 활용해" — 남는 만큼은 다 씀)."""
    cpu, free = load_now()
    if cpu is None:
        return True, ''
    if cpu > float(cfg.get('cpu_max_pct') or 70):
        return False, f'CPU {cpu:.0f}% — 새로 안 잡음'
    if free < float(cfg.get('free_min_gb') or 6):
        return False, f'남은 메모리 {free}GB — 새로 안 잡음'
    return True, f'CPU {cpu:.0f}% · 남은 메모리 {free}GB'


def on_battery():
    """노트북이 전원에 안 꽂혀 있으면 참(윈도우만 잼, 못 재면 거짓)."""
    if os.name != 'nt':
        return False
    try:
        import ctypes

        class S(ctypes.Structure):
            _fields_ = [('ac', ctypes.c_byte), ('flag', ctypes.c_byte), ('pct', ctypes.c_byte), ('saver', ctypes.c_byte), ('life', ctypes.c_ulong), ('full', ctypes.c_ulong)]
        s = S()
        return bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))) and s.ac == 0
    except Exception:  # noqa: BLE001
        return False


def secret_names():
    """이 PC secrets.env에 있는 이름만(값은 읽지 않음)."""
    out = set()
    try:
        for line in open(os.path.join(BASE, 'secrets.env'), encoding='utf-8-sig'):
            m = re.match(r'\s*([A-Z][A-Z0-9_]*)\s*=\s*\S', line)
            if m:
                out.add(m[1])
    except OSError:
        pass
    return out


def start(cfg, st, me=T.ME):
    """서버가 올린 표시 중 이 PC가 잡을 수 있는 것을 빈 자리만큼 뒤에서 돌린다(12/25 석스님 11:07 "켜져 있을때는 그걸 최대한 먼저 활용해")."""
    sys.path.insert(0, HERE)
    import plan as HP
    dev, run = HP.dev_cfg(cfg, me), actives()
    try:
        import pool_sync
        dev['pool_ok'] = bool(pool_sync.state(os.path.join(WORK, 'root', 'data')).get('ok'))
    except Exception:  # noqa: BLE001
        dev['pool_ok'] = False
    n = slots({**cfg, **dev})
    busy = set().union(*[set(a.get('repos') or []) for a in run.values()]) if run else set()
    st['runner'] = f'도는 중 {len(run)}/{n}' if run else '할 일 없음'
    if dev.get('ac_only') and on_battery():
        st['runner'] += ' · 전원 안 꽂힘 — 새로 안 잡음'
        return
    if len(run) >= n:
        return
    ok, why = roomy({**cfg, **dev})
    if why:
        st['runner'] += ' · ' + why
    if not ok:
        return
    J, P, have = jobs(), HP.load(), secret_names()
    took = []
    marks = {os.path.basename(p): T.jload(p, {}) for p in glob.glob(os.path.join(HUB, 'core', 'home', 'run', '*.json'))}   # 옮기기 전 main 표시
    hr = T.branch_files(['core/home/run'], timeout=40) or {}      # 12/25부터 서버는 home-run 갈래에 올림
    for k, b in hr.items():
        try:
            marks[os.path.basename(k)] = json.loads(b)
        except ValueError:
            pass
    for p in sorted(marks):
        if len(run) + len(took) >= n:
            break
        mk = marks[p]
        job = J.get(mk.get('job'))
        try:
            age = (now() - dt.datetime.fromisoformat(mk['at'])).total_seconds() / 60
        except (KeyError, ValueError):
            continue
        if mk.get('done') or mk.get('home_failed') or not -2 < age < HOME_TAKE_S / 60:
            continue
        if not job or job['name'] in NEVER or not re.fullmatch(re.escape(job['name']) + r'-\d{12}', os.path.basename(p)[:-5]):
            continue
        ok, why = HP.take(job, P, dev, have)
        if not ok:
            st['runner'] += f" · 안 잡음 {job['name']}: {why}"
            continue
        rs = repos_of(job)
        if rs & busy:
            continue      # 같은 저장소 사본을 쓰는 작업이 도는 중 — 다음 바퀴에
        key, ttl = 'runner-' + os.path.basename(p)[:-5], int(job.get('timeout_min', 30)) + 15
        if key in run:
            continue
        if take_hr(key, me) != 'ok':      # 먼저 올린 쪽만(home-run 갈래에 그 선점 파일이 없을 때만 씀)
            continue
        ap = os.path.join(WORK, 'active', key + '.json')
        T.jdump({'key': key, 'job': job['name'], 't': time.time(), 'ttl_s': ttl * 60, 'repos': sorted(rs)}, ap)
        jp = os.path.join(WORK, f'job-{key}.json')
        T.jdump({'job': job, 'mark': mk, 'key': key, 'me': me, 'path': 'core/home/run/' + os.path.basename(p), 'active': ap}, jp)
        low = 0x4000 if os.name == 'nt' else 0       # BELOW_NORMAL — 석스님이 쓰시는 동안 느려지지 않게
        subprocess.Popen([T.PY, os.path.abspath(__file__), 'run', jp], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                         **({'creationflags': NOWIN | 0x200 | low} if os.name == 'nt' else {'start_new_session': True, 'preexec_fn': lambda: os.nice(10)}))
        busy |= rs
        took.append(key)
    if took:
        st['runner'] = f"도는 중 {len(run) + len(took)}/{n} · 새로 잡음 {', '.join(took)}"


# ───────────── 뒤에서 도는 몫 ─────────────
def fwd(p):
    return os.path.abspath(p).replace('\\', '/')      # 'C:/…' — Git Bash와 윈도우 파이썬이 둘 다 읽는 꼴


def url(repo):
    """허브 사본의 원격 주소에서 저장소 이름만 바꿈(집에 있는 깃 로그인을 그대로 씀)."""
    u = T.g(HUB, 'remote', 'get-url', 'origin')[1].decode().strip()
    return u if repo == HUB_REPO else re.sub(re.escape(HUB_REPO) + r'(\.git)?$', repo + '.git', u)


def git(d, *a, timeout=1200):
    rc, o, e = T.g(d, *a, timeout=timeout, env={'GIT_TERMINAL_PROMPT': '0'})
    if rc:
        raise RuntimeError(f'git {a[0]}: {T.tail(e)}')
    return o.decode('utf-8', 'replace').strip()


def repo(name, branch='main'):
    d = os.path.join(BASE, 'src', f'{name}@{branch}')
    if not os.path.isdir(os.path.join(d, '.git')):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        # input: 윈도우에서 만든 파일도 줄 끝을 LF로 올림
        git(BASE, 'clone', '-q', '-c', 'core.autocrlf=input', '-c', 'core.longpaths=true', '--depth', '1', '-b', branch, url(name), d)
        return d
    for n in ('index.lock', 'shallow.lock', 'HEAD.lock'):
        if os.path.exists(os.path.join(d, '.git', n)):
            os.remove(os.path.join(d, '.git', n))
    T.g(d, 'rebase', '--abort')
    git(d, 'fetch', '-q', '--depth', '50', 'origin', branch)
    git(d, 'reset', '-q', '--hard', 'FETCH_HEAD')
    git(d, 'clean', '-qfd')
    return d


def link(src, dst):
    src, dst = os.path.normpath(src), os.path.normpath(dst)   # 12/25 '…/seoks'의 '/seoks'를 mklink가 옵션으로 읽어 실패('스위치가 틀립니다')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.name == 'nt':     # 관리자 권한이 필요 없는 폴더 연결
        r = subprocess.run(['cmd', '/c', 'mklink', '/J', dst, src], capture_output=True, creationflags=NOWIN)
        if r.returncode:
            raise RuntimeError(f'폴더 연결 실패({os.path.basename(dst)}): ' + (r.stdout + r.stderr).decode('cp949', 'replace').strip()[:200])
    else:
        os.symlink(src, dst)


def pips():
    """작업이 쓰는 패키지(core/home/requirements.txt) — 목록이 바뀌었을 때만."""
    req = os.path.join(HERE, 'requirements.txt')
    h, mark = hashlib.sha1(open(req, 'rb').read().replace(b'\r', b'')).hexdigest(), os.path.join(BASE, 'requirements.sha')
    if os.path.exists(mark) and open(mark).read().strip() == h:
        return
    r = subprocess.run([T.PY, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', '-r', req], capture_output=True, timeout=1200, creationflags=NOWIN)
    if r.returncode:
        raise RuntimeError('패키지 설치 실패: ' + T.tail(r.stderr.decode('utf-8', 'replace')))
    open(mark, 'w').write(h)


def bash(script, cwd, env, timeout, log, stop=None):
    import worker
    exe = worker.bash_path()
    if not exe:
        raise RuntimeError('Git Bash 없음')
    p = subprocess.Popen([exe, '-c', script], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, creationflags=NOWIN)
    end = time.time() + timeout
    try:
        while True:      # 선점을 잃으면(서버가 이어받음) 바로 멈춘다 — 두 곳이 같은 일을 올리지 않게
            try:
                return p.wait(min(5, max(0.1, end - time.time())))
            except subprocess.TimeoutExpired:
                if stop is not None and stop.is_set():
                    raise
                if time.time() >= end:
                    raise
    except subprocess.TimeoutExpired:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True, creationflags=NOWIN)
        p.kill()
        return 124


def fill(t, ctx):
    return re.sub(r'\{([a-z_]+)\}', lambda m: str(ctx.get(m[1], m[0])), t)


def commit(d, spec, job, ctx, branch):
    for p in spec.get('paths', ['.']):
        T.g(d, 'add', '-A', '--', p)
    if T.g(d, 'diff', '--cached', '--quiet')[0] == 0:
        return False
    n, e = job.get('author') or AUTHOR.get(os.path.basename(d).split('@')[0], (OWNER, f'{OWNER}@users.noreply.github.com'))
    git(d, '-c', f'user.name={n}', '-c', f'user.email={e}', 'commit', '-q', '-m', fill(spec.get('message', '서버 작업 {name} {kst_date} {kst_hm}'), ctx) + '\n\n(집 PC core/home — 서버 작업표 그대로)')
    why = ''
    for i in range(5):
        rc, _, why = T.g(d, '-c', f'user.name={n}', '-c', f'user.email={e}', 'pull', '-q', '--rebase', '--autostash', *(['-X', 'theirs'] if spec.get('theirs') else []), 'origin', branch)
        if rc == 0:
            rc, _, why = T.g(d, 'push', '-q', 'origin', f'HEAD:{branch}')
            if rc == 0:
                return True
        else:
            T.g(d, 'rebase', '--abort')
        time.sleep(3 * (i + 1))
    raise RuntimeError('올리기 실패: ' + T.tail(why))


LEDGER_REPO = 'seoks-ledger'
_RO = threading.Lock()
_RO_AT = [0.0]


def ledger_ro():
    """작업이 따로 받지 않고 읽기만 하는 장부 사본(서버의 $RUNNER_ROOT/repos/all/seoks-ledger@main 자리) — 3분마다 새로 받음.
    12/25: 석스 콜 점수판이 집에서 장부의 어닝콜 카드 없이 만들어져 ABT·AVGO·STX 답이 틀림 → 이 사본을 서버와 같은 자리·환경변수로 줌."""
    d = os.path.join(BASE, 'src', 'ro', f'{LEDGER_REPO}@main')
    with _RO:
        if time.time() - _RO_AT[0] > 180 or not os.path.isdir(os.path.join(d, '.git')):
            if not os.path.isdir(os.path.join(d, '.git')):
                shutil.rmtree(d, ignore_errors=True)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                git(BASE, 'clone', '-q', '-c', 'core.autocrlf=input', '-c', 'core.longpaths=true', '--depth', '1', url(LEDGER_REPO), d)
            else:
                git(d, 'fetch', '-q', '--depth', '20', 'origin', 'main')
                git(d, 'reset', '-q', '--hard', 'FETCH_HEAD')
            _RO_AT[0] = time.time()
    return d


def HP_load():
    try:
        sys.path.insert(0, HERE)
        import plan as HP
        return HP.load()
    except Exception:  # noqa: BLE001
        return {}


def public_only():
    try:
        sys.path.insert(0, HERE)
        import plan as HP
        return bool(HP.dev_cfg(T.jload(os.path.join(HERE, 'config.json')) or {}, T.ME).get('public_only'))
    except Exception:  # noqa: BLE001
        return True


def do(job, mk, log):
    """(상태 ok|skip, 올렸나)."""
    import worker
    pips()
    t0, tmp = now(), tempfile.mkdtemp(prefix='seoks-run-')
    utc = dt.datetime.now(dt.timezone.utc)
    ctx = {'name': job['name'], 'kst_date': f'{t0:%Y-%m-%d}', 'kst_hm': f'{t0:%H:%M}', 'utc': f'{utc:%Y-%m-%dT%H:%MZ}', 'utc_date': f'{utc:%Y-%m-%d}', 'slot': mk.get('slot', ''), 'tmp': tmp}
    links = {}
    try:
        branch = job.get('branch', 'main')
        d = repo(job.get('repo', HUB_REPO), branch)
        for c in job.get('checkouts', []):
            cd, dst = repo(c['repo'], c.get('branch', 'main')), fill(c['link'], ctx)
            link(cd, dst if os.path.isabs(dst) else os.path.join(d, dst))
            links[c['link']] = (cd, c.get('branch', 'main'))
        os.makedirs(os.path.join(BASE, 'cache'), exist_ok=True)
        os.makedirs(os.path.join(WORK, 'root'), exist_ok=True)
        led = {}
        for c in job.get('checkouts', []):    # 장부를 받는 작업은 그 사본을 LEDGER로(뒤 명령이 LEDGER 없이 집의 다른 장부 폴더를 읽지 않게, 12/25 pb-board future.py)
            if c['repo'] == LEDGER_REPO and not led:
                p = fill(c['link'], ctx)
                led = {k: fwd(p if os.path.isabs(p) else os.path.join(d, p)) for k in ('LEDGER', 'LEDGER_DIR', 'SEOKS_LEDGER_DIR', 'SEOKS_LEDGER')}
        if not public_only() and not any(c['repo'] == LEDGER_REPO for c in job.get('checkouts', [])) and job.get('repo') != LEDGER_REPO:
            need = (HP_load().get(job['name']) or {}).get('ledger')
            try:
                ro = ledger_ro()
                dst = os.path.join(WORK, 'root', 'repos', 'all', f'{LEDGER_REPO}@main')
                if not os.path.lexists(dst):
                    link(ro, dst)
                led = {k: fwd(ro) for k in ('LEDGER', 'LEDGER_DIR', 'SEOKS_LEDGER_DIR', 'SEOKS_LEDGER')}
            except Exception as e:  # noqa: BLE001
                # 장부를 읽는지 판정표가 다 알지 못함(하위 프로세스로 부르는 엔진 등) — 못 받으면 늘 멈추고 서버로(need는 기록만)
                raise RuntimeError(f'비공개 장부를 받지 못해 멈춤(서버가 이어받음{", 판정표도 장부 읽음" if need else ""}): ' + T.tail(str(e)))
        keep = {k: v for k, v in worker.shim_env().items() if not re.search(r'KEY|TOKEN|SECRET|PASS|CRED', k, re.I)}
        hub = d if job.get('repo', HUB_REPO) == HUB_REPO else repo(HUB_REPO)
        env = dict(keep, **led, **secrets(job)[0], LANG='C.UTF-8', LC_ALL='C.UTF-8', TZ='UTC', CI='true', PYTHONUNBUFFERED='1', GIT_TERMINAL_PROMPT='0', RUNNER_HUB=fwd(hub),
                   RUNNER_ROOT=fwd(os.path.join(WORK, 'root')), RUNNER_TMP=fwd(tmp), RUNNER_CACHE=fwd(os.path.join(BASE, 'cache')), RUNNER_WHY=mk.get('why', ''), RUNNER_SLOT=mk.get('slot', ''), RUNNER_SLOT_DATE=mk.get('slot_date', ''),
                   RUNNER_DOW=str(t0.isoweekday()), RUNNER_CHANGED=' '.join(mk.get('changed') or []), RUNNER_LANE=job.get('lane', 'main'), RUNNER_JOB=job['name'], RUNNER_WHERE='home',
                   **{k: str(v) for k, v in (job.get('vars') or {}).items()})
        env.pop('TZ') if os.name == 'nt' else None      # 윈도우 파이썬은 TZ=UTC를 다르게 읽음 — 작업 코드는 모두 시간대를 적어 씀
        cwd = os.path.join(d, job.get('cwd', ''))
        if job.get('skip_if') and mk.get('why') in job.get('skip_on', ['cron', 'after', 'queue', 'once']) and bash(job['skip_if'], cwd, env, 90, log) == 0:
            return 'skip', False
        rc = bash('set -eo pipefail\n' + '\n'.join(job['cmd']) + '\n', cwd, env, int(job.get('timeout_min', 30)) * 60, log, stop=STOP)
        if STOP.is_set():
            raise RuntimeError('선점을 늘리지 못해 멈춤(서버가 이어받음)')
        pushed = False
        for spec in ([job['commit']] if isinstance(job.get('commit'), dict) else job.get('commit') or []):
            if rc and not spec.get('always'):
                continue
            target, br = links[spec['checkout']] if spec.get('checkout') else (d, branch)
            pushed = commit(target, spec, job, ctx, spec.get('branch', br)) or pushed
        if rc:
            raise RuntimeError(f'끝 코드 {rc}' + ('(시간 초과)' if rc == 124 else ''))
        return 'ok', pushed
    finally:
        for k in links:      # 폴더 연결만 지움(안쪽은 그대로)
            p = fill(k, ctx)
            p = p if os.path.isabs(p) else os.path.join(d, p)
            (os.rmdir if os.name == 'nt' else os.remove)(p) if os.path.lexists(p) else None
        shutil.rmtree(tmp, ignore_errors=True)


STOP = threading.Event()


def claim_body(key, me, ttl_min):
    t = now()
    return json.dumps({'key': key, 'by': me, 'at': t.isoformat(timespec='seconds'), 'until': (t + dt.timedelta(minutes=ttl_min)).isoformat(timespec='seconds')},
                      ensure_ascii=False, indent=1).encode()


def take_hr(key, me):
    """'ok' 내가 잡음 · 'dup' 이미 있음 · 그 밖 오류. main이 아니라 home-run 갈래(커밋 몰림을 피함, 12/25)."""
    return T.push_files({f'core/claims/{key}.json': claim_body(key, me, CLAIM_MIN)}, f'선점: {key} ({me})', branch=T.HR, unless=f'core/claims/{key}.json', tries=4)


def renew(key, me):
    """도는 동안 RENEW_S마다 선점을 CLAIM_MIN분으로 늘린다. 잇달아 RENEW_MISS번 못 늘리면 STOP — 서버가 곧 이어받으므로 집은 멈춘다."""
    miss = 0
    while not STOP.wait(RENEW_S):
        try:
            r = T.push_files({f'core/claims/{key}.json': claim_body(key, me, CLAIM_MIN)}, f'선점 늘림: {key}', branch=T.HR, tries=3)
            miss = 0 if r == 'ok' else miss + 1
        except Exception:  # noqa: BLE001
            miss += 1
        if miss >= RENEW_MISS:
            STOP.set()


def run_one(jp):
    w = T.jload(jp)
    job, mk, t0 = w['job'], dict(w['mark']), now()
    rt = threading.Thread(target=renew, args=(w['key'], w['me']), daemon=True)
    rt.start()
    lp = os.path.join(WORK, f"{job['name']}.log")
    try:
        try:
            with open(lp, 'wb') as log:
                status, pushed = do(job, mk, log)
            mk.update(done=now().isoformat(timespec='seconds'), status=status, pushed=pushed)
            msg = f"집 PC 작업: {job['name']} {'건너뜀(이미 됨)' if status == 'skip' else '끝'}"
        except Exception as e:  # noqa: BLE001
            tail = [l for l in open(lp, encoding='utf-8', errors='replace').read().splitlines() if l.strip()] if os.path.exists(lp) else []
            mk['home_failed'] = f'{type(e).__name__}: {T.tail(str(e))}' + (' | ' + T.tail('\n'.join(tail), 3) if tail else '')
            msg = f"집 PC 작업: {job['name']} 안 됨 → 서버로"
        lost = STOP.is_set()
        STOP.set()       # 끝 기록을 올리기 전에 선점 늘리기를 멈춤(지운 선점을 다시 만들지 않게)
        rt.join(130)
        if lost and not mk.get('home_failed') and not mk.get('done'):
            mk['home_failed'] = '선점을 늘리지 못함 — 서버가 이어받음'
        mk.update(where=w['me'], start=t0.isoformat(timespec='seconds'), sec=round((now() - t0).total_seconds()))
        cut = f'{t0 - dt.timedelta(days=3):%Y%m%d}'
        have = T.branch_files(['core/home/run', 'core/claims'], timeout=40) or {}
        old = [p for p in have if re.search(r'-(\d{8})\d{4}\.json$', p) and re.search(r'-(\d{8})\d{4}\.json$', p)[1] < cut]
        ok = T.push_files({w['path']: json.dumps(mk, ensure_ascii=False, indent=1).encode()}, f'{msg} {now():%m/%d %H:%M}', drop=[f"core/claims/{w['key']}.json", *old],
                          branch=T.HR)
        with open(os.path.join(WORK, 'log.txt'), 'a', encoding='utf-8') as f:
            f.write(f"{now():%m-%d %H:%M:%S} {msg} {mk['sec']}초 · 올리기 {ok} {mk.get('home_failed', '')}\n")
    finally:
        for p in (w.get('active') or os.path.join(WORK, 'active.json'), jp):
            if os.path.exists(p):
                os.remove(p)


if __name__ == '__main__':
    if sys.argv[1:2] == ['run']:
        run_one(sys.argv[2])
