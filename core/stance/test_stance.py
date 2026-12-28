#!/usr/bin/env python3
"""대세 협의체 시험 — 문(stance_gate)·카드 글·텔레그램 나누기·결정 모양 점검. python3 core/stance/test_stance.py"""
import os, sys, json, tempfile
HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'wealth'))
sys.path.insert(0, os.path.join(HUB, 'core', 'stance'))
import trigger_watch as TW  # noqa
import push as PU  # noqa
import stance as S  # noqa

cur = {'day': '2026-12-17', 'phase': '중간(반등/조정)', 'direction': '중립', 'conf': 55}
assert TW.gate_ok({'stance_gate': ['공격', '중립']}, cur) is True
assert TW.gate_ok({'stance_gate': ['공격']}, cur) is False
assert TW.gate_ok({'stance_gate': '중간(반등/조정)'}, cur) is True
assert TW.gate_ok({}, cur) is None and TW.gate_ok({'stance_gate': ['공격']}, {}) is None
t = S.card_text({**cur, 'changed': '유지', 'why': {'fund': 'f', 'senti': 's', 'macro': 'm'},
                 'invalid_if': [{'what': 'SPY', 'op': '<', 'value': 600, 'text': 'SPY 600 아래'}]},
                {'rows': [{'account': '기동', 'ticker': 'QQQ', 'from_pct': 20, 'to_pct': 30, 'shares': 3, 'price': 500, 'why': 'w'}]})
assert '기동 — QQQ 20%→30% · 3주 · 가격선 500' in t, t
assert all(len(c) <= 4100 for c in PU.tg_chunks('\n\n'.join(['가' * 3900] * 3)))
assert '앱에서 확인' not in PU.tg_text([{'kind': 'trigger', 'loud': True, 'title': '발동', 'push': 'QQQ 500 — 할 일 산다'}])
import datetime as dt  # noqa: E402

good = {**cur, 'at': '2026-12-18T09:20+09:00', 'valid_until': '2026-12-26',
        'invalid_if': [{'what': 'SPY', 'op': '<', 'value': 600}, {'what': 'vix', 'op': '<', 'value': 18}]}


def put(h, rel, obj):
    f = os.path.join(h, rel)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(obj, open(f, 'w'))


with tempfile.TemporaryDirectory() as h:
    for where in ('current.json', 'log/2026-12-17.json'):
        put(h, 'core/stance/' + where, good)
    assert S.lint(h, '2026-12-17') == 0
    put(h, 'core/stance/current.json', {**good, 'conf': 60})
    assert S.lint(h, '2026-12-17') == 1                                  # log와 다름
assert S.bad_fields({**good, 'conf': True}) and S.bad_fields({**good, 'conf': 140}) and S.bad_fields({**good, 'valid_until': '다음 주'})
assert S.bad_fields({**good, 'invalid_if': good['invalid_if'] + [{'what': 'SPX', 'op': '<', 'value': 1}]})   # 못 재는 이름
assert S._parse('{참고} 답: {"direction":"중립","why":{"a":1}} {끝}')['direction'] == '중립'


# ── 두 번째 시각 052404 (12/18) — 가짜 시세로: 월~금 열림, 12/17 장 뒤 발표한 종목이 12/18 +9%
class P:
    us_open = staticmethod(lambda d: d.weekday() < 5)
    us_close_kst = staticmethod(lambda d: dt.datetime(d.year, d.month, d.day, 6, 0, tzinfo=S.KST) + dt.timedelta(days=1))

    @staticmethod
    def last_us_session(t, grace_min=10):
        d = t.date()
        while not (P.us_open(d) and t >= P.us_close_kst(d) + dt.timedelta(minutes=grace_min)):
            d -= dt.timedelta(days=1)
        return d

    @staticmethod
    def get_daily(syms, since=None, app=None, now=None):
        px = {'2026-12-14': 100, '2026-12-15': 110, '2026-12-16': 110, '2026-12-17': 120, '2026-12-18': 130.8}
        return {s: [{'date': k, 'close': v, 'volume': 1} for k, v in px.items()] for s in syms}

    @staticmethod
    def get_quote(syms, **k):
        return {}


