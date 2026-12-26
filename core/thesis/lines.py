#!/usr/bin/env python3
"""연결 고리 사전 가동 — 숫자(점)를 판(면)으로 잇는 코드 (D-hq-2026-12-09-2, 설계 원본 core/thesis/LINES.md)

전략실이 `lines.json`에 적은 고리마다 `trigger`를 풀 계열로 판정해 켜짐·꺼짐·자료 없음을 매긴다(토큰 0, 표준 라이브러리).
- `lines_status.json`(공개): 고리마다 state·since·방향(오름·내림)·채점(hit)·시험 결과 — **값·문턱 넘은 정도는 쓰지 않는다**.
- `changes/<날짜>.json`(공개): 상태가 바뀐 고리만 한 줄(무엇이·어느 고리·어느 판·어느 시나리오 쪽). 비어 있으면 그날 해석 글 없음.
- 판 기울기: 시나리오마다 `tilt_rule`(frame_score.py 문법 `line(L-…)==1`)을 고리 상태로 계산.

trigger 문법(lines.json에 적힌 그대로 읽음):
  항 = 함수(이름) 부등호 수 | 이름 부등호 수     함수 = chg4w·chg13w(주)·chg3m(달)·chg5d(관측 5개)·pctl252(최근 252개 중 백분위)
  식 = 항 & 항 … | …   (& 가 | 보다 먼저)   ·   끝에 `for N releases` = 마지막 N번 발표 모두 참
  chg는 가격류면 %, 금리·스프레드·비율(…_yoy·…_share·…_accel·fred)이면 차이(%p).
계산 이름(풀 계열에서 여기서 만듦): spot_contract_ratio · customs10_semi_yoy_accel · customs_cnhk_share · capex_ocf ·
  twse:server_odm_rev_yoy · twse:mem_rev_yoy · call_put · basis · open_interest · VKOSPI · credit_deposit(신용융자÷예탁금 %) ·
  flow5d_rank(액티브 ETF AI·반도체 묶음의 5일 순유입 순위) · tw_export_orders_yoy(대만 ICT+전자 수출 수주) — 재료가 없으면 그 고리만 '자료 없음'.

    python3 core/thesis/lines.py run [--today YYYY-MM-DD] [--dry]        # 판정 → lines_status.json·changes/<날짜>.json
    python3 core/thesis/lines.py week [--today D] [--recall]              # 석코노미 Verdict/Depth용 판별 한 주 표(JSON, 값 없음). --recall = 판마다 다시 꺼낸 옛 카드(서버·비공개만)
    python3 core/thesis/lines.py test --out core/factors/scout/20261209-고리-결과.json   # 빠른 트랙 시험(사전등록 그대로, 서버)
    python3 core/thesis/lines.py seed-frames --dir <seoks-ledger>/frames  # 세 판 씨앗 파일(없을 때만 — 서버 한 번)
    python3 core/thesis/lines.py selftest
"""
import datetime as dt
import glob
import json
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
KST = dt.timezone(dt.timedelta(hours=9))
LINES = os.path.join(HERE, 'lines.json')
STATUS = os.path.join(HERE, 'lines_status.json')
CHANGES = os.path.join(HERE, 'changes')
TEST_OUT = os.path.join(HUB, 'core', 'factors', 'scout', '20261209-고리-결과.json')

ON, OFF, NODATA, REST = '켜짐', '꺼짐', '자료 없음', '쉼'
FIRST_NOTE = '자료가 없다가 이어져 처음 판정된 것 — 이날 기준을 넘은 것이 아님'

# ── 이름 → 풀 계열 (lines.json 이름을 바꾸지 않고 여기서 맞춤) ──
ALIAS = {'dram:ddr5_16gb_spot': 'dram:ddr5_16gb_2gx8_4800_5600', 'VKOSPI': 'krx_idx:vkospi',
         'basis': 'krx_deriv:k200f_basis', 'open_interest': 'krx_deriv:k200f_oi', 'flow5d_rank': 'etfflow:rank_ai_semi'}
# 풀 장부의 첫 날보다 앞선 날만 채우는 과거 값(출처가 적힌 파일) — 장부 실값이 있는 날은 늘 장부가 이김(feed_industry.mem_public과 같은 규칙)
BACK = {'dram:ddr5_16gb_2gx8_4800_5600': (os.path.join(HUB, 'core', 'series', 'backfill', 'mem_ddr5_16gb.json'), 'ddr5')}
DIFF_HINT = ('_yoy', '_share', '_accel', '_qoq', 'ratio', 'basis', 'call_put')

# 고리가 켜지면 기우는 시나리오(전략실 초안이 없어 B가 lines.json 문장으로 붙인 기본값 — lines.json에 `toward`가 있으면 그것이 우선)
TOWARD = {'L-mem-1': '기본', 'L-mem-2': '깨짐', 'L-mem-3': '기본', 'L-mem-4': '기본', 'L-mem-5': '기본', 'L-mem-6': '기본',
          'L-ai-1': '기본', 'L-ai-2': '깨짐', 'L-ai-3': '깨짐', 'L-ai-4': '기본',
          'L-kr-1': '공포', 'L-kr-2': '과열', 'L-kr-3': '공포', 'L-kr-4': None}
QUIET = {'F-mem-cycle': '강세', 'F-ai-capex': '강세', 'F-kr-flow': '기본'}   # 고리가 모두 꺼져 있으면
SEVERITY = ['깨짐', '공포', '과열', '기본', '강세']                         # 동점이면 앞쪽(더 센 쪽)

# 채점 대상(`to`를 풀에서 읽는 법). None = 코드로 못 읽음(채점 불가)
TARGET = {'L-mem-1': ('lvl', 'dram:server_rdimm_contract_qoq'), 'L-mem-2': ('rel', 'px:MU', 'px:SMH'),
          'L-mem-3': ('chg', 'dram:ddr5_rdimm_32gb_4800_5600'), 'L-mem-4': None,
          'L-mem-5': ('chg', 'dram:server_rdimm_contract'), 'L-mem-6': ('chg', 'dram:ddr5_16gb_2gx8_4800_5600'),
          'L-ai-1': ('chg', 'bigtech_capex'), 'L-ai-2': ('rel', 'px:SMH', 'px:SPY'), 'L-ai-3': ('rel', 'px:SMH', 'px:SPY'),
          'L-ai-4': ('chg', 'twse:rev_2330'), 'L-kr-1': ('chg', 'kospi'), 'L-kr-2': ('chg', 'kospi'), 'L-kr-3': ('chg', 'kospi'),
          'L-kr-4': None}
INVERT = {'L-ai-2'}   # `to`가 'AI 축 깨짐'인데 채점 대상은 SMH÷SPY — 기대 방향을 뒤집음
BIG4 = ('MSFT', 'GOOGL', 'AMZN', 'META')
MISS_REST = 6   # 연속 반대 6주면 쉼(빠른 트랙 빼기 규칙)
REST_DAYS = 91

# ── 풀 읽기 (바꿔 끼울 수 있게 — selftest는 메모리 표) ──
_FIX = None
_RC = {}


def with_back(name, rows):
    """장부 첫 날 앞을 BACK 파일의 과거 값으로 잇는다. 장부가 비었으면 과거 값만으로 판정하지 않는다(묵은 값으로 켜지지 않게)."""
    if name not in BACK or not rows:
        return rows
    p, key = BACK[name]
    old = (load_json(p, {}).get('hist') or {}).get(key) or []
    return [(d, float(v)) for d, v in old if d < rows[0][0]] + rows


