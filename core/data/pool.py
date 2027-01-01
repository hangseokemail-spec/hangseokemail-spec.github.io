#!/usr/bin/env python3
"""정보 창구: 금융 앱이 만든 정보를 찾고, 목록을 만들고, 앱이 규칙을 지키는지 본다. AI를 부르지 않는다. 까닭과 꼴은 core/data/POOL.md.
  python3 core/data/pool.py find --firm NVDA [--topic 반도체] [--since 2027-01-01] [--kind 기사] [--ledger <장부>] [--limit 10]
  python3 core/data/pool.py index [--ledger <장부>]   목록을 다시 만든다. 장부를 주면 비공개 목록은 장부에만 쓴다
  python3 core/data/pool.py check                     가판대의 금융 앱이 창구를 쓰는지. 걸리면 끝 코드 1
  python3 core/data/pool.py test"""
import argparse, datetime as dt, glob, json, os, re, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KST = dt.timezone(dt.timedelta(hours=9))
LIFE = {'기사': 30, '리서치': 60, '실적': 120, '주가 자리': 4, '회사 기록': 7, '변화': 90, '소재': 21}   # 종류마다 며칠까지 새것으로 치나. 없는 종류는 30일
MIN = 20      # 채점이 이보다 적은 눈에는 순위를 매기지 않는다
SPARE = 5     # 다섯 자리에 한 자리는 채점이 적은 눈의 몫
SIDES = ('up', 'down', 'mixed')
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
    """판단의 쪽. 앱이 적은 것만 쓴다. 회사마다 쪽이 다르면 {기호: 쪽}으로 적혀 있다"""
    s = x.get('side')
    s = s.get(firm) if isinstance(s, dict) else s
    return s if s in SIDES else None


def kick(hub):
    """레이더 kick: 변화 하나가 여러 회사에 미친 영향. 이기는 쪽과 지는 쪽, 반대 근거가 이미 나뉘어 있어 그대로 옮긴다"""
    d = load(hub, 'radar/kick.json')
    if not d or not isinstance(d.get('changes'), list):
        return None
    out = []
    for c in d['changes']:
        who = {**{x['t']: 'up' for x in c.get('win') or []}, **{x['t']: 'down' for x in c.get('lose') or []}}
        both = {x['t'] for x in c.get('win') or []} & {x['t'] for x in c.get('lose') or []}
        who.update({t: 'mixed' for t in both})
        out.append({'id': f"kick-{c['id']}-{c['date']}", 'day': c['date'], 'kind': '변화', 'h': c['title'], 'firms': sorted(set(who) | set(c.get('say') or [])), 'topic': [c['tag']],
                    'facts': [], 'view': c.get('so') or '', 'against': c.get('against') or '', 'side': who, 'by': '여러 회사 어닝콜 엮기', 'next': []})
    return {'v': 1, 'app': 'kick', 'name': '실적 레이더 kick', 'at': d['asof'], 'url': '/radar/', 'off': [], 'items': out}


def soje(ledger):
    """소재함에서 읽은 것(비공개). 누가 말했는지 확인 전인 소재라 사실이 아니라 판단 칸에 둔다"""
    out = []
    for p in sorted(glob.glob(os.path.join(ledger, 'daily/소화', '20*.apps.json')))[-LIFE['소재']:]:
        d = load(p)
        for x in d.get('items') or []:
            out.append({'id': f"soje-{d['day']}-{x['id']}", 'day': d['day'], 'kind': '소재', 'h': x['title'], 'firms': sorted({f['ticker'] for f in x.get('firms') or [] if f.get('ticker')}),
                        'facts': [], 'view': x.get('what') or '', 'by': '소재함 ' + str(x.get('source') or '확인 전'), 'next': []})
    return {'v': 1, 'app': 'soje', 'name': '소재함', 'at': out[-1]['day'] if out else '', 'url': '', 'off': [], 'items': out}


def files(hub, ledger=None):
    """앱마다 낸 파일. (내용, 비공개인가)"""
    for p in sorted(glob.glob(os.path.join(hub, 'core/data/apps', '*.json'))):
        if os.path.basename(p) not in SKIP:
            yield load(p), False
    k = kick(hub)
    if k:
        yield k, False
    if ledger:
        for p in sorted(glob.glob(os.path.join(ledger, 'pool', '*.json'))):
            if os.path.basename(p) not in ('index.json', 'score.json'):
                yield load(p), True
        yield soje(ledger), True


