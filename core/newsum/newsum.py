#!/usr/bin/env python3
"""소식 정리: 피클이 올리는 것과 그록봇이 보내는 것을 날마다 한 번 읽어 묶고 요약한다. 신문의 한 지면과 다른 AI가 읽는 장부가 여기서 함께 나온다.
석스님 12/29 08:01 "피클이 올려주는 정보랑 그록봇이 보내는 정보 합쳐서 한페이지 만들어서 브리프에 넣어줘. 이건 기자랑 상관없이 내용 요약 정리해서 넣어주고.. 그 내용은 다른 애들도 볼수 있게 공유하는 장치 만들고"

  newsum.py run  --nd <news-data> --ledger <seoks-ledger> [--ed 2026-12-30]   # 서버 작업 newsum
  newsum.py ask  --step write|verify …          # AI에게 줄 물음(비공개 자료가 들어 있으니 공개 저장소에 올리지 않는다)
  newsum.py put  --step write|verify --file 답.json --by 아스트라 …
  newsum.py done --ed …

차례: 재료 모으기(새로 수집하지 않고 이미 받아 둔 것만 읽음) → 아스트라가 묶고 요약 → 다른 AI가 원문과 대조 → 장부 newsum/와 신문 대기판.
- 한경 요약 원문은 유료 기사에서 나온 것이라 비공개 장부에도 옮기지 않는다. 우리 말로 새로 쓴 요약과 주소만 남긴다.
- 답은 재료의 번호(p1, g3)로만 원천을 가리킨다. 주소와 날짜는 코드가 붙이므로 지어낼 수 없다.
표준 라이브러리만.
"""
import argparse, datetime as dt, difflib, glob, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
INBOX = os.path.join(HUB, 'core', 'grok', 'inbox')
HOLD = os.path.join(HUB, 'core', 'brief', 'hold')
ORDERS = os.path.join(HUB, 'core', 'grok', 'ORDERS.md')
CHAT = os.path.join(HUB, 'core', 'agents', 'gemchat')
KST = dt.timezone(dt.timedelta(hours=9))
TOPICS = ('시장과 금리', 'AI와 반도체', '기업과 산업', '정책과 세계', '기술과 생활')
LEVELS = ('사실', '주장', '소문')
RELS = ('같음', '다름', '보탬')
XURL = re.compile(r'^https://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)$')
LEN = {'title': (10, 34), 'sum': (40, 130)}


def now():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8-sig') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


