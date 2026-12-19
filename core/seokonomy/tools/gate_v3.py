#!/usr/bin/env python3
"""석코노미 v3 발행 관문(gate_v3) — 원고 하나를 코드로만 재서 '내도 되나'를 가른다 (토큰 0, 표준 라이브러리만).

근거: core/council/2026-12-13-seokonomy-v3/final.md 2·5·7·13절, 규칙-v3.md 1·2절('잠금 검사 v3'), Astra v3 2차 검토
(core/agents/tasks/out/20261213-gpt-석코노미v3-astra.gpt.md 3-6 '시간 검사'·위험 ② — 발표일·측정 기간·수집일을 섞지 않기).

검사(번호 = 결과 'rule' 칸)
  ① 구조     v=3 · 탭 id·순서(한 주 → 깊이 → 겹쳐 읽기 → 세 산업 → 길목, 실적 철 '말과 숫자'는 한 주 뒤 아무 곳) · 첫 탭 week ·
             탭마다 name·title·blocks · 블록 t가 아는 것(p·h·pair·box·table·flow·list·est·quote·watch·src)과 모양 · 표 네 칸까지 ·
             표지 title 14~34자(22~30 밖이면 경고) · summary 한 문장·말줄임표 없음·'다룹니다'류 없음 · 얇은 호(week·next만)는 그대로 인정
  ② 문장     core/seokonomy/style_v3.json ban 0(style_v3.py 그대로) · 매매 권유·보유·비중 말 0(weekly.py BANNED_RE·BLIND_RE 그대로)
  ③ 숫자     numlink_check.py 실패 0 · 모든 {{키}}가 nums에 · 키마다 src(없으면 경고)
  ④ keep     q · q_also · fix(=changed) · checks(=watch) 2~3(날짜 박힘) · new 3개 이상 — 비면 실패, checks 넷 이상·pick 없음은 경고
  ⑤ 분량     본문 글자(p·est, 자리표를 값으로 푼 뒤, 띄어쓰기 포함) — 칼럼 2,200~2,800 · 깊이 3,000~4,000 · 겹쳐 읽기 5,000~7,500
             (얇은 호 칼럼 800~2,200) · 달라진 것 420~480 · 숫자로 본 한 주 상자 약 260 — 범위 밖 경고, 아래 70%·위 130% 밖 실패.
             탭마다 est 있음(week·depth·cross·next) · est 몫(est÷(p+est)) 30% 넘으면 경고 · watch 행마다 날짜·두 갈래(if·else)
  ⑥ 일간지   그 주 일간지 판(화~토)과 — 4어절 겹침 30% 넘는 문장(칼럼은 숫자 없는 해석 문장만, 깊이·겹쳐 읽기는 전부) 경고,
             탭의 겹친 문장이 절반 이상이면 실패(셀렉션 '새로움 0점'). 같은 회사+같은 숫자 문장 몫 50%↑ 경고·80%↑(깊이·겹쳐 읽기) 실패.
             깊이·겹쳐 읽기에서 일간지에 없던 '이름+숫자' 문장 3개 미만이면 경고. (overlap_check.py의 판 찾기·문장·이름·숫자 함수를 그대로 씀)
  ⑦ 시점     '이번 주'라고 쓴 문장의 날짜(M/D·M월 D일)·숫자 기준일(nums.asof)·회사 실적 발표일(radar/handoff.json)이 그 주 범위 밖이면 경고.
             watch 날짜가 호 날짜보다 앞이면 경고(이미 지난 확인 거리)
  ⑧ 탭 사이  같은 숫자 키가 두 탭 이상 → 경고 · 같은 날짜 확인 거리가 네 탭 이상 → 경고

쓰는 법:
  python3 core/seokonomy/tools/gate_v3.py <원고.json> [--sat 토] [--json 결과.json] [--no-write] [--quiet]
     결과 JSON 기본 core/seokonomy/check/gate-<토>.json · 끝 코드 0(실패 0) / 1(실패 있음)
  잠금 검사(weekly.py)에서:  import gate_v3; res = gate_v3.check(doc, sat)   # {ok, fails[], warns[], notes[], stats}
"""
import datetime as dt
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)

TABS = ('week', 'depth', 'cross', 'core', 'next', 'study')   # 공부(study)는 12/17 석스님 '길목 옆에 공부 탭' — 맨 끝
OPTIONAL = ('calls', 'ask')   # ask = 석스님 요청 특집(12/18 석스님 '지정한 건 탭을 하나 더 만들어서 따로') — 공부 앞
NAMES = {'week': ('한 주',), 'depth': ('깊이',), 'cross': ('겹쳐 읽기',), 'core': ('세 산업',), 'next': ('길목', '다음 물결'), 'study': ('공부',), 'calls': ('말과 숫자',), 'ask': ('특집',)}
BLOCKS = ('p', 'h', 'pair', 'box', 'table', 'flow', 'list', 'est', 'quote', 'watch', 'src')
TITLE_HARD, TITLE_SOFT = (14, 34), (22, 30)
LEN = {   # final.md 3절·규칙-v3 1절 표 — (하한, 상한)
    'week.column': (2200, 2800), 'week.column.thin': (800, 2200), 'week.changed': (420, 480), 'week.box': (200, 340),
    'depth': (3000, 4000), 'cross': (5000, 7500), 'study': (2500, 3500), 'ask': (4000, 7500),   # 겹쳐 읽기는 12/13 15:22 '리포트를 다시 안 읽어도 될 만큼' — 넓힘
}
HARD_LO, HARD_HI = 0.70, 1.30
EST_MAX = 0.30
NEED_EST = ('week', 'depth', 'cross', 'next', 'study', 'ask')
OVL_SENT = 0.30        # 4어절 겹침 문장 문턱(final.md 7절 6)
OVL_TAB_FAIL = 0.50    # 탭 겹친 문장 몫 — 셀렉션 '일간지 재탕(겹치는 문장이 절반)'
PAIR_WARN, PAIR_FAIL = 0.50, 0.80
FRESH_MIN = 3
TOKEN_RE = re.compile(r'\{\{\s*([^}\s]+)\s*\}\}')
DATE_MD = re.compile(r'(?<![\d.])(\d{1,2})/(\d{1,2})(?![\d/])')
DATE_KO = re.compile(r'(\d{1,2})월\s*(\d{1,2})일')
THIS_WEEK = re.compile(r'이번\s?주')
SENT_END = re.compile(r'[.?!](?:["”’)\]]*)(?:\s|$)')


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


