"""ai_usage.py 시험. 답의 모양은 12/28 23:26 집 컴퓨터에서 받은 원문. python3 core/runner/test_ai_usage.py"""
import json, os, stat, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_usage as U

RL = {'limitId': 'codex', 'primary': {'usedPercent': 7, 'windowDurationMins': 10080, 'resetsAt': 1799022577}, 'secondary': None}
CODEX = {'rateLimits': RL, 'rateLimitsByLimitId': {'codex': RL}, 'accountId': 'x'}
got = U.codex_rows(CODEX)
assert got == {'windows': [{'name': '주간', 'left_pct': 93.0, 'reset': '2027-01-04T09:29:37+09:00'}]}, got   # 없는 5시간 칸을 만들지 않음

TXT = '''Current week (all models): 13% used · day 1 of 7 · resets Jan 4, 2027, 8pm (Asia/Seoul)
Current week (Fable): 1% used · resets Jan 4, 2027, 8pm (Asia/Seoul)
Approximate · sessions on this machine only
  42% of your usage came from subagent-heavy sessions'''
w = U.claude_text(TXT)['windows']
assert [(x['name'], x['left_pct'], x['reset']) for x in w] == [('주간', 87.0, '2027-01-04T20:00:00+09:00'), ('주간 Fable', 99.0, '2027-01-04T20:00:00+09:00')], w
assert U.claude_text('Current session: 40% used · resets 3:59am (Asia/Seoul)')['windows'][0]['name'] == '5시간'

AGY = {'command': {'data': {'groups': [{'name': 'Gemini Models', 'limits': [
    {'id': 'gemini-weekly', 'window': 'weekly', 'remaining_fraction': 0.6885265707969666, 'reset_time': '2027-01-02T23:29:11Z'},
    {'id': 'gemini-5h', 'window': '5h', 'remaining_fraction': 0, 'reset_time': '2026-12-28T16:09:25Z'}]},
    {'name': 'Claude and GPT models', 'limits': [{'id': '3p-5h', 'window': '5h', 'remaining_fraction': 1}]}]}}}
w = U.agy_rows(AGY)['windows']
assert [(x['name'], x['left_pct'], x['reset']) for x in w] == [('주간', 68.9, '2027-01-03T08:29:11+09:00'), ('5시간', 0.0, '2026-12-29T01:09:25+09:00')], w

AGY2 = {'groups': AGY['command']['data']['groups'] + [{'limits': [{'id': '3p-weekly', 'window': 'weekly', 'remaining_fraction': 0.5, 'reset_time': '2027-01-08T23:11:00Z'}]}]}
assert {x['name']: x['left_pct'] for x in U.agy_rows(AGY2, 'agy-claude')['windows']} == {'5시간': 100.0, '주간': 50.0} and U.agy_rows(AGY2) == U.agy_rows(AGY)   # 네온과 클로드의 몫은 섞이지 않는다

P = {'start': '2026-12-25T00:00:00Z', 'end': '2027-01-01T00:00:00Z'}
assert U.grok_rows({'config': {'creditUsagePercent': 42.5, 'currentPeriod': P}}) == {'windows': [{'name': '주간', 'left_pct': 57.5, 'reset': '2027-01-01T09:00:00+09:00'}]}
try:
    U.grok_rows({'config': {'currentPeriod': P}})
    assert 0, '빠진 값을 0으로 읽음'
except U.Miss:
    pass

assert U.grok_cmd({'status': 'ok', 'usedPercent': 59, 'partialFailure': None, 'period': 'weekly', 'resetsAt': '2026-12-30T08:27:00Z'})['windows'][0] == {'name': '주간', 'left_pct': 41.0, 'reset': '2026-12-30T17:27:00+09:00'}
for bad in ({'status': 'modelEndpoint'}, {'status': 'ok', 'period': 'weekly'}, []):
    try:
        U.grok_cmd(bad)
        assert 0, bad
    except U.Miss:
        pass

# 못 재면 앞의 값과 그 시각을 두고 까닭만 더함, 처음부터 못 재면 값 칸이 없음
def fail():
    raise U.Miss('까닭')
old = {'id': 'astra', 'name': '아스트라', 'how': '공식', 'at': '2026-12-28T23:26:00+09:00', 'windows': [{'left_pct': 93.0}]}
r = U.take(old, 'astra', fail)
assert r['at'] == old['at'] and r['windows'] == old['windows'] and r['miss']['why'] == '까닭'
assert 'windows' not in U.take(None, 'grok', fail)
assert 'miss' not in U.take(r, 'astra', lambda: {'windows': []})
for bad in (None, True, 120, '7'):
    try:
        U.pct(bad)
        assert 0, bad
    except U.Miss:
        pass

