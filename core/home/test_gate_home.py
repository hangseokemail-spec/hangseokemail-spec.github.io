#!/usr/bin/env python3
"""집 PC 화면 검사의 시험 — 가짜 허브(원격은 폴더 안의 빈 저장소)와 가짜 gate.js로 start → run을 끝까지 돌린다. 네트워크 안 씀.
python3 core/home/test_gate_home.py → '통과 N'
12/25 13:47의 일을 그대로 되풀이해 본다: 선점을 main에 못 올렸는데 '쟀음'으로 적혀 새 판을 아무도 재지 않은 것."""
import json, os, shutil, subprocess, sys, tempfile, time

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
N, ME = 0, 'home-test'
GATE = '''const fs=require('fs'),path=require('path'),A=process.argv.slice(2),o=k=>{const i=A.indexOf('--'+k);return i<0?null:A[i+1]};
const app=A[0],T=process.env.TEST_CTL,ctl=JSON.parse(fs.readFileSync(T,'utf8'))[app]||{};
if(A.includes('--diff')){fs.mkdirSync(o('out'),{recursive:true});if(ctl.diff)fs.writeFileSync(path.join(o('out'),'diff.json'),JSON.stringify(ctl.diff));process.exit(ctl.diff?0:2)}
if(o('tabs')&&ctl.tabs)Object.assign(ctl,ctl.tabs);if(o('rest')&&ctl.rest)Object.assign(ctl,ctl.rest);
fs.appendFileSync(T+'.log',app+' '+o('engine')+' '+(o('part')||'1/1')+' '+fs.readFileSync(app+'/index.html','utf8').trim()+'\\n');
setTimeout(()=>{const rc=ctl.rc||0;fs.mkdirSync(o('out'),{recursive:true});
fs.writeFileSync(path.join(o('out'),'result.json'),JSON.stringify({engine:o('engine'),infra:rc==2,broken:0,apps:{[app]:{screens:3,block:rc==1?1:0}},list:[]}));process.exit(rc)},(ctl.s||0)*1000);'''


def ok(c, w):
    global N
    if not c:
        raise SystemExit('실패: ' + w)
    N += 1
    print('  ✓', w)


