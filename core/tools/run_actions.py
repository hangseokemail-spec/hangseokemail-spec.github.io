#!/usr/bin/env python3
"""깃허브 Actions가 멈췄을 때 같은 워크플로를 이 자리(클라우드 작업 환경·선생님 컴퓨터)에서 대신 돌린다 (주문 O-hq-5).

워크플로 yml을 그대로 읽어 run 단계를 차례로 돌린다. 결과 커밋·푸시는 yml 안의 커밋 단계가 그대로 한다
(그래서 Actions가 올리던 것과 같은 커밋 신원·메시지·경로가 된다).

  python3 core/tools/run_actions.py list                    # 아는 작업과 필요한 비밀값
  python3 core/tools/run_actions.py <작업> [옵션]            # 예: chart-daily, stock-data, top100/daily, freeze
    --schedule "35 21 * * 1-5"   예약 실행처럼(github.event.schedule). 없으면 손 실행(workflow_dispatch)
    --input 이름=값              workflow_dispatch 입력(여러 번)
    --force                      '이미 그날 결과가 있으면 건너뜀' 검사를 끈다
    --allow-missing              없는 비밀값이 있어도 돌린다(단계가 알아서 건너뛰는 워크플로용)
    --dry                        돌리지 않고 단계만 보여 준다
    --workdir DIR                저장소를 받을 곳(기본 /tmp/run_actions)

- 저장소는 매번 새로 얕게 받는다(그날 최신 main 위에서 돈다). 받을 때·푸시할 때 인증은 이 환경의 git 설정
  (클라우드 작업 환경은 프록시가, 선생님 컴퓨터는 git 로그인)을 쓴다.
- 비밀값은 같은 이름의 환경 변수에서 읽는다(secrets.FINVIZ_AUTH → $FINVIZ_AUTH). 값은 출력하지 않는다.
  secrets.GITHUB_TOKEN 은 $GITHUB_TOKEN 또는 $GH_TOKEN.
- uses 단계: actions/checkout(path·ref가 있으면 그 갈래를 그 자리에 받음)만 흉내 내고, setup-python·cache 등은 건너뜀.
- '그날 결과' 검사: 아래 DONE 표의 작업은 core/fresh/check.py(신선도 감시)가 그 앱을 ok로 보면 건너뜀.
- 끝에 JSON 한 줄(작업·결과·걸린 초·건너뛴 까닭)을 출력한다.
"""
import argparse, datetime as dt, json, os, re, shlex, shutil, subprocess, sys, tempfile, time

import yaml

OWNER = 'hangseokemail-spec'
REPOS = {  # 별칭 → 저장소 (core/orders/README.md '앱과 저장소')
    'hub': 'hangseokemail-spec.github.io',
    'seoks': 'seoks',
    'news-data': 'news-data',
    'seoks-ledger': 'seoks-ledger',
    'top100': 'top100',
}
# 작업 → (신선도 감시 id, 검사를 쓰는 예약 cron 목록 — None이면 모든 실행)
DONE = {
    'hub/chart-daily': ('picker', None),
    'hub/stock-data': ('stock', ['40 21 * * 1-5']),
    'top100/daily': ('top100_daily', None),
    'seoks/keys-work': ('wind', None),
}
# 없어도 워크플로가 알아서 넘어가는 비밀값
OPTIONAL = {
    'hub/chart-daily': {'ANTHROPIC_API_KEY'},
    'hub/chart-api': set(),
    'hub/core-fresh': {'GITHUB_TOKEN'},
    'news-data/collect': {'GEMINI_RESEARCH_KEY'},
    'seoks-ledger/freeze': {'SRC_TOKEN', 'FINVIZ_AUTH', 'FINVIZ_KEY'},  # 원천은 이 환경 git 인증으로, Finviz 단계만 실패
}
KST = dt.timezone(dt.timedelta(hours=9))
HUB_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def say(*a):
    print('[대신 실행]', *a, flush=True)


def sh(cmd, cwd=None, check=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} 실패: {r.stderr.strip()[-300:]}")
    return r.stdout.strip()


