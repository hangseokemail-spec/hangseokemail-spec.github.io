#!/usr/bin/env python3
"""상황실 감시기 시험: 진짜 프로세스를 띄워 보고, 상태 넷이 갈리는지 본다. 인터넷 안 씀. python3 core/workroom/test_watch.py"""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import live, watch
CHAT, live.chat_run = live.chat_run, lambda now, hub=None: []   # 실제 허브의 채팅 일감이 시험에 섞이지 않게

KST = watch.KST
NOW = dt.datetime.now(KST)
P = lambda pid, ppid, *a: {'pid': pid, 'ppid': ppid, 'args': list(a), 'start': time.time() - 100 + pid / 100}


def ps(*x):
    return {p['pid']: p for p in x}


def test_names():
    r = watch.scan(ps(P(1, 0, 'bash', '-c', 'x'), P(2, 1, 'python3', '/h/core/radar/api_card.py', '--auto'), P(3, 2, 'node', '/n/codex.js', 'exec'),
                      P(4, 3, '/n/codex', 'exec', '-m', 'gpt-6.3-astra', '-'), P(5, 4, '/n/codex', 'exec')), hub=os.path.dirname(os.path.dirname(HERE)), talks=[])
    assert len(r) == 1 and r[0]['who'] == 'astra' and r[0]['model'] == 'gpt-6.3-astra' and '카드' in r[0]['task'], r
    r = watch.scan(ps(P(2, 1, 'python.exe', r'C:\h\core\agents\cli_now.py', 'ask', '--id', '20261229-시험'), P(3, 2, 'agy.exe', '-p', '비밀 지시문')), talks=[])
    assert [x['task'] for x in r] == ['20261229-시험'] and '비밀' not in json.dumps([{k: v for k, v in x.items() if k != 'chain'} for x in r], ensure_ascii=False)


def test_not_working():
    r = watch.scan(ps(P(1, 0, 'codex', 'app-server'), P(2, 0, 'claude', '--input-format', 'stream-json', '-p'), P(3, 0, 'codex', 'login', 'status'), P(4, 0, 'agy', 'usage', '--json')), talks=[])
    assert r == [], r
    r = watch.scan(ps(P(2, 0, 'claude.exe', '--input-format', 'stream-json')), talks=[('ca', 'ab', time.time() - 60)])
    assert len(r) == 1 and r[0]['who'] == 'ca', r
    assert watch.scan({}, talks=[('ca', 'ab', time.time())]) == []   # 프로그램이 꺼졌으면 기록 파일이 새것이어도 쉬는 중


def test_talk_grow():
    h = tempfile.mkdtemp()
    d = os.path.join(h, '.claude', 'projects', 'p')
    os.makedirs(d)
    f = os.path.join(d, 'a.jsonl')
    open(f, 'w').write('x')
    old = time.time() - 4000
    os.utime(f, (old, old))
    assert watch.open_talks(h) == []
    open(f, 'a').write('yy')
    os.utime(f, (old, old))   # 윈도우처럼 시각이 멈춰 있어도 크기로 안다
    t = watch.open_talks(h)
    assert len(t) == 1 and time.time() - t[0][2] < 5
    assert watch.open_talks(h, time.time() + 1000) == []
    shutil.rmtree(h)


def test_once():
    """codex exec가 끝나면 그 기록이 5분 안에 자랐어도 '열어 둔 대화'가 아니다(12/29 노트북에서 본 흠)."""
    now = time.time()
    P = lambda pid, *a: {'pid': pid, 'ppid': 1, 'args': list(a), 'start': now - 40}  # noqa: E731
    app, ex = P(10, 'codex', 'app-server'), P(20, 'codex', 'exec', 'x')
    mine, other = ('astra', 'onceaaaa', now - 30, now - 38), ('astra', 'talkbbbb', now - 5, now - 9000)
    r = watch.scan(ps={10: app, 20: ex}, talks=[mine], now=now)
    assert len(r) == 1 and not r[0].get('open')
    assert watch.scan(ps={10: app}, talks=[mine], now=now) == []
    assert [x['key'] for x in watch.scan(ps={10: app}, talks=[mine, other], now=now)] == ['talkbbbb']


