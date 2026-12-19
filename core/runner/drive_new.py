#!/usr/bin/env python3
"""드라이브 폴더에 새 파일이 있나 — 줍기 작업의 skip_if 검사(석스님 12/19 "결과 줍기 빠르게", 토큰 0·rclone 목록 한 번).

  check <이름> --folder <폴더 id> [--include 'hk_*.json'] [--always 17:52,18:02] [--every 10]   # 0 = 새 것 없음(건너뜀) · 1 = 돌림
  done <이름>                                                                                    # 작업이 잘 끝난 뒤 — 본 것으로 적음
- --always: 이 시각표 칸(RUNNER_SLOT)이면 검사 없이 돌림(예전 고정 시각 안전망). --every N: 분이 N의 배수인 칸도 검사 없이 돌림.
- '새 것' = 목록(이름·크기·고친 시각)에 본 적 없는 줄이 생김. 파일이 옮겨져 사라진 것은 새 것이 아님.
- done이 안 불리면(작업 실패) 다음 칸에 다시 돌리되 같은 파일은 3번까지. rclone이 안 되면 건너뛰고, 다섯 번 이어지면 한 번 돌려 실패가 기록에 보이게.
상태는 서버 $RUNNER_ROOT/state/drive_new/<이름>.json 에만."""
import json, os, re, subprocess, sys

MAX_TRY = 3


def state_path(name):
    return os.path.join(os.environ.get('RUNNER_ROOT') or '/srv/seoks', 'state', 'drive_new', re.sub(r'[^\w.-]', '-', name) + '.json')


def load(name):
    try:
        return json.load(open(state_path(name), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save(name, s):
    p = state_path(name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)


def listing(folder, include):
    """[이름|크기|시각 …] 또는 None(못 봄)."""
    try:
        r = subprocess.run(['rclone', 'lsf', 'seoks-drive:', '--drive-root-folder-id', folder, '--files-only', '--max-depth', '1', '--format', 'pst', '--separator', '|',
                            *(['--include', include] if include else []), '--low-level-retries', '2', '--retries', '1', '--timeout', '20s'],
                           capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return [l for l in r.stdout.splitlines() if l.strip()] if r.returncode == 0 else None


def check(name, folder, include=None, always=(), every=0, slot='', lst=listing):
    """True면 돌림."""
    if slot and (slot in always or (every and int(slot[3:]) % every == 0)):
        return True
    s = load(name)
    now = lst(folder, include)
    if now is None:
        s['miss'] = s.get('miss', 0) + 1
        save(name, s)
        return s['miss'] % 5 == 0
    s['miss'] = 0
    seen = set(s.get('seen', []))
    if 'seen' not in s:      # 처음 — 이미 있던 것은 예전 시각표가 처리한 것
        s['seen'] = now
        save(name, s)
        return True
    new = sorted(set(now) - seen)
    if new and new == s.get('pend'):
        s['tries'] = s.get('tries', 0) + 1
    else:
        s['pend'], s['tries'] = new, 1
    if new and s['tries'] > MAX_TRY:
        s['seen'], s['pend'] = now, []
        new = []
    s['seen'] = [x for x in s['seen'] if x in now]     # 사라진 줄은 버림(길어지지 않게)
    save(name, s)
    return bool(new)


def done(name):
    s = load(name)
    s['seen'], s['pend'], s['tries'] = sorted(set(s.get('seen', [])) | set(s.get('pend', []))), [], 0
    save(name, s)


def main(a):
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[:1] == ['done'] and len(a) > 1:
        return done(a[1]) or 0
    if a[:1] == ['check'] and opt('--folder'):
        return 1 if check(a[1], opt('--folder'), opt('--include'), tuple((opt('--always') or '').split(',')), int(opt('--every', 0)), os.environ.get('RUNNER_SLOT', '')) else 0
    print(__doc__)
    return 2


def selftest():
    import tempfile
    os.environ['RUNNER_ROOT'] = tempfile.mkdtemp()
    L = ['a|1|t']
    c = lambda **k: check('x', 'F', lst=lambda *_: None if L is None else list(L), **k)
    assert c() is True and c() is False                           # 처음 한 번 돌고, 그대로면 건너뜀
    L.append('b|2|t'); assert c() and c(); done('x'); assert not c()          # 새 파일 → 끝날 때까지 돌고 done 뒤 건너뜀
    L.remove('a|1|t'); assert not c()                             # 옮겨져 사라진 것은 새 것이 아님
    L.append('c|3|t'); assert [c() for _ in range(5)] == [True, True, True, False, False]   # 같은 파일로 3번까지
    L[-1] = 'c|4|t2'; assert c(); done('x')                       # 고쳐 올린 파일은 다시
    assert c(always=('17:52',), slot='17:52') and not c(always=('17:52',), slot='17:55') and c(every=10, slot='17:50')
    L = None; assert [c() for _ in range(5)] == [False] * 4 + [True]
    print('drive_new selftest 통과')


if __name__ == '__main__':
    sys.exit(selftest() if sys.argv[1:2] == ['selftest'] else main(sys.argv[1:]))
