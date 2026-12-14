#!/usr/bin/env python3
"""금융 앱 순환 고리 점검 — 작업표(core/runner/jobs.json)에서 '누가 무엇을 쓰고, 누가 그걸 읽는데 어떻게 깨어나나'를 코드로 뽑는다
(B 일감 20261214-0937 덧붙임 A·B, 석스님 12/14 09:39 "모든 앱의 순환 로직 점검 … 빵구 나면 안되 … 반복 작업 정량은 다 코드로").

고리 = 만든 작업(commit 경로) → 읽는 작업(그 경로를 스크립트 안에서 부름).
  이어짐(watch)  : 읽는 작업이 그 경로를 watch로 본다 — 바뀌면 바로 깨어남
  이어짐(after)  : 읽는 작업이 만든 작업 뒤(after)로 걸려 있다
  시각만(cron)   : 정해진 시각에만 돈다 → 만든 쪽이 늦거나 사이에 바뀌면 다음 시각까지 옛 자료(끊긴 고리 후보)
읽기는 스크립트 본문에서 경로 문자열을 찾는 어림이다(없는 고리를 놓칠 수 있음 — 결과는 후보 목록).

  python3 core/tools/flow_graph.py [--only 금융] [--json core/ops/flow_graph.json] [--md <표 파일>]
표준 라이브러리만, 토큰 0. 공개 저장소에는 작업 이름·경로만(숫자·보유 없음).
"""
import argparse, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
FIN = ('wealth', 'radar', 'brief', 'top100', 'earnings', 'seokonomy', 'chart', 'report', 'prices', 'thesis', 'macro',
       'etf', 'stock', 'card', 'mp', 'brain', 'fresh', 'late', 'digest', 'guru', 'orders', 'bridge', 'toss', 'kis', 'kiwoom')
SCRIPT = re.compile(r'((?:core|chart|stock|brief|radar|tools|seokonomy)/[\w/\-.]+\.(?:py|sh|mjs|js))')
SKIP_PATHS = {'core/b/inbox', 'core/signal/hq/inbox', 'core/claims', 'core/ops/done', 'wealth/alerts.jsonl'}


def jobs():
    return [j for j in json.load(open(os.path.join(HUB, 'core', 'runner', 'jobs.json'), encoding='utf-8'))['jobs']
            if j.get('enabled', True) is not False]


def commits(j):
    """→ [(저장소, 경로)]"""
    c = j.get('commit') or []
    c = c if isinstance(c, list) else [c]
    out = []
    for x in c:
        if not isinstance(x, dict):
            continue
        repo = j.get('repo')
        ck = x.get('checkout') or ''
        for co in j.get('checkouts') or []:
            if co.get('link') and co['link'] == ck:
                repo = co.get('repo')
        for p in x.get('paths') or []:
            if p not in SKIP_PATHS and len(p) > 4:
                out.append((repo, p.rstrip('/')))
    return out


def scripts(j):
    s = set()
    for c in (j.get('cmd') or []) + [j.get('skip_if') or '']:
        for m in SCRIPT.findall(c):
            s.add(m)
    return sorted(s)


def text_of(paths, cache={}):
    t = ''
    for p in paths:
        if p not in cache:
            fp = os.path.join(HUB, p)
            try:
                cache[p] = open(fp, encoding='utf-8', errors='ignore').read()
            except OSError:
                cache[p] = ''
        t += cache[p]
    return t


def needles(path):
    """경로 → 스크립트 안에서 찾을 문자열들('a/b/c.json' 과 "'a', 'b', 'c.json'" 모양)."""
    parts = path.split('/')
    out = {path}
    if len(parts) >= 2:
        out.add(', '.join(f"'{x}'" for x in parts))
        out.add(', '.join(f'"{x}"' for x in parts))
    return out


def watched(j, repo, path):
    for w in j.get('watch') or []:
        if w.get('repo', j.get('repo')) != repo:
            continue
        for p in w.get('paths') or ['**']:
            q = p.replace('/**', '').replace('**', '')
            if not q or path.startswith(q) or q.startswith(path):
                return True
    return False


def build(only_fin=True):
    J = jobs()
    if only_fin:
        J = [j for j in J if j['name'].split('-')[0] in FIN]
    prod = [(j['name'], r, p) for j in J for r, p in commits(j)]
    edges = []
    for j in J:
        t = text_of(scripts(j))
        if not t:
            continue
        aft = {a.split(':')[0] for a in j.get('after') or []}
        for pn, repo, path in prod:
            if pn == j['name'] or not any(n in t for n in needles(path)):
                continue
            how = 'watch' if watched(j, repo, path) else 'after' if pn in aft else 'cron'
            edges.append({'from': pn, 'to': j['name'], 'repo': repo, 'path': path, 'how': how,
                          'to_cron': j.get('cron') or [], 'from_cron': next((x.get('cron') for x in J if x['name'] == pn), [])})
    return J, edges


def md(edges):
    rows = ['| 만든 작업 | 자료 | 읽는 작업 | 깨어나는 법 |', '|---|---|---|---|']
    for e in sorted(edges, key=lambda e: ({'cron': 0, 'after': 1, 'watch': 2}[e['how']], e['from'], e['to'])):
        how = {'watch': '이어짐(watch)', 'after': '이어짐(after)', 'cron': '**시각만** ' + ', '.join(e['to_cron'][:3])}[e['how']]
        rows.append(f"| {e['from']} | `{e['repo']}:{e['path']}` | {e['to']} | {how} |")
    return '\n'.join(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true', help='금융 밖 작업도')
    ap.add_argument('--json')
    ap.add_argument('--md')
    a = ap.parse_args()
    J, E = build(not a.all)
    n = {k: sum(1 for e in E if e['how'] == k) for k in ('watch', 'after', 'cron')}
    print(f'작업 {len(J)}개 · 고리 {len(E)}개 — 바로 이어짐 {n["watch"] + n["after"]} · 시각만 {n["cron"]}')
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump({'about': 'core/tools/flow_graph.py 결과(작업표·스크립트 본문 어림)', 'edges': E}, f, ensure_ascii=False, indent=1)
    if a.md:
        with open(a.md, 'w', encoding='utf-8') as f:
            f.write(md(E) + '\n')


if __name__ == '__main__':
    main()
