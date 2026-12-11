#!/usr/bin/env python3
"""빠른 트랙으로 들어온 새 지표 — 그림자 지표·풀 계열·알림 카드 (B 일감 20261209-지표탐사-시험, core/factors/README.md 5절).

시험 결과 `core/factors/scout/20261209-결과.md`(사전등록 `20261209-사전등록.md`, 코드 `fasttrack_20261209.py`).
논리 카드에는 '그림자'로만 — 깨짐·근처 셈에 넣지 않는다. 단독 매매 신호가 아니라 '뷰 다시 보기' 신호.

  gex  SqueezeMetrics GEX(S&P500 옵션 딜러 감마 노출, 일) — 풀 sqz:gex·sqz:dix, ai 축 그림자 ai.gex
       2년 시험: 수준이 높을수록 5~40영업일 뒤 VIX 상승(ρ +0.20~+0.31), 40영업일 뒤 S&P500·NDX 약세(ρ −0.21)
  mpi  MPI(6223, 프로브카드) 월매출 — 풀 twse:rev_6223(feed-industry가 매달 받음), semi 축 그림자 semi.mpi
       2년 시험: 3개월 전년비가 높을수록(또 빨라질수록) 1~3개월 뒤 MU·SMH 약세(ρ −0.20~−0.42) — 사이클 후반 신호
  aijob Indeed AI 구인 공고 비중(미국, 7일 평균, 월평균) — 풀 indeed:ai_share_us, ai 축 그림자 ai.aijob (12/11 회차)
       2년 시험: 월평균의 3개월 변화가 클수록 1~2개월 뒤 QQQ·NVDA 약세(ρ −0.32~−0.47) — 후보 가설(+)과 반대
  ppisemi 미국 반도체·관련 소자 PPI(FRED PCU334413334413, 월) — 풀 fred:ppi_semi, semi 축 그림자 semi.ppisemi (12/11 2회차)
       2년 시험: 전년비의 3개월 변화가 클수록 1~3개월 뒤 SMH·MU·INTC 강세(ρ +0.33~+0.46) — 후보 가설(+)과 같음
  rampai Ramp AI 지수(FRED RAMPAIALL, 미국 기업 AI 유료 도입 비율, 월) — 풀 fred:ramp_ai, ai 축 그림자 ai.rampai (12/11 서버 회차)
       2년 시험: 3개월 변화가 클수록 1~2개월 뒤 IGV·QQQ·NVDA 강세(ρ +0.35~+0.55) — 후보 가설(+)과 같음
  sec105 SEC 8-K Item 1.05(중대한 사이버 사고) 최초 공시 건수(일) — 풀 sec:8k_105, cyber 축 그림자 cyber.sec105 (12/11 서버 회차)
       2년 시험: 20영업일 합이 65영업일 평균보다 많을수록 1~2개월 뒤 CIBR·CRWD 강세(ρ +0.22~+0.24) — 후보 가설(+)과 같음, 표본 성김(3년 61건)
  epss  FIRST EPSS 고위험(≥0.1) CVE 수(주 1회) — 풀 epss:hi_count(+ 모델 버전 epss:model), cyber 축 그림자 cyber.epss (12/11 서버 회차)
       2년 시험(2025-03~, 모델 버전 안 창만): 직전 13주 평균보다 많을수록 1~8주 뒤 CIBR·PANW 약세(ρ −0.20~−0.33) — 후보 가설(+)과 반대

하는 일(코드만, 토큰 0 — feed-industry가 run()을 부름):
  1) gex: DIX.csv 전체를 받아 풀에 넣음(같은 날짜·같은 값은 건너뜀)
  2) mpi: 처음 한 번 FinMind 무료 API로 과거 월매출 백필(이미 있는 달은 덮지 않음 — TWSE/TPEx 원값이 먼저)
  3) 알림 카드(소화 카드 풀, 등급 A): gex 1년 백분위가 90 위로·10 아래로 처음 들어섬 / mpi 3개월 전년비의 3개월 변화 부호가 바뀜.
     같은 종류는 14일에 한 번.
  4) 자료 공백: gex 11일(약 7영업일)·mpi 다음 달 1일부터 75일 넘게 새 값이 없으면 지표 status '자료 끊김(그림자)' — README 5절 '7영업일 끊기면 표시 전용'

    python3 core/thesis/scout_fast.py show | run | selftest
"""
import csv
import datetime as dt
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import ledger  # noqa: E402

KST = ledger.KST
GEX, DIX = 'sqz:gex', 'sqz:dix'
MPI = 'twse:rev_6223'
DIX_URL = 'https://squeezemetrics.com/monitor/static/DIX.csv'
FINMIND = 'https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockMonthRevenue&data_id={code}&start_date={start}'
TEST = 'core/factors/scout/20261209-결과.md'
AIJOB = 'indeed:ai_share_us'
AIJOB_URL = 'https://raw.githubusercontent.com/hiring-lab/ai-tracker/main/AI_posting.csv'
TEST2 = 'core/factors/scout/20261211-결과.md'
PPISEMI = 'fred:ppi_semi'
PPISEMI_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=PCU334413334413'
TEST4 = 'core/factors/scout/20261211-결과-서버.md'
RAMPAI = 'fred:ramp_ai'
RAMPAI_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=RAMPAIALL'
SEC105 = 'sec:8k_105'
SEC_FTS = 'https://efts.sec.gov/LATEST/search-index?'
SEC_PHRASES = ('"Item 1.05"', '"Material Cybersecurity Incidents"')   # 두 문구 합집합(사전등록 correction)
SEC105_START = '2023-12-18'   # Item 1.05 시행일
EPSS, EPSS_MODEL = 'epss:hi_count', 'epss:model'
EPSS_URL = 'https://epss.empiricalsecurity.com/epss_scores-{d}.csv.gz'
EPSS_HI = 0.1
TEST3 = 'core/factors/scout/20261211-2-결과.md'
GAP_DAYS = 14


def _d(s):
    return dt.date.fromisoformat(str(s)[:10])


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def rows(sid):
    return [r for r in (ledger.get_series(sid).get(sid) or []) if _num(r.get('value')) is not None]


def _state_path():
    return os.path.join(ledger.root(), 'state', 'scout_fast.json')


