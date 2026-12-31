#!/usr/bin/env python3
"""공시 물음을 서버에서 풀어 답을 옆에 남긴다. 어느 계정이든 비공개 장부에 글 한 장만 올리면 된다. AI를 쓰지 않는다.

  물음: 장부 filings/ask/<날짜-이름>.txt, 한 줄에 하나(열 줄까지). 예: 임원 COHR --건 40 / 위험 COHR / 주석 COHR --낱말 debt
  답:   같은 이름의 .답.md. 답이 있으면 다시 하지 않는다. 쓰는 말은 edgar_read.py 맨 위.
  python3 edgar_ask.py <장부> [todo]   todo는 할 일이 있으면 1, 없으면 0으로 끝난다(실행기 skip_if)
"""
import glob, os, shlex, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WANT = 'edgartools==6.8.0'


def waiting(led):
    return [q for q in sorted(glob.glob(os.path.join(led, 'filings/ask/*.txt'))) if not os.path.exists(q[:-4] + '.답.md')]


def python():
    """edgartools만 든 자리를 서버에 하나 두고 계속 쓴다. 판이 바뀌면 새로 깐다."""
    home = os.path.join(os.environ.get('RUNNER_ROOT') or os.path.expanduser('~'), 'venv-edgar')
    py, mark = os.path.join(home, 'bin/python'), os.path.join(home, WANT)
    if not os.path.exists(mark):
        subprocess.run([sys.executable, '-m', 'venv', '--clear', home], check=True)
        subprocess.run([py, '-m', 'pip', 'install', '-q', '--no-cache-dir', WANT], check=True, timeout=600)
        open(mark, 'w').close()
    return py


def answer(line, py):
    """물음 한 줄은 낱말로만 나눠 넘긴다. 셸을 거치지 않는다."""
    try:
        r = subprocess.run([py, os.path.join(HERE, 'edgar_read.py'), *shlex.split(line)], capture_output=True, text=True, timeout=240)
        out = r.stdout if r.returncode == 0 else r.stdout + '\n못 함: ' + '\n'.join(r.stderr.strip().splitlines()[-4:])
    except (subprocess.TimeoutExpired, ValueError) as e:
        out = f'못 함: {type(e).__name__}'
    ua = os.environ.get('SEC_UA', '').strip()
    return out.replace(ua, '(연락처)') if ua else out


def main(led, todo=False):
    qs = waiting(led)
    if todo:
        return 1 if qs else 0
    py = python() if qs else None
    for q in qs:
        lines = [x.strip() for x in open(q, encoding='utf-8') if x.strip() and not x.startswith('#')][:10]
        body = '\n\n'.join(f'# {x}\n{answer(x, py)}' for x in lines)
        with open(q[:-4] + '.답.md', 'w', encoding='utf-8') as f:
            f.write(body + '\n')
        print(os.path.basename(q), len(lines), '줄 답함')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
