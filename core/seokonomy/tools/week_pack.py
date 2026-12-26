#!/usr/bin/env python3
"""석코노미 v3 '재료 묶음'(week_pack) — 금요일 밤 코드가 한 파일로 모으는 그 주 재료 (토큰 0, 표준 라이브러리만).

근거: core/council/2026-12-13-seokonomy-v3/final.md 4절(자료마다 맡을 탭)·10절(만드는 길 — 금 23:00 재료 묶음, 담는 것 여덟 가지).
집필 자리(편집장·깊이석)는 이 묶음과 규칙(core/seokonomy/SPEC.md)만 읽고 시작한다. 원천을 새로 부르지 않는다 — 허브에 이미 있는 파일만 읽는다.

쓰는 법(서버 금 23:00 seokonomy-pack 제안 — core/seokonomy/tools/JOBS-v3.md):
  python3 core/seokonomy/tools/week_pack.py [--date 토] [--ledger /경로/seoks-ledger] [--out 파일] [--quiet]
  → core/seokonomy/week/<토>-pack.json (공개 허브 — 숫자·회사 이름·우리 말 요지·제목만, 원문·보유·비중 없음)
  --ledger 가 있으면 비공개 몫(글로벌 리서치 목록 꼬리표·안 실린 소화 카드·어닝콜 풀이 집계)을 <ledger>/seokonomy/pack/<토>.json 에 따로 쓰고,
  공개 묶음에는 그 파일 이름과 개수만 적는다. 없어도 나머지는 모두 돈다.

칸(입력이 없으면 그 칸은 {"missing": 까닭} — 손상된 날도 정상처럼 보이지 않게)
  brief        그 주 일간지 판(일~토)의 핫이슈 — 같은 회사(lead)·같은 주제(thr)끼리 묶어 fact·meaning·wrong_if·숫자 토큰(값을 풀어 둠)
  lens         Lens 그 주 바뀐 줄(changes, 날짜별) · 마지막 판의 논리(theses)·맞선 논리(conflicts) 근거 카드(그 주 카드에 in_week) · 그 주 '오늘의 리포트'
  reports      리포트 목록(core/reports/daily) — 조회 상위 · 업종별(제목 낱말 사전) · 같은 업종 의견 갈림 짝(제목 낱말 기준)
  earnings     어닝콜 새 카드(radar/handoff.json·briefs.json — 발표일이 그 주인 것) + 지난 14일 카드 한 줄씩(발표일 따로 — 이번 주 사건으로 쓰지 말 것)
  tables       숫자 표(core/seokonomy/week/<토>-tables.json) 요약 · week_pool(<토>-pool.json) · next_scan(next/<토>.json)
  due          지난 호들의 '앞으로 볼 것'(watch 블록)·keep.checks 가운데 만기가 된 것(채점 대상) + 다음 7일 안에 만기 될 것
  questions    지난 호 keep.q·q_also·fix(다시 쓸 질문)
  global       글로벌 리서치 주간정리 — 드라이브 문서 이름·찾는 법만(내용 없음, 재배포 금지)
  research     하루 1장 글로벌 리서치(research.seoks.app, 비공개) — 그 주 장 찾는 곳만(내용 없음). 제목·날짜·주소는 --ledger 비공개 몫 research_week
               (12/14 수신기 판정 4 — 석코노미 재료 목록에만 먼저, 주 1회 참고 재료이지 판단 글 아님. 브리프 등 다른 판 재료는 아직 아님)
  brain        뇌 로직의 '지금 알려도 의미 있는 놓침'(core/seokonomy/indepth_candidates/<토>.json, 있으면)
               + memory: 장기기억 공용 창구(core/thesis/brain_read.py pack — 브리프·글로벌 리서치와 같은 읽기, 12/23)
  bundles      묶일 후보 — 서로 다른 날·다른 산업의 사실 셋 이상이 같은 낱말 무리(주제 사전 TOPICS)로 묶이는 무리, 점수 순 최대 8
"""
import datetime as dt
import glob
import html as _html
import json
import os
import re
import sys
from collections import Counter, OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
TOKEN_RE = re.compile(r'\{\{\s*([A-Za-z0-9_:.\-]+)\s*\}\}')
SENT_RE = re.compile(r'(?<=[.!?])\s+|\n+')

# ───────── 주제 사전(낱말 무리) — 묶일 후보를 찾는 눈. 새 무리는 한 줄 더한다(누구나) ─────────
TOPICS = OrderedDict([
    ('값', r'값을 올|값이 오르|값이 올|값을 내|값이 내|가격|단가|계약가|계약값|현물값|사용료|요금|판매가|인상률|값 인상|값을 정'),
    ('원가', r'원가|비용|부품값|메모리 비용|투입|원재료|전가'),
    ('이익률', r'이익률|마진|매출총이익|영업이익률'),
    ('계약', r'계약|수주|수주잔고|선급|예약|장기 ?공급|주문'),
    ('재고', r'재고'),
    ('차입', r'차입|대출|빌린 돈|빌려|빚|채권|회사채|신용|스프레드|보증|조달|CDS|등급'),
    ('전력', r'전력|전기|발전|송전|GW|가스|원전|전력망'),
    ('설비투자', r'설비투자|자본지출|CapEx|capex|투자 계획|데이터센터 (?:공사|건설|투자)'),
    ('공급 부족', r'공급 부족|병목|빠듯|모자라|증설|생산능력|공급이 묶|공급난|부족'),
    ('자체 칩', r'자체 칩|맞춤 칩|맞춤형 칩|ASIC|TPU|MTIA|직접 만드'),
    ('수요', r'수요|출하|판매량|주문이 늘|덜 사|소비'),
    ('금리', r'금리|연준|기준금리|인상 확률|점도표|국채'),
])
TOPIC_RX = {k: re.compile(v) for k, v in TOPICS.items()}
AXIS_KO = {'semi': '반도체', 'ai': 'AI', 'cyber': '보안'}
THR_KO = {'rates-liquidity': '금리·유동성', 'win-geo': '지정학', 'win-policy': '정책', 'win-energy': '에너지', 'sector-rotation': '업종 순환',
          'export-control': '수출 통제', 'us-23h-trading': '시장 제도', 'ai-capex': 'AI', 'memory-cycle': '반도체', 'security-platform': '보안',
          'power-grid': '전력', 'ai-monetization': 'AI'}
