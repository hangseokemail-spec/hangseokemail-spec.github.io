#!/usr/bin/env python3
"""노선도에 빠진 것이 없는지 따로 세는 점검(12/25 16:11 석스님 "절대 누락이 일어나지 않게").

만드는 쪽(feed.py, build.py)과 코드도 도는 곳도 나눈다. 만드는 일은 서버가 하고 이 점검은 깃허브가 돌린다(.github/workflows/map-watch.yml).
서버가 멈추거나 만드는 쪽이 잘못 걸러도 여기서 드러난다. 그래서 feed.py를 불러 쓰지 않는다.

세는 것(최근 사흘에 main에 새로 들어온 것, 깃 기록에서 직접)
  편지   금융팀, 전략실 편지함. 들어왔다가 지워진 것도 센다
  알림   core/map/inbox, 장부 finance-map/inbox
  고친 일  금융 폴더를 건드린 커밋. 제목이 아니라 파일 자리로 가린다. 장부에 올린 보고도 센다
  뷰, 추천  장부 view_log.jsonl, acct/log.jsonl
맞춰 보는 곳은 장부 finance-map/state.json의 영수증(feed_seen, notes, passed). 열쇠는 sha1(글) 앞 12자.

나오는 것
  --late 장부 finance-map/late.json   못 실은 것을 만드는 쪽에 건넨다. 다음 회차에 저절로 실린다
  --out  watch.json                   공개. 건수와 이미 공개된 제목만. 화면이 깃허브에서 바로 읽는다
  --letters 폴더                      늦음이 이어질 때 금융팀과 전략실에 보낼 편지. 한 번 생긴 일에 한 번
"""
import argparse, datetime as dt, hashlib, json, os, re, subprocess

KST = dt.timezone(dt.timedelta(hours=9))
DAYS, HAND, GRACE, STOP, TELL, REVIEW = 3, 12, 30, 35, 45, 30   # 며칠치, 건네기(분), 빠짐으로 셈(분), 멈춤(분), 편지(분), 설명 다시 보기(시간)
START = '2026-12-24T07:00+09:00'   # 노선도가 바뀐 것을 모으기 시작한 때. 그 앞은 세지 않는다
BOXES = ('finance', 'finance-apps', 'hq')
# 폴더로 가리는 금융 앱. 앞에 적힌 것이 먼저다
WHERE = [('ports', r'core/wealth/ports|core/wealth/break_rules'), ('alert', r'core/wealth/(trigger|cond|alert)'), ('acct', r'core/wealth/acct'), ('tech', r'tech/'), ('wealth', r'(core/)?wealth/(?!bigview)'), ('pb', r'(core/)?pb/'), ('fund', r'(core/)?fund/'), ('ta', r'ta/'), ('chart', r'chart/|core/model/'),
         ('radar', r'(core/)?radar/'), ('research', r'core/reports/|reports/|research/'), ('regime', r'(core/)?regime/'), ('stance', r'core/stance/|council/'), ('criteria', r'core/criteria/'), ('etf', r'core/etf/'),
         ('future', r'(core/)?future/|wealth/bigview/'), ('brief', r'(core/)?brief/'), ('seoko', r'(core/)?seokonomy/'), ('mem', r'(core/)?thesis/|frames/'), ('evo', r'core/(evo|contest)/'), ('s_earn', r'core/earnings/'),
         ('s_px', r'core/(data|series)/'), ('server', r'core/fresh/|core/ops/fresh_map'), ('map', r'map/|core/map/|finance-map/'), ('금융팀', r'core/share/|share/|interp/|stock/')]
