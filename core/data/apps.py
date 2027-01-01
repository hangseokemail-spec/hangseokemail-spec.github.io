#!/usr/bin/env python3
"""앱이 새로 알게 된 것을 공동 데이터 풀의 한 자리(core/data/apps/<앱>.json)에 내놓는다. AI를 부르지 않는다.
  python3 core/data/apps.py daily [--hub .] [--page <파일>]     apps.py drop <번호 ...>     python3 core/data/apps.py test
까닭과 꼴: core/data/apps/README.md (1/1 석스님 "각 앱이 각자의 로직으로 정보를 만들고 그걸 공동 데이터 풀로 보내서 같이 이용하고")"""
import argparse, datetime as dt, hashlib, json, os, re, subprocess, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = 'https://seoks.app/api/radar/daily'   # 잠금 없이 열리는 주소로만 읽는다. 여기 없는 판은 석스님이 아직 안 내신 것이라 내놓지 않는다
KEEP = 30                                    # 남기는 날수
# 사실로 내놓지 않는 문장: 판단, 전망, 앞 문장에 기대는 문장. 1/1 아스트라와 네온이 첫 판에서 찾은 것
THINK = re.compile(r'생각|본다|보인다|고자 한|좋겠|것이다|것으로|수 있|수 없|모른|전망|예상|추정|판단|목표|가능성|듯하|적정|싸 보|비싸')
LEAN = re.compile(r'^(그|이|저|둘|같은|거꾸로|이런|그런|여기|금리는|매출은|주가는|이익은)[가-힣]*\s')
WHEN = re.compile(r'(20\d\d년|\d{1,2}월|\d분기|상반기|하반기|최근 분기|지난해|올해)')
JOSA = r'(?:(?:은|는|이|가|을|를|의|와|과|도|에|로|으로|만|보다|에서|에게|처럼|까지|부터|라|라는|이라는|인)+(?![가-힣])|(?![가-힣A-Za-z]))'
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


def picked(a, know):
    """기사에 facts 칸이 있으면 그대로(글쓴이가 회사, 때, 출처를 따로 적은 것). 없으면 본문에서 확실한 문장만 고른다"""
    src = a.get('src') or []
    if 'facts' in a:
        for f in a['facts'] or []:
            S = [src[n - 1] for n in f.get('src') or [] if 0 < n <= len(src)]
            if f.get('t') and f.get('firms') and f.get('when') and S:
                yield {'t': clean(f['t']), 'firms': f['firms'], 'when': f['when'], 'src': S}
        return
    for b in a.get('body') or []:
        for p in b.get('p') or []:
            for s in re.sub(r'(다(?:\[\d+\])*\.(?:\*\*)?)\s+', r'\1\n', p).split('\n'):
                t, who = clean(s), firms(s, know)
                S = [src[n - 1] for n in dict.fromkeys(map(int, re.findall(r'\[(\d+)\]', s))) if 0 < n <= len(src)]
                when = WHEN.search(t)
                if len(who) != 1 or not S or not when or not re.search(r'\d', t) or THINK.search(t) or LEAN.search(t) or re.match(r'(그런데|반대로|다만|그리고|반면|또)\s', t) or re.match(r'\S+도\s', t):
                    continue   # 한 문장에 회사가 둘이면 출처가 누구 것인지 코드로 가릴 수 없다
                yield {'t': t, 'firms': who, 'when': when.group(0), 'src': S}


def item(a, day, kind, know):
    key = f"{day}-{sig(clean(a['h']))}"   # 차례가 바뀌어도 같은 글은 같은 번호
    know = {**know, **{n: t.upper() for n, t in LINK.findall('\n'.join(p for b in a.get('body') or [] for p in b.get('p') or [])) if len(n) >= 3}}   # 그 글에서 주소를 건 이름도 쓴다
    facts = [{'id': f"{key}-{sig(f['t'], 6)}", **f} for f in picked(a, know)]
    nxt = [{'d': x['d'], 't': clean(x['t']), 'firms': firms(x['t'], know)} for x in a.get('next') or []]
    return {'id': key, 'day': day, 'kind': kind, 'h': clean(a['h']), 'firms': sorted({t for x in facts + nxt for t in x['firms']}), 'facts': facts, 'view': clean(a.get('ans') or ''), 'next': nxt}


def daily(page, know, old, now):
    d = page.get('daily') or {}
    if not d.get('date') or not isinstance(d.get('articles'), list):
        raise SystemExit('공개된 판이 비어 있음')
    off = (old or {}).get('off', [])
    new = [item(a, d['date'], k, know) for k, L in (('기사', d['articles']), ('리서치', d.get('res') or [])) for a in L]   # 그날 글을 모두 내리면 그날 것도 비운다
    last = (dt.date.fromisoformat(d['date']) - dt.timedelta(days=KEEP)).isoformat()
    items = [x for x in new + [x for x in (old or {}).get('items', []) if last < x['day'] and x['day'] != d['date']] if x['id'] not in off]
    for x in items:
        x['facts'] = [f for f in x['facts'] if f['id'] not in off]
        x['firms'] = sorted({t for y in x['facts'] + x['next'] for t in y['firms']})
    if old and old['items'] == items:
        return old
    return {'v': 1, 'app': 'daily', 'name': 'Seoks Daily', 'at': now, 'url': '/daily/', 'use': '새 소식으로만 쓴다. facts는 출처가 달린 사실, view는 글쓴이의 의견. 숫자 계산과 매매 근거로 바로 쓰지 않는다. off에 든 번호는 거둬들인 것이니 이미 옮겨 적었으면 지운다', 'off': off, 'items': items}