KR_LEAD = {'005930.KS': '반도체', '000660.KS': '반도체', 'TSM': '반도체'}
NODE_KO = {'chip': '반도체', 'network': '네트워크 장비', 'storage': '저장장치', 'server': '서버', 'retail': '소매',
           'bank': '은행', 'apps': '소프트웨어', 'data': '데이터 소프트웨어', 'machine': '기계', 'parts': '부품', 'leisure': '여가'}
# 리포트 제목 → 업종(낱말 사전, 앞에서부터 처음 맞는 것)
REPORT_SECTORS = [
    ('반도체', r'반도체|메모리|HBM|D램|DRAM|낸드|NAND|파운드리|후공정'), ('2차전지', r'2차전지|이차전지|배터리|양극재|리튬'),
    ('자동차', r'자동차|완성차|타이어|모빌리티'), ('조선', r'조선|LNG선'), ('방산', r'방산|방위'), ('로봇', r'로봇|휴머노이드'),
    ('인터넷·게임', r'인터넷|게임|플랫폼'), ('바이오·제약', r'바이오|제약|헬스케어|의료'), ('화학·정유', r'화학|정유|석유화학'),
    ('철강·소재', r'철강|비철|소재'), ('건설', r'건설|부동산|리츠'), ('금융', r'은행|증권|보험|금융|지주'),
    ('소비·유통', r'유통|소비|화장품|음식료|면세|의류'), ('전력·유틸리티', r'전력|원전|유틸리티|전기|발전|변압기|전선'),
    ('통신', r'통신'), ('미디어·엔터', r'미디어|엔터|콘텐츠'), ('운송', r'항공|해운|운송|물류'),
    ('IT·소프트웨어', r'소프트웨어|IT서비스|SW|AI|클라우드|보안'), ('채권·금리', r'채권|금리|크레딧|국채'),
    ('거시·전략', r'전략|경제|매크로|환율|달러|모닝|데일리|코멘트'),
]
POS = re.compile(r'상향|기대|회복|성장|최선호|서프라이즈|호실적|반등|개선|확대|자신감|부각|좋|강세|매수')
NEG = re.compile(r'하향|둔화|부진|우려|쉬어|조정|리스크|위험|낮춘|약세|부담|실망|감익|역성장|중립')


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def P(*a):
    return os.path.join(ROOT, *a)


def arg(A, k, d=None):
    return A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d


def saturday_of(d):
    """토요일 판 키. 일요일이면 어제(토), 나머지는 그 주 토요일."""
    if d.weekday() == 6:
        return d - dt.timedelta(days=1)
    return d + dt.timedelta(days=(5 - d.weekday()) % 7)


def week_days(sat):
    return [(sat - dt.timedelta(days=k)).isoformat() for k in range(6, -1, -1)]   # 일~토


def resolve(text, nums):
    def rep(m):
        n = (nums or {}).get(m.group(1)) or {}
        return str(n.get('d') if n.get('d') not in (None, '') else n.get('v', m.group(0)))
    return TOKEN_RE.sub(rep, text or '')


def tok_list(text, nums):
    """그 판 숫자 토큰 → '이름 = 값 (기준일 · 출처 · 풀 계열)' 한 줄씩(같은 것 한 번). 판의 키(n5)는 판마다 달라 원고에 그대로 못 쓴다 —
    원고 nums에는 같은 풀 계열(tok)이나 같은 출처로 새 키를 만든다."""
    out, seen = [], set()
    for k in TOKEN_RE.findall(text or ''):
        if k in seen:
            continue
        seen.add(k)
        n = (nums or {}).get(k) or {}
        t = str(n.get('tok') or '')
        line = f"{n.get('label') or k} = {n.get('d') if n.get('d') not in (None, '') else n.get('v')} ({n.get('asof') or '?'} · {n.get('src') or '?'}"
        out.append(line + (f' · {t}' if t and not t.startswith('card:') else '') + ')')
    return out


def head_paras(text, n=2, cap=700):
    ps = [x.strip() for x in re.split(r'\n\s*\n', text or '') if x.strip()]
    s = '\n\n'.join(ps[:n])
    return s if len(s) <= cap else s[:cap].rsplit(' ', 1)[0] + ' (뒤 줄임 — 판 원문 core/brief/editions)'


def sentences(text):
    return [s.strip() for s in SENT_RE.split(text or '') if s and len(s.strip()) >= 8]


def as_text(v):
    if isinstance(v, list):
        return '\n'.join(as_text(x) for x in v)
    if isinstance(v, dict):
        return '\n'.join(as_text(x) for x in v.values())
    return str(v or '')


# ───────── 회사 → 산업 ─────────
_PROF = None


def profile():
    global _PROF
    if _PROF is None:
        _PROF = {}
        d = jload(P('core', 'data', 'companies', 'us_profile.json'), {}) or {}
        cols = d.get('cols') or []
        for r in d.get('rows') or []:
            x = dict(zip(cols, r))
            if x.get('t'):
                _PROF[x['t']] = {'ko': x.get('name_ko') or x.get('name'), 'ind': x.get('industry_ko') or x.get('industry') or ''}
    return _PROF


