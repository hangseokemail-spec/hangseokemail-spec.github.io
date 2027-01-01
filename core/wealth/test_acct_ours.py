"""python3 test_ours.py : acct_ours.py의 묵은 값 빼기, 읽지 못함과 없음 가르기, 답 검사."""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acct_ours as U
now = dt.datetime(2027, 1, 1, 13, tzinfo=dt.timezone(dt.timedelta(hours=9)))
def put(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(json.dumps(x, ensure_ascii=False))
with tempfile.TemporaryDirectory() as d:
    H, L = d + '/h', d + '/l'
    e = lambda got, c, m, up, dn: {'got': got, 'eps_trend': {'+1y': {'current': c, '30daysAgo': m}}, 'eps_revisions': {'+1y': {'upLast30days': up, 'downLast30days': dn}}}
    put(H + '/core/data/yf_est.json', {'data': {'AAA': e('2026-12-31', 9, 10, 6, 0), 'OLD': e('2026-12-20', 9, 10, 0, 6), 'NEG': e('2026-12-31', -0.4, 0.5, 0, 0)}})
    put(H + '/core/data/gap.json', {'asof': '2026-12-30', 'up': [], 'down': []})
    put(L + '/radar/v3/pool/AAA/FY1.json', {'call_date': '2026-05-01', 'verdict': {'why': ['옛']}}); put(L + '/radar/v3/pool/AAA/FY2.json', {'call_date': '2026-11-01', 'verdict': {'why': ['새']}})
    put(L + '/radar/v3/pool/OLD/FY1.json', {'call_date': '2026-05-01', 'verdict': {'why': ['옛']}})
    out = lambda age: {'side': 'up', 'easy': 'x', 'age': age, 'h': 5}
    web = lambda p: {'firm': {'date': '2026-12-30', 'grade': 1, 'passed': 1, 'rules': {'R': {'state': 'wait'}}, 'outer': [out(0), out(1), out(8)]}} if 'plan?t=AAA' in p else None if 'plan?t=NEG' in p else {}
    o, lost = U.ours(H, L, ['AAA', 'OLD', 'NEG'], now, web); s = o['stocks']
    assert s['AAA']['radar']['verdict'] == ['새'] and '조심' in s['AAA']['est'], s['AAA']
    assert 'radar' not in s['OLD'] and 'est' not in s['OLD'] and len([x for x in s['OLD']['없는 것'] if '뺌' in x]) == 2
    assert '한 달 변화%' not in s['NEG']['est'], '적자가 낀 비율'
    assert any('읽지 못함' in x for x in lost) and not any('AAA: 읽지' in x for x in lost), lost
    assert [x['age'] for x in s['AAA']['timing']['켜진 바깥 신호']] == [1], '오래 켜진 신호와 꺼진 신호는 뺌'
    firm = lambda **k: U.timing('AAA', now, lambda p: {'firm': {'date': '2026-12-31', 'grade': 1, 'rules': {'R': {'state': 'buy', 'ok': False, 'line': 1, 'out': 2}, 'B': {'state': 'buy', 'ok': True, 'line': 3}, 'C': None}, **k}})
    assert firm(passed=0)[0] is None and '확인된 조건이 없음' in firm(passed=0)[1] and firm()[0] is None, '확인되지 않은 회사의 값은 받지 않음'
    assert list(firm(passed=1)[0]['켜진 눌림 매수(이 회사의 과거로 확인된 것만)']) == ['B'], '확인된 회사라도 확인되지 않은 규칙은 뺌'
    assert firm(passed=1, grade=0)[0]['켜진 눌림 매수(이 회사의 과거로 확인된 것만)'] == '없음', '최근에 약해진 회사의 값은 받지 않음'
    U.WAIT.add('AAA'); assert firm(passed=1)[0]['켜진 눌림 매수(이 회사의 과거로 확인된 것만)'] == '없음' and any('다시 재는 중' in e for e in U.answer_errors({'account': 'z', 'ours': [{'ticker': 'AAA', 'app': '지금 사?', 'value': '3', 'at': '2026-12-31', 'moved': '줄이는 쪽'}]}, o, [])); U.WAIT.discard('AAA')
    assert U.timing('AAA', now, lambda p: {'firm': {'date': '2026-12-31', 'passed': 1, 'rules': None}})[0], '값이 비어도 멈추지 않음'
    row = {'ticker': 'AAA', 'app': '이익 전망(실적 레이더)', 'value': '9', 'at': '2026-12-31', 'moved': '줄이는 쪽'}
    ok = {'account': 'z', 'target': [{'ticker': 'AAA'}], 'ours': [row], 'trades': [{'ticker': 'AAA', 'better': '추천이 낫다', 'why': '까닭'}]}
    assert not U.answer_errors(ok, o, ['AAA'])
    assert U.answer_errors({**ok, 'ours': []}, o, ['AAA']) and U.answer_errors({**ok, 'trades': []}, o, ['AAA']) and U.answer_errors({**ok, 'ours': [{**row, 'moved': '?'}]}, o, [])
    mk = {**o, 'market': {'지표': {'app': 'Daily 경제 지표', 'at': '2026-12-31', 'v': 9}}}
    assert U.answer_errors({**ok, 'ours': [{**row, 'app': 'Daily 경제 지표'}]}, mk, []), '그 회사의 카드 없이 시장 지표만으로 사고팔지 못함'
    assert not U.answer_errors({**ok, 'ours': [{**row, 'app': 'Daily 경제 지표'}, row]}, mk, [])
    put(L + '/wealth/acct/meet/k/dossier.json', {'ours': o, 'accounts': {'z': {'rec': {'rows': [{'t': 'AAA'}]}, 'now': {}}}})
    assert U.lacking(L, {'key': 'k'}, [{'account': 'z', 'target': [{'ticker': 'ZZZ'}], 'ours': []}]), '추천에서 빼는 종목도 카드로 답함'
    assert U.traded({'rows': [{'t': 'A', 'rec': 40, 'part': 30}, {'t': 'B', 'rec': 10, 'part': 12}, {'t': 'C', 'rec': 10, 'now': None}, {'t': '현금', 'rec': 0, 'now': 30}]}) == ['A', 'C']
    c = {'stocks': {'AAA': {'est': {'app': 'E', 'at': '2026-12-31', '변화%': -10.04, '몇 배': 37.6}, 'radar': {'app': 'R', 'at': '2026-11-03', 'verdict': ['성장 빨라짐(+38%→+58%)']}, 'reports': {'app': 'P', 'rows': [{'date': '2026-12-01', 't': '목표 50'}, {'date': '2026-12-09', 't': '목표 70'}]}, '안에 든 회사': {'BBB': {'est': {'at': '2026-12-31', '석 달 변화%': 16.9}}}}}, 'market': {'지표': {'app': 'M', 'at': '2026-12-31', 'now': [{'n': '금리', 'v': 4.2, 'u': '%'}]}}}
    for app, v, at, want in (('E', '-10%', '2026-12-31', 0), ('E', '10% 줄었다', '2026-12-31', 0), ('E', '+10%', '2026-12-31', 1), ('E', '10% 늘었다', '2026-12-31', 1), ('E', '37.6배', '2026-12-31', 0), ('E', '45% 성장', '2026-12-31', 1),
                              ('R', '38%에서 58%로 성장 빨라짐', '2026-11-03', 0), ('R', '성장 빨라짐', '2026-12-31', 1), ('R', '모두가 좋다고 말함', '2026-11-03', 1), ('안에 든 회사', '석 달 16.9%', '2026-12-31', 0), ('M', '4.2%', '최근', 1), ('M', '금리 4.2%', '2026-12-31', 0), ('없는 앱', '1', '2026-12-31', 1), (None, '37.6', '2026-12-31', 1), ('E', '37.6%', '2026-12-31', 1), ('P', '목표 50', '2026-12-01', 0), ('P', '목표 50', '2026-12-09', 1)):
        e = U.made_up({'ticker': 'AAA', 'app': app, 'value': v, 'at': at}, c)
        assert len(e) == want, (app, v, at, e)
    for v, want in (('BBB 석 달 변화 16.9%', 0), ('BBB 석 달 변화 17.9%', 1)):      # ETF는 안에 든 회사의 값을 그 앱 이름으로 적어도 된다
        assert len(U.made_up({'ticker': 'AAA', 'app': '이익 전망(실적 레이더)', 'value': v, 'at': '2026-12-31'}, c)) == want
    assert U.lacking(L, {'key': '없는 회의'}, [{'account': 'a1'}]), '자료를 못 읽으면 통과시키지 않음'
print('통과')
