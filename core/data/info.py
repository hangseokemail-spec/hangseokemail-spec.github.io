#!/usr/bin/env python3
"""정보 창구: 금융 앱이 만든 정보를 찾고, 목록을 만들고, 앱이 규칙을 지키는지 본다. AI를 부르지 않는다. 까닭과 꼴은 core/data/POOL.md.
  python3 core/data/info.py find --firm NVDA [--topic 반도체] [--since 2027-01-01] [--kind 기사] [--ledger <장부>] [--limit 10]
  python3 core/data/info.py index [--ledger <장부>]   목록을 다시 만든다. 장부를 주면 비공개 목록은 장부에만 쓴다
  python3 core/data/info.py check                     가판대의 금융 앱이 창구를 쓰는지. 걸리면 끝 코드 1
  python3 core/data/info.py done 낱말 [낱말 ...] --ledger <장부>   연산을 쓰기 전에: 이미 한 일, 안 된 일, 있는 자료를 한 번에. 낱말이 모두 든 것만 나온다
  python3 core/data/info.py log '{"무엇":…,"결과":…,"왜":…,"자리":…,"된것":false}' --ledger <장부>   해 본 일 한 줄. 안 된 것도 이유와 함께. 매매 시험은 시험장부.py add로
  python3 core/data/info.py test"""
import argparse, datetime as dt, glob, json, os, re, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KST = dt.timezone(dt.timedelta(hours=9))
LIFE = {'기사': 30, '리서치': 60, '실적': 120, '주가 자리': 4, '회사 기록': 7, '변화': 90, '소재': 21}   # 종류마다 며칠까지 새것으로 치나. 없는 종류는 30일
MIN = 20      # 채점이 이보다 적은 눈에는 순위를 매기지 않는다
SPARE = 5     # 다섯 자리에 한 자리는 채점이 적은 눈의 몫
SIDES = ('up', 'down', 'mixed')
CALL = re.compile(r'fromDaily(?:\?\.)?\(|info\.find\(')   # 창구를 부르는 줄
SKIP = ('soje.json',)   # 건수만 든 파일이라 정보가 아니다


def load(*p):
    p = os.path.join(*p)
    if not os.path.exists(p):
        return None
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def today():
    return dt.datetime.now(KST).date().isoformat()