def industry_of_hot(h):
    if h.get('sector'):
        return str(h['sector'])
    lead = h.get('lead')
    if lead in KR_LEAD:
        return KR_LEAD[lead]
    if lead:
        ind = (profile().get(lead) or {}).get('ind')
        if ind and ind not in ('주식 ETF',):
            return ind
    ax = h.get('axis') or []
    if ax:
        return AXIS_KO.get(ax[0], ax[0])
    thr = str(h.get('thr') or '').replace('new:', '')
    return THR_KO.get(thr, thr if re.search('[가-힣]', thr) else '기타')


# ───────── ① 일간지 핫이슈 ─────────
def brief_part(sat):
    days = week_days(sat)
    eds = [(d, jload(P('core', 'brief', 'editions', f'{d}.json'))) for d in days]
    eds = [(d, e) for d, e in eds if isinstance(e, dict)]
    if not eds:
        return {'missing': '그 주 일간지 판 없음(core/brief/editions)'}, []
    groups = OrderedDict()
    facts = []   # 묶일 후보 재료 — {date, ind, src, text, ref}
    for d, e in eds:
        nums = e.get('nums') or {}
        for h in ((e.get('front') or {}).get('hot') or []):
            if not isinstance(h, dict):
                continue
            key = h.get('lead') or h.get('thr') or h.get('title', '')[:20]
            ind = industry_of_hot(h)
            g = groups.setdefault(key, {'key': key, 'name': (profile().get(h.get('lead')) or {}).get('ko') if h.get('lead') else None,
                                        'thr': h.get('thr'), 'industry': ind, 'days': [], 'items': []})
            fact_raw = as_text(h.get('fact'))
            item = {'date': d, 'rank': h.get('rank'), 'title': h.get('title'),
                    'fact': [resolve(x, nums) for x in (h.get('fact') or [])] if isinstance(h.get('fact'), list) else resolve(fact_raw, nums),
                    'meaning': head_paras(resolve(as_text(h.get('meaning')), nums), 1, 450),
                    'wrong_if': resolve(as_text(h.get('wrong_if')), nums),
                    'nums': tok_list(fact_raw + '\n' + as_text(h.get('wrong_if')), nums)}
            g['items'].append(item)
            if d not in g['days']:
                g['days'].append(d)
            for s in sentences(resolve(fact_raw, nums)):
                facts.append({'date': d, 'ind': ind, 'src': 'brief', 'text': s, 'ref': f'일간지 {d} {h.get("rank")}위 — {h.get("title", "")[:40]}'})
    gl = sorted(groups.values(), key=lambda g: (-len(g['days']), -len(g['items']), g['days'][0]))
    return {'editions': [d for d, _ in eds], 'groups': gl, 'n_items': sum(len(g['items']) for g in gl)}, facts


# ───────── ② Lens ─────────
def _ev(e, days):
    """근거 카드 한 줄: '무엇 값단위 [기간·실제/추정] — 출처 날짜' (+ 그 주 카드면 ★)."""
    if not isinstance(e, dict):
        return None
    d = str(e.get('date') or '')[:10]
    src = str(e.get('src') or '').split(' · ')[0]
    kind = {'actual': '실제', 'estimate': '추정'}.get(e.get('kind'), e.get('kind') or '')
    per = '·'.join(x for x in (str(e.get('period') or ''), kind) if x)
    return ('★ ' if d in days else '') + f"{e.get('what')} {e.get('value')}{e.get('unit') or ''}" + (f' [{per}]' if per else '') + f' — {src} {d}'


def lens_part(sat):
    days = set(week_days(sat))
    files = [(d, jload(P('core', 'brief', 'lens', f'{d}.json'))) for d in sorted(days)]
    files = [(d, x) for d, x in files if isinstance(x, dict)]
    if not files:
        return {'missing': '그 주 Lens 판 없음(core/brief/lens/<날짜>.json)'}
    changes, seen = [], set()
    for d, x in files:
        for c in x.get('changes') or []:
            ln = (c or {}).get('line')
            if ln and ln not in seen:
                seen.add(ln)
                changes.append({'date': d, 'ref': c.get('ref'), 'line': ln})
    last_d, last = files[-1]
    for d, x in reversed(files):   # 바뀐 것 없이 넘겨 온 판(carried_from)보다 실제 판을
        if x.get('theses') and not x.get('carried_from'):
            last_d, last = d, x
            break
    theses = []
    for t in last.get('theses') or []:
        steps = []
        for st in t.get('chain') or []:
            ev = [y for y in (_ev(e, days) for e in st.get('ev') or []) if y]
            steps.append({'step': st.get('step'), 'ev': ev})
        theses.append({'id': t.get('id'), 'name': t.get('name'), 'claim': t.get('claim'), 'chain': steps,
                       'ev_in_week': sum(1 for s in steps for e in s['ev'] if e.startswith('★'))})
    conflicts = []
    for c in last.get('conflicts') or []:
        side = {}
        for k in ('a', 'b'):
            s = c.get(k) or {}
            side[k] = {'claim': s.get('claim'), 'ev': [y for y in (_ev(e, days) for e in s.get('ev') or []) if y]}
        conflicts.append({'id': c.get('id'), 'phenomenon': c.get('phenomenon'), **side, 'decides': c.get('decides'), 'lean': c.get('lean')})
    reads = []
    for d in sorted(days):
        b = (jload(P('core', 'brief', 'lens', 'day', f'{d}.json'), {}) or {}).get('bundle') or {}
        for it in b.get('items') or []:
            if isinstance(it, dict) and it.get('title'):
                reads.append({'date': it.get('date') or d, 'broker': it.get('broker'), 'title': it.get('title'),
                              'thesis': (it.get('thesis') or '')[:400], 'url': it.get('url')})
    uniq, out = set(), []
    for r in reads:
        if r['title'] not in uniq:
            uniq.add(r['title'])
            out.append(r)
    return {'files': [d for d, _ in files], 'theses_from': last_d, 'ev_mark': '★ = 근거 카드 날짜가 그 주 안', 'changes': changes, 'theses': theses,
            'conflicts': conflicts, 'today_reports': out[:30], 'headline': last.get('headline')}


