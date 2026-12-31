#!/usr/bin/env python3
"""실적 레이더 3판 — 회사 하나를 '리서치 노트' 네 장으로 (2026-12-15, 개편 계획 1~6단계의 첫 실물, 브로드컴부터).

  1장 실적   : 10-Q·10-K·8-K 숫자로 끝내는 분기 펀더멘털(결과 대 예상·회사 전망, 부문, 회사별 핵심 숫자, 수익성, 현금·재무, 이익의 질)
  2장 어닝콜 : 질문 지도·말→숫자·전망 사다리·달라진 말 + 팝업(질문별 답·원문, 준비 발언, 전문)
  3장 흐름(선): 콜마다 전망이 어떻게 움직였나, 약속을 지켰나, 성장·이익률·수주 잔고·재고의 8분기 흐름, 콜마다 달라진 말
  4장 산업(면): AI 인프라 체인 속 자리, 고객의 설비투자, 같은 마디 회사 비교, 공급 쪽 숫자로 회사 말 확인

    python3 core/radar/v3/company.py AVGO --radar radar/index.html --ledger ../seoks-ledger \
        --answers <답 요지.json> --out /tmp/AVGO.html [--transcript]     # --transcript = 전문을 팝업에 싣기(비공개 출력에만)

원천(새로 모으지 않음): 공개판 R(radar/index.html) · seoks-ledger radar/data/numbers.json(XBRL 분기) · filings/<T>/…8-K ex99(보도자료 표)
· radar/cards_api/*-<T>.json(콜마다 사실·전망) · digest/calls(녹취) · core/radar/chains.json · v3/kpi.json(회사별 핵심 숫자 정의).
돈 단위는 화면에서 모두 '억 달러'(1억 = 1e8). 같은 칸에는 같은 기준(GAAP/비GAAP)만 잇고, 칸마다 출처를 단다.
"""
import argparse, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


ASKER_FIX = {'Vivek Aryeh': 'Vivek Arya', 'Stacy Rascoe': 'Stacy Rasgon', 'Stacey Ruskin': 'Stacy Rasgon', 'Richard Fosser': 'Richard Vosser'}


def asker_name(a):
    """질문자 이름 — 녹취 받아쓰기 오타(같은 사람이 다른 분기에 맞는 철자로 나오는 것만)를 고치고, 'Speaker N'은 '애널리스트'로(12/19 레이더 12/17 원천 5)."""
    a = (a or '').strip()
    if a in ASKER_FIX:
        return ASKER_FIX[a]
    if re.fullmatch(r'Speaker \d+', a):
        return '애널리스트'
    return a


def numbers_path(led):
    """SEC 분기 숫자 장부 — 서버 radar-numbers가 매주·그때그때 다시 만드는 radar/v2/numbers.json(133곳)을 먼저, 없으면 옛 radar/data/numbers.json.
    (12/19: 새 화면이 옛 data 쪽 9곳·12/4 것을 읽어 서버가 새로 만든 숫자가 화면에 안 닿던 구멍)"""
    p = os.path.join(led, 'radar', 'v2', 'numbers.json')
    return p if os.path.exists(p) else os.path.join(led, 'radar', 'data', 'numbers.json')


def load_R(path):
    s = open(path, encoding='utf-8').read()
    if s.lstrip().startswith('{'):
        return json.loads(s)
    i = s.find('const R')
    R, _ = json.JSONDecoder().raw_decode(s[s.find('=', i) + 1:].lstrip())
    return R


def eok(usd):  # 달러 → 억 달러
    return None if usd is None else round(usd / 1e8, 1)


# ───────── 8-K 보도자료 표 읽기(라벨 → 숫자 줄) ─────────
NUM = re.compile(r'\(?-?[\d,]+(?:\.\d+)?\)?|—')


def _nums(line):
    out = []
    for m in NUM.findall(line):
        if m == '—':
            out.append(0.0); continue
        neg = m.startswith('(')
        v = m.strip('()').replace(',', '')
        try:
            out.append(-float(v) if neg else float(v))
        except ValueError:
            pass
    return out


