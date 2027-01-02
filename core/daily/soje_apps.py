#!/usr/bin/env python3
"""소재함에서 세 앱(실적 레이더, 기업 TOP100, Seoks Call)으로 가는 길. AI를 부르지 않는다(1/2 06:17 석스님 "소재가 저기로 가는 길은 듀엣 시켜").

  python3 soje_apps.py <장부> [--hub <허브>] [--put <서버 자료 폴더>]     daily/소화/세앱.json을 만들고, 자료 폴더의 daily/soje.json에 놓는다
  python3 soje_apps.py <장부> drop soje-2027-01-01-3 ...                 틀린 소재를 거둔다. 다시 만들어도 돌아오지 않는다
소재 내용은 비공개다(core/data/POOL.md). 장부와 잠금 서버에만 두고, 화면은 로그인한 기기에서만 /api/radar/soje로 읽는다. 공개 파일에는 digest.py의 share()가 내는 건수뿐이다.
대부분 원문을 확인하지 못한 남의 말이라 「사실」은 원문을 읽은 일어난 일에만 붙인다. 매매 값과 판단에는 쓰지 않는다."""
import contextlib, datetime as dt, glob, json, os, re, sys, tempfile

KST = dt.timezone(dt.timedelta(hours=9))
DIR, OUT = 'daily/소화', 'daily/소화/세앱.json'
APPS = ('radar', 'top100', 'tech')
TO = (('레이더', 'radar'), ('기업 TOP', 'top100'), ('지금 사?', 'tech'), ('Seoks Call', 'tech'))      # 소화가 적는 이름에 이 말이 있으면 그 앱. 이름이 바뀌어도(TOP150, Seoks Call) 지난 날 것까지 읽는다
DAYS, MOST, SAME = 21, 6, .6      # 며칠 것까지(info.py의 소재와 같음), 회사마다 몇 줄, 제목이 이만큼 겹치면 같은 소식(1/2에 잰 것: 같은 소식 일곱 쌍은 0.71 위, 다른 소식은 0.35 아래)
WORD = re.compile(r'석스|우리 ?반|수행평가|생기부|학번|평단|내 계좌|학부모')      # 소화가 놓친 개인 이야기. 하나라도 있으면 소재를 통째로 뺀다
LINK = re.compile(r'https?://(?!(?:www\.)?t\.me/[^/]+/?$)[^\s/?#@]+\.[^\s/?#@]+/[^\s]')      # 그 글로 바로 가는 주소만. 텔레그램 방의 첫 화면은 출처가 아니다
load = lambda p: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None      # noqa: E731
flat = lambda s: re.sub(r'\s+', '', str(s or ''))                                        # noqa: E731
sym = lambda t: str(t or '').strip().upper().replace('.', '-')                           # noqa: E731


