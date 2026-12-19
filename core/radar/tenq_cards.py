#!/usr/bin/env python3
"""실적 레이더 '10-Q 정독' 칸 — 글(<키>.card.json)의 자리표에 숫자(<키>.num.json)를 꽂아 회사 카드에 붙인다(코드, AI 0).

  python3 core/radar/tenq_cards.py --check                       # 자리표·손 숫자·쪽 검사
  python3 core/radar/tenq_cards.py --patch-public radar/index.html   # 공개 화면에 바로(code_cards.patch_public가 apply를 같이 부름)
v2_build.py(정식·--from-radar)와 code_cards.patch_public이 apply()를 부르므로 다음 빌드·매일 12:20 갱신에도 남는다.
같은 분기(fq)의 카드에만 붙는다 — 새 분기가 나오면 저절로 빠진다.
자리표 {칸.때:모양}: 때 = now·prev·yago·q1, 모양 = eok(억 달러)·pct0·pct1·spct0·spct1(부호)·day(일)·n0·n1
"""
import argparse, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
DIR = os.path.join(HERE, 'tenq')
TOK = re.compile(r'\{([a-z0-9_]+)\.(now|prev|yago|q1):([a-z0-9]+)\}')
TAGS = ('풀림', '남음', '커짐')
OK_DATE = re.compile(r'\d{4}년 \d{1,2}월|\d{1,2}~\d{1,2}월|\d{4} 회계연도|FY\d\d|\d분기|\d{1,2}/\d{1,2}|\d{1,2}월|10-[QK]|H200|1년|10%(?=를? 넘| 이상)|14주|98일|20\d\d')


def parts(v, f):
    """→ (글자, 단위)"""
    if f == 'eok':
        return f'{v / 1e8:,.0f}', '억 달러'
    if f in ('pct0', 'pct1'):
        return f'{v:.{f[-1]}f}', '%'
    if f in ('spct0', 'spct1'):
        return f'{v:+.{f[-1]}f}', '%'
    if f == 'day':
        return f'{v:.0f}', '일'
    if f in ('n0', 'n1'):
        return f'{v:,.{f[-1]}f}', ''
    raise SystemExit(f'모르는 모양 {f}')


def fill(s, N):
    def r(m):
        x = N.get(m[1], {}).get(m[2])
        if not isinstance(x, (int, float)):
            raise SystemExit(f'숫자 없음 {m[0]}')
        return ''.join(parts(x, m[3]))
    return TOK.sub(r, s)


def cite_pages(x, N, cites):
    ps = set()
    for r in x.get('refs') or []:
        pg = ((N.get(r) or {}).get('src', {}).get('now') or {}).get('page')
        if pg:
            ps.add(pg)
    for c in x.get('cites') or []:
        ps.add(cites[c][0])
    return sorted(ps)


def build(key):
    c = json.load(open(os.path.join(DIR, key + '.card.json'), encoding='utf-8'))
    n = json.load(open(os.path.join(DIR, key + '.num.json'), encoding='utf-8'))
    N, C = n['num'], n['cites']
    con = [{'q': x['q'], 'tag': x['tag'], 'a': fill(x['a'], N), 'next': fill(x['next'], N), 'p': cite_pages(x, N, C)} for x in c['concerns']]
    tab = []
    for r in c['table']:
        v = N[r['id']]
        row = {'k': r['k']}
        for d in ('now', 'prev', 'yago'):
            row[d] = ''.join(parts(v[d], r['f'])).replace(' 달러', '') if isinstance(v.get(d), (int, float)) else None
        pg = (v.get('src', {}).get('now') or {}).get('page')
        row['p'] = pg
        row['calc'] = v.get('calc')
        tab.append(row)
    cnt = {t: sum(1 for x in con if x['tag'] == t) for t in TAGS}
    return c, n, {'form': n['form'], 'filed': n['filed'], 'url': n['docs']['now']['url'], 'line': fill(c['line'], N), 'keep': fill(c['verdict']['keep'], N), 'count': cnt,
                  'concerns': con, 'table': tab, 'risk': [{'text': x['text'], 'p': cite_pages(x, N, C)} for x in c['risk']],
                  'next': [{'what': x['what'], 'look': fill(x['look'], N)} for x in c['next']], 'next_when': c['next_when']}


