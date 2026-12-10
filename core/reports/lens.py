#!/usr/bin/env python3
"""Lens — 리포트 카드를 모아 '세상을 보는 논리'를 만든다(주문 O-hq-리포트10, 2026-12-08 석스님).

  19:01 "전체적인 맥락에서 이걸 읽으면서 논리가 만들어지고 그걸로 세상을 바라보는 툴이 되는게 의미가 있는데.. 그걸 너가 해주면 좋겠어.
   여러개를 보면서 일관된 논리가 만들어지면 그걸 말해주고, 그게 만들어진 근거를 들어서 얘기해주고.. 동일한 현상을 해석하는 상반된 견해가
   있다면 그건 둘다 말해주고.. 정확하고 구체적인 수치와 논리를 들어 날 설득해주면 되."
  19:05 "멋진 말로 탭하나 만들어서 보여줘. 한번 읽은거는 다른 곳에서도 또 읽지 않게 정보를 가공한 부분을 잘 공유해"

  python3 core/reports/lens.py --ledger <seoks-ledger> [--hub <허브>] [--days 14] [--force]
  python3 core/reports/lens.py --ledger <seoks-ledger> --check     # 새 카드가 없으면 0(skip_if)

흐름(매일 저녁, 카드 뒤)
  1) 입력 = 논리 장부(reports/lens/ledger.json) + 지난 실행 뒤 새 카드 전부 + 최근 14일 카드 요지(논지·태그). 원문은 읽지 않는다.
  2) 두 번째 시각: 제미나이(agy 구독 → 안 되면 API)가 같은 카드로 '내가 보는 논리·충돌'을 먼저 낸다(독립 의견).
  3) 판단: Claude API top 등급이 장부를 고친다 — 일관된 논리(theses)·같은 현상의 상반된 견해(conflicts)·오늘 바뀐 것(changes).
     제미나이 의견은 항목마다 받음·버림을 적는다(gemini 칸). 숫자는 카드의 확인된 숫자(verified)만 — 코드가 카드에서 값을 다시 넣어 바꿀 수 없게 한다.
  4) 쓰기 — 비공개 원장 reports/lens/ledger.json·day/<날짜>.json·usage.json(쓰임 장부) · 카드 색인 used_by += 'lens'
            공개 허브 core/brief/lens/latest.json·<날짜>.json — 브리프 Lens 탭이 읽음(우리 말·수치·출처(증권사·제목·날짜), 원문 문장 없음).
비용: 리포트 API 몫(card.py와 같은 상한, core/reports/api/runs).
"""
import argparse, datetime as dt, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))   # 이 파일이 든 허브(비용 기록·공개 Lens를 같은 저장소에 커밋)
sys.path.insert(0, HERE)
import card as C  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
TODAY = NOW.strftime('%Y-%m-%d')
MAX_THESES, MAX_CONFLICTS = 8, 5

