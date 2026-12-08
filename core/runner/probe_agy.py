#!/usr/bin/env python3
"""Antigravity CLI(agy) 시험 — 구글이 2026-06-18부터 제미나이 CLI 구독 로그인을 닫아(12/8 15:49 서버 화면 확인) 구독 몫을 쓰려면 agy뿐.
석스님 12/8 15:53 "키링 설정까지 시도해". 줄 codex 사용자에서: 설치 여부·버전·도움말(비대화 실행·출력 형식)·키링 도구 유무·
키링(dbus-run-session + gnome-keyring 빈 암호) 안에서 짧은 답이 나오는지. 키·토큰은 적지 않는다."""
import json, os, shutil, subprocess, sys, tempfile, datetime as dt
out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else 'core/ops/probe_agy.json'
exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds'),
       'path': exe if os.path.exists(exe) else None,
       'gnome_keyring': bool(shutil.which('gnome-keyring-daemon')), 'dbus_run_session': bool(shutil.which('dbus-run-session'))}
env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}


def run(args, t=60):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t, env=env, cwd=tempfile.mkdtemp())
        return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return 'timeout', ''


def clean(o, n=8):
    return [l for l in o.splitlines() if l.strip() and 'token' not in l.lower() and 'key' not in l.lower()][-n:]


if res['path']:
    rc, o = run([exe, '--version']); res['version'] = o.strip()[:80]
    rc, o = run([exe, '--help']); res['help'] = [l for l in o.splitlines() if l.strip()][:80]
    q = '한 단어로만 답해: 확인'
    if res['gnome_keyring'] and res['dbus_run_session']:
        wrap = ['dbus-run-session', '--', 'sh', '-c',
                'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$0" -p "$1"', exe, q]
        rc, o = run(wrap, 150); res['route'] = 'keyring'
    else:
        rc, o = run([exe, '-p', q], 150); res['route'] = 'plain'
    res['p_rc'], res['p_tail'] = rc, clean(o)
    if res['gnome_keyring'] and res['dbus_run_session']:
        rc2, o2 = run(['dbus-run-session', '--', 'sh', '-c', 'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$0" usage', exe], 60)
    else:
        rc2, o2 = run([exe, 'usage'], 60)
    res['usage'] = clean(o2, 15)
    res['ok'] = rc == 0 and '확인' in o
    if not res['ok']:
        low = o.lower()
        res['why'] = ('키링 도구 없음 — sudo apt install -y gnome-keyring dbus-user-session' if not (res['gnome_keyring'] and res['dbus_run_session'])
                      else '로그인 필요' if any(w in low for w in ('sign in', 'login', 'oauth', 'not signed', 'authenticate')) else 'fail')
else:
    res['ok'], res['why'] = False, '설치 안 됨'
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False)[:3000])