def raw_rows(name, asof):
    """풀 계열 → [(date, value)] asof까지 오름차순. 모르면 []."""
    name = ALIAS.get(name, name)
    if _FIX is not None:
        return [(d, v) for d, v in _FIX.get(name, []) if d <= asof]
    if name not in _RC:   # 이름마다 한 번 전체를 읽고(시험의 날짜마다 다시 읽지 않게) asof로 자른다
        rows = []
        try:
            import numfill
        except ImportError:   # 풀 코드가 없는 자리 — 자료 없음
            numfill = None
        if numfill:
            sp = numfill.spec_of(name)
            if sp and not str(sp['series']).startswith('fred:'):
                rows = list(numfill.load_rows(sp['series'], '9999-12-31')[0])
            elif ':' in name or sp:
                # 12/25: fred는 load_rows가 asof-420일부터만 읽어 asof '9999-12-31'이면 늘 0건 → 12/9부터 '자료 없음'. 풀에서 통째로 읽음
                sid = sp['series'] if sp else name
                import ledger   # 풀 오류(파일 깨짐 등)는 삼키지 않는다 — 전부 '자료 없음'으로 덮어쓰지 않게
                for x in ledger.get_series([sid]).get(sid) or []:
                    try:
                        rows.append((str(x['date'])[:10], float(x['value'])))
                    except (TypeError, ValueError):
                        pass
                rows = sorted(dict(rows).items())
        _RC[name] = with_back(name, rows)
    return [r for r in _RC[name] if r[0] <= asof]


def _mo(d, k):
    y, m = int(d[:4]), int(d[5:7]) + k
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return f'{y:04d}-{m:02d}'


def _yoy_sum(ids, asof):
    """월 계열 여럿의 합 → 전년 같은 달 대비 %. 모든 회사 값이 있는 달만."""
    per = [dict((d[:7], v) for d, v in raw_rows(i, asof)) for i in ids]
    if not per or any(not p for p in per):
        return []
    months = sorted(set.intersection(*[set(p) for p in per]))
    out = []
    for m in months:
        prev = _mo(m + '-01', -12)
        if all(prev in p for p in per):
            a, b = sum(p[m] for p in per), sum(p[prev] for p in per)
            if b:
                out.append((m + '-01', (a / b - 1) * 100))
    return out


def _last_le(rows, d):
    v = None
    for r in rows:
        if r[0] <= d:
            v = r
        else:
            break
    return v


def _bigtech(field, asof):
    per = [dict((d[:7], v) for d, v in raw_rows(f'sec:{t}.{field}', asof)) for t in BIG4]
    if any(not p for p in per):
        return {}
    qs = sorted(set.intersection(*[set(p) for p in per]))
    return {q: sum(p[q] for p in per) for q in qs}


def computed(name, asof):
    """계산 이름 → rows, 모르는 이름이면 None(→ 풀 계열로 읽음)."""
    if name == 'spot_contract_ratio':
        sp, ct = raw_rows('dram:ddr5_rdimm_32gb_4800_5600', asof), raw_rows('dram:server_rdimm_contract', asof)
        out = []
        for d, v in sp:
            c = _last_le(ct, d)
            if c and c[1]:
                out.append((d, v / c[1]))
        return out
    if name == 'customs_cnhk_share':
        cn, hk, al = (dict((d[:7], v) for d, v in raw_rows(f'customs:8542:{k}', asof)) for k in ('CN', 'HK', 'ALL'))
        return [(m + '-01', (cn[m] + hk[m]) / al[m] * 100) for m in sorted(cn) if m in hk and m in al and al[m]]   # 셋 다 있는 달만
    if name == 'customs10_semi_yoy_accel':
        rel = []   # 발표 순서: 달마다 10일 → 20일 → 월말
        for per, day in (('10', '10'), ('20', '20'), ('M', '28')):
            for d, v in raw_rows(f'customs10:semi:{per}', '9999-12-31'):   # 원천 날짜는 그달 1일 — 발표일로 바꾼 뒤 asof로 자름
                if f'{d[:7]}-{day}' <= asof:
                    rel.append((f'{d[:7]}-{day}', per, d[:7], v))
        rel.sort()
        idx = {(r[1], r[2]): r[3] for r in rel}
        yoy = []
        for dd, per, m, v in rel:
            b = idx.get((per, _mo(m + '-01', -12)))
            if b:
                yoy.append((dd, (v / b - 1) * 100))
        return [(yoy[i][0], yoy[i][1] - yoy[i - 1][1]) for i in range(1, len(yoy))]
    if name == 'capex_ocf':
        cx, oc = _bigtech('capex', asof), _bigtech('opcf', asof)
        qs = sorted(set(cx) & set(oc))
        out = []
        for i in range(3, len(qs)):
            w = qs[i - 3:i + 1]
            if _mo(w[0] + '-01', 9) != w[-1]:   # 연속 4분기만
                continue
            o = sum(oc[q] for q in w)
            if o:
                out.append((w[-1] + '-28', abs(sum(cx[q] for q in w)) / o))
        return out
    if name == 'bigtech_capex':
        cx = _bigtech('capex', asof)
        return [(q + '-28', abs(v)) for q, v in sorted(cx.items())]
    if name == 'twse:server_odm_rev_yoy':
        return _yoy_sum(['twse:rev_2382', 'twse:rev_6669', 'twse:rev_2317'], asof)
    if name == 'twse:mem_rev_yoy':
        return _yoy_sum(['twse:rev_2408', 'twse:rev_2344'], asof)
    if name == 'call_put':
        return [(d, 1 / v) for d, v in raw_rows('krx_deriv:k200_pc_vol', asof) if v]
    if name == 'credit_deposit':   # 한투 증시자금 종합(core/kis/collect.py kr-funds) — 같은 날 둘 다 있는 날만
        dep = dict(raw_rows('kis:cust_deposit', asof))
        return [(d, v / dep[d] * 100) for d, v in raw_rows('kis:credit_loan', asof) if dep.get(d)]
    if name == 'tw_export_orders_yoy':   # 대만 경제부 ICT+전자 수출 수주액(scout_fast2 twoeo) — 다음 달 20일 무렵 발표
        return _yoy_sum(['moea:eo_ict_elec'], asof)
    if name == 'cloud_rev_growth_chg':
        return []   # 풀에 아직 재료 없음(need)
    return None


def rows_of(name, asof):
    c = computed(name, asof)
    return c if c is not None else raw_rows(name, asof)


def is_diff(name):
    n = ALIAS.get(name, name)
    if n.startswith(('fred:', 'ecos:')) or any(h in n for h in DIFF_HINT):
        return True
    try:
        import numfill
        sp = numfill.spec_of(n)
        return bool(sp and sp.get('chg') == 'diff')
    except Exception:
        return False


# ── trigger 판정 ──
FN = r'(chg4w|chg13w|chg3m|chg5d|pctl252|level)'
NAME = r'[A-Za-z0-9_:\.\^=\-]+'
TERM = re.compile(rf'^\s*(?:{FN}\(\s*({NAME})\s*\)|({NAME}))\s*(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?)\s*$')
FOR = re.compile(r'\s+for\s+(\d+)\s+releases?\s*$')
OPS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b, '>': lambda a, b: a > b, '<': lambda a, b: a < b,
       '==': lambda a, b: abs(a - b) < 1e-9}


