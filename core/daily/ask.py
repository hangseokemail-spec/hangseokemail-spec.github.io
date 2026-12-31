#!/usr/bin/env python3
"""Seoks Daily의 대조와 교열을 서버의 아스트라에게 묻는다. 물음과 답은 비공개 장부 daily/ask/에만 있다.
  python3 ask.py <장부 폴더> [todo]    물음 daily/ask/<이름>.md, 답 <이름>.답.md. 답이 있으면 다시 묻지 않는다.
실패는 두 번까지 다시 해 보고 <이름>.못함.txt에 까닭을 남긴다. todo는 할 일이 있으면 1, 없으면 0으로 끝난다(실행기 skip_if)."""
import glob, json, os, re, sys, tempfile

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def waiting(led):
    out = []
    for q in sorted(glob.glob(os.path.join(led, 'daily/ask/*.md'))):
        b = q[:-3]
        if b.endswith('.답') or os.path.exists(b + '.답.md'):
            continue
        no = b + '.못함.txt'
        if os.path.exists(no) and len(open(no, encoding='utf-8').read().splitlines()) >= 2:
            continue
        out.append(b)
    return out


def accounts(b):
    """아스트라2(계정 b)부터. 막히면 A가 잇는다. 만든 쪽이 심사하지 않게, 이름이 'A-'로 시작하는 물음은 A만 답한다."""
    sys.path.insert(0, os.path.join(HUB, 'core/tools'))
    import seoks_codex as S
    acc = S.accounts()
    return [x for x in acc if x[0] == 'a'] if os.path.basename(b).startswith('A-') else S.order(acc, S.load_state())


def ask(b, home=None, minutes=25):
    sys.path.insert(0, os.path.join(HUB, 'core/agents'))
    import cli_now
    known = open(os.path.join(HUB, 'core/models/peers_known.json'), encoding='utf-8').read()
    astra = max(re.findall(r'gpt-[\d.]+-astra\b', known), key=lambda s: [int(x) for x in re.findall(r'\d+', s)])
    rid = 'daily-' + re.sub(r'\W', '-', os.path.basename(b), flags=re.A)
    with tempfile.TemporaryDirectory() as d:
        cli_now.OUT, cli_now.CLI_DIR = os.path.join(d, 'out'), os.path.join(d, 'cli')
        if home:
            os.environ['CODEX_HOME'] = home
        else:
            os.environ.pop('CODEX_HOME', None)
        msg = cli_now.run({'id': rid, 'to': ['gpt'], 'rules': 'work', 'want': 'md', 'timeout_min': minutes, 'title': 'Seoks Daily',
                           'prompt': open(b + '.md', encoding='utf-8').read(), 'job': 'daily-ask', 'model': astra, 'chat_fallback': False}, ['gpt']).get('gpt')
        p = os.path.join(cli_now.OUT, rid + '.gpt.md')
        t = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        if not t.strip():
            e = os.path.join(cli_now.OUT, rid + '.gpt.err.json')
            why = json.load(open(e, encoding='utf-8')).get('error') if os.path.exists(e) else msg
            raise RuntimeError(str(why)[:200])
        return t


def main(led, todo=False):
    w = waiting(led)
    if todo:
        return 1 if w else 0
    for b in w:
        try:
            acc = accounts(b)
            for i, (name, home) in enumerate(acc):
                try:
                    t = f'<!-- 답한 계정: 아스트라 {name.upper()} -->\n' + ask(b, home)
                    break
                except Exception:  # 앞 계정이 막히면 다음 계정으로
                    if i + 1 == len(acc):
                        raise
        except Exception as e:  # 하나가 막혀도 다음 물음은 묻는다
            with open(b + '.못함.txt', 'a', encoding='utf-8') as f:
                f.write(re.sub(r'\s+', ' ', f'{type(e).__name__}: {e}') + '\n')
            print(os.path.basename(b), '못함')
            continue
        with open(b + '.답.md', 'w', encoding='utf-8') as f:
            f.write(t.strip() + '\n')
        print(os.path.basename(b), '답 받음')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
