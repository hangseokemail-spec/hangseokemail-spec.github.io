"""텔레그램 한 줄 보내기 중계(서버 작업 notify-relay, 2026-11-30 지휘 본부).
클라우드 예약은 서버에 들어갈 수 없으니 core/notify/out/<이름>.md 를 올리면, 서버가 seoks-notify(텔레그램 봇,
/usr/local/bin — 서버 봇 쪽에서 설치)로 그 글을 보낸다. 보낸 결과는 sent.json 에(성공·실패·없음). 키는 쓰지 않는다."""
import glob, json, os, sys, pwd, re, shutil, subprocess, urllib.parse, urllib.request, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
SENT = os.path.join(HERE, 'sent.json')
QUIET_FROM, QUIET_TO = 22, 5     # 밤 10시~새벽 5시(KST)는 급한 것만(12/1 석스님)
URGENT_MARK = re.compile(r'^[-#>\s]*급함\s*:\s*즉시')


def now_kst():
    return dt.datetime.now(KST)


def quiet(now):
    return now.hour >= QUIET_FROM or now.hour < QUIET_TO


def urgency(name, text):
    """(밤에도 보낼지, 표시 줄을 뺀 본문). 급함 = 첫 세 줄 안의 '급함: 즉시' 줄 또는 행동 알림(파일 이름에 '주문표')."""
    lines = text.split('\n')
    keep = [l for i, l in enumerate(lines) if not (i < 3 and URGENT_MARK.match(l))]
    return (len(keep) < len(lines) or '주문표' in name), '\n'.join(keep).strip()


def _mask(t):
    """오류 끝 줄만 남기되 키처럼 보이는 것(봇 토큰 꼴·긴 글자열)은 가린다."""
    t = re.sub(r'\d{6,}:[A-Za-z0-9_-]{20,}', '[가림]', t or '')
    t = re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', t)
    return ' / '.join(l.strip() for l in t.strip().splitlines()[-3:])[:300]