SYS_LENS = """(입력의 queue_points는 아직 끝까지 읽지 않은 리포트의 표지·목차 판정 한 줄이다 — 숫자 근거로는 쓰지 말고, 여러 편이 같은 주제를 가리키면 seeds에 '읽을 차례' 신호로만 적는다.)
너는 '석스 Lens'의 편집장이다. 매일 증권사 리포트 카드(이미 원문을 읽고 숫자를 확인한 요약)를 받아, 한 사람의 미국 주식 투자자가
시장을 보는 논리 목록을 고친다. 여러 리포트가 같은 방향을 가리키면 논리, 같은 현상을 다르게 읽으면 충돌이다. 요약·짜깁기는 쓸모없다. 수치와 인과로 독자를 설득한다.

규칙
- 근거는 카드에 있는 숫자만. 숫자를 쓸 때는 반드시 ev 칸에 {"card": 카드 id, "n": 숫자 id}로 단다(값은 코드가 카드에서 다시 넣는다). 카드에 없는 숫자는 쓰지 않는다.
- 논리(theses)는 최대 8개. 한 논리 = 한 문장 주장(claim) + 근거 사슬(chain, 3~6단계 — 숫자 → 해석 → 결론) + 강도(0~100, 근거 카드 수·숫자 단단함·반대 근거로)
  + 상태(new 새로 | up 강해짐 | same 그대로 | down 약해짐 | broken 깨짐)
  + 반대 근거(counter — 3~4문장으로 자세히: 반대 숫자, 그 숫자가 이 논리의 어느 고리를 흔드는지, 반론이 맞으면 무엇이 달라지는지. 숫자마다 ev를 단다)
  + 지켜볼 것(watch — 지표·문턱·기한, 검증 가능하게. by는 날짜가 정해진 일정(FOMC·CPI 발표·실적 발표)이면 YYYY-MM-DD, 아니면 YYYY-MM. threshold에는 어느 쪽이면 논리가 강해지고 어느 쪽이면 약해지는지 둘 다).
  카드 2장 이상이 받칠 때만 새 논리로 세운다. 한 장뿐이면 seeds(싹)에 둔다.
- 충돌(conflicts)은 최대 5개. 같은 현상을 두 리포트 무리가 반대로 읽을 때. 양쪽을 같은 무게로 — 각 쪽의 주장·근거 숫자·누가(카드). 그리고 무엇이 판가름하나(decides: 지표·날짜),
  지금 어느 쪽이 근거가 더 단단한가(lean: a|b|unclear)와 이유.
- 장부는 쌓인다: 어제 논리를 이유 없이 지우지 않는다. 새 카드가 없던 논리는 same. 깨진 논리는 broken으로 한 번 보여 준 뒤 다음 날 뺀다.
- headline: 오늘 시장에 대해 말하는 것 한두 문장(어제와 달라진 점이 있으면 그것). changes: 오늘 바뀐 것만, 한 줄씩.
- 독자에게 보이는 글(headline·claim·step·changes·why 등)에는 시장 내용만 쓴다. 장부·카드·점·면·'첫 장부다'·'새로 세움:'·'강해짐:'·'(약함)' 같은 작업 말, 이 화면이나 방법에 대한 설명, 머리말 꼬리표를 쓰지 않는다. 상태는 status 칸에만 둔다.
- 간결하게: 각 단계·주장은 한두 문장. ev에는 card·n만 적는다(값·설명은 코드가 넣으니 쓰지 않는다).
- terms: 본문에 쓴 낯선 말(법안·기관·지표 약어·업계 용어, 예: BAAJA·PJM·10-Q·점도표)마다 한두 문장 쉬운 설명. 카드에 나온 내용과 널리 알려진 뜻으로만, 모르면 넣지 않는다. 흔한 말(금리·주가·FOMC 등)은 빼도 된다.
- 본문에서 다른 논리를 t1·c2 같은 id로 부르지 않는다 — 이름으로 부른다.
- 쉬운 한국어, 한다체. 독자가 바로 알아듣게. 매수·매도 권유 금지. 원문 문장을 옮기지 않는다.
- 아래 '제미나이 의견'은 다른 시각이다. 항목마다 받을지 버릴지 정하고 gemini 칸에 적는다(받은 것 한 줄, 버린 것과 까닭 한 줄). 싸우지 말고 맞는 것은 받는다.

출력: JSON 하나만
{"headline":"…",
 "theses":[{"id":"t1","name":"짧은 이름","claim":"…","chain":[{"step":"…","ev":[{"card":"…","n":"n3"}]}],"strength":72,"status":"up","since":"YYYY-MM-DD",
            "cards":["카드 id…"],"counter":{"claim":"…","ev":[{"card":"…","n":"n2"}]},"watch":[{"what":"…","threshold":"…","by":"YYYY-MM"}],"today":"오늘 무엇이 더해졌나 한 줄 또는 빈칸"}],
 "conflicts":[{"id":"c1","phenomenon":"무엇을 두고","a":{"claim":"…","cards":["…"],"ev":[{"card":"…","n":"n1"}]},"b":{"claim":"…","cards":["…"],"ev":[…]},
               "decides":"…","lean":"a|b|unclear","why":"…"}],
 "seeds":[{"claim":"…","card":"…"}],
 "changes":[{"ref":"t1|c1","line":"…"}],
 "terms":{"낯선 말":"쉬운 설명"},
 "gemini":{"took":["…"],"left":["… — 까닭"]}}"""

