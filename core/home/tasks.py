#!/usr/bin/env python3
"""집 PC 2단계 — 일감 통로(core/agents/tasks/)의 GPT·제미나이 쪽을 집에서 먼저(core/home/README.md).

start(cfg, st, me): worker.py가 바퀴마다 부름 — 올라온 지 40초 안 된 (일감, 쪽)과 10분 넘게 밀린 것을 claim.py로 잡아 뒤에서 돌린다(동시 tasks_max건, 바퀴는 안 막음).
run <일감 파일>   : 뒤에서 도는 몫 — CLI를 부르고 run.py와 같은 모양(write_result)으로 결과를 써서 바로 푸시, 선점 지움.
올리기는 허브 사본(hub/ — launch.py가 30초마다 원격 그대로 되돌림)을 건드리지 않고 seoks-hq/push.git(빈 저장소)에서 커밋을 만들어 민다.
실패하면 err.json(tries 1)과 서버 깨우기(core/runner/kick/agent-tasks.txt)를 같이 올려 서버가 한 번 더 한다."""
import re, datetime as dt, glob, json, os, random, shutil, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.dirname(HUB)
WORK = os.path.join(BASE, 'tasks')
TDIR = 'core/agents/tasks'
KICK = 'core/runner/kick/agent-tasks.txt'
NOWIN = 0x08000000 if os.name == 'nt' else 0
MAX_RUN = 3
COOL_MIN = 60       # 한 회사가 집에서 실패하면 이만큼은 서버로 바로(로그인 풀림·한도)
ZERO = '0' * 40
KST = dt.timezone(dt.timedelta(hours=9))
ME = 'home-' + socket.gethostname().lower()
PY = sys.executable.replace('pythonw.exe', 'python.exe')


def R():
    sys.path[:0] = [os.path.join(HUB, 'core', 'agents', 'tasks'), os.path.join(HUB, 'core', 'tools'), HERE]
    import run
    return run


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def jdump(o, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ───────────── 잡기(worker.py가 바퀴마다) ─────────────
def active():
    n = []
    for p in glob.glob(os.path.join(WORK, 'active', '*.json')):
        a = jload(p, {})
        if time.time() - a.get('t', 0) > a.get('ttl_s', 3600):
            os.remove(p)        # 죽은 몫 — 선점도 ttl로 풀림
        else:
            n.append(a.get('key'))
    return n


def able(who):
    """이 PC에 그 회사 CLI가 깔려 있나 — 없으면 잡지 않고 다음 순위로(2순위 PC는 하나만 깔려 있을 수 있음)."""
    import cli
    return bool(cli.codex_exe() if who == 'gpt' else cli.agy_exe())


def start(cfg, st, me=ME):
    run = R()
    act = active()
    cool = jload(os.path.join(WORK, 'cool.json'), {})
    got = []
    items = [(run.req_age(r['id']), r, w) for r, w in run.todo() if run.home_ok(r, w)]
    lag = float(cfg.get('wait_s') or 0)     # 2순위 PC는 1순위가 잡을 틈을 준 뒤(서버는 HOME_WAIT_S 55초까지 기다림)
    pick = run.HOME_PICK_S + (8 if lag else 0)
    fresh = [x for x in items if lag <= x[0] <= pick]
    late = [x for x in reversed(items) if x[0] >= run.HOME_LATE_S + 6 * lag]     # 서버는 앞에서부터 하므로 뒤에서부터
    cap = int(cfg.get('tasks_max', MAX_RUN))
    for age, req, who in fresh + late:
        if len(act) >= (cap if age <= pick else max(1, cap - 1)):   # 밀린 것은 한 자리 남김 — 새 일감이 35초 안에 잡히게
            break
        rid, key = req['id'], run.home_key(req['id'], who)
        if key in act or run.home_claimed(req, who):
            continue
        if not able(who) or time.time() < cool.get(who, 0) or (who == 'gemini' and run.agy_gem_low()):
            continue
        ttl = int(req.get('timeout_min', 20)) + 12
        r = subprocess.run([PY, 'core/tools/claim.py', 'take', key, '--by', me, '--ttl', str(ttl)], cwd=HUB, capture_output=True, timeout=180, creationflags=NOWIN,
                           env=dict(os.environ, PYTHONUTF8='1'))
        if r.returncode != 0:
            continue
        job = os.path.join(WORK, 'job', f'{rid}.{who}.json')
        jdump({'req': req, 'who': who, 'key': key, 'me': me}, job)
        jdump({'key': key, 't': time.time(), 'ttl_s': ttl * 60}, os.path.join(WORK, 'active', f'{rid}.{who}.json'))
        # 표준 입출력을 넘기지 않아야 launch.py가 이 몫이 끝날 때까지 기다리지 않는다
        subprocess.Popen([PY, os.path.abspath(__file__), 'run', job], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True, env=dict(os.environ, PYTHONUTF8='1', AGENT_TASKS_BUDGET_S=str(ttl * 60 - 120)),
                         **({'creationflags': NOWIN | 0x200} if os.name == 'nt' else {'start_new_session': True}))
        act.append(key)
        got.append(f'{rid}.{who}')
    st['tasks'] = f'도는 중 {len(act)}' + (f' · 새로 잡음 {", ".join(got)}' if got else '')


# ───────────── CLI 부르기 ─────────────
def cli_env(run):
    """비밀 이름 환경 변수는 CLI에 넘기지 않는다(로그인은 각 CLI의 자기 파일·구독으로)."""
    return {k: v for k, v in os.environ.items() if not run.SECRET_ENV.search(k)}


def call(args, cwd, env, timeout, data=None):
    """(rc, 표준 출력, 표준 오류) — 지시문은 UTF-8 바이트로 표준 입력에. 시간이 넘으면 딸린 프로세스까지 끊는다."""
    p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=NOWIN)
    try:
        o, e = p.communicate(data.encode('utf-8') if data is not None else None, timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True, creationflags=NOWIN)
        p.kill()
        p.communicate()
        raise
    return p.returncode, o.decode('utf-8', 'replace'), e.decode('utf-8', 'replace')


