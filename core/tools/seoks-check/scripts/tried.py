#!/usr/bin/env python3
"""'안 됨'으로 끝나는 보고를 되돌리는 검사. 시험한 길과 다음 길이 있어야 내보낸다 (2026-12-28, AI 0, 표준 라이브러리만).

석스님 12/28 23:27 "못한다.. 아니다 이런것을 해봐라.. 아~ 해봤더니 이런 방법이 있네요 … 왜 매번 이런 대화가 반복되는 거지??"
같은 말씀이 12/8, 12/19에도 규칙 글로 적혔지만 되풀이됐다. 그래서 글이 아니라 코드로 거른다.

  python3 core/tools/tried.py check "<보낼 글>"     걸리면 까닭을 찍고 끝 코드 1
  python3 core/tools/tried.py hook                 Claude Code 고리(표준 입력 JSON). PreToolUse와 Stop
  python3 core/tools/tried.py pack [zip]           계정 플러그인(core/tools/seoks-check)을 이 파일에 맞추고 zip으로 묶는다
  python3 core/tools/tried.py install              ~/.claude/settings.json에 고리를 건다(클라우드 환경 설정 스크립트가 부름)
  시험: python3 core/tools/test_tried.py

보는 것
  강: '할 수 없습니다', '불가능', '방법이 없', '미측정' → 그 둘레 글에 시험한 길과 다음 길이 둘 다 있고,
      대화 기록을 읽을 수 있으면 이 대화에서 실제로 찾아본 흔적(웹, 깃허브 검색)도 있어야 한다. 말만으로는 안 통한다.
  약: '확인하지 못했', '미확인', '찾지 못했' → 다음에 무엇을 할지가 있어야 한다.
솔직한 말을 막으려는 검사가 아니다. 모르는 것을 숨기거나 값을 지어내라는 뜻도, 약관이나 허용 창을 돌아가라는 뜻도 아니다.
잘못 걸려도 일이 서지 않게, 이어서 두 번 되돌린 뒤의 세 번째는 보낸다. 검사 자체가 고장 나도 보낸다.
"""
import json
import os
import re
import sys

HARD = re.compile(r'할 수(는|가|도)? ?없(습니다|어요|다|음|는 (일|상태|것))|수(는|가)? ?없습니다|불가능|방법(이|은) 없|길(이|은) 없|미측정|측정 ?불가|재현 ?불가'
                  r'|지원(하지|되지) 않|못 ?합니다|못 ?해요|(?<!면 )(?<!서는 )(?<!선 )안 ?(됩니다|돼요|된다|됨)(?!고)')
SOFT = re.compile(r'(확인|파악|측정)(하지|은|을|도)? ?못|미확인|찾지 ?못|알 수(는|가)? ?없|읽지 ?못|받지 ?못')
TRIED = re.compile(r'시험(했|해|한|하니)|시도(했|해|한)|해 ?봤|해 ?보니|찾아봤|찾아보니|찾아본|불러 ?봤|돌려 ?봤|물어봤|물었|확인했|읽어 ?봤|살펴봤|막혔|막힙니다|막았|거절|오류가')
NEXT = re.compile(r'대신|다음(으로|에는| 길| 순서|에 할)|이어서|이어 (찾|재|보|시험)|넘겼|넘깁|맡겼|맡깁|부탁했|바꿨|바꾸면|(으로|로) (받|채우|채웠|재|쟀|돌리|돌렸)'
                  r'|(까지|에|뒤|후) [^.\n]{0,24}(다시|확인하|시험하|재겠|받겠|알려)|다시 (시험|확인|재|받|불러|돌리)|재확인|재시험|(찾|시험하|확인하|재|만들|고치|채우|받)겠습니다|하면 됩니다|권합니다|권해')