SYS_GEM = """아래는 증권사 리포트 카드들(이미 원문을 읽고 숫자를 확인한 요약)과 어제까지의 논리 장부다.
너는 다른 시각을 주는 검토자다. 이 카드들을 이어서 (1) 여러 카드가 함께 가리키는 논리 3~6개(근거 카드 id와 숫자 id), (2) 같은 현상을 반대로 읽는 충돌 1~4개,
(3) 어제 장부에서 약해졌거나 틀렸다고 보는 것, (4) 장부가 놓친 반대 논리를 JSON 하나로 답하라:
{"theses":[{"claim":"…","cards":["…"],"nums":["카드id:n1"]}],"conflicts":[{"phenomenon":"…","a":"…","b":"…","cards_a":[],"cards_b":[]}],"weaker":["…"],"missed":["…"]}
숫자는 카드에 있는 것만. 한국어, 매수·매도 권유 금지."""


def jload(p, d):
    return C.jload(p, d)


def jsave(p, o):
    C.jsave(p, o)


def compact(card):
    """모델에 줄 카드 — 원문 없이 논지·사슬·확인된 숫자·예측·반대·태그만."""
    return {'id': card['id'], 'src': f"{card.get('broker')} · {card.get('title')} · {card.get('date')} · {card.get('pages')}쪽",
            'axis': card.get('axis'), 'thesis': card.get('thesis'), 'why_now': card.get('why_now'), 'chain': card.get('chain'),
            'nums': [{k: n.get(k) for k in ('id', 'what', 'value', 'unit', 'period', 'kind', 'p')} for n in card.get('nums', [])],
            'calls': card.get('calls'), 'vs_consensus': card.get('vs_consensus'), 'counter': card.get('counter'),
            'tags': card.get('tags'), 'tickers': card.get('tickers'), 'stance': card.get('stance'),
            # 12/9 19:58 석스님 "가지고 온 정보 누락하지 마 … 수집한건 알뜰하게 우리 점선면으로" — 6판 카드의 깊은 칸도 장부 판단에
            'flow': [{'head': f.get('head'), 'body': f.get('body')} for f in (card.get('flow') or [])][:7],
            'assumptions': card.get('assumptions'), 'us_take': card.get('us_take'), 'risks': card.get('risks')}


def deep_today(ledger, cards):
    """5판(12/9 19:29 석스님 "매일 1~2개만 깊이 있게 인뎁스처럼 브리프에 넣어줘"): 가장 최근 고른 날의 1~2편 카드 → 브리프 Lens 탭 맨 위 '오늘의 인뎁스'.
    카드에 있는 우리 말·확인된 숫자만(원문 문장 없음). 모델을 부르지 않는다(토큰 0)."""
    for p in sorted(glob.glob(os.path.join(ledger, 'reports', 'daily10', '20*.json')), reverse=True)[:4]:
        picks = [r for r in jload(p, {}).get('picks', []) if r.get('id') in cards and r.get('screen')]   # 4판 이후(국내·글로벌 판정을 거친) 것만
        if not picks:
            continue
        out = []
        for r in picks[:3]:
            c = cards[r['id']]
            nums = c.get('nums') or []
            out.append({'id': c['id'], 'src': f"{c.get('broker') or '증권사 미상'} · {c.get('title')}", 'date': c.get('date'), 'pages': c.get('pages'),
                        'url': c.get('url'), 'thesis': c.get('thesis'), 'why_now': c.get('why_now'), 'stance': c.get('stance'),
                        'flow': [{'head': f.get('head'), 'body': f.get('body'),
                                  'nums': [{k: n.get(k) for k in ('what', 'value', 'unit', 'period', 'p')} for n in nums if n.get('id') in (f.get('nums') or [])]}
                                 for f in (c.get('flow') or [])][:7],
                        'chain': [x.get('step') for x in (c.get('chain') or [])][:6] if not c.get('flow') else [],
                        'nums': [{k: n.get(k) for k in ('what', 'value', 'unit', 'period', 'kind', 'p')} for n in nums][:12],
                        'vs_consensus': c.get('vs_consensus'), 'assumptions': (c.get('assumptions') or [])[:3], 'counter': c.get('counter'),
                        'us_take': (c.get('us_take') or [])[:4], 'calls': [{k: x.get(k) for k in ('what', 'target', 'by')} for x in (c.get('calls') or [])][:4],
                        'reader': 'Opus 함께' if '+' in str(c.get('reader') or '') else '제미나이' if 'gemini' in str(c.get('reader') or '') else 'Claude'})
        return {'date': jload(p, {}).get('date'), 'updated': NOW.isoformat(timespec='minutes'), 'items': out}
    return {'date': TODAY, 'updated': NOW.isoformat(timespec='minutes'), 'items': []}


