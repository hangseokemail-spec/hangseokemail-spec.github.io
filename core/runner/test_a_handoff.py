#!/usr/bin/env python3
"""a_handoff.py 시험 — python3 core/runner/test_a_handoff.py (표준 라이브러리만, 임시 허브)."""
import datetime as dt, json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_handoff as H

KST = H.KST
HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.path.join(HERE, '..', 'a', 'HANDOFF.json')


def hub(until):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'core', 'a'))
    os.makedirs(os.path.join(d, 'core', 'b', 'inbox', 'done'))
    shutil.copy(REAL, os.path.join(d, 'core', 'a', 'HANDOFF.json'))
    json.dump({'until': until}, open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w'))
    return d


def t(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=KST)


ok = 0
# 1) 표시 없음 → 아무것도 안 함
d = hub('')
assert H.plan(d, t('2026-12-14T08:00')) == []; ok += 1
# 2) 지난 표시 → 안 함
d = hub('2026-12-14T07:00+09:00')
assert H.plan(d, t('2026-12-14T08:00')) == []; ok += 1
# 3) 12/14 08:16 표시(until 20:00) → 새벽 세 몫 모두, '할 때: 바로'
d = hub('2026-12-14T20:00+09:00')
names = H.run(d, t('2026-12-14T08:16'), say=lambda *a: None)
assert names == ['20261214-0435-A한도-grok.md', '20261214-0450-A한도-digest.md', '20261214-0547-A한도-research.md'], names; ok += 1
txt = open(os.path.join(d, 'core', 'b', 'inbox', names[2]), encoding='utf-8').read()
assert '- 할 때: 바로' in txt and '20261214.html' in txt and '- 급함: 즉시' in txt; ok += 1
# 4) 다시 돌려도 새로 안 씀, done으로 옮겨도 안 씀
assert H.plan(d, t('2026-12-14T08:30')) == []; ok += 1
os.rename(os.path.join(d, 'core', 'b', 'inbox', names[0]), os.path.join(d, 'core', 'b', 'inbox', 'done', names[0]))
assert H.plan(d, t('2026-12-14T09:00')) == []; ok += 1
# 5) 전날 밤 표시(until 다음날 05:00) → 00:10엔 아무것도(미리 안 씀), 04:40엔 04:35만, 04:55엔 04:50 더
d = hub('2026-12-15T05:00Z')   # Z 꼴도 읽음(= 14:00 KST)
d = hub('2026-12-15T05:00+09:00')
assert H.run(d, t('2026-12-15T00:10'), say=lambda *a: None) == []; ok += 1
assert H.run(d, t('2026-12-15T04:40'), say=lambda *a: None) == ['20261215-0435-A한도-grok.md']; ok += 1
assert H.run(d, t('2026-12-15T04:55'), say=lambda *a: None) == ['20261215-0450-A한도-digest.md']; ok += 1
txt = open(os.path.join(d, 'core', 'b', 'inbox', '20261215-0435-A한도-grok.md'), encoding='utf-8').read()
assert '- 할 때: 바로' in txt; ok += 1
# 5-1) since — 오후에 걸린 한도는 아침 몫을 안 넘김
d = hub('2026-12-15T20:00+09:00')
lp = os.path.join(d, 'core', 'a', 'LIMIT.json')
json.dump({'until': '2026-12-15 20:00 KST', 'since': '2026-12-15T05:00+09:00'}, open(lp, 'w'))
assert [n for n, _, _ in H.plan(d, t('2026-12-15T15:00'))] == ['20261215-0547-A한도-research.md', '20261215-0540-A한도-brief-front.md',
    '20261215-0657-A한도-brief-judge.md', '20261215-0805-A한도-brief-fix.md', '20261215-1217-A한도-order-exec.md',
    '20261215-0937-A한도-command-pickup.md', '20261215-1337-A한도-command-pickup.md'], H.plan(d, t('2026-12-15T15:00')); ok += 1
# 5-2) Z 꼴·못 읽는 until 경고
assert H.parse_t('2026-12-15T05:00Z').astimezone(KST).hour == 14; ok += 1
json.dump({'until': '내일 저녁'}, open(lp, 'w'))
w = []
assert H.run(d, t('2026-12-15T15:00'), say=lambda *a: w.append(a)) == [] and w and '못 읽음' in str(w[0]); ok += 1
# 6) 시험 모드는 파일을 안 씀
d = hub('2026-12-14T20:00+09:00')
H.run(d, t('2026-12-14T08:16'), dry=True, say=lambda *a: None)
assert os.listdir(os.path.join(d, 'core', 'b', 'inbox')) == ['done']; ok += 1
# 7) 깨진 LIMIT.json·HANDOFF.json에도 죽지 않음
open(os.path.join(d, 'core', 'a', 'LIMIT.json'), 'w').write('{깨짐')
assert H.plan(d, t('2026-12-14T08:16')) == []; ok += 1
d = hub('2026-12-14T20:00+09:00')
json.dump({'jobs': [{'id': 'x'}, {'at': '05:00'}, {'id': 'y', 'at': '06:00', 'days': [6]}, {'id': 'z', 'at': '06:00', 'days': []}]}, open(os.path.join(d, 'core', 'a', 'HANDOFF.json'), 'w'))
assert H.plan(d, t('2026-12-14T08:16')) == []; ok += 1  # 12/14는 월(0) — days [6]·[]는 빠짐
# 8) 월요일(12/14)엔 브리프 몫(화~토) 없음, 여러 시각 몫은 시각마다 한 장(12/14 A인계 ④-1)
d = hub('2026-12-15T20:00+09:00')
ns = [n for n, _, _ in H.plan(d, t('2026-12-14T22:00'))]
assert not any('brief' in n for n in ns) and '20261214-1843-A한도-vooy-take.md' in ns and '20261214-2043-A한도-vooy-take.md' in ns and '20261214-2117-A한도-order-exec.md' in ns, ns; ok += 1
print(f'a_handoff 시험 {ok}/{ok} 통과')
