#!/usr/bin/env python3
"""석스 브리프 글 규칙 코드 검사 (석스님 12/9 14:20 ①~⑧ 중 로직 몫, 2026-12-09 B 실행기 — 일감 20261209-1436).

checks.py(검사)·brief_select.py(선정)·lens_pick.py(렌즈)가 함께 쓰는 규칙 함수. 판단 문장은 쓰지 않는다.

  ① 겹침   lead_of(제목 주인공 종목) · overlap_check(같은 주인공 = 실패, 카드 나눔 = 고칠 것) · merge_groups(slate '합칠 후보')
  ② 섹터   sector_of(에너지·소비·헬스케어·금융·산업·정책·기타) · sector_check(축 밖 서로 다른 섹터 3개↑) · impact(파급력 점수)
  ③ 시기   timing_check(지난 판에 실린 사건 = 실패, 새 사실이면 '후속' 표시) · horizon_check(확인·전망 시기 판 날짜+62일 안)
  ⑤ 용어   glossary_check(core/brief/glossary.json 목록 — 첫 등장 괄호 풀이 없으면 경고)
  ⑥ 확신   conf_check(핫이슈 conf 0~100 없으면 실패)
  ⑦ 코멘트 numeric_sentences(숫자만 나열한 문장) · INTERNAL_RE('문턱' 같은 내부 말) — seoks 풍향계 코멘트 검사와 같은 기준
  ⑨ 문장   style_check(core/brief/style.json — 금지 말·물음 머리 물음표·'○○ 수준' 뒤 숫자) · gloss_move(용어 괄호 풀이 → 판 gloss 칸, 화면은 밑줄 풀이) — 석스님 12/10 09:56

    python3 core/brief/tools/rules.py selftest
    python3 core/brief/tools/rules.py check <판.json> [--prev <지난 판.json>]   # 새 규칙만 따로 보기
"""
import datetime as dt
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edrules  # noqa: E402 — 판 날짜별 유효 규칙(core/brief/rules_by_date.json)

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BRIEF = os.path.join(HUB, 'core', 'brief')
PROFILE = os.path.join(HUB, 'core', 'data', 'companies', 'us_profile.json')
GLOSSARY = os.path.join(BRIEF, 'glossary.json')
STYLE = os.path.join(BRIEF, 'style.json')
KST = dt.timezone(dt.timedelta(hours=9))

HORIZON_DAYS = 62          # ③ 확인·전망 시기 최대 2달(일간지)
LOCK_HM = (8, 20)          # 지난 판 잠금 시각(KST)
SECTORS = ('에너지', '소비', '헬스케어', '금융', '산업', '정책', '기타')
MIN_SECTORS = 3
# 회사 표(us_profile) 섹터 → 브리프 섹터 7
PROFILE_SECTOR = {'에너지': '에너지', '유틸리티': '에너지', '경기소비재': '소비', '필수소비재': '소비', '헬스케어': '헬스케어',
                  '금융': '금융', '부동산': '금융', '산업재': '산업', '소재': '산업', '기술': '기타', '통신': '기타'}
WINDOW_SECTOR = {'energy': '에너지', 'consumer': '소비', 'bio': '헬스케어', 'macro': '금융', 'policy': '정책', 'geo': '정책',
                 'china': '기타', 'eujp': '기타'}
# 글에서 섹터 낱말(앞에 있을수록 먼저) — 정책을 맨 앞에(셧다운 기사에 '예산·국채'가 같이 나와도 정책)
SECTOR_WORDS = (
    ('정책', r'셧다운|예산안?|관세|규제|법안|행정명령|의회|상원|하원|대선|선거|백악관|국무부|대법원|제재|보조금|세액공제'),
    ('에너지', r'유가|원유|LNG|천연가스|가스|석유|정유|OPEC|호르무즈|유조선|전력망|원전|태양광|풍력|WTI|브렌트'),
    ('헬스케어', r'제약|바이오|신약|의료|병원|FDA|임상|비만약|백신|헬스케어|보험사 의료'),
    ('금융', r'은행|금리|국채|채권|대출|신용|보험|증권사|연준|FOMC|달러|환율|부동산|모기지|사모|하이일드'),
    ('소비', r'소비|소매|유통|자동차|전기차|여행|항공권|외식|명품|의류|마트|쇼핑|연말 쇼핑|게임|미디어|스트리밍'),
    ('산업', r'제조업|방산|철강|조선업|조선사|기계 장비|공작기계|물류|운송|항공기|건설사|화학|구리|리튬|희토류|광산'),
)
# 회사 표에 없는 이름(비상장·흔한 별칭) → 의사 티커
ALIASES = {'오픈AI': 'OPENAI', '오픈에이아이': 'OPENAI', '앤트로픽': 'ANTHROPIC', '스페이스X': 'SPACEX', '스페이스엑스': 'SPACEX',
           'xAI': 'XAI', 'TSMC': 'TSM', '삼성전자': '005930.KS', 'SK하이닉스': '000660.KS', '하이닉스': '000660.KS',
           '구글': 'GOOGL', '알파벳': 'GOOGL', '페이스북': 'META', '메타': 'META', 'MS': 'MSFT', '마소': 'MSFT', '마이크로소프트': 'MSFT',
           '아마존': 'AMZN', '애플': 'AAPL', '엔비디아': 'NVDA', '테슬라': 'TSLA', '오라클': 'ORCL', '브로드컴': 'AVGO', '마이크론': 'MU',
           'AMD': 'AMD', '인텔': 'INTC', '코어위브': 'CRWV', '팔란티어': 'PLTR', '넷플릭스': 'NFLX', '버크셔': 'BRK-B'}
