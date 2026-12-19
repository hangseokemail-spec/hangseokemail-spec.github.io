#!/usr/bin/env python3
"""집 PC 2단계 시험 — 가짜 허브(원격 포함)·가짜 codex·agy로 집 잡기 → 결과 푸시, 서버 건너뜀·실패 넘김까지.
python3 core/home/test_tasks.py → '통과 N' (리눅스·맥, 네트워크 안 씀)"""
import json, os, shutil, subprocess, sys, tempfile, time

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N = 0


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1


def sh(*a, cwd=None, env=None):
    r = subprocess.run(a, cwd=cwd, capture_output=True, text=True, env=env)
    if r.returncode:
        raise SystemExit(f'{a}: {r.stderr[-600:]}{r.stdout[-300:]}')
    return r.stdout


def main():
    T = tempfile.mkdtemp(prefix='seoks-home-test-')
    ident = {f'GIT_{x}_{k}': 'test@t' for x in ('AUTHOR', 'COMMITTER') for k in ('NAME', 'EMAIL')}
    b = os.path.join(T, 'bin')
    os.makedirs(b)
    for name, body in (('codex', """
a = sys.argv[1:]; p = sys.stdin.buffer.read().decode('utf-8')
assert a[0] == 'exec' and a[-1] == '-' and 'shell_tool' in a and '아주긴' in p, a
if '실패해' in p: sys.stderr.write("You've hit your usage limit"); sys.exit(1)
time.sleep(float(os.environ.get('FAKE_S', '0')))
open(a[a.index('--output-last-message') + 1], 'w', encoding='utf-8').write(json.dumps({'len': len(p), 'tail': '가나'}, ensure_ascii=False))"""),
                       ('agy', """
a = sys.argv[1:]; p = a[a.index('-p') + 1]
if 'prompt.md' in p: p = open('prompt.md', encoding='utf-8').read()
print(json.dumps({'status': 'SUCCESS', 'response': json.dumps({'len': len(p), 'tail': '가나'}, ensure_ascii=False), 'usage': {'total_tokens': 7}}, ensure_ascii=False))""")):
        f = os.path.join(b, name)
        open(f, 'w', encoding='utf-8').write('#!/usr/bin/env python3\nimport json, os, sys, time' + body + '\n')
        os.chmod(f, 0o755)
    origin, seed = os.path.join(T, 'origin.git'), os.path.join(T, 'seed')
    sh('git', 'init', '-q', '--bare', '-b', 'main', origin)
    sh('git', '-C', origin, 'config', 'uploadpack.allowFilter', 'true')
    for d in ('core/tools', 'core/home', 'core/runner/kick'):
        shutil.copytree(os.path.join(HUB, d), os.path.join(seed, d), ignore=shutil.ignore_patterns('__pycache__', 'probe_out'))
    for d in ('core/agents/tasks/req', 'core/agents/tasks/out', 'core/agents/gemchat/req', 'core/claims', 'core/ops'):
        os.makedirs(os.path.join(seed, d))
        open(os.path.join(seed, d, '.keep'), 'w').close()
    for f in ('core/agents/tasks/run.py', 'core/agents/tasks/models.json', 'core/agents/gemini_policy.json', 'core/agents/routing.json'):
        shutil.copyfile(os.path.join(HUB, f), os.path.join(seed, f))
    open(os.path.join(seed, 'core/agents/tasks/out/_eval.jsonl'), 'w').write('{"id": "old"}\n')
    shutil.copyfile(os.path.join(HUB, '.gitattributes'), os.path.join(seed, '.gitattributes'))
    cp = os.path.join(seed, 'core/home/config.json')
    json.dump({'tasks': True}, open(cp, 'w'))
    env = dict(os.environ, **ident, PATH=b + os.pathsep + os.environ['PATH'])
    env.pop('RUNNER_JOB', None)
    sh('git', 'init', '-q', '-b', 'main', cwd=seed)
    sh('git', 'remote', 'add', 'origin', 'file://' + origin, cwd=seed)

    def commit(msg):
        sh('git', 'add', '-A', cwd=seed, env=env)
        sh('git', 'commit', '-qm', msg, cwd=seed, env=env)
        sh('git', 'push', '-q', 'origin', 'HEAD:main', cwd=seed, env=env)

    def req(**k):
        r = {'want': 'json', 'title': k['id'], 'prompt': '아주긴 "지시" %PATH%\n' * k.pop('n', 3), **k}
        json.dump(r, open(os.path.join(seed, f'core/agents/tasks/req/{r["id"]}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    env_old = dict(env, GIT_COMMITTER_DATE='2026-01-01T00:00:00Z')
    req(id='t0-오래된것', to='gpt')
    sh('git', 'add', '-A', cwd=seed, env=env)
    sh('git', 'commit', '-qm', '처음', cwd=seed, env=env_old)
    commit_n = [0]
    # 얕은 끝 커밋 판정에 걸리지 않게 커밋 하나 더
    open(os.path.join(seed, 'x'), 'w').write('1')
    req(id='t1-집시험', to='both', n=4000)
    req(id='t2-brief-윤문', to='gpt')
    req(id='t3-서버만', to='gpt', where='server')
    req(id='t4-실패', to='gpt', prompt='아주긴 실패해')
    commit('일감')
    home = os.path.join(T, 'seoks-hq')
    os.makedirs(home)
    hub = os.path.join(home, 'hub')
    sh('git', 'clone', '-q', '--depth', '50', 'file://' + origin, hub)
    code = "import sys; sys.path.insert(0,'core/home'); import tasks; st={}; tasks.start({'tasks_max': 3}, st, 'home-test'); print('상태', st)"
    o = sh(sys.executable, '-c', code, cwd=hub, env=dict(env, FAKE_S='3'))
    ok('t1-집시험.gpt' in o and 't1-집시험.gemini' in o and 't4-실패.gpt' in o, '새 일감 셋 잡음: ' + o)
    ok('t2-brief' not in o.split('상태')[-1] and 't3' not in o.split('상태')[-1] , '아침 일감·서버 지정은 안 잡음')
    ok('t0' not in o.split('상태')[-1], '새 일감이 밀린 것보다 먼저(동시 3건까지)')

    # 서버 짝: gpt가 도는 3초 사이 — 집 선점이 있으면 건너뛰고 나머지만
    srv = os.path.join(T, 'srv')
    sh('git', 'clone', '-q', '--depth', '1', 'file://' + origin, srv)
    code = ("import sys; sys.path.insert(0,'core/agents/tasks'); import run as R; slept=[]; R.time=type('t',(),{'sleep':staticmethod(slept.append),'time':staticmethod(__import__('time').time)});"
            "R.agy_gem_low=lambda: False; its=[x for x in R.todo() if not R.home_claimed(*x)]; left=R.home_wait(its); print('남음', sorted(r['id']+'.'+w for r,w in left), '잠', [round(x) for x in slept])")
    o = sh(sys.executable, '-c', code, cwd=srv, env=dict(env, RUNNER_JOB='agent-tasks'))
    last = o[o.rindex('남음'):]
    ok('t2-brief-윤문.gpt' in last and 't3-서버만.gpt' in last and 't0-오래된것.gpt' in last and 't1-집시험.gpt' not in last, '서버는 집이 잡은 쪽을 건너뜀: ' + o)
    ok('잠 []' in last, '아침 일감이 섞이면 안 기다림')
    for _ in range(60):
        if not [f for f in os.listdir(os.path.join(home, 'tasks', 'active')) if f.endswith('.json')]:
            break
        time.sleep(0.5)
    log = open(os.path.join(home, 'tasks', 'log.txt'), encoding='utf-8').read()
    ok(log.count('올리기 ok') == 3, '셋 다 올림: ' + log)
    sh('git', 'fetch', '-q', cwd=seed)
    sh('git', 'reset', '-q', '--hard', 'origin/main', cwd=seed)
    out = os.path.join(seed, 'core/agents/tasks/out')
    G, M = (json.load(open(os.path.join(out, f'{x}.json'), encoding='utf-8')) for x in ('t4-실패.gpt.err', 't1-집시험.gemini'))
    ok(G['tries'] == 1 and 'usage limit' in G['error'] and G['where'] == 'home-test', '실패는 tries 1')
    ok(M['where'] == 'home-test' and M['route'] == 'cli' and M['result']['len'] > 60000, 'agy 긴 지시문은 prompt.md로 온전히')
    ok('→ 서버: t4-실패.gpt' in open(os.path.join(seed, 'core/runner/kick/agent-tasks.txt'), encoding='utf-8').read(), '서버 깨우기')
    ok(not [f for f in os.listdir(os.path.join(seed, 'core/claims')) if f.endswith('.json')], '선점 지움')
    ev = [json.loads(l) for l in open(os.path.join(out, '_eval.jsonl'), encoding='utf-8')]
    ok(ev[0]['id'] == 'old' and any(r['id'] == 't1-집시험' and r.get('where') == 'home-test' for r in ev), '장부는 덧붙임')
    ok(os.path.exists(os.path.join(seed, 'core/home/tasks.py')) and os.path.exists(os.path.join(seed, 'x')), '다른 파일은 그대로')

    # 밀린 것(10분 넘음)은 집이 비우고, 서버는 한 건 시작 직전에 원격을 다시 봄 · 장부는 둘이 같이 덧붙여도 안 부딪힘
    sh('git', 'fetch', '-q', '--depth', '50', cwd=hub)
    sh('git', 'reset', '-q', '--hard', 'origin/main', cwd=hub)
    code = ("import sys; sys.path.insert(0,'core/agents/tasks'); import run as R; r=R.jfrom(open('core/agents/tasks/req/t0-오래된것.json',encoding='utf-8').read());"
            "t1=R.jfrom(open('core/agents/tasks/req/t1-집시험.json',encoding='utf-8').read()); print(R.home_took(r,'gpt'), R.home_took(t1,'gemini'))")
    ok(sh(sys.executable, '-c', code, cwd=srv, env=dict(env, RUNNER_JOB='agent-tasks')).split() == ['False', 'True'], '이미 끝낸 것은 서버가 안 함')
    o = sh(sys.executable, '-c', "import sys; sys.path.insert(0,'core/home'); import tasks; tasks.jdump({}, tasks.os.path.join(tasks.WORK,'cool.json')); st={}; tasks.start({}, st, 'home-test'); print(st)", cwd=hub, env=dict(env, FAKE_S='2'))
    ok('t0-오래된것.gpt' in o and '도는 중 1' in o, '밀린 것 비움: ' + o)
    ok(sh(sys.executable, '-c', code, cwd=srv, env=dict(env, RUNNER_JOB='agent-tasks')).split()[0] == 'True', '집이 잡은 것은 서버가 안 함')
    code = ("import sys, time; sys.path.insert(0,'core/agents/tasks'); import run as R; time.sleep(6); r={'id':'t0-오래된것','want':'json'};"
            "R.write_result(r,'gpt',{'data':{'srv':1},'model':'s'},R.now()); R.write_result({'id':'srv-만','want':'json'},'gpt',{'data':1,'model':'s'},R.now()); R.push_now('서버 결과')")
    o = sh(sys.executable, '-c', code, cwd=srv, env=dict(env, RUNNER_JOB='agent-tasks'))
    ok('올림: 서버 결과' in o, '겹쳐도 서버 결과가 올라감: ' + o)
    show = lambda p: sh('git', '--git-dir', origin, 'show', 'main:core/agents/tasks/out/' + p)
    ok('tail' in show('t0-오래된것.gpt.json') and 'srv' not in show('t0-오래된것.gpt.json') and show('srv-만.gpt.json'), '먼저 올린 집 결과가 남음')
    ok({'old', 't0-오래된것', 'srv-만', 't1-집시험'} <= {json.loads(l)['id'] for l in show('_eval.jsonl').splitlines()}, '장부 두 쪽 다 남음')

    # 서버가 먼저 끝낸 것은 덮지 않음 · 새 일감은 50초까지 기다림 · 선점이 만료되면 서버가 함
    code = ("import sys; sys.path.insert(0,'core/home'); import tasks; p='core/agents/tasks/out/t1-집시험.gemini.json';"
            "print(tasks.push_files({p: b'x'}, 'm', unless=p), tasks.push_files({'new/가.txt': b'1'}, 'm'))")
    ok(sh(sys.executable, '-c', code, cwd=hub, env=env).strip() == 'dup ok', '이미 있으면 안 덮음')
    sh('git', 'fetch', '-q', cwd=seed)
    sh('git', 'reset', '-q', '--hard', 'origin/main', cwd=seed)
    for f in ('t2-brief-윤문', 't3-서버만', 't0-오래된것'):
        os.remove(os.path.join(seed, f'core/agents/tasks/req/{f}.json'))
    req(id='t5-새것', to='gpt')
    json.dump({'key': 'agent-task-run-t5-새것-gemini', 'by': 'home-test', 'at': '2026-01-01T00:00+09:00', 'until': '2026-01-01T01:00+09:00'},
              open(os.path.join(seed, 'core/claims/agent-task-run-t5-새것-gpt.json'), 'w'))
    commit('새 일감')
    open(os.path.join(seed, 'x'), 'w').write('2')
    commit('뒤 커밋')
    shutil.rmtree(srv)
    sh('git', 'clone', '-q', '--depth', '20', 'file://' + origin, srv)
    o = sh(sys.executable, '-c', code_srv, cwd=srv, env=dict(env, RUNNER_JOB='agent-tasks'))
    last = o[o.rindex('남음'):]
    s = json.loads(last.split('잠')[1])
    ok(len(s) == 1 and 30 < s[0] <= 55 and 't5-새것.gpt' in last and 't4-실패.gpt' in last, '새 일감 50초까지 기다림·만료 선점은 서버가: ' + o)
    shutil.rmtree(T, ignore_errors=True)
    print('통과', N)


code_srv = ("import sys; sys.path.insert(0,'core/agents/tasks'); import run as R; slept=[]; R.time=type('t',(),{'sleep':staticmethod(slept.append),'time':staticmethod(__import__('time').time)});"
            "its=[x for x in R.todo() if not R.home_claimed(*x)]; left=R.home_wait(its); print('남음', sorted(r['id']+'.'+w for r,w in left), '잠', [round(x) for x in slept])")

if __name__ == '__main__':
    main()
