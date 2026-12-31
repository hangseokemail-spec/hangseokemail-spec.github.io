#!/usr/bin/env python3
"""한 장 규칙(core/RULES.md)을 AI마다 처음 읽는 파일에 그대로 옮긴다. 규칙은 RULES.md에서만 고친다.

  python3 core/tools/rules_sync.py          # 옮기기
  python3 core/tools/rules_sync.py check    # 길이와 어긋남만 보기(문제가 있으면 끝 코드 1)

석스님 2026-12-28 "지켜야 할게 너무 많아지면 오히려 아무것도 못지켜" → 길이 한도를 넘으면 옮기지 않는다.
한도를 올리지 말고, 새 말씀에 해당하는 줄을 고치거나 덜 중요한 줄을 뺀다.
"""
import os
import re
import sys

HUB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SRC = 'core/RULES.md'
TARGETS = ['CLAUDE.md', 'core/agents/AGENTS.md', 'core/agents/GEMINI.md', 'core/skills/seoks-start/SKILL.md']
MAX = 1600  # 글자
BEGIN = '<!-- 한 장 규칙: core/RULES.md에서만 고친다 -->'
END = '<!-- 한 장 규칙 끝 -->'
BLOCK = re.compile(re.escape(BEGIN) + r'.*?' + re.escape(END), re.S)


def read(path):
    with open(os.path.join(HUB, path), encoding='utf-8') as f:
        return f.read()


def problems():
    rules = read(SRC).strip()
    out = []
    if len(rules) > MAX:
        out.append(f'{SRC}가 {len(rules)}자로 한도 {MAX}자를 넘음: 줄을 더하지 말고 고치거나 뺀다')
    for path in TARGETS:
        found = BLOCK.findall(read(path))
        if len(found) != 1:
            out.append(f'{path}에 한 장 규칙 자리가 {len(found)}개(하나여야 함)')
        elif found[0] != f'{BEGIN}\n{rules}\n{END}':
            out.append(f'{path}의 한 장 규칙이 원본과 다름: rules_sync.py를 돌린다')
    return out


def sync():
    rules = read(SRC).strip()
    if len(rules) > MAX:
        sys.exit(f'{len(rules)}자라 옮기지 않음(한도 {MAX}자)')
    for path in TARGETS:
        text = read(path)
        if len(BLOCK.findall(text)) != 1:
            sys.exit(f'{path}에 한 장 규칙 자리가 하나가 아님')
        new = BLOCK.sub(lambda _: f'{BEGIN}\n{rules}\n{END}', text)
        if new != text:
            with open(os.path.join(HUB, path), 'w', encoding='utf-8') as f:
                f.write(new)
            print('옮김', path)


if __name__ == '__main__':
    if sys.argv[1:] != ['check']:
        sync()
    bad = problems()
    print('\n'.join(bad) or '문제 없음')
    sys.exit(bool(bad))
