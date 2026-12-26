#!/usr/bin/env python3
"""대기판 화면 검사 — RUN-weekly 5절 6번(임시 사본에 대기판을 넣고 screen_v3를 돌림)을 한 번에 한다.
  python3 core/seokonomy/tools/screen_hold.py --sat 2026-12-26   → core/seokonomy/check/screen-<토>.json, 걸리면 끝 코드 1
크로미움이 없는 자리에서는 깃허브로 보낸다: core/heavy/req/에 {"name": "seokonomy_screen", "args": "--sat <토>"} (core/heavy/README.md)
"""
import argparse, datetime as dt, hashlib, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sat', required=True)
    sat = ap.parse_args().sat
    hold = os.path.join(ROOT, 'core/seokonomy/hold', sat, 'seokonomy.json')
    t = os.path.join(tempfile.mkdtemp(), 'site')
    shutil.copytree(ROOT, t, symlinks=True, ignore=shutil.ignore_patterns('.git', 'node_modules', 'priv'))
    issues = os.path.join(t, 'core/seokonomy/issues')
    shutil.copy(hold, os.path.join(issues, sat + '.json'))
    p = os.path.join(issues, 'index.json')
    ix = json.load(open(p, encoding='utf-8'))
    ix['issues'] = [{'issue': 0, 'date': sat, 'headline': '', 'summary': '', 'v': 3}] + [x for x in ix['issues'] if x.get('date') != sat]
    json.dump(ix, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'core/seokonomy/tools/screen_v3.py'), '--root', t, '--issue', sat],
                       capture_output=True, text=True, timeout=900)
    out = [x for x in (r.stdout + '\n' + r.stderr).splitlines() if x.strip()]
    kst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')
    json.dump({'sat': sat, 'at': kst, 'sha256': hashlib.sha256(open(hold, 'rb').read()).hexdigest(), 'ok': r.returncode == 0, 'code': r.returncode, 'lines': out[-60:]},
              open(os.path.join(ROOT, 'core/seokonomy/check', f'screen-{sat}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('화면 검사', sat, '걸림 없음' if r.returncode == 0 else '걸림 또는 실패')
    return r.returncode


if __name__ == '__main__':
    sys.exit(main())
