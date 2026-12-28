"""python3 fund/tests/test_read.py — 새 어닝콜 찾기, 한 번만 맡기기, 답 검사, 결론 내기. AI는 부르지 않는다"""
import copy, datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import read as R

d = tempfile.mkdtemp(); hub, L = d + '/hub', d + '/L'
def put(p, x): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(x, open(p, 'w'), ensure_ascii=False)
row = lambda t, why, rk, e='wait': dict(t=t, n=t + '사', st='ok', why=why, rk=rk, entry=e)
put(hub + '/fund/index.json', {'rows': [row('NEW', 'moat', 'none'), row('OLD', 'moat', 'old'), row('BUY', None, 'solid', 'buy'), row('SAME', 'moat', 'check'), row('PX', 'price', 'none'), row('GONE', 'moat', 'none')]})
M = {t: {'call': '2026-10-20'} for t in ('OLD', 'BUY', 'SAME')}
for p in ('digest/calls/2026-10-21-NEW', 'fund/digest/calls/2027-01-20-OLD', 'fund/digest/calls/2026-10-20-OLD', 'digest/calls/2027-01-21-BUY', 'digest/calls/2026-10-20-SAME', 'digest/calls/2027-01-22-PX'): put(f'{L}/{p}.json', {})
go, miss = R.due(L, hub, M)
assert {t: v[1] for t, v in go.items()} == {'NEW': '2026-10-21', 'OLD': '2027-01-20', 'BUY': '2027-01-21'} and miss == ['GONE'], (go, miss)

R.ASKED, R.MOAT = d + '/asked.json', d + '/moat.json'; put(R.MOAT, {'_': '', 't': M})
now = dt.datetime(2027, 1, 22, 23, tzinfo=R.KST)
part, rest, _ = R.ask(L, now, True, hub); assert part == ['NEW', 'OLD', 'BUY'] and not rest
letter = open(next(os.scandir(hub + '/core/signal/a-takeover/inbox')).path).read(); assert 'digest/calls/2027-01-21-BUY.json' in letter
assert R.ask(L, now, True, hub)[0] == [] and R.ask(L, now + dt.timedelta(days=4), False, hub)[0] == part      # 답이 없으면 나흘 뒤 다시

A = lambda *a, at='10:00': {'at': f'2027-01-23T{at}:00+09:00', 'q': [{'a': x} for x in a]}
P = ('pass',) * 3
r = {'t': 'NEW', 'call': '2026-10-21', 'me': A(*P), 'as_': A('pass', 'check', 'pass', at='11:00'), 'say': {'line': 'ㄱ', 'q': [{'text': 'ㄴ', 'other': 'ㄷ'}] * 3, 'against': 'ㄹ', 'up': 'ㅁ', 'signal': {'what': 'ㅂ', 'by': '2월', 'p': 20}}}
assert not R.bad(r); e = R.entry(r); assert (e['a'], e['who'], [q['a'] for q in e['q']]) == ('split', '클로드', ['pass', 'split', 'pass']) and e['q'][0]['other'] is None
x = copy.deepcopy(r); x['me']['q'][0]['a'] = 'check'; assert R.entry(x)['a'] == 'check'
x = copy.deepcopy(r); x['me']['at'] = '2027-01-23T12:00:00+09:00'; assert R.bad(x)                       # 아스트라의 답을 본 뒤 쓴 답은 받지 않는다
x = copy.deepcopy(r); x['as_'] = A(*P, at='11:00'); assert len(R.bad(x)) == 3                             # 둘 다 통과면 반대를 보고 한 번 더
x |= {'brief': '반대', 'me2': A(*P), 'as_2': A(*P)}; assert not R.bad(x) and R.entry(x)['a'] == 'solid' and R.entry(x)['first']
x['as_2'] = A('pass', 'pass', 'check'); assert R.entry(x)['a'] == 'split'

T = json.load(open(os.path.join(os.path.dirname(R.__file__), 'moat.json')))['t']                          # 지금까지 사람이 맞춘 결과와 같은 결론이 나오는가
for t, o in T.items():
    k = {n: A(*[q[n] for q in o['q']]) for n in ('me', 'as_')}; f = o.get('first')
    v = R.entry({'call': o['call'], **({n: A(*f[n]) for n in k} | {n + '2': k[n] for n in k} if f else k), 'brief': None, 'say': {**o, 'q': o['q']}})
    got = (v['a'], v['who'], [q['a'] for q in v['q']]); want = (o['a'], o['who'], [q['a'] for q in o['q']])
    if got != want: print('다름', t, want, got)
print('통과 test_read')
