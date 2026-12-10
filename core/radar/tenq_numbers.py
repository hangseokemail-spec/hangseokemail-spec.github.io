#!/usr/bin/env python3
"""실적 레이더 '10-Q 정독' 숫자 뽑기 — 10-Q 본문 인라인 XBRL에서 값·태그·쪽 번호를 코드로(AI 0, 손으로 친 숫자 0).

석스님 12/10 07:25 "엔비디아 10q 꼼곰하게 잘 보고 실적 레이더에 넣어주고" (B 일감 20261210-0730).
sec_ixbrl.py(부문·지역·고객 몇 칸)로는 주석의 약정·보증·재고 갈래·쪽 번호가 안 나와 따로 둔다.

  python3 core/radar/tenq_numbers.py NVDA --fetch --cache <비공개 작업 폴더>   # SEC에서 원문을 받아(공개 허브에 안 올림)
      → core/radar/tenq/NVDA-FY2027Q3.num.json (숫자·태그·쪽만, 원문 문장 없음)

항목마다 {now, prev(직전 분기), yago(1년 전), src: {now: {tag, page, doc}}} — 셈한 값(calc)은 식을 같이 적는다.
회사별 뽑을 칸은 SPEC. 태그가 없는 칸은 그 쪽 글자에서 정규식으로 찾고 tag='text'로 표시한다.
"""
import argparse, html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'
A = 'https://www.sec.gov/Archives/edgar/data/1045810/'
SPEC = {'NVDA': {
    'key': 'NVDA-FY2027Q3', 'form': '10-Q', 'filed': '2026-12-09',
    'docs': {  # 이름: (끝 날짜, 주소)
        'now': ('2026-10-25', A + '000104581026000101/nvda-20261025.htm'),
        'prev': ('2026-07-26', A + '000104581026000075/nvda-20260726.htm'),
        'yago': ('2025-10-26', A + '000104581025000230/nvda-20251026.htm'),
        'q1': ('2026-04-26', A + '000104581026000052/nvda-20260426.htm'),
        'pr': ('2026-11-17', A + '000104581026000088/q3fy27cfocommentary.htm')},
    'q0': {'now': '2026-07-27', 'prev': '2026-04-27', 'yago': '2025-07-28', 'q1': '2026-01-26'},   # 분기 첫날
    'y0': {'now': '2026-01-26', 'prev': '2026-01-26', 'yago': '2025-01-27', 'q1': '2026-01-26'},   # 회계연도 첫날
}}
# 숫자가 아닌 근거 문장이 있는 쪽(글자로 찾음 — 문장은 저장하지 않고 쪽 번호만)
CITES = {'NVDA': {
    'ctl_bad': r'disclosure controls and procedures.{0,80}were not effective', 'withdraw': r'should no longer be relied upon', 'no_misstate': r'did not result in a misstatement of our previously issued', 'more_weak': r'we may identify additional control deficiencies',
    'ext_terms': r'extended payment terms on large multi-quarter agreements', 'terms': r'longer payment terms ranging from', 'multi_year': r'extended payment terms or other arrangements under large, multi-year',
    'supply': r'increasing supply commitments to', 'cancel': r'these agreements may be cancelable', 'neo_delay': r'neoclouds in particular have experienced', 'neo_cond': r'Our commitments take effect only if the neoclouds',
    'guar_start': r'first of which is originally scheduled for fiscal year 2029', 'guar_paid': r'we have not made any payments related to our guarantees', 'guar_sub': r'these rights may be subordinated',
    'ai_conc': r'Our investments are concentrated in the AI ecosystem', 'h200_stop': r'we are no longer shipping H200', 'bis': r'effective November 19, 2026', 'tw': r'We continue to review certain Taiwan deliveries', 'tw_fine': r'reasonably possible and could be material',
    'indirect': r'some individually representing 10% or more', 'one_ai': r'one AI research and deployment company contributed', 'own_chip': r'customers develop their own internal solution', 'rubin_gm': r'reflecting the initial Rubin ramp',
    'resid': r'limited residual-value support', 'tech_obs': r'rapid technological change reduce the value of the equipment', 'local': r'moratoria and other restrictions on data center', 'gov': r'Government entities, including the SEC',
    'clearance': r'compliance with such obligations and of our processes and protocols for obtaining and maintaining USG clearances', 'suits': r'putative securities class action lawsuit was filed', 'china_row': r'China \(including Hong Kong\) is comprised of a large OEM',
    'rein': r'our Board of Directors reinstated Mr\. Huang', 'hearing': r'on December 10, 2026, Mr\. Huang will be providing', 'impair': r'in impairment losses on non-marketable securities', 'divert': r'may divert, reexport, transfer or use'}}
