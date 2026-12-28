#!/usr/bin/env python3
"""석코노미 '다음 대장' — 세 축 밖에서 차기 주도 업종·대장주의 싹 찾기 (2판, 2026-12-13 Astra 외부 검토 반영)

1판(회의 폴더 core/council/2026-12-13-seokonomy-replan/next_scan.py, 그대로 둠)은 가격 계열 여러 칸을
백분위로 더해 점수 하나를 냈다. 같은 가격이 여러 번 세였고, 이미 오른 업종을 늦게 찾았고, 왜 골랐는지
남지 않았다. 2판은 점수 합산을 버리고 '가격 강약 × 실적 방향' 두 축으로 상태를 나눈다.

지표(업종마다, 종목 = 세 축 종목을 뺀 거래대금 충족 종목)
  가격  4주(20거래일) SPY 대비 초과수익의 종목 중앙값
  실적  같은 회계연도(+1y, 다음 회계연도) EPS 추정의 30일 순상향 기업 비율
        = (상향 기업 수 − 하향 기업 수) ÷ 추정 있는 기업 수, 표본 수 함께.
        기업 방향 = yf_est eps_revisions['+1y'] upLast30days − downLast30days 의 부호(0이면 보합)
  확산  4주 동안 SPY보다 오른 종목 비율 + 4주 초과수익이 가장 큰 종목 하나를 뺀 중앙값(한 종목 착시 제거)
  보조  거래대금 배수(최근 20일 ÷ 앞 60일, 중앙값) · 국내 액티브 ETF 매매(core/etf/board.json flow)
        — 상태에 넣지 않고 설명만
  13F   표시만(분기 자료, 45일 늦음 — 주간 판정에서 뺌)
  깃발  AI 곁가지(업종 60일 일간 수익률과 SMH 상관 ≥0.6) · 방어(SPY 베타 <0.5) — 표시만

상태(점수 합산 없음)
  가격 강 = 4주 초과 중앙값 > 0 그리고 확산(시장보다 오른 비율) ≥ 50%. 매주(5거래일 간격) 되짚어 '강 연속 주수'를 센다.
  실적   = 순상향 비율 > 0 이고 표본 ≥3 → 개선 / < 0 이고 표본 ≥3 → 악화 / 0 → 보합 / 표본 <3 → 모름
  잠재 후보   가격 약 · 실적 개선
  초기 주도   가격 강(강 연속 1~4주 — 지난 4주 사이 약→강) · 실적 개선
  확립된 주도 가격 강 연속 5주↑(4주 넘게) · 실적 개선 — 또는 대장 업종 판(core/brief/lead) 상위에 든 업종
  경계 후보   가격 강 · 실적 악화
  가격만      실적 모름(표본 부족) — 가격 쪽만 '강해짐/강 지속/약'으로 표시
  해당 없음   가격 약·실적 악화, 실적 보합
  보여 주는 순서: 잠재 → 초기 → 확립 → 경계 → 가격만 → 해당 없음.
  같은 상태 안 순서(동점 규칙 고정): 실적 순상향 비율 큰 순(모름은 뒤) → 최대 종목 뺀 초과 중앙값 큰 순
  → 4주 초과 중앙값 큰 순 → 업종 영문 이름 가나다(알파벳)순.

거르기(1판 그대로)
  세 축: 세부 업종 Semiconductors·Semiconductor Materials & Equipment 제외, 사이버보안 15·AI 빅테크 8종목은 업종 안에서 뺌
  거래대금: 20일 평균 거래대금 2천만 달러 이상 종목이 3곳 미만인 업종은 '거래대금 미달'

기업(업종마다)
  대표 후보 1: 시총 50억 달러↑ 종목 중 (기업 실적 방향 → 4주 초과수익 → 시총 → 티커) 순서 1위
  위협하는 경쟁사 1: 대표와 반대 방향(4주 초과 부호 또는 실적 방향이 반대)이면서 시총이 업종 중앙값 이상인 회사 중
                    시총이 가장 큰 곳, 없으면 같은 순서의 2위

기록
  core/seokonomy/next/<판 날짜>.json  전 업종 표(제외 사유·선정 이유 포함)·입력 파일 기준일·건수·해시·코드 해시.
                                      벽시계 시각은 넣지 않는다 — 같은 입력이면 같은 파일.
  core/seokonomy/next/log.jsonl       판 날짜마다 한 줄(같은 판을 다시 돌리면 그 줄을 바꿔 씀). 후보(잠재·초기)에
                                      처음 든 날짜·연속 주수·상태 이력과 2·4·8·12주 체크포인트.
  ※ 4주 수익률은 주마다 3/4가 겹친다. 연속 두 주는 같은 움직임을 두 번 본 것이지 독립 검증 두 번이 아니다.
    그래서 '지속 확인'은 표시일 뿐이고, 판가름은 4주 재검증(겹침 없는 새 4주)·8주 성과·12주 주도 여부로 한다.

지난주 대조: 같은 코드를 끝에서 5거래일 잘라(--lag 5와 같음) 다시 돌린다. 가격 칸만 과거로 돌아가고, 실적·ETF는
과거 사본이 없어 이번 주 값을 그대로 쓴다(결과에 적음). 대장 판은 그 날짜 기록(hist.jsonl)이 있을 때만 쓴다.

쓰기
  python3 core/seokonomy/tools/next_scan.py                 # 이번 주 판 → next/<판>.json + log.jsonl
  python3 core/seokonomy/tools/next_scan.py --dry           # 파일 안 쓰고 표만
  python3 core/seokonomy/tools/next_scan.py --lag 5 --dry   # 한 주 전 시점으로(기록 안 함)
  [--f13 <guru13f stats.json>] [--ledger /home/user/seoks-ledger] [--ed YYYY-MM-DD] [--top 6]
표준 라이브러리만, 원천 호출 0(풀 파일만 읽음).
"""
import argparse, csv, datetime as dt, glob, hashlib, json, os, statistics as st, sys

