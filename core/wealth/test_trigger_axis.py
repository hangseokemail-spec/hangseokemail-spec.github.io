#!/usr/bin/env python3
"""한 축 한 방향(12/18 협의체 K1~K11·린트 L1~L18) 시험 — 가짜 장부·가짜 계좌 숫자(공개 저장소라 실제 보유 없음).
  python3 core/wealth/test_trigger_axis.py
"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trigger_axis as A  # noqa: E402
import trigger_watch as TW  # noqa: E402
_G = os.path.join(tempfile.mkdtemp(), 'gate.json')
open(_G, 'w').write('{"open": true}')
os.environ['WEALTH_GATE_FILE'] = _G   # 옛 흐름 시험은 열린 문으로 — 닫힌 문은 test_gate.py
import wbase as B  # noqa: E402
import test_shim  # noqa: E402,F401  묶음·충돌 흐름만 봄(조건 확인은 test_replay.py)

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
        h = lambda t, v: {'ticker': t, 'value': v, 'px_date': '2026-12-17'}   # noqa: E731  종가 날짜 없는 줄은 이제 모름(다10)
        json.dump({'accounts': {'a2': {'holdings': [h('390390', 30), h('ZZZ', 70)]},
                                'a5': {'holdings': [h('381180', 10), h('ZZZ', 90)]}}}, f)
    with open(os.path.join(L, 'wealth', 'triggers.json'), 'w') as f:
        json.dump({'triggers': trs}, f)
    return L


def t_blank(tmp):
    """12/22 다10 — 시세 빈 줄을 0원으로 치지 않는다."""
    D = os.path.join(tmp, 'B', 'wealth', 'db', 'daily')
    os.makedirs(D, exist_ok=True)
    L = os.path.join(tmp, 'B')
    with open(os.path.join(L, 'wealth', 'axis_rules.json'), 'w') as f:
        json.dump({'semi': {'band_hi': 90, 'acct_cap': 90}}, f)
    row = lambda t, q, c, **k: {'ticker': t, 'qty': q, 'close': c, 'value': None if c is None else q * c, 'px_date': '2026-12-17', **k}   # noqa: E731
    buy = T('b', 'a5', 'buy', {'type': 'price_below', 'value': 120}, funding='new_cash', regime='bottom')

    def put(day, *rows):
        with open(os.path.join(D, f'{day}.json'), 'w') as f:
            json.dump({'accounts': {'a5': {'holdings': list(rows)}}}, f)

    def l8():
        fw = A.family_weights(L)
        b, w = A.lint([buy], REF, fw)
        return fw, [x for x in b if x.startswith('L8')]
    put('2026-12-17', row('390390', 4, 10), row('ZZZ', 6, 10))
    fw, b = l8()
    ok(fw['family'] == 40.0 and not fw['unsure'] and not b, f'다 있으면 40%·막음 없음 ({fw})')
    put('2026-12-18', row('390390', 8, None), row('ZZZ', 6, 10))
    fw, b = l8()
    ok(fw['family'] == round(80 / 140 * 100, 1) and fw['unsure'] == ['a5'] and b, f'빈 줄은 앞 종가 × 지금 수량(참고)·사자는 막음 ({fw})')
    put('2026-12-18', row('390390', 4, 10), row('NEW', 6, None))
    fw, b = l8()
    ok(fw['family'] is None and b and A.net_pp([buy], fw) == (None, 1), f'메울 값 없는 새 종목 → 모름·사자 막음(전에는 100%) ({fw})')
    for bad in (float('nan'), float('inf'), 0, 'x'):
        put('2026-12-18', row('390390', 4, 10), dict(row('NEW', 6, 10), value=bad))
        ok(l8()[1], f'값이 {bad} → 사자 막음')
    put('2026-12-18', row('390390', 4, 10), row('ZZZ', 6, 10, px_date='2026-11-20'))
    ok(l8()[1], '종가가 2주 넘게 묵음 → 사자 막음')
    put('2026-12-18', row('390390', 4, 10), row('ZZZ', 6, 10, px_date='2026-12-11'), row('OLD', 0, None))
    fw, b = l8()
    ok(fw['family'] == 40.0 and not b, '연휴로 며칠 묵은 종가·다 판 종목(수량 0)은 그대로')
    # 12/22 다10 두 번째(아스트라·dot) — 종가 날짜 0~14일만, 규칙 없음보다 막음이 먼저, 깨진 값에 멈추지 않음
    D18 = dt.date(2026, 12, 18)
    for back, want in ((0, False), (14, False), (15, True), (-1, True)):
        put('2026-12-18', row('390390', 4, 10), row('ZZZ', 6, 10, px_date=(D18 - dt.timedelta(days=back)).isoformat()))
        ok(bool(l8()[1]) == want, f'종가가 {back}일 앞 → 막음 {want}')
    for pd in (None, '', '12/17', 'x'):
        put('2026-12-18', row('390390', 4, 10), row('ZZZ', 6, 10, px_date=pd))
        ok(l8()[1], f'종가 날짜 {pd!r} → 사자 막음')
    for q in (-4, float('nan'), 'x'):
        put('2026-12-18', row('390390', 4, 10), dict(row('ZZZ', 6, 10), qty=q))
        ok(l8()[1], f'지금 수량 {q!r} → 사자 막음')
    for q in ('0', float('nan'), -4, 'x', None):   # 앞 장 수량이 이상하면 그 장은 건너뛰고(멈추지 않음) 메울 값 없음
        put('2026-12-17', dict(row('390390', 4, 10), qty=q), row('ZZZ', 6, 10))
        put('2026-12-18', row('390390', 8, None), row('ZZZ', 6, 10))
        fw, b = l8()
        ok(fw['family'] is None and b, f'앞 장 수량 {q!r} → 이월 안 함·막음 ({fw})')
    put('2026-12-17', dict(row('390390', 4, 10), cur='USD'), row('ZZZ', 6, 10))
    put('2026-12-18', dict(row('390390', 8, None), cur='KRW'), row('ZZZ', 6, 10))
    ok(A.family_weights(L)['family'] is None, '통화가 다른 앞 장 값은 이월 안 함')
    for cash in ({'KRW': 'x'}, {'KRW': float('nan')}, {'KRW': -1000}):
        with open(os.path.join(D, '2026-12-18.json'), 'w') as f:
            json.dump({'accounts': {'a5': {'holdings': [row('390390', 4, 10), row('ZZZ', 6, 10)], 'cash': cash}}}, f)
        ok(l8()[1], f'현금 {cash} → 멈추지 않고 막음')
    for raw in ([1], {'accounts': [1]}, {'accounts': {'a5': [1]}}, {'accounts': {'a5': {'holdings': {'x': 1}}}}, {'accounts': {'a5': {'holdings': [1, row('ZZZ', 6, 10)]}}}):
        with open(os.path.join(D, '2026-12-18.json'), 'w') as f:
            json.dump(raw, f)
        ok(l8()[1], f'장부 모양 깨짐 {str(raw)[:30]} → 멈추지 않고 막음')
    # 12/22 다10 세 번째(아스트라) — 기본값({}·[]·0)을 넣기 전에 자료형부터. 깨진 칸이 정상 빈칸으로 바뀌지 않게
    good = [row('390390', 4, 10), row('ZZZ', 6, 10)]
    buy2 = T('b2', 'a2', 'buy', {'type': 'price_below', 'value': 120}, funding='new_cash', regime='bottom')

    def both(a5, want, what):   # a2는 멀쩡, a5만 바꿈 → (a2 사자 막음 여부, unsure)
        with open(os.path.join(D, '2026-12-18.json'), 'w') as f:
            json.dump({'accounts': {'a2': {'holdings': good, 'cash': {}}, 'a5': a5}}, f)
        fw = A.family_weights(L)
        got = bool([x for x in A.lint([buy2], REF, fw)[0] if x.startswith('L8')])
        ok(got == want and (fw['unsure'] == ['a5']) == want, f'{what} → 다른 느린 계좌 사자 막음 {want} ({fw})')
    for raw in ({'accounts': []}, {'accounts': None}, {'date': '2026-12-18'}):
        with open(os.path.join(D, '2026-12-18.json'), 'w') as f:
            json.dump(raw, f)
        ok(l8()[1] and A.family_weights(L)['unsure'] == ['?'], f'accounts 칸이 dict가 아님 {raw} → 막음(전에는 경고)')
    for h in ({}, None):
        both({'holdings': h, 'cash': {}}, True, f'holdings {h!r}')
    both({'cash': {}}, True, 'holdings 칸 없음')
    for c in (None, [1], 'x', {'KRW': None}, {'KRW': False}, {'KRW': ''}):
        both({'holdings': good, 'cash': c}, True, f'현금 {c!r}')
    both({'holdings': good, 'cash': {'KRW': -100}}, True, '보유 100과 현금 -100이 딱 상쇄(순평가액 0)')
    for a5, what in (({'holdings': [], 'cash': {}}, '정말 빈 계좌'), ({'holdings': [], 'cash': {'KRW': 0}}, '빈 계좌·현금 0원'),
                     ({'holdings': [row('OLD', 0, None)], 'cash': {'KRW': 0}}, '다 판 계좌'), ({'holdings': good, 'cash': {'KRW': 0}}, '현금 0원'),
                     ({'holdings': good}, '현금 칸 없음'), ({'holdings': [], 'cash': {'KRW': 500}}, '현금만')):
        both(a5, False, what)   # 정상 입력은 새로 막히지 않음
    with open(os.path.join(D, '2026-12-17.json'), 'w') as f:
        json.dump([1], f)   # 이월을 찾는 앞 장이 깨짐
    put('2026-12-18', row('390390', 8, None), row('ZZZ', 6, 10))
    ok(l8()[1], '앞 장이 깨져도 멈추지 않고 막음')
    os.remove(os.path.join(L, 'wealth', 'axis_rules.json'))   # 규칙 없음 + 시세 빔이 함께 → 경고가 아니라 막음
    fw = A.family_weights(L)
    b, w = A.lint([buy], REF, fw)
    ok(any(x.startswith('L8') for x in b) and not any(x.startswith('L8') for x in w), f'규칙 없음+시세 빔 → 막음 ({b} {w})')
    with open(os.path.join(D, '2026-12-18.json'), 'w') as f:   # 느린 계좌가 모두 빠짐
        json.dump({'accounts': {'a2': {'holdings': [row('N1', 1, None)]}, 'a5': {'holdings': [row('N2', 1, None)]}}}, f)
    fw = A.family_weights(L)
    ok(fw['family'] is None and fw['unsure'] == ['a2', 'a5'] and [x for x in A.lint([buy], REF, fw)[0] if x.startswith('L8')], '느린 계좌 모두 빠짐·규칙 없음 → 막음')
    put('2026-12-18', row('390390', 4, 10), row('ZZZ', 6, 10))
    b, w = A.lint([buy], REF, A.family_weights(L))
    ok(not any(x.startswith('L8') for x in b) and any(x.startswith('L8') for x in w), '규칙만 없고 시세는 다 있음 → 예전대로 경고')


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


def t_second(tmp):
    """두 번째 시각(044158, 12/18) — 받은 것."""
    ok([A.tick(v) for v in ('MU 실적(한국 07:00)', 'KRX:390390', 'NASDAQ:MU', 'vix', '한글')] == ['MU', '390390', 'MU', 'VIX', ''], '설명 속 시각의 콜론에 안 속음')
    c15 = {'type': 'ma_gap', 'ma': 200, 'value': 15}
    ok(A.regime_of(dict(c15, op='<=')) == 'mid' and A.regime_of(dict(c15, op='>=')) == 'top', "'+15% 이하'는 꼭지 아님")
    b, _ = A.lint([T('o', 'a2', 'sell', dict(c15, op='<='))], REF)
    ok(any(x.startswith('L4') for x in b), '느린 계좌 "+15% 이하" 매도 → L4')
    b, _ = A.lint([dict(T('r', 'a1', 'buy', {'type': 'price_below', 'value': 100}), axis_dir=-1)], REF)
    ok(any('반대' in x for x in b), 'side와 axis_dir 반대 → L1')
    b, _ = A.lint([dict(T('e', 'a1', 'buy', {'type': 'price_below', 'value': 100}), axis=None)], REF)
    ok(any(x.startswith('L1') for x in b), '빈 축 칸 → L1')
    mix = T('mx', None, 'sell', {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, accounts=['a1', 'a3'])
    buy = T('by', 'a5', 'buy', {'type': 'price_above', 'value': 100}, funding='new_cash', level='low')
    b, _ = A.lint([mix, buy], REF)
    ok(any(x.startswith('L5 mx') for x in b) and any(x.startswith('L2') for x in b), f'빠른 계좌가 섞인 묶음도 느린 계좌 규칙·차단 ({b})')
    r1, r2 = (T(i, a, 'sell', {'type': 'price_range', 'lo': lo, 'hi': lo + 5}) for i, a, lo in (('r1', 'a1', 100), ('r2', 'a1', 200)))
    b, _ = A.lint([r1, r2], REF)
    ok(not any(x.startswith('L9') for x in b), '가격 범위가 다르면 같은 조건 아님')
    b, w = A.lint([dict(r1, cause_key='k'), dict(r1, id='r3', cause_key='k')], REF)
    ok(any(x.startswith('L9') for x in w) and not any(x.startswith('L9') for x in b), '원인 이름을 단 같은 조건 두 장 → 경고')
    fw = {'family': 10.0, 'acct': {'a2': 5.0, 'a3': 39.0}, 'value': {'a2': 1, 'a3': 1}, 'band_hi': 30.0, 'acct_cap': 42.0}   # 시험용 숫자(장부 값 아님)
    kid = T('kd', None, 'buy', {'type': 'price_below', 'value': 100}, accounts=['a2', 'a3'], funding='new_cash', regime='bottom',
            children=[{'account': 'a2', 'from_pct': 5, 'to_pct': 8}, {'account': 'a3', 'from_pct': 39, 'to_pct': 43}])
    b, _ = A.lint([kid], REF, fw)
    ok(any(x.startswith('L8') for x in b), '묶음 둘째 계좌의 상한도 봄')
    ok(not any(x.startswith('L8') for x in A.lint([kid], REF, dict(fw, acct_cap=50.0))[0]), '장부 axis_rules 숫자가 먼저')
    _, w = A.lint([kid], REF, None)
    ok(any(x.startswith('L8') for x in w), '평가액 없으면 조용히 넘기지 않고 경고')
    nr = {k: v for k, v in fw.items() if k not in A.RULE_KEYS}
    b, w = A.lint([kid], REF, nr)
    ok(not any(x.startswith('L8') for x in b) and any('판정 보류' in x for x in w), '장부 axis_rules 없으면 L8 판정 보류(경고)')
    ok(not hasattr(A, 'FAMILY_BAND_HI') and not hasattr(A, 'ACCOUNT_CAP'), '공개 코드에 축 상한 숫자 없음')
    rh = os.path.join(tmp, 'hub-rules')
    p1 = A.rules_letter(rh)
    ok(p1 and os.path.exists(p1) and A.rules_letter(rh) is None, '장부값 없음 hq 편지 — 하루 한 번')
    ok(any('축상한-장부값없음' in f for f in os.listdir(os.path.join(tmp, 'hub', 'core', 'signal', 'hq', 'inbox'))), '충돌 묶음 경로(hub 줌)도 장부값 없으면 편지')
    import judge_lint as JL
    os.makedirs(os.path.join(tmp, 'bad', 'wealth'))
    ok(not JL.axis_check([dict(r1)], os.path.join(tmp, 'bad'))[1], '새 장부(트리거 파일 없음)는 통과')
    with open(os.path.join(tmp, 'bad', 'wealth', 'triggers.json'), 'w') as f:
        f.write('{깨짐')
    ok(JL.axis_check([dict(r1)], os.path.join(tmp, 'bad'))[1] and JL.axis_check([dict(r1)], os.path.join(tmp, 'none'))[1], '깨진 장부·틀린 경로 → 막음')
    # 감시 묶음
    hub, now, today = os.path.join(tmp, 'hub2'), dt.datetime(2026, 12, 18, 10, 0, tzinfo=B.KST) if hasattr(B, 'KST') else dt.datetime(2026, 12, 18, 10, 0), '2026-12-18'
    os.makedirs(hub)

    def go(name, trs, pend):
        L = ledger(os.path.join(tmp, name), trs)
        fired, clash = [], []
        TW.group_fires(L, hub, trs, pend, now, today, fired, [], clash)
        return B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')), clash, L
    man = {'type': 'manual', 'text': 'x'}
    S = lambda i, a='a2', **k: T(i, a, 'sell', man, state='발동', **k)
    sw = T('sw', 'a1', 'switch', man, state='발동', axis_dir=0)
    al, _, _ = go('z0', [], [(S('p'), {'id': 'p', 'push': 'P'}), (sw, {'id': 'w', 'push': 'W'})])
    ok({x['id'] for x in al} == {'p', 'w'}, '방향 있는 것과 함께 울린 옮기기 알림이 사라지지 않음')
    sw['state'] = '발동'
    al, cl, _ = go('z1', [], [(S('p'), {'id': 'p'}), (T('q', 'a1', 'buy', man, state='발동'), {'id': 'q'}), (sw, {'id': 'w'})])
    ok(len(cl) == 1 and sw['state'] == '발동' and 'w' in {x['id'] for x in al}, '충돌에 옮기기는 끌려 들어가지 않음')
    L = ledger(os.path.join(tmp, 'z2'), [])
    for pair in (('g1', 'g2'), ('g3', 'g4')):
        TW.group_fires(L, hub, [], [(S(i), {'id': i, 'push': i}) for i in pair], now, today, [], [], [])
    al = B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))
    ok(len(al) == 2 and 'g3' in al[1]['push'] and 'g4' in al[1]['push'], '같은 날 두 번째 묶음도 알림·본문에 모두')
    old = S('th', thesis=True, fired_at='2026-12-15T03:00')
    nb = T('nb', 'a7', 'buy', man, funding='new_cash', state='발동')
    al, cl, _ = go('z3', [old, nb], [(nb, {'id': 'nb'})])
    ok(nb['state'] == '보류' and not al and not cl, '며칠 전 논리 깨짐이 아직 안 풀렸으면 새 사자는 보류')
    # run 통합: 전날 발동한 사자의 다시 알림 + 오늘 새로 울린 논리 깨짐
    th = T('t1', 'a5', 'sell', {'type': 'price_below', 'value': 200}, thesis=True)
    by = T('b1', 'a7', 'buy', {'type': 'price_below', 'value': 190}, funding='new_cash', state='발동', fired_at='2026-12-17T10:00')
    hold = T('h1', 'a2', 'sell', man, state='보류', rearm={'type': 'price_below', 'value': 200})
    L = ledger(os.path.join(tmp, 'z4'), [th, by, hold])
    return L, hub, now


def t_run(L, hub, now):
    q = {'px': {'SOXX': 150.0}, 'bars': {}, 'live': set(), 'ind': {}, 'eps': {}, 'px_date': {'SOXX': '2026-11-01'}}
    P = os.path.join(L, 'wealth', 'triggers.json')
    st = lambda: {x['id']: x for x in B.load(P, {})['triggers']}
    fw0, TW.AX.family_now = TW.AX.family_now, lambda *a, **k: {'unsure': [], 'family': 10.0, 'acct': {'a7': 10.0}, 'value': {'a7': 1}, 'band_hi': 90.0, 'acct_cap': 90.0, 'band_lo': 0.0}
    TW.run(L, hub, '', t=now, q=dict(q))
    ok('rearm_hit' not in st()['h1'], '묵은 시세로는 다시 볼 조건을 찍지 않음')
    with open(P, encoding='utf-8') as f:
        j = json.load(f)
    for x in j['triggers']:
        x.pop('repeated', None)
    B.write(P, j)
    open(os.path.join(L, 'wealth', 'alerts.jsonl'), 'w').close()
    r = TW.run(L, hub, '', t=now, q=dict(q, px_date={'SOXX': '2026-12-17'}))
    s = st()
    ok(s['t1']['state'] == '발동' and s['b1']['state'] == '보류', f"논리 깨짐 발동 · 어제 사자는 보류 ({s['t1']['state']}·{s['b1']['state']})")
    TW.AX.family_now = fw0
    b1 = {**s['b1'], 'state': '대기'}
    import tempfile, datetime as dt_
    d_ = tempfile.mkdtemp(); db = os.path.join(d_, 'wealth', 'db'); os.makedirs(os.path.join(db, 'daily'))
    core = sorted(A.AXES['semi']['core'])[0]
    put = lambda p, o: json.dump(o, open(os.path.join(db, p), 'w'))
    td = dt_.datetime.now(dt_.timezone(dt_.timedelta(hours=9))).date().isoformat()
    row = lambda k, q, **z: {'ticker': k, 'qty': q, 'cur': 'KRW', **({'px_date': td} if 'value' in z else {}), **z}   # 실제 하루 한 장처럼 값이 있으면 종가 날짜도
    put(f'daily/{td}.json', {'accounts': {'a2': {'holdings': [row(core, 1, value=100.0), row('ZZZ', 9, value=900.0)]}, 'a3': {'holdings': [row('ZZZ', 1, value=100.0)]}}})
    H_ = {'a2': {'holdings': [row(core, 1), row('ZZZ', 9)], 'cash': {}}, 'a3': {'holdings': [row('ZZZ', 1), row(core, 9)], 'cash': {}}}
    put('holdings.json', {'accounts': H_})
    fn = A.family_now(d_)
    ok(abs(fn['family'] - 50.0) < 1e-9 and not fn['unsure'], f'아침 표 뒤에 산 것까지 넣어 셈 {fn}')
    dj = B.load(os.path.join(db, 'daily', f'{td}.json'), {})
    bad = json.loads(json.dumps(dj))
    for a_ in bad['accounts'].values():
        for r_ in a_['holdings']:
            r_.pop('px_date')
    put(f'daily/{td}.json', bad)
    ok(A.family_now(d_)['unsure'], '종가 날짜가 없으면 지금 수량으로 셀 때도 모름')
    put(f'daily/{td}.json', dj)
    put('holdings.json', {'accounts': {**H_, 'a3': {'holdings': [row('NEW', 1)], 'cash': {}}}})
    ok(A.family_now(d_)['unsure'] == ['a3'], '값 모르는 종목이면 모름')
    put('holdings.json', {'accounts': {**H_, 'a3': {'holdings': [{**row('ZZZ', 1), 'cur': 'USD'}], 'cash': {}}}})
    ok(A.family_now(d_)['unsure'] == ['a3'], '원화가 아니면 모름')
    good = {'unsure': [], 'family': 10.0, 'acct': {'a7': 10.0}, 'value': {'a7': 1}, **{k: 90.0 for k in A.RULE_KEYS}}
    ok(A.band_gate(b1, good) == '' and '확인 못 함' in A.band_gate(b1, None) and '확인 못 함' in A.band_gate(b1, {**good, 'unsure': ['a7']}) and '넘어' in A.band_gate(b1, {**good, 'family': 95.0}) and A.band_gate({**b1, 'side': 'sell', 'axis_dir': -1}, None) == '', '울릴 때도 가족 띠 문 — 모르면 막음, 팔기는 상관없음')
    ok(not r['repeat'] and len(r['fired']) == 1, f'보류로 바뀐 사자의 다시 알림은 나가지 않음 ({r})')
    ok(s['h1'].get('rearm_hit') and any('보류재검토' in f for f in os.listdir(os.path.join(hub, 'core', 'b', 'inbox'))), '신선한 시세면 다시 볼 조건 → 일감')


def main():
    t_lint()
    with tempfile.TemporaryDirectory() as tmp:
        t_blank(tmp)
        t_group(tmp)
        t_run(*t_second(tmp))
    print(f'한 축 한 방향 시험 {N[0]}개 통과')


if __name__ == '__main__':
    main()
