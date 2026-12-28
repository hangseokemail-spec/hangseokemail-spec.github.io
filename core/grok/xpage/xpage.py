#!/usr/bin/env python3
"""X에서 먼저 보인 것: 새 브리프의 한 지면을 그록봇이 모은 X 글만으로 날마다 채운다.
석스님 12/29 07:13 "브리프에 그록봇이 주는 정보를 가지고 아예 한페이지를 만들자."

  xpage.py run    --ed 2026-12-30 [--by codex]     # 고르기 → 다른 AI의 확인 → 검사 → 대기판. 서버 작업 grok-page가 부른다
  xpage.py ask    --ed … --step plain|write|fix|verify|judge   # AI에게 줄 물음을 표준 출력으로(손으로 돌릴 때)
  xpage.py put    --ed … --step plain|write|verify|judge --file 답.json     # 받은 답을 검사해 넣는다
  xpage.py check  <x.json>
  xpage.py trust                                   # 계정 성적표

맨 위 기준(석스님 12/29 07:22): "우리 기자들이 쓴 글을 사람들이 돈을 주고 볼까? 다들 각자의 ai를 다 가지고 있는데".
그래서 보통 AI에게 같은 것을 먼저 물어(plain) 받은 답에 이미 있는 내용뿐인 글은 확인할 때 뺀다.

글은 core/grok/inbox(와 done)에서 바로 읽는다. X를 다시 부르지 않는다. 결과 core/brief/hold/<판>/x.json(화면 brief/front3x.js).
말의 장부는 calls.jsonl 한 곳: 지면에 실은 말마다 확인할 날과 틀렸다고 볼 조건을 적고, 날이 되면 judge가 가린다.
성적은 trust()가 장부에서 셀 뿐 따로 적지 않는다. 표준 라이브러리만.
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
INBOX = os.path.join(HUB, 'core', 'grok', 'inbox')
HOLD = os.path.join(HUB, 'core', 'brief', 'hold')
CALLS = os.path.join(HERE, 'calls.jsonl')
ORDERS = os.path.join(HUB, 'core', 'grok', 'ORDERS.md')
KST = dt.timezone(dt.timedelta(hours=9))
LEVELS = ('사실', '주장', '소문')      # 사실 = X 밖의 다른 출처에서 확인함. 주장 = 글쓴이의 계산이나 판단. 소문 = 아직 아무도 확인하지 못함
KINDS = ('현장', '직접 계산', '공식', '전달')   # 말한 사람이 무엇을 근거로 말했나
MIN_N = 3                              # 성적은 가려진 말이 이만큼 쌓인 계정만 보인다
XURL = re.compile(r'^https://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)$')
NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')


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


def calls():
    try:
        with open(CALLS, encoding='utf-8') as f:
            return [json.loads(x) for x in f if x.strip()]
    except OSError:
        return []


def calls_save(rows):
    with open(CALLS + '.tmp', 'w', encoding='utf-8') as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    os.replace(CALLS + '.tmp', CALLS)


# ── 재료 ──
def last_ed(ed):
    """이 지면이 실린 바로 앞 호(대기판에 x.json이 있는 판). 없으면 이틀 전부터."""
    ds = [os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(HOLD, '20*', 'x.json'))]
    return max((d for d in ds if d < ed), default=(dt.date.fromisoformat(ed) - dt.timedelta(days=2)).isoformat())


def posts(ed, since=None):
    """앞 호 다음 날부터 이 판 날짜까지 받은 글. 같은 주소는 한 번. 마감판도 읽는다."""
    since, out, runs = since or last_ed(ed), {}, []
    for p in sorted(glob.glob(os.path.join(INBOX, '20*.json')) + glob.glob(os.path.join(INBOX, 'done', '20*.json')), key=os.path.basename):
        day = os.path.basename(p)[:10]
        if not since < day <= ed or 'rocketesla' in p:
            continue
        d = jload(p) or {}
        runs.append(os.path.basename(p)[:-5])
        for x in d.get('items') or []:
            if XURL.match(str(x.get('url') or '')) and x['url'] not in out and not (x.get('watch') and int(x.get('view') or 0) < 2):
                out[x['url']] = x
    return list(out.values()), sorted(set(runs))


def trust():
    """계정 → {맞음, 틀림, n}. 장부에서 셀 뿐이다."""
    t = {}
    for r in calls():
        if r.get('result') in ('맞음', '틀림'):
            a = t.setdefault(r['who'].lower(), {'맞음': 0, '틀림': 0, 'n': 0})
            a[r['result']] += 1
            a['n'] += 1
    return t


def due(day):
    return [r for r in calls() if not r.get('result') and str(r.get('check_on') or '9') < day]   # 미국 날짜의 일은 한국의 다음 날 새벽에야 끝난다


# ── 물음 ──
def _brief(x):
    keep = {k: x.get(k) for k in ('url', 'author', 'posted', 'text', 'ko', 'who', 'kind', 'src', 'piece', 'first', 'views', 'likes')}
    keep.update({k: 1 for k in ('rumor', 'contrarian', 'cut') if x.get(k)})
    return {k: v for k, v in keep.items() if v not in (None, '', [])}


WRITE = """너는 한국 신문 「석스 브리프」의 X 담당 기자다. 아래 글만 재료로 한 지면 「X에서 먼저 보인 것」을 만든다. 웹 검색으로 사실을 확인한다.

