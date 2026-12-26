#!/usr/bin/env python3
"""claims.py 시험 — 지어낸 카드와 답으로. AI를 부르지 않는다."""
import copy
import gzip
import datetime as dt
import json
import os
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims as K  # noqa: E402

NOW = dt.datetime(2026, 12, 25, 12, tzinfo=K.KST)
CARD = {'thesis': '가', 'date': '2026-12-22', 'broker': '하나증권', 'title': '비밀 제목', 'check': {'ok': True, 'imported': '2026-12-22'}, 'tickers': ['MU', 'ZZZ', 'NVDA'], 'us_take': [{'who': '마이크론(MU)'}],
        'nums': [{'id': 'n1', 'what': 'MU 기업용 SSD 비중', 'value': '75', 'unit': '%', 'period': '1분기', 'kind': 'actual', 'ko': '기업용 SSD가 낸드 매출의 약 75%를 차지했다.', 'verified': True},
                 {'id': 'n2', 'what': '목표주가', 'value': '1,000', 'ko': '목표주가는 1,000달러다.', 'kind': 'target', 'verified': True},
                 {'id': 'n3', 'what': 'MU의 2분기 매출 전망', 'value': '680', 'period': '2분기', 'ko': '회사는 2분기 매출을 680억달러로 내다봤다.', 'kind': 'target', 'verified': True},
                 {'id': 'n4', 'what': 'MU 점유율', 'value': '30', 'ko': '점유율은 30%다.', 'kind': 'actual', 'verified': False}]}
OK = {'숫자': '예', '원문': '예', '날짜': '예', '새로움': '예', '이해관계': '모름'}


def x(**kw):
    return {**{'on': 'MU', 'kind': '사실', 'part': '수요', 'lean': '좋게', 'line': '1분기 낸드 매출의 약 75%가 기업용 SSD에서 나왔다.', 'nums': ['n1'], 'checks': dict(OK), 'take': True, 'why': '화면에 없는 숫자'}, **kw}


def test_judge():
    j = lambda a, day='': K.judge(a, CARD, ['MU', 'NVDA'], day)   # noqa: E731
    assert j(x())['take'] and 'code' not in j(x())
    for bad, word in ((x(nums=['n4'], line='점유율은 30%다.'), '확인된 숫자'), (x(nums=[]), '확인된 숫자'), (x(nums=['n2'], line='1,000달러로 봤다.'), '목표주가'), (x(line='1분기 낸드 매출의 약 80%가 기업용 SSD에서 나왔다.'), '80'),
                      (x(line='기업용 SSD 수요가 강하다.'), '숫자가 없음'), (x(line='기업용 SSD 비중이 75%라 매수할 만하다.'), '팔라는'), (x(checks={**OK, '새로움': '아니오'}), '다섯 기준'), (x(checks={**OK, '원문': '모름'}), '다섯 기준')):
        got = j(bad)
        assert not got['take'] and word in got['code'], (bad, got)
    assert '앞선 숫자' in j(x(), '2026-12-23')['code'] and j(x(), '2026-12-17')['take']
    assert j(x(nums=['n3'], line='2분기에는 680억달러어치를 팔 것으로 회사가 예상했다.', kind='전망'))['take'], '회사 전망은 목표주가가 아니다'
    assert j(x(line='2026년 1분기 낸드 매출의 약 75%가 기업용 SSD에서 나왔다.'))['take'], '날짜는 숫자로 세지 않는다'
    assert j(x(on='ZZZ')) is None and j(x(kind='소문')) is None and j(x(checks={})) is None
    assert not j(x(take=False))['take']
    assert '주제' in j(x(on=K.MARKET))['code'] and '가릴지' in j(x(on=K.MARKET, kind='전망', topic='신용'))['code']
    assert j(x(on=K.MARKET, kind='전망', topic='신용', due='2027-03-31', measure='3월 말 하이일드 스프레드가 4% 이상인지'))['take']
    assert '가릴지' in j(x(on=K.MARKET, kind='전망', topic='신용', due='2027-03-31', measure='경기 상황'))['code']


