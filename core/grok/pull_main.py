#!/usr/bin/env python3
"""그록 본판 받기 예비 — 서버 작업 grok-main-pull(매일 04:33·04:45·05:15·05:40, 할 일 없으면 skip_if로 조용히).
B 일감 20261214-1245 금융고리 2차(석스님 12/14 09:40 "그록 … 모두 다 연동되게"): 12/14 계정 A 받기 예약(04:35)이 사용량 한도로
실패해 본판이 inbox에 4시간 남았고(B 실행기가 08:45에 대행), 그 사이 아침 소화가 X 없이 돌 뻔했다. 합치기·옮기기·수치 기록은 규칙 일이라
코드가 맡고, 평가 글(ORDERS.md '지난 회차 평가')만 A 예약 몫으로 남긴다.

  python3 core/grok/pull_main.py --check [--date 2026-12-15]          # 할 일 없으면 0(건너뜀), 있으면 1
  python3 core/grok/pull_main.py run --nd <news-data 폴더> [--date …]
  python3 core/grok/pull_main.py test

- 원천: 허브 core/grok/inbox/<날짜>.json(그록이 04:30까지 커밋 — README 12/12 20:00 줄). -close.json(마감판)은 건드리지 않는다.
- 12/25부터 합치기는 이 작업의 몫이다(04:33부터). 다음 지시는 12/29부터 grok-page(core/grok/xpage)가 쓴다. 이미 옮겼으면(inbox/done에 있음) 아무것도 안 한다 — 두 번 합치지 않음.
- 합치기(README 3번과 같은 규칙): news-data data/raw/<전날>/x_evening.json에 같은 주소는 하나(이미 있으면 lanes에 'grok'·grok 칸만 더함),
  없으면 새로 만듦. 원본은 x_grok.json runs에 primary로. 처리한 파일은 inbox/done/으로.
- 수치(score.jsonl 한 줄): 글 수·주소 꼴 비율·view 2↑ 비율·영어 비율·갈래 수·partial. 'by': 'server grok-main-pull'. 평가는 쓰지 않음(evaluated: false).
표준 라이브러리만, 토큰 0. 공개 저장소 — 보유·비중 없음(그록 글은 수집 주제만).
"""
import datetime as dt, json, os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(HERE, 'inbox')
DONE = os.path.join(INBOX, 'done')
SCORE = os.path.join(HERE, 'score.jsonl')
KST = dt.timezone(dt.timedelta(hours=9))
URL = re.compile(r'^https://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]{1,15}/status/\d+$')
A = sys.argv[1:]


def arg(k, d=None):
    return A[A.index(k) + 1] if k in A else d


def now():
    return dt.datetime.now(KST)


def day():
    return arg('--date') or now().strftime('%Y-%m-%d')


def check(d=None, inbox=INBOX):
    d = d or day()
    if os.path.exists(os.path.join(inbox, 'done', f'{d}.json')):
        return 0
    return 1 if os.path.exists(os.path.join(inbox, f'{d}.json')) else 0


def load(p):
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def to_post(it, run):
    h = str(it.get('author') or '').strip()
    return {'name': '', 'handle': h if h.startswith('@') or not h else '@' + h, 'time': it.get('posted'), 'url': it.get('url'),
            'text': it.get('text') or '', 'lang': it.get('lang'), 'likes': it.get('likes'), 'reposts': it.get('reposts'),
            'views': it.get('views'), 'replies': it.get('replies'), 'lanes': ['grok'],
            'grok': {'lane': it.get('lane'), 'ko': it.get('ko'), 'tickers': it.get('tickers') or [], 'view': it.get('view'),
                     'rumor': it.get('rumor'), 'dup': it.get('dup'), 'watch': it.get('watch'), 'run': run}}


def merge(nd, d, g, at):
    """→ (x_evening 경로, 더한 수, 집 수집과 겹친 수)"""
    prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
    base = os.path.join(nd, 'data', 'raw', prev)
    xp, gp = os.path.join(base, 'x_evening.json'), os.path.join(base, 'x_grok.json')
    run = g.get('run') or ''
    items = [x for x in g.get('items') or [] if isinstance(x, dict) and x.get('url')]
    cur = load(xp) if os.path.exists(xp) else None
    if not isinstance(cur, dict):
        cur = {'date': prev, 'collected': f'그록 본판 {run}'.strip(), 'posts': []}
    posts = cur.setdefault('posts', [])
    by = {p.get('url'): p for p in posts if isinstance(p, dict)}
    added = also = 0
    for it in items:
        np_ = to_post(it, run)
        old = by.get(it['url'])
        if old:
            if 'grok' not in (old.get('lanes') or []):
                old['lanes'] = (old.get('lanes') or []) + ['grok']
                also += 1
            old['grok'] = np_['grok']
            continue
        posts.append(np_)
        by[it['url']] = np_
        added += 1
    lanes, langs = {}, {}
    for p in posts:
        for ln in p.get('lanes') or []:
            lanes[ln] = lanes.get(ln, 0) + 1
        if p.get('lang'):
            langs[p['lang']] = langs.get(p['lang'], 0) + 1
    cur['lanes'], cur['langs'] = lanes, langs
    cur['accounts'] = len({p.get('handle') for p in posts if p.get('handle')})
    cur.setdefault('following_new', 0)
    cur['watch'] = sum(1 for p in posts if (p.get('grok') or {}).get('watch'))
    cur['grok'] = {'merged_at': at, 'primary': f'github:core/grok/inbox/{d}.json', 'saved_via': 'github', 'added': added,
                   'also_in_home': also, 'runs': [run] if run else [], 'by': 'server grok-main-pull'}
    save(xp, cur)
    gx = load(gp) if os.path.exists(gp) else {'note': '그록 X 수집 원본 — primary가 정본', 'runs': []}
    gx['merged_at'] = at
    gx.setdefault('runs', [])
    if not any(r.get('source') == f'github:core/grok/inbox/{d}.json' for r in gx['runs'] if isinstance(r, dict)):
        gx['runs'].append({'source': f'github:core/grok/inbox/{d}.json', 'role': 'primary', 'data': g})
    save(gp, gx)
    return xp, added, also


