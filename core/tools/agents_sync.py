#!/usr/bin/env python3
"""GPT·제미나이 CLI 공통 지침 깔기 (주문 O-hq-외부AI, 2026-12-01 선생님 "너는 웹상의 내 대리인").

서버 작업 agents-sync 가 매일 05:50, 그리고 허브 core/agents/** 가 바뀌면 부른다(토큰 0).
  python3 core/tools/agents_sync.py --mailbox "$RUNNER_ROOT/mailbox" [--ledger "$RUNNER_TMP/ledger"]
- ~/.codex/AGENTS.md  ← core/agents/AGENTS.md   (코덱스 CLI가 어디서 돌든 읽는 전역 지침)
- ~/.gemini/GEMINI.md ← core/agents/GEMINI.md   (제미나이 CLI 전역 지침)
- ~/seoks-wiki/선생님.md ← seoks-ledger wiki/선생님.md (있으면, 권한 600) — CLI가 선생님 편을 읽게
- ~/seoks-wiki/기준/ ← seoks-ledger wiki/기준/ 세 문서(있으면, 권한 600)
- 서버 우편함 in/gpt·in/gemini·out/gpt·out/gemini 폴더(2770) — mailbox-bridge가 옮긴다
"""
import argparse, os, shutil

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def put(src, dst, mode=0o644):
    if not os.path.exists(src):
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + '.tmp'
    shutil.copyfile(src, tmp)
    os.chmod(tmp, mode)
    os.replace(tmp, dst)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mailbox', default=os.environ.get('RUNNER_ROOT', '/srv/seoks') + '/mailbox')
    ap.add_argument('--ledger', default='')
    A = ap.parse_args()
    home = os.path.expanduser('~')
    done = []
    if put(os.path.join(HUB, 'core', 'agents', 'AGENTS.md'), os.path.join(home, '.codex', 'AGENTS.md')):
        done.append('codex')
    import glob  # 12/17 둘째·셋째 GPT 계정(~/.codex-b …, seoks_codex.py 이어 쓰기)도 같은 지침
    for d in sorted(glob.glob(os.path.join(home, '.codex-[b-z]'))):
        if put(os.path.join(HUB, 'core', 'agents', 'AGENTS.md'), os.path.join(d, 'AGENTS.md')):
            done.append('codex-' + d[-1])
    if put(os.path.join(HUB, 'core', 'agents', 'GEMINI.md'), os.path.join(home, '.gemini', 'GEMINI.md')):
        done.append('gemini')
    if A.ledger and put(os.path.join(A.ledger, 'wiki', '선생님.md'), os.path.join(home, 'seoks-wiki', '선생님.md'), 0o600):
        done.append('wiki')
    for name in ('판단기준', '목표와성공', '스스로검증') if A.ledger else ():  # 12/30 석스님 "추천대로": 세 문서를 모든 AI가 읽게
        if put(os.path.join(A.ledger, 'wiki', '기준', name + '.md'), os.path.join(home, 'seoks-wiki', '기준', name + '.md'), 0o600):
            done.append(name)
    for side in ('in', 'out'):
        for who in ('gpt', 'gemini'):
            d = os.path.join(A.mailbox, side, who)
            try:
                os.makedirs(d, exist_ok=True)
                os.chmod(d, 0o2770)
            except OSError as e:
                print(f'우편함 폴더 {d}: {e}')
    print('깔았음: ' + ', '.join(done))


if __name__ == '__main__':
    main()