def test_twist():
    ns = [{'id': 'n1', 'what': '기업용 SSD 비중', 'value': '75', 'unit': '%', 'period': 'FY27 1분기', 'kind': 'actual', 'verified': True, 'ko': 'FY27 1분기 낸드 매출에서 기업용 SSD가 차지한 비중은 75%로 증가했다.'}]
    card = {'date': '2026-12-22', 'nums': ns + [{**ns[0], 'id': 'n2', 'what': '12개월 뒤 값', 'value': '250', 'unit': '달러', 'kind': 'target', 'ko': '250달러로 봤다.'}]}
    why = lambda line, **k: K.judge(x(line=line, **{'nums': ['n1'], **k}), card, ['MU'], '').get('code') or ''   # noqa: E731
    assert why('낸드에서 기업용 SSD의 몫이 2027 회계연도 1분기에 75%까지 늘었다.') == ''
    assert '방향' in why('낸드에서 기업용 SSD의 몫이 75%로 줄었다.')
    assert '기간' in why('낸드에서 기업용 SSD의 몫이 2027년 4분기에 75%까지 늘었다.')
    assert '단위' in why('기업용 SSD에서 번 돈이 75억달러로 늘었다.')
    assert '옮김' in why(ns[0]['ko'])
    for bad in ('적정가치를 75달러로 봤다.', '앞으로 75% 더 오를 여지가 있다.', '투자등급을 매입으로 올렸고 비중은 75%다.'):
        assert '목표주가' in why(bad), bad
    assert '목표주가' in why('일 년 뒤 250달러가 된다고 봤다.', nums=['n2'])
    assert not K.TARGET.search('투자등급 회사채 발행이 늘었다.') and not K.TARGET.search('자사주 매입으로 주식 수가 줄었다.')
    # 글만 틀린 줄은 한 번 고쳐 쓴다. 고쳐도 틀리면 빠진다
    one = lambda line: K.rewrite('c', [K.judge(x(line=ns[0]['ko'], nums=['n1']), card, ['MU'], '')], card, ['MU'], {}, lambda *a: [{'n': 0, 'line': line}])[0]   # noqa: E731
    assert one('낸드에서 기업용 SSD의 몫이 1분기에 75%까지 늘었다.')['take'] and not one('75억달러로 줄었다.')['take']


def test_astra():
    """아스트라가 12/25에 뚫어 보인 것"""
    card = {'date': '2026-12-20', 'broker': '하나증권', 'thesis': '가', 'check': {'ok': True, 'imported': '2026-12-22'}, 'tickers': ['AAA', 'BBB'], 'nums': [{'id': 'n1', 'what': 'AAA 매출 증가율', 'value': '12', 'unit': '%', 'period': '2026년 3분기', 'kind': 'actual', 'ko': '3분기 매출이 12% 증가', 'verified': True}]}
    why = lambda line, **k: K.judge(x(line=line, **{'on': 'AAA', **k}), card, ['AAA', 'BBB'], '', '2026-12-25').get('code') or ''   # noqa: E731
    assert why('2026년 3분기에 판 금액, 곧 매출이 12% 늘었다.') == ''
    for line in ('분기 매출이 12% 늘어 TP는 USD250이다.', '3분기 매출이 12% 늘어 BUY와 Overweight를 유지했다.', '3분기 매출이 12% 늘어 적정가를 높여 잡았다.'):
        assert '목표주가' in why(line), line
    assert '카드에 없는 숫자' in why('분기 매출이 12% 늘어 값은 USD250이다.')
    assert '다른 회사' in why('2026년 3분기에 매출이 12% 늘었다.', on='BBB') and '다른 지표' in why('2026년 3분기 영업이익률이 12% 올랐다.')
    macro = dict(on=K.MARKET, kind='전망', topic='금리·물가', measure='소비자물가')
    assert '가릴지' in why('매출이 12% 늘 것으로 봤다.', due='2026-12-22', **macro) and '가릴지' in why('매출이 12% 늘 것으로 봤다.', due='2027-99-99', **macro)
    assert K.house('어느증권 / 목표주가 250달러') == '증권사' and not K.TARGET.search('Best Buy의 재고가 25pt 줄었다.')
    for bad in ({'date': '2027-12-25'}, {'date': '2026-99-99'}, {'check': {'ok': False}}, {'check': None}, {'broker': None}, {'broker': ' '}, {'check': {'ok': True}}, {'check': {'ok': True, 'seal': '옛것'}}, {'thesis': ''}):
        assert not K.good({**card, **bad}, NOW), bad
    new = [K.judge(x(line='2026년 3분기에 매출이 12% 늘었다.', on='AAA'), card, ['AAA'], '')]
    assert K.second('c', new, card, lambda *a: [{'n': 0, 'same': '예'}])[0]['take'] and not K.second('c', new, card, lambda *a: [{'n': 0, 'same': '아니오'}])[0]['take'] and not K.second('c', new, card, lambda *a: [])[0]['take']


