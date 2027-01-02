#!/usr/bin/env python3
"""집 PC가 켜져 있으면 화면 문 검사와 seoks.app 배포를 먼저(12/25 11:24 석스님 "빠르게 해야 하는것들 이 자체 컴에서 먼저 처리해.. 이 컴이 켜있을 땐 서버에서 작업하지 말고 이컴 컴퓨팅 활용해").

start(cfg, st, me): worker.py가 바퀴마다 — 줄(LANES)마다 화면 코드 해시를 보고, 끝까지 잰 적이 없는 판이면 뒤에서 run.
  줄은 둘이다: 'fast'(브리프 말고 모두)와 'brief'. 브리프가 십몇 분 걸려도 다른 앱의 새 판은 기다리지 않는다(12/25 13:47).
run: ① 화면 문 장부(screen-gate 갈래)와 그 커밋 사본 받기 → ② hold.py need로 검사할 앱 → ③ 선점(core/claims/gate-home-<기기>-<줄>.json, 앱마다 해시를 적음)
     → ④ 앱 × 엔진 × 조각을 gate.js로 → ⑤ 앱이 끝나는 대로 hold.py record로 장부에 적고 푸시 → ⑥ 집 배포(deploy.py run).
지키는 것
  - '쟀음'(last-<줄>.json의 hash)은 **끝까지 재서 장부에 올린 뒤에만** 적는다. 그 전에 멈추거나 PC가 꺼지면 다음 바퀴에 다시 잰다.
  - 선점은 깃허브가 같은 것을 또 재지 않게 하는 표일 뿐이다. 못 올려도 검사는 하고, 뒤에서 1분마다 다시 올린다. 재는 동안 6분마다 새로 적는다.
  - 선점은 결과와 한 커밋으로 풀고, 못 풀었으면 start가 2분마다 다시 푼다.
Actions 검사(screen-gate.yml, 누가 잴지는 turn.py)·배포(deploy-site.yml)·서버 배포는 그대로 남아, 집이 꺼져 있으면 그쪽이 한다.
같은 화면 코드는 장부의 pass/<앱>-<해시>.json 하나로 통과가 정해지므로 집과 Actions 어느 쪽이 먼저 적어도 같다.
배포가 겹쳐도 옛 판이 새 판을 덮지 않는다(deploy_cf.py live_newer — 나가 있는 판이 더 새것이면 건너뜀).
시험: python3 core/home/test_gate_home.py
"""
import functools, concurrent.futures as cf, datetime as dt, glob, json, os, shutil, signal, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasks as T  # noqa: E402

HUB, BASE, NOWIN, PY = T.HUB, T.BASE, T.NOWIN, T.PY
WORK = os.path.join(BASE, 'gate')
PW = os.path.join(BASE, 'pw')
PW_VER = '1.63.0'            # screen-gate.yml과 같게
ENGINES = ('chromium', 'webkit')
SLOW = 'brief'
UNITS = tuple(T.jload(os.path.join(HUB, 'core', 'ui', 'gate', 'units.json'), {}))
LANES = {'fast': tuple(a for a in UNITS if a != SLOW), 'brief': (SLOW,)}
# 앱마다 조각 수. 깃허브(4코어, 조각 셋)에서 브리프 한 조각이 크롬 5분·사파리 8~11분이라 통째로는 12코어에서도 15분쯤 걸린다.
# 조각마다 창 GATE_JOBS개, 줄마다 GATE_PROCS조각만 함께 돌린다. 전에는 조각마다 코어 수만큼(12개) 창을 열어 서로 밀리다 모두 시간을 넘겼다(12/25 13:30)
# tech는 화면 1512장이라 통째로는 사파리가 846초 걸렸고, 컴퓨터가 바쁠 때 900초를 넘겨 처음부터 다시 쟀다(1/1 14:47)
PARTS = {'brief': 6, 'pb': 4, 'ta': 3, 'tech': 3, 'fund': 2, 'regime': 2}
GATE_JOBS, GATE_PROCS = 4, 3
GATE_MAX_S = {'fast': 900, 'brief': 1200, 'pr': 1200}     # 조각 하나 상한 — 넘으면 끊고 한 번 더
RUN_MAX_MIN = 120            # 한 바퀴 상한 — 넘으면 죽은 것으로 보고 끊음
CLAIM_MIN, RENEW_S = 50, 360
FIRST_MAX = .6               # 바뀐 탭의 화면이 이보다 많으면 나누지 않고 한 번에 잰다
BACK_MIN = (2, 5, 15, 30)    # 같은 판을 끝까지 못 쟀을 때 다시 재기까지. 새 판이 오면 기다리지 않는다

def sh(a, cwd=HUB, timeout=600, env=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout, creationflags=NOWIN,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONUTF8='1', GIT_TERMINAL_PROMPT='0', **(env or {})), shell=False)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def head():
    return sh(['git', 'rev-parse', 'HEAD'])[1].strip()


def npm():
    return shutil.which('npm.cmd') or shutil.which('npm')


