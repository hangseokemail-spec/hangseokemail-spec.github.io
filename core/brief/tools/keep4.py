#!/usr/bin/env python3
"""기자가 찾은 글과 낸 원고를 비공개 장부에 모은다(12/29 석스님 20:58 "이렇게 찾은 글들은 잘 모아두고.. 글로 채택된 원본도 잘 모아놓고").

날마다 공개한 뒤 한 번, 고쳐 다시 공개했으면 또 한 번 돌린다. 같은 판은 다시 써서 겹치지 않는다. AI를 부르지 않는다.
    python3 core/brief/tools/keep4.py <판> <심사 폴더> <seoks-ledger 폴더> [--no-web]
        심사 폴더의 글.json(기자가 낸 그대로), 짝, 아스트라, 오퍼스, 고침, 비용.json과 텔레그램.json, 그리고 허브의 공개 판을 읽어
        <장부>/brief/원본/<판>/ 에
          원고.json       낸 원고 전부. 실렸으면 rank와 실린 제목
          실린판.json     공개된 판 그대로
          심사/           순위와 윤문, 고친 기록
          텔레그램.jsonl  기자가 고른 텔레그램 원문(방, 시각, 주소, 전문)
          자료.jsonl      글마다 쓴 출처(이름, 주소, 날짜, 열린 것은 본문)
        <장부>/brief/원본/목록.jsonl 에 글마다 한 줄(날짜, 기자, 제목, 회사, 순위, 자료 수)
    python3 core/brief/tools/keep4.py find <장부 폴더> <낱말…>     날짜, 기자, 회사, 제목으로 찾기
    python3 core/brief/tools/keep4.py count <seoks-ledger 폴더> [호 수]    # 자리마다 낸 글과 실린 글, 겹친 묶음
남의 글 전문이 들어가므로 공개 저장소에는 절대 두지 않는다.
"""
import concurrent.futures as cf
import html
import json
import os
import re
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet4 as S4  # noqa: E402

HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
MAX = 30000


def rd(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError:
        return d


def page(u):
    """출처의 본문. 안 열리면 까닭만 적는다(로그인이나 차단을 돌아가지 않는다)"""
    try:
        if not re.match(r'https?://', u or ''):
            return {'ok': False, 'why': '주소 없음'}
        q = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(q, timeout=20) as r:
            kind, b = r.headers.get('Content-Type') or '', r.read(3_000_000)
        if 'html' not in kind and 'text' not in kind:
            return {'ok': False, 'why': kind[:40]}
        m = re.search(rb'charset=["\']?([\w-]+)', kind.encode() + b[:3000])
        t = b.decode(m.group(1).decode() if m else 'utf-8', 'replace')
        t = re.sub(r'(?is)<(script|style|nav|footer|header|svg|noscript)\b.*?</\1>', ' ', t)
        t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?i)</(p|div|h\d|li|tr)>|<br\s*/?>', '\n', t)))
        t = re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t\xa0]+', ' ', t)).strip()
        return {'ok': len(t) > 300, 'text': t[:MAX]}
    except Exception as e:
        return {'ok': False, 'why': str(e)[:80]}


def hit(x, hot):
    """원고 → 실린 글. 중심 출처나 제목이 같거나, 기자 이름이 맞거나, 고치면서 중심 출처를 원고의 다른 출처로 바꾼 것"""
    u = (x.get('main') or {}).get('url')
    who = S4.byline(x['desk'])['reporter'] if x.get('desk') in S4.DESKS else None
    for f in (lambda h: u and (h.get('main') or {}).get('url') == u and h.get('writer') == x.get('writer'), lambda h: h['title'] == x['title'], lambda h: who and h.get('reporter') == who, lambda h: h.get('writer') == x.get('writer') and (h.get('main') or {}).get('url') in [q.get('url') for q in x.get('src') or []]):
        for h in hot:
            if f(h):
                return h
    return None


def dump(p, rows):
    with open(p, 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)


