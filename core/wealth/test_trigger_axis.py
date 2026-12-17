#!/usr/bin/env python3
"""한 축 한 방향(12/18 협의체 K1~K11·린트 L1~L18) 시험 — 가짜 장부·가짜 계좌 숫자(공개 저장소라 실제 보유 없음).
  python3 core/wealth/test_trigger_axis.py
"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trigger_axis as A  # noqa: E402
import trigger_watch as TW  # noqa: E402
import wbase as B  # noqa: E402

N = [0]


def ok(c, what):
    N[0] += 1
    if not c:
        print('실패:', what)
        sys.exit(1)


REF = {'ma': {50: 150.0, 200: 160.0}, 'high': None}


def T(i, acc, side, cond, **k):
    x = {'id': i, 'target': 'SOXX', 'account': acc, 'side': side, 'cond': cond, 'state': '대기', 'made': '2026-12-14', 'until': '2027-03-31', 'action': 'x'}
    x.update(k)
    A.fix_axis(x)
    return x


def t_lint():
    sell = T('s', 'a2', 'sell', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -15})
    buy = T('b', 'a5', 'buy', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -10}, funding='new_cash', level='low')
    ok(sell['axis'] == 'semi' and sell['axis_dir'] == -1 and buy['axis_dir'] == 1, 'fix_axis가 축·방향을 채움')
    b, w = A.lint([sell, buy], REF)
    ok(any(x.startswith('L2 ') for x in b), f'느린 계좌끼리 반대 방향 구간 겹침 → L2 막음 ({b})')
    ok(any(x.startswith('L4 s') for x in b), '느린 계좌 중간 구간 가격 매도 → L4')
    # 구간이 안 겹치면 충돌 아님: 꼭지 매도(+15% 위) ↔ 바닥 사자(120 아래)
    top = T('t', 'a2', 'sell', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': 15})
    low = T('l', 'a7', 'buy', {'type': 'price_below', 'value': 120}, funding='new_cash', regime='bottom')
    b, w = A.lint([top, low], REF)
    ok(not b, f'구간 안 겹침·꼭지 매도·바닥 새 납입 → 막음 0 ({b})')
    # 같은 계좌 안 381180 자기 50일선 줄이기 ↔ SOXX 50일선 사기(대상 달라 구간 모름 → 겹침으로 침)
    r = T('r', 'a8', 'sell', {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, target='381180')
    A.fix_axis(r)
    ad = T('d', 'a8', 'buy', {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, funding='new_cash', level='low')
    b, _ = A.lint([r, ad], REF)
    ok(any(x.startswith('L2 r') or x.startswith('L2 d') for x in b) and any(x.startswith('L5 r') for x in b), f'a8 같은 계좌 반대 쌍 → L2·L5 ({b})')
    # K7: 논리 깨짐 줄이기 ↔ 새 납입 사자는 충돌 아님
    th = T('m', 'a5', 'sell', {'type': 'manual', 'text': '실적 뒤 추정 꺾임'}, target='MU', axis='semi', axis_dir=-1, thesis=True, cause_key='MU실적')
    b, _ = A.lint([th, buy], REF)
    ok(not [x for x in b if x.startswith('L2')], 'K7 쌍은 L2 아님')
    # a1 대 느린 계좌는 경고
    f = T('f', 'a1', 'sell', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -12})
    b, w = A.lint([f, buy], REF)
    ok(not [x for x in b if x.startswith('L2')] and any(x.startswith('L3') for x in w), '빠른·느린 계좌 사이 → L3 경고')
    # L6·L7 사자 모양
    bad = T('x', 'a6', 'buy', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -10})
    b, _ = A.lint([bad], REF)
    ok(any(x.startswith('L6') for x in b) and any(x.startswith('L7') for x in b), '느린 계좌 사자: 새 납입·low 아니면 막음')
    # L9 같은 조건 여러 장 → 묶음 한 장 / L10 합침 꼬임
    s2 = T('s2', 'a3', 'sell', dict(sell['cond']))
    b, _ = A.lint([sell, s2], REF)
    ok(any(x.startswith('L9') for x in b), '같은 조건·같은 방향 두 장 → L9')
    c1 = dict(s2, state='대체됨', merged_into='zzz')
    b, _ = A.lint([sell, c1], REF)
    ok(any(x.startswith('L10') for x in b), '없는 부모로 합침 → L10')
    # L16 어려운 말
    b, _ = A.lint([dict(top, label='200일선 아래 15% 위로 올라서면')], REF)
    ok(any(x.startswith('L16') for x in b), "'아래 … 위로' 말 → L16")
    # only: 새 id가 낀 것만
    b, _ = A.lint([sell, buy, low], REF, only={'l'})
    ok(not [x for x in b if 'L2' in x], '새 트리거만 볼 때 옛 쌍은 안 막음')
    b, _ = A.lint([buy, top], REF)
    ok(any(x.startswith('L2') for x in b), '꼭지 매도(+15% 위)와 -10% 위 사자도 구간이 겹치면 충돌(위쪽이 열린 조건)')
    ok(A.regime_of({'type': 'ma_gap', 'ma': 200, 'value': 15}) == 'top' and A.regime_of({'type': 'from_high', 'value': 45}) == 'bottom', '구간 셋')


def ledger(tmp, trs):
    L = os.path.join(tmp, 'L')
    os.makedirs(os.path.join(L, 'wealth', 'db', 'daily'), exist_ok=True)
    with open(os.path.join(L, 'wealth', 'db', 'daily', '2026-12-17.json'), 'w') as f:
        json.dump({'accounts': {'a2': {'holdings': [{'ticker': '390390', 'value': 30}, {'ticker': 'ZZZ', 'value': 70}]},
                                'a5': {'holdings': [{'ticker': '381180', 'value': 10}, {'ticker': 'ZZZ', 'value': 90}]}}}, f)
    with open(os.path.join(L, 'wealth', 'triggers.json'), 'w') as f:
        json.dump({'triggers': trs}, f)
    return L


def t_group(tmp):
    hub = os.path.join(tmp, 'hub')
    os.makedirs(hub, exist_ok=True)
    now = dt.datetime(2026, 12, 18, 4, 0, tzinfo=B.KST) if hasattr(B, 'KST') else dt.datetime(2026, 12, 18, 4, 0)
    today = now.date().isoformat()
    s = T('s', 'a2', 'sell', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -15}, from_pct=30, to_pct=15, state='발동', fired_at=today + 'T03:00')
    b = T('b', 'a5', 'buy', {'type': 'ma_gap', 'ma': 200, 'op': '>=', 'value': -10}, state='발동', level='strong')
    L = ledger(tmp, [s, b])
    fw = A.family_weights(L)
    ok(fw and fw['family'] == 20.0 and fw['acct']['a2'] == 30.0, f'가족 축 비중(느린 계좌 원화 합) {fw}')
    pp, nn = A.net_pp([s, b], fw)
    ok(pp == -7.5 and nn == 0, f'가족 축 순변화 %p ({pp})')
    fired, loud, clash = [], [], []
    TW.group_fires(L, hub, [s, b], [(b, {'id': 'r1', 'loud': True, 'tg': 'x'})], now, today, fired, loud, clash)
    ok(s['state'] == TW.CLASH and b['state'] == TW.CLASH and len(clash) == 1 and len(fired) == 1, '같은 날 반대 방향 → 둘 다 충돌·알림 한 번')
    al = B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
    ok(len(al) == 1 and '-7.5%p' in al[0]['push'], '충돌 알림에 가족 축 순변화')
    # K7: 논리 깨짐 줄이기가 울리면 새 납입 사자는 보류
    th = T('m', 'a5', 'sell', {'type': 'manual', 'text': 'x'}, target='MU', axis='semi', axis_dir=-1, thesis=True, state='발동')
    nb = T('n', 'a7', 'buy', {'type': 'price_below', 'value': 120}, funding='new_cash')
    L2 = ledger(os.path.join(tmp, 'k7'), [th, nb])
    fired, loud, clash = [], [], []
    TW.group_fires(L2, hub, [th, nb], [(th, {'id': 'r2', 'loud': True})], now, today, fired, loud, clash)
    ok(nb['state'] == '보류' and th['state'] == '발동' and not clash and fired == ['r2'], 'K7 — 사자 보류, 줄이기만 알림')
    # 같은 방향 여러 장 → 알림 한 번, level low는 알림 없음
    x1 = T('x1', 'a2', 'sell', {'type': 'manual', 'text': 'y'}, axis='semi', axis_dir=-1, state='발동')
    x2 = T('x2', 'a3', 'sell', {'type': 'manual', 'text': 'y'}, axis='semi', axis_dir=-1, state='발동')
    lo = T('lo', 'a5', 'buy', {'type': 'price_above', 'value': 1}, target='SMH', funding='new_cash', level='low', state='발동')
    L3 = ledger(os.path.join(tmp, 'k10'), [x1, x2])
    fired, loud, clash = [], [], []
    TW.group_fires(L3, hub, [x1, x2], [(x1, {'id': 'a', 'loud': True, 'tg': '1'}), (x2, {'id': 'b', 'loud': True, 'tg': '2'})], now, today, fired, loud, clash)
    ok(len(fired) == 1 and len(B.read_jsonl(os.path.join(L3, 'wealth', 'alerts.jsonl'))) == 1, '같은 원인·같은 방향 두 장 → 알림 한 번')
    L4 = ledger(os.path.join(tmp, 'low'), [lo])
    fired = []
    TW.group_fires(L4, hub, [lo], [(lo, {'id': 'c', 'loud': True})], now, today, fired, [], [])
    ok(not fired, '중간 구간 납입 안내(low)는 화면에만')
    ok('넘어 더 감' not in TW.SAY_DEFAULT['past'], '지나침 말 쉬운 말')


def main():
    t_lint()
    with tempfile.TemporaryDirectory() as tmp:
        t_group(tmp)
    print(f'한 축 한 방향 시험 {N[0]}개 통과')


if __name__ == '__main__':
    main()
