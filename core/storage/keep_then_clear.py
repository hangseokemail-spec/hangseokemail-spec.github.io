#!/usr/bin/env python3
"""임시 저장소 사본에서 깃허브에 없는 것만 석스뱅크에 넣고, 드라이브에서 다시 꺼내 같은지 본 뒤 사본을 지운다.
  keep_then_clear.py <사본> --ledger <장부> --name <이름> --what <무엇> --use <쓸 곳>
하나라도 확인이 안 되면 지우지 않고 1로 끝난다. 서버에서만. 임시 폴더(/tmp) 아래만 다룬다."""
import argparse, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bank as B
sys.path.insert(0, os.path.join(B.HUB, 'core/runner'))
import disk as D


def git(d, *a):
    return subprocess.run(['git', '-c', 'core.quotepath=off', '-C', d, *a], capture_output=True, text=True, check=True, timeout=600).stdout


def left(d):
    """깃허브에 없는 것. 새로 생긴 파일만 다룬다(고친 파일, 안 올린 커밋, 따로 둔 것이 있으면 멈춤)."""
    git(d, 'fetch', '-q', '--prune', 'origin')
    if git(d, 'log', '--oneline', 'HEAD', '--branches', '--not', '--remotes').strip() or git(d, 'stash', 'list').strip():
        sys.exit('멈춤: 안 올린 커밋이나 따로 둔 것이 있음')
    st = [x for x in git(d, 'status', '--porcelain', '-z', '-uall', '--ignored').split('\0') if x]
    if any(x[:2] not in ('??', '!!') for x in st):
        sys.exit('멈춤: 고친 파일이 있음')
    return [x[3:] for x in st if '__pycache__' not in x]


def main(argv=None, take=None, rc=None):
    p = argparse.ArgumentParser(); p.add_argument('repo'); [p.add_argument('--' + k, required=True) for k in ('ledger', 'name', 'what', 'use')]
    a = p.parse_args(argv); d = os.path.realpath(a.repo)
    if not os.path.isdir(d):
        print('이미 없음'); return 0
    if not d.startswith(tuple(os.path.realpath(t) + '/' for t in D.TMP_DIRS)) or os.lstat(a.repo).st_uid != os.getuid():
        sys.exit('멈춤: 임시 폴더의 내 사본이 아님')
    if any(o == d or o.startswith(d + '/') for o in D.open_paths()):
        sys.exit('멈춤: 쓰는 중')
    files = left(d)
    if any(f.endswith('/') for f in files):
        sys.exit('멈춤: 폴더째로만 보이는 것이 있음(속의 저장소이거나 무시된 폴더)')
    print('깃허브에 없는 파일', len(files), '개')
    if any(os.path.islink(os.path.join(d, f)) or B.secret(os.path.join(d, f)) for f in files):
        sys.exit('멈춤: 키로 보이거나 이어진 파일이 있음')
    if files:
        rel = f"글/{os.path.basename(os.path.dirname(d))}-{os.path.basename(d)}"; to = os.path.join(B.SERVER_IN, rel)
        want = {f'{rel}/{f}.남김' if B.SKIP.search(f) or not os.path.getsize(os.path.join(d, f)) else f'{rel}/{f}': f for f in files}
        if any(k.endswith('.남김') for k in want):
            sys.exit('멈춤: 석스뱅크가 건너뛰는 이름이나 빈 파일이 있음')
        for k, f in want.items():
            os.makedirs(os.path.dirname(os.path.join(B.SERVER_IN, k)), exist_ok=True); shutil.copyfile(os.path.join(d, f), os.path.join(B.SERVER_IN, k))
        n = B.make_note('글', a.name, a.what, a.use, src='서버 임시 사본')
        if B.check_note(n):
            sys.exit('멈춤: 설명이 모자람')
        B.put_note(B.SERVER_IN, rel, n)
        (take or B.cmd_take)(argparse.Namespace(ledger=a.ledger))
        with tempfile.TemporaryDirectory() as t:      # 드라이브에서 다시 꺼내 한 바이트씩
            (rc or B.rc)(['copy', f'@R:{B.ROOT}/서버/{rel}', t])
            bad = [f for f in files if not os.path.isfile(os.path.join(t, f)) or open(os.path.join(t, f), 'rb').read() != open(os.path.join(d, f), 'rb').read()]
        if bad:
            sys.exit(f'멈춤: 드라이브의 것과 다른 파일 {len(bad)}개. 지우지 않음')
    if left(d) != files:
        sys.exit('멈춤: 그 사이 바뀜')
    shutil.rmtree(d)
    print(f'석스뱅크에 {len(files)}개 넣고 다시 꺼내 같음을 확인. 사본 지움')
    return 0


if __name__ == '__main__':
    sys.exit(main())
