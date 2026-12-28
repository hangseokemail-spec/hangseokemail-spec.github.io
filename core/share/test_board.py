#!/usr/bin/env python3
"""python3 core/share/test_board.py — 지어낸 앱으로 모으기·받은함·받은 기록·끊김·비공개를 확인한다"""
import json
import os
import tempfile

import board as B
import givers as G

NOW = '2026-12-24T10:00:00+09:00'


def app(root, notes, asof='2026-12-23', **k):
    return dict(name=k.pop('name', root), way='', root=root, read=lambda h, x: (asof, notes), late=5, **k)


def world(**apps):
    B.GIVERS.clear()
    B.GIVERS.update(apps)


def base(d='up'):
    return dict(fund=app('실적', [('AAA', d, d, '값'), ('BBB', 'up', '사', '값')]), chart=app('주가', [('AAA', 'down', '팔', '흐름'), ('BBB', 'up', '사', '흐름')]), ta=app('주가', [('AAA', 'down', '팔', '선'), ('BBB', 'down', '팔', '선')]),
                pb=app('합친 답', [('AAA', 'up', '사', '합')], uses=('fund', 'ta'), mix=True), etf=app('운용사', [('AAA', None, '담음', '3개가 담음')]))


def make(tmp, now=NOW, extra=None):
    return B.build(tmp, extra or {}, now, out=os.path.join(tmp, 'core/share'))


def test_count(tmp):
    """뿌리가 같은 두 앱은 근거 하나로 묶고, 안에서 갈린 방향은 남긴다. 합친 답은 근거로 세지 않는다"""
    world(**base())
    d = make(tmp)
    by = B.about(d['notes'])
    assert B.opinions(by['AAA'], d['apps']) == {'실적': {'up'}, '주가': {'down'}}
    assert B.opinions(by['BBB'], d['apps']) == {'실적': {'up'}, '주가': {'up', 'down'}}
    assert B.split(by['AAA'], d['apps']) and B.split(by['BBB'], d['apps'])
    assert not B.split([n for n in by['BBB'] if n['app'] != 'fund'], d['apps']), '같은 근거끼리 갈린 것은 정반대로 세지 않는다'


def test_kind(tmp):
    """내 답이 재료로 들어간 앱은 반대로 세지 않고, 같은 근거를 달리 읽은 것과 다른 근거의 반대를 나눈다. 같은 쪽지는 한 번만"""
    world(**base())
    d = make(tmp)
    box = B.inbox('ta', d['apps'], d['notes'], NOW)
    kind = {(x['on'], o['app']): o['kind'] for x in box['opposite'] for o in x['others']}
    assert kind == {('AAA', 'fund'): '다른 근거', ('BBB', 'fund'): '다른 근거', ('BBB', 'chart'): '같은 근거'}, kind
    got = [(n['app'], n['on']) for k in ('market', 'sector', 'new', 'facts') for n in box[k]]
    assert ('etf', 'AAA') in got and len(got) == len(set(got)) and not any(a == 'ta' for a, _ in got)


def test_change(tmp):
    """말이 바뀐 날과 앞서 한 말, 고쳐진 사실이 남는다. 그대로면 날짜도 그대로. 지난번 뒤에 처음 나온 것도 새것으로 온다"""
    world(**base())
    make(tmp, '2026-12-23T10:00:00+09:00')
    w = base('down')
    w['chart'] = app('주가', [('AAA', 'down', '팔', '흐름 다른 숫자')], asof='2026-12-24')
    w['fund'] = app('실적', [('AAA', 'down', 'down', '값'), ('CCC', 'up', '사', '값')], asof='2026-12-24')
    w['etf'] = app('운용사', [('AAA', None, '담음', '4개가 담음')])
    world(**w)
    d = make(tmp)
    n = {(x['app'], x['on']): x for x in d['notes']}
    assert n['fund', 'AAA']['since'] == '2026-12-24' and n['fund', 'AAA']['was'] == 'up'
    assert n['chart', 'AAA']['since'] == '2026-12-23' and 'was' not in n['chart', 'AAA'] and n['chart', 'AAA']['at'].startswith('2026-12-23')
    assert n['etf', 'AAA']['fixed'] and d['apps']['chart']['gone'] == ['BBB']
    box = B.inbox('brief', d['apps'], d['notes'], NOW, since='2026-12-23T12:00:00+09:00')
    assert {(x['app'], x['on']) for x in box['new']} == {('fund', 'AAA'), ('fund', 'CCC'), ('etf', 'AAA')} and box['gone'] == {'chart': ['BBB'], 'fund': ['BBB']}


