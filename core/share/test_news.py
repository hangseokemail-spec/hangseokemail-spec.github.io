#!/usr/bin/env python3
"""python3 core/share/test_news.py — 지어낸 글과 지어낸 답으로 묶기, 세기, 답 검사, 되풀이, 멈춤을 확인한다. AI는 부르지 않는다"""
import json
import os
import re
import tempfile

import news as N

NAMES = {'AAA': ('에이전자', 'Aaa Electronics'), 'BBB': ('비비제약', 'Bbb Pharma'), 'CCC': ('씨씨은행', 'Ccc Bank')}
NOW = '2026-12-24T09:00:00+09:00'


def finder(names):
    return lambda s: {t for t, (ko, _) in names.items() if ko in s or re.search(rf'\b{t}\b', s)}


def same(s):
    return re.sub(r'\W', '', s)[:80]


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'), ensure_ascii=False)


def raw(L, day, *xs):
    put(f'{L}/digest/clean/{day}-am/index.json', {f'tg{i}': {'src': 'tg', 'ch': c, 'time': f'{day} 03:0{i}', 'text': t, 'link': f'https://t.me/{c}/{i}', 'url': u} for i, (c, t, u) in enumerate(xs)})


def cards(L, day, *cs):
    put(f'{L}/digest/day/{day}/am.json', {'made_at': f'{day}T05:50:00+09:00', 'cards': [{'event_id': f'cl:{day}:{i}', 'claim': c, 'syms': y, 'src': [{'name': n, 'url': u} for n, u in s], 'members': m} for i, (c, y, s, m) in enumerate(cs)]})


class AI:
    """미리 정한 답을 차례로. 물은 글을 남긴다"""
    def __init__(self, *a):
        self.a, self.q = list(a), []

    def __call__(self, step, system, user):
        if step == '훑기':                                     # 따로 보지 않으면 모두 읽는다
            self.g = user
            return json.dumps({'read': getattr(self, 'read', list(range(1, 200)))})
        self.q.append((step, user))
        x = self.a.pop(0)
        if step == '가리기' and isinstance(x, list):              # 따로 적지 않으면 나머지 글은 모두 건너뛴 것으로
            x = {'stories': x, 'skip': list(range(1, 50))}
        if isinstance(x, Exception):
            raise x
        return json.dumps(x, ensure_ascii=False)


def go(L, ai, now=NOW, events=lambda k, s: [], ua='x', get=lambda u, ua, codes: 'Item 본문'):
    return N.run(L, now, out=f'{L}/share', ask=ai, events=events, names=NAMES, finder=finder, same=same, ua=ua, get=get)


def first(**k):
    return {'items': [1], 'on': ['AAA'], 'line': '에이전자가 전망을 낮췄다', 'kind': '전망', 'big': '바로', 'sure': '보도', 'dir': '나쁨', 'fact_day': '2026-12-23', 'origin': ['로이터'], 'same_as': None, 'why': '이익이 줄어듦', **k}


def ok(i, **k):
    return {'id': i, 'keep': True, 'on': ['AAA'], 'big': '바로', 'sure': '보도', 'dir': '나쁨', 'line': '에이전자가 전망을 낮췄다', 'why': '매출의 큰 몫', **k}


def test_once(L):
    """같은 기사를 세 방이 옮기면 뿌리 하나, 방 셋. 다시 돌려도 다시 묻지 않는다"""
    t = '로이터에 따르면 에이전자가 전망을 낮췄다'
    raw(L, '2026-12-24', ('방1', t, 'https://reuters.com/a'), ('방2', t + ' 큰일', 'https://reuters.com/a?utm_source=x'), ('방3', t, ''), ('방4', '비비제약 이야기', ''))
    ai = AI([first(items=[2])], [ok('s1')])
    d, new, _ = go(L, ai)
    s = d['stories'][0]
    assert new == 4 and ai.q[0][1].count('로이터에 따르면') == 1, '옮긴 글은 한 번만 묻는다'
    assert (s['roots'], s['rooms_n'], s['checked'], s['big']) == (1, 3, True, '바로') and s['src'][0]['url']
    assert d['count']['2026-12-24']['바로'] == 1
    ai = AI()
    d2, new, _ = go(L, ai, '2026-12-24T10:00:00+09:00')
    assert new == 0 and ai.q == [] and d2['stories'][0]['n'] == s['n'] and d2['seq'] == d['seq']


def test_cards(L):
    """소화 카드끼리는 같은 기사를 근거로 들어도 합치지 않고, 카드에 든 원문은 따로 묻지 않는다"""
    raw(L, '2026-12-24', ('방1', '에이전자 소식', ''), ('방2', '비비제약 소식', 'https://x.org/1'))
    cards(L, '2026-12-24', ('에이전자가 공장을 닫았다', ['AAA'], [('어느신문', 'https://x.org/1')], ['tg0']), ('비비제약이 허가를 받았다', ['BBB'], [('어느신문', 'https://x.org/1')], []))
    ai = AI([])
    go(L, ai)
    q = ai.q[0][1]
    assert '1. ' in q and '2. ' in q and '3. ' not in q and '에이전자 소식' not in q


def test_verify(L):
    """원문에 없는 회사, 숫자, 출처는 지우고, 근거 없는 '확인'은 낮춘다"""
    raw(L, '2026-12-24', ('방1', '에이전자가 직원을 300명 줄인다는 말이 돈다', ''))
    bad = [first(on=['AAA', 'CCC', 'ZZZ'], line='에이전자가 직원 9,000명을 줄인다', sure='확인', origin=['블룸버그']), first(on=['BBB']), first(items=[9])]
    d, _, dropped = go(L, AI(bad, bad, bad, [ok('s1', sure='확인', line='에이전자 직원 7,000명 감축')]))
    s = d['stories'][0]
    assert s['on'] == ['AAA'] and dropped == 6 and len(d['stories']) == 1
    assert '9,000' not in s['line'] and '300명' in s['line'], '없는 숫자를 쓴 문장은 원문으로 바꾼다'
    assert s['sure'] == '소문' and s['origins'] == [], '두 번째 확인도 확실함을 올리지 못한다'
    assert d['count']['2026-12-24'] == {'바로': 0, '바로(소문)': 1, '토요일': 0, '참고': 0}


