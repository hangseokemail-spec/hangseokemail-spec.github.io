#!/usr/bin/env python3
"""실적 레이더 — 공시에서 꼭 챙길 숫자(WATCH_NUMBERS.md) 메모·전달 (O-hq-실적레이더-2판, B 일감 20261208-2225, 12/9).

순서는 코드 → API → 세션. 숫자는 모두 코드가 만든다(XBRL·표·정규식). API는 '어느 문장인가'만 고르고, 숫자는 그 문장에서 코드가 읽는다.
  ① 코드  sec_numbers.py(companyfacts·공동 풀) — 성장·마진·잉여현금흐름·주식보상·재고일수·매출채권일수·RPO·이연매출
          sec_ixbrl.py(10-Q·10-K 인라인 XBRL) — 부문·지역 매출·10% 고객·단기 RPO / 8-K 보도자료 표 — 10-Q 전 숫자
          보도자료 가이던스 정규식(매출 ±%, 범위, 총이익률) · 10-K 위험 요인(Item 1A) 작년 대비 새·바뀐 문단 찾기
  ② API   claude_api.py, bucket 'report_card'(work·batch — 12/9 전략실 자문 답: 뽑기는 report_card, earnings는 방향 분류 해석만; 문장 고르기는 배치 먼저), 'work' 등급 — 보도자료에서 가이던스·ARR·순증 ARR·순매출유지율·큰 고객 수 문장 고르기
          (원문 위치 R번호와 함께 → 코드가 원문 대조, 통과한 문장에서만 숫자를 읽음) · 새 위험 문단 한 줄 요약(비공개 메모에만)
  ③ 문턱(코드) 성장 방향 바뀜 · 총이익률·영업이익률 ±1%p · 가이던스 중간값이 직전보다 낮음 · 재고일수 +10일 · RPO−매출 격차 부호 바뀜
          · 위험 요인 새 문단 → '눈에 띈 것' 최대 3개
쓰는 곳
  비공개 seoks-ledger  radar/memo/<티커>.jsonl(분기마다 한 줄, 같은 접수번호는 한 번) · 시험은 radar/memo/test/
                       radar/memo/_front/<KST 날짜>.json(보유·관심 종목이면 다음 날 브리프 Front 재료) · radar/memo/_week/<ISO 주>.jsonl(일요일 모음)
  공개 허브            core/radar/watch/notable.json — 회사마다 '이번 공시에서 눈에 띈 것' 1~3줄(공시 숫자만, 보유·관심 표시 없음)
                       core/radar/api/runs/<YYYY-MM>/…-watch-<티커>-<달러>.json(비용만)
보유·관심 종목은 서버에서 seoks-ledger wealth/weights/latest.json(+ thesis/beliefs.json 안 티커)을 읽어서만 가린다 — 목록을 어디에도 쓰지 않는다.

  python3 core/radar/watch_numbers.py --ledger <seoks-ledger> --auto                         # 서버: 새 실적 8-K·10-Q·10-K가 나온 레이더 회사만
  python3 core/radar/watch_numbers.py --ledger <seoks-ledger> --only MU,NVDA,CRWD --test \\
          --result-md core/b/results/20261210/레이더-주목숫자.md                     # 지난 분기 시험(표를 결과 파일에)
  python3 core/radar/watch_numbers.py --only MU,NVDA,CRWD --test --no-api --work _w          # 키 없이 코드 몫만
"""
import argparse, datetime as dt, difflib, glob, hashlib, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'tools'))
import sec_numbers as SN
import sec_ixbrl as SX
from sec_docs import to_text
from qa_check import norm
try:
    from review_plan import done_for
except Exception:  # 검토 일감 틀이 없어도 본 작업은 돈다
    def done_for(*a, **k):
        return None

try:
    import claude_api as CA
except Exception:  # 시험 환경
    CA = None

KST = dt.timezone(dt.timedelta(hours=9))
UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'
BUCKET = 'report_card'  # 12/9 전략실 자문 답 — 문장 뽑기는 report_card 칸
BUCKET_PICK = BUCKET   # 문장 고르기는 배치(반값) 먼저
BATCH_WAIT = 3600        # 배치 최대 기다림(초) — 넘으면 바로 부름으로
RUNS = os.path.join(HUB, 'core', 'radar', 'api', 'runs')
NOTABLE = os.path.join(HUB, 'core', 'radar', 'watch', 'notable.json')
MAX_USD_RUN = 3.0        # 한 실행 상한(일감 상한 3달러)
CALL = None              # 시험이 가짜로 바꿔 끼운다(None이면 CA.call)

# ───────────────────────── 작은 도구 ─────────────────────────