맨 위 기준: 읽는 사람도 저마다 AI가 있다. 그 AI에게 "오늘 X에서 뭐가 화제야?"라고 물어 나오는 요약이면 싣지 않는다. 우리 글이어야 하는 까닭은 셋이다.
1) 흩어진 사실을 이어 새 뜻을 얻는다. 글 하나를 옮기지 말고 다른 글, 원문, 우리가 쫓아 온 변화와 이어 읽는다. 사실마다 따로는 작아 보여도 이으면 보이는 것을 쓴다. 이음에 빈 고리가 있으면 so에서 "맞다면"처럼 조건을 밝힌다. 억지로 잇지 않는다.
2) 우리가 전에 적은 말과 견준다. 맞아 가는지, 틀려 가는지 말한다.
3) 믿을 만한 계정을 가려 온 기록으로 무게를 단다.

목표: 이미 시작됐지만 아직 덜 알려진 변화를 X에서 먼저 찾는다. 사람들의 행동이나 돈 쓰는 곳이 바뀐 흔적이 가장 좋다.

고르는 법
- 현장에서 본 사람, 숫자를 직접 센 사람의 말을 먼저 본다. 언론이나 증권사 자료를 옮기기만 한 글은 다른 지면 몫이라 싣지 않는다. 옮긴 글이라도 거기에 새로 계산한 것이나 뜻밖의 반론이 있으면 그 부분만 쓴다.
- 오늘 시세, 연준 발언, 큰 정치 뉴스처럼 누구나 아는 소식은 버린다.
- 원문 `text`를 근거로 쓴다. `ko`는 그록의 요약이라 틀릴 때가 있다.
- 억지로 채우지 않는다. 실을 것이 두 개가 안 되면 "quiet": true로 두고 lead와 signals를 비운다.

확인하는 법
- level: 사실 = X 밖의 원문(공시, 통계, 회사 발표, 직접 취재한 보도)에서 네가 찾아 확인했다. 주장 = 글쓴이의 계산이나 판단이다. 소문 = 확인할 원문이 없다. 큰 숫자를 확인하지 못했으면 사실로 적지 않는다.
- check에는 무엇을 어디서 확인했고 무엇은 확인하지 못했는지 한 문장으로 쓴다. 확인한 원문은 src에 이름, 주소, 날짜를 적는다. 못 찾았으면 src는 빈 목록이다. 주소를 지어내지 않는다.
- kind: 현장(그 일을 하는 사람이나 직접 본 사람), 직접 계산(자료를 스스로 세거나 견줌), 공식(기관이나 회사), 전달(남의 말). role은 그 사람이 누구인지. 글이나 검색으로 알 수 없으면 "신원 모름"이라고 쓴다.
- split에는 같은 물음에 답이 반대인 두 사람을 싣는다. 둘 다 재료 안의 글이어야 하고, 양쪽을 같은 무게로 쓴다. 없으면 null. 양쪽 모두 까닭을 대고 주장한 글이어야 한다. 지나가며 한마디 한 글, lead나 signals에 쓴 글은 쓰지 않는다.

쓰는 법
- 한국어 경제지 기사체. 제품 이름, 투자 용어, 처음 나오는 회사는 무엇인지 두세 낱말로 풀어 준다. 처음 보는 사람도 알아듣게 쉬운 말로, 한 문장은 짧게. 원문을 길게 옮기지 않는다. 매수나 매도를 권하지 않는다.
- 제목이나 첫 문장에 누가 한 일인지 회사나 사람 이름을 넣는다. 제목에 쓴 숫자와 이름은 say에서 풀어 준다. so에 새 이름을 설명 없이 내지 않는다.
- 제목의 세기를 level과 맞춘다. 주장과 소문은 "~할 수 있다", "~라는 계산"처럼 쓰고, 조건이 붙은 일은 일어난 일처럼 쓰지 않는다.
- 같은 숫자나 같은 말을 title, say, join, num_title, so에 되풀이하지 않는다. so는 join을 다시 적은 것이 아니라 거기서 새로 얻은 뜻이다.
- ours는 앞 호를 보지 않은 사람도 알아듣게 쓴다.
- 줄표(—), 말줄임표, 가운데점 나열을 쓰지 않는다. bp는 0.01%포인트로 바꿔 %포인트로 쓴다.
- call은 나중에 맞고 틀림을 가릴 수 있는 한 문장(20~45자)이다. check_on은 그 답을 확인할 수 있는 날짜(YYYY-MM-DD, 길어도 석 달 안), wrong_if는 틀렸다고 볼 조건. 그 사람이 스스로 판단한 말만 적는다. 정해진 일정, 휴장, 예상치 옮기기처럼 틀려도 신용이 깎이지 않을 말, 가릴 수 없는 말이면 call을 null로 둔다.

우리가 쫓아 온 변화(now는 of 가운데 몇 %, wrong은 틀렸다고 볼 조건): {ours}
최근 우리 신문의 큰 글: {papers}
지난 성적(가려진 말이 3개를 넘은 계정): {trust}
이미 실은 말: {past}

