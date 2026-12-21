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


ALLG = ['공격', '중립', '수비']
HALF = {'id': 't20261222-half', 'account': 'acc1', 'target': 'BBB', 'side': 'sell', 'until': '2027-02-03', 'stance_gate': ALLG, 'level': 'strong',
        'cond': {'type': 'price_below', 'value': 285}, 'action': 'acc1 BBB 절반 줄이자 — 종가 2일 연속 285 아래 + 내년 EPS 30일 하향>상향일 때',
        'verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285, 'days': 2}, {'type': 'rev', 'ticker': 'BBB', 'want': 'down'}, {'type': 'held', 'ticker': 'BBB'}]}
FIRST = {'id': 't20261222-first', 'account': 'acc1', 'target': 'AAA', 'side': 'switch', 'until': '2027-01-15', 'stance_gate': ['공격', '중립'], 'level': 'mid',
         'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 1}, 'action': 'acc1 ETF → AAA 첫 몫 — 12/23 PCE 뒤 종가 2일 연속 50일선 +1% 위 + EPS 상향>하향',
         'verify': [{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '>=', 'pct': 1, 'days': 2, 'since': '2026-12-23'}, {'type': 'rev', 'ticker': 'AAA', 'want': 'up'},
                    {'type': 'held', 'ticker': 'ETF'}, {'type': 'not_held', 'ticker': 'AAA'}]}
SECOND = {'id': 't20261221-second', 'account': 'acc1', 'target': 'AAA', 'side': 'buy', 'until': '2026-12-31', 'stance_gate': ['공격', '중립'], 'level': 'mid',
          'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, 'action': '12/24 종가에 50일선 위 + 대세',
          'verify': [{'type': 'ma', 'ticker': 'AAA', 'ma': 50, 'op': '>=', 'pct': 0, 'since': '2026-12-24'}]}
TWO = {'id': 't20261218-two', 'account': 'acc1', 'target': 'CCC', 'side': 'buy', 'until': '2027-03-31', 'stance_gate': ['공격', '중립'], 'level': 'strong',
       'cond': {'type': 'ma_gap', 'ma': 50, 'op': '>=', 'value': 0}, 'action': 'CCC 사기(50일선 위 이틀 확인)',
       'verify': [{'type': 'ma', 'ticker': 'CCC', 'ma': 50, 'op': '>=', 'pct': 0, 'days': 2}]}
STOP = {'id': 't20261220-t1', 'account': 'acc1', 'target': 'DDD', 'side': 'sell', 'until': '2026-12-23', 'stance_gate': ALLG, 'level': 'mid',
        'cond': {'type': 'price_below', 'value': 137.5}, 'action': '새로 사기 멈춤', 'verify': [{'type': 'close', 'ticker': 'DDD', 'op': '<', 'value': 137.5}]}
SELL_WORDS = ('사자', '줄이자', '할 일:', '절반')


def play(x, f, live=None, L=None, tmp=None):
    """감시 한 회차 → (상태, 휴대폰으로 나갈 글). live = 그때 화면에 보이던(장중·옛) 값."""
    tmp = tmp or tempfile.mkdtemp()
    L = L or os.path.join(tmp, 'L')
    if not os.path.isdir(os.path.join(L, 'wealth', 'turn')):
        os.makedirs(os.path.join(L, 'wealth', 'turn'))
        json.dump({'triggers': [copy.deepcopy(x)]}, open(os.path.join(L, 'wealth', 'triggers.json'), 'w'))
    hub = os.path.join(tmp, 'H')
    os.makedirs(os.path.join(hub, 'core', 'b', 'inbox'), exist_ok=True)
    s = x['target']
    px = live if live is not None else f['bars'][s][-1][1]
    q = {'px': {s: px}, 'bars': {s: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in f['bars'][s]]}, 'ind': {}, 'eps': {}}
    TW.run(L, hub, tmp, t=f['t'], q=q, F=f)
    sent = []
    PU.send(L, tmp, tg=lambda m: sent.append(m) or 'ok', t=f['t'])
    y = TW.load_triggers(L)[1][0]
    y.setdefault('state', '대기')
    return y, '\n'.join(sent), L, tmp


def quiet(s):
    return not any(w in s for w in SELL_WORDS)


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
    ok(AG.passed(A[0], g['t']) and not AG.passed(A[0], g['t'] + dt.timedelta(hours=13)), '확인한 지 12시간 넘은 매매 문구는 보내지 않음')
    bad = copy.deepcopy(A[0]); bad['verified']['rows'][0]['ok'] = None
    ok(not AG.passed(bad, g['t']) and not AG.passed({'kind': 'trigger', 'title': 'x'}, g['t']), '확인 기록이 비었거나 하나라도 모름이면 막힘')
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
        h['est']['at'] = '2026-12-23'; h['ind']['dgs10'] = ('2026-12-23', 4.9); h['ind']['hy'] = ('2026-12-23', 3.2)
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
             ('기한 지남', lambda h, y: y.update(until='2026-12-24'), False),
             ('종가 하루 빠짐', lambda h, y: h['bars']['AAA'].pop(-2), None),
             ('하루 40% 뜀(자료 의심)', lambda h, y: h['bars']['AAA'].__setitem__(-1, ('2026-12-24', 800.0, None)), None),
             ('모르는 조건 모양', lambda h, y: y['verify'].append({'type': '몰라'}), None),
             ('사람이 볼 약속', lambda h, y: y['verify'].append({'type': 'human', 'text': '공시'}), None),
             ('verify 비움', lambda h, y: y.update(verify=[]), None),
             ('0일 연속', lambda h, y: y['verify'][0].update(days=0), None),
             ('판단 날짜 모름', lambda h, y: y.update(id='x'), None)]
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
    # ── 4. 글과 구조가 어긋나면 린트가 잡음
    ok(CC.lint(HALF) == [] and CC.lint(FIRST) == [], '맞는 것은 통과')
    ok(any('며칠' in b for b in CC.lint({**HALF, 'verify': [{'type': 'close', 'ticker': 'BBB', 'op': '<', 'value': 285}, HALF['verify'][1]]})), '이틀 빠짐')
    ok(any('추정' in b for b in CC.lint({**HALF, 'verify': HALF['verify'][:1]})), '추정 빠짐')
    ok(CC.lint({k: v for k, v in HALF.items() if k != 'verify'}), 'verify 없음')
    print(f'지난 알림 되돌려 보기 시험 {N}개 통과')


if __name__ == '__main__':
    main()
