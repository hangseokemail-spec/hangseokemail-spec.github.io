#!/usr/bin/env python3
"""석코노미 공개 연습. 토요일 제작이 끝나면 돌리고, '연습 통과'가 나와야 제작이 끝난 것으로 본다.
2026-12-26 석스님 "예외는 없어. 그리고 앞으론 이런 일 없게 미리미리 잘하자".

  python3 core/seokonomy/tools/rehearse.py <토>        예: 2026-12-26

일요일 아침에 서버가 하는 일을 임시 사본에서 그대로 해 본다: 잠금 → 승인기의 코드 관문(숫자 대조·글자 맞춤) → 공개 → 새 화면 파일.
허브 파일은 바꾸지 않고 사본은 지운다. 허락 파일은 만들지 않고, 받았다고 치고 넘어간다. 승인기의 AI 판정만은 연습하지 않는다(돈이 들고 한 판에 한 번뿐).
글자 맞춤은 미리 잰 값(core/seokonomy/check/textfit-<토>.json)을 쓴다. 글을 고치면 다시 재야 통과한다.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
INNER = r'''
import datetime as dt, json, os, sys
k = sys.argv[1]; sys.path[:0] = ['core/publish', 'core/tools', 'core/brief/tools', 'core/data', 'core/seokonomy/tools']
import approver as A, gate as G, numfill as NF, textfit_hold as T, weekly as W
lk = json.load(open(f'core/seokonomy/locked/{k}.json'))
nums, pool = lk['nums'], []
for n, x in nums.items():
    tok = str(x.get('tok') or '')
    if tok and not tok.startswith(('json:', 'fact:', 'radar:')):
        pool.append(n)
if pool and not NF.pool_here():
    print(f'알림: 시세 풀·카드 숫자 {len(pool)}칸은 서버에서만 대조됨: ' + ', '.join(pool[:12]))
fit = T.measured('.', k, lk)
bad, info, _ = A.gates({'app': 'seokonomy', 'key': k, 'sha': G.sha_of('.', 'seokonomy', k), 'textfit': fit})
for x in info: print('알림:', x)
if bad:
    print('막힘(승인 관문):', ' / '.join(bad)); sys.exit(1)
if (lk.get('checks') or {}).get('hold_sha') != G.sha_of('.', 'seokonomy', k):
    print('막힘(지문): 잠근 뒤 대기판이 바뀜'); sys.exit(1)
G.allowed = lambda *a, **b: (True, '연습: 허락을 받았다고 치고 공개까지 해 봄(허락 파일은 만들지 않음)')
sun = (dt.date.fromisoformat(k) + dt.timedelta(days=1)).isoformat()
rc = W.cmd_release(['--date', k, '--now', f'{sun}T06:58'])
out = [f'core/seokonomy/issues/{k}.json', f'core/seokonomy/issues/n3/{k}.json']
miss = [p for p in out if not os.path.exists(p)]
if rc or miss:
    print('막힘(공개):', f'끝 코드 {rc}', '없는 파일', miss); sys.exit(1)
top = json.load(open('core/seokonomy/issues/index.json'))['issues'][0]
if top['date'] != k:
    print('막힘(목록): 맨 위가', top['date']); sys.exit(1)
'''


def main(a):
    if len(a) != 1:
        sys.exit(__doc__)
    k, tmp = a[0], tempfile.mkdtemp(prefix='rehearse-')
    try:
        for d in ('core', 'seokonomy', 'radar'):
            if os.path.isdir(os.path.join(HUB, d)):
                shutil.copytree(os.path.join(HUB, d), os.path.join(tmp, d), symlinks=True, ignore=shutil.ignore_patterns('node_modules', '__pycache__'))
        shutil.copy(os.path.join(HUB, 'projects.json'), tmp)
        for p in (f'core/seokonomy/locked/{k}.json', f'core/seokonomy/issues/{k}.json', f'core/seokonomy/issues/n3/{k}.json', f'core/publish/ok/seokonomy-{k}.json'):
            if os.path.exists(os.path.join(tmp, p)):
                os.remove(os.path.join(tmp, p))
        r = subprocess.run([sys.executable, 'core/brief/tools/lock.py', '--lock', '--weekly', '--date', k], cwd=tmp)
        if r.returncode or not os.path.exists(os.path.join(tmp, 'core', 'seokonomy', 'locked', f'{k}.json')):
            print(f'연습 막힘 {k}: 잠금')
            return 1
        r = subprocess.run([sys.executable, '-c', INNER, k], cwd=tmp)
        print(f'연습 {"막힘" if r.returncode else "통과"} {k}')
        return 1 if r.returncode else 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