# 어느 계정의 값인가: 주간 한도가 다시 차는 때로 가르고, 모르면 A라고 적지 않는다
h = tempfile.mkdtemp()
os.makedirs(f'{h}/core/ops'); os.makedirs(f'{h}/core/agents')
W = lambda i, r: {'id': i, 'at': 'x', 'windows': [{'name': '주간', 'left_pct': 50.0, 'reset': r}]}  # noqa: E731
json.dump({'ais': [W('astra', '2027-01-05T08:23:44+09:00'), W('astra-b', '2027-01-05T08:40:36+09:00'), W('neon', '2027-01-03T08:29:11+09:00')]}, open(f'{h}/core/ops/ai_usage.json', 'w'))
json.dump({'lanes': {'A': {'reset': {'dow': 0, 'time': '20:00'}}, 'B': {'reset': {'dow': 3, 'time': '07:00'}}}}, open(f'{h}/core/agents/usage.json', 'w'))
assert U.by_lane([W('claude-a', '2027-01-04T20:00:00+09:00'), W('astra', '2027-01-05T08:23:44+09:00'), W('neon', '2027-01-03T08:29:11+09:00')], h)[1] == {'claude': 'a', 'astra': 'a', 'neon': 'a'}
ln = U.by_lane([W('claude-a', '2027-01-07T06:59:00+09:00'), W('astra', '2027-01-05T08:40:36+09:00'), W('neon', '2027-01-06T01:00:00+09:00'), {'id': 'claude-a', 'miss': {}}], h)
assert [r['id'] for r in ln[0]] == ['claude-b', 'astra-b', 'claude-a'] and ln[1] == {'claude': 'b', 'astra': 'b', 'neon': None}, ln
assert U.lane(W('claude-a', '2027-01-02T12:00:00+09:00'), h) is None and U.lane(W('claude-a', None), h) is None

C = {'id': 'agy-claude', 'windows': [{'name': '주간', 'left_pct': 100.0, 'reset': None}]}
assert [[r['id'] for r in U.by_lane([W('neon', e), C], h)[0]] for e in ('2027-01-03T08:29:11+09:00', '2027-01-06T01:00:00+09:00')] == [['neon', 'agy-claude'], []]   # 네온과 같은 계정일 때만

assert [(r['id'], bool(r.get('windows'))) for r in U.one_each([{'id': 'claude-b'}, W('claude-b', 'x'), W('claude-a', 'y'), W('claude-a', 'z')])] == [('claude-b', True), ('claude-a', True)]

os.makedirs(f'{h}/command/muse/outbox')
open(f'{h}/command/muse/outbox/20261229-a.md', 'w').write('글\n사용량: 주간 쓴 비율 62% | 다시 차는 때 12/31 07:18 | 본 시각 21:14\n')
open(f'{h}/command/muse/outbox/20261229-b.md', 'w').write('사용량: 주간 쓴 비율 58% | 다시 차는 때 12/31 07:18 | 본 시각 08:51')
open(f'{h}/command/muse/outbox/20261229-c.md', 'w').write('연간 사용량: 90%')
U.now = lambda real=U.now: real().replace(year=2026, month=12, day=30)
m = U.muse_line(h)
assert m['at'] == '2026-12-29T21:14:00+09:00' and m['windows'][0] == {'name': '주간', 'left_pct': 38.0, 'reset': '2026-12-31T07:18:00+09:00'}, m

d = tempfile.mkdtemp()
U.save(f'{d}/a.json', [old])
U.save(f'{d}/b.json', [U.take(None, 'astra', fail), {**old, 'id': 'neon', 'at': '2'}])
assert [(x['id'], x['at']) for x in U.merge([f'{d}/a.json', f'{d}/b.json', f'{d}/none'])] == [('astra', old['at']), ('neon', '2')]

# codex와 주고받기: 사이에 낀 알림을 넘기고 띄운 프로그램을 남기지 않음
fake = f'{d}/codex'
open(fake, 'w').write(f'''#!{sys.executable}
import sys, json
for l in sys.stdin:
    m = json.loads(l)
    print(json.dumps({{"method": "configWarning"}}), flush=True)
    if m.get("id") == 1: print(json.dumps({{"id": 1, "result": {{}}}}), flush=True)
    if m.get("id") == 2: print(json.dumps({{"id": 2, "result": {CODEX!r}}}), flush=True)
''')
os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR)
os.environ['PATH'] = d + os.pathsep + os.environ['PATH']
assert U.codex() == got
open(fake, 'w').write('#!/bin/sh\nexit 1\n')
r = U.take(old, 'astra', U.codex)
assert r['windows'] == old['windows'] and r['miss'], r
print('통과')
