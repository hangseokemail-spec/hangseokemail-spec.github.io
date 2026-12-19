#!/usr/bin/env python3
"""집 PC 5단계 — seoks.app 배포 3순위(2026-12-20 석스님 "1순위 깃허브 액션 … 2,3순위는 이 PC나 AWS 서버 … 어디 하나 막히면 다른쪽이 뚫어주지").

start(cfg, st, me): worker.py가 바퀴마다 — 10분에 한 번 `core/tools/deploy_standby.py due --tier home --grace <deploy_grace_min>`.
  끝 코드 1(Actions·서버 둘 다 grace분 넘게 못 내보냄)이면 claim.py로 `deploy-home`을 잡고 뒤에서 `deploy.py run`.
run: 원천 10곳(deploy-site.yml '원천 저장소 받기'와 같은 목록)을 seoks-hq/deploysrc/에 최신으로 → deploy_cf.py(RUNNER_WHERE=home·DEPLOY_BY=home).
비밀값: seoks-hq/secrets.env의 CLOUDFLARE_API_TOKEN·CLOUDFLARE_ACCOUNT_ID가 있을 때만(없으면 조용히 '열쇠 없음' — status·diag에 표시).
  넣을 토큰은 Cloudflare Pages 편집만 되는 좁은 토큰(석스님 몫). 값은 어디에도 출력·기록하지 않는다.
KEEP_SECRET은 서버가 이미 Pages에 넣었으므로 SEOKS_ROOT/state/keep_secret.put을 미리 둬서 덮지 않는다(deploy_cf.py keep_secret).
서버 작업표의 deploy-site는 집이 대신 잡지 않는다(runjobs.py NEVER) — 이 길은 그와 따로 도는 바퀴다."""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tasks as T  # noqa: E402 — HUB·BASE·KST·PY·jload·jdump

HUB, BASE, KST, NOWIN, PY = T.HUB, T.BASE, T.KST, T.NOWIN, T.PY
WORK = os.path.join(BASE, 'deploy')
SRC = os.path.join(BASE, 'deploysrc')
OWNER, HUB_REPO = 'hangseokemail-spec', 'hangseokemail-spec.github.io'
KEYS = ('CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_ACCOUNT_ID')
# (저장소, 받을 폴더, 갈래 — None이면 기본 갈래). deploy-site.yml의 get 줄과 같게.
SOURCES = [('news', 'news', None), ('seoks', 'seoks', None), ('top100', 'top100', None), ('top100', 'top100-data', 'data'),
           ('guru13f', 'guru13f', None), ('nova', 'nova', None), ('bioinfo-manual', 'bioinfo-manual', None),
           ('ai-manual', 'ai-manual', None), ('gyeol', 'gyeol', None), ('omok', 'omok', None), (HUB_REPO, 'stock-kr', 'stock-kr')]
CHECK_S = 600          # due 살피기 간격(ls-remote 12번이라 가볍지만 30초마다는 과함)
TTL_MIN = 40           # 배포 한 번 상한(서버는 13~23분)


def now():
    return dt.datetime.now(KST)


def keys():
    """(CF 값 dict, 빠진 이름). 값은 돌려만 주고 출력하지 않는다."""
    have = {}
    try:
        for line in open(os.path.join(BASE, 'secrets.env'), encoding='utf-8-sig'):
            m = re.match(r'\s*(?:export\s+)?([A-Z][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$', line)
            if m and m[1] in KEYS:
                have[m[1]] = m[2].strip('"\'')
    except OSError:
        pass
    return {k: have[k] for k in KEYS if have.get(k)}, [k for k in KEYS if not have.get(k)]