def k8_rows(text):
    """섹션별 {라벨: [숫자…]} — 같은 라벨은 처음 것."""
    secs = {'hl': text}
    for name, key in (('ops', 'STATEMENTS OF OPERATIONS'), ('rec', 'RECONCILIATION'), ('bs', 'BALANCE SHEETS'), ('cf', 'CASH FLOWS')):
        i = text.find(key)
        if i >= 0:
            secs[name] = text[i:]
    out = {}
    for name, t in secs.items():
        d = {}
        for ln in t.split('\n'):
            l = re.sub(r'[|$]', ' ', ln)
            l = re.sub(r'\s+', ' ', l).strip()
            m = re.match(r'([A-Za-z][A-Za-z ,\-\'’()/&]+?)\s+([\(\d—].*)$', l)
            if not m:
                continue
            lab = m.group(1).strip().rstrip(',')
            ns = [x for x in _nums(m.group(2)) if True]
            if ns and lab not in d:
                d[lab] = ns
        out[name] = d
    return out


def k8_pick(rows):
    """보도자료에서 이번 분기 숫자(백만 달러). 열 순서: ops/bs/cf = 이번 분기, 전 분기(ops·cf만), 전년 같은 분기, …"""
    ops, bs, cf, rec, hl = (rows.get(k, {}) for k in ('ops', 'bs', 'cf', 'rec', 'hl'))
    g = lambda d, k, i=0: (d.get(k) or [None] * 9)[i] if d.get(k) and len(d.get(k)) > i else None
    r = {
        'revenue': g(ops, 'Revenue'), 'revenue_pq': g(ops, 'Revenue', 1), 'revenue_py': g(ops, 'Revenue', 2),
        'gp': g(ops, 'Gross profit'), 'gp_pq': g(ops, 'Gross profit', 1), 'gp_py': g(ops, 'Gross profit', 2),
        'op': g(ops, 'Operating income'), 'op_pq': g(ops, 'Operating income', 1), 'op_py': g(ops, 'Operating income', 2),
        'ni': g(ops, 'Net income'), 'eps': g(ops, 'Diluted'), 'eps_pq': g(ops, 'Diluted', 1), 'eps_py': g(ops, 'Diluted', 2),
        'rnd': g(ops, 'Research and development'), 'sbc': g(cf, 'Stock-based compensation'),
        'gp_ng': g(rec, 'Gross profit on non-GAAP basis'), 'gp_ng_pq': g(rec, 'Gross profit on non-GAAP basis', 1), 'gp_ng_py': g(rec, 'Gross profit on non-GAAP basis', 2),
        'op_ng': g(rec, 'Operating income on non-GAAP basis'), 'op_ng_pq': g(rec, 'Operating income on non-GAAP basis', 1), 'op_ng_py': g(rec, 'Operating income on non-GAAP basis', 2),
        'cash': g(bs, 'Cash and cash equivalents'), 'cash_py': g(bs, 'Cash and cash equivalents', 1),
        'ar': g(bs, 'Trade accounts receivable, net'), 'ar_py': g(bs, 'Trade accounts receivable, net', 1),
        'inv': g(bs, 'Inventory'), 'inv_py': g(bs, 'Inventory', 1),
        'ap': g(bs, 'Accounts payable'), 'ap_py': g(bs, 'Accounts payable', 1),
        'ltd': g(bs, 'Long-term debt'), 'std': g(bs, 'Short-term debt'),
        'equity': g(bs, "Total stockholders' equity"),
        'ocf': g(cf, 'Net cash provided by operating activities'), 'ocf_pq': g(cf, 'Net cash provided by operating activities', 1), 'ocf_py': g(cf, 'Net cash provided by operating activities', 2),
        'capex': g(cf, 'Purchases of property, plant and equipment'), 'div': g(cf, 'Payments of dividends'),
        'buyback': g(cf, 'Repurchases of common stock - repurchase program'),
        'debt_paid': g(cf, 'Payments on debt obligations'), 'inv_chg': g(cf, 'Inventory'),
    }
    for k in ('capex', 'div', 'buyback', 'debt_paid'):
        if r.get(k) is not None:
            r[k] = abs(r[k])
    if r.get('ocf') is not None and r.get('capex') is not None:
        r['fcf'] = r['ocf'] - r['capex']
    seg = {}
    for lab, v in (rows.get('hl') or {}).items():
        if lab in ('Semiconductor solutions', 'Infrastructure software') and v:
            seg[lab] = v
    r['seg'] = seg
    return r


# ───────── 콜 카드(사실·전망) ─────────
def norm_metric(m):
    m = (m or '').lower().replace(' ', '_')
    if ('ai' in m and ('semi' in m or 'revenue' in m or 'chips' in m)) and 'non_ai' not in m and 'network' not in m and 'mix' not in m and 'booking' not in m:
        return 'segment:ai_semiconductor'
    return m