SEARCH_TOOL = re.compile(r'WebSearch|WebFetch|SearchMcpRegistry|web_search|web_fetch|get_page_text')
SEARCH_CMD = re.compile(r'search/(code|repositories|issues)|\bcurl\b|\bcodex\b|\bagy\b|core/home/cli\.py|agents/tasks/req')
QUOTES = r'`[^`\n]*`|"[^"\n]*"|“[^”\n]*”|「[^」\n]*」|\'[^\'\n]{1,60}\'|‘[^’\n]*’'
LIMIT = 2
MISS = ['다음에 할 길', '시험한 길', '실제로 찾아본 흔적(웹이나 깃허브 검색)']


def clean(t):
    """인용과 코드는 뺀다. 남의 말을 옮긴 것은 보고가 아니다."""
    t = re.sub(r'```.*?```', ' ', t or '', flags=re.S)
    t = re.sub(r'^\s*>.*$', ' ', t, flags=re.M)
    t = re.sub(QUOTES, ' ', t)
    return re.sub(r'\]\([^)]*\)', ']', t)


def check(text, searched=None):
    """걸린 것 [(문장, 모자란 것들)]. searched: 찾아본 흔적이 있으면 True, 없으면 False, 기록을 못 읽으면 None."""
    ss = [s.strip() for s in re.split(r'(?<=[.?!])\s+|\n+', clean(text)) if s.strip()]
    out = []
    for i, s in enumerate(ss):
        hard, soft = HARD.search(s), SOFT.search(s)
        if (not hard and not soft) or s.endswith('?'):
            continue
        near = ' '.join(ss[max(0, i - 2):i + 3])
        miss = []
        if not NEXT.search(near):
            miss.append(MISS[0])
        if hard and not soft:
            if not TRIED.search(near):
                miss.append(MISS[1])
            if searched is False:
                miss.append(MISS[2])
        if miss:
            out.append((s[:90], miss))
    return out


def did_search(path):
    """대화 기록에서 찾아본 도구 호출이 있는지. 파일을 못 읽으면 None."""
    try:
        with open(path, encoding='utf-8', errors='ignore') as f:
            for ln in f:
                if '"tool_use"' not in ln:
                    continue
                try:
                    c = json.loads(ln).get('message', {}).get('content')
                except (ValueError, AttributeError):
                    continue
                for b in c if isinstance(c, list) else []:
                    if not isinstance(b, dict) or b.get('type') != 'tool_use':
                        continue
                    if SEARCH_TOOL.search(b.get('name', '')) or SEARCH_CMD.search(str((b.get('input') or {}).get('command', ''))):
                        return True
        return False
    except (OSError, TypeError):
        return None


MSG_HEAD = "석스님께 '안 된다'고 말하기 전에 방법부터 찾는다. 걸린 문장:"
MSG_ROW = '- {0} → 없는 것: {1}'
MSG_TAIL = ('웹과 깃허브에서 이미 푼 사람을 찾고, 서로 다른 길을 실제로 시험하고, 막히면 아스트라나 네온에게 방법을 물어라. '
            '그다음 해 본 결과로 말하고, 그래도 막혔으면 시험한 길, 막힌 까닭, 다음에 할 길과 시각을 적어라.\n'
            '모르는 것을 지우거나 값을 지어내지 마라. 약관, 보안, 허용 창은 돌아가지 말고 정당한 다른 길을 찾아라. '
            '보고가 아닌 문장이 잘못 걸렸으면 그대로 다시 보내라. 세 번째에는 나간다.')


def message(bad):
    return '\n'.join([MSG_HEAD] + [MSG_ROW.format(s, ', '.join(m)) for s, m in bad[:4]] + [MSG_TAIL])


def rules():
    """윈도우용 검사(seoks-check/scripts/tried.ps1)가 읽는 규칙. 이 파일이 원본이다."""
    return json.dumps({'hard': HARD.pattern, 'soft': SOFT.pattern, 'tried': TRIED.pattern, 'next': NEXT.pattern,
                       'search_tool': SEARCH_TOOL.pattern, 'search_cmd': SEARCH_CMD.pattern, 'quotes': QUOTES, 'limit': LIMIT,
                       'miss': MISS, 'head': MSG_HEAD, 'row': MSG_ROW, 'tail': MSG_TAIL}, ensure_ascii=False, indent=1) + '\n'


