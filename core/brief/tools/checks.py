#!/usr/bin/env python3
"""석스 브리프 검사 모음 (CONTRACT 9절, 2026-12-07 B 공정) — lock.py(C)가 import해서 부른다.

    import sys; sys.path.insert(0, '<허브>/core/brief/tools'); import checks
    r = checks.run(front, brief, mode='pre'|'lock', gist=None, min_off=3, ed='2026-12-08', asof='2026-12-04', rehearsal=False)
    r = {ok, fail:[{where,what,who}], warn:[…], fix:[…], checks:{nums,bare,missing,banned,off_axis,contra,street_diff,fringe,blind,exposure_band,predict}}
    brief2, warns = checks.apply_exposure(brief)        # 잠금 때: brief = rule + dev_pp, |dev_pp|≤10 자름, 0~100 자름
    brief3 = checks.rule_only_brief(today_json)          # 판단이 끝내 없을 때(by '규칙값') — 숫자만, 문장 없음

규칙(코드는 판단 문장을 쓰지 않는다):
- 사실 칸(hot[].fact·numrow)의 손 숫자·'[숫자 빠짐]'·남은 ⟦⟧ = 실패. 의미·반론·Brief 문장 칸은 경고.
- mode='pre'(08:05·08:12)는 막지 않는다 — '고칠 것'은 fail(잠금 때 막힐 것) + fix(고치면 좋은 것). ok는 fail이 없는가.
- mode='lock'(08:20)은 fail이 하나라도 있으면 ok=False. lock.py가 그때 무엇을 할지(그 줄 빼기·'빠짐' 표기)는 C 몫.
- 판정 문장이 끝내 없으면: Front는 쓴 만큼만, Brief는 rule_only_brief(규칙값 숫자 + by '규칙값' + fallback) — 화면이 '판단 빠짐'을 붙인다.

    python3 core/brief/tools/checks.py <front.json> [<brief.json>] [--mode pre|lock] [--gist gist.json] [--min-off 3] [--ed …] [--asof …]
        (판 하나에 front·brief가 같이 있으면 파일 하나만) — 결과 JSON, 끝 코드 0 통과·1 실패
    python3 core/brief/tools/checks.py selftest
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numfill  # noqa: E402

AXES = ('ai', 'semi', 'cyber')
WINDOWS = ('macro', 'policy', 'geo', 'energy', 'consumer', 'bio', 'china', 'eujp')
VIEWS = ('up', 'keep', 'down', 'new', 'none')
MODELS = ('Keel', 'Alpha', 'Spinnaker')
BAND_PP = 10
MIN_OFF = 3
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
    return bool(re.search(r'hot\[\d+\]\.(fact|numrow)', path))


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
            if re.search(r'\.(url|link_url|pid|by|id|card|cards|axis|thr|window|broker|grade|view|target_dir)$', path) or re.search(r'numrow\[\d+\]\.label$', path):
                continue
            if re.search(r'exposure\.\w+\.(rule|sib|brief|dev_pp)', path):
                continue
            hits = numfill.bare_numbers(s)
            if hits:
                (fail if is_fact_path(path) else warn).append((path, hits))
    return fail, warn


def leftovers(front, brief=None):
    """남은 ⟦⟧ 토큰·'[숫자 빠짐]' → (fail, warn). locked/공개 판 검사용(대기판엔 토큰이 정상)."""
    fail, warn = [], []
    for part, d in (('front', front), ('brief', brief)):
        if not isinstance(d, dict):
            continue
        for path, s in _walk({k: v for k, v in d.items() if not k.startswith('_')}, part, []):
            bad = TOK_RE.findall(s)
            miss = s.count(numfill.MISSING)
            if bad or miss:
                item = (path, (['⟦' + b + '⟧' for b in bad] + [numfill.MISSING] * miss))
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
                if err and not (t.startswith('model:') and '|sib' in t):
                    (fail if is_fact_path(path) else warn).append((path, [f'⟦{t}⟧ {err}']))
    return fail, warn


# ── Front 모양·편협 방지 ──
def hot_shape(front):
    """→ (fail, fix) 모양 검사. fix는 고치면 좋은 것(의미 길이 등)."""
    fail, fix = [], []
    hot = front.get('hot') if isinstance(front, dict) else None
    if not isinstance(hot, list) or len(hot) != 8:
        fail.append(_f('front.hot', f'핫이슈는 정확히 8건(지금 {len(hot) if isinstance(hot, list) else 0})'))
        return fail, fix
    ranks = sorted(h.get('rank') for h in hot if isinstance(h.get('rank'), int))
    if ranks != list(range(1, 9)):
        fix.append(_f('front.hot[].rank', 'rank는 1~8 한 번씩'))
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
    st = (front or {}).get('street') or []
    if len(st) != 3:
        fix.append(_f('front.street', f'증권가 리포트는 3편(지금 {len(st)})'))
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
    if st and not diff and not (front.get('contra_none') or '').strip():
        fail.append(_f('front.street', "우리와 반대 리포트 1편 이상(same_as_us:false) — 후보 0이면 contra_none '반대 시각 없음(후보 0)'"))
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
    if not isinstance(m.get('axes'), dict) or any(a not in m['axes'] for a in AXES):
        out.append(_f('front.meaning.axes', '세 축 칸(ai·semi·cyber) 셋 다', 'judge'))
    if not isinstance(m.get('fork'), dict) or not (m['fork'].get('text') or '').strip():
        out.append(_f('front.meaning.fork', '내일 갈림길 빠짐', 'judge'))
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
    if brief is not None and (brief.get('by') or '') == '의장' and not any('C' in str(s.get('seat', '')) for s in seats if isinstance(s, dict)):
        out.append(_f('brief.seats', '분석가 C(변방 자리) 메모 없음', 'judge'))
    return out


# ── Brief 노출 ──
def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def exposure_check(brief, locked=False):
    """→ (fail, fix, warn). 대기판은 rule·sib가 토큰이어도 됨. 잠근 판은 rule·brief 숫자."""
    fail, fix, warn = [], [], []
    ex = (brief or {}).get('exposure')
    if not isinstance(ex, dict):
        return [_f('brief.exposure', '노출 칸 빠짐', 'judge')], fix, warn
    by = (brief or {}).get('by')
    for m in MODELS:
        e = ex.get(m)
        w = f'brief.exposure.{m}'
        if not isinstance(e, dict):
            fail.append(_f(w, f'{m} 칸 빠짐', 'judge'))
            continue
        dp = e.get('dev_pp')
        if dp in (None, ''):
            dp = 0
        if _num(dp) is None:
            fail.append(_f(f'{w}.dev_pp', 'dev_pp는 숫자(%p)', 'judge'))
            continue
        if abs(dp) > BAND_PP:
            (warn if locked else fix).append(_f(f'{w}.dev_pp', f'±{BAND_PP}%p 넘음({dp}) — 잠금 때 잘림', 'judge'))
        if dp != 0 and by != '규칙값':
            if not (e.get('why') or '').strip():
                fix.append(_f(f'{w}.why', '이탈하면 이유 필수', 'judge'))
            if not e.get('pid'):
                fix.append(_f(f'{w}.pid', '이탈하면 반증 예측 id 필수', 'judge'))
        if locked:
            if _num(e.get('rule')) is None:
                fail.append(_f(f'{w}.rule', '규칙값이 숫자가 아님(토큰 못 채움)', 'code'))
            elif _num(e.get('brief')) is None:
                fail.append(_f(f'{w}.brief', 'brief 숫자 없음(apply_exposure 안 돎)', 'code'))
        else:
            r = e.get('rule')
            if not (_num(r) is not None or (isinstance(r, str) and TOK_RE.fullmatch(r.strip()))):
                fix.append(_f(f'{w}.rule', 'rule은 토큰 ⟦model:…|rule|num0⟧', 'judge'))
    return fail, fix, warn


def apply_exposure(brief):
    """잠금 때(numfill 뒤): brief = rule + dev_pp. |dev_pp|>10 자르고 경고, 0~100 밖 자르고 경고. → (brief, warns[str])"""
    b = json.loads(json.dumps(brief))
    warns = []
    for m in MODELS:
        e = (b.get('exposure') or {}).get(m)
        if not isinstance(e, dict):
            continue
        r = _num(e.get('rule'))
        dp = _num(e.get('dev_pp')) if e.get('dev_pp') not in (None, '') else 0
        if r is None or dp is None:
            warns.append(f'{m}: rule·dev_pp 숫자 아님 — brief 계산 못 함')
            continue
        if abs(dp) > BAND_PP:
            warns.append(f'{m}: dev_pp {dp} → ±{BAND_PP}로 자름')
            dp = BAND_PP if dp > 0 else -BAND_PP
        v = r + dp
        if v < 0 or v > 100:
            warns.append(f'{m}: 규칙값 {r}+{dp}={v}가 0~100 밖 — 자름')
            v = min(100, max(0, v))
            dp = v - r
        if _num(e.get('brief')) is not None and e['brief'] != v:
            warns.append(f'{m}: 손으로 쓴 brief {e["brief"]} 대신 rule+dev_pp {v}(dev_pp가 이김)')
        e['dev_pp'], e['brief'] = dp, v
    return b, warns


def rule_only_brief(today=None, regime_pctile=None):
    """판단이 끝내 없을 때의 Brief — 규칙값 숫자만, 문장은 쓰지 않는다(by '규칙값', 화면이 '판단 빠짐' 표기)."""
    if today is None or isinstance(today, str):
        path = today or numfill.MODEL_PATH
        today = json.load(open(path, encoding='utf-8'))
    ex = {}
    for m in MODELS:
        p = (today.get('portfolios') or {}).get(m) or {}
        r = round(p['exposure'] * 100) if isinstance(p.get('exposure'), (int, float)) else None
        sib = p.get('sib')
        ex[m] = {'rule': r, 'sib': sib if isinstance(sib, list) else None, 'brief': r, 'dev_pp': 0, 'why': '', 'pid': None}
    return {'regime': {'name': '', 'pctile': regime_pctile, 'why': ''}, 'exposure': ex, 'by': '규칙값', 'fallback': True}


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
    for m in MODELS:
        e = ((brief or {}).get('exposure') or {}).get(m) or {}
        if e.get('pid') and e['pid'] not in ids:
            bad.append(_f(f'brief.exposure.{m}.pid', f'반증 예측 id가 preds에 없음: {e["pid"]}', 'judge'))
    return bad


# ── 한 번에 ──
def run(front, brief=None, mode='pre', gist=None, min_off=MIN_OFF, ed=None, asof=None, rehearsal=None, cards=None):
    locked = mode == 'lock'
    fail, warn, fix = [], [], []
    ch = {}
    # 숫자
    hf, hw = hand_numbers(front, brief)
    fail += [_f(p, f'사실 칸 손 숫자 {h}') for p, h in hf]
    warn += [_f(p, f'손 숫자(경고) {h}', 'judge' if p.startswith('brief') else 'front') for p, h in hw]
    if locked:
        lf, lw = leftovers(front, brief)
    elif asof:
        lf, lw = token_errors(front, brief, asof, cards)
    else:
        lf, lw = [], []
    fail += [_f(p, f'숫자 못 채움 {h}') for p, h in lf]
    warn += [_f(p, f'숫자 못 채움(경고) {h}') for p, h in lw]
    ch['nums'] = 'ok' if not (hf or lf) else 'fail'
    ch['bare'] = sum(len(h) for _, h in hf + hw)
    ch['missing'] = sum(len(h) for _, h in lf + lw)
    if front is not None:
        sf, sx = hot_shape(front)
        fail += sf
        fix += sx
        n_off, ok_off = off_axis(front, min_off)
        ch['off_axis'] = n_off
        if not ok_off:
            fail.append(_f('front.hot', f'축 밖 {n_off}건 < {min_off}건 — select.py check'))
        stf, stx, nd = street_check(front)
        fail += stf
        fix += stx
        ch['street_diff'] = nd
        cc = contra_check(front)
        ch['contra'] = 'ok' if not cc else 'fail'
        fail += cc
        mm = meaning_check(front)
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
        ef, ex, ew = exposure_check(brief, locked)
        fail += ef
        fix += ex
        warn += ew
        ch['exposure_band'] = 'ok' if not (ef or ex or ew) else ('fail' if ef else 'fix')
        if brief.get('by') not in ('의장', '편집장 대체', '규칙값'):
            fix.append(_f('brief.by', "by는 '의장'·'편집장 대체'·'규칙값'", 'judge'))
        if not isinstance(brief.get('regime'), dict):
            fail.append(_f('brief.regime', '국면 칸 빠짐', 'judge'))
    else:
        warn.append(_f('brief', 'Brief 원고 없음 — 잠금 때 규칙값 대체(rule_only_brief)', 'judge'))
        ch['exposure_band'] = 'none'
    pb = predict_check(front, brief, ed, asof, rehearsal)
    ch['predict'] = 'ok' if not pb else 'fail'
    (fail if locked else fix).extend(pb)
    return {'mode': mode, 'ok': not fail, 'fail': fail, 'warn': warn, 'fix': fix, 'checks': ch}


# ── 시험 ──
def selftest():
    sample = os.path.join(numfill.HUB, 'core', 'brief', 'sample', '2026-12-08.json')
    doc = json.load(open(sample, encoding='utf-8'))
    front, brief = split(doc)
    r = run(front, brief, mode='pre', ed='2026-12-08', rehearsal=True)
    assert r['checks']['off_axis'] >= 3 and r['checks']['bare'] == 0, (r['checks'], r['warn'][:3])
    assert not [x for x in r['fail'] if '손 숫자' in x['what']], r['fail']
    # 손 숫자를 사실 칸에 치면 실패, 의미 칸이면 경고
    bad = json.loads(json.dumps(front))
    bad['hot'][0]['fact'][0] = '나스닥100은 26,895.4로 2.6% 내렸다.'
    bad['hot'][0]['meaning'] += ' 3.5% 더 빠질 수 있다.'
    r2 = run(bad, brief, mode='lock')
    assert not r2['ok'] and any('사실 칸 손 숫자' in x['what'] for x in r2['fail']) and any('손 숫자(경고)' in x['what'] for x in r2['warn'])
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
    # 노출: rule+dev_pp, 자르기
    b = json.loads(json.dumps(brief))
    for m, (r_, d_) in zip(MODELS, ((40, 0), (60, 15), (3, -5))):
        b['exposure'][m].update(rule=r_, dev_pp=d_, why='x', pid='P-brief-2026-12-08-2')
    b2, ws = apply_exposure(b)
    assert b2['exposure']['Keel']['brief'] == 40 and b2['exposure']['Alpha']['brief'] == 70 and b2['exposure']['Alpha']['dev_pp'] == 10
    assert b2['exposure']['Spinnaker']['brief'] == 0 and len(ws) == 2, ws
    assert not exposure_check(b2, locked=True)[0]
    # 금지어·블라인드·안내 문구
    f3 = json.loads(json.dumps(front))
    f3['hot'][2]['meaning'] = '지금은 비중 확대 할 때다. 우리 보유 종목에 좋다. 자세한 내용은 준비 중'
    r3 = run(f3, brief)
    assert r3['checks']['banned'] >= 2 and r3['checks']['blind'] is False
    # 반대 리포트 없음
    f4 = json.loads(json.dumps(front))
    for s in f4['street']:
        s['same_as_us'] = True
    assert any('반대 리포트' in x['what'] for x in run(f4, brief)['fail'])
    f4['contra_none'] = '반대 시각 없음(후보 0)'
    assert not any('반대 리포트' in x['what'] for x in run(f4, brief)['fail'])
    rb = rule_only_brief({'portfolios': {'Keel': {'exposure': 0.4}, 'Alpha': {'exposure': 0.0}, 'Spinnaker': {'exposure': 0.25}}})
    assert rb['by'] == '규칙값' and rb['exposure']['Spinnaker']['brief'] == 25 and rb['regime']['why'] == ''
    print('checks selftest 통과 — 시험 판 pre:', json.dumps(r['checks'], ensure_ascii=False))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        return selftest()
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
    for p in a.files:
        f, b = split(json.load(open(p, encoding='utf-8')))
        front, brief = f or front, b or brief
    gist = json.load(open(a.gist, encoding='utf-8')) if a.gist else None
    cards = []
    for p in a.cards or []:
        d = json.load(open(p, encoding='utf-8'))
        cards += d.get('cards', []) if isinstance(d, dict) else d
    r = run(front, brief, a.mode, gist, a.min_off, a.ed, a.asof, True if a.rehearsal else None, cards or None)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r['ok'] else 1)


if __name__ == '__main__':
    main()
