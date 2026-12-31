#!/usr/bin/env python3
"""실적 레이더 3판 — 아무 회사나 같은 틀(탭 7개)로 (2026-12-15 석스님 "11월 중순 이후 발표한 회사들 다 이렇게").

숫자는 모두 원천에서 코드로 들어간다(손으로 옮기지 않음):
  공개판 R(radar/v2 radar.public.json 또는 radar/index.html) — 분기 숫자·판정·전망·준비 발언 요지·질문·이어진 회사
  seoks-ledger radar/data/numbers.json(SEC XBRL 분기) · radar/cards_api/*-<T>.json(콜마다 사실·전망, 숫자 값)
  core/radar/chains.json(사슬) · v3/web.json(AI 인프라 그물 자리) · v3/kpi.json(회사별 손질 — 브로드컴처럼 있으면 덮어씀)

공개 화면에는 답 요지·전문을 싣지 않는다(잠금 서버 /api/radar/qa·/api/radar/call/* 가 비밀번호 뒤에서 준다).

    python3 core/radar/v3/gen.py --ledger ../seoks-ledger --out radar/v3            # 11/15 이후 발표 회사 전부 + 첫 화면
    python3 core/radar/v3/gen.py --ledger ../seoks-ledger --out /tmp/v3 --only NVDA AVGO
"""
import argparse, glob, importlib.util, json, math, os, re, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))   # y1.py
import company as old  # noqa: E402  (브로드컴 손질판 — 8-K·답 요지·번역)

SINCE = '2026-11-15'
MET = {  # 콜 카드 지표 → (한국어, 영어 약어)
    'segment:data_center': ('데이터센터 매출', 'Data Center'), 'segment:cloud_infrastructure': ('클라우드 인프라 매출', 'OCI'),
    'segment:ai_semiconductor': ('AI 반도체 매출', 'AI semis'), 'capex': ('설비투자', 'CapEx'), 'rpo': ('수주 잔고', 'RPO'),
    'crpo': ('12개월 안 수주 잔고', 'cRPO'), 'ngs_arr': ('차세대 보안 반복매출', 'NGS ARR'), 'net_new_arr': ('새로 늘어난 반복매출', 'Net new ARR'),
    'fcf': ('잉여현금흐름', 'FCF'), 'ai_orders': ('AI 서버 주문', 'AI orders'), 'ai_backlog': ('AI 서버 수주 잔고', 'AI backlog'),
    'segment:ai_server': ('AI 서버 매출', 'AI server'), 'comp_sales': ('기존 점포 매출 성장', 'Comp sales'),
    'comp_sales_ex_gas_fx': ('기존 점포 매출 성장(기름값·환율 제외)', 'Comp sales ex gas/FX'), 'renewal_rate_us_ca': ('회원 갱신율(미·캐)', 'Renewal rate'),
    'traffic': ('방문 횟수 증가', 'Traffic'), 'cet1_ratio': ('보통주 자본비율', 'CET1'), 'inventory_days': ('재고일수', 'DIO'),
    'segment:quick_commerce_revenue': ('퀵커머스 매출', 'Quick commerce'), 'op_margin': ('영업이익률', 'Operating margin'),
    'op_income_growth': ('영업이익 증가율', 'Op. income growth'), 'revenue_growth_cc': ('매출 증가율(고정 환율)', 'Revenue growth cc'),
    'segment:industrial': ('산업용 비중', 'Industrial'), 'walmart_us_comp': ('월마트 미국 기존점 성장', 'Walmart US comp'),
    'agentforce_arr': ('에이전트포스 반복매출', 'Agentforce ARR'), 'backlog': ('수주 잔고', 'Backlog'), 'revenue_growth': ('매출 성장률', 'Revenue growth'),
    'opex': ('영업비용', 'OpEx'), 'net_income': ('순이익', 'Net income'), 'orders': ('수주', 'Orders'), 'purchase_commitments': ('구매 약정', 'Purchase commitments'),
    'production': ('생산량', 'Production'), 'net_investment_income': ('투자 순이익', 'NII (insurance)'), 'combined_ratio': ('합산비율', 'Combined ratio'),
    'cffo': ('영업현금흐름', 'CFFO'), 'volume_growth': ('물량 성장', 'Volume growth'), 'net_inflows': ('순유입 자금', 'Net inflows'), 'net_new_assets': ('순유입 자산', 'NNA'),
    'organic_revenue_growth': ('자체 매출 성장', 'Organic growth'), 'billed_business_growth': ('카드 결제액 성장', 'Billed business'), 'gmv': ('거래액', 'GMV'),
    'bookings': ('예약·수주', 'Bookings'), 'equities': ('주식 부문 매출', 'Equities'), 'deposits': ('예금', 'Deposits'), 'dcai': ('데이터센터·AI 매출', 'DCAI'),
    'ebitda': ('상각 전 영업이익', 'EBITDA'), 'adjusted_earnings': ('조정 이익', 'Adj. earnings'), 'cross_border_volume_yoy': ('해외 결제액 성장', 'Cross-border'),
    'broadband_net_adds': ('인터넷 순증 가입자', 'Broadband net adds'), 'nii': ('순이자이익', 'NII'), 'iphone': ('아이폰 매출', 'iPhone'),
    'unit_case_volume_growth': ('판매량 성장', 'Unit case volume'), 'networking': ('네트워킹 매출', 'Networking'), 'ai_backlog_': ('AI 수주 잔고', 'AI backlog'),
    'banking_nii': ('은행 순이자이익', 'Banking NII'), 'comp_sales_global': ('전 세계 기존점 성장', 'Global comp'), 'software_growth': ('소프트웨어 성장', 'Software growth'),
    'gross_profit_yoy': ('매출총이익 성장', 'Gross profit growth'), 'avg_loans_yoy': ('평균 대출 성장', 'Loan growth'), 'electronics': ('전자 부문 매출', 'Electronics'),
    'credit_costs': ('대손 비용', 'Credit costs'), 'distributable_earnings': ('배당 가능 이익', 'DE'), 'inflows': ('자금 유입', 'Inflows'), 'operating_ratio': ('영업비율', 'Operating ratio'),
    'core_operating_income': ('핵심 영업이익', 'Core OI'), 'aws': ('AWS 매출', 'AWS'), 'aws_revenue': ('AWS 매출', 'AWS'), 'cloud_backlog': ('클라우드 수주 잔고', 'Cloud backlog'),
    'payments_volume_yoy': ('결제액 성장', 'Payments volume'), 'deposit_growth': ('예금 성장', 'Deposit growth'), 'loan_growth': ('대출 성장', 'Loan growth'),
    'net_dollar_retention': ('기존 고객 매출 유지율', 'NDR'), 'ndr': ('기존 고객 매출 유지율', 'NDR'), 'nrr': ('기존 고객 매출 유지율', 'NRR'), 'arr': ('연 반복매출', 'ARR'),
    'cloud': ('클라우드 매출', 'Cloud'), 'cloud_revenue': ('클라우드 매출', 'Cloud'), 'fcf_margin': ('잉여현금 마진', 'FCF margin'), 'adjusted_ebitda': ('조정 EBITDA', 'Adj. EBITDA'),
    'aum': ('운용자산', 'AUM'), 'medical_care_ratio': ('의료비 비율', 'MCR'), 'ffo_per_share': ('주당 FFO', 'FFO/share'), 'fee_related_earnings': ('수수료 이익', 'FRE'), 'fre': ('수수료 이익', 'FRE'),
    'azure_growth': ('애저 성장률', 'Azure growth'), 'gpu_utilization': ('GPU 가동률', 'GPU utilization'), 'revenue_yoy': ('매출 성장률', 'Revenue YoY'),
    'revenue_growth_yoy': ('매출 성장률', 'Revenue YoY'), 'op_profit': ('영업이익', 'Operating profit'), 'ai_server': ('AI 서버 매출', 'AI server'), 'ai_orders_': ('AI 서버 주문', 'AI orders'),
    'postpaid_phone_net_adds': ('후불 휴대폰 순증', 'Postpaid net adds'), 'davinci_placements': ('다빈치 설치 대수', 'da Vinci placements'), 'ccb': ('소비자 금융 부문', 'CCB'), 'all_flash_array': ('올플래시 저장장치 매출', 'All-flash array'), 'inventory': ('재고', 'Inventory'), 'gross_margin': ('총이익률(회사 기준)', 'Non-GAAP GM'),
}
MET.update({  # 12/19 같은 지표의 다른 이름(콜마다 카드가 다르게 적음) — 정의가 같은 것만
    'ai_server_backlog': MET['ai_backlog'], 'ai_server_orders': MET['ai_orders'], 'segment:google_cloud': MET['cloud'],
    'remaining_performance_obligation': MET['rpo'], 'mcr': MET['medical_care_ratio'], 'normalized_ffo': MET['ffo_per_share'],
    'segment:walmart_u.s._comp_sales': MET['walmart_us_comp'], 'gross_profit_growth': MET['gross_profit_yoy'],
})
MET.update({  # 12/19 핵심 숫자가 2개 이하이던 회사들의 콜 지표에 한국어 이름표(2분기 이상 나온 것만)
    'segment:services': ('서비스 매출', 'Services'), 'segment:skyrizi': ('스카이리지 매출', 'Skyrizi'),
    'segment:cgm': ('연속혈당측정기 매출 성장률', 'CGM growth'), 'segment:medical_devices': ('의료기기 매출 성장률', 'Medical Devices growth'),
    'segment:semiconductor_systems': ('반도체 장비 매출', 'Semi Systems'), 'segment:repatha': ('레파타 매출', 'Repatha'),
    'segment:royalty': ('로열티 매출', 'Royalty'), 'net_card_fees_growth': ('카드 연회비 성장률', 'Net card fees growth'),
    'organic_base_fee_growth': ('기본보수 성장률(자금 순유입 기준)', 'Organic base fee growth'), 'nii_ex_markets_yoy': ('순이자이익 증가율(시장 부문 제외)', 'NII ex-Markets'),
    'segment:power_ebitda_margin': ('전력 부문 EBITDA 마진', 'Power EBITDA margin'), 'segment:electrification_equipment_backlog': ('전기화 장비 수주 잔고', 'Electrification backlog'),
    'segment:hiv': ('HIV 치료제 매출', 'HIV'), 'segment:innovative_medicine': ('제약 부문 매출', 'Innovative Medicine'),
    'gdv_growth': ('총결제금액 성장률', 'GDV growth'), 'cross_border_volume_growth': ('해외 결제 성장률', 'Cross-border growth'),
    'segment:us_comp_sales': ('미국 기존점 성장', 'US comp sales'), 'segment:keytruda': ('키트루다 매출', 'Keytruda'),
    'segment:qct_handset': ('휴대폰 칩 매출', 'QCT handset'), 'current_cloud_backlog_growth': ('클라우드 수주 잔고 성장률', 'Current cloud backlog growth'),
    'bank_loans': ('은행 대출 잔액', 'Bank loans'), 'segment:energy_gross_margin': ('에너지 부문 총이익률', 'Energy GM'),
    'fsd_paid_customers': ('FSD 유료 고객', 'FSD paid customers'), 'segment:shop_ss_noi_growth': ('시니어 주거 기존 시설 순영업이익 성장', 'SHOP SS NOI growth'),
    'rotce': ('유형자기자본이익률', 'ROTCE'), 'avg_deposits_yoy': ('평균 예금 증가율', 'Avg deposits growth'), 'volume_yoy': ('화물 물량 증가율', 'Volume growth'),
})
GUIDE_FILL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'guide_fill.json'), encoding='utf-8'))
SKIP_MET = {'revenue', 'eps', 'rollbacks', 'nim_ex_trading_qoq', 'segment:cloud_external_revenue_yoy', 'op_income'}
REL = {'customer': 'customer', 'supplier': 'supplier', 'partner': 'partner', 'competitor': 'rival', 'rival': 'rival'}


