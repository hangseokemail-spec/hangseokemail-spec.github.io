#!/usr/bin/env python3
"""노선도의 '바뀐 것'. 금융 앱에서 일어난 변화와 점검을 시간 순서로 모은다(12/25 석스님 "모든 변화는 이곳에 기록되어야 해. 점검 기록도 이곳에 남고").

모으는 곳
 1 core/map/inbox/*.json   바꾼 스레드가 직접 적은 알림(무엇을, 왜). 가장 중요하게 보인다
 2 깃허브 커밋             AI나 사람이 고친 것만(Co-Authored-By 꼬리말). 알림을 잊어도 여기서 잡힌다
 3 장부 wealth/bigview/view_log.jsonl   매크로 뷰의 바뀜
 4 장부 wealth/acct/log.jsonl           계좌별 추천이 새로 기록된 사실. 종목과 비중은 옮기지 않는다
 5 build.py가 알아챈 연결, 신호, 기준 숫자, 새 앱
모은 것은 장부 finance-map/state.json의 feed에 쌓이고 화면에는 최근 것이 나간다. 이 저장소는 공개이므로 내용을 적지 않는다.
"""
import datetime as dt, hashlib, json, os, re, subprocess, sys, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
KINDS = ('추천', '결정', '뷰', '로직', '화면', '자료', '감시', '고장', '고침', '점검')
KEEP, SHOW_DAYS, SMALL = 1500, 7, 200
# 금융 앱과 상관없거나 일감이 오간 자취뿐인 커밋
SKIP = re.compile(r'^(Merge|합침|B 실행기|B 결과|B 끝|계정 B|편지|전략실 편지|깨움|선점|노선도 다시 만들기|등록:|끝난 장부|이어받기|작업실|매일 윤문)|구구탑|우르릉|헌터|블록팡|오목|칠교|팔도|탐정|몽글|비트 팡|종이비행|게임|앨범|여행|점괘|Nova|꼬옥|디자인팀|수업|책방|README')
APP = [('acct', '자산관리사|계좌|약정|노후'), ('ports', '추천 ?포트|포트 v2|석스포트'), ('future', '매크로 뷰|큰 뷰|큰 그림|미래|침투율|변화에서 돈'), ('pb', '석스 ?콜|pb-'), ('fund', '저울|fund-'),
       ('regime', '시장 ?국면'), ('research', '글로벌 리서치|리포트|하루 1장'), ('radar', '레이더'), ('top100', 'TOP ?100'), ('guru', '구루|13F'), ('seoko', '석코노미'), ('ta', '타점'), ('chart', '차트 시그널|Picker|차트 계산'),
       ('etf', 'ETF'), ('wind', '풍향계|현황판'), ('stance', '대세|협의체'), ('criteria', '판단 기준'), ('alert', '매수·매도 알림|매매 알림'), ('brief', '브리프'), ('mem', '장기기억|뇌 기억'), ('evo', '진화|겨루기|자연선택|채점'),
       ('s_text', '회사 소식|글 카드|텔레그램|소화'), ('s_px', '시세|주가'), ('map', '노선도'), ('server', '집 PC|켜진 PC|실행기|서버|장부 작업|화면 문')]
SORT = [('점검', '점검 (지적|결과|반영)|점검을 마침'), ('고장', '멈춤|멈췄|고장'), ('고침', '고침|고쳤|바로잡|않게|막음|되돌림'), ('화면', '화면|칸|탭|글씨|글꼴|표지|아이패드|휴대폰|제목'), ('감시', '감시|상태|집 PC|켜진 PC|실행기|사본'), ('자료', '자료|수집|원천|시세')]


def app_of(t):
    head = t.split(':', 1)[0]
    for s in (head, t):   # 쌍점 앞에 적힌 앱 이름이 먼저다
        for i, r in APP:
            if re.search(r, s):
                return i


def sort_of(t, d='로직'):
    return next((k for k, r in SORT if re.search(r, t)), d)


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
    feed, got = st.setdefault('feed', []), set(st.setdefault('feed_seen', []))
    new = []

    def add(key, at, kind, i, what, why=None, by=None, res=None, big=False, live=None):
        k = hashlib.sha1(key.encode()).hexdigest()[:12]
        if k in got or not what:
            return
        got.add(k)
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
    feed += new
    feed.sort(key=lambda x: x['at'])
    del feed[:-KEEP]
    st['feed_seen'] = list(got) if len(got) < 6000 else [x['k'] for x in feed]
    lo = (now - dt.timedelta(days=SHOW_DAYS)).isoformat()
    small, out = 0, []
    for x in feed[::-1]:
        small += not x.get('big')
        if x['at'] >= lo and (x.get('big') or small <= SMALL):   # 큰 변화는 이레치를 모두, 작은 고침은 최근 것만
            out.append({k: v for k, v in x.items() if k != 'k'})
    return out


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