def load_cards(ledger, days):
    cut = (NOW - dt.timedelta(days=days)).strftime('%Y-%m-%d')
    out = {}
    for p in glob.glob(os.path.join(ledger, 'reports', 'cards', '20*', '*.json')):
        c = jload(p, None)
        if isinstance(c, dict) and c.get('id') and (c.get('check') or {}).get('ok') and str(c.get('made_at', '')) >= cut:
            out[c['id']] = c
    return out


def fill_ev(evs, cards, used):
    """ev [{card, n}] → 카드의 확인된 숫자로 값을 다시 채움. 카드·숫자가 없으면 버림."""
    out = []
    for e in evs or []:
        c = cards.get(str(e.get('card')))
        if not c:
            continue
        n = next((x for x in c.get('nums', []) if x.get('id') == e.get('n')), None) if e.get('n') else None
        row = {'card': c['id'], 'src': f"{c.get('broker') or '증권사 미상'} · {c.get('title')}", 'date': c.get('date'), 'url': c.get('url')}
        if n:
            row.update(n=n['id'], what=n.get('what'), value=n.get('value'), unit=n.get('unit'), period=n.get('period'), kind=n.get('kind'), p=n.get('p'))
        elif e.get('n'):
            continue
        used.add(c['id'])
        out.append(row)
    return out


META_HEAD = re.compile(r'^\s*(첫\s*장부(다|입니다)?[.。]?\s*|[가-힣\s]{0,8}(세움|등록|강해짐|약해짐|그대로|깨짐|빠짐|충돌|논리|싹)[가-힣\s]{0,4}(\([^)]*\))?\s*[:：]\s*)')


def unmeta(t):
    """독자 글 앞에 붙은 작업 말(첫 장부다·새로 세움: 등)을 걷어 낸다 — 화면엔 시장 내용만."""
    t = str(t or '')
    while True:
        u = META_HEAD.sub('', t, count=1)
        if u == t:
            return u.strip()
        t = u


def clean(res, cards):
    used = set()
    res['headline'] = unmeta(res.get('headline'))
    for c in res.get('changes') or []:
        c['line'] = unmeta(c.get('line'))
    for t in res.get('theses', [])[:MAX_THESES]:
        for s in t.get('chain') or []:
            s['ev'] = fill_ev(s.get('ev'), cards, used)
        if t.get('counter'):
            t['counter']['ev'] = fill_ev(t['counter'].get('ev'), cards, used)
        t['cards'] = [x for x in t.get('cards', []) if x in cards]
        used.update(t['cards'])
        t['src'] = [{'card': x, 'src': f"{cards[x].get('broker') or '증권사 미상'} · {cards[x].get('title')}", 'date': cards[x].get('date')} for x in t['cards']]
    res['theses'] = res.get('theses', [])[:MAX_THESES]
    for cf in res.get('conflicts', [])[:MAX_CONFLICTS]:
        for side in ('a', 'b'):
            s = cf.get(side) or {}
            s['ev'] = fill_ev(s.get('ev'), cards, used)
            s['cards'] = [x for x in s.get('cards', []) if x in cards]
            used.update(s['cards'])
            s['src'] = [{'card': x, 'src': f"{cards[x].get('broker') or '증권사 미상'} · {cards[x].get('title')}", 'date': cards[x].get('date')} for x in s['cards']]
    res['conflicts'] = res.get('conflicts', [])[:MAX_CONFLICTS]
    for sd in res.get('seeds', []):
        c = cards.get(sd.get('card'))
        if c:
            sd['src'] = f"{c.get('broker') or '증권사 미상'} · {c.get('title')}"
            used.add(c['id'])
    return res, used