# id: (태그, 종류 q 분기·y 누적·i 시점, 차원에 꼭 들어갈 낱말들)
TAGS = {
    'rev': ('Revenues', 'q', ()), 'cogs': ('CostOfRevenue', 'q', ()), 'gp': ('GrossProfit', 'q', ()), 'ni': ('NetIncomeLoss', 'q', ()),
    'oi': ('OperatingIncomeLoss', 'q', ()), 'other_inc': ('NonoperatingIncomeExpense', 'q', ()), 'pretax': ('IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'q', ()),
    'ar': ('AccountsReceivableNetCurrent', 'i', ()), 'inv': ('InventoryNet', 'i', ()), 'inv_raw': ('InventoryRawMaterialsNetOfReserves', 'i', ()),
    'inv_wip': ('InventoryWorkInProcessNetOfReserves', 'i', ()), 'inv_fin': ('InventoryFinishedGoodsNetOfReserves', 'i', ()),
    'ocf_y': ('NetCashProvidedByUsedInOperatingActivities', 'y', ()), 'capex_y': ('PaymentsToAcquireProductiveAssets', 'y', ()),
    'ni_y': ('NetIncomeLoss', 'y', ()), 'rev_y': ('Revenues', 'y', ()), 'ar_chg_y': ('IncreaseDecreaseInAccountsReceivable', 'y', ()),
    'eqbuy_y': ('PaymentsToAcquireEquitySecurities', 'y', ()), 'buyback': ('StockRepurchasedAndRetiredDuringPeriodValue', 'q', ()),
    'tax_r': ('EffectiveIncomeTaxRateContinuingOperations', 'q', ()),
    'priv': ('NonMarketableSecurities', 'i', ()), 'priv_bs': ('EquitySecuritiesWithoutReadilyDeterminableFairValueAmount', 'i', ()),
    'debt': ('LongTermDebtNoncurrent', 'i', ()), 'inv_writedown': ('InventoryWriteDown', 'q', ()),
    'us': ('Revenues', 'q', ('country:US',)), 'taiwan': ('Revenues', 'q', ('country:TW',)), 'china': ('Revenues', 'q', ('ChinaIncludingHongKong',)),
}


def fetch(url, path):
    if not os.path.exists(path):
        b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90).read()
        open(path, 'wb').write(b)
        time.sleep(0.3)
    return open(path, encoding='utf-8', errors='ignore').read()


def facts(t):
    """→ [{tag, start, end, dims, v, page}] — page는 10-Q 아래 찍힌 쪽 번호(쪽 나눔 수)."""
    ctx = {}
    for m in re.finditer(r'<xbrli:context id="([^"]+)">(.*?)</xbrli:context>', t, re.S):
        b = m[2]
        g = lambda k: (re.search(rf'<xbrli:{k}>([^<]+)<', b) or [None, None])[1]
        ctx[m[1]] = (g('startDate'), g('endDate') or g('instant'), [x[0] + '=' + x[1] for x in re.findall(r'dimension="([^"]+)">\s*([^<\s]+)', b)])
    out, page = [], 0
    for m in re.finditer(r'<hr[^>]*page-break-after[^>]*>|<ix:nonFraction([^>]*)>(.*?)</ix:nonFraction>', t, re.S | re.I):
        if m[1] is None:
            page += 1
            continue
        at = dict(re.findall(r'([\w:-]+)="([^"]*)"', m[1]))
        txt = html.unescape(re.sub(r'<[^>]+>', '', m[2])).replace(',', '').strip()
        try:
            v = 0.0 if txt in ('—', '-', '') else float(txt)
        except ValueError:
            continue
        v *= 10 ** int(at.get('scale') or 0)
        if at.get('sign') == '-':
            v = -v
        s, e, d = ctx.get(at.get('contextRef'), (None, None, []))
        out.append({'tag': at['name'], 'start': s, 'end': e, 'dims': d, 'v': v, 'page': page})
    return out