def ensure_pw(log):
    """playwright와 두 엔진을 seoks-hq/pw에 한 번 깖(Actions와 같은 판)."""
    mark = os.path.join(PW, f'ready-{PW_VER}')
    if os.path.exists(mark):
        return True
    global CHANNEL
    alt = os.path.join(PW, f'chrome-{PW_VER}')     # 테스트용 크롬을 못 받아 깔린 크롬을 쓰는 중 — 바퀴마다 몇 분씩 다시 받아 보지 않고 하루 한 번만
    if os.path.exists(alt) and time.time() - os.path.getmtime(alt) < 86400 and installed_chrome():
        CHANNEL = 'chrome'
        return True
    os.makedirs(PW, exist_ok=True)
    rc, o = sh([npm(), 'i', '--prefix', PW, '-s', f'playwright@{PW_VER}'], cwd=PW, timeout=900)
    log.write(o[-2000:])
    if rc:
        raise RuntimeError('npm i playwright 실패: ' + o[-400:])
    npx = (shutil.which('npx.cmd') or shutil.which('npx'))
    for eng in ENGINES:   # 하나씩(둘을 함께 깔면 잠금에 걸린 일이 있음, 12/25) — 이미 깔린 엔진은 playwright가 건너뜀
        for i in range(2):
            # 받기 한도 30초가 집 회선에서 모자람(12/25 12:06 chrome-win64.zip 30초 넘김) → 10분
            rc, o = sh([npx, '--prefix', PW, 'playwright', 'install', eng], cwd=PW, timeout=1800, env={'PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT': '600000'})
            log.write(o[-2000:])
            if rc == 0:
                break
            if i == 0:
                rc2, o2 = from_mirror(eng, log)     # 공식 CDN이 집 회선에서 끊기면 서버가 받아 둔 같은 파일로(sha256 확인)
                if rc2 == 0:
                    rc = 0
                    break
            time.sleep(20)
        if rc and eng == 'chromium' and installed_chrome():
            CHANNEL = 'chrome'      # 깔린 크롬으로 크롬 몫 — 검사는 그대로
            log.write('테스트용 크롬을 못 받아 깔린 크롬(channel chrome)으로 검사\n')
            continue
        if rc:
            raise RuntimeError(f'playwright install {eng} 실패: ' + o[-400:])
    open(alt if CHANNEL else mark, 'w').close()
    return True


def from_mirror(eng, log):
    """장부 릴리스 'pool'의 pw-<엔진>-* 첨부(서버 pool_sync pw-mirror가 공식 CDN에서 받아 둔 것)를 지문 확인 뒤 127.0.0.1에서 내주고
    PLAYWRIGHT_DOWNLOAD_HOST로 playwright install을 그대로 돌림 — 풀기·표시 파일은 playwright가 평소대로 함."""
    import http.server, threading, sys as _s
    _s.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import pool_sync as P
        A = P.assets(P.call(f'{P.API}/releases/tags/{P.TAG}'))
        root = os.path.join(PW, 'mirror')
        n = 0
        for name in A:
            if not (name.endswith('.sha256') and name.startswith('pw-')):
                continue
            meta = json.loads(P.get_asset(A[name]))
            dst = os.path.join(root, *meta['path'].split('/'))
            if not (os.path.exists(dst) and P.sha(dst) == meta['sha']):
                b = P.get_asset(A[name[:-7]])
                if P.sha(b) != meta['sha']:
                    log.write(f'{name[:-7]} 지문이 달라 버림\n')
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, 'wb').write(b)
            n += 1
        if not n:
            log.write('받아 둔 엔진 묶음이 아직 없음(서버 pw-mirror 전)\n')
            return 1, ''
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), h)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            npx = (shutil.which('npx.cmd') or shutil.which('npx'))
            rc, o = sh([npx, '--prefix', PW, 'playwright', 'install', eng], cwd=PW, timeout=1800,
                       env={'PLAYWRIGHT_DOWNLOAD_HOST': f'http://127.0.0.1:{srv.server_address[1]}'})
            log.write('[받아 둔 묶음으로] ' + o[-1500:])
            return rc, o
        finally:
            srv.shutdown()
    except Exception as e:  # noqa: BLE001
        log.write(f'받아 둔 묶음 길 실패: {type(e).__name__}: {str(e)[:200]}\n')
        return 1, ''


CHANNEL = ''


def installed_chrome():
    for p in (os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'Google', 'Chrome', 'Application', 'chrome.exe'),
              os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'Google', 'Chrome', 'Application', 'chrome.exe'),
              os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Google', 'Chrome', 'Application', 'chrome.exe')):
        if os.path.exists(p):
            return True
    return False


def ledger(log, lane):
    """screen-gate 갈래 사본(seoks-hq/gate/led-<줄>)을 원격 그대로."""
    led = os.path.join(WORK, f'led-{lane}')
    url = sh(['git', 'remote', 'get-url', 'origin'])[1].strip()
    if not os.path.isdir(os.path.join(led, '.git')):
        shutil.rmtree(led, ignore_errors=True)
        rc, o = sh(['git', 'clone', '-q', '--depth', '1', '-b', 'screen-gate', url, led], cwd=BASE, timeout=600)
        if rc:
            log.write(o)
            return None
    for a in (['git', 'fetch', '-q', '--depth', '1', 'origin', 'screen-gate'], ['git', 'reset', '-q', '--hard', 'FETCH_HEAD']):
        rc, o = sh(a, cwd=led)
        if rc:
            log.write(o)
            return None
    return led


def snapshot(sha, log, lane):
    """검사하는 동안 허브 사본이 30초마다 새 커밋으로 바뀌어도 흔들리지 않게, 그 커밋을 따로 펼친 사본(git worktree). 줄마다 하나."""
    src = os.path.join(WORK, f'src-{lane}')
    for i in range(3):
        if os.path.isdir(os.path.join(src, 'core')):
            rc, o = sh(['git', 'checkout', '-q', '--detach', '--force', sha], cwd=src)
        else:
            sh(['git', 'worktree', 'prune'])
            rc, o = sh(['git', 'worktree', 'add', '-q', '--force', '--detach', src, sha])
        if rc == 0:
            return src
        log.write(o)
        shutil.rmtree(src, ignore_errors=True)      # 끊긴 바퀴가 남긴 잠금 파일까지 지우고 새로
        time.sleep(3 * (i + 1))
    return None


class Lock:
    """이 PC 안에서 한 번에 하나(배포, 다른 저장소 사본 맞추기). 잡은 프로세스가 죽었으면 넘겨받는다."""
    def __init__(self, name, wait):
        self.p, self.wait, self.got = os.path.join(WORK, f'{name}.lock'), wait, False

    def __enter__(self):
        t0 = time.time()
        while True:
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                self.got = True
                return self
            except (FileExistsError, PermissionError):
                pass
            try:
                pid = int(open(self.p).read() or 0)
                if not running(pid) and time.time() - os.path.getmtime(self.p) > 5:
                    os.remove(self.p)
                    continue
            except (OSError, ValueError):
                pass
            if time.time() - t0 > self.wait:
                return self
            time.sleep(1)

    def __exit__(self, *_):
        if self.got:
            try:
                os.remove(self.p)
            except OSError:
                pass


