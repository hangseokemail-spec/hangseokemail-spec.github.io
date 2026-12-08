#!/usr/bin/env python3
"""실적 레이더 — 10-Q·10-K 본문(인라인 XBRL HTML)과 8-K 보도자료 표에서 숫자 뽑기(코드, AI 0). WATCH_NUMBERS.md 1·2절.

companyfacts(sec_numbers.py)에는 차원(부문·지역·고객) 값이 없다. 그래서 10-Q·10-K 본문 HTML 안의 인라인 XBRL 태그
(ix:nonFraction + xbrli:context의 차원)를 직접 읽는다 — 태그·축 이름은 제미나이 지도(20261208-gem-xbrl-watch-tags) 그대로.
  부문 매출·영업이익   StatementBusinessSegmentsAxis · srt:ProductOrServiceAxis(데이터센터 같은 시장 갈래)
  지역 매출           srt:StatementGeographicalAxis(중국·대만)
  10% 넘는 고객       ConcentrationRiskPercentage1 + srt:MajorCustomersAxis
  단기 RPO(cRPO)      RevenueRemainingPerformanceObligationPercentage(12개월 안 비율) × RPO
인라인 태그가 없으면 표 글자(회사별 갈래 이름)로 찾고, 그래도 없으면 need_api(일감 3번 몫)로 남긴다.
8-K 보도자료(EX-99.1)는 XBRL이 없어 표 줄(이름 + 숫자)로 매출·총이익률·영업이익·순이익·EPS·영업현금·설비투자를 뽑는다
(10-Q가 나오기 전 발표 다음 날 아침용 — 10-Q가 나오면 companyfacts 값이 이긴다).

  python3 core/radar/sec_ixbrl.py <10-Q·10-K html 파일> [--end 2026-10-31]     # 시험: 뽑은 것 출력
"""
import datetime as D, html, json, re, sys
from html.parser import HTMLParser

REV = {'Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet'}
AX_SEG = ('StatementBusinessSegmentsAxis', 'ProductOrServiceAxis')
AX_GEO = ('StatementGeographicalAxis',)
AX_CUST = ('MajorCustomersAxis',)
SEG_HINT = {  # 인라인 차원이 없을 때 표 첫 칸에서 찾을 갈래 이름(회사별)
    'NVDA': ['Data Center', 'Compute & Networking'], 'MSFT': ['Intelligent Cloud', 'Microsoft Cloud'], 'AMZN': ['AWS'],
    'GOOGL': ['Google Cloud'], 'META': ['Reality Labs'], 'ORCL': ['Cloud services and license support', 'Cloud'],
    'MU': ['Cloud Memory', 'CMBU', 'Data Center'], 'AMD': ['Data Center'], 'AVGO': ['Semiconductor solutions'], 'INTC': ['Data Center'],
}


def d(s):
    return D.date.fromisoformat(s[:10])


def local(name):
    return (name or '').split(':')[-1]


def member_label(m):
    """'nvda:ComputeAndNetworkingMember' → 'Compute And Networking'."""
    s = re.sub(r'Member$', '', local(m))
    s = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', s)
    return s.strip()


def num_text(t, fmt=''):
    t = (t or '').strip()
    if 'zero' in (fmt or '') or t in ('—', '–', '-', ''):
        return 0.0 if ('zero' in (fmt or '') or t in ('—', '–', '-')) else None
    t = t.replace(',', '').replace('$', '').replace(' ', '')
    if 'comma-decimal' in (fmt or '') or 'numcommadecimal' in (fmt or ''):
        t = t.replace('.', '').replace(',', '.')
    try:
        return float(t)
    except ValueError:
        return None