def pages(t):
    """쪽 번호 → 글자."""
    t = re.sub(r'(?is)<ix:header.*?</ix:header>', ' ', t)
    ps = re.split(r'(?i)<hr[^>]*page-break-after[^>]*>', t)
    cl = lambda s: re.sub(r'(?<=\d) (?=%)|(?<=\$) (?=\d)', '', re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))))
    return [cl(p) for p in ps]


def offset(ps):
    """쪽 나눔 수 → 아래 찍힌 쪽 번호로 바꿀 차이(표지를 따로 세는 10-Q가 있어 분기마다 다름)."""
    from collections import Counter
    c = Counter(int(m[1]) - i for i, p in enumerate(ps) for m in [re.search(r'(?:^|\s)(\d{1,3})\s*$', p)] if m)
    return c.most_common(1)[0][0] if c else 0


def near(d1, d2, n=1):
    import datetime as D
    return bool(d1 and d2) and abs((D.date.fromisoformat(d1) - D.date.fromisoformat(d2)).days) <= n


def pick(fs, tag, kind, dims, end, q0, y0):
    for f in fs:
        if f['tag'].split(':')[-1] != tag or f['end'] != end:
            continue
        if kind == 'i' and f['start'] or kind == 'q' and not near(f['start'], q0) or kind == 'y' and not near(f['start'], y0):
            continue
        if dims and not all(any(w in d for d in f['dims']) for w in dims) or not dims and f['dims'] or dims and len(f['dims']) != len(dims):
            continue
        return f
    return None


def text_num(ps, rx, scale=1.0):
    for i, p in enumerate(ps):
        m = re.search(rx, p)
        if m:
            return [float(x.replace(',', '')) * scale for x in m.groups()], i
    return None, None


# 태그가 없거나 여러 값이 한 문장인 칸: id → (문서들, 정규식, 배율)
B = 1e9
GEO_NOW = {'us', 'taiwan', 'china', 'dc', 'hyper', 'acie'}   # 1년 전 값도 이번 10-Q의 비교 칸에서 뽑는 것
TEXT = {
    'ar_top': (r'direct customers accounted for ([\d%, and]+?) of our accounts receivable balance as of', None),
    'rev_top': (r'For the (?:first|second|third) quarter of fiscal year 2027, \w+ direct customers? represented ([\d%, and]+?) of total revenue', None),
    'rev_top_yago': (r'For the third quarter of fiscal year 2026, \w+ direct customers? represented ([\d%, and]+?) of total revenue', None),
}
ROW = lambda name: name + r'(?: \(\d\))?((?: \|? ?\$? ?(?:[\d.,]+|—)){7})'


def lst(s):
    return [float(x) for x in re.findall(r'(\d+)%', s)]