def running(pid):
    if not pid:
        return False
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
        k.CloseHandle(ctypes.c_void_p(h))
        return code.value == 259
    try:
        os.kill(int(pid), 0)
        return open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[0] != 'Z'
    except (OSError, IndexError):
        return False


def kill_tree(pid):
    """딸린 브라우저까지. node만 끊으면 남은 창들이 다음 조각의 코어를 먹는다."""
    if os.name == 'nt':
        # taskkill /T는 부모 번호만 본다. 윈도우는 끝난 프로세스의 번호를 다시 쓰므로, 우리를 띄우고 끝난 일꾼의 번호를 node가 물려받으면
        # 우리까지 '딸린 것'으로 끊긴다. 그래서 부모보다 나중에 태어난 것만 딸린 것으로 보고, 우리 자신은 늘 뺀다
        ps = ('$a=@(Get-CimInstance Win32_Process|Select-Object ProcessId,ParentProcessId,CreationDate);$r=@($a|Where-Object{$_.ProcessId -eq %d});$k=@($r);'
              'while($r.Count){$n=@();foreach($p in $r){$n+=@($a|Where-Object{$_.ParentProcessId -eq $p.ProcessId -and $_.CreationDate -ge $p.CreationDate -and $_.ProcessId -ne $p.ProcessId})};$k+=$n;$r=$n};'
              '$k|Where-Object{$_.ProcessId -ne %d}|ForEach-Object{Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue}') % (pid, os.getpid())
        try:
            subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, creationflags=NOWIN, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            pass
        subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True, creationflags=NOWIN)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass


def sites(log):
    """화면이 읽는 다른 저장소(seoks·top100·top100 data 갈래)를 집 배포 사본으로 맞추고 gate.js GATE_SITES로 넘김."""
    import deploy
    m = {}
    # 다른 줄이 배포하느라 사본을 쓰는 중이면 건드리지 않고 있는 그대로 읽는다
    with Lock('deploysrc', 60) as lk:
        for repo, name, branch, pre in (('seoks', 'seoks', None, '/seoks/'), ('top100', 'top100', None, '/top100/'), ('top100', 'top100-data', 'data', '/top100/gh-data/')):
            have = os.path.isdir(os.path.join(deploy.SRC, name, '.git'))
            if (have and not lk.got) or (lk.got and deploy.fetch(repo, name, branch)):
                m[pre] = os.path.join(deploy.SRC, name)
            else:
                log.write(f'{name} 못 받음 — 그 자료 없이 검사\n')
    return json.dumps(m, ensure_ascii=False)


SITES_JSON = '{}'


def baseline(led, lane, apps):
    """견줄 앞 화면을 장부 밖에 따로 떠 둔다. 바뀐 탭을 먼저 내보내면 장부의 good이 새 판으로 바뀌는데, 나머지 탭은 앞 판과 견줘야 한다."""
    base = os.path.join(WORK, f'base-{lane}')
    shutil.rmtree(base, ignore_errors=True)
    for a in apps:
        g = next((g for g in (os.path.join(led, d, a) for d in ('prev', 'good')) if os.path.isdir(g)), None)
        if g:
            shutil.copytree(g, os.path.join(base, 'good', a))
    return base


def first_tabs(app, base, out, src, lines):
    """바뀐 탭 가려내기(gate.js --diff). (바뀐 탭, 화면의 몫) 또는 None. 못 가리거나 바뀐 탭이 너무 많으면 예전처럼 한 번에 잰다."""
    good, od, t0 = os.path.join(base, 'good', app), os.path.join(out, 'diff'), time.time()
    if not os.path.isdir(good):
        return None
    os.makedirs(od, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8='1', NODE_PATH=os.path.join(PW, 'node_modules'), GATE_SITES=SITES_JSON, **({'GATE_CHANNEL': CHANNEL} if CHANNEL else {}))
    with open(od + '.log', 'wb') as lf:
        p = subprocess.Popen(['node', 'core/ui/gate/gate.js', app, '--diff', '--jobs', str(GATE_JOBS * 2), '--good', good, '--out', od], cwd=src, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, env=env,
                             **({'creationflags': NOWIN | 0x4000} if os.name == 'nt' else {'start_new_session': True}))
        try:
            rc = p.wait(timeout=240)
        except subprocess.TimeoutExpired:
            kill_tree(p.pid)
            p.wait()
            rc = 9
    d = T.jload(os.path.join(od, 'diff.json'), {}) if rc == 0 else {}
    ch, share = d.get('changed'), d.get('share', 1)
    lines.append(f"{app} 바뀐 탭: " + (f"못 가림({rc})" if ch is None else ', '.join(ch) or '없음') + f' · {time.time() - t0:.0f}초')
    return (ch, share) if ch and share <= FIRST_MAX else None


def split_jobs(app, tabs, share):
    """바뀐 탭 조각을 앞에, 나머지 탭 조각을 뒤에. [(앱, 엔진, 조각)], 앞 조각 수."""
    n = PARTS.get(app, 1)
    k = max(1, round(n * share))
    t = ','.join(tabs)
    a = [(app, e, (i, k, '--tabs', t)) for e in ENGINES for i in range(1, k + 1)]
    m = max(1, n - k)
    return a + [(app, e, (i, m, '--rest', t)) for e in ENGINES for i in range(1, m + 1)], len(a)