def test_astra2():
    """두 번째 점검에서 뚫린 것"""
    def why(line, what, v, u, ko, per='2026년 3분기', thesis='요지', **k):
        c = {'date': '2026-12-20', 'thesis': thesis, 'tickers': ['AAA'], 'nums': [{'id': 'n1', 'what': what, 'value': v, 'unit': u, 'period': per, 'kind': 'actual', 'ko': ko, 'verified': True}]}
        return K.judge(x(line=line, **{'on': 'AAA', **k}), c, ['AAA'], '', '2026-12-25').get('code') or ''
    assert '부호' in why('영업이익률은 +12%다.', '영업이익률', '-12', '%', '영업이익률 -12%') and '부호' in why('영업이익률은 -12%다.', '영업이익률', '12', '%', '영업이익률 12%')
    assert why('영업이익률이 12% 적자를 냈다.', '영업이익률', '-12', '%', '영업이익률 -12%') == '' and '단위' in why('영업이익률은 12%p다.', '영업이익률', '12', '%', '영업이익률 12%')
    assert '옮김' in why('매출이 12% 늘었다.', '매출 증가율', '12', '%', '매출 12% 증가', thesis='분기 매출이 12% 늘었다.')
    for say in ('사라.', '사세요.', '팔아라.', '파십시오.'):
        assert '팔라는' in why(f'매출이 12% 줄었지만 지금 이 주식을 {say}', '매출 증감률', '-12', '%', '매출 12% 감소'), say
    assert not K.TRADE.search('일자리 12만 개가 사라졌다. 회사라고 다르지 않다.')
    assert why('채권의 공정가치 평가손실은 12억원에 그쳤다.', '채권 공정가치 평가손실', '12', '억원', '평가손실 12억원') == '' and why('영업 마진은 12%다.', '영업이익률', '12', '%', '영업이익률 12%') == ''
    assert why('미국 10년물 국채금리는 4%다.', '미국 10Y 국채금리', '4', '%', '국채금리 4%', per='2026-11', on=K.MARKET, topic='금리·물가') == ''
    assert K.house(['삼성증권']) == '증권사'
    y = {'on': ['AAA'], 'line': 'ㄱ', 'nums': [], 'take': True, 'kind': '사실', 'lean': '좋게'}
    assert not K.second('c', [y], {}, lambda *a: [{'n': 0, 'same': '아니오'}, {'n': 0, 'same': '예'}])[0]['take']


