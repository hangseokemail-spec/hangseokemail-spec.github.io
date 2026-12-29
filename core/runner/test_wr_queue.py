#!/usr/bin/env python3
"""줄 서는 작업 기록 시험(12/29): 큰 자리가 막혀도 기다리는 것이 보이고, 끝난 일의 옛 표시나 꺼진 작업은 안 보이는지. python3 core/runner/test_wr_queue.py"""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner as R

T = tempfile.mkdtemp()
R.root = lambda *p: os.path.join(T, *p)
NOW = R.now_kst()
ago = lambda m: (NOW - dt.timedelta(minutes=m)).isoformat()
os.makedirs(R.root('state', 'queue'))
os.makedirs(R.root('state', 'radar-data', 'workroom'))
J = lambda name, **k: dict({'name': name, 'mem_mb': 300, 'cmd': ['x']}, **k)
t = NOW - dt.timedelta(minutes=20)
jobs = {j['name']: j for j in [J('정시', cron=[f'{t.minute} {t.hour} * * *']), J('뒤이음'), J('깨움'), J('옛표시'), J('꺼짐', enabled=False), J('쉼'), J('집에', cron=[f'{t.minute} {t.hour} * * *'])]}
st = {'정시': {'last_slot': ago(1500), 'last_end': ago(1400)}, '뒤이음': {'pending': {'at': ago(30), 'why': 'after'}, 'last_end': ago(90)},
      '옛표시': {'pending': {'at': ago(9000), 'why': 'watch'}, 'last_start': ago(40)}, '꺼짐': {'pending': {'at': ago(30)}}, '쉼': {'last_end': ago(5)},
      '집에': {'last_slot': ago(1500), 'home_run': {'asked': ago(3)}}, '깨움': {}}
json.dump({'jobs': st}, open(R.root('state', 'state-main.json'), 'w'))
open(R.root('state', 'queue', '깨움'), 'w').close()
before = open(R.root('state', 'state-main.json')).read()
R.wr_queue(jobs)
d = json.load(open(R.root('state', 'radar-data', 'workroom', 'queue.json')))
got = {w['job']: w['why'] for w in d['wait']}
assert got == {'정시': 'cron', '뒤이음': 'after', '깨움': 'queue'}, got
assert next(w for w in d['wait'] if w['job'] == '정시')['since'][11:16] == t.strftime('%H:%M')
assert open(R.root('state', 'state-main.json')).read() == before and '정시' in d['big']
print('통과 3')
