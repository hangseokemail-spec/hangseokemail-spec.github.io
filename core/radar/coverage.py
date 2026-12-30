#!/usr/bin/env python3
"""실적 레이더 — 기본 지표 빈칸 메우기·두 출처 맞대기·자동 점검 · 12/12 16:01 석스님
"오라클 매출총이익률 같은 기본지표가 안 들어가 있음 … 다른 것들도 총체적으로 점검 … 나눠서 크로스 체크 … 코드로 자동화 … 누락이 생기지 않도록".

v2_build 끝(advanced.apply 뒤)에 apply(out, hub)를 한 번 부른다. 하는 일
  1. 업종 꼬리표: 은행·보험·운용사·결제망은 매출총이익률·재고 등이 회계상 없다 → n['na']에 칸 이름(화면은 '해당 없음').
  2. 빈칸 메우기: 기본 지표(매출·매출 성장·매출총이익률·영업이익률·EPS·설비투자)가 비면 같은 분기의 Yahoo 재무(yf_fin.json)로 —
     n['fill'][칸] = 'Yahoo 재무'(화면에 출처 표시). 달러가 아닌 회사는 비율(마진·성장률)만 메우고 금액·EPS는 메우지 않는다.
  3. 맞대기(크로스 체크): SEC·보도자료 값이 있는 칸은 Yahoo 값과 차이를 잰다 — 문턱을 넘으면 diffs.
  4. 상식 검사: 이익률 범위·영업이익률>매출총이익률·숫자 분기가 콜보다 너무 오래됨·TOP100 참고값 그대로 등 → sanity.
  5. 결과: out['coverage'](개수만) + radar/coverage.json(회사별 빈칸·사유·차이 — 공개 숫자만). rebuild.py가 새 빈칸·차이를 전략실 편지로.

  python3 core/radar/coverage.py --hub .          # 공개 화면 radar/index.html을 읽어 점검만(고치지 않음) — 결과 표 출력
  python3 core/radar/coverage.py selftest
"""
import datetime as D, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rules import QWIN  # noqa: E402 — 분기 말을 모를 때 콜 날짜로 같은 분기를 고르는 창(일)
CORE = ('revenue', 'rev_yoy', 'gm', 'op_margin', 'eps', 'capex')   # 빠지면 안 되는 기본 지표
NAMES = {'revenue': '매출', 'rev_yoy': '매출 성장률', 'gm': '매출총이익률', 'op_margin': '영업이익률', 'eps': 'EPS', 'capex': '설비투자'}
# 회계상 그 칸이 없는 업종(분기 손익에 매출원가·영업이익 줄이 없음) — 화면 '해당 없음'
BANK = {'JPM', 'BAC', 'C', 'WFC', 'GS', 'MS', 'SCHW', 'HSBC', 'MUFG', 'RY', 'TD', 'SAN', 'AXP', 'BCS', 'UBS', 'COF', 'USB', 'PNC'}
INSUR = {'BRK-A', 'BRK-B', 'CB', 'PGR', 'AIG', 'MET', 'ALL', 'TRV', 'MMC', 'AON'}
ASSET = {'BLK', 'BX', 'KKR', 'APO'}
PAYNET = {'V', 'MA'}
NA = {}
for t in BANK | INSUR:
    NA[t] = {'gm', 'op_margin', 'capex', 'inv_yoy', 'ar_yoy'}
for t in ASSET:
    NA[t] = {'gm', 'op_margin', 'inv_yoy', 'capex'}   # 운용사는 영업이익 줄 대신 수수료·실현 성과보수(12/12 점검 BX)
NA['BHP'] = {'revenue', 'rev_yoy', 'gm', 'op_margin', 'eps', 'capex', 'inv_yoy', 'ar_yoy'}   # 반기 보고 — 분기 손익 없음(크로스 체크 ③ GPT 12/12)
for t in ('UNH', 'ELV', 'CI', 'CVS', 'HUM', 'BKNG'):   # 건강보험(의료비 지출이 원가 대신)·온라인 여행(매출원가 줄 없음)
    NA[t] = {'gm'}
for t in PAYNET:
    NA[t] = {'gm', 'inv_yoy'}
# 석유·가스: 손익계산서에 매출원가·매출총이익 줄이 없다(원유·제품 구입비, 생산비, 감가상각이 따로) — 어느 줄을 원가로 묶을지에 따라
# 34~62%로 갈려 뜻 없는 숫자가 된다(12/12 크로스 체크 ① COP·CVX 원문 대조). 값이 있어도 지운다(ENERGY_GM).
ENERGY_GM = {'XOM', 'CVX', 'COP'}
for t in ENERGY_GM:
    NA[t] = NA.get(t, set()) | {'gm'}
