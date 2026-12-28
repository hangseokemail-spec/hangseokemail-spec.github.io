#!/usr/bin/env python3
"""집 PC 3단계 시험 — 서버 tick(진짜 runner.py)과 집 일꾼(runjobs.py)을 가짜 허브로 맞물려 돌린다. python3 core/home/test_runjobs.py → '통과 N' (네트워크 안 씀)"""
import argparse, datetime as dt, json, os, shutil, subprocess, sys, tempfile, time

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
import runner as R  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1
    print('  ✓', w)


def sh(*a, cwd=None, env=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, env=env)
    if r.returncode:
        raise SystemExit(f'{a}: {r.stderr[-500:]}{r.stdout[-300:]}')
    return r.stdout.strip()


def main():
    T = tempfile.mkdtemp(prefix='seoks-runjobs-')
    for k in ('AUTHOR', 'COMMITTER'):
        os.environ[f'GIT_{k}_NAME'], os.environ[f'GIT_{k}_EMAIL'] = 't', 't@t'
    origin, seed = os.path.join(T, 'origin', R.HUB_REPO + '.git'), os.path.join(T, 'seed')
    sh('git', 'init', '-q', '--bare', '-b', 'main', origin)
    sh('git', '-C', origin, 'config', 'uploadpack.allowFilter', 'true')
    for d in ('core/tools', 'core/home'):
        shutil.copytree(os.path.join(HUB, d), os.path.join(seed, d), ignore=shutil.ignore_patterns('__pycache__', 'probe_out', 'run', 'alive', 'plan.json'))
    for d in ('core/claims', 'core/runner', 'data', 'core/home/run'):
        os.makedirs(os.path.join(seed, d), exist_ok=True)
        open(os.path.join(seed, d, '.keep'), 'w').close()
    open(os.path.join(seed, 'core/home/requirements.txt'), 'w').write('# 없음\n')
    now = R.dt.datetime.now(R.KST)
    cfg = {'runner': True, 'on_hours': {'weekday': [['00:00', '23:59']], 'weekend': [['00:00', '23:59']]}}
    J = lambda n, cmd, **k: dict({'name': n, 'lane': 'main', 'mem_mb': 10, 'cron': ['* * * * *'], 'home_first': True, 'cmd': cmd, 'commit': {'paths': ['data'], 'message': f'{n} {{kst_date}}'}}, **k)
    table = {'lanes': ['main'], 'server': {}, 'jobs': [
        J('good', ['test -d "$RUNNER_TMP"', 'cd data && python3 -c "import os;open(\'good.txt\',\'w\').write(os.environ.get(\'RUNNER_WHERE\',\'server\')+os.environ.get(\'MY_KEY\',\'\'))"'], env_opt=['MY_KEY']),
        J('bad', ['if [ "$RUNNER_WHERE" = home ]; then echo 윈도우라 안 됨; exit 3; fi; echo server > data/bad.txt']),
        J('nokey', ['echo x > data/nokey.txt'], env=['NEED_ME']),
        J('skip', ['echo x > data/skip.txt'], skip_if='true'),
        {'name': 'after', 'lane': 'main', 'mem_mb': 10, 'after': ['good:changed'], 'cmd': [f'echo 1 > {T}/after']}]}
    json.dump(table, open(os.path.join(seed, 'core/runner/jobs.json'), 'w'))
    json.dump(cfg, open(os.path.join(seed, 'core/home/config.json'), 'w'))
    sh('git', 'init', '-q', '-b', 'main', cwd=seed)
    sh('git', 'add', '-A', cwd=seed)
    sh('git', 'commit', '-qm', '처음', cwd=seed)
    sh('git', 'push', '-q', 'file://' + origin, 'main', cwd=seed)
    root, hq = os.path.join(T, 'srv'), os.path.join(T, 'seoks-hq')
    os.makedirs(os.path.join(root, 'state'))
    os.makedirs(hq)
    open(os.path.join(hq, 'secrets.env'), 'w').write('MY_KEY="k1"\nOTHER=zzz\n')
    sh('git', 'clone', '-q', '--depth', '1', 'file://' + origin, os.path.join(root, 'hub'))
    sh('git', 'clone', '-q', '--depth', '50', 'file://' + origin, os.path.join(hq, 'hub'))
    R.repo_url = lambda repo: 'file://' + os.path.join(T, 'origin', repo + '.git')
    open(os.path.join(T, 'sec'), 'w').write('NEED_ME=1\n')
    R.A = argparse.Namespace(root=root, jobs=os.path.join(seed, 'core/runner/jobs.json'), now=None, no_pull=False, no_push=False, secrets=os.path.join(T, 'sec'), branch=None, wait=False)
    stp = os.path.join(root, 'state', 'state-main.json')
    R.jdump({'init': '2026-01-01', 'jobs': {n: {'last_slot': '2026-01-01', 'init': '2026-01-01'} for n in ('good', 'bad', 'nokey', 'skip', 'after')}}, stp)
    S = lambda: json.load(open(stp))['jobs']

    def tick(at=0):
        R.A.now = (now + dt.timedelta(seconds=at)).isoformat()
        if os.path.exists(os.path.join(root, 'state', 'control.stamp')):
            os.remove(os.path.join(root, 'state', 'control.stamp'))
        R.tick('all')

    def home():
        h = os.path.join(hq, 'hub')
        sh('git', 'fetch', '-q', '--depth', '50', 'origin', 'main', cwd=h)
        sh('git', 'reset', '-q', '--hard', 'origin/main', cwd=h)
        o = sh(sys.executable, '-c', "import sys; sys.path.insert(0,'core/home'); import runjobs; st={}; runjobs.start({'devices': {'home-test': {'rank': 1}}, 'runner_slots': 1}, st, 'home-test'); print(st['runner'])", cwd=h)
        for _ in range(100):
            ad = os.path.join(hq, 'runner', 'active')
            if not (os.path.isdir(ad) and os.listdir(ad)):
                break
            time.sleep(0.2)
        return o
    show = lambda p: subprocess.run(['git', '--git-dir', origin, 'show', 'main:' + p], capture_output=True, text=True).stdout
    names = lambda: sh('git', '--git-dir', origin, 'ls-tree', '-r', '--name-only', 'main').splitlines()
    # 12/25부터 넘김 표시·선점·끝 표시는 main이 아니라 기계 갈래 home-run에
    hrnames = lambda: subprocess.run(['git', '--git-dir', origin, 'ls-tree', '-r', '--name-only', 'home-run'], capture_output=True, text=True).stdout.splitlines()
    hrshow = lambda p: subprocess.run(['git', '--git-dir', origin, 'show', 'home-run:' + p], capture_output=True, text=True).stdout

    t = time.time()
    tick()
    run = [x for x in hrnames() if x.startswith('core/home/run/') and x.endswith('.json')]
    ok(not [x for x in names() if x.startswith('core/home/run/') and x.endswith('.json')], 'main에는 표시를 안 올림')
    ok(len(run) == 4 and time.time() - t < 30 and all('home_run' in S()[n] for n in ('good', 'bad', 'nokey', 'skip')), '창 안: 표시 넷 올리고 바로 다음으로(기다리며 자리를 안 쥠)')
    out = [home() for _ in range(4)]
    ok(sum('새로 잡음' in o for o in out) == 3 and any('nokey: 이 PC에 없는 비밀값 NEED_ME' in o for o in out), '키 없는 작업은 안 잡음: ' + ' / '.join(out))
    ok(show('data/good.txt') == 'homek1', '집에서 돌고 커밋 — env에 적힌 키만')
    mk = lambda n: json.loads(hrshow(next(x for x in run if f'/{n}-' in x)))
    ok(mk('good')['where'] == 'home-test' and mk('good')['pushed'] and mk('skip')['status'] == 'skip' and not show('data/skip.txt'), '표시에 done·where, skip_if도 지킴')
    ok('끝 코드 3' in mk('bad')['home_failed'] and not [x for x in hrnames() if x.startswith('core/claims/runner')], '실패는 home_failed, 선점은 지움')
    tick(60)
    ok(S()['good']['last_status'] == 'ok' and S()['good']['last_pushed'] == mk('good')['done'], '집 결과를 서버 기록으로')
    ok(os.path.exists(os.path.join(T, 'after')), '뒤잇기(after:changed)도 이어짐')
    ok(show('data/bad.txt').strip() == 'server', '집에서 안 되면 서버가 다음 바퀴에')
    ok(not show('data/nokey.txt'), '답이 없으면 100초까지는 기다림')
    tick(130)
    ok(show('data/nokey.txt').strip() == 'x', '100초 지나면 서버가 그대로')
    log = [json.loads(l) for f in os.listdir(os.path.join(root, 'state', 'log')) for l in open(os.path.join(root, 'state', 'log', f))]
    ok(any(r['job'] == 'good' and r.get('seat') == 'home-test' for r in log), '실행 기록에 집 표시')

    # 창 밖이면 묻지 않고 바로
    cfg['on_hours'] = {'weekday': [], 'weekend': []}
    json.dump(cfg, open(os.path.join(root, 'hub', 'core/home/config.json'), 'w'))
    R.A.no_pull, n0 = True, len([x for x in hrnames() if 'home/run' in x])
    st = json.load(open(stp))
    for n in ('good', 'bad', 'nokey', 'skip'):
        st['jobs'][n] = {'last_slot': '2026-01-01', 'init': '2026-01-01'}
    R.jdump(st, stp)
    R.A.now = (now + dt.timedelta(seconds=300)).isoformat()
    R.tick('all')
    ok(len([x for x in hrnames() if 'home/run' in x]) == n0 and 'home_run' not in S()['good'] and show('data/good.txt') == 'server', '창 밖이면 서버가 바로')
    shutil.rmtree(T, ignore_errors=True)
    print('통과', N)


if __name__ == '__main__':
    main()