def test_three_pcs():
    assert [live.pc(x) for x in ('집 PC', '노트북', '학교', '')] == ['집 컴퓨터', '노트북', '학교 컴퓨터', '컴퓨터']
    assert live.neun('노트북') == '노트북은' and live.neun('집 컴퓨터') == '집 컴퓨터는'
    c = live.collect(tempfile.mkdtemp(), ps={})
    assert [(x['name'], x['state']) for x in c['links'][:4]] == [('서버', 'on')] + [(x, 'none') for x in live.PCS]
    old, watch.socket.gethostname = watch.socket.gethostname, lambda: '연구실-가나다'
    try:
        assert live.DEV.match(watch.device()) and '연구실' not in watch.device()
    finally:
        watch.socket.gethostname = old


def test_lost_to_off():
    L = tempfile.mkdtemp()
    live.save_scan(L, {'device': 'home-y', 'kind': '노트북', 'run': [{'who': 'astra', 'task': 'x', 'since': None, 'key': '1'}]})
    st = lambda m: next(x['state'] for x in live.collect(L, now=dt.datetime.now(live.KST) + dt.timedelta(minutes=m), ps={})['links'] if x['name'] == '노트북')  # noqa: E731
    assert [st(0), st(10), st(119), st(121)] == ['on', 'lost', 'lost', 'off']


def test_rise():
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d:
        rc, me, out = d + '/rc', d + '/watch.py', d + '/out'
        open(rc, 'w').write('[ -z "$PS1" ] && return\n')
        open(me, 'w').write(f"import sys; open({out!r}, 'a').write(' '.join(sys.argv[1:]))")
        watch.rise(rc, me)
        watch.rise(rc, me)
        assert open(rc).read().count('watch.py') == 2 and open(rc).read().endswith('return\n')   # 두 번 불러도 한 줄
        subprocess.run(['bash', '-c', f'source {rc}'], check=True)
        for _ in range(50):
            if os.path.exists(out) and open(out).read():
                break
            time.sleep(0.1)
        assert open(out).read() == 'loop --cloud --alone'


def test_only():
    import tempfile
    from unittest import mock
    with tempfile.TemporaryDirectory() as d, mock.patch.object(watch, 'stamp', lambda: d + '/s'):
        a = watch.only()
        assert a and not watch.only()
        if hasattr(a, 'close'):
            a.close()
            assert watch.only()


def test_cloud():
    c = watch.Cloud()
    os.environ['CLAUDE_CODE_REMOTE_SESSION_ID'] = 'cse_01TESTabcdefgh'
    t = time.time()
    a = c.run(t, 100, False)
    assert a and a[0]['key'] == 'abcdefgh'
    assert c.run(t + 100, 103, False) and c.run(t + 170, 112, False) and c.run(t + 300, 120, False)
    assert c.run(t + 400, 121, False)[0]['since'] == a[0]['since']
    assert c.run(t + 800, 125, False) == [] and c.run(t + 900, 300, False)[0]['since'] != a[0]['since']
    assert c.run(t + 1000, 300, True) and c.run(t + 1400, 300, True) and c.run(t + 1700, 301, False) == []   # 긴 명령이 도는 동안은 일하는 중
    ps = {1: {'pid': 1, 'ppid': 0, 'args': ['/opt/claude'], 'start': 0}, 2: {'pid': 2, 'ppid': 1, 'args': ['/bin/bash', '-c', 'source /root/.claude/shell-snapshots/a.sh'], 'start': t}, 3: {'pid': 3, 'ppid': 0, 'args': ['bash', 'shell-snapshots/b'], 'start': t}}
    assert c.busy(ps, t + 1700) and not c.busy(ps, t + 1900) and not c.busy({k: ps[k] for k in (1, 3)}, t + 5)


def box():
    L = tempfile.mkdtemp()
    os.makedirs(os.path.join(L, 'workroom', 'now'))
    live._seen.clear()
    return L


def put(L, name, obj):
    json.dump(obj, open(os.path.join(L, name), 'w'))


def show(L, st=None, p=None, now=None):
    st = st or {'members': {}, 'events': []}
    return live.apply(L, st, {'firm-fill': {'who': 'astra'}, 'radar-api-card': {'who': 'astra'}}, lambda j: j, lambda t: 'code', now, p or {})


