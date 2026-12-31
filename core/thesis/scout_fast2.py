#!/usr/bin/env python3
"""빠른 트랙 12/18 서버 회차로 들어온 새 지표 6개 — 풀 계열·그림자 지표·알림 카드 (B 일감 20261218-지표탐사-시험, core/factors/README.md 5절).

시험 결과 `core/factors/scout/20261218-결과-서버.md`(사전등록 `20261218-사전등록.md`, 코드 `fasttrack_20261218_server.py`).
scout_fast.py(12/9~12/15 회차)와 같은 틀 — 파일이 커져 회차를 나눔. 논리 카드에는 '그림자'로만(깨짐·근처 셈에 안 넣음).

  twoeo 대만 경제부 ICT+전자제품 수출수주액(월) — 풀 moea:eo_ict_elec, semi 축 그림자 semi.twoeo
        2년 시험: 3개월 합 전년비의 3개월 변화가 클수록 2~3개월 뒤 SMH·NVDA·TSM 강세(ρ +0.28~+0.57) — 후보 가설(+)과 같음
  seaj  SEAJ 일본제 반도체 장비 판매액 3MMA(월) — 풀 seaj:semi_billings_3mma, semi 축 그림자 semi.seaj
        2년 시험: 전년비가 높을수록(또 빨라질수록) 1~3개월 뒤 SMH·MU·AMAT 약세(ρ −0.41~−0.72) — 후보 가설(+)과 반대(사이클 후반)
  csun  C SUN(2467) 월매출(월) — 풀 twse:rev_2467, semi 축 그림자 semi.csun
        2년 시험: 3개월 합 전년비가 높을수록 1~3개월 뒤 SMH·TSM 약세(ρ −0.31~−0.56) — 후보 가설(+)과 반대
  chpt  CHPT(6510) 월매출(월) — 풀 twse:rev_6510, semi 축 그림자 semi.chpt
        2년 시험: 3개월 합 전년비의 3개월 변화가 클수록 1~3개월 뒤 SMH·TSM 약세(ρ −0.29~−0.54) — 후보 가설(+)과 반대
  vix1d Cboe VIX1D ÷ VIX(일) — 풀 cboe:vix1d(+ fred:VIXCLS), ai 축 그림자 ai.vix1d
        2년 시험: log(VIX1D÷VIX) 5일 평균이 높을수록(하루짜리 겁이 30일보다 클수록) 40영업일 뒤 SPY·QQQ·SMH 강세(ρ +0.23~+0.33) — 후보 가설(−)과 반대(역발상)
  hoodm Robinhood 신용잔액(Margin Book, 월) — 풀 hood:margin_book, ai 축 그림자 ai.hoodm
        2년 시험(월 15~16점): 1·3개월 변화가 클수록 1~3개월 뒤 ARKK·SMH·QQQ 약세(ρ −0.31~−0.44) — 후보 가설(+)과 반대(개인 레버리지 과열)
  ergis ERCOT 가스발전 연결계약 체결 용량(GIS Report, 월) — 풀 ercot:gas_ia_mw, ai 축 그림자 ai.ergis (12/25 B 회차)
        2년 시험(월 22~24점): 3개월 변화가 클수록 2~3개월 뒤 PWR·GEV·ETN 강세(ρ +0.38~+0.65) — 후보 가설(+)과 같음. 가족 p 0.086으로 문턱(0.09)에 가까움

하는 일(코드만, 토큰 0 — feed-industry가 run()을 부름): 받기 → 풀(ledger.put_series, 같은 값은 건너뜀) → 알림 카드(소화 카드 풀, 등급 A, 같은 종류 14일에 한 번).
    python3 core/thesis/scout_fast2.py show | run | selftest
"""
import csv
import datetime as dt
import io
import json
import math
import os
import re
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import ledger  # noqa: E402
import scout_fast as sf  # noqa: E402 — 공용 도움 함수(_d·_stale·_ym_back·_with_sign·rows)

KST = ledger.KST
TEST6 = 'core/factors/scout/20261218-결과-서버.md'
GAP_DAYS = 14
UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36',
      'Accept': '*/*', 'Accept-Language': 'en-US,en;q=0.9'}

EO = 'moea:eo_ict_elec'
EO_URLS = ('https://service.moea.gov.tw/EE520/opendata/經濟部統計處_外銷訂單_資訊通訊產品.csv',
           'https://service.moea.gov.tw/EE520/opendata/經濟部統計處_外銷訂單_電子產品.csv')
