#!/usr/bin/env python3
"""집 PC 일꾼(윈도우) — 켜져 있을 때 허브 일감을 먼저 집는다. 석스님 12/19 "이 컴이 켜 있을 때 무거운 작업은 여기서 돌리자".

seoks-hq/launch.py(허브 밖, 고정)가 30초마다 허브를 최신으로 맞춘 뒤 `worker.py --once`를 부른다 → 이 파일을 고치면 다음 바퀴부터 바로 적용.
  1) 무거운 계산(core/heavy/req): out이 없고 home_failed가 없고 private가 아닌 req를 claim.py로 선점(heavy-<id>, by home-<기기>) →
     core/heavy/run.py를 HEAVY_ONLY·HEAVY_BASH(Git Bash)로 → 성공이면 결과·out 올리고 선점 지움,
     실패면 req에 home_failed를 적고 선점 지워 푸시(→ Actions heavy.yml이 대신 돈다).
  2) GPT·제미나이 일감(core/agents/tasks/req): core/home/tasks.py — 선점하고 뒤에서 돌림(2단계, config.json tasks).
  2-1) 배포 3순위(core/home/deploy.py, config.json deploy) — Actions·서버가 둘 다 막혔을 때만 seoks.app을 내보냄.
  3) 진단: seoks-hq/diag.json(로컬), 하루 한 번 허브 core/ops/home_worker.json(사양·도구 버전만 — 값·비밀 없음).
상태는 seoks-hq/status.json. 설정 core/home/config.json."""
import ctypes, datetime as dt, glob, json, os, platform, shutil, socket, subprocess, sys, time, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.dirname(HUB)                       # seoks-hq
ME = 'home-' + socket.gethostname().lower()
NOWIN = 0x08000000 if os.name == 'nt' else 0
PY = sys.executable.replace('pythonw.exe', 'python.exe')


def now():
    return dt.datetime.now(KST)


def sh(args, cwd=HUB, timeout=300, env=None):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           timeout=timeout, env=env, creationflags=NOWIN)
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except Exception as e:  # noqa: BLE001
        return 99, f'{type(e).__name__}: {e}'


def git(*a, timeout=300):
    return sh(['git', *a], timeout=timeout)


def push(msg, paths):
    git('add', '-A', '--', *paths)
    if git('diff', '--cached', '--quiet')[0] == 0:
        return True
    git('commit', '-qm', msg)
    for _ in range(4):
        git('pull', '-q', '--rebase', 'origin', 'main')
        if git('push', '-q', 'origin', 'HEAD:main')[0] == 0:
            return True
    return False


def bash_path():
    g = shutil.which('git') or ''
    for c in (os.path.join(os.path.dirname(os.path.dirname(g)), 'bin', 'bash.exe'),
              r'C:\Program Files\Git\bin\bash.exe', shutil.which('bash') or ''):
        if c and os.path.exists(c):
            return c
    return None


def posix(p):
    p = os.path.abspath(p).replace('\\', '/')
    return f'/{p[0].lower()}{p[2:]}' if len(p) > 1 and p[1] == ':' else p


def shim_env():
    """bash에서 python3·pip가 venv를 가리키게."""
    sd = os.path.join(BASE, 'shim')
    os.makedirs(sd, exist_ok=True)
    for name in ('python3', 'python'):
        with open(os.path.join(sd, name), 'w', newline='\n') as f:
            f.write(f'#!/bin/sh\nexec "{posix(PY)}" "$@"\n')
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    env['PATH'] = os.pathsep.join([sd, os.path.dirname(PY), env.get('PATH', '')])
    return env


def ram_gb():
    try:
        class M(ctypes.Structure):
            _fields_ = [('l', ctypes.c_ulong), ('m', ctypes.c_ulong), ('t', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong),
                        ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong),
                        ('e', ctypes.c_ulonglong)]
        m = M(); m.l = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.t / 2 ** 30, 1)
    except Exception:  # noqa: BLE001
        return None