def test_renamed(tmp):
    """앱이 답의 이름만 바꾸면 새 소식으로 전하지 않는다"""
    keep = dict(B.GIVERS)
    B.GIVERS.clear()
    give = lambda k: dict(name='ㄱ', way='.', root='주가', late=5, renamed={'팔 때': '위험'}, read=lambda h, x: ('2026-12-23', [('AAA', 'down', k, k)]))  # noqa: E731
    try:
        B.GIVERS['a'] = give('위험')
        n = B.collect(tmp, {}, NOW, False, {'apps': {}, 'notes': [{'app': 'a', 'on': 'AAA', 'd': 'down', 'k': '팔 때', 'say': '팔 때', 'since': '2026-12-01', 'at': '2026-12-01T00:00:00+09:00'}]})[1][0]
        assert n['k'] == n['say'] == '위험' and n['at'].startswith('2026-12-01') and 'was' not in n, n
    finally:
        B.GIVERS.clear()
        B.GIVERS.update(keep)


def test_broken(tmp):
    """한 앱이 깨지거나 묵거나 날짜가 앞서도 나머지는 모이고, 그 의견은 세지 않는다. 전할 것이 없는 날은 고장이 아니다"""
    world(**base())
    make(tmp)
    w = base()
    w['fund'] = dict(w['fund'], read=lambda h, x: {}['없음'])
    w['ta'] = app('주가', [('AAA', 'down', '팔', '선')], asof='2026-12-01')
    w['chart'] = app('주가', [('AAA', 'down', '팔', '선')], asof='2027-01-01')
    w['pb'] = dict(w['pb'], read=lambda h, x: ('날짜 아님', []))
    w['etf'] = dict(w['etf'], read=lambda h, x: ('2026-12-24', []))
    world(**w)
    d = make(tmp)
    st = {k: a['state'] for k, a in d['apps'].items()}
    assert st == {'fund': '읽기 실패(KeyError)', 'chart': '날짜가 앞섬', 'ta': '늦음', 'pb': '읽기 실패(ValueError)', 'etf': '정상'}, st
    assert d['apps']['fund']['n'] == 2 and d['apps']['etf']['n'] == 0
    assert B.opinions(B.about(d['notes'])['AAA'], d['apps']) == {}
    bad, _ = quiet(tmp)
    assert {x['app'] for x in bad if x['kind'] == '안 냄'} == {'fund', 'ta', 'chart', 'pb'}


def test_old(tmp):
    """미국 종가로 만든 자료는 그다음 거래일 장이 끝나면 묵은 것으로 적는다. 휴장일과 주말은 건너뛴다"""
    assert G.until(B.HUB, '2026-12-21') == '2026-12-23T06:00+09:00'
    assert G.until(B.HUB, '2026-12-23') == '2026-12-25T03:00+09:00', '12월 24일은 일찍 끝난다'
    assert G.until(B.HUB, '2026-12-24') == '2026-12-29T06:00+09:00', '성탄절과 주말을 건너뛴다'
    w = {k: dict(v, us=True) for k, v in base().items() if k in ('fund', 'chart')}
    w['fund'] = dict(w['fund'], read=lambda h, x: ('2026-12-21', [('AAA', 'up', '사', '값')]))
    w['chart'] = dict(w['chart'], read=lambda h, x: ('2026-12-22', [('AAA', 'down', '팔', '흐름')]))
    world(**w)
    now = '2026-12-23T09:50:00+09:00'
    d = make(tmp, now)
    text = B.deep('AAA', d['apps'], d['notes'], now)
    assert '묵음' in text[0] and '묵음' not in text[1], text
    assert [x['app'] for x in quiet(tmp, now)[0] if x['kind'] == '묵음'] == ['fund']
    assert not [x for x in quiet(tmp, '2026-12-23T08:00:00+09:00')[0] if x['kind'] == '묵음'], '장이 끝나고 세 시간은 기다린다'