# ───────── ③ 리포트 목록 ─────────
def sector_of_title(r):
    t = f"{r.get('title') or ''} {r.get('item') or ''}"
    for name, rx in REPORT_SECTORS:
        if re.search(rx, t):
            return name
    return '기타'


def tone_of(title):
    p, n = bool(POS.search(title or '')), bool(NEG.search(title or ''))
    return 'pos' if p and not n else 'neg' if n and not p else 'mixed' if p and n else ''


def reports_part(sat):
    rows = {}
    files = []
    for d in week_days(sat):
        x = jload(P('core', 'reports', 'daily', f'{d}.json'))
        if not isinstance(x, dict):
            continue
        files.append(d)
        for r in x.get('all') or []:
            if not isinstance(r, dict) or not r.get('title'):
                continue
            k = r.get('nid') or r.get('url') or r['title']
            prev = rows.get(k)
            if not prev or (r.get('views') or 0) > (prev.get('views') or 0):
                rows[k] = dict(r, date=d)
    if not rows:
        return {'missing': '그 주 리포트 목록 없음(core/reports/daily)'}
    allr = list(rows.values())
    slim = lambda r: {k: r.get(k) for k in ('date', 'cat', 'broker', 'item', 'title', 'views', 'url') if r.get(k) not in (None, '')}
    top = sorted(allr, key=lambda r: -(r.get('views') or 0))[:20]
    by = defaultdict(list)
    for r in allr:
        if r.get('cat') in ('데일리',):
            continue
        by[sector_of_title(r)].append(r)
    sectors = []
    for name, rs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        tones = Counter(tone_of(r['title']) for r in rs)
        sectors.append({'sector': name, 'n': len(rs), 'pos': tones.get('pos', 0), 'neg': tones.get('neg', 0),
                        'top': [slim(r) for r in sorted(rs, key=lambda r: -(r.get('views') or 0))[:3]]})
    pairs = []
    groups = defaultdict(list)   # 같은 업종(산업·전략 리포트) 또는 같은 회사(종목 리포트)
    for name, rs in by.items():
        for r in rs:
            if r.get('cat') == '국내종목' and r.get('item'):
                groups[f"{name}·{r['item']}"].append(r)
            elif r.get('cat') in ('산업분석', '투자전략', '경제분석', '채권분석') and name not in ('기타', '거시·전략'):
                groups[name].append(r)
    for name, rs in groups.items():
        pos = sorted([r for r in rs if tone_of(r['title']) == 'pos'], key=lambda r: -(r.get('views') or 0))
        neg = sorted([r for r in rs if tone_of(r['title']) == 'neg'], key=lambda r: -(r.get('views') or 0))
        for a, b in zip(pos[:2], neg[:2]):
            if a.get('broker') != b.get('broker'):
                pairs.append({'sector': name, 'pos': slim(a), 'neg': slim(b)})
    pairs.sort(key=lambda p: -((p['pos'].get('views') or 0) + (p['neg'].get('views') or 0)))
    return {'files': files, 'n': len(allr), 'by_cat': dict(Counter(r.get('cat') for r in allr)), 'top_views': [slim(r) for r in top],
            'sectors': sectors, 'split_pairs': pairs[:10],
            'note': '업종·의견 갈림은 제목 낱말 사전으로 가른 것 — 본문을 읽은 판단이 아니다'}


# ───────── ④ 어닝콜 ─────────
def earnings_part(sat):
    days = set(week_days(sat))
    h = jload(P('radar', 'handoff.json'), {}) or {}
    b = jload(P('radar', 'briefs.json'), {}) or {}
    items = h.get('items') or []
    if not items and not b.get('items'):
        return {'missing': '어닝콜 묶음 없음(radar/handoff.json·briefs.json)'}, []
    bl = {x.get('key'): x for x in b.get('items') or [] if isinstance(x, dict)}
    new, recent, facts = [], [], []
    lo = (sat - dt.timedelta(days=20)).isoformat()
    for x in items:
        cd = str(x.get('call_date') or '')[:10]
        card = {'t': x.get('t'), 'ko': x.get('ko'), 'call_date': cd, 'period': x.get('period'), 'node': x.get('node'),
                'verdict': (x.get('verdict') or {}).get('line'), 'tag': None}   # 판정 태그는 싣지 않는다(12/15 결정 — 12/20까지 good·mixed가 묶음에 실렸음), 칸 이름만 남김
        if cd in days:
            card.update({'left': x.get('left'), 'changed': x.get('changed'), 'guide': x.get('guide'), 'warnings': x.get('warnings'),
                         'bneck': x.get('bneck'), 'numbers': x.get('numbers'), 'reaction': x.get('reaction'),
                         'brief': (bl.get(f"{x.get('t')}|{cd}") or {}).get('lines')})
            new.append(card)
            ind = NODE_KO.get(x.get('node'), x.get('node') or x.get('chain') or '기타')
            for ln in (x.get('left') or []) + [c.get('text') for c in x.get('changed') or [] if isinstance(c, dict)]:
                if ln:
                    facts.append({'date': cd, 'ind': ind, 'src': 'earnings', 'text': ln, 'ref': f"어닝콜 {x.get('ko')} {cd}"})
        elif lo <= cd < min(days):   # 12/19: 그 주 앞 20일만 — 지난 주를 다시 만들 때 그 뒤 발표(미래 값)가 섞이지 않게
            recent.append(card)
    return {'new': new, 'recent_20d': recent,
            'note': 'recent_20d는 발표일이 그 주 밖 — 이번 주 새 사건으로 쓰지 않는다(발표일·측정 기간을 따로 적음)'}, facts