MEGA_CAP = 500000.0        # 백만 달러 — 5천억 달러↑ 회사가 주인공이면 파급력 가산
TOK_ONE_RE = re.compile(r'\{\{n\d+\}\}|⟦[^⟧]*⟧')   # 숫자 자리 토큰 — 늘 숫자 1개, 길이 4자로 셈
NUM_TOKEN_RE = re.compile(r'[-+]?\d[\d,]*(?:\.\d+)?\s?(?:%p|%|bp|배|달러|원|pt|포인트|억|조|만)?')
# ⑦ 내부 말 — 독자에게 쓰지 않는다('이 값을 넘으면 경고' 식으로 풀어 쓴다)
INTERNAL_RE = re.compile(r'문턱|임계(?:값|치)|트리거|발동선|컷오프|z-?점수|백분위\s?\d|pctile|regime|레짐')
STOP = set('그리고 그러나 하지만 이번 지난 오늘 어제 내일 대한 위한 따른 관련 뉴스 기사 미국 시장 주가 증시 확인 재확인 우려 기대 전망 발표 보도 결국 까지 만에 에서 으로 하다 됐다 했다'.split())

_COMP = None


def _load(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


# ── 회사 표 ──
def companies():
    """→ {'names': {한글 이름: 티커}, 'info': {티커: {sector, mcap}}} (회사 표 + 별칭). 표가 없으면 별칭만."""
    global _COMP
    if _COMP is not None:
        return _COMP
    names, info = dict(ALIASES), {}
    d = _load(PROFILE, {}) or {}
    cols = d.get('cols')
    if isinstance(cols, str):
        try:
            cols = json.loads(cols.replace("'", '"'))
        except ValueError:
            cols = None
    if isinstance(cols, list):
        ci = {c: i for i, c in enumerate(cols)}
        for r in d.get('rows') or []:
            try:
                t = r[ci['t']]
                nk = r[ci['name_ko']] if 'name_ko' in ci else None
                info[t] = {'sector': r[ci['sector']] if 'sector' in ci else None, 'mcap': r[ci['mcap']] if 'mcap' in ci else None}
                if nk and len(nk) >= 3 and nk not in names:   # 2글자 이름은 일반 낱말과 겹쳐(제미나이 검토) 별칭에만
                    names[nk] = t
            except (IndexError, KeyError, TypeError):
                continue
    _COMP = {'names': names, 'info': info, 'rx': re.compile('|'.join(re.escape(n) for n in sorted(names, key=len, reverse=True)))}
    return _COMP


def names_in(text):
    """글에 나온 회사 → [(자리, 티커)] (긴 이름 먼저 — '마이크론'이 '마이크로소프트'를 가리지 않게)."""
    C = companies()
    out = []
    for m in C['rx'].finditer(text or ''):
        # 영문 별칭은 낱말 경계에서만('AMD'가 'AMDX'에 걸리지 않게)
        a, b = m.start(), m.end()
        if re.match(r'[A-Za-z]', m.group(0)):
            if (a and re.match(r'[A-Za-z0-9]', text[a - 1])) or (b < len(text) and re.match(r'[A-Za-z0-9]', text[b])):
                continue
        elif a and re.match(r'[가-힣]', text[a - 1]):   # 한글 이름은 낱말 머리에서만('박스권'의 '박스' 같은 부분 일치 막기)
            continue
        out.append((m.start(), C['names'][m.group(0)]))
    return out


def lead_of(item):
    """제목 주인공 종목 — 칸 `lead`(티커) > 제목에 맨 먼저 나온 회사 > 카드 `syms` 첫째(slate). 없으면 None."""
    if not isinstance(item, dict):
        return None
    if 'lead' in item and not isinstance(item['lead'], dict):   # 편집자가 lead=''로 두면 주인공 없음(오탐 끄기). dict는 뇌 로직 앞뒤 주장(digest 점 스키마)이라 티커 아님
        return str(item['lead']).upper() if item['lead'] else None
    title = item.get('title') or item.get('claim') or ''
    head = re.split(r'\s[—–-]\s', title, maxsplit=1)[0]   # 줄표 앞이 주제
    hit = names_in(head) or names_in(title)
    if hit:
        return sorted(hit)[0][1]
    syms = [x for x in item.get('syms') or [] if isinstance(x, str) and not x.startswith('^') and not re.search(r'=[FX]$', x)]
    return syms[0].upper() if syms else None


# ── ② 섹터·파급력 ──
def sector_of(item):
    """→ 섹터 7 중 하나. 칸 `sector` > 제목·첫 사실·주장 낱말 > 주인공 회사 섹터 > 창문 > '기타'."""
    if not isinstance(item, dict):
        return '기타'
    if item.get('sector') in SECTORS:
        return item['sector']
    text = ' '.join(x for x in [item.get('title') or '', item.get('claim') or '', ' '.join(i for i in (item.get('inds') or []) if isinstance(i, str))] if x)
    for sec, rx in SECTOR_WORDS:
        if re.search(rx, text):
            return sec
    ld = lead_of(item)
    ps = (companies()['info'].get(ld) or {}).get('sector') if ld else None
    if ps in PROFILE_SECTOR and PROFILE_SECTOR[ps] != '기타':
        return PROFILE_SECTOR[ps]
    w = _win(item)
    if w in WINDOW_SECTOR and WINDOW_SECTOR[w] != '기타':
        return WINDOW_SECTOR[w]
    fact = item.get('fact')   # 배경 설명의 낱말은 마지막에만(제미나이 검토 — '규제' 한 번에 정책으로 끌려가지 않게)
    f0 = fact[0] if isinstance(fact, list) and fact and isinstance(fact[0], str) else ''
    for sec, rx in SECTOR_WORDS:
        if f0 and re.search(rx, f0):
            return sec
    return '기타'


def _win(item):
    w = item.get('window')
    if not w:
        for t in item.get('thr') or []:
            if isinstance(t, str) and t.startswith('win-'):
                return t[4:]
    return w


def impact(card):
    """파급력 가산점(0~30) — 시총(주인공이 초대형주) · 업종 범위(inds·syms 수) · 지수 영향(매크로·정책·에너지 창문·지수 티커)."""
    if not isinstance(card, dict):
        return 0
    pts = 0
    syms = [s for s in (card.get('syms') or []) if isinstance(s, str)]
    ld = lead_of(card) or (syms[0] if syms else None)
    cap = (companies()['info'].get(ld) or {}).get('mcap') if ld else None
    if isinstance(cap, (int, float)):
        pts += 10 if cap >= MEGA_CAP else 6 if cap >= 100000 else 2
    pts += 3 * min(len(card.get('inds') or []), 3) + 2 * min(len(syms), 3)
    w = _win(card)
    if w in ('macro', 'policy', 'energy') or any(s.startswith('^') for s in syms) or card.get('cls') == '매크로':
        pts += 8
    return min(pts, 30)


def sector_check(hot, need=MIN_SECTORS):
    """축 밖 핫이슈의 섹터가 서로 다른 것이 need개↑인가 → (ok, {섹터: [rank]})"""
    secs = {}
    for i, h in enumerate(hot or []):
        if isinstance(h, dict) and not h.get('axis'):
            secs.setdefault(sector_of(h), []).append(h.get('rank') or i + 1)
    real = [k for k in secs if k != '기타']   # '기타'(기술·중국·유럽일본 등)는 '전혀 다른 섹터'로 세지 않는다
    return len(real) >= need, secs


# ── ① 겹침 ──
def _cards_of(h):
    out = set()
    for c in (h.get('cards') or []) if isinstance(h, dict) else []:
        if isinstance(c, str):
            out.add(c[5:] if c.startswith('card:') else c)
    if isinstance(h, dict) and isinstance(h.get('card'), str):
        out.add(h['card'])
    return out


def overlap_check(hot):
    """→ (fail[(where, what)], fix[(where, what)]) — 같은 주인공 종목 = 실패, 카드를 나누면 고칠 것(합칠 후보)."""
    fail, fix = [], []
    by_lead = {}
    for i, h in enumerate(hot or []):
        ld = lead_of(h)
        if ld:
            by_lead.setdefault(ld, []).append(i)
    for ld, ix in by_lead.items():
        if len(ix) > 1:
            fail.append((f'front.hot[{ix[1]}].title', f'제목 주인공 {ld}가 {"·".join(str((hot[i] or {}).get("rank") or i + 1) for i in ix)}위에 겹침 — 한 기사로 합쳐 조금 더 길게(①)'))
    seen = {}
    for i, h in enumerate(hot or []):
        for c in _cards_of(h):
            seen.setdefault(c, []).append(i)
    pairs = set()
    for c, ix in seen.items():
        if len(ix) > 1:
            pairs.add((tuple(ix), c))
    for ix, c in sorted(pairs):
        fix.append((f'front.hot[{ix[1]}].cards', f'카드 {c}를 {"·".join(str((hot[i] or {}).get("rank") or i + 1) for i in ix)}위가 나눔 — 같은 사건이면 합칠 것(①)'))
    return fail, fix


def merge_groups(items):
    """slate 항목 → 합칠 후보 묶음 [{ranks, cards, why}] — 같은 주인공 티커 · 같은 카드(card·members) · 같은 실(thr, 창문 실 win-* 제외)."""
    n = len(items)
    par = list(range(n))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    why = {}

    def join(a, b, w):
        ra, rb = find(a), find(b)
        if ra != rb:
            par[rb] = ra
        why.setdefault((min(a, b), max(a, b)), set()).add(w)
    keys = []
    for s in items:
        ld = lead_of(s)
        cards = {s.get('card')} | set(s.get('members') or []) if s.get('card') else set(s.get('members') or [])
        thr = {t for t in (s.get('thr') or []) if isinstance(t, str) and not t.startswith('win-') and not t.startswith('new:')}
        keys.append((ld, {c for c in cards if c}, thr))
    for a in range(n):
        for b in range(a + 1, n):
            la, ca, ta = keys[a]
            lb, cb, tb = keys[b]
            if la and la == lb:
                join(a, b, f'주인공 {la}')
            if ca & cb:
                join(a, b, '같은 카드')
            if ta & tb:
                join(a, b, f'같은 실 {sorted(ta & tb)[0]}')
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    out = []
    for g in groups.values():
        if len(g) < 2:
            continue
        ws = sorted({w for (a, b), v in why.items() if a in g and b in g for w in v})
        # 꼭 합칠 짝(같은 주인공·같은 카드)은 항목마다 따로 — 같은 실로만 이어진 항목까지 '꼭'으로 묶지 않는다(제미나이 검토)
        strong = {i: [items[j].get('rank') or j + 1 for j in g if j != i and any(not w.startswith('같은 실') for w in why.get((min(i, j), max(i, j)), ()))] for i in g}
        out.append({'ranks': [items[i].get('rank') or i + 1 for i in g], 'cards': [items[i].get('card') for i in g], 'why': ws,
                    'strong': any(strong.values()), 'strong_pairs': {items[i].get('rank') or i + 1: v for i, v in strong.items() if v}})
    return out


# ── ③ 시기 ──
def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def _ts(s):
    """카드 시각 문자열 → KST datetime(날짜만이면 그날 00:00 KST)."""
    if not s:
        return None
    s = str(s)
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', s.strip()):   # 날짜만 = 그날 끝으로(00:00으로 읽으면 미국 날짜 새 사건이 '지난 판 전'이 됨 — 제미나이 검토)
        d = _d(s)
        return dt.datetime(d.year, d.month, d.day, 23, 59, tzinfo=KST) if d else None
    try:
        t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=KST)
    except ValueError:
        d = _d(s)
        return dt.datetime(d.year, d.month, d.day, 23, 59, tzinfo=KST) if d else None