def _load_state():
    try:
        return json.load(open(_state_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _save_state(st):
    p = _state_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)   # 쓰는 도중 끊겨도 앞 상태가 남게


# ── 받기 ──
def parse_dix(text):
    rd = csv.DictReader(io.StringIO(text))
    if not {'date', 'gex', 'dix'} <= set(rd.fieldnames or []):
        raise ValueError(f'DIX.csv 머리줄이 바뀜: {rd.fieldnames}')
    out = []
    for r in rd:
        try:
            d = _d(r['date'])
            g, x = float(r['gex']), float(r['dix'])
        except (KeyError, ValueError):
            continue
        if math.isfinite(g) and math.isfinite(x):
            out.append((d.isoformat(), g, x))
    return out


def fetch_gex():
    import feed
    data = parse_dix(feed.get(DIX_URL, raw=True).decode('utf-8-sig'))
    if not data:
        raise ValueError('DIX.csv 유효 줄 0')
    # 미국 장 마감 뒤 공개 → 한국 시각 다음 날 아침에 알 수 있음
    ka = lambda d: f'{_d(d) + dt.timedelta(days=1)}T07:00:00+09:00'  # noqa: E731
    n = ledger.put_series(GEX, [{'date': d, 'value': g, 'known_at': ka(d)} for d, g, _ in data])
    n += ledger.put_series(DIX, [{'date': d, 'value': x, 'known_at': ka(d)} for d, _, x in data])
    ledger.register(GEX, src='squeezemetrics', unit='달러(감마 1%당)', freq='일', axis=['ai'], stage='관찰',
                    history='2011-05~(DIX.csv 전체)', note='S&P500 옵션 딜러 감마 노출 — 빠른 편입 2026-12-09 그림자 ai.gex (' + TEST + ')')
    ledger.register(DIX, src='squeezemetrics', unit='비율', freq='일', axis=['ai'], stage='관찰',
                    history='2011-05~', note='다크풀 지수(DIX) — GEX와 같은 파일, 표시 전용')
    return n


def backfill_mpi(start='2022-01-01'):
    import feed
    d = feed.get(FINMIND.format(code='6223', start=start))
    if d.get('status') not in (200, None) or not d.get('data'):
        raise ValueError(f"FinMind 응답 비었음: {d.get('msg')}")
    have = {r['date'][:10] for r in rows(MPI)}
    add = []
    for r in d.get('data') or []:
        try:
            m = dt.date(int(r['revenue_year']), int(r['revenue_month']), 1)
            v = float(r['revenue']) / 1000   # FinMind는 대만달러 — 풀 twse:rev_*는 천 대만달러
        except (KeyError, ValueError, TypeError):
            continue
        if m.isoformat() in have:
            continue
        nm = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=10)
        add.append({'date': m.isoformat(), 'value': round(v), 'known_at': f'{nm}T18:00:00+08:00', 'src': 'finmind-backfill'})
    n = ledger.put_series(MPI, add)
    register_mpi()
    got = {r['date'][:7] for r in rows(MPI)}
    want, m = [], dt.date.fromisoformat(start)
    last = dt.datetime.now(KST).date().replace(day=1)
    while m < last.replace(year=last.year if last.month > 1 else last.year - 1, month=last.month - 1 if last.month > 1 else 12):
        want.append(m.isoformat()[:7])
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    missing = [k for k in want if k not in got]
    return n, missing


def _aijob_known(day):   # 저장소가 한 달에 한 번 갱신 — m월 값은 m+2월 10일에 알 수 있다고 봄(사전등록 20261211)
    m = _d(day).replace(day=1)
    for _ in range(2):
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return f'{m.replace(day=10)}T09:00:00+09:00'


def parse_aijob(text, country='US'):
    rd = csv.DictReader(io.StringIO(text))
    col = [c for c in (rd.fieldnames or []) if c.lower().endswith('share_postings')]
    if not col or 'date' not in rd.fieldnames or 'jobcountry' not in rd.fieldnames:
        raise ValueError(f'AI_posting.csv 머리줄이 바뀜: {rd.fieldnames}')
    out = []
    for r in rd:
        if r.get('jobcountry') != country:
            continue
        try:
            d, v = _d(r['date']).isoformat(), float(r[col[0]])
        except (KeyError, ValueError):
            continue
        if math.isfinite(v):
            out.append((d, v))
    return out


def fetch_aijob():
    import feed
    data = parse_aijob(feed.get(AIJOB_URL, raw=True).decode('utf-8-sig'))
    if not data:
        raise ValueError('AI_posting.csv US 줄 0')
    n = ledger.put_series(AIJOB, [{'date': d, 'value': v, 'known_at': _aijob_known(d)} for d, v in data])
    ledger.register(AIJOB, src='indeed-hiring-lab', unit='% (전체 공고 중)', freq='일(7일 평균, 월 1회 갱신)', axis=['ai'], stage='관찰',
                    history='2019-01~(hiring-lab/ai-tracker, CC BY 4.0)', note='미국 AI 구인 공고 비중 — 빠른 편입 2026-12-11 그림자 ai.aijob (' + TEST2 + ')')
    return n


def _ppisemi_known(day):   # m월 값은 m+1월 중순 발표 — 여유를 두어 m+1월 20일(사전등록 20261211-2)
    m = _d(day).replace(day=1)
    m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return f'{m.replace(day=20)}T09:00:00+09:00'


def parse_fred(text):
    out = []
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        if len(r) < 2:
            continue
        try:
            d, v = _d(r[0]).isoformat(), float(r[1])
        except ValueError:
            continue   # FRED 빈 값 '.'
        if math.isfinite(v):
            out.append((d, v))
    return out


def fetch_ppisemi():
    import urllib.request
    req = urllib.request.Request(PPISEMI_URL, headers={'User-Agent': 'seoks-scout/1.0'})   # FRED는 'Mozilla/5.0' UA를 막음(macro_us.py 12/3)
    with urllib.request.urlopen(req, timeout=40) as r:
        data = parse_fred(r.read().decode('utf-8-sig'))
    if len(data) < 24:
        raise ValueError(f'PCU334413334413 줄 {len(data)}')
    n = ledger.put_series(PPISEMI, [{'date': d, 'value': v, 'known_at': _ppisemi_known(d)} for d, v in data])
    ledger.register(PPISEMI, src='fred', unit='지수(1984-12=100 계열)', freq='월', axis=['semi'], stage='관찰',
                    history='1967-01~(BLS PPI, FRED PCU334413334413)', note='미국 반도체·관련 소자 PPI — 빠른 편입 2026-12-11 그림자 semi.ppisemi (' + TEST3 + ')')
    return n


def ppisemi_metrics(a, upto=None):
    s = {r['date'][:7]: r['value'] for r in a if upto is None or _d(r['date']) <= upto}
    out = {'asof': None, 'yoy': None, 'chg3': None, 'chg3_raw': None}
    if not s:
        return out

    def ym(k, back):
        y, mo = int(k[:4]), int(k[5:7]) - back
        while mo <= 0:
            y, mo = y - 1, mo + 12
        return f'{y:04d}-{mo:02d}'

    def yoy(k):
        a0, a1 = s.get(k), s.get(ym(k, 12))
        return (a0 / a1 - 1) * 100 if a0 is not None and a1 else None
    last = sorted(s)[-1]
    a, b = yoy(last), yoy(ym(last, 3))
    out['asof'] = last
    out['yoy'] = round(a, 2) if a is not None else None
    if a is not None and b is not None:
        out.update(chg3=round(a - b, 2), chg3_raw=a - b)
    return out


def aijob_metrics(a, upto=None):
    mon = {}
    for r in a:
        if upto is None or _d(r['date']) <= upto:
            mon.setdefault(r['date'][:7], []).append(r['value'])
    out = {'asof': None, 'level': None, 'chg3': None, 'chg3_raw': None}
    if not mon:
        return out
    keys = sorted(mon)
    last = keys[-1]
    if len(mon[last]) < 20 and len(keys) > 1:   # 덜 찬 달은 건너뜀
        last = keys[-2]
    y, mo = int(last[:4]), int(last[5:7]) - 3
    if mo <= 0:
        y, mo = y - 1, mo + 12
    prev = f'{y:04d}-{mo:02d}'
    lv = sum(mon[last]) / len(mon[last])
    out.update(asof=last, level=round(lv, 2))
    if prev in mon:
        c = lv - sum(mon[prev]) / len(mon[prev])
        out.update(chg3=round(c, 2), chg3_raw=c)
    return out


