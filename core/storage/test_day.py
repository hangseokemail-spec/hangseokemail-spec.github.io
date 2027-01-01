"""python3 core/storage/test_day.py: 그날 바뀐 것만, 그날 끝의 내용으로, 갈래와 비공개를 가려 쌓고, 지문이 다르면 했다고 적지 않는다."""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import day as Y
T = os.path.realpath(tempfile.mkdtemp()); os.environ['RUNNER_ROOT'] = T; drive = T + '/drive'; w = T + '/w'; led = T + '/led'
os.makedirs(T + '/backup/mirror'); os.makedirs(led + '/bank')
def sh(*a, at='2026-12-31T12:00:00+09:00', cwd=w):
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True, env={**os.environ, 'GIT_COMMITTER_DATE': at, 'GIT_AUTHOR_DATE': at})
def put(at, **_):
    for p, s in _['f'].items():
        os.makedirs(os.path.dirname(f'{w}/{p}'), exist_ok=True); open(f'{w}/{p}', 'w').write(s)
    sh('add', '-A'); sh('commit', '-qm', 'x', at=at)
sh('init', '-q', '-b', 'main', w, cwd=T)
put('2026-12-31T23:59:00+09:00', f={'daily/old.md': '옛것', 'snap/a.json': '1'})
put('2027-01-01T00:05:00+09:00', f={'daily/소화/2027-01-01.md': '아침', 'daily/2027-01-01.json': '{}', 'wealth/acct/a.json': '비밀 계좌', 'bank/x.json': '1', 'daily/빈.md': '', 'daily/가족/기록.md': '우리'})
put('2027-01-01T23:50:00+09:00', f={'daily/소화/2027-01-01.md': '밤', 'daily/k.md': 'gh' + 'p_' + 'a' * 36, **{f'future/{i}.md': str(i) for i in range(160)}})
put('2027-01-02T00:01:00+09:00', f={'daily/소화/2027-01-01.md': '다음날', 'daily/2027-01-02.json': '{}'})
sh('clone', '-q', '--mirror', w, T + '/backup/mirror/seoks-ledger.git', cwd=T)
Y.B.only_private = lambda l: None
Y.B.now = lambda: dt.datetime(2027, 1, 2, 2, 0, tzinfo=Y.B.KST)
def rc(a, timeout=0): shutil.copytree(a[1], drive + '/' + a[2][3:], dirs_exist_ok=True)
def listing(p, timeout=0): b = drive + '/' + p; return [{'Path': os.path.relpath(f, b), 'Size': os.path.getsize(f), 'Hashes': {'md5': Y.B.md5(f)}} for f in Y.B.walk(b)]
Y.B.rc = rc
def run(*c): sys.argv = ['day.py', *c, '--ledger', led]; return Y.main()
book = lambda: json.load(open(led + '/bank/하루.json'))['날']
assert run('todo') == 1
Y.B.listing = lambda p, timeout=0: listing(p)[1:]
assert run('run') == 1 and not book()['2027-01-01']['됨'] and run('todo') == 1
Y.B.listing = listing
assert run('run') == 0 and run('todo') == 0
r = book()['2027-01-01']; d = drive + '/' + Y.OPEN + '/2027/01/01'; m = drive + '/' + Y.MINE + '/2027/01/01'
assert open(m + '/소재 소화/daily/소화/2027-01-01.md').read() == '밤', '그날 끝의 내용'
allp = '\n'.join(os.path.join(a, f) for a, _, fs in os.walk(drive) for f in fs)
assert 'old.md' not in allp and 'snap' not in allp and '2027-01-02' not in allp and 'bank' not in allp
assert os.path.exists(m + '/wealth/wealth/acct/a.json') and 'wealth' not in '\n'.join(x for x in allp.split('\n') if x.startswith(d)) and 'wealth' not in open(d + '/설명.md').read()
assert os.path.exists(m + '/daily/daily/가족/기록.md') and '가족' not in open(d + '/설명.md').read() and r['석스뱅크 장부와 숨은 파일이라 뺌'] == ['bank/x.json']
assert r['키로 보여 뺌'] == ['daily/k.md'] and 'k.md' not in allp and r['빈 파일'] == 1, r
assert r['갈래']['Seoks Call과 매매 시험']['개수'] == 160 and '매매 시험.tar.gz' in allp
Y.B.now = lambda: dt.datetime(2027, 1, 3, 2, 0, tzinfo=Y.B.KST)
assert run('run') == 0 and '2027-01-02' not in book(), '거울이 덜 왔으면 적지 않고 기다린다'
shutil.rmtree(T); print('통과')