def card_time(card):
    """카드의 사건 시각 — event_date > date > known_at > src[].date 중 가장 이른 것."""
    if not isinstance(card, dict):
        return None
    keys = ('event_date', 'date', 'known_at')
    for k in keys:   # 시각까지 있는 값 먼저
        v = card.get(k)
        if isinstance(v, str) and 'T' in v:
            return _ts(v)
    for k in keys:
        t = _ts(card.get(k))
        if t:
            return t
    ts = [_ts(s.get('date')) for s in card.get('src') or [] if isinstance(s, dict)]
    ts = [t for t in ts if t]
    return min(ts) if ts else None


def prev_edition(ed, root=BRIEF):
    """ed 앞의 마지막 공개 판(editions/index.json) → (날짜, 판 dict) 또는 (None, None)."""
    idx = _load(os.path.join(root, 'editions', 'index.json'), {}) or {}
    eds = sorted(x['edition'] for x in idx.get('editions', []) if isinstance(x, dict) and isinstance(x.get('edition'), str) and x['edition'] and x['edition'] < (ed or ''))
    for e in reversed(eds):
        doc = _load(os.path.join(root, 'editions', f'{e}.json'))
        if isinstance(doc, dict):
            return e, doc
    return None, None


def _words(t):
    return {w for w in re.findall(r'[가-힣A-Za-z0-9]{2,}', t or '') if w not in STOP and not w.isdigit()}


