#!/usr/bin/env python3
"""구독 창구(컴퓨터 쪽): 서버가 넘긴 질문을 이 컴퓨터에 로그인된 공식 CLI로 답한다. core/home/worker.py가 늘 떠 있게 한다.

  python core/desk/work.py loop            일꾼(창 없이 계속)
  python core/desk/work.py enroll          이 컴퓨터의 열쇠를 만들고 sha256만 찍는다(값은 seoks-hq/desk.key에만)
  python core/desk/work.py try claude      CLI 하나를 짧은 물음으로 시험
질문은 표준 입력이나 임시 폴더의 파일로만 넘기고(명령줄에 싣지 않음), 세 CLI 모두 글만 읽게 부른다.
클로드는 키 환경 변수를 빼고 불러 구독으로만 돈다. 대화 저장을 끄고, 임시 폴더는 바로 지우고, 질문과 답은 어디에도 찍지 않는다.
"""
import base64, datetime as dt, hashlib, json, os, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
BASE = os.environ.get('SEOKS_HQ') or os.path.dirname(HUB)
KEY = os.path.join(BASE, 'desk.key')
URL = os.environ.get('DESK_URL', 'https://radar.3-34-169-45.sslip.io/api/wealth/desk')
sys.path.insert(0, os.path.join(HUB, 'core', 'home'))
import cli  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NOWIN = 0x08000000 if os.name == 'nt' else 0
PORT = 18931           # 하나만 뜨게 하는 자리(밖에서 못 들어옴)
MAX = 5                # 한꺼번에 답하는 수
COOL = {}              # ai → 이 시각까지 쉼(한도, 로그인 풀림)
LIMIT = re.compile(r'(?i)limit|quota|429|exhausted|log ?in|auth|credential|로그인|한도')


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


# ───────────── 어느 AI를 부를 수 있나 ─────────────
def left(now=None):
    """{astra|neon|claude-a: 칸 목록}. 이 컴퓨터가 잰 것과 허브에 올라온 것 가운데 새 것."""
    ds = [d for d in (jl(os.path.join(BASE, 'ai_usage.json')), jl(os.path.join(HUB, 'core', 'ops', 'ai_usage_pc.json'))) if isinstance(d, dict) and d.get('ais')]
    d = max(ds, key=lambda x: str(x.get('at') or ''), default={})
    return {a.get('id'): a.get('windows') or [] for a in d.get('ais') or []}


def score(windows, now=None):
    """(부를 수 있나, 점수). 점수는 주간 남은 % ÷ 초기화까지 남은 날. 곧 새로 차는데 많이 남은 쪽이 크다."""
    now = now or dt.datetime.now(KST)
    s, ok = 1.0, True
    for w in windows:
        try:
            pct = float(w['left_pct'])
            end = dt.datetime.fromisoformat(w['reset']) if w.get('reset') else None
        except (KeyError, TypeError, ValueError):
            continue
        if 'Fable' in str(w.get('name')):
            continue
        if end and end <= now:      # 잰 뒤에 새로 찼음
            pct, end = 100.0, None
        if w.get('name') == '주간':
            s = pct / max(0.25, (end - now).total_seconds() / 86400 if end else 7)
        if pct < (2 if w.get('name') == '주간' else 5):
            ok = False
    return ok, round(s, 2)


def ais():
    exe = {'claude': cli.claude_exe(), 'astra': cli.codex_exe(), 'neon': cli.agy_exe()}
    L, out = left(), {}
    for a, k in (('claude', 'claude-a'), ('astra', 'astra'), ('neon', 'neon')):
        ok, s = score(L.get(k, []))
        out[a] = {'ok': bool(exe[a]) and ok and COOL.get(a, 0) < time.time(), 'score': s}
    return out


# ───────────── CLI 셋 ─────────────
def run(args, work, env, timeout, text=None):
    r = subprocess.run(args, cwd=work, input=(text or '').encode('utf-8'), capture_output=True, timeout=timeout, env=env, creationflags=NOWIN)
    return r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')


def newest(path, word, default):
    names = [n for n in (jl(os.path.join(HUB, 'core', 'ops', path), {}) or {}).get('names') or [] if re.search(word, n)]
    ver = lambda n: [int(x) for x in re.findall(r'\d+', n)]
    return max(names, key=ver, default=default)