def send_direct(text):
    """12/7 고침: 봇 쪽 .env(/home/seoks-agent/…)는 봇이 다시 쓸 때마다 ACL이 사라져(12/2 ok → 12/7 PermissionError)
    실행기 비밀값 파일(/etc/seoks/secrets.env, seoks-fixperm이 늘 그룹 읽기로 되돌림)의 TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID로
    텔레그램 Bot API에 직접 보낸다. 둘 중 하나라도 없으면 None(→ seoks-notify 길). 값은 어디에도 찍지 않는다."""
    tok = (os.environ.get('TELEGRAM_BOT_TOKEN') or '').strip().strip('"\'')
    chats = [c.strip() for c in (os.environ.get('TELEGRAM_CHAT_ID') or '').strip().strip('"\'').split(',') if c.strip()]
    if not tok or not chats:
        return None
    errs = []
    for c in chats:
        body = urllib.parse.urlencode({'chat_id': c, 'text': text, 'disable_web_page_preview': 'true'}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://api.telegram.org/bot{tok}/sendMessage', data=body), timeout=30) as r:
                ok = json.loads(r.read().decode('utf-8', 'replace')).get('ok')
            if not ok:
                errs.append('응답 ok 아님')
        except Exception as e:  # noqa: BLE001
            errs.append(_mask(f'{type(e).__name__}: {e}'.replace(tok, '[가림]')))
    return 'ok (직접)' if not errs else '직접 실패 — ' + ' | '.join(errs)[:300]


def send(text):
    """12/7: 비밀값 파일 길(send_direct)을 먼저 해 보고, 없거나 실패하면 아래 seoks-notify 길.
    12/1: 실행기 안에서는 HOME이 실행기 폴더(/srv/seoks/home)라 봇 설정을 못 찾을 수 있어(17:12 시험 rc=1)
    인자 → 표준 입력 → 진짜 HOME으로 인자 → 진짜 HOME으로 표준 입력 차례로 해 본다. 실패하면 끝 줄(가림)을 남긴다."""
    d = send_direct(text)
    if d and d.startswith('ok'):
        return d
    exe = shutil.which('seoks-notify') or ('/usr/local/bin/seoks-notify' if os.path.exists('/usr/local/bin/seoks-notify') else None)
    if not exe:
        return (d + ' / ' if d else '') + 'seoks-notify 없음'
    try:
        real_home = pwd.getpwuid(os.getuid()).pw_dir
    except Exception:
        real_home = None
    envs = [None] + ([dict(os.environ, HOME=real_home)] if real_home and real_home != os.environ.get('HOME') else [])
    errs = []
    for k, env in enumerate(envs):
        for how in ('arg', 'stdin'):
            try:
                if how == 'arg':
                    r = subprocess.run([exe, text], capture_output=True, text=True, timeout=60, env=env)
                else:
                    r = subprocess.run([exe], input=text, capture_output=True, text=True, timeout=60, env=env)
            except Exception as e:
                errs.append(f'{how}{"+HOME" if k else ""}: {type(e).__name__}')
                continue
            if r.returncode == 0:
                return 'ok' + (f' ({how}{", 진짜 HOME" if k else ""})' if (how != 'arg' or k) else '')
            errs.append(f'{how}{"+HOME" if k else ""} rc={r.returncode}: {_mask(r.stderr or r.stdout)}')
    return '실패 — ' + ((d + ' | ') if d else '비밀값 TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID 없음 | ') + ' | '.join(errs)[:900]


def fallback_letter(name, res, text):
    """세 번 다 실패하면 hq 편지(급함: 즉시) 한 장 — 신호 수신기가 앱 알림 한 줄로 대신 전한다(12/7)."""
    root = os.path.abspath(os.path.join(HERE, '..', '..'))
    d = os.path.join(root, 'core', 'signal', 'hq', 'inbox')
    if not os.path.isdir(d):
        return
    now = dt.datetime.now(KST)
    open(os.path.join(d, f"{now:%Y%m%d-%H%M}-텔레그램실패-{os.path.splitext(name)[0][-20:]}.md"), 'w', encoding='utf-8').write(
        f"# 텔레그램 중계 실패 — 앱 알림으로 대신\n\n- 보낸 곳: 서버 notify-relay\n- 받는 곳: hq\n- 급함: 즉시\n"
        f"- 할 일: 아래 본문 첫 줄을 PushNotification 한 줄(200자 안)로 선생님께 보내고 끝. 텔레그램 길 고치기는 core/notify/README.md.\n"
        f"- 읽을 파일: core/notify/out/{name}, core/notify/sent.json\n- 마감: 없음\n- 회신 받을 곳: core/orders/replies/\n\n"
        f"텔레그램 결과: {str(res)[:300]}\n\n---\n{text[:1500]}\n")


def check():
    """보내지 않고 길만 본다(--check): seoks-notify 가 있고 실행되는지."""
    exe = shutil.which('seoks-notify') or ('/usr/local/bin/seoks-notify' if os.path.exists('/usr/local/bin/seoks-notify') else None)
    st = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'exe': exe,
          'executable': bool(exe and os.access(exe, os.X_OK)), 'user': os.environ.get('USER') or os.getuid()}
    json.dump(st, open(os.path.join(HERE, 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(st)


def main():
    import sys
    if '--check' in sys.argv:
        return check()
    sent = json.load(open(SENT, encoding='utf-8')) if os.path.exists(SENT) else {}
    held = []
    for p in sorted(glob.glob(os.path.join(HERE, 'out', '*.md'))):
        k = os.path.basename(p)
        if str(sent.get(k, {}).get('result') or '').startswith('ok'):   # 'ok (직접)'도 성공 — 같은 글을 세 번 보내던 것(12/22)
            continue
        if sent.get(k, {}).get('tries', 0) >= 3:
            continue
        urgent, text = urgency(k, open(p, encoding='utf-8').read().strip())
        if quiet(now_kst()) and not urgent:   # 05:00 뒤 회차(jobs.json cron)가 보낸다 — 시도 횟수에 안 넣음
            held.append(k)
            continue
        text = text[:3800]
        res = send(text)
        sent[k] = {'result': res, 'at': dt.datetime.now(KST).isoformat(timespec='seconds'),
                   'tries': sent.get(k, {}).get('tries', 0) + 1}
        print(k, res[:200])
        if not res.startswith('ok') and sent[k]['tries'] >= 3:
            fallback_letter(k, res, text)
    json.dump(sent, open(SENT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if held:
        print('밤이라 05:00 뒤로 미룸', len(held), held[:5])
    left = [k for k, v in sent.items() if k not in held and not str(v.get('result') or '').startswith('ok') and v.get('tries', 0) < 3]
    if left:   # 못 보낸 글이 남음 — 실행기가 실패로 보고 다시 돌게(12/22 포트 v2 검증 5)
        print('못 보낸 글', len(left), left[:5])
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