def cards(ledger, t):
    out = []
    for f in sorted(glob.glob(os.path.join(ledger, 'radar', 'cards_api', f'*-{t}.json'))):
        d = json.load(open(f, encoding='utf-8'))
        facts = []
        for x in d.get('facts') or []:
            x = dict(x); x['metric'] = norm_metric(x.get('metric')); facts.append(x)
        gl = {g.get('fact'): g for g in d.get('guide') or []}
        for x in facts:   # 범위 전망은 카드가 따로 적어 둔 lo, hi의 가운데 값을 쓴다(한국어 문장을 다시 읽다 틀리지 않게, 12/29)
            g = gl.get(x.get('id')) or {}
            if (x.get('kind') == 'guide' and x.get('value') is None and None not in (g.get('lo'), g.get('hi'))
                    and norm_metric(g.get('metric')) == x['metric'] and g.get('period') == x.get('period')):
                x['value'], x['unit'] = round((g['lo'] + g['hi']) / 2, 6), g.get('unit') or x.get('unit')
        out.append({'call_date': d.get('call_date'), 'fq': d.get('fiscal_q'), 'facts': facts, 'changed': d.get('changed') or [], 'guide': d.get('guide') or []})
    return out


def unit_fix(text, known):
    """'3,540억 달러'처럼 10배로 잘못 옮긴 억 단위를 아는 값으로 바로잡는다 → (글, 고친 수)."""
    n = [0]

    def rep(m):
        v = float(m.group(1).replace(',', ''))
        if any(abs(v - k) < 0.6 for k in known):
            return m.group(0)
        if any(abs(v / 10 - k) < 0.6 for k in known):
            n[0] += 1
            w = v / 10
            return (f'{w:,.0f}' if w == int(w) else f'{w:,.1f}') + '억 달러'
        return m.group(0)
    return re.sub(r'([\d,]+(?:\.\d+)?)억 달러', rep, text), n[0]


