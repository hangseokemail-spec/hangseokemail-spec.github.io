#!/usr/bin/env python3
"""노선도의 '바뀐 것'. 금융 앱에서 일어난 변화와 점검을 시간 순서로 모은다(12/25 석스님 "모든 변화는 이곳에 기록되어야 해. 점검 기록도 이곳에 남고").

모으는 곳
 1 core/map/inbox/*.json   바꾼 스레드가 직접 적은 알림(무엇을, 왜). 가장 중요하게 보인다
 2 깃허브 커밋             AI나 사람이 고친 것만(Co-Authored-By 꼬리말). 알림을 잊어도 여기서 잡힌다
 3 장부 wealth/bigview/view_log.jsonl   매크로 뷰의 바뀜
 4 장부 wealth/acct/log.jsonl           계좌별 추천이 새로 기록된 사실. 종목과 비중은 옮기지 않는다
 5 build.py가 알아챈 연결, 신호, 기준 숫자, 새 앱
 6 금융팀과 전략실 편지함(core/signal)의 보고. 사람이 옮겨 적지 않아도 실린다
 7 장부 finance-map/late.json   따로 도는 점검(core/map/watch.py)이 찾아 준 빠진 것. 지워진 편지와 장부에 올린 보고가 여기로 온다
싣지 않기로 한 것도 이유와 함께 state.json의 passed에 남긴다. 점검은 '실림'과 '싣지 않음' 어디에도 없는 것을 빠진 것으로 본다.
모은 것은 장부 finance-map/state.json의 feed에 쌓이고 화면에는 최근 것이 나간다. 이 저장소는 공개이므로 내용을 적지 않는다.
"""
import datetime as dt, hashlib, json, os, re, subprocess, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
KINDS = ('보고', '추천', '결정', '뷰', '로직', '화면', '자료', '감시', '고장', '고침', '점검')
KEEP, SHOW_DAYS, SMALL = 4000, 7, 1200
BOX = {'finance': '금융팀', 'finance-apps': '금융팀', 'hq': '전략실'}   # 금융 보고가 모이는 편지함
# 금융 앱과 상관없거나 일감이 오간 자취뿐인 커밋
SKIP = re.compile(r'^(Merge|합침|B 실행기|B 결과|B 끝|계정 B|편지|전략실 편지|깨움|선점|노선도 다시 만들기|등록:|끝난 장부|이어받기|작업실|매일 윤문)|구구탑|우르릉|헌터|블록팡|오목|칠교|팔도|탐정|몽글|비트 팡|종이비행|게임|앨범|여행|점괘|Nova|꼬옥|디자인팀|수업|책방|README')
OTHER = re.compile(SKIP.pattern.split(')|', 1)[1] + r'|디자인|캐릭터|만화|발표|도시락|가족|학교|생기부|면접|작업실|정원|gemchat|game|gugutop|mongle|travel|album|kids|design')
# 이 낱말이 제목이나 보낸 곳에 있으면 다른 일과 섞여 있어도 싣는다. watch.py의 WORDS와 같아야 한다(다르면 여기서는 거르고 점검은 빠짐으로 세어 끝나지 않는다. 12/25 20:14)
FIN = re.compile('자산관리사|계좌|추천 ?포트|석스 ?콜|저울|시장 ?국면|리포트|레이더|TOP ?100|구루|석코노미|타점|차트|ETF|풍향계|대세|협의체|브리프|장기기억|매크로|노선도|시세|주가|금융|어닝')
APP = [('acct', '자산관리사|계좌|약정|노후'), ('ports', '추천 ?포트|포트 v2|석스포트'), ('future', '매크로 뷰|큰 뷰|큰 그림|미래|침투율|변화에서 돈'), ('pb', '석스 ?콜|pb-'), ('fund', '저울|fund-'),
       ('regime', '시장 ?국면'), ('research', '글로벌 리서치|리포트|하루 1장'), ('radar', '레이더'), ('top100', 'TOP ?100'), ('guru', '구루|13F'), ('seoko', '석코노미'), ('ta', '타점'), ('chart', '차트 시그널|Picker|차트 계산'),
       ('etf', 'ETF'), ('wind', '풍향계|현황판'), ('stance', '대세|협의체'), ('criteria', '판단 기준'), ('alert', '매수·매도 알림|매매 알림'), ('brief', '브리프'), ('mem', '장기기억|뇌 기억'), ('evo', '진화|겨루기|자연선택|채점'),
       ('s_text', '회사 소식|글 카드|텔레그램|소화'), ('s_px', '시세|주가'), ('map', '노선도'), ('server', '집 PC|켜진 PC|실행기|서버|장부 작업|화면 문')]