def test_event():
    """숫자 없는 큰 사건은 원문에서 확인된 것만, 누가 사고팔았다는 사실은 권유로 보지 않는다"""
    c = {'date': '2026-12-20', 'thesis': '가', 'tickers': ['AAA', 'BBB'], 'nums': []}
    e = x(on='AAA', nums=[], event='계약', line='2026년 12월 최대 고객과 맺은 공급 계약이 해지됐다.', checks={**OK, '숫자': '아니오'}, lean='나쁘게')
    j = lambda **k: K.judge({**e, **k}, {**c, 'why_now': '2026-12'}, ['AAA'], '', '2026-12-25')   # noqa: E731
    src = 'On December 3, AAA said its largest customer terminated the\nsupply agreement. 3 million units'
    g = {'n': 0, 'found': '예', 'quote': 'its largest customer terminated the supply agreement', 'when': 'On December 3', 'date': '2026-12-03'}
    go = lambda src=src, row=None, **k: K.events('c', [row or j()], c, lambda *a: [{**g, **k}], src)[0]   # noqa: E731
    assert j()['take'] and go()['take'] and go()['proof']['date'] == '2026-12-03'
    for bad in (dict(found='아니오'), dict(quote='its largest customer cancelled the supply agreement'), dict(date='2026-11-03'), dict(date=''), dict(date='2027-12-03'), dict(when='last week'), dict(src='')):
        assert not go(**bad)['take'], bad
    assert not go(row=j(line='2026년 12월 700만 대짜리 공급 계약이 해지됐다.'))['take']
    assert not K.events('c', [j()], c, lambda *a: [g, {**g, 'found': '아니오'}], src)[0]['take']
    assert not j(event='소문')['take'] and not j(kind='전망')['take'] and not j(line='계약 해지로 목표주가가 내려갔다.')['take'] and not j(checks={**e['checks'], '날짜': '아니오'})['take']
    for ok in ('12월 첫 주에 기관이 반도체주를 순매수했다.', '최고경영자가 11월에 보유 주식을 매도했다.', '신용매수 잔고가 2년 동안 늘었다.', '외국인 매도세가 약해졌다.', '연기금이 매수한 주식이 늘었다.'):
        assert not K.TRADE.search(K.FLOW.sub(' ', ok)), ok
    for no in ('기관이 매수했으니 지금 매수하라.', '기관을 따라 순매수해야 한다.', '매도해야 한다.', '순매수 추천 종목이다.', '비중을 늘려라.', '투자자는 매수할 만하다.'):
        assert K.TRADE.search(K.FLOW.sub(' ', no)), no


def test_astra3():
    """두 번째 점검의 나머지"""
    two = K.once([K.judge(x(), CARD, ['MU'], ''), K.judge(x(line='기업용 SSD가 1분기 낸드 매출의 75%였다.'), CARD, ['MU'], ''), K.judge(x(on=K.MARKET, topic='기업 이익'), CARD, ['MU'], '')])
    assert [y['take'] for y in two] == [True, False, True]
    n = {'what': '증가율', 'unit': '%', 'period': '2026-11'}
    assert K.number({**n, 'value': 0})['v'] == 0 and K.number({**n, 'value': '10~12'})['v'] == 11 and K.number({**n, 'value': None}) is None and K.number({**n, 'value': '-3'})['v'] == -3
    assert K.same_month('2026년 11월', '2026-11') and not K.same_month('2026년 11월', '2026-10') and not K.same_month('2025년 11월', '2026-11') and K.same_month('2026년 3분기', '2026-09') and K.same_month('', '2026-11')
    assert all(K.mark({**CARD, k: '고침'}) != K.mark(CARD) for k in ('risks', 'flow', 'title', 'why_now'))
    assert not K.one_sided([], NOW, '/x') and K.sides([{'on': [K.MARKET], 'lean': '좋게', 'take': True, 'date': '2026-12-22', 'market': {'topic': '신용'}}], NOW, '/x') == {**{t: '없음' for t in K.TOPICS}, '신용': '좋게'}
    c = {'tickers': ['AAPL', 'MSFT'], 'nums': []}
    assert not K.moved({'on': 'AAPL'}, '서비스 매출이 늘었다.', [{'what': '서비스 매출', 'ko': '늘었다'}], c) and K.moved({'on': 'AAPL'}, '서비스 매출이 늘었다.', [{'what': 'MSFT 매출', 'ko': '늘었다'}], c)