def clone(repo, dest, ref=None):
    if os.path.exists(dest):
        shutil.rmtree(dest)
    cmd = ['git', 'clone', '-q', '--depth', '20']
    if ref:
        cmd += ['-b', ref]
    sh(cmd + [f'https://github.com/{OWNER}/{repo}', dest])


def find_job(name):
    """'chart-daily' 또는 'hub/chart-daily' → (별칭, yml 이름)."""
    if '/' in name:
        a, f = name.split('/', 1)
        return a, f.removesuffix('.yml')
    name = name.removesuffix('.yml')
    if os.path.exists(os.path.join(HUB_DIR, '.github', 'workflows', name + '.yml')):
        return 'hub', name
    short = {'keys-work': 'seoks', 'freeze': 'seoks-ledger', 'daily': 'top100', 'quotes': 'top100',
             'close': 'news-data', 'collect': 'news-data', 'screen': 'news-data', 'research-gpt': 'news-data'}
    if name in short:
        return short[name], name
    sys.exit(f'작업을 모르겠어요: {name} — "저장소별칭/yml이름"으로 주세요(별칭: {", ".join(REPOS)})')


# ---------- ${{ }} 식 ----------
class Ctx:
    def __init__(self, a, repo, wf, args, env):
        self.a, self.repo, self.wf, self.args, self.env = a, repo, wf, args, env
        self.steps = {}
        self.status = 'success'
        on = wf.get(True, wf.get('on')) or {}
        self.inputs = {}
        if isinstance(on, dict):
            for k, v in ((on.get('workflow_dispatch') or {}).get('inputs') or {}).items():
                self.inputs[k] = '' if (v or {}).get('default') is None else str(v['default']).lower() if isinstance(v.get('default'), bool) else str(v['default'])
        for kv in args.input or []:
            k, _, v = kv.partition('=')
            self.inputs[k] = v
        self.sha = ''

    def get(self, name):
        p = name.split('.')
        if p[0] == 'secrets':
            k = p[1]
            if k == 'GITHUB_TOKEN':
                return os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN', '')
            return os.environ.get(k, '')
        if p[0] == 'inputs':
            return self.inputs.get(p[1], '')
        if p[0] == 'env':
            return self.env.get(p[1], '')
        if p[0] == 'vars':
            return os.environ.get(p[1], '')
        if p[0] == 'steps':
            s = self.steps.get(p[1], {})
            if len(p) >= 4 and p[2] == 'outputs':
                return s.get('outputs', {}).get(p[3], '')
            if len(p) >= 3 and p[2] in ('outcome', 'conclusion'):
                return s.get('outcome', '')
            return ''
        if p[0] == 'runner':
            return {'temp': tempfile.gettempdir(), 'os': 'Linux', 'arch': 'X64'}.get(p[1], '')
        if p[0] == 'job':
            return self.status if p[1:] == ['status'] else ''
        if p[0] == 'github':
            sched = self.args.schedule or ''
            m = {'event_name': 'schedule' if sched else 'workflow_dispatch', 'repository': f'{OWNER}/{self.repo}',
                 'repository_owner': OWNER, 'sha': self.sha, 'ref': 'refs/heads/main', 'ref_name': 'main',
                 'run_id': 'local', 'run_number': '0', 'actor': OWNER, 'workspace': self.env.get('GITHUB_WORKSPACE', ''),
                 'server_url': 'https://github.com', 'api_url': 'https://api.github.com', 'workflow': str(self.wf.get('name', ''))}
            if p[1:] == ['event', 'schedule']:
                return sched
            if p[1:3] == ['event', 'inputs'] and len(p) > 3:
                return self.inputs.get(p[3], '')
            if p[1] == 'event':
                return ''
            return m.get(p[1], '')
        return ''

    def ev(self, expr):
        e = expr.strip()
        lits = []

        def keep(m):
            lits.append(repr(m.group(0)[1:-1].replace("''", "'")))
            return f'__L{len(lits) - 1}__'
        e = re.sub(r"'(?:[^']|'')*'", keep, e)
        e = e.replace('&&', ' and ').replace('||', ' or ')
        e = re.sub(r'!(?!=)', ' not ', e)
        e = re.sub(r'\b(success|failure|always|cancelled)\(\)',
                   lambda m: {'success': f'({self.status!r}=="success")', 'failure': f'({self.status!r}=="failure")',
                              'always': 'True', 'cancelled': 'False'}[m.group(1)], e)
        e = re.sub(r'\b(contains|startsWith|endsWith|hashFiles|format|toJSON|fromJSON)\(', r'_f_\1(', e)
        e = re.sub(r'\b(true|false|null)\b', lambda m: {'true': 'True', 'false': 'False', 'null': "''"}[m.group(1)], e)
        e = re.sub(r'(?<![\w.])([A-Za-z_][\w-]*(?:\.[\w-]+)+)', lambda m: f'_g({m.group(1)!r})', e)
        e = re.sub(r'(?<![\w.\'"])(github|inputs|env|secrets|steps|runner|job|vars)\b(?!\')', lambda m: "''", e)
        for i, s in enumerate(lits):
            e = e.replace(f'__L{i}__', s)
        fns = {'_g': self.get, '_f_contains': lambda a, b: str(b).lower() in str(a).lower(),
               '_f_startsWith': lambda a, b: str(a).lower().startswith(str(b).lower()),
               '_f_endsWith': lambda a, b: str(a).lower().endswith(str(b).lower()),
               '_f_hashFiles': lambda *a: '', '_f_toJSON': lambda a: json.dumps(a),
               '_f_fromJSON': lambda a: json.loads(a) if a else '',
               '_f_format': lambda f, *a: re.sub(r'\{(\d+)\}', lambda m: str(a[int(m.group(1))]), f)}
        try:
            return eval(e, {'__builtins__': {}}, fns)  # noqa: S307 — 우리 저장소의 yml 식만
        except Exception as ex:  # noqa
            raise RuntimeError(f'식을 못 풀었어요: {expr!r} → {e!r} ({ex})')

    def sub(self, text):
        def rep(m):
            v = self.ev(m.group(1))
            return 'true' if v is True else 'false' if v is False else str(v)
        return re.sub(r'\$\{\{\s*(.*?)\s*\}\}', rep, str(text), flags=re.S)

    def cond(self, c):
        if c is None:
            return self.status == 'success'
        c = str(c).strip()
        m = re.fullmatch(r'\$\{\{\s*(.*?)\s*\}\}', c, flags=re.S)
        c = m.group(1) if m else c
        if not re.search(r'\b(success|failure|always|cancelled)\(\)', c):
            c = f'success() && ({c})'
        v = self.ev(c)
        return bool(v) and v not in ('false', '0')