def _fixed1(v):
    """자바스크립트 toFixed(1)과 같게 — 화면(f0)과 빌드 글자가 한 글자도 안 어긋나게(12/20 정답표 두 엔진 검사 core/radar/golden)."""
    # 부동소수의 정확한 십진값으로(1.45→'1.4'), 음수가 0으로 가도 '-0.0' — 12/20 CLI 검토(아스트라·네온), golden/check.py js_fixed1과 같은 식
    from decimal import Decimal, ROUND_HALF_UP
    r = str(Decimal(abs(v)).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
    return '-' + r if v < 0 else r


def fm(v):
    """화면 스크립트 f0와 같은 규칙: 100 아래 소수가 있으면 한 자리, 아니면 .5 올림 정수(쉼표). 전엔 83.0·1,056(짝수 맞춤)으로 화면과 달랐다."""
    if v is None:
        return ''
    if 0 < abs(v) < 1:   # 1억이 안 되는 금액은 두 자리(0.73억 달러)
        return f'{v:.2f}'
    i = math.floor(v)
    n = i + 1 if v - i >= 0.5 else i   # Math.round(floor(v+0.5)는 0.49999999999999994에서 1)
    if abs(v) < 100 and n != v:
        return _fixed1(v)
    return f'{n:,}'


def r1(v):
    return None if v is None else round(v, 1)


def rk(v):
    """셈에 쓸 금액. 작은 회사는 한 자리에서 자르면 증가율과 전망 대비가 틀어진다(하트플로 0.729억이 0.7억이 됐음, 12/29)."""
    return None if v is None else round(v, 3 if abs(v) < 10 else 2 if abs(v) < 100 else 1)


def amt_eok(v, unit):
    """콜 카드 값 → 억(같은 통화)."""
    if v is None:
        return None
    u = (unit or '').upper()
    if u.endswith('_B'):
        return rk(v * 10)
    if u.endswith('_M'):
        return rk(v / 100)
    return None


def _conv(v, u):
    u = (u or '').lower()
    return v * 10000 if u == '조' else v if u == '억' else v * 10 if u in ('billion', 'bn', 'b') else v / 100 if u in ('million', 'mn', 'm') else None


def parse_eok(text):
    """'1,300억 달러 ±3%' · '638억~640억 달러'(중간값) · '2조 5,000억 달러' · '12.1~12.3 billion' → 억. 모호하면 None."""
    if not text:
        return None
    s = str(text).replace(',', '')
    s = re.sub(r'±\s*[\d.]+\s*%', '', s)
    # '25억 5000만'은 25.5억, '2조 5000억'은 25000억으로 먼저 합친다(12/29 — 만 단위를 버려 코히런트 전망 26.5억이 25억으로 나왔음)
    s = re.sub(r'(\d+)\s*억\s*(\d+(?:\.\d+)?)\s*만', lambda m: f'{int(m[1]) + float(m[2]) / 10000:g}억', s)
    s = re.sub(r'(\d+)\s*조\s*(\d+(?:\.\d+)?)\s*억', lambda m: f'{int(m[1]) * 10000 + float(m[2]):g}억', s)
    s = re.sub(r'(?<![\d.억])(\d+(?:\.\d+)?)\s*만\s*(?=달러|유로|원|엔|위안)', lambda m: f'{float(m[1]) / 10000:g}억 ', s)
    num = r'(\d+(?:\.\d+)?)'
    unit = r'(조|억|billion|bn|million|mn|B\b|M\b)'
    m = re.search(num + r'\s*' + unit + r'?\s*(?:달러|유로|원|엔|위안)?\s*(?:[~∼–]|-(?=\s*\d)|에서|to)\s*' + num + r'\s*' + unit, s, re.I)
    if m:
        u2 = m.group(4)
        u1 = m.group(2) or u2
        a, b = _conv(float(m.group(1)), u1), _conv(float(m.group(3)), u2)
        if a and b and 0.5 < a / b < 2:
            return rk((a + b) / 2)
    m = re.search(num + r'\s*조(?:\s*' + num + r'\s*억)?', s)
    if m:
        return float(m.group(1)) * 10000 + (float(m.group(2)) if m.group(2) else 0)
    m = re.search(num + r'\s*억', s)
    if m:
        return float(m.group(1))
    m = re.search(num + r'\s*(billion|bn)\b', s, re.I)
    if m:
        return float(m.group(1)) * 10
    m = re.search(num + r'\s*(million|mn)\b', s, re.I)
    if m:
        return float(m.group(1)) / 100
    return None


def parse_pct(text):
    """이익률 같은 '수준' 퍼센트만(범위는 중간값). ±폭은 떼고, %p·bp만 있는 문장(증감폭)은 None."""
    if not text:
        return None
    s = re.sub(r'±\s*[\d.]+\s*(%p|%|bps?|bp)?', '', str(text))
    if not re.search(r'\d\s*%(?!p)', s):
        return None
    m = re.search(r'(-?\d+(?:\.\d+)?)\s*%?\s*(?:[~∼–]|에서)\s*(-?\d+(?:\.\d+)?)\s*%(?!p)', s)
    if m:
        return round((float(m.group(1)) + float(m.group(2))) / 2, 2)
    m = re.search(r'(-?\d+(?:\.\d+)?)\s*%(?!p)', s)
    return float(m.group(1)) if m else None


def fq_shift(fq, k):
    fy, q = int(fq[2:6]), int(fq[-1])
    i = fy * 4 + (q - 1) + k
    return f'FY{i // 4}Q{i % 4 + 1}'


def fq_lab(fq):
    return f'{fq[4:6]}.{fq[-1]}Q'


def _d(x):
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except ValueError:
        return None


def fq_by_end(hist, fq):
    """분기 줄 끝날짜 간격으로 회계 분기를 매긴다(가운데 빠진 분기가 있어도 이름이 밀리지 않게)."""
    out, k = [None] * len(hist), 0
    for i in range(len(hist) - 1, -1, -1):
        if i < len(hist) - 1:
            a, b = _d(hist[i].get('end')), _d(hist[i + 1].get('end'))
            k += max(1, round((b - a).days / 91.3)) if a and b else 1
        out[i] = fq_shift(fq, -k)
    return out


def fq_labels(fq, n):
    fy, q = int(fq[2:6]), int(fq[-1])
    out = []
    for _ in range(n):
        out.append((f'FY{fy}Q{q}', f'{str(fy)[2:]}.{q}Q'))
        q -= 1
        if q == 0:
            q, fy = 4, fy - 1
    return out[::-1]


def next_fq(fq):
    fy, q = int(fq[2:6]), int(fq[-1])
    return f'FY{fy + 1}Q1' if q == 4 else f'FY{fy}Q{q + 1}'


CHIP = [('데이터센터', '데이터센터'), ('AI 반도체', 'AI 반도체'), ('AI', 'AI'), ('클라우드', '클라우드'), ('수주 잔고', '수주 잔고'), ('수주잔고', '수주 잔고'),
        ('잔고', '수주 잔고'), ('백로그', '수주 잔고'), ('RPO', '수주 잔고'), ('총이익률', '총이익률'), ('영업이익률', '영업이익률'), ('영업이익', '영업이익'),
        ('순이익', '순이익'), ('주당', '주당순이익'), ('EPS', '주당순이익'), ('잉여현금', '잉여현금'), ('현금흐름', '현금흐름'), ('설비투자', '설비투자'),
        ('자사주', '자사주'), ('배당', '배당'), ('가이던스', '다음 전망'), ('전망', '전망'), ('매출', '매출'), ('주문', '주문'), ('고객', '고객'), ('성장', '성장')]


def nums_in(text, k=3):
    """요지 문장 속 숫자 → [(값, 이름)] — 이름은 고정 낱말(매출·전망·수주 잔고…)만. 못 붙이면 그 숫자는 빼서 토막 글이 칩이 되지 않게."""
    out = []
    for m in re.finditer(r'(약\s*)?(-?[\d][\d,.]*\s*(?:조\s*[\d,.]*\s*)?(?:억 달러|억|달러|%p|%|배|bp))', text or ''):
        v = m.group(2).replace(' ', '').replace('억달러', '억 달러')
        if re.fullmatch(r'20\d\d', v.strip()):
            continue
        cl = re.split(r'[,.·;]\s', text[max(0, m.start() - 28):m.start()])[-1]
        lab = next((nm for kw, nm in CHIP if kw in cl), None)
        if not lab:
            continue
        if v.endswith('%') and lab not in ('성장', '총이익률', '영업이익률') and re.search(r'(늘|증가|성장|줄|감소|뛰)', text[m.end():m.end() + 10]):
            lab = lab + ' 성장'
        if v not in [o[0] for o in out]:
            out.append((('약 ' if m.group(1) else '') + v, lab))
        if len(out) >= k:
            break
    return out


WORDS = [('항상환율', '고정환율'), ('불변 통화', '고정환율'), ('불변통화', '고정환율'), ('고정 환율', '고정환율'), ('같은 일감', '같은 시장')]


def load_cards(led, t):
    return old.cards(led, t)


NAMES = {'OPENAI': '오픈AI', 'ANTHROPIC': '앤트로픽', '000660.KS': 'SK하이닉스', '005930.KS': '삼성전자', 'XAI': 'xAI', 'MSFT': '마이크로소프트',
         'GOOGL': '구글', 'AMZN': '아마존', 'META': '메타', 'TSM': 'TSMC', 'SKHY': 'SK하이닉스', '3231.TW': '위스트론', '2317.TW': '폭스콘',
         '2382.TW': '콴타', 'SSNLF': '삼성전자', 'MSFT.': '마이크로소프트'}


def josa(w, a, b):
    """받침 있으면 a(이·과·은), 없으면 b(가·와·는). 영문·숫자 끝은 b."""
    ch = (w or ' ')[-1]
    if '가' <= ch <= '힣':
        return a if (ord(ch) - 0xAC00) % 28 else b
    return a if ch in 'LMNR0136789lmnr' else b


def ko_of(R, t):
    c = R['companies'].get(t) or {}
    return c.get('ko') or NAMES.get(t) or t


NO_CALL = {'BRK-A': '버크셔 해서웨이는 분기 실적 콜(어닝콜)을 열지 않는 회사입니다 — 회사 입장은 매년 2월 주주 서한과 5월 주주총회 문답에서 나옵니다.'}
_YFB = {}
_RDEF = {}   # 회사별 매출 정의 한 줄(화면 머리 '숫자 …'에) — 12/20 정답표 NEE·TTE


def yf_fill(t, hist, pe, rv, ccy, call_date=None, rev_label=None, yf_def=False):
    """SEC 분기 줄(history)이 묵었거나 가운데가 빈 회사는 두 번째 출처(Yahoo 재무 yf_fin.json)로 그 분기만 채운다(달러 회사만).
    12/20 정답표 두 엔진 검사(core/radar/golden seq): C는 SEC companyfacts에 2026년 분기가 하나도 없고(2025-12 뒤), NEE·XOM은 2026-03 뒤가 없어
    묵은 줄 끝에 '(이번 분기)'만 붙어 그래프·1년 전 성장률이 어긋났다. SEC 줄이 있는 분기는 그대로(1순위), 채운 줄은 yf=True.
    Yahoo 마지막 분기가 콜 날짜 120일 안이면 그 분기를 이번 분기로 보고 끝 날짜(pe)만 받아 보도자료 숫자를 쓴다(정의가 달라도 두 번 넣지 않음).
    Yahoo도 콜 200일보다 묵었으면 꼬리는 채우지 않는다(가운데 빈 줄을 새로 만들지 않게)."""
    if ccy != 'USD':
        return hist, pe
    yb = YFB().get(t) or {}
    if (yb.get('ccy') or 'USD') != 'USD':
        return hist, pe
    iso = lambda v: bool(re.match(r'\d{4}-\d\d-\d\d$', str(v or '')))
    have = [h['end'] for h in hist if iso(h.get('end'))]
    near = lambda e: any(abs((dt.date.fromisoformat(e) - dt.date.fromisoformat(h)).days) <= 35 for h in have)   # 16주 분기(코스트코·펩시)는 Yahoo 끝 날짜가 3주쯤 다름
    yq = sorted([y for y in (yb.get('q') or []) if iso(y.get('end')) and y.get('revenue')], key=lambda y: y['end'])
    if not yq:
        return hist, pe
    first = have[0] if have else None
    add = [y for y in yq if (first is None or y['end'] > first) and not near(y['end']) and (not pe or not iso(pe) or y['end'] < pe)]
    if not add:
        return hist, pe
    M = 1e6   # Yahoo는 원 단위(달러), SEC 줄(history)·보도자료(rv)는 백만 달러
    cd = dt.date.fromisoformat(call_date) if iso(call_date) else None
    # 매출 정의 맞대기(12/20 정답표): 이번 분기 우리 매출(rv)과 Yahoo 같은 분기가 3% 넘게 다르면 정의가 다른 것(TTE — 보도자료 'Revenues from sales'는
    # 소비세를 뺀 값, Yahoo 'Total revenue'는 소비세 포함) → Yahoo 분기를 섞지 않는다(1년 전 성장률이 정의 차이만큼 틀어짐).
    # 이번 분기 매출을 Yahoo로 메운 회사(NEE — 총 영업수익)는 반대로 Yahoo 정의를 기준으로, SEC 부분 태그 줄을 Yahoo 값으로 바꾸고 성장률은 다시 셈.
    ycur = None
    if rv:
        ref = pe if iso(pe) else (yq[-1]['end'] if cd and 0 <= (cd - dt.date.fromisoformat(yq[-1]['end'])).days <= 120 else None)
        ycur = next((y for y in yq if ref and abs((dt.date.fromisoformat(y['end']) - dt.date.fromisoformat(ref)).days) <= 7), None)
    if ycur and abs(rv / (ycur['revenue'] / M) - 1) > 0.03:
        _RDEF[t] = f"매출 = 회사 발표 정의{('(' + rev_label + ')') if rev_label else ''} — Yahoo 분기 매출은 정의가 달라(차이 {abs(rv / (ycur['revenue'] / M) - 1) * 100:.0f}%) 그래프·성장률에 섞지 않음"
        return hist, pe
    if ycur and rev_label == 'Revenues from sales':   # 12/22: Yahoo가 소비세 뺀 값으로 바꿔 주면 차이가 0이라 위 줄을 안 타 정의 한 줄이 빠졌음(TTE, 정답표 rdef)
        _RDEF[t] = f'매출 = 회사 발표 정의({rev_label}, 소비세 제외) — 지난 분기·1년 전 성장률도 같은 정의'
    if yf_def and ycur:
        _RDEF[t] = '매출 = 총매출(Yahoo 재무 Total revenue, 이번 분기도 같은 출처) — 지난 분기·1년 전 성장률도 같은 정의로 계산'
        byend = lambda e: next((y for y in yq if abs((dt.date.fromisoformat(y['end']) - dt.date.fromisoformat(e)).days) <= 7), None)
        for h in hist:
            y = byend(h['end']) if iso(h.get('end')) else None
            if y and h.get('revenue') and abs(h['revenue'] / (y['revenue'] / M) - 1) > 0.03:
                h.update(revenue=y['revenue'] / M, yoy=None, yf=True)
        if any(x.get('yf') for x in hist):   # 바뀐 줄이 하나라도 있으면 SEC 줄은 정의가 다른 것(부분 태그) — Yahoo보다 앞선 줄은 맞대 볼 수 없어 빼고, 성장률은 같은 정의로 다시 셈
            hist[:] = [h for h in hist if not iso(h.get('end')) or h['end'] >= yq[0]['end'] or abs((dt.date.fromisoformat(h['end']) - dt.date.fromisoformat(yq[0]['end'])).days) <= 7]
            for h in hist:
                h['yoy'] = None
            have = [h['end'] for h in hist if iso(h.get('end'))]
    if cd and add[-1]['end'] > (have[-1] if have else '') and not (pe and iso(pe)) and (cd - dt.date.fromisoformat(add[-1]['end'])).days > 200:
        return hist, pe            # Yahoo도 묵었으면 채우지 않음(가운데 빈 줄을 또 만들지 않게 — HSBC)
    last_y = add[-1]['end'] if add else None
    is_cur = last_y and last_y > (have[-1] if have else '') and (
        (cd is not None and 0 <= (cd - dt.date.fromisoformat(last_y)).days <= 120) or
        (cd is None and rv and abs(rv / (add[-1]['revenue'] / M) - 1) < 0.05))
    if rv and not pe and is_cur:
        pe = add.pop()['end']     # 이번 분기 = 콜 120일 안의 Yahoo 마지막 분기(끝 날짜만), 숫자는 보도자료 — 정의가 달라도 같은 분기를 두 번 넣지 않음(TTE)
    rows = []
    for y in add:
        r = y['revenue']
        gm = y['gross_profit'] / r * 100 if y.get('gross_profit') is not None else None
        om = y['op_income'] / r * 100 if y.get('op_income') is not None else None
        rows.append({'end': y['end'], 'revenue': r / M, 'yoy': None, 'gm': gm, 'om': om, 'eps': None, 'yf': True})
    return sorted(hist + rows, key=lambda h: h['end'] if iso(h.get('end')) else '9999'), pe


def YFB():
    """core/radar/yf_fin.json 'by' — 한 번만 읽음."""
    if 'by' not in _YFB:
        p = os.path.join(HUB, 'core', 'radar', 'yf_fin.json')
        _YFB['by'] = (json.load(open(p, encoding='utf-8')).get('by') or {}) if os.path.exists(p) else {}
        # 앤트로픽: 상장 설명서(424B4) 분기 표로 Yahoo에 없는 분기를 채움(12/19 레이더 빈곳 ④ — 10-Q 전까지)
        pa = os.path.join(HUB, 'core', 'radar', 'ant_s1.json')
        if os.path.exists(pa):
            try:
                A = json.load(open(pa, encoding='utf-8'))
                y = _YFB['by'].setdefault(A.get('ticker') or 'ANT', {'ccy': A.get('ccy') or 'USD', 'q': []})
                have = {x.get('end'): x for x in y.setdefault('q', [])}
                for x in A.get('q') or []:
                    r, o = x['revenue_m'] * 1e6, x['op_income_m'] * 1e6
                    z = have.get(x['end'])
                    if z is None:
                        y['q'].append({'end': x['end'], 'revenue': r, 'op_income': o})
                    else:
                        z.setdefault('revenue', r)
                        if z.get('op_income') is None:
                            z['op_income'] = o
            except Exception:
                pass
    return _YFB['by']


def build(t, R, led, chains, web, K, XALL=None, EST=None):
    C = R['companies'][t]
    n = C.get('numbers') or {}
    kdef = K['companies'].get(t, {})
    ccy = n.get('rev_ccy') or 'USD'
    U = '억 달러' if ccy == 'USD' else ('억 원' if ccy == 'KRW' else f'억({ccy})')
    if XALL is None:
        XALL = json.load(open(old.numbers_path(led), encoding='utf-8'))
    xq = [q for q in ((XALL.get(t) or {}).get('quarters') or []) if q.get('end')]
    xmap = {q['end']: q for q in xq}
    cs = load_cards(led, t)
    # ── 분기 줄(최대 9) ──
    hist = [h for h in (C.get('history') or []) if h.get('end')]
    pe = C.get('period_end')
    rv = n.get('revenue')
    hist, pe = yf_fill(t, hist, pe, rv, ccy, C.get('call_date'), n.get('rev_label'), (n.get('fill') or {}).get('revenue') == 'Yahoo 재무')
    yf_def = t in _RDEF and (n.get('fill') or {}).get('revenue') == 'Yahoo 재무'
    last = hist[-1] if hist else None
    if pe:
        missing = not last or last['end'] < pe
    elif last and rv and last.get('revenue'):
        missing = abs(rv / last['revenue'] - 1) > 0.005
    else:
        missing = not hist
    if rv and missing and (ccy == 'USD' or not hist):
        yoy = n.get('rev_yoy')
        if yf_def:   # Yahoo 정의로 맞춘 회사는 1년 전 같은 정의 분기로 다시 셈(TOP100 표 성장률은 다른 기준 — NEE +15.8%) — 반올림 전 값으로(coverage.py 넘김 값과 같게)
            ya = next((h for h in hist if pe and re.match(r'\d{4}-\d\d-\d\d$', str(h.get('end') or '')) and re.match(r'\d{4}-\d\d-\d\d$', pe)
                       and 350 <= (dt.date.fromisoformat(pe) - dt.date.fromisoformat(h['end'])).days <= 380 and h.get('revenue')), None)
            yoy = round(100 * (rv / ya['revenue'] - 1), 1) if ya else None
        hist.append({'end': pe or '(이번 분기)', 'revenue': rv, 'yoy': yoy, 'gm': n.get('gm'), 'om': n.get('op_margin'),
                     'eps': n.get('eps_gaap') if n.get('eps_gaap') is not None else n.get('eps'), 'cur': True})
    hist = hist[-9:]
    fqs = fq_by_end(hist, C['fq']) if hist else []
    nn = lambda v, k=1e8: None if v is None else rk(v / k)
    Q = []
    for h, fq in zip(hist, fqs):
        x = xmap.get(h['end'], {})
        if x.get('capex') is None and ccy == 'USD':   # SEC 표에 설비투자가 없으면 두 번째 출처(Yahoo 재무) 같은 분기(끝난 날 ±7일) — 12/19
            yx = next((y for y in ((YFB().get(t) or {}).get('q') or []) if y.get('end') and abs((dt.date.fromisoformat(y['end']) - dt.date.fromisoformat(h['end'])).days) <= 7), None) if re.match(r'\d{4}-\d\d-\d\d$', h['end']) else None
            if yx and yx.get('capex') is not None and ((YFB().get(t) or {}).get('ccy') or 'USD') == 'USD':
                x = dict(x, capex=yx['capex'], _yf=True)
        q = {'fq': fq, 'lab': fq_lab(fq), 'end': h['end'], 'rev': nn(h.get('revenue'), 100), 'yoy': r1(h.get('yoy')),
             'gm': r1(h.get('gm')), 'om': r1(h.get('om')), 'eps': h.get('eps'),
             'ocf': nn(x.get('op_cash')), 'capex': nn(x.get('capex')), 'inv': nn(x.get('inventory')), 'ar': nn(x.get('receivables')),
             'rpo': nn(x.get('rpo')) if x.get('rpo') else None, 'ni': nn(x.get('net_income')), 'rnd': nn(x.get('rnd')), 'yfc': bool(x.get('_yf')),
             'yfq': bool(h.get('yf'))}
        # '100달러를 팔면' 그림: 연구개발, 법인세, 순이익이 매출 100달러 가운데 몇 달러인가(12/29 석스님). 세전 이익과 맞지 않으면 싣지 않는다
        xr, tx, na, pt = x.get('revenue'), x.get('income_tax'), x.get('net_any'), x.get('pretax')
        if xr and h.get('revenue') and abs(xr / 1e6 / h['revenue'] - 1) < .005 and tx is not None and na is not None and (pt is None or abs(pt - tx - na) < .03 * xr):
            q.update(tx=round(tx / xr * 100, 2), np=round(na / xr * 100, 2), rdp=round(x['rnd'] / xr * 100, 2) if x.get('rnd') else None)
        Q.append(q)
    fix_split_eps(Q)
    byfq = {q['fq']: q for q in Q}
    for q in Q:   # 1년 전 성장률이 비면 같은 분기 1년 전(이름으로 찾음)에서
        pq = byfq.get(fq_shift(q['fq'], -4))
        if q['yoy'] is None and pq and pq.get('rev') and q.get('rev') is not None:
            q['yoy'] = r1((q['rev'] / pq['rev'] - 1) * 100)
    if Q:  # 이번 분기 XBRL이 아직이면 보도자료 숫자
        if Q[-1]['capex'] is None and n.get('capex') is not None:
            Q[-1]['capex'] = r1(n['capex'] / 100)
        if Q[-1]['rpo'] is None and n.get('rpo'):
            Q[-1]['rpo'] = r1(n['rpo'] / 100)
    for q in Q:   # 파생값은 보충이 다 끝난 뒤에
        if q['ocf'] is not None and q['capex'] is not None:
            q['fcf'] = round(q['ocf'] - q['capex'], 2) if abs(q['ocf']) < 10 else r1(q['ocf'] - q['capex'])   # 작은 회사는 한 자리로 자르면 영업현금보다 커 보인다
    cur = Q[-1] if Q else {}
    if cur and cur['fq'] != C['fq']:
        cur = {}
    ago = lambda q, k=4: byfq.get(fq_shift(q['fq'], -k)) if q else None
    pcur = ago(cur)
    nfq = next_fq(C['fq'])
    # ── 콜 카드 숫자 ──
    num, gd = {}, {}
    for c in cs:
        for f in c['facts']:
            key = (f.get('metric'), f.get('period'))
            if f.get('kind') == 'num' and f.get('period') and f.get('value') is not None:
                num.setdefault(key, []).append((c['call_date'], f['value'], f.get('unit'), f.get('ko')))
            if f.get('kind') == 'guide' and f.get('period'):
                gd.setdefault(key, []).append((c['call_date'], f.get('value'), f.get('unit'), f.get('ko')))
    for f in GUIDE_FILL.get(t) or []:   # 카드에 빠진 매출 전망(core/radar/guide_fill.json)
        if not gd.get((f['metric'], f['period'])):
            gd[(f['metric'], f['period'])] = [(f['call_date'], f['value'], f['unit'], '')]
    for v in list(num.values()) + list(gd.values()):
        v.sort(key=lambda x: x[0] or '')   # 늘 콜 날짜 순 — v[-1]이 가장 최근 콜

    def guide_eok(m, p, before=None):
        v = [x for x in gd.get((m, p)) or [] if not before or (x[0] or '') < before]
        if not v:
            return None
        c, val, u, ko = v[-1]
        uc = (u or '').upper().rsplit('_', 1)[0]
        if val is not None and (u or '').upper().endswith(('_B', '_M')) and uc not in (ccy, 'USD' if ccy == 'USD' else ccy):
            return None   # 통화가 다른 전망은 비교하지 않음
        if m == 'revenue' and re.search(r'제품|부문|세그먼트|product|segment|구독', ko or '', re.I):
            return None   # 전체 매출이 아닌 전망(예: 제품 매출)은 전체 매출과 견주지 않음
        return amt_eok(val, u) if val is not None and (u or '').upper().endswith(('_B', '_M')) else parse_eok(ko)

    def guide_pct(m, p):
        v = gd.get((m, p))
        if not v:
            return None
        c, val, u, ko = v[-1]
        if val is not None and (u or '') in ('%', 'pct', ''):
            return val if 1 < abs(val) <= 100 else (val * 100 if 0 < abs(val) <= 1 else None)
        return parse_pct(ko)
    sane = lambda g: g if g and cur.get('rev') and 0.6 <= g / cur['rev'] <= 1.6 else None   # 연간 전망이 분기 칸에 들어오는 것 막기
    g_next, g_est = sane(guide_eok('revenue', nfq)), False
    if g_next is None:
        for g in C.get('guide') or []:
            it = g.get('item', '')
            if ('매출' in it and not re.search(r'성장|연간|동일|비교|기존점|제품|부문|세그먼트', it)
                    and re.search(rf'{int(nfq[-1])}\s*분기', it) and (nfq[2:6] in it or not re.search(r'FY\s?\d{4}|20\d\d', it))):
                g_next = sane(parse_eok(g.get('value')))
                if g_next:
                    break
    if g_next is None and n.get('guide_next_vs_actual') is not None and cur.get('rev'):
        g_next, g_est = sane(rk(cur['rev'] * (1 + n['guide_next_vs_actual'] / 100))), True
    g_this = sane(guide_eok('revenue', C['fq'], before=C.get('call_date')))
    est = (EST or {}).get(t)
    gm_next = guide_pct('gross_margin', nfq)
    gm_ng = (num.get(('gross_margin', C['fq'])) or [[None, None]])[-1][1]
    beat = r1((cur['rev'] / g_this - 1) * 100) if g_this and cur.get('rev') else n.get('beat_vs_guide')   # 3줄·카드가 같은 값을 쓴다
    eps_g = n.get('eps_gaap') if n.get('eps_gaap') is not None else n.get('eps')
    eps_a = n.get('eps_adj')
    eps_u = n.get('eps_ccy') or 'USD'
    surp = lambda a_, e_: r1((a_ / e_ - 1) * 100) if a_ is not None and e_ not in (None, 0) and e_ > 0 else None
    # ── 1. 예상과 비교(핵심만, 빈칸 없이) ──
    res = []
    if cur.get('rev') is not None:
        cmp = []
        if est and est.get('rev') and est.get('rev_e') and ccy == 'USD' and abs(est['rev'] / 1e8 / cur['rev'] - 1) <= 0.01:   # 같은 매출 정의일 때만
            cmp.append({'lab': '시장 예상', 'v': f"{fm(est['rev_e'] / 1e8)}", 'd': r1((cur['rev'] / (est['rev_e'] / 1e8) - 1) * 100), 'u': '%'})
        if beat is not None:
            cmp.append({'lab': '회사 전망', 'v': f"{fm(g_this)}" if g_this else '', 'd': beat, 'u': '%'})
        if cur.get('yoy') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{fm(pcur['rev'])}" if pcur and pcur.get('rev') else '', 'd': cur['yoy'], 'u': '%'})
        res.append({'k': 'rev', 'name': '매출', 'en': 'Revenue', 'v': f"{fm(cur['rev'])}", 'u': U, 'cmp': cmp, 'q': cur['lab']})
    if cur.get('gm') is not None:
        cmp = []
        if pcur and pcur.get('gm') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{pcur['gm']:.1f}%", 'd': r1(cur['gm'] - pcur['gm']), 'u': '%p'})
        elif n.get('gm_chg_bp') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{cur['gm'] - n['gm_chg_bp'] / 100:.1f}%", 'd': r1(n['gm_chg_bp'] / 100), 'u': '%p'})
        if gm_next is not None and gm_ng is not None:
            cmp.append({'lab': '회사 기준 GM 이번 → 다음 분기 전망', 'v': f"{gm_ng:.1f}% → {gm_next:g}%", 'd': r1(gm_next - gm_ng), 'u': '%p', 'em': True})
        res.append({'k': 'gm', 'name': '총이익률', 'en': 'Gross margin · GAAP', 'v': f"{cur['gm']:.1f}", 'u': '%', 'cmp': cmp, 'q': cur['lab']})
    if cur.get('om') is not None:
        cmp = []
        if pcur and pcur.get('om') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{pcur['om']:.1f}%", 'd': r1(cur['om'] - pcur['om']), 'u': '%p'})
        res.append({'k': 'om', 'name': '영업이익률', 'en': 'Operating margin · GAAP', 'v': f"{cur['om']:.1f}", 'u': '%', 'cmp': cmp, 'q': cur['lab']})
    eps = eps_a if eps_a is not None else eps_g
    if eps is not None:
        cmp = []
        if est and est.get('eps_e') and est.get('eps') is not None and abs(est['eps'] - eps) <= max(0.02, abs(eps) * 0.02) and eps_u == 'USD':
            cmp.append({'lab': '시장 예상', 'v': f"${est['eps_e']:.2f}", 'd': surp(eps, est['eps_e']), 'u': '%'})
        if eps_a is not None and eps_g is not None:
            cmp.append({'lab': '회계 기준(GAAP)', 'v': f"${eps_g:.2f}", 'gaap': True})
        if pcur and pcur.get('eps') is not None and eps_g is not None and eps_u == 'USD':
            cmp.append({'lab': '1년 전(GAAP)', 'v': f"${pcur['eps']:.2f}", 'd': r1((eps_g / pcur['eps'] - 1) * 100) if pcur['eps'] > 0 and eps_g > 0 else None, 'u': '%'})
        res.append({'k': 'eps', 'name': '주당순이익', 'en': 'Adj. EPS · 회사 기준' if eps_a is not None else 'EPS · GAAP', 'v': f"{eps:.2f}", 'u': '$' if eps_u == 'USD' else eps_u, 'cmp': cmp, 'q': cur.get('lab', '')})
    if g_next and cur.get('rev'):
        res.append({'k': 'gnext', 'name': '다음 분기 매출 전망' + (' (성장률로 환산)' if g_est else ''), 'en': f'{fq_lab(nfq)} revenue guide', 'v': f"{fm(g_next)}", 'u': U,
                    'cmp': [{'lab': '이번 분기보다', 'd': r1((g_next / cur['rev'] - 1) * 100), 'u': '%'}] + ([{'lab': '지난 콜 때보다', 'v': {'raise': '올림', 'cut': '내림', 'keep': '유지'}.get(n.get('guide_dir'), n.get('guide_dir'))}] if n.get('guide_dir') else [])
})
    # ── 회사마다 다른 핵심 숫자(차트) ──
    kp = []
    if g_next and Q and cur.get('rev'):
        ser = [[q['lab'], q['rev']] for q in Q[-4:] if q.get('rev') is not None] + [[f'{fq_lab(nfq)} 전망', g_next]]
        kp.append({'id': 'g', 'name': '매출과 다음 분기 전망', 'en': 'Revenue guide', 'v': f"{fm(g_next)}", 'u': U, 'ser': ser, 'dash_last': True,
                   'sub': f"이번 분기 {fm(cur['rev'])} → 전망 {fm(g_next)} ({(g_next / cur['rev'] - 1) * 100:+.1f}%)"})
    met = {}
    for (m, p_), v in num.items():
        if m in SKIP_MET or m is None or not re.match(r'FY\d{4}Q\d$', p_ or ''):
            continue
        met.setdefault(m, {})[p_] = v[-1]
    # 이번 분기 값이 콜 카드에 없으면 당일 보도자료(digest/calls/live/…/press.json, 코드가 뽑은 표)에서 채운다 — 12/18 마이크론 회사 기준 GM
    pk = press_key(led, t, C.get('call_date'))
    for m_, k_ in (('gross_margin', 'gross_margin_pct'), ('operating_margin', 'op_margin_pct')):
        pv = (pk.get(k_) or {}) if isinstance(pk.get(k_), dict) else {}
        if m_ in met and C['fq'] not in met[m_] and pv.get('non_gaap') is not None:
            u_ = next(iter({(x[2] or '') for x in met[m_].values()}), '%')
            if u_ == '%':
                met[m_][C['fq']] = (C.get('call_date'), pv['non_gaap'], '%')
    def met_name(m):
        mk = m.lower().replace(' ', '_')
        mk2 = mk.replace('segment:', '')
        return MET.get(mk) or MET.get(mk2) or MET.get(mk2 + '_') or MET.get(m)
    # 같은 지표가 콜마다 다른 이름(예: 'AI backlog' ↔ 'AI server backlog')으로 적혀도 한 줄로 — 12/19 '이번 분기 숫자 안 나옴' 오판 27곳
    mg = {}
    for m, per in met.items():
        got = met_name(m)
        if not got:
            continue   # 한국어 이름이 없는 지표는 영어 원문을 그대로 내보내지 않는다(이름표를 MET에 더하면 나타남)
        g_ = mg.setdefault(tuple(got), {})
        for p_, x in per.items():
            if p_ not in g_ or (x[0] or '') > (g_[p_][0] or ''):
                g_[p_] = x
    late = []   # 이번 분기 값이 없는 지표는 SEC 분기 표(설비투자·재고 등) 다음 자리로 — 12/19 '부족한 거 다 채워'
    for got, per in mg.items():   # 콜에서 안 나온 이번 분기 순이익·잉여현금흐름은 SEC XBRL 분기 표(Q)로
        qk = {'Net income': 'ni', 'FCF': 'fcf'}.get(got[1])
        if qk and C['fq'] not in per and cur.get(qk) is not None and ccy == 'USD' and all((x[2] or '').upper() in ('USD_B', 'USD_M') for x in per.values()):
            per[C['fq']] = (C.get('call_date'), cur[qk] / 10, 'USD_B')
    for got, per in sorted(mg.items(), key=lambda kv: (-(C['fq'] in kv[1]), -len(kv[1]))):
        if len(per) < 2 or len(kp) + len(late) >= 6:
            continue
        nm, en = got
        units = {(x[2] or '') for x in per.values()}
        money = all(u.upper().endswith(('_B', '_M')) for u in units)
        if not money and len({u for u in units}) > 1:
            continue   # 금액·비율이 섞인 지표는 그리지 않음
        if money and len({u.upper().rsplit('_', 1)[0] for u in units}) > 1:
            continue   # 통화가 섞임
        ser = [[fq_lab(p_), amt_eok(per[p_][1], per[p_][2]) if money else per[p_][1]] for p_ in sorted(per)]
        # 콜에서 말한 어림값(1,970)이 공시의 같은 값(1,967)이면 공시 값과 긴 흐름을 쓴다 — 한 회사가 화면마다 다른 숫자를 내지 않게
        x_ = {'수주 잔고': 'rpo', '잉여현금흐름': 'fcf'}.get(nm) if money and ccy == 'USD' else None
        sec = [[q['lab'], q[x_]] for q in Q if q.get(x_) is not None] if x_ else []
        if len(sec) >= 3 and all(abs(dict(sec).get(l_, 1e9) - v_) <= max(abs(v_) * .015, .6) for l_, v_ in ser):
            kp.append({'id': 'm' + str(len(kp) + len(late)), 'name': nm, 'en': en, 'v': fm(sec[-1][1]), 'u': U, 'ser': sec[-6:], 'sub': f"{sec[-1][0]} 값 · SEC 공시", 'src': 'SEC 공시', 'stale': False})
            continue
        if all(not v_ for _, v_ in ser):
            continue
        u0 = next(iter(units))
        uu = U if money else ('%' if u0 == '%' else u0)
        last = ser[-1][1]
        lastp = sorted(per)[-1]
        (kp if lastp == C['fq'] else late).append({'id': 'm' + str(len(kp) + len(late)), 'name': nm, 'en': en, 'v': f"{fm(last)}" if money else f"{last:g}", 'u': uu, 'ser': ser,
                   'sub': f"{fq_lab(lastp)} 어닝콜({str(per[lastp][0] or '').replace('-', '.')})".replace('()', '') + ('' if lastp == C['fq'] else ' · 이번 분기 수치는 콜에서 언급되지 않음'), 'src': '어닝콜(회사 발표 숫자)', 'stale': lastp != C['fq']})
    for key, nm, en in (('rpo', '수주 잔고', 'RPO'), ('capex', '설비투자', 'CapEx'), ('inv', '재고', 'Inventory'), ('ocf', '영업현금흐름', 'OCF')):
        if len(kp) >= 4:
            break
        if any(k.get('en') == en for k in kp):
            continue
        ser = [[q['lab'], q[key]] for q in Q if q.get(key) is not None]
        if len(ser) >= 3 and ser[-1][1] and abs(ser[-1][1]) >= 0.5:
            lq = next(q for q in Q if q['lab'] == ser[-1][0])
            pq = ago(lq)
            kp.append({'id': key, 'name': nm, 'en': en, 'v': f"{fm(ser[-1][1])}", 'u': U, 'ser': ser[-6:],
                       'sub': f"{ser[-1][0]} 기준" + (f" · 1년 전 {fm(pq[key])}" if pq and pq.get(key) is not None else ''), 'src': 'SEC XBRL' + (' · 빈 분기는 Yahoo 재무' if (key == 'capex' and any(q.get('yfc') for q in Q)) or any(q.get('yfq') for q in Q) else '')})
    dup = [k for k in kp if k['name'] == '수주 잔고']                # 회사가 말한 전체 잔고와 공시의 남은 계약은 다른 숫자다
    for k in dup:
        if len(dup) > 1 and k['id'] == 'rpo':
            k['name'], k['sub'] = '남은 계약', '계약 기간이 1년 넘는 것만, ' + k['sub']   # 공시는 처음 계약 기간이 1년을 넘는 것만 센다(CAT 10-Q)
    for k_ in late:
        if len(kp) < 4:
            kp.append(k_)
    # ── 3줄 ──
    kt, ktx = [], set()
    if cur.get('rev') is not None:
        sp = ''
        py = ago(cur, 1)
        if py and py.get('yoy') is not None and cur.get('yoy') is not None:
            d = cur['yoy'] - py['yoy']
            sp = f"(지난 분기 {py['yoy']:+.1f}%보다 {'빨라짐' if d > 0 else '느려짐'})" if abs(d) > 0.5 else f"(지난 분기 {py['yoy']:+.1f}%와 비슷)"
        bt = f" 회사 전망보다 {beat:+.1f}%." if beat is not None else ''
        kt.append(f"매출 {fm(cur['rev'])}{U}" + (f", 1년 전보다 {cur['yoy']:+.1f}%{sp}." if cur.get('yoy') is not None else '.') + bt)
    if g_next and cur.get('rev'):
        kt.append(f"다음 분기({fq_lab(nfq)}) 매출 전망 {fm(g_next)}{U}({(g_next / cur['rev'] - 1) * 100:+.1f}%)." + (f" {n['fy_change']}." if n.get('fy_change') else ''))
    elif C.get('claims'):
        ktx.add(len(kt))
        kt.append(C['claims'][0].get('text', ''))
    v = C.get('verdict') or {}
    w = (C.get('warnings') or [None])[0]
    tail = f"볼 것: {w}" if w else (v.get('note') or '')
    if tail:
        ktx.add(len(kt))
        kt.append(tail.rstrip('.') + '.')
    # ── 시그널(어떤 상황이면 켜지나) ──
    sig = []

    def S(t_, now, on, near):
        sig.append({'t': t_, 'now': now, 'st': 'on' if on else 'near' if near else 'off'})
    py = ago(cur, 1)
    if py and py.get('yoy') is not None and cur.get('yoy') is not None:
        d = cur['yoy'] - py['yoy']
        S('매출 성장률이 지난 분기보다 5%p 넘게 느려지면', f"{py['yoy']:+.1f}% → {cur['yoy']:+.1f}%", d <= -5, d <= -2.5)
    if pcur and pcur.get('gm') is not None and cur.get('gm') is not None:
        d = cur['gm'] - pcur['gm']
        S('총이익률이 1년 전보다 1%p 넘게 내려가면', f"{d:+.1f}%p", d <= -1, d <= -0.5)
    if gm_next is not None and gm_ng is not None:
        S('회사가 다음 분기 총이익률 전망을 지금보다 낮게 제시하면', f"{gm_ng:.1f}% → 약 {gm_next:g}%", gm_next < gm_ng - 0.3, gm_next < gm_ng + 0.3)

    def gy(key):   # 1년 전 대비(XBRL, 같은 분기끼리) — 없으면 레이더 값
        lq = next((q for q in reversed(Q) if q.get(key) is not None), None)
        pq = ago(lq) if lq else None
        if lq and pq and pq.get(key):
            return r1((lq[key] / pq[key] - 1) * 100), lq
        return n.get({'inv': 'inv_yoy', 'ar': 'ar_yoy'}[key]), None
    for key, nm in (('ar', '매출채권'), ('inv', '재고')):
        gv, lq = gy(key)
        ry = (lq or {}).get('yoy') if lq else cur.get('yoy')
        if gv is not None and ry is not None:
            d = ((100 + gv) / (100 + ry) - 1) * 100 if ry > -100 else gv - ry     # 늘어난 뒤 크기로 견줌
            S(f'{nm}{josa(nm, "을", "를")} 매출로 나눈 값이 1년 전보다 20% 넘게 커지면', f"{d:+.1f}%" + (f" ({lq['lab']})" if lq and lq['fq'] != C['fq'] else ''), d >= 20, d >= 10)
    if n.get('guide_dir'):
        S('회사가 다음 분기 전망을 낮추면', {'raise': '올림', 'cut': '내림', 'keep': '유지'}.get(n['guide_dir'], n['guide_dir']), n['guide_dir'] == 'cut', n['guide_dir'] == 'keep')
    if kdef.get('signals') and kdef.get('fq', C['fq']) == C['fq']:
        sig = kdef['signals'] + sig
    sig.sort(key=lambda s_: {'on': 0, 'near': 1, 'off': 2}[s_['st']])
    # ── 약속(회사 전망 → 실제) ──
    kept = []
    for (m, p), v in sorted(gd.items(), key=lambda x: x[0][1] or ''):
        if m not in ('revenue', 'gross_margin') or not re.match(r'FY\d{4}Q\d$', p or ''):
            continue
        q = next((q for q in Q if q['fq'] == p), None)
        if m == 'revenue':
            g = guide_eok(m, p)
            a_ = q.get('rev') if q else None
            if g and a_:
                kept.append({'item': '매출', 'fq': p, 'guide': rk(g), 'actual': rk(a_), 'diff': round((a_ / g - 1) * 100, 2), 'unit': '%', 'ok': a_ >= g * 0.995})
        else:
            g = guide_pct(m, p)
            a_ = (num.get((m, p)) or [[None, None]])[-1][1]
            if g is not None and a_ is not None:
                kept.append({'item': '총이익률(회사 기준)', 'fq': p, 'guide': g, 'actual': a_, 'diff': r1(a_ - g), 'unit': '%p', 'ok': a_ >= g - 0.05})
    # ── 전망 움직임 ──
    gmove = []
    for g in C.get('guide') or []:
        lad = g.get('ladder') or {}
        gmove.append({'item': g.get('item'), 'now': g.get('value'), 'prev': lad.get('prev'), 'dir': g.get('vs_prev') or ('새 전망' if not lad else '')})
    # ── 어닝콜 ──
    def fx(s):
        # 억 단위 어림 고침(unit_fix·sanity_fix)은 12/23에 뺐다 — 맞는 금액 280여 곳을 10분의 1로 바꾸고 있었다.
        # 이제 v2_build.check_amounts가 콜 영어 원문과 맞대 고친 글이 들어온다(core/radar/amounts.py).
        t2 = s or ''
        for a_, b_ in WORDS:
            t2 = t2.replace(a_, b_)
        return t2
    prep = []
    for p in C.get('prepared') or []:
        ko = fx(p.get('ko'))
        if p.get('by') and ko.startswith(p['by']):
            ko = re.sub(r'^\S+\([^)]*\)\s*(은|는|이|가)\s*', '', ko)
        prep.append({'title': fx(p.get('topic')), 'by': p.get('by'), 'line': ko, 'nums': nums_in(ko)})
    deep = C.get('deep') or {}
    tmap = {nn: tp['t'] for tp in deep.get('topics', []) for nn in tp.get('n', [])}
    tone = {tp['t']: tp.get('tone') for tp in deep.get('topics', [])}
    dodge = {d['n']: d for d in deep.get('dodged', [])}
    qs = {}
    for q in C.get('qs') or []:
        if is_host(q):
            continue
        e = qs.get(q['n'])
        if e:
            e['q'] += ' ' + (q.get('q_ko') or '')
            continue
        tp = tmap.get(q['n']) or q.get('topic') or '그 밖'
        qs[q['n']] = {'n': q['n'], 'topic': tp, 'tone': tone.get(tp, ''), 'who': ' · '.join(x for x in (old.asker_name(q.get('asker')), q.get('firm')) if x),
                      'q': q.get('q_ko') or '', 'dodged': q['n'] in dodge, 'why': (dodge.get(q['n']) or {}).get('why')}
    qs = list(qs.values()) if any(q['q'] for q in qs.values()) else []      # 번호만 있고 물은 내용이 아직 없으면 탭을 만들지 않는다
    # ── 선: 이어진 회사 ──
    links = []
    seen = set()
    for L in kdef.get('links', []):
        seen.add(L['t'])
        links.append(dict(L))
    for L in C.get('links') or []:
        tk = L.get('ticker')
        if not tk or tk in seen or tk == t:
            continue
        seen.add(tk)
        kd = REL.get(L.get('rel'), 'partner')
        sure = L.get('conf') == 'confirmed'
        proof = '양쪽 회사가 콜에서 말함' if L.get('both') else '사업보고서(10-K)에 적힘' if L.get('src') == '10-K' or '10-K' in (L.get('line') or '') else '한쪽 회사가 콜에서 말함'
        name = '지분 관계' if L.get('rel') == 'stake' else {'customer': '사 주는 고객', 'supplier': '사 오는 곳', 'partner': '협력사', 'rival': '경쟁사'}[kd]
        links.append({'t': tk, 'ko': ko_of(R, tk), 'kind': kd, 'rel': L.get('ko') or f'{name} · {proof}', 'why': L.get('line', ''), 'say_ko': L.get('ko'), 'at': L.get('at'), 'by': L.get('src'),
                      'src': proof, 'w': 2 if sure else 1.4})
    ch = next((c for c in chains['chains'] if c['id'] == C.get('chain')), None)
    if ch and len(links) < 8:   # 같은 마디 = 같은 일감 경쟁(자동)
        for st in ch['steps']:
            for nd in st['nodes']:
                if nd['id'] == C.get('node'):
                    for tk in nd.get('tickers', []):
                        if tk != t and tk not in seen and tk in R['companies'] and len(links) < 10:
                            seen.add(tk)
                            links.append({'t': tk, 'ko': ko_of(R, tk), 'kind': 'rival', 'rel': f"같은 마디({nd['name']})", 'why': f"업종 지도 '{ch['name']}'에서 같은 자리({nd['name']}) — {nd.get('role', '')}",
                                          'src': '업종 지도(자동)', 'w': 1})
    for L in links:
        c2 = R['companies'].get(L['t']) or {}
        n2 = c2.get('numbers') or {}
        ok = c2.get('status') == 'reported'
        L.update(ko=L.get('ko') or c2.get('ko') or L['t'], yoy=n2.get('rev_yoy') if ok else None, fq=c2.get('fq') if ok else None,
                 state=(c2.get('signal') or {}).get('state') if ok else None, say=(c2.get('signal') or {}).get('say') if ok else None,
                 tight=(c2.get('signal') or {}).get('short_supply') if ok else None, d1x=(c2.get('reaction') or {}).get('d1_excess') if ok else None,
                 call_date=c2.get('call_date') if ok else None, page=False)   # page는 다 만든 뒤 성공한 회사로 채움
    after = [L for L in links if (L.get('call_date') or '') > (C.get('call_date') or '9999')]
    def nm(ks):
        xs = [L['ko'] for L in links if L['kind'] in ks]
        return '·'.join(xs[:4]) + (f" 등 {len(xs)}곳" if len(xs) > 4 else '')
    acc = [L for L in links if L.get('state') == 'accel']
    tight = [L for L in links if L.get('tight')]
    ko0 = C.get('ko') or t
    if kdef.get('line1') and kdef.get('fq', C['fq']) == C['fq']:
        line1 = kdef['line1']
    else:
        parts = []
        if nm(('customer',)):
            parts.append(f"{ko0} 제품을 사 주는 고객은 {nm(('customer',))}")
        if nm(('supplier',)):
            parts.append(f"{ko0}{josa(ko0, '이', '가')} 사 오는 곳은 {nm(('supplier',))}")
        fight = [L['ko'] for L in links if L['kind'] == 'rival' and L.get('src') != '업종 지도(자동)']
        if fight:
            parts.append(f"같은 시장에서 {'·'.join(fight[:4])}{josa(fight[:4][-1], '과', '와')} 겨룬다")
        peers = [L['ko'] for L in links if L.get('src') == '업종 지도(자동)']
        if peers:
            parts.append(f"같은 업종 회사는 {'·'.join(peers[:4])}" + (f" 등 {len(peers)}곳" if len(peers) > 4 else ''))
        rep = [L for L in links if L.get('yoy') is not None]
        bits = ([f"{len(acc)}곳은 성장이 빨라지는 중"] if acc else []) + ([f"{len(tight)}곳은 공급이 부족하다고 말했다"] if tight else [])
        tail = f" 숫자가 나온 {len(rep)}곳 가운데 {('이고, ' if len(bits) > 1 and not tight else ', ').join(bits)}{'' if tight else '이다'}." if rep and bits else ''
        line1 = (', '.join(parts) + '.' if parts else '') + tail
    reads = list(kdef.get('reads') or []) if kdef.get('fq', C['fq']) == C['fq'] else []
    if not reads:
        cust = [L for L in links if L['kind'] == 'customer']
        sup = [L for L in links if L['kind'] == 'supplier' and L.get('yoy') is not None]
        riv = [L for L in links if L['kind'] == 'rival' and L.get('yoy') is not None]
        if cust:
            reads.append(['고객 쪽', f"고객 {len(cust)}곳 — " + ', '.join(f"{L['ko']} {L['yoy']:+.0f}%" if L.get('yoy') is not None else L['ko'] for L in cust[:4]) + (' 등' if len(cust) > 4 else '') + '. 고객 성장이 꺾이면 이 회사 주문도 따라 꺾인다.'])
        if sup:
            reads.append(['공급 쪽', f"사 오는 곳 {len(sup)}곳 매출 " + ' · '.join(f"{L['ko']} {L['yoy']:+.0f}%" for L in sup[:4]) + (' 등' if len(sup) > 4 else '') + (f" — {len([L for L in sup if L.get('tight')])}곳은 공급이 부족하다고 말했다." if any(L.get('tight') for L in sup) else '.')])
        if riv and cur.get('yoy') is not None:
            faster = [L for L in riv if L['yoy'] > cur['yoy']]
            reads.append(['경쟁 쪽', f"같은 시장 {len(riv)}곳 중 {len(faster)}곳의 성장률이 {ko0}({cur['yoy']:+.0f}%)보다 높다" + (f": {', '.join(L['ko'] for L in faster)}." if faster else '.')])
        if after:
            reads.append(['그 뒤 발표', f"{ko0} 발표 뒤에 {', '.join(L['ko'] for L in after[:5])}{' 등' if len(after) > 5 else ''}{josa(after[min(4, len(after) - 1)]['ko'], '이', '가')} 실적을 냈다. 연결도에도 그 숫자를 반영했다."])
    # ── 면 ──
    nt = R.get('node_temp') or {}
    steps = []
    for st in (ch or {}).get('steps', []):
        row = []
        for nd in st['nodes']:
            cos = []
            for tk in nd.get('tickers', []):
                c2 = R['companies'].get(tk)
                if not c2 or c2.get('status') != 'reported':
                    continue
                n2 = c2.get('numbers') or {}
                cos.append({'t': tk, 'ko': c2.get('ko'), 'yoy': n2.get('rev_yoy'), 'fq': c2.get('fq'), 'state': (c2.get('signal') or {}).get('state'),
                            'tight': (c2.get('signal') or {}).get('short_supply'), 'page': False})
            row.append({'id': nd['id'], 'name': nd['name'], 'role': nd.get('role'), 'temp': nt.get(f"{ch['id']}/{nd['id']}"), 'cos': cos, 'me': t in nd.get('tickers', [])})
        steps.append(row)
    webd = make_web(ch, steps, web)
    vd = dict(C.get('verdict') or {})
    for k_ in ('line', 'note'):
        if vd.get(k_):
            vd[k_] = fx(vd[k_])
    if vd.get('line') and cur.get('yoy') is not None:   # 옛 판정 줄의 '매출 +N%'는 지난 분기 값일 수 있어 이번 분기 값으로
        vd['line'] = re.sub(r'매출 [+\-−]?\d+(?:\.\d+)?%', f"매출 {cur['yoy']:+.0f}%", vd['line'])
    if not vd.get('label'):
        vd.pop('label', None)
    for k_ in kp:   # 회사가 어닝콜에서 말한 영업이익률이 공시와 다르면 어느 기준인지 적는다
        if k_['name'] == '영업이익률' and '어닝콜' in (k_.get('src') or '') and cur.get('om') is not None and abs(float(k_['v']) - cur['om']) > .06:
            k_['name'] = '영업이익률(회사 기준)'
    D = {'t': t, 'ko': C.get('ko'), 'en': C.get('en'), 'fq': C['fq'], 'period': C.get('period'), 'call_date': C.get('call_date'), 'U': U,
         'sector': C.get('sector_ko'), 'node': C.get('node'), 'reaction': C.get('reaction'), 'verdict': vd, 'g_est': g_est, 'nfq': fq_lab(nfq),
         'eps': {'gaap': eps_g, 'adj': eps_a, 'ccy': eps_u}, 'cur_fq': cur.get('fq'),
         'kt': (kdef.get('kt') if kdef.get('fq', C['fq']) == C['fq'] else None) or [fx(x) if i_ in ktx else x for i_, x in enumerate(kt)], 'res': res, 'kpi': kp, 'Q': Q, 'g_next': g_next, 'sig': sig, 'kept': kept, 'gmove': gmove,
         'warnings': [fx(w) for w in C.get('warnings') or []], 'claims': [dict(c, text=fx(c.get('text'))) for c in C.get('claims') or []], 'watch': [fx(w) for w in C.get('watch') or []],
         'risk_new': [fx(w) for w in C.get('risk_new') or []], 'changed': [dict(c, text=fx(c.get('text'))) for c in C.get('changed') or []],
         'call_line': fx(C.get('call_line')), 'prep': prep,
         'log': [{'fq': c['fq'], 'lab': fq_lab(c['fq']), 'on': c['call_date'], 'changed': [{'kind': x['kind'], 'text': fx(x['text'])} for x in c['changed']],
                 'facts': [{'kind': x.get('kind'), 'ko': fx(x.get('ko'))} for x in c.get('facts') or [] if x.get('ko') and x.get('kind') != 'guide'],
                 'guide': [{'item': fx(x.get('item')), 'value': fx(x.get('value')), 'vs_prev': x.get('vs_prev')} for x in c.get('guide') or [] if x.get('item') and x.get('value')]} for c in cs if c.get('fq')], 'qs': qs, 'qa_call': C.get('qa_call'), 'next_date': C.get('next_date'),
         'links': links, 'line1': line1, 'reads': reads[:4], 'after': [L['ko'] for L in after],
         'chain': {'id': (ch or {}).get('id'), 'name': (ch or {}).get('name'), 'q': (ch or {}).get('question')}, 'web': webd,
         'tenq': C.get('tenq'), **({'scout': C['scout']} if C.get('scout') else {}), 'top100': C.get('group') == 'top100', 'built': R.get('built_at'),
         'src': {'xbrl': bool(xq), 'cards': [c['call_date'] for c in cs]}}
    return D


def add_private(D, led, pdir):
    """비공개판(석스님 아티팩트)에만: 답 요지·인용 한국어·준비 발언 그림·전문 번역을 싣는다. 공개 허브 출력에는 쓰지 않는다."""
    key = f"{D['t']}-{D['fq']}"
    p = lambda k: os.path.join(pdir, f'{key}.{k}.json')
    if not os.path.exists(p('answers')):
        return False
    ans = {x['n']: x for x in json.load(open(p('answers'), encoding='utf-8')).get('items', [])}
    ck = json.load(open(p('call_ko'), encoding='utf-8')) if os.path.exists(p('call_ko')) else {}
    dc = sorted(glob.glob(os.path.join(led, 'digest', 'calls', f"{D['call_date']}-{D['t']}.json")))
    tr, q0 = [], 0
    if dc:
        d = json.load(open(dc[-1], encoding='utf-8'))
        secs = d.get('sections') or {}
        tr = [{'s': x.get('speaker'), 'r': x.get('role'), 'sec': sec, 'tx': x.get('text')} for sec in ('prepared', 'qa') for x in secs.get(sec, [])]
        q0 = len(secs.get('prepared', []))
        if os.path.exists(p('tr_ko')):
            ko = json.load(open(p('tr_ko'), encoding='utf-8')).get('tr') or []
            if len(ko) == len(tr):
                for x, k in zip(tr, ko):
                    x['ko'] = k
    D['tr'] = tr
    D['ans'] = {str(n): a.get('a_ko') for n, a in ans.items()}
    for q in D['qs']:
        a = ans.get(q['n']) or {}
        q['quote'] = a.get('quote')
        q['quote_ko'] = (ck.get('quotes_ko') or {}).get(str(q['n']))
        q['turn'] = a['turn'] + q0 if a.get('turn') is not None else None
        if (ck.get('who_fix') or {}).get(str(q['n'])):
            q['who'] = ck['who_fix'][str(q['n'])]
    if ck.get('prep_v'):
        D['prep_v'] = ck['prep_v']
    return True


def make_web(ch, steps, web):
    """사슬 → 그물 자리. AI 인프라는 web.json(손으로 놓은 자리·길 뜻), 나머지는 단계별 자동 배치."""
    if not ch:
        return {'nodes': [], 'edges': []}
    byid = {nd['id']: nd for row in steps for nd in row}
    W = (web.get('chains') or {}).get(ch['id']) if 'chains' in web else (web if ch['id'] == web.get('chain', 'ai_infra') else None)
    if W:
        nodes = [dict(pos, id=nid, name=byid.get(nid, {}).get('name', nid), role=byid.get(nid, {}).get('role'), temp=byid.get(nid, {}).get('temp'),
                      cos=byid.get(nid, {}).get('cos', []), me=byid.get(nid, {}).get('me', False),
                      tight=sum(1 for c in byid.get(nid, {}).get('cos', []) if c.get('tight'))) for nid, pos in W['nodes'].items()]
        tight = {n_['id']: n_['tight'] for n_ in nodes}
        edges = [dict(e, hot=bool(e.get('bneck') and (tight.get(e['a']) or tight.get(e['b'])))) for e in W['edges']]
        return {'nodes': nodes, 'edges': edges}
    nodes, edges = [], []
    S = len(steps)
    for i, row in enumerate(steps):
        x = 120 + (760 * i / max(1, S - 1))
        for j, nd in enumerate(row):
            y = 310 + (j - (len(row) - 1) / 2) * 190 + (40 if i % 2 else -40) * (len(row) == 1)
            nodes.append(dict(nd, big=1, x=round(x), y=round(y), mean=nd.get('role'), tight=sum(1 for c in nd['cos'] if c.get('tight'))))
    for i in range(S - 1):
        for a in steps[i]:
            for b in steps[i + 1]:
                edges.append({'a': a['id'], 'b': b['id'], 't': (b.get('role') or '').split(' — ')[0][:14] if len(steps[i + 1]) > 1 else '', 'w': 1.5})
    return {'nodes': nodes, 'edges': edges}


def trends(DS):
    """성장세 = 매출 증가율(1년 전 대비)이 지난 분기보다 2%p 넘게 올랐나(accel) 내렸나(slow). signal.state는 전망·공급 부족까지 더한 점수라 '성장세'로 쓰지 않는다(12/23)."""
    out = {}
    for t, D in DS.items():
        y = [q['yoy'] for q in D.get('Q') or [] if q.get('yoy') is not None][-2:]
        if len(y) == 2:
            out[t] = 'accel' if y[1] - y[0] > 2 else 'slow' if y[1] - y[0] < -2 else 'hold'
    return out


def set_trend(o, tr):
    """회사 자료 안에서 state가 있는 회사 칸마다 trend를 나란히 넣는다."""
    if isinstance(o, dict):
        if isinstance(o.get('t'), str) and 'state' in o:
            o['trend'] = tr.get(o['t'])
        for v in o.values():
            set_trend(v, tr)
    elif isinstance(o, list):
        for v in o:
            set_trend(v, tr)


def edges_of(DS):
    """첫 화면 '기업 간 연결' 그림의 선 — buy는 a가 b에게 공급, partner·rival은 방향 없음. 업종 지도로 자동 채운 회사는 뺀다."""
    E = {}
    for t in sorted(DS):
        for l in DS[t].get('links') or []:
            if '자동' in (l.get('src') or ''):
                continue
            a, b, k = t, l['t'], l['kind']
            if k == 'supplier':
                a, b, k = b, a, 'buy'
            elif k == 'customer':
                k = 'buy'
            elif a > b:
                a, b = b, a
            v = {'a': a, 'b': b, 'k': k, 'w': l.get('w') or 1, 'rel': l.get('rel') or ''}
            old_ = E.get((a, b, k))
            if not old_ or old_['w'] < v['w'] or not old_['rel']:
                E[(a, b, k)] = v
    return list(E.values())


def page_data(path):
    """이미 만든 회사 쪽에서 자료를 다시 읽는다(--only로 일부만 만들 때 첫 화면이 비지 않게)."""
    m = re.search(r'^const D=(.*);$', open(path, encoding='utf-8').read(), re.M)
    return json.loads(m[1]) if m else {}


def front(R, chains, web, out_list, pyoy=None, nxt=None):
    pyoy, nxt = pyoy or {}, nxt or {}
    """첫 화면 자료: 발표 일정 · 선 목차 · 면 목차."""
    rows = []
    for t, c in R['companies'].items():
        n = c.get('numbers') or {}
        rows.append({'t': t, 'ko': c.get('ko'), 'chain': c.get('chain'), 'node': c.get('node'), 'status': c.get('status'), 'call_date': c.get('call_date'),
                     'next_date': (nxt.get(t) or {}).get('date') if (nxt.get(t) or {}).get('date') and not nxt[t].get('guess') else c.get('next_date'),
                     'nx': {k: (nxt.get(t) or {}).get(k) for k in ('hour', 'status', 'yoy_e', 'rev_e', 'rev_ok', 'fq')} if nxt.get(t) else None,
                     'fq': c.get('fq'), 'yoy': pyoy[t] if pyoy.get(t) is not None else (((c.get('history') or [{}])[-1].get('yoy') if n.get('rev_yoy') is None else n.get('rev_yoy')) if c.get('status') == 'reported' else None), 'verdict': (c.get('verdict') or {}).get('label'),
                     'vtag': (c.get('verdict') or {}).get('tag'), 'd1x': (c.get('reaction') or {}).get('d1_excess'), 'state': (c.get('signal') or {}).get('state'),
                     'page': t in out_list, 'nlinks': len(c.get('links') or []),
                     **({'sc': 1} if c.get('scout') else {}), 'al': [x for x in [c.get('en')] + list(c.get('alias') or []) if x], 'top': c.get('group') == 'top100'})
    nt = R.get('node_temp') or {}
    chs = []
    for ch in chains['chains']:
        steps = []
        for st in ch['steps']:
            row = []
            for nd in st['nodes']:
                cos = [{'t': tk, 'ko': R['companies'][tk].get('ko'), 'yoy': pyoy.get(tk) if pyoy.get(tk) is not None else (R['companies'][tk].get('numbers') or {}).get('rev_yoy'),
                        'state': (R['companies'][tk].get('signal') or {}).get('state'), 'tight': (R['companies'][tk].get('signal') or {}).get('short_supply'),
                        'page': tk in out_list, **({'sc': 1} if R['companies'][tk].get('scout') else {})}
                       for tk in nd.get('tickers', []) if tk in R['companies'] and R['companies'][tk].get('status') == 'reported']
                row.append({'id': nd['id'], 'name': nd['name'], 'role': nd.get('role'), 'temp': nt.get(f"{ch['id']}/{nd['id']}"), 'cos': cos, 'me': False})
            steps.append(row)
        w = make_web(ch, steps, web)
        hot = sorted([n_ for n_ in w['nodes'] if n_.get('temp')], key=lambda n_: -n_['temp']['score'])
        chs.append({'id': ch['id'], 'name': ch['name'], 'q': ch.get('question'), 'web': w, 'hot': [[n_['name'], n_['temp']['score'], n_['temp']['phase']] for n_ in hot[:3]],
                    'n': sum(len(n_['cos']) for n_ in w['nodes'])})
    return {'rows': rows, 'chains': chs, 'asof': R.get('asof'), 'built': R.get('built_at'), 'season': R.get('season_line')}


def load_est(hub):
    """시장 예상(애널리스트 평균) — 서버 fh-earnings가 넉 달 쌓는 core/data/earnings_season.json(브리프와 같은 원천)."""
    try:
        d = json.load(open(os.path.join(hub, 'core', 'data', 'earnings_season.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    ix = {k: i for i, k in enumerate(d.get('cols') or [])}
    out = {}
    for r in d.get('rows') or []:
        if r[ix['epsActual']] is None and r[ix['revenueActual']] is None:
            continue
        out.setdefault(r[ix['symbol']], []).append({'date': r[ix['date']], 'eps': r[ix['epsActual']], 'eps_e': r[ix['epsEstimate']],
                                                    'rev': r[ix['revenueActual']], 'rev_e': r[ix['revenueEstimate']]})
    return out


def pick_est(rows, call_date):
    cd = _d(call_date)
    best = [r for r in rows or [] if cd and _d(r['date']) and abs((_d(r['date']) - cd).days) <= 4]
    return best[-1] if best else None


def press_key(led, t, call_date):
    """당일 감시(core/earnings/watch.py)가 보도자료 표에서 코드로 뽑은 숫자(press.json 'key') — 없으면 {}."""
    if not call_date:
        return {}
    for d in (call_date, (_d(call_date) - dt.timedelta(days=1)).isoformat() if _d(call_date) else call_date):
        p = os.path.join(led, 'digest', 'calls', 'live', f'{d}-{t}', 'press.json')
        try:
            return json.load(open(p, encoding='utf-8')).get('key') or {}
        except (OSError, ValueError):
            continue
    return {}


def load_next(hub):
    """다음 발표 일정·시장 예상 — Finnhub 달력 둘(core/data/earnings_cal.json 오늘~+14일, earnings_cal_ahead.json +15일~다음 달 말).
    심볼 → 날짜순 줄 목록 [{date, hour, eps_e, rev_e, eps, rev}] (발표된 줄은 eps/rev 실제가 있음)."""
    out = {}
    for f in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        try:
            d = json.load(open(os.path.join(hub, 'core', 'data', f), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        ix = {k: i for i, k in enumerate(d.get('cols') or [])}
        g = lambda r, k: r[ix[k]] if k in ix and ix[k] < len(r) else None
        for r in d.get('rows') or []:
            out.setdefault(g(r, 'symbol'), []).append({'date': g(r, 'date'), 'hour': g(r, 'hour') or '', 'eps_e': g(r, 'epsEstimate'),
                                                       'raw': g(r, 'hourRaw') or g(r, 'hour') or '',
                                                       'rev_e': g(r, 'revenueEstimate'), 'eps': g(r, 'epsActual'), 'rev': g(r, 'revenueActual')})
    for v in out.values():
        v.sort(key=lambda r: r['date'] or '')
    return out


HOUR_KO = {'bmo': '장 전', 'amc': '장 뒤', 'dmh': '장중'}


def sure_hour(NX, ledger, t, call_date, today, session=None):
    """앞날 일정표의 장 전, 장 뒤는 짐작값이 섞여 있다(12/30 디자인팀: JP모건, GE에어로가 '장 뒤'로 나옴).
    그 회사가 지난번에 실제로 발표한 때와 같을 때만 남기고, 다르거나 모르면 비운다."""
    if session is None:
        sys.path.insert(0, os.path.join(HUB, 'core', 'radar'))
        spec = importlib.util.spec_from_file_location('radar_build', os.path.join(HUB, 'core', 'radar', 'build.py'))
        session = sys.modules.get('radar_build')
        if session is None:
            session = importlib.util.module_from_spec(spec)
            sys.modules['radar_build'] = session
            spec.loader.exec_module(session)
        session = session.session_of
    was = session(HUB, ledger, t, call_date)[0] if call_date else None
    for r in NX.get(t) or []:
        if (r['date'] or '') >= today:
            r['hour'] = r['raw'] if was and (r['raw'] == 'amc') == (was == 'amc') else ''


def preview(D, rows, est_cur, today):
    """다음 발표 미리보기 — 12/17 석스님 "아직 실적 안 난 것들도 … 분석도 미리 해두고 나중에 실적 나오면 업데이트".
    숫자는 모두 코드로: 시장 예상(Finnhub)·회사 전망(어닝콜 카드)·1년 전 같은 분기(XBRL). 예상치는 지난 분기 집계 기준이 우리 숫자와 3% 안에서 맞을 때만 성장률로 바꾼다."""
    Q = D.get('Q') or []
    last = Q[-1] if Q and D.get('cur_fq') else None
    cd = D.get('call_date') or ''
    rows = rows or []
    after = [r for r in rows if (r['date'] or '') > (cd or '0') and (not cd or (_d(r['date']) - _d(cd)).days > 20)] if cd else [r for r in rows if (r['date'] or '') >= today]
    out_ = [r for r in after if r['date'] < today and (r['rev'] is not None or r['eps'] is not None)]
    up = [r for r in after if r['date'] >= today]
    nx = up[0] if up else None
    N = {'fq': D.get('nfq'), 'date': None, 'hour': '', 'guess': False, 'status': 'wait'}
    if out_:
        N.update(status='out', date=out_[-1]['date'], hour=HOUR_KO.get(out_[-1]['hour'], ''))
    elif nx:
        N.update(status='due', date=nx['date'], hour=HOUR_KO.get(nx['hour'], ''), days=(_d(nx['date']) - _d(today)).days)
    elif cd:
        g = _d(cd) + dt.timedelta(days=91)
        while g.isoformat() < today:
            g += dt.timedelta(days=91)
        N.update(date=g.isoformat()[:7], guess=True)
    src = nx or (out_[-1] if out_ else None)
    rev_e = r1(src['rev_e'] / 1e8) if src and src.get('rev_e') else None
    eps_e = src.get('eps_e') if src else None
    if D.get('U') != '억 달러':
        rev_e = eps_e = None      # 다른 통화 회사는 예상치 단위가 달라 싣지 않음
    okr = bool(est_cur and est_cur.get('rev') and last and last.get('rev') and abs(est_cur['rev'] / 1e8 / last['rev'] - 1) <= 0.03)
    if not est_cur and rev_e and D.get('g_next') and abs(rev_e / D['g_next'] - 1) <= 0.06:
        okr = True      # 지난 분기 대조가 없으면 회사 전망과 6% 안에 들 때만 같은 기준으로 봄
    eps_us = (D.get('eps') or {}).get('adj') or (last or {}).get('eps')
    oke = bool(est_cur and est_cur.get('eps') is not None and eps_us and abs(est_cur['eps'] / eps_us - 1) <= 0.05)
    ya = None
    if D.get('cur_fq'):
        yfq = fq_shift(D['cur_fq'], -3)
        ya = next((q for q in Q if q.get('fq') == yfq), None)
    N.update(rev_e=rev_e, eps_e=r2(eps_e) if eps_e is not None else None, rev_ok=okr, eps_ok=oke,
             rev_ya=(ya or {}).get('rev'), eps_ya=(ya or {}).get('eps'), ya_lab=(ya or {}).get('lab'),
             cur_yoy=(last or {}).get('yoy'), cur_lab=(last or {}).get('lab'), guide=D.get('g_next'), g_est=D.get('g_est'))
    yoy_e = r1((rev_e / ya['rev'] - 1) * 100) if okr and rev_e and ya and ya.get('rev') else None
    vs_g = r1((rev_e / D['g_next'] - 1) * 100) if okr and rev_e and D.get('g_next') else None
    eps_yoy = r1((eps_e / ya['eps'] - 1) * 100) if oke and eps_e and ya and ya.get('eps') and ya['eps'] > 0 else None
    N.update(yoy_e=yoy_e, vs_g=vs_g, eps_yoy=eps_yoy)
    L = []
    if N['status'] == 'out':
        L.append(f"{N['date'][5:].replace('-', '/')}에 발표가 나왔다 — 숫자와 어닝콜이 들어오는 대로 이 페이지가 새 분기로 바뀐다.")
    if yoy_e is not None:
        c = N['cur_yoy']
        cmp_ = '' if c is None else (' — 이번 분기(+{:.0f}%)보다 {}'.format(c, '빠르다' if yoy_e > c + 1 else '느리다' if yoy_e < c - 1 else '비슷하다') if c >= 0 else f' — 이번 분기({c:+.0f}%)에서 {"돌아선다" if yoy_e > 0 else "이어진다"}')
        L.append(f"시장은 {N['fq']} 매출을 {f0k(rev_e)}억 달러로 예상한다. 1년 전({N['ya_lab']})보다 {yoy_e:+.0f}%{cmp_}.")
    elif rev_e and okr:
        L.append(f"시장은 {N['fq']} 매출을 {f0k(rev_e)}억 달러로 예상한다.")
    if vs_g is not None:
        L.append(f"회사가 제시한 전망은 {f0k(D['g_next'])}억 달러{'(성장률로 환산)' if D.get('g_est') else ''} — 시장 예상이 " +
                 (f"{abs(vs_g):.1f}% 높다. 회사 전망을 넘어야 기대를 충족한다." if vs_g > 0.5 else f"{abs(vs_g):.1f}% 낮다. 회사 전망만 달성해도 예상을 넘는다." if vs_g < -0.5 else "거의 같다."))
    elif D.get('g_next'):
        L.append(f"회사가 제시한 다음 분기 매출 전망은 {f0k(D['g_next'])}억 달러{'(성장률로 환산)' if D.get('g_est') else ''}.")
    if eps_yoy is not None:
        L.append(f"주당순이익 예상 {eps_e:.2f}달러 — 1년 전 {ya['eps']:.2f}달러보다 {eps_yoy:+.0f}%.")
    ys = [q.get('yoy') for q in Q[-4:] if q.get('yoy') is not None]
    if len(ys) >= 3:
        d_ = ys[-1] - sum(ys[:-1]) / len(ys[:-1])   # 마지막 분기 ↔ 앞 분기들 평균
        dp = ys[-1] - ys[-2]                          # 마지막 분기 ↔ 바로 앞 분기
        tail = (' — 빨라지는 흐름.' if dp > 2 else ' — 앞선 분기 평균보다는 높지만 직전 분기보다는 낮아졌다.' if dp < -2 else ' — 빨라진 뒤 비슷하게 유지.') if d_ > 2 else \
               (' — 느려지는 흐름.' if dp < -2 else ' — 앞선 분기 평균보다는 낮지만 직전 분기보다는 높아졌다.' if dp > 2 else ' — 느려진 뒤 비슷하게 유지.') if d_ < -2 else ' — 비슷한 흐름.'
        L.append(f"최근 {len(ys)}분기 매출 성장률 " + ' → '.join(f'{y:+.0f}%' for y in ys) + tail)
    if rev_e and not okr:
        L.insert(1 if N['status'] == 'out' else 0, f"시장 예상 매출은 {f0k(rev_e)}억 달러(참고) — 회사 발표 숫자와 같은 기준인지 대조 전이라 성장률로 바꾸지 않았다.")
    if eps_e is not None and eps_yoy is None and not oke:
        L.append(f"주당순이익 예상 {eps_e:.2f}달러(참고 — 회사 조정 EPS와 기준 대조 전).")
    if src and rev_e and not okr:
        N['note'] = ('지난 분기 시장 집계 매출이 회사 발표와 3% 넘게 달라 기준이 다른 것으로 봄.' if est_cur
                     else '지난 분기 시장 예상·실제 기록이 없어 기준 대조를 못 함.')
    N['lines'] = L
    return N


def f0k(v):
    return f'{v:,.0f}' if v is not None and abs(v) >= 100 else f'{v:,.1f}'


def r2(v):
    return None if v is None else round(v, 2)


def kr_company(k, C0):
    """kr_fin.json 한 회사(core/radar/kr_fin.py — DART·네이버, 원 단위) → 레이더 회사 칸(history·numbers는 백만 원, 비율은 %)."""
    q = sorted([x for x in ((k or {}).get('q') or []) if x.get('end') and x.get('revenue')], key=lambda x: x['end'])
    if len(q) < 4:
        return None
    by = {x['end'][:7]: x for x in q}
    hist = []
    for x in q:
        r = x['revenue']
        p = by.get(f"{int(x['end'][:4]) - 1}{x['end'][4:7]}")
        hist.append({'end': x['end'], 'revenue': round(r / 1e6, 1), 'yoy': round((r / p['revenue'] - 1) * 100, 1) if p and p.get('revenue') else None,
                     'gm': round(x['gross_profit'] / r * 100, 1) if x.get('gross_profit') is not None else None,
                     'om': round(x['op_income'] / r * 100, 1) if x.get('op_income') is not None else None,
                     'eps': x.get('eps_diluted')})
    last, lq = hist[-1], q[-1]
    y, m = int(last['end'][:4]), int(last['end'][5:7])
    fq = f'FY{y}Q{(m + 2) // 3}'
    src = {'dart': 'DART 정기보고서(연결)', 'naver': '네이버 증권 분기 재무(DART 대신)'}.get(k.get('src'), 'DART')
    n = {'revenue': last['revenue'], 'rev_ccy': 'KRW', 'rev_yoy': last['yoy'], 'gm': last['gm'], 'op_margin': last['om'],
         'eps': last['eps'], 'eps_gaap': last['eps'], 'eps_ccy': '원', 'capex': abs(lq['capex']) / 1e6 if lq.get('capex') is not None else None,
         'src': src, 'period_end': last['end']}
    return dict(C0, status='reported', fq=fq, period=f'{y}년 {(m + 2) // 3}분기', period_end=last['end'], call_date=lq.get('filed'),
                history=hist, numbers=n)


def yf_ref(y):
    """Yahoo 재무(core/radar/yf_fin.json) 한 회사 → 오래된 순 분기 [{end, rev(억, 통화 그대로), yoy, gm, om}] — 대기 페이지 참고용."""
    q = sorted([x for x in ((y or {}).get('q') or []) if x.get('end') and x.get('revenue')], key=lambda x: x['end'])
    if len(q) < 2:
        return None
    by = {x['end'][:7]: x for x in q}
    out = []
    for x in q:
        r = x['revenue']
        p = by.get(f"{int(x['end'][:4]) - 1}{x['end'][4:7]}")
        ccy_ = (y or {}).get('ccy') or 'USD'
        out.append({'end': x['end'], 'rev': round(r / (1e12 if ccy_ == 'KRW' else 1e8), 1), 'ccy': ccy_,
                    'unit': {'USD': '억 달러', 'KRW': '조 원', 'TWD': '억 대만달러', 'JPY': '억 엔', 'EUR': '억 유로'}.get(ccy_, '억 ' + ccy_),
                    'yoy': round((r / p['revenue'] - 1) * 100, 1) if p and p.get('revenue') else None,
                    'gm': round(x['gross_profit'] / r * 100, 1) if x.get('gross_profit') is not None else None,
                    'om': round(x['op_income'] / r * 100, 1) if x.get('op_income') is not None else None})
    return out[-6:]


def fix_split_eps(Q):
    """4분기 EPS는 연간에서 아홉 달을 뺀 값이라, 그사이 주식을 쪼개면 흑자인데 마이너스가 된다(서비스나우 25.4Q −4.76).
    순이익과 부호가 다르고 앞뒤 분기의 주식 수가 서로 맞으면 순이익을 그 주식 수로 나눈 값으로 바꾼다. 맞지 않으면 비운다."""
    sh = lambda q: q['ni'] / q['eps'] if q.get('ni') and q.get('eps') and q['ni'] * q['eps'] > 0 and abs(q['eps']) >= .1 else None
    for i, q in enumerate(Q):
        if not (q.get('ni') and q.get('eps') and q['ni'] * q['eps'] < 0 and str(q['fq']).endswith('Q4')):
            continue
        near = [x for x in map(sh, Q[max(0, i - 1):i] + Q[i + 1:i + 2]) if x]
        q['eps'] = round(q['ni'] / (sum(near) / len(near)), 2) if near and max(near) <= min(near) * 1.1 else None


PHASE = {'초반': (0, 3), '초중반': (0, 6), '중반': (4, 6), '중후반': (4, 9), '후반': (7, 9), 'low': (0, 3), 'mid': (4, 6), 'high': (7, 9)}


def said_parts(ko, en=''):
    """말로만 준 범위를 [(십의 자리, 초반·중반·후반)]과 줄어드는지로 읽는다. 우리말 줄을 먼저 읽고, 없으면 영어 원문.
    한 문장에 서로 다른 전망이 둘이면 어느 쪽인지 모르므로 읽지 않는다. '~에서'와 'from' 뒤의 앞선 값은 뺀다."""
    if re.search(r'(대|릿수) [초중후]+반', ko or ''):
        got = []
        for c in re.split(r'[,.;]|(?<=고) |(?<=며) |지만', re.sub(r'(?:\d+%대|한 자릿수) [초중후]+반(?: (?:역성장|성장|증가|감소|하락|상승))?에서', '', ko)):
            if a := [(int(t or 0), w) for t, w in re.findall(r'(?:(?<!\d)(\d{1,2}0)%대|한 자릿수) (초중반|중후반|초반|중반|후반)', c)]:
                level = re.search(r'반(?:으)?로 (?:하락|감소|낮|줄|떨어|내려)', c) and not re.search(r'감소[폭율]|하락[폭률]', c)
                got.append((a, not level and bool(re.search(r'감소|하락|역성장|줄', c))))
    else:
        e, kw = re.sub(r'\b(low|mid|high)-?\s*to[- ](?=low|mid|high)', r'\1 to ', (en or '').lower()), {'low': '초반', 'mid': '중반', 'high': '후반'}
        e = re.sub(r',?\s*\b(?:down |up )?from [^.;,]*', '', re.sub(r'\b(single|double)-digit', r'\1 digit', e))
        ten, got = {'single': 0, 'double': 10, 'teens': 10}, []
        for c in re.split(r'[.;,]| and | but | while | despite | versus | compared ', e):
            a = [(ten[k] if k in ten else int(k), kw[w]) for w, k in
                 re.findall(r'\b(low|mid|high)(?=[- ](?:to[- ](?:low|mid|high)[- ])?(single|double|teens|[1-9]\d?0(?=s\b|%| percent)))', c)]
            if a:
                level = re.search(r'\b(?:down|declin\w*|decreas\w*|fall\w*) to (?:the )?(?:low|mid|high)', c)
                got.append((a, not level and bool(re.search(r'\bdown\b|declin|decreas|contraction|\breduction|\bfalling\b|\b(?:to|will|could|may) (?:fall|contract)\b', c))))
    return got[0] if len(got) == 1 or got and all(g == got[0] for g in got) else ([], False)


def said_range(ko, en=''):
    """말로만 준 범위를 띠의 자리로 옮긴다. '30%대 초반' → (30, 33), '한 자릿수 후반' → (7, 9), 'down mid-single digits' → (-6, -4).
    줄었다는 말이면 음수. 못 읽으면 None(그림을 그리지 않는다). 이 숫자는 그림에만 쓰고 글로는 적지 않는다(said_words)."""
    out, minus = said_parts(ko, en)
    if not out:
        return None
    lo, hi = max(1, min(t + PHASE[w][0] for t, w in out)), max(t + PHASE[w][1] for t, w in out)
    return (-hi, -lo) if minus else (lo, hi)


def said_words(ko, en=''):
    """말로만 준 전망을 회사가 한 말 그대로 적는다. 'low 30s' → '30%대 초반', 'mid to high teens' → '10%대 중후반'."""
    out, minus = said_parts(ko, en)
    out = sorted(set(out), key=lambda x: (x[0], PHASE[x[1]]))
    if not out:
        return None
    name = lambda t: f'{t}%대' if t else '한 자릿수'
    (t, w), (t2, w2) = out[0], out[-1]
    both = {('초반', '중반'): '초중반', ('중반', '후반'): '중후반'}.get((w, w2)) if t == t2 else None
    said = f'{name(t)} {both or w}' if both or (t, w) == (t2, w2) else f'{name(t)} {w}~{name(t2)} {w2}' if t != t2 else f'{name(t)} {w}~{w2}'
    return said + (' 감소' if minus else '')


HOST = re.compile(r'진행자|사회자|교환원|\boperator\b|\bmoderator\b', re.I)


def is_host(q):
    """콜 진행자가 순서를 넘기는 말은 질문이 아니다."""
    return bool(HOST.search(f"{q.get('asker') or ''} {q.get('firm') or ''}"))


def renumber(qs):
    """화면 번호는 1부터 빈틈없이. 답을 부르는 번호(k)는 원래 것을 남긴다."""
    for i, q in enumerate(qs, 1):
        if q['n'] != i:
            q['k'], q['n'] = q.get('k') or q['n'], i
    return qs


# 같은 사업 부문을 한 화면에서 한 이름으로 부른다
SAME = {'GEV': ((r'가스파워', '가스발전'), (r'전력 부문|파워 부문|파워(?=[ ,)]|$)', '발전 부문'), (r'전기화(?: 부문)?', '전력화 부문'), (r'(전력화 부문)(?: 부문)+', r'\1'), (r'(발전 부문)(?: 부문)+', r'\1'),
                (r'Power (?=부문|마진)', '발전 '), (r'Electrification(?: 부문)?', '전력화 부문'))}


def one_name(t, x, key=''):
    if t not in SAME or key in ('quote', 'en', 'src', 'file', 'id', 'name_en'):
        return x
    if isinstance(x, str):
        for a, b in SAME[t]:
            x = re.sub(a, b, x)
        return x
    if isinstance(x, dict):
        return {k: one_name(t, v, k) for k, v in x.items()}
    return [one_name(t, v) for v in x] if isinstance(x, list) else x


def promise_marks(p):
    """약속 한 줄의 그림: 처음 말한 범위(was), 지금 범위(now), 실제(at). 숫자가 없으면 None. 처음에는 방향만 말하고 뒤에 숫자를 밝혔으면 was가 None."""
    if p.get('unit') in (None, ''):
        return None
    pick = lambda x, ko, en: ((x.get('lo'), x.get('hi'), 0) if x.get('lo') is not None or x.get('hi') is not None else
                              (*r, said_words(ko, en)) if p['unit'] == '%' and (r := said_range(ko, en)) else None)
    first = pick(p, p.get('what'), p.get('quote'))
    now, on, end, lost = first, None, None, False
    for x in p.get('later') or []:
        if x.get('actual') is not None or x.get('change') in ('결과', '언급 없음'):
            continue
        q = (x.get('quote') or '').lower()
        y = pick(x, '', q)
        if y and y[2] and first and first[1] is not None and first[1] < 0 < y[0] and not re.search(r'\bgrow|\bup\b|increas|positive', q):
            y = (-y[1], -y[0], y[2] + ' 감소')                # 줄어드는 폭을 말할 때 부호를 뺀 것
        m = re.search(r'\b(low|lower|high|higher|top|upper) end\b', q)
        if x.get('change') in ('올림', '내림') and not y and not m:
            lost = True                                    # 바꿨다는데 얼마인지 모르면 옛 범위를 지금 것처럼 그리지 않는다
        if y:
            lost = False
            if not now or y[:2] != now[:2]:
                now, on = y, x
        end = (x['on'], '낮은 끝' if m[1].startswith('low') else '높은 끝') if m else None
    if not now or lost:
        return None
    said = ' '.join([p.get('what') or '', p.get('quote') or '', *(x.get('quote') or '' for x in p.get('later') or [])]).lower()
    if now[1] is None and re.search(r'하단|낮은 (?:끝|쪽)|바닥|\b(?:low|lower|bottom) end\b|bottom of', said) or now[0] is None and re.search(r'상단에 가까|높은 (?:끝|쪽)', said):
        return None                                        # '17.2%는 넘지만 낮은 쪽'을 끝까지 찬 띠로 그리면 높은 값까지 내다본 것처럼 보인다
    at = next((x['actual'] for x in reversed(p.get('later') or []) if isinstance(x.get('actual'), (int, float))), None)
    if at is None and p.get('status') in ('넘김', '맞춤', '못 미침'):        # 결과가 '누계 52GW'처럼 말로만 적힌 것
        m = next((m for x in reversed(p.get('later') or []) if (m := re.search(r'누계 ([\d.,]+) ?' + re.escape(p['unit']), x.get('actual_note') or ''))), None)
        at = float(m[1].replace(',', '')) if m else None
    return {'was': first and first[:2], 'now': now[:2], 'say': [first and first[2] or None, now[2] or None], 'moved': [on['on'], on['change']] if on else None, 'end': end, 'at': at}


N_ = r'\d[\d,]*(?:\.\d+)?'
QTY = re.compile(rf'((?<!\d)[+−-])?(?:({N_})\s?조(?!(?!달러|건)[가-힣])\s?)?(?:({N_})\s?억(?!(?!달러|건)[가-힣])\s?)?(?:({N_})\s?만(?!(?!달러|건)[가-힣])\s?)?({N_})?\s?(달러|건|%p|%(?!대)|GW|배)?')


def amounts(t):
    """글에서 단위가 붙은 숫자를 차례로 [([값] 또는 [낮은 끝, 높은 끝], 단위)]로. 돈은 만 달러로 맞춘다. '2억 7,000~9,000만 달러'처럼 한쪽에만 쓴 단위는 나눠 갖는다."""
    t, f, L, i = re.sub(r'(?<=[조억만]) ?(?=달러|건)', '', t or ''), lambda x: float(x.replace(',', '')), [], 0
    while i < len(t):
        m = QTY.match(t, i)
        if not (m and any(m[k] for k in (2, 3, 4, 5))) or i and re.match(r'[\d.,]', t[i - 1]) and t[i].isdigit():
            i += 1
            continue
        L.append((m.start(), m.end() - (len(m[0]) - len(m[0].rstrip())), m))
        i = L[-1][1]
    size = lambda m, plus=0: sum(f(m[k]) * w for k, w in ((2, 1e8), (3, 1e4), (4, 1)) if m[k]) + (f(m[5]) * plus if m[5] else 0)
    out, skip = [], False
    for k, (a, b, m) in enumerate(L):
        if skip:
            skip = False
            continue
        n = L[k + 1] if k + 1 < len(L) and re.fullmatch(r'\s?[~∼]\s?', t[b:L[k + 1][0]]) else None
        e, last = (n[2], n[1]) if n else (m, b)
        unit = e[6] or m[6]
        big = [any(x[j] for j in (2, 3, 4)) for x in (m, e)]
        if re.match(r'\s?넘음', t[last:]) or not (unit or any(big)):
            skip = bool(n)
            continue
        sg = [-1 if x[1] and x[1] in '−-' else 1 for x in (m, e)]
        if any(big):                                       # 억, 만이 붙은 수. 숫자만 남은 쪽은 다른 쪽의 단위를 따른다
            low = next((w for j, w in ((4, 1), (3, 1e4), (2, 1e8)) if e[j]), 1)
            v = [size(m, low if n and not m[4] else 1e-4), size(e, 1e-4)]
            if n and m[3] and not e[3] and not e[2] and v[1] < v[0]:
                v[1] += f(m[3]) * 1e4                       # '2억 7,000~9,000만'
            if unit == '건':
                v, u = [x * 1e4 for x in v], '건'
            else:
                u = '만 달러' if unit == '달러' or any(x[j] for x in (m, e) for j in (2, 3)) else unit or '만'
        else:
            v, u = [f(m[5]), f(e[5])], unit
        v = [round(x * z, 6) for x, z in zip(v, sg)]
        out.append((v if n else v[:1], u))
        skip = bool(n)
    return out


def gauge(now, line):
    """판단을 바꿀 조건을 눈금 하나에 놓을 숫자. '122GW'와 '130GW에 못 미침' → {now:122, line:130, unit:'GW'}.
    회사 전망의 범위는 lo, hi. 선에 숫자가 없거나 단위가 다르면 None(글로만 적는다)."""
    pair = re.match(r'(\S+) ([\d.]+)배, (\S+) ([\d.]+)배', now or '')
    if pair and pair[1] in (line or '') and pair[3] in line:       # '주문이 방문보다 더디게 늘어남'은 막대 둘의 길이로
        return {'pair': [[pair[1], float(pair[2])], [pair[3], float(pair[4])]], 'unit': '배'}
    ln, now = amounts(line), now or ''
    if not ln or len(ln[0][0]) != 1:
        return None
    unit, g = ln[0][1], {'line': ln[0][0][0], 'unit': ln[0][1]}
    at = min([i for i in (now.find('전망'), now.find('목표')) if i >= 0], default=0 if '어림' in now else -1)
    a, b = (now, '') if at < 0 else (now[:at], now[at:])
    x = next((v for v, u in amounts(a) if u == unit and len(v) == 1), None)
    y = next((v for v, u in amounts(b) if u == unit), None)
    if x:
        g['now'] = x[0]
    if y:
        g['lo'], g['hi'] = y[0], y[-1]
    return g if x or y else None


def about_pages(fm, ok, books):
    """설명에 나온 회사 가운데 눌러서 갈 쪽이 있는 곳. book은 TOP100의 회사 화면, radar는 레이더"""
    ab = fm.get('ab') or {}
    ts = {x.get('t') for x in ab.get('links') or []} | {w.get('t') for s in ab.get('stages') or [] for w in s.get('who') or []}
    return {t: 'book' if t in books else 'radar' for t in ts if t and (t in books or t in ok)}


def load_firm(led, t, draft=False, old=None):
    """회사 기록(장부 future/firm) — 이어진 변화, 무너질 조건, 약속과 결과, 이익의 튼튼함.
    만들지 않은 쪽이 확인한 것(checked_by)만 싣는다. draft는 허브 밖 시안에만.
    새로 적은 것이 아직 확인 전이면 지금 공개된 쪽(old)의 확인된 것을 그대로 둔다."""
    out, keep = {}, {}
    for k, d in (('rec', 'record'), ('pr', 'promises'), ('st', 'strength')):
        p = os.path.join(led, 'future', 'firm', d, f'{t}.json')
        if not os.path.exists(p):
            continue
        x = json.load(open(p, encoding='utf-8'))
        seen = x.get('checked_by')
        if k == 'pr' and seen:                             # 약속표의 확인은 콜마다 받는다
            seen = max(c.get('call') or '' for c in seen) >= max(x.get('calls') or [''])
        if not (seen or draft):
            if (old or {}).get(k):
                keep[k] = old[k]
            continue
        out[k] = x
    if 'rec' in out:   # 공개 화면에는 장부 안의 자리 이름을 싣지 않는다
        r, p = out['rec'], os.path.join(led, 'future', 'firm', 'due.json')      # 지난 발표에서 그 선에 닿았는지(장부 future/firm/due.py)
        st = {x['metric']: {'state': x['state'], 'on': x['used'][-1][0] if x['used'] else None}
              for x in ((json.load(open(p, encoding='utf-8'))['firms'].get(t) or {}).get('breaks') or [])} if os.path.exists(p) else {}
        out['rec'] = {'change': {k: r['change'].get(k) for k in ('name', 'fact', 'tie', 'tie_why')},
                      'keep': r['why_money_stays']['keep'], 'against': r['against'],
                      'breaks': [{k: b.get(k) for k in ('metric', 'now', 'line', 'when', 'why')} | {'g': gauge(b['now'], b['line'])} | st.get(b['metric'], {}) for b in r['breaks_if']]}
    if 'st' in out:   # 화면이 쓰는 비율만. 모름은 까닭과 함께 넘긴다
        m = out['st']['ttm']
        ob = max((m.get('one_off_below') or {}, m.get('one_off_tax') or {}), key=lambda x: abs(x.get('value') or 0))   # 세전 손익과 세금은 더하지 않고 큰 쪽 하나만
        big = max(ob.get('parts') or [], key=lambda x: abs(x['value']), default=None)
        out['st'] = {'below': {'v': ob['value'], 'name': big['name']} if big and ob.get('value') else None,
                     'end': m['end'], 'note': (out['st'].get('notes') or [None])[0],
                     **{k: {'v': None if (m.get(k) or {}).get('doubt') else (m.get(k) or {}).get('value'), 'p': (m.get(k) or {}).get('prior'), 'why': (m.get(k) or {}).get('why')}
                        for k in ('revenue', 'op_income', 'cfo', 'contract_liab_cf', 'sbc', 'revenue_growth', 'revenue_growth_ex_acquired', 'op_margin', 'incremental_op_margin',
                                  'incremental_op_margin_ex_known_one_off', 'contract_liab_share_of_cfo', 'sbc_share')}}
    if 'pr' in out:
        out['pr'] = [{k: p.get(k) for k in ('id', 'said_on', 'who', 'what', 'metric', 'lo', 'hi', 'unit', 'due', 'status', 'quote', 'later', 'key', 'better')} | {'g': promise_marks(p)}
                     for p in out['pr'].get('promises') or []]
    p = os.path.join(led, 'future', 'firm', 'about', f'{t}.json')
    if os.path.exists(p):   # 회사 기록이 없는 곳도 설명만으로 TOP100 쪽을 연다(12/29 13:04 "시작해"). 회사 설명은 글귀와 숫자를 코드가 원문과 맞춘 것만 들어 있다(about.py)
        ab = json.load(open(p, encoding='utf-8'))
        for k in ('money', 'parts', 'cost', 'edge', 'shake', 'links', 'stages'):
            for x in ab.get(k) or []:
                q = ((x.get('src') or {}).get('quote') or '').split()
                if len(q) > 24:
                    x['src']['quote'] = ' '.join(q[:24]) + ' …'
        if ab.get('one') and ab.get('deal') and ab.get('weigh') and not ab.get('hold'):   # hold는 첫 다섯 곳처럼 아직 읽어 보지 않은 것. 제목 문장이 없는 회사는 공부 칸을 싣지 않는다
            out['ab'] = {k: ab.get(k) for k in ('one', 'easy', 'deal', 'weigh', 'money', 'parts', 'cost', 'edge', 'shake', 'links', 'stages', 'words', 'made_at')}
    return {**out, **keep} or None


def this_call(pr, day):
    """이번 발표에서 새로 안 것만: 결과가 나온 약속(done), 새로 하거나 바꾼 전망(new). 나머지는 TOP100에 쌓인다."""
    at = lambda p: [x['change'] for x in p.get('later') or [] if x['on'] == day]
    done = [p for p in pr if '결과' in at(p) and p['status'] in ('넘김', '맞춤', '못 미침')]
    new = [p for p in pr if p not in done and p['status'] in ('기한 전', '늦춰짐') and (p['said_on'] == day or {'올림', '내림', '늦춤'} & set(at(p)))]
    return {'done': done, 'new': new} if done or new else None


def same_quarter(report, q):
    """TOP100 보고서의 마지막 분기가 레이더의 이번 분기와 같은 매출인가."""
    last = (report.get('quarters') or [{}])[-1].get('rev')
    return bool(last and q.get('rev')) and abs(last / (q['rev'] * 1e8) - 1) < .01 or bool(last and q.get('rev')) and abs(last / (q['rev'] / 10) - 1) < .01


def inside(path, root):
    a, b = os.path.realpath(path), os.path.realpath(root)
    return os.path.commonpath([a, b]) == b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--radar', default=os.path.join(HUB, 'radar', 'index.html'))
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', default=os.path.join(HUB, 'radar', 'v3'))
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--since', default='', help='이 날짜 이후 발표만(기본: 레이더에 있는 발표한 회사 전부 — 12/17 석스님 "전체 기업 다")')
    ap.add_argument('--json', help='회사 자료 json을 이 폴더에(점검용)')
    ap.add_argument('--pool', help='데이터풀: 회사·분기마다 자료 json을 <pool>/<T>/<fq>.json에 쌓는다(같은 분기는 새것으로)')
    ap.add_argument('--private', help='비공개 자료 폴더(답 요지·번역) — 허브 밖 --out에만 쓴다')
    ap.add_argument('--firm-draft', action='store_true', help='확인 전 회사 기록도 싣는다(시안) — 허브 밖 --out에만')
    ap.add_argument('--book', help='TOP100의 회사 화면(쌓인 기록)을 이 폴더에 <T>.html로. 확인된 회사 기록이 있는 곳만')
    ap.add_argument('--top100', help='TOP100 저장소(보고서의 「전망을 어떻게 읽을까」를 이번 분기와 맞을 때 싣는다)')
    a = ap.parse_args()
    FM = {}
    if a.firm_draft and any(o and inside(o, HUB) for o in (a.out, a.json, a.pool, a.book)):
        sys.exit('확인 전 회사 기록은 허브 안에 쓰지 않는다')
    if a.private:   # 비공개판은 어떤 출력도 허브 안에 쓰지 않는다(심볼릭 링크까지 실제 경로로)
        for o in (a.out, a.json, a.pool, a.book):
            if o and inside(o, HUB):
                sys.exit(f'비공개판은 허브 안에 쓰지 않는다 — {o}')
    R = old.load_R(a.radar)
    chains = json.load(open(os.path.join(HUB, 'core', 'radar', 'chains.json'), encoding='utf-8'))
    web = json.load(open(os.path.join(HERE, 'web.json'), encoding='utf-8'))
    K = json.load(open(os.path.join(HERE, 'kpi.json'), encoding='utf-8'))
    XALL = json.load(open(old.numbers_path(a.ledger), encoding='utf-8'))
    EA = load_est(HUB)
    KR = (json.load(open(os.path.join(HUB, 'core', 'radar', 'kr_fin.json'), encoding='utf-8')).get('by') or {}) if os.path.exists(os.path.join(HUB, 'core', 'radar', 'kr_fin.json')) else {}
    YF = (json.load(open(os.path.join(HUB, 'core', 'radar', 'yf_fin.json'), encoding='utf-8')).get('by') or {}) if os.path.exists(os.path.join(HUB, 'core', 'radar', 'yf_fin.json')) else {}
    T = [t for t, c in R['companies'].items() if c.get('status') == 'reported' and c.get('fq') and (c.get('call_date') or '') >= a.since]
    PEND = [t for t, c in R['companies'].items() if not (c.get('status') == 'reported' and c.get('fq'))] if not a.since else []   # 12/17 석스님 "아직 실적 안난 것들도 형태를 다 통일"
    T += PEND
    NX = load_next(HUB)
    _td = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    for t_ in NX:
        sure_hour(NX, a.ledger, t_, (R['companies'].get(t_) or {}).get('call_date'), _td)
    # 8-K 사건(2.02 실적 제외) — core/data/sec_boards.py가 장부 사건으로 만든 공개 요약(12/19 전략실 인계 4). 날짜·항목·원문만
    K8 = ((json.load(open(os.path.join(HUB, 'core', 'data', 'k8_board.json'), encoding='utf-8')).get('syms') or {})
          if os.path.exists(os.path.join(HUB, 'core', 'data', 'k8_board.json')) else {})
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    if a.only:
        T = [t for t in T if t in a.only]
    tpl = open(os.path.join(HERE, 'company.html'), encoding='utf-8').read()
    # TOP100은 세로로 든 아이패드(너비 720부터)도 쪽으로 나눠 한 화면에 맞춘다. 아래로 이어 읽는 것은 휴대폰만(12/29 석스님 "스크롤 내리지 않게")
    BT = tpl.replace('max-width:900px', 'max-width:719px').replace('min-width:901px', 'min-width:720px')
    BOOK = '<style>' + open(os.path.join(HERE, 'book.css'), encoding='utf-8').read() + '</style><script>' + open(os.path.join(HERE, 'book.js'), encoding='utf-8').read() + '</script>'
    os.makedirs(os.path.join(a.out, 'c'), exist_ok=True)
    bad, DS = {}, {}
    for t in sorted(T):
        try:
            KC_ = kr_company(KR.get(t), R['companies'][t]) if t in PEND else None
            if KC_:   # 12/19 석스님 "우리나라 기업은 다 거기 있음" — DART(1순위)·네이버(대신) 분기 숫자가 있으면 보통 회사 페이지로
                R2 = dict(R, companies=dict(R['companies'], **{t: KC_}))
                D = build(t, R2, a.ledger, chains, web, K, XALL, {})
                D['next'] = preview(D, NX.get(t), None, today)
                D['src_note'] = KC_['numbers']['src']
                if D['next'].get('date') and not D['next'].get('guess'):
                    D['next_date'] = D['next']['date']
            elif t in PEND:   # 분기 숫자가 아직 없는 회사 — 같은 틀(선·면·업종)에 '숫자 대기'로, 숫자가 들어오면 다음 재빌드에서 자동으로 보통 페이지
                R2 = dict(R, companies=dict(R['companies'], **{t: dict(R['companies'][t], fq=fq_shift('FY2026Q1', 0))}))
                D = build(t, R2, a.ledger, chains, web, K, XALL, {})
                C_ = R['companies'][t]
                D.update(fq=None, period='분기 숫자 대기', cur_fq=None, nfq=None, kt=[], res=[], kpi=[], Q=[], g_next=None,
                         pending={'why': C_.get('pending_why') or C_.get('none_why') or '분기 실적을 아직 받지 못했습니다',
                                  'ref': {k: v for k, v in (C_.get('numbers') or {}).items() if k in ('rev_yoy', 'gm', 'op_margin', 'src')} or None})
                yq = yf_ref(YF.get(t))   # 12/19 석스님 "부족한 거 다 채워" — 1순위 원천(SEC·보도자료)이 없을 때 두 번째 출처(Yahoo 재무) 분기 손익을 참고로
                if yq:
                    D['pending']['yq'] = yq
                    D['U'] = yq[-1]['unit']
                    last = yq[-1]
                    if C_.get('status') == 'none' and last['end'] >= '2026-06-30':   # 상장 뒤 분기가 이미 있으면 '비상장 시절' 문구는 틀림
                        D['pending']['why'] = f"상장 뒤 분기({last['end'][:7]}까지) 실적이 1순위 출처(SEC·보도자료)에 아직 없어, 두 번째 출처(Yahoo 재무) 숫자를 참고로 보여 줍니다"
                    elif last['ccy'] != 'USD':
                        D['pending']['why'] = f"1순위 출처({'DART 분기보고서' if t.endswith('.KS') else '거래소 공시'})가 아직 연결 전이라, 두 번째 출처(Yahoo 재무) 분기 실적({last['end'][:7]}까지)을 참고로 보여 줍니다"
                    rf = D['pending'].get('ref') or {}
                    if rf.get('gm') is not None and last.get('gm') is not None and abs(rf['gm'] - last['gm']) > 10:
                        D['pending']['gap'] = f"총이익률이 출처마다 다름(TOP100 {rf['gm']:.1f}% · Yahoo {last['gm']:.1f}%) — 회사 보도자료로 확정 전까지 매출만 믿을 만함"
            else:
                est_c = pick_est(EA.get(t), R['companies'][t].get('call_date'))
                D = build(t, R, a.ledger, chains, web, K, XALL, {t: est_c})
                if _RDEF.get(t) and not D.get('src_note'):
                    D['src_note'] = _RDEF[t]
                D['next'] = preview(D, NX.get(t), est_c, today)
                if D['next'].get('date') and not D['next'].get('guess'):
                    D['next_date'] = D['next']['date']
            if t in NO_CALL:
                D['no_call'] = NO_CALL[t]
            # 레이더는 이번 분기만. 약속과 결과처럼 쌓이는 것은 TOP100의 회사 화면으로(12/29 09:03 석스님)
            was_ = os.path.join(a.book, f'{t}.html') if a.book else ''
            fm_ = load_firm(a.ledger, t, a.firm_draft, page_data(was_).get('firm') if os.path.exists(was_) and not a.firm_draft else None) if a.book else None
            if fm_:
                FM[t], D['book'] = fm_, True
                D['now'] = this_call(fm_.get('pr') or [], D.get('call_date'))
            rd = os.path.join(a.top100, 'data', f'{t}.json') if a.top100 else ''
            if rd and os.path.exists(rd):   # 「전망을 어떻게 읽을까」는 이번 발표를 풀이한 글이라 레이더에. 분기가 같을 때만
                rp = json.load(open(rd, encoding='utf-8'))
                if D['Q'] and same_quarter(rp, D['Q'][-1]):
                    D['read'] = (rp.get('results') or {}).get('read') or []
            D['k8'] = K8.get(t.replace('.', '-')) or []
            if a.private:
                add_private(D, a.ledger, a.private)
            json.dumps(D)
            DS[t] = D
        except Exception as e:  # noqa: BLE001 — 한 회사가 깨져도 나머지는 만든다
            bad[t] = f'{type(e).__name__} {e}'
    ok = set(DS)
    if a.only and not a.private:   # 일부만 다시 만들 때는 이미 있는 쪽도 링크 대상으로
        ok |= {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(a.out, 'c', '*.html'))}
    pyoy = {t: (D['Q'][-1].get('yoy') if D['Q'] and D.get('cur_fq') else None) for t, D in DS.items()}   # 첫 화면·선·면이 회사 쪽과 같은 성장률을 쓰게
    import coverage
    REL = {t: coverage.newer_release(t, R['companies'][t].get('call_date'), dt.date.today().isoformat(), HUB) for t in DS}
    REL = {t: v for t, v in REL.items() if v}   # 콜은 아직 없지만 회사가 새 분기를 발표한 곳 — 첫 화면은 그 분기 성장률로
    pyoy.update({t: v[0] for t, v in REL.items()})
    ALLD = dict(DS)
    if a.only and not a.private:
        for t in ok - set(DS):
            try:
                ALLD[t] = page_data(os.path.join(a.out, 'c', f'{t}.html'))
            except (OSError, ValueError):
                pass
    TR = trends(ALLD)
    for t, D in DS.items():
        try:
            for L in D['links']:
                L['page'] = L['t'] in ok and L['t'] != t
                if pyoy.get(L['t']) is not None:
                    L['yoy'] = pyoy[L['t']]
            for row in (D.get('web') or {}).get('nodes', []):
                for c in row.get('cos', []):
                    c['page'] = c['t'] in ok
                    if pyoy.get(c['t']) is not None:
                        c['yoy'] = pyoy[c['t']]
            set_trend(D, TR)
            renumber(D.get('qs') or [])
            D = one_name(t, D)
            if t in FM:
                FM[t] = one_name(t, FM[t])
            if a.json:
                os.makedirs(a.json, exist_ok=True)
                json.dump(D, open(os.path.join(a.json, f'{t}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            log = D.pop('log', None) or []
            if a.pool and D.get('fq'):
                os.makedirs(os.path.join(a.pool, t), exist_ok=True)
                json.dump(D, open(os.path.join(a.pool, t, f"{D['fq']}.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            if t in FM:
                os.makedirs(a.book, exist_ok=True)
                bk = json.dumps({**D, 'mode': 'top100', 'firm': FM[t], 'log': log, 'pages': about_pages(FM[t], ok, FM)}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
                bk = re.sub(r'\b(\d\d)\.([1-4])Q\b', r'\1년 \2분기', bk)      # TOP100은 처음 보는 사람도 읽게 분기를 말로 적는다
                open(os.path.join(a.book, f'{t}.html'), 'w', encoding='utf-8').write(
                    BT.replace('‹ 레이더</a>', '‹ TOP100</a>').replace('/*__D__*/{}', bk).replace('__TITLE__', f"{D['ko']} — 기업 TOP100").replace('<!--__BOOK__-->', BOOK))
                json.dump(sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(a.book, '*.html'))), open(os.path.join(a.book, 'list.json'), 'w', encoding='utf-8'))
            js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            open(os.path.join(a.out, 'c', f'{t}.html'), 'w', encoding='utf-8').write(
                tpl.replace('/*__D__*/{}', js).replace('__TITLE__', f"{D['ko']} {D['period'] or ''} — 실적 레이더"))
        except Exception as e:  # noqa: BLE001
            bad[t] = f'쓰기 {type(e).__name__} {e}'
            ok.discard(t)
    F = front(R, chains, web, ok, pyoy, {t: D.get('next') for t, D in DS.items() if D.get('next')})
    try:   # 첫 화면 '실적 흐름' 네 칸의 세로축 — 지난 1년 주가의 S&P 500 대비(12/23)
        import y1
        yv, F['y1'] = y1.excess([r['t'] for r in F['rows']], HUB)
        for r in F['rows']:
            r['y1'] = yv.get(r['t'])
            # 가로축은 '최근 분기' 매출이라 반기만 발표하는 회사(BHP)와 마지막 콜이 150일 넘게 지난 회사는 그림에서 뺀다
            cd = R['companies'][r['t']].get('call_date')
            if 'rev_yoy' in coverage.NA.get(r['t'], ()) or (cd and r['t'] not in REL and y1.gap(cd, F['y1']['asof']) > 150):
                r['yx'] = 1
        print(f"1년 주가 {len(yv)}곳(지난 값 {len(F['y1'].get('kept') or {})}) · 기준 {F['y1'].get('asof')}")
    except Exception as e:  # noqa: BLE001 — 주가를 못 읽어도 나머지 화면은 만든다
        print('1년 주가 못 넣음:', type(e).__name__, e, file=sys.stderr)
    set_trend(F, TR)
    F['edges'] = edges_of(ALLD)
    ftpl = open(os.path.join(HERE, 'front.html'), encoding='utf-8').read().replace('<!--__KICK__-->', open(os.path.join(HERE, '../kick/tab.html'), encoding='utf-8').read())
    open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8').write(ftpl.replace('/*__F__*/{}', json.dumps(F, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
    if not a.private:  # 다른 앱(브리프·TOP100·석코노미)이 새 틀 주소를 찾는 목록 — 숫자 없이 주소·분기만
        pg = {'v': 1, 'about': '실적 레이더 새 형식(회사 9탭) 주소 — 티커 → 페이지. 탭: #p1 한눈에 · #p4 경영진 발언 · #p6 공급사·고객사 · #p7 산업 연결도',
              'pages': {t: {'url': f'/radar/v3/c/{t}.html', 'fq': R['companies'][t].get('fq'), 'call_date': (R['companies'][t].get('call_date') or '')} for t in sorted(ok)}}
        json.dump(pg, open(os.path.join(a.out, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'v3: 회사 {len(ok)}곳 · 첫 화면 → {a.out}' + (f' · 실패 {len(bad)}: ' + ' | '.join(f'{k}: {v}' for k, v in bad.items()) if bad else ''))
    return 1 if T and not DS else 0


if __name__ == '__main__':
    sys.exit(main())
