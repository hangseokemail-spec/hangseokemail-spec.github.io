#!/usr/bin/env python3
"""석스 브리프 검사 모음 (CONTRACT 9절, 2026-12-07 B 공정) — lock.py(C)가 import해서 부른다.

    import sys; sys.path.insert(0, '<허브>/core/brief/tools'); import checks
    r = checks.run(front, brief, mode='pre'|'lock', gist=None, min_off=3, ed='2026-12-08', asof='2026-12-04', rehearsal=False)
    r = {ok, fail:[{where,what,who}], warn:[…], fix:[…], checks:{nums,bare,missing,banned,off_axis,contra,street_diff,fringe,blind,ifthen,predict,preds_n,card_repeat}}
    brief3 = checks.rule_only_brief()                    # 판단이 끝내 없을 때(by '코드판') — 빈 국면 칸만, 문장 없음

2판(2026-12-09, 석스님 12/8 '모델 셋 폐지' D-hq-2026-12-08-1): 노출(exposure)·모델 셋 검사는 없앰. 새 칸 검사(review·ifthen·예측 수·
같은 카드 반복)는 모두 fix·warn — 08:30을 흔들지 않는다.
12/9 14:20 석스님 글 규칙은 rules.py(겹침·섹터·시기·2달·용어·확신) — run() 끝에서 부른다. 옛 판·대기판에 남은 exposure·todo는 lock.py가 잠글 때 걷어 낸다.

규칙(코드는 판단 문장을 쓰지 않는다):
- 사실 칸(hot[].fact·numrow)의 손 숫자·'[숫자 빠짐]'·남은 ⟦⟧ = 실패. 의미·반론·Brief 문장 칸은 경고.
- mode='pre'(08:05·08:12)는 막지 않는다 — '고칠 것'은 fail(잠금 때 막힐 것) + fix(고치면 좋은 것). ok는 fail이 없는가.
- mode='lock'(08:20)은 fail이 하나라도 있으면 ok=False. lock.py가 그때 무엇을 할지(그 줄 빼기·'빠짐' 표기)는 C 몫.
- 판정 문장이 끝내 없으면: Front는 쓴 만큼만, Brief는 rule_only_brief(빈 국면 칸 + by '코드판' + fallback) — 화면이 '판단 빠짐'을 붙인다.

    python3 core/brief/tools/checks.py <front.json> [<brief.json>] [--mode pre|lock] [--gist gist.json] [--min-off 3] [--ed …] [--asof …]
        (판 하나에 front·brief가 같이 있으면 파일 하나만) — 결과 JSON, 끝 코드 0 통과·1 실패
    python3 core/brief/tools/checks.py selftest
    python3 core/brief/tools/checks.py layout2 D/hot-1.json … [--ed 날짜]   # 12/15 새 칸 grid·short만(기자 자기 점검)

12/12 14:50 석스님 — 12/15 판부터 핫이슈 새 칸 grid·short(CONTRACT 3-1절)와 총평 길이 유지: layout2_check. 12/19 판까지 경고,
12/20 판부터 실패('고칠 것'), balance.json layout2_at로 바꿈. 논쟁(debate)·사건 확률 풀이(desk_reads.odds)는 12/15 판부터 경고.
12/12 15:58 석스님 — 지수 변경(core/data/index_changes.json, 그 판 기준 36시간)이 핫이슈 title·fact에 없으면 '지수 변경 빠짐'(index_check):
12/19 판까지 경고, 12/20 판부터 '고칠 것', balance.json index_at로 바꿈.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numfill  # noqa: E402
import sheet3  # noqa: E402 — 새 첫 장(layout 3)
import edrules  # noqa: E402 — 판 날짜별 유효 규칙 한 곳(core/brief/rules_by_date.json, 12/13 GPT 검토 6번)

AXES = ('ai', 'semi', 'cyber')
WINDOWS = ('macro', 'policy', 'geo', 'energy', 'consumer', 'bio', 'china', 'eujp')
VIEWS = ('up', 'keep', 'down', 'new', 'none')
MIN_OFF = 3
BY_OK = ('의장', '편집장 대체', '코드판', '규칙값')  # '규칙값'은 12/8 이전 옛 판 읽기용
IF_SERIES = ('spx', 'ndx', 'vix', 'us10y', 'hy', 'dxy', 'wti', 'gold', 'kospi')
IF_OPS = ('>=', '<=', '>', '<')
REVIEW_MAX = 2200
PREDS_WARN = 6      # 판 전체 예측이 이보다 많으면 경고('하루 5건 이하')
CLIM_PP = 0.10      # 평소 확률(base.clim)과 확신 차가 이 안쪽이면 경고
CARD_REPEAT = 4     # 같은 카드가 이보다 많은 칸에서 인용되면 경고('같은 이야기 반복')
ACT_RE = re.compile(r'매수|매도|비중')
TOKLEN = 6  # 의미 길이 셀 때 토큰·자리표 하나 = 6자
# 금지어(Front): 행동 권유·비중·목표가 숫자 — 사건 서술('장중 매수세')은 막지 않는다
BANNED_RE = re.compile(r'(매수|매도)\s?(권유|추천|하라|하세요|할 때|해야)|(사|팔)(라|세요)[.!\s]|비중\s?(확대|축소|을 늘|을 줄|조절)|목표가\s?[\$\d⟦{]|손절|물타기|몰빵')
# 블라인드(Front): 보유·모델 포트 낱말
BLIND_RE = re.compile(r'보유\s?(종목|비중|현황)|우리\s?(보유|포트|계좌)|내\s?(계좌|포트|보유)|계좌|모델\s?포트|Keel|Alpha|Spinnaker|노출\s?\d')
# 안내 문구(15절): 화면·원고에 '준비 중'류 쓰지 않음
NOTICE_RE = re.compile(r'준비\s?중|곧\s?(공개|제공)|업데이트\s?예정|추후\s?제공|잠시만')
PH_RE = numfill.PH_RE
TOK_RE = numfill.TOK_RE


def _f(where, what, who='front'):
    return {'where': where, 'what': what, 'who': who}


def split(doc):
    """판 겉봉·대기판 어느 쪽이든 → (front, brief)"""
    if not isinstance(doc, dict):
        return None, None
    if 'front' in doc or 'brief' in doc:
        return doc.get('front'), doc.get('brief')
    if 'hot' in doc or 'meaning' in doc:
        return doc, None
    if 'exposure' in doc or 'regime' in doc:
        return None, doc
    return None, None


def _walk(x, path, out):
    if isinstance(x, dict):
        for k, v in x.items():
            _walk(v, f'{path}.{k}' if path else k, out)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _walk(v, f'{path}[{i}]', out)
    elif isinstance(x, str):
        out.append((path, x))
    return out


def is_fact_path(path):
    return bool(re.search(r'hot\[\d+\]\.(fact|numrow|concl|body|table|chart)', path))


def nums_at_lock():
    """12/9 수치 코드화: 사실 칸 밖(의미·반론·Brief 글) 손 숫자·[숫자 빠짐]도 실패. 잠금(08:20)에서 막을지는
    core/brief/balance.json nums_at_lock: 'fail'(기본)·'warn' — 08:30을 지켜야 할 때 전략실이 바꾸는 스위치(사실 칸은 늘 실패)."""
    if NUMS_AT_LOCK:            # 시험용 고정값(selftest)
        return NUMS_AT_LOCK
    p = os.path.join(numfill.HUB, 'core', 'brief', 'balance.json')
    try:
        with open(p, encoding='utf-8') as f:
            v = json.load(f).get('nums_at_lock')
    except FileNotFoundError:
        v = None
    except (OSError, ValueError, AttributeError) as e:
        print(f'checks: balance.json 읽기 실패 — nums_at_lock을 fail로 봄 ({type(e).__name__})', file=sys.stderr)
        v = None
    v = str(v).strip().lower() if v is not None else None
    if v not in (None, 'fail', 'warn'):
        print(f'checks: balance.json nums_at_lock 값 {v!r}을 모름 — fail로 봄', file=sys.stderr)
    return 'warn' if v == 'warn' else 'fail'


NUMS_AT_LOCK = None


def _len(s):
    s = s if isinstance(s, str) else ' '.join(x for x in s or [] if isinstance(x, str))
    n = len(TOK_RE.sub('', PH_RE.sub('', s)))
    return n + TOKLEN * (len(TOK_RE.findall(s)) + len(PH_RE.findall(s)))


# ── 숫자 ──
def hand_numbers(front, brief=None):
    """→ (fail[(path, hits)], warn[(path, hits)]) — 사실 칸이면 fail. numrow label(이름 칸)은 빼고 tok만 본다."""
    fail, warn = [], []
    for part, d in (('front', front), ('brief', brief)):
        if not isinstance(d, dict):
            continue
        for path, s in _walk({k: v for k, v in d.items() if k not in ('preds', 'nums', 'checks', 'calendar') and not k.startswith('_')}, part, []):
            if re.search(r'\.(url|link_url|pid|by|id|card|cards|axis|thr|window|broker|grade|view|target_dir)$', path) or re.search(r'numrow\[\d+\]\.label$|\.ref\.p(\[\d+\])?$|\.cards\[\d+\]$|\.basis\[\d+\]$', path):   # 12/15 카드 id 목록(blog:…:숫자)은 손 숫자 아님 · 12/18 meaning.basis(기댄 카드 id)도
                continue
            if re.search(r'ifthen\[\d+\]\.value$', path):   # 조건판 문턱은 숫자 칸(계약 4절)
                continue
            hits = numfill.bare_numbers(s)
            m = re.search(r'ifthen\[(\d+)\]\.if$', path)
            if m and hits:   # 조건 글이 문턱 값(value 칸)을 되풀이한 것은 손 숫자가 아님
                try:
                    tv = float(((d.get('ifthen') or [])[int(m.group(1))] or {}).get('value'))
                    hits = [h for h in hits if abs(float(re.sub(r'[^\d.\-]', '', h.replace('−', '-')) or 'nan') - tv) > 1e-9]
                except (ValueError, TypeError, IndexError):
                    pass
            if hits:
                (fail if is_fact_path(path) else warn).append((path, hits))
    return fail, warn


STRAY_OK_RE = re.compile(r'\{\{\s*[A-Za-z]\w{0,15}\s*\}\}')   # 정상 자리표 {{n12}} {{m3}}
STRAY_RE = re.compile(r'\{\{|\}\}|(?<![A-Za-z0-9_])n\d{1,3}(?![A-Za-z0-9_])')   # 남은 중괄호·단독 n숫자


def leftovers(front, brief=None):
    """남은 ⟦⟧ 토큰·'[숫자 빠짐]' → (fail, warn). locked/공개 판 검사용(대기판엔 토큰이 정상)."""
    fail, warn = [], []
    for part, d in (('front', front), ('brief', brief)):
        if not isinstance(d, dict):
            continue
        for path, s in _walk({k: v for k, v in d.items() if not k.startswith('_')}, part, []):
            bad = TOK_RE.findall(s)
            miss = s.count(numfill.MISSING)
            # 12/11 외부 검수(O-seoks-외부검수 4) — 정상 {{nN}} 자리표를 뺀 뒤에도 남는 내부 표식(깨진 {{ }}·단독 n숫자)은 화면에 그대로 나간다
            rest = STRAY_OK_RE.sub('', s)
            stray = [m.group(0) for m in STRAY_RE.finditer(rest)]
            if bad or miss or stray:
                item = (path, (['⟦' + b + '⟧' for b in bad] + [numfill.MISSING] * miss + ['내부 표식 ' + x for x in stray]))
                (fail if is_fact_path(path) else warn).append(item)
    return fail, warn


def token_errors(front, brief, asof, cards=None):
    """대기판(pre)용: 토큰을 미리 풀어 보고 못 찾는 것 → (fail, warn). 실제 바꾸지 않음."""
    fail, warn = [], []
    idx = numfill.card_index(cards)
    live = numfill.pool_here()  # 풀 없는 자리(클라우드 예약)에서는 값 대신 모양·계열·풀 존재만
    for part, d in (('front', front), ('brief', brief)):
        if not isinstance(d, dict):
            continue
        for path, s in _walk({k: v for k, v in d.items() if not k.startswith('_')}, part, []):
            for t in TOK_RE.findall(s):
                if live or t.startswith('card:') and idx:
                    num, err = numfill.resolve(t, asof, idx)
                else:
                    err = numfill.lint_token(t)
                if err:
                    (fail if is_fact_path(path) else warn).append((path, [f'⟦{t}⟧ {err}']))
    return fail, warn


def rules_at_lock():
    """12/9 글 규칙 실패를 잠금(08:20)에서 막을지 — core/brief/balance.json rules_at_lock: 'fail'(기본)·'warn'"""
    try:
        v = json.load(open(os.path.join(numfill.HUB, 'core', 'brief', 'balance.json'), encoding='utf-8')).get('rules_at_lock')
    except (OSError, ValueError, AttributeError):
        v = None
    return 'warn' if v == 'warn' else 'fail'


# ── Front 모양·편협 방지 ──
def hot_shape(front):
    """→ (fail, fix) 모양 검사. fix는 고치면 좋은 것(의미 길이 등)."""
    fail, fix = [], []
    hot = front.get('hot') if isinstance(front, dict) else None
    if not isinstance(hot, list) or not 7 <= len(hot) <= 12:   # 12/8 12:25 석스님: 최소 7·최대 12, 우선순위대로
        fail.append(_f('front.hot', f'핫이슈는 7~12건(지금 {len(hot) if isinstance(hot, list) else 0})'))
        return fail, fix
    ranks = sorted(h.get('rank') for h in hot if isinstance(h.get('rank'), int))
    if ranks != list(range(1, len(hot) + 1)):
        fix.append(_f('front.hot[].rank', f'rank는 1~{len(hot)} 한 번씩'))
    for i, h in enumerate(hot):
        w = f'front.hot[{i}]'
        for k in ('title', 'fact', 'numrow', 'meaning', 'link', 'wrong_if', 'src'):
            if not h.get(k):
                fail.append(_f(f'{w}.{k}', f'{k} 빠짐'))
        ax = h.get('axis')
        if not isinstance(ax, list) or any(a not in AXES for a in ax):
            fail.append(_f(f'{w}.axis', 'axis는 [] 또는 ai·semi·cyber'))
            ax = []
        off = not ax
        if bool(h.get('off_axis')) != off:
            fix.append(_f(f'{w}.off_axis', f'off_axis는 axis가 비었으면 true(지금 {h.get("off_axis")})'))
        if off and h.get('window') not in WINDOWS:
            fix.append(_f(f'{w}.window', f'축 밖이면 창문 이름 필요: {WINDOWS}'))
        fact = h.get('fact')
        if isinstance(fact, list) and not 3 <= len(fact) <= 4:
            fix.append(_f(f'{w}.fact', f'사실은 3~4줄(지금 {len(fact)})'))
        nr = h.get('numrow') or []
        if not 2 <= len(nr) <= 4 or any(not TOK_RE.search(str(x.get('tok', ''))) and not PH_RE.search(str(x.get('tok', ''))) for x in nr if isinstance(x, dict)):
            fix.append(_f(f'{w}.numrow', '숫자 표는 2~4칸, 칸마다 토큰'))
        if h.get('meaning') and fact and _len(h['meaning']) <= _len(fact):
            fix.append(_f(f'{w}.meaning', f'의미가 사실보다 길어야 함({_len(h["meaning"])}≤{_len(fact)}자)'))
        c = h.get('conf')
        if c is not None and not (isinstance(c, (int, float)) and 0 <= c <= 100):
            fix.append(_f(f'{w}.conf', 'conf는 0~100'))
        if isinstance(h.get('research'), int) and h['research'] > 3:
            fix.append(_f(f'{w}.research', f'재조사 항목당 3회 넘음({h["research"]})'))
    if sum(h.get('research') or 0 for h in hot if isinstance(h.get('research'), int)) > 30:
        fix.append(_f('front.hot[].research', '재조사 판당 30회 넘음'))
    return fail, fix


def off_axis(front, min_off=MIN_OFF):
    hot = (front or {}).get('hot') or []
    n = sum(1 for h in hot if isinstance(h, dict) and not h.get('axis'))
    return n, n >= min_off


def street_check(front):
    """→ (fail, fix, n_diff)"""
    fail, fix = [], []
    st = (front or {}).get('street') or []   # 12/8 12:25 석스님: '증권가는 어떻게 보나'는 일간지에서 뺌(리포트 칸·주간지 몫) — 칸이 남아 있으면 모양만 본다
    diff = 0
    for i, s in enumerate(st):
        w = f'front.street[{i}]'
        for k in ('broker', 'title', 'thesis'):
            if not s.get(k):
                fix.append(_f(f'{w}.{k}', f'{k} 빠짐'))
        for k in ('view', 'target_dir'):
            if s.get(k) not in VIEWS:
                fix.append(_f(f'{w}.{k}', f'{k}는 {VIEWS}'))
        for k in ('tp_from', 'tp_to', 'target', 'target_price'):
            if s.get(k) not in (None, ''):
                fail.append(_f(f'{w}.{k}', '목표가 숫자는 공개 판에 싣지 않음(방향·변화율만)'))
        if s.get('same_as_us') is False:
            diff += 1
    return fail, fix, diff


def contra_check(front):
    c = (front or {}).get('contra') or {}
    out = []
    for k in ('text', 'would_show'):
        if not (c.get(k) or '').strip():
            out.append(_f(f'front.contra.{k}', f'반대로 보면 {k} 빠짐'))
    return out


def meaning_check(front):
    out = []
    m = (front or {}).get('meaning') or {}
    for k in ('line', 'why'):
        if not (m.get(k) or '').strip():
            out.append(_f(f'front.meaning.{k}', f'오늘의 의미 {k} 빠짐', 'judge'))
    ld = m.get('lead')   # 12/12 석스님: 세 칸 → 대장 업종 칸(meaning.lead{text,talk}). 옛 판의 axes는 그대로 통과
    if isinstance(ld, dict):
        if not isinstance(ld.get('text'), str) or not ld['text'].strip():
            out.append(_f('front.meaning.lead', '대장 업종 한 단락(text) 빠짐', 'judge'))
    elif edrules.get('lead_box', str((front or {}).get('ed') or (front or {}).get('edition') or '9999'), 'lead') == 'lead' and not m.get('axes'):
        out.append(_f('front.meaning.lead', '대장 업종 칸(lead{text,talk}) 빠짐 — 12/15 판부터', 'judge'))
    elif not isinstance(m.get('axes'), dict) or any(a not in m['axes'] for a in AXES):
        out.append(_f('front.meaning.lead', '대장 업종 칸(lead{text,talk}) 빠짐', 'judge'))
    if not isinstance(m.get('fork'), dict) or not (m['fork'].get('text') or '').strip():
        out.append(_f('front.meaning.fork', '내일 갈림길 빠짐', 'judge'))
    elif not str(m['fork'].get('pid') or '').strip() and \
            edrules.get('fork_pid', str((front or {}).get('ed') or (front or {}).get('edition') or '9999'), False):
        # 12/13 석스님 W50 확정 3: 갈림길은 채점되는 예고만 — 예측 번호(preds[].id) 없으면 잠금 막음(12/15 판부터)
        out.append(_f('front.meaning.fork.pid', '내일 갈림길 예측 번호(fork.pid) 빠짐 — 채점되는 예고만(12/15 판부터)', 'judge'))
    if m.get('stance') not in ('bull', 'bear', 'neutral'):
        out.append(_f('front.meaning.stance', 'stance는 bull·bear·neutral', 'judge'))
    s = (front or {}).get('summary') or ''
    if not s.strip():
        out.append(_f('front.summary', '가판대 한 문장 빠짐', 'judge'))
    elif s.rstrip().endswith(('…', '...')):
        out.append(_f('front.summary', '말줄임표로 끝내지 않음', 'judge'))
    return out


def banned(front):
    hits = []
    for path, s in _walk({k: v for k, v in (front or {}).items() if not k.startswith('_') and k not in ('nums', 'checks')}, 'front', []):
        if re.search(r'\.(url|link)$', path):
            continue
        for rx, why in ((BANNED_RE, '행동 권유·비중·목표가'), (NOTICE_RE, '안내 문구')):
            m = rx.search(s)
            if m:
                hits.append(_f(path, f'{why} 금지: "{m.group(0)}"'))
    return hits


def blind(front):
    if not isinstance(front, dict):
        return []
    out = []
    if 'exposure' in front:
        out.append(_f('front.exposure', 'Front에 노출 칸 금지(블라인드)'))
    for path, s in _walk({k: v for k, v in front.items() if not k.startswith('_') and k not in ('nums', 'checks', 'preds')}, 'front', []):
        m = BLIND_RE.search(s)
        if m:
            out.append(_f(path, f'블라인드 — 보유·모델 낱말: "{m.group(0)}"'))
    return out


def fringe_check(gist, brief):
    out = []
    fr = (gist or {}).get('fringe') if isinstance(gist, dict) else None
    if gist is not None and (not isinstance(fr, list) or len(fr) < 5):
        out.append(_f('gist.fringe', f'변방 5건(지금 {len(fr) if isinstance(fr, list) else 0})', 'digest'))
    seats = (brief or {}).get('seats') or []
    # 12/8 12:25 석스님: Brief의 분석가 자리·의장 총평은 화면에서 뺌 — 변방 자리는 D/r1-C.md 메모로 지키고 판 칸은 묻지 않는다
    return out


# ── Brief 새 칸(2판 — 모두 fix·warn) ──
def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _is_date(x):
    return isinstance(x, str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', x.strip()))


def review_check(brief):
    """review{title,parts[{h,body[]}]} — 12/8 12:25 총평 폐지(RUN-judge 0-0)라 칸이 있을 때만 모양을 본다. → (fix, warn)"""
    fix, warn = [], []
    rv = (brief or {}).get('review')
    if rv in (None, '', {}, []):
        return fix, warn
    if not isinstance(rv, dict) or not (rv.get('title') or '').strip() or not isinstance(rv.get('parts'), list) or not rv['parts']:
        fix.append(_f('brief.review', '총평 칸이 비었음 — 쓰지 않으면 칸을 빼기(title·parts[{h,body[]}])', 'judge'))
        return fix, warn
    n = 0
    for i, pt in enumerate(rv['parts']):
        if not isinstance(pt, dict) or not (pt.get('h') or '').strip() or not pt.get('body'):
            fix.append(_f(f'brief.review.parts[{i}]', 'h·body 빠짐', 'judge'))
            continue
        body = pt['body'] if isinstance(pt['body'], list) else [pt['body']]
        n += sum(_len(x) for x in body if isinstance(x, str))
    if n > REVIEW_MAX:
        warn.append(_f('brief.review', f'총평 {n}자 — {REVIEW_MAX:,}자 넘음', 'judge'))
    return fix, warn


def ifthen_check(brief):
    """ifthen[] — 3개 미만·반증 2개 미만·줄 모양 = fix, then에 매수·매도·비중 = 금지어(banned, fail 아닌 fix). → (fix, banned)"""
    fix, ban = [], []
    it = (brief or {}).get('ifthen')
    if not isinstance(it, list) or len(it) < 3:
        fix.append(_f('brief.ifthen', f'조건판 3줄 이상(지금 {len(it) if isinstance(it, list) else 0})', 'judge'))
        it = it if isinstance(it, list) else []
    if it and sum(1 for x in it if isinstance(x, dict) and x.get('kind') == 'falsify') < 2:
        fix.append(_f('brief.ifthen', '반증 줄(kind:falsify) 2개 이상', 'judge'))
    for i, x in enumerate(it):
        w = f'brief.ifthen[{i}]'
        if not isinstance(x, dict):
            fix.append(_f(w, '줄 모양이 아님', 'judge'))
            continue
        bad = []
        if x.get('kind') not in ('watch', 'falsify'):
            bad.append('kind는 watch·falsify')
        if x.get('series') not in IF_SERIES:
            bad.append(f'series는 {"·".join(IF_SERIES)}')
        if x.get('op') not in IF_OPS:
            bad.append('op는 >= <= > <')
        if _num(x.get('value')) is None:
            bad.append('value는 숫자')
        if not _is_date(x.get('by')):
            bad.append('by는 YYYY-MM-DD')
        # 12/11 외부 검수: 시작 사건이 있는 조건은 from 날짜 칸 — 없으면 판 기준일 다음 날부터 세서 사건 전 값으로 발동할 수 있다
        if x.get('from') not in (None, '') and not _is_date(x.get('from')):
            bad.append('from은 YYYY-MM-DD')
        elif not x.get('from') and re.search(r'(실적|발표|회의|FOMC|CPI|점도표|만기)[^.]{0,12}(뒤|후|이후|지나)', x.get('if') or ''):
            bad.append('if에 시작 사건(○○ 뒤)이 있으면 from 날짜 칸 필요')
        if _is_date(x.get('from')) and _is_date(x.get('by')) and str(x['from']) > str(x['by']):
            bad.append('from이 by보다 늦음')
        for k in ('if', 'then'):
            if not (x.get(k) or '').strip():
                bad.append(f'{k} 빠짐')
        if bad:
            fix.append(_f(w, ' / '.join(bad), 'judge'))
        m = ACT_RE.search(x.get('then') or '')
        if m:
            ban.append(_f(f'{w}.then', f'조건판 then에 행동 낱말 금지: "{m.group(0)}"', 'judge'))
    return fix, ban


def card_repeat(front, brief):
    """같은 카드 id가 몇 칸(맨 위 칸 하나 = hot[i]·meaning·brief.signals[i] …)에서 인용되나 → warn 목록"""
    seen = {}
    for part, d in (('front', front), ('brief', brief)):
        if not isinstance(d, dict):
            continue
        for path, s in _walk({k: v for k, v in d.items() if not k.startswith('_') and k not in ('nums', 'checks', 'preds')}, part, []):
            m = re.match(r'([^.\[]+\.[^.\[]+(?:\[\d+\])?)', path)
            slot = m.group(1) if m else path
            ids = set()
            for t in TOK_RE.findall(s):
                if t.startswith('card:'):
                    ids.add(re.split(r'[#|]', t, maxsplit=1)[0])
            if re.search(r'\.(card|cards)(\[\d+\])?$', path) and s.startswith('card:'):
                ids.add(re.split(r'[#|]', s, maxsplit=1)[0])
            for c in ids:
                seen.setdefault(c, set()).add(slot)
    return [_f('cards', f'같은 카드 {c}가 {len(v)}칸에서 인용 — 같은 이야기 반복({", ".join(sorted(v)[:6])})')
            for c, v in sorted(seen.items()) if len(v) > CARD_REPEAT]


def rule_only_brief(today=None, regime_pctile=None):
    """판단이 끝내 없을 때의 Brief — 문장은 쓰지 않는다(by '코드판', 화면이 '판단 빠짐' 표기). 12/8 모델 셋 폐지로 노출 숫자도 없음."""
    return {'regime': {'name': '', 'pctile': regime_pctile, 'why': ''}, 'by': '코드판', 'fallback': True}


# ── 예측 ──
def predict_check(front, brief, ed=None, asof=None, rehearsal=None):
    import predict
    bad = []
    for part, d in (('front', front), ('brief', brief)):
        for i, ln in enumerate((d or {}).get('preds') or []):
            ok, errs, _ = predict.check_line(ln, ed=ed, asof=asof, rehearsal=rehearsal, with_base=False)
            if not ok:
                bad.append(_f(f'{part}.preds[{i}]', ' / '.join(errs), 'judge' if part == 'brief' else 'front'))
    fork = ((front or {}).get('meaning') or {}).get('fork') or {}
    ids = {p.get('id') for d in (front, brief) for p in ((d or {}).get('preds') or []) if isinstance(p, dict)}
    if fork.get('pid') and fork['pid'] not in ids:
        bad.append(_f('front.meaning.fork.pid', f'갈림길 예측 id가 preds에 없음: {fork["pid"]}', 'judge'))
    return bad


def preds_load(front, brief, asof=None):
    """예측 수·평소 확률 → warn 목록(판 전체 6건 넘음 · base.clim과 확신 차 10%p 안쪽 · persist:true)."""
    import predict
    out = []
    lines = [(part, i, p) for part, d in (('front', front), ('brief', brief)) for i, p in enumerate((d or {}).get('preds') or []) if isinstance(p, dict)]
    if len(lines) > PREDS_WARN:
        out.append(_f('preds', f'예측 {len(lines)}건 — 하루 5건 이하(판 전체)', 'judge'))
    for part, i, p in lines:
        base = p.get('base') if isinstance(p.get('base'), dict) else None
        if base is None and asof:
            try:
                ok, _, l2 = predict.check_line(json.loads(json.dumps(p)), asof=asof, with_base=True)
                base = (l2 or {}).get('base') if ok else None
            except Exception:  # noqa: BLE001 — 풀 없는 자리에서는 base 없이
                base = None
        if not isinstance(base, dict):
            continue
        w = f'{part}.preds[{i}]'
        if base.get('persist') is True:
            out.append(_f(w, '이미 참인 예측(persist:true) — 맞히기 쉬운 줄', 'judge'))
        c, cl = _num(p.get('confidence')), _num(base.get('clim'))
        if c is not None and cl is not None and abs((c if c <= 1 else c / 100) - cl) < CLIM_PP:
            out.append(_f(w, f'확신과 평소 확률(clim {cl})이 10%p 안쪽 — 새 정보가 없는 줄', 'judge'))
    return out


# ── 한 번에 ──
def _etf_bad(e):
    """그날 보유를 못 받은 ETF — 하루 늦은 원천(late) 또는 비교 자료 없음(cmp가 ok가 아님, 새로 상장한 첫날은 뺌)"""
    return 'late' if e.get('late') else ('nocmp' if e.get('cmp') not in (None, 'ok') and not e.get('new') else '')


def etf_check(root=None):
    """12/10 석스님 6번 'Active ETF 49/53 — 비면 잠금 전 검사가 고칠 것으로'. core/etf/board.json에서 그날 보유를 못 받은 ETF를
    집·원천·기준일·며칠째(core/etf/hist를 거꾸로, 오늘 판 포함)와 함께 → [(where, what)]. 판을 막지는 않는다(잠금에선 경고)."""
    root = root or os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    try:
        with open(os.path.join(root, 'core', 'etf', 'board.json'), encoding='utf-8') as fh:
            b = json.load(fh)
    except (OSError, ValueError):
        return [('etf', 'Active ETF 판(core/etf/board.json)을 못 읽음')]
    etfs = b.get('etfs') or []
    n, ok = b.get('n_etfs') or len(etfs), b.get('n_same_day')
    if not n:
        return [('etf', 'Active ETF 판에 ETF가 하나도 없음')]
    bad = [(e, _etf_bad(e)) for e in etfs if _etf_bad(e)]
    out = []
    if ok is None:
        out.append(('etf', f'Active ETF 그날 보유 수(n_same_day)가 판에 없음 — 집계 미확인({n}개)'))
    elif ok < n or bad:
        nl, nc = sum(1 for _, k in bad if k == 'late'), sum(1 for _, k in bad if k == 'nocmp')
        out.append(('etf', f'Active ETF 그날 보유 {ok}/{n}' + (f' — 하루 늦은 원천 {nl}곳' if nl else '') + (f' · 비교 자료 없음 {nc}곳' if nc else '')))
    if not bad:
        return out
    hist = []   # (날짜, {코드: 판정}) — 오늘 판보다 앞선 것만, 최신부터
    hd = os.path.join(root, 'core', 'etf', 'hist')
    try:
        names = sorted((x for x in os.listdir(hd) if re.fullmatch(r'\d{4}-\d{2}-\d{2}\.json', x)), reverse=True)
    except OSError:
        names = []
    today = str(b.get('updated') or '')[:10]
    for f in names[:20]:
        if today and f[:10] >= today:
            continue
        try:
            with open(os.path.join(hd, f), encoding='utf-8') as fh:
                hist.append({e.get('code'): _etf_bad(e) for e in (json.load(fh).get('etfs') or [])})
        except (OSError, ValueError):
            hist.append(None)   # 못 읽은 판에서 연속 집계를 끝낸다
    for e, k in bad:
        c, d = e.get('code'), 1
        for h in hist:
            if not h or h.get(c) != k:
                break
            d += 1
        out.append(('etf.' + str(c), f"{e.get('name')}({e.get('house')}) " + ('원천 ' + str(e.get('src')) + ' · 기준 ' + str(e.get('asof')) if k == 'late' else '비교 자료 없음')
                    + (f' · {d}일째' if d >= 2 else '') + ' — 운용사 홈페이지 원천(etf-tracker sources.py) 점검'))
    return out


def chart_check(root=None, tol=0.3):
    """12/10 석스님 'OKTA −6.7%인데 그림은 횡보' — Chart 탭 카드(매수 TOP10·매도 TOP10)마다 화면(brief/chart.js series·cardSvg)과
    같은 식으로 그림 줄을 만들어 ① 마지막 구간 변화율 = 카드 숫자(±tol %p) ② 종목 그림 파일(chart/data/h) 있음 ③ 주봉 끝이 판정일
    10일 안 ④ 어제 종가가 주봉 끝과 30% 넘게 어긋나지 않음(다른 종목·분할 의심)을 본다 → [(where, what)]. 판은 막지 않는다."""
    root = root or os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    d = os.path.join(root, 'chart', 'data')
    try:
        t10 = json.load(open(os.path.join(d, 'top10.json'), encoding='utf-8'))
        ix = json.load(open(os.path.join(d, 'index.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return [('chart', 'Chart 자료(chart/data/top10.json·index.json)를 못 읽음')]
    import datetime as _dt
    asof = t10.get('asof') or ix.get('asof') or ''
    by = {z.get('t'): z for z in t10.get('pool') or []}
    il = {x.get('t'): x for x in ix.get('list') or []}
    buy = [by[t] for t in t10.get('picks_close') or [] if t in by]
    if len(buy) < 10:
        rest = sorted((z for z in by.values() if z not in buy), key=lambda z: ((z.get('tier') == 'cand'), -(z.get('pct') or 0)))
        buy += rest
    sell_v = ('손절', '매도', '분할매도')   # brief/chart.js SELL과 같게
    sells = [x for x in il.values() if x.get('v') in sell_v and x.get('pr') is not None]
    out = []
    if t10.get('asof') and ix.get('asof') and str(t10['asof'])[:10] != str(ix['asof'])[:10]:   # 매수 종가(top10)와 하루 변화율(index) 기준일이 다르면 그림·숫자가 다른 날
        out.append(('chart', f"Chart 기준일 어긋남 — top10 {t10['asof']} · index {ix['asof']}(매수 카드 종가와 하루 변화율이 다른 날)"))
    cards = [('buy', z.get('t'), z.get('close')) for z in buy[:10]] + [('sell', x.get('t'), x.get('pr')) for x in sells[:10]]
    for kind, t, now in cards:
        d1 = (il.get(t) or {}).get('c')
        where = f'chart.{kind}.{t}'
        try:
            h = json.load(open(os.path.join(d, 'h', f'{t}.json'), encoding='utf-8'))
        except (OSError, ValueError):
            out.append((where, f'{t} 그림 파일(chart/data/h/{t}.json) 없음 — 카드에 그래프가 안 그려짐'))
            continue
        w = h.get('w') or {}
        T, C = w.get('t') or [], w.get('c') or []
        keep = [(T[i] if i < len(T) else '', v) for i, v in enumerate(C) if v is not None and (not asof or i >= len(T) or T[i] < asof)]
        if not keep:
            out.append((where, f'{t} 주봉이 비었음'))
            continue
        if now is None or d1 is None:
            out.append((where, f'{t} 카드 숫자(종가·하루 변화율) 빠짐 — 그림 마지막 구간을 못 맞춤'))
            continue
        prev = now / (1 + d1 / 100)
        seg = (now / prev - 1) * 100
        if abs(seg - d1) > tol:
            out.append((where, f'{t} 그림 마지막 구간 {seg:+.1f}% ≠ 카드 {d1:+.1f}%'))
        lt, lc = keep[-1]
        try:
            gap = (_dt.date.fromisoformat(asof) - _dt.date.fromisoformat(lt)).days
        except ValueError:
            gap = 0
        if gap > 10:
            out.append((where, f'{t} 주봉 끝 {lt}가 판정일 {asof}보다 {gap}일 늦음 — 그림에 최근 주가 빠짐(Picker h 파일 갱신 점검)'))
        if lc and abs(prev / lc - 1) > 0.30:
            out.append((where, f'{t} 어제 종가 {prev:.2f}가 주봉 끝 {lc:.2f}와 {abs(prev / lc - 1) * 100:.0f}% 어긋남 — 다른 종목 값·분할 의심'))
    out += dd_check(root, [t for _, t, _ in cards])
    return out


def dd_check(root, cards):
    """12/10 석스님 낙폭 표시(일감 20261210-1102) — core/data/drawdown.json ① asof = 풀 일봉 날짜(core/data/prices/status.json)
    ② 카드 종목마다 값 있음 ③ 카드 '고점 −x%'(dd52) = 물속 그래프 마지막 값(dd_w 끝) → [(where, what)]."""
    try:
        D = json.load(open(os.path.join(root, 'core', 'data', 'drawdown.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return [('chart.dd', '낙폭 자료(core/data/drawdown.json) 없음 — 서버 잡 drawdown(core/data/drawdown.py) 로그 점검, 급하면 kick/drawdown.txt')]
    out = []
    da = (D.get('_meta') or {}).get('asof')
    try:
        pa = ((json.load(open(os.path.join(root, 'core', 'data', 'prices', 'status.json'), encoding='utf-8')).get('daily') or {}).get('us') or {}).get('asof')
    except (OSError, ValueError):
        pa = None
    if pa and da != pa:
        out.append(('chart.dd', f'낙폭 기준일 {da} ≠ 풀 일봉 {pa} — drawdown 잡을 다시(kick/drawdown.txt)'))
    for t in cards:
        x = D.get(t)
        if not x:
            out.append((f'chart.dd.{t}', f'{t} 낙폭 값 없음 — 카드에 고점 대비 칸이 비고 물속 그래프가 안 그려짐'))
            continue
        w = x.get('dd_w') or []
        if not w or x.get('dd52') is None or abs(w[-1] - x['dd52']) > 0.05:
            out.append((f'chart.dd.{t}', f"{t} 카드 고점 대비 {x.get('dd52')}% ≠ 그림 마지막 {w[-1] if w else '없음'}%"))
        if da and x.get('asof') and x['asof'] < da:
            out.append((f'chart.dd.{t}', f"{t} 낙폭 일봉 끝 {x['asof']} < 기준일 {da}(묵음)"))
    return out


def figure_check(ed=None, asof=None):
    """12/10 석스님 11:35 '다른 것도 다 코드로 점검' — 브리프 모든 그림(숫자 칸·팝업·Desk 카드·사건 확률·보조판·풍향계·경고등·
    시장 체력·섹터·Picker 캔들)의 그림 끝 값·기간 변화 = 적힌 숫자, 기준일 같음, 빈 점 없음(figure_check.py) → [(where, what)].
    Chart 카드 20장은 chart_check가 따로 보므로 뺀다."""
    import figure_check as FC
    return [(w, t) for w, t in FC.bad_lines(FC.run(ed, asof, with_cards=False)) if not w.startswith('fig.Chart 매수')]


def lens_check(ed=None, root=None):
    """12/10 석스님 '렌즈가 어제 판 그대로' — 공개 Lens(core/brief/lens/latest.json) 날짜가 판 날짜가 아니면 → [(where, what)]."""
    root = root or os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    if not ed:
        return []
    try:
        L = json.load(open(os.path.join(root, 'core', 'brief', 'lens', 'latest.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return [('lens', 'Lens(core/brief/lens/latest.json)를 못 읽음')]
    out = []
    if L.get('date') != ed:
        out.append(('lens', f"Lens 날짜 {L.get('date')} ≠ 오늘 판 {ed} — 서버 report-lens(lens.py) 로그 점검, 급하면 kick/report-lens.txt"))
    try:   # 12/12 석스님 '오늘의 묶음 왜 업데이트 안 되지' — 묶음(또는 산업 리포트 대체 칸)도 오늘 날짜여야
        B = json.load(open(os.path.join(root, 'core', 'brief', 'lens', 'bundle.json'), encoding='utf-8'))
        if B.get('date') != ed and B.get('checked') == ed:   # 12/19: 낼 새 카드 없음을 lens.py가 오늘 확인함 → 실패 아님(경고 따로)
            pass
        elif B.get('date') != ed:
            out.append(('lens.bundle', f"Lens 오늘의 묶음 날짜 {B.get('date')} ≠ 오늘 판 {ed} — lens.py write_bundle/write_alt 점검, kick/report-lens.txt"))
    except (OSError, ValueError):
        out.append(('lens.bundle', 'Lens 묶음(core/brief/lens/bundle.json)을 못 읽음'))
    return out


# ── 12/15 판부터 새 형식(layout 2) — 핫이슈 격자 칸 grid·짧은 상세 short, 총평 길이 (석스님 12/12 14:50, CONTRACT 3-1절) ──
LAYOUT2_FROM = edrules.since('no_debate') or '2026-12-15'     # 날짜 원본 rules_by_date.json — 이 판부터 판 겉봉 "layout": 2, 논쟁·사건 확률 풀이를 쓰지 않음
LAYOUT2_STRICT = '2026-12-20'   # (참고용 — 세기는 rules_by_date.json layout2_level·index_level)  계획서 8절 — 12/19 뒤 판부터 grid·short 검사를 경고 → 실패('고칠 것')로. balance.json layout2_at으로 바꿈
# 12/12 15:54 석스님 2차: 격자 핵심 2~3줄(130자 안), 상세 500~700자
GRID_MAX = {'title': 30, 'big_label': 24, 'one': 130}
SHORT_MAX = {'core': 90, 'line': 150, 'caution': 120, 'next': 150}
SHORT_TARGET, SHORT_CAP = 600, 750   # 목표 500~700자, 750 넘으면 문제
DIRS = ('up', 'down', 'mix', 'flat')
WHY_KEEP = 0.9                  # 총평(meaning.why)이 최근 5판 중앙값의 90% 미만이면 경고(석스님 '10% 넘게 줄이지 않는다')
REF_P_RE = re.compile(r'^(fact|meaning)(?::(\d+))?$|^(wrong_if|link)$')   # 자리 번호는 0부터(화면 brief/hot.js paraOf와 같음), 번호 없으면 칸 전체
CHG_MEASURES = ('d1', 'd5', 'd20', 'ytd')


def layout2_level(ed):
    """grid·short 검사의 세기 — balance.json layout2_at('warn'·'fail')이 있으면 그것, 없으면 판 날짜(12/20 판부터 fail)."""
    v = edrules.get('layout2_level', str(ed or '')[:10] or '0000', 'warn')   # balance.json layout2_at이 먼저(rules_by_date override)
    return v if v in ('warn', 'fail') else 'warn'


def _toks(s):
    """글 속 숫자 자리 → 정규화 집합: 쓰는 글 ⟦body⟧ → 'T:body', 잠근 판 {{nN}} → 'nN'. {{series:…}}도 ⟦⟧로 본다."""
    out = []
    for x in (s if isinstance(s, list) else [s]):
        if not isinstance(x, str):
            continue
        x = numfill.series_to_tok(x)
        out += ['T:' + b for b in TOK_RE.findall(x)] + ['n' + n for n in PH_RE.findall(x)]
    return out


def _only_tok(s):
    """칸 값 전체가 숫자 자리 하나인가 → 정규화 토큰 또는 None"""
    if not isinstance(s, str):
        return None
    s2 = numfill.series_to_tok(s.strip())
    m = TOK_RE.fullmatch(s2)
    if m:
        return 'T:' + m.group(1)
    m = PH_RE.fullmatch(s2)
    return 'n' + m.group(1) if m else None


def _show(x):
    return ('⟦' + x[2:] + '⟧') if x.startswith('T:') else '{{' + x + '}}'


def _paras(t):
    return [p for p in re.split(r'\n\s*\n', t or '') if p.strip()]


def _why_median(ed, n=5):
    """판 날짜 앞 공개 판 n개의 meaning.why 길이(토큰 6자) 중앙값 → (중앙값, [길이…]) 또는 (None, [])"""
    import glob
    lens = []
    d = os.path.join(numfill.HUB, 'core', 'brief', 'editions')
    for p in sorted(glob.glob(os.path.join(d, '20??-??-??.json'))):
        if ed and os.path.basename(p)[:10] >= str(ed)[:10]:
            continue
        try:
            w = ((json.load(open(p, encoding='utf-8')).get('front') or {}).get('meaning') or {}).get('why')
        except (OSError, ValueError):
            continue
        if isinstance(w, str) and w.strip():
            lens.append(_len(w))
    lens = lens[-n:]
    if not lens:
        return None, []
    s = sorted(lens)
    k = len(s) // 2
    return (s[k] if len(s) % 2 else (s[k - 1] + s[k]) / 2), lens


def layout2_check(front, ed=None, nums=None):
    """→ (issues[(where, what)], notes[(where, what)], checks{}) — issues는 grid·short 모양·상한·토큰·중복·ref·dir(세기는 layout2_level),
    notes는 늘 경고(총평 길이·12/15부터 쓰지 않는 칸·목표 길이 넘김). 옛 칸(fact·meaning·wrong_if·link·src)은 그대로 검사되고 여기선 읽기만."""
    issues, notes = [], []
    f = front if isinstance(front, dict) else {}
    hot = [h for h in (f.get('hot') or []) if isinstance(h, dict)]
    nums = nums or {}
    ch = {'hot': len(hot), 'grid': 0, 'short': 0, 'short_len': [], 'level': layout2_level(ed)}
    bigs = {}
    for i, h in enumerate(hot):
        w = f'front.hot[{i}]'
        fact = h.get('fact') if isinstance(h.get('fact'), list) else ([h['fact']] if isinstance(h.get('fact'), str) else [])
        paras = _paras(h.get('meaning') if isinstance(h.get('meaning'), str) else '')
        text_toks = set(_toks(fact) + _toks(h.get('meaning')) + _toks(h.get('wrong_if')) + _toks(h.get('link')))
        row_toks = set(_toks([c.get('tok') for c in h.get('numrow') or [] if isinstance(c, dict)]))
        src_n = len(h.get('src') or []) if isinstance(h.get('src'), list) else 0
        # 격자 칸
        g = h.get('grid')
        if g is None:
            issues.append((f'{w}.grid', '격자 칸 grid 빠짐(12/15 판부터 — 화면은 옛 칸으로 대신 그림)'))
        elif not isinstance(g, dict):
            issues.append((f'{w}.grid', 'grid는 {title,big,big_label,one,dir}'))
        else:
            bad0 = len(issues)
            listed = i >= 8   # 12/12 15:58 석스님: 격자는 8건, 9~12위는 제목만 나열 — 큰 숫자·라벨은 없어도 됨
            for k, mx in GRID_MAX.items():
                v = g.get(k)
                if not isinstance(v, str) or not v.strip():
                    if not (listed and k == 'big_label'):
                        issues.append((f'{w}.grid.{k}', f'{k} 빠짐'))
                elif _len(v) > mx:
                    issues.append((f'{w}.grid.{k}', f'{k} {_len(v)}자 > {mx}자'))
            bt = _only_tok(g.get('big'))
            if not bt and listed and not g.get('big'):
                pass
            elif not bt:
                issues.append((f'{w}.grid.big', '큰 숫자는 숫자 자리 하나만(⟦…⟧ 또는 {{nN}}, 글·단위 없이)'))
            else:
                if bt not in text_toks | row_toks:
                    issues.append((f'{w}.grid.big', f'큰 숫자 {g.get("big")}가 이 건 원래 글(fact·meaning·wrong_if·link·numrow)에 없음'))
                bigs.setdefault(bt, []).append(i)
            d = g.get('dir')
            if d not in DIRS:
                issues.append((f'{w}.grid.dir', f'dir는 {"·".join(DIRS)}'))
            elif bt and bt.startswith('n') and d in ('up', 'down'):
                n = nums.get(bt) or {}
                parts = str(n.get('tok') or '').split('|')
                ms = parts[1] if len(parts) > 1 else ''
                try:
                    v = float(n.get('v'))
                except (TypeError, ValueError):
                    v = None
                if v is not None and (ms in CHG_MEASURES or 'chg' in ms) and ((d == 'up' and v < 0) or (d == 'down' and v > 0)):
                    issues.append((f'{w}.grid.dir', f'dir {d}인데 큰 숫자 {bt} 값 {v:+g}({ms}) — 부호가 반대'))
            if len(issues) == bad0:
                ch['grid'] += 1
        # 짧은 상세
        s = h.get('short')
        if s is None:
            issues.append((f'{w}.short', '짧은 상세 short 빠짐(12/15 판부터 — 화면은 옛 칸으로 대신 그림)'))
            continue
        if not isinstance(s, dict):
            issues.append((f'{w}.short', 'short는 {core,lines[2~3],caution,next}'))
            continue
        bad0 = len(issues)

        def ref_ok(r, where, need_src):
            if not isinstance(r, dict):
                issues.append((where, 'ref {p, s[]} 빠짐'))
                return
            ps = r.get('p') if isinstance(r.get('p'), list) else [r.get('p')]
            if not ps or any(not isinstance(p, str) or not p.strip() for p in ps):
                issues.append((where + '.p', f'ref.p {r.get("p")!r} — "fact:i"·"meaning:i"·"wrong_if"·"link"(여럿이면 목록)'))
                ps = []
            for p in ps:
                m = REF_P_RE.match(p.strip())
                if not m:
                    issues.append((where + '.p', f'ref.p {p!r} — "fact:i"·"meaning:i"·"wrong_if"·"link"'))
                elif m.group(1) == 'fact' and m.group(2) is not None and int(m.group(2)) >= len(fact):
                    issues.append((where + '.p', f'{p} — fact는 0~{len(fact) - 1}(0부터)'))
                elif m.group(1) == 'meaning' and m.group(2) is not None and int(m.group(2)) >= len(paras):
                    issues.append((where + '.p', f'{p} — meaning 문단(빈 줄로 나눔)은 0~{len(paras) - 1}(0부터)'))
                elif m.group(3) and not str(h.get(m.group(3)) or '').strip():
                    issues.append((where + '.p', f'{p} — 이 건에 {m.group(3)} 글이 없음'))
            ss = r.get('s')
            if ss is None:
                ss = []
            if not isinstance(ss, list) or any(not isinstance(x, int) or isinstance(x, bool) or not 0 <= x < src_n for x in ss):
                issues.append((where + '.s', f'ref.s {ss} — src 자리 번호(0~{src_n - 1}) 목록'))
            elif need_src and not ss and any(isinstance(p, str) and p.strip().startswith('fact') for p in ps):
                issues.append((where + '.s', '사실(fact)을 가리키는 근거 줄인데 출처 번호(s) 없음'))

        total = 0
        v = s.get('core')
        if not isinstance(v, str) or not v.strip():
            issues.append((f'{w}.short.core', '핵심 메시지 core 빠짐'))
        else:
            total += _len(v)
            if _len(v) > SHORT_MAX['core']:
                issues.append((f'{w}.short.core', f'core {_len(v)}자 > {SHORT_MAX["core"]}자'))
        lines = s.get('lines')
        if not isinstance(lines, list) or not 2 <= len(lines) <= 3:
            issues.append((f'{w}.short.lines', f'근거 줄은 2~3개(지금 {len(lines) if isinstance(lines, list) else 0})'))
            lines = lines if isinstance(lines, list) else []
        for j, ln in enumerate(lines):
            lw = f'{w}.short.lines[{j}]'
            t = ln.get('t') if isinstance(ln, dict) else None
            if not isinstance(t, str) or not t.strip():
                issues.append((lw + '.t', '근거 줄 글(t) 빠짐'))
            else:
                total += _len(t)
                if _len(t) > SHORT_MAX['line']:
                    issues.append((lw + '.t', f'근거 줄 {_len(t)}자 > {SHORT_MAX["line"]}자'))
            ref_ok(ln.get('ref') if isinstance(ln, dict) else None, lw + '.ref', True)
        for k in ('caution', 'next'):
            x = s.get(k)
            t = x.get('t') if isinstance(x, dict) else None
            if not isinstance(t, str) or not t.strip():
                issues.append((f'{w}.short.{k}', f'{k}.t 빠짐'))
                continue
            total += _len(t)
            if _len(t) > SHORT_MAX[k]:
                issues.append((f'{w}.short.{k}.t', f'{k} {_len(t)}자 > {SHORT_MAX[k]}자'))
            ref_ok(x.get('ref'), f'{w}.short.{k}.ref', False)
        ch['short_len'].append(total)
        if total > SHORT_CAP:
            issues.append((f'{w}.short', f'짧은 상세 합 {total}자 > 상한 {SHORT_CAP}자(목표 {SHORT_TARGET})'))
        elif total > 700 or total < 500:
            notes.append((f'{w}.short', f'짧은 상세 합 {total}자 — 목표 500~700자'))
        # short 숫자는 그 건 원래 글(fact·meaning·wrong_if·link)의 숫자 자리만
        stoks = []
        for path, t in _walk(s, '', []):
            if not re.search(r'(^|\.)ref\.p(\[\d+\])?$', path):
                stoks += _toks(t)
        out = sorted({x for x in stoks if x not in text_toks})
        if out:
            shown = ', '.join(_show(x) for x in out[:4])
            issues.append((f'{w}.short', f'원래 글에 없는 숫자 자리 {shown} — 이 건 fact·meaning·wrong_if·link에 쓴 토큰만(같은 measure·fmt 그대로)'))
        if len(issues) == bad0:
            ch['short'] += 1
    for bt, ii in bigs.items():
        if len(ii) > 1:
            issues.append(('front.hot[].grid.big', f'큰 숫자 {_show(bt)}가 {len(ii)}칸(hot {", ".join(map(str, ii))})에 겹침 — 8칸 모두 달라야 함'))
    # 총평 길이 — 최근 5판 중앙값의 90% 아래면 경고(700자 상한은 버림, 석스님 12/12 14:50)
    why = ((f.get('meaning') or {}) if isinstance(f.get('meaning'), dict) else {}).get('why')
    if isinstance(why, str) and why.strip() and ed:
        med, lens = _why_median(ed)
        ch['why_len'] = _len(why)
        if med:
            ch['why_med5'] = med
            if _len(why) < WHY_KEEP * med:
                notes.append(('front.meaning.why', f'총평 {_len(why)}자 — 최근 {len(lens)}판 중앙값 {med:g}자의 90%({WHY_KEEP * med:.0f}자) 아래(10% 넘게 줄이지 않음)'))
    if edrules.get('no_debate', str(ed or '')[:10] or '0000', False):
        if f.get('debate'):
            notes.append(('front.debate', '오늘의 논쟁은 12/15 판부터 쓰지 않음(반론 기자는 contra만) — 화면도 그리지 않음'))
        if isinstance(f.get('desk_reads'), dict) and f['desk_reads'].get('odds'):
            notes.append(('front.desk_reads.odds', '사건 확률 풀이는 12/15 판부터 쓰지 않음'))
    return issues, notes, ch


# ── 지수 변경 반드시 싣기(석스님 12/12 15:58 "지수 변경 이런 건 무조건 실어 줘야 함", RUN-front 맨 위 상자) ──
INDEX_FILE = os.path.join(numfill.HUB, 'core', 'data', 'index_changes.json')
LOCKED_DIR = None   # 지수 범위 '직전 성공 잠금' 폴더(None이면 core/brief/locked) — 시험이 바꿈
INDEX_STRICT = LAYOUT2_STRICT   # 12/19 판까지 경고, 12/20 판부터 '고칠 것'(layout2와 같은 날). balance.json index_at('warn'·'fail')로 바꿈
_IXMOD = [None]


def _ix():
    if _IXMOD[0] is None:   # core/data를 sys.path에 넣지 않고 파일 경로로 불러옴(같은 이름 모듈이 섞이지 않게)
        import importlib.util
        spec = importlib.util.spec_from_file_location('index_watch', os.path.join(numfill.HUB, 'core', 'data', 'index_watch.py'))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _IXMOD[0] = m
    return _IXMOD[0]


def index_level(ed):
    v = edrules.get('index_level', str(ed or '')[:10] or '0000', 'warn')   # balance.json index_at이 먼저(rules_by_date override)
    return v if v in ('warn', 'fail') else 'warn'


def index_check(front, ed, path=None):
    """index_changes.json에 그 판 기준 36시간 안 발표가 있는데 front.hot의 title·fact(·grid.title)에 그 지수 이름(+변경 낱말)이나 티커가
    없으면 '지수 변경 빠짐' → (issues[(where, what)], ch). 지수 이름만 있고 변경 낱말이 없는 시황 줄('S&P 500이 1% 올랐다')은 다룬 것으로 치지 않음."""
    groups = []
    if ed:
        try:   # 범위는 선정과 같게 — 36시간 ∪ 직전 성공 잠금 이후 미처리(index_diff, rules_by_date.json index_scope)
            import index_diff
            f = path or INDEX_FILE
            doc = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
            groups = index_diff.groups(ed, doc, LOCKED_DIR or index_diff.LOCKED)
        except Exception:  # noqa: BLE001
            groups = _ix().for_edition(ed, path=path or INDEX_FILE)
    ch = {'groups': len(groups), 'missing': 0, 'level': index_level(ed)}
    if not groups:
        return [], ch
    texts = []
    for h in (front or {}).get('hot') or []:
        if not isinstance(h, dict):
            continue
        fact = h.get('fact') or [h.get('concl')] + list(h.get('body') or [])
        parts = [h.get('title')] + (list(fact) if isinstance(fact, list) else [fact]) + [(h.get('grid') or {}).get('title') if isinstance(h.get('grid'), dict) else None]
        texts.append(' '.join(str(x) for x in parts if x))
    issues = []
    for g in groups:
        if any(_ix().mentions(g, t) for t in texts):
            continue
        if g.get('tier') != 'major':   # 12/12 전략실 판단: '반드시'는 S&P500·나스닥100·다우만, 러셀·S&P400/600은 권장(경고 줄 안 냄)
            ch.setdefault('minor_skip', []).append(g['index'])
            continue
        tk = f" 티커 {'·'.join(g['tickers'])}" if g['tickers'] else ''
        issues.append(('front.hot', f"지수 변경 빠짐 — {g['index']} {'·'.join(g['kinds'])}({g['rep'].get('pub')} {g['rep'].get('src')}: "
                                    f"{(g['rep'].get('title') or '')[:80]}){tk}. 핫이슈에 반드시(순위는 판단, 8위 밖이면 9~12위 제목 칸) — RUN-front 맨 위 상자"))
    ch['missing'] = len(issues)
    return issues, ch


# ── 배당락·고점 낱말 경고(12/22 편지 0718 — 12/19 판이 HYG 배당락 하락을 '회사채가 안 믿었다'로, 5.1%를 '9월 고점권'으로 읽음) ──
STOCK_PX = os.path.join(numfill.HUB, 'stock', 'data', 'px')
EXDIV_MIN = 0.15    # 배당이 주가의 이만큼(%) 아래면 조용히
PAIR = {'QQQ': 'ndx', 'QQQM': 'ndx', 'SPY': 'spx', 'VOO': 'spx', 'IVV': 'spx'}
PAIR_GAP = 0.2      # 지수와 하루 등락이 이만큼(%p) 넘게 벌어지면 — 배당 칸이 당일 비는 경우


def px_divs(t):
    """허브 Stock 시세 파일 → ([(날짜, 종가)], {날짜: 배당}). 없으면 ([], {})."""
    try:
        f = json.load(open(os.path.join(STOCK_PX, t + '.json'), encoding='utf-8'))
        d = dt.datetime.strptime(str(f['d0']), '%Y%m%d').date()
        rows = [(d.isoformat(), f['c'][0])]
        for g, c in zip(f['dd'], f['c'][1:]):
            d += dt.timedelta(days=g)
            rows.append((d.isoformat(), c))
        iso = lambda x: f'{str(x)[:4]}-{str(x)[4:6]}-{str(x)[6:8]}'  # noqa: E731
        return rows, {iso(a): float(b) for a, b in f.get('dv') or []}
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return [], {}


def exdiv_check(front, brief, asof=None, nums=None):
    """하루·닷새 등락 토큰(px 계열)의 기간에 배당락이 끼면 → warn. 값은 바꾸지 않고 배당을 더한 등락을 알려 준다."""
    seen, out = {}, []
    for part, d in (('front', front), ('brief', brief)):
        if isinstance(d, dict):
            for path, s in _walk({k: v for k, v in d.items() if not k.startswith('_')}, part, []):
                for t in TOK_RE.findall(s):
                    seen.setdefault(t.strip(), (path, asof))
    for k, n in (nums or {}).items():
        if isinstance(n, dict) and n.get('tok'):
            seen.setdefault(n['tok'].strip('⟦⟧ '), (f'nums.{k}', n.get('asof') or asof))
    for t, (path, day) in seen.items():
        p = [x.strip() for x in t.split('|')]
        if len(p) < 2 or p[1] not in ('d1', 'd5') or not day:
            continue
        ser = (numfill.spec_of(p[0]) or {}).get('series') or ''
        if not ser.startswith('px:'):
            continue
        tk, n = ser[3:], numfill.CHG[p[1]]
        rows, dv = px_divs(tk)
        rows = [r for r in rows if r[0] <= day and r[1]]
        if len(rows) > n and (dt.date.fromisoformat(day) - dt.date.fromisoformat(rows[-1][0])).days <= 5:
            base, last = rows[-1 - n], rows[-1]
            amt = sum(v for d0, v in dv.items() if base[0] < d0 <= last[0])
            if 100 * amt / base[1] >= EXDIV_MIN:
                raw, tot = 100 * (last[1] / base[1] - 1), 100 * ((last[1] + amt) / base[1] - 1)
                out.append(_f(path, f'{tk} {p[1]}에 배당락(주당 {amt:g}달러) — 값만 {raw:+.2f}%, 배당 더하면 {tot:+.2f}%. 방향을 해석할 때 배당을 뺀 하락으로 읽지 말 것', 'judge'))
                continue
        if p[1] == 'd1' and tk in PAIR:   # 배당 칸이 아직 빈 날
            a, _, e1 = numfill.compute(numfill.spec_of(p[0]), 'd1', day)
            b, _, e2 = numfill.compute(numfill.spec_of(PAIR[tk]), 'd1', day)
            if not e1 and not e2 and abs(a - b) > PAIR_GAP:
                out.append(_f(path, f'{tk} 하루 {a:+.2f}%와 지수 {b:+.2f}%가 {abs(a - b):.2f}%p 벌어짐 — 배당락일 수 있음, 지수 값을 쓸 것', 'judge'))
    return out


HI_RE = re.compile(r'고점|꼭대기|최고')
LO_RE = re.compile(r'저점|바닥|최저')


def peak_check(brief, asof=None, rows_of=None):
    """조건판 if의 '고점·저점' 낱말을 1년 이력과 대조 → warn. 'N월'이 있으면 그 달, 없으면 한 해·석 달·이달 어느 것과도 안 맞을 때."""
    out = []
    day = asof or dt.date.today().isoformat()
    for i, x in enumerate((brief or {}).get('ifthen') or []):
        if not isinstance(x, dict) or x.get('series') not in IF_SERIES or _num(x.get('value')) is None:
            continue
        txt, v = x.get('if') or '', float(x['value'])
        for rx, pick, name in ((HI_RE, max, '고점'), (LO_RE, min, '저점')):
            m = rx.search(txt)
            if not m:
                continue
            rows = rows_of(x['series']) if rows_of else numfill.load_rows((numfill.spec_of(x['series']) or {}).get('series') or x['series'], day)[0]
            y0 = (dt.date.fromisoformat(day) - dt.timedelta(days=365)).isoformat()
            rows = [(str(a)[:10], b) for a, b in rows if y0 <= str(a)[:10] <= day]
            if len(rows) < 60:
                continue
            tol = 0.05 if x['series'] in ('us10y', 'hy') else abs(v) * 0.01
            mon = re.search(r'(\d{1,2})월[^,.]{0,8}$', txt[:m.start()])
            if mon and 1 <= int(mon.group(1)) <= 12:
                box = {f'{int(mon.group(1))}월': [r for r in rows if int(r[0][5:7]) == int(mon.group(1))]}
            else:
                q0 = (dt.date.fromisoformat(day) - dt.timedelta(days=92)).isoformat()
                box = {'한 해': rows, '석 달': [r for r in rows if r[0] >= q0], '이달': [r for r in rows if r[0][:7] == rows[-1][0][:7]]}
            real = {k: pick(b, key=lambda r: r[1]) for k, b in box.items() if b}
            if real and all(abs(r[1] - v) > tol for r in real.values()):
                out.append(_f(f'brief.ifthen[{i}].if', f"'{m.group(0)}'이라 썼지만 문턱 {v:g}은 실제 {name}과 다름 — " + ' · '.join(f'{k} {name} {r[1]:g}({r[0][5:]})' for k, r in real.items()), 'judge'))
    return out


def run(front, brief=None, mode='pre', gist=None, min_off=MIN_OFF, ed=None, asof=None, rehearsal=None, cards=None, nums=None):
    locked = mode == 'lock'
    fail, warn, fix = [], [], []
    ch = {}
    # 숫자
    hf, hw = hand_numbers(None if ed and edrules.get('layout', str(ed)[:10]) == 4 else front, brief)   # 순위판은 자리표 대신 글마다 출처 대조(sheet4 checked)
    fail += [_f(p, f'사실 칸 손 숫자 {h}') for p, h in hf]
    # 12/9 14:30 석스님 "일간지가 수치를 틀리면 답이 없다" — 화면에 보이는 글 칸 어디든 손 숫자·못 채운 숫자는 실패
    # (예전엔 사실 칸 밖은 경고). 숫자는 ⟦⟧ 토큰으로만 — 날짜·순위·서수·기간·제품 이름은 numfill.bare_numbers가 뺀다.
    soft_ok = locked and nums_at_lock() == 'warn'
    (warn if soft_ok else fail).extend(_f(p, f'손 숫자 {h} — ⟦⟧ 토큰으로', 'judge' if p.startswith('brief') else 'front') for p, h in hw)
    if locked:
        lf, lw = leftovers(front, brief)
    elif asof:
        lf, lw = token_errors(front, brief, asof, cards)
    else:
        lf, lw = [], []
    fail += [_f(p, f'숫자 못 채움 {h}') for p, h in lf]
    fail += [_f(p, f'숫자 못 채움 {h}') for p, h in lw]   # 화면에 '[숫자 빠짐]'·⟦⟧가 보이는 것은 스위치와 무관하게 실패
    ch['nums'] = 'ok' if not (hf or lf or hw or lw) else ('warn' if soft_ok and not (hf or lf or lw) else 'fail')
    ch['bare'] = sum(len(h) for _, h in hf + hw)
    ch['missing'] = sum(len(h) for _, h in lf + lw)
    if front is not None:
        new = sheet3.on(ed)   # 12/29 판부터 새 첫 장 — 옛 칸(fact·grid·lead 등) 검사 대신 sheet3.py(lock.py가 부름)
        sf, sx = ([], []) if new else hot_shape(front)
        fail += sf
        fix += sx
        if ed:   # 판 날짜가 있으면 선정(brief_select.min_off)과 같은 값 — 판 날짜별 표(옛 판은 balance.json min_off가 먼저, 12/15부터 0)
            try:
                min_off = int(edrules.get('min_off', str(ed)[:10], min_off))
            except (TypeError, ValueError):
                fail.append(_f('balance', f"축 밖 최소치 설정값이 숫자가 아님({edrules.get('min_off', str(ed)[:10])!r}) — rules_by_date.json·balance.json min_off"))
        n_off, ok_off = off_axis(front, min_off)
        ch['off_axis'] = n_off
        if not ok_off:
            fail.append(_f('front.hot', f'축 밖 {n_off}건 < {min_off}건 — select.py check'))
        stf, stx, nd = street_check(front)
        fail += stf
        fix += stx
        ch['street_diff'] = nd
        cc = [] if new else contra_check(front)
        ch['contra'] = 'ok' if not cc else 'fail'
        fail += cc
        mm = [] if new else meaning_check(front)
        (fail if locked else fix).extend(mm)
        bn = banned(front)
        ch['banned'] = len(bn)
        fail += bn
        bl = blind(front)
        ch['blind'] = not bl
        fail += bl
    else:
        fail.append(_f('front', 'Front 원고 없음'))
    fr = fringe_check(gist, brief)
    ch['fringe'] = 'ok' if not fr else 'short'
    warn += fr
    if brief is not None:
        if brief.get('by') not in BY_OK:
            fix.append(_f('brief.by', "by는 '의장'·'편집장 대체'·'코드판'", 'judge'))
        if not isinstance(brief.get('regime'), dict):
            fail.append(_f('brief.regime', '국면 칸 빠짐', 'judge'))
        if 'exposure' in brief or 'todo' in brief:
            warn.append(_f('brief.exposure', '모델 셋 폐지(12/8) — exposure·todo 칸은 쓰지 않음(잠글 때 걷어 냄)', 'judge'))
        rf, rw = review_check(brief)
        fix += rf
        warn += rw
        if brief.get('by') == '의장' and not sheet3.on(ed):   # 새 첫 장에는 조건판이 없다
            itf, itb = ifthen_check(brief)
            fix += itf + itb
            ch['ifthen'] = 'ok' if not itf else 'fix'
            ch['banned'] = ch.get('banned', 0) + len(itb)
        else:
            ch['ifthen'] = 'skip'
    else:
        warn.append(_f('brief', 'Brief 원고 없음 — 잠금 때 코드판 대체(rule_only_brief)', 'judge'))
        ch['ifthen'] = 'none'
    pb = predict_check(front, brief, ed, asof, rehearsal)
    ch['predict'] = 'ok' if not pb else 'fail'
    (fail if locked else fix).extend(pb)
    pl = preds_load(front, brief, None if locked else asof)
    ch['preds_n'] = sum(len((d or {}).get('preds') or []) for d in (front, brief))
    warn += pl
    for nm, fn in (('exdiv', lambda: exdiv_check(front, brief, asof, nums)), ('peak', lambda: peak_check(brief, asof))):   # 경고만 — 잠금을 막지 않음
        try:
            got = fn()
            ch[nm] = len(got)
            warn += got
        except Exception as e:  # noqa: BLE001
            warn.append(_f(nm, f'검사 실패: {type(e).__name__}: {e}'[:200]))
    cr = card_repeat(front, brief)
    ch['card_repeat'] = len(cr)
    warn += cr
    # 12/9 14:20 석스님 글 규칙(rules.py — ① 겹침 ② 축 밖 섹터 ③ 시기·2달 ⑤ 용어 ⑥ 확신). 실패는 pre에서 '고칠 것',
    # lock에서는 balance.json rules_at_lock이 'fail'(기본)이면 막고 'warn'이면 경고만(전략실이 08:30을 지킬 때 바꾸는 스위치).
    if front is not None and not sheet3.on(ed):
        try:
            import rules
            rr = rules.run(front, brief, ed, cards)
            hard = not locked or rules_at_lock() == 'fail'
            fail_or = fail if hard else warn
            fail_or += [_f(w, t) for w, t in rr['fail']]
            fix += [_f(w, t) for w, t in rr['fix']]
            warn += [_f(w, t) for w, t in rr['warn']]
            ch.update(rr['checks'])
        except Exception as e:  # noqa: BLE001 — 새 규칙이 깨져도 기존 검사는 돈다
            warn.append(_f('rules', f'글 규칙 검사 실패: {type(e).__name__}: {e}'[:200]))
    # 12/12 14:50 석스님 — 12/15 판부터 핫이슈 grid·short, 총평 길이 유지, 논쟁·사건 확률 풀이 안 씀(CONTRACT 3-1절).
    # grid·short 문제는 12/19까지 경고, 12/20 판부터 실패('고칠 것' — lock.py는 HARD가 아니라 08:30을 막지 않음). balance.json layout2_at로 바꿈.
    if front is not None and not sheet3.on(ed):
        try:
            li, ln, lc = layout2_check(front, ed, nums)
            (fail if lc['level'] == 'fail' else warn).extend(_f(w, t) for w, t in li)
            warn += [_f(w, t, 'judge' if 'meaning' in w or 'desk_reads' in w else 'front') for w, t in ln]
            lc['issues'] = len(li)
            ch['layout2'] = lc
        except Exception as e:  # noqa: BLE001 — 새 검사가 깨져도 기존 검사는 돈다
            warn.append(_f('layout2', f'새 형식 검사 실패: {type(e).__name__}: {e}'[:200]))
    # 12/12 15:58 석스님 — 지수 변경은 핫이슈에 반드시. 12/19까지 경고, 12/20 판부터 '고칠 것'(lock.py HARD 아님 — 08:30은 막지 않음)
    if front is not None:
        try:
            xi, xc = index_check(front, ed)
            (fail if xc['level'] == 'fail' else warn).extend(_f(w, t) for w, t in xi)
            ch['index_watch'] = xc
        except Exception as e:  # noqa: BLE001 — 새 검사가 깨져도 기존 검사는 돈다
            warn.append(_f('index_watch', f'지수 변경 검사 실패: {type(e).__name__}: {e}'[:200]))
    if sheet3.on(ed):   # 새 첫 장에는 ETF·Lens·Chart 칸이 없다
        return {'mode': mode, 'ok': not fail, 'fail': fail, 'warn': warn, 'fix': fix, 'checks': ch}
    try:
        ef = etf_check()
        (warn if locked else fix).extend(_f(w, t, 'desk') for w, t in ef)
        ch['etf_late'] = max(0, len(ef) - 1)
    except Exception as e:  # noqa: BLE001
        warn.append(_f('etf', f'Active ETF 검사 실패: {type(e).__name__}: {e}'[:200], 'desk'))
    try:   # 12/10 석스님 — Lens 날짜 = 판 날짜
        lf = lens_check(ed)
        (warn if locked else fail).extend(_f(w, t, 'desk') for w, t in lf)
        ch['lens_date'] = 'ok' if not lf else 'bad'
    except Exception as e:  # noqa: BLE001
        warn.append(_f('lens', f'Lens 검사 실패: {type(e).__name__}: {e}'[:200], 'desk'))
    try:   # 12/10 석스님 — Chart 카드 그림 = 카드 숫자(마지막 구간), 그림 파일·신선도
        cf = chart_check()
        (warn if locked else fix).extend(_f(w, t, 'desk') for w, t in cf)
        ch['chart_bad'] = len(cf)
    except Exception as e:  # noqa: BLE001
        warn.append(_f('chart', f'Chart 카드 검사 실패: {type(e).__name__}: {e}'[:200], 'desk'))
    try:   # 12/10 석스님 — 브리프 모든 그림 = 적힌 숫자(figure_check.py, 판은 막지 않음)
        gf = figure_check(ed, asof)
        (warn if locked else fix).extend(_f(w, t, 'desk') for w, t in gf)
        ch['figure_bad'] = len(gf)
    except Exception as e:  # noqa: BLE001
        warn.append(_f('fig', f'그림 전수 검사 실패: {type(e).__name__}: {e}'[:200], 'desk'))
    return {'mode': mode, 'ok': not fail, 'fail': fail, 'warn': warn, 'fix': fix, 'checks': ch}


# ── 시험 ──
def selftest():
    money_selftest()
    global INDEX_FILE
    import tempfile
    keep_ix, INDEX_FILE = INDEX_FILE, os.path.join(tempfile.mkdtemp(), 'index_changes.json')   # 실제 지수 변경 파일이 시험에 섞이지 않게
    sample = os.path.join(numfill.HUB, 'core', 'brief', 'sample', '2026-12-08.json')
    doc = json.load(open(sample, encoding='utf-8'))
    front, brief = split(doc)
    r = run(front, brief, mode='pre', ed='2026-12-08', rehearsal=True)
    assert r['checks']['off_axis'] >= 3 and r['checks']['bare'] == 0, (r['checks'], r['warn'][:3])
    assert not [x for x in r['fail'] if '손 숫자' in x['what']], r['fail']
    # 손 숫자: 사실 칸 = 실패, 의미 칸도 실패(12/9 수치 코드화 — nums_at_lock 'warn'일 때 잠금에서만 경고)
    bad = json.loads(json.dumps(front))
    bad['hot'][0]['fact'][0] = '나스닥100은 26,895.4로 2.6% 내렸다.'
    bad['hot'][0]['meaning'] += ' 3.5% 더 빠질 수 있다. 10-Q는 제출하면 끝난다.'
    r2 = run(bad, brief, mode='lock')
    assert not r2['ok'] and any('사실 칸 손 숫자' in x['what'] for x in r2['fail'])
    mf = [x for x in r2['fail'] if x['where'].endswith('hot[0].meaning')]
    assert mf and '3.5%' in mf[0]['what'] and "'10'" not in mf[0]['what'], mf
    global NUMS_AT_LOCK
    for mode, where in (('fail', 'fail'), ('warn', 'warn')):   # 스위치 두 값 모두(balance.json과 무관하게)
        NUMS_AT_LOCK = mode
        r3 = run(bad, brief, mode='lock')
        assert any('사실 칸 손 숫자' in x['what'] for x in r3['fail']), mode
        assert any(x['where'].endswith('hot[0].meaning') for x in r3[where]), (mode, r3[where][:2])
    NUMS_AT_LOCK = None
    assert numfill.bare_numbers('지수가 6800으로 올랐다') == ['6800'] and numfill.bare_numbers('10-Q는 제출') == []
    # 축 밖 2건이면 실패
    two = json.loads(json.dumps(front))
    offs = [i for i, h in enumerate(two['hot']) if not h['axis']]
    for i in offs[2:]:
        two['hot'][i]['axis'] = ['ai']
    assert any('축 밖' in x['what'] for x in run(two, brief)['fail'])
    # 남은 토큰·빠짐(잠근 판)
    lk = json.loads(json.dumps(front))
    lk['hot'][1]['fact'][0] = '지수는 [숫자 빠짐] 움직였다.'
    assert any('숫자 못 채움' in x['what'] for x in run(lk, brief, mode='lock')['fail'])
    # 2판 새 칸: 조건판·총평·예측 수·같은 카드 반복(모두 fix·warn)
    b = json.loads(json.dumps(brief))
    b.pop('exposure', None)
    b['by'] = '의장'
    b['ifthen'] = [{'kind': 'falsify', 'series': 'us10y', 'op': '<=', 'value': 4.85, 'by': '2026-12-14', 'if': 'a', 'then': '해석을 고친다'},
                   {'kind': 'watch', 'series': 'sox', 'op': '=>', 'value': 'x', 'by': '12/14', 'if': 'b', 'then': '비중을 줄인다'}]
    rb2 = run(front, b, mode='pre', ed='2026-12-08', rehearsal=True)
    wh = [x['what'] for x in rb2['fix']]
    assert any('3줄 이상' in x for x in wh) and any('반증 줄' in x for x in wh) and any('series는' in x and 'value는 숫자' in x for x in wh), wh
    assert any('행동 낱말' in x for x in wh) and rb2['checks']['ifthen'] == 'fix'
    assert not [x for x in rb2['fail'] if 'ifthen' in x['where'] or 'exposure' in x['where']], rb2['fail']
    b['review'] = {'title': '총평', 'parts': [{'h': '하나', 'body': ['가' * 2300]}]}
    assert any('2,200자' in x['what'] for x in run(front, b, mode='pre', ed='2026-12-08', rehearsal=True)['warn'])
    b['review'] = {}
    assert not any('review' in x['where'] for x in run(front, b, mode='pre', ed='2026-12-08', rehearsal=True)['fix'])
    many = {'preds': [{'id': f'P-{i}', 'confidence': 0.6, 'base': {'clim': 0.55 if i == 0 else 0.2, 'persist': i == 1}} for i in range(7)]}
    pw = [x['what'] for x in preds_load(many, None)]
    assert any('7건' in x for x in pw) and any('persist' in x for x in pw) and any('clim 0.55' in x for x in pw), pw
    rep = {'hot': [{'fact': [f'⟦card:report:x#{i}⟧'], 'cards': ['card:report:x']} for i in range(5)]}
    assert card_repeat(rep, None) and not card_repeat({'hot': rep['hot'][:4]}, None)
    # 금지어·블라인드·안내 문구
    f3 = json.loads(json.dumps(front))
    f3['hot'][2]['meaning'] = '지금은 비중 확대 할 때다. 우리 보유 종목에 좋다. 자세한 내용은 준비 중'
    r3 = run(f3, brief)
    assert r3['checks']['banned'] >= 2 and r3['checks']['blind'] is False
    # 반대 리포트 없음
    f4 = json.loads(json.dumps(front))
    f4['street'] = []   # 12/8 증권가 칸 폐지 — 없어도 실패가 아님
    assert not any('front.street' == x['where'] for x in run(f4, brief)['fail'])
    # 12/9 글 규칙: 확신 빠짐·같은 주인공 = 실패(pre는 '고칠 것'), 잠금에서 rules_at_lock='warn'이면 경고로
    f5 = json.loads(json.dumps(front))
    f5['hot'][0].pop('conf', None)
    f5['hot'][1]['title'] = f5['hot'][0]['title'] = '엔비디아 실적 — 맞춤칩 주문'
    r5 = run(f5, brief, mode='pre', ed='2026-12-08', rehearsal=True)
    wh5 = [x['what'] for x in r5['fail']]
    assert any('확신' in x for x in wh5) and any('제목 주인공 NVDA' in x for x in wh5), wh5
    assert 'lead_dup' in r5['checks'] and 'off_sectors' in r5['checks']
    # 12/13 W50 확정 3: 갈림길 예측 번호 — 12/15 판부터 pid 비면 잠금 실패(pre는 '고칠 것'), 12/14 판까지는 통과
    fk = {'ed': '2026-12-15', 'meaning': {'line': 'a', 'why': 'b', 'lead': {'text': 'c'}, 'stance': 'neutral', 'fork': {'text': '내일 갈림길'}}, 'summary': 's'}
    assert any(x['where'] == 'front.meaning.fork.pid' for x in meaning_check(fk)), meaning_check(fk)
    assert not any(x['where'] == 'front.meaning.fork.pid' for x in meaning_check(dict(fk, ed='2026-12-14')))
    fk['meaning']['fork']['pid'] = 'P-1'
    assert not any(x['where'] == 'front.meaning.fork.pid' for x in meaning_check(fk))
    assert any('fork.pid' in x['where'] for x in predict_check(fk, None))   # P-1이 preds에 없으면 기존 검사가 막음
    rb = rule_only_brief()
    assert rb['by'] == '코드판' and 'exposure' not in rb and rb['regime']['why'] == ''
    # 12/15 새 형식(layout 2): grid·short 모양·상한·토큰 출처·큰 숫자 중복·ref 범위·dir 부호 — 12/19까지 경고, 12/20 판부터 실패
    lay = {'hot': [{'fact': ['금리 선물 1월 인상 확률이 {{n1}}가 됐다.', '근원 서비스 물가가 {{n2}} 올랐다.'],
                    'meaning': '첫 문단.\n\n둘째 문단 {{n3}}.', 'wrong_if': '10년물이 {{n4}} 아래면 틀린다.', 'link': '', 'src': [{'name': 'a'}, {'name': 'b'}],
                    'grid': {'title': '1월 인상이 기본값으로', 'big': '{{n1}}', 'big_label': '1월 인상 확률', 'one': '할 수도에서 기본값으로 기울었다.', 'dir': 'up'},
                    'short': {'core': '1월 추가 인상이 기본값으로 기울었다.',
                              'lines': [{'t': '인상 확률이 {{n1}}가 됐다.', 'ref': {'p': 'fact:0', 's': [0]}},
                                        {'t': '근원 서비스 물가가 {{n2}} 올랐다.', 'ref': {'p': ['fact:1', 'meaning:1'], 's': [1]}}],
                              'caution': {'t': '상품 물가가 꺾인다는 시각도 있다.', 'ref': {'p': 'meaning:1', 's': []}},
                              'next': {'t': '10년물이 {{n4}} 아래면 틀린다.', 'ref': {'p': 'wrong_if', 's': []}}}}]}
    li, ln, lc = layout2_check(lay, '2026-12-15', {'n1': {'v': 80, 'tok': 'fed_odds|last|pct0'}})
    assert not li and lc['grid'] == 1 and lc['short'] == 1 and lc['level'] in ('warn', 'fail'), li
    bad2 = json.loads(json.dumps(lay))
    h2 = bad2['hot'][0]
    h2['grid'].update(title='가' * 31, big='{{n9}}', dir='down')
    h2['short']['lines'][0]['ref'] = {'p': 'fact:5', 's': [2]}
    h2['short']['lines'][1]['ref'] = {'p': 'link', 's': [0]}
    h2['short']['next']['t'] = '{{n7}} 아래면 틀린다.'
    bad2['hot'] += [json.loads(json.dumps(lay['hot'][0])) for _ in range(2)]
    li2 = [w + ' ' + t for w, t in layout2_check(bad2, '2026-12-15', {'n1': {'v': -3, 'tok': 'px:X|d1|pct1'}, 'n9': {'v': 5, 'tok': 'px:Y|d5|pct1'}})[0]]
    for want in ('31자 > 30자', '{{n9}}가 이 건 원래 글', 'fact는 0~1', 'src 자리 번호', '이 건에 link 글이 없음', '{{n7}}', '부호가 반대', '2칸(hot'):
        assert any(want in x for x in li2), (want, li2)
    assert any('부호가 반대' in x and 'hot[0]' in x for x in li2) and any('부호가 반대' in x and 'hot[1]' in x for x in li2)   # n9 d5 +5인데 down · n1 d1 −3인데 up
    assert any('2칸(hot 1, 2)' in x for x in li2), li2
    assert any('grid 빠짐' in w + t for w, t in layout2_check({'hot': [{'fact': ['a']}]}, '2026-12-12')[0])
    assert layout2_level('2026-12-19') in ('warn', 'fail') and (layout2_level('2026-12-20') == 'fail' or os.path.exists(os.path.join(numfill.HUB, 'core', 'brief', 'balance.json')))
    rl = run(lay, None, mode='pre', ed='2026-12-15')
    assert 'layout2' in rl['checks'] and not any('grid' in x['where'] or 'short' in x['where'] for x in rl['fail']), rl['fail'][:3]
    nd = run(dict(lay, debate={'q': 'x'}, desk_reads={'odds': 'y'}), None, mode='pre', ed='2026-12-15')
    assert any(x['where'] == 'front.debate' for x in nd['warn']) and any(x['where'] == 'front.desk_reads.odds' for x in nd['warn'])
    # 지수 변경 빠짐(12/12 15:58): 36시간 안 발표가 있는데 핫이슈 title·fact에 지수 이름(+변경 낱말)·티커가 없으면 — 12/19까지 경고, 12/20부터 '고칠 것'
    json.dump({'v': 1, 'items': [
        {'id': 'ix:a', 'index': 'Nasdaq-100', 'tier': 'major', 'kind': '정기 변경', 'title': 'Nasdaq Announces Annual Reconstitution of the Nasdaq-100 Index',
         'link': 'https://x/a', 'src': 'GlobeNewswire', 'pub': '2026-12-18T10:00+09:00', 'tickers': []},
        {'id': 'ix:b', 'index': 'S&P 500', 'tier': 'major', 'kind': '편입', 'title': 'Acme Set to Join S&P 500',
         'link': 'https://x/b', 'src': 'PR Newswire', 'pub': '2026-12-18T07:15+09:00', 'tickers': ['ACME']},
        {'id': 'ix:c', 'index': 'Russell', 'tier': 'minor', 'kind': '편입', 'title': 'Old Co to join Russell 2000',
         'link': 'https://x/c', 'src': 'Reuters', 'pub': '2026-12-16T10:00+09:00', 'tickers': []},
        {'id': 'ix:d', 'index': 'Dow Jones Industrial Average', 'tier': 'major', 'kind': '편입·편출', 'title': 'Acme to join the Dow',
         'link': 'https://x/d', 'src': 'PR Newswire', 'pub': '2026-12-19T22:00+09:00', 'tickers': []}]}, open(INDEX_FILE, 'w'))
    ixf = {'hot': [{'title': '나스닥 100이 1% 올랐다', 'fact': ['S&P 500도 올랐다.']}, {'title': '유가', 'fact': ['유가가 내렸다.']}]}
    import tempfile
    global LOCKED_DIR
    keep_ld, LOCKED_DIR = LOCKED_DIR, tempfile.mkdtemp()   # 잠근 판 없음 → 36시간만(직전 잠금 이후 미처리는 index_diff selftest가 봄)
    xi, xc = index_check(ixf, '2026-12-19')
    assert xc['groups'] == 2 and len(xi) == 2 and all('지수 변경 빠짐' in t for _, t in xi), xi   # 시황 줄만으로는 다룬 것 아님, 러셀(12/16)은 36시간 밖
    assert any('티커 ACME' in t for _, t in xi) and xc['level'] == index_level('2026-12-19')
    ixf['hot'][0]['fact'] = ['나스닥100 정기 변경에서 다섯 회사가 들어간다.']
    ixf['hot'][1]['grid'] = {'title': 'ACME, 지수 입성'}
    assert index_check(ixf, '2026-12-19')[0] == []   # 지수 이름+변경 낱말, 또는 티커(grid.title도 봄)
    assert index_check(ixf, '2026-12-12')[1]['groups'] == 0 and index_check(ixf, None)[0] == []
    ixf['hot'][1]['grid'] = {}
    r19 = run(ixf, None, mode='pre', ed='2026-12-19')
    r20 = run(ixf, None, mode='pre', ed='2026-12-20')
    lv19, lv20 = index_level('2026-12-19'), index_level('2026-12-20')
    assert any('지수 변경 빠짐' in x['what'] for x in r19['warn' if lv19 == 'warn' else 'fail']), r19['warn'][-3:]
    assert r20['checks']['index_watch']['groups'] == 1 and any('지수 변경 빠짐' in x['what'] for x in r20['fail' if lv20 == 'fail' else 'warn'])   # 12/20 기준 36시간: 12/19 22:00 다우만(12/19 판엔 08:30 뒤라 안 셈)
    if not os.path.exists(os.path.join(numfill.HUB, 'core', 'brief', 'balance.json')) or \
            json.load(open(os.path.join(numfill.HUB, 'core', 'brief', 'balance.json'), encoding='utf-8')).get('index_at') is None:
        assert (lv19, lv20) == ('warn', 'fail')
    INDEX_FILE = keep_ix
    LOCKED_DIR = keep_ld
    print('checks selftest 통과 — 시험 판 pre:', json.dumps(r['checks'], ensure_ascii=False))


def money_selftest():
    """배당락·고점 낱말 — 편지 0718의 실제 두 건(허브 시세 파일이 있을 때)과 지어낸 이력."""
    rows, dv = px_divs('HYG')
    if '2026-12-18' in dv:
        w = exdiv_check({'x': 'HYG ⟦hyg|d1|pct2⟧ · SPX ⟦spx|d1|pct2⟧'}, None, '2026-12-18')
        assert len(w) == 1 and '배당락' in w[0]['what'] and '+0.2' in w[0]['what'], w
        assert exdiv_check(None, None, None, {'n9': {'tok': 'hyg|d1|pct2', 'asof': '2026-12-18'}})[0]['where'] == 'nums.n9'
        assert not exdiv_check({'x': '⟦hyg|d1|pct2⟧'}, None, '2026-12-17')
    d0 = dt.date(2026, 1, 1)
    hist = [((d0 + dt.timedelta(days=i)).isoformat(), 4.5) for i in range(350)]
    hist = [(a, 5.29 if a == '2026-09-30' else 5.08 if a == '2026-12-02' else b) for a, b in hist]
    one = lambda t, v: peak_check({'ifthen': [{'series': 'us10y', 'value': v, 'if': t}]}, '2026-12-18', lambda s: hist)  # noqa: E731
    assert '9월 고점 5.29(09-30)' in one('미 10년물 금리가 9월 고점권을 넘어 이 값 위에서 마감하면', 5.1)[0]['what']
    assert not one('9월 고점을 넘어', 5.3) and not one('이달 초 꼭대기를 넘어', 5.1) and not one('이 값 위로 마감하면', 5.1)
    assert one('한 해 최고를 넘어', 5.0) and not peak_check({}) and not peak_check(None)


def layout2_cli(argv):
    """기자 자기 점검(RUN-front 3절 9): checks.py layout2 D/hot-1.json [D/hot-2.json …] [--ed 날짜] — 대기판(front.json)도 받음.
    grid·short 줄만 찍고, 문제가 없으면 끝 코드 0."""
    ed, hot, nums = None, [], {}
    it = iter(argv)
    for a in it:
        if a == '--ed':
            ed = next(it, None)
            continue
        d = json.load(open(a, encoding='utf-8'))
        f = d.get('front') if isinstance(d.get('front'), dict) else d
        hot += f['hot'] if isinstance(f.get('hot'), list) else [f]
        nums.update(d.get('nums') or {})
    issues, notes, ch = layout2_check({'hot': hot}, ed, nums)
    for w, t in issues:
        print('✗', w, t)
    for w, t in notes:
        print('·', w, t)
    print(json.dumps({k: v for k, v in ch.items() if k != 'level'}, ensure_ascii=False))
    return 1 if issues else 0


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
    if len(sys.argv) > 1 and sys.argv[1] == 'layout2':
        sys.exit(layout2_cli(sys.argv[2:]))
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--mode', default='pre', choices=('pre', 'lock'))
    ap.add_argument('--gist')
    ap.add_argument('--min-off', type=int, default=MIN_OFF)
    ap.add_argument('--ed')
    ap.add_argument('--asof')
    ap.add_argument('--cards', nargs='*')
    ap.add_argument('--fixture')
    ap.add_argument('--rehearsal', action='store_true')
    a = ap.parse_args()
    if a.fixture:
        numfill.use_fixture(a.fixture)
    front = brief = None
    nums = {}
    for p in a.files:
        d = json.load(open(p, encoding='utf-8'))
        f, b = split(d)
        front, brief = f or front, b or brief
        if isinstance(d, dict) and isinstance(d.get('nums'), dict):
            nums.update(d['nums'])
    gist = json.load(open(a.gist, encoding='utf-8')) if a.gist else None
    cards = []
    for p in a.cards or []:
        d = json.load(open(p, encoding='utf-8'))
        cards += d.get('cards', []) if isinstance(d, dict) else d
    r = run(front, brief, a.mode, gist, a.min_off, a.ed, a.asof, True if a.rehearsal else None, cards or None, nums or None)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r['ok'] else 1)


if __name__ == '__main__':
    main()
