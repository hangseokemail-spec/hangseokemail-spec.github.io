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