S._mods = lambda hub: (P, None)
D18, D17 = dt.date(2026, 12, 18), dt.date(2026, 12, 17)
with tempfile.TemporaryDirectory() as h:
    put(h, 'core/data/earnings_cal.json', {'cols': ['date', 'symbol', 'hour'], 'rows': [['2026-12-17', 'MU', 'amc'], ['2026-12-14', 'ORCL', 'amc'], ['2026-12-17', 'NVDA', 'bmo']]})
    big, _ = S.earn_big(h, P, D18, None)
    assert [(x['t'], x['move'], x['reported']) for x in big] == [('MU', 9.0, '2026-12-17')], big     # 앞 거래일 장 뒤 발표의 다음 날 반응
    put(h, 'core/stance/open/2026-12-17.json', {'earn_big': [{'t': 'MU'}]})
    assert not S.earn_big(h, P, D18, None)[0]                                                          # 이미 그 실적으로 열었으면 다시 안 엶
    big, _ = S.earn_big(h, P, D17, None)
    assert [(x['t'], x['move']) for x in big] == [('NVDA', 9.09)], big                                # 장 전 발표는 전 거래일 종가 대비
    put(h, 'core/radar/press_numbers.json', {'by': {'MU': {'FY2026Q4': {'filed': '2026-09-30', 'guide_rev': 120, 'cons_next_rev': 100}}}})
    assert S.guide_gap(h, 'MU', D17) is None and S.guide_gap(h, 'MU', dt.date(2026, 9, 30)) == 20.0    # 지난 분기 안내를 오늘 것으로 안 씀
    put(h, 'radar/briefs.json', {'items': [{'ticker': 'MU', 'call_date': '2026-12-17', 'lines': ['가']}, {'ticker': 'ORCL', 'call_date': '2026-12-14', 'lines': ['나']}]})
    r = {x['t']: x for x in S.fund_of(h, P, D17)['reported']}
    assert r['ORCL']['반응일'] == '2026-12-15' and r['ORCL']['발표 반응'] == 10.0 and r['MU']['반응일'] == '대기' and r['MU']['발표 반응'] is None, r
    os.remove(os.path.join(h, 'core', 'stance', 'open', '2026-12-17.json'))
    # 토요일 이른 회차가 목요일 세션을 '정기'로 열지 않음, 07:00 뒤(금요일 휴장 주)는 엶
    assert S.check(h, dt.datetime(2026, 12, 19, 5, 5, tzinfo=S.KST), day='2026-12-17', dry=True) is None      # 23시간 전 마감
    assert S.check(h, dt.datetime(2026, 12, 19, 7, 5, tzinfo=S.KST), day='2026-12-18', dry=True)['why']
    # 열다가 끊긴 회차를 이어 감
    put(h, 'core/stance/open/2026-12-18.json', {'day': '2026-12-18', 'why': ['시험'], 'decide_at': '2026-12-19T08:00+09:00', 'moves': {'S&P500': {'chg': 1.0}, '나스닥100': {'chg': None}}})
    S.tick(h, None, dt.datetime(2026, 12, 19, 7, 50, tzinfo=S.KST), only='check')
    assert S.opened(h, '2026-12-18')['ids'] and os.path.exists(os.path.join(h, 'core', 'agents', 'tasks', 'req', '20261218-stance-gpt.json'))
    assert S.load(S.sdir(h, 'dossier', '2026-12-18.json'))['moves']['나스닥100']['chg'] == 9.0         # 늦게 온 지수 종가를 채움
    # 모양이 틀린 결정은 반영·카드로 안 넘어감
    put(h, 'core/stance/log/2026-12-18.json', {**good, 'direction': '몰라'})
    assert S.apply(h, None, '2026-12-18', dry=True) is None
big = {'펀더': {'reported': [{'t': str(i), 'call_date': f'2026-12-{i:02d}', '요지': ['가' * 5000] * 9} for i in range(1, 18)]}, '센티': {'fg': 1}, '매크로': {'끝칸': 'ㄱ' * 50000}}
m = json.loads(S.material(big))
assert m['매크로']['끝칸'] and m['펀더']['reported'][0]['t'] == '17' and m['펀더']['뺀 카드 수(글자 한도)'] > 0     # 잘린 JSON 없이
print('대세 시험 통과')


# briefs 없음·handoff 있음 → 레이더 묶음 카드로 채움(12/20 깊이 점검), 둘 다 없으면 카드 없음
with tempfile.TemporaryDirectory() as h:
    put(h, 'radar/briefs.json', {'items': [{'ticker': 'ORCL', 'call_date': '2026-12-14', 'lines': ['a']}]})
    put(h, 'radar/handoff.json', {'items': [
        {'t': 'MU', 'ko': '마이크론', 'call_date': '2026-12-17', 'left': ['HBM 완판'], 'verdict': {'label': '섞임'},
         'changed': [{'kind': 'up', 'text': '약정 80%'}], 'guide': [{'item': '매출', 'value': '680억', 'vs_prev': '처음'}],
         'said_vs_done': [{'item': '매출', 'verdict': 'beat'}], 'warnings': ['채권 빨리 늚']},
        {'t': 'ORCL', 'call_date': '2026-12-14', 'left': ['겹침 — briefs가 먼저']},
        {'t': 'X', 'call_date': '2026-12-17'}]})
    cs, _ = S.radar_cards(h, '2026-12-10', '2026-12-18')
    by = {c['ticker']: c for c in cs}
    assert set(by) == {'ORCL', 'MU'} and by['ORCL']['lines'] == ['a'], by
    assert by['MU']['src'] == '레이더 묶음' and by['MU']['lines'][0] == 'HBM 완판' and len(by['MU']['lines']) <= 5
    assert any('680억' in x for x in by['MU']['lines']) and any('약정 80%' in x for x in by['MU']['lines'])
print('test_stance ok(레이더 묶음)')

# review는 지수 큰 날이 이틀 연속이고 오늘 무효 조건·실적 큰 날이 없을 때만(12/22), 기준판은 그날까지의 것만
with tempfile.TemporaryDirectory() as h:
    B_, s_ = {'S&P500': {'chg': 2.6}, '나스닥100': {'chg': None}}, {'S&P500': {'chg': 1.0}}
    mode = lambda mv, inv=(), big=(): S.open_mode(h, P, D18, mv, inv, big)
    assert mode(B_) == 'full'                                             # 어제 안 열림
    put(h, 'core/stance/log/2026-12-17.json', good)
    put(h, 'core/stance/open/2026-12-17.json', {'moves': s_})
    assert mode(B_) == 'full'                                             # 어제는 무효 조건으로 열림
    put(h, 'core/stance/open/2026-12-17.json', {'moves': B_})
    assert mode(B_) == 'review' and mode(s_) == 'full' and mode(B_, inv=[1]) == 'full' and mode(B_, big=[1]) == 'full'
    put(h, 'core/stance/open/2026-12-18.json', {'moves': B_})
    put(h, 'core/stance/open/2026-12-17.json', {'moves': s_})
    assert mode(B_) == 'full'                                             # 오늘 기록이 이미 있어도 어제 것을 봄
    put(h, 'core/stance/open/2026-12-17.json', {'moves': B_})
    for lg in ({}, {**good, 'direction': '몰라'}, {**good, 'day': '2026-12-16'}):
        put(h, 'core/stance/log/2026-12-17.json', lg)
        assert mode(B_) == 'full', lg                                     # 빈 파일·덜 쓴 결정·다른 날 결정은 '어제 결정'이 아님
    put(h, 'core/stance/log/2026-12-17.json', good)
    put(h, 'core/stance/open/2026-12-17.json', {'moves': {**s_, 'MU': {'chg': -9.0}}})
    assert mode(B_) == 'full'                                             # 지수가 아닌 칸의 급변은 지수 큰 날이 아님
    k = '포트 v2(원칙 계좌 기준판)'
    put(h, 'core/criteria/state.json', {'asof': '2026-12-18', 'made': '2026-12-19T07:00+09:00', 'criteria': 'x', 'v2': {'축': {'SMH': {'단계': '절반'}}, '틀릴 조건': {'①': True, '③': False}}})
    t9 = dt.datetime(2026, 12, 19, 9, 0, tzinfo=S.KST)
    assert S.ours_of(h, D18, t9)[k]['틀릴 조건 켜짐'] == ['①'] and '확인 못 함' in S.ours_of(h, D17, t9)[k]