def plus(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def sectors(hub):
    """기호 > 업종. 회사 표에 없으면 빈다"""
    d = load(hub, 'core/data/companies/us_profile.json') or {'cols': [], 'rows': []}
    c = {k: i for i, k in enumerate(d['cols'])}
    return {r[c['t']]: [x for x in (r[c['sector']], r[c['industry_ko']]) if x] for r in d['rows']} if c else {}


def side(x, firm=None):
    """판단의 쪽. 앱이 적은 것만 쓴다. 회사마다 쪽이 다르면 {기호: 쪽}으로 적혀 있고, 회사를 묻지 않으면 섞인 것은 mixed다"""
    s = x.get('side')
    if isinstance(s, dict):
        all_ = {v for v in s.values() if v in SIDES}
        s = s.get(firm) if firm else (all_.pop() if len(all_) == 1 else 'mixed' if all_ else None)
    return s if s in SIDES else None


def kick(hub):
    """레이더 kick: 변화 하나가 여러 회사에 미친 영향. 이기는 쪽과 지는 쪽, 반대 근거가 이미 나뉘어 있어 그대로 옮긴다"""
    d, out = load(hub, 'radar/kick.json') or {}, []
    for c in d.get('changes') or []:
        if c.get('secret') or c.get('pub') is False:
            continue
        win, lose = ({x['t'] for x in c.get(k) or []} for k in ('win', 'lose'))
        who = {t: 'mixed' if t in win & lose else 'up' if t in win else 'down' for t in win | lose}
        out.append({'id': f"kick-{c['id']}-{c['date']}", 'day': c['date'], 'kind': '변화', 'h': c['title'], 'firms': sorted(set(who) | set(c.get('say') or [])), 'topic': [c['tag']] if c.get('tag') else [],
                    'facts': [], 'view': c.get('so') or '', 'against': c.get('against') or '', 'side': who, 'by': '레이더 kick', 'next': []})
    return {'app': 'kick', 'name': '실적 레이더 kick', 'at': d.get('asof') or '', 'url': '/radar/', 'items': out}


def soje(ledger):
    """소재함에서 읽은 것(비공개). 확인 전인 소재라 사실이 아니라 판단 칸에 둔다"""
    out = []
    for p in sorted(glob.glob(os.path.join(ledger, 'daily/소화', '20*.apps.json')))[-LIFE['소재']:]:
        d = load(p)
        for x in d.get('items') or []:
            out.append({'id': f"soje-{d['day']}-{x['id']}", 'day': d['day'], 'kind': '소재', 'h': x['title'], 'firms': sorted({f['ticker'] for f in x.get('firms') or [] if f.get('ticker')}),
                        'facts': [], 'view': x.get('what') or '', 'by': '소재함', 'next': []})
    return {'app': 'soje', 'name': '소재함', 'at': max((x['day'] for x in out), default=''), 'url': '', 'items': out}


def files(hub, ledger=None):
    """앱마다 낸 파일 [(내용, 비공개인가)]. 파일을 여는 곳은 여기 하나다"""
    out = [(load(p), False) for p in sorted(glob.glob(os.path.join(hub, 'core/data/apps', '*.json'))) if os.path.basename(p) not in SKIP] + [(kick(hub), False)]
    if ledger:
        out += [(load(p), True) for p in sorted(glob.glob(os.path.join(ledger, 'pool', '*.json'))) if os.path.basename(p) != 'index.json'] + [(soje(ledger), True)]
    return [(d, s) for d, s in out if d and d.get('items') is not None]


def day(v):
    try:
        return bool(re.fullmatch(r'20\d\d-\d\d-\d\d', v) and dt.date.fromisoformat(v))
    except (TypeError, ValueError):
        return False


def faults(x, secret=False):
    """정보 한 건의 잘못. 하나라도 있으면 창구에 나오지 않는다"""
    if not isinstance(x, dict):
        return ['정보가 아님']
    bad = [f'{k}가 없음' for k in ('id', 'kind', 'h') if not isinstance(x.get(k), str) or not x[k]]
    bad += [f'{k}의 날짜가 틀림' for k in ('day', 'until') if (k == 'day' or x.get(k)) and not day(x.get(k))]
    bad += [f'{k}가 목록이 아님' for k in ('facts', 'firms', 'topic', 'next', 'from') if not isinstance(x.get(k) or [], list)]
    bad += [f'{k} 안에 글자가 아닌 것' for k in ('firms', 'topic', 'from') if isinstance(x.get(k), list) and any(not isinstance(i, str) for i in x[k])]
    bad += [f'{k}가 글자가 아님' for k in ('by', 'view', 'against') if not isinstance(x.get(k) or '', str)]
    bad += ['볼 날의 꼴이 틀림'] if isinstance(x.get('next'), list) and any(not isinstance(n, dict) or not isinstance(n.get('firms') or [], list) for n in x['next']) else []
    if bad:
        return bad
    for f in x.get('facts') or []:
        if not isinstance(f, dict) or not isinstance(f.get('id'), str) or not f['id'] or not f.get('t'):
            bad.append('번호나 문장이 빈 사실')
        elif not isinstance(f.get('firms') or [], list) or not isinstance(f.get('num') or {}, dict):
            bad.append(f"꼴이 틀린 사실 {f['id']}")
        elif not isinstance(f.get('src'), list) or not any(isinstance(s, dict) and re.match(r'https?://[^\s/?#]+\.[^\s/?#]+', str(s.get('u'))) for s in f['src']):
            bad.append(f"출처가 없는 사실 {f['id']}")
    if not secret and any(y.get('secret') or y.get('pub') is False for y in [x, *(x.get('facts') or []), *(x.get('next') or [])] if isinstance(y, dict)):
        bad.append('비공개 정보가 공개 자리에 있음')
    return bad


def offs(d):
    """거둔 번호. 꼴이 틀려도 거두라는 뜻은 살린다. 꼴은 check가 잡는다"""
    return {i for k in ('off', 'cut') for L in [d.get(k) or []] for v in (L if isinstance(L, list) else [L]) for i in [v.get('id') if isinstance(v, dict) else v] if isinstance(i, str)}


def ids(x):
    return [x['id'], *(f['id'] for f in x.get('facts') or [])]


def rows(D, hub, now=None):
    """낸 정보를 한 줄기로. 거둔 것과, 거둔 것을 가져다 쓴 것(from)은 몇 다리를 건넜어도 빠진다. (남은 것, 그 때문에 빠진 것)"""
    now, sec, good, fix = now or today(), sectors(hub), [], []
    gone = {i for d, _ in D for i in offs(d)}
    # 꼴이 틀려 안 나오는 정보도 다리가 된다. 그래서 꼴을 보기 전에 먼저 퍼뜨린다
    raw = [(x, d['app'], s) for d, s in D for x in d['items'] if isinstance(x, dict) and isinstance(x.get('id'), str)]
    arr = lambda x, k: x[k] if isinstance(x.get(k), list) else []
    own = lambda x: {x['id'], *(f['id'] for f in arr(x, 'facts') if isinstance(f, dict) and isinstance(f.get('id'), str))}
    use = lambda x: {i for i in arr(x, 'from') if isinstance(i, str)}
    gone |= {i for x, _, _ in raw if x['id'] in gone for i in own(x)}
    while hit := [(x, a, s) for x, a, s in raw if x['id'] not in gone and gone & use(x)]:
        fix += [{'id': x['id'], 'app': a, 'from': sorted(gone & use(x)), 'secret': s} for x, a, s in hit]
        gone |= {i for x, _, _ in hit for i in own(x)}
    for d, secret in D:
        for x in d['items']:
            if faults(x, secret) or x['id'] in gone:
                continue
            name = d.get('name') or d['app']
            good.append({**x, 'app': d['app'], 'name': name, 'url': d.get('url') or '', 'facts': [f for f in x.get('facts') or [] if f['id'] not in gone], 'firms': x.get('firms') or [], 'view': x.get('view') or '',
                         'topic': x.get('topic') or sorted({s for t in x.get('firms') or [] for s in sec.get(t, [])}), 'until': x.get('until') or plus(x['day'], LIFE.get(x['kind'], 30)),
                         'by': x.get('by') or f"{name} {x['kind']}", 'secret': secret})
    return [{**x, 'old': x['until'] < now} for x in good], fix


def score(ledger):
    """이미 있는 채점 결과를 눈마다 [채점, 맞음]으로 센다. 새로 채점하지 않는다. 늦음과 자료 없음은 세지 않는다"""
    out = {}
    for p, by, key, yes, no in (('daily/견줌.jsonl', 'Seoks Daily 기사', 'got', '맞음', '끊어짐'), ('future/kick/score.jsonl', '레이더 kick', 'done', '맞음', '틀림')):
        p = os.path.join(ledger, p)
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                got = [json.loads(s).get(key) for s in f if s.strip()]
            out[by] = [got.count(yes) + got.count(no), got.count(yes)]
    return {k: v for k, v in out.items() if v[0]}


def rate(by, sc):   # 표본이 적을 때 한두 번 맞은 것으로 앞서지 않게 절반 쪽으로 당긴다
    n, hit = sc.get(by) or (0, 0)
    return (hit + 5) / (n + 10) if n >= MIN else None


def choose(L, sc, limit, firm=None, now=None):
    """판단 고르기. 잘 맞은 눈이 먼저고 한 달이 지나면 무게가 절반이 된다. 반대쪽, 아직 채점이 적은 눈, 서로 다른 눈의 자리를 먼저 채운다"""
    now = dt.date.fromisoformat(now or today())
    w = lambda x: (rate(x['by'], sc) or .5) * .5 ** (max(0, (now - dt.date.fromisoformat(x['day'])).days) / 30)
    L = sorted(L, key=lambda x: (w(x), x['day'], x['id']), reverse=True)
    if not limit or len(L) <= limit:
        return L
    got = [next((x for x in L if side(x, firm) == s), None) for s in ('up', 'down')]
    got = got if limit > 1 and all(got) else []
    young = [x for x in L if rate(x['by'], sc) is None]
    for once in (True, False):   # 이 몫도 서로 다른 눈부터
        for x in young:
            if len(got) < limit and sum(y in young for y in got) < limit // SPARE and x not in got and not (once and x['by'] in {y['by'] for y in got}):
                got.append(x)
    for once in (True, False):   # 먼저 눈마다 하나씩, 그다음 나머지
        for x in L:
            if len(got) < limit and x not in got and not (once and x['by'] in {y['by'] for y in got}):
                got.append(x)
    return [x for x in L if x in got]


def find(firm=None, topic=None, since=None, kind=None, app=None, limit=10, old=False, hub=HUB, ledger=None, now=None):
    """조건에 맞는 정보. app은 읽는 쪽의 이름이고 자기가 낸 것은 빼고 준다.
    facts는 출처가 달린 사실, guess는 아직 일어나지 않은 숫자(전망, 추정), views는 판단이다. 셋을 섞지 않는다. sides는 고르기 전 모두의 쪽 수다"""
    def ok(x):
        return ((old or not x['old']) and x['app'] != app and (not firm or firm in x['firms']) and (not topic or any(topic in t for t in x['topic']))
                and (not since or x['day'] >= since) and (not kind or x['kind'] == kind))
    L, sc = [x for x in rows(files(hub, ledger), hub, now)[0] if ok(x)], {**(load(hub, 'core/data/pool/score.json') or {}), **(score(ledger) if ledger else {})}
    tag = lambda x: {'item': x['id'], **{k: x[k] for k in ('app', 'name', 'day', 'until', 'kind', 'secret')}}
    flat = sorted(({**f, **tag(x)} for x in L for f in x['facts'] if not firm or not f.get('firms') or firm in f['firms']), key=lambda f: (f['day'], f['id']), reverse=True)
    real = lambda f: (f.get('num') or {}).get('kind', '실제') == '실제'
    V = [x for x in L if x['view']]
    views = [{**tag(x), 'h': x['h'], 'by': x['by'], 'score': sc.get(x['by']), 'side': side(x, firm), 'view': x['view'], 'against': x.get('against') or ''} for x in choose(V, sc, limit, firm, now)]
    nxt = sorted(({**n, **tag(x)} for x in L for n in x.get('next') or [] if not firm or firm in (n.get('firms') or [])), key=lambda n: str(n.get('d')))
    return {'facts': [f for f in flat if real(f)][:limit or None], 'guess': [f for f in flat if not real(f)][:limit or None], 'views': views, 'next': nxt, 'sides': {s: sum(side(x, firm) == s for x in V) for s in SIDES}}


def index(hub, ledger=None, now=None):
    """사람과 화면이 보는 목록. 공개 목록은 공개 파일만 읽은 것과 글자까지 같아야 한다"""
    reg = (load(hub, 'core/data/pool/apps.json') or {}).get('apps') or {}
    def one(D, secret, sc):
        R, fix = rows(D, hub, now)
        used = {}
        for x in R:
            for i in x.get('from') or []:
                used.setdefault(i, []).append(x['app'])
        mine, apps = [x for x in R if x['secret'] == secret], []
        for d, s in D:
            if s == secret:
                L = [x for x in mine if x['app'] == d['app']]
                apps.append({'app': d['app'], 'name': d.get('name') or d['app'], 'at': d.get('at') or '', 'live': sum(not x['old'] for x in L), 'bad': sum(bool(faults(x, s)) for x in d['items']),
                             'readers': sorted({u for x in L for i in ids(x) for u in used.get(i, [])} | {a for a, r in reg.items() if d['app'] in (r.get('reads') or {})})})
        return {'v': 1, 'cols': ['id', 'app', 'day', 'until', 'kind', 'h', 'firms', 'topic', 'facts', 'side', 'used'], 'apps': apps, 'fix': [{k: f[k] for k in ('id', 'app', 'from')} for f in fix if f['secret'] == secret], 'eyes': sc,
                'rows': [[x['id'], x['app'], x['day'], x['until'], x['kind'], x['h'], x['firms'], x['topic'], len(x['facts']), x.get('side'), sum(len(used.get(i, [])) for i in ids(x))]
                         for x in sorted(mine, key=lambda x: (x['day'], x['id']), reverse=True) if not x['old']]}
    pub = one(files(hub), False, load(hub, 'core/data/pool/score.json') or {})
    return pub, one(files(hub, ledger), True, {}) if ledger else None


def put(p, obj):
    """달라졌을 때만 쓴다. 바뀐 것이 없는데 저장소에 줄이 쌓이지 않게"""
    if load(p) == obj:
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)
    return True