SEAJ = 'seaj:semi_billings_3mma'
SEAJ_PAGE = 'https://www.seaj.or.jp/statistics/'
VIX1D, VIX = 'cboe:vix1d', 'fred:VIXCLS'
VIX1D_URL = 'https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX1D_History.csv'
TWREV = {'csun': ('2467', 'twse:rev_2467', 'C SUN'), 'chpt': ('6510', 'twse:rev_6510', 'CHPT')}
HOODM = 'hood:margin_book'
HOOD_PAGE = 'https://investors.robinhood.com/news-releases/news-release-details/robinhood-markets-inc-reports-{m}-{y}-operating-data'
ERGIS = 'ercot:gas_ia_mw'
ERCOT_LIST = 'https://www.ercot.com/misapp/servlets/IceDocListJsonWS?reportTypeId=15933'
ERCOT_DOC = 'https://www.ercot.com/misdownload/servlets/mirDownload?doclookupId='
ERGIS_SEED = os.path.join(HERE, '..', 'factors', 'scout', '20261225-ergis.json')   # 시험에 쓴 2023-06~2026-11. 서버가 막혀도 과거 값은 있다
TEST7 = 'core/factors/scout/20261225-결과.md'
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']


def _get(url, timeout=90, headers=None):
    import urllib.request
    p = urllib.parse.urlsplit(url)
    url = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path), p.query, p.fragment))
    with urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, **(headers or {}))), timeout=timeout) as r:
        return r.read()


def _next_month(d, k=1):
    y, m = d.year, d.month + k
    while m > 12:
        y, m = y + 1, m - 12
    return dt.date(y, m, 1)


def _known(day, plus_month, mday):
    return f'{_next_month(sf._d(day), plus_month).replace(day=mday)}T09:00:00+09:00'


def _state_path():
    return os.path.join(ledger.root(), 'state', 'scout_fast2.json')