def one(app, eng, led, out, log_lines, src, lane, part=None):
    """gate.js 한 조각. 0 통과 · 1 막음 · 2 검사를 못 함 · 9 두 번 다 시간 넘김."""
    good = os.path.join(led, 'good', app)
    good = good if os.path.isdir(good) else src
    pick = part[2:] if part else ()          # ('--tabs', 'front') 바뀐 탭만, ('--rest', 'front') 나머지만
    od = os.path.join(out, f'{app}-{eng}' + (f'-{part[0]}' if part else '') + (f'-{pick[0][2:]}' if pick else ''))
    name, cap = f'{app} {eng}' + (f' {part[0]}/{part[1]}' if part else '') + (f" {'바뀐 탭' if pick[0] == '--tabs' else '나머지'}" if pick else ''), GATE_MAX_S[lane]
    env = dict(os.environ, PYTHONUTF8='1', NODE_PATH=os.path.join(PW, 'node_modules'), GATE_SITES=SITES_JSON, **({'GATE_CHANNEL': CHANNEL} if CHANNEL and eng == 'chromium' else {}))
    rc = 9
    if lane != 'fast':      # 짧은 줄이 도는 동안은 새 조각을 시작하지 않는다(12/25 14:41 14초 걸리던 노선도가 브리프와 겹쳐 7분 걸림)
        t0 = time.time()
        while busy('fast') and time.time() - t0 < 600:
            time.sleep(3)
    for i in range(2):
        shutil.rmtree(od, ignore_errors=True)
        os.makedirs(od, exist_ok=True)
        t0 = time.time()
        with open(od + '.log', 'wb') as lf:     # 파이프로 받으면 남은 브라우저가 쥐고 있어 끊은 뒤에도 기다리게 된다
            p = subprocess.Popen(['node', 'core/ui/gate/gate.js', app, '--engine', eng, '--jobs', str(GATE_JOBS), *(['--part', f'{part[0]}/{part[1]}'] if part else []), *pick, '--good', good, '--out', od],
                                 cwd=src, stdin=subprocess.DEVNULL, stdout=lf, stderr=subprocess.STDOUT, env=env,
                                 **({'creationflags': NOWIN | (0x20 if lane == 'fast' else 0x4000)} if os.name == 'nt' else {'start_new_session': True}))
            try:
                rc = p.wait(timeout=cap)
            except subprocess.TimeoutExpired:
                kill_tree(p.pid)
                p.wait()
                rc = 9
        log_lines.append(f'{name}: ' + (f'{cap}초 넘어 끊음' if rc == 9 else f'끝 코드 {rc} · {time.time() - t0:.0f}초') + (' — 한 번 더' if rc not in (0, 1) and not i else ''))
        if rc in (0, 1):
            return rc
    return rc


KNOWN = ('node', 'chrome', 'playwright', 'webkit', 'python', 'git', 'msmpeng', 'blender', 'ffmpeg', 'claude', 'codex', 'wrangler')


def load_watch(lines, stop):
    """재는 동안 2분마다 이 PC의 바쁨을 결과에 적는다(늦을 때 까닭을 보려고). 공개 저장소라 우리 도구 말고는 이름을 적지 않고 '그 밖'으로 묶는다."""
    import runjobs
    ps = 'Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | Where-Object {$_.PercentProcessorTime -gt 0} | ForEach-Object {"$($_.Name) $($_.PercentProcessorTime)"}'
    while not stop.is_set():
        try:
            cpu, free = runjobs.load_now()
            by, gpu = {}, ''
            if os.name == 'nt':
                g = sh(['powershell', '-NoProfile', '-Command', "(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object {$_.Name -like '*engtype_3D*' -or $_.Name -like '*Compute*' -or $_.Name -like '*Cuda*'} | Measure-Object UtilizationPercentage -Sum).Sum"], timeout=60)[1].strip()
                gpu = f' · 그래픽 {g}%' if g.isdigit() else ''
                for l in sh(['powershell', '-NoProfile', '-Command', ps], timeout=60)[1].splitlines():
                    n, _, v = l.strip().rpartition(' ')
                    if v.isdigit() and n.lower() not in ('_total', 'idle'):
                        k = next((k for k in KNOWN if k in n.lower()), '그 밖')
                        by[k] = by.get(k, 0) + int(v)
            lines.append(f'{dt.datetime.now(T.KST):%H:%M} CPU {cpu}% · 남은 메모리 {free}GB{gpu}' + ''.join(f' · {k} {v // (os.cpu_count() or 1)}%' for k, v in sorted(by.items(), key=lambda x: -x[1])[:5]))
        except Exception as e:  # noqa: BLE001
            lines.append(f'바쁨을 못 잼 {type(e).__name__}')
        stop.wait(120)


def part_jobs(apps):
    """[(앱, 엔진, 조각)] — 짧은 앱부터."""
    return [(a, e, (i, PARTS[a]) if PARTS.get(a, 1) > 1 else None) for a in sorted(apps, key=lambda a: PARTS.get(a, 1)) for e in ENGINES for i in range(1, PARTS.get(a, 1) + 1)]


def record(led, src, out, app, sha, lines, log, want=None, early=False):
    """한 앱의 결과를 장부에 적고 올린다(early: 바뀐 탭만 통과한 판을 먼저 내보낼 판으로). 밀리면 새 장부를 받아 처음부터 다시 적는다(note.sh와 같게 — 남이 먼저 적은 통과 표를 지우지 않게)."""
    for i in range(10):
        sh(['git', 'fetch', '-q', '--depth', '1', 'origin', 'screen-gate'], cwd=led)
        sh(['git', 'reset', '-q', '--hard', 'FETCH_HEAD'], cwd=led)
        sh(['git', 'clean', '-qfd'], cwd=led)
        rc, o = sh([PY, 'core/ui/gate/hold.py', *(['early', app] if early else ['record', os.path.join(out, app), '--main']), '--ledger', led], cwd=src,
                   env={'GATE_PARTS': str(want or len(ENGINES) * PARTS.get(app, 1)), 'GITHUB_SHA': sha, 'GATE_APP': app})
        if rc:
            lines.append(f'{app} 못 적음: ' + T.tail(o, 3))
            return False
        sh(['git', 'add', '-A'], cwd=led)
        sh(['git', '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com', 'commit', '-qm', f"화면 문 집 PC {app} {'바뀐 탭 먼저 ' if early else ''}{sha[:8]}"], cwd=led)
        rc, p = sh(['git', 'push', '-q', 'origin', 'HEAD:screen-gate'], cwd=led)
        if rc == 0:
            lines.append(f'{app} 적음: ' + T.tail(o, 3))
            return True
        log.write(p)
        time.sleep(min(20, 2 * (i + 1)))
    lines.append(f'{app}: 장부에 올리지 못함')
    return False