HUB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
P = lambda *a: os.path.join(HUB, *a)
RULE_V = 'next-2(2026-12-13 Astra 검토 반영)'

EXCL_SUB = {'Semiconductors', 'Semiconductor Materials & Equipment'}
CYBER = {'CRWD', 'PANW', 'FTNT', 'ZS', 'NET', 'OKTA', 'S', 'TENB', 'QLYS', 'RBRK', 'VRNS', 'GEN', 'AKAM', 'CHKP', 'CYBR'}
AI_BIG = {'MSFT', 'GOOGL', 'GOOG', 'AMZN', 'META', 'NVDA', 'AAPL', 'ORCL'}
EXCL_T = CYBER | AI_BIG
SKIP_T = {'SPY', 'SMH', 'SOXX', 'QQQ', 'RSP'}

N4W = 20          # 4주 = 20거래일
WEEK = 5          # 한 주 = 5거래일
LOOKBACK_W = 8    # 강 연속 주수는 8주 전까지 되짚음
MIN_EST = 3       # 실적 판정 최소 표본
FY = '+1y'        # 같은 회계연도 — 다음 회계연도 추정
EST_MAX_AGE = 3   # yf_est.json 기준일이 판 기준일보다 이 날 수를 넘게 묵으면 멈춤(12/19)
CAND = ('잠재 후보', '초기 주도')
ORDER = {'잠재 후보': 1, '초기 주도': 2, '확립된 주도': 3, '경계 후보': 4, '가격만': 5, '해당 없음': 6}
PRICE_ONLY_SUB = {'강해짐': 1, '강 지속': 2, '약': 3}
CHECKS = [('w2', 14, '지속 확인'), ('w4', 28, '재검증'), ('w8', 56, '성과(시장 대비 수익)'), ('w12', 84, '주도 여부')]

MISSING = []   # 읽지 못한 입력(경로·까닭)


def rel(p):
    p = os.path.abspath(p)
    return os.path.relpath(p, HUB) if p.startswith(HUB + os.sep) else p


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()[:16]


def load(p, default=None):
    try:
        with open(p) as f:
            return json.load(f)
    except FileNotFoundError:
        MISSING.append((rel(p), '없음'))
    except Exception as e:
        MISSING.append((rel(p), type(e).__name__))
        print(f'입력 읽기 실패: {p} ({type(e).__name__})', file=sys.stderr)
    return default


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def r2(x, d=2):
    return None if x is None else round(x, d)


def ret(c, n, end=0):
    """끝에서 end일 전 종가 기준 n거래일 수익률(%)"""
    i1 = len(c) - 1 - end
    i0 = i1 - n
    if i0 < 0 or i1 < 0 or not c[i0] or c[i1] is None:
        return None
    return (c[i1] / c[i0] - 1) * 100


def daily(c):
    return [(c[i] / c[i - 1] - 1) for i in range(1, len(c)) if c[i - 1] and c[i]]


def corr(a, b):
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if n < 20:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a) ** .5
    vb = sum((x - mb) ** 2 for x in b) ** .5
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) if va and vb else None


def beta(a, b):
    n = min(len(a), len(b))
    a, b = a[-n:], b[-n:]
    if n < 20:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    vb = sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / vb if vb else None


def fmt(x, d=1, unit=''):
    return '모름' if x is None else f'{x:+.{d}f}{unit}'


