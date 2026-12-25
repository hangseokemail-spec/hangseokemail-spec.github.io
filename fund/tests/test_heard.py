"""python3 fund/tests/test_heard.py: 확인된 소식 받기, 판단 맞추기, 화면 문장, 거두기와 다시 묻기, 매출 전망 바꾸기. AI와 바깥 연결은 부르지 않는다"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import heard as E, reguide as G
lane, N = E.lane, E.N
lane.matched = lambda *a: True      # 원문과 맞춘 기록은 공용 길의 시험이 본다
G.ON = True      # 꺼 둔 길도 시험은 한다
NOW, DAY = '2026-12-25T12:00:00+09:00', '2026-12-23'


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(d, open(p, 'w'), ensure_ascii=False)


def item(i, on=('AAA',), **k):
    return dict(id=f'n0{i}', about='회사', on=list(on), kind='소식', line='회사가 큰 공장 하나를 닫는다고 발표했다.', why='이익률이 달라지는지', dir='나쁨', sure='확인', day=DAY, seen='회사 발표', nums=[], part='이익률', roots=1, src=[dict(name='회사', url='https://ir.aaa.com/1')], open=True) | k


def hub(entry='wait', end='2026-09-30', st='ok'):
    d = tempfile.mkdtemp(); h, L = d + '/hub', d + '/L'; os.makedirs(L + '/wealth')
    put(h + '/fund/index.json', dict(built=NOW, rows=[dict(t=t, n=t + '사', st=st, entry=entry, end=end, g=0, s='기술', g5=.05, m=.2) for t in ('AAA', 'BBB', 'CCC')]))
    put(h + '/fund/g0.json', {t: dict(gs=[[0, .06, .1]] * 5, ms=[.2, .2, .2, .2, .21], dmr=.02, said=dict(date='2026-10-20', guide=[dict(item='4분기 매출', value='10억 달러')])) for t in ('AAA', 'BBB', 'CCC')})
    return h, L


class AI:
    def __init__(s, **a): s.a, s.q = dict(check='흔듦', part='이익률', dir='작아짐', span='여러 해', settle='실적', why='몰래 적은 이유') | a, []
    def __call__(s, step, system, user):
        s.q.append(user); return json.dumps([dict(s.a, id=str(i + 1)) for i in range(user.count('저울의 추정: '))])


def send(L, *x, now=NOW): lane.put(L, 'news', list(x), now)
def go(h, L, ai, now=NOW): E.run(L, h, now, ai); return json.load(open(h + '/fund/heard.json'))
def used(L): return {r['id']: r for r in map(json.loads, open(lane.home(L, 'used', 'fund.jsonl')))}


# 1. 확인된 나쁜 소식: 문장은 코드가 붙이고, AI의 이유는 공개되지 않으며, 보낸 쪽에 답한다
h, L = hub(); send(L, item(1)); ai = AI(); o = go(h, L, ai); r = o['rows']['AAA'][0]
assert o['ok'] and r['check'] == '흔듦' and r['note'] == '앞으로의 이익률이 추정보다 낮을 수 있습니다.' and r['span'] == '여러 해' and r['settle'] == '다음 실적 발표' and '몰래' not in json.dumps(o, ensure_ascii=False)
assert used(L)['n01']['did'] == '반영' and '10억 달러' in ai.q[0]                                   # 회사가 이미 말한 전망을 보여 준다
go(h, L, ai); assert len(ai.q) == 1                                                                # 같은 것은 다시 묻지 않는다
s = json.loads(open(L + '/fund/heard/score.jsonl').readline()); assert (s['est'], s['until'], s['min'], s['dir']) == (.2, '2027-09', .01, '작아짐') and set(s['peer']) == {'BBB', 'CCC'}

# 2. 받지 않는 것: 소문과 의견, 한 곳 보도, 같은 기사를 옮긴 둘, 판정하지 않는 회사
P = dict(seen='기사 원문', sure='보도')
for k, how in ((dict(sure='의견'), None), (P, None), (P | dict(origins=['로이터', '블룸버그']), None), (P | dict(sure='확인'), None), (P | dict(sure='확인', origins=['로이터', '블룸버그']), '보도'), (dict(seen='측정 기관'), '발표'), (dict(seen='당사자 발표'), '발표'), ({}, '발표')):
    assert E.how(item(1) | k) == how, k
h, L = hub(); send(L, item(1, **P), item(2, on=['ZZZ'])); ai = AI(); o = go(h, L, ai); u = used(L)
assert not o['rows'] and not ai.q and u['n01']['did'] == '참고' and u['n02']['did'] == '안씀'

# 3. 비공개: 유료 매체와 방 주소는 빼고, 남는 것이 없으면 올리지 않는다
src = [dict(name='디인포메이션', url='https://www.theinformation.com/a'), dict(name='방', url='https://t.me/x/1')]
h, L = hub(); send(L, item(1, src=src), item(2, open=False), item(3, src=src + [dict(name='SEC', url='https://www.sec.gov/a')])); o = go(h, L, AI())
assert [r['id'] for r in o['rows']['AAA']] == ['news/n03'] and [x['name'] for x in o['rows']['AAA'][0]['src']] == ['SEC'] and 'theinformation' not in json.dumps(o) and 't.me' not in json.dumps(o)

# 4. AI가 그대로라고 해도 확인된 악재는 사실을 남긴다. 좋은 소식은 흔들 때만. 방향을 모르면 모른다고 적는다
h, L = hub(); send(L, item(1), item(2, dir='좋음')); o = go(h, L, AI(check='그대로', same='작음'))
assert [(r['id'], r['check'], r['note']) for r in o['rows']['AAA']] == [('news/n01', '그대로', E.SAME['작음'])]
h, L = hub(); send(L, item(1, dir='좋음')); assert '아직 알 수 없습니다' in go(h, L, AI(dir='모름'))['rows']['AAA'][0]['note'] and json.loads(open(L + '/fund/heard/score.jsonl').readline())['skip'] == '방향 미정'
h, L = hub(); send(L, item(1), item(2, dir='좋음')); o = go(h, L, AI(check='끝남')); assert [(r['id'], r['check']) for r in o['rows']['AAA']] == [('news/n01', '확인 중')] and not o['ok']   # 분기가 안 왔는데 끝났다는 답은 받지 않는다
h, L = hub(end='2026-12-24'); send(L, item(1)); assert not go(h, L, AI(check='끝남'))['rows']

# 5. AI가 멈추거나 답이 어긋나면 ok를 내리고 악재는 확인 중으로
def boom(*a): raise RuntimeError('비밀 글')
h, L = hub(); send(L, item(1)); o = go(h, L, boom); assert not o['ok'] and o['rows']['AAA'][0]['check'] == '확인 중' and '비밀' not in open(L + '/fund/heard/state.json').read()
h, L = hub(); send(L, item(1)); o = go(h, L, lambda *a: json.dumps([dict(AI().a, id='1')] * 2)); assert o['rows']['AAA'][0]['check'] == '확인 중'

# 6. 고쳐 오면 다시 묻고, 거두면 뺀다. 자료가 멈추면 마지막 것을 두고 ok만 내린다
h, L = hub(); send(L, item(1)); ai = AI(); go(h, L, ai); send(L, item(1, line='회사가 공장 두 개를 닫는다고 발표했다.')); go(h, L, ai); assert len(ai.q) == 2
late = '2026-12-27T12:00:00+09:00'; o = go(h, L, ai, late); assert not o['ok'] and o['rows'] and o['good'] == NOW
send(L, dict(id='n01', off=True), now=late); o = go(h, L, ai, late); assert o['ok'] and not o['rows'] and used(L)['n01']['why'].startswith('거둔')
h, L = hub(); send(L, item(1)); ai = AI(); go(h, L, ai); x = json.load(open(h + '/fund/index.json')); x['rows'][0]['end'] = '2026-12-31'; put(h + '/fund/index.json', x); go(h, L, ai); assert len(ai.q) == 2   # 새 분기가 들어오면 다시 묻는다
h, L = hub(); send(L, item(1), item(2, dir='좋음')); ai = AI(); go(h, L, ai); n = '2027-05-01T12:00:00+09:00'; send(L, item(9, on=['BBB']), now=n); o = go(h, L, ai, n); assert [r['id'] for r in o['rows']['AAA']] == ['news/n01'] and len(ai.q) == 2   # 120일 뒤 악재만 다시 묻는다

# 7. '사세요' 회사의 나쁜 소식: 답은 두고 다시 읽기를 한 번 맡긴다. 소식을 뺀 답과 견준 결과만 적는다
h, L = hub('buy'); send(L, item(1)); o = go(h, L, AI()); go(h, L, AI()); assert o['rows']['AAA'][0]['again'] == '읽는 중' and len(os.listdir(h + '/core/b/inbox')) == 1
ok, no = ['pass'] * 3, ['pass', 'check', 'pass']
for w, wo, say in ((ok, ok, '그대로 탄탄'), (no, ok, '걸림'), (no, no, '가릴 수 없음')):
    put(L + '/fund/heard/reread/AAA-news-n01-1-2026-09-30.json', {'with': dict(me=w, as_=ok), 'without': dict(me=wo, as_=ok)}); assert go(h, L, AI())['rows']['AAA'][0]['again'] == say

# 8. 매출 전망 바꾸기: 원문 숫자, 기간, 단위, 옛 전망이 모두 맞을 때만
C = dict(call_date='2026-10-20', guide=[dict(item='4분기 매출', metric='revenue', unit='USD_B', lo=4.4, hi=4.6, period='FY2026Q4'), dict(item='4분기 클라우드 매출', metric='revenue', unit='USD_B', lo=1, hi=1, period='FY2026Q4')])
T = 'We now expect total revenue of $4.1 billion to $4.3 billion for the fourth quarter, replacing our prior outlook. ' * 5
x = item(1, nums=[dict(what='4분기 매출 전망', v=42, u='억 달러', period='2026Q4')]); A = dict(found=True, total=True, period='FY2026Q4', unit='USD_B', lo=4.1, hi=4.3, replaces=True, withdrawn=False); g = G.periods(x, C)[0]; assert g is C['guide'][0]
ch = lambda **k: G.check(A | k, x, g, T, N.fits)
assert ch()[0] == dict(lo=4.1, hi=4.3, unit='USD_B') and ch(unit='USD_M')[1] == '원문에 없는 숫자' and abs(ch(unit='USD_M', lo=4100, hi=4300)[0]['lo'] - 4.1) < 1e-9 and ch(lo=4.0)[1] == '원문에 없는 숫자' and ch(period='FY2027Q4')[1] == '기간이 다름' and ch(total=False)[1] and ch(replaces=False)[1] and ch(lo=4.3, hi=4.3)[1] == '두 AI의 숫자가 다름' and ch(withdrawn=True)[1] == '전망을 거뒀다는 말이 원문에 없음'
assert G.check(A | dict(withdrawn=True), x, g, 'The company is withdrawing its fiscal 2026 guidance. ' * 9, N.fits)[0]['gone']
assert G.check(A, x, g, 'We now expect revenue of between $4.1 and $4.3 billion. ' * 9, N.fits)[0] and G.check(A, x | dict(nums=x['nums'] + [dict(what='매출총이익률', v=50, u='%', period='2026Q4'), dict(what='매출 증가율', v=12, u='%', period='2026Q4')]), g, T, N.fits)[0]
e = dict(id='k', rev=1, call='2026-10-20', period='FY2026Q4', day=DAY, lo=4.1, hi=4.3, unit='USD_B'); c = G.patch('AAA', [C], dict(t=dict(AAA=[e])))[-1]
assert (c['guide'][0]['lo'], c['guide'][0]['value']) == (4.1, '41억 달러~43억 달러(12월 23일 새로 냄)') and C['guide'][0]['lo'] == 4.4 and len(G.patch('AAA', [C], dict(t=dict(AAA=[e | dict(gone=True)])))[-1]['guide']) == 1
assert G.patch('AAA', [C | dict(call_date='2027-01-20')], dict(t=dict(AAA=[e])))[-1]['guide'][0]['lo'] == 4.4        # 새 어닝콜이 들어오면 쓰지 않는다
G.P = tempfile.mkdtemp() + '/r.json'; h, L = hub(); put(L + '/radar/cards_api/2026-10-20-AAA.json', C); send(L, x); E.check.page = lambda u, ua: (u, T)
ai = lambda s, sy, us: json.dumps(A) if '매출 전망**만' in sy else AI()(s, sy, us)
o = go(h, L, ai); assert '다음 계산에서' in o['rows']['AAA'][0]['note']; y = json.load(open(h + '/fund/index.json')); y['built'] = '2026-12-25T13:00+09:00'; put(h + '/fund/index.json', y); o = go(h, L, ai); assert '다시 계산했습니다' in o['rows']['AAA'][0]['note'] and o['rows']['AAA'][0]['check'] == '바꿈' and used(L)['n01']['where'].startswith('회사 전망') and json.load(open(G.P))['t']['AAA'][0]['was'] == [4.4, 4.6]
assert G.patch('AAA', [C])[-1]['guide'][0]['lo'] == 4.1; send(L, dict(id='n01', off=True)); go(h, L, ai); assert G.patch('AAA', [C])[-1]['guide'][0]['lo'] == 4.4      # 거둔 소식으로 바꾼 전망은 되돌린다
open(G.P, 'w').write('<<<<'); assert G.patch('AAA', [C]) == [C]                                 # 파일이 깨져도 날마다 하는 계산은 이어진다
os.remove(G.P); F = dict(item='연간 매출', metric='revenue', unit='USD_B', lo=16, hi=17, period='FY2026'); C2 = C | dict(guide=C['guide'] + [F]); x2 = x | dict(nums=x['nums'] + [dict(what='연간 매출 전망', v=152.5, u='억 달러', period='FY2026')])
T2 = T + 'We expect fiscal 2026 revenue of $15.0 billion to $15.5 billion. '; both = lambda s, sy, us: json.dumps(A | (dict(period='FY2026', lo=15.0, hi=15.5) if '기간: FY2026\n' in us else {})) if '매출 전망**만' in sy else AI()(s, sy, us)
for page, say in ((lambda u, ua: (u, T2), [4.1, 1, 15.0]), (lambda u, ua: ('https://news.example.com/1', T2), [4.4, 1, 16])):      # 분기와 연간을 함께 바꾼다. 다른 곳으로 넘어간 주소는 쓰지 않는다
    h, L = hub(); put(L + '/radar/cards_api/2026-10-20-AAA.json', C2); send(L, x2); E.check.page = page; G.P = tempfile.mkdtemp() + '/r.json'; go(h, L, both); assert [g['lo'] for g in G.patch('AAA', [C2])[-1]['guide']] == say, say

# 9. 점검에서 찾은 것들
h, L = hub('buy'); send(L, item(1)); go(h, L, AI()); put(L + '/fund/heard/reread/AAA-news-n01-1-2026-09-30.json', {'with': dict(me=ok, as_=ok), 'without': dict(me=ok, as_=ok)}); send(L, item(1, line='회사가 모든 공장을 닫는다고 발표했다.')); o = go(h, L, AI()); assert o['rows']['AAA'][0]['again'] == '읽는 중'      # 고쳐 온 소식에 옛 읽기를 붙이지 않는다
h, L = hub('buy'); send(L, item(1), item(2, line='회사가 큰 고객을 잃었다고 발표했다.'), item(3, dir='좋음')); put(L + '/fund/heard/reread/AAA-news-n02-1-2026-09-30.json', {'with': dict(me=no, as_=ok), 'without': dict(me=ok, as_=ok)}); o = go(h, L, AI()); assert len(os.listdir(h + '/core/b/inbox')) == 1 and [r['id'] for r in o['rows']['AAA']] == ['news/n02', 'news/n01', 'news/n03']   # 걸린 소식이 맨 앞, 좋은 소식은 뒤
h, L = hub('buy'); send(L, item(1), item(2, line='회사가 큰 고객을 잃었다고 발표했다.')); go(h, L, AI(check='그대로', same='작음')); assert len(os.listdir(h + '/core/b/inbox')) == 2      # 나쁜 소식마다 한 장, '그대로'여도 맡긴다
h, L = hub(); send(L, item(1)); n = '2027-04-26T12:00:00+09:00'; go(h, L, AI()); lane.put(L, 'news', [item(9, on=['BBB'])], n); o = go(h, L, AI(check='끝남'), n); assert o['rows']['AAA'] and not o['ok']      # 120일이 지나도 새 분기 없이는 끝나지 않는다
h, L = hub(); put(L + '/share/check.json', dict(ok=False)); send(L, item(1)); o = go(h, L, AI()); assert not o['ok'] and o['rows']
h, L = hub(); send(L, item(1)); go(h, L, AI()); put(lane.home(L, 'out', 'news.json'), dict(rules='lane/1', seq=0, items=[], made=NOW, **{'from': 'news'})); o = go(h, L, AI()); assert not o['ok'] and o['rows']      # 말없이 모두 사라지면 고장으로 본다
h, L = hub(); y = json.load(open(h + '/fund/index.json')); y['rows'][0]['st'] = 'partial'; put(h + '/fund/index.json', y); send(L, item(1), item(2, dir='좋음')); ai = AI(); o = go(h, L, ai); assert [(r['id'], r['check']) for r in o['rows']['AAA']] == [('news/n01', '사실')] and not ai.q and used(L)['n01']['did'] == '반영'      # 판정하지 않는 회사는 나쁜 소식의 사실만
h, L = hub('buy'); send(L, item(1)); os.makedirs(h + '/core'); open(h + '/core/b', 'w').close()
try: go(h, L, AI()); assert 0
except OSError: assert json.load(open(L + '/fund/heard/state.json'))['items']                  # 편지를 못 써도 판단은 남는다

# 10. 꺼 둔 동안은 기록만 한다. 공개 파일에는 아무것도 남기지 않고 답도 그대로다
G.ON = False; G.P = os.path.join(E.H, 'reguide.json'); h, L = hub(); put(L + '/radar/cards_api/2026-10-20-AAA.json', C); send(L, x); E.check.page = lambda u, ua: (u, T); o = go(h, L, lambda s, sy, us: json.dumps(A) if '매출 전망**만' in sy else AI()(s, sy, us))
assert o['rows']['AAA'][0]['check'] == '흔듦' and json.load(open(L + '/fund/heard/reguide.json'))['t']['AAA'] and G.patch('AAA', [C]) == [C] and not os.path.exists(os.path.join(E.H, 'reguide.json'))
# 11. 새는 길: 열쇠가 붙은 주소, 나눠 준 문서, 편지 속 지시
bad = [dict(name='문서', url='https://ir.aaa.com/x?token=abc'), dict(name='공유', url='https://docs.google.com/d/1'), dict(name='로그인', url='https://a:b@ir.aaa.com/1')]; assert not E.sources(item(1, src=bad)) and E.sources(item(1, src=bad + [dict(name='회사', url='https://ir.aaa.com/1')])) == [dict(name='회사', url='https://ir.aaa.com/1')]
# 12. 채점: 같은 회사, 지표, 방향, 기간은 하나. 지난 소식에는 오늘의 추정을 붙이지 않는다
h, L = hub(); send(L, item(1), item(2)); go(h, L, AI()); assert sum(1 for _ in open(L + '/fund/heard/score.jsonl')) == 1
h, L = hub(); send(L, item(1, day='2026-11-01')); go(h, L, AI()); assert json.loads(open(L + '/fund/heard/score.jsonl').readline())['skip'] == '지난 소식'
# 13. 지난 소식 넣기: 당사자 주소가 아니면 공식으로 치지 않고, 기사 하나는 한 곳으로만 센다
f = dict(t='AAA', what='회사가 공장 하나를 닫는다고 발표했다.', day=DAY, part='이익률', dir='작아짐', why='이익률이 달라지는지', press=[])
L = hub()[1]; put(L + '/fund/heard/back/out-1.json', dict(facts=[f | dict(official=dict(who='글', url='https://example.org/post')), f | dict(press=[dict(name='Reuters, Bloomberg', url='https://x.com/a')]), f | dict(press=[dict(name='로이터', url='https://www.reuters.com/a'), dict(name='CNBC', url='https://www.cnbc.com/a')]), f | dict(official=dict(who='SEC', url='https://www.sec.gov/Archives/a'))])); assert [(y['id'], y['seen']) for y in E.back(L, NOW)] == [('back:1-2', '기사 원문'), ('back:1-3', '공시')]
h, L = hub(); f['official'] = dict(who='SEC', url='https://www.sec.gov/Archives/a'); put(L + '/fund/heard/back/out-1.json', dict(facts=[f | dict(what='회사가 공장 3곳을 닫는다고 발표했다.'), f | dict(what='회사가 공장 9곳을 닫는다고 발표했다.')])); E.back(L, NOW, True)
E.check.page = lambda u, ua: (u, 'The company will close 3 plants. ' * 20); lane.put(L, 'news', [], NOW); o = go(h, L, AI()); assert [r['id'] for r in o['rows']['AAA']] == ['fundback/back:1-0']      # 원문에 있는 숫자일 때만 쓴다
assert [E.polite(s) for s in ('계획이다.', '대상이 아니다.', '2.5% 늘었다.', '받는다. 크다', '합니다.')] == ['계획입니다.', '대상이 아닙니다.', '2.5% 늘었습니다.', '받습니다. 큽니다', '합니다.']      # 화면의 말투로
print('맞음')
