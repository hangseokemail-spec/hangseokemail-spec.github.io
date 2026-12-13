#!/usr/bin/env python3
"""석코노미 숫자 연결 검사기(numlink_check) — 발행 전, 글 속 숫자 토큰 {{nN}}이 문장이 말하는 값과 맞게 이어졌는지 본다.

왜: 외부 검토(Astra, core/council/2026-12-13-seokonomy-replan/seat-astra.md 8절 ①)가 최우선으로 꼽은 문제 —
같은 카드의 다른 값이 연결됨(실제: 의도 2.9배 → 390억 달러, 4.375% → 4.125%, 8명 → 18명). 출처만이 아니라
**대상(회사·티커)·단위·지표·기간·값(부호)**을 완성된 문장과 대조한다. 코드만, AI 없음.

검사(규칙 번호는 출력 '규칙' 칸):
  ① 대상   nums의 tok(px:AVGO 등)·label 속 회사/지표 이름 ↔ 토큰 바로 앞 마디(쉼표·줄표·다른 토큰까지)의 이름
  ② 단위   토큰 바로 뒤 단위 글자('{{n5}}배'·'명'·'%p'·'억 달러'…)와 값의 단위·표시 문자열(겹침 '390억달러배'),
           마디 안 단위 낱말('몇 배'·'위원'·'금리'…), 변화 값의 부호 ↔ 바로 뒤 '올랐다/내렸다'
  ③ 지표   label의 지표 낱말(매출·영업이익률·설비투자·금리·스프레드…) ↔ 마디의 지표 낱말(사전 표, 경고만)
  ④ 기간   'N월'·'N분기'·'FY27'·'올해/내년'·'하루/한 주/넉 주/전년비' ↔ label·tok 측정(d1/d5/d20)·asof(경고,
           같은 계열의 맞는 값이 따로 있을 때만 실패)
  ⑤ 여러 번 쓰인 같은 nN의 문맥 단위·방향이 서로 다르면 실패
  ⑥ 같은 카드(같은 card id·같은 계열·같은 src+asof)의 다른 값과 자리가 바뀌었을 가능성 — 맞섬 낱말(상단/하단·
     올림/내림·편입/편출·매출총이익률/영업이익률…)이 다른 값 label에 맞으면 실패, 점수로만 보이면 경고
  (기본) nums에 없는 키는 실패.
실패는 확실한 것만, 나머지는 경고. 토큰만 있는 칸(chain[].num·code.now 등)은 같은 덩어리의 설명 칸으로 보되 경고만.

쓰는 법:
  python3 core/seokonomy/tools/numlink_check.py core/seokonomy/issues/2026-12-12.json [다른 호 …] [--json out.json] [--quiet(실패만)]
  끝 코드: 실패 0이면 0, 아니면 1.
잠금 검사에서:
  from numlink_check import check;  fails, warns = check(issue_dict)   # 각 항목 {rule, level, tok, path, sentence, num, why}
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

TOKEN_RE = re.compile(r'\{\{\s*([^}\s]+)\s*\}\}')
SENT_SPLIT = re.compile(r'(?<=[.!?。])\s+|\n+')
CLAUSE_DELIM = re.compile(r'[,，;；—–·→|]|\s-\s')
HANGUL = re.compile(r'[가-힣]')

# ───────────────────────── 대상(회사·지표 이름) 사전 ─────────────────────────
EXTRA_ALIAS = {
    '넷앱': 'NTAP', 'NetApp': 'NTAP', '코어위브': 'CRWV', 'CoreWeave': 'CRWV', '네비우스': 'NBIS',
    '팔로알토': 'PANW', '팔로알토 네트웍스': 'PANW', '스노우플레이크': 'SNOW', '아날로그 디바이시스': 'ADI',
    '듀폰': 'DD', '허니웰': 'HON', '트랜스다임': 'TDG', '에어로바이런먼트': 'AV', '로열뱅크': 'RY',
    '캐나다 왕립은행': 'RY', '엔스케일': 'NSCALE', '앤트로픽': 'ANTHROPIC', '오픈AI': 'OPENAI', 'OpenAI': 'OPENAI',
    '삼성전자': 'SAMSUNG', '삼성': 'SAMSUNG', 'SK하이닉스': 'SKHY', '하이닉스': 'SKHY', 'ASE': 'ASX',
    '마벨': 'MRVL', '아리스타': 'ANET', '시놉시스': 'SNPS', '케이던스': 'CDNS', '지멘스': 'SIE',
    '크라우드스트라이크': 'CRWD', '지스케일러': 'ZS', '포티넷': 'FTNT', '클라우드플레어': 'NET',
    '마이크로소프트': 'MSFT', '아마존': 'AMZN', '테슬라': 'TSLA', '코히어런트': 'COHR',
    # 지수·ETF·거시 계열(@는 계열 이름)
    '미 10년물': '@us10y', '10년물': '@us10y', '10년 국채': '@us10y', '긴 금리': '@us10y', '장기 금리': '@us10y',
    '장기금리': '@us10y', '2년물': '@us2y', '2년 국채': '@us2y', '하이일드': '@hy_oas', '정크본드': '@hy_oas',
    '달러 지수': '@dxy', '달러지수': '@dxy', '달러 인덱스': '@dxy', '반도체 지수': '@sox', '필라델피아 반도체': '@sox',
    '필라델피아': '@sox', 'SOX': '@sox', '반도체 ETF': '@sox', 'S&P 500': '@spx', 'S&P500': '@spx', '에스앤피': '@spx',
    '나스닥100': '@ndx', '나스닥 100': '@ndx', '나스닥': '@ndx', 'WTI': '@wti', '유가': '@wti', '원유': '@wti',
    'VIX': '@vix', '변동성 지수': '@vix', '소프트웨어 ETF': 'IGV', '소프트웨어': 'IGV', '사이버보안 ETF': 'CIBR',
    '사이버보안': 'CIBR', '보안 ETF': 'CIBR',
}
CANON = {'SMH': '@sox', 'SOXX': '@sox', 'SPY': '@spx', 'VOO': '@spx', 'IVV': '@spx', 'QQQ': '@ndx', 'QQQM': '@ndx',
         'USO': '@wti', 'GOOG': 'GOOGL', 'HYG': '@hy_oas', 'JNK': '@hy_oas'}
SERIES_ID = {'us10y': '@us10y', 'us2y': '@us2y', 'hy_oas': '@hy_oas', 'dxy': '@dxy', 'sox': '@sox', 'spx': '@spx',
             'sp500': '@spx', 'ndx': '@ndx', 'nasdaq100': '@ndx', 'wti': '@wti', 'vix': '@vix'}
TICKER_STOP = {'AI', 'IT', 'ON', 'S', 'T', 'V', 'C', 'A', 'O', 'NOW', 'NET', 'ALL', 'ETF', 'EPS', 'FCF', 'GPU', 'HBM',
               'CEO', 'CFO', 'FOMC', 'IPO', 'NTM', 'PE', 'PER', 'OAS', 'KG', 'GW', 'TD'}
KO_NEXT_BAD = {'애플': '리', '메타': '버', '인텔': '리', '마벨': '로'}
ONECHAR_OK_NEXT = set('은는이가을를의도과와에만로') | {' ', ',', '.', ')', '·', '(', '’', "'", '"'}


def _load_alias():
    al = {}
    try:
        with open(os.path.join(ROOT, 'core', 'mp', 'names.json'), encoding='utf-8') as f:
            for k, v in json.load(f).items():
                al[k] = v
    except Exception:
        pass
    al.update(EXTRA_ALIAS)
    tick = set(v for v in al.values() if v and not v.startswith('@'))
    try:
        with open(os.path.join(ROOT, 'core', 'data', 'symbols.json'), encoding='utf-8') as f:
            for s in json.load(f).get('symbols', []):
                tick.add(s.get('sym'))
    except Exception:
        pass
    tick = {t for t in tick if t and re.fullmatch(r'[A-Z][A-Z0-9.\-]{1,6}', t) and t not in TICKER_STOP}
    return al, tick


ALIAS, TICKERS = _load_alias()
ALIAS_SORTED = sorted(ALIAS.items(), key=lambda kv: -len(kv[0]))


def canon(x):
    return CANON.get(x, x)


def entities(text):
    """글 → [(시작, 끝, id)] (긴 이름 먼저, 겹치지 않게)."""
    if not text:
        return []
    taken = [False] * len(text)
    out = []
    for name, sym in ALIAS_SORTED:
        start = 0
        while True:
            i = text.find(name, start)
            if i < 0:
                break
            start = i + 1
            j = i + len(name)
            if any(taken[i:j]):
                continue
            prev = text[i - 1] if i else ''
            nxt = text[j] if j < len(text) else ''
            if HANGUL.match(name[0]):
                if prev and HANGUL.match(prev):
                    continue
                if len(name) == 1 and nxt and nxt not in ONECHAR_OK_NEXT:
                    continue
                if name in KO_NEXT_BAD and nxt == KO_NEXT_BAD[name]:
                    continue
            else:
                if prev and re.match(r'[A-Za-z0-9]', prev) or nxt and re.match(r'[A-Za-z0-9]', nxt):
                    continue
            for k in range(i, j):
                taken[k] = True
            out.append((i, j, canon(sym)))
    for m in re.finditer(r'(?<![A-Za-z0-9])([A-Z][A-Z0-9.\-]{1,6})(?![A-Za-z0-9])', text):
        t = m.group(1).rstrip('.')
        if t in TICKERS and not any(taken[m.start():m.end()]):
            out.append((m.start(), m.end(), canon(t)))
    return sorted(out)


def ent_set(text):
    return {e[2] for e in entities(text)}


# ───────────────────────── nums 해석 ─────────────────────────
NUM_CHG = {'d1', 'd5', 'd20', 'ytd', 'chg', 'rel'}


def tok_parts(n):
    t = str(n.get('tok') or '').strip('⟦⟧')
    if t.startswith('card:'):
        return t.split('#')[0], '', n.get('fmt') or ''
    p = t.split('|')
    return (p[0] if p else ''), (p[1] if len(p) > 1 else ''), (n.get('fmt') or (p[2] if len(p) > 2 else ''))


def num_float(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v or '').replace(',', '').replace('−', '-').strip()
    try:
        return float(s)
    except ValueError:
        return None


def display(n):
    """brief/lib.js numText와 같은 규칙으로 화면에 나올 글자."""
    series, measure, f = tok_parts(n)
    unit = n.get('unit') if n.get('unit') is not None else (n.get('u') or '')
    v = n.get('v', n.get('value'))
    signed = n.get('signed')
    if signed is None:
        signed = measure in NUM_CHG or f.startswith('pct') or unit in ('bp', '%p') or f == 'bp'
    x = num_float(v)
    if n.get('text') or isinstance(n.get('d'), str):
        t = str(n.get('text') or n.get('d')).replace('-', '−', 1) if str(n.get('text') or n.get('d')).startswith('-') else str(n.get('text') or n.get('d'))
        return '+' + t if signed and x is not None and x > 0 and not t.startswith('+') else t
    if x is None:
        return str(v if v is not None else '–')
    if not unit and f.startswith('pct'):
        unit = '%'
    if not unit and f == 'bp':
        unit = 'bp'
    nd = n['d'] if isinstance(n.get('d'), (int, float)) else ({'num0': 0, 'num1': 1, 'pct1': 1, 'pct2': 2, 'num2': 2, 'bp': 0}.get(f, 1 if abs(x) >= 100 and unit != '%' else 2))
    sign = '+' if signed and x > 0 else ('−' if x < 0 else '')
    body = f'{abs(x):,.{int(nd)}f}'
    if f == 'usd' or unit in ('$', 'USD'):
        return f'{sign}${body}'
    u = unit if unit in ('%', 'bp', '%p') else ((' ' if re.match(r'[a-zA-Z$]', unit) else '') + unit if unit else '')
    return sign + body + u


def unit_kind(u):
    u = (u or '').strip()
    if not u:
        return 'plain'
    if u in ('%p', '%포인트', '포인트'):
        return 'pp'
    if u == 'bp':
        return 'bp'
    if u in ('%', '백분위'):
        return 'pct'
    if '달러' in u or u in ('$', 'USD', 'usd'):
        return 'usd'
    if u.endswith('원'):
        return 'krw'
    if u == '배':
        return 'x'
    if u == '명':
        return 'people'
    if u in ('건', '곳', '번', '개', '회', '종목', '개사', '표', '사'):
        return 'count'
    if u in ('일', '영업일'):
        return 'days'
    return 'other'


def num_kind(n):
    k = unit_kind(n.get('unit') if n.get('unit') is not None else n.get('u'))
    if k == 'plain':
        d = display(n)
        for pat, kk in DISPLAY_TAIL:
            if re.search(pat + r'\s*$', d):
                return kk
        _, _, f = tok_parts(n)
        if f.startswith('pct'):
            return 'pct'
    return k


DISPLAY_TAIL = [(r'%p', 'pp'), (r'bp', 'bp'), (r'%', 'pct'), (r'달러', 'usd'), (r'원', 'krw'), (r'배', 'x'),
                (r'명', 'people'), (r'(건|곳|번|개)', 'count'), (r'일', 'days')]

CHANGE_LABEL = re.compile(r'변화|전년비|전년 대비|전년 같은|대비|증가율|등락|한 주|넉 주|30일|하루|올린 폭|내린 폭')
MAGNITUDE_LABEL = re.compile(r'폭|올림|내림|올린|내린|편입|편출|낮아지는|높아지는|감소분|증가분|하향|상향')


def is_change(n):
    _, measure, f = tok_parts(n)
    if measure in NUM_CHG:
        return True
    if measure in ('last', 'level', 'pctile1y'):
        return False
    if (n.get('unit') or '') in ('%p', 'bp'):
        return True
    if str(n.get('d') or '').startswith('+'):
        return True
    return bool(CHANGE_LABEL.search(str(n.get('label') or '')))


def primary_label(n):
    lab = str(n.get('label') or '')
    return re.split(r'\s[—–-]\s|\svs\s', lab)[0]


def targets(n):
    series, measure, _ = tok_parts(n)
    t = set()
    if series.startswith('px:'):
        t.add(canon(series[3:]))
    elif series in SERIES_ID:
        t.add(SERIES_ID[series])
    t |= ent_set(primary_label(n))
    return t


def group_key(n):
    series, _, _ = tok_parts(n)
    if series.startswith('card:'):
        return series
    if series:
        return 'series:' + series
    if n.get('src'):
        return f"src:{n.get('src')}|{n.get('asof')}"
    return None


# ───────────────────────── 문맥 단서 ─────────────────────────
SUFFIX = [  # 토큰 바로 뒤(붙여 쓴) 단위 → 문맥이 기대하는 종류
    (r'%\s?p|%포인트|퍼센트포인트', 'pp'), (r'bp', 'bp'), (r'%|퍼센트', 'pct'),
    (r'\s?(?:조|억|만|천|십억)?\s?달러', 'usd'), (r'(?:조|억|만)?\s?원(?![가-힣])|(?:조|억)\s?원', 'krw'),
    (r'배(?![당럴])', 'x'), (r'명', 'people'), (r'(?:건|곳|번(?!째)|개(?!월)|종목)', 'count'),
    (r'일(?![본부반어으정])', 'days'),
]
WINDOW = [  # 마디 안 단위 낱말(약한 단서 → 경고)
    ('x', r'몇\s?배|배수|P/E|PER(?![A-Za-z])|멀티플'), ('people', r'위원|인원|직원|사람 수|명 중|명 가운데'),
    ('rate', r'금리|국채|채권 수익률|10년물|2년물'), ('days', r'재고일수|며칠|일수'), ('pp', r'%p|포인트'),
]
COMPAT = {'x': {'x', 'plain'}, 'people': {'people', 'plain', 'count'}, 'count': {'count', 'people', 'plain'},
          'usd': {'usd', 'plain'}, 'krw': {'krw', 'plain'}, 'pct': {'plain'}, 'pp': {'pp', 'bp', 'plain'},
          'bp': {'bp', 'pp', 'plain'}, 'days': {'days', 'plain'}, 'rate': {'pct', 'pp', 'bp', 'plain'}}
FAMILY = {'x': 'x', 'people': 'n', 'count': 'n', 'usd': 'usd', 'krw': 'krw', 'pct': 'pct', 'pp': 'pct', 'bp': 'pct',
          'rate': 'pct', 'days': 'days'}
KIND_KO = {'x': '배', 'people': '명', 'count': '건/곳/번', 'usd': '달러', 'krw': '원', 'pct': '%', 'pp': '%p', 'bp': 'bp',
           'days': '일', 'rate': '금리(%)', 'plain': '단위 없음', 'other': '기타'}

UP = r'(올랐|오른|올라|올렸|올려|늘었|늘어|늘린|상승|뛰었|뛴|벌어졌|벌어진|벌어져|커졌|커진|높아|높였|확대)'
DOWN = r'(내렸|내린|내려|빠졌|빠진|빠져|줄었|줄어|줄인|하락|떨어|좁혀|좁아|낮아|낮췄|낮춘|밀렸|꺾였|축소|감소)'
DIR_RE = re.compile(r'^\s?(?:(?:만큼|가량|정도|안팎|씩|이나|나)\s?)?(?:' + UP + '|' + DOWN + ')')
DEST_RE = re.compile(r'^(?:로|으로|까지)\s')

CONTRAST = [
    (['올림', '상향', '인상', '올린'], ['내림', '하향', '인하', '내린']),
    (['상단'], ['하단']), (['최고', '최대'], ['최저', '최소']), (['편입'], ['편출']),
    (['지난 분기', '직전 분기', '전 분기'], ['이번 분기', '다음 분기']),
    (['매출총이익률', '총이익률', '매출 총이익률'], ['영업이익률', '영업 이익률']),
    (['금액'], ['물량']), (['찬성'], ['반대']), (['장기'], ['단기']), (['현물'], ['계약가', '고정거래']),
    (['수출'], ['수입']), (['매수'], ['매도']),
]

METRIC = [
    ('매출총이익률', ['매출총이익률', '매출 총이익률', '총이익률', 'GPM']), ('영업이익률', ['영업이익률', '영업 이익률', 'OPM']),
    ('주당순이익', ['주당순이익', 'EPS', '이익 추정', '이익 전망']), ('설비투자', ['설비투자', 'CapEx', 'capex', '캐펙스']),
    ('현금흐름', ['FCF', '잉여현금', '영업현금']), ('수주', ['수주잔고', '수주', '남은 계약', 'RPO', '백로그']),
    ('재고', ['재고']), ('스프레드', ['스프레드', 'OAS']), ('금리', ['금리', '국채', '10년물', '2년물']),
    ('이익률', ['이익률', '마진']), ('매출', ['매출', '월매출']), ('수출', ['수출']), ('대출', ['대출', '여신', '빌려준']),
    ('상관', ['상관']), ('PE', ['P/E', 'PER', '주가수익비율']),
]
METRIC_OK = {frozenset(p) for p in [('이익률', '매출총이익률'), ('이익률', '영업이익률'), ('주당순이익', '이익률'),
                                     ('금리', '스프레드'), ('설비투자', '현금흐름'), ('매출', '수출')]}

SPANS = [
    ('D1', r'하루|전날|금요일 하루'), ('W1', r'한 주|이번 주|일주일|주간|1주'), ('W2', r'두 주|2주(?!째)'),
    ('M1', r'넉 주|4주(?!째)|한 달|30일|20거래일|1개월'), ('M3', r'석 달|3개월|13주'),
    ('YTD', r'올해 들어|연초 이후|연초부터'), ('YOY', r'한 해 전|전년|지난해 같은|1년 전|작년 같은'),
]
MEASURE_SPAN = {'d1': 'D1', 'd5': 'W1', 'd20': 'M1', 'ytd': 'YTD'}


def metrics(text):
    text = text or ''
    found, taken = set(), [False] * len(text)
    for key, words in METRIC:
        for w in sorted(words, key=len, reverse=True):
            for m in re.finditer(re.escape(w), text):
                if not any(taken[m.start():m.end()]):
                    found.add(key)
                    for k in range(m.start(), m.end()):
                        taken[k] = True
    return found


def contrast_sides(text):
    """→ {쌍 번호: 'A'|'B'} (한쪽만 있을 때만)."""
    out = {}
    text = text or ''
    for i, (a, b) in enumerate(CONTRAST):
        # 긴 낱말이 짧은 낱말을 품으면(매출총이익률 ⊃ 이익률) 긴 것 먼저 — 여기서는 쌍마다 따로 본다
        ha = any(w in text for w in a)
        hb = any(w in text for w in b)
        if i == 5:  # 이익률 쌍: '영업이익률' 안에 '이익률'만 있으니 그대로
            pass
        if ha != hb:
            out[i] = 'A' if ha else 'B'
    return out


def periods(text, base_year):
    text = text or ''
    p = {}
    ms = {int(m.group(1)) for m in re.finditer(r'(?<![\d/])(\d{1,2})월', text) if 1 <= int(m.group(1)) <= 12}
    if ms:
        p['month'] = ms
    qs = set()
    for m in re.finditer(r'(?<![\d])([1-4])\s?분기|(?<![A-Za-z])F?Q([1-4])|(?<!\d)([1-4])Q(?:\d\d)?(?!\d)', text):
        qs.add(int(next(g for g in m.groups() if g)))
    if qs:
        p['quarter'] = qs
    fy = {int(m.group(2)) % 100 for m in re.finditer(r'FY\s?(20)?(\d\d)(?!\d)', text)}
    if fy:
        p['fy'] = fy
    ys = set()
    for m in re.finditer(r'(?<!\d)(20\d\d)년|(?<![\d.])(\d\d)년(?!물|\s?만기|\s?국채|째|\s?만에|\s?동안)', text):
        y = int(m.group(1) or ('20' + m.group(2)))
        ys.add(y)
    if base_year:
        if '올해' in text and '올해 들어' not in text:
            ys.add(base_year)
        if '내년' in text:
            ys.add(base_year + 1)
        if re.search(r'작년|지난해', text) and not re.search(r'지난해 같은|작년 같은', text):
            ys.add(base_year - 1)
    if ys:
        p['year'] = ys
    sp = {k for k, pat in SPANS if re.search(pat, text)}
    if sp:
        p['span'] = sp
    return p


def num_periods(n, base_year):
    p = periods(primary_label(n), base_year)
    _, measure, _ = tok_parts(n)
    if measure in MEASURE_SPAN:
        p.setdefault('span', set()).add(MEASURE_SPAN[measure])
    a = str(n.get('asof') or '')
    ym = re.fullmatch(r'(20\d\d)[FE]?', a)
    if ym:  # asof가 '2026F'처럼 해 하나면 그 해가 값의 해다(label 괄호 속 비교 해 '2025년 416'보다 먼저)
        p['year'] = {int(ym.group(1))}
    if 'month' not in p and 'quarter' not in p and not measure:
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', a) and int(a[8:]) >= 28:  # 월말 기준일 = 월 자료로 본다
            p['month_asof'] = {int(a[5:7])}
    return p


PARTICLE_END = re.compile(r'(에서는|에서|으로|부터|까지|이다|였다|이었다|하는|했던|은|는|이|가|을|를|의|에|로|도|만|과|와|한|된|던|진|인|할)$')
STOPW = {'이번', '지금', '다만', '그리고', '같은', '있다', '것이', '이다', '동안', '한주', '정도', '가운데', '대비', '기준'}


def words(text):
    out = set()
    for w in re.findall(r'[가-힣A-Za-z]{2,}', text or ''):
        w2 = PARTICLE_END.sub('', w) if HANGUL.match(w) else w.lower()
        if len(w2) >= 2 and w2 not in STOPW:
            out.add(w2)
    return out


def overlap(a, b):
    n = 0
    for x in a:
        if any(x == y or (len(x) >= 2 and len(y) >= 2 and (x.startswith(y) or y.startswith(x))) for y in b):
            n += 1
    return n


LABEL_NUM = re.compile(r'(?<![A-Za-z\d.])(\d[\d,]*(?:\.\d+)?)(?:\s*~\s*(\d[\d,]*(?:\.\d+)?))?\s*'
                       r'(%p|%|bp|배|십억\s?달러|억\s?달러|달러|조\s?원|억\s?원|원|명|건|곳|개|번|일(?![본부])|)')


def label_fragments(label):
    """label 속 숫자 조각 → [(값들, 단위 종류, 앞 낱말, 원문)] — 해·월·분기 숫자는 뺀다."""
    out = []
    for m in LABEL_NUM.finditer(label or ''):
        tail = label[m.end():m.end() + 2]
        raw = m.group(0).strip()
        if re.match(r'\s*(년|월|분기|Q|일 |주)', label[m.end() - len(m.group(3) or ''):][:3]) and not m.group(3):
            continue
        if not m.group(3) and re.match(r'(년|월|분기|주|개월)', tail):
            continue
        if not m.group(3) and len(m.group(1)) == 4 and m.group(1).startswith('20'):
            continue
        vals = {num_float(m.group(1))} | ({num_float(m.group(2))} if m.group(2) else set())
        before = label[max(0, m.start() - 14):m.start()]
        out.append((vals, unit_kind(re.sub(r'\s', '', m.group(3) or '')), before, raw))
    return out


# ───────────────────────── 글 훑기 ─────────────────────────
META_KEYS = {'id', 'pid', 'check', 'by', 'url', 'link', 'src', 'tok', 'asof', 'when', 'date', 'event_id', 'axis',
             'verdict', 'flag', 'state', 'dir', 'status'}
SUBJECT_KEYS = ('ko', 't', 'name', 'who', 'label', 'title', 'ind', 'premise', 'company', 'ticker')


def walk(x, path, parent, out):
    if isinstance(x, str):
        if TOKEN_RE.search(x):
            out.append((path, x, parent))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, f'{path}[{i}]', x, out)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k in ('nums', 'cards', 'checks', 'revisions'):
                continue
            walk(v, f'{path}.{k}' if path else k, x, out)


def is_bare(s):
    return not re.sub(r'[\s·,→~()/\-–—]+', '', TOKEN_RE.sub('', s))


def sibling_text(parent):
    if not isinstance(parent, dict):
        return '', ''
    desc, subj = [], []
    for k, v in parent.items():
        if not isinstance(v, str) or k in META_KEYS or TOKEN_RE.search(v):
            continue
        (subj if k in SUBJECT_KEYS else desc).append(v)
    return ' '.join(desc), ' '.join(subj)


def sentences_with_spans(s):
    out, pos = [], 0
    for part in SENT_SPLIT.split(s):
        i = s.find(part, pos)
        if i < 0:
            i = pos
        out.append((i, i + len(part), part))
        pos = i + len(part)
    return out


def occurrences(issue):
    """→ 토큰 자리마다 문맥 dict."""
    found = []
    walk(issue, '', None, found)
    occ = []
    for path, s, parent in found:
        desc, subj = sibling_text(parent)
        bare = is_bare(s)
        for a, b, sent in sentences_with_spans(s):
            toks = list(TOKEN_RE.finditer(sent))
            for idx, m in enumerate(toks):
                key = m.group(1)
                lo = toks[idx - 1].end() if idx else 0
                hi = toks[idx + 1].start() if idx + 1 < len(toks) else len(sent)
                before = sent[lo:m.start()]
                cut = [mm.end() for mm in CLAUSE_DELIM.finditer(before)]
                clause = before[cut[-1]:] if cut else before
                after_full = sent[m.end():hi]
                dm = CLAUSE_DELIM.search(after_full)
                after = after_full[:dm.start()] if dm else after_full
                occ.append({
                    'key': key, 'path': path, 'string': s, 'sentence': sent, 'clause': clause, 'after': after,
                    'after_raw': sent[m.end():], 'bare': bare, 'desc': desc, 'subject': subj, 'pos': m.start(),
                    'others': [t.group(1) for t in toks if t.group(1) != key],
                })
    return occ


# ───────────────────────── 판정 ─────────────────────────
def suffix_cue(after_raw):
    for pat, kind in SUFFIX:
        m = re.match(pat, after_raw)
        if m and m.group(0).strip():
            return kind, m.group(0)
    return None, ''


def window_cues(text, nearest=False):
    """마디 안 단위 낱말. nearest=True면 토큰에 가장 가까운(글 끝 쪽) 하나만 — '금리 동결에 반대한 위원은 ⟨값⟩'은 '위원'."""
    text = text or ''
    if not nearest:
        return {k for k, pat in WINDOW if re.search(pat, text)}
    best, kind = -1, None
    for k, pat in WINDOW:
        for m in re.finditer(pat, text):
            if m.end() > best:
                best, kind = m.end(), k
    return {kind} if kind else set()


def direction(after):
    if DEST_RE.match(after):
        return None
    m = DIR_RE.match(after)
    if not m:
        return None
    return 'up' if m.group(1) else 'down'


def fit(n, o, base_year):
    """문맥 o에 값 n이 얼마나 맞나(⑥ 자리 바뀜 비교용)."""
    ctx = o['desc'] if o['bare'] else o['clause']
    sc = 0.0
    T, E = targets(n), ent_set(ctx)
    if T and E:
        sc += 2 if T & E else -2
    k = num_kind(n)
    if not o['bare']:
        cue, _ = suffix_cue(o['after_raw'])
        if cue:
            sc += 1 if k in COMPAT[cue] and not re.search(r'[^\d\s]$', display(n)) else -3
    for c in window_cues(ctx):
        sc += 0.5 if k in COMPAT[c] else -1
    ls, cs = contrast_sides(primary_label(n)), contrast_sides(ctx)
    for i in set(ls) & set(cs):
        sc += 2 if ls[i] == cs[i] else -3
    npd, cpd = num_periods(n, base_year), periods(ctx, base_year)
    for cat in ('month', 'quarter', 'fy', 'year', 'span'):
        a = npd.get(cat) or (npd.get('month_asof') if cat == 'month' else None)
        if a and cpd.get(cat):
            sc += 1 if a & cpd[cat] else -2
    sc += min(3, overlap(words(primary_label(n)), words(ctx)))
    return sc


def summarize(key, n):
    if not n:
        return f'{key}=(없음)'
    lab = str(n.get('label') or '')
    lab = lab if len(lab) <= 34 else lab[:33] + '…'
    src = str(n.get('src') or '')
    src = src if len(src) <= 18 else src[:17] + '…'
    return f"{key}={display(n)} · {lab} · {src} · {n.get('asof') or '-'}"


def snippet(o, n, width=64):
    s, p = o['sentence'], o['pos']
    shown = s[:p] + '⟨' + (display(n) if n else '?') + '⟩' + s[p + len('{{' + o['key'] + '}}'):]
    shown = TOKEN_RE.sub(lambda m: '{' + m.group(1) + '}', shown)
    if len(shown) <= width:
        return shown
    c = shown.find('⟨')
    a = max(0, c - width // 2)
    return ('…' if a else '') + shown[a:a + width] + ('…' if a + width < len(shown) else '')


def check(issue):
    """issue dict → (fails, warns). 각 항목 {rule, level, tok, path, sentence, num, why}."""
    nums = issue.get('nums') or {}
    base_year = None
    for k in ('date', 'asof'):
        if re.match(r'\d{4}', str(issue.get(k) or '')):
            base_year = int(str(issue[k])[:4])
            break
    occ = occurrences(issue)
    findings = []
    seen = set()

    def add(level, rule, o, why):
        n = nums.get(o['key'])
        sig = (level, rule, o['key'], o['path'], why)
        if sig in seen:
            return
        seen.add(sig)
        findings.append({'rule': rule, 'level': level, 'tok': '{{' + o['key'] + '}}', 'path': o['path'],
                         'sentence': snippet(o, n), 'num': summarize(o['key'], n), 'why': why})

    groups = {}
    for k, n in nums.items():
        if isinstance(n, dict) and group_key(n):
            groups.setdefault(group_key(n), []).append(k)

    per_num = {}  # ⑤ 모으기
    for o in occ:
        key = o['key']
        n = nums.get(key)
        if not isinstance(n, dict):
            add('fail', '기본', o, f'nums에 {key}가 없다 — 화면에 "–"로 나온다')
            continue
        lvl_strong = 'warn' if o['bare'] else 'fail'
        ctx = o['desc'] if o['bare'] else o['clause']
        disp = display(n)
        k = num_kind(n)
        T = targets(n)
        rec = per_num.setdefault(key, {'strong': {}, 'weak': {}, 'dir': {}})

        # ② 단위 — 바로 뒤 붙은 단위
        if not o['bare']:
            cue, raw = suffix_cue(o['after_raw'])
            if cue:
                rec['strong'].setdefault(FAMILY[cue], []).append(o['path'])
                frag_hint = ''
                for vals, fk, before, fraw in label_fragments(str(n.get('label') or '')):
                    fx = num_float(n.get('v'))
                    if fk == cue and fx not in vals:
                        frag_hint = f" — label 속 '{fraw}'을(를) 뜻했을 수 있다"
                        break
                if re.search(r'[^\d\s.]\s*$', disp):
                    add('fail', '② 단위', o, f"표시 '{disp}' 뒤에 '{raw.strip()}'이(가) 붙어 '{disp}{raw.strip()}'가 된다{frag_hint}")
                elif k not in COMPAT[cue]:
                    add('fail', '② 단위', o, f"문장은 '{raw.strip()}'({KIND_KO[cue]})로 읽는데 값 단위는 {KIND_KO.get(k, k)}{frag_hint}")
            # 부호 ↔ 바로 뒤 방향 낱말
            d = direction(o['after'])
            x = num_float(n.get('v'))
            lab = str(n.get('label') or '')
            if d:
                rec['dir'].setdefault(d, []).append(o['path'])
                if is_change(n) and x and not MAGNITUDE_LABEL.search(lab):
                    if (x > 0 and d == 'down') or (x < 0 and d == 'up'):
                        add('fail', '② 부호', o, f"값 {disp}인데 바로 뒤가 '{'오름' if d == 'up' else '내림'}' 쪽 낱말")
                elif not is_change(n):
                    series = tok_parts(n)[0]
                    sib = [kk for kk in groups.get(group_key(n), []) if kk != key and is_change(nums[kk])]
                    if series and sib:
                        add('fail', '② 수준/변화', o, f"수준 값({disp})이 '올랐다/내렸다' 바로 앞 — 같은 계열 변화 값 {', '.join(sib)}을(를) 뜻했을 수 있다")
                    else:
                        add('warn', '② 수준/변화', o, f"수준 값({disp})이 '올랐다/내렸다' 바로 앞 — 변화 값이 맞는지")
            if MAGNITUDE_LABEL.search(lab) and d:
                lu = re.search(r'올림|올린|상향|편입|높아지는|증가분', lab)
                ld = re.search(r'내림|내린|하향|편출|낮아지는|감소분', lab)
                if (lu and not ld and d == 'down') or (ld and not lu and d == 'up'):
                    add('warn', '② 부호', o, f"label 방향('{(lu or ld).group(0)}')과 문장 방향이 반대")
        # ② 단위 — 마디 안 단위 낱말(약함)
        cues = window_cues(ctx[-14:], nearest=True) | window_cues(o['after'][:4]) if not o['bare'] else window_cues(ctx)
        for c in cues:
            rec['weak'].setdefault(FAMILY[c], []).append(o['path'])
            if k not in COMPAT[c]:
                add('warn', '② 단위', o, f"문맥 낱말이 {KIND_KO[c]} 값을 기대하는데 값은 {disp}({KIND_KO.get(k, k)})")

        # ⑥(label 속 다른 숫자) — label에 숫자가 여럿이면, 문맥 낱말이 연결된 값 쪽이 아니라 다른 숫자 쪽에 맞는지
        if not o['bare']:
            frags = label_fragments(str(n.get('label') or ''))
            fx = num_float(n.get('v'))
            mine_f = [f for f in frags if fx is not None and fx in f[0]]
            if mine_f and len(frags) > 1:
                cw = words(ctx)
                s_v = max(overlap(words(f[2]), cw) for f in mine_f)
                for vals, fk, before, fraw in frags:
                    if fx in vals:
                        continue
                    s_f = overlap(words(before), cw)
                    if s_f >= 2 and s_f > s_v:
                        add('warn', '⑥ 같은 카드', o, f"문맥 낱말은 label 속 '{fraw}' 쪽에 맞는데 연결된 값은 {disp}")
                        break

        # ① 대상
        if T:
            Ec = ent_set(ctx)
            if Ec and not (T & Ec):
                scope_sent = ent_set(o['sentence'])
                scope_all = scope_sent | ent_set(o['string']) | ent_set(o['subject']) | ent_set(o['desc'])
                tn = '·'.join(sorted(T))
                en = '·'.join(sorted(Ec))
                if o['bare']:
                    if not (T & scope_all):
                        add('warn', '① 대상', o, f'값의 대상은 {tn}인데 같은 덩어리 설명은 {en}')
                elif T & scope_sent:
                    add('warn', '① 대상', o, f'바로 앞 이름은 {en}인데 값의 대상 {tn}은 같은 문장 다른 자리 — 자리가 바뀌었나')
                elif T & scope_all:
                    add('warn', '① 대상', o, f'바로 앞 이름은 {en}, 값의 대상은 {tn}(문장 밖에서만 나옴)')
                else:
                    add(lvl_strong, '① 대상', o, f'바로 앞 이름은 {en}인데 값의 대상은 {tn} — 다른 회사/지표 값이 연결됨')

        # ③ 지표
        ml, mc = metrics(primary_label(n)), metrics(ctx)
        if ml and mc and not (ml & mc) and not any(frozenset((a, b)) in METRIC_OK for a in ml for b in mc):
            add('warn', '③ 지표', o, f"label 지표 {'/'.join(sorted(ml))} ↔ 문장 지표 {'/'.join(sorted(mc))}")

        # ⑥(맞섬 낱말) — 상단/하단·올림/내림 등
        ls, cs = contrast_sides(primary_label(n)), contrast_sides(ctx)
        for i in set(ls) & set(cs):
            if ls[i] != cs[i]:
                want = CONTRAST[i][0 if cs[i] == 'A' else 1]
                sib = [kk for kk in groups.get(group_key(n), []) if kk != key
                       and contrast_sides(primary_label(nums[kk])).get(i) == cs[i]]
                have = CONTRAST[i][0 if ls[i] == 'A' else 1]
                hw = next((w for w in have if w in primary_label(n)), have[0])
                ww = next((w for w in want if w in ctx), want[0])
                if sib and not o['bare']:
                    add('fail', '⑥ 같은 카드', o, f"문장은 '{ww}'인데 값 label은 '{hw}' — 같은 카드의 {', '.join(sib)}"
                        f"({'·'.join(display(nums[s]) for s in sib)})이 맞을 수 있다")
                else:
                    add('warn', '③ 지표', o, f"문장은 '{ww}'인데 값 label은 '{hw}'")

        # ④ 기간
        pctx = (o['subject'] or o['desc']) if o['bare'] else ctx  # 토큰만 있는 칸은 이름 칸(ind·label)의 기간만 — 'line'의 깨짐 조건 기간은 값의 기간이 아니다
        npd, cpd = num_periods(n, base_year), periods(pctx, base_year)
        for cat, ko in (('month', '월'), ('quarter', '분기'), ('fy', '회계연도'), ('year', '해'), ('span', '구간')):
            a = npd.get(cat)
            src_asof = False
            if not a and cat == 'month':
                a, src_asof = npd.get('month_asof'), True
            if a and cpd.get(cat) and not (a & cpd[cat]):
                why = f"문장 {ko} {sorted(cpd[cat])} ↔ 값 {ko} {sorted(a)}{'(asof)' if src_asof else ''}"
                level = 'warn'
                if cat == 'span' and not o['bare']:
                    tail = ctx[-9:]
                    near = {s for s, pat in SPANS if re.search(pat, tail)}
                    sib = [kk for kk in groups.get(group_key(n), []) if kk != key and (num_periods(nums[kk], base_year).get('span') or set()) & near]
                    if near and sib:
                        level = 'fail'
                        why += f" — 같은 계열 {', '.join(sib)}({'·'.join(display(nums[s]) for s in sib)})이 그 구간 값"
                add(level, '④ 기간', o, why)
        # ④ 구간 낱말 바로 뒤 수준 값('한 주 {{n14}}' — n14는 수준, 같은 계열 n13이 한 주 변화) / '지금' 뒤 변화 값
        if not o['bare'] and tok_parts(n)[0]:
            tail = ctx[-9:]
            near = {s_ for s_, pat in SPANS if re.search(pat, tail)}
            sibs = [kk for kk in groups.get(group_key(n), []) if kk != key]
            if near and not npd.get('span') and not is_change(n):
                hit = [kk for kk in sibs if (num_periods(nums[kk], base_year).get('span') or set()) & near]
                if hit:
                    add('fail', '④ 기간', o, f"구간 낱말 바로 뒤에 수준 값 {disp} — 같은 계열 {', '.join(hit)}({'·'.join(display(nums[h]) for h in hit)})이 그 구간 변화 값")
            if re.search(r'지금\s*$', ctx) and is_change(n):
                hit = [kk for kk in sibs if not is_change(nums[kk])]
                if hit:
                    add('warn', '④ 기간', o, f"'지금' 바로 뒤에 변화 값 {disp} — 같은 계열 수준 값 {', '.join(hit)}({'·'.join(display(nums[h]) for h in hit)})이 맞을 수 있다")

        # ⑥ 같은 카드의 다른 값이 더 맞나(같은 문장 안 자리 바뀜 + 안 쓴 형제)
        g = group_key(n)
        if g and len(groups.get(g, [])) > 1:
            mine = fit(n, o, base_year)
            for kk in groups[g]:
                if kk == key:
                    continue
                other = nums[kk]
                theirs = fit(other, o, base_year)
                if theirs - mine >= 3:
                    lw = words(primary_label(other)) - words(primary_label(n))
                    strong = overlap(lw, words(ctx)) >= 2 and not o['bare'] and num_kind(other) == k
                    add('fail' if strong else 'warn', '⑥ 같은 카드', o,
                        f"같은 묶음의 {kk}({display(other)} · {str(other.get('label') or '')[:24]})이 문맥에 더 맞다(점수 {theirs:.1f} > {mine:.1f})")

    # ⑥ 한 문장 안 두 값 자리 바꿈
    by_sent = {}
    for o in occ:
        if not o['bare'] and isinstance(nums.get(o['key']), dict):
            by_sent.setdefault((o['path'], o['sentence']), []).append(o)
    for (_, _), os_ in by_sent.items():
        for i in range(len(os_)):
            for j in range(i + 1, len(os_)):
                a, b = os_[i], os_[j]
                na, nb = nums[a['key']], nums[b['key']]
                if a['key'] == b['key']:
                    continue
                Ta, Tb, Ea, Eb = targets(na), targets(nb), ent_set(a['clause']), ent_set(b['clause'])
                if Ta and Tb and Ea and Eb and Ta & Eb and Tb & Ea and not Ta & Ea and not Tb & Eb:
                    add('fail', '① 대상', a, f"{a['key']}({'·'.join(sorted(Ta))})와 {b['key']}({'·'.join(sorted(Tb))})의 자리가 서로 바뀜 — 바로 앞 이름이 {'·'.join(sorted(Ea))} / {'·'.join(sorted(Eb))}")
                    continue
                if group_key(na) != group_key(nb) or not group_key(na):
                    continue
                now = fit(na, a, base_year) + fit(nb, b, base_year)
                swp = fit(na, b, base_year) + fit(nb, a, base_year)
                if swp - now >= 3:
                    add('warn', '⑥ 자리 바뀜', a, f"{a['key']}와 {b['key']}를 맞바꾸면 문맥에 더 맞다({swp:.1f} > {now:.1f})")

    # ⑤ 같은 nN이 여러 문장에서 다른 단위·방향으로 읽힘
    occ_by_key = {}
    for o in occ:
        occ_by_key.setdefault(o['key'], o)
    for key, rec in per_num.items():
        o = occ_by_key[key]
        if len(rec['strong']) > 1:
            add('fail', '⑤ 여러 문맥', o, '같은 값이 문장마다 다른 단위로 읽힘: ' + ' / '.join(
                f"{f}({', '.join(sorted(set(p)))})" for f, p in rec['strong'].items()))
        elif len(set(rec['strong']) | set(rec['weak'])) > 1:
            add('warn', '⑤ 여러 문맥', o, '같은 값의 문맥 단위 낱말이 서로 다름: ' + ' / '.join(
                sorted(set(rec['strong']) | set(rec['weak']))))
        if len(rec['dir']) > 1 and is_change(nums[key]):
            add('fail', '⑤ 여러 문맥', o, "같은 변화 값을 한 곳은 '올랐다', 다른 곳은 '내렸다'로 씀: " + ' / '.join(
                f"{d}({', '.join(sorted(set(p)))})" for d, p in rec['dir'].items()))

    fails = [f for f in findings if f['level'] == 'fail']
    warns = [f for f in findings if f['level'] == 'warn']
    return fails, warns


# ───────────────────────── 실행 ─────────────────────────
def table(rows):
    head = ['판정', '규칙', '토큰', '칸', '문장 일부', 'nums', '까닭']
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for r in rows:
        cells = ['실패' if r['level'] == 'fail' else '경고', r['rule'], r['tok'], r['path'], r['sentence'], r['num'], r['why']]
        out.append('| ' + ' | '.join(str(c).replace('|', '/').replace('\n', ' ') for c in cells) + ' |')
    return '\n'.join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description='석코노미 숫자 연결 검사(글 속 {{nN}} ↔ nums 대조)')
    ap.add_argument('paths', nargs='+', help='호 JSON 경로')
    ap.add_argument('--json', help='결과를 JSON으로 저장')
    ap.add_argument('--quiet', action='store_true', help='경고 표는 빼고 실패만')
    a = ap.parse_args(argv)
    report, total_fail = {}, 0
    for p in a.paths:
        with open(p, encoding='utf-8') as f:
            issue = json.load(f)
        fails, warns = check(issue)
        total_fail += len(fails)
        report[p] = {'fails': fails, 'warns': warns}
        ntok = len(occurrences(issue))
        print(f'## {p} — 토큰 자리 {ntok}곳 · nums {len(issue.get("nums") or {})}개 · 실패 {len(fails)} · 경고 {len(warns)}')
        rows = fails + ([] if a.quiet else warns)
        if rows:
            print(table(rows))
        print()
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    print(f'합계: 실패 {total_fail} — ' + ('통과' if not total_fail else '발행 전 고칠 것'))
    return 0 if not total_fail else 1


if __name__ == '__main__':
    sys.exit(main())
