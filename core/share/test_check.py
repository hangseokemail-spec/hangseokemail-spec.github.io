#!/usr/bin/env python3
"""python3 core/share/test_check.py — 지어낸 소식과 원문으로 맞추기, 막기, 보내기, 거두기를 확인한다. AI와 인터넷은 쓰지 않는다"""
import json
import os
import re
import tempfile

import check as C
import lane

NOW = '2026-12-25T11:00:00+09:00'
NAMES = {'AAA': ('에이사', 'Alpha Corp'), 'BBB': ('비사', 'Beta Inc')}
BODY = 'Alpha Corp said on Tuesday it raised its 2027 revenue outlook to $12 billion from $10 billion. ' + 'More text about the company and its products. ' * 12
LINE = '에이사가 2027년 매출 전망을 100억 달러에서 120억 달러로 올렸다.'


def story(i=1, **k):
    return {'id': f's{i}', 'n': i, 'rev': 1, 'on': ['AAA'], 'line': '비밀방이 전한 말로는 에이사가 매출 전망을 120억 달러로 높였다고 한다.', 'kind': '전망', 'big': '바로', 'sure': '보도', 'dir': '좋음', 'fact_day': '2026-12-24', 'first_at': NOW, 'at': NOW, 'why': '성장 추정', 'checked': True,
            'items': ['C:x'], 'src': [{'name': '비밀방', 'url': 'https://t.me/x/1'}, {'name': 'SEC', 'url': 'https://www.sec.gov/Archives/a.htm'}], 'proof': [], 'origins': [], 'rooms': ['비밀방'], **k}


def ans(i=1, **k):
    return {'id': f's{i}', 'found': True, 'how': '같은 일', 'dir': '좋음', 'docs': [{'no': 1, 'by': '당사자', 'origin': None}], 'on': ['AAA'], 'line': LINE, 'nums': [{'what': '매출 전망', 'v': 120, 'u': '억 달러', 'period': 'FY2027'}, {'what': '없는 숫자', 'v': 77, 'u': '%', 'period': '2027'}], 'part': '성장', 'why': '성장 추정과 견줄 것', **k}


def again(u, yes=True, on=None):
    """마지막 확인을 하는 AI 흉내. 시험 문제는 모두 맞힌다. on을 주면 구절에 근거가 있다고 답할 티커(주지 않으면 나온 회사 모두)"""
    out = []
    for i, head, body in re.findall(r'\[([\w~]+)\] 문장: (.*?)\n원문: (.*?)(?=\n\n\[|\Z)', u, re.S):
        good = C.EXAM[int(i[1:])][4] if i[0] == 'e' else yes
        co = [t.split()[0] for t in m[1].split(', ')] if (m := re.search(r'\n나온 회사: (.*)', head)) else []
        out.append({'id': i, 'quotes': [body[:300]], **{k: good for k in C.SAME}, 'on': co if on is None else [t for t in co if t in on]})
    return json.dumps(out)


def go(stories, a, L=None, get=lambda u, ua: (u, BODY), items=(), now=NOW, yes=True):
    if not L:
        L = tempfile.mkdtemp()
        os.makedirs(f'{L}/wealth')
    os.makedirs(f'{L}/share', exist_ok=True)
    json.dump({'stories': stories}, open(f'{L}/share/news.json', 'w'))
    sent = []
    st, calls, none, put = C.run(L, now, lambda step, s, u: sent.append(u) or (again(u, yes) if s == C.AGAIN else json.dumps(a)), get, list(items), NAMES, 'ua')
    return L, st, calls, put, sent


def test_match_and_send():
    L, st, calls, put, sent = go([story()], [ans()])
    c = st['items']['s1']
    assert (c['ok'], c['seen'], c['sure'], c['open']) == (True, '공시', '확인', True) and len(c['nums']) == 1 and put == (1, 0, 0)
    assert 't.me' not in json.dumps(lane.items(L)) and lane.take(L, 'fund', NOW)[0]['line'] == LINE
    assert go([story()], [ans()], L)[2] == 0                          # 같은 판은 다시 묻지 않는다


def test_block():
    for k in ({'line': '에이사가 2027년 매출 전망을 130억 달러로 올렸다.'}, {'line': BODY[:90]}, {'docs': [{'no': 9, 'by': '당사자'}]}, {'docs': [1]}, {'line': LINE + ' 손실은 30억 달러다.'}, {'found': None}, {'line': '비밀방이 전한 말로는 에이사가 매출 전망을 120억 달러로 높였다고 하니 사야 한다.'}):
        L, st, *_ = go([story()], [ans(**k)])
        assert 'ok' not in st['items']['s1'] and not lane.items(L) and st['left'] == 1, k
    for k in ({'found': False}, {'on': []}, {'on': ['BBB']}):
        L, st, *_ = go([story()], [ans(**k)])
        assert st['items']['s1']['ok'] is False and not lane.items(L) and st['ok'], k