def _mod(name):
    import importlib
    return importlib.import_module(name)


# ───────── 원고 읽기 ─────────
def resolve(s, nums):
    return TOKEN_RE.sub(lambda m: str(((nums or {}).get(m.group(1)) or {}).get('d', '')), s or '')


def block_texts(b, when=True):
    """블록 → [(칸, 글)] — 독자가 읽는 글만(표 머리·출처 줄 포함 여부는 칸 이름으로 가린다). when=False면 watch의 날짜 칸을 뺀다."""
    t, out = b.get('t'), []
    if t in ('p', 'h', 'est', 'quote'):
        out.append((t, b.get('text') or ''))
    elif t == 'box':
        out += [('box', x) for x in (b.get('text') or []) if isinstance(x, str)]
    elif t == 'pair':
        out += [('pair', x) for x in ((b.get('left') or {}).get('items') or []) if isinstance(x, str)]
    elif t == 'flow':
        out += [('flow', f"{i.get('h', '')}. {i.get('text', '')}") for i in (b.get('items') or []) if isinstance(i, dict)]
    elif t == 'list':
        out += [('list', x) for x in (b.get('items') or []) if isinstance(x, str)]
    elif t == 'table':
        out += [('table', ' · '.join(str(c) for c in r)) for r in (b.get('rows') or []) if isinstance(r, list)]
        if b.get('note'):
            out.append(('table', b['note']))
    elif t == 'watch':
        for r in b.get('rows') or []:
            if isinstance(r, dict):
                out += [('watch', str(r.get(k) or '')) for k in (('what', 'when', 'if', 'else') if when else ('what', 'if', 'else')) if r.get(k)]
    elif t == 'src':
        out += [('src', x) for x in (b.get('items') or []) if isinstance(x, str)]
    return out


def tab_tokens(tab):
    keys = []
    for b in tab.get('blocks') or []:
        keys += TOKEN_RE.findall(json.dumps(b, ensure_ascii=False))
    return keys


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.?!])\s+|\n+', text or '') if s and len(s.strip()) >= 6]


def week_range(doc, sat):
    """→ (시작, 끝) date. range '12/6~12/12'를 먼저, 없으면 토요일 앞 엿새."""
    m = re.match(r'\s*(\d{1,2})/(\d{1,2})\s*[~∼-]\s*(\d{1,2})/(\d{1,2})', str(doc.get('range') or ''))
    if m:
        y = sat.year
        a = dt.date(y if int(m.group(1)) <= sat.month else y - 1, int(m.group(1)), int(m.group(2)))
        b = dt.date(y if int(m.group(3)) <= sat.month else y - 1, int(m.group(3)), int(m.group(4)))
        return a, b
    return sat - dt.timedelta(days=6), sat


def md_dates(s, base):
    out = []
    for rx in (DATE_MD, DATE_KO):
        for m in rx.finditer(s or ''):
            mo, da = int(m.group(1)), int(m.group(2))
            if not (1 <= mo <= 12 and 1 <= da <= 31):
                continue
            y = base.year + (1 if mo < base.month - 2 else (-1 if mo > base.month + 2 else 0))
            try:
                out.append(dt.date(y, mo, da))
            except ValueError:
                pass
    return out


# ───────── 결과 모으기 ─────────
class R:
    def __init__(self):
        self.fails, self.warns, self.notes, self.stats = [], [], [], {}

    def add(self, level, rule, where, why):
        (self.fails if level == 'fail' else self.warns if level == 'warn' else self.notes).append(
            {'rule': rule, 'where': where, 'why': why})


