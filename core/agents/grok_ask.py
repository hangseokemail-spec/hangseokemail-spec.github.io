#!/usr/bin/env python3
"""그록에게 묻고 답 받기(12/29 23:00 석스님 "텔레그램 통해서 그록도 직접 연락되는거야?").

  석스님이 텔레그램에 "그록한테 물어봐 …"라고 쓰시면 union_listen이 비공개 장부 command/grok/ask/에 물음을 두고,
  서버 작업 grok-ask가 그록 공식 CLI(석스님 구독 로그인)에 한 번 물어 답을 command/union/room_out/에 쓴다.
  union-room-out이 그 글을 물음이 온 방으로 보낸다. 다른 AI도 같은 폴더에 물음을 두면 답을 받는다(out: ledger).

  python3 core/agents/grok_ask.py idle --ledger <장부>        물음이 없으면 0(실행기 skip_if)
  python3 core/agents/grok_ask.py run  --ledger <장부>        오래된 물음부터 한 회차에 셋까지
  python3 core/agents/grok_ask.py put  --ledger <장부> --id <이름> [--long] < 물음.txt    AI가 물음을 둠(답은 command/grok/out/<이름>.md)
    --long: 앞말 없이 물음 전문만 주고 답을 그대로 남긴다(12,000자까지, 10분, 못 하면 <이름>.err.md). 서버 작업 grok-long이 따로 돌아 석스님 물음을 막지 않는다.

그록에게 주는 것은 물음 글뿐이다. 빈 폴더에서 검색 도구만 열고 돌리며, 권한 검사를 끄지 않는다(dontAsk: 허락한 것 밖은 거절).
글을 명령줄에 싣지 않는다(파일로 줌). 답과 물음은 비공개 장부에만 남는다. 표준 라이브러리만."""
import datetime as dt, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
KST = dt.timezone(dt.timedelta(hours=9))
ASK, DONE, OUT, ROOM = 'command/grok/ask', 'command/grok/done', 'command/grok/out', 'command/union/room_out'
LONG, LONG_DONE = 'command/grok/long', 'command/grok/long_done'
TMO, PER_RUN, PER_DAY = 200, 3, 30
LONG_TMO, LONG_DAY = 600, 5
MARK = '=====답====='
G = r'그록\s*(?:봇)?'
HEAD = re.compile(rf'^\s*@?{G}\s*(?:한테|에게)\s*(?:좀\s*)?물어\s*봐(?!도|야|서|라고|달라)\s*(?:줘|주세요)?\s*[:：,.!~\-]*\s*(?P<q>.+)$', re.S)
CALL = re.compile(rf'^\s*(?:@{G}(?=[\s,:：])[\s,:：]*|{G}\s*아\s*[,!]?\s+|{G}\s*[:：,]\s*)(?P<q>.+)$', re.S)
MID = re.compile(rf'^\s*{G}\s*(?:한테|에게)\s+(?P<q>.+?)\s*(?:좀\s*)?물어\s*봐\s*(?:줘|주세요)?[\s.!~]*$', re.S)
TAIL = re.compile(rf'^(?P<q>.+?)[\s,.]*{G}\s*(?:한테|에게)\s*(?:좀\s*)?물어\s*봐\s*(?:줘|주세요)?[\s.!~]*$', re.S)


def now():
    return dt.datetime.now(KST)


def question(text):
    """그록에게 물으라는 글이면 물음만, 아니면 None(그때는 전과 같이 클로드가 받는다)."""
    for p in (HEAD, CALL, MID, TAIL):
        m = p.match(text or '')
        if m and len(re.sub(r'\W', '', m['q'])) >= 2:
            return m['q'].strip()
    return None


def exe():
    for p in (shutil.which('grok'), os.path.expanduser('~/.grok/bin/grok'), os.path.expanduser('~/.local/bin/grok')):
        if p and os.path.exists(p):
            return p