def test_until():
    with tempfile.TemporaryDirectory() as top:
        K.write(os.path.join(top, 'data/TSM.json'), {'meta': {'next_earn': '2027-01-14'}})
        assert K.until(top, 'TSM', '2026-12-22') == '2027-01-14' and K.until(top, 'TSM', '2027-01-20') == '2027-03-06' and K.until(top, 'ZZ', '2026-12-22') == '2027-02-05'
        r = {'on': ['TSM'], 'take': True, 'date': '2026-12-22', 'until': '2027-01-14'}
        assert K.live(r, NOW, top) and not K.live(r, NOW.replace(year=2027, month=1, day=14), top)
        K.write(os.path.join(top, 'core/radar/period/TSM.json'), {'announced': '2026-12-22'})
        assert not K.live(r, NOW, top), '발표한 날의 리포트는 발표 전 글일 수 있다'


def test_sides():
    row = lambda lean: {'on': [K.MARKET], 'lean': lean, 'take': True, 'date': '2026-12-22'}   # noqa: E731
    assert K.one_sided([row('좋게')], NOW, '/x') and not K.one_sided([row('좋게'), row('나쁘게')], NOW, '/x')


def test_tag():
    with tempfile.TemporaryDirectory() as hub:
        card = {**CARD, 'nums': [{**CARD['nums'][0], 'id': 'n1', 'kind': 'actual'}, {**CARD['nums'][0], 'id': 'n2', 'kind': 'estimate'}, {**CARD['nums'][0], 'id': 'n3', 'kind': 'actual'}]}
        for n in card['nums']:
            n['period'] = '2026년 11월'
        row = {'id': '20261222-aaaaaa-1', 'rev': 1, 'card': '20261222-aaaaaa', 'on': [K.MARKET], 'take': True, 'date': '2026-12-22', 'nums': ['n1', 'n2', 'n3']}
        x = {'series': 'fred:UNRATE', 'period': '2026-11'}
        n = []
        ask = lambda *a: n.append(1) or {f"{row['id']}/n1": x, f"{row['id']}/n2": x, f"{row['id']}/n3": {**x, 'series': 'fred:없음'}}   # noqa: E731
        go = lambda: K.tag([row], {row['card']: card}, NOW, hub, ask)   # noqa: E731
        go()
        assert not n and 'tags' not in row, '통계 목록이 없으면 묻지 않는다'
        K.write(os.path.join(hub, 'core/regime/series.json'), {'count': {'fred:UNRATE': '실업률'}})
        go(), go()
        assert len(n) == 1 and {k: v for k, v in row['tags'].items() if k != 'ver'} == {'n1': x}, '전망치와 목록에 없는 이름은 달지 않는다'