def parse(trig):
    t = str(trig or '').strip()
    if not t:
        raise ValueError('trigger 빈칸')
    n = 1
    m = FOR.search(t)
    if m:
        n, t = int(m.group(1)), t[:m.start()]
    tree = []
    for grp in t.split('|'):
        terms = []
        for x in grp.split('&'):
            mm = TERM.match(x)
            if not mm:
                raise ValueError(f'읽을 수 없는 항: {x.strip()}')
            f, n1, n2, op, v = mm.groups()
            terms.append({'f': f or 'level', 'name': n1 or n2, 'op': op, 'value': float(v)})
        tree.append(terms)
    return tree, n


def _back(rows, days=None, months=None, obs=None):
    if not rows:
        return None
    if obs is not None:
        return rows[-1 - obs] if len(rows) > obs else None
    last = rows[-1][0]
    if months:
        cut = _mo(last, -months) + last[7:]
    else:
        cut = (dt.date.fromisoformat(last) - dt.timedelta(days=days)).isoformat()
    return _last_le(rows, cut)


def term_value(t, asof):
    """→ (값|None, 사유)"""
    rows = rows_of(t['name'], asof)
    if not rows:
        return None, f'{t["name"]}: 자료 없음'
    last = rows[-1]
    f = t['f']
    if f == 'level':
        return last[1], ''
    if f == 'pctl252':
        w = [v for _, v in rows[-252:]]
        if len(w) < 126:
            return None, f'{t["name"]}: 관측 {len(w)}개(126 미만)'
        return 100.0 * sum(1 for v in w if v <= last[1]) / len(w), ''
    b = {'chg4w': lambda: _back(rows, days=28), 'chg13w': lambda: _back(rows, days=91),
         'chg3m': lambda: _back(rows, months=3), 'chg5d': lambda: _back(rows, obs=5)}[f]()
    if not b:
        return None, f'{t["name"]}: 비교할 앞 값 없음'
    if is_diff(t['name']):
        return last[1] - b[1], ''
    if not b[1]:
        return None, f'{t["name"]}: 앞 값 0'
    return (last[1] / b[1] - 1) * 100, ''


def _eval_once(tree, asof):
    groups, whys = [], []
    for terms in tree:
        vals = []
        for t in terms:
            v, why = term_value(t, asof)
            if v is None:
                vals.append(None)
                whys.append(why)
            else:
                vals.append(OPS[t['op']](v, t['value']))
        groups.append(False if any(v is False for v in vals) else (True if all(v is True for v in vals) else None))
    if any(g is True for g in groups):
        return True, whys
    if all(g is False for g in groups):
        return False, whys
    return None, whys


def eval_trigger(trig, asof):
    """→ (참|거짓|None, 사유 목록). `for N releases`는 첫 항 계열의 마지막 N번 발표일마다."""
    tree, n = parse(trig)
    if n <= 1:
        return _eval_once(tree, asof)
    rows = rows_of(tree[0][0]['name'], asof)
    if len(rows) < n:
        return None, [f'{tree[0][0]["name"]}: 발표 {len(rows)}번(필요 {n})']
    res = [_eval_once(tree, d)[0] for d, _ in rows[-n:]]
    if any(r is False for r in res):
        return False, []
    if all(r is True for r in res):
        return True, []
    return None, ['일부 발표 판정 불가']


def trig_dir(trig):
    """켜짐이 가리키는 `from`의 방향: 첫 항 부등호 < → 내림, > → 오름."""
    try:
        op = parse(trig)[0][0][0]['op']
    except ValueError:
        return None
    return '내림' if op.startswith('<') else ('오름' if op.startswith('>') else None)


MAX_LAG_D = 92   # 앞보기 상한 3개월(final.md 10절 — 석스님 12/9 17:09 "앞을 보는건 최대 3개월..어지간하면 2달"). 기본은 2개월(61일)


def lag_over(ln):
    """고리 lag가 3개월을 넘으면 경고 문장, 아니면 None."""
    d = lag_days(ln.get('lag'))
    return f'{ln.get("id")}: lag {ln.get("lag")!r}={d}일 — 앞보기 상한 3개월({MAX_LAG_D}일) 넘음, 시험 제외·채점은 3개월로 줄여 봄' if d > MAX_LAG_D else None


def lag_days(lag):
    s = str(lag or '')
    nums = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', s)] or [1]
    k = max(nums)
    unit = 91 if '분기' in s else (30.4 if '개월' in s or '달' in s else 7)
    return max(7, int(round(k * unit)))


# ── 채점: 켜진 채로 lag가 지나면 `to`가 기대 방향으로 갔나 (주 1회) ──
def target_move(spec, start, end):
    if not spec:
        return None
    kind = spec[0]
    if kind == 'rel':
        a, b = rows_of(spec[1], end), rows_of(spec[2], end)
        a0, a1, b0, b1 = _last_le(a, start), _last_le(a, end), _last_le(b, start), _last_le(b, end)
        if not (a0 and a1 and b0 and b1 and a0[1] and b0[1]) or a1[0] <= start:
            return None
        return (a1[1] / a0[1] - 1) - (b1[1] / b0[1] - 1)
    r = rows_of(spec[1], end)
    r0, r1 = _last_le(r, start), _last_le(r, end)
    if not (r0 and r1) or r1[0] <= start:
        return None
    if kind == 'lvl' or is_diff(spec[1]):
        return r1[1] - r0[1]
    return (r1[1] / r0[1] - 1) if r0[1] else None


LONG_PATH = os.path.join(HERE, 'memory', 'long.json')   # memory.py가 고리마다 beta{verdict} 를 씀(일감 7)


def beta_verdict_of(line_id, today):
    """long.json 이 고리의 에피소드 Beta 판정('신뢰'·'보통'·'쉼'·'참고') — 적용일(imp_weights brief apply_from, 비상 시 끔) 전이거나 없으면 None."""
    try:
        sys.path.insert(0, HERE)
        import imp_weights
        if not imp_weights.applies('brief', today):
            return None
    except Exception:  # noqa: BLE001
        return None
    e = ((load_json(LONG_PATH, {}) or {}).get('lines') or {}).get(line_id) or {}
    b = e.get('beta') if isinstance(e, dict) else None
    v = b.get('verdict') if isinstance(b, dict) else None
    return v if v in ('신뢰', '보통', '쉼', '참고') else None


def score_line(ln, st, today):
    """켜짐이고 since+lag가 지났으면 이번 주 한 번 채점. st(이 고리 상태)를 고침."""
    if st.get('state') != ON or not st.get('since'):
        return
    wk = dt.date.fromisoformat(today).isocalendar()
    wkey = f'{wk[0]}-W{wk[1]:02d}'
    if st.get('scored_week') == wkey:
        return
    lag = min(lag_days(ln.get('lag')), MAX_LAG_D)   # 3개월 넘는 lag는 3개월로 줄여 채점(final.md 10절)
    if (dt.date.fromisoformat(today) - dt.date.fromisoformat(st['since'])).days < lag:
        return
    start = (dt.date.fromisoformat(today) - dt.timedelta(days=lag)).isoformat()
    mv = target_move(TARGET.get(ln['id']), start, today)
    if mv is None:
        st['hit_note'] = '대상 계열을 코드로 못 읽음(채점 불가)' if not TARGET.get(ln['id']) else '대상 값 없음'
        return
    want = (-1 if trig_dir(ln.get('trigger')) == '내림' else 1) * (1 if ln.get('sign', '+') == '+' else -1)
    if ln['id'] in INVERT:
        want = -want
    ok = (mv > 0 and want > 0) or (mv < 0 and want < 0)
    st.pop('hit_note', None)
    h = st.setdefault('hit', {'n': 0, 'ok': 0})
    h['n'] += 1
    h['ok'] += 1 if ok else 0
    h['rate'] = round(h['ok'] / h['n'], 3)
    seq = (st.get('recent') or [])[-(MISS_REST - 1):] + [1 if ok else 0]
    st['recent'] = seq
    st['scored_week'] = wkey
    bv = beta_verdict_of(ln['id'], today)
    if bv is not None:   # 뇌 로직(final.md 3-5 '다른 층'): 에피소드 Beta 판정이 있으면 그것만 — '6주 연속' 쉼은 폐지
        st['beta'] = bv
        rest = bv == REST
    else:                # Beta 판정이 없거나 적용일(12/15) 전이면 옛 규칙 그대로
        rest = len(seq) >= MISS_REST and not any(seq[-MISS_REST:])
    if rest:
        st['state'] = REST
        st['rest_until'] = (dt.date.fromisoformat(today) + dt.timedelta(days=REST_DAYS)).isoformat()
        st['since'] = today
        st['recent'] = []


