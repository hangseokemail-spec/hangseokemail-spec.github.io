#!/usr/bin/env python3
"""집 PC가 켜져 있으면 화면 문 검사와 seoks.app 배포를 먼저(12/25 11:24 석스님 "빠르게 해야 하는것들 이 자체 컴에서 먼저 처리해.. 이 컴이 켜있을 땐 서버에서 작업하지 말고 이컴 컴퓨팅 활용해").

start(cfg, st, me): worker.py가 바퀴마다 — 허브 main 끝 커밋이 지난번과 다르면 선점(gate-home-<커밋 8자>)을 잡고 뒤에서 run.
run: ① 화면 문 장부(screen-gate 갈래) 받기 → ② hold.py need로 검사할 앱 → ③ 앱 × 엔진(chromium·webkit)을 동시에 gate.js로
     (하나가 GATE_MAX_S를 넘으면 끊고 한 번 더) → ④ hold.py record(GATE_PARTS=2, --main)로 장부에 적고 푸시 → ⑤ 집 배포(deploy.py run).
검사는 건너뛰지 않는다. Actions 검사(screen-gate.yml)·배포(deploy-site.yml)·서버 배포는 그대로 남아, 집이 꺼져 있으면 그쪽이 한다.
같은 화면 코드는 장부의 pass/<앱>-<해시>.json 하나로 통과가 정해지므로 집과 Actions 어느 쪽이 먼저 적어도 같다.
배포가 겹쳐도 옛 판이 새 판을 덮지 않는다(deploy_cf.py live_newer — 나가 있는 판이 더 새것이면 건너뜀).
"""
import functools, concurrent.futures as cf, datetime as dt, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasks as T  # noqa: E402

HUB, BASE, NOWIN, PY = T.HUB, T.BASE, T.NOWIN, T.PY
WORK = os.path.join(BASE, 'gate')
PW = os.path.join(BASE, 'pw')
PW_VER = '1.63.0'            # screen-gate.yml과 같게
GATE_MAX_S = 360             # 검사 하나(앱 × 엔진) 상한 — 넘으면 끊고 한 번 더
ENGINES = ('chromium', 'webkit')
TTL_MIN = 50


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
    os.makedirs(PW, exist_ok=True)
    rc, o = sh([npm(), 'i', '--prefix', PW, '-s', f'playwright@{PW_VER}'], cwd=PW, timeout=900)
    log.write(o[-2000:])
    if rc:
        raise RuntimeError('npm i playwright 실패: ' + o[-400:])
    npx = (shutil.which('npx.cmd') or shutil.which('npx'))
    global CHANNEL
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
    if not CHANNEL:
        open(mark, 'w').close()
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


def ledger(log):
    """screen-gate 갈래 사본(seoks-hq/gate/led)을 원격 그대로."""
    led = os.path.join(WORK, 'led')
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


def snapshot(sha, log):
    """검사하는 동안 허브 사본이 30초마다 새 커밋으로 바뀌어도 흔들리지 않게, 그 커밋을 따로 펼친 사본(git worktree)."""
    src = os.path.join(WORK, 'src')
    if not os.path.isdir(os.path.join(src, 'core')):
        shutil.rmtree(src, ignore_errors=True)
        sh(['git', 'worktree', 'prune'])
        rc, o = sh(['git', 'worktree', 'add', '-q', '--detach', src, sha])
        if rc:
            log.write(o)
            return None
    rc, o = sh(['git', 'checkout', '-q', '--detach', '--force', sha], cwd=src)
    if rc:
        log.write(o)
        return None
    return src


def sites(log):
    """화면이 읽는 다른 저장소(seoks·top100·top100 data 갈래)를 집 배포 사본으로 맞추고 gate.js GATE_SITES로 넘김."""
    import deploy
    m = {}
    for repo, name, branch, pre in (('seoks', 'seoks', None, '/seoks/'), ('top100', 'top100', None, '/top100/'), ('top100', 'top100-data', 'data', '/top100/gh-data/')):
        if deploy.fetch(repo, name, branch):
            m[pre] = os.path.join(deploy.SRC, name)
        else:
            log.write(f'{name} 못 받음 — 그 자료 없이 검사\n')
    return json.dumps(m, ensure_ascii=False)