def wrangler():
    """깔린 wrangler 경로(없으면 npm -g wrangler@4 한 번 시도). 윈도우는 wrangler.cmd."""
    w = shutil.which('wrangler')
    if w:
        return w
    npm = shutil.which('npm')
    mark = os.path.join(WORK, 'npm_tried')
    if npm and not (os.path.exists(mark) and time.time() - os.path.getmtime(mark) < 86400):
        os.makedirs(WORK, exist_ok=True)
        open(mark, 'w').close()
        subprocess.run([npm, 'i', '-g', '-s', 'wrangler@4'], capture_output=True, timeout=900, creationflags=NOWIN)
        return shutil.which('wrangler')
    return None


def due(grace, state=WORK):
    r = subprocess.run([PY, 'core/tools/deploy_standby.py', 'due', '--tier', 'home', '--grace', str(grace), '--state', state],
                       cwd=HUB, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600, creationflags=NOWIN,
                       env=dict(os.environ, PYTHONUTF8='1'))
    return r.returncode, (r.stdout or '').strip().splitlines()[-1:] or ['']


def start(cfg, st, me=T.ME):
    os.makedirs(WORK, exist_ok=True)
    a = T.jload(os.path.join(WORK, 'active.json'), {})
    if a and time.time() - a.get('t', 0) < TTL_MIN * 60:
        st['deploy'] = f"배포 도는 중({a.get('at', '')[11:16]}~)"
        return
    have, miss = keys()
    if miss:
        st['deploy'] = '열쇠 없음(' + ', '.join(miss) + ') — 3순위 대기만'
        return
    stamp = os.path.join(WORK, 'check.stamp')
    if os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < CHECK_S:
        st.setdefault('deploy', T.jload(os.path.join(WORK, 'last.json'), {}).get('msg', '3순위 대기'))
        return
    open(stamp, 'w').close()
    rc, line = due(cfg.get('deploy_grace_min', 45))
    msg = f'{now():%H:%M} {line[0][:120]}'
    T.jdump({'msg': msg}, os.path.join(WORK, 'last.json'))
    st['deploy'] = msg
    if rc != 1:
        return
    r = subprocess.run([PY, 'core/tools/claim.py', 'take', 'deploy-home', '--by', me, '--ttl', str(TTL_MIN)], cwd=HUB, capture_output=True,
                       timeout=180, creationflags=NOWIN, env=dict(os.environ, PYTHONUTF8='1'))
    if r.returncode:
        st['deploy'] = '다른 PC가 배포 중 — 건너뜀'
        return
    T.jdump({'t': time.time(), 'at': now().isoformat(timespec='seconds'), 'me': me}, os.path.join(WORK, 'active.json'))
    subprocess.Popen([PY, os.path.abspath(__file__), 'run', me], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1'),
                     **({'creationflags': NOWIN | 0x200} if os.name == 'nt' else {'start_new_session': True}))
    st['deploy'] = '3순위 배포 시작'


# ───────────── 뒤에서 도는 몫 ─────────────
def url(repo):
    u = T.g(HUB, 'remote', 'get-url', 'origin')[1].decode().strip()
    return u if repo == HUB_REPO else re.sub(re.escape(HUB_REPO) + r'(\.git)?$', repo + '.git', u)


def fetch(repo, name, branch):
    d = os.path.join(SRC, name)
    env = {'GIT_TERMINAL_PROMPT': '0'}
    if os.path.isdir(os.path.join(d, '.git')):
        for n in ('index.lock', 'shallow.lock', 'HEAD.lock'):
            if os.path.exists(os.path.join(d, '.git', n)):
                os.remove(os.path.join(d, '.git', n))
        if T.g(d, 'fetch', '-q', '--depth', '1', 'origin', branch or 'HEAD', env=env, timeout=900)[0] == 0 \
                and T.g(d, 'reset', '-q', '--hard', 'FETCH_HEAD', env=env)[0] == 0:
            T.g(d, 'clean', '-qfd', env=env)
            return True
        shutil.rmtree(d, ignore_errors=True)
    os.makedirs(SRC, exist_ok=True)
    a = ['clone', '-q', '-c', 'core.autocrlf=input', '-c', 'core.longpaths=true', '--depth', '1'] + (['-b', branch] if branch else []) + [url(repo), d]
    return T.g(SRC, *a, env=env, timeout=1800)[0] == 0