# 매출원가 태그가 일부만 잡히는 회사 — 원가 = Yahoo 매출원가(원문 줄 합계와 같음을 확인), 매출은 SEC 그대로.
# MCD: SEC 태그는 '가맹점 임차 비용'(687)뿐, 원문 원가 = 687 + 직영점 비용 2,088 + 기타 매장 비용 167 = 2,942 = Yahoo 원가(2026 3분기).
GM_COST_YF = {'MCD'}
# 원문 대조로 '정의 차이'(우리 값이 손익계산서 줄 그대로)로 판정한 맞대기 — 그 분기·그 값일 때만 diffs 대신 known(개수·편지에서 뺌).
# 새 분기나 값이 바뀌면 다시 diffs로 나온다(검토 12/12 GPT·제미나이 — 이후 분기 오류를 숨기지 않게). (종목, 칸): (분기 말, 우리, Yahoo, 까닭)
KNOWN = {
    ('META', 'revenue'): ('2026-09-30', 64601.0, 63504.0, 'Yahoo 매출이 자기 원가+매출총이익(64,601)과도 안 맞음 — 원문 Revenue 64,601'),
    ('V', 'revenue'): ('2026-09-30', 12139.0, 15615.0, 'Yahoo는 고객 인센티브 차감 전 총매출 — 원문 Net revenue'),
    ('V', 'op_margin'): ('2026-09-30', 59.8, None, '원문 Operating income 7,262 ÷ Net revenue 12,139 — Yahoo 값은 12/19에 49.5→63.7로 또 바뀜(Yahoo가 일정치 않음), 우리는 원문 줄 그대로'),
    ('MS', 'revenue'): ('2026-09-30', 20338.0, 18871.0, '원문 Net revenues(이자비용 차감 후)'),
    ('AMGN', 'revenue'): ('2026-09-30', 10365.0, 9883.0, 'Yahoo는 제품 매출만 — 원문 Total revenues(기타 매출 포함)'),
    ('AMGN', 'gm'): ('2026-09-30', 73.1, 76.7, 'Yahoo는 제품 매출을 분모로 — 원문 총매출−Cost of sales'),
    ('CAT', 'gm'): ('2026-09-30', 35.5, 33.7, 'Yahoo 원가에 금융상품 이자비용 포함 — 원문 Cost of goods sold'),
    ('CRWV', 'gm'): ('2026-09-30', 67.7, 12.4, "Yahoo 원가에 'Technology and infrastructure'(서버 감가상각) 포함 — 원문 Cost of revenue 줄"),
    ('LIN', 'op_margin'): ('2026-09-30', 22.9, 27.1, 'Yahoo는 구조조정 비용 일부 제외 — 원문 Operating profit(GAAP)'),
    ('T', 'op_margin'): ('2026-09-30', 12.7, 23.1, 'Yahoo는 자산 손상·구조조정 제외 — 원문 Operating Income(GAAP)'),
    ('ISRG', 'op_margin'): ('2026-09-30', 19.4, 34.2, 'Yahoo는 반독점 소송 합의금 제외 — 원문 Income from operations(GAAP)'),
    ('SHOP', 'op_margin'): ('2026-09-30', 15.2, 18.4, "Yahoo는 'Transaction and loan losses' 제외 — 원문 Income from operations"),
    ('VST', 'revenue'): ('2026-09-30', 6347.0, 5992.0, '원문 Operating revenues — Yahoo는 다른 정의'),
    ('VST', 'op_margin'): ('2026-09-30', 26.9, None, 'Yahoo는 자산 손상 등 제외(12/19 33.0→31.1로 바뀜) — 원문 Operating income 1,706 ÷ Operating revenues 6,347(GAAP, 10-Q 대조)'),
    ('SYK', 'op_margin'): ('2026-09-30', 15.9, 20.4, 'Yahoo는 영업권 등 손상 제외 — 원문 Operating income(GAAP)'),
    ('CEG', 'op_margin'): ('2026-06-30', 7.7, -0.6, '원문 Operating income(GAAP) — Yahoo 그 분기 값이 원문과 다름'),
    ('UNP', 'revenue'): ('2026-09-30', 7197.0, 6813.0, 'Yahoo는 화물 매출만 — 원문 Total operating revenues'),
    ('CI', 'revenue'): ('2026-09-30', 73683.0, 68867.0, '원문 Total revenues(약국·보험료·수수료·투자수익)'),
    ('BX', 'revenue'): ('2026-09-30', 3062.9, 2857.8, '원문 GAAP Total Revenues — Yahoo는 다른 정의'),
    ('MCD', 'revenue'): ('2026-09-30', 7157.0, 6967.0, "Yahoo는 'Other revenues' 제외 — 원문 Total revenues"),
    ('DIS', 'op_margin'): ('2026-10-03', 19.2, 15.7, '손익계산서에 영업이익 줄 없음 — 우리 값은 부문 영업이익 합계(회사 대표 지표), Yahoo는 매출−비용(구조조정 전)'),
    ('TMUS', 'capex'): ('2026-09-30', 2270.0, 2594.0, '원문 유형자산 취득(자본화 이자 포함) — Yahoo는 주파수 면허 구입 포함'),
    ('SHOP', 'capex'): ('2026-09-30', 2.0, 101.0, '원문 유형자산 취득 — Yahoo는 무형자산 취득 포함'),
    ('BRK-A', 'revenue'): ('2026-09-30', 105647.0, 117593.0, "원문 Total revenues 105,647 — Yahoo는 그 아래 'Investment gains' 11,946까지 더함(재빌드 뒤 값)"),
    ('JNJ', 'capex'): ('2026-09-27', 1362.0, None, '원문 유형자산 취득 — Yahoo는 인수한 연구개발 자산·마일스톤 995 포함(12/20 대조)'),
    ('IBM', 'capex'): ('2026-09-30', 332.0, None, '원문 유형자산 지급 — Yahoo는 소프트웨어 투자 154 포함(12/20 대조)'),
    ('BSX', 'capex'): ('2026-09-30', 180.0, None, '원문 설비·내부 사용 소프트웨어 구입(9개월 552 − 상반기 372) — Yahoo 251은 재현 안 됨(12/20 대조)'),
    ('TTE', 'revenue'): ('2026-09-30', 61859.0, None, '원문 Revenues from sales(소비세 제외) — Yahoo는 소비세 포함 Sales(12/20 대조)'),
    ('MRNA', 'revenue'): ('2026-09-30', 1313.0, 2597.0, '10-Q 매출 1,313 = 영업비용 합계 1,183 + 영업이익 130 — Yahoo 매출 2,597은 이 식과 안 맞음(12/30 SEC 대조)'),
    ('MRNA', 'gm'): ('2026-09-30', 75.8, 38.3, '10-Q 매출 1,313 = 영업비용 합계 1,183 + 영업이익 130 — Yahoo 매출 2,597은 이 식과 안 맞음(12/30 SEC 대조)'),
    ('MRNA', 'op_margin'): ('2026-09-30', 9.9, 5.0, '10-Q 매출 1,313 = 영업비용 합계 1,183 + 영업이익 130 — Yahoo 매출 2,597은 이 식과 안 맞음(12/30 SEC 대조)'),
    ('MRNA', 'capex'): ('2026-09-30', 47.0, 121.0, '10-Q 유형자산 취득 9개월 146 − 상반기 99 — Yahoo는 무형자산 취득 74 포함(12/30 SEC 대조)'),
    ('TWST', 'capex'): ('2026-09-30', 20.0, 26.8, '유형자산 취득 연간 47.6(10-K) − 9개월 27.6 — Yahoo는 무형자산 취득 6.9 포함(12/30 SEC 대조)'),
}
# 원문 대조로 '우리 값이 틀림'으로 판정한 칸 — 그 분기(fq)일 때만 원문 값으로 바꿔 쓴다(12/20 석스님 "이상한것들 크로스체크").
# 새 분기가 들어오면 저절로 빠진다. (종목, 칸): (fq, 원문 값 또는 None(해당 없음), 근거)
FIX = {
    ('XOM', 'revenue'): ('FY2026Q3', 110503.0, '10-Q Sales and other operating revenue — 우리 값은 지분법·기타 수익 포함 Total revenues and other income'),
    ('CVX', 'revenue'): ('FY2026Q3', 65237.0, '보도자료 Sales and other operating revenues — 우리 값은 Total revenues and other income'),
    ('ASML', 'gm'): ('FY2026Q3', 57.5, '6-K 매출총이익 6,700 ÷ 순매출 11,662 — 우리 값은 최근 4분기 합계'),
    ('ASML', 'op_margin'): ('FY2026Q3', 44.4, '6-K 영업이익 5,173 ÷ 11,662 — 우리 값은 최근 4분기 합계'),
    ('BABA', 'op_margin'): ('FY2027Q2', 10.7, '6-K Ex.99.1 영업이익 29,116 ÷ 매출 271,519'),
    ('TTE', 'gm'): ('FY2026Q3', None, '회사가 매출총이익 줄을 공시하지 않음 — 우리 값은 영업이익률이 잘못 들어감'),
    ('TTE', 'op_margin'): ('FY2026Q3', 22.0, '6-K 줄로 계산: 매출 61,859 − 매입·영업비·탐사비·감가상각 = 13,621'),
    ('SONY', 'gm'): ('FY2027Q2', 37.0, '6-K (매출 3,429,446 − 원가 2,162,111) ÷ 매출'),
    ('SONY', 'op_margin'): ('FY2027Q2', 18.1, '6-K 영업이익 622,329 ÷ 매출 3,429,446'),
    ('SKHY', 'rev_yoy'): ('FY2026Q3', 327.9, '회사 발표 원화 기준(104.6조 ÷ 24.4조) — 우리 값은 달러 환산'),
    ('ADBE', 'revenue'): ('FY2026Q4', 6866.0, '8-K 2026-12-09 Total revenue'),
    ('ADBE', 'op_margin'): ('FY2026Q4', 35.2, '8-K GAAP 영업이익 2,418 ÷ 6,866 — 우리 값은 Yahoo 3분기'),
    ('ADBE', 'capex'): ('FY2026Q4', 50.0, '8-K 4분기 유형자산 취득 — 우리 값은 Yahoo 3분기'),
}