def ready():
    try:
        return bool(json.load(open(os.path.join(HUB, 'core', 'ops', 'probe_grok.json'), encoding='utf-8')).get('logged_in'))
    except (OSError, ValueError):
        return False


def put(ledger, name, q, room=None, box=ASK):
    d = os.path.join(ledger, box)
    os.makedirs(d, exist_ok=True)
    rel = f'{box}/{name}.json'
    if os.path.exists(os.path.join(ledger, rel)) or os.path.exists(os.path.join(ledger, DONE, name + '.json')):
        return None
    json.dump({'at': now().isoformat(timespec='seconds'), 'room': room, 'q': q}, open(os.path.join(ledger, rel), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return rel


def waiting(ledger, box=ASK):
    try:
        return sorted(f for f in os.listdir(os.path.join(ledger, box)) if f.endswith('.json'))
    except OSError:
        return []


def final(t):
    """그록은 찾는 동안의 혼잣말도 함께 찍는다. 표시 줄 뒤의 마지막 답만 쓴다."""
    return t.rsplit(MARK, 1)[-1].strip() or t.replace(MARK, '').strip()


def ask(q, tmo=TMO, long=False):
    """(답, 이유). 이유는 석스님이 바로 알아들으실 한 문장."""
    x = exe()
    if not x:
        return None, '서버에 그록 프로그램이 없어요.'
    keep = ('HOME', 'PATH', 'LANG', 'LC_ALL', 'USER', 'LOGNAME', 'SHELL', 'TZ', 'HTTPS_PROXY', 'HTTP_PROXY', 'NO_PROXY', 'SSL_CERT_FILE')
    prompt = (f'지금은 한국 시각 {now():%Y-%m-%d %H:%M}입니다. 아래 물음에 한국어 존댓말로 답하세요. 결론을 첫 문장에 쓰고 1,500자 안에서 끝내세요. '
              '최근 일이면 웹과 X를 찾아보고, 근거가 된 주소를 끝에 세 개까지 적으세요. 확인하지 못한 것은 못 했다고 쓰세요. '
              f'표와 별표 꾸밈은 쓰지 마세요. 찾는 동안의 진행 이야기는 쓰지 말고, 다 찾은 뒤 {MARK} 한 줄을 쓰고 그 아래에 답만 적으세요.\n\n물음:\n' + q)
    if long:
        prompt = q
    with tempfile.TemporaryDirectory() as wd, tempfile.TemporaryDirectory() as pd:
        pf = os.path.join(pd, 'q.txt')
        open(pf, 'w', encoding='utf-8').write(prompt)
        args = [x, '--prompt-file', pf, '--tools', 'web_search,web_fetch,x_search', '--disallowed-tools', 'bash,run_terminal_cmd',
                '--permission-mode', 'dontAsk', '--allow', 'WebSearch', '--allow', 'WebFetch', '--no-memory', '--no-subagents', '--no-plan', '--max-turns', '30' if long else '12']
        try:
            r = subprocess.run(args, cwd=wd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace',
                               timeout=tmo, env={k: v for k, v in os.environ.items() if k in keep})
        except subprocess.TimeoutExpired:
            return None, f'그록이 {tmo // 60}분 넘게 답하지 않았어요.'
        except OSError as e:
            return None, f'그록을 부르지 못했어요({type(e).__name__}).'
    t, e = (r.stdout or '').strip(), (r.stderr or '').lower()
    if r.returncode == 0 and t:
        return (t[:12000] if long else final(t)[:3400]), None
    if re.search(r'log ?in|unauthor|auth', e):
        return None, '그록 로그인이 풀렸어요.'
    if re.search(r'limit|quota|429|credit', e):
        return None, '그록 사용량이 다 찼어요.'
    return None, f'그록이 답을 내지 못했어요(끝 번호 {r.returncode}).'


def answer_text(room, q, t, why):
    head = re.sub(r'\s+', ' ', q)[:40]
    first = f'방: {room}\n' if room else ''
    if t:
        return f'{first}# 답 · 그록에게 물은 것: {head}\n{t}\n'
    return (f'{first}# 답 · 그록이 답하지 못했어요: {head}\n{why}\n'
            '같은 물음을 "그록"을 빼고 다시 써 주시면 클로드가 찾아서 답해요.\n')


def run(ledger, call=ask):
    today = now().strftime('%Y%m%d')
    os.makedirs(os.path.join(ledger, DONE), exist_ok=True)
    n = sum(1 for f in os.listdir(os.path.join(ledger, DONE)) if f.startswith(today))
    for f in waiting(ledger)[:PER_RUN]:
        src, name = os.path.join(ledger, ASK, f), f[:-5]
        try:
            d = json.load(open(src, encoding='utf-8'))
            q, room = d['q'], d.get('room')
        except (OSError, ValueError, KeyError, TypeError):
            d, q, room = {}, '', None
        if room is not None and not re.fullmatch(r'[a-z]{2,10}', str(room)):
            room = None
        t, why = (None, '물음 글을 읽지 못했어요.') if not q else (None, f'오늘 그록에게 물을 수 있는 {PER_DAY}번을 다 썼어요.') if n >= PER_DAY else call(q)
        n += 1
        rel = f'{ROOM}/{name}-grok.md' if room else f'{OUT}/{name}.md'
        os.makedirs(os.path.dirname(os.path.join(ledger, rel)), exist_ok=True)
        open(os.path.join(ledger, rel), 'w', encoding='utf-8').write(answer_text(room, q, t, why))
        d.update({'done': now().isoformat(timespec='seconds'), 'ok': bool(t), 'why': why, 'answer': rel})
        dst = os.path.join(ledger, DONE, f'{today}-{name}.json' if not name.startswith(today) else f)
        json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.remove(src)
        print(name, 'ok' if t else why)
    return 0


def run_long(ledger, call=ask):
    today = now().strftime('%Y%m%d')
    for d in (LONG_DONE, OUT):
        os.makedirs(os.path.join(ledger, d), exist_ok=True)
    n = sum(1 for f in os.listdir(os.path.join(ledger, LONG_DONE)) if f.startswith(today))
    for f in waiting(ledger, LONG)[:1]:           # 한 회차에 하나. 남은 것은 다음 회차가 집는다
        src, name = os.path.join(ledger, LONG, f), f[:-5]
        try:
            q = json.load(open(src, encoding='utf-8'))['q']
        except (OSError, ValueError, KeyError, TypeError):
            q = ''
        t, why = (None, '물음 글을 읽지 못했어요.') if not q else (None, f'긴 물음은 하루 {LONG_DAY}번까지예요.') if n >= LONG_DAY else call(q, LONG_TMO, True)
        good, bad = (os.path.join(ledger, OUT, name + x) for x in ('.md', '.err.md'))
        for p in (good, bad):                      # 같은 이름의 옛 답을 새 답으로 잘못 읽지 않게
            if os.path.exists(p):
                os.remove(p)
        open(good if t else bad, 'w', encoding='utf-8').write((t or why) + '\n')
        json.dump({'q': q, 'done': now().isoformat(timespec='seconds'), 'ok': bool(t), 'why': why}, open(os.path.join(ledger, LONG_DONE, f'{now():%Y%m%d-%H%M%S}-{name}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.remove(src)
        print(name, 'ok' if t else why)
    return 0


def main():
    a = sys.argv[1:]
    led = a[a.index('--ledger') + 1]
    if a[0] == 'idle':
        return 1 if waiting(led, LONG if '--long' in a else ASK) else 0
    if a[0] == 'put':
        name = a[a.index('--id') + 1]
        if not re.fullmatch(r'[0-9A-Za-z가-힣_-]{3,60}', name):
            sys.exit('이름은 글자, 숫자, -만')
        print(put(led, name, sys.stdin.read().strip(), box=LONG if '--long' in a else ASK) or '같은 이름이 이미 있음')
        return 0
    return run_long(led) if '--long' in a else run(led)


if __name__ == '__main__':
    sys.exit(main())