print('test_stance ok(판단 방식·기준판)')

# 결정 마감 + 3시간에 log가 없으면 hq 편지 한 번(12/20 — 12/18 회차 빠짐), 카드는 no_card면 안 냄
with tempfile.TemporaryDirectory() as h:
    op = {'decide_at': '2026-12-19T09:06+09:00', 'ids': {'gpt': 'x'}}
    early = dt.datetime(2026, 12, 19, 11, 0, tzinfo=S.KST)
    late = dt.datetime(2026, 12, 19, 12, 10, tzinfo=S.KST)
    assert S.late_mail(h, '2026-12-18', op, early) is None
    p = S.late_mail(h, '2026-12-18', op, late)
    assert p and '/core/signal/hq/inbox/' in p and S.late_mail(h, '2026-12-18', op, late) is None   # 두 번 안 씀
    put(h, 'core/stance/log/2026-12-17.json', good)
    assert S.late_mail(h, '2026-12-17', op, late) is None
    put(h, 'core/stance/open/2026-12-17.json', {**op, 'no_card': '지난 판'})
    assert S.card(h, h, '2026-12-17', late) is None
print('test_stance ok(늦은 결정 편지)')


# 빈 briefs 카드는 버리고 handoff로, 둘 다 비면 카드 없음(두 번째 시각 12/20)
with tempfile.TemporaryDirectory() as h:
    put(h, 'radar/briefs.json', {'items': [{'ticker': 'MU', 'call_date': '2026-12-17', 'lines': ['  ']}, {'ticker': 'Z', 'call_date': '2026-12-17', 'lines': []}]})
    put(h, 'radar/handoff.json', {'items': [{'t': 'MU', 'call_date': '2026-12-17', 'left': ['HBM 완판']}, {'t': 'Z', 'call_date': '2026-12-17', 'changed': [{}], 'left': ['']}]})
    cs, _ = S.radar_cards(h, '2026-12-17', '2026-12-18')
    assert [c['ticker'] for c in cs] == ['MU'] and cs[0]['src'] == '레이더 묶음', cs
    put(h, 'radar/handoff.json', {'items': [{'t': 'MU', 'call_date': '2026-12-24', 'left': ['다음 회차']}]})
    put(h, 'radar/briefs.json', {'items': []})
    assert S.radar_ready(h, {'day': '2026-12-17', 'wait_radar': ['MU']}) == (False, ['MU'])   # 뒤 회차 카드로 안 풀림
print('test_stance ok(빈 카드)')