# ── 재료 ──
class Box:
    """한 판의 재료와 저장할 자리."""

    def __init__(self, ed, nd, ledger):
        self.ed, self.nd, self.ledger = ed, nd, ledger
        self.out = os.path.join(ledger, 'newsum')
        self.old = [jload(p) for p in sorted(glob.glob(os.path.join(self.out, 'days', '20*.json'))) if os.path.basename(p)[:10] < ed][-3:]
        self.old = [d for d in self.old if d]
        self.last = self.old[-1] if self.old else {}
        self.rows = self.pickle() + self.grok()
        self.by = {r['id']: r for r in self.rows}

    def path(self, kind):
        return os.path.join(self.out, 'draft', f'{self.ed}-{kind}.json')

    def after(self, key):
        """앞 판이 읽은 마지막 시각. 처음이면 판 날짜 새벽에서 36시간 전."""
        t = (self.last.get('until') or {}).get(key)
        return t or f'{dt.datetime.fromisoformat(self.ed) + dt.timedelta(hours=-31):%Y-%m-%d %H:%M}'

    def pickle(self):
        """피클 몫 셋: 한경 프리미엄(17:40, 22:20), 이그전 글(못 연 링크를 피클이 엶), 글로벌 리서치(16:30, 읽은 카드)."""
        out, seen, since = [], set(), self.after('p')
        for i in range(4, -1, -1):
            day = (dt.date.fromisoformat(self.ed) - dt.timedelta(days=i)).isoformat()
            for a in (jload(os.path.join(self.nd, 'data', 'raw', day, 'hankyung_evening.json')) or {}).get('articles') or []:
                if a.get('by') == 'pickle' and a.get('url') not in seen and str(a.get('time') or '') > since:
                    seen.add(a['url'])
                    out.append({'from': '피클', 'name': '한국경제', 'time': a['time'], 'url': a['url'], 'title': a['title'], 'text': a.get('summary') or '', 'tickers': a.get('tickers') or []})
        posts = jload(os.path.join(self.nd, 'data', 'archive', 'egzion', 'posts.json')) or {}
        for x in (posts.get('posts') or posts).values() if isinstance(posts, dict) else posts:
            t = str((x or {}).get('time') or '')[:16].replace('T', ' ')
            if t > since:
                b = x.get('blog') or {}
                out.append({'from': '피클', 'name': '이은택 블로그', 'time': t, 'url': b.get('url') or '', 'title': x.get('title') or b.get('title') or '', 'text': (b.get('text') or ' '.join(x.get('three') or []))[:1800], 'tickers': []})
        norm = lambda s: re.sub(r'[\W_]+', '', str(s))
        got = (jload(os.path.join(self.ledger, 'reports', 'global', 'index.json')) or {}).get('items') or []
        glob_ = {norm(x.get('title')) for x in (got.values() if isinstance(got, dict) else got)}
        for p in sorted(glob.glob(os.path.join(self.ledger, 'reports', 'cards', '20*', '*.json'))):
            c = jload(p) or {}
            t = str(c.get('made_at') or '')[:16].replace('T', ' ')
            if t > since and norm(c.get('title')) in glob_:
                out.append({'from': '피클', 'name': f'{c.get("broker")} 리포트', 'time': t, 'on': c.get('date'), 'url': c.get('url') or '', 'title': c.get('title'), 'text': f'{c.get("thesis")} 반대로 볼 점: {c.get("counter")}', 'tickers': c.get('tickers') or []})
        out.sort(key=lambda r: r['time'])
        return [{'id': f'p{i + 1}', **r} for i, r in enumerate(out)]

    def grok(self):
        since = self.last.get('ed') or (dt.date.fromisoformat(self.ed) - dt.timedelta(days=2)).isoformat()
        out, seen = [], {s['url'] for d in self.old for x in d['items'] for s in x['src']}
        for p in sorted(glob.glob(os.path.join(INBOX, '20*.json')) + glob.glob(os.path.join(INBOX, 'done', '20*.json')), key=os.path.basename):
            if not since < os.path.basename(p)[:10] <= self.ed or 'rocketesla' in p:
                continue
            for x in (jload(p) or {}).get('items') or []:
                u = str(x.get('url') or '')
                if not XURL.match(u) or u in seen or x.get('watch') and int(x.get('view') or 0) < 2:
                    continue
                seen.add(u)
                t = dt.datetime.fromisoformat(x['posted'].replace('Z', '+00:00')).astimezone(KST)
                out.append({'from': '그록봇', 'name': x['author'], 'time': f'{t:%Y-%m-%d %H:%M}', 'url': u, 'title': '', 'text': short(x.get('text') or x.get('ko') or ''),
                            **{k: x[k] for k in ('who', 'kind', 'src', 'rumor', 'contrarian', 'cut', 'tickers') if x.get(k)}})
        return [{'id': f'g{i + 1}', **r} for i, r in enumerate(out)]


