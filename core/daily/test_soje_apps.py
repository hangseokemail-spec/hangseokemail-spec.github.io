"""python3 core/daily/test_soje_apps.py  (지어낸 소재로)"""
import datetime as dt, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digest as D, soje_apps as S
led, now = tempfile.mkdtemp(), dt.datetime(2027, 1, 5, 22, tzinfo=S.KST); os.makedirs(os.path.join(led, S.DIR))
know = {'all': {'AAA': '가나전자', 'BBB': '다라은행', 'BRK-B': '버크셔'}, 'name': {'가나전자': 'AAA', '다라은행': 'BBB'}}
firm = lambda t, how='새 공장을 짓는다', name='': {'name': name or know['all'].get(t, t), 'ticker': t, 'how': how}


def day(d, items, done=True):
    base = {'title': '제목', 'what': '내용', 'firms': [firm('AAA')], 'when': [], 'who': [], 'nums': [{'n': '1', 'q': '원문 구절'}], 'stage': '일어난 일', 'go': ['실적 레이더'], 'source': '원문 읽음', 'urls': ['https://a.com/1'], 'eye': [], 'private': False, 'thought': '', 'unread': []}
    s = {'day': d, 'done': done, 'items': {i: {**base, 'id': i, 'title': ttl, **x} for i, ttl, x in items}}
    for f, o in ((d + '.json', s), (d + '.apps.json', D.apps(d, s))):
        json.dump(o, open(os.path.join(led, S.DIR, f), 'w'), ensure_ascii=False)
    return s


go = lambda old=None: S.build(led, know, old, now)[0]['by']      # noqa: E731
ids = lambda L: [x['id'][16:] for x in L]                         # noqa: E731
day('2027-01-05', [('1', '가나전자 공장 착공', {'go': ['실적 레이더', 'Seoks Call', '잡지 기술'], 'when': [{'date': '2027-02-01', 'what': '가동'}, {'date': '2026-12-01', 'what': '지난 일'}, {'date': '2월', 'what': '흐린 날'}]}),
                   ('2', '다라은행 배당', {'go': ['지금 사?'], 'urls': [], 'firms': [firm('BBB'), firm('', name='가나전자'), firm('ZZZ'), firm('brk.b')], 'when': [{'date': '2027-02-02', 'what': '다라은행 발표'}], 'stage': '보도(확인 전)'}),
                   ('3', '보관할 것', {'go': ['보관만']}), ('4', '못 읽은 글', {'source': '못 읽음'})])
