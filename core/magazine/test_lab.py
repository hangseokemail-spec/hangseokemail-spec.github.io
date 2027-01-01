"""python3 core/magazine/test_lab.py  (가짜 통로)"""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab as L
led = tempfile.mkdtemp(); day = str((dt.datetime.now(L.d.KST) - dt.timedelta(days=1)).date())
for p in (L.d.OUT,): os.makedirs(os.path.join(led, p))
def dump(p, x): json.dump(x, open(os.path.join(led, p), 'w'), ensure_ascii=False)
def fin(i, go, **k): return {'id': i, 'ids': [int(i)], 'thought': '', 'title': 't' + i, 'what': 'w' + i, 'go': go, 'stage': '일어난 일', 'source': '원문 읽음', 'urls': [], 'read': [], 'eye': [], 'private': False, **k}
its = {'1': fin('1', ['Seoks Daily', '잡지 기술'], thought='메모1'), '2': fin('2', ['Seoks Daily']), '3': fin('3', ['보관만'], private=True), '4': fin('4', ['잡지 기술'], source='확인 전', urls=['https://a.b/1'])}
dump(f'{L.d.OUT}/{day}.json', {'done': False, 'items': its}); dump(f'{L.d.OUT}/2026-11-01.json', {'done': True, 'items': {'9': fin('9', ['잡지 기술'])}}); dump(f'{L.d.OUT}/{day}.apps.json', {})
assert L.main([led, 'todo']) == 0                                              # 덜 된 날, 오래된 날, 빈 칸(items.json 없음)은 부르지 않음
calls, shut, bad = [], [False], [False]
def http(path, b, head=()):
    assert path == '/v1/messages'; calls.append(b)
    if shut[0]: raise L.d.Shut('통로 500')
    if b['system'] == L.WEAVE: r = {'head': 'h', 'topics': [{'name': '가', 'notes': [[f'{day}-1', f'{day}-4', '없는것'], f'{day}-1']}], 'how': {f'{day}-1': '수업', '없는것': 'x'}, 'try': [{'do': '해 본다', 'ids': [f'{day}-4'], 'why': '왜'}, {'do': '헛것', 'ids': ['없는것']}]}
    else: r = {'title': '랩', 'core': '핵심', 'use': ['수업', '보관만', '헛것'], 'how': '', 'private': False}
    return {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': '{}' if bad[0] else json.dumps(r, ensure_ascii=False)}]}
L.d.http = http
dump(f'{L.d.OUT}/{day}.json', {'done': True, 'items': its}); assert L.main([led, 'todo']) == 1 and L.main([led]) == 0 and len(calls) == 1 and L.main([led, 'todo']) == 0
md = lambda: open(os.path.join(led, L.OUT + '.md')).read()
s = L.state(led); assert s['all']['topics'] == [{'name': '가', 'notes': [[f'{day}-1', f'{day}-4']], 'say': ''}] and s['how'] == {f'{day}-1': '수업'} and len(s['all']['try']) == 1
m = md(); assert '2번 넣으심' in m and '메모1' in m and 'https://a.b/1 (열리지' in m and '원문 확인 전' in m and 't2' not in m and 't3' not in m and 't9' not in m, m
os.makedirs(os.path.join(led, 'magazine/in'), exist_ok=True)
box = {'items': [{'id': 5, 'version': 1, 'at': day + 'T10:00:00+09:00', 'thought': '우리 반 학생', 'parts': [{'role': 'source', 'text': '세포막'}]}], 'held': [{'id': 6, 'reason': '개인 정보 의심'}]}
dump('magazine/in/items.json', box); n = len(calls); assert L.main([led]) == 0 and len(calls) == n + 2
s = L.state(led); assert s['items']['5']['private'] and s['items']['5']['use'] == ['수업'] and s['all']['topics'][-1] == {'name': '그 밖', 'notes': [['랩-5']], 'say': ''} and '6(개인 정보 의심)' in md() and '"new": true' in calls[-1]['messages'][0]['content'][-1]['text']
assert calls[-1]['messages'][0]['content'][-1]['text'].count('"new": true') == 1  # 앞에 있던 것은 새 것이 아님
box['items'][0]['version'] = 2; dump('magazine/in/items.json', box); shut[0] = True
for _ in range(L.TRIES): assert L.main([led, 'todo']) == 1 and L.main([led]) == 1
assert L.main([led, 'todo']) == 0 and '아직 못 읽은 쪽지: 5' in md() and '**랩**' in md()                  # 네 번 막히면 쉬고 드러낸다. 앞에 읽은 것은 남는다
shut[0] = False; box['items'] = []; dump('magazine/in/items.json', box); assert L.main([led]) == 0 and '**랩**' not in md()      # 지우신 쪽지는 빠진다
its['7'] = fin('7', ['잡지 물건']); dump(f'{L.d.OUT}/{day}.json', {'done': True, 'items': its}); bad[0] = True; old = L.state(led)['all']
assert L.main([led]) == 1 and L.state(led)['all'] == old and L.main([led, 'todo']) == 1                  # 묶기가 틀어지면 앞의 묶음을 지킨다
for _ in range(L.TRIES - 1): assert L.main([led]) == 1
n = len(calls); assert L.main([led, 'todo']) == 0 and L.main([led]) == 0 and len(calls) == n                 # 묶기도 네 번에서 쉰다
none = L.d.parse; L.d.parse = lambda t, k: {'topics': None}
its['8'] = fin('8', ['잡지 물건']); dump(f'{L.d.OUT}/{day}.json', {'done': True, 'items': its}); assert L.main([led]) == 1 and L.state(led)['all'] == old      # 빈 묶음을 성공으로 치지 않는다
L.d.parse, bad[0] = none, False; assert L.main([led]) == 0 and L.main([led, 'todo']) == 0
dump(f'{L.d.OUT}/{day}.json', {'done': False, 'items': its}); assert L.main([led, 'todo']) == 0              # 다시 열린 날은 앞의 것을 지킨다
its['7']['private'] = True; dump(f'{L.d.OUT}/{day}.json', {'done': False, 'items': its}); assert 't7' in md() and L.main([led]) == 0 and 't7' not in md() and 't7' not in calls[-1]['messages'][0]['content'][-1]['text']
box['items'] = [{'id': 5, 'version': 3, 'at': day + 'T10:00:00+09:00', 'thought': '', 'parts': []}]; dump('magazine/in/items.json', box); L.d.BEGAN -= 9999
assert L.main([led]) == 0 and (L.state(led)['fail'].get('5') or [0])[0] != 3; L.d.BEGAN += 9999                           # 시간이 모자란 것은 실패로 세지 않는다
assert L.main([led]) == 0 and '**랩**' in md(); box['items'][0]['version'] = 4; dump('magazine/in/items.json', box)
real = L.weave; L.weave = lambda *a: (_ for _ in ()).throw(L.d.Shut('x')); assert L.main([led]) == 1 and L.state(led)['items']['5']['version'] == 3 and L.state(led)['next']['5']['version'] == 4
n = len(calls); L.weave = real; assert L.main([led]) == 0 and len(calls) == n + 1 and L.state(led)['items']['5']['version'] == 4      # 읽은 것은 다시 읽지 않는다
keep = json.dumps(box); box['items'] = []; dump('magazine/in/items.json', box); L.weave = lambda *a: (_ for _ in ()).throw(L.d.Shut('x')); L.main([led]); s = L.state(led); L.weave = real      # 지우신 쪽지는 묶기가 막혀도 남지 않는다
assert not s['items'] and not s['next'] and '랩-5' not in json.dumps(s['all']['topics']) and not s['all'].get('head') and '**랩**' not in md() and L.main([led, 'todo']) == 1
os.rename(os.path.join(led, 'magazine/in/items.json'), led + '/x'); dump('magazine/정리.json', {**s, 'items': {'5': {}}}); assert L.main([led]) == 0 and L.state(led)['items']; os.rename(led + '/x', os.path.join(led, 'magazine/in/items.json')); dump('magazine/정리.json', s)
for p in os.listdir(os.path.join(led, L.d.OUT)): os.remove(os.path.join(led, L.d.OUT, p))
box['items'] = []; dump('magazine/in/items.json', box); n = len(calls); assert L.main([led, 'todo']) == 1 and L.main([led]) == 0 and len(calls) == n and '**' not in md() and L.main([led, 'todo']) == 0 and L.state(led)['items'] == {} == L.state(led)['next']
print('됨')