def test_grow(L):
    """소문이 보도로 바뀌면 같은 이야기의 rev와 n이 오르고 다시 확인한다. 달라진 것이 없으면 그대로"""
    raw(L, '2026-12-23', ('방1', '에이전자 매각설', ''))
    d, *_ = go(L, AI([first(sure='소문', origin=[], line='에이전자 매각설', kind='인수')], [ok('s1', sure='소문', line='에이전자 매각설')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방2', '로이터: 에이전자 매각 합의', 'https://reuters.com/b'))
    ai = AI([first(same_as='s1', line='에이전자 매각 합의', kind='인수')], [ok('s1', line='에이전자 매각 합의')])
    d, *_ = go(L, ai)
    s, = d['stories']
    assert 's1 · AAA · 에이전자 매각설 (소문' in ai.q[0][1] and len(ai.q) == 2
    assert (s['rev'], s['n'], s['sure'], s['line'], s['first_at'][:10]) == (3, 3, '보도', '에이전자 매각 합의', '2026-12-23')
    raw(L, '2026-12-25', ('방3', '블룸버그도 에이전자 매각 합의 전함', ''))
    d, *_ = go(L, AI([first(same_as='s1', origin=['블룸버그'], line='에이전자 매각 합의')]), '2026-12-25T09:00:00+09:00')
    assert (d['stories'][0]['rev'], d['seq'], d['stories'][0]['roots']) == (3, 3, 2), '뿌리만 늘고 새 신호는 아니다'


def test_doubt(L):
    """두 번째 확인에서 아니라고 하면 '바로'에서 내린다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    d, *_ = go(L, AI([first()], [{'id': 's1', 'keep': False, 'why': '이름이 비슷한 다른 회사'}]))
    assert d['stories'][0]['big'] == '참고' and d['stories'][0]['checked']


def test_stop(L):
    """AI가 멈추면 못 읽은 글을 본 것으로 치지 않고, 정상이 아니라고 적고, 다음 회차에 이어 간다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    d, *_ = go(L, AI(RuntimeError('한도')))
    assert d['stories'] == [] and not d['feeds']['judge']['ok'] and d['feeds']['judge']['stop'] and 'RuntimeError' in d['feeds']['judge']['bad']
    d, *_ = go(L, AI([first()], RuntimeError('한도')))
    assert d['stories'][0]['checked'] is False and not d['feeds']['judge']['ok'], '확인 못 한 바로는 확인 전으로 남는다'
    n = d['seq']
    d, *_ = go(L, AI([ok('s1')]), '2026-12-24T10:00:00+09:00')
    assert d['stories'][0]['checked'] and d['feeds']['judge']['ok'] and d['stories'][0]['n'] == n + 1, '확인이 늦게 끝나면 새 번호로 다시 넘긴다'


def test_skip(L):
    """AI가 답에서 빠뜨린 글은 다시 묻고, 세 번 물어도 없으면 못 읽은 글로 적는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''), ('방2', '비비제약 소식', ''))
    for h in (9, 10, 11):
        ai = AI({'stories': [], 'skip': [1] if h == 9 else []})
        d, *_ = go(L, ai, f'2026-12-24T{h:02d}:00:00+09:00')
        assert not d['feeds']['judge']['ok']
        assert ('2. ' in ai.q[0][1]) == (h == 9), '답한 글은 다시 묻지 않는다'
    d, new, _ = go(L, AI(), '2026-12-24T12:00:00+09:00')
    assert '끝내 읽지 못한 글 1건' in d['feeds']['judge']['bad'] and new == 0


def test_doubt_later(L):
    """확인된 이야기에 반대 소문이 붙어도 문장과 확실함은 그대로 두고 의심만 적어 새 번호를 준다. 취소 보도는 다시 확인한다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 매각 합의', ''))
    go(L, AI([first(line='에이전자 매각 합의', dir='좋음')], [ok('s1', line='에이전자 매각 합의', dir='좋음')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방2', '에이전자 매각이 깨졌다는 말', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 매각이 깨졌다는 말', sure='소문', origin=[], dir='나쁨')]))
    s, = d['stories']
    assert (s['line'], s['sure'], s['n'], s['checked'], s['doubt']['sure']) == ('에이전자 매각 합의', '보도', 3, True, '소문')
    raw(L, '2026-12-25', ('방1', '로이터: 에이전자 매각 무산', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 매각 무산', cancel=True, dir='나쁨')], [ok('s1', line='에이전자 매각 무산', cancel=True)]), '2026-12-25T09:00:00+09:00')
    s, = d['stories']
    assert s['cancel'] and s['checked'] and s['line'] == '에이전자 매각 무산' and s['n'] == 4


def test_crash(L):
    """이야기는 적고 상태를 못 적은 채 멈춰도 같은 글로 이야기를 또 만들지 않는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    go(L, AI([first()], [ok('s1')]))
    os.remove(f'{L}/share/news_state.json')
    d, new, _ = go(L, AI(), '2026-12-24T10:00:00+09:00')
    assert new == 0 and len(d['stories']) == 1


def test_card_out(L):
    """회사가 없는 카드에 묶인 원문은 따로 읽는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 공장 화재', ''))
    cards(L, '2026-12-24', ('아시아 공장에 불이 났다', [], [], ['tg0']))
    ai = AI([])
    go(L, ai)
    assert '에이전자 공장 화재' in ai.q[0][1]


def test_feeds(L):
    """원천이 멈추면 그 이름으로 적는다. 뉴스와 공시는 목표 주가 같은 제목을 빼고 읽는다"""
    raw(L, '2026-12-21', ('방1', '옛글 에이전자', ''))
    ev = {'alpaca_news': [{'id': 'w1', 'known_at': '2026-12-23T20:00:00Z', 'syms': ['AAA'], 'title': 'Aaa Price Target Raised', 'metrics': {}}, {'id': 'w2', 'known_at': '2026-12-23T21:00:00Z', 'syms': ['AAA'], 'title': 'Aaa to buy Bbb', 'url': 'https://benzinga.com/1', 'metrics': {'source': 'benzinga'}}],
          '8k': [{'id': 'k1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['BBB'], 'url': 'https://www.sec.gov/x', 'metrics': {'items': '5.02,9.01'}}, {'id': 'k2', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['BBB'], 'metrics': {'items': '5.07'}}], '8k_earnings': [{'id': 'k3', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['CCC'], 'metrics': {'items': '2.02,3.02'}}]}
    ai = AI([])
    d, new, _ = go(L, ai, events=lambda k, s: ev.get(k, []))
    f = d['feeds']
    assert not f['am']['ok'] and not f['tg']['ok'] and f['wire']['ok'] and f['sec']['ok'] and f['wire']['n'] == 1 and f['sec']['n'] == 2
    assert 'Price Target' not in ai.q[0][1] and '이사·임원 변동' in ai.q[0][1]


def test_paper(L):
    """되돌려 볼 때 물음을 파일로 남기고, 답을 넣으면 같은 자리에서 이어진다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    box, n = f'{L}/box', 0
    for a in ([first()], [ok('s1')]):
        try:
            go(L, N.paper(box))
            raise AssertionError
        except N.Wait as e:
            put(str(e), {'stories': a, 'skip': []} if n == 0 else a)
            n += 1
    d, *_ = N.run(L, NOW, out=f'{L}/share', ask=N.paper(box), replay=True, events=lambda k, s: [], names=NAMES, finder=finder, same=same)
    assert n == 2 and d['stories'][0]['checked']


def test_second(L):
    """두 번째 답이 비었거나 판단을 미루면 확인된 것으로 치지 않는다. 같은 일을 둘로 적었으면 합친다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 매각', ''), ('방2', '블룸버그: 에이전자 팔린다', ''))
    two = [first(items=[2], line='에이전자 매각'), first(items=[1], line='에이전자 팔린다', origin=['블룸버그'])]
    d, *_ = go(L, AI(two, [{'id': 's1'}, {'id': 's2', 'keep': None}]))
    assert [s['checked'] for s in d['stories']] == [False, False] and not d['feeds']['judge']['ok'] and not d['feeds']['judge']['stop']
    d, *_ = go(L, AI([ok('s1', line='에이전자 매각'), ok('s2', dup='s1')]), '2026-12-24T10:00:00+09:00')
    a, b = sorted(d['stories'], key=lambda s: s['id'])
    assert a['big'] == '바로' and a['roots'] == 2 and b['out'] and b['dup'] == 's1' and d['count']['2026-12-24']['바로'] == 1


def test_words(L):
    """숫자는 단위까지 보고, 출처 이름은 낱말째로 본다"""
    assert not N.nums('매출 30억 달러, 5% 증가') - N.nums('$3 billion revenue, up 5 percent')
    assert N.nums('매출 30% 증가') - N.nums('매출 30억, 이익 5% 증가')
    assert N.nums('30조 달러') - N.nums('$3 billion') and N.nums('1조 2,000억') == N.nums('$1.2 trillion') and N.nums('3천 5백만') == N.nums('35 million') == N.nums('3,500만')
    assert not N.known('SEC', 'the sector is') and N.known('SEC', 'the sec said') and N.norm('www.reuters.com') == '로이터'
    assert not N.OFFICIAL.search('news.einfomax.co.kr') and N.OFFICIAL.search('sec.gov') and N.OFFICIAL.search('investor.aaa.com')
    assert N.NOISE.search('Aaa Cuts Guidance, Reiterates EPS') and N.EVENT.search('Aaa Cuts Guidance')


def test_later(L):
    """AI가 닷새 멈췄다가 돌아와도 그사이 글을 읽는다. 아직 오지 않은 시각의 글은 읽지 않는다"""
    raw(L, '2026-12-19', ('방1', '로이터: 에이전자 첫 소식', ''))
    go(L, AI(RuntimeError('한도')), '2026-12-19T09:00:00+09:00')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 새 소식', ''))
    ai = AI([])
    d, *_ = go(L, ai)
    assert '첫 소식' in ai.q[0][1] and '새 소식' in ai.q[0][1] and d['feeds']['judge']['ok']


def test_public(L):
    """방에서 온 글로 쓴 문장은 누구나 볼 수 있는 기사 주소가 붙어 있어도 공개하지 않는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', 'https://reuters.com/a'), ('방2', '한경: 비비제약 소식', 'https://www.hankyung.com/a'))
    d, *_ = go(L, AI([first(items=[1], big='토요일', on=['AAA', 'BBB']), first(items=[2], big='토요일', on=['AAA', 'BBB'])]))
    assert {s['on'][0]: s['open'] for s in d['stories']} == {'AAA': False, 'BBB': False}


def test_card_changed(L):
    """고쳐진 카드를 읽기 전에 멈추면 다음 회차에 다시 읽는다"""
    card = lambda t: cards(L, '2026-12-24', (t, ['AAA'], [('로이터', 'https://reuters.com/a')], []))
    card('에이전자가 공장을 닫는다')
    go(L, AI([]))
    card('에이전자가 공장을 닫지 않기로 했다')
    go(L, AI(RuntimeError('한도')), '2026-12-24T10:00:00+09:00')
    ai = AI([])
    d, new, _ = go(L, ai, '2026-12-24T11:00:00+09:00')
    assert new == 1 and '닫지 않기로' in ai.q[0][1] and d['feeds']['judge']['ok']
    assert go(L, AI(), '2026-12-24T12:00:00+09:00')[1] == 0


def test_wrong_cancel(L):
    """취소가 다른 일이었다고 확인되면 앞 이야기는 그대로다. 확인을 미루면 앞 이야기를 두고 다음에 다시 묻는다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 100억 달러 계약', ''))
    d, *_ = go(L, AI([first(line='에이전자 100억 달러 계약', dir='좋음')], [ok('s1', line='에이전자 100억 달러 계약', dir='좋음')]), '2026-12-23T09:00:00+09:00')
    was = d['stories'][0]
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 계약 취소', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 계약 취소', cancel=True)], [{'id': 's1', 'keep': None}]))
    s, = d['stories']
    assert (s['line'], s['checked'], s['n']) == (was['line'], True, was['n']) and s['next'] and not d['feeds']['judge']['ok']
    ai = AI([{'id': 's1', 'keep': False}])
    d, *_ = go(L, ai, '2026-12-24T10:00:00+09:00')
    s, = d['stories']
    assert '지금 적힌 것' in ai.q[0][1] and 'next' not in s and not s.get('out') and s['line'] == was['line'] and d['feeds']['judge']['ok'], '미뤘던 이야기가 끝나면 정상으로 돌아온다'


def test_fixed(L):
    """금액이 정정되면 새 번호로 고치고, 표현만 바뀌면 그대로 둔다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 100억 달러 계약', ''))
    go(L, AI([first(line='에이전자 100억 달러 계약', big='토요일')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 $10 billion 계약 맺어', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자가 100억 달러 계약을 맺었다', big='토요일')]))
    assert d['stories'][0]['n'] == 1
    raw(L, '2026-12-25', ('방1', '로이터: 정정, 에이전자 계약은 $6 billion', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 계약은 60억 달러', big='토요일')]), '2026-12-25T09:00:00+09:00')
    assert (d['stories'][0]['n'], d['stories'][0]['line']) == (2, '에이전자 계약은 60억 달러')


def test_dup_strong(L):
    """합칠 때 더 센 내용이 남는다. 서로를 같은 일이라고 짚어도 하나는 남는다"""
    raw(L, '2026-12-23', ('방1', '에이전자 매각설', ''))
    go(L, AI([first(line='에이전자 매각설', big='토요일', sure='소문', origin=[])]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 매각 합의', ''))
    d, *_ = go(L, AI([first(line='에이전자 매각 합의')], [ok('s2', line='에이전자 매각 합의', dup='s1')]))
    a, b = sorted(d['stories'], key=lambda s: s['id'])
    assert (a['line'], a['big'], a['sure'], a['n']) == ('에이전자 매각 합의', '바로', '보도', 3) and b['out'] and b['dup'] == 's1'
    raw(L, '2026-12-25', ('방1', '로이터: 에이전자 소송', ''), ('방2', '블룸버그: 에이전자 피소', ''))
    d, *_ = go(L, AI([first(items=[1], line='에이전자 소송', origin=[]), first(items=[2], line='에이전자 피소', origin=[])], [ok('s5', dup='s6'), ok('s6', dup='s5')]), '2026-12-25T09:00:00+09:00')
    assert sorted(bool(s.get('out')) for s in d['stories'] if s['id'] in ('s5', 's6')) == [False, True]


def test_other_company(L):
    """두 번째 답이 원문에 없는 회사를 적으면 확인된 것으로 치지 않는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    d, *_ = go(L, AI([first()], [ok('s1', on=['BBB'])]))
    assert not d['stories'][0]['checked'] and d['stories'][0]['on'] == ['AAA']


def test_two_in_one(L):
    """한 글의 두 일 가운데 하나를 쓸 수 없게 답했으면 둘 다 넣지 않고 바로 다시 묻는다. 세 번째에는 쓸 수 있는 것만 넣고 못 읽은 글로 적는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 계약 해지, 재무책임자 사임', ''))
    one, bad, two = first(line='에이전자 계약 해지', big='토요일'), first(on=['CCC'], line='사임'), first(line='에이전자 재무책임자 사임', big='토요일')
    d, *_ = go(L, AI([one, bad], [one, two]))
    assert [s['line'] for s in d['stories']] == [one['line'], two['line']] and d['feeds']['judge']['ok']
    os.remove(f'{L}/share/news.json')
    os.remove(f'{L}/share/news_state.json')
    d, *_ = go(L, AI([one, bad], [one, bad], [one, bad]))
    assert [s['line'] for s in d['stories']] == [one['line']] and not d['feeds']['judge']['ok']


def test_weak_src(L):
    """소문을 옮긴 공개 글이 붙어도 유료 기사만 있는 이야기가 공개되지 않는다"""
    raw(L, '2026-12-23', ('방1', 'WSJ: 에이전자 소식', 'https://wsj.com/a'))
    go(L, AI([first(origin=['WSJ'], big='토요일')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방2', '에이전자 소식이라더라', 'https://someblog.org/a'))
    d, *_ = go(L, AI([first(same_as='s1', sure='소문', origin=[], big='토요일')]))
    s, = d['stories']
    assert not s['open'] and s['roots'] == 1 and s['n'] == 1 and s['rooms_n'] == 2


def test_proof(L):
    """그 일을 발표한 공식 자료를 짚었을 때만 확인이다"""
    u = 'https://investor.aaa.com/deal'
    raw(L, '2026-12-24', ('방1', '에이전자 발표: 공장 매각', u), ('방2', '비비제약 인수설', 'https://investor.zzz.com/x'))
    ai = AI([first(items=[2], line='에이전자 공장 매각', big='토요일', sure='확인', proof=['2-1']), first(items=[2], line='에이전자 매각', big='토요일', sure='확인'), first(items=[1], on=['BBB'], line='비비제약 인수설', big='토요일', sure='확인', proof=['1-1'])])
    d, *_ = go(L, ai)
    assert '2-1 ' + u in ai.q[0][1] and {s['line']: s['sure'] for s in d['stories']} == {'에이전자 공장 매각': '확인', '에이전자 매각': '보도', '비비제약 인수설': '보도'}


def test_filing(L):
    """공시에서 필요한 항목의 본문만 고르게 가져온다"""
    s = 'Item 2.02 Results ' + 'x ' * 3000 + 'Item 5.02 Departure of the CFO, effective today. Item 9.01 Exhibits'
    assert N.sections(s, ['5.02']).startswith('Item 5.02 Departure of the CFO') and 'Exhibits' not in N.sections(s, ['5.02'])
    assert N.DEAL.search('Shares Are Trading Higher After Company Wins $2 Billion Contract') and N.DEAL.search('Aaa Announces Public Offering')


def test_queue(L):
    """확인을 기다리는 정정이 둘이면 차례로 확인한다. 하나가 아니라고 해도 다른 하나는 남는다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 100억 원 계약', ''))
    go(L, AI([first(line='에이전자 100억 원 계약')], [ok('s1', line='에이전자 100억 원 계약')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 계약 80억 원으로 정정', ''), ('방2', '블룸버그: 에이전자 계약 90억 원', ''))
    two = [first(items=[2], same_as='s1', line='에이전자 계약 80억 원으로 정정'), first(items=[1], same_as='s1', line='에이전자 계약 90억 원', origin=['블룸버그'])]
    ai = AI(two, [ok('s1', line='에이전자 계약 80억 원으로 정정')], [{'id': 's1', 'keep': False}])
    d, *_ = go(L, ai)
    s, = d['stories']
    assert s['line'] == '에이전자 계약 80억 원으로 정정' and 'next' not in s and '90억' not in ai.q[1][1] and d['feeds']['judge']['ok']


def test_dup_wait(L):
    """합칠 쪽이 확인 전이면 기다린다. 그쪽이 큰일이 아니었어도 확인을 통과한 이야기는 남는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 매각', ''), ('방2', '블룸버그: 에이전자 팔린다', ''))
    go(L, AI([first(items=[2], line='에이전자 매각'), first(items=[1], line='에이전자 팔린다', origin=['블룸버그'])], [{'id': 's1', 'keep': None}, ok('s2', dup='s1', line='에이전자 팔린다')]))
    d, *_ = go(L, AI([{'id': 's1', 'keep': False}, ok('s2', dup='s1', line='에이전자 팔린다')]), '2026-12-24T10:00:00+09:00')
    assert [s['line'] for s in d['stories'] if not s.get('out')] == ['에이전자 팔린다'] and d['feeds']['judge']['ok']


def test_dup_next(L):
    """고치려던 내용만 다른 이야기의 일이면 앞 이야기는 남고, 이야기 전체가 같으면 하나로 합친다"""
    for whole in (False, True):
        for f in ('news.json', 'news_state.json'):
            if os.path.exists(f'{L}/share/{f}'):
                os.remove(f'{L}/share/{f}')
        raw(L, '2026-12-23', ('방1', '로이터: 에이전자 100억 원 계약', ''), ('방2', '로이터: 에이전자 소송', ''))
        go(L, AI([first(items=[2], line='에이전자 100억 원 계약'), first(items=[1], line='에이전자 소송')], [ok('s1', line='에이전자 100억 원 계약'), ok('s2', line='에이전자 소송')]), '2026-12-23T09:00:00+09:00')
        raw(L, '2026-12-24', ('방1', '로이터: 에이전자 계약 80억 원으로 정정', ''))
        d, *_ = go(L, AI([first(same_as='s2', line='에이전자 계약 80억 원으로 정정')], [ok('s2', dup='s1', whole=whole, line='에이전자 계약 80억 원으로 정정')]))
        live = {s['id']: s['line'] for s in d['stories'] if not s.get('out')}
        assert live == {'s1': '에이전자 계약 80억 원으로 정정', **({} if whole else {'s2': '에이전자 소송'})}


def test_strict(L):
    """날짜의 숫자, 반대 부호, 다른 회사의 발표는 근거가 되지 않는다. 금액 정정은 앞 금액을 함께 적어도 알아본다"""
    assert not N.fits('직원 24명 감축', '직원 감축', '2026-12-24') and N.fits('12월 24일 직원 감축', '직원 감축', '2026-12-24')
    assert not N.fits('매출 +5%', '매출 -5%') and N.fits('매출 5% 감소', '매출 -5%') and N.fits('3-5% 성장', '3-5% 성장')
    assert N.ours('https://investor.aaa.com/x', ['AAA', 'BBB'], NAMES) == ['AAA'] and not N.ours('https://ir.aaa.example.com/x', ['AAA'], NAMES)
    s = {'line': '계약액 10억 원', 'dir': '좋음', 'fact_day': None, 'big': '바로', 'sure': '보도', 'on': ['AAA']}
    assert N.weigh(s, {**s, 'line': '계약액을 10억 원에서 8억 원으로 정정', 'cancel': False, 'raw': False, 'copied': True})[2]
    assert N.copied('에이전자가 어제 저녁 늦게 공장을 모두 닫는다고 밝혔다', ['속보) 에이전자가 어제 저녁 늦게 공장을 모두 닫는다고 밝혔다.'])
    raw(L, '2026-12-24', ('방1', '에이전자 발표, 비비제약 인수', 'https://investor.aaa.com/deal'))
    d, *_ = go(L, AI([first(sure='확인', proof=['1-1'], line='에이전자 인수 발표')], [ok('s1', on=['BBB'], sure='확인', line='비비제약 인수')]))
    assert (d['stories'][0]['on'], d['stories'][0]['sure']) == (['BBB'], '보도')


def test_no_filing(L):
    """공시 원문을 받지 못했으면 확인이 되지 않고, 정상으로 적지도 않는다"""
    ev = lambda k, s: [{'id': 'k1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['AAA'], 'title': '에이전자', 'url': 'https://www.sec.gov/x', 'metrics': {'items': '5.02'}}] if k == '8k' else []  # noqa: E731
    a = first(sure='확인', big='토요일', line='에이전자 임원 변동', proof=['1-1'], origin=['SEC'])
    for h, ai in ((9, AI()), (10, AI()), (11, AI([a]))):
        d, *_ = go(L, ai, f'2026-12-24T{h:02d}:00:00+09:00', events=ev, ua=None)
        assert not d['feeds']['sec']['ok'] and not d['feeds']['judge']['ok'] and ai.a == []
    assert d['stories'][0]['sure'] == '보도'
    os.remove(f'{L}/share/news.json')
    os.remove(f'{L}/share/news_state.json')
    d, *_ = go(L, AI([a]), events=ev)
    assert d['stories'][0]['sure'] == '확인' and d['stories'][0]['open'], '공시만 읽고 쓴 확인된 이야기는 공개해도 된다'


def test_open_src(L):
    """공개 뉴스로 쓴 이야기에 방 글이 붙어도 방 주소는 출처에 섞이지 않는다. 방 글로 문장을 고치면 비공개가 된다"""
    ev = lambda k, s: [{'id': 'w1', 'known_at': '2026-12-22T22:00:00Z', 'syms': ['AAA'], 'title': '에이전자 100억 원 계약', 'url': 'https://benzinga.com/a', 'metrics': {'source': 'benzinga'}}] if k == 'alpaca_news' else []  # noqa: E731
    d, *_ = go(L, AI([first(line='에이전자 100억 원 계약', big='토요일', origin=['benzinga'])]), '2026-12-23T09:00:00+09:00', events=ev)
    assert d['stories'][0]['open']
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 100억 원 계약', 'https://private.example.com/x'))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 100억 원 계약', big='토요일')]), events=ev)
    s, = d['stories']
    assert s['open'] and [x['url'] for x in s['src']] == ['https://benzinga.com/a'] and s['rooms_n'] == 1
    raw(L, '2026-12-25', ('방1', '로이터: 에이전자 80억 원 계약', ''))
    d, *_ = go(L, AI([first(same_as='s1', line='에이전자 80억 원 계약', big='토요일')]), '2026-12-25T09:00:00+09:00', events=ev)
    assert not d['stories'][0]['open'] and '80억' in d['stories'][0]['line']


def test_turn(L):
    """첫 정정의 판단이 계속 미뤄져도 뒤에 온 정정을 확인한다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 100억 원 계약', ''))
    go(L, AI([first(line='에이전자 100억 원 계약')], [ok('s1', line='에이전자 100억 원 계약')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 계약 80억 원', ''), ('방2', '블룸버그: 에이전자 계약 90억 원', ''))
    late = {'id': 's1', 'keep': None}
    go(L, AI([first(items=[2], same_as='s1', line='에이전자 계약 80억 원'), first(items=[1], same_as='s1', line='에이전자 계약 90억 원', origin=['블룸버그'])], [late]))
    go(L, AI([late]), '2026-12-24T10:00:00+09:00')
    ai = AI([late], [ok('s1', line='에이전자 계약 90억 원')])
    d, *_ = go(L, ai, '2026-12-24T11:00:00+09:00')
    if ai.a:
        d, *_ = go(L, AI(ai.a[0], [late]), '2026-12-24T12:00:00+09:00')
    assert d['stories'][0]['line'] == '에이전자 계약 90억 원' and 'next' not in d['stories'][0], '더 늦은 정정이 반영되면 앞선 정정은 버린다'


def test_copied(L):
    """확인용 원문이 줄어도 원문을 옮긴 문장이라는 표시는 풀리지 않는다"""
    v = {'on': ['AAA'], 'line': '원문을 그대로 옮긴 문장', 'raw': False, 'copied': True, 'kind': '계약', 'big': '바로', 'sure': '보도', 'dir': '좋음', 'fact_day': None, 'cancel': False, 'why': '', 'proof': [], 'origins': [], 'rooms': []}
    s = {**v, 'id': 's1', 'checked': False, 'texts': ['다른 글'], 'src': []}
    assert N.second(ok('s1', line='없는 숫자 77억 원'), s, finder(NAMES), NAMES)['copied']


def test_card_story(L):
    """이야기가 된 카드가 고쳐졌는데 묻기 전에 멈춰도 다음 회차에 다시 읽는다"""
    card = lambda t: cards(L, '2026-12-24', (t, ['AAA'], [('로이터', 'https://reuters.com/a')], []))  # noqa: E731
    card('에이전자가 공장을 닫는다')
    go(L, AI([first(line='에이전자가 공장을 닫는다', big='토요일')]))
    card('에이전자가 공장을 닫지 않기로 했다')
    for h in (10, 11):
        go(L, AI(RuntimeError('한도')), f'2026-12-24T{h}:00:00+09:00')
    ai = AI([])
    assert go(L, ai, '2026-12-24T12:00:00+09:00')[1] == 1 and '닫지 않기로' in ai.q[0][1]


def test_sec_link(L):
    """방에서 온 글에 붙은 공시 주소만으로는 확인이 되지 않는다. 두 번째 답의 칸이 엉뚱해도 멈추지 않는다"""
    raw(L, '2026-12-24', ('방1', '에이전자 계약', 'https://www.sec.gov/a'))
    d, *_ = go(L, AI([first(sure='확인', proof=['1-1'], line='에이전자 계약')], [ok('s1', dup=['s1'], line='에이전자 계약', sure='확인')]))
    assert d['stories'][0]['sure'] == '보도' and d['stories'][0]['checked']


def test_glance(L):
    """통신사 제목은 먼저 훑어 고른 것만 읽고, 고르지 않은 것은 다시 묻지 않는다. 공시와 방 글은 훑지 않는다"""
    ev = lambda k, s: [{'id': f'w{i}', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['AAA'], 'title': t, 'metrics': {}} for i, t in enumerate(('Aaa wins deal', 'Aaa history of returns'))] if k == 'alpaca_news' else []  # noqa: E731
    ai = AI([])
    ai.read = [1]
    d, *_ = go(L, ai, events=ev)
    assert 'wins deal' in ai.q[0][1] and 'history of returns' not in ai.q[0][1] and d['feeds']['judge']['ok']
    assert go(L, AI(), '2026-12-24T10:00:00+09:00', events=ev)[1] == 0


def test_cut(L):
    """답이 잘려 읽을 수 없으면 묶음을 반으로 나눠 다시 묻는다"""
    names = [f'{a}{b}' for a in '가나다라마' for b in '바사']
    raw(L, '2026-12-24', *((f'방{i}', f'에이전자 {n} 소식', '') for i, n in enumerate(names[:9])))
    ai = AI(ValueError('잘림'), [], [])
    d, *_ = go(L, ai)
    assert len(ai.q) == 3 and d['feeds']['judge']['ok']


def test_odd(L):
    """칸의 모양이 엉뚱한 답이 와도 멈추지 않고 쓸 수 없는 답으로 친다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    for a in (first(fact_day='2026-02-31'), first(on=[{}]), first(on=3)):
        d, _, dropped = go(L, AI([a], [a], [first(big='토요일')]))
        assert dropped == 2 and len(d['stories']) == 1
        for f in ('news.json', 'news_state.json'):
            os.remove(f'{L}/share/{f}')


def test_leak(L):
    """예외 글에 섞인 비공개 글이 실행 기록에 나가지 않는다"""
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 비밀', ''))
    d, *_ = go(L, AI(RuntimeError('에이전자 비밀')))
    assert '비밀' not in d['feeds']['judge']['bad'] and 'RuntimeError' in d['feeds']['judge']['bad']


def test_private(L):
    """비공개 글이 든 물음 파일을 공개 저장소에 쓰지 않는다"""
    for k in ('--answers', '--out'):
        for p in (N.HUB, os.path.join(N.HUB, 'x')):
            N.sys.argv = ['news.py', 'run', '--ledger', L, *(['--out', L] if k == '--answers' else []), k, p]
            try:
                N.main()
                raise AssertionError
            except SystemExit as e:
                assert '공개 저장소' in str(e)


def test_wire_changed(L):
    """같은 번호의 통신사 기사 본문이 고쳐지면 다시 읽는다(12/25 아스트라 16)"""
    w = lambda t: {'alpaca_news': [{'id': 'w1', 'known_at': '2026-12-23T21:00:00Z', 'syms': ['AAA'], 'title': 'Aaa to buy Bbb', 'summary': t, 'url': 'https://benzinga.com/1', 'metrics': {'source': 'benzinga'}}]}
    ev = w('Aaa agreed to buy Bbb for $10 billion')
    go(L, AI([]), events=lambda k, s: ev.get(k, []))
    assert go(L, AI(), '2026-12-24T10:00:00+09:00', events=lambda k, s: ev.get(k, []))[1] == 0
    ev = w('Correction: Aaa agreed to buy Bbb for $6 billion')
    ai = AI([])
    _, new, _ = go(L, ai, '2026-12-24T11:00:00+09:00', events=lambda k, s: ev.get(k, []))
    assert new == 1 and '$6 billion' in ai.q[0][1]


def test_fixed_words():
    """숫자가 같아도 제품·지역·상대가 정정되면 새 판으로(12/25 아스트라 4). 정정 없이 표현만 바뀌면 그대로"""
    b = dict(on=['AAA'], kind='사건', big='바로', sure='확인', dir='나쁨', fact_day='2026-12-24', cancel=False, why='x', raw=False, copied=False)
    old = {**b, 'line': '에이전자가 중국향 제품 출하를 중단했다.'}
    assert N.weigh(old, {**b, 'line': '에이전자가 일본향 제품 출하를 중단했다. 앞선 보도를 정정한다.'})[2] is True
    assert N.weigh(old, {**b, 'line': '에이전자는 중국향 제품 출하를 멈췄다.'})[2] is False


def test_glance_mark(L):
    """훑고 넘긴 통신사 본문이 고쳐지면 한 번만 다시 훑고, 그 뒤엔 같은 본문으로 다시 훑지 않는다(12/25 아스트라 반론 6)"""
    w = lambda t: {'alpaca_news': [{'id': 'w1', 'known_at': '2026-12-23T21:00:00Z', 'syms': ['AAA'], 'title': 'Aaa history of returns', 'summary': t, 'url': 'https://benzinga.com/1', 'metrics': {'source': 'benzinga'}}]}
    ev = w('first body')
    ai = AI([])
    ai.read = []
    go(L, ai, events=lambda k, s: ev.get(k, []))
    ev = w('second body')
    for h in ('10', '11', '12'):
        ai = AI([])
        ai.read = []
        go(L, ai, f'2026-12-24T{h}:00:00+09:00', events=lambda k, s: ev.get(k, []))
        assert hasattr(ai, 'g') == (h == '10'), h


def test_glance_limit(L):
    """하루 묻는 횟수를 다 썼으면 훑기도 묻지 않는다(반론 6)"""
    ev = lambda k, s: [{'id': 'w1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['AAA'], 'title': 'Aaa wins deal', 'metrics': {}}] if k == 'alpaca_news' else []  # noqa: E731
    N.write(f'{L}/share/news_state.json', {'calls': {'2026-12-24': N.CALLS}})
    ai = AI([])
    go(L, ai, events=ev)
    assert not hasattr(ai, 'g') and not ai.q


def test_handed(L):
    """서버 키가 막히면 횟수로 세지 않고 뉴스를 장부에 남긴다. 세션이 그것까지 읽으면 판단이 풀린다"""
    class BudgetStop(RuntimeError):
        pass

    def dead(*a):
        raise BudgetStop('막힘')
    raw(L, '2026-12-24', ('방1', '로이터: 에이전자 소식', ''))
    ev = {'alpaca_news': [{'id': 'w1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['BBB'], 'title': 'Bbb Pharma wins FDA approval', 'summary': 'FDA cleared it', 'metrics': {}}],
          '8k': [{'id': 'k1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['CCC'], 'title': '씨씨은행', 'url': 'https://www.sec.gov/a.htm', 'metrics': {'items': '5.02'}}]}
    d, *_ = go(L, dead, events=lambda k, s: ev.get(k, []))
    w = N.load(L, 'share/news_wait.json')
    assert d['feeds']['judge']['stop'] and 'BudgetStop' in d['feeds']['judge']['bad'] and N.load(L, 'share/news_state.json')['calls'] == {'2026-12-24': 0}
    assert {x['i'] for x in w['items']} == {'E:w1', 'E:k1'} and 'Item 본문' in next(x for x in w['items'] if x['i'] == 'E:k1')['text']
    ai = AI([first()], [ok('s1')])
    d, *_ = N.run(L, NOW, out=f'{L}/share', ask=ai, replay=True, events=lambda k, s: [], names=NAMES, finder=finder, same=same, handed=w)
    assert 'FDA cleared it' in ai.q[0][1] and 'Item 본문' in ai.q[0][1] and '로이터' in ai.q[0][1]
    j = d['feeds']['judge']
    assert j['ok'] and not j['stop'] and j['by'] == '세션' and d['feeds']['wire']['ok'] and not N.load(L, 'share/news_wait.json')['items']
    assert not N.load(L, 'share/news_state.json')['unread'] and N.load(L, 'share/news_state.json')['calls'] == {'2026-12-24': 0}


def test_second_word(L):
    """두 번째 확인을 거친 내용은 숫자가 같아도 반영하고, 정도를 내리면 내린 대로 따른다. 근거가 있으면 확실한 정도도 올린다"""
    raw(L, '2026-12-23', ('방1', '로이터: 에이전자 10억 달러어치 납품', ''))
    d, *_ = go(L, AI([first(line='에이전자가 10억 달러어치를 납품한다', kind='계약')], [ok('s1', line='에이전자가 10억 달러어치를 납품한다')]), '2026-12-23T09:00:00+09:00')
    raw(L, '2026-12-24', ('방2', '로이터: 에이전자 10억 달러어치 납품 확정, 물량은 내년부터', ''))
    new = '에이전자가 10억 달러어치 납품을 확정했고 물량은 내년부터 나간다'
    d, *_ = go(L, AI([first(same_as='s1', line=new, kind='계약')], [ok('s1', line=new, big='토요일')]))
    s, = d['stories']
    assert (s['line'], s['big'], s['rev'], s['n']) == (new, '토요일', 3, 3), s
    v = {'sure': '소문', 'origins': ['로이터'], 'on': ['AAA'], 'proof': [], 'fact_day': None, 'kind': '계약', 'rooms': [], 'line': 'x', 'raw': False, 'copied': False, 'cancel': False, 'dir': '좋음', 'why': ''}
    up = lambda **k: N.second(ok('s1', line='에이전자 납품', **k), {**v, 'checked': False, 'texts': ['에이전자 납품'], 'src': [], **o}, finder(NAMES), NAMES)['sure']  # noqa: E731
    s1 = {'line': '10억 달러 계약 체결 예정', 'cancel': False, 'dir': '좋음', 'fact_day': None, 'big': '바로', 'sure': '보도', 'on': ['AAA']}
    assert N.weigh(s1, {**s1, 'line': '10억 달러 계약 체결', 'raw': False})[2] and not N.weigh(s1, {**s1, 'line': '10억 달러 계약 체결할 예정', 'raw': False})[2]
    o = {}
    assert up() == '보도' and up(sure='확인') == '소문', '발표 자료가 없으면 확인으로 올리지 않는다'
    o = {'origins': []}
    assert up() == '소문'


def test_handed_wait(L):
    """공시 원문을 못 받아 기다리는 글은 세션이 읽지 않고 남겨 두고 서버가 다시 받는다. 원천이 끊겨도 모아 둔 글을 잃지 않고, 서버가 원천을 본 날보다 뒤를 읽은 것으로 치지 않는다"""
    class BudgetStop(RuntimeError):
        pass

    def dead(*a):
        raise BudgetStop('막힘')
    k = {'id': 'k1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['CCC'], 'title': '씨씨은행', 'url': 'https://www.sec.gov/a.htm', 'metrics': {'items': '5.02'}}
    w1 = {'id': 'w1', 'known_at': '2026-12-23T22:00:00Z', 'syms': ['BBB'], 'title': 'Bbb Pharma wins FDA approval', 'summary': 'FDA cleared it', 'metrics': {}}
    ev = {'alpaca_news': [w1], '8k': [k]}
    go(L, dead, events=lambda x, s: ev.get(x, []), get=lambda *a: '')
    w = N.load(L, 'share/news_wait.json')
    assert {x['i']: x.get('wait') for x in w['items']} == {'E:w1': None, 'E:k1': True} and '받지 못함' not in str(w['items'])
    ai = AI([])
    d, *_ = N.run(L, '2026-12-26T09:00:00+09:00', out=f'{L}/share', ask=ai, replay=True, events=lambda x, s: [], names=NAMES, finder=finder, same=same, handed=w)
    assert 'FDA cleared it' in ai.q[0][1] and '씨씨은행' not in ai.q[0][1] and d['feeds']['judge']['stop']
    st = N.load(L, 'share/news_state.json')
    assert st['unread'] == ['E:k1'] and st['fetch'] == {'E:k1': 1} and st['full'] <= '2026-12-24' and [x['i'] for x in N.load(L, 'share/news_wait.json')['items']] == ['E:k1']
    ai = AI([])
    go(L, ai, now='2026-12-26T10:00:00+09:00', events=lambda x, s: [])      # 원천이 비어도 남겨 둔 공시를 다시 받아 읽는다
    assert 'Item 본문' in ai.q[0][1] and not N.load(L, 'share/news_wait.json')['items'] and not N.load(L, 'share/news_state.json')['unread']


if __name__ == '__main__':
    for name, t in list(globals().items()):
        if name.startswith('test_'):
            with tempfile.TemporaryDirectory() as d:
                os.makedirs(f'{d}/share')
                t(d) if t.__code__.co_argcount else t()
            print('통과', name)
