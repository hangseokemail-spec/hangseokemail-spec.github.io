#!/usr/bin/env python3
"""둘째·셋째 GPT 계정을 서버 Codex CLI에 로그인(2026-12-17 석스님 "여러 계정의 gpt도 각각 cli 연결 … a 사용량 떨어지면 b가 이어서").

  python3 core/tools/codex_login.py --account b      # 기기 코드 로그인 → 텔레그램으로 주소·코드 → 확인
  python3 core/tools/codex_login.py --status         # 계정별 로그인 여부만 core/ops/codex_accounts.json에

- 계정 B는 CODEX_HOME=~/.codex-b(서버 실행기 사용자 집, 권한 700). 인증 파일은 그 폴더에만 두고 저장소에 쓰지 않는다.
  계정 A(~/.codex)는 지금처럼 news-data codex_auth.py가 맡는다 — 건드리지 않음.
- 로그인되면 seoks_codex.py가 알아서 A → B 순으로 이어 쓴다(A가 사용량 한도면 B가 같은 일을 바로 이어서).
- 기기 코드는 텔레그램 직접 길로만 보낸다(못 보내면 코드 없는 안내만 notify/out에). 로그인 출력 원문은 남기지 않는다.
표준 라이브러리만."""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'core', 'ops', 'codex_accounts.json')
KST = dt.timezone(dt.timedelta(hours=9))
WAIT_S = 15 * 60


def now():
    return dt.datetime.now(KST)


def home_of(acc):
    return os.path.expanduser('~/.codex') if acc == 'a' else os.path.expanduser(f'~/.codex-{acc}')


def env_for(acc, **extra):
    e = dict(os.environ)
    if acc != 'a':
        e['CODEX_HOME'] = home_of(acc)
    e.update(extra)
    return e


def logged_in(acc):
    if not os.path.isfile(os.path.join(home_of(acc), 'auth.json')):
        return False
    try:
        r = subprocess.run(['codex', 'login', 'status'], capture_output=True, text=True, timeout=30, env=env_for(acc))
        return r.returncode == 0 and 'not logged' not in (r.stdout + r.stderr).lower()
    except Exception:
        return False


def account_key(acc):
    """auth.json의 계정 번호(없으면 id_token 이메일)를 해시 앞 8자로만 — 두 계정이 같은 계정인지 가리는 데만 쓴다(원문은 남기지 않음)."""
    import base64, hashlib
    try:
        t = json.load(open(os.path.join(home_of(acc), 'auth.json'), encoding='utf-8')).get('tokens') or {}
        k = t.get('account_id')
        if not k and t.get('id_token'):
            pl = t['id_token'].split('.')[1]
            k = json.loads(base64.urlsafe_b64decode(pl + '=' * (-len(pl) % 4))).get('email')
        return hashlib.sha256(str(k).encode()).hexdigest()[:8] if k else None
    except Exception:
        return None


def status():
    import glob
    accs = ['a'] + sorted(os.path.basename(d)[-1] for d in glob.glob(os.path.expanduser('~/.codex-[b-z]')))
    res = {'checked': now().isoformat(timespec='minutes'), 'accounts': {a: {'logged_in': logged_in(a)} for a in accs},
           'note': '키·토큰 없음. 이어 쓰기 순서 A → B → … (core/tools/seoks_codex.py), 쉬는 시각은 서버 ~/.seoks_codex_state.json'}
    ka = account_key('a')
    for a_ in accs[1:]:
        kb = account_key(a_)
        res['accounts'][a_]['same_as_a'] = (kb == ka) if (ka and kb) else None
    try:
        st = json.load(open(os.path.expanduser('~/.seoks_codex_state.json'), encoding='utf-8'))
        for a, v in st.items():
            if a in res['accounts']:
                res['accounts'][a]['rest_until'] = v.get('until')
    except Exception:
        pass
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))
    return res