def main():
    T = tempfile.mkdtemp(prefix='seoks-gate-home-')
    os.environ.update({f'GIT_{x}_{k}': v for x in ('AUTHOR', 'COMMITTER') for k, v in (('NAME', 't'), ('EMAIL', 't@t'))}, GIT_CONFIG_GLOBAL=os.devnull)
    git = lambda d, *a: subprocess.run(['git', *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
    org, dev, base = (os.path.join(T, x) for x in ('origin.git', 'dev', 'pc'))
    hub = os.path.join(base, 'hub')
    git(T, 'init', '-q', '--bare', '-b', 'main', org)
    git(T, 'clone', '-q', org, dev)
    git(dev, 'checkout', '-q', '-B', 'main')
    for f in ('core/home/gate_home.py', 'core/home/tasks.py', 'core/home/deploy.py', 'core/ui/gate/hold.py'):
        os.makedirs(os.path.dirname(os.path.join(dev, f)), exist_ok=True)
        shutil.copy(os.path.join(HUB, f), os.path.join(dev, f))

    def put(f, s):
        os.makedirs(os.path.dirname(os.path.join(dev, f)), exist_ok=True)
        open(os.path.join(dev, f), 'w', encoding='utf-8').write(s)

    def pull():
        git(hub, 'fetch', '-q', 'origin', 'main')
        git(hub, 'reset', '-q', '--hard', 'origin/main')

    def push(msg):
        git(dev, 'add', '-A')
        git(dev, 'commit', '-qm', msg)
        git(dev, 'pull', '-q', '--rebase', 'origin', 'main') if git(org, 'branch', '--list', 'main') else None
        git(dev, 'push', '-q', 'origin', 'HEAD:main')
        pull() if os.path.isdir(hub) else None
    put('core/ui/gate/gate.js', GATE)
    put('core/ui/gate/units.json', json.dumps({a: dict(name=a, own=[f'{a}/index.html'], uses=[]) for a in ('map', 'pb', 'brief')}))
    [put(f'{a}/index.html', '1') for a in ('map', 'pb', 'brief')]
    push('처음')
    git(dev, 'checkout', '-q', '--orphan', 'screen-gate'); git(dev, 'rm', '-rqf', '.'); put('README.md', '장부'); git(dev, 'add', '-A'); git(dev, 'commit', '-qm', '장부')
    git(dev, 'push', '-q', 'origin', 'screen-gate'); git(dev, 'checkout', '-q', 'main')
    git(T, 'clone', '-q', org, hub)
    ctl, flag = os.path.join(T, 'ctl.json'), os.path.join(T, 'block-main')
    open(os.path.join(org, 'hooks', 'update'), 'w').write(f'#!/bin/sh\n[ "$1" = refs/heads/main ] && [ -e "{flag}" ] && exit 1\nexit 0\n')
    os.chmod(os.path.join(org, 'hooks', 'update'), 0o755)
    os.environ['TEST_CTL'] = ctl
    how = lambda **k: json.dump(k, open(ctl, 'w'))
    log = lambda: open(ctl + '.log').read().splitlines() if os.path.exists(ctl + '.log') else []
    how()
    # 진짜 브라우저와 다른 저장소는 쓰지 않는다
    sys.path.insert(0, os.path.join(hub, 'core', 'home'))
    import gate_home as G
    os.makedirs(G.PW)
    open(os.path.join(G.PW, f'ready-{G.PW_VER}'), 'w').close()
    import deploy
    os.makedirs(deploy.SRC)
    G.pr_start = lambda me, st: st.update(pr=True)
    W = lambda f: G.T.jload(os.path.join(G.WORK, f), {})

    def cycle():
        st = {}
        G.start({}, st, ME)
        return st

    def rest(s=90):
        t = time.time()
        while time.time() - t < s:
            if not any(os.path.exists(os.path.join(G.WORK, f'active-{x}.json')) for x in G.LANES):
                return pull()
            time.sleep(.2)
        raise SystemExit('실패: 시간 안에 끝나지 않음')
    show = lambda f, b='main': json.loads(git(org, 'show', f'{b}:{f}'))
    ls = lambda d, b='main': [x.split('/')[-1] for x in git(org, 'ls-tree', '--name-only', b, d + '/').splitlines()]
    passed = lambda a: G.sh([G.PY, 'core/ui/gate/hold.py', 'hash'])[1] and f"{a}-{json.loads(G.sh([G.PY, 'core/ui/gate/hold.py', 'hash'])[1])[a]}.json" in ls('pass', 'screen-gate')

    # ① 새 판을 보면 두 줄이 함께 돌고, 끝나면 선점이 남지 않는다. 그 PC의 옛 선점도 시한이 지났으면 치운다
    put('core/claims/gate-home-0ld.json', json.dumps(dict(key='gate-home-0ld', by=ME, at='2026-12-25T11:27+09:00', until='2026-12-25T12:17+09:00')))
    put('core/claims/other.json', json.dumps(dict(key='x', by='다른 세션', at='2026-12-25T11:27+09:00', until='2026-12-25T12:17+09:00')))
    for a in ('map', 'pb', 'brief'):
        put(f'{a}/index.html', '2')
    push('새 판')
    G.T.jdump({'hash': {'map': '없던 판'}}, os.path.join(G.WORK, 'last-fast.json'))
    st = cycle()
    ok('fast' in st['gate'] and 'brief' in st['gate'], '새 판이면 두 줄이 시작된다')
    ok('도는 중' in cycle()['gate'], '도는 동안 또 시작하지 않는다')
    rest()
    ok(all(passed(a) for a in ('map', 'pb', 'brief')), '세 앱의 통과 표가 장부에 올라간다')
    ok(sum(x.startswith('brief') for x in log()) == 12, '브리프는 여섯 조각씩 두 엔진을 다 잰다')
    ok(not [c for c in ls('core/claims') if c.startswith('gate-home')] and 'other.json' in ls('core/claims') if git(org, 'ls-tree', '--name-only', 'main', 'core/claims/') else False, '선점은 결과와 함께 풀리고, 시한 지난 내 것만 치운다')
    r = show(f'core/home/gate/{ME}-brief.json')
    ok(r['ok'] and r['end'] and r['lane_apps'] == ['brief'] and r['claimed'], '줄마다 결과 한 장이 남는다')
    n = len(log())
    st = cycle()
    ok('그대로' in st['gate'] and st.get('pr') and len(log()) == n, '같은 판은 다시 재지 않고 PR로 넘어간다')

    # ② 선점을 main에 못 올려도 새 판을 잰다(12/25 13:47)
    put('map/index.html', '3'); push('노선도 새 판')
    open(flag, 'w').close()
    cycle()
    t = time.time()
    while not passed('map') and time.time() - t < 40:
        time.sleep(.3)
    ok(passed('map') and any(x == 'map chromium 1/1 3' for x in log()), '선점이 한 번도 안 올라가도 새 판을 재고 통과 표를 올린다')
    os.remove(flag); rest()
    ok(W('last-fast.json')['hash']['map'] == json.loads(G.sh([G.PY, 'core/ui/gate/hold.py', 'hash'])[1])['map'], '끝까지 잰 뒤에야 쟀다고 적는다')

    # ③ 재다가 죽으면 쟀다고 적지 않고 다시 잰다
    put('map/index.html', '4'); push('노선도 또 새 판')
    how(map=dict(s=30))
    cycle()
    t = time.time()
    while f'gate-home-{ME}-fast.json' not in (ls('core/claims') if git(org, 'ls-tree', '--name-only', 'main', 'core/claims/') else []) or not W('active-fast.json').get('pid') or not any(x.endswith(' 4') for x in log()):
        time.sleep(.2)
        if time.time() - t > 40:
            raise SystemExit('실패: 선점이 안 올라옴')
    c = show(f'core/claims/gate-home-{ME}-fast.json')
    ok(set(c['apps']) == {'map'} and c['lane'] == 'fast' and c['ct'], '선점에 재는 앱과 그 해시를 적는다')
    G.kill_tree(W('active-fast.json')['pid'])
    subprocess.run(['pkill', '-f', 'gate.js map .*' + T], check=False)
    time.sleep(1)
    how(); pull()
    for x in G.LANES:       # 2분에 한 번만 푸는 것을 시험에서는 기다리지 않는다
        if os.path.exists(os.path.join(G.WORK, f'unclaim-{x}')):
            os.remove(os.path.join(G.WORK, f'unclaim-{x}'))
    st = cycle()
    ok('재다 멈춤' in st['gate'] and 'ok' in st.get('gate_claim', ''), '말없이 죽은 바퀴는 잠깐 쉬었다 다시 재고, 남은 선점은 바로 푼다')
    G.T.jdump({**W('last-fast.json'), 'retry_at': 0}, os.path.join(G.WORK, 'last-fast.json'))
    pull(); cycle(); rest()
    ok(passed('map'), '죽었던 판이 결국 통과 표를 받는다')

    # ④ 브리프가 도는 동안 다른 앱의 새 판이 먼저 나간다
    how(brief=dict(s=6))
    put('brief/index.html', '5'); push('브리프 새 판'); cycle()
    time.sleep(1)
    put('pb/index.html', '5'); push('석스 콜 새 판')
    st = cycle()
    ok('brief 도는 중' in st['gate'] and 'fast' in st['gate'] and '시작' in st['gate'], '브리프를 재는 동안 다른 줄이 시작된다')
    t = time.time()
    while not passed('pb') and time.time() - t < 30:
        time.sleep(.3)
    ok(passed('pb') and os.path.exists(os.path.join(G.WORK, 'active-brief.json')) and not passed('brief'), '브리프보다 먼저 통과한다')
    rest()
    ok(passed('brief') and passed('pb'), '늦게 끝난 브리프가 먼저 적힌 통과 표를 지우지 않는다')

    # ⑤ 막힌 것은 끝까지 잰 것, 검사를 못 한 것은 다시 잴 것
    how(map=dict(rc=1), brief=dict(rc=2))
    put('map/index.html', '6'); put('brief/index.html', '6'); push('깨진 판')
    cycle(); rest()
    f, b = show(f'core/home/gate/{ME}.json'), show(f'core/home/gate/{ME}-brief.json')
    ok(f['ok'] and not passed('map') and show('last/map.json', 'screen-gate')['ended'], '막힌 판은 끝까지 잰 것으로 적고 내보내지 않는다')
    ok(b['ok'] is False and 'brief' in b['why'] and not show('last/brief.json', 'screen-gate')['ended'], '검사를 못 한 판은 실패로 올려 깃허브가 이어받게 한다')
    ok('실패' in cycle()['gate'] and W('last-brief.json')['retry_at'] > time.time() + 60, '집도 조금 뒤 같은 판을 다시 잰다')
    how()
    put('brief/index.html', '7'); push('고친 판'); cycle(); rest()
    ok(passed('brief'), '새 판이 오면 쉬는 시간을 기다리지 않는다')

    # ⑦ 바뀐 탭부터(12/27 석스님): 바뀐 탭이 통과하면 먼저 나가고, 나머지에서 막히면 앞 화면으로 되돌린다
    good = lambda: show('good.json', 'screen-gate')['brief']
    code = lambda: json.loads(G.sh([G.PY, 'core/ui/gate/hold.py', 'hash'])[1])['brief']
    body = lambda: git(org, 'show', 'screen-gate:good/brief/brief/index.html')
    has_prev = lambda: 'prev' in git(org, 'ls-tree', '--name-only', 'screen-gate').split()
    sent = []
    how(brief=dict(diff=dict(changed=['front'], all=['front', 'hot'], share=.1), rest=dict(s=5)))
    put('brief/index.html', '8'); push('바뀐 탭 하나'); n = len(log()); cycle()
    t = time.time()
    while good()['hash'] != code() and time.time() - t < 40:
        time.sleep(.2)
    ok(good()['by'] == '먼저' and body() == '8' and has_prev() and not passed('brief') and os.path.exists(os.path.join(G.WORK, 'active-brief.json')), '바뀐 탭이 통과하면 나머지를 재는 동안 먼저 나간다')
    rest()
    ok(passed('brief') and good()['by'] == '검사' and not has_prev(), '나머지까지 통과하면 통과 표를 받고 앞 판을 버린다')
    ok(len(log()) - n == 12, '나누어 재도 조각 수는 그대로다')
    last = good()['hash']
    how(brief=dict(diff=dict(changed=['front'], all=['front', 'hot'], share=.1), rest=dict(s=3, rc=1)))
    put('brief/index.html', '9'); push('나머지가 깨진 판'); cycle()
    t = time.time()
    while good()['hash'] != code() and time.time() - t < 40:
        time.sleep(.2)
    ok(good()['by'] == '먼저' and body() == '9', '나머지가 깨진 줄은 아직 모른다')
    rest()
    ok(good()['hash'] == last and body() == '8' and not has_prev() and not passed('brief') and show('last/brief.json', 'screen-gate')['ended'], '나머지 탭에서 막히면 앞 화면으로 되돌린다')
    ok('deploy' in W('result-brief.json') and W('result-brief.json')['deploy'], '되돌린 화면을 바로 내보낸다')
    how(brief=dict(diff=dict(changed=['front'], all=['front', 'hot'], share=.1), tabs=dict(rc=1)))
    put('brief/index.html', '10'); push('바뀐 탭이 깨진 판'); cycle(); rest()
    r = show(f'core/home/gate/{ME}-brief.json')
    ok(good()['hash'] == last and not has_prev() and r['first'] == {'tabs': ['front'], 'out': False}, '바뀐 탭에서 막히면 먼저 내보내지 않는다')
    how(brief=dict(diff=dict(changed=['front', 'hot'], all=['front', 'hot'], share=.9)))
    put('brief/index.html', '11'); push('거의 다 바뀐 판'); cycle(); rest()
    ok(passed('brief') and 'first' not in show(f'core/home/gate/{ME}-brief.json'), '거의 다 바뀌었으면 나누지 않는다')

    # ⑥ 시간을 넘긴 조각은 끊는다
    lines, old = [], dict(G.GATE_MAX_S)
    how(map=dict(s=60)); G.GATE_MAX_S['fast'] = 1
    t = time.time()
    ok(G.one('map', 'chromium', T, os.path.join(T, 'o'), lines, hub, 'fast') == 9 and time.time() - t < 15 and len(lines) == 2, '한도를 넘은 조각은 끊고 한 번 더 한 뒤 9를 돌려준다')
    G.GATE_MAX_S.update(old)
    print(f'집 PC 화면 검사 시험 통과 {N}')
    shutil.rmtree(T, ignore_errors=True)


if __name__ == '__main__':
    main()
