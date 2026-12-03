#!/usr/bin/env python3
"""명화 탐정(art) 자동 배포 — 서버 실행기 작업 art-deploy (O-hq-art자동배포, 2026-12-04 선생님 "자동 배포 통로 승인").

  idle : 할 일이 없으면 0(건너뜀) — root 도우미가 아직 없음 · art main 머리 커밋이 지난번과 같음 · 지난번 실패한 커밋 그대로
  run  : art main을 얕게 받아(캐시) VERSION이 서버보다 크면 `sudo -n /usr/local/sbin/seoks-art-deploy <받은 폴더>`
         → 결과를 core/signal/art/inbox/(서버 우편함 out/art/로 감)에 편지, 실패면 core/signal/hq/inbox/에도 한 장.
         저장소를 못 읽으면(토큰 범위) 하루 한 번만 hq 편지.
root 도우미·sudoers는 선생님이 한 번 `sudo bash /srv/seoks/hub/core/runner/art_deploy/install.sh`(core/runner/art_deploy/).
장부: <state>/art_deploy.json. 키·토큰은 쓰지 않는다(깃 인증은 실행기 git-cred).
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

URL = 'https://github.com/hangseokemail-spec/art'
HELPER = '/usr/local/sbin/seoks-art-deploy'
APP = '/opt/art/app'
KST = dt.timezone(dt.timedelta(hours=9))


def now():
    return dt.datetime.now(KST)


def load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return {}


def save(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + '.tmp'
    json.dump(d, open(t, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(t, p)


def head():
    try:
        r = subprocess.run(['git', 'ls-remote', URL, 'refs/heads/main'], capture_output=True, text=True, timeout=40)
    except Exception:
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return r.stdout.split()[0]


def vtuple(s):
    s = re.sub(r'[^0-9.]', '', s or '')
    try:
        return tuple(int(x) for x in s.split('.') if x != '')
    except ValueError:
        return ()


def server_version():
    try:
        return open(os.path.join(APP, 'VERSION')).read().strip()
    except Exception:
        pass
    try:
        m = re.search(r'class="version">v([0-9.]+)', open(os.path.join(APP, 'www/index.html'), encoding='utf-8').read())
        return m.group(1) if m else ''
    except Exception:
        return ''


def letter(hub, to, title, lines, urgent='다음 정기'):
    t = now()
    d = os.path.join(hub, 'core/signal', to, 'inbox')
    os.makedirs(d, exist_ok=True)
    slug = re.sub(r'[^0-9A-Za-z가-힣.]+', '-', title).strip('-')[:40]
    p = os.path.join(d, f'{t:%Y%m%d-%H%M}-서버-{slug}.md')
    body = [f'# {title}', '', '- 보낸 곳: 서버 art-deploy', f'- 받는 곳: {to}', f'- 급함: {urgent}',
            f'- 할 일: {lines[0]}', '- 읽을 파일: 허브 core/runner/art_deploy.py, core/runner/art_deploy/deploy.sh',
            '- 마감: 없음', '- 회신 받을 곳: core/signal/hq/inbox/', ''] + [f'- {x}' for x in lines[1:]]
    open(p, 'w', encoding='utf-8').write('\n'.join(body) + '\n')
    print('편지:', os.path.relpath(p, hub))


def fetch(src):
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    if os.path.isdir(os.path.join(src, '.git')):
        cmds = [['git', '-C', src, 'fetch', '-q', '--depth', '1', 'origin', 'main'],
                ['git', '-C', src, 'reset', '-q', '--hard', 'FETCH_HEAD'],
                ['git', '-C', src, 'clean', '-qfdx']]
    else:
        os.makedirs(os.path.dirname(src), exist_ok=True)
        cmds = [['git', 'clone', '-q', '--depth', '1', '--branch', 'main', URL, src]]
    for c in cmds:
        r = subprocess.run(c, env=env, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            print('git 실패:', ' '.join(c[:4]), (r.stderr or '')[-300:])
            return False
    return True


def cmd_idle(a):
    st = load(os.path.join(a.state, 'art_deploy.json'))
    if not os.access(HELPER, os.X_OK):
        print('root 도우미 없음 — install.sh 전이라 건너뜀')
        return 0
    h = head()
    if h is None:  # 못 읽음 — run이 하루 한 번만 알림
        return 0 if st.get('noread_day') == f'{now():%Y-%m-%d}' else 1
    if h in (st.get('sha'), st.get('failed_sha')):
        return 0
    return 1


def cmd_run(a):
    sp = os.path.join(a.state, 'art_deploy.json')
    st = load(sp)
    st['checked'] = now().isoformat(timespec='minutes')
    if not os.access(HELPER, os.X_OK):
        print('root 도우미 없음 — 할 일 없음'); save(sp, st); return 0
    h = head()
    if h is None:
        day = f'{now():%Y-%m-%d}'
        if st.get('noread_day') != day:
            st['noread_day'] = day
            letter(a.hub, 'hq', 'art 저장소 읽기 실패',
                   ['서버 토큰이 비공개 저장소 hangseokemail-spec/art 를 못 읽습니다 — 선생님께 토큰에 art(Contents 읽기) 추가 부탁(하루 한 번만 알림).',
                    '선생님 할 일: 깃허브 토큰 설정에서 저장소 art 추가 → 서버에서 sudo seoks-set-token'])
        save(sp, st); return 0
    if not fetch(a.src):
        save(sp, st); return 1
    new = open(os.path.join(a.src, 'VERSION')).read().strip() if os.path.exists(os.path.join(a.src, 'VERSION')) else ''
    cur = server_version()
    if not vtuple(new) or vtuple(new) <= vtuple(cur):
        print(f'설치 안 함 — 저장소 v{new}, 서버 v{cur}')
        st.update(sha=h, version=cur); save(sp, st); return 0
    print(f'설치 — 서버 v{cur} → 저장소 v{new} ({h[:7]})')
    try:
        r = subprocess.run(['sudo', '-n', HELPER, a.src], capture_output=True, text=True, timeout=600)
        out, rc = (r.stdout or '') + (r.stderr or ''), r.returncode
    except Exception as e:
        out, rc = f'RESULT fail helper-error {e}', 1
    print(out[-3000:])
    res = ([l for l in out.splitlines() if l.startswith('RESULT ')] or ['RESULT fail no-result'])[-1][7:]
    if rc == 0 and res.startswith(('ok', 'same')):
        st.update(sha=h, version=new, failed_sha=None, last=res, last_at=st['checked'])
        if res.startswith('ok'):
            letter(a.hub, 'art', f'자동 배포 v{new} 설치됨',
                   [f'서버에 v{new}을 올렸습니다(이전 v{cur}, 커밋 {h[:7]}). 따로 할 일 없음.',
                    f'결과: {res}', '기록(/opt/art/data)은 건드리지 않았고, 백업은 /opt/art/backup/ 최근 2개.'])
        save(sp, st); return 0
    st.update(failed_sha=h, last=res, last_at=st['checked'])
    msg = [f'v{new} 설치 실패 — 서버는 이전 판(v{cur})으로 되돌렸습니다. 같은 커밋은 다시 시도하지 않으니 고친 뒤 새로 올려 주세요.',
           f'결과: {res}', f'커밋 {h[:7]}', '로그: 서버 /srv/seoks/logs/art-deploy.log']
    letter(a.hub, 'art', f'자동 배포 v{new} 실패', msg)
    letter(a.hub, 'hq', f'art 자동 배포 v{new} 실패', msg)
    save(sp, st); return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['idle', 'run'])
    p.add_argument('--state', required=True)
    p.add_argument('--src', default='')
    p.add_argument('--hub', default='.')
    a = p.parse_args()
    return cmd_idle(a) if a.mode == 'idle' else cmd_run(a)


if __name__ == '__main__':
    sys.exit(main())