# ─────────────────────────────── 입력
class Inputs:
    def __init__(self, a):
        self.a = a
        self.rec = []
        # 업종 지도: GICS 세부 업종, S&P 밖 종목은 Finviz 업종 → 가장 많이 겹치는 GICS 세부 업종
        with open(a.gics) as f:
            self.gics = {r['Symbol'].replace('.', '-'): r['GICS Sub-Industry'] for r in csv.DictReader(f)}
        self._rec('GICS 세부 업종', a.gics, None, len(self.gics))
        self.gko = load(a.gics_ko, {}) or {}
        self._rec('업종 한글 이름', a.gics_ko, None, len(self.gko))
        u = load(a.univ, {}) or {}
        self.univ = {x['t']: x for x in u.get('list', [])}
        self._rec('명부·시총', a.univ, u.get('asof'), len(self.univ))
        prof = load(a.prof, {}) or {}
        cols = prof.get('cols', [])
        self.pro = {r[0]: dict(zip(cols, r)) for r in prof.get('rows', [])}
        self._rec('기업 기본 정보(Finviz)', a.prof, prof.get('updated'), len(self.pro))
        fv2g = {}
        for t, s in sorted(self.gics.items()):
            ind = (self.pro.get(t) or {}).get('industry')
            if ind:
                fv2g.setdefault(ind, {}).setdefault(s, 0)
                fv2g[ind][s] += 1
        # 동점이면 업종 이름 순 — 입력 순서가 지도를 바꾸지 않게
        self.fv2g = {k: sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] for k, v in fv2g.items()}

        # 가격
        self.px = {}
        hs = []
        files = sorted(glob.glob(os.path.join(a.px, '*.json')))
        for f in files:
            d = load(f)
            if not d or 'chart' not in d:
                continue
            ch = d['chart']
            if len(ch.get('c', [])) < 140:
                continue
            self.px[os.path.basename(f)[:-5]] = ch
            hs.append(os.path.basename(f) + ':' + sha(f))
        if 'SPY' not in self.px:
            sys.exit('SPY 일봉 없음')
        self.spy = self.px['SPY']
        self.rec.append(dict(name='일봉(Seok\'s Picker 공동 풀)', path=rel(a.px), asof=self.spy['t'][-1],
                             n=len(self.px), sha256=hashlib.sha256('\n'.join(hs).encode()).hexdigest()[:16],
                             note='140거래일 이상 있는 파일만, 해시는 파일별 해시를 이은 것'))

        # 실적 추정
        e = load(a.est, {}) or {}
        e2 = load(a.est2, {}) or {} if a.est2 else {}
        # 12/13 판정 1: S&P 500 나머지 묶음(yf_est_sp500.json)을 먼저 깔고 yf_est.json이 덮는다(같은 종목이면 앞 명부 값)
        sys.path.insert(0, P('core', 'data'))
        import yf_est as _yf
        ref = self.spy['t'][-1] if isinstance(self.spy.get('t', [None])[-1], str) else None
        # 판 기준일(SPY 마지막 날)에서 5일 안에 받은 행만 — 수집이 오래 멈춰도 낡은 값이 판정에 안 들어가게(12/13 두 번째 시각)
        # 지금 판이면 기준일 뒤 사흘 안에 받은 값도 쓴다. 지난 시점으로 되돌려 볼 때(--lag, 옛 일봉)는 쓰지 않는다
        try:
            gap = (dt.date.today() - dt.date.fromisoformat(ref[:10])).days if ref else 0
        except ValueError:
            gap = -1   # 기준일을 못 읽으면 뒤에 받은 값은 쓰지 않는다
        live = getattr(a, 'lag', 0) == 0 and 0 <= gap <= 7
        fresh2, self.est2_stale = _yf.fresh_rows(e2.get('data', {}) or {}, ref or dt.date.today().isoformat(), ahead=min(_yf.AHEAD, gap) if live else 0)
        self.est = dict(fresh2, **(e.get('data', {}) or {}))
        # 12/19 B 편지 3: yf_est.json 기준일이 판 기준일보다 사흘 넘게 묵으면 업종 점검을 멈춘다(낡은 추정으로 판정하지 않음)
        self.est_age = None
        try:
            self.est_age = (dt.date.fromisoformat(ref or dt.date.today().isoformat()) -
                            dt.date.fromisoformat(str(e.get('at'))[:10])).days
        except (TypeError, ValueError):
            pass
        if (getattr(a, 'lag', 0) == 0 and not getattr(a, 'allow_stale_est', False)
                and (self.est_age is None or self.est_age > EST_MAX_AGE)):
            sys.exit(f"EPS 추정(yf_est.json) 기준일 {e.get('at')} — 판 기준일 {ref}보다 {self.est_age}일 묵음(>{EST_MAX_AGE}일). "
                     "수집(yf-est 작업)을 먼저 돌리거나, 알고 쓸 때만 --allow-stale-est")
        self._rec('EPS 추정(yf_est)', a.est, e.get('at'), len(e.get('data', {}) or {}))
        if a.est2:
            self._rec('EPS 추정(yf_est S&P 500 나머지)', a.est2, e2.get('at'), len(e2.get('data', {}) or {}),
                      note=(f"이어 둔 값 {e2.get('carried', 0)} · 5일 넘어 뺀 것 {self.est2_stale}" if e2 else '없음 — 앞 명부만'))
        # 보조: 액티브 ETF
        b = load(a.etf, {}) or {}
        self.etf = {x['t']: x for x in b.get('flow', []) if x.get('t')}
        self.etf_asof = b.get('asof')
        self._rec('국내 액티브 ETF 매매(보조)', a.etf, b.get('asof'), len(self.etf))
        # 대장 업종 판
        lt = load(a.lead, {}) or {}
        self.lead = {}
        hp = os.path.join(os.path.dirname(a.lead), 'hist.jsonl')
        try:
            with open(hp) as f:
                for ln in f:
                    ln = ln.strip()
                    if ln:
                        x = json.loads(ln)
                        self.lead[x.get('asof')] = x.get('top') or []
        except FileNotFoundError:
            MISSING.append((rel(hp), '없음'))
        if lt.get('asof'):
            self.lead[lt['asof']] = [x['id'] for x in ([lt.get('lead')] + (lt.get('chase') or [])) if x]
        self._rec('대장 업종 판', a.lead, lt.get('asof'), len(self.lead), note='판 기록이 있는 날짜 수')
        # 13F(표시만)
        self.f13, self.f13_q = {}, None
        s13 = load(a.f13) if a.f13 else None
        if isinstance(s13, list):
            qs = [x for x in s13 if x.get('sec') == 'quarter']
            if qs:
                q = qs[-1]
                self.f13_q = q.get('p')
                for row in q.get('newbuys', []):
                    self.f13.setdefault(row[0], [0, 0])[0] += (row[2] or 0)
                for row in q.get('netbuy', []):
                    self.f13.setdefault(row[0], [0, 0])[1] += len(row[3] or [])
            self._rec('13F(표시만)', a.f13, self.f13_q, len(self.f13), note='분기 말 기준, 45일 늦음 — 판정에 안 씀')

    def _rec(self, name, path, asof, n, note=None):
        if not os.path.exists(path):
            return
        r = dict(name=name, path=rel(path), asof=asof, n=n, sha256=sha(path))
        if note:
            r['note'] = note
        self.rec.append(r)

    def sub_of(self, t):
        if t in self.gics:
            return self.gics[t]
        return self.fv2g.get((self.pro.get(t) or {}).get('industry'))

    def mcap(self, t):
        mc = (self.univ.get(t) or {}).get('mcap')
        if mc is None and (self.pro.get(t) or {}).get('mcap'):
            mc = self.pro[t]['mcap'] / 1000
        return mc

    def name(self, t):
        pf = self.pro.get(t) or {}
        return pf.get('name_ko') or pf.get('name') or (self.univ.get(t) or {}).get('name') or t

    def est_chg(self, t):
        """+1y EPS 추정값 30일 변화율((current − 30daysAgo) ÷ |30daysAgo|) — 없거나 0이면 None"""
        r = ((self.est.get(t) or {}).get('eps_trend') or {}).get(FY) or {}
        c, p = r.get('current'), r.get('30daysAgo')
        try:
            c, p = float(c), float(p)
        except (TypeError, ValueError):
            return None
        return ((c - p) / abs(p)) if p else None   # 30일 전이 적자(음수)여도 '나아짐 = +'가 되게(두 번째 시각)

    def earn_dir(self, t):
        """(방향 +1/0/−1, 상향, 하향) — 추정 없으면 None"""
        r = ((self.est.get(t) or {}).get('eps_revisions') or {}).get(FY) or {}
        up, dn = r.get('upLast30days'), r.get('downLast30days')
        if up is None or dn is None:
            return None
        up, dn = int(up), int(dn)
        return ((up > dn) - (up < dn), up, dn)


