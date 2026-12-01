"""텔레그램 한 줄 보내기 중계(서버 작업 notify-relay, 2026-11-30 지휘 본부).
클라우드 예약은 서버에 들어갈 수 없으니 core/notify/out/<이름>.md 를 올리면, 서버가 seoks-notify(텔레그램 봇,
/usr/local/bin — 서버 봇 쪽에서 설치)로 그 글을 보낸다. 보낸 결과는 sent.json 에(성공·실패·없음). 키는 쓰지 않는다."""
import glob, json, os, pwd, re, shutil, subprocess, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
SENT = os.path.join(HERE, 'sent.json')


def _mask(t):
    """오류 끝 줄만 남기되 키처럼 보이는 것(봇 토큰 꼴·긴 글자열)은 가린다."""
    t = re.sub(r'\d{6,}:[A-Za-z0-9_-]{20,}', '[가림]', t or '')
    t = re.sub(r'[A-Za-z0-9_\-]{32,}', '[가림]', t)
    return ' / '.join(l.strip() for l in t.strip().splitlines()[-3:])[:300]


def send(text):
    """12/1: 실행기 안에서는 HOME이 실행기 폴더(/srv/seoks/home)라 봇 설정을 못 찾을 수 있어(17:12 시험 rc=1)
    인자 → 표준 입력 → 진짜 HOME으로 인자 → 진짜 HOME으로 표준 입력 차례로 해 본다. 실패하면 끝 줄(가림)을 남긴다."""
    exe = shutil.which('seoks-notify') or ('/usr/local/bin/seoks-notify' if os.path.exists('/usr/local/bin/seoks-notify') else None)
    if not exe:
        return 'seoks-notify 없음'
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
    return '실패 — ' + ' | '.join(errs)[:900]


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
    for p in sorted(glob.glob(os.path.join(HERE, 'out', '*.md'))):
        k = os.path.basename(p)
        if sent.get(k, {}).get('result') == 'ok':
            continue
        if sent.get(k, {}).get('tries', 0) >= 3:
            continue
        text = open(p, encoding='utf-8').read().strip()[:3800]
        res = send(text)
        sent[k] = {'result': res, 'at': dt.datetime.now(KST).isoformat(timespec='seconds'),
                   'tries': sent.get(k, {}).get('tries', 0) + 1}
        print(k, res[:200])
    json.dump(sent, open(SENT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