# ① 구조
def check_structure(doc, r):
    if doc.get('v') != 3:
        r.add('fail', '①구조', 'v', f"v={doc.get('v')!r} — v3 원고만 이 관문을 쓴다")
    for k in ('date', 'title', 'summary', 'tabs', 'nums'):
        if not doc.get(k):
            r.add('fail', '①구조', k, '빈 칸')
    for k in ('issue', 'range'):
        if not doc.get(k):
            r.add('warn', '①구조', k, '빈 칸')
    tabs = doc.get('tabs') if isinstance(doc.get('tabs'), list) else []
    ids = [t.get('id') for t in tabs if isinstance(t, dict)]
    for i in ids:
        if i not in TABS + OPTIONAL:
            r.add('fail', '①구조', f'tabs.{i}', f"모르는 탭 id — {'·'.join(TABS + OPTIONAL)}만")
    if len(set(ids)) != len(ids):
        r.add('fail', '①구조', 'tabs', f'같은 탭이 두 번: {ids}')
    if ids and ids[0] != 'week':
        r.add('fail', '①구조', 'tabs[0]', f"첫 탭은 week(한 주) — 지금 {ids[0]}")
    main = [i for i in ids if i in TABS]
    if main != [i for i in TABS if i in main]:
        r.add('fail', '①구조', 'tabs', f"순서 {main} — 한 주 → 깊이 → 겹쳐 읽기 → 세 산업 → 길목 → 공부")
    if 'study' in ids and ids[-1] != 'study':
        r.add('fail', '①구조', 'tabs.study', '공부는 맨 끝 탭(길목·말과 숫자 뒤)')
    thin = bool(ids) and set(ids) <= {'week', 'next', 'study'}
    if not thin and set(TABS) - set(ids) - {'study'}:
        r.add('warn', '①구조', 'tabs', f"정규 호인데 빠진 탭 {sorted(set(TABS) - set(ids) - {'study'})} — 얇은 호면 week·next(·study)만(쉰 탭은 뺀다)")
    if 'study' not in ids:
        r.add('note', '①구조', 'tabs.study', '공부 탭 없음 — 목요일 초고가 없으면 쉰다(SPEC 3-7)')
    if 'calls' in ids:
        r.add('note', '①구조', 'tabs.calls', '말과 숫자는 새 실적 설명회가 한 주 4건 이상일 때만 연다')
    if 'ask' in ids and ids.index('ask') < max(ids.index(x) for x in ids if x in ('week', 'depth', 'cross', 'core', 'next', 'calls')):
        r.add('fail', '①구조', 'tabs.ask', '특집은 길목·말과 숫자 뒤, 공부 앞')
    r.stats['mode'] = 'thin' if thin else 'regular'
    for t in tabs:
        if not isinstance(t, dict):
            r.add('fail', '①구조', 'tabs', '탭이 dict가 아님')
            continue
        tid = t.get('id', '?')
        for k in ('name', 'title'):
            if not str(t.get(k) or '').strip():
                r.add('fail', '①구조', f'{tid}.{k}', '빈 칸')
        if t.get('name') and tid in NAMES and t['name'] not in NAMES[tid]:
            r.add('warn', '①구조', f'{tid}.name', f"'{t['name']}' — 정한 이름 {'·'.join(NAMES[tid])}")
        bl = t.get('blocks')
        if not isinstance(bl, list) or not bl:
            r.add('fail', '①구조', f'{tid}.blocks', '빈 탭 — 쉬는 탭은 탭 줄에서 뺀다')
            continue
        for i, b in enumerate(bl):
            w = f'{tid}.blocks[{i}]'
            bt = b.get('t') if isinstance(b, dict) else None
            if bt not in BLOCKS:
                r.add('fail', '①구조', w, f"모르는 블록 t={bt!r}")
                continue
            if bt in ('p', 'h', 'est', 'quote') and not str(b.get('text') or '').strip():
                r.add('fail', '①구조', w, f'{bt} 블록 text 빈 칸')
            if bt == 'box' and not (isinstance(b.get('text'), list) and b['text']):
                r.add('fail', '①구조', w, 'box.text는 문단 목록')
            if bt == 'table':
                cols, rows = b.get('cols') or [], b.get('rows') or []
                if len(cols) > 4:
                    r.add('fail', '①구조', w, f'표 {len(cols)}칸 — 네 칸까지')
                if not rows:
                    r.add('fail', '①구조', w, '표 rows 빈 칸')
                for j, row in enumerate(rows):
                    if isinstance(row, list) and cols and len(row) != len(cols):
                        r.add('warn', '①구조', f'{w}.rows[{j}]', f'칸 수 {len(row)} ≠ 머리 {len(cols)}')
            if bt == 'flow' and not all(isinstance(x, dict) and x.get('h') and x.get('text') for x in (b.get('items') or [None])):
                r.add('fail', '①구조', w, '흐름 단계마다 h·text(단계마다 무슨 일이 일어나는지 문장으로)')
            if bt == 'watch' and not (b.get('rows') or []):
                r.add('fail', '①구조', w, 'watch.rows 빈 칸')
            if bt == 'watch' and tid not in ('week', 'next'):
                r.add('fail', '①구조', w, "앞으로 볼 것(watch)은 한 주·길목에만 — 12/13 15:22 '겹치지 않게 한 주에 모아'")
            if bt == 'pair' and not ((b.get('left') or {}).get('items')):
                r.add('fail', '①구조', w, 'pair.left.items 빈 칸')
            if bt in ('list', 'src') and not (b.get('items') or []):
                r.add('fail', '①구조', w, f'{bt}.items 빈 칸')
    title = str(doc.get('title') or '').strip()
    n = len(title)
    if title and not (TITLE_HARD[0] <= n <= TITLE_HARD[1]):
        r.add('fail', '①구조', 'title', f'표지 제목 {n}자 — {TITLE_HARD[0]}~{TITLE_HARD[1]}자')
    elif title and not (TITLE_SOFT[0] <= n <= TITLE_SOFT[1]):
        r.add('warn', '①구조', 'title', f'표지 제목 {n}자 — 한 줄 {TITLE_SOFT[0]}~{TITLE_SOFT[1]}자 권장(두 줄이면 길이를 고르게)')
    sm = str(doc.get('summary') or '').strip()
    if sm:
        if sm.endswith(('…', '...')) or '…' in sm:
            r.add('fail', '①구조', 'summary', '말줄임표 — 완결된 한 문장')
        ends = len(SENT_END.findall(sm + ' '))
        if ends != 1 or not sm.endswith(('.', '?', '다', '까')):
            r.add('fail', '①구조', 'summary', f'한 문장이 아님(문장 끝 {ends}개)')
        if re.search(r'다룹니다|담았다|들어 있|살펴본다', sm):
            r.add('warn', '①구조', 'summary', "'~를 다룹니다'류 — 결론으로 맺거나 질문으로")
        if title and title in sm:
            r.add('warn', '①구조', 'summary', '제목을 되풀이함')
    dep = next((t for t in tabs if isinstance(t, dict) and t.get('id') == 'depth'), None)
    if dep and title:
        stem = lambda s: {re.sub(r'(은|는|이|가|을|를|의|에|도|만|부터|까지|에서|으로|로|과|와)$', '', w) for w in re.findall(r'[가-힣A-Za-z0-9]+', s)}
        common = {w for w in stem(title) & stem(dep.get('title') or '') if len(w) >= 2}
        if common:
            r.add('warn', '①구조', 'title', f"표지 제목과 깊이 제목이 낱말을 나눔: {sorted(common)}")