def build(tk, cache):
    S = SPEC[tk]
    os.makedirs(cache, exist_ok=True)
    raw = {k: fetch(u, os.path.join(cache, u.rsplit('/', 1)[1])) for k, (e, u) in S['docs'].items()}
    F = {k: facts(v) for k, v in raw.items() if k != 'pr'}
    P = {k: pages(v) for k, v in raw.items()}
    OFF = {k: offset(v) for k, v in P.items()}
    N = {}

    def put(i, d, v, tag, page, f=None):
        page += OFF.get('now' if d == 'yago' and i in GEO_NOW else d, 0)
        N.setdefault(i, {'src': {}})[d] = v
        N[i]['src'][d] = {'tag': tag, 'page': page, **({'period': f"{f['start'] or ''}~{f['end']}".lstrip('~'), **({'dims': f['dims']} if f['dims'] else {})} if f else {})}

    for i, (tag, kind, dims) in TAGS.items():
        for d in ('now', 'prev', 'yago', 'q1'):
            f = pick(F[d], tag, kind, dims, S['docs'][d][0], S['q0'][d], S['y0'][d])
            if f:
                put(i, d, f['v'], f['tag'], f['page'], f)
        if dims:   # 지역은 이번 10-Q의 1년 전 칸(기준이 바뀌면 다시 셈한 값)
            f = pick(F['now'], tag, kind, dims, S['docs']['yago'][0], S['q0']['yago'], S['y0']['yago'])
            if f:
                put(i, 'yago', f['v'], f['tag'], f['page'], f)
    # 시장 갈래 매출(차원 이름이 회사 것) — 표 글자로
    for i, name in (('dc', 'Data Center'), ('hyper', 'Hyperscale'), ('acie', 'AI Clouds, Industrial, & Enterprise')):
        for d in ('now', 'prev'):
            v, pg = text_num(P[d], r'Revenue by Market Platform.{0,40}?' + ('' if i == 'dc' else r'.{0,400}?') + re.escape(name) + r' \$? ?([\d,]{5,}) \$? ?([\d,]{5,})', 1e6)
            if v:
                put(i, d, v[0], 'text', pg)
                if d == 'now':
                    put(i, 'yago', v[1], 'text', pg)
    for i, (rx, _) in TEXT.items():
        for d in ('now', 'prev', 'q1', 'yago'):
            for pg, p in enumerate(P[d]):
                m = re.search(rx, p)
                if m:
                    put(i, d, lst(m[1]), 'text', pg)
                    break
    # 약정 표(10억 달러) — 남은 올해·FY28·FY29·FY30·FY31·그 뒤·합
    for i, name, docs in (('c_supply', 'Supply and capacity', ('now', 'prev')), ('c_cloud', 'Cloud service agreements', ('now', 'prev')),
                          ('c_lease', 'Data center leases not commenced', ('now', 'prev')), ('c_equity', 'Equity investments', ('now', 'prev')),
                          ('c_neo', r'(?:Neocloud cloud service agreements|AI cloud agreements)', ('now', 'prev')), ('c_total', 'Total', ('now', 'prev'))):
        for d in docs:
            for pg, p in enumerate(P[d]):
                if 'Future commitments by fiscal year' not in p and i != 'c_neo' or i == 'c_neo' and 'commitments by fiscal year' not in p:
                    continue
                seg = p[p.index('commitments by fiscal year'):]
                m = re.search(ROW(name), seg)
                if m:
                    xs = [0.0 if x == '—' else float(x.replace(',', '')) * B for x in re.findall(r'[\d.,]+|—', m[1])]
                    put(i, d, xs[6], 'text', pg)
                    N[i].setdefault('years', {})[d] = xs
                    break
    one = [  # (id, 문서, 정규식, 배율)
        ('g_total', 'now', r'Power and systems credit support guarantees \$? ?[\d.]+ Total \$ ?([\d.]+)', B), ('g_sb', 'now', r'SB Energy Corp\. credit support guarantees \$? ?([\d.]+)', B),
        ('g_neo', 'now', r'Land, power, and shell guarantees for neoclouds \$ ?([\d.]+)', B), ('g_pow', 'now', r'Power and systems credit support guarantees \$? ?([\d.]+)', B),
        ('g_total', 'prev', r'SB Energy Corp\. guarantees.{0,60}?Total \$ ?([\d.]+)', B), ('g_total', 'q1', r'maximum gross exposure under all agreements is \$([\d.]+) billion', B),
        ('g_total', 'yago', r'maximum gross exposure is \$([\d,]+) million', 1e6),
        ('eq_total', 'now', r'equity investments of \$([\d.]+) billion and equity investment commitments of', B), ('eq_after', 'now', r'through December 7, 2026, \$([\d.]+) billion of new marketable', B),
        ('impair_q', 'now', r'including impairment of \$([\d.]+) billion\. Gains from equity securities, net, for the first nine', B),
        ('hopper_cn', 'now', r'Hopper products revenue to China during the quarter was \$([\d.]+) billion', B), ('h200_charge', 'now', r'incurred a \$([\d.]+) billion charge associated with H200', B),
        ('prepaid_sup', 'now', r'had \$([\d.]+) billion of prepaid assets with certain suppliers', B), ('gain_nov', 'now', r'estimated unrealized gain of \$([\d.]+) billion', B),
        ('ocf_yago', 'pr', r'Cash flow from operating activities was \$[\d.]+ billion, up from \$([\d.]+) billion a year ago', B), ('settle', 'now', r'We recognized an expense of \$([\d.]+) million for the estimated settlement', 1e6), ('px_low', 'now', r'to a low of \$([\d.]+) per share', 1), ('px_high', 'now', r'high of \$([\d.]+) to a low', 1),
        ('gw', 'now', r'leases for approximately ([\d.]+) gigawatts of IT load', 1), ('gm_net', 'now', r'unfavorable impact of ([\d.]+)% and [\d.]+% in the third quarter and first nine months of fiscal year 2027', 1),
        ('terms_lo', 'now', r'longer payment terms ranging from (\d+) days up to one year', 1), ('rel_prov', 'now', r'provision release of \$(\d+) million and \$\d+ million for the third quarter and first nine months of fiscal year 2027', 1e6),
        ('guide_rev', 'pr', r'Revenue is expected to be \$([\d.]+) billion', B), ('guide_gm_lo', 'pr', r'gross margins are expected to be between ([\d.]+)%', 1), ('guide_gm_hi', 'pr', r'gross margins are expected to be between [\d.]+% and ([\d.]+)%', 1),
    ]
    for i, d, rx, sc in one:
        v, pg = text_num(P[d], rx, sc)
        if v:
            put(i, 'now' if d == 'pr' else d, v[0], 'text' if d != 'pr' else 'text(CFO 해설 11/17)', pg if d != 'pr' else pg + 1 - OFF.get('now', 0))
    try:   # 2028 회계연도 전망은 10-Q에 없어 11/17 콜(공개 레이더 카드의 '회사가 내놓은 전망')에서
        t = open(os.path.join(HERE, '..', '..', 'radar', 'index.html'), encoding='utf-8').read()
        R, _ = json.JSONDecoder().raw_decode(t[t.index('const R = ') + 10:])
        for x in R['companies'][tk].get('guide') or []:
            ns = [float(v) for v in re.findall(r'([\d.]+)%', x['value'])]
            if '2028' in x['item'] and ns:
                N['g28_growth' if '성장률' in x['item'] else 'g28_gm'] = {'now': sum(ns) / len(ns), 'src': {'now': {'tag': '11/17 콜 전망(레이더 카드)', 'page': None}}}
    except (OSError, ValueError, KeyError):
        pass
    calc(N)
    cites = {}
    for k, rx in CITES.get(tk, {}).items():
        pg = [i + OFF['now'] for i, p in enumerate(P['now']) if re.search(rx, p)]
        if not pg:
            raise SystemExit(f'근거 문장을 못 찾음: {k}')
        cites[k] = pg
    bad = [x for x in ('rev', 'ar', 'inv', 'inv_fin', 'cogs', 'ocf_y', 'c_supply', 'g_total', 'ar_top', 'rev_top', 'china', 'eq_total') if 'now' not in N.get(x, {})]
    if bad:
        raise SystemExit(f'못 뽑은 칸: {bad}')
    return {'key': S['key'], 'ticker': tk, 'form': S['form'], 'filed': S['filed'], 'period_end': S['docs']['now'][0],
            'docs': {k: {'end': e, 'url': u} for k, (e, u) in S['docs'].items()}, 'unit': '달러(비율·일수·GW는 그대로)', 'num': N, 'cites': cites}