def check(hub, now=None):
    """규칙을 어긴 곳. 가판대의 금융 앱마다 내는 것과 읽는 것이 명부에 있고, 적힌 대로 실제로 내고 읽어야 한다"""
    now, bad, seen, D = now or today(), [], {}, files(hub)
    A, gives = (load(hub, 'core/data/pool/apps.json') or {}).get('apps') or {}, {d['app'] for d, _ in D}
    for p in load(hub, 'projects.json')['projects']:
        if p.get('tab') != 'market' or p.get('hidden'):
            continue
        a, who = A.get(p['id']), f"{p['name']}({p['id']})"
        if not a:
            bad.append(f'{who}: 명부 core/data/pool/apps.json에 없음. 내는 것(gives)과 읽는 것(reads)을 적을 것')
            continue
        w = a.get('wait') or {}
        late = not (w.get('why') and day(w.get('by')) and w['by'] >= now)
        for k, say in (('gives', '창구에 내는 정보'), ('reads', '창구에서 읽는 정보')):
            if not a.get(k) and not (a.get('none') or {}).get(k) and late:
                bad.append(f'{who}: {say}가 없음' + (f", 미룬 날 {w.get('by')}이 지남" if w else ''))
        bad += [f'{who}: 낸다고 적힌 {g}이 창구에 없음' for g in a.get('gives') or [] if g not in gives and not g.startswith('장부:')]
        for g, f in (a.get('reads') or {}).items():
            f = os.path.join(hub, f)
            if not os.path.isfile(f) or not CALL.search(open(f, encoding='utf-8').read()):
                bad.append(f'{who}: {g}을 읽는다고 적힌 파일에 창구를 부르는 줄이 없음')
    for d, _ in D:
        for x in d['items']:
            bad += [f"{d['app']} {x.get('id') if isinstance(x, dict) else ''}: {b}" for b in faults(x)]
            for i in ids(x) if not faults(x) else []:
                if i in seen:
                    bad.append(f"{d['app']} {i}: {seen[i]}의 번호와 겹침")
                seen[i] = d['app']
    known = set(seen) | {i for d, _ in D for i in offs(d)}
    bad += [f"{d['app']}: {k}는 번호를 글자로 적은 목록이어야 함" for d, _ in D for k in ('off', 'cut') if not isinstance(d.get(k) or [], list) or any(not isinstance(i, str) for i in d.get(k) or [])]
    # 비공개 정보의 번호가 공개 파일에 적히면 그것만으로 샌다. 지난 공개 번호와 가릴 수 없어 공개 앱이 낸 꼴인지로 본다
    bad += [f"{d['app']} {x['id']}: 가져온 번호 {i}가 공개 창구에 없음" for d, _ in D for x in d['items'] if not faults(x) for i in x.get('from') or [] if i not in known]
    return bad


