#!/usr/bin/env python3
"""AI 작업실 '지금 목표' 등록 — 새 목표에 안 겹치는 도형·색을 주고 workroom/goals.json에 한 줄 (2026-12-20 석스님 "새로운 목표가 주어지고 …").

  python3 core/workroom/goal.py add "목표 이름" [--id 영문id] [--match "낱말|낱말"] [--note "한 줄"] [--push]
  python3 core/workroom/goal.py done <id> [--push]     목표를 영영 접음      python3 core/workroom/goal.py list

등록하지 않아도 새 프로젝트 일은 화면이 저절로 새 목표·도형을 만든다(workroom/goals.js). 여러 프로젝트에 걸친 큰 목표만 여기 등록한다.
도형·색 목록은 workroom/goals.js 한 곳에서 읽는다. 공개 파일이라 보유 종목·비중·가족 개인 정보는 쓰지 않는다."""
import argparse, json, os, re, subprocess, sys, time

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
P = os.path.join(HUB, 'workroom', 'goals.json')


def palette():
    s = open(os.path.join(HUB, 'workroom', 'goals.js'), encoding='utf-8').read()
    f = lambda n: re.findall(r"'([^']+)'", re.search(n + r" = \[(.*?)\]", s, re.S).group(1))
    return f('MARKS'), f('COLORS')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['add', 'done', 'list']); ap.add_argument('text', nargs='?', default='')
    for k in ('id', 'match', 'note'):
        ap.add_argument('--' + k, default='')
    ap.add_argument('--push', action='store_true'); a = ap.parse_args()
    d = json.load(open(P, encoding='utf-8')); G = d['goals']; live = [g for g in G if not g.get('done')]
    if a.cmd == 'list':
        for g in live: print(g.get('mark', '(저절로)'), g['id'], g['text'], '·', g.get('match', '(이름으로)'))
        return
    if not a.text: sys.exit('이름이 필요함')
    if a.cmd == 'done':
        g = next((g for g in live if a.text in (g['id'], g['text'])), None) or sys.exit('그런 목표 없음: ' + a.text); g['done'] = True
    else:
        if any(a.text == g['text'] or (a.id and a.id == g['id']) for g in live): sys.exit('이미 있는 목표: ' + a.text)
        if a.match:
            try: re.compile(a.match)
            except re.error as e: sys.exit('낱말이 잘못됨: %s' % e)
        M, C = palette(); um, uc = {g.get('mark') for g in live}, {g.get('color') for g in live}
        g = {'id': a.id or 'g' + time.strftime('%m%d%H%M%S'), 'text': a.text[:30], 'note': a.note[:80], 'mark': next((m for m in M if m not in um), M[0]), 'color': next((c for c in C if c not in uc), C[len(live) % len(C)])}
        if a.match: g['match'] = a.match
        g['pri'] = 4; G.append(g)   # 새 목표는 넓은 낱말(서버·동료)보다 먼저 맞춤
    json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); open(P, 'a').write('\n'); print(a.cmd, json.dumps(g, ensure_ascii=False))
    if a.push:
        g = lambda *x: subprocess.run(['git', *x], cwd=HUB, capture_output=True, text=True); g('add', P)
        g('-c', 'user.name=hangseokemail-spec', '-c', 'user.email=hangseokemail-spec@users.noreply.github.com', 'commit', '-q', '-m', '작업실 목표 %s: %s' % (a.cmd, a.text[:30]))
        for _ in range(4):
            if g('pull', '-q', '--rebase', 'origin', 'main').returncode == 0 and g('push', '-q', 'origin', 'HEAD:main').returncode == 0: return print('올림')
        print('올리기 실패 — 다시', file=sys.stderr)


if __name__ == '__main__':
    main()