SORT = [('점검', '점검 (지적|결과|반영)|점검을 마침'), ('고장', '멈춤|멈췄|고장'), ('고침', '고침|고쳤|바로잡|않게|막음|되돌림'), ('화면', '화면|칸|탭|글씨|글꼴|표지|아이패드|휴대폰|제목'), ('감시', '감시|상태|집 PC|켜진 PC|실행기|사본'), ('자료', '자료|수집|원천|시세')]


# 첫 화면 '방금 바뀐 것'의 한 줄. 화면이 글을 자르지 않으므로 쓰는 쪽이 짧게 쓴다
LINE, LINE_FROM = 36, '20261229-0700'   # 글자 수, 이때부터의 알림은 반드시 지킨다
PLAIN = {'화면': '화면을 고쳤습니다.', '고침': '잘못된 곳을 고쳤습니다.', '자료': '자료 받는 방식을 바꿨습니다.', '로직': '계산하는 방식을 바꿨습니다.', '감시': '고장을 살피는 방식을 바꿨습니다.', '고장': '멈춘 곳이 생겼습니다.', '뷰': '매크로 뷰를 바꿨습니다.', '추천': '추천을 새로 기록했습니다.', '결정': '새로 정한 것이 있습니다.'}


def line(x, own=None):
    """한 줄. 쓴 사람이 적은 short, 짧은 첫 문장, 갈래만 말하는 문장 차례. 말줄임표로 자르지 않는다"""
    for t in (own, str(x.get('what') or '').strip() if x.get('kind') == '뷰' else re.split(r'(?<=다\.)\s', str(x.get('what') or '').strip())[0]):   # 뷰는 첫 문장만 떼면 바뀐 숫자가 빠진다
        if t and len(t) <= LINE:
            return t
    return '도는 시각을 바꿨습니다.' if str(x.get('what')).startswith('도는 시각:') else PLAIN.get(x.get('kind'), '바뀐 것이 있습니다.')


def inbox(*dirs):
    """알림 파일마다 (파일 이름, 알림들)"""
    for d in dirs:
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if n.endswith('.json'):
                try:
                    with open(os.path.join(d, n), encoding='utf-8') as f:
                        x = json.load(f)
                except (OSError, ValueError):
                    continue
                yield n, [y for y in (x if isinstance(x, list) else [x]) if isinstance(y, dict)]


def toolong(*dirs):
    """한 줄이 없거나 긴 알림. 점검은 첫 화면에 나오지 않아 세지 않는다"""
    return ['%s: %s' % (n, ('short가 %d자입니다. %d자까지 씁니다' % (len(y['short']), LINE)) if y.get('short') else 'short(한 줄, %d자까지)가 없습니다' % LINE)
            for n, v in inbox(*dirs) if n >= LINE_FROM for y in v if y.get('kind') != '점검' and len(y.get('short') or y.get('what') or '') > LINE]


def app_of(t):
    head = t.split(':', 1)[0]
    for s in (head, t):   # 쌍점 앞에 적힌 앱 이름이 먼저다
        for i, r in APP:
            if re.search(r, s):
                return i


def sort_of(t, d='로직'):
    return next((k for k, r in SORT if re.search(r, t)), d)


def other(what, by):
    """전략실 편지가 금융이 아닌 것이 분명한가"""
    t = '%s %s' % (what or '', by or '')
    return bool(not app_of(what or '') and OTHER.search(t) and not FIN.search(t))


def head_of(p):
    """편지 한 장에서 (제목, 보낸 곳, 급함)"""
    with open(p, encoding='utf-8', errors='replace') as f:
        t = f.read(3000)
    m = re.search(r'^#+\s*(.+)$', t, re.M)
    pick = lambda k: (re.search(k + r'\s*[:：]\s*([^\n·]+)', t) or [None, ''])[1].strip()   # noqa: E731
    w = re.sub(r'\s*\((?:20\d\d-)?\d\d?[-/]\d\d?[^)]*\)\s*$', '', m[1]) if m else os.path.basename(p)[14:-3].replace('-', ' ')
    return w.strip(), pick('보낸 곳'), pick('급함')


def letters(hub):
    """편지함에 있는 편지 (열쇠, 때, 편지함, 제목, 보낸 곳, 급함)"""
    for b in BOX:
        d = os.path.join(hub, 'core/signal', b, 'inbox')
        for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            m = re.match(r'(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)', n)
            if n.endswith('.md') and re.match(r'\d{8}', n):   # 날짜로 시작하지 않는 것은 편지함 안내문
                yield 'm|%s/%s' % (b, n), '%s-%s-%sT%s:%s+09:00' % m.groups() if m else None, b, *head_of(os.path.join(d, n))


