#!/usr/bin/env python3
"""말투 막음 — 내보내기 전에 **반드시 고쳐야** 하는 것만 본다(경고가 아니다). 2026-12-27 석스님
"글에서 말투의 어색함이 너무 많아서 못 읽겠어 … 매번 똑같게 하지 말고..", "이 판단은 바로 잡는다..이런 표현 너무 거슬리고".

    python3 core/polish/voice.py <글.json|.txt|.md …>     걸린 곳을 보여 주고 있으면 끝 코드 1
    check([(path, 글), …]) → [{path, why, s}]            브리프(lock.py --pre)와 석코노미(final_gate)가 부른다

보는 것 셋: ① 100자 넘는 문장(자리표 하나는 6자로 셈, STYLE.md 2절) ② 글쓴이가 자기 글을 고치는 말('바로잡는다'류)
③ plain.json의 '막음' 규칙. 왜 따로 두나: 전에는 긴 문장이 checks.warns에 '경고'로만 남아 81문장이 걸린 채 나갔다(12/25 판).
표준 라이브러리만.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plain  # noqa: E402

MAX = 100
TOK = re.compile(r'⟦[^⟧]*⟧|\{\{[^{}]+\}\}')
SELF = re.compile(r'바로\s?잡(?:는다|았다|음|습니다|아요|은 것|혔|힌)|(?:어제|지난 판|앞서|전날)[^.]{0,30}(?:이 지면|이 신문|본지|본 브리프)|이 지면|(?:어제|전날) (?:\d위 기사|쓴 |썼|이 글)|(?:기사|대목|설명|판단)(?:은|는|을|를|도) (?:거둔다|거둬들인다|철회한다|정정한다)')


def split(t):
    return [x.strip() for x in re.split(r'(?<=[.!?…])["”’\')]?\s+|\n+', t) if re.search('[가-힣]', x)]


def check(items):
    out = []
    for p, t in items:
        if not isinstance(t, str):
            continue
        for s in split(t):
            n = len(TOK.sub('0' * 6, s))
            if n > MAX:
                out.append({'path': p, 'why': f'긴 문장 {n}자(100자까지) — 나눈다', 's': s})
            m = SELF.search(s)
            if m:
                out.append({'path': p, 'why': f"자기 글을 고치는 말 '{m.group(0)}' — 바뀐 사실만 쓴다", 's': s})
        for r, w, s in plain.scan_text(t):
            if r['lv'] == '막음':
                out.append({'path': p, 'why': f"어색한 말 '{w}' → {r['good']}", 's': s})
    return out


def main():
    bad = 0
    for f in sys.argv[1:]:
        raw = open(f, encoding='utf-8').read()
        if f.endswith('.json'):
            its = []

            def go(x, p):
                if isinstance(x, dict):
                    [go(v, f'{p}.{k}') for k, v in x.items() if not plain.SKIP_KEY.match(str(k))]
                elif isinstance(x, list):
                    [go(v, f'{p}.{i}') for i, v in enumerate(x)]
                elif isinstance(x, str) and re.search('[가-힣]', x):
                    its.append((p.lstrip('.'), x))
            go(json.loads(raw), '')
        else:
            its = [(os.path.basename(f), raw)]
        for b in check(its):
            bad += 1
            print(f"· {b['path']}: {b['why']}\n    {b['s'][:140]}")
    print(f'말투 기준: 걸린 곳 {bad}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