def _load_state():
    try:
        return json.load(open(_state_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _save_state(st):
    p = _state_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


# ── 받기 ──
def parse_eo(blob):
    """경제부 통계처 수출수주 CSV(민국 연월 'YYYMM', 백만 달러) → {YYYY-MM-01: 값}."""
    out = {}
    for r in csv.reader(io.StringIO(blob.decode('utf-8-sig'))):
        if len(r) < 4 or not re.fullmatch(r'\d{5}', r[2].strip()):
            continue
        p = r[2].strip()
        try:
            out[f'{int(p[:3]) + 1911:04d}-{int(p[3:]):02d}-01'] = float(r[3].replace(',', ''))
        except ValueError:
            continue
    return out


def fetch_eo():
    a, b = (parse_eo(_get(u)) for u in EO_URLS)
    data = sorted((d, a[d] + b[d]) for d in a if d in b and d >= '2015-01-01')
    if len(data) < 24:
        raise ValueError(f'수출수주 줄 {len(data)}')
    n = ledger.put_series(EO, [{'date': d, 'value': v, 'known_at': _known(d, 1, 20)} for d, v in data])
    ledger.register(EO, src='moea', unit='백만 달러(월, 資訊通信+電子 합)', freq='월', axis=['semi'], stage='관찰',
                    history='1984-01~(대만 경제부 통계처 외銷訂單 — data.gov.tw 16361·16362 CSV)',
                    note='대만 ICT+전자제품 수출수주액 — 빠른 편입 2026-12-18 그림자 semi.twoeo (' + TEST6 + ')')
    return n


def parse_seaj_xls(blob):
    """SEAJ 백넘버 xls(반도체) → {YYYY-MM-01: 3MMA 판매액(백만 엔)}. 반도체 시트가 아니면 빈 dict."""
    import xlrd
    sh = xlrd.open_workbook(file_contents=blob).sheet_by_index(0)
    head = ' '.join(str(sh.cell_value(r, 0)) for r in range(min(4, sh.nrows)))
    if 'Semiconductor' not in head and '半導体' not in head:
        return {}
    out, y = {}, None
    for r in range(6, sh.nrows):
        yy, mm, bill = sh.cell_value(r, 0), sh.cell_value(r, 1), sh.cell_value(r, 4)
        if yy not in ('', None):
            try:
                y = int(float(yy))
            except ValueError:
                continue
        mm = ''.join(ch for ch in str(mm) if ch.isdigit() or ch == '.')   # '8R' = 수정 표시
        if not mm or bill in ('', None) or y is None:
            continue
        out[f'{y:04d}-{int(float(mm)):02d}-01'] = float(bill)
    return out


def fetch_seaj():
    page = _get(SEAJ_PAGE).decode('shift_jis', 'ignore')
    data = {}
    for href in dict.fromkeys(re.findall(r'href="([^"]+\.xls)"', page)):
        if 'sample' in href.lower():
            continue
        data = parse_seaj_xls(_get(urllib.parse.urljoin(SEAJ_PAGE, href)))
        if data:
            break
    if len(data) < 24:
        raise ValueError(f'SEAJ 반도체 xls 줄 {len(data)}')
    rows_ = [{'date': d, 'value': v, 'known_at': _known(d, 1, 26)} for d, v in sorted(data.items()) if d >= '2015-01-01']
    n = ledger.put_series(SEAJ, rows_)
    ledger.register(SEAJ, src='seaj', unit='백만 엔(3개월 이동평균)', freq='월', axis=['semi'], stage='관찰',
                    history='2005-01~(SEAJ 일본제 반도체 제조장비 판매액 속보 백넘버 xls)',
                    note='SEAJ 반도체 장비 판매액 3MMA — 빠른 편입 2026-12-18 그림자 semi.seaj (' + TEST6 + ')')
    return n


def parse_cboe_hist(text):
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            d = dt.datetime.strptime(r['DATE'], '%m/%d/%Y').date().isoformat()
            out[d] = float(r['CLOSE'])
        except (KeyError, ValueError):
            continue
    return out


def _next_weekday(day):
    d = sf._d(day) + dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def fetch_vix1d():
    data = parse_cboe_hist(_get(VIX1D_URL, headers={'Origin': 'https://www.cboe.com', 'Referer': 'https://www.cboe.com/'}).decode('utf-8', 'ignore'))
    if len(data) < 250:
        raise ValueError(f'VIX1D 줄 {len(data)}')
    # 장 마감 직후 발표 — 다음 평일 아침(KST)에 앎(사전등록: 다음 거래일 신호)
    n = ledger.put_series(VIX1D, [{'date': d, 'value': v, 'known_at': f'{_next_weekday(d)}T07:00:00+09:00'} for d, v in sorted(data.items())])
    ledger.register(VIX1D, src='cboe', unit='지수(연율 %)', freq='일', axis=['ai'], stage='관찰',
                    history='2022-05~(Cboe VIX1D_History.csv)',
                    note='Cboe 1일 변동성지수 — VIX(fred:VIXCLS)와 비율로 빠른 편입 2026-12-18 그림자 ai.vix1d (' + TEST6 + ')')
    return n


def fetch_twrev(which, start=None):
    """FinMind 무료 API 월매출. 처음 한 번은 2022-01부터, 그 뒤 최근 6달만(수정·늦은 신고 반영)."""
    code, sid, nm = TWREV[which]
    have = sf.rows(sid)
    if start is None:
        start = '2022-01-01' if len(have) < 30 else (dt.datetime.now(KST).date() - dt.timedelta(days=190)).replace(day=1).isoformat()
    js = json.loads(_get(sf.FINMIND.format(code=code, start=start)))
    got = []
    for r in js.get('data') or []:
        try:
            d = f"{int(r['revenue_year']):04d}-{int(r['revenue_month']):02d}-01"
            v = float(r['revenue'])
        except (KeyError, TypeError, ValueError):
            continue
        k = _known(d, 1, 10)   # 사전등록: m+1월 10일(신고 기한). 늦게 낸 달은 실제 신고일
        ct = str(r.get('create_time') or '')[:10]
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', ct) and ct > k[:10]:
            k = f'{ct}T18:00:00+09:00'
        got.append({'date': d, 'value': v, 'known_at': k})
    n = ledger.put_series(sid, got) if got else 0
    ledger.register(sid, src='twse', unit='대만 달러(월매출)', freq='월', axis=['semi'], stage='관찰',
                    history='2022-01~(FinMind TaiwanStockMonthRevenue — 원천 MOPS)',
                    note=f'{nm}({code}) 월매출 — 빠른 편입 2026-12-18 그림자 semi.{which} (' + TEST6 + ')')
    return n


def _pubday(t):
    mo, dd, yy = t.replace(',', '').replace('.', '').split()
    return dt.date(int(yy), [m[:3] for m in MONTHS].index(mo[:3].lower()) + 1, int(dd))


def parse_hood(html_text):
    """월별 운영자료 보도 HTML → {'cur','prev','yago'(십억 달러), 'pub'(날짜)} — 표가 없으면 본문 문장에서 당월만."""
    import html as _h
    x = _h.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html_text)))
    out = {}
    m = re.search(r'Margin Book \$([\d.]+) \$([\d.]+) \(?[+\-]?[\d.]+ ?%\)? \$([\d.]+)', x)
    if m:
        out.update(cur=float(m.group(1)), prev=float(m.group(2)), yago=float(m.group(3)))
    else:
        m = re.search(r'Margin (?:book|balances)[^.]{0,80}?\$([\d.]+) billion', x)
        if m:
            out['cur'] = float(m.group(1))
    p = re.search(r'MENLO PARK, Calif\.[^\d]*?([A-Z][a-z]+\.? \d+, \d{4})', x)
    if p:
        try:
            out['pub'] = _pubday(p.group(1))
        except ValueError:
            pass
    return out