def test_run():
    with tempfile.TemporaryDirectory() as d:
        L, hub, top = (os.path.join(d, k) for k in ('L', 'hub', 'top'))
        put = lambda *p, o: K.write(os.path.join(*p), o)   # noqa: E731
        put(L, 'reports/cards/2026-12/20261222-aaaaaa.json', o=CARD)
        os.makedirs(os.path.join(L, 'wealth'))
        put(top, 'data/reports.json', o={'MU': {}, 'NVDA': {}})
        put(top, 'data/MU.json', o={'ko': '마이크론', 'points': [['가', '지금 화면의 글']]})
        put(hub, 'core/radar/period/MU.json', o={'announced': '2026-12-17'})
        seen, answer = [], [x(), x(line='낸드 이야기', take=False, checks={**OK, '새로움': '아니오'}, why='이미 화면에 있음'), x(on=K.MARKET, part='시장', line='낸드 매출의 약 75%가 기업용이다.', topic='기업 이익')]

        def ask(cid, system, user):
            if isinstance(answer, Exception):
                raise answer
            if cid.endswith('-확인'):
                return [{'n': n, 'same': '예'} for n in range(9)]
            seen.append(user)
            return copy.deepcopy(answer)
        go = lambda now=NOW: K.run(L, hub, top, now, ask)   # noqa: E731
        go()
        priv, pub = K.load(L, 'share/reports.json'), K.load(top, 'data/report_notes.json')
        assert '지금 화면의 글' in seen[0] and 'ZZZ, ' not in seen[0].split('\n')[0]
        assert priv['ok'] and len(priv['rows']) == 3 and len(pub['companies']['MU']) == 1 and pub['companies']['MU'][0]['broker'] == '하나증권'
        assert priv['one_sided'] and K.load(L, 'share/lane/out/reports.json')['today']['none_against'] is True
        assert [(p['topic'], p['house']) for r in priv['rows'] if r['on'] == [K.MARKET] for p in [K.parcel(r, CARD, NOW, hub)]] == [('기업 이익', '하나증권')]
        text = json.dumps(pub, ensure_ascii=False)
        assert '비밀 제목' not in text and '화면에 없는 숫자' not in text and 'aaaaaa' not in text and '기업용이다' not in text and set(pub['companies']['MU'][0]) == set(K.PUBLIC)
        box = {p['on'][0] if p['on'] else p['about']: p for p in K.lane().items(L)}
        assert set(box) == {'MU', '시장'} and box['MU']['nums'] == [{'what': 'MU 기업용 SSD 비중', 'v': 75.0, 'u': '%', 'period': '1분기'}] and box['MU']['open'] is False
        assert [p['id'] for p in K.lane().take(L, 'top100', NOW.isoformat())] == [box['MU']['id']] and [p['about'] for p in K.lane().take(L, 'regime', NOW.isoformat())] == ['시장']
        assert not K.lane().log(L, 'top100', 'used'), '화면이 아직 안 읽으면 반영으로 적지 않는다'
        open(os.path.join(top, 'index.html'), 'w').write("fetch('data/report_notes.json')")
        ns = [r['n'] for r in priv['rows']]
        box = os.path.join(hub, 'core/map/inbox')
        said = K.load(box, os.listdir(box)[0])
        assert [y['app'] for y in said] == ['top100', 'regime'] and '회사 1곳에 1줄' in said[0]['what'] and '시장 이야기 1줄' in said[1]['what'] and '비밀' not in str(said)
        os.remove(os.path.join(box, os.listdir(box)[0]))
        go()
        assert len(seen) == 1 and [r['n'] for r in K.load(L, 'share/reports.json')['rows']] == ns, '바뀌지 않은 카드는 다시 묻지 않는다'
        assert not os.listdir(box), '새로 본 것이 없으면 적지 않는다'
        put(L, 'reports/cards/2026-12/20261222-aaaaaa.json', o={**CARD, 'thesis': '나'})
        answer[0]['line'] = '낸드 매출의 약 75%를 기업용 SSD가 냈다.'
        go()
        assert len(K.lane().log(L, 'top100', 'used')) == 1 and not K.lane().take(L, 'top100', NOW.isoformat())
        r = next(r for r in K.load(L, 'share/reports.json')['rows'] if '기업용 SSD가' in r['line'])
        assert r['rev'] == 2 and r['n'] > max(ns), '고친 줄은 새 번호'
        put(hub, 'core/radar/period/MU.json', o={'announced': '2027-03-20'})
        assert K.todo(L, NOW, K.load(L, 'share/reports.json'))[0] == []
        go()
        assert not K.load(top, 'data/report_notes.json')['companies'] and {p['about']: bool(p.get('off')) for p in K.lane().items(L)} == {'회사': True, '시장': False}, '새 실적이 나오면 회사 줄은 내린다'
        put(L, 'reports/cards/2026-12/20261222-aaaaaa.json', o={**CARD, 'thesis': '다'})
        answer = RuntimeError('끊김')
        for n in range(5):
            go()
        priv = K.load(L, 'share/reports.json')
        assert priv['cards']['20261222-aaaaaa']['fail'] == K.MAXTRY and len(priv['rows']) == 3, '못 물으면 앞의 줄을 지우지 않고, 세 번까지만 다시 묻는다'
        assert not priv['ok'] and '세 번' in priv['bad'] and all(p.get('off') for p in K.lane().items(L)), '카드가 바뀌었는데 다시 못 봤으면 옛 줄을 가리고, 실패를 정상으로 적지 않는다'
        assert K.todo(L, NOW + dt.timedelta(days=1), priv)[0], '이튿날 한 번 더 묻는다'
        assert go()[-1] is False and (priv['cards']['20261222-aaaaaa'].update(at='2026-12-24T01:00:00+09:00') or put(L, 'share/reports.json', o=priv) or go()[-1] is True), '한 편도 못 물었으면 실패로 끝낸다'
        answer, good = [], open(os.path.join(L, 'share/reports.json')).read()
        go(NOW + dt.timedelta(days=1))
        assert K.load(L, 'share/reports.json')['bad'], '이유 없는 빈 답은 없음으로 받지 않는다'
        answer = [{'none': '회사 숫자가 없음'}]
        go(NOW + dt.timedelta(days=2))
        assert K.load(L, 'share/reports.json')['ok'] and not K.load(L, 'share/reports.json')['rows']
        open(os.path.join(L, 'share/reports.json'), 'w').write(good)
        os.rename(os.path.join(L, 'reports/cards'), os.path.join(L, 'reports/잠시'))
        try:
            go()
            raise AssertionError('카드 폴더를 못 읽었는데 빈 화면을 올렸다')
        except SystemExit:
            assert open(os.path.join(L, 'share/reports.json')).read() == good
        os.rename(os.path.join(L, 'reports/잠시'), os.path.join(L, 'reports/cards'))
        for broken in ('{"rows": [', '[]', 'false', '{}'):
            open(os.path.join(L, 'share/reports.json'), 'w').write(broken)
            try:
                go()
                raise AssertionError('깨진 장부를 덮어썼다')
            except SystemExit:
                assert open(os.path.join(L, 'share/reports.json')).read() == broken