# ── 선점: main의 core/claims/에 줄마다 파일 하나. 허브 사본(hub/)을 건드리지 않고 올린다 ──
# 전에는 claim.py가 hub/에서 받고 올렸는데, 30초마다 되돌리는 launch.py와 다른 일꾼에 밀려 자주 실패했다(12/25 선점·풀기 모두)
def claim_path(me, lane):
    return f'core/claims/gate-home-{me}-{lane}.json'


def stale(me):
    """시한이 지난 내 옛 선점(커밋마다 하나씩 남던 것까지)."""
    out = []
    for p in glob.glob(os.path.join(HUB, 'core', 'claims', 'gate-home-*.json')):
        c = T.jload(p, {})
        try:
            if c.get('by') == me and dt.datetime.fromisoformat(c['until']) < dt.datetime.now(T.KST):
                out.append('core/claims/' + os.path.basename(p))
        except (KeyError, ValueError, TypeError):
            pass
    return out


def claim(me, lane, rid, sha, ct, apps):
    """apps {앱: 해시} — turn.py는 이 해시가 같을 때만 집에 맡긴다."""
    t, mine = dt.datetime.now(T.KST), claim_path(me, lane)
    body = {'key': os.path.basename(mine)[:-5], 'by': me, 'at': t.isoformat(timespec='seconds'), 'until': (t + dt.timedelta(minutes=CLAIM_MIN)).isoformat(timespec='seconds'),
            'lane': lane, 'run': rid, 'sha': sha[:12], 'ct': ct, 'apps': apps}
    try:
        return T.push_files({mine: json.dumps(body, ensure_ascii=False, indent=1).encode()}, f'선점: 화면 검사 {", ".join(apps)} {sha[:8]} ({me})',
                            drop=[p for p in stale(me) if p != mine], tries=6) == 'ok'
    except Exception:  # noqa: BLE001
        return False


def unclaim(me, lane, st):
    """도는 바퀴가 없는데 남은 내 선점을 푼다. 풀릴 때까지 2분마다."""
    left = [p for p in [claim_path(me, lane)] if os.path.exists(os.path.join(HUB, *p.split('/')))] + stale(me)
    mark = os.path.join(WORK, f'unclaim-{lane}')
    if not left or os.path.exists(mark) and time.time() - os.path.getmtime(mark) < 120:
        return
    open(mark, 'w').close()
    st['gate_claim'] = '남은 선점 풀기: ' + str(T.push_files({}, f'선점 풀기: 화면 검사 ({me})', drop=sorted(set(left)), tries=3))


def deploy_now(me):
    """통과한 화면을 바로 내보낸다. 집에서 못 내보내면 깃허브 배포를 깨운다."""
    import deploy
    have, miss = deploy.keys()
    if miss:
        return '열쇠 없음 — Actions·서버가 배포'
    c = T.jload(os.path.join(HUB, 'core', 'claims', 'deploy-home.json'), {})
    try:
        if c.get('by') not in (None, me) and dt.datetime.fromisoformat(c['until']) > dt.datetime.now(T.KST):
            return f"{c['by']}가 배포 중"
    except (KeyError, ValueError):
        pass
    t = dt.datetime.now(T.KST)
    with Lock('deploysrc', 1500) as lk:
        if not lk.got:
            res = {'ok': False, 'why': '앞 배포가 25분 넘게 끝나지 않음'}
        else:
            T.push_files({'core/claims/deploy-home.json': json.dumps({'key': 'deploy-home', 'by': me, 'at': t.isoformat(timespec='minutes'),
                          'until': (t + dt.timedelta(minutes=40)).isoformat(timespec='minutes')}, ensure_ascii=False, indent=1).encode()}, f'선점: deploy-home ({me})', tries=4)
            T.jdump({'t': time.time(), 'at': t.isoformat(timespec='seconds'), 'me': me}, os.path.join(deploy.WORK, 'active.json'))   # 3순위 배포 바퀴가 겹쳐 돌지 않게
            deploy.run(me)
            res = T.jload(os.path.join(deploy.WORK, 'result.json'), {})
    if not res.get('ok'):
        try:
            gh('actions/workflows/deploy-site.yml/dispatches', 'POST', {'ref': 'main'})
            res['next'] = '깃허브 배포를 깨움'
        except Exception as e:  # noqa: BLE001
            res['next'] = f'깃허브 배포도 못 깨움({type(e).__name__})'
    T.push_files({'core/home/deploy_last.json': json.dumps(res, ensure_ascii=False, indent=1).encode()}, f"집 배포 {'함' if res.get('ok') else '실패'} ({me})",
                 drop=['core/claims/deploy-home.json'], tries=6)
    return res


def status_path(me, lane):
    return f'core/home/gate/{me}.json' if lane == 'fast' else f'core/home/gate/{me}-{lane}.json'


def push_status(me, lane, res, lines, end=False):
    """집 화면 검사 결과 한 장(줄마다)을 허브 core/home/gate/에. 끝날 때는 선점 풀기와 한 커밋으로."""
    body = dict(res, lines=lines[-40:])
    try:
        if res.get('ok') is False:
            body['log_tail'] = T.tail(open(os.path.join(WORK, f'gate-{lane}.log'), encoding='utf-8', errors='replace').read(), 6)
    except OSError:
        pass
    try:
        return T.push_files({status_path(me, lane): json.dumps(body, ensure_ascii=False, indent=1, default=str).encode()},
                            f"집 화면 검사 {res.get('sha', '')[:8]} {', '.join(res.get('done') or []) or ('실패' if res.get('ok') is False else '바뀐 화면 없음')}",
                            drop=[claim_path(me, lane)] if end else (), tries=12 if end else 4)
    except Exception as e:  # noqa: BLE001
        return f'{type(e).__name__}'


