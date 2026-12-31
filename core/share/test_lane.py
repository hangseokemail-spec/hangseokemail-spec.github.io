#!/usr/bin/env python3
"""python3 core/share/test_lane.py — 지어낸 자료로 보내기, 받기, 답하기, 표를 확인한다"""
import os
import tempfile

import lane as N

NOW = '2026-12-25T11:00:00+09:00'
X = {'id': 'r:1', 'about': '회사', 'on': ['AAA'], 'kind': '리포트', 'line': '2027년 매출이 20% 늘어 120억 달러가 된다고 봤다.', 'why': '성장 추정과 견줄 것', 'dir': '좋음', 'sure': '의견', 'day': '2026-12-24', 'seen': '리포트 원문', 'part': '성장',
     'nums': [{'what': '매출', 'v': 120, 'u': '억 달러', 'period': 'FY2027'}], 'roots': 1, 'src': [{'name': '가 증권', 'ref': 'reports/cards/x.json'}]}
NEWS = {**X, 'id': 'n:1', 'kind': '소식', 'sure': '확인', 'seen': '공시', 'open': True, 'src': [{'name': 'SEC', 'url': 'https://www.sec.gov/Archives/1'}]}


def ledger():
    d = tempfile.mkdtemp()
    os.makedirs(f'{d}/wealth')
    return d


def put(L, frm, new, now=NOW, *a):
    """news.py 소식은 원문과 맞춘 기록이 먼저 있어야 한다"""
    if frm == 'news':
        N.write(f'{L}/share/check.json', {'rules': N.CHECK, 'items': {x['id']: {'ok': True, **{k: x.get(k) for k in N.SAME}} for x in new if not x.get('off')}})
    return N.put(L, frm, new, now, *a)


def test_senders():
    """등록된 이름만, 확인된 소식은 원문과 맞춘 기록이 있을 때만"""
    L = ledger()
    put(L, 'news', [NEWS])
    for f, x in (('../../leak', X), ('아무개', X), ('news', {**NEWS, 'line': '맞춰 보지 않은 다른 문장을 보낸다.'}), ('news', {**NEWS, 'id': 'n:9'}), ('news', {**NEWS, 'id': 'n:2', 'sure': '보도', 'open': False}), ('news', {**NEWS, 'kind': '변화'}), ('news', {**NEWS, 'kind': '기억', 'line': '맞춰 보지 않은 다른 문장을 보낸다.'}), ('future', {**X, 'kind': '변화', 'sure': '확인'}), ('reports', NEWS), ('news', {**NEWS, 'dir': '나쁨'}), ('news', {**NEWS, 'on': ['BBB']}), ('reports', {**X, 'kind': '변화', 'about': '업종', 'open': True}), ('news', {**NEWS, 'seen': '리포트 원문'})):
        try:
            N.put(L, f, [x], NOW)
        except ValueError:
            continue
        raise AssertionError((f, x))


def test_stale():
    """보낸 뒤 취소됐거나 새 판이 온 소식은 거두기 전이라도 받지 않는다"""
    L = ledger()
    put(L, 'news', [NEWS])
    for s, n in (({'rev': None}, 1), ({'rev': 2}, 0), ({'rev': None, 'cancel': True}, 0)):
        N.write(f'{L}/share/news.json', {'stories': [{'id': 'n:1', **s}]})
        assert len(N.take(L, 'fund', NOW)) == n, s
    L = ledger()                                                  # 공개하지 않는 보도도 취소되면 바로 막는다
    put(L, 'news', [{**NEWS, 'sure': '보도', 'open': False}])
    N.write(f'{L}/share/news.json', {'stories': [{'id': 'n:1', 'rev': None, 'cancel': True}]})
    assert N.take(L, 'fund', NOW) == []


