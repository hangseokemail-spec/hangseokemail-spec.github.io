#!/usr/bin/env python3
"""논리 카드 세 장 — 현재 값 계산과 깨짐 조건 판정 (새 판 4번, 2026-12-02).

석스님 포트의 세 축(빅테크 AI·반도체·사이버보안)마다 "산 논리"를 숫자 몇 개로 지켜본다.
파는 이유는 점수가 아니라 이 카드의 깨짐 조건이다(최종안 5절). 가격은 깨짐 조건이 아니다.

입력: 공동 데이터 풀(ledger)의 sec:<종목>.* · twse:* · dram:* · customs:*
      축 소속은 core/thesis/axes.json(감시 종목 축당 15~20).
출력: 카드 JSON(지표마다 현재 값·직전 값·깨짐 조건·상태 '멀음|근처|닿음|자료 없음').
      원본 카드(조건 숫자 확정본)는 비공개 seoks-ledger thesis/<축>.json, 공개 쪽은 축 상태만(5번 '오늘 지도').

    python3 core/thesis/cards.py [--out 폴더]   # 기본 출력: 표준 출력
"""
import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
sys.path.insert(0, HERE)
import ledger  # noqa: E402

AXES = json.load(open(os.path.join(HERE, 'axes.json'), encoding='utf-8'))


def S(sid):
    return ledger.get_series(sid).get(sid) or []


def qmap(sym, name):
    return {r['date']: r['value'] for r in S(f'sec:{sym}.{name}') if isinstance(r['value'], float)}


def near(d, keys, days=20):
    """d 날짜와 가장 가까운 키(±days)."""
    t = dt.date.fromisoformat(d)
    best = min(keys, key=lambda k: abs((dt.date.fromisoformat(k) - t).days), default=None)
    return best if best and abs((dt.date.fromisoformat(best) - t).days) <= days else None


def yoy(m, d):
    prev = near((dt.date.fromisoformat(d) - dt.timedelta(days=365)).isoformat(), m.keys())
    return (m[d] / m[prev] - 1) * 100 if prev and m[prev] else None


def yoys(m, n):
    """마지막 n번의 전년비(오래된 것부터). 하나라도 못 구하면 빈 목록 — 모르는 것을 이어진 것으로 치지 않는다."""
    ks = sorted(m)[-n:]
    gs = [yoy(m, k) for k in ks]
    return gs if len(gs) == n and None not in gs else []


def run_below(xs, n, line=0):
    """마지막 n번이 모두 line 아래인가"""
    return len(xs) >= n and all(x is not None and x < line for x in xs[-n:])


def last_n(m, n):
    return sorted(m)[-n:]


def status(v, cond, near_gap):
    """cond(v) → 닿음, cond(v ± gap) → 근처."""
    if v is None:
        return '자료 없음'
    if cond(v):
        return '닿음'
    return '근처' if near_gap(v) else '멀음'