def test_four_states():
    L, now = box(), dt.datetime.now(KST)
    q = {'at': now.isoformat(), 'wait': [{'job': 'firm-fill', 'since': '2026-12-29T20:37:00+09:00', 'why': 'cron', 'seat': 'big'}], 'big': ['radar-api-card', 'firm-fill']}
    put(L, 'workroom/queue.json', dict(q, wait=[]))
    # 거짓으로 일하는 중이던 옛 기록은 쉬는 중으로
    m = show(L, {'members': {'astra': {'state': 'work', 'task': '옛 기록', 'live': True}}})['members']
    assert m['astra']['state'] == 'rest' and m['gem']['state'] == 'rest', m
    # 줄 서는 중: 무엇 때문에, 언제부터
    put(L, 'workroom/queue.json', q)
    put(L, 'workroom/now/radar-api-card.json', {'job': 'radar-api-card', 'phase': 'run', 'start': (now - dt.timedelta(minutes=5)).isoformat()})
    m = show(L)['members']['astra']
    assert (m['state'], m['why']) == ('wait', '줄 서는 중') and 'radar-api-card' in m['waiting_on'] and m['since'].startswith('2026-12-29T20:37'), m
    # 하는 중: 큰 자리 작업이 아스트라와 네온을 함께 부르면 둘 다
    p = ps(P(2, 1, 'python3', '/srv/seoks/tmp/radar-api-card-1/core/radar/api_card.py'), P(3, 2, 'codex', 'exec'), P(4, 2, 'agy', '-p', 'x'))
    m = show(L, p=p)['members']
    assert m['astra']['state'] == m['gem']['state'] == 'work' and 'radar-api-card' in m['gem']['task'], m
    # 한 작업이 AI를 이어 부르는 사이에는 그대로
    assert show(L)['members']['gem']['state'] == 'work'
    os.remove(os.path.join(L, 'workroom/now/radar-api-card.json'))
    assert show(L)['members']['gem']['state'] == 'rest'
    # 집 컴퓨터: 보내면 바로 보이고, 일하다 끊기면 끊김, 쉬다 조용해지면 꺼짐
    run = [{'who': 'astra', 'task': '글 쓰기', 'since': now.isoformat(), 'key': '7-1'}]
    live.save_scan(L, {'device': 'home-x', 'kind': '집 PC', 'run': run})
    m = show(L)['members']['astra']
    assert m['state'] == 'work' and m['task'] == '글 쓰기 (집 컴퓨터)', m
    put(L, 'workroom/queue.json', dict(q, wait=[], at=(now + dt.timedelta(minutes=10)).isoformat()))
    m = show(L, now=now + dt.timedelta(minutes=10))['members']['astra']
    assert (m['state'], m['why']) == ('wait', '끊김') and '집 컴퓨터' in m['waiting_on'], m
    live.save_scan(L, {'device': 'home-x', 'kind': '집 PC', 'run': []})
    st = show(L, now=now + dt.timedelta(minutes=10))
    assert st['members']['astra']['state'] == 'rest' and '꺼짐' in st['members']['astra']['task'], st['members']['astra']
    assert [x['state'] for x in st['links'] if x['dev'] == 'home-x'] == ['off']
    shutil.rmtree(L)


def test_received_flows():
    """감시기는 실행 기록을, 그록과 뮤즈는 기한 안의 일감을 본다. 이전 조회를 고치지 않는다."""
    import order_api
    at = lambda m: (NOW + dt.timedelta(minutes=m)).isoformat()  # noqa: E731
    members = {who: {'state': 'rest'} for who in ('astra', 'gem', 'grok', 'muse', 'ca')}
    members['ca']['also'] = [{'state': 'work', 'last': at(-1)}]
    runs = [dict(who=w, state='work', received=True, at=at(-5), until=at(5)) for w in members]
    runs.append(dict(runs[2], until=at(-1)))
    fl = {'rows': [{'state': 'work', 'title': '그림 확인', 'runs': runs}]}
    row = order_api._true_flows(fl, members, NOW)['rows'][0]
    assert [r['state'] for r in row['runs']] == ['sent', 'sent', 'work', 'work', 'work', 'quiet']
    assert all(members[w]['state'] == 'work' and members[w]['last'] == at(-5) for w in ('grok', 'muse'))
    assert all(r['state'] == 'work' for r in runs)
    assert order_api._true_flows(fl, {}, NOW + dt.timedelta(minutes=6))['rows'][0]['state'] == 'wait'


