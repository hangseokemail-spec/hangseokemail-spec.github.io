#!/usr/bin/env python3
"""Seoks Daily의 대조와 교열을 서버의 아스트라에게 묻는다. 물음과 답은 비공개 장부 daily/ask/에만 있다.
  python3 ask.py <장부 폴더> [todo]    물음 daily/ask/<이름>.md, 답 <이름>.답.md. 답이 있으면 다시 묻지 않는다.
실패는 두 번까지 다시 해 보고 <이름>.못함.txt에 까닭을 남긴다. todo는 할 일이 있으면 1, 없으면 0으로 끝난다(실행기 skip_if)."""
import glob, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settle

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


LATER = '한눈에'   # 급하지 않은 물음. 늘 맨 뒤에서 묻고, Seoks Daily를 만드는 20~23시와 05~07시에는 아예 안 묻는다(1/1)


LONG = '안티-'      # 하나에 20분까지 걸린다. 답은 회차 끝에 한꺼번에 올라가니, 짧은 물음이 있으면 다음 회차로 미뤄 그 답을 붙잡지 않는다(1/2)


def waiting(led, hour=None):
    out, hour = [], int(time.time() // 3600 + 9) % 24 if hour is None else hour
    for q in sorted(glob.glob(os.path.join(led, 'daily/ask/*.md'))):
        b = q[:-3]
        if b.endswith('.답') or os.path.exists(b + '.답.md') or LATER in os.path.basename(b) and (20 <= hour or 5 <= hour < 8):
            continue
        no = b + '.못함.txt'
        if os.path.exists(no) and len(open(no, encoding='utf-8').read().splitlines()) >= 2:
            continue
        out.append(b)
    # 돈으로 묻는 빠른 것, 날짜로 시작하는 Seoks Daily 호의 물음(0103-), 그 밖의 차례. 같은 무리에서는 먼저 올린 물음부터
    rank = lambda n: 3 if LATER in n else 2.5 if n.startswith(LONG) else 0 if n.startswith(('크레딧-', '네온-')) else 1 if re.match(r'\d{4}-', n) else 2
    return sorted(out, key=lambda b: (rank(os.path.basename(b)), asked(led, b)))


def asked(led, b):
    r = subprocess.run(['git', '-C', led, 'log', '-1', '--diff-filter=A', '--format=%ct', '--', os.path.relpath(b + '.md', led)], capture_output=True, text=True)
    return int(r.stdout.strip() or 9e9)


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


def first(b, ask=ask, flip=False):
    """둘째 계정부터, 안 되면 바로 첫째 계정으로(12/31 18:42 석스님 "아스트라2는 한달만 쓰는 계정이라 일단 갸부터 써야해")."""
    if os.path.basename(b).startswith('네온-'):        # 코드 검토. agy가 막힌 동안만(1/1 20:52 석스님 "네온, 아스트라 불러서 검증 받아가면서 짜")
        return '<!-- 답한 AI: 네온(구글 크레딧) -->\n' + neon(b)
    if os.path.basename(b).startswith('안티-'):        # 자료를 붙인 초고와 대조. 1/2 07:51 석스님 "언티그래비티 cli로 불러다 많이 시켜"
        who = '네온(안티그래비티)' if '안티-네온-' in b else '안티그래비티의 클로드 오퍼스'   # 네온 몫이 남으면 안티-네온-부터
        return '<!-- 답한 AI: ' + who + ' -->\n' + anti(b)
    if os.path.basename(b).startswith('크레딧-'):      # 이 길이 사는지 시험할 때
        return '<!-- 답한 계정: 아스트라(오픈AI 크레딧) -->\n' + credit(b)
    two = os.path.expanduser('~/.codex-b')
    # 만든 쪽이 심사하지 않게, 이름이 'A-'로 시작하는 물음은 첫째 계정만 답한다
    if os.path.isfile(os.path.join(two, 'auth.json')) and not flip and not os.path.basename(b).startswith('A-'):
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


def agy(p=os.path.join(HUB, 'core/ops/agy_usage.json'), now=None):
    """구독(agy)의 네온을 쓸 수 있나. 쓸 수 있으면 크레딧 길은 저절로 닫힌다. 재지 못했으면 막힌 것으로 본다(달 몫이 그 위에서 막음)."""
    import calendar
    try:
        with open(p, encoding='utf-8') as f:
            r = next(x for x in json.load(f)['rows'] if x['group'].startswith('Gemini') and x['window'].startswith('Weekly'))
        back = calendar.timegm(time.strptime(r['reset_utc'], '%Y-%m-%dT%H:%M:%SZ')) if r.get('reset_utc') else 9e12
        return r['left_pct'] > 3 or (now or time.time()) > back
    except (OSError, ValueError, KeyError, StopIteration, TypeError):
        return False


def neon(b):
    """구글이 달마다 주는 크레딧으로. 서버 통로의 review 앱이라 달 몫(apps.json)을 넘지 못한다. 검색은 켜지 않는다. 키는 통로에만 있다."""
    import urllib.error, urllib.request
    if agy():
        raise RuntimeError('agy의 네온 주간 연산이 돌아왔으니 agy로 물을 것')
    q = {'contents': [{'role': 'user', 'parts': [{'text': open(b + '.md', encoding='utf-8').read()}]}], 'generationConfig': {'maxOutputTokens': 30000, 'thinkingConfig': {'thinkingLevel': 'low'}}}      # 생각도 이 몫에서 빠진다. 1/1 첫 세 물음은 생각만 하다 끝나 돈만 나갔다
    if len(q['contents'][0]['parts'][0]['text']) > 120000:
        raise RuntimeError('물음이 너무 긺(12만 자까지)')
    u = os.environ.get('SEOKS_AI_GATE', 'http://127.0.0.1:8860') + '/google/v1beta/models/gemini-4-neon:generateContent'
    try:
        with urllib.request.urlopen(urllib.request.Request(u, json.dumps(q).encode(), {'content-type': 'application/json', 'x-seoks-app': 'review'}), timeout=320) as f:
            c = (json.loads(f.read()).get('candidates') or [{}])[0]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'통로 {e.code} {e.read(200).decode("utf-8", "replace")}')
    t = ''.join(p.get('text', '') for p in (c.get('content') or {}).get('parts') or [] if not p.get('thought'))
    if c.get('finishReason') != 'STOP' or not t.strip():      # 끊긴 검토를 통과로 읽지 않게
        raise RuntimeError(f'답이 덜 옴({c.get("finishReason")})')
    return t