# ─────────────────────────────── 한 시점 채점
def evaluate(I, lag, min_dv, min_mcap):
    spy_c = I.spy['c']
    T = I.spy['t']
    if lag >= len(T) - 140:
        sys.exit('lag가 너무 큼')
    asof = T[-1 - lag]
    smh = I.px.get('SMH')
    smh_d = daily(smh['c'][:len(smh['c']) - lag][-61:]) if smh and smh['t'][-1] == T[-1] else None
    spy_d = daily(spy_c[:len(spy_c) - lag][-61:])

    # 종목 → 업종
    G, notes = {}, {}
    for t in sorted(I.px):
        ch = I.px[t]
        if t in SKIP_T or ((I.univ.get(t) or {}).get('sector') in (None, 'ETF') and t not in I.gics):
            continue
        if ch['t'][-1] != T[-1]:       # 끝 날짜가 SPY와 다르면 칸이 어긋남
            continue
        sub = I.sub_of(t)
        if sub:
            G.setdefault(sub, []).append(t)
    all_subs = sorted(set(I.gics.values()) | set(G))

    def ex4(t, end):
        r, s = ret(I.px[t]['c'], N4W, end), ret(spy_c, N4W, end)
        return None if r is None or s is None else r - s

    def price_at(ms, end):
        xs = [(t, ex4(t, end)) for t in ms]
        xs = [(t, x) for t, x in xs if x is not None]
        if not xs:
            return None
        vals = [x for _, x in xs]
        top_t, top_x = sorted(xs, key=lambda kv: (-kv[1], kv[0]))[0]
        rest = [x for t, x in xs if t != top_t]
        m = st.median(vals)
        beat = sum(x > 0 for x in vals) / len(vals) * 100
        return dict(med=m, beat=beat, exmax=(st.median(rest) if rest else None), top_t=top_t, top_x=top_x,
                    n=len(vals), strong=(m > 0 and beat >= 50))

    lead_ids = I.lead.get(asof)
    lead_set = None if lead_ids is None else {x[4:] for x in lead_ids if x.startswith('sub:')}

    rows = {}
    for g in all_subs:
        ts = G.get(g, [])
        r = dict(sub=g, sub_ko=I.gko.get(g, g), n_all=len(ts))
        if g in EXCL_SUB:
            r['excluded'] = '세 축(반도체 업종)'
            rows[g] = r
            continue
        if not ts:
            r['excluded'] = '일봉 없음(명부에 종목 없음)'
            rows[g] = r
            continue
        ax = [t for t in ts if t in EXCL_T]
        ts2 = [t for t in ts if t not in EXCL_T]
        liq = []
        for t in ts2:
            ch = I.px[t]
            c, v = ch['c'][:len(ch['c']) - lag], (ch.get('v') or [])[:len(ch['c']) - lag]
            dv = [ci * vi for ci, vi in zip(c[-20:], v[-20:]) if ci and vi]
            if len(dv) == 20 and sum(dv) / 20 >= min_dv:
                liq.append(t)
        r['axis_removed'] = ax
        if len(liq) < 3:
            why = f'거래대금 미달(2천만 달러↑ {len(liq)}곳 < 3)'
            if ax:
                why += f' · 세 축 종목 {len(ax)}곳 뺌({",".join(ax)})'
            r['excluded'] = why
            rows[g] = r
            continue
        r['n'] = len(liq)
        r['members'] = liq

        # 가격·확산 — 지금과 매주 되짚은 강약
        hist = [price_at(liq, lag + WEEK * k) for k in range(LOOKBACK_W + 1)]
        p0 = hist[0]
        streak = 0
        for h in hist:
            if h and h['strong']:
                streak += 1
            else:
                break
        r['price'] = dict(ex4_med=r2(p0['med']), strong=p0['strong'], strong_weeks=streak,
                          weekly=[None if h is None else ('강' if h['strong'] else '약') for h in hist[:5]],
                          weekly_med=[None if h is None else r2(h['med']) for h in hist[:5]])
        r['spread'] = dict(beat_pct=r2(p0['beat'], 1), ex4_med_wo_top=r2(p0['exmax']), top=p0['top_t'],
                           top_ex4=r2(p0['top_x']),
                           one_stock=(p0['med'] > 0 and p0['exmax'] is not None and p0['exmax'] <= 0))

        # 실적
        ed_ = {t: I.earn_dir(t) for t in liq}
        have = {t: v for t, v in ed_.items() if v is not None}
        up = sum(1 for v in have.values() if v[0] > 0)
        dn = sum(1 for v in have.values() if v[0] < 0)
        n_est = len(have)
        ratio = (up - dn) / n_est if n_est else None
        if n_est < MIN_EST:
            ev = '모름'
        elif ratio > 0:
            ev = '개선'
        elif ratio < 0:
            ev = '악화'
        else:
            ev = '보합'
        # 12/19 B 편지 4: SPEC 3-5 탈락 — 추정을 올린 곳은 많은데(순상향>0) 추정값 변화(+1y current÷30일 전 −1)의 가운데값이 0 이하
        vchg = [x for x in (I.est_chg(t) for t in have) if x is not None]
        vmed = med(vchg)
        val_drop = ev == '개선' and len(vchg) >= MIN_EST and vmed is not None and vmed <= 0   # 표본 3곳 미만이면 보류
        r['earn'] = dict(fy=FY, n_est=n_est, up=up, down=dn, flat=n_est - up - dn, net_ratio=r2(ratio),
                         verdict=ev, by_co=[[t, v[1], v[2]] for t, v in sorted(have.items())],
                         val_chg_med=r2(None if vmed is None else vmed * 100), val_n=len(vchg), val_drop=val_drop)

        # 보조(설명만)
        dvr = []
        for t in liq:
            ch = I.px[t]
            c, v = ch['c'][:len(ch['c']) - lag], (ch.get('v') or [])[:len(ch['c']) - lag]
            dv = [ci * vi for ci, vi in zip(c, v) if ci and vi]
            if len(dv) >= 80:
                a20, a60 = sum(dv[-20:]) / 20, sum(dv[-80:-20]) / 60
                if a60:
                    dvr.append(a20 / a60)
        ef = [I.etf[t] for t in liq if t in I.etf]
        r['aux'] = dict(dv_ratio=r2(med(dvr)),
                        etf=dict(asof=I.etf_asof, buy=sum((x.get('new') or 0) + (x.get('buy') or 0) for x in ef),
                                 sell=sum((x.get('sell') or 0) + (x.get('out') or 0) for x in ef),
                                 tickers=sorted(x['t'] for x in ef)) if I.etf else None)
        r['f13'] = None if I.f13_q is None else dict(
            quarter=I.f13_q, newbuy_gurus=sum(I.f13.get(t, [0, 0])[0] for t in liq),
            netbuy_gurus=sum(I.f13.get(t, [0, 0])[1] for t in liq),
            tickers=sorted(t for t in liq if t in I.f13), note='표시만 — 45일 늦음')
        dl = [daily(I.px[t]['c'][:len(I.px[t]['c']) - lag][-61:]) for t in liq]
        dl = [x for x in dl if len(x) == 60]
        gd = [sum(x[i] for x in dl) / len(dl) for i in range(60)] if dl else []
        cs, bt = (corr(gd, smh_d) if smh_d and gd else None), (beta(gd, spy_d) if gd else None)
        r['flags'] = dict(smh_corr=r2(cs), ai_link=cs is not None and cs >= .6,
                          beta=r2(bt), defensive=bt is not None and bt < .5)

        # 상태
        lead_top = None if lead_set is None else (g in lead_set)
        r['lead_top'] = lead_top
        strong = p0['strong']
        if lead_top:
            state, sub_s = '확립된 주도', '대장 판 상위'
        elif ev == '모름':
            state = '가격만'
            sub_s = ('강해짐' if streak <= 4 else '강 지속') if strong else '약'
        elif val_drop:
            state, sub_s = '해당 없음', '추정 올린 곳은 많으나 값 변화 가운데값 0 이하'
        elif ev == '개선':
            state, sub_s = ('확립된 주도' if streak >= 5 else '초기 주도') if strong else '잠재 후보', None
        elif ev == '악화':
            state, sub_s = ('경계 후보', None) if strong else ('해당 없음', '가격 약·실적 악화')
        else:
            state, sub_s = '해당 없음', ('실적 보합·가격 강' if strong else '실적 보합·가격 약')
        r['state'], r['state_sub'] = state, sub_s

        # 선정 이유(코드 칸 값으로)
        ptxt = (f"가격 {'강' if strong else '약'}(4주 초과 중앙값 {fmt(p0['med'], 1, '%p')}, "
                f"시장보다 오른 종목 {p0['beat']:.0f}%" + (f", 강 {streak}주째" if strong else '') + ')')
        if ev == '모름':
            etxt = f"실적 모름(+1y 추정 있는 곳 {n_est}곳 < {MIN_EST})"
        else:
            etxt = f"실적 {ev}(순상향 {ratio:+.2f} — {n_est}곳 중 상향 {up}·하향 {dn})"
            if val_drop:
                etxt += f" · 추정값 변화 가운데값 {fmt(vmed * 100, 2, '%')}({len(vchg)}곳) — 탈락"
        why = f'{ptxt} · {etxt}'
        if lead_top:
            why += ' · 대장 업종 판 상위(이미 대장)'
            if ev == '악화':
                why += ' · 실적 악화 — 경계 겸함'
        if r['spread']['one_stock']:
            why += f" · 한 종목 착시 주의({p0['top_t']} 빼면 중앙값 {fmt(p0['exmax'], 1, '%p')})"
        r['why'] = why + f' → {state}' + (f'({sub_s})' if sub_s else '')

        # 기업: 대표 후보 1 + 위협하는 경쟁사 1
        r['picks'] = picks(I, liq, lag, min_mcap, ex4, ed_)
        rows[g] = r

    # 순서(동점 규칙 고정)
    def key(g):
        r = rows[g]
        nr = r['earn']['net_ratio']
        return (ORDER[r['state']], PRICE_ONLY_SUB.get(r['state_sub'], 0) if r['state'] == '가격만' else 0,
                0 if nr is not None else 1, -(nr or 0), -(r['spread']['ex4_med_wo_top'] if r['spread']['ex4_med_wo_top'] is not None else -1e9),
                -(r['price']['ex4_med'] if r['price']['ex4_med'] is not None else -1e9), g)
    scored = sorted([g for g, r in rows.items() if 'excluded' not in r], key=key)
    for i, g in enumerate(scored, 1):
        rows[g]['rank'] = i
    return dict(asof=asof, rows=rows, order=scored, lead_known=lead_set is not None)