JSON 하나로만 답한다.
{"quiet":false,"line":"오늘 이 지면을 한 문장으로(20~45자)",
 "lead":ITEM,
 "signals":[ITEM 하나에서 셋. lead와 다른 주제],
 "split":{"q":"갈리는 물음(12~32자)","a":{"stand":"한쪽 답(4~12자)","say":"이유 한 문장(25~70자)","who":"@계정","url":""},"b":{같은 틀},"see":"무엇이 나오면 답이 가려지나(20~60자)","on":"M/D 또는 빈 글"},
 "dropped":[{"url":"","why":"읽고 뺀 이유 한 줄"} 열 개까지],
 "to_grok":["다음 회차에 그록이 고칠 것 네 줄까지. 오늘 재료에서 실제로 모자랐거나 틀린 것만, 계정이나 검색어를 넣어 구체적으로(40~140자). 잘된 것이 있으면 첫 줄에 한 문장"]}
ITEM = {"title":"변화를 말하는 제목(14~32자)","say":"누가 무엇을 봤나(lead는 70~150자, signals는 40~70자)","so":"다른 사실과 이어 읽어 얻은 뜻(lead는 40~100자, signals는 25~55자). 중요하다, 주목된다 같은 말로 때우지 않는다",
 "ours":{"id":"쫓아 온 변화의 id 또는 빈 글","say":"우리가 전에 적은 것에 무엇을 더하거나 뒤집나(18~45자)"} (이어지는 것이 없으면 null),
 "join":[{"fact":"이어 읽은 사실 하나(12~40자)","url":"그 사실이 적힌 곳(X 원글이나 원문)","on":"M/D"}] (lead에만. 둘이나 셋. 첫째는 이 글이 말한 것, 나머지는 다른 글이나 원문. 셋을 읽으면 so가 저절로 나와야 한다),
 "who":"@계정","role":"누구인지(4~20자)","kind":"","url":"원글 주소","posted":"원글 시각 그대로","level":"","check":"확인한 것과 못 한 것(lead는 25~80자, signals는 18~48자)","src":[{"name":"짧은 이름(2~16자, 예: 마이크론 분기보고서)","url":"","at":"M/D"} 셋까지],
 "num_title":"숫자가 무엇을 견준 것인지(8~26자, nums가 있을 때)","num_whole":막대가 모두 전체 100% 가운데 차지하는 몫이면 true(증가율이나 서로 다른 전체면 false),"nums":[{"label":"막대 이름(2~12자)","v":숫자,"show":"읽을 값","on":true}] (lead에만. 서로 견줄 값 둘에서 넷, 단위가 같고 원문이나 확인한 출처에 있는 것만. 없으면 빈 목록),
 "call":{"text":"","check_on":"","wrong_if":""}}

재료 {n}개:
{posts}
"""

PLAIN = """오늘은 {day}다. 지난 이틀 동안 X(트위터)에서 화제가 된 경제, 기술, 산업, 생활 변화 이야기를 알려 줘. 웹 검색을 해서 중요한 것 열 개를 골라 하나에 두세 문장으로 설명하고, 왜 중요한지도 적어 줘.
JSON 하나로만 답해 줘: {"rows":[{"what":"","why":""}]}"""

VERIFY = """너는 이 글을 쓰지 않은 확인 담당이다. 아래 지면을 원글과 하나씩 대조한다. 틀린 곳을 찾고, 낱말이나 문장 하나를 바꾸면 바로잡히는 것은 fix에 그 칸의 고친 글 전체를 적는다(고칠 칸만, 원문에서 확인한 것만, 길이는 비슷하게). 문장을 바꿔서 될 일이 아니면 fix를 비운다. 일이 생긴 날짜가 빠져 새 소식처럼 읽히는 것도 막는다. 웹 검색을 할 수 있으면 src의 주소를 열어 숫자와 날짜가 있는지 본다.

막을 것(block): 원글에 없는 말, 주어나 조건이나 숫자가 바뀜, 확인하지 못한 것을 사실이라고 함, 주장이나 소문을 단정함, split의 두 사람이 사실은 반대가 아님, 한쪽에 유리하게 씀, 다시 돌아다니는 옛글을 새 소식처럼 씀, 사람의 신원을 지어냄.
이음도 본다: join의 사실이 저마다 맞는지, 그 사실들에서 so가 정말 나오는지, 다른 풀이가 더 그럴듯하지 않은지. 비약이면 막는다. 제목이 본문의 근거보다 세거나, so가 join을 되풀이할 뿐이거나, 제목의 숫자와 이름이 본문에 없으면 고친 문장을 fix에 적는다.
보통 AI의 답도 아래에 붙였다. 같은 이야기와 같은 뜻이 거기 이미 있거나, 글 하나를 줄여 옮긴 것뿐이라 읽는 사람이 자기 AI에게 물어도 얻을 내용이면 same을 true로 하고 까닭을 note에 적는다. 후하게 봐주지 않는다.
적기만 할 것(note): 뜻이 흐린 문장, 어려운 말.
level을 낮춰야 하면 level에 새 값을 적는다. 올리지는 않는다.

