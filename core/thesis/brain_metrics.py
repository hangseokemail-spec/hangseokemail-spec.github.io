#!/usr/bin/env python3
"""뇌 로직 지표 M1~M9 하루 계산 + 비상 조건 감시 (일감 20261209-1700의 10번, 설계 core/council/2026-12-09-brain/final.md 5절).

토큰 0(표준 라이브러리 + 허브 코드). 서버 작업 brain-metrics(매일 23:55, 허브 저장소 + seoks-ledger 체크아웃)가 부른다.

    python3 core/thesis/brain_metrics.py daily --date YYYY-MM-DD [--ledger DIR]   # → core/thesis/brain_metrics/<날짜>.json (숫자만)
    python3 core/thesis/brain_metrics.py guard --date YYYY-MM-DD [--ledger DIR]   # 비상 조건 5개 → 걸리면 brain_fallback.json on + hq 편지
    python3 core/thesis/brain_metrics.py week --until 2026-12-19 [--since 2026-12-15] [--letter]   # 첫 주 점검 → brain_metrics/week-<until>.json
    python3 core/thesis/brain_metrics.py simulate                                 # 비상 조건을 하나씩 일으켜 전환되는지(임시 폴더)
    python3 core/thesis/brain_metrics.py selftest

지표 칸(발행물별 'brief'·'seokonomy', 틀은 imp_weights.metrics_doc): M값은 {'new','old',…,'pass'} 또는 None, 못 잰 까닭은 'why'{M: 까닭}.
- 공개 허브에는 숫자만 쓴다(카드 id·종목·원문 없음). 재료는 비공개 장부(L/digest/day/<날짜>/imp.json의 shadow, L/digest/preempt.jsonl).
- 비상 전환(core/thesis/brain_fallback.json on)은 imp_weights.applies()를 거짓으로 만들어 brief_select·triage·week·lines가 옛 방식으로 돈다.
  끄기는 전략실이 손으로(on:false). 동결 시작(12/15 판 — rules_by_date.json brain_freeze) 전 판은 시험 운전 — 재기만 하고 전환·편지는 하지 않는다.
- 어느 조건을 전환에 쓰는지는 core/thesis/brain_guard.json armed(전략실이 고침). 3c(1차 원천 비중)는 감시만.
- 지표 M2~M4는 채점 줄의 갈래별 대칭 채점(importance.preempt arms)으로 잰다 — 옛 순서·공개 지면을 같은 잣대로(Astra 검토 ①).
- 판마다 새 순서 정상 적용 여부(slate imp_status)를 apply로 세고, 실패면 hq 편지 '-brain-적용실패-'.
- week: 동결 첫 주 점검(사전등록 core/factors/scout/20261215-동결-사전등록.md 7절) — 서버 brain-week1 12/20.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import statistics
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'brief', 'tools'))
import imp_weights  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
VER = 'brain-metrics-2026-12-09.1'
import edrules  # noqa: E402 — 판 날짜별 규칙(core/brief/rules_by_date.json)
FREEZE_FROM = edrules.since('brain_freeze', 'freeze') or '2026-12-15'   # 동결·지표 누적 시작(그날 판 포함) — 날짜 원본 rules_by_date.json brain_freeze, imp_weights.json apply_from과 같아야 함(selftest)
HOT_MIN, HOT_MAX = 7, 12
LEN_TOL = 0.10                      # 분량 ±10%
LEN_BASE_N = 10                     # 분량 기준선 최소 판 수(동결 전 4주가 목표, 모자라면 '못 잼')
COST_MULT, COST_FLOOR = 1.5, 0.5    # 뇌 로직 새 비용 하루 평소 1.5배 & 0.5달러 넘으면
MONTH_CAP = 10.0                    # 새 정기 비용 월 10달러(M9)
FEED_HOURS = 48                     # 핵심 피드 평일 시간 48시간
CORE_FEEDS = ('feed-reports', 'feed-sec', 'feed-macro')
BRAIN_JOBS = ('brain-imp', 'brain-recall', 'brain-preempt', 'brain-metrics', 'memory-replay')   # brain-imp 더함(12/11 검수 11)
IMP_COVER_MIN = 0.5                 # 그날 판 후보 중 I가 계산된 비율이 이보다 낮으면 hq 편지(즉시) — 검수 11
TIME_TERMS = ('P_crowd', 'P_price', 'P_cons', 'X')   # 시세·보도·추정치를 읽는 칸 — 선정 뒤 자료가 샐 수 있는 곳(c1)
TERM_TOL = 0.05                     # 그 칸(0~1)이 이만큼 넘게 다르면 샌 것으로 봄
LEAK_TOL = 0.5                      # 다시 계산한 I가 저장값과 이만큼 넘게 다르면 '뒤 정보 섞임' 의심
# 화면에 나오면 안 되는 설계 개념어(final.md 4절 '화면 글에 설계 개념어를 쓰지 않는 규칙')
CONCEPT_RE = re.compile(r'뇌 로직|선점 점수|선점 구제|선행·선점|이미 알려짐|조용한 선행|그림자 판|K_eff|P_crowd|P_cons|P_price|imp\.json|preempt|recall\[|t_sel|t_crowd|t_cons|t_px|L_src|lead_prior')
PIN_KW = {'P-credit': ['신용 스프레드', '하이일드', '스프레드', '회사채'], 'P-funding': ['자금시장', 'SOFR', '레포', '단기자금', '유동성'],
          'P-vixterm': ['VIX', '변동성', '공포지수'], 'P-guide': ['가이던스'], 'P-export': ['수출통제', '수출 통제', '수출 규제', '반출'],
          'P-break': None}   # P-break는 금고 안(보유) — 공개 지면으로 잴 수 없음
STOP = {'급등', '급락', '경색', '변화', '지표', '조건', '방향', '합', '평균', '분기', '매출', '성장률', '회사', '전체', '부문', '다음', '해'}
DEFAULT_ARM = {'1': True, '2': True, '3a': True, '3b': True, '3c': False, '4a': True, '4b': True, '5a': True, '5b': True}
COND_NAME = {'1': '선정 뒤 값이 점수에 들어감·시간대 선후 뒤집힘', '2': '잊지 않는 목록·논리 카드 깨짐이 1거래일 안에 지면에 없음',
             '3a': '핵심 피드 48시간 누락', '3b': '한 사건이 핫이슈 절반 넘게', '3c': '1차 원천 비중 40% 미만',
             '4a': '하루 비용 평소 1.5배 초과', '4b': '작업 2회 연속 실패', '5a': '건수·분량 이탈 3일 연속', '5b': '설계 개념어·비공개 값 화면 노출'}


def _load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _jl(p):
    out = []
    try:
        with open(p, encoding='utf-8') as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def _save(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def _dtm(s):
    if not s:
        return None
    try:
        x = dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
    except ValueError:
        return None
    return x if x.tzinfo else x.replace(tzinfo=KST)


class Paths:
    """읽고 쓰는 곳 — 시험에선 임시 폴더로 바꿔 끼운다."""
    def __init__(self, hub=HUB, ledger=None, runner_root=None, now=None):
        self.hub = hub
        self.ledger = ledger
        self.runner_root = runner_root if runner_root is not None else os.environ.get('RUNNER_ROOT')
        self.now = now or dt.datetime.now(KST)
        j = lambda *a: os.path.join(hub, *a)
        self.editions = j('core', 'brief', 'editions')
        self.feeds = j('core', 'data', 'feeds', 'status.json')
        self.cost = j('core', 'ops', 'ask', 'ledger')
        self.m5 = j('core', 'thesis', 'memory', 'm5.json')
        self.misses = j('core', 'thesis', 'memory', 'misses.jsonl')
        self.pinned_st = j('core', 'thesis', 'memory', 'pinned_status.json')
        self.status = j('core', 'thesis', 'status.json')
        self.out = j('core', 'thesis', 'brain_metrics')
        self.guard_state = j('core', 'thesis', 'brain_metrics', 'guard_state.json')
        self.fallback = j('core', 'thesis', 'brain_fallback.json')
        self.arm = j('core', 'thesis', 'brain_guard.json')
        self.inbox = j('core', 'signal', 'hq', 'inbox')

    def day(self, date, name):
        return os.path.join(self.ledger, 'digest', 'day', date, name) if self.ledger else None

    def preempt(self):
        return os.path.join(self.ledger, 'digest', 'preempt.jsonl') if self.ledger else None


# ── 판 읽기 ──
def edition(P, date):
    return _load(os.path.join(P.editions, f'{date}.json'))


def edition_dates(P, until=None):
    try:
        ds = sorted(f[:10] for f in os.listdir(P.editions) if re.match(r'\d{4}-\d{2}-\d{2}\.json$', f))
    except OSError:
        return []
    return [d for d in ds if not until or d <= until]


def hot_of(ed):
    return ((ed or {}).get('front') or {}).get('hot') or []


def front_order(ed, sh):
    """지표 M1~M4의 'new' 줄 — 공개 지면 순서(꼭지마다 첫 카드, 지정 꼭지 뺌). 채점(importance.preempt 갈래 'pub')과 같은 함수."""
    import importance
    return importance.front_order(ed, sh)


def front_text(ed):
    """화면에 나가는 글(앞면 전체) — 칸 이름은 빼고 값만."""
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            for k, v in x.items():
                if k in ('cards', 'by', 'link', 'src', 'research', 'conf', 'rank', 'axis', 'window', 'thr', 'off_axis'):
                    continue
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk((ed or {}).get('front') or {})
    return '\n'.join(out)


def hot_chars(ed):
    return sum(len(front_text({'front': {'hot': [h]}})) for h in hot_of(ed))


# ── 지표 M1~M9 ──
def _top3(lst):
    return [x for x in (lst or []) if x][:3]


ARM_OF = {'new': 'pub', 'old': 'old', 'spread': 'spread', 'random': 'random', 'blend': 'blend', 'rescued': 'new'}
# 지표 줄 → 채점 갈래: new = 공개 지면(새 로직 실제 결과) · old = 옛 순서 · spread 확산순 · random 무작위 ·
# blend = 50:50 점수순(구제 전 — 점수식 효과) · rescued = 구제 뒤(구제 규칙 효과). Astra 검토 위험 ③: 세 단계를 나눠 본다.


def _arm(rec, arm, day=None):
    """채점 줄에서 그 갈래의 결과(importance.preempt arms). day를 주면 그 판에 고른 결과일 때만."""
    a = ((rec or {}).get('arms') or {}).get(arm)
    if not isinstance(a, dict) or (day and a.get('ed') != day):
        return None
    return a


def _known(cid, imp, recs, day=None, arm=None):
    """그 판에 고를 때 '이미 알려짐' — 그 판 기준 선정 전 3일 안 같은 사건 보도 급증(t_crowd_before), 선정 직전 세션 |z|≥2,
    또는 선정 때 P_price=0(없으면 P_crowd=0으로 대신). 판 기준 값이 없으면(그 카드를 그 판에 처음 고른 게 아님) P 칸만으로."""
    r = recs.get(cid)
    a = _arm(r, arm, day) if arm else None
    base = a if a is not None else (r if r and (day is None or r.get('ed') == day) else None)
    if base is not None:
        if base.get('t_crowd_before'):
            return True
        if isinstance(base.get('z_eve'), (int, float)) and abs(base['z_eve']) >= 2:
            return True
    x = imp.get(cid) or {}
    if x.get('P_price') is not None:
        return x['P_price'] == 0
    if x.get('P_crowd') is not None:
        return x['P_crowd'] == 0
    if base is not None and (base.get('state') or {}).get('crowd_before') is None:
        return False   # 선정 전 확산 검사가 실제로 돌았고 급증 없음
    return None


def _by_ver(rs):
    """판정은 선정 당시 규칙판에 귀속(GPT 검토 결정 4) — 판(ver)별 건수."""
    out = {}
    for r in rs:
        k = str(r.get('ver') or '?')
        out[k] = out.get(k, 0) + 1
    return out


def _rate(vals):
    v = [x for x in vals if x is not None]
    return (round(sum(1 for x in v if x) / len(v), 3), len(v)) if v else (None, 0)


def collect(P, date, since=None):
    """since(기본 FREEZE_FROM, 그날 포함)~date 판마다 갈래별 상위 3(importance.arm_lists — 채점과 같은 목록) + 채점 줄 → 지표 재료."""
    import importance
    recs = {}
    for r in _jl(P.preempt()) if P.ledger else []:
        recs[r.get('card')] = r   # 같은 카드는 뒤(최신) 줄
    days = []
    d = dt.date.fromisoformat(since or FREEZE_FROM)
    end = dt.date.fromisoformat(date)
    while d <= end:
        ds = d.isoformat()
        arms = importance.arm_lists(ds, P.ledger, editions=P.editions, hub_draft=os.path.join(P.hub, 'core', 'brief', 'draft'))
        if arms:
            sh = importance.day_shadow(ds, P.ledger, os.path.join(P.hub, 'core', 'brief', 'draft')) or {}
            doc = _load(P.day(ds, 'imp.json'), {}) if P.ledger else {}
            days.append((ds, arms, (doc or {}).get('cards') or {}, sh.get('imp_status')))
        d += dt.timedelta(days=1)
    return days, recs


def brief_metrics(P, date, since=None):
    since = since or FREEZE_FROM
    M, why = {}, {}
    if not P.ledger:
        for m in ('M1', 'M2', 'M3', 'M4', 'M7', 'M8'):
            why[m] = '비공개 장부(LEDGER_DIR) 없음 — 서버에서만 잰다'
        days, recs = [], {}
    else:
        days, recs = collect(P, date, since)
        if not days:
            for m in ('M1', 'M2', 'M3', 'M4', 'M7', 'M8'):
                why[m] = f'그림자 셋이 아직 없음({since}부터 imp.json shadow)'
    # 적용 상태(Astra 검토 ⑤) — 판마다 새 순서가 정상 적용됐나(slate imp_status)
    st = [(d, s) for d, _, _, s in days]
    M['apply'] = {'days': len(st), 'ok': sum(1 for _, s in st if isinstance(s, dict) and s.get('ok')),
                  'fail': sum(1 for _, s in st if isinstance(s, dict) and not s.get('ok') and s.get('applied')),
                  'unknown': sum(1 for _, s in st if not isinstance(s, dict)),
                  'today': next((s for d, s in st if d == date), None)}
    if days:
        # M1 — 1~3위 이미 알려짐 비율(옛 순서 대비 −15%p 이하). 판마다 그 판 기준으로(같은 카드도 판이 다르면 따로)
        kn = {k: [] for k in ARM_OF}
        today = {}
        for d, arms, imp, _ in days:
            for k, a in ARM_OF.items():
                vals = [_known(c, imp, recs, d, a) for c in arms.get(a) or []]
                kn[k] += vals
                if d == date:
                    today[k] = _rate(vals)[0]
        r = {k: _rate(v) for k, v in kn.items()}
        m1 = {k: r[k][0] for k in kn}
        m1['n'] = r['new'][1]
        m1['n_old'] = r['old'][1]
        m1['today'] = today or None
        m1['pass'] = None if None in (m1['new'], m1['old']) else m1['new'] <= m1['old'] - 0.15
        M['M1'] = m1
        # M2·M3·M4 — 갈래마다 그 갈래가 고른 판 날짜로 같은 잣대로 채점한 결과(importance.preempt arms — Astra 검토 ①). 라벨 익은 것만
        lab = {k: [] for k in ARM_OF}
        no_arm = 0
        for d, arms, imp, _ in days:
            for k, a in ARM_OF.items():
                for c in arms.get(a) or []:
                    ar = _arm(recs.get(c), a, d)
                    if ar is None:
                        no_arm += 1 if (recs.get(c) and a in ('pub', 'old')) else 0
                        continue
                    y = (ar.get('y') or {}).get('Y4')
                    y = (ar.get('y') or {}).get('y5') if y is None else y
                    if y is not None:
                        lab[k].append(dict(ar, _y=y))
        if not lab['new'] and not lab['old']:
            for m in ('M2', 'M3', 'M4'):
                why[m] = '라벨이 아직 안 익음(y5 5거래일·Y4 4주 — 월간 회차 brain_rounds)'
        else:
            def med_lead(rs):
                v = sorted(x['lead'] for x in rs if x['_y'] == 1 and x.get('lead') is not None)
                return (v[len(v) // 2] if v else None), len(v)
            ln, nn = med_lead(lab['new'])
            lo, no = med_lead(lab['old'])
            M['M2'] = {'new': ln, 'old': lo, 'n_new': nn, 'n_old': no,
                       'pass': None if ln is None or lo is None else (ln > 0 and ln >= lo + 2)}
            win = lambda x: 'Y4' if (x.get('y') or {}).get('Y4') is not None else 'y5'
            hit = lambda rs: _rate([(x.get('verdicts') or {}).get(win(x)) == '선점 적중' for x in rs])
            h = {k: hit(v) for k, v in lab.items()}
            M['M3'] = {'new': h['new'][0], 'old': h['old'][0], 'spread': h['spread'][0], 'blend': h['blend'][0], 'rescued': h['rescued'][0],
                       'n': h['new'][1], 'n_old': h['old'][1], 'ref': h['new'][1] < 30,
                       'pass': None if None in (h['new'][0], h['old'][0]) else (h['new'][0] >= h['old'][0] + 0.10 and (h['spread'][0] is None or h['new'][0] >= h['spread'][0]))}
            p3 = lambda rs: _rate([x['_y'] == 1 for x in rs])
            (pn, n_n), (po, n_o) = p3(lab['new']), p3(lab['old'])
            M['M4'] = {'new': pn, 'old': po, 'n_new': n_n, 'n_old': n_o, 'pass': None if None in (pn, po) else pn >= po - 0.05}
        if no_arm:
            M['no_arm'] = no_arm   # 갈래 채점이 빠진 칸 수(옛 채점 줄) — 0이어야 비교가 공정
        # M7 — 선점 구제 헛짚음률(동결 기간 판에 실제로 실린 구제 글만). 4주 ≤60%, 8주 ≤50%, 13주는 판정 안 함
        inwin = [x for x in recs.values() if since <= str(x.get('ed') or '')[:10] <= date and not x.get('shadow_only')]
        m7 = {}
        for w_, cap in (('Y4', 0.60), ('Y8', 0.50)):
            qs = [x for x in inwin if x.get('quiet') and x.get('selected')]
            hv = lambda x: ((x.get('label') or {}).get('hit') or {}).get(w_) if isinstance((x.get('label') or {}).get('hit'), dict) else 'old'
            q = [x for x in qs if hv(x) in (0, 1)]
            undet = sum(1 for x in qs if hv(x) is None and ((x.get('label') or {}).get(w_) is not None))
            old = sum(1 for x in qs if hv(x) == 'old')
            if q or undet or old:
                rt, n = _rate([hv(x) == 0 for x in q])
                m7[w_] = {'rate': rt, 'n': n, 'pass': None if rt is None else rt <= cap, 'undetermined': undet, 'old_def': old, 'by_ver': _by_ver(q)}
        if m7:
            ps = [v['pass'] for v in m7.values() if v['pass'] is not None]
            M['M7'] = {'rate': (m7.get('Y4') or {}).get('rate'), 'n': (m7.get('Y4') or {}).get('n'), 'w': m7,
                       'pass': None if not ps else all(ps)}
        else:
            why['M7'] = '라벨 익은 구제 글 없음'
        # M8 — K 아래 1/3 대 위 1/3 선점 적중률(수집만, 동결 기간 실제 대상 줄만)
        ks = sorted((x for x in inwin if x.get('K') is not None and x.get('verdict') not in (None, '대기')), key=lambda x: x['K'])
        if len(ks) >= 6:
            t = len(ks) // 3
            lo3, hi3 = _rate([x['verdict'] == '선점 적중' for x in ks[:t]]), _rate([x['verdict'] == '선점 적중' for x in ks[-t:]])
            M['M8'] = {'low_k': lo3[0], 'high_k': hi3[0], 'n_each': t, 'ref': True}
        else:
            why['M8'] = '라벨 익은 줄 6건 미만'
    # M5 — 빠른 트랙 거짓 통과(무작위 1,000회)
    m5 = _load(P.m5) or {}
    import gate as _G
    mr = _G.m5_rate(m5)   # m5_real·gate.py m5 두 꼴 모두
    o = (m5.get('old_gate_NW_1sigma') or m5.get('old_gate') or {}).get('pass')
    if mr is None:
        why['M5'] = 'core/thesis/memory/m5.json 없음(gate.py m5)'
    else:
        M['M5'] = {'new': mr['rate'], 'old': o, 'pass': _G.m5_ok(m5), 'at': m5.get('at'), 'seed': mr['seed']}
        if mr['tuning']:   # 0.09를 정할 때 본 씨앗이거나 씨앗 모름 — 판정 보류(결정 3)
            why['M5'] = '문턱 조정에 쓴 씨앗(또는 씨앗 모름)으로 잰 값 — 다른 씨앗으로 다시 잼(gate.py m5 / m5_real.py)'
    # M6 — 놓침(빠른·느린 사건). 옛 순서 놓침 기준선이 아직 없어 수만 센다(되돌림 판정은 같은 사건·기간의 옛 값이 생긴 뒤)
    ms = [m for m in _jl(P.misses) if since <= str(m.get('day') or '') <= date]
    M['M6'] = {'n': len(ms), 'fast': sum(1 for m in ms if m.get('kind', 'fast') == 'fast'),
               'slow': sum(1 for m in ms if m.get('kind', 'fast') != 'fast'), 'old': None, 'pass': None}
    why['M6'] = '옛 순서의 같은 사건·같은 기간 놓침 기준선이 없음 — 새 방식 놓침 수만(순증 판정 안 함)'
    # M9 — 분량·건수·비용·작업 성공
    M['M9'] = m9(P, date)
    return M, why


def brain_cost(P, day):
    """그날 뇌 로직 새 비용(달러) — 비용 장부에서 job·app·label·bucket에 brain·lead가 든 줄."""
    tot = 0.0
    for r in _jl(os.path.join(P.cost, f'{day[:7]}.jsonl')):
        if str(r.get('at') or '')[:10] != day:
            continue
        tag = ' '.join(str(r.get(k) or '') for k in ('job', 'app', 'label', 'bucket'))
        if re.search(r'brain|뇌 로직|lead_check|digest-lead', tag, re.I):
            tot += float(r.get('usd') or 0)
    return round(tot, 4)


def job_runs(P, names, days=3):
    """서버 실행기 기록(RUNNER_ROOT/state/log/<날짜>.jsonl) — 작업별 최근 상태 목록(오래된 순). 없으면 None."""
    if not P.runner_root:
        return None
    out = {n: [] for n in names}
    d0 = P.now.date()
    for i in range(days, -1, -1):
        for r in _jl(os.path.join(P.runner_root, 'state', 'log', f'{(d0 - dt.timedelta(days=i)).isoformat()}.jsonl')):
            if r.get('job') in out:
                out[r['job']].append(r.get('status'))
    return out


def m9(P, date):
    ed = edition(P, date)
    n = len(hot_of(ed)) if ed else None
    past = [d for d in edition_dates(P, date) if d < date][-20:]
    base = [hot_chars(edition(P, d)) for d in past]
    base = [b for b in base if b]
    ch = hot_chars(ed) if ed else None
    dev = round(ch / statistics.median(base) - 1, 3) if ch and len(base) >= LEN_BASE_N else None
    month = sum(brain_cost(P, (dt.date.fromisoformat(date).replace(day=1) + dt.timedelta(days=i)).isoformat())
                for i in range(dt.date.fromisoformat(date).day))
    runs = job_runs(P, BRAIN_JOBS) or {}
    st = [s for v in runs.values() for s in v if s not in ('skip', None)]
    succ = round(sum(1 for s in st if s == 'ok') / len(st), 3) if st else None
    return {'hot_n': n, 'hot_ok': None if n is None else HOT_MIN <= n <= HOT_MAX, 'len_dev': dev,
            'len_base_n': len(base), 'cost_day': brain_cost(P, date), 'cost_month': round(month, 3),
            'success': succ, 'pass': None if n is None else (HOT_MIN <= n <= HOT_MAX and month <= MONTH_CAP
                                                             and (succ is None or succ >= 0.95) and (dev is None or abs(dev) <= LEN_TOL))}


def seokonomy_metrics(P, date, brief):
    why = {m: '석코노미 그림자 판(30:70 순위 대 옛 순위)이 아직 없음 — week.py 순위 그림자는 12/12 호부터 붙일 일' for m in ('M1', 'M2', 'M3', 'M4', 'M7', 'M8')}
    M = {'M5': brief.get('M5'), 'M6': brief.get('M6')}
    M['M9'] = {'cost_month': (brief.get('M9') or {}).get('cost_month'), 'pass': None}
    why['M9'] = '석코노미 분량·건수는 토요일 호에만 — 다음 회차에서 연결'
    return M, why


def daily(P, date, write=True):
    b, bw = brief_metrics(P, date)
    s, sw = seokonomy_metrics(P, date, b)
    b['why'], s['why'] = bw, sw
    doc = imp_weights.metrics_doc(date, brief=b, seokonomy=s)
    doc.update(ver=VER, made=P.now.isoformat(timespec='minutes'), applied=imp_weights.applies('brief', date),
               fallback=imp_weights.fallback_on() if P.hub == HUB else bool((_load(P.fallback) or {}).get('on')))
    if write:
        _save(os.path.join(P.out, f'{date}.json'), doc)
    return doc


# ── 비상 조건(final.md 5절) ──
def _weekday_hours(a, b):
    """a~b 사이 평일 시간(토·일 제외)."""
    if not a or b <= a:
        return 0.0
    h, t = 0.0, a
    while t < b:
        nxt = min(b, (t + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))
        if t.astimezone(KST).weekday() < 5:
            h += (nxt - t).total_seconds() / 3600
        t = nxt
    return h


def _kw_hit(text, kws):
    return any(k and k in text for k in kws)


def _ind_kws(name):
    toks = [t for t in re.split(r'[\s÷+·,()—\-/]+', name or '') if len(t) >= 2 and t not in STOP and not re.match(r'^\d', t)]
    return toks


def c1_leak(P, date, ed):
    """1) 선정 뒤 값이 점수에 들어감·시간대 선후 뒤집힘 — ① 지면 카드 known_at이 잠금 시각보다 뒤(시간대 오류)
    ② 1~3위 카드의 시세·보도 칸(TIME_TERMS — 뒤 정보가 샐 수 있는 칸)을 그날 시점으로 다시 재 저장값과 다르면(뒤 정보 섞임).
    오탐 막기(검수 2차 1): 저장 경로와 같은 fill_known·같은 자르기(sel_ctx)로 재고, 그 카드를 잴 때(at) 장부에 없던 보도는 빼며,
    낮에 갱신되는 표(출처 성적·논리 줄·카드 이력)를 읽는 칸 때문에 I만 달라진 것은 적기만 한다."""
    if not ed:
        return None, '그날 판 없음'
    lock = _dtm(ed.get('locked_at') or ed.get('published_at'))
    ids = [c for h in hot_of(ed)[:3] for c in (h.get('cards') or [])]
    if not P.ledger:
        return None, '비공개 장부 없음 — 서버에서만'
    cards, kind = {}, {}
    for k in ('pm', 'am'):   # 같은 카드가 둘 다에 있으면 아침 묶음이 먼저(그 판이 쓴 쪽)
        x = _load(P.day(date, f'{k}.json'))
        for c in (x.get('cards') if isinstance(x, dict) else x) or []:
            if isinstance(c, dict):
                cid = c.get('event_id') or c.get('id')
                cards[cid], kind[cid] = c, k
    bad, note = [], []
    for cid in ids:
        c = cards.get(cid)
        if not c:
            continue
        ka = _dtm(c.get('known_at') or c.get('ts_pub'))
        if lock and ka and ka > lock:
            bad.append(f'시간대: 카드 알려진 시각이 판 잠금보다 뒤({ka.isoformat(timespec="minutes")} > {lock.isoformat(timespec="minutes")})')
    imp = ((_load(P.day(date, 'imp.json'), {}) or {}).get('cards')) or {}
    n = gone = chg = 0
    try:
        import importance
        base, ctxs = None, {}
        for cid in ids:
            c = cards.get(cid)
            x = imp.get(cid) or (imp.get(importance.card_key(c)) if c else None)
            if not c or not x or x.get('I') is None or x.get('backfill'):
                continue
            if x.get('sha') and x['sha'] != importance.card_sha(c):
                chg += 1   # 잰 뒤 카드 글이 바뀜 — 같은 입력이 아니라 견주지 않음
                continue
            got = x.get('at') or f'{date}T05:59:00+09:00'
            if got not in ctxs:
                base = base or importance.server_ctx(date)
                ctxs[got] = importance.sel_ctx(date, base=base, got=got)
            ctx = ctxs[got]
            again = importance.compute_one(ctx, importance.fill_known([c], date, kind[cid], ctx.cut)[0])
            same = [t for t in TIME_TERMS if x.get(t) is not None and again.get(t) is not None]
            gone += sum(1 for t in TIME_TERMS if x.get(t) is None and again.get(t) is not None)   # 잴 때 없던 자료가 뒤에 들어옴 — 새는 쪽이 아님
            n += 1
            off = [t for t in TIME_TERMS if x.get(t) is not None and (again.get(t) is None or abs(again[t] - x[t]) > TERM_TOL)]
            if not same and not off:
                note.append('견줄 시세·보도 칸 없음')
            elif off:
                bad.append('다시 잰 칸이 저장값과 다름: ' + ', '.join(f'{t} {again.get(t)} ≠ {x[t]}' for t in off) + ' (1~3위 카드 하나)')
            elif again.get('I') is not None and abs(again['I'] - x['I']) > LEAK_TOL:
                note.append(f'I {x["I"]}→{again["I"]}')
    except Exception as e:  # noqa: BLE001
        if not bad:
            return None, f'다시 계산 못 함: {str(e)[:120]}'
    extra = (f' · 글이 바뀌어 안 견줌 {chg}장' if chg else '') + (f' · 잴 때 비었던 칸 {gone}개' if gone else '') + (f' · 참고 {len(note)}장({", ".join(note[:3])})' if note else '')
    if not bad and not n:
        return None, '1~3위에 견줄 저장 I가 없음' + extra
    return (bool(bad), '; '.join(bad) if bad else f'이상 없음({n}장 다시 잼)' + extra)


def c2_pinned(P, date, ed, state):
    """2) 잊지 않는 목록 켜짐·논리 카드 '닿음'이 새로 생기면 다음 판(1거래일)에 올라와야 한다.
    가드 상태(guard_state.json)에 지난 상태를 두고 바뀐 것만 '기다림'으로 — 다음 판 날짜가 오면 지면 글에서 낱말로 찾는다."""
    pend = state.setdefault('pending', [])
    last = state.setdefault('last', {})
    cur = {}
    for k, v in ((_load(P.pinned_st) or {}).get('items') or {}).items():
        cur[f'pin:{k}'] = v.get('state')
    for ax, a in ((_load(P.status) or {}).get('axes') or {}).items():
        for ind in a.get('indicators') or []:
            cur[f'ind:{ax}.{ind.get("id")}'] = (ind.get('status'), ind.get('name'))
    first = not last
    for k, v in cur.items():
        s = v[0] if isinstance(v, tuple) else v
        prev = last.get(k)
        hot_state = (k.startswith('pin:') and s == '켜짐') or (k.startswith('ind:') and s == '닿음')
        if not first and hot_state and prev != s:
            kws = PIN_KW.get(k[4:], []) if k.startswith('pin:') else _ind_kws(v[1] if isinstance(v, tuple) else '')
            if kws is None:
                continue   # 금고 안 — 공개 지면으로 못 잼
            pend.append({'key': k, 'since': date, 'kws': kws})
        last[k] = s
    due = [p for p in pend if p['since'] < date]
    if not ed:
        return (None, f'그날 판 없음 — 기다림 {len(pend)}건') if pend else (False, '새로 켜진 것 없음')
    text = front_text(ed)
    bad, keep = [], []
    for p in pend:
        if p['since'] >= date:
            keep.append(p)
        elif _kw_hit(text, p['kws']):
            continue
        else:
            bad.append(f'{p["key"]} ({p["since"]} 켜짐) 다음 판에 없음')
    state['pending'] = keep
    if first:
        return False, '첫 실행 — 지금 상태를 기준으로 둠'
    return (bool(bad), '; '.join(bad) if bad else (f'기다림 {len(keep)}건' if keep else ('지난 것 모두 지면에 있음' if due else '새로 켜진 것 없음')))


def c3a_feeds(P):
    st = _load(P.feeds) or {}
    bad, seen = [], 0
    missing = []
    for k in CORE_FEEDS:
        v = st.get(k)
        if not isinstance(v, dict):
            missing.append(k)
            continue
        seen += 1
        # 12/11 검수 10 — 마지막 '성공' 기준(at은 실패한 회차도 찍힘). 12/12 API 실행기(두 번째 시각 GPT 3 받음): last_ok가 없으면
        # 그 회차가 성공(ok)일 때만 at을 쓰고, 성공 기록이 아예 없으면 걸림 — 실패마다 at이 새로 찍혀 장애가 숨지 않게
        ts = v.get('last_ok') or (v.get('at') if v.get('ok') is not False else None)
        if not ts:
            bad.append(f'{k} 성공 기록 없음')
            continue
        h = _weekday_hours(_dtm(ts), P.now)
        if h > FEED_HOURS:
            bad.append(f'{k} 평일 {int(h)}시간 갱신 없음')
    if seen:   # 다른 핵심 피드는 있는데 줄이 통째로 없으면 걸림(GPT 3)
        bad += [f'{k} 상태 줄 없음' for k in missing]
    if not seen:
        return None, '피드 상태 파일에 핵심 피드 없음'
    return bool(bad), '; '.join(bad) if bad else '핵심 피드 정상'


def c3b_one_event(ed):
    hot = hot_of(ed)
    if not hot:
        return None, '그날 판 없음'
    try:
        import rules
        leads = [rules.lead_of(h) for h in hot]
    except Exception:  # noqa: BLE001
        leads = [None] * len(hot)
    groups = {}
    for i, h in enumerate(hot):
        keys = {f'lead:{leads[i]}'} if leads[i] else set()
        keys |= {f'card:{c}' for c in (h.get('cards') or [])}
        for k in keys:
            groups.setdefault(k, set()).add(i)
    mx = max((len(v) for v in groups.values()), default=0)
    return 2 * mx >= len(hot), f'한 사건 최대 {mx}/{len(hot)}건'   # 절반 이상(8건 중 4건도 걸림 — Astra 검토 ④)


def c3c_primary(P, date):
    if not P.ledger:
        return None, '비공개 장부 없음'
    n = p = 0
    imp = ((_load(P.day(date, 'imp.json'), {}) or {}).get('cards')) or {}
    for k in ('am', 'pm'):
        x = _load(P.day(date, f'{k}.json'))
        for c in (x.get('cards') if isinstance(x, dict) else x) or []:
            if not isinstance(c, dict):
                continue
            n += 1
            lt = (imp.get(c.get('event_id') or c.get('id')) or {}).get('L_type') or ''
            if c.get('type') == 'report' or lt in ('어닝콜 수주·재고·가이던스', '원자료 숫자', '정책 초안'):
                p += 1
    if n < 30:
        return None, f'카드 {n}장 — 30장 미만이라 안 잼'
    r = p / n
    return r < 0.40, f'1차 원천 {round(r * 100)}% ({p}/{n})'


def c4a_cost(P, date):
    d0 = dt.date.fromisoformat(date)
    prev = [brain_cost(P, (d0 - dt.timedelta(days=i)).isoformat()) for i in range(1, 15)]
    today = brain_cost(P, date)
    base = statistics.median(prev) if prev else 0.0
    lim = max(COST_MULT * base, COST_FLOOR)
    return today > lim, f'뇌 로직 비용 {today}달러(평소 중앙 {round(base, 3)}, 문턱 {round(lim, 3)})'


def c4b_jobs(P):
    runs = job_runs(P, BRAIN_JOBS)
    if runs is None:
        return None, '실행기 기록(RUNNER_ROOT) 없음 — 서버에서만'
    bad = [n for n, v in runs.items() if len([s for s in v if s != 'skip']) >= 2 and all(s in ('fail', 'oom') for s in [s for s in v if s != 'skip'][-2:])]
    return bool(bad), ('2회 연속 실패: ' + ', '.join(bad)) if bad else '작업 정상'


def c5a_volume(P, date):
    ds = [d for d in edition_dates(P, date)][-3:]
    if len(ds) < 3:
        return None, f'판 {len(ds)}개 — 3개 미만'
    off_n, off_len, notes = 0, 0, []
    for d in ds:
        ed = edition(P, d)
        n = len(hot_of(ed))
        if not (HOT_MIN <= n <= HOT_MAX):
            off_n += 1
        past = [hot_chars(edition(P, x)) for x in edition_dates(P, d) if x < d][-20:]
        past = [x for x in past if x]
        if len(past) >= LEN_BASE_N:
            dev = hot_chars(ed) / statistics.median(past) - 1
            if abs(dev) > LEN_TOL:
                off_len += 1
        else:
            notes.append(f'{d} 분량 기준 {len(past)}판')
    trip = off_n == 3 or off_len == 3
    return trip, f'건수 이탈 {off_n}/3 · 분량 이탈 {off_len}/3' + (f' (분량 기준선 모자람: {len(notes)}일)' if notes else '')


def c5b_words(ed):
    if not ed:
        return None, '그날 판 없음'
    t = front_text(ed)
    hits = sorted(set(CONCEPT_RE.findall(t)))
    return bool(hits), ('설계 개념어: ' + ', '.join(hits)) if hits else '개념어 없음(비공개 보유 값은 서버 금고라 여기선 못 잼)'


def auto_off(P, write=True):
    """until이 지난 비상 전환을 on:false로 적는다(12/21 주간 수리 1번 — 끄는 한 번 작업 brain-fallback-off-1219가 놓친 일).
    새 비상 조건·guard armed는 건드리지 않음. → 껐으면 True"""
    fb = _load(P.fallback, {}) or {}
    if not fb.get('on') or not imp_weights.expired(fb):
        return False
    fb.update(on=False, off_at=P.now.isoformat(timespec='minutes'),
              off_why=f'자동 해제 — 전략실이 정한 until {fb.get("until")} 지남(brain_metrics.py auto_off, D-hq-2026-12-19-c 범위)')
    if write:
        _save(P.fallback, fb)
    print(f'비상 전환 자동 해제: until {fb.get("until")} 지남', file=sys.stderr)
    return True


def guard(P, date, write=True):
    auto_off(P, write)
    ed = edition(P, date)
    state = _load(P.guard_state, {}) or {}
    arm = dict(DEFAULT_ARM, **((_load(P.arm) or {}).get('armed') or {}))
    res = {}
    for k, fn in (('1', lambda: c1_leak(P, date, ed)), ('2', lambda: c2_pinned(P, date, ed, state)), ('3a', lambda: c3a_feeds(P)),
                  ('3b', lambda: c3b_one_event(ed)), ('3c', lambda: c3c_primary(P, date)), ('4a', lambda: c4a_cost(P, date)),
                  ('4b', lambda: c4b_jobs(P)), ('5a', lambda: c5a_volume(P, date)), ('5b', lambda: c5b_words(ed))):
        try:
            hit, note = fn()
        except Exception as e:  # noqa: BLE001
            hit, note = None, f'검사 오류: {str(e)[:120]}'
        res[k] = {'hit': hit, 'state': 'unknown' if hit is None else ('걸림' if hit else '정상'), 'note': note,
                  'armed': bool(arm.get(k)), 'name': COND_NAME[k]}
    live = imp_weights.applies('brief', date) or bool((_load(P.fallback) or {}).get('on'))
    trips = [k for k, v in res.items() if v['hit'] and v['armed']]
    out = {'date': date, 'made': P.now.isoformat(timespec='minutes'), 'live': live, 'conds': res, 'trips': trips, 'ver': VER}
    try:
        out['imp_cover'] = imp_cover(P, date)
        if write and out['imp_cover']:
            out['imp_cover_letter'] = cover_letter(P, date)
    except Exception as e:  # noqa: BLE001
        out['imp_cover'] = f'오류: {str(e)[:80]}'
    try:   # Astra 검토 ⑤ — 그 판에 새 순서가 정상 적용되지 않았으면(실측 I 0장·입력 불일치) hq 편지
        out['apply'] = apply_state(P, date)
        if write and out['apply'] and not out['apply'].get('ok') and out['apply'].get('applied'):
            out['apply_letter'] = apply_letter(P, date, out['apply'])
    except Exception as e:  # noqa: BLE001
        out['apply'] = f'오류: {str(e)[:80]}'
    if write:
        state['last_run'] = out['made']
        _save(P.guard_state, state)
        md = _load(os.path.join(P.out, f'{date}.json'), {}) or {'date': date}
        md['guard'] = {k: {'state': v['state'], 'armed': v['armed']} for k, v in res.items()}
        md['guard_trips'] = trips
        _save(os.path.join(P.out, f'{date}.json'), md)
    if trips and live and write:
        fb = _load(P.fallback, {}) or {}
        why = [f'{k} {res[k]["name"]}: {res[k]["note"]}' for k in trips]
        if not fb.get('on'):
            fb = {'on': True, 'since': out['made'], 'why': why, 'until': None,
                  '_설명': '뇌 로직 비상 전환(final.md 5절) — on이면 imp_weights.applies()가 거짓 → 지면은 옛 순서. 끄기는 전략실이 손으로 on:false.'}
            _save(P.fallback, fb)
            letter(P, date, why)
        else:
            fb.setdefault('more', []).append({'at': out['made'], 'why': why})
            _save(P.fallback, fb)
        out['fallback'] = 'on'
    elif trips and not live:
        out['fallback'] = '시험 운전(적용일 전) — 전환 안 함'
    return out


def imp_cover(P, date):
    """그날 판 후보 중 I가 계산된 비율(검수 11) — (비율, scored, cands) 또는 None(그림자 없음·후보 수 모름)."""
    doc = _load(P.day(date, 'imp.json'), {}) if P.ledger else {}
    ok = lambda x: isinstance(x, dict) and x.get('cands') and x.get('scored') is not None   # noqa: E731
    sh = (doc or {}).get('shadow')
    if not ok(sh):   # 12/12 API 실행기(GPT 8 받음): 장부 그림자에 후보 수가 없으면(옛 꼴) 허브 slate 그림자를 본다
        sh = (_load(os.path.join(P.hub, 'core', 'brief', 'draft', date, 'slate.json'), {}) or {}).get('shadow')
    if not ok(sh):
        return None
    return round(sh['scored'] / sh['cands'], 3), sh['scored'], sh['cands']


def apply_state(P, date):
    """그 판 slate의 적용 상태(brief_select imp_status) — 없으면 None."""
    import importance
    sh = importance.day_shadow(date, P.ledger, os.path.join(P.hub, 'core', 'brief', 'draft')) if P.ledger else \
        (_load(os.path.join(P.hub, 'core', 'brief', 'draft', date, 'slate.json'), {}) or {}).get('shadow')
    st = (sh or {}).get('imp_status')
    return st if isinstance(st, dict) else None


def _sent(P, tail):
    """같은 편지를 이미 썼나 — 처리해 done/으로 옮긴 것도 센다(12/23: 처리한 12/22 판 경보가 밤 회차에 다시 생김)."""
    return any(f.endswith(tail) for d in (P.inbox, os.path.join(P.inbox, 'done')) if os.path.isdir(d) for f in os.listdir(d))


def apply_letter(P, date, st):
    """새 순서가 정상 적용되지 않은 판 — hq 편지(즉시) 한 장, 같은 날 두 번 쓰지 않는다."""
    os.makedirs(P.inbox, exist_ok=True)
    if _sent(P, f'-brain-적용실패-{date}.md'):
        return None
    name = P.now.strftime('%Y%m%d-%H%M') + f'-brain-적용실패-{date}.md'
    body = (f'# 뇌 로직 — {date} 판 새 순서 정상 적용 아님({st.get("why")})\n- 보낸 곳: server(brain-metrics)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n'
            f'- 한 일: slate imp_status — 실측 I {st.get("measured")}/{st.get("cands")}장, 1~3위 실측 {st.get("top3_measured")}/{st.get("top3")}, 입력 지문 일치 {st.get("input_match")}. '
            '이 판은 지표(apply.fail)에서 적용 실패로 셈 — 12/20 1주 점검 기준: 5판 중 2판 이상이면 옛 순서로 되돌림.\n'
            '## 대안\n- 서버 brain-imp(05:42·05:47) 기록과 day/<날짜>/am.json·imp.json을 보고 원인(소화 늦음·skip_if 오류·계산 실패)을 고친 뒤 결정 장부에 correction 한 줄.\n')
    with open(os.path.join(P.inbox, name), 'w', encoding='utf-8') as f:
        f.write(body)
    return name


def cover_letter(P, date):
    """I 계산 비율이 IMP_COVER_MIN 미만이면 hq 편지(즉시) 한 장 — 같은 날 두 번 쓰지 않는다. 쓴 파일 이름 또는 None."""
    cv = imp_cover(P, date)
    if not cv or cv[1] >= IMP_COVER_MIN * cv[2]:   # 반올림 전 건수로 견줌(GPT 8 — 999/2000이 0.5로 올라 통과하지 않게)
        return None
    os.makedirs(P.inbox, exist_ok=True)
    if _sent(P, f'-brain-I빠짐-{date}.md'):
        return None
    name = P.now.strftime('%Y%m%d-%H%M') + f'-brain-I빠짐-{date}.md'
    body = (f'# 뇌 로직 — {date} 판 후보의 I 계산 {int(cv[0] * 100)}%({cv[1]}/{cv[2]})\n- 보낸 곳: server(brain-metrics)\n- 받는 곳: hq\n'
            '- 급함: 즉시\n- 종류: 경보\n'
            f'- 한 일: slate 그림자의 scored/후보가 {int(IMP_COVER_MIN * 100)}% 미만 — I 없는 카드는 그날 중앙값으로 섞여 순서가 사실상 옛 순서에 가깝다.\n'
            '## 대안\n- 서버 brain-imp(05:42) 기록과 imp.json을 보고, 빠진 카드는 `importance.py`로 다시 계산한 뒤 판을 다시 뽑는다(아침 창 밖이면).\n')
    with open(os.path.join(P.inbox, name), 'w', encoding='utf-8') as f:
        f.write(body)
    return name


def letter(P, date, why):
    os.makedirs(P.inbox, exist_ok=True)
    name = P.now.strftime('%Y%m%d-%H%M') + '-brain-비상.md'
    body = (f'# 뇌 로직 비상 전환 — {date} 판부터 옛 순서\n- 보낸 곳: server(brain-metrics guard)\n- 받는 곳: hq\n- 급함: 즉시\n- 종류: 경보\n'
            f'- 한 일: 비상 조건이 걸려 core/thesis/brain_fallback.json on — 다음 판부터 브리프·석코노미 순서·tscore·다시 꺼내기가 옛 방식(기록·채점은 계속).\n'
            '## 걸린 조건\n' + ''.join(f'- {w}\n' for w in why) +
            '## 대안\n- 원인을 고친 뒤 결정 장부에 correction 한 줄, brain_fallback.json의 on을 false로(전략실 손).\n'
            '- 잘못 걸린 조건이면 core/thesis/brain_guard.json armed에서 그 조건만 끄고 까닭 한 줄.\n')
    with open(os.path.join(P.inbox, name), 'w', encoding='utf-8') as f:
        f.write(body)
    return name


# ── 모의(리허설 5번) ──
def _mk_hub(root):
    """임시 허브 — 판 셋(12/9·12/10·12/11, 정상)·피드·잊지 않는 목록·논리 카드."""
    def ed(d, n=8, text='반도체 재고가 줄었다', extra=None):
        hot = [{'rank': i + 1, 'title': f'제목 {d} {i} {"가나다"[i % 3]}', 'fact': [text + f' {i}'], 'cards': [f'cl:{d}:{i}']} for i in range(n)]
        doc = {'edition': d, 'locked_at': f'{d}T08:21+09:00', 'published_at': f'{d}T08:30+09:00', 'front': {'hot': hot, 'summary': '요약'}}
        if extra:
            doc['front'].update(extra)
        return doc
    eds = os.path.join(root, 'core', 'brief', 'editions')
    os.makedirs(eds)
    for d in ('2026-12-10', '2026-12-11', '2026-12-12'):
        _save(os.path.join(eds, f'{d}.json'), ed(d))
    now = dt.datetime(2026, 12, 12, 23, 55, tzinfo=KST)
    _save(os.path.join(root, 'core', 'data', 'feeds', 'status.json'),
          {k: {'at': (now - dt.timedelta(hours=5)).isoformat(), 'ok': True} for k in CORE_FEEDS})
    _save(os.path.join(root, 'core', 'thesis', 'memory', 'pinned_status.json'), {'items': {'P-credit': {'state': '꺼짐'}}})
    _save(os.path.join(root, 'core', 'thesis', 'status.json'), {'axes': {'ai': {'indicators': [{'id': 'capex4', 'name': '빅테크 4사 분기 설비투자 합', 'status': '멀음'}]}}})
    os.makedirs(os.path.join(root, 'core', 'ops', 'ask', 'ledger'))
    return eds, now, ed


def simulate(verbose=True):
    """비상 조건 5개(세부 9칸 중 잴 수 있는 것)를 하나씩 일으켜 guard가 잡고 전환되는지. 모두 임시 폴더.
    모의 판은 12/12 날짜로 짜여 있어 시험 동안만 적용일을 12/12로 둔다(실제 파일은 12/15)."""
    keep = imp_weights._doc
    imp_weights._doc = lambda: dict(keep(), apply_from={'brief': '2026-12-12', 'seokonomy': '2026-12-12'})
    try:
        return _simulate(verbose)
    finally:
        imp_weights._doc = keep


def _simulate(verbose=True):
    report = {}
    for case in ('base', '1', '2', '3a', '3b', '3b-half', '4a', '4b', '5a', '5b'):
        root = tempfile.mkdtemp(prefix='brainsim-')
        try:
            eds, now, ed = _mk_hub(root)
            L = os.path.join(root, 'ledger')
            rr = os.path.join(root, 'runner')
            day = '2026-12-12'
            os.makedirs(os.path.join(L, 'digest', 'day', day))
            _save(os.path.join(L, 'digest', 'day', day, 'am.json'), {'cards': [{'event_id': f'cl:{day}:{i}', 'known_at': f'{day}T06:00+09:00', 'type': 'event'} for i in range(8)]})
            P = Paths(hub=root, ledger=L, runner_root=rr, now=now)
            # 첫 실행(상태 기준 잡기) — 하루 전
            P0 = Paths(hub=root, ledger=L, runner_root=rr, now=now - dt.timedelta(days=1))
            guard(P0, '2026-12-11')
            if os.path.exists(P.fallback):
                os.remove(P.fallback)
            if case == '1':
                _save(os.path.join(L, 'digest', 'day', day, 'am.json'), {'cards': [{'event_id': f'cl:{day}:0', 'known_at': f'{day}T09:30+09:00'}]})
            elif case == '2':
                _save(P.pinned_st, {'items': {'P-credit': {'state': '켜짐'}}})
                guard(Paths(hub=root, ledger=L, runner_root=rr, now=now - dt.timedelta(hours=12)), '2026-12-11')   # 전날 밤 켜짐 발견
                if os.path.exists(P.fallback):
                    os.remove(P.fallback)
            elif case == '3a':
                _save(P.feeds, {'feed-reports': {'at': (now - dt.timedelta(days=4)).isoformat()}, 'feed-sec': {'at': now.isoformat()}})
            elif case in ('3b', '3b-half'):
                e = ed(day)
                for h in e['front']['hot'][:5 if case == '3b' else 4]:   # 8건 중 5건 · 정확히 절반 4건(Astra 검토 ④ — 절반 이상이면 걸림)
                    h['cards'] = ['cl:same']
                _save(os.path.join(eds, f'{day}.json'), e)
            elif case == '4a':
                with open(os.path.join(P.cost, '2026-12.jsonl'), 'w', encoding='utf-8') as f:
                    f.write(json.dumps({'at': f'{day}T10:00+09:00', 'job': 'brain-lead-check', 'usd': 2.5}) + '\n')
            elif case == '4b':
                os.makedirs(os.path.join(rr, 'state', 'log'))
                with open(os.path.join(rr, 'state', 'log', f'{day}.jsonl'), 'w', encoding='utf-8') as f:
                    for _ in range(2):
                        f.write(json.dumps({'job': 'brain-preempt', 'status': 'fail'}) + '\n')
            elif case == '5a':
                for d in ('2026-12-10', '2026-12-11', '2026-12-12'):
                    _save(os.path.join(eds, f'{d}.json'), ed(d, n=5))
            elif case == '5b':
                _save(os.path.join(eds, f'{day}.json'), ed(day, text='조용한 선행 글이 선점 구제로 올라왔다'))
            g = guard(P, day)
            fb = _load(P.fallback) or {}
            caught = [k for k in g['trips']]
            letters = [f for f in os.listdir(P.inbox)] if os.path.isdir(P.inbox) else []
            key = '3b' if case == '3b-half' else case
            ok = (not caught and not fb.get('on')) if case == 'base' else (key in caught and fb.get('on') is True and any('brain-비상' in x for x in letters))
            report[case] = {'ok': ok, 'trips': caught, 'fallback': bool(fb.get('on')), 'note': g['conds'].get(key, {}).get('note') if case != 'base' else ''}
            # 전환이 실제로 옛 순서로 가는지(imp_weights가 이 파일을 보게 바꿔 끼움)
            if case != 'base' and fb.get('on'):
                old = imp_weights.FALLBACK
                imp_weights.FALLBACK = P.fallback
                try:
                    report[case]['old_order'] = (not imp_weights.applies('brief', day)) and imp_weights.blend('brief', 120, 80, date=day) == 120
                finally:
                    imp_weights.FALLBACK = old
                report[case]['ok'] = report[case]['ok'] and report[case]['old_order']
        finally:
            shutil.rmtree(root, ignore_errors=True)
    allok = all(v['ok'] for v in report.values())
    if verbose:
        for k, v in report.items():
            print(f'{"통과" if v["ok"] else "실패"} {k:>4} {COND_NAME.get(k, "평소(아무것도 안 걸려야)")} — 걸림 {v["trips"]} 전환 {v["fallback"]} {v.get("note") or ""}')
    return allok, report


def selftest():
    assert FREEZE_FROM == imp_weights._doc()['apply_from']['brief'] == imp_weights._doc()['apply_from']['seokonomy'] == '2026-12-15', '동결 시작이 rules_by_date·imp_weights에서 다름'
    import brain_rounds as _BR
    assert _BR.FREEZE_START == FREEZE_FROM and _BR.FREEZE_END == (edrules.row('brain_freeze', FREEZE_FROM) or {}).get('until'), '회차 시작·끝이 날짜 원본과 다름'
    _c1_selftest()
    ok, rep = simulate(verbose=False)
    assert ok, json.dumps(rep, ensure_ascii=False, indent=1)
    # 적용일 전(시험 운전): 걸려도 전환·편지 없음
    root = tempfile.mkdtemp(prefix='brainst-')
    try:
        eds, now, ed = _mk_hub(root)
        _save(os.path.join(eds, '2026-12-09.json'), ed('2026-12-09', text='조용한 선행'))   # 적용일 전
        P = Paths(hub=root, ledger=None, runner_root='', now=now - dt.timedelta(days=2))   # '' = 실행기 기록 없음(서버 환경 RUNNER_ROOT를 읽지 않게 — 12/12 API 실행기)
        g = guard(P, '2026-12-09')
        assert '5b' in g['trips'] and not os.path.exists(P.fallback) and not os.path.isdir(P.inbox), g
        assert g['conds']['1']['state'] == 'unknown' and g['conds']['4b']['state'] == 'unknown', {k: g['conds'][k] for k in ('1', '4b')}
        # 하루 지표 — 장부 없으면 M1 등은 null+까닭, M5는 m5.json, M9 건수
        _save(os.path.join(root, 'core', 'thesis', 'memory', 'm5.json'), {'adopted_p_shadow_0.09': {'mean': 0.09}, 'old_gate_NW_1sigma': {'pass': 0.625}, 'at': '2026-12-09', 'seed': 12})
        doc = daily(Paths(hub=root, now=now), '2026-12-12')
        b = doc['brief']
        assert b['M1'] is None and 'M1' in b['why'] and b['M5']['pass'] is True and b['M9']['hot_n'] == 8 and b['M9']['hot_ok'], b
        assert set(doc) >= {'brief', 'seokonomy', 'date'} and doc['seokonomy']['M5'] == b['M5']
        # 장부가 있으면 그림자 셋으로 M1(모의 판 12/12 — 시험 동안만 지표 시작일을 12/12로)
        keep_ff = globals()['FREEZE_FROM']
        globals()['FREEZE_FROM'] = '2026-12-12'
        
        L = os.path.join(root, 'ledger')
        _save(os.path.join(L, 'digest', 'day', '2026-12-12', 'imp.json'), {'cards': {'a': {'P_price': 0}, 'b': {'P_price': 0.8}, 'c': {'P_price': 0.9},
                                                                                     'x': {'P_price': 0}, 'y': {'P_price': 0}, 'z': {'P_price': 0.5}},
                                                                           'shadow': {'used': ['q', 'x', 'y', 'z'], 'asks': ['q'], 'old': ['x', 'y', 'z'], 'spread': ['x', 'y', 'a'], 'random': ['b', 'c', 'z'],
                                                                                      'scored': 1, 'cands': 4}})
        # 검수 5: 'new'는 slate used(지정 꼭지 q 포함)가 아니라 지면 순서(꼭지마다 첫 카드) — 지정 꼭지는 뺀다
        _save(os.path.join(eds, '2026-12-12.json'), {'edition': '2026-12-12', 'front': {'hot': [{'rank': 1, 'cards': ['q']}, {'rank': 2, 'cards': ['a', 'x']},
                                                                                               {'rank': 3, 'cards': ['b']}, {'rank': 4, 'cards': ['c']}]}})
        doc = daily(Paths(hub=root, ledger=L, now=now), '2026-12-12')
        m1 = doc['brief']['M1']
        assert m1['new'] == 0.333 and m1['old'] == 0.667 and m1['pass'] is True, m1
        # 검수 11: 후보 중 I 계산 25%(1/4) → hq 편지 한 장(두 번째는 안 씀)
        P2 = Paths(hub=root, ledger=L, now=now)
        assert imp_cover(P2, '2026-12-12') == (0.25, 1, 4) and cover_letter(P2, '2026-12-12') and cover_letter(P2, '2026-12-12') is None
        os.makedirs(os.path.join(P2.inbox, 'done'), exist_ok=True)   # 처리해 done/으로 옮겨도 다시 쓰지 않는다
        for f in os.listdir(P2.inbox):
            if f.endswith('-brain-I빠짐-2026-12-12.md'):
                os.rename(os.path.join(P2.inbox, f), os.path.join(P2.inbox, 'done', f))
        assert cover_letter(P2, '2026-12-12') is None
        assert 'brain-imp' in BRAIN_JOBS
        # 검수 10: 핵심 피드는 at(실패도 찍힘)이 아니라 last_ok로
        _save(P2.feeds, {k: {'at': now.isoformat(), 'last_ok': (now - dt.timedelta(days=5)).isoformat()} for k in CORE_FEEDS})
        assert c3a_feeds(P2)[0] is True
        # 검수 16: 일반어 '활성도'·'사전등록'은 개념어 아님
        assert not CONCEPT_RE.search('시장 활성도가 높고 사전등록 신청이 몰렸다') and CONCEPT_RE.search('조용한 선행')
        assert 'a' not in json.dumps(doc['brief']['M1']).replace('"', ' ').split(), '공개 지표에 카드 id 금지'
        # Astra 검토 ①: 옛 순서에만 든 카드도 갈래 채점으로 M3·M4에 들어가고, 같은 목록이면 성적이 같다
        arm_rec = lambda ed_, y, v: {'ed': ed_, 'y': {'y5': y, 'Y4': None, 'Y8': None}, 'verdicts': {'y5': v}, 'lead': 6}
        with open(os.path.join(L, 'digest', 'preempt.jsonl'), 'w', encoding='utf-8') as f:
            for cid in ('x', 'y', 'z', 'a', 'b', 'c'):
                arms = {'old': arm_rec('2026-12-12', 1, '선점 적중')} if cid in 'xyz' else {'pub': arm_rec('2026-12-12', 1 if cid == 'a' else 0, '선점 적중' if cid == 'a' else '보통')}
                f.write(json.dumps({'card': cid, 'ed': '2026-12-12', 'shadow_only': cid in 'xyz', 'selected': cid not in 'xyz', 'arms': arms}) + '\n')
        b3 = daily(Paths(hub=root, ledger=L, now=now), '2026-12-12')['brief']
        assert b3['M3']['old'] == 1.0 and b3['M3']['new'] == 0.333 and b3['M4']['n_old'] == 3 and 'no_arm' not in b3, b3['M3']
        assert b3['apply']['days'] == 1 and b3['apply']['unknown'] == 1, b3['apply']   # 옛 그림자엔 적용 상태가 없음 → 미상으로 셈
        # 첫 주 점검: 그림자·slate 원본이 없는 판은 입증 불가 → 2판이면 되돌림, 적용 상태 정상 5판이면 계속
        wk = week(Paths(hub=root, ledger=L, now=now), '2026-12-10', '2026-12-12', write=False)
        assert wk['editions'] == 3 and wk['apply_fail_or_unproven'] >= 2 and wk['verdict'] == '되돌림', {k: wk[k] for k in ('editions', 'apply_fail_or_unproven', 'verdict')}
        globals()['FREEZE_FROM'] = keep_ff
    finally:
        shutil.rmtree(root, ignore_errors=True)
    assert default_date(dt.datetime(2026, 12, 10, 23, 55, tzinfo=KST)) == '2026-12-10'
    assert default_date(dt.datetime(2026, 12, 11, 0, 40, tzinfo=KST)) == '2026-12-10'   # 자정 넘겨 돌아도 그 판(검수 4)
    assert _weekday_hours(dt.datetime(2026, 12, 11, 20, tzinfo=KST), dt.datetime(2026, 12, 14, 20, tzinfo=KST)) == 24.0   # 금 20시~월 20시 = 평일 24시간
    print('brain_metrics selftest 통과 — 비상 모의 10칸(평소·절반 포함) 전부 잡고 옛 순서로 전환 · 갈래 대칭 채점 M3·M4')


def _c1_selftest():
    """c1 — 저장 경로(compute_sel)와 감시가 같은 값을 내는지(known_at 없는 카드·아침 뒤 들어온 밤 기사), 진짜 새는 값은 잡는지."""
    import importance as M
    root = tempfile.mkdtemp(prefix='brainc1-')
    day, old = '2026-12-11', M.server_ctx
    try:
        eds, now, ed = _mk_hub(root)
        L = os.path.join(root, 'ledger')
        cs = [{'event_id': f'cl:{day}:{i}', 'type': 'event', 'claim': f'서버 수주가 다시 늘었다 {i}', 'syms': ['QQ'], 'stance': 'bull'} for i in range(3)]   # known_at·made_at 없음
        _save(os.path.join(L, 'digest', 'day', day, 'am.json'), {'cards': cs})
        ev = [{'known_at': f'2026-12-0{d}T12:00+09:00', 'got_at': f'2026-12-0{d}T20:10+09:00'} for d in range(1, 10)]
        M.server_ctx = lambda d: M.Ctx(d, closes=lambda s: [], news=lambda s, a, b: ev, eps=lambda s: [], history=lambda d, n: [], hot_thr=set())
        M.merge_day(day, L, {k: dict(v, at=f'{day}T05:42:30+09:00') for k, v in M.compute_sel(day, cs, []).items()}, cut=M.cut_mark(day))
        ev += [{'known_at': f'{day}T0{h}:00+09:00', 'got_at': f'{day}T08:10+09:00'} for h in range(1, 6)] * 3   # 밤에 나온 기사가 08:10에 들어옴
        _save(os.path.join(L, 'digest', 'day', day, 'pm.json'), {'cards': [dict(cs[0])]})
        P = Paths(hub=root, ledger=L, now=now)
        e = edition(P, day)
        hit, why = c1_leak(P, day, e)
        assert hit is False and '3장' in why, (hit, why)
        doc = _load(M.day_path(day, L))
        doc['cards'][f'cl:{day}:1']['P_crowd'] = round((doc['cards'][f'cl:{day}:1'].get('P_crowd') or 0) - 0.4, 3)   # 뒤 보도까지 센 값이 저장됐다면
        _save(M.day_path(day, L), doc)
        hit, why = c1_leak(P, day, e)
        assert hit is True and 'P_crowd' in why, (hit, why)
    finally:
        M.server_ctx = old
        shutil.rmtree(root, ignore_errors=True)


def c1check(ledger, dates, out):
    """감시 ①이 정상 점수를 새는 것으로 잘못 잡지 않는지 실제 자료로 미리 보기(서버 한 번, 지면·장부 안 건드림, 숫자만).
    날마다: 아침 05:42에 장부에 있던 자료로 잰 I(저장 경로 그대로)를 임시 장부에 두고 c1_leak을 돌린다 → 걸리면 오탐. 옛 방식(전체 I를 지금 자료로)의 어긋남 수도 적는다."""
    import importance as M
    res = {}
    for day in dates:
        tmp = tempfile.mkdtemp(prefix='c1chk-')
        try:
            src = Paths(ledger=ledger)
            for k in ('am', 'pm'):
                if os.path.exists(src.day(day, f'{k}.json')):
                    _save(os.path.join(tmp, 'digest', 'day', day, f'{k}.json'), _load(src.day(day, f'{k}.json')))
            am = _load(os.path.join(tmp, 'digest', 'day', day, 'am.json'), {}) or {}
            am = am.get('cards') if isinstance(am, dict) else am
            at = f'{day}T05:42:30+09:00'
            base = M.server_ctx(day)
            ctx = M.sel_ctx(day, base=base, got=at)
            imp = M.compute(ctx, M.fill_known(am or [], day, 'am', ctx.cut))
            M.merge_day(day, tmp, {k: dict(v, at=at) for k, v in imp.items()}, cut=M.cut_mark(day))
            P = Paths(ledger=tmp)
            ed = edition(P, day)
            hit, note = c1_leak(P, day, ed)
            ids = [c for h in hot_of(ed)[:3] for c in (h.get('cards') or [])] if ed else []
            late = M.compute(M.sel_ctx(day, base=base), [c for c in am or [] if (c.get('event_id') or c.get('id')) in ids])
            old = sum(1 for k, v in late.items() if v.get('I') is not None and (imp.get(k) or {}).get('I') is not None and abs(v['I'] - imp[k]['I']) > LEAK_TOL)
            res[day] = {'hit': hit, 'note': note, 'cards': len(imp), 'top3_cards': len(late), 'old_way_off': old,
                        'P_crowd_n': sum(1 for v in imp.values() if v.get('P_crowd') is not None)}
        except Exception as e:  # noqa: BLE001
            res[day] = {'err': str(e)[:200]}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    _save(out, {'made': dt.datetime.now(KST).isoformat(timespec='minutes'), '_설명': '비상 감시 ① 오탐 미리 보기 — hit false가 정상, old_way_off는 고치기 전 방식이면 어긋났을 1~3위 카드 수', 'days': res})
    print(json.dumps(res, ensure_ascii=False))
    return res


# ── 첫 주 점검(12/20 일, 사전등록 core/factors/scout/20261215-동결-사전등록.md 7절) ──
def week(P, since, until, write=True):
    """동결 첫 주(5판) 점검 — 숫자만. 무게·문턱은 이 결과로 바꾸지 않는다(고칠 거리는 1/13 회차 후보).
    판정(사전등록): 되돌림 = 걸린 비상 조건 1건↑ 또는 적용 실패·입증 불가 판 2개↑ / 버그만 고치고 계속 = 그런 판 1개 또는 동결 판 검사 위반 1건↑(비상 없음)
    / 계속 = 5판 모두 정상 적용·비교 근거 있음·위반 0. M2·M3·M4·M7은 첫 주에 라벨이 익지 않아 판정하지 않는다(y5가 익은 판이 있으면 오히려 의심)."""
    import importance
    import brief_select as BS
    draft = os.path.join(P.hub, 'core', 'brief', 'draft')
    rows, recs = [], {}
    for r in _jl(P.preempt()) if P.ledger else []:
        recs[r.get('card')] = r
    for d in [x for x in edition_dates(P, until) if x >= since]:
        md = _load(os.path.join(P.out, f'{d}.json'), {}) or {}
        st = apply_state(P, d)
        ed = edition(P, d)
        sl = _load(os.path.join(draft, d, 'slate.json'), None)
        fz = BS.freeze_check(hot_of(ed), d, slate_doc=sl if isinstance(sl, dict) else {})
        arms = importance.arm_lists(d, P.ledger, editions=P.editions, hub_draft=draft)
        o3, n3, b3, r3 = (arms.get(k) or [] for k in ('old', 'pub', 'blend', 'new'))
        items = [x for x in (sl or {}).get('items') or [] if isinstance(x, dict) and x.get('card')] if isinstance(sl, dict) else []
        imp_v = [min(130.0, (x.get('score') or 0) + (x.get('impact') or 0)) / 1.3 for x in items]
        i_v = [x['I'] for x in items if isinstance(x.get('I'), (int, float))]
        proof = bool(isinstance(sl, dict) and o3 and n3 and st is not None)   # 어떤 점수·입력으로 골랐나·옛/새 비교 목록·지면 대조가 모두 됨
        rows.append({'date': d, 'apply_ok': (st or {}).get('ok'), 'apply_why': (st or {}).get('why'),
                     'measured': (st or {}).get('measured'), 'cands': (st or {}).get('cands'), 'top3_measured': (st or {}).get('top3_measured'),
                     'proof': proof, 'freeze_violations': len(fz), 'freeze_kinds': sorted({m.split(' — ')[0] for m in fz}),
                     'trips': md.get('guard_trips') or [],
                     'top3_swap_old_new': len(set(n3) - set(o3)) if o3 and n3 else None,      # 옛 순서와 공개 지면 1~3위 교체 수
                     'top3_swap_blend_rescue': len(set(r3) - set(b3)) if b3 and r3 else None,  # 구제 규칙이 바꾼 수(위험 ③)
                     'sd_impact': round(statistics.pstdev(imp_v), 2) if len(imp_v) > 1 else None,   # 파급력 환산 표준편차(위험 ②)
                     'sd_I': round(statistics.pstdev(i_v), 2) if len(i_v) > 1 else None,
                     'hot_n': len(hot_of(ed)) if ed else None})
    for r in rows:   # 비상 전환으로 옛 순서였던 판은 '적용 실패'가 아니라 '비상 판'(이미 되돌린 판)
        r['fallback_day'] = r['apply_ok'] is False and (r['apply_why'] or '').startswith('적용일 아님')
    bad = [r for r in rows if (r['apply_ok'] is False and not r['fallback_day']) or not r['proof']]
    trips = {t for r in rows for t in r['trips']}
    fb = _load(P.fallback, {}) or {}   # 하루 지표 파일은 다음 계산 때 덮여 걸림이 지워질 수 있어 전환 기록도 읽는다
    if since <= str(fb.get('since') or '')[:10] <= until:
        trips |= {str(w).split()[0] for w in fb.get('why') or [] if str(w).strip()}
    trips = sorted(trips)
    viol = sum(r['freeze_violations'] for r in rows)
    wk = [x for x in recs.values() if since <= str(x.get('ed') or '')[:10] <= until and not x.get('shadow_only')]
    counter = sum(1 for x in wk if x.get('selected') and x.get('quiet') and (x.get('t_crowd_before') or (isinstance(x.get('z_eve'), (int, float)) and abs(x['z_eve']) >= 2)))
    y5_ripe = sum(1 for x in wk if (x.get('label') or {}).get('y5') is not None)
    if trips or len(bad) >= 2:
        verdict_ = '되돌림'
    elif bad or viol:
        verdict_ = '버그만 고치고 계속'
    else:
        verdict_ = '계속'
    last = _load(os.path.join(P.out, f'{until}.json'), {}) or {}
    out = {'since': since, 'until': until, 'made': P.now.isoformat(timespec='minutes'), 'editions': len(rows), 'verdict': verdict_,
           'apply_fail_or_unproven': len(bad), 'fallback_days': sum(1 for r in rows if r['fallback_day']),
           'fallback': {k: fb.get(k) for k in ('since', 'until', 'why', 'off_why')} if since <= str(fb.get('since') or '')[:10] <= until else None, 'trips': trips, 'freeze_violations': viol, 'counterexamples_quiet_known': counter,
           'y5_ripe_rows': y5_ripe, 'y5_suspect': y5_ripe > 0,
           'M1_provisional': (last.get('brief') or {}).get('M1'), 'M9': (last.get('brief') or {}).get('M9'), 'days': rows,
           '_설명': '뇌 로직 동결 첫 주 점검(숫자만 — 카드·종목 없음). 판정 규칙은 사전등록 7절. 첫 주엔 y5가 익은 판이 0이 정상(12/15 판 y5는 12/22 밤). M1은 15자리 안팎이라 참고만, 무게·문턱은 바꾸지 않는다.'}
    if write:
        _save(os.path.join(P.out, f'week-{until}.json'), out)
    return out


def week_letter(P, w, inboxes):
    """첫 주 점검 요약 편지(hq·듀엣) — 숫자만."""
    body = (f'# 뇌 로직 동결 첫 주 점검 — {w["since"]}~{w["until"]} {w["editions"]}판: {w["verdict"]}\n'
            '- 보낸 곳: server(brain-week1)\n- 받는 곳: hq·duet\n- 급함: 다음 정기\n- 종류: 결과\n'
            f'- 적용 실패·입증 불가 판 {w["apply_fail_or_unproven"]} · 비상 판(옛 순서) {w.get("fallback_days", 0)} · 걸린 비상 조건 {w["trips"] or "없음"} · 동결 판 검사 위반 {w["freeze_violations"]}건\n'
            f'- 반례(1~3위 조용한 선행인데 선정 전 이미 확산·반응) {w["counterexamples_quiet_known"]}건 · y5 익은 줄 {w["y5_ripe_rows"]}(0이 정상)\n'
            f'- 자세히: core/thesis/brain_metrics/week-{w["until"]}.json · 판정 규칙: core/factors/scout/20261215-동결-사전등록.md 7절\n'
            '## 다음\n- 계속이면 그대로 1/15까지. 되돌림이면 brain_fallback.json on(옛 순서)·원인 정리. 버그만이면 원인 고치고 같은 입력·경계 시험 재통과 뒤 계속.\n')
    names = []
    for ib in inboxes:
        os.makedirs(ib, exist_ok=True)
        n = P.now.strftime('%Y%m%d-%H%M') + '-brain-첫주점검.md'
        with open(os.path.join(ib, n), 'w', encoding='utf-8') as f:
            f.write(body)
        names.append(n)
    return names


def default_date(now=None):
    """--date가 없을 때 볼 판 날짜 — 낮 12시 전이면 전날. jobs 23:55 잡이 늦게 돌아 자정을 넘기면 다음 날을 봐서
    그 판이 비상 감시를 한 번도 안 거치던 것(12/10 검수 4)."""
    n = now or dt.datetime.now(KST)
    return (n.date() - dt.timedelta(days=1) if n.hour < 12 else n.date()).isoformat()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    for n in ('daily', 'guard'):
        p = sub.add_parser(n)
        p.add_argument('--date')
        p.add_argument('--ledger', default=os.environ.get('LEDGER_DIR'))
    q = sub.add_parser('c1check')
    q.add_argument('--ledger', default=os.environ.get('LEDGER_DIR'))
    q.add_argument('--dates', required=True)
    q.add_argument('--out', default=os.path.join(HUB, 'core', 'brief', 'rehearsal', 'brain', 'c1check.json'))
    w = sub.add_parser('week')
    w.add_argument('--since', default=None)
    w.add_argument('--until', required=True)
    w.add_argument('--ledger', default=os.environ.get('LEDGER_DIR'))
    w.add_argument('--letter', action='store_true')
    sub.add_parser('simulate')
    sub.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'week':
        P = Paths(ledger=a.ledger)
        wk = week(P, a.since or FREEZE_FROM, a.until)
        if a.letter:
            week_letter(P, wk, [P.inbox, os.path.join(P.hub, 'core', 'signal', 'duet', 'inbox')])
        print(json.dumps({k: wk[k] for k in ('editions', 'verdict', 'apply_fail_or_unproven', 'trips', 'freeze_violations', 'y5_ripe_rows')}, ensure_ascii=False))
        return
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'c1check':
        r = c1check(a.ledger, a.dates.split(','), a.out)
        sys.exit(1 if any(v.get('hit') or v.get('err') for v in r.values()) else 0)
    if a.cmd == 'simulate':
        ok, _ = simulate()
        sys.exit(0 if ok else 1)
    date = a.date or default_date()
    P = Paths(ledger=a.ledger)
    if a.cmd == 'daily':
        doc = daily(P, date)
        print(json.dumps({'date': date, 'M1': doc['brief'].get('M1'), 'M5': doc['brief'].get('M5'), 'M9': doc['brief'].get('M9')}, ensure_ascii=False))
    else:
        g = guard(P, date)
        print(json.dumps({'date': date, 'live': g['live'], 'trips': g['trips'], 'fallback': g.get('fallback'),
                          'states': {k: v['state'] for k, v in g['conds'].items()}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