def timing_check(hot, ed, prev=None, prev_ed=None, cards=None):
    """→ (fail, fix). 지난 판에 실린 사건(같은 카드)인데 새 카드가 없으면 실패(새 소식 탈락), 새 카드가 있으면 '후속' 표시 요구.
    카드 사건 시각이 모두 지난 판 잠금(전 판 날 08:20 KST) 전이고 지난 판에 같은 주인공·낱말이 있으면 실패, 없으면 원문 확인(고칠 것)."""
    fail, fix = [], []
    if prev is None:
        prev_ed, prev = prev_edition(ed)
    if not isinstance(prev, dict):
        return fail, fix
    pf = prev.get('front') or prev
    phot = [h for h in (pf.get('hot') or []) if isinstance(h, dict)]
    pcards = set()
    for h in phot:
        pcards |= _cards_of(h)
    for n in (prev.get('nums') or {}).values():
        tok = (n or {}).get('tok') if isinstance(n, dict) else None
        if isinstance(tok, str) and tok.startswith('card:'):
            pcards.add(re.split(r'[#|]', tok[5:], maxsplit=1)[0])
    pd = _d(prev_ed or prev.get('edition'))
    plock = dt.datetime(pd.year, pd.month, pd.day, *LOCK_HM, tzinfo=KST) if pd else None
    cidx = {c.get('event_id'): c for c in (cards or []) if isinstance(c, dict) and c.get('event_id')}
    plead = {}
    for j, h in enumerate(phot):
        ld = lead_of(h)
        if ld:
            plead.setdefault(ld, []).append((j, _words(h.get('title'))))
    for i, h in enumerate(hot or []):
        if not isinstance(h, dict):
            continue
        w = f'front.hot[{i}]'
        mine = _cards_of(h)
        old_cards, new_cards = mine & pcards, mine - pcards
        follow = h.get('follow') is True or '후속' in (h.get('title') or '')
        if old_cards and not new_cards:
            fail.append((w, f'지난 판({prev_ed})에 실린 사건 — 새 카드 없음(③ 새 소식 탈락, 새 사실이 있을 때만 후속): {sorted(old_cards)[0]}'))
            continue
        if old_cards and new_cards and not follow:
            fix.append((f'{w}.follow', f'지난 판에 실린 사건의 후속 — follow:true 또는 제목에 \'후속\'(③)'))
        times = [card_time(cidx[c]) for c in mine if c in cidx]
        times = [t for t in times if t]
        stale = bool(plock and times and max(times) < plock)
        ld = lead_of(h)
        same = [j for j, ws in plead.get(ld, []) if len(ws & _words(h.get('title'))) >= 2] if ld else []
        if stale and not follow:
            if same:
                fail.append((w, f'사건 시각이 지난 판 잠금({prev_ed} 08:20) 전이고 지난 판 {same[0] + 1}위와 같은 사건 — 새 소식 아님(③)'))
            else:
                fix.append((w, f'사건 시각이 지난 판 잠금({prev_ed} 08:20) 전 — 원문 날짜 확인, 지난 판 몫이면 빼거나 새 사실로 후속(③)'))
        elif same and not old_cards and not follow:
            fix.append((w, f'지난 판 {same[0] + 1}위와 같은 주인공·낱말 — 같은 사건이면 새 사실만 후속으로(③)'))
    return fail, fix


_DATE_RES = (
    ('nyk', re.compile(r'내년\s?(\d{1,2})월(?:\s?(\d{1,2})일)?')),
    ('ymd', re.compile(r'(?<!\d)(20\d\d)-(\d{1,2})-(\d{1,2})(?!\d)')),
    ('ykm', re.compile(r'(?<!\d)(20\d\d)년\s?(\d{1,2})월(?:\s?(\d{1,2})일)?')),
    ('kmd', re.compile(r'(?<![\d년])(\d{1,2})월\s?(\d{1,2})일')),
    ('md', re.compile(r'(?<![\d/.\-])(\d{1,2})/(\d{1,2})(?![\d/%]|\s?분기|\s?년물|년)')),
    ('km', re.compile(r'(?<![\d년.])(\d{1,2})월(?!\s?\d{1,2}일|물|간|째|분)')),
)


def dates_in(text, ed):
    """글 속 날짜 → [(원문, date)] — 연도가 없으면 판 날짜에 가장 가까운 해. 달만 있으면 그달 1일(너그럽게)."""
    e = _d(ed)
    out, taken = [], []
    s = text or ''
    for kind, rx in _DATE_RES:
        for m in rx.finditer(s):
            if any(a <= m.start() < b for a, b in taken):
                continue
            g = m.groups()
            try:
                if kind == 'nyk':
                    d = dt.date(e.year + 1, int(g[0]), int(g[1] or 1))
                elif kind == 'ymd':
                    d = dt.date(int(g[0]), int(g[1]), int(g[2]))
                elif kind == 'ykm':
                    d = dt.date(int(g[0]), int(g[1]), int(g[2] or 1))
                else:
                    mo, da = (int(g[0]), int(g[1])) if kind in ('kmd', 'md') else (int(g[0]), 1)
                    if not 1 <= mo <= 12 or not 1 <= da <= 31:
                        continue
                    if kind == 'md' and (mo, da) in ((1, 2), (1, 3), (2, 3), (1, 4), (3, 4)):   # 분수(1/2·3/4)는 날짜로 안 봄
                        continue
                    cands = []
                    for y in (e.year - 1, e.year, e.year + 1):
                        try:
                            cands.append(dt.date(y, mo, da))
                        except ValueError:
                            pass
                    if not cands:
                        continue
                    d = min(cands, key=lambda x: abs((x - e).days))
            except ValueError:
                continue
            taken.append((m.start(), m.end()))
            out.append((m.group(0), d))
    return out