# ───────── ⑤ 숫자 표·week_pool·next_scan ─────────
def tables_part(sat):
    s = sat.isoformat()
    out = {}
    t = jload(P('core', 'seokonomy', 'week', f'{s}-tables.json'))
    if isinstance(t, dict):
        ser = ((t.get('numbers') or {}).get('series') or [])
        out['numbers'] = [{k: x.get(k) for k in ('key', 'label', 'last', 'd5_text', 'asof', 'missing')} for x in ser if isinstance(x, dict)]
        out['report_tally'] = t.get('report_tally')
        out['ifthen_fired'] = [x for x in t.get('ifthen_fired') or [] if isinstance(x, dict) and x.get('fired')]
        out['made'] = t.get('made')
    else:
        out['numbers'] = {'missing': f'숫자 표 없음(core/seokonomy/week/{s}-tables.json — 서버 seokonomy-week)'}
    pool = jload(P('core', 'seokonomy', 'week', f'{s}-pool.json'))
    out['week_pool'] = pool if isinstance(pool, dict) else {'missing': f'week_pool 결과 없음({s}-pool.json — 토 07:00 서버 seokonomy-pool 뒤에 생김)'}
    nx = jload(P('core', 'seokonomy', 'next', f'{s}.json'))
    if isinstance(nx, dict):
        out['next_scan'] = {k: nx.get(k) for k in ('asof', 'counts', 'cards', 'states', 'card_rule')}
    else:
        out['next_scan'] = {'missing': f'next_scan 결과 없음(next/{s}.json — 토 07:00 서버 seokonomy-pool 뒤에 생김)'}
    return out


# ───────── ⑥ 만기 확인 거리·다시 쓸 질문 ─────────
def parse_when(text, base):
    """'미국 12/17 장 마감 뒤' · '2026-12-17(미국)' · '2027-01 말~02 초' · '1월 말' · '12월 17일' → date(첫 날짜) 또는 None."""
    s = str(text or '')
    m = re.search(r'(20\d\d)-(\d{1,2})-(\d{1,2})', s)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    def ymd(mo, da):
        y = base.year + (1 if mo < base.month - 2 else 0)
        try:
            return dt.date(y, mo, da)
        except ValueError:
            return None
    m = re.search(r'(20\d\d)-(\d{1,2})\s*(말|초|중)?', s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        da = {'말': 28, '초': 7, '중': 15}.get(m.group(3) or '', 28)
        return dt.date(y, mo, da)
    m = re.search(r'(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)', s)
    if m:
        return ymd(int(m.group(1)), int(m.group(2)))
    m = re.search(r'(\d{1,2})월\s*(\d{1,2})일', s)
    if m:
        return ymd(int(m.group(1)), int(m.group(2)))
    m = re.search(r'(\d{1,2})월\s*(말|초|중순|하순|상순)?', s)
    if m:
        da = {'말': 28, '하순': 25, '중순': 15, '초': 7, '상순': 7}.get(m.group(2) or '', 28)
        return ymd(int(m.group(1)), da)
    return None


def past_issues(sat):
    out = []
    for p in sorted(glob.glob(P('core', 'seokonomy', 'issues', '*.json'))):
        nm = os.path.basename(p)
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', nm) or nm[:10] >= sat.isoformat():
            continue
        x = jload(p)
        if isinstance(x, dict):
            out.append(x)
    return out


def ledger_rows():
    rows = {}
    p = P('core', 'seokonomy', 'score', 'ledger.jsonl')
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
                rows[(r.get('issue_date') or r.get('ed'), r.get('what'))] = r
            except ValueError:
                pass
    return rows


def due_part(sat, issues, series):
    led = ledger_rows()
    due, soon, undated = [], [], []
    for x in issues:
        base = dt.date.fromisoformat(str(x.get('date'))[:10])
        rows = []
        for t in x.get('tabs') or []:
            for b in t.get('blocks') or []:
                if isinstance(b, dict) and b.get('t') == 'watch':
                    for r in b.get('rows') or []:
                        if isinstance(r, dict):
                            rows.append(dict(r, tab=t.get('id'), kind='watch'))
        for c in ((x.get('keep') or {}).get('checks') or []):
            if isinstance(c, dict):
                rows.append(dict(c, tab=','.join(c.get('tabs') or []), kind='keep'))
        nums = x.get('nums') or {}
        for r in rows:
            r = {k: resolve(v, nums) if isinstance(v, str) else v for k, v in r.items()}
            when = parse_when(r.get('when'), base)
            row = {'issue': x.get('issue'), 'issue_date': x.get('date'), 'tab': r.get('tab'), 'kind': r['kind'],
                   'what': r.get('what'), 'when': r.get('when'), 'due': when.isoformat() if when else None,
                   'if': r.get('if'), 'else': r.get('else')}
            hits = [s for s in series if isinstance(s, dict) and s.get('label') and str(s['label']).split('(')[0] in str(r.get('what'))]
            if hits:
                row['now'] = [{k: s.get(k) for k in ('label', 'last', 'd5_text', 'asof')} for s in hits]
            lr = led.get((x.get('date'), r.get('what')))
            if lr:
                row['ledger'] = {k: lr.get(k) for k in ('result', 'value', 'verdict') if k in lr}
            if when is None:
                undated.append(row)
            elif when <= sat:
                due.append(row)
            elif when <= sat + dt.timedelta(days=7):
                soon.append(row)
    return {'due': due, 'soon_7d': soon, 'undated': undated,
            'note': "due = 만기가 이 토요일 이전. 결과 값은 편집장이 확인해 '지난 호가 적어 둔 것은 이렇게 됐다'에 쓴다(빗나간 것도). now = 숫자 표에서 이름이 맞는 계열"}


def questions_part(issues):
    out = []
    for x in issues:
        k = x.get('keep') or {}
        if k.get('q') or k.get('fix'):
            out.append({'issue': x.get('issue'), 'date': x.get('date'), 'q': k.get('q'), 'q_also': k.get('q_also'), 'fix': k.get('fix')})
    return out


# ───────── ⑦ 글로벌 리서치 위치·⑧ 뇌 로직 ─────────
def global_part(sat):
    fri, thu = sat - dt.timedelta(days=1), sat - dt.timedelta(days=2)
    return {'doc_name': f'주간정리_{fri:%Y%m%d}',
            'also_try': [f'주간정리_{thu:%Y%m%d}', f'주간정리_{sat:%Y%m%d}'],
            'where': f'구글 드라이브 AI/원장 보관/리포트/글로벌/{fri:%Y}/{fri:%m}/ (원문 PDF·목록.md와 같은 폴더)',
            'json_copy': f'구글 드라이브 AI/석코노미/week/{sat.isoformat()}/global-<날짜>.json (보조 예약이 만든 카드 사본, 있으면)',
            'how': "드라이브 검색에서 이름 '주간정리_'로 찾고 수정 시각이 가장 늦은 것. 1호 주(12/12)는 '주간정리_20261212'였다(목요일 피클 업로드 → 금·토 고쳐 씀). 없으면 duet 채널 「글로벌-리서치-브리핑」에 묻는다",
            'rule': '내용은 이 묶음에 넣지 않는다 — 허브 원고에는 숫자와 우리 말 요지만, 출처는 회사·날짜만(재배포 금지)'}


RESEARCH_URL = 'https://research.seoks.app/'


def research_part(sat):
    return {'where': 'seoks-ledger research/www/sheets/<YYYYMMDD>.html (그 주 일~토, 하루 1장)',
            'url': RESEARCH_URL + '#d<YYYYMMDD>',
            'private': 'research_week(--ledger 비공개 몫) — 날짜·제목·주소만',
            'rule': '주 1회 참고 재료 — 그 주 글로벌 흐름을 보는 눈으로만 쓰고 판단·숫자의 근거로 옮겨 적지 않는다. 내용은 이 묶음·허브 원고에 넣지 않는다(비공개·재배포 금지)'}


def research_week(ledger, sat):
    """그 주(일~토) 하루 1장 — 날짜·제목·주소. 장부 research/www/sheets/<YYYYMMDD>.html(또는 <YYYY-MM-DD>.html)."""
    base = os.path.join(ledger, 'research', 'www', 'sheets')
    rows = []
    for d in week_days(sat):
        ymd = d.replace('-', '')
        f = next((x for x in (os.path.join(base, ymd + '.html'), os.path.join(base, d + '.html')) if os.path.isfile(x)), None)
        if not f:
            continue
        html = re.sub(r'<!--.*?-->', '', open(f, encoding='utf-8', errors='ignore').read(), flags=re.S)
        m = (re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S | re.I) or re.search(r'<h2[^>]*>(.*?)</h2>', html, re.S | re.I)
             or re.search(r'<title[^>]*>(.*?)</title>', html, re.S | re.I))
        title = re.sub(r'\s+', ' ', _html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))).strip()[:160] if m else ''
        rows.append({'date': d, 'title': title, 'url': RESEARCH_URL + '#d' + ymd})
    if not rows:
        return {'missing': f'그 주 하루 1장 없음(seoks-ledger research/www/sheets, {week_days(sat)[0]}~{sat.isoformat()})'}
    return {'n': len(rows), 'sheets': rows}


