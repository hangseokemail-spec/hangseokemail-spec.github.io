#!/usr/bin/env python3
"""판단 장부(면 장부) 시나리오 `rule` 채점 — 12/9 제미나이 기획 검토 4 채택(core/thesis/FRAMES.md 1절 rule 칸).

말로 된 시나리오는 채점이 안 된다. 시나리오마다 코드가 판정할 식 `rule`을 두고, 다음 확인일(next_check)이 지나면
서버가 공동 풀에서 값을 읽어 참·거짓을 가린 뒤 브라이어로 채점한다(토큰 0).

rule 문법(한 줄):
  항 = 이름 부등호 수 | chg(이름) 부등호 수 | rel(이름, 기준이름) 부등호 수
       이름 = numfill 계열(별칭 us10y·hy_oas, 원천:이름 px:MU·fred:DGS10·twse:rev_watch_yoy …)
              또는 논리 카드 지표 id(core/thesis/indicators.json — ai.capex_ocf: 카드의 지금 값, 지난 값 없음)
       chg = 면을 고친 날(updated, 없으면 born) 대비 % 변화 · rel = chg(이름) − chg(기준이름) (%p)
     | line(L-…) 부등호 수 | line(L-…)   — 연결 고리 상태(core/thesis/lines_status.json, lines.py): 켜짐=1·꺼짐·쉼=0·자료 없음=판정 불가
                                            (부등호 없이 쓰면 ==1. 12/9 D-hq-2026-12-09-2)
  식 = 항 & 항 … | 항 & 항 …      (& 가 | 보다 먼저)        예: "twse:rev_watch_yoy>30 & ai.capex_ocf<1.0"
채점: 시나리오마다 따로 예·아니오(브라이어 (p−o)²) + 참이 정확히 하나면 여러 갈래 브라이어 Σ(p−o)².
      참이 0개(빈틈)·2개 이상(겹침)이면 여러 갈래 점수는 비우고 note에 적는다(GPT 검토: 셋이 모든 결과를 덮고 합이 1이어야).
      rule 빈칸·모르는 이름·값 없음은 그 시나리오 '판정 불가' — 사유를 남긴다.

    python3 core/thesis/frame_score.py run  --dir <seoks-ledger>/frames [--today D] [--no-roll]   # 확인일 지난 면 채점 → frames/scores.jsonl(추가만)
                                                                                  #  + roll: 새 rev가 없으면 코드가 이어 예측(12/25)
    python3 core/thesis/frame_score.py seed --dir <seoks-ledger>/frames               # 씨앗 면의 시나리오에 빈 rule 칸 넣기(한 번)
    python3 core/thesis/frame_score.py check "<rule>"                                 # 식 문법만 검사
    python3 core/thesis/frame_score.py check --frame <면.json>                         # 등록 검사(12/13 GPT 검토 12) — 0 통과, 1 거절
    python3 core/thesis/frame_score.py apply --dir <frames> --patch <면 고침.json> [--hub <허브> --sat <토>]   # 수정안 반영(기준 rev 맞을 때만)
    python3 core/thesis/frame_score.py selftest

12/13 GPT 검토 반영(결정 11·12, core/council/2026-12-13-gpt63-review/결정.md):
  12 등록 검사 validate() — rule 구문·이름(풀 계열·카드 지표·고리)·0≤p≤1·합 1·would_break, 그리고 각 문턱의 아래·같음·위
     모든 조합에서 참인 갈래가 정확히 하나(겹침·빈틈 거절). 독립 지표가 섞여 조합이 너무 많으면 `rule: "else"`(나머지 전부) 갈래를 둔다.
  11 최초 발행 예측 보관 — frames/origins.jsonl(추가만): id·rev·기준 시각·기준값·확률 전체·rule·확인일·지문. 채점은 이 보관본으로
     원래 만기에 한다(면 파일을 고쳐도 옛 rev는 옛 rule·옛 확률·옛 기준값으로). 같은 면에서 기간이 겹치는 rev는 최초 것만
     정식 표본(official), 나머지는 변화 분석용. rev를 안 올리고 내용을 바꾸면 'frame-mismatch' 줄만 남기고 채점하지 않는다.
공개 쪽(허브 scorecard.json frames 칸)에는 public_summary()의 숫자만 — 면 이름·주장·rule은 비공개 장부에만.
"""
import datetime as dt
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
KST = dt.timezone(dt.timedelta(hours=9))
NAME = r'[A-Za-z0-9_:\.\^=\-]+'
TERM = re.compile(rf'^\s*(?:(chg|rel|level)\(\s*({NAME})\s*(?:,\s*({NAME})\s*)?\)|({NAME}))\s*(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?)\s*$')
LINE_TERM = re.compile(r'^\s*line\(\s*(L-[A-Za-z0-9\-]+)\s*\)\s*(?:(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?))?\s*$')
LINES_STATUS = os.path.join(HERE, 'lines_status.json')
OPS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '<': lambda a, b: a < b, '==': lambda a, b: abs(a - b) < 1e-9}


def parse(rule):
    """→ [[항,…](그리고),…](또는). 항 = {f, name, vs, op, value}. 틀리면 ValueError."""
    if not rule or not str(rule).strip():
        raise ValueError('rule 빈칸')
    out = []
    for grp in str(rule).split('|'):
        terms = []
        for t in grp.split('&'):
            lm = LINE_TERM.match(t)
            if lm:
                terms.append({'f': 'line', 'name': lm.group(1), 'vs': None, 'op': lm.group(2) or '==', 'value': float(lm.group(3) or 1)})
                continue
            m = TERM.match(t)
            if not m:
                raise ValueError(f'읽을 수 없는 항: {t.strip()}')
            f, n1, vs, n2, op, v = m.groups()
            f = f or 'level'
            if f == 'rel' and not vs:
                raise ValueError(f'rel에는 기준 이름이 필요: {t.strip()}')
            terms.append({'f': f, 'name': n1 or n2, 'vs': vs, 'op': op, 'value': float(v)})
        out.append(terms)
    return out


_IND = None


def indicators():
    global _IND
    if _IND is None:
        try:
            _IND = json.load(open(os.path.join(HERE, 'indicators.json'), encoding='utf-8')).get('ids') or {}
        except (OSError, ValueError):
            _IND = {}
    return _IND