def anti(b, run=None, minutes=20):
    """안티그래비티 구독의 클로드 몫으로, 이름이 안티-네온-이면 네온 몫으로. 웹과 명령은 막혀 있어 붙인 자료만 본다."""
    if run is None:
        sys.path.insert(0, os.path.join(HUB, 'core/agents/tasks'))
        import run
    web = '안티-네온-' in b and re.search('문장|판단', os.path.basename(b))   # 네온의 대조는 웹을 열어 본다(서버가 허락한 웹 도구만)
    q = open(b + '.md', encoding='utf-8').read() + ('\n\n(셸 명령, 파일 쓰기, 브라우저 조작은 쓰지 않는다. 막혀 있어 쓰는 순간 답이 사라진다. 웹 검색과 웹 주소 읽기만 쓰고, 그것도 안 되면 위에 붙은 자료와 아는 것으로 판정하되 원문을 못 연 것은 「못 봄」으로 적는다.)' if web else '\n\n(도구를 쓰지 말고 위에 붙은 자료만으로 마지막 답을 바로 낸다. 자료에 없는 사실과 숫자는 쓰지 않는다.)')
    if len(q.encode()) > 120000:
        raise RuntimeError('물음이 너무 긺(12만 바이트까지)')
    r = run.run_gemini_cli(q, 'md', minutes * 60, 'gemini-4-neon-high' if '안티-네온-' in b else 'claude-opus-5-5-high', clean_env=True)
    if not str(r.get('text') or '').strip():
        raise RuntimeError(r.get('error') or '빈 답')
    return r['text']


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


