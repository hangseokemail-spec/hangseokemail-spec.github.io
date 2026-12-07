#!/usr/bin/env python3
"""석스 브리프 전환 — 12/8 08:22 서버 brief-switch (실행서 판정 11, 6절 되돌리기).

잠근 판(core/brief/locked/<판>.json)이 있고 `lock.py --verify`를 통과하면 갈래 wip/brief-switch
(가판대 금융 3장·옛 주소 넘김 MOVED·bridge-release 끔·지침 3절)를 main에 **한 커밋(squash)으로** 합쳐 올리고,
그 커밋 번호를 core/brief/switch.json에 적는다(실행기가 이 파일만 커밋). 되돌리기는 `git revert <그 번호>` 하나.
- 이미 전환했으면(switch.json에 commit) 아무것도 하지 않는다.
- 잠근 판이 없거나 검사에 떨어지면: 창간일(12/8)에는 끝 코드 1(실행기 retry가 5분마다 12:00까지 다시 — 석스님 결정 1:
  창간호는 늦어도 다 고친 뒤 공개, 옛 Bridge로 돌아가지 않음), 그 밖의 날은 전환하지 않고 0(R1).
- 합치다 부딪히면(같은 줄을 main도 고침) 합치지 않고 끝 코드 1 — 본부가 손으로.
코드가 판단 문장을 쓰지 않는다. 키 값은 출력하지 않는다.

    python3 core/brief/switch.py [--ed 2026-12-08] [--branch wip/brief-switch] [--dry]
"""
import argparse, datetime as dt, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
FIRST = '2026-12-08'
OUT = os.path.join(HUB, 'core', 'brief', 'switch.json')


def git(*a, check=True, timeout=600):
    r = subprocess.run(['git', *a], cwd=HUB, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {a[0]} 실패: {(r.stderr or r.stdout).strip()[-300:]}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ed')
    ap.add_argument('--branch', default='wip/brief-switch')
    ap.add_argument('--target', default='main')
    ap.add_argument('--dry', action='store_true', help='합쳐 보기만(올리지 않음)')
    a = ap.parse_args()
    ed = a.ed or dt.datetime.now(KST).date().isoformat()
    st = {}
    try:
        st = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        pass
    if st.get('commit'):
        print(f"이미 전환함({st.get('merged_at')}, {st['commit'][:10]}) — 할 일 없음")
        return 0
    v = subprocess.run([sys.executable, os.path.join(HERE, 'lock.py'), '--verify', '--ed', ed], cwd=HUB, capture_output=True, text=True)
    print(v.stdout.strip())
    if v.returncode != 0:
        if ed == FIRST:
            print('창간일 — 잠근 판이 설 때까지 전환을 기다림(실행기가 다시 부름). 옛 Bridge로 돌아가지 않음(석스님 결정 1)')
            return 1
        print('잠근 판 없음 — 전환하지 않음(R1: 옛 판이 평소대로)')
        return 0

    # 공통 조상을 찾을 만큼만 깊게 받는다(서버 저장소는 처음에 얕게 받음)
    since = (dt.date.fromisoformat(ed) - dt.timedelta(days=4)).isoformat()
    git('fetch', '-q', f'--shallow-since={since}', 'origin', a.target, a.branch, check=False, timeout=900)
    git('fetch', '-q', 'origin', a.target, a.branch, timeout=900)
    git('reset', '-q', '--hard', f'origin/{a.target}')
    tip = git('rev-parse', f'origin/{a.branch}').stdout.strip()
    r = git('merge', '--squash', '--no-commit', f'origin/{a.branch}', check=False)
    if r.returncode != 0:
        git('merge', '--abort', check=False)
        git('reset', '-q', '--hard', f'origin/{a.target}')
        print('합치다 부딪힘 — 전환하지 않음(본부가 손으로): ' + (r.stdout + r.stderr).strip()[-400:])
        return 1
    if git('diff', '--cached', '--quiet', check=False).returncode == 0:
        print('갈래에 새로 합칠 것이 없음 — 이미 들어가 있음')
        git('reset', '-q', '--hard', f'origin/{a.target}')
        json.dump({'edition': ed, 'merged_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'commit': None,
                   'branch': a.branch, 'branch_tip': tip, 'note': '합칠 것 없음'}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        return 0
    files = git('diff', '--cached', '--name-only').stdout.split()
    msg = (f'석스 브리프 전환 {ed}: {a.branch} 합침(가판대 금융 3장·옛 주소 넘김·bridge-release 끔) — 서버 brief-switch\n\n'
           f'갈래 끝 {tip[:12]}. 되돌리기: git revert <이 커밋>(RUNBOOK 6절 R2·R3). 파일 {len(files)}개.')
    git('commit', '-q', '-m', msg)
    if a.dry:
        print('합쳐 보기만(--dry): ' + ', '.join(files))
        git('reset', '-q', '--hard', f'origin/{a.target}')
        return 0
    sha = None
    for i in range(5):
        if git('push', '-q', 'origin', f'HEAD:{a.target}', check=False).returncode == 0:
            sha = git('rev-parse', 'HEAD').stdout.strip()
            break
        if git('pull', '-q', '--rebase', 'origin', a.target, check=False).returncode != 0:
            git('rebase', '--abort', check=False)
            git('reset', '-q', '--hard', f'origin/{a.target}')
            print('올리다 부딪힘 — 전환하지 않음(본부가 손으로)')
            return 1
        time.sleep(5 * (i + 1))
    if not sha:
        print('올리기 5번 실패 — 전환하지 않음')
        return 1
    json.dump({'edition': ed, 'merged_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'commit': sha,
               'branch': a.branch, 'branch_tip': tip, 'files': files,
               'revert': f'git revert --no-edit {sha}'}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'전환함 · {sha[:12]} · 파일 {len(files)}개 → core/brief/switch.json(실행기가 커밋)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
