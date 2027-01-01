"""python3 core/storage/test_keep_then_clear.py: 넣고 꺼내 같을 때만 지우고, 아니면 남긴다."""
import os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keep_then_clear as K
T = os.path.realpath(tempfile.mkdtemp()); K.D.TMP_DIRS = [T]; K.B.SERVER_IN = T + '/in'; drive = T + '/drive'
sh = lambda *a, cwd=T: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=cwd, check=True, capture_output=True)
sh('init', '-q', '--bare', '-b', 'main', 'o.git'); d = T + '/api/nova'
def new():
    shutil.rmtree(d, ignore_errors=True); sh('clone', '-q', T + '/o.git', d)
    if not os.path.exists(d + '/a'): open(d + '/a', 'w').write('1'); sh('add', '-A', cwd=d); sh('commit', '-qm', 'a', cwd=d); sh('push', '-q', 'origin', 'HEAD:main', cwd=d)
    os.makedirs(d + '/편집실/호', exist_ok=True); open(d + '/편집실/호/글 하나.md', 'w').write('만들다 만 글')
take = lambda a: shutil.copytree(K.B.SERVER_IN, drive, dirs_exist_ok=True)
rc = lambda a: shutil.copytree(drive + '/' + a[1].split('/서버/')[1], a[2], dirs_exist_ok=True)
arg = [d, '--ledger', T, '--name', '노바 글', '--what', '폐간 전에 만들다 만 호의 글', '--use', '노바를 다시 볼 때']
def stops(**k):
    try: K.main(arg, **{'take': take, 'rc': rc, **k})
    except SystemExit as e: assert '멈춤' in str(e), e; assert os.path.isdir(d); return str(e)
    raise AssertionError('지워짐')
new(); assert '다른' in stops(rc=lambda a: None)
new(); open(d + '/a', 'w').write('2'); assert '고친' in stops()
new(); sh('commit', '--allow-empty', '-qm', 'x', cwd=d); assert '안 올린' in stops()
new(); assert K.main(arg, take=take, rc=rc) == 0 and not os.path.exists(d); assert open(drive + '/글/api-nova/편집실/호/글 하나.md').read() == '만들다 만 글'
assert K.main(arg[:0] + arg, take=take, rc=rc) == 0 if os.path.exists(d) else True
shutil.rmtree(T); print('통과')