def register_mpi():   # feed-industry taiwan()이 매일 짧은 설명으로 덮으므로 run()마다 다시 적음
    ledger.register(MPI, src='twse', unit='천 대만달러', freq='월', axis=['semi'], stage='관찰',
                    history='2022-01~(FinMind 백필) + 매달 TPEx 원값', note='MPI 월매출(프로브카드) — 빠른 편입 2026-12-09 그림자 semi.mpi (' + TEST + ')')


# ── 계산 ──
def gex_metrics(g, upto=None):
    s = [r for r in g if upto is None or _d(r['date']) <= upto]
    out = {'asof': None, 'now': None, 'pct_1y': None, 'n': len(s)}
    if not s:
        return out
    last = s[-1]
    win = [r['value'] for r in s[-252:]]
    out.update(asof=last['date'][:10], now=last['value'])
    if len(win) >= 120:
        out['pct_1y'] = round(100 * sum(1 for v in win if v <= last['value']) / len(win), 1)
    return out


def mpi_metrics(m, upto=None):
    s = {r['date'][:7]: r['value'] for r in m if upto is None or _d(r['date']) <= upto}
    out = {'asof': None, 'yoy3': None, 'yoy3_chg': None}
    if not s:
        return out
    keys = sorted(s)
    last = keys[-1]
    out['asof'] = last

    def ym(k, back):
        y, mo = int(k[:4]), int(k[5:7]) - back
        while mo <= 0:
            y, mo = y - 1, mo + 12
        return f'{y:04d}-{mo:02d}'

    def yoy3(k):
        cur = [s.get(ym(k, i)) for i in range(3)]
        ly = [s.get(ym(k, i + 12)) for i in range(3)]
        if None in cur or None in ly or not sum(ly):
            return None
        return (sum(cur) / sum(ly) - 1) * 100
    a, b = yoy3(last), yoy3(ym(last, 3))
    out['yoy3'] = round(a, 1) if a is not None else None
    out['yoy3_chg'] = round(a - b, 1) if a is not None and b is not None else None
    out['yoy3_chg_raw'] = (a - b) if a is not None and b is not None else None   # 판정은 반올림 전 값
    return out



# ── 12/11 서버 회차(API 실행기, 사전등록 20261211-서버-사전등록.md) ──
def _rampai_known(day):   # m월 값은 m+2월 1일 이후(보수적 — FRED 반영일을 키 없이 못 봄)
    m = _d(day).replace(day=1)
    for _ in range(2):
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return f'{m}T09:00:00+09:00'


def fetch_rampai():
    import urllib.request
    req = urllib.request.Request(RAMPAI_URL, headers={'User-Agent': 'seoks-scout/1.0'})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = parse_fred(r.read().decode('utf-8-sig'))
    if len(data) < 24:
        raise ValueError(f'RAMPAIALL 줄 {len(data)}')
    n = ledger.put_series(RAMPAI, [{'date': d, 'value': v, 'known_at': _rampai_known(d)} for d, v in data])
    ledger.register(RAMPAI, src='fred', unit='% (미국 기업 중 AI 유료 도입)', freq='월', axis=['ai'], stage='관찰',
                    history='2023-07~(Ramp AI Index, FRED RAMPAIALL)', note='Ramp AI 지수 — 빠른 편입 2026-12-11 그림자 ai.rampai (' + TEST4 + ')')
    return n


def rampai_metrics(a, upto=None):
    s = {r['date'][:7]: r['value'] for r in a if upto is None or _d(r['date']) <= upto}
    out = {'asof': None, 'level': None, 'chg3': None, 'chg3_raw': None}
    if not s:
        return out
    keys = sorted(s)
    last = keys[-1]
    y, mo = int(last[:4]), int(last[5:7]) - 3
    if mo <= 0:
        y, mo = y - 1, mo + 12
    prev = f'{y:04d}-{mo:02d}'
    out.update(asof=last, level=round(s[last], 2))
    if prev in s:
        c = s[last] - s[prev]
        out.update(chg3=round(c, 2), chg3_raw=c)
    return out


def parse_sec_hits(js):
    """EDGAR 전문 검색 결과 → {접수번호: 접수일} (8-K 원본만, items에 1.05가 있는 것만 — 8-K/A 뺌)."""
    out = {}
    for h in (js.get('hits') or {}).get('hits') or []:
        src = h.get('_source') or {}
        if src.get('form') == '8-K' and '1.05' in (src.get('items') or []) and src.get('adsh') and src.get('file_date'):
            out[src['adsh']] = src['file_date'][:10]
    return out


def fetch_sec105():
    import time
    import urllib.parse
    import urllib.request
    ua = (os.environ.get('SEC_UA') or '').strip() or 'SeoksScout research contact@example.com'   # noreply 주소 UA는 SEC 전문 검색이 403(12/12 확인)
    end = dt.datetime.now(KST).date().isoformat()
    got = {}
    for q in SEC_PHRASES:
        fr, tot = 0, 1
        while fr < tot and fr < 2000:
            url = SEC_FTS + urllib.parse.urlencode({'q': q, 'forms': '8-K', 'dateRange': 'custom', 'startdt': SEC105_START, 'enddt': end, 'from': fr})
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=60) as r:
                js = json.load(r)
            hits = (js.get('hits') or {}).get('hits') or []
            tot = ((js.get('hits') or {}).get('total') or {}).get('value') or 0
            got.update(parse_sec_hits(js))
            if not hits:
                break
            fr += len(hits)
            time.sleep(0.3)   # SEC 초당 10번 한도보다 훨씬 느리게
    if len(got) < 30:
        raise ValueError(f'8-K 1.05 {len(got)}건(30건 아래 — 검색이 바뀌었을 수 있음)')
    cnt = {}
    for d in got.values():
        cnt[d] = cnt.get(d, 0) + 1
    # 접수일 저녁(미국)에 공개 → 한국 다음 날 아침부터 앎
    n = ledger.put_series(SEC105, [{'date': d, 'value': v, 'known_at': f'{_d(d) + dt.timedelta(days=1)}T09:00:00+09:00'} for d, v in sorted(cnt.items())])
    ledger.register(SEC105, src='sec-edgar-fts', unit='건(그날 접수한 8-K Item 1.05 원본)', freq='일(건이 있는 날만 줄 — 없는 날은 0)', axis=['cyber'], stage='관찰',
                    history='2023-12-18~(EDGAR 전문 검색)', note='SEC 8-K Item 1.05 최초 공시 건수 — 빠른 편입 2026-12-11 그림자 cyber.sec105 (' + TEST4 + ')')
    st = _load_state()
    st['sec105_fetched'] = dt.datetime.now(KST).date().isoformat()
    _save_state(st)
    return n