def test_last_commit():
    d = tempfile.mkdtemp(); p = os.path.join(d, 'HEAD')
    open(p, 'w', encoding='utf-8').write('a b X <x@y> 100 +0000\tcommit: 표 고침\nb c X <x@y> 120 +0000\tcommit (amend): 표 고침 둘\nc d X <x@y> 130 +0000\tpull: Fast-forward\n')
    assert watch.last_commit([p, p + 'x']) == '표 고침 둘' and watch.last_commit([]) == ''
    shutil.rmtree(d)


def test_open_prs():
    """합치지 않은 것: 글에 이 스레드의 번호가 있거나, 지금 갈래의 것. 못 물어보면 모름."""
    d = tempfile.mkdtemp()
    open(d + '/config', 'w').write('[remote "origin"]\n\turl = http://127.0.0.1:1/git/a/b.git\n'); open(d + '/HEAD', 'w').write('ref: refs/heads/claude/x\n')
    P = lambda ref, body=None: {'head': {'ref': ref}, 'body': body}  # noqa: E731
    got = []
    assert watch.open_prs([d], 'S1', lambda r: got.append(r) or [P('claude/x'), P('claude/y', 'https://claude.ai/code/session_S1'), P('main')]) == 2 and got == ['a/b']
    assert watch.open_prs([d], 'S1', lambda r: 1 / 0 if 0 else (_ for _ in ()).throw(OSError())) is None
    shutil.rmtree(d)


def test_cloud_and_claude():
    """스레드: 계정은 번호 앞자리로, 이름은 한 번 알린 것으로. 컨테이너가 새로 떠 이름이 빠져도 지킨다."""
    L, now = box(), dt.datetime.now(live.KST)
    put_ = lambda **k: live.save_scan(L, {'device': 'cloud-01ampjxyz12345', 'sid': '01AmPJxyz12345', **k})  # noqa: E731
    run = [{'who': 'ca', 'task': '스레드에서 일하는 중', 'since': now.isoformat(), 'key': 'xyz12345'}]
    put_(run=run)
    assert [(d['who'], d['t'], d['ran'] == d['at']) for d in live.clouds(L)] == [('cb', '', True)]
    put_(run=run, thread={'did': '표 고침'}); put_(run=run)
    assert (live.clouds(L)[0]['t'], live.clouds(L)[0]['did']) == ('', '표 고침')
    put_(run=run, thread={'prs': 2}); put_(run=run, thread={'prs': None})
    assert live.clouds(L)[0]['prs'] == 2   # 못 물어본 때는 앞의 값
    put_(run=run, thread={'t': '상황실 고치기', 'st': 'on', 'at': now.isoformat()})
    put_(run=[])
    d = live.clouds(L)[0]
    assert (d['t'], d['st'], d['run']) == ('상황실 고치기', 'on', []) and d['ran'] <= d['at'], d
    put_(run=run)
    r = live.collect(L, ps={})['run'][0]
    assert (r['who'], r['task'], r['where'], r['sid']) == ('cb', '상황실 고치기', '스레드', '01AmPJxyz12345'), r
    put_(run=[], thread={'t': 'a@b.com', 'st': 'x', 'at': 'y'})   # 메일 주소 같은 것과 틀린 상태는 받지 않음
    assert live.clouds(L)[0]['t'] == '상황실 고치기' and live.clouds(L)[0]['st'] == 'on'
    shutil.rmtree(L)


def test_beats():
    L, now = box(), dt.datetime.now(live.KST)
    at = lambda m: (now - dt.timedelta(minutes=m)).isoformat()  # noqa: E731
    for n, b in (('a', {'phase': 'run', 'start': at(5)}), ('b', {'phase': 'ok', 'start': at(4), 'end': at(3)}), ('c', {'phase': 'fail', 'start': at(40), 'end': at(30)})):
        put(L, f'workroom/now/{n}.json', {'job': n, **b})
    assert [(b['job'], b['phase']) for b in live.beats(L, now)] == [('b', 'ok'), ('a', 'run')]
    shutil.rmtree(L)