SITES_JSON = '{}'


PARTS = {'brief': 6}     # 12/25 13:10 브리프 전체가 크롬만 19분 — 조각으로 나눠 동시에(Actions도 조각으로 잼). 없으면 1


def one(app, eng, led, out, log_lines, src, part=None):
    good = os.path.join(led, 'good', app)
    good = good if os.path.isdir(good) else src
    od = os.path.join(out, f'{app}-{eng}' + (f'-{part[0]}' if part else ''))
    name = f'{app} {eng}' + (f' {part[0]}/{part[1]}' if part else '')
    for i in range(2):
        shutil.rmtree(od, ignore_errors=True)
        t0 = time.time()
        try:
            rc, o = sh(['node', 'core/ui/gate/gate.js', app, '--engine', eng, *(['--part', f'{part[0]}/{part[1]}'] if part else []), '--good', good, '--out', od], cwd=src, timeout=GATE_MAX_S,
                       env={'NODE_PATH': os.path.join(PW, 'node_modules'), 'GATE_SITES': SITES_JSON, **({'GATE_CHANNEL': CHANNEL} if CHANNEL and eng == 'chromium' else {})})
        except subprocess.TimeoutExpired:
            log_lines.append(f'{name}: {GATE_MAX_S}초 넘어 끊음 — {"한 번 더" if not i else "포기(Actions 줍기가 15분 안에 이어 잼)"}')
            continue
        log_lines.append(f'{name}: 끝 코드 {rc} · {time.time() - t0:.0f}초')
        return rc
    return 9


def push_ledger(led, sha, log):
    for i in range(5):
        sh(['git', 'add', '-A'], cwd=led)
        if sh(['git', 'diff', '--cached', '--quiet'], cwd=led)[0] == 0:
            return 'no-change'
        sh(['git', '-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com', 'commit', '-qm',
            f'화면 문 집 PC {sha[:8]}'], cwd=led)
        rc, o = sh(['git', 'push', '-q', 'origin', 'HEAD:screen-gate'], cwd=led)
        if rc == 0:
            return 'ok'
        log.write(o)
        time.sleep(4 * (i + 1))
        sh(['git', 'fetch', '-q', '--depth', '1', 'origin', 'screen-gate'], cwd=led)
        sh(['git', 'reset', '-q', '--soft', 'FETCH_HEAD'], cwd=led)   # 남이 먼저 적은 것 위에 다시(이번 결과 파일은 작업 폴더에 남음)
    return 'fail'


def deploy_now(me):
    import deploy
    have, miss = deploy.keys()
    if miss:
        return '열쇠 없음 — Actions·서버가 배포'
    if subprocess.run([PY, 'core/tools/claim.py', 'take', 'deploy-home', '--by', me, '--ttl', '40'], cwd=HUB, capture_output=True,
                      timeout=180, creationflags=NOWIN, env=dict(os.environ, PYTHONUTF8='1')).returncode:
        return '다른 PC가 배포 중'
    deploy.run(me)      # 끝나면 deploy-home 선점을 스스로 놓음
    return T.jload(os.path.join(deploy.WORK, 'result.json'), {})


def push_status(me, res, lines):
    """집 화면 검사 결과 한 장을 허브 core/home/gate/<기기>.json에(앱마다·끝날 때만 — 화면 코드가 바뀐 때만 도니 잦지 않음)."""
    try:
        body = dict(res, lines=lines[-20:])
        try:
            body['log_tail'] = open(os.path.join(WORK, 'gate.log'), encoding='utf-8', errors='replace').read()[-1500:]
        except OSError:
            pass
        T.push_files({f'core/home/gate/{me}.json': json.dumps(body, ensure_ascii=False, indent=1, default=str).encode()},
                     f"집 화면 검사 {res.get('sha', '')[:8]} {', '.join(res.get('done') or []) or ('실패' if res.get('ok') is False else '시작')}", tries=8)
    except Exception:  # noqa: BLE001
        pass