def score_row(d, g, added, also, at):
    items = [x for x in g.get('items') or [] if isinstance(x, dict)]
    nonw = [x for x in items if not x.get('watch')]
    lanes = {}
    for x in items:
        lanes[str(x.get('lane'))] = lanes.get(str(x.get('lane')), 0) + 1

    def ratio(a, b):
        return round(a / b, 2) if b else None
    return {'date': d, 'arrived': True, 'run': g.get('run'), 'saved_via': 'github', 'truncated': False, 'partial': bool(g.get('partial')),
            'posts': len(items), 'posts_nonwatch': len(nonw), 'url_ok': ratio(sum(1 for x in items if URL.match(str(x.get('url') or ''))), len(items)),
            'view2_nonwatch': sum(1 for x in nonw if (x.get('view') or 0) >= 2), 'view2_ratio': ratio(sum(1 for x in nonw if (x.get('view') or 0) >= 2), len(nonw)),
            'en_ratio_nonwatch': ratio(sum(1 for x in nonw if x.get('lang') == 'en'), len(nonw)), 'lanes': lanes,
            'orders_seen': g.get('orders_seen'), 'merged': {'added': added, 'also_in_home': also},
            'by': 'server grok-main-pull', 'evaluated': False, 'at': at,
            'note': '서버가 합침·옮김·수치만 — ORDERS.md 평가는 계정 B 09:20 회차 몫'}


def run(nd, d=None, inbox=INBOX, score=SCORE):
    d = d or day()
    if not check(d, inbox):
        print('할 일 없음', d)
        return 0
    src = os.path.join(inbox, f'{d}.json')
    try:
        g = load(src)
    except Exception as e:
        print(f'본판을 못 읽음({type(e).__name__}) — 그대로 둠, 실패로 끝냄(실행기 경보)')
        return 2
    if isinstance(g, list):
        g = {'items': g}
    at = now().strftime('%Y-%m-%d %H:%M KST')
    xp, added, also = merge(nd, d, g, at)
    os.makedirs(os.path.join(inbox, 'done'), exist_ok=True)
    shutil.move(src, os.path.join(inbox, 'done', f'{d}.json'))
    with open(score, 'a', encoding='utf-8') as f:
        f.write(json.dumps(score_row(d, g, added, also, at), ensure_ascii=False) + '\n')
    print(f'그록 본판 {d}: 글 {len(g.get("items") or [])}개 → {os.path.relpath(xp, nd)} 새로 {added}·겹침 {also} · inbox→done')
    return 0


def _selftest():
    t = tempfile.mkdtemp(prefix='grok_pull_')
    ib, nd, sc = os.path.join(t, 'inbox'), os.path.join(t, 'nd'), os.path.join(t, 'score.jsonl')
    os.makedirs(ib)
    d = '2026-12-15'
    it = lambda n, w=False: {'lane': 1, 'url': f'https://x.com/a{n}/status/{n}00', 'author': f'@a{n}', 'posted': 'x', 'lang': 'en', 'text': 't',
                             'ko': 'k', 'view': 2, 'watch': w}
    save(os.path.join(ib, f'{d}.json'), {'run': '2026-12-15 04:14 KST', 'items': [it(1), it(2), it(3, True)]})
    save(os.path.join(ib, f'{d}-close.json'), {'items': []})
    # 집 수집이 이미 한 주소를 가진 경우
    save(os.path.join(nd, 'data', 'raw', '2026-12-14', 'x_evening.json'), {'date': '2026-12-14', 'posts': [{'url': it(1)['url'], 'lanes': ['home']}]})
    assert check(d, ib) == 1
    assert run(nd, d, ib, sc) == 0
    x = load(os.path.join(nd, 'data', 'raw', '2026-12-14', 'x_evening.json'))
    assert len(x['posts']) == 3 and x['posts'][0]['lanes'] == ['home', 'grok'] and x['grok']['added'] == 2 and x['grok']['also_in_home'] == 1, x
    assert check(d, ib) == 0 and os.path.exists(os.path.join(ib, f'{d}-close.json'))   # 마감판은 그대로
    assert run(nd, d, ib, sc) == 0 and len(open(sc).read().splitlines()) == 1          # 두 번째는 할 일 없음
    r = json.loads(open(sc).read())
    assert r['posts'] == 3 and r['url_ok'] == 1.0 and r['posts_nonwatch'] == 2 and r['evaluated'] is False, r
    print('pull_main 자체 시험 통과 — 합침(같은 주소 하나)·옮김·수치 한 줄·마감판 안 건드림·두 번 안 함')


if __name__ == '__main__':
    if '--check' in A:
        sys.exit(check())
    if A and A[0] == 'test':
        _selftest()
        sys.exit(0)
    if A and A[0] == 'run':
        nd = arg('--nd')
        if not nd:
            sys.exit('--nd <news-data 폴더>가 필요하다')
        sys.exit(run(nd))
    print(__doc__)
