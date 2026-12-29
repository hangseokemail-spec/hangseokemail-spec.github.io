#!/usr/bin/env python3
"""허브 안쪽 기록 → 구글 드라이브 보관 (석스님 12/11 19:38 "사이트 파일도 너무 많은데.. 이거 구글 드라이브 충분히 활용하고.. 조정해봐").

다 끝난 기록 중 N일(기본 30) 지난 것을 달마다 tar.gz 하나로 묶어 드라이브 `AI/원장 보관/허브/<YYYY>/<MM>/`에 올리고,
드라이브 쪽 md5가 로컬과 같을 때만 저장소에서 지운다(지운 목록은 core/storage/hub_archive.jsonl). 드라이브 원본은 지우지 않는다.

  python3 core/storage/hub_archive.py run --hub . --days 30 --remote 'seoks-drive:AI/원장 보관/허브' [--dry]
  python3 core/storage/hub_archive.py selftest

대상(다 끝난 것만): core/signal/*/inbox/done/** · core/b/inbox/done/** · core/b/results/<YYYYMMDD>/** · core/orders/replies/*.md
· core/agents/tasks/req/** · core/agents/tasks/out/** · tools/old/<이름>-<YYYYMMDD>/**(옛 화면) — 날짜는 파일·폴더 이름의 YYYYMMDD 또는 YYYY-MM-DD(없으면 건너뜀).
LAST_READ·log.jsonl·README처럼 날짜 없는 파일은 손대지 않는다. 출력에는 개수만.
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile

KST = dt.timezone(dt.timedelta(hours=9))
PATTERNS = ['core/signal/*/inbox/done/**/*', 'core/b/inbox/done/**/*', 'core/b/results/*/**/*',
            'core/orders/replies/*.md', 'core/agents/tasks/req/**/*', 'core/agents/tasks/out/**/*', 'tools/old/*/**/*']
DATE = re.compile(r'(20\d{2})-?([01]\d)-?([0-3]\d)')
LOG = 'core/storage/hub_archive.jsonl'


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def date_of(rel):
    for part in reversed(rel.split('/')):
        m = DATE.search(part)
        if m:
            try:
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None
    return None


def pick(hub, days, today=None):
    today = today or dt.datetime.now(KST).date()
    cut = today - dt.timedelta(days=days)
    out = {}
    seen = set()
    for pat in PATTERNS:
        for p in glob.glob(os.path.join(hub, pat), recursive=True):
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, hub).replace(os.sep, '/')
            if rel in seen or os.path.basename(rel) in ('README.md', '.gitkeep', 'LAST_READ', 'log.jsonl'):
                continue
            seen.add(rel)
            d = date_of(rel)
            if d and d < cut:
                out.setdefault(f'{d:%Y-%m}', []).append(rel)
    return out


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def rclone(*a):
    return subprocess.run(['rclone', *a], capture_output=True, text=True, timeout=600)


def run(hub, days, remote, dry=False):
    groups = pick(hub, days)
    n = sum(len(v) for v in groups.values())
    print(f'대상 {n}개 · 달 {len(groups)}개({", ".join(sorted(groups)) or "없음"}) · {days}일 지난 것')
    if dry or not n:
        return 0
    stamp = dt.datetime.now(KST).strftime('%Y%m%d-%H%M')
    tmp = tempfile.mkdtemp(prefix='hub-archive-')
    rc = 0
    try:
        for ym, files in sorted(groups.items()):
            name = f'hub-{ym}-{stamp}.tar.gz'
            local = os.path.join(tmp, name)
            with tarfile.open(local, 'w:gz') as t:
                for rel in sorted(files):
                    t.add(os.path.join(hub, rel), arcname=rel)
            dest = f"{remote.rstrip('/')}/{ym[:4]}/{ym[5:]}/{name}"
            r = rclone('copyto', local, dest)
            if r.returncode != 0:
                print(f'{ym}: 올리기 실패 — 지우지 않음'); rc = 1
                continue
            r = rclone('md5sum', dest)
            got = (r.stdout.split() or [''])[0]
            if got != md5(local):
                print(f'{ym}: 드라이브 md5가 다름 — 지우지 않음'); rc = 1
                continue
            for rel in files:
                os.remove(os.path.join(hub, rel))
            with open(os.path.join(hub, LOG), 'a', encoding='utf-8') as f:
                f.write(json.dumps({'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'month': ym, 'n': len(files),
                                    'drive': dest.split(':', 1)[-1], 'md5': got, 'files': sorted(files)}, ensure_ascii=False) + '\n')
            print(f'{ym}: {len(files)}개 → 드라이브(md5 같음), 저장소에서 지움')
    finally:
        for f in glob.glob(os.path.join(tmp, '*')):
            os.remove(f)
        os.rmdir(tmp)
    return rc


def selftest():
    d = tempfile.mkdtemp()
    def w(rel):
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('x')
    w('core/signal/hq/inbox/done/20261001-0900-a.md'); w('core/signal/hq/inbox/20261001-0900-live.md')
    w('core/b/results/20261002/x.md'); w('core/orders/replies/2026-10-03-0900-hq.md'); w('core/orders/replies/LAST_READ')
    w('core/agents/tasks/out/20261205-z.json'); w('core/b/inbox/done/nodate.md')
    g = pick(d, 30, today=dt.date(2026, 12, 11))
    got = sorted(x for v in g.values() for x in v)
    assert got == ['core/b/results/20261002/x.md', 'core/orders/replies/2026-10-03-0900-hq.md',
                   'core/signal/hq/inbox/done/20261001-0900-a.md'], got
    print('selftest ok')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'selftest':
        selftest()
    elif cmd == 'run':
        sys.exit(run(arg('--hub', '.'), int(arg('--days', '30')), arg('--remote', 'seoks-drive:AI/원장 보관/허브'), '--dry' in sys.argv))
    else:
        print(__doc__)
        sys.exit(2)
