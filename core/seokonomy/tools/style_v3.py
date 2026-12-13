#!/usr/bin/env python3
"""석코노미 v3 문장 사전 검사 (2026-12-13 협의체 — core/seokonomy/style_v3.json).
독자 칸(title·summary·tabs[].name/title/dek·blocks 글)만 훑는다. keep·review·cost·nums·revisions·gloss는 훑지 않는다.
쓰기: python3 core/seokonomy/tools/style_v3.py <호.json>   → ban 걸리면 끝 코드 1(잠금 막음), suggest는 알림만."""
import json, re, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ST = json.load(open(os.path.join(ROOT, 'core/seokonomy/style_v3.json'), encoding='utf-8'))
SKIP_BLOCK = {'src'}   # 출처 줄은 경로·회사 이름이 들어가도 됨


def texts(x):
    for k in ('title', 'summary'):
        if x.get(k):
            yield k, x[k]
    for t in x.get('tabs', []):
        tid = t.get('id', '?')
        for k in ('name', 'title', 'dek'):
            if t.get(k):
                yield f'{tid}.{k}', t[k]
        for i, b in enumerate(t.get('blocks', [])):
            if b.get('t') in SKIP_BLOCK:
                continue
            yield from walk(b, f'{tid}.blocks[{i}]')


def walk(v, path):
    if isinstance(v, str):
        yield path, v
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from walk(x, f'{path}[{i}]')
    elif isinstance(v, dict):
        for k, x in v.items():
            if k in ('t', 'align', 'scorecard', 'ind'):
                continue
            yield from walk(x, f'{path}.{k}')


def main(fn):
    x = json.load(open(fn, encoding='utf-8'))
    bad = 0
    for path, s in texts(x):
        for r in ST.get('ban', []):
            for m in re.finditer(r['rx'], s):
                bad += 1
                print(f'✗ {path}: "{s[max(0, m.start() - 15):m.end() + 15]}" → {r["say"]}')
        for r in ST.get('suggest', []):
            if re.search(r['rx'], s):
                print(f'· {path}: {r["rx"]} → {r["say"]}')
    print(f'석코노미 문장 사전: 막음 {bad}건')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
