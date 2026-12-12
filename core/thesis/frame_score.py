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

    python3 core/thesis/frame_score.py run  --dir <seoks-ledger>/frames [--today D]   # 확인일 지난 면 채점 → frames/scores.jsonl(추가만)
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
    st = ((states if states is not None else line_states()).get(lid) or {}).get('state')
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
            r = {'kind': 'frame-origin', 'frame': key[0], 'rev': key[1], 'fp': fp, 'at': now, 'ref': ref, 'next_check': nc,
                 'base': _base_values(fr, ref), 'scenarios': [{k: sc.get(k) for k in ('s', 'p', 'rule')} for sc in fr['scenarios']],
                 'official': not overl}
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
    out = {'kind': 'frame-score', 'frame': fr.get('frame') or fr.get('id'), 'rev': fr.get('rev'), 'next_check': day, 'ref': ref, 'at': today, 'scenarios': rows}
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
        else:
            out['note'] = (out.get('note', '') + ' · ' if out.get('note') else '') + ('참인 갈래 없음(빈틈)' if k == 0 else f'참인 갈래 {k}개(겹침)') + ' — 여러 갈래 점수 비움'
    return out


def run(fdir, today=None, write=True):
    """① 면 파일의 새 rev를 보관(freeze) ② 확인일 지난 보관본을 그 보관본 그대로 채점(원래 만기). 같은 (면, rev, 확인일)은 한 번만."""
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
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
        if r and (r['frame'], r['rev'], r['next_check']) not in done:
            new.append(r)
            done.add((r['frame'], r['rev'], r['next_check']))
    if write and new:
        with open(path, 'a', encoding='utf-8') as fh:
            for r in new:
                fh.write(json.dumps(r, ensure_ascii=False) + '\n')
    return new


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
    rows = [r for r in rows if r.get('official') is not False]
    org = _jsonl(os.path.join(fdir, 'origins.jsonl'))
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
            new = run(d, a[a.index('--today') + 1] if '--today' in a else None)
            print('채점한 면', len(new), json.dumps(public_summary(d), ensure_ascii=False))
    else:
        print(__doc__)
