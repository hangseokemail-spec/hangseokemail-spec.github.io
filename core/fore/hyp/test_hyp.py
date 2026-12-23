"""지어낸 가설과 주가로 끝까지 돌려 본다. python3 core/fore/hyp/test_hyp.py"""
import json
import os
import tempfile

import hyp


def fails(f, *a):
    try:
        f(*a)
    except (AssertionError, SystemExit):
        return True
    return False


def main():
    d = tempfile.mkdtemp(); hyp.LOG = os.path.join(d, 'log.jsonl'); hyp.PX = d; L = lambda: hyp.lines()[0]; t0 = '2030-01-07T09:00:00Z'
    # 월요일 2030-01-07부터 닷새. AAA는 셋째 날 배당 10, BBB는 제자리
    for t, c, dv in (('AAA', [100, 100, 90, 90, 95], [[20300109, 10]]), ('BBB', [50, 50, 50, 50, 50], [])):
        json.dump({'k': t, 'd0': 20300107, 'dd': [1] * 4, 'c': c, 'dv': dv}, open(os.path.join(d, t + '.json'), 'w'))
    tr = lambda w, when='2030-01-05': {'when': when, 'where': w, 'what': '지어냄', 'url': 'https://example.com', 'other': '지어냄'}
    card = {**{k: '지어냄' for k in hyp.CARD}, 'traces': [tr('가'), tr('나')], 'follows': '없음', 'id': 'h1', 'p': .3, 'base': .2, 'until': '2030-03-31'}
    hand = {'type': 'hand', 'how': '지어냄'}

    def chk(i, r=hand, a=.8, b=.2, g='실적', lead=True, due='2030-01-11', kind='판단', w=.1):
        G = lambda v: {'kind': kind, 'ref': '지어냄', 'range': [max(v - w, .001), v + w], 'n': 500, 'k': 1}
        return {'id': i, 'hyp': 'h1', 'q': '지어냄', 'due': due, 'src': '지어냄', 'resolve': r, 'if_true': a, 'if_false': b, 'basis': {'if_true': G(a), 'if_false': G(b)}, 'base': .5, 'group': g, 'shares': '없음', 'lead': lead, 'by': '시험'}

    # 카드: 빈칸, 한 곳뿐인 흔적, 아직 안 나온 흔적, 없는 옛 가설은 받지 않는다. 흔적만으로는 확률이 움직이지 않는다
    hyp.add(card, t0)
    assert all(fails(hyp.add, {**card, **x}, t0) for x in ({}, {'id': 'x', 'retention': ''}, {'id': 'x', 'traces': [tr('가')] * 2}, {'id': 'x', 'follows': 'h9'}))
    assert fails(hyp.add, {'hyp': 'h1', 'traces': [tr('다', '2031-01-01')]}, t0); hyp.add({'hyp': 'h1', 'traces': [tr('다')]}, t0); assert hyp.state(L())['h1']['p'] == .3
    # 확인할 일: 비가 1.5배 안이면 거절. 드물지만 센 증거(2% 대 0.2%)는 빈도를 대면 받고 판단만으로는 안 받는다
    assert fails(hyp.add, chk('x', a=.6, b=.5), t0) and fails(hyp.add, chk('x', due='2030-01-01'), t0) and fails(hyp.add, chk('x', {'type': 'hand'}), t0) and fails(hyp.add, chk('x', a=.02, b=.002, w=.001), t0)
    bad = chk('x', kind='빈도'); bad['basis']['if_true']['n'] = 5; assert fails(hyp.add, bad, t0)
    hyp.add(chk('rare', a=.02, b=.002, w=.001, kind='빈도', g='드묾', due='2030-02-01'), t0)
    # 대표는 묶음에 하나. 주가는 대표가 못 된다
    hyp.add(chk('lead'), t0); assert fails(hyp.add, chk('two'), t0) and fails(hyp.add, chk('px', {'type': 'px', 's': 'AAA', 'b': 'BBB', 'kind': 'beat'}, g='주가'), t0)
    hyp.add(chk('two', lead=False), t0); hyp.add(chk('beat', {'type': 'px', 's': 'AAA', 'b': 'BBB', 'kind': 'beat'}, g='주가', lead=False), t0)
    hyp.add(chk('dn', {'type': 'px', 's': 'AAA', 'kind': 'touch_dn', 'pct': -10}, g='주가', lead=False), t0); hyp.add(chk('lost', g='없는 자료'), t0)
    assert abs(next(r for r in L() if r.get('id') == 'lead')['p'] - .38) < 1e-9
    assert hyp.settle({}, '2030-01-11') == []                       # 기한 날에는 아직 세지 않는다
    o = dict(hyp.settle({}, '2030-01-12'))
    assert o['beat']['hit'] == 1 and abs(o['beat']['value'] - 5.56) < .01 and o['dn'] == {'hit': 1, 'when': '2030-01-09', 'value': -10.0}, o
    assert hyp.state(L())['h1']['p'] == .3                          # 주가로는 가설이 움직이지 않는다
    hyp.settle({k: {'hit': 1, 'at': '2030-01-11', 'src': 'a'} for k in ('lead', 'two')} | {'lost': {'hit': None, 'why': '공개하지 않음'}}, '2030-01-12')
    h = hyp.state(L())['h1']; assert abs(h['p'] - .6316) < 1e-3 and h['firm'] == .3 and h['span'][0] < h['p'] < h['span'][1], h      # 아스트라의 보기: 30%에 4배를 한 번만 세면 63.2%
    assert fails(hyp.add, chk('late', g='없는 자료'), '2030-01-12T00:00:00Z') and fails(hyp.settle, {'rare': {'hit': 0, 'at': '2030-01-12', 'src': 'a'}}, '2030-01-12') and fails(hyp.settle, {'rare': {'hit': None, 'why': 'a'}}, '2030-01-12')
    hyp.settle({'rare': {'hit': 1, 'at': '2030-01-20', 'src': 'a'}}, '2030-01-21'); h = hyp.state(L())['h1']; assert abs(h['firm'] - .3 * 10 / (.3 * 10 + .7)) < 1e-6
    s = hyp.score(L(), '2030-01-21'); assert s['단기 예측']['수'] == 2 and s['단기 예측']['미확인'] == 1 and s['단기 예측']['평범한 예상과']['묶음'] == 1 and s['단기 예측']['우리'] == 38.4 and s['투자'] == {'수': 1, '이긴 비율': 100.0, '견준 것보다 더 번 %포인트': 5.6}, s
    # 장기 가설: 기한이 지나야 세고, 처음 확률과 고친 확률을 하루하루 견준다
    hyp.add({**card, 'id': 'h2', 'follows': 'h1', 'p': .5}, '2030-01-22T00:00:00Z'); hyp.show('2030-01-23')
    hyp.settle({i: {'hit': 1, 'at': '2030-03-01', 'src': 'a'} for i in ('h1', 'h2')}, '2030-03-01'); assert hyp.score(L(), '2030-03-01')['장기 가설']['수'] == 0
    g = hyp.score(L(), '2030-04-01')['장기 가설']; assert g['수'] == 2 and g['처음 확률'] == 37.0 and g['고친 것이 처음보다']['묶음'] == 1 and g['시험(판단까지 넣어 고침)'] < g['근거를 센 증거로 고침'] < 37, g
    assert fails(hyp.add, chk('w', g='새것', due='2030-05-01'), '2030-03-02T00:00:00Z')
    s = open(hyp.LOG, encoding='utf-8').read(); open(hyp.LOG, 'w', encoding='utf-8').write(s.replace('"p": 0.3,', '"p": 0.9,', 1)); assert fails(hyp.lines)
    print('모두 통과')


if __name__ == '__main__':
    main()
