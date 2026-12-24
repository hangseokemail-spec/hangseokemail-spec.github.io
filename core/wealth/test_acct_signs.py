#!/usr/bin/env python3
"""acct_signs.py 시험. 티커는 모두 지어낸 것."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


def play(*days, rule=frozenset()):
    q = {}
    for i, (day, d) in enumerate(days):
        S.apps(q, 'a1', {'AAA'}, board(day, **d), NOW + dt.timedelta(hours=i), W.put, say, NM, rule)
    return q


UP, DOWN = {'pb': 'up', 'ta': 'up', 'fund': 'up'}, {'pb': 'down', 'ta': 'down', 'fund': 'up'}
ok('처음 본 나쁜 답은 기준으로만', not wait(play(('2026-12-18', DOWN), ('2026-12-21', DOWN), ('2026-12-22', DOWN))))
ok('하루만 나빠졌다가 돌아오면 열지 않음', not wait(play(('2026-12-18', UP), ('2026-12-21', DOWN), ('2026-12-22', UP), ('2026-12-23', DOWN))))
ok('같은 날 자료를 여러 번 읽어도 하루', not wait(play(('2026-12-18', UP), *[('2026-12-21', DOWN)] * 5)))
ok('두 거래일 이어지면 바로', wait(play(('2026-12-18', UP), ('2026-12-21', DOWN), ('2026-12-22', DOWN))) == {'app-down:AAA': 'now'})
ok('타점만 나빠지면 열지 않음', not wait(play(('2026-12-18', UP), ('2026-12-21', {**UP, 'ta': 'down'}), ('2026-12-22', {**UP, 'ta': 'down'}))))
ok('저울만 나빠지면 토요일', wait(play(('2026-12-18', UP), ('2026-12-21', {**UP, 'fund': 'down'}), ('2026-12-22', {**UP, 'fund': 'down'}))) == {'app-value:AAA': 'week'})
ok('거둔 답은 바뀐 것이 아님', not wait(play(('2026-12-18', UP), ('2026-12-21', {'ta': 'down'}), ('2026-12-22', {'ta': 'down'}))))
r_ = frozenset({('pb', 'AAA'), ('ta', 'AAA')})
ok('계산법이 바뀌어 나빠진 답으로는 열지 않음', not wait(play(('2026-12-18', UP), ('2026-12-21', DOWN), ('2026-12-22', DOWN), rule=r_)))
ok('하나라도 회사 사정이면 엶', wait(play(('2026-12-18', UP), ('2026-12-21', DOWN), ('2026-12-22', DOWN), rule=frozenset({('pb', 'AAA')}))))
mv = [{'n': 1, 'app': 'ta', 'on': 'AAA', 'turn': True, 'rule': '판'}, {'n': 2, 'app': 'ta', 'on': 'AAA', 'turn': True}, {'n': 3, 'app': 'pb', 'on': 'AAA', 'turn': True, 'rule': '판'}, {'n': 4, 'app': 'pb', 'on': 'AAA', 'turn': False}]
ok('마지막으로 방향이 바뀐 줄만 봄', S.ruled({'moves': mv}) == {('pb', 'AAA')} and S.ruled(None) == set())


def item(**k):
    return {'id': 'n1', 'on': ['AAA'], 'big': '바로', 'sure': '보도', 'checked': True, 'rev': 1, 'line': '큰 고객이 떠남', 'first_at': '2026-12-22T08:00:00+09:00', 'at': '2026-12-22T09:00:00+09:00', 'src': [{'url': 'u'}], **k}


def news(*xs, q=None, names=('AAA',)):
    q = {} if q is None else q
    S.news(q, 'a1', set(names), {'items': list(xs)}, CUT, NOW, W.put, say)
    return q


ok('확인된 큰 소식은 바로', wait(news(item())) == {'news:n1': 'now'})
ok('소문과 두 번째 확인 전은 토요일', wait(news(item(sure='소문'))) == {'news:n1': 'week'} == wait(news(item(checked=False))))
ok('확인되면 바로로 바뀜', wait(news(item(), q=news(item(checked=False)))) == {'news:n1': 'now'} == wait(news(item(rev=2), q=news(item(sure='소문')))))
ok('소문은 소문이라고 적음', news(item(sure='소문'))['a1|news:n1']['sig']['line'].startswith('확인되지 않은 소식'))
q_ = news(item())
q_['a1|news:n1']['state'] = '끝'
ok('엇갈리는 소문만 붙으면 새로 열지 않고, 그 뒤 새 사실은 엶', not wait(news(item(rev=2, doubt='부인하는 글'), q=q_)) and wait(news(item(rev=3, doubt='부인하는 글'), q=q_)) == {'news:n1': 'now'})
q_['a1|news:n1']['state'] = '끝'
ok('회의를 세웠던 소식이 취소되면 다시 따짐', '취소' in news(item(rev=4, cancel=True), q=q_)['a1|news:n1']['sig']['line'] and wait(q_) == {'news:n1': 'now'})
ok('처음부터 취소됐거나 큰일이 아닌 소식은 넘어감', not wait(news(item(cancel=True), item(id='n2', out=True))))
ok('같은 회사 소식은 이레에 두 번까지 바로', list(wait(news(item(), item(id='n2'), item(id='n3'))).values()) == ['now', 'now', 'week'])
ok('다른 회사, 참고, 깨진 줄은 넘어감', not wait(news(item(on=['ZZZ']), item(big='참고'), item(first_at=None), item(line=' '), {}, 'x')))
ok('추천이 이미 본 소식은 기준으로만', not wait(news(item(first_at='2026-12-10T08:00:00+09:00', at='2026-12-10T08:00:00+09:00'))))
ok('실적 신호가 맡은 발표는 겹치지 않음', not wait(news(item(fact='earn:AAA:x'), q={'a1|earn:AAA:x': {'val': 1, 'state': '끝', 'when': 'now', 'found': NOW.isoformat()}})))
ok('글 소식 파일이 없거나 묵으면 알림', S.news_bad(None, NOW) and S.news_bad({'made': '2026-12-20T00:00:00+09:00'}, NOW) and S.news_bad({}, NOW) and not S.news_bad({'made': NOW.isoformat()}, NOW))
ok('읽지 못한 원천을 알림', S.news_bad({'made': NOW.isoformat(), 'feeds': {'x': {'ok': False}, 'y': {'ok': True}}}, NOW) == ['글 소식의 원천 x을 읽지 못함'])

REC = {'AAA': 50.0, 'BBB': 50.0}


def hold(*states, rec=REC):
    q = {}
    for i, (qty, cash) in enumerate(states):
        S.hold(q, 'a1', {'fp': str(sorted(qty.items())), 'qty': qty, 'val': {t: n * 10.0 for t, n in qty.items()}, 'cash': cash}, rec, NOW + dt.timedelta(minutes=i), W.put, say)
    return wait(q)


ok('처음 본 보유는 기준으로만', not hold(({'AAA': 5}, 0)))
ok('추천대로 나눠 사면 열지 않음', not hold(({}, 1000.0), ({'AAA': 50}, 500.0), ({'AAA': 50, 'BBB': 50}, 0.0)))
ok('추천에 없는 것을 사면 바로', hold(({}, 1000.0), ({'CCC': 10}, 900.0)) == {'hold': 'now'})
ok('추천보다 많이 사면 바로', hold(({}, 1000.0), ({'AAA': 60}, 400.0)) == {'hold': 'now'})
ok('추천보다 많이 팔면 바로', hold(({'AAA': 50, 'BBB': 50}, 0.0), ({'BBB': 50}, 500.0)) == {'hold': 'now'})
ok('추천에 없는 것을 팔면 추천을 따르는 중', not hold(({'AAA': 50, 'CCC': 50}, 0.0), ({'AAA': 50}, 500.0)))
ok('현금을 몰라도 앞서 알던 총액으로 셈', not hold(({'AAA': 50, 'CCC': 50}, None), ({'AAA': 50}, None)))
ok('나눠 사시는 중에 현금을 0으로 적어도 비중이 부풀지 않음', not hold(({}, 1000.0), ({'AAA': 50}, 0.0), ({'AAA': 50}, 0.0), ({'AAA': 50, 'BBB': 40}, 0.0)))
ok('현금만 따로 고치시면 그 값을 믿음', hold(({'BBB': 10}, 900.0), ({'BBB': 10}, 50.0), ({'BBB': 10, 'AAA': 20}, 0.0)) == {'hold': 'now'})
ok('추천이 없는 계좌는 열지 않음', not hold(({}, 1000.0), ({'CCC': 10}, 900.0), rec=None))
print(f'통과 {N[0]}')
