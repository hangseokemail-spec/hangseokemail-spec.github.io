#!/usr/bin/env python3
"""지난 알림 되돌려 보기 + 조건 확인 시험 (2026-12-22). 실제 종가를 쓰되 종목·계좌 이름은 가짜(AAA·BBB·CCC·DDD).

실제로 잘못 울린 다섯 번(12/18 05:18 · 12/21 18:42 · 12/22 00:34 · 02:49 · 06:04)의 자료를 그대로 넣어, 새 판정이 매수·매도 문구를 내지 않는지 본다.
  python3 core/wealth/test_replay.py
"""
import copy, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_G = os.path.join(tempfile.mkdtemp(), 'gate.json')
open(_G, 'w').write('{"open": true}')
os.environ['WEALTH_GATE_FILE'] = _G
import wbase as B  # noqa: E402
import alert_gate as AG  # noqa: E402
import cond_check as CC  # noqa: E402
CC.EST_TWICE = CC.HAND = CC.SIGN = False   # 추정 이틀 확인은 est_twice(), 다른 원천 대조는 est_other()에서 따로 시험
import push as PU  # noqa: E402
import trigger_watch as TW  # noqa: E402

N = 0


def ok(c, what):
    global N
    if not c:
        raise SystemExit(f'실패: {what}')
    N += 1


def at(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=B.KST)


def dates(n, last):
    d, out = dt.date.fromisoformat(last), []
    while len(out) < n:
        out.append(d.isoformat())
        d = CC.prev_session('us', d)
    return out[::-1]


# 12/21까지 실제 종가(옛것 → 새것)
AAA = [633.91, 631.75, 649.42, 645.86, 620.68, 608.1, 594.24, 605.53, 570.82, 562.23, 528.75, 538.05, 534.74, 552.72, 507.93, 516.79, 531.28, 560.26, 578.44, 566.42,
       504.8, 466.84, 483.9, 488.78, 404.4, 449.04, 508.58, 515.21, 552.9, 585.3, 534.06, 504.28, 503.41, 530.14, 489.19, 424.39, 453.46, 413.27, 406.03, 424.54,
       427.78, 463.7, 457.75, 490.43, 451.14, 428.69, 418.96, 437.85, 407.45, 420.28, 408.5, 415.79, 454.45, 507.18, 512.84, 500.165]
BBB = [285.39, 287.75, 284.55, 282.54, 271.98, 268.85, 266.59, 262.57, 266.0, 279.92, 282.49, 289.84]
CCC = [1085.42, 1091.67, 1133.4, 1111.07, 1048.6, 1103.355, 995.41, 987.99, 896.33, 869.54, 824.13, 834.51, 822.51, 850.7, 752.54, 756.17, 818.1, 866.18, 913.95, 919.53,
       840.7, 684.4, 680.16, 626.75, 509.7, 538.59, 596.16, 585.57, 648.06, 624.65, 596.62, 546.0, 559.97, 551.07, 535.15, 460.54, 544.38, 487.12, 476.58, 514.63,
       550.74, 580.35, 587.32, 612.64, 577.87, 552.29, 557.22, 582.62, 552.6, 574.78, 575.05, 585.28, 630.44, 699.42, 691.19, 682.645]
DDD = [126.0, 115.68, 116.8, 118.47, 116.2, 121.64, 123.21, 129.22, 131.4, 137.5, 155.07, 144.33]
STANCE = {'direction': '중립', 'phase': '중간', 'day': '2026-12-18', 'valid_until': '2026-12-26',
          'invalid_if': [{'what': '^GSPC', 'op': '<', 'value': 7097}, {'what': 'dgs10', 'op': '>', 'value': 5.1}, {'what': 'hy', 'op': '>', 'value': 3.95}]}


def F(t, upto='2026-12-21', hold=('AAA', 'BBB', 'CCC', 'DDD', 'ETF'), **k):
    bars = {s: [(d, c, None) for d, c in zip(dates(len(v), '2026-12-21'), v) if d <= upto] for s, v in (('AAA', AAA), ('BBB', BBB), ('CCC', CCC), ('DDD', DDD))}
    bars['^GSPC'] = [(d, 7250.0, None) for d in dates(5, '2026-12-21') if d <= upto]
    f = {'t': at(t), 'bars': bars, 'market': {}, 'hold': {'acc1': {s: {'qty': 10.0, 'cur': 'USD'} for s in hold}}, 'cash': {}, 'stance': copy.deepcopy(STANCE),
         'est': {'at': '2026-12-20', 'fail': [], 'data': {
             'AAA': {'eps_revisions': {'+1y': {'upLast30days': 39, 'downLast30days': 4}}, 'eps_trend': {'+1y': {'current': 11.0, '30daysAgo': 10.0, '60daysAgo': 9.9}}},
             'BBB': {'eps_revisions': {'+1y': {'upLast30days': 4, 'downLast30days': 5}}, 'eps_trend': {'+1y': {'current': 9.4, '30daysAgo': 10.0}}}}},
         'ind': {'dgs10': ('2026-12-18', 4.99), 'hy': ('2026-12-18', 3.2), 'fg': ('2026-12-21', 18.0), 'margin_dd': ('2026-11-01', -11.0)}}
    f.update(k)
    return f


