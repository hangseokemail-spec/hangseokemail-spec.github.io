#!/usr/bin/env python3
"""집 PC 시험 길(2단계 1번) — heavy req {"name":"home_probe","args":"<시험 이름>"} 를 올리면 집 일꾼이 30초~1분 안에 돌려
core/home/probe_out/<HEAVY_ID>.txt 를 올린다. 집이 아니면 'not home'만 적고 끝(0).
정해 둔 시험만 돈다(임의 명령 실행 아님) — 새로 볼 것이 있으면 여기에 시험 함수를 더한다.
출력은 공개 저장소에 올라가므로 clean()이 키·토큰·메일·계정 이름·사용자 폴더를 지운다."""
import json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'probe_out')
BAD = re.compile(r'token|api.?key|secret|passw|credential|bearer|cookie|account|e-?mail|sk-[A-Za-z0-9]|AIza', re.I)
MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')
NOWIN = 0x08000000 if os.name == 'nt' else 0
L = []


def clean(t):
    t = MAIL.sub('(메일)', t)
    for v in {os.path.expanduser('~'), os.path.expanduser('~').replace('\\', '/')}:
        t = t.replace(v, '~')
    u = os.environ.get('USERNAME') or os.environ.get('USER') or ''
    if len(u) > 4:
        t = re.sub(re.escape(u), '(사용자)', t, flags=re.I)
    return '\n'.join('(지운 줄)' if BAD.search(l) else l[:400] for l in t.splitlines())


def say(*a):
    L.append(' '.join(str(x) for x in a))


def run(name, args, data=None, timeout=120, cwd=None, show=None):
    t0 = time.time()
    try:
        r = subprocess.run(args, cwd=cwd, input=data.encode('utf-8') if data is not None else None,
                           stdin=subprocess.DEVNULL if data is None else None, capture_output=True, timeout=timeout, creationflags=NOWIN)
        o, e = r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')
        say(f'\n## {name} rc={r.returncode} {time.time() - t0:.1f}초')
        try:   # JSON 답은 사용량 칸(token)이 섞여 줄째 지워지므로 필요한 칸만
            j = json.loads(o)
            say('[out json]', sorted(j), '| 상태', j.get('status'), '| 모델', j.get('model'), '| 답', str(j.get('response') or j.get('result'))[:300])
        except (ValueError, TypeError, AttributeError):
            say('[out]\n' + (o[-show:] if show else o[-1500:]))
        say('[err]\n' + e[-900:])
        return r.returncode, o, e
    except Exception as x:  # noqa: BLE001
        say(f'\n## {name} {type(x).__name__} {time.time() - t0:.1f}초 {str(x)[:200]}')
        return 99, '', ''


def t_cli():
    """codex·agy 실행 파일 자리와 표준 입력 길."""
    sys.path.insert(0, HERE)
    import cli
    cx, ag = cli.codex_exe(), cli.agy_exe()
    say('codex:', shutil.which('codex'), '→', cx)
    say('agy:', shutil.which('agy'), '→', ag)
    long_ko = '아래 글은 채우기용이다. ' + '가나다라마바사 "따옴표" %PATH% & | ^ ' * 1500   # 약 4만 자 — 명령줄 32K를 넘김
    q = long_ko + '\n\n위 글은 무시하고, 마지막 답으로 JSON 하나만 출력: {"ok": true, "word": "한글확인"}'
    w = tempfile.mkdtemp()
    if cx:
        run('codex 버전', [cx, '--version'])
        last = os.path.join(w, 'last.txt')
        run('codex 표준 입력(긴 한글)', [cx, 'exec', *cli.CODEX_SAFE, '-m', 'gpt-6-luna', '--output-last-message', last, '-'], data=q, cwd=w, timeout=150, show=300)
        say('last:', open(last, encoding='utf-8').read()[:300] if os.path.exists(last) else '없음')
    if ag:
        run('agy 도움말', [ag, '--help'], show=3500)
        run('agy 모델', [ag, 'models'], show=1500)
        w2 = tempfile.mkdtemp()
        run('agy 표준 입력(-p 빈칸)', [ag, '-p', '', '--output-format', 'json', '--print-timeout', '90s'], data=q, cwd=w2, timeout=110, show=600)
        open(os.path.join(w2, 'prompt.md'), 'w', encoding='utf-8').write(q)
        run('agy prompt.md', [ag, '-p', cli.AGY_READ, '--output-format', 'json', '--print-timeout', '90s'], cwd=w2, timeout=110, show=600)