def read_kv(path):
    out = {}
    if not os.path.exists(path):
        return out
    lines = open(path, encoding='utf-8', errors='replace').read().splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r'^([^=<]+)<<(.+)$', ln)
        if m:
            k, delim, val = m.group(1), m.group(2), []
            i += 1
            while i < len(lines) and lines[i] != delim:
                val.append(lines[i]); i += 1
            out[k] = '\n'.join(val)
        elif '=' in ln:
            k, _, v = ln.partition('=')
            out[k] = v
        i += 1
    return out


def fresh_ok(feed_id):
    """신선도 감시를 임시 자리에서 돌려 그 앱이 ok인지."""
    tmp = tempfile.mkdtemp(prefix='fresh_')
    for d in ('fresh', 'tools'):
        shutil.copytree(os.path.join(HUB_DIR, 'core', d), os.path.join(tmp, 'core', d))
    shutil.copy(os.path.join(HUB_DIR, 'projects.json'), tmp) if os.path.exists(os.path.join(HUB_DIR, 'projects.json')) else None
    r = subprocess.run([sys.executable, 'core/fresh/check.py'], cwd=tmp, capture_output=True, text=True, timeout=300)
    try:
        st = json.load(open(os.path.join(tmp, 'core', 'fresh', 'status.json')))
        it = next((x for x in st.get('items', []) if x.get('id') == feed_id), None)
        return (it or {}).get('state') == 'ok', it
    except Exception as e:  # noqa
        return False, {'msg': f'검사 실패 {e} {r.stderr[-200:]}'}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def secrets_of(text):
    return sorted(set(re.findall(r'secrets\.([A-Z0-9_]+)', text)))