# ── 물음 ──
WRITE = """너는 자료 정리 담당이다. 오늘은 {ed}다. 아래에 두 묶음의 재료가 있다. p로 시작하는 것은 피클이 올린 것(한국경제 유료 기사의 요약, 증권사 리포트, 전략가의 글)이고, g로 시작하는 것은 그록봇이 모은 X의 글이다. 둘을 합쳐 소식 목록 하나로 정리한다. 이 목록은 신문의 한 지면이 되고, 다른 AI들도 일의 재료로 읽는다.

해석이나 전망을 덧붙이지 않는다. 무슨 일이 있었는지, 누가 무엇을 말했는지만 정확하고 짧게 적는다.

묶고 고르기
- 같은 일을 다룬 것은 한 소식으로 묶고 refs에 번호를 모두 적는다. 그 소식에 가장 중요한 번호부터 적는다. 특히 p와 g가 같은 일을 다루는지 꼼꼼히 찾는다. 두 곳이 함께 전한 소식이 가장 쓸모 있다.
- 묶은 것 가운데 p와 g가 모두 있으면 rel을 적는다. 같음 = 같은 내용. 다름 = 숫자나 사실이나 판단이 서로 어긋남. 보탬 = 한쪽에만 있는 내용이 더 있음. sides에는 각각이 전한 것을 한 문장씩 적되, sum에 이미 쓴 말을 되풀이하지 말고 그쪽에만 있는 사실을 고른다. 어긋나면 어느 쪽이 맞다고 고르지 말고 무엇이 다른지 드러낸다.
- 중요한 차례로 18개에서 24개. 두 묶음에서 고루 고른다. 재료가 적으면 적게 낸다. 세상에 미치는 크기, 돈의 움직임, 새로움으로 잰다. 부동산 절세 상담, 홍보, 시세 중계, 농담, 매매 권유, 유명하지 않은 개인의 이야기는 뺀다.
- 앞서 정리한 소식이면 새로 더해진 것이 있을 때만 싣고, 새로운 것만 적는다.
- topic은 다섯 가운데 하나: 시장과 금리, AI와 반도체, 기업과 산업, 정책과 세계, 기술과 생활. 한 갈래에 몰리지 않게 갈래마다 둘 이상 싣도록 살핀다.

level: 사실 = 이미 일어났거나 발표된 일이고, 공시나 발표나 기자의 직접 취재로 뒷받침된다. 주장 = 누군가의 전망, 계산, 의견, 목표. 소문 = 이름을 밝히지 않은 말이거나 뒷받침이 없다. X의 글 하나뿐이고 원문을 웹 검색으로 찾지 못했으면 사실로 적지 않는다. 원문을 찾았으면 proof에 이름과 주소와 날짜를 적는다. 재료에 없는 이름, 숫자, 까닭은 proof에 적은 원문에 있을 때만 쓴다. 지어내지 않는다.

쓰기
- 한국어. 쉬운 말, 짧은 문장. 처음 나오는 회사나 용어는 두세 낱말로 푼다. title은 누가 무엇을 했는지 적는다. 전망이나 의견이면 누구의 말인지 sum에 밝힌다.
- p의 글은 유료 기사에서 나왔다. 문장을 옮기지 말고 사실만 뽑아 새 문장으로 쓴다.
- 숫자는 재료에 있는 그대로. 언제 일인지 헷갈릴 수 있으면 날짜를 적는다. g의 글은 원문이라 외국어가 많다. 끝에 '(뒤 줄임)'이 있으면 뒤가 더 있는 글이다.
- 줄표(—), 말줄임표, 가운데점 나열을 쓰지 않는다. 금리나 보험료의 수준은 %로, 오르내린 폭만 %포인트로 적는다(bp는 쓰지 않는다).

to_grok: 내일 그록봇이 고칠 것 네 줄까지. 오늘 g 재료에서 실제로 모자랐거나 틀린 것만 계정이나 검색어를 넣어 구체적으로(40~140자). p에 이미 있는 뉴스를 되풀이한 것이 많았으면 그것도 적는다. p의 내용은 옮기지 않는다.

JSON 하나로만 답한다:
{"line":"오늘 소식을 한 문장으로(20~45자)","items":[{"topic":"","title":"12~30자","sum":"50~110자, 한두 문장","level":"","refs":["p1","g3"],"rel":"p와 g가 모두 있을 때만, 아니면 빈 글","sides":{"p":"25~65자","g":"25~65자"} (rel이 있을 때만, 아니면 null),"proof":[{"name":"2~16자","url":"https://","at":"M/D"}],"tickers":[]}],"to_grok":[]}

앞서 정리한 소식: {past}

재료 {n}개:
{rows}
"""

