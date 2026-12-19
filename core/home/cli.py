#!/usr/bin/env python3
"""집 PC(윈도우)에서 codex·agy 부르기 — 지시문은 늘 표준 입력 또는 작업 폴더 파일로(cmd.exe 따옴표·명령줄 32K 한도 피함).
안전: codex는 셸·앱·브라우저·확장 도구를 끄고(웹 검색만) 사용자 설정을 안 읽는다. agy는 빈 임시 폴더에서, 권한 요청은 머리 없는 실행이라 자동 거부."""
import glob, os, shutil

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
