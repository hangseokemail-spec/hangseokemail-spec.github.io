#!/usr/bin/env python3
"""일감 결과의 그림·영상(core/b/results)을 드라이브에도 올리고, 어디 있는지 적어 두기 — 2026-12-23 전략실 편지 1007-2.

허브를 받는 양의 큰 몫이 결과 그림이라 드라이브에 올려 둔다. run은 올리기만 하고, prune이 저장소에서 지운다
(석스님 12/30 06:02 "깃허브 옛날 버전 것들은 다 지우고 필요해 보이는건 구글 드라이브 백업"). 30일 지난 결과를 묶어 옮기는 일은 hub_archive.py.

  python3 core/storage/results_media.py run --hub . [--remote 'seoks-drive:AI/원장 보관/허브/결과 그림'] [--dry]
  python3 core/storage/results_media.py prune --hub . [--days 7] [--dry]   날짜 폴더가 7일 지났고, 지금 드라이브에 md5가 같은 것이 있고, 코드가 부르지 않는 것만
  python3 core/storage/results_media.py selftest

목록 core/storage/results_media.json: {경로: {md5, size, id}} — md5가 드라이브와 같은 것만 적는다.
보기: https://drive.google.com/file/d/<id>/view (석스님 계정만 열림 — 공유 주소는 만들지 않음).
"""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

EXT = ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.mp4', '.webm', '.mov', '.wav', '.mp3', '.pdf', '.pptx')
ROOT = 'core/b/results'
BOOK = 'core/storage/results_media.json'
REMOTE = 'seoks-drive:AI/원장 보관/허브/결과 그림'


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def scan(hub):
    """{경로: {md5, size}} — 결과 폴더의 그림·영상."""
    out = {}
    for d, _, fs in os.walk(os.path.join(hub, ROOT)):
        for f in fs:
            if f.lower().endswith(EXT):
                p = os.path.join(d, f)
                out[os.path.relpath(p, hub).replace(os.sep, '/')] = {'md5': md5(p), 'size': os.path.getsize(p)}
    return out