def gemini_view(payload):
    sys.path.insert(0, os.path.join(HUB, 'core', 'agents', 'tasks'))
    os.environ.setdefault('AGENT_TASKS_BUDGET_S', '7200')   # run.py의 시간 예산(36분)은 일감 통로용 — 카드·장부 작업은 넉넉히
    try:
        import run as R
    except Exception:  # noqa: BLE001
        return None, '통로 없음'
    body = SYS_GEM + '\n\n' + json.dumps(payload, ensure_ascii=False)
    if len(body.encode()) < 120000:   # 명령줄 한도 안이면 agy(구독) 먼저
        res = R.run_gemini_cli(body, 'json', 480)
        if res.get('data'):
            return res['data'], 'gemini-cli'
    res = R.run_gemini_api(body, 'json', 480)
    return (res.get('data'), 'gemini-api') if res.get('data') else (None, str(res.get('error'))[:120])


def repick(hub):
    """오늘 판이 이미 공개됐으면(release 뒤에 Lens가 새로 써진 경우) 오늘 판과 겹치지 않는 3개(show)를 바로 다시 고른다 — 12/10."""
    if not os.path.exists(os.path.join(hub, 'core', 'brief', 'editions', f'{TODAY}.json')):
        return
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'brief', 'tools'))
        import lens_pick
        print('Lens 다시 고름', lens_pick.run(TODAY))
    except Exception as e:  # noqa: BLE001
        print('Lens 다시 고르기 실패', type(e).__name__, e)