def t_env():
    """launch.py가 허브를 맞추는 법(얕은 사본인지), agy 긴 지시문 스트림 입력, agy 설정 칸 이름."""
    import cli
    hub = os.path.dirname(os.path.dirname(HERE))
    for a in (['rev-parse', '--is-shallow-repository'], ['log', '-3', '--format=%h %ct %s'], ['log', '-1', '--format=%h %ct', '--', 'core/home/README.md'],
              ['rev-list', '--count', 'HEAD'], ['config', '--get', 'core.autocrlf'], ['config', '--get', 'core.quotepath']):
        run('git ' + ' '.join(a), ['git', *a], cwd=hub)
    lp = os.path.join(os.path.dirname(hub), 'launch.py')
    say('launch.py\n' + open(lp, encoding='utf-8').read()[:7000] if os.path.exists(lp) else 'launch.py 없음')
    ag = cli.agy_exe()
    for f in ('~/.gemini/antigravity-cli/settings.json', '~/.gemini/settings.json'):
        fp = os.path.expanduser(f)
        if os.path.exists(fp):
            try:
                j = json.load(open(fp, encoding='utf-8'))
                say(f, '칸:', sorted(j), '| 권한 칸:', json.dumps(j.get('permissions'), ensure_ascii=False)[:300])
            except ValueError:
                say(f, '못 읽음')
    run('agy mcp', [ag, 'mcp', 'list'], timeout=40)
    long_ko = '아래 글은 채우기용이다. ' + '가나다라마바사 "따옴표" %PATH% & | ^ ' * 1500
    q = long_ko + '\n\n위 글은 무시하고, 마지막 답으로 JSON 하나만 출력: {"ok": true, "word": "한글확인"}'
    msg = json.dumps({'type': 'user', 'message': {'role': 'user', 'content': q}}, ensure_ascii=False) + '\n'
    run('agy 스트림 입력', [ag, '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--print-timeout', '90s', '--sandbox'], data=msg,
        cwd=tempfile.mkdtemp(), timeout=110, show=900)
    run('agy 바로(2만 자)', [ag, '-p', q[-20000:], '--output-format', 'json', '--print-timeout', '90s', '--sandbox', '--model', 'gemini-4-neon-low'], cwd=tempfile.mkdtemp(), timeout=110)


def t_yahoo():
    """야후 일봉 끝 세 줄 — 마지막 봉의 종가가 비는지(12/22 미국 시세가 하루 묵은 원인 보기)."""
    import urllib.request
    now = int(time.time())
    for host in ('query1', 'query2'):
        for s in ('AAPL', 'SPY', '%5EGSPC'):
            u = f'https://{host}.finance.yahoo.com/v8/finance/chart/{s}?period1={now - 10 * 86400}&period2={now + 86400}&interval=1d'
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))['chart']['result'][0]
            q, m = r['indicators']['quote'][0], r['meta']
            say(host, s, [(t, q['open'][i], q['close'][i]) for i, t in enumerate(r['timestamp'])][-3:], m.get('regularMarketTime'), m.get('regularMarketPrice'),
                (m.get('currentTradingPeriod') or {}).get('regular'))