def pack(out=None):
    """플러그인 폴더의 사본 둘을 이 파일에 맞춘다. out을 주면 zip도 만든다."""
    import zipfile
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seoks-check')
    src = open(os.path.abspath(__file__), encoding='utf-8').read()
    for name, body in (('tried.py', src), ('rules.json', rules())):
        with open(os.path.join(d, 'scripts', name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(body)
    if out:
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for r, ds, fs in os.walk(d):
                ds[:] = [x for x in ds if x != '__pycache__']
                for n in sorted(fs):
                    q = os.path.join(r, n)
                    z.write(q, os.path.join('seoks-check', os.path.relpath(q, d)))
    return d


def hook(h, state_dir='/tmp'):
    """돌려줄 JSON 또는 None(보냄)."""
    ev, ti = h.get('hook_event_name'), h.get('tool_input') or {}
    if ev == 'Stop':
        # 프로젝트 스레드의 마지막 글은 석스님께 안 보인다. 보이는 것은 post_message뿐이라 거기서 본다.
        if h.get('stop_hook_active') or os.environ.get('CLAUDE_CODE_PROJECTS_SESSION'):
            return None
        text = h.get('last_assistant_message') or ''
    elif ev == 'PreToolUse':
        text = '\n'.join(str(ti.get(k) or '') for k in ('text', 'context', 'see_more'))
    else:
        return None
    sp = os.path.join(state_dir, 'tried-%s.json' % re.sub(r'\W', '', str(h.get('session_id') or 'x'))[:40])
    try:
        n = json.load(open(sp)).get('n', 0)
    except (OSError, ValueError, AttributeError):
        n = 0
    bad = check(text, did_search(h.get('transcript_path')))
    stop = bool(bad) and n < LIMIT
    with open(sp, 'w') as f:
        json.dump({'n': n + 1 if stop else 0}, f)
    if not stop:
        return None
    if ev == 'Stop':
        return {'decision': 'block', 'reason': message(bad)}
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny', 'permissionDecisionReason': message(bad)}}


def install(home=None):
    """있던 설정은 그대로 두고 고리만 더한다. 두 번 불러도 하나."""
    d = os.path.join(home or os.path.expanduser('~'), '.claude')
    os.makedirs(d, exist_ok=True)
    dst, p = os.path.join(d, 'tried.py'), os.path.join(d, 'settings.json')
    src = open(os.path.abspath(__file__), encoding='utf-8').read()
    with open(dst, 'w', encoding='utf-8') as f:
        f.write(src)
    s = {}
    if os.path.exists(p):
        s = json.load(open(p, encoding='utf-8'))   # 깨진 설정은 덮지 않고 여기서 멈춘다
    cmd = 'python3 "%s" hook' % dst
    for ev, m in (('PreToolUse', '^mcp__hearthbot__(post_message|edit_message|request_decision)$'), ('Stop', '')):
        lst = s.setdefault('hooks', {}).setdefault(ev, [])
        if not any(cmd in str(x.get('hooks')) for x in lst):
            lst.append({'matcher': m, 'hooks': [{'type': 'command', 'command': cmd, 'timeout': 10}]})
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    return p


def main(a):
    if a[:1] == ['check'] and len(a) > 1:
        bad = check(' '.join(a[1:]))
        print(message(bad) if bad else '통과')
        return 1 if bad else 0
    if a[:1] == ['pack']:
        print('맞춤:', pack(a[1] if len(a) > 1 else None))
        return 0
    if a[:1] == ['install']:
        print('고리 걸음:', install())
        return 0
    if a[:1] == ['hook']:
        if os.name == 'nt':   # 윈도우에서는 같은 규칙의 tried.ps1이 본다. 두 번 세지 않게 빠진다
            return 0
        try:
            r = hook(json.load(sys.stdin))
            if r:
                print(json.dumps(r, ensure_ascii=False))
        except Exception as e:  # noqa: BLE001 검사 고장이 보고를 막으면 안 된다
            print('tried.py 고장: %s' % e, file=sys.stderr)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