def ver(name, *args):
    exe = shutil.which(name)
    if not exe:
        return None
    rc, out = sh([exe, *(args or ('--version',))], cwd=BASE, timeout=30)
    line = next((l.strip() for l in out.splitlines() if l.strip()), '')
    return line[:80] if rc == 0 else f'있음(버전 못 읽음 rc={rc})'


def deploy_keys():
    """배포 3순위 열쇠가 secrets.env에 있나(이름만 — 값은 읽어 넘기지 않음)."""
    try:
        import deploy
        return '있음' if not deploy.keys()[1] else '열쇠 없음'
    except Exception:  # noqa: BLE001
        return None


def diag():
    try:
        d = json.load(open(os.path.join(BASE, 'diag.json'), encoding='utf-8'))
        if d.get('date') == now().date().isoformat() and d.get('device') == ME:
            return d   # 하루 한 번만 다시 잰다
    except Exception:  # noqa: BLE001
        pass
    d = {'device': ME, 'os': platform.platform(), 'cpu': os.cpu_count(), 'ram_gb': ram_gb(), 'python': platform.python_version(),
         'git': ver('git'), 'bash': bool(bash_path()), 'node': ver('node'), 'codex': ver('codex'), 'agy': ver('agy'),
         'gemini': ver('gemini'), 'grok': ver('grok'), 'claude': ver('claude'), 'wsl': bool(shutil.which('wsl')),
         'wrangler': ver('wrangler'), 'deploy_keys': deploy_keys(),
         'codex_login': os.path.exists(os.path.expanduser('~/.codex/auth.json')), 'date': now().date().isoformat()}
    json.dump(d, open(os.path.join(BASE, 'diag.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    try:
        first = json.load(open(os.path.join(HUB, 'core', 'home', 'config.json'), encoding='utf-8')).get('primary') in (None, ME)
    except Exception:  # noqa: BLE001
        first = True
    rel = 'core/ops/home_worker.json' if first else 'core/ops/home_worker_2.json'
    hp = os.path.join(HUB, *rel.split('/'))
    try:
        old = json.load(open(hp, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        old = {}
    if old.get('date') != d['date'] or {k: v for k, v in old.items() if k != 'date'} != {k: v for k, v in d.items() if k != 'date'}:
        json.dump(d, open(hp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        push(f'집 PC 일꾼 진단 {d["date"]} ({ME})', [rel])
    return d


def fix_eol(st):
    """허브 사본의 줄바꿈을 저장소 그대로(LF)로 — 처음 받을 때 autocrlf가 켜져 있으면 CRLF로 바뀐 파일이 남아
    무거운 계산이 깨진다(12/24 20:55·21:33 차트 모델 파일 LightGBM 'Model format error'). 하루 한 번, 바뀐 파일만 다시 받음."""
    mark = os.path.join(BASE, 'eol.stamp')
    if os.path.exists(mark) and time.time() - os.path.getmtime(mark) < 86400:
        return
    git('config', 'core.autocrlf', 'false')
    rc, out = git('ls-files', '--eol', timeout=600)
    if rc != 0:
        return
    bad = [ln.split('\t', 1)[1] for ln in out.splitlines() if '\t' in ln and ln.split()[0] == 'i/lf' and ln.split()[1] == 'w/crlf']
    for i in range(0, len(bad), 200):
        part = bad[i:i + 200]
        for f in part:
            try:
                os.remove(os.path.join(HUB, f))
            except OSError:
                pass
        git('checkout', '-q', '--', *part)
    open(mark, 'w').close()
    if bad:
        st['eol'] = f'CRLF로 바뀐 파일 {len(bad)}개를 저장소 그대로 다시 받음'


def heavy(cfg, st):
    H = os.path.join(HUB, 'core', 'heavy')
    allow = json.load(open(os.path.join(H, 'allow.json'), encoding='utf-8'))['items']
    bash = bash_path()
    if not bash:
        st['heavy'] = 'Git Bash 없음 — 건너뜀'
        return
    for p in sorted(glob.glob(os.path.join(H, 'req', '*.json'))):
        rid = os.path.splitext(os.path.basename(p))[0]
        if os.path.exists(os.path.join(H, 'out', rid + '.json')):
            continue
        try:
            req = json.load(open(p, encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        it = allow.get(req.get('name', ''))
        if req.get('home_failed') or not it or it.get('private') or req.get('name') in cfg.get('heavy_skip', []):
            continue
        ttl = int(it.get('timeout_min', 60)) + 15
        rc, out = sh([PY, 'core/tools/claim.py', 'take', f'heavy-{rid}', '--by', ME, '--ttl', str(ttl)])
        if rc != 0:
            continue
        claim = f'core/claims/heavy-{rid}.json'
        t0 = now()
        st['heavy'] = f'{rid} 도는 중({t0:%H:%M}~)'
        save(st)
        env = shim_env()
        env.update(HEAVY_ONLY=rid, HEAVY_BASH=bash, HEAVY_WHERE=ME)
        sh([PY, 'core/heavy/run.py'], timeout=60 * ttl, env=env)
        op = os.path.join(H, 'out', rid + '.json')
        res = json.load(open(op, encoding='utf-8')) if os.path.exists(op) else {'ok': False, 'why': '결과 파일 없음'}
        if os.path.exists(os.path.join(HUB, claim)):
            os.remove(os.path.join(HUB, claim))
        if res.get('ok'):
            files = [x for x in open(os.path.join(H, '.paths'), encoding='utf-8').read().split('\n') if x] if os.path.exists(os.path.join(H, '.paths')) else []
            ok = push(f'무거운 계산 결과 {now():%Y-%m-%d %H:%M}(집 PC)', [f'core/heavy/out/{rid}.json', claim, *files])
            st['heavy'] = f'{rid} 끝 {res.get("sec")}초' + ('' if ok else ' — 올리기 실패')
        else:
            os.remove(op) if os.path.exists(op) else None
            req['home_failed'] = f'{now():%m/%d %H:%M} {ME}: code={res.get("code")} {" / ".join(res.get("tail") or [])[-200:] or res.get("why", "")}'
            json.dump(req, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            push(f'무거운 계산 {rid} 집 PC 실패 → Actions로', [f'core/heavy/req/{rid}.json', claim])
            st['heavy'] = f'{rid} 집에서 실패 → Actions로 넘김'
        sh(['git', 'clean', '-fdq', '--', 'core/heavy'])
        return   # 한 바퀴에 한 건 — 다음 바퀴에 허브를 새로 받고 이어 감


def unlock(st, lock=None, running=None):
    """갑자기 꺼지면 남는 git 잠금 파일을 치운다. 12/28 21:01에 이것이 남아 세 시간 동안 새 코드와 일감을 못 받았는데 '켜짐'으로만 보였다.
    5분 넘게 묵었고 도는 git이 하나도 없을 때만, 지우지 않고 seoks-hq로 옮긴다. 다음 바퀴에 launch.py가 최신으로 맞춘다."""
    lock = lock or os.path.join(HUB, '.git', 'index.lock')
    if not os.path.exists(lock) or time.time() - os.path.getmtime(lock) < 300:
        return False
    if running is None:
        rc, out = sh(['tasklist', '/FI', 'IMAGENAME eq git.exe', '/NH'] if os.name == 'nt' else ['pgrep', '-x', 'git'], timeout=30)
        running = 'git.exe' in out.lower() if os.name == 'nt' else rc == 0
        if os.name == 'nt' and rc != 0:   # 확인하지 못했으면 건드리지 않는다
            running = True
    if running:
        st['lock'] = '묵은 git 잠금 파일이 있으나 도는 git이 있어 기다림'
        return False
    os.replace(lock, os.path.join(BASE, f'index.lock.{now():%Y%m%d-%H%M%S}'))
    st['lock'] = f'묵은 git 잠금 파일을 치움 {now():%m/%d %H:%M}'
    return True


def watch(cfg, st):
    """상황실 감시기(core/workroom/watch.py)가 늘 떠 있게 한다. 이 PC에서 도는 codex, agy, claude를 스스로 읽어 보낸다."""
    sys.path.insert(0, os.path.join(HUB, 'core', 'workroom'))
    import plan as HP
    import watch as W
    if W.alive():
        st['watch'] = '도는 중'
        return
    kind = HP.dev_cfg(cfg, ME).get('kind', '컴퓨터')
    subprocess.Popen([PY, os.path.join(HUB, 'core', 'workroom', 'watch.py'), 'loop', '--hub', HUB, '--kind', kind], cwd=BASE, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': 0x08000000 | 0x200 | 0x4000} if os.name == 'nt' else {'start_new_session': True}))
    st['watch'] = '새로 띄움'


def desk(cfg, st):
    """구독 창구(core/desk/work.py)가 늘 떠 있게 한다. 비밀번호가 걸린 앱의 질문을 이 PC의 공식 CLI로 답한다. 열쇠를 등록한 PC에서만."""
    if not cfg.get('desk', True):
        st['desk'] = '꺼짐'
        return
    sys.path.insert(0, os.path.join(HUB, 'core', 'desk'))
    import plan as HP
    import work as D
    if not D.ready():
        st['desk'] = '열쇠 없음'
        return
    if D.alive():
        st['desk'] = '도는 중'
        return
    kind = HP.dev_cfg(cfg, ME).get('kind', '컴퓨터')
    subprocess.Popen([PY, os.path.join(HUB, 'core', 'desk', 'work.py'), 'loop', kind], cwd=BASE, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1', SEOKS_HQ=BASE),
                     **({'creationflags': 0x08000000 | 0x200} if os.name == 'nt' else {'start_new_session': True}))
    st['desk'] = '새로 띄움'


POOL_DEST = os.path.join(BASE, 'runner', 'root', 'data')   # runjobs RUNNER_ROOT/data — 서버 풀과 같은 자리


def pool(cfg, st):
    """자료 풀 사본 받기 — 10분마다 뒤에서(core/home/pool_sync.py pull). 공개 자료 전용 PC는 안 받음(풀에 비공개 사건이 섞임)."""
    import plan as HP
    dev = HP.dev_cfg(cfg, ME)
    if dev.get('public_only') or not cfg.get('runner'):
        st['pool'] = '안 받음(공개 전용 PC)' if dev.get('public_only') else '꺼짐'
        return
    p = os.path.join(BASE, 'pool.stamp')
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 600:
        return
    open(p, 'w').close()
    subprocess.Popen([PY, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pool_sync.py'), 'pull', '--dest', POOL_DEST], cwd=HUB, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': 0x08000000 | 0x200 | 0x4000} if os.name == 'nt' else {'start_new_session': True}))
    st['pool'] = '받는 중'


def pool_state():
    try:
        import pool_sync
        return pool_sync.state(POOL_DEST)
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'why': str(e)[:100]}


def alive(cfg, st):
    """켜짐 기록 core/home/alive/<기기>.json — 6분마다(서버 runner.py home_alive가 14분 안의 것만 켜진 PC로 봄, 노선도도 읽음).
    비밀값은 이름만 적는다(값은 안 씀). 노트북이 전원에 안 꽂혔으면 paused."""
    p = os.path.join(BASE, 'alive.stamp')
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 360:
        return
    open(p, 'w').close()
    try:
        import plan as HP
        import runjobs as RJ
        dev = HP.dev_cfg(cfg, ME)
        run = RJ.actives()
        body = {'device': ME, 'at': now().isoformat(timespec='seconds'), 'kind': dev.get('kind', '이름 모르는 PC'), 'rank': dev.get('rank'),
                'public_only': bool(dev.get('public_only')), 'slots': RJ.slots({**cfg, **dev}), 'busy': sorted({a.get('job', '') for a in run.values()}),
                'paused': bool(dev.get('ac_only') and RJ.on_battery()), 'secrets': sorted(RJ.secret_names()),
                'cpu': os.cpu_count(), 'ram_gb': (st.get('diag') or {}).get('ram_gb'), 'runner': bool(cfg.get('runner'))}
        rc, head = git('log', '-1', '--format=%h %cI')   # 켜져 있어도 허브 사본이 멈춰 있으면 새 일을 못 받는다(작업실이 막힘으로 보임)
        if rc == 0 and len(head.split()) == 2:
            body['hub'], body['hub_at'] = head.split()
        ps = pool_state()
        body.update(pool_ok=bool(ps.get('ok')), pool_at=ps.get('index_at'), pool_why=ps.get('why', ''))
        import tasks
        st['alive'] = tasks.push_files({f'core/home/alive/{ME}.json': json.dumps(body, ensure_ascii=False, indent=1).encode()}, f'PC 켜짐 {ME} {now():%H:%M}', tries=3)
    except Exception as e:  # noqa: BLE001
        st['alive'] = f'{type(e).__name__}: {str(e)[:200]}'


def usage_old(path=None, limit=4200):
    try:
        d = json.load(open(path or os.path.join(HUB, 'core', 'ops', 'ai_usage_pc.json'), encoding='utf-8'))
        return (now() - dt.datetime.fromisoformat(d['at'])).total_seconds() > limit
    except (OSError, ValueError, KeyError, TypeError):
        return True


def usage(cfg, st):
    """AI마다 남은 사용량 — 30분마다 뒤에서(core/runner/ai_usage.py home). 모델을 부르지 않는다. 1순위 PC가 재고, 꺼져서 70분 넘게 묵으면 켜져 있는 다른 PC가 이어서 잰다."""
    t = now()
    if not cfg.get('usage', True) or (st.get('rank') != 1 and not usage_old()) or 620 <= t.hour * 100 + t.minute < 810:   # 아침 발행 확인 시간에는 codex를 건드리지 않음
        return
    p = os.path.join(BASE, 'usage.stamp')
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 1800:
        return
    open(p, 'w').close()
    with open(os.path.join(BASE, 'usage.log'), 'w', encoding='utf-8') as log:
        subprocess.Popen([PY, os.path.join(HUB, 'core', 'runner', 'ai_usage.py'), 'home', '--out', os.path.join(BASE, 'ai_usage.json')], cwd=HUB,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                         **({'creationflags': 0x08000000 | 0x200 | 0x4000} if os.name == 'nt' else {'start_new_session': True}))
    st['usage'] = '재는 중'


def pickle(cfg, st):
    """피클이 하루에 쓴 양: 윈도우 PC에서 켜 둔 피클 앱의 「나의 피클」 숫자 한 줄만 읽어 상황실로 보낸다(core/workroom/pickle_usage.ps1).
    잰 뒤에는 50분 쉬고, 앱이 꺼졌거나 석스님이 쓰시는 중이라 못 쟀으면 5분 뒤에 다시 본다. 12/30 석스님이 카드에서 '오늘부터 바로 재기'를 고르심."""
    if not cfg.get('pickle') or os.name != 'nt':
        return
    p = os.path.join(BASE, 'pickle.log')
    if os.path.exists(p):
        last = (open(p, encoding='utf-8-sig', errors='replace').read().strip().splitlines() or [''])[-1]
        st['pickle'] = '보냄' if last.startswith('보냄') else last[:60]   # 숫자는 공개 상태 파일에 싣지 않음
        if time.time() - os.path.getmtime(p) < (3000 if last.startswith('보냄') else 300):
            return
    with open(p, 'w', encoding='utf-8') as log:
        subprocess.Popen(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(HUB, 'core', 'workroom', 'pickle_usage.ps1')],
                         cwd=BASE, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.DEVNULL, close_fds=True, creationflags=0x08000000)


def neon(cfg, st):
    """네온 그림 마저 확인하기: 30분마다. 드라이브에 다 올라간 것을 보고, 앱에 쓴 그림만 원본을 휴지통으로(core/assets/neon_put.py sweep).
    12/31 석스님 "적용했으면 구글 드라이브에 업로드 하고 로컬 컴에서는 지워". 올릴 것이 등록된 PC에서만 돈다."""
    if not cfg.get('neon', True) or os.name != 'nt' or not os.path.exists(os.path.join(BASE, 'neon-images.json')):
        return
    p = os.path.join(BASE, 'neon.stamp')
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 1800:
        return
    open(p, 'w').close()
    rc, out = sh([PY, os.path.join(HUB, 'core', 'assets', 'neon_put.py'), 'sweep'], timeout=60, env=dict(os.environ, PYTHONUTF8='1'))
    st['neon'] = (out.strip().splitlines() or ['답 없음'])[-1][:120] if rc == 0 else f'실패 {out.strip()[-120:]}'


def save(st):
    st['at'] = now().isoformat(timespec='seconds')
    json.dump(st, open(os.path.join(BASE, 'status.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    cfg = json.load(open(os.path.join(HUB, 'core', 'home', 'config.json'), encoding='utf-8'))
    st = {'device': ME, 'rank': 1}
    if cfg.get('primary') and ME != cfg['primary']:     # 2순위 PC — 1순위가 안 잡은 것만 조금 늦게(config.json second)
        cfg = {**cfg, **cfg.get('second', {})}
        st['rank'] = 2
    for f in (sys.stdout, sys.stderr):     # 파이프 기본 인코딩(cp949)에 없는 글자에서 멈추지 않게
        if hasattr(f, 'reconfigure'):
            f.reconfigure(encoding='utf-8', errors='replace')
    try:
        unlock(st)
    except Exception as e:  # noqa: BLE001
        st['lock'] = f'{type(e).__name__}: {str(e)[:200]}'
    try:
        try:
            watch(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['watch'] = f'{type(e).__name__}: {str(e)[:200]}'
        try:
            desk(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['desk'] = f'{type(e).__name__}: {str(e)[:200]}'
        st['diag'] = diag()
        if cfg.get('tasks'):     # 2단계 — 뒤에서 돌리고 바로 돌아옴(무거운 계산보다 먼저)
            try:
                import tasks
                tasks.start(cfg, st, ME)
            except Exception as e:  # noqa: BLE001
                st['tasks'] = f'{type(e).__name__}: {str(e)[:300]}'
        if cfg.get('runner'):    # 3단계 — 서버 작업 중 home_first(뒤에서 돌림)
            try:
                import runjobs
                runjobs.start(cfg, st, ME)
            except Exception as e:  # noqa: BLE001
                st['runner'] = f'{type(e).__name__}: {str(e)[:300]}'
        if cfg.get('gate', True) and st.get('rank') == 1:   # 6단계 — 화면 문 검사·배포를 집 PC가 먼저(12/25 석스님 "빠르게 해야 하는것들 이 자체 컴에서 먼저")
            try:
                import gate_home
                gate_home.start(cfg, st, ME)
            except Exception as e:  # noqa: BLE001
                st['gate'] = f'{type(e).__name__}: {str(e)[:300]}'
        if cfg.get('deploy'):    # 5단계 — seoks.app 배포 3순위(Actions·서버가 deploy_grace_min분 넘게 못 내보낼 때만)
            try:
                import deploy
                deploy.start(cfg, st, ME)
            except Exception as e:  # noqa: BLE001
                st['deploy'] = f'{type(e).__name__}: {str(e)[:300]}'
        alive(cfg, st)
        try:
            usage(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['usage'] = f'{type(e).__name__}: {str(e)[:200]}'
        try:
            pickle(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['pickle'] = f'{type(e).__name__}: {str(e)[:200]}'
        try:
            neon(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['neon'] = f'{type(e).__name__}: {str(e)[:200]}'
        try:
            pool(cfg, st)
        except Exception as e:  # noqa: BLE001
            st['pool'] = f'{type(e).__name__}: {str(e)[:200]}'
        if cfg.get('heavy'):
            fix_eol(st)
            heavy(cfg, st)
        st.setdefault('heavy', '할 일 없음' if cfg.get('heavy') else '꺼짐')
    except Exception as e:  # noqa: BLE001
        st['error'] = f'{type(e).__name__}: {str(e)[:300]}'
    save(st)


if __name__ == '__main__':
    main()
