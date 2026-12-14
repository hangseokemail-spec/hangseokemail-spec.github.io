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
       'etf', 'stock', 'card', 'mp', 'brain', 'fresh', 'late', 'digest', 'guru', 'orders', 'bridge', 'toss', 'kis', 'kiwoom',
       # 12/14 2차(석스님 09:40 "그록·리포트 읽는 정보·브리프·석코노미도"): 그록·리서치·원천 수집
       'grok', 'research', 'nd', 'feed', 'alpaca', 'filings', 'analyst', 'fusion', 'morning', 'yf', 'fh', 'fred', 'gemini', 'gem')
# 작업표 밖에서 쓰는 쪽(Claude 예약·바깥 에이전트) — 고리에 함께 그린다(이름, 저장소, 경로, 언제)
EXTERNAL = [
    ('[그록 자동화] 본판', 'hangseokemail-spec.github.io', 'core/grok/inbox', '매일 04:30까지'),
    ('[그록 자동화] 마감판', 'hangseokemail-spec.github.io', 'core/grok/inbox', '화~토 06:20까지(기준 맞을 때만)'),
    ('[예약 A] 그록 받기·평가 04:35', 'news-data', 'data/raw', '매일 04:35 — x_evening.json'),
    ('[예약 A] 하루 1장 글로벌 리서치 05:47', 'seoks-ledger', 'research/www/sheets', '매일 05:47'),
    ('[예약 A] 브리프 편집장·기자', 'hangseokemail-spec.github.io', 'core/brief/drafts', '화~토 06:57~07:40'),
    ('[예약 A] 석코노미 제작', 'hangseokemail-spec.github.io', 'core/seokonomy/drafts', '토 08:35'),
    ('[B·API] 자산관리사 판단·트리거', 'seoks-ledger', 'wealth/judgments', '판단 요청 뒤 10분~(B 실행기)'),
    ('[B·API] 자산관리사 판단·트리거', 'seoks-ledger', 'wealth/triggers.json', '판단과 같은 커밋'),
    ('[바깥] 피클 글로벌 리포트 수집', 'drive', 'AI/원장 보관/리포트/글로벌', '매일 16:30'),
    ('[바깥] Vooy 리서치카드', 'drive', '시트 리서치카드', '15분마다'),
]
FRESH_WORDS = ('asof', 'stale', 'fresh', '신선', '기준일', 'expected', 'age', 'made_at', 'built')
FRESH_RE = re.compile(r'(?<![A-Za-z_])(?:asof|stale|fresh|expected|age|made_at|built)(?![A-Za-z_])|신선|기준일')   # 낱말 경계(아스트라 2차 10 — message·page 속 age 안 셈)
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


IMPORT = re.compile(r'^\s*(?:from\s+([A-Za-z_][\w]*)\s+import|import\s+([A-Za-z_][\w]*(?:\s*,\s*[A-Za-z_][\w]*)*))', re.M)


def _read(p, cache={}):
    if p not in cache:
        try:
            cache[p] = open(os.path.join(HUB, p), encoding='utf-8', errors='ignore').read()
        except OSError:
            cache[p] = ''
    return cache[p]


