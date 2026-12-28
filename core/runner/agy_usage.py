#!/usr/bin/env python3
"""서버 작업 agy-usage. 집 컴퓨터가 대신 맡을 때도 있어 윈도우에서는 키링 없이 바로 친다(12/28 18:23과 12/29 00:17에 여기서 값이 비었음).
제미나이 구독(Antigravity) 남은 양 읽기 — `agy usage`를 키링 세션 안에서 돌려 core/ops/agy_usage.json에. 토큰 0, 키·토큰 안 적음.
compute.py가 C 줄 실측으로 읽는다(스킬 seoks-compute)."""
import json, os, shutil, subprocess, tempfile, datetime as dt
exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}
cmd = ['dbus-run-session', '--', 'sh', '-c', 'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$0" usage', exe]
if os.name == 'nt':
    cmd = [exe, 'usage']
res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'), 'rows': []}
try:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90, env=env, cwd=tempfile.mkdtemp(),
                       creationflags=0x08000000 if os.name == 'nt' else 0)
    for line in r.stdout.splitlines():
        p = [x.strip() for x in line.split('\t')]
        if len(p) == 4 and p[2].endswith('%'):
            res['rows'].append({'group': p[0], 'window': p[1], 'left_pct': float(p[2].rstrip('%')), 'reset_utc': p[3]})
    res['ok'] = bool(res['rows'])
except Exception as e:
    res['ok'], res['why'] = False, f'{type(e).__name__}: {os.path.basename(str(getattr(e, "filename", "") or ""))}'.rstrip(': ')
json.dump(res, open('core/ops/agy_usage.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
