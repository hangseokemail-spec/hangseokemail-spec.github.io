#!/usr/bin/env python3
"""이익의 튼튼함에서 값이 바뀐 회사만 아스트라에게 원문으로 다시 읽히고 서명한다(12/29). 로그인된 codex와 agy가 있어야 해서 집에서만 돈다.
서버 작업 firm-strength가 확인할 회사가 생긴 날 req를 한 장 둔다. 비공개 장부를 따로 받아 future/firm/quality_verify.py를 부르고 결과도 장부에만 올린다.
이 저장소에는 '끝'과 '멈춤' 말고 아무것도 남기지 않는다."""
import os, subprocess, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BOX = os.environ.get('FIRM_LEDGER') or os.path.join(os.path.expanduser('~'), 'seoks-hq', 'firm-ledger')
URL = os.environ.get('FIRM_LEDGER_URL') or 'https://github.com/hangseokemail-spec/seoks-ledger.git'
WHO = ['-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com']


def git(*a):
    return subprocess.run(['git', *WHO, *a], cwd=BOX if os.path.isdir(BOX) else None, capture_output=True).returncode


def upload():
    git('add', '-A', 'future/firm/strength')
    if git('diff', '--cached', '--quiet') == 0:
        return True
    git('commit', '-qm', '이익의 튼튼함: 바뀐 값을 원문으로 확인(집 컴퓨터)')
    for _ in range(5):
        if git('push', '-q', 'origin', 'HEAD:main') == 0:
            return True
        if git('pull', '-q', '--rebase', 'origin', 'main'):    # 그사이 서버가 같은 회사를 다시 셈했다. 새 값으로 다음에 다시 확인한다
            git('rebase', '--abort')
            return False
    return False


def main():
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        sys.exit('멈춤: 집 컴퓨터에서만 돈다')
    if not os.path.isdir(os.path.join(BOX, '.git')):
        os.makedirs(os.path.dirname(BOX), exist_ok=True)
        if git('-c', 'core.autocrlf=false', 'clone', '-q', '--filter=blob:none', '--sparse', URL, BOX):
            sys.exit('멈춤: 장부를 받지 못함')
        git('config', 'core.autocrlf', 'false')
        git('sparse-checkout', 'set', 'future/firm', 'filings', 'radar/v2')
    if git('fetch', '-q', 'origin', 'main') or git('reset', '-q', '--hard', 'origin/main'):    # 이 일만 쓰는 사본이라 늘 최신으로 맞춘다
        sys.exit('멈춤: 장부를 새로 받지 못함')
    with open(BOX + '.log', 'w', encoding='utf-8') as out:
        code = subprocess.run([sys.executable, 'future/firm/quality_verify.py', '--hub', HUB], cwd=BOX,
                              env=dict(os.environ, PYTHONUTF8='1'), stdout=out, stderr=out).returncode
    if not upload():
        sys.exit('멈춤: 장부에 올리지 못함')
    if code:
        sys.exit('멈춤: 까닭은 집 컴퓨터 seoks-hq/firm-ledger.log에')


if __name__ == '__main__':
    main()
    print('끝')
