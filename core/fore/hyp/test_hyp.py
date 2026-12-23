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
    d = tempfile.mkdtemp(); hyp.LOG = os.path.join(d, 'log.jsonl'); hyp.PX = d
    # 월요일 2030-01-07부터 닷새. AAA는 셋째 날 배당 10, BBB는 제자리
    for t, c, dv in (('AAA', [100, 100, 90, 90, 95], [[20300109, 10]]), ('BBB', [50, 50, 50, 50, 50], [])):
        json.dump({'k': t, 'd0': 20300107, 'dd': [1] * 4, 'c': c, 'dv': dv}, open(os.path.join(d, t + '.json'), 'w'))
    tr = lambda w, when='2030-01-05': {'when': when, 'where': w, 'what': '지어냄', 'url': 'https://example.com', 'other': '지어냄'}
    card = {**{k: '지어냄' for k in hyp.CARD}, 'traces': [tr('가'), tr('나')], 'id': 'h1', 'p': .5, 'until': '2031-01-01'}; t0 = '2030-01-07T09:00:00Z'
    chk = lambda i, r, a=.8, b=.4, g='주가', due='2030-01-11': {'id': i, 'hyp': 'h1', 'q': '지어냄', 'due': due, 'src': '지어냄', 'resolve': r, 'if_true': a, 'if_false': b, 'base': .5, 'group': g, 'by': '시험'}
    hyp.add(card, t0); assert fails(hyp.add, card, t0) and fails(hyp.add, {**card, 'id': 'h2', 'moat': ''}, t0)
    assert fails(hyp.add, {**card, 'id': 'h3', 'traces': [tr('가')] * 2}, t0) and fails(hyp.add, {'hyp': 'h1', 'traces': [tr('다', '2031-01-01')]}, t0)
    hyp.add({'hyp': 'h1', 'traces': [tr('다')]}, t0); hyp.show('2030-01-08'); assert hyp.state(hyp.lines()[0])['h1']['p'] == .5   # 흔적만으로는 확률이 움직이지 않는다
    hyp.add(chk('beat', {'type': 'px', 's': 'AAA', 'b': 'BBB', 'kind': 'beat'}), t0)
    hyp.add(chk('dn', {'type': 'px', 's': 'AAA', 'kind': 'touch_dn', 'pct': -10}), t0)
    hyp.add(chk('call', {'type': 'hand', 'how': '지어냄'}, g='실적', due='2030-02-01'), t0)
    assert fails(hyp.add, chk('x', {'type': 'hand', 'how': 'a'}, .5, .45), t0) and fails(hyp.add, chk('y', {'type': 'hand'}), t0) and fails(hyp.add, chk('z', {'type': 'hand', 'how': 'a'}, due='2030-01-01'), t0)
    assert abs(hyp.lines()[0][2]['p'] - .6) < 1e-9
    assert hyp.settle({}, '2030-01-11') == []                       # 기한 날에는 아직 세지 않는다
    o = dict(hyp.settle({}, '2030-01-12'))
    assert o['beat']['hit'] == 1 and abs(o['beat']['value'] - 5.56) < .01 and o['dn'] == {'hit': 1, 'when': '2030-01-09', 'value': -10.0}, o
    p = hyp.state(hyp.lines()[0])['h1']['p']                          # 증거 2배, 같은 묶음의 둘째는 √2배
    assert abs(p / (1 - p) - 2 * 2 ** .5) < 1e-6 and hyp.settle({}, '2030-01-12') == []
    assert fails(hyp.settle, {'call': {'hit': 0, 'at': '2030-01-12', 'src': 'a'}}, '2030-01-12')      # 기한 전에 안 일어났다고 못 적는다
    hyp.settle({'call': {'hit': 1, 'at': '2030-01-20', 'src': 'a'}}, '2030-01-21')
    L = hyp.lines()[0]; assert hyp.score(L, '2030-01-21') == {'n': 2, 'days': 1, 'ours': 16.0, 'base': 25.0} and hyp.score(L, '2030-02-02')['n'] == 3
    hyp.settle({'h1': {'hit': 1, 'at': '2030-03-01', 'src': 'a'}}, '2030-03-01'); assert fails(hyp.add, chk('w', {'type': 'hand', 'how': 'a'}, due='2030-05-01'), '2030-03-02T00:00:00Z')
    s = open(hyp.LOG, encoding='utf-8').read(); open(hyp.LOG, 'w', encoding='utf-8').write(s.replace('"p": 0.5,', '"p": 0.9,', 1)); assert fails(hyp.lines)
    print('모두 통과')


if __name__ == '__main__':
    main()
