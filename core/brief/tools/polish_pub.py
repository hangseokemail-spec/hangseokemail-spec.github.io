#!/usr/bin/env python3
"""이미 나간 판의 글을 말투만 고쳐 다시 올리기 (2026-12-27 석스님 "25일 버전 다 수정해서 다시 올려",
"시간안에 안오면 일단 빼고 올리고 나중에 업데이트해").

숫자를 다시 채우지 않는다(서버 시세 자료가 필요 없음). 공개 판 JSON의 글 칸만 바꾸고 자리표·숫자·날짜·문단 수가
그대로인지, 글자 상한과 말투 기준(voice.py)을 지키는지 본 뒤 개정 기록(revisions)과 목록·가판대 카드를 맞춘다.

    python3 core/brief/tools/polish_pub.py items --date 2026-12-25 [--only hot.0,hot.1] [--json <파일>]   글 칸 전부(용어 풀이·표 이름까지)
    python3 core/brief/tools/polish_pub.py apply --date 2026-12-25 --fix <고친 글.json> [--what "말투를 고침"] [--dry]
    python3 core/brief/tools/polish_pub.py check --date 2026-12-25                                          지금 판의 말투 기준

고친 글 모양: {"<path>": "고친 칸 전체", …} — path는 items가 매긴 것 그대로.
"""
import datetime as dt
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import polish as P  # noqa: E402
import release as R  # noqa: E402

ROOT = P.ROOT
A = sys.argv[1:]
HAN = re.compile('[가-힣]')
NAME = re.compile(r'(?:\d+(?=(?:일|주)(?: ?이동평균)?선)|\d+(?=일 이동평균)|\d+(?=년물))')
RANK = re.compile(r'\d(?=위(?![안아험]))')
SKIP = {'src', 'by', 'seat', 'sector', 'index_change', 'nums', 'ref', 'pid', 'id', 'axis', 'conf', 'research', 'cards', 'pred', 'tok'}


def ed_path(d):
    return os.path.join(ROOT, 'core', 'brief', 'editions', f'{d}.json')


def cells(doc):
    """[(path, 열쇠 배열, 글)] — 화면에 보이는 한글 칸 전부(출처 이름은 뺌)."""
    out = []

    def go(n, parts):
        if isinstance(n, dict):
            for k, v in n.items():
                if k not in SKIP:
                    go(v, parts + [k])
        elif isinstance(n, list):
            for i, v in enumerate(n):
                go(v, parts + [i])
        elif isinstance(n, str) and HAN.search(n):
            out.append(('.'.join(map(str, parts)), parts, n))
    for top in ('front', 'brief'):
        go(doc.get(top) or {}, [top])
    return out


def guard(path, b, a):
    """자리표·숫자·문단이 그대로인가. 같은 칸 안에서 되풀이된 숫자를 덜 쓰는 것은 봐준다(없어지거나 새로 생기면 막음)."""
    if not isinstance(a, str) or not a.strip():
        return '빈 글'
    if Counter(P.TOK.findall(b)) != Counter(P.TOK.findall(a)):
        return '자리표가 달라짐'
    # 지표 이름(200일선·10년물)은 몇 번 쓰든 숫자가 아니고, '어제 2위 기사' 같은 순위 말은 없애도 된다
    if any(set(rx.findall(a)) - set(rx.findall(b)) for rx in (NAME, RANK)):
        return '없던 지표 이름·순위가 생김'
    bb, aa = (RANK.sub(' ', NAME.sub(' ', P.TOK.sub(' ', x))) for x in (b, a))
    for what, rx in (('날짜', P.DATE), ('숫자', P.NUM)):
        nb, na = Counter(rx.findall(bb)), Counter(rx.findall(aa))
        if set(na) != set(nb) or any(na[x] > nb[x] for x in na):
            return f'{what}가 달라짐: 빠짐 {sorted(set(nb) - set(na))} 늘어남 {sorted(x for x in na if na[x] > nb[x])}'
    if b.count('\n\n') != a.count('\n\n'):
        return f"문단 수가 달라짐 {b.count(chr(10) * 2) + 1} → {a.count(chr(10) * 2) + 1}"
    return P.cap_over(path, a)