# ── 판 기울기 (frame_score.py 문법 line(L-…)) ──
def toward(ln):
    return ln['toward'] if 'toward' in ln else TOWARD.get(ln['id'])


def tilt_rules(doc):
    """판마다 {시나리오: rule} — 그 시나리오로 기우는 고리 중 하나라도 켜짐 / 조용한 시나리오는 모두 꺼짐."""
    out = {}
    for fid, fr in (doc.get('frames') or {}).items():
        ls = [ln for ln in doc.get('lines') or [] if ln.get('frame') == fid]
        r = {}
        for s in fr.get('scenarios') or {}:
            ids = [ln['id'] for ln in ls if toward(ln) == s]
            if s == QUIET.get(fid):
                r[s] = ' & '.join(f'line({ln["id"]})==0' for ln in ls if toward(ln) and toward(ln) != s)
            elif ids:
                r[s] = ' | '.join(f'line({i})==1' for i in ids)
            else:
                r[s] = ''
        out[fid] = r
    return out


def frame_tilt(doc, states):
    import frame_score
    out = {}
    rules = tilt_rules(doc)
    for fid, fr in (doc.get('frames') or {}).items():
        ls = [ln for ln in doc.get('lines') or [] if ln.get('frame') == fid]
        votes = {}
        for ln in ls:
            if states.get(ln['id'], {}).get('state') == ON and toward(ln):
                votes[toward(ln)] = votes.get(toward(ln), 0) + 1
        res = {}
        for s, rule in rules[fid].items():
            res[s] = frame_score.eval_line_rule(rule, states) if rule else None
        lean, partial = None, False
        if votes:
            top = max(votes.values())
            lean = sorted([s for s, v in votes.items() if v == top], key=lambda s: SEVERITY.index(s) if s in SEVERITY else 9)[0]
        elif res.get(QUIET.get(fid)) is True:
            lean = QUIET.get(fid)
        else:   # 켜진 고리 없음 — 자료 있는 고리가 절반 이상 꺼져 있으면 조용한 쪽(일부 자료 표시)
            have = [ln for ln in ls if states.get(ln['id'], {}).get('state') in (OFF, REST)]
            if ls and len(have) * 2 >= len(ls):
                lean = QUIET.get(fid)
                partial = True
        out[fid] = {'lean': lean, 'partial': partial or None, 'votes': votes, 'rules': res,
                    'on': [ln['id'] for ln in ls if states.get(ln['id'], {}).get('state') == ON],
                    'nodata': [ln['id'] for ln in ls if states.get(ln['id'], {}).get('state') == NODATA]}
    return out