def text_of(paths, depth=2):
    """스크립트 본문 + 같은 폴더에서 가져오는 모듈(2단계까지 — 12/14 2차: lock.py가 부르는 checks·numfill처럼 읽기가 모듈 안에 있는 곳)."""
    seen, todo, t = set(), [(p, 0) for p in paths], ''
    while todo:
        p, d = todo.pop()
        if p in seen:
            continue
        seen.add(p)
        x = _read(p)
        t += x
        if d >= depth or not p.endswith('.py'):
            continue
        base = os.path.dirname(p)
        for a, b in IMPORT.findall(x):
            for m in ([a] if a else [y.strip() for y in b.split(',')]):
                q = f'{base}/{m}.py'
                if os.path.exists(os.path.join(HUB, q)):
                    todo.append((q, d + 1))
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
            q = p.replace('/**', '').replace('**', '').rstrip('/')
            if '*' in q:
                q = q.split('*')[0].rstrip('/')
            # 경로 마디 경계로만(아스트라 2차 8: data/raw 와 data/raw_old를 같은 것으로 보지 않게)
            if not q or path == q or path.startswith(q + '/') or q.startswith(path + '/'):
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
    # 본문에 경로가 없어도 watch·after로 걸린 고리(예: radar-rebuild → radar/index.html → top100-fund 감시) — 12/14 2차
    have = {(e['from'], e['to']) for e in edges}
    for j in J:
        for pn, repo, path in prod:
            if pn == j['name'] or (pn, j['name']) in have:
                continue
            if watched(j, repo, path):
                edges.append({'from': pn, 'to': j['name'], 'repo': repo, 'path': path, 'how': 'watch', 'to_cron': j.get('cron') or [], 'from_cron': []})
                have.add((pn, j['name']))
        for a in j.get('after') or []:
            an = a.split(':')[0]
            if (an, j['name']) not in have and any(x['name'] == an for x in J):
                edges.append({'from': an, 'to': j['name'], 'repo': j.get('repo'), 'path': '(after)', 'how': 'after', 'to_cron': j.get('cron') or [], 'from_cron': []})
                have.add((an, j['name']))
    # 작업표 밖에서 쓰는 쪽(EXTERNAL) → 그 경로를 읽는 작업
    for name, repo, path, when in EXTERNAL:
        for j in J:
            t = text_of(scripts(j))
            if t and any(n in t for n in needles(path)) or watched(j, repo, path):
                how = 'watch' if watched(j, repo, path) else 'cron'
                edges.append({'from': name, 'to': j['name'], 'repo': repo, 'path': path, 'how': how, 'to_cron': j.get('cron') or [], 'from_cron': [when]})
    return J, edges


def nodes(J, E):
    """읽는 작업마다 한 줄: 읽는 자료 수 · 바로 이어짐 · 시각만 · 신선도 검사 흔적(본문에 asof·stale 같은 말) · 실패를 삼키는 꼬리(|| echo·|| true)."""
    out = []
    by = {}
    for e in E:
        by.setdefault(e['to'], []).append(e)
    for j in J:
        es = by.get(j['name'])
        if not es:
            continue
        t = text_of(scripts(j))
        cmd = ' '.join(j.get('cmd') or [])
        out.append({'job': j['name'], 'n_in': len(es),
                    'linked': sorted({e['from'] for e in es if e['how'] != 'cron'}), 'cron_only': sorted({e['from'] for e in es if e['how'] == 'cron'}),
                    'fresh_check': bool(FRESH_RE.search(t)), 'swallow': ('|| echo' in cmd or '|| true' in cmd), 'cron': j.get('cron') or []})
    return out


def md_nodes(N):
    rows = ['| 읽는 작업 | 바로 이어짐(watch·after) | 시각만 | 신선도 검사 흔적 | 실패 삼킴 꼬리 |', '|---|---|---|---|---|']
    for n in sorted(N, key=lambda x: x['job']):
        rows.append(f"| {n['job']} | {', '.join(n['linked']) or '—'} | {', '.join(n['cron_only']) or '—'} | {'있음' if n['fresh_check'] else '**없음**'} | {'있음' if n['swallow'] else '—'} |")
    return '\n'.join(rows)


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
    ap.add_argument('--nodes-md', help='읽는 작업별 요약 표(신선도 검사·실패 삼킴 칸)')
    ap.add_argument('--grep', help='작업 이름에 이 말이 든 고리만(쉼표로 여럿 — 예 grok,research,brief,seokonomy)')
    a = ap.parse_args()
    J, E = build(not a.all)
    if a.grep:
        ks = [k for k in a.grep.split(',') if k]
        E = [e for e in E if any(k in e['from'] or k in e['to'] or k in e['path'] for k in ks)]
    n = {k: sum(1 for e in E if e['how'] == k) for k in ('watch', 'after', 'cron')}
    print(f'작업 {len(J)}개 · 고리 {len(E)}개 — 바로 이어짐 {n["watch"] + n["after"]} · 시각만 {n["cron"]}')
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump({'about': 'core/tools/flow_graph.py 결과(작업표·스크립트 본문 어림)', 'edges': E}, f, ensure_ascii=False, indent=1)
    if a.md:
        with open(a.md, 'w', encoding='utf-8') as f:
            f.write(md(E) + '\n')
    if a.nodes_md:
        with open(a.nodes_md, 'w', encoding='utf-8') as f:
            f.write(md_nodes(nodes(J, E)) + '\n')


if __name__ == '__main__':
    main()