def horizon_check(front, brief, ed, days=HORIZON_DAYS):
    """확인·전망 시기(hot[].wrong_if 글 속 날짜 · preds check.by · ifthen by · cal_look when)가 판 날짜+days 안인가 → fail[(where, what)]"""
    e = _d(ed)
    if not e:
        return []
    lim = e + dt.timedelta(days=days)
    out = []
    for i, h in enumerate((front or {}).get('hot') or []):
        if not isinstance(h, dict):
            continue
        far = [(raw, d) for raw, d in dates_in(h.get('wrong_if') or '', ed) if d > lim]
        if far:
            out.append((f'front.hot[{i}].wrong_if', f'확인 시기 {far[0][0]}({far[0][1]})가 2달({lim}) 넘음 — 일간지는 2달 안, 먼 전망은 석코노미 몫(③)'))
    for part, d in (('front', front), ('brief', brief)):
        for i, p in enumerate((d or {}).get('preds') or []):
            by = _d(((p or {}).get('check') or {}).get('by')) if isinstance(p, dict) else None
            if by and by > lim:
                out.append((f'{part}.preds[{i}].check.by', f'예측 확인 {by}가 2달({lim}) 넘음(③)'))
    for i, x in enumerate((brief or {}).get('ifthen') or []):
        by = _d((x or {}).get('by')) if isinstance(x, dict) else None
        if by and by > lim:
            out.append((f'brief.ifthen[{i}].by', f'조건판 기한 {by}가 2달({lim}) 넘음(③)'))
    cl = (front or {}).get('cal_look')
    if isinstance(cl, dict):
        for k, v in cl.items():
            wd = _d(v.get('when')) if isinstance(v, dict) else None
            if wd and wd > lim:
                out.append((f'front.cal_look.{k}.when', f'일정 {wd}가 2달 넘음(③)'))
    return out


# ── ⑥ 확신 ──
def conf_check(hot):
    out = []
    for i, h in enumerate(hot or []):
        c = (h or {}).get('conf') if isinstance(h, dict) else None
        if c is None or isinstance(c, bool) or not isinstance(c, (int, float)) or not 0 <= c <= 100:
            out.append((f'front.hot[{i}].conf', '확신(conf 0~100 — 이 해석이 맞을 확률) 빠짐(⑥)'))
    return out


# ── ⑤ 용어 ──
def glossary():
    g = _load(GLOSSARY, {}) or {}
    t = g.get('terms') if isinstance(g, dict) else None
    return t if isinstance(t, dict) else {}


def glossary_check(front, terms=None):
    """핫이슈 본문에서 목록 용어 뒤에 괄호 풀이가 붙었으면 → warn[(where, what)] (12/10부터 반대: 풀이는 화면 밑줄 클릭)"""
    terms = glossary() if terms is None else terms
    if not terms:
        return []
    seq = []
    hot = sorted([(i, h) for i, h in enumerate((front or {}).get('hot') or []) if isinstance(h, dict)], key=lambda x: x[1].get('rank') or 99)
    for i, h in hot:
        for k in ('fact', 'meaning', 'link', 'wrong_if'):   # 제목은 짧은 머리라 빼고 본문만
            v = h.get(k)
            for j, s in enumerate(v if isinstance(v, list) else [v]):
                if isinstance(s, str) and s:
                    seq.append((f'front.hot[{i}].{k}' + (f'[{j}]' if isinstance(v, list) else ''), s))
    out, done = [], set()
    keys = sorted(terms, key=len, reverse=True)
    rxs = {t: re.compile((r'(?<![A-Za-z0-9])' if re.match(r'[A-Za-z0-9]', t) else '') + re.escape(t) + (r'(?![A-Za-z0-9])' if re.search(r'[A-Za-z0-9]$', t) else ''),
                         re.I if re.match(r'[A-Za-z]', t) else 0) for t in keys}
    key_of = lambda t: str(terms[t]).strip().lower()   # 같은 풀이(Capex·capex, 세마포·Semafor)는 한 번만
    for where, s in seq:
        for t in keys:
            if key_of(t) in done:
                continue
            m = rxs[t].search(s)
            if not m:
                continue
            done.add(key_of(t))
            after = s[m.end():m.end() + 3]
            if re.match(r'\s?\(', after):   # 12/10 석스님: 괄호 풀이는 글을 끊는다 → 화면 밑줄 풀이(클릭)로. 잠글 때 gloss_move가 옮김
                out.append((where, f'"{t}" 뒤 괄호 풀이 — 괄호 빼고 밑줄 풀이로(glossary.json에 있음)(⑤·12/10)'))
    return out


# ── ⑦ 코멘트: 숫자만 나열한 문장 ──
def sentences(text):
    """마침표·물음표·느낌표·줄바꿈으로 나눈다('보다 '·'필요 ' 같은 데서 자르지 않게 — 제미나이 검토)."""
    return [x.strip() for x in re.split(r'(?<=[\.\!\?])\s+|\n+', text or '') if x.strip()]


def _nums(sent):
    s = TOK_ONE_RE.sub('#NUM', sent or '')
    return s, s.count('#NUM') + sum(1 for m in NUM_TOKEN_RE.finditer(s.replace('#NUM', '')) if re.search(r'\d', m.group(0)))


def numeric_ratio(sent):
    """문장에서 숫자(토큰 포함)가 차지하는 비율 — 글자 수 기준(공백 뺌)."""
    t, k = _nums(sent)
    t = re.sub(r'\s', '', t)
    if not t:
        return 0.0
    rest = t.replace('#NUM', '')
    n = 4 * t.count('#NUM') + sum(len(m.group(0)) for m in NUM_TOKEN_RE.finditer(rest) if re.search(r'\d', m.group(0)))
    return n / (len(rest) + 4 * t.count('#NUM'))