def fetch_hoodm(back=3):
    """최근 back달 중 분기말이 아닌 달의 보도만(분기말 달은 다음 달 보도의 '전월' 칸). 과거 값은 12/18 시험 때 한 번 채움."""
    import urllib.error
    d = dt.datetime.now(KST).date().replace(day=1)
    got = []
    for _ in range(back):
        d = (d - dt.timedelta(days=1)).replace(day=1)   # 한 달 앞으로
        if d.month in (3, 6, 9, 12):
            continue
        try:
            r = parse_hood(_get(HOOD_PAGE.format(m=MONTHS[d.month - 1], y=d.year), timeout=40).decode('utf-8', 'ignore'))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue   # 아직 안 나옴
            raise RuntimeError(f'Robinhood {d:%Y-%m}: HTTP {e.code}') from None
        if not r.get('cur'):
            continue
        pub = r.get('pub') or _next_month(d).replace(day=15)
        got.append({'date': d.isoformat(), 'value': r['cur'], 'known_at': f'{pub}T07:00:00+09:00'})
        if r.get('prev') is not None:
            p = (d - dt.timedelta(days=1)).replace(day=1)
            got.append({'date': p.isoformat(), 'value': r['prev'], 'known_at': f'{pub}T07:00:00+09:00'})
    n = ledger.put_series(HOODM, got) if got else 0
    _register_hood()
    return n


def _register_hood():
    ledger.register(HOODM, src='hood', unit='십억 달러(월말 신용잔액)', freq='월', axis=['ai'], stage='관찰',
                    history='2022-01~(Robinhood 월별 운영자료 보도 — Margin Book, 분기말 달은 다음 달 보도의 전월 칸)',
                    note='Robinhood 개인 신용잔액 — 빠른 편입 2026-12-18 그림자 ai.hoodm (' + TEST6 + ')')


def ergis_docs(js):
    """문서 목록 → {관측월: (공개일, 문서 번호)}. 정정판이 있어도 처음 공개된 판을 쓴다(사전등록 20261225)."""
    out = {}
    for x in json.loads(js)['ListDocsByRptTypeRes']['DocumentList']:
        x = x['Document']
        m = re.match(r'GIS_Report_([A-Za-z]{3})[a-z]*_?(\d{4})', x['FriendlyName'])
        mo = next((i for i, n in enumerate(MONTHS, 1) if m and n.startswith(m.group(1).lower())), None)
        if not mo:
            continue
        k, p = f'{m.group(2)}-{mo:02d}', x['PublishDate'][:10]
        if k not in out or p < out[k][0]:
            out[k] = (p, x['DocID'])
    return out


def ergis_sum(rows):
    """'Project Details - Large Gen' 줄들 → IA Signed가 있는 가스발전 용량 합(MW). 표 모양이 바뀌면 오류."""
    h, s, n = None, 0.0, 0
    for r in rows:
        r = [str(c or '').strip() for c in r]
        if h is None:
            if 'INR' in r and 'Fuel' in r:
                h = [r.index(c) for c in ('INR', 'Fuel', 'Capacity (MW)', 'IA Signed')]
            continue
        inr, fuel, mw, ia = (r[i] if i < len(r) else '' for i in h)
        if 'INR' in inr and fuel == 'GAS':
            n += 1
            s += float(mw) if ia else 0.0
    if n < 10:
        raise RuntimeError(f'ERCOT GIS 표에서 가스발전 {n}건뿐')
    return round(s)


def _large_gen(blob):
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(blob))
    names = re.findall(r'<sheet [^>]*?name="([^"]+)"', z.read('xl/workbook.xml').decode('utf-8'))
    return sf.xlsx_rows(blob, names.index('Project Details - Large Gen'))


def fetch_ergis():
    have = {r['date'][:7] for r in sf.rows(ERGIS)}
    row = lambda k, pub, v: {'date': k + '-01', 'value': v, 'known_at': f'{pub}T23:59:00+09:00'}  # noqa: E731
    n = 0
    if not have:
        with open(ERGIS_SEED, encoding='utf-8') as f:
            seed = json.load(f)['rows']
        n += ledger.put_series(ERGIS, [row(k, v['pub'], v['ia']) for k, v in sorted(seed.items())])
        have = set(seed)
    ledger.register(ERGIS, src='ercot', unit='MW(연결계약 체결 가스발전)', freq='월', axis=['ai'], stage='관찰',
                    history='2023-06~(ERCOT GIS Report 월별 첫 판)', note='ERCOT 가스 연결계약 — 빠른 편입 2026-12-25 그림자 ai.ergis (' + TEST7 + ')')
    for k, (pub, i) in sorted(ergis_docs(_get(ERCOT_LIST)).items()):
        if k > max(have):
            n += ledger.put_series(ERGIS, [row(k, pub, ergis_sum(_large_gen(_get(ERCOT_DOC + i))))])
    return n


# ── 지표 계산 ──
def _monthly(a, upto=None):
    return {r['date'][:7]: r['value'] for r in a if upto is None or sf._d(r['date']) <= upto}


