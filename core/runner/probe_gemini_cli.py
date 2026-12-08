#!/usr/bin/env python3
"""제미나이 CLI 시험(석스님 12/8 14:06 "제미나이 일은 가능하다면 cli로") — 서버 실행기 사용자(줄 codex)에서
gemini 명령이 있는지·구글 계정(구독) 로그인으로 짧은 답을 내는지만 본다. API 키는 빼고 돌린다. 키·토큰은 적지 않는다."""
import json, os, shutil, subprocess, sys, tempfile, datetime as dt

out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'core/ops/probe_gemini_cli.json'
res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'),
       'user': os.environ.get('USER') or os.environ.get('LOGNAME'), 'path': shutil.which('gemini') or (os.path.expanduser('~/.local/bin/gemini') if os.path.exists(os.path.expanduser('~/.local/bin/gemini')) else None)}
env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}
env['GEMINI_FORCE_FILE_STORAGE'] = 'true'
home = os.path.expanduser('~/.gemini')
res['has_settings'] = os.path.exists(os.path.join(home, 'settings.json'))
res['has_oauth_file'] = os.path.exists(os.path.join(home, 'oauth_creds.json')) or os.path.exists(os.path.join(home, 'gemini-credentials.json'))
if not res['path']:
    res['ok'], res['why'] = False, 'gemini 명령 없음 — 작업 gemini-cli-install(npm, ~/.local)이 설치'
else:
    try:
        v = subprocess.run([res['path'], '--version'], capture_output=True, text=True, timeout=60, env=env)
        res['version'] = (v.stdout or v.stderr).strip()[:40]
        r = subprocess.run([res['path'], '-p', '한 단어로만 답해: 확인', '-o', 'json'], cwd=tempfile.mkdtemp(),
                           capture_output=True, text=True, timeout=180, env=env)
        low = (r.stderr + r.stdout).lower()
        try:
            j = json.loads(r.stdout)
            ans = (j.get('response') or '').strip()
            res['models'] = list(((j.get('stats') or {}).get('models') or {}).keys())
        except ValueError:
            ans = ''
        res['rc'], res['answer'] = r.returncode, ans[:40]
        res['ok'] = r.returncode == 0 and bool(ans)
        if not res['ok']:
            res['why'] = ('quota' if any(w in low for w in ('429', 'quota', 'exhausted')) else
                          'auth — 구글 계정 로그인 필요' if any(w in low for w in ('login', 'auth', 'credential', 'oauth')) else 'fail')
            res['tail'] = [l for l in r.stderr.splitlines() if 'token' not in l.lower() and 'key' not in l.lower()][-4:]
    except subprocess.TimeoutExpired:
        res['ok'], res['why'] = False, 'timeout — 로그인 창을 기다리는 중일 수 있음'
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