def test_no_source():
    """원문이 없거나 답이 깨진 것은 '원문에 없음'으로 굳히지 않는다. 쉬었다가 다시 찾는다"""
    L, st, calls, *_ = go([story()], [], get=lambda u, ua: (u, ''))
    assert calls == 0 and (st['left'], st['none'], st['ok']) == (0, 1, True)
    for _ in range(2):
        go([story()], [], L, get=lambda u, ua: (u, ''))
    assert go([story()], [ans()], L)[2] == 0 and go([story()], [ans()], L, now='2026-12-26T01:00:00+09:00')[3] == (1, 0, 0)
    st = go([story(i, items=[]) for i in range(1, 8)], [], get=lambda u, ua: (u, ''))[1]
    assert not st['ok'] and '하나도' in st['bad']
    L, st, *_ = go([story()], [ans(found=None)])
    assert not st['ok'] and st['left'] == 1


HK = {'i': 'R:1', 'from': 'hk', 'on': ['AAA'], 'text': BODY, 'at': NOW, 'urls': ['https://www.hankyung.com/1'], 'src': [{'name': '한경', 'url': 'https://www.hankyung.com/1'}]}


def test_paid_stays_private():
    L, st, *_ = go([story(items=['R:1'], src=[], sure='확인', proof=[{'url': 'https://t.me/a', 'on': ['AAA']}])], [ans()], items=[HK])
    c = st['items']['s1']
    assert (c['seen'], c['open'], c['sure']) == ('기사 원문', False, '보도') and lane.items(L)[0]['open'] is False      # 전에 확인이었어도 이번 원문이 유료 기사뿐이면 보도
    both = [{'no': 1, 'by': '당사자', 'origin': None}, {'no': 2, 'by': '직접 취재', 'origin': None}]
    assert go([story(items=['R:1'])], [ans(docs=both)], items=[HK])[1]['items']['s1']['open'] is False
    e = {**HK, 'i': 'E:1', 'from': None, 'urls': ['https://www.wsj.com/1']}
    assert go([story(items=['E:1'], src=[])], [ans()], items=[e])[1]['items']['s1']['open'] is False


def test_grade():
    """확인은 당사자의 원문, 직접 취재한 매체 둘, 등록된 측정 기관뿐이다"""
    def grade(pages, by, **k):
        urls = list(pages)
        s = story(src=[{'name': '비밀방', 'url': u} for u in urls], items=[], **k)
        c = go([s], [ans(docs=[{'no': i, 'by': b, 'origin': o} for i, (b, o) in enumerate(by, 1)])], get=lambda u, ua: (u, pages[u]))[1]['items']['s1']
        assert '비밀방' not in json.dumps(c, ensure_ascii=False)
        return c['sure'], c['seen'], c['origins']
    a, b = 'https://www.axios.com/1', 'https://www.cnbc.com/1'
    assert grade({a: BODY, b: BODY}, [('직접 취재', None), ('직접 취재', None)]) [0] == '보도'                      # 같은 글을 실은 두 곳은 하나다
    other = 'The company lifted its forecast for 2027 sales to $12 billion, up from $10 billion, executives told us in an interview. ' + 'Different words fill this second page entirely. ' * 12
    assert grade({a: BODY, b: other}, [('직접 취재', None), ('직접 취재', None)]) == ('확인', '기사 원문', ['악시오스', 'CNBC'])
    assert grade({a: BODY, b: BODY}, [('직접 취재', None), ('모름', None)])[0] == '보도'
    q = BODY + ' Reuters first reported the news, according to people.'
    assert grade({a: q, b: q}, [('직접 취재', 'Reuters'), ('인용', 'Reuters')]) == ('보도', '기사 원문', ['로이터'])
    assert grade({a: q, b: q}, [('직접 취재', None), ('직접 취재', None)])[0] == '보도'
    assert grade({a: BODY}, [('당사자', None)])[0] == '보도'                   # 스스로 당사자라고 해도 주소가 공식이 아니면 보도
    t = 'https://www.trendforce.com/1'
    assert grade({t: BODY}, [('측정 기관', None)])[:2] == ('보도', '기사 원문')      # 전망치는 재는 값이 아니다


