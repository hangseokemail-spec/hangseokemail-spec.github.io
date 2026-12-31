#!/usr/bin/env python3
"""실적 레이더 시험판 — 점(기업 카드)·선(밸류 체인)·면(산업 지도)을 코드로 묶는다.

AI가 쓴 것은 카드의 말 칸(claims·mentions·tone·watch)뿐이고, 아래는 전부 코드(토큰 0)다.
  숫자 칸 채우기(SEC XBRL·보도자료) · 가이던스 대비 · 주가 반응 · 인용 대조 · 선 신뢰도 점수 ·
  규칙 판정(R1~R6) · 교차 기업 · 산업 온도계 · 교차검증 일치율 · 합 맞춤(A·B 카드 비교)

  python3 core/radar/build.py --work <작업 폴더> --hub <허브> --ledger <seoks-ledger> --out <data.json>
작업 폴더(비공개): cards/a/*.text.json · data/{numbers,guide,links_10k}.json · raw/{sec,transcripts}/
"""
import argparse, datetime as D, glob, json, os, re

GROUPS = {  # 면: 산업 묶음(시험판 4개)
    'compute': {'name': 'AI 컴퓨트', 'members': ['NVDA', 'AVGO']},
    'network': {'name': '네트워킹·연결', 'members': ['MRVL', 'CRDO']},
    'memory': {'name': '메모리·저장', 'members': ['MU', 'NTAP']},
    'software': {'name': '엔터프라이즈 소프트웨어(AI 활용)', 'members': ['CRM', 'SNOW', 'MDB']},
}
NAMES = {'NVDA': '엔비디아', 'MRVL': '마벨', 'CRDO': '크레도', 'MU': '마이크론', 'NTAP': '넷앱', 'CRM': '세일즈포스',
         'SNOW': '스노우플레이크', 'MDB': '몽고DB', 'AVGO': '브로드컴', 'MSFT': '마이크로소프트', 'ORCL': '오라클',
         'GOOGL': '구글', 'AMZN': '아마존', 'META': '메타', 'TSM': 'TSMC', 'AMD': 'AMD', 'DELL': '델', 'SMCI': '슈퍼마이크로',
         'CRWV': '코어위브', 'VRT': '버티브', 'AMKR': '앰코', 'LITE': '루멘텀', 'SAP': 'SAP', 'CSCO': '시스코', 'NBIS': '네비우스',
         'CRWD': '크라우드스트라이크', 'OPENAI': 'OpenAI', 'ANTHROPIC': 'Anthropic', 'XAI': 'xAI', '005930.KS': '삼성전자',
         '000660.KS': 'SK하이닉스', '2317.TW': '폭스콘(혼하이)', '3231.TW': '위스트론', 'FN': '파브리넷'}
PRIVATE = {'OpenAI': 'OPENAI', 'Anthropic': 'ANTHROPIC', 'xAI': 'XAI'}  # 비상장 — 점으로만
SEARCH_NAMES = {'NVDA': ['NVIDIA', 'Nvidia'], 'MU': ['Micron'], 'MRVL': ['Marvell'], 'CRDO': ['Credo'], 'NTAP': ['NetApp'],
                'CRM': ['Salesforce'], 'SNOW': ['Snowflake'], 'MDB': ['MongoDB'], 'MSFT': ['Microsoft', 'Azure'],
                'ORCL': ['Oracle'], 'AMZN': ['Amazon', 'AWS'], 'GOOGL': ['Google'], 'META': ['Meta'], 'TSM': ['TSMC'],
                'AMD': ['AMD'], 'DELL': ['Dell'], 'SMCI': ['Supermicro', 'Super Micro'], 'LITE': ['Lumentum'],
                'OPENAI': ['OpenAI'], 'ANTHROPIC': ['Anthropic'], 'XAI': ['xAI'], 'CSCO': ['Cisco'], 'SAP': ['SAP'],
                'NBIS': ['Nebius'], 'CRWV': ['CoreWeave'], 'AMKR': ['Amkor'], 'VRT': ['Vertiv'], 'CRWD': ['CrowdStrike']}
PRODUCT = re.compile(r'(?i)(HBM|Rubin|Vera|rack|cable|AEC|Azure|Slack|OCI|Cloud|substrate|packaging|CPU|GPU|storage|lease|Helios|XPU|optic|Atlas|Copilot|Quick|Claude|marketplace|Postgres|infrastructure|deployment)')