REAL_STALE = TW.stale_accounts   # 아래 main이 가짜로 바꾸기 전 진짜
ALLG = ['공격', '중립', '수비']
HALF = {'id': 't20261222-half', 'made': '2026-12-18T10:00+09:00', 'account': 'acc1', 'target': 'BBB', 'side': 'sell', 'until': '2027-02-03', 'stance_gate': ALLG, 'level': 'strong',
        'cond': {'type': 'price_below', 'value': 285}, 'action': 'acc1 BBB 절반 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 30일 하향>상향일 때',
        'verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285, 'days': 2}, {'type': 'rev', 'ticker': 'BBB', 'want': 'down'}, {'type': 'held', 'ticker': 'BBB'}]}
FIRST = {'id': 't20261222-first', 'account': 'acc1', 'target': 'AAA', 'side': 'switch', 'until': '2027-01-15', 'stance_gate': ['공격', '중립'], 'level': 'mid',
         'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 1}, 'action': 'acc1 ETF → AAA 첫 몫 — 12/23 PCE 뒤 종가 2일 연속 50일선 +1% 위 + EPS 상향>하향',
         'verify': [{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '>=', 'pct': 1, 'days': 2, 'since': '2026-12-23'}, {'type': 'released', 'series': 'fred:PCEPILFE', 'period': '2026-11-01', 'text': '11월 PCE'}, {'type': 'rev', 'ticker': 'AAA', 'want': 'up'},
                    {'type': 'held', 'ticker': 'ETF'}, {'type': 'not_held', 'ticker': 'AAA'}]}
SECOND = {'id': 't20261221-second', 'account': 'acc1', 'target': 'AAA', 'side': 'buy', 'until': '2026-12-31', 'stance_gate': ['공격', '중립'], 'level': 'mid',
          'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, 'action': '12/24 종가에 50일선 위 + 대세',
          'verify': [{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '>=', 'pct': 0, 'since': '2026-12-24', 'until': '2026-12-24'}]}
TWO = {'id': 't20261218-two', 'made': '2026-12-17T10:00+09:00', 'account': 'acc1', 'target': 'CCC', 'side': 'buy', 'until': '2027-03-31', 'stance_gate': ['공격', '중립'], 'level': 'strong',
       'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, 'action': 'CCC 사기(50일선 위 이틀 확인)',
       'verify': [{'type': 'ma', 'ticker': 'CCC', 'ma': 50, 'op': '>=', 'pct': 0, 'days': 2}]}
STOP = {'id': 't20261220-t1', 'account': 'acc1', 'target': 'DDD', 'side': 'sell', 'until': '2026-12-23', 'stance_gate': ALLG, 'level': 'mid',
        'cond': {'type': 'price_below', 'value': 137.5}, 'action': '새로 사기 멈춤', 'verify': [{'type': 'close', 'ticker': 'DDD', 'op': '<', 'value': 137.5}]}
SELL_WORDS = ('사자', '줄이자', '할 일:', '절반')


def accounts(L):
    """읽을 수 있는 계좌 파일 — 없으면 '바뀌었는지 모름'이라 아무것도 안 울림."""
    os.makedirs(os.path.join(L, 'wealth', 'db'), exist_ok=True)
    json.dump({'accounts': {'acc1': {'rows': []}}}, open(os.path.join(L, 'wealth', 'db', 'holdings.json'), 'w'))


def play(x, f, live=None, L=None, tmp=None):
    """감시 한 회차 → (상태, 휴대폰으로 나갈 글). live = 그때 화면에 보이던(장중·옛) 값."""
    tmp = tmp or tempfile.mkdtemp()
    L = L or os.path.join(tmp, 'L')
    if not os.path.isdir(os.path.join(L, 'wealth', 'turn')):
        os.makedirs(os.path.join(L, 'wealth', 'turn'))
        json.dump({'triggers': [copy.deepcopy(x)]}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
        accounts(L)
    hub = os.path.join(tmp, 'H')
    os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'), exist_ok=True)
    s = x['target']
    px = live if live is not None else f['bars'][s][-1][1]
    q = {'px': {s: px}, 'bars': {s: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in f['bars'][s]]}, 'ind': {}, 'eps': {}}
    TW.run(L, hub, tmp, t=f['t'], q=q, F=f)
    sent = []
    PU.send(L, tmp, tg=lambda m: sent.append(m) or 'ok', t=f['t'], hub=hub, live=PU.live_of(L, hub, f['t'], f))
    y = TW.load_triggers(L)[1][0]
    y.setdefault('state', '대기')
    return y, '\n'.join(sent), L, tmp


def quiet(s):
    return not any(w in s for w in SELL_WORDS)


def bbb_at(t, **k):
    """BBB가 12/21·12/22 이틀 285 아래로 끝난 자료."""
    f = F(t, **k)
    f['bars']['BBB'] = [z for z in f['bars']['BBB'] if z[0] < '2026-12-21'] + [('2026-12-21', 281.0, None), ('2026-12-22', 280.0, None)]
    f['bars']['^GSPC'].append(('2026-12-22', 7250.0, None))
    return f


def second_review():
    """12/22 두 번째 검증에서 나온 반례 — 다시는 새지 않게."""
    ver = lambda x, f: CC.verify(x, f, [x])['ok']
    # 판단 전 종가는 세지 않음
    f = bbb_at('2026-12-23T07:00')
    ok(ver(HALF, f) is True, '판단 뒤 종가 둘이면 맞음')
    ok(ver({**HALF, 'made': '2026-12-22T01:25+09:00'}, f) is True, '새벽 판단 → 그날 아침 종가부터 셈')
    ok(ver({**HALF, 'made': '2026-12-22T07:00+09:00'}, f) is not True, '판단 뒤 종가가 하루뿐이면 이틀로 치지 않음')
    ok(ver({**HALF, 'made': '2026-12-23T06:59+09:00'}, f) is None, '판단 뒤 종가가 없으면 기다림')
    y = play({**HALF, 'made': '2026-12-23T06:59+09:00', 'release': {'type': 'price_below', 'value': 285}}, f)[0]
    ok(y['state'] != '해제', '판단 전 종가로 풀리지도 않음')
    # '또는' 안에 든 것은 약속으로 치지 않음
    alt = {**HALF, 'verify': [{'type': 'any', 'of': [HALF['verify'][0], {'type': 'close', 'ticker': 'AAA', 'op': '>', 'value': 1}]}, *HALF['verify'][1:]]}
    ok(CC.lint(alt) and not CC.lint({**alt, 'cond_role': 'screen'}), "'또는'으로 약속을 비켜 가면 린트가 잡음")
    g = F('2026-12-22T07:00')
    g['bars']['BBB'][-1] = ('2026-12-21', 300.0, None)
    ok(ver(alt, g) is not True, "화면 선이 '또는' 안에만 있으면 선도 따로 잼")
    # 계좌를 못 읽음 · 계좌가 안 적힘 · 글뿐인 풀림
    ok(ver(HALF, bbb_at('2026-12-23T07:00', hold={})) is not True, '빈 계좌면 안 울림')
    h = bbb_at('2026-12-23T07:00')
    h['hold'] = {}
    ok(ver({**HALF, 'verify': HALF['verify'][:2]}, h) is None, '계좌를 못 읽으면 모름')
    ok(ver({k: v for k, v in HALF.items() if k != 'account'}, f) is None, '계좌가 안 적히면 모름')
    ok(ver({**HALF, 'release_note': '분위기가 돌아서면'}, f) is None and CC.lint({**HALF, 'release_note': '분위기가 돌아서면'}), '글뿐인 풀림 조건은 모름·린트 막음')
    ok(ver({**HALF, 'release_verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 290}]}, f) is False, '풀림 조건에 닿았으면 안 울림')
    # 실제 파일이 깨짐
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'wealth', 'db'))
    open(os.path.join(tmp, 'wealth', 'db', 'holdings.json'), 'w').write('{깨짐')
    ok(CC.facts(tmp, tmp, [], f['t'])['hold'] == {}, '보유 파일이 깨지면 빈 계좌가 아니라 모름')
    # 지표 — 끝나지 않은 날의 값·묵은 값
    ok(CC.ind_fresh('fg', '2026-12-21', at('2026-12-22T07:00')) and not CC.ind_fresh('fg', '2026-12-22', at('2026-12-22T23:50')), '장중에 찍힌 지표는 안 씀')
    ok(not CC.ind_fresh('fg', '2026-12-10', at('2026-12-22T07:00')), '묵은 지표는 안 씀')
    # 적은 뒤 할 일이 바뀜 · 묶음 가운데 하나만 바뀜
    def queue(x, f):
        """발동 줄만 적고(보내지 않음) → (장부 폴더, 자료 폴더, 허브)."""
        tmp = tempfile.mkdtemp()
        L = os.path.join(tmp, 'L')
        hub = os.path.join(tmp, 'H')
        os.makedirs(os.path.join(L, 'wealth', 'turn'))
        os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'))
        xs = x if isinstance(x, list) else [x]
        json.dump({'triggers': copy.deepcopy(xs)}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
        accounts(L)
        q = {'px': {z['target']: f['bars'][z['target']][-1][1] for z in xs}, 'bars': {}, 'ind': {}, 'eps': {}}
        TW.run(L, hub, tmp, t=f['t'], q=q, F=f)
        return L, tmp, hub

    def go(L, tmp, hub, f, tg=None, mins=0):
        out = []
        t = f['t'] + dt.timedelta(minutes=mins)
        PU.send(L, tmp, tg=lambda m: (out.append(m), tg(m) if tg else 'ok')[1], t=t, hub=hub, live=PU.live_of(L, hub, t, f))
        return '\n'.join(out)

    def edit(L, fn):
        p = os.path.join(L, 'wealth', 'triggers.json')
        d = json.load(open(p))
        fn(d['triggers'])
        json.dump(d, open(p, 'w'))
    ok('줄이자' in go(*queue(HALF, f), f), '바뀐 것이 없으면 나감')
    for what, fn in (('크기', lambda T: T[0].update(action='acc1 BBB 전부')), ('방향', lambda T: T[0].update(side='buy')), ('계좌', lambda T: T[0].update(account='acc2')),
                     ('조건', lambda T: T[0]['verify'][0].update(value=270))):
        q = queue(HALF, f)
        edit(q[0], fn)
        ok('줄이자' not in go(*q, f), f'적은 뒤 {what}이(가) 바뀌면 옛 문구는 안 나감')
    # 봤음을 누른 뒤 · 처음 알림이 안 나갔으면 다시 알림도 없음
    q = queue(HALF, f)
    edit(q[0], lambda T: T[0].update(acked=True))
    ok(go(*q, f) == '', '봤음을 누르면 줄 서 있던 것도 안 나감')
    # 일부만 실패 — 나간 것은 다시 안 나감
    two = [HALF, {**HALF, 'id': 't20261222-aaa', 'target': 'AAA', 'side': 'sell', 'cond': {'type': 'price_below', 'value': 99999}, 'action': 'acc1 AAA 줄이자',
                  'verify': [{'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 99999}]}]
    f['bars']['AAA'].append(('2026-12-22', f['bars']['AAA'][-1][1], None))
    q = queue(two, f)
    seen = []
    first = go(*q, f, tg=lambda m: seen.append(m) or ('ok' if len(seen) == 1 else '실패'))
    again = go(*q, f, mins=2)
    ok(len(seen) == 2 and '줄이자' in again and seen[0] not in again and seen[1].split('\n\n')[1] in again and PU.TW_SAME in again, '하나만 실패하면 실패한 것만 다시 보냄')

    # 네온 두 번째 검증 — 날짜만 적힌 판단 · 수집 고장 · 섞인 시장 · 이름 틀린 지표 · 전량 판 계좌 · 봤음 · 묶음 일부 풀림
    day = {**HALF, 'made': '2026-12-22', 'action': 'acc1 BBB 절반 줄이자 — 285 아래 + 내년 EPS 하향일 때', 'verify': [{**HALF['verify'][0], 'days': 1}, *HALF['verify'][1:]]}
    ok(ver(day, F('2026-12-22T10:00')) is not True and ver(day, f) is True, '시각 없는 판단은 그날 이미 나온 종가로 안 울림')
    slow = F('2026-12-22T06:30', '2026-12-18')
    ok(CC.verify(HALF, slow, [HALF])['late'] is True, '마감 직후 빈 종가는 기다림')
    slow['t'] = at('2026-12-22T15:00')
    ok(CC.verify(HALF, slow, [HALF])['late'] is False, '한참 지나도 비면 자료 고장으로 알림')
    nest = {**HALF, 'verify': [{'type': 'any', 'of': [{'type': 'all', 'of': [HALF['verify'][0], {'type': 'human', 'text': '실적'}]}]}]}
    ok(CC.verify(nest, F('2026-12-22T06:30', '2026-12-18'), [nest])['late'] is False, '겹조건 안쪽의 모름도 봄')
    ok(ver({**HALF, 'until': '2026-12-21'}, f) is not True, '기한 뒤 종가로는 안 울림')
    ok(any('released' in b for b in CC.lint({**FIRST, 'verify': [{'type': 'released', 'series': 'PCEPILFE', 'period': '2026-11-01'}, *FIRST['verify']]})), '틀린 자료 이름은 린트가 잡음')
    import port_sync as PS
    tmp = tempfile.mkdtemp()
    accounts(tmp)
    os.makedirs(os.path.join(tmp, 'wealth', 'judgments', 'acc1'))
    json.dump({'fp': 'abc'}, open(os.path.join(tmp, 'wealth', 'judgments', 'acc1', '20261220-0900.json'), 'w'))
    ok(set(PS.stale_judgments(tmp)) == {'acc1'} and REAL_STALE(tmp) == {'acc1'}, '전부 판 계좌도 바뀐 계좌로 잡음')
    open(os.path.join(tmp, 'wealth', 'db', 'holdings.json'), 'w').write('{깨짐')
    ok(REAL_STALE(tmp) is None, '계좌 파일이 깨지면 모름')
    x = {'id': 'a', 'fire_id': 'F2', 'fired_at': '2026-12-26T06:30+09:00', 'repeated': {'2026-12-27': 'R1'}}
    ok(not PU.B.acked(x, {'a': '2026-12-22T09:00:00+09:00'}) and PU.B.acked(x, {'a': '2026-12-26T09:00:00+09:00'}) and PU.B.acked(x, {'R1': ''}), "지난 울림의 '봤음'은 새 울림을 안 막고, 다시 알림에 누른 것도 봄")
    pair = [{**HALF, 'axis': 'semi'}, {**HALF, 'axis': 'semi', 'id': 't20261222-half2'}]
    q = queue(pair, f)
    T = TW.load_triggers(q[0])[1]
    ok(T[0]['fire_id'] == T[1]['fire_id'] and T[0].get('fire_group'), '같은 방향 두 장은 한 번에 묶음')
    edit(q[0], lambda T: T[0]['verify'][0].update(value=200) or T[0]['cond'].update(value=200))
    ok('줄이자' not in go(*q, f), '한 장이 풀리면 묶음 문구는 안 나감')
    for _ in range(2):
        TW.run(q[0], q[2], q[1], t=f['t'], q={'px': {'BBB': 280.0}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f)
    s = go(*q, f, mins=10)
    ok('줄이자' in s and '2장' not in s, f'남은 한 장은 혼자 다시 나감 ({s[:200]})')
    # 모름으로 알린 뒤 다시 확인되면 다시 알림
    y, s, L, tmp = play(HALF, bbb_at('2026-12-23T07:00'))
    h = bbb_at('2026-12-23T10:00', hold=())
    h['hold'] = {}
    y, s1, *_ = play(HALF, h, L=L, tmp=tmp)
    y, s2, *_ = play(HALF, bbb_at('2026-12-23T10:30'), L=L, tmp=tmp)
    ok('줄이자' in s and quiet(s1) and s1 and y['state'] == '발동' and '줄이자' in s2, '모름이라 알렸으면 확인된 뒤 다시 알림')


def third_review():
    """12/22 세 번째 검증(아스트라)에서 나온 반례."""
    ver = lambda x, f: CC.verify(x, f, [x])['ok']
    import ledger as LG
    # A1 발표 시각 — 날짜만 적힌 known_at은 실제로 받은 때로. 실제 장부 읽기 길까지
    ok(CC.known(LG, {'known_at': '2026-12-24', 'got_at': '2026-12-24T22:40:00+09:00'}) == at('2026-12-24T22:40'), '날짜만 있으면 받은 시각')
    ok(CC.known(LG, {'known_at': '2026-12-24'}) >= at('2026-12-26T00:00'), '받은 시각도 없으면 뒤로 미룸')
    ok(CC.known(LG, {'known_at': '2026-12-24T22:30+09:00', 'got_at': '2026-12-27T01:00+09:00'}) == at('2026-12-24T22:30'), '시각이 있으면 그 시각')
    rs, gs = LG._read_series, LG.get_series
    LG._read_series = lambda i: [{'date': '2026-11-01', 'value': '129.1', 'known_at': '2026-12-24', 'got_at': '2026-12-24T22:40:00+09:00'}]
    LG.get_series = lambda ids, **k: {}
    try:
        tmp = tempfile.mkdtemp()
        rel = CC.facts(tmp, tmp, [], at('2026-12-25T07:00'), series=['fred:PCEPILFE'])['rel']
    finally:
        LG._read_series, LG.get_series = rs, gs
    f = F('2026-12-25T07:00', hold=('ETF',), rel=rel)
    f['bars']['AAA'] += [(d, 530.0, None) for d in ('2026-12-22', '2026-12-23', '2026-12-24')]
    f['bars']['^GSPC'] += [(d, 7250.0, None) for d in ('2026-12-22', '2026-12-23', '2026-12-24')]
    f['stance']['valid_until'] = '2027-01-31'
    pce2 = {'type': 'all', 'of': FIRST['verify'][:2]}
    ok(CC.one(pce2, FIRST, f)['ok'] is not True, '발표 뒤 종가가 하루면 이틀이 아님(날짜만 있는 실제 자료)')
    # A4 '또는' 갈래 안의 발표
    ok(CC.one({'type': 'any', 'of': [pce2, {'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 1}]}, {**FIRST, 'verify': []}, f)['ok'] is not True, "'또는' 갈래 안의 발표도 그 뒤 종가만")
    # A2·A3 다른 종목의 이틀·추정을 빌려 쓰지 않음, 부등호
    one_day = {'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}
    ok(CC.lint({**HALF, 'verify': [one_day, {'type': 'close', 'ticker': 'AAA', 'op': '>', 'value': 1, 'days': 2}, *HALF['verify'][1:]]}), '다른 종목의 이틀을 빌리면 막음')
    ok(CC.lint({**HALF, 'verify': [HALF['verify'][0], {'type': 'rev', 'ticker': 'AAA', 'want': 'down'}]}), '다른 종목의 추정을 빌리면 막음')
    duo = {**HALF, 'target': 'AAA·CCC', 'action': 'acc1 AAA 줄이고 CCC로', 'label': 'CCC 종가 100 위 이틀 + AAA 종가 90 아래', 'cond': {'type': 'manual'}}
    c1, a1 = {'type': 'close', 'ticker': 'CCC', 'op': '>', 'value': 100}, {'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 90}
    ok(not CC.lint({**duo, 'verify': [{**c1, 'days': 2}, a1]}) and CC.lint({**duo, 'verify': [c1, {**a1, 'days': 2}]}), '대상이 둘이면 이틀이라고 적은 그 종목에')
    w = {'type': 'ind', 'series': 'fg', 'op': '<', 'value': 20}
    ok(not CC.covered(w, [{**w, 'op': '<='}]) and CC.covered({**w, 'op': '<='}, [w]) and CC.covered(w, [w]), '느슨한 부등호는 엄격한 선을 대신 못 함')
    # A6 깨진 계좌 칸
    for v, good in (({'holdings': None, 'fp': 'abc'}, False), ({'rows': [], 'fp': 'abc'}, False), ({'rows': [{'ticker': 'AAA'}]}, False), ({'rows': [{'ticker': 'AAA', 'qty': 'x'}]}, False), ({}, False),
                    ({'rows': []}, True), ({'rows': [{'ticker': 'AAA', 'qty': 3}, {'ticker': 'CASH_USD'}]}, True)):
        ok(PU.B.rows_ok(v) is good, f'계좌 칸 {v} → {good}')
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'wealth', 'db'))
    json.dump({'accounts': {'acc1': {'holdings': None, 'fp': 'abc'}}}, open(os.path.join(tmp, 'wealth', 'db', 'holdings.json'), 'w'))
    ok('acc1' not in CC.facts(tmp, tmp, [], at('2026-12-23T07:00'))['hold'], '깨진 계좌는 빈 계좌가 아니라 모름')
    # A8 중립 문구
    n = AG.neutral({'id': 'x', 'kind': 'trigger', 'target': 'BBB', 'left': ['BBB 지금 5주 정리', '전량 처분', 'BBB 종가 285 아래 — 확정 전']})
    ok('정리' not in str(n['push']) and '처분' not in str(n['push']) and '확정 전' in str(n['push']), '중립 문구에 자유 글이 안 섞임')
    # C4 풀림 조건에만 있는 발표 자료도 읽음
    got = {}
    fx, CC.facts = CC.facts, lambda *a, **k: got.setdefault('s', a[-1]) and {} or {}
    TW.facts_for('', '', [{**HALF, 'release_verify': [FIRST['verify'][1]]}], None)
    CC.facts = fx
    ok(got['s'] == {'fred:PCEPILFE'}, '풀림 조건의 발표 자료도 모음')

    # ── 줄 세우고 보내는 길
    def world(xs, f, subs=0):
        tmp = tempfile.mkdtemp()
        L, hub = os.path.join(tmp, 'L'), os.path.join(tmp, 'H')
        os.makedirs(os.path.join(L, 'wealth', 'turn')); os.makedirs(os.path.join(hub, 'core', 'b', 'inbox')); os.makedirs(os.path.join(tmp, 'wealth', 'push'))
        json.dump({'triggers': copy.deepcopy(xs)}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
        accounts(L)
        if subs:
            PU.B.write(PU.subs_path(tmp), [{'endpoint': f'e{i}'} for i in range(subs)])
        return L, tmp, hub

    def watch(w, f, px=280.0):
        TW.run(w[0], w[2], w[1], t=f['t'], q={'px': {'BBB': px}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f)

    def push(w, f, tg=None, mins=0):
        out, t = [], f['t'] + dt.timedelta(minutes=mins)
        PU.send(w[0], w[1], tg=lambda m: (out.append(m), tg(m) if tg else 'ok')[1], t=t, hub=w[2], live=PU.live_of(w[0], w[2], t, f))
        return '\n'.join(out)

    def edit(w, fn):
        p = os.path.join(w[0], 'wealth', 'triggers.json')
        d = json.load(open(p))
        fn(d['triggers'])
        json.dump(d, open(p, 'w'))

    def ack(w, *ids, t='2026-12-23T07:01:00+09:00'):
        json.dump([{'id': i, 'at': t} for i in ids], open(os.path.join(w[1], 'wealth', 'push', 'ack.json'), 'w'))
    f = bbb_at('2026-12-23T07:00')
    # C1·A5 할 일을 고치면 옛 글은 막히고 새 글이 한 번 나감
    for fn, new in ((lambda T: T[0].update(action='acc1 BBB 두 주만 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 하향일 때'), '두 주만'), (lambda T: T[0].update(action='acc1 BBB 두 주만 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 하향일 때', say={'hit': 'BBB 두 주만 줄이자'}), '두 주만')):
        w = world([HALF], f)
        watch(w, f)
        edit(w, fn)
        s0 = push(w, f)
        watch(w, f)
        s1 = push(w, f, mins=1)
        ok('줄이자' not in s0 and new in s1, f'고친 할 일이 새로 나감 ({s1[:120]})')
        ok(push(w, f, mins=2) == '', '같은 글은 되풀이하지 않음')
    # B2 '확인 필요' 동안 누른 봤음
    w = world([HALF], f)
    watch(w, f)
    push(w, f)
    fid = TW.load_triggers(w[0])[1][0]['fire_id']
    h = copy.deepcopy(f); h['est'] = {}
    watch(w, h)
    push(w, h, mins=20)
    ack(w, fid, t='2026-12-23T10:05:00+09:00')
    watch(w, f)
    ok(push(w, f, mins=40) == '' and TW.load_triggers(w[0])[1][0]['state'] == '발동', '모름 동안 누른 봤음도 살아 있어 다시 안 울림')
    # C2·C3 묶음에서 한 장이 지워지거나 한 장만 봤음
    pair = [{**HALF, 'axis': 'semi'}, {**HALF, 'axis': 'semi', 'id': 't20261222-half2'}]
    for how in ('지움', '봤음'):
        w = world(pair, f)
        watch(w, f)
        edit(w, lambda T: T.pop(0)) if how == '지움' else ack(w, HALF['id'])
        s0 = push(w, f)
        watch(w, f)
        s1 = push(w, f, mins=2)
        ok('줄이자' not in s0 and '줄이자' in s1 and '2장' not in s1, f'묶음 한 장 {how} — 남은 장은 혼자 나감')
    # B3 긴 글이 나뉘어 뒤 조각만 실패
    long = {**HALF, 'basis': '근거 ' + '가나다라마바사 ' * 700}
    w = world([long], f)
    watch(w, f)
    seen = []
    ts = PU.tg_text
    PU.tg_text = lambda b, every=False: '첫 조각\n\n' + '나' * 3990 + '\n\n끝 조각'
    try:
        push(w, f, tg=lambda m: seen.append(m) or ('ok' if len(seen) == 1 else '실패'))
    finally:
        PU.tg_text = ts
    n0 = len(seen)
    s1 = push(w, f, mins=6)
    ok(n0 >= 2 and seen[0] not in s1 and s1.count('조각') <= 1 and s1, '못 나간 조각만 다시 보냄')
    # A7·B4 앱 푸시 — 기기 사이에도 다시 확인, 보낸 것은 곧바로 적음
    w = world([HALF], f, subs=2)
    watch(w, f)
    so, vp, hits = PU.send_one, PU.vapid, []
    PU.vapid = lambda d: (None, None)

    def fake(s, p, *a, **k):
        hits.append(str(p))
        ack(w, HALF['id'], t='2026-12-23T07:00:30+09:00')   # 첫 기기로 나간 뒤 '봤음'
        return 201
    PU.send_one = fake
    try:
        s0 = push(w, f)
        ok(len(hits) == 1 and s0 == '', "첫 기기 뒤 '봤음'이면 둘째 기기·텔레그램은 안 나감")
        w = world([HALF], f, subs=1)
        watch(w, f)
        hits.clear()
        PU.send_one = lambda s, p, *a, **k: hits.append(1) or 201

        def boom(m):
            raise KeyboardInterrupt
        try:
            push(w, f, tg=boom)
        except KeyboardInterrupt:
            pass
        push(w, f, mins=1)
        ok(len(hits) == 1, '앱으로 나간 뒤 멈춰도 앱에 두 번 안 감')
        ok('줄이자' in push(w, f, mins=6), '못 간 텔레그램은 5분 뒤 감')
    finally:
        PU.send_one, PU.vapid = so, vp
    # A9 B 실행기가 띄울 글 — 그 자리에서 다시 확인
    w = world([HALF], f)
    watch(w, f)
    push(w, f)
    fid = TW.load_triggers(w[0])[1][0]['fire_id']
    say = lambda mins=5, g=f: PU.said(w[0], w[1], w[2], fid, f['t'] + dt.timedelta(minutes=mins), PU.live_of(w[0], w[2], f['t'] + dt.timedelta(minutes=mins), g))
    ok('줄이자' in say() and say(40) == '', '30분 안에만')
    g = copy.deepcopy(f); g['hold']['acc1']['BBB']['qty'] = 5.0
    ok(say(5, g) == '', '그사이 계좌가 바뀌면 안 띄움')
    ack(w, fid)
    ok(say() == '', '봤음이면 안 띄움')
    # C5·C6
    late = F('2026-12-22T06:04', '2026-12-18')
    w = world([HALF], late)
    watch(w, late)
    late['t'] = at('2026-12-22T15:00')
    watch(w, late)
    ok([p for r, _, fs in os.walk(w[2]) for p in fs if '트리거자료빔' in p], '확인 필요로 있던 장도 종가 수집이 고장 나면 알림')
    # ── 네온 세 번째
    r1 = {'fred:PCEPILFE': {'2026-11-01': at('2026-12-23T22:40')}}
    fg = {**FIRST, 'target': 'fg', 'verify': [FIRST['verify'][1], {'type': 'ind', 'series': 'fg', 'op': '<', 'value': 20}]}
    g = F('2026-12-23T22:45', rel=r1); g['ind']['fg'] = ('2026-12-22', 18.0)
    ok(CC.one(fg['verify'][1], fg, g)['ok'] is None, '발표를 함께 약속하면 발표 전 지표는 안 셈')
    g['t'] = at('2026-12-24T07:00'); g['ind']['fg'] = ('2026-12-23', 18.0)
    ok(CC.one(fg['verify'][1], fg, g)['ok'] is True, '발표 뒤에 끝난 날의 지표는 셈')
    ok(CC.newer_than({'id': 'a', 'made': '2026-12-22', 'judgment': 'j1'}, {'id': 'b', 'made': '2026-12-22', 'judgment': 'j2'}) is None, '같은 날 시각 없는 다른 판단은 앞뒤를 모름')
    g = F('2026-12-24T16:30'); g['market']['069500'] = 'kr'; g['bars']['069500'] = [(d, 100.0, None) for d in ('2026-12-22', '2026-12-23', '2026-12-24')]
    ok(CC.one({'type': 'close', 'ticker': '069500', 'op': '>', 'value': 1}, {**HALF, 'until': '2026-12-23'}, g)['ok'] is False, '기한 뒤 종가만 남으면 기다리지 않음')
    # 보낸 기록이 깨지면 멈춤 · 기록이 정리돼도 봤음은 지킴
    w = world([HALF], f)
    watch(w, f)
    push(w, f)
    sp = os.path.join(w[0], 'wealth', 'turn', 'push_state.json')
    open(sp, 'w').write('{깨짐')
    ok(push(w, f, mins=5) == '' and open(sp).read() == '{깨짐' and any('보낸기록깨짐' in p for _, _, fs in os.walk(w[2]) for p in fs), '보낸 기록이 깨지면 다시 보내지 않고 알림')
    for seen_ in (True, False):
        w = world(pair, f)
        watch(w, f)
        push(w, f)
        gid = TW.load_triggers(w[0])[1][0]['fire_id']
        if seen_:
            ack(w, gid)
        edit(w, lambda T: T.pop(0))
        json.dump({'sent': {}}, open(os.path.join(w[0], 'wealth', 'turn', 'push_state.json'), 'w'))
        g = copy.deepcopy(f); g['t'] = at('2026-12-23T08:00' if seen_ else '2026-12-26T00:30')
        watch(w, g)
        ok(TW.load_triggers(w[0])[1][0].get('fire_id') == gid, '이미 나간 묶음은 기록이 지워져도 다시 안 울림')
    # 할 일을 고쳐 새로 울리면 옛 울림의 '사고팔지 마세요'는 안 감
    w = world([HALF], f)
    watch(w, f)
    edit(w, lambda T: T[0].update(action='acc1 BBB 두 주만 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 하향일 때'))
    watch(w, f)
    s1 = push(w, f)
    ok('두 주만' in s1 and '사고팔지' not in s1, '새 할 일과 옛 보류 글이 함께 안 감')
    x = {'id': 'a', 'fired_at': '2026-12-26T10:30+09:00', 'fired_ts': '2026-12-26T10:30:50+09:00'}
    ok(not PU.B.acked(x, {'a': '2026-12-26T10:30:05+09:00'}) and PU.B.acked(x, {'a': '2026-12-26T10:31:00+09:00'}), '같은 분에 누른 지난 봤음은 새 울림을 안 막음')

    # ───── 네 번째(12/22 아스트라) ─────
    act = lambda s: '두 주만' if '두 주만' in s else '절반' if '절반' in s else ''
    fid_ = lambda w: TW.load_triggers(w[0])[1][0].get('fire_id')
    tp = os.path.join('wealth', 'triggers.json')
    # A4 한 울림에서 앱·텔레그램·B 글의 할 일이 같음 / 서로 다른 크기를 적으면 안 나감
    for say_, want in (({'hit': 'BBB 바로 줄이자'}, '절반'), ({'past': '이미 지나쳤으면 이번엔 쉬고 다음 판단'}, None), ({'hit': 'BBB 두 주만 줄이자'}, ''), ({'past': '이미 지나쳤으면 전부'}, '')):
        w = world([{**HALF, 'say': say_}], f, subs=1)
        watch(w, f) if want is not None else TW.run(w[0], w[2], w[1], t=f['t'], q={'px': {'BBB': 200.0}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f)
        apps, so, vp = [], PU.send_one, PU.vapid
        PU.send_one, PU.vapid = lambda s, p, *a, **k: apps.append(p['body']) or 201, lambda d: (None, None)
        try:
            push(w, f)
            tg_ = push(w, f, mins=6)
        finally:
            PU.send_one, PU.vapid = so, vp
        b_ = PU.said(w[0], w[1], w[2], fid_(w), f['t'] + dt.timedelta(minutes=2), PU.live_of(w[0], w[2], f['t'], f)) if fid_(w) else ''
        if want is None:
            ok(all('쉬고 다음 판단' in z and quiet(z.replace('할 일: 이미 지나쳤으면', '')) and '비중' not in z for z in (apps[0], b_, tg_)), f'지나친 단계의 말도 세 채널이 같음 {apps} {tg_}')
        else:
            ok({act(z) for z in (*apps, tg_, b_) if quiet(z) is False} == ({want} if want else set()), f'채널마다 같은 할 일만({say_})')
    # A3 발표로 풀리는 매수 — 예정 때가 지났는데 값이 없으면 모름
    rel_ = {**FIRST, 'release_verify': [{'type': 'released', 'series': 'fred:X', 'period': '2026-11-01', 'due': '2026-12-23T22:30'}]}
    g = F('2026-12-23T22:00', rel={'fred:X': {'2026-10-01': at('2026-11-25T22:40')}})
    ok(CC.one(rel_['release_verify'][0], rel_, g)['ok'] is False, '예정 때 전이면 아직')
    g['t'] = at('2026-12-23T22:45')
    ok(CC.one(rel_['release_verify'][0], rel_, g)['ok'] is None, '예정 때가 지났는데 값이 없으면 모름')
    ok(any('due' in b for b in CC.lint({**rel_, 'release_verify': [{'type': 'released', 'series': 'fred:X', 'period': '2026-11-01'}]})) and not any('due' in b for b in CC.lint(rel_)), '풀림의 발표에는 예정 때가 꼭')
    # A2 발표 둘 중 하나 + 옆의 종가
    two = {'id': 't', 'made': '2026-12-18T10:00+09:00', 'account': 'acc1', 'target': 'AAA', 'verify': [{'type': 'any', 'of': [{'type': 'released', 'series': 'fred:P', 'period': 'x'}, {'type': 'released', 'series': 'fred:C', 'period': 'x'}]},
           {'type': 'close', 'ticker': 'AAA', 'op': '>', 'value': 1, 'days': 2}]}
    g = bbb_at('2026-12-23T22:45', rel={'fred:P': {'x': at('2026-12-23T22:40')}, 'fred:C': {'w': at('2026-11-25T22:40')}})
    g['bars']['AAA'].append(('2026-12-22', 510.0, None))
    ok(CC.one(two['verify'][0], two, g)['ok'] is True and CC.one(two['verify'][1], two, g)['ok'] is None, '둘 중 한 발표가 나와도 그 뒤 종가만 셈')
    # A1·A5 린트
    rv = HALF['verify']
    ok(any('며칠 연속' in b for b in CC.lint({**HALF, 'verify': [{**rv[0], 'ticker': 'AAA'}, *rv[1:]]})), '대상 종목 종가가 없으면 다른 종목의 이틀을 안 빌림')
    ok(any('추정 방향' in b for b in CC.lint({**HALF, 'verify': [rv[0], {**rv[1], 'want': 'up'}, rv[2]]})) and not CC.lint(HALF) and not CC.lint(FIRST), '하향이라고 적고 상향을 재면 막음')
    ok(any('추정' in b for b in CC.lint({**HALF, 'target': 'AAA·BBB', 'action': 'BBB 종가 2일 연속 285 아래, BBB 하향>상향이면 절반', 'verify': [rv[0], {**rv[1], 'ticker': 'AAA'}, rv[2]]})), '다른 대상의 추정을 안 빌림')
    two_ = {**HALF, 'target': 'AAA·BBB', 'action': 'AAA·BBB 2일 연속 285 아래면 줄이자'}
    ok(any('모자람' in b for b in CC.lint({**two_, 'verify': [rv[0], {**rv[0], 'ticker': 'AAA', 'days': 1}]})) and any('종가 조건이 verify에 없음' in b for b in CC.lint({**two_, 'verify': rv[:1]}))
       and not CC.lint({**two_, 'verify': [rv[0], {**rv[0], 'ticker': 'AAA'}]}), '붙여 쓴 두 종목은 둘 다 이틀')
    # 대세 무효선은 이 트리거의 발표 시각과 무관 — 하루 늦는 금리로 안 막힘
    g = F('2026-12-24T07:00', rel={'fred:PCEPILFE': {'2026-11-01': at('2026-12-23T22:40')}}); g['ind']['hy'] = g['ind']['dgs10'] = ('2026-12-22', 3.2)
    ok(all(r['ok'] is True for r in CC.always(FIRST, g, [FIRST], ()) if '무효선' in r['text'] and '^GSPC' not in r['text']), '발표 전날 금리라도 무효선은 잼')
    # A6
    ok(not B.rows_ok(None) and not B.rows_ok('x') and B.rows_ok([]), '계좌 값이 비었거나 글이면 모름')
    w = world([HALF], f)
    json.dump({'accounts': {'acc1': {'rows': [], 'fp': ''}}}, open(os.path.join(w[0], 'wealth', 'db', 'holdings.json'), 'w'))
    os.makedirs(os.path.join(w[0], 'wealth', 'judgments', 'acc1'))
    open(os.path.join(w[0], 'wealth', 'judgments', 'acc1', '20261222.json'), 'w').write('{깨짐')
    ok(REAL_STALE(w[0]) == {'acc1'}, '빈 계좌라도 마지막 판단을 못 읽으면 새 판단 전')
    # B1 근거·조건 글만 고침 → 다시 안 울림. 봤음 뒤라도 다른 할 일이면 새로
    w = world([HALF], f)
    watch(w, f); push(w, f)
    i0 = fid_(w)
    edit(w, lambda T: T[0].update(basis='오타 고침', label='이름표도 고침', judgment='새 판단', say={'far': '설명'}))
    watch(w, f)
    ok(push(w, f, mins=10).count('자산관리사 (1건)') == 0 and fid_(w) == i0, '근거만 고치면 같은 할 일을 다시 알리지 않음')
    ack(w, i0)
    edit(w, lambda T: T[0].update(action='acc1 BBB 두 주만 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 하향일 때'))
    watch(w, f)
    ok('두 주만' in push(w, f, mins=12), '봤음 뒤에 할 일이 바뀌면 새로 알림')
    # C5 안내 재시도 — 그사이 진짜로 울렸으면 '사고팔지 마세요'는 거둠
    h = copy.deepcopy(f); h['est'] = {}
    w = world([HALF], h, subs=1)
    so, vp = PU.send_one, PU.vapid
    PU.send_one, PU.vapid = lambda *a, **k: 201, lambda d: (None, None)
    try:
        watch(w, h); push(w, h, tg=lambda m: '실패')
        watch(w, f)
        s1 = push(w, f, mins=2)
        s2 = push(w, f, mins=8)
        ok('절반' in s1 and '사고팔지' not in s1 + s2, f'옛 안내가 새 할 일 뒤에 안 감 {s2}')
        w = world([HALF], h, subs=1)
        watch(w, h); push(w, h, tg=lambda m: '실패')
        s2 = push(w, h, mins=6)
        ok('사고팔지' in s2 and '이미 하셨으면' not in s2, '안내 재시도에는 할 일 꼬리말이 없음')
        # C4 마감 직후 몇 분은 버리지 않고 기다림
        w = world([HALF], f, subs=1)
        watch(w, f); push(w, f, tg=lambda m: '실패')
        lost = copy.deepcopy(f); lost['est'] = {}
        ok(push(w, lost, mins=6) == '' and '절반' in push(w, f, mins=12), '잠깐 모르면 조각을 버리지 않고 다시 봄')
        # B4 첫 기기로 나간 뒤 둘째 기기에서 멈춤
        w = world([HALF], f, subs=2)
        watch(w, f)
        hit_ = []

        def stop(s, *a, **k):
            hit_.append(s['endpoint'])
            if len(hit_) == 2:
                raise KeyboardInterrupt
            return 201
        PU.send_one = stop
        try:
            push(w, f)
        except KeyboardInterrupt:
            pass
        push(w, f, mins=1)
        ok(hit_ == ['e0', 'e1'] and '절반' in push(w, f, mins=6), '둘째 기기에서 멈춰도 첫 기기에 다시 안 가고 텔레그램은 감')
    finally:
        PU.send_one, PU.vapid = so, vp
    # A7 두 건 재시도 — 첫 건을 보내는 사이 '봤음'이면 둘째는 안 나감
    w = world([HALF, {**HALF, 'id': 't20261222-half9', 'target': 'AAA', 'account': 'acc1', 'action': 'acc1 AAA 줄이자', 'cond': {'type': 'price_above', 'value': 1}, 'verify': [{'type': 'close', 'ticker': 'AAA', 'op': '>=', 'value': 1}]}], f)
    f2 = copy.deepcopy(f); f2['bars']['AAA'].append(('2026-12-22', 505.0, None))
    TW.run(w[0], w[2], w[1], t=f2['t'], q={'px': {'BBB': 280.0, 'AAA': 505.0}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f2)
    n0 = push(w, f2)
    seen = []
    push(w, f2, mins=6, tg=lambda m: seen.append(m) or ack(w, HALF['id'], 't20261222-half9') or 'ok')
    ok(n0.count('자산관리사 (1건)') == 2 and len(seen) == 1, f'재시도도 한 건씩 바로 앞에서 다시 확인 {len(seen)}')
    # 아스트라 6차 — 첫 발송과 재시도 사이에 선을 지나침·되돌아옴 / 나가기 전에 지나침
    f4 = copy.deepcopy(f); f4['bars']['BBB'][-2:] = [('2026-12-21', 284.0, None), ('2026-12-22', 284.0, None)]
    PS = {**HALF, 'past_pct': 1, 'say': {'past': '선({lv})보다 {d}% 지남({now}) — 이번엔 쉬고 다음 판단'}}
    so, vp = PU.send_one, PU.vapid
    for what, px in (('지나침', 270.0), ('되돌아옴', 300.0)):
        w = world([PS], f4); watch(w, f4, 284.0); push(w, f4, tg=lambda m: '실패')
        watch(w, f4, px)
        ok('절반' not in push(w, f4, mins=6), f'한 번도 못 나갔는데 {what} — 옛 글은 안 나감')
        w = world([PS], f4, 1)   # 앱으로는 나가고 텔레그램만 5분 뒤 다시
        PU.send_one, PU.vapid = (lambda *a, **k: 201), (lambda d, make=True: ('a', 'b'))
        try:
            watch(w, f4, 284.0); push(w, f4, tg=lambda m: '실패')
            ok('절반' in push(w, f4, mins=6), '그대로면 다시 보냄') if px == 270.0 else None
            w = world([PS], f4, 1); watch(w, f4, 284.0); push(w, f4, tg=lambda m: '실패')
            watch(w, f4, px)
            ok(TW.load_triggers(w[0])[1][0]['stage'] in ('past', 'back') and '절반' not in push(w, f4, mins=6), f'첫 알림 뒤 {what} — 처음 글을 다시 안 보냄')
        finally:
            PU.send_one, PU.vapid = so, vp
    # 첫 발송이 실패한 채 되돌아왔다가 다시 닿으면 새로 울림 — 조용히 사라지지 않음
    w = world([PS], f4); watch(w, f4, 284.0); push(w, f4, tg=lambda m: '실패'); watch(w, f4, 300.0)
    ok('절반' not in push(w, f4, mins=6), '되돌아온 동안은 쉼')
    watch(w, f4, 284.0); watch(w, f4, 284.0)
    ok('절반' in push(w, f4, mins=11), '다시 닿으면 나감')
    # 앱에 넣은 매매가 장부에 들어가기 전 / 보유 파일을 한 번 못 읽음
    import book
    w = world([HALF], f); watch(w, f)
    book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'acc2', 'kind': 'delta', 'trades': []})
    ok(set(book.pending_accounts(w[0], w[1])) == {'acc2'}, '넣는 중인 계좌')
    book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'acc1', 'kind': 'delta', 'trades': []})
    ok('절반' not in push(w, f), '이미 앱에 적은 계좌의 할 일은 장부에 들어갈 때까지 쉼')
    os.remove(book._paths(w[1])['ops'])
    ok('절반' in push(w, f, mins=1), '들어간 뒤 그대로면 나감')
    fid0 = TW.load_triggers(w[0])[1][0]['fire_id']
    g0 = copy.deepcopy(f); g0['hold'] = {}; g0['t'] += dt.timedelta(minutes=2)
    watch(w, g0); watch(w, f)
    y = TW.load_triggers(w[0])[1][0]
    ok(y['state'] == '발동' and y['fire_id'] == fid0 and '절반' not in push(w, f, mins=3), '보유를 한 번 못 읽었다고 같은 할 일을 새 번호로 또 말하지 않음')
    watch(w, g0); push(w, g0, mins=2); watch(w, f)
    ok(TW.load_triggers(w[0])[1][0]['fire_id'] != fid0, "'확인되면 다시 알림'이 나갔으면 새로 알림")
    import book
    # 페이블 — 보낸 뒤 기록 전에 멈춤(장부가 되돌아감) / 응답만 실패 / 깨진 기기 키
    sp_ = lambda w: os.path.join(w[0], 'wealth', 'turn', 'push_state.json')
    w = world([HALF], f); watch(w, f)
    ok('절반' in push(w, f), '처음은 나감')
    os.path.exists(sp_(w)) and os.remove(sp_(w))
    ok(push(w, f, mins=10) == '', '장부 기록이 되돌아가도 서버 일지로 다시 안 나감')
    w = world([HALF], f); watch(w, f)
    def die(m):
        raise KeyboardInterrupt
    try:
        push(w, f, tg=die)
    except KeyboardInterrupt:
        pass
    z = push(w, f, mins=10)
    ok('절반' in z and PU.TW_SAME in z, '보내다 멈췄으면 같은 할 일일 수 있다고 밝힘')
    w = world([HALF], f); watch(w, f)
    PU.B.write(PU.subs_path(w[1]), [{'endpoint': 'https://x', 'keys': {'p256dh': 'AAAA', 'auth': 'AAAA'}}])
    PU.vapid = lambda d, make=True: ('a', 'b')
    try:
        ok('절반' in push(w, f), '깨진 기기 키 하나가 텔레그램까지 막지 않음')
    finally:
        PU.vapid = vp
    # 풀렸다 다시 맞음 — 처음 듣는 말처럼 하지 않음
    w = world([HALF], f); watch(w, f); push(w, f)
    g1 = copy.deepcopy(f); g1['est']['data']['BBB']['eps_revisions']['+1y'] = {'upLast30days': 9, 'downLast30days': 5}
    watch(w, g1); watch(w, f)
    z = push(w, f, mins=20)
    ok('절반' in z and '12/23에 알린 것과 같은 할 일' in z and '사는 행동' not in z, f'다시 울릴 때 같은 할 일이라고 밝힘 {z}')
    # 어제 지표로 할 일을 말하지 않음
    IH = {**HALF, 'verify': [*HALF['verify'], {'type': 'ind', 'series': 'a50', 'op': '<', 'value': 40}]}
    gi = copy.deepcopy(f); gi['ind']['a50'] = ('2026-12-21', 39.88); gi['ind_hist'] = {'a50': {'2026-12-21': 39.88}}
    v = CC.verify(IH, gi, [IH])
    ok(v['ok'] is None and v['late'], '그 거래일 지표가 아직이면 기다림')
    gi['ind']['a50'] = ('2026-12-22', 39.5); gi['ind_hist']['a50']['2026-12-22'] = 39.5
    v = CC.verify(IH, gi, [IH])
    ok(v['ok'] is True and '39.5(12/22)' in str(v['rows']), '들어오면 날짜와 함께')
    # ───── 아스트라 9차 ─────
    # 1 '이번엔 쉬고'로 나간 뒤 처음 나가는 '줄이자'에 '앞서 알린 할 일'이라고 하지 않음
    fp = copy.deepcopy(f); fp['bars']['BBB'][-2:] = [('2026-12-21', 281.0, None), ('2026-12-22', 281.0, None)]
    fh = copy.deepcopy(f); fh['bars']['BBB'][-2:] = [('2026-12-21', 284.0, None), ('2026-12-22', 284.0, None)]
    fq = copy.deepcopy(fh); fq['est']['data']['BBB']['eps_revisions']['+1y'] = {'upLast30days': 9, 'downLast30days': 5}
    w = world([PS], fp); watch(w, fp, 281.0)
    ok('쉬고' in push(w, fp), '지나침으로 먼저 나감')
    watch(w, fq, 284.0); watch(w, fh, 284.0)
    z = push(w, fh, mins=20)
    ok('절반' in z and '같은 할 일' not in z, f'쉬라고 했던 것을 할 일로 알렸다고 하지 않음 {z}')
    w = world([PS], fh); watch(w, fh, 284.0); push(w, fh); watch(w, fq, 284.0); watch(w, fp, 281.0)
    z = push(w, fp, mins=20)
    ok('쉬고' in z and '같은 할 일' not in z, f'할 일 뒤의 쉬라는 말도 같은 할 일이 아님 {z}')
    # 모든 길이 실패한 것은 '알린 것'이 아니라 '나갔을 수 있는'
    w = world([HALF], f); watch(w, f); push(w, f, tg=lambda m: '실패'); watch(w, fq, 284.0); watch(w, f)
    z = push(w, f, mins=20)
    ok('절반' in z and '알린 것과' not in z and '나갔을 수 있는' in z, f'실패한 것을 알렸다고 하지 않음 {z}')
    # 2 마감 직후 지표
    gj = copy.deepcopy(gi); gj['t'] = at('2026-12-24T06:10'); gj['bars']['BBB'].append(('2026-12-23', 280.0, None)); gj['est']['at'] = '2026-12-23'
    r = CC.one({'type': 'ind', 'series': 'a50', 'op': '<', 'value': 40}, IH, gj)
    ok(r['ok'] is None and any(z in r['now'] for z in CC.LATE), f'마감 직후 전날 지표로 정하지 않고 기다림 {r}')
    # 3 연속으로 세는 첫날의 급변 / 하루만 튄 1년 고점
    J = lambda *c: {**copy.deepcopy(f), 'bars': {'BBB': [(d, v, None) for d, v in zip(dates(len(c), '2026-12-22'), c)]}}
    c2 = {'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 90, 'days': 2}
    ok(CC.one(c2, HALF, J(100.0, 100.0, 69.0, 88.0))['ok'] is None, '첫날만 튄 값이면 이틀 연속이 아니라 모름')
    ok(CC.one(c2, HALF, J(100.0, 100.0, 69.0, 70.0))['ok'] is True and CC.one(c2, HALF, J(100.0, 100.0, 89.0, 88.0))['ok'] is True, '이어지는 급락은 진짜')
    ok(CC.one({**c2, 'days': 1}, HALF, J(100.0, 100.0, 69.0))['ok'] is None and CC.one({**c2, 'days': 1}, HALF, J(100.0, 69.0, 88.0, 87.0))['ok'] is True, '하루만 세면 그날만')
    hh = {'type': 'from_high', 'ticker': 'BBB', 'pct': 20}
    ok(CC.one(hh, HALF, J(*[100.0] * 100, 150.0, *[100.0] * 160))['ok'] is None and CC.one(hh, HALF, J(*[100.0] * 100, 150.0, 149.0, *[110.0] * 160))['ok'] is True, '하루만 튄 1년 고점은 모름')
    # 4 풀림 기록은 계좌가 바뀌면 새로
    ok(CC.rel_sig(HALF) != CC.rel_sig({**HALF, 'account': 'acc2'}) and CC.rel_sig(HALF) == CC.rel_sig({**HALF, 'action': 'x'}), '풀림 기록 지문에 계좌')
    # 5 오류 난 장은 되돌린 옛 발동으로 나가지 않음
    import judge_lint as JL_
    w = world([HALF], f); watch(w, f)
    p_ = os.path.join(w[0], 'wealth', 'triggers.json'); j_ = json.load(open(p_)); j_['triggers'][0].update(say={'hit': 5, 'past': ['x']}, past_pct=1); json.dump(j_, open(p_, 'w'))
    watch(w, f, 270.0)
    y = TW.load_triggers(w[0])[1][0]
    ok(y.get('broken') and '절반' not in push(w, f, mins=3), f'이번 회차에 오류 난 장의 옛 글은 안 나감 {y.get("state")}')
    ok(JL_.bad_conds([{**HALF, 'state': '발동', 'say': {'past': ['x']}}]) and JL_.bad_conds([{**HALF, 'say': '글'}]) and not JL_.bad_conds([PS, HALF]), '단계 말이 글이 아니면 막음')
    j_['triggers'][0].update(say={}); json.dump(j_, open(p_, 'w')); watch(w, f)
    ok(not TW.load_triggers(w[0])[1][0].get('broken'), '고치면 풀림')
    w = world([{**HALF, 'repeated': '글'}, {**HALF, 'id': 'o2', 'target': 'BBB'}], f); watch(w, f)
    ok('절반' in push(w, f), '다시 알림 칸이 틀린 모양이어도 발송이 안 멈춤')
    # 6 5분 뒤 재발송까지 나간 다음 장부 올리기 실패
    w = world([HALF], f); watch(w, f); push(w, f); raw = open(sp_(w)).read()
    ok('절반' in push(w, f, mins=6), '5분 뒤 한 번 더')
    open(sp_(w), 'w').write(raw)
    ok('절반' not in push(w, f, mins=12), '장부가 되돌아가도 세 번째는 안 나감')
    # 7 울린 직후 서버가 나흘 멈춤
    w = world([HALF], f); B.write(sp_(w), {'sent': {}}); watch(w, f); id0 = TW.load_triggers(w[0])[1][0]['fire_id']
    h4 = copy.deepcopy(f); h4['t'] = at('2026-12-29T07:00'); h4['est']['at'] = '2026-12-28'; h4['stance']['valid_until'] = '2027-01-09'
    for d in ('2026-12-23', '2026-12-24', '2026-12-28'):
        h4['bars']['BBB'].append((d, 279.0, None)); h4['bars']['^GSPC'].append((d, 7250.0, None))
    for k in ('dgs10', 'hy'):
        h4['ind'][k] = ('2026-12-24', h4['ind'][k][1])
    watch(w, h4); watch(w, h4)
    ok(TW.load_triggers(w[0])[1][0].get('fire_id') not in (None, id0) and '절반' in push(w, h4, mins=1), f"나흘 멈췄다 돌아와도 새로 울림 {TW.load_triggers(w[0])[1][0].get('checks')}")
    # ───── 아스트라 10차 ─────
    # 1 다른 느린 계좌에 방금 넣은 매매 — 가족 비중이 달라지니 띠를 보는 사자는 기다림
    w = world([HALF], f); W_ = lambda **k: {'a': {'x': {**HALF, 'account': 'a2', 'axis': 'semi', 'side': 'buy', 'axis_dir': 1, **k}}}
    book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'a3', 'at': '2026-12-23T07:00:00+09:00'})
    ok(PU.entering(w[0], w[1], W_()) and not PU.entering(w[0], w[1], W_(side='sell', axis_dir=-1)) and not PU.entering(w[0], w[1], W_(account='a1')), '느린 계좌의 반영 전 입력은 같은 가족 사자만 쉬게')
    os.remove(book._paths(w[1])['ops']); book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'a1', 'at': '2026-12-23T07:00:00+09:00'})
    ok(not PU.entering(w[0], w[1], W_()), '가족 셈에 안 드는 빠른 계좌는 상관없음')
    # 2 국내 종목 표기
    ok({TW.AX.tick(z) for z in ('390390.KS', 'KRX:390390', '390390', '390390.ks')} == {'390390'} and TW.AX.tick('0271B0.KS') == '0271B0' and TW.AX.tick('BRK.B') == 'BRK.B' and TW.AX.tick('^KS11') == '^KS11', '390390.KS도 같은 종목')
    # 3 이익 추정 %의 방향
    ev_ = lambda a_, op_, v_: any('추정' in b for b in CC.lint({**HALF, 'action': f'BBB 줄이자 이틀 연속 + {a_}', 'verify': [HALF['verify'][0], {'type': 'eps', 'ticker': 'BBB', 'days': 30, 'op': op_, 'value': v_}]}))
    for a_, op_, v_ in (('EPS +5% 이상', '>=', 5), ('EPS 5% 초과', '>', 5), ('EPS 변화율이 5%를 초과', '>', 5), ('EPS -5% 이하', '<=', -5), ('추정 하향 5% 이상', '<=', -5), ('추정 상향 5% 이상', '>=', 5), ('EPS -5% 이상', '>=', -5), ('하향 -5% 이하', '<=', -5), ('EPS +5%', '>=', 5)):
        ok(not ev_(a_, op_, v_) and ev_(a_, '<=' if op_[0] == '>' else '>=', v_) and ev_(a_, op_, -v_), f'{a_}: 맞으면 통과, 부등호나 부호가 반대면 막음')
    ok(ev_('EPS 5% 이상', '>', 5) and ev_('EPS -5% 초과', '>=', -5) and ev_('하향 5% 초과', '<=', -5) and not ev_('EPS +5%', '>', 5), '초과·이상까지 견줌')
    ok(ev_('EPS 5% 바뀜', '>=', 5) and ev_('상향 5% 이하', '>=', 5) and ev_('하향 +5%', '<=', -5), '방향을 못 읽으면 막음')
    ok(all(ev_(f'EPS 변화율이 5%{z}', o, 5) for z in ('를 넘지도 못', '를 넘지를 못', '를 넘진 않으', '보다 크지도 않으', '를 넘지 못', ' 이상이 아니', '를 못 넘', ' 이상 오르지 않') for o in ('>', '<=', '>=')), '부정은 읽지 않고 막음')
    # 4 어느 계좌인지 모르는 깨진 입력은 다른 계좌의 변경으로 안 풀림
    w = world([HALF], f); bp_ = book._paths(w[1])['ops'] + '.bad'
    for o in ({'raw': '{깨짐', 'failed_at': '2026-12-23T07:00:00+09:00'}, {'op': 'import', 'failed_at': '2026-12-23T07:00:00+09:00'}):
        book._append(bp_, o); book._append(os.path.join(w[0], 'wealth', 'db', 'changes.jsonl'), {'account': 'acc9', 'ts': '2026-12-23T08:00:00'})
        ok('*' in book.pending_accounts(w[0], w[1]), '지울 때까지 반영 전')
        os.remove(bp_); ok(not book.pending_accounts(w[0], w[1]), '지우면 풀림')
    # 5 딱 30%는 급변이 아님, 사람이 확인한 날은 통과
    ok(CC.one(hh, HALF, J(*[100.0] * 100, 130.0, *[100.0] * 160))['ok'] is True, '상한가 고점은 진짜')
    jk = {**J(*[100.0] * 100, 150.0, *[100.0] * 160)}; d_ = next(z[0] for z in jk['bars']['BBB'] if z[1] == 150.0)
    ok(CC.one(hh, HALF, {**jk, 'jump_ok': {'BBB': {d_: 150.0}}})['ok'] is True and all(CC.one(hh, HALF, {**jk, 'jump_ok': z})['ok'] is None for z in ({'BBB': [d_]}, {'BBB': {d_: 140.0}}, {'BBB': d_}, ['BBB'], None)), '진짜라고 적은 날만 통과, 모양이 틀리면 모름')
    # 묶음 두 장 가운데 한 장만 되돌아옴 — 남은 장은 혼자 나가고, 되돌아온 장은 쉼
    gg = copy.deepcopy(f); gg['bars']['AAA'] = [(d, 100.0, None) for d in dates(60, '2026-12-20')] + [('2026-12-21', 80.0, None), ('2026-12-22', 80.0, None)]
    A_ = {**HALF, 'axis': 'semi', 'axis_dir': -1}
    B_ = {**A_, 'id': 't20261222-g2', 'target': 'AAA', 'action': 'acc1 AAA 줄이자', 'cond': {'type': 'price_below', 'value': 90}, 'verify': [{'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 90}]}
    q_ = lambda b, a: {'px': {'BBB': b, 'AAA': a}, 'bars': {}, 'ind': {}, 'eps': {}}
    go = lambda w, **k: TW.run(w[0], w[2], w[1], t=gg['t'], q=q_(**k), F=gg)
    for ts in ([A_, B_], [B_, A_]):
        w = world(ts, gg); go(w, b=280.0, a=80.0)
        ok(all(y.get('fire_group') for y in TW.load_triggers(w[0])[1]), '두 장이 묶임')
        go(w, b=280.0, a=95.0); go(w, b=280.0, a=95.0); go(w, b=280.0, a=95.0)
        z = push(w, gg)
        ok('BBB 절반 줄이자' in z and 'AAA 줄이자' not in z and z.count('자산관리사 (1건)') == 1, f'남은 장만 나감 {z}')
        go(w, b=280.0, a=80.0); go(w, b=280.0, a=80.0)
        z = push(w, gg, mins=20)
        ok('AAA 줄이자' in z, f'되돌아왔던 장도 다시 닿으면 나감 {z}')
    # 두 장이 1분 차이로 차례로 되돌아옴 — 둘 다 쉼
    for ts, first in (([A_, B_], 'A'), ([A_, B_], 'B'), ([B_, A_], 'A'), ([B_, A_], 'B')):
        w = world(ts, gg); go(w, b=280.0, a=80.0)
        go(w, b=300.0 if first == 'B' else 280.0, a=95.0 if first == 'A' else 80.0)
        for _ in range(3):
            go(w, b=300.0, a=95.0)
        z = push(w, gg)
        ok('줄이자' not in z, f'차례로 되돌아와도 새로 안 울림 {first} {z}')
        go(w, b=280.0, a=95.0); go(w, b=280.0, a=95.0)
        ok('BBB 절반 줄이자' in push(w, gg, mins=20), '다시 닿은 장은 나감')
    # 다 맞아도 판단이 다시 봐야 하는 장 — 지킬 수 없는 '다시 알려 드립니다' 대신 판단 쪽 일감
    for bad_ in ({'cond': {'type': 'manual', 'text': '글'}}, {'made': None}, {'stance_gate': None}):
        w = world([{**HALF, 'id': 'x1', **bad_}], f); watch(w, f)
        z = push(w, f); y = TW.load_triggers(w[0])[1][0]
        ok(not z and y.get('stuck') and any('다시판단' in p for p in os.listdir(os.path.join(w[2], 'core', 'b', 'inbox'))), f'휴대폰 대신 일감 {bad_} {z} {y.get("checks")}')
        ok('BBB' not in ''.join(open(os.path.join(w[2], 'core', 'b', 'inbox', p)).read() for p in os.listdir(os.path.join(w[2], 'core', 'b', 'inbox'))), '공개 일감엔 종목 없음')
    w = world([HALF], f); watch(w, f)
    ok('stuck' not in TW.load_triggers(w[0])[1][0], '멀쩡한 장은 아님')
    # '쉬자'로 울린 장도 되돌아온 동안엔 30시간 재발동 안 함
    w = world([PS], fp); watch(w, fp, 281.0); push(w, fp, tg=lambda m: '실패'); id0 = TW.load_triggers(w[0])[1][0]['fire_id']
    h1 = copy.deepcopy(fp); h1['t'] += dt.timedelta(hours=31); h1['bars']['BBB'].append(('2026-12-23', 279.0, None)); h1['bars']['^GSPC'].append(('2026-12-23', 7250.0, None)); h1['est']['at'] = '2026-12-23'
    watch(w, h1, 300.0); watch(w, h1, 300.0)
    ok(TW.load_triggers(w[0])[1][0].get('fire_id') == id0, '쉬자도 되돌아온 동안엔 새로 안 울림')
    # 6 오래 못 나갔어도 되돌아온 동안은 새로 울리지 않음
    w = world([HALF], f); watch(w, f); push(w, f, tg=lambda m: '실패')
    h1 = copy.deepcopy(f); h1['t'] += dt.timedelta(hours=31); h1['bars']['BBB'].append(('2026-12-23', 279.0, None)); h1['bars']['^GSPC'].append(('2026-12-23', 7250.0, None)); h1['est']['at'] = '2026-12-23'
    watch(w, h1, 300.0); watch(w, h1, 300.0)
    ok('절반' not in push(w, h1, mins=1) and TW.load_triggers(w[0])[1][0]['stage'] == 'back', '되돌아온 동안은 쉼')
    watch(w, h1, 280.0); watch(w, h1, 280.0)
    ok('절반' in push(w, h1, mins=2), '다시 닿으면 새로 울림')
    # 모양이 틀린 한 장이 다른 장을 멈추지 않음
    for bad_ in ({'release_verify': ['글']}, {'release_verify': '글'}, {'release_verify': {'type': 'close'}}, {'release_verify': [{'type': 'any', 'of': '글'}]}, {'stance_gate': 5}, {'fire_n': '글'}):
        w = world([{**HALF, 'id': 'bad', **bad_}, HALF], f); watch(w, f)
        ok(next(y for y in TW.load_triggers(w[0])[1] if y['id'] == HALF['id'])['state'] == '발동' and '절반' in push(w, f), f'틀린 모양 {bad_}')
    # 30시간 넘게 못 나간 것은 새로 울림
    w = world([HALF], f); watch(w, f); push(w, f, tg=lambda m: '실패')
    h1 = copy.deepcopy(f); h1['t'] += dt.timedelta(hours=31); h1['bars']['BBB'].append(('2026-12-23', 279.0, None)); h1['bars']['^GSPC'].append(('2026-12-23', 7250.0, None)); h1['est']['at'] = '2026-12-23'
    watch(w, h1); watch(w, h1)
    ok('절반' in push(w, h1, mins=1), f"오래 못 나갔으면 새로 울려 나감 {TW.load_triggers(w[0])[1][0].get('checks')}")
    # 조건이 보는 다른 계좌 / 못 넣고 빠진 입력 / 보낸 기록을 한 번 못 읽음
    w = world([{**HALF, 'release_verify': [{'type': 'held', 'ticker': 'ZZZ', 'account': 'acc2'}]}], f); w_ = {'x': TW.load_triggers(w[0])[1][0]}
    book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'acc2', 'at': '2026-12-23T07:00:00+09:00'})
    ok(PU.entering(w[0], w[1], {'a': w_}), '조건에 적힌 계좌의 입력도 봄')
    os.remove(book._paths(w[1])['ops'])
    ok(not PU.entering(w[0], w[1], {'a': w_}), '없으면 통과')
    book._append(book._paths(w[1])['ops'] + '.bad', {'op': 'apply', 'account': 'acc1', 'failed_at': '2026-12-23T07:00:00+09:00'})
    ok(PU.entering(w[0], w[1], {'a': w_}), '못 넣은 입력도 반영 전')
    book._append(os.path.join(w[0], 'wealth', 'db', 'changes.jsonl'), {'account': 'acc1', 'ts': '2026-12-23T08:00:00'})
    ok(not PU.entering(w[0], w[1], {'a': w_}), '다시 넣으면 풀림')
    w = world([HALF], f); watch(w, f); push(w, f); g0['hold'] = {}
    watch(w, g0); push(w, g0, mins=2); raw = open(sp_(w)).read(); open(sp_(w), 'w').write('{깨짐')
    watch(w, f); open(sp_(w), 'w').write(raw); watch(w, f)
    ok('절반' in push(w, f, mins=20), '보낸 기록을 한 번 못 읽어도 다시 알림을 잃지 않음')
    # until이 지난 풀림 — 그 뒤 빠진 일봉은 상관없음
    ux = {'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 900, 'until': '2026-12-18'}
    gu = copy.deepcopy(f); gu['bars']['BBB'] = [z for z in gu['bars']['BBB'] if z[0] != '2026-12-22']
    ok(CC.one(ux, HALF, gu)['ok'] is False, '기한 지난 풀림은 빠진 일봉에 안 막힘')
    # 입력이 오래 걸리면 경보
    w = world([HALF], f); watch(w, f)
    book._append(book._paths(w[1])['ops'], {'op': 'apply', 'account': 'acc1', 'at': '2026-12-23T06:00:00+09:00'})
    ok(push(w, f) == '' and os.path.exists(os.path.join(w[0], 'wealth', 'turn', 'alarm_push.json')), '입력이 30분 넘게 걸리면 쉬면서 경보')
    w = world([PS], f4); watch(w, f4, 284.0); watch(w, f4, 270.0)
    y = TW.load_triggers(w[0])[1][0]
    ok(y['state'] == '대기' and '절반' not in push(w, f4), '나가기도 전에 지나쳤으면 옛 글을 거둠')
    watch(w, f4, 270.0)
    ok('이번엔 쉬고' in push(w, f4, mins=11) , '다음 회차에 지금 말로 나감')
    # B2·B3·C1 파일이 깨짐
    w = world([HALF], f)
    watch(w, f); push(w, f)
    os.remove(os.path.join(w[0], 'wealth', 'turn', 'push_state.json'))
    ok(push(w, f, mins=60 * 25) == '' and B.sent_log(w[0], f['t'] + dt.timedelta(hours=25)) is None, '보낸 기록이 사라지면 다시 보내지 않음')
    w = world([HALF], f)
    open(os.path.join(w[1], 'wealth', 'push', 'ack.json'), 'w').write('[깨짐')
    watch(w, f)
    ok(push(w, f) == '' and any('봤음깨짐' in p for _, _, fs in os.walk(w[2]) for p in fs), '봤음을 못 읽으면 쉬고 경보')
    w = world([HALF], f)
    lt, seen_ = TW.read_triggers, []
    TW.read_triggers = lambda L: (seen_.append(1), lt(L) if len(seen_) == 1 else None)[1]
    try:
        watch(w, f)
    finally:
        TW.read_triggers = lt
    ok(len(TW.load_triggers(w[0])[1]) == 1 and any('트리거파일깨짐' in p for _, _, fs in os.walk(w[2]) for p in fs), '저장 직전에 못 읽으면 지우지 않고 경보')
    watch(w, f)
    ok(push(w, f).count('자산관리사 (1건)') == 1 and push(w, f, mins=1) == '', '그 뒤에도 한 번만 나감')
    open(os.path.join(w[0], tp), 'w').write('{깨짐')
    ok(TW.run(w[0], w[2], w[1], t=f['t'], q={}, F=f) == {'fired': [], 'repeat': []} and open(os.path.join(w[0], tp)).read() == '{깨짐', '처음부터 못 읽으면 쉼')
    # ───── 다섯 번째(12/22 아스트라) ─────
    # ③ 상장한 지 얼마 안 돼 시세 묶음에서 빠져도, 조건을 확인한 종가로 지나침을 앎
    pastx = {**HALF, 'past_pct': 1, 'from_pct': 5, 'to_pct': 2.5, 'say': {'past': '이미 지나쳤으면 이번엔 쉬고 다음 판단'}}
    w = world([pastx], f)
    TW.run(w[0], w[2], w[1], t=f['t'], q={'px': {}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f)
    s1 = push(w, f)
    ok('쉬고 다음 판단' in s1 and '줄이자' not in s1 and '비중' not in s1 and '이미 지나침' in s1, f'지나침이면 첫 줄에도 줄이자가 없음 {s1[:200]}')
    ok(TW.fire_stage(pastx, {}, {'bars': {}}) is None and TW.fire_stage(HALF, {}, {'bars': {}})[0] == 'hit', '지나쳤는지 못 재고 따로 적은 말이 있으면 모름')
    # ⑤ 보유 파일은 한 번만 읽음
    w = world([HALF], f)
    json.dump({'accounts': {'acc1': {'rows': [{'ticker': 'BBB', 'qty': 10}]}}}, open(os.path.join(w[0], 'wealth', 'db', 'holdings.json'), 'w'))
    ld, cnt = B.load, []

    def once(p, d=None):
        if p.endswith('holdings.json'):
            cnt.append(1)
            return d if len(cnt) == 1 else ld(p, d)
        return ld(p, d)
    B.load = once
    try:
        h_ = CC.facts(w[2], w[0], [], f['t'])['hold']
    finally:
        B.load = ld
    ok(len(cnt) == 1 and 'acc1' not in h_, '첫 읽기가 실패하면 빈 계좌가 아니라 모름')
    # ① ④ 린트
    r_ = lambda i: {'type': 'released', 'series': f'fred:{i}', 'period': '2026-11-01', 'due': '2026-12-23T22:30'}
    ok(any('또는' in b for b in CC.lint({**HALF, 'release_verify': [{'type': 'all', 'of': [{'type': 'any', 'of': [r_('A'), r_('B')]}, rv[0]]}]})) and not CC.lint({**HALF, 'release_verify': [{'type': 'all', 'of': [r_('A'), rv[0]]}, {'type': 'all', 'of': [r_('B'), rv[0]]}]}), '풀림 안의 발표 또는은 막음')
    ok(CC.lint({**two_, 'action': '줄이자', 'label': 'AAA와 BBB 모두 이틀 연속 285 아래', 'verify': rv[:1]}), '두 종목 모두 이틀인데 한 종목만 재면 막음')
    ok(CC.lint({**HALF, 'action': 'BBB 줄이자 이틀 연속, 상향<하향', 'verify': [rv[0], {**rv[1], 'want': 'up'}]}) and CC.lint({**HALF, 'action': 'BBB 줄이자, 상향과 하향을 봄', 'verify': rv}), '방향 표기가 달라도 잡고, 못 읽으면 막음')
    # 풀림은 사는 조건이 기다리는 발표와 무관하게 판단 뒤 종가로
    g = F('2026-12-24T07:00', rel={'fred:PCEPILFE': {'2026-11-01': at('2026-12-23T22:40')}})
    g['bars']['AAA'] += [('2026-12-22', 470.0, None), ('2026-12-23', 471.0, None)]
    row = [r for r in CC.verify({**FIRST, 'made': '2026-12-21T10:00+09:00', 'release_verify': [{'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 474, 'days': 2}]}, g, [])['rows'] if r.get('release')]
    ok(row and row[0]['ok'] is False, '발표 앞뒤로 걸친 이틀도 풀림으로 셈')
    # ⑨ 안내 실패 → 할 일 나감 → 계좌 반영 → 옛 안내는 거둠
    w = world([HALF], h, subs=1)
    PU.send_one, PU.vapid = lambda *a, **k: 201, lambda d: (None, None)
    try:
        watch(w, h); push(w, h, tg=lambda m: '실패')
        f3 = copy.deepcopy(f); f3['t'] = at('2026-12-23T07:02')
        watch(w, f3); push(w, f3)
        f4 = copy.deepcopy(f); f4['hold']['acc1']['BBB']['qty'] = 5.0
        ok('사고팔지' not in push(w, f4, mins=6), '이미 하신 뒤 옛 안내가 다시 안 감')
    finally:
        PU.send_one, PU.vapid = so, vp
    # ⑩ 금리 지수는 한 시간 먼저 끝남
    g = F('2026-12-23T06:30'); g['bars']['^TNX'] = [('2026-12-21', 5.0, None), ('2026-12-22', 5.2, None)]; g['bars']['BBB'].append(('2026-12-22', 280.0, None))
    x = {**HALF, 'made': '2026-12-23T05:30+09:00'}
    ok(CC.one({'type': 'close', 'ticker': '^TNX', 'op': '>', 'value': 5.1}, x, g)['ok'] is None and CC.one({'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}, x, g)['ok'] is True, '판단 전에 끝난 금리 종가는 안 셈')
    # C2 중간 날이 빠짐
    w = world([HALF], f)
    gap = copy.deepcopy(f); gap['bars']['BBB'] = [z for z in gap['bars']['BBB'] if z[0] != '2026-12-21']
    watch(w, gap)
    gap['t'] = at('2026-12-23T15:00')
    watch(w, gap)
    ok(any('트리거자료빔' in p for _, _, fs in os.walk(w[2]) for p in fs), '중간 날이 빠져도 경보')
    # C3 마지막 종가 뒤에 새로 건 트리거 — 첫 종가를 기다리는 것은 자료 빔이 아님
    w = world([{**HALF, 'made': gap['t'].isoformat(timespec='minutes')}], f)
    now3 = copy.deepcopy(f); now3['t'] = gap['t']
    s = CC.verify({**HALF, 'made': gap['t'].isoformat(timespec='minutes')}, now3)
    watch(w, now3)
    ok(any(CC.FIRST_WAIT in str(r['now']) for r in s['rows']) and not any('트리거자료빔' in p for _, _, fs in os.walk(w[2]) for p in fs), f'첫 종가를 기다리는 중에는 자료 빔이라 하지 않음 {[(r["text"], r["now"]) for r in s["rows"]]}')


def main():
    TW.stale_accounts = lambda L: STALE
    STALE = set()
    # ── 1. 실제 오발동 다섯 번 되돌려 보기
    for name, x, f, live in (
            ('12/22 06:04 옛 종가', HALF, F('2026-12-22T06:04', '2026-12-18'), 282.49),
            ('12/22 02:49 발표 전·장중', FIRST, F('2026-12-22T02:49', '2026-12-18', hold=('BBB', 'ETF')), 505.0),
            ('12/21 18:42 사흘 먼저', SECOND, F('2026-12-21T18:42', '2026-12-18'), 512.84),
            ('12/18 05:18 첫날·장중', TWO, F('2026-12-18T05:18', '2026-12-16'), 699.0),
            ('12/22 00:34 장중 저점', STOP, F('2026-12-22T00:34', '2026-12-18'), 136.863)):
        y, s, *_ = play(x, f, live)
        ok(y['state'] != '발동' and quiet(s), f'{name}: 매수·매도 문구가 나가지 않음 ({y["state"]})')
        print(f'  되돌려 봄 {name}: {y["state"]} · 휴대폰 {"중립 문구 1통" if s else "없음"}')
    y, s, L, tmp = play(HALF, F('2026-12-22T06:04', '2026-12-18'), 282.49)
    ok(y['state'] == AG.NEED and '아직 사고팔지 마세요' in s and '종가' in s, '모를 때는 조용히 버리지 않고 확인 필요로')
    y, s, L, tmp = play(HALF, F('2026-12-22T06:30'), L=L, tmp=tmp)
    ok(y['state'] == '대기' and not s, '12/21 종가(289.84)가 들어오면 스스로 대기로 되돌아감')
    y, s, *_ = play(TWO, F('2026-12-18T07:00', '2026-12-17'))
    ok(y['state'] == '대기', '이틀 확인: 12/17 하루로는 안 울림')
    # ── 2. 진짜 신호는 제대로 울림
    y, s, *_ = play(TWO, F('2026-12-19T07:00', '2026-12-18', stance={**STANCE, 'day': '2026-12-18'}))
    ok(y['state'] == '발동' and '사자' in s and '확인한 것' in s and '12/18' in s, '이틀째 종가가 확정되면 울림(확인한 날짜까지)')
    g = F('2026-12-22T06:30')
    g['bars']['BBB'][-1] = ('2026-12-21', 281.0, None)
    y, s, L, tmp = play(HALF, g)
    ok(y['state'] == '발동' and '줄이자' in s, '진짜 손절 신호는 울림')
    A = B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
    lv = PU.live_of(L, tmp, g['t'], g)
    ok(not any(AG.passed({**A[0], k: str(A[0].get(k)).replace('줄이자', '사자') + ' '}, g['t'], lv) for k in ('title', 'push', 'tg', 'do')), '줄을 적은 뒤 글이 한 칸이라도 바뀌면 보내지 않음')
    ok(AG.passed(A[0], g['t'], lv) and not AG.passed(A[0], g['t'] + dt.timedelta(hours=37), lv), '적은 지 36시간 넘은 매매 문구는 보내지 않음')
    fake = {'kind': 'trigger', 'at': B.stamp(g['t']), 'id': 'x', 'trigger': HALF['id'], 'push': '줄이자', 'nothing': True, 'verified': {'at': B.stamp(g['t']), 'rows': [{'ok': True}]}}
    ok(not AG.passed(A[0], g['t']) and not AG.passed(fake, g['t'], lv) and quiet(AG.guard(fake, g['t'], lv)['tg']), '확인 기록이 비었거나 하나라도 모름이면 막힘')
    # 이미 했으면(계좌가 바뀜) 같은 말을 되풀이하지 않음
    g2 = F('2026-12-22T09:30'); g2['bars']['BBB'][-1] = ('2026-12-21', 281.0, None); g2['hold']['acc1']['BBB']['qty'] = 5.0
    y2, s2, *_ = play(HALF, g2, L=L, tmp=tmp)
    print(y2) if y2['state'] != '해제' else None
    ok(y2['state'] == '해제' and not s2, '알린 뒤 계좌가 바뀌면 닫음(두 번 덜기 막음)')
    # 울린 뒤 조건이 풀림
    y, s, L, tmp = play(HALF, g)
    g3 = F('2026-12-23T07:00'); g3['bars']['BBB'] += [('2026-12-22', 290.0, None)]; g3['bars']['^GSPC'] += [('2026-12-22', 7250.0, None)]
    y, s, *_ = play(HALF, g3, L=L, tmp=tmp)
    ok(y['state'] == '대기' and '아직 안 하셨으면 하지 마세요' in s and '줄이자' not in s, '조건이 풀리면 하지 말라고 알림')
    # 첫 몫: 12/23·12/24 종가 뒤에만
    def pce(t, extra, **k):
        h = F(t, hold=('BBB', 'ETF'), **k)
        for d, c in extra:
            h['bars']['AAA'].append((d, c, None)); h['bars']['^GSPC'].append((d, 7250.0, None))
        h['est']['at'] = '2026-12-23'; h['ind']['dgs10'] = ('2026-12-23', 4.9); h['ind']['hy'] = ('2026-12-23', 3.2); h['rel'] = {'fred:PCEPILFE': {'2026-10-01': at('2026-11-25T22:40'), '2026-11-01': at('2026-12-23T22:40')}}
        return h
    ex = [('2026-12-22', 520.0), ('2026-12-23', 525.0)]
    ok(play(FIRST, pce('2026-12-24T07:00', ex))[0]['state'] == '대기', '발표 뒤 하루로는 안 울림')
    ex2 = ex + [('2026-12-24', 530.0)]
    ok(play(FIRST, pce('2026-12-25T07:00', ex2))[0]['state'] == '발동', '발표 뒤 이틀 + 추정 + 대세가 맞으면 울림')
    # ── 3. 하나라도 어긋나거나 모르면 안 울림
    def st(x=FIRST, t='2026-12-25T07:00', e=ex2, fix=None, trs=()):
        h = pce(t, e)
        y = copy.deepcopy(x)
        if fix:
            fix(h, y)
        return CC.verify(y, h, list(trs) + [y], STALE)['ok']
    ok(st() is True, '기준: 모두 맞음')
    cases = [('추정 하향 우세', lambda h, y: h['est']['data']['AAA']['eps_revisions'].update({'+1y': {'upLast30days': 3, 'downLast30days': 9}}), False),
             ('추정 자료 오래됨', lambda h, y: h['est'].update(at='2026-12-15'), None),
             ('추정 못 받은 종목', lambda h, y: h['est'].update(fail=['AAA']), None),
             ('대세 기간 지남', lambda h, y: h['stance'].update(valid_until='2026-12-24'), None),
             ('대세가 수비로', lambda h, y: h['stance'].update(direction='수비'), False),
             ('대세 자료 없음', lambda h, y: h.update(stance=None), None),
             ('금리 무효선 닿음', lambda h, y: h['ind'].update(dgs10=('2026-12-23', 5.2)), None),
             ('금리 자료 없음', lambda h, y: h['ind'].pop('dgs10'), None),
             ('지수 무효선 닿음', lambda h, y: h['bars']['^GSPC'].__setitem__(-1, ('2026-12-24', 7000.0, None)), None),
             ('이미 갖고 있음', lambda h, y: h['hold']['acc1'].update(AAA={'qty': 1, 'cur': 'USD'}), False),
             ('기한 지남', lambda h, y: y.update(until='2026-12-23'), False),
             ('기한 날짜가 틀림', lambda h, y: y.update(until='2026-11-31'), None),
             ('종가 하루 빠짐', lambda h, y: h['bars']['AAA'].pop(-2), None),
             ('하루 40% 뜀(자료 의심)', lambda h, y: h['bars']['AAA'].__setitem__(-1, ('2026-12-24', 800.0, None)), None),
             ('모르는 조건 모양', lambda h, y: y['verify'].append({'type': '몰라'}), None),
             ('사람이 볼 약속', lambda h, y: y['verify'].append({'type': 'human', 'text': '공시'}), None),
             ('verify 비움', lambda h, y: y.update(verify=[]), None),
             ('0일 연속', lambda h, y: y['verify'][0].update(days=0), None),
             ('판단 날짜 모름', lambda h, y: y.update(id='x'), None),
             ('앞날 판단', lambda h, y: y.update(made='2026-12-28T09:00+09:00'), None),
             ('발표가 밀림', lambda h, y: h.update(rel={'fred:PCEPILFE': {'2026-10-01': at('2026-11-25T22:40')}}), False),
             ('다음 달 값만 있음', lambda h, y: h.update(rel={'fred:PCEPILFE': {'2026-12-01': at('2026-12-23T22:40')}}), False),
             ('발표가 12/24 밤으로 밀림 — 그 뒤 종가는 하루뿐', lambda h, y: h.update(rel={'fred:PCEPILFE': {'2026-11-01': at('2026-12-24T22:30')}}), False),
             ('발표 자료 없음', lambda h, y: h.update(rel={}), None),
             ('화면용 선이 확인 조건과 다름', lambda h, y: y.update(cond={'type': 'price_below', 'value': 100}), False),
             ('화면용 선을 못 잼', lambda h, y: y.update(cond={'type': 'manual'}), None),
             ('풀림 조건에 닿음', lambda h, y: y.update(release={'type': 'price_above', 'value': 500}), False),
             ('풀림 조건 안 닿음', lambda h, y: y.update(release={'type': 'price_below', 'value': 474}), True),
             ('풀림 조건을 못 잼', lambda h, y: y.update(release={'type': 'manual', 'text': '실적'}), None),
             ('글에 사흘인데 이틀만 잼', lambda h, y: y.update(action='3일 연속 50일선 위 EPS'), None),
             ('판단이 마지막 종가보다 늦음', lambda h, y: y.update(made='2026-12-25T04:00+09:00'), None),
             ('하루만 보는데 글엔 이틀(또는 안에 사람 확인)', lambda h, y: (y['verify'][0].update(days=1), y['verify'].append({'type': 'any', 'of': [{'type': 'human', 'text': 'x'}, {'type': 'held', 'ticker': 'ETF'}]})), None),
             ('현금이 든 계좌의 비중', lambda h, y: (h['cash'].update(acc1=True), y['verify'].append({'type': 'weight', 'ticker': 'ETF', 'op': '>=', 'value': 1})), None),
             ('묶음 계좌', lambda h, y: y.update(account=None, accounts=['acc1', 'acc2']), None)]
    for name, fix, want in cases:
        ok(st(fix=fix) is want, f'{name} → {want}')
    ok(st(trs=[{'id': 't20261224-new', 'account': 'acc1', 'target': 'AAA'}]) is None, '더 새 판단이 있으면 멈춤')
    STALE.add('acc1')
    ok(st() is None, '계좌가 바뀐 뒤 새 판단 전이면 멈춤')
    STALE.clear()
    e = {'id': 't20261222-e', 'account': 'acc1', 'target': 'AAA', 'stance_gate': ALLG, 'verify': [{'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': '<=', 'value': 0}]}
    h = F('2026-12-22T07:00'); h['est']['data']['AAA']['eps_trend']['+1y'] = {'current': -0.39, '30daysAgo': -0.5}
    ok(CC.verify(e, h, [e])['ok'] is None, '적자 추정은 % 비교하지 않음')
    ok(CC.session('us', at('2026-12-22T06:04')) == (dt.date(2026, 12, 21), False) and CC.session('us', at('2026-12-25T03:30')) == (dt.date(2026, 12, 24), True), '마감 직후·반일장')
    # ── 3-2. 아스트라·네온이 짚은 길(12/22) — 같은 장부에서 이어 돌림
    def bbb(t, last, days=()):
        h = F(t)
        h['bars']['BBB'][-1] = ('2026-12-21', last, None)
        for d, c in days:
            h['bars']['BBB'].append((d, c, None)); h['bars']['^GSPC'].append((d, 7250.0, None))
        h['est']['at'] = t[:10]
        return h
    y, s, L, tmp = play(HALF, F('2026-12-22T06:04', '2026-12-18'), 281.0)
    ok(y['state'] == AG.NEED and quiet(s) and s, '확정 전: 확인 필요 한 통')
    y, s, *_ = play(HALF, bbb('2026-12-22T06:30', 281.0), L=L, tmp=tmp)
    ok(y['state'] == '발동' and '줄이자' in s, '같은 날 확정되면 진짜 알림이 버려지지 않고 나감')
    late = F('2026-12-23T06:04'); late['bars']['BBB'][-1] = ('2026-12-21', 281.0, None)
    y, s, *_ = play(HALF, late, L=L, tmp=tmp)
    ok(y['state'] == '발동' and not s, '다음 날 마감 직후: 새 종가를 기다릴 뿐 알림도 상태도 그대로')
    y, s, *_ = play(HALF, bbb('2026-12-23T06:30', 281.0, [('2026-12-22', 280.0)]), L=L, tmp=tmp)
    ok(y['state'] == '발동' and not s, '조건이 이어지면 새 알림을 다시 내지 않음')
    y, s, *_ = play(HALF, bbb('2026-12-23T09:30', 281.0, [('2026-12-22', 280.0)]), L=L, tmp=tmp)
    ok('다시 알림' in s, '안 보셨으면 다음 날 9시 뒤 한 번 다시 알림(앱 기기가 없으면 텔레그램으로)')
    gone = bbb('2026-12-23T10:00', 281.0, [('2026-12-22', 280.0)]); gone['est']['at'] = '2026-12-10'
    y, s, *_ = play(HALF, gone, L=L, tmp=tmp)
    ok(y['state'] == AG.NEED and quiet(s) and s, '알린 뒤 모르게 되면 하지 말라고 한 번')
    y, s, *_ = play(HALF, gone, L=L, tmp=tmp)
    ok(not s, '같은 말은 되풀이하지 않음')
    y, s, *_ = play(HALF, bbb('2026-12-24T07:00', 281.0, [('2026-12-22', 280.0), ('2026-12-23', 290.0)]), L=L, tmp=tmp)
    ok(y['state'] == '대기' and '하지 마세요' in s, '모름을 거쳐 풀려도 풀렸다고 알림')
    y, s, *_ = play(HALF, bbb('2026-12-26T07:00', 281.0, [('2026-12-22', 280.0), ('2026-12-23', 284.0), ('2026-12-24', 283.0)]), L=L, tmp=tmp)
    ok(y['state'] == '발동' and '줄이자' in s, '풀렸다가 다시 맞으면 새 알림')
    # 봤음 — 다음 날 다시 울리지 않음
    y, s, L, tmp = play(HALF, bbb('2026-12-22T06:30', 281.0))
    acks0, B.acks = B.acks, lambda data: {y['fire_id']}
    for t in ('2026-12-23T06:30', '2026-12-23T09:30'):
        y2, s, *_ = play(HALF, bbb(t, 281.0, [('2026-12-22', 280.0)]), L=L, tmp=tmp)
        ok(not s and y2['state'] == '발동' and not y2.get('repeated'), f'봤음을 누른 권고는 다시 안 나감({t[5:]})')
    B.acks = acks0
    # 관계없는 종목이 바뀌었거나 계좌 자료를 못 읽으면 닫지 않음
    y, s, L, tmp = play(HALF, bbb('2026-12-22T06:30', 281.0))
    h = bbb('2026-12-22T07:30', 281.0); h['hold']['acc1']['CCC']['qty'] = 3.0
    ok(play(HALF, h, L=L, tmp=tmp)[0]['state'] == '발동', '관계없는 종목 변경으로는 안 닫힘')
    h = bbb('2026-12-22T07:40', 281.0); h['hold'] = {}
    ok(play(HALF, h, L=L, tmp=tmp)[0]['state'] == AG.NEED, '계좌 자료를 못 읽으면 닫지 않고 확인 필요')
    sa, TW.stale_accounts = TW.stale_accounts, lambda L: None
    y, s, *_ = play(HALF, bbb('2026-12-22T06:30', 281.0))
    ok(y['state'] == AG.NEED and quiet(s), '계좌 점검이 실패하면 막힘')
    TW.stale_accounts = sa
    # 알림 줄에 적힌 뒤 보내기 전에 조건이 풀림 / 발송 실패
    for down in (False, True):
        tmp = tempfile.mkdtemp(); L = os.path.join(tmp, 'L'); hub = os.path.join(tmp, 'H')
        os.makedirs(os.path.join(L, 'wealth', 'turn')); os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'))
        accounts(L)
        json.dump({'triggers': ['글 항목', copy.deepcopy(HALF)]}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
        g = bbb('2026-12-22T06:30', 281.0)
        q = {'px': {'BBB': 281.0}, 'bars': {}, 'ind': {}, 'eps': {}}
        r = TW.run(L, hub, tmp, t=g['t'], q=q, F=g)
        ok(len(r['fired']) == 1, '글 항목이 섞여도 나머지는 그대로 잼')
        now = g if down else bbb('2026-12-22T06:40', 290.0)
        out = []
        PU.send(L, tmp, tg=lambda m: out.append(m) or ('실패' if down else 'ok'), t=now['t'], hub=hub, live=PU.live_of(L, hub, now['t'], now))
        if down:
            ok(len(out) == 1, '한 번 보내 봄')
            out2 = []
            PU.send(L, tmp, tg=lambda m: out2.append(m) or 'ok', t=now['t'] + dt.timedelta(minutes=5), hub=hub, live=PU.live_of(L, hub, now['t'], now))
            ok(any('줄이자' in m for m in out2), '못 보낸 알림은 보냄으로 치지 않고 다시 보냄')
        else:
            ok(quiet('\n'.join(out)), '적힌 뒤 조건이 풀리면 매매 문구가 안 나감')
    # 기한 — 미국 12/23 종가는 한국 12/24 새벽에 굳음
    f = F('2026-12-24T07:00'); f['bars']['DDD'] += [('2026-12-22', 140.0, None), ('2026-12-23', 130.0, None)]; f['bars']['^GSPC'] += [('2026-12-22', 7250.0, None), ('2026-12-23', 7250.0, None)]
    ok(play(STOP, f)[0]['state'] == '발동', '기한 날 종가까지는 봄')
    f['t'] = at('2026-12-25T00:10')
    ok(play(STOP, f)[0]['state'] == '만료', '그 다음 날에는 닫음')
    # 1년 고점은 252거래일 전체로 · 선물·환율은 모름
    f = F('2026-12-22T07:00'); f['bars']['AAA'] = [(d, 300.0 if i else 900.0, None) for i, d in enumerate(dates(252, '2026-12-21'))]
    fh = {'type': 'from_high', 'ticker': 'AAA', 'pct': 20}
    ok(CC.one(fh, {}, f)['ok'] is True, '252일 전 고점까지 봄')
    f['bars']['AAA'].pop(0)
    ok(CC.one(fh, {}, f)['ok'] is None, '1년이 안 차면 모름')
    ok(all(CC.sym_market(k) == 'none' for k in ('GC=F', 'KRW=X', 'BTC-USD', 'DX-Y.NYB')) and CC.sym_market('^GSPC') == 'us', '선물·환율·코인은 종가를 못 잼')
    # ── 4. 글과 구조가 어긋나면 린트가 잡음
    ok(CC.lint(HALF) == [] and CC.lint(FIRST) == [], '맞는 것은 통과')
    ok(any('며칠' in b for b in CC.lint({**HALF, 'verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}, HALF['verify'][1]]})), '이틀 빠짐')
    ok(any('추정' in b for b in CC.lint({**HALF, 'verify': HALF['verify'][:1]})), '추정 빠짐')
    ok(CC.lint({k: v for k, v in HALF.items() if k != 'verify'}), 'verify 없음')
    second_review()
    third_review()
    fifth_neon()
    seventh_neon()
    est_twice()
    est_other()
    print(f'지난 알림 되돌려 보기 시험 {N}개 통과')


def fifth_neon():
    """12/22 네온 다섯 번째 — 되돌아온 값에 '지금 하라', 자리표 빈칸, 또는 발표의 거짓 풀림."""
    P = {**HALF, 'id': 't-p', 'past_pct': 1, 'say': {'past': '선({lv})보다 {d}% 지남({now}) — 이번엔 쉬고 다음 판단'}}

    def run2(x, live2, close1=281.0):
        f = F('2026-12-22T06:30'); f['bars']['BBB'][-1] = ('2026-12-21', close1, None)
        y, s1, L, tmp = play(x, f)
        ok(y['state'] == '발동' and s1, '첫 울림')
        g = F('2026-12-23T09:30'); g['bars']['BBB'][-1] = ('2026-12-21', close1, None)
        g['est']['at'] = '2026-12-23'
        g['bars']['BBB'].append(('2026-12-22', close1, None)); g['bars']['^GSPC'].append(('2026-12-22', 7250.0, None))
        y2, s2, *_ = play(x, g, live=live2, L=L, tmp=tmp)
        return y, s1, y2, s2, L
    y, s1, y2, s2, L = run2(P, 300.0)
    said = [json.loads(z) for z in open(os.path.join(L, 'wealth', 'alerts.jsonl'))][0]
    ok('선(285.00)보다 1.4% 지남(281.00) — 이번엔 쉬고' in said['push'] and said['do'] in said['tg'] and '선()' not in said['push'], f"앱·텔레그램 모두 숫자가 채워진 같은 말 {said['push']}")
    ok(y2['stage'] == 'past' and '줄이자' not in s2 and '쉬고' in s2, f'지나침으로 울린 것은 되돌아와도 하라고 안 함 {s2}')
    y, s1, y2, s2, _ = run2(P, 284.0)
    ok('줄이자' not in s2 and '쉬고' in s2, '작은 반등에도 그 말 그대로')
    y, s1, y2, s2, _ = run2(HALF, 300.0)
    ok('줄이자' in s1 and y2['stage'] == 'back' and not s2 and not y2.get('repeated'), '선 밖으로 되돌아온 동안엔 다시 알림을 쉼')
    y, s1, y2, s2, _ = run2(HALF, 281.0)
    ok('다시 알림' in s2 and '줄이자' in s2, '선 안이면 다시 알림은 그대로')
    ok('관망' not in TW.say_of({**HALF, 'say': {'hit': '{action} 말고 오늘은 관망'}}, {}, 'hit', 0.0), '닿았을 때는 늘 기본 말')
    # 주간 규칙 계좌에는 주문표와 다를 수 있다는 사실 한 줄
    for rule in (True, False):
        f = F('2026-12-22T06:30'); f['bars']['BBB'][-1] = ('2026-12-21', 281.0, None)
        tmp = tempfile.mkdtemp(); L = os.path.join(tmp, 'L'); os.makedirs(os.path.join(L, 'wealth', 'turn'))
        json.dump({'triggers': [copy.deepcopy(HALF)]}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w')); accounts(L)
        json.dump({'accounts': [{'id': 'acc1', 'rule': rule}]}, open(os.path.join(L, 'wealth', 'db', 'accounts.json'), 'w'))
        y, s, *_ = play(HALF, f, L=L, tmp=tmp)
        a = [json.loads(z) for z in open(os.path.join(L, 'wealth', 'alerts.jsonl'))][0]
        ok('줄이자' in s and (TW.RULE_NOTE in s) == rule and (TW.RULE_NOTE in a['push']) == rule and TW.RULE_NOTE not in a['do'], '주간 규칙 계좌에만 한 줄')
    # 또는(발표A, 발표B) — 먼저 온 것 기준
    r = lambda i: {'type': 'released', 'series': f'fred:{i}', 'period': 'x'}
    A, C = at('2026-12-21T22:40'), at('2026-12-24T22:40')
    x = {'made': '2026-12-18T10:00+09:00', 'target': 'AAA', 'verify': [{'type': 'any', 'of': [r('A'), r('C')]}, {'type': 'close', 'ticker': 'AAA', 'op': '>', 'value': 1, 'days': 2}]}
    g = bbb_at('2026-12-26T07:00', rel={'fred:A': {'x': A}, 'fred:C': {'x': C}, 'fred:D': {}})
    ok(CC.rel_ts(x['verify'], g) == [A], '둘째 발표가 와도 첫 발표가 기준')
    ok(CC.rel_ts([{'type': 'all', 'of': [r('A'), r('C')]}], g) == [A, C], '둘 다 필요하면 둘 다')
    ok(CC.rel_ts([{'type': 'any', 'of': [{'type': 'all', 'of': [r('A'), r('D')]}, r('C')]}], g) == [C], '덜 채워진 갈래의 발표는 안 침')
    mix = [{'type': 'all', 'of': [r('A'), HALF['verify'][0]]}, r('C')]
    ok(CC.rel_ts([{'type': 'any', 'of': mix}], g) == [C] and any('섞음' in b for b in CC.lint({**HALF, 'verify': [{'type': 'any', 'of': mix}, *HALF['verify']]})), '섞은 갈래는 늦은 쪽, 린트가 막음')
    ok(not any('섞음' in b for b in CC.lint({**HALF, 'verify': [{'type': 'any', 'of': [r('A'), r('C')]}, *HALF['verify']]})), '발표끼리의 또는은 통과')
    two = {**HALF, 'target': 'AAA·BBB', 'action': 'AAA에서 BBB로 줄이자 + 내년 EPS 하향>상향', 'label': '', 'verify': [HALF['verify'][0], {'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': '<=', 'value': -5}]}
    R_ = lambda k, w='down': {'type': 'rev', 'ticker': k, 'want': w}
    C_ = lambda k, d=2: {'type': 'close', 'ticker': k, 'op': '<', 'value': 285, 'days': d}
    T_ = lambda act, *v: CC.lint({**HALF, 'target': 'AAA·BBB', 'action': act, 'label': '', 'cond_role': 'screen', 'cond': {'type': 'manual'}, 'verify': list(v)})
    ok(any('종목이 안 적힘' in b for b in CC.lint(two)) and any('종목이 안 적힘' in b for b in T_('acc1 AAA·BBB 줄이자 — 이틀 연속 + 내년 EPS 30일 하향>상향', C_('AAA'), C_('BBB'), R_('BBB'))), '대상이 둘인데 종목 없이 추정만 적으면 막음')
    ok(not T_('acc1 AAA·BBB 줄이자 — 이틀 연속 + AAA·BBB 내년 EPS 하향>상향', C_('AAA'), C_('BBB'), R_('AAA'), R_('BBB')), '종목을 적고 다 재면 통과')
    for a in ('AAA, BBB 2일 연속 285 아래면 줄이자', 'AAA · BBB 2일 연속 285 아래면 줄이자', 'acc1 AAA, BBB 이틀 연속이면 줄이자', 'AAA와, BBB 이틀 연속이면 줄이자', 'AAA + BBB 이틀 연속이면 줄이자', 'AAA / BBB 이틀 연속이면 줄이자'):
        ok(T_(a, C_('AAA', 1), C_('BBB')) and T_(a, C_('BBB')) and not T_(a, C_('AAA'), C_('BBB')), f'띄어 쓴 두 종목도 둘 다 봄: {a}')
    ok(T_('AAA, BBB 하향>상향이면 줄이자', C_('AAA', 1), C_('BBB', 1), R_('BBB')) and not T_('AAA에서 옮기자, BBB 이틀 연속', C_('AAA', 1), C_('BBB')), '추정도 같고, 한 종목만 이틀이면 그 종목만')
    # 린트 빈틈 넷
    ok(T_('보유한 AAA, BBB 이틀 연속 285 아래면 줄이자', C_('BBB')) and not T_('보유한 AAA, BBB 이틀 연속 285 아래면 줄이자', C_('AAA'), C_('BBB')), '꾸민 말이 붙어도 두 종목 다')
    ok(T_('AAA, BBB 하향>상향이면 줄이자', C_('AAA', 1), {'type': 'any', 'of': [R_('AAA'), R_('BBB')]}), "두 종목 추정을 '또는'으로 못 때움")
    ok(T_('AAA, BBB 이틀 연속 285 아래면 줄이자', {'type': 'any', 'of': [C_('AAA'), C_('BBB')]}), "두 종목 이틀을 '또는'으로 못 때움")
    lab = lambda **k: CC.lint({**HALF, 'target': 'AAA·BBB', 'action': 'acc1 AAA 줄이자', 'cond_role': 'screen', 'cond': {'type': 'manual'}, 'verify': [C_('AAA', 1), R_('AAA')], **k})
    ok(any('종목이 안 적힘' in b for b in lab(label='내년 EPS 하향>상향')) and not lab(label='AAA 내년 EPS 하향>상향'), '표지의 추정은 표지에 적힌 종목으로')
    ok(T_('AAA 이익 추정 하향 -5% 이하면 줄이자', C_('AAA', 1), R_('AAA')) and not T_('AAA 이익 추정 하향 -5% 이하면 줄이자', C_('AAA', 1), two['verify'][1]), '추정에 %가 붙으면 eps로 재야 함')
    ok(T_('AAA 하향>상향 그리고 BBB 하향>상향이면 줄이자', C_('AAA', 1), {'type': 'any', 'of': [R_('AAA'), R_('BBB')]}) and not T_('AAA 하향>상향 그리고 BBB 하향>상향이면 줄이자', C_('AAA', 1), R_('AAA'), R_('BBB')), "따로 적은 두 종목 추정도 '또는'으로 못 때움")
    e_ = lambda op, v: {'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': op, 'value': v}
    ok(all(T_('AAA 이익 추정 하향 -5% 이하면 줄이자', C_('AAA', 1), e_(*z)) for z in (('<=', -1), ('>=', 5), ('>=', -5))) and not T_('AAA 이익 추정 상향 5% 이상이면 사자', C_('AAA', 1), e_('>=', 5)), '추정 %는 방향과 숫자까지 같아야')
    ok(T_('AAA EPS 상향 +5% 이상이면 사자', C_('AAA', 1), e_('<=', -5)) and not T_('AAA EPS 상향 +5% 이상이면 사자', C_('AAA', 1), e_('>=', 5)), "'+5%'도 숫자·방향을 봄")
    ok(not T_('AAA 하향>상향이면 50% 줄이자', C_('AAA', 1), R_('AAA')), '할 일의 크기 50%를 추정 변화로 읽지 않음')
    ok(any('한국과 미국' in b for b in CC.lint({**HALF, 'release_verify': [C_('005930'), C_('AAA')]})) and not CC.lint({**HALF, 'release_verify': [C_('CCC'), C_('AAA')]}), '두 나라 종가를 섞은 풀림은 막음')
    ok(any('섞음' in b for b in CC.lint({**HALF, 'verify': [{'type': 'any', 'of': [r('A'), HALF['verify'][0]]}, *HALF['verify']]})), '발표 또는 가격은 린트가 막음')
    # 보내는 순간 트리거 파일을 못 읽으면 아무 말도 안 하고 쉼
    f = F('2026-12-22T06:30'); f['bars']['BBB'][-1] = ('2026-12-21', 281.0, None)
    tmp = tempfile.mkdtemp(); L = os.path.join(tmp, 'L'); hub = os.path.join(tmp, 'H')
    os.makedirs(os.path.join(L, 'wealth', 'turn')); os.makedirs(os.path.join(hub, 'core', 'b', 'inbox')); accounts(L)
    tp = os.path.join(L, 'wealth', 'triggers.json'); json.dump({'triggers': [copy.deepcopy(HALF)]}, open(tp, 'w'))
    TW.run(L, hub, tmp, t=f['t'], q={'px': {'BBB': 281.0}, 'bars': {}, 'ind': {}, 'eps': {}}, F=f)
    good, out = open(tp).read(), []
    open(tp, 'w').write('{깨짐')
    PU.send(L, tmp, tg=lambda m: out.append(m) or 'ok', t=f['t'], hub=hub, live=PU.live_of(L, hub, f['t'], f))
    ok(not out and any('트리거파일깨짐' in z for _, _, fs in os.walk(hub) for z in fs), '못 읽으면 쉬고 경보')
    open(tp, 'w').write(good)
    PU.send(L, tmp, tg=lambda m: out.append(m) or 'ok', t=f['t'], hub=hub, live=PU.live_of(L, hub, f['t'], f))
    ok(len(out) == 1 and '줄이자' in out[0], '다음 회차에 할 일만 한 번')


def est_twice():
    """12/22 페이블 — 추정 숫자가 하루만 틀려도 매도가 나가던 것. 수집 두 번이 이어서 같아야 맞음."""
    X = {**HALF, 'id': 't-est', 'action': 'acc1 BBB 전부 줄이자 — 내년 EPS 추정 30일 하향 5% 이상', 'cond': {'type': 'eps_cut', 'value': 5}, 'verify': [{'type': 'eps', 'ticker': 'BBB', 'days': 30, 'op': '<=', 'value': -5, 'period': '+1y'}, {'type': 'held', 'ticker': 'BBB'}]}

    def E(t, est, cur):
        f = F(t); d = dt.date.fromisoformat(t[:10])
        last = CC.session('us', at(t))[0].isoformat()
        for k in ('BBB', '^GSPC'):
            c = f['bars'][k][-1][1]
            f['bars'][k] = [(z, c, None) for z in dates(60, last)]
        f['ind'] = {'dgs10': (last, 4.9), 'hy': (last, 3.2), 'fg': (last, 18.0)}
        f['est']['at'] = est; f['est']['data']['BBB']['eps_trend']['+1y'] = {'current': cur, '30daysAgo': 10.0}
        return f
    CC.EST_TWICE = True
    try:
        y, s, L, tmp = play(X, E('2026-12-22T12:00', '2026-12-22', 10.1))
        ok(y['state'] == '대기' and not s, '아님')
        y, s, *_ = play(X, E('2026-12-23T12:00', '2026-12-23', 9.4), L=L, tmp=tmp)
        ok(y['state'] != '발동' and '줄이자' not in s and '사고팔지' not in s, f'하루 −6%로는 조용히 기다림 {y["state"]} {s}')
        y, s, *_ = play(X, E('2026-12-23T15:00', '2026-12-23', 9.4), L=L, tmp=tmp)
        ok(y['state'] != '발동', '같은 날 여러 번 읽어도 하루')
        y, s, *_ = play(X, E('2026-12-24T12:00', '2026-12-24', 10.1), L=L, tmp=tmp)
        ok(y['state'] == '대기' and not s, '돌아오면 아무 일도 없음')
        y, s, *_ = play(X, E('2026-12-25T12:00', '2026-12-25', 9.4), L=L, tmp=tmp)
        ok(y['state'] != '발동', '띄엄띄엄 두 번은 이틀이 아님')
        y, s, *_ = play(X, E('2026-12-26T12:00', '2026-12-26', 9.3), L=L, tmp=tmp)
        ok(y['state'] == '발동' and '줄이자' in s, f'이틀 이어지면 나감 {y.get("checks")}')
        y, s, *_ = play(X, E('2026-12-29T12:00', '2026-12-29', 10.1), L=L, tmp=tmp)
        ok('풀렸' not in s and y.get('fire_id'), f'하루 되돌아온 값으로 풀렸다고도 안 함 {s}')
        y, s, *_ = play(X, E('2026-12-30T12:00', '2026-12-30', 10.1), L=L, tmp=tmp)
        ok(y['state'] == '대기' and '풀렸' in s, f'이틀이면 풀림 {y["state"]} {s}')
        z = {**X, 'est_log': '글'}
        ok(CC.verify(z, E('2026-12-23T12:00', '2026-12-23', 9.4))['ok'] is None and CC.est_log(z, E('2026-12-23T12:00', '2026-12-23', 9.4)), '기록 모양이 틀려도 모름')
        # 대세로 쉰 날·못 잰 날도 적음 — 빠진 날을 건너 '이어진 두 번'이 되지 않게
        def days(*vals, x=X, L=None, tmp=None):
            for (d, cur), sd in vals:
                f = E(f'{d}T12:00', d, cur or 10.0); f['stance'].update(direction=sd, valid_until='2027-01-31')
                if cur is None:
                    f['est']['fail'] = ['BBB']
                tmp = tmp or tempfile.mkdtemp()
                p = os.path.join(tmp, 'H', 'core', 'stance'); os.makedirs(p, exist_ok=True)   # 실제 대세 문은 이 파일을 읽음
                json.dump(f['stance'], open(os.path.join(p, 'current.json'), 'w', encoding='utf-8'), ensure_ascii=False)
                y, s, L, tmp = play(x, f, L=L, tmp=tmp)
            return y, s, L, tmp
        XG = {**X, 'stance_gate': ['수비']}
        y, s, *_ = days((('2026-12-22', 9.4), '공격'), (('2026-12-23', 9.4), '공격'), x=XG)
        ok(y['state'] != '발동' and not s, f'대세 문이 실제로 막음 {y["state"]}')
        y, s, *_ = days((('2026-12-22', 9.4), '수비'), (('2026-12-23', 10.1), '공격'), (('2026-12-24', 9.3), '수비'), x=XG)
        ok(y['state'] != '발동' and '줄이자' not in s, f'쉬는 날 아님이었으면 이어진 것이 아님 {y.get("est_log")}')
        y, s, *_ = days((('2026-12-22', 10.1), '수비'), (('2026-12-23', 9.4), '공격'), (('2026-12-24', 9.3), '수비'), x=XG)
        ok(y['state'] == '발동' and '줄이자' in s, '쉬는 날 이미 맞았으면 하루 더 안 기다림')
        y, s, *_ = days((('2026-12-22', 9.4), '수비'), (('2026-12-23', None), '수비'), (('2026-12-24', 9.3), '수비'))
        ok(y['state'] != '발동', '가운데 못 쟀으면 이어진 것이 아님')
        # 풀림의 추정도 이틀 — 매도 장이 하루 틀린 값으로 닫히지 않게
        up_ = {'type': 'eps', 'ticker': 'BBB', 'days': 30, 'op': '>=', 'value': 1, 'period': '+1y'}
        for rl in ([up_],):
            R = {**X, 'made': '2026-12-22T10:00+09:00', 'release_verify': rl}
            d1 = [(('2026-12-22', 9.4), '중립'), (('2026-12-23', 9.4), '중립')]
            y, s, L, tmp = days(*d1, x=R)
            ok(y['state'] == '발동' and '줄이자' in s, f'울림 {y.get("checks")}')
            y, s, *_ = days((('2026-12-24', 10.5), '중립'), x=R, L=L, tmp=tmp)
            ok(y['state'] == '발동' and '풀렸' not in s, f'하루 틀린 추정으로 안 닫힘 {y["state"]} {s}')
            y, s, *_ = days((('2026-12-25', 9.4), '중립'), (('2026-12-26', 9.4), '중립'), x=R, L=L, tmp=tmp)
            ok(y['state'] == '발동' and '풀렸' not in s, f'돌아오면 그대로 이어짐 {y["state"]} {y.get("checks")}')
            y, s, *_ = days((('2026-12-29', 10.5), '중립'), (('2026-12-30', 10.5), '중립'), x=R, L=L, tmp=tmp)
            ok(y['state'] in ('해제', '대기') and '풀렸' in s, f'이틀이면 풀림 {y["state"]} {s}')
            y, s, L, tmp = days((('2026-12-22', 10.1), '중립'), (('2026-12-23', 10.5), '중립'), (('2026-12-24', 10.0), '중립'), (('2026-12-25', 10.0), '중립'), x={**R, 'release_verify': [{**up_, 'value': 4}]})
            ok(y['state'] in ('대기', '확인 필요') and '풀렸' not in s and '줄이자' not in s, f'울리기 전에도 하루 튄 값으로 안 닫힘 {y["state"]}')
        # 종가와 추정을 함께 묶은 풀림은 지난 날을 되짚을 수 없어 재지 않고 다시 판단으로 — 글도 풀림도 안 나감, 린트가 막음
        for of in ([{'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 200}, up_], [up_, {'type': 'ma', 'ticker': 'BBB', 'ma': 5, 'op': '>=', 'pct': 0}], [{'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 900}, {'type': 'any', 'of': [up_, {'type': 'held', 'ticker': 'BBB'}]}]):
            x = {**X, 'made': '2026-12-22T10:00+09:00', 'release_verify': [{'type': 'all', 'of': of}]}
            ok(CC.EST_MIX in CC.lint(x), '묶음은 린트가 막음')
            for e_ in (9.4, 10.5):
                y, s, L, tmp = days((('2026-12-22', e_), '중립'), (('2026-12-23', e_), '중립'), (('2026-12-24', e_), '중립'), x=x)
                ok(y['state'] not in ('발동', '해제') and '줄이자' not in s and '풀렸' not in s, f'묶음 {e_} {y["state"]} {s}')
            ok(CC.verify(x, E('2026-12-24T12:00', '2026-12-24', 9.4))['stuck'], '다시 판단할 장으로 넘김')
        ok(not any(CC.EST_MIX in CC.lint({**X, 'release_verify': z}) for z in ([up_], [{'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 900}, up_])), '따로 적은 것은 됨')
        # 맞음은 마지막 두 수집이 모두 맞을 때만 — 예전에 두 번 맞았어도 새로 시작(12/22 아스트라 15차)
        for seq, v_, r_ in (((1, 1), True, True), ((1, 1, 0), None, None), ((1, 1, 0, 1), None, None), ((1, 1, None, 1), None, None), ((1, 1, 0, 1, 1), True, True), ((1, 1, 0, 0), False, False), ((0,), False, None), ((1,), None, None), ((0, 0, 1), None, None), ((0, 0, 1, 0), False, None), ((0, 0, 1, 0, 0), False, False), ((1, 0), False, None), ((0, None, 0), False, None)):
            log = {f'2026-12-{10 + n}': z if z is None else bool(z) for n, z in enumerate(seq[:-1])}
            d = f'2026-12-{10 + len(seq) - 1}'
            x = {**X, 'est_log': {CC._leaf_id(up_): log}}
            f = E(f'{d}T12:00', d, 10.5 if seq[-1] else 10.0)
            ok((CC.one(up_, x, f)['ok'], CC.one(up_, x, {**f, '_rel': True})['ok']) == (v_, r_), f'{seq} {CC.one(up_, x, f)} {CC.one(up_, x, {**f, "_rel": True})}')
        # 하루 틀린 추정 때문에 기다린 날 선에 닿았다 벗어나도 조용히 지나가지 않음 — 그날 '확인하지 못했습니다'가 나감(12/22 아스트라 16차)
        x = {**X, 'made': '2026-12-21T10:00+09:00', 'action': 'acc1 BBB 전부 줄이자', 'verify': [X['verify'][0], {'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}], 'cond': {'type': 'price_below', 'value': 285}}
        x.pop('release_verify', None); x.pop('release', None); L = tmp = None; got = []
        for t, day, cur, c in (('2026-12-22T12:00', '2026-12-21', 9.4, 290), ('2026-12-23T12:00', '2026-12-22', 9.4, 289), ('2026-12-24T12:00', '2026-12-23', 10.1, 288), ('2026-12-25T12:00', '2026-12-24', 9.4, 280), ('2026-12-29T12:00', '2026-12-28', 9.4, 290)):
            f = E(t, t[:10], cur); f['bars']['BBB'] = [(z, 290.0, None) for z in dates(60, day)[:-1]] + [(day, float(c), None)]
            y, s_, L, tmp = play(x, f, live=float(c), L=L, tmp=tmp); got.append((y['state'], s_))
        ok('아직 사고팔지 마세요' in got[3][1] and '줄이자' not in got[3][1] and '줄이자' not in got[4][1], f'{got}')
        # 새로 건 첫날 풀림의 추정이 틀려 '아님'으로 들어와도 매도가 바로 나가지 않음(12/22 아스트라 14차)
        x = {**X, 'made': '2026-12-22T10:00+09:00', 'action': 'acc1 BBB 전부 줄이자', 'verify': [X['verify'][1]], 'cond': {'type': 'price_below', 'value': 900}, 'cond_role': 'screen', 'release_verify': [up_]}
        y, s_, L, tmp = days((('2026-12-23', 10.0), '중립'), x=x)
        ok(y['state'] != '발동' and '줄이자' not in s_, f'첫날은 기다림 {y["state"]} {s_}')
        y, s_, *_ = days((('2026-12-24', 10.5), '중립'), (('2026-12-25', 10.5), '중립'), x=x, L=L, tmp=tmp)
        ok(y['state'] == '해제' and '줄이자' not in s_, f'맞음이 진짜였으면 글 없이 닫힘 {y["state"]}')
        y, s_, L, tmp = days((('2026-12-23', 10.0), '중립'), (('2026-12-24', 10.0), '중립'), x=x)
        ok(y['state'] == '발동' and '줄이자' in s_, f'이틀 아님이면 알림 {y["state"]}')
    finally:
        CC.EST_TWICE = False


def est_other():
    """12/22~23 아스트라 17·18차 — 이익 추정이 든 장은 무엇이 적혀 있어도 코드가 매매 글을 내지 않고 협의체로 넘김."""
    X = {'id': 't-est2', 'made': '2026-12-21T10:00+09:00', 'account': 'acc1', 'target': 'BBB', 'side': 'sell', 'until': '2027-02-03', 'stance_gate': ALLG, 'level': 'strong', 'cond': {'type': 'price_below', 'value': 285}, 'label': 'BBB 매도', 'action': 'acc1 BBB 전부 줄이자', 'basis': '시험'}
    dn = {'type': 'eps', 'ticker': 'BBB', 'days': 30, 'op': '<=', 'value': -5, 'period': '+1y'}
    up = {**dn, 'op': '>=', 'value': 1}
    px = {'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}

    def E(d, cur, c):
        f = F(f'{d}T12:00', CC.session('us', at(f'{d}T12:00'))[0].isoformat())
        f['est'] = {'at': d, 'fail': [], 'data': {'BBB': {'eps_trend': {'+1y': {'current': cur, '30daysAgo': 10.0}}}}}
        f['bars']['BBB'] = [(z, 290.0, None) for z in dates(60, CC.session('us', f['t'])[0].isoformat())[:-1]] + [(CC.session('us', f['t'])[0].isoformat(), float(c), None)]
        return f

    def edit(L, **k):
        p = os.path.join(L, 'wealth', 'triggers.json'); d = json.load(open(p, encoding='utf-8')); d['triggers'][0].update(k); json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    CC.EST_TWICE = CC.HAND = True
    try:
        for name, x, cur in (('약속', {**X, 'verify': [px, dn]}, 9.4), ('풀림', {**X, 'verify': [px], 'release_verify': [up]}, 10.0)):
            L = tmp = None
            y, s, L, tmp = play(x, E('2026-12-23', cur, 290), L=L, tmp=tmp)
            y, s, L, tmp = play(x, E('2026-12-24', cur, 280), live=280.0, L=L, tmp=tmp)
            box = os.path.join(tmp, 'H', 'core', 'b', 'inbox')
            ask = [z for z in os.listdir(box) if '협의체확인' in z]
            ok(y['state'] != '발동' and '줄이자' not in s and '아직 사고팔지 마세요' in s and y['hand_ask'] == '2026-12-24' and len(ask) == 1 and 'BBB' not in open(os.path.join(box, ask[0]), encoding='utf-8').read(), f'{name}: 대조 전엔 확인 글만, B에 일감(종목 없이) {y["state"]} {ask} {s}')
            for z in ('2026-12-23', '2026-12-24', True):   # 옛 대조 표시가 남아 있어도
                edit(L, est_ok=z)
                y, s, *_ = play(x, E('2026-12-24', cur, 280), live=280.0, L=L, tmp=tmp)
                ok(y['state'] != '발동' and '줄이자' not in s and y.get('hand_ask'), f'{name}: 표시를 적어도 매매 글은 안 나감 {z}')
            for d in ('2026-12-25', '2026-12-26', '2026-12-29'):
                y, s, *_ = play(x, E(d, cur, 280), live=280.0, L=L, tmp=tmp)
                ok(y['state'] != '발동' and '줄이자' not in s, f'{name}: 며칠 이어 맞아도 {d}')
        y, s, *_ = play({**X, 'verify': [px]}, E('2026-12-24', 10.0, 280), live=280.0)
        ok(y['state'] == '발동' and '줄이자' in s, '이익 추정이 없는 장은 그대로 나감')
        # 화면용 선이 추정이면 verify에 없어도 대조
        y, s, L, tmp = play({**X, 'cond': {'type': 'eps_cut', 'value': 5, 'period': '+1y'}, 'verify': [px]}, E('2026-12-23', 9.4, 280), live=280.0)
        y, s, *_ = play(x, E('2026-12-24', 9.4, 280), live=280.0, L=L, tmp=tmp)
        ok(y['state'] != '발동' and y.get('hand_ask') == '2026-12-24' and '줄이자' not in s, f'화면용 선의 추정도 대조 {y["state"]}')
        # 추정 때문에만 풀림에 닿으면 말없이 닫지 않고 협의체로 — 하루 틀린 값 + 진짜 첫날이 이틀로 보이는 장면(12/23 페이블)
        R = {**X, 'verify': [px], 'release_verify': [up, {'type': 'close', 'ticker': 'BBB', 'op': '>=', 'value': 300}]}
        L = tmp = None
        for d, cur, c in (('2026-12-22', 10.0, 290), ('2026-12-23', 10.3, 290), ('2026-12-24', 10.3, 280)):
            y, s, L, tmp = play(R, E(d, cur, c), live=float(c), L=L, tmp=tmp)
        ask = [z for z in os.listdir(os.path.join(tmp, 'H', 'core', 'b', 'inbox')) if '협의체확인' in z]
        ok(y['state'] == '대기' and y.get('hand_rel') == '2026-12-24' and '줄이자' not in s and ask, f'추정만의 풀림은 닫지 않고 일감 {y["state"]} {ask} {s}')
        y, s, L, tmp = play(R, E('2026-12-25', 10.0, 280), live=280.0, L=L, tmp=tmp)
        ok(y['state'] != '해제' and 'hand_rel' not in y and '줄이자' not in s, f'되돌아가도 살아 있고 매매 글은 없음 {y["state"]} {s}')
        y, s, *_ = play(R, E('2026-12-24', 10.3, 305), live=305.0)
        ok(y['state'] == '해제', f'종가 풀림은 지금처럼 닫힘 {y["state"]}')
        ok(any('모르는 칸' in z for z in CC.lint({**X, 'verify': [px, {'type': 'any', 'of': [px], 'items': [dn]}]})), 'any 안의 모르는 칸은 린트가 막음')
        for bad in (None, True, '', ['2026-12-24'], '2026-12-2'):
            ok(CC.verify({**X, 'verify': [px, dn], 'est_ok': bad, 'est_log': {CC._leaf_id(dn): {'2026-12-23': True}}}, E('2026-12-24', 9.4, 280))['ok'] is not True, f'모양이 틀린 대조는 안 통함 {bad}')
    finally:
        CC.EST_TWICE = CC.HAND = False


def two_closes():
    """12/23 아스트라 19차 — 확정 종가를 두 원천으로. 하나가 틀리면 매매 글도 해제도 없고, 둘째가 늦으면 기다렸다가 냄."""
    X = {'id': 't-two', 'made': '2026-12-21T10:00+09:00', 'account': 'acc1', 'target': 'BBB', 'side': 'sell', 'until': '2027-02-03', 'stance_gate': ALLG, 'level': 'strong', 'cond': {'type': 'price_below', 'value': 285}, 'label': 'BBB 매도', 'action': 'acc1 BBB 전부 줄이자', 'basis': '시험',
         'verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}], 'release_verify': [{'type': 'close', 'ticker': 'BBB', 'op': '>=', 'value': 300}]}

    def E(t, c, alt, was=290.0, spx=7250.0):   # alt = 둘째 원천의 그날 종가(None = 아직)
        day = CC.session('us', at(t))[0].isoformat()
        f = F(t, day)
        f['bars']['BBB'] = [(z, was, None) for z in dates(60, day)[:-1]] + [(day, float(c), None)]
        f['bars']['^GSPC'] = [(z, 7250.0, None) for z in dates(5, day)]
        f['alt'] = {k: {r[0]: r[1] for r in rows} for k, rows in f['bars'].items()}
        f['alt']['BBB'].pop(day)
        f['alt']['^GSPC'][day] = spx
        if alt is not None:
            f['alt']['BBB'][day] = float(alt)
        return f
    m = '2026-12-24T'
    y, s, L, tmp = play(X, E(m + '06:40', 284.9, None), live=284.9)
    ok(y['state'] == '대기' and not s, f'둘째 종가를 기다리는 동안은 조용히 {y["state"]} {s}')
    y, s, *_ = play(X, E(m + '08:50', 284.9, 284.9), live=284.9, L=L, tmp=tmp)
    ok(y['state'] == '발동' and '줄이자' in s, f'둘이 같으면 매매 글 {y["state"]} {s}')
    y, s, *_ = play(X, E(m + '15:00', 284.9, None), live=284.9)
    ok(y['state'] == AG.NEED and '줄이자' not in s and '아직 사고팔지 마세요' in s, f'둘째가 끝내 안 오면 말없이 두지 않음 {y["state"]} {s}')
    y, s, *_ = play(X, E(m + '08:50', 284.9, 285.1), live=285.1)
    ok(y['state'] != '발동' and '줄이자' not in s, f'선을 가르는 0.1% 차이면 매매 글 없음 {y["state"]} {s}')
    y, s, *_ = play(X, E(m + '08:50', 281.0, 281.4), live=281.0)
    ok(y['state'] == '발동' and '줄이자' in s, '값이 조금 달라도 선의 같은 쪽이면 나감')
    y, s, L, tmp = play(X, E(m + '08:50', 300.1, 299.9), live=299.9)
    ok(y['state'] != '해제', f'종가 하나가 틀려 풀린 것으로 나와도 닫지 않음 {y["state"]}')
    y, s, *_ = play(X, E('2026-12-25T08:50', 284.0, 284.0, was=290.0), live=284.0, L=L, tmp=tmp)
    ok(y['state'] == '발동' and '줄이자' in s, f'고쳐진 뒤 다음 날 제대로 나감 {y["state"]} {s}')
    y, s, *_ = play(X, E(m + '08:50', 300.1, 300.2), live=300.1)
    ok(y['state'] == '해제', f'둘 다 풀림이면 닫음 {y["state"]}')
    f = E(m + '08:50', 284.9, 284.9); f['alt'] = {}
    ok(CC.verify(X, f)['ok'] is None, '둘째 원천을 통째로 못 읽으면 모름')
    v = {'type': 'ma', 'ticker': 'BBB', 'ma': 50, 'op': '<=', 'pct': -1.5}
    ok(CC.by_hand(v, F(m + '08:50')), '이동평균은 협의체 몫')
    # 실제 파일에서 읽기 — 알파카 먼저, 없는 날만 키움, VIX는 CBOE, 지수는 SPY 등락
    d = tempfile.mkdtemp(); H = os.path.join(d, 'H'); os.makedirs(os.path.join(H, 'core', 'series'))
    for src, day, syms in (('alpaca', '2026-12-24', {'BRK-B': [['2026-12-23', 1, 1, 1, 501.0, 9]], 'SPY': [['2026-12-22', 1, 1, 1, 700.0, 9], ['2026-12-23', 1, 1, 1, 707.0, 9]]}),
                           ('alpaca', '2026-12-23', {'BRK-B': [['2026-12-22', 1, 1, 1, 490.0, 9], ['2026-12-23', 1, 1, 1, 1.0, 9]]}), ('kiwoom', '2026-12-24', {'BRK-B': [['2026-12-21', 1, 1, 1, 480.0, 9], ['2026-12-22', 1, 1, 1, 2.0, 9]]})):
        os.makedirs(os.path.join(d, 'data', src, day)); json.dump({'feed': 'sip', 'syms': syms}, open(os.path.join(d, 'data', src, day, 'us_daily.json'), 'w'))
    json.dump({'data': {'2026-12-23': {'vix': 21.5}}}, open(os.path.join(H, 'core', 'series', 'us_cboe.json'), 'w'))
    was, wk = os.environ.get('RUNNER_ROOT'), os.environ.pop('KIWOOM_DATA', None); os.environ['RUNNER_ROOT'] = d
    try:
        a = CC.alt_closes(H, {'BRK-B': 'BRK-B', '^VIX': '^VIX', '^GSPC': '^GSPC'}, at(m + '08:50'))
    finally:
        os.environ.pop('RUNNER_ROOT') if was is None else os.environ.update(RUNNER_ROOT=was)
        wk is None or os.environ.update(KIWOOM_DATA=wk)
    ok(a['BRK-B'] == {'2026-12-23': 501.0, '2026-12-22': 490.0, '2026-12-21': 480.0} and a['^VIX'] == {'2026-12-23': 21.5} and a['^GSPC'] == {}, f'둘째 원천 읽기 {a}')
    # S&P500 — SPY 등락으로. 선에서 1.5% 안쪽이면 모름
    g = {**F(m + '08:50'), 'alt': a}
    g['bars']['^GSPC'] = [('2026-12-22', 7000.0, None), ('2026-12-23', 7069.0, None)]
    sp = lambda lim: CC.one({'type': 'close', 'ticker': '^GSPC', 'op': '<', 'value': lim}, {}, g)['ok']
    ok((sp(6900), sp(7200), sp(7068), sp(7072)) == (False, True, None, None), '지수는 선에서 떨어져 있을 때만')
    g['bars']['^GSPC'] = [('2026-12-22', 5000.0, None), ('2026-12-23', 4800.0, None)]; g['alt'] = {**a, 'SPY': {'2026-12-22': 500.0, '2026-12-23': 480.0}}; g['bars']['SPY'] = [('2026-12-22', 500.0, None), ('2026-12-23', 480.0, None)]
    ok(sp(4775.75) is None, 'SPY와 0.49%p 벌어진 날 틀린 지수 종가 하나로 무효선을 넘기지 않음')
    g['bars']['^GSPC'] = [('2026-12-22', 7500.0, None), ('2026-12-23', 7100.0, None)]; g['alt'] = {**a, 'SPY': {'2026-12-22': 500.0, '2026-12-23': 480.5}}; g['bars']['SPY'] = [('2026-12-22', 500.0, None), ('2026-12-23', 480.5, None)]
    ok(sp(7097) is None, '크게 내린 날에도 폭은 %포인트로(7,095까지 봄)')
    g['bars']['^GSPC'][0] = ('2026-12-21', 7500.0, None); g['alt']['SPY']['2026-12-21'] = 500.0; g['bars']['SPY'].insert(0, ('2026-12-21', 500.0, None))
    ok(sp(6000) is None, '중간 일봉이 빠지면 하루짜리 폭으로 견주지 않음')
    ok(CC.from_cond({'type': 'price_above', 'op': '<=', 'value': 100}, 'BBB') is None and CC.from_cond({'type': 'price_below', 'op': '<', 'value': 100}, 'BBB')['op'] == '<', '가격 선도 종류와 방향이 어긋나면 못 읽음')
    ok(CC.from_cond({'type': 'price_below', 'value': 90, 'days': 2, 'since': '2026-12-22'}, 'BBB') == {'type': 'close', 'ticker': 'BBB', 'op': '<=', 'value': 90, 'days': 2, 'since': '2026-12-22'}
       and CC.from_cond({'type': 'price_below', 'value': 90, '연속': 2}, 'BBB') is None and CC.from_cond({'type': 'price_below', 'value': 90, 'ticker': 'AAA'}, 'BBB') is None, '화면용 선의 연속일·날짜를 버리지 않고, 모르는 칸이 있으면 못 읽음')
    R2 = {**X, 'release': {'type': 'price_above', 'value': 300, 'days': 2}, 'release_verify': [{**X['release_verify'][0], 'days': 2}]}
    y, t_, *_ = play(R2, E(m + '08:50', 301, 301), live=301.0)
    ok(y['state'] == '대기', f"'이틀 연속' 풀림이 하루 만에 닫히지 않음 {y['state']}")
    ok(not CC.covered({'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 100}, [{'type': 'close', 'ticker': 'BBB', 'op': '>', 'value': 99.9999999999}]) and not CC.covered({'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 100, 'days': 2}, [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 100}]), '화면용 선은 값과 날 수가 똑같을 때만 생략')
    ind = lambda **k: {'type': 'ind', 'series': 'fg', 'op': '<=', 'value': 20, **k}
    fz = E(m + '08:50', 281, 281)
    for name, ch in (('약속 지표의 연속일', {'verify': [*X['verify'], ind(days=2)]}), ('약속 지표의 시작일', {'verify': [*X['verify'], ind(since='2026-12-23')]}), ('보유의 모르는 칸', {'verify': [*X['verify'], {'type': 'held', 'ticker': 'BBB', 'since': '2026-12-01'}]}),
                     ('지표만의 풀림', {'release_verify': [ind()]}), ('지표 풀림의 연속일', {'release_verify': [ind(days=2)]}), ('화면용 풀림의 지표 연속일', {'release': {'type': 'indicator', 'series': 'fg', 'op': '<=', 'value': 20, 'days': 2}}),
                     ('보유 풀림', {'release_verify': [{'type': 'not_held', 'ticker': 'BBB'}]}), ('발표 풀림', {'release_verify': [{'type': 'released', 'series': 'fred:PCEPILFE', 'period': '2026-11-01', 'due': '2026-12-23T22:30'}]})):
        CC.HAND = True
        try:
            f_ = E(m + '08:50', 281, 281); f_['ind']['fg'] = ('2026-12-23', 15.0)
            y, t_, *_ = play({**X, **ch}, f_, live=281.0)
            ok(CC.hand_why({**X, **ch}, f_) and y['state'] not in ('발동', '해제') and '줄이자' not in t_, f'{name}: 코드가 내지도 닫지도 않음 {y["state"]}')
        finally:
            CC.HAND = False
    ok(CC.hand_why({**X, 'verify': [*X['verify'], ind()]}, fz) is None, '제한이 없는 지표 약속은 그대로')
    y, t_, *_ = play(X, E(m + '08:50', 281.0, 270.0), live=281.0)
    ok(y['state'] == '발동' and '줄이자' in t_ and '281' not in t_, f'두 자료의 값이 다르면 글에 종가 숫자를 싣지 않음 {t_[:300]}')
    f_ = E('2026-12-25T08:50', 281, 281); f_['bars']['BBB'][-2] = ('2026-12-23', 280.5, None); f_['alt']['BBB']['2026-12-23'] = 270.0
    y, t_, *_ = play({**X, 'verify': [{**X['verify'][0], 'days': 2}]}, f_, live=281.0)
    ok(y['state'] == '발동' and '280.5' not in t_ and '(281' not in t_, f'이틀 가운데 앞날 값만 달라도 숫자를 싣지 않음 {t_[:300]}')
    # 음수 종가 하나가 되짚기를 망가뜨려 풀림을 잊는 길
    Z = {**X, 'verify': [{**X['verify'][0], 'op': '<=', 'value': 285}], 'made': '2026-12-22T20:00+09:00'}
    f_ = E('2026-12-25T08:50', 284, 284); f_['bars']['BBB'][-3:-1] = [('2026-12-22', -290.0, None), ('2026-12-23', 301.0, None)]; f_['alt']['BBB'].update({'2026-12-22': 290.0, '2026-12-23': 301.0})
    y, t_, *_ = play(Z, f_, live=284.0)
    ok('줄이자' not in t_ and y['state'] != '발동', f'계산이 안 되는 지난 날은 안 풀린 것으로 치지 않음 {y["state"]}')
    ok(CC._pos(-1) is None and CC._pos(0) is None and CC._pos('3.5') == 3.5, '0 이하 종가는 빈 값')
    CC.HAND = True
    try:
        for name, ch in (('묶음 약속', {'verify': [{'type': 'any', 'of': X['verify']}]}), ('시각 없는 판단', {'made': '2026-12-21'}), ('시간대 없는 판단', {'made': '2026-12-21T10:00'}), ('빈칸으로 적은 시각', {'made': '2026-12-21 10:00+09:00'}), ('날짜만 다시 확인', {'confirmed_at': '2026-12-22'}), ('소수 연속일', {'verify': [{**X['verify'][0], 'days': 1.9}]}), ('대세 약속', {'verify': [*X['verify'], {'type': 'stance', 'is': [STANCE['direction']]}]}), ('발표 약속', {'verify': [*X['verify'], {'type': 'released', 'series': 'fred:PCEPILFE', 'period': '2026-11-01'}]}),
                         ('금리 약속', {'verify': [*X['verify'], {'type': 'ind', 'series': 'dgs10', 'op': '<', 'value': 5}]}), ('풀림의 다른 기한', {'release_verify': [{**X['release_verify'][0], 'until': '2026-12-26'}]})):
            y, t_, *_ = play({**X, **ch}, E(m + '08:50', 281, 281), live=281.0)
            ok(CC.hand_why({**X, **ch}, fz) and y['state'] != '발동' and '줄이자' not in t_, f'{name}: 협의체로 {y["state"]}')
        ok(play({**X, 'release_verify': None, 'release': {'type': 'indicator', 'series': 'fg', 'op': '<=', 'value': 20, 'days': 2}}, E(m + '08:50', 281, 281), live=281.0)[0].get('hand_ask'), '못 읽는 화면용 풀림이 든 장도 협의체 일감이 생김')
    finally:
        CC.HAND = False
    # 할 일 글과 조건을 다른 자리가 맞춰 본 장만 코드가 냄
    CC.HAND = CC.SIGN = True
    try:
        import trigger_read as TR
        T0 = m + '08:50'
        y, t_, *_ = play(X, E(T0, 281, 281), live=281.0)
        ok(y['state'] == AG.NEED and '줄이자' not in t_ and '아직 사고팔지 마세요' in t_, f'안 읽은 장은 매매 글 없음 {y["state"]}')
        book_ = {'t-two': {'sig': CC.read_sig(X), 'by': '시험'}}
        G_ = lambda *z: {**E(*z), 'read': book_}
        y, t_, L, tmp = play(X, G_(T0, 281, 281), live=281.0)
        ok(y['state'] == '발동' and '줄이자' in t_ and CC.read_sig(y) == CC.read_sig(X), f'읽은 장은 그대로 울리고 서버가 돌아도 도장이 남음 {y["state"]}')
        for ch in ({'action': 'acc1 BBB 절반 줄이자'}, {'verify': [{**X['verify'][0], 'value': 285.5}]}, {'until': '2027-02-04'}):
            y, t_, *_ = play({**X, **ch}, G_(T0, 281, 281), live=281.0)
            ok(y['state'] != '발동' and '줄이자' not in t_, f'고친 장은 다시 읽어야 함 {list(ch)}')
        y, t_, *_ = play(X, E(T0, 301, 301), live=301.0)
        ok(y['state'] == '대기' and y.get('hand_rel'), f'안 읽은 장은 말없이 닫지도 않음 {y["state"]}')
        ok(play(X, G_(T0, 301, 301), live=301.0)[0]['state'] == '해제', '읽은 장의 풀림은 닫힘')
        odd = [None, 'x', {'id': 'odd', 'verify': X['verify'], 'cond': 'x', 'state': '대기'}, {'id': 3, 'verify': 'x', 'cond': [], 'until': []}, {'id': 'o2', 'verify': [None, {'type': []}], 'say': 'x'}]
        ok([z['id'] for z in CC.to_read([*odd, {**X, 'state': '대기'}], E(T0, 281, 281))] in (['t-two'], ['o2', 't-two']) and CC.hand_why(odd[2], E(T0, 281, 281)), '깨진 장 하나가 회차를 멈추지 않음')
        with tempfile.TemporaryDirectory() as d_:
            os.makedirs(os.path.join(d_, 'wealth')); json.dump({'triggers': [{**X, 'by': '쓴이', 'state': '대기'}]}, open(os.path.join(d_, 'wealth', 'triggers.json'), 'w'))
            json.dump({'triggers': [{**X, 'state': '대기'}]}, open(os.path.join(d_, 'wealth', 'triggers.json'), 'w')); ok('비어' in TR.stamp(d_, 't-two', '다른 자리'), '쓴 쪽을 모르면 도장 없음')
            json.dump({'triggers': [{**X, 'by': '쓴이', 'state': '대기'}]}, open(os.path.join(d_, 'wealth', 'triggers.json'), 'w'))
            ok(TR.stamp(d_, 't-two', '쓴이') and TR.stamp(d_, 't-two', '') and TR.stamp(d_, 'zz', '다른 자리') and TR.stamp(d_, 't-two', '다른 자리') is None
               and json.load(open(os.path.join(d_, 'wealth', 'trigger_read.json')))['t-two']['sig'] == CC.read_sig(X), '쓴 쪽은 스스로 도장을 못 찍음')
    finally:
        CC.HAND = CC.SIGN = False
    # 대세 무효선에 둘째 원천이 없는 지수 — 안 닿았다고 믿지 않음
    CC.HAND = True
    try:
        g = E(m + '08:50', 281, 281); g['stance']['invalid_if'].append({'what': '^IXIC', 'op': '<=', 'value': 20000}); g['bars']['^IXIC'] = [(z, 20010.0, None) for z in dates(60, '2026-12-23')]
        Y = {**X, 'stance_gate': [STANCE['direction']]}
        ok(play(Y, E(m + '08:50', 281, 281), live=281.0)[0]['state'] == '발동', '무효선이 멀면 그대로 울림')
        y, t_, *_ = play(Y, g, live=281.0)
        ok(y['state'] == AG.NEED and '줄이자' not in t_, f'둘째 원천 없는 무효선은 모름 {y["state"]}')
        # 화면용 선의 종류가 없거나 방향과 어긋남
        for c_ in ({'series': 'vix', 'op': '>=', 'value': 20}, {'type': 'zz', 'series': 'fg', 'op': '<', 'value': 20}, {'type': 'price_above', 'series': 'vix', 'op': '<', 'value': 20}):
            y, t_, *_ = play({**X, 'cond': c_, 'cond_role': 'screen'}, E(m + '08:50', 281, 281), live=281.0)
            ok(CC.from_cond(c_, 'BBB') is None and '줄이자' not in t_, f'종류를 모르는 화면용 선 {c_}')
    finally:
        CC.HAND = False
    V = lambda n: [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285, 'days': n}]
    said = lambda txt, n: any('연속' in z for z in CC.lint({**X, 'label': '', 'action': txt, 'verify': V(n)}))
    ok(said('BBB 종가 285 아래 사흘 연속이면 전부 줄이자', 2) and not said('BBB 종가 285 아래 사흘 연속이면 전부 줄이자', 3) and said('BBB 종가 285 아래 세 거래일 유지면 전부 줄이자', 2)
       and said('BBB 종가 285 아래 열이틀 연속이면 전부 줄이자', 2) and said('BBB 종가 285 아래 연속이면 전부 줄이자', 2) and not said('BBB 종가 285 아래 2일 연속 50일선 아래면 전부 줄이자', 2), '한글로 적은 날 수도 읽고, 며칠인지 모르는 연속은 막음')
    # 되짚는 날도 둘째가 있어야 — 국내·지수는 둘째가 원래 없어 코드가 닫지도 내지도 않음
    K = {**X, 'release_verify': [{'type': 'close', 'ticker': 'BBB', 'op': '>=', 'value': 300}]}
    f = E('2026-12-25T08:50', 290, 290); f['bars']['BBB'][-2] = ('2026-12-23', 300.1, None); f['alt']['BBB'].pop('2026-12-23')
    ok(CC.released(K, f)['ok'] is None, f"지난 날 닿았는데 둘째가 없으면 닫지 않음 {CC.released(K, f)}")
    # 코드가 정하는 모양이 아니면 다 맞아도 협의체로 — 이동평균·고점·비중·국내·지수·이익 추정, 약속이든 풀림이든 화면용 선이든
    CC.HAND = True
    try:
        far = {'type': 'ma', 'ticker': 'BBB', 'ma': 50, 'op': '>=', 'pct': 50}
        for name, z in (('약속 이동평균', {'verify': [*X['verify'], {'type': 'ma', 'ticker': 'BBB', 'ma': 50, 'op': '<=', 'pct': -1}]}), ('풀림 이동평균', {'release_verify': [far]}),
                        ('묶음 속 비중', {'verify': [{'type': 'any', 'of': [*X['verify'], {'type': 'weight', 'ticker': 'BBB', 'op': '>=', 'value': 1}]}]}),
                        ('화면용 선 이동평균', {'cond': {'type': 'ma_gap', 'ma': 50, 'op': '<=', 'value': -1}, 'cond_role': 'screen'}), ('못 읽는 화면용 선', {'cond': {'type': 'eps_cut', 'value': '5%'}, 'cond_role': 'screen'}),
                        ('종류 없는 화면용 선', {'cond': {'value': 285}, 'cond_role': 'screen'}), ('방향 없는 지표 선', {'cond': {'type': 'indicator', 'series': 'vix', 'value': 285}, 'cond_role': 'screen'}),
                        ('지나친 때의 말', {'say': {'past': '이번엔 쉬세요'}}), ('조건만 먼저 끝나는 기한', {'verify': [{**X['verify'][0], 'until': '2026-12-24'}]})):
            y, s, L, tmp = play({**X, 'release_verify': [], **z}, E(m + '08:50', 281, 281), live=281.0)
            ok(y['state'] != '발동' and '줄이자' not in s, f'{name}: 코드가 매매 글을 내지 않음 {y["state"]} {s}')
            ok(y.get('hand_ask') == '2026-12-24' and any('협의체확인' in q for q in os.listdir(os.path.join(tmp, 'H', 'core', 'b', 'inbox'))), f'{name}: 협의체 일감 {y["state"]} {y.get("checks")}')
        y, s, L, tmp = play({**X, 'release_verify': [{'type': 'ma', 'ticker': 'BBB', 'ma': 50, 'op': '<=', 'pct': -1}]}, E(m + '08:50', 281, 281), live=281.0)
        ok(y['state'] == '대기' and y.get('hand_rel') == '2026-12-24' and '줄이자' not in s, f'이동평균 풀림만으로 닫지 않음 {y["state"]}')
        bag = {'type': 'all', 'of': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}, {'type': 'held', 'ticker': 'AAA'}, {'type': 'held', 'ticker': 'BBB'}]}
        y, s, *_ = play({**X, 'release_verify': [bag]}, E(m + '08:50', 281, 281), live=281.0)
        ok(y['state'] == '대기' and y.get('hand_rel') and '줄이자' not in s, f'보유와 묶은 풀림은 코드가 닫지 않음 {y["state"]}')
        for a_, b_, name in ((284.9, 285.1, '둘째만 안 닿음'), (285.1, 284.9, '첫째만 안 닿음')):
            y, s, *_ = play(X, E(m + '08:50', a_, b_), live=286.0)
            ok(y['state'] == AG.NEED and '줄이자' not in s and '아직 사고팔지 마세요' in s, f'{name}: 매매 글은 아니어도 조용하지 않음 {y["state"]} {s}')
        ok(CC.by_hand({'type': 'close', 'ticker': '069500', 'op': '<', 'value': 1}, {'market': {}}) and not CC.by_hand({'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 1}, {'market': {}}), '시장을 못 읽은 국내 코드는 협의체로')
        f = E(m + '08:50', 281, 281); f['market']['KRW1'] = 'kr'
        ok([CC.by_hand({'type': 'close', 'ticker': k}, f) for k in ('BBB', '^VIX', '^GSPC', 'KRW1')] == [False, False, True, True], '코드가 정하는 종가는 미국 종목과 ^VIX뿐')
        y, s, *_ = play(X, E(m + '08:50', 281, 281), live=281.0)
        ok(y['state'] == '발동' and '줄이자' in s, '정한 가격의 종가 장은 그대로 나감')
    finally:
        CC.HAND = False
    # 지나친 때의 말 — 둘째 종가로도 같은 쪽일 때만
    Z = {**X, 'state': '발동', 'past_pct': 5, 'say': {'past': '쉬세요'}}
    st = lambda c, a_, now=None: (TW.fire_stage(Z, TW.measure(Z['cond'], 'BBB', {'px': {'BBB': now or c}, 'bars': {}, 'ind': {}, 'eps': {}}), E(m + '08:50', c, a_)) or [None])[0]
    ok((st(270, 270), st(281, 281), st(270, 281), st(284, 284, 265)) == ('past', 'hit', None, None), f'지나침은 두 종가와 지금 값이 모두 같은 쪽일 때만 {st(270, 270), st(281, 281), st(270, 281), st(284, 284, 265)}')


def seventh_neon():
    """12/22 네온 일곱 번째 — 풀림은 판단 뒤 한 번이라도 닿았나로. 닿은 날 자료가 늦거나 대세로 쉬었어도 잊지 않음."""
    BUY = {'id': 't-rel', 'made': '2026-12-22T10:00+09:00', 'account': 'acc1', 'target': 'AAA', 'side': 'buy', 'until': '2027-01-15', 'stance_gate': ALLG, 'level': 'strong',
           'cond': {'type': 'price_above', 'value': 500}, 'action': 'acc1 AAA 사자', 'verify': [{'type': 'close', 'ticker': 'AAA', 'op': '>=', 'value': 500}],
           'release_verify': [{'type': 'close', 'ticker': 'AAA', 'op': '<=', 'value': 490}]}

    def G(t, *days, **k):
        f = F(t, **k); f['est']['at'] = t[:10]
        for d, c in days:
            f['bars']['AAA'].append((d, c, None)); f['bars']['^GSPC'].append((d, 7250.0, None))
        return f
    d22, d23, d24 = ('2026-12-22', 495.0), ('2026-12-23', 485.0), ('2026-12-24', 510.0)
    old = {k: v for k, v in BUY.items() if k != 'release_verify'} | {'release': {'type': 'price_below', 'value': 490}}
    for x in (BUY, old):   # 485가 하루 늦게 들어옴
        y, s, L, tmp = play(x, G('2026-12-24T12:00', d22))
        ok(y['state'] == '대기' and '사자' not in s, '늦은 날엔 기다림')
        y, s, *_ = play(x, G('2026-12-25T07:00', d22, d23, d24), L=L, tmp=tmp)
        ok(y['state'] == '해제' and not s, '늦게 들어온 485를 보고 풀림 — 사자가 안 나감')
    y, s, *_ = play(BUY, G('2026-12-25T07:00', d22, ('2026-12-23', 495.0), d24))
    ok(y['state'] == '발동' and '사자' in s, '안 닿았으면 정상으로 울림')
    y, s, *_ = play(BUY, G('2026-12-25T07:00', d22, d24))
    ok('acc1 AAA 사자' not in s and y['state'] != '발동', '사이 종가가 빠져 있으면 모름')
    r = CC.released(BUY, G('2026-12-25T07:00', d22, d24))
    ok(r['ok'] is None and not any(w in r['now'] for w in CC.LATE), '빠진 날은 기다림이 아니라 고장으로 알림')
    ok(CC.released({**BUY, 'made': '2026-12-24T10:00+09:00'}, G('2026-12-25T07:00', d22, d23, d24))['ok'] is False, '판단 전에 닿은 것은 안 셈')
    two = {**BUY, 'release_verify': [{**BUY['release_verify'][0], 'days': 2}]}
    ok(CC.released(two, G('2026-12-25T07:00', d22, d23, d24))['ok'] is False and CC.released(two, G('2026-12-25T07:00', ('2026-12-22', 480.0), d23, d24))['ok'] is True, '이틀 연속이면 창을 하루씩 밀어 봄')
    # 대세로 쉬는 동안 닿고 돌아옴
    sn, TW.stance_now = TW.stance_now, lambda hub: {**STANCE, 'direction': '수비', 'phase': '수비'}
    g = {**BUY, 'stance_gate': ['공격', '중립']}
    try:
        y, s, L, tmp = play(g, G('2026-12-23T12:00', d22))
        ok(y['state'] == TW.GATED, '대세 문 밖이면 쉼')
        y, s, *_ = play(g, G('2026-12-24T07:00', d22, d23), L=L, tmp=tmp)
        ok(y['state'] == '해제' and not s, '쉬는 동안에도 풀림을 봄')
        y, s, L, tmp = play(g, G('2026-12-23T12:00', d22))
    finally:
        TW.stance_now = sn
    y, s, *_ = play(g, G('2026-12-25T07:00', d22, d23, d24), L=L, tmp=tmp)
    ok(y['state'] == '해제' and '사자' not in s, '쉬는 동안 아예 못 돌았어도 돌아와서 앎')
    # 발표 값이 다음 날 아침에 들어옴
    rel = {**BUY, 'release_verify': [{'type': 'all', 'of': [{'type': 'released', 'series': 'fred:P', 'period': 'x', 'due': '2026-12-23T22:30'}, {'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 490}]}]}
    late = {'rel': {'fred:P': {'x': at('2026-12-24T07:00')}}, 'rel_day': {'fred:P': {'x': '2026-12-23'}}}
    y, s, *_ = play(rel, G('2026-12-25T07:00', d22, d23, d24, **late))
    ok(y['state'] == '해제' and '사자' not in s, '발표 날 종가를 빼먹지 않음')
    late['rel']['fred:P']['x'], late['rel_day']['fred:P']['x'] = at('2026-12-24T22:40'), '2026-12-24'
    ok(CC.released(rel, G('2026-12-25T07:00', d22, d23, d24, **late))['ok'] is False, '발표가 정말 하루 밀렸으면 그 전 종가는 안 셈')
    # 지난 날의 큰 움직임은 다음 종가가 이어지면 진짜
    big = [('2026-12-22', 800.0), ('2026-12-23', 790.0), ('2026-12-24', 780.0)]
    ok(CC.released(BUY, G('2026-12-25T07:00', *big))['ok'] is False, '실적 급등 하루 때문에 영영 막히지 않음')
    ok(CC.released(BUY, G('2026-12-25T07:00', ('2026-12-22', 800.0), ('2026-12-23', 500.0), d24))['ok'] is None, '튀었다 돌아온 값은 모름')
    # 이익 추정은 지금 값으로만, 대상이 겹치는 더 새 판단, 두 종목 하향
    ev = {**BUY, 'release_verify': [{'type': 'all', 'of': [BUY['release_verify'][0], {'type': 'held', 'ticker': 'CCC'}]}]}   # 추정은 종가와 못 묶음(12/22) — 되짚을 수 없는 다른 항목인 보유로 봄
    ok(CC.released(ev, G('2026-12-25T07:00', d22, d23, d24))['ok'] is None, '닿은 종가가 있는데 그날 보유를 잰 기록이 없으면 모름 — 지금 보유와 섞지 않음')
    ok(CC.released(ev, G('2026-12-25T07:00', d22, ('2026-12-23', 495.0), d24))['ok'] is False, '종가가 안 닿았으면 그날 추정과 상관없이 안 풀림')
    f = G('2026-12-24T07:00', d22, d23); f['hold']['acc1'].pop('CCC', None)
    y, s, L, tmp = play(ev, f)
    ok(y['state'] == '대기' and y['rel_log']['days']['us:2026-12-23'] == {CC._leaf_id(ev['release_verify'][0]['of'][1]): False}, '그날 추정이 반대라 안 풀림 — 잰 날을 적음')
    y, s, *_ = play(ev, G('2026-12-25T07:00', d22, d23, d24), L=L, tmp=tmp)
    ok(y['state'] == '발동' and '사자' in s, '다른 날 하나씩 맞은 것을 풀림으로 보지 않음')
    ok(CC.released({**y, 'release_verify': [*ev['release_verify'], {'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': '<=', 'value': -5}]}, G('2026-12-25T07:00', d22, d23, d24))['ok'] is None, '풀림 조건을 고치면 잰 기록도 새로')
    # 종가가 하루 늦게 옴 — 그날 적어 둔 추정과 맞춰 봄
    up, dn = True, False

    def E(t, rev, *days):
        f = G(t, *days)
        if rev is None:
            f['hold'] = {}
        elif rev:
            f['hold']['acc1']['CCC'] = {'qty': 10.0, 'cur': 'USD'}
        else:
            f['hold']['acc1'].pop('CCC', None)
        return f
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', up, d22))
    y, s, *_ = play(ev, E('2026-12-25T07:00', dn, d22, d23, d24), L=L, tmp=tmp)
    ok(y['state'] == '해제' and '사자' not in s, '늦게 온 종가 + 그날 맞던 추정 = 풀림')
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', dn, d22))
    y, s, *_ = play(ev, E('2026-12-25T07:00', up, d22, d23, d24), L=L, tmp=tmp)
    ok(y['state'] == '발동' and '사자' in s, '늦게 온 종가 + 그날 아니던 추정 = 안 풀림, 그 뒤로 막히지 않음')
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', None, d22))
    y, s, *_ = play(ev, E('2026-12-25T07:00', up, d22, d23, d24), L=L, tmp=tmp)
    r = CC.released(y, E('2026-12-25T07:00', up, d22, d23, d24))
    ok(y['state'] != '발동' and 'acc1 AAA 사자' not in s and r['ok'] is None and '판단을 다시 확인' in r['now'] and '수집' not in r['now'], '그날 추정을 못 읽었으면 모름 — 까닭도 바르게')
    ok(CC.released({**y, 'confirmed_at': '2026-12-24T10:00+09:00'}, E('2026-12-25T07:00', up, d22, d23, d24))['ok'] is False, '판단을 다시 확인하면 그 뒤부터만 봄')
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', up, d22))
    y, s, *_ = play(ev, E('2026-12-24T12:00', dn, d22), L=L, tmp=tmp)
    ok(list(y['rel_log']['days']['us:2026-12-23'].values()) == [True], '같은 날 한 번 맞았으면 맞음으로 남음')
    y, s, *_ = play(BUY, G('2026-12-24T07:00', d22, ('2026-12-23', 495.0)))
    ok('rel_log' not in y, '종가만 있는 풀림엔 기록을 안 남김')
    # 네온 8차 — 추정을 종가보다 앞에 적은 것, 화면용 release의 all, 지표는 그 값의 날짜 칸에, 미국 오후 발표
    rv = {**ev, 'release_verify': [{'type': 'all', 'of': ev['release_verify'][0]['of'][::-1]}]}
    y, s, L, tmp = play(rv, E('2026-12-24T07:00', dn, d22, d23))
    y, s, *_ = play(rv, E('2026-12-25T07:00', up, d22, d23, d24), L=L, tmp=tmp)
    ok(y['state'] == '발동' and '사자' in s, '추정을 앞에 적어도 기록이 남음')
    old_ = {**{k: v for k, v in BUY.items() if k != 'release_verify'}, 'release': {'type': 'all', 'conds': [{'type': 'price_below', 'value': 490}, {'type': 'price_below', 'series': 'fg', 'op': '<=', 'value': 30}]}}

    def I(t, hist, *days, s='fg'):
        f = G(t, *days)
        f['ind_hist'] = {s: hist}
        k = max((k for k, v in hist.items() if v is not None), default=None)
        if k:
            f['ind'][s] = (k, hist[k])
        return f
    H3 = {'2026-12-22': 20.0, '2026-12-23': 60.0, '2026-12-24': 20.0}
    r3 = lambda h, *d, **k: CC.released(old_, I('2026-12-25T07:00', h, *(d or (d22, d23, d24)), **k))
    ok(r3(H3)['ok'] is False, '그날 지표로 봄 — 앞날(20)도 오늘(20)도 빌리지 않음')
    ok(r3({**H3, '2026-12-23': 25.0})['ok'] is True, '그날 지표가 맞았으면 풀림 — 회차가 한 번도 못 돌았어도')
    y, s, *_ = play(old_, I('2026-12-25T07:00', H3, d22, d23, d24))
    ok(y['state'] == '발동' and '사자' in s and 'rel_log' not in y, '날짜별 값이 있는 지표는 기록 없이도 가려짐')
    z = r3({'2026-12-22': 60.0, '2026-12-24': 60.0})
    ok(z['ok'] is None and '빠짐' in z['now'] and '판단을 다시 확인' in z['now'], '심리 지표가 그날만 비었으면 앞날 값으로 대신하지 않고 모름')
    # 네온 9차 예 — 금리는 하루 늦게 나옴
    ty = {**BUY, 'release_verify': [{'type': 'all', 'of': [BUY['release_verify'][0], {'type': 'ind', 'series': 'dgs10', 'op': '>=', 'value': 5.0}]}]}
    d3 = (('2026-12-21', 500.0), ('2026-12-22', 485.0), ('2026-12-23', 510.0))
    ty['made'] = '2026-12-21T10:00+09:00'

    def Y(t, h, *days):
        f = I(t, h, s='dgs10')
        for d, c in days:
            if any(z[0] == d for z in f['bars']['AAA']):
                f['bars']['AAA'] = [z if z[0] != d else (d, c, None) for z in f['bars']['AAA']]
            else:
                f['bars']['AAA'].append((d, c, None)); f['bars']['^GSPC'].append((d, 7250.0, None))
        return f
    y, s, L, tmp = play(ty, Y('2026-12-24T06:25', {'2026-12-21': 4.9}, *d3))
    v = CC.verify(ty, Y('2026-12-24T06:25', {'2026-12-21': 4.9}, *d3))
    ok(y['state'] != '발동' and 'acc1 AAA 사자' not in s and v['ok'] is None and v['late'], '그날 금리가 아직이면 앞날 값을 빌리지 않고 기다림')
    y, s, *_ = play(ty, Y('2026-12-24T09:25', {'2026-12-21': 4.9, '2026-12-22': 5.2}, *d3), L=L, tmp=tmp)
    ok(y['state'] == '해제' and '사자' not in s, '들어오니 풀렸던 날이 보임')
    y, s, *_ = play(ty, Y('2026-12-24T09:25', {'2026-12-21': 5.2, '2026-12-22': 4.9}, *d3))
    ok(y['state'] == '발동' and '사자' in s, '앞날이 맞음이어도 그날이 아니면 풀림이 아님')
    ok(CC.released(ty, Y('2026-12-24T09:25', {'2026-12-21': 5.2, '2026-12-22': None, '2026-12-23': 4.9}, *d3))['ok'] is True, '금리가 쉬는 날이면 바로 앞 값')
    ok('빠짐' in CC.released(ty, Y('2026-12-31T09:25', {'2026-12-21': 4.9}, *d3, ('2026-12-24', 510.0), ('2026-12-28', 510.0), ('2026-12-29', 510.0), ('2026-12-30', 510.0)))['now'], '오래 안 들어오면 기다림이 아니라 빠짐')
    # 발표와 묶인 지표 — 발표 전 값으로 풀리지 않음
    pr = {**BUY, 'release_verify': [{'type': 'all', 'of': [{'type': 'released', 'series': 'fred:P', 'period': 'x', 'due': '2026-12-23T22:30'}, BUY['release_verify'][0], {'type': 'ind', 'series': 'fg', 'op': '<=', 'value': 30}]}]}
    fp = I('2026-12-25T07:00', {'2026-12-22': 20.0, '2026-12-24': 60.0}, d22, d23, d24)
    fp.update(rel={'fred:P': {'x': at('2026-12-23T22:31')}}, rel_day={'fred:P': {'x': '2026-12-23'}})
    ok(CC.released(pr, fp)['ok'] is None, '발표 전 지표를 빌려 해제하지 않음')
    pm = {**BUY, 'made': '2026-12-22T10:00+09:00', 'release_verify': [{'type': 'all', 'of': [{'type': 'released', 'series': 'fred:P', 'period': 'x', 'due': '2026-12-23T04:00'}, {'type': 'close', 'ticker': 'AAA', 'op': '<', 'value': 490}]}]}
    slip = {'rel': {'fred:P': {'x': at('2026-12-24T07:00')}}, 'rel_day': {'fred:P': {'x': '2026-12-23'}}}
    ok(CC.released(pm, G('2026-12-25T07:00', ('2026-12-22', 485.0), ('2026-12-23', 495.0), d24, **slip))['ok'] is False, '12/22 15시(동부) 발표가 하루 밀렸으면 12/22 종가는 안 셈')
    slip['rel_day']['fred:P']['x'] = '2026-12-22'
    ok(CC.released(pm, G('2026-12-25T07:00', ('2026-12-22', 485.0), ('2026-12-23', 495.0), d24, **slip))['ok'] is True, '제때 나왔으면 그날 종가부터 셈')
    both = {**BUY, 'release_verify': [*BUY['release_verify'], {'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': '<=', 'value': -5}]}
    ok(CC.released(both, G('2026-12-25T07:00', d22, ('2026-12-23', 495.0), d24))['ok'] is False and CC.released(both, G('2026-12-25T07:00', d22, d23, d24))['ok'] is True, '따로 적은 추정은 지금 값으로, 종가는 되짚어')
    f = G('2026-12-25T07:00', d22, ('2026-12-23', 495.0), d24)
    nw = {**BUY, 'id': 't-new', 'made': '2026-12-23T10:00+09:00'}
    ok(CC.verify({**BUY, 'target': 'AAA·BBB'}, f, [nw])['ok'] is None and CC.verify(BUY, f, [{**nw, 'target': 'BBB'}])['ok'] is True, '대상이 하나라도 겹치면 더 새 판단에 가려짐')
    eps = {'type': 'eps', 'ticker': 'AAA', 'days': 30, 'op': '<=', 'value': -5}
    ok(CC.lint({**HALF, 'target': 'AAA·BBB', 'action': 'acc1 AAA·BBB 30일 하향 -5% 이하면 절반 줄이자', 'label': '', 'cond_role': 'screen', 'verify': [eps]}), '하향만 적어도 두 종목 다')
    # 글의 숫자는 단계를 정한 값으로
    P = {**HALF, 'id': 't-p', 'past_pct': 1, 'say': {'past': '선({lv})보다 {d}% 지남({now}) — 이번엔 쉬고 다음 판단'}}
    h = F('2026-12-22T06:30'); h['bars']['BBB'][-1] = ('2026-12-21', 281.0, None)
    y, s, *_ = play(P, h, live=284.5)
    ok('1.4% 지남(281.00)' in s, f'확정 종가로 지나쳤으면 숫자도 그 종가 {s}')
    # 아스트라 6차 — 마지막 거래일 종가만 늦고 그새 추정이 뒤집힘
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', up, d22))
    y, s, *_ = play(ev, E('2026-12-24T12:00', dn, d22, d23), L=L, tmp=tmp)
    ok(y['state'] == '해제' and '사자' not in s, '마지막 거래일도 그날 적어 둔 추정과 맞춰 봄')
    y, s, L, tmp = play(ev, E('2026-12-24T06:05', up, d22))
    ok(not (y.get('rel_log') or {}).get('days', {}).get('us:2026-12-23'), '마감 직후 확정 전에는 적지 않음')
    # 아스트라 7차 — 적어 둔 '아님'이 지금의 '모름'을 덮지 않음
    y, s, L, tmp = play(ev, E('2026-12-24T07:00', dn, d22, d23))
    r = CC.released(y, E('2026-12-24T12:00', None, d22, d23))
    ok(r['ok'] is None, f'추정 자료가 빠지면 앞서 아님이었어도 모름 {r}')
    y, s, *_ = play(ev, E('2026-12-24T12:00', None, d22, ('2026-12-23', 485.0)), L=L, tmp=tmp)
    ok('사자' not in s.replace('아직 사고팔지', ''), '자료 고장으로 사자가 나가지 않음')
    # since 앞 되짚기 — 그 무렵 빠진 일봉은 상관없음
    sc = {**BUY, 'release_verify': [{**BUY['release_verify'][0], 'since': '2026-12-24'}]}
    ok(CC.released(sc, G('2026-12-25T07:00', d22, d24))['ok'] is False, 'since 앞에 빠진 일봉으로 막히지 않음')
    ok(CC.released(sc, G('2026-12-25T07:00', d22, d23))['ok'] is None, 'since 뒤에 빠진 것은 모름')
    ok(TW.stage_of({'cond': {'type': 'price_below', 'value': 100}, 'past_pct': 10, 'state': '발동'}, {'kind': 'price', 'now': 90.0, 'level': 100.0, 'dist_pct': 10.0})[0] == 'past', '딱 지나침 선이면 지나침')
    # 판단·발표 전에 빠진 일봉 때문에 막히지 않음, 셀 날이 빠졌으면 모름
    f = G('2026-12-25T07:00', d22, ('2026-12-23', 505.0), d24)
    f['bars']['AAA'] = [z for z in f['bars']['AAA'] if z[0] != '2026-12-21']
    nd = lambda n, **k: CC.one({'type': 'close', 'ticker': 'AAA', 'op': '>=', 'value': 500, 'days': n, **k}, {**BUY, 'made': '2026-12-23T10:00+09:00'}, f)['ok']
    ok(nd(2) is True and nd(2, since='2026-12-23') is True, '판단 전 빠진 일봉은 상관없음')
    f['bars']['AAA'] = [z for z in f['bars']['AAA'] if z[0] != '2026-12-23']
    ok(nd(2) is None, '세어야 할 날이 빠졌으면 모름')
    # 딱 −10%
    f = G('2026-12-24T07:00', d22, d23)
    hi = 70.1
    f['bars']['AAA'] = [(d, hi, None) for d in dates(260, '2026-12-23')]
    bad = []
    for k in range(400):
        h = round(hi + k * .37, 2)
        f['bars']['AAA'] = [(d, h, None) for d, _, _ in f['bars']['AAA'][:-1]] + [('2026-12-23', h * .9, None)]
        if CC.one({'type': 'from_high', 'ticker': 'AAA', 'pct': 10}, BUY, f)['ok'] is not True:
            bad.append((h, CC.one({'type': 'from_high', 'ticker': 'AAA', 'pct': 10}, BUY, f)))
    ok(not bad, f'딱 −10%면 닿은 것 {bad[:3]}')
    # 하루 튄 값 — 다음 날이 튀기 전 값에 더 가까우면 오류, 분할은 그 종목만 모름
    sp = {**BUY, 'release_verify': [BUY['release_verify'][0], {'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}]}
    f = G('2026-12-25T07:00', d22, d23, d24); f['bars']['BBB'] += [('2026-12-22', 300.0, None), ('2026-12-23', 150.0, 2.0), ('2026-12-24', 150.0, None)]
    r = CC.released(sp, f)
    ok(r['ok'] is True and '12/23' in r['now'], f'한 종목이 분할돼도 다른 갈래로 풀린 것은 봄 {r}')
    # 장부를 못 읽으면 덮어쓰지 않음
    import book
    d = tempfile.mkdtemp(); L, D = os.path.join(d, 'L'), os.path.join(d, 'D'); accounts(L); os.makedirs(D)
    hp, ap = (os.path.join(L, 'wealth', 'db', z) for z in ('holdings.json', 'accounts.json'))
    open(ap, 'w').write('{깨짐')
    ops = book._paths(D)['ops']; os.makedirs(os.path.dirname(ops), exist_ok=True)
    open(ops, 'w').write(json.dumps({'op': 'ack', 'id': 'x', 'at': '2026-12-22T09:00:00+09:00'}) + '\n')
    was = open(hp).read(); n = book.sync(L, D)[0]
    ok(n == 0 and open(ap).read() == '{깨짐' and open(hp).read() == was and os.path.getsize(ops) > 0, '못 읽은 장부는 그대로, 작업 줄도 그대로')


if __name__ == '__main__':
    main()
    two_closes()
    # 둘째 원천이 늘 같은 값을 주는 세상에서도 모든 장면이 그대로인가
    one_, SAME = CC.one, lambda F: {k: {r[0]: r[1] for r in rows if r[1]} for k, rows in F['bars'].items()}
    CC.one = lambda v, x, F, floor=None: one_(v, x, F if 'alt' in F else {**F, 'alt': SAME(F)}, floor)
    main()
    print(f'두 원천으로 다시 돌려도 같음 — 모두 {N}개 통과')