def rows(p):
    try:
        with open(p, encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]
    except (OSError, ValueError):
        return []


def kst(t):
    return dt.datetime.fromisoformat(str(t).replace('Z', '+00:00')).astimezone(KST).isoformat(timespec='minutes')


def commits(root, repo, since, most=4):
    """(번호, 때, 글) 목록. 사본에 기록이 다 있으면 git으로, 하나뿐이면 깃허브에 묻는다. 못 들으면 None"""
    run = lambda *a: subprocess.run(['git', '-C', root, *a], capture_output=True, text=True).stdout   # noqa: E731
    if run('rev-parse', '--is-shallow-repository').strip() == 'false':
        return [tuple(x.strip('\n').split('\x1f')) for x in run('log', '--since=' + since, '--format=%H%x1f%cI%x1f%B%x1e').split('\x1e') if x.strip()]
    out = []
    try:
        for n in range(1, most + 1):
            u = 'https://api.github.com/repos/hangseokemail-spec/%s/commits?per_page=100&page=%d&since=%s' % (repo, n, dt.datetime.fromisoformat(since).astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'finance-map'}), timeout=8) as o:
                z = json.load(o)
            out += [(c['sha'], c['commit']['committer']['date'], c['commit']['message']) for c in z]
            if len(z) < 100:
                break
    except (OSError, ValueError, LookupError, TypeError) as x:
        print(' 커밋을 듣지 못함', repo, x)
        return None
    return out