# ② 문장 사전·매매·보유 말
def check_style(doc, r):
    try:
        sv = _mod('style_v3')
    except Exception as e:  # noqa: BLE001
        r.add('fail', '②문장', 'style_v3', f'검사기 못 읽음 {type(e).__name__}: {e}'[:200])
        return
    bad, sug = 0, 0
    texts = list(sv.texts(doc))
    for path, s in texts:
        for rule in sv.ST.get('ban', []):
            for m in re.finditer(rule['rx'], s):
                bad += 1
                r.add('fail', '②문장', path, f"'{s[max(0, m.start() - 12):m.end() + 12]}' → {rule['say']}")
        for rule in sv.ST.get('suggest', []):
            if re.search(rule['rx'], s):
                sug += 1
                r.add('note', '②문장', path, f"{rule['rx']} → {rule['say']}")
    try:
        sys.path.insert(0, os.path.join(ROOT, 'core', 'brief', 'tools'))
        wk = _mod('weekly')
        banned, blind = wk.BANNED_RE, wk.BLIND_RE
    except Exception:  # noqa: BLE001 — weekly.py를 못 읽어도 같은 줄로
        banned = re.compile(r'(매수|매도)\s?(권유|추천|하라|하세요|할 때|해야)|(사|팔)(라|세요)[.!\s]|비중\s?(확대|축소|을 늘|을 줄|조절)|목표가\s?[\$\d⟦{]|손절|물타기|몰빵')
        blind = re.compile(r'보유\s?(종목|비중|현황)|우리\s?(보유|포트|계좌)|내\s?(계좌|포트|보유)|계좌')
    for path, s in texts:
        for rx, what in ((banned, '매매 권유·비중'), (blind, '보유·계좌')):
            m = rx.search(s)
            if m:
                r.add('fail', '②문장', path, f"{what} 말 '{m.group(0)}'")
    r.stats['style'] = {'ban': bad, 'suggest': sug}


# ③ 숫자
def check_numbers(doc, r):
    nums = doc.get('nums') if isinstance(doc.get('nums'), dict) else {}
    used = Counter()
    for t in doc.get('tabs') or []:
        if isinstance(t, dict):
            used.update(tab_tokens(t))
            used.update(TOKEN_RE.findall(json.dumps({k: t.get(k) for k in ('title', 'dek')}, ensure_ascii=False)))
    used.update(TOKEN_RE.findall(json.dumps({k: doc.get(k) for k in ('title', 'summary')}, ensure_ascii=False)))
    left = [t.get('id') for t in doc.get('tabs') or [] if isinstance(t, dict) and '⟦' in json.dumps(t, ensure_ascii=False)]
    if left or '⟦' in str(doc.get('title') or '') + str(doc.get('summary') or ''):
        r.add('fail', '③숫자', ','.join(x for x in left if x) or 'title·summary', "⟦…⟧ 토큰이 남음 — v3는 {{키}} 자리표 + nums(값·출처)만 쓴다")
    undefined = sorted(k for k in used if k not in nums)
    for k in undefined:
        r.add('fail', '③숫자', k, '자리표가 nums에 없음')
    nosrc = sorted(k for k in used if k in nums and not str((nums[k] or {}).get('src') or '').strip())
    if nosrc:
        r.add('warn', '③숫자', 'nums', f"출처(src) 없는 키 {len(nosrc)}: {', '.join(nosrc[:8])}")
    nf = nw = 0
    try:
        NL = _mod('numlink_check')
        fails, warns = NL.check(doc)
        nf, nw = len(fails), len(warns)
        for x in fails:
            r.add('fail', '③숫자', f"{x.get('tok')} {x.get('path')}", f"numlink {x.get('rule')}: {x.get('why')}"[:240])
        for x in warns:
            r.add('note', '③숫자', f"{x.get('tok')} {x.get('path')}", f"numlink 경고 {x.get('rule')}: {x.get('why')}"[:240])
    except Exception as e:  # noqa: BLE001 — 검사가 못 돌면 막는다
        r.add('fail', '③숫자', 'numlink_check', f'못 돎 {type(e).__name__}: {e}'[:200])
    # 손 숫자(12/20 07:51 석스님): 쓰인 칸 가운데 tok(풀·card:·radar:)이 없는 것 — 지금은 경고, token_rule.json strict_from 판부터 실패
    terr = sorted(k for k in used if k in nums and isinstance(nums[k], dict) and nums[k].get('tok_err'))
    for k in terr:
        r.add('fail', '③숫자', k, f"토큰을 못 채움: {nums[k].get('tok')} — {nums[k]['tok_err']}"[:240])
    hand = sorted(k for k in used if k in nums and not (isinstance(nums[k], dict) and nums[k].get('tok')))
    if hand:
        rule = jload(os.path.join(ROOT, 'core', 'seokonomy', 'token_rule.json'), {}) or {}
        sf, day = rule.get('strict_from'), str(doc.get('date') or '')[:10]
        lvl = 'fail' if sf and day and day >= sf else 'warn'
        r.add(lvl, '③숫자', 'nums', f"손 숫자(tok 없음) {len(hand)}/{len(used)}칸: {', '.join(hand[:8])} — 풀·카드 토큰으로, 없으면 먼저 공동 풀에"
              + ('' if lvl == 'fail' else ' (경고 — token_rule.json strict_from부터 실패)'))
    r.stats['numbers'] = {'places': sum(used.values()), 'keys': len(used), 'nums': len(nums), 'undefined': len(undefined),
                          'numlink_fail': nf, 'numlink_warn': nw, 'hand': len(hand), 'tok_err': len(terr)}