def set_active(name, **k):
    p = os.path.join(WORK, f'active-{name}.json')
    T.jdump({**T.jload(p, {}), **k}, p)


def clear_active(name):
    try:
        os.remove(os.path.join(WORK, f'active-{name}.json'))
    except OSError:
        pass


def run(me, lane, sha):
    """끝까지 재서 장부에 올렸을 때만, 실제로 잰 사본의 해시를 last-<줄>.json에 적는다."""
    os.makedirs(WORK, exist_ok=True)
    set_active(lane, pid=os.getpid())
    t0 = time.time()
    res = {'at': dt.datetime.now(T.KST).isoformat(timespec='seconds'), 'run': f'{sha[:8]}-{int(t0)}', 'sha': sha[:12], 'by': me, 'lane': lane, 'lane_apps': list(LANES[lane]), 'apps': [], 'done': [], 'rcs': {}}
    if not os.path.exists(os.path.join(WORK, 'active.json')):      # 줄로 나누기 전(12/25)의 폴더
        for d in ('src', 'led', 'out'):
            shutil.rmtree(os.path.join(WORK, d), ignore_errors=True)
    lines, stop, dep, want, dex = [], threading.Event(), None, False, cf.ThreadPoolExecutor(max_workers=1)
    log = open(os.path.join(WORK, f'gate-{lane}.log'), 'w', encoding='utf-8')
    try:
        led, src = ledger(log, lane), snapshot(sha, log, lane)
        if not led or not src:
            raise RuntimeError('화면 문 장부나 그 커밋 사본을 못 받음')
        rc, o = sh([PY, 'core/ui/gate/hold.py', 'need', '--ledger', led], cwd=src)
        if rc:
            raise RuntimeError('검사할 앱을 못 정함: ' + T.tail(o))
        rc, h = sh([PY, 'core/ui/gate/hold.py', 'hash'], cwd=src)
        if rc:
            raise RuntimeError('화면 코드 해시를 못 냄: ' + T.tail(h))
        hashes = {a: v for a, v in json.loads(h.strip().splitlines()[-1]).items() if a in LANES[lane]}
        apps = res['apps'] = [a for a in json.loads(o.strip().splitlines()[-1]) if a in LANES[lane]]
        if apps:
            ct = int(sh(['git', 'log', '-1', '--format=%ct', sha], cwd=src)[1].strip() or 0)

            def hold_claim():      # 못 올렸으면 1분마다, 올렸으면 6분마다 새로. 검사는 이것을 기다리지 않는다
                while not stop.is_set():
                    ok = claim(me, lane, res['run'], sha, ct, {a: hashes[a] for a in apps if a not in res['done']} or {a: hashes[a] for a in apps})
                    res['claimed'] = res.get('claimed') or ok
                    lines.append('선점 못 올림 — 검사는 그대로 하고 1분 뒤 다시') if not ok else None
                    stop.wait(RENEW_S if ok else 60)
            keeper = threading.Thread(target=hold_claim, daemon=True)
            keeper.start()
            threading.Thread(target=load_watch, args=(lines, stop), daemon=True).start()
            if not ensure_pw(log):
                raise RuntimeError('playwright를 못 깖')
            global SITES_JSON
            SITES_JSON = sites(log)
            out = os.path.join(WORK, f'out-{lane}')
            shutil.rmtree(out, ignore_errors=True)
            base = baseline(led, lane, apps)
            two = first_tabs(SLOW, base, out, src, lines) if SLOW in apps else None      # 오래 걸리는 앱만 바뀐 탭부터(12/27 석스님 "바꾸기")
            jobs, k = split_jobs(SLOW, *two) if two else ([], 0)
            jobs = part_jobs([a for a in apps if not (two and a == SLOW)]) + jobs
            with cf.ThreadPoolExecutor(max_workers=GATE_PROCS) as ex:
                left = {}
                for a, e, part in jobs:
                    left.setdefault(a, []).append(ex.submit(one, a, e, base, os.path.join(out, a), lines, src, lane, part))
                bad, count = [], {a: len(fs) for a, fs in left.items()}
                first, out_early = left[SLOW][:k] if two else [], False
                while left:
                    if first and all(f.done() for f in first):
                        if not any(f.result() for f in first):
                            out_early = record(led, src, out, SLOW, sha, lines, log, early=True)
                            want = want or out_early
                        else:
                            lines.append('바뀐 탭에서 막혀 먼저 내보내지 않음')
                        res['first'], first = {'tabs': two[0], 'out': out_early}, []
                        push_status(me, lane, res, lines)
                    for a in [a for a, fs in left.items() if all(f.done() for f in fs)]:   # 앱 하나가 끝나면 다른 앱을 기다리지 않고 적고 내보낸다
                        res['rcs'][a] = [f.result() for f in left.pop(a)]
                        if not record(led, src, out, a, sha, lines, log, want=count[a]) or any(r not in (0, 1) for r in res['rcs'][a]):
                            bad.append(a)
                            continue
                        res['done'].append(a)
                        blocked = any(res['rcs'][a])
                        want = want or (blocked if a == SLOW and out_early else not blocked)      # 먼저 나간 판이 다 통과하면 다시 내보낼 것이 없고, 막혔으면 앞 화면으로 되돌린다
                        if left:
                            push_status(me, lane, res, lines)
                    if want and (dep is None or dep.done()):
                        dep, want = dex.submit(deploy_now, me), False
                    time.sleep(1)
            if bad:     # 막힌 것(1)은 끝까지 잰 것이다. 시간을 넘겼거나(9) 검사를 못 했으면(2) 깃허브가 이어 재고 집도 다시 잰다
                raise RuntimeError('끝까지 못 잰 앱: ' + ', '.join(bad))
        res['ok'] = True
    except Exception as e:  # noqa: BLE001
        res.update(ok=False, why=f'{type(e).__name__}: {str(e)[:600]}')
    finally:
        stop.set()
        if 'keeper' in locals():
            keeper.join(180)        # 올리는 중이던 선점이 풀기 뒤에 되살아나지 않게
        lp = os.path.join(WORK, f'last-{lane}.json')
        last = T.jload(lp, {})
        if res.get('ok'):
            last.update(hash=hashes, sha=sha, n=0, retry_at=0, ok_once=True, msg=f"{dt.datetime.now(T.KST):%H:%M} {sha[:8]} " + (', '.join(res['done']) or '바뀐 화면 없음'))
        else:
            wait = BACK_MIN[min(max(last.get('n', 1), 1), len(BACK_MIN)) - 1]
            last.update(retry_at=time.time() + wait * 60, msg=f"실패 — {wait}분 뒤 다시: {res.get('why', '')[:80]}")
        T.jdump(last, lp)
        res.update(end=True, sec=int(time.time() - t0))     # 끝난 회차 표(turn.py가 풀리지 않은 선점을 끝난 것으로 봄)
        if res['apps'] or not res.get('ok') or (T.jload(os.path.join(HUB, *status_path(me, lane).split('/')), {}) or {}).get('ok') is False:
            lines.append('결과 올리기: ' + str(push_status(me, lane, res, lines, end=True)))
        log.write('\n'.join(lines))
        log.close()
        clear_active(lane)          # 배포를 기다리는 동안 새 판이 오면 바로 잴 수 있게 먼저 놓는다
    if want:
        dep = dex.submit(deploy_now, me)
    try:
        res['deploy'] = dep.result() if dep else None
    except Exception as e:  # noqa: BLE001
        res['deploy'] = f'{type(e).__name__}: {str(e)[:200]}'
    res['lines'] = lines
    T.jdump(res, os.path.join(WORK, f'result-{lane}.json'))