def brain_memory(sat, texts, ledger=None):
    """장기기억 공용 창구(core/thesis/brain_read.py — 12/23 석스님 '모든 정보지에 동일하게'). 브리프·글로벌 리서치와 같은 읽기:
    유동성 국면·닮은 과거 사건 3·켜진 장기 고리·잊지 않는 목록·이번 주 기억 일지. 읽은 기록은 brain_use.jsonl(쓴 것은 편집장이 used로)."""
    try:
        sys.path.insert(0, P('core', 'thesis'))
        import brain_read
        o = brain_read.pack('seokonomy', sat.isoformat(), '\n'.join(t[:300] for t in texts[:12]), (), write=True, src=f'week_pack:{len(texts)}', ledger=ledger)
        return {'parts': o['parts'], 'how': brain_read.__doc__.split('\n')[0],
                'rule': '쓰면 brain_read.py used --pub seokonomy --ed <토> --where <탭·문단> --ids <E-…,L-…> --how <한 줄>. hindsight_*는 근거로 쓰지 않음. 판단은 편집장이.'}
    except Exception as e:  # noqa: BLE001 — 기억이 빠져도 묶음은 나간다, 대신 빠짐이 보이게
        return {'missing': f'장기기억 못 읽음 — {type(e).__name__}: {str(e)[:120]}'}


def brain_part(sat, texts=(), ledger=None):
    d = jload(P('core', 'seokonomy', 'indepth_candidates', f'{sat.isoformat()}.json'))
    mem = brain_memory(sat, list(texts), ledger)
    if not isinstance(d, (dict, list)):
        return {'missing': f'뇌 로직 놓침 후보 없음(core/seokonomy/indepth_candidates/{sat.isoformat()}.json)', 'memory': mem}
    items = d.get('items') if isinstance(d, dict) else d
    return {'items': items or [], 'note': "'지금 알려도 의미 있는 놓침' — 깊이 1순위 후보(셀렉션 덧점 +5)", 'memory': mem}


