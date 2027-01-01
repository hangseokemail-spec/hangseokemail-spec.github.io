#!/usr/bin/env python3
"""앱이 새로 알게 된 것을 공동 데이터 풀의 한 자리(core/data/apps/<앱>.json)에 내놓는다. AI를 부르지 않는다.
  python3 core/data/apps.py daily|radar|tech [--hub .]     apps.py top100 --site <top100 저장소>     apps.py drop <번호 ...>     python3 core/data/apps.py test
까닭과 꼴: core/data/apps/README.md (1/1 석스님 "각 앱이 각자의 로직으로 정보를 만들고 그걸 공동 데이터 풀로 보내서 같이 이용하고")"""
import argparse, datetime as dt, hashlib, json, os, re, subprocess, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = 'https://seoks.app/api/radar/daily'   # 잠금 없이 열리는 주소로만 읽는다. 여기 없는 판은 석스님이 아직 안 내신 것이라 내놓지 않는다
KEEP = 30                                    # 남기는 날수
JOSA = r'(?:은|는|이|가|을|를|의|와|과|도|에|로|으로|만|보다|에서|에게|처럼|까지|부터|라는|이라는|인){0,2}(?![가-힣A-Za-z])'   # 되풀이를 둘로 묶어 긴 글에서도 느려지지 않게
SAYS = {'FDS', 'SPGI', 'MCO', 'GS', 'MS', 'JPM', 'BAC', 'C', 'WFC', 'VZ', 'ICE', 'CME', 'NDAQ'}   # 전망이나 집계를 낸 곳으로 더 자주 나오는 회사. 글에 회사 주소가 걸렸을 때만 그 회사 이야기로 친다
LINK = re.compile(r'\[([^\[\]]+)\]\(/top100/#co-([\w.-]+)\)')


def names(hub):
    """한글 이름 > 기호. 두 글자 이름은 다른 낱말과 섞여 쓰지 않는다(글에 회사 주소가 걸려 있으면 그것으로 찾는다)"""
    def j(p):
        with open(os.path.join(hub, p), encoding='utf-8') as f:
            return json.load(f)
    out = {r[1]: r[0] for r in j('tech/data/index.json')['rows']}
    out.update({x['ko']: x['t'] for x in j('radar/latest.json')['items'] if x.get('ko')})
    return {n: t for n, t in out.items() if len(n) >= 3 and re.search('[가-힣]', n) and 'S&P' not in n and t not in SAYS}


def firms(text, know):
    found = {t.upper() for _, t in LINK.findall(text)}   # 두 글자 이름은 그 문장에 회사 주소가 걸렸을 때만
    plain = LINK.sub(' ', text)
    for n in sorted(know, key=len, reverse=True):   # 긴 이름부터 찾고 지워, 짧은 이름이 그 안에서 다시 걸리지 않게
        pat = r'(?<![가-힣A-Za-z])' + re.escape(n) + JOSA
        if re.search(pat, plain):
            found.add(know[n])
            plain = re.sub(pat, ' ', plain)
    return sorted(found)


def clean(t):
    return re.sub(r'\s+', ' ', re.sub(r'\[\d+\]', '', LINK.sub(r'\1', t)).replace('**', '')).strip()


def sig(t, n=8):
    return hashlib.sha1(t.encode()).hexdigest()[:n]


def nums(items):   # 글이나 회사의 번호와 그 안의 사실 번호 모두
    return {i for x in items for i in [x['id'], *(f['id'] for f in x['facts'])]}


def cuts(old):   # cut 칸이 없던 옛 판은 off가 손으로 거둔 것이다
    return set((old or {}).get('cut', (old or {}).get('off', [])))


