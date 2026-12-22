#!/usr/bin/env python3
"""perf.py 시험 — 가짜 장부·가짜 시세로(공개 저장소라 실제 보유 없음). python3 core/wealth/test_perf.py"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import perf as P  # noqa: E402

DAYS = ['2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']


def px():
    return P.Px({'SPY': dict(zip(DAYS, [100, 101, 102, 101, 103])),
                 'AAA': dict(zip(DAYS, [10, 10, 11, 11, 12])),
                 'BBB': dict(zip(DAYS, [50, 50, 50, 55, 55]))})


def test_deposit_not_return():
    # 12/10 장부: AAA 10주, 12/11 장부: AAA 20주(돈 넣고 더 삼) — 12/11 가격 변화 0이면 수익 0
    snaps = [('2026-12-10', {'a1': {'rows': {'AAA': 10}, 'cash': {}, 'cur': {'AAA': 'USD'}}}),
             ('2026-12-11', {'a1': {'rows': {'AAA': 20}, 'cash': {}, 'cur': {'AAA': 'USD'}}})]
    res, start = P.account_returns(snaps, px(), 1400)
    r = dict(res['a1'])
    assert start == '2026-12-10'
    assert abs(r['2026-12-10'] - 0.1) < 1e-9, r      # 10→11
    assert abs(r['2026-12-11']) < 1e-9, r            # 입금이 수익으로 안 잡힘
    assert abs(r['2026-12-14'] - 1 / 11) < 1e-9, r   # 20주 × (11→12)


def test_cash_dilutes():
    snaps = [('2026-12-10', {'a1': {'rows': {'AAA': 10}, 'cash': {'USD': 100}, 'cur': {'AAA': 'USD'}}})]
    res, _ = P.account_returns(snaps, px(), 1400)
    assert abs(dict(res['a1'])['2026-12-10'] - 10 / 200) < 1e-9


def test_one_market_closed():
    """다1 — 한국만 쉬는 12/31: 쉬는 계좌도 분모에. 보합·미수신·현금 계좌·둘 다 휴장도."""
    D = ['2026-12-30', '2026-12-31', '2027-01-04']
    q = P.Px({'AAA': dict(zip(D, [100, 110, 110])), '005930': {D[0]: 1000, D[2]: 1000}, 'KRW=X': {**dict.fromkeys(D, 1000), '2027-01-01': 1000}})
    us = {'rows': {'AAA': 1}, 'cash': {}, 'cur': {'AAA': 'USD'}}           # 10만 원
    kr = {'rows': {'005930': 900}, 'cash': {}, 'cur': {'005930': 'KRW'}}    # 90만 원
    snaps = [(D[0], {'us': us, 'kr': kr})]
    res, _ = P.account_returns(snaps, q, 1000)
    a = dict(res['all'])
    assert abs(a[D[1]] - 0.01) < 1e-9, a           # 전엔 +10%
    assert D[1] not in dict(res['kr'])             # 쉬는 계좌 자기 줄은 안 만듦
    assert a[D[2]] == 0 and dict(res['kr'])[D[2]] == 0   # 정상 보합일은 0%로 남음
    assert '2027-01-01' not in a                   # 둘 다 쉬는 날(환율만 있음)은 줄 없음
    cal = {'us': {'closed': {'2027-01-01': 'x'}}, 'kr': {'closed': {'2026-12-31': 'x', '2027-01-01': 'x'}}}
    assert P.late_days(snaps, q, cal) == {}        # 휴장은 늦음이 아님
    q2 = P.Px({**q.p, '005930': {D[0]: 1000}})     # 1/4 한국 시세가 아직 안 옴
    assert P.late_days(snaps, q2, cal) == {D[2]: ['kr']}
    cash = {'rows': {}, 'cash': {'USD': 100}, 'cur': {}}
    r2, _ = P.account_returns([(D[0], {'us': us, 'c': cash})], q, 1000)
    assert abs(dict(r2['all'])[D[1]] - 0.05) < 1e-9     # 달러 현금만 든 계좌도 달러로 분모에
    # 쉰 시장이 다시 열리는 날은 마지막 종가 대비 전체 변화가 한 번만 잡힘
    q3 = P.Px({**q.p, '005930': {D[0]: 1000, D[2]: 1100}})
    r3, _ = P.account_returns(snaps, q3, 1000)
    assert abs(dict(r3['kr'])[D[2]] - 0.1) < 1e-9


def test_period_same_window():
    us = [f'2026-12-{d:02d}' for d in (7, 8, 9, 10, 11, 14)]
    rows = [(d, 0.0) for d in us[:1]] + [('2026-12-08', 0.1)] + [(d, 0.0) for d in us[2:]] + [('2026-12-12', 0.0)]   # 한국만 연 날 한 줄 더
    assert P.period_table(sorted(rows), '2026-12-14', us)['1w'] == {'pct': 10.0, 'days': 6, 'short': False}   # 12/8부터 — 줄 수로 자르면 0%


def test_mixed_currency_and_late():
    """다1 두 번째(아스트라·dot) — 원화·달러가 섞인 계좌는 줄마다 환산, 봉이 통째로 빠진 날·이력 없는 종목도 미수신, 기간표 경계·잠정 표시."""
    D = ['2026-12-28', '2026-12-29', '2026-12-30']
    q = P.Px({'AAA': dict(zip(D, [100, 110, 110])), '005930': dict(zip(D, [1000, 1000, 1000])), 'KRW=X': dict.fromkeys(D, 1000)})
    mix = {'rows': {'AAA': 1, '005930': 900}, 'cash': {}, 'cur': {'AAA': 'USD', '005930': 'KRW'}}   # 달러 10만 원어치(+10%) + 원화 90만 원어치
    kr = {'rows': {'005930': 900}, 'cash': {}, 'cur': {'005930': 'KRW'}}
    us = {'rows': {'AAA': 1}, 'cash': {}, 'cur': {'AAA': 'USD'}}
    r, _ = P.account_returns([(D[0], {'m': mix})], q, 1000)
    assert abs(dict(r['m'])[D[1]] - 0.01) < 1e-9 and abs(dict(r['all'])[D[1]] - 0.01) < 1e-9, r   # 전엔 0.0011%
    r, _ = P.account_returns([(D[0], {'m': mix, 'kr': kr})], q, 1000)
    assert abs(dict(r['all'])[D[1]] - 10000 / 1900000) < 1e-9, r
    r, _ = P.account_returns([(D[0], {'c': {'rows': {'AAA': 1}, 'cash': {'KRW': 900000}, 'cur': {'AAA': 'USD'}}})], q, 1000)
    assert abs(dict(r['c'])[D[1]] - 0.01) < 1e-9, r                                    # 달러 종목 + 원화 현금
    r, _ = P.account_returns([(D[0], {'c': {'rows': {'AAA': 1}, 'cash': {'KRW': 450000, 'USD': 450}, 'cur': {'AAA': 'USD'}}})], q, 1000)
    assert abs(dict(r['c'])[D[1]] - 0.01) < 1e-9, r                                    # 현금 두 통화
    a1, _ = P.account_returns([(D[0], {'us': us})], q, 1000)
    a2, _ = P.account_returns([(D[0], {'us': us})], q, 1400)
    assert a1['us'] == a2['us']                                                        # 한 통화 계좌는 환율과 무관(옛 값 그대로)
    cal = {'years': [2026, 2027], 'us': {'closed': {'2026-12-25': 'x'}}, 'kr': {'closed': {'2026-12-25': 'x'}}}
    new = {'rows': {'NEW': 1}, 'cash': {}, 'cur': {'NEW': 'USD'}}
    assert P.late_days([(D[0], {'us': us, 'n': new})], q, cal) == {d: ['n'] for d in D}      # 이력이 통째로 없는 종목
    q2 = P.Px({'AAA': {D[0]: 100, D[2]: 110}, '005930': {D[0]: 1000, D[2]: 1000}, 'SPY': dict(zip(D, [1, 1, 1]))})
    assert P.late_days([(D[0], {'us': us, 'kr': kr})], q2, cal) == {D[1]: ['us', 'kr']}      # 보유 종목 봉이 모두 빠진 날
    assert D[1] not in dict(P.account_returns([(D[0], {'us': us, 'kr': kr})], q2, 1000)[0]['all'])   # 그날 수익률 줄은 없음
    cal['us']['closed']['2026-01-01'] = 'x'
    assert P.late_days([('2025-12-30', {'us': us})], P.Px({'AAA': {'2025-12-30': 1, '2026-01-02': 1}}), cal) == {}   # 달력에 없는 해(2025-12-31 봉 없음)는 휴장을 몰라 판정 안 함
    # 기간표: SPY n일과 같은 구간 = (n+1번째 앞 미국 종가, 마지막 미국 종가]
    U = ['2026-12-24', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-04']
    z = [(d, 0.0) for d in U]
    T = lambda rows, late=(): P.period_table(sorted(rows), '2027-01-05', U, late)['1w']   # noqa: E731
    assert T(z + [('2026-12-25', 0.1)]) == {'pct': 10.0, 'days': 6, 'short': False}     # 창 첫 미국 거래일 직전 한국 단독일은 든다(전엔 빠짐)
    assert T(z + [('2026-12-24', 0.1)][1:] + [('2026-12-23', 0.1)])['pct'] == 0.0        # 12/24 종가 이전은 안 든다
    assert T([(d, 0.1 if d == U[0] else 0.0) for d in U])['pct'] == 0.0                  # 경계일(12/24) 자신의 수익률도 안 든다
    assert T(z + [('2027-01-05', 0.1)]) == {'pct': 0.0, 'days': 5, 'short': False}      # 미국 마지막 거래일 뒤는 안 든다(전엔 듦)
    assert T([(d, 0.01) for d in U[-3:]] + [('2027-01-02', 0.0), ('2027-01-03', 0.0)])['short'] is True   # 줄 5개여도 미국 거래일 3일치면 short
    assert T(z[1:])['short'] is False and T(z[2:])['short'] is True
    assert P.period_table(z, '2027-01-05', U[-5:])['1w']['short'] is True                # 미국 거래일이 n+1개가 안 되면 short
    assert T(z, {'2026-12-29'}).get('late') is True and 'late' not in T(z, {'2026-12-24'})   # 잠정 날이 구간 안일 때만
    assert P.period_table(z, '2027-01-05', U, {'2026-12-24'})['all'].get('late') is True


def test_late_cap_and_short_since():
    """다1 세 번째(아스트라) — 잠정 날은 기준일까지만, 기간표의 잠정은 날짜 경계로(줄 없는 날도), short는 지금 이어진 보유가 시작된 날로."""
    D = ['2026-12-28', '2026-12-29', '2026-12-30']
    cal = {'years': [2026, 2027], 'us': {'closed': {'2027-01-01': 'x'}}, 'kr': {'closed': {'2026-12-31': 'x', '2027-01-01': 'x'}}}
    us = {'rows': {'AAA': 1}, 'cash': {}, 'cur': {'AAA': 'USD'}}
    kr = {'rows': {'005930': 900}, 'cash': {}, 'cur': {'005930': 'KRW'}}
    q = P.Px({'AAA': dict(zip(D, [100, 110, 110])), 'SPY': {**dict(zip(D, [1, 1, 1])), '2027-01-08': 1}})   # 기준일 뒤 날짜가 찍힌 봉 하나
    assert P.late_days([(D[0], {'us': us})], q, cal, D[2]) == {}                       # 전엔 12/31~1/8 평일 6일이 모두 잠정
    assert sorted(P.late_days([(D[0], {'us': us})], q, cal, '2027-01-05')) == ['2026-12-31', '2027-01-04', '2027-01-05']   # 기준일까지는 그대로 잡음
    assert len(P.late_days([(D[0], {'us': us})], q, cal)) == 6                         # 기준일을 안 주면 예전대로
    U = ['2026-12-24', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-04']
    gap = [(d, 0.0) for d in U if d != '2026-12-29']                                   # 12/29는 보유 봉이 모두 빠져 수익률 줄이 없음
    t = P.period_table(gap, '2027-01-05', U, {'2026-12-29'})
    assert t['1w'].get('late') is True and t['all'].get('late') is True and 'late' not in t['ytd'], t   # 전엔 어느 칸에도 표시 없음
    assert 'late' not in P.period_table(gap, '2027-01-05', U, {'2026-12-24'})['1w']    # 경계일(앞 끝)은 구간 밖
    assert 'late' not in P.period_table(gap, '2027-01-05', U, {'2027-01-05'})['1w']    # 마지막 미국 거래일 뒤도 구간 밖
    assert P.period_table(gap, '2027-01-05', None, {'2026-12-29'})['1w'].get('late') is True   # 미국 거래일 목록 없이 줄 수로 자를 때도 날짜로
    # short: 1월에 줄이 있었지만 비었다가 12/30에 다시 채운 계좌
    back = [('2026-01-05', 0.0), ('2026-01-06', 0.0), ('2026-12-30', 0.01), ('2026-12-31', 0.0), ('2027-01-04', 0.0)]
    snaps = [('2026-01-05', {'x': us, 'k': kr}), ('2026-01-07', {'x': {'rows': {}, 'cash': {}, 'cur': {}}, 'k': kr}), ('2026-06-01', {}), ('2026-12-30', {'x': us, 'k': kr})]
    hs = P.held_since(snaps)
    assert hs == {'x': '2026-12-30', 'k': '2026-01-05', 'all': '2026-01-05'}, hs     # 못 읽은 장(빈 dict) 하나로는 끊기지 않음
    assert P.period_table(back, '2027-01-05', U)['1w']['short'] is False              # since 없이는 예전대로(첫 줄 날짜)
    assert P.period_table(back, '2027-01-05', U, (), hs['x'])['1w'] == {'pct': 1.0, 'days': 3, 'short': True}   # 전엔 short False
    assert P.held_since([('2026-01-05', {'c': {'rows': {}, 'cash': {'KRW': 100}, 'cur': {}}})]) == {'c': '2026-01-05', 'all': '2026-01-05'}   # 현금만 든 계좌도 이어진 이력
    # 이어진 원화 계좌는 한국만 쉰 날(12/31)이 구간 첫 미국 거래일이어도 short가 붙지 않는다
    U2 = U[1:] + ['2027-01-05', '2027-01-06', '2027-01-07']
    rk = [(d, 0.0) for d in ['2026-12-01'] + U2 if d != '2026-12-31']
    assert P.period_table(rk, '2027-01-08', U2, (), hs['k'])['1w'] == {'pct': 0.0, 'days': 4, 'short': False}
    # 네 번째(아스트라) — 12/30부터 든 원화 계좌: 구간 첫 미국 거래일 12/31은 한국이 쉬어 첫 줄이 1/2(1/4)여도 이력은 있다
    new = rk[-4:]
    assert new[0][0] == '2027-01-04' and U2[-5] == '2026-12-31'
    assert P.period_table(new, '2027-01-08', U2, (), '2026-12-30')['1w']['short'] is False   # 전엔 첫 줄 날짜 때문에 True
    assert P.period_table(new, '2027-01-08', U2, (), '2026-12-31')['1w']['short'] is False and P.period_table(new, '2027-01-08', U2, (), '2027-01-01')['1w']['short'] is True
    assert P.period_table(new, '2027-01-08', U2)['1w']['short'] is True                      # since가 없는 지수·추천은 첫 줄 날짜로


def test_trade_day_after_close():
    us = DAYS
    assert P.trade_day('2026-12-10T18:05+09:00', us) == '2026-12-10'   # 한국 저녁 → 그날 밤 미국장 종가
    assert P.trade_day('2026-12-11T10:48+09:00', us) == '2026-12-11'   # 한국 낮(12/10 장 끝난 뒤) → 다음 미국 거래일
    assert P.trade_day('2026-12-15T10:00+09:00', us) is None            # 시세 아직 없음 → 대기


def test_port_switch_and_picks():
    p = px()
    ev = [{'at': '2026-12-08T20:00+09:00', 'weights': {'AAA': 0.5, 'BBB': 0.5}, 'ref': 'j1'},
          {'at': '2026-12-10T20:00+09:00', 'weights': {'BBB': 1.0}, 'ref': 'j2'}]
    rows, trades, _, pend = P.run_port(ev, p, DAYS, DAYS[-1])
    nav = {r['date']: r['nav'] for r in rows}
    assert nav['2026-12-08'] == 100 and abs(nav['2026-12-10'] - 105) < 1e-6, nav   # AAA +10% 반
    assert abs(nav['2026-12-11'] - 105 * 1.1) < 1e-6, nav                          # 12/10 종가에 BBB로 갈아탐
    assert [t['kind'] for t in trades] == ['switch', 'switch'] and not pend
    pk = [{'at': '2026-12-08T20:00+09:00', 'action': {'action': 'buy', 'ticker': 'AAA', 'weight': None}, 'ref': 'q1'},
          {'at': '2026-12-10T20:00+09:00', 'action': {'action': 'sell', 'ticker': 'AAA'}, 'ref': 'q2'}]
    rows, trades, lines, _ = P.run_port(pk, p, DAYS, DAYS[-1])
    assert abs(rows[-1]['nav'] - 110) < 1e-6 and lines[0]['ret'] == 10.0 and lines[0]['spy'] == 2.0, (rows, lines)


def test_run_on_fake_ledger():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'wealth', 'db', 'daily'))
    os.makedirs(os.path.join(d, 'wealth', 'judgments', 'all'))
    json.dump({'date': '2026-12-10', 'accounts': {'a1': {'holdings': [{'ticker': 'AAA', 'qty': 1, 'cur': 'USD'}]}}},
              open(os.path.join(d, 'wealth', 'db', 'daily', '2026-12-10.json'), 'w'))
    json.dump({'at': '2026-12-09T18:05+09:00', 'model_ports': [{'direction': '바벨', 'holdings': [{'ticker': 'BBB', 'weight': 100}]}]},
              open(os.path.join(d, 'wealth', 'judgments', 'all', '20261209-1805.json'), 'w'))
    orig = P.load_prices
    P.load_prices = lambda hub, t, since=None, fetch=True: px().p
    try:
        s, m = P.run(d, HERE, fetch=False, today='2026-12-14')
    finally:
        P.load_prices = orig
    assert 'blank-all-barbell' in m['ports'] and s['curves']['all'] and s['line'].startswith('이번 달 나')
    assert os.path.exists(os.path.join(d, 'wealth', 'score', 'daily.jsonl'))


def test_decisions_from_actions():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'wealth'))
    json.dump({'triggers': [{'id': 't1', 'target': 'AAA', 'side': 'buy'}]}, open(os.path.join(d, 'wealth', 'triggers.json'), 'w'))
    with open(os.path.join(d, 'wealth', 'actions.jsonl'), 'w') as f:
        f.write(json.dumps({'trigger': 't1', 'choice': 'done', 'at': '2026-12-07T20:00+09:00'}) + '\n')
        f.write(json.dumps({'trigger': 't1', 'choice': 'later', 'at': '2026-12-07T20:00+09:00'}) + '\n')
    days = DAYS[:1] + ['2026-12-%02d' % i for i in range(9, 20)]
    p = P.Px({'SPY': {k: 100 for k in days}, 'AAA': {k: (10 if k == days[0] else 11) for k in days}})
    r = P.decisions(d, p, days)
    assert len(r) == 1 and r[0]['did'] and abs(r[0]['h']['5'] - 10) < 1e-9, r


def test_compare_doc():
    """추천 수익률 비교 — 지금 판 방향만, 종목은 포트 체결일부터, 시세 없음은 빠진 것, SPY·QQQ는 같은 날짜 줄."""
    p = P.Px({**px().p, 'QQQ': dict(zip(DAYS, [200, 202, 204, 206, 210]))})
    ev = [{'at': '2026-12-09T20:00+09:00', 'weights': {'AAA': 0.5, 'ZZZ': 0.5}, 'ref': 'j1'}]
    rows, trades, _, _ = P.run_port(ev, p, DAYS, DAYS[-1])
    old_rows, _, _, _ = P.run_port([{'at': '2026-12-08T20:00+09:00', 'weights': {'BBB': 1.0}, 'ref': 'j0'}], p, DAYS, DAYS[-1])
    j = {'at': '2026-12-09T20:00+09:00', 'model_ports': [{'direction': '공격', 'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'ZZZ', 'weight': 50}]}],
         'picks': [{'direction': '공격', 'title': '공격'}, {'title': '하나', 'ticker': 'BBB'}]}
    c = P.compare_doc('/nonexistent', {'blank-all-atk2': rows, 'blank-all-barbell': old_rows}, {'blank-all-atk2': trades}, [],
                      p, DAYS, DAYS[-1], '2026-12-14', judgment=j)
    ids = {it['id']: it for it in c['items']}
    assert 'blank-all-barbell' not in ids, ids.keys()            # 지금 판에 없는 방향은 뺌
    assert ids['blank-all-atk2']['start'] == '2026-12-09' and ids['blank-all-atk2']['v'][0] == 100
    assert ids['AAA']['start'] == '2026-12-09' and ids['AAA']['v'][-1] == 120.0, ids['AAA']   # 10 → 12
    assert ids['BBB']['start'] == '2026-12-09'                   # 추천 줄 ticker = 판단 시각 뒤 첫 종가
    assert ids['SPY']['i0'] == 0 and ids['QQQ']['v'][-1] == 105.0
    assert any(m['id'] == 'ZZZ' and '시세 없음' in m['why'] for m in c['missing']), c['missing']
    assert c['asof'] == '2026-12-14' and c['next_close'] and c['dates'][0] == DAYS[0]
    BS = DAYS.index('2026-12-09')
    assert ids['AAA']['i0'] == BS
    assert '새 구성' not in ids['blank-all-atk2']['name']
    # 새 판이 장 마감 전에 나옴 — 새 종목은 체결 대기, 포트 이름에 표시, 빠진 종목(ZZZ)은 목록에서 빠짐
    j2 = {**j, 'model_ports': [{'direction': '공격', 'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'NEW', 'weight': 50}]}]}
    c2 = P.compare_doc('/nonexistent', {'blank-all-atk2': rows}, {'blank-all-atk2': trades}, [], p, DAYS, DAYS[-1], '2026-12-14', judgment=j2)
    ids2 = {it['id']: it for it in c2['items']}
    assert '새 구성' in ids2['blank-all-atk2']['name'] and 'AAA' in ids2
    assert any(m['id'] == 'NEW' and '기다림' in m['why'] for m in c2['missing']) and not any(m['id'] == 'ZZZ' for m in c2['missing'])


def test_compare_live_basis():
    """12/15 — 화면이 장중 값을 얹을 바탕: 포트는 기준일 종가 비중(lw, 현금 몫 1−합)·종가(lp), 종목·지수는 {자기: 1}."""
    p = P.Px({**px().p, 'QQQ': dict(zip(DAYS, [200, 202, 204, 206, 210]))})
    ev = [{'at': '2026-12-09T20:00+09:00', 'weights': {'AAA': 0.5, 'BBB': 0.3}, 'ref': 'j1'}]
    st = {}
    rows, trades, _, _ = P.run_port(ev, p, DAYS, DAYS[-1], state_out=st)
    assert st['day'] == DAYS[-1] and abs(st['val'] - rows[-1]['nav']) < 1e-3, st
    j = {'at': '2026-12-09T20:00+09:00', 'model_ports': [{'direction': '공격', 'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'BBB', 'weight': 30}]}]}
    c = P.compare_doc('/nonexistent', {'blank-all-atk2': rows}, {'blank-all-atk2': trades}, [], p, DAYS, DAYS[-1], '2026-12-14',
                      judgment=j, states={'blank-all-atk2': st})
    ids = {it['id']: it for it in c['items']}
    pt = ids['blank-all-atk2']
    assert set(pt['lw']) == {'AAA', 'BBB'} and 0.7 < sum(pt['lw'].values()) < 0.9, pt.get('lw')   # 현금 20% 남짓
    val = P.Px.at(p, 'AAA', DAYS[-1])
    assert pt['lp']['AAA'] == round(val, 4)
    assert ids['SPY']['lw'] == {'SPY': 1.0} and ids['SPY']['lp']['SPY']
    # 재생: 지금 값 = 기준일 종가면 오늘 점 = 끝값
    k = sum(w * 1.0 for w in pt['lw'].values()) + (1 - sum(pt['lw'].values()))
    assert abs(k - 1) < 1e-9


if __name__ == '__main__':
    n = 0
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            n += 1
    print(f'perf 시험 {n}개 통과')