def test_not_party():
    """배포망에 실린 로펌 광고, 신용평가사의 전망 글, 통신사 기사를 옮겨 실은 곳은 당사자나 직접 취재가 아니다"""
    n = {'AAA': ('에이사', 'Alpha Corp')}
    w, d = 'https://www.globenewswire.com/1', lambda t: {'text': t, 'lead': ''}  # noqa: E731
    assert C.party(w, ['AAA'], n, d('NEW YORK, Dec. 24, 2026 (GLOBE NEWSWIRE) -- Alpha Corp today announced a deal.')) == '회사 발표'
    assert C.party(w, ['AAA'], n, d('NEW YORK (GLOBE NEWSWIRE) -- Smith Law Firm reminds investors in Alpha Corp of a class action.')) is None
    assert C.party(w, ['AAA'], n, d('NEW YORK (GLOBE NEWSWIRE) -- Beta Inc today announced a deal with a rival.')) is None
    assert C.party('https://www.prnewswire.com/1', ['AAA'], n, d('PR Newswire - News provided by Alpha. WILMINGTON, Del., Dec. 22, 2026 /PRNewswire/ -- Alpha (NYSE: AAA) today announced')) == '회사 발표'
    m = 'https://www.moodys.com/1'
    assert C.party(m, ['AAA'], n, d('We expect the sector to grow.'), '에이사 매출이 는다.') is None and C.party(m, ['AAA'], n, d("Moody's downgrades Alpha rating to Baa1"), '에이사 신용등급을 낮췄다.') == '당사자 발표'
    o = 'https://openai.com/1'
    assert C.party(o, ['AAA'], n, d(''), '에이사가 공장을 닫는다.') is None and C.party(o, ['AAA'], n, d(''), '오픈AI가 에이사와 계약했다.') == '회사 발표'
    for t in ('NEW YORK (Reuters) - Alpha said', 'Alpha told the AP. The report was cited by', 'Yonhap reported by Alpha'):
        assert C.origin({'name': '악시오스', 'url': 'https://www.axios.com/1', 'text': t}, {'by': '직접 취재'})[1] is False, t


def test_denied():
    """소문을 부인한 발표는 보내지 않고, 방향은 원문으로 다시 정한다"""
    L, st, *_ = go([story(dir='나쁨')], [ans(how='부인')])
    assert st['items']['s1']['ok'] is False and not lane.items(L)
    L, st, *_ = go([story(dir='나쁨')], [ans(how='정정', dir='좋음')])
    assert lane.items(L)[0]['dir'] == '좋음' and C.apply({'stories': [story(dir='나쁨')]}, st)['stories'][0]['dir'] == '좋음'


def test_second_look():
    L, st, *_ = go([story()], [ans()], yes=False)
    assert 'ok' not in st['items']['s1'] and not lane.items(L) and '마지막 확인' in st['items']['s1']['say']


def test_both_pages():
    """기사 둘로 확인할 때는 둘 다 문장을 받쳐야 하고, 같은 매체의 다른 나라 주소는 하나다. 마지막 확인의 고장은 시도로 세지 않는다"""
    other = 'The company lifted its forecast for 2027 sales to $12 billion, up from $10 billion, executives told us in an interview. ' + 'Different words fill this second page entirely. ' * 12
    a = ans(docs=[{'no': i, 'by': '직접 취재', 'origin': None} for i in (1, 2)])

    def one(b, again_=again):
        L, *_ = go([], [])
        p = {'https://www.reuters.com/1': BODY, b: other}
        json.dump({'stories': [story(items=[], src=[{'name': 'x', 'url': u} for u in p])]}, open(f'{L}/share/news.json', 'w'))
        return C.run(L, NOW, lambda step, s, u: again_(u) if s == C.AGAIN else json.dumps([a]), lambda u, ua: (u, p[u]), [], NAMES, 'ua')[0]['items']['s1']
    assert one('https://www.cnbc.com/1')['sure'] == '확인' and one('https://www.reuters.co.uk/1')['sure'] == '보도'
    half = lambda u: json.dumps([x for x in json.loads(again(u)) if x['id'] != 's1~1'])  # noqa: E731
    assert 'ok' not in one('https://www.cnbc.com/1', half)

    def down(u):
        if '[e0]' in u:
            return again(u)
        raise OSError
    assert one('https://www.cnbc.com/1', down)['tries'] == 0


def test_passed():
    """옮긴 구절이 원문에 있고, 숫자가 그 안에 있고, 다섯 가지가 모두 맞아야 통과한다"""
    a = {'quotes': [BODY[:95]], **{k: True for k in C.SAME}}
    assert not C.passed(a, LINE, BODY)
    for x in ({**a, 'quotes': []}, {**a, 'quotes': ['Alpha Corp said it doubled the outlook to $12 billion from $10 billion.']}, {**a, 'quotes': ['More text about the company and its products']}, {**a, 'when': False}, {**a, 'sure': None}, {**a, 'quotes': 'x'}):
        assert C.passed(x, LINE, BODY), x
    down = 'Alpha Corp sales fell and the change was -12% in the year.'
    for x in ({**a, 'quotes': [down.replace('-12', '+12')]},):
        assert C.passed(x, '에이사 매출 변화가 +12%였다.', down), x