def _card_value(name, cards_dir):
    ax, _, iid = name.partition('.')
    try:
        c = json.load(open(os.path.join(cards_dir, f'{ax}.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return None, '카드 파일 없음'
    if not isinstance(c, dict):
        return None, '카드 모양이 틀림'
    for i in c.get('indicators') or []:
        if i.get('id') == iid:
            v = i.get('value')
            return (float(v), str(c.get('made', ''))[:10]) if isinstance(v, (int, float)) else (None, '카드 값 없음')
    return None, '카드에 지표 없음'


def series_rows(name, upto):
    import numfill
    sp = numfill.spec_of(name)
    if not sp:
        return None
    rows, _, _ = numfill.load_rows(sp['series'], upto)
    return rows


def _at(rows, d):
    v = [x for x in rows if x[0] <= d]
    return v[-1] if v else None


_LS = None
_TODAY = None     # run()이 정함 — 확인일이 오늘보다 앞이면 '지금 상태'가 아니라 그날 찍어 둔 기록(now_hist)으로만 판정(12/25 아스트라 2)
_HIST = {}        # 날 → {'lines': {id: state}, 'cards': {name: [값, made]}} (frames/now_hist.jsonl)


def _late(day):
    # 채점 기준일을 안 정하고 직접 불러도(새 프로세스의 score_frame) 지난 날은 그날 기록으로만(12/25 아스트라 2-5)
    return day < (_TODAY or dt.datetime.now(KST).strftime('%Y-%m-%d'))


def line_states():
    global _LS
    if _LS is None:
        try:
            _LS = json.load(open(LINES_STATUS, encoding='utf-8')).get('lines') or {}
        except (OSError, ValueError):
            _LS = {}
    return _LS


def line_value(lid, states=None):
    """켜짐 1 · 꺼짐·쉼 0 · 자료 없음·모름 None"""
    v = (states if states is not None else line_states()).get(lid)
    st = v if isinstance(v, str) else (v or {}).get('state')   # now_hist는 {id: 상태 글자}
    return 1.0 if st == '켜짐' else (0.0 if st in ('꺼짐', '쉼') else None)


def eval_line_rule(rule, states=None):
    """line(L-…) 항만으로 된 식을 고리 상태로 판정 → 참|거짓|None(세 값 논리). 다른 항이 섞이면 그 항은 판정 불가."""
    try:
        tree = parse(rule)
    except ValueError:
        return None
    groups = []
    for terms in tree:
        vals = []
        for t in terms:
            v = line_value(t['name'], states) if t['f'] == 'line' else None
            vals.append(None if v is None else OPS[t['op']](v, t['value']))
        groups.append(False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None))
    if any(g is True for g in groups):
        return True
    if all(g is False for g in groups):
        return False
    return None


def eval_term(t, day, ref, cards_dir=None, base=None):
    """→ (참|거짓|None, 사유 또는 값). base = 보관본 기준값 {이름: 값}(있으면 풀의 기준일 값 대신 — 풀이 고쳐져도 출발점 고정)"""
    if t['f'] == 'line':
        if _late(day):
            h = _HIST.get(day)
            if h is None:
                return None, f'{t["name"]}: 확인일 {day}의 고리 기록 없음 — 보류(뒤에 켜진 상태로 앞날을 판정하지 않음)'
            v = line_value(t['name'], h.get('lines') or {})
        else:
            v = line_value(t['name'])
        if v is None:
            return None, f'{t["name"]}: 고리 상태 자료 없음'
        return OPS[t['op']](v, t['value']), v
    if t['name'] in indicators():
        if t['f'] != 'level':
            return None, f'{t["name"]}: 카드 지표는 지금 값만(chg·rel 안 됨)'
        if not cards_dir:
            return None, f'{t["name"]}: 논리 카드 위치 모름'
        v, why = _card_value(t['name'], cards_dir)
        if _late(day) and (v is None or why > day):
            h = (_HIST.get(day) or {}).get('cards') or {}
            if t['name'] not in h:
                return None, f'{t["name"]}: 확인일 {day}의 카드 기록 없음 — 보류'
            v, why = h[t['name']]
        if v is None:
            return None, f'{t["name"]}: {why}'
        if why < day:
            return None, f'{t["name"]}: 카드가 {why} 것(확인일 {day}보다 옛것)'
        return OPS[t['op']](v, t['value']), round(v, 4)
    rows = series_rows(t['name'], day)
    if rows is None:
        return None, f'{t["name"]}: 모르는 이름'
    if not rows:
        return None, f'{t["name"]}: 풀에 값 없음'
    if rows[-1][0] < day and t['f'] != 'level':
        return None, f'{t["name"]}: {day} 값 아직 없음'
    last = _at(rows, day)
    if t['f'] == 'level':
        return OPS[t['op']](last[1], t['value']), round(last[1], 4)
    if base is not None and t['name'] in base and not isinstance(base[t['name']], (int, float)):
        return None, f'{t["name"]}: 보관 때 기준값 없음(판정 불가 — 풀에서 다시 읽지 않음)'
    b0 = (base or {}).get(t['name'])
    r0 = (ref, b0) if isinstance(b0, (int, float)) else _at(rows, ref)
    if not r0 or not r0[1]:
        return None, f'{t["name"]}: 기준일 {ref} 값 없음'
    x = (last[1] / r0[1] - 1) * 100
    if t['f'] == 'rel':
        vr = series_rows(t['vs'], day)
        if not vr:
            return None, f'{t["vs"]}: 모르는 이름·값 없음'
        if base is not None and t['vs'] in base and not isinstance(base[t['vs']], (int, float)):
            return None, f'{t["vs"]}: 보관 때 기준값 없음(판정 불가)'
        bv = (base or {}).get(t['vs'])
        a, b = ((ref, bv) if isinstance(bv, (int, float)) else _at(vr, ref)), _at(vr, day)
        if not a or not b or not a[1]:
            return None, f'{t["vs"]}: 날짜 값 없음'
        x -= (b[1] / a[1] - 1) * 100
    return OPS[t['op']](x, t['value']), round(x, 4)


def eval_rule(rule, day, ref, cards_dir=None, base=None):
    """→ (참|거짓|None, 사유). 세 값 논리 — 그리고에서 거짓 하나면 거짓, 또는에서 참 하나면 참."""
    if is_else(rule):
        return None, 'else 갈래 — 다른 갈래로 정함'
    try:
        tree = parse(rule)
    except ValueError as e:
        return None, str(e)
    groups = []
    whys = []
    for terms in tree:
        vals = []
        for t in terms:
            ok, info = eval_term(t, day, ref, cards_dir, base)
            vals.append(ok)
            whys.append(f'{t["f"]}({t["name"]}{"," + t["vs"] if t["vs"] else ""}){t["op"]}{t["value"]:g}: {info}')
        groups.append(False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None))
    if any(g is True for g in groups):
        return True, ' · '.join(whys)
    if all(g is False for g in groups):
        return False, ' · '.join(whys)
    return None, ' · '.join(whys)


MAX_AHEAD_D = 92   # 면 확인일 상한 3개월(final.md 10절 — 석스님 12/9 17:09, 기본 2개월)


def horizon_err(fr):
    """next_check가 기준일(updated·born)에서 3개월 넘게 앞이면 거부 사유, 아니면 None."""
    day = str(fr.get('next_check') or '')[:10]
    ref = str(fr.get('updated') or fr.get('born') or '')[:10]
    try:
        gap = (dt.date.fromisoformat(day) - dt.date.fromisoformat(ref)).days
    except ValueError:
        return None
    return f'next_check {day}가 기준일 {ref}에서 {gap}일 — 앞보기 상한 3개월({MAX_AHEAD_D}일) 넘음(거부, 3개월 안으로 다시 잡을 것)' if gap > MAX_AHEAD_D else None


ELSE_WORDS = ('else', '나머지', '그 밖')


def is_else(rule):
    return str(rule or '').strip().lower() in ELSE_WORDS


def _var_key(t):
    return (t['f'], t['name'], t.get('vs'))


def _term_true(t, vals):
    return OPS[t['op']](vals[_var_key(t)], t['value'])


def _rule_true(tree, vals):
    return any(all(_term_true(t, vals) for t in terms) for terms in tree)


def _name_known(t):
    """구문·단위 검사의 '이름' 몫 — 풀 계열·카드 지표·고리 중 하나여야. 카드 지표는 지금 값만(chg·rel 안 됨)."""
    if t['f'] == 'line':
        return None if t['name'] in known_lines() else f'{t["name"]}: 고리 사전(lines.json)에 없는 고리'
    names = [t['name']] + ([t['vs']] if t.get('vs') else [])
    for n in names:
        if n in indicators():
            if t['f'] != 'level':
                return f'{n}: 카드 지표는 지금 값만(chg·rel 안 됨)'
            continue
        try:
            import numfill
            if not numfill.spec_of(n):
                return f'{n}: 모르는 이름(풀 계열·카드 지표 아님)'
        except Exception as e:  # noqa: BLE001 — 이름을 확인 못 하면 통과시키지 않음(두 번째 시각 12)
            return f'{n}: 이름 확인 실패({type(e).__name__})'
    return None


_KL = None


def known_lines():
    global _KL
    if _KL is None:
        try:
            d = json.load(open(os.path.join(HERE, 'lines.json'), encoding='utf-8'))
            _KL = {x.get('id') for x in d.get('lines') or [] if isinstance(x, dict)}
        except (OSError, ValueError):
            _KL = set()
    return _KL


ID_RE = re.compile(r'^F-[A-Za-z0-9][A-Za-z0-9\-]{0,63}$')


def structure_err(fr):
    """지문·검사 전에 모양부터(두 번째 시각 4) — 틀리면 사유 문자열."""
    if not isinstance(fr, dict):
        return '면이 객체가 아님'
    if not isinstance(fr.get('id'), str) or not ID_RE.match(fr['id']):
        return f'면 id 형식이 틀림({fr.get("id")!r} — F-영문숫자-)'
    if isinstance(fr.get('rev'), bool) or not isinstance(fr.get('rev'), int):
        return f'rev가 정수가 아님({fr.get("rev")!r})'
    scs = fr.get('scenarios')
    if not isinstance(scs, list) or not all(isinstance(x, dict) for x in scs):
        return '시나리오가 객체 배열이 아님'
    return None


MAX_COMBOS = 200000


def validate(fr, names=True):
    """면 등록 검사(12/13 GPT 검토 12) → 사유 목록(빈 목록 = 통과). 겹침·빈틈·합·범위·구문 어느 하나라도 걸리면 등록 거절."""
    errs = []
    se = structure_err(fr)
    if se:
        return [se]
    scs = fr.get('scenarios')
    if not isinstance(scs, list) or len(scs) < 2:
        return ['시나리오가 둘 이상이어야 함']
    nm = [sc.get('s') for sc in scs if isinstance(sc, dict)]
    if not all(isinstance(x, str) and x.strip() for x in nm):
        return ['갈래 이름(s)은 빈칸 아닌 글자여야 함']
    if len(set(nm)) != len(nm):
        return ['갈래 이름이 겹침']
    if not any(str(sc.get('would_break') or '').strip() for sc in scs if isinstance(sc, dict)):
        errs.append('would_break(무엇이 오면 버리나) 없음')
    he = horizon_err(fr)
    if he:
        errs.append(he)
    try:
        d_ref = dt.date.fromisoformat(str(fr.get('updated') or fr.get('born') or '')[:10])
        d_nc = dt.date.fromisoformat(str(fr.get('next_check') or '')[:10])
        if not d_ref < d_nc:
            errs.append(f'확인일 {d_nc}이 기준일 {d_ref} 뒤가 아님')
    except ValueError:
        errs.append('기준일(updated·born)·확인일(next_check)이 YYYY-MM-DD가 아님')
    ps, trees, elses = [], [], []
    for i, sc in enumerate(scs):
        nm = (sc or {}).get('s') or f'#{i + 1}'
        p = (sc or {}).get('p')
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1:
            errs.append(f'{nm}: 확률 p가 0~1 숫자가 아님({p!r})')
        else:
            ps.append(float(p))
        rule = str((sc or {}).get('rule') or '')
        if is_else(rule):
            elses.append(i)
            trees.append(None)
            continue
        try:
            tree = parse(rule)
        except ValueError as e:
            errs.append(f'{nm}: {e}')
            trees.append(None)
            continue
        if names:
            for terms in tree:
                for t in terms:
                    w = _name_known(t)
                    if w:
                        errs.append(f'{nm}: {w}')
        trees.append(tree)
    if len(elses) > 1:
        errs.append('else 갈래는 하나만')
    if len(ps) == len(scs) and abs(sum(ps) - 1) > 0.001:
        errs.append(f'확률 합 {sum(ps):.3f} — 1이어야 함')
    if errs:
        return errs
    # 겹침·빈틈 — 변수마다 문턱 아래·같음·위(+ 문턱 사이)를 모두 대 본다
    pts = {}
    for tree in trees:
        for terms in tree or []:
            for t in terms:
                pts.setdefault(_var_key(t), set()).add(t['value'])
    grid = []
    for k, thr in pts.items():
        if k[0] == 'line':
            grid.append((k, [0.0, 1.0]))
            continue
        v = sorted(thr)
        cand = {v[0] - 1 - abs(v[0]), v[-1] + 1 + abs(v[-1])}
        for x in v:   # 문턱 자체 + 바로 아래·위(부동소수 이웃) + 이웃 문턱 사이 가운데 — 가까운 두 문턱 사이 빈틈도 잡음(두 번째 시각 5)
            cand |= {math.nextafter(x, -math.inf), x, math.nextafter(x, math.inf)}
        for a, b in zip(v, v[1:]):
            m = a + (b - a) / 2
            if a < m < b:
                cand.add(m)
        grid.append((k, sorted(cand)))
    n = 1
    for _, c in grid:
        n *= len(c)
    if n > MAX_COMBOS:
        return [f'문턱 조합 {n}개 — 너무 많아 겹침·빈틈을 다 볼 수 없음(갈래 하나를 rule "else"로)']
    import itertools
    keys = [k for k, _ in grid]
    found = {}
    for combo in itertools.product(*[c for _, c in grid]):
        vals = dict(zip(keys, combo))
        hit = [i for i, tr in enumerate(trees) if tr is not None and _rule_true(tr, vals)]
        kind = '겹침' if len(hit) > 1 else ('빈틈' if not hit and not elses else None)
        if kind and kind not in found:
            where = ', '.join(f'{k[0]}({k[1]}{"," + k[2] if k[2] else ""})={v:g}' for k, v in vals.items())
            found[kind] = f'{kind} — ' + ('·'.join(str(scs[i].get('s')) for i in hit) if hit else '참인 갈래 없음') + f' ({where})'
            if len(found) == 2:
                break
    return [found[k] for k in ('겹침', '빈틈') if k in found]


def fingerprint(fr):
    import hashlib
    core = {'scenarios': [{k: sc.get(k) for k in ('s', 'p', 'rule')} for sc in fr.get('scenarios') or []],
            'next_check': fr.get('next_check'), 'ref': str(fr.get('updated') or fr.get('born') or '')[:10]}
    return hashlib.sha256(json.dumps(core, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def _base_values(fr, ref):
    """기준일(ref)의 풀 값 — chg·rel 이름마다(보관본에 고정). 못 읽으면 빈칸."""
    out = {}
    for sc in fr.get('scenarios') or []:
        if is_else(sc.get('rule')):
            continue
        try:
            tree = parse(sc.get('rule'))
        except ValueError:
            continue
        for terms in tree:
            for t in terms:
                if t['f'] in ('chg', 'rel'):
                    for nm in [t['name']] + ([t['vs']] if t.get('vs') else []):
                        if nm in out:
                            continue
                        try:
                            rows = series_rows(nm, ref)
                            r = _at(rows or [], ref)
                            out[nm] = r[1] if r else None
                        except Exception:  # noqa: BLE001
                            out[nm] = None
    return out


def _jsonl(path):
    rows = []
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try:
                rows.append(json.loads(ln))
            except ValueError:
                pass
    return rows


def freeze(fdir, now=None, write=True):
    """면 파일마다 지금 rev를 최초 발행 보관본으로(한 번만, 추가만). → 새 줄 목록.
    검사(validate)에 걸린 rev는 보관하지 않고 'frame-invalid' 줄. 같은 rev인데 내용이 다르면 'frame-mismatch'."""
    now = now or dt.datetime.now(KST).isoformat(timespec='minutes')
    path = os.path.join(fdir, 'origins.jsonl')
    old = _jsonl(path)
    seen = {(r.get('frame'), r.get('rev')): r for r in old if r.get('kind') in ('frame-origin', 'frame-invalid')}
    flagged = {(r.get('frame'), r.get('rev'), r.get('fp')) for r in old if r.get('kind') == 'frame-mismatch'}
    flagged |= {(r.get('frame'), 'struct', (r.get('why') or [''])[0]) for r in old if r.get('kind') == 'frame-invalid' and not r.get('fp')}
    # 보관본 이전(12/13 전) 채점 줄도 정식 기간으로 본다 — 같은 기간을 두 번 정식 평균에 넣지 않게(두 번째 시각 8)
    legacy = [{'kind': 'frame-origin', 'frame': r.get('frame'), 'official': True, 'ref': r.get('ref', ''), 'next_check': r.get('next_check', ''), 'rev': r.get('rev')}
              for r in _jsonl(os.path.join(fdir, 'scores.jsonl')) if r.get('kind') == 'frame-score' and 'official' not in r]
    new = []
    for p in sorted(glob.glob(os.path.join(fdir, '*.json'))):
        try:
            fr = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(fr, dict) or fr.get('state') == '버림':
            continue
        se = structure_err(fr)
        if se:
            fid = fr.get('id') if isinstance(fr.get('id'), str) else os.path.basename(p)
            if (fid, 'struct', se) not in flagged:
                r = {'kind': 'frame-invalid', 'frame': fid, 'rev': fr.get('rev') if isinstance(fr.get('rev'), int) else None, 'at': now, 'why': [se]}
                new.append(r)
                flagged.add((fid, 'struct', se))
            continue
        key, fp = (fr['id'], fr.get('rev')), fingerprint(fr)
        if key in seen and not (seen[key].get('kind') == 'frame-invalid' and seen[key].get('fp') != fp):   # 거절된 rev는 고치면 다시 검사
            prev = seen[key]
            if prev.get('kind') == 'frame-origin' and prev.get('fp') and prev['fp'] != fp and (key[0], key[1], fp) not in flagged:
                r = {'kind': 'frame-mismatch', 'frame': key[0], 'rev': key[1], 'fp': fp, 'at': now,
                     'why': 'rev를 올리지 않고 시나리오·확률·rule·확인일을 고침 — 보관본만 채점, 고친 내용은 rev+1로 다시 등록해야 함'}
                new.append(r)
                flagged.add((key[0], key[1], fp))
            continue
        errs = validate(fr)
        if errs:
            r = {'kind': 'frame-invalid', 'frame': key[0], 'rev': key[1], 'fp': fp, 'at': now, 'why': errs[:5]}
        else:
            ref = str(fr.get('updated') or fr.get('born') or '')[:10]
            nc = str(fr.get('next_check'))[:10]
            overl = [o for o in legacy + old + new if o.get('kind') == 'frame-origin' and o.get('frame') == key[0] and o.get('official')
                     and o.get('ref', '') < nc and ref < o.get('next_check', '')]
            try:
                late_reg = now[:10] >= nc or now[:10] > (dt.date.fromisoformat(ref) + dt.timedelta(days=2)).isoformat()
            except ValueError:
                late_reg = True
            r = {'kind': 'frame-origin', 'frame': key[0], 'rev': key[1], 'fp': fp, 'at': now, 'ref': ref, 'next_check': nc,
                 'base': _base_values(fr, ref), 'scenarios': [{k: sc.get(k) for k in ('s', 'p', 'rule')} for sc in fr['scenarios']],
                 'official': not overl and not late_reg, 'by': fr.get('by') or 'person'}
            if late_reg:
                r['late'] = '기준일 이틀 뒤·확인일 뒤에 처음 보관됨 — 답을 알고 낸 예측일 수 있어 정식 아님(12/25 아스트라 3)'
            if overl:
                r['revises'] = overl[0].get('rev')   # 같은 기간의 최초 예측 — 이 rev는 변화 분석용
        new.append(r)
        seen[key] = r
    if write and new:
        with open(path, 'a', encoding='utf-8') as fh:
            for r in new:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return new


def score_frame(fr, today, cards_dir=None, base=None):
    """확인일이 지났으면 채점 줄 하나(dict), 아니면 None. 확인일이 3개월 넘게 앞인 면은 채점하지 않고 거부 줄.
    fr는 면 파일 또는 보관본(origin — ref·next_check·scenarios·base)."""
    day = str(fr.get('next_check') or '')[:10]
    if not day or fr.get('state') == '버림':
        return None
    ref = str(fr.get('ref') or fr.get('updated') or fr.get('born') or '')[:10]
    err = horizon_err(dict(fr, updated=ref))
    if err:
        return {'kind': 'frame-reject', 'frame': fr.get('frame') or fr.get('id'), 'rev': fr.get('rev'), 'next_check': day, 'ref': ref, 'at': today, 'why': err}
    if day >= today:
        return None
    rows = []
    for sc in fr.get('scenarios') or []:
        p = sc.get('p')
        rule = sc.get('rule') or ''
        if not rule.strip():
            rows.append({'s': sc.get('s'), 'p': p, 'truth': None, 'state': '판정 불가', 'why': 'rule 빈칸'})
            continue
        if is_else(rule):
            rows.append({'s': sc.get('s'), 'p': p, 'truth': None, 'state': 'else', 'why': '다른 갈래가 모두 거짓이면 참'})
            continue
        t, why = eval_rule(rule, day, ref, cards_dir, base if base is not None else fr.get('base'))
        r = {'s': sc.get('s'), 'p': p, 'truth': t, 'state': '채점 완료' if t is not None else '판정 불가', 'why': why[:300]}
        rows.append(r)
    others = [r['truth'] for r in rows if r['state'] != 'else']
    for r in rows:
        if r['state'] == 'else':
            if any(t is True for t in others):
                r['truth'], r['state'] = False, '채점 완료'
            elif all(t is False for t in others):
                r['truth'], r['state'] = True, '채점 완료'
            else:
                r['state'] = '판정 불가'
    for r in rows:
        if r['truth'] is not None and isinstance(r.get('p'), (int, float)):
            r['brier'] = round((float(r['p']) - (1 if r['truth'] else 0)) ** 2, 4)
    out = {'kind': 'frame-score', 'frame': fr.get('frame') or fr.get('id'), 'rev': fr.get('rev'), 'next_check': day, 'ref': ref, 'at': today, 'scenarios': rows,
           'by': fr.get('by') or 'person'}
    # 그대로 예측(12/25 노선도 점검 1): 기준일에 참이던 갈래가 만기에도 참이라고 보는 예측. 갈래 식이 '지금 값이 문턱 위인가'라 2주 안에
    # 잘 안 바뀌므로, 성적은 이것과 견준 차이(skill = 그대로 브라이어 − 이 예측 브라이어, +면 그대로보다 나음)로만 낸다.
    # 기준일과 만기의 값 설명이 같으면(밑의 값이 새로 안 나옴) fresh=False — 정식 평균에서 뺀다.
    ref_rows, same_vals = {}, True
    for sc in fr.get('scenarios') or []:
        rule = sc.get('rule') or ''
        if not rule.strip() or is_else(rule):
            continue
        t0, w0 = eval_rule(rule, ref, ref, cards_dir, base if base is not None else fr.get('base'))
        ref_rows[sc.get('s')] = t0
        w1 = next((r['why'] for r in rows if r['s'] == sc.get('s')), None)
        if w1 is None or (w0 or '')[:300] != w1:
            same_vals = False
    els = [r['s'] for r in rows if is_else(next((x.get('rule') for x in fr.get('scenarios') or [] if x.get('s') == r['s']), ''))]
    tr0 = [k for k, v in ref_rows.items() if v is True]
    if not tr0 and els and ref_rows and all(v is False for v in ref_rows.values()):
        tr0 = els[:1]
    out['fresh'] = not same_vals
    if len(tr0) == 1:
        out['ref_true'] = tr0[0]
    if 'official' in fr:
        out['official'] = bool(fr['official'])
    ps = [r['p'] for r in rows if isinstance(r.get('p'), (int, float))]
    if ps and abs(sum(ps) - 1) > 0.02:
        out['note'] = f'확률 합 {sum(ps):.2f} — 1이 아님(갈래가 결과를 다 덮지 않거나 겹침)'
    truths = [r['truth'] for r in rows]
    if rows and all(t is not None for t in truths):
        k = sum(1 for t in truths if t)
        if k == 1 and len(ps) == len(rows):
            out['brier_multi'] = round(sum((r['p'] - (1 if r['truth'] else 0)) ** 2 for r in rows), 4)
            if out.get('ref_true'):
                bp = 0.0 if next(r['truth'] for r in rows if r['s'] == out['ref_true']) else 2.0
                out['brier_persist'] = bp
                out['skill'] = round(bp - out['brier_multi'], 4)
        else:
            out['note'] = (out.get('note', '') + ' · ' if out.get('note') else '') + ('참인 갈래 없음(빈틈)' if k == 0 else f'참인 갈래 {k}개(겹침)') + ' — 여러 갈래 점수 비움'
    return out


def read_score(fdir, sc):
    """새 소식 풀이 줄(frames/reads.jsonl — brain_read.py interpret)의 채점(12/25 아스트라 2차 반영).
    · 확인일 전날까지 적은 것만(확인일 당일·뒤는 결과를 볼 수 있음 — 2-1) · 기준일 앞은 뺌
    · 모든 갈래가 판정됐고 참이 정확히 하나일 때만(3-4)
    · 같은 소식(src)은 정보지마다 첫 풀이 하나로 고정(3-1) — 정보지별 비율은 그 정보지 안에서, 전체는 소식마다 '맞힌 정보지 몫'의 평균(순서와 무관 — 신규 8)"""
    rows_sc = sc.get('scenarios') or []
    truth = [x['s'] for x in rows_sc if x.get('truth') is True]
    decided = bool(rows_sc) and all(x.get('truth') is not None for x in rows_sc)
    nc = str(sc.get('next_check'))[:10]
    reads = sorted((r for r in _jsonl(os.path.join(fdir, 'reads.jsonl'))
                    if r.get('frame') == sc.get('frame') and r.get('rev') == sc.get('rev')), key=lambda r: str(r.get('at') or ''))
    first = {}
    for r in reads:
        d = str(r.get('at') or '')[:10]
        if not d or d >= nc or d < str(sc.get('ref') or '')[:10]:
            continue
        k = (r.get('pub') or '?', r.get('src') or (r.get('fact') or '')[:80])
        first.setdefault(k, r)   # 같은 정보지·같은 소식은 첫 풀이만(뒤에 쪽을 바꿔 다시 적어도 무시)
    if not first:
        return None
    if not decided or len(truth) != 1:
        return {'n': len(first), 'hit': None, 'why': '갈래가 모두 판정되지 않았거나 참이 하나가 아님 — 풀이 채점 보류'}
    by, ev = {}, {}
    for (pub, src), r in first.items():
        h = r.get('toward') == truth[0]
        b = by.setdefault(pub, [0, 0])
        b[0] += 1
        b[1] += h
        ev.setdefault(src, []).append(h)
    rates = {k: round(v[1] / v[0], 3) for k, v in by.items()}
    ev_rate = round(sum(sum(v) / len(v) for v in ev.values()) / len(ev), 3)
    return {'n': len(first), 'events': len(ev), 'hit': sum(v[1] for v in by.values()), 'truth': truth[0], 'rate': ev_rate,
            'by_pub': {k: {'n': v[0], 'hit': v[1], 'rate': rates[k]} for k, v in by.items()}}


def snapshot(fdir, today, cards_dir=None, write=True):
    """오늘 고리 상태·카드 지표 값을 frames/now_hist.jsonl에 하루 한 줄 — 늦게 채점할 때 그날 값으로 판정하려고."""
    path = os.path.join(fdir, 'now_hist.jsonl')
    old = {r.get('day'): r for r in _jsonl(path)}
    _HIST.clear()
    _HIST.update(old)
    if today in old:
        return old[today]
    if today != dt.datetime.now(KST).strftime('%Y-%m-%d'):
        return None   # 지난 날로 돌릴 때 오늘 상태를 그날 기록으로 남기지 않음(12/25 아스트라 2차)
    cards, lines_now = {}, {}
    for nm in indicators():
        try:
            v, made = _card_value(nm, cards_dir) if cards_dir else (None, '')
        except Exception:  # noqa: BLE001 — 카드 하나가 깨져도 기록·잇기는 계속(신규 3)
            continue
        if v is not None and made == today:
            cards[nm] = [v, made]
    try:
        lines_now = {k: (v or {}).get('state') if isinstance(v, dict) else None for k, v in (line_states() or {}).items()}
    except Exception:  # noqa: BLE001
        lines_now = {}
    row = {'day': today, 'lines': lines_now, 'cards': cards}
    _HIST[today] = row
    if write:
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def run(fdir, today=None, write=True):
    """① 면 파일의 새 rev를 보관(freeze) ② 확인일 지난 보관본을 그 보관본 그대로 채점(원래 만기). 같은 (면, rev, 확인일)은 한 번만."""
    global _TODAY
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    _TODAY = today
    snapshot(fdir, today, os.path.join(os.path.dirname(os.path.abspath(fdir)), 'thesis'), write)
    fz = freeze(fdir, write=write)
    path = os.path.join(fdir, 'scores.jsonl')
    done = set()
    for r in _jsonl(path):
        done.add((r.get('frame'), r.get('rev'), r.get('next_check')))
    cards_dir = os.path.join(os.path.dirname(os.path.abspath(fdir)), 'thesis')
    new = []
    for o in _jsonl(os.path.join(fdir, 'origins.jsonl')) + ([] if write else fz):
        if o.get('kind') != 'frame-origin':
            continue
        if (o.get('frame'), o.get('rev'), o.get('next_check')) in done or str(o.get('next_check') or '9999') >= today:
            continue   # 이미 채점했거나 아직 만기 전 — 풀을 읽지 않음(두 번째 시각 9)
        r = score_frame(o, today, cards_dir)
        if r and r.get('kind') == 'frame-score':
            rd = read_score(fdir, r)
            if rd:
                r['reads'] = rd
        if r and (r['frame'], r['rev'], r['next_check']) not in done:
            new.append(r)
            done.add((r['frame'], r['rev'], r['next_check']))
    if write and new:
        with open(path, 'a', encoding='utf-8') as fh:
            for r in new:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return new


ROLL_DAYS = 14      # 저절로 잇는 새 예측의 확인일(2주 — FRAMES.md 3절 '최대 3개월' 안, 매주 석코노미 고침보다 길게)


def _break_s(fr):
    """깨짐 갈래 하나 — 이름이 '깨짐'·'공포'인 갈래가 먼저, 없으면 would_break가 있는 갈래가 정확히 하나일 때만(4-3)."""
    named = [sc.get('s') for sc in fr.get('scenarios') or [] if sc.get('s') in ('깨짐', '공포')]
    if len(named) == 1:
        return named[0]
    wb = [sc.get('s') for sc in fr.get('scenarios') or [] if str(sc.get('would_break') or '').strip()]
    return wb[0] if len(wb) == 1 else None


def roll(fdir, today=None, write=True, scores=None, force=False, origins=None):
    """틀이 만기를 넘긴 채 멈추지 않게(12/25 석스님 "장기기억 … 프레임을 갖고 그 틀로 즉시 해석하고 미래를 예측 … 목적에 맞게").
    확인일이 지났고 사람·석코노미가 새 rev를 안 냈으면 코드가 rev+1(같은 갈래·rule, 기준일 오늘, 확인일 +14일).
    12/25 아스트라 검토 반영:
      · 갈래가 전부 판정 불가면 잇지 않는다(새 예측이 아님 — 까닭만 돌려줌) [1]
      · 확률 = (K·첫 사람 확률 + 맞은 횟수) / (K + 셈한 회차), K = 갈래 수 — 라플라스에 사람 앞선값. 셈은 값이 새로 나온 회차(fresh)만.
        출발값은 보관본(origins — 최초 발행값)이라 파일을 rev 없이 고친 값은 쓰지 않는다 [4·11]
      · 버림 후보는 앞 회차 채점도 깨짐일 때만(상태 글자가 아니라 채점 줄로) [7]
      · 파일 하나가 깨져도 나머지는 돈다 [8]
    토·일은 돌지 않는다(일 07:10 석코노미 수정안 먼저). → [(면 id, 새 rev|None, 요약)]"""
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    if dt.date.fromisoformat(today).weekday() in (5, 6) and not force:
        return []
    sc_rows = scores if scores is not None else _jsonl(os.path.join(fdir, 'scores.jsonl'))
    org = origins if origins is not None else _jsonl(os.path.join(fdir, 'origins.jsonl'))
    org_by = {(o.get('frame'), o.get('rev')): o for o in org if o.get('kind') == 'frame-origin'}
    by_frame = {}
    for r in sc_rows:
        if r.get('kind') == 'frame-score':
            by_frame.setdefault(r.get('frame'), {})[r.get('rev')] = r
    out = []
    for path in sorted(glob.glob(os.path.join(fdir, 'F-*.json'))):
        try:
            fr = json.load(open(path, encoding='utf-8'))
            if not isinstance(fr, dict) or fr.get('state') == '버림' or not isinstance(fr.get('rev'), int):
                continue
            nc = str(fr.get('next_check') or '')[:10]
            if not nc or nc >= today:
                continue
            hist = by_frame.get(fr['id']) or {}
            sc = hist.get(fr['rev'])
            if not sc:
                continue
            rows = {r['s']: r for r in sc.get('scenarios') or []}
            true_s = [k for k, r in rows.items() if r.get('truth') is True]
            blind = [f"{k}: {r.get('why', '')[:160]}" for k, r in rows.items() if r.get('state') == '판정 불가']
            if rows and len(blind) == len(rows):
                out.append((fr['id'], None, '갈래 전부 판정 불가 — 잇지 않음(자료부터): ' + ' / '.join(blind)[:300]))
                continue
            o = org_by.get((fr['id'], fr['rev'])) or {}
            if not o:
                out.append((fr['id'], None, '그 rev의 보관본 없음 — 잇지 않음'))
                continue
            if o.get('fp') and fingerprint(fr) != o['fp']:
                out.append((fr['id'], None, 'rev를 안 올리고 파일의 갈래·식·확률을 고침(보관본과 지문 다름) — 잇지 않음, 사람이 rev+1로 다시 등록'))
                continue
            src_p = {x['s']: x.get('p') for x in o.get('scenarios') or []}
            shape = sorted((x['s'], x.get('rule')) for x in o.get('scenarios') or [])
            same = sorted(k for (f, k), oo in org_by.items() if f == fr['id'] and isinstance(k, int)
                          and sorted((x['s'], x.get('rule')) for x in oo.get('scenarios') or []) == shape)
            # 갈래·식이 같은 보관본끼리만 한 줄기로 학습(사람이 갈래를 바꾸면 그 rev부터 새로 — 신규 7)
            first = org_by.get((fr['id'], same[0])) if same else None
            p0 = {x['s']: x.get('p') for x in ((first or {}).get('scenarios') or [])} or src_p
            new = json.loads(json.dumps(fr, ensure_ascii=False))
            orule = {x['s']: x.get('rule') for x in o.get('scenarios') or []}
            new['scenarios'] = [dict(x, p=src_p.get(x['s'], x.get('p')), rule=orule.get(x['s'], x.get('rule'))) for x in new['scenarios']]
            names = [x['s'] for x in new['scenarios']]
            K = len(names)
            cnt = {n: 0 for n in names}
            N = 0
            for rv, r in hist.items():
                if rv not in same or r.get('fresh') is not True or r.get('official') is False:
                    continue
                if not all(x.get('truth') is not None for x in r.get('scenarios') or []):
                    continue   # 갈래가 다 판정된 회차만(3-4)   # 값이 새로 나온 회차만 셈(fresh 칸이 없는 12/25 전 채점 줄도 셈 밖)
                tr = [x['s'] for x in r.get('scenarios') or [] if x.get('truth') is True]
                if len(tr) == 1 and tr[0] in cnt:
                    cnt[tr[0]] += 1
                    N += 1
            for x in new['scenarios']:
                bp = p0.get(x['s'])
                bp = float(bp) if isinstance(bp, (int, float)) else 1.0 / K
                x['p'] = round((K * bp + cnt[x['s']]) / (K + N), 3)
            drift = round(1 - sum(x['p'] for x in new['scenarios']), 3)
            if drift:
                i = max(range(K), key=lambda j: new['scenarios'][j]['p'])
                new['scenarios'][i]['p'] = round(new['scenarios'][i]['p'] + drift, 3)
            brk = _break_s(fr)
            prev = hist.get(fr['rev'] - 1)
            prev_true = [x['s'] for x in (prev or {}).get('scenarios') or [] if x.get('truth') is True]
            if brk and true_s == [brk]:
                new['state'] = '흔들림'
                if prev_true == [brk]:
                    new['drop_candidate'] = {'at': today, 'why': f'깨짐 갈래({brk})가 두 회차 연속 참(rev {fr["rev"] - 1}·{fr["rev"]}) — 버리거나 고쳐 세울지 사람이 정함'}
                else:
                    new.pop('drop_candidate', None)
            elif len(true_s) == 1:
                new['state'] = '살아 있음'
                new.pop('drop_candidate', None)
            new['rev'] = fr['rev'] + 1
            new['updated'] = today
            new['next_check'] = (dt.date.fromisoformat(today) + dt.timedelta(days=ROLL_DAYS)).isoformat()
            new['by'] = 'auto-roll'
            new['blind'] = blind or None
            new.setdefault('track', []).append({'at': today, 'rev': fr['rev'], 'true': true_s[0] if len(true_s) == 1 else None,
                                                 'fresh': sc.get('fresh'), 'skill': sc.get('skill'), 'blind': len(blind),
                                                 'counts': cnt, 'p_next': {x['s']: x['p'] for x in new['scenarios']}, 'by': 'auto-roll'})
            errs = validate(new)
            if errs:
                out.append((fr['id'], None, '검사 거절 — 잇지 않음: ' + ' / '.join(errs[:2])))
                continue
            if write:
                try:
                    cur = json.load(open(path, encoding='utf-8'))
                except (OSError, ValueError):
                    cur = None
                if cur != fr:   # 읽은 뒤 누가 고쳤으면(석코노미 수정안 등) 덮지 않음(4-1)
                    out.append((fr['id'], None, '읽은 뒤 파일이 바뀜 — 잇지 않음'))
                    continue
                tmp = path + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as fh:
                    json.dump(new, fh, ensure_ascii=False, indent=1)
                os.replace(tmp, path)
            out.append((fr['id'], new['rev'], f"{'맞은 갈래 ' + true_s[0] if len(true_s) == 1 else '일부 판정 불가'} → {new['state']}"
                        + (f" · 자료 없음 {len(blind)}" if blind else '') + (' · 버림 후보' if new.get('drop_candidate') else '')))
        except Exception as e:  # noqa: BLE001 — 틀 하나가 깨져도 나머지는 잇는다
            out.append((os.path.basename(path), None, f'건너뜀(파일 오류): {type(e).__name__}: {str(e)[:120]}'))
    return out


def _lock(fdir):
    """frames/ 쓰기는 한 번에 하나(채점·잇기·수정안 반영) — 프로세스 끝날 때 풀림(4-1). 윈도우(집 PC)는 msvcrt."""
    fh = open(os.path.join(fdir, '.lock'), 'a+')
    try:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX)
    except ImportError:
        import msvcrt
        import time
        fh.seek(0)
        for _ in range(600):
            try:
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(1)
        else:
            raise SystemExit('frames/.lock을 10분 동안 못 잡음 — 다른 채점이 도는 중')
    globals()['_LOCK_FH'] = fh


def apply_patch(fdir, patch, hub=None, sat=None, now=None):
    """석코노미 면 수정안 반영(12/13 GPT 검토 석코노미 fix 1) → (0 반영|2 이미 반영|1 거절, 사유).
    patch = {sat, base_rev, frame:{… rev = base_rev+1}} — 토 B가 week 묶음의 frames를 보고 만든 수정안(드라이브),
    일 A ⑥이 최종 claim·rival·decides와 대조해 승인(approved: true). 서버는 실제 공개된 판(issues/index.json의 그 토)일 때만 한 번 반영."""
    fr = (patch or {}).get('frame') or {}
    if patch.get('approved') is not True:
        return 1, '승인 안 됨(approved가 불리언 true가 아님) — 반영하지 않음'
    se = structure_err(fr)
    if se:
        return 1, '모양 거절: ' + se
    if hub and sat:
        idx = jload_safe(os.path.join(hub, 'core', 'seokonomy', 'issues', 'index.json')) or {}
        if not any(str(i.get('date')) == sat for i in idx.get('issues') or []):
            return 1, f'{sat} 판이 공개되지 않음 — 공개된 판의 수정안만 반영'
        if str(patch.get('sat')) != sat:
            return 1, f'수정안 판 {patch.get("sat")} ≠ 공개 판 {sat}'
        import hashlib
        hp = os.path.join(hub, 'core', 'seokonomy', 'hold', sat, 'seokonomy.json')
        try:
            got = hashlib.sha256(open(hp, 'rb').read()).hexdigest()
        except OSError:
            return 1, f'잠근 대기판 {hp} 없음 — 어느 원고가 나갔는지 모름'
        if patch.get('draft_sha') != got:
            return 1, f'승인한 원고 지문 {str(patch.get("draft_sha"))[:12]} ≠ 실제 잠근 대기판 {got[:12]} — 1차판 복구·후보 교체로 다른 원고가 나감(반영 안 함)'
    p = os.path.join(os.path.abspath(fdir), f'{fr["id"]}.json')
    if os.path.dirname(p) != os.path.abspath(fdir):
        return 1, '경로가 frames/ 밖'
    if str(fr.get('updated') or '')[:10] < str(sat or '')[:10]:
        return 1, f'updated {fr.get("updated")}가 공개 판 {sat}보다 앞'

    cur = jload_safe(p) if fr.get('id') else None
    cur_rev = int((cur or {}).get('rev') or 0)
    if cur and int(fr.get('rev') or 0) == cur_rev and fingerprint(cur) == fingerprint(fr):
        if not any(o.get('kind') == 'frame-origin' and o.get('frame') == fr['id'] and o.get('rev') == cur_rev for o in _jsonl(os.path.join(fdir, 'origins.jsonl'))):
            freeze(fdir, now=now)   # 지난번에 파일만 쓰고 보관이 빠졌으면 마저(두 번째 시각 10)
            return 0, f'{fr["id"]} rev {cur_rev} 보관 마저 함'
        return 2, '이미 반영됨'
    if int(patch.get('base_rev') or 0) != cur_rev:
        return 1, f'기준 rev {patch.get("base_rev")} ≠ 장부 rev {cur_rev} — 그사이 바뀐 면(다시 만들 것)'
    if int(fr.get('rev') or 0) != cur_rev + 1:
        return 1, f'새 rev는 {cur_rev + 1}이어야 함({fr.get("rev")})'
    errs = validate(fr)
    if errs:
        return 1, '등록 검사 거절: ' + ' / '.join(errs[:3])
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(fr, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)   # 쓰다 멈춰도 면 파일이 깨지지 않게
    freeze(fdir, now=now)
    return 0, f'{fr["id"]} rev {fr["rev"]} 반영·보관'


def jload_safe(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def seed(fdir):
    """씨앗 면 시나리오에 빈 rule 칸('' — 첫 인뎁스가 채움). 이미 있으면 그대로. → 고친 파일 수"""
    n = 0
    for p in sorted(glob.glob(os.path.join(fdir, '*.json'))):
        try:
            fr = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if not isinstance(fr, dict) or not isinstance(fr.get('scenarios'), list):
            continue
        ch = False
        for sc in fr['scenarios']:
            if isinstance(sc, dict) and 'rule' not in sc:
                sc['rule'] = ''
                ch = True
        if ch:
            json.dump(fr, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            n += 1
    return n


def public_summary(fdir):
    """공개 성적표용 숫자만(이름·주장 없음). 장부가 없으면 None."""
    path = os.path.join(fdir, 'scores.jsonl')
    frames = [p for p in glob.glob(os.path.join(fdir, '*.json'))]
    if not frames and not os.path.exists(path):
        return None
    rows = []
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try:
                rows.append(json.loads(ln))
            except ValueError:
                pass
    rej = {r.get('frame') for r in rows if r.get('kind') == 'frame-reject'}
    rows = [r for r in rows if r.get('kind') != 'frame-reject']
    revs = [r for r in rows if r.get('official') is False]          # 12/13 결정 11 — 같은 기간 개정본은 변화 분석용(정식 표본 밖)
    stale = [r for r in rows if r.get('official') is not False and r.get('fresh') is False]   # 밑의 값이 새로 안 나온 회차 — 정식 밖
    rows = [r for r in rows if r.get('official') is not False and r.get('fresh') is not False]
    org = _jsonl(os.path.join(fdir, 'origins.jsonl'))

    def _avg(xs):
        xs = [x for x in xs if x is not None]
        return round(sum(xs) / len(xs), 4) if xs else None
    by_split = {b: {'checks': len([r for r in rows if (r.get('by') or 'person') == b]),
                    'skill': _avg([r.get('skill') for r in rows if (r.get('by') or 'person') == b])} for b in ('person', 'auto-roll')}
    sc = [s for r in rows for s in r.get('scenarios') or []]
    bb = [s['brier'] for s in sc if s.get('brier') is not None]
    bm = [r['brier_multi'] for r in rows if r.get('brier_multi') is not None]
    no_rule = 0
    for p in frames:
        try:
            fr = json.load(open(p, encoding='utf-8'))
            no_rule += sum(1 for s in fr.get('scenarios') or [] if not str(s.get('rule') or '').strip())
        except (OSError, ValueError, AttributeError):
            pass
    return {'frames': len(frames), 'checks': len(rows), 'rejected_horizon': len(rej), 'scenarios_scored': len(bb), 'undecidable': sum(1 for s in sc if s.get('truth') is None),
            'brier_binary': round(sum(bb) / len(bb), 4) if bb else None, 'brier_multi': round(sum(bm) / len(bm), 4) if bm else None,
            'gap_or_overlap': sum(1 for r in rows if 'note' in r and ('빈틈' in r['note'] or '겹침' in r['note'])),
            'rule_blank': no_rule, '참고': True,
            'revisions_scored': len(revs), 'invalid_rev': sum(1 for r in org if r.get('kind') == 'frame-invalid'),
            'mismatch': sum(1 for r in org if r.get('kind') == 'frame-mismatch'),
            'stale_checks': len(stale), 'skill_vs_persist': _avg([r.get('skill') for r in rows]),
            'skill_n': sum(1 for r in rows if r.get('skill') is not None),
            'skill_all': _avg([r.get('skill') for r in rows + stale]), 'skill_all_n': sum(1 for r in rows + stale if r.get('skill') is not None),   # 값이 그대로인 회차까지 넣은 전체(신규 5)
            'by': by_split,
            'reads': sum((r.get('reads') or {}).get('n') or 0 for r in rows),
            'reads_checks': sum(1 for r in rows if (r.get('reads') or {}).get('rate') is not None),
            'reads_rate': _avg([(r.get('reads') or {}).get('rate') for r in rows]),   # 확인일마다 한 표본
            'auto_rolls': sum(1 for p in frames for t in (jload_safe(p) or {}).get('track') or [] if isinstance(t, dict) and t.get('by') == 'auto-roll'),
            'about': '판단 장부 시나리오 rule 채점(비공개 장부의 숫자만, 정식 표본 = 최초 발행 예측). rule_blank = 아직 식이 없는 시나리오 수(채점 불가) · revisions_scored = 같은 기간 개정본(변화 분석용) · invalid_rev = 등록 검사에 걸려 보관 안 한 rev'}


def selftest():
    import tempfile
    import numfill
    import prices
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'prices', 'bars'))

    def bars(sym, f):
        d, rs, i = dt.date(2026, 6, 1), [], 0
        while d <= dt.date(2026, 12, 31):
            if d.weekday() < 5:
                i += 1
                rs.append({'date': d.isoformat(), 'open': None, 'high': None, 'low': None, 'close': f(i), 'adjclose': f(i), 'volume': 1, 'div': 0, 'split': 0})
            d += dt.timedelta(days=1)
        prices.write_bars(os.path.join(tmp, 'prices', 'bars', prices.fname(sym) + '.csv'), rs)
    bars('MU', lambda i: 100.0 + i)
    bars('SMH', lambda i: 100.0 + 0.2 * i)
    numfill.use_fixture(tmp)
    assert len(parse('px:MU>1 & chg(px:MU)>0 | rel(px:MU,px:SMH)<0')) == 2
    assert parse('line(L-mem-1)')[0][0] == {'f': 'line', 'name': 'L-mem-1', 'vs': None, 'op': '==', 'value': 1.0}
    st = {'L-a': {'state': '켜짐'}, 'L-b': {'state': '꺼짐'}, 'L-c': {'state': '자료 없음'}}
    assert eval_line_rule('line(L-a)==1 & line(L-b)==0', st) is True
    assert eval_line_rule('line(L-c)==1 | line(L-b)==1', st) is None
    assert eval_line_rule('line(L-b) | line(L-a)==0', st) is False
    for bad in ('', 'px:MU >> 3', 'rel(px:MU)>0'):
        try:
            parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    ok, why = eval_rule('chg(px:MU)>0 & rel(px:MU,px:SMH)>0', '2026-12-18', '2026-12-11')
    assert ok is True, why
    ok, why = eval_rule('chg(px:MU)<0 | px:NOPE>1', '2026-12-18', '2026-12-11')
    assert ok is None and ('모르는 이름' in why or '값 없음' in why), why
    ok, _ = eval_rule('chg(px:MU)<0 & px:NOPE>1', '2026-12-18', '2026-12-11')
    assert ok is False
    fdir = os.path.join(tmp, 'ledger', 'frames')
    os.makedirs(fdir)
    os.makedirs(os.path.join(tmp, 'ledger', 'thesis'))
    json.dump({'axis': 'ai', 'made': '2026-12-18T06:45+09:00', 'indicators': [{'id': 'capex_ocf', 'value': 0.8}]},
              open(os.path.join(tmp, 'ledger', 'thesis', 'ai.json'), 'w'))
    assert eval_rule('chg(px:MU)>0 & ai.capex_ocf<1.0', '2026-12-18', '2026-12-11', os.path.join(tmp, 'ledger', 'thesis'))[0] is True
    fr = {'id': 'F-x', 'rev': 1, 'updated': '2026-12-11', 'next_check': '2026-12-18', 'state': '살아 있음',
          'scenarios': [{'s': '기본', 'p': 0.55, 'rule': 'chg(px:MU)>0 & chg(px:MU)<=20'},
                        {'s': '강세', 'p': 0.25, 'rule': 'chg(px:MU)>20'},
                        {'s': '깨짐', 'p': 0.20, 'rule': 'chg(px:MU)<=0', 'would_break': '값이 내리면'}]}
    assert validate(fr) == [], validate(fr)
    # 12/13 결정 12 — 등록 검사: 겹침·빈틈·합·범위·이름·else
    bad = json.loads(json.dumps(fr)); bad['scenarios'][0]['rule'] = 'chg(px:MU)>0 & ai.capex_ocf<1.0'
    e = validate(bad); assert any(x.startswith('겹침') for x in e), e                      # chg>20이면 기본·강세 둘 다 참
    bad['scenarios'][0]['rule'] = 'chg(px:MU)>0 & chg(px:MU)<=20 & ai.capex_ocf<1.0'
    e = validate(bad); assert e == [x for x in e if x.startswith('빈틈')] and e, e                      # capex≥1·0<chg≤20이면 참 없음
    bad['scenarios'].append({'s': '그 밖', 'p': 0.0, 'rule': 'else'})
    assert validate(bad) == [], validate(bad)                                         # else 갈래로 빈틈 메움
    g = json.loads(json.dumps(fr)); g['scenarios'][1]['rule'] = 'chg(px:MU)>=20'
    assert validate(g)[0].startswith('겹침')                                          # 문턱 '같음'에서 겹침
    g = json.loads(json.dumps(fr)); g['scenarios'][2]['rule'] = 'chg(px:MU)<0'
    assert validate(g)[0].startswith('빈틈')                                          # 문턱 '같음'(0)에서 빈틈
    g = json.loads(json.dumps(fr)); g['scenarios'][0]['p'] = 0.6
    assert any('확률 합' in x for x in validate(g))
    g['scenarios'][0]['p'] = 1.5
    assert any('0~1' in x for x in validate(g))
    g = json.loads(json.dumps(fr)); g['scenarios'][1]['rule'] = 'chg(px:MU)>20 & nope_alias>1'
    assert any('모르는 이름' in x for x in validate(g)), validate(g)
    g = json.loads(json.dumps(fr)); g['scenarios'][1]['rule'] = 'chg(ai.capex_ocf)>20'
    assert any('카드 지표' in x for x in validate(g)), validate(g)
    g = json.loads(json.dumps(fr)); del g['scenarios'][2]['would_break']
    assert any('would_break' in x for x in validate(g))
    json.dump(fr, open(os.path.join(fdir, 'F-x.json'), 'w'))
    json.dump({'id': 'F-seed', 'scenarios': [{'s': '기본'}, {'s': '깨짐', 'rule': 'x>1'}]}, open(os.path.join(fdir, 'F-seed.json'), 'w'))
    assert seed(fdir) == 1 and seed(fdir) == 0
    assert json.load(open(os.path.join(fdir, 'F-seed.json')))['scenarios'][0]['rule'] == ''
    # 12/13 결정 11 — 최초 예측 보관: F-x rev1 보관(정식), F-seed는 검사 거절
    fz = freeze(fdir, now='2026-12-11T07:00+09:00')
    o1 = [x for x in fz if x['frame'] == 'F-x'][0]
    assert o1['kind'] == 'frame-origin' and o1['official'] and o1['base']['px:MU'] is not None, o1
    assert [x['kind'] for x in fz if x['frame'] == 'F-seed'] == ['frame-invalid']
    assert freeze(fdir) == []                                                         # 같은 rev는 한 번만
    # rev를 안 올리고 확률을 고침 → mismatch 한 줄, 보관본은 그대로
    t = json.loads(json.dumps(fr)); t['scenarios'][0]['p'] = 0.50; t['scenarios'][1]['p'] = 0.30
    json.dump(t, open(os.path.join(fdir, 'F-x.json'), 'w'))
    assert [x['kind'] for x in freeze(fdir)] == ['frame-mismatch'] and freeze(fdir) == []
    # 수정안 반영(apply_patch) — 기준 rev·승인·공개 판 확인, 같은 기간 rev2는 변화 분석용
    json.dump(fr, open(os.path.join(fdir, 'F-x.json'), 'w'))
    r2 = json.loads(json.dumps(fr)); r2.update(rev=2, updated='2026-12-14', next_check='2026-12-28')
    r2['scenarios'][0]['p'], r2['scenarios'][1]['p'] = 0.35, 0.45
    hub = os.path.join(tmp, 'hub'); os.makedirs(os.path.join(hub, 'core', 'seokonomy', 'issues'))
    json.dump({'issues': [{'issue': 1, 'date': '2026-12-12'}]}, open(os.path.join(hub, 'core', 'seokonomy', 'issues', 'index.json'), 'w'))
    import hashlib
    hd = os.path.join(hub, 'core', 'seokonomy', 'hold', '2026-12-12'); os.makedirs(hd)
    open(os.path.join(hd, 'seokonomy.json'), 'w').write('{"v":1}')
    sha = hashlib.sha256(b'{"v":1}').hexdigest()
    pt = {'sat': '2026-12-12', 'base_rev': 1, 'frame': r2, 'draft_sha': sha}
    assert apply_patch(fdir, pt, hub, '2026-12-12')[0] == 1                          # 승인 없음
    assert apply_patch(fdir, dict(pt, approved='false'), hub, '2026-12-12')[0] == 1   # 문자열은 승인 아님
    pt['approved'] = True
    assert apply_patch(fdir, dict(pt, draft_sha='x'), hub, '2026-12-12')[0] == 1      # 다른 원고가 나감
    assert apply_patch(fdir, dict(pt, frame=dict(r2, id='F-../../x')), hub, '2026-12-12')[0] == 1   # 경로 밖
    assert apply_patch(fdir, pt, hub, '2026-12-19')[0] == 1                          # 공개 안 된 판
    assert apply_patch(fdir, dict(pt, base_rev=0), hub, '2026-12-12')[0] == 1        # 기준 rev 다름
    rc, why = apply_patch(fdir, pt, hub, '2026-12-12', now='2026-12-13T07:10+09:00')
    assert rc == 0, why
    assert apply_patch(fdir, pt, hub, '2026-12-12')[0] == 2                          # 두 번째는 이미 반영
    org = [x for x in _jsonl(os.path.join(fdir, 'origins.jsonl')) if x.get('kind') == 'frame-origin' and x['frame'] == 'F-x']
    assert [(x['rev'], x['official'], x.get('revises')) for x in org] == [(1, True, None), (2, False, 1)], org
    # 원래 만기 채점 — 면 파일은 rev2지만 rev1은 보관본(옛 확률·옛 rule)으로 12/18에
    new = run(fdir, today='2026-12-19')
    r = [x for x in new if x['frame'] == 'F-x']
    assert len(r) == 1 and r[0]['rev'] == 1 and r[0]['official'] is True, r
    assert [s['truth'] for s in r[0]['scenarios']] == [True, False, False], r
    assert abs(r[0]['brier_multi'] - ((0.45) ** 2 + 0.25 ** 2 + 0.2 ** 2)) < 1e-6, r
    assert run(fdir, today='2026-12-20') == []   # 같은 확인일은 한 번만
    r = run(fdir, today='2026-12-29')
    assert len(r) == 1 and r[0]['rev'] == 2 and r[0]['official'] is False, r        # rev2도 자기 만기에, 변화 분석용
    s = public_summary(fdir)
    assert s['frames'] == 2 and s['checks'] == 1 and s['revisions_scored'] == 1 and s['rule_blank'] == 1 and s['mismatch'] == 1 and s['invalid_rev'] == 1, s
    # 기준값 고정: 보관본 base를 쓰면 풀의 기준일 값과 상관없이 출발점이 같다
    ok, why = eval_rule('chg(px:MU)>0', '2026-12-18', '2026-12-11', base={'px:MU': 1e9})
    assert ok is False, why
    far = {'id': 'F-far', 'rev': 1, 'updated': '2026-12-11', 'next_check': '2027-06-01', 'scenarios': []}
    r = score_frame(far, '2026-12-12')
    assert r and r['kind'] == 'frame-reject' and '3개월' in r['why'], r          # 확인일 3개월 넘음 → 거부
    assert horizon_err(dict(far, next_check='2027-02-10')) is None                 # 2개월 = 기본, 통과
    # 두 번째 시각: 가까운 두 문턱 사이 빈틈, 확인일이 기준일 앞, 모양 틀린 면이 작업을 멈추지 않음, 모르는 고리
    g = json.loads(json.dumps(fr)); g['scenarios'][1]['rule'] = 'chg(px:MU)>20.0000001'
    assert any(x.startswith('빈틈') for x in validate(g)), validate(g)
    g = json.loads(json.dumps(fr)); g['next_check'] = '2026-12-01'
    assert any('뒤가 아님' in x for x in validate(g))
    g = json.loads(json.dumps(fr)); g['scenarios'][1]['rule'] = 'line(L-zz-9)'
    assert any('고리 사전' in x for x in validate(g)), validate(g)
    json.dump({'id': 'F-bad', 'rev': 1, 'scenarios': [None]}, open(os.path.join(fdir, 'F-bad.json'), 'w'))
    fz = freeze(fdir)
    assert [x['kind'] for x in fz] == ['frame-invalid'] and freeze(fdir) == [], fz
    # 기준값 null 보관 → 풀에서 다시 읽지 않고 판정 불가
    assert eval_rule('chg(px:MU)>0', '2026-12-18', '2026-12-11', base={'px:MU': None})[0] is None
    # else 갈래 채점: 다른 갈래가 모두 거짓이면 참
    eo = {'frame': 'F-e', 'rev': 1, 'ref': '2026-12-11', 'next_check': '2026-12-18', 'official': True,
          'scenarios': [{'s': 'a', 'p': 0.3, 'rule': 'chg(px:MU)<0'}, {'s': 'b', 'p': 0.7, 'rule': 'else'}]}
    r = score_frame(eo, '2026-12-19')
    assert [x['truth'] for x in r['scenarios']] == [False, True] and 'brier_multi' in r, r
    eo2 = dict(eo, scenarios=[{'s': 'a', 'p': 0.3, 'rule': 'chg(px:MU)>0'}, {'s': 'n', 'p': 0.1, 'rule': 'px:NOPE>1'}, {'s': 'b', 'p': 0.6, 'rule': 'else'}])
    r = score_frame(eo2, '2026-12-19')
    assert r['scenarios'][2]['truth'] is False, r                                     # 하나가 참이면 else는 거짓(다른 값이 없어도)
    # roll(12/25, 아스트라 검토 반영): 보관본에서 출발·앞선값 섞은 라플라스·두 회차 연속 깨짐만 버림 후보·전부 판정 불가면 안 이음·깨진 파일 건너뜀
    rd = tempfile.mkdtemp()
    base_fr = {'id': 'F-t', 'rev': 1, 'name': 't', 'claim': 'c', 'rival': 'r', 'state': '흔들림', 'born': '2026-12-01', 'updated': '2026-12-01',
               'next_check': '2026-12-15', 'scenarios': [{'s': '기본', 'p': 0.7, 'rule': 'else'}, {'s': '강세', 'p': 0.15, 'rule': 'ai.capex4>215'},
                                                         {'s': '깨짐', 'p': 0.15, 'rule': 'ai.capex4<=195', 'would_break': 'x'}]}
    json.dump(dict(base_fr, scenarios=[dict(x, p=0.9 if x['s'] == '기본' else 0.05) for x in base_fr['scenarios']]),
              open(os.path.join(rd, 'F-t.json'), 'w'))   # rev 없이 고친 확률(0.9) — 보관본(0.7)에서 출발해야 함
    open(os.path.join(rd, 'F-bad.json'), 'w').write('{깨짐')
    org = [{'kind': 'frame-origin', 'frame': 'F-t', 'rev': 1, 'scenarios': [{k: x[k] for k in ('s', 'p', 'rule')} for x in base_fr['scenarios']]}]

    def sc_of(rev, truth, fresh=True):
        return {'kind': 'frame-score', 'frame': 'F-t', 'rev': rev, 'fresh': fresh,
                'scenarios': [{'s': n, 'truth': (n == truth) if truth else None, 'state': '채점 완료' if truth else '판정 불가', 'why': 'w'} for n in ('기본', '강세', '깨짐')]}
    hist = [sc_of(1, '깨짐')]
    rl = roll(rd, '2026-12-20', scores=hist, force=True, origins=org)
    f2 = json.load(open(os.path.join(rd, 'F-t.json')))
    assert any(r[0] == 'F-bad.json' and r[1] is None for r in rl), rl
    pp = {x['s']: x['p'] for x in f2['scenarios']}
    assert f2['rev'] == 2 and f2['state'] == '흔들림' and 'drop_candidate' not in f2 and f2['next_check'] == '2027-01-03', f2   # 앞 회차 없음 → 버림 후보 아님
    assert pp == {'기본': 0.525, '강세': 0.112, '깨짐': 0.363} or abs(pp['깨짐'] - (3 * 0.15 + 1) / 4) < 0.002, pp            # (K·p0 + 맞음)/(K+N)
    assert abs(sum(pp.values()) - 1) < 1e-6 and min(pp.values()) > 0.05, pp
    org.append({'kind': 'frame-origin', 'frame': 'F-t', 'rev': 2, 'scenarios': [{k: x[k] for k in ('s', 'p', 'rule')} for x in f2['scenarios']]})
    hist.append(sc_of(2, '깨짐'))
    roll(rd, '2027-01-05', scores=hist, force=True, origins=org)
    f3 = json.load(open(os.path.join(rd, 'F-t.json')))
    assert f3['rev'] == 3 and f3.get('drop_candidate'), f3
    org.append({'kind': 'frame-origin', 'frame': 'F-t', 'rev': 3, 'scenarios': [{k: x[k] for k in ('s', 'p', 'rule')} for x in f3['scenarios']]})
    hist.append(sc_of(3, None))
    assert roll(rd, '2027-01-20', scores=hist, force=True, origins=org)[0][1] is None   # 갈래 전부 판정 불가 → 잇지 않음
    assert json.load(open(os.path.join(rd, 'F-t.json')))['rev'] == 3
    hist[-1] = sc_of(3, '기본', fresh=False)
    roll(rd, '2027-01-20', scores=hist, force=True, origins=org)
    f4 = json.load(open(os.path.join(rd, 'F-t.json')))
    assert f4['rev'] == 4 and f4['state'] == '살아 있음' and f4['track'][-1]['counts'] == {'기본': 0, '강세': 0, '깨짐': 2}, f4   # 값 안 바뀐 회차는 셈 밖
    assert roll(rd, '2027-01-23', scores=hist) == []   # 토요일 — 잇지 않음
    assert validate(dict(base_fr, scenarios=base_fr['scenarios'] + [{'s': '기본', 'p': 0, 'rule': 'x>1'}])) == ['갈래 이름이 겹침']
    assert validate(dict(base_fr, scenarios=[dict(base_fr['scenarios'][0], s=['a'])] + base_fr['scenarios'][1:]))[0].startswith('갈래 이름')
    # 보관본과 지문이 다르면(rev 없이 식을 고침) 잇지 않음
    f4x = json.load(open(os.path.join(rd, 'F-t.json')))
    org.append({'kind': 'frame-origin', 'frame': 'F-t', 'rev': 4, 'fp': 'deadbeef', 'scenarios': [{k: x[k] for k in ('s', 'p', 'rule')} for x in f4x['scenarios']]})
    hist.append(sc_of(4, '기본'))
    rr = roll(rd, '2027-02-10', scores=hist, force=True, origins=org)
    rr = [r for r in rr if r[0] == 'F-t']
    assert rr[0][1] is None and '지문' in rr[0][2] and json.load(open(os.path.join(rd, 'F-t.json')))['rev'] == 4, rr
    # 늦은 채점: 확인일 기록(now_hist)이 없으면 고리 항은 보류
    global _TODAY
    _TODAY = '2026-12-24'
    _HIST.clear()
    t_, w_ = eval_term({'f': 'line', 'name': 'L-x', 'op': '==', 'value': 1}, '2026-12-19', '2026-12-13')
    assert t_ is None and '보류' in w_, w_
    _HIST['2026-12-19'] = {'lines': {'L-x': '켜짐'}}
    assert eval_term({'f': 'line', 'name': 'L-x', 'op': '==', 'value': 1}, '2026-12-19', '2026-12-13')[0] is True
    _TODAY = None
    _HIST.clear()
    with open(os.path.join(rd, 'reads.jsonl'), 'w') as fh:
        for pub, tw, at, src in (('brief', '깨짐', '2026-12-05T07:00', 'c1'), ('brief', '기본', '2026-12-06T07:00', 'c2'), ('research', '깨짐', '2026-12-07T06:00', 'c3'),
                                 ('research', '깨짐', '2026-12-07T06:00', 'c1'), ('brief', '깨짐', '2026-12-16T07:00', 'c9')):
            fh.write(json.dumps({'frame': 'F-t', 'rev': 1, 'pub': pub, 'toward': tw, 'ed': '2026-12-05', 'at': at, 'src': src}) + '\n')
    rs = read_score(rd, dict(sc_of(1, '깨짐'), next_check='2026-12-15', ref='2026-12-01'))
    assert rs['n'] == 4 and rs['events'] == 3 and rs['by_pub']['brief'] == {'n': 2, 'hit': 1, 'rate': 0.5} and rs['rate'] == 0.667, rs   # 확인일 뒤 c9 뺌, 소식마다 맞힌 정보지 몫 평균
    with open(os.path.join(rd, 'reads.jsonl'), 'a') as fh:   # 같은 정보지·같은 소식을 뒤에 반대로 다시 적음 · 확인일 당일에 적음 → 둘 다 무시
        fh.write(json.dumps({'frame': 'F-t', 'rev': 1, 'pub': 'brief', 'toward': '기본', 'at': '2026-12-08T07:00', 'src': 'c1'}) + '\n')
        fh.write(json.dumps({'frame': 'F-t', 'rev': 1, 'pub': 'brief', 'toward': '깨짐', 'at': '2026-12-15T07:00', 'src': 'c8'}) + '\n')
    assert read_score(rd, dict(sc_of(1, '깨짐'), next_check='2026-12-15', ref='2026-12-01')) == rs
    assert read_score(rd, dict(sc_of(1, None), next_check='2026-12-15', ref='2026-12-01'))['hit'] is None
    print('frame_score selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['selftest']:
        selftest()
    elif a[:2] == ['check', '--frame']:
        errs = validate(json.load(open(a[2], encoding='utf-8')))
        print('통과' if not errs else '거절: ' + ' / '.join(errs))
        sys.exit(1 if errs else 0)
    elif a[:1] == ['apply']:
        d, pf = a[a.index('--dir') + 1], a[a.index('--patch') + 1]
        _lock(d)
        hub = a[a.index('--hub') + 1] if '--hub' in a else None
        sat = a[a.index('--sat') + 1] if '--sat' in a else None
        pt = jload_safe(pf)
        if not isinstance(pt, dict):
            print(f'수정안 없음({pf}) — 할 일 없음')
            sys.exit(0)
        rc, why = apply_patch(d, pt, hub, sat)
        print(why)
        sys.exit(0 if rc in (0, 2) else 1)
    elif a[:1] == ['check']:
        try:
            print(json.dumps(parse(a[1]), ensure_ascii=False))
        except ValueError as e:
            print('틀림:', e)
            sys.exit(1)
    elif a[:1] in (['run'], ['seed']):
        d = a[a.index('--dir') + 1]
        if not os.path.isdir(d):
            print(f'{d} 없음 — 할 일 없음')
            sys.exit(0)
        if a[0] == 'seed':
            print('빈 rule 칸 넣은 면', seed(d))
        else:
            td = a[a.index('--today') + 1] if '--today' in a else None
            _lock(d)
            new = run(d, td)
            rl = [] if '--no-roll' in a else roll(d, td)
            if rl:
                freeze(d)   # 저절로 이은 새 rev를 같은 회차에 보관본으로(최초 예측 고정)
                at = dt.datetime.now(KST).isoformat(timespec='minutes')
                with open(os.path.join(d, 'roll_log.jsonl'), 'a', encoding='utf-8') as fh:   # 이은 것·안 이은 까닭을 장부에 남김
                    for fid, rv, why in rl:
                        fh.write(json.dumps({'at': at, 'frame': fid, 'new_rev': rv, 'why': why}, ensure_ascii=False) + '\n')
            print('채점한 면', len(new), '이은 면', len([r for r in rl if r[1]]), '안 이음', len([r for r in rl if not r[1]]),
                  '(까닭은 장부 frames/roll_log.jsonl)', json.dumps(public_summary(d), ensure_ascii=False))
    else:
        print(__doc__)