def ask(path):
    """브리프 지정 꼭지(core/brief/asks/<판>.json) 만들기 — 글의 자리표를 카드 숫자 토큰 ⟦card:<id>#n⟧으로. 값·태그·쪽은 num.json에서."""
    a = json.load(open(path, encoding='utf-8'))
    key = os.path.basename(path)[:-len('.ask.json')]
    c, n, card = build(key)
    N, eid = n['num'], a['card']['event_id']
    nums, seen = [], {}
    def r(m):
        k = m[0]
        if k not in seen:
            x = N[m[1]]
            v, u = parts(x[m[2]], m[3])
            sr = (x.get('src') or {}).get(m[2]) or {}
            dk = m[2] if m[2] in n['docs'] else 'now'
            nums.append({'v': v, 'u': u, 'what': m[1] + '.' + m[2], 'date': n['docs'][dk]['end'], 'src': sr.get('tag') or x.get('calc'), 'page': sr.get('page')})
            seen[k] = len(nums)
        return f'⟦card:{eid}#{seen[k]}⟧'
    def walk(o):
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        if isinstance(o, str):
            return n['docs'][o[1:]]['url'] if o.startswith('@') and o[1:] in n['docs'] else TOK.sub(r, o)
        return o
    hot = walk(a['hot'])
    hot['cards'] = [eid]
    cd = dict(a['card'], nums=nums, src=[{'name': '엔비디아 10-Q(SEC)', 'url': n['docs']['now']['url'], 'grade': 'A', 'src_key': 'sec:10-Q'}])
    out = {'ed': a['ed'], 'cards': [cd], 'asks': [{'id': a['rid'], 'who': a['who'], 'ask': a['ask'], 'order': a['order'], 'card': eid, 'axis': hot['axis'], 'titles': a['titles'], 'hot': hot,
           'concerns': [{'q': x['q'], 'tag': x['tag'], 'a': x['a'], 'p': x['p'], 'next': x['next']} for x in card['concerns']], 'count': card['count'], 'editor': a['editor'],
           'radar': '/radar/v3/c/' + n['ticker'] + '.html'}],
           '_설명': '석스님 지정 꼭지 — brief_select.py slate가 그날 핫이슈 한 자리로 꼭 넣고(총 건수는 그대로), 기자는 hot(초안)·concerns(우려별 판정 재료 — 숫자는 글에 직접 옮기지 말고 cards[].nums 토큰으로)·editor를 주 재료로 쓴다. 만드는 코드: core/radar/tenq_cards.py --ask'}
    p = os.path.join(HUB, 'core', 'brief', 'asks', a['ed'] + '.json')
    old = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
    if old:  # 같은 날 다른 지정 꼭지는 지킨다
        out['cards'] += [x for x in old.get('cards') or [] if x.get('event_id') != eid]
        out['asks'] += [x for x in old.get('asks') or [] if x.get('id') != a['rid']]
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(p, '숫자', len(nums))


def lint(c):
    """손으로 친 숫자 찾기 — 자리표와 날짜·회계연도·양식 이름을 뺀 나머지 숫자."""
    bad = []
    def walk(o, path=''):
        if isinstance(o, dict):
            for k, v in o.items():
                if k not in ('id', 'f', 'refs', 'cites', 'key', 'by', '_note', 'patch'):
                    walk(v, path + '.' + k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f'{path}[{i}]')
        elif isinstance(o, str):
            left = OK_DATE.sub('', TOK.sub('', o))
            if re.search(r'\d', left):
                bad.append(f'{path}: {left[:80]}')
    walk(c)
    bad += [f'판정 {x["tag"]}' for x in c['concerns'] if x['tag'] not in TAGS]
    return bad


def _verdict(c, n):
    return {'line': fill(c['verdict']['line'], n['num']), 'why': list(c['verdict']['why']),
            'note': f"10-Q({n['filed'][5:].replace('-', '/')}) 정독 반영"}


def verdict_patch(tk, co):
    """이 회사·이 분기의 10-Q 정독 카드가 갈아 끼우는 판정 칸(line·why·note) — 없으면 None.
    v2_build.finalize가 숫자 확정 뒤 판정을 다시 낼 때 apply와 같은 내용을 다시 입히려고 쓴다(12/20 P0)."""
    if not co or co.get('status') != 'reported' or not co.get('fq'):
        return None
    key = f"{tk}-{co['fq']}"
    if not os.path.exists(os.path.join(DIR, key + '.card.json')):
        return None
    c, n, _ = build(key)
    return _verdict(c, n)


def apply(out, hub=None):
    k = 0
    for p in sorted(glob.glob(os.path.join(DIR, '*.card.json'))):
        key = os.path.basename(p)[:-len('.card.json')]
        tk, fq = key.rsplit('-', 1)
        co = out.get('companies', {}).get(tk)
        if not co or co.get('fq') != fq or co.get('status') != 'reported':
            if co:
                co.pop('tenq', None)
            continue
        c, n, card = build(key)
        co['tenq'] = card
        co.setdefault('verdict', {}).update(_verdict(c, n))
        P = c.get('patch') or {}
        def sub(xs, fld, fixes):
            for x in xs or []:
                for a, b in fixes or []:
                    if isinstance(x, dict) and a in (x.get(fld) or '') and b not in x[fld]:
                        x[fld] = x[fld].replace(a, b)
        sub(co.get('prepared'), 'ko', P.get('prepared_fix'))
        sub(co.get('changed'), 'text', P.get('changed_fix'))
        co['watch'] = [w for w in co.get('watch') or [] if not any(d in w for d in P.get('watch_drop') or [])]
        co['risk_new'] = [next((b for a, b in P.get('risk_fix') or [] if a == w), w) for w in co.get('risk_new') or []]
        k += 1
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--patch-public')
    ap.add_argument('--ask', help='브리프 지정 꼭지 글 틀(tenq/<키>.ask.json)')
    ap.add_argument('--hub', default=HUB)
    a = ap.parse_args()
    if a.check:
        bad = 0
        for p in glob.glob(os.path.join(DIR, '*.card.json')):
            key = os.path.basename(p)[:-len('.card.json')]
            c, n, card = build(key)
            b = lint(c)
            bad += len(b)
            print(key, '· 우려', card['count'], '· 표', len(card['table']), '· 손 숫자', b or '없음')
            for x in card['concerns']:
                print(f"  [{x['tag']}] {x['q']} (쪽 {x['p']})\n     {x['a']}\n     → {x['next']}")
        sys.exit(1 if bad else 0)
    if a.ask:
        ask(a.ask)
    if a.patch_public:
        sys.path.insert(0, HERE)
        import code_cards
        code_cards.patch_public(a.patch_public, a.hub)


if __name__ == '__main__':
    main()