VERIFY = """너는 이 글을 쓰지 않은 확인 담당이다. 아래 소식을 재료와 하나씩 대조한다. 재료에 글이 없고 주소만 있거나, 재료에 없는 말이 보이면 소식의 proof 주소와 재료의 원문을 열어 확인한다. 거기에 있으면 막지 않는다.
막을 것(block): 재료에 없는 말이나 숫자, 주어나 날짜나 조건이 바뀜, 전망이나 의견을 일어난 일처럼 씀, 서로 다른 일을 하나로 묶음, 두 곳이 어긋나는데 드러내지 않음, 옛일을 새 소식처럼 씀.
문장을 바꾸면 바로잡히면 fix에 고친 칸의 글 전체를 적는다(길이는 비슷하게, 재료에 있는 것만). level이 높으면 level에 낮춘 값을 적는다(사실 > 주장 > 소문). 문제가 없으면 ok만 true로 둔다. 후하게 봐주지 않되 취향으로 고치지 않는다.
JSON 하나로만 답한다. 모든 번호를 빠뜨리지 않는다. 맨 위 한 줄이 틀렸으면 line에 고친 문장(20~45자)을, 맞으면 빈 글을 적는다: {"line":"","rows":[{"n":1,"ok":true,"block":"","level":"","fix":{"title":"","sum":"","p":"","g":""}}]}

맨 위 한 줄: {line}
소식:
{items}

재료:
{rows}
"""


def fill(t, **k):
    for a, b in k.items():
        t = t.replace('{' + a + '}', b if isinstance(b, str) else json.dumps(b, ensure_ascii=False))
    return t


def short(t, n=1000):
    """X 글에서 재료를 줄인다. 짧은 주소는 읽을 것이 없고, 긴 글은 앞쪽에 요지가 있다(2026-12-29 연산 아끼기)."""
    t = re.sub(r'\s+', ' ', re.sub(r'https?://t\.co/\w+', '', str(t))).strip()
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + ' (뒤 줄임)'


def lines(rows):
    return '\n'.join(json.dumps({k: v for k, v in r.items() if v not in ('', [], None, False)}, ensure_ascii=False) for r in rows)


def ask(b, step, public=False):
    if step == 'write':
        past = [{'on': d['ed'], 'title': x['title']} for d in b.old for x in d['items']]
        return fill(WRITE, ed=b.ed, past=past or '없음', n=str(len(b.rows)), rows=lines(b.rows))
    pg = jload(b.path('write')) or {}
    use = {r for x in pg['items'] for r in x['refs']}
    rows = [r for r in b.rows if r['id'] in use]
    if public:        # 제미나이 채팅 일감은 공개 저장소를 지난다. 피클 쪽은 글을 빼고 주소만 준다
        rows = [{k: r.get(k) for k in ('id', 'name', 'time', 'url')} if r['from'] == '피클' else r for r in rows]
    items = [{'n': i + 1, **{k: x.get(k) for k in ('title', 'sum', 'level', 'refs', 'rel', 'sides', 'proof')}} for i, x in enumerate(pg['items'])]
    return fill(VERIFY, line=pg.get('line') or '', items=lines(items), rows=lines(rows))