OWN = re.compile(r'^(core/map/inbox/|core/signal/|core/share/lane/|finance-map/(out|state|todo|late|due)\.json|finance-map/apps/|core/runner/kick/)')   # 알림과 편지는 따로 세고, 만들어진 결과는 세지 않는다
MORE = []   # 저절로 생긴 칸(core/map/auto.py)의 폴더. count가 장부의 원본에서 채운다
CODE = re.compile(r'\.(py|js|mjs|css|html|yml)$')
WORDS = re.compile('자산관리사|계좌|추천 ?포트|석스 ?콜|저울|시장 ?국면|리포트|레이더|TOP ?100|구루|석코노미|타점|차트|ETF|풍향계|대세|협의체|브리프|장기기억|매크로|노선도|시세|주가|금융|어닝')
# 비공개 장부에서 온 제목은 이 거름을 지나야 한다. 걸리면 내용 없이 '올렸다'는 사실만 싣고 '가림'으로 센다
PRIVATE = re.compile(r'가족|아내|아이|자녀|학교|계좌|연금|퇴직|노후|보유|비중|몇 주|\d ?주\b|잔고|평단|매수가|금액|수익률|\d ?(만|억|천)? ?(원|달러)|\$ ?\d|비밀번호|비밀값|토큰|키 |API|석스님 개별|\b[A-Z]{1,5} ?\d|\b[A-Z]{2,5} \d')
key = lambda s: hashlib.sha1(s.encode()).hexdigest()[:12]   # noqa: E731


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def lines(p):
    try:
        with open(p, encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        return []


def git(root, *a):
    r = subprocess.run(['git', '-C', root, '-c', 'core.quotepath=off', *a], capture_output=True, text=True, errors='replace')
    if r.returncode:
        raise RuntimeError('git %s: %s' % (a[0], r.stderr.strip()[-200:]))
    return r.stdout


def when(t):
    return dt.datetime.fromisoformat(str(t).replace('Z', '+00:00')).astimezone(KST)


def stamp(d):
    return d.isoformat(timespec='minutes')


def log(root, since, *more):
    """[(번호, 때, 글, [(상태, 파일)])]. 합치는 커밋은 뺀다"""
    out = []
    for b in git(root, 'log', '--no-merges', '--no-renames', '--since=' + stamp(since), '--name-status', '--format=%x1e%H%x1f%cI%x1f%B%x1f', *more).split('\x1e')[1:]:
        sha, at, msg, fs = b.split('\x1f')
        out.append((sha, when(at), msg.strip(), [tuple(x.split('\t', 1)) for x in fs.strip().splitlines() if '\t' in x]))
    return out


def place(files):
    """건드린 파일 가운데 금융 폴더가 있으면 앱 이름표"""
    fs = [f for _, f in files if not OWN.match(f)]
    return next((i for i, r in WHERE + MORE for f in fs if re.match(r, f)), None)


def letters(hub, since):
    for sha, at, _, fs in log(hub, since, '--diff-filter=A', '--', *['core/signal/%s/inbox' % b for b in BOXES]):
        for _, f in fs:
            if re.match(r'\d{8}.*\.md$', os.path.basename(f)):
                yield 'm|%s/%s' % (f.split('/')[2], os.path.basename(f)), at, sha, f


def count(hub, ledger, now):
    """있어야 할 것 모두. [열쇠, main에 닿은 때, 갈래, 공개로 보일 글, 건네줄 줄, 영수증 확인]"""
    since, st = max(now - dt.timedelta(days=DAYS), when(START)), load(os.path.join(ledger, 'finance-map/state.json'), {}) or {}
    MORE[:] = [(n['id'], r'(core/)?%s/' % re.escape(str(n.get('url') or '').strip('/'))) for n in (load(os.path.join(ledger, 'finance-map/map.json'), {}) or {}).get('nodes') or [] if n.get('by') == 'auto' and re.fullmatch(r'/[\w-]+/', str(n.get('url') or ''))]
    seen, off, notes = set(st.get('feed_seen') or []), st.get('passed') or {}, set(st.get('notes') or [])
    L, names = [], set()

    def need(k, at, src, what, row, ok=None, veil=False):
        L.append(dict(key=k, at=at, src=src, what=what, row=row, veil=veil, ok=key(k) in seen if ok is None else ok))

    for k, at, sha, f in letters(hub, since):
        if k in names:
            continue
        names.add(k)
        box, name = k[2:].split('/', 1)
        if key(k) in seen:
            need(k, at, '편지', name, None)
            continue
        try:   # 지워졌어도 깃 기록에는 있다
            t = git(hub, 'show', '%s:%s' % (sha, f))[:3000]
        except RuntimeError:
            t = ''
        title = re.sub(r'\s*\((?:20\d\d-)?\d\d?[-/]\d\d?[^)]*\)\s*$', '', (re.search(r'^#+\s*(.+)$', t, re.M) or [0, name[14:-3].replace('-', ' ')])[1]).strip()
        by = (re.search(r'보낸 곳\s*[:：]\s*([^\n·]+)', t) or [0, ''])[1].strip()
        if box == 'hq' and key(k) in off and not WORDS.search(title + by):
            continue
        need(k, at, '편지', title, dict(kind='보고', what=title, by=by or None, big='급함: 즉시' in t))

    for root, src in ((hub, 'hub'), (ledger, 'ledger')):
        for sha, at, msg, fs in log(root, since):
            for s, f in fs:
                if s == 'A' and re.match(r'(core/map|finance-map)/inbox/.+\.json$', f):
                    b = ('장부/' if src == 'ledger' else '') + os.path.basename(f)
                    x = load(os.path.join(root, f))
                    need('n|' + b, at, '알림', b if src == 'hub' else '장부에 적은 알림', None, b in notes or (x is None and not os.path.exists(os.path.join(root, f))))
            i, t = place(fs), re.sub(r'\s*\(#\d+\)$', '', msg.split('\n')[0])
            if not i:
                continue
            made = re.search(r'\((서버|깃허브) |^금융 앱 노선도 20', t)
            hand = 'co-authored-by' in msg.lower() or (not made and any(CODE.search(f) and not OWN.match(f) for _, f in fs))
            if made or not hand:   # 정해진 시각에 도는 자동 저장은 변화가 아니다
                continue
            k = ('c|' if src == 'hub' else 'l|') + sha
            veil = src == 'ledger' and bool(i in ('acct', 'ports', 'alert') or PRIVATE.search(t))   # 노선도에는 보유, 비중, 가족 이야기를 옮기지 않는다
            if veil:
                t = '계좌 판단에 쓰는 기록을 비공개 장부에 올림'
            need(k, at, '고친 일' if src == 'hub' else '장부 보고', t if src == 'hub' else '비공개 장부에 올린 보고', dict(id=i, what=t, kind=None if src == 'hub' else '보고'), veil=veil)

    for r in lines(os.path.join(ledger, 'wealth/bigview/view_log.jsonl')):
        at = when(r['at'] if r.get('at') else '%sT12:00+09:00' % r.get('day'))
        if at >= since:
            need('v|%s|%s|%s|%s' % (r.get('day'), r.get('key'), r.get('from'), r.get('to')), at, '매크로 뷰', '매크로 뷰가 바뀐 기록', None)
    for t in sorted({str(r.get('logged'))[:16] for r in lines(os.path.join(ledger, 'wealth/acct/log.jsonl')) if r.get('logged')}):
        try:
            at = when(t + ':00+09:00')
        except ValueError:
            continue
        if at >= since:
            need('a|' + t, at, '추천', '계좌별 추천을 새로 기록한 일', None)
    return L


def main():
    a = argparse.ArgumentParser()
    for k in ('hub', 'ledger', 'out'):
        a.add_argument('--' + k, required=True)
    a.add_argument('--prev'); a.add_argument('--late'); a.add_argument('--letters'); a.add_argument('--now')
    a = a.parse_args()
    now = when(a.now) if a.now else dt.datetime.now(KST)
    age = lambda t: (now - t).total_seconds() / 60   # noqa: E731
    prev = load(a.prev, {}) if a.prev else {}
    out = load(os.path.join(a.ledger, 'finance-map/out.json'), {}) or {}
    built = when(out['built']) if out.get('built') else None
    srv = git(a.ledger, 'log', '-1', '--grep=서버 finance-map', '--format=%cI', '--', 'finance-map/out.json').strip()
    srv = when(srv) if srv else None

    L = count(a.hub, a.ledger, now)
    bad = [x for x in L if not x['ok']]
    miss = sorted([x for x in bad if age(x['at']) > GRACE], key=lambda x: x['at'])
    hand = [dict(key=x['key'], at=stamp(x['at']), **{k: v for k, v in x['row'].items() if v}) for x in bad if x['row'] and age(x['at']) > HAND]
    n = {}
    for x in L:
        n.setdefault(x['src'], [0, 0])
        n[x['src']][0] += 1
        n[x['src']][1] += x['ok']
    stop = built is None or age(built) > STOP
    off = srv is None or age(srv) > STOP
    wait = [when(x['pending']) for x in out.get('nodes') or [] if x.get('pending') and not x.get('fold')]
    review = dict(n=len(wait), since=stamp(min(wait))) if wait else None

    # 한 번 생긴 일에 편지 한 번. 풀리면 지워 다음에 다시 알린다
    told, L2 = dict((prev or {}).get('told') or {}), []
    def tell(k, on, title, body, rush):   # noqa: E306
        if not on:
            told.pop(k, None)
        elif k not in told:
            told[k] = stamp(now)
            L2.append((k, title, body, rush))
    tell('stop', off and (srv is None or age(srv) > TELL), '노선도 만들기가 멈춤', '서버의 노선도 만들기(finance-map)가 %s 뒤로 돌지 않았습니다. 그동안은 깃허브가 대신 만듭니다.\n\n할 일: 서버에서 이 작업을 막는 것(잠금을 쥔 작업, 디스크, 실행기)을 찾아 풀기.' % (srv.strftime('%m/%d %H:%M') if srv else '한 번도'), '즉시')
    # 점검이 쉬다 켜지거나 묵은 커밋이 한꺼번에 합쳐지면 처음 본 순간 이미 오래된 것이다. 건네준 것을 다음 회차가 실을 틈은 준다(12/31 09:03 헛편지 251건, 1/1 03:04 묵은 PR 1건)
    was = (prev or {}).get('first') or {}
    first = {key(x['key']): was.get(key(x['key'])) or stamp(now) for x in miss}
    old = [x for x in miss if age(x['at']) > TELL and age(when(first[key(x['key'])])) >= TELL - GRACE]
    tell('miss', old, '노선도에 아직 반영되지 않은 것 %d건' % len(old), '\n'.join('- %s %s: %s' % (x['at'].strftime('%m/%d %H:%M'), x['src'], x['what']) for x in old[:30]) + '\n\n할 일: 건네준 목록(장부 finance-map/late.json)으로도 실리지 않은 이유를 core/map/feed.py에서 찾아 고치기.', '즉시')
    slow = [x for x in out.get('nodes') or [] if x.get('pending') and not x.get('fold') and age(when(x['pending'])) > REVIEW * 60]
    day = 'review-' + now.strftime('%m%d')
    told = {k: v for k, v in told.items() if not k.startswith('review-') or k == day}
    if slow:
        tell(day, True, '코드가 바뀐 뒤 노선도 설명을 다시 보지 않은 칸 %d개' % len(slow), '\n'.join('- %s: %s부터' % (x['name'], when(x['pending']).strftime('%m/%d %H:%M')) for x in slow) + '\n\n설명은 바뀔 때마다 core/map/daily.py가 맞춥니다. 할 일: 장부 finance-map/daily.json에서 이 칸이 막힌 이유를 보고, 막힌 줄을 map.json에서 고친 뒤 checked에 때를 찍기.', '오늘 안')

    res = dict(at=stamp(now), built=out.get('built'), server=stamp(srv) if srv else None, stop=stop or None, off=off or None, n={k: dict(all=v[0], ok=v[1]) for k, v in n.items()},
               miss=[dict(at=stamp(x['at']), src=x['src'], what=x['what'][:140]) for x in miss[-60:]], missing=len(miss), veil=sum(x['veil'] for x in L), hand=len(hand), review=review, told=told, first=first)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    if a.late:
        was = {r['key']: r for r in ((load(a.late) or {}).get('rows') or [])}
        rows = {**{k: v for k, v in was.items() if str(v.get('at')) >= stamp(now - dt.timedelta(days=DAYS))}, **{r['key']: r for r in hand}}
        if rows != was:
            with open(a.late, 'w', encoding='utf-8') as f:
                json.dump(dict(at=stamp(now), why='core/map/watch.py가 찾은 빠진 것. feed.py가 읽어 싣는다', rows=sorted(rows.values(), key=lambda r: r['at'])), f, ensure_ascii=False, indent=1)
    if a.letters:
        for k, title, body, rush in L2:
            for box in ('finance', 'hq'):
                d = os.path.join(a.letters, 'core/signal', box, 'inbox')
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, '%s-노선도-점검-%s.md' % (now.strftime('%Y%m%d-%H%M'), {'stop': '멈춤', 'miss': '빠짐'}.get(k, '설명밀림'))), 'w', encoding='utf-8') as f:
                    f.write('# %s\n\n- 보낸 곳: 깃허브 노선도 점검(core/map/watch.py, 자동)\n- 받는 곳: %s\n- 급함: %s\n- 종류: 고장 알림\n\n%s\n' % (title, box, rush, body))
    print('셈', ' '.join('%s %d/%d' % (k, v[1], v[0]) for k, v in n.items()), '| 빠짐', len(miss), '건넴', len(hand), '가림', res['veil'], '| 만든 때', out.get('built'), '서버', srv and stamp(srv), '| 편지', [k for k, *_ in L2])
    if stop or miss:
        print('REBUILD')


if __name__ == '__main__':
    main()
