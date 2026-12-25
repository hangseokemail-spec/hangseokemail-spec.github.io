#!/usr/bin/env python3
"""acct_signs.py 시험. 티커는 모두 지어낸 것."""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acct as A  # noqa: E402
import acct_signs as S  # noqa: E402
import acct_watch as W  # noqa: E402

N, NOW, NM = [0], dt.datetime.fromisoformat('2026-12-22T10:00+09:00'), {'AAA': '가나'}
CUT = NOW - dt.timedelta(days=5)


def ok(name, cond, got=''):
    N[0] += 1
    if not cond:
        sys.exit(f'실패: {name} {got}')


def say(kind, line, num='', src='', t=None):
    return {'kind': kind, 'line': line, 'num': num, 'src': src, 't': t}


def wait(q):
    return {k.split('|', 1)[1]: e['when'] for k, e in q.items() if e['state'] == '대기'}


def board(day, **d):
    return {'apps': {w: {'asof': day} for w in ('pb', 'ta', 'fund')}, 'notes': [{'app': w, 'on': 'AAA', 'd': x, 'k': x} for w, x in d.items()]}


step = lambda t, d: A.shift(d, 'US')   # noqa: E731


D_ = ['2026-12-18', '2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28']      # 금 월 화 수 목 (금요일은 성탄절) 월


def play(*days, rule=None, cut='2026-12-18', px=None):
    q = {}
    for i, (day, d) in enumerate(days):
        S.apps(q, 'a1', {'AAA'}, board(day, **d), NOW + dt.timedelta(hours=i), W.put, say, NM, rule, 'r1', cut, step, lambda t, d: (px or {}).get(d))
    return q