def claude(j, work, env, tmo):
    model = ((jl(os.path.join(HUB, 'core', 'models', 'roles.json'), {}) or {}).get('tiers') or {}).get('judge', {}).get('model') or 'claude-opus-5-6'
    sysm, text = j['system'], j['prompt']
    if len(sysm) > 20000:
        sysm, text = '', sysm + '\n\n' + text
    base = [cli.claude_exe(), *cli.CLAUDE_SAFE, '--model', model, '--effort', 'medium', *(['--system-prompt', sysm] if sysm else [])]
    if j.get('images'):
        i = base.index('--output-format')
        base[i + 1:i + 2] = ['stream-json', '--input-format', 'stream-json', '--verbose']
        text = json.dumps({'type': 'user', 'message': {'role': 'user', 'content': [*j['images'], {'type': 'text', 'text': text}]}}, ensure_ascii=False) + '\n'
    rc, o, e = run(base, work, cli.claude_env(env), tmo, text)
    for ln in reversed([o] if not j.get('images') else o.splitlines()):
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if isinstance(d, dict) and 'result' in d:
            if d.get('is_error') or rc:
                raise RuntimeError('클로드 ' + str(d.get('result'))[:160])
            return d['result'], next(iter(d.get('modelUsage') or {}), model)
    raise RuntimeError(f'클로드 rc={rc} ' + (e or o)[-160:])


def astra(j, work, env, tmo):
    model, last = newest('codex_models.json', r'^gpt-[\d.]+-astra$', 'gpt-6.3-astra'), os.path.join(work, 'last.txt')
    img = []
    for n, im in enumerate(j.get('images') or []):
        p = os.path.join(work, f'{n}.' + str(im['source']['media_type']).split('/')[-1])
        with open(p, 'wb') as f:
            f.write(base64.b64decode(im['source']['data']))
        img += ['-i', p]
    rc, o, e = run([cli.codex_exe(), 'exec', *cli.CODEX_SAFE, '-c', 'tools.web_search=false', '-m', model, '-c', 'model_reasoning_effort="medium"', *img,
                    '--output-last-message', last, '-'], work, env, tmo, j['system'] + '\n\n' + j['prompt'])
    t = open(last, encoding='utf-8', errors='replace').read().strip() if os.path.exists(last) else ''
    if rc or not t:
        raise RuntimeError(f'아스트라 rc={rc} ' + e.strip()[-160:])
    return t, model


def forget(cid, work, env):
    """agy는 대화를 늘 저장한다. 방금 만든 대화만 지운다. clean은 brain/<번호>의 기록을 남겨서 그 폴더도 지운다(12/30 집 컴퓨터에서 확인)."""
    if not re.fullmatch(r'[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}', cid):
        return
    try:
        rc = run([cli.agy_exe(), 'conversations', 'clean', '--yes', cid], work, env, 30)[0]
    except (OSError, subprocess.SubprocessError):
        rc = -1
    base = os.path.join(os.path.expanduser('~'), '.gemini', 'antigravity-cli')
    shutil.rmtree(os.path.join(base, 'brain', cid), ignore_errors=True)
    if rc or os.path.exists(os.path.join(base, 'conversations', cid + '.db')) or os.path.exists(os.path.join(base, 'brain', cid)):
        print('네온 대화가 다 지워지지 않음', cid[:8], file=sys.stderr)


def neon(j, work, env, tmo):
    model = newest('agy_models.json', r'^gemini-[\d.]+-neon-high$', 'gemini-4-neon-high')
    with open(os.path.join(work, 'prompt.md'), 'w', encoding='utf-8') as f:
        f.write(j['system'] + '\n\n' + j['prompt'] + '\n\n웹 검색과 명령은 쓰지 않는다. 이 글에 있는 자료만 쓴다.')
    rc, o, e = run([cli.agy_exe(), '-p', cli.AGY_READ, '--output-format', 'json', '--print-timeout', f'{max(30, int(tmo) - 10)}s', '--sandbox', '--model', model], work, env, tmo)
    try:
        d = json.loads(o[o.index('{'):])
    except ValueError:
        d = {}
    t = d.get('response') or d.get('result') or ''
    forget(str(d.get('conversation_id') or ''), work, env)
    if rc or not isinstance(t, str) or not t.strip() or d.get('error'):
        raise RuntimeError(cli.why(o[-4000:] + e) or f'네온 rc={rc} ' + (str(d.get('error') or '') or e)[-160:])
    return t.strip(), d.get('model') or model


