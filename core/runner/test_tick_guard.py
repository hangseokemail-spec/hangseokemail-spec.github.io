#!/usr/bin/env python3
"""실행기 멈춤 막기 시험(12/19) — 가짜 저장소·가짜 작업표로 tick을 실제로 돌린다. python3 core/runner/test_tick_guard.py → '통과 N' (네트워크 안 씀)"""
import argparse, datetime as dt, fcntl, json, os, shutil, subprocess, sys, tempfile, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R  # noqa: E402

N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1
    print('  ✓', w)


def sh(*a, cwd=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{a}: {r.stderr[-400:]}')
    return r.stdout.strip()


def main():
    T = tempfile.mkdtemp(prefix='seoks-tick-')
    for k in ('AUTHOR', 'COMMITTER'):
        os.environ[f'GIT_{k}_NAME'], os.environ[f'GIT_{k}_EMAIL'] = 't', 't@t'
    origin = lambda repo: os.path.join(T, 'origin', repo + '.git')
    seeds = {}
    for repo in (R.HUB_REPO, 'news'):
        sh('git', 'init', '-q', '--bare', '-b', 'main', origin(repo))
        s = seeds[repo] = os.path.join(T, 'seed', repo)
        os.makedirs(os.path.join(s, 'site'))
        sh('git', 'init', '-q', '-b', 'main', cwd=s)
        sh('git', 'remote', 'add', 'origin', 'file://' + origin(repo), cwd=s)

    def push(repo, path, body):
        p = os.path.join(seeds[repo], path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w').write(body)
        sh('git', 'add', '-A', cwd=seeds[repo])
        sh('git', 'commit', '-qm', path, cwd=seeds[repo])
        sh('git', 'push', '-q', 'origin', 'main', cwd=seeds[repo])
    push(R.HUB_REPO, 'site/a.txt', '1')
    push('news', 'site/n.txt', '1')
    root = os.path.join(T, 'srv')
    os.makedirs(os.path.join(root, 'state'))
    sh('git', 'clone', '-q', '--depth', '1', 'file://' + origin(R.HUB_REPO), os.path.join(root, 'hub'))
    R.repo_url = lambda repo: 'file://' + origin(repo)
    jp = os.path.join(T, 'jobs.json')
    mark = os.path.join(T, 'ran')
    os.makedirs(mark)
    ran = lambda n: len(open(os.path.join(mark, n)).read()) if os.path.exists(os.path.join(mark, n)) else 0
    J = lambda n, **k: dict({'name': n, 'lane': 'main', 'mem_mb': 10, 'cmd': [f'printf x >> {mark}/{n}']}, **k)
    server = {'light_mb': 100, 'heavy_mb': 200, 'morning': {'from': '06:00', 'to': '08:45', 'order': []},
              'heavy_guard': {'windows': [{'days': '2-6', 'from': '04:20', 'to': '08:45'}], 'max_min': 0.05, 'defer_to': '21:00'}}

    def table(*jobs, **srv):
        json.dump({'lanes': ['main'], 'server': dict(server, **srv), 'jobs': list(jobs)}, open(jp, 'w'))
    R.A = argparse.Namespace(root=root, jobs=jp, now=None, no_pull=False, no_push=False, secrets='/dev/null', branch=None, wait=False)
    stale = lambda: os.path.exists(os.path.join(root, 'state', 'control.stamp')) and os.remove(os.path.join(root, 'state', 'control.stamp'))

    def tick(lane='all'):
        stale()
        t = time.time()
        R.tick(lane)
        return time.time() - t
    dep = J('deploy-site', mem_mb=200, watch=[{'paths': ['site/**']}, {'repo': 'news'}], own_clone='deploy', checkouts=[{'repo': 'news', 'link': '{tmp}/news'}],
            cmd=[f'cp site/a.txt {mark}/seen; printf x >> {mark}/deploy-site'], light_if={'big_busy_min': 20, 'stale_min': 60, 'free_mb': 1})

    # ① 감시로 배포 — 다른 작업이 허브 저장소 잠금을 쥐고 있어도
    table(dep)
    tick()
    ok(ran('deploy-site') == 0, '처음 본 것은 기록만')
    push(R.HUB_REPO, 'site/a.txt', '2')
    hold = R.Lock(f'repo-{R.HUB_REPO}@main')
    ok(hold.ok, '긴 작업 흉내: 허브 저장소 잠금 쥠')
    tick()
    ok(ran('deploy-site') == 1 and open(os.path.join(mark, 'seen')).read() == '2', '허브 잠금이 잡혀 있어도 배포가 최신으로 돎')
    push('news', 'site/n.txt', '2')
    tick()
    ok(ran('deploy-site') == 2, '다른 저장소 감시도 그대로')
    tick()
    ok(ran('deploy-site') == 2, '바뀐 게 없으면 안 돎')
    hold.release()

    # ② 큰 자리가 막히면 작은 자리에서 — 메모리가 모자라면 기다림
    push(R.HUB_REPO, 'site/a.txt', '3')
    tick('light')
    ok(ran('deploy-site') == 2, '큰 자리가 멀쩡하면 작은 자리는 배포를 안 함')
    sp = os.path.join(root, 'state', 'sched.json')
    sc = json.load(open(sp))
    sc['last_tick'] = (R.now_kst() - dt.timedelta(minutes=25)).isoformat()
    json.dump(sc, open(sp, 'w'))
    tick('light')
    ok(ran('deploy-site') == 2, '큰 자리가 비어 있으면 오래됐어도 큰 자리 몫')
    big = R.Lock('server')
    free, R.mem_free_mb = R.mem_free_mb, lambda: 0
    tick('light')
    ok(ran('deploy-site') == 2, '메모리가 모자라면 기다림')
    R.mem_free_mb = free
    tick('light')
    ok(ran('deploy-site') == 3 and R.passing() is None, '큰 자리가 25분 막히면 작은 자리에서 배포')
    # 1/2 둘째 작은 자리: light_if.second를 켠 짧은 작업만, 첫째 자리의 기록은 건드리지 않음
    lc = {'big_busy_min': 5, 'stale_min': 30, 'free_mb': 1}
    table(J('long1', mem_mb=300, cron=['* * * * *'], light_if=lc), J('short1', mem_mb=190, cron=['* * * * *'], light_if=dict(lc, second=True)))
    R.jdump({'init': '2026-01-01', 'jobs': {n: {'last_slot': '2026-01-01'} for n in ('long1', 'short1')}}, os.path.join(root, 'state', 'state-main.json'))
    lp, sv0 = os.path.join(root, 'state', 'light_pass.json'), dict(R.SERVER)
    R.SERVER.update(light_slots=2, light2_min_free_mb=1)
    R.jdump({'job': 'first-seat'}, lp)
    first = R.Lock('light')
    load0 = R.load_jobs
    def load2(*a, **k):
        x = load0(*a, **k)
        R.SERVER.update(light_slots=2, light2_min_free_mb=1)
        return x
    R.load_jobs = load2
    tick('light2')
    R.load_jobs = load0
    ok(ran('short1') == 1 and ran('long1') == 0, '둘째 자리는 second를 켠 짧은 작업만')
    ok(R.jload(lp) == {'job': 'first-seat'}, '첫째 자리의 기록은 그대로')
    first.release()
    R.SERVER.clear(); R.SERVER.update(sv0)
    big.release()
    R.jdump({'job': 'deploy-site'}, os.path.join(root, 'state', 'light_pass.json'))
    lk = R.Lock('job-deploy-site')
    table(J('heavy1', mem_mb=300, cron=['* * * * *']), J('small', cron=['* * * * *']))
    R.jdump({'init': '2026-01-01', 'jobs': {n: {'last_slot': '2026-01-01'} for n in ('heavy1', 'small')}}, os.path.join(root, 'state', 'state-main.json'))
    tick()
    ok(ran('heavy1') == 0 and ran('small') == 1, '작은 자리에서 배포가 도는 동안 무거운 작업은 안 겹침')
    lk.release()
    tick()
    ok(ran('heavy1') == 1, '배포가 끝나면 돎')

    # 감시 칸마다 간격 — 자료만 바뀌면 길게, 화면이 섞이면 짧게
    w = {'repo': R.HUB_REPO, 'min_gap_min': 5, 'watch': [{'paths': ['a/**']}, {'paths': ['d/**'], 'gap_min': 30}]}
    k = [f'{R.HUB_REPO}@main:{x}/**' for x in 'ad']
    g = lambda *c: R.pending_gap(w, {'why': 'watch', 'changed': list(c)})
    ok((g(k[0]), g(k[1]), g(*k), R.pending_gap(w, {'why': 'cron'})) == (5, 30, 5, 5), '감시 칸마다 간격')
    d = json.load(open(os.path.join(R.HERE, 'jobs.json'), encoding='utf-8'))
    dj = next(j for j in d['jobs'] if j['name'] == 'deploy-site')
    if dj.get('watch'):   # 배포가 깨우기(deploy-kick)로 바뀌어 감시 칸이 없으면 건너뜀
        hit = lambda p: [i for i, x in enumerate(dj['watch']) if x.get('repo') == R.HUB_REPO and x.get('branch', 'main') == 'main'
                         and any(R.fnmatch.fnmatch(p, y) or p.startswith(y.rstrip('/') + '/') for y in x['paths']) and not any(R.fnmatch.fnmatch(p, y) for y in x.get('exclude', []))]
        ok(0 in hit('index.html') and 0 in hit('brief/app.js') and 0 in hit('core/tools/deploy_cf.py') and 0 in hit('core/wealth/ports/track.json') and 0 in hit('radar/v3/index.html'), '화면·배포 도구는 바로')
        ok(hit('core/data/prices/x.json') == [1] and hit('stock/data/kr/a.json') == [1] and hit('radar/briefs.json') == [1], '자료는 30분 칸')
        ok(not any(hit(p) for p in ('core/claims/x.json', 'core/signal/hq/inbox/a.md', 'core/b/inbox/a.md', 'core/agents/tasks/out/a.md', 'chart/data/live.json', 'core/home/x.txt')), '안쪽 폴더는 배포를 안 부름')

    # 다른 자리가 더 새로 적은 감시 기록을 옛 원격 값으로 되돌리지 않음
    js = {'watch': {f'{R.HUB_REPO}@main:**': {'head': 'new', 'sig': 'new', 't': time.time()}}}
    w2 = {'name': 'w2', 'watch': [{'paths': ['**']}]}
    ok(R.watch_check('main', w2, js, {'_t': time.time() - 30, f'{R.HUB_REPO}@main': 'old'}) == [] and js['watch'][f'{R.HUB_REPO}@main:**']['head'] == 'new', '옛 원격 값으로 되돌리지 않음')

    # ③ 멈춘 작업 하나가 상태 잠금을 붙들지 않음
    reset = lambda *ns: R.jdump({'init': '2026-01-01', 'jobs': {n: {'last_slot': '2026-01-01', 'watch': {'k': 1}} for n in ns}}, os.path.join(root, 'state', 'state-main.json'))
    due, R.EVAL_HARD = R.due, 1

    def stuck(lane, job, js, *a, **k):
        if job['name'] == 'stuck':
            js['watch'] = 'half'
            subprocess.run(['sleep', '30'])
        return due(lane, job, js, *a, **k)
    R.due = stuck
    table(J('stuck', cron=['* * * * *']), J('after1', cron=['* * * * *']))
    reset('stuck', 'after1')
    t = tick()
    st = json.load(open(os.path.join(root, 'state', 'state-main.json')))
    ok(ran('after1') == 1 and t < 12 and st['jobs']['stuck']['watch'] == {'k': 1}, f'멈춘 감시는 끊고 다음 작업으로({t:.0f}초), 기록은 원래대로')
    R.due, R.EVAL_HARD = due, 45

    # ④ 차례 보기가 길어지면 나머지는 다음 차례에 이어서
    R.EVAL_SOFT, seen = 0.3, []

    def slow(lane, job, js, *a, **k):
        seen.append(job['name'])
        time.sleep(0.2)
        return None
    R.due = slow
    table(*[J(f'j{i}') for i in range(5)])
    tick(); n1 = list(seen); tick()
    ok(len(n1) < 5 and seen[len(n1)] == f'j{len(n1)}', f'끊긴 곳부터 이어 봄({n1} → {seen[len(n1)]}…)')
    R.due, R.EVAL_SOFT = due, 120

    # ⑤ 상태 잠금을 남이 쥐고 있으면 기다리다 넘김(끝없이 안 기다림)
    L0 = R.Lock
    R.Lock = lambda name, wait=False: L0(name, 1 if wait == 90 else wait)
    s = L0('state')
    t = tick()
    ok(s.ok and t < 8, f'상태 잠금 대기 한도({t:.1f}초)')
    s.release()
    R.Lock = L0

    # ⑥ 아침 창 heavy는 끊고 21시로
    R.A.now = '2026-12-19T05:00:00+09:00'
    table(J('chart-x', heavy=True, mem_mb=300, cron=['* * * * *'], cmd=['sleep 60']))
    reset('chart-x')
    t = tick()
    p = json.load(open(os.path.join(root, 'state', 'state-main.json')))['jobs']['chart-x']
    ok(t < 30 and p['pending']['not_before'].startswith('2026-12-19T21:00') and not p['fail_streak'], '아침 heavy는 끊고 21:00로 미룸(실패로 안 셈)')
    table(J('chart-y', heavy=True, mem_mb=300, cron=['* * * * *'], cmd=['exit 124']))
    reset('chart-y')
    tick()
    y = json.load(open(os.path.join(root, 'state', 'state-main.json')))['jobs']['chart-y']
    ok('pending' not in y and y['fail_streak'] == 1, '스스로 124로 끝난 실패는 미루지 않음')
    R.SERVER.update(server)
    at = lambda s: dt.datetime.fromisoformat(s + '+09:00')
    ok(R.heavy_cut({'heavy': True}, at('2026-12-19T10:30')) is None and R.heavy_cut({}, at('2026-12-19T05:00')) is None, '창 밖·가벼운 작업은 그대로')
    R.A.now = None

    # git이 띄운 아래 프로세스까지 끊김
    fb = os.path.join(T, 'fakebin')
    os.makedirs(fb)
    open(os.path.join(fb, 'git'), 'w').write(f'#!/bin/sh\nsh -c "sleep 4; touch {T}/leaked" &\nsleep 30\n')
    os.chmod(os.path.join(fb, 'git'), 0o755)
    old, os.environ['PATH'] = os.environ['PATH'], fb + ':' + os.environ['PATH']
    try:
        with R.time_limit(1, '시험'):
            R.git(['fetch'], cwd=T)
        ok(False, '끊겨야 함')
    except R.TickTimeout:
        pass
    os.environ['PATH'] = old
    time.sleep(5)
    ok(not os.path.exists(os.path.join(T, 'leaked')), '시간 한도로 끊을 때 git 아래 프로세스도 끝남')

    # ⑦ 끊긴 git이 남긴 잠금 파일
    d2 = json.load(open(os.path.join(R.HERE, 'jobs.json'), encoding='utf-8'))
    d = R.ensure_repo('main', R.HUB_REPO)
    open(os.path.join(d, '.git', 'index.lock'), 'w').close()
    R.ensure_repo('main', R.HUB_REPO)
    ok(not os.path.exists(os.path.join(d, '.git', 'index.lock')), '남은 index.lock을 치우고 이어 감')

    # ⑧ tick 하드 한도(12/22)
    gl = lambda: [json.loads(l) for l in open(os.path.join(root, 'state', 'tick_guard.jsonl'))]
    free_ = lambda *ns: all(l.ok and (l.release() or True) for l in [R.Lock(n) for n in ns])
    jl, R.job_limit = R.job_limit, lambda job: 2
    table(J('hang', mem_mb=300, cron=['* * * * *'], cmd=[f'(sleep 6; touch {mark}/hang-leak) & sleep 40']), J('after2', cron=['* * * * *']))
    reset('hang', 'after2')
    R.queue('hang')
    t = tick()
    h = json.load(open(os.path.join(root, 'state', 'state-main.json')))['jobs']['hang']
    ok(t < 15 and h['fail_streak'] == 1 and '하드 한도' in open(os.path.join(root, 'state', 'log', sorted(os.listdir(os.path.join(root, 'state', 'log')))[-1])).read(), f'멈춘 작업을 하드 한도로 끊고 실패로 적음({t:.0f}초)')
    ok(gl()[-1]['what'] == '작업 hang' and 'server' in gl()[-1]['held'] and 'job-hang' in gl()[-1]['held'], '쥔 잠금 기록을 남김')
    ok(free_('server', 'state', 'job-hang', f'repo-{R.HUB_REPO}@main') and not R.HELD, '끊긴 뒤 잠금이 모두 풀림')
    time.sleep(6)
    ok(not os.path.exists(os.path.join(mark, 'hang-leak')), '작업 아래 프로세스도 끝남')
    R.job_limit = jl
    table(J('after2', cron=['* * * * *']))
    reset('after2')
    tick()
    ok(ran('after2') == 1, '다음 차례는 평소대로 돎')
    ok(R.job_limit({'repo': 'none', 'timeout_min': 4}) == 39 * 60 and R.job_limit({'timeout_min': 4}) == 9 * 60 and R.job_limit({'timeout_min': 4, 'finally': ['x']}) == 19 * 60, '작업 한도 = timeout_min + 5분(처음 받기 30분·finally 10분 더)')
    # 차례 보기 안에서 멈춰도(작업별 한도에 삼켜지지 않고) tick 전체가 끝남
    due = R.due
    R.due = lambda *a, **k: time.sleep(20)
    pc, R.pull_control, fl, R.fast_loop, rh = R.pull_control, lambda: None, R.fast_loop, lambda *a: None, R.remote_heads
    R.remote_heads = lambda w: {'_t': time.time()}
    ph = R.TickGuard.phase
    R.TickGuard.phase = lambda self, what, sec: ph(self, what, 2 if what == '차례 보기' else sec)
    t = tick()
    ok(t < 8 and gl()[-1]['what'] == '차례 보기' and free_('server', 'state'), f'차례 보기가 멈추면 tick을 접고 잠금을 놓음({t:.0f}초)')
    R.due, R.pull_control, R.fast_loop, R.remote_heads, R.TickGuard.phase = due, pc, fl, rh, ph
    # 정리까지 멈추면 프로세스를 바로 끝냄
    code = ("import sys, time, argparse; sys.path.insert(0, %r); import runner as R; R.A = argparse.Namespace(root=%r, now=None); R.TickGuard.GRACE = 1\n"
            "g = R.TickGuard('all'); l = R.Lock('stuck-lock'); g.phase('시험', 1)\n"
            "while True:\n    try:\n        time.sleep(30)\n    except BaseException:\n        pass\n") % (R.HERE, root)
    t0 = time.time()
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=30)
    ok(r.returncode == 75 and time.time() - t0 < 10 and free_('stuck-lock'), '정리도 안 되면 바로 끝내고 잠금은 풀림')
    # 작은 자리는 5분 넘으면 잇지 않음
    R.LIGHT_CHAIN_S = -1
    table(J('l1', cron=['* * * * *']), J('l2', cron=['* * * * *']))
    reset('l1', 'l2')
    tick('light')
    ok(ran('l1') + ran('l2') == 1, '작은 자리는 한도가 지나면 뒤 작업을 잇지 않음')
    R.LIGHT_CHAIN_S = 300
    # 중계 작업은 장부를 따로 한 벌 — 긴 수집이 장부 잠금을 쥐어도 돎
    by = {j['name']: j for j in d2['jobs']}
    relay = [by[n] for n in ('union-relay', 'union-listen', 'union-room-out', 'workroom-ask-in')]
    ok(all(not set(x for x in R.repo_keys(j) if 'seoks-ledger' in x) & set(R.repo_keys(by['etf-us-changes'])) for j in relay), '중계 넷은 장부 수집과 다른 사본')
    table(J('rel', repo='news', own_clone='relay', cron=['* * * * *']))
    reset('rel')
    hold = R.Lock('repo-news@main')
    tick('light')
    ok(hold.ok and ran('rel') == 1, '긴 작업이 저장소를 쥐어도 중계는 돎')
    hold.release()
    rec = [json.loads(l) for f in os.listdir(os.path.join(root, 'state', 'log')) for l in open(os.path.join(root, 'state', 'log', f))]
    ok(any('cpu_s' in r for r in rec) and all(r['status'] == 'ok' for r in rec if r['job'] == 'deploy-site'), 'CPU 초 기록')
    shutil.rmtree(T, ignore_errors=True)
    print('통과', N)


if __name__ == '__main__':
    main()