# ④ keep
def check_keep(doc, r, sat):
    k = doc.get('keep') if isinstance(doc.get('keep'), dict) else {}
    if not k:
        r.add('fail', '④keep', 'keep', '원고 밖 칸 keep 없음 — q·q_also·fix·checks·new를 못 적으면 내지 않는다')
        return
    nonempty = lambda v: (isinstance(v, str) and v.strip()) or (isinstance(v, (list, dict)) and len(v) > 0)
    if not nonempty(k.get('q')):
        r.add('fail', '④keep', 'keep.q', '다른 산업에도 쓸 물음 하나가 빈 칸')
    if not nonempty(k.get('q_also')):
        r.add('fail', '④keep', 'keep.q_also', '그 물음을 쓸 다른 곳이 빈 칸')
    fix = k.get('fix') if nonempty(k.get('fix')) else k.get('changed')
    if not nonempty(fix):
        r.add('fail', '④keep', 'keep.fix', "고친 생각 하나('전에는 A → 이번 주 B 때문에 A′')가 빈 칸")
    elif isinstance(fix, str) and not re.search(r'전에는|그동안|봤다|믿', fix):
        r.add('warn', '④keep', 'keep.fix', "'전에는 A라고 봤다 → 이번 주 B 때문에 A′로 고친다' 꼴이 아님")
    ch = k.get('checks') if nonempty(k.get('checks')) else k.get('watch')
    ch = ch if isinstance(ch, list) else []
    if len(ch) < 2:
        r.add('fail', '④keep', 'keep.checks', f'날짜 박힌 확인 거리 {len(ch)}개 — 2~3개')
    elif len(ch) > 3:
        r.add('warn', '④keep', 'keep.checks', f'확인 거리 {len(ch)}개 — 2~3개로 줄인다')
    try:
        wp = _mod('week_pack')
        for i, c in enumerate(ch):
            when = c.get('when') if isinstance(c, dict) else None
            if not when:
                r.add('fail', '④keep', f'keep.checks[{i}]', 'when 빈 칸')
            elif wp.parse_when(when, sat) is None:
                r.add('warn', '④keep', f'keep.checks[{i}]', f"when '{when}'에서 날짜를 못 읽음")
    except Exception:  # noqa: BLE001
        pass
    new = k.get('new') if isinstance(k.get('new'), list) else []
    if len([x for x in new if str(x).strip()]) < 3:
        r.add('fail', '④keep', 'keep.new', f'일간지에 없던 사실·연결 {len(new)}개 — 3개 이상')
    if not k.get('pick'):
        r.add('warn', '④keep', 'keep.pick', '셀렉션 점수와 까닭(100점 틀)이 없음')
    r.stats['keep'] = {'checks': len(ch), 'new': len(new)}


# ⑤ 분량·추정·확인 거리
def check_length(doc, r, sat):
    nums = doc.get('nums') or {}
    thin = r.stats.get('mode') == 'thin'
    st = {}

    def judge(where, n, lo_hi):
        lo, hi = lo_hi
        if n < lo * HARD_LO or n > hi * HARD_HI:
            r.add('fail', '⑤분량', where, f'{n:,}자 — {lo:,}~{hi:,}자(아래 {int(HARD_LO * 100)}%·위 {int(HARD_HI * 100)}% 밖)')
        elif not (lo <= n <= hi):
            r.add('warn', '⑤분량', where, f'{n:,}자 — {lo:,}~{hi:,}자')
    for t in doc.get('tabs') or []:
        if not isinstance(t, dict):
            continue
        tid, bl = t.get('id'), t.get('blocks') or []
        cnt = Counter()
        for b in bl:
            for kind, s in block_texts(b):
                cnt[kind] += len(resolve(s, nums))
        pe = cnt['p'] + cnt['est']
        allr = sum(v for k2, v in cnt.items() if k2 != 'src')
        est_share = cnt['est'] / pe if pe else 0
        st[tid] = {'p': cnt['p'], 'est': cnt['est'], 'reader': allr, 'est_share': round(est_share, 2),
                   'p_share': round(cnt['p'] / allr, 2) if allr else 0, 'est_n': sum(1 for b in bl if b.get('t') == 'est')}
        if tid in NEED_EST and not st[tid]['est_n']:
            r.add('warn', '⑤분량', f'{tid}', '추정(est) 덩어리가 없음 — 추정은 est에만, 탭마다 하나')
        if est_share > EST_MAX:
            r.add('warn', '⑤분량', f'{tid}', f'추정 몫 {est_share:.0%} — 본문(p)보다 추정이 앞서지 않게({int(EST_MAX * 100)}% 안)')
        if tid == 'week':
            hs = [i for i, b in enumerate(bl) if b.get('t') == 'h']
            ws = [i for i, b in enumerate(bl) if b.get('t') == 'watch']
            if hs:
                end = next((i for i in ws if i > hs[0]), len(bl))
                col = sum(len(resolve(s, nums)) for b in bl[hs[0]:end] if b.get('t') in ('p', 'est') for _, s in block_texts(b))
                st[tid]['column'] = col
                judge('week.칼럼', col, LEN['week.column.thin' if thin else 'week.column'])
            else:
                r.add('warn', '⑤분량', 'week', '칼럼 소제목(h)이 없음 — 칼럼은 h 다음 p·est')
            pair = next((b for b in bl if b.get('t') == 'pair'), None)
            if pair:
                n = sum(len(resolve(s, nums)) for _, s in block_texts(pair))
                st[tid]['changed'] = n
                lo, hi = LEN['week.changed']
                if not (lo <= n <= hi):
                    r.add('warn', '⑤분량', 'week.달라진 것', f'{n}자 — {lo}~{hi}자')
                if len((pair.get('left') or {}).get('items') or []) != 4:
                    r.add('warn', '⑤분량', 'week.달라진 것', f"{len((pair.get('left') or {}).get('items') or [])}줄 — 4줄")
            box = next((b for b in bl if b.get('t') == 'box'), None)
            if box:
                n = sum(len(resolve(s, nums)) for _, s in block_texts(box))
                st[tid]['box'] = n
                lo, hi = LEN['week.box']
                if not (lo <= n <= hi):
                    r.add('warn', '⑤분량', 'week.숫자로 본 한 주', f'{n}자 — 약 260자')
        elif tid in ('depth', 'cross', 'study', 'ask'):
            judge(f'{tid}.본문', pe, LEN[tid])
        if tid == 'study':
            if not any(b.get('t') == 'table' for b in bl):
                r.add('warn', '⑤분량', 'study', '주요 회사 표(table)가 없음 — 회사 4~8곳')
            if not any(b.get('t') == 'flow' for b in bl):
                r.add('warn', '⑤분량', 'study', '돈이 흐르는 사슬(flow)이 없음')
            if not t.get('sub_ko'):
                r.add('warn', '①구조', 'study.sub_ko', '공부 탭에 업종 이름(sub_ko)이 없음 — 다음 고르기가 이 업종을 다시 고를 수 있음')
        # watch 행: 날짜·두 갈래
        for i, b in enumerate(bl):
            if b.get('t') != 'watch':
                continue
            for j, row in enumerate(b.get('rows') or []):
                w = f'{tid}.blocks[{i}].rows[{j}]'
                if not isinstance(row, dict) or not str(row.get('what') or '').strip():
                    r.add('fail', '⑤분량', w, 'watch 행 what 빈 칸')
                    continue
                when = str(row.get('when') or '')
                if not when.strip():
                    r.add('fail', '⑤분량', w, 'watch 행에 날짜(when)가 없음')
                elif not re.search(r'\d', when):
                    r.add('warn', '⑤분량', w, f"when '{when}' — 날짜(숫자)가 없음. 언제 판가름 나는지 날짜로")
                if not (str(row.get('if') or '').strip() and str(row.get('else') or '').strip()):
                    r.add('warn', '⑤분량', w, '두 갈래(if·else) 가운데 빈 칸')
    r.stats['length'] = st


