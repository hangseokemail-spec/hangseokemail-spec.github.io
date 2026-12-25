#!/usr/bin/env python3
"""python3 core/share/test_check.py — 지어낸 소식과 원문으로 맞추기, 막기, 보내기, 거두기를 확인한다. AI와 인터넷은 쓰지 않는다"""
import json
import os
import tempfile

import check as C
import lane

NOW = '2026-12-25T11:00:00+09:00'
NAMES = {'AAA': ('에이사', 'Alpha Corp'), 'BBB': ('비사', 'Beta Inc')}
BODY = 'Alpha Corp said on Tuesday it raised its 2027 revenue outlook to $12 billion from $10 billion. ' + 'More text about the company and its products. ' * 12
LINE = '에이사가 2027년 매출 전망을 100억 달러에서 120억 달러로 올렸다.'


def story(i=1, **k):
    return {'id': f's{i}', 'n': i, 'rev': 1, 'on': ['AAA'], 'line': '비밀방이 전한 말로는 에이사가 매출 전망을 120억 달러로 높였다고 한다.', 'kind': '전망', 'big': '바로', 'sure': '보도', 'dir': '좋음', 'fact_day': '2026-12-24', 'first_at': NOW, 'at': NOW, 'why': '성장 추정', 'checked': True,
            'items': ['C:x'], 'src': [{'name': '비밀방', 'url': 'https://t.me/x/1'}, {'name': 'SEC', 'url': 'https://www.sec.gov/a.htm'}], 'proof': [], 'origins': [], 'rooms': ['비밀방'], **k}


def ans(i=1, **k):
    return {'id': f's{i}', 'found': True, 'docs': [{'no': 1, 'by': '당사자', 'origin': None}], 'on': ['AAA'], 'line': LINE, 'nums': [{'what': '매출 전망', 'v': 120, 'u': '억 달러', 'period': 'FY2027'}, {'what': '없는 숫자', 'v': 77, 'u': '%', 'period': '2027'}], 'part': '성장', 'why': '성장 추정과 견줄 것', **k}


def go(stories, a, L=None, get=lambda u, ua: (u, BODY), items=(), now=NOW):
    if not L:
        L = tempfile.mkdtemp()
        os.makedirs(f'{L}/wealth')
    os.makedirs(f'{L}/share', exist_ok=True)
    json.dump({'stories': stories}, open(f'{L}/share/news.json', 'w'))
    sent = []
    st, calls, none, put = C.run(L, now, lambda step, s, u: sent.append(u) or json.dumps(a), get, list(items), NAMES, 'ua')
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
    assert grade({a: BODY, b: BODY}, [('직접 취재', None), ('직접 취재', None)]) == ('확인', '기사 원문', ['악시오스', 'CNBC'])
    assert grade({a: BODY, b: BODY}, [('직접 취재', None), ('모름', None)])[0] == '보도'
    q = BODY + ' Reuters first reported the news, according to people.'
    assert grade({a: q, b: q}, [('직접 취재', 'Reuters'), ('인용', 'Reuters')]) == ('보도', '기사 원문', ['로이터'])
    assert grade({a: q, b: q}, [('직접 취재', None), ('직접 취재', None)])[0] == '보도'
    assert grade({a: BODY}, [('당사자', None)])[0] == '보도'                   # 스스로 당사자라고 해도 주소가 공식이 아니면 보도
    t = 'https://www.trendforce.com/1'
    assert grade({t: BODY}, [('측정 기관', None)])[:2] == ('보도', '기사 원문')      # 전망치는 재는 값이 아니다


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


def test_apply():
    L, st, *_ = go([story(sure='소문')], [ans()])
    s = C.apply({'stories': [story(sure='소문')]}, st)['stories'][0]
    assert s['open'] and s['sure'] == '확인' and s['line'] == LINE and 't.me' not in json.dumps(s['src']) and s['origins']
    for b, c in ((story(rev=2, open=True), st), (story(open=True), None), (story(open=True), {'items': {'s1': {'rev': 1, 'ok': False}}})):
        x = C.apply({'stories': [b]}, c)['stories'][0]
        assert not x['open'] and not x['checked']                 # 맞추지 못한 이야기는 화면에도 판단에도 쓰지 않는다


for k, f in list(globals().items()):
    if k.startswith('test_'):
        f()
        print('통과', k)