def quiet(tmp, now=NOW, readers=None, **k):
    """읽는 앱을 바꿔 끼우고 점검한다"""
    old = dict(B.READERS)
    B.READERS.clear()
    B.READERS.update(readers or {})
    try:
        return B.check(tmp, now, out=os.path.join(tmp, 'core/share'), **k)
    finally:
        B.READERS.clear()
        B.READERS.update(old)


def ledger(tmp):
    os.makedirs(os.path.join(tmp, 'ledger/wealth'), exist_ok=True)
    return os.path.join(tmp, 'ledger')


def stops(f):
    try:
        f()
    except SystemExit:
        return True
    raise AssertionError('막지 못함')


def everything(d):
    return ''.join(open(os.path.join(r, f), encoding='utf-8').read() for r, _, fs in os.walk(d) for f in fs)


def test_private(tmp):
    """비공개 쪽지는 공개 자리 어디에도 없고, 공개 글을 쓰는 앱에게는 장부를 줘도 보이지 않는다. 장부가 아닌 곳에는 쓰지 않는다"""
    w = base()
    w['research'] = app('리포트', [('MARKET', None, '비밀', '비밀글', ['비밀글 자세히'])], private=True)
    world(**w)
    make(tmp)
    led, old = ledger(tmp), B.HERE
    d = B.build(tmp, {'ledger': led}, NOW)
    assert [n['say'] for n in d['notes']] == ['비밀글'] and list(d['apps']) == ['research']
    stops(lambda: B.place(os.path.join(B.HUB, 'core')))
    stops(lambda: B.place(tmp))
    link = os.path.join(tmp, 'link')
    os.symlink(B.HUB, link)
    stops(lambda: B.place(link))
    B.HERE = os.path.join(tmp, 'core/share')
    try:
        mine = product(tmp)
        assert '비밀글' not in B.read(tmp, 'brief', [mine], led, NOW)
        deal = os.path.join(led, 'wealth/one.json')
        json.dump({'at': '2026-12-24T09:00+09:00', 'x': '내 계좌 이야기'}, open(deal, 'w'))
        assert '비밀글 자세히' in B.read(tmp, 'wealth', [deal], led, NOW) and '비밀글' not in B.look(tmp, ['MARKET'], None, NOW)
        B.answer('wealth', 'research', 'MARKET', '참고', '계좌 답', None, led, NOW)
        assert not any(x in everything(os.path.join(tmp, 'core')) for x in ('비밀글', '계좌')) and '계좌 답' in everything(os.path.join(led, 'share'))
        assert '내 계좌 이야기' not in everything(os.path.join(led, 'share')), '결과물은 지문만 남긴다'
    finally:
        B.HERE = old


def product(tmp, day='2026-12-24'):
    f = os.path.join(tmp, 'hold', day, 'brief.json')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump({'regime': '중립'}, open(f, 'w'))
    return f


def test_read(tmp):
    """결과물을 먼저 저장해야 열린다. 읽는 자리에서 새로 모으고, 답은 받은 쪽지에만 할 수 있다"""
    world(**base())
    make(tmp, '2026-12-23T19:00:00+09:00')
    old, B.HERE = B.HERE, os.path.join(tmp, 'core/share')
    try:
        stops(lambda: B.read(tmp, 'brief', [], None, NOW))
        stops(lambda: B.read(tmp, 'brief', [os.path.join(tmp, '없음.json')], None, NOW))
        stops(lambda: B.read(tmp, 'wealth', [product(tmp)], None, NOW))
        stops(lambda: B.answer('brief', 'fund', 'AAA', '참고', '왜', None, None, NOW))
        world(**base('down'))
        text = B.read(tmp, 'brief', [product(tmp)], None, NOW)
        assert '값 (2026-12-23 자료, 앞서는 up)' in text and '2026-12-24T10:00에 모음' in text, text
        row = B.rows(os.path.join(B.HERE, 'seen/brief.jsonl'))[-1]
        assert list(row['of']) == ['2026-12-24'] and row['got'] > 0
        for no in (('fund', 'AAA', '따라감', '왜', None), ('fund', 'ZZZ', '참고', '왜', None), ('fund', 'AAA', '참고', ' ', None), ('fund', 'AAA', '틀린곳찾음', '왜', None), ('brief', 'AAA', '참고', '왜', None)):
            stops(lambda: B.answer('brief', *no, None, NOW))
        B.answer('brief', 'fund', 'AAA', '다르게봄', '값보다 소식이 먼저', None, None, NOW)
        assert B.rows(os.path.join(B.HERE, 'answers/*.jsonl'))[-1]['of'] == ['2026-12-24']
    finally:
        B.HERE = old