def keep(ed, src, led, web=True, hub=HUB):
    items = rd(os.path.join(src, '글.json'))
    if not items:
        raise SystemExit('글.json이 없음')
    out = os.path.join(led, 'brief', '원본', ed)
    os.makedirs(os.path.join(out, '심사'), exist_ok=True)
    pub = os.path.join(hub, 'core', 'brief', 'editions', ed + '.json')
    hot = ((rd(pub) or {}).get('front') or {}).get('hot') or []
    if hot:
        shutil.copyfile(pub, os.path.join(out, '실린판.json'))
    for n in ('짝', '아스트라', '오퍼스', '총평', '총평-앞', '총평지적', '고침', '비용'):
        if os.path.exists(os.path.join(src, n + '.json')):
            shutil.copyfile(os.path.join(src, n + '.json'), os.path.join(out, '심사', n + '.json'))
    tg = {r['no']: r for r in rd(os.path.join(src, '텔레그램.json'), [])}
    old = {}
    if os.path.exists(os.path.join(out, '자료.jsonl')):
        old = {r['url']: r for r in map(json.loads, open(os.path.join(out, '자료.jsonl'), encoding='utf-8')) if r.get('ok')}
    refs, picks, line = {}, {}, []
    for x in items:
        h = hit(x, hot)
        who = (h or {}).get('reporter') or (S4.byline(x['desk'])['reporter'] if x.get('desk') in S4.DESKS else x.get('writer'))
        x['실림'] = {'rank': h['rank'], 'title': h['title']} if h else None
        for s in [x.get('main') or {}, *(x.get('src') or []), *((h or {}).get('src') or [])]:
            if s.get('url'):
                r = refs.setdefault(s['url'], {'url': s['url'], 'name': s.get('name'), 'at': s.get('at'), '글': []})
                x['title'] in r['글'] or r['글'].append(x['title'])
        for no in x.get('found') or []:
            no = no.get('no') if isinstance(no, dict) else no
            if no in tg:
                picks.setdefault(no, {**tg[no], '기자': []})['기자'].append(who)
        line.append({'date': ed, 'reporter': who, 'writer': x.get('writer'), 'desk': x.get('desk'), 'title': x['title'], 'rank': h['rank'] if h else None, 'put': h['title'] if h else None,
                     'us': [f"{c.get('name')}({c.get('t')})" for c in (h or x).get('us') or [] if isinstance(c, dict)],
                     'tg': len(x.get('found') or []), 'src': len(x.get('src') or [])})
    if web:
        todo = [u for u in refs if u not in old]
        with cf.ThreadPoolExecutor(8) as ex:
            for u, r in zip(todo, ex.map(page, todo)):
                refs[u].update(r)
    for u, r in old.items():
        if u in refs:
            refs[u].update({'ok': True, 'text': r.get('text')})
    json.dump(items, open(os.path.join(out, '원고.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    dump(os.path.join(out, '자료.jsonl'), refs.values())
    dump(os.path.join(out, '텔레그램.jsonl'), picks.values())
    idx = os.path.join(led, 'brief', '원본', '목록.jsonl')
    rest = [r for r in map(json.loads, open(idx, encoding='utf-8')) if r['date'] != ed] if os.path.exists(idx) else []
    dump(idx, sorted(rest + line, key=lambda r: (r['date'], r['rank'] or 99)))
    return f"{ed}: 원고 {len(items)}편(실림 {sum(1 for r in line if r['rank'])}), 텔레그램 {len(picks)}건, 출처 {len(refs)}곳(본문까지 {sum(1 for r in refs.values() if r.get('ok'))})"


def count(led, n=7):
    """최근 n호에서 자리마다 낸 글과 실린 글, 심사가 같은 소재로 묶은 수(12/29 21:53 석스님 "어느정도 룰이 있는게 좀 더 다양할것 같아"가 맞는지 본다)"""
    d = os.path.join(led, 'brief', '원본')
    with open(os.path.join(d, '목록.jsonl'), encoding='utf-8') as f:
        rs = [json.loads(x) for x in f]
    days = sorted({r['date'] for r in rs})[-n:]
    got = {}
    for r in rs:
        if r['date'] in days:
            g = got.setdefault(r['reporter'], [0, 0])
            g[0] += 1
            g[1] += bool(r['rank'])
    out = [f"{days[0]}부터 {days[-1]}까지 {len(days)}호"] + [f'- {w}: 낸 글 {a}, 실린 글 {b}' for w, (a, b) in sorted(got.items(), key=lambda x: (-x[1][1], -x[1][0], x[0]))]
    out += [f'- {S4.DESKS[k][1]} {S4.DESKS[k][2]}: 낸 글 없음' for k in S4.DESKS if f'{S4.DESKS[k][1]} {S4.DESKS[k][2]}' not in got]
    for ed in days:
        same = {tuple(sorted(q)) for w in ('아스트라', '오퍼스') for q in (rd(os.path.join(d, ed, '심사', w + '.json')) or {}).get('same') or []}
        out.append(f'- {ed} 같은 소재로 묶인 것 {len(same)}')
    return '\n'.join(out)


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        s, l, b = (os.path.join(t, n) for n in ('s', 'l', 'h'))
        os.makedirs(s), os.makedirs(os.path.join(b, 'core/brief/editions'))
        w = lambda p, d: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False)  # noqa: E731
        w(os.path.join(s, '글.json'), [{'writer': '오퍼스', 'desk': '오퍼스2', 'title': '가', 'main': {'url': 'https://a.b/1'}, 'src': [{'url': 'https://a.b/2', 'name': '나'}], 'found': ['T001', {'no': 'T009'}]}, {'writer': '아스트라', 'desk': '아스트라1', 'title': '다', 'us': [{'name': '뉴코어', 't': 'NUE'}]}])
        w(os.path.join(s, '텔레그램.json'), [{'no': 'T001', 'room': '방', 'text': '글'}])
        w(os.path.join(b, 'core/brief/editions/2026-12-30.json'), {'front': {'hot': [{'rank': 1, 'title': '새 제목', 'writer': '오퍼스', 'reporter': '앤트로픽 서담', 'main': {'url': 'https://a.b/1'}}]}})
        for _ in 1, 2:
            m = keep('2026-12-30', s, l, web=False, hub=b)
        assert '원고 2편(실림 1), 텔레그램 1건, 출처 2곳' in m, m
        r = [json.loads(x) for x in open(os.path.join(l, 'brief/원본/목록.jsonl'), encoding='utf-8')]
        z = count(l)
        assert '앤트로픽 서담: 낸 글 1, 실린 글 1' in z and '오픈AI 윤슬: 낸 글 1, 실린 글 0' in z and '메타 나래: 낸 글 없음' in z and '묶인 것 0' in z, z
        assert len(r) == 2 and r[0]['put'] == '새 제목' and r[1]['rank'] is None and r[1]['us'] == ['뉴코어(NUE)']
    print('keep4 시험 통과')
    return 0


def main():
    c = sys.argv[1:]
    if c == ['selftest']:
        return selftest()
    if c[:1] == ['find'] and len(c) > 2:
        for r in open(os.path.join(c[1], 'brief', '원본', '목록.jsonl'), encoding='utf-8'):
            if all(w in r for w in c[2:]):
                r = json.loads(r)
                print(r['date'], f"{r['rank']}위" if r['rank'] else '안 실림', r['reporter'], '「' + (r['put'] or r['title']) + '」', ', '.join(r['us']))
        return 0
    if c[:1] == ['count'] and len(c) > 1:
        print(count(c[1], int(c[2]) if len(c) > 2 else 7))
        return 0
    a = [x for x in c if not x.startswith('--')]
    if len(a) != 3:
        print(__doc__)
        return 2
    if os.path.exists(os.path.join(a[2], 'core', 'brief', 'editions')):
        raise SystemExit('셋째 자리는 비공개 장부 폴더여야 함(공개 허브임)')
    print(keep(a[0], a[1], a[2], '--no-web' not in c))
    return 0


if __name__ == '__main__':
    sys.exit(main())
