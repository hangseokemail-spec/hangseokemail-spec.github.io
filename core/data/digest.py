#!/usr/bin/env python3
"""정보원 소화 — 소화 카드·묶음·쓰임 장부 (O-hq-정보원소화, 2026-12-02 19:22 — O-hq-리포트소화실 + O-hq-정보원풀을 하나로).

선생님 12/2 19:10 "열심히 정보만 모으고 소화 못하고 버리는건 아닌지 … 지속적으로 활용되지 않는 소스는 버려도 될것 같아."

흐름: 수집기(feed-reports·feed-blogs·Paper 수집기 …) → 사건 장부(ledger events) → **읽기 줄(queue)** →
Claude가 한 글을 한 번 읽고 **소화 카드**(put_cards) → **묶음**(am 05:50 · pm 18:20 · week 토 06:00) →
앱은 묶음·카드만 읽고, 발행물에 쓴 카드 id를 **mark_used**로 남김 → 소스마다 주간 '쓰인 카드 ÷ 만든 카드'(usage.json).

    import sys; sys.path.insert(0, '<허브>/core/data'); import digest
    digest.get_digest('am')                       # 오늘 아침 묶음(없으면 그 자리에서 만듦)
    digest.mark_used(['card:report:…'], app='bridge', where='2026-12-03 시장의 시각')

손으로:
    python3 core/data/digest.py queue [--limit 40] [--hours 48] [--out q.json]   # 아직 카드가 없는 글(등급 순)
    python3 core/data/digest.py put cards.json                                  # 카드 넣기(같은 id는 한 번)
    python3 core/data/digest.py build am|pm|week|auto [--date YYYY-MM-DD]            # 묶음 만들기 → share/digest/
    python3 core/data/digest.py usage [--weeks 4]                               # 소스별 주간 쓰임 → core/data/feeds/usage.json
    python3 core/data/digest.py sync <seoks-ledger 경로>                          # 서버: 우편함 카드·쓰임 넣기 + 읽기 줄·묶음 내보내기(아래 '다리')
    python3 core/data/digest.py selftest

두는 곳(비공개 — 서버 장부 자리, ledger.root()):
    <root>/cards/<만든 KST 날짜>.jsonl     소화 카드
    <root>/used/<YYYY-MM>.jsonl            쓰임 기록 {card, app, where, at}
    <share>/digest/<날짜>-<am|pm|week>.json 묶음(share = $RUNNER_ROOT/share, 서버 밖이면 <root>/share)
허브(공개)에는 core/data/feeds/usage.json — 소스 키별 개수만(문장·제목 없음).

카드 규칙(지시서 원문 요지)
- 한 글 = 읽기 1회. 하루 상한 40건(넘으면 A·한경 유료·B·이웃 블로그 순).
- 칸: cls(기업·산업·매크로·전략·기타) · claim(핵심 주장 한 줄) · nums(근거 숫자 3개 이내) · syms(symbols.json 키) ·
  inds(산업 키) · view(의견·목표가 변화, 없으면 빈칸) · valid_until(유효 기간).
- 공개 화면에는 증권사·제목·핵심 한 줄·링크만. 문장 통째·비중 숫자 금지.
- 끄는 기준 때문에 억지로 카드를 쓰지 않는다 — 실제로 발행물에 쓴 것만 mark_used.
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ledger  # noqa: E402

KST = ledger.KST
CLS = ('기업', '산업', '매크로', '전략', '기타')
KINDS = ('report', 'hankyung', 'blog', 'news', 'x', 'youtube', 'telegram')
DAILY_CAP = 40
NUMS_MAX = 3
OFF_WEEKS = 4
# 끄기 전에 선생님께 먼저 알림만(자동으로 끄지 않음) — 지시서 '예외'
PROTECT = ('blog:', 'hankyung', 'report:A')
USAGE = os.path.join(HERE, 'feeds', 'usage.json')

# ── 석스 브리프 새 판 칸(S2 1-1, 2026-12-07) — 모두 기본값 있는 선택 칸. 옛 Paper·Bridge 카드는 그대로 통과한다 ──
TYPES = ('event', 'report', 'blog', 'fringe', 'gist')
AXES = ('ai', 'semi', 'cyber')
STANCES = ('bull', 'bear', 'neutral')
FACTS = ('발표', '보도', '소문')   # 회사·정부가 직접 낸 것 / 언론·증권사가 확인해 전한 것 / 이름 없는 출처나 방에서만 도는 말(12/25)
STANCE_ALIAS = {'긍정': 'bull', '부정': 'bear', '중립': 'neutral', 'positive': 'bull', 'negative': 'bear'}
VIEWS = ('up', 'keep', 'down', 'new', 'none')
VIEW_ALIAS = {'상향': 'up', '유지': 'keep', '하향': 'down', '신규': 'new', '없음': 'none', '': 'none'}
# 창문 실 8(S2 5절) — threads.json에 아직 없어도 받는다
WIN_THREADS = ('win-macro', 'win-policy', 'win-geo', 'win-energy', 'win-consumer', 'win-bio', 'win-china', 'win-eujp')
NEW_THR_DAILY = 2
# type별 하루 상한 — type 칸을 직접 단 카드(새 판)만 센다. 옛 사슬 카드는 DAILY_CAP(읽기 줄)만.
TYPE_CAPS = {'event': 60, 'blog': 20, 'fringe': 5, 'gist': 3}
REPORT_CAPS = {'A': 5, 'B': 15}
THREADS_JSON = os.path.join(HERE, 'threads.json')
LAST_SKIPPED = []  # 마지막 put_cards에서 상한·중복 아닌 이유로 뺀 카드 [{event_id, why}]


def now():
    return dt.datetime.now(KST)


def _ts(s):
    return ledger._ts(s)


def _jl(path):
    out = []
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def _append(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def share_dir():
    base = os.path.join(os.environ['RUNNER_ROOT'], 'share') if os.environ.get('RUNNER_ROOT') else os.path.join(ledger.root(), 'share')
    p = os.path.join(base, 'digest')
    os.makedirs(p, exist_ok=True)
    return p


# ── 소스 키·우선순위 ──
def src_key(e):
    """소스(끄고 켜는 단위). report는 증권사, blog는 블로그, x·youtube·telegram은 계정·채널, news는 매체."""
    k, m = e.get('kind'), e.get('metrics') or {}
    if k == 'report':
        return f'report:{m.get("broker") or "?"}'
    if k == 'blog':
        return f'blog:{m.get("blog") or "?"}'
    if k == 'hankyung' or m.get('tier') == 'hankyung_paid':
        return 'hankyung'
    who = m.get('account') or m.get('channel') or m.get('outlet') or m.get('source') or '?'
    return f'{k}:{who}'


def rank(e):
    """읽는 순서: A 장문 → 한경 유료 → B → 이웃 블로그 → C → D. 같으면 최근 것 먼저."""
    m = e.get('metrics') or {}
    if m.get('tier') == 'hankyung_paid' or e.get('kind') == 'hankyung':
        r = 1
    elif m.get('tier') == 'neighbor_blog':
        r = 3
    else:
        r = {'A': 0, 'B': 2, 'C': 4, 'D': 5}.get(e.get('grade'), 6)
    return r


def card_id(event_id):
    return f'card:{event_id}'


# ── 카드 ──
def _card_files():
    return sorted(glob.glob(os.path.join(ledger.root(), 'cards', '*.jsonl')))


def get_cards(since=None, until=None, cls=None, syms=None, asof=None, ids=None):
    """카드 목록(made_at 순). since/until은 ISO 시각 또는 날짜."""
    lo, hi, lim = _ts(since), _ts(until), _ts(asof)
    cls = set([cls] if isinstance(cls, str) else cls or [])
    syms = set([syms] if isinstance(syms, str) else syms or [])
    ids = set(ids or [])
    gone = _voided()
    out = []
    for f in _card_files():
        for c in _jl(f):
            if c.get('void') or c.get('event_id') in gone:
                continue
            t = _ts(c.get('made_at'))
            if (lo and t < lo) or (hi and t > hi) or (lim and t > lim):
                continue
            if cls and c.get('cls') not in cls:
                continue
            if syms and not syms & set(c.get('syms') or []):
                continue
            if ids and c['id'] not in ids:
                continue
            out.append(c)
    return sorted(out, key=lambda c: c['made_at'])


def _have_cards():
    return {c['event_id'] for f in _card_files() for c in _jl(f)}


def _voided():
    """숨긴 카드의 event_id(12/8 리포트 거르기 — 이미 넣은 카드를 빼는 길). 장부 줄은 지우지 않고 void 줄만 덧붙인다."""
    return {c['event_id'] for f in _card_files() for c in _jl(f) if c.get('void')}


# ── 소화 카드 열쇠 칸(O-hq-점선면 4, 12/8): w·hits ──
GRADE_W = {'A': 1.5, 'B': 1.2, 'C': 1.0, 'D': 0.5}
_HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
_SPK = None
_DICT = None


def _speakers():
    global _SPK
    if _SPK is None:
        try:
            now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
            _SPK = {x['name']: float(x.get('weight') or 1.0) for x in json.load(open(os.path.join(_HUB, 'core', 'voices', 'speakers.json'), encoding='utf-8'))['speakers']
                    if not x.get('from') or dt.datetime.fromisoformat(x['from']) <= now}   # 12/21 from 칸 — 그 시각부터 화자 가중
        except (OSError, ValueError, KeyError, TypeError):
            _SPK = {}
    return _SPK


def card_weight(c):
    """core/reports/WEIGHTS.md 1·2절: 등급 가중(한경 유료 1.4·이웃 블로그 1.2) × 화자 가중 × 나이(산업·인뎁스 6개월, 그 밖 1개월 지나면 절반), 상한 2.5."""
    sk = str(c.get('src_key') or '')
    g = 1.4 if sk == 'hankyung' else 1.2 if sk.startswith('blog:') and c.get('grade') == 'C' and c.get('weight') else GRADE_W.get(c.get('grade'), 1.0)
    rep = c.get('report') if isinstance(c.get('report'), dict) else {}
    spk = _speakers().get(str(rep.get('analyst') or c.get('speaker') or ''), 1.0)
    age = 1.0
    try:
        k = _ts(c.get('known_at'))
        long_ = (rep.get('pages') or 0) >= 20 or c.get('cls') == '산업'
        if k and (now() - k).days > (182 if long_ else 30):
            age = 0.5
    except Exception:  # noqa: BLE001
        pass
    return round(min(2.5, g * spk * age), 2)


def _dict_ids():
    global _DICT
    if _DICT is None:
        ids = set()
        try:
            ids |= set(json.load(open(os.path.join(_HUB, 'core', 'thesis', 'indicators.json'), encoding='utf-8'))['ids'])
        except (OSError, ValueError, KeyError):
            pass
        try:
            ids |= set(json.load(open(os.path.join(ledger.root(), '..', 'thesis', 'beliefs.json') if not os.environ.get('LEDGER_DIR') else
                                      os.path.join(os.environ['LEDGER_DIR'], 'thesis', 'beliefs.json'), encoding='utf-8')).get('ids') or [])
        except (OSError, ValueError, AttributeError):
            pass
        _DICT = ids
    return _DICT


def clean_hits(hits):
    """hits[{to, dir}] — to가 지표 사전(core/thesis/indicators.json·비공개 B#) 밖이면 버림, dir은 +|-."""
    ok = _dict_ids()
    out = []
    for h in hits or []:
        if isinstance(h, dict) and h.get('to') in ok and h.get('dir') in ('+', '-') and {'to': h['to'], 'dir': h['dir']} not in out:
            out.append({'to': h['to'], 'dir': h['dir']})
    return out


def evid(days=7, until=None):
    """논리 카드용 — 지난 days일 카드 hits를 지표 id별로 {plus, minus, top}(top = w 가장 큰 카드 id)."""
    hi = until or now()
    cards = get_cards(since=(hi - dt.timedelta(days=days)).isoformat(), until=hi.isoformat())
    out = {}
    for c in cards:
        for h in c.get('hits') or []:
            e = out.setdefault(h['to'], {'plus': 0, 'minus': 0, 'top': None, '_w': -1})
            e['plus' if h['dir'] == '+' else 'minus'] += 1
            if (c.get('w') or 0) > e['_w']:
                e['_w'], e['top'] = c.get('w') or 0, c['id']
    for e in out.values():
        e.pop('_w', None)
    return out


def _norm_card(c, ev=None):
    c = dict(c)
    if not c.get('event_id'):
        raise ValueError('카드에 event_id가 없음')
    ev = ev or {}
    typed = bool(c.get('type'))  # 새 판 카드인가(type을 직접 달았나)
    if typed and not c.get('cls'):
        c['cls'] = '기타'
    c['id'] = card_id(c['event_id'])
    c.setdefault('kind', ev.get('kind'))
    c.setdefault('src_key', src_key(ev) if ev else c.get('src_key'))
    c.setdefault('grade', ev.get('grade'))
    c.setdefault('weight', (ev.get('metrics') or {}).get('weight'))
    c.setdefault('title', ev.get('title'))
    c.setdefault('link', ev.get('link'))
    c.setdefault('known_at', ev.get('known_at'))
    if c.get('cls') not in CLS:
        raise ValueError(f'cls는 {CLS} 중 하나: {c.get("cls")}')
    if not (c.get('claim') or '').strip():
        raise ValueError('claim(핵심 한 줄)이 비었음')
    c['nums'] = list(c.get('nums') or [])[:NUMS_MAX]
    c['syms'] = sorted(set(c.get('syms') or []))
    c['inds'] = sorted(set(c.get('inds') or []))
    c.setdefault('view', '')
    c.setdefault('valid_until', None)
    c['private'] = True
    c.setdefault('made_at', now().isoformat(timespec='seconds'))
    c['w'] = card_weight(c)          # 코드가 매김(LLM 아님) — WEIGHTS.md 등급×화자×나이
    c['hits'] = clean_hits(c.get('hits'))
    c.setdefault('by', 'claude')
    _norm_brief(c, typed)
    try:   # 뇌 로직 점 칸은 덧붙이는 칸 — 어떤 입력에서도 카드 넣기(아침 소화)를 멈추지 않는다(검수 brain4: inf lag·root=1 TypeError)
        _norm_point(c, ev)
    except Exception as e:  # noqa: BLE001
        if isinstance(c.get('lead'), dict):
            c['lead_drop'] = 'point-error'
            c.pop('lead', None)
        c.setdefault('_warn', []).append(f'point: {type(e).__name__}') if isinstance(c.get('_warn', []), list) else None
    return c


# ── 뇌 로직 점 스키마(final.md 3-2, 일감 4 — 12/9) — lead 검증·root·taint·ts_pub. 토큰 0(코드만) ──
PT_VER = 'pt-2026-12-09.1'
LEAD_MAX_D = 92          # 앞보기 상한 3개월(final.md 10절) — 넘는 lead는 세우지 않는다
SIGN_ALIAS = {'+': '+', '-': '-', '양': '+', '음': '-', 'pos': '+', 'neg': '-', 'up': '+', 'down': '-',
              '같은 방향': '+', '반대 방향': '-', '1': '+', '-1': '-', '+1': '+'}
# 원문에 '앞→뒤' 주장이 있다는 표지(코드 확인 — 판단은 judge 몫, 여기선 근거 문장이 있는지만)
LEAD_CUE_RE = re.compile(r'→|->|앞서|선행|뒤따|뒤이어|이어(?:지|진|져)|따라\s?(?:오|움직)|끌어|이끌|밀어\s?올|반영되|전이|파급|시차|후행|'
                         r'(?:개월|달|분기|주|일|년)\s?(?:뒤|후)|leads?\b|lead(?:s|ing)?\s+to|ahead of|precede|follow(?:s|ed)?\b|drives?\b|pass(?:es)?\s+through|\blag(?:s|ged)?\b',
                         re.I)
# 12/9 판정 1-②: 부정문('선행하지 않는다'·'앞서지 않는다'·'이어지지 않' …)은 앞뒤 주장이 아님 — lead로 통과시키지 않음
LEAD_NEG_RE = re.compile(r'(?:앞서|선행하|뒤따르|뒤따라|이어지|이어져|따라오|따라 움직이|전이되|파급되|반영되|후행하)\S{0,2}\s?(?:지\s?(?:않|못|도 않)|는\s?(?:것은|건)\s?아니)|'
                         r'(?:앞서|선행|이어|뒤따|전이|파급)\S{0,3}\s?(?:없|아니)|'
                         r"\b(?:does|do|did)\s?n[o']t\s+(?:lead|precede|drive|follow)|\bnot\s+(?:lead|precede|drive)|\bno\s+lead", re.I)
# 우리 산출물·모델 글(되먹임 금지 — taint=1). src_key·url·by에서 찾는다.
# 12/9 판정 1-④(brain4 검수): '석스'·'seoks'는 낱말로만 — '카리스석스'(석스님 개인 방, 사람 글) 같은 이름 안 글자는 오탐
TAINT_RE = re.compile(r'seoks\.app|hangseokemail-spec|(?<![가-힣A-Za-z])석스(?![가-힣]*님|-리서치)(?=\s|$|[^가-힣]|\s?브리프|\s?가판대)|\bseoks\b|seokonomy|석코노미|'
                      r'^(?:brief|bridge|paper|wind|seoks|model|ai|gpt|gemini|claude|llm)[:/]|:(?:gpt|gemini|claude|chatgpt)$|chatgpt\.com|perplexity\.ai', re.I)


def lag_to_days(lag):
    """'1분기'·'2개월'·'6주'·'10일'·숫자(일) → 일수. 못 읽으면 None."""
    if lag in (None, ''):
        return None
    if isinstance(lag, (int, float)):
        return int(lag) if lag > 0 else None
    s = str(lag)
    nums = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', s)]
    if not nums:
        return None
    k = max(nums)
    if '분기' in s or re.search(r'\bq', s, re.I):
        u = 91
    elif '개월' in s or '달' in s or re.search(r'mon', s, re.I):
        u = 30.4
    elif '주' in s or re.search(r'w', s, re.I):
        u = 7
    elif '일' in s or re.search(r'd', s, re.I) or re.fullmatch(r'\s*\d+(?:\.\d+)?\s*', s):
        u = 1
    elif '년' in s or re.search(r'y', s, re.I):
        u = 365
    else:
        return None
    d = int(round(k * u))
    return d if d > 0 else None


def check_lead(c):
    """judge가 단 lead{from,to,sign,lag} 검증 → (정리된 lead 또는 None, 버린 까닭 또는 None).
    원문(claim·title·lead.quote)에 앞뒤 주장 표지가 있을 때만, from·to 서로 다른 글자, sign +/-, lag 있으면 0<lag≤3개월."""
    ld = c.get('lead')
    if ld in (None, '', {}):
        return None, None
    if not isinstance(ld, dict):
        return None, None          # 글자 lead는 편집용 주인공 티커(rules.lead_of) — 그대로 둔다
    fr, to = str(ld.get('from') or '').strip(), str(ld.get('to') or '').strip()
    if not fr or not to:
        return None, 'from·to 빠짐'
    if fr == to:
        return None, 'from과 to가 같음'
    sg = SIGN_ALIAS.get(str(ld.get('sign', '')).strip().lower() if ld.get('sign') is not None else '', None)
    if sg is None:
        return None, f"sign 모름: {ld.get('sign')!r}"
    lag_d = lag_to_days(ld.get('lag'))
    if ld.get('lag') not in (None, '') and lag_d is None:
        return None, f"lag 못 읽음: {ld.get('lag')!r}"
    if lag_d is not None and lag_d > LEAD_MAX_D:
        return None, f'lag {lag_d}일 — 앞보기 상한 3개월({LEAD_MAX_D}일) 넘음'
    text = ' '.join(str(x or '') for x in (c.get('claim'), c.get('title'), ld.get('quote'), ld.get('why')))
    if not LEAD_CUE_RE.search(text):
        return None, '원문에 앞뒤 주장 표지 없음'
    if LEAD_NEG_RE.search(text):
        return None, '부정문 — 앞뒤 주장이 아님'
    out = {'from': fr[:80], 'to': to[:80], 'sign': sg, 'lag': ld.get('lag'), 'lag_d': lag_d}
    if ld.get('quote'):
        out['quote'] = str(ld['quote'])[:200]
    return out, None


# 12/9 판정 1-③: 플랫폼 주소는 도메인이 아니라 채널·작성자 단위로 뿌리(t.me/<방>·youtube.com/@<채널>·x.com/<계정>·blog.naver.com/<id> …)
PLATFORM_HOSTS = {'t.me', 'telegram.me', 'youtube.com', 'youtu.be', 'x.com', 'twitter.com', 'blog.naver.com', 'medium.com', 'substack.com',
                  'facebook.com', 'instagram.com', 'threads.net', 'tiktok.com', 'brunch.co.kr', 'tistory.com', 'cafe.naver.com', 'post.naver.com', 'linkedin.com'}


def _root_norm(x):
    """원천 하나 → 뿌리 키. url은 도메인(www 뺌, 플랫폼은 도메인/채널), src_key는 '종류:누구'까지(글 번호 뺌)."""
    s = str(x or '').strip()
    if not s:
        return None
    m = re.match(r'^[a-z]+://(?:www\.|m\.)?([^/:?#]+)(?::\d+)?(/[^?#]*)?', s, re.I)
    if m:
        host = m.group(1).lower()
        if host in PLATFORM_HOSTS:
            segs = [x for x in (m.group(2) or '').split('/') if x]
            if segs and segs[0].lower() in ('s', 'c', 'channel', 'user', 'in', 'company') and len(segs) > 1:   # t.me/s/<방>·youtube /channel/<id>
                segs = segs[1:]
            if segs and host not in ('youtu.be',):
                return f'{host}/{segs[0].lower()}'
        return host
    parts = s.split(':')
    return ':'.join(parts[:2]).lower() if len(parts) > 1 else s.lower()


def root_of(c, ev=None):
    """원천 계보 — 같은 원천 반복은 한 뿌리. 옮긴 글(via·repost_of·orig)은 원 출처로 센다."""
    ev = ev or {}
    m = ev.get('metrics') or {}
    raw = []
    given = c.get('root')
    if given:
        raw += [given] if isinstance(given, str) else [x for x in given if isinstance(x, str)]
    orig = c.get('orig') or c.get('repost_of') or m.get('orig') or m.get('repost_of') or m.get('via_orig')
    if orig:
        raw.append(orig)          # 옮긴 글 — 원 출처 한 뿌리
    alias = {}   # 12/9 판정 1-①: 같은 발행처 두 뿌리는 하나로 — 한 원천 칸에 src_key와 url이 같이 있으면 그 도메인은 src_key 뿌리로 묶음
    if not orig and not given:
        for x in c.get('src') or []:
            if isinstance(x, dict) and x.get('src_key') and x.get('url'):
                d, k = _root_norm(x['url']), _root_norm(x['src_key'])
                if d and k:
                    alias.setdefault(d, k)
    if not orig and not raw:
        for x in c.get('src') or []:
            if isinstance(x, dict):
                raw.append(x.get('src_key') or x.get('url') or x.get('name'))
        if not raw and c.get('src_key'):
            raw.append(c['src_key'])
    keep = []
    for x in raw:
        k = _root_norm(x)
        k = alias.get(k, k)
        if k and k not in keep:
            keep.append(k)
    return keep


def taint_of(c, ev=None):
    """모델·우리 산출물이면 1(무게 0), 아니면 0. 카드에 1이 이미 있으면 그대로."""
    if c.get('taint') in (1, True, '1'):
        return 1
    ev = ev or {}
    keys = [c.get('src_key'), c.get('link'), (ev.get('metrics') or {}).get('source')] + list(c.get('root') or [])
    for x in c.get('src') or []:
        if isinstance(x, dict):
            keys += [x.get('src_key'), x.get('url'), x.get('name')]
    if c.get('kind') in ('model', 'ai') or ev.get('kind') in ('model', 'ai'):
        return 1
    return 1 if any(k and TAINT_RE.search(str(k)) for k in keys) else 0


def _norm_point(c, ev=None):
    ev = ev or {}
    ld, why = check_lead(c)
    if ld:
        c['lead'] = ld
    elif isinstance(c.get('lead'), dict) or why:
        c.pop('lead', None)
        if why:
            c['lead_drop'] = why
            c.setdefault('_warn', []).append(f'lead 버림: {why}')
    c['root'] = root_of(c, ev)
    c['taint'] = taint_of(c, ev)
    # 12/9 판정 1-⑤: ts_pub 빈 값은 막지 않고 '시각 모름'(None + ts_unknown) — 시기 판정에서만 뺀다
    tp = c.get('ts_pub') or ev.get('ts_pub') or ev.get('published') or ev.get('pub_at') or c.get('known_at')
    c['ts_pub'] = tp if tp not in ('', None) else None
    if c['ts_pub'] is None:
        c['ts_unknown'] = True
    if not c.get('known_at'):   # 12/12 B 진단(일감 1235): 'cl:' 카드처럼 사건 장부에 짝이 없으면 known_at이 비어 다시 꺼내기·선점이 날짜를 못 봄
        c['known_at'] = c['ts_pub'] or c['made_at']          # 공개 시각, 없으면 만든 시각(알게 된 날보다 늦게 잡는 쪽 — 뒤 정보 아님)
        c['known_from'] = 'ts_pub' if c['ts_pub'] else 'made_at'
    c.setdefault('ver', PT_VER)
    return c


def _known_threads():
    try:
        ids = {t['id'] for t in json.load(open(THREADS_JSON, encoding='utf-8')).get('threads') or []}
    except (OSError, ValueError):
        ids = set()
    return ids | set(WIN_THREADS)


def _clip(v, lo=0, hi=100):
    if v in (None, ''):
        return None
    try:
        return max(lo, min(hi, int(round(float(v)))))
    except (TypeError, ValueError):
        return None


def _norm_brief(c, typed):
    """S2 1-1 새 칸: type·conf·score·axis·thr·window·stance·src·members·report. 고칠 수 있는 건 고치고 _warn에 적는다.
    구조가 틀린 것(type 이름)만 ValueError — 우편함에서 그 파일만 bad로."""
    warn = []
    t = c.get('type')
    if t:
        if t not in TYPES:
            raise ValueError(f'type은 {TYPES} 중 하나: {t}')
    else:
        t = 'report' if c.get('kind') == 'report' else 'event'
    c['type'] = t
    for k in ('conf', 'score'):
        raw = c.get(k)
        c[k] = _clip(raw)
        if raw not in (None, '') and c[k] is None:
            warn.append(f'{k} 숫자 아님: {raw}')
    ax = c.get('axis') or []
    ax = [ax] if isinstance(ax, str) else list(ax)
    bad = [a for a in ax if a not in AXES]
    if bad:
        warn.append(f'축 밖 이름 버림: {bad}')
    c['axis'] = [a for a in AXES if a in ax]
    thr = c.get('thr') if c.get('thr') is not None else c.get('threads')
    thr = [thr] if isinstance(thr, str) else list(thr or [])
    known = _known_threads()
    keep = []
    for x in thr:
        if x in known or (isinstance(x, str) and x.startswith('new:') and len(x) > 4):
            if x not in keep:
                keep.append(x)
        else:
            warn.append(f'모르는 실 버림: {x}')
    c['thr'] = keep
    c.pop('threads', None)
    c.setdefault('window', None)
    st = c.get('stance')
    if st in (None, ''):
        c['stance'] = None
    else:
        st = STANCE_ALIAS.get(st, st)
        if st not in STANCES:
            warn.append(f'stance 모름: {st}')
            st = None
        c['stance'] = st
    if c.get('fact') not in (None, '') + FACTS:
        warn.append(f"fact 모름: {c['fact']}")
        c['fact'] = None
    src = c.get('src')
    if isinstance(src, dict):
        src = [src]
    rows = []
    for x in src or []:
        if isinstance(x, dict):
            rows.append({k: x.get(k) for k in ('name', 'url', 'grade', 'src_key') if x.get(k) is not None})
    if not rows and typed and c.get('src_key'):
        rows = [{'src_key': c['src_key'], 'grade': c.get('grade'), 'name': c.get('title')}]
    c['src'] = rows
    c['members'] = list(c.get('members') or [])
    rep = c.get('report')
    if rep is not None:
        if not isinstance(rep, dict):
            warn.append('report가 객체 아님 — 버림')
            rep = None
        else:
            rep = dict(rep)
            v = rep.get('view')
            if isinstance(v, dict):  # S3 풍부한 칸 {rating,target,estimate}
                rep['view'] = {k: VIEW_ALIAS.get(x, x) for k, x in v.items()}
            elif v is not None:
                v = VIEW_ALIAS.get(v, v)
                if v not in VIEWS:
                    warn.append(f'report.view 모름: {v}')
                    v = 'none'
                rep['view'] = v
            if rep.get('read') not in (None, 'full', 'abstract'):
                warn.append(f"report.read 모름: {rep.get('read')}")
                rep['read'] = None
    c['report'] = rep
    nums = []
    for n in c.get('nums') or []:
        if isinstance(n, dict) and 'v' not in n and 'value' in n:  # S3 모양 {label,value,unit,asof,page} → S2 이름
            n = dict(n)
            n['v'] = n.pop('value')
            n.setdefault('u', n.pop('unit', None))
            n.setdefault('what', n.pop('label', None))
            n.setdefault('date', n.pop('asof', None))
        nums.append(n)
    c['nums'] = nums
    if warn:
        c['_warn'] = warn
    return c


def _is_backfill(c):
    """밀린 몫 메움 카드(주말 예약 실패분 등) — 하루 상한 셈에서 뺀다(선생님 2026-12-07 '대안1').
    표시: 카드 칸 backfill:true, 또는 12/7 메움분처럼 by에 '자료 채우기'."""
    return c.get('backfill') is True or '자료 채우기' in str(c.get('by') or '')


def _cap_key(c):
    if _is_backfill(c):
        return None
    if c['type'] == 'report':
        g = c.get('grade') or (c.get('report') or {}).get('grade')
        return ('report', g) if g in REPORT_CAPS else None
    return (c['type'], None) if c['type'] in TYPE_CAPS else None


def _cap_of(key):
    t, g = key
    return REPORT_CAPS[g] if t == 'report' else TYPE_CAPS[t]


def put_cards(cards, events_by_id=None):
    """같은 event_id는 한 번만. 더한 수."""
    have = _have_cards()
    events_by_id = events_by_id or {}
    del LAST_SKIPPED[:]
    rows = []
    counts, new_thr = {}, {}
    def _day(c):
        return _ts(c['made_at']).astimezone(KST).date().isoformat()
    def _load_day(day):
        if day in counts:
            return
        counts[day], new_thr[day] = {}, set()
        for o in _jl(os.path.join(ledger.root(), 'cards', f'{day}.jsonl')):
            if not o.get('_typed'):
                continue
            k = _cap_key(o) if o.get('type') else None
            if k:
                counts[day][k] = counts[day].get(k, 0) + 1
            new_thr[day] |= {x for x in o.get('thr') or [] if x.startswith('new:')}
    for c in cards:
        if isinstance(c, dict) and c.get('void') and c.get('event_id'):
            # 숨김 줄 {"event_id","void":true,"why"} — 이미 넣은 카드만, 한 번만. 같은 event_id는 다시 받지 않는다.
            if c['event_id'] in have and c['event_id'] not in _voided() and c['event_id'] not in {r['event_id'] for r in rows if r.get('void')}:
                rows.append({'id': card_id(c['event_id']), 'event_id': c['event_id'], 'void': True,
                             'why': str(c.get('why') or '')[:200], 'made_at': now().isoformat(timespec='seconds')})
            continue
        typed = bool(isinstance(c, dict) and c.get('type'))
        c = _norm_card(c, events_by_id.get(c.get('event_id')))
        if c['event_id'] in have:
            continue
        if typed:
            c['_typed'] = True
            day = _day(c)
            _load_day(day)
            k = _cap_key(c)
            if k and counts[day].get(k, 0) >= _cap_of(k):
                LAST_SKIPPED.append({'event_id': c['event_id'], 'why': f'하루 상한 {k[0]}{k[1] or ""} {_cap_of(k)}'})
                continue
            fresh = [x for x in c['thr'] if x.startswith('new:') and x not in new_thr[day]]
            room = max(0, NEW_THR_DAILY - len(new_thr[day]))
            if len(fresh) > room:
                drop = fresh[room:]
                c['thr'] = [x for x in c['thr'] if x not in drop]
                c.setdefault('_warn', []).append(f'새 실 하루 {NEW_THR_DAILY}개 넘어 버림: {drop}')
            new_thr[day] |= {x for x in c['thr'] if x.startswith('new:')}
            if k:
                counts[day][k] = counts[day].get(k, 0) + 1
        have.add(c['event_id'])
        rows.append(c)
    by_day = {}
    for c in rows:
        by_day.setdefault(_ts(c['made_at']).astimezone(KST).date().isoformat(), []).append(c)
    for day, rs in by_day.items():
        _append(os.path.join(ledger.root(), 'cards', f'{day}.jsonl'), rs)
    return len(rows)


def made_today():
    day = now().date().isoformat()
    return sum(1 for c in _jl(os.path.join(ledger.root(), 'cards', f'{day}.jsonl')) if not c.get('void'))


def queue(limit=DAILY_CAP, hours=48, kinds=KINDS):
    """아직 카드가 없는 글을 읽는 순서로. 오늘 이미 만든 수만큼 상한에서 뺀다."""
    since = (now() - dt.timedelta(hours=hours)).date().isoformat()
    have = _have_cards()
    off = set(load_usage().get('off') or [])
    evs = [e for e in ledger.get_events(kinds=list(kinds), since=since)
           if e['id'] not in have and src_key(e) not in off and not _short_report(e)]
    evs.sort(key=lambda e: (rank(e), -_ts(e['known_at']).timestamp()))
    room = max(0, limit - made_today())
    return evs[:room]


# ── 리포트 거르기(석스님 2026-12-08 19:30 — 20쪽 넘고 미국 주식·미국 기준인 것만, 원본 core/brief/RUN-digest.md 2절 0번) ──
REPORT_MIN_PAGES = 20
_US_HINT = re.compile(r'미국|美|글로벌|해외|Global|US\b|S&P|나스닥|NASDAQ|월가|연준|Fed|FOMC|달러|AI|반도체|빅테크|[A-Z]{2,5}\b')
_KR_HINT = re.compile(r'코스피|코스닥|KOSPI|KOSDAQ|국내|한국|밸류업|K-|원화|\(\d{6}\)|\d{6}')


def report_pages(e):
    p = (e.get('metrics') or {}).get('pages')
    try:
        return int(p) if p not in (None, '') else None
    except (TypeError, ValueError):
        return None


def _short_report(e):
    """쪽수를 아는 리포트가 20쪽 이하면 큐에서 뺀다(쪽수를 모르면 그대로 — 세션이 연다)."""
    if e.get('kind') != 'report':
        return False
    p = report_pages(e)
    return p is not None and p <= REPORT_MIN_PAGES


def kr_title(e):
    """제목으로 국내 중심이 분명해 보이는지 — 표시만(빼지 않음). 세션이 제목으로 거를 때 참고."""
    if e.get('kind') != 'report':
        return False
    t = e.get('title') or ''
    return bool(_KR_HINT.search(t)) and not _US_HINT.search(re.sub(r'\(\d{6}\)|\d{6}|KOSPI|KOSDAQ', '', t))


# ── 묶음 ──
WINDOWS = {
    # 때: (시작 = 기준일 전날/당일 시각, 끝 = 기준일 시각) — 지시서 ③
    'am': ('-1 18:00', '0 05:50'),    # Paper·풍향계·Bridge·Picker
    'pm': ('0 05:50', '0 18:20'),     # TOP100·Active ETF·저녁 점검
    'week': ('-7 08:32', '0 08:32'),  # 석코노미(토 08:32 week 묶음 → 08:35 제작, S2 1-1 ⑤ 2026-12-07)
}


def _at(day, spec):
    off, hm = spec.split()
    d = dt.date.fromisoformat(day) + dt.timedelta(days=int(off))
    h, m = map(int, hm.split(':'))
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=KST)