def t_gate():
    """화면 검사가 어디서 늦는지 — 브리프 한 화면을 크롬(그래픽 카드 쓰기·안 쓰기)과 webkit으로 열어 단계마다 잰다. 진행 중인 PR 검사 조각의 기록 끝도 본다."""
    sys.path.insert(0, HERE)
    import glob
    import gate_home as G
    hub = os.path.dirname(os.path.dirname(HERE))
    os.environ.update(NODE_PATH=os.path.join(G.PW, 'node_modules'), GATE_SITES=json.dumps({pre: os.path.join(G.BASE, 'deploysrc', n) for pre, n in (('/seoks/', 'seoks'), ('/top100/', 'top100'), ('/top100/gh-data/', 'top100-data'))}))
    if not os.path.exists(os.path.join(G.PW, f'ready-{G.PW_VER}')):
        os.environ['GATE_CHANNEL'] = 'chrome'
    for k, n in (('chrome', 1), ('chrome', 4), ('chrome-nogpu', 4), ('webkit', 4)):
        run(f'{k} {n}', ['node', os.path.join(HERE, 'gate_probe.js'), hub, k, str(n)], timeout=110)
    for f in sorted(glob.glob(os.path.join(G.WORK, 'out-*', '*', '*.log'))):
        say(os.path.relpath(f, G.WORK), time.strftime('%H:%M:%S', time.localtime(os.path.getmtime(f))), open(f, encoding='utf-8', errors='replace').read()[-300:])


def t_claude():
    """클로드 구독(claude -p)으로 도구 없이 글만 읽힐 수 있나. 로그인 종류, 답한 모델, 쓴 양, 남은 한도만 적는다(계정 이름은 적지 않음)."""
    import cli
    exe, env = cli.claude_exe(), cli.claude_env(dict(os.environ))
    say('실행 파일:', bool(exe), '| 키 설정이 있었나:', len(env) != len(os.environ))
    if not exe:
        return
    go = lambda a, q=None, t=150: subprocess.run([exe, *a], input=(q or '').encode('utf-8'), capture_output=True, timeout=t, cwd=tempfile.mkdtemp(), env=env, creationflags=NOWIN)
    try:
        j = json.loads(go(['auth', 'status', '--json']).stdout.decode('utf-8', 'replace'))
        say('로그인:', j.get('loggedIn'), '| 방식:', j.get('authMethod'), '| 구독:', j.get('subscriptionType'))
    except ValueError:
        say('로그인 상태를 못 읽음')
    for m in ('claude-opus-5-6', 'opus'):
        t0 = time.time()
        r = go([*cli.CLAUDE_SAFE, '--model', m, '--effort', 'medium', '--system-prompt', '글만 읽고 JSON 하나로 답한다.'], '마지막 답으로 {"ok": true, "word": "한글확인"} 하나만 출력한다.')
        try:
            j = json.loads(r.stdout.decode('utf-8', 'replace'))
            u = j.get('usage') or {}
            say(m, 'rc', r.returncode, f'{time.time() - t0:.0f}초', '| 답', str(j.get('result'))[:120], '| 답한 모델', list(j.get('modelUsage') or {}), '| 읽음', u.get('input_tokens'),
                '저장', u.get('cache_creation_input_tokens'), '저장분', u.get('cache_read_input_tokens'), '씀', u.get('output_tokens'))
        except ValueError:
            say(m, 'rc', r.returncode, (r.stdout + r.stderr).decode('utf-8', 'replace')[-300:])
    r = go(['-p', '/usage', '--output-format', 'text', '--no-session-persistence'])
    say('한도:', r.stdout.decode('utf-8', 'replace')[:900])


TESTS = {'cli': t_cli, 'claude': t_claude, 'env': t_env, 'yahoo': t_yahoo, 'gate': t_gate}

if __name__ == '__main__':
    rid = re.sub(r'[^\w.-]', '-', os.environ.get('HEAVY_ID') or 'local')
    if not os.environ.get('HEAVY_WHERE', '').startswith('home'):
        print('not home')
        sys.exit(0)
    for n in sys.argv[1:] or ['cli']:
        f = TESTS.get(n)
        say(f'# {n} {time.strftime("%F %T")}')
        try:
            f() if f else say('모르는 시험')
        except Exception as x:  # noqa: BLE001
            say(f'{type(x).__name__}: {str(x)[:300]}')
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, rid + '.txt'), 'w', encoding='utf-8', newline='\n').write(clean('\n'.join(L)) + '\n')
    print('probe 끝', rid)