def numeric_sentences(text, ratio=0.22, min_nums=3):
    """숫자 되읽기 문장 — 숫자가 min_nums개↑이고 비율이 ratio↑ → [문장]"""
    out = []
    for s in sentences(text):
        if _nums(s)[1] >= min_nums and numeric_ratio(s) >= ratio:
            out.append(s)
    return out


def comment_check(text):
    """⑦ 코멘트 한 칸 → [문제] (숫자 되읽기·내부 말)"""
    out = [f'숫자 되읽기: "{s[:60]}"' for s in numeric_sentences(text)]
    m = INTERNAL_RE.search(text or '')
    if m:
        out.append(f'내부 말 "{m.group(0)}" — \'이 값을 넘으면 경고\' 식으로 풀어 쓸 것')
    return out


# ── ⑨ 문장 규칙(석스님 12/10 09:56 — 지적받은 말은 style.json에 쌓아 다음 호부터 코드가 막는다) ──
TEXT_SKIP = {'src', 'by', 'who', 'ref', 'label', 'id', 'pid', 'thr', 'axis', 'window', 'sector', 'seat', 'area', 'measure', 'vs',
             'at', 'date', 'ed', 'card', 'cards', 'syms', 'key', 'url', 'tag', 'kind', 'state', 'lead', 'gloss', 'nums', 'checks',
             'revisions', 'cover', 'stance', 'regime', 'sym', 'ticker', 'unit', 'fmt', 'series', 'metric'}
NUM_NEAR_RE = re.compile(r'\{\{n\d+\}\}|⟦[^⟧]*⟧|\d[\d,.]*\s?(?:%p?|bp|달러|원|배|pt)')


def style():
    d = _load(STYLE, {}) or {}
    return d if isinstance(d, dict) else {}