JSON 하나로만 답한다: {"rows":[{"at":"lead|signals.0|split.a …","ok":true,"block":"","same":false,"note":"","level":"","fix":{"title":"","say":"","so":"","ours":"","kind":""}}],"all":"통과|막음"}

지면:
{page}

원글:
{posts}

보통 AI의 답:
{plain}
"""

FIX = """

## 확인 담당의 지적
네가 쓴 지면을 다른 AI가 원문과 대조했다. 막힌 글(block)은 지적한 대로 고치고, 고칠 수 없으면 뺀다. same인 글은 보통 AI의 답과 다를 것이 없다는 뜻이다. 다른 사실과 이어 새 뜻이 나오지 않으면 빼고, 재료에서 더 나은 글로 바꾼다. note는 옳으면 받아들인다. 지적이 없는 글은 그대로 둔다. 전체 JSON을 다시 낸다.
지적: {rows}
앞의 지면: {page}
"""

JUDGE = """X에서 나온 말이 맞았는지 가린다. 웹 검색으로 원문(공시, 통계, 회사 발표, 직접 취재한 보도, 시세)을 찾아 확인한다. 오늘은 {day}다.
- 맞음, 틀림은 근거를 찾았을 때만. 아직 알 수 없으면 '아직', 끝내 가릴 수 없는 말이면 '못 가림'.
- 조건이 붙은 말은 조건까지 맞아야 맞음이다. 방향만 맞고 숫자가 크게 다르면 틀림이다.
- why는 무엇으로 알았는지 한 문장(20~70자), 쉬운 말로. src는 이름, 주소, 날짜. '아직'이면 check_on에 다시 볼 날(YYYY-MM-DD).
JSON 하나로만 답한다: {"rows":[{"id":"","result":"맞음|틀림|아직|못 가림","why":"","src":[{"name":"","url":"","at":"M/D"}],"check_on":""}]}