# ───────── ⑨ 묶일 후보 ─────────
def bundles(facts, limit=8):
    """점수(100): 산업 폭 8×(≤5) + 날 폭 4×(≤5) + 독립 출처(일간지+어닝콜) 10 + 구체성 20×(1−무리 몫×3, 0 아래면 0)
    + 두 무리가 같은 사실에 함께 걸린 몫 10 − 한 산업 쏠림(최다 산업 몫 50% 넘는 만큼 ×20).
    거르기: (날·산업) 짝 셋 이상, 날 둘 이상, 산업 셋 이상. 같은 입력 = 같은 결과(정렬 고정)."""
    by = defaultdict(list)
    for f in facts:
        f['topics'] = [k for k, rx in TOPIC_RX.items() if rx.search(f['text'])]
        for k in f['topics']:
            by[k].append(f)
    out = []
    for topic, fs in by.items():
        days = sorted({f['date'] for f in fs})
        inds = sorted({f['ind'] for f in fs})
        combos = {(f['date'], f['ind']) for f in fs}
        if len(combos) < 3 or len(days) < 2 or len(inds) < 3:
            continue
        srcs = {f['src'] for f in fs}
        co = Counter(t for f in fs for t in f['topics'] if t != topic).most_common(2)
        frac = len(fs) / max(1, len(facts))
        both = sum(1 for f in fs if co and co[0][0] in f['topics']) / len(fs)
        score = 8 * min(len(inds), 5) + 4 * min(len(days), 5) + 10 * (len(srcs) > 1) + round(20 * max(0.0, 1 - frac * 3)) + round(10 * both)
        # 한 산업이 사실을 거의 다 차지하면 깎는다(여러 산업을 묶는 칼럼 재료가 아님)
        top_share = Counter(f['ind'] for f in fs).most_common(1)[0][1] / len(fs)
        score -= round(20 * max(0.0, top_share - 0.5))
        picked, used = [], set()
        for f in sorted(fs, key=lambda f: (f['ind'], f['date'], -len(f['text']))):   # 같은 (산업, 날)이면 가장 긴(맥락이 든) 문장
            k = (f['ind'], f['date'])
            if k in used:
                continue
            used.add(k)
            picked.append({k2: f[k2] for k2 in ('date', 'ind', 'src', 'text', 'ref')})
        picked.sort(key=lambda f: (f['date'], f['ind']))
        out.append({'topic': topic, 'score': max(0, min(100, score)), 'days': days, 'industries': inds, 'n_facts': len(fs), 'share': round(frac, 2),
                    'with': [t for t, _ in co], 'facts': picked[:8],
                    'ask': f"'{topic}' — {'·'.join(inds[:5])}에서 서로 다른 날 나온 사실이 같은 원리로 설명되나? 안 되면 버린다"})
    out.sort(key=lambda b: (-b['score'], b['topic']))
    return out[:limit]


# ───────── 비공개 몫(--ledger) ─────────
def private_part(ledger, sat, btext):
    try:
        sys.path.insert(0, HERE)
        import week_pool as WP   # 같은 일을 두 번 짜지 않는다 — week_pool의 비공개 칸 함수를 그대로 부른다
    except Exception as e:  # noqa: BLE001
        return {'missing': f'week_pool 못 읽음: {type(e).__name__}'}
    out = {}
    s = sat.isoformat()
    for name, fn in (('global_tags', lambda: WP.global_tags(ledger, s)), ('unseen_cards', lambda: WP.unseen_cards(ledger, s, btext)),
                     ('calls_tone', lambda: WP.calls_tone(ledger, s)), ('lens_week', lambda: WP.lens_week(ledger, s)),
                     ('research_week', lambda: research_week(ledger, sat))):
        try:
            v = fn()
            if isinstance(v, tuple):   # calls_tone → (공개 집계, 회사별 신호)
                v = {**(v[0] if isinstance(v[0], dict) else {}), 'by_company': v[1] if len(v) > 1 else None}
            out[name] = v
        except Exception as e:  # noqa: BLE001
            out[name] = {'missing': f'{type(e).__name__}: {str(e)[:120]}'}
    return out