def test_together():
    """여러 작업이 함께 보내도 하나도 잃지 않는다. 윈도에서 쓰는 잠금도 흉내 내 같은 길로 확인한다"""
    import subprocess
    import sys
    import types
    L = ledger()
    one = "import sys, test_lane as T; [T.N.put(sys.argv[1], 'reports', [{**T.X, 'id': f'r:{sys.argv[2]}-{i}'}], T.NOW) for i in range(5)]"
    ps = [subprocess.Popen([sys.executable, '-c', one, L, str(k)], cwd=N.HERE, stdout=subprocess.DEVNULL) for k in range(4)]
    assert all(p.wait() == 0 for p in ps) and len(N.items(L)) == 20
    log, real = [], N.fcntl
    sys.modules['msvcrt'] = types.SimpleNamespace(LK_NBLCK=1, LK_UNLCK=0, locking=lambda f, how, n: log.append(how))
    N.fcntl = None
    try:
        with N.lock(L):
            assert log == [1]
        assert log == [1, 0]
    finally:
        N.fcntl = real
        del sys.modules['msvcrt']



def test_lock_wait():
    """잠금은 끝없이 기다리지 않는다. 다른 작업이 쥐고 있으면 시한이 지나 TimeoutError"""
    import subprocess
    import sys
    import time
    L = ledger()
    hold = subprocess.Popen([sys.executable, '-c', "import sys, time, lane as N\nwith N.lock(sys.argv[1]):\n    print('잡음', flush=True)\n    time.sleep(20)", L], cwd=N.HERE, stdout=subprocess.PIPE)
    try:
        hold.stdout.readline()
        t = time.monotonic()
        try:
            with N.lock(L, wait=1):
                raise AssertionError('잠금을 둘이 쥠')
        except TimeoutError:
            pass
        assert time.monotonic() - t < 5
    finally:
        hold.kill()
        hold.wait()
    with N.lock(L, wait=1):
        pass


def test_lock_place():
    """장부가 git 저장소면 자물쇠는 그 .git 안에 둔다. 계정마다 임시 폴더가 달라도 같은 자물쇠를 쓴다"""
    L = ledger()
    assert N.padlock(L).startswith(tempfile.gettempdir())
    os.makedirs(f'{L}/.git')
    assert N.padlock(L).startswith(os.path.realpath(f'{L}/.git') + os.sep)
    real = tempfile.tempdir
    try:
        tempfile.tempdir = tempfile.mkdtemp()
        assert N.padlock(L).startswith(os.path.realpath(f'{L}/.git') + os.sep)
    finally:
        tempfile.tempdir = real