def collect(hub, ledger, repos, st, hist, now):
    feed, got, off = st.setdefault('feed', []), set(st.setdefault('feed_seen', [])), st.setdefault('passed', {})
    new, at0 = [], now.isoformat(timespec='minutes')

    def leave(key, why):   # 싣지 않기로 한 것
        k = hashlib.sha1(key.encode()).hexdigest()[:12]
        if k not in got:
            off.setdefault(k, [at0, why])

    def add(key, at, kind, i, what, why=None, by=None, res=None, big=False, live=None):
        k = hashlib.sha1(key.encode()).hexdigest()[:12]
        if k in got or not what:
            return
        got.add(k)
        off.pop(k, None)
        x = dict(k=k, at=at, kind=kind, id=i, what=str(what).strip(), why=why, by=by, res=res, big=big or None, off=True if live is False else None)
        new.append({a: b for a, b in x.items() if b})

    # 알림과 build.py가 알아챈 것
    for h in hist:
        if h.get('kind') == '코드':   # 같은 일이 커밋으로 들어온다
            continue
        k = h.get('sort') if h.get('sort') in KINDS else sort_of(h.get('what') or '') if h['kind'] == '알림' and re.search('화면|고침', h.get('what') or '') else '로직'
        add('h|%s|%s|%s' % (h['kind'], h.get('id'), h.get('what')), h.get('when') or h['at'], k, h.get('id'), h.get('what'), h.get('why'), h.get('by') or (None if h['kind'] == '알림' else '노선도가 알아챔'), h.get('res'), True, h.get('live'))

    # 커밋
    seen = st.setdefault('feed_head', {})
    for name, root, repo, fix in [('hub', hub, 'hangseokemail-spec.github.io', None)] + [(r, repos.get(r), r, i) for r, i in (('top100', 'top100'), ('guru13f', 'guru'))]:
        head = subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip() if root else ''
        s = seen.get(name) or {}
        if not head or s.get('head') == head:
            continue
        cs = commits(root, repo, s.get('at') or (now - dt.timedelta(hours=30)).isoformat(timespec='seconds'), 4 if s else 15)
        if cs is None:
            continue
        for sha, at, msg in cs:
            t = re.sub(r'\s*\(#\d+\)$', '', msg.split('\n')[0].strip())
            i = fix or app_of(t)
            if 'co-authored-by' in msg.lower() and i and not SKIP.search(t):
                add('c|' + sha, kst(at), sort_of(t), i, t)
            elif 'co-authored-by' in msg.lower():
                leave('c|' + sha, '금융이 아닌 일' if SKIP.search(t) else '앱을 알 수 없음')
        seen[name] = dict(head=head, at=(now - dt.timedelta(minutes=30)).isoformat(timespec='seconds'))   # 늦게 합쳐진 커밋을 놓치지 않게 겹쳐 본다

    # 매크로 뷰
    for r in rows(os.path.join(ledger, 'wealth/bigview/view_log.jsonl')):
        ax = view_name(ledger, r.get('key'))
        add('v|%s|%s|%s|%s' % (r.get('day'), r.get('key'), r.get('from'), r.get('to')), r.get('at') or '%sT12:00+09:00' % r.get('day'), '뷰', 'future', '%s: %s → %s' % (ax, pct(r.get('from')), pct(r.get('to'))), ' '.join(x for x in (r.get('why'), r.get('src') and '본 것: %s' % (r['src'].get('from') if isinstance(r['src'], dict) else r['src'])) if x), r.get('by'), None, True)

    # 추천. 사실만 적는다
    g = {}
    for r in rows(os.path.join(ledger, 'wealth/acct/log.jsonl')):
        g.setdefault(str(r.get('logged'))[:16], []).append(r)
    for t, v in g.items():
        try:
            add('a|' + t, kst(v[0]['logged']), '추천', 'acct', '계좌별 추천 %d건을 새로 기록함' % len(v), None, None, None, True)
        except ValueError:
            pass
    # 편지. 금융이 아닌 것이 분명할 때만 빼고, 모르겠으면 싣는다
    for key, at, box, what, who, rush in letters(hub):
        i = app_of(what)
        if box == 'hq' and other(what, who):
            leave(key, '금융이 아닌 일')
            continue
        add(key, min(at or at0, at0), '보고', i or BOX[box], what, None, who or None, None, rush.startswith('즉시'))

    # 따로 도는 점검이 찾아 준 것
    for r in load_late(ledger):
        if r['key'].startswith('m|hq/') and other(r.get('what'), r.get('by')):
            leave(r['key'], '금융이 아닌 일')
            continue
        add(r['key'], r.get('at') or at0, r.get('kind') if r.get('kind') in KINDS else sort_of(r.get('what') or ''), r.get('id') or app_of(r.get('what') or '') or '금융팀', r.get('what'), None, r.get('by'), None, bool(r.get('big')))
    feed += new
    feed.sort(key=lambda x: x['at'])
    del feed[:-KEEP]
    st['feed_seen'] = list(got) if len(got) < 12000 else [x['k'] for x in feed]
    old = (now - dt.timedelta(days=10)).isoformat()
    st['passed'] = {k: v for k, v in off.items() if v[0] >= old}
    lo = (now - dt.timedelta(days=SHOW_DAYS)).isoformat()
    small, out, twin = 0, [], {}
    own = {y.get('what'): y.get('short') for _, v in inbox(os.path.join(hub, 'core/map/inbox'), os.path.join(ledger, 'finance-map/inbox')) for y in v if y.get('short')}
    for x in feed[::-1]:
        if x['kind'] == '보고':   # 같은 날 같은 제목은 한 줄에 몇 건인지로
            y = twin.get((x['at'][:10], x['what']))
            if y:
                y['n'] = y.get('n', 1) + 1
                continue
        small += not x.get('big')
        if x['at'] >= lo and (x.get('big') or small <= SMALL):   # 큰 변화는 이레치를 모두, 작은 고침은 최근 것만
            out.append({k: v for k, v in x.items() if k != 'k'})
            if x.get('big') and x['kind'] not in ('보고', '점검'):
                out[-1]['line'] = line(x, own.get(x['what']))
            if x['kind'] == '보고':
                twin[x['at'][:10], x['what']] = out[-1]
    return out


def load_late(ledger):
    try:
        with open(os.path.join(ledger, 'finance-map/late.json'), encoding='utf-8') as f:
            return [r for r in json.load(f)['rows'] if r.get('key')]
    except (OSError, ValueError, LookupError, TypeError):
        return []


def pct(v):
    return '없음' if v is None else '%d%%' % round(v * 100) if isinstance(v, float) and v <= 1 else '%s%%' % v if isinstance(v, (int, float)) else str(v)


def view_name(ledger, key):
    a, _, p = str(key).partition('#')
    try:
        with open(os.path.join(ledger, 'wealth/bigview/view.json'), encoding='utf-8') as f:
            x = next(x for x in json.load(f)['axes'] if x['id'] == a)
        q = next((y for y in x['parts'] if y['id'] == p), None)
        return '%s. %s' % (x['name'], q['claim']) if q else x['name']
    except (OSError, ValueError, LookupError, StopIteration, TypeError):
        return str(key)


if __name__ == '__main__':   # 올리기 전 검사: python3 core/map/feed.py [장부 폴더]
    bad = toolong(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inbox'), *(os.path.join(p, 'finance-map/inbox') for p in sys.argv[1:]))
    print('\n'.join(bad) or '알림의 한 줄이 모두 %d자 안입니다.' % LINE)
    sys.exit(bool(bad))