def settled(f, led):
    """세운 방향을 견주는 일(settle.py). 여기가 틀려도 그날의 물음은 그대로 묻는다."""
    try:
        return f(led)
    except Exception as e:
        print('견주기 못함:', re.sub(r'\s+', ' ', f'{type(e).__name__}: {e}')[:200], flush=True)
        return None


LAST_START = 12 * 60   # 이 뒤에는 새 물음을 시작하지 않고 받은 답부터 올린다. 남은 물음은 다음 회차가 바로 잇는다


def one(b, flip=False):
    try:
        t = first(b, flip=flip)
    except Exception as e:  # 하나가 막혀도 다음 물음은 묻는다
        with open(b + '.못함.txt', 'a', encoding='utf-8') as f:
            f.write(re.sub(r'\s+', ' ', f'{type(e).__name__}: {e}') + '\n')
        print(os.path.basename(b), '못함', flush=True)
        return
    with open(b + '.답.md', 'w', encoding='utf-8') as f:
        f.write(t.strip() + '\n')
    print(os.path.basename(b), '답 받음', flush=True)


def tight(base='/proc/pressure'):
    """서버가 눌려 있나. 메모리가 모자라면 codex 둘이 서로의 프로그램 파일을 밀어내 디스크를 끝없이 다시 읽는다(1/1 15:42 디스크 기다림 84%)."""
    def avg(kind, row):
        try:
            with open(f'{base}/{kind}') as f:
                return next(float(re.search(r'avg60=([\d.]+)', l)[1]) for l in f if l.startswith(row))
        except (OSError, StopIteration, TypeError):
            return 0
    return avg('memory', 'some') >= 10 or avg('io', 'full') >= 40


def main(led, todo=False, run=None, now=time.monotonic, nap=time.sleep, tight=tight):
    """계정마다 한 물음씩 둘을 나란히 묻는다(1/1: 차례로만 물어 짧은 물음이 긴 물음 뒤에서 한 시간 넘게 기다림).
    한 계정을 두 프로세스가 함께 쓰면 로그인 갱신이 부딪히므로 둘째 자리는 첫째 계정만 쓴다."""
    if todo:
        return 1 if waiting(led) or settled(settle.due, led) else 0
    settled(settle.take, led)      # 앞 회차가 답만 받고 끝났을 때
    settled(settle.ask, led)
    w = waiting(led)
    w = [b for b in w if not os.path.basename(b).startswith(LONG)] or w[:2]
    run = run or (lambda b, flip: subprocess.Popen([sys.executable, os.path.abspath(__file__), led, 'one', b] + (['flip'] if flip else [])))
    t0, seats = now(), {False: None, True: None}
    while True:
        for flip in seats:
            if seats[flip] and seats[flip].poll() is not None:
                seats[flip] = None
            # 둘째 자리는 서버가 한가할 때만. 혼자일 때는 눌려 있어도 묻는다
            if seats[flip] is None and w and now() - t0 < LAST_START and not (any(seats.values()) and tight()):
                # 'A-' 물음은 첫째 계정 자리에서만
                b = next((x for x in w if flip or not os.path.basename(x).startswith('A-')), None)
                if b:
                    w.remove(b)
                    tell(b)
                    seats[flip] = run(b, flip)
        if not any(seats.values()) and (not w or now() - t0 >= LAST_START):
            break
        nap(3)
    tell()
    settled(settle.take, led)
    if w:
        print('다음 회차로', len(w), '개')
    return 0


if __name__ == '__main__':
    if sys.argv[2:3] == ['one']:
        one(sys.argv[3], 'flip' in sys.argv[4:])
        sys.exit(0)
    sys.exit(main(sys.argv[1], 'todo' in sys.argv[2:]))
