"""python3 core/daily/test_digest.py  (가짜 통로)"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digest as D
led = tempfile.mkdtemp(); day = '2027-01-05'; box = os.path.join(led, D.IN, day); os.makedirs(box + '/files'); open(box + '/files/a.jpg', 'wb').write(b'\xff\xd8\xffx')
it = lambda i, at, t, parts: {'id': i, 'at': at, 'thought': t, 'parts': parts}
json.dump({'items': [it(1, 'a', '메모', [{'role': 'source', 'text': '매출 10억 달러'}]), it(2, 'a', '메모', [{'role': 'url', 'text': 'https://x.com/1', 'url': 'https://x.com/1', 'caution': '못 읽음'}]),
    it(3, 'b', '', [{'role': 'source', 'text': '이익 7달러'}]), it(4, 'c', '', [{'role': 'source', 'text': '이익 7달러'}]),
    it(5, 'd', '', [{'role': 'file', 'file': 'files/a.jpg', 'body': '?'}]), it(6, 'e', '', [{'role': 'file', 'file': '../../../../etc/hostname.jpg', 'body': 'z'}])]}, open(box + '/items.json', 'w'))
g = D.groups(box); assert [x['ids'] for x in g] == [[1, 2], [3, 4], [5], [6]], g
calls, shut = [], [True]
def http(path, b, head=()):
    calls.append((path, b))
    if 'openai' in path: return {'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'output_text', 'text': '{"wrong":[]}'}]}]}
    t = b['messages'][0]['content'][-1]['text']
    if b['system'] == D.WEAVE: r = {'head': 'h', 'bundles': [], 'like': {}, 'write': [{'ask': 'q', 'ids': ['3', '1', '77']}]}
    else:
        if '이익' in t and shut[0]: raise D.Shut('통로 402')
        r = {'title': 't', 'what': '매출 10 그리고 99', 'firms': [{'name': 'A', 'thought': '몰래'}], 'nums': [{'n': '10억 달러', 'q': '매출 10억 달러'}, {'n': '99', 'q': '매출 10억 달러'}], 'go': ['Seoks Daily', '보관만', '없는 곳'], 'private': '메모' in t}
    return {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': '자, {이것} ' + json.dumps(r, ensure_ascii=False)}]}
D.http = http
assert D.main([led, 'todo', '--day', day]) == 1 and D.main([led, '--day', day]) == 1
s = D.load(led, day); assert not s['done'] and s['left'] == ['3'] and len(s['items']) == 3
n = len(calls); shut[0] = False; assert D.main([led, '--day', day]) == 0 and len(calls) == n + 3        # 남은 소재 하나(읽기, 다른 눈)와 엮기만
s = D.load(led, day); a = s['items']; assert s['done'] and list(a) == ['1', '3', '5', '6'] and D.main([led, 'todo', '--day', day]) == 0
assert [x['seen'] for x in a['1']['nums']] == ['원문', '원문에서 못 찾음'] and a['5']['nums'][1]['seen'] == '그림이나 PDF에서 읽음' and '99' in a['1']['check'] and a['3']['go'] == ['Seoks Daily'] and a['1']['go'] == ['보관만']
assert a['1']['private'] and a['1']['eye'] is None and a['1']['source'] == '확인 전' and a['1']['unread'] == [{'url': 'https://x.com/1', 'why': '열리지 않음'}] and a['6']['unread'][0]['why'].startswith('그림을') and s['all']['write'][0]['ids'] == ['3']
one = next(b for p, b in calls if 'tools' in b); assert 'https://x.com/1' in one['messages'][0]['content'][0]['text']
assert not any(p.startswith('/openai') and '메모' in json.dumps(b, ensure_ascii=False) for p, b in calls) and sum(c[0]['type'] == 'image' for c in [b['messages'][0]['content'] for p, b in calls if p == '/v1/messages']) == 1
assert '석스님 메모: 메모' in open(os.path.join(led, D.OUT, day + '.md')).read()
h = D.share(led); assert h['in'] == 6 and h['read'] == 5 and h['sent'] == {'daily': 2, 'radar': 0, 'top100': 0, 'tech': 0, 'mag': 0, 'kkaboni': 0, 'keep': 1} and '메모' not in json.dumps(h, ensure_ascii=False).replace('제목과 메모', ''), h
D.STOP.clear(); big = {'id': '9', 'parts': [{'role': 'url', 'url': 'https://a.b/c', 'body': 'x' * 95000}, {'role': 'source', 'text': '뒤'}]}
z = D.shown(big, box); assert len(z[0]) <= D.MAX + 2 and z[2] == ['https://a.b/c'] and not z[3] and len(z[4]) == 2      # 잘린 것은 읽음으로 치지 않는다
assert D.MINE.search('내가 보유한') and not D.MINE.search('테슬라의 잠재력')
ap = json.load(open(os.path.join(led, D.OUT, day + '.apps.json'))); assert [x['id'] for x in ap['items']] == ['3', '5'] and '메모' not in json.dumps(ap, ensure_ascii=False) and '몰래' not in json.dumps(ap, ensure_ascii=False) and not any('ask' in x for x in ap['items'])      # 앱 몫: 개인 이야기와 못 읽은 것은 빠짐
f = lambda n: D.fit({'title': 't', 'what': 'w', 'nums': [{'n': n, 'q': '매출은 10억원으로 늘었다'}]}, '매출은 10억원으로 늘었다', [])['nums'][0]['seen']
assert f('10억원') == '원문' and f('10조원') == f('0억원') == f('10') == f('10억') == '원문에서 못 찾음'      # 단위가 다르거나 숫자가 잘리면 걸린다
x = json.load(open(box + '/items.json')); x['items'].append(it(7, 'f', '', [{'role': 'source', 'text': '늦게 온 글 하나'}])); json.dump(x, open(box + '/items.json', 'w')); assert D.main([led, 'todo', '--day', day]) == 1
g = lambda n, q: D.fit({'title': 't', 'what': 'w', 'nums': [{'n': n, 'q': q}]}, q, [])['nums'][0]['seen'] == '원문'
assert not g('10', '매출 100억원') and not g('5%', '주가는 -5% 내림') and g('15%', '성장률 10-15% 예상') and not g('1.2', '$1.2 billion in revenue') and g('$1.2 billion', '$1.2 billion in revenue') and g('3', '직원 3명이 나감') and g('10%', '각각 10%, 25~30% 상승') and g('7,265.61(-0.90%)', 'S&P 500 7,265.61(-0.90%)') and g('15%', '1/1부터 15%, 2028년') and g('두 대', '로봇 두 대가') and not g('10', '매출 10 억 달러') and not g('265', 'S&P 7,265') and g('65년', '65년 만에 처음') and not g('43억', '43억 달러만')
s = D.load(led, day); s['tries'] = D.TRIES; s['done'] = True; D.put(os.path.join(led, D.OUT, day + '.json'), json.dumps(s)); assert [z['tries'] for _, z in D.days(led, day)] == [0]      # 네 번 다 쓴 날에 새 소재가 와도 읽는다
x['items'].append(it(8, 'a', '메모', [{'role': 'source', 'text': '같은 때 더 붙인 글'}])); json.dump(x, open(box + '/items.json', 'w')); D.main([led, '--day', day]); s = D.load(led, day)
assert s['done'] and s['items']['1']['ids'] == [1, 2, 8] and '7' in s['items'] and s['lost'] == 0      # 처리한 묶음에 더 들어온 글도 읽는다
os.makedirs(os.path.join(led, D.IN, '2027-01-06')); json.dump({'items': [it(1, 'a', '우리 반 메모', [{'role': 'source', 'text': '혼자만의 글이다'}])]}, open(os.path.join(led, D.IN, '2027-01-06/items.json'), 'w')); n = len(calls)
assert D.main([led, '--day', '2027-01-06']) == 0 and len(calls) == n + 1 and D.load(led, '2027-01-06')['all']['write'] == []      # 개인 소재만 있는 날은 엮지 않고 끝낸다
# 긴 그림 PDF(1/2): 나눠 끝까지 옮기고, 빠뜨린 쪽은 못 읽은 것으로 적고, 첫 차례에 덜 되면 다음 차례가 남은 쪽만 잇는다
open(box + '/files/b.pdf', 'wb').write(b'%PDF-1.4 x'); real = D.count, D.draw, D.subprocess.run; pdf = {'id': '9', 'parts': [{'role': 'file', 'file': 'files/b.pdf', 'body': '도장' * 200}]}
D.count = lambda f: 71; D.draw = lambda f, a, b: {k: 'QQ==' for k in range(a, b + 1)}; D.subprocess.run = lambda *a, **k: type('R', (), {'stdout': ('도장 글 ' * 5 + chr(12)).encode() * 71})()
asked, drop = [], {45}
def google(path, b, head=()):
    ns = [int(p['text'][:-1]) for p in b['contents'][0]['parts'] if 'text' in p]; asked.append(ns); assert path.startswith('/google') and head == {'x-seoks-app': 'pages'}
    return {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': '생각', 'thought': True}, {'text': ''.join(f'[[{n}]]\n{n}번 글\n' for n in ns if n not in drop)}]}}]}
D.http = google; D.KEEP.update(dir=os.path.join(led, D.OUT, '쪽'), last=False)
try: D.shown(pdf, box); assert False
except D.Shut as e: assert '1쪽이 남음' in str(e)
assert len(asked) == 9 and asked[-1] == [45]; drop.clear(); t, pics, _, _, miss = D.shown(pdf, box)
assert len(asked) == 10 and not pics and not miss and '[71쪽]\n71번 글' in t and '[45쪽]\n45번 글' in t
drop.update({45, 46, 47, 60}); D.KEEP.update(dir=None, last=True); assert D.shown(pdf, box)[4][0]['why'] == '모두 71쪽 가운데 45~47, 60쪽은 못 읽음'
D.count = lambda f: 25; n = len(asked); t = D.shown(pdf, box); assert len(t[1]) == 25 and not t[4] and len(asked) == n      # 서른 쪽까지는 전처럼 그림으로
D.count = lambda f: 200; drop.clear(); assert D.shown(pdf, box)[4][0]['why'].endswith('151~200쪽은 못 읽음')
def dead(*a): raise D.Shut('통로 402')
D.http = dead; t = D.shown(pdf, box); assert len(t[1]) == 30 and t[4][0]['why'].endswith('31~200쪽은 못 읽음')      # 제미나이가 막히면 앞 서른 쪽은 그림으로
D.http = google; os.makedirs(os.path.join(led, D.OUT, '쪽'), exist_ok=True); w = os.path.join(led, D.OUT, '쪽', '시험.json'); D.put(w, json.dumps({'pdf': f'{D.IN}/{day}/files/b.pdf', 'pages': [3, 5]}))
D.trial(led); n = len(asked); D.trial(led); assert asked[-1] == [3, 4, 5] and len(asked) == n and '[[4쪽]]' in open(w[:-5] + '.md').read()
D.BIG = os.path.join(led, '서버'); os.makedirs(f'{D.BIG}/{day}/files'); os.rename(box + '/files/b.pdf', f'{D.BIG}/{day}/files/b.pdf'); D.count = lambda f: 71
assert '[71쪽]' in D.shown(pdf, box)[0] and D.where(box, '../../../../etc/hostname') == ('', False)      # 큰 파일은 서버 폴더에서 바로
D.count, D.draw, D.subprocess.run = real
print('통과')
