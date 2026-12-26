#!/usr/bin/env python3
"""판정 엔진 경계 사례 시험 — 동시 충족·등호·결측·휴장·중복 발동 (execution_spec '서버 판정 코드에 30개 경계 사례 시험 필수').

    python3 core/criteria/engine/test_judge.py      # 전부 통과면 끝 코드 0
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge as J  # noqa: E402
import port_v2 as P  # noqa: E402
import fixtures as FX  # noqa: E402

VER = os.path.join(J.HUB, 'core', 'criteria', 'versions')
V1 = os.path.join(VER, '2026-12-council.json')      # 옛 기준판(시험용으로 고정)
V2 = os.path.join(VER, '2026-12-v2.json')           # 포트 v2 A안(석스님 12/20 11:16)

_TMP = tempfile.TemporaryDirectory()
FPX = FX.unpack(_TMP.name)                         # 12/18까지 얼린 시세 — c34·c38이 실제 자료 수정에 안 깨지게(12/22)
NAN = float('nan')
CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def flat(n, v=100.0):
    return [float(v)] * n


# ---- 출구(t 종가 <= t−10 × 0.97)
@case
def c01_exit_equal_boundary():
    c = flat(11); c[10] = 97.0
    assert J.exit_hit(c, 10) is True, '등호(정확히 −3%)는 출구'


@case
def c02_exit_just_above():
    c = flat(11); c[10] = 97.01
    assert J.exit_hit(c, 10) is False


@case
def c03_exit_short_history():
    c = flat(9)
    assert J.exit_hit(c, 8) is None, '10일 자료 없으면 보류'


@case
def c04_exit_missing_today():
    c = flat(11); c[10] = NAN
    assert J.exit_hit(c, 10) is None


@case
def c05_exit_missing_t10():
    c = flat(11); c[0] = NAN
    assert J.exit_hit(c, 10) is None


# ---- 다시 들기(t 종가 > max(t−20 … t−1))
@case
def c06_reenter_equal_is_not():
    c = flat(21); c[20] = 100.0
    assert J.reenter_hit(c, 20) is False, '같으면 돌파 아님(엄격히 큼)'


@case
def c07_reenter_above():
    c = flat(21); c[20] = 100.01
    assert J.reenter_hit(c, 20) is True


@case
def c08_reenter_window_excludes_today_and_t21():
    c = flat(22); c[0] = 200.0; c[21] = 100.5   # t−21은 창 밖
    assert J.reenter_hit(c, 21) is True


@case
def c09_reenter_missing_in_window():
    c = flat(21); c[5] = NAN; c[20] = 101
    assert J.reenter_hit(c, 20) is None


# ---- 상태 기계
@case
def c10_exit_then_reenter_sequence():
    c = flat(40); c[10] = 96.0
    for i in range(11, 31): c[i] = 96.0
    c[31] = 100.5   # 20일 최고(100 — 0~10일 쪽은 창 밖) 위
    for i in range(32, 40): c[i] = 100.5
    st, last = J.run_exit(c, 39)
    assert st[9] == 'hold' and st[10] == 'out' and st[30] == 'out' and st[31] == 'hold', st
    assert last == (31, 'reenter')


@case
def c11_exit_and_reenter_mutually_exclusive():
    # t 종가가 20일 최고보다 크면 t−10 종가보다도 크므로 출구가 같은 날 참일 수 없다
    import random
    rnd = random.Random(7)
    for _ in range(300):
        c = [100 * (1 + rnd.uniform(-.05, .05)) for _ in range(25)]
        e, r = J.exit_hit(c, 24), J.reenter_hit(c, 24)
        assert not (e and r)


@case
def c12_no_double_exit_while_out():
    c = flat(30); c[10] = 96.0
    for i in range(11, 30): c[i] = 90.0 - i * 0.1   # 계속 빠짐 — 출구 신호가 다시 나도 상태는 out 하나
    st, last = J.run_exit(c, 29)
    assert st.count('out') == 20 and last == (10, 'exit'), (st, last)


@case
def c13_missing_day_keeps_state():
    c = flat(15); c[10] = 96.0; c[12] = NAN
    st, _ = J.run_exit(c, 14)
    assert st[12] == 'out'


@case
def c14_reenter_needs_out_state():
    c = flat(25); c[24] = 110
    st, last = J.run_exit(c, 24)
    assert st[-1] == 'hold' and last is None


# ---- 이동평균·경보
@case
def c15_sma_missing_returns_nan():
    c = flat(200); c[50] = NAN
    assert J.isnan(J.sma(c, 200, 199))


@case
def c16_semis_rs_boundary():
    smh = flat(11); spy = flat(11); smh[10] = 96.0
    assert abs(J.ratio_chg(smh, spy, 10) - (-0.04)) < 1e-12


@case
def c17_def_rot_boundary():
    xlp = flat(11); xlu = flat(11); spy = flat(11); xlp[10] = 102.0; xlu[10] = 102.0
    assert abs(J.def_rot(xlp, xlu, spy, 10) - 0.02) < 1e-12


@case
def c18_stage_score_counts_true_only():
    assert J.stage_score({'a': True, 'b': None, 'c': False, 'd': True}) == 2


@case
def c19_stage_release_needs_3_calm_days():
    assert J.run_stage([2, 1, 1]) is True
    assert J.run_stage([2, 1, 1, 1]) is False
    assert J.run_stage([2, 1, 2, 1, 1]) is True, '중간에 다시 2면 세기 처음부터'


@case
def c20_stage_threshold_equal():
    assert J.run_stage([0, 0, 2]) is True and J.run_stage([1, 1, 1]) is False


# ---- 주문 고르기(우선순위·크기 규칙)
@case
def c21_priority_same_asset():
    o, h = J.choose_orders([{'prio': 3, 'asset': 'SMH', 'act': '다시 들기', 'size': 1.0}, {'prio': 1, 'asset': 'SMH', 'act': '덜기', 'size': 1.0}], {})
    assert [x['act'] for x in o] == ['덜기'] and len(h) == 1


@case
def c22_stage1_blocks_tactical_not_safety():
    cands = [{'prio': 4, 'asset': '테마:x', 'act': '반등', 'size': 1.0, 'fund': ['QQQ']}, {'prio': 3, 'asset': 'QQQ', 'act': '다시 들기', 'size': 1.0}]
    o, h = J.choose_orders(cands, {'stage1': True})
    assert [x['asset'] for x in o] == ['QQQ'] and h[0]['why'].startswith('1단')


@case
def c23_freeze_blocks_reentry_of_that_asset():
    o, h = J.choose_orders([{'prio': 3, 'asset': 'ANT', 'act': '다시 들기', 'size': 0.5}, {'prio': 3, 'asset': 'QQQ', 'act': '다시 들기', 'size': 1.0}], {'freeze': {'ANT'}})
    assert [x['asset'] for x in o] == ['QQQ'] and h[0]['why'] == '달력 멈춤'


@case
def c24_freeze_does_not_block_exit():
    o, _ = J.choose_orders([{'prio': 1, 'asset': 'ANT', 'act': '절반 덜기', 'size': 0.5}], {'freeze': {'ANT'}})
    assert len(o) == 1


@case
def c25_funding_asset_exits_same_day():
    cands = [{'prio': 1, 'asset': 'QQQ', 'act': '덜기', 'size': 1.0}, {'prio': 4, 'asset': '테마:x', 'act': '반등', 'size': 1.0, 'fund': ['QQQ', 'SPY']}]
    o, h = J.choose_orders(cands, {})
    assert [x['asset'] for x in o] == ['QQQ'] and h[0]['why'].startswith('재원')


@case
def c26_sizing_rule_rejects_thirds():
    try:
        J.choose_orders([{'prio': 4, 'asset': 'X', 'act': '1/3', 'size': 1 / 3}], {})
    except ValueError:
        return
    raise AssertionError('1/3 크기를 받아들임')


@case
def c27_deterministic_order():
    a = [{'prio': 3, 'asset': 'SMH', 'act': '다시 들기', 'size': 0.5}, {'prio': 3, 'asset': 'QQQ', 'act': '다시 들기', 'size': 1.0}]
    o1, _ = J.choose_orders(a, {}); o2, _ = J.choose_orders(list(reversed(a)), {})
    assert o1 == o2 and [x['asset'] for x in o1] == ['QQQ', 'SMH']


# ---- 휴장·달력 멈춤
@case
def c28_freeze_window_skips_holiday_and_weekend():
    closed = {'2027-01-01'}
    a, b = J.freeze_window('2027-01-05', closed)   # 화요일. −3거래일: 1/4(월)·12/31(목)·12/30(수) — 1/1 휴장·주말 뺌
    assert a == dt.date(2026, 12, 30) and b == dt.date(2027, 1, 7), (a, b)


@case
def c29_freeze_unlock_on_weekend_rolls_forward():
    a, b = J.freeze_window(dt.date(2027, 1, 2), set())   # 토요일 → 다음 거래일 1/4 기준
    assert a == dt.date(2026, 12, 29) and b == dt.date(2027, 1, 6), (a, b)


@case
def c30_in_freeze_edges():
    closed = {'2027-01-01'}
    assert J.in_freeze(dt.date(2026, 12, 30), ['2027-01-05'], closed) == '2027-01-05'
    assert J.in_freeze(dt.date(2026, 12, 29), ['2027-01-05'], closed) is None
    assert J.in_freeze(dt.date(2027, 1, 8), ['2027-01-05'], closed) is None


# ---- 고변동 신규주·감지기·모델 몫·실제 자료
@case
def c31_highvol_exit_boundary_and_layer():
    dates = [dt.date(2026, 11, 19) + dt.timedelta(days=i) for i in range(12)]
    cfg = {'layers': {'1층 생존선': 83.0, '2층 추세선': 113.0, '3층 과열 되돌림': 137.5}, 'unlock': ['2027-01-05']}
    c = [150.0] * 12; c[11] = 150.0 * 0.89
    o = J.highvol_state(c, dates, 11, cfg, set())
    assert o['출구'] is True and o['끝'] is False
    c[11] = 112.9
    assert J.highvol_state(c, dates, 11, cfg, set())['출구'] is True
    c[11] = 82.0
    assert J.highvol_state(c, dates, 11, cfg, set())['끝'] is True


@case
def c32_rebound_needs_drawdown():
    idx = [100.0 * (1.001 ** i) for i in range(80)]; r = [NAN] + [idx[i] / idx[i - 1] - 1 for i in range(1, 80)]
    assert J.rebound_fire(idx, r, 79) is False


@case
def c33_model_weights_sum_one():
    for qs in ('hold', 'out'):
        for ss in ('hold', 'out'):
            for b in (True, False):
                for a4 in ('bond', 'defensive'):
                    w = J.model_weights({'QQQ': {'상태': qs}, 'SMH': {'상태': ss, '200일선 아래': b}, '_a4': a4})
                    assert abs(sum(w.values()) - 1) < 1e-3, w


@case
def c34_real_data_deterministic_and_known_day():
    s1 = J.judge('2026-12-18', px=FPX, cur_path=V1); s2 = J.judge('2026-12-18', px=FPX, cur_path=V1)
    assert s1['sig'] == s2['sig'] and s1['주문'] == s2['주문']
    acts = [(o['asset'], o['act'], o['size']) for o in s1['주문']]
    assert ('QQQ', '다시 들기', 1.0) in acts and ('SMH', '다시 들기', 0.5) in acts, acts   # final.md 3절 '남은 일은 다시 들기(SMH 반 몫)'
    s0 = J.judge('2026-12-17', px=FPX, cur_path=V1)
    assert s0['안전층']['QQQ']['상태'] == 'out' and s0['안전층']['SMH']['상태'] == 'out'



# ---- 포트 v2(A안 축80·회전3) — 축 단계·회전 유지/교체·주 마지막 거래일·과거 시험 재현
@case
def c35_v2_axis_levels():
    assert P.axis_level(101, 100, 0.0, 0.05) == 1.0, '200일선 위면 전부(12개월 상관없음)'
    assert P.axis_level(100, 100, 0.10, 0.05) == 0.5, '200일선과 같으면 위가 아님 → 12개월 > 단기채면 절반'
    assert P.axis_level(99, 100, 0.05, 0.05) == 0.0, '12개월 = 단기채는 0(등호는 아래 단계)'
    assert P.axis_level(99, NAN, 0.3, 0.05) == 0.0, '200일선 없으면 0'


@case
def c36_v2_rotation_keep_and_swap():
    ranked = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
    up = set(ranked)
    assert P.pick_rotation(['F', 'C', 'E'], ranked, up, 3, 6) == ['F', 'C', 'E'], '6위 안이면 유지(1·2위가 비어도)'
    assert P.pick_rotation(['G', 'C', 'E'], ranked, up, 3, 6) == ['C', 'E', 'A'], '7위는 전부 교체 → 1위'
    assert P.pick_rotation(['C', 'E', 'D'], ranked, up - {'E'}, 3, 6) == ['C', 'D', 'A'], '200일선 아래면 교체'
    assert P.pick_rotation([], ['A', 'B'], {'A'}, 3, 6) == ['A'], '자격 모자라면 빈자리(BIL)'


@case
def c37_v2_week_last_day_holidays():
    closed = {'2026-12-25', '2027-01-01'}
    assert P.is_week_last(dt.date(2026, 12, 18), closed) is True
    assert P.is_week_last(dt.date(2026, 12, 23), closed) is False
    assert P.is_week_last(dt.date(2026, 12, 24), closed) is True, '12/25 휴장 → 목요일이 점검일'
    assert P.is_week_last(dt.date(2026, 12, 31), closed) is True


@case
def c38_v2_reproduces_council_and_orders():
    s = J.judge('2026-12-18', px=FPX, cur_path=V2)
    v = s['v2']
    assert s['v'] == 2 and v['점검일'] is True
    w = v['모델 몫']['규칙']
    assert sorted(w) == ['QQQ', 'SMH', 'USMV', 'XLP', 'XLV'] and all(abs(x - 0.2) < 1e-3 for x in w.values()), w   # final.md 3절
    acts = [(o['kind'], o['asset'], o['act']) for o in s['주문']]
    assert ('축', 'QQQ', '들기') in acts, acts
    assert all(o['size'] in (1.0, 0.5) for o in s['주문']), s['주문']
    s2 = J.judge('2026-12-17', px=FPX, cur_path=V2)
    assert s2['v2']['점검일'] is False and s2['주문'] == [], '주중엔 주문 없음'


@case
def c39_v2_survives_v1_failure():
    good = J.judge('2026-12-18', px=FPX, cur_path=V2)
    keep = J.judge_v1
    def boom(*a, **k):
        raise KeyError('trend_end_prob')
    J.judge_v1 = boom
    try:
        s = J.judge('2026-12-18', px=FPX, cur_path=V2)
    finally:
        J.judge_v1 = keep
    assert s['sig'] == good['sig'] and s['주문'] == good['주문'] and s['asof'] == good['asof'] and s['체결일'] == good['체결일'], 'v1이 죽어도 v2 주문은 같음'
    assert 'KeyError' in s['참고 v1']['오류'] and '계산 실패' in J.order_sheet(s, {'v': 1}) and '계산 실패' not in J.order_sheet(good, {'v': 1})


@case
def c40_v2_trip_line_on_every_sheet():
    s = J.judge('2026-12-18', px=FPX, cur_path=V2)
    k = next(x for x in s['v2']['틀릴 조건'] if x.startswith('②'))
    for orders in (s['v2']['주문'], []):
        for trans in (True, False):
            t = dict(s, v2=dict(s['v2'], 주문=orders))
            assert '틀릴 조건 켜짐' not in P.order_sheet(t, trans)
            t['v2']['틀릴 조건'] = dict(s['v2']['틀릴 조건'], **{k: True})
            assert P.order_sheet(t, trans).count('틀릴 조건 켜짐: ②') == 1, (bool(orders), trans)


@case
def c41_v2_next_check_and_calendar_end():
    c = {'2026-12-25', '2027-01-01', '2027-12-24'}
    assert P.next_check(dt.date(2026, 12, 18), c) == (dt.date(2026, 12, 24), 4), '점검일이면 그다음 점검일'
    assert P.next_check(dt.date(2026, 12, 22), c) == (dt.date(2026, 12, 24), 2)
    assert P.next_check(dt.date(2027, 12, 31), c) == (None, None) and P.next_check(dt.date(2026, 12, 18), set()) == (None, None), '달력 밖은 지어내지 않음'
    a = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']['축']
    assert (a['SMH']['덜기선'], a['QQQ']['덜기선'], a['SMH']['덜기선 점검일']) == (376.59, 642.96, '2026-12-24'), a


@case
def c42_v2_live_drawdown_and_history():
    m = P.Model.__new__(P.Model)
    m.D = [dt.date(2026, 12, 18), dt.date(2026, 12, 21), dt.date(2026, 12, 22), dt.date(2026, 12, 23), dt.date(2026, 12, 24)]
    m.N, m.rets = 5, np.array([0, -0.5, -0.31, 0.0, 0.0])
    m.BEAR = np.array([False, False, False, True, True])
    x = m.live()
    assert abs(x['낙폭'] + 0.31) < 1e-9, '시작일(12/21)까지의 수익은 안 셈'
    assert [h['날'] for h in x['이력']] == ['2026-12-22'], '대세 하락으로 바뀌어도 이력은 남음'
    assert m.live('2027-01-04') == {'낙폭': None, '고점일': None, '이력': []}
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    assert v['틀릴 조건']['실전 시작 뒤 모델 낙폭 %'] is None and P.trips_on(v) == [] and '미정' in P.dd_text(v)


@case
def c42b_v2_trip1_uses_live_peak():
    """12/24 석스님 — ①은 실전 시작 뒤 고점부터. 전체 고점 −30%로는 안 켜지고, 실전 값이 없으면 전체 고점으로."""
    keep, stats = P.Model.live, P.Model.stats
    k = '① 대세 하락 아닌데 −30% 이하'
    try:
        P.Model.stats = lambda m: (-0.44, *stats(m)[1:])
        for lv, on in ((-0.29, False), (-0.30, True), (None, True)):
            P.Model.live = lambda m, lv=lv: {'낙폭': lv, '고점일': None, '이력': []}
            x = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']['틀릴 조건']
            assert x[k] is on and x['모델 고점 대비 %'] == -44.0, (lv, x)
    finally:
        P.Model.live, P.Model.stats = keep, stats


@case
def c43_v2_dividend_edges():
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    e = v['경계']
    assert e['빈자리'] == 0 and e['신규'] is None and sorted(e['유지 확정']) == ['USMV', 'XLP', 'XLV'], e
    keep = P.load
    P.load = lambda t, px=None: ({}, {dt.date(2026, m, 1): 1 for m in (3, 6, 9)})   # 배당 3개 — 전엔 간격 0이라 늘 '늦음'
    try:
        assert P.div_overdue('X', dt.date(2026, 10, 1)) == (False, dt.date(2026, 12, 2))
        assert P.div_overdue('X', dt.date(2026, 12, 6))[0] is True
    finally:
        P.load = keep


@case
def c44_v2_bil_line_only_over_cap():
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    assert P.bil_line(v) == ''
    v['모델 몫']['규칙'] = {'XLP': 1 / 3, 'BIL': 2 / 3}
    assert '단기채 66.7%' in P.bil_line(v) and '적용하지 않음' in P.order_sheet({'v2': v}, True)


def _table(st, hold, versions=None):
    """시험용 계좌 표 — 임시 허브(XLP 10.01·XLK 100·BIL 100 종가)에서 v2_table을 돌려 첫 계좌 표를 돌려줌."""
    import ledger_orders as LO
    with tempfile.TemporaryDirectory() as h:
        px = os.path.join(h, 'stock', 'data', 'px')
        os.makedirs(px)
        os.makedirs(os.path.join(h, 'core', 'criteria', 'versions'))
        for t, c in (('XLP', 10.01), ('XLK', 100.0), ('BIL', 100.0)):
            json.dump({'d0': 20261224, 'dd': [], 'c': [c]}, open(os.path.join(px, f'{t}.json'), 'w'))
        for name, pv in (versions or {}).items():
            json.dump({'portfolio_v2': pv}, open(os.path.join(h, 'core', 'criteria', name), 'w'))
        out = os.path.join(h, 'out.json')
        with contextlib.redirect_stdout(io.StringIO()):
            LO.v2_table(st, {'accounts': {'A': hold}}, {'A': True}, out, h)
        return json.load(open(out, encoding='utf-8'))['표'][0]


def _pv(*rot):
    return {'core': {'assets': []}, 'rotation': {'universe': list(rot)}}


@case
def c45_v2_lots_are_decimal():
    st = {'asof': '2026-12-24', 'criteria': 'x', 'v2': {'점검일': True, '관리 대상': ['XLP', 'BIL'], '모델 몫': {'규칙': {'XLP': 0.5}}}}
    tb = _table(st, {'updated': '2026-12-24', 'cash': {'USD': 100.10}, 'holdings': [{'ticker': 'XLK', 'qty': 10}]}, {'current.json': _pv('XLP')})
    r = {x['ticker']: x for x in tb['rows']}
    assert r['XLP']['목표 수량(규칙 밖 유지)'] == 5, ('100.10 × 0.5 ÷ 10.01 = 5주(전엔 4주)', r['XLP'])
    assert tb['규칙 자금(규칙 밖 유지, 달러)'] == 100.1 and tb['평가액(달러)'] == 1100.1 and r['XLK']['차이(규칙 밖 유지)'] == 0
    import ledger_orders as LO
    assert LO.lots(0.2, LO.dec(500.5), 10.01) == 10 and LO.lots(0.2, LO.dec(500.49), 10.01) == 9, '딱 떨어지면 그대로, 모자라면 내림'


@case
def c46_v2_table_uses_judged_universe():
    st = {'asof': '2026-12-24', 'criteria': 'old', 'v2': {'점검일': True, '관리 대상': ['XLP', 'XLK', 'BIL'], '모델 몫': {'규칙': {'XLP': 1.0}}}}
    hold = {'updated': '2026-12-24', 'cash': {'USD': 0}, 'holdings': [{'ticker': 'XLK', 'qty': 10}]}
    vs = {'current.json': _pv('XLP'), 'versions/old.json': _pv('XLP', 'XLK')}   # 판정 뒤 XLK가 후보군에서 빠진 경우
    x = lambda: next(r for r in _table(st, hold, vs)['rows'] if r['ticker'] == 'XLK')   # noqa: E731
    assert x()['목표 수량(규칙 밖 유지)'] == 0, '판정 때 규칙 안이면 덜기'
    del st['v2']['관리 대상']
    assert x()['목표 수량(규칙 밖 유지)'] == 0, '칸 없는 옛 판은 그 기준판 번호의 파일'
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    pv = json.load(open(V2, encoding='utf-8'))['portfolio_v2']
    assert set(v['관리 대상']) == set(pv['core']['assets']) | set(pv['rotation']['universe']) | {'BIL'}


@case
def c47_v2_bil_line_on_hold_week():
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    v['주문'] = []
    assert P.order_sheet({'v2': v}).count('\n') == 1, '단기채가 없으면 [유지] 한 줄'
    v['모델 몫']['규칙'] = {'XLP': 1 / 3, 'BIL': 2 / 3}
    s = P.order_sheet({'v2': v})
    assert '[유지]' in s and s.count('단기채 66.7%') == 1, s


@case
def c48_v2_near_assets_raw_and_div_moves():
    A = [(0.20, 'A'), (0.18, 'B'), (0.1006, 'C'), (0.0608, 'D'), (0.02, 'E')]
    x = P.near_assets({'C': (0.3, 0.3), 'Z': (float('nan'), 0.019)}, A, [], ['A', 'C', 'D'], 2, 6)
    assert x == {'Z': ['축 경계'], 'C': ['신규 경계'], 'D': ['신규 경계']}, ('10.06·6.08의 가운데 8.07에서 1.99%p — 반올림하면 2.03으로 빠지던 것, 축과 겹쳐도 봄', x)
    over = {'A': 0.1, 'B': -0.01, 'C': 0.1, 'D': 0.1, 'E': -0.01}
    sz = {**{t: 0.02 for t in 'ABCDE'}, 'BIL': 0.02, 'S': 0.02}
    mv = lambda held=(), K=2, axis={}, **o: P.div_moves(axis, A, {**over, **o}, list(held), K, 6, sz)   # noqa: E731
    assert mv() == {'B': ['배당 넣으면 자리 바뀜']}, '200일선 바로 아래 고득점만, 점수가 모자란 E는 안 봄'
    assert mv(B=-0.05) == {} and mv(held=['A', 'C']) == {}, '200일선에서 멀거나 빈자리가 없으면 안 봄'
    assert 'B' in mv(held=['B', 'A']) and 'E' in mv(K=4), '점검 직전 자리·후보가 모자랄 때'
    sz['D'] = 0.06
    assert 'D' in mv(), '배당이 큰 자산은 2%p보다 멀어도 봄'
    assert mv(held=['A', 'C'], axis={'S': (99, 100, 0.06, 0.05)}) == {'S': ['배당 넣으면 축 바뀜'], 'BIL': ['배당 넣으면 S 축 바뀜']}
    assert mv(held=['A', 'C'], axis={'S': (110, 100, 0.06, 0.05)}) == {}, '200일선 위면 단기채는 상관없음'
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    keep = P.div_overdue
    P.div_overdue = lambda t, a, px=None: (t == 'BIL', 'x')
    try:
        v['경계']['가까운 자산'] = {'BIL': ['배당 넣으면 SMH 축 바뀜']}
        assert 'BIL' in P.div_check(None, v, dt.date(2026, 12, 18))[0][0]
        v['경계']['가까운 자산'] = {}
        assert P.div_check(None, v, dt.date(2026, 12, 18))[0] == []
    finally:
        P.div_overdue = keep


@case
def c49_v2_live_regime_limits():
    m = P.Model.__new__(P.Model)
    m.D = [dt.date(2026, 12, 21) + dt.timedelta(days=k) for k in range(6)]
    to = lambda dds: np.array([0] + [(1 + b) / (1 + a) - 1 for a, b in zip([0] + dds, dds)])   # 낙폭 줄 → 하루 수익   # noqa: E731
    m.N, m.rets = 6, to([-0.31, -0.41, -0.41, -0.35, -0.41])
    m.BEAR = np.array([False, False, True, False, True, True])
    h = [(x['날'][-2:], x['한도 %']) for x in m.live()['이력']]
    assert h == [('22', -30), ('23', -40), ('26', -40)], ('평시 −31% 다음 날 대세 −41%도 따로, −40% 위로 돌아왔다 다시 닿으면 또', h)
    m.D = [d + dt.timedelta(days=1) for d in m.D]
    x = m.live()
    assert x['낙폭'] is None and '시작일(2026-12-21) 시세 없음' == x['결측'], x
    v = J.judge('2026-12-18', px=FPX, cur_path=V2)['v2']
    v['틀릴 조건']['실전 시작 결측'] = x['결측']
    assert '시세 없음' in P.dd_text(v) and '미정' not in P.dd_text(v)


@case
def c50_v2_live_limit_equal():
    """12/22 가3 2번 — 정확히 한도인 날은 닿음, 한도 위로 돌아온 것이 아니면 다시 적지 않음."""
    def hist(*r):
        m = P.Model.__new__(P.Model)
        m.D = [dt.date(2026, 12, 21) + dt.timedelta(days=k) for k in range(len(r) + 1)]
        m.N, m.rets, m.BEAR = len(r) + 1, np.array([0, *r]), np.zeros(len(r) + 1, bool)
        return [(x['날'][-2:], x['낙폭 %'], x['한도 %']) for x in m.live()['이력']]
    assert hist(-0.20, -0.125) == [('23', -30.0, -30)], '0.8 × 0.875 = 0.7(전엔 빠짐)'
    assert hist(-0.44, 0.25, -0.01) == [('22', -44.0, -30)], '정확히 −30%로 돌아온 날은 아직 닿아 있음(전엔 다음 날 또 적음)'
    assert hist(-0.44, 0.26, -0.01) == [('22', -44.0, -30), ('24', -30.1, -30)] and hist(-0.29999) == [], '한도 위로 돌아왔다 다시 닿으면 적음'


@case
def c51_v2_div_moves_compound():
    """12/22 가3 3번 — 배당은 수익률에 더하지 않고 곱함."""
    sz = {'S': 0.02, 'BIL': 0.02, 'A': 0.02, 'B': 0.02}
    mv = lambda bil, m12: P.div_moves({'S': (90, 100, m12, bil)}, [], {}, [], 2, 6, sz)   # noqa: E731
    assert mv(0.05, 0.0705) == {'BIL': ['배당 넣으면 S 축 바뀜']}, '1.05 × 1.02 − 1 = 7.1% > 7.05%(전엔 7.0%라 빠짐)'
    assert mv(0.05, 0.0711) == {} and mv(0.0705, 0.05) == {'S': ['배당 넣으면 축 바뀜']} and mv(0.0711, 0.05) == {}
    r = lambda a, b: P.div_moves({}, [(a, 'A'), (b, 'B')], {'A': 0.1, 'B': 0.1}, [], 1, 6, sz)   # noqa: E731
    assert r(0.425, 0.40) == {'B': ['배당 넣으면 자리 바뀜']} and r(0.429, 0.40) == {}, '점수 40% → 1.4 × 1.02 − 1 = 42.8%(전엔 42.0%라 빠짐)'
    ms, z = (0.1, 0.3, 0.8), 0.02
    assert abs(sum((1 + m) * (1 + z) - 1 for m in ms) / 3 - ((1 + sum(ms) / 3) * (1 + z) - 1)) < 1e-12, '세 기간에 따로 넣고 평균해도 같음'


@case
def c52_v2_dec_rejects_non_numbers():
    import ledger_orders as LO
    assert LO.dec(None) == LO.dec('') == 0 and str(LO.dec('0.10')) == '0.10' and LO.dec(0) == 0
    for x in (False, True, [], {}, 'abc', float('nan'), float('inf'), ' '):
        try:
            LO.dec(x)
        except ValueError:
            continue
        raise AssertionError(f'{x!r}가 숫자로 통과')
    st = {'asof': '2026-12-24', 'criteria': 'x', 'v2': {'점검일': True, '관리 대상': ['XLP', 'BIL'], '모델 몫': {'규칙': {'XLP': 0.5}}}}
    h = {'updated': '2026-12-24', 'cash': {'USD': 100}, 'holdings': [{'ticker': 'XLP', 'qty': 1}]}
    for bad in ({'cash': {'USD': False}}, {'cash': {'USD': 1, 'KRW': []}}, {'cash': []}, {'cash': False}, {'holdings': [{'ticker': 'XLP', 'qty': False}]}):
        try:
            _table(st, {**h, **bad})
        except ValueError:
            continue
        raise AssertionError(f'{bad}로 표가 만들어짐')
    assert _table(st, {**h, 'cash': {'USD': None, 'usd': 7}})['평가액(달러)'] == 17.01 and _table(st, {**h, 'cash': None})['평가액(달러)'] == 10.01


@case
def c53_v2_table_stops_on_broken_universe():
    """12/22 가3 M2 — '관리 대상' 칸이 있는데 깨졌으면 옛 판으로 바꾸지 않고 멈춤."""
    hold = {'updated': '2026-12-24', 'cash': {'USD': 0}, 'holdings': [{'ticker': 'XLK', 'qty': 10}]}
    vs = {'versions/x.json': _pv('XLP', 'XLK')}
    for bad in ([], None, {}, 'XLP', [None]):
        st = {'asof': '2026-12-24', 'criteria': 'x', 'v2': {'점검일': True, '관리 대상': bad, '모델 몫': {'규칙': {'XLP': 1.0}}}}
        with contextlib.redirect_stderr(io.StringIO()) as e:
            tb = _table(st, hold, vs)
        assert 'rows' not in tb and '관리 대상' in tb['표 못 만듦'][0] and '깨짐' in e.getvalue(), (bad, tb)


ST21 = [(-0.12, -0.04), (-0.17, -0.08), (-0.22, -0.12)]   # v2.1 단계 B(아스트라 2차·페이블, 12/24)


@case
def c54_v21_stage_boundaries():
    """v2.1 단계 — 정확히 −12%는 켬(78/100−1 부동소수 오차 허용), −4%는 아직 켜짐, −4% 위면 끔. 단계마다 따로."""
    K = lambda *xs: list(P.stage_flags(np.array(xs, float), ST21)[0])   # noqa: E731
    assert K(100, 88) == [0, 1] and K(100, 88.0001) == [0, 0], '−12% 정확히 켬, 그 위는 안 켬'
    assert K(100, 78) == [0, 3], '78/100 − 1 = −0.21999…98 → 부동소수 오차여도 −22% 단계(전엔 놓침)'
    assert K(100, 88, 96) == [0, 1, 1] and K(100, 88, 96.01) == [0, 1, 0], '해제는 −4% 위로 올라야(같으면 그대로)'
    assert K(100, 80, 90) == [0, 2, 2] and K(100, 80, 93) == [0, 2, 1] and K(100, 80, 97) == [0, 2, 0], '−8% 위면 2단계만 끔, −4% 위면 1단계도'
    assert K(100, 85, 87, 83) == [0, 1, 1, 2], '켜는 값은 단계마다 — 한 번에 오를 때도 내려갈 때도'
    k, dd = P.stage_flags(np.array([100, np.nan, 87], float), ST21)
    assert list(k) == [0, 0, 1] and np.isnan(dd[1]), '빈 날은 앞 단계 그대로'


@case
def c55_v21_window_includes_today():
    """고점 창은 오늘 포함 252개(i−251..i) — 253개로 세던 것(아스트라 12/24 1차) 고침."""
    tr = np.array([120.0] + [100.0] * 251 + [100.0], float)
    k, dd = P.stage_flags(tr, ST21)
    assert dd[251] == 100 / 120 - 1 and k[251] == 1, '251번째 날엔 첫날 고점이 아직 창 안'
    assert dd[252] == 0 and k[252] == 0, '252개 창이면 첫날이 빠져 고점 100 → 단계 0(253개면 아직 −16.7%)'
    assert P.stage_on(tr, ST21, 251) == [True, False, False] and P.stage_on(tr, ST21, 252) == [False, False, False], 'stage_on은 stage_flags와 같은 길'


@case
def c56_v21_blend():
    e, d = {'QQQ': 0.4, 'SMH': 0.4, 'XLV': 0.2}, {'TLT': 0.5, 'GLD': 0.3, 'XLV': 0.2}
    assert P.blend(e, d, 0) == e and P.blend(e, d, 1) == d
    w = P.blend(e, d, 1 / 3)
    assert abs(w['XLV'] - 0.2) < 1e-12 and abs(w['TLT'] - 0.5 / 3) < 1e-12 and abs(sum(w.values()) - 1) < 1e-12, w


@case
def c57_v21_rule_of():
    assert J.rule_of({'v': 2, 'v2': {}}) == 'v2' and J.rule_of({'v': 2, 'v2': {'규칙': 'v2.1'}}) == 'v2.1'
    assert J.rule_of({'v': 1}) is None and J.rule_of(None) is None


@case
def c58_v21_fill_next_day_cost():
    """v2.1 과거 재생 — 신호 다음 거래일에 한 번 체결, 그날만 수익이 (1 + r)(1 − 회전 × 비용) − 1로 깎임(아스트라 12/25 5번 시험)."""
    cfg = json.load(open(V2, encoding='utf-8'))['portfolio_v2']
    cfg['v21'] = {'on_from': '2000-01-01', 'defense': ['TLT', 'IEF', 'LQD', 'TIP', 'GLD'], 'removed': ['USO', 'DBC', 'SLV', 'HYG'],
                  'equity_filler': 'SPY', 'stages': [list(x) for x in ST21]}
    closed = set(json.load(open(os.path.join(J.HUB, 'projects.json'), encoding='utf-8')).get('usMarketClosed', []))
    m0 = P.Model(cfg, '2026-12-18', FPX, closed).run(0.0)
    m1 = P.Model(cfg, '2026-12-18', FPX, closed).run(0.001)
    assert m0.v21 and len(m0.events) > 50 and m0.events == m1.events, '비용은 신호를 바꾸지 않음'
    fills = {i + 1: k for i, k in m0.events if i + 1 < m0.N}
    ratio = (1 + m1.rets) / (1 + m0.rets)
    for i in range(1, m0.N):
        if i in fills:
            assert ratio[i] < 1 - 1e-7 and m0.n_chg[i] == fills[i], (m0.D[i], ratio[i], m0.n_chg[i], fills[i])
            assert 1 - ratio[i] <= 2 * 0.001 + 1e-12, '회전은 2를 넘지 않음'
        else:
            assert abs(ratio[i] - 1) < 1e-12, (m0.D[i], '체결 없는 날은 비용 없음')
    stg = [k for i, k in enumerate(m0.STAGE) if m0.CHK[i] and not m0.FRI[i]]
    assert stg and all(m0.STAGE[i] != m0.STAGE[i - 1] for i in range(1, m0.N) if m0.CHK[i] and not m0.FRI[i]), '주중 점검일은 단계가 바뀐 날뿐'


def main():
    bad = 0
    for f in CASES:
        try:
            f()
            print('통과', f.__name__)
        except Exception as e:  # noqa: BLE001
            bad += 1
            print('실패', f.__name__, repr(e))
    print(f'{len(CASES) - bad}/{len(CASES)} 통과')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