UP, DOWN = {'pb': 'up', 'ta': 'up', 'fund': 'up'}, {'pb': 'down', 'ta': 'up', 'fund': 'down'}
FLAT, ROSE = dict.fromkeys(D_, 10.0), {d: 10.0 + i for i, d in enumerate(D_)}
CALL = 'app-call:AAA'
ok('회의가 본 자료에서 이미 나빴던 답은 기준으로만', not wait(play((D_[0], DOWN), (D_[1], DOWN), (D_[2], DOWN))))
ok('처음 봤을 때 나빠도 회의 뒤의 자료면 두 거래일째에 바로', not wait(play((D_[1], DOWN))) and wait(play((D_[1], DOWN), (D_[2], DOWN))) == {CALL: 'now'})
ok('하루만 나빠졌다가 돌아오면 열지 않음', not wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], UP), (D_[3], DOWN))))
ok('같은 날 자료를 여러 번 읽어도 하루', not wait(play((D_[0], UP), *[(D_[1], DOWN)] * 5)))
ok('두 거래일 이어지고 주가가 오르지 않았으면 바로', wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), px=FLAT)) == {CALL: 'now'})
ok('그동안 주가가 올랐으면 토요일', wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), px=ROSE)) == {CALL: 'week'})
ok('주가를 모르면 비싸진 것으로 짐작하지 않음', wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), px={D_[2]: 9})) == {CALL: 'now'})
ok('견주는 주가는 마지막으로 괜찮았던 날의 것', wait(play((D_[0], UP), (D_[1], UP), (D_[2], DOWN), (D_[3], DOWN), px={D_[0]: 5, D_[1]: 12, D_[3]: 10})) == {CALL: 'now'})
ok('쉬는 날을 사이에 두고 이어진 것도 이어진 것', wait(play((D_[3], UP), (D_[4], DOWN), (D_[5], DOWN), cut=D_[3])) == {CALL: 'now'})
ok('사이가 빈 두 날은 이어진 것이 아님', not wait(play((D_[0], UP), (D_[1], DOWN), (D_[4], DOWN))) and not wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], {'ta': 'down'}), (D_[3], DOWN))))
ok('묵은 자료가 다시 와도 세지 않음', not wait(play((D_[0], UP), (D_[2], DOWN), (D_[1], DOWN))))
ok('타점만 나빠지면 열지 않음', not wait(play((D_[0], UP), (D_[1], {**UP, 'ta': 'down'}), (D_[2], {**UP, 'ta': 'down'}))))
ok('타점이 없어도 석스 콜만으로 엶', wait(play((D_[0], {'pb': 'up'}), (D_[1], {'pb': 'down'}), (D_[2], {'pb': 'down'}))) == {CALL: 'now'})
ok('석스 콜과 저울이 함께 나빠져도 한 번만', list(wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN)))) == [CALL])
ok('석스 콜이 다루지 않는 회사는 저울로 봄', wait(play((D_[0], {'fund': 'up'}), (D_[1], {'fund': 'down'}), (D_[2], {'fund': 'down'}))) == {'app-value:AAA': 'now'})
ok('거둔 답은 바뀐 것이 아님', not wait(play((D_[0], UP), (D_[1], {'ta': 'down'}), (D_[2], {'ta': 'down'}))))
ok('계산법이 바뀌어 나빠진 답으로는 열지 않음', not wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), rule={('pb', 'AAA'): D_[1]})))
ok('나빠지기 전에 있었던 계산법 변경은 이번 소식을 가리지 않음', wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), rule={('pb', 'AAA'): '2026-11-20'})) == {CALL: 'now'})
ok('석스 콜이 그만 다루는 회사는 저울을 봄', S.called({'a1|seen:call:AAA': {'val': {'from': '2026-12-20', 'last': ''}}}, 'a1', 'AAA', '2026-12-22') and not S.called({'a1|seen:call:AAA': {'val': {'from': '2026-12-01', 'last': ''}}}, 'a1', 'AAA', '2026-12-22'))
ok('묵은 정상 답이 다시 와도 이어지던 날을 지우지 않음', wait(play((D_[0], UP), (D_[1], DOWN), (D_[0], UP), (D_[2], DOWN))) == {CALL: 'now'})
ok('두 날 모두 회의가 본 자료면 새 소식이 아님', not wait(play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), cut=D_[2])))
ok('휴장일에 찍힌 자료는 하루로 세지 않음', not wait(play(('2026-12-24', UP), ('2026-12-25', DOWN), ('2026-12-28', DOWN), cut='2026-12-23')))
ok('추천한 날이 휴장일이면 그 앞 거래일의 종가에 견줌', wait(play(('2026-12-28', DOWN), ('2026-12-29', DOWN), cut='2026-12-25', px={'2026-12-24': 100, '2026-12-28': 105, '2026-12-29': 110})) == {CALL: 'week'})
q_ = play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN), (D_[3], UP), (D_[4], UP), (D_[5], DOWN))
ok('좋아졌다가 하루 나빠진 것은 새 신호가 아님', len(wait(q_)) == 1 and q_['a1|' + CALL]['val'] == 1)
tb = lambda d, day=D_[4]: board(day, ta=d)      # noqa: E731
ok('살 때 타점이 나쁘면 조심스럽게, 좋으면 강하게', S.tone([('AAA', '매수')], tb('down'), D_[4])['AAA']['lv'] == '조심스럽게' and S.tone([('AAA', '매수')], tb('up'), D_[4])['AAA']['lv'] == '강하게')
ok('팔 때는 거꾸로', S.tone([('AAA', '매도')], tb('down'), D_[4])['AAA'] == {'side': '매도', 'lv': '강하게', 'line': '차트로도 위험 구간입니다.'} and S.tone([('AAA', '매도')], tb('up'), D_[4])['AAA']['lv'] == '조심스럽게')
ok('사고팔 것이 없거나 묵은 타점이면 말하지 않음', S.tone([('AAA', None)], tb('down'), D_[4]) == {} and S.tone([('AAA', '매수')], tb('down'), D_[5]) == {} and S.tone([('AAA', '매수')], {}, D_[4]) == {})
for name, x, want in (('처음 사는 종목', (20, None, 0, 0, 0), '매수'), ('현금을 몰라도 하나도 없으면 살 것', (20, None, None, 0, 0), '매수'), ('현금을 모르면 더 살지 말하지 않음', (20, 10, None, 5, 5), None), ('다 사신 뒤', (20, None, 20, 0, 5), None),
                      ('산 뒤 값이 올라 비중만 늘어난 것', (20, None, 26, 0, 5), None), ('산 뒤 값이 내려 비중만 줄어든 것', (20, None, 14, 0, 5), None), ('같은 비중의 새 추천인데 값이 오른 것', (20, 20, 26, 5, 5), None), ('같은 비중의 새 추천인데 값이 내린 것', (20, 20, 14, 5, 5), None),
                      ('비중을 줄이는 추천', (10, 20, 21, 5, 5), '매도'), ('빼는 추천', (0, 20, 21, 5, 5), '매도'), ('현금을 몰라도 빼는 추천', (0, 20, None, 5, 5), '매도'), ('줄이는 추천대로 이미 파신 것', (10, 20, 14, 5, 3), None), ('앞 추천을 사지 못한 채 같은 비중으로 다시 낸 것', (20, 20, 0, 0, 0), '매수'),
                      ('첫 추천 때 너무 많이 가진 종목', (10, None, 30, 5, 5), '매도'), ('더 사는 추천', (20, 10, 10, 5, 5), '매수'), ('추천을 정한 뒤 다 파신 종목', (15, None, None, 10, 0), None)):
    ok(f'말의 방향: {name}', S.side(*x) == want, S.side(*x))
