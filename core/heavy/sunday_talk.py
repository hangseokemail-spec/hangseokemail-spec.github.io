#!/usr/bin/env python3
"""일요일 기자 모임을 집 컴퓨터에서 준비한다(12/29 석스님). 로그인된 codex, agy, claude가 있어야 해서 집에서만 돈다.
쓰기: python3 core/heavy/sunday_talk.py <probe|ready|learn> <회 날짜>
비공개 장부를 따로 받아 그 안의 newsroom/talk/weekly.py를 부른다. 이 저장소에는 '끝'과 '멈춤' 말고 아무것도 남기지 않는다."""
import os, re, subprocess, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BOX = os.path.join(os.path.expanduser('~'), 'seoks-hq', 'talk-ledger')
URL = 'https://github.com/hangseokemail-spec/seoks-ledger.git'


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw).returncode


def main():
    step, day = (sys.argv[1:] + ['', ''])[:2]
    if step not in ('probe', 'ready', 'learn') or not re.fullmatch(r'\d{4}-\d\d-\d\d', day):
        sys.exit('멈춤: 걸음이나 날짜가 틀림')
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        sys.exit('멈춤: 집 컴퓨터에서만 돈다')
    if not os.path.isdir(os.path.join(BOX, '.git')):
        os.makedirs(os.path.dirname(BOX), exist_ok=True)
        if run(['git', '-c', 'core.autocrlf=false', 'clone', '-q', '--filter=blob:none', '--sparse', URL, BOX]):
            sys.exit('멈춤: 장부를 받지 못함')
        run(['git', 'config', 'core.autocrlf', 'false'], cwd=BOX)
        run(['git', 'sparse-checkout', 'set', 'newsroom', 'digest/day'], cwd=BOX)
    # 지난번에 올리지 못한 걸음이 있으면 버리지 않고 이어 간다
    if run(['git', 'pull', '-q', '--rebase', '--autostash', 'origin', 'main'], cwd=BOX):
        sys.exit('멈춤: 장부를 새로 받지 못함')
    env = dict(os.environ, SEOKS_HUB=HUB, PYTHONUTF8='1')
    log = os.path.join(BOX, '..', f'talk-{day}-{step}.log')
    with open(log, 'w', encoding='utf-8') as out:
        code = subprocess.run([sys.executable, 'newsroom/talk/weekly.py', step, day], cwd=BOX, env=env, stdout=out, stderr=out).returncode
    sys.exit('멈춤: 까닭은 집 컴퓨터 seoks-hq 폴더의 기록에' if code else 0)


if __name__ == '__main__':
    main()
    print('끝')