def test_exam():
    """확인하는 AI가 지어낸 틀린 글을 놓치면 그 회차에는 아무것도 보내지 않는다"""
    every = lambda u: json.dumps([{**x, **{k: True for k in C.SAME}} for x in json.loads(again(u))])  # noqa: E731
    L, *_ = go([], [])
    json.dump({'stories': [story()]}, open(f'{L}/share/news.json', 'w'))
    st = C.run(L, NOW, lambda step, s, u: every(u) if s == C.AGAIN else json.dumps([ans()]), lambda u, ua: (u, BODY), [], NAMES, 'ua')[0]
    assert st['exam'] and not st['ok'] and '시험' in st['bad'] and not lane.items(L)
    assert go([story()], [ans()], L)[1]['exam'] == [] and lane.items(L)


def test_same_house():
    assert C.root('https://edition.cnn.com/1') == C.root('https://www.cnn.com/2') and C.root('https://a.co.kr/1') != C.root('https://b.co.kr/1')
    w = {'by': '직접 취재', 'origin': 'Reuters'}
    assert not C.origin({'name': 'newsis.com', 'url': 'https://www.newsis.com/1', 'page': True, 'text': '로이터에 따르면'}, w)[1] and not C.origin({'name': 'newsis.com', 'url': 'https://www.newsis.com/1', 'page': True, 'text': '엔비디아'}, w)[1]
    assert not C.origin({'name': '악시오스', 'url': 'https://www.axios.com/1', 'text': 'x'}, {'by': '직접 취재'})[1]      # 받아 보지 않은 화면
    n = {'AAA': ('에이사', 'Alpha Corp'), 'URI': ('유나이티드 렌털스', 'United Rentals, Inc.')}
    assert C.party('https://www.globenewswire.com/1', ['AAA'], n, {'text': '(GLOBE NEWSWIRE) -- Tiny Partners Inc. announced a deal with Alpha Corp'}) is None
    n['AAA'] = ('에이사', 'Alpha Corp')
    pr = lambda u, t: C.party(u, ['AAA'], n, {'text': f'NEW YORK--(BUSINESS WIRE)--{t}'})  # noqa: E731
    w = 'https://www.businesswire.com/1'
    assert all(pr(w, t) for t in ('Alpha Corp today announced', 'Alpha (NYSE: AAA) today', 'The Alpha Corporation said', 'Alpha, a maker of chips, said', 'Alpha Announces Results'))
    assert not pr('https://evilbusinesswire.com/1', 'Alpha Corp today announced') and not any(pr(w, t) for t in ('Former Alpha Holders today announced', 'Alpha Partners today announced', 'Shareholders of Alpha said'))
    assert C.party('https://ir.united.com/1', ['URI'], n) is None and C.party('https://ir.unitedrentals.com/1', ['URI'], n) == '회사 발표'
    assert C.party('https://www.sec.gov/comments/a.htm', ['AAA'], n) is None


def test_our_fault():
    """우리 쪽 고장은 시도로 세지 않는다"""
    L, *_ = go([story()], [])
    def down(*a):
        raise OSError
    for _ in range(4):
        st = C.run(L, NOW, down, lambda u, ua: (u, BODY), [], NAMES, 'ua')[0]
    assert st['items']['s1']['tries'] == 1 and not st['ok'] and 'AI' in st['bad']


def test_jobs():
    """서버에 등록돼 있고, 만든 것을 모두 장부에 올리며, 차례가 소식 → 원문 확인 → 앱 순서다"""
    j = C.load(C.HUB, 'core/runner/jobs.json')
    j = {x['name']: x for x in (j if isinstance(j, list) else j['jobs'])}
    paths = lambda n: {p for c in j[n]['commit'] if c.get('checkout') for p in c['paths']}  # noqa: E731
    assert 'share-news' in j['share-check']['after'] and 'share-check' in j['share-effect']['after']
    assert {'share/check.json', 'share/lane'} <= paths('share-check') and 'share/lane' in paths('share-effect') and 'SEC_UA' in j['share-check']['env']


def test_measured():
    t, body = 'https://www.trendforce.com/1', 'DDR5 16Gb spot price was $50.83 on Dec. 21. ' * 12
    a = ans(docs=[{'no': 1, 'by': '측정 기관', 'origin': None}], line='DDR5 16Gb 현물 가격이 50.83달러를 기록했다.', nums=[{'what': 'DDR5 16Gb 현물', 'v': 50.83, 'u': '달러', 'period': '2026-12-21'}])
    go1 = lambda x: go([story(src=[{'name': 'x', 'url': t}])], [x], get=lambda u, ua: (u, body))[1]['items']['s1']  # noqa: E731
    assert go1(a)['seen'] == '측정 기관' and go1(a)['sure'] == '확인' and go1({**a, 'nums': []})['sure'] == '보도'