# 원문으로 맞다고 확인한 큰 매출 성장률(12/20) — 이 값 근처면 이상치로 세지 않는다
GROWTH_OK = {'SKHY': (327.9,), 'MU': (366.3,), 'NBIS': (571.0, 571.3)}


def apply_fix(tk, co, n):
    for (t, key), (fq, v, why) in FIX.items():
        if t != tk or co.get('fq') != fq:
            continue
        n[key] = v
        n.setdefault('fill', {})[key] = '원문 대조(12/20)'
        if v is None:
            n.setdefault('na_fix', []).append(key)


# 상식 문턱
VER = {}
TOL = {'revenue': 0.015, 'gm': 1.5, 'op_margin': 3.0, 'eps_rel': 0.05, 'eps_abs': 0.03, 'capex': 0.10}


def _jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def _d(s):
    try:
        return D.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def yf_quarter(yf, period_end, call_date):
    """Yahoo 분기 중 레이더 분기와 같은 것 — 분기 말이 ±10일, 분기 말이 없으면 콜 날짜 앞 QWIN일 안 가장 새 분기(없으면 None — 모르면 비움).
    12/20 P0 분기 오결합: 100일 창이면 직전 분기가 잡혔다(ADBE 12/09 콜 − 08/31 = 100일 → 3분기 영업이익률·설비투자가 4분기 칸에)."""
    qs = (yf or {}).get('q') or []
    pe, cd = _d(period_end), _d(call_date)
    if pe:
        best = [q for q in qs if _d(q['end']) and abs((_d(q['end']) - pe).days) <= 10]
        return best[0] if best else None
    if cd:
        best = [q for q in qs if _d(q['end']) and 0 <= (cd - _d(q['end'])).days <= QWIN]
        return max(best, key=lambda q: q['end']) if best else None
    return None