q_ = play((D_[0], UP), (D_[1], DOWN), (D_[2], DOWN))
q_['a1|' + CALL]['state'] = '끝'
go_ = lambda day, d, rid, cut: S.apps(q_, 'a1', {'AAA'}, board(day, **d), NOW, W.put, say, NM, frozenset(), rid, cut, step, lambda t, d: FLAT.get(d))      # noqa: E731
go_(D_[3], DOWN, 'r2', D_[2]), go_(D_[4], DOWN, 'r2', D_[2]), go_(D_[5], DOWN, 'r2', D_[2])
ok("새 추천이 나와도 앞에서 이미 답한 '사지 마세요'는 다시 세지 않음", not wait(q_), wait(q_))
u_ = {d: (c, 0, 100) for d, c in zip(['2026-12-14', '2026-12-15', '2026-12-16', '2026-12-17', '2026-12-18', '2026-12-21', '2026-12-22'], [101, 99, 101, 99, 98, 101, 102])}
ok('S&P 500 200일선: 이틀 연속만 세고, 다시 이틀 위로 올라와야 꺼짐', A.under200(u_) == [('2026-12-18', True), ('2026-12-22', False)] and A.under200({k: v for k, v in u_.items() if k != '2026-12-18'}) == [])
mv = [{'n': 1, 'app': 'ta', 'on': 'AAA', 'turn': True, 'rule': '판'}, {'n': 2, 'app': 'ta', 'on': 'AAA', 'turn': True}, {'n': 3, 'app': 'pb', 'on': 'AAA', 'turn': True, 'rule': '판'}, {'n': 4, 'app': 'pb', 'on': 'AAA', 'turn': False}]
ok('마지막으로 방향이 바뀐 줄만 봄', S.ruled({'moves': mv}) == {('pb', 'AAA'): ''} and S.ruled(None) == {})


def item(**k):
    return {'id': 'n1', 'on': ['AAA'], 'big': '바로', 'sure': '보도', 'checked': True, 'rev': 1, 'line': '큰 고객이 떠남', 'first_at': '2026-12-22T08:00:00+09:00', 'at': '2026-12-22T09:00:00+09:00', 'src': [{'url': 'u'}], **k}


def news(*xs, q=None, names=('AAA',)):
    q = {} if q is None else q
    S.news(q, 'a1', set(names), {'stories': list(xs)}, CUT, NOW, W.put, say)
    return q