def test_moved_page():
    c = go([story()], [ans()], get=lambda u, ua: ('https://www.fool.com/1', BODY))[1]['items']['s1']
    assert c['sure'] == '보도' and c['src'][0]['url'] == 'https://www.fool.com/1'


def test_account():
    u = 'https://x.com/nvidia/status/1'
    assert C.account(u) and not C.account('https://x.com/nvidia_fan/status/1') and C.party(u, ['NVDA'], NAMES) == '회사 발표' and C.party(u, ['AAA'], NAMES) is None


def test_withdraw():
    L, *_ = go([story()], [ans()])
    lane.take(L, 'fund', NOW)
    assert go([story(cancel=True)], [], L)[3] == (0, 1, 0) and lane.take(L, 'fund', NOW)[0]['off']
    L, *_ = go([story()], [ans()])
    go([story(rev=2)], [ans(found=None)], L)                      # 새 판을 아직 맞추지 못했으면 옛 판을 거두고, 맞추면 다시 보낸다
    assert lane.items(L)[0]['off']
    go([story(rev=2)], [ans()], L)
    assert not lane.items(L)[0].get('off') and lane.items(L)[0]['rev'] == 3
    go([], [], L)
    assert lane.items(L)[0]['off']                                 # 사라진 것은 거둔다
    L, *_ = go([story()], [ans()])
    go([], [], L, now='2027-01-28T09:00:00+09:00')
    assert not lane.items(L)[0].get('off')                         # 한 달이 지나 저절로 지워진 것은 그대로


def test_skip():
    assert go([story(checked=False), story(2, out=True), story(3, big='참고')], [])[2] == 0


def test_url():
    for u in ('http://127.0.0.1/a', 'http://localhost/a', 'file:///etc/passwd', 'https://t.me/a', 'https://www.wsj.com/a', 'http://169.254.169.254/x', 'http://a.internal/x'):
        assert not C.fine(u), u
    assert C.fine('https://www.sec.gov/a')


def test_bad_news_stays():
    """확인된 악재는 새 글이 붙어 판이 올라도 다시 맞출 때까지 앞 판으로 남는다. 부인·취소면 사라지고, 좋은 소식이나 보도는 남지 않는다"""
    see = lambda L, st, s: (C.apply({'stories': [s]}, st)['stories'][0], next((x for x in lane.items(L) if not x.get('off')), None))  # noqa: E731
    for d, stay in (('나쁨', True), ('좋음', False)):
        L, *_ = go([story()], [ans(dir=d)])
        for n, a in ((story(rev=2), [ans(2)]), (story(rev=2, checked=False), [])):
            st = go([n], a, L)[1]
            x, y = see(L, st, n)
            assert bool(x['checked'] and x['open']) == bool(y) == stay, (d, n, a)
            assert not y or (x['rev'], x['line']) == (1, LINE) and lane.take(L, 'pb', NOW)
    st = go([story(rev=3)], [ans(how='부인')], go([story()], [ans(dir='나쁨')])[0])[1]
    assert not C.apply({'stories': [story(rev=3)]}, st)['stories'][0]['checked']
    L, *_ = go([story()], [ans(dir='나쁨')])
    st = go([story(rev=2, cancel=True)], [], L)[1]
    assert see(L, st, story(rev=2, cancel=True))[1] is None


def test_denied_stays_dead():
    """부인됐거나 이 회사 일이 아니라고 나온 악재는 다음 판에서 원문을 못 받아도 되살아나지 않는다"""
    gone = lambda L: all(x.get('off') for x in lane.items(L))  # noqa: E731
    dead = lambda u, ua: (u, '')  # noqa: E731
    for k in (dict(how='부인'), dict(how='부인', line='', docs=[], on=[]), dict(how='부인', found=False), dict(on=[]), dict(found=False)):
        L, *_ = go([story()], [ans(dir='나쁨')])
        st = go([story(rev=2)], [ans(**k)], L)[1]
        assert st['items']['s1']['ok'] is False and gone(L), k
        st = go([story(rev=3)], [], L, get=dead)[1]
        assert 'prev' not in st['items']['s1'] and gone(L) and not C.apply({'stories': [story(rev=3)]}, st)['stories'][0]['checked'], k
    L, *_ = go([story()], [ans(dir='나쁨')])                        # 앞 판의 원문을 받지 못한 채 '원문에 없음'이라고 하면 끝내지 않고 앞 판을 둔다
    new = story(rev=2, src=[{'name': 'x', 'url': 'https://www.axios.com/1'}])
    st = go([new], [ans(found=False)], L)[1]
    assert 'ok' not in st['items']['s1'] and lane.take(L, 'pb', NOW)[0]['line'] == LINE