# ── 검사 ──
def errors(pg, b):
    bad, used, items = [], set(), pg.get('items') or []
    if b.rows and len(items) < min(8, len(b.rows) // 8):
        bad.append(f'소식이 {len(items)}개뿐임')
    for i, x in enumerate(items, 1):
        refs = x.get('refs') or []
        rs = [b.by[r] for r in refs if r in b.by]
        if not refs or len(rs) != len(refs):
            bad.append(f'{i}: 재료에 없는 번호 {refs}')
            continue
        if used >= set(refs):        # 장 마감 기사처럼 여러 소식을 담은 글은 함께 쓸 수 있다
            bad.append(f'{i}: 다른 소식에 쓴 재료뿐임 {refs}')
        used |= set(refs)
        for k, (lo, hi) in LEN.items():
            if not lo <= len(str(x.get(k) or '')) <= hi:
                bad.append(f'{i}.{k}: {len(str(x.get(k) or ""))}자({lo}~{hi})')
        if x.get('topic') not in TOPICS or x.get('level') not in LEVELS:
            bad.append(f'{i}: topic이나 level 값이 틀림')
        both = len({r['from'] for r in rs}) == 2
        s = x.get('sides') or {}
        if both and (x.get('rel') not in RELS or any(not 15 <= len(str(s.get(k) or '')) <= 80 for k in 'pg')):
            bad.append(f'{i}: 두 곳이 함께 전한 소식은 rel과 sides(15~80자)가 있어야 함')
        if not both:
            x['rel'], x['sides'] = '', None
        for q in x.get('proof') or []:
            if not str(q.get('url') or '').startswith('https://') or XURL.match(q['url']) or not 2 <= len(str(q.get('name') or '')) <= 18:
                bad.append(f'{i}: proof는 X 밖의 이름(2~18자)과 주소')
        mine = ' '.join(str(v) for v in (x.get('sum'), *s.values()))
        for r in rs:
            if r['from'] == '피클':
                m = difflib.SequenceMatcher(None, mine, r['text'], autojunk=False).find_longest_match(0, len(mine), 0, len(r['text']))
                if m.size >= 32:
                    bad.append(f'{i}: 유료 기사 요약의 문장을 옮김 「{mine[m.a:m.a + m.size]}」')
    if not 15 <= len(str(pg.get('line') or '')) <= 50:
        bad.append('line: 15~50자가 아님')
    for w in ('—', '…', '매수하세요', '매도하세요'):
        if w in json.dumps(items, ensure_ascii=False):
            bad.append(f'쓰지 않는 말: {w}')
    return bad


# ── 넣기 ──
def put_write(b, pg, by):
    bad = errors(pg, b)
    if not bad:
        jsave(b.path('write'), {**pg, 'by': by})
        to_grok(b, pg)
        publish(b, [item(b, x, i) for i, x in enumerate(pg['items'], 1)], [], pg, None)      # 확인 전에도 다른 AI는 읽을 수 있게
    return bad


def put_verify(b, ans, by):
    pg = jload(b.path('write'))
    if not pg or by == pg['by']:
        return ['초안이 없거나, 쓴 AI가 스스로 확인하려 함']
    got = {int(r.get('n') or 0): r for r in ans.get('rows') or []}
    miss = [i for i in range(1, len(pg['items']) + 1) if i not in got]
    if miss:
        return [f'확인하지 않은 소식 {miss}']
    if 15 <= len(str(ans.get('line') or '')) <= 50:
        pg['line'] = ans['line']
    items, cut = [], []
    for i, x in enumerate(pg['items'], 1):
        r = got[i]
        f = {k: str(v).strip() for k, v in (r.get('fix') or {}).items() if v}
        fixed = bool(f)
        for k, v in f.items():
            lo, hi = LEN.get(k, (15, 80))
            if not lo <= len(v) <= hi:
                fixed = False
            elif k in LEN:
                x[k] = v
            elif k in 'pg' and x.get('sides'):
                x['sides'][k] = v
        if r.get('level') in LEVELS and LEVELS.index(r['level']) > LEVELS.index(x['level']):
            x['level'] = r['level']
        if r.get('block') and not fixed:
            cut.append({'title': x['title'], 'why': r['block']})
            continue
        items.append(item(b, x, len(items) + 1))
    publish(b, items, cut, pg, {'by': by, 'at': now().isoformat(timespec='minutes')})
    return []


def item(b, x, n):
    rs = [b.by[k] for k in x['refs']]
    return {'id': f'{b.ed}-{n:02d}', 'topic': x['topic'], 'title': x['title'], 'sum': x['sum'], 'level': x['level'], 'from': sorted({q['from'] for q in rs}),
            **({'rel': x['rel'], 'sides': x['sides']} if x.get('rel') else {}),
            'src': [{'name': q['name'], 'url': q['url'], 'at': q['time'], 'from': q['from']} for q in rs], 'proof': x.get('proof') or [], 'tickers': x.get('tickers') or []}


def publish(b, items, cut, pg, verified):
    n = {k: sum(r['from'] == k for r in b.rows) for k in ('피클', '그록봇')}
    day = {'v': 1, 'ed': b.ed, 'made': now().isoformat(timespec='minutes'), 'verified': verified, 'line': pg.get('line') or '', 'read': n,
           'until': {'p': max((r['time'] for r in b.rows if r['from'] == '피클'), default=b.after('p'))}, 'items': items, 'cut': cut}
    jsave(os.path.join(b.out, 'days', f'{b.ed}.json'), day)
    if verified:
        jsave(os.path.join(b.out, 'latest.json'), {'ed': b.ed, 'made': day['made'], 'n': len(items), 'file': f'newsum/days/{b.ed}.json', 'line': day['line']})
        jsave(os.path.join(HOLD, b.ed, 'x.json'), {k: day[k] for k in ('v', 'ed', 'verified', 'line', 'read', 'items')})


def to_grok(b, pg):
    """그록에게 남기는 글: 지시서의 「어제 지면을 만들고 나서」 칸을 새로 쓴다. 숫자는 코드가 센다."""
    try:
        t = open(ORDERS, encoding='utf-8').read()
    except OSError:
        return
    say = [re.sub(r'\s+', ' ', str(x)).replace('<', '').strip()[:200] for x in (pg.get('to_grok') or [])[:4] if str(x).strip()]
    g = [r for r in b.rows if r['from'] == '그록봇']
    use = {r for x in pg['items'] for r in x['refs']}
    head = f'- {b.ed} 판: 글 {len(g)}개를 읽고 {sum(r["id"] in use for r in g)}개를 썼다. 직접 본 사람이나 스스로 계산한 글 {sum(r.get("kind") in ("현장", "직접 계산") for r in g)}개.'
    mid = '\n'.join([head, *(f'{i + 1}. {x}' for i, x in enumerate(say))])
    t = re.sub(r'(<!-- NEXT -->\n).*?(\n<!-- /NEXT -->)', lambda m: m.group(1) + mid + m.group(2), t, flags=re.S)
    t = re.sub(r'(?m)^판: \*\*.*?\*\*', f'판: **{now():%Y-%m-%d %H:%M}**', t, count=1)
    with open(ORDERS, 'w', encoding='utf-8') as f:
        f.write(t)


# ── AI 부르기(서버) ──
def js(t):
    i, j = str(t).find('{'), str(t).rfind('}')
    return json.loads(t[i:j + 1])


def _cli():
    sys.path.insert(0, os.path.join(HUB, 'core', 'home'))
    import cli
    return cli


def codex(prompt, minutes=25):
    cli = _cli()
    with tempfile.TemporaryDirectory() as d:
        o = os.path.join(d, 'out.txt')
        r = subprocess.run([cli.codex_exe() or 'codex', 'exec', *cli.CODEX_SAFE, '-m', 'gpt-6.3-astra', '-c', 'model_reasoning_effort="high"', '--json', '-o', o, '-'],
                           input=prompt.encode('utf-8'), capture_output=True, timeout=minutes * 60, cwd=d)
        if r.returncode or not os.path.exists(o):
            raise RuntimeError(f'codex {r.returncode}: {(r.stderr or r.stdout).decode("utf-8", "replace")[-200:]}')
        use = re.findall(r'"usage":\s*(\{[^{}]*\})', r.stdout.decode('utf-8', 'replace'))
        print('아스트라가 쓴 토큰', use[-1] if use else '모름', f'물음 {len(prompt):,}자')
        return js(open(o, encoding='utf-8').read())


def neon(prompt, minutes=15):
    cli = _cli()
    stop = cli.neon_blocked(cli.neon_windows())
    if stop:
        raise RuntimeError(stop)
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'prompt.md'), 'w', encoding='utf-8') as f:
            f.write(prompt)
        r = subprocess.run([cli.agy_exe() or 'agy', '--model', 'gemini-4-neon-high', '-p', cli.AGY_READ], capture_output=True, timeout=minutes * 60, cwd=d)
        out, err = (x.decode('utf-8', 'replace') for x in (r.stdout, r.stderr))
        if r.returncode:
            raise RuntimeError(cli.why(err + out) or f'agy {r.returncode}')
        return js(out)


