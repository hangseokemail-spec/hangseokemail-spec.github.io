#!/usr/bin/env python3
"""그록 CLI(xAI 「Grok Build」, 구독 로그인) 설치 확인·로그인·시험 — 주문 O-hq-그록CLI(석스님 12/12 20:58·21:05).

  python3 core/runner/probe_grok.py --out core/ops/probe_grok.json            # 설치·버전·도움말·로그인 여부만(로그인 시도 안 함)
  python3 core/runner/probe_grok.py --login --out core/ops/probe_grok.json    # 기기 코드 로그인 → 주소·코드 텔레그램 한 줄 → 되면 시험 셋

- 줄 codex 사용자(codex·agy와 같은 자리)에서 돈다. 로그인 토큰은 그록이 ~/.grok/auth.json에 둔다 — 서버에만, 저장소·로그에 안 씀.
- 로그인: `grok login --device-auth`(공식 문서의 원격·머리 없는 로그인). 코드는 보통 10~15분 안에 만료 —
  첫 시도가 안 되면 07:40(또는 첫 시도 끝난 뒤 바로)에 한 번 더. 기기 코드는 텔레그램으로만 보내고 저장소엔 '보냄'만 적는다.
- 시험 셋(각 1회): ㉮ 코드 검토 diff 하나 ㉯ X 업계 반응(게시물 주소 필수 — 머리 없는 실행에서 검색 도구가 되는지) ㉰ 한국어 요약.
  결과·초·실패 까닭을 core/agents/tasks/MODELS.md '그록 CLI 시험' 절과 out/<시험 id>.grok.md에. 끝나면 텔레그램 한 줄.
- 텔레그램: core/notify/send.py send_direct(비밀값 TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID — 작업 env_opt), 안 되면 core/notify/out/에 한 장(notify-relay).
표준 라이브러리만. 키·토큰·기기 코드는 파일에 쓰지 않는다."""
import datetime as dt, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(ROOT, 'core', 'ops', 'probe_grok.json')
MODELS = os.path.join(ROOT, 'core', 'agents', 'tasks', 'MODELS.md')
TASK_OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
AUTH = os.path.expanduser('~/.grok/auth.json')
SECOND_TRY = os.environ.get('GROK_SECOND_TRY', '07:40')
LOGIN_WAIT_S = int(os.environ.get('GROK_LOGIN_WAIT_S', str(14 * 60)))
TOOLS = os.environ.get('GROK_TOOLS', 'web_search,web_fetch,x_search')
TRIALS = [('20261213-grok-trial-code', '㉮ 코드 검토'), ('20261213-grok-trial-x', '㉯ X 업계 반응'), ('20261213-grok-trial-ko', '㉰ 한국어 요약')]


def now():
    return dt.datetime.now(KST)


def exe():
    for p in (shutil.which('grok'), os.path.expanduser('~/.grok/bin/grok'), os.path.expanduser('~/.local/bin/grok'),
              os.path.expanduser('~/.npm-global/bin/grok'), '/usr/local/bin/grok'):
        if p and os.path.exists(p):
            return p
    return None


def scrub(t):
    """토큰처럼 보이는 긴 글자열·기기 코드 꼴을 가린다(저장소에 남는 글)."""
    t = re.sub(r'[A-Za-z0-9_\-\.]{32,}', '[가림]', t or '')
    t = re.sub(r'\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b', '[코드]', t)
    return t


def run(args, t=90, cwd=None, inp=''):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=t, cwd=cwd or tempfile.mkdtemp(), input=inp,
                           env={k: v for k, v in os.environ.items() if k not in ('XAI_API_KEY', 'GROK_API_KEY')})
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except subprocess.TimeoutExpired as e:
        o = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or '')
        return 'timeout', o
    except Exception as e:
        return 'err', f'{type(e).__name__}: {e}'


def lines(o, n=60):
    return [scrub(l.rstrip()) for l in (o or '').splitlines() if l.strip() and 'token' not in l.lower()][:n]


def load():
    try:
        return json.load(open(OUT, encoding='utf-8'))
    except Exception:
        return {}