# ⑥ 일간지 겹침
def check_overlap(doc, r, sat, eds=None):
    try:
        oc = _mod('overlap_check')
    except Exception as e:  # noqa: BLE001
        r.add('warn', '⑥일간지', 'overlap_check', f'못 읽음 {type(e).__name__}')
        return
    eds = eds if eds is not None else oc.week_editions(sat.isoformat())
    if not eds:
        r.add('warn', '⑥일간지', 'editions', '그 주 일간지 판이 없어 겹침을 못 잼')
        return
    braw, bsents = oc._brief(eds)
    b4 = set()
    for _, s, _, _ in bsents:
        w = re.findall(r'[0-9A-Za-z가-힣.%+\-]+', s)
        b4 |= {tuple(w[i:i + 4]) for i in range(len(w) - 3)}
    names = oc._names(doc)
    names |= {str(n.get('label') or '') for n in (doc.get('nums') or {}).values() if len(str(n.get('label') or '')) <= 12}
    names |= {nm for nm in call_dates() if len(nm) >= 2}   # 실적 레이더 회사 이름·티커(넷앱·크레도 등 — 기본 사전에 없는 회사)
    names.discard('')
    bp = oc._bpairs(braw, names)
    bnums = oc.numbers('\n'.join(t for _, t in braw))
    for e in eds:
        for n in (e.get('nums') or {}).values():
            k = oc._norm_num(n.get('v'), n.get('unit'))
            if k:
                bnums.add(k)
    nums = doc.get('nums') or {}
    st = {}
    for t in doc.get('tabs') or []:
        if not isinstance(t, dict) or t.get('id') not in ('week', 'depth', 'cross', 'core', 'next', 'calls', 'study', 'ask'):
            continue
        tid = t['id']
        n_s = n_ovl = n_pair = n_pair_hit = n_fresh = n_newnum = 0
        ex = []
        bl = t.get('blocks') or []
        hs = [i for i, b in enumerate(bl) if b.get('t') == 'h']
        for i, b in enumerate(bl):
            in_column = tid == 'week' and hs and i > hs[0] and b.get('t') in ('p', 'est')
            for kind, raw in block_texts(b, when=False):
                if kind in ('src', 'h', 'table'):
                    continue
                for s_raw in sentences(raw):
                    s = resolve(s_raw, nums)
                    if len(re.sub(r'\W', '', s)) < oc.MIN_CHARS:
                        continue
                    n_s += 1
                    w = re.findall(r'[0-9A-Za-z가-힣.%+\-]+', s)
                    g4 = [tuple(w[k:k + 4]) for k in range(len(w) - 3)]
                    share = (sum(1 for g in g4 if g in b4) / len(g4)) if g4 else 0.0
                    interp = not TOKEN_RE.search(s_raw)
                    counted = share > OVL_SENT and (tid != 'week' or not in_column or interp)
                    if counted:
                        n_ovl += 1
                        ex.append({'share': round(share, 2), 'sentence': s[:120]})
                    ns = oc.numbers(s)
                    if ns and not (ns & bnums):
                        n_newnum += 1   # 일간지 그 주 어디에도 없던 숫자만 든 문장 = 새 사실
                    prs = oc._pairs(s, names)
                    if prs:
                        n_pair += 1
                        if any(p in bp for p in prs):
                            n_pair_hit += 1
                        else:
                            n_fresh += 1
        rate = n_ovl / n_s if n_s else 0.0
        prate = n_pair_hit / n_pair if n_pair else 0.0
        st[tid] = {'sent': n_s, 'overlap': n_ovl, 'rate': round(rate, 3), 'pair_sent': n_pair, 'pair_in_brief': n_pair_hit,
                   'pair_rate': round(prate, 3), 'fresh_pairs': n_fresh, 'new_num_sent': n_newnum}
        for x in ex[:6]:
            r.add('warn', '⑥일간지', f'{tid}', f"4어절 겹침 {x['share']:.0%}: {x['sentence']}")
        if tid in ('week', 'depth', 'cross') and n_s >= 6 and rate >= OVL_TAB_FAIL:
            r.add('fail', '⑥일간지', tid, f'일간지와 겹친 문장 {rate:.0%} — 절반 이상이면 재탕')
        if n_pair >= 4 and prate >= PAIR_WARN:
            lvl = 'fail' if (tid in ('depth', 'cross') and prate >= PAIR_FAIL) else 'warn'
            r.add(lvl, '⑥일간지', tid, f'같은 회사+같은 숫자 문장 {n_pair_hit}/{n_pair}({prate:.0%})가 그 주 일간지에도 있음')
        if tid in ('depth', 'cross') and n_newnum < FRESH_MIN:
            r.add('warn', '⑥일간지', tid, f'그 주 일간지에 없던 숫자가 든 문장 {n_newnum}개 — 새 사실 {FRESH_MIN}개 이상')
    r.stats['overlap'] = {'editions': [e.get('edition') for e in eds], 'tabs': st}