def put(hub, app, obj):
    p = os.path.join(hub, 'core/data/apps', app + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def test():
    know = {'포티넷': 'FTNT', '마이크론': 'MU'}
    body = ['[메타](/top100/#co-meta)의 3분기 매출은 10% 늘었다[2]. 포티넷은 2026년에 20% 늘었다[1]. 포티넷은 2027년 30% 오를 전망이다[1]. 포티넷의 적정 주가는 2월 기준 120달러라고 판단한다[1]. 마이크론은 5월에 5% 내렸다. 포티넷은 20% 늘었다[1]. 포티넷도 3월에 9% 올랐다[1].',
            '마이크론은 11월에 17% 내렸고, 포티넷은 5% 내렸다[1]. 마이크론테크는 11월에 5% 내렸다[1]. 메타버스 시장은 3월에 9% 컸다[1]. 마이크론은 4월에 8% 올랐다[9]. 금리는 3월에 5.5%로, 포티넷보다 낮다[1].']
    art = {'h': '제목', 'ans': '사지 않는 것이 좋다고 생각한다.', 'src': [{'t': '가', 'u': 'u1'}, {'t': '나', 'u': 'u2'}], 'next': [{'d': '2월 초', 't': '포티넷 실적에서 본다'}], 'body': [{'p': body}]}
    page = {'daily': {'date': '2027-01-01', 'articles': [art, {**art, 'h': '둘째'}]}}
    a = daily(page, know, None, 'T1'); x = a['items'][0]
    assert [(f['t'], f['firms'], f['when'], f['src'][0]['u']) for f in x['facts']] == [('메타의 3분기 매출은 10% 늘었다.', ['META'], '3분기', 'u2'), ('포티넷은 2026년에 20% 늘었다.', ['FTNT'], '2026년', 'u1')], x['facts']
    assert x['firms'] == ['FTNT', 'META'] and x['view'].endswith('생각한다.')   # 버린 문장의 회사(MU)는 남지 않는다
    assert daily(page, know, a, 'T2')['at'] == 'T1'   # 같은 판이면 낸 시각이 그대로다
    two = {'daily': {'date': '2027-01-01', 'articles': [page['daily']['articles'][1]]}}
    assert [i['id'] for i in daily(two, know, a, 'T')['items']] == [a['items'][1]['id']]   # 앞 글을 내려도 뒤 글의 번호는 그대로다
    assert daily({'daily': {'date': '2027-01-01', 'articles': []}}, know, a, 'T')['items'] == []
    nxt = {'daily': {**page['daily'], 'date': '2027-01-02'}}
    b = daily(nxt, know, a, 'T3'); assert len(b['items']) == 4
    c = daily(nxt, know, {**b, 'off': [x['id'], b['items'][0]['facts'][0]['id']]}, 'T4')   # 거둔 글과 사실은 다음 판에서도 돌아오지 않는다
    assert len(c['items']) == 3 and len(c['items'][0]['facts']) == 1 and c['at'] == 'T4'
    f = daily({'daily': {'date': '2027-01-01', 'articles': [{**art, 'facts': [{'t': '두 회사 합계', 'firms': ['MU', 'FTNT'], 'when': '2026년 3분기', 'src': [1, 2]}, {'t': '때가 없음', 'firms': ['MU'], 'src': [1]}]}]}}, know, None, 'T')
    assert [y['t'] for y in f['items'][0]['facts']] == ['두 회사 합계']   # 글쓴이가 적은 facts가 있으면 본문에서 고르지 않는다
    try:
        daily({'ok': True, 'daily': None}, know, a, 'T')
        raise AssertionError
    except SystemExit:
        pass
    print('통과')


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('what', choices=('daily', 'drop', 'test')); q.add_argument('id', nargs='*'); q.add_argument('--hub', default=HUB); q.add_argument('--page')
    o = q.parse_args()
    if o.what == 'test':
        sys.exit(test())
    path = os.path.join(o.hub, 'core/data/apps/daily.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
    if o.what == 'drop':   # 틀린 글이나 사실을 거둔다. 읽는 앱은 off를 보고 지운다
        ids = {x['id'] for x in old['items']} | {f['id'] for x in old['items'] for f in x['facts']}
        if not o.id or set(o.id) - ids:
            sys.exit('없는 번호: ' + ' '.join(set(o.id) - ids))
        old['off'] = sorted({*old.get('off', []), *o.id})
        old['items'] = [{**x, 'facts': [f for f in x['facts'] if f['id'] not in old['off']]} for x in old['items'] if x['id'] not in old['off']]
        old['at'] = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes')
        put(o.hub, 'daily', old)
        sys.exit(print('거둠', *o.id))
    if o.page:
        with open(o.page, encoding='utf-8') as f:
            raw = f.read()
    else:
        raw = subprocess.run(['curl', '-fsS', '-m', '10', '-A', 'Mozilla/5.0 seoks-apps', PAGE], check=True, capture_output=True, text=True).stdout
    new = daily(json.loads(raw), names(o.hub), old, dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'))
    if new is old:
        print('새 판 없음')
    else:
        put(o.hub, 'daily', new)
        print('내놓음', new['items'][0]['day'] if new['items'] else '빈 판', f"글 {len(new['items'])}, 사실 {sum(len(i['facts']) for i in new['items'])}, 회사 {len({t for i in new['items'] for t in i['firms']})}")