def cards_part(sat):
    """일간지 의장이 판마다 남긴 석코노미 후보 카드(core/seokonomy/cards/) — 그 주 + 넘어온 안 쓴 카드. 순위는 편집장 고르기 몫(12/16 석스님)."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import cards
        out = cards.week_cards(sat)
        if not out['n']:
            return {'missing': '이번 주 후보 카드 없음(core/seokonomy/cards/ — 일간지 판단 예약 08:20 뒤 단계)'}
        return out
    except Exception as e:
        return {'missing': f'카드 읽기 실패 {type(e).__name__}: {str(e)[:100]}'}


def memcn_part(sat):
    """중국 메모리 도매(채널) 시세 — 반도체 한 줄 재료(12/20 중국 메모리 도매가 스레드 → 연계 점검 판단).
    쓰는 법: 바구니 7·14일 변화가 ±3% 넘거나 CXMT 할인폭이 한 주에 2%p 넘게 움직였을 때만 '반도체' 한 줄 — 그 밖엔 '조용함'으로 넘김.
    위안·세전·채널 참고가(소매가 아님)라 DRAMeXchange 현물(mem_spot)·실적 레이더 메모리 회사 콜과 함께 볼 때만 뜻이 있다."""
    m = jload(P('core', 'series', 'mem_cn.json'))
    if not m:
        return {'missing': 'core/series/mem_cn.json 없음'}
    if str(m.get('date') or '') < (sat - dt.timedelta(days=3)).isoformat():
        return {'missing': f"mem_cn.json 날짜 {m.get('date')} — 이 주 끝보다 3일 넘게 묵음"}
    board = {k: {x: v.get(x) for x in ('name', 'chg7', 'chg14', 'median', 'n')} for k, v in (m.get('board') or {}).items()}
    cx = [c for c in (m.get('cxmt') or []) if c.get('disc') is not None]
    disc = round(sum(c['disc'] for c in cx) / len(cx), 1) if cx else None
    disc7 = round(sum(c.get('disc7') or 0 for c in cx) / len(cx), 1) if cx else None
    big = [k for k, v in board.items() if max(abs(v.get('chg7') or 0), abs(v.get('chg14') or 0)) >= 3]
    cfm = m.get('cfm') or {}
    return {'date': m.get('date'), 'board': board, 'cxmt_disc_avg': disc, 'cxmt_disc_chg7_avg': disc7, 'breadth': m.get('breadth'),
            'cfm_date': cfm.get('date'), 'cfm_n': len(cfm.get('rows') or {}),
            'use': ('반도체 한 줄 후보: ' + ', '.join(board[k]['name'] for k in big)) if big or (disc7 is not None and abs(disc7) >= 2) else '조용함 — 반도체 줄에 쓰지 않음',
            'rule': '출처는 "电脑报价网 채널 참고가(위안·세전)"·"CFM 闪存市场"만, 소매가·공식 계약가로 쓰지 않음. 숫자는 {{키}} 자리표, 미국 메모리 회사(MU·SNDK·WDC) 콜·DRAMeXchange 현물과 방향이 같을 때 한 문장으로'}


def build(sat, ledger=None, now=None):
    now = now or dt.datetime.now(KST)
    days = week_days(sat)
    br, f1 = brief_part(sat)
    ea, f2 = earnings_part(sat)
    tb = tables_part(sat)
    issues = past_issues(sat)
    series = tb['numbers'] if isinstance(tb.get('numbers'), list) else []
    pack = OrderedDict([
        ('v', 1), ('sat', sat.isoformat()), ('range', f'{dt.date.fromisoformat(days[0]):%-m/%-d}~{sat:%-m/%-d}'),
        ('days', days), ('made', now.isoformat(timespec='minutes')),
        ('code', 'core/seokonomy/tools/week_pack.py'),
        ('read_first', '집필 자리는 이 묶음과 규칙 core/seokonomy/SPEC.md, 견본 core/seokonomy/issues/2026-12-12.json의 같은 탭만 읽고 시작한다. '
                       '숫자는 모두 {{키}} 자리표로(값·출처는 nums), 발표일이 이 주 밖인 사건은 이번 주 사건으로 쓰지 않는다.'),
        ('bundles', bundles(f1 + f2)),
        ('brief', br), ('lens', lens_part(sat)), ('reports', reports_part(sat)), ('earnings', ea),
        ('tables', tb), ('due', due_part(sat, issues, series)), ('questions', questions_part(issues)),
        ('global', global_part(sat)), ('research', research_part(sat)), ('brain', brain_part(sat, [f.get('text') or '' for f in f1], ledger)),
        ('cards', cards_part(sat)), ('mem_cn', memcn_part(sat)),
    ])
    priv = None
    if ledger:
        if os.path.isdir(ledger):
            btext = '\n'.join(f['text'] for f in f1)
            priv = private_part(ledger, sat, btext)
            pack['private'] = {'path': f'seoks-ledger seokonomy/pack/{sat.isoformat()}.json', 'parts': sorted(priv)}
        else:
            pack['private'] = {'missing': f'--ledger 경로 없음({ledger})'}
    else:
        pack['private'] = {'missing': '--ledger 없음(이 실행은 공개 몫만 — 서버 작업에선 $RUNNER_TMP/ledger)'}
    pack['missing'] = [k for k, v in pack.items() if isinstance(v, dict) and 'missing' in v]
    return pack, priv


def summary_line(pack):
    br = pack['brief'] if 'groups' in pack['brief'] else {}
    return (f"재료 묶음 {pack['sat']} ({pack['range']}) · 일간지 {len(br.get('editions') or [])}판 핫이슈 {br.get('n_items', 0)}건/{len(br.get('groups') or [])}무리 · "
            f"Lens 바뀐 줄 {len((pack['lens'] or {}).get('changes') or [])} · 리포트 {(pack['reports'] or {}).get('n', 0)}편 · "
            f"어닝콜 새 {len((pack['earnings'] or {}).get('new') or [])} · 만기 {len(pack['due']['due'])} · 묶일 후보 {len(pack['bundles'])}"
            f" · 후보 카드 {(pack.get('cards') or {}).get('n', 0)}"
            + (f" · 빠짐 {','.join(pack['missing'])}" if pack['missing'] else ''))


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    now = dt.datetime.now(KST)
    d = dt.date.fromisoformat(arg(A, '--date')) if arg(A, '--date') else now.date()
    sat = saturday_of(d)
    ledger = arg(A, '--ledger')
    pack, priv = build(sat, ledger, now)
    out = arg(A, '--out') or P('core', 'seokonomy', 'week', f'{sat.isoformat()}-pack.json')
    try:   # 집필 자리가 받는 묶음에 되풀이된 실수와 고친 예를 저절로 붙인다(12/27 석스님)
        sys.path.insert(0, P('core', 'polish'))
        import plain
        pack['writing'] = plain.guide()
    except Exception as e:  # noqa: BLE001
        print(f'글 기준 못 붙임: {type(e).__name__}')
    jsave(out, pack)
    if priv is not None:
        jsave(os.path.join(ledger, 'seokonomy', 'pack', f'{sat.isoformat()}.json'), {'sat': sat.isoformat(), 'made': pack['made'], **priv})
    print(summary_line(pack))
    if '--quiet' not in A:
        for b in pack['bundles']:
            print(f"  · 묶일 후보 {b['score']:>3} '{b['topic']}' — 산업 {len(b['industries'])}({'·'.join(b['industries'][:4])}) · 날 {len(b['days'])} · 사실 {b['n_facts']}"
                  + (f" · 함께 {'·'.join(b['with'])}" if b['with'] else ''))
        print(f'  → {os.path.relpath(out, ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