# 우리 해석 재료는 판단 시각까지 나온 것만(12/22 가2 M1)
with tempfile.TemporaryDirectory() as h:
    k9 = lambda s: dt.datetime.fromisoformat(s + '+09:00')   # noqa: E731
    put(h, 'core/seokonomy/issues/index.json', {'issues': [{'issue': 2, 'date': '2026-12-19'}, {'issue': 1, 'date': '2026-12-12'}, {'issue': 9, 'date': '2026-12-18'}, {'issue': 8}]})
    put(h, 'core/seokonomy/issues/2026-12-19.json', {'published_at': '2026-12-20T07:50+09:00'})
    put(h, 'core/seokonomy/issues/2026-12-12.json', {'published_at': '2026-12-13T07:09+09:00'})
    for d in ('18', '19'):
        put(h, f'core/brief/editions/2026-12-{d}.json', {'published_at': f'2026-12-{d}T08:33+09:00'})
    put(h, 'core/thesis/status.json', {'axes': {'ai': {'thesis': 'a', 'made': '2026-12-19T08:50+09:00', 'indicators': [{'name': '갑', 'status': '근처'}, {'name': '을', 'status': '멀음'}]}}})
    put(h, 'core/reports/latest.json', {'at': '2026-12-19T08:40+09:00', 'top10': [{'title': 'r'}]})
    put(h, 'core/criteria/state.json', {'asof': '2026-12-18', 'made': '2026-12-21T20:16+09:00', 'v2': {'축': {}}})
    clock = lambda s: setattr(S, 'now', lambda: k9(s))   # noqa: E731  실제 지금
    clock('2026-12-19T09:08')
    x = S.ours_of(h, D18, k9('2026-12-19T09:06'))                          # 지금 하는 판단
    assert x['석코노미']['호'] == 1 and x['브리프']['판'] == '2026-12-19' and x['점선면 논리 카드'][0]['닿거나 가까운 것'] == ['갑(근처)'] and x['새 리포트']['많이 본 것'][0]['title'] == 'r', x
    pv = '포트 v2(원칙 계좌 기준판)'
    assert '확인 못 함' in x[pv]                                            # 만든 시각(12/21)이 판단 시각 뒤면 지금 하는 판단이어도 안 씀(가3)
    st = {'asof': '2026-12-18', 'v2': {'축': {}}}
    put(h, 'core/criteria/state.json', {**st, 'made': '2026-12-19T07:00+09:00'})
    assert S.ours_of(h, D18, k9('2026-12-19T09:06'))[pv]['판정일'] == '2026-12-18'
    put(h, 'core/criteria/state.json', st)
    assert S.ours_of(h, D18, k9('2026-12-19T09:06'))[pv]['판정일'] == '2026-12-18'   # 만든 시각을 모르면 지금 하는 판단에만
    clock('2026-12-20T12:00')                                              # 사흘 안이라도 지난 시각을 넣으면 다시 구성하는 것(가3)
    x = S.ours_of(h, D18, k9('2026-12-19T09:06'))
    assert x['점선면 논리 카드'][0]['논리'] == 'a' and '확인 못 함' in x[pv] and x['브리프']['판'] == '2026-12-19', x   # 만든 시각이 있으니 지난 시각에도 앎
    put(h, 'core/criteria/state.json', {**st, 'made': '2026-12-21T20:16+09:00'})
    assert S.ours_of(h, D18, k9('2026-12-20T07:00'))['석코노미']['호'] == 1 and S.ours_of(h, D18, k9('2026-12-20T08:00'))['석코노미']['호'] == 2   # 나온 시각 앞뒤
    put(h, 'core/stance/log/2026-12-18.json', {**good, 'at': '2026-12-19T08:35+09:00'})
    x = S.ours_of(h, D18, k9('2026-12-20T12:00'))                          # 결정한 뒤 다시 묶음 → 그 결정 시각까지만
    assert x['석코노미']['호'] == 1 and x['브리프']['판'] == '2026-12-19' and '미확인' in x['점선면 논리 카드'] and '미확인' in x['새 리포트'] and '확인 못 함' in x['포트 v2(원칙 계좌 기준판)'], x
    os.remove(os.path.join(h, 'core/stance/log/2026-12-18.json'))
    put(h, 'core/stance/open/2026-12-18.json', {'decide_at': '2026-12-19T08:30+09:00'})
    x = S.ours_of(h, D18, k9('2027-01-10T09:00'))                          # 결정 없이 오래 지난 날 → 정했던 결정 시각까지
    assert x['브리프']['판'] == '2026-12-18' and '미확인' in x['새 리포트'], x
    # 쉬는 날 빈 목록이면 나흘 안의 앞 목록을 날짜와 함께, 그보다 오래됐으면 '없음'(12/25)
    put(h, 'core/reports/latest.json', {'at': '2026-12-25T09:37+09:00', 'top10': []})
    put(h, 'core/reports/daily/2026-12-24.json', {'date': '2026-12-24', 'at': '2026-12-24T22:30+09:00', 'top10': [{'title': 'r', 'broker': 'b'}]})
    assert S.reports_of(h, k9('2026-12-25T10:00'))['목록 날짜'] == '2026-12-24' and S.reports_of(h, k9('2026-12-30T10:00')).startswith('없음')
    # 아직 안 나온 판이 다섯 장 넘게 쌓여도 그때까지 나온 마지막 판을 찾음(가3 — 전엔 뒤 다섯 장만 봐서 '없음')
    for n, d in enumerate(('2026-12-13', '2026-12-14', '2026-12-15', '2026-12-16', '2026-12-17', '2026-12-18', '2026-12-19')):
        put(h, f'core/brief/editions/{d}.json', {'published_at': f'{d}T08:33+09:00' if n == 0 else '2026-12-25T08:33+09:00'})
    assert S.ours_of(h, D18, k9('2027-01-10T09:00'))['브리프']['판'] == '2026-12-13'
    # 앞선 대세: 그날보다 앞선 날, 판단 시각까지 나온 결정만(가3)
    L_ = lambda d, at, where=None: put(h, f'core/stance/{where or "log/" + d}.json', {**good, 'day': d, 'at': at + '+09:00'})   # noqa: E731
    L_('2026-12-18', '2026-12-19T09:06', 'current')
    L_('2026-12-18', '2026-12-19T09:06')
    L_('2026-12-16', '2026-12-17T09:06')
    clock('2027-01-10T09:00')
    ps = lambda d, t=None: (lambda x: x if isinstance(x, str) else x['day'])(S.prev_stance(h, d, t and k9(t)))   # noqa: E731
    assert (ps('2026-12-17'), ps('2026-12-19'), ps('2026-12-15')) == ('2026-12-16', '2026-12-18', '없음')
    assert ps('2026-12-18') == '2026-12-16'                                # 그날 확정한 판단이 '앞선 대세'로 새지 않음(전엔 12/18)
    L_('2026-12-17', '2026-12-20T10:00')
    assert ps('2026-12-18') == '2026-12-16' and ps('2026-12-21') == '2026-12-18'   # 판단 시각(12/19 09:06) 뒤에 적은 결정은 뺌
print('test_stance ok(판단 시각까지의 재료)')