def opus(prompt):
    sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
    import claude_api as CA
    return js(CA.ask('brief', 'newsum', 'judge', '너는 신문의 확인 담당이다. JSON 하나로만 답한다.', prompt, max_tokens=8000, timeout=600))


def second(b):
    """쓰지 않은 AI의 확인. 네온이 먼저, 막히면 제미나이 채팅에 맡기고 다음 회차에 답을 줍는다. 오퍼스는 07시가 넘도록 답이 없을 때만."""
    rid = f'newsum-{b.ed}'
    out, req = os.path.join(CHAT, 'out', rid + '.md'), os.path.join(CHAT, 'req', rid + '.md')
    if os.path.exists(out):
        try:
            return js(open(out, encoding='utf-8').read()), '제미나이 채팅'
        except ValueError:
            print('채팅의 답을 읽지 못함')
    try:
        return neon(ask(b, 'verify')), '네온'
    except Exception as e:  # noqa: BLE001
        print('네온 막힘:', str(e)[:200])
    if not os.path.exists(req):
        os.makedirs(os.path.dirname(req), exist_ok=True)
        with open(req, 'w', encoding='utf-8') as f:
            f.write(f'# 소식 정리 확인 {b.ed}\n- 제목: 소식 정리 확인 {b.ed}\n- 급함: 다음 예약\n- 깊이: 보통\n- 결과 모양: JSON\n- 하지 않을 것: 매수·매도 권유\n- 할 일: 아래대로\n\n' + ask(b, 'verify', public=True))
        print('제미나이 채팅에 맡김')
    if now().hour >= 7:
        return opus(ask(b, 'verify')), '오퍼스'
    return None, ''


