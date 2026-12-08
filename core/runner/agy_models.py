#!/usr/bin/env python3
"""Antigravity 구독 안의 모델 목록과 Claude·GPT 몫 시험(석스님 12/8 16:46 "ㅇㅇ" — GPT 구독 12/21 해지 뒤 교차 확인용 GPT 일을 이 몫으로).
결과 core/ops/agy_models.json. 키·토큰 안 적음."""
import json, os, re, shutil, subprocess, tempfile, datetime as dt
exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
env = {k: v for k, v in os.environ.items() if k not in ('GEMINI_API_KEY', 'GEMINI_RESEARCH_KEY', 'GOOGLE_API_KEY')}


def agy(*args, t=150):
    cmd = ['dbus-run-session', '--', 'sh', '-c', 'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$@"', 'agy', exe, *args]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t, env=env, cwd=tempfile.mkdtemp(), stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 'timeout', '', ''


res = {'at': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='seconds')}
rc, o, e = agy('models', t=60)
res['models_raw'] = [l for l in (o + e).splitlines() if l.strip()][:60]
names = []
for l in res['models_raw']:
    for tok in re.split(r'[\s|,]+', l):
        if re.match(r'^[a-z][a-z0-9.\-_]*\d[a-z0-9.\-_]*$', tok, re.I) and tok.lower() not in names:
            names.append(tok)
res['names'] = names
res['tests'] = {}
for kind in ('gpt', 'claude', 'gemini'):
    cand = [n for n in names if kind in n.lower()]
    if not cand:
        continue
    m = cand[0]
    rc, o, e = agy('-p', '2와 3을 더한 값을 JSON으로만: {"sum": 숫자}', '--model', m, '--output-format', 'json', '--print-timeout', '120s')
    res['tests'][kind] = {'model': m, 'rc': rc, 'out': (o or '')[-400:], 'err': [l for l in (e or '').splitlines() if l.strip() and 'token' not in l.lower()][-3:]}
rc, o, e = agy('-p', '2와 3을 더한 값을 JSON으로만: {"sum": 숫자}', '--output-format', 'json', '--print-timeout', '120s')
res['default_json_sample'] = (o or '')[-600:]
json.dump(res, open('core/ops/agy_models.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False)[:3000])