def cmd_items():
    doc = P.jload(ed_path(P.arg('--date')))
    only = [x for x in (P.arg('--only') or '').split(',') if x]
    nums = doc.get('nums') or {}
    rows = []
    for p, _, t in cells(doc):
        if only and not any(p in (o, 'front.' + o) or p.startswith(o + '.') or p.startswith('front.' + o + '.') for o in only):
            continue
        v = {x: (nums.get(x[2:-2]) or {}).get('d') for x in re.findall(r'\{\{n\d+\}\}', t)}
        rows.append({'path': p, 'text': t, **({'vals': v} if v else {})})
    if P.arg('--json'):
        P.jsave(P.arg('--json'), rows)
        print(f'글 칸 {len(rows)} · {sum(len(r["text"]) for r in rows)}자 → {P.arg("--json")}')
    else:
        for r in rows:
            print(f'■ {r["path"]}\n{r["text"]}\n')
    return 0


def voice(doc):
    """말투 기준 — core/polish/voice.py(있으면)."""
    sys.path.insert(0, os.path.join(ROOT, 'core', 'polish'))
    import voice as V
    return V.check([(p, t) for p, _, t in cells(doc)])


def cmd_check():
    bad = voice(P.jload(ed_path(P.arg('--date'))))
    for b in bad:
        print(f"· {b['path']}: {b['why']} — {b['s'][:90]}")
    print(f'말투 기준: 걸린 곳 {len(bad)}')
    return 1 if bad else 0


def cmd_apply():
    d, dry = P.arg('--date'), '--dry' in A
    path = ed_path(d)
    doc = P.jload(path)
    if not doc:
        print(f'판을 못 읽음: {path}')
        return 1
    fix = P.jload(P.arg('--fix'))
    if not isinstance(fix, dict):
        print('고친 글을 못 읽음')
        return 1
    at = {p: (parts, t) for p, parts, t in cells(doc)}
    done, blocked = [], []
    for p, a in fix.items():
        if p not in at:
            blocked.append((p, '없는 칸'))
            continue
        parts, b = at[p]
        if a == b:
            continue
        why = guard(p, b, a)
        if why:
            blocked.append((p, why))
            continue
        P.set_at(doc, parts, a)
        done.append({'path': p, 'before': b, 'after': a})
    print(f'고친 칸 {len(done)} · 막힌 칸 {len(blocked)}')
    for p, w in blocked:
        print(f'  막힘 {p}: {w}')
    bad = voice(doc)
    print(f'말투 기준: 걸린 곳 {len(bad)}')
    for b in bad[:40]:
        print(f"  · {b['path']}: {b['why']} — {b['s'][:80]}")
    if dry or not done:
        return 1 if blocked else 0
    now = P.now()
    hm = now.strftime('%H:%M') if now.strftime('%Y-%m-%d') == d else now.strftime('%m/%d %H:%M')
    doc.setdefault('revisions', []).append({'at': hm, 'what': P.arg('--what') or '숫자와 판단은 그대로 두고 문장을 다듬었다'})
    P.jsave(path, doc)
    R.write_index_hub(doc, ROOT, now, revised=hm)
    P.jsave(os.path.join(P.LOG, f"{d.replace('-', '')}-pub-{now.strftime('%m%d%H%M')}.json"),
            {'date': d, 'at': now.isoformat(timespec='minutes'), 'by': P.arg('--by') or '클로드', 'done': done, 'blocked': blocked})
    print(f'{os.path.relpath(path, ROOT)} · index.json · hub.json 갱신(개정 {hm})')
    return 1 if blocked else 0


def main():
    fn = {'items': cmd_items, 'apply': cmd_apply, 'check': cmd_check}.get(A[0] if A else '')
    if fn:
        return fn()
    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main())