_MASK = [(re.compile(r'(?i)(token|key|secret|password|authorization)(["\']?\s*[:=]\s*)\S+'), r'\1\2***'),
         (re.compile(r'https?://[^@\s/]+@'), 'https://***@'), (re.compile(r'\b(gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_\-]{8,}'), '***'),
         (re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'), '***@***')]


def tail(text, n=4):
    """끝 n줄 — 줄은 버리지 않고 민감한 부분만 가림(12/25: '@'가 든 줄을 통째로 버려 오류가 빈칸으로 남던 것)."""
    out = []
    for l in text.splitlines():
        if not l.strip():
            continue
        for pat, rep in _MASK:
            l = pat.sub(rep, l)
        out.append(l)
    return '\n'.join(out[-n:])[-300:]


def effort(model):
    """아스트라는 추론 강도 high로. 사용자 설정을 읽지 않고(--ignore-user-config) 불러 none으로 돌던 것(12/22 PC 실측: high가 받아들여짐, 83초 → 112초)."""
    return ['-c', 'model_reasoning_effort="high"'] if 'astra' in (model or '') else []


def codex_usage(out, had=None):
    """codex exec --json이 차례마다 적는 쓴 양을 더한다. in은 새로 읽은 것, cached는 저장분에서 읽은 것."""
    u = dict(had or {'calls': 0, 'in': 0, 'cached': 0, 'out': 0})
    u['calls'] += 1
    for ln in (out or '').splitlines():
        try:
            x = json.loads(ln)
        except ValueError:
            continue
        if isinstance(x, dict) and x.get('type') == 'turn.completed':
            g = x.get('usage') or {}
            hit = int(g.get('cached_input_tokens') or 0)
            u['in'] += max(0, int(g.get('input_tokens') or 0) - hit)
            u['cached'] += hit
            u['out'] += int(g.get('output_tokens') or 0)
    u['total_tokens'] = u['in'] + u['out']
    return u


def gpt(run, req, timeout):
    """계정 차례는 seoks_codex.py와 같다(12/31 18:42 석스님 "아스트라2는 한달만 쓰는 계정이라 일단 갸부터 써야해").
    부르기가 막히면(한도, 로그인, 계정 끝남) 그 자리에서 다음 계정으로. 답이 왔는데 꼴이 틀린 것은 계정 탓이 아니라 넘기지 않는다.
    Seoks Daily(daily-ask)와 CODEX_HOME을 정해 부른 곳은 스스로 계정을 고르므로 그대로 둔다."""
    SC = run.SC
    if os.environ.get('CODEX_HOME') or req.get('job') == 'daily-ask' or len(SC.accounts()) < 2:
        return gpt_one(run, req, timeout)
    end, st, bad = time.time() + timeout, SC.load_state(), []
    for name, home in SC.order(SC.accounts(), st):
        if bad and end - time.time() < 60:
            break
        r = gpt_one(run, req, end - time.time(), home)
        err = r.get('error')
        if not err:
            return dict(r, account=name, note=' / '.join([*bad, *([r['note']] if r.get('note') else [])]) or None)
        bad.append(f'계정 {name.upper()}: {err}')
        if SC.LIMIT_RE.search(err):
            st[name] = {'until': SC.rest_until(err).isoformat(timespec='minutes'), 'at': SC._now().isoformat(timespec='minutes'), 'why': '사용량 한도'}
            SC.save_state(st)
        elif not re.search(r'실패\(rc=(?!0\))', err):
            break
    return {'error': ' / '.join(bad)}


def gpt_one(run, req, timeout, home=None):
    """계정 하나로. run.py run_gpt와 같은 모델 차례(직접 지정 → 난이도 자동 → Codex 기본), 지시문만 표준 입력으로."""
    import cli
    exe = cli.codex_exe()
    if not exe:
        return {'error': 'codex.exe 없음'}
    extra = ''
    if req.get('files'):
        wdir, inl, skipped = run.claude_workspace(req, limit=run.GPT_INLINE)
        shutil.rmtree(wdir, ignore_errors=True)
        extra = ('[함께 준 파일 — 원본 그대로. 셸·저장소는 열 수 없으니 이 본문만 근거로]\n' + inl) if inl else ''
        if skipped:
            extra += '\n(빠진 파일: ' + ', '.join(skipped) + ')'
    prompt, want = run.full_prompt(req, extra), req.get('want', 'json')
    models = list(dict.fromkeys(([req['model']] if req.get('model') else []) + [run.SC.pick(run.gpt_task(req)), None]))
    end, notes, used = time.time() + timeout, [], None
    work = tempfile.mkdtemp(prefix='seoks-gpt-')
    last = os.path.join(work, 'last.txt')
    try:
        for i, m in enumerate(models):
            left = end - time.time()
            if left < 30:
                return {'error': ' / '.join(notes) + ' / 남은 시간 없음'}
            rc, o, e = call([exe, 'exec', *cli.CODEX_SAFE, *(['-m', m] if m else []), *effort(m), *(['--json'] if req.get('count') else []), '--output-last-message', last, '-'], work, {**cli_env(run), **({'CODEX_HOME': home} if home else {})}, left, prompt)
            if req.get('count'):
                used, o = codex_usage(o, used), ''
            txt = open(last, encoding='utf-8', errors='replace').read().strip() if os.path.exists(last) else ''
            if rc == 0 and not txt:
                txt = o.strip()
            if txt and (want != 'json' or run.jfrom(txt) is not None):
                base = {'model': 'codex' + (f':{m}' if m else ''), 'note': ' / '.join(notes) or None, **({'usage': used} if used else {})}
                return dict(base, data=run.jfrom(txt)) if want == 'json' else dict(base, text=txt)
            notes.append(f'모델 {m or "기본"} 실패(rc={rc}): ' + (tail(e) if rc else 'JSON 없음' if txt else '빈 답').replace('\n', ' ')[-160:])
            if run.SC.LIMIT_RE.search(tail(e, 8)):
                break       # 사용량 한도는 모델을 바꿔도 같음 → 서버(다른 계정·다른 회사)로
            if os.path.exists(last):
                os.remove(last)
        return {'error': ' / '.join(notes)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def gemini(run, req, timeout):
    """agy.exe -p — 짧으면 인자로 바로(네이티브 실행 파일이라 cmd 따옴표 문제 없음), 길면 작업 폴더 prompt.md로."""
    import cli
    exe = cli.agy_exe()
    if not exe:
        return {'error': 'agy.exe 없음'}
    no = cli.neon_blocked(cli.neon_windows())
    if no:      # 한도가 바닥이면 기다리지 않고 바로 다음 길로
        return {'error': no}
    prompt, want, model = run.full_prompt(req), req.get('want', 'json'), run.gemini_model(req)
    end, first = time.time() + timeout, ''
    work = tempfile.mkdtemp(prefix='seoks-agy-')
    try:
        for extra in ('', run.RULES_NO_SHELL):
            left = int(end - time.time())
            if left < 60:
                return {'error': (first or 'agy') + ' / 남은 시간 없음'}
            body = prompt + extra
            mk = lambda p: [exe, '-p', p, '--output-format', 'json', '--print-timeout', f'{max(60, left - 30)}s', '--sandbox', *(['--model', model] if model else [])]
            args = mk(body)
            if len(subprocess.list2cmdline(args)) > 28000:     # 윈도우 명령줄 한도 32,767자
                open(os.path.join(work, 'prompt.md'), 'w', encoding='utf-8').write(body)
                args = mk(cli.AGY_READ)
            rc, o, e = call(args, work, cli_env(run), left)
            j = run.jfrom(o)
            j = j if isinstance(j, dict) else {}
            txt = j.get('response') or j.get('result') or ''
            txt = txt if isinstance(txt, str) else json.dumps(txt, ensure_ascii=False)
            if rc == 0 and txt.strip() and str(j.get('status') or 'SUCCESS').upper() == 'SUCCESS' and not j.get('error'):
                base = {'model': f'agy:{j.get("model") or model}' if (j.get('model') or model) else 'agy', 'route': 'cli', 'usage': j.get('usage'),
                        'note': f'권한 거부 → 명령 없이 다시: {first[:120]}' if first else None}
                if want != 'json':
                    return dict(base, text=txt.strip())
                d = run.jfrom(txt)
                return dict(base, data=d) if d is not None else {'error': 'agy: JSON 없음'}
            quota = cli.why(o[-4000:] + e)
            if quota:
                return {'error': quota}
            err = f'agy rc={rc}: ' + (tail(str(j.get('error') or '')) or tail(e) or '빈 답').replace('\n', ' ')
            if first or not any(w in (o + e) for w in run.DENIED):
                return {'error': (first + ' / ' if first else '') + err}
            first = err
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ───────────── 올리기(작업 폴더 없이 커밋) ─────────────
def g(repo, *a, data=None, env=None, timeout=300):
    r = subprocess.run(['git', *a], cwd=repo, input=data, capture_output=True, timeout=timeout, creationflags=NOWIN,
                       env=dict(os.environ, **(env or {})), **({} if data is not None else {'stdin': subprocess.DEVNULL}))
    return r.returncode, r.stdout, r.stderr.decode('utf-8', 'replace')


def push_files(files, msg, drop=(), append=None, url=None, repo=None, branch='main', unless=None, tries=8):
    """원격 branch 끝에 커밋 하나를 얹어 민다. files {경로: bytes}, drop [지울 경로], append {경로: bytes}(파일 끝에 덧붙임).
    unless 경로가 원격에 이미 있으면 files·append는 빼고 drop만(서버가 먼저 끝낸 경우). 돌려줌: 'ok' | 'dup' | 오류 글."""
    repo = repo or os.path.join(BASE, 'push.git')
    if not os.path.isdir(repo):
        os.makedirs(repo, exist_ok=True)
        g(repo, 'init', '-q', '--bare')
    url = url or g(HUB, 'remote', 'get-url', 'origin')[1].decode().strip()
    g(repo, 'config', 'remote.origin.url', url)
    tag = f'{os.getpid()}-{random.randrange(10 ** 6)}'
    ref, idx, why = f'refs/seoks/{tag}', os.path.join(tempfile.gettempdir(), f'seoks-idx-{tag}'), ''
    env = {'GIT_INDEX_FILE': idx, 'GIT_TERMINAL_PROMPT': '0',
           **{f'GIT_{x}_{k}': v for x in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 'hangseokemail-spec'), ('EMAIL', 'hangseokemail-spec@users.noreply.github.com'))}}
    try:
        for i in range(tries):
            if i:
                time.sleep(random.uniform(0.5, 2.5) * min(i, 4))
            rc, _, why = g(repo, 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', f'+refs/heads/{branch}:{ref}', env=env)
            fresh = bool(rc) and branch != 'main' and "couldn't find remote ref" in why   # 처음 쓰는 기계 갈래(home-run 등) — 빈 나무에서 시작(작게)
            if rc and not fresh:
                continue
            rc = 0
            tip = None if fresh else g(repo, 'rev-parse', ref)[1].decode().strip()
            has = lambda p: bool(tip) and bool(g(repo, 'ls-tree', '-z', tip, '--', p)[1])
            dup = bool(unless) and has(unless)
            put = {} if dup else dict(files)
            for p, b in ({} if dup else append or {}).items():
                rc, old, why = g(repo, 'show', f'{tip}:{p}') if has(p) else (0, b'', '')
                if rc:
                    break
                put[p] = old + (b'' if not old or old.endswith(b'\n') else b'\n') + b
            if rc:
                continue
            lines = b''.join(b'0 ' + ZERO.encode() + b'\t' + p.encode() + b'\0' for p in drop)
            for p, b in put.items():
                rc, sha, why = g(repo, 'hash-object', '-w', '--stdin', data=b)
                lines += b'100644 ' + sha.strip() + b'\t' + p.encode() + b'\0'
            if g(repo, 'read-tree', *([tip] if tip else ['--empty']), env=env)[0] or g(repo, 'update-index', '-z', '--index-info', data=lines, env=env)[0]:
                why = '색인 실패'
                continue
            tree = g(repo, 'write-tree', '--missing-ok', env=env)[1].decode().strip()
            if tip and tree == g(repo, 'rev-parse', tip + '^{tree}')[1].decode().strip():
                return 'dup' if dup else 'ok'
            rc, c, why = g(repo, 'commit-tree', tree, *(['-p', tip] if tip else []), '-F', '-', data=msg.encode(), env=env)
            if rc:
                continue
            rc, _, why = g(repo, 'push', '-q', 'origin', f'{c.decode().strip()}:refs/heads/{branch}', env=env)
            if rc == 0:
                return 'dup' if dup else 'ok'
        return '올리기 실패: ' + tail(why)
    finally:
        g(repo, 'update-ref', '-d', ref)
        for p in (idx, idx + '.lock'):
            if os.path.exists(p):
                os.remove(p)


HR = 'home-run'     # 넘김 표시·선점·끝 표시만 담는 기계 갈래(12/25 — main 커밋 몰림을 없애려고). main과 나무를 나누지 않아 작음


def branch_files(prefixes, branch=HR, url=None, repo=None, timeout=40):
    """그 갈래 끝의 prefixes 아래 파일 {경로: bytes}. 못 받으면 None(갈래가 아직 없으면 {})."""
    repo = repo or os.path.join(BASE, 'push.git')
    if not os.path.isdir(repo):
        os.makedirs(repo, exist_ok=True)
        g(repo, 'init', '-q', '--bare')
    url = url or g(HUB, 'remote', 'get-url', 'origin')[1].decode().strip()
    g(repo, 'config', 'remote.origin.url', url)
    ref = f'refs/seoks/view-{branch}'
    rc, _, why = g(repo, 'fetch', '-q', '--depth', '1', 'origin', f'+refs/heads/{branch}:{ref}', timeout=timeout, env={'GIT_TERMINAL_PROMPT': '0'})
    if rc:
        return {} if "couldn't find remote ref" in why else None
    rc, o, _ = g(repo, 'ls-tree', '-r', '-z', ref, '--', *prefixes)
    ents = [(e.split(b'\t', 1)[1].decode(), e.split(b'\t', 1)[0].split()[2]) for e in o.split(b'\0') if b'\t' in e]
    if not ents:
        return {}
    rc, raw, _ = g(repo, 'cat-file', '--batch', data=b''.join(sha + b'\n' for _, sha in ents))   # 한 번에(윈도우에서 파일마다 git을 띄우면 느림)
    out, i = {}, 0
    for p, sha in ents:
        j = raw.index(b'\n', i)
        head = raw[i:j].split()
        if len(head) < 3:
            break
        n = int(head[2])
        out[p] = raw[j + 1:j + 1 + n]
        i = j + 1 + n + 1
    return out


# ───────────── 뒤에서 도는 몫 ─────────────
def run_one(job_path):
    job = jload(job_path)
    req, who, key = job['req'], job['who'], job['key']
    rid = req['id']
    run = R()
    real_err = run.err_path(rid, who)
    tmp = tempfile.mkdtemp(prefix='seoks-out-')
    act = os.path.join(WORK, 'active', f'{rid}.{who}.json')
    try:
        run.OUT = tmp
        if os.path.exists(real_err):
            shutil.copyfile(real_err, run.err_path(rid, who))
        t0 = run.now()
        tmo = int(req.get('timeout_min', 20)) * 60
        try:
            res = {'gpt': gpt, 'gemini': gemini}[who](run, req, tmo)
        except subprocess.TimeoutExpired:
            res = {'error': f'{tmo}초 넘음'}
        except Exception as e:  # noqa: BLE001
            res = {'error': f'{type(e).__name__}: {str(e)[:200]}'}
        res['where'] = job['me']
        msg = run.write_result(req, who, res, t0)
        files, append = {}, {}
        for f in os.listdir(tmp):
            b = open(os.path.join(tmp, f), 'rb').read().replace(b'\r\n', b'\n')
            (append if f == '_eval.jsonl' else files)[f'{TDIR}/out/{f}'] = b
        drop = [f'core/claims/{key}.json']
        if res.get('error'):     # 서버가 한 번 더 — 깨우기 파일을 바꿔야 실행기가 다시 본다(req는 그대로라 감시에 안 걸림)
            files[KICK] = (run.now().isoformat(timespec='seconds') + f' 집 PC에서 안 됨 → 서버: {rid}.{who}\n').encode()
            cool = jload(os.path.join(WORK, 'cool.json'), {})
            cool[who] = time.time() + COOL_MIN * 60
            jdump(cool, os.path.join(WORK, 'cool.json'))
        ok = push_files(files, f'일감 통로(집 PC): {msg} {run.now():%m/%d %H:%M}', drop=drop, append=append,
                        unless=f'{TDIR}/out/{os.path.basename(run.out_path(rid, who, req.get("want", "json")))}')
        with open(os.path.join(WORK, 'log.txt'), 'a', encoding='utf-8') as f:
            f.write(f'{run.now():%m-%d %H:%M:%S} {msg} · 올리기 {ok}\n')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for p in (act, job_path):
            if os.path.exists(p):
                os.remove(p)


if __name__ == '__main__':
    if sys.argv[1:2] == ['run']:
        run_one(sys.argv[2])