# ── PR 검사도 집 PC에서(12/25 코디네이터: 화면 문 PR 회차가 Actions 자리를 먼저 차지해 배포가 밀림) ──
# 같은 저장소 갈래의 열린 PR만(남의 저장소에서 온 PR 코드는 집에서 돌리지 않음). 결과는 PR 끝 커밋의 상태 'screen-gate/home'으로 —
# Actions(turn.py pull_request)는 이 상태가 있으면 다시 재지 않고, 집이 꺼졌거나 못 믿을 때만 잰다. 통과 표(장부)는 main만 적음.
PR_CTX = 'screen-gate/home'
PR_PATHS = ('core/ui/', 'core/share/', 'home.js', 'pb/', 'ta/', 'fund/', 'regime/', 'brief/', 'map/')
PR_EXT = ('.js', '.css', '.html')


def gh(path, method='GET', body=None):
    import pool_sync as P
    return P.call('https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/' + path, method,
                  json.dumps(body).encode() if body is not None else None)


def pr_todo():
    """(번호, 끝 커밋) 하나 — 화면 파일이 바뀌었고 집이 아직 안 잰 PR, 오래 기다린 것부터."""
    done = T.jload(os.path.join(WORK, 'pr_done.json'), {})
    for pr in sorted(gh('pulls?state=open&base=main&per_page=50'), key=lambda x: x['updated_at']):
        sha = pr['head']['sha']
        if pr['head']['repo'] is None or pr['head']['repo']['full_name'] != pr['base']['repo']['full_name'] or done.get(str(pr['number'])) == sha:
            continue
        files = [f['filename'] for f in gh(f"pulls/{pr['number']}/files?per_page=100")]
        if not any(f.startswith(PR_PATHS) and f.endswith(PR_EXT) for f in files):
            done[str(pr['number'])] = sha
            continue
        T.jdump(done, os.path.join(WORK, 'pr_done.json'))
        return pr['number'], sha
    T.jdump(done, os.path.join(WORK, 'pr_done.json'))
    return None


