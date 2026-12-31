#!/usr/bin/env python3
"""그록 CLI(xAI 「Grok Build」, 구독 로그인) 설치 확인·로그인·시험 — 주문 O-hq-그록CLI(석스님 12/12 20:58·21:05).

  python3 core/runner/probe_grok.py --out core/ops/probe_grok.json [--require-installed]   # 설치·판·도움말·로그인 여부(로그인 시도 안 함)
  python3 core/runner/probe_grok.py --login --out core/ops/probe_grok.json                 # 기기 코드 로그인 → 주소·코드 텔레그램 → 되면 시험 셋

- 줄 codex 사용자(codex·agy와 같은 자리). 로그인 토큰은 그록이 ~/.grok/auth.json에 둔다 — 서버에만.
- 로그인: `grok login --device-auth`(grok 1.0.106 도움말: "device-code authentication for headless/remote environments").
  기기 코드·주소는 **텔레그램 직접 길로만** 보낸다. 저장소·로그·probe json에는 '찾음/보냄' 여부만(로그인 출력 원문은 남기지 않음).
  직접 길이 안 되면 notify-relay 길에는 코드 없는 고정 문구만.
- 첫 시도가 안 되면 07:40(SECOND_TRY)에 한 번 더. 각 시도는 '종료 코드 0 + auth.json + 짧은 답 확인'이 모두 돼야 성공.
- 시험 셋: 일감 파일 core/agents/tasks/req/20261213-grok-trial-*.json의 지시문을 그대로(일감 통로와 같은 입력). 성공만 out/<id>.grok.md,
  실패는 out/<id>.grok.err.json(tries 1 — 일감 통로가 한 번 더 해 볼 수 있게). 표는 core/agents/tasks/MODELS.md '그록 CLI 시험' 절.
- 마감: 작업 시작 + DEADLINE_MIN(기본 75분) — 남은 시간에 맞춰 시험 제한 시간을 줄이고, 못 한 시험은 '시간 없음'으로 적는다.
- 그록 자식 프로세스에는 꼭 필요한 환경 변수만 넘긴다(텔레그램·깃허브 비밀값이 새지 않게).
표준 라이브러리만."""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, threading, time