def answer(j):
    work = tempfile.mkdtemp(prefix='seoks-desk-')
    env = dict(os.environ, PYTHONUTF8='1')
    try:
        t, m = {'claude': claude, 'astra': astra, 'neon': neon}[j['ai']](j, work, env, j['timeout'])
        return {'ok': True, 'text': t, 'model': m}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'error': f"{j['timeout']}초 넘음"}
    except Exception as x:  # noqa: BLE001
        why = re.sub(r'[\w.+-]+@[\w-]+\.[\w.]+|sk-[\w-]{8,}', '***', str(x))[:200]
        if LIMIT.search(why):
            COOL[j['ai']] = time.time() + 900
        return {'ok': False, 'error': why}
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ───────────── 서버와 주고받기 ─────────────
def post(what, body, timeout=60):
    with open(KEY, encoding='utf-8') as f:
        tok = f.read().strip()
    r = urllib.request.Request(f'{URL}/{what}', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok, 'User-Agent': 'desk-worker'})
    with urllib.request.urlopen(r, timeout=timeout) as x:
        return json.loads(x.read().decode())


def one(j):
    r = {'id': j['id'], **answer(j)}
    for n in range(4):
        try:
            return post('done', r)
        except (OSError, ValueError):
            time.sleep(2 * (n + 1))


def alive():
    """일꾼이 이미 떠 있나."""
    s = socket.socket()
    try:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', PORT)) == 0
    finally:
        s.close()


def ready():
    return os.path.exists(KEY)


def loop(kind):
    lock = socket.socket()
    try:
        lock.bind(('127.0.0.1', PORT))
        lock.listen(8)
    except OSError:
        return
    threading.Thread(target=lambda: [lock.accept()[0].close() for _ in iter(int, 1)], daemon=True).start()
    code = [os.path.abspath(__file__), os.path.abspath(cli.__file__)]
    stamp = lambda: [os.path.getmtime(p) if os.path.exists(p) else 0 for p in code]
    first, act, bad, info, at = stamp(), [], 0, {}, 0
    while True:
        act = [t for t in act if t.is_alive()]
        if not act and (stamp() != first or os.path.exists(os.path.join(BASE, 'stop.txt')) or not ready()):
            return      # 새 코드가 왔거나 멈춤: worker.py가 다시 띄운다
        try:
            if time.time() - at > 45:
                info, at = ais(), time.time()
            for a in info:
                info[a]['ok'] = info[a]['ok'] and COOL.get(a, 0) < time.time()
            full = len(act) >= MAX
            j = post('take', {'ais': info, 'kind': kind, 'busy': full}).get('job')
            bad = 0
            if j:
                t = threading.Thread(target=one, args=(j,), daemon=True)
                t.start()
                act.append(t)
            elif full:
                time.sleep(5)
        except Exception as x:  # noqa: BLE001
            bad += 1
            with open(os.path.join(BASE, 'desk.log'), 'w', encoding='utf-8') as f:
                f.write(f'{dt.datetime.now(KST):%m-%d %H:%M:%S} {type(x).__name__} {str(x)[:120]}\n')
            time.sleep(min(60, 3 * bad))


def enroll():
    if not os.path.exists(KEY):
        fd = os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(secrets.token_urlsafe(48))
    with open(KEY, encoding='utf-8') as f:
        print(hashlib.sha256(f.read().strip().encode()).hexdigest())


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    a = sys.argv[1:]
    if a[:1] == ['loop']:
        loop(a[1] if len(a) > 1 else '컴퓨터')
    elif a[:1] == ['enroll']:
        enroll()
    elif a[:1] == ['try']:
        for n in a[1:]:
            t0 = time.time()
            r = answer({'id': 'try', 'ai': n, 'system': '한국어로 한 문장만 답한다.', 'prompt': '미국 단기채 ETF가 무엇인가?', 'timeout': 150})
            print(n, f'{time.time() - t0:.0f}초', json.dumps(r, ensure_ascii=False)[:400])
        print(json.dumps(ais(), ensure_ascii=False))
    else:
        print(__doc__)