class IX(HTMLParser):
    """인라인 XBRL 문맥·숫자 사실 + 모든 표 줄(칸 글자)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ctx, self.facts, self.rows = {}, [], []
        self._c = None
        self._dim = None
        self._buf = None      # 문맥 날짜·차원 글자
        self._fx = []         # 열린 nonFraction 쌓기
        self._row = None
        self._cell = None
        self.row_tab = []     # 줄마다 표 번호
        self.tab_pre = {}     # 표 번호 → 표 앞 글(단위 'in millions' 찾기)
        self._tab = 0
        self._pre = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'table':
            self._tab += 1
            self.tab_pre[self._tab] = self._pre[-400:]
        if tag == 'xbrli:context':
            self._c = {'id': a.get('id'), 'dims': {}, 'start': None, 'end': None, 'instant': None}
        elif self._c is not None and tag in ('xbrldi:explicitmember', 'xbrldi:typedmember'):
            self._dim = a.get('dimension')
            self._buf = []
        elif self._c is not None and tag in ('xbrli:startdate', 'xbrli:enddate', 'xbrli:instant'):
            self._dim = tag
            self._buf = []
        elif tag == 'ix:nonfraction':
            self._fx.append({'name': a.get('name'), 'ctx': a.get('contextref'), 'scale': int(a.get('scale') or 0), 'sign': a.get('sign'),
                             'fmt': a.get('format') or '', 'unit': a.get('unitref'), 'txt': []})
        elif tag == 'tr':
            self._row = []
        elif tag in ('td', 'th') and self._row is not None:
            self._cell = []
        elif tag == 'br' and self._cell is not None:
            self._cell.append(' ')

    def handle_endtag(self, tag):
        if tag == 'xbrli:context' and self._c is not None:
            self.ctx[self._c['id']] = self._c
            self._c = None
        elif self._c is not None and tag in ('xbrldi:explicitmember', 'xbrldi:typedmember') and self._buf is not None:
            self._c['dims'][local(self._dim)] = ''.join(self._buf).strip() if tag.endswith('explicitmember') else '(typed)'
            self._buf = None
        elif self._c is not None and tag in ('xbrli:startdate', 'xbrli:enddate', 'xbrli:instant') and self._buf is not None:
            self._c[tag.split(':')[1].replace('date', '')] = ''.join(self._buf).strip()
            self._buf = None
        elif tag == 'ix:nonfraction' and self._fx:
            f = self._fx.pop()
            v = num_text(''.join(f.pop('txt')), f['fmt'])
            if v is not None:
                v = v * (10 ** f['scale'])
                if f['sign'] == '-':
                    v = -v
                f['val'] = v
                self.facts.append(f)
        elif tag in ('td', 'th') and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r'\s+', ' ', ''.join(self._cell)).strip())
            self._cell = None
        elif tag == 'tr' and self._row is not None:
            cells = [c for c in self._row if c not in ('', '$', '%', ')', '(')]
            if cells:
                self.rows.append(cells)
                self.row_tab.append(self._tab)
            self._row = None

    def handle_data(self, data):
        if self._row is None and data.strip():
            self._pre = (self._pre + ' ' + data.strip())[-600:]
        if self._buf is not None:
            self._buf.append(data)
        for f in self._fx:
            f['txt'].append(data)
        if self._cell is not None:
            self._cell.append(data)


def parse(html_text):
    p = IX()
    p.feed(html_text)
    p.close()
    for f in p.facts:
        c = p.ctx.get(f['ctx']) or {}
        f['dims'] = c.get('dims') or {}
        f['start'], f['end'], f['instant'] = c.get('start'), c.get('end'), c.get('instant')
        f['days'] = (d(f['end']) - d(f['start'])).days if f['start'] and f['end'] else None
    return p


def _qdur(f):
    return f['days'] is not None and 80 <= f['days'] <= 100


def _ydur(f):
    return f['days'] is not None and 350 <= f['days'] <= 380


def _one_axis(f, axes):
    """차원이 정확히 하나이고 그 축이 axes 중 하나면 (축, 갈래)."""
    if len(f['dims']) != 1:
        return None
    ax, mem = next(iter(f['dims'].items()))
    return (ax, mem) if ax in axes else None


def _by_member(facts, names, axes, end, dur):
    """end로 끝나는 기간(dur 판정) 값 → {(축, 갈래): 값}. 같은 칸이 여러 번이면 첫 값."""
    out = {}
    for f in facts:
        if local(f['name']) not in names or f['end'] != end or not dur(f):
            continue
        k = _one_axis(f, axes)
        if k and k not in out:
            out[k] = f['val']
    return out


def _yago_end(facts, end):
    """end보다 1년 앞 분기 말(±10일) — 문서 안 문맥에서."""
    e = d(end)
    cands = {f['end'] for f in facts if f['end'] and 355 <= (e - d(f['end'])).days <= 375}
    return sorted(cands)[-1] if cands else None


def extract(html_text, end=None, ticker=None):
    """→ {period_end, basis(q|fy), segments:[{axis, name, revenue, revenue_yoy_pct, op_income, op_margin_pct}], geo:[...],
          customers:[{name, pct}], rpo, crpo_pct, crpo, how, need_api:[...]}"""
    p = parse(html_text)
    facts = p.facts
    if not end:
        ends = [f['end'] for f in facts if local(f['name']) in REV and f['end'] and not f['dims']]
        end = max(ends) if ends else None
    out = {'period_end': end, 'n_facts': len(facts), 'segments': [], 'geo': [], 'customers': [], 'need_api': []}
    if not end:
        out['how'] = 'no-ixbrl'
    else:
        dur = _qdur
        rev = _by_member(facts, REV, AX_SEG + AX_GEO, end, _qdur)
        if not rev:  # 10-K: 4분기 값이 따로 없으면 한 해 값
            dur = _ydur
            rev = _by_member(facts, REV, AX_SEG + AX_GEO, end, _ydur)
        out['basis'] = 'q' if dur is _qdur else 'fy'
        ya = _yago_end(facts, end)
        rev_ya = _by_member(facts, REV, AX_SEG + AX_GEO, ya, dur) if ya else {}
        opi = _by_member(facts, {'OperatingIncomeLoss'}, AX_SEG, end, dur)
        for (ax, mem), v in rev.items():
            row = {'axis': ax, 'member': mem, 'name': member_label(mem), 'revenue': v}
            if rev_ya.get((ax, mem)):
                row['revenue_yoy_pct'] = round(100 * (v / rev_ya[(ax, mem)] - 1), 1)
            if (ax, mem) in opi and v:
                row['op_income'] = opi[(ax, mem)]
                row['op_margin_pct'] = round(100 * opi[(ax, mem)] / v, 1)
            (out['geo'] if ax in AX_GEO else out['segments']).append(row)
        for lst in (out['segments'], out['geo']):
            lst.sort(key=lambda r: -(r['revenue'] or 0))
        tot = next((f['val'] for f in facts if local(f['name']) in REV and f['end'] == end and dur(f) and not f['dims']), None)
        if tot:
            out['revenue_total'] = tot
            for r in out['segments'] + out['geo']:
                r['share_pct'] = round(100 * r['revenue'] / tot, 1)
        # 10% 넘는 고객(매출 기준) — 비율은 0.12 꼴
        seen = set()
        for f in facts:
            if local(f['name']) != 'ConcentrationRiskPercentage1' or f['end'] != end or not dur(f):
                continue
            ax = {k: v for k, v in f['dims'].items()}
            cust = next((v for k, v in ax.items() if k in AX_CUST), None)
            bench = next((v for k, v in ax.items() if k == 'ConcentrationRiskByBenchmarkAxis'), '')
            if cust and ('Revenue' in bench or not bench) and cust not in seen:
                seen.add(cust)
                pct = f['val'] * 100 if f['val'] <= 1 else f['val']
                out['customers'].append({'name': member_label(cust), 'pct': round(pct, 1)})
        out['customers'].sort(key=lambda r: -r['pct'])
        # RPO·12개월 안 비율
        rpo = next((f['val'] for f in facts if local(f['name']) == 'RevenueRemainingPerformanceObligation' and (f['instant'] or f['end']) == end and not f['dims']), None)
        pcts = []
        for f in facts:
            if local(f['name']) == 'RevenueRemainingPerformanceObligationPercentage' and (f['instant'] or f['end']) == end:
                mem = next(iter(f['dims'].values()), '')
                pcts.append((mem, f['val']))
        if rpo:
            out['rpo'] = rpo
        if pcts:
            pcts.sort()
            pv = pcts[0][1]
            pv = pv * 100 if pv <= 1 else pv
            out['crpo_pct'] = round(pv, 1)
            if rpo:
                out['crpo'] = round(rpo * pv / 100)
        out['how'] = 'ixbrl'
    if not out['segments'] and ticker in SEG_HINT:
        segs = table_segments(p.rows, SEG_HINT[ticker])
        if segs:
            out['segments'] = segs
            out['how'] = (out.get('how') or '') + '+table'
        else:
            out['need_api'].append('segments')
    return out


# ───────────── 표 줄 ─────────────
NUM = re.compile(r'^\(?-?\$?\s?\d[\d,]*(?:\.\d+)?\)?%?$')


def cell_num(c):
    c = c.strip().replace('$', '').replace(' ', '')
    if not NUM.match(c):
        return None
    neg = c.startswith('(') or c.startswith('-')
    c = c.strip('()%-').replace(',', '')
    try:
        v = float(c)
    except ValueError:
        return None
    return -v if neg else v


def row_nums(cells):
    return [v for v in (cell_num(c) for c in cells[1:]) if v is not None]


def table_segments(rows, names):
    out = []
    for nm in names:
        for cells in rows:
            if cells and cells[0].strip().lower() == nm.lower():
                ns = row_nums(cells)
                if ns:
                    out.append({'axis': 'table', 'name': nm, 'revenue_raw': ns[0], 'raw_row': ns[:4]})
                    break
    return out


# ───────────── 8-K 보도자료 표(XBRL 없음) ─────────────
PR_ROWS = [  # (칸, 줄 이름 정규식) — 앞에 나온 줄이 이김. GAAP 표가 보통 앞에 있다.
    ('revenue', r'^(total )?(net )?(revenues?|net sales|sales)$'),
    ('gross_margin_pct', r'^gross margin( percentage| %)?$'),
    ('gross_profit', r'^(total )?gross (profit|margin)$'),
    ('op_income', r'^(total )?operating income( \(loss\))?$|^income \(loss\) from operations$|^income from operations$|^operating (income|loss)$'),
    ('net_income', r'^net income( \(loss\))?$|^net (loss|income) attributable to'),
    ('eps_diluted', r'^diluted( net income per share| earnings per share| eps)?$|^net income per share.*diluted$'),
    ('op_cash', r'^net cash provided by (\(used in\) )?operating activities$'),
    ('capex', r'^(expenditures for property, plant,? and equipment|purchases of property(,)? (plant )?and equipment.*|capital expenditures)$'),
]


def pr_numbers(html_text):
    """보도자료 표 → {칸: 첫 숫자(그 분기)}, 단위는 표 머리 'in millions' 기준(EPS·%는 그대로). 줄 이름·위치를 함께."""
    p = IX()
    p.feed(html_text)
    txt = html.unescape(re.sub(r'<[^>]+>', ' ', html_text))
    dflt = 1e6 if re.search(r'in millions', txt, re.I) else (1e3 if re.search(r'in thousands', txt, re.I) else 1e6)

    SC = {'billions': 1e9, 'millions': 1e6, 'thousands': 1e3}

    def tab_scale(i):
        """줄마다 단위 — 같은 표 안에서 그 줄 위 가장 가까운 머리('in billions·millions·thousands'), 없으면 표 바로 앞 글의 마지막 것."""
        t = p.row_tab[i]
        for j in range(i, -1, -1):
            if p.row_tab[j] != t:
                break
            ms = re.findall(r'in (billions|millions|thousands)', ' '.join(p.rows[j]), re.I)
            if ms:
                return SC[ms[-1].lower()]
        ms = re.findall(r'in (billions|millions|thousands)', p.tab_pre.get(t, ''), re.I)
        return SC[ms[-1].lower()] if ms else dflt

    out, where = {}, {}
    for i, cells in enumerate(p.rows):
        scale = tab_scale(i)
        if any(re.search(r'±|\+/-|plus or minus', c, re.I) for c in cells):
            continue  # 전망 표 줄(다음 분기 값)은 이번 분기 숫자가 아님
        lab = re.sub(r'\s+', ' ', cells[0]).strip().lower().rstrip(':')
        lab = re.sub(r'\s*\(\d\)$', '', lab)
        for k, rx in PR_ROWS:
            if k in out or not re.search(rx, lab):
                continue
            ns = row_nums(cells)
            if not ns:
                continue
            v = ns[0]
            if k in ('gross_margin_pct',):
                if not (0 < abs(v) <= 100):
                    continue
            elif k == 'eps_diluted':
                if abs(v) > 1000:
                    continue
            elif k == 'gross_profit' and abs(v) <= 100:
                continue  # 'Gross margin' 줄이 %면 금액 칸이 아님
            else:
                v = v * scale
            out[k] = v
            where[k] = {'row': i, 'label': cells[0][:60], 'cells': ns[:4], 'scale': scale}
    if out.get('gross_profit') and out.get('revenue') and out['gross_profit'] < out['revenue']:
        out['gross_margin_pct'] = round(100 * out['gross_profit'] / out['revenue'], 1)  # 금액이 있으면 계산값이 이김
        where['gross_margin_pct'] = {'how': 'gross_profit/revenue'}
    if out.get('op_income') is not None and out.get('revenue'):
        out['op_margin_pct'] = round(100 * out['op_income'] / out['revenue'], 1)
    return out, where


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--end')
    ap.add_argument('--ticker')
    ap.add_argument('--pr', action='store_true', help='8-K 보도자료 표로 읽기')
    a = ap.parse_args()
    t = open(a.file, encoding='utf-8', errors='ignore').read()
    if a.pr:
        print(json.dumps(pr_numbers(t), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(extract(t, a.end, a.ticker), ensure_ascii=False, indent=1))
