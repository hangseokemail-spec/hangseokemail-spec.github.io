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
import argparse, glob, json, os, re, sys, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import company as old  # noqa: E402  (브로드컴 손질판 — 8-K·답 요지·번역)

SINCE = '2026-11-15'
MET = {  # 콜 카드 지표 → (한국어, 영어 약어)
    'segment:data_center': ('데이터센터 매출', 'Data Center'), 'segment:cloud_infrastructure': ('클라우드 인프라 매출', 'OCI'),
    'segment:ai_semiconductor': ('AI 반도체 매출', 'AI semis'), 'capex': ('설비투자', 'CapEx'), 'rpo': ('수주 잔고', 'RPO'),
    'crpo': ('12개월 안 수주 잔고', 'cRPO'), 'ngs_arr': ('차세대 보안 반복매출', 'NGS ARR'), 'net_new_arr': ('새로 늘어난 반복매출', 'Net new ARR'),
    'fcf': ('잉여현금흐름', 'FCF'), 'ai_orders': ('AI 서버 주문', 'AI orders'), 'ai_backlog': ('AI 서버 수주 잔고', 'AI backlog'),
    'segment:ai_server': ('AI 서버 매출', 'AI server'), 'comp_sales': ('기존 점포 매출 성장', 'Comp sales'),
    'comp_sales_ex_gas_fx': ('기존 점포 매출 성장(기름값·환율 뺌)', 'Comp sales ex gas/FX'), 'renewal_rate_us_ca': ('회원 갱신율(미·캐)', 'Renewal rate'),
    'traffic': ('방문 횟수 증가', 'Traffic'), 'cet1_ratio': ('보통주 자본비율', 'CET1'), 'inventory_days': ('재고일수', 'DIO'),
    'segment:quick_commerce_revenue': ('퀵커머스 매출', 'Quick commerce'), 'op_margin': ('영업이익률', 'Operating margin'),
    'op_income_growth': ('영업이익 증가율', 'Op. income growth'), 'revenue_growth_cc': ('매출 증가율(고정 환율)', 'Revenue growth cc'),
    'segment:industrial': ('산업용 비중', 'Industrial'), 'walmart_us_comp': ('월마트 미국 기존점 성장', 'Walmart US comp'),
    'agentforce_arr': ('에이전트포스 반복매출', 'Agentforce ARR'), 'all_flash_array': ('올플래시 저장장치 매출', 'All-flash array'), 'inventory': ('재고', 'Inventory'), 'gross_margin': ('총이익률(회사 기준)', 'Non-GAAP GM'),
}
SKIP_MET = {'revenue', 'eps', 'rollbacks', 'nim_ex_trading_qoq', 'segment:cloud_external_revenue_yoy', 'op_income'}
REL = {'customer': 'customer', 'supplier': 'supplier', 'partner': 'partner', 'competitor': 'rival', 'rival': 'rival'}


def fm(v):
    return '' if v is None else (f'{v:,.1f}' if abs(v) < 100 else f'{v:,.0f}')


def r1(v):
    return None if v is None else round(v, 1)


def amt_eok(v, unit):
    """콜 카드 값 → 억(같은 통화)."""
    if v is None:
        return None
    u = (unit or '').upper()
    if u.endswith('_B'):
        return round(v * 10, 1)
    if u.endswith('_M'):
        return round(v / 100, 1)
    return None


def parse_eok(text):
    """'1,300억 달러 ±3%' · '2조 5,000억 달러' · '130 billion' → 억."""
    if not text:
        return None
    s = str(text)
    m = re.search(r'([\d,.]+)\s*조(?:\s*([\d,.]+)\s*억)?', s)
    if m:
        return float(m.group(1).replace(',', '')) * 10000 + (float(m.group(2).replace(',', '')) if m.group(2) else 0)
    m = re.search(r'([\d,.]+)\s*억', s)
    if m:
        return float(m.group(1).replace(',', ''))
    m = re.search(r'([\d,.]+)\s*(billion|bn)', s, re.I)
    if m:
        return float(m.group(1).replace(',', '')) * 10
    return None


def parse_pct(text):
    if not text:
        return None
    s = str(text)
    m = re.search(r'(-?[\d.]+)\s*%?\s*(?:[~∼\-–]|에서)\s*(-?[\d.]+)\s*%', s)
    if m:
        return round((float(m.group(1)) + float(m.group(2))) / 2, 2)
    m = re.search(r'(-?[\d.]+)\s*%', s)
    return float(m.group(1)) if m else None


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