b = go()
assert ids(b['radar']['AAA']) == ['1'] and ids(b['tech']['AAA']) == ['2', '1'] and ids(b['tech']['BBB']) == ids(b['tech']['BRK-B']) == ['2'] and not b['top100'] and 'ZZZ' not in b['tech'], b
r = b['radar']['AAA'][0]; assert set(r) == {'id', 'day', 'k', 'h', 't', 'u', 'next'} and r['k'] == '사실' and [n['d'] for n in r['next']] == ['2027-02-01'] and b['tech']['BBB'][0]['k'] == '확인 전' and b['tech']['BBB'][0]['next'] and not b['tech']['AAA'][0]['next']
assert '원문 구절' not in json.dumps(b, ensure_ascii=False)
# 이름표: 사실은 원문을 읽은 일어난 일에만
k = lambda **x: (day('2027-01-05', [('1', '제목', x)]), go()['radar'].get('AAA'))[1]      # noqa: E731
assert [k(**x)[0]['k'] for x in ({'source': '확인 전'}, {'stage': '발표한 계획'}, {'stage': '전망이나 의견'}, {'stage': '모르는 말'}, {'check': '그림이나 PDF에서 읽은 숫자 3'}, {'eye': [{'at': 'stage'}]})] == ['확인 전', '계획', '의견', '의견', '확인 전', '의견']
# 다른 눈이 짚은 것, 원문에 없는 숫자
assert not k(eye=[{'at': 'firms[0].how'}]) and not k(eye=[{'at': 'title'}]) and not k(eye=[{'at': 'what'}]) and k(eye=[{'at': 'who[0].kind'}]) and not k(when=[{'date': '2027-02-01', 'what': 'x'}], eye=[{'at': 'when[0].date'}])[0]['next']
assert k(check='원문에서 못 찾은 숫자 99, 1200', when=[{'date': '2027-02-01', 'what': '1,200억 원 발표'}, {'date': '2027-02-03', 'what': '실적'}])[0]['next'] == [{'d': '2027-02-03', 't': '실적'}]
assert not k(check='원문에서 못 찾은 숫자 1200', firms=[firm('AAA', '1,200억 원을 쓴다')]) and k(check='원문에서 못 찾은 숫자 12', firms=[firm('AAA', '1,200억 원을 쓴다')])
# 개인 이야기와 메모는 어느 칸에 숨어도 나가지 않는다
assert not k(private=True) and not k(firms=[firm('AAA', '석스님이 보신 회사')]) and not k(thought='이 회사 공장을 언제 짓는지 알고 싶다', firms=[firm('AAA', '공장을 언제 짓는지 알고 싶다는 글')]) and k(thought='전혀 다른 물음입니다 정말로')
day('2027-01-05', [('1', '하나', {'thought': '다른 소재에 남긴 긴 메모 글이다', 'go': ['보관만']}), ('2', '둘', {'firms': [firm('AAA', '다른 소재에 남긴 긴 메모 글이다')]})]); assert not go()['radar']
s = day('2027-01-05', [('1', '하나', {})]); s['items']['1']['eye'] = [{'at': 'firms[0].how'}]; json.dump(s, open(os.path.join(led, S.DIR, '2027-01-05.json'), 'w')); assert not go()['radar']      # 앱 몫을 만든 뒤에 짚은 잘못도 듣는다
s = day('2027-01-05', [('1', '하나', {})]); s['items']['1']['private'] = True; json.dump(s, open(os.path.join(led, S.DIR, '2027-01-05.json'), 'w')); assert not go()['radar']      # 뒤에 개인으로 바뀐 것
os.remove(os.path.join(led, S.DIR, '2027-01-05.json')); assert not go()['radar']      # 원본이 없어 맞춰 볼 수 없으면 내보내지 않는다
# 주소: 그 글로 가는 것만
assert [k(urls=[u])[0]['u'] for u in ('https://t.me/room', 'https://t.me/room/12', 'javascript:alert(1)//a.b/c', 'https://a.com', 'https://u@a.com/x')] == ['', 'https://t.me/room/12', '', '', '']
# 같은 소식은 새것 하나, 회사마다 여섯 줄, 스무하루까지, 덜 된 날은 아직
day('2027-01-04', [('9', '가나전자 공장을 착공', {'urls': []}), ('8', '가나전자 분기 이익', {'urls': []})]); day('2027-01-05', [('1', '가나전자 공장 착공', {})]); assert ids(go()['radar']['AAA']) == ['1', '8']
day('2027-01-03', [(str(i), w, {'urls': []}) for i, w in enumerate(('사과', '바다', '하늘', '구름', '나무', '돌길', '강물'))]); assert len(go()['radar']['AAA']) == 6
day('2026-12-10', [('1', '옛날', {'firms': [firm('BBB')]})]); day('2027-01-02', [('1', '덜 된 날', {'firms': [firm('BBB')]})], done=False); assert 'BBB' not in go()['radar']
# 명령: 거둔 것은 돌아오지 않고, 바뀐 것이 없으면 파일을 다시 쓰지 않는다
hub = tempfile.mkdtemp(); os.makedirs(hub + '/tech/data'); json.dump({'rows': [[t, n] for t, n in know['all'].items()]}, open(hub + '/tech/data/index.json', 'w')); put, out = hub + '/srv', os.path.join(led, S.OUT)
t = str(dt.datetime.now(S.KST).date()); [os.remove(os.path.join(led, S.DIR, f)) for f in os.listdir(os.path.join(led, S.DIR))]; day(t, [('1', '오늘 것', {}), ('2', '다른 것', {'urls': []})])
S.main([led, '--hub', hub, '--put', put]); m = os.stat(out).st_mtime_ns; S.main([led, '--hub', hub, '--put', put]); assert os.stat(out).st_mtime_ns == m and ids(S.get(put + '/daily/soje.json', 'radar', 'aaa')) == ['2', '1']
S.main([led, '--hub', hub, 'drop', f'soje-{t}-2']); S.main([led, '--hub', hub, '--put', put]); assert ids(S.get(put + '/daily/soje.json', 'radar', 'AAA')) == ['1'] and S.get(put + '/daily/soje.json', 'cut', 'AAA') == []
pub = tempfile.mkdtemp(); open(pub + '/projects.json', 'w').write('{}'); assert subprocess.run([sys.executable, S.__file__, led, '--hub', hub, '--put', pub + '/a/b'], capture_output=True).returncode and not os.path.exists(pub + '/a')
R = [subprocess.Popen([sys.executable, S.__file__, led, '--hub', hub, 'drop', f'soje-{t}-{i}'], stdout=subprocess.DEVNULL) for i in range(20, 32)]; [r.wait() for r in R]; assert len(S.load(out)['cut']) == 13 and not [f for f in os.listdir(os.path.dirname(out)) if f.endswith('.tmp')]      # 한꺼번에 거둬도 번호를 잃지 않는다
open(led + '/projects.json', 'w').write('{}'); assert subprocess.run([sys.executable, S.__file__, led], capture_output=True).returncode      # 공개 저장소에는 쓰지 않는다
assert D.share.__doc__ and not any(f.startswith('20') for f in [os.path.basename(S.OUT)])      # 건수를 세는 쪽이 이 파일을 하루치로 읽지 않는다
assert {a for g in D.GO for w, a in S.TO if w in g} == set(S.APPS) == {D.NAME[g] for g in D.GO for w, _ in S.TO if w in g}      # 소화가 이름을 바꿔 길이 끊기면 여기서 걸린다
print('통과')