def picked(a):
    """글쓴이가 대조를 마치고 facts 칸에 적은 사실만. 본문에서 골라내지 않는다: 누구의 언제 이야기인지, 이미 일어난 일인지를 낱말로는 가릴 수 없다(1/1 아스트라 검토 두 번)"""
    src = [x if isinstance(x, dict) and x.get('t') and re.match(r'https?://[\w-]+(\.[\w-]+)+(/|$|[?#:])', str(x.get('u'))) else None for x in a.get('src') or []]
    for f in a.get('facts') or []:
        N = f.get('src') or []
        S = [src[n - 1] for n in N if isinstance(n, int) and 0 < n <= len(src) and src[n - 1]]
        if f.get('t') and f.get('firms') and f.get('when') and S and len(S) == len(N):   # 출처가 하나라도 비면 통째로 뺀다
            yield {'t': clean(f['t']), 'firms': f['firms'], 'when': f['when'], 'src': S}


def item(a, day, kind, know):
    key = f"{day}-{sig(kind + clean(a['h']))}"   # 차례가 바뀌어도 같은 글은 같은 번호
    facts = [{'id': f"{key}-{sig(f['t'], 6)}", **f} for f in picked(a)]
    nxt = [{'d': x['d'], 't': clean(x['t']), 'firms': firms(x['t'], know)} for x in a.get('next') or []]
    return {'id': key, 'day': day, 'kind': kind, 'h': clean(a['h']), 'firms': sorted({t for x in facts + nxt for t in x['firms']}), 'facts': facts, 'view': clean(a.get('ans') or ''), 'next': nxt}


def daily(page, know, old, now):
    d = page.get('daily') or {}
    if not d.get('date') or not isinstance(d.get('articles'), list):
        raise SystemExit('공개된 판이 비어 있음')
    cut = cuts(old)
    new = [{**item(a, d['date'], k, know), 'at': f'{h}{i}'} for k, h, L in (('기사', 'a', d['articles']), ('리서치', 'r', d.get('res') or [])) for i, a in enumerate(L, 1)]   # 그날 글을 모두 내리면 그날 것도 비운다
    last = (dt.date.fromisoformat(d['date']) - dt.timedelta(days=KEEP)).isoformat()
    items = [x for x in new + [{k: v for k, v in x.items() if k != 'at'} for x in (old or {}).get('items', []) if last < x['day'] and x['day'] != d['date']] if x['id'] not in cut]
    for x in items:
        x['facts'] = [f for f in x['facts'] if f['id'] not in cut]
        x['firms'] = sorted({t for y in x['facts'] + x['next'] for t in y['firms']})
    here = nums(items)
    gone = nums(x for x in (old or {}).get('items', []) if x['day'] == d['date'])   # 그날 내렸거나 고친 글의 옛 번호
    off = sorted((set((old or {}).get('off', [])) | gone | cut) - here)
    if old and old['items'] == items and old['off'] == off:
        return old
    return {'v': 1, 'app': 'daily', 'name': 'Seoks Daily', 'at': now, 'url': '/daily/', 'use': '새 소식으로만 쓴다. facts는 출처가 달린 사실, view는 글쓴이의 의견. 숫자 계산과 매매 근거로 바로 쓰지 않는다. off에 든 번호는 거둬들인 것이니 이미 옮겨 적었으면 지운다', 'off': off, 'cut': sorted(cut), 'items': items}


def num(k, v, u, kind='실제'):   # 셈할 때 쓰는 값. kind가 실제가 아니면 사실로 쓰지 않는다
    return {'k': k, 'v': v, 'u': u, 'kind': kind}