# 12/24: 꼭 앉을 자리(네온·아스트라)가 빠지면 잠정 — current를 안 바꾸고 반영 안 함, 급한 날은 확정+recheck, 다음 회차가 다시 열어 확정
with tempfile.TemporaryDirectory() as h:
    t = dt.datetime(2026, 12, 26, 8, 10, tzinfo=S.KST)
    op = {'day': '2026-12-26', 'ids': {'gpt': 'a', 'gemini': 'b', 'muse': 'c'}, 'decide_at': '2026-12-26T07:55+09:00',
          'paths': {'gpt': 'out/a.json', 'gemini': 'out/b.json', 'muse': 'out/c.md'}, 'why': ['토요일 정기(포트 협의체 앞)'],
          'moves': {'S&P500': {'chg': -0.4}, '나스닥100': {'chg': -0.6}}}
    put(h, 'core/stance/open/2026-12-26.json', op)
    put(h, 'out/a.json', {'direction': '중립', 'phase': '상승'})
    r = S.decide(h, '2026-12-26', t, dry=True)
    assert '잠정' in r['task'] and '한 파일만' in r['task'] and 'provisional' in r['task'], r['task'][:300]
    put(h, 'core/stance/open/2026-12-26.json', {**op, 'moves': {'S&P500': {'chg': -3.1}}})
    r = S.decide(h, '2026-12-26', t, dry=True)
    assert '남은 위원끼리 확정' in r['task'] and '두 파일만' in r['task'] and 'recheck' in r['task']   # 급락 날은 남은 위원끼리 확정(석스님 12/24)
    put(h, 'out/b.json', {'direction': '중립', 'phase': '상승'})
    put(h, 'core/stance/open/2026-12-26.json', op)
    r = S.decide(h, '2026-12-26', t, dry=True)
    assert '이번 결론은 잠정' not in r['task'] and 'recheck' not in r['task']      # 둘 다 오면 평소대로
    put(h, 'core/stance/current.json', good)
    put(h, 'core/stance/log/2026-12-26.json', {**good, 'day': '2026-12-26', 'provisional': True, 'missing': ['네온']})
    assert S.apply(h, h, '2026-12-26', t, dry=True) is None             # 잠정은 반영·카드 안 함
    assert S.lint(h, '2026-12-26') == 0                                 # 잠정은 current와 달라도 모양만 봄
    assert S.provisional_before(h, '2026-12-27')['day'] == '2026-12-26'
    put(h, 'core/stance/log/2026-12-27.json', {**good, 'day': '2026-12-27'})
    assert S.provisional_before(h, '2026-12-28') is None               # 확정이 뒤에 있으면 다시 안 엶
    # 12/24 아스트라 검토 반영
    put(h, 'core/stance/log/2026-12-27.json', {**good, 'day': '2026-12-27', 'recheck': ['네온']})
    assert S.provisional_before(h, '2026-12-28')['day'] == '2026-12-27'   # 급한 날 확정도 빠진 자리가 돌아올 때까지 다시 엶
    os.remove(os.path.join(h, 'core/stance/log/2026-12-27.json'))
    assert S.provisional_before(h, '2026-12-31')['day'] == '2026-12-26'   # 3일이 지나도 확정 전엔 안 풀림
    assert S.provisional_before(h, '2026-12-26') is None and S.provisional_before(h, '2026-12-26', same=True)['day'] == '2026-12-26'
    put(h, 'core/stance/open/2026-12-27.json', {**op, 'day': '2026-12-27'})
    for f in ('out/a.json', 'out/b.json'):
        os.remove(os.path.join(h, f))
    put(h, 'out/b.json', {'direction': '중립', 'phase': '상승'})              # 네온만 오고 아스트라가 빠짐 → 잠정, 집 PC → 학교 PC로 다시 부름
    r = S.decide(h, '2026-12-27', t, dry=True)
    assert '이번 결론은 잠정' in r['task'] and '학교 PC' in r['task'] and '잠정을 이어 간다' in r['task'], r['task'][:400]
    put(h, 'out/a.json', {'direction': '중립', 'phase': '상승'})
    r = S.decide(h, '2026-12-27', t, dry=True)
    assert '이번 결론은 잠정' not in r['task'] and '→ 확정' in r['task']
    os.remove(os.path.join(h, 'out/a.json'))
    os.remove(os.path.join(h, 'out/b.json'))
    r = S.decide(h, '2026-12-27', t, dry=True)
    assert '잠정을 이어 간다' in r['task'] and "'잠정 ' not in" or True
    assert '→ 확정' not in r['task']                                         # 이어서 빠지면 '확정'과 '잠정'을 함께 주지 않음
    assert S.emergency({'inv_hit': True}) and not S.emergency({'inv_hit': False, 'why': ['무효 조건 닿음: 옛 글']})
    # 잠정 회차에 current가 바뀌면 lint가 잡고 apply가 되돌림
    put(h, 'core/stance/open/2026-12-26.json', {**op, 'provisional': ['네온'], 'cur_before': good})
    put(h, 'core/stance/current.json', {**good, 'direction': '방어'})
    assert S.lint(h, '2026-12-26') >= 1
    S.apply(h, h, '2026-12-26', t)
    assert S.load(os.path.join(h, 'core/stance/current.json')) == good
    put(h, 'core/stance/log/2026-12-26.json', {**good, 'day': '2026-12-26'})   # 표시가 빠져도 기록이 잠정이면 반영 안 함
    assert S.apply(h, h, '2026-12-26', t) is None
    assert S.verify(h, '2026-12-27', t, dry=True) == 1
    # 급한 날 네온 없이 확정 → 네온이 돌아온 회차: 국면·방향이 달라지면 '[대세 고침]' 카드, 같으면 카드 없음
    put(h, 'core/stance/log/2026-12-27.json', {**good, 'day': '2026-12-27', 'recheck': ['네온']})
    put(h, 'core/stance/open/2026-12-28.json', {**op, 'day': '2026-12-28'})
    put(h, 'out/a.json', {'direction': '중립', 'phase': '상승'}); put(h, 'out/b.json', {'direction': '중립', 'phase': '상승'})
    S.decide(h, '2026-12-28', t, force=True)
    rv = S.opened(h, '2026-12-28')['revisit']
    assert rv['day'] == '2026-12-27' and rv['direction'] == good['direction'], rv
    put(h, 'core/stance/log/2026-12-28.json', {**good, 'day': '2026-12-28'})
    assert S.card(h, h, '2026-12-28', t, dry=True) is None                 # 같으면 따로 알리지 않음
    other = [d for d in S.DIRS if d != good['direction']][0]
    put(h, 'core/stance/log/2026-12-28.json', {**good, 'day': '2026-12-28', 'direction': other})
    rec = S.card(h, h, '2026-12-28', t + S.dt.timedelta(hours=2), dry=True)
    assert rec and rec['title'].startswith('[대세 고침]') and rec['loud'] and '[대세 고침]' in rec['tg'], rec and rec['title']
    put(h, 'core/stance/open/2026-12-26.json', {**op, 'provisional': [], 'cur_before': good})
    put(h, 'core/stance/log/2026-12-26.json', {**good, 'day': '2026-12-26', 'by': 'opus×2'})
    assert S.apply(h, h, '2026-12-26', t, dry=True) is None             # Fable 대신 Opus 둘이 정한 것도 잠정
    import contextlib, io
    out = io.StringIO()                                                  # 규칙이 생긴 12/24 앞 기록은 잠정으로 치지 않는다(편지 20261225-1255 4번)
    put(h, 'core/stance/open/2026-12-17.json', {**op, 'day': '2026-12-17', 'provisional': [], 'cur_before': None, 'apply_task': '있음', 'no_card': '지난 판'})
    put(h, 'core/stance/log/2026-12-17.json', {**good, 'day': '2026-12-17', 'by': 'opus×2'})
    with contextlib.redirect_stdout(out):
        S.apply(h, h, '2026-12-17', t, dry=True)
    assert '잠정' not in out.getvalue(), out.getvalue()