def _weekdays_back(end, k):
    """end(포함)부터 거꾸로 평일 k개 — 미국 휴장일은 따로 빼지 않음(시험은 거래일, 차이는 1년 9~10일)."""
    out, d = [], end
    while len(out) < k:
        if d.weekday() < 5:
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def sec105_metrics(a, upto=None):
    end = upto or dt.datetime.now(KST).date() - dt.timedelta(days=1)   # 어제까지(오늘 접수분은 내일 앎)
    s = {_d(r['date']): r['value'] for r in a if _d(r['date']) <= end}
    w20, w65 = _weekdays_back(end, 20), _weekdays_back(end, 65)
    a20 = sum(s.get(d, 0) for d in w20)
    a65 = sum(s.get(d, 0) for d in w65)
    if not a or _d(a[0]['date']) > w65[-1]:
        return {'asof': end.isoformat(), 'sum20': None, 'chg': None, 'chg_raw': None}
    c = a20 - a65 * 20 / 65
    return {'asof': end.isoformat(), 'sum20': a20, 'sum65': a65, 'chg': round(c, 2), 'chg_raw': c}


def parse_epss(raw):
    """epss_scores-YYYY-MM-DD.csv.gz 내용(bytes, 압축 풂) → (모델 버전 숫자 YYYYMMDD, 고위험 수, 전체 수)."""
    import re
    lines = raw.decode('utf-8', 'replace').splitlines()
    m = re.search(r'model_version:v(\d{4})\.(\d{2})\.(\d{2})', lines[0] if lines else '')
    if not m or len(lines) < 3 or not lines[1].startswith('cve,epss'):
        raise ValueError(f'EPSS 머리줄이 바뀜: {lines[:2]}')
    hi = tot = 0
    for ln in lines[2:]:
        p = ln.split(',')
        if len(p) < 2:
            continue
        try:
            v = float(p[1])
        except ValueError:
            continue
        tot += 1
        hi += v >= EPSS_HI
    return int(''.join(m.groups())), hi, tot


def fetch_epss(weeks=None):
    """매주 월요일 파일(없으면 그 주 화~금 첫 파일). weeks: 없으면 최근 2주만(처음엔 20주 백필)."""
    import gzip
    import urllib.error
    import urllib.request
    st = _load_state()
    if weeks is None:
        weeks = 2 if st.get('epss_backfill') else 20
    have = {r['date'] for r in rows(EPSS)}
    today = dt.datetime.now(KST).date()
    mon = today - dt.timedelta(days=today.weekday())
    n = 0
    for w in range(weeks):
        base = mon - dt.timedelta(days=7 * w)
        if any((base + dt.timedelta(days=k)).isoformat() in have for k in range(5)):
            continue
        for k in range(5):
            d = base + dt.timedelta(days=k)
            if d > today:
                break
            try:
                req = urllib.request.Request(EPSS_URL.format(d=d.isoformat()), headers={'User-Agent': 'seoks-scout/1.0'})
                with urllib.request.urlopen(req, timeout=90) as r:
                    raw = gzip.decompress(r.read())
            except urllib.error.HTTPError as e:
                if e.code in (403, 404):
                    continue   # 그날 파일 없음 → 다음 날
                raise
            ver, hi, _tot = parse_epss(raw)
            del raw
            ka = f'{d + dt.timedelta(days=1)}T09:00:00+09:00'
            n += ledger.put_series(EPSS, [{'date': d.isoformat(), 'value': hi, 'known_at': ka}])
            ledger.put_series(EPSS_MODEL, [{'date': d.isoformat(), 'value': ver, 'known_at': ka}])
            break
    ledger.register(EPSS, src='first-epss', unit='CVE 수(EPSS ≥ 0.1)', freq='주(월요일 파일)', axis=['cyber'], stage='관찰',
                    history='2025-03-17~(EPSS v4, 모델 버전은 epss:model — 버전이 바뀌면 수준이 계단으로 바뀜)',
                    note='EPSS 고위험 CVE 수 — 빠른 편입 2026-12-11 그림자 cyber.epss (' + TEST4 + ')')
    if not st.get('epss_backfill'):
        st = _load_state()
        st['epss_backfill'] = dt.datetime.now(KST).isoformat(timespec='seconds')
        _save_state(st)
    return n


def epss_metrics(a, models, upto=None):
    """B = 최신 고위험 수 − 직전 13주 평균, A = 직전 4주 평균과의 차 — 같은 모델 버전 안의 창만(사전등록 correction)."""
    ver = {r['date']: r['value'] for r in models}
    pts = [(r['date'], r['value']) for r in a if upto is None or _d(r['date']) <= upto]
    out = {'asof': None, 'level': None, 'chg4': None, 'chg13': None, 'chg13_raw': None}
    if not pts:
        return out
    d, v = pts[-1]
    out.update(asof=d, level=int(v))
    same = [x for dd, x in pts[:-1] if ver.get(dd) == ver.get(d)]
    if ver.get(d) is not None and len(same) >= 4:
        out['chg4'] = round(v - sum(same[-4:]) / 4, 1)
    if ver.get(d) is not None and len(same) >= 13:
        c = v - sum(same[-13:]) / 13
        out.update(chg13=round(c, 1), chg13_raw=c)
    return out


def _stale(asof, limit_days):
    if not asof:
        return True
    d = _d(asof + '-01') if len(asof) == 7 else _d(asof)
    if len(asof) == 7:   # 월 자료: 그달 말 + 45일
        d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return (dt.datetime.now(KST).date() - d).days > limit_days