ok('확인된 큰 소식은 바로', wait(news(item())) == {'news:n1': 'now'})
ok('소문과 두 번째 확인 전은 토요일', wait(news(item(sure='소문'))) == {'news:n1': 'week'} == wait(news(item(checked=False))))
ok('확인되면 바로로 바뀜', wait(news(item(), q=news(item(checked=False)))) == {'news:n1': 'now'} == wait(news(item(rev=2), q=news(item(sure='소문')))))
ok('소문은 소문이라고 적음', news(item(sure='소문'))['a1|news:n1']['sig']['line'].startswith('확인되지 않은 소식'))
q_ = news(item())
q_['a1|news:n1']['state'] = '끝'
ok('엇갈리는 소문만 붙으면 새로 열지 않고, 그 뒤 새 사실은 엶', not wait(news(item(rev=2, doubt='부인하는 글'), q=q_)) and wait(news(item(rev=3, doubt='부인하는 글'), q=q_)) == {'news:n1': 'now'})
q_['a1|news:n1']['state'] = '끝'
q_['a1|news:n1'].update(state='끝', val=news(item(rev=3))['a1|news:n1']['val'], runs=[])
ok('소문과 새 사실이 함께 붙으면 엶', wait(news(item(rev=4, doubt='ㄱ', line='두 번째 고객도 떠남'), q=q_)) == {'news:n1': 'now'})
q_['a1|news:n1']['state'] = '끝'
ok('추천을 정한 회의가 본 새 판은 다시 열지 않음', not wait(news(item(rev=9, first_at='2026-12-10T08:00:00+09:00', at='2026-12-10T08:00:00+09:00'), q=q_)))
z_ = news(item(id='n0'), item())
z_['a1|news:n0']['state'] = '끝'
ok('답하기 전에 새 판이 와도 바로 그대로', wait(news(item(rev=2), q=z_)) == {'news:n1': 'now'})
ok('회의를 세웠던 소식이 취소되면 다시 따짐', '취소' in news(item(rev=4, cancel=True), q=q_)['a1|news:n1']['sig']['line'] and wait(q_) == {'news:n1': 'now'})
ok('처음부터 취소됐거나 큰일이 아닌 소식은 넘어감', not wait(news(item(cancel=True), item(id='n2', out=True))))
ok('같은 회사 소식은 이레에 두 번까지 바로', list(wait(news(item(), item(id='n2'), item(id='n3'))).values()) == ['now', 'now', 'week'])
ok('다른 회사, 참고, 깨진 줄은 넘어감', not wait(news(item(on=['ZZZ']), item(big='참고'), item(first_at=None), item(line=' '), {}, 'x')))
ok('추천이 이미 본 소식은 기준으로만', not wait(news(item(first_at='2026-12-10T08:00:00+09:00', at='2026-12-10T08:00:00+09:00'))))
e_ = {'val': 1, 'state': '끝', 'when': 'now', 'found': NOW.isoformat()}
ok('실적 신호로 회의를 연 발표의 새 글은 토요일, 기준으로만 삼은 발표면 바로', wait(news(item(fact='earn:AAA:x'), q={'a1|earn:AAA:x': {**e_, 'sig': {'t': 'AAA'}}})) == {'news:n1': 'week'} and wait(news(item(fact='earn:AAA:x'), q={'a1|earn:AAA:x': dict(e_)})) == {'news:n1': 'now'})
ok('실적이나 보유로 연 회의는 글 소식의 횟수에 넣지 않음', wait(news(item(), q={f'a1|{k}': {**e_, 'sig': {'t': 'AAA'}} for k in ('earn:AAA:x', 'hold')})) == {'news:n1': 'now'})
q_ = {f'a1|news:o{i}': {**e_, 'sig': {'t': 'AAA'}} for i in range(2)}
ok('두 회사가 함께 나온 소식은 덜 연 회사를 기준으로', wait(news(item(on=['AAA', 'BBB']), q=q_, names=('AAA', 'BBB'))) == {'news:n1': 'now'})


def radar(day, found):
    q = {'a1|earn:AAA:x': {**e_, 'found': found, 'sig': {'t': 'AAA'}}}
    S.radar(q, 'a1', {'AAA'}, {'notes': [None, {'app': 'radar', 'on': 'AAA', 'k': day, 'why': 'ㄱ', 'at': NOW.isoformat()}, {'app': 'radar', 'on': 'AAA', 'k': '깨짐'}]}, CUT, NOW, W.put, say, NM)
    return wait(q)