def clip(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


def norm(s):
    s = s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"').replace('—', '-').replace('\xa0', ' ')
    s = re.sub(r'\s+', ' ', s.lower()).strip()
    return s.strip(' .,"\'')


def words(s):
    return len(re.findall(r"[A-Za-z0-9$%][A-Za-z0-9$%'.,\-]*", s))


# ---------- 원문(인용 대조용) ----------
class Sources:
    def __init__(self, work, ledger):
        self.work, self.ledger = work, ledger
        self.cache = {}

    def transcript(self, card):
        tk = card['ticker']
        if tk in self.cache:
            return self.cache[tk]
        turns = None
        f = card.get('transcript', {}).get('file', '')
        if f.startswith('digest/calls/'):
            p = os.path.join(self.ledger, f)
            if os.path.exists(p):
                s = json.load(open(p))['sections']
                turns = {f'{sec}#{i}': t['text'] for sec in ('prepared', 'qa') for i, t in enumerate(s[sec])}
        else:
            fq = f"FY{str(card['fiscal_year'])[2:]}Q{card['fiscal_quarter']}"
            p = os.path.join(self.work, 'raw', 'transcripts', f'{tk}-{fq}.json')
            if os.path.exists(p):
                turns = {t['loc']: t['text'] for t in json.load(open(p))['turns']}
        self.cache[tk] = turns
        return turns

    def sec_texts(self, tk, kind):
        out = []
        if kind == 'nt10q':
            p = os.path.join(self.work, 'raw', f'{tk}-nt10q.htm')
            if os.path.exists(p):
                out.append(re.sub(r'<[^>]+>', ' ', open(p, errors='ignore').read()))
        else:
            for p in sorted(glob.glob(os.path.join(self.work, 'raw', 'sec', tk, '*.txt'))):
                out.append(open(p).read())
        return [norm(re.sub(r'&#8217;|&rsquo;', "'", t)) for t in out]


def check_quote(src, card, item):
    q = item.get('quote', '')
    w = item.get('where', '')
    res = {'words': words(q), 'len_ok': words(q) < 15}
    nq = norm(q)
    if '8-K' in w or '보도자료' in w:
        texts = src.sec_texts(card['ticker'], 'pr')
        res['match'] = any(nq in t for t in texts) if texts else None
        res['loc_ok'] = res['match']
        res['src'] = 'SEC 8-K'
        return res
    if 'NT 10-Q' in w:
        texts = src.sec_texts(card['ticker'], 'nt10q')
        res['match'] = any(nq in t for t in texts) if texts else None
        res['loc_ok'] = res['match']
        res['src'] = 'SEC NT 10-Q'
        return res
    turns = src.transcript(card)
    if not turns:
        res['match'] = None
        res['loc_ok'] = None
        res['src'] = '원문 디스크 없음(ROIC 화면 대조)'
        return res
    loc = (w.split(' ')[0] if w else '')
    full = {k: norm(v) for k, v in turns.items()}
    found = [k for k, v in full.items() if nq in v]
    res['match'] = bool(found)
    res['loc_ok'] = loc in found
    if found and not res['loc_ok']:
        res['loc_fixed'] = found[0]
    res['src'] = '녹취록'
    return res


# ---------- 시세 ----------
def _px_kept(hub, tk):
    p = os.path.join(hub, 'chart', 'data', 't', f'{tk}.json')
    if os.path.exists(p):
        c = json.load(open(p))['chart']
        return [(D.date.fromisoformat(t), v) for t, v in zip(c['t'], c['c'])], 'Picker 일봉(chart/data/t)'
    p = os.path.join(hub, 'stock', 'data', 'px', f'{tk}.json')
    if os.path.exists(p):
        d = json.load(open(p))
        x = D.datetime.strptime(str(d['d0']), '%Y%m%d').date()
        ds = [x]
        for g in d['dd']:
            x = x + D.timedelta(days=g)
            ds.append(x)
        return list(zip(ds, d['c'])), 'Stock 일봉(stock/data/px)'
    return [], None


def load_px(hub, tk):
    """종가. 앞 자료가 멈춘 뒤의 날은 기술적 분석이 매일 셈하는 종가(tech/data/t)로 잇는다(chart-daily가 12/28부터 멈춰 회사 화면이 12/24에 머무름).
    마지막 날의 값이 두 곳에서 0.5% 넘게 다르면(액면 분할 등) 잇지 않는다."""
    px, src = _px_kept(hub, tk)
    p = os.path.join(hub, 'tech', 'data', 't', f'{tk}.json')
    if not os.path.exists(p):
        return px, src
    with open(p, encoding='utf-8') as f:
        d = json.load(f)['d']
    new = [(D.date.fromisoformat(t), v) for t, v in zip(d['t'], d['c']) if v]
    if not px:
        return new, '기술적 분석 일봉(tech/data/t)'
    last, v = px[-1]
    if not v or abs(dict(new).get(last, 0) / v - 1) > .005:
        return px, src
    return px + [x for x in new if x[0] > last], src


_CAL_HOUR = {}


def _et(t):
    """UTC 시각 → 미국 동부 시각(서머타임: 3월 둘째 일요일 ~ 11월 첫째 일요일). 서버에 시간대 자료(tzdata)가 없어도 같은 답이 나오게 직접 계산."""
    u = t.astimezone(D.timezone.utc).replace(tzinfo=None)
    y = u.year
    mar = D.datetime(y, 3, 8) + D.timedelta(days=(6 - D.datetime(y, 3, 8).weekday()) % 7, hours=7)    # 둘째 일요일 02:00 EST = 07:00 UTC
    nov = D.datetime(y, 11, 1) + D.timedelta(days=(6 - D.datetime(y, 11, 1).weekday()) % 7, hours=6)  # 첫째 일요일 02:00 EDT = 06:00 UTC
    return u - D.timedelta(hours=4 if mar <= u < nov else 5)


_FILED = {}


def _filed(ledger, tk, call_date):
    """실적 8-K(2.02)가 SEC에 접수된 때(장부 filings/index.json의 accepted, 미국 동부): 'bmo' 개장 전(전날 장 마감 뒤 접수 포함), 'dmh' 장중, 'amc' 장 마감 뒤, 없으면 None.
    개장 전에 접수됐으면 발표도 그 앞이니 첫 반응은 발표일이다. 장중이나 마감 뒤 접수는 아침 발표를 늦게 낸 것일 수 있어 다른 근거와 함께만 쓴다."""
    if ledger not in _FILED:
        try:
            with open(os.path.join(ledger, 'filings', 'index.json'), encoding='utf-8') as fh:
                _FILED[ledger] = json.load(fh)
        except (OSError, ValueError, TypeError):
            _FILED[ledger] = {}
    cd, got = D.date.fromisoformat(str(call_date)[:10]), []
    for x in _FILED[ledger].get(tk) or []:
        if x.get('form') != '8-K' or '2.02' not in (x.get('items') or '') or not x.get('accepted'):
            continue
        t = _et(D.datetime.fromisoformat(x['accepted'].replace('Z', '+00:00')))
        m = t.hour * 60 + t.minute
        if t.date() == cd:
            got.append('bmo' if m < 570 else 'amc' if m >= 960 else 'dmh')
        elif t.date() < cd and x.get('filed') == cd.isoformat() and m >= 960:
            got.append('bmo')
    return min(got, key=('bmo', 'dmh', 'amc').index) if got else None


def _greets(ledger, tk, call_date):
    """콜 첫머리 인사말 — 아침 인사 'bmo', 오후·저녁 인사 'amc', 둘 다거나 없으면 None. 이것만으로는 쓰지 않는다(전날 밤 발표하고 아침에 콜을 여는 회사, 시차가 있는 회사)."""
    try:
        with open(os.path.join(ledger, 'digest', 'calls', f'{str(call_date)[:10]}-{tk}.json'), encoding='utf-8') as fh:
            d = json.load(fh)
    except (OSError, ValueError, TypeError):
        return None
    g = set(re.findall(r'(?i)good (morning|afternoon|evening)', json.dumps(d.get('sections') or d, ensure_ascii=False)[:9000]))
    g = {x.lower() for x in g}
    return 'bmo' if g == {'morning'} else 'amc' if g and 'morning' not in g else None


def session_of(hub, ledger, tk, call_date):
    """발표가 장 전·장중·장 마감 뒤 중 언제였나. SEC 접수 시각이 개장 전이면 그것이 가장 확실하고, 다음이 콜 시각과 일정 자료(_session),
    둘 다 없으면 SEC 접수, 콜 인사말, 그 회사가 늘 발표하던 때 가운데 둘이 같을 때만. 그래도 모르면 (None, None) — 반응을 쓰지 않는다(12/29 디자인팀: 모르는 회사 81곳을 모두 장 마감 뒤로 셈해 GEV·CAT이 하루 밀렸음)."""
    f = _filed(ledger, tk, call_date) if ledger else None
    if f == 'bmo':
        return 'bmo', 'SEC 접수 시각'
    s = _session(hub, ledger, tk, call_date)
    if s[0]:
        return s
    g = _greets(ledger, tk, call_date) if ledger else None
    hb = {('amc' if h == 'amc' else 'bmo') for (t, _), h in _CAL_HOUR[hub].items() if t == tk}
    h = hb.pop() if len(hb) == 1 else None
    if f == 'amc' and 'amc' in (g, h) or f == 'amc' and g is None and h is None:
        return 'amc', 'SEC 접수 시각'
    if f == 'dmh':
        return ('bmo', '콜 인사말과 늘 발표하던 때') if g == h == 'bmo' else (None, None)
    if f is None and g and g == h:
        return g, '콜 인사말과 늘 발표하던 때'
    return None, None


def _session(hub, ledger, tk, call_date):
    """발표가 장 전(bmo)·장중(dmh)·장 마감 뒤(amc) 중 언제였나 — 모르면 None(12/20 P0 주가 반응: 모두 장 마감 뒤로 가정해 장 전 발표 회사의 반응 날짜가 하루 밀렸음).
    ① 콜 시각(seoks-ledger digest/calls/<발표일>-<티커>.json eq_meta.callDate, 미국 동부 시각으로):
       발표일 당일 16시 전 콜 → 장 전 발표(bmo), 당일 16시 뒤 콜·다음 날 콜 → 장 마감 뒤(amc). 자정(시각 없음)·날짜가 동떨어진 값은 버림
    ② 발표 일정 자료의 hour — 같은 회사·같은 날 줄만. 이미 발표된 줄(core/data/earnings_season.json, 넉 달 누적)이 먼저, 없으면 일정표(earnings_cal*.json)
    둘이 다르면: 콜이 발표일 장 마감 전에 실제로 열렸으면(①이 bmo) 그쪽을 따르고(앞날 일정표는 장 전 발표를 amc로 적는 일이 있음 — CVS·TJX), 그 밖에는 None.
    돌려주는 값: (session, 출처) 또는 (None, None)."""
    if hub not in _CAL_HOUR:
        m = {}
        for name in ('earnings_cal_ahead.json', 'earnings_cal.json', 'earnings_season.json'):   # 뒤에 읽는 것이 덮음 — 발표된 줄이 가장 믿을 만함
            try:
                with open(os.path.join(hub, 'core', 'data', name), encoding='utf-8') as fh:
                    c = json.load(fh)
                ix = {k: i for i, k in enumerate(c.get('cols') or [])}
                for r in c.get('rows') or []:
                    h = str(r[ix['hour']] or '').strip().lower()
                    if h in ('bmo', 'amc', 'dmh'):
                        m[(r[ix['symbol']], str(r[ix['date']])[:10])] = h
            except (OSError, ValueError, KeyError, IndexError, TypeError):
                pass
        _CAL_HOUR[hub] = m
    a = _CAL_HOUR[hub].get((tk, str(call_date)[:10]))
    b = None
    if ledger:
        try:
            with open(os.path.join(ledger, 'digest', 'calls', f'{str(call_date)[:10]}-{tk}.json'), encoding='utf-8') as fh:
                d = json.load(fh)
            raw = str(((d.get('eq_meta') or {}).get('callDate')) or '')
            t = D.datetime.fromisoformat(raw.replace('Z', '+00:00')) if raw else None
            if t and t.tzinfo and not (t.hour == 0 and t.minute == 0):
                et = _et(t)
                gap = (et.date() - D.date.fromisoformat(str(call_date)[:10])).days
                if gap == 0:
                    b = 'amc' if et.hour >= 16 else 'bmo'
                elif 1 <= gap <= 4:
                    b = 'amc'
        except (OSError, ValueError, KeyError, TypeError):
            b = None
    if a and b and (a == 'amc') != (b == 'amc'):
        return ('bmo', '콜 시각(일정 자료와 다름)') if b == 'bmo' else (None, None)
    if b:
        return (a if a in ('bmo', 'dmh') and b == 'bmo' else b), '콜 시각'
    if a:
        return a, '발표 일정 자료'
    return None, None


def reaction(hub, tk, call_date, bench, session=None):
    """발표 뒤 주가 반응. 기준 종가: 장 마감 뒤 발표(amc) → 발표일 종가, 장 전·장중 발표(bmo·dmh) → 전 거래일 종가(발표일 종가가 첫 반응).
    d1 = 기준 뒤 첫 거래일, d5 = 다섯째 거래일(아직 안 왔으면 마지막 종가 + d5_partial). 발표 시각을 모르면(session 없음) 첫 거래일이 언제인지 몰라 d1·d5를 비운다. session·base_date를 같이 돌려준다."""
    px, src = load_px(hub, tk)
    if not px:
        return None
    cd = D.date.fromisoformat(call_date)
    before = [i for i, (d, _) in enumerate(px) if d <= cd]
    if not before:   # 주가 자료가 발표일보다 뒤에서 시작 — 기준을 잡을 수 없음
        return None
    idx0 = max(before)
    if session in ('bmo', 'dmh') and px[idx0][0] == cd and idx0 > 0:
        idx0 -= 1   # 장 전·장중 발표: 발표일 종가에 이미 반응이 들어 있으므로 전 거래일 종가가 기준
    b = dict(bench)
    out = {'src': src, 'base_date': str(px[idx0][0]), 'base': px[idx0][1], 'session': session}
    for n, key in ((1, 'd1'), (5, 'd5')) if session else ():
        j = idx0 + n
        partial = False
        if j >= len(px):
            j = len(px) - 1
            partial = True
        if j <= idx0:
            continue
        r = 100 * (px[j][1] / px[idx0][1] - 1)
        out[key] = round(r, 1)
        out[key + '_date'] = str(px[j][0])
        out[key + '_days'] = j - idx0
        out[key + '_partial'] = partial
        d0, d1 = px[idx0][0], px[j][0]
        if d0 in b and d1 in b:
            out[key + '_excess'] = round(r - 100 * (b[d1] / b[d0] - 1), 1)
    out['last_date'] = str(px[-1][0])
    out['last_chg'] = round(100 * (px[-1][1] / px[idx0][1] - 1), 1)
    return out


# ---------- 숫자 칸 ----------
def numbers_for(card, nums, guide):
    tk = card['ticker']
    g = guide.get(tk, {})
    q = None
    series = nums.get(tk, {}).get('quarters', [])
    ov = g.get('pr_override')
    if ov:
        q = dict(ov)
        q['src'] = ov['src']
        prev = series[-1] if series else {}
        q['gross_margin_qoq_bp'] = round(100 * (q['gross_margin_pct'] - prev.get('gross_margin_pct', q['gross_margin_pct'])))
        q['op_margin_pct'] = round(100 * q['op_income'] / q['revenue'], 1)
        q['revenue_qoq_pct'] = round(100 * (q['revenue'] / (prev['revenue'] / 1e6) - 1), 1) if prev.get('revenue') else None
        q['inventory_qoq_pct'] = round(100 * (q['inventory'] / (prev['inventory'] / 1e6) - 1), 1) if prev.get('inventory') else None
        q['receivables_qoq_pct'] = round(100 * (q['receivables'] / (prev['receivables'] / 1e6) - 1), 1) if prev.get('receivables') else None
        q['prev_yoy'] = prev.get('revenue_yoy_pct')
        ya = next((x for x in series if 350 <= (D.date.fromisoformat(q['end']) - D.date.fromisoformat(x['end'])).days <= 380), None)
        for k in ('inventory', 'receivables'):
            if ya and ya.get(k):
                q[k + '_yoy_pct'] = round(100 * (q[k] / (ya[k] / 1e6) - 1), 1)
        unit = 1
    else:
        q = dict(series[-1]) if series else {}
        q['prev_yoy'] = series[-2].get('revenue_yoy_pct') if len(series) > 1 else None
        q['src'] = f"SEC XBRL companyfacts({nums.get(tk, {}).get('source', '')})"
        unit = 1e6
    m = lambda k: (round(q[k] / unit, 1) if q.get(k) is not None else None)
    actual = g.get('actual_basis') or m('revenue')
    n = {
        'revenue': m('revenue'), 'revenue_yoy_pct': q.get('revenue_yoy_pct'), 'gross_margin_pct': q.get('gross_margin_pct'),
        'op_margin_pct': q.get('op_margin_pct'), 'eps': q.get('eps_diluted'), 'guide_revenue_mid': g.get('next_guide_mid'),
        'capex': m('capex'),
        # 추가 칸(설계 3-2·3-6)
        'unit': 'USD_m', 'period_end': q.get('end'), 'revenue_qoq_pct': q.get('revenue_qoq_pct'),
        'gross_margin_qoq_bp': q.get('gross_margin_qoq_bp'), 'inventory': m('inventory'), 'inventory_qoq_pct': q.get('inventory_qoq_pct'),
        'receivables': m('receivables'), 'receivables_qoq_pct': q.get('receivables_qoq_pct'), 'rpo': m('rpo'),
        'inventory_yoy_pct': q.get('inventory_yoy_pct'), 'receivables_yoy_pct': q.get('receivables_yoy_pct'),
        'prev_revenue_yoy_pct': q.get('prev_yoy'),
        'guide_prev_mid': g.get('prev_guide_mid'), 'guide_basis': g.get('actual_basis_name', '매출'),
        'beat_vs_guide_pct': round(100 * (actual / g['prev_guide_mid'] - 1), 1) if g.get('prev_guide_mid') and actual else None,
        'guide_next_vs_actual_pct': round(100 * (g['next_guide_mid'] / actual - 1), 1) if g.get('next_guide_mid') and actual else None,
        'guide_dir': g.get('guide_dir'), 'fy_change': g.get('fy_change'), 'guide_src': [g.get('prev_src'), g.get('next_src')],
        'vs_consensus': None, 'src': q.get('src'),
    }
    return n


def read_label(beat, r1):
    if beat is None or r1 is None:
        return None
    if beat >= 0 and r1 < 0:
        return '기대 과열(가이던스 상회 + 주가 하락)'
    if beat >= 0 and r1 >= 0:
        return '확인(가이던스 상회 + 주가 상승)'
    if beat < 0 and r1 >= 0:
        return '바닥 기대(가이던스 하회 + 주가 상승)'
    return '실망(가이던스 하회 + 주가 하락)'


# ---------- 선 ----------
def to_ticker(m):
    t = m.get('ticker')
    if t:
        return t
    for k, v in PRIVATE.items():
        if k.lower() in m['company'].lower():
            return v
    return None


def intensity(quote):
    if re.search(r'[$%]|\d', quote or ''):
        return 15, '금액·비중 언급'
    if PRODUCT.search(quote or ''):
        return 10, '구체 제품 언급'
    return 5, '이름만'


def edge_key(a, b, rel):
    if rel == 'customer':  # a가 b를 고객이라 함 → a가 공급
        return (a, b, 'supply')
    if rel == 'supplier':
        return (b, a, 'supply')
    x, y = sorted([a, b])
    return (x, y, rel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', required=True)
    ap.add_argument('--hub', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--gpt', default='')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    W = a.work
    nums = json.load(open(os.path.join(W, 'data', 'numbers.json')))
    guide = json.load(open(os.path.join(W, 'data', 'guide.json')))
    l10k = json.load(open(os.path.join(W, 'data', 'links_10k.json')))['links'] if os.path.exists(os.path.join(W, 'data', 'links_10k.json')) else []
    src = Sources(W, a.ledger)
    spy, _ = load_px(a.hub, 'SPY')
    cards = {}
    for p in sorted(glob.glob(os.path.join(W, 'cards', 'a', '*.text.json'))):
        c = json.load(open(p))
        tk = c['ticker']
        c['card_id'] = f"{tk}-FY{c['fiscal_year']}Q{c['fiscal_quarter']}"
        c['name'] = NAMES.get(tk, tk)
        c['group'] = next(k for k, v in GROUPS.items() if tk in v['members'])
        c['numbers'] = numbers_for(c, nums, guide)
        c['reaction'] = reaction(a.hub, tk, c['call_date'], spy)
        r1 = (c['reaction'] or {}).get('d1')
        c['reaction_read'] = read_label(c['numbers']['beat_vs_guide_pct'], r1)
        chk = []
        for kind in ('claims', 'mentions', 'risks_new'):
            for it in c.get(kind, []):
                it['check'] = check_quote(src, c, it)
                chk.append(it['check'])
        done = [x for x in chk if x['match'] is not None]
        c['validation'] = {
            'quote_items': len(chk), 'code_checked': len(done),
            'quote_match_rate': round(sum(1 for x in done if x['match']) / len(done), 3) if done else None,
            'loc_ok_rate': round(sum(1 for x in done if x['loc_ok']) / len(done), 3) if done else None,
            'len_violations': sum(1 for x in chk if not x['len_ok']),
            'manual': len(chk) - len(done),
            'required_topics': ['guidance', 'demand', 'supply', 'inventory', 'capex', 'customers', 'pricing', 'margin'],
            'model_tier': 'high', 'model': 'claude-opus-5-5', 'prompt_version': 'card-v1-preview',
        }
        have = {x['topic'] for x in c['claims']} | set(c.get('not_discussed', []))
        c['validation']['missing_topics'] = [t for t in c['validation']['required_topics'] if t not in have]
        cards[tk] = c

    # 이전 분기 보도자료(반복 확인용) — 같은 회사 8-K 중 오래된 것
    def prev_pr_text(tk):
        fs = sorted(glob.glob(os.path.join(W, 'raw', 'sec', tk, '*.txt')))
        return open(fs[0]).read() if len(fs) > 1 else ''

    def mentions_in_text(text, tk2):
        return any(re.search(r'\b' + re.escape(n) + r'\b', text or '') for n in SEARCH_NAMES.get(tk2, [NAMES.get(tk2, tk2)]))

    # B 카드(직전 분기) — 있으면 반복 근거·과거 기록·합 맞춤에 씀
    bdir = os.path.join(a.ledger, 'radar', 'cards', 'b')
    bcards = {}
    for p in sorted(glob.glob(os.path.join(bdir, '*.json'))):
        try:
            b = json.load(open(p))
            bcards[f"{b['ticker']}-FY{b['fiscal_year']}Q{b['fiscal_quarter']}"] = b
        except Exception:
            pass

    edges = {}
    for tk, c in cards.items():
        for m in c['mentions']:
            t2 = to_ticker(m)
            if not t2 or t2 == tk:
                continue
            k = edge_key(tk, t2, m['relation'])
            e = edges.setdefault(k, {'a': k[0], 'b': k[1], 'type': k[2], 'evidence': [], 'quarters': set(), 'said_by': set()})
            pts, why = intensity(m['quote'])
            e['evidence'].append({'by': tk, 'card': c['card_id'], 'kind': '카드 언급', 'relation': m['relation'], 'quote': m['quote'],
                                  'where': m['where'], 'intensity': pts, 'intensity_why': why, 'check': m.get('check')})
            e['quarters'].add(c['card_id'])
            e['said_by'].add(tk)
    for l in l10k:
        t2 = l.get('counterparty_ticker')
        if not l.get('verified') or not t2:
            continue
        k = edge_key(l['ticker'], t2, l['relation'])
        e = edges.setdefault(k, {'a': k[0], 'b': k[1], 'type': k[2], 'evidence': [], 'quarters': set(), 'said_by': set()})
        e['evidence'].append({'by': l['ticker'], 'kind': '10-K', 'relation': l['relation'], 'basis': l['basis'], 'item': list(l['found_in'].keys()),
                              'note': l.get('note'), 'url': l.get('filing_url'), 'disclosure_pts': l['disclosure_pts'],
                              'intensity': 15 if l.get('share_pct') else 10, 'intensity_why': '매출 비중 공시' if l.get('share_pct') else '공급처·협력처로 이름 공시'})
    # 점수
    out_edges = []
    for k, e in edges.items():
        A, B = e['a'], e['b']
        disc = max([x.get('disclosure_pts', 0) for x in e['evidence'] if x['kind'] == '10-K'] or [0])
        # 상호: 양쪽 다 상대 이름을 말했나(카드 언급 또는 상대 녹취록·보도자료 원문 코드 검색)
        mutual_src = []
        for x, y in ((A, B), (B, A)):
            said = x in e['said_by']
            if not said and x in cards:
                turns = src.transcript(cards[x]) or {}
                if any(mentions_in_text(t, y) for t in turns.values()):
                    said = True
                    mutual_src.append(f'{x} 녹취록에 {y} 이름(코드 검색)')
            e.setdefault('side', {})[x] = said
        mutual = 20 if all(e['side'].values()) else 0
        # 반복: 이번 분기 + 직전 분기(이전 보도자료 원문·B 카드)
        qs = 1 if e['said_by'] else 0
        prevq = []
        for x in e['said_by']:
            other = B if x == A else A
            if mentions_in_text(prev_pr_text(x), other):
                prevq.append(f'{x} 직전 분기 보도자료')
            for bid, b in bcards.items():
                if b['ticker'] == x and any(to_ticker({'company': mm.get('company', ''), 'ticker': mm.get('company') if re.fullmatch(r'[A-Z.]{1,6}', mm.get('company', '')) else None}) == other for mm in b.get('mentions', [])):
                    prevq.append(f'B 카드 {bid}')
        if prevq:
            qs += 1
        rep = {0: 0, 1: 5, 2: 12}.get(qs, 20)
        inten = max([x['intensity'] for x in e['evidence']] or [0])
        recent = 10 if e['said_by'] else (5 if disc else 0)
        score = disc + mutual + rep + inten + recent
        width = '굵은 선' if score >= 80 else ('보통 선' if score >= 50 else '가는 선')
        solid_ok = bool(mutual or qs >= 2 or disc >= 35)
        # 규칙 판정
        verdict, rule, why = '대기', 'R6', '상대 카드가 아직 없음(발표 전이거나 대상 밖)'
        if A in cards and B in cards and e['type'] == 'supply':
            ca, cb = cards[A], cards[B]
            dem_b = [x for x in cb['claims'] if x['topic'] == 'demand']
            dem_a = [x for x in ca['claims'] if x['topic'] == 'demand']
            b_up = any(x['direction'] == 'up' and x['strength'] >= 2 for x in dem_b)
            b_rev = (cb['numbers'].get('revenue_yoy_pct') or 0) > 0
            a_up = any(x['direction'] == 'up' and x['strength'] >= 2 for x in dem_a)
            if a_up and b_up and b_rev:
                verdict, rule, why = '진짜', 'R1', f'{A}의 수요 상향 주장과 {B}의 수요 상향 주장·매출 증가가 같은 방향'
            elif a_up and not b_up:
                verdict, rule, why = '의심', 'R2', f'{A}는 수요를 세게 말했지만 {B}는 그만큼 말하지 않음'
            else:
                verdict, rule, why = '확인 중', '-', '방향 비교 재료 부족'
        elif A in cards and B in cards:
            verdict, rule, why = '참고', '-', '협력·경쟁 선은 R1~R5를 쓰지 않고 점유율·말만 비교(설계 4-1)'
        out_edges.append({
            'id': f'{A}-{B}-{e["type"]}', 'a': A, 'b': B, 'type': e['type'], 'score': score, 'width': width,
            'parts': {'공시': disc, '상호': mutual, '반복': rep, '강도': inten, '최근': recent},
            'parts_why': {'반복': prevq or (['이번 분기만'] if e['said_by'] else ['10-K만']), '상호': mutual_src or [f"{x}: {'말함' if v else '안 말함'}" for x, v in e['side'].items()]},
            'status': '후보(점선)' if not solid_ok else '실선 자격(코드) — 확정은 월간 협의체',
            'verdict': verdict, 'rule': rule, 'verdict_why': why, 'evidence': e['evidence'],
        })
    out_edges.sort(key=lambda x: -x['score'])

    # R3 재고·채권 경고(노드)
    r3 = {}
    for tk, c in cards.items():
        n = c['numbers']
        # 전년 대비로 비교(소프트웨어 연간 청구 같은 계절성을 피함) — 전년 값이 없으면 전 분기 대비
        for base, nm in (('inventory', '재고'), ('receivables', '매출채권')):
            for per, rk, lab in (('yoy', 'revenue_yoy_pct', '전년 대비'), ('qoq', 'revenue_qoq_pct', '전 분기 대비')):
                x, rv = n.get(f'{base}_{per}_pct'), n.get(rk)
                if x is None or rv is None:
                    continue
                if x - rv >= 10:
                    r3.setdefault(tk, []).append(f'{nm} {lab} {x}% − 매출 {rv}% = {round(x-rv,1)}%p(≥10%p)')
                break
    for e in out_edges:
        w = [f'{x}: ' + '; '.join(r3[x]) for x in (e['a'], e['b']) if x in r3]
        if w:
            e['r3'] = w
    # R5 말투 꺾임 전파(잠정 — 직전 카드가 없어 이번 분기 '하락' 주장으로 셈)
    r5 = {}
    for topic in ('margin', 'demand', 'pricing', 'supply'):
        who = [tk for tk, c in cards.items() if any(x['topic'] == topic and x['direction'] == 'down' for x in c['claims'])]
        if len(who) >= 3:
            r5[topic] = who
    # 교차 기업: 서로 다른 묶음 2개 이상의 카드 회사와 연결
    touch = {}
    for e in out_edges:
        for x, y in ((e['a'], e['b']), (e['b'], e['a'])):
            if y in cards:
                touch.setdefault(x, set()).add(cards[y]['group'])
    watch = [{'ticker': t, 'name': NAMES.get(t, t), 'groups': sorted(GROUPS[g]['name'] for g in gs), 'n': len(gs),
              'edges': sum(1 for e in out_edges if t in (e['a'], e['b']))}
             for t, gs in touch.items() if len(gs) >= 2]
    watch.sort(key=lambda x: (-x['n'], -x['edges']))

    # 면: 산업 온도계(시험판 산식)
    faces = []
    for gid, g in GROUPS.items():
        mem = [cards[t] for t in g['members'] if t in cards]
        if not mem:
            continue
        acc, gd, gn, gm, rx = [], [], [], [], []
        for c in mem:
            n = c['numbers']
            if n.get('revenue_yoy_pct') is not None and n.get('prev_revenue_yoy_pct') is not None:
                acc.append(clip((n['revenue_yoy_pct'] - n['prev_revenue_yoy_pct']) / 10))
            gd.append({'raise': 1, 'hold': 0, 'cut': -1}.get(n.get('guide_dir'), 0))
            if n.get('guide_next_vs_actual_pct') is not None:
                gn.append(clip(n['guide_next_vs_actual_pct'] / 15))
            if n.get('gross_margin_qoq_bp') is not None:
                gm.append(clip(n['gross_margin_qoq_bp'] / 200))
            ex = (c['reaction'] or {}).get('d1_excess')
            if ex is not None:
                rx.append(clip(ex / 10))
        avg = lambda xs: sum(xs) / len(xs) if xs else 0.0
        comp = {
            '매출 성장 가속(25)': round(25 * (avg(acc) + 1) / 2, 1),
            '가이던스 상향 비율(15)': round(15 * (avg(gd) + 1) / 2, 1),
            '다음 분기 가이던스 성장(15)': round(15 * (avg(gn) + 1) / 2, 1),
            '매출총이익률 방향(20)': round(20 * (avg(gm) + 1) / 2, 1),
            '주가 반응(25)': round(25 * (avg(rx) + 1) / 2, 1),
        }
        score = round(sum(comp.values()))
        phase = '가속' if score >= 70 else ('유지' if score >= 55 else ('둔화' if score >= 40 else '꺾임 주의'))
        faces.append({'id': gid, 'name': g['name'], 'members': [c['ticker'] for c in mem], 'score': score, 'phase': phase, 'parts': comp,
                      'raw': {'성장 가속(%p)': [round((c['numbers']['revenue_yoy_pct'] or 0) - (c['numbers']['prev_revenue_yoy_pct'] or 0), 1) for c in mem],
                              '가이던스': [c['numbers']['guide_dir'] for c in mem],
                              '다음 분기 가이던스/이번 분기(%)': [c['numbers']['guide_next_vs_actual_pct'] for c in mem],
                              '매출총이익률 변화(bp)': [c['numbers']['gross_margin_qoq_bp'] for c in mem],
                              '1일 초과 반응(%p)': [(c['reaction'] or {}).get('d1_excess') for c in mem]},
                      'pending': [t for t in g['members'] if t not in cards]})

    # 교차검증(GPT) — 주제 방향 + 언급 기업
    cross = []
    if a.gpt and os.path.exists(a.gpt):
        gres = json.load(open(a.gpt)).get('result', {})
        for gc in gres.get('cards', []):
            c = cards.get(gc['ticker'])
            if not c:
                continue
            rows, agree = [], 0.0
            for t in c['validation']['required_topics']:
                mine = [x for x in c['claims'] if x['topic'] == t]
                md = 'not_discussed' if not mine else max(mine, key=lambda x: x['strength'])['direction']
                gd_ = gc['topics'].get(t, {}).get('direction')
                s = 1.0 if md == gd_ else (0.5 if 'mixed' in (md, gd_) else 0.0)
                agree += s
                rows.append({'topic': t, 'a': md, 'gpt': gd_, 'score': s, 'gpt_why': gc['topics'].get(t, {}).get('why', '')[:120]})
            mine_m = {to_ticker(m) or m['company'] for m in c['mentions']}
            g_m = {((m.get('ticker') or '').split() or [m['company']])[0] for m in gc.get('mentions', [])}
            g_m |= {PRIVATE.get(m['company'], m['company']) for m in gc.get('mentions', [])}
            hit = [x for x in mine_m if x in g_m or NAMES.get(x, '') in g_m]
            m_items = len(mine_m)
            rate = (agree + len(hit)) / (len(rows) + m_items)
            cross.append({'ticker': gc['ticker'], 'topics': rows, 'topic_agree': round(agree / len(rows), 3),
                          'mentions_a': sorted(mine_m), 'mentions_hit': sorted(hit), 'gpt_mentions_n': len(gc.get('mentions', [])),
                          'agreement': round(rate, 3), 'status': 'agree' if rate >= 0.85 else '사람 확인'})
            c['validation']['cross_check'] = {'gpt': round(rate, 3), 'gemini': None}

    # 합 맞춤(MU FY2026Q4 교차 카드 등 — A·B가 같은 회사·분기를 쓴 것)
    fit = []
    for bid, b in bcards.items():
        c = next((x for x in cards.values() if x['card_id'] == bid), None)
        if not c:
            continue
        rows = []
        bn = b.get('numbers', {})
        for k in ('revenue', 'revenue_yoy_pct', 'gross_margin_pct', 'op_margin_pct', 'eps', 'guide_revenue_mid', 'capex'):
            av, bv = c['numbers'].get(k), bn.get(k)
            bvn = None
            if isinstance(bv, (int, float)):
                bvn = float(bv)
            elif isinstance(bv, str):
                mm = re.search(r'([\d.,]+)\s*(B|billion|M|million)?', bv.replace(',', ''))
                if mm:
                    bvn = float(mm.group(1)) * (1000 if (mm.group(2) or '').lower().startswith('b') else 1)
            ok = None
            if av is not None and bvn is not None:
                ok = abs(av - bvn) <= max(0.02 * abs(av), 0.05)
            rows.append({'item': k, 'a': av, 'b': bv, 'match': ok})
        aq = [norm(x['quote']) for x in c['claims']]
        bq = [norm(x.get('quote', '')) for x in b.get('claims', [])]

        def sim(x, y):
            sx, sy = set(x.split()), set(y.split())
            return len(sx & sy) / max(1, len(sx | sy))
        overlap = [(i, j) for i, x in enumerate(aq) for j, y in enumerate(bq) if sim(x, y) >= 0.5]
        am = {to_ticker(m) or m['company'] for m in c['mentions']}
        bm = {m.get('company') for m in b.get('mentions', [])}
        bm_t = {x if re.fullmatch(r'[A-Z.]{1,6}', x or '') else next((k for k, v in SEARCH_NAMES.items() if any(n.lower() in (x or '').lower() for n in v)), x) for x in bm}
        tone = {k: {'a': c['tone'].get(k), 'b': b.get('tone', {}).get(k), 'match': c['tone'].get(k) == b.get('tone', {}).get(k)} for k in ('demand', 'supply', 'guide')}
        bchk = [check_quote(src, c, {'quote': x.get('quote', ''), 'where': x.get('where', '')}) for x in b.get('claims', [])]
        fit.append({'card_id': bid, 'numbers': rows, 'claims_a': len(aq), 'claims_b': len(bq), 'claims_overlap': len(overlap),
                    'mentions_a': sorted(am), 'mentions_b': sorted(x for x in bm_t if x), 'mentions_common': sorted(am & bm_t),
                    'tone': tone, 'b_quote_match': sum(1 for x in bchk if x['match']), 'b_loc_ok': sum(1 for x in bchk if x['loc_ok']),
                    'b_len_ok': sum(1 for x in bchk if x['len_ok']), 'b_n': len(bchk)})

    # 과거 기록: SEC 8분기 + 가이던스 대비 + B 직전 카드
    history = {}
    for tk, c in cards.items():
        qs = nums.get(tk, {}).get('quarters', [])
        rows = [{'end': q['end'], 'revenue': round(q['revenue'] / 1e6, 1) if q.get('revenue') else None, 'yoy': q.get('revenue_yoy_pct'),
                 'gm': q.get('gross_margin_pct'), 'om': q.get('op_margin_pct'), 'eps': q.get('eps_diluted')} for q in qs]
        if guide.get(tk, {}).get('pr_override'):
            o = guide[tk]['pr_override']
            rows.append({'end': o['end'], 'revenue': o['revenue'], 'yoy': o['revenue_yoy_pct'], 'gm': o['gross_margin_pct'],
                         'om': round(100 * o['op_income'] / o['revenue'], 1), 'eps': o['eps_diluted'], 'note': '보도자료(10-Q 미제출)'})
        prevb = [b for b in bcards.values() if b['ticker'] == tk and (b['fiscal_year'], b['fiscal_quarter']) < (c['fiscal_year'], c['fiscal_quarter'])]
        history[tk] = {'quarters': rows[-8:], 'b_prev': prevb[-1] if prevb else None}

    # 거시 옆 패널(공동 풀 읽기만)
    macro = []
    mb = os.path.join(a.hub, 'core', 'series', 'us_macro_board.json')
    if os.path.exists(mb):
        for x in json.load(open(mb)).get('cards', []):
            macro.append({k: x.get(k) for k in ('name', 'value', 'unit', 'date', 'chg_1w', 'pos_3y', 'read')})
    market = {}
    ix = os.path.join(a.hub, 'chart', 'data', 'index.json')
    if os.path.exists(ix):
        mk = json.load(open(ix)).get('market', {})
        t = mk.get('turn', {})
        market = {'asof': mk.get('asof'), 'state': mk.get('state'), 'vix': mk.get('vix'), 'spy_dd': t.get('spy_dd'), 'qqq_dd': t.get('qqq_dd'),
                  'top_score': t.get('top_score'), 'top_band': t.get('top_band'), 'bottom_band': t.get('bottom_band')}

    out = {'built_at': D.datetime.now(D.timezone(D.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST'),
           'groups': {k: {'name': v['name'], 'members': v['members']} for k, v in GROUPS.items()}, 'names': NAMES,
           'cards': list(cards.values()), 'edges': out_edges, 'r3': r3, 'r5': r5, 'watch': watch, 'faces': faces,
           'cross': cross, 'fit': fit, 'history': history, 'macro': macro, 'market': market,
           'b_cards': sorted(bcards.keys())}
    json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=1, default=list)
    print('카드', len(cards), '선', len(out_edges), '교차 기업', [w['ticker'] for w in watch], '면', [(f['name'], f['score']) for f in faces])
    for tk, c in cards.items():
        v = c['validation']
        print(tk, '인용', v['quote_match_rate'], '위치', v['loc_ok_rate'], '길이 위반', v['len_violations'], '수동', v['manual'], '빠진 주제', v['missing_topics'],
              '반응', (c['reaction'] or {}).get('d1'), (c['reaction'] or {}).get('d1_excess'))
        for kind in ('claims', 'mentions', 'risks_new'):
            for it in c.get(kind, []):
                ck = it['check']
                if ck['match'] is False or ck.get('loc_ok') is False or not ck['len_ok']:
                    print('   !', kind, ck, it['quote'][:80])


if __name__ == '__main__':
    main()