def test_unread(tmp):
    """결과물 회차마다 받은 기록을 따로 본다. 어제 읽은 것으로 오늘을 때우지 못하고, 늦게 읽으면 늦었다고 남는다"""
    world(**base())
    make(tmp)
    r = lambda made: {'fund': dict(made=lambda h, x: made)}  # noqa: E731
    two = {'가': '2026-12-24T00:30+09:00', '나': '2026-12-24T01:30+09:00', '다': '2026-12-24T09:00+09:00', '옛': '2026-12-20T09:00+09:00'}
    seen = os.path.join(tmp, 'core/share/seen/fund.jsonl')
    B.add(seen, {'at': '2026-12-24T00:20:00+09:00', 'of': {'가': 'x'}})
    bad, got = quiet(tmp, readers=r(two))
    assert [x['product'] for x in bad] == ['나'] and got['fund']['products'] == {'가': '받음', '나': '안 받음', '다': '기다림'}
    B.add(seen, {'at': NOW, 'of': {'나': 'x'}})
    bad, got = quiet(tmp, readers=r(two))
    assert not bad and got['fund']['products']['나'] == '늦게 받음'
    for wrong in (None, '2026-12-26T07:00', '12/26 07:00'):
        assert [x['kind'] for x in quiet(tmp, readers=r({'라': wrong}))[0]] == ['결과물'], '시각을 못 읽으면 멈추지 않고 드러난다'
    with open(seen, 'a') as f:
        f.write('{"at": 잘린 줄')
    assert not quiet(tmp, readers=r(two))[0], '깨진 줄 하나로 멈추지 않는다'


def test_slots(tmp):
    """저녁에 모았어도 아침 회차가 빠지면 드러난다"""
    world(**base())
    make(tmp, '2026-12-24T19:00:30+09:00')
    runs = ['2026-12-23T09:50:10+09:00', '2026-12-23T19:00:10+09:00', '2026-12-24T19:00:30+09:00']
    bad = [x['why'] for x in quiet(tmp, '2026-12-24T21:30:00+09:00', runs=runs)[0]]
    assert bad == ['12/24 09:50 회차에 모으지 못함'], bad
    assert not quiet(tmp, '2026-12-24T21:30:00+09:00', runs=runs + ['2026-12-24T10:20:00+09:00'])[0]


def test_detail(tmp):
    """이유와 숫자까지 넘어간다. 앱이 하루 깨져도 지난 세부가 남고, 화면이 읽는 게시판에는 첫 이유 한 줄만 둔다"""
    w = base()
    w['fund'] = app('실적', [('AAA', 'up', '사', '값', ['예상 수익률 14%', '이익률 66%'])])
    world(**w)
    d, old = make(tmp), B.HERE
    raw = json.load(open(os.path.join(tmp, 'core/share/board.json')))
    n = next(x for x in raw['notes'] if x['app'] == 'fund')
    assert n['why'] == '예상 수익률 14%' and 'more' not in n
    w['fund'] = dict(w['fund'], read=lambda h, x: {}['없음'])
    world(**w)
    make(tmp)
    B.HERE = os.path.join(tmp, 'core/share')
    try:
        assert '이익률 66%' in B.look(tmp, ['AAA'], None, NOW) and '읽기 실패' in B.look(tmp, ['AAA'], None, NOW)
        assert '이익률 66%' in B.read(tmp, 'brief', [product(tmp)], None, NOW, ['AAA'])
        assert '말한 앱이 없음' in B.look(tmp, ['ZZZ'], None, NOW)
    finally:
        B.HERE = old


def test_same_slots():
    """점검이 아는 시각과 서버 작업표의 시각이 같다"""
    cron = {j['name']: j for j in json.load(open(os.path.join(B.HUB, 'core/runner/jobs.json')))['jobs']}['share-board']['cron']
    got = set()
    for c in cron:
        m, h, _, _, w = c.split()
        a, _, b = w.partition('-')
        got |= {((x - 1) % 7, int(h), int(m)) for x in (range(7) if w == '*' else range(int(a), int(b or a) + 1))}
    assert got == {(d, h, m) for dow, h, m in B.SLOTS + B.SPARE for d in dow}, got