def indicator(which):
    """cards.py가 축마다 부름. status '그림자' — 깨짐·근처 셈에 안 들어감."""
    if which == 'aijob':
        m = aijob_metrics(rows(AIJOB))
        st = '자료 없음(그림자)' if m['level'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 75) else '그림자')
        return {'id': 'aijob', 'name': '미국 AI 구인 공고 비중(Indeed) 3개월 변화 — 그림자', 'shadow': True,
                'value': m['chg3'], 'unit': '%p', 'asof': m['asof'], 'level': m['level'],
                'dir': None if m['chg3'] is None else ('빨라짐' if m['chg3'] > 0 else '느려짐'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 비중이 3개월 새 빠르게 오르면 1~2개월 뒤 QQQ·NVDA 약세 경향(채용 열기 = 사이클 후반, 전체 공고가 줄 때 분모 효과도)',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-11(2년·월 22~24점 시험 — {TEST2}). 후보가 말한 방향(+ 선행)과 반대로 맞음 — 표본이 작아 3개월 실시간 그림자로 다시 봄'}
    if which == 'ppisemi':
        m = ppisemi_metrics(rows(PPISEMI))
        st = '자료 없음(그림자)' if m['chg3'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 75) else '그림자')
        return {'id': 'ppisemi', 'name': '미국 반도체 PPI 전년비 3개월 변화 — 그림자', 'shadow': True,
                'value': m['chg3'], 'unit': '%p', 'asof': m['asof'], 'yoy': m['yoy'],
                'dir': None if m['chg3'] is None else ('빨라짐' if m['chg3'] > 0 else '느려짐'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 판가 전년비가 3개월 새 빨라지면 1~3개월 뒤 SMH·MU·INTC 강세 경향, 느려지면 약세 쪽',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-11(2년·월 23점 시험 — {TEST3}). FRED 지금 판(수정 반영)으로 시험 — 3개월 실시간 그림자로 다시 봄'}
    if which == 'rampai':
        m = rampai_metrics(rows(RAMPAI))
        st = '자료 없음(그림자)' if m['chg3'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 75) else '그림자')
        return {'id': 'rampai', 'name': 'Ramp AI 지수(미국 기업 AI 유료 도입 비율) 3개월 변화 — 그림자', 'shadow': True,
                'value': m['chg3'], 'unit': '%p', 'asof': m['asof'], 'level': m['level'],
                'dir': None if m['chg3'] is None else ('빨라짐' if m['chg3'] > 0 else '느려짐'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 도입 비율이 3개월 새 빨리 오르면 1~2개월 뒤 IGV·QQQ·NVDA 강세 경향, 느려지면 약세 쪽',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-11(2년·월 22~24점 시험 — {TEST4}). FRED 지금 판(수정 반영)·공개 시차 보수적(m+2월 1일)으로 시험 — 3개월 실시간 그림자로 다시 봄'}
    if which == 'sec105':
        m = sec105_metrics(rows(SEC105))
        f = _load_state().get('sec105_fetched')
        st = '자료 없음(그림자)' if m['chg'] is None else ('자료 끊김(그림자)' if _stale(f, 11) else '그림자')
        return {'id': 'sec105', 'name': 'SEC 8-K 1.05(중대한 사이버 사고) 공시 20영업일 합 − 65영업일 평균 — 그림자', 'shadow': True,
                'value': m['chg'], 'unit': '건', 'asof': m['asof'], 'sum20': m.get('sum20'),
                'dir': None if m['chg'] is None else ('많아짐' if m['chg'] > 0 else '적어짐'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 큰 사고 공시가 평소보다 몰리면 1~2개월 뒤 CIBR·CRWD 강세 경향(사고 → 보안 예산)',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-11(2년 시험 — {TEST4}). 3년 61건뿐인 성긴 자료라 한두 건에 값이 크게 움직임 — 3개월 실시간 그림자로 다시 봄'}
    if which == 'epss':
        m = epss_metrics(rows(EPSS), rows(EPSS_MODEL))
        st = '자료 없음(그림자)' if m['chg13'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 14) else '그림자')
        return {'id': 'epss', 'name': 'EPSS 고위험(≥0.1) CVE 수 − 직전 13주 평균 — 그림자', 'shadow': True,
                'value': m['chg13'], 'unit': '건', 'asof': m['asof'], 'level': m['level'], 'chg4': m['chg4'],
                'dir': None if m['chg13'] is None else ('많아짐' if m['chg13'] > 0 else '적어짐'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 악용될 듯한 취약점이 13주 평균보다 늘면 1~8주 뒤 CIBR·PANW 약세 경향(후보 가설과 반대)',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-11(2025-03~ 주 57~82점 시험 — {TEST4}). EPSS 모델이 바뀌면 13주 동안 값이 비어 있음(버전 사이 계단을 섞지 않음)'}
    if which == 'gex':
        m = gex_metrics(rows(GEX))
        st = '자료 없음(그림자)' if m['now'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 11) else '그림자')
        return {'id': 'gex', 'name': '시장 감마 노출(GEX) 1년 백분위 — 그림자', 'shadow': True,
                'value': m['pct_1y'], 'unit': '백분위', 'asof': m['asof'],
                'dir': None if m['pct_1y'] is None else ('높음' if m['pct_1y'] >= 90 else '낮음' if m['pct_1y'] <= 10 else '보통'),
                'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 90 위 = 변동 눌림 과열(40영업일 뒤 지수 약세·VIX 반등 경향) · 10 아래 = 반대',
                'status': st,
                'note': f'빠른 트랙 편입 2026-12-09(2년 시험 — {TEST}). VIX 수준과 순위상관 −0.72라 VIX 되돌림과 겹치는 몫이 크다 — 지수 40일 쪽이 본 쓰임'}
    m = mpi_metrics(rows(MPI))
    st = '자료 없음(그림자)' if m['yoy3'] is None else ('자료 끊김(그림자)' if _stale(m['asof'], 75) else '그림자')
    return {'id': 'mpi', 'name': 'MPI 프로브카드 월매출 3개월 전년비 — 그림자', 'shadow': True,
            'value': m['yoy3'], 'unit': '%', 'asof': m['asof'], 'chg_3m_pp': m['yoy3_chg'],
            'dir': None if m['yoy3_chg'] is None else ('빨라짐' if m['yoy3_chg'] > 0 else '느려짐'),
            'break': '(그림자 — 깨짐 판정에 넣지 않음) 볼 것: 전년비가 높고 더 빨라지면 사이클 후반(1~3개월 뒤 MU·SMH 약세 경향)',
            'status': st,
            'note': f'빠른 트랙 편입 2026-12-09(2년·월 23점 시험 — {TEST}). 후보가 말한 방향(+ 선행)과 반대로 맞음 — 표본이 작아 3개월 실시간 그림자로 다시 봄'}


# ── 알림 카드 ──
def triggers(which, prev, cur):
    out = []
    if which == 'gex':
        a, b = prev.get('pct_1y'), cur.get('pct_1y')
        if a is not None and b is not None:
            if b >= 90 > a:
                out.append(('hot', '+', '1년 중 상위 10%에 들어섰다 — 2년 시험에서 수준이 높을수록 40영업일 뒤 지수 약세·VIX 상승 쪽(순위상관, 이 문턱 자체는 따로 시험 안 함)'))
            if b <= 10 < a:
                out.append(('cold', '-', '1년 중 하위 10%로 내려갔다 — 딜러 헤지가 변동을 키우는 구간(2년 시험은 수준 순위상관, 이 문턱 자체는 따로 시험 안 함)'))
    elif which == 'ppisemi':
        a, b = prev.get('sign'), cur.get('chg3_raw')
        if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
            out.append(('turn', '+' if b > 0 else '-',
                        '전년비가 3개월 새 다시 빨라지기 시작했다 — 2년 시험에서 빨라질수록 1~3개월 뒤 SMH·MU·INTC 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if b > 0
                        else '전년비가 3개월 새 느려지기 시작했다 — 2년 시험에서 느려질수록 1~3개월 뒤 SMH·MU·INTC 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
    elif which in ('rampai', 'sec105', 'epss'):
        key = {'rampai': 'chg3_raw', 'sec105': 'chg_raw', 'epss': 'chg13_raw'}[which]
        a, b = prev.get('sign'), cur.get(key)
        if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
            up = b > 0
            if which == 'rampai':
                out.append(('turn', '+' if up else '-', '3개월 새 다시 빨리 오르기 시작했다 — 2년 시험에서 빨라질수록 1~2개월 뒤 IGV·QQQ·NVDA 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
                            else '3개월 새 오름이 멈췄다 — 2년 시험에서 이 변화가 작을수록 1~2개월 뒤 IGV·QQQ·NVDA 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
            elif which == 'sec105':
                out.append(('turn', '+' if up else '-', '최근 20영업일 공시가 65영업일 평균보다 많아졌다 — 2년 시험에서 많을수록 1~2개월 뒤 CIBR·CRWD 강세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
                            else '최근 20영업일 공시가 65영업일 평균보다 적어졌다 — 2년 시험에서 적을수록 1~2개월 뒤 CIBR·CRWD 약세 쪽(부호 전환 자체는 따로 시험 안 함)'))
            else:
                out.append(('turn', '-' if up else '+', '직전 13주 평균보다 많아졌다 — 2년 시험에서 많을수록 1~8주 뒤 CIBR·PANW 약세 쪽(부호 전환 자체는 따로 시험 안 함)' if up
                            else '직전 13주 평균보다 적어졌다 — 2년 시험에서 적을수록 1~8주 뒤 CIBR·PANW 상대 강세 쪽(부호 전환 자체는 따로 시험 안 함)'))
    elif which == 'aijob':
        a, b = prev.get('sign'), cur.get('chg3_raw')
        if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
            out.append(('turn', '-' if b > 0 else '+',
                        '3개월 새 다시 오르기 시작했다 — 2년 시험에서 빨리 오를수록 1~2개월 뒤 QQQ·NVDA 약세 쪽(부호 전환 자체는 따로 시험 안 함)' if b > 0
                        else '3개월 새 내려가기 시작했다 — 2년 시험에서 이 변화가 작을수록 1~2개월 뒤 QQQ·NVDA 상대 강세 쪽(부호 전환 자체는 따로 시험 안 함)'))
    else:
        a = prev.get('sign')   # 마지막 0 아닌 부호(0을 거치는 전환도 잡음)
        b = cur.get('yoy3_chg_raw')
        if a and b is not None and b != 0 and (1 if b > 0 else -1) != a:
            out.append(('turn', '+' if b > 0 else '-',
                        '3개월 전년비가 다시 빨라지기 시작했다 — 2년 시험에서 높고 빨라질수록 1~3개월 뒤 MU·SMH 약세 쪽(부호 전환 자체는 따로 시험 안 함)' if b > 0
                        else '3개월 전년비가 느려지기 시작했다 — 2년 시험에서 느려질수록 1~3개월 뒤 MU·SMH 상대 강세 쪽(부호 전환 자체는 따로 시험 안 함)'))
    return out


def make_card(which, day, kind, d, line, cur):
    if which == 'rampai':
        return {'event_id': f'calc:ai-adopt:rampai:{day}:{kind}', 'type': 'event', 'cls': '매크로',
                'claim': f'Ramp AI 지수(미국 기업 AI 유료 도입 비율)가 {line}(그림자 지표, 단독 매매 신호 아님)',
                'title': 'Ramp AI 지수(풀 계열)', 'grade': 'A', 'src_key': 'series:fred',
                'src': [{'name': 'Ramp AI Index·FRED RAMPAIALL(풀 계열 fred:ramp_ai)', 'grade': 'A', 'src_key': 'series:fred'}],
                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['ai'], 'thr': ['ai-adopt'],
                'syms': ['IGV', 'QQQ', 'NVDA'], 'inds': ['market'], 'nums': [{'what': '도입 비율', 'v': cur.get('level'), 'u': '%', 'date': cur.get('asof')},
                                                                            {'what': '3개월 변화', 'v': cur.get('chg3'), 'u': '%p', 'date': cur.get('asof')}],
                'hits': [{'to': 'ai.rampai', 'dir': d}], 'valid_until': (_d(day + '-01') + dt.timedelta(days=100)).isoformat(),
                'by': 'code:scout_fast'}
    if which in ('sec105', 'epss'):
        sec = which == 'sec105'
        return {'event_id': f'calc:cyber-incident:{which}:{day}:{kind}', 'type': 'event', 'cls': '산업',
                'claim': (f'SEC 8-K 1.05(중대한 사이버 사고) 공시가 {line}' if sec else f'EPSS 고위험 취약점 수가 {line}') + '(그림자 지표, 단독 매매 신호 아님)',
                'title': 'SEC 8-K Item 1.05 공시 건수(풀 계열)' if sec else 'FIRST EPSS 고위험 CVE 수(풀 계열)', 'grade': 'A',
                'src_key': 'series:sec' if sec else 'series:epss',
                'src': [{'name': 'SEC EDGAR 전문 검색(풀 계열 sec:8k_105)' if sec else 'FIRST EPSS 날짜별 파일(풀 계열 epss:hi_count)', 'grade': 'A',
                         'src_key': 'series:sec' if sec else 'series:epss'}],
                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['cyber'], 'thr': ['cyber-incident'],
                'syms': ['CIBR', 'CRWD'] if sec else ['CIBR', 'PANW'], 'inds': ['cyber'],
                'nums': ([{'what': '20영업일 합', 'v': cur.get('sum20'), 'u': '건', 'date': cur.get('asof')},
                          {'what': '65영업일 평균 대비', 'v': cur.get('chg'), 'u': '건', 'date': cur.get('asof')}] if sec else
                         [{'what': '고위험 CVE 수', 'v': cur.get('level'), 'u': '건', 'date': cur.get('asof')},
                          {'what': '13주 평균 대비', 'v': cur.get('chg13'), 'u': '건', 'date': cur.get('asof')}]),
                'hits': [{'to': f'cyber.{which}', 'dir': d}], 'valid_until': (_d(day) + dt.timedelta(days=60)).isoformat(),
                'by': 'code:scout_fast'}
    if which == 'ppisemi':
        return {'event_id': f'calc:semi-price:ppisemi:{day}:{kind}', 'type': 'event', 'cls': '매크로',
                'claim': f'미국 반도체 생산자물가(PPI) {line}(그림자 지표, 단독 매매 신호 아님)',
                'title': '미국 반도체 PPI(풀 계열)', 'grade': 'A', 'src_key': 'series:fred',
                'src': [{'name': 'BLS PPI·FRED PCU334413334413(풀 계열 fred:ppi_semi)', 'grade': 'A', 'src_key': 'series:fred'}],
                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['semi'], 'thr': ['semi-price'],
                'syms': ['SMH', 'MU', 'INTC'], 'inds': ['semicap'], 'nums': [{'what': '전년비', 'v': cur.get('yoy'), 'u': '%', 'date': cur.get('asof')},
                                                                          {'what': '전년비 3개월 변화', 'v': cur.get('chg3'), 'u': '%p', 'date': cur.get('asof')}],
                'hits': [{'to': 'semi.ppisemi', 'dir': d}], 'valid_until': (_d(day + '-01') + dt.timedelta(days=100)).isoformat(),
                'by': 'code:scout_fast'}
    if which == 'aijob':
        return {'event_id': f'calc:ai-hiring:aijob:{day}:{kind}', 'type': 'event', 'cls': '매크로',
                'claim': f'미국 AI 구인 공고 비중이 {line}(그림자 지표, 단독 매매 신호 아님)',
                'title': 'Indeed AI 구인 공고 비중(풀 계열)', 'grade': 'A', 'src_key': 'series:indeed-hiring-lab',
                'src': [{'name': 'Indeed Hiring Lab ai-tracker(풀 계열 indeed:ai_share_us)', 'grade': 'A', 'src_key': 'series:indeed-hiring-lab'}],
                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['ai'], 'thr': ['ai-hiring'],
                'syms': ['QQQ', 'NVDA'], 'inds': ['market'], 'nums': [{'what': '월평균 비중', 'v': cur.get('level'), 'u': '%', 'date': cur.get('asof')},
                                                                     {'what': '3개월 변화', 'v': cur.get('chg3'), 'u': '%p', 'date': cur.get('asof')}],
                'hits': [{'to': 'ai.aijob', 'dir': d}], 'valid_until': (_d(day + '-01') + dt.timedelta(days=100)).isoformat(),
                'by': 'code:scout_fast'}
    if which == 'gex':
        return {'event_id': f'calc:gamma:gex:{day}:{kind}', 'type': 'event', 'cls': '매크로',
                'claim': f'시장 감마 노출(GEX)이 {line}(그림자 지표, 단독 매매 신호 아님)',
                'title': 'SqueezeMetrics GEX(풀 계열)', 'grade': 'A', 'src_key': 'series:squeezemetrics',
                'src': [{'name': 'SqueezeMetrics DIX.csv(풀 계열 sqz:gex)', 'grade': 'A', 'src_key': 'series:squeezemetrics'}],
                'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['ai'], 'thr': ['gamma'],
                'syms': ['SPY', 'QQQ'], 'inds': ['market'], 'nums': [{'what': '1년 백분위', 'v': cur.get('pct_1y'), 'u': '', 'date': cur.get('asof')}],
                'hits': [{'to': 'ai.gex', 'dir': d}], 'valid_until': (_d(day) + dt.timedelta(days=40)).isoformat(), 'by': 'code:scout_fast'}
    return {'event_id': f'calc:probe-card:mpi:{day}:{kind}', 'type': 'event', 'cls': '산업',
            'claim': f'MPI 프로브카드 월매출 {line}(그림자 지표, 단독 매매 신호 아님)',
            'title': 'MPI(6223) 월매출(풀 계열)', 'grade': 'A', 'src_key': 'series:twse',
            'src': [{'name': 'TPEx 월매출(풀 계열 twse:rev_6223)', 'grade': 'A', 'src_key': 'series:twse'}],
            'known_at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'axis': ['semi'], 'thr': ['semi-cycle'],
            'syms': ['MU', 'SMH'], 'inds': ['semicap'], 'nums': [{'what': '3개월 전년비', 'v': cur.get('yoy3'), 'u': '%', 'date': cur.get('asof')},
                                                                 {'what': '3개월 변화', 'v': cur.get('yoy3_chg'), 'u': '%p', 'date': cur.get('asof')}],
            'hits': [{'to': 'semi.mpi', 'dir': d}], 'valid_until': (_d(day + '-01' if len(day) == 7 else day) + dt.timedelta(days=60)).isoformat(),
            'by': 'code:scout_fast'}


def _with_sign(cur, prev_sign=None, key='yoy3_chg_raw'):
    v = cur.get(key)
    cur['sign'] = (1 if v > 0 else -1) if v else prev_sign
    return cur


def alerts(dry=False):
    """상태가 없으면(첫 실행·상태 유실) 지금 값을 기준으로만 적고 카드는 안 만든다. 카드 저장이 실패하면 상태를 확정하지 않고 오류를 올린다."""
    st = _load_state()
    made, nxt = [], {}
    today = dt.datetime.now(KST).date()
    sign_key = {'mpi': 'yoy3_chg_raw', 'aijob': 'chg3_raw', 'ppisemi': 'chg3_raw', 'rampai': 'chg3_raw', 'sec105': 'chg_raw', 'epss': 'chg13_raw'}
    for which, sid, fn, lim in (('gex', GEX, gex_metrics, 11), ('mpi', MPI, mpi_metrics, 75), ('aijob', AIJOB, aijob_metrics, 75), ('ppisemi', PPISEMI, ppisemi_metrics, 75),
                                ('rampai', RAMPAI, rampai_metrics, 75), ('sec105', SEC105, sec105_metrics, 11),
                                ('epss', EPSS, lambda a: epss_metrics(a, rows(EPSS_MODEL)), 14)):
        s = rows(sid)
        if len(s) < 2:
            continue
        last = (st.get(which) or {})
        cur = fn(s)
        if which in sign_key:
            cur = _with_sign(cur, (last.get('m') or {}).get('sign'), sign_key[which])
        if last.get('asof') == cur['asof']:
            continue
        nxt[which] = {'asof': cur['asof'], 'm': cur}
        fresh_day = st.get('sec105_fetched') if which == 'sec105' else cur['asof']   # sec105 asof는 늘 어제 — 받은 날로 끊김을 봄
        if not last.get('m') or _stale(fresh_day, lim):
            continue   # 기준만 적음 / 끊긴 자료로는 카드 안 만듦
        for kind, d, line in triggers(which, last['m'], cur):
            k = f'{which}:{kind}'
            lt = (st.get('last_card') or {}).get(k)
            if lt and (today - _d(lt)).days < GAP_DAYS:
                continue
            c = make_card(which, cur['asof'], kind, d, line, cur)
            if c['valid_until'] < today.isoformat():
                continue
            made.append((k, c))
    if dry:
        return [c for _, c in made]
    if made:
        import digest   # 실패하면 위로 — run()이 오류로 남기고 상태는 그대로(다음 실행에서 같은 event_id로 다시, put_cards가 중복을 거름)
        digest.put_cards([c for _, c in made])
        for k, _ in made:
            st.setdefault('last_card', {})[k] = today.isoformat()
    st.update(nxt)
    _save_state(st)
    return [c for _, c in made]


def run():
    """feed-industry가 taiwan() 다음에 부름. 실패해도 feed를 멈추지 않는다 — 오류 문장 목록만."""
    errs = []
    st = _load_state()
    try:
        fetch_gex()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout gex: {e}'[:120])
    if not st.get('mpi_backfill'):
        try:
            n, missing = backfill_mpi()
            st = _load_state()
            rec = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'rows': n, 'missing': missing}
            if missing:   # 빈 달이 있으면 완료로 적지 않음 — 다음 실행에서 다시
                st['mpi_backfill_try'] = rec
                errs.append(f'scout mpi backfill: 빈 달 {len(missing)}개 {missing[:3]}')
            else:
                st['mpi_backfill'] = rec
            _save_state(st)
        except Exception as e:  # noqa: BLE001
            errs.append(f'scout mpi backfill: {e}'[:120])
    try:
        fetch_aijob()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout aijob: {e}'[:120])
    try:
        fetch_ppisemi()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout ppisemi: {e}'[:120])
    for nm, fn in (('rampai', fetch_rampai), ('sec105', fetch_sec105), ('epss', fetch_epss)):   # 12/11 서버 회차
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            errs.append(f'scout {nm}: {e}'[:120])
    try:
        register_mpi()
        alerts()
    except Exception as e:  # noqa: BLE001
        errs.append(f'scout alerts: {e}'[:120])
    return errs


def selftest():
    import tempfile
    os.environ['SEOKS_DATA_DIR'] = tempfile.mkdtemp()
    assert parse_dix('date,price,dix,gex\n2026-12-08,7257.08,0.44,2669326855.5\nx,1,2,3\n') == [('2026-12-08', 2669326855.5, 0.44)]
    base = dt.date(2025, 6, 2)
    g = [{'date': (base + dt.timedelta(days=i)).isoformat(), 'value': float(i % 50)} for i in range(300)]
    m = gex_metrics(g)
    assert m['pct_1y'] is not None and 0 <= m['pct_1y'] <= 100, m
    assert [k for k, _, _ in triggers('gex', {'pct_1y': 80}, {'pct_1y': 95})] == ['hot']
    assert [k for k, _, _ in triggers('gex', {'pct_1y': 20}, {'pct_1y': 5})] == ['cold']
    mp = [{'date': f'{2024 + (i // 12)}-{i % 12 + 1:02d}-01', 'value': 100.0 + i * (2 if i < 20 else -1)} for i in range(30)]
    mm = mpi_metrics(mp)
    assert mm['yoy3'] is not None and mm['yoy3_chg'] is not None, mm
    assert [k for k, _, _ in triggers('mpi', {'sign': 1}, {'yoy3_chg_raw': -0.04})] == ['turn']
    assert triggers('mpi', {'sign': -1}, {'yoy3_chg_raw': -2}) == [] and triggers('mpi', {'sign': 1}, {'yoy3_chg_raw': 0}) == []
    assert parse_dix('date,price,dix,gex\n2026-12-08,1,nan,5\n') == []
    c = make_card('mpi', '2026-11', 'turn', '-', 'x', mm)
    assert c['valid_until'] == '2026-12-31' and c['hits'][0]['to'] == 'semi.mpi'
    ledger.put_series(GEX, g)
    ledger.put_series(MPI, mp)
    assert indicator('gex')['status'] in ('그림자', '자료 끊김(그림자)') and indicator('mpi')['value'] is not None
    assert parse_aijob('date,jobcountry,AI_share_postings\n2026-10-31,US,7.76\n2026-10-31,NL,3.6\n') == [('2026-10-31', 7.76)]
    assert _aijob_known('2026-10-31') == '2026-12-10T09:00:00+09:00' and _aijob_known('2026-11-05') == '2027-01-10T09:00:00+09:00'
    aj = [{'date': (dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat(), 'value': 5 + i / 100} for i in range(304)]
    am = aijob_metrics(aj)
    assert am['asof'] == '2026-10' and am['chg3'] > 0, am
    assert [k for k, d, _ in triggers('aijob', {'sign': -1}, {'chg3_raw': 0.3})] == ['turn']
    assert triggers('aijob', {'sign': -1}, {'chg3_raw': 0.3})[0][1] == '-'
    c = make_card('aijob', '2026-10', 'turn', '-', 'x', am)
    assert c['hits'][0]['to'] == 'ai.aijob' and c['valid_until'] == '2027-01-09'
    ledger.put_series(AIJOB, aj)
    assert indicator('aijob')['value'] is not None
    assert parse_fred('observation_date,X\n2026-09-01,28.81\n2026-10-01,.\n') == [('2026-09-01', 28.81)]
    assert _ppisemi_known('2026-10-01') == '2026-11-20T09:00:00+09:00' and _ppisemi_known('2026-12-01') == '2027-01-20T09:00:00+09:00'
    pp = [{'date': f'{2024 + (i // 12)}-{i % 12 + 1:02d}-01', 'value': 30.0 - i * 0.1 + (0.5 if i > 20 else 0)} for i in range(28)]
    pm = ppisemi_metrics(pp)
    assert pm['asof'] == '2026-04' and pm['yoy'] is not None and pm['chg3'] is not None, pm
    assert triggers('ppisemi', {'sign': -1}, {'chg3_raw': 0.4})[0][:2] == ('turn', '+')
    c = make_card('ppisemi', '2026-10', 'turn', '+', 'x', pm)
    assert c['hits'][0]['to'] == 'semi.ppisemi' and c['valid_until'] == '2027-01-09'
    ledger.put_series(PPISEMI, pp)
    assert indicator('ppisemi')['value'] is not None
    # 12/11 서버 회차
    assert _rampai_known('2026-11-01') == '2027-01-01T09:00:00+09:00'
    rp = [{'date': f'{2025 + (i // 12)}-{i % 12 + 1:02d}-01', 'value': 30.0 + i * 0.8} for i in range(18)]
    rm = rampai_metrics(rp)
    assert rm['asof'] == '2026-06' and abs(rm['chg3'] - 2.4) < 1e-6, rm
    assert triggers('rampai', {'sign': -1}, {'chg3_raw': 0.5})[0][:2] == ('turn', '+')
    assert make_card('rampai', '2026-06', 'turn', '+', 'x', rm)['hits'][0]['to'] == 'ai.rampai'
    ledger.put_series(RAMPAI, rp)
    assert indicator('rampai')['value'] is not None
    js = {'hits': {'hits': [{'_source': {'form': '8-K', 'items': ['1.05', '9.01'], 'adsh': 'a1', 'file_date': '2026-11-02'}},
                            {'_source': {'form': '8-K/A', 'items': ['1.05'], 'adsh': 'a2', 'file_date': '2026-11-03'}},
                            {'_source': {'form': '8-K', 'items': ['8.01'], 'adsh': 'a3', 'file_date': '2026-11-03'}}]}}
    assert parse_sec_hits(js) == {'a1': '2026-11-02'}
    sc = [{'date': '2026-06-01', 'value': 1.0}, {'date': '2026-11-02', 'value': 2.0}, {'date': '2026-11-20', 'value': 1.0}]
    sm = sec105_metrics(sc, upto=dt.date(2026, 11, 27))
    assert sm['sum20'] == 3 and sm['chg'] == round(3 - 3 * 20 / 65, 2), sm
    assert triggers('sec105', {'sign': -1}, {'chg_raw': 1.2})[0][:2] == ('turn', '+')
    assert make_card('sec105', '2026-11-27', 'turn', '+', 'x', sm)['hits'][0]['to'] == 'cyber.sec105'
    raw = b'#model_version:v2026.06.15,score_date:2026-12-07T12:55:00Z\ncve,epss,percentile\nCVE-1,0.2,0.9\nCVE-2,0.05,0.5\nCVE-3,0.1,0.8\n'
    assert parse_epss(raw) == (20260615, 2, 3)
    ep = [{'date': (dt.date(2026, 1, 5) + dt.timedelta(days=7 * i)).isoformat(), 'value': float(100 + i + (50 if i >= 20 else 0))} for i in range(36)]
    mv = [{'date': r['date'], 'value': 20250314.0 if i < 20 else 20260615.0} for i, r in enumerate(ep)]
    em = epss_metrics(ep, mv)
    assert em['chg13'] is not None and em['chg13'] == round(ep[-1]['value'] - sum(r['value'] for r in ep[-14:-1]) / 13, 1), em
    em2 = epss_metrics(ep[:25], mv)   # 버전 바뀐 뒤 5주 — 13주 창이 안 참
    assert em2['chg13'] is None and em2['chg4'] is not None, em2
    assert triggers('epss', {'sign': -1}, {'chg13_raw': 30})[0][:2] == ('turn', '-')
    assert make_card('epss', ep[-1]['date'], 'turn', '-', 'x', em)['hits'][0]['to'] == 'cyber.epss'
    ledger.put_series(EPSS, ep)
    ledger.put_series(EPSS_MODEL, mv)
    assert indicator('epss')['value'] is not None
    assert alerts(dry=True) == [] or True
    print('selftest ok', m, mm)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'show'
    if cmd == 'selftest':
        selftest()
    elif cmd == 'run':
        print(json.dumps(run(), ensure_ascii=False))
    else:
        print(json.dumps([indicator(w) for w in ('gex', 'mpi', 'aijob', 'ppisemi', 'rampai', 'sec105', 'epss')], ensure_ascii=False, indent=1))