def test_gem_chat():
    """안티그래비티가 차서 제미나이 채팅으로 넘긴 일은 쉬는 것도 막힌 것도 아니다."""
    L, now = box(), dt.datetime.now(live.KST)
    h, old = tempfile.mkdtemp(), live.chat_run
    os.makedirs(os.path.join(h, 'core/agents/gemchat'))
    at = lambda m: {'at': (now - dt.timedelta(minutes=m)).isoformat(), 'title': '카드'}  # noqa: E731
    json.dump({'pushed': {'a': at(5), 'b': at(9), 'c': at(300)}, 'got': {'b': 'x'}}, open(os.path.join(h, 'core/agents/gemchat/state.json'), 'w'))
    live.chat_run = lambda n: CHAT(n, h)
    try:
        st = show(L)
        assert [st['members']['gem'][k] for k in ('state', 'via', 'task')] == ['work', 'chat', '카드 (제미나이 채팅)'] and not st['members']['gem']['also'], st['members']['gem']
        assert live.check(L, st)['ok']
    finally:
        live.chat_run = old
    import extra
    row = lambda i, left, **k: {'id': i, 'at': now.isoformat(), 'windows': [{'name': '5시간', 'left_pct': left, 'reset': (now + dt.timedelta(hours=1)).isoformat()}], **k}  # noqa: E731
    u = extra.usage([{'ais': [row('neon', 0), row('neon-chat', 96)]}], now)
    assert [x['who'] for x in u] == ['gem'] and u[0]['via'] == 'chat' and u[0]['chat']['h5']['left'] == 96 and extra.dry(u, now) == []
    u = extra.usage([{'ais': [row('neon', 0), row('neon-chat', 0)]}], now)
    assert u[0]['via'] == 'agy' and extra.dry(u, now)
    u = extra.usage([{'ais': [row('neon', 50)]}], now)
    assert u[0]['via'] == 'agy' and u[0]['chat'] is None


def test_account():
    """노트북의 클로드를 B로 로그인하면 그 일도 사용량도 B로 가고 A에 섞이지 않는다. 모르면 빼고 '모름'으로 둔다."""
    L, now = box(), dt.datetime.now(live.KST)
    def put(dow, h):
        t = (now + dt.timedelta(days=(dow - now.weekday()) % 7 or 7)).replace(hour=h, minute=0, second=0, microsecond=0)
        live.save_scan(L, {'device': 'home-lap', 'kind': '노트북', 'run': [{'who': 'ca', 'task': '일', 'since': now.isoformat(), 'key': 'k'}],
                           'usage': [{'id': 'claude-a', 'at': now.isoformat(), 'windows': [{'name': '주간', 'left_pct': 60, 'reset': t.isoformat()}]}]})
        c = live.collect(L)
        ids = [r['id'] for r in json.load(open(os.path.join(live.bdir(L), 'usage-home-lap.json')))['ais']]
        return [r['who'] for r in c['run'] if r['dev'] == 'home-lap'], next(x['acct'] for x in c['links'] if x['name'] == '노트북')['ca'], ids
    assert put(0, 20) == (['ca'], 'A', ['claude-a'])
    assert put(3, 7) == (['cb'], 'B', ['claude-b'])
    assert put(5, 12) == (['ca'], None, [])


def test_web():
    """크롬 확장이 보낸 제미나이 채팅 사용량은 네온의 chat 칸으로만 가고 컴퓨터로 세지 않는다."""
    L, now = box(), dt.datetime.now(live.KST)
    w = [{'name': n, 'left_pct': 90, 'reset': (now + dt.timedelta(hours=2)).isoformat()} for n in ('5시간', '주간')]
    assert live.save_scan(L, {'device': 'web-gemini', 'seen': {'id': 'neon-chat', 'at': now.isoformat(), 'windows': w}})['ok']
    assert json.load(open(os.path.join(live.bdir(L), 'usage-web-gemini.json')))['ais'][0]['windows'][1]['left_pct'] == 90
    assert all(x['dev'] != 'web-gemini' for x in live.collect(L)['links'])
    for bad in ({'id': 'claude-a', 'at': now.isoformat(), 'windows': w}, {'id': 'neon-chat', 'at': now.isoformat(), 'windows': []}, {}):
        try:
            live.save_scan(L, {'device': 'web-gemini', 'seen': bad})
            assert 0, bad
        except ValueError:
            pass