def rows(hub, ledger=None, now=None):
    """낸 정보를 한 줄기로. 빈 칸에는 기본값을 넣되 쪽과 사실 여부는 짐작하지 않는다"""
    now, sec, out = now or today(), sectors(hub), []
    for d, secret in files(hub, ledger):
        off = set(d.get('off') or []) | set(d.get('cut') or [])
        for x in d.get('items') or []:
            if x['id'] in off:
                continue
            topic = list(x.get('topic') or []) or sorted({s for t in x.get('firms') or [] for s in sec.get(t, [])})
            until = x.get('until') or plus(x['day'], LIFE.get(x['kind'], 30))
            out.append({**x, 'app': d['app'], 'name': d.get('name') or d['app'], 'url': d.get('url') or '', 'facts': [f for f in x.get('facts') or [] if f['id'] not in off],
                        'topic': topic, 'until': until, 'by': x.get('by') or f"{d.get('name') or d['app']} {x['kind']}", 'old': until < now, 'secret': secret})
    return out


def scores(hub, ledger=None):
    """눈(by)마다 채점한 수와 맞은 수 {눈: [채점, 맞음]}"""
    return {**(load(hub, 'core/data/pool/score.json') or {}), **((load(ledger, 'pool/score.json') or {}) if ledger else {})}


def rate(by, sc):   # 표본이 적을 때 한두 번 맞은 것으로 앞서지 않게 절반 쪽으로 당긴다
    n, hit = sc.get(by) or (0, 0)
    return (hit + 5) / (n + 10) if n >= MIN else None