def test_lock_old_place():
    """옛 판(임시 폴더 자물쇠 하나)이 쥐고 있으면 새 판(.git 자물쇠)도 기다린다(아스트라 반론 7)"""
    import fcntl
    import hashlib
    L = ledger()
    os.makedirs(f'{L}/.git')
    old = os.path.join(tempfile.gettempdir(), 'lane-' + hashlib.sha256(os.path.realpath(L).encode()).hexdigest()[:12] + '.lock')
    assert N.padlocks(L) == [N.padlock(L), old]
    with open(old, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            with N.lock(L, wait=1):
                raise AssertionError('옛 판과 함께 쥠')
        except TimeoutError:
            pass
        fcntl.flock(f, fcntl.LOCK_UN)
    with N.lock(L, wait=1):
        pass


def test_reads_once():
    """여러 건을 한 번에 보내고 받아도 원문 확인 기록과 소식 묶음은 한 번씩만 읽는다"""
    L, n, real = ledger(), [0], N.load
    xs = [{**NEWS, 'id': f'n:{i}'} for i in range(50)]
    N.write(f'{L}/share/check.json', {'rules': N.CHECK, 'items': {x['id']: {'ok': True, **{k: x.get(k) for k in N.SAME}} for x in xs}})
    N.load = lambda *a: n.__setitem__(0, n[0] + 1) or real(*a)
    try:
        N.put(L, 'news', xs, NOW)
        put_reads, n[0] = n[0], 0
        got = N.take(L, 'fund', NOW)
    finally:
        N.load = real
    assert put_reads <= 3 and n[0] <= 4 and len(got) == 50, (put_reads, n[0])


def test_shape():
    assert N.bad(X) == [] and N.bad(NEWS) == []
    for k, v in (('id', ''), ('on', []), ('on', 'AAA'), ('kind', '글'), ('sure', '소문'), ('line', '지금 사야 할 회사로 꼽혔다고 한다.'), ('nums', [{'what': '매출', 'v': '120', 'u': '%', 'period': '2027'}]), ('nums', [{'what': '매출', 'v': 1, 'u': '%'}]), ('nums', None),
                 ('roots', 0), ('src', []), ('src', [{'name': '가'}]), ('day', '어제'), ('open', True), ('to', ['없는앱']), ('seen', None), ('part', '값')):
        assert k in N.bad({**X, k: v}), k


def test_put():
    L = ledger()
    assert N.put(L, 'reports', [X], NOW) == (1, 0) and N.put(L, 'reports', [X], NOW) == (0, 0)
    try:
        N.put(L, 'reports', [{**X, 'id': 'r:2'}, {**X, 'id': 'r:3', 'line': ''}], NOW)
        raise AssertionError('틀린 것을 넣음')
    except ValueError:
        assert len(N.items(L)) == 1                       # 하나라도 틀리면 모두 넣지 않는다
    assert N.put(L, 'reports', [{**X, 'why': '다르게'}], NOW) == (0, 1) and N.items(L)[0]['rev'] == 2


def test_market_fields():
    L, m = ledger(), {**X, 'id': 'r:m', 'about': '시장', 'on': [], 'part': '시장', 'topic': '신용', 'house': '가 증권', 'due': '2027-03-31', 'measure': '하이일드 가산금리 4% 위'}
    assert N.bad(m) == [] and N.bad({**X, 'topic': '신용'}) == ['topic'] and N.bad({**m, 'topic': '환율'}) == ['topic'] and N.bad({**m, 'due': ''}) == ['due']
    N.put(L, 'reports', [m], NOW, {'ok': True, 'none_against': True})
    x = N.take(L, 'regime', NOW)[0]
    assert {k: x[k] for k in ('topic', 'house', 'due', 'measure')} == {k: m[k] for k in ('topic', 'house', 'due', 'measure')}
    N.put(L, 'reports', [], '2026-12-26T09:00:00+09:00', {'ok': False})
    d = N.load(N.home(L, 'out', 'reports.json'))
    assert d['today'] == {'ok': False} and len(d['items']) == 1


def test_take():
    L = ledger()
    N.put(L, 'reports', [X, {**X, 'id': 'r:m', 'about': '시장', 'on': [], 'part': '시장'}], NOW)
    put(L, 'news', [NEWS], NOW)
    assert [x['id'] for x in N.take(L, 'top100', NOW)] == ['r:1'] and [x['id'] for x in N.take(L, 'regime', NOW)] == ['r:m'] and [x['id'] for x in N.take(L, 'fund', NOW)] == ['n:1']
    assert N.take(L, 'fund', NOW, on=['BBB']) == [] and len(N.take(L, 'fund', NOW)) == 1      # 받기만 하고 답하지 않으면 다시 온다
    N.use(L, 'fund', 'n:1', 1, '반영', '추정', '매출 추정을 고침', NOW)
    assert N.take(L, 'fund', NOW) == [] and len(N.take(L, 'fund', NOW, every=True)) == 1
    put(L, 'news', [{**NEWS, 'line': '회사가 숫자를 80억 달러로 고쳐 다시 알렸다.'}], NOW)
    assert len(N.take(L, 'fund', NOW)) == 1               # 고쳐지면 다시 온다
    put(L, 'news', [{'id': 'n:1', 'off': True}], NOW)
    assert N.take(L, 'fund', NOW)[0]['off'] and N.take(L, 'pb', NOW) == []                      # 받은 앱에만 거둔 것을 알린다


def test_use_needs_why():
    L = ledger()
    put(L, 'news', [NEWS], NOW)
    N.take(L, 'fund', NOW)
    for a in (('fund', 'n:1', 1, '반영', '', '이유'), ('fund', 'n:1', 1, '참고', '', ''), ('regime', 'n:1', 1, '참고', '', '이유'), ('fund', '없음', 1, '참고', '', '이유'), ('fund', 'n:1', 2, '참고', '', '이유'), ('pb', 'n:1', None, '참고', '', '받지 않음')):
        try:
            N.use(L, *a, NOW)
        except ValueError:
            continue
        raise AssertionError(a)


def test_versions():
    """받은 판에만 답한다. 거둔 것은 기한이 지났거나 받을 앱에서 빠져도 받았던 앱에 닿는다"""
    L = ledger()
    put(L, 'news', [{**NEWS, 'until': '2026-12-26'}], NOW)
    N.take(L, 'fund', NOW)
    put(L, 'news', [{**NEWS, 'why': '새 판', 'until': '2026-12-26'}], NOW)
    N.use(L, 'fund', 'n:1', 1, '참고', None, '첫 판만 봄', NOW)
    assert N.take(L, 'fund', NOW)[0]['rev'] == 2
    put(L, 'news', [{'id': 'n:1', 'off': True}], '2026-12-28T09:00:00+09:00')
    assert N.take(L, 'fund', '2026-12-28T09:00:00+09:00', on=['ZZZ'])[0]['off']
    L = ledger()
    put(L, 'news', [NEWS], NOW)
    N.take(L, 'fund', NOW)
    put(L, 'news', [{**NEWS, 'to': ['pb']}], NOW)
    assert N.take(L, 'fund', NOW)[0]['off'] and not N.take(L, 'pb', NOW)[0].get('off')
    late = '2027-03-10T09:00:00+09:00'                        # 오래돼 지워진 뒤 같은 이름이 다시 와도 판 번호가 이어진다
    put(L, 'news', [], late)
    assert not N.items(L)
    put(L, 'news', [NEWS], late)
    assert N.items(L)[0]['rev'] == 3


def test_table():
    L = ledger()
    put(L, 'news', [NEWS], NOW)
    row = lambda now=NOW: next(r for r in N.table(L, '/nowhere', now)['apps'] if r['app'] == 'fund')  # noqa: E731
    assert '한 번도 받지 않음' in row()['gap']
    N.take(L, 'fund', NOW)
    assert row()['took'] == 1 and any('답하지 않은' in g for g in row('2026-12-29T09:00:00+09:00')['gap'])
    N.use(L, 'fund', 'n:1', 1, '반영', '추정', '이유', NOW)
    N.use(L, 'fund', 'n:1', 1, '반영', '추정', '이유', NOW)
    assert len(N.rows(N.home(L, 'used', 'fund.jsonl'))) == 1        # 같은 답은 한 번만
    assert (row()['used'], row()['put']) == (1, 1) and not any('답하지' in g for g in row('2026-12-29T09:00:00+09:00')['gap'])
    put(L, 'news', [{**NEWS, 'why': '새 판'}], NOW)
    assert (row()['used'], row()['put']) == (0, 0)                  # 앞 판을 반영한 것은 새 판의 반영이 아니다


def test_read():
    """read 칸: 모양 검사, at·by만 바뀌면 판 그대로, ok·loc이 바뀌면 판이 오름, sha 없는 리포트는 확인 전"""
    L = ledger()
    R = {'id': 'x', 'sha': '0123456789abcdef', 'at': NOW, 'by': 'claude-b', 'ok': '코드'}
    for b in ({**R, 'sha': 'zz'}, {**R, 'ok': '예'}, {**R, 'more': 1}, 'x', {**R, 'id': ''}):
        assert 'read' in N.bad({**X, 'read': b}), b
    assert 'nums.loc' in N.bad({**X, 'nums': [{**X['nums'][0], 'loc': 5}]})
    put(L, 'reports', [X])
    assert N.take(L, 'top100', NOW)[0]['pre']                      # 옛 항목(read 없음)은 확인 전
    put(L, 'reports', [{**X, 'read': R}])
    assert N.items(L)[0]['rev'] == 2 and not N.take(L, 'top100', NOW)[0].get('pre')
    put(L, 'reports', [{**X, 'read': {**R, 'at': '2026-12-26T09:00:00+09:00', 'by': 'gpt'}}])
    assert N.items(L)[0]['rev'] == 2 and N.items(L)[0]['read']['by'] == 'gpt'
    put(L, 'reports', [{**X, 'read': {**R, 'ok': '아니오'}}])
    assert N.items(L)[0]['rev'] == 3 and N.take(L, 'top100', NOW, every=True)[0]['pre']
    put(L, 'reports', [{**X, 'read': {**R, 'ok': '아니오'}, 'nums': [{**X['nums'][0], 'loc': 'p2'}]}])
    assert N.items(L)[0]['rev'] == 4


def text(L, name, body):
    import gzip
    os.makedirs(f'{L}/reports/deep/src', exist_ok=True)
    with gzip.open(f'{L}/reports/deep/src/{name}.txt.gz', 'wt', encoding='utf-8') as f:
        f.write(body)


def test_open():
    """원문 앞뒤 400자만, loc이 있으면 그 쪽 먼저, 여러 곳이면 자리만, 장부 밖 자리는 읽지 않는다"""
    L = ledger()
    body = '[p 1]\n' + '가' * 900 + ' 매출 120억 달러 ' + '나' * 900 + '\n[p 2]\n다시 120억 달러, 1,200명, 3.5% 성장'
    text(L, 'c1', body)
    x = {**X, 'src': [{'name': '가 증권', 'ref': 'reports/cards/2026-12/c1.json'}]}
    put(L, 'reports', [x])
    o = N.peek(L, 'reports/r:1', '120')
    assert o['n'] == 2 and o['text'] is None and [a['page'] for a in o['at']] == [1, 2]
    put(L, 'reports', [{**x, 'nums': [{**X['nums'][0], 'loc': 'p2'}]}])
    o = N.peek(L, 'r:1', '120')
    assert o['n'] == 1 and o['page'] == 2 and '다시 120억' in o['text'] and len(o['text']) <= 800
    assert N.peek(L, 'r:1', '1200')['n'] == 1 and N.peek(L, 'r:1', '3.5')['n'] == 1 and N.peek(L, 'r:1', '12')['n'] == 0
    assert N.peek(L, 'r:1', '120')['changed'] is False
    put(L, 'reports', [{**x, 'id': 'r:2', 'src': [{'name': '가', 'ref': '../../etc/passwd.txt'}]}])
    assert N.peek(L, 'r:2', '120')['text'] is None and 'sha' not in N.peek(L, 'r:2', '120')


def test_recheck():
    """반영 많은 것과 무작위에서 골라 원문과 맞추고, --apply일 때만 틀린 것을 거둔다"""
    L = ledger()
    text(L, 'c1', '[p 1] 매출 120억 달러\n[p 2] 이익 30억 달러')
    good = {**X, 'src': [{'name': '가', 'ref': 'reports/cards/x/c1.json'}]}
    wrong = {**good, 'id': 'r:2', 'nums': [{'what': '매출', 'v': 125, 'u': '억 달러', 'period': 'FY2027'}]}
    page = {**good, 'id': 'r:3', 'nums': [{'what': '매출', 'v': 120, 'u': '억 달러', 'period': 'FY2027', 'loc': 'p2'}]}
    put(L, 'reports', [good, wrong, page, {**X, 'id': 'r:4'}])
    d = N.recheck(L, NOW)
    res = {r['id']: r['res'] for r in d['items']}
    assert res == {'r:1': '맞음', 'r:2': '틀림', 'r:3': '틀림', 'r:4': '원문 없음'} and not any(x.get('off') for x in N.items(L))
    N.write(N.home(L, 'out', 'reports.json'), {**N.load(N.home(L, 'out', 'reports.json')), 'today': {'ok': True, 'day': '2026-12-25'}})
    N.recheck(L, NOW, apply=True)
    assert N.load(N.home(L, 'out', 'reports.json'))['today'] == {'ok': True, 'day': '2026-12-25'}
    assert {x['id'] for x in N.items(L) if x.get('off')} == {'r:2', 'r:3'}
    assert os.path.exists(N.home(L, 'recheck', '2026-W52.json'))


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('통과', k)