def test_self():
    """뮤즈와 피클은 제 사용량만 보낼 수 있고, 컴퓨터로 세지 않는다."""
    L, now = box(), dt.datetime.now(live.KST)
    w = [{'name': '주간', 'left_pct': 38, 'reset': (now + dt.timedelta(hours=9)).isoformat()}]
    for dev, who in (('self-muse', 'muse'), ('self-pickle', 'pickle')):
        assert live.save_scan(L, {'device': dev, 'seen': {'id': who, 'at': now.isoformat(), 'windows': w}})['ok']
        assert json.load(open(os.path.join(live.bdir(L), f'usage-{dev}.json')))['ais'][0]['id'] == who
        assert all(x['dev'] != dev for x in live.collect(L)['links'])
    try:
        live.save_scan(L, {'device': 'self-muse', 'seen': {'id': 'astra', 'at': now.isoformat(), 'windows': w}})
        assert 0
    except ValueError:
        pass


def test_count():
    """한 컴퓨터에서 아홉 건이 돌면 화면 자료의 links에도 9로 나온다."""
    L, now = box(), dt.datetime.now(live.KST)
    live.save_scan(L, {'device': 'home-lap', 'kind': '노트북', 'run': [{'who': 'ca', 'task': f'일 {i}', 'since': now.isoformat(), 'key': f'k{i}'} for i in range(9)]})
    st = show(L)
    assert next(x for x in st['links'] if x['name'] == '노트북')['n'] == {'ca': 9}, st['links']
    assert next(x for x in live.check(L, st)['links'] if x['name'] == '노트북')['n'] == {'ca': 9}


def test_input():
    L = box()
    for bad in ({'device': '../x', 'run': []}, {'device': 'home-x'}, {}):
        try:
            live.save_scan(L, bad)
            raise SystemExit('받으면 안 됨')
        except ValueError:
            pass
    live.save_scan(L, {'device': 'home-x', 'run': [{'who': 'astra', 'task': 'sk-abcdefghijkl', 'key': 'a'}, {'who': 'zz'}]})
    d = json.load(open(os.path.join(L, 'workroom-beats', 'scan-home-x.json')))
    assert len(d['run']) == 1 and d['run'][0]['task'] == '', d
    c = live.check(L, show(L))
    assert c['ok'] and c['real']['astra'] == 1 and 'task' not in json.dumps(c), c
    shutil.rmtree(L)


def test_plain():
    """화면에 나가는 일 이름에 코드 이름이 없는지(12/30 석스님)."""
    for t, want in [('끝냄 — gemchat-pull — 제미나이 채팅 답 받기', '끝냄 — 제미나이 채팅 답 받기'), ('끝냄: ask.py codex|agy folder seat', '끝냄: 맡은 일'),
                    ('ask.py codex|agy', '맡은 일'), ('브리프 원고 심사', '브리프 원고 심사'), ('쉬는 중', '쉬는 중'),
                    ('두 번째 시각(code) 20261218-044158-so-code', '두 번째 시각'), ('브리프 검토 (ask.py)', '브리프 검토'), ('top100-call-key 채우기', '채우기'), ('seoks.app 배포 (노트북)', 'seoks.app 배포 (노트북)'),
                    ('Micron FQ1-27 당일 카드 2026-12-17', 'Micron FQ1-27 당일 카드 2026-12-17'), ('끝(무소식) — so-code', '끝(무소식) — 맡은 일'), ('석스 브리프 윤문 검토 20261218-gem-polish-judge', '석스 브리프 윤문 검토')]:
        assert live.plain(t) == want, (t, live.plain(t))


def test_real_process():
    """진짜로 codex라는 이름의 프로그램을 띄워 보이고, 끝내면 사라지는지."""
    if os.name == 'nt':
        return
    d = tempfile.mkdtemp()
    exe = os.path.join(d, 'codex')
    shutil.copy(shutil.which('sleep'), exe)
    p = subprocess.Popen([exe, '20'])
    try:
        time.sleep(.2)
        got = watch.procs()[p.pid]
        assert watch.tool(got) == 'codex' and abs(got['start'] - time.time()) < 3, got
    finally:
        p.kill()
        p.wait()
    assert p.pid not in watch.procs()
    shutil.rmtree(d)


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
