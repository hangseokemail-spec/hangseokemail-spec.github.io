#!/usr/bin/env python3
"""서버 옛 백업을 드라이브로 옮기기(root로 한 번씩 손으로 돌림, 12/24 석스님 "당장 필요 없는건 다 구글 드라이브로 옮겨").

  sudo python3 tidy_root.py <이름> <경로>...        지우지 않는 시험: 크기와 키로 보이는 파일만 알려 줌
  sudo python3 tidy_root.py --go <이름> <경로>...   묶음(tar.gz) 하나로 드라이브 'AI/Seoks App/서버 보관/옛 백업/<이름>.tar.gz'에 올리고,
                                                   드라이브의 md5가 같을 때만 서버에서 지움

  sudo python3 tidy_root.py --auto [--go]           /opt·/root의 옛 백업을 스스로 고름(아래 picks) — 서버 예약 seoks-tidy.timer가 일요일마다

키·토큰으로 보이는 파일이 하나라도 있으면 그 경로는 통째로 건너뛰고 이름만 알린다(이미 묶인 tgz는 안을 들여다본다). 열려 있는 파일이 있어도 건너뛴다."""
import glob, hashlib, os, pwd, re, shutil, subprocess, sys, tarfile, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runner'))
import disk as D  # noqa: E402

DEST = 'seoks-drive:AI/Seoks App/서버 보관/옛 백업'


def secrets_in(path):
    bad = []
    for dp, _, fns in os.walk(path) if os.path.isdir(path) else [(os.path.dirname(path), [], [os.path.basename(path)])]:
        for n in fns:
            q = os.path.join(dp, n)
            if os.path.islink(q) or not os.path.isfile(q):
                continue
            if n.endswith(('.tgz', '.tar.gz')):
                with tarfile.open(q) as t:
                    for m in t:
                        if m.isfile() and (D.SECRET_NAME.search(os.path.basename(m.name)) or m.size < 2 * 1024 * 1024 and D.SECRET_BODY.search(t.extractfile(m).read())):
                            bad.append(q + '!' + m.name)
            elif D.looks_secret(q):
                bad.append(q)
    return bad


OLD = re.compile(r'^(.*?(?:\.bak|[-_.]before|(?:^|[-_.])backup|-bak|^deploy))[-_.].*\d')   # 뒤에 판·날짜가 붙은 것만(그냥 backup 폴더는 쓰는 중일 수 있다)


def picks(dirs, days=3):
    """같은 자리·같은 이름 갈래의 백업 가운데 가장 새것 하나는 늘 남기고, 나머지 중 days일 지난 것만. 하나뿐인 백업은 고르지 않는다."""
    groups = {}
    for d in dirs:
        for n in os.listdir(d):
            m, p = OLD.match(n), os.path.join(d, n)
            if m and not os.path.islink(p):
                groups.setdefault((d, m.group(1)), []).append((os.lstat(p).st_ctime, p))
    cut = time.time() - days * 86400
    return sorted(p for g in groups.values() for t, p in sorted(g)[:-1] if t < cut)


def seoks(*a):
    return subprocess.run(['sudo', '-H', '-u', 'seoks', 'rclone', *a], capture_output=True, text=True, cwd='/')


def main():
    go, a = '--go' in sys.argv, [x for x in sys.argv[1:] if x not in ('--go', '--auto')]
    if '--auto' in sys.argv:
        a = [time.strftime('%Y%m%d-auto'), *picks([d for d in glob.glob('/opt/*') + glob.glob('/opt/game/*') + ['/opt', '/root'] if os.path.isdir(d)])]
    name, paths = a[0], [os.path.realpath(p) for p in a[1:]]
    opened, take = D.open_paths(), []
    for p in paths:
        if not os.path.exists(p) or p.count('/') < 2:
            print('SKIP none', p); continue
        if any(o == p or o.startswith(p + '/') for o in opened):
            print('SKIP open', p); continue
        bad = secrets_in(p)
        print('SKIP secret' if bad else 'OK', D.du_k(p, 0)[-1][0] // 1024, 'MB', p, bad[:5])
        if not bad:
            take.append(p)
    if not go or not take:
        return
    work = tempfile.mkdtemp(prefix='tidy-', dir='/srv/seoks/tmp')
    try:
        os.chown(work, pwd.getpwnam('seoks').pw_uid, -1)
        f = os.path.join(work, name + '.tar.gz')
        with tarfile.open(f, 'w:gz', compresslevel=3) as t:
            for p in take:
                t.add(p, p.lstrip('/'))
        with tarfile.open(f) as t:   # 끝까지 다시 읽힘
            n = sum(1 for _ in t)
        os.chmod(f, 0o644)
        h = hashlib.md5()
        with open(f, 'rb') as x:
            while b := x.read(1 << 20):
                h.update(b)
        r = seoks('copyto', f, f'{DEST}/{name}.tar.gz', '--drive-chunk-size', '16M')
        m = seoks('md5sum', f'{DEST}/{name}.tar.gz').stdout.split()
        if r.returncode or not m or m[0] != h.hexdigest():
            print('UPLOAD_NOT_VERIFIED nothing deleted', r.stderr[-300:]); sys.exit(1)
        print('UPLOADED md5 same', os.path.getsize(f) // 1048576, 'MB', n, 'items')
        for p in take:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
            print('REMOVED', p)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print('DISK', D.df('/'))


if __name__ == '__main__':
    main()