def beat(text, phase='doing'):
    try:
        import urllib.request
        body = json.dumps({'who': 'home', 'phase': phase, 'project': '집 PC 일꾼', 'text': text}).encode()
        urllib.request.urlopen(urllib.request.Request('https://seoks.app/api/workroom/beat', body, {'content-type': 'application/json'}), timeout=8).read()
    except Exception:  # noqa: BLE001
        pass


def run(me):
    t0, log = now(), os.path.join(WORK, 'deploy.log')
    res = {'at': t0.isoformat(timespec='seconds'), 'by': me}
    envf = None
    try:
        have, miss = keys()
        if miss:
            raise RuntimeError('열쇠 없음')
        bad = [n for r, n, b in SOURCES if not fetch(r, n, b)]
        if bad:   # 하나라도 빠지면 올리지 않는다 — 빠진 앱 주소가 통째로 사라지므로(Actions와 같음)
            raise RuntimeError('원천 못 받음: ' + ' '.join(bad))
        wr = wrangler()
        if not wr:
            raise RuntimeError('wrangler 없음(npm -g wrangler@4 실패)')
        root = os.path.join(WORK, 'seoks')
        os.makedirs(os.path.join(root, 'state'), exist_ok=True)
        open(os.path.join(root, 'state', 'keep_secret.put'), 'w').write('ok\n')
        fd, envf = tempfile.mkstemp(prefix='cf-', suffix='.env', dir=WORK)
        with os.fdopen(fd, 'w') as f:
            f.write(''.join(f'{k}={v}\n' for k, v in have.items()))
        env = dict(os.environ, PYTHONUTF8='1', SEOKS_ROOT=root, RUNNER_WHERE='home', DEPLOY_BY='home')
        env['PATH'] = os.pathsep.join([os.path.dirname(wr), env.get('PATH', '')])
        if os.path.exists(os.path.join(HUB, 'deploy-stamp.json')):   # Actions 전용 — 집은 받은 사본에서 꼬리표를 읽게
            os.remove(os.path.join(HUB, 'deploy-stamp.json'))
        r = subprocess.run([PY, 'core/tools/deploy_cf.py', '--hub', HUB, '--src', SRC, '--env', envf], cwd=HUB, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=TTL_MIN * 60, creationflags=NOWIN, env=env)
        out = (r.stdout or '') + (r.stderr or '')
        open(log, 'w', encoding='utf-8').write(out[-20000:])
        if r.returncode or '빠진 저장소 없음' not in out:
            raise RuntimeError(f'deploy_cf 실패 rc={r.returncode}: ' + T.tail(out))
        res.update(ok=True, sec=int((now() - t0).total_seconds()))
        beat(f'배포 3순위로 seoks.app 내보냄({res["sec"]}초)', 'done')
    except Exception as e:  # noqa: BLE001
        res.update(ok=False, why=f'{type(e).__name__}: {str(e)[:300]}')
        beat('배포 3순위 실패 — ' + res['why'][:80], 'wait')
    finally:
        if envf and os.path.exists(envf):
            os.remove(envf)
        T.jdump(res, os.path.join(WORK, 'result.json'))
        T.jdump({'msg': f"{now():%H:%M} " + ('배포함' if res.get('ok') else '실패 ' + res.get('why', '')[:100])}, os.path.join(WORK, 'last.json'))
        subprocess.run([PY, 'core/tools/claim.py', 'release', 'deploy-home', '--by', me], cwd=HUB, capture_output=True, timeout=180,
                       creationflags=NOWIN, env=dict(os.environ, PYTHONUTF8='1'))
        try:
            os.remove(os.path.join(WORK, 'active.json'))
        except OSError:
            pass


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'run':
        run(sys.argv[2])