def picks(I, liq, lag, min_mcap, ex4, ed_):
    pool = [t for t in liq if (I.mcap(t) or 0) >= min_mcap]
    note = None
    if not pool:
        pool, note = list(liq), f'시총 {min_mcap:g}0억 달러↑ 종목 없음 — 하한 없이 고름'
    info = {t: dict(t=t, name=I.name(t), mcap=r2(I.mcap(t), 1), ex4=r2(ex4(t, lag)),
                    earn=None if ed_.get(t) is None else dict(dir=ed_[t][0], up=ed_[t][1], down=ed_[t][2]))
            for t in liq}

    def k(t):
        d = ed_.get(t)
        x = info[t]['ex4']
        return (-(d[0] if d else 0), -(x if x is not None else -1e9), -(info[t]['mcap'] or 0), t)
    order = sorted(pool, key=k)
    lead = order[0]

    def etxt(t):
        d = ed_.get(t)
        if d is None:
            return '실적 추정 자료 없음'
        return f"+1y 추정 30일 상향 {d[1]}·하향 {d[2]}({'상향' if d[0] > 0 else '하향' if d[0] < 0 else '보합'})"

    rk = sorted(liq, key=lambda t: -(info[t]['ex4'] if info[t]['ex4'] is not None else -1e9))
    L = dict(info[lead])
    L['why'] = (f"{etxt(lead)} · 4주 초과 {fmt(L['ex4'], 1, '%p')}(업종 {len(liq)}곳 중 {rk.index(lead) + 1}위) · "
                f"시총 {('모름' if L['mcap'] is None else format(L['mcap'], ',.0f') + '0억 달러')}")
    if note:
        L['why'] += f' · {note}'

    rival = None
    rest = [t for t in pool if t != lead] or [t for t in liq if t != lead]
    if rest:
        mcs = [info[t]['mcap'] for t in liq if info[t]['mcap'] is not None]
        mmed = st.median(mcs) if mcs else 0
        lx, ld = info[lead]['ex4'], ed_.get(lead)

        def opp(t):
            x, d = info[t]['ex4'], ed_.get(t)
            px_opp = lx is not None and x is not None and (lx > 0) != (x > 0)
            e_opp = ld is not None and d is not None and ld[0] * d[0] < 0
            return px_opp, e_opp
        big_opp = [t for t in rest if (info[t]['mcap'] or 0) >= mmed and any(opp(t))]
        if big_opp:
            rv = sorted(big_opp, key=lambda t: (-(info[t]['mcap'] or 0), t))[0]
            po, eo = opp(rv)
            kind = '반대 방향인 큰 회사(' + '·'.join(x for x, y in (('주가', po), ('실적', eo)) if y) + ')'
        else:
            rv = [t for t in order if t != lead][0] if len(order) > 1 else rest[0]
            kind = '같은 업종 2위'
        R = dict(info[rv])
        R['why'] = (f"{kind} · {etxt(rv)} · 4주 초과 {fmt(R['ex4'], 1, '%p')} · "
                    f"시총 {('모름' if R['mcap'] is None else format(R['mcap'], ',.0f') + '0억 달러')}")
        rival = R
    return dict(lead=L, rival=rival)