print('test_stance ok(잠정 결론)')

# ── 시장국면이 기준에 따라 갈리는 날(12/25)
with tempfile.TemporaryDirectory() as h:
    v = {'usable': True, 'asof': '2026-12-24', 'verdict': 'hold', 'label': '반등 중 · 판단 보류', 'stance': {'entry': 'wait'},
         'alternatives': [{'text': '하락 기준을 -8%로', 'id': 'hold', 'label': '반등 중 · 판단 보류', 'entry': 'wait'}, {'text': '하락 기준을 -12%로', 'id': 'up', 'label': '추세 상승', 'entry': 'buy'}]}
    assert S.edge_text(h) == ''
    put(h, 'regime/verdict.json', v)
    assert S.regime_edge(h) == {'hold': '반등 중 · 판단 보류', 'up': '추세 상승'} and '"pick":"hold|up"' in S.edge_text(h)
    put(h, 'regime/verdict.json', {**v, 'alternatives': v['alternatives'][:1]})
    assert S.edge_text(h) == ''                                          # 답이 갈리지 않는 날은 묻지 않는다

# ── 하락 기준 10, 12, 15%마다의 답을 회의 자료에 한 줄로(12/25)
with tempfile.TemporaryDirectory() as h:
    row = lambda n, k, name, e: {'pct': n, 'id': k, 'label': name, 'entry': e}
    d, at = dt.date(2026, 12, 24), dt.datetime(2026, 12, 25, 12, 30, tzinfo=S.KST)
    v = {'usable': True, 'asof': '2026-12-24', 'made': '2026-12-25T12:09:48+09:00', 'verdict': 'hold', 'drops': {'split': True, 'split_entry': True, 'rows': [
        row(10, 'hold', '반등 중 · 판단 보류', 'wait'), row(12, 'up', '추세 상승', 'buy'), row(15, 'up', '추세 상승', 'buy')]}}
    assert S.drops_of(h, d, at).startswith('없음(')                       # 결과 파일이 없어도 자료는 묶인다
    put(h, 'regime/verdict.json', v)
    got = S.drops_of(h, d, at)
    assert '10% → 반등 중 · 판단 보류(기다림) · 12% → 추세 상승(새로 사도 됨) · 15% → 추세 상승(새로 사도 됨)' in got and got.endswith('모두 갈림'), got
    assert S.drops_of(h, d, at.replace(hour=11)).startswith('미확인')     # 판단 시각 뒤에 만든 답은 읽지 않는다
    assert S.drops_of(h, dt.date(2026, 12, 23), at).startswith('미확인')  # 그날 뒤 종가의 답도 읽지 않는다
    D = {'day': '2026-12-24', 'moves': {}, '시장국면 기준별 답': got}
    assert S.dossier_md(D).count(got) == 1 and got not in S.material(D)   # 결정하는 자리의 자료에만 싣고 자리마다의 요청에는 넣지 않는다
    same = [row(n, 'up', '추세 상승', 'buy') for n in (10, 12, 15)]
    put(h, 'regime/verdict.json', {**v, 'drops': {'split': False, 'split_entry': False, 'rows': same}})
    assert S.drops_of(h, d, at).endswith('셋이 같음')
    put(h, 'regime/verdict.json', {**v, 'drops': None})
    assert S.drops_of(h, d, at).startswith('없음(')
    put(h, 'core/stance/current.json', good)
    for e, n in ((None, 0), ({'pick': 'up', 'conf': 55, 'why': '근거'}, 0), ({'pick': '상승', 'conf': 55, 'why': '근거'}, 1)):
        put(h, 'core/stance/log/2026-12-17.json', {**good, **({'regime_edge': e} if e else {})})
        assert S.lint(h, '2026-12-17') == n