def build_digest(when='am', day=None):
    if when not in WINDOWS:
        raise ValueError('때는 am·pm·week')
    day = day or now().date().isoformat()
    lo, hi = (_at(day, s) for s in WINDOWS[when])
    key = f'{day}-{when}'
    # 메움 카드(backfill_for)는 쓴 시각이 아니라 메운 묶음에 넣는다(12/8 점선면-2: 12/7 메움 27장이 12/8 am으로 밀려 12/7 묶음이 0장으로 남음)
    cards = [c for c in get_cards(since=lo.isoformat(), until=hi.isoformat()) if c.get('backfill_for') in (None, '', key) or when == 'week']
    if when != 'week':
        have = {c['id'] for c in cards}
        cards += [c for c in get_cards(since=(lo - dt.timedelta(days=3)).isoformat()) if c.get('backfill_for') == key and c['id'] not in have]
    cards.sort(key=lambda c: (rank({'grade': c.get('grade'), 'kind': c.get('kind'),
                                     'metrics': {'tier': 'hankyung_paid' if c.get('src_key') == 'hankyung' else
                                                 ('neighbor_blog' if str(c.get('src_key')).startswith('blog:') else None)}}),
                              c['made_at']))
    by_cls = {k: [c['id'] for c in cards if c.get('cls') == k] for k in CLS}
    doc = {'when': when, 'date': day, 'from': lo.isoformat(), 'to': hi.isoformat(),
           'made_at': now().isoformat(timespec='seconds'), 'n': len(cards),
           'by_cls': {k: v for k, v in by_cls.items() if v}, 'cards': cards, 'links': links_stat(lo, hi),
           '_설명': '소화 카드 묶음(비공개). 앱은 이 카드만 읽고, 발행물에 쓴 카드 id를 digest.mark_used로 남긴다. 공개 화면엔 증권사·제목·핵심 한 줄·링크만.'}
    p = os.path.join(share_dir(), f'{day}-{when}.json')
    tmp = p + '.tmp'
    json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return doc


