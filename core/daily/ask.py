#!/usr/bin/env python3
"""Seoks Daily의 대조와 교열을 서버의 아스트라에게 묻는다. 물음과 답은 비공개 장부 daily/ask/에만 있다.
  python3 ask.py <장부 폴더> [todo]    물음 daily/ask/<이름>.md, 답 <이름>.답.md. 답이 있으면 다시 묻지 않는다.
실패는 두 번까지 다시 해 보고 <이름>.못함.txt에 까닭을 남긴다. todo는 할 일이 있으면 1, 없으면 0으로 끝난다(실행기 skip_if)."""
import glob, json, os, re, sys, tempfile, time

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


def ask(b, minutes=25):
    sys.path.insert(0, os.path.join(HUB, 'core/agents'))
    import cli_now
    known = open(os.path.join(HUB, 'core/models/peers_known.json'), encoding='utf-8').read()
    astra = max(re.findall(r'gpt-[\d.]+-astra\b', known), key=lambda s: [int(x) for x in re.findall(r'\d+', s)])
    rid = 'daily-' + re.sub(r'\W', '-', os.path.basename(b), flags=re.A)
    with tempfile.TemporaryDirectory() as d:
        cli_now.OUT, cli_now.CLI_DIR = os.path.join(d, 'out'), os.path.join(d, 'cli')
        msg = cli_now.run({'id': rid, 'to': ['gpt'], 'rules': 'work', 'want': 'md', 'timeout_min': minutes, 'title': 'Seoks Daily',
                           'prompt': open(b + '.md', encoding='utf-8').read(), 'job': 'daily-ask', 'model': astra, 'chat_fallback': False}, ['gpt']).get('gpt')
        p = os.path.join(cli_now.OUT, rid + '.gpt.md')
        t = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        if not t.strip():
            e = os.path.join(cli_now.OUT, rid + '.gpt.err.json')
            why = json.load(open(e, encoding='utf-8')).get('error') if os.path.exists(e) else msg
            raise RuntimeError(str(why)[:200])
        return t


def first(b, ask=ask):
    """둘째 계정부터, 안 되면 바로 첫째 계정으로(12/31 18:42 석스님 "아스트라2는 한달만 쓰는 계정이라 일단 갸부터 써야해")."""
    if os.path.basename(b).startswith('크레딧-'):      # 이 길이 사는지 시험할 때
        return '<!-- 답한 계정: 아스트라(오픈AI 크레딧) -->\n' + credit(b)
    two = os.path.expanduser('~/.codex-b')
    # 만든 쪽이 심사하지 않게, 이름이 'A-'로 시작하는 물음은 첫째 계정만 답한다
    if os.path.isfile(os.path.join(two, 'auth.json')) and not os.path.basename(b).startswith('A-'):
        old = os.environ.get('CODEX_HOME')
        os.environ['CODEX_HOME'] = two
        try:
            t = ask(b)
            print('둘째 계정으로 함')
            return '<!-- 답한 계정: 아스트라2 -->\n' + t
        except Exception as e:  # 한도, 로그인 풀림, 계정 끝남
            print('둘째 계정이 안 되어 첫째로:', re.sub(r'\s+', ' ', str(e))[:120])
        finally:
            os.environ.pop('CODEX_HOME') if old is None else os.environ.update(CODEX_HOME=old)
    try:
        return '<!-- 답한 계정: 아스트라 A -->\n' + ask(b)
    except Exception as e:  # 1/1 01:36 두 계정의 연산이 함께 바닥나 창간호 새벽 대조가 막힐 뻔함
        print('첫째 계정도 안 되어 오픈AI 크레딧으로:', re.sub(r'\s+', ' ', str(e))[:120])
        return '<!-- 답한 계정: 아스트라(오픈AI 크레딧) -->\n' + credit(b)


def credit(b):
    """구독 두 계정이 다 막혔을 때만. 서버 통로의 credit 앱이라 크레딧 안에서만 쓴다."""
    sys.path.insert(0, os.path.join(HUB, 'core/agents'))
    import ask_credit
    note = ('이번에는 웹을 찾을 수 없다. 아래 글에 붙은 자료만으로 대조하고, 거기서 확인되지 않는 사실과 숫자는 맞다고 하지 말고 문장마다 「확인 못 함」이라고 적어라. '
            '답 맨 끝에 「확인 못 함」 문장을 한데 모아 적어라. 없으면 없다고 적어라.\n\n')
    return '**웹 찾기 없이 한 대조입니다. 「확인 못 함」 문장은 사람이나 웹이 되는 AI가 다시 봐야 합니다.**\n\n' + ask_credit.ask('openai', note + open(b + '.md', encoding='utf-8').read())


NOW = '/srv/seoks/state/radar-data/workroom-beats/asking.json'


def tell(b=''):
    """상황실에 지금 답하는 물음의 이름을 알린다. 못 적어도 답하기는 그대로 한다."""
    try:
        if not b:
            os.remove(NOW)
            return
        with open(NOW + '.tmp', 'w', encoding='utf-8') as f:
            json.dump({'t': os.path.basename(b).replace('-', ' '), 'at': time.strftime('%Y-%m-%dT%H:%M:%S%z')[:-2] + ':' + time.strftime('%z')[-2:]}, f, ensure_ascii=False)
        os.chmod(NOW + '.tmp', 0o644)
        os.replace(NOW + '.tmp', NOW)
    except OSError:
        pass


def main(led, todo=False):
    w = waiting(led)
    if todo:
        return 1 if w else 0
    for b in w:
        tell(b)
        try:
            t = first(b)
        except Exception as e:  # 하나가 막혀도 다음 물음은 묻는다
            with open(b + '.못함.txt', 'a', encoding='utf-8') as f:
                f.write(re.sub(r'\s+', ' ', f'{type(e).__name__}: {e}') + '\n')
            print(os.path.basename(b), '못함')
            continue
        with open(b + '.답.md', 'w', encoding='utf-8') as f:
            f.write(t.strip() + '\n')
        print(os.path.basename(b), '답 받음')
    tell()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