def cmd_list():
    for a, r in REPOS.items():
        if a == 'hub':
            files = sorted(os.listdir(os.path.join(HUB_DIR, '.github', 'workflows')))
            get = lambda f: open(os.path.join(HUB_DIR, '.github', 'workflows', f), encoding='utf-8').read()  # noqa
        else:
            try:
                files = [x['name'] for x in json.loads(sh(['gh', 'api', f'repos/{OWNER}/{r}/contents/.github/workflows']))]
            except Exception:  # noqa
                print(f'{a}: 목록을 못 읽음'); continue
            get = lambda f, r=r: sh(['gh', 'api', f'repos/{OWNER}/{r}/contents/.github/workflows/{f}', '-H', 'Accept: application/vnd.github.raw'])  # noqa
        for f in files:
            if not f.endswith('.yml'):
                continue
            t = get(f)
            y = yaml.safe_load(t)
            on = y.get(True, y.get('on')) or {}
            crons = [c['cron'] for c in (on.get('schedule') or [])] if isinstance(on, dict) else []
            miss = [s for s in secrets_of(t) if not (os.environ.get(s) or (s == 'GITHUB_TOKEN' and os.environ.get('GH_TOKEN')))]
            print(f"{a}/{f[:-4]:<18} 예약 {', '.join(crons) or '-':<40} 비밀값 {', '.join(secrets_of(t)) or '-'}"
                  + (f"  ← 여기 없음: {', '.join(miss)}" if miss else ''))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('job')
    ap.add_argument('--schedule')
    ap.add_argument('--input', action='append')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--allow-missing', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--workdir', default=os.path.join(tempfile.gettempdir(), 'run_actions'))
    args = ap.parse_args()
    if args.job == 'list':
        return cmd_list()
    a, f = find_job(args.job)
    key = f'{a}/{f}'
    repo = REPOS[a]
    t0 = time.time()
    res = {'job': key, 'at': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M KST'), 'schedule': args.schedule or ''}

    def done(state, **kw):
        res.update(state=state, sec=round(time.time() - t0), **kw)
        print(json.dumps(res, ensure_ascii=False))
        sys.exit(0 if state in ('ok', 'skip', 'dry') else 1)

    if key in DONE and not args.force:
        fid, crons = DONE[key]
        if crons is None or (args.schedule or crons[0]) in crons:
            ok, it = fresh_ok(fid)
            if ok:
                done('skip', why=f"이미 그날 결과 있음({fid} {it.get('actual')})")
            say(f'신선도 {fid}: {(it or {}).get("state")} {(it or {}).get("actual")} — 돌립니다')

    root = os.path.join(args.workdir, repo)
    os.makedirs(args.workdir, exist_ok=True)
    say(f'{repo} 받는 중 → {root}')
    clone(repo, root)
    ypath = os.path.join(root, '.github', 'workflows', f + '.yml')
    if not os.path.exists(ypath):
        done('fail', why=f'{ypath} 없음')
    text = open(ypath, encoding='utf-8').read()
    wf = yaml.safe_load(text)
    need = secrets_of(text)
    miss = [s for s in need if not (os.environ.get(s) or (s == 'GITHUB_TOKEN' and os.environ.get('GH_TOKEN')))]
    hard = [s for s in miss if s not in OPTIONAL.get(key, set())]
    if hard and not args.allow_missing and not args.dry:
        done('blocked', why='비밀값 없음(같은 이름의 환경 변수로 넣어 주세요)', missing=hard)

    env0 = {k: str(v) for k, v in (wf.get('env') or {}).items()}
    ctx = Ctx(a, repo, wf, args, env0)
    ctx.sha = sh(['git', 'rev-parse', 'HEAD'], cwd=root)
    run_dir = tempfile.mkdtemp(prefix='ra_')
    base_env = dict(os.environ, CI='true', GITHUB_WORKSPACE=root, GITHUB_REPOSITORY=f'{OWNER}/{repo}',
                    GITHUB_REPOSITORY_OWNER=OWNER, GITHUB_SHA=ctx.sha, GITHUB_REF='refs/heads/main',
                    GITHUB_EVENT_NAME='schedule' if args.schedule else 'workflow_dispatch',
                    RUNNER_TEMP=run_dir, PIP_BREAK_SYSTEM_PACKAGES='1', PYTHONUNBUFFERED='1')
    if not base_env.get('GITHUB_TOKEN') and base_env.get('GH_TOKEN'):
        base_env['GITHUB_TOKEN'] = base_env['GH_TOKEN']
    steps_log = []
    for jname, job in (wf.get('jobs') or {}).items():
        jenv = dict(env0)
        jenv.update({k: ctx.sub(v) for k, v in (job.get('env') or {}).items()})
        ctx.env = jenv
        if job.get('if') is not None and not ctx.cond(job['if']):
            steps_log.append(f'{jname}: 작업 조건으로 건너뜀'); continue
        jdef = ((job.get('defaults') or {}).get('run') or {}).get('working-directory') or \
            ((wf.get('defaults') or {}).get('run') or {}).get('working-directory') or ''
        jlimit = int(job.get('timeout-minutes') or 360) * 60
        for i, st in enumerate(job.get('steps') or []):
            sid = st.get('id') or f'_{i}'
            label = st.get('name') or (st.get('uses') or (st.get('run') or '').strip().splitlines()[0])[:60]
            if not ctx.cond(st.get('if')):
                ctx.steps[sid] = {'outcome': 'skipped', 'outputs': {}}
                steps_log.append(f'- 건너뜀(조건) {label}'); continue
            senv = dict(jenv)
            senv.update({k: ctx.sub(v) for k, v in (st.get('env') or {}).items()})
            if 'uses' in st:
                u = st['uses']
                w = {k: ctx.sub(v) for k, v in (st.get('with') or {}).items()}
                if u.startswith('actions/checkout') and w.get('path'):
                    dest = os.path.join(root, w['path'])
                    r2 = (w.get('repository') or f'{OWNER}/{repo}').split('/')[-1]
                    if not args.dry:
                        clone(r2, dest, w.get('ref') or None)
                    steps_log.append(f'- 받음 {r2}@{w.get("ref") or "기본"} → {w["path"]}')
                else:
                    steps_log.append(f'- 건너뜀(uses) {u}')
                ctx.steps[sid] = {'outcome': 'success', 'outputs': {}}
                continue
            script = ctx.sub(st['run'])
            wd = os.path.join(root, ctx.sub(st.get('working-directory') or jdef or ''))
            shell = (st.get('shell') or 'bash').strip()
            if args.dry:
                steps_log.append(f'- (보기) {label}  [{wd.replace(root, ".") or "."}]')
                ctx.steps[sid] = {'outcome': 'success', 'outputs': {}}
                continue
            out_f, env_f, sum_f = (os.path.join(run_dir, f'{n}_{i}') for n in ('out', 'env', 'sum'))
            for p in (out_f, env_f, sum_f):
                open(p, 'w').close()
            sp = os.path.join(run_dir, f'step_{i}')
            open(sp, 'w', encoding='utf-8').write(script)
            cmd = ['python3', sp] if shell.startswith('python') else ['bash', '--noprofile', '--norc', '-eo', 'pipefail', sp]
            e = dict(base_env, **senv, GITHUB_OUTPUT=out_f, GITHUB_ENV=env_f, GITHUB_STEP_SUMMARY=sum_f)
            say(f'단계 {i}: {label}')
            s0 = time.time()
            try:
                rc = subprocess.run(cmd, cwd=wd, env=e, timeout=max(60, jlimit - (time.time() - t0))).returncode
            except subprocess.TimeoutExpired:
                rc = 124
            outs = read_kv(out_f)
            jenv.update(read_kv(env_f))
            ok = rc == 0
            if not ok and st.get('continue-on-error') in (True, 'true'):
                ctx.steps[sid] = {'outcome': 'failure', 'outputs': outs}
                steps_log.append(f'- 실패했지만 계속(rc {rc}) {label}')
                continue
            ctx.steps[sid] = {'outcome': 'success' if ok else 'failure', 'outputs': outs}
            steps_log.append(f"- {'ok' if ok else f'실패 rc {rc}'} {round(time.time() - s0)}초 {label}")
            if not ok:
                ctx.status = 'failure'
    for ln in steps_log:
        print(ln)
    if args.dry:
        done('dry', missing=miss)
    done('ok' if ctx.status == 'success' else 'fail', missing=miss)


if __name__ == '__main__':
    main()