def test_quoted():
    """다른 매체의 보도를 옮긴 기사는 직접 취재가 아니다. 지수 이름이 나온 것은 괜찮다"""
    f = lambda t: C.origin({'name': '악시오스', 'url': 'https://www.axios.com/1', 'page': True, 'text': t}, {'by': '직접 취재'})[1]  # noqa: E731
    for t in ('Alpha will close a plant, Reuters reported.', 'Two sources told Reuters that Alpha will close a plant.', 'The WSJ reported Alpha will close.', 'Alpha will close, the Journal reported.', 'Alpha will close a plant, according to media reports.'):
        assert not f(t), t
    assert f('Alpha shares fell as the Dow Jones Industrial Average rose. Executives told us in an interview.')


def test_private_line():
    """공개할 수 없는 글의 문장을 그대로 돌려주면 공개하지 않는다"""
    for k, yes in (({'raw': True}, False), ({'copied': True}, False), ({'open': False}, False), ({'open': True}, True)):
        assert go([story(line=LINE, **k)], [ans()])[1]['items']['s1']['open'] is yes, k
    assert go([story(open=False)], [ans()])[1]['items']['s1']['open'] is True      # 새로 쓴 문장은 괜찮다


def test_late_release():
    """'원문에 없음'으로 끝낸 뒤 회사 발표문이 오면 한 번 더 맞춘다"""
    e = {**HK, 'i': 'E:7', 'from': None, 'urls': ['https://www.globenewswire.com/7'], 'text': 'NEW YORK (GLOBE NEWSWIRE) -- Alpha Corp today announced an outlook of 120 billion.'}
    L, *_ = go([story()], [ans(found=False)])
    assert go([story()], [ans(found=False)], L)[2] == 0
    assert go([story()], [ans(found=False)], L, items=[e])[2] == 1 and go([story()], [ans()], L, items=[e])[2] == 0


def test_month():
    """한 달이 지나 이야기가 지워져도 받지 않은 앱에 그대로 간다. 처음 보낸 날이 늦었어도 거두지 않는다"""
    L, *_ = go([story(at='2026-12-20T09:00:00+09:00')], [ans()])
    now = '2027-01-20T09:00:00+09:00'
    go([], [], L, now=now)
    assert [x.get('off') for x in lane.take(L, 'fund', now)] == [None]


def test_comment():
    for u in ('https://www.regulations.gov/comment/FTC-2026-1', 'https://www.regulations.gov/docket/FTC-2026-1/comments', 'https://www.ftc.gov/public-comments/1', 'https://www.sec.gov/comments/s7/1.htm'):
        assert C.party(u, ['AAA'], NAMES) is None, u
    assert C.party('https://www.regulations.gov/document/FTC-2026-1', ['AAA'], NAMES) == C.party('https://www.ftc.gov/news/1', ['AAA'], NAMES) == '정부 발표'


def test_second_outlet():
    """글에 없던 다른 매체의 기사도 받아 보고 둘째 취재로 센다"""
    e = {**HK, 'i': 'E:9', 'from': None, 'urls': ['https://www.cnbc.com/9']}
    other = 'The company lifted its forecast for 2027 sales to $12 billion, up from $10 billion, executives told us in an interview. ' + 'Different words fill this second page entirely. ' * 12
    p = {'https://www.axios.com/1': BODY, 'https://www.cnbc.com/9': other}
    a = ans(docs=[{'no': i, 'by': '직접 취재', 'origin': None} for i in (1, 2)])
    s = story(items=[], src=[{'name': 'x', 'url': 'https://www.axios.com/1'}], line='Alpha Corp 매출 전망을 $12 billion으로 높였다 revenue outlook company')
    assert go([s], [a], get=lambda u, ua: (u, p[u]), items=[e])[1]['items']['s1']['sure'] == '확인'


def test_clean():
    for a, b in (('https://a.com/x?share_id=9&id=3&utm_source=t#top', 'https://a.com/x?id=3'), ('https://x.com/nvidia/status/1?s=20', 'https://x.com/nvidia/status/1'), ('https://u:p@a.com/x', 'https://a.com/x'), ('https://www.sec.gov/ix?doc=/Archives/edgar/data/1/a.htm', 'https://www.sec.gov/ix?doc=/Archives/edgar/data/1/a.htm')):
        assert C.clean(a) == b, C.clean(a)


def test_apply():
    L, st, *_ = go([story(sure='소문')], [ans()])
    s = C.apply({'stories': [story(sure='소문')]}, st)['stories'][0]
    assert s['open'] and s['sure'] == '확인' and s['line'] == LINE and 't.me' not in json.dumps(s['src']) and s['origins']
    for b, c in ((story(rev=2, open=True), st), (story(open=True), None), (story(open=True), {**st, 'rules': 'check/1'}), (story(open=True), {'rules': C.RULES, 'items': {'s1': {'rev': 1, 'ok': False}}})):
        x = C.apply({'stories': [b]}, c)['stories'][0]
        assert not x['open'] and not x['checked']                 # 맞추지 못한 이야기는 화면에도 판단에도 쓰지 않는다