def yoy3_metrics(a, upto=None):
    """3개월 합 전년비(yoy, %)와 그 3개월 변화(chg3, %p)."""
    s = _monthly(a, upto)
    out = {'asof': None, 'yoy': None, 'chg3': None, 'chg3_raw': None}
    if not s:
        return out
    last = max(s)
    out['asof'] = last

    def sum3(k):
        ks = [sf._ym_back(k, i) for i in range(3)]
        return sum(s[x] for x in ks) if all(x in s for x in ks) else None

    def yoy(k):
        a0, a1 = sum3(k), sum3(sf._ym_back(k, 12))
        return (a0 / a1 - 1) * 100 if a0 and a1 else None
    y0, y3 = yoy(last), yoy(sf._ym_back(last, 3))
    if y0 is not None:
        out['yoy'] = round(y0, 1)
        if y3 is not None:
            out.update(chg3=round(y0 - y3, 1), chg3_raw=y0 - y3)
    return out


def seaj_metrics(a, upto=None):
    """3MMA 판매액 전년비(yoy, %)와 그 3개월 변화(chg3, %p)."""
    s = _monthly(a, upto)
    out = {'asof': None, 'level': None, 'yoy': None, 'chg3': None, 'chg3_raw': None}
    if not s:
        return out
    last = max(s)
    out.update(asof=last, level=round(s[last]))

    def yoy(k):
        p = sf._ym_back(k, 12)
        return (s[k] / s[p] - 1) * 100 if k in s and s.get(p) else None
    y0, y3 = yoy(last), yoy(sf._ym_back(last, 3))
    if y0 is not None:
        out['yoy'] = round(y0, 1)
        if y3 is not None:
            out.update(chg3=round(y0 - y3, 1), chg3_raw=y0 - y3)
    return out


def hood_metrics(a, upto=None):
    """신용잔액 로그 1·3개월 변화(%)."""
    s = _monthly(a, upto)
    out = {'asof': None, 'level': None, 'chg1': None, 'chg3': None, 'chg3_raw': None}
    if not s:
        return out
    last = max(s)
    out.update(asof=last, level=s[last])
    for k, key in ((1, 'chg1'), (3, 'chg3')):
        p = s.get(sf._ym_back(last, k))
        if p:
            v = math.log(s[last] / p) * 100
            out[key] = round(v, 1)
            if key == 'chg3':
                out['chg3_raw'] = v
    return out


def vix1d_metrics(a, v, upto=None):
    """log(VIX1D÷VIX) 최근 5일(둘 다 있는 날) 평균 — ratio5. 0 위 = 하루짜리 겁이 30일보다 큼."""
    d1 = {r['date']: r['value'] for r in a if upto is None or sf._d(r['date']) <= upto}
    d2 = {r['date']: r['value'] for r in v}
    both = sorted(d for d in d1 if d in d2 and d1[d] > 0 and d2[d] > 0)
    out = {'asof': max(d1) if d1 else None, 'vix1d': d1[max(d1)] if d1 else None, 'ratio5': None, 'ratio5_raw': None}
    if len(both) >= 5:
        r5 = sum(math.log(d1[d] / d2[d]) for d in both[-5:]) / 5
        out.update(ratio5=round(r5, 3), ratio5_raw=r5, ratio_asof=both[-1])
    return out


SPEC = {   # which: (풀 id, 계산, 끊김 한도(일), 부호 키, 축, 실, 이름, 대상, 높을 때 방향)
    'twoeo': (EO, yoy3_metrics, 75, 'chg3_raw', 'semi', 'foundry-packaging', '대만 ICT·전자 수출수주액', ['SMH', 'NVDA', 'TSM'], '+'),
    'seaj': (SEAJ, seaj_metrics, 75, 'chg3_raw', 'semi', 'foundry-packaging', 'SEAJ 일본제 반도체 장비 판매액(3MMA)', ['SMH', 'MU', 'AMAT'], '-'),
    'csun': (TWREV['csun'][1], yoy3_metrics, 75, 'chg3_raw', 'semi', 'foundry-packaging', 'C SUN(2467) 첨단공정 장비 월매출', ['SMH', 'TSM'], '-'),
    'chpt': (TWREV['chpt'][1], yoy3_metrics, 75, 'chg3_raw', 'semi', 'foundry-packaging', 'CHPT(6510) 테스트 인터페이스 월매출', ['SMH', 'TSM'], '-'),
    'vix1d': (VIX1D, None, 11, 'ratio5_raw', 'ai', 'rates-liquidity', 'VIX1D ÷ VIX', ['SPY', 'QQQ', 'SMH'], '+'),
    'hoodm': (HOODM, hood_metrics, 80, 'chg3_raw', 'ai', 'rates-liquidity', 'Robinhood 개인 신용잔액', ['ARKK', 'SMH', 'QQQ'], '-'),
    'ergis': (ERGIS, hood_metrics, 75, 'chg3_raw', 'ai', 'ai-power', 'ERCOT 가스발전 연결계약 체결 용량', ['PWR', 'GEV', 'ETN'], '+'),
}


def metrics(which, upto=None):
    sid, fn = SPEC[which][0], SPEC[which][1]
    if which == 'vix1d':
        return vix1d_metrics(sf.rows(VIX1D), sf.rows(VIX), upto)
    return fn(sf.rows(sid), upto)