# ─────────────────────────────── 기록 장부
def read_log(path):
    out = []
    try:
        with open(path) as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    out.append(json.loads(ln))
    except FileNotFoundError:
        pass
    return out


def perf_since(I, members, d0, d1):
    """d0 종가 → d1 종가, 같은 가중 바구니 수익 − SPY 수익(%p)"""
    T = I.spy['t']
    if d0 not in T or d1 not in T:
        return None
    i0, i1 = T.index(d0), T.index(d1)
    off = len(T) - 1
    rs = []
    for t in members:
        ch = I.px.get(t)
        if not ch or ch['t'][-1] != T[-1]:
            continue
        c = ch['c']
        j0, j1 = len(c) - 1 - (off - i0), len(c) - 1 - (off - i1)
        if j0 >= 0 and c[j0] and c[j1]:
            rs.append(c[j1] / c[j0] - 1)
    if not rs:
        return None
    s = I.spy['c'][i1] / I.spy['c'][i0] - 1
    return round((sum(rs) / len(rs) - s) * 100, 2)


def build_log(I, log, ed, res):
    ed_d = dt.date.fromisoformat(ed)
    prev_ed = (ed_d - dt.timedelta(days=7)).isoformat()
    lines = [x for x in log if x.get('ed') != ed and x.get('ed', '') < ed]
    prev = next((x for x in reversed(lines) if x.get('ed') == prev_ed), None)
    pmap = {c['sub']: c for c in (prev or {}).get('track', [])}
    # 지금까지 한 번이라도 든 업종의 첫 기록(처음 든 날·그때 종목)
    first = {}
    for x in lines:
        for c in x.get('track', []):
            if c['sub'] not in first and c.get('entry'):
                first[c['sub']] = c['entry']
    rows = res['rows']
    now_c = [g for g in res['order'] if rows[g]['state'] in CAND]
    track_subs = list(now_c)
    for g, e in sorted(first.items()):
        if g not in track_subs and (ed_d - dt.date.fromisoformat(e['ed'])).days <= 84 + 6:
            track_subs.append(g)
    track = []
    for g in track_subs:
        r = rows.get(g, {})
        st_now = r.get('state', '제외: ' + r.get('excluded', '업종 없음'))
        is_c = st_now in CAND
        pc = pmap.get(g)
        e = first.get(g) or dict(ed=ed, asof=res['asof'], state=st_now, members=r.get('members', []))
        weeks_in = (pc['weeks_in'] + 1 if pc and pc.get('weeks_in') and pc.get('is_cand') and is_c else (1 if is_c else 0))
        since = (ed_d - dt.date.fromisoformat(e['ed'])).days // 7
        if is_c and g not in first:
            label = '신규 발견'
        elif is_c and weeks_in == 1:
            label = '재진입'
        elif is_c:
            label = f'지속 확인({weeks_in}주 연속 — 4주 수익률 겹침, 독립 검증 아님)'
        else:
            label = f'후보 밖({st_now})'
        hist = list((pc or {}).get('history', []))[-11:] + [[ed, st_now]]
        cps = {}
        old = (pc or {}).get('checkpoints', {})
        for key, days, name in CHECKS:
            due = (dt.date.fromisoformat(e['ed']) + dt.timedelta(days=days)).isoformat()
            if old.get(key, {}).get('result') is not None:
                cps[key] = old[key]
                continue
            res_v = None
            if ed >= due:
                if key == 'w2':
                    res_v = '지속' if st_now in CAND + ('확립된 주도',) else f'이탈({st_now})'
                elif key == 'w4':
                    ok = st_now in CAND + ('확립된 주도',) and (r.get('earn') or {}).get('verdict') == '개선'
                    res_v = '통과' if ok else f'실패({st_now}, 실적 {(r.get("earn") or {}).get("verdict", "모름")})'
                elif key == 'w8':
                    pf = perf_since(I, e.get('members', []), e['asof'], res['asof'])
                    res_v = None if pf is None else dict(excess_pct=pf, since=e['asof'], to=res['asof'])
                elif key == 'w12':
                    res_v = '주도' if st_now == '확립된 주도' or r.get('lead_top') else f'아님({st_now})'
            cps[key] = dict(name=name, due=due, result=res_v)
        c = dict(sub=g, sub_ko=I.gko.get(g, g), state=st_now, is_cand=is_c, card=(r.get('picked') or {}).get('card'), label=label,
                 first_seen=e['ed'], weeks_in=weeks_in, weeks_since_first=since, history=hist, checkpoints=cps)
        if g not in first:
            c['entry'] = e
        track.append(c)
    line = dict(ed=ed, asof=res['asof'], code=None, track=track)
    return lines, line