{calls}
"""


def fill(t, **k):
    for a, b in k.items():
        t = t.replace('{' + a + '}', b if isinstance(b, str) else json.dumps(b, ensure_ascii=False))
    return t


def used(page):
    out = [page.get('lead')] + list(page.get('signals') or [])
    s = page.get('split') or {}
    return [x for x in out + [s.get('a'), s.get('b')] if x]


def ours():
    """쫓아 온 변화. 공개 지도(core/future/map.json)만 쓴다. 비공개 장부의 값은 넣지 않는다."""
    return [{k: x.get(k) for k in ('id', 'name', 'of', 'now', 'wrong')} for x in (jload(os.path.join(HUB, 'core', 'future', 'map.json')) or {}).get('pieces') or []]


def papers(ed, n=4):
    """최근 우리 신문의 큰 글과 기사 제목. 숫자 자리표는 뺀다."""
    out, clean = [], lambda t: re.sub(r'⟦[^⟧]*⟧', '□', str(t or ''))
    for p in [p for p in sorted(glob.glob(os.path.join(HUB, 'core', 'brief', 'locked', '20*.json'))) if os.path.basename(p)[:10] < ed][-n:]:
        f = (jload(p) or {}).get('front') or {}
        out.append({'ed': os.path.basename(p)[:10], 'summary': clean(f.get('summary')), 'titles': [clean(h.get('title')) for h in f.get('hot') or []]})
    return out


def plain_file(ed):
    return os.path.join(HERE, 'draft', f'{ed}-plain.json')


def verify_file(ed):
    return os.path.join(HERE, 'draft', f'{ed}-verify.json')


def ask(ed, step, since=None):
    ps, _ = posts(ed, since)
    if step == 'plain':
        return fill(PLAIN, day=ed)
    if step == 'write':
        good = {k: v for k, v in trust().items() if v['n'] >= MIN_N}
        past = [{'on': r['ed'], 'who': r['who'], 'text': r['text']} for r in calls()[-40:] if r.get('shown')]
        return fill(WRITE, trust=good or '아직 없음', past=past or '없음', ours=ours(), papers=papers(ed), n=str(len(ps)), posts='\n'.join(json.dumps(_brief(x), ensure_ascii=False) for x in ps))
    if step == 'fix':
        pg, v = jload(draft(ed)) or {}, jload(verify_file(ed)) or {}
        return ask(ed, 'write', since) + fill(FIX, rows=[x for x in v.get('rows') or [] if x.get('block') or x.get('same') or x.get('note') or x.get('level')], page={k: x for k, x in pg.items() if k in ('quiet', 'line', 'lead', 'signals', 'split', 'to_grok')})
    if step == 'verify':
        pg = jload(draft(ed)) or {}
        us = {x.get('url') for x in used(pg)}
        return fill(VERIFY, plain=jload(plain_file(ed)) or '받지 못함. same은 글 하나를 옮긴 것뿐인지만 보고 정한다.', page=pg, posts='\n'.join(json.dumps(_brief(x), ensure_ascii=False) for x in ps if x['url'] in us))
    if step == 'judge':
        rows = due(ed)
        return fill(JUDGE, day=ed, calls='\n'.join(json.dumps({k: r.get(k) for k in ('id', 'who', 'posted', 'text', 'check_on', 'wrong_if', 'url')}, ensure_ascii=False) for r in rows)) if rows else ''
    raise SystemExit(f'모르는 단계 {step}')


def to_grok(ed, pg, ps):
    """그록에게 남기는 글: 지시서의 「어제 지면을 만들고 나서」 칸을 새로 쓴다. 센 숫자는 코드가, 고칠 것은 지면을 쓴 AI가 적는다."""
    try:
        t = open(ORDERS, encoding='utf-8').read()
    except OSError:
        return
    say = [re.sub(r'\s+', ' ', str(x)).replace('<', '').strip()[:200] for x in (pg.get('to_grok') or [])[:4] if str(x).strip()]
    n = [x for x in ps if not x.get('watch')]
    cnt = {k: sum(x.get('kind') == k for x in n) for k in KINDS}
    line = f'- {ed} 호: 일반 글 {len(n)}개를 읽고 {len(used(pg))}개를 썼다. ' + ('현장 %d, 직접 계산 %d, 공식 %d, 전달 %d개.' % tuple(cnt[k] for k in KINDS) if any(cnt.values()) else '`kind`가 적힌 글이 없었다.')
    mid = '\n'.join([line, *(f'{i + 1}. {x}' for i, x in enumerate(say))])
    new = re.sub(r'(<!-- NEXT -->\n).*?(\n<!-- /NEXT -->)', lambda m: m.group(1) + mid + m.group(2), t, flags=re.S)
    new = re.sub(r'(?m)^판: \*\*.*?\*\*', f'판: **{now():%Y-%m-%d %H:%M}**', new, count=1)
    new = re.sub(r'(<!-- PIECES -->\n).*?(<!-- /PIECES -->)', lambda m: m.group(1) + '   ' + ' · '.join(x['name'] for x in ours()) + '\n' + m.group(2), new, flags=re.S)
    with open(ORDERS, 'w', encoding='utf-8') as f:
        f.write(new)


# ── 검사 ──
SHORT = {'say': (30, 80), 'so': (18, 66), 'check': (12, 56)}      # 한 화면(1366×1024)에 들어가는 길이. 물음에는 이보다 조금 짧게 적어 둔다
LEN = {'title': (12, 34), 'say': (30, 160), 'so': (20, 110), 'role': (3, 24), 'check': (15, 90)}


def errors(pg, ps):
    """지면 하나를 재료와 맞춰 본다 → 고칠 것 목록. 비면 통과."""
    by, bad = {x['url']: x for x in ps}, []
    if pg.get('quiet'):
        return [] if not pg.get('signals') and not pg.get('lead') else ['쓸 것이 없는 날(quiet)인데 글이 있음']
    items = [('lead', pg.get('lead'))] + [(f'signals.{i}', x) for i, x in enumerate(pg.get('signals') or [])]
    if not pg.get('lead') or not 1 <= len(pg.get('signals') or []) <= 3:
        bad.append('lead 하나와 signals 한 개에서 세 개가 있어야 함')
    seen = set()

    def post(at, x):
        p = by.get(x.get('url'))
        if not p:
            bad.append(f'{at}: 재료에 없는 글 주소 {x.get("url")}')
        elif p['author'].lower().lstrip('@') != str(x.get('who') or '').lower().lstrip('@'):
            bad.append(f'{at}: 계정이 원글과 다름 {x.get("who")} / {p["author"]}')
        return p
    for at, x in items:
        if not isinstance(x, dict):
            continue
        p = post(at, x)
        if x.get('url') in seen:
            bad.append(f'{at}: 같은 글을 두 번 씀')
        seen.add(x.get('url'))
        for k, (lo, hi) in (LEN if at == 'lead' else {**LEN, **SHORT}).items():
            if not lo <= len(str(x.get(k) or '')) <= hi:
                bad.append(f'{at}.{k}: {len(str(x.get(k) or ""))}자({lo}~{hi})')
        if x.get('level') not in LEVELS or x.get('kind') not in KINDS:
            bad.append(f'{at}: level이나 kind 값이 틀림')
        srcs = x.get('src') or []
        if x.get('level') == '사실' and not srcs:
            bad.append(f'{at}: 확인한 출처 없이 사실이라고 함')
        for s in srcs:
            if len(str(s.get('name') or '')) > 18:
                bad.append(f'{at}: 출처 이름이 18자를 넘음 {s["name"]}')
            if not re.match(r'https://', str(s.get('url') or '')) or not s.get('name') or XURL.match(s['url']):
                bad.append(f'{at}: 출처는 X 밖의 이름과 주소가 있어야 함')
        if p:
            x['posted'] = p['posted']
            have = {n.replace(',', '') for n in NUM.findall(' '.join(str(p.get(k) or '') for k in ('text', 'ko', 'posted')) + ' ' + str(x.get('check') or ''))}
            miss = [n for n in NUM.findall(str(x.get('title')) + ' ' + str(x.get('say'))) if n.replace(',', '') not in have and len(n) > 1 and not re.search(re.escape(n) + r'\s*[조억만]', f'{x.get("title")} {x.get("say")}')]
            if miss:
                x['num_miss'] = miss       # 단위를 바꾼 값일 수 있어 막지 않고 확인하는 AI에게 넘긴다
        if at == 'lead':
            j = x.get('join') or []
            if not 2 <= len(j) <= 3 or any(not 8 <= len(str(z.get('fact') or '')) <= 48 or not str(z.get('url') or '').startswith('https://') for z in j) or len({z.get('url') for z in j}) < 2:
                bad.append('lead.join: 서로 다른 곳에서 온 사실 둘이나 셋(12~40자, 주소)이 있어야 함')
            for z in j:
                if XURL.match(str(z.get('url'))) and z['url'] not in by:
                    bad.append(f'lead.join: 재료에 없는 글 {z["url"]}')
        o = x.get('ours')
        if o and (not 12 <= len(str(o.get('say') or '')) <= 52 or o.get('id') and o['id'] not in {z['id'] for z in ours()}):
            bad.append(f'{at}.ours: 글이 12~52자를 벗어났거나 없는 변화')
        c = x.get('call')
        if c and (not re.fullmatch(r'20\d\d-\d\d-\d\d', str(c.get('check_on') or '')) or not c.get('text') or not c.get('wrong_if')):
            bad.append(f'{at}.call: 확인할 날이나 조건이 빠짐')
        for r in x.get('nums') or []:
            if not isinstance(r.get('v'), (int, float)) or r['v'] < 0 or not r.get('label') or not r.get('show'):
                bad.append(f'{at}.nums: 값이 비었음')
            elif len(str(r['label'])) > 14:
                bad.append(f'{at}.nums: 막대 이름이 14자를 넘음 {r["label"]}')
        if x.get('nums') and not 6 <= len(str(x.get('num_title') or '')) <= 28:
            bad.append(f'{at}.num_title: 숫자가 무엇인지 6~28자로 적어야 함')
    s = pg.get('split')
    if s:
        for k in 'ab':
            post(f'split.{k}', s.get(k) or {})
        if str((s.get('a') or {}).get('who')).lower() == str((s.get('b') or {}).get('who')).lower():
            bad.append('split: 한 사람을 양쪽에 씀')
    for w in ('—', '…', '밸류에이션', '컨센서스', '모멘텀', '매수하', '매도하'):
        if w in json.dumps({k: v for k, v in pg.items() if k != 'dropped'}, ensure_ascii=False):
            bad.append(f'쓰지 않는 말: {w}')
    return bad


def alive(url):
    """원글이 아직 있고 그 계정 것인가. True, False, None(못 잼)."""
    q = 'https://publish.twitter.com/oembed?' + urllib.parse.urlencode({'url': url, 'omit_script': '1'})
    try:
        with urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'seoks-grok-check/1'}), timeout=15) as r:
            m = re.search(r'com/([A-Za-z0-9_]+)', json.loads(r.read().decode('utf-8', 'replace')).get('author_url') or '')
        return bool(m) and m.group(1).lower() == XURL.match(url).group(1).lower()
    except urllib.error.HTTPError as e:
        return False if e.code in (403, 404) else None
    except Exception:  # noqa: BLE001 — 못 잰 것은 없는 것이 아니다
        return None


# ── 넣기 ──
def draft(ed):
    return os.path.join(HERE, 'draft', f'{ed}.json')


def put_write(ed, pg, since=None, by=''):
    ps, runs = posts(ed, since)
    bad = errors(pg, ps)
    if bad:
        return bad
    pg.update(v=1, ed=ed, runs=runs, read={'posts': len(ps), 'accounts': len({x['author'].lower() for x in ps})}, by=by, verified=None)
    jsave(draft(ed), pg)
    to_grok(ed, pg, ps)
    return []


def put_verify(ed, ans, by=''):
    """확인한 결과를 반영해 대기판을 만든다. 막힌 것은 뺀다. 맨 앞 글이 막히면 다음 글이 올라온다."""
    pg = jload(draft(ed))
    if not pg:
        return ['초안이 없음']
    if by and by == pg.get('by'):
        return ['쓴 AI가 스스로 확인할 수 없음']
    rows = {str(r.get('at') or '').replace('[', '.').replace(']', ''): r for r in ans.get('rows') or []}
    cut = []
    if not pg.get('quiet'):
        items = [('lead', pg['lead'])] + [(f'signals.{i}', x) for i, x in enumerate(pg['signals'])]
        miss = [at for at, _ in items if at not in rows]
        if miss:
            return [f'확인하지 않은 글: {", ".join(miss)}']
        ok = []
        for at, x in items:
            r = rows[at]
            # 확인한 AI가 원문을 보고 바로잡은 문장은 그대로 반영한다. 길이가 벗어나면 받지 않고 막힌 채로 둔다
            f = {k: str(v).strip() for k, v in (r.get('fix') or {}).items() if v and k in ('title', 'say', 'so', 'ours', 'kind')}
            if f and all(LEN[k][0] <= len(v) <= LEN[k][1] for k, v in f.items() if k in LEN) and f.get('kind', KINDS[0]) in KINDS and len(f.get('ours', '')) <= 56:
                if 'ours' in f:
                    x['ours'] = {**(x.get('ours') or {'id': ''}), 'say': f.pop('ours')}
                x.update(f)
                x['fixed_by'] = by
                r = {**r, 'block': ''}
            low = r.get('level')
            if low in LEVELS and LEVELS.index(low) > LEVELS.index(x['level']):
                x['level'] = low
            if r.get('block') or r.get('same') is True or alive(x['url']) is False:
                cut.append({'url': x['url'], 'why': r.get('block') or (f'보통 AI의 답과 같음: {r.get("note") or ""}' if r.get('same') is True else '원글이 지워짐')})
            else:
                ok.append(x)
        if pg.get('split') and any((rows.get(k) or {}).get('block') for k in ('split', 'split.a', 'split.b', 'split.q')):
            cut.append({'at': 'split', 'why': '; '.join(rows[k]['block'] for k in ('split', 'split.a', 'split.b', 'split.q') if (rows.get(k) or {}).get('block'))})
            pg['split'] = None
        if len(ok) < 2:
            pg.update(quiet=True, lead=None, signals=[])
        else:
            # 맨 앞 글은 이어 읽은 사실(join)이 있어야 한다. 맨 앞이 빠지면 둘째 글이 join 없이 올라온다(화면은 숫자 막대나 글로 채움)
            pg.update(lead=ok[0], signals=ok[1:])
    pg['cut'] = cut
    pg['verified'] = {'by': by, 'at': now().isoformat(timespec='minutes')}
    book(ed, pg)
    pg['record'] = record(ed, 14 if pg.get('quiet') else 3, 14 if pg.get('quiet') else 0)
    t = trust()
    for x in used(pg):
        s = t.get(str(x.get('who')).lower())
        if s and s['n'] >= MIN_N:
            x['score'] = {'right': s['맞음'], 'n': s['n']}
    jsave(os.path.join(HOLD, ed, 'x.json'), pg)
    return []


def book(ed, pg):
    rows = [r for r in calls() if not (r['ed'] == ed and r.get('shown') and not r.get('result'))]
    have = {r['id'] for r in rows}
    for i, x in enumerate([x for x in [pg.get('lead'), *(pg.get('signals') or [])] if x and x.get('call')]):
        if f'X-{ed}-{i + 1}' not in have:
            rows.append({'id': f'X-{ed}-{i + 1}', 'ed': ed, 'who': x['who'], 'posted': x['posted'], 'url': x['url'], 'level': x['level'], **x['call'], 'shown': 1})
    calls_save(rows)


def record(ed, n=3, wait=0):
    """지면 아래 '먼저 나온 말, 그 뒤': 최근에 가려진 말. 맞은 것만 고르지 않도록 틀린 것이 있으면 하나는 꼭 넣는다.
    쉬는 날은 자리가 비므로 더 많이 싣고, 답을 기다리는 말도 확인할 날이 가까운 차례로 보인다."""
    done = sorted((r for r in calls() if r.get('result') in ('맞음', '틀림') and str(r.get('judged_on') or '') <= ed), key=lambda r: (r.get('judged_on') or '', r['posted']), reverse=True)
    top = done[:n]
    if top and all(r['result'] == '맞음' for r in top):
        wrong = next((r for r in done if r['result'] == '틀림'), None)
        top = top[:n - 1] + [wrong] if wrong else top
    wait = max(wait, 2 - len(top))
    late = sorted((r for r in calls() if not r.get('result')), key=lambda r: str(r.get('check_on') or '9'))[:wait]
    return {**({'wait': [{k: r.get(k) for k in ('who', 'posted', 'text', 'url', 'check_on')} for r in late]} if late else {}),
            'right': sum(r['result'] == '맞음' for r in done), 'n': len(done), 'open': sum(not r.get('result') for r in calls()),
            'rows': [{k: r.get(k) for k in ('who', 'posted', 'text', 'url', 'result', 'why', 'src')} for r in top]}


def put_judge(ed, ans, by=''):
    got = {r.get('id'): r for r in ans.get('rows') or []}
    rows = calls()
    for r in rows:
        a = got.get(r['id'])
        if not a or r.get('result'):
            continue
        if a.get('result') in ('맞음', '틀림') and a.get('src'):
            r.update(result=a['result'], why=a.get('why'), src=a['src'], judged_on=ed, judged_by=by)
        elif a.get('result') == '못 가림':
            r.update(result='못 가림', why=a.get('why'), judged_on=ed, judged_by=by)
        else:                                       # 근거 없이 맞음이라고 한 것도 아직으로 둔다
            nxt = str(a.get('check_on') or '')
            r['check_on'] = nxt if re.fullmatch(r'20\d\d-\d\d-\d\d', nxt) and nxt > ed else (dt.date.fromisoformat(ed) + dt.timedelta(days=7)).isoformat()
    calls_save(rows)
    return []


# ── AI 부르기(서버) ──
def js(t):
    t = re.sub(r'^```(?:json)?|```$', '', str(t).strip(), flags=re.M)
    i, j = t.find('{'), t.rfind('}')
    return json.loads(t[i:j + 1])


def _cli():
    sys.path.insert(0, os.path.join(HUB, 'core', 'home'))
    import cli
    return cli


def codex(prompt, minutes=25, effort='high'):
    cli = _cli()
    with tempfile.TemporaryDirectory() as d:
        o = os.path.join(d, 'out.txt')
        r = subprocess.run([cli.codex_exe() or 'codex', 'exec', *cli.CODEX_SAFE, '-m', 'gpt-6.3-astra', '-c', f'model_reasoning_effort="{effort}"', '-o', o, '-'],
                           input=prompt.encode('utf-8'), capture_output=True, timeout=minutes * 60, cwd=d)
        if r.returncode or not os.path.exists(o):
            raise RuntimeError(f'codex {r.returncode}: {(r.stderr or r.stdout).decode("utf-8", "replace")[-200:]}')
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
    return js(CA.ask('brief', 'grok-page', 'judge', '너는 신문의 확인 담당이다. JSON 하나로만 답한다.', prompt, max_tokens=8000, timeout=600))


def second(prompt):
    """쓰지 않은 AI의 확인. 네온이 막히면 기다리지 않고 오퍼스가 본다. 둘 다 안 되면 그날은 싣지 않는다."""
    try:
        return neon(prompt), '네온'
    except Exception as e:  # noqa: BLE001
        print('네온 막힘, 오퍼스가 봄:', str(e)[:200])
        return opus(prompt), '오퍼스'


def run(ed, since=None):
    if (jload(os.path.join(HOLD, ed, 'x.json')) or {}).get('verified'):
        print('이미 확인까지 끝남')
        return 0
    if not os.path.exists(os.path.join(INBOX, f'{ed}.json')) and not os.path.exists(os.path.join(INBOX, 'done', f'{ed}.json')):
        print('오늘 그록 글이 아직 없음')
        return 1
    if due(ed):
        try:
            put_judge(ed, codex(ask(ed, 'judge')), '아스트라')
        except Exception as e:  # noqa: BLE001 — 채점이 안 돼도 지면은 낸다. 다음 회차에 다시 한다
            print('채점 못 함:', str(e)[:200])
    if not jload(plain_file(ed)):
        try:
            jsave(plain_file(ed), codex(ask(ed, 'plain'), 10, 'medium'))
        except Exception as e:  # noqa: BLE001
            print('보통 AI의 답을 못 받음:', str(e)[:200])
    if not jload(draft(ed)) and write(ed, since):
        return 1
    ans = jload(verify_file(ed))
    if not ans:
        ans, by = second(ask(ed, 'verify', since))
        jsave(verify_file(ed), {**ans, 'by': by})
        ans = jload(verify_file(ed))
    # 막혔거나 흔한 글이 있으면 쓴 AI가 한 번 고치고, 고친 지면을 처음부터 다시 확인한다
    if not (jload(draft(ed)) or {}).get('fixed') and any(x.get('block') or x.get('same') for x in ans.get('rows') or []):
        if write(ed, since, 'fix'):
            print('고치지 못해 막힌 글만 뺌')
        else:
            ans, by = second(ask(ed, 'verify', since))
            jsave(verify_file(ed), {**ans, 'by': by})
            ans = jload(verify_file(ed))
    bad = put_verify(ed, ans, ans.get('by') or '')
    print('\n'.join(bad) or f'대기판에 넣음: core/brief/hold/{ed}/x.json')
    return 1 if bad else 0


def write(ed, since=None, step='write'):
    """초안 쓰기(write)와 고치기(fix). 검사에 걸리면 두 번까지 다시 쓴다."""
    first = q = ask(ed, step, since)
    for _ in range(3):
        pg = codex(q)
        if step == 'fix':
            pg['fixed'] = 1
        bad = put_write(ed, pg, since, '아스트라')
        if not bad:
            return 0
        q = first + '\n\n방금 낸 답이 검사에 걸렸다. 걸린 곳만 고쳐 전체를 다시 낸다.\n' + '\n'.join(bad) + '\n방금 낸 답:\n' + json.dumps(pg, ensure_ascii=False)
    print('초안이 검사를 못 넘음:', *bad, sep='\n  ')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('run', 'done', 'fix', 'ask', 'put', 'check', 'trust'))
    ap.add_argument('path', nargs='?')
    ap.add_argument('--ed', default=now().date().isoformat())
    ap.add_argument('--since')
    ap.add_argument('--step')
    ap.add_argument('--file')
    ap.add_argument('--by', default='')
    a = ap.parse_args()
    if a.cmd == 'run':
        return run(a.ed, a.since)
    if a.cmd == 'fix':
        return write(a.ed, a.since, 'fix')
    if a.cmd == 'done':       # 서버 skip_if: 오늘 몫이 확인까지 끝났으면 0
        return 0 if (jload(os.path.join(HOLD, a.ed, 'x.json')) or {}).get('verified') else 1
    if a.cmd == 'ask':
        print(ask(a.ed, a.step, a.since))
    elif a.cmd == 'trust':
        for k, v in sorted(trust().items(), key=lambda t: -t[1]['n']):
            print(f'{k} {v["맞음"]}/{v["n"]}')
    else:
        if a.cmd == 'put':
            ans = js(open(a.file, encoding='utf-8').read())
            if a.step == 'plain':
                jsave(plain_file(a.ed), ans)
                return 0
            bad = put_write(a.ed, ans, a.since, a.by) if a.step == 'write' else {'verify': put_verify, 'judge': put_judge}[a.step](a.ed, ans, a.by)
        else:
            pg = jload(a.path) or {}
            bad = errors(pg, posts(pg.get('ed') or a.ed, a.since)[0])
        print('\n'.join(bad) or '통과')
        return 1 if bad else 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