def jl(p, dflt=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return dflt


def jsave(p, obj):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    tmp = p + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def now():
    return dt.datetime.now(KST)


def dd(s):
    return dt.date.fromisoformat(s[:10])


class Sec:
    """SEC 받기(초당 4회 아래) + 작업 폴더 캐시. 원문은 작업 폴더에만(공개 허브에 안 올림)."""

    def __init__(self, work):
        self.work = work
        os.makedirs(work, exist_ok=True)

    def get(self, url, raw=False, cache=True):
        fn = os.path.join(self.work, 'sec', hashlib.sha1(url.encode()).hexdigest()[:16] + ('.bin' if raw else '.json'))
        if cache and os.path.exists(fn):
            b = open(fn, 'rb').read()
        else:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                b = r.read()
            time.sleep(0.25)
            if cache:
                os.makedirs(os.path.dirname(fn), exist_ok=True)
                open(fn, 'wb').write(b)
        return b if raw else json.loads(b)

    def filings(self, cik):
        sub = self.get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json', cache=False)['filings']['recent']
        out = []
        for f, fd, a, it, p, rd in zip(sub['form'], sub['filingDate'], sub['accessionNumber'], sub.get('items') or [''] * len(sub['form']),
                                       sub['primaryDocument'], sub.get('reportDate') or [''] * len(sub['form'])):
            if f in ('10-Q', '10-K') or (f == '8-K' and '2.02' in (it or '')):
                out.append({'form': f, 'filed': fd, 'accn': a, 'prim': p, 'period': rd,
                            'base': f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{a.replace("-", "")}'})
        return out

    def doc(self, f):
        return self.get(f"{f['base']}/{f['prim']}", raw=True).decode('utf-8', 'ignore')

    def ex99(self, f):
        """실적 8-K의 보도자료(EX-99.1 — 본문 말고 첫 번째 htm 첨부)."""
        idx = self.get(f['base'] + '/index.json')['directory']['item']
        names = [it['name'] for it in idx if it['name'].lower().endswith(('.htm', '.html')) and it['name'] != f['prim']
                 and not it['name'].startswith(f['accn']) and 'index' not in it['name'] and not it['name'].startswith('R')]
        names.sort(key=lambda n: (0 if re.search(r'99[-_.]?1|ex991|pr', n.lower()) else 1, n))
        if not names:
            return None, None
        return self.get(f"{f['base']}/{names[0]}", raw=True).decode('utf-8', 'ignore'), f"{f['base']}/{names[0]}"


def ciks():
    """공통 종목 키(core/data/symbols.json)의 cik·axis."""
    out = {}
    for s in (jl(os.path.join(HUB, 'core', 'data', 'symbols.json'), {}) or {}).get('symbols') or []:
        if s.get('cik'):
            out[s['sym']] = {'cik': int(s['cik']), 'axis': s.get('axis') or []}
    return out


# ───────────────────────── 보도자료 문단 ─────────────────────────
def paras(text, maxlen=700):
    out = []
    for blk in re.split(r'\n+', text or ''):
        b = re.sub(r'\s+', ' ', blk).strip()
        while len(b) > maxlen:
            cut = b.rfind('. ', 0, maxlen)
            cut = cut + 1 if cut > maxlen // 3 else maxlen
            out.append(b[:cut].strip())
            b = b[cut:].strip()
        if len(b) > 2:
            out.append(b)
    return out


KEY = re.compile(r'expect|outlook|guidance|anticipat|forecast|annual recurring revenue|\bARR\b|net new|retention|customers? (with|that|spending|contribut)|'
                 r'subscription customers|remaining performance', re.I)


def press_units(html_text):
    """보도자료 → (문단 dict R1…, 표 줄 dict T1…). 표 줄은 칸을 ' | '로 이은 글."""
    txt = to_text(html_text.encode('utf-8'))
    R = {f'R{i}': p for i, p in enumerate(paras(txt), 1)}
    p = SX.IX()
    p.feed(html_text)
    T = {f'T{i}': ' | '.join(c) for i, c in enumerate(p.rows, 1) if len(c) >= 2}
    return R, T


# ───────────────────────── 가이던스(코드 정규식) ─────────────────────────
MONEY = r'\$\s?([\d,]+(?:\.\d+)?)\s*(billion|million|B|M)?'
UNIT = {'billion': 1e9, 'b': 1e9, 'million': 1e6, 'm': 1e6, None: 1.0, '': 1.0}


def money(v, u):
    return float(v.replace(',', '')) * UNIT[(u or '').lower()]


def guides_by_code(R, T):
    """→ [{metric, lo, hi, mid, unit, loc, quote, src:'code'}]. 매출(±%·±$·범위)·총이익률(±bp·범위)."""
    out = []
    units = list(R.items()) + list(T.items())
    for loc, tx in units:
        s = tx.replace('\xa0', ' ')
        if not re.search(r'expect|outlook|guidance|anticipat|range|±|plus or minus', s, re.I) and not loc.startswith('T'):
            continue
        # 매출 $X billion, plus or minus Y%
        m = re.search(r'revenue[^.]{0,80}?' + MONEY + r',?\s*plus or minus\s*([\d.]+)\s?%', s, re.I)
        if m:
            mid = money(m.group(1), m.group(2))
            p = float(m.group(3)) / 100
            out.append({'metric': 'revenue', 'lo': mid * (1 - p), 'hi': mid * (1 + p), 'mid': mid, 'unit': 'USD', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
        # 매출 범위 $X … to/and $Y
        m = re.search(r'revenue[^.]{0,120}?(?:range of|between|of)\s*' + MONEY + r'\s*(?:to|and|-|–)\s*' + MONEY, s, re.I)
        if m and not any(g['metric'] == 'revenue' and g['loc'] == loc for g in out):
            u = m.group(2) or m.group(4)
            lo, hi = money(m.group(1), u), money(m.group(3), m.group(4) or u)
            if 0 < lo <= hi:
                out.append({'metric': 'revenue', 'lo': lo, 'hi': hi, 'mid': (lo + hi) / 2, 'unit': 'USD', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
        # 표: Revenue | $12.50 billion ± $300 million
        m = re.search(r'^(?:total )?revenues? \|[^|]*?' + MONEY + r'\s*(?:±|\+/-)\s*' + MONEY, s, re.I)
        if m:
            mid = money(m.group(1), m.group(2))
            w = money(m.group(3), m.group(4))
            out.append({'metric': 'revenue', 'lo': mid - w, 'hi': mid + w, 'mid': mid, 'unit': 'USD', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
        # 표: Total revenue | $1,638.1 - $1,644.1 million | (한 해 값) — 첫 칸이 다음 분기
        m = re.search(r'^(?:total )?revenues? \|\s*' + MONEY + r'\s*(?:-|–|to)\s*' + MONEY, s, re.I)
        if m:
            u = m.group(2) or m.group(4)
            lo, hi = money(m.group(1), u), money(m.group(3), m.group(4) or u)
            if 0 < lo <= hi:
                out.append({'metric': 'revenue', 'lo': lo, 'hi': hi, 'mid': (lo + hi) / 2, 'unit': 'USD', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
        # 총이익률: 'gross margins are expected to be 73.5% and 74.0% …, plus or minus 50 basis points' (GAAP 먼저)
        m = re.search(r'gross margins? (?:is|are) expected to be ([\d.]+)%(?: and ([\d.]+)%)?[^.]{0,80}?plus or minus (\d+) basis points', s, re.I)
        if m:
            mid, w = float(m.group(1)), float(m.group(3)) / 100
            out.append({'metric': 'gross_margin', 'lo': mid - w, 'hi': mid + w, 'mid': mid, 'unit': '%', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
        m = re.search(r'^gross margin[^|]*\|[^|]*?([\d.]+)%\s*(?:±|\+/-)\s*([\d.]+)%', s, re.I)
        if m:
            mid, w = float(m.group(1)), float(m.group(2))
            out.append({'metric': 'gross_margin', 'lo': mid - w, 'hi': mid + w, 'mid': mid, 'unit': '%', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
    seen, uniq = set(), []
    for g in out:  # 같은 칸은 첫 것(GAAP 표가 보통 앞)
        if g['metric'] in seen:
            continue
        seen.add(g['metric'])
        uniq.append(g)
    return uniq


KPI_RX = [  # (칸, 정규식, 값 묶음 번호) — 이번 분기 값. 전망 문장(guidance)은 뺀다.
    ('arr', r'(?<!new )(?<!New )\b(?:ARR|[Aa]nnual [Rr]ecurring [Rr]evenue)(?: \(ARR\))?[^.$]{0,60}?(?:to|of|reach(?:es|ed)?|was)\s*' + MONEY, 1),
    ('net_new_arr', r'net new ARR (?:of |was |added )?' + MONEY, 1),
    ('net_new_arr', MONEY + r'[^.]{0,30}?(?:was|of) net new ARR', 1),
]


def kpis_by_code(R):
    out, seen = [], set()
    for loc, tx in R.items():
        if re.search(r'guidance|expect|outlook|calculated|defined as', tx, re.I):
            continue
        for k, rx, gi in KPI_RX:
            if k in seen:
                continue
            m = re.search(rx, tx, re.I)
            if m:
                v = money(m.group(gi), m.group(gi + 1))
                if v >= 1e6:
                    out.append({'metric': k, 'value': v, 'unit': 'USD', 'loc': loc, 'quote': m.group(0), 'src': 'code'})
                    seen.add(k)
    return out


# ───────────────────────── API: 문장 고르기 ─────────────────────────
SYS_PICK = """너는 실적 보도자료에서 '어느 문장에 그 숫자가 있는지'만 고르는 일꾼이다. 숫자를 쓰거나 계산하지 않는다.
아래 원문 조각(줄마다 [R번호] 문단, [T번호] 표 줄)에서 다음 항목이 적힌 곳을 고른다. 없으면 고르지 않는다.
- guide_revenue(다음 분기·다음 해 매출 전망) · guide_gross_margin(총이익률 전망) · guide_eps(주당순이익 전망) · guide_op_income(영업이익 전망)
- arr(연간 반복 매출 ARR) · net_new_arr(순증 ARR) · nrr(순매출유지율·달러 기준 유지율) · gross_retention(총 유지율) · large_customers(큰 고객 수)
- other_kpi(회사가 '핵심 지표'라고 내놓은 다른 숫자 — 이름을 영어로 짧게)
quote: 그 자리 원문에 글자 그대로 있는 구절(숫자를 포함, 5~45단어). 고치거나 줄임표로 잇지 않는다. 표 줄이면 줄 글 일부 그대로.
period: 원문이 말하는 기간(예 'Q4 FY2027', 'fiscal 2027'), 모르면 "".
출력은 JSON 하나만: {"items":[{"metric":"guide_revenue","period":"","quote":"...","loc":"R12"}]}"""

SYS_RISK = """너는 연차 보고서(10-K) '위험 요인'에서 올해 새로 생기거나 크게 바뀐 문단을 한국어 한 줄로 요약한다.
문단마다 무엇이 새 위험인지 한 문장(한다체, 60자 안팎). 원문에 없는 숫자를 만들지 않는다. 회사 이름은 한국어로.
출력은 JSON 하나만: {"items":[{"i":1,"ko":"..."}]}"""


def _call(meter, label, system, blocks, max_tokens, bucket=BUCKET):
    fn = CALL or (CA.call if CA else None)
    if fn is None:
        raise RuntimeError('claude_api 없음')
    return fn(meter, label, 'work', [system], blocks, max_tokens=max_tokens, bucket=bucket)


def _pick_call(meter, label, system, blocks, max_tokens):
    """뽑기 칸(report_card): 배치(반값)로 먼저, 실패·시간 넘김이면 같은 칸으로 바로 부름."""
    if CALL is None and CA and hasattr(CA, 'batch'):
        try:
            out = CA.batch(meter, [('pick', label, 'work', [system], blocks, max_tokens)], max_wait=BATCH_WAIT, bucket=BUCKET_PICK)
            if out.get('pick'):
                return out['pick']
        except Exception as e:
            if type(e).__name__ == 'BudgetStop':
                raise
    return _call(meter, label, system, blocks, max_tokens, bucket=BUCKET_PICK)


def verify_pick(item, units, allnorm):
    """원문 대조(코드): 고른 구절이 그 자리(또는 다른 자리)에 글자 그대로 있어야 통과. → (ok, loc, why)."""
    q = (item.get('quote') or '').strip()
    if not q or '...' in q or '…' in q:
        return False, None, '빈 구절·줄임표'
    n = norm(q)
    if len(n) < 8:
        return False, None, '너무 짧음'
    loc = item.get('loc')
    if loc in units and n in norm(units[loc]):
        return True, loc, ''
    if n in allnorm:
        for k, tx in units.items():
            if n in norm(tx):
                return True, k, 'loc 고침'
    return False, None, '원문에 없음'


NUMS = re.compile(r'(\$)?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(billion|million|thousand|B|M|K)?\s*(%|percent|basis points)?', re.I)


def numbers_in(q):
    """구절 속 숫자(코드가 읽음) → [{v, kind: usd|pct|count}]. 연도(2020~2035)·분기 번호는 뺌."""
    out = []
    for m in NUMS.finditer(q or ''):
        dollar, raw, unit, pct = m.groups()
        v = float(raw.replace(',', ''))
        if not dollar and not unit and not pct and (2000 <= v <= 2035 or v < 10 and re.search(r'\b(q|quarter|fiscal)\s*$', q[:m.start()], re.I)):
            continue
        if pct:
            out.append({'v': v / 100 if 'basis' in pct.lower() else v, 'kind': 'pct' if 'basis' not in pct.lower() else 'pp'})
        elif dollar or unit:
            out.append({'v': v * {'billion': 1e9, 'b': 1e9, 'million': 1e6, 'm': 1e6, 'thousand': 1e3, 'k': 1e3}.get((unit or '').lower(), 1), 'kind': 'usd'})
        else:
            out.append({'v': v, 'kind': 'count'})
    return out


def read_pick(item):
    """확인된 구절에서 숫자 칸을 코드로 만든다. 범위면 lo·hi·mid."""
    ns = numbers_in(item['quote'])
    met = item['metric']
    want = 'pct' if met in ('guide_gross_margin', 'nrr', 'gross_retention') else ('count' if met == 'large_customers' else 'usd')
    vs = [x['v'] for x in ns if x['kind'] == want]
    if met == 'guide_eps':
        vs = [x['v'] for x in ns if x['kind'] == 'usd' and x['v'] < 1000]
    if not vs:
        return None
    r = dict(item)
    pm = re.search(r'plus or minus|±|\+/-', item['quote'], re.I)
    if met.startswith('guide_') and pm and want == 'usd' and len(vs) >= 1:
        pct = [x['v'] for x in ns if x['kind'] == 'pct']
        w = vs[0] * pct[0] / 100 if pct else (vs[1] if len(vs) > 1 else 0)
        r.update(lo=vs[0] - w, hi=vs[0] + w, mid=vs[0])
    elif met.startswith('guide_') and len(vs) >= 2 and re.search(r'\b(to|and|between|range|-|–)\b', item['quote'], re.I) and vs[0] <= vs[1]:
        r.update(lo=vs[0], hi=vs[1], mid=(vs[0] + vs[1]) / 2)
    else:
        r['value'] = vs[0]
    r['unit'] = {'usd': 'USD', 'pct': '%', 'count': '개'}[want]
    return r


def api_picks(R, T, meter, log=print):
    """키워드 있는 조각만 보내 문장을 고르게 하고, 원문 대조를 통과한 것만 숫자로 읽는다."""
    units = {k: v for k, v in list(R.items()) + list(T.items()) if KEY.search(v)}
    if not units:
        return [], {'sent': 0}
    keys = list(units)[:60]
    bundle = '\n'.join(f'[{k}] {units[k][:700]}' for k in keys)
    raw = _pick_call(meter, '보도자료 문장 고르기', SYS_PICK, [(bundle, True), '위 원문에서 항목 자리를 JSON으로.'], 3000)
    got = (CA.parse_json(raw) if CA else json.loads(raw)) or {}
    allu = dict(list(R.items()) + list(T.items()))
    allnorm = norm('\n'.join(allu.values()))
    ok, bad = [], []
    for it in got.get('items') or []:
        good, loc, why = verify_pick(it, allu, allnorm)
        if not good:
            bad.append({'metric': it.get('metric'), 'why': why})
            continue
        it['loc'] = loc
        r = read_pick(it)
        if r:
            r['src'] = 'api+code'
            ok.append(r)
        else:
            bad.append({'metric': it.get('metric'), 'why': '구절에 숫자 없음'})
    return ok, {'sent': len(keys), 'picked': len(got.get('items') or []), 'passed': len(ok), 'dropped': bad}


# ───────────────────────── 10-K 위험 요인(Item 1A) ─────────────────────────
def item1a(html_text):
    """10-K 본문 → Item 1A 문단 목록(목차를 피하려고 가장 긴 구간)."""
    t = to_text(html_text.encode('utf-8'))
    best = ''
    # 제목 줄만(본문 속 'see Item 1A. Risk Factors' 같은 참조는 줄 가운데라 빠짐)
    for m in re.finditer(r'(?im)^\s*(?:part i[,.]?\s*)?item\s*1a\.?\s*[\-–—:.]?\s*risk factors\.?\s*$', t):
        rest = t[m.end():]
        e = re.search(r'(?im)^\s*item\s*(1b|1c|2)\.?\s*[\-–—:.]?\s*(unresolved|cybersecurity|properties)', rest)
        seg = rest[:e.start()] if e else rest[:400000]
        if len(seg) > len(best):
            best = seg
    ps = [re.sub(r'\s+', ' ', p).strip() for p in best.split('\n')]
    return [p for p in ps if len(p) >= 160]


def _shingles(s, k=5):
    w = re.findall(r'[a-z0-9]+', s.lower())
    return {' '.join(w[i:i + k]) for i in range(max(1, len(w) - k + 1))}


def risk_diff(new_ps, old_ps):
    """올해 문단마다 작년 문단 중 가장 닮은 것(5단어 조각 겹침) → new(<0.25) · changed(0.25~0.6) · same."""
    olds = [_shingles(p) for p in old_ps]
    res = []
    for i, p in enumerate(new_ps):
        s = _shingles(p)
        best = 0.0
        for o in olds:
            if not o:
                continue
            j = len(s & o) / max(1, len(s | o))
            if j > best:
                best = j
                if best > 0.9:
                    break
        res.append({'i': i, 'sim': round(best, 2), 'kind': 'new' if best < 0.25 else ('changed' if best < 0.6 else 'same'), 'chars': len(p)})
    return res


def risk_summaries(paras_sel, meter):
    blk = '\n\n'.join(f'[{i}] {p[:1500]}' for i, p in enumerate(paras_sel, 1))
    raw = _call(meter, '위험 요인 새 문단', SYS_RISK, [blk], 2000)
    got = (CA.parse_json(raw) if CA else json.loads(raw)) or {}
    return [x for x in got.get('items') or [] if isinstance(x, dict) and x.get('ko')]


# ───────────────────────── 문턱(코드) ─────────────────────────
def eok(v):
    """달러 → '1,234억 달러'(1억 미만은 '만 달러')."""
    if v is None:
        return '–'
    if abs(v) >= 1e8:
        return f'{v / 1e8:,.0f}억 달러'
    return f'{v / 1e4:,.0f}만 달러'


def pp(v):
    return f'{abs(v):.1f}%p'


def thresholds(cur, prev, prev2, guide, prev_guide, risk, tk):
    """→ 넘은 문턱 [{code, rank, ko(공개 한 줄), detail}] — 순위 낮을수록 먼저. 최대 3개를 고른다."""
    hits = []
    y, yp = cur.get('revenue_yoy_pct'), (prev or {}).get('revenue_yoy_pct')
    yp2 = (prev2 or {}).get('revenue_yoy_pct')
    if None not in (y, yp, yp2):
        a, b = y - yp, yp - yp2
        if abs(a) >= 1 and abs(b) >= 1 and (a > 0) != (b > 0):
            ko = (f'매출 성장이 다시 빨라졌다. 1년 전보다 {y:.1f}% 늘어 지난 분기({yp:.1f}%)보다 {pp(a)} 높다.' if a > 0 else
                  f'매출 성장이 느려지기 시작했다. 1년 전보다 {y:.1f}% 늘었지만 지난 분기({yp:.1f}%)보다 {pp(a)} 낮다.')
            hits.append({'code': 'growth_turn', 'rank': 2, 'ko': ko, 'detail': {'yoy': y, 'yoy_prev': yp, 'yoy_prev2': yp2}})
    mg = []
    for k, nm in (('gross_margin', '매출총이익률'), ('op_margin', '영업이익률')):
        bp, v = cur.get(f'{k}_qoq_bp'), cur.get(f'{k}_pct')
        if bp is not None and v is not None and abs(bp) >= 100:
            mg.append((abs(bp), k, nm, bp, v, (prev or {}).get(f'{k}_pct')))
    if mg:
        mg.sort(reverse=True)
        _, k, nm, bp, v, pv = mg[0]
        up = lambda b: '올랐' if b > 0 else '내렸'
        f1 = lambda x: f'{x + 0.0:.1f}'.replace('-0.0', '0.0')
        head = f'{nm}이 지난 분기 {f1(pv)}%에서 {f1(v)}%로 {pp(bp / 100)} {up(bp)}' if pv is not None else f'{nm}이 {f1(v)}%로 지난 분기보다 {pp(bp / 100)} {up(bp)}'
        if len(mg) > 1:
            b2 = mg[1][3]
            ko = f'{head}고, {mg[1][2]}{"도" if (b2 > 0) == (bp > 0) else "은"} {pp(b2 / 100)} {up(b2)}다.'
        else:
            ko = head + '다.'
        hits.append({'code': 'margin_move', 'rank': 3, 'ko': ko, 'detail': {m[1]: m[3] for m in mg}})
    g = next((x for x in guide if x.get('metric') in ('revenue', 'guide_revenue') and x.get('mid')), None)
    pg = next((x for x in (prev_guide or []) if x.get('metric') in ('revenue', 'guide_revenue') and x.get('mid')), None)
    if g and pg and g['mid'] < pg['mid']:
        hits.append({'code': 'guide_lower', 'rank': 1, 'ko': f'다음 분기 매출 전망 중간값({eok(g["mid"])})이 지난번 전망({eok(pg["mid"])})보다 낮다.',
                     'detail': {'mid': g['mid'], 'prev_mid': pg['mid']}})
    elif g and cur.get('revenue') and g['mid'] < cur['revenue']:
        hits.append({'code': 'guide_lower', 'rank': 1, 'ko': f'회사는 다음 분기 매출이 이번 분기({eok(cur["revenue"])})보다 적은 {eok(g["mid"])} 안팎일 것으로 전망했다.',
                     'detail': {'mid': g['mid'], 'actual': cur['revenue']}})
    dio, ddays = cur.get('dio'), cur.get('dio_qoq_days')
    if ddays is not None and ddays >= 10:
        hits.append({'code': 'inventory_days', 'rank': 4, 'ko': f'재고가 팔리는 데 걸리는 기간(재고일수)이 {dio:.0f}일로 지난 분기보다 {ddays:.0f}일 늘었다.',
                     'detail': {'dio': dio, 'chg': ddays}})
    gap, pgap = cur.get('rpo_gap_pp'), (prev or {}).get('rpo_gap_pp')
    if gap is not None and pgap is not None and gap != 0 and pgap != 0 and (gap > 0) != (pgap > 0):
        ry, rv = cur.get('rpo_yoy_pct'), cur.get('revenue_yoy_pct')
        ko = (f'계약은 했지만 아직 매출로 잡히지 않은 금액(RPO)의 증가율이 다시 매출 증가율을 앞질렀다. 1년 전 대비 RPO는 {ry:+.0f}%, 매출은 {rv:+.0f}%다.' if gap > 0 else
              f'계약은 했지만 아직 매출로 잡히지 않은 금액(RPO)의 증가율이 매출 증가율을 밑돌기 시작했다. 1년 전 대비 RPO는 {ry:+.0f}%, 매출은 {rv:+.0f}%다.')
        hits.append({'code': 'rpo_gap_flip', 'rank': 5, 'ko': ko, 'detail': {'gap': gap, 'prev_gap': pgap}})
    if risk and risk.get('new'):
        hits.append({'code': 'risk_new', 'rank': 6, 'ko': f'연차 보고서(10-K)의 위험 요인에 작년에 없던 문단이 {risk["new"]}개 생겼다.',
                     'detail': {'new': risk['new'], 'changed': risk.get('changed')}})
    hits.sort(key=lambda h: h['rank'])
    return hits


# ───────────────────────── 보유·관심(서버에서만) ─────────────────────────
TK = re.compile(r'^[A-Z][A-Z0-9.\-]{0,6}$')


def _walk_tickers(o, out, key=None):
    if isinstance(o, dict):
        for k, v in o.items():
            if TK.match(str(k)) and isinstance(v, (int, float, dict)) and key not in ('meta',):
                out.add(str(k))
            if k in ('ticker', 'sym', 'symbol', 'tk') and isinstance(v, str) and TK.match(v):
                out.add(v)
            if k in ('tickers', 'watch', 'symbols', 'watchlist') and isinstance(v, list):
                out.update(x for x in v if isinstance(x, str) and TK.match(x))
            _walk_tickers(v, out, k)
    elif isinstance(o, list):
        for x in o:
            _walk_tickers(x, out, key)


def held_tickers(L):
    """seoks-ledger wealth/db/port.json(보유 원본 파생) + wealth/weights/latest.json + thesis/beliefs.json 안 티커(집합). 목록은 출력·기록하지 않는다."""
    out = set()
    if not L:
        return out
    port = jl(os.path.join(L, 'wealth', 'db', 'port.json'))  # 12/14 포트 한 원본(core/wealth/port_sync.py 파생본) 먼저
    rels = [('wealth', 'weights', 'latest.json'), ('thesis', 'beliefs.json')]
    if isinstance(port, dict) and isinstance(port.get('tickers'), list):
        out.update(x for x in port['tickers'] if isinstance(x, str) and TK.match(x))
        rels = rels[1:]   # 12/14 수신기 판정 4(아스트라 6): 포트 원본이 있으면 옛 화면 비중은 안 섞음(전량 판 종목이 보유로 남지 않게) — 관심(beliefs)만 더함
    for rel in rels:
        o = jl(os.path.join(L, *rel))
        if o is not None:
            _walk_tickers(o, out)
    return out


def _memo_lines(p):
    """메모 파일 줄들 — 깨진 줄만 건너뜀(아스트라 2차 5: 한 줄 오류로 파일 전체를 버리지 않게). → (줄, 깨진 수)"""
    out, bad = [], 0
    try:
        raw = open(p, encoding='utf-8').read().splitlines()
    except OSError:
        return [], 1
    for l in raw:
        if not l.strip():
            continue
        try:
            out.append(json.loads(l))
        except Exception:
            bad += 1
    return out, bad


def _filed(r):
    """8-K와 짝 정기 보고서 중 늦은 접수일(todo_auto 창과 같은 기준 — 아스트라 2차 4)."""
    ds = [x for x in ((r.get('eightk') or {}).get('filed'), (r.get('periodic') or {}).get('filed')) if x]
    return max(ds) if ds else None


def retro_held(L, held, days=14, dry=False):
    """포트가 바뀌어 새로 보유·관심이 된 종목의 최근 메모(늦은 접수일이 days일 안, 고른 줄 있음, held 아님)를 소급해
    Front 재료(_front)·주간 모음에 넣는다 — 12/14 금융고리 2차 ③(페이블 6: 보유 우선이 지난 공시에 소급 안 됨).
    종목마다 창 안의 가장 최근 유효 메모 한 줄(마지막 줄이 고른 것 없음이어도 앞 줄을 봄). SEC·API를 다시 부르지 않는다.
    기록 순서: Front·주간 모음을 먼저 쓰고 그 뒤 메모 held(아스트라 2차 3 — 중간에 멈추면 다음 회차가 다시 소급).
    → 소급한 종목 수(목록은 찍지 않음). 깨진 줄 수는 RETRO_BAD에."""
    RETRO_BAD[0] = 0
    if not L or not held:
        return 0
    d0 = now().date() - dt.timedelta(days=days)
    n = 0
    for p in glob.glob(os.path.join(memo_dir(L, 'auto'), '*.jsonl')):
        tk = os.path.basename(p)[:-6]
        if tk.startswith('_') or tk not in held:
            continue
        lines, bad = _memo_lines(p)
        RETRO_BAD[0] += bad
        r = None
        for x in reversed(lines):
            f = _filed(x)
            try:
                if not f or dd(f) < d0:
                    continue
            except Exception:
                continue
            if x.get('picked'):
                r = x
                break
        if r is None or r.get('held'):
            continue
        n += 1
        if dry:
            continue
        try:   # 페이블 2차 4: 한 종목 메모 모양이 틀려도 회차 전체가 죽지 않게
            r['held'] = True
            write_front(L, r, 'auto')
            r['held_retro'] = now().isoformat(timespec='seconds')
            write_memo(L, r, 'auto')
        except Exception as e:
            n -= 1
            RETRO_BAD[0] += 1
            print(f'소급 실패 1곳: {type(e).__name__}', file=sys.stderr)
    return n


RETRO_BAD = [0]


# ───────────────────────── 한 회사 ─────────────────────────
def pick_target(fl, mode):
    """→ (실적 8-K, 같은 분기 10-Q·10-K 또는 None, 직전 실적 8-K, 직전 10-K).
    test: 10-Q·10-K까지 나온 가장 최근 분기. auto: 가장 최근 실적 8-K(10-Q 전이면 보도자료 표 숫자)."""
    eks = [f for f in fl if f['form'] == '8-K']
    pers = [f for f in fl if f['form'] in ('10-Q', '10-K')]
    if not eks:
        return None, None, None, None
    if mode == 'test' and pers:
        per = pers[0]
        ek = next((e for e in eks if dd(e['filed']) >= dd(per['period']) and dd(e['filed']) <= dd(per['filed']) + dt.timedelta(days=3)), eks[0])
    else:
        ek = eks[0]
        per = next((p for p in pers if dd(p['filed']) >= dd(ek['filed']) - dt.timedelta(days=3) and dd(p['period']) <= dd(ek['filed'])), None)
    prev_ek = next((e for e in eks if dd(e['filed']) < dd(ek['filed']) - dt.timedelta(days=40)), None)
    k10 = [p for p in pers if p['form'] == '10-K']
    prev_k = None
    if per and per['form'] == '10-K':
        prev_k = next((p for p in k10 if dd(p['period']) < dd(per['period']) - dt.timedelta(days=300)), None)
    return ek, per, prev_ek, prev_k


def run_one(tk, info, sec, L, mode, use_api, meter, log=print):
    fl = sec.filings(info['cik'])
    ek, per, prev_ek, prev_k = pick_target(fl, mode)
    if not ek:
        return {'ticker': tk, 'skip': '실적 8-K 없음'}
    rec = {'ticker': tk, 'axis': info.get('axis'), 'eightk': {'accn': ek['accn'], 'filed': ek['filed']},
           'periodic': {'form': per['form'], 'accn': per['accn'], 'filed': per['filed'], 'period': per['period']} if per else None}
    # ① 숫자 — companyfacts(+풀)
    nums = SN.build(tk, info['cik'])
    rows = nums['quarters']
    pr_html, pr_url = sec.ex99(ek)
    prn, prw = SX.pr_numbers(pr_html) if pr_html else ({}, {})
    if per:
        idx = next((i for i, r in enumerate(rows) if r['end'] == per['period']), None)
    else:
        idx = None
    if idx is not None:
        cur, prev, prev2 = rows[idx], rows[idx - 1] if idx >= 1 else None, rows[idx - 2] if idx >= 2 else None
        rec['basis'] = 'xbrl'
        # 보도자료 표 값이 XBRL과 맞나(코드 검산)
        chk = {}
        for k in ('revenue', 'op_income', 'net_income'):
            if prn.get(k) and cur.get(k):
                chk[k] = round(100 * (prn[k] / cur[k] - 1), 2)
        if prn.get('gross_margin_pct') and cur.get('gross_margin_pct'):
            chk['gross_margin_pct'] = round(prn['gross_margin_pct'] - cur['gross_margin_pct'], 2)
        rec['pr_vs_xbrl'] = chk
    else:  # 10-Q 전 — 보도자료 표 숫자 + 앞 분기 XBRL
        last = rows[-1]
        est_end = (dd(last['end']) + dt.timedelta(days=91)).isoformat()
        cur = {'end': est_end, 'estimated_end': True, 'form': '8-K', 'filed': ek['filed']}
        for k in ('revenue', 'gross_margin_pct', 'op_income', 'op_margin_pct', 'net_income', 'eps_diluted'):
            if prn.get(k) is not None:
                cur[k] = prn[k]
        # 단위 검산: 직전 분기 매출의 1/3~3배가 아니면 표 단위를 잘못 읽은 것 — 금액 칸은 버린다(비율·EPS는 둠)
        if cur.get('revenue') and last.get('revenue') and not (1 / 3 < cur['revenue'] / last['revenue'] < 3):
            rec['pr_scale_bad'] = round(cur['revenue'] / last['revenue'], 6)
            for k in ('revenue', 'op_income', 'net_income'):
                cur.pop(k, None)
        prev, prev2 = last, rows[-2] if len(rows) >= 2 else None
        yago = next((r for r in rows if 350 <= (dd(est_end) - dd(r['end'])).days <= 380), None)
        if cur.get('revenue') and yago and yago.get('revenue'):
            cur['revenue_yoy_pct'] = round(100 * (cur['revenue'] / yago['revenue'] - 1), 1)
        if cur.get('revenue') and prev.get('revenue'):
            cur['revenue_qoq_pct'] = round(100 * (cur['revenue'] / prev['revenue'] - 1), 1)
        for k in ('gross_margin', 'op_margin'):
            if cur.get(f'{k}_pct') is not None and prev.get(f'{k}_pct') is not None:
                cur[f'{k}_qoq_bp'] = round(100 * (cur[f'{k}_pct'] - prev[f'{k}_pct']))
        rec['basis'] = 'press'
    rec['pr_rows'] = {k: v.get('label') or v.get('how') for k, v in prw.items()}
    # ② 10-Q·10-K 인라인 XBRL — 부문·지역·고객·단기 RPO
    ix = {}
    if per:
        try:
            ix = SX.extract(sec.doc(per), per['period'], tk)
        except Exception as e:
            ix = {'error': f'{type(e).__name__}: {e}'}
    # ③ 가이던스 — 코드 먼저
    R, T = press_units(pr_html) if pr_html else ({}, {})
    guide = guides_by_code(R, T)
    prev_guide = []
    memo_prev = last_memo(L, tk, ek['filed'])
    if memo_prev and memo_prev.get('guide'):
        prev_guide = memo_prev['guide']
    elif prev_ek:
        ph, _ = sec.ex99(prev_ek)
        if ph:
            prev_guide = guides_by_code(*press_units(ph))
    kpi, api_note = kpis_by_code(R), None
    # 코드가 못 찾은 것만 API에(남는 몫) — 매출 전망 없음 · 유지율·큰 고객·ARR 말이 있는데 코드 값 없음
    alltx = '\n'.join(R.values())
    need = []
    if R and not any(g['metric'] == 'revenue' for g in guide):
        need.append('guide_revenue')
    if re.search(r'net retention|retention rate', alltx, re.I):
        need.append('nrr')
    if re.search(r'customers? (with|that|spending|contribut)[^.]{0,60}\$\s?\d', alltx, re.I):
        need.append('large_customers')
    if re.search(r'\bARR\b|annual recurring revenue', alltx) and not any(k['metric'] == 'arr' for k in kpi):
        need.append('arr')
    rec['api_need'] = need
    if use_api and need:
        try:
            picks, api_note = api_picks(R, T, meter, log)
            have = {g['metric'] for g in guide}
            khave = {k['metric'] for k in kpi}
            for p in picks:
                m = p['metric']
                if m.startswith('guide_'):
                    base = m[6:]
                    if base not in have and p.get('mid') is not None:
                        guide.append({'metric': base, 'lo': p.get('lo'), 'hi': p.get('hi'), 'mid': p['mid'], 'unit': p['unit'], 'loc': p['loc'],
                                      'quote': p['quote'], 'period': p.get('period'), 'src': p['src']})
                        have.add(base)
                elif m not in khave:
                    kpi.append({k: p.get(k) for k in ('metric', 'value', 'lo', 'hi', 'mid', 'unit', 'period', 'loc', 'quote', 'src') if p.get(k) is not None})
                    khave.add(m)
        except Exception as e:
            api_note = {'error': f'{type(e).__name__}: {str(e)[:200]}'}
    # ④ 10-K 위험 요인
    risk = None
    if per and per['form'] == '10-K' and prev_k:
        try:
            newp, oldp = item1a(sec.doc(per)), item1a(sec.doc(prev_k))
            df = risk_diff(newp, oldp)
            risk = {'paras': len(newp), 'paras_prev': len(oldp), 'new': sum(1 for x in df if x['kind'] == 'new'),
                    'changed': sum(1 for x in df if x['kind'] == 'changed'), 'prev_accn': prev_k['accn']}
            sel = sorted([x for x in df if x['kind'] != 'same'], key=lambda x: (x['kind'] != 'new', x['sim']))[:8]
            risk['sel'] = [{'i': x['i'], 'kind': x['kind'], 'sim': x['sim'], 'head': newp[x['i']][:120]} for x in sel]
            if use_api and sel and newp:
                try:
                    sm = risk_summaries([newp[x['i']] for x in sel], meter)
                    for x in sm:
                        if 1 <= int(x.get('i', 0)) <= len(sel):
                            risk['sel'][int(x['i']) - 1]['ko'] = x['ko']
                except Exception as e:
                    risk['api_error'] = f'{type(e).__name__}'
        except Exception as e:
            risk = {'error': f'{type(e).__name__}: {e}'}
    # ⑤ 문턱 → 눈에 띈 것
    hits = thresholds(cur, prev, prev2, guide, prev_guide, risk, tk)
    picked = hits[:3]
    keep = ('end', 'form', 'filed', 'revenue', 'revenue_yoy_pct', 'revenue_qoq_pct', 'gross_margin_pct', 'gross_margin_qoq_bp', 'op_margin_pct',
            'op_margin_qoq_bp', 'net_income', 'eps_diluted', 'op_cash', 'capex', 'fcf', 'fcf_margin_pct', 'capex_to_opcash_pct', 'sbc', 'sbc_pct',
            'inventory', 'dio', 'dio_qoq_days', 'receivables', 'dso', 'dso_qoq_days', 'rpo', 'rpo_yoy_pct', 'rpo_gap_pp', 'deferred_revenue',
            'deferred_revenue_yoy_pct', 'deferred_revenue_nc', 'customer_deposits', 'supplier_prepaid', 'purchase_obligation', 'lease_not_commenced')
    rec['numbers'] = {k: cur.get(k) for k in keep if cur.get(k) is not None}
    rec['ixbrl'] = {k: ix.get(k) for k in ('basis', 'segments', 'geo', 'customers', 'rpo', 'crpo_pct', 'crpo', 'how', 'need_api', 'error') if ix.get(k) not in (None, [], '')}
    rec['guide'] = guide
    rec['prev_guide'] = [{k: g.get(k) for k in ('metric', 'mid', 'lo', 'hi', 'unit')} for g in prev_guide]
    rec['kpi'] = kpi
    rec['api'] = api_note
    rec['risk'] = risk
    rec['hits'] = hits
    rec['picked'] = [{'code': h['code'], 'ko': h['ko']} for h in picked]
    rec['at'] = now().isoformat(timespec='seconds')
    return rec


# ───────────────────────── 기록 ─────────────────────────
def memo_dir(L, mode):
    return os.path.join(L, 'radar', 'memo', 'test') if mode == 'test' else os.path.join(L, 'radar', 'memo')


def last_memo(L, tk, before):
    """이번 8-K보다 앞선(접수일이 40일 넘게 이른) 마지막 메모 줄 — 직전 가이던스 비교용."""
    if not L:
        return None
    p = os.path.join(memo_dir(L, 'auto'), f'{tk}.jsonl')
    try:
        lines = [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()]
    except Exception:
        return None
    lines = [x for x in lines if (x.get('eightk') or {}).get('filed') and dd(x['eightk']['filed']) < dd(before) - dt.timedelta(days=40)]
    return lines[-1] if lines else None


def write_memo(L, rec, mode):
    """비공개 장부에 분기 한 줄(같은 8-K 접수번호는 마지막 것으로 바꿈)."""
    p = os.path.join(memo_dir(L, mode), f"{rec['ticker']}.jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lines = []
    if os.path.exists(p):
        lines, _ = _memo_lines(p)   # 깨진 줄은 버리고 다시 씀(아스트라 2차 5)
    lines = [x for x in lines if (x.get('eightk') or {}).get('accn') != rec['eightk']['accn'] or (x.get('periodic') or {}).get('accn') != (rec.get('periodic') or {}).get('accn')]
    lines.append(rec)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        for x in lines:
            f.write(json.dumps(x, ensure_ascii=False) + '\n')
    os.replace(p + '.tmp', p)
    return p


def write_front(L, rec, mode):
    """보유·관심 종목이면 다음 날 브리프 Front 재료(비공개)와 일요일 모음 줄."""
    if not rec.get('picked'):
        return None
    t = now()
    day = (t + dt.timedelta(days=1)).date().isoformat() if t.hour >= 5 else t.date().isoformat()
    sub = 'test' if mode == 'test' else ''
    fp = os.path.join(L, 'radar', 'memo', sub, '_front', f'{day}.json')
    cur = jl(fp, {'date': day, 'items': []})
    cur['items'] = [x for x in cur['items'] if x.get('ticker') != rec['ticker']] + [
        {'ticker': rec['ticker'], 'filed': rec['eightk']['filed'], 'lines': [p['ko'] for p in rec['picked']], 'codes': [p['code'] for p in rec['picked']]}]
    jsave(fp, cur)
    y, w, _ = t.isocalendar()
    wp = os.path.join(L, 'radar', 'memo', sub, '_week', f'{y}-W{w:02d}.jsonl')
    os.makedirs(os.path.dirname(wp), exist_ok=True)
    ek_a, per_a = (rec.get('eightk') or {}).get('accn'), (rec.get('periodic') or {}).get('accn')
    accn = (ek_a + ('|' + per_a if per_a else '')) if ek_a else None   # _state.json 키와 같게 — 뒤에 나온 10-Q·10-K 줄도 들어가게(두 번째 시각)
    # 12/14 수신기 판정 4(아스트라 8): 상태 저장 전에 멈췄다 다시 돌아도 같은 접수번호 줄은 한 번만(이번·지난 주 파일, 깨진 줄만 건너뜀)
    seen, tail_ok = set(), True
    py, pw, _ = (t - dt.timedelta(days=7)).isocalendar()
    for q in (wp, os.path.join(L, 'radar', 'memo', sub, '_week', f'{py}-W{pw:02d}.jsonl')):
        try:
            raw = open(q, encoding='utf-8').read()
        except FileNotFoundError:
            continue
        if q == wp and raw and not raw.endswith('\n'):
            tail_ok = False
        for l in raw.splitlines():
            try:
                x = json.loads(l)
                seen.add((x.get('ticker'), x.get('accn')))
            except Exception:
                pass
    if not accn or (rec['ticker'], accn) not in seen:
        with open(wp, 'a', encoding='utf-8') as f:
            if not tail_ok:
                f.write('\n')   # 끊긴 마지막 줄에 붙지 않게
            f.write(json.dumps({'at': rec['at'], 'ticker': rec['ticker'], 'accn': accn, 'lines': [p['ko'] for p in rec['picked']]}, ensure_ascii=False) + '\n')
    return fp


def public_line(rec):
    """공개 허브에 둘 칸 — 공시 숫자로 만든 문장과 공시 이름·날짜만(보유·관심·인용 없음)."""
    per = rec.get('periodic') or {}
    return {'filed': per.get('filed') or rec['eightk']['filed'], 'earnings_8k': rec['eightk']['filed'], 'form': per.get('form') or '8-K',
            'period_end': rec['numbers'].get('end'), 'basis': rec.get('basis'), 'lines': [p['ko'] for p in rec['picked']],
            'codes': [p['code'] for p in rec['picked']]}


def save_run(meter, tk, test):
    if not meter or not meter.calls:
        return None
    t = meter.started
    name = f"{t.strftime('%d%H%M%S')}-watch{'test' if test else ''}-{re.sub(r'[^A-Za-z0-9]', '', tk)[:8]}-{meter.usd:.3f}.json"
    rec = {'at': t.isoformat(timespec='seconds'), 'app': 'radar', 'service': 'claude_api', 'job': 'watch' + ('-test' if test else ''), 'bucket': BUCKET,
           'target': tk, 'usd': meter.usd, 'calls': [{k: c[k] for k in ('label', 'model', 'in', 'out', 'cache_write', 'cache_read', 'usd')} for c in meter.calls]}
    jsave(os.path.join(RUNS, t.strftime('%Y-%m'), name), rec)
    return name


# ───────────────────────── 결과 표(공개 가능한 공시 숫자만) ─────────────────────────
def fmt(v, kind):
    if v is None:
        return '–'
    if kind == 'usd':
        return eok(v)
    if kind == 'pct':
        return f'{v:.1f}%'.replace('-0.0%', '0.0%')
    if kind == 'bp':
        return f'{v / 100:+.1f}%p'
    if kind == 'day':
        return f'{v:.0f}일'
    if kind == 'dd':
        return f'{v:+.1f}일'
    return str(v)


def result_table(recs, use_api):
    L = ['| 회사 | 공시(분기 말) | 매출 성장(직전) | 총이익률(전 분기 대비) | 영업이익률 | 잉여현금 % | 주식보상 % | 재고일수(변화) | 매출채권일수 | RPO−매출 성장 | 가이던스 중간값(직전) |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in recs:
        if r.get('skip') or r.get('error'):
            L.append(f"| {r['ticker']} | {r.get('skip') or r.get('error')} |" + ' |' * 9)
            continue
        n = r['numbers']
        g = next((x for x in r['guide'] if x['metric'] == 'revenue'), None)
        pg = next((x for x in r['prev_guide'] if x['metric'] == 'revenue'), None)
        per = r.get('periodic') or {}
        L.append(f"| {r['ticker']} | {per.get('form', '8-K')} {per.get('filed', r['eightk']['filed'])} ({n.get('end')}) | "
                 f"{fmt(n.get('revenue_yoy_pct'), 'pct')} | {fmt(n.get('gross_margin_pct'), 'pct')} ({fmt(n.get('gross_margin_qoq_bp'), 'bp')}) | "
                 f"{fmt(n.get('op_margin_pct'), 'pct')} ({fmt(n.get('op_margin_qoq_bp'), 'bp')}) | {fmt(n.get('fcf_margin_pct'), 'pct')} | {fmt(n.get('sbc_pct'), 'pct')} | "
                 f"{fmt(n.get('dio'), 'day')} ({fmt(n.get('dio_qoq_days'), 'dd')}) | {fmt(n.get('dso'), 'day')} | "
                 f"{'–' if n.get('rpo_gap_pp') is None else format(n['rpo_gap_pp'], '+.1f') + '%p'} | {eok(g['mid']) if g else '–'} ({eok(pg['mid']) if pg else '–'}) |")
    L.append('')
    L.append('| 회사 | 넘은 문턱(코드) | 고른 \'눈에 띈 것\'(공개 화면 문장) | 부문·지역(인라인 XBRL) | 단기 RPO | 위험 요인 새·바뀐 문단 | API 문장 고르기 |')
    L.append('|---|---|---|---|---|---|---|')
    for r in recs:
        if r.get('skip') or r.get('error'):
            continue
        ix = r.get('ixbrl') or {}
        seg = ', '.join(f"{s['name']} {s.get('share_pct', '–')}%" + (f"(+{s['revenue_yoy_pct']:.0f}%)" if s.get('revenue_yoy_pct') is not None else '') for s in (ix.get('segments') or [])[:2])
        geo = ', '.join(f"{s['name']} {s.get('share_pct', '–')}%" for s in (ix.get('geo') or [])[:3])
        cr = f"{eok(ix['crpo'])}(RPO의 {ix['crpo_pct']:.0f}%)" if ix.get('crpo') else '–'
        rk = r.get('risk') or {}
        rs = f"새 {rk.get('new')} · 바뀜 {rk.get('changed')} / {rk.get('paras')}문단" if rk.get('paras') else ('10-Q라 해당 없음' if not rk else rk.get('error', '–'))
        ap = r.get('api') or {}
        api = ('키 없음 — 서버 시험 대기' if not use_api else (f"보냄 {ap.get('sent')}·고름 {ap.get('picked')}·대조 통과 {ap.get('passed')}" if 'sent' in ap else ap.get('error', '–')))
        L.append(f"| {r['ticker']} | {', '.join(h['code'] for h in r['hits']) or '없음'} | {' / '.join(p['ko'] for p in r['picked']) or '(없음 — 문턱 안 넘음)'} | "
                 f"{seg or '–'}; {geo or '–'} | {cr} | {rs} | {api} |")
    return '\n'.join(L)


def write_result_md(path, recs, use_api):
    START, END = '<!-- 주목숫자 시험 표 시작 (watch_numbers.py가 고침) -->', '<!-- 주목숫자 시험 표 끝 -->'
    body = f"{START}\n시험 {now().strftime('%Y-%m-%d %H:%M')} KST · {'API 켬' if use_api else 'API 끔(코드 몫만)'} · 지난 분기(10-Q·10-K까지 나온 분기)\n\n{result_table(recs, use_api)}\n{END}"
    old = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    if START in old and END in old:
        new = old[:old.index(START)] + body + old[old.index(END) + len(END):]
    else:
        new = (old.rstrip() + '\n\n' if old else '') + body + '\n'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(new)


# ───────────────────────── 할 일 고르기(auto) ─────────────────────────
def universe_tickers():
    u = jl(os.path.join(HUB, 'core', 'radar', 'universe.json'), {}) or {}
    return [e['ticker'] for e in u.get('entries') or [] if e.get('ticker')]


LOOKUP = {'tried': 0, 'failed': 0}   # todo_auto SEC 조회 성적(12/14 수신기 판정 4 — 실패를 조용히 삼키지 않게)


def todo_auto(L, sec, cmap, limit, days=10):
    """레이더 명부 회사 중 최근 days일 안 실적 8-K·10-Q·10-K가 있는데 메모에 그 접수번호 짝이 없는 곳.
    창은 8-K와 짝 정기보고서 중 늦은 접수일 기준(아스트라 7 — 8-K 15일 뒤 나온 10-Q도 놓치지 않음)."""
    st = jl(os.path.join(L, 'radar', 'memo', '_state.json'), {}) if L else {}
    LOOKUP.update(tried=0, failed=0)
    cut = (now().date() - dt.timedelta(days=days))
    out = []
    for tk in universe_tickers():
        info = cmap.get(tk)
        if not info:
            continue
        LOOKUP['tried'] += 1
        try:
            fl = sec.filings(info['cik'])
        except Exception:
            LOOKUP['failed'] += 1
            continue
        ek, per, _, _ = pick_target(fl, 'auto')
        if not ek or max(dd(ek['filed']), dd(per['filed']) if per else dd(ek['filed'])) < cut:
            continue
        key = ek['accn'] + '|' + (per['accn'] if per else '')
        if (st or {}).get(tk) == key:
            continue
        out.append((tk, key))
        if len(out) >= limit:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ledger', help='seoks-ledger 경로(비공개 메모·보유 판별) — 없으면 메모를 안 씀')
    ap.add_argument('--work', default=os.environ.get('RUNNER_TMP') and os.path.join(os.environ['RUNNER_TMP'], 'radar_watch') or '_w', help='SEC 원문 캐시(비공개)')
    ap.add_argument('--only', help='MU,NVDA,CRWD')
    ap.add_argument('--auto', action='store_true')
    ap.add_argument('--limit', type=int, default=6)
    ap.add_argument('--days', type=int, default=14, help='auto: 최근 며칠 안 실적 8-K')
    ap.add_argument('--test', action='store_true', help='지난 분기 시험 — 메모는 radar/memo/test/')
    ap.add_argument('--no-api', action='store_true')
    ap.add_argument('--check', action='store_true', help='auto 할 일 없으면 0(skip_if)')
    ap.add_argument('--result-md')
    ap.add_argument('--json-out', help='회사별 기록(비공개 사본 — 인용 포함)')
    a = ap.parse_args()
    mode = 'test' if a.test else 'auto'
    sec = Sec(a.work)
    cmap = ciks()
    L = a.ledger
    if a.auto:
        todo = todo_auto(L, sec, cmap, a.limit, a.days)
        bad = LOOKUP['tried'] and LOOKUP['failed'] * 2 >= LOOKUP['tried']   # 절반 넘게 조회 실패 = 막힘(빈 할 일로 보지 않음)
        if LOOKUP['failed']:
            print(f"SEC 조회 실패 {LOOKUP['failed']}/{LOOKUP['tried']}")
        try:
            retro = retro_held(L, held_tickers(L), a.days, dry=True) if L else 0
        except Exception:
            retro = 0   # 포트 변경 소급(③)도 할 일
        if a.check:
            print('할 일', len(todo), '· 보유 소급', retro)
            sys.exit(0 if not todo and not bad and not retro else 1)
        tks = [t for t, _ in todo]
    else:
        tks = [t.strip().upper() for t in (a.only or '').split(',') if t.strip()]
    if a.no_api:
        use_api = False
    elif CALL is not None:
        use_api = True
    else:
        use_api = CA is not None and bool(CA._keys())
    held = held_tickers(L)
    if L and mode == 'auto':
        nr = retro_held(L, held, a.days)
        if nr or RETRO_BAD[0]:
            print(f'보유 소급: {nr}곳(최근 메모 → Front 재료)' + (f' · 깨진 메모 줄 {RETRO_BAD[0]}(건너뜀)' if RETRO_BAD[0] else ''))
    recs, spent, st_new = [], 0.0, {}
    pub = jl(NOTABLE, {'about': "실적 레이더 회사 한 장 '이번 공시에서 눈에 띈 것' — core/radar/watch_numbers.py(공시 숫자만, 코드 문턱)", 'by': {}})
    for tk in tks:
        info = cmap.get(tk)
        if not info:
            recs.append({'ticker': tk, 'skip': 'CIK 모름'})
            continue
        meter = CA.Meter('radar', 'watch' + ('-test' if a.test else ''), tk, bucket=BUCKET) if (use_api and CA) else _FakeMeter()
        try:
            r = run_one(tk, info, sec, L, mode, use_api and spent < MAX_USD_RUN, meter)
        except Exception as e:
            r = {'ticker': tk, 'error': f'{type(e).__name__}: {str(e)[:200]}'}
        spent += getattr(meter, 'usd', 0) or 0
        if getattr(meter, 'calls', None):
            save_run(meter, tk, a.test)
        recs.append(r)
        if r.get('error') or r.get('skip'):
            print(tk, r.get('error') or r.get('skip'))
            continue
        r['held'] = tk in held  # 메모(비공개)에만 남김
        if L:
            write_memo(L, r, mode)
            if r['held']:
                write_front(L, r, mode)
            if mode == 'auto':   # 완료 표시는 공개 결과까지 저장한 뒤 한꺼번에(아스트라 8)
                st_new[tk] = r['eightk']['accn'] + '|' + ((r.get('periodic') or {}).get('accn') or '')
        if not a.test:
            pub['by'][tk] = public_line(r)
            done_for(tk, r['eightk']['filed'], ['s1_pr'], 'watch_numbers')   # 검토 일감(review_plan) 있으면 s1 끝 표시
        print(tk, r.get('basis'), (r.get('periodic') or {}).get('form'), '문턱', [h['code'] for h in r['hits']], '고름', len(r['picked']))
    if not a.test and any(not (r.get('error') or r.get('skip')) for r in recs):
        pub['asof'] = now().isoformat(timespec='seconds')
        jsave(NOTABLE, pub)
    if L and st_new:
        stp = os.path.join(L, 'radar', 'memo', '_state.json')
        st = jl(stp, {}) or {}
        st.update(st_new)
        jsave(stp, st)
    if a.test:
        jsave(os.path.join(HUB, 'core', 'radar', 'watch', 'test_last.json'),
              {'at': now().isoformat(timespec='seconds'), 'api': use_api, 'usd': round(spent, 4),
               'by': {r['ticker']: (public_line(r) if not (r.get('error') or r.get('skip')) else {'error': r.get('error') or r.get('skip')}) for r in recs}})
    if a.result_md:
        write_result_md(a.result_md, recs, use_api)
    if a.json_out:
        jsave(a.json_out, recs)
    print(f'끝: {len(recs)}곳, API ${spent:.3f}')
    if a.auto and LOOKUP['tried'] and LOOKUP['failed'] * 2 >= LOOKUP['tried']:
        print('SEC 조회가 절반 넘게 실패 — 실패로 끝냄(실행기 경보)')
        sys.exit(2)


class _FakeMeter:
    calls, usd = [], 0.0
    started = None


if __name__ == '__main__':
    main()