# ⑦ 시점
def call_dates():
    h = jload(os.path.join(ROOT, 'radar', 'handoff.json'), {}) or {}
    out = defaultdict(set)
    for x in h.get('items') or []:
        if isinstance(x, dict) and x.get('call_date'):
            for nm in (x.get('ko'), x.get('t')):
                if nm:
                    out[nm].add(str(x['call_date'])[:10])
    return out


def check_time(doc, r, sat):
    a, b = week_range(doc, sat)
    nums = doc.get('nums') or {}
    calls = call_dates()
    base = dt.date.fromisoformat(str(doc.get('date'))[:10]) if doc.get('date') else sat
    n = 0
    for t in doc.get('tabs') or []:
        if not isinstance(t, dict):
            continue
        head = [{'t': 'p', 'text': str(t.get(k) or '')} for k in ('title', 'dek') if t.get(k)]
        for i, bk in [(-1, x) for x in head] + list(enumerate(t.get('blocks') or [])):
            for kind, raw in block_texts(bk):
                if kind == 'src':
                    continue
                for s_raw in sentences(raw):
                    if kind == 'watch':
                        continue
                    if not THIS_WEEK.search(s_raw):
                        continue
                    n += 1
                    where = f"{t.get('id')}.blocks[{i}]" if i >= 0 else f"{t.get('id')}.title·dek"
                    s = resolve(s_raw, nums)
                    ds = md_dates(s_raw, base)
                    out = [d for d in ds if not (a - dt.timedelta(days=1) <= d <= b + dt.timedelta(days=1))]
                    if ds and len(out) == len(ds):
                        r.add('warn', '⑦시점', where, f"'이번 주' 문장의 날짜 {', '.join(f'{d:%-m/%-d}' for d in out)}가 그 주({a:%-m/%-d}~{b:%-m/%-d}) 밖: {s[:90]}")
                    for k in TOKEN_RE.findall(s_raw):
                        asof = str((nums.get(k) or {}).get('asof') or '')[:10]
                        if re.match(r'\d{4}-\d{2}-\d{2}$', asof):
                            d = dt.date.fromisoformat(asof)
                            if d < a - dt.timedelta(days=3):
                                r.add('warn', '⑦시점', where, f"'이번 주' 문장의 숫자 {k} 기준일 {asof} — 그 주 앞(측정 기간을 따로 적는다)")
                            elif d > b + dt.timedelta(days=1):
                                r.add('warn', '⑦시점', where, f"'이번 주' 문장의 숫자 {k} 기준일 {asof} — 호 날짜 뒤(운영 시점 뒤 정보)")
                    if not [d for d in ds if a <= d <= b]:
                        for nm, cds in calls.items():
                            if len(nm) >= 2 and nm in s and cds and all(not (a <= dt.date.fromisoformat(c) <= b) for c in cds):
                                last = max(cds)
                                if dt.date.fromisoformat(last) >= a - dt.timedelta(days=45):
                                    r.add('warn', '⑦시점', where, f"'이번 주' 문장의 {nm} — 실적 발표일 {last}(그 주 밖). 이번 주 새 사건으로 쓰지 않는다: {s[:80]}")
    # watch 날짜가 호 날짜보다 앞
    try:
        wp = _mod('week_pack')
        for t in doc.get('tabs') or []:
            for i, bk in enumerate((t or {}).get('blocks') or []):
                if bk.get('t') != 'watch':
                    continue
                for j, row in enumerate(bk.get('rows') or []):
                    d = wp.parse_when((row or {}).get('when'), base)
                    if d and d < base:
                        r.add('warn', '⑦시점', f"{t.get('id')}.blocks[{i}].rows[{j}]", f"확인 날짜 {d} — 호 날짜({base}) 앞, 이미 지남")
    except Exception:  # noqa: BLE001
        pass
    r.stats['time'] = {'range': f'{a}~{b}', 'this_week_sentences': n}