# ─────────────────────────────── 실행
def main():
    ap = argparse.ArgumentParser(description='석코노미 다음 대장 2판 — 상태 넷(잠재·초기·확립·경계)')
    ap.add_argument('--px', default=P('chart', 'data', 't'))
    ap.add_argument('--univ', default=P('chart', 'db', 'universe.json'))
    ap.add_argument('--gics', default=P('chart', 'db', 'sp500.csv'))
    ap.add_argument('--gics-ko', default=P('chart', 'db', 'subind_ko.json'))
    ap.add_argument('--prof', default=P('core', 'data', 'companies', 'us_profile.json'))
    ap.add_argument('--est', default=P('core', 'data', 'yf_est.json'))
    ap.add_argument('--est2', default=P('core', 'data', 'yf_est_sp500.json'))
    ap.add_argument('--etf', default=P('core', 'etf', 'board.json'))
    ap.add_argument('--lead', default=P('core', 'brief', 'lead', 'latest.json'))
    ap.add_argument('--ledger', default='/home/user/seoks-ledger')
    ap.add_argument('--f13', default=None, help='guru13f stats.json(기본: <ledger>/snap/guru13f/data/stats.json) — 표시만')
    ap.add_argument('--min-dv', type=float, default=20e6)
    ap.add_argument('--min-mcap', type=float, default=5, help='대표 후보 시총 하한(10억 달러)')
    ap.add_argument('--lag', type=int, default=0, help='끝에서 N거래일 잘라 과거 시점으로(0이 아니면 기록 안 함)')
    ap.add_argument('--ed', default=None, help='판 날짜(기본: 기준일 다음 토요일)')
    ap.add_argument('--out-dir', default=P('core', 'seokonomy', 'next'))
    ap.add_argument('--dry', action='store_true', help='파일 안 씀')
    ap.add_argument('--top', type=int, default=6)
    ap.add_argument('--allow-stale-est', action='store_true', help=f'yf_est.json이 {EST_MAX_AGE}일 넘게 묵어도 돌림(기본은 멈춤)')
    a = ap.parse_args()
    if a.f13 is None:
        a.f13 = os.path.join(a.ledger, 'snap', 'guru13f', 'data', 'stats.json')

    I = Inputs(a)
    now = evaluate(I, a.lag, a.min_dv, a.min_mcap)
    prev = evaluate(I, a.lag + WEEK, a.min_dv, a.min_mcap)
    asof = now['asof']
    ad = dt.date.fromisoformat(asof)
    ed = a.ed or (ad + dt.timedelta(days=(5 - ad.weekday()) % 7)).isoformat()   # 기준일 뒤 첫 토요일(발행 주의 판 날짜)

    rows = now['rows']
    for g, r in rows.items():
        pr = prev['rows'].get(g, {})
        r['prev_rank'] = pr.get('rank')
        r['prev_state'] = pr.get('state', None if not pr else '제외: ' + pr.get('excluded', ''))

    # 카드 고르기(상태 우선, 최대 3장): ① 초기 주도 1위 ② 잠재 후보 1위 ③ 남은 잠재·초기 중 순위 높은 것.
    # 잠재·초기가 모자라면 빈 채로 둔다 — 확립·경계·가격만은 카드가 아니라 줄로만.
    cards = []
    ini = [g for g in now['order'] if rows[g]['state'] == '초기 주도']
    pot = [g for g in now['order'] if rows[g]['state'] == '잠재 후보']
    if ini:
        cards.append((ini[0], '① 초기 주도 1위'))
    if pot:
        cards.append((pot[0], '② 잠재 후보 1위'))
    rest = [g for g in now['order'] if rows[g]['state'] in CAND and g not in {c for c, _ in cards}]
    if rest:
        cards.append((rest[0], '③ 남은 잠재·초기 중 순위 1위'))
    slot = {g: (i, w) for i, (g, w) in enumerate(cards, 1)}
    for g in now['order']:
        r = rows[g]
        if g in slot:
            i, w = slot[g]
            r['picked'] = dict(card=i, why=f"카드 {i} — {w}(전체 {r['rank']}위)")
        elif r['state'] in CAND:
            r['picked'] = dict(card=None, why='잠재·초기지만 카드 3장이 다 참 — 줄로만')
        else:
            r['picked'] = dict(card=None, why=f"{r['state']} — 카드 대상 아님(줄로만)")

    code = dict(path=rel(__file__), sha256=sha(__file__), rule=RULE_V)
    states = {s: [rows[g]['sub_ko'] for g in now['order'] if rows[g]['state'] == s] for s in ORDER}
    excl = {}
    for g, r in rows.items():
        if 'excluded' in r:
            k = r['excluded'].split('(')[0]
            excl[k] = excl.get(k, 0) + 1

    def clean(r):
        r = dict(r)
        r.pop('members', None)
        return r
    table = [clean(rows[g]) for g in now['order']] + [clean(rows[g]) for g in sorted(rows) if 'excluded' in rows[g]]
    out = dict(
        v=2, ed=ed, asof=asof, lag=a.lag, prev_asof=prev['asof'], code=code,
        rules=dict(
            price='4주(20거래일) SPY 대비 초과수익 종목 중앙값. 강 = 중앙값>0 그리고 시장보다 오른 종목 ≥50%. '
                  f'강 연속 주수는 5거래일 간격으로 {LOOKBACK_W}주 전까지 되짚음({LOOKBACK_W + 1}이면 그 이상). 종목은 이번 주 거래대금 충족 종목으로 고정',
            earn=f'{FY} EPS 추정 30일 순상향 기업 비율 (상향−하향)/추정 있는 수. 개선 >0·악화 <0(표본 ≥{MIN_EST}), 표본 부족 = 모름',
            spread='시장보다 오른 종목 비율 + 4주 초과 1위 종목을 뺀 중앙값',
            aux='거래대금 배수·국내 액티브 ETF 매매는 설명만, 13F는 표시만(45일 늦음)',
            states='잠재(가격 약·실적 개선) · 초기(강 1~4주·개선) · 확립(강 5주↑·개선 또는 대장 판 상위) · 경계(강·악화) · 가격만(실적 모름) · 해당 없음',
            order='상태 → (가격만은 강해짐·강 지속·약) → 순상향 비율↓(모름 뒤) → 최대 종목 뺀 중앙값↓ → 4주 초과 중앙값↓ → 업종 영문 이름',
            exclude='세 축 업종(반도체 둘) · 세 축 종목(보안 15·AI 빅테크 8)은 업종 안에서 뺌 · 2천만 달러↑ 거래대금 종목 3곳 미만',
            prev=f'지난주 = 끝에서 {a.lag + WEEK}거래일 자른 같은 계산. 실적·ETF는 과거 사본이 없어 이번 주 값 재사용'
                 + ('' if prev['lead_known'] else ', 그 날짜 대장 판 기록 없음 — 대장 판 덮어쓰기 안 함'),
            overlap='4주 수익률은 주마다 3/4 겹침 — 연속 주는 독립 검증이 아님. 판가름은 4주 재검증·8주 성과·12주 주도 여부'),
        inputs=I.rec, missing_inputs=[dict(path=p, why=w) for p, w in MISSING],
        counts=dict(industries=len(rows), scored=len(now['order']), excluded=excl,
                    states={s: len(v) for s, v in states.items()}),
        lead_board_known=now['lead_known'],
        cards=[dict(card=i, sub=g, sub_ko=rows[g]['sub_ko'], state=rows[g]['state'], rank=rows[g]['rank'], rule=w)
               for i, (g, w) in enumerate(cards, 1)],
        card_rule='상태 우선 최대 3장: ① 초기 주도 1위 ② 잠재 후보 1위 ③ 남은 잠재·초기 중 순위 1위. 모자라면 빈 채로(확립·경계·가격만은 줄로만)',
        states=states, table=table)

    log_path = os.path.join(a.out_dir, 'log.jsonl')
    log = read_log(log_path)
    lines, line = build_log(I, log, ed, now)
    line['code'] = code['sha256']
    out['track'] = line['track']

    if not a.dry and a.lag == 0:
        os.makedirs(a.out_dir, exist_ok=True)
        op = os.path.join(a.out_dir, f'{ed}.json')
        with open(op, 'w') as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
            f.write('\n')
        later = [x for x in log if x.get('ed', '') > ed]
        with open(log_path, 'w') as f:
            for x in lines + [line] + later:
                f.write(json.dumps(x, ensure_ascii=False, sort_keys=False) + '\n')
        print(f'썼음: {rel(op)} · {rel(log_path)}')

    # 표
    print(f"기준 {asof}(판 {ed}) · 지난주 대조 {prev['asof']} · 업종 {len(rows)} · 판정 {len(now['order'])} · 제외 {excl}")
    if MISSING:
        print('읽지 못한 입력:', ', '.join(f'{x}({y})' for x, y in MISSING))
    print('상태별 수:', ' · '.join(f'{s} {len(v)}' for s, v in states.items()))
    print('| 순위(지난주) | 업종 | 상태 | 4주 초과 중앙값 | 강 연속 | 오른 비율 | 1위 뺀 중앙값 | 실적 순상향(표본) | 거래대금 | 깃발 | 대표 · 경쟁 |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    shown = {}
    for g in now['order']:
        r = rows[g]
        s = r['state']
        if shown.get(s, 0) >= a.top:
            continue
        shown[s] = shown.get(s, 0) + 1
        fl = ' '.join(x for x, y in (('AI곁', r['flags']['ai_link']), ('방어', r['flags']['defensive']),
                                    ('한종목', r['spread']['one_stock'])) if y) or '–'
        pk = r['picks']
        rv = pk['rival']['t'] if pk['rival'] else '–'
        print(f"| {r['rank']}({r['prev_rank'] or '–'}) | {r['sub_ko']} | {s}{'·' + r['state_sub'] if r['state_sub'] else ''} | "
              f"{fmt(r['price']['ex4_med'], 1, '%p')} | {r['price']['strong_weeks']}주 | {r['spread']['beat_pct']:.0f}% | "
              f"{fmt(r['spread']['ex4_med_wo_top'], 1, '%p')} | {fmt(r['earn']['net_ratio'], 2)}({r['earn']['n_est']}) | "
              f"×{(r['aux']['dv_ratio'] or 0):.2f} | {fl} | {pk['lead']['t']} · {rv} |")
    print('카드:', ' · '.join(f"{i}. {rows[g]['sub_ko']}({rows[g]['state']}, {w})" for i, (g, w) in enumerate(cards, 1)) or '없음')
    if line['track']:
        print('후보 장부:', ' · '.join(f"{c['sub_ko']}({c['label']}, 처음 {c['first_seen']})" for c in line['track']))
    else:
        print('후보 장부: 이번 주 잠재·초기 후보 없음')


if __name__ == '__main__':
    main()