def nums_in(text, k=3):
    """요지 문장 속 숫자 → [(값, 앞말)] — 그림 칸에 크게."""
    out = []
    for m in re.finditer(r'(약\s*)?([\d][\d,.]*\s*(?:조\s*[\d,.]*\s*)?(?:억 달러|억|달러|%p|%|배|bp|명|곳|개|일))', text or ''):
        v = m.group(2).replace(' ', '').replace('억달러', '억 달러')
        pre = text[max(0, m.start() - 16):m.start()]
        pre = re.split(r'[,.·(]\s*', pre)[-1].strip()
        ws = [w for w in pre.split() if len(w) > 1 and w not in ('약', '전년', '대비', '이상', '증가한', '늘어난', '기록한')]
        ws = [re.sub(r'(은|는|이|가|을|를|도|로|으로|에|의)$', '', w) for w in ws]
        pre = ' '.join(ws[-2:])
        if v not in [o[0] for o in out]:
            out.append((('약 ' if m.group(1) else '') + v, pre))
        if len(out) >= k:
            break
    return out


def load_cards(led, t):
    return old.cards(led, t)


NAMES = {'OPENAI': '오픈AI', 'ANTHROPIC': '앤트로픽', '000660.KS': 'SK하이닉스', '005930.KS': '삼성전자', 'XAI': 'xAI', 'MSFT': '마이크로소프트',
         'GOOGL': '구글', 'AMZN': '아마존', 'META': '메타', 'TSM': 'TSMC', 'SKHY': 'SK하이닉스', '3231.TW': '위스트론', '2317.TW': '폭스콘',
         '2382.TW': '콴타', 'SSNLF': '삼성전자', 'MSFT.': '마이크로소프트'}


def ko_of(R, t):
    c = R['companies'].get(t) or {}
    return c.get('ko') or NAMES.get(t) or t