# ⑧ 탭 사이
def check_cross_tab(doc, r, sat):
    where = defaultdict(set)
    for t in doc.get('tabs') or []:
        if isinstance(t, dict):
            for k in set(tab_tokens(t)):
                where[k].add(t.get('id'))
    dup = {k: sorted(v) for k, v in where.items() if len(v) >= 2}
    for k, v in sorted(dup.items()):
        lab = ((doc.get('nums') or {}).get(k) or {}).get('label') or ''
        r.add('warn', '⑧탭 사이', k, f"같은 숫자 키가 {'·'.join(v)}에 — {lab} (한쪽에서 빼거나 한쪽은 두 문장 안으로)")
    base = dt.date.fromisoformat(str(doc.get('date'))[:10]) if doc.get('date') else sat
    try:
        wp = _mod('week_pack')
        bydate = defaultdict(set)
        for t in doc.get('tabs') or []:
            for bk in (t or {}).get('blocks') or []:
                if bk.get('t') == 'watch':
                    for row in bk.get('rows') or []:
                        d = wp.parse_when((row or {}).get('when'), base)
                        if d:
                            bydate[d].add(t.get('id'))
        for d, tabs in sorted(bydate.items()):
            if len(tabs) >= 4:
                r.add('warn', '⑧탭 사이', str(d), f"같은 날짜 확인 거리가 {len(tabs)}탭({'·'.join(sorted(tabs))}) — 묻는 것이 다를 때만, 최대 셋")
    except Exception:  # noqa: BLE001
        pass
    r.stats['cross_tab'] = {'shared_keys': len(dup)}


def check(doc, sat=None, eds=None):
    """→ {'ok', 'fails', 'warns', 'notes', 'stats'}. sat(date 또는 'YYYY-MM-DD')가 없으면 원고 date."""
    r = R()
    if not isinstance(doc, dict):
        r.add('fail', '①구조', '원고', '원고 없음')
        return {'ok': False, 'fails': r.fails, 'warns': [], 'notes': [], 'stats': {}}
    if isinstance(sat, str):
        sat = dt.date.fromisoformat(sat)
    sat = sat or (dt.date.fromisoformat(str(doc.get('date'))[:10]) if re.match(r'\d{4}-\d{2}-\d{2}', str(doc.get('date') or '')) else dt.date.today())
    for fn in (check_structure, check_style, check_numbers):
        try:
            fn(doc, r)
        except Exception as e:  # noqa: BLE001
            r.add('fail', fn.__name__, '검사기', f'{type(e).__name__}: {e}'[:200])
    for fn in (check_keep, check_length, check_time, check_cross_tab):
        try:
            fn(doc, r, sat)
        except Exception as e:  # noqa: BLE001
            r.add('fail', fn.__name__, '검사기', f'{type(e).__name__}: {e}'[:200])
    try:
        check_overlap(doc, r, sat, eds)
    except Exception as e:  # noqa: BLE001
        r.add('warn', '⑥일간지', '검사기', f'{type(e).__name__}: {e}'[:200])
    rules = sorted({x['rule'] for x in r.fails + r.warns})
    r.stats['by_rule'] = {k: {'fail': sum(1 for x in r.fails if x['rule'] == k), 'warn': sum(1 for x in r.warns if x['rule'] == k)} for k in rules}
    return {'ok': not r.fails, 'fails': r.fails, 'warns': r.warns, 'notes': r.notes, 'stats': r.stats,
            'sat': sat.isoformat(), 'v': doc.get('v'), 'issue': doc.get('issue'), 'gate': 'gate_v3'}


def table(res):
    lines = [f"## 석코노미 v3 관문 — 제{res.get('issue')}호 {res.get('sat')} · {'통과' if res['ok'] else '실패'} "
             f"(실패 {len(res['fails'])} · 경고 {len(res['warns'])} · 알림 {len(res['notes'])})", '',
             '| 검사 | 실패 | 경고 |', '|---|---:|---:|']
    order = ['①구조', '②문장', '③숫자', '④keep', '⑤분량', '⑥일간지', '⑦시점', '⑧탭 사이']
    by = res['stats'].get('by_rule') or {}
    for k in order + [k for k in by if k not in order]:
        v = by.get(k, {'fail': 0, 'warn': 0})
        lines.append(f"| {k} | {v['fail']} | {v['warn']} |")
    if res['fails']:
        lines += ['', '**실패**'] + [f"- ✗ {x['rule']} `{x['where']}` — {x['why']}" for x in res['fails']]
    if res['warns']:
        lines += ['', '**경고**'] + [f"- · {x['rule']} `{x['where']}` — {x['why']}" for x in res['warns']]
    st = res['stats']
    if st.get('length'):
        lines += ['', '| 탭 | 본문(p) | 추정(est) | 추정 몫 | 독자 글 전체 |', '|---|---:|---:|---:|---:|']
        for tid, v in st['length'].items():
            lines.append(f"| {tid} | {v['p']:,} | {v['est']:,} | {v['est_share']:.0%} | {v['reader']:,} |")
    if (st.get('overlap') or {}).get('tabs'):
        lines += ['', '| 탭 | 문장 | 4어절 겹침 | 몫 | 이름+숫자 문장 | 일간지에도 | 새 숫자 문장 |', '|---|---:|---:|---:|---:|---:|---:|']
        for tid, v in st['overlap']['tabs'].items():
            lines.append(f"| {tid} | {v['sent']} | {v['overlap']} | {v['rate']:.0%} | {v['pair_sent']} | {v['pair_in_brief']} | {v['new_num_sent']} |")
    return '\n'.join(lines)


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    paths = [a for i, a in enumerate(A) if not a.startswith('--') and (i == 0 or A[i - 1] not in ('--sat', '--json'))]
    if not paths:
        print(__doc__)
        return 2
    doc = jload(paths[0])
    sat = A[A.index('--sat') + 1] if '--sat' in A else None
    res = check(doc, sat)
    res['src'] = os.path.relpath(os.path.abspath(paths[0]), ROOT)
    out = A[A.index('--json') + 1] if '--json' in A else os.path.join(ROOT, 'core', 'seokonomy', 'check', f"gate-{res['sat']}.json")
    if '--no-write' not in A:
        jsave(out, res)
    if '--quiet' in A:
        print(f"gate_v3 {res['sat']} · {'통과' if res['ok'] else '실패'} · 실패 {len(res['fails'])} · 경고 {len(res['warns'])}")
        for x in res['fails']:
            print(f"  ✗ {x['rule']} {x['where']} — {x['why']}")
    else:
        print(table(res))
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
