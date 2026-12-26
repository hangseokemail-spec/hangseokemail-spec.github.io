#!/usr/bin/env python3
"""app_fresh.py 시험 — 브리프 없는 날(미국 휴장 다음 날)에는 브리프 잠금 경보를 보내지 않는다. python3 core/tools/test_app_fresh.py"""
import glob, json, os, shutil, subprocess, sys, tempfile
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run(now, exp):
    with tempfile.TemporaryDirectory() as d:
        for p in ('core/brief/tools/today.py', 'core/calendar.json', 'core/data/prices.py'):
            os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True)
            shutil.copy(os.path.join(HUB, p), os.path.join(d, p))
        os.makedirs(os.path.join(d, 'core/data/prices'), exist_ok=True)
        json.dump({'daily': {'us': {'expected': exp, 'asof': exp}}}, open(os.path.join(d, 'core/data/prices/status.json'), 'w'))
        r = subprocess.run([sys.executable, os.path.join(HUB, 'core/tools/app_fresh.py'), 'run', '--hub', d, '--root', '', '--now', now], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        res = json.load(open(os.path.join(d, 'core/ops/app_fresh.json'), encoding='utf-8'))
        return res, [os.path.basename(p) for p in glob.glob(os.path.join(d, 'core/signal/hq/inbox/*brief-lock*'))]


res, box = run('2026-12-26T08:28:00+09:00', '2026-12-24')
assert not box and [r for r in res['apps'] if r['job'] == 'brief-lock'][0]['ok'], (res, box)   # 12/25 휴장 → 12/26 브리프 없음
res, box = run('2026-12-24T08:28:00+09:00', '2026-12-23')
assert box, res                                                                                 # 발행일에 잠금이 없으면 그대로 경보
print('app_fresh 시험 통과')