def test_old_rev_day():
    """앞 판의 문장을 쓸 때는 날짜도 앞 판의 것이다(확인 기록에 그때 발생일을 둔다)"""
    bad = dict(sure='확인', dir='나쁨')
    L, *_ = go([story(fact_day='2026-12-10', **bad)], [ans(dir='나쁨')])
    st = go([story(rev=2, fact_day='2026-12-24', **bad)], [{}], L, now='2026-12-25T13:00:00+09:00')[1]
    x = [x for x in lane.items(L) if not x.get('off')]
    assert [(y['line'], y['day']) for y in x] == [(LINE, '2026-12-10')] and st['items']['s1']['prev']['day'] == '2026-12-10'
    assert C.apply({'stories': [story(rev=2, fact_day='2026-12-24', **bad)]}, st)['stories'][0]['fact_day'] == '2026-12-10'


def test_final_on():
    """마지막 확인에 회사 목록을 넘기고, 구절에 근거가 있다고 답한 티커만 남긴다. 하나도 없으면 보내지 않는다"""
    def one(keep):
        L, sent = go([], [])[0], []
        json.dump({'stories': [story(on=['AAA', 'BBB'])]}, open(f'{L}/share/news.json', 'w'))
        st = C.run(L, NOW, lambda step, s, u: sent.append(u) or (again(u, on=keep) if s == C.AGAIN else json.dumps([ans(on=['AAA', 'BBB'])])), lambda u, ua: (u, BODY), [], NAMES, 'ua')[0]
        return L, st['items']['s1'], sent
    L, c, sent = one(['AAA'])
    assert c['on'] == ['AAA'] and lane.items(L)[0]['on'] == ['AAA'] and any('나온 회사: AAA 에이사, BBB 비사' in u for u in sent if '원문의 성격' in u)
    L, c, _ = one([])
    assert 'ok' not in c and '(on)' in c['say'] and not lane.items(L)


def test_clean_rooms():
    """공개 주소에는 기사 번호만 남는다. 방·채널·모임·초대 꼬리표는 떼고, 번호 칸에 든 이름도 뗀다. 같은 글인지는 따로 가린다(cid=100과 101은 둘)"""
    u = 'https://press.example.com/article/42?'
    for k in ('room', 'channel', 'group', 'ch', 'chat', 'invite', 'chat_id', 'thread'):
        assert C.clean(u + k + '=PrivateAlpha') == u[:-1] and 'PrivateAlpha' not in C.ident(u + k + '=PrivateAlpha'), k
    assert C.clean('https://a.com/?id=PrivateAlpha') == 'https://a.com/' and C.clean('https://www.x.co.kr/news/articleView.html?idxno=123&page=2') == 'https://www.x.co.kr/news/articleView.html?idxno=123'
    a, b = (f'https://press.example.com/view?cid={i}' for i in (100, 101))
    assert C.clean(a) != C.clean(b) and C.ident(a) != C.ident(b) and C.clean('https://p.com/v?cid=nl_daily') == 'https://p.com/v'
    assert C.ident('https://P.com/v/?b=1&a=2&utm_source=x') == C.ident('https://p.com/v?a=2&b=1')


def test_exam_missing():
    """시험 답에서 빠진 번호는 맞힌 것이 아니라 틀린 것이다"""
    right = lambda step, s, u: json.dumps([x for x in json.loads(again(u)) if C.EXAM[int(x['id'][1:])][4]])  # noqa: E731
    assert C.exam(right) == [i for i, e in enumerate(C.EXAM) if not e[4]]
    assert C.exam(lambda step, s, u: again(u)) == [] and C.exam(lambda step, s, u: '[]') == list(range(len(C.EXAM)))


def test_send_moved():
    """보내는 사이 한 건의 판이 바뀌어도 목록을 다시 만들어 보내고, 거두는 것은 다른 항목의 오류에 밀리지 않는다"""
    import copy
    L, *_ = go([story(1), story(2)], [ans(1), ans(2)])
    box = {'stories': [story(1, cancel=True), story(2), story(3)]}
    st = json.load(open(f'{L}/share/check.json'))
    st['items']['s3'] = copy.deepcopy(st['items']['s2'])
    now = copy.deepcopy(box)
    now['stories'][2]['rev'] = 2
    json.dump(now, open(f'{L}/share/news.json', 'w'))
    C.send(L, box, st, '2026-12-25T13:00:00+09:00')
    x = {y['id']: y for y in lane.items(L)}
    assert x['news:s1'].get('off') and not x['news:s2'].get('off') and 'news:s3' not in x
    real = lane.put                                                 # 매번 다른 한 건이 걸려도 거두는 것은 나간다
    lane.put = lambda L_, f, new, now_, today=None: (_ for _ in ()).throw(ValueError('x')) if len(new) > 1 or not new[0].get('off') and new[0]['id'] == 'news:s2' else real(L_, f, new, now_, today)
    try:
        L, *_ = go([story(1), story(2)], [ans(1), ans(2)])
        json.dump({'stories': [story(1, cancel=True), story(2)]}, open(f'{L}/share/news.json', 'w'))
        r = C.send(L, json.load(open(f'{L}/share/news.json')), json.load(open(f'{L}/share/check.json')), '2026-12-25T13:00:00+09:00')
    finally:
        lane.put = real
    x = {y['id']: y for y in lane.items(L)}
    assert x['news:s1'].get('off') and r[2] == 1