def order(L, sc, limit, firm=None):
    """새것부터, 같은 날이면 잘 맞은 눈부터. 채점이 적은 눈의 자리를 남기고, 한쪽 판단만 남지 않게 한다"""
    key = lambda x: (x['day'], rate(x['by'], sc) if rate(x['by'], sc) is not None else .5, x['id'])
    L = sorted(L, key=key, reverse=True)
    if not limit or len(L) <= limit:
        return L
    young = [x for x in L if rate(x['by'], sc) is None]
    top = L[:limit]
    need = min(len(young), max(1, limit // SPARE)) - sum(x in young for x in top)
    for x in [y for y in young if y not in top][:max(0, need)]:
        top.remove([y for y in top if y not in young][-1])
        top.append(x)
    have = {side(x, firm) for x in top}
    for a, b in (('up', 'down'), ('down', 'up')):
        other = next((x for x in L if side(x, firm) == b), None)
        if limit > 1 and a in have and b not in have and other:
            out = [y for y in top if side(y, firm) is None] or [y for y in top if side(y, firm) == a][1:] or top[1:]
            top.remove(out[-1])
            top.append(other)
    return sorted(top, key=key, reverse=True)


def find(firm=None, topic=None, since=None, kind=None, app=None, limit=10, old=False, hub=HUB, ledger=None, now=None):
    """조건에 맞는 정보. app은 읽는 쪽의 이름이고 자기가 낸 것은 빼고 준다.
    facts는 출처가 달린 사실, views는 판단이다. 둘을 섞지 않는다. split은 판단의 쪽이 갈린다는 뜻이다"""
    def ok(x):
        return ((old or not x['old']) and x['app'] != app and (not firm or firm in (x.get('firms') or [])) and (not topic or any(topic in t for t in x['topic']))
                and (not since or x['day'] >= since) and (not kind or x['kind'] == kind))
    L, sc = [x for x in rows(hub, ledger, now) if ok(x)], scores(hub, ledger)
    tag = lambda x: {k: x[k] for k in ('app', 'name', 'day', 'until', 'kind', 'secret')}
    facts = [{**tag(x), 'item': x['id'], **f} for x in order([x for x in L if x['facts']], sc, limit, firm) for f in x['facts'] if not firm or not f.get('firms') or firm in f['firms']]
    views = [{**tag(x), 'item': x['id'], 'h': x['h'], 'by': x['by'], 'score': sc.get(x['by']), 'side': side(x, firm), 'view': x['view'], 'against': x.get('against') or ''} for x in order([x for x in L if x.get('view')], sc, limit, firm)]
    nxt = sorted(({**tag(x), 'item': x['id'], **n} for x in L for n in x.get('next') or [] if not firm or firm in (n.get('firms') or [])), key=lambda n: str(n['d']))
    return {'facts': facts, 'views': views, 'next': nxt, 'split': {'up', 'down'} <= {v['side'] for v in views}}


def index(hub, ledger=None, now=None):
    """사람과 화면이 보는 목록. 공개 목록에는 공개 정보만, 비공개 목록에는 비공개 정보만 담는다"""
    D, sc = list(files(hub, ledger)), scores(hub, ledger)
    pub, all_used = {d['app'] for d, s in D if not s}, {}
    for d, _ in D:
        for i in d.get('used') or []:
            all_used.setdefault(i, []).append(d['app'])
    R = rows(hub, ledger, now)
    names = (load(hub, 'core/data/pool/apps.json') or {}).get('apps') or {}
    def one(secret):
        mine = [x for x in R if x['secret'] == secret]
        used = all_used if secret else {i: L for i, U in all_used.items() if (L := [u for u in U if u in pub])}   # 공개 목록에는 비공개 앱의 이름도 쓴 횟수도 남지 않게
        apps = []
        for d, s in D:
            if s == secret:
                ids = [x for x in mine if x['app'] == d['app']]
                by = sorted({u for x in ids for i in [x['id'], *(f['id'] for f in x['facts'])] for u in used.get(i, [])} | {a for a, r in names.items() if d['app'] in (r.get('reads') or [])})
                apps.append({'app': d['app'], 'name': d.get('name') or d['app'], 'at': d.get('at') or '', 'n': len(ids), 'live': sum(not x['old'] for x in ids), 'readers': by})
        gone = {i: d['app'] for d, s in D if s == secret for i in {*(d.get('off') or []), *(d.get('cut') or [])}}
        fix = [{'id': i, 'from': a, 'app': u} for i, a in sorted(gone.items()) for u in used.get(i, [])]
        cols = ['id', 'app', 'day', 'until', 'kind', 'h', 'firms', 'topic', 'facts', 'side', 'used']
        return {'v': 1, 'cols': cols, 'apps': apps, 'fix': fix, 'eyes': {b: sc[b] for b in sorted({x['by'] for x in mine}) if b in sc},
                'rows': [[x['id'], x['app'], x['day'], x['until'], x['kind'], x['h'], x.get('firms') or [], x['topic'], len(x['facts']), x.get('side'), len(used.get(x['id'], []))]
                         for x in sorted(mine, key=lambda x: (x['day'], x['id']), reverse=True) if not x['old']]}
    return one(False), one(True) if ledger else None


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
    """규칙을 어긴 곳. 가판대의 금융 앱마다 내는 것과 읽는 것이 명부에 있어야 한다"""
    now, bad = now or today(), []
    A = (load(hub, 'core/data/pool/apps.json') or {}).get('apps') or {}
    gives = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(hub, 'core/data/apps', '*.json'))} | {'kick'}
    for p in load(hub, 'projects.json')['projects']:
        if p.get('tab') != 'market' or p.get('hidden'):
            continue
        a, who = A.get(p['id']), f"{p['name']}({p['id']})"
        if not a:
            bad.append(f'{who}: 명부 core/data/pool/apps.json에 없음. 내는 것(gives)과 읽는 것(reads)을 적을 것')
            continue
        w = a.get('wait') or {}
        late = not (w.get('why') and re.fullmatch(r'\d{4}-\d\d-\d\d', str(w.get('by'))) and w['by'] >= now)
        for k, say in (('gives', '창구에 내는 정보'), ('reads', '창구에서 읽는 정보')):
            if not a.get(k) and not (a.get('none') or {}).get(k) and late:
                bad.append(f"{who}: {say}가 없음" + (f", 미룬 날 {w.get('by')}이 지남" if w else ''))
        for g in a.get('gives') or []:
            if g not in gives and not g.startswith('장부:'):
                bad.append(f'{who}: 낸다고 적힌 {g}이 없음')
    for d, _ in files(hub):
        seen = set()
        for x in d.get('items') or []:
            miss = [k for k in ('id', 'day', 'kind', 'h', 'facts') if k not in x]
            if miss or x.get('secret') or x.get('pub') is False:
                bad.append(f"{d.get('app')} {x.get('id')}: " + ('빈 칸 ' + ', '.join(miss) if miss else '비공개 정보가 공개 자리에 있음'))
            if x.get('id') in seen:
                bad.append(f"{d.get('app')} {x['id']}: 번호가 겹침")
            seen.add(x.get('id'))
            bad += [f"{d['app']} {f.get('id')}: 출처가 없는 사실" for f in x.get('facts') or [] if not f.get('src')]
    return bad


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('what', choices=('find', 'index', 'check', 'test'))
    for k in ('firm', 'topic', 'since', 'kind', 'app', 'ledger'):
        q.add_argument('--' + k)
    q.add_argument('--hub', default=HUB); q.add_argument('--limit', type=int, default=10); q.add_argument('--old', action='store_true')
    o = q.parse_args()
    if o.what == 'test':
        import test_pool
        sys.exit(test_pool.run())
    if o.what == 'find':
        print(json.dumps(find(o.firm, o.topic, o.since, o.kind, o.app, o.limit, o.old, o.hub, o.ledger), ensure_ascii=False, indent=1))
    elif o.what == 'index':
        pub, sec = index(o.hub, o.ledger)
        a = put(os.path.join(o.hub, 'core/data/pool/index.json'), pub)
        b = put(os.path.join(o.ledger, 'pool/index.json'), sec) if sec else False
        print(f"공개 {len(pub['rows'])}건" + (f", 비공개 {len(sec['rows'])}건" if sec else '') + ('' if a or b else ', 달라진 것 없음'))
    else:
        bad = check(o.hub)
        print('\n'.join(bad) or '통과')
        sys.exit(bool(bad))