def indicator(which):
    """cards.py가 축마다 부름. status '그림자' — 깨짐·근처 셈에 안 들어감."""
    sid, _, lim, key, axis, _, nm, tg, hi = SPEC[which]
    m = metrics(which)
    tgs = '·'.join(tg)
    base = {'id': which, 'shadow': True, 'asof': m.get('asof')}
    if which == 'vix1d':
        v = m.get('ratio5')
        st = '자료 없음(그림자)' if v is None else ('자료 끊김(그림자)' if sf._stale(m['asof'], lim) else '그림자')
        return dict(base, name='VIX1D ÷ VIX(로그, 5일 평균) — 그림자', value=v, unit='로그비', vix1d=m.get('vix1d'),
                    dir=None if v is None else ('하루 겁 큼' if v > 0 else '하루 겁 작음'),
                    **{'break': f'(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 하루짜리 겁(VIX1D)이 30일 VIX보다 클수록 40영업일 뒤 {tgs} 강세 경향(역발상 — 후보 가설과 반대)',
                       'status': st, 'note': f'빠른 트랙 편입 2026-12-18(2년·일 470~508점 시험 — {TEST6}). 20영업일 쪽은 0 근처 — 40영업일이 본 쓰임, 3개월 실시간 그림자로 다시 봄'})
    if which == 'hoodm':
        v = m.get('chg3')
        st = '자료 없음(그림자)' if v is None else ('자료 끊김(그림자)' if sf._stale(m['asof'], lim) else '그림자')
        return dict(base, name='Robinhood 개인 신용잔액 3개월 변화 — 그림자', value=v, unit='%', level=m.get('level'), chg1=m.get('chg1'),
                    dir=None if v is None else ('늘어남' if v > 0 else '줄어듦'),
                    **{'break': f'(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 신용잔액이 빨리 늘수록 1~3개월 뒤 {tgs} 약세 경향(개인 레버리지 과열 — 후보 가설과 반대)',
                       'status': st, 'note': f'빠른 트랙 편입 2026-12-18(2년·월 15~16점 시험 — {TEST6}). 표본이 작고 분기말 달은 다음 달 보도에서 앎 — 3개월 실시간 그림자로 다시 봄'})
    if which == 'ergis':
        v = m.get('chg3')
        st = '자료 없음(그림자)' if v is None else ('자료 끊김(그림자)' if sf._stale(m['asof'], lim) else '그림자')
        return dict(base, name='텍사스 가스발전 연결계약 용량 3개월 변화 — 그림자', value=v, unit='%', level=m.get('level'), chg1=m.get('chg1'),
                    dir=None if v is None else ('늘어남' if v > 0 else '줄어듦' if v < 0 else '그대로'),
                    **{'break': f'(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 계약 용량이 빨리 늘수록 2~3개월 뒤 {tgs} 강세 경향(후보 가설과 같음)',
                       'status': st, 'note': f'빠른 트랙 편입 2026-12-25(2년·월 22~24점 시험 — {TEST7}). 2026년 1월 급증 한 번의 몫이 크고 문턱을 겨우 넘음 — 3개월 실시간 그림자로 다시 봄'})
    v = m.get('yoy') if which in ('seaj', 'csun') else m.get('chg3')
    st = '자료 없음(그림자)' if m.get('yoy') is None else ('자료 끊김(그림자)' if sf._stale(m['asof'], lim) else '그림자')
    what = {'twoeo': ('3개월 합 전년비 3개월 변화', '%p'), 'seaj': ('전년비', '%'), 'csun': ('3개월 합 전년비', '%'), 'chpt': ('3개월 합 전년비 3개월 변화', '%p')}[which]
    see = {'twoeo': f'수주 전년비가 3개월 새 빨라질수록 2~3개월 뒤 {tgs} 강세 경향(후보 가설과 같음)',
           'seaj': f'장비 판매 전년비가 높고 빨라질수록 1~3개월 뒤 {tgs} 약세 경향(사이클 후반 — 후보 가설과 반대)',
           'csun': f'월매출 전년비가 높을수록 1~3개월 뒤 {tgs} 약세 경향(후보 가설과 반대)',
           'chpt': f'월매출 전년비가 3개월 새 빨라질수록 1~3개월 뒤 {tgs} 약세 경향(후보 가설과 반대, MPI와 상관 0.70)'}[which]
    return dict(base, name=f'{nm} {what[0]} — 그림자', value=v, unit=what[1], yoy=m.get('yoy'), chg3=m.get('chg3'),
                dir=None if m.get('chg3') is None else ('빨라짐' if m['chg3'] > 0 else '느려짐'),
                **{'break': f'(그림자 — 깨짐 판정에 넣지 않음) 볼 것: {see}', 'status': st,
                   'note': f'빠른 트랙 편입 2026-12-18(2년·월 21~24점 시험 — {TEST6}). 2025~2026 반도체 랠리 한 번에 실린 표본 — 3개월 실시간 그림자로 다시 봄'})