def shelf(app, name, url, use, items, old, now, bad=()):
    """회사마다 한 칸인 앱. 그 회사의 가장 새것만 둔다(지난 것은 그 앱의 기록에 있다).
    off는 읽는 앱이 지울 번호다. 손으로 거둔 것(cut)과, 값이 이상해져 저절로 빠진 것을 합친다. 저절로 빠진 것은 바로잡히면 다시 나온다"""
    was, cut = (old or {}).get('items', []), cuts(old)
    items = [{**x, 'facts': [f for f in x['facts'] if f['id'] not in cut]} for x in items if x['id'] not in cut]
    items = sorted((x for x in items if x['facts']), key=lambda x: x['firms'])
    here, new = nums(items), {x['firms'][0]: x['day'] for x in items}
    gone = nums(x for x in was if new.get(x['firms'][0], '') <= x['day']) - here   # 앞 판에 있던 번호가 사라졌고 더 새 날로 넘어간 것도 아니면 모두 거둔 것이다
    off = sorted((set((old or {}).get('off', [])) | gone | cut) - here)
    if not items and not gone:
        raise SystemExit(name + ': 내놓을 것이 없음')
    if len(items) + sum(x['firms'][0] in bad and x['firms'][0] not in new for x in was) < len(was) * .7:   # 까닭을 아는 것은 줄어든 것으로 치지 않는다
        keep = [x for x in was if x['firms'][0] not in bad]
        if len(keep) == len(was):
            raise SystemExit(f'{name}: {len(was)}곳에서 {len(items)}곳으로 크게 줄어 앞 것을 그대로 둠')
        print(f'{name}: 크게 줄어 앞 것을 두고, 이상한 곳만 거둠')
        items, off = keep, sorted((set(old.get('off', [])) | nums(was) | cut) - nums(keep))
    if old and was == items and old['off'] == off:
        return old
    return {'v': 1, 'app': app, 'name': name, 'at': now, 'url': url, 'use': use, 'off': off, 'cut': sorted(cut), 'items': items}


def radar(d, cover, old, now):
    """실적 레이더: 회사마다 가장 새 발표의 숫자와 판정 한 줄. 어닝콜 요지와 회사 전망은 원래 자리(radar/latest.json)에 있다"""
    bad = {x['t'] for x in cover.get('sanity') or []}   # 레이더가 스스로 이상하다고 적은 회사의 숫자는 내놓지 않는다
    out = {}
    for c in d['items']:
        t, n, end = c['t'], c.get('numbers') or {}, (c.get('numbers') or {}).get('period_end')
        if t in bad or not c.get('call_date') or not end or end > c['call_date'] or (t in out and out[t]['day'] >= c['call_date']):
            continue   # 언제까지의 숫자인지 모르면 사실로 내놓지 않는다
        key, when, src = f"radar-{t}-{c['fq']}", f"{c['period']}({end}까지)", [{'t': f"{c['ko']} 실적 카드", 'u': c['url']}]
        y, L = n.get('rev_yoy'), []
        if y is not None:
            L.append(('rev_yoy', f"{c['ko']}의 매출은 1년 전 같은 분기보다 " + ('거의 그대로다.' if abs(y) < .05 else f"{abs(y):g}% {'늘었다' if y > 0 else '줄었다'}."), y))
        for k, w in (('gm', '매출총이익률'), ('op_margin', '영업이익률')):
            if n.get(k) is not None:
                L.append((k, f"{c['ko']}의 {w}은 {n[k]:g}%다.", n[k]))
        out[t] = {'id': key, 'day': c['call_date'], 'kind': '실적', 'h': f"{c['ko']} {c['period']}", 'firms': [t],
                  'facts': [{'id': f'{key}-{k}', 't': s, 'firms': [t], 'when': when, 'src': src, 'num': num(k, v, '%')} for k, s, v in L],
                  'view': (c.get('verdict') or {}).get('line') or '', 'next': [{'d': c['next_date'], 't': '다음 실적 발표', 'firms': [t]}] if c.get('next_date') else []}
    return shelf('radar', '실적 레이더', '/radar/', 'facts는 발표된 숫자, view는 레이더가 코드로 내린 판정이다. 회사가 낸 전망과 어닝콜 요지는 radar/latest.json에서 읽는다', out.values(), old, now, bad)