def links_stat(lo, hi):
    """링크 여는 블로그(이그전·농구천재 — feed_blogs.LINK_BLOGS) 글의 `links[]` 중 본문을 연 것/전체(창 안, 12/9 수신기 판정 1조).
    사람이 아침마다 보지 않게 build 줄·묶음 문서 `links` 칸에 자동으로 남긴다."""
    ok = tot = posts = 0
    try:
        evs = ledger.get_events(kinds='blog', since=(lo - dt.timedelta(days=1)).date().isoformat(), until=hi.date().isoformat())
    except Exception:  # noqa — 장부를 못 읽어도 묶음은 만든다
        return {'ok': 0, 'total': 0, 'posts': 0, 'error': 'ledger'}
    for e in evs:
        ls = e.get('links')
        if not isinstance(ls, list) or not ls or not (lo <= _ts(e['known_at']) < hi):
            continue
        posts += 1
        tot += len(ls)
        ok += sum(1 for x in ls if isinstance(x, dict) and x.get('ok'))
    return {'ok': ok, 'total': tot, 'posts': posts}


def get_digest(when='am', day=None, rebuild=False):
    day = day or now().date().isoformat()
    p = os.path.join(share_dir(), f'{day}-{when}.json')
    if not rebuild and os.path.exists(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except ValueError:
            pass
    return build_digest(when, day)


# ── 쓰임 ──
def mark_used(card_ids, app, where=''):
    """발행물에 실제로 쓴 카드만. 같은 (카드, 앱, 곳)은 한 번."""
    at = now()
    path = os.path.join(ledger.root(), 'used', f'{at:%Y-%m}.jsonl')
    seen = {(u['card'], u['app'], u.get('where')) for u in _jl(path)}
    rows = []
    for cid in card_ids or []:
        cid = cid if str(cid).startswith('card:') else card_id(cid)
        if (cid, app, where) in seen:
            continue
        seen.add((cid, app, where))
        rows.append({'card': cid, 'app': app, 'where': where, 'at': at.isoformat(timespec='seconds')})
    if rows:
        _append(path, rows)
    return len(rows)


def used_rows():
    return [u for f in sorted(glob.glob(os.path.join(ledger.root(), 'used', '*.jsonl'))) for u in _jl(f)]


def _week(d):
    y, w, _ = d.isocalendar()
    return f'{y}-W{w:02d}'


def load_usage():
    try:
        return json.load(open(USAGE, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def card_src_keys(c):
    """카드 하나가 기대는 소스 키들 — 새 판 카드는 src 목록의 src_key마다(사건 카드는 여러 소스를 묶음), 옛 카드는 src_key 하나."""
    keys = [x.get('src_key') for x in c.get('src') or [] if isinstance(x, dict) and x.get('src_key')]
    keys = list(dict.fromkeys(keys))
    return keys or [c.get('src_key') or '?']


def usage(weeks=OFF_WEEKS, write=True):
    """소스 키마다 주별 {made, used}. 4주 연속(카드가 있었는데) 쓰인 0 → off 후보.
    예외(이웃 블로그·한경 유료·A 장문 증권사)는 off하지 않고 notify에만."""
    cards = get_cards()
    used_ids = {u['card'] for u in used_rows()}
    apps = {}
    for u in used_rows():
        apps[u['app']] = apps.get(u['app'], 0) + 1
    tab = {}
    a_brokers = set()
    for c in cards:
        w = _week(_ts(c['made_at']).astimezone(KST).date())
        for k in card_src_keys(c):
            row = tab.setdefault(k, {}).setdefault(w, {'made': 0, 'used': 0})
            row['made'] += 1
            row['used'] += c['id'] in used_ids
            if c.get('kind') == 'report' and c.get('grade') == 'A':
                a_brokers.add(k)
    cur = _week(now().date())
    last = sorted({_week(now().date() - dt.timedelta(weeks=i)) for i in range(1, weeks + 1)})  # 다 지난 주만
    prev = load_usage()
    off, notify = set(prev.get('off') or []), []
    for k, ws in tab.items():
        if len(ws) < weeks or any(ws.get(w, {}).get('used', 0) for w in last) or not all(w in ws for w in last):
            continue
        if k.startswith(PROTECT[:2]) or k in a_brokers:
            notify.append(k)
        else:
            off.add(k)
    off -= set(prev.get('on') or [])  # 다시 켜기 한 줄: on 목록에 넣으면 off에서 빠짐
    n_cards = len(cards)
    doc = {'at': now().isoformat(timespec='seconds'), 'week': cur,
           'cards': n_cards, 'used_cards': len(used_ids & {c['id'] for c in cards}),
           'by_app': apps, 'sources': tab, 'off': sorted(off), 'notify': sorted(set(notify)),
           'on': prev.get('on') or [],
           '_설명': ('O-hq-정보원소화: 소스별 주간 만든 카드·쓰인 카드(개수만). 4주 연속 쓰인 0이면 off(수집·읽기 줄에서 뺌), '
                    '예외(이웃 블로그·한경 유료·A 장문 증권사)는 notify — 선생님께 먼저 알림. 다시 켜기는 on 목록에 소스 키 한 줄.')}
    if write:
        os.makedirs(os.path.dirname(USAGE), exist_ok=True)
        open(USAGE, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
    return doc


def is_off(key):
    return key in set(load_usage().get('off') or [])


# ── 시험 ──
def selftest():
    import tempfile
    tmp = tempfile.mkdtemp()
    os.environ['SEOKS_DATA_DIR'] = tmp
    os.environ.pop('RUNNER_ROOT', None)
    global USAGE
    USAGE = os.path.join(tmp, 'usage.json')
    t = now()
    evs = [
        {'id': 'report:x1', 'src': 'report', 'kind': 'report', 'known_at': (t - dt.timedelta(hours=3)).isoformat(), 'grade': 'A', 'title': '반도체 인뎁스', 'metrics': {'broker': '갑증권'}},
        {'id': 'blog:b:1', 'src': 'blog', 'kind': 'blog', 'known_at': (t - dt.timedelta(hours=2)).isoformat(), 'grade': 'C', 'title': '글', 'metrics': {'blog': 'b', 'tier': 'neighbor_blog', 'weight': 1.2}},
        {'id': 'news:n1', 'src': 'news', 'kind': 'news', 'known_at': (t - dt.timedelta(hours=1)).isoformat(), 'grade': 'C', 'title': '기사', 'metrics': {'outlet': '을일보'}},
    ]
    ledger.put_events(evs)
    q = queue()
    assert [e['id'] for e in q] == ['report:x1', 'blog:b:1', 'news:n1'], [e['id'] for e in q]
    ev = {e['id']: e for e in evs}
    n = put_cards([{'event_id': 'report:x1', 'cls': '산업', 'claim': 'HBM 공급 부족이 내년까지 이어진다', 'nums': ['a', 'b', 'c', 'd'], 'syms': ['MU']},
                   {'event_id': 'blog:b:1', 'cls': '매크로', 'claim': '금리 인하 기대가 앞서 갔다'}], ev)
    assert n == 2 and put_cards([{'event_id': 'report:x1', 'cls': '산업', 'claim': '중복'}], ev) == 0
    assert len(get_cards()[0]['nums']) == 3 and get_cards()[0]['src_key'] == 'report:갑증권'
    assert [e['id'] for e in queue()] == ['news:n1']
    for when in ('am', 'pm', 'week'):
        build_digest(when)
    tmr = (t + dt.timedelta(days=1)).date().isoformat()
    assert get_digest('week', tmr)['n'] == 2, get_digest('week', tmr)['n']
    assert mark_used(['card:report:x1'], 'bridge', 'x') == 1 and mark_used(['report:x1'], 'bridge', 'x') == 0
    u = usage()
    assert u['used_cards'] == 1 and u['by_app'] == {'bridge': 1}
    try:
        put_cards([{'event_id': 'news:n1', 'cls': '엉뚱', 'claim': 'x'}], ev)
        raise AssertionError('cls 검사 안 됨')
    except ValueError:
        pass
    # 다리(sync): 우편함 카드·쓰임 → 장부, 읽기 줄·묶음 → 저장소
    repo = os.path.join(tmp, 'ledger_repo')
    ib = os.path.join(repo, 'digest', 'inbox')
    os.makedirs(ib)
    json.dump([{'event_id': 'news:n1', 'cls': '매크로', 'claim': '고용 둔화가 숫자로 확인됐다'}], open(os.path.join(ib, 'c1.json'), 'w'))
    json.dump([{'event_id': 'news:n1', 'cls': '엉뚱', 'claim': 'x'}], open(os.path.join(ib, 'c2.json'), 'w'))
    open(os.path.join(ib, 'p.used.jsonl'), 'w').write(json.dumps({'card': 'card:blog:b:1', 'app': 'paper', 'where': 't'}) + '\n')
    r = sync(repo, asks="")
    assert r['cards_added'] == 1 and r['used_added'] == 1 and r['bad'] == ['c2.json'] and r['queue'] == 0, r
    assert os.path.exists(os.path.join(repo, 'digest', 'queue', 'latest.json'))
    assert r['digests_copied'] >= 3 and not glob.glob(os.path.join(ib, '*.json'))
    _selftest_brief(ev)
    # 리포트 거르기(12/8): 쪽수 아는 20쪽 이하 리포트는 큐에서 빠짐 · void 줄은 카드를 숨김
    ledger.put_events([{'id': 'report:s1', 'src': 'report', 'kind': 'report', 'known_at': now().isoformat(), 'grade': 'B', 'title': '코스피 주간', 'metrics': {'broker': '병', 'pages': 8}},
                       {'id': 'report:s2', 'src': 'report', 'kind': 'report', 'known_at': now().isoformat(), 'grade': 'A', 'title': '미국 전력시장', 'metrics': {'broker': '정', 'pages': 72}}])
    qi = [e['id'] for e in queue(limit=999)]
    assert 'report:s1' not in qi and 'report:s2' in qi, qi
    assert kr_title({'kind': 'report', 'title': '코스피 2027 전망'}) and not kr_title({'kind': 'report', 'title': '미국 전력시장 전망'})
    before = len(get_cards())
    assert put_cards([{'event_id': 'report:x1', 'void': True, 'why': '20쪽 이하'}]) == 1
    assert put_cards([{'event_id': 'report:x1', 'void': True}]) == 0 and len(get_cards()) == before - 1
    assert 'card:report:x1' not in {c['id'] for c in get_cards()}
    _selftest_point()
    # 12/14 H9 — 발행 없는 회차는 0장 편지 안 씀(today.py 판정 그대로)
    assert no_publish_slot('2026-12-12', 'pm') and no_publish_slot('2026-12-13', 'am') and no_publish_slot('2026-12-13', 'pm') and no_publish_slot('2026-12-14', 'am')
    assert not no_publish_slot('2026-12-12', 'am') and not no_publish_slot('2026-12-14', 'pm') and not no_publish_slot('2026-12-15', 'am')
    assert not no_publish_slot('2026-12-12', 'week')
    print('digest selftest 통과 —', tmp)


def _selftest_point():
    """뇌 로직 점 스키마(일감 4): lead 검증·root·taint·ts_pub."""
    base = {'event_id': 'news:p1', 'cls': '산업', 'claim': '현물값 하락이 1분기 뒤 계약값으로 이어진다', 'known_at': '2026-12-09T07:00+09:00',
            'src': [{'src_key': 'news:갑일보', 'url': 'https://www.gap.co.kr/a/1'}, {'src_key': 'news:갑일보:2'}, {'url': 'https://gap.co.kr/b/2'}]}
    ok = _norm_card(dict(base, lead={'from': 'dram:spot', 'to': 'dram:contract', 'sign': '양', 'lag': '1분기'}))
    assert ok['lead'] == {'from': 'dram:spot', 'to': 'dram:contract', 'sign': '+', 'lag': '1분기', 'lag_d': 91}, ok.get('lead')
    assert ok['root'] == ['news:갑일보'] and ok['taint'] == 0 and ok['ts_pub'] == base['known_at'] and ok['ver'] == PT_VER, ok['root']
    for bad, why in ((dict(base, lead={'from': 'a', 'to': 'b', 'sign': '+', 'lag': '6개월'}), '상한'),
                     (dict(base, lead={'from': 'a', 'to': 'a', 'sign': '+'}), '같음'),
                     (dict(base, lead={'from': 'a', 'to': 'b', 'sign': '?'}), 'sign'),
                     (dict(base, lead={'from': 'a', 'to': 'b', 'sign': '+', 'lag': '언젠가'}), 'lag'),
                     (dict(base, claim='메모리 값이 내렸다', lead={'from': 'a', 'to': 'b', 'sign': '-'}), '표지'),
                     (dict(base, lead={'to': 'b', 'sign': '+'}), '빠짐')):
        x = _norm_card(bad)
        assert 'lead' not in x and why in x['lead_drop'], (why, x.get('lead_drop'))
    q = _norm_card(dict(base, claim='메모리 값이 내렸다', lead={'from': 'a', 'to': 'b', 'sign': '-', 'lag': 30, 'quote': '재고가 줄면 두 달 뒤 값이 오른다'}))
    assert q['lead']['lag_d'] == 30 and q['lead']['sign'] == '-'          # 근거 문장(quote)에 앞뒤 표지 — 받음
    assert _norm_card(dict(base, lead='NVDA'))['lead'] == 'NVDA'          # 글자 lead(주인공 티커)는 그대로
    rp = _norm_card(dict(base, orig='https://www.reuters.com/x'))
    assert rp['root'] == ['reuters.com']                                  # 옮긴 글 — 원 출처 한 뿌리
    assert _norm_card(dict(base, src=[{'src_key': 'brief:2026-12-08'}]))['taint'] == 1
    assert _norm_card(dict(base, src=[{'url': 'https://seoks.app/brief/'}]))['taint'] == 1
    assert _norm_card(dict(base, src=[{'src_key': 'x:gemini'}]))['taint'] == 1
    assert _norm_card(dict(base, src=[{'src_key': 'news:paper-times'}]))['taint'] == 0
    assert lag_to_days('6주') == 42 and lag_to_days('2개월') == 61 and lag_to_days(None) is None
    # 12/9 판정 1번(brain4 두 동료 검수 남은 다섯)
    one = _norm_card(dict(base, src=[{'src_key': 'news:갑일보', 'url': 'https://www.gap.co.kr/a/1'}, {'url': 'https://gap.co.kr/b/2'}]))
    assert one['root'] == ['news:갑일보'], one['root']                                     # ① 같은 발행처 두 뿌리 → 하나
    for neg in ('현물값 하락이 계약값에 선행하지 않는다', '재고는 가격에 앞서지 않는다', '수주가 매출로 이어지지 않는다', 'spot does not lead contract'):
        x = _norm_card(dict(base, claim=neg, lead={'from': 'a', 'to': 'b', 'sign': '+'}))
        assert 'lead' not in x and '부정문' in x['lead_drop'], (neg, x.get('lead_drop'))   # ② 부정문은 lead 아님
    assert _norm_card(dict(base, claim='현물값 하락이 계약값에 선행한다', lead={'from': 'a', 'to': 'b', 'sign': '+'}))['lead']['from'] == 'a'
    pf = _norm_card(dict(base, src=[{'url': 'https://t.me/lupin/123'}, {'url': 'https://t.me/s/somong/9'}, {'url': 'https://www.youtube.com/@abc/videos'},
                                    {'url': 'https://x.com/someone/status/1'}, {'url': 'https://blog.naver.com/kim/2233'}]))
    assert pf['root'] == ['t.me/lupin', 't.me/somong', 'youtube.com/@abc', 'x.com/someone', 'blog.naver.com/kim'], pf['root']   # ③ 플랫폼은 채널 단위
    for nm, t in (('telegram:카리스석스의 주식 이야기 Chat', 0), ('news:석스님 인터뷰', 0), ('telegram:석스 브리프', 1), ('blog:seoks', 1), ('blog:seoksan', 0), ('석스-리서치·Yardeni QuickTakes', 0)):
        assert _norm_card(dict(base, src=[{'src_key': nm}]))['taint'] == t, nm                # ④ 이름 오탐은 낱말 경계로
    tu = _norm_card(dict(base, known_at=None, ts_pub=''))
    assert tu['ts_pub'] is None and tu['ts_unknown'] is True                                 # ⑤ ts_pub 빈 값 — 막지 않고 '시각 모름'


def _selftest_brief(ev):
    """새 판 칸(S2 1-1) — 옛 카드는 그대로, 새 카드는 고쳐서 받고 상한을 지킨다."""
    old = get_cards(ids=['card:report:x1'])[0]
    assert old['type'] == 'report' and old['axis'] == [] and old['conf'] is None and old['src'] == [] and old['report'] is None
    assert '_typed' not in old
    n = put_cards([{'event_id': 'cl:t:hbm', 'type': 'event', 'claim': 'HBM 가격이 또 올랐다', 'conf': 130, 'score': '72',
                    'axis': ['semi', 'bio'], 'thr': ['memory-cycle', 'new:hbm4', 'new:x', 'new:y', 'zzz'], 'stance': '긍정', 'fact': '소문',
                    'src': [{'name': '갑', 'src_key': 'report:갑증권', 'grade': 'A'}, {'name': '을', 'src_key': 'news:을일보'}],
                    'members': ['news:n1'], 'nums': [{'label': 'HBM', 'value': '23.5', 'unit': '%', 'asof': '2026-12-07'}]}])
    assert n == 1, n
    c = get_cards(ids=['card:cl:t:hbm'])[0]
    assert c['cls'] == '기타' and c['conf'] == 100 and c['score'] == 72 and c['axis'] == ['semi'] and c['stance'] == 'bull'
    assert c['thr'] == ['memory-cycle', 'new:hbm4', 'new:x'], c['thr']  # 새 실 하루 2개
    assert c['nums'][0]['v'] == '23.5' and c['nums'][0]['u'] == '%' and any('모르는 실' in w for w in c['_warn'])
    assert card_src_keys(c) == ['report:갑증권', 'news:을일보']
    # 새 실은 같은 날 다음 카드에서도 2개를 넘지 않는다
    put_cards([{'event_id': 'cl:t:2', 'type': 'event', 'claim': 'x', 'thr': ['new:z', 'new:hbm4'], 'fact': '풍문'}])
    assert get_cards(ids=['card:cl:t:2'])[0]['thr'] == ['new:hbm4']
    assert c['fact'] == '소문' and get_cards(ids=['card:cl:t:2'])[0]['fact'] is None
    # report 칸 통과·view 이름 바꾸기, 리포트 A 하루 5편
    reps = [{'event_id': f'report:a{i}', 'type': 'report', 'grade': 'A', 'cls': '산업', 'claim': f'논지 {i}',
             'report': {'broker': '병증권', 'title': 't', 'view': '상향', 'read': 'full'}} for i in range(7)]
    assert put_cards(reps) == 5 and len(LAST_SKIPPED) == 2
    assert get_cards(ids=['card:report:a0'])[0]['report']['view'] == 'up'
    # 메움 카드(backfill)는 상한에 걸리지도, 셈에 들지도 않는다
    bf = [{'event_id': f'report:bf{i}', 'type': 'report', 'grade': 'A', 'cls': '산업', 'claim': f'메움 {i}', 'backfill': True,
           'report': {'broker': '정증권', 'title': 't'}} for i in range(3)]
    bf.append({'event_id': 'report:bf9', 'type': 'report', 'grade': 'A', 'cls': '산업', 'claim': '메움 옛 표시',
               'by': 'claude(자료 채우기 일꾼 E)', 'report': {'broker': '정증권', 'title': 't'}})
    assert put_cards(bf) == 4 and not LAST_SKIPPED, LAST_SKIPPED
    fr = [{'event_id': f'fr:{i}', 'type': 'fringe', 'claim': f'변방 {i}'} for i in range(6)]
    assert put_cards(fr) == 5
    try:
        put_cards([{'event_id': 'x:1', 'type': 'story', 'claim': 'x'}])
        raise AssertionError('type 검사 안 됨')
    except ValueError:
        pass
    u = usage(write=False)
    assert 'news:을일보' in u['sources'] and 'report:갑증권' in u['sources']
    lo, hi = (_at('2026-12-12', x) for x in WINDOWS['week'])
    assert hi.hour == 8 and hi.minute == 32


# ── 서버 장부 ↔ 비공개 저장소 다리(ⓐ, 2026-12-02 A 실행기) ──
# 서버 장부(<RUNNER_ROOT>/data)는 클라우드 Claude 세션이 직접 못 닿는다. 그래서 서버 작업 digest-sync가
# 비공개 seoks-ledger의 digest/ 폴더를 우편함으로 쓴다:
#   digest/inbox/*.json        ← Claude 카드 쓰기 세션이 올린 카드 목록([{event_id, cls, claim, …}])
#   digest/inbox/*.used.jsonl  ← 클라우드 앱(Paper 등)이 남긴 쓰임 한 줄씩 {card, app, where}
#   → 서버가 put_cards·mark_used로 장부에 넣고 inbox/done/<날짜>/로 옮김(오류 난 파일은 inbox/bad/ + .err)
#   digest/queue/latest.json   → 아직 카드가 없는 글(읽기 줄, 등급 순 — 카드 쓰기 세션이 읽음)
#   digest/out/<날짜>-<때>.json → 최근 묶음 사본(클라우드 앱이 읽음, 14일 지난 것은 지움)
def sync(repo, limit=DAILY_CAP, hours=48, keep_days=14, asks=os.path.join(_HUB, 'core', 'brief', 'asks')):
    base = os.path.join(repo, 'digest')
    inbox, out, qdir = (os.path.join(base, x) for x in ('inbox', 'out', 'queue'))
    for p in (inbox, out, qdir):
        os.makedirs(p, exist_ok=True)
    day = now().date().isoformat()
    done = os.path.join(inbox, 'done', day)
    bad = os.path.join(inbox, 'bad')
    evs = {e['id']: e for e in ledger.get_events(since=(now() - dt.timedelta(days=14)).date().isoformat())}
    added = used = 0
    errs = []
    refill = set()   # 메움 카드가 들어온 묶음 — 다시 만든다
    for f in sorted(glob.glob(os.path.join(inbox, '*'))):
        if os.path.isdir(f) or f.endswith('.err') or os.path.basename(f).startswith('.'):
            continue
        name = os.path.basename(f)
        try:
            if name.endswith('.used.jsonl'):
                rows = _jl(f)
                by = {}
                for u in rows:
                    by.setdefault((u.get('app') or '?', u.get('where') or ''), []).append(u['card'])
                for (app, where), ids in by.items():
                    used += mark_used(ids, app, where)
            elif name.endswith('.json'):
                cards = json.load(open(f, encoding='utf-8'))
                if isinstance(cards, dict):
                    cards = cards.get('cards') or []
                added += put_cards(cards, evs)
                refill |= {c.get('backfill_for') for c in cards if isinstance(c, dict) and c.get('backfill_for')}
            else:
                continue
            os.makedirs(done, exist_ok=True)
            os.replace(f, os.path.join(done, name))
        except Exception as ex:  # 한 파일이 틀려도 나머지는 넣는다
            os.makedirs(bad, exist_ok=True)
            os.replace(f, os.path.join(bad, name))
            open(os.path.join(bad, name + '.err'), 'w', encoding='utf-8').write(f'{type(ex).__name__}: {ex}\n')
            errs.append(name)
    # 석스님 지정 꼭지 카드(허브 core/brief/asks/<판>.json — B는 이 장부에 못 써서 허브를 거침, 12/10). 같은 event_id는 put_cards가 거름
    for f in sorted(glob.glob(os.path.join(asks, '20*.json'))) if asks else []:
        if os.path.basename(f)[:10] < (now() - dt.timedelta(days=3)).date().isoformat():
            continue
        try:
            added += put_cards([dict(c) for c in json.load(open(f, encoding='utf-8')).get('cards') or []], evs)
        except Exception as ex:
            errs.append(f'asks/{os.path.basename(f)}: {type(ex).__name__}: {str(ex)[:120]}')
    rows = queue(limit, hours)
    q = {'made_at': now().isoformat(timespec='seconds'), 'made_today': made_today(), 'cap': DAILY_CAP, 'n': len(rows),
         'items': [{'event_id': e['id'], 'kind': e['kind'], 'src_key': src_key(e), 'grade': e.get('grade'),
                    'title': e.get('title'), 'link': e.get('link'), 'path': (e.get('metrics') or {}).get('path'),
                    'summary': e.get('summary'), 'known_at': e['known_at'], 'date': e.get('date'),
                    'pages': report_pages(e), 'kr_title': kr_title(e) or None} for e in rows]}
    json.dump(q, open(os.path.join(qdir, 'latest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k in sorted(refill):
        try:
            build_digest(k[11:], k[:10])
        except (ValueError, IndexError):
            pass
    src = share_dir()
    cut = (now() - dt.timedelta(days=keep_days)).date().isoformat()
    copied = 0
    for f in glob.glob(os.path.join(src, '*.json')):
        name = os.path.basename(f)
        if name[:10] >= cut:
            dst = os.path.join(out, name)
            if not os.path.exists(dst) or open(f, 'rb').read() != open(dst, 'rb').read():
                open(dst, 'wb').write(open(f, 'rb').read())
                copied += 1
    for f in glob.glob(os.path.join(out, '*.json')):
        if os.path.basename(f)[:10] < cut:
            os.remove(f)
    return {'cards_added': added, 'used_added': used, 'bad': errs, 'queue': len(rows), 'digests_copied': copied}


def no_publish_slot(day, when):
    """그 묶음이 발행 없는 회차인가(토 pm·일 am/pm·월 am·휴장 다음 날) — 판정은 core/brief/tools/today.py 그대로(규칙 두 벌 없음, 12/14 H9).
    am·pm만 본다(week는 따로). 판정을 못 불러오면 False(경보는 그대로 냄)."""
    if when not in ('am', 'pm'):
        return False
    try:
        sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', 'brief', 'tools')))
        import today
        return today.digest_slot(_at(day, WINDOWS[when][1])) == 'none'
    except Exception:  # noqa: BLE001
        return False


def zero_letter(d):
    """묶음 카드 0장 → 허브 core/signal/hq/inbox 편지(급함 즉시). 같은 묶음은 한 번만(12/8 점선면-2 — 12/3 pm~12/7 0장이 나흘 아무도 몰랐음)."""
    hub = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    box = os.path.join(hub, 'core', 'signal', 'hq', 'inbox')
    key = f'{d["date"]}-{d["when"]}'
    if glob.glob(os.path.join(box, f'*-digest-0장-{key}.md')) or glob.glob(os.path.join(box, 'done', f'*-digest-0장-{key}.md')):
        return None
    os.makedirs(box, exist_ok=True)
    p = os.path.join(box, now().strftime('%Y%m%d-%H%M') + f'-digest-0장-{key}.md')
    open(p, 'w', encoding='utf-8').write(
        f'# 소화 묶음 0장 — {key}\n\n- 보낸 곳: 서버(digest-build)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n'
        f'- 할 일: 카드 쓰기 회차(소화 am·pm)가 돌았는지·seoks-ledger digest/inbox에 푸시됐는지(inbox/bad 포함) 확인 → 빠졌으면 메움 카드(backfill_for: "{key}")로. 메움 카드가 들어오면 digest-sync가 이 묶음을 다시 만든다.\n\n'
        f'- 창: {d["from"]} ~ {d["to"]}\n'
        f'- links ok/전체: {(d.get("links") or {}).get("ok", 0)}/{(d.get("links") or {}).get("total", 0)}\n')
    return p


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('queue'); q.add_argument('--limit', type=int, default=DAILY_CAP); q.add_argument('--hours', type=int, default=48); q.add_argument('--out')
    p = sub.add_parser('put'); p.add_argument('file')
    b = sub.add_parser('build'); b.add_argument('when', choices=list(WINDOWS) + ['auto']); b.add_argument('--date')
    u = sub.add_parser('usage'); u.add_argument('--weeks', type=int, default=OFF_WEEKS)
    y = sub.add_parser('sync'); y.add_argument('repo'); y.add_argument('--hours', type=int, default=48)
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'queue':
        rows = queue(a.limit, a.hours)
        out = [{'event_id': e['id'], 'kind': e['kind'], 'src_key': src_key(e), 'grade': e.get('grade'), 'title': e.get('title'),
                'link': e.get('link'), 'path': (e.get('metrics') or {}).get('path'), 'summary': e.get('summary'), 'known_at': e['known_at']}
               for e in rows]
        s = json.dumps(out, ensure_ascii=False, indent=1)
        (open(a.out, 'w', encoding='utf-8').write(s) if a.out else print(s))
        print(f'읽기 줄 {len(out)}건(오늘 만든 카드 {made_today()} / 상한 {DAILY_CAP})', file=sys.stderr)
    elif a.cmd == 'put':
        cards = json.load(open(a.file, encoding='utf-8'))
        evs = {e['id']: e for e in ledger.get_events(since=(now() - dt.timedelta(days=14)).date().isoformat())}
        print('카드 더함', put_cards(cards, evs))
    elif a.cmd == 'build':
        when = a.when
        if when == 'auto':  # 서버 작업용: 토 06~09시 week(새 판 08:32), 낮 12시 전 am, 뒤 pm
            n = now()
            when = 'week' if n.weekday() == 5 and 6 <= n.hour <= 9 else ('am' if n.hour < 12 else 'pm')
        d = build_digest(when, a.date)
        lk = d.get('links') or {}
        print(f'묶음 {when} {d["date"]}: 카드 {d["n"]}', json.dumps({k: len(v) for k, v in d['by_cls'].items()}, ensure_ascii=False),
              f'· links ok/전체 {lk.get("ok", 0)}/{lk.get("total", 0)}(글 {lk.get("posts", 0)})')
        # pm 0장은 편지를 쓰지 않는다(12/22): 저녁 소화(18:50)가 묶음(18:20)보다 뒤라 늘 빌 수 있음 — 저녁 회차가 빠지면 다음 am 0장 편지와 watchdog(24시간 0장)이 잡음
        if not d['n'] and not a.date and when != 'pm':
            off = no_publish_slot(d['date'], when)
            print(f'편지 없음 — 발행 없는 회차({d["date"]} {when}, today.py --slot digest = none)' if off else ('편지', zero_letter(d)))
    elif a.cmd == 'sync':
        r = sync(a.repo, hours=a.hours)
        print('digest-sync', json.dumps(r, ensure_ascii=False))
    elif a.cmd == 'usage':
        d = usage(a.weeks)
        print(f'카드 {d["cards"]} · 쓰인 {d["used_cards"]} · 앱별 {d["by_app"]} · off {d["off"]} · 알림 {d["notify"]}')
    else:
        selftest()


if __name__ == '__main__':
    main()
