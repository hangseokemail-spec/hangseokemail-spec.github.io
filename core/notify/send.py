"""텔레그램 한 줄 보내기 중계(서버 작업 notify-relay, 2026-11-30 지휘 본부).
클라우드 예약은 서버에 들어갈 수 없으니 core/notify/out/<이름>.md 를 올리면, 서버가 seoks-notify(텔레그램 봇,
/usr/local/bin — 서버 봇 쪽에서 설치)로 그 글을 보낸다. 보낸 결과는 sent.json 에(성공·실패·없음). 키는 쓰지 않는다."""
import glob, json, os, shutil, subprocess, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
SENT = os.path.join(HERE, 'sent.json')


def send(text):
    exe = shutil.which('seoks-notify') or ('/usr/local/bin/seoks-notify' if os.path.exists('/usr/local/bin/seoks-notify') else None)
    if not exe:
        return 'seoks-notify 없음'
    r = subprocess.run([exe, text], capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return 'ok'
    r2 = subprocess.run([exe], input=text, capture_output=True, text=True, timeout=60)
    return 'ok' if r2.returncode == 0 else f'실패 rc={r.returncode}/{r2.returncode}'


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
        print(k, res)
    json.dump(sent, open(SENT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