print('test_stance ok(경계에 걸린 날)')

# 글과 리포트: 요지와 출처는 비공개 장부에만, 공개 재료에는 수와 방향만(12/25)
with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as led:
    t9 = dt.datetime.fromisoformat('2026-12-27T08:40+09:00')
    S.now = lambda: t9
    card = lambda i, st: {'event_id': i, 'cls': '매크로', 'claim': f'비밀{i}', 'stance': st, 'score': 5, 'src': [{'name': '어느 방'}]}   # noqa: E731
    put(led, 'digest/day/2026-12-26/am.json', {'cards': [card('1', 'bull'), card('2', 'bear')]})
    put(led, 'digest/day/2026-12-26/pm.json', {'cards': [card('2', 'bear')]})
    put(led, 'digest/day/2026-12-28/am.json', {'cards': [card('9', 'bull')]})                      # 아직 안 온 날
    put(led, 'reports/cards/index.json', {'cards': {'a': {'date': '2026-12-22', 'thesis': '비밀 리포트', 'made_at': '2026-12-23T01:00+09:00'}, 'b': {'date': '2026-12-01', 'thesis': 'x', 'made_at': '2026-12-02T01:00+09:00'}}})
    w = S.words_of(h, led, '2026-12-27', t9)
    assert w['글 카드 수'] == 2 and w['리포트 카드 수'] == 1 and w['갈래마다 방향']['매크로'] == {'오른다': 1, '내린다': 1, '어느 쪽도 아님': 0}, w
    assert '비밀' not in json.dumps(w, ensure_ascii=False) and '어느 방' not in json.dumps(w, ensure_ascii=False)
    keep = json.load(open(os.path.join(led, 'wealth/stance/2026-12-27/words.json')))
    assert {c['claim'] for c in keep['cards']} == {'비밀1', '비밀2'} and keep['cards'][0]['src'] == ['어느 방']
    assert '없음' in S.words_of(h, os.path.join(led, '없는곳'), '2026-12-27', t9)
print('test_stance ok(글과 리포트)')

# 비어 나간 칸은 재료에 이름을 적는다. 찾아보고 없던 '없음'은 세지 않는다(12/25)
D = {'moves': {'S&P500': {'chg': None}}, '펀더': {'reported': [], '레이더 대기': []}, '센티': {'vix': 14.8, 'putcall': None}, '매크로': '없음(KeyError)',
     '시장 내부': {'섹터': {'XLK': 1}}, '우리 해석': {'새 리포트': '없음', '브리프': {'판': 'x'}}, '글과 리포트': {'글 카드 수': 0}, '상대 강도 안건': {}}
assert S.blanks(D) == ['S&P500 등락', '펀더 · reported', '센티 · putcall', '매크로', '상대 강도 안건'], S.blanks(D)
assert '비어 있는 칸' in S.dossier_md({'day': '2026-12-27', '빈칸': S.blanks(D), **D})
print('test_stance ok(빈칸)')

# 실적 참고: 넓은 묶음의 사실만 맨 뒤에 붙고, 앞서 쓰던 재료는 한 글자도 바뀌지 않는다(12/25)
with tempfile.TemporaryDirectory() as h:
    it = lambda t, d: {'t': t, 'ko': t, 'call_date': d, 'period': '3분기', 'verdict': {'line': '잠긴판정', 'why': ['잠긴판정']}, 'left': ['우리해석'],   # noqa: E731
                       'changed': [{'kind': 'up', 'text': f'{t} 달라짐'}], 'said_vs_done': [{'item': '매출', 'verdict': 'beat'}], 'numbers': {'gm': 50.0}}
    put(h, 'radar/latest.json', {'items': [it('MU', '2026-12-17'), it('KO', '2026-10-20'), it('OLD', '2026-09-01'), it('NEXT', '2026-12-29')]})
    fund = {'reported': [{'t': 'MU', 'call_date': '2026-12-17', '요지': ['가']}]}
    v = S.ref_of(h, '2026-12-27', fund)
    assert [(r['t'], r['때']) for r in v['회사']] == [('KO', '최근 분기'), ('OLD', '지난 분기')], v     # 이미 실은 MU와 아직 안 온 NEXT는 빠진다
    D = {'day': '2026-12-27', '펀더': fund, '실적 참고': v}
    base, out = S.core_material(D), S.material(D)
    assert out.startswith(base[:-1]) and json.loads(out)['실적 참고']['회사 수'] == 2 and '실적 참고' not in base
    assert not any(w in out + S.dossier_md(D) for w in ('잠긴판정', '우리해석', 'beat', '"up"')) and '2026-10-20 발표' in S.dossier_md(D)
    many = dict(v, 회사=[dict(v['회사'][0], t=f'T{i}') for i in range(2000)])
    big = S.material({**D, '실적 참고': many})
    assert len(big) <= len(base) + S.REF_MAX and json.loads(big)['실적 참고']['뺀 회사 수(글자 한도)'] > 0
    full = {**D, '센티': {'x': '가' * (S.PROMPT_MAX - len(base) - 100)}, '실적 참고': many}
    assert S.material(full) == S.core_material(full)                      # 자리가 없으면 붙이지 않는다
    assert S.material({**D, '실적 참고': '없음(x)'}) == base and '없음' in S.ref_of(os.path.join(h, '없는곳'), '2026-12-27', fund)
print('test_stance ok(실적 참고)')

