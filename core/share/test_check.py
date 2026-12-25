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
    return {'id': f's{i}', 'found': True, 'docs': [1], 'on': ['AAA'], 'line': LINE, 'nums': [{'what': '매출 전망', 'v': 120, 'u': '억 달러', 'period': 'FY2027'}, {'what': '없는 숫자', 'v': 77, 'u': '%', 'period': '2027'}], 'part': '성장', 'why': '성장 추정과 견줄 것', **k}


def go(stories, a, L=None, get=lambda u, ua: BODY, items=()):
    if not L:
        L = tempfile.mkdtemp()
        os.makedirs(f'{L}/wealth')
    os.makedirs(f'{L}/share', exist_ok=True)
    json.dump({'stories': stories}, open(f'{L}/share/news.json', 'w'))
    sent = []
    st, calls, none, put = C.run(L, NOW, lambda step, s, u: sent.append(u) or json.dumps(a), get, list(items), NAMES, 'ua')
    return L, st, calls, put, sent


def test_match_and_send():
    L, st, calls, put, sent = go([story()], [ans()])
    c = st['items']['s1']
    assert (c['ok'], c['seen'], c['sure'], c['open']) == (True, '공시', '확인', True) and len(c['nums']) == 1 and put == (1, 0, 0)
    assert 't.me' not in json.dumps(lane.items(L)) and lane.take(L, 'fund', NOW)[0]['line'] == LINE
    assert go([story()], [ans()], L)[2] == 0                          # 같은 판은 다시 묻지 않는다


def test_block():
    for k in ({'line': '에이사가 2027년 매출 전망을 130억 달러로 올렸다.'}, {'line': BODY[:90]}, {'docs': [9]}, {'found': None}, {'line': '비밀방이 전한 말로는 에이사가 매출 전망을 120억 달러로 높였다고 하니 사야 한다.'}):
        L, st, *_ = go([story()], [ans(**k)])
        assert 'ok' not in st['items']['s1'] and not lane.items(L) and st['left'] == 1, k
    for k in ({'found': False}, {'on': []}, {'on': ['BBB']}):
        L, st, *_ = go([story()], [ans(**k)])
        assert st['items']['s1']['ok'] is False and not lane.items(L) and st['ok'], k


def test_no_source():
    L, st, calls, *_ = go([story()], [], get=lambda u, ua: '')
    assert calls == 0 and st['left'] == 1
    go([story()], [], L, get=lambda u, ua: '')
    assert go([story()], [], L, get=lambda u, ua: '')[1]['items']['s1']['ok'] is False


def test_paid_stays_private():
    hk = {'i': 'R:1', 'from': 'hk', 'on': ['AAA'], 'text': BODY, 'at': NOW, 'urls': ['https://www.hankyung.com/1'], 'src': [{'name': '한경', 'url': 'https://www.hankyung.com/1'}]}
    L, st, *_ = go([story(items=['R:1'], src=[])], [ans()], items=[hk])
    assert st['items']['s1']['seen'] == '기사 원문' and st['items']['s1']['open'] is False and lane.items(L)[0]['open'] is False


def test_withdraw():
    L, *_ = go([story()], [ans()])
    lane.take(L, 'fund', NOW)
    assert go([story(cancel=True)], [], L)[3] == (0, 1, 0) and lane.take(L, 'fund', NOW)[0]['off']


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
    assert C.apply({'stories': [story(rev=2)]}, st)['stories'][0]['line'] != LINE


for k, f in list(globals().items()):
    if k.startswith('test_'):
        f()
        print('통과', k)