# Yahoo '매출'이 회사가 발표하는 매출과 다른 정의인 회사 — 매출·성장률 빈칸을 Yahoo로 메우지 않는다.
# MUFG 2026년 7~9월: 회사 발표 업무조이익 1조 5,774억 엔 → 1조 7,163억 엔(+8.8%, 재무 요약 highlights2609·2606), Yahoo는 2조 3,027억 엔(+24.5%)
YF_REV_OTHER = {'MUFG'}


def newer_release(tk, call_date, asof, hub, days=150):
    """마지막 콜보다 뒤에 끝난 분기의 회사 발표 매출 성장률(verified_numbers.json rev_yoy) → (성장률, 분기 말). 없거나 오래됐으면 None.
    콜 원문이 아직 없는 회사(미쓰비시UFJ)를 첫 화면 '최근 분기 매출 성장률'에만 쓴다 — 회사 쪽의 콜 분기 숫자에는 섞지 않는다."""
    v = ((_jl(os.path.join(hub, 'core', 'radar', 'verified_numbers.json'), {}) or {}).get('by') or {}).get(tk) or {}
    pe, cd, ad = _d(v.get('period_end')), _d(call_date), _d(asof)
    if v.get('rev_yoy') is None or not (pe and cd and ad) or pe <= cd or not 0 <= (ad - pe).days <= days:
        return None
    return v['rev_yoy'], v['period_end']


def yf_metrics(yf, q):
    """Yahoo 한 분기 → 레이더 칸 값(마진 %, 금액 백만 달러, 성장률 %)."""
    if not q:
        return {}
    usd = (yf or {}).get('ccy') == 'USD'   # 통화를 모르면 금액·EPS는 쓰지 않음
    rev = q.get('revenue')
    gp = q.get('gross_profit')
    if gp is None and rev is not None and q.get('cost_of_revenue') is not None:
        gp = rev - q['cost_of_revenue']
    m = {}
    if rev:
        if gp is not None and gp != rev:   # 매출원가가 0이면(결제망·일부 금융) Yahoo도 매출=매출총이익 — 뜻 없음
            m['gm'] = round(100 * gp / rev, 1)
        if q.get('op_income') is not None:
            m['op_margin'] = round(100 * q['op_income'] / rev, 1)
        yago = [x for x in (yf.get('q') or []) if _d(x['end']) and 350 <= (_d(q['end']) - _d(x['end'])).days <= 380 and x.get('revenue')]
        if yago:
            m['rev_yoy'] = round(100 * (rev / yago[0]['revenue'] - 1), 1)
    if usd:
        if rev:
            m['revenue'] = round(rev / 1e6, 1)
        if q.get('eps_diluted') is not None:
            m['eps'] = round(q['eps_diluted'], 2)
        if q.get('capex') is not None:
            m['capex'] = round(q['capex'] / 1e6, 1)
    return m


def known_ok(tk, key, end, a, b):
    kv = KNOWN.get((tk, key))
    if not kv or not end:
        return False
    ke, ko, ky = _d(kv[0]), kv[1], kv[2]
    pe = _d(end)
    if not (pe and ke and abs((pe - ke).days) <= 10):
        return False
    close = lambda x, y: abs(x - y) <= max(0.005 * abs(y), 0.15)
    # Yahoo 값이 None이면 우리 값만 맞춰 본다 — Yahoo가 같은 분기 값을 자꾸 바꾸는 칸(V·VST 영업이익률, 12/20)
    return close(a, ko) and (ky is None or close(b, ky))