def tg(text, secret):
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'notify'))
        import send as S
        r = S.send(text)
        if r and str(r).startswith('ok'):
            return 'ok'
    except Exception as e:
        print('텔레그램 직접 실패:', type(e).__name__)
    safe = ('GPT 계정 로그인 코드를 텔레그램으로 못 보냈어요 — 전략실에 "GPT B 로그인 다시"라고 하시면 다시 시도합니다.' if secret else text)
    d = os.path.join(ROOT, 'core', 'notify', 'out')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, now().strftime('%Y%m%d-%H%M') + '-gpt-login.md'), 'w', encoding='utf-8').write(safe + '\n')
    return 'relay'


def login(acc):
    home = home_of(acc)
    os.makedirs(home, mode=0o700, exist_ok=True)
    os.chmod(home, 0o700)
    cfg = os.path.join(home, 'config.toml')
    if not os.path.exists(cfg):
        src = os.path.expanduser('~/.codex/config.toml')  # A와 같은 설정(모델·웹 검색 등)을 그대로, 인증 저장은 파일
        txt = open(src, encoding='utf-8').read() if os.path.exists(src) else ''
        if 'cli_auth_credentials_store' not in txt:
            txt = 'cli_auth_credentials_store = "file"\n' + txt
        open(cfg, 'w', encoding='utf-8').write(txt)
    if logged_in(acc):
        print(f'계정 {acc.upper()} 이미 로그인됨')
        return True
    import pty
    mfd, sfd = pty.openpty()
    p = subprocess.Popen(['codex', 'login', '--device-auth'], stdin=sfd, stdout=sfd, stderr=sfd, close_fds=True,
                         cwd=tempfile.gettempdir(), env=env_for(acc, BROWSER='true', TERM='dumb', NO_COLOR='1'))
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
            if sum(map(len, buf)) < 65536:
                buf.append(b.decode('utf-8', 'replace'))
    threading.Thread(target=reader, daemon=True).start()
    url = code = None
    t0 = time.time()
    while time.time() - t0 < 90 and p.poll() is None:
        time.sleep(2)
        txt = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', ''.join(buf))
        us = re.findall(r'https?://[^\s\'"<>)\]]+', txt)
        cs = re.findall(r'\b[A-Z0-9]{4,5}-[A-Z0-9]{4,5}\b', txt)
        if us:
            url = sorted(us, key=lambda u: ('device' not in u and 'code' not in u, len(u)))[0]
        if cs:
            code = cs[0]
        if url and code:
            break
    if not url:
        p.kill()
        tg(f'GPT 계정 {acc.upper()} 로그인 주소를 못 받았어요 — Codex CLI가 --device-auth를 지원하는지 확인 필요(막힘).', False)
        return False
    tg(f'종류: 승인\n열쇠: gpt-login-{acc}-{now():%m%d%H%M}\n무엇: GPT 계정 {acc.upper()}에 로그인하기(15분 안에)\n왜: 서버가 이 GPT 계정을 쓰려면 로그인이 한 번 필요합니다.\n승인하면: 한 계정의 사용량이 떨어져도 다른 계정이 이어서 합니다.\n'
       f'추천: 하시기. 시간이 지나면 이 코드는 쓸 수 없게 됩니다.\n하는 곳: 그 GPT 계정으로 로그인한 브라우저에서 {url} 을 열고 ' + (f'코드 {code} 를 넣어 주세요.' if code else '승인을 눌러 주세요.'), True)
    try:
        p.wait(timeout=WAIT_S)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(timeout=10)
    ok = logged_in(acc)
    tg(f'GPT 계정 {acc.upper()} 연결 ' + ('됨 — 이제 A가 한도면 B가 이어서 합니다.' if ok else '안 됨(코드 만료 또는 승인 안 됨) — 전략실에 "GPT B 로그인 다시"라고 하시면 다시 시도.'), False)
    return ok


if __name__ == '__main__':
    if '--account' in sys.argv:
        acc = sys.argv[sys.argv.index('--account') + 1].lower()
        if not re.fullmatch(r'[b-z]', acc):
            sys.exit('계정 이름은 b~z 한 글자')
        if not shutil.which('codex'):
            sys.exit('codex 명령 없음')
        login(acc)
    status()