def build(t, R, led, chains, web, K):
    C = R['companies'][t]
    n = C.get('numbers') or {}
    kdef = K['companies'].get(t, {})
    ccy = n.get('rev_ccy') or 'USD'
    U = '억 달러' if ccy == 'USD' else f'억({ccy})'
    xq = (json.load(open(os.path.join(led, 'radar', 'data', 'numbers.json'), encoding='utf-8')).get(t) or {}).get('quarters') or []
    xmap = {q['end']: q for q in xq}
    cs = load_cards(led, t)
    # ── 분기 줄(최대 9) ──
    hist = list(C.get('history') or [])
    pe = C.get('period_end')
    missing = (pe and (not hist or hist[-1]['end'] != pe)) or (not pe and hist and n.get('revenue') and abs(n['revenue'] / hist[-1]['revenue'] - 1) > 0.005)
    if n.get('revenue') and missing and (ccy == 'USD' or not hist):
        yoy = n.get('rev_yoy')
        if yoy is None and len(hist) >= 4 and hist[-4].get('revenue'):
            yoy = round((n['revenue'] / hist[-4]['revenue'] - 1) * 100, 1)
        hist.append({'end': pe or '(이번 분기)', 'revenue': n['revenue'], 'yoy': yoy, 'gm': n.get('gm'), 'om': n.get('op_margin'), 'eps': n.get('eps_gaap', n.get('eps'))})
    hist = hist[-9:]
    labs = fq_labels(C['fq'], len(hist)) if hist else []
    Q = []
    for h, (fq, lab) in zip(hist, labs):
        x = xmap.get(h['end'], {})
        q = {'fq': fq, 'lab': lab, 'end': h['end'], 'rev': r1(h['revenue'] / 100) if h.get('revenue') else None, 'yoy': r1(h.get('yoy')),
             'gm': r1(h.get('gm')), 'om': r1(h.get('om')), 'eps': h.get('eps'),
             'ocf': r1(x['op_cash'] / 1e8) if x.get('op_cash') is not None else None, 'capex': r1(x['capex'] / 1e8) if x.get('capex') is not None else None,
             'inv': r1(x['inventory'] / 1e8) if x.get('inventory') is not None else None, 'ar': r1(x['receivables'] / 1e8) if x.get('receivables') is not None else None,
             'rpo': r1(x['rpo'] / 1e8) if x.get('rpo') else None, 'ni': r1(x['net_income'] / 1e8) if x.get('net_income') is not None else None,
             'rnd': r1(x['rnd'] / 1e8) if x.get('rnd') is not None else None}
        if q['ocf'] is not None and q['capex'] is not None:
            q['fcf'] = r1(q['ocf'] - q['capex'])
        Q.append(q)
    if Q:  # 이번 분기 XBRL이 아직이면 보도자료 숫자
        if Q[-1]['capex'] is None and n.get('capex'):
            Q[-1]['capex'] = r1(n['capex'] / 100)
        if Q[-1]['rpo'] is None and n.get('rpo'):
            Q[-1]['rpo'] = r1(n['rpo'] / 100)
    cur = Q[-1] if Q else {}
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

    def guide_eok(m, p):
        v = gd.get((m, p))
        if not v:
            return None
        c, val, u, ko = v[-1]
        return amt_eok(val, u) if val is not None else parse_eok(ko)

    def guide_pct(m, p):
        v = gd.get((m, p))
        if not v:
            return None
        c, val, u, ko = v[-1]
        return val if val is not None else parse_pct(ko)
    g_next = guide_eok('revenue', nfq)
    if g_next is None:
        for g in C.get('guide') or []:
            if '매출' in g.get('item', '') and '성장' not in g.get('item', '') and ('분기' in g.get('item', '') or nfq[2:6] in g.get('item', '')):
                g_next = parse_eok(g.get('value'))
                if g_next:
                    break
    if g_next is None and n.get('guide_next_vs_actual') is not None and cur.get('rev'):
        g_next = r1(cur['rev'] * (1 + n['guide_next_vs_actual'] / 100))
    g_this = guide_eok('revenue', C['fq'])
    gm_next = guide_pct('gross_margin', nfq)
    gm_ng = (num.get(('gross_margin', C['fq'])) or [[None, None]])[-1][1]
    # ── 1. 예상과 비교(핵심만, 빈칸 없이) ──
    res = []
    if cur.get('rev'):
        cmp = []
        if g_this:
            cmp.append({'lab': '회사 전망', 'v': f"{fm(g_this)}", 'd': r1((cur['rev'] / g_this - 1) * 100), 'u': '%'})
        elif n.get('beat_vs_guide') is not None:
            cmp.append({'lab': '회사 전망 대비', 'd': n['beat_vs_guide'], 'u': '%'})
        if cur.get('yoy') is not None:
            cmp.append({'lab': '1년 전', 'd': cur['yoy'], 'u': '%'})
        if n.get('rev_yoy_prev') is not None:
            cmp.append({'lab': '지난 분기 성장률', 'v': f"{n['rev_yoy_prev']:+.1f}%", 'd': r1((cur.get('yoy') or 0) - n['rev_yoy_prev']), 'u': '%p'})
        res.append({'k': 'rev', 'name': '매출', 'en': 'Revenue', 'v': f"{fm(cur['rev'])}", 'u': U, 'cmp': cmp})
    if cur.get('gm') is not None:
        cmp = []
        if n.get('gm_chg_bp') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{cur['gm'] - n['gm_chg_bp'] / 100:.1f}%", 'd': r1(n['gm_chg_bp'] / 100), 'u': '%p'})
        if gm_next is not None and gm_ng is not None:
            cmp.append({'lab': '다음 분기 회사 전망(회사 기준 이익률)', 'v': f"{gm_ng:.1f}% → {gm_next:g}%", 'd': r1(gm_next - gm_ng), 'u': '%p', 'em': True})
        res.append({'k': 'gm', 'name': '총이익률', 'en': 'Gross margin · GAAP', 'v': f"{cur['gm']:.1f}", 'u': '%', 'cmp': cmp})
    if cur.get('om') is not None:
        cmp = []
        if len(Q) >= 5 and Q[-5].get('om') is not None:
            cmp.append({'lab': '1년 전', 'v': f"{Q[-5]['om']:.1f}%", 'd': r1(cur['om'] - Q[-5]['om']), 'u': '%p'})
        res.append({'k': 'om', 'name': '영업이익률', 'en': 'Operating margin · GAAP', 'v': f"{cur['om']:.1f}", 'u': '%', 'cmp': cmp})
    eps = n.get('eps_adj') or n.get('eps')
    if eps is not None:
        cmp = []
        if n.get('eps_adj') and n.get('eps') is not None:
            cmp.append({'lab': '회계 기준(GAAP)', 'v': f"${n['eps']:.2f}"})
        if len(Q) >= 5 and Q[-5].get('eps') and cur.get('eps'):
            cmp.append({'lab': '1년 전(GAAP)', 'v': f"${Q[-5]['eps']:.2f}", 'd': r1((cur['eps'] / Q[-5]['eps'] - 1) * 100) if Q[-5]['eps'] > 0 else None, 'u': '%'})
        res.append({'k': 'eps', 'name': '주당순이익', 'en': 'Adj. EPS' if n.get('eps_adj') else 'EPS · GAAP', 'v': f"{eps:.2f}", 'u': '$' if (n.get('eps_ccy') or 'USD') == 'USD' else n['eps_ccy'], 'cmp': cmp})
    if g_next and cur.get('rev'):
        res.append({'k': 'gnext', 'name': '다음 분기 매출 전망', 'en': 'Next-Q revenue guide', 'v': f"{fm(g_next)}", 'u': U,
                    'cmp': [{'lab': '이번 분기보다', 'd': r1((g_next / cur['rev'] - 1) * 100), 'u': '%'}] + ([{'lab': '방향', 'v': {'raise': '올림', 'cut': '내림', 'keep': '유지'}.get(n.get('guide_dir'), n.get('guide_dir'))}] if n.get('guide_dir') else [])})
    # ── 회사마다 다른 핵심 숫자(차트) ──
    kp = []
    if g_next and Q:
        ser = [[q['lab'], q['rev']] for q in Q[-4:] if q.get('rev')] + [['다음(전망)', g_next]]
        kp.append({'id': 'g', 'name': '매출과 다음 분기 전망', 'en': 'Revenue guide', 'v': f"{fm(g_next)}", 'u': U, 'ser': ser, 'dash_last': True,
                   'sub': f"이번 분기 {fm(cur['rev'])} → 전망 {fm(g_next)} ({(g_next / cur['rev'] - 1) * 100:+.1f}%)"})
    met = {}
    for (m, p), v in num.items():
        if m in SKIP_MET or m is None or not re.match(r'FY\d{4}Q\d$', p or ''):
            continue
        met.setdefault(m, {})[p] = v[-1]
    for m, per in sorted(met.items(), key=lambda kv: -len(kv[1])):
        if len(per) < 2 or len(kp) >= 4:
            continue
        mk = m.lower().replace(' ', '_')
        nm, en = MET.get(mk) or MET.get(mk.replace('segment:', '')) or MET.get(m) or (m.replace('segment:', '').replace('_', ' '), '')
        unit = list(per.values())[-1][2]
        conv = (lambda v: amt_eok(v, unit)) if (unit or '').upper().endswith(('_B', '_M')) else (lambda v: v)
        ser = [[f"{p[4:6]}.{p[-1]}Q", conv(per[p][1])] for p in sorted(per)]
        uu = U if (unit or '').upper().endswith(('_B', '_M')) else ('%' if unit == '%' else (unit or ''))
        last = ser[-1][1]
        kp.append({'id': 'm' + str(len(kp)), 'name': nm, 'en': en, 'v': f"{fm(last)}" if uu == U else f"{last:g}", 'u': uu, 'ser': ser,
                   'sub': f"콜 카드 {len(ser)}분기 · {per[sorted(per)[-1]][3] or ''}"[:70], 'src': '어닝콜(회사 발표 숫자)'})
    for key, nm, en in (('rpo', '수주 잔고', 'RPO'), ('capex', '설비투자', 'CapEx'), ('inv', '재고', 'Inventory'), ('ocf', '영업현금흐름', 'OCF')):
        if len(kp) >= 4:
            break
        if any(k.get('en') == en for k in kp):
            continue
        ser = [[q['lab'], q[key]] for q in Q if q.get(key) is not None]
        if len(ser) >= 3:
            kp.append({'id': key, 'name': nm, 'en': en, 'v': f"{fm(ser[-1][1])}", 'u': U, 'ser': ser[-6:],
                       'sub': f"{ser[-1][0]} 기준 · 1년 전 {fm(ser[-5][1])}" if len(ser) >= 5 else f"{ser[-1][0]} 기준", 'src': 'SEC XBRL'})
    # ── 3줄 ──
    kt = []
    if cur.get('rev'):
        sp = ''
        if n.get('rev_yoy_prev') is not None and cur.get('yoy') is not None:
            d = cur['yoy'] - n['rev_yoy_prev']
            sp = f"(지난 분기 {n['rev_yoy_prev']:+.1f}%보다 {'빨라짐' if d > 0.5 else '느려짐'})" if abs(d) > 0.5 else f"(지난 분기 {n['rev_yoy_prev']:+.1f}%와 비슷)"
        bt = f" 회사 전망보다 {n['beat_vs_guide']:+.1f}%." if n.get('beat_vs_guide') is not None else ''
        kt.append(f"매출 {fm(cur['rev'])}{U}, 1년 전보다 {cur['yoy']:+.1f}%{sp}.{bt}")
    if g_next and cur.get('rev'):
        kt.append(f"다음 분기 매출 전망 {fm(g_next)}{U}({(g_next / cur['rev'] - 1) * 100:+.1f}%)." + (f" {n['fy_change']}." if n.get('fy_change') else ''))
    elif C.get('claims'):
        kt.append(C['claims'][0].get('text', ''))
    v = C.get('verdict') or {}
    w = (C.get('warnings') or [None])[0]
    kt.append((f"볼 것: {w}" if w else f"판정 '{v.get('label', '')}': {v.get('line', '')}").rstrip('.') + '.')
    # ── 시그널(어떤 상황이면 켜지나) ──
    sig = []

    def S(t_, now, on, near):
        sig.append({'t': t_, 'now': now, 'st': 'on' if on else 'near' if near else 'off'})
    if n.get('rev_yoy_prev') is not None and cur.get('yoy') is not None:
        d = cur['yoy'] - n['rev_yoy_prev']
        S('매출 성장률이 지난 분기보다 5%p 넘게 느려지면', f"{n['rev_yoy_prev']:+.1f}% → {cur['yoy']:+.1f}%", d <= -5, d <= -2)
    if n.get('gm_chg_bp') is not None:
        S('총이익률이 1년 전보다 1%p 넘게 내려가면', f"{n['gm_chg_bp'] / 100:+.1f}%p", n['gm_chg_bp'] <= -100, n['gm_chg_bp'] <= -40)
    if gm_next is not None and gm_ng is not None:
        S('회사가 다음 분기 총이익률을 지금보다 낮게 말하면', f"{gm_ng:.1f}% → 약 {gm_next:g}%", gm_next < gm_ng - 0.3, gm_next < gm_ng + 0.3)
    if n.get('ar_yoy') is not None and cur.get('yoy') is not None:
        d = n['ar_yoy'] - cur['yoy']
        S('외상값(매출채권)이 매출보다 20%p 넘게 빨리 늘면', f"외상값 {n['ar_yoy']:+.0f}% · 매출 {cur['yoy']:+.0f}%", d >= 20, d >= 10)
    if n.get('inv_yoy') is not None and cur.get('yoy') is not None:
        d = n['inv_yoy'] - cur['yoy']
        S('재고가 매출보다 20%p 넘게 빨리 늘면', f"재고 {n['inv_yoy']:+.0f}% · 매출 {cur['yoy']:+.0f}%", d >= 20, d >= 10)
    if n.get('guide_dir'):
        S('회사가 다음 분기 전망을 낮추면', {'raise': '올림', 'cut': '내림', 'keep': '유지'}.get(n['guide_dir'], n['guide_dir']), n['guide_dir'] == 'cut', n['guide_dir'] == 'keep')
    if kdef.get('signals'):
        sig = kdef['signals'] + sig
    sig.sort(key=lambda s: {'on': 0, 'near': 1, 'off': 2}[s['st']])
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
                kept.append({'item': '매출', 'fq': p, 'guide': round(g), 'actual': round(a_), 'diff': r1((a_ / g - 1) * 100), 'unit': '%', 'ok': a_ >= g * 0.995})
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
    known = {cur.get('rev')} | {amt_eok(x[1], x[2]) for v in num.values() for x in v if amt_eok(x[1], x[2])}
    for v in gd.values():
        for x in v:
            known.add(amt_eok(x[1], x[2]) if x[1] is not None else parse_eok(x[3]))
    for g in C.get('guide') or []:
        known.add(parse_eok(g.get('value')))
    known.discard(None)
    fixes = 0

    def fx(s):
        nonlocal fixes
        t2, k_ = old.unit_fix(s or '', known)
        fixes += k_
        return t2
    prep = []
    for p in C.get('prepared') or []:
        ko = fx(p.get('ko'))
        if p.get('by') and ko.startswith(p['by']):
            ko = re.sub(r'^\S+\([^)]*\)\s*(은|는|이|가)\s*', '', ko)
        prep.append({'title': p.get('topic'), 'by': p.get('by'), 'line': ko, 'nums': nums_in(ko)})
    deep = C.get('deep') or {}
    tmap = {nn: tp['t'] for tp in deep.get('topics', []) for nn in tp.get('n', [])}
    tone = {tp['t']: tp.get('tone') for tp in deep.get('topics', [])}
    dodge = {d['n']: d for d in deep.get('dodged', [])}
    qs = {}
    for q in C.get('qs') or []:
        e = qs.get(q['n'])
        if e:
            e['q'] += ' ' + (q.get('q_ko') or '')
            continue
        tp = tmap.get(q['n']) or q.get('topic') or '그 밖'
        qs[q['n']] = {'n': q['n'], 'topic': tp, 'tone': tone.get(tp, ''), 'who': ' · '.join(x for x in (q.get('asker'), q.get('firm')) if x),
                      'q': q.get('q_ko') or '', 'dodged': q['n'] in dodge, 'why': (dodge.get(q['n']) or {}).get('why')}
    qs = list(qs.values())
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
        links.append({'t': tk, 'ko': ko_of(R, tk), 'kind': kd, 'rel': {'customer': '고객', 'supplier': '공급처', 'partner': '협력사', 'rival': '경쟁사'}[kd] + (' · 양쪽이 확인' if L.get('conf') == 'confirmed' else ' · 한쪽이 언급'), 'why': L.get('line', ''),
                      'src': '양쪽 회사 콜·10-K' if L.get('conf') == 'confirmed' else '한쪽 회사 콜', 'w': 2 if L.get('conf') == 'confirmed' else 1.4})
    ch = next((c for c in chains['chains'] if c['id'] == C.get('chain')), None)
    if ch and len(links) < 8:   # 같은 마디 = 같은 일감 경쟁(자동)
        for st in ch['steps']:
            for nd in st['nodes']:
                if nd['id'] == C.get('node'):
                    for tk in nd.get('tickers', []):
                        if tk != t and tk not in seen and tk in R['companies'] and len(links) < 10:
                            seen.add(tk)
                            links.append({'t': tk, 'ko': ko_of(R, tk), 'kind': 'rival', 'rel': f"같은 마디({nd['name']})", 'why': f"사슬 '{ch['name']}'의 같은 마디 — {nd.get('role', '')}",
                                          'src': '사슬 지도(자동)', 'w': 1})
    for L in links:
        c2 = R['companies'].get(L['t']) or {}
        n2 = c2.get('numbers') or {}
        ok = c2.get('status') == 'reported'
        L.update(ko=L.get('ko') or c2.get('ko') or L['t'], yoy=n2.get('rev_yoy') if ok else None, fq=c2.get('fq') if ok else None,
                 state=(c2.get('signal') or {}).get('state') if ok else None, say=(c2.get('signal') or {}).get('say') if ok else None,
                 tight=(c2.get('signal') or {}).get('short_supply') if ok else None, d1x=(c2.get('reaction') or {}).get('d1_excess') if ok else None,
                 call_date=c2.get('call_date') if ok else None, page=bool(ok and (c2.get('call_date') or '') >= SINCE))
    after = [L for L in links if (L.get('call_date') or '') > C['call_date']]
    nm = lambda ks: '·'.join([L['ko'] for L in links if L['kind'] in ks][:4])
    acc = [L for L in links if L.get('state') == 'accel']
    tight = [L for L in links if L.get('tight')]
    if kdef.get('line1'):
        line1 = kdef['line1']
    else:
        parts = []
        if nm(('customer',)):
            parts.append(f"{C.get('ko')}에 돈을 주는 쪽은 {nm(('customer',))}")
        if nm(('supplier',)):
            parts.append(f"{C.get('ko')}가 돈을 주는 쪽은 {nm(('supplier',))}")
        if nm(('rival',)):
            parts.append(f"같은 일감을 두고 {nm(('rival',))}와 겨룬다")
        rep = [L for L in links if L.get('yoy') is not None]
        tail = f" 이어진 {len(rep)}곳 중 {len(acc)}곳은 성장이 빨라지는 중이고{f', {len(tight)}곳은 공급이 모자란다고 말했다' if tight else ''}." if rep else ''
        line1 = (', '.join(parts) + '.' if parts else '') + tail
    reads = kdef.get('reads') or []
    if not reads:
        cust = [L for L in links if L['kind'] == 'customer']
        sup = [L for L in links if L['kind'] == 'supplier' and L.get('yoy') is not None]
        riv = [L for L in links if L['kind'] == 'rival' and L.get('yoy') is not None]
        if cust:
            reads.append(['고객 쪽', f"고객 {len(cust)}곳 — " + ', '.join(f"{L['ko']} {L['yoy']:+.0f}%" if L.get('yoy') is not None else L['ko'] for L in cust[:4]) + '. 고객 성장이 꺾이면 이 회사 주문도 따라 꺾인다.'])
        if sup:
            reads.append(['공급 쪽', f"공급처 {len(sup)}곳 매출 " + ' · '.join(f"{L['ko']} {L['yoy']:+.0f}%" for L in sup[:4]) + (f" — {len([L for L in sup if L.get('tight')])}곳이 '공급이 모자란다'고 말함." if any(L.get('tight') for L in sup) else '.')])
        if riv and cur.get('yoy') is not None:
            faster = [L for L in riv if L['yoy'] > cur['yoy']]
            reads.append(['경쟁 쪽', f"같은 일감 {len(riv)}곳 중 {len(faster)}곳이 {C.get('ko')}({cur['yoy']:+.0f}%)보다 빨리 컸다" + (f": {', '.join(L['ko'] for L in faster[:3])}." if faster else '.')])
        if after:
            reads.append(['그 뒤 발표', f"{C.get('ko')} 발표 뒤에 {', '.join(L['ko'] for L in after[:5])}가 실적을 냈다 — 이 선은 그 숫자로 다시 그려졌다."])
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
                            'tight': (c2.get('signal') or {}).get('short_supply'), 'page': (c2.get('call_date') or '') >= SINCE})
            row.append({'id': nd['id'], 'name': nd['name'], 'role': nd.get('role'), 'temp': nt.get(f"{ch['id']}/{nd['id']}"), 'cos': cos, 'me': t in nd.get('tickers', [])})
        steps.append(row)
    webd = make_web(ch, steps, web)
    D = {'t': t, 'ko': C.get('ko'), 'en': C.get('en'), 'fq': C['fq'], 'period': C.get('period'), 'call_date': C['call_date'], 'U': U,
         'sector': C.get('sector_ko'), 'node': C.get('node'), 'reaction': C.get('reaction'), 'verdict': C.get('verdict'),
         'kt': kdef.get('kt') or kt, 'res': res, 'kpi': kp, 'Q': Q, 'g_next': g_next, 'sig': sig, 'kept': kept, 'gmove': gmove,
         'warnings': [fx(w) for w in C.get('warnings') or []], 'claims': C.get('claims') or [], 'watch': [fx(w) for w in C.get('watch') or []],
         'risk_new': [fx(w) for w in C.get('risk_new') or []], 'changed': [dict(c, text=fx(c.get('text'))) for c in C.get('changed') or []],
         'call_line': C.get('call_line'), 'prep': prep, 'qs': qs, 'qa_call': C.get('qa_call'), 'next_date': C.get('next_date'),
         'links': links, 'line1': line1, 'reads': reads[:4], 'after': [L['ko'] for L in after],
         'chain': {'id': (ch or {}).get('id'), 'name': (ch or {}).get('name'), 'q': (ch or {}).get('question')}, 'web': webd,
         'tenq': C.get('tenq'), 'unit_fixes': fixes, 'built': R.get('built_at'),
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


def front(R, chains, web, out_list):
    """첫 화면 자료: 발표 일정 · 선 차례 · 면 차례."""
    rows = []
    for t, c in R['companies'].items():
        n = c.get('numbers') or {}
        rows.append({'t': t, 'ko': c.get('ko'), 'chain': c.get('chain'), 'node': c.get('node'), 'status': c.get('status'), 'call_date': c.get('call_date'),
                     'next_date': c.get('next_date'), 'fq': c.get('fq'), 'yoy': n.get('rev_yoy') if n.get('rev_yoy') is not None else ((c.get('history') or [{}])[-1].get('yoy') if c.get('status') == 'reported' else None), 'verdict': (c.get('verdict') or {}).get('label'),
                     'vtag': (c.get('verdict') or {}).get('tag'), 'd1x': (c.get('reaction') or {}).get('d1_excess'), 'state': (c.get('signal') or {}).get('state'),
                     'page': t in out_list, 'nlinks': len(c.get('links') or [])})
    nt = R.get('node_temp') or {}
    chs = []
    for ch in chains['chains']:
        steps = []
        for st in ch['steps']:
            row = []
            for nd in st['nodes']:
                cos = [{'t': tk, 'ko': R['companies'][tk].get('ko'), 'yoy': (R['companies'][tk].get('numbers') or {}).get('rev_yoy'),
                        'state': (R['companies'][tk].get('signal') or {}).get('state'), 'tight': (R['companies'][tk].get('signal') or {}).get('short_supply'),
                        'page': tk in out_list}
                       for tk in nd.get('tickers', []) if tk in R['companies'] and R['companies'][tk].get('status') == 'reported']
                row.append({'id': nd['id'], 'name': nd['name'], 'role': nd.get('role'), 'temp': nt.get(f"{ch['id']}/{nd['id']}"), 'cos': cos, 'me': False})
            steps.append(row)
        w = make_web(ch, steps, web)
        hot = sorted([n_ for n_ in w['nodes'] if n_.get('temp')], key=lambda n_: -n_['temp']['score'])
        chs.append({'id': ch['id'], 'name': ch['name'], 'q': ch.get('question'), 'web': w, 'hot': [[n_['name'], n_['temp']['score'], n_['temp']['phase']] for n_ in hot[:3]],
                    'n': sum(len(n_['cos']) for n_ in w['nodes'])})
    return {'rows': rows, 'chains': chs, 'asof': R.get('asof'), 'built': R.get('built_at'), 'season': R.get('season_line')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--radar', default=os.path.join(HUB, 'radar', 'index.html'))
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--out', default=os.path.join(HUB, 'radar', 'v3'))
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--since', default=SINCE)
    ap.add_argument('--json', help='회사 자료 json을 이 폴더에(점검용)')
    ap.add_argument('--pool', help='데이터풀: 회사·분기마다 자료 json을 <pool>/<T>/<fq>.json에 쌓는다(같은 분기는 새것으로)')
    ap.add_argument('--private', help='비공개 자료 폴더(답 요지·번역) — 허브 밖 --out에만 쓴다')
    a = ap.parse_args()
    R = old.load_R(a.radar)
    chains = json.load(open(os.path.join(HUB, 'core', 'radar', 'chains.json'), encoding='utf-8'))
    web = json.load(open(os.path.join(HERE, 'web.json'), encoding='utf-8'))
    K = json.load(open(os.path.join(HERE, 'kpi.json'), encoding='utf-8'))
    T = [t for t, c in R['companies'].items() if c.get('status') == 'reported' and (c.get('call_date') or '') >= a.since]
    if a.only:
        T = [t for t in T if t in a.only]
    tpl = open(os.path.join(HERE, 'company.html'), encoding='utf-8').read()
    os.makedirs(os.path.join(a.out, 'c'), exist_ok=True)
    bad = []
    for t in sorted(T):
        try:
            D = build(t, R, a.ledger, chains, web, K)
        except Exception as e:  # noqa: BLE001 — 한 회사가 깨져도 나머지는 만든다
            bad.append(f'{t}: {type(e).__name__} {e}')
            continue
        if a.private:
            if os.path.abspath(a.out).startswith(HUB):
                sys.exit('비공개판은 허브 안에 쓰지 않는다 — --out을 허브 밖으로')
            add_private(D, a.ledger, a.private)
        if a.json:
            os.makedirs(a.json, exist_ok=True)
            json.dump(D, open(os.path.join(a.json, f'{t}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if a.pool:
            os.makedirs(os.path.join(a.pool, t), exist_ok=True)
            json.dump(D, open(os.path.join(a.pool, t, f"{D['fq']}.json"), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        open(os.path.join(a.out, 'c', f'{t}.html'), 'w', encoding='utf-8').write(
            tpl.replace('/*__D__*/{}', js).replace('__TITLE__', f"{D['ko']} {D['period'] or ''} — 실적 레이더"))
    F = front(R, chains, web, [t for t in T if f'{t}: ' not in ' '.join(bad)])
    ftpl = open(os.path.join(HERE, 'front.html'), encoding='utf-8').read()
    open(os.path.join(a.out, 'index.html'), 'w', encoding='utf-8').write(ftpl.replace('/*__F__*/{}', json.dumps(F, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
    if not a.private:  # 다른 앱(브리프·TOP100·석코노미)이 새 틀 주소를 찾는 목록 — 숫자 없이 주소·분기만
        ok = [t for t in sorted(T) if f'{t}: ' not in ' '.join(bad)]
        pg = {'v': 1, 'about': '실적 레이더 새 틀(회사 7탭) 주소 — 티커 → 쪽. 탭: #p1 실적 · #p4 어닝콜 · #p6 선 · #p7 면',
              'pages': {t: {'url': f'/radar/v3/c/{t}.html', 'call_date': (R['companies'][t].get('call_date') or '')} for t in ok}}
        json.dump(pg, open(os.path.join(a.out, 'pages.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'v3: 회사 {len(T) - len(bad)}곳 · 첫 화면 → {a.out}' + (f' · 실패 {len(bad)}: ' + ' | '.join(bad) if bad else ''))
    return 1 if bad and len(bad) == len(T) else 0


if __name__ == '__main__':
    sys.exit(main())
