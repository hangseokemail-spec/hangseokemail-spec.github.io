#!/usr/bin/env python3
"""앱이 새로 알게 된 것을 공동 데이터 풀의 한 자리(core/data/apps/<앱>.json)에 내놓는다. AI를 부르지 않는다.
  python3 core/data/apps.py daily [--hub .] [--page <파일>]     python3 core/data/apps.py test
까닭과 꼴: core/data/apps/README.md (1/1 석스님 "각 앱이 각자의 로직으로 정보를 만들고 그걸 공동 데이터 풀로 보내서 같이 이용하고")"""
import argparse, datetime as dt, json, os, re, subprocess, sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGE = 'https://seoks.app/api/radar/daily'   # 잠금 없이 열리는 주소로만 읽는다. 여기 없는 판은 석스님이 아직 안 내신 것이라 내놓지 않는다
KEEP = 30                                    # 남기는 날수
THINK = re.compile(r'(생각한다|생각이다|본다|보인다|고자 한다|좋겠다|것이다|수 있다|모른다)[.\s]*$')   # 글쓴이의 판단은 사실로 내놓지 않는다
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
    found = {t.upper() for _, t in LINK.findall(text)}
    plain = LINK.sub(r'\1', text)
    for n in sorted(know, key=len, reverse=True):   # 긴 이름부터 찾고 지워, 짧은 이름이 그 안에서 다시 걸리지 않게
        pat = r'(?<![가-힣A-Za-z])' + re.escape(n)
        if re.search(pat, plain):
            found.add(know[n])
            plain = re.sub(pat, ' ', plain)
    return sorted(found)


def clean(t):
    return re.sub(r'\s+', ' ', re.sub(r'\[\d+\]', '', LINK.sub(r'\1', t)).replace('**', '')).strip()


def alone(t):   # 앞 문장에 기대는 말머리를 뗀다
    return re.sub(r'^(그런데|반대로|다만|특히|그리고|반면|또)\s+', '', clean(t))


def item(a, day, i, kind, know):
    facts, src = [], a.get('src') or []
    linked = {n: t.upper() for n, t in LINK.findall(json.dumps([b.get('p') for b in a.get('body') or []], ensure_ascii=False))}
    know = {**know, **{n: t for n, t in linked.items() if len(n) >= 2}}
    for b in a.get('body') or []:
        for p in b.get('p') or []:
            for s in re.sub(r'(다(?:\[\d+\])*\.(?:\*\*)?)\s+', r'\1\n', p).split('\n'):
                ref = [int(n) for n in re.findall(r'\[(\d+)\]', s)]
                who = firms(s, know)
                if who and ref and re.search(r'\d', clean(s)) and not THINK.search(clean(s)):
                    facts.append({'t': alone(s), 'firms': who, 'src': [src[n - 1] for n in dict.fromkeys(ref) if 0 < n <= len(src)]})
    nxt = [{'d': x['d'], 't': clean(x['t']), 'firms': firms(x['t'], know)} for x in a.get('next') or []]
    who = sorted({t for x in facts + nxt for t in x['firms']})
    return {'id': f'{day}-{kind}{i}', 'day': day, 'kind': kind, 'h': clean(a['h']), 'firms': who, 'facts': [f for f in facts if f['src']], 'view': clean(a.get('ans') or ''), 'next': nxt}


def daily(page, know, old, now):
    d = page.get('daily') or {}
    if not d.get('date') or not d.get('articles'):
        raise SystemExit('공개된 판이 비어 있음')
    new = [item(a, d['date'], i, k, know) for k, L in (('기사', d['articles']), ('리서치', d.get('res') or [])) for i, a in enumerate(L, 1)]
    last = (dt.date.fromisoformat(d['date']) - dt.timedelta(days=KEEP)).isoformat()
    items = new + [x for x in (old or {}).get('items', []) if last < x['day'] and x['day'] != d['date']]
    if old and old['items'] == items:
        return old
    return {'v': 1, 'app': 'daily', 'name': 'Seoks Daily', 'at': now, 'url': '/daily/', 'use': '새 소식으로만 쓴다. facts는 출처가 달린 사실, view는 글쓴이의 의견. 숫자 계산과 매매 근거로 바로 쓰지 않는다', 'items': items}


def put(hub, app, obj):
    p = os.path.join(hub, 'core/data/apps', app + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def test():
    know = {'포티넷': 'FTNT', '마이크론': 'MU', '마이크론테크': 'XX'}
    page = {'daily': {'date': '2027-01-01', 'articles': [{'h': '제목', 'ans': '사지 않는 것이 좋다고 생각한다.', 'src': [{'t': '가', 'u': 'u1'}, {'t': '나', 'u': 'u2'}], 'next': [{'d': '2월 초', 't': '포티넷 실적에서 본다'}],
            'body': [{'p': ['[메타](/top100/#co-meta)의 매출은 10% 늘었다[2]. 포티넷은 20% 늘었다[1]. 포티넷은 30% 더 오를 것으로 본다[1]. 마이크론은 5% 내렸다. **메타는 3배가 됐다[9].**']}]}]}}
    a = daily(page, know, None, 'T1')
    x = a['items'][0]
    assert [(f['t'], f['firms'], f['src'][0]['u']) for f in x['facts']] == [('메타의 매출은 10% 늘었다.', ['META'], 'u2'), ('포티넷은 20% 늘었다.', ['FTNT'], 'u1')], x['facts']   # 의견, 출처 없는 줄, 없는 출처 번호는 빠진다
    assert x['next'][0]['firms'] == ['FTNT'] and x['view'].endswith('생각한다.')
    assert daily(page, know, a, 'T2')['at'] == 'T1'   # 같은 판이면 낸 시각이 그대로다
    page['daily']['date'] = '2027-01-02'
    assert [i['day'] for i in daily(page, know, a, 'T3')['items']] == ['2027-01-02', '2027-01-01']
    try:
        daily({'ok': True, 'daily': None}, know, a, 'T')
        raise AssertionError
    except SystemExit:
        pass
    print('통과')


if __name__ == '__main__':
    q = argparse.ArgumentParser()
    q.add_argument('what', choices=('daily', 'test')); q.add_argument('--hub', default=HUB); q.add_argument('--page')
    o = q.parse_args()
    if o.what == 'test':
        sys.exit(test())
    if o.page:
        with open(o.page, encoding='utf-8') as f:
            raw = f.read()
    else:
        raw = subprocess.run(['curl', '-fsS', '-m', '30', '-A', 'Mozilla/5.0 seoks-apps', PAGE], check=True, capture_output=True, text=True).stdout
    path = os.path.join(o.hub, 'core/data/apps/daily.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else None
    new = daily(json.loads(raw), names(o.hub), old, dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'))
    if new is old:
        print('새 판 없음')
    else:
        put(o.hub, 'daily', new)
        print('내놓음', new['items'][0]['day'], f"글 {len(new['items'])}, 사실 {sum(len(i['facts']) for i in new['items'])}, 회사 {len({t for i in new['items'] for t in i['firms']})}")
