#!/usr/bin/env python3
"""노트북처럼 질문에만 답하는 컴퓨터에서 work.py를 늘 켜 둔다(12/31 석스님 "질문에 답하는 프로그램을 노트북에 설치해서 계속 켜 둬").

  python keep.py            창 없이 계속: 1분마다 일꾼이 떠 있나 보고, 10분마다 허브 사본을 새로 받는다
  python keep.py install    seoks-hq로 이 파일을 복사하고, 로그인할 때 저절로 켜지게 한 뒤 바로 켠다(윈도우)
  python keep.py remove     저절로 켜지는 것을 없앤다. 잠깐 멈추려면 seoks-hq/stop.txt를 둔다
집 컴퓨터는 core/home/worker.py가 같은 일을 하므로 쓰지 않는다. 서버 작업이나 다른 일감은 맡지 않는다.
"""
import os, shutil, socket, subprocess, sys, time

BASE = os.environ.get('SEOKS_HQ') or os.path.join(os.path.expanduser('~'), 'seoks-hq')
HUB, LOG, STOP = os.path.join(BASE, 'hub'), os.path.join(BASE, 'keep.log'), os.path.join(BASE, 'stop.txt')
WORK = os.path.join(HUB, 'core', 'desk', 'work.py')
KEEP_PORT, WORK_PORT = 18932, 18931      # 하나만 뜨게 하는 자리(밖에서 못 들어옴). 뒤의 것은 work.py의 PORT
HIDE = {'creationflags': 0x08000000} if os.name == 'nt' else {}


def log(t):
    big = os.path.exists(LOG) and os.path.getsize(LOG) > 200_000
    with open(LOG, 'w' if big else 'a', encoding='utf-8') as f:
        f.write(time.strftime('%m-%d %H:%M:%S ') + t + '\n')


def up(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', port)) == 0


def pull():
    for a in (['fetch', '-q', '--depth', '1', 'origin', 'main'], ['reset', '-q', '--hard', 'FETCH_HEAD']):
        r = subprocess.run(['git', *a], cwd=HUB, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT='0'), **HIDE)
        if r.returncode:
            lock = os.path.join(HUB, '.git', 'index.lock')
            if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > 600:      # 컴퓨터가 갑자기 꺼지며 남은 잠금
                os.remove(lock)
            return log(f'허브 {a[0]} 안 됨: {r.stderr.strip()[-200:]}')


def loop():
    s, at = socket.socket(), 0
    try:
        s.bind(('127.0.0.1', KEEP_PORT))
    except OSError:
        return
    log('켜짐')
    while True:
        try:
            if not os.path.exists(STOP):
                if time.time() - at > 600:
                    pull()
                    at = time.time()
                if not up(WORK_PORT):
                    subprocess.Popen([sys.executable, WORK, 'loop', '노트북'], cwd=BASE, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                     close_fds=True, env=dict(os.environ, PYTHONUTF8='1', SEOKS_HQ=BASE), **HIDE)
                    log('일꾼을 띄움')
        except Exception as e:  # noqa: BLE001
            log(f'{type(e).__name__} {e}'[:200])
        time.sleep(60)


def vbs():
    return os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'SeoksDesk.vbs')


def install():
    me, py = os.path.join(BASE, 'keep.py'), os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    if os.path.abspath(__file__) != os.path.abspath(me):
        shutil.copyfile(os.path.abspath(__file__), me)
    if not os.path.exists(py) or 'WindowsApps' in py:
        raise SystemExit('창 없이 도는 파이썬(pythonw.exe)을 못 찾음: ' + py)
    with open(vbs(), 'w', encoding='utf-16') as f:
        f.write(f'CreateObject("WScript.Shell").Run """{py}"" ""{me}""", 0, False\n')
    subprocess.run(['wscript.exe', vbs()], check=True)
    for _ in range(45):
        time.sleep(2)
        if up(WORK_PORT):
            return print('켜짐. 로그인할 때마다 저절로 켜짐:', vbs())
    raise SystemExit('90초 안에 일꾼이 안 뜸. 기록: ' + LOG)


if __name__ == '__main__':
    a = sys.argv[1:2]
    if a == ['install']:
        install()
    elif a == ['remove']:
        os.path.exists(vbs()) and os.remove(vbs())
        print('없앰. 지금 도는 것은 stop.txt를 두면 멈춤')
    else:
        loop()