ok('같은 발표로 회의를 열었으면 토요일, 다른 발표면 바로', radar('2026-12-21', '2026-12-22T06:00:00+09:00') == {'radar:AAA': 'week'} and radar('2026-12-21', '2026-12-13T06:00:00+09:00') == {'radar:AAA': 'now'})
ok('글 소식 파일이 없거나 묵으면 알림', S.news_bad(None, NOW) and S.news_bad({'made': '2026-12-20T00:00:00+09:00'}, NOW) and S.news_bad({}, NOW) and not S.news_bad({'made': NOW.isoformat(), 'stories': [], 'feeds': {'x': {'ok': True}}}, NOW))
ok('읽지 못한 원천을 알림', S.news_bad({'made': NOW.isoformat(), 'stories': [], 'feeds': {'x': {'ok': False}, 'y': {'ok': True}}}, NOW) == ['글 소식의 원천 x을 읽지 못함'] and S.news_bad({'made': NOW.isoformat(), 'stories': [], 'feeds': [1]}, NOW))

REC = {'AAA': 20.0, 'BBB': 20.0, 'DDD': 60.0}


def hold(*states, rec=REC, px=10.0, rid='r1'):
    """상태 = (수량, 현금[, 그때만 다른 것들])."""
    q = {}
    for i, (qty, cash, *k) in enumerate(states):
        k = {'rec': rec, 'px': px, 'rid': rid, **(k[0] if k else {})}
        S.hold(q, 'a1', {'fp': str(sorted(qty.items())), 'qty': qty, 'val': k['px'] and {t: n * k['px'] for t, n in qty.items()}, 'cash': cash}, k['rec'], k['rid'], NOW + dt.timedelta(minutes=i), W.put, say)
    return q


a_ = lambda n: {'AAA': n}   # noqa: E731
ok('처음 본 보유는 기준으로만', not wait(hold(({'CCC': 5}, 0))))
ok('추천대로 나눠 사면 열지 않음', not wait(hold(({}, 1000.0), (a_(20), 800.0), ({'AAA': 20, 'BBB': 20}, 600.0), ({'AAA': 20, 'BBB': 20, 'DDD': 60}, 0.0))))
ok('현금만 뒤늦게 0으로 고치고 이어 사셔도 매수 안내가 멈추지 않음', 'now' not in wait(hold(({}, 1000.0), (a_(20), 1000.0), (a_(20), 0.0), ({'AAA': 20, 'BBB': 20}, 0.0))).values())
ok('처음부터 현금을 모르면 비중으로 판단하지 않음', not wait(hold(({}, None), (a_(20), None))))
ok('시세가 빠지면 비중으로 판단하지 않음', not wait(hold(({'ZZZ': 1}, 0.0), ({'ZZZ': 1, 'AAA': 1}, 0.0, {'px': None}), ({'AAA': 1}, 0.0, {'px': None}))))
ok('딱 떨어지지 않는 주식 수와 산 뒤에 오른 주가는 다른 것이 아님', not wait(hold(({}, 1000.0), (a_(2), 750.0, {'px': 125.0}))) and not wait(hold(({}, 1000.0), (a_(2), 800.0, {'px': 120.0}))))
ok('추천에 없는 것을 사면 바로', wait(hold(({}, 1000.0), ({'CCC': 10}, 900.0))) == {'hold': 'now'} == wait(hold(({}, None), ({'CCC': 10}, None, {'px': None}))))
q_ = hold(({}, 1000.0), ({'CCC': 10}, 900.0), ({'CCC': 10, 'AAA': 20}, 700.0), ({'CCC': 10, 'AAA': 20, 'BBB': 20}, 500.0))
ok('이어서 추천 종목을 사셔도 앞의 것을 잊지 않음', wait(q_) == {'hold': 'now'} and 'CCC' in q_['a1|hold']['sig']['line'])
ok('추천에 있는 것을 다 팔면 바로', wait(hold(({'AAA': 20, 'BBB': 20}, 600.0), ({'BBB': 20}, 800.0))) == {'hold': 'now'})
ok('잘못 적었다 되돌리시면 없던 일', not wait(hold(({}, 1000.0), ({'CCC': 10}, 900.0), ({}, 1000.0))))
ok('지웠다가 같은 수량을 다시 적으셔도 새 일', wait(hold(({}, 1000.0), ({'CCC': 1}, 990.0), ({}, 1000.0), ({'CCC': 1}, 990.0))) == {'hold': 'now'})
q_ = hold(({}, 1000.0), ({'CCC': 1}, 990.0))
q_['a1|hold']['state'] = '끝'      # 회의가 추천을 그대로 두고 답함
for i_, n_ in enumerate(({}, {'CCC': 1})):
    S.hold(q_, 'a1', {'fp': str(sorted(n_.items())), 'qty': n_, 'val': {t: 10.0 for t in n_}, 'cash': 990.0}, REC, 'r1', NOW + dt.timedelta(hours=1 + i_), W.put, say)
    ok('회의가 답한 뒤 팔았다가 같은 수량을 다시 사셔도 새 일', wait(q_) == ({'hold': 'now'} if i_ else {}), q_)