def text_fields(o, path=''):
    """판(front·brief) 안 독자에게 보이는 글 칸 → [(path, str)] — 한글이 있는 문자열만, 출처·식별 칸은 뺀다."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k in TEXT_SKIP or str(k).startswith('_'):
                continue
            out += text_fields(v, f'{path}.{k}' if path else str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += text_fields(v, f'{path}[{i}]')
    elif isinstance(o, str) and re.search(r'[가-힣]', o):
        out.append((path, o))
    return out


def style_check(front, brief=None, st=None):
    """→ fail[(where, what)] — 금지 말·물음 머리 마침표·'○○ 수준' 숫자 없음. 지적은 '바꿀 말'과 함께."""
    st = style() if st is None else st
    out = []
    bans = [(re.compile(b['rx']), b) for b in st.get('ban') or [] if isinstance(b, dict) and b.get('rx')]
    qh = re.compile(st['question_heads']) if st.get('question_heads') else None
    vg = re.compile(st['vague_level']) if st.get('vague_level') else None
    for where, t in text_fields({'front': front or {}, 'brief': brief or {}}):
        for rx, b in bans:
            m = rx.search(t)
            if m:
                out.append((where, f'금지 말 "{m.group(0)}" → {b.get("say", "풀어 쓸 것")}(⑨ {b.get("why", "")})'))
        if qh:
            m = qh.search(t)
            if m:
                out.append((where, f'물음 머리 "{m.group(0)[-14:]}" — 물음이면 물음표(?)로 끝낼 것(⑨ 12/10)'))
        if vg:
            for sent in sentences(t):
                m = vg.search(sent)
                if m and not NUM_NEAR_RE.search(sent[m.end():m.end() + 18]):
                    out.append((where, f'"{m.group(0)}" 뒤에 실제 값이 없음 — "회의 전 수준(3.52%)"처럼 숫자 토큰을 바로 붙일 것(⑨ 12/10)'))
    return out


GLOSS_NO = re.compile(r'\d|\{\{|⟦|보도|인용|집계|기준|추정|예상치|점검|리포트|@|발표|제출|위\)|^\s*[A-Z0-9 .,&-]+\s*$')
TIME_WORDS = set('올해 내년 작년 지난 이번 오늘 어제 내일 당시 이후 이전 그날'.split())


def _term_before(t, i):
    """괄호 앞 낱말(풀이 대상) → (start, term) — 마지막 어절, 두 글자 이하 한글이면 앞 어절까지(근원 물가·변동성 지수)."""
    j = i
    while j > 0 and not t[j - 1].isspace() and t[j - 1] not in '"\'“”‘’,.·':
        j -= 1
    term = t[j:i]
    if not term or re.search(r'[는은던한된할다]$', term) or re.search(r'\d', term) or not re.search(r'[가-힣A-Za-z]', term):
        return None
    if re.fullmatch(r'[가-힣]{1,2}', term) and j > 1 and t[j - 1] == ' ':
        k = j - 1
        while k > 0 and not t[k - 1].isspace():
            k -= 1
        prev = t[k:j - 1]
        if re.fullmatch(r'[가-힣]{2,4}', prev) and prev not in TIME_WORDS and not re.search(r'[은는이가을를의에도와과로]$', prev):
            return k, prev + ' ' + term
    return j, term


def gloss_move(doc, terms=None):
    """잠글 때: 글 속 '용어(풀이)'를 '용어'로 바꾸고 풀이는 doc['gloss'][용어]에 — 화면 lib.js gloss()가 밑줄 클릭 풀이로 연다.
    출처·숫자·순위 괄호('(오늘 2위)'·'(블룸버그 보도)'·'({{n3}})'·'(SMH)')는 건드리지 않는다. → 옮긴 수"""
    terms = glossary() if terms is None else terms
    gl = dict(doc.get('gloss') or {})
    n = 0
    rx = re.compile(r'\(([^()]{3,48})\)')

    def fix(t):
        nonlocal n
        out, last = [], 0
        for m in rx.finditer(t):
            body = m.group(1).strip()
            if GLOSS_NO.search(body) or body.endswith('다'):
                continue
            tb = _term_before(t, m.start())
            if not tb:
                continue
            j, term = tb
            if re.fullmatch(r'[A-Za-z0-9&.\- ]+', term) and re.match(r'[A-Z]{2,5},', body) and term not in terms:
                continue   # 'ETF(RSP, …)' — 일반어에 종목 이름을 단 괄호는 풀이가 아니다
            if term in terms or (len(body) >= 8 and ' ' in body):   # 짧은 덧말('고객(데이터센터)'·'이자(가산금리)')은 뜻을 좁히는 말이라 둔다
                gl.setdefault(term, body)
                out.append(t[last:m.start()])
                last = m.end()
                n += 1
        out.append(t[last:])
        return ''.join(out)

    def walk(o):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if k in TEXT_SKIP or str(k).startswith('_'):
                    continue
                if isinstance(v, str):
                    o[k] = fix(v)
                else:
                    walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, str):
                    o[i] = fix(v)
                else:
                    walk(v)
    walk(doc.get('front'))
    walk(doc.get('brief'))
    if gl:
        doc['gloss'] = gl
    return n


# ── 한 번에(checks.run이 부름) ──
def run(front, brief, ed=None, cards=None, prev=None, prev_ed=None):
    """→ {'fail': [(where, what)], 'fix': [...], 'warn': [...], 'checks': {...}}"""
    hot = (front or {}).get('hot') or []
    fail, fix, warn, ch = [], [], [], {}
    of, ox = overlap_check(hot)
    fail += of
    fix += ox
    ch['lead_dup'] = len(of)
    ok, secs = sector_check(hot)
    ch['off_sectors'] = sorted(secs)
    if hot and not ok and edrules.get('sector3', str(ed or '')[:10] or '0000', True):   # 판 날짜별(rules_by_date.json sector3) — 12/15부터 대장 업종 구성, 다른 섹터 3개 규칙 없음
        fix.append(('front.hot', f'축 밖 섹터 {len(secs)}개({"·".join(sorted(secs))}) — 서로 다른 섹터 {MIN_SECTORS}개 이상(②)'))
    cf = conf_check(hot)
    fail += cf
    ch['conf_missing'] = len(cf)
    if ed:
        tf, tx = timing_check(hot, ed, prev, prev_ed, cards)
        fail += tf
        fix += tx
        ch['stale'] = len(tf)
        hz = horizon_check(front, brief, ed)
        fail += hz
        ch['horizon'] = len(hz)
    gl = glossary_check(front)
    warn += gl
    ch['gloss'] = len(gl)
    sc = style_check(front, brief)   # ⑨ 12/10 — 지적받은 말·물음표·'수준' 뒤 숫자: 고칠 것(잠글 때는 rules_at_lock 스위치)
    fail += sc
    ch['style'] = len(sc)
    # ⑦ 숫자 뜻 한 줄(desk_reads)도 코멘트와 같은 기준 — 숫자 되읽기·내부 말은 경고(풍향계 코멘트 원본 검사는 seoks check_comments.py)
    dr = (front or {}).get('desk_reads')
    cm = 0
    for k, v in (dr.items() if isinstance(dr, dict) else []):
        for m in comment_check(v if isinstance(v, str) else ''):
            warn.append((f'front.desk_reads.{k}', f'{m}(⑦)'))
            cm += 1
    ch['comment'] = cm
    return {'fail': fail, 'fix': fix, 'warn': warn, 'checks': ch}


# ── 시험 ──
def selftest():
    hot = [{'rank': 1, 'title': '엔비디아 서류·중국 의혹 — 반도체만 깊게 빠졌다', 'axis': ['semi'], 'cards': ['cl:a', 'cl:b'], 'conf': 80,
            'wrong_if': '12/11까지 반도체 지수가 약하면'},
           {'rank': 2, 'title': '테슬라·스페이스X 합병 결렬 — 테슬라 급락', 'axis': [], 'window': 'consumer', 'cards': ['cl:t'], 'conf': 88,
            'wrong_if': '2027년 3월 전에 협상을 다시 열면'},
           {'rank': 3, 'title': '셧다운 시한 12일 0시 — 이란전 예산에 막혀', 'axis': [], 'window': 'policy', 'cards': ['cl:s']},
           {'rank': 4, 'title': '카타르 LNG선까지 피격 — 호르무즈 위험', 'axis': [], 'window': 'geo', 'cards': ['cl:h'], 'conf': 78,
            'fact': ['세마포 보도로 LNG선 피격이 알려졌다.'], 'wrong_if': '9월보다 낮으면, 1월 FOMC 전에'},
           {'rank': 5, 'title': '젠슨 황 복귀시킨 엔비디아 이사회, 소송에', 'axis': ['ai'], 'cards': ['cl:b', 'cl:n'], 'conf': 72}]
    assert lead_of(hot[0]) == 'NVDA' and lead_of(hot[1]) == 'TSLA' and lead_of(hot[4]) == 'NVDA', [lead_of(h) for h in hot]
    of, ox = overlap_check(hot)
    assert len(of) == 1 and 'NVDA' in of[0][1] and any('cl:b' in x[1] for x in ox), (of, ox)
    assert [sector_of(h) for h in hot[1:4]] == ['소비', '정책', '에너지'], [sector_of(h) for h in hot[1:4]]
    assert sector_check(hot)[0]
    assert not sector_check([{'axis': [], 'window': 'policy', 'title': '관세'}, {'axis': [], 'title': '셧다운'}, {'axis': [], 'title': '예산'}])[0]
    assert conf_check(hot) == [('front.hot[2].conf', conf_check(hot)[0][1])]
    hz = horizon_check({'hot': hot, 'preds': [{'check': {'by': '2027-03-01'}}]}, {'ifthen': [{'by': '2026-12-16'}]}, '2026-12-09')
    assert any('hot[1].wrong_if' in w for w, _ in hz) and any('preds[0]' in w for w, _ in hz) and not any('hot[3]' in w for w, _ in hz), hz
    ds = dates_in('12/11까지, 1월 FOMC, 9월보다, 2027년 3월, 10년물 금리, 3분기', '2026-12-09')
    assert [str(d) for _, d in ds] == ['2027-03-01', '2026-12-11', '2027-01-01', '2026-09-01'], ds
    prev = {'edition': '2026-12-08', 'front': {'hot': [{'rank': 1, 'title': '테슬라·스페이스X 합병 결렬 — 웃돈 빠져 테슬라 급락', 'cards': ['cl:t']},
                                                      {'rank': 2, 'title': '오라클 대출', 'cards': ['cl:o']}]}}
    cards = [{'event_id': 'cl:h', 'known_at': '2026-12-07T21:00+09:00'}, {'event_id': 'cl:s', 'known_at': '2026-12-09T01:00+09:00'}]
    tf, tx = timing_check(hot, '2026-12-09', prev, '2026-12-08', cards)
    assert len(tf) == 1 and 'hot[1]' in tf[0][0], (tf, tx)
    assert any('hot[3]' in w and '잠금' in m for w, m in tx), tx
    h2 = [dict(hot[1], cards=['cl:t', 'cl:t2'])]
    tf2, tx2 = timing_check(h2, '2026-12-09', prev, '2026-12-08', [])
    assert not tf2 and any('follow' in w for w, _ in tx2), (tf2, tx2)
    # ⑤ 12/10부터 반대: 괄호 풀이가 있으면 경고, 없으면 통과(풀이는 화면 밑줄 클릭)
    assert glossary_check({'hot': [{'rank': 1, 'title': 'LNG 값', 'fact': ['LNG(액화천연가스)가 올랐다', 'LNG가 또']}]}, {'LNG': 'x'})
    assert not glossary_check({'hot': [{'rank': 1, 'title': 'LNG 값', 'fact': ['LNG가 올랐다']}]}, {'LNG': 'x'})
    # ⑨ 문장 규칙(12/10)
    st = {'ban': [{'rx': '역진적', 'say': 'x'}, {'rx': '세 ?축(?:·실)?', 'say': 'y'}],
          'question_heads': r'(?:이게|왜)[^.?!\n]{0,24}(?:중요한가|인가)\.', 'vague_level': r'(?:회의|고점) ?(?:전 )?수준'}
    bad = {'hot': [{'meaning': '물가는 가장 역진적인 부담이다.\n\n이게 왜 중요한가. 2년물 금리가 회의 전 수준 아래로 내려가면 끝.'}]}
    r9 = style_check(bad, {}, st)
    assert len(r9) == 3, r9
    good = {'hot': [{'meaning': '물가는 소득이 적은 사람에게 더 무겁다.\n\n이게 왜 중요한가? 2년물 금리가 회의 전 수준({{n7}}) 아래로 내려가면 끝.'}]}
    assert not style_check(good, {}, st), style_check(good, {}, st)
    d = {'front': {'hot': [{'fact': ['연준(미 연방준비제도)은 올렸다. 10년물은 내려왔다({{n3}}). 오늘 2위(엔비디아 신용)와 같다.',
                                     '변동성 지수(VIX, 주가 출렁임에 대한 시장 예상)도 내렸다. 반도체 ETF(SMH)는 올랐다.']}]}, 'brief': {}}
    assert gloss_move(d, {}) == 2, d
    f = d['front']['hot'][0]['fact']
    assert f[0].startswith('연준은 올렸다') and '({{n3}})' in f[0] and '(엔비디아 신용)' in f[0] and '(SMH)' in f[1], f
    assert d['gloss'] == {'연준': '미 연방준비제도', '변동성 지수': 'VIX, 주가 출렁임에 대한 시장 예상'}, d['gloss']
    ns = numeric_sentences('VIX는 17.2, 하이일드 스프레드 3.1%, 10년물 4.6%다. 겁은 차분한데 신용은 아직 조용하다는 뜻이다.')
    assert len(ns) == 1 and ns[0].startswith('VIX'), ns
    assert comment_check('이 문턱을 넘으면 위험하다') and not comment_check('겁이 줄었으니 이번 주는 신용 쪽을 본다.')
    g = merge_groups([{'rank': 1, 'card': 'a', 'title': '엔비디아 10-Q', 'thr': ['ai-capex']}, {'rank': 2, 'card': 'b', 'title': '엔비디아 이사회 소송'},
                      {'rank': 3, 'card': 'c', 'title': '오라클 대출', 'thr': ['ai-capex']}, {'rank': 4, 'card': 'd', 'title': '셧다운'}])
    assert len(g) == 1 and g[0]['ranks'] == [1, 2, 3] and g[0]['strong'], g
    assert impact({'syms': ['NVDA'], 'inds': ['반도체', 'AI'], 'window': None}) > impact({'syms': ['CRWV']})
    # 제미나이 검토 반영: 분기·분수·내년, 날짜만 카드, lead='' 끄기, 한글 부분 일치
    assert [str(d) for _, d in dates_in('1/4분기, 3/4, 2/10년물, 내년 7월', '2026-12-09')] == ['2027-07-01'], dates_in('1/4분기, 3/4, 2/10년물, 내년 7월', '2026-12-09')
    tf4, tx4 = timing_check([{'title': '새 사건', 'cards': ['cl:z']}], '2026-12-10', {'front': {'hot': []}}, '2026-12-09', [{'event_id': 'cl:z', 'date': '2026-12-09'}])
    assert not tf4 and not tx4, (tf4, tx4)
    assert lead_of({'lead': '', 'title': '엔비디아'}) is None and lead_of({'title': '박스권 장세', 'syms': ['^GSPC']}) is None
    print('rules selftest 통과')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
    if len(sys.argv) > 2 and sys.argv[1] == 'check':
        doc = _load(sys.argv[2], {})
        prev, ped = None, None
        if '--prev' in sys.argv:
            pp = sys.argv[sys.argv.index('--prev') + 1]
            prev, ped = _load(pp), os.path.basename(pp)[:10]
        r = run(doc.get('front'), doc.get('brief'), doc.get('edition'), None, prev, ped)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 1 if r['fail'] else 0
    print(__doc__)


if __name__ == '__main__':
    sys.exit(main() or 0)
