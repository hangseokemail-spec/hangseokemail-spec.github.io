"""job.py 시험: 가짜 AI로 뽑기, 채점, 엮기, 편집, 공개까지 한 바퀴. python3 core/radar/kick/test_job.py <장부 사본>"""
import datetime as dt, json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import job, signals as SG
SRC = sys.argv[1]; L = tempfile.mkdtemp()
os.makedirs(L + '/digest'); os.symlink(os.path.abspath(SRC + '/digest/calls'), L + '/digest/calls'); os.makedirs(L + '/radar'); os.symlink(os.path.abspath(SRC + '/radar/v2'), L + '/radar/v2')
shutil.copytree(SRC + '/future/kick', L + '/future/kick')
job.now = lambda: dt.datetime(2026, 12, 30, 12, tzinfo=job.KST)
R = SRC + '/future/kick/run/1230/'
K = job.Kick(L); G = json.load(open(R + 'groups.json')); C = {c['id']: c for c in json.load(open(R + 'checked.json'))}
def fake(meter, label, txt):
    n = label.split()[0]
    if '신호' in label: return json.load(open(R + f'ans/{n}.json'))
    if '채점' in label:
        q = ' '.join(SG.body(SG.jl(K.by[n][-1][1])).split('.')[3].split())
        return {'r': [{'n': 1, 'done': '맞음', 'why': '시험', 'quote': q}, {'n': 2, 'done': '틀림', 'why': '시험', 'quote': 'this quote is not in the call at all'}]}
    if '묶기' in label: return G
    return json.load(open(R + f'ans2/{n}.json'))
job.codex = fake
job.opus = lambda m, l, t: {'changes': [json.loads(json.dumps(C[i])) for i in ('optic', 'memory', 'launch')]}
for c in K.ch['changes']: c['date'] = '2026-11-01'
due = K.due(); assert due, '채점할 것이 있어야 함'
t = next(iter(due)); job.grade(K, None, t, due[t][:1]); assert due[t][0][0]['test'][due[t][0][1]]['done'] == '맞음'
x = dict(due[t][0][0]['test'][0]); 
shutil.rmtree(L + '/future/kick/sig', ignore_errors=True); K.sig = {}
new = K.new(); print('새 콜', new); assert 'MU' in new
for t in [t for t in new if os.path.exists(R + f'ans/{t}.json')]: job.extract(K, None, t)
assert K.ready() and len(K.sig) >= 5
job.weave(K, None, 9e12); assert not K.st['since'] and os.path.exists(L + '/future/kick/pending.json')
job.edit(K, None); assert [c['id'] for c in K.ch['changes']] == ['optic', 'memory', 'launch'] and K.ch['old']
rc, why = job.publish(K, L + '/kick.json', True); assert rc and '웃돈' in why and os.path.exists(L + '/future/kick/pending.json')
for c in K.ch['changes']: c.update(json.loads(json.dumps(c, ensure_ascii=False).replace('웃돈이 붙는다', '더 비싸게 판다').replace('자리', '곳')))
rc, why = job.publish(K, L + '/kick.json', True); print('공개', rc, why); assert not rc and not os.path.exists(L + '/future/kick/pending.json')
shutil.rmtree(L); print('통과')