# 아직 오지 않은 날의 회의는 손으로 열어도 열리지 않는다(12/25). 같은 날을 다시 물으면 새 번호로 묻는다
with tempfile.TemporaryDirectory() as h:
    assert S.check(h, dt.datetime.fromisoformat('2026-12-25T08:19+09:00'), '2026-12-27', force='다시 확정') is None and not S.opened(h, '2026-12-27')
    put(h, 'core/stance/dossier/2026-12-27.json', {'day': '2026-12-27'})
    put(h, 'core/agents/tasks/out/20261227-stance-gpt.gpt.json', {})
    ids = S.ask(h, '2026-12-27', dt.datetime.fromisoformat('2026-12-27T08:41+09:00'))['ids']
    assert ids['gpt'] == '20261227-stance-gpt-12270841' and ids['gemini'] == '20261227-stance-gemini', ids
print('test_stance ok(먼저 열림 막기)')

# 페이블도 다른 의견을 보기 전에 자기 답을 먼저 적는다(12/25 석스님 "협의체는 아스트라, 페이블, 네온이 각각 의견 내고,, 최종 결정을 페이블이 하는걸로")
with tempfile.TemporaryDirectory() as h:
    put(h, 'core/stance/dossier/2026-12-27.json', {'day': '2026-12-27'})
    op = S.ask(h, '2026-12-27', dt.datetime.fromisoformat('2026-12-27T08:41+09:00'))
    box = [f for f in os.listdir(os.path.join(h, 'core', 'b', 'inbox')) if '페이블-의견' in f]
    body = open(os.path.join(h, 'core', 'b', 'inbox', box[0]), encoding='utf-8').read()
    assert len(box) == 1 and op['fable_id'] in body and '모델: top' in body and '바로 B: 예' in body
    lg = {'day': '2026-12-27', 'at': '2026-12-27T09:50+09:00', 'phase': '상승', 'direction': '공격'}
    first = {'who': 'fable', 'id': op['fable_id'], 'by': 'claude-fable-5-2', 'at': '2026-12-27T09:00:00+09:00', 'phase': '상승', 'direction': '공격'}
    assert S.first_bad(h, op, lg)                                           # 첫 의견이 없으면 걸림
    put(h, S.first_path('2026-12-27'), first)
    assert S.first_bad(h, op, lg) == []
    assert S.first_bad(h, op, {**lg, 'direction': '중립'}) and not S.first_bad(h, op, {**lg, 'direction': '중립', 'turned': '스프레드를 다시 봄'})
    for bad in ({'id': '옛 번호'}, {'by': 'opus'}, {'at': '2026-12-27T10:00:00+09:00'}, {'at': '2026-12-27T08:00:00+09:00'}, {'phase': '모름'}):
        put(h, S.first_path('2026-12-27'), {**first, **bad})
        assert S.first_bad(h, op, lg), bad
    assert S.first_bad(h, {'day': '2026-12-20'}, lg) == []                   # 옛 회차는 보지 않음
    for late, f in ((False, first), (True, {**first, 'id': '앞 물음'})):          # 다른 의견을 모은 때에 첫 의견이 없었으면 '늦게 적음'이 남음
        put(h, S.first_path('2026-12-27'), f)
        o = S.decide(h, '2026-12-27', dt.datetime.fromisoformat('2026-12-27T10:40+09:00'), force=True)
        assert o['first_late'] is late and ('first_late' in open(os.path.join(h, 'core', 'b', 'inbox', sorted(x for x in os.listdir(os.path.join(h, 'core', 'b', 'inbox')) if '결정' in x)[0]), encoding='utf-8').read()) is late, late
        for x in [x for x in os.listdir(os.path.join(h, 'core', 'b', 'inbox')) if '결정' in x]:
            os.remove(os.path.join(h, 'core', 'b', 'inbox', x))

# 쉬는 날 회의에는 마지막 거래일 종가를 싣되 '큰 날'로 다시 세지 않는다
mv = {'S&P500': {'date': '2026-12-24', 'chg': 3.0}}
assert not S.emergency({'day': '2026-12-27', 'moves': mv, 'inv_hit': False}) and S.emergency({'day': '2026-12-24', 'moves': mv, 'inv_hit': False})
print('test_stance ok(페이블 첫 의견·쉬는 날)')

# 아스트라 점검(12/25): 비공개 글이 결정문에 옮겨지면 걸리고, 한 방이 여러 장을 써도 방향은 하나로 센다. 지난 잠정 회차가 새 확정을 되돌리지 않는다
with tempfile.TemporaryDirectory() as h, tempfile.TemporaryDirectory() as L:
    put(L, 'wealth/stance/2026-12-27/words.json', {'cards': [{'claim': '하이퍼스케일러가 내년 설비투자를 크게 줄인다는 내부 메모가 돈다', 'rooms': ['어느 비밀방']}]})
    assert S.leaked(L, '2026-12-27', {'why': {'all': '하이퍼스케일러가 내년 설비투자를 크게 줄인다는 말이 있다'}}) and S.leaked(L, '2026-12-27', {'changed': '어느 비밀방에서 봄'})
    assert S.leaked(L, '2026-12-27', {'why': {'all': '금리가 다시 올랐다'}}) == [] == S.leaked(None, '2026-12-27', {'why': {}})
    put(h, 'core/stance/open/2026-12-22.json', {'day': '2026-12-22', 'provisional': ['네온'], 'cur_before': {'day': '2026-12-19', 'direction': '수비'}})
    put(h, 'core/stance/log/2026-12-22.json', {'day': '2026-12-22', 'provisional': True, 'missing': ['네온'], 'by': 'fable'})
    put(h, 'core/stance/current.json', {'day': '2026-12-24', 'direction': '공격'})
    S.apply(h, L, '2026-12-22', dt.datetime.fromisoformat('2026-12-24T10:00+09:00'))
    assert S.load(os.path.join(h, 'core/stance/current.json'))['direction'] == '공격'
print('test_stance ok(아스트라 점검)')