def put(p, obj):
    t = f'{p}.{os.getpid()}.tmp'
    with open(t, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(t, p)


def secret(p):
    """비공개 글을 쓸 자리가 공개 저장소 안이면 쓰기 전에 멈춘다. 가판대 목록이 있는 곳이 허브다"""
    q = os.path.realpath(p)
    while True:
        if os.path.exists(os.path.join(q, 'projects.json')):
            sys.exit('공개 저장소 안에는 쓰지 않습니다: ' + p)
        if os.path.dirname(q) == q:
            return p
        q = os.path.dirname(q)


@contextlib.contextmanager
def alone():
    """밤 작업과 거두기가 겹쳐도 거둔 번호가 서로 덮이지 않게 한 번에 하나만"""
    with open(os.path.join(tempfile.gettempdir(), f'soje_apps.{os.getuid() if hasattr(os, "getuid") else 0}.lock'), 'w') as f:
        try:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        except ImportError:      # 윈도우에는 없다
            pass
        yield


def pairs(s):
    s = re.sub(r'[^가-힣A-Za-z0-9]', '', s).lower()
    return {s[i:i + 2] for i in range(len(s) - 1)}


def alike(a, b):
    return len(pairs(a) & pairs(b)) / max(1, min(len(pairs(a)), len(pairs(b)))) >= SAME


def mine(x, memos):
    """석스님의 말이나 개인 이야기가 섞였나. 메모는 그날 것 모두와 견준다(다른 소재로 번졌을 수 있다)"""
    t = json.dumps({k: v for k, v in x.items() if k != 'urls'}, ensure_ascii=False)
    return bool(WORD.search(t)) or any(m[i:i + 12] in flat(t) for m in memos for i in range(max(1, len(m) - 11)) if len(m) >= 4)


def label(x, shaky):
    """사실과 그 밖을 가른다. 다른 눈이 단계를 짚었으면 의견으로 내린다"""
    if shaky or x.get('stage') not in ('일어난 일', '발표한 계획', '보도(확인 전)'):
        return '의견'
    return {'일어난 일': '사실', '발표한 계획': '계획'}.get(x['stage'], '확인 전') if x.get('source') == '원문 읽음' and not x.get('check') else '확인 전'


def lines(day, x, know, today):
    """소재 하나 > [(회사 기호, 한 줄)]. 적어 둔 칸만 옮긴다. 원문 구절, 숫자 목록, 말한 사람은 두고 간다"""
    eye = [str(e.get('at') or '') for e in x.get('eye') or []]
    if any(re.match(r'(title|what)\b', a) for a in eye):
        return []
    hit = lambda k: {int(n) for a in eye for n in re.findall(k + r'\[(\d+)\]', a)}      # noqa: E731
    bad, late, F = hit('firms'), hit('when'), x.get('firms') or []
    nums = lambda s: set(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d)', '', str(s or ''))))      # noqa: E731
    lost = nums(x['check']) if '못 찾은' in str(x.get('check')) else set()      # 원문에 없는 숫자가 든 글은 제목이든 일정이든 옮기지 않는다
    if lost & nums(x['title']):
        return []
    out = []
    for i, f in enumerate(F):
        t, how = sym(f.get('ticker')) or know['name'].get(str(f.get('name') or '').strip(), ''), str(f.get('how') or '').strip()
        if i in bad or t not in know['all'] or not how or lost & nums(how) or any(t == s for s, _ in out):
            continue
        names = {n for n in (f.get('name'), know['all'][t], t) if n and len(n) > 1}
        nxt = [{'d': w['date'], 't': w['what']} for j, w in enumerate(x.get('when') or []) if j not in late and re.fullmatch(r'20\d\d-\d\d-\d\d', str(w.get('date'))) and w['date'] >= today and not lost & nums(w.get('what')) and (len(F) == 1 or any(n in str(w.get('what')) for n in names))]
        u = next((u for u in x.get('urls') or [] if LINK.match(u)), '')
        out.append((t, {'id': f'soje-{day}-{x["id"]}', 'day': day, 'k': label(x, 'stage' in eye), 'h': x['title'], 't': how + '.' * how.endswith('다'), 'u': u, 'next': nxt[:2]}))
    return out


def build(led, know, old=None, now=None):
    now = now or dt.datetime.now(KST)
    cut, by, log = set((old or {}).get('cut') or []), {a: {} for a in APPS}, {'본 소재': 0, '개인 이야기라 뺌': 0, '거둔 것': 0}
    first = str(now.date() - dt.timedelta(days=DAYS))
    for p in sorted(glob.glob(os.path.join(led, DIR, '20??-??-??.apps.json')), reverse=True):      # 새 날부터. 같은 소식은 새것이 남는다
        day, d, full = os.path.basename(p)[:10], load(p), load(p.replace('.apps.json', '.json'))
        if day < first or not full or not d.get('done'):      # 원본과 맞춰 볼 수 없으면 내보내지 않는다
            continue
        memos = [flat(x.get('thought')) for x in full['items'].values() if x.get('thought')]
        ok = {x['id'] for x in d['items']}      # 소화가 앱에 내도 된다고 한 것만. 내용과 잘못 짚은 표시는 늘 원본에서 읽는다
        for x in sorted((x for x in full['items'].values() if x['id'] in ok), key=lambda x: -int(x['id'])):
            to = {a for g in x.get('go') or [] for w, a in TO if w in g}
            if not to or x.get('source') == '못 읽음':
                continue
            log['본 소재'] += 1
            if x.get('private') is not False or mine({k: v for k, v in x.items() if k not in ('thought', 'ask', 'why')}, memos):
                log['개인 이야기라 뺌'] += 1
                continue
            if f'soje-{day}-{x["id"]}' in cut:
                log['거둔 것'] += 1
                continue
            for t, r in lines(day, x, know, str(now.date())):
                for a in to:
                    L = by[a].setdefault(t, [])
                    if len(L) < MOST and not any(alike(r['h'], o['h']) or (r['u'] and r['u'] == o['u'] and flat(r['t']) == flat(o['t'])) for o in L):
                        L.append(r)
    log.update({a: f'{len(v)}곳 {sum(map(len, v.values()))}줄' for a, v in by.items()})
    return {'v': 1, 'at': now.isoformat(timespec='seconds'), 'use': '비공개. 로그인한 기기에만. 매매 값과 판단에 쓰지 않는다', 'cut': sorted(cut), 'by': by}, log


def firms(hub):
    """우리 화면이 있는 회사만. 기호와 한글 이름"""
    R = load(os.path.join(hub, 'tech/data/index.json'))['rows']
    return {'all': {sym(r[0]): r[1] for r in R}, 'name': {r[1]: sym(r[0]) for r in R}}


_c = {}


def get(path, app, t):
    """잠금 서버가 부른다. 한 앱, 한 회사의 줄만. 파일이 바뀐 때만 다시 읽는다"""
    m = os.stat(path).st_mtime_ns
    if _c.get('m') != (path, m):
        _c.update(d=load(path)['by'], m=(path, m))
    return (_c['d'].get(app) or {}).get(sym(t)) or []


def main(a):
    led, out = a[0], os.path.join(a[0], OUT)
    opt = lambda k, v=None: a[a.index(k) + 1] if k in a else v      # noqa: E731
    hub = opt('--hub', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    for p in filter(None, (led, opt('--put'))):
        secret(p)
    with alone():
        work(a, led, out, hub, opt('--put'))


def work(a, led, out, hub, to):
    old = load(out)
    if 'drop' in a:
        ids = [i for i in a[a.index('drop') + 1:] if i.startswith('soje-')]
        if not ids:
            sys.exit('거둘 번호가 없음(soje-날짜-번호)')
        old = {'cut': sorted({*((old or {}).get('cut') or []), *ids})}
    new, log = build(led, firms(hub), old)
    if not old or any(old.get(k) != new[k] for k in ('by', 'cut')):
        put(out, new)
    if to:
        d = os.path.join(to, 'daily')
        os.makedirs(d, exist_ok=True)
        put(os.path.join(d, 'soje.json'), load(out))
    print('소재함에서 세 앱으로:', ', '.join(f'{k} {v}' for k, v in log.items()))


if __name__ == '__main__':
    main(sys.argv[1:])