def load(hub):
    try:
        return json.load(open(os.path.join(hub, BOOK), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def matched(todo, listing):
    """드라이브 목록(rclone lsjson --hash)에서 md5가 같은 것만."""
    got = {x['Path']: x for x in listing if not x.get('IsDir')}
    ok = {}
    for rel, v in todo.items():
        x = got.get(rel[len(ROOT) + 1:])
        if x and (x.get('Hashes') or {}).get('md5') == v['md5'] and x.get('ID'):
            ok[rel] = dict(v, id=x['ID'])
    return ok


def run(hub, remote, dry=False):
    book, now = load(hub), scan(hub)
    todo = {k: v for k, v in now.items() if (book.get(k) or {}).get('md5') != v['md5']}
    mb = sum(v['size'] for v in todo.values()) / 1e6
    print(f'결과 그림·영상 {len(now)}개 · 새로 올릴 것 {len(todo)}개({mb:.1f}MB)')
    if dry or not todo:
        return 0
    with tempfile.NamedTemporaryFile('w', suffix='.txt', encoding='utf-8') as t:
        t.write('\n'.join(k[len(ROOT) + 1:] for k in sorted(todo)) + '\n')
        t.flush()
        r = subprocess.run(['rclone', 'copy', os.path.join(hub, ROOT), remote, '--files-from-raw', t.name, '--checksum', '--transfers', '4'],
                           capture_output=True, text=True, timeout=1500)
        if r.returncode:
            print('올리기 일부 실패 — 올라간 것만 적고 나머지는 다음에')
        ls = subprocess.run(['rclone', 'lsjson', remote, '-R', '--hash', '--files-only', '--files-from-raw', t.name], capture_output=True, text=True, timeout=600)
    if ls.returncode:
        print('드라이브 목록을 못 읽음 — 적지 않음')
        return 1
    ok = matched(todo, json.loads(ls.stdout or '[]'))
    book.update(ok)
    with open(os.path.join(hub, BOOK), 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=0, sort_keys=True)
        f.write('\n')
    print(f'md5 대조 맞음 {len(ok)}개 · 못 맞춘 것 {len(todo) - len(ok)}개 (지운 것 없음)')
    return 0 if len(ok) == len(todo) else 1


def called(hub, rels):
    """코드와 화면이 부르는 그림(파일 이름이나 그 폴더를 적은 곳이 있으면 부르는 것으로 본다). 문서와 기록에 적힌 것은 치지 않는다."""
    names, dirs = {}, {}
    for r in rels:
        names.setdefault(os.path.basename(r), set()).add(r)
        d = os.path.dirname(r)
        while d.count('/') >= 4:   # core/b/results/<날짜>/<일>까지
            dirs.setdefault(d, set()).add(r)
            d = os.path.dirname(d)
    pat = '\n'.join([*names, *dirs]) + '\n'
    r = subprocess.run(['git', '-C', hub, 'grep', '-I', '-h', '-F', '-f', '-', '--', '*.py', '*.js', '*.mjs', '*.html', '*.css', '*.sh', '*.json', '*.yml',
                        ':(exclude)core/b', ':(exclude)core/signal', ':(exclude)core/storage', ':(exclude)core/ops', ':(exclude)core/agents'],
                       input=pat, capture_output=True, text=True, timeout=300)
    if r.returncode > 1:
        raise RuntimeError('부르는 곳을 못 찾아봄')
    out = set()
    for k, v in [*names.items(), *dirs.items()]:
        if k in r.stdout:
            out |= v
    return out


def prune(hub, remote, days=7, dry=False, today=None):
    today = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    book, old = load(hub), {}
    for rel, v in scan(hub).items():
        m = re.match(re.escape(ROOT) + r'/(20\d\d)-?(\d\d)-?(\d\d)/', rel)
        if m and (today - dt.date(*map(int, m.groups()))).days > days and (book.get(rel) or {}).get('md5') == v['md5']:
            old[rel] = v
    use = called(hub, old) if old else set()   # 한 번만(12/30: 그림마다 다시 찾아 447번 도느라 40분을 넘김)
    old = {k: v for k, v in old.items() if k not in use}
    if not old:
        print('지울 결과 그림 없음')
        return 0
    ls = subprocess.run(['rclone', 'lsjson', remote, '-R', '--hash', '--files-only'], capture_output=True, text=True, timeout=600)
    if ls.returncode:
        print('드라이브 목록을 못 읽음, 지우지 않음')
        return 1
    ok = matched(old, json.loads(ls.stdout or '[]'))
    if not dry:
        for rel in ok:
            os.remove(os.path.join(hub, rel))
    print(f"{'(시험) ' if dry else ''}{days}일 지난 결과 그림 {len(ok)}개 {sum(v['size'] for v in ok.values()) / 1e6:.0f}MB를 저장소에서 지움. 드라이브에서 못 맞춰 남김 {len(old) - len(ok)}개")
    return 0


def selftest():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, ROOT, '20261222', '가'))
        for n, b in (('가/a.png', b'a'), ('b.JPG', b'b'), ('c.md', b'c')):
            open(os.path.join(d, ROOT, '20261222', n), 'wb').write(b)
        s = scan(d)
        assert sorted(os.path.basename(k) for k in s) == ['a.png', 'b.JPG'], s
        ka, kb = f'{ROOT}/20261222/가/a.png', f'{ROOT}/20261222/b.JPG'
        ls = [{'Path': '20261222/가/a.png', 'ID': 'X1', 'Hashes': {'md5': s[ka]['md5']}}, {'Path': '20261222/b.JPG', 'ID': 'X2', 'Hashes': {'md5': '다름'}}]
        ok = matched(s, ls)
        assert list(ok) == [ka] and ok[ka]['id'] == 'X1', ok
        assert kb not in ok
        # 부르는 곳 찾기는 그림 수와 상관없이 한 번만
        n, keep = [], globals()['called']
        globals().update(called=lambda h, o: n.append(1) or set(o), load=lambda h: s)
        assert prune(d, 'x:', today=dt.date(2027, 1, 30)) == 0 and len(n) == 1, n
        globals()['called'] = keep
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv
    opt = lambda n, v: a[a.index(n) + 1] if n in a else v
    if 'selftest' in a:
        selftest()
    elif 'prune' in a:
        sys.exit(prune(opt('--hub', '.'), opt('--remote', REMOTE), int(opt('--days', '7')), '--dry' in a))
    elif 'run' in a:
        sys.exit(run(opt('--hub', '.'), opt('--remote', REMOTE), '--dry' in a))
    else:
        print(__doc__)
        sys.exit(2)
