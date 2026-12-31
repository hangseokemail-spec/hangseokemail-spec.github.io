import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory_sync as M
d = tempfile.mkdtemp(); L = d + '/L'; os.makedirs(L)
subprocess.run(['git', 'init', '-q', L], check=True)
def box(me): return M.Box(L, me, f'{d}/{me}')
def send(me, n, t, sizes=None):
    shutil.rmtree(f'{d}/{me}', ignore_errors=True); M.wr(f'{d}/{me}/{n}', t.encode())
    b = box(me); r = M.put(b, sizes or {}); b.save(); return r[0][1]
top = lambda n: M.rd(f'{L}/command/twin/기억/{n}').decode()
def seen(me, n):
    b = box(me); b.J['기억'][n] = b.sha(top(n).encode()); b.save()
T = '가\n나\n다\n라\n마\n'
assert send('A', 'x.md', T) == '새로 넣음'
assert M.theirs(box('B')) == ['x.md'] and '[새 문서] x.md' in M.status(box('B'))
seen('B', 'x.md'); assert M.theirs(box('B')) == []
# 한쪽만 고침
assert send('B', 'x.md', T + '바\n') == '넣음'
assert '+바' in M.status(box('A')) and send('A', 'x.md', T) == '상대만 고침' and top('x.md') == T + '바\n'
# 둘 다 다른 자리를 고침
assert send('A', 'x.md', '가2\n나\n다\n라\n마\n') == '합침'
assert top('x.md') == '가2\n나\n다\n라\n마\n바\n'
assert M.theirs(box('A')) == ['x.md'] and '+가2' in M.status(box('B'))
seen('A', 'x.md'); seen('B', 'x.md')
# 같은 줄이 부딪히면 원본을 덮지 않음
base = top('x.md')
assert send('A', 'x.md', base.replace('다', '다A')) == '넣음'
assert send('B', 'x.md', base.replace('다', '다B')) == '갈림'
assert '다A' in top('x.md') and '다B' in M.rd(f'{L}/command/twin/갈림/B/기억/x.md').decode()
assert '갈림 남음' in M.check(box('B'))[0]
# 옮겨 적다 빠진 글, 키
assert send('A', 'y.md', '짧음', {'y.md': 100}).startswith('크기 다름')
assert send('A', 'z.md', 'k sk-' + 'a' * 20).startswith('키처럼')
# 공용 폴더 양방향
P = {m: f'{d}/p{m}/' for m in 'AB'}
def sync(m): b = box(m); r = dict(M.files(b, P[m])); b.save(); return r
M.wr(P['B'] + 't/a.md', b'1\n2\n3\n4\n5\n'); os.makedirs(P['A'])
assert sync('B') == {'t/a.md': '새로 넣음'} and sync('A') == {'t/a.md': '받음'}
M.wr(P['A'] + 't/a.md', b'1A\n2\n3\n4\n5\n'); M.wr(P['B'] + 't/a.md', b'1\n2\n3\n4\n5B\n')
assert sync('A') == {'t/a.md': '넣음'} and sync('B') == {'t/a.md': '합침'} and sync('A') == {'t/a.md': '상대만 고침'}
assert M.rd(P['A'] + 't/a.md') == M.rd(P['B'] + 't/a.md') == b'1A\n2\n3\n4\n5B\n' and sync('A') == sync('B') == {}
# 두 계정이 똑같이 갖는 스킬
H, W = f'{d}/hub', f'{d}/home'; M.SKILLS = M.SKILLS[:1]; N = M.SKILLS[0]; mine = f'{W}/.claude/skills/synced/x/{N}/SKILL.md'
M.wr(f'{H}/core/skills/{N}/SKILL.md', '---\nname: a\n---\n\n글 2판\n'.encode())
b = box('A'); assert M.skills(b, H, W)[0][2] == '없음'
M.wr(mine, '---\nname: b\n---\n글 1판'.encode()); assert M.skills(b, H, W)[0][2] == '다름'
M.wr(mine, '---\nname: b\n---\n글 2판'.encode()); assert M.skills(b, H, W) == []
M.wr(mine, '글 1판'.encode()); assert M.skills(b, H, W, [N]) == [] and M.skills(b, H, W) == []
M.wr(f'{H}/core/skills/{N}/SKILL.md', '글 3판'.encode()); assert M.skills(b, H, W)[0][2] == '다름'
print('모두 통과')