def done(ed):
    return bool((jload(os.path.join(HOLD, ed, 'x.json')) or {}).get('verified'))


def run(b):
    if done(b.ed):
        print('이미 끝남')
        return 0
    if not any(r['from'] == '그록봇' for r in b.rows) and now().hour < 7:
        print('오늘 그록 글이 아직 없음. 다음 회차에 다시 봄')      # 07시가 넘으면 한쪽만으로 낸다
        return 0
    if len(b.rows) < 8:
        print(f'재료가 {len(b.rows)}개뿐')
        return 1
    print('재료', {k: sum(r['from'] == k for r in b.rows) for k in ('피클', '그록봇')})
    if not jload(b.path('write')):
        q = ask(b, 'write')
        for _ in range(3):
            pg = codex(q)
            bad = put_write(b, pg, '아스트라')
            if not bad:
                break
            # 다시 물을 때는 그 답이 쓴 재료만 준다. 처음부터 모두 다시 읽히지 않는다
            use = {r for x in pg.get('items') or [] for r in x.get('refs') or []}
            q = (fill(WRITE, ed=b.ed, past='없음', n=str(len(use)), rows=lines([r for r in b.rows if r['id'] in use]))
                 + '\n\n아래는 네가 낸 답인데 검사에 걸렸다. 걸린 곳만 고쳐 전체를 다시 낸다. 새 소식을 더하지 않는다.\n' + '\n'.join(bad) + '\n네가 낸 답:\n' + json.dumps(pg, ensure_ascii=False))
        else:
            print('초안이 검사를 못 넘음:', *bad, sep='\n  ')
            return 1
    ans, by = second(b)
    if not ans:
        print('확인을 기다림. 장부에는 확인 전으로 넣어 둠')
        return 0
    bad = put_verify(b, ans, by)
    print('\n'.join(bad) or f'넣음: 장부 newsum/days/{b.ed}.json, 대기판 x.json')
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('run', 'ask', 'put', 'done'))
    ap.add_argument('--ed', default=now().date().isoformat())
    ap.add_argument('--nd', default='')
    ap.add_argument('--ledger', default='')
    ap.add_argument('--step', choices=('write', 'verify'))
    ap.add_argument('--file')
    ap.add_argument('--by', default='')
    a = ap.parse_args()
    if a.cmd == 'done':
        return 0 if done(a.ed) else 1
    b = Box(a.ed, a.nd, a.ledger)
    if a.cmd == 'run':
        return run(b)
    if a.cmd == 'ask':
        print(ask(b, a.step))
        return 0
    bad = (put_write if a.step == 'write' else put_verify)(b, js(open(a.file, encoding='utf-8').read()), a.by)
    print('\n'.join(bad) or '통과')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