def test_letter(tmp):
    """편지는 두 번째부터 하루 한 장에 모으고, 지나간 회차는 한 번만. 장부 회차의 편지는 장부에만"""
    w = base()
    w['fund'] = app('실적', [('AAA', 'up', '사', '값')], asof='2026-12-01')
    world(**w)
    make(tmp)
    bad, led = quiet(tmp)[0] + [{'kind': '안 받음', 'app': 'ta', 'product': '가', 'why': '지나간 회차'}], ledger(tmp)
    assert {x['app'] for x in bad} == {'fund', 'ta'}
    for box, k in (('core/signal/finance/inbox', None), ('ledger/mail/finance/in', led)):
        st = {}
        for at in (NOW, NOW, NOW, '2026-12-25T10:00:00+09:00', '2026-12-25T19:00:00+09:00'):
            st = B.letter(tmp, bad, st, at, k)
        fs = sorted(os.listdir(os.path.join(tmp, box)))
        assert len(fs) == 2 and ['지나간 회차' in open(os.path.join(tmp, box, f)).read() for f in fs] == [True, False], fs
    assert not os.path.exists(os.path.join(tmp, 'core/runner')), '남의 서버 작업은 건드리지 않는다'


def test_keep(tmp):
    """하루 한 줄만 남기고, 앱마다 자료 날짜를 따로 적는다"""
    world(**base())
    make(tmp)
    make(tmp)
    r = B.rows(os.path.join(tmp, 'core/share/log/*.jsonl'))
    assert len(r) == 1 and r[0]['alike'] == {'fund+chart': [1, 2], 'fund+ta': [0, 2], 'chart+ta': [1, 2], 'chart+pb': [0, 1]} and r[0]['apart'] == 2, r


def test_real():
    """진짜 앱 파일을 모두 읽을 수 있고, 레이더의 판정 칸은 읽지 않으며, 돈이 걸린 코드는 게시판을 읽지 않는다"""
    import importlib
    importlib.reload(G)
    for k, a in G.GIVERS.items():
        if k in ('guru', 'top100', 'research'):
            continue
        got = a['read'](B.HUB, {})
        assert got and got[1], k
        assert all(len(n) in (4, 5) and n[1] in ('up', 'mid', 'down', None) and n[3] for n in got[1]), k
        assert set(a.get('uses', ())) <= set(G.GIVERS) and k not in G.uses(k)
        if k == 'fund':                                           # 저울이 셈한 회사에는 예상 수익률이 있어야 한다. 앱이 문구를 바꾸면(12/24 '해마다'→'매년') 숫자 줄이 말없이 빠진다
            assert any('예상 수익률' in m for n in got[1] for m in n[4]), '저울의 예상 수익률을 못 읽음'
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, 'radar'))
        json.dump({'built': '2026-12-23', 'items': [{'t': 'AAA', 'call_date': '2026-12-20', 'verdict': {'line': '잠긴 판정', 'why': ['잠긴 판정']}, 'changed': []}]}, open(os.path.join(t, 'radar/handoff.json'), 'w'))
        assert G.radar(t, {}) == ('2026-12-23', [])
    import drill
    assert set(drill.changes(B.HUB)) | {'guru', 'top100', 'research'} == set(G.GIVERS), '새 앱을 1주 점검에 더하지 않음'
    for r, _, fs in os.walk(os.path.join(B.HUB, 'core/wealth')):
        for f in fs:
            if f.endswith(('.py', '.js')) and f not in ('acct_watch.py', 'acct_signs.py', 'scout.py') and not f.startswith('test_'):          # 후보 찾기와 회의 신호. 계좌별 추천은 다른 앱의 답이 바뀐 것을 알고 회의를 열 뿐, 답은 회의가 따로 낸다
                assert 'core/share' not in open(os.path.join(r, f), encoding='utf-8').read(), f


if __name__ == '__main__':
    real = dict(B.GIVERS)
    for name, f in [(k, v) for k, v in globals().copy().items() if k.startswith('test_')]:
        if f.__code__.co_argcount:
            with tempfile.TemporaryDirectory() as tmp:
                f(tmp)
        else:
            f()
        print('통과', name, '·', (f.__doc__ or '').split('\n')[0])
    B.GIVERS.clear()
    B.GIVERS.update(real)