def run(me, sha):
    os.makedirs(WORK, exist_ok=True)
    res, lines = {'at': dt.datetime.now(T.KST).isoformat(timespec='seconds'), 'sha': sha[:12], 'by': me}, []
    try:
        with open(os.path.join(WORK, 'gate.log'), 'w', encoding='utf-8') as log:
            led, src = ledger(log), snapshot(sha, log)
            if not led or not src:
                raise RuntimeError('화면 문 장부나 그 커밋 사본을 못 받음')
            rc, o = sh([PY, 'core/ui/gate/hold.py', 'need', '--ledger', led], cwd=src)
            apps = json.loads(o.strip().splitlines()[-1]) if rc == 0 else None
            if apps is None:
                raise RuntimeError('검사할 앱을 못 정함: ' + T.tail(o))
            res['apps'] = apps
            if apps:
                if not ensure_pw(log):
                    raise RuntimeError('playwright를 못 깖')
                global SITES_JSON
                SITES_JSON = sites(log)
                out = os.path.join(WORK, 'out')
                shutil.rmtree(out, ignore_errors=True)
                res['done'], res['rcs'] = [], {}
                # 앱 하나의 두 엔진이 끝나면 그 앱부터 장부에 적고 바로 배포(12/25 코디네이터 — 다섯 앱이 다 끝나길 기다리지 않게)
                with cf.ThreadPoolExecutor(max_workers=8) as ex:
                    fut = {a: [ex.submit(one, a, e, led, os.path.join(out, a), lines, src, *([(i, PARTS[a])] if PARTS.get(a, 1) > 1 else []))
                               for e in ENGINES for i in range(1, PARTS.get(a, 1) + 1)] for a in apps}
                    left = dict(fut)
                    while left:
                        for a, fs in list(left.items()):
                            if all(f.done() for f in fs):
                                left.pop(a)
                                res['rcs'][a] = [f.result() for f in fs]
                                rc, o = sh([PY, 'core/ui/gate/hold.py', 'record', os.path.join(out, a), '--ledger', led, '--main'], cwd=src,
                                           env={'GATE_PARTS': str(len(ENGINES) * PARTS.get(a, 1)), 'GITHUB_SHA': sha, 'GATE_APP': a})
                                lines.append(f'{a} 적음: ' + T.tail(o, 3))
                                res['ledger'] = push_ledger(led, sha, log)
                                res['done'].append(a)
                                res['deploy'] = deploy_now(me)
                                push_status(me, res, lines)
                        time.sleep(3)
            log.write('\n'.join(lines))
            # 끝까지 못 잰 앱(시간 넘겨 포기 9)이 있으면 이 바퀴는 실패로 친다 — Actions가 바로 이어 재고(turn.home이 '깃허브'),
            # 집도 2분 뒤 같은 화면 코드를 다시 잰다(12/25 13:30 브리프가 포기로 끝났는데 ok라 아무도 다시 재지 않음)
            gave = [a for a, rs in (res.get('rcs') or {}).items() if 9 in rs]
            if gave:
                res['gave_up'] = gave
                raise RuntimeError('끝까지 못 잰 앱: ' + ', '.join(gave))
        if not apps:
            res['deploy'] = deploy_now(me)
        res['ok'] = True
        lp = os.path.join(WORK, 'last.json')
        T.jdump({**T.jload(lp, {}), 'ok_once': True}, lp)     # 끝까지 한 번 잰 PC만 PR도 맡음
    except Exception as e:  # noqa: BLE001
        res.update(ok=False, why=f'{type(e).__name__}: {str(e)[:600]}')
    finally:
        if not res.get('ok'):      # 실패면 같은 화면 코드도 다음 바퀴에 다시(start의 해시 건너뛰기를 풂)
            lp = os.path.join(WORK, 'last.json')
            T.jdump({**T.jload(lp, {}), 'hash': '', 'retry_at': time.time() + 120, 'msg': f"실패 — 15분 뒤 다시: {res.get('why', '')[:80]}"}, lp)
        res['lines'], res['end'] = lines[-20:], True     # 끝난 회차 표(turn.home이 풀리지 않은 선점을 끝난 것으로 봄)
        push_status(me, res, lines)
        res['sec'] = int(time.time() - time.mktime(time.strptime(res['at'][:19], '%Y-%m-%dT%H:%M:%S')))
        T.jdump(res, os.path.join(WORK, 'result.json'))
        subprocess.run([PY, 'core/tools/claim.py', 'release', f'gate-home-{sha[:8]}', '--by', me], cwd=HUB, capture_output=True, timeout=180,
                       creationflags=NOWIN, env=dict(os.environ, PYTHONUTF8='1'))
        try:
            os.remove(os.path.join(WORK, 'active.json'))
        except OSError:
            pass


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
    lines, ok, why = [], False, ''
    try:
        gh(f'statuses/{sha}', 'POST', {'state': 'pending', 'context': PR_CTX, 'description': f'집 PC({me})가 재는 중'})
        with open(os.path.join(WORK, 'gate-pr.log'), 'w', encoding='utf-8') as log:
            rc, o = sh(['git', 'fetch', '-q', 'origin', f'pull/{num}/head'])
            led, src = ledger(log), (snapshot(sha, log) if rc == 0 else None)
            if not led or not src:
                raise RuntimeError('PR 커밋이나 화면 문 장부를 못 받음')
            rc, o = sh([PY, 'core/ui/gate/hold.py', 'need', '--ledger', led], cwd=src)
            apps = json.loads(o.strip().splitlines()[-1]) if rc == 0 else None
            if apps is None:
                raise RuntimeError('검사할 앱을 못 정함: ' + T.tail(o))
            if apps:
                ensure_pw(log)
                global SITES_JSON
                SITES_JSON = sites(log)
                out = os.path.join(WORK, 'out-pr')
                shutil.rmtree(out, ignore_errors=True)
                with cf.ThreadPoolExecutor(max_workers=8) as ex:
                    rcs = {(a, e, i): ex.submit(one, a, e, led, os.path.join(out, a), lines, src, *([(i, PARTS[a])] if PARTS.get(a, 1) > 1 else []))
                           for a in apps for e in ENGINES for i in range(1, PARTS.get(a, 1) + 1)}
                bad = sorted({k[0] for k, f in rcs.items() if f.result()})
                ok, why = not bad, ('막힘: ' + ', '.join(bad) if bad else '통과: ' + ', '.join(apps))
            else:
                ok, why = True, '바뀐 화면 없음(모두 통과한 판)'
    except Exception as e:  # noqa: BLE001
        why = f'집 PC가 못 잼({type(e).__name__}: {str(e)[:80]}) — Actions가 잼'
    try:
        # 못 잰 것은 error로 — turn.py가 Actions 검사로 넘김. 잰 결과는 success/failure
        st = 'success' if ok else ('failure' if why.startswith('막힘') else 'error')
        gh(f'statuses/{sha}', 'POST', {'state': st, 'context': PR_CTX, 'description': why[:138]})
        d = T.jload(os.path.join(WORK, 'pr_done.json'), {})
        d[str(num)] = sha
        T.jdump(d, os.path.join(WORK, 'pr_done.json'))
    except Exception:  # noqa: BLE001
        pass
    T.jdump({'at': dt.datetime.now(T.KST).isoformat(timespec='seconds'), 'pr': num, 'sha': sha[:12], 'ok': ok, 'why': why, 'lines': lines[-12:]},
            os.path.join(WORK, 'result-pr.json'))
    try:
        os.remove(os.path.join(WORK, 'active.json'))
    except OSError:
        pass


