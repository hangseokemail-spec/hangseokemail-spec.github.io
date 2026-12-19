#!/usr/bin/env python3
"""집 PC 일꾼 바깥 고리(2순위 PC용) — 설치하면 seoks-hq/launch.py 로 복사되고, 로그온 때 pythonw로 창 없이 돈다.
poll_s마다: 허브 사본을 원격 main과 똑같이 맞춤 → core/home/worker.py --once. 멈추기: seoks-hq/stop.txt 파일 두기(지우면 다시 돔)."""
import json, os, socket, subprocess, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.join(BASE, 'hub')
PY = sys.executable.replace('pythonw.exe', 'python.exe')
NOWIN = 0x08000000 if os.name == 'nt' else 0


def log(t):
    p = os.path.join(BASE, 'log.txt')
    if os.path.exists(p) and os.path.getsize(p) > 500_000:
        os.replace(p, p + '.old')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(time.strftime('%m-%d %H:%M:%S ') + t + '\n')


def run(a, t=300):
    r = subprocess.run(a, cwd=HUB, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=t, creationflags=NOWIN,
                       stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONUTF8='1', GIT_TERMINAL_PROMPT='0'))
    return r.returncode, (r.stdout + r.stderr).strip()[-300:]


def once():
    for a in (['git', 'fetch', '-q', 'origin', 'main'], ['git', 'reset', '-q', '--hard', 'origin/main']):
        rc, o = run(a)
        if rc:
            lock = os.path.join(HUB, '.git', 'index.lock')
            if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > 600:
                os.remove(lock)
            return log(f'{" ".join(a[:2])} 안 됨: {o}')
    rc, o = run([PY, os.path.join('core', 'home', 'worker.py'), '--once'], 3600)
    if rc:
        log(f'worker 끝 코드 {rc}: {o}')


def main():
    one = '--once' in sys.argv
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', 48731))          # 두 번 켜져도 하나만
    except OSError:
        return
    log('시작')
    while True:
        wait = 20
        try:
            if not os.path.exists(os.path.join(BASE, 'stop.txt')):
                once()
                wait = int(json.load(open(os.path.join(HUB, 'core', 'home', 'config.json'), encoding='utf-8')).get('poll_s', 20))
        except Exception as e:  # noqa: BLE001
            log(f'{type(e).__name__}: {e}')
            wait = 60
        if one:
            return
        time.sleep(max(10, wait))


if __name__ == '__main__':
    main()
