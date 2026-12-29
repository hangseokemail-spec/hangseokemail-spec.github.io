#!/usr/bin/env python3
"""집 PC(윈도우)에서 codex·agy 부르기 — 지시문은 늘 표준 입력 또는 작업 폴더 파일로(cmd.exe 따옴표·명령줄 32K 한도 피함).
안전: codex는 셸·앱·브라우저·확장 도구를 끄고(웹 검색만) 사용자 설정을 안 읽는다. agy는 빈 임시 폴더에서, 권한 요청은 머리 없는 실행이라 자동 거부."""
import datetime as dt, glob, os, re, shutil, tempfile

CODEX_SAFE = ['--skip-git-repo-check', '-s', 'read-only', '--ephemeral', '--ignore-user-config', '--ignore-rules',
              *[x for f in ('shell_tool', 'unified_exec', 'apps', 'plugins', 'hooks', 'computer_use', 'browser_use', 'browser_use_external',
                            'multi_agent', 'image_generation', 'view_image') for x in ('--disable', f)],
              '-c', 'tools.web_search=true']
AGY_READ = '작업 폴더의 prompt.md를 파일 읽기 도구로 끝까지 읽고 거기 적힌 일을 그대로 하라. 터미널 명령·파일 쓰기는 쓰지 않는다. 결과는 prompt.md가 정한 형식의 마지막 답으로만 낸다.'


def codex_exe():
    """npm 안 네이티브 codex.exe(codex.cmd·node를 거치지 않음). 없으면 None."""
    c = shutil.which('codex')
    if not c:
        return None
    if os.name != 'nt':
        return c
    if c.lower().endswith('.exe'):
        return c
    base = os.path.join(os.path.dirname(c), 'node_modules', '@openai')
    for pat in ('codex-win32-*/vendor/*/bin/codex.exe', 'codex/node_modules/@openai/codex-win32-*/vendor/*/bin/codex.exe',
                'codex-win32-*/vendor/*/codex/codex.exe', 'codex/vendor/*/codex/codex.exe'):
        g = sorted(glob.glob(os.path.join(base, *pat.split('/'))))
        if g:
            return g[0]
    g = sorted(glob.glob(os.path.join(base, '**', 'codex.exe'), recursive=True))
    return g[0] if g else None


def agy_exe():
    c = shutil.which('agy.exe') or shutil.which('agy')
    if c and os.name == 'nt' and not c.lower().endswith('.exe'):
        for e in (os.path.splitext(c)[0] + '.exe', *sorted(glob.glob(os.path.join(os.path.dirname(c), '**', 'agy.exe'), recursive=True))[:1]):
            if os.path.exists(e):
                return e
    return c


def claude_exe():
    c = shutil.which('claude.exe') or shutil.which('claude')
    if c and os.name == 'nt' and not c.lower().endswith('.exe'):
        g = sorted(glob.glob(os.path.join(os.path.dirname(c), 'node_modules', '@anthropic-ai', 'claude-code*', '**', 'claude.exe'), recursive=True))
        return g[0] if g else None      # claude.cmd는 cmd 따옴표 문제가 있어 쓰지 않는다
    return c


# 구독으로 글만 읽고 답한다. 도구, 설정, 확장, 대화 저장을 모두 끈다. 지시문은 표준 입력으로.
CLAUDE_SAFE = ['-p', '--tools', '', '--strict-mcp-config', '--setting-sources', '', '--disable-slash-commands', '--no-session-persistence', '--output-format', 'json']


def claude_env(env):
    """유료 API로 새지 않게 키와 다른 창구 설정을 뺀다. 남는 것은 그 컴퓨터에 로그인된 구독뿐이다."""
    return {k: v for k, v in env.items() if not k.upper().startswith(('ANTHROPIC_', 'CLAUDE_CODE_USE_', 'CLAUDECODE'))}


NEON_MIN = 5      # 5시간 칸이 이만큼(%)도 안 남았으면 부르지 않는다. 긴 일은 도중에 바닥나 '권한 거부'나 빈 답처럼 끝난다(12/28 22:46)
KST = dt.timezone(dt.timedelta(hours=9))


def neon_windows():
    """agy usage --json의 제미나이 칸 [{name, left_pct, reset}]. 모델을 부르지 않는다. 못 읽으면 []."""
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'runner'))
    try:
        import ai_usage
        return ai_usage.agy_json()['windows']
    except Exception:  # noqa: BLE001 — 재지 못한 것은 막힌 것이 아니다
        return []


def neon_blocked(windows, floor=NEON_MIN, now=None):
    """한도가 바닥난 칸이 있으면 까닭 한 줄, 아니면 None. 'quota'는 run.py가 채팅으로 넘길 때 보는 말이라 빼지 않는다."""
    now = now or dt.datetime.now(KST)
    for w in windows:
        end = dt.datetime.fromisoformat(w['reset']) if w.get('reset') else None
        if w['left_pct'] < (floor if w['name'] == '5시간' else 1) and not (end and end <= now):
            return f"agy quota: 네온 {w['name']} 한도 {w['left_pct']:g}% 남음" + (f", {end:%m/%d %H:%M}에 다시 참" if end else '')
    return None


def why(text, now=None):
    """agy가 남긴 글에서 막힌 까닭 한 줄. 모르면 빈 글."""
    low = (text or '').lower()
    if any(w in low for w in ('resource_exhausted', 'quota', '429')):
        m = re.search(r'resets in (?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+)s)?', low)
        d, h, mi, sec = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
        end = (now or dt.datetime.now(KST)) + dt.timedelta(days=d, hours=h, minutes=mi, seconds=sec)
        return 'agy quota: 네온 한도를 다 씀' + (f', {end:%m/%d %H:%M}에 다시 참' if d or h or mi or sec else '')
    if any(w in low for w in ('authentication', 'log in', 'login', 'sign in', 'oauth')):
        return 'agy auth: 로그인이 풀림'
    return ''


def to_chat(rid, prompt, reason):
    """네온이 막혔을 때 제미나이 채팅창에 그대로 붙여 넣을 글을 이 컴퓨터에만 둔다(공개 저장소에 올리지 않음). 파일 자리를 돌려줌."""
    d = os.path.join(tempfile.gettempdir(), 'seoks-chat')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, re.sub(r'[^\w.-]', '_', rid) + '.txt')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(prompt)
    return p