def test_stamp():
    """새 줄에는 원문 번호와 쪽수를 붙이고, 이미 보낸 줄은 그대로 둬 판이 오르지 않게 한다"""
    c = {**CARD, 'made_at': '2026-12-22T09:00+09:00', 'reader': 'x', 'nums': [{**CARD['nums'][0], 'p': 3}]}
    r = {'id': '20261222-aaaaaa-123456', 'card': '20261222-aaaaaa', 'on': ['MU'], 'line': '낸드 매출의 약 75%가 기업용이다.', 'why': '수요가 기업 쪽으로 옮겨 감', 'lean': '좋게', 'kind': '사실', 'part': '성장', 'date': '2026-12-22', 'broker': '하나증권', 'nums': ['n1'], 'take': True, 'hide': False, 'checks': OK, 'until': '2027-12-31'}
    with tempfile.TemporaryDirectory() as L, mock.patch.object(K, 'live', lambda *a: True):
        os.makedirs(os.path.join(L, 'reports/deep/src'))
        with gzip.open(os.path.join(L, 'reports/deep/src/20261222-aaaaaa.txt.gz'), 'wt', encoding='utf-8') as f:
            f.write('[p 3] 75%')
        p = K.parcel(r, c, NOW, '.')
        q = K.stamp(p, c, L, {})
        assert q['nums'][0]['loc'] == 'p3' and q['read']['id'] == '20261222-aaaaaa' and len(q['read']['sha']) == 16 and q['read']['ok'] == '코드' and not K.lane().bad(q)
        assert K.stamp(p, c, L, {p['id']: p}) == p                                    # 전에 기록 없이 보낸 줄
        assert K.stamp(p, c, L, {p['id']: {**p, 'line': '옛 글'}})['read'] and K.stamp(p, c, L, {p['id']: q})['read']


if __name__ == '__main__':
    test_stamp()
    test_judge()
    test_twist()
    test_astra()
    test_astra2()
    test_event()
    test_astra3()
    test_until()
    test_sides()
    test_tag()
    test_run()
    print('통과')
