#!/usr/bin/env python3
"""석스 브리프 전환 (서버 작업 brief-switch — 12/8 한정, 2026-12-07 C 서버. 계약 5절·RUNBOOK 판정 11·6절).

잠근 판 core/brief/locked/<판>.json이 있고 checks.ok가 참이면 갈래 wip/brief-switch를 main에 합쳐 올린다
(그 갈래 안: 가판대 금융 카드 3장·옛 주소 넘김·bridge-release 끔·지침 3절). 합친 커밋 번호는 core/brief/switch.json.
석스님 12/5 결정(창간호는 미루지 않음): 08:22 한 번이 아니라 08:22~10:00 사이 잠근 판이 생기는 즉시 합친다.
되돌리기: git revert -m 1 <switch.json의 commit> (카드·넘김·bridge-release 끔이 한 번에 되돌아감).

    python3 core/runner/brief_switch.py --skip   # 0 = 건너뜀(이미 합침·잠근 판 없음·창 밖) / 1 = 지금 할 일 있음  (작업표 skip_if)
    python3 core/runner/brief_switch.py          # 합침 → 올림 → switch.json
    --date 2026-12-08 · --branch wip/brief-switch · --dry(합치기만 보고 안 올림)
"""
import datetime as dt
import json
import os
import subprocess
import sys

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
A = sys.argv[1:]
NOW = dt.datetime.now(KST)
ED = A[A.index('--date') + 1] if '--date' in A else NOW.date().isoformat()
BR = A[A.index('--branch') + 1] if '--branch' in A else 'wip/brief-switch'
SW = os.path.join(HUB, 'core', 'brief', 'switch.json')
WINDOW = (dt.time(8, 20), dt.time(10, 30))  # 창간호 마감 10:00 잠금(brief-lock-deadline)까지 받음


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:  # noqa: BLE001
        return d


def git(*a, check=False):
    r = subprocess.run(['git', *a], cwd=HUB, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f'git {" ".join(a[:3])} 실패: {(r.stderr or r.stdout).strip()[-300:]}')
    return r


def ready():
    """(할 일 있나, 이유)."""
    sw = jload(SW, {}) or {}
    if sw.get('ed') == ED and sw.get('merged'):
        return False, f'이미 합침({sw.get("commit", "")[:9]})'
    lk = jload(os.path.join(HUB, 'core', 'brief', 'locked', f'{ED}.json'))
    if not lk:
        return False, '잠근 판 없음'
    if not (lk.get('checks') or {}).get('ok'):
        return False, '잠근 판 checks.ok 아님'
    if lk.get('sample') or lk.get('rehearsal'):
        return False, '시험 판은 전환 안 함'
    if '--date' not in A and not (WINDOW[0] <= NOW.time() <= WINDOW[1]):
        return False, f'창 밖({NOW:%H:%M}, 08:20~10:30)'
    return True, '잠근 판 있음'


def write_sw(merged, commit, reason):
    json.dump({'ed': ED, 'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'merged': merged, 'commit': commit, 'reason': reason,
               'branch': BR, 'revert': f'git revert -m 1 {commit}' if commit else None},
              open(SW, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def main():
    ok, why = ready()
    if '--skip' in A:
        print(f'전환 {"할 일 있음" if ok else "건너뜀"} — {why}')
        return 1 if ok else 0
    if not ok:
        print(f'전환 안 함 — {why}')
        return 0
    git('fetch', '-q', '--depth=400', 'origin', f'+refs/heads/{BR}:refs/remotes/origin/{BR}', check=True)
    for i in range(4):
        git('fetch', '-q', '--deepen=400', 'origin', 'main')
        git('reset', '-q', '--hard', 'origin/main', check=True)
        if git('merge-base', 'HEAD', f'origin/{BR}').returncode != 0:
            print('합칠 뿌리를 못 찾음 — 기록 전체 받기')
            git('fetch', '-q', '--unshallow', 'origin')
            git('fetch', '-q', 'origin', f'+refs/heads/{BR}:refs/remotes/origin/{BR}')
        env_msg = f'석스 브리프 전환 {ED} — {BR} 합침(서버 brief-switch: 가판대 금융 3장·옛 주소 넘김·bridge-release 끔)'
        m = git('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
                'merge', '--no-ff', '--no-edit', '-m', env_msg, f'origin/{BR}')
        if m.returncode != 0:
            git('merge', '--abort')
            print('부딪힘 — 전환 갈래 쪽을 이기게(-X theirs) 다시')
            m = git('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com',
                    'merge', '--no-ff', '--no-edit', '-X', 'theirs', '-m', env_msg, f'origin/{BR}')
            if m.returncode != 0:
                git('merge', '--abort')
                write_sw(False, None, '합치기 부딪힘: ' + (m.stdout + m.stderr).strip()[-300:])
                print('합치기 실패 — 다음 시도(재시도)에서 다시')
                return 1
        sha = git('rev-parse', 'HEAD', check=True).stdout.strip()
        try:
            json.load(open(os.path.join(HUB, 'projects.json'), encoding='utf-8'))
            json.load(open(os.path.join(HUB, 'core', 'runner', 'jobs.json'), encoding='utf-8'))
        except ValueError as e:
            git('reset', '-q', '--hard', 'origin/main')
            write_sw(False, None, f'합친 뒤 JSON이 깨짐({e}) — 안 올림')
            print('합친 뒤 projects.json·jobs.json이 깨짐 — 안 올림')
            return 1
        if '--dry' in A:
            print(f'--dry: 합치기 됨 {sha[:9]} — 안 올림')
            git('reset', '-q', '--hard', 'origin/main')
            return 0
        if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
            write_sw(True, sha, '잠근 판 확인 뒤 합침')
            print(f'전환 · {BR} → main {sha[:9]} · core/brief/switch.json')
            return 0
        print(f'올리기 부딪힘 {i + 1} — 최신 main 위에서 다시')
    write_sw(False, None, '올리기 4번 부딪힘')
    return 1


if __name__ == '__main__':
    sys.exit(main())