def build(t, a):
    R = load_R(a.radar)
    C = R['companies'][t]
    K = json.load(open(os.path.join(HERE, 'kpi.json'), encoding='utf-8'))
    kdef = K['companies'].get(t, {})
    led = a.ledger
    xb = json.load(open(numbers_path(led), encoding='utf-8')).get(t, {})
    xq = xb.get('quarters') or []
    # 8-K(이번 분기)
    k8f = sorted(glob.glob(os.path.join(led, 'filings', t, f"{C['call_date']}-8-K-*", '*ex99*.txt')))
    k8 = k8_pick(k8_rows(open(k8f[-1], encoding='utf-8').read())) if k8f else {}
    k8url = (C.get('numbers') or {}).get('fill_url')
    cs = cards(led, t)
    # ── 분기 표(9분기): XBRL + 이번 분기 8-K ──
    hist = C.get('history') or []
    fqmap = {}
    Q = []
    for h in hist:
        x = next((q for q in xq if q['end'] == h['end']), {})
        Q.append({'end': h['end'], 'rev': eok(h['revenue'] * 1e6), 'yoy': h.get('yoy'), 'gm': h.get('gm'), 'om': h.get('om'), 'eps': h.get('eps'),
                  'ocf': eok(x.get('op_cash')), 'capex': eok(x.get('capex')), 'inv': eok(x.get('inventory')), 'rpo': eok(x.get('rpo')),
                  'rnd': eok(x.get('rnd')), 'src': x.get('form') or 'XBRL'})
    cur = {'end': k8.get('end') or 'FY 이번', 'rev': eok(k8['revenue'] * 1e6) if k8.get('revenue') else None,
           'gm': round(k8['gp'] / k8['revenue'] * 100, 1) if k8.get('gp') else None,
           'om': round(k8['op'] / k8['revenue'] * 100, 1) if k8.get('op') else None, 'eps': k8.get('eps'),
           'ocf': eok((k8.get('ocf') or 0) * 1e6), 'capex': eok((k8.get('capex') or 0) * 1e6), 'inv': eok((k8.get('inv') or 0) * 1e6), 'rpo': None, 'src': '8-K'}
    if Q and k8.get('revenue_py'):
        cur['yoy'] = round((k8['revenue'] / k8['revenue_py'] - 1) * 100, 1)
    Q.append(cur)
    # 분기 이름(회계): 이번 분기 fq에서 거꾸로
    fy0, fq0 = int(C['fq'][2:6]), int(C['fq'][-1])
    nfq = f'FY{fy0 + 1}Q1' if fq0 == 4 else f'FY{fy0}Q{fq0 + 1}'
    fy, fqn = fy0, fq0
    for i in range(len(Q) - 1, -1, -1):
        Q[i]['fq'] = f'FY{fy}Q{fqn}'; Q[i]['lab'] = f"{str(fy)[2:]}.{fqn}Q"
        fqn -= 1
        if fqn == 0:
            fqn, fy = 4, fy - 1
    fqs = [q['fq'] for q in Q]
    # ── 콜 사실·전망 표 ──
    num, gd = {}, {}   # (metric, period) → [(call_date, value, quote)]
    for c in cs:
        for f in c['facts']:
            if f.get('kind') == 'num' and f.get('period'):
                num.setdefault((f['metric'], f['period']), []).append((c['call_date'], f.get('value'), f.get('quote'), f.get('unit')))
            if f.get('kind') == 'guide' and f.get('period'):
                gd.setdefault((f['metric'], f['period']), []).append((c['call_date'], f.get('value'), f.get('quote'), f.get('unit')))
    seg_ai = {p: v[-1][1] for (m, p), v in num.items() if m == 'segment:ai_semiconductor'}
    for q in Q:
        if q['fq'] in seg_ai:
            q['ai'] = round(seg_ai[q['fq']] * 10, 1)
    # 약속 이행: 분기 전망 → 실제
    kept = []
    act = {('revenue', q['fq']): q['rev'] for q in Q}
    for q in Q:
        if q.get('ai') is not None:
            act[('segment:ai_semiconductor', q['fq'])] = q['ai']
    for (m, p), v in num.items():
        if m == 'gross_margin':
            act[(m, p)] = v[-1][1]
    names = {'revenue': '매출', 'segment:ai_semiconductor': 'AI 매출', 'gross_margin': '총이익률(비GAAP)'}
    for (m, p), v in sorted(gd.items(), key=lambda x: x[0][1]):
        if m in names and re.match(r'FY\d{4}Q\d', p) and (m, p) in act and act[(m, p)] is not None:
            g = v[-1][1] * (10 if m != 'gross_margin' else 1)
            a_ = act[(m, p)]
            d = (a_ - g) if m == 'gross_margin' else (a_ / g - 1) * 100
            kept.append({'item': names[m], 'fq': p, 'guide': g, 'actual': a_, 'diff': round(d, 1), 'unit': '%p' if m == 'gross_margin' else '%',
                         'ok': d >= -0.05, 'said_at': v[-1][0]})
    # 전망 사다리(같은 항목·같은 기간, 콜마다)
    ladder = []
    for (m, p), v in gd.items():
        if m == 'segment:ai_semiconductor' and re.match(r'FY\d{4}$', p):
            ladder.append({'item': f'{p} AI 매출', 'steps': [{'at': x[0], 'v': round(x[1] * 10), 'q': x[2]} for x in v], 'actual': None})
    fy_ai = {}
    for q in Q:
        if q.get('ai') is not None:
            fy_ai.setdefault(q['fq'][:6], []).append(q['ai'])
    for l in ladder:
        y = l['item'][:6]
        if y in fy_ai and len(fy_ai[y]) == 4:
            l['actual'] = round(sum(fy_ai[y]))
    ladder.sort(key=lambda l: l['item'])
    q_lad = []
    for m in ('revenue', 'segment:ai_semiconductor', 'gross_margin'):
        row = []
        for p in fqs[-4:] + [nfq]:
            g = gd.get((m, p)); a_ = act.get((m, p))
            row.append({'fq': p, 'g': (g[-1][1] * (10 if m != 'gross_margin' else 1)) if g else None, 'a': a_})
        q_lad.append({'item': names[m], 'm': m, 'row': row})
    # 콜마다 달라진 말
    said = []
    for c in cs:
        items = [{'kind': x.get('kind'), 'text': x.get('text')} for x in c['changed']]
        items += [{'kind': 'said', 'text': f.get('ko')} for f in c['facts'] if f.get('kind') == 'said'][:3]
        said.append({'at': c['call_date'], 'fq': c['fq'], 'items': items[:5]})
    # ── 다음 분기 전망 ──
    nxt = {}
    for (m, p), v in gd.items():
        if v[-1][0] == C['call_date'] and re.match(r'FY\d{4}Q\d', p):
            nxt[m] = v[-1][1]
    # ── 결과 대 예상 ──
    beat = C.get('beat') or {}
    cons = json.load(open(os.path.join(HUB, 'core', 'radar', 'consensus.json'), encoding='utf-8')).get('by', {}).get(t, {}).get(C['call_date'], {}).get('fh', {})
    res = []
    rev = k8.get('revenue'); revg = (gd.get(('revenue', C['fq'])) or [[None, None]])[-1][1]
    res.append({'item': '매출', 'actual': eok(rev * 1e6) if rev else None, 'guide': revg * 10 if revg else None, 'cons': eok(cons.get('rev') * 1e6) if cons.get('rev') else None,
                'py': eok(k8.get('revenue_py') * 1e6) if k8.get('revenue_py') else None, 'pq': eok(k8.get('revenue_pq') * 1e6) if k8.get('revenue_pq') else None, 'unit': '억'})
    aig = (gd.get(('segment:ai_semiconductor', C['fq'])) or [[None, None]])[-1][1]
    res.append({'item': 'AI 반도체 매출', 'actual': seg_ai.get(C['fq'], 0) * 10 or None, 'guide': aig * 10 if aig else None, 'cons': None,
                'py': None, 'pq': seg_ai.get(fqs[-2], 0) * 10 or None, 'unit': '억'})
    if k8.get('gp_ng'):
        res.append({'item': '총이익률(비GAAP)', 'actual': round(k8['gp_ng'] / k8['revenue'] * 100, 1), 'guide': (gd.get(('gross_margin', C['fq'])) or [[None, None]])[-1][1], 'cons': None,
                    'py': round(k8['gp_ng_py'] / k8['revenue_py'] * 100, 1), 'pq': round(k8['gp_ng_pq'] / k8['revenue_pq'] * 100, 1), 'unit': '%'})
    if k8.get('op_ng'):
        res.append({'item': '영업이익률(비GAAP)', 'actual': round(k8['op_ng'] / k8['revenue'] * 100, 1), 'guide': None, 'cons': None,
                    'py': round(k8['op_ng_py'] / k8['revenue_py'] * 100, 1), 'pq': round(k8['op_ng_pq'] / k8['revenue_pq'] * 100, 1), 'unit': '%'})
    res.append({'item': '조정 EPS', 'actual': (C.get('numbers') or {}).get('eps_adj'), 'guide': None, 'cons': round(cons['eps'], 2) if cons.get('eps') else None, 'py': None, 'pq': None, 'unit': '$'})
    res.append({'item': 'GAAP EPS', 'actual': k8.get('eps'), 'guide': None, 'cons': None, 'py': k8.get('eps_py'), 'pq': k8.get('eps_pq'), 'unit': '$'})
    if k8.get('fcf'):
        res.append({'item': '잉여현금흐름', 'actual': eok(k8['fcf'] * 1e6), 'guide': None, 'cons': None, 'py': eok((k8['ocf_py'] or 0) * 1e6), 'pq': eok((k8['ocf_pq'] or 0) * 1e6), 'unit': '억', 'note': '전년·전분기 칸은 영업현금흐름'})
    # ── 재무·이익의 질 ──
    days = lambda ar, rv: round(ar / rv * 91, 0) if ar and rv else None
    fin = {'cash': eok(k8.get('cash', 0) * 1e6), 'ltd': eok((k8.get('ltd') or 0) * 1e6), 'std': eok((k8.get('std') or 0) * 1e6),
           'ar': eok(k8.get('ar', 0) * 1e6), 'ar_py': eok(k8.get('ar_py', 0) * 1e6), 'dso': days(k8.get('ar'), k8.get('revenue')), 'dso_py': days(k8.get('ar_py'), k8.get('revenue_py')),
           'inv': eok(k8.get('inv', 0) * 1e6), 'inv_py': eok(k8.get('inv_py', 0) * 1e6), 'ap': eok(k8.get('ap', 0) * 1e6), 'ap_py': eok(k8.get('ap_py', 0) * 1e6),
           'ocf': eok(k8.get('ocf', 0) * 1e6), 'ni': eok(k8.get('ni', 0) * 1e6), 'fcf': eok(k8.get('fcf', 0) * 1e6), 'capex': eok(k8.get('capex', 0) * 1e6),
           'sbc': eok(k8.get('sbc', 0) * 1e6), 'div': eok(k8.get('div', 0) * 1e6), 'debt_paid': eok(k8.get('debt_paid', 0) * 1e6),
           'gaap_gap': eok(((k8.get('op_ng') or 0) - (k8.get('op') or 0)) * 1e6), 'rev': eok(k8.get('revenue', 0) * 1e6)}
    fin['ocf_ni'] = round(fin['ocf'] / fin['ni'], 2) if fin['ni'] else None
    fin['fcf_m'] = round(fin['fcf'] / fin['rev'] * 100) if fin['rev'] else None
    # ── 회사별 핵심 숫자 ──
    kp = []
    for k in kdef.get('kpi', []):
        it = {'id': k['id'], 'name': k['name'], 'why': k.get('why')}
        if k['kind'] == 'num':
            ser = [(q['lab'], q['ai']) for q in Q if q.get('ai') is not None]
            it.update(v=ser[-1][1] if ser else None, ser=ser, unit='억', sub=f"전 분기 {ser[-2][1]:,.0f}억" if len(ser) > 1 else '')
            py = next((v[-1][2] for (m, p), v in num.items() if False), None)
        elif k['kind'] == 'guide_next':
            g = nxt.get(k['metric'])
            last = seg_ai.get(C['fq'])
            it.update(v=g * 10 if g else None, unit='억', ser=[('이번 분기', last * 10 if last else None), ('다음 분기 전망', g * 10 if g else None)],
                      sub=f"이번 분기 대비 {((g / last) - 1) * 100:+.0f}%" if g and last else '')
        elif k['kind'] == 'guide_year':
            st = gd.get((k['metric'], k['period'])) or []
            it.update(v=round(st[-1][1] * 10) if st else None, unit='억', ser=[(x[0][5:].replace('-', '/'), round(x[1] * 10)) for x in st],
                      sub=f"콜 {len(st)}번: " + ' → '.join(f"{round(x[1] * 10):,}" for x in st) if st else '')
        elif k['kind'] == 'xbrl':
            ser = [(q['lab'], q['rpo']) for q in Q if q.get('rpo') is not None]
            it.update(v=ser[-1][1] if ser else None, unit='억', ser=ser[-6:], sub=f"{ser[-1][0]} 기준 · 이번 분기 값은 10-K가 제출되면 반영" if ser else '')
        elif k['kind'] == 'risk':
            st = gd.get((k['metric'], 'FY2027')) or []
            it.update(v=round(st[-1][1] * 10) if st else None, unit='억', risk=True, ser=[('지금', k.get('now', 0) * 10), ('FY27 말 예정', round(st[-1][1] * 10) if st else None)],
                      sub=f"지금 {k.get('now', 0) * 10:,.0f}억에서 {round(st[-1][1] / k.get('now', 1)) if st else '?'}배")
        kp.append(it)
    # 재고일수(회사가 말한 값)
    invd = [(q['lab'], kdef.get('inv_days_stated', {}).get(q['fq'])) for q in Q if kdef.get('inv_days_stated', {}).get(q['fq'])]
    # AI 비중·총이익률(비GAAP 전망/실제)
    mix = []
    for q in Q:
        if q.get('ai') is not None and q.get('rev'):
            g = (num.get(('gross_margin', q['fq'])) or [[None, None]])[-1][1]
            gg = (gd.get(('gross_margin', q['fq'])) or [[None, None]])[-1][1]
            mix.append({'lab': q['lab'], 'ai_share': round(q['ai'] / q['rev'] * 100), 'gm_ng': g, 'gm_guide': gg})
    if 'gross_margin' in nxt:
        ai_n = nxt.get('segment:ai_semiconductor'); rv_n = nxt.get('revenue')
        mix.append({'lab': '다음 분기 전망', 'ai_share': round(ai_n / rv_n * 100) if ai_n and rv_n else None, 'gm_ng': None, 'gm_guide': nxt['gross_margin']})
    # 부문
    seg = []
    for nm, lab in (('반도체', 'Semiconductor solutions'), ('인프라 소프트웨어', 'Infrastructure software')):
        v = (k8.get('seg') or {}).get(lab)
        if v:
            seg.append({'name': nm, 'v': eok(v[0] * 1e6), 'share': v[1], 'py': eok(v[2] * 1e6) if len(v) > 2 else None})
    # ── 어닝콜(2장) ──
    ans = {}
    if a.answers and os.path.exists(a.answers):
        ans = {x['n']: x for x in json.load(open(a.answers, encoding='utf-8')).get('items', [])}
    deep = C.get('deep') or {}
    topic_of = {}
    for tp in deep.get('topics', []):
        for n in tp.get('n', []):
            topic_of[n] = tp
    qs = []
    for q in C.get('qs') or []:
        tp = topic_of.get(q['n'])
        a_ = ans.get(q['n'], {})
        qs.append({'n': q['n'], 'topic': tp['t'] if tp else '기타', 'tone': tp['tone'] if tp else '', 'who': f"{asker_name(q.get('asker'))} · {q.get('firm')}",
                   'q': q.get('q_ko'), 'a': a_.get('a_ko'), 'quote': a_.get('quote'), 'turn': a_.get('turn'), 'link': a_.get('link'),
                   'dodged': bool(a_.get('dodged')) or any(d['n'] == q['n'] for d in deep.get('dodged', []))})
    known = set()
    for v in list(num.values()) + list(gd.values()):
        for x in v:
            if x[3] == 'USD_B' and isinstance(x[1], (int, float)):
                known.add(round(x[1] * 10, 1))
    for k_ in ('revenue', 'op_ng', 'gp_ng', 'ni', 'ocf', 'fcf'):
        if k8.get(k_):
            known.add(round(k8[k_] / 100, 1))
    fixes = 0
    prep = []
    for p in C.get('prepared') or []:
        tx, n = unit_fix(p.get('ko') or '', known); fixes += n
        prep.append({'topic': p.get('topic'), 'by': p.get('by'), 'ko': tx})
    def fx(t_):
        nonlocal fixes
        t2, n = unit_fix(t_ or '', known); fixes += n
        return t2
    watch = [fx(w) for w in C.get('watch') or []]
    risk_new = [fx(w) for w in C.get('risk_new') or []]
    changed = [dict(c, text=fx(c.get('text'))) for c in C.get('changed') or []]
    for s_ in said:
        for it in s_['items']:
            it['text'] = fx(it['text'])
    tr = None
    calls = sorted(glob.glob(os.path.join(led, 'digest', 'calls', f"{C['call_date']}-{t}.json")))
    stats = {}
    if calls:
        dc = json.load(open(calls[-1], encoding='utf-8'))
        stats = dc.get('stats') or {}
        if a.transcript:
            tr = [{'s': x.get('speaker'), 'r': x.get('role'), 'sec': sec, 'tx': x.get('text')} for sec in ('prepared', 'qa') for x in (dc.get('sections') or {}).get(sec, [])]
            if a.trko and os.path.exists(a.trko):
                ko = json.load(open(a.trko, encoding='utf-8')).get('tr') or []
                if len(ko) == len(tr):
                    for x, k_ in zip(tr, ko):
                        x['ko'] = k_
                else:
                    print('경고: 번역 턴 수가 다름', len(ko), len(tr))
        q0 = len((dc.get('sections') or {}).get('prepared', []))
        for q in qs:
            if q.get('turn') is not None:
                q['turn'] = q['turn'] + q0   # 답 요지 파일의 turn = 문답 안 순번 → 전문 전체 순번
    # ── 콜 한국어(인용·준비 발언 그림) ──
    ck = {}
    if a.callko and os.path.exists(a.callko):
        ck = json.load(open(a.callko, encoding='utf-8'))
    for q in qs:
        q['quote_ko'] = (ck.get('quotes_ko') or {}).get(str(q['n']))
        if (ck.get('who_fix') or {}).get(str(q['n'])):
            q['who'] = ck['who_fix'][str(q['n'])]
    prep_v = ck.get('prep_v') or []
    # ── 면: 체인·동종 ──
    ch = json.load(open(os.path.join(HUB, 'core', 'radar', 'chains.json'), encoding='utf-8'))
    chain = next((c for c in ch['chains'] if c['id'] == C.get('chain')), None)
    nt = R.get('node_temp') or {}
    steps = []
    for st in (chain or {}).get('steps', []):
        row = []
        for nd in st['nodes']:
            key = f"{chain['id']}/{nd['id']}"
            cos = []
            for tk in nd.get('tickers', []):
                c2 = R['companies'].get(tk)
                if not c2 or c2.get('status') != 'reported':
                    continue
                n2 = c2.get('numbers') or {}
                cos.append({'t': tk, 'ko': c2.get('ko'), 'yoy': n2.get('rev_yoy'), 'gm': n2.get('gm'), 'om': n2.get('op_margin'), 'fq': c2.get('fq'),
                            'state': (c2.get('signal') or {}).get('state'), 'd1x': (c2.get('reaction') or {}).get('d1_excess'),
                            'say': (c2.get('signal') or {}).get('say'), 'capex': (c2.get('bneck') or {}).get('capex'), 'tight': (c2.get('signal') or {}).get('short_supply')})
            row.append({'id': nd['id'], 'name': nd['name'], 'role': nd.get('role'), 'temp': nt.get(key), 'cos': cos, 'me': t in nd.get('tickers', [])})
        steps.append(row)

    def capex_eok(cx):
        if not cx or not isinstance(cx.get('value'), (int, float)):
            return None
        u = cx.get('unit') or ''
        v = cx['value']
        if '십억' in u:
            return round(v * 10)
        if '억' in u:
            return round(v)
        return None
    cust = []
    for row in steps:
        for nd in row:
            if nd['id'] == 'cloud':
                for c2 in nd['cos']:
                    e = capex_eok(c2['capex'])
                    if e:
                        cust.append({'t': c2['t'], 'ko': c2['ko'], 'capex': e, 'fq': c2['fq'], 'note': (c2['capex'] or {}).get('unit')})
    D = {'t': t, 'ko': C.get('ko'), 'en': C.get('en'), 'fq': C['fq'], 'period': C.get('period'), 'call_date': C['call_date'], 'node': C.get('node'),
         'frame': K['frames'].get(kdef.get('frame', ''), {}).get('name'), 'reaction': C.get('reaction'), 'Q': Q, 'res': res, 'kpi': kp, 'seg': seg,
         'fin': fin, 'invd': invd, 'mix': mix, 'kept': kept, 'ladder': ladder, 'q_lad': q_lad, 'said': said, 'nxt': nxt,
         'qs': qs, 'deep': deep, 'prep': prep, 'unit_fixes': fixes, 'stats': stats, 'tr': tr, 'watch': watch, 'risk_new': risk_new,
         'changed': changed, 'claims': C.get('claims'), 'call_line': C.get('call_line'),
         'chain': {'name': (chain or {}).get('name'), 'q': (chain or {}).get('question'), 'steps': steps}, 'cust': cust,
         'src': {'k8': k8url, 'xbrl': xb.get('source'), 'cons': 'Finnhub(발표 전날 얼림)', 'calls': [c['call_date'] for c in cs]},
         'built': R.get('built_at')}
    # ── 선: 이어진 회사 ──
    links = []
    for L in kdef.get('links', []):
        c2 = R['companies'].get(L['t']) or {}
        n2 = c2.get('numbers') or {}
        ok = c2.get('status') == 'reported'
        links.append(dict(L, yoy=n2.get('rev_yoy') if ok else None, fq=c2.get('fq') if ok else None, state=(c2.get('signal') or {}).get('state') if ok else None,
                          say=(c2.get('signal') or {}).get('say') if ok else None, tight=(c2.get('signal') or {}).get('short_supply') if ok else None,
                          d1x=(c2.get('reaction') or {}).get('d1_excess') if ok else None))
    # ── 면: 그물 지도 ──
    W = json.load(open(os.path.join(HERE, 'web.json'), encoding='utf-8'))
    byid = {nd['id']: nd for row in steps for nd in row}
    wn = []
    for nid, pos in W['nodes'].items():
        nd = byid.get(nid) or {}
        wn.append(dict(pos, id=nid, name=nd.get('name', nid), role=nd.get('role'), temp=nd.get('temp'), cos=nd.get('cos', []), me=nd.get('me', False),
                       tight=sum(1 for c in nd.get('cos', []) if c.get('tight'))))
    tight = {n['id']: n['tight'] for n in wn}
    we = [dict(e, hot=bool(e.get('bneck') and (tight.get(e['a']) or tight.get(e['b'])))) for e in W['edges']]
    D.update({'also_nodes': kdef.get('also_nodes', []), 'prep_v': prep_v, 'links': links, 'web': {'nodes': wn, 'edges': we}})
    return D


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ticker'); ap.add_argument('--radar', default=os.path.join(HUB, 'radar', 'index.html'))
    ap.add_argument('--ledger', required=True); ap.add_argument('--answers'); ap.add_argument('--out', required=True)
    ap.add_argument('--transcript', action='store_true'); ap.add_argument('--json')
    ap.add_argument('--trko', help='전문 한국어 번역 json(tr 목록, 턴 수 같게)'); ap.add_argument('--callko', help='인용 한국어·준비 발언 그림 json')
    a = ap.parse_args()
    D = build(a.ticker, a)
    if a.json:
        json.dump(D, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tpl = open(os.path.join(HERE, 'company.html'), encoding='utf-8').read()
    js = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    open(a.out, 'w', encoding='utf-8').write(tpl.replace('/*__D__*/{}', js).replace('__TITLE__', f"{D['ko']} {D['period']} — 실적 레이더"))
    print(a.out, os.path.getsize(a.out), 'bytes | 억 단위 바로잡음', D['unit_fixes'], '| 전문', 'O' if D['tr'] else 'X')


if __name__ == '__main__':
    main()