def save(res):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def tg(text, name):
    """텔레그램 한 줄 — 직접(비밀값 있을 때), 안 되면 notify-relay 길(core/notify/out). 본문은 저장소에 남으면 안 되는 것(기기 코드)이 있을 수 있어
    relay 길에는 secret=True면 코드를 가린 글만 둔다."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'notify'))
        import send as S
        r = S.send(text)  # 비밀값 직접 → seoks-notify 차례
        if r and str(r).startswith('ok'):
            return 'ok'
        print('텔레그램 실패:', str(r)[:200])
    except Exception as e:
        print('텔레그램 실패:', type(e).__name__)
    # 공개 저장소로 가는 길이라 기기 코드·주소 꼬리(user_code=…)는 가린다
    safe = re.sub(r'\?[^\s]*', '', scrub(text))
    d = os.path.join(ROOT, 'core', 'notify', 'out')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, now().strftime('%Y%m%d-%H%M') + f'-{name}.md'), 'w', encoding='utf-8').write(safe + '\n')
    return 'relay(코드 가림)'


def probe(res):
    x = exe()
    res.update({'at': now().isoformat(timespec='seconds'), 'path': x, 'auth_file': os.path.exists(AUTH)})
    if not x:
        res.update({'ok': False, 'logged_in': False, 'why': '설치 안 됨'})
        return res
    rc, o = run([x, '--version'], 30); res['version'] = scrub(o.strip())[:80]
    rc, o = run([x, '--help'], 30); res['help'] = lines(o, 90)
    rc, o = run([x, 'login', '--help'], 30); res['login_help'] = lines(o, 40)
    res['device_auth_flag'] = '--device-auth' in ' '.join(res['login_help'] + res['help'])
    res['login_how'] = ('grok login --device-auth (공식 문서 — 원격 서버: 주소 열고 코드 입력)'
                        if res['device_auth_flag'] or not res['login_help'] else 'grok login (도움말에 --device-auth 없음 — 출력 주소 사용)')
    if res['auth_file']:
        rc, o = run([x, '-p', '한 단어로만 답해: 확인'], 150)
        res['p_rc'], res['p_tail'] = rc, lines(o, 8)[-8:]
        res['logged_in'] = rc == 0 and '확인' in o
    else:
        res['logged_in'] = False
    res['ok'] = bool(res.get('logged_in'))
    if not res['ok']:
        res['why'] = '로그인 필요(석스님 손 — 12/13 07:10 서버가 기기 코드를 텔레그램으로)' if not res['auth_file'] else '로그인 파일은 있으나 -p 답 실패'
    return res


def login_once(x, res, n):
    """기기 코드 로그인 한 번. 주소·코드를 찾으면 텔레그램, LOGIN_WAIT_S 동안 끝나기를 기다림. 성공이면 True."""
    import pty
    mfd, sfd = pty.openpty()  # 어떤 CLI는 터미널이 아니면 코드를 안 찍음 — 가짜 터미널로
    args = [x, 'login', '--device-auth'] if res.get('device_auth_flag', True) else [x, 'login']
    p = subprocess.Popen(args, stdin=sfd, stdout=sfd, stderr=sfd, cwd=tempfile.mkdtemp(), close_fds=True,
                         env=dict({k: v for k, v in os.environ.items() if k not in ('XAI_API_KEY',)}, BROWSER='true', TERM='dumb', NO_COLOR='1'))
    os.close(sfd)
    buf = []

    def reader():
        while True:
            try:
                b = os.read(mfd, 4096)
            except OSError:
                break
            if not b:
                break
            buf.append(b.decode('utf-8', 'replace'))
    th = threading.Thread(target=reader, daemon=True); th.start()
    url = code = None
    t0 = time.time()
    while time.time() - t0 < 90 and p.poll() is None:
        time.sleep(2)
        txt = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', ''.join(buf))
        us = re.findall(r'https?://[^\s\'"<>)\]]+', txt)
        cs = re.findall(r'\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b', txt) or re.findall(r'(?i)code[^A-Za-z0-9]{1,6}([A-Z0-9-]{6,12})', txt)
        if us:
            url = sorted(us, key=lambda u: ('device' not in u and 'activate' not in u and 'code' not in u, len(u)))[0]
        if cs:
            code = cs[0]
        if url and (code or 'user_code=' in url or time.time() - t0 > 20):
            break
    att = {'n': n, 'started': now().isoformat(timespec='seconds'), 'cmd': ' '.join(args[1:]), 'url_found': bool(url), 'code_found': bool(code)}
    if url:
        msg = f'그록 CLI 로그인({n}번째): {url} 열고' + (f' 코드 {code} 입력' if code else ' 승인') + ' — 15분 안에. 끝나면 서버가 시험 셋 돌리고 다시 알려 드려요.'
        att['tg'] = tg(msg, 'grok-login')
    else:
        att['tail'] = lines(re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', ''.join(buf)), 12)
    try:
        p.wait(timeout=LOGIN_WAIT_S if url else 5)
    except subprocess.TimeoutExpired:
        p.kill(); att['end'] = '기다림 넘음(코드 만료로 봄)'
    try:
        os.close(mfd)
    except OSError:
        pass
    att['rc'] = p.returncode
    att['tail_end'] = lines(re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', ''.join(buf)), 40)[-6:]
    att['auth_file'] = os.path.exists(AUTH)
    res.setdefault('login_attempts', []).append(att)
    return att['auth_file']


def grok_p(x, prompt, t=600, approve=False):
    # 도구 최소(12/12 B — grok 1.0.106 도움말): 검색 도구만 허용하고 셸은 뺀다. --always-approve는 이 목록 안에서만 승인.
    args = [x, '-p', prompt, '--tools', TOOLS, '--disallowed-tools', 'bash,run_terminal_cmd'] + (['--always-approve'] if approve else [])
    t0 = time.time()
    rc, o = run(args, t)
    return {'rc': rc, 'sec': round(time.time() - t0), 'text': scrub(o.strip()), 'approve': approve}


def trial_prompts():
    d = subprocess.run(['git', 'log', '-1', '-p', '--format=%h %s', '--', 'core/notify/send.py'], cwd=ROOT, capture_output=True, text=True).stdout[:7000]
    return {
        '20261213-grok-trial-code': ('아래 diff를 코드 검토해 줘. 버그·경계 조건·보안(비밀값 노출) 위주로 최대 5개, 각 항목은 "파일:줄 — 문제 — 고칠 방법" 한 줄. '
                                     '없으면 "문제 없음". 한국어로. 파일을 고치거나 명령을 실행하지 말 것.\n\n' + d, False),
        '20261213-grok-trial-x': ('지난 24시간 X(트위터)에서 HBM(고대역폭 메모리) 가격·공급 관련 업계 반응 3개를 찾아 줘. 각 항목: 계정(@이름)·한 줄 요약(한국어)·'
                                  '게시물 주소(https://x.com/…/status/…) 필수. 주소를 못 찾으면 그 항목은 쓰지 말고 "못 찾음"이라고 적어. '
                                  '파일을 고치거나 셸 명령을 실행하지 말 것. 매수·매도 권유 금지.', False),
        '20261213-grok-trial-ko': ('다음 영어 문단을 한국어 세 문장으로 요약해 줘(숫자는 그대로, 해설 없이):\n\n'
                                   'The Federal Reserve held its benchmark rate steady at its latest meeting, but officials signaled that two cuts remain '
                                   'likely next year as inflation cools toward the 2% target. Chair remarks emphasized that the labor market has softened '
                                   'gradually, with unemployment edging up to 4.4%, while consumer spending stayed resilient through the holiday season. '
                                   'Markets priced roughly a 60% chance of a cut by March.', False),
    }


def run_trials(x, res):
    ps = trial_prompts()
    rows = []
    for rid, label in TRIALS:
        prompt, appr = ps[rid]
        r = grok_p(x, prompt, 600, appr)
        why = None
        low = r['text'].lower()
        if rid.endswith('-x') and (r['rc'] != 0 or 'permission' in low or 'approv' in low or 'x.com/' not in low):
            why = '도구 권한 거부 또는 주소 없음' if ('permission' in low or 'approv' in low) else ('주소 없음' if r['rc'] == 0 else f'rc {r["rc"]}')
            r2 = grok_p(x, prompt, 600, True)  # 두 번째: --always-approve(검색 도구만 남긴 채, 빈 임시 폴더) — 검색 도구가 승인 문제인지 가름
            r2['first_fail'] = why
            r = r2
            why = None if (r['rc'] == 0 and 'x.com/' in r['text'].lower()) else (why + ' → --always-approve도 실패')
        elif r['rc'] != 0 or not r['text']:
            why = f'rc {r["rc"]}'
        ok = why is None
        rows.append({'id': rid, 'label': label, 'ok': ok, 'sec': r['sec'], 'rc': r['rc'], 'approve': r['approve'], 'why': why,
                     'first_fail': r.get('first_fail'), 'chars': len(r['text'])})
        os.makedirs(TASK_OUT, exist_ok=True)
        open(os.path.join(TASK_OUT, f'{rid}.grok.md'), 'w', encoding='utf-8').write(
            f'<!-- 일감 {rid} · grok · {now().isoformat(timespec="seconds")} · {r["sec"]}초 · rc {r["rc"]}'
            f'{" · --always-approve" if r["approve"] else ""} -->\n# 그록 CLI 시험 {label}\n\n{r["text"][:12000]}\n')
    res['trials'] = rows
    return rows


def write_models(res):
    rows = res.get('trials') or []
    sec = ['## 그록 CLI 시험 (자동 — core/runner/probe_grok.py, O-hq-그록CLI)',
           f'- 때: {res.get("at")} · 판: {res.get("version") or "?"} · 로그인: {"됨" if res.get("logged_in") else "안 됨"}'
           + (f' · 까닭: {res.get("why")}' if not res.get('logged_in') else ''),
           '| 시험 | 됨 | 초 | --always-approve | 실패 까닭 |', '|---|---|---|---|---|']
    sec += [f'| {r["label"]} | {"○" if r["ok"] else "×"} | {r["sec"]} | {"예" if r["approve"] else "아니오"} | {r.get("why") or (r.get("first_fail") and "첫 시도: " + r["first_fail"]) or ""} |' for r in rows]
    if not rows:
        sec.append('| (로그인 전이라 시험 안 함) | | | | |')
    sec.append('- 결과 본문: core/agents/tasks/out/20261213-grok-trial-*.grok.md · 통로 줄: run.py `to: "grok"`(로그인 전엔 건너뜀)')
    block = '\n'.join(sec) + '\n'
    txt = open(MODELS, encoding='utf-8').read() if os.path.exists(MODELS) else ''
    m = re.search(r'## 그록 CLI 시험.*?(?=\n## |\Z)', txt, re.S)
    txt = (txt[:m.start()] + block + txt[m.end():]) if m else (txt.rstrip() + '\n\n' + block)
    open(MODELS, 'w', encoding='utf-8').write(txt)


def wait_until(hm):
    h, m = map(int, hm.split(':'))
    t = now().replace(hour=h, minute=m, second=0, microsecond=0)
    s = (t - now()).total_seconds()
    if 0 < s < 40 * 60:
        time.sleep(s)


def main():
    res = probe(load() if '--login' in sys.argv else {})
    if '--login' in sys.argv and res.get('path'):
        x = res['path']
        if not res.get('logged_in'):
            for n in (1, 2):
                if n == 2:
                    wait_until(SECOND_TRY)
                if login_once(x, res, n):
                    break
            res = probe(res)
        if res.get('logged_in'):
            rows = run_trials(x, res)
            okn = sum(r['ok'] for r in rows)
            bad = '; '.join(f'{r["label"]} {r["why"]}' for r in rows if not r['ok'])
            res['trial_summary'] = f'{okn}/3 됨' + (f' — {bad}' if bad else '')
            tg(f'그록 CLI 됨 — 시험 {res["trial_summary"]} (MODELS.md 그록 절)', 'grok-result')
        else:
            last = (res.get('login_attempts') or [{}])[-1]
            why = '코드 주소를 못 찾음' if not last.get('url_found') else '두 번 다 승인이 안 됨(코드 만료)'
            res['why'] = why
            tg(f'그록 CLI 안 됨 — {why}. 대안: 그록 앱 예약 작업 + 드라이브 일감 길 유지(ROLES.md). 다시 하려면 전략실에 "그록 로그인 다시"', 'grok-result')
        write_models(res)
    elif '--login' in sys.argv:
        tg('그록 CLI 안 됨 — 서버에 설치가 안 됨(probe_grok.json). 대안: 그록 앱 예약 작업 + 드라이브 일감 길 유지', 'grok-result')
    res['at'] = now().isoformat(timespec='seconds')
    save(res)
    print(json.dumps({k: v for k, v in res.items() if k not in ('help', 'login_help')}, ensure_ascii=False)[:3000])


if __name__ == '__main__':
    main()