# ── 하루 판정 ──
def load_json(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


def run(today=None, write=True, doc=None, prev=None, status_path=STATUS, changes_dir=CHANGES):
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    doc = doc if doc is not None else load_json(LINES, {})
    prev = prev if prev is not None else load_json(status_path, {})
    first = not prev.get('lines')
    pl = prev.get('lines') or {}
    states, changes = {}, []
    for ln in doc.get('lines') or []:
        if ln.get('state') == '그림자':   # 기억에서 막 올라와 기전 한 줄을 기다리는 고리(memory.py) — 판정·바뀜에 넣지 않음
            continue
        lid = ln['id']
        old = dict(pl.get(lid) or {})
        try:
            ok, whys = eval_trigger(ln.get('trigger'), today)
        except ValueError as e:
            ok, whys = None, [f'trigger 문법: {e}']
        new = ON if ok is True else (OFF if ok is False else NODATA)
        st = {k: v for k, v in old.items() if k in ('hit', 'recent', 'scored_week', 'rest_until', 'since', 'state', 'test', 'hit_note')}
        before = old.get('state')
        if before == REST and old.get('rest_until', '') > today:
            new = REST
        elif before == REST:   # 쉼이 끝남 — 지난 반대 기록을 비우고 새로 잰다
            st['recent'] = []
            st.pop('rest_until', None)
        if st.get('state') != new:
            st['since'] = today
        st['state'] = new
        st['frame'] = ln.get('frame')
        st['toward'] = toward(ln)
        st['dir'] = trig_dir(ln.get('trigger')) if new == ON else None
        st['why_none'] = ('; '.join(whys)[:200] if new == NODATA else None)
        if new == NODATA and ln.get('need'):
            st['need'] = ln['need']
        else:
            st.pop('need', None)
        score_line(ln, st, today)
        states[lid] = {k: v for k, v in st.items() if v is not None}
        after = states[lid]['state']
        if not first and before != after and (after == ON or (before == ON and after in (OFF, REST))):
            changes.append({'line': lid, 'frame': ln.get('frame'), 'from': ln.get('from'), 'to': ln.get('to'), 'lag': ln.get('lag'),
                            'before': before, 'after': after, 'dir': trig_dir(ln.get('trigger')),
                            'toward': toward(ln) if after == ON else None, 'rival': ln.get('rival'),
                            **({'first_data': FIRST_NOTE} if before == NODATA else {})})
    # 시험 결과(빠른 트랙) 붙이기
    tr = load_json(TEST_OUT, {})
    for r in tr.get('lines') or []:
        if r.get('id') in states:
            states[r['id']]['test'] = {'verdict': r.get('verdict'), 'at': tr.get('at')}
    for lid, st in states.items():
        st.setdefault('test', {'verdict': '대기'})
    tilt = frame_tilt(doc, states)
    prev_tilt = prev.get('frames') or {}
    for fid, t in tilt.items():
        before = (prev_tilt.get(fid) or {}).get('lean')
        if not first and before != t['lean']:
            fresh = before is None or any(c.get('frame') == fid and c.get('first_data') for c in changes)
            changes.append({'frame': fid, 'kind': '기울기', 'before': before, 'after': t['lean'], **({'first_data': FIRST_NOTE} if fresh else {})})
    out = {'_설명': '연결 고리 상태(공개) — 값·문턱 넘은 정도는 없음. 원본 core/thesis/lines.json, 코드 core/thesis/lines.py',
           'updated': dt.datetime.now(KST).strftime('%Y-%m-%d %H:%M'), 'asof': today, 'first_run': first or None,
           'counts': {s: sum(1 for x in states.values() if x['state'] == s) for s in (ON, OFF, NODATA, REST)},
           'lines': states, 'frames': tilt}
    out = {k: v for k, v in out.items() if v is not None}
    if write:
        tmp = status_path + '.tmp'
        json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, status_path)
        if changes:
            os.makedirs(changes_dir, exist_ok=True)
            p = os.path.join(changes_dir, f'{today}.json')
            old = load_json(p, {}).get('changes') or []
            keys = {(c.get('line'), c.get('frame'), c.get('after')) for c in old}
            old += [c for c in changes if (c.get('line'), c.get('frame'), c.get('after')) not in keys]
            json.dump({'date': today, 'about': '상태가 바뀐 고리·판만 — 이 파일이 있을 때만 브리프 1면 한 단락(RUN-front 5-2)', 'changes': old},
                      open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return out, changes


def week_recall(frames_doc, today, ledger=None, days=7, n=5):
    """뇌 로직 6(final.md 3-3) — 판마다 지난 7일 '다시 꺼낸 옛 카드'(importance.py recall → 비공개 L/digest/day/<날짜>/recall.json).
    고리 켜짐·꺼짐 단서는 그 판으로, 다른 단서는 판의 고리 id·앞뒤 계열과 겹칠 때만. 판마다 활성도 순 n장 + 반대 1장. 장부 없으면 None."""
    ledger = ledger or os.environ.get('LEDGER_DIR')
    if not ledger:
        return None
    recs = []
    for i in range(days):
        d = (dt.date.fromisoformat(today) - dt.timedelta(days=i)).isoformat()
        recs += load_json(os.path.join(ledger, 'digest', 'day', d, 'recall.json'), {}).get('recs') or []
    out = {}
    for fid in (frames_doc.get('frames') or {}):
        ls = [ln for ln in frames_doc.get('lines') or [] if ln.get('frame') == fid]
        cues = {x for ln in ls for x in (ln.get('id'), ln.get('from'), ln.get('to')) if x}
        main, opp, seen = [], [], set()
        for r in recs:
            mine = r.get('frame') == fid
            for x in r.get('cards') or []:
                if x['card'] in seen or not (mine or cues & (set(x.get('cues') or []) | set(r.get('cues') or []))):
                    continue
                seen.add(x['card'])
                (opp if x.get('opposite') else main).append(dict(x, cue=r.get('kind')))
        main.sort(key=lambda x: -(x['A'] if x.get('A') is not None else -99))
        out[fid] = main[:n] + opp[:1]
    return out


def week(today=None, with_recall=False):
    """석코노미 Verdict/Depth용 — 판마다 지난 7일 켜진·꺼진 고리, 기울기 변화, 맞수, 다음 판가름(값 없음).
    with_recall(--recall, 서버·비공개 장부 있을 때만): 판마다 recall[] — 인뎁스 재료(지면 칸 아님). 공개 파일에 쓰지 않는다."""
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    doc, st = load_json(LINES, {}), load_json(STATUS, {})
    d0 = (dt.date.fromisoformat(today) - dt.timedelta(days=7)).isoformat()
    ch = []
    for p in sorted(glob.glob(os.path.join(CHANGES, '*.json'))):
        d = os.path.basename(p)[:10]
        if d0 < d <= today:
            ch += [dict(c, date=d) for c in load_json(p, {}).get('changes') or [] if not c.get('first_data')]   # 자료를 처음 이은 것은 그 주의 변화가 아님
    out = {}
    for fid, fr in (doc.get('frames') or {}).items():
        ls = [ln for ln in doc.get('lines') or [] if ln.get('frame') == fid]
        tilts = [c for c in ch if c.get('frame') == fid and c.get('kind') == '기울기']
        out[fid] = {'name': fr.get('name'), 'lean': ((st.get('frames') or {}).get(fid) or {}).get('lean'),
                    'lean_moves': [(c['date'], c.get('before'), c.get('after')) for c in tilts],
                    'turned_on': [c['line'] for c in ch if c.get('frame') == fid and c.get('after') == ON],
                    'turned_off': [c['line'] for c in ch if c.get('frame') == fid and c.get('line') and c.get('after') != ON],
                    'lines': [{'id': ln['id'], 'from': ln.get('from'), 'to': ln.get('to'), 'lag': ln.get('lag'),
                               'state': ((st.get('lines') or {}).get(ln['id']) or {}).get('state'), 'rival': ln.get('rival')} for ln in ls],
                    'moved': len(tilts) + sum(1 for c in ch if c.get('frame') == fid and c.get('line'))}
    big = max(out, key=lambda k: out[k]['moved']) if out and any(v['moved'] for v in out.values()) else None
    if with_recall:
        rc = week_recall(doc, today)
        for fid, v in out.items():
            v['recall'] = (rc or {}).get(fid, []) if rc is not None else None
    return {'asof': today, 'since': d0, 'depth_frame': big, 'frames': out}


# ── 빠른 트랙 시험 (사전등록 core/factors/scout/20261209-고리-사전등록.md 그대로) ──
def _rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i])
    r = [0.0] * len(x)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and x[o[j + 1]] == x[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    a, b = _rank(x), _rank(y)
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    sa = math.sqrt(sum((v - ma) ** 2 for v in a))
    sb = math.sqrt(sum((v - mb) ** 2 for v in b))
    if not sa or not sb:
        return None
    return sum((a[i] - ma) * (b[i] - mb) for i in range(len(a))) / (sa * sb)


def block_sigma(x, y, block, nboot=500, seed=20261209):
    n = len(x)
    if n < 8:
        return None
    rnd = random.Random(seed)
    b = max(1, min(block, n // 3))
    vals = []
    for _ in range(nboot):
        idx = []
        while len(idx) < n:
            s = rnd.randrange(0, n - b + 1)
            idx += list(range(s, s + b))
        idx = idx[:n]
        r = spearman([x[i] for i in idx], [y[i] for i in idx])
        if r is not None:
            vals.append(r)
    if len(vals) < 10:
        return None
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))


# 사전등록 표(변환·시차·대상) — lines.json `test` 그대로, 결과를 본 뒤 바꾸지 않는다
PREREG = {
    'L-ai-3': {'x': 'fred:BAMLH0A0HYM2', 'transform': [('chg', 28)], 'lags_d': [14, 28, 56], 'target': ('rel', 'px:SMH', 'px:SPY'),
               'freq': 'w', 'want': -1},
    'L-ai-2': {'x': 'capex_ocf', 'transform': [('level', 0), ('chg', 182)], 'lags_d': [91, 182], 'target': ('rel', 'px:SMH', 'px:SPY'),
               'freq': 'q', 'want': -1, 'pub_lag_d': 45},   # sign +는 '비율↑→깨짐' — 대상이 SMH÷SPY라 기대 부호 −
}
MIN_HIST_DAYS = 365


def _hist_ok(name, today):
    rows = rows_of(name, today)
    return bool(rows) and (dt.date.fromisoformat(rows[-1][0]) - dt.date.fromisoformat(rows[0][0])).days >= MIN_HIST_DAYS, rows


def fast_test(today=None, years=2):
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    doc = load_json(LINES, {})
    start = (dt.date.fromisoformat(today) - dt.timedelta(days=365 * years)).isoformat()
    res = []
    for ln in doc.get('lines') or []:
        lid = ln['id']
        pr = PREREG.get(lid)
        warn = lag_over(ln)
        if warn:
            res.append({'id': lid, 'verdict': '제외', 'why': warn})
            continue
        if not pr:
            res.append({'id': lid, 'verdict': '대기', 'why': '과거 값 1년 미만이거나 대상 계열이 풀에 없음(사전등록 표 밖)'})
            continue
        ok, rows = _hist_ok(pr['x'], today)
        if not ok:
            res.append({'id': lid, 'verdict': '대기', 'why': f'{pr["x"]} 과거 값 1년 미만(풀)'})
            continue
        full = rows
        rows = [r for r in rows if r[0] >= start]
        if pr['freq'] == 'w':   # 주 표본(금요일 기준 마지막 값)
            wk = {}
            for d, v in rows:
                y, w, _ = dt.date.fromisoformat(d).isocalendar()
                wk[(y, w)] = (d, v)
            rows = [wk[k] for k in sorted(wk)]
        combos = []
        for tf, td in pr['transform']:
            for lag in [x for x in pr['lags_d'] if x <= MAX_LAG_D]:   # 3개월 넘는 시차는 시험하지 않음
                xs, ys = [], []
                for d, v in rows:
                    if tf == 'chg':
                        cut = (_mo(d, -round(td / 30.4)) + d[7:]) if pr['freq'] == 'q' else (dt.date.fromisoformat(d) - dt.timedelta(days=td)).isoformat()
                        b = _last_le(full, cut)
                        if not b or b[0] == d:
                            continue
                        xv = v - b[1] if is_diff(pr['x']) else (v / b[1] - 1 if b[1] else None)
                    else:
                        xv = v
                    d0 = (dt.date.fromisoformat(d) + dt.timedelta(days=pr.get('pub_lag_d', 0))).isoformat()   # 분기 실적은 공시 뒤부터
                    end = (dt.date.fromisoformat(d0) + dt.timedelta(days=lag)).isoformat()
                    if end > today or xv is None:
                        continue
                    yv = target_move(pr['target'], d0, end)
                    if yv is None:
                        continue
                    xs.append(xv)
                    ys.append(yv)
                rho = spearman(xs, ys)
                blk = max(1, lag // (7 if pr['freq'] == 'w' else 91))
                sg = block_sigma(xs, ys, blk) if rho is not None else None
                h = len(xs) // 2
                r1, r2 = (spearman(xs[:h], ys[:h]), spearman(xs[h:], ys[h:])) if h >= 3 else (None, None)
                combos.append({'transform': f'{tf}{td or ""}', 'lag_d': lag, 'n': len(xs), 'rho': None if rho is None else round(rho, 3),
                               'sigma': None if sg is None else round(sg, 3), 'half1': None if r1 is None else round(r1, 3),
                               'half2': None if r2 is None else round(r2, 3)})
        verdict, why = judge(ln, combos, pr.get('want'))
        res.append({'id': lid, 'verdict': verdict, 'why': why, 'combos': combos})
    return {'at': today, 'max_lag_d': MAX_LAG_D, 'about': '연결 고리 빠른 트랙 시험(core/factors/README.md 5절, 사전등록 core/factors/scout/20261209-고리-사전등록.md)',
            'lines': res}


def judge(ln, combos, want=None):
    """README 5절 통과 셋: ① 같은 변환 안 시차 셋 중 둘 이상 같은 부호 + 하나 이상 |ρ|≥0.2 & |ρ|>σ ② 앞·뒤 절반 부호 같음 ③ 이유(why)."""
    want = want or (1 if ln.get('sign', '+') == '+' else -1)
    best = None
    for tf in sorted({c['transform'] for c in combos}):
        cs = [c for c in combos if c['transform'] == tf and c['rho'] is not None and c['n'] >= 8]
        if not cs:
            continue
        nlag = len({c['lag_d'] for c in combos if c['transform'] == tf})
        same = [c for c in cs if c['rho'] * want > 0]
        strong = [c for c in same if abs(c['rho']) >= 0.2 and c['sigma'] is not None and abs(c['rho']) > c['sigma']]
        halves = [c for c in strong if c['half1'] is not None and c['half2'] is not None and c['half1'] * want > 0 and c['half2'] * want > 0]
        if len(same) >= min(2, nlag) and halves and ln.get('why'):
            return '통과', f'{tf}: 같은 부호 {len(same)}/{len(cs)}, 강한 시차 {len(strong)}, 절반 일치 {len(halves)}'
        best = best or f'{tf}: 같은 부호 {len(same)}/{len(cs)}, 강한 시차 {len(strong)}, 절반 일치 {len(halves)}'
    if best is None:
        return '표본 부족', '쓸 수 있는 조합 없음(n<8)'
    return '탈락', best


# ── 씨앗 판 파일(비공개 seoks-ledger frames/) ──
def seed_frames(fdir, today=None):
    today = today or dt.datetime.now(KST).strftime('%Y-%m-%d')
    doc = load_json(LINES, {})
    rules = tilt_rules(doc)
    os.makedirs(fdir, exist_ok=True)
    made = []
    for fid, fr in (doc.get('frames') or {}).items():
        p = os.path.join(fdir, f'{fid}.json')
        if os.path.exists(p):
            continue
        sc = fr.get('scenarios') or {}
        ls = [ln for ln in doc.get('lines') or [] if ln.get('frame') == fid]
        body = {'id': fid, 'rev': 0, 'name': fr.get('name'), 'axis': fr.get('axis'),
                'claim': sc.get('기본', ''), 'question': fr.get('name'),
                'lines': [ln['id'] for ln in ls],
                'scenarios': [{'s': s, 'p': None, 'looks_like': t, 'rule': '', 'tilt_rule': rules[fid].get(s, '')} for s, t in sc.items()],
                'rival': '', 'rivals_from_lines': [ln.get('rival') for ln in ls if ln.get('rival')],
                'would_break': sc.get('깨짐', ''), 'for_axes': '', 'born': today, 'updated': today, 'next_check': None,
                'state': '씨앗', 'track': [],
                **({} if sc.get('깨짐') else {'todo': ['would_break']}),
                'note': '연결 고리 사전(core/thesis/lines.json) 문장 그대로 — 확률·rule(결과 판정식)·rival(맞수 판)은 12/12 석코노미 1호 인뎁스가 처음 매김. tilt_rule = 고리 상태로 계산한 기울기(lines.py)' + ('' if sc.get('깨짐') else ' · 깨짐 시나리오 없음 — would_break는 1호가 채움(FRAMES 3절: 채우기 전엔 확률을 매기지 않음)')}
        json.dump(body, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        made.append(fid)
    return made


# ── 시험 ──
def selftest():
    """시험 사례는 옛 적용일(12/12)로 짜여 있어 시험 동안만 imp_weights 적용일을 12/12로 둔다(실제 파일은 동결 시작 12/15)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import imp_weights
    keep = imp_weights._doc
    imp_weights._doc = lambda: dict(keep(), apply_from={'brief': '2026-12-12', 'seokonomy': '2026-12-12'})
    try:
        return _selftest()
    finally:
        imp_weights._doc = keep


def _selftest():
    global _FIX
    import tempfile
    import frame_score

    def daily(start, n, f):
        d, out, i = dt.date.fromisoformat(start), [], 0
        while len(out) < n:
            if d.weekday() < 5:
                out.append((d.isoformat(), f(i)))
                i += 1
            d += dt.timedelta(days=1)
        return out
    _FIX = {
        'dram:ddr5_rdimm_32gb_4800_5600': daily('2026-10-01', 50, lambda i: 300 - 2 * i),   # 4주에 약 −13%
        'dram:server_rdimm_contract': [('2026-10-01', 250.0), ('2026-11-01', 240.0)],
        'dram:ddr5_16gb_2gx8_4800_5600': daily('2026-10-01', 50, lambda i: 20.0),
        'fred:BAMLH0A0HYM2': daily('2024-01-01', 800, lambda i: 3 + 0.001 * i),
        'krx_idx:vkospi': daily('2025-06-01', 300, lambda i: 20 + (30 if i == 299 else 0)),
        'customs10:semi:10': [('2025-10-01', 100.0), ('2025-11-01', 100.0), ('2026-10-01', 150.0), ('2026-11-01', 130.0)],
        'customs10:semi:20': [('2025-10-01', 200.0), ('2025-11-01', 200.0), ('2026-10-01', 280.0), ('2026-11-01', 250.0)],
        'customs10:semi:M': [('2025-10-01', 300.0), ('2026-10-01', 400.0)],
        'px:SMH': daily('2024-01-01', 800, lambda i: 100 + 0.1 * i), 'px:SPY': daily('2024-01-01', 800, lambda i: 100 + 0.05 * i),
    }
    today = '2026-12-09'
    # 문법
    assert parse('chg4w(dram:ddr5_16gb_spot) < -5')[1] == 1
    assert parse('customs10_semi_yoy_accel < 0 for 2 releases')[1] == 2
    for bad in ('', 'x >> 1', 'foo(x)<1'):
        try:
            parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    assert lag_days('1분기') == 91 and lag_days('4~12주') == 84 and lag_days('1~2개월') == 61
    assert lag_over({'id': 'a', 'lag': '1~3개월'}) is None and lag_over({'id': 'b', 'lag': '1~2분기'})   # 3개월 상한
    # 계산 이름
    r = computed('spot_contract_ratio', today)
    assert r and r[-1][1] < 1.0, r[-1]
    acc = computed('customs10_semi_yoy_accel', today)
    assert len(acc) >= 2 and acc[-1][1] < 0 and acc[-2][1] < 0, acc
    assert computed('capex_ocf', today) == []
    # 12/25 새로 이은 재료 — 신용÷예탁금(둘 다 있는 날만)·수출 수주 전년비·ETF 순위·디램 과거 값 잇기
    _FIX.update({'kis:credit_loan': [('2026-12-07', 30.0), ('2026-12-08', 33.0)], 'kis:cust_deposit': [('2026-12-08', 100.0)],
                 'moea:eo_ict_elec': [('2025-11-01', 50.0), ('2026-10-01', 90.0), ('2026-11-01', 100.0)], 'etfflow:rank_ai_semi': [('2026-12-08', 2.0)]})
    assert computed('credit_deposit', today) == [('2026-12-08', 33.0)]
    assert computed('tw_export_orders_yoy', today) == [('2026-11-01', 100.0)]
    assert eval_trigger('flow5d_rank <= 3', today)[0] is True
    for k in ('kis:credit_loan', 'kis:cust_deposit', 'moea:eo_ict_elec', 'etfflow:rank_ai_semi'):
        _FIX.pop(k)
    b16 = 'dram:ddr5_16gb_2gx8_4800_5600'
    wb = with_back(b16, [('2026-12-02', 59.0), ('2026-12-24', 49.2)])
    assert wb[-2:] == [('2026-12-02', 59.0), ('2026-12-24', 49.2)] and wb[-3][0] < '2026-12-02' and len(wb) > 300
    assert with_back(b16, []) == [] and with_back('px:MU', [('2026-12-02', 1.0)]) == [('2026-12-02', 1.0)]
    doc = load_json(LINES, {})
    tmp = tempfile.mkdtemp()
    sp, cd = os.path.join(tmp, 's.json'), os.path.join(tmp, 'ch')
    out, ch = run(today, doc=doc, prev={}, status_path=sp, changes_dir=cd)
    L = out['lines']
    assert L['L-mem-1']['state'] == ON and L['L-mem-1']['dir'] == '내림', L['L-mem-1']
    assert L['L-mem-2']['state'] == ON          # 현물 < 계약
    assert L['L-mem-3']['state'] == OFF
    assert L['L-mem-4']['state'] == ON, L['L-mem-4']   # 두 번 연속 감속
    assert eval_trigger('customs10_semi_yoy_accel < 0 for 2 releases', '2026-11-15')[0] is True   # 11/20 발표 전 — 11/10까지
    keep = _FIX['customs10:semi:10']
    _FIX['customs10:semi:10'] = [('2025-10-01', 100.0), ('2025-11-01', 100.0), ('2026-10-01', 150.0), ('2026-11-01', 145.0)]
    assert eval_trigger('customs10_semi_yoy_accel < 0 for 2 releases', today)[0] is False   # 앞 발표 가속 → 한 번 감속만으론 꺼짐
    _FIX['customs10:semi:10'] = keep
    assert L['L-mem-6']['state'] == NODATA and 'need' in L['L-mem-6']
    assert L['L-ai-2']['state'] == NODATA
    assert L['L-kr-1']['state'] == ON, L['L-kr-1']
    assert L['L-ai-3']['state'] == OFF
    assert ch == [] and out.get('first_run')          # 첫 판은 바뀜 기록 없음
    assert out['frames']['F-mem-cycle']['lean'] == '기본' and out['frames']['F-mem-cycle']['rules']['깨짐'] is True, out['frames']['F-mem-cycle']
    assert out['frames']['F-kr-flow']['lean'] == '공포'
    blob = json.dumps(out, ensure_ascii=False)
    assert '"value"' not in blob and '300' not in blob   # 값 안 씀
    # 다음 날: 서버 현물 회복 → L-mem-1 꺼짐 → 바뀜 기록
    _FIX['dram:ddr5_rdimm_32gb_4800_5600'] = _FIX['dram:ddr5_rdimm_32gb_4800_5600'] + [('2026-12-10', 400.0)]
    _RC.clear()
    out2, ch2 = run('2026-12-10', doc=doc, prev=out, status_path=sp, changes_dir=cd)
    assert out2['lines']['L-mem-1']['state'] == OFF and out2['lines']['L-mem-1']['since'] == '2026-12-10'
    assert any(c.get('line') == 'L-mem-1' and c['after'] == OFF for c in ch2), ch2
    assert os.path.exists(os.path.join(cd, '2026-12-10.json'))
    # 자료 없음 → 켜짐은 first_data 표시(그날의 변화가 아님), 꺼짐 → 켜짐은 표시 없음
    nd = json.loads(json.dumps(out)); nd['lines']['L-mem-4']['state'] = NODATA; nd['lines']['L-kr-1']['state'] = OFF
    _, ch3 = run(today, doc=doc, prev=nd, write=False)
    m3 = {c['line']: c for c in ch3 if c.get('line')}
    assert m3['L-mem-4'].get('first_data') and 'first_data' not in m3['L-kr-1'], ch3
    # frame_score line() 문법
    st = out2['lines']
    assert frame_score.eval_line_rule('line(L-mem-4)==1 & line(L-mem-1)==0', st) is True
    assert frame_score.eval_line_rule('line(L-mem-6)==1', st) is None
    assert frame_score.eval_line_rule('line(L-mem-3)', st) is False
    frame_score.parse('line(L-mem-1)==1 & px:MU>1')
    # 채점: 켜진 채 lag 지난 주마다
    s = {'state': ON, 'since': '2026-01-01'}
    ln = {'id': 'L-ai-3', 'trigger': 'chg4w(fred:BAMLH0A0HYM2) > 0.5', 'sign': '-', 'lag': '0~8주'}
    score_line(ln, s, '2026-03-02')
    assert s.get('hit', {}).get('n') == 1 and s['hit']['ok'] == 0, s     # SMH가 SPY보다 올랐음 → 기대(내림)와 반대
    for k in range(1, 6):
        score_line(ln, s, (dt.date(2026, 3, 2) + dt.timedelta(days=7 * k)).isoformat())
    assert s['state'] == REST and s['hit']['n'] == 6, s
    assert s['recent'] == [] and s['rest_until']
    # 뇌 로직: long.json beta 판정이 있으면(적용일 뒤) 6주 규칙 대신 Beta — '참고'면 6주 반대라도 쉬지 않음, '쉼'이면 쉼
    global LONG_PATH
    _lp = LONG_PATH
    try:
        LONG_PATH = os.path.join(tmp, 'long.json')
        json.dump({'lines': {'L-ai-3': {'beta': {'verdict': '참고'}}}}, open(LONG_PATH, 'w', encoding='utf-8'))
        s2 = {'state': ON, 'since': '2026-09-01'}
        for k in range(6):
            score_line(ln, s2, (dt.date(2026, 12, 14) + dt.timedelta(days=7 * k)).isoformat())
        assert s2['state'] == ON and s2.get('beta') == '참고', s2
        json.dump({'lines': {'L-ai-3': {'beta': {'verdict': '쉼'}}}}, open(LONG_PATH, 'w', encoding='utf-8'))
        s3 = {'state': ON, 'since': '2026-09-01'}
        score_line(ln, s3, '2026-12-14')
        assert s3['state'] == REST, s3
        assert beta_verdict_of('L-ai-3', '2026-12-09') is None   # 적용일 전 — 옛 규칙(적용 12/10로 당김 — 12/9 18:41)
    finally:
        LONG_PATH = _lp
    back, _ = run('2026-12-09', doc={'frames': {}, 'lines': [dict(ln, id='L-ai-3', frame='F-x')]},
                  prev={'lines': {'L-ai-3': dict(s, rest_until='2026-12-01')}}, write=False)
    assert back['lines']['L-ai-3']['state'] != REST and back['lines']['L-ai-3'].get('recent') == [] and 'rest_until' not in back['lines']['L-ai-3']
    # 시험
    t = fast_test(today)
    v = {x['id']: x for x in t['lines']}
    assert v['L-mem-1']['verdict'] == '대기' and v['L-ai-3']['verdict'] in ('통과', '탈락', '표본 부족'), v['L-ai-3']
    assert abs(spearman([1, 2, 3, 4], [2, 4, 6, 8]) - 1.0) < 1e-9
    # 씨앗
    fd = os.path.join(tmp, 'frames')
    assert sorted(seed_frames(fd, today)) == ['F-ai-capex', 'F-kr-flow', 'F-mem-cycle'] and seed_frames(fd, today) == []
    f = json.load(open(os.path.join(fd, 'F-mem-cycle.json')))
    assert f['would_break'] and all(s['p'] is None and s['rule'] == '' for s in f['scenarios'])
    frame_score.parse(f['scenarios'][0]['tilt_rule'])
    k = json.load(open(os.path.join(fd, 'F-kr-flow.json')))
    assert [x['s'] for x in k['scenarios']] == ['기본', '과열', '공포'] and k['would_break'] == '' and '깨짐 시나리오 없음' in k['note']
    _FIX = None
    # 뇌 로직 6: week --recall — 판의 고리 단서에 닿는 꺼낸 카드만, 장부 없으면 None
    import tempfile
    lg = tempfile.mkdtemp()
    dd = os.path.join(lg, 'digest', 'day', '2026-12-08')
    os.makedirs(dd)
    json.dump({'recs': [{'kind': 'line', 'line': 'L-x', 'frame': 'F-a', 'cues': ['L-x'], 'cards': [{'card': 'k1', 'A': 0.2, 'opposite': False, 'cues': []}]},
                        {'kind': 'crowd', 'cues': ['MU'], 'cards': [{'card': 'k2', 'A': 0.5, 'opposite': False, 'cues': ['s:b']},
                                                                    {'card': 'k3', 'A': 0.9, 'opposite': False, 'cues': ['zz']}]}]},
              open(os.path.join(dd, 'recall.json'), 'w'), ensure_ascii=False)
    fd = {'frames': {'F-a': {}, 'F-b': {}}, 'lines': [{'id': 'L-x', 'frame': 'F-a', 'from': 's:a', 'to': 's:b'}, {'id': 'L-y', 'frame': 'F-b', 'from': 'q', 'to': 'r'}]}
    wr = week_recall(fd, '2026-12-09', ledger=lg)
    assert [x['card'] for x in wr['F-a']] == ['k2', 'k1'] and wr['F-b'] == [], wr
    assert week_recall(fd, '2026-12-09', ledger='') is None or os.environ.get('LEDGER_DIR')
    print('lines selftest 통과')


if __name__ == '__main__':
    a = sys.argv[1:]
    opt = (lambda k, d=None: a[a.index(k) + 1] if k in a else d)
    if a[:1] == ['run']:
        out, ch = run(opt('--today'), write='--dry' not in a)
        print(json.dumps({'counts': out['counts'], 'changes': len(ch), 'lean': {k: v['lean'] for k, v in out['frames'].items()}}, ensure_ascii=False))
    elif a[:1] == ['replay']:   # 12/25: 지난날을 지금 풀로 다시 판정(쓰지 않음) — 하이일드 읽기 고침 뒤 답이 달라졌을 날 찾기. 값 없이 상태·기울기만
        d0, d1 = dt.date.fromisoformat(opt('--from')), dt.date.fromisoformat(opt('--to'))
        rows = []
        while d0 <= d1:
            if d0.weekday() < 5:
                out, _ = run(d0.isoformat(), write=False, prev={})
                rows.append({'day': d0.isoformat(), 'lines': {k: v.get('state') for k, v in out['lines'].items()},
                             'lean': {k: v['lean'] for k, v in out['frames'].items()}})
            d0 += dt.timedelta(days=1)
        old = load_json(STATUS, {})
        res = {'_설명': '하이일드(fred) 읽기 고침(12/25) 뒤 지난날 다시 판정 — 쓰지 않은 모의, 값 없음', 'made': dt.datetime.now(KST).isoformat(timespec='minutes'),
               'was': {'lines': {k: v.get('state') for k, v in (old.get('lines') or {}).items()}, 'lean': {k: v.get('lean') for k, v in (old.get('frames') or {}).items()}},
               'days': rows}
        p = opt('--out', os.path.join(HUB, 'core', 'ops', 'lines_replay.json'))
        json.dump(res, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(json.dumps([[r['day'], r['lines'].get('L-ai-3'), r['lean'].get('F-ai-capex')] for r in rows], ensure_ascii=False))
    elif a[:1] == ['week']:
        print(json.dumps(week(opt('--today'), with_recall='--recall' in a), ensure_ascii=False, indent=1))
    elif a[:1] == ['test']:
        r = fast_test(opt('--today'))
        p = opt('--out', TEST_OUT)
        json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(json.dumps({x['id']: x['verdict'] for x in r['lines']}, ensure_ascii=False))
    elif a[:1] == ['seed-frames']:
        d = opt('--dir')
        print('씨앗 판', seed_frames(d))
    elif a[:1] == ['lags']:   # 앞보기 상한 점검 — 넘는 고리 경고(끝 코드 1)
        ws = [w for w in (lag_over(ln) for ln in load_json(LINES, {}).get('lines') or []) if w]
        print('\n'.join(ws) or f'모든 고리 lag ≤ {MAX_LAG_D}일')
        sys.exit(1 if ws else 0)
    elif a[:1] == ['selftest']:
        selftest()
    else:
        print(__doc__)