def carry_day(hub, prev):
    """새 카드가 없는 날 — 어제 공개 Lens의 논리를 오늘 날짜 파일로 넘긴다(모델 안 부름). 어제 '오늘 바뀐 것'·머리글은 시점이 지난
    말이라 빼고(예: '내일 FOMC'), 화면이 '새 리포트 없음 — M/D 장부 그대로'를 띄우게 carried_from을 적는다. show·pick은 release 뒤 lens_pick이 오늘 판으로 다시."""
    pub = {k: v for k, v in prev.items() if k not in ('show', 'pick', 'headline', 'changes')}
    pub.update({'date': TODAY, 'updated': NOW.isoformat(timespec='minutes'), 'headline': None, 'changes': [],
                'carried_from': prev.get('carried_from') or prev.get('date'),
                'note': f"새 리포트 카드가 없어 논리는 {(prev.get('carried_from') or prev.get('date'))} 장부 그대로입니다."})
    st = dict(pub.get('stats') or {}); st['new_today'] = 0; pub['stats'] = st
    for p in (os.path.join(hub, 'core', 'brief', 'lens', 'latest.json'), os.path.join(hub, 'core', 'brief', 'lens', f'{TODAY}.json')):
        jsave(p, pub)
    print(f"새 카드 없음 — {pub['carried_from']} 장부를 {TODAY} 날짜로 넘김(API 0원)")
    repick(hub)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--days', type=int, default=14)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    L = os.path.join(a.ledger, 'reports', 'lens')
    led = jload(os.path.join(L, 'ledger.json'), {'about': 'Lens 논리 장부 — lens.py가 매일 고침', 'theses': [], 'conflicts': [], 'seeds': [], 'last_card_at': ''})
    cards = load_cards(a.ledger, a.days)
    # 12/10 석스님 '렌즈가 어제 판 그대로': 새 카드를 made_at으로만 가르면 늦게 들여온 카드(B·import — made_at이 앞선 것)를 놓친다
    # → 본 카드 id(seen)도 함께 본다(seen 없던 옛 장부는 made_at만).
    seen = set(led.get('seen') or [])
    new = {k: v for k, v in cards.items() if str(v.get('made_at', '')) > led.get('last_card_at', '') or (seen and k not in seen)}
    pub_latest = jload(os.path.join(a.hub, 'core', 'brief', 'lens', 'latest.json'), {}) or {}
    if a.check:   # 새 카드가 없어도 공개 Lens 날짜가 오늘이 아니면 돈다(카드 없이 '오늘 날짜 장부'를 씀 — API 0원)
        sys.exit(0 if not new and pub_latest.get('date') == TODAY else 1)
    try:   # 5판: 오늘의 인뎁스(1~2편) — 장부 판단과 따로, 모델 없이 먼저 써 둔다
        dp = deep_today(a.ledger, cards)
        jsave(os.path.join(a.hub, 'core', 'brief', 'lens', 'deep.json'), dp)
        ip0 = os.path.join(a.ledger, 'reports', 'cards', 'index.json')   # 쓰임 장부 — 인뎁스로 실린 카드
        idx0 = jload(ip0, {'cards': {}})
        for it in dp['items']:
            u = idx0['cards'].get(it['id'], {}).setdefault('used_by', []) if it['id'] in idx0['cards'] else None
            if u is not None and 'brief-deep' not in u:
                u.append('brief-deep')
        jsave(ip0, idx0)
        print(f"오늘의 인뎁스 {len(dp['items'])}편({dp.get('date')})")
    except Exception as e:  # noqa: BLE001
        print('인뎁스 쓰기 실패', type(e).__name__)
    if not new and not a.force:
        if pub_latest.get('date') and pub_latest.get('date') != TODAY:
            carry_day(a.hub, pub_latest)
        else:
            print('새 카드 없음 — 장부 그대로')
        return
    old = {k: v for k, v in cards.items() if k not in new}
    payload = {'today': TODAY, 'ledger': {k: led.get(k) for k in ('theses', 'conflicts', 'seeds')},
               'new_cards': [compact(c) for c in sorted(new.values(), key=lambda c: c['id'])],
               'recent_cards_brief': [{'id': c['id'], 'src': f"{c.get('broker') or '증권사 미상'} · {c.get('title')}", 'thesis': c.get('thesis'), 'tags': c.get('tags'),
                                       'nums': [{k: n.get(k) for k in ('id', 'what', 'value', 'unit', 'period')} for n in c.get('nums', [])[:6]]}
                                      for c in sorted(old.values(), key=lambda c: c['id'])]}
    # 선별은 통과했지만 아직 안 고른 리포트(대기열) — 표지·목차 판정 한 줄을 '점'으로 함께 준다(원문은 안 읽음, 토큰 적음)
    st = jload(os.path.join(a.ledger, 'reports', 'daily10', 'state.json'), {})
    payload['queue_points'] = [{'src': f"{c.get('broker')} · {c.get('title')}", 'date': c.get('date'), 'pages': c.get('pages'),
                                'kind': (c.get('screen') or {}).get('kind'), 'why': (c.get('screen') or {}).get('why')}
                               for c in st.get('pool', {}).values() if (c.get('screen') or {}).get('ok')][:30]
    t0 = time.time()
    gem, gem_how = gemini_view(payload)
    print(f'제미나이 의견: {gem_how}')
    sys.path.insert(0, os.path.join(HUB, 'chart', 'tools'))
    import claude_api as CA
    if not C.budget_ok(1.5):
        print('리포트 API 몫 상한 — 오늘 장부는 쉼(대안: 내일 몫으로 이어서, 카드는 그대로 쌓임)'); return
    m = CA.Meter('report-lens', TODAY)
    blocks = [json.dumps(payload, ensure_ascii=False), '제미나이 의견(다른 시각):\n' + json.dumps(gem, ensure_ascii=False) if gem else '제미나이 의견: 없음(오늘은 혼자 판단)',
              '위 장부와 카드로 오늘 논리 장부 JSON 하나.']
    # 12/8 20:00 첫 실행: 답이 길이 한도에서 끊겨 JSON이 깨짐 → 한도를 넉넉히, 끊기면 한 번 '짧게'로 다시
    model = C.tier(os.environ.get('LENS_TIER', 'top'))
    res = None
    for k, (mx, extra) in enumerate(((32000, ''), (24000, '\n\n[다시] 앞 답이 길어 끊겼다. 논리 최대 6개·충돌 최대 3개·사슬 단계 최대 4개·싹 최대 5개로 줄여 JSON 하나만.'))):
        raw = CA.call(m, f'Lens 장부{" 다시" if k else ""}', model, [SYS_LENS], blocks[:-1] + [blocks[-1] + extra], max_tokens=mx, think_budget=6000)
        try:
            res = CA.parse_json(raw)
            break
        except ValueError as e:
            print(f'장부 답 읽기 실패({e}) — {"짧게 다시" if not k else "포기"}')
    C.save_cost(m, 'lens-' + TODAY.replace('-', ''), time.time() - t0)
    if not isinstance(res, dict) or not res.get('theses') and not res.get('conflicts'):
        print('장부 답이 틀과 다름 — 어제 장부 유지'); return
    res, used = clean(res, cards)
    for t in res['theses']:
        t.setdefault('since', TODAY)
    led['seen'] = sorted(set(led.get('seen') or []) | set(cards))[-3000:]
    led.update({'theses': res['theses'],
                'conflicts': res['conflicts'], 'seeds': res.get('seeds', [])[:12], 'headline': res.get('headline'),
                'last_card_at': max(str(c.get('made_at', '')) for c in cards.values()) if cards else led.get('last_card_at', ''),
                'updated': NOW.isoformat(timespec='minutes')})
    # 어제 broken이었던 것은 오늘 장부에서 뺀다(한 번 보여 줌)
    prev_broken = {t.get('id') for t in jload(os.path.join(L, 'ledger.json'), {}).get('theses', []) if t.get('status') == 'broken'}
    led['theses'] = [t for t in led['theses'] if not (t.get('status') == 'broken' and t.get('id') in prev_broken)]
    jsave(os.path.join(L, 'ledger.json'), led)
    day = {'date': TODAY, 'headline': res.get('headline'), 'changes': res.get('changes', []), 'gemini': res.get('gemini'), 'gemini_route': gem_how,
           'new_cards': sorted(new), 'n_cards_window': len(cards), 'cost_usd': m.usd}
    jsave(os.path.join(L, 'day', f'{TODAY}.json'), day)
    # 쓰임 장부 — 카드 색인 used_by, 7일 동안 안 쓰인 카드
    ip = os.path.join(a.ledger, 'reports', 'cards', 'index.json')
    idx = jload(ip, {'cards': {}})
    for cid in used:
        if cid in idx['cards'] and 'lens' not in idx['cards'][cid].setdefault('used_by', []):
            idx['cards'][cid]['used_by'].append('lens')
    jsave(ip, idx)
    week = (NOW - dt.timedelta(days=7)).strftime('%Y-%m-%d')
    recent = {k: v for k, v in idx['cards'].items() if str(v.get('made_at', '')) >= week}
    picks = []
    for p in sorted(glob.glob(os.path.join(a.ledger, 'reports', 'daily10', '20*.json')))[-7:]:
        picks += jload(p, {}).get('picks', [])
    have = set(idx['cards'])
    usage = {'at': NOW.isoformat(timespec='minutes'), 'week_cards': len(recent), 'used': sum(1 for v in recent.values() if v.get('used_by')),
             'unused': [{'id': k, 'title': v.get('title')} for k, v in recent.items() if not v.get('used_by')],
             'picks_week': len(picks), 'picks_without_card': [p['id'] for p in picks if p['id'] not in have],
             'readers': {r: sum(1 for v in recent.values() if str(v.get('reader', '')).startswith(r)) for r in ('claude-judge', 'claude-work', 'claude-b', 'gemini')}}
    jsave(os.path.join(L, 'usage.json'), usage)
    # 공개 Lens 파일(브리프 Lens 탭)
    pub = {'date': TODAY, 'updated': NOW.isoformat(timespec='minutes'), 'headline': res.get('headline'), 'changes': res.get('changes', []),
           'theses': led['theses'], 'conflicts': led['conflicts'], 'seeds': led['seeds'],
           'terms': res.get('terms') if isinstance(res.get('terms'), dict) else {},
           'stats': {'cards_14d': len(cards), 'new_today': len(new), 'used_week': usage['used'], 'week_cards': usage['week_cards']},
           'note': ''}
    for p in (os.path.join(a.hub, 'core', 'brief', 'lens', 'latest.json'), os.path.join(a.hub, 'core', 'brief', 'lens', f'{TODAY}.json')):
        jsave(p, pub)
    print(f"Lens: 논리 {len(led['theses'])} · 충돌 {len(led['conflicts'])} · 새 카드 {len(new)} · 쓰인 카드(7일) {usage['used']}/{usage['week_cards']} · ${m.usd:.2f}")
    print('  ' + str(res.get('headline'))[:120])
    repick(a.hub)


if __name__ == '__main__':
    main()