ok('처음에 없던 추천 종목을 샀다가 모두 파셔도 바로', wait(hold(({}, 1000.0), (a_(20), 800.0), ({}, 1000.0))) == {'hold': 'now'} and not wait(hold(({}, 1000.0), (a_(20), 800.0), ({}, 1000.0), (a_(20), 800.0))))
ok('비중을 모르던 동안 샀다가 안 뒤에 모두 파셔도 바로', wait(hold(({}, 1000.0, {'rec': None}), (a_(20), 800.0, {'rec': None}), ({}, 1000.0))) == {'hold': 'now'})
ok('0주로 남은 줄은 없는 것', wait(hold((a_(20), 0.0), (a_(0), 200.0))) == {'hold': 'now'} and not wait(hold((a_(0), 1000.0), (a_(20), 800.0))))
ok('다 팔아 합이 0이면 비중 대기는 끝남', wait(hold(({}, 1000.0), ({'AAA': 25}, 750.0), ({}, 1000.0))) == {'hold': 'now'})
q_ = {}
S.hold(q_, 'a1', {'fp': 'x', 'qty': {'CCC': 1}, 'val': {'CCC': 10.0}, 'cash': 990.0}, REC, 'r1', NOW, W.put, say, {})
q2_ = {}
for t_ in (0, 1):
    S.hold(q2_, 'a1', {'fp': 'x', 'qty': {}, 'val': None, 'cash': 990.0}, REC, 'r1', NOW, W.put, say, {'AAA': 0.0})
ok('기준에 0주가 있어도 모두 판 것이 아님', not wait(q2_))
ok('추천을 정한 뒤 처음 보기 전에 사신 것도 앎', wait(q_) == {'hold': 'now'})
ok('추천에 없는 것을 팔면 추천을 따르는 중', not wait(hold(({'AAA': 20, 'CCC': 50}, 0.0), (a_(20), 500.0))))
ok('추천보다 많이 산 것은 현금이 바르게 적힌 뒤 토요일에', not wait(hold(({}, 1000.0), (a_(25), 1000.0))) and wait(hold(({}, 1000.0), (a_(25), 1000.0), (a_(25), 750.0))) == {'share': 'week'})
ok('추천보다 많이 판 것도 토요일에', wait(hold(({'AAA': 20, 'BBB': 80}, 0.0), ({'AAA': 5, 'BBB': 80}, 150.0))) == {'share': 'week'})
ok('추천 비중을 모르던 동안 산 것도 알게 되면 봄', wait(hold(({}, 1000.0, {'rec': None}), ({'CCC': 1}, 990.0, {'rec': None}), ({'CCC': 1}, 990.0))) == {'hold': 'now'})
ok('추천이 새로 정해지면 그때의 보유가 기준', not wait(hold(({}, 1000.0), ({'CCC': 10}, 900.0), ({'CCC': 10}, 900.0, {'rid': 'r2'}))))
c_ = {'cells': {'US': [['x', '2026-12-22']], 'KR': [['2026-12-22']]}, 'fxs': {}, 'bars': {'AAA': {'2026-12-22': {'c': 1}}}}
x_ = S.now_of({'holdings': [{'ticker': 'AAA', 'qty': 2}], 'cash': {'USD': 1}}, c_, lambda t: False, A.norm, len)
ok('환율이 없으면 비중만 모름', x_ == {'fp': 1, 'qty': {'AAA': 2.0}, 'val': None, 'cash': None}, x_)
q_ = {}
for i_ in range(4):      # 같은 소식의 새 판이 되풀이됨. 회의가 그때마다 답함
    t_ = NOW + dt.timedelta(hours=6 * i_)
    S.news(q_, 'a1', {'AAA'}, {'stories': [{'id': 'n1', 'on': ['AAA'], 'first_at': t_.isoformat(), 'at': t_.isoformat(), 'line': f'소식 {i_}', 'big': '바로', 'sure': '확인', 'checked': True, 'rev': i_}]}, NOW - dt.timedelta(days=1), t_, W.put, say)
    ok(f'같은 소식의 새 판도 이레에 두 번까지만 바로 ({i_})', wait(q_) == {'news:n1': 'now' if i_ < 2 else 'week'}, q_)
    q_['a1|news:n1']['state'] = '끝'