# ── 알림 카드 ──
def triggers(which, prev, cur):
    """부호 전환(0선 넘나듦) — 전환 자체는 따로 시험 안 함. 방향은 시험 부호대로."""
    key, hi, tg = SPEC[which][3], SPEC[which][8], '·'.join(SPEC[which][7])
    a, b = prev.get('sign'), cur.get(key)
    if not a or b is None or b == 0 or (1 if b > 0 else -1) == a:
        return []
    up = b > 0
    d = hi if up else ('-' if hi == '+' else '+')
    if which == 'vix1d':
        line = (f'하루짜리 겁(VIX1D)이 30일 VIX보다 커졌다 — 2년 시험에서 이 비율이 높을수록 40영업일 뒤 {tg} 강세 쪽' if up
                else f'하루짜리 겁(VIX1D)이 다시 30일 VIX 아래로 내려왔다 — 2년 시험에서 이 비율이 낮을수록 40영업일 뒤 {tg} 상대 약세 쪽')
    elif which == 'hoodm':
        line = (f'3개월 새 다시 늘기 시작했다 — 2년 시험에서 빨리 늘수록 1~3개월 뒤 {tg} 약세 쪽' if up
                else f'3개월 새 줄기 시작했다 — 2년 시험에서 줄수록 1~3개월 뒤 {tg} 상대 강세 쪽')
    elif which == 'ergis':
        line = (f'3개월 새 다시 늘기 시작했다 — 2년 시험에서 빨리 늘수록 2~3개월 뒤 {tg} 강세 쪽' if up
                else f'3개월 새 줄기 시작했다 — 2년 시험에서 줄수록 2~3개월 뒤 {tg} 상대 약세 쪽')
    else:
        side = '강세' if d == '+' else '약세'
        line = (f'전년비가 3개월 새 다시 빨라지기 시작했다 — 2년 시험에서 빨라질수록 1~3개월 뒤 {tg} {side} 쪽' if up
                else f'전년비가 3개월 새 느려지기 시작했다 — 2년 시험에서 느려질수록 1~3개월 뒤 {tg} {side} 쪽')
    return [('turn', d, line + '(부호 전환 자체는 따로 시험 안 함)')]


def make_card(which, day, kind, d, line, cur):
    sid, _, _, _, axis, thr, nm, tg, _ = SPEC[which]
    mon = which != 'vix1d'
    if which == 'vix1d':
        nums = [{'what': 'log(VIX1D÷VIX) 5일 평균', 'v': cur.get('ratio5'), 'u': '', 'date': cur.get('ratio_asof')},
                {'what': 'VIX1D', 'v': cur.get('vix1d'), 'u': '', 'date': cur.get('asof')}]
    elif which == 'hoodm':
        nums = [{'what': '신용잔액', 'v': cur.get('level'), 'u': '십억 달러', 'date': cur.get('asof')},
                {'what': '3개월 변화', 'v': cur.get('chg3'), 'u': '%', 'date': cur.get('asof')}]
    elif which == 'ergis':
        nums = [{'what': '연결계약 체결 용량', 'v': cur.get('level'), 'u': 'MW', 'date': cur.get('asof')},
                {'what': '3개월 변화', 'v': cur.get('chg3'), 'u': '%', 'date': cur.get('asof')}]
    else:
        nums = [{'what': '전년비', 'v': cur.get('yoy'), 'u': '%', 'date': cur.get('asof')},
                {'what': '전년비 3개월 변화', 'v': cur.get('chg3'), 'u': '%p', 'date': cur.get('asof')}]
    src_key = 'series:' + sid.split(':')[0]
    return {'event_id': f'calc:{thr}:{which}:{day}:{kind}', 'type': 'event', 'cls': '산업' if axis == 'semi' else '매크로',
            'claim': f'{nm}의 {line}(그림자 지표, 단독 매매 신호 아님)',
            'title': nm + '(풀 계열)', 'grade': 'A', 'src_key': src_key,
            'src': [{'name': f'{nm}(풀 계열 {sid})', 'grade': 'A', 'src_key': src_key}],
            'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': [axis], 'thr': [thr],
            'syms': tg, 'inds': ['semicap'] if axis == 'semi' else ['market'], 'nums': nums,
            'hits': [{'to': f'{axis}.{which}', 'dir': d}],
            'valid_until': ((sf._d(day + '-01') + dt.timedelta(days=100)) if mon else (sf._d(day) + dt.timedelta(days=60))).isoformat(),
            'by': 'code:scout_fast2'}