def private(ledger, hub=HUB):
    """장부 자리로 공개 저장소를 잘못 주면 비공개 기록이 공개된다. 쓰기 전에 멈춘다"""
    a, b = os.path.realpath(ledger), [os.path.realpath(h) for h in (hub, HUB)]
    up = [a]
    while os.path.dirname(up[-1]) != up[-1]:
        up.append(os.path.dirname(up[-1]))
    if any(u in b or os.path.exists(os.path.join(u, 'projects.json')) for u in up):   # 가판대 목록이 있는 곳은 허브다
        raise SystemExit('장부 자리가 공개 저장소입니다: ' + ledger)
    return ledger


def lines(p):
    with open(p, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def done(words, hub=HUB, ledger=None, now=None):
    """이미 한 일. 해 본 일(장부 pool/해본일.jsonl), 매매 시험(future/signal/시험장부.jsonl), 창구의 정보(지난 것까지), 석스뱅크의 자료에서 낱말이 모두 든 것.
    못 읽은 자리는 '없다'로 넘기지 않고 miss에 적는다"""
    W, out, miss = [w.strip().lower() for w in words if w.strip()], [], []
    vals = lambda o: ' '.join(map(vals, o.values() if isinstance(o, dict) else o)) if isinstance(o, (dict, list)) else str(o)
    hit = lambda o: bool(W) and all(w in vals(o).lower() for w in W)   # 칸 이름은 찾지 않는다
    for name, f in (('해 본 일', 'pool/해본일.jsonl'), ('매매 시험', 'future/signal/시험장부.jsonl'), ('자료', 'bank/목록.jsonl')):
        p = os.path.join(ledger or '', f)
        if not ledger or not os.path.exists(p):
            miss.append(name)
            continue
        out += [{'where': name, 'day': str(r.get('날짜') or r.get('만든날') or ''), 'what': r.get('이름') or r.get('무엇') or '', 'got': r.get('결과') or (r.get('무엇') if r.get('이름') else '') or '', 'why': r.get('왜') or '', 'at': r.get('자리') or ''} for r in lines(p) if hit(r)]
    out += [{'where': '날마다 모으는 자료', 'day': str(i.get('last') or ''), 'what': i.get('name') or '', 'got': i.get('note') or '', 'why': '', 'at': i.get('where') or ''} for i in (load(hub, 'core/data/catalog.json') or {}).get('items') or [] if hit(i)]
    out += [{'where': '창구(비공개)' if x['secret'] else '창구', 'day': x['day'], 'what': x['h'], 'got': x.get('view') or '', 'why': '', 'at': x['id']} for x in rows(files(hub, ledger), hub, now)[0] if hit(x)]
    return sorted(out, key=lambda r: r['day'], reverse=True), miss


def log(r, ledger, now=None):
    """해 본 일 한 줄. 안 된 일은 이유가 있어야 다음 사람이 다시 하지 않는다. 같은 줄은 두 번 적지 않는다"""
    if not isinstance(r, dict) or any(not isinstance(r.get(k), str) or not r[k].strip() for k in ('무엇', '결과', '자리')) or not isinstance(r.get('된것'), bool) or (not r['된것'] and not str(r.get('왜') or '').strip()):
        raise SystemExit('무엇, 결과, 자리, 된것(true나 false)이 있어야 하고 안 된 일에는 왜가 있어야 합니다')
    p = os.path.join(private(ledger), 'pool/해본일.jsonl')
    if os.path.exists(p) and any(o['무엇'] == r['무엇'] and o['결과'] == r['결과'] for o in lines(p)):
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps({**r, '날짜': r['날짜'] if day(r.get('날짜')) else now or today()}, ensure_ascii=False) + '\n')
    return True


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('what', choices=('find', 'index', 'check', 'done', 'log', 'test'))
    q.add_argument('words', nargs='*')
    for k in ('firm', 'topic', 'since', 'kind', 'app', 'ledger'):
        q.add_argument('--' + k)
    q.add_argument('--hub', default=HUB); q.add_argument('--limit', type=int, default=10); q.add_argument('--old', action='store_true')
    o = q.parse_args()
    if o.what == 'test':
        import test_info
        sys.exit(test_info.run())
    if o.what == 'find':
        print(json.dumps(find(o.firm, o.topic, o.since, o.kind, o.app, o.limit, o.old, o.hub, o.ledger), ensure_ascii=False, indent=1))
    elif o.what == 'done':
        if not ''.join(o.words).strip():
            q.error('찾을 낱말이 없습니다')
        L, miss = done(o.words, o.hub, o.ledger)
        for r in L[:o.limit]:
            print(f"[{r['where']}] {r['day']} {r['what']}" + ''.join(f"\n  {k}: {' '.join(str(r[c]).split())[:300]}" for k, c in (('결과', 'got'), ('이유', 'why'), ('자리', 'at')) if r[c]))
        print(f"{len(L)}개" + (f" 가운데 {o.limit}개" if len(L) > o.limit else '') + (f". 못 본 곳: {', '.join(miss)} (--ledger로 장부를 줄 것)" if miss else '') + ('' if L else '. 낱말을 줄이거나 비슷한 말로 한 번 더 찾을 것'))
    elif o.what == 'log':
        if not o.ledger or len(o.words) != 1:
            q.error('log에는 적을 줄 하나와 --ledger가 있어야 합니다')
        print('적음. 장부를 올릴 것' if log(json.loads(o.words[0]), o.ledger) else '이미 적혀 있음')
    elif o.what == 'index':
        if o.ledger:
            private(o.ledger, o.hub)
            put(os.path.join(o.hub, 'core/data/pool/score.json'), score(o.ledger))   # 눈마다 몇 번 가운데 몇 번 맞았나만. 공개된 글의 성적이다
        pub, sec = index(o.hub, o.ledger)
        a = put(os.path.join(o.hub, 'core/data/pool/index.json'), pub)
        b = put(os.path.join(o.ledger, 'pool/index.json'), sec) if sec else False
        print(f"공개 {len(pub['rows'])}건" + (f", 비공개 {len(sec['rows'])}건" if sec else '') + ('' if a or b else ', 달라진 것 없음'))
    else:
        bad = check(o.hub)
        print('\n'.join(bad) or '통과')
        sys.exit(bool(bad))