ok('원천 목록이 비었으면 못 읽은 것', S.news_bad({'made': NOW.isoformat(), 'stories': [], 'feeds': {}}, NOW))
ok('stories가 아예 없으면 못 읽은 것', S.news_bad({'made': NOW.isoformat()}, NOW))
# 실제 회의가 끝난 소식(settle이 past에 회의 이름을 적음)에 새 판이 와도 이레 제한이 그대로 돌아감
with tempfile.TemporaryDirectory() as d_:
    q_ = {}
    for i_ in range(3):
        t_ = NOW + dt.timedelta(hours=6 * i_)
        S.news(q_, 'a1', {'AAA'}, {'stories': [{'id': 'n1', 'on': ['AAA'], 'first_at': t_.isoformat(), 'at': t_.isoformat(), 'line': f'소식 {i_}', 'big': '바로', 'sure': '확인', 'checked': True, 'rev': i_}]}, NOW - dt.timedelta(days=1), t_, W.put, say)
        ok(f'회의가 끝난 소식의 새 판 {i_}', wait(q_) == {'news:n1': 'now' if i_ < 2 else 'week'}, q_)
        k_ = t_.strftime('%Y%m%d-%H%M%S') if i_ else '2026-W53'
        A.B.write(W.p(d_, 'meet', k_, 'ask.json'), {'key': k_, 'at': t_.isoformat(), 'accounts': ['a1'], 'signals': [{**q_['a1|news:n1']['sig'], 'accounts': ['a1']}]})
        A.B.write(W.p(d_, 'meet', k_, 'applied.json'), {'at': t_.isoformat(), 'results': {'a1': '그대로'}})
        W.settle(d_, q_, {}, d_, t_)
        ok('회의가 끝나면 소식도 끝', q_['a1|news:n1']['state'] == '끝' and q_['a1|news:n1']['past'] == [k_], q_)

# 만드는 쪽(core/share/news.py)이 실제로 적은 파일을 그대로 읽는다 — 칸 이름이 어긋나면 여기서 걸림
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'share'))
import test_news as TN  # noqa: E402
with tempfile.TemporaryDirectory() as d_:
    os.makedirs(d_ + '/share')
    TN.raw(d_, '2026-12-24', ('방1', '로이터에 따르면 에이전자가 전망을 낮췄다', 'https://reuters.com/a'))
    TN.go(d_, TN.AI([TN.first()], [TN.ok('s1')]))
    with open(d_ + '/share/news.json', encoding='utf-8') as f_:
        real = json.load(f_)
t_ = S.ts(TN.NOW)
q_ = {}
S.news(q_, 'a1', {'AAA'}, real, t_ - dt.timedelta(days=2), t_, W.put, say)
ok('만드는 쪽의 실제 파일이 신호까지 닿음', wait(q_) == {'news:s1': 'now'} and '전망' in q_['a1|news:s1']['sig']['line'], (q_, real))
ok('실제 파일의 원천 상태를 읽음', real['feeds'] and all('stop' in v for v in real['feeds'].values()) and not [x for x in S.news_bad(real, t_) if '읽지 못함' in x and '원천' not in x], S.news_bad(real, t_))
ok('미룬 이야기만 있으면 멈춘 것이 아니고, 원천이 멈추면 알림', not S.news_bad({**real, 'feeds': {'judge': {'ok': False, 'stop': False}}}, t_) and S.news_bad({**real, 'feeds': {'judge': {'ok': False, 'stop': True}}}, t_))
ok('이야기 목록이 없으면 못 읽은 것', S.news_bad({k: v for k, v in real.items() if k != 'stories'}, t_))
print(f'통과 {N[0]}')