# ── ai ──
def card_ai():
    big = AXES['ai']['capex4']
    caps = {s: qmap(s, 'capex') for s in big}
    ocf = {s: qmap(s, 'opcf') for s in big}
    rev = {s: qmap(s, 'revenue') for s in AXES['ai']['cloud3']}
    common = sorted(set.intersection(*[set(m) for m in caps.values()])) if all(caps.values()) else []
    tot = {d: sum(caps[s][d] for s in big) for d in common}
    q = sorted(tot)[-6:]
    ind = []
    if q:
        last = q[-1]
        prev_y = near((dt.date.fromisoformat(last) - dt.timedelta(days=365)).isoformat(), tot.keys())
        y = (tot[last] / tot[prev_y] - 1) * 100 if prev_y else None
        drops = 0
        for a, b in zip(q[-3:], q[-2:]):
            drops = drops + 1 if tot[b] < tot[a] else 0
        ind.append({'id': 'capex4', 'name': '빅테크 4사 분기 설비투자 합', 'value': round(tot[last] / 1e9, 1), 'unit': '10억 달러',
                    'asof': last, 'yoy_pct': round(y, 1) if y is not None else None,
                    'history': [[d, round(tot[d] / 1e9, 1)] for d in q],
                    'break': '합계가 전 분기보다 줄어든 분기가 2번 연속', 'status': '닿음' if drops >= 2 else '근처' if drops == 1 else '멀음'})
        def ratio_at(d):
            rs = [caps[s][d] / ocf[s][near(d, ocf[s].keys())] * 100 for s in big
                  if ocf[s] and near(d, ocf[s].keys()) and ocf[s][near(d, ocf[s].keys())] > 0]
            return statistics.mean(rs) if rs else None
        r, r_prev = ratio_at(last), ratio_at(q[-2]) if len(q) > 1 else None
        # 12/2 석스님 결정 B: 많이 쓰는 것만으로는 깨지지 않는다 — 많이 쓰는데(100% 초과가 이어짐) 매출 성장이 꺾일 때 깨짐
        decel = []
        for sym, m in rev.items():
            ks = sorted(m)[-3:]
            gs = [yoy(m, k) for k in ks]
            if len(gs) == 3 and None not in gs and gs[2] < gs[1] < gs[0]:
                decel.append(sym)
        hot = r is not None and r > 100 and (r_prev or 0) > 100
        st = '닿음' if hot and len(decel) >= 2 else ('근처' if (r or 0) > 100 or len(decel) >= 2 else '멀음')
        ind.append({'id': 'capex_ocf', 'name': '설비투자 ÷ 영업현금흐름(4사 평균) + 클라우드 둔화', 'value': round(r, 1) if r else None, 'unit': '%', 'asof': last,
                    'prev': round(r_prev, 1) if r_prev else None,
                    'per_company': {s: round(caps[s][last] / ocf[s][near(last, ocf[s].keys())] * 100) for s in big if ocf[s] and near(last, ocf[s].keys())},
                    'decelerating_2q': decel,
                    'break': '100% 초과가 2분기 연속이면서, 클라우드 3사 중 2사의 매출 성장이 2분기 연속 둔화 (12/2 석스님 결정 B)',
                    'status': st, 'note': '100% 초과만이면 근처(경계) — Brief가 매일 경계로 짚는다'})
    g = {s: yoy(m, max(m)) for s, m in rev.items() if m}
    vals = [v for v in g.values() if v is not None]
    fell = [s for s, m in rev.items() if (z := yoys(m, 3)) and z[1] < z[0] - 5 and z[2] < z[1] - 5]      # 분기마다 5%p 넘게 둔화가 두 번 이어진 회사
    ind.append({'id': 'cloud_rev', 'name': '클라우드 3사 매출 성장률(회사 전체 매출 — 클라우드 부문은 실적 한 줄에서)', 'value': {s: round(v, 1) for s, v in g.items() if v is not None},
                'unit': '% 전년비', 'break': '3사 중 2사가 2분기 연속 5%p 넘게 둔화', 'status': '자료 없음' if not vals else '닿음' if len(fell) >= 2 else '멀음', 'fell_2q': fell,
                'note': '부문(Azure·Google Cloud·AWS) 성장률은 SEC 숫자에 없어 실적 직후 \'논리 변화 한 줄\'이 채운다 — 그 전까지 회사 전체 매출로 대신'})
    ind.append({'id': 'guide', 'name': '다음 해 설비투자 가이던스 방향', 'value': None, 'break': '4사 중 2사 이상 하향', 'status': '자료 없음',
                'note': '실적 직후 논리 변화 한 줄(Alpha Vantage 녹취 시험 뒤)이 채운다'})
    try:  # 12/9 빠른 트랙 편입: 시장 감마 노출 그림자 줄(core/thesis/scout_fast.py)
        import scout_fast
        ind.append(scout_fast.indicator('gex'))
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'gex', 'name': '시장 감마 노출(GEX) — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    try:  # 12/11 빠른 트랙 편입: 미국 AI 구인 공고 비중 그림자 줄(core/thesis/scout_fast.py)
        import scout_fast
        ind.append(scout_fast.indicator('aijob'))
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'aijob', 'name': '미국 AI 구인 공고 비중(Indeed) — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    try:  # 12/11 빠른 트랙 편입(서버 회차): Ramp AI 지수 그림자 줄(core/thesis/scout_fast.py)
        import scout_fast
        ind.append(scout_fast.indicator('rampai'))
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'rampai', 'name': 'Ramp AI 지수 — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    for w, nm in (('hsimp', '미국 AI 서버·처리장치 수입액'), ('c30dc', '미국 민간 데이터센터 건설 지출'),
                  ('domn', 'PJM Dominion 심야 부하'), ('erco', 'ERCOT 일 수요')):   # 12/15 빠른 트랙 편입(서버 회차) 그림자 줄(core/thesis/scout_fast.py)
        try:
            import scout_fast
            ind.append(scout_fast.indicator(w))
        except Exception as e:  # noqa: BLE001
            ind.append({'id': w, 'name': nm + ' — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    for w, nm in (('vix1d', 'VIX1D ÷ VIX'), ('hoodm', 'Robinhood 개인 신용잔액'), ('ergis', 'ERCOT 가스발전 연결계약')):   # 12/18 빠른 트랙 편입(서버 회차) 그림자 줄(core/thesis/scout_fast2.py)
        try:
            import scout_fast2
            ind.append(scout_fast2.indicator(w))
        except Exception as e:  # noqa: BLE001
            ind.append({'id': w, 'name': nm + ' — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    return {'axis': 'ai', 'thesis': AXES['ai']['thesis'], 'indicators': ind}


# ── semi ──
def card_semi():
    ind = []
    tw = S('twse:rev_watch_yoy')
    v = tw[-1]['value'] if tw else None
    roles = AXES['semi'].get('tw_roles', {})
    up, byrole, tot = 0, {}, 0
    for role, codes in roles.items():
        cur = ly = 0
        for c in codes:
            a, b = S(f'twse:rev_{c}'), S(f'twse:ly_{c}')
            if a and b and a[-1]['date'] == b[-1]['date']:
                tot += 1
                up += a[-1]['value'] > b[-1]['value']
                cur, ly = cur + a[-1]['value'], ly + b[-1]['value']
        if ly:
            byrole[role] = round((cur / ly - 1) * 100, 1)
    ind.append({'id': 'tw_rev', 'name': '대만 AI 서버 부품·공정 대표 19사 월매출 합 전년비', 'value': v, 'unit': '%', 'asof': tw[-1]['date'] if tw else None,
                'breadth': f'{up}/{tot}사 증가' if tot else None, 'by_role': byrole,
                'break': '3개월 연속 감소(전년비 음수)', 'status': status(v, lambda x: run_below([r['value'] for r in tw], 3), lambda x: x < 0),
                'note': '합계는 TSMC·폭스콘·Quanta가 끈다 — 늘어난 회사 수·역할별을 함께 본다(12/2). 연속 개월 수는 12/2부터 셈'})
    try:  # 12/9 B 일감 공공데이터 8개: 관세청 10일 잠정치 — kr_exp 첫 줄(그림자, 깨짐 셈 밖). 계산값은 feed_datagokr_more.py customs10
        c10 = (json.load(open(os.path.join(HERE, '..', 'data', 'datagokr_more', 'customs10.json'), encoding='utf-8')).get('semi') or {})
    except (OSError, ValueError):
        c10 = {}
    ind.append({'id': 'kr_exp10', 'name': '한국 반도체 수출 10일 잠정치 전년비 — 그림자', 'shadow': True,
                'value': c10.get('semi_yoy'), 'unit': '%', 'asof': c10.get('asof'), 'span': c10.get('period'),
                'by_span': c10.get('semi_yoy_by_span'), 'share': c10.get('semi_share'),
                'status': '그림자' if c10.get('semi_yoy') is not None else '자료 없음(그림자)',
                'break': '(그림자) 볼 것: 1~10일→1~20일→월 전년비가 차례로 꺾이는지(가속도)',
                'note': '관세청 수출 주요품목별 10일 단위 잠정치 — 매월 11·21·다음 달 1일, 월 확정치(kr_exp)보다 2~5주 빠름'})
    ex = S('customs:exp_hs8542')
    em = {r['date']: r['value'] for r in ex}
    ev = yoy(em, ex[-1]['date']) if len(ex) >= 13 else None
    ind.append({'id': 'kr_exp', 'name': '한국 반도체 수출 전년비(월)', 'value': round(ev, 1) if ev is not None else None, 'unit': '%',
                'break': '2개월 연속 감소', 'status': status(ev, lambda x: run_below(yoys(em, 2), 2), lambda x: x < 0), 'note': '관세청 품목별 수출입실적(월, 24개월 받음) — 발표는 다음 달 중순'})
    try:  # 12/9 일감 관세청-국가별: 반도체 수출 나라별 비중 그림자 줄(nitemtrade) — 깨짐·근처 셈 밖
        tot = {r['date']: r['value'] for r in S('customs:8542:ALL') if isinstance(r.get('value'), (int, float)) and r['value']}
        share, prev, asof = {}, {}, (max(tot) if tot else None)
        ly = f'{int(asof[:4]) - 1}{asof[4:]}' if asof else None
        for cc in ('CN', 'HK', 'TW', 'US', 'VN', 'JP', 'SG'):
            m = {r['date']: r['value'] for r in S(f'customs:8542:{cc}')}
            if asof in m:
                share[cc] = round(m[asof] / tot[asof] * 100, 1)
            if ly in m and ly in tot:
                prev[cc] = round(m[ly] / tot[ly] * 100, 1)
        chk = (share.get('CN', 0) + share.get('HK', 0)) if share else None
        chk_ly = (prev.get('CN', 0) + prev.get('HK', 0)) if prev else None
        ind.append({'id': 'kr_exp_cnty', 'name': '한국 반도체 수출 나라별 비중(HS 8542) — 그림자', 'shadow': True,
                    'value': round(chk, 1) if chk is not None else None, 'unit': '% 중국+홍콩', 'asof': asof,
                    'ly': round(chk_ly, 1) if chk_ly is not None else None, 'by_country': share, 'by_country_ly': prev,
                    'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 중국+홍콩 비중 전년 같은 달 대비 큰 변화 · 대만·미국 비중 오름',
                    'status': '그림자' if share else '자료 없음(그림자)',
                    'note': '중국+홍콩은 수출통제·중국 CSP 감축(TrendForce 11월) 확인 재료, 대만·미국은 AI 서버 쪽. 관세청 품목별 국가별(nitemtrade, 월)'})
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'kr_exp_cnty', 'name': '한국 반도체 수출 나라별 비중(HS 8542) — 그림자', 'shadow': True, 'value': None,
                    'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    dr = [r for r in S('dram:ddr5_16gb_2gx8_4800_5600') if isinstance(r.get('value'), (int, float))]
    dv, span = None, 0
    if len(dr) >= 2:  # 12/8 점선면-2: 기록이 12/2부터라 13주 대신 4주(쌓인 만큼) 변화로 '임시'
        last = dt.date.fromisoformat(dr[-1]['date'][:10])
        base = [r for r in dr if dt.date.fromisoformat(r['date'][:10]) >= last - dt.timedelta(days=28)][0]
        span = (last - dt.date.fromisoformat(base['date'][:10])).days
        if span >= 5 and base['value']:
            dv = (dr[-1]['value'] / base['value'] - 1) * 100
    ind.append({'id': 'dram', 'name': '메모리 현물가 변화(DDR5 16Gb) — 임시 4주', 'value': round(dv, 1) if dv is not None else None, 'unit': '%',
                'now': dr[-1]['value'] if dr else None, 'span_days': span, 'temp': True,
                'break': '−20% 이하이면서 한국 수출 조건과 겹침(임시: 4주 −10% 이하면 근처)',
                'status': status(dv, lambda x: x <= -20 and ev is not None and ev < 0, lambda x: x <= -10),
                'note': f'임시 — 기록이 12/2부터라 13주 대신 최근 {span}일 변화. 13주가 쌓이면(3월 초) 원래 판정으로'})
    try:  # 12/9 O-hq-서버디램선행: 서버 RDIMM 현물 그림자 줄 — status '그림자'라 닿음·근처·자료 없음 셈에 안 들어감
        import memory_srv
        ind.append(memory_srv.indicator())
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'dram_srv', 'name': '서버 DDR5 RDIMM 32GB 현물 — 그림자', 'shadow': True, 'value': None,
                    'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    try:  # 12/9 빠른 트랙 편입: MPI 프로브카드 월매출 그림자 줄(core/thesis/scout_fast.py)
        import scout_fast
        ind.append(scout_fast.indicator('mpi'))
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'mpi', 'name': 'MPI 프로브카드 월매출 — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    try:  # 12/11 빠른 트랙 편입(2회차): 미국 반도체 PPI 그림자 줄(core/thesis/scout_fast.py)
        import scout_fast
        ind.append(scout_fast.indicator('ppisemi'))
    except Exception as e:  # noqa: BLE001
        ind.append({'id': 'ppisemi', 'name': '미국 반도체 PPI — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    for w, nm in (('twoeo', '대만 ICT·전자 수출수주액'), ('seaj', 'SEAJ 반도체 장비 판매액'),
                  ('csun', 'C SUN 월매출'), ('chpt', 'CHPT 월매출')):   # 12/18 빠른 트랙 편입(서버 회차) 그림자 줄(core/thesis/scout_fast2.py)
        try:
            import scout_fast2
            ind.append(scout_fast2.indicator(w))
        except Exception as e:  # noqa: BLE001
            ind.append({'id': w, 'name': nm + ' — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    days = []
    for s in AXES['semi']['inv_days']:
        inv, cogs = qmap(s, 'inventory'), qmap(s, 'cogs')
        pts = []
        for d in last_n(inv, 3):
            c = near(d, cogs.keys())
            if c and cogs[c] > 0:
                pts.append(inv[d] / (cogs[c] / 91))
        if len(pts) >= 3:
            days.append((s, pts))
    med_now = statistics.median([p[-1] for _, p in days]) if days else None
    rising2 = sum(1 for _, p in days if p[-1] > p[-2] > p[-3])
    ind.append({'id': 'inv_days', 'name': '축 기업 재고일수(중앙값)', 'value': round(med_now) if med_now else None, 'unit': '일',
                'detail': {s: [round(x) for x in p] for s, p in days}, 'rising_2q': rising2, 'of': len(days),
                'break': '2분기 연속 늘면서 가이던스 하향(대표 기업 절반 이상)', 'status': '근처' if days and rising2 * 2 >= len(days) else ('멀음' if days else '자료 없음')})
    ind.append({'id': 'guide', 'name': '장비·파운드리 설비투자 가이던스', 'value': None, 'break': '대표 기업 절반 이상 하향', 'status': '자료 없음',
                'note': '실적 직후 논리 변화 한 줄이 채운다'})
    return {'axis': 'semi', 'thesis': AXES['semi']['thesis'], 'indicators': ind}


# ── cyber ──
def card_cyber():
    growth, gap, before = {}, {}, {}
    for s in AXES['cyber']['watch']:
        rev, rpo = qmap(s, 'revenue'), qmap(s, 'rpo')
        if rev:
            g = yoy(rev, max(rev))
            if g is not None:
                growth[s] = g
            if rpo:
                rg = yoy(rpo, max(rpo))
                if rg is not None and g is not None:
                    gap[s] = rg - g
                if (a := yoys(rev, 2)) and (b := yoys(rpo, 2)):
                    before[s] = b[0] - a[0]                      # 앞 분기의 차이
    med = statistics.median(growth.values()) if growth else None
    mg = statistics.median(gap.values()) if gap else None
    mb = statistics.median(before.values()) if before else None
    ind = [{'id': 'rev_growth', 'name': '축 기업 매출 성장률 중앙값', 'value': round(med, 1) if med else None, 'unit': '% 전년비',
            'detail': {s: round(v, 1) for s, v in growth.items()}, 'break': '2분기 연속 15% 아래',
            'status': status(med, lambda v: v < 15, lambda v: v < 18)},
           {'id': 'rpo_gap', 'name': 'RPO(남은 계약) 성장 − 매출 성장(중앙값)', 'value': round(mg, 1) if mg is not None else None, 'unit': '%p',
            'detail': {s: round(v, 1) for s, v in gap.items()}, 'break': '2분기 연속 음수', 'prev': round(mb, 1) if mb is not None else None, 'status': status(mg, lambda v: run_below([mb, v], 2), lambda v: v < 0)},
           {'id': 'guide', 'name': '가이던스 방향', 'value': None, 'break': '축 기업 절반 이상 하향', 'status': '자료 없음', 'note': '실적 직후 논리 변화 한 줄'}]
    for w, nm in (('sec105', 'SEC 8-K 1.05 사이버 사고 공시'), ('epss', 'EPSS 고위험 CVE 수')):   # 12/11 빠른 트랙 편입(서버 회차) 그림자 줄
        try:
            import scout_fast
            ind.append(scout_fast.indicator(w))
        except Exception as e:  # noqa: BLE001
            ind.append({'id': w, 'name': f'{nm} — 그림자', 'shadow': True, 'value': None, 'status': '자료 없음(그림자)', 'note': f'{type(e).__name__}'})
    return {'axis': 'cyber', 'thesis': AXES['cyber']['thesis'], 'indicators': ind}


def evid_7d():
    """소화 카드 hits → 지표별 지난 7일 {plus, minus, top}(digest.evid). 장부가 없으면 {}."""
    try:
        import digest
        return digest.evid(7)
    except Exception:  # noqa: BLE001
        return {}


def build():
    now = dt.datetime.now(ledger.KST).isoformat(timespec='minutes')
    out = []
    ev = evid_7d()
    for f in (card_ai, card_semi, card_cyber):
        c = f()
        for i in c['indicators']:
            i['evid_7d'] = ev.get(f'{c["axis"]}.{i["id"]}', {'plus': 0, 'minus': 0, 'top': None})
        st = [i['status'] for i in c['indicators']]
        c.update(made=now, draft=False, confirmed='2026-12-02 석스님(AI 깨짐 조건 B, 나머지는 초안 그대로 — 언제든 고침)', touched=st.count('닿음'), near=st.count('근처'), missing=st.count('자료 없음'),
                 price_rule='가격은 깨짐 조건이 아니다 — 축 ETF가 150일선 아래 10주면 \'논리 점검 요청\'만')
        try:  # O-hq-점선면 3(12/8): '기대 깨짐' 줄·괴리 경보(그림자) — 깨짐 조건(touched)에는 세지 않는다
            import expect
            c['expect_break'] = expect.expect_break(c['axis'])
            far = c['touched'] == 0 and c['near'] == 0
            c['gap_alerts'] = expect.gap_alerts(c['axis'], far, AXES[c['axis']]['watch'], seen=SEEN)
            # 멈춤 해제 조건(12/9 제미나이 4): 이 축의 열린 경보마다 해제 가능·재검토 기한인지 — 새 상태는 alerts.jsonl에 release 줄
            c['stops'] = []
            for al in [x for x in OPEN if x.get('axis') == c['axis']]:
                rc = expect.release_check(al, expect.closes(al['sym']))
                c['stops'].append({'sym': al['sym'], 'peak': al['peak'], 'since': al.get('first'), **rc})
                if rc['state'] != '멈춤' and (al['sym'], al['peak'], rc['state']) not in RELEASED:
                    RELEASE_NEW.append({'kind': 'release', 'axis': c['axis'], 'sym': al['sym'], 'peak': al['peak'], 'at': now[:10], 'state': rc['state'],
                                        'why': rc['why'], 'shadow': True})
        except Exception as e:  # noqa: BLE001 — 풀이 없으면 빈 줄
            c['expect_break'] = {'id': 'expect_break', 'status': '자료 없음', 'note': f'{type(e).__name__}'}
            c['gap_alerts'] = []
        out.append(c)
    return out


SEEN = set()  # (종목, 고점 날짜) — 이미 울린 경보(alerts.jsonl)
OPEN = []         # 아직 '해제 가능'이 안 난 경보 줄
RELEASED = set()  # (종목, 고점, 상태) — 이미 적은 release 줄
RELEASE_NEW = []


if __name__ == '__main__':
    d = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
    ap = os.path.join(d, 'alerts.jsonl') if d else None
    if ap and os.path.exists(ap):
        alerts = []
        for ln in open(ap, encoding='utf-8'):
            try:
                r = json.loads(ln)
                SEEN.add((r['sym'], r['peak']))
                if r.get('kind') == 'release':
                    RELEASED.add((r['sym'], r['peak'], r.get('state')))
                else:
                    alerts.append(r)
            except (ValueError, KeyError):
                pass
        OPEN.extend(a for a in alerts if (a['sym'], a['peak'], '해제 가능') not in RELEASED)
    cards = build()
    if d:
        os.makedirs(d, exist_ok=True)
        new = [a for c in cards for a in c.get('gap_alerts') or []] + RELEASE_NEW
        if new:
            with open(ap, 'a', encoding='utf-8') as fh:
                for a in new:
                    fh.write(json.dumps(a, ensure_ascii=False) + '\n')
        for c in cards:
            json.dump(c, open(os.path.join(d, f'{c["axis"]}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('카드', len(cards), '장 →', d)
    else:
        print(json.dumps(cards, ensure_ascii=False, indent=1))