KST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
A = sys.argv[1:]
OUT = A[A.index('--out') + 1] if '--out' in A else os.path.join(ROOT, 'core', 'ops', 'probe_grok.json')
MODELS = os.path.join(ROOT, 'core', 'agents', 'tasks', 'MODELS.md')
TASK_REQ = os.path.join(ROOT, 'core', 'agents', 'tasks', 'req')
TASK_OUT = os.path.join(ROOT, 'core', 'agents', 'tasks', 'out')
AUTH = os.path.expanduser('~/.grok/auth.json')
SECOND_TRY = os.environ.get('GROK_SECOND_TRY', '07:40')
LOGIN_WAIT_S = int(os.environ.get('GROK_LOGIN_WAIT_S', str(14 * 60)))
T0 = time.monotonic()
DEADLINE = T0 + int(os.environ.get('GROK_DEADLINE_MIN', '75')) * 60
TOOLS = os.environ.get('GROK_TOOLS', 'web_search,web_fetch,x_search')
TRIALS = [('20261213-grok-trial-code', '㉮ 코드 검토'), ('20261213-grok-trial-x', '㉯ X 업계 반응'), ('20261213-grok-trial-ko', '㉰ 한국어 요약')]
ENV_KEEP = ('HOME', 'PATH', 'LANG', 'LC_ALL', 'USER', 'LOGNAME', 'SHELL', 'TZ', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME',
            'HTTPS_PROXY', 'HTTP_PROXY', 'NO_PROXY', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS')
CAP = 200_000  # 한 번에 모으는 출력 상한(바이트)


def now():
    return dt.datetime.now(KST)


def left():
    return DEADLINE - time.monotonic()


def child_env(**extra):
    e = {k: v for k, v in os.environ.items() if k in ENV_KEEP}
    e.update(extra)
    return e


def exe():
    for p in (shutil.which('grok'), os.path.expanduser('~/.grok/bin/grok'), os.path.expanduser('~/.local/bin/grok'),
              os.path.expanduser('~/.npm-global/bin/grok'), '/usr/local/bin/grok'):
        if p and os.path.exists(p):
            return p
    return None


def scrub(t):
    t = re.sub(r'[A-Za-z0-9_\-\.]{32,}', '[가림]', t or '')
    return re.sub(r'\b[A-Z0-9]{4,5}-?[A-Z0-9]{4,5}\b', '[코드]', t)


def run(args, t=90):
    """종료 코드·stdout·stderr를 나눠 돌려준다(출력 상한 CAP, 잘린 UTF-8은 대체)."""
    with tempfile.TemporaryDirectory() as wd:
        try:
            r = subprocess.run(args, capture_output=True, timeout=max(10, int(t)), cwd=wd, env=child_env(), stdin=subprocess.DEVNULL)
            return r.returncode, r.stdout[:CAP].decode('utf-8', 'replace'), r.stderr[:CAP].decode('utf-8', 'replace')
        except subprocess.TimeoutExpired as e:
            return 'timeout', (e.stdout or b'')[:CAP].decode('utf-8', 'replace'), ''
        except Exception as e:
            return 'err', '', type(e).__name__


def lines(o, n=60):
    return [scrub(l.rstrip()) for l in (o or '').splitlines() if l.strip() and 'token' not in l.lower()][:n]


def load():
    try:
        return json.load(open(OUT, encoding='utf-8'))
    except Exception:
        return {}


def save(res):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + '.tmp'
    json.dump(res, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)


def tg(text, name, secret=False):
    """텔레그램 한 줄. secret(기기 코드 포함)이면 직접 길이 안 될 때 relay 길에는 코드 없는 고정 문구만."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'notify'))
        import send as S
        r = S.send(text)
        if r and str(r).startswith('ok'):
            return 'ok'
        print('텔레그램 직접 실패(상태만):', 'fail')
    except Exception as e:
        print('텔레그램 직접 실패:', type(e).__name__)
    safe = ('그록 CLI 로그인 코드를 텔레그램으로 못 보냈어요 — 서버 로그인 대기 중. 전략실에 "그록 로그인 다시"라고 하시면 다시 시도합니다.'
            if secret else scrub(text))
    d = os.path.join(ROOT, 'core', 'notify', 'out')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, now().strftime('%Y%m%d-%H%M') + f'-{name}.md'), 'w', encoding='utf-8').write(safe + '\n')
    return 'relay'


def answer_ok(x):
    rc, o, _ = run([x, '-p', '한 단어로만 답해: 확인', '--tools', 'web_search', '--disallowed-tools', 'bash,run_terminal_cmd'], 150)
    return rc == 0 and '확인' in o, rc, lines(o, 4)


def probe(res):
    x = exe()
    res.update({'at': now().isoformat(timespec='seconds'), 'path': x, 'auth_file': os.path.exists(AUTH)})
    if not x:
        res.update({'ok': False, 'logged_in': False, 'why': '설치 안 됨'})
        return res
    rc, o, e = run([x, '--version'], 30); res['version'] = scrub((o + e).strip())[:80]
    rc, o, e = run([x, '--help'], 30); res['help'] = lines(o + e, 90)
    rc, o, e = run([x, 'login', '--help'], 30); res['login_help'] = lines(o + e, 40)
    res['device_auth_flag'] = '--device-auth' in ' '.join(res['login_help'] + res['help'])
    res['login_how'] = 'grok login --device-auth (원격 서버: 주소 열고 코드 입력)' if res['device_auth_flag'] else 'grok login (도움말에 --device-auth 없음)'
    if res['auth_file']:
        ok, rc, tail = answer_ok(x)
        res['p_rc'], res['p_tail'], res['logged_in'] = rc, tail, ok
    else:
        res['logged_in'] = False
    res['ok'] = bool(res.get('logged_in'))
    res['why'] = None if res['ok'] else ('로그인 필요(석스님 손 — 12/13 07:10 서버가 기기 코드를 텔레그램으로)' if not res['auth_file'] else '로그인 파일은 있으나 짧은 답 실패')
    return res


def login_once(x, res, n):
    """기기 코드 로그인 한 번 → (종료 코드 0 + auth.json + 짧은 답) 모두 되면 True. 로그인 출력 원문은 남기지 않는다."""
    import pty
    mfd, sfd = pty.openpty()  # 터미널이 아니면 코드를 안 찍는 CLI 대비
    args = [x, 'login', '--device-auth'] if res.get('device_auth_flag', True) else [x, 'login']
    p = subprocess.Popen(args, stdin=sfd, stdout=sfd, stderr=sfd, close_fds=True, cwd=tempfile.gettempdir(),
                         env=child_env(BROWSER='true', TERM='dumb', NO_COLOR='1'))
    os.close(sfd)
    buf, size = [], [0]

    def reader():
        while True:
            try:
                b = os.read(mfd, 4096)
            except OSError:
                break
            if not b:
                break
            if size[0] < 65536:
                buf.append(b.decode('utf-8', 'replace')); size[0] += len(b)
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
        att['tg'] = tg(f'종류: 승인\n열쇠: grok-login-{now():%m%d%H%M}\n무엇: 서버의 그록에 로그인하기(15분 안에)\n왜: 서버에 있는 그록의 로그인이 풀렸습니다.\n승인하면: 그록에게 맡긴 일이 바로 이어집니다.\n'
                       f'추천: 하시기. 시간이 지나면 이 코드는 쓸 수 없게 되고 새 코드를 다시 보냅니다.\n하는 곳: {url} 을 열고 ' + (f'코드 {code} 를 넣어 주세요.' if code else '승인을 눌러 주세요.'), 'grok-login', secret=True)
    try:
        p.wait(timeout=min(LOGIN_WAIT_S, max(30, left() - 300)) if url else 5)
    except subprocess.TimeoutExpired:
        p.kill(); p.wait(timeout=10); att['end'] = '기다림 넘음(코드 만료로 봄)'
    try:
        os.close(mfd)
    except OSError:
        pass
    th.join(timeout=3)
    att['rc'] = p.returncode
    att['auth_file'] = os.path.exists(AUTH)
    ok = False
    if p.returncode == 0 and att['auth_file']:
        ok, att['check_rc'], _ = answer_ok(x)
    att['ok'] = ok
    res.setdefault('login_attempts', []).append(att)
    return ok


def trial_req(rid):
    return json.load(open(os.path.join(TASK_REQ, rid + '.json'), encoding='utf-8'))


def grok_p(x, prompt, t, approve):
    args = [x, '-p', prompt, '--tools', TOOLS, '--disallowed-tools', 'bash,run_terminal_cmd'] + (['--always-approve'] if approve else [])
    t0 = time.time()
    rc, o, e = run(args, t)
    return {'rc': rc, 'sec': round(time.time() - t0), 'out': o.strip(), 'err': lines(e, 4)[-4:], 'approve': approve}


def x_urls(t):
    return sorted(set(re.findall(r'https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+', t or '')))


def run_trials(x, res):
    sys.path.insert(0, os.path.join(ROOT, 'core', 'agents', 'tasks'))
    try:
        import run as R  # 일감 통로와 같은 지시문 조립(full_prompt)
        build = R.full_prompt
    except Exception:
        build = lambda q: q['prompt']
    rows = []
    for rid, label in TRIALS:
        if left() < 180:
            rows.append({'id': rid, 'label': label, 'ok': False, 'sec': 0, 'rc': None, 'approve': False, 'why': '시간 없음(마감)'}); continue
        req = trial_req(rid)
        prompt = build(req)
        is_x = rid.endswith('-x')
        r = grok_p(x, prompt, min(600, left() - 150), False)
        why, first = None, None
        if is_x:
            n = len(x_urls(r['out']))
            low = (r['out'] + ' '.join(r['err'])).lower()
            if r['rc'] != 0 or n < 2:
                first = ('도구 권한 거부' if ('permission' in low or 'approv' in low) else f'게시물 주소 {n}개' if r['rc'] == 0 else f'rc {r["rc"]}')
                if left() > 200:
                    r = grok_p(x, prompt, min(600, left() - 150), True)  # 검색 도구만 남긴 채 --always-approve
                    n = len(x_urls(r['out']))
            r['x_urls'] = n
            why = None if (r['rc'] == 0 and n >= 2) else ((first + ' → ') if first else '') + (f'rc {r["rc"]}' if r['rc'] != 0 else f'게시물 주소 {n}개')
        elif r['rc'] != 0 or not r['out']:
            why = f'rc {r["rc"]}' + (' 빈 답' if not r['out'] else '')
        ok = why is None
        rows.append({'id': rid, 'label': label, 'ok': ok, 'sec': r['sec'], 'rc': r['rc'], 'approve': r['approve'], 'why': why,
                     'first_fail': first, 'chars': len(r['out']), 'x_urls': r.get('x_urls')})
        os.makedirs(TASK_OUT, exist_ok=True)
        if ok:
            tmp = os.path.join(TASK_OUT, f'{rid}.grok.md.tmp')
            open(tmp, 'w', encoding='utf-8').write(
                f'<!-- 일감 {rid} · grok · 모델 grok-cli · {now().isoformat(timespec="seconds")} · {r["sec"]}초'
                f'{" · --always-approve(검색 도구만)" if r["approve"] else ""} -->\n# {req.get("title") or rid}\n\n{scrub(r["out"])[:12000]}\n')
            os.replace(tmp, os.path.join(TASK_OUT, f'{rid}.grok.md'))
        else:
            json.dump({'id': rid, 'to': 'grok', 'error': f'grok 시험 실패: {why}', 'err_tail': r['err'], 'tries': 1,
                       'finished': now().isoformat(timespec='seconds')},
                      open(os.path.join(TASK_OUT, f'{rid}.grok.err.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    res['trials'] = rows
    return rows


def write_models(res):
    rows = res.get('trials') or []
    sec = ['## 그록 CLI 시험 (자동 — core/runner/probe_grok.py, O-hq-그록CLI)',
           f'- 때: {res.get("at")} · 판: {res.get("version") or "?"} · 로그인: {"됨" if res.get("logged_in") else "안 됨"}'
           + (f' · 까닭: {res.get("why")}' if not res.get('logged_in') else '') + f' · 도구: {TOOLS}(셸 뺌)',
           '| 시험 | 됨 | 초 | --always-approve | 실패 까닭 |', '|---|---|---|---|---|']
    sec += [f'| {r["label"]} | {"○" if r["ok"] else "×"} | {r["sec"]} | {"예" if r["approve"] else "아니오"} | '
            f'{r.get("why") or (("첫 시도: " + r["first_fail"]) if r.get("first_fail") else "")} |' for r in rows]
    if not rows:
        sec.append('| (로그인 전이라 시험 안 함) | | | | |')
    sec.append('- 결과 본문: core/agents/tasks/out/20261213-grok-trial-*.grok.md(성공만, 실패는 .grok.err.json) · 통로 줄: run.py `to: "grok"`(로그인 전엔 건너뜀)')
    block = '\n'.join(sec) + '\n'
    txt = open(MODELS, encoding='utf-8').read() if os.path.exists(MODELS) else ''
    m = re.search(r'## 그록 CLI 시험.*?(?=\n## |\Z)', txt, re.S)
    txt = (txt[:m.start()] + block + txt[m.end():]) if m else (txt.rstrip() + '\n\n' + block)
    open(MODELS, 'w', encoding='utf-8').write(txt)


def wait_until(hm):
    h, m = map(int, hm.split(':'))
    s = (now().replace(hour=h, minute=m, second=0, microsecond=0) - now()).total_seconds()
    if 0 < s < min(40 * 60, left() - 25 * 60):
        time.sleep(s)


def main():
    login = '--login' in A
    res = probe(load() if login else {})
    if login and res.get('path'):
        x = res['path']
        if not res.get('logged_in'):
            for n in (1, 2):
                if n == 2:
                    if left() < 25 * 60:
                        break
                    wait_until(SECOND_TRY)
                if login_once(x, res, n):
                    break
            res = probe(res)
            save(res)  # 로그인 결과를 시험 전에 먼저 게시(일감 통로가 바로 알 수 있게 — 실행기 커밋은 끝에 한 번)
        if res.get('logged_in') and '--no-trial' in A:   # 12/29 사용량만 재려는 로그인. 그록 한도를 시험에 쓰지 않는다
            tg('그록 로그인 됨. 이제 상황실이 그록의 남은 사용량을 스스로 잽니다', 'grok-result')
        elif res.get('logged_in'):
            rows = run_trials(x, res)
            okn = sum(r['ok'] for r in rows)
            bad = '; '.join(f'{r["label"]} {r["why"]}' for r in rows if not r['ok'])
            res['trial_summary'] = f'{okn}/3 됨' + (f' — {bad}' if bad else '')
            tg(f'그록 CLI 됨 — 시험 {res["trial_summary"]} (MODELS.md 그록 절)', 'grok-result')
        else:
            atts = res.get('login_attempts') or []
            last = atts[-1] if atts else {}
            why = ('코드 주소를 못 찾음' if not last.get('url_found') else f'{len(atts)}번 시도 모두 승인이 안 됨(코드 만료로 봄)') if atts else res.get('why')
            res['why'] = why
            tg(f'그록 CLI 안 됨 — {why}. 대안: 그록 앱 예약 작업 + 드라이브 일감 길 유지(ROLES.md). 다시 하려면 전략실에 "그록 로그인 다시"', 'grok-result')
        if '--no-trial' not in A:
            write_models(res)
    elif login:
        tg('그록 CLI 안 됨 — 서버에 설치가 안 됨(probe_grok.json). 대안: 그록 앱 예약 작업 + 드라이브 일감 길 유지', 'grok-result')
    res['at'] = now().isoformat(timespec='seconds')
    save(res)
    print(json.dumps({k: v for k, v in res.items() if k not in ('help', 'login_help')}, ensure_ascii=False)[:3000])
    if '--require-installed' in A and not res.get('path'):
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