def pr_start(me, st):
    try:
        t = pr_todo()
    except Exception as e:  # noqa: BLE001
        st['gate'] += f' · PR 목록 못 읽음({type(e).__name__})'
        return
    if not t:
        return
    num, sha = t
    T.jdump({'t': time.time(), 'sha': sha, 'pr': num}, os.path.join(WORK, 'active.json'))
    subprocess.Popen([PY, os.path.abspath(__file__), 'pr', me, str(num), sha], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': NOWIN | 0x200} if os.name == 'nt' else {'start_new_session': True}))
    st['gate'] += f' · PR {num} 검사 시작'


def start(cfg, st, me=T.ME):
    os.makedirs(WORK, exist_ok=True)
    a = T.jload(os.path.join(WORK, 'active.json'), {})
    if a and time.time() - a.get('t', 0) < TTL_MIN * 60:
        st['gate'] = f"화면 검사·배포 도는 중({a.get('sha', '')[:8]})"
        return
    sha = head()
    last = T.jload(os.path.join(WORK, 'last.json'), {})
    if not sha or last.get('sha') == sha:
        st['gate'] = '새 커밋 없음' + (f" · 지난번 {last.get('msg', '')}" if last.get('msg') else '')
        pr_start(me, st) if (last.get('ok_once') or T.jload(os.path.join(WORK, 'result.json'), {}).get('ok')) else None
        return
    # 화면 코드가 그대로면 선점도 안 함 — 선점 커밋이 다시 새 커밋을 만들어 바퀴마다 검사가 도는 일을 막음(12/25 11:34 고침)
    try:
        hs = subprocess.run([PY, 'core/ui/gate/hold.py', 'hash'], cwd=HUB, capture_output=True, timeout=60, creationflags=NOWIN).stdout.decode().strip() + ' v2'
    except Exception:  # noqa: BLE001
        hs = ''
    if time.time() < (last.get('retry_at') or 0):
        st['gate'] = last.get('msg', '실패 뒤 기다림')
        return
    if hs and last.get('hash') == hs:
        T.jdump({**last, 'sha': sha}, os.path.join(WORK, 'last.json'))
        st['gate'] = '화면 코드 그대로 — 검사 없음' + (f" · 지난번 {last.get('msg', '')}" if last.get('msg') else '')
        pr_start(me, st) if (last.get('ok_once') or T.jload(os.path.join(WORK, 'result.json'), {}).get('ok')) else None
        return
    if not shutil.which('node') or not npm():
        st['gate'] = 'node 없음 — Actions가 검사'
        return
    r = subprocess.run([PY, 'core/tools/claim.py', 'take', f'gate-home-{sha[:8]}', '--by', me, '--ttl', str(TTL_MIN)], cwd=HUB, capture_output=True,
                       timeout=180, creationflags=NOWIN, env=dict(os.environ, PYTHONUTF8='1'))
    T.jdump({'sha': sha, 'hash': hs, 'msg': f"{dt.datetime.now(T.KST):%H:%M} {sha[:8]} 시작", 'ok_once': last.get('ok_once')}, os.path.join(WORK, 'last.json'))
    if r.returncode:
        st['gate'] = '다른 PC가 검사 중'
        return
    T.jdump({'t': time.time(), 'sha': sha}, os.path.join(WORK, 'active.json'))
    subprocess.Popen([PY, os.path.abspath(__file__), 'run', me, sha], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': NOWIN | 0x200} if os.name == 'nt' else {'start_new_session': True}))
    st['gate'] = f'{sha[:8]} 화면 검사·배포 시작'


if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    if len(sys.argv) > 4 and sys.argv[1] == 'pr':
        run_pr(sys.argv[2], int(sys.argv[3]), sys.argv[4])