def calc(N):
    """셈한 값 — 식을 함께 적는다."""
    def c(i, d, v, how):
        N.setdefault(i, {'calc': how, 'src': {}})[d] = v
    g = lambda i, d: N.get(i, {}).get(d)
    for d in ('now', 'prev', 'yago', 'q1'):
        if g('ar', d) and g('rev', d):
            c('dso', d, g('ar', d) / g('rev', d) * 91, '매출채권 ÷ 분기 매출 × 91일')
        if g('inv', d) and g('cogs', d):
            c('dio', d, g('inv', d) / g('cogs', d) * 91, '재고 ÷ 분기 매출원가 × 91일')
        if g('gp', d) and g('rev', d):
            c('gm', d, g('gp', d) / g('rev', d) * 100, '매출총이익 ÷ 매출')
        if g('ocf_y', d) and g('ni_y', d):
            c('cash_conv_y', d, g('ocf_y', d) / g('ni_y', d) * 100, '누적 영업현금흐름 ÷ 누적 순이익')
        for t in ('ar_top', 'rev_top', 'rev_top_yago'):
            if g(t, d):
                c(t + '_sum', d, sum(g(t, d)), '10% 넘는 직접 고객 비중 합')
                c(t + '_n', d, len(g(t, d)), '10% 넘는 직접 고객 수')
        if g('china', d) and g('rev', d):
            c('china_pct', d, g('china', d) / g('rev', d) * 100, '중국(홍콩 포함) 본사 고객 매출 ÷ 매출')
        if g('other_inc', d) and g('pretax', d):
            c('other_pct', d, g('other_inc', d) / g('pretax', d) * 100, '영업 외 이익 ÷ 세전 이익')
    for d in ('now', 'yago'):
        if g('tax_r', d):
            c('tax', d, g('tax_r', d) * 100, '실효 세율')
    if g('ocf_yago', 'now'):
        N.setdefault('ocf', {'calc': '9개월 누적 − 6개월 누적(1년 전은 CFO 해설 11/17)', 'src': {}})['yago'] = N.pop('ocf_yago')['now']
    for i in ('ocf', 'capex'):
        if g(i + '_y', 'now') and g(i + '_y', 'prev'):
            c(i, 'now', g(i + '_y', 'now') - g(i + '_y', 'prev'), '9개월 누적 − 6개월 누적')
        if g(i + '_y', 'prev') and g(i + '_y', 'q1'):
            c(i, 'prev', g(i + '_y', 'prev') - g(i + '_y', 'q1'), '6개월 누적 − 1분기')
    if g('ocf', 'now'):
        c('ocf_ni', 'now', g('ocf', 'now') / g('ni', 'now') * 100, '분기 영업현금흐름 ÷ 순이익')
        c('ocf_ni', 'prev', g('ocf', 'prev') / g('ni', 'prev') * 100, '분기 영업현금흐름 ÷ 순이익')
    for i in ('rev', 'ar', 'inv', 'inv_raw', 'inv_fin', 'inv_wip', 'c_supply', 'c_total', 'c_neo', 'c_lease', 'hyper', 'acie', 'dc', 'china', 'taiwan', 'priv', 'priv_bs'):
        if g(i, 'now') and g(i, 'prev'):
            c(i + '_qoq', 'now', (g(i, 'now') / g(i, 'prev') - 1) * 100, '직전 분기 대비')
        if g(i, 'now') and g(i, 'yago'):
            c(i + '_yoy', 'now', (g(i, 'now') / g(i, 'yago') - 1) * 100, '1년 전 대비')
    for a, b, i, how in (('ar_qoq', 'rev_qoq', 'ar_gap_q', '매출채권 증가율 − 매출 증가율(직전 분기 대비)'), ('inv_qoq', 'rev_qoq', 'inv_gap_q', '재고 증가율 − 매출 증가율(직전 분기 대비)')):
        if g(a, 'now') is not None:
            c(i, 'now', g(a, 'now') - g(b, 'now'), how)
    if g('eqbuy_y', 'now'):
        c('eqbuy_share', 'now', g('eqbuy_y', 'now') / g('ocf_y', 'now') * 100, '9개월 지분 매입 ÷ 9개월 영업현금흐름')
    ys = N.get('c_supply', {}).get('years', {}).get('now')
    if ys and g('guide_rev', 'now'):   # 2028 회계연도 말까지 낼 공급 약정 vs 회사 전망대로 갔을 때 매출원가
        c('supply_to28', 'now', ys[0] + ys[1], '공급 약정 중 남은 FY27 + FY28 몫')
        c('supply_28', 'now', ys[1], '공급 약정 중 FY28 몫')
        fy27 = g('rev_y', 'now') + g('guide_rev', 'now')
        c('rev_fy27e', 'now', fy27, '9개월 매출 + 4분기 회사 전망 가운데 값')
        if g('g28_growth', 'now') and g('g28_gm', 'now'):
            e = fy27 * (1 + g('g28_growth', 'now') / 100) * (1 - g('g28_gm', 'now') / 100)
            c('cogs_28e', 'now', e, '2027 회계연도 어림 매출 × (1 + 콜 성장 전망) × (1 − 콜 총이익률 전망 가운데 값)')
            c('supply_28_pct', 'now', ys[1] / e * 100, 'FY28에 낼 공급 약정 ÷ 전망대로 갔을 때 FY28 매출원가')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ticker')
    ap.add_argument('--cache', required=True, help='원문을 둘 비공개 작업 폴더')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--show', action='store_true')
    a = ap.parse_args()
    o = build(a.ticker, a.cache)
    out = os.path.join(HERE, 'tenq', o['key'] + '.num.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(o, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(out, len(o['num']), '칸')
    if a.show:
        for k, x in o['num'].items():
            f = lambda v: v if v is None or isinstance(v, list) else round(v, 2) if abs(v) < 1e5 else f'{v/1e6:,.0f}M'
            print(f"{k:14}", *(f"{d}={f(x[d])}(p{(x['src'].get(d) or {}).get('page')})" for d in ('now', 'prev', 'yago', 'q1') if d in x), x.get('calc', ''))


if __name__ == '__main__':
    main()