def test_sister_outlets():
    """같은 운영사의 다른 나라 주소나 언어판은 따로 취재한 둘로 세지 않는다"""
    other = 'The company lifted its forecast for 2027 sales to $12 billion, up from $10 billion, executives told us in an interview. ' + 'Different words fill this second page entirely. ' * 12
    two = [{'no': i, 'by': '직접 취재', 'origin': None} for i in (1, 2)]
    for a, b, sure in (('https://www.caixin.com/1', 'https://www.caixinglobal.com/1', '보도'), ('https://www.handelsblatt.com/1', 'https://www.handelsblatt.de/1', '보도'), ('https://www.joongang.co.kr/1', 'https://koreajoongangdaily.joins.com/1', '보도'), ('https://www.axios.com/1', 'https://www.cnbc.com/1', '확인')):
        p = {a: BODY, b: other}
        c = go([story(src=[{'name': 'x', 'url': u} for u in p], items=[])], [ans(docs=two)], get=lambda u, ua: (u, p[u]))[1]['items']['s1']
        assert c['sure'] == sure, (a, b, c['sure'])
    assert not C.kin('https://www.ft.com/1', 'https://www.microsoft.com/1') and C.kin('https://www.ft.com/1', 'https://www.ftchinese.com/1')


def test_review_b():
    """12/25 아스트라 반론: 번호 칸의 이름, 다른 글로 열리는 공개 주소, 이름 앞뒤만 겹친 매체, 옛 기록의 주소"""
    for u in ('https://a.com/v?cid=PrivateAlpha7', 'https://a.com/v?id=Room12', 'https://a.com/v?articleid=abcd12', 'https://a.com/v?doc=PrivateAlpha7'):
        assert '?' not in C.clean(u), u
    for u in ('https://a.com/v?cid=100', 'https://a.com/v?idxno=2026122312345', 'https://a.com/v?aid=A2026122300123', 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'):
        assert '?' in C.clean(u), u
    assert C.clean('https://www.sec.gov/ix?doc=/Archives/edgar/data/1/a.htm').endswith('a.htm')
    assert not C.same('https://a.com/v?slug=normal-story') and not C.same('https://a.com/v?id=breaking-news') and C.same('https://a.com/v?id=123&utm_source=x&room=PrivateAlpha')
    assert C.ident('https://a.com/v?ArticleID=1') != C.ident('https://a.com/v?articleid=1')
    assert not C.kin('https://example.com/1', 'https://anotherexample.com/1') and not C.kin('https://www.reuters.com/1', 'https://reutersagency.com/1')
    assert C.pubsrc([{'name': 'a', 'url': 'https://a.com/v?cid=PrivateAlpha7'}, {'name': 'b', 'url': 'https://b.com/v?slug=x'}, {'name': 'c', 'url': 'https://c.com/v?id=12'}]) == [{'name': 'a'}, {'name': 'b'}, {'name': 'c', 'url': 'https://c.com/v?id=12'}]
    a = ans(docs=[{'no': 1, 'by': '직접 취재', 'origin': None}])                  # 확인한 글과 다른 글이 열릴 주소는 공개 출처로 내보내지 않는다
    p = {'https://press.example.com/v?slug=story-one': BODY}
    c = go([story(src=[{'name': 'x', 'url': u} for u in p], items=[])], [a], get=lambda u, ua: (u, p[u]))[1]['items']['s1']
    assert 'slug' not in json.dumps(c.get('src')) and not c.get('open'), c
    L, st, *_ = go([story()], [ans()])                                  # 옛 기록에 남은 주소는 다음 회차에 정제된다
    st['items']['s1']['src'] = [{'name': 'x', 'url': 'https://press.example.com/a?cid=PrivateAlpha7'}]
    json.dump(st, open(f'{L}/share/check.json', 'w'))
    st2 = go([story()], [{}], L)[1]
    assert 'PrivateAlpha' not in json.dumps(st2) and 'PrivateAlpha' not in json.dumps(lane.items(L))


for k, f in list(globals().items()):
    if k.startswith('test_'):
        f()
        print('통과', k)