def run_pr(me, num, sha):
    os.makedirs(WORK, exist_ok=True)
    set_active('pr', pid=os.getpid())
    lines, st, why, stop, at = [], 'error', '', threading.Event(), dt.datetime.now(T.KST).isoformat(timespec='seconds')

    def report(**k):
        res = {'at': at, 'by': me, 'pr': num, 'sha': sha[:12], 'state': st, 'why': why, **k, 'lines': lines[-60:]}
        T.jdump(res, os.path.join(WORK, 'result-pr.json'))
        try:
            return T.push_files({f'core/home/gate_pr/{me}.json': json.dumps(res, ensure_ascii=False, indent=1).encode()}, f"집 화면 검사 PR {num} {k.get('state', st)}", tries=5)
        except Exception as e:  # noqa: BLE001
            return type(e).__name__

    def beat():      # 중간에 멈춰도 어디까지 갔는지 남게
        while not stop.wait(300):
            report(state='pending')
    try:
        gh(f'statuses/{sha}', 'POST', {'state': 'pending', 'context': PR_CTX, 'description': f'집 PC({me})가 재는 중'})
        with open(os.path.join(WORK, 'gate-pr.log'), 'w', encoding='utf-8') as log:
            rc, o = sh(['git', 'fetch', '-q', 'origin', f'pull/{num}/head'])
            led, src = ledger(log, 'pr'), (snapshot(sha, log, 'pr') if rc == 0 else None)
            if not led or not src:
                raise RuntimeError('PR 커밋이나 화면 문 장부를 못 받음')
            rc, o = sh([PY, 'core/ui/gate/hold.py', 'need', '--ledger', led], cwd=src)
            if rc:
                raise RuntimeError('검사할 앱을 못 정함: ' + T.tail(o))
            apps = json.loads(o.strip().splitlines()[-1])
            if apps:
                threading.Thread(target=load_watch, args=(lines, stop), daemon=True).start()
                threading.Thread(target=beat, daemon=True).start()
                ensure_pw(log)
                global SITES_JSON
                SITES_JSON = sites(log)
                out = os.path.join(WORK, 'out-pr')
                shutil.rmtree(out, ignore_errors=True)
                with cf.ThreadPoolExecutor(max_workers=GATE_PROCS) as ex:
                    rcs = [(a, ex.submit(one, a, e, led, os.path.join(out, a), lines, src, 'pr', part)) for a, e, part in part_jobs(apps)]
                block, bad = sorted({a for a, f in rcs if f.result() == 1}), sorted({a for a, f in rcs if f.result() not in (0, 1)})
                # 시간을 넘겼거나 검사를 못 한 것은 막힌 것이 아니다. error로 남겨 깃허브가 잰다
                st, why = ('failure', '막힘: ' + ', '.join(block)) if block else ('error', '집 PC가 끝까지 못 잼: ' + ', '.join(bad)) if bad else ('success', '통과: ' + ', '.join(apps))
            else:
                st, why = 'success', '바뀐 화면 없음(모두 통과한 판)'
    except Exception as e:  # noqa: BLE001
        st, why = 'error', f'집 PC가 못 잼({type(e).__name__}: {str(e)[:80]}) — Actions가 잼'
    stop.set()
    try:
        gh(f'statuses/{sha}', 'POST', {'state': st, 'context': PR_CTX, 'description': why[:138]})
        d = T.jload(os.path.join(WORK, 'pr_done.json'), {})
        d[str(num)] = sha
        T.jdump(d, os.path.join(WORK, 'pr_done.json'))
    except Exception as e:  # noqa: BLE001
        lines.append(f'깃허브에 상태를 못 적음 {type(e).__name__}')
    report()
    clear_active('pr')


def busy(name):
    """그 줄이 지금 도는 중인가. 죽었거나 너무 오래된 것은 치우고 거짓."""
    a = T.jload(os.path.join(WORK, f'active-{name}.json'), {})
    if not a:
        return None
    age = time.time() - a.get('t', 0)
    if (running(a['pid']) if a.get('pid') else age < 90) and age < RUN_MAX_MIN * 60:
        return a
    if a.get('pid') and running(a['pid']):
        kill_tree(a['pid'])
    clear_active(name)
    return None


def spawn(name, *args, **info):
    set_active(name, t=time.time(), **info)
    subprocess.Popen([PY, os.path.abspath(__file__), *args], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': NOWIN | 0x200} if os.name == 'nt' else {'start_new_session': True}))


def pr_start(me, st):
    if busy('pr'):
        st['gate'] += ' · PR 검사 도는 중'
        return
    try:
        t = pr_todo()
    except Exception as e:  # noqa: BLE001
        st['gate'] += f' · PR 목록 못 읽음({type(e).__name__})'
        return
    if t:
        spawn('pr', 'pr', me, str(t[0]), t[1], sha=t[1], pr=t[0])
        st['gate'] += f' · PR {t[0]} 검사 시작'


def start(cfg, st, me=T.ME):
    os.makedirs(WORK, exist_ok=True)
    sha, now_h, said, idle, once = head(), None, [], True, bool(T.jload(os.path.join(WORK, 'last.json'), {}).get('ok_once'))
    if not sha:
        st['gate'] = '허브 커밋을 못 읽음'
        return
    if not shutil.which('node') or not npm():
        st['gate'] = 'node 없음 — Actions가 검사'
        return
    for lane, apps in LANES.items():
        a = busy(lane)
        lp = os.path.join(WORK, f'last-{lane}.json')
        last = T.jload(lp, {})
        once = once or last.get('ok_once')
        if a:
            said.append(f"{lane} 도는 중({a.get('sha', '')[:8]})")
            idle = False
            continue
        try:
            unclaim(me, lane, st)
        except Exception as e:  # noqa: BLE001
            st['gate_claim'] = f'{type(e).__name__}'
        if last.get('sha') == sha and last.get('hash'):
            said.append(f"{lane} {last.get('msg', '')}")
            continue
        if now_h is None:
            rc, o = sh([PY, 'core/ui/gate/hold.py', 'hash'], timeout=120)
            try:
                now_h = json.loads(o.strip().splitlines()[-1])
            except (ValueError, IndexError):
                st['gate'] = '화면 코드 해시를 못 냄 — 다음 바퀴에 다시(그동안 Actions가 검사)'
                return
        want = {x: now_h[x] for x in apps}
        if last.get('hash') == want:      # 끝까지 재서 장부에 올린 판. 선점만 잡았거나 재다 멈춘 판은 여기 오지 않는다
            T.jdump({**last, 'sha': sha}, lp)
            said.append(f"{lane} 화면 코드 그대로 · {last.get('msg', '')}")
            continue
        same = last.get('try') == want
        if same and time.time() < (last.get('retry_at') or 0):
            said.append(f"{lane} {last.get('msg', '')}")
            continue
        # retry_at은 이 바퀴가 말없이 죽었을 때 바로 되풀이하지 않게 미리 적어 둔다
        T.jdump({**last, 'try': want, 'n': last.get('n', 0) + 1 if same else 1, 'retry_at': time.time() + 120, 'msg': f'{sha[:8]} 재다 멈춤 — 다시'}, lp)
        spawn(lane, 'run', me, lane, sha, sha=sha)
        said.append(f'{lane} {sha[:8]} 화면 검사 시작')
        idle = False
    st['gate'] = ' / '.join(said)
    if idle and once:      # 한 번이라도 끝까지 잰 PC만 PR도 맡음
        pr_start(me, st)


if __name__ == '__main__':
    if len(sys.argv) > 4 and sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3], sys.argv[4])
    if len(sys.argv) > 4 and sys.argv[1] == 'pr':
        run_pr(sys.argv[2], int(sys.argv[3]), sys.argv[4])
