#!/usr/bin/env python3
"""agy(Antigravity CLI) 머리 없는 실행에서 웹 검색·웹 읽기 도구만 허용하는 목록 찾기 — 주문 O-hq-agy웹권한(석스님 12/12 17:08 "대안1번 진행해봐").

  python3 core/runner/agy_webperm.py [--model gemini-4-neon-high] [--out core/ops/probe_agy_web.json]

- 문제: `agy -p`를 사람 없이 돌리면 도구 권한 요청이 자동 거부("…permission that headless mode cannot prompt for … Add an allow-rule
  under permissions.allow in settings.json (e.g. command(<target>))"). 웹 조사 과목이 모두 실패(12/9).
- 길: agy `--settings`(그 세션에만, 저장 안 됨 — agy --help)로 `{"permissions":{"allow":[…]}}`를 준다. 영구 설정 파일은 고치지 않는다
  (다른 실행에 셸 허용이 새지 않게 — 주문의 '설정 파일에 넣기'보다 좁은 길).
- 거부 문구에서 도구 이름을 뽑아 웹 도구면 목록에 더하고 다시(최대 4번). 셸·명령·파일 쓰기 도구는 절대 넣지 않는다(SHELLISH).
  `--dangerously-skip-permissions`는 쓰지 않는다.
- 결과: core/ops/probe_agy_web.json(라운드마다 거부 도구·끝 줄), 통과면 core/agents/agy_web_allow.json {"ok":true,"allow":[…]}
  → run.py가 agy 제미나이 실행마다 --settings로 붙이고 공통 규칙에 '웹 검색은 써도 됨'을 더한다.
표준 라이브러리만. 키·토큰은 적지 않는다."""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
OUT = A[A.index('--out') + 1] if '--out' in A else os.path.join(ROOT, 'core', 'ops', 'probe_agy_web.json')
ALLOW = os.path.join(ROOT, 'core', 'agents', 'agy_web_allow.json')
MODEL = A[A.index('--model') + 1] if '--model' in A else 'gemini-4-neon-high'
# 처음부터 넣어 볼 후보(Antigravity 웹 도구로 알려진 이름) — 거부 문구에 나온 이름이 있으면 그것이 우선
SEED = ['search_web', 'read_url_content']
SHELLISH = re.compile(r'command|terminal|shell|bash|exec|run_|write|edit|replace|create|delete|remove|move|rename|mkdir|git|browser_(click|type|press)|mcp', re.I)
WEBISH = re.compile(r'web|search|url|fetch|http|browse|read_url', re.I)
Q = ('웹 검색 도구로 찾아서 답해: 미국 노동통계국(BLS)이 발표한 가장 최근 소비자물가지수(CPI) 보도자료의 발표 날짜와 주소(URL) 하나. '
     '셸·파일 도구는 쓰지 말 것. 한 줄로: 날짜 — 주소')


def now():
    return dt.datetime.now(KST)


def agy_cmd(args):
    exe = shutil.which('agy') or os.path.expanduser('~/.local/bin/agy')
    if shutil.which('dbus-run-session') and shutil.which('gnome-keyring-daemon'):
        return ['dbus-run-session', '--', 'sh', '-c',
                'printf "" | gnome-keyring-daemon --unlock --components=secrets >/dev/null 2>&1; exec "$@"', 'agy', exe, *args]
    return [exe, *args]


def scrub(t):
    return re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', t or '')


def ask(allow):
    args = ['-p', Q, '--output-format', 'json', '--print-timeout', '170s', '--model', MODEL, '--disable-slash-commands']
    if allow:
        args += ['--settings', json.dumps({'permissions': {'allow': allow}})]
    env = {k: v for k, v in os.environ.items() if not re.search(r'KEY|TOKEN|SECRET|PASS|CRED', k, re.I)}
    t0 = time.time()
    try:
        r = subprocess.run(agy_cmd(args), capture_output=True, text=True, timeout=200, cwd=tempfile.mkdtemp(), env=env, stdin=subprocess.DEVNULL)
        out = (r.stdout or '') + '\n' + (r.stderr or '')
        rc = r.returncode
    except subprocess.TimeoutExpired:
        out, rc = '', 'timeout'
    txt = out
    try:
        j = json.loads(r.stdout)
        if isinstance(j, dict):
            txt = str(j.get('result') or j.get('response') or j.get('text') or '') + '\n' + (r.stderr or '')
    except Exception:
        pass
    return rc, txt, round(time.time() - t0)


def denied_tools(txt):
    """거부 문구 근처의 도구 이름 꼴(소문자_밑줄, 괄호 앞)을 모은다."""
    names = set()
    for m in re.finditer(r'(?i)(?:tool|permission)[^.\n]{0,80}', txt):
        names.update(re.findall(r'\b([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b', m.group(0)))
    names.update(re.findall(r'\b([a-z][a-z0-9_]+)\(', txt))
    return sorted(n for n in names if n not in ('permissions_allow', 'settings_json', 'headless_mode'))


def main():
    res = {'at': now().isoformat(timespec='seconds'), 'model': MODEL, 'how': 'agy --settings(세션 한정) permissions.allow', 'rounds': []}
    if not (shutil.which('agy') or os.path.exists(os.path.expanduser('~/.local/bin/agy'))):
        res.update(ok=False, why='agy 없음')
    else:
        allow, ok = [], False
        for n in range(5):
            rc, txt, sec = ask(allow)
            low = txt.lower()
            den = 'auto-denied' in low or 'permission that headless' in low
            url = bool(re.search(r'https?://\S*bls\.gov', txt))
            found = denied_tools(txt) if den else []
            row = {'n': n + 1, 'allow': list(allow), 'rc': rc, 'sec': sec, 'denied': den, 'bls_url': url, 'denied_tools': found,
                   'tail': [scrub(l)[:240] for l in txt.strip().splitlines() if l.strip()][-4:]}
            res['rounds'].append(row)
            if not den and rc == 0 and url:
                ok = True
                break
            add = [t for t in found if WEBISH.search(t) and not SHELLISH.search(t) and t not in allow]
            bad = [t for t in found if SHELLISH.search(t)]
            if bad:
                row['refused'] = bad  # 셸·쓰기 도구는 허용하지 않음 — 지시문으로 막는 수밖에
            if not add:
                add = [t for t in SEED if t not in allow]
                if n >= 1 and not add:
                    add = [f'{t}(*)' for t in SEED if f'{t}(*)' not in allow]
            if not add:
                break
            allow += add
        res.update(ok=ok, allow=allow if ok else None,
                   why=None if ok else ('웹 도구를 허용해도 거부·주소 없음 — web_research는 GPT 주·클로드 API 보조 유지'))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'ok': bool(res.get('ok')), 'allow': res.get('allow') or [], 'at': res['at'], 'model': MODEL,
               'note': 'core/runner/agy_webperm.py가 씀 — ok면 run.py가 agy 실행마다 --settings로 붙임(세션 한정, 셸·쓰기 도구 없음). O-hq-agy웹권한'},
              open(ALLOW, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'rounds'}, ensure_ascii=False), '라운드', len(res.get('rounds', [])))
    return 0 if res.get('ok') else 3


if __name__ == '__main__':
    sys.exit(main())