def alerts(dry=False):
    """상태가 없으면 지금 값을 기준으로만 적고 카드는 안 만든다(scout_fast.alerts와 같은 규칙)."""
    st = _load_state()
    made, nxt = [], {}
    today = dt.datetime.now(KST).date()
    for which, spec in SPEC.items():
        if len(sf.rows(spec[0])) < 2:
            continue
        last = st.get(which) or {}
        cur = sf._with_sign(metrics(which), (last.get('m') or {}).get('sign'), spec[3])
        if last.get('asof') == cur['asof']:
            continue
        nxt[which] = {'asof': cur['asof'], 'm': cur}
        if not last.get('m') or sf._stale(cur['asof'], spec[2]):
            continue
        for kind, d, line in triggers(which, last['m'], cur):
            k = f'{which}:{kind}'
            lt = (st.get('last_card') or {}).get(k)
            if lt and (today - sf._d(lt)).days < GAP_DAYS:
                continue
            c = make_card(which, cur['asof'], kind, d, line, cur)
            if c['valid_until'] < today.isoformat():
                continue
            made.append((k, c))
    if dry:
        return [c for _, c in made]
    if made:
        import digest
        digest.put_cards([c for _, c in made])
        for k, _ in made:
            st.setdefault('last_card', {})[k] = today.isoformat()
    st.update(nxt)
    _save_state(st)
    return [c for _, c in made]


def run():
    """feed-industry가 scout_fast.run() 다음에 부름. 실패해도 feed를 멈추지 않는다 — 오류 문장 목록만(키·주소 값은 안 남김)."""
    errs = []
    for nm, fn in (('twoeo', fetch_eo), ('seaj', fetch_seaj), ('vix1d', fetch_vix1d),
                   ('csun', lambda: fetch_twrev('csun')), ('chpt', lambda: fetch_twrev('chpt')), ('hoodm', fetch_hoodm), ('ergis', fetch_ergis)):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            errs.append(f'scout2 {nm}: {type(e).__name__} {str(e)[:60]}'[:120])
    try:
        alerts()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout2 alerts: {e}'[:120])
    return errs


def selftest():
    import tempfile
    os.environ['SEOKS_DATA_DIR'] = tempfile.mkdtemp()
    assert parse_eo('﻿統計項目,貨品別,資料期(民國年),統計值(金額),計量單位\n外銷訂單金額_美元,電子產品,11510,53913,百萬美元\n'.encode('utf-8')) == {'2026-10-01': 53913.0}
    h = parse_hood('<p>MENLO PARK, Calif., Dec. 10, 2026 -- x</p><td>Margin Book</td><td>$19.5</td><td>$22.9</td><td>(15 %)</td><td>$16.8</td>')
    assert h == {'cur': 19.5, 'prev': 22.9, 'yago': 16.8, 'pub': dt.date(2026, 12, 10)}, h
    assert _pubday('Sept. 09, 2024') == dt.date(2024, 9, 9)
    rs = [{'date': f'{y}-{m:02d}-01', 'value': 100.0 * (1.1 ** (y - 2024)) * (1 + m / 100)} for y in (2024, 2025, 2026) for m in range(1, 13)]
    m = yoy3_metrics(rs)
    assert m['asof'] == '2026-12' and abs(m['yoy'] - 10.0) < 0.5, m
    assert _known('2026-11-01', 1, 26).startswith('2026-12-26')
    v = vix1d_metrics([{'date': f'2026-12-{d:02d}', 'value': 20.0} for d in range(1, 8)], [{'date': f'2026-12-{d:02d}', 'value': 10.0} for d in range(1, 8)])
    assert abs(v['ratio5'] - round(math.log(2), 3)) < 1e-9, v
    c = sf._with_sign({'chg3_raw': 2.0}, -1, 'chg3_raw')
    t = triggers('seaj', {'sign': -1}, c)
    assert t and t[0][1] == '-', t
    t = triggers('twoeo', {'sign': -1}, c)
    assert t and t[0][1] == '+', t
    g = [['INR', 'Fuel', 'Capacity (MW)', 'IA Signed']] + [['25INR%04d' % i, 'GAS', '100', '45000' if i < 4 else None] for i in range(12)] + [['25INR0099', 'SOL', '500', '45000']]
    assert ergis_sum(g) == 400
    doc = lambda n, p, i: {'Document': {'FriendlyName': n, 'PublishDate': p, 'DocID': i}}  # noqa: E731
    d = ergis_docs(json.dumps({'ListDocsByRptTypeRes': {'DocumentList': [doc('GIS_Report_June_2023_Corrected', '2023-07-07', '2'), doc('GIS_Report_June_2023', '2023-07-03', '1'), doc('GIS_Report_Jun2026', '2026-07-01', '3'), doc('Co-located_Battery_Identification_Report_June_2026', '2026-07-07', '4')]}}))
    assert d == {'2023-06': ('2023-07-03', '1'), '2026-06': ('2026-07-01', '3')}, d
    print('selftest ok')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'show'
    if cmd == 'selftest':
        selftest()
    elif cmd == 'run':
        print(json.dumps(run(), ensure_ascii=False))
    else:
        print(json.dumps({w: indicator(w) for w in SPEC}, ensure_ascii=False, indent=1))