def tech(ix, one, old, now):
    """Seoks Call: 주가가 평균선과 1년 범위의 어디에 있는지. 사고파는 판단과 조건은 내놓지 않는다"""
    late, out = set(ix.get('late') or []) | set((ix.get('check') or {}).get('hold') or {}), []
    for t in ix['radar']:
        o = one(t)
        if t in late or not o or o.get('asof') != ix['asof'] or not o.get('px'):
            continue   # 마지막 거래일의 값이 아니면 내놓지 않는다
        key, n, L = f"tech-{t}-{o['asof']}", o['n'], []   # 번호에 날이 들어가, 하루 것을 거둬도 다음 날 것은 나온다
       
        for k, w in (('ma50', '50일 평균선'), ('ma200', '200일 평균선')):
            if o.get(k):
                g = round((o['px'] / o[k] - 1) * 100, 1)
                L.append((k + '_gap', f"{n} 주가는 {w}{'과 같다' if not g else f'보다 {abs(g):g}% ' + ('높다' if g > 0 else '낮다')}.", g))
        if o.get('hip') is not None and (o.get('ydays') or 0) >= 240:   # 상장한 지 1년이 안 되면 1년 최고가 아니다
            L.append(('from_high', f"{n} 주가는 1년 최고 종가" + (f"보다 {abs(o['hip']):g}% 낮다." if o['hip'] else '와 같다.'), o['hip']))
        src = [{'t': f'{n} 주가 그림', 'u': f'https://seoks.app/tech/#{t}'}]
        out.append({'id': key, 'day': o['asof'], 'kind': '주가 자리', 'h': f'{n} 주가의 자리', 'firms': [t], 'facts': [{'id': f'{key}-{k}', 't': s, 'firms': [t], 'when': f"{o['asof']} 종가", 'src': src, 'num': num(k, v, '%')} for k, s, v in L], 'view': '', 'next': []})
    return shelf('tech', 'Seoks Call', '/tech/', '주가가 어디에 있는지만 담는다. 사거나 팔 근거는 회사별 카드에서만 본다', out, old, now, late)


def top100(d, reps, old, now):
    """기업 TOP100: 시가총액 순위와, 회사 기록이 어느 분기까지 반영했는지"""
    day, out = d['snap'][:10], []
    for r in d['rows']:
        t, n = r['t'], (reps.get(r['t']) or {}).get('ko') or r['n']
        if not isinstance(r.get('rank'), int):
            continue
        key, u = f'top100-{t}-{day}', f'https://seoks.app/top100/#co-{t.lower()}'
        src, L = [{'t': f'{n} 회사 기록', 'u': u}], [('rank', f"{n}의 시가총액 순위는 TOP100에서 {r['rank']}위다.", num('rank', r['rank'], '위'))]
        if t in reps:
            L.append(('rec', f"{n}의 회사 기록은 {reps[t]['fq']}까지 반영했고 {reps[t]['rv'][:10]}에 고쳤다.", None))
        out.append({'id': key, 'day': day, 'kind': '회사 기록', 'h': f"{n} 회사 기록" + (f", {reps[t]['fq']}까지" if t in reps else ''), 'firms': [t],
                    'facts': [{'id': f'{key}-{k}', 't': s, 'firms': [t], 'when': day, 'src': src, **({'num': v} if v else {})} for k, s, v in L], 'view': '', 'next': []})
    return shelf('top100', '기업 TOP100', '/top100/', '순위와 회사 기록이 어디까지 왔는지만 담는다. 기록의 본문은 src의 주소에서 본다', out, old, now)