def apply(out, hub, cov_path=None):
    """cov_path: 점검 결과를 쓸 자리(기본 <hub>/radar/coverage.json). 시험·--dry는 임시 자리를 줘서 공개 파일을 건드리지 않는다(12/20 A4)."""
    yfb = (_jl(os.path.join(hub, 'core', 'radar', 'yf_fin.json'), {}) or {}).get('by') or {}
    global VER
    VER = (_jl(os.path.join(hub, 'core', 'radar', 'verified_numbers.json'), {}) or {}).get('by') or {}
    rep = {'at': D.datetime.now(D.timezone(D.timedelta(hours=9))).isoformat(timespec='minutes'), 'companies': {}, 'diffs': [], 'sanity': []}
    k = {'filled': 0, 'missing': 0, 'na': 0, 'diff': 0, 'sanity': 0, 'checked': 0}
    for tk, co in (out.get('companies') or {}).items():
        if co.get('status') != 'reported':
            continue
        n = co.setdefault('numbers', {})
        apply_fix(tk, co, n)
        na = sorted(NA.get(tk, set()) | set(n.get('na_fix') or []))
        n.pop('na', None)
        prev_fill = {k2: v for k2, v in (n.get('fill') or {}).items() if v != 'Yahoo 재무'}   # 보도자료 GAAP 메움(advanced.py)은 둠
        if na:
            n['na'] = na
        if tk in ENERGY_GM and n.get('gm') is not None:   # 뜻 없는 원가 묶음 — 지우고 '해당 없음'
            n['gm'] = None
            n.pop('gm_chg_bp', None)
        yf = yfb.get(tk)
        q = yf_quarter(yf, n.get('period_end'), co.get('call_date'))
        ym = yf_metrics(yf, q)
        if tk in YF_REV_OTHER:
            ym.pop('revenue', None)
            ym.pop('rev_yoy', None)
        fill = {}
        # 12/23 분기 섞임: TOP100 표의 성장률·마진은 '표를 받은 날의 최근 분기(또는 최근 네 분기)' 값이라 콜 분기와 다를 수 있다
        # (미쓰비시UFJ — 5월 콜 화면에 9월 분기 성장률). 표 값은 쓰지 않고, 콜과 같은 분기 자료가 있을 때만 아래에서 채운다(없으면 비움).
        if str(n.get('src') or '').startswith('TOP100') and co.get('call_date'):
            for key in ('rev_yoy', 'gm', 'op_margin'):
                if key not in prev_fill:
                    n[key] = None
        if tk in GM_COST_YF:
            n.pop('gm_chg_bp', None)
            if q and (yf or {}).get('ccy') == 'USD' and q.get('cost_of_revenue') and n.get('revenue'):
                n['gm'] = round(100 * (n['revenue'] - q['cost_of_revenue'] / 1e6) / n['revenue'], 1)
                fill['gm'] = '원가 합계(Yahoo)'
            else:
                n['gm'] = None   # 부분 원가(가맹점 임차만)로 낸 값은 쓰지 않음 — '확인 중'
        for key in CORE:
            if key in prev_fill:
                continue
            if key in na:
                continue
            have = n.get(key)
            if key == 'revenue' and have is None and n.get('rev_local') is not None:
                continue
            if have is None and ym.get(key) is not None:
                n[key] = ym[key]
                fill[key] = 'Yahoo 재무'
        # 12/20 정답표(NEE): 매출을 Yahoo로 메웠는데 성장률은 TOP100 표(다른 기준·다른 분기, NEE +15.8%)면 같은 정의 Yahoo 1년 전 분기로 다시 셈
        if (fill.get('revenue') == 'Yahoo 재무' and str(n.get('src') or '').startswith('TOP100') and 'rev_yoy' not in na
                and 'rev_yoy' not in prev_fill and q and (yf or {}).get('ccy') == 'USD' and n.get('revenue')):
            qe = _d(q.get('end'))
            ya = [x for x in ((yf or {}).get('q') or []) if qe and _d(x.get('end')) and 350 <= (qe - _d(x['end'])).days <= 380 and x.get('revenue')]
            if ya:
                n['rev_yoy'] = round(100 * (n['revenue'] / (ya[0]['revenue'] / 1e6) - 1), 1)
                fill['rev_yoy'] = 'Yahoo 재무(같은 정의 1년 전 분기)'
        # 12/19 O-hq-편지묶음-1219 ⑥(radar-rebuild 12/18 07:33·09:57): 콜 직후엔 그 분기가 Yahoo에 없어 매출 성장률이 하루 넘게 비었다(MU) —
        # 우리 매출(보도자료·SEC, 달러)과 Yahoo의 1년 전 같은 분기 매출로 계산해 메움(Yahoo 그 분기가 들어오면 위 'Yahoo 재무'가 먼저)
        if ('rev_yoy' not in na and 'rev_yoy' not in prev_fill and 'rev_yoy' not in fill and n.get('rev_yoy') is None
                and n.get('revenue') and (yf or {}).get('ccy') == 'USD'):
            pe0 = _d(n.get('period_end'))
            yago0 = [x for x in ((yf or {}).get('q') or []) if pe0 and _d(x['end']) and 350 <= (pe0 - _d(x['end'])).days <= 380 and x.get('revenue')]
            if yago0:
                n['rev_yoy'] = round(100 * (n['revenue'] / (yago0[0]['revenue'] / 1e6) - 1), 1)
                fill['rev_yoy'] = '우리 매출 ÷ Yahoo 1년 전 분기'
        # 세 번째: 크로스 체크로 확인한 보도자료 숫자(verified_numbers.json — 원문 주소 붙음), 아직 빈 칸만
        vf = (VER.get(tk) or {})
        vpe, ppe = _d(vf.get('period_end')), _d(n.get('period_end') or n.get('period_end_yf'))
        cd0 = _d(co.get('call_date'))
        same = vf and ((ppe and vpe and abs((ppe - vpe).days) <= 10) or (not ppe and vpe and cd0 and 0 <= (cd0 - vpe).days <= QWIN))
        if same:
            usd_v = vf.get('ccy') == 'USD'
            cand = {'rev_yoy': vf.get('rev_yoy'), 'gm': vf.get('gm'), 'op_margin': vf.get('op_margin'), 'eps': vf.get('eps'),
                    'revenue': vf.get('revenue_m') if usd_v else None, 'capex': vf.get('capex_m') if usd_v else None}
            for key, v in cand.items():
                if key in na or key in prev_fill or key in fill or v is None or n.get(key) is not None:
                    continue
                n[key] = v
                fill[key] = '보도자료(확인)'
            if not usd_v and vf.get('eps') is not None and fill.get('eps'):
                n['eps_ccy'] = vf.get('ccy')
            if not usd_v and n.get('revenue') is None and n.get('rev_local') is None and vf.get('revenue_m') is not None:
                n['rev_local'], n['rev_ccy'] = vf['revenue_m'], vf.get('ccy')
                fill['revenue'] = '보도자료(확인)'
            if fill and vf.get('url'):
                n['fill_url'] = vf['url']
        # 12/23 디자인팀이 찾음: 달러로 발표하지 않는 회사의 성장률이 달러로 환산한 표 값이라 틀렸음(소니 +2.1% → 엔화 +10.3%, TD은행 −1.8% → 캐나다 달러 +8.1%).
        # 우리가 회사 발표에서 받은 현지 통화 매출과 Yahoo 같은 분기 매출이 1% 안에서 같으면, 같은 통화의 1년 전 분기로 다시 셈
        ql = (q or {}).get('revenue')
        if ('rev_yoy' not in na and 'rev_yoy' not in prev_fill and ql and n.get('rev_local') and (yf or {}).get('ccy') not in (None, 'USD')
                and abs(n['rev_local'] / (ql / 1e6) - 1) <= 0.01 and ym.get('rev_yoy') is not None):
            n['rev_yoy'] = ym['rev_yoy']
            fill['rev_yoy'] = '현지 통화 1년 전 같은 분기(Yahoo 재무)'
        if fill or prev_fill:
            n['fill'] = {**prev_fill, **fill}
            k['filled'] += len(fill)
            if not n.get('period_end') and q:
                n['period_end_yf'] = q['end']
        # 맞대기 — 메운 칸은 빼고, 원래 출처 값과 Yahoo 값
        src = str(n.get('src') or '')
        if ym and not src.startswith('TOP100'):
            k['checked'] += 1
            for key in ('revenue', 'gm', 'op_margin', 'eps', 'capex'):
                a, b = n.get(key), ym.get(key)
                if key in fill or key in prev_fill or a is None or b is None or key in na:
                    continue
                bad = False
                if key in ('revenue', 'capex'):
                    bad = abs(a - b) > TOL[key] * max(abs(b), 1)
                elif key == 'eps':
                    bad = abs(a - b) > max(TOL['eps_abs'], TOL['eps_rel'] * abs(b))
                else:
                    bad = abs(a - b) > TOL[key]
                if bad and known_ok(tk, key, n.get('period_end') or (q or {}).get('end'), a, b):
                    rep.setdefault('known', []).append({'t': tk, 'k': key, 'ours': a, 'yahoo': b, 'end': n.get('period_end'), 'why': KNOWN[(tk, key)][3]})
                    k['known'] = k.get('known', 0) + 1
                    continue
                if bad:
                    rep['diffs'].append({'t': tk, 'k': key, 'ours': a, 'yahoo': b, 'src': src[:40], 'end': n.get('period_end') or (q or {}).get('end')})
                    k['diff'] += 1
        # 상식 검사
        s = []
        gm, om = n.get('gm'), n.get('op_margin')
        if gm is not None and not (-50 <= gm <= 100):
            s.append(f'매출총이익률 {gm}% 범위 밖')
        if gm is not None and om is not None and om > gm + 0.5:
            s.append(f'영업이익률 {om}% > 매출총이익률 {gm}%')
        if n.get('rev_yoy') is not None and abs(n['rev_yoy']) > 300 and not any(
                abs(n['rev_yoy'] - g) <= 1.0 for g in GROWTH_OK.get(tk, ())):
            s.append(f"매출 성장률 {n['rev_yoy']}% 이상치")
        pe, cd = _d(n.get('period_end') or n.get('period_end_yf')), _d(co.get('call_date'))
        if pe and cd and (cd - pe).days > 120:
            s.append(f'숫자 분기({pe}) 가 콜({cd})보다 {(cd - pe).days}일 앞 — 지난 분기 숫자')
        if src.startswith('TOP100') and not fill:
            s.append('숫자 칸이 TOP100 참고값(콜 분기 숫자 아님)')
        miss = [key for key in CORE if key not in na and n.get(key) is None and not (key == 'revenue' and n.get('rev_local') is not None)]
        if s:
            rep['sanity'].append({'t': tk, 'why': s})
            k['sanity'] += len(s)
        if miss:
            k['missing'] += len(miss)
        k['na'] += len(na)
        rep['companies'][tk] = {'missing': miss, 'filled': sorted(fill), 'na': na, 'src': src[:40], 'yf': bool(ym),
                                'reason': reason(tk, co, n, yf, q, miss)} if (miss or fill) else {'ok': True}
    rep['counts'] = k
    out['coverage'] = {'at': rep['at'], **k}
    p = cov_path or os.path.join(hub, 'radar', 'coverage.json')
    try:
        json.dump(rep, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(p + '.tmp', p)
    except OSError:
        pass
    print(f"기본 지표 점검: 발표함 {sum(1 for c in out.get('companies', {}).values() if c.get('status') == 'reported')}곳 · "
          f"Yahoo로 메움 {k['filled']}칸 · 아직 빈칸 {k['missing']}칸 · 해당 없음 {k['na']}칸 · 두 출처 차이 {k['diff']}건 · 상식 검사 {k['sanity']}건")
    return rep


def reason(tk, co, n, yf, q, miss):
    if not miss:
        return ''
    if not yf:
        return 'Yahoo 재무 없음(미국 밖 상장·티커 다름)' if not re.match(r'^[A-Z][A-Z\-]*$', tk) else 'Yahoo 재무 아직 안 받음'
    if not q:
        return '그 분기가 Yahoo에 아직 없음(콜 직후 — 보도자료 숫자 radar-press 몫)'
    if (yf or {}).get('ccy') not in ('USD',):
        return f"달러가 아닌 회사({yf.get('ccy')}) — 금액·EPS는 보도자료 몫"
    return '두 출처 모두 그 칸 없음 — 회사 고유 태그(보도자료·10-Q 본문 확인 몫)'


def check_file(hub):
    sys.path.insert(0, HERE)
    import events
    R = events.read_R(os.path.join(hub, 'radar', 'index.html'))
    import tempfile
    rep = apply(R, hub, os.path.join(tempfile.mkdtemp(prefix='cov_check_'), 'coverage.json'))   # 점검만 — 공개 coverage.json은 쓰지 않음
    for tk, c in sorted(rep['companies'].items()):
        if c.get('missing'):
            print(f"  {tk:6} 빈칸 {','.join(NAMES[m] for m in c['missing'])} — {c['reason']}")
    for x in rep['diffs'][:40]:
        print(f"  차이 {x['t']:6} {NAMES.get(x['k'], x['k'])} 우리 {x['ours']} / Yahoo {x['yahoo']} ({x['src']})")
    for x in rep['sanity'][:40]:
        print(f"  상식 {x['t']:6} {' · '.join(x['why'])}")


def selftest():
    yf = {'ccy': 'USD', 'q': [{'end': '2026-08-31', 'revenue': 19345e6, 'gross_profit': 11612e6, 'op_income': 6822e6, 'capex': 8.5e9},
                              {'end': '2025-08-31', 'revenue': 14926e6}]}
    out = {'companies': {
        'ORCL': {'status': 'reported', 'call_date': '2026-09-09', 'numbers': {'revenue': 19345.0, 'gm': None, 'op_margin': 34.8, 'eps': 1.56, 'capex': 8500.0, 'period_end': '2026-08-31', 'src': 'SEC XBRL'}},
        'JPM': {'status': 'reported', 'call_date': '2026-10-14', 'numbers': {'revenue': 47000.0, 'rev_yoy': 5.0, 'eps': 5.1, 'src': 'SEC XBRL', 'period_end': '2026-09-30'}},
    }}
    import tempfile
    hub = tempfile.mkdtemp()
    os.makedirs(os.path.join(hub, 'core', 'radar'))
    os.makedirs(os.path.join(hub, 'radar'))
    json.dump({'by': {'ORCL': yf}}, open(os.path.join(hub, 'core', 'radar', 'yf_fin.json'), 'w'))
    rep = apply(out, hub)
    o = out['companies']['ORCL']['numbers']
    assert o['gm'] == 60.0 and o['fill'] == {'gm': 'Yahoo 재무', 'rev_yoy': 'Yahoo 재무'}, o
    assert out['companies']['JPM']['numbers']['na'] and not rep['companies']['JPM'].get('missing'), rep['companies']['JPM']
    assert not rep['diffs'], rep['diffs']   # 영업이익률 34.8 vs 35.3 — 문턱 안
    # 12/12 크로스 체크 ①: 석유 매출총이익률은 지움·MCD 원가는 Yahoo 원가 합계·정의 차이는 known
    yf2 = {'ccy': 'USD', 'q': [{'end': '2026-09-30', 'revenue': 6967e6, 'gross_profit': 4214e6, 'cost_of_revenue': 2942e6, 'op_income': 3455e6, 'capex': 884e6}]}
    out2 = {'companies': {
        'MCD': {'status': 'reported', 'call_date': '2026-11-05', 'numbers': {'revenue': 7157.0, 'gm': 90.4, 'op_margin': 50.2, 'eps': 3.51, 'capex': 884.0, 'period_end': '2026-09-30', 'src': 'SEC XBRL'}},
        'COP': {'status': 'reported', 'call_date': '2026-11-05', 'numbers': {'revenue': 19435.0, 'gm': 61.8, 'gm_chg_bp': -320, 'eps': 3.34, 'period_end': '2026-09-30', 'src': 'SEC XBRL'}},
    }}
    json.dump({'by': {'MCD': yf2}}, open(os.path.join(hub, 'core', 'radar', 'yf_fin.json'), 'w'))
    rep2 = apply(out2, hub)
    m = out2['companies']['MCD']['numbers']
    assert m['gm'] == 58.9 and m['fill']['gm'] == '원가 합계(Yahoo)', m
    assert [x['k'] for x in rep2.get('known', [])] == ['revenue'] and not rep2['diffs'], rep2
    c = out2['companies']['COP']['numbers']
    assert c['gm'] is None and 'gm' in c['na'] and 'gm_chg_bp' not in c, c
    # 12/19 ⑥: 콜 직후(그 분기가 Yahoo에 없음) — 매출 성장률은 우리 매출 ÷ Yahoo 1년 전 분기
    yf3 = {'ccy': 'USD', 'q': [{'end': '2025-11-27', 'revenue': 13643e6}]}
    out3 = {'companies': {'MU': {'status': 'reported', 'call_date': '2026-12-17', 'numbers': {'revenue': 21500.0, 'period_end': '2026-11-26', 'src': '회사 발표 숫자'}}}}
    json.dump({'by': {'MU': yf3}}, open(os.path.join(hub, 'core', 'radar', 'yf_fin.json'), 'w'))
    apply(out3, hub)
    mu = out3['companies']['MU']['numbers']
    assert mu['rev_yoy'] == 57.6 and mu['fill']['rev_yoy'].startswith('우리 매출'), mu
    # 12/23: 엔화로 발표하는 회사 — 달러 환산 성장률(2.15) 대신 엔화 1년 전 분기와 견준 값
    yf4 = {'ccy': 'JPY', 'q': [{'end': '2026-09-30', 'revenue': 3429446e6}, {'end': '2025-09-30', 'revenue': 3107907e6}]}
    out4 = {'companies': {'SONY': {'status': 'reported', 'call_date': '2026-11-05', 'numbers': {'rev_local': 3429446.0, 'rev_ccy': 'JPY', 'rev_yoy': 2.15}}}}
    json.dump({'by': {'SONY': yf4}}, open(os.path.join(hub, 'core', 'radar', 'yf_fin.json'), 'w'))
    apply(out4, hub)
    assert out4['companies']['SONY']['numbers']['rev_yoy'] == 10.3, out4
    # 12/23 분기 섞임: 5월 콜 화면에 TOP100 표의 9월 분기 성장률이 들어가지 않게, 같은 분기면 Yahoo 값으로
    out5 = {'companies': {
        'MUFG': {'status': 'reported', 'call_date': '2026-05-19', 'numbers': {'rev_yoy': 8.8, 'gm': None, 'op_margin': 21.4, 'src': 'TOP100 표(최근 분기·참고)'}},
        'SONY': {'status': 'reported', 'call_date': '2026-11-05', 'numbers': {'rev_yoy': 2.15, 'src': 'TOP100 표(최근 분기·참고)'}}}}
    apply(out5, hub)
    assert out5['companies']['MUFG']['numbers']['rev_yoy'] is None, out5
    assert out5['companies']['SONY']['numbers']['rev_yoy'] == 10.3, out5
    json.dump({'by': {'MUFG': {'period_end': '2026-09-30', 'rev_yoy': 8.8}}}, open(os.path.join(hub, 'core', 'radar', 'verified_numbers.json'), 'w'))
    assert newer_release('MUFG', '2026-05-19', '2026-12-22', hub) == (8.8, '2026-09-30')
    assert newer_release('MUFG', '2026-11-16', '2026-12-22', hub) is None and newer_release('MUFG', '2026-05-19', '2027-04-01', hub) is None
    print('selftest ok')


if __name__ == '__main__':
    if sys.argv[1:2] == ['selftest']:
        selftest()
    else:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument('--hub', default='.')
        check_file(os.path.abspath(ap.parse_args().hub))