def put(hub, app, obj):
    p = os.path.join(hub, 'core/data/apps', app + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def test():
    know = {'포티넷': 'FTNT', '마이크론': 'MU'}
    body = ['포티넷은 2027년 매출이 20% 늘어날 예정이다[1]. 포티넷은 2026년 매출이 20% 늘었고 메타는 10% 줄었다[1].']
    F = [{'t': '포티넷은 2026년에 20% 늘었다', 'firms': ['FTNT'], 'when': '2026년', 'src': [1]}, {'t': '때가 없음', 'firms': ['MU'], 'src': [1]}, {'t': '출처가 빔', 'firms': ['MU'], 'when': '2026년', 'src': [2]}, {'t': '출처가 없음', 'firms': ['MU'], 'when': '2026년', 'src': [1, 9]}]
    art = {'h': '제목', 'ans': '사지 않는 것이 좋다고 생각한다.', 'src': [{'t': '가', 'u': 'https://u1.com/a'}, {'t': '나', 'u': 'https://'}], 'next': [{'d': '2월 초', 't': '포티넷 실적에서 본다. 마이크론테크는 아니다'}], 'body': [{'p': body}], 'facts': F}
    page = {'daily': {'date': '2027-01-01', 'articles': [art, {**art, 'h': '둘째'}]}}
    a = daily(page, know, None, 'T1'); x = a['items'][0]
    assert [f['t'] for f in x['facts']] == ['포티넷은 2026년에 20% 늘었다'] and x['firms'] == ['FTNT'] and x['view'].endswith('생각한다.'), x
    assert item({k: v for k, v in art.items() if k != 'facts'}, '2027-01-01', '기사', know)['facts'] == []   # facts 칸이 없으면 본문에서 짐작하지 않는다
    assert item(art, '2027-01-01', '기사', know)['id'] != item(art, '2027-01-01', '리서치', know)['id']
    assert firms('포티넷' + '이라는' * 400 + '말', know) == []   # 길게 되풀이되어도 바로 끝난다
    assert daily(page, know, a, 'T2')['at'] == 'T1'   # 같은 판이면 낸 시각이 그대로다
    two = {'daily': {'date': '2027-01-01', 'articles': [page['daily']['articles'][1]]}}
    assert [i['id'] for i in daily(two, know, a, 'T')['items']] == [a['items'][1]['id']]   # 앞 글을 내려도 뒤 글의 번호는 그대로다
    assert daily({'daily': {'date': '2027-01-01', 'articles': []}}, know, a, 'T')['items'] == []
    assert x['id'] in daily({'daily': {'date': '2027-01-01', 'articles': []}}, know, a, 'T')['off']   # 그날 내린 글은 거둔 목록에 남는다
    nxt = {'daily': {**page['daily'], 'date': '2027-01-02'}}
    b = daily(nxt, know, a, 'T3'); assert [x.get('at') for x in b['items']] == ['a1', 'a2', None, None]   # 글로 바로 가는 자리(/daily/#a1)는 그날 호에만
    c = daily(nxt, know, {**b, 'cut': [x['id'], b['items'][0]['facts'][0]['id']]}, 'T4')   # 거둔 글과 사실은 다음 판에서도 돌아오지 않는다
    assert len(c['items']) == 3 and len(c['items'][0]['facts']) == 0 and x['id'] in c['off'] and c['at'] == 'T4'
    try:
        daily({'ok': True, 'daily': None}, know, a, 'T')
        raise AssertionError
    except SystemExit:
        pass
    c = {'t': 'MU', 'ko': '마이크론', 'call_date': '2026-12-17', 'fq': 'FY2027Q1', 'period': 'FY2027 1분기', 'url': 'u', 'verdict': {'line': '판정'}, 'numbers': {'rev_yoy': -3.0, 'gm': 50.0, 'period_end': '2026-12-03'}}
    r = radar({'items': [c, {**c, 'call_date': '2026-09-20', 'fq': 'FY2026Q4'}, {**c, 't': 'AUR'}, {**c, 't': 'NBIS', 'numbers': {'rev_yoy': 571.0}}]}, {'sanity': [{'t': 'AUR'}]}, None, 'T1')
    assert [x['id'] for x in r['items']] == ['radar-MU-FY2027Q1'] and '3% 줄었다' in r['items'][0]['facts'][0]['t'] and r['items'][0]['facts'][0]['num']['v'] == -3   # 새 분기만, 이상한 숫자와 때를 모르는 숫자는 뺀다
    assert radar({'items': [c]}, {}, r, 'T2') is r
    g = radar({'items': [c]}, {'sanity': [{'t': 'MU'}]}, r, 'T3')   # 나중에 이상하다고 적히면 거두고 번호를 off에 남긴다
    assert not g['items'] and 'radar-MU-FY2027Q1-gm' in g['off']
    R = radar({'items': [{**c, 't': t} for t in 'ABCD']}, {}, None, 'T')   # 까닭 없이 크게 준 회차에도 이상하다고 적힌 곳은 거둔다
    z = radar({'items': [{**c, 't': 'D'}]}, {'sanity': [{'t': 'A'}]}, R, 'T'); assert [x['firms'][0] for x in z['items']] == ['B', 'C', 'D'] and 'radar-A-FY2027Q1-gm' in z['off'] and len(z['off']) == 3
    c2 = {**c, 'call_date': '2026-09-20', 'fq': 'FY2026Q4', 'numbers': {**c['numbers'], 'period_end': '2026-09-01'}}
    assert radar({'items': [c]}, {}, radar({'items': [c2]}, {}, None, 'T'), 'T')['off'] == []   # 새 분기로 넘어간 것은 거둔 것이 아니다
    assert nums(r['items']) == set(radar({'items': [c2]}, {}, r, 'T')['off'])   # 새 카드가 물러나 앞 분기로 돌아가면 거둔 것이다
    assert nums(r['items']) == set(shelf('x', 'x', '', '', [], {**r}, 'T', {'MU'})['off'])   # 마지막 사실이 빠져 칸이 사라져도 번호가 남는다
    assert radar({'items': [c]}, {}, {k: v for k, v in {**r, 'off': ['radar-MU-FY2027Q1-gm']}.items() if k != 'cut'}, 'T')['off'] == ['radar-MU-FY2027Q1-gm']   # cut 칸이 없던 옛 판
    assert radar({'items': [c]}, {}, g, 'T4')['off'] == []   # 바로잡히면 다시 나온다
    h = radar({'items': [c]}, {}, {**r, 'cut': ['radar-MU-FY2027Q1-gm']}, 'T5')   # 손으로 거둔 것은 돌아오지 않는다
    assert h['off'] == ['radar-MU-FY2027Q1-gm'] and len(h['items'][0]['facts']) == 1
    o = {'n': '엔비디아', 'asof': '2026-12-31', 'px': 90.0, 'ma50': 100.0, 'ma200': 90.0, 'hip': -40.0, 'ydays': 100, 'action': '홀딩'}
    k = tech({'radar': ['NVDA', 'OLD', 'NO'], 'asof': '2026-12-31', 'check': {'hold': {}}}, {'NVDA': o, 'OLD': {**o, 'asof': '2026-12-30'}}.get, None, 'T')
    assert [f['num']['v'] for x in k['items'] for f in x['facts']] == [-10.0, 0.0] and '홀딩' not in json.dumps(k, ensure_ascii=False)   # 묵은 값, 1년이 안 된 최고가, 사고파는 판단은 내놓지 않는다
    q = {'radar': ['NVDA', 'AMD'], 'asof': '2026-12-31'}; two_ = {'NVDA': o, 'AMD': o}.get
    k2 = tech({**q, 'check': {'hold': {'AMD': 1}}}, two_, tech(q, two_, None, 'T'), 'T')   # 같은 날 다시 돌다 종가 대조에 걸리면 거둔다
    assert len(k2['items']) == 1 and 'tech-AMD-2026-12-31-ma50_gap' in k2['off']
    w = top100({'snap': '2026-12-31T16:00', 'rows': [{'t': 'NVDA', 'n': 'NVIDIA', 'rank': 5}]}, {'NVDA': {'ko': '엔비디아', 'fq': 'FY27 3분기', 'rv': '2026-12-19.1'}}, None, 'T')
    assert '2026-12-19에' in w['items'][0]['facts'][1]['t'] and 'num' not in w['items'][0]['facts'][1]
    try:
        shelf('x', 'x', '', '', k['items'], {'items': k['items'] * 3}, 'T')   # 갑자기 크게 줄면 앞 것을 그대로 둔다
        raise AssertionError
    except SystemExit:
        pass
    print('통과')


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('what', choices=('daily', 'radar', 'tech', 'top100', 'drop', 'test')); q.add_argument('id', nargs='*'); q.add_argument('--hub', default=HUB); q.add_argument('--page'); q.add_argument('--site', default='.')
    o = q.parse_args()
    if o.what == 'test':
        sys.exit(test())
    def load(*p):
        p = os.path.join(*p)
        return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')
    app = o.id[0].split('-')[0] if o.what == 'drop' and o.id and not o.id[0][0].isdigit() else 'daily' if o.what == 'drop' else o.what
    if app not in ('daily', 'radar', 'tech', 'top100'):
        sys.exit('없는 번호: ' + o.id[0])
    old = load(o.hub, 'core/data/apps', app + '.json')
    if o.what == 'drop':   # 틀린 글이나 사실을 거둔다. 읽는 앱은 off를 보고 지운다. 한 번에 한 앱 것만
        if not old or not all(re.fullmatch(r'(\d{4}-\d\d-\d\d|radar|tech|top100)-\S+', i) and (i.split('-')[0] == app or app == 'daily' and i[0].isdigit()) for i in o.id):
            sys.exit('번호는 한 번에 한 앱 것만: ' + ' '.join(o.id))
        o.id += sorted(nums(x for x in old['items'] if x['id'] in o.id) - set(o.id))   # 글이나 회사를 통째로 거두면 그 안의 사실 번호까지
        for i in set(o.id) - nums(old['items']):
            print('지금 판에는 없지만 거둔 목록에 적음:', i)   # 이미 옮겨 적은 앱이 지울 수 있게
        old['off'], old['cut'] = sorted({*old.get('off', []), *o.id}), sorted(cuts(old) | set(o.id))
        old['items'] = [{**x, 'facts': [f for f in x['facts'] if f['id'] not in old['cut']]} for x in old['items'] if x['id'] not in old['cut']]
        put(o.hub, app, {**old, 'at': now})
        sys.exit(print('거둠', *o.id))
    if app == 'radar':
        new = radar(load(o.hub, 'radar/latest.json'), load(o.hub, 'radar/coverage.json') or {}, old, now)
    elif app == 'tech':
        new = tech(load(o.hub, 'tech/data/index.json'), lambda t: load(o.hub, 'tech/data/t', t + '.json'), old, now)
    elif app == 'top100':
        new = top100(load(o.site, 'data/top100.json'), load(o.site, 'data/reports.json') or {}, old, now)
    else:
        if o.page:
            with open(o.page, encoding='utf-8') as f:
                raw = f.read()
        else:
            raw = subprocess.run(['curl', '-fsS', '-m', '10', '-A', 'Mozilla/5.0 seoks-apps', PAGE], check=True, capture_output=True, text=True).stdout
        raw = json.loads(raw)
        new = daily(raw, names(o.hub), old, now)
        import pool   # 글이 가져다 쓴 정보의 번호(from). 공개 창구에 있는 번호만 옮긴다. 비공개 번호는 그것만으로 샌다
        known = {i for d, _ in pool.files(o.hub) for x in d['items'] if not pool.faults(x) for i in pool.ids(x)}
        use = {clean(a['h']): sorted(known & {i for i in a['from'] if isinstance(i, str)}) for a in [*(raw['daily'].get('articles') or []), *(raw['daily'].get('res') or [])] if isinstance(a.get('from'), list)}
        new['items'] = [{**x, 'from': use[x['h']]} if x['day'] == raw['daily']['date'] and use.get(x['h']) else x for x in new['items']]
    if new is old:
        print(app, '새것 없음')
    else:
        put(o.hub, app, new)
        print('내놓음', app, f"{len(new['items'])}칸, 사실 {sum(len(i['facts']) for i in new['items'])}, 회사 {len({t for i in new['items'] for t in i['firms']})}")
