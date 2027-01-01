#!/usr/bin/env python3
"""Seoks Daily 경제 지표: 후보 서른둘 가운데 그날 볼 다섯을 코드가 고른다(AI 안 부름).
1/1 09:04 석스님 "새로 지표가 나왔는데 중요하다던데, 움직임이 평균 이동 폭을 넘어서 크게 오르거나 빠졌다거나, 금리같은 경우 일정 기준선 부근이라거나 … 코드화 해서 걸리는 것들을 추리고 그 중 오늘 내가 알아야 할 가장 핵심 5가지"

  python3 core/daily/indic.py --hub . --out <indic.json> [--day 2027-01-02] [--old <앞 indic.json>] [--keep <받은 자료.json>]
  python3 core/daily/indic.py --hub . --back 120 [--keep <받은 자료.json>]     지난 날마다 무엇이 뽑혔을지 본다
  python3 core/daily/indic.py selftest

고르는 법은 core/daily/INDIC.md. 카드마다 `pick`(왜 뽑혔나의 갈래)과 `now`(그 까닭 한 줄)는 코드가 쓰고, `why`는 초안이라 글 쓰는 이가 그날 이야기로 고쳐 쓴다.
원천: 야후, FRED와 ALFRED(키 없음), 허브 core/series. 못 받은 지표는 후보에서 빠지고 `bad`에 남는다. 값은 지어내지 않는다.
`stat`은 글 쓰는 이가 셈하지 않게 하는 숫자다(화면에는 안 나온다). 결과는 비공개 장부에만 쓴다.
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

N = 120   # 그림에 쓰는 날 수(약 여섯 달). 다달이 나오는 것은 36달
MOVE = 10   # 3년 자리가 28일 새 이만큼 넘게 움직여야 달라졌다고 본다. 유동성과 심리 탭(flow.py)과 같은 값
BACK = 12   # 발표되는 지표를 몇 번 앞 발표까지 받나(--back일 때는 더 받는다). ALFRED는 한 번에 열두 판까지만 준다
ROLL = 12   # 어제까지 무엇이 나갔는지 알려고 앞에서부터 다시 골라 보는 날 수
DAY = dt.timedelta(days=1)


def D(s):
    return dt.date.fromisoformat(s)


def get(u):
    h = {'Accept': '*/*'} if 'stlouisfed' in u else {'User-Agent': 'Mozilla/5.0'}   # FRED는 브라우저 이름을 대면 끊는다
    for k in range(3):   # FRED는 이름이 맞아도 가끔 끊는다
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=25) as r:
                return r.read().decode('utf-8', 'replace')
        except OSError:
            if k == 2:
                raise


def table(t):
    """CSV를 열마다 [(날짜, 값)]으로"""
    R = list(csv.reader(io.StringIO(t)))
    if not R or 'date' not in R[0][0].lower():
        raise ValueError('표가 아님')
    return [[(r[0], float(r[i])) for r in R[1:] if len(r) > i and r[i] not in ('', '.')] for i in range(1, len(R[0]))]


def fred(sid, _h):
    """날마다 나오는 것. 그날 값은 다음 날 아침(한국은 이틀 뒤 아침)에 보인다"""
    since = (dt.date.today() - dt.timedelta(days=1500)).isoformat()
    return {'rows': table(get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}'))[0], 'lag': 1 if sid == 'DFEDTARU' else 2}


def alfred(sid, _h):
    """발표되는 것. 발표된 날마다 그때 보이던 표를 함께 받아, 처음 나온 값과 나온 날을 안다"""
    V = sorted(set(re.findall(r'20\d\d-\d\d-\d\d', get(f'https://alfred.stlouisfed.org/series/downloaddata?seid={sid}'))))
    V = [v for v in V if v <= dt.date.today().isoformat()][-BACK:]
    since = (dt.date.today() - dt.timedelta(days=2000)).isoformat()
    out = []
    for k in range(0, len(V), 12):
        W = V[k:k + 12]
        j = lambda x, W=W: ','.join([x] * len(W))
        T = table(get(f'https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={j(sid)}&cosd={j(since)}&vintage_date={",".join(W)}'))
        if len(T) != len(W):
            raise ValueError(f'판 {len(W)}개 가운데 {len(T)}개만 옴')
        out += zip(W, T)
    return {'vint': out}


def yahoo(sym, _h):
    j = json.loads(get(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5y&interval=1d'))['chart']['result'][0]
    z, d = ZoneInfo(j['meta'].get('exchangeTimezoneName') or 'America/New_York'), {}   # gmtoffset은 지금 것이라 여름의 선물 날짜가 하루씩 밀린다
    for t, c in zip(j['timestamp'], j['indicators']['quote'][0]['close']):
        if c is not None:
            x = dt.datetime.fromtimestamp(t, z).date()
            if x.weekday() < 5:
                d[x.isoformat()] = round(c, 4)
    return {'rows': sorted(d.items()), 'lag': 1, 'name': j['meta'].get('shortName') or ''}


def rolled(a, b):
    """이어 붙인 선물 a가 지금 달 b로 갈아탄 날과, 그 앞날 두 달의 값 차이. 그만큼은 오른 것이 아니다"""
    b, out = dict(b), {}
    for x, y in list(zip(a, a[1:]))[-25:]:
        if x[0] in b and y[0] in b and abs(y[1] - b[y[0]]) < 1e-6 * y[1] < abs(x[1] - b[x[0]]):
            out = {y[0]: round(b[x[0]] - x[1], 4)}
    return out


def future(pair, h):
    """선물은 달이 바뀌는 날 값이 저절로 뛴다. 지금 달의 값을 따로 받아 같은 달끼리 견준다. 같은 것을 담은 펀드와 하루 오르내림이 5%p 넘게 다르면 그날은 움직임으로 세지 않는다"""
    sym, fund, mkt = pair.split('|')
    a, b = yahoo(sym, h), yahoo(fund, h)['rows']
    m = re.search(r'([A-Z][a-z]{2})[- ](\d\d)$', a['name'])
    code = dict(zip('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(), 'FGHJKMNQUVXZ'))
    if not m or m[1] not in code:
        raise ValueError(f"몇 월 것인지 모름: {a['name']}")
    a = a['rows']
    gap = rolled(a, yahoo(f'{sym[:2]}{code[m[1]]}{m[2]}.{mkt}', h)['rows'])
    pct = lambda s: {y[0]: 100 * (y[1] / (x[1] + gap.get(y[0], 0)) - 1) for x, y in zip(s, s[1:])}
    p, q = pct(a), {y[0]: 100 * (y[1] / x[1] - 1) for x, y in zip(b, b[1:])}
    return {'rows': a, 'lag': 1, 'gap': gap, 'jump': [d for d in p if d in q and abs(p[d] - q[d]) > 5]}


def holes(R):
    """야후가 하루를 빠뜨리면 이틀 치가 하루로 보인다. 다른 지표의 절반 넘게 나온 날이 비어 있으면 그다음 날은 움직임으로 세지 않는다"""
    Y = [i for i, r in R.items() if 'bad' not in r and BY[i]['src'][0] in (yahoo, future)]
    have = {i: {d for d, _ in R[i]['rows'][-60:]} for i in Y}
    if len(Y) < 4:
        return
    first = max(min(x) for x in have.values())
    every = {d for d in set().union(*have.values()) if d >= first and sum(d in x for x in have.values()) > len(Y) / 2}
    for i in Y:
        d = sorted(have[i])
        R[i]['jump'] = (R[i].get('jump') or []) + [b for a, b in zip(d, d[1:]) if any(a < e < b for e in every)]


def hub(path, name):
    with open(os.path.join(path, 'core', 'series', name), encoding='utf-8') as f:
        return json.load(f)


def fg(_s, h):
    return {'rows': sorted((d, r['fg']) for d, r in hub(h, 'us_sentiment.json')['data'].items() if r.get('fg') is not None), 'lag': 1}


def gdpnow(_s, h):
    d = {}
    for day, q, v in hub(h, 'us_nowcast.json')['snap']:   # 분기가 바뀌면 처음부터 다시 잰 값이라 지금 분기만 이어 본다
        d.setdefault(q, {})[day] = v
    s = sorted(d[max(d)].items())
    return {'rows': [r for k, r in enumerate(s) if not k or r[1] != s[k - 1][1]], 'lag': 1, 'step': 1}


# 꾸밈: 받은 값을 화면에 쓰는 값으로
def yoy(s):
    m = dict(s)
    return [(d, 100 * (v / m[p] - 1)) for d, v in s if (p := f'{int(d[:4]) - 1}{d[4:]}') in m]


def mom(s):
    return [(b[0], 100 * (b[1] / a[1] - 1)) for a, b in zip(s, s[1:])]


def jobs(s):
    return [(b[0], (b[1] - a[1]) / 10) for a, b in zip(s, s[1:])]   # 천 명 → 만 명


def by(k):
    return lambda s: [(d, v / k) for d, v in s]


# 한 줄: id, 이름, 묶음(한 묶음에서 하나만), 중요도, 단위, 바뀐 폭의 단위, 소수 자리, 받는 법, 부담이 되는 쪽(hi 높을 때, lo 낮을 때, 없으면 가리지 않음), 기준선, 무엇을 재나, 주식에 어떤 뜻인가
C = lambda *a, **k: dict(zip(('id', 'n', 'g', 'w', 'u', 'cu', 'dp', 'src', 'bad', 'lines', 'mean', 'so'), a), **k)
CARDS = [
    C('t10', '미국 10년물 금리', '금리', 1.15, '%', '%p', 2, (yahoo, '%5ETNX'), 'hi', {4.5: '', 5: '', 5.5: ''}, '미국 정부가 10년 동안 돈을 빌릴 때 내는 이자다.', '오르면 먼 훗날의 이익을 보고 사는 성장주가 눌리기 쉽다.'),
    C('t2', '미국 2년물 금리', '금리', 1, '%', '%p', 2, (fred, 'DGS2'), 'hi', {4.5: '', 5: ''}, '시장이 내다보는 앞으로 2년의 기준금리에 가깝다.', '오르면 금리를 더 올린다고 보는 사람이 늘었다는 뜻이다.'),
    C('real', '10년 실질금리', '금리', 1, '%', '%p', 2, (fred, 'DFII10'), 'hi', {2.5: '', 3: ''}, '10년물 금리에서 물가를 뺀 진짜 이자다.', '오르면 금과 비싼 성장주가 함께 눌리기 쉽다.'),
    C('curve', '장단기 금리 차', '금리', .9, '%p', '%p', 2, (fred, 'T10Y2Y'), None, {0: '뒤집히는 선'}, '10년물 금리에서 2년물 금리를 뺀 값이다.', '0 아래로 뒤집힌 뒤에는 경기가 식은 때가 많았다.'),
    C('mort', '30년 주택대출 금리', '금리', .7, '%', '%p', 2, (alfred, 'MORTGAGE30US'), 'hi', {7: ''}, '미국에서 집을 살 때 30년 동안 내는 이자다.', '오르면 집 거래가 줄어 주택과 가구 회사의 매출이 눌린다.', per='주'),
    C('fed', '미국 기준금리 상단', '정책', 1.5, '%', '%p', 2, (fred, 'DFEDTARU'), 'hi', {}, '연준이 정하는 하루짜리 금리의 위쪽 끝이다.', '다른 모든 금리의 바닥이 된다.', step='fed'),
    C('hy', '하이일드 스프레드', '신용', 1.1, '%', '%p', 2, (fred, 'BAMLH0A0HYM2'), 'hi', {3: '', 4: '', 5: ''}, '신용이 낮은 회사가 국채보다 더 내는 이자다.', '벌어지면 빚 많은 중소형주가 먼저 흔들리기 쉽다.', by=', ICE BofA, FRED'),
    C('ig', '투자등급 스프레드', '신용', .9, '%', '%p', 2, (fred, 'BAMLC0A0CM'), 'hi', {1: ''}, '튼튼한 회사가 국채보다 더 내는 이자다.', '벌어지면 빚을 내 투자하는 큰 회사의 비용이 늘어난다.', by=', ICE BofA, FRED'),
    C('vix', 'VIX', '불안', 1.1, '', '', 2, (yahoo, '%5EVIX'), 'hi', {20: '불안이 커졌다고 보는 선', 30: '겁에 질렸다고 보는 선'}, '한 달 동안 주가가 얼마나 출렁일지 시장이 내다본 수치다.', '20을 넘으면 불안이 커진 것으로 본다.', by=', Cboe'),
    C('move', '채권 변동성 MOVE', '불안', .95, '', '', 1, (yahoo, '%5EMOVE'), 'hi', {100: '채권 시장이 불안하다고 보는 선'}, '국채 금리가 얼마나 출렁일지 시장이 내다본 수치다.', '오르면 주식의 값을 매기는 자도 함께 흔들린다.', by=', ICE'),
    C('fg', '공포와 탐욕', '불안', 1, '점', '점', 0, (fg, ''), 'both', {25: '아주 겁먹은 선', 75: '아주 들뜬 선'}, '0은 공포, 100은 탐욕이다.', '양쪽 끝에서는 주가가 반대로 움직인 때가 많았다.', by=', CNN'),
    C('usd', '달러 지수', '환율', 1, '', '', 2, (yahoo, 'DX-Y.NYB'), 'hi', {100: '', 105: '', 110: ''}, '유로와 엔 등 여섯 통화와 견준 달러의 가치다.', '오르면 해외에서 버는 몫이 큰 빅테크의 매출이 달러로는 줄어든다.', by=', ICE'),
    C('krw', '원/달러 환율', '환율', .95, '원', '원', 0, (yahoo, 'KRW%3DX'), None, {1300: '', 1400: '', 1500: ''}, '1달러를 사는 데 드는 원화다.', '오르면 이미 산 미국 주식은 원화로 불어나고, 새로 살 때는 비싸진다.'),
    C('jpy', '엔/달러 환율', '환율', .9, '엔', '엔', 1, (yahoo, 'JPY%3DX'), None, {150: '', 160: ''}, '1달러를 사는 데 드는 엔화다.', '갑자기 내리면 엔을 빌려 산 미국 주식이 한꺼번에 팔릴 수 있다.'),
    C('wti', '서부 텍사스 원유', '에너지', 1.05, '달러', '달러', 1, (future, 'CL%3DF|USO|NYM'), 'hi', {60: '', 80: '', 100: ''}, '미국에서 사고파는 원유 한 통의 값이다.', '오르면 물가와 금리가 따라 오르고 항공과 소비 회사의 비용이 늘어난다.'),
    C('gold', '금', '금속', .85, '달러', '달러', 0, (future, 'GC%3DF|GLD|CMX'), None, {}, '금 1온스의 값이다.', '주식과 함께 떨어지면 현금을 마련하려고 파는 때일 수 있다.'),
    C('cu', '구리', '금속', .85, '달러', '달러', 2, (future, 'HG%3DF|CPER|CMX'), None, {}, '구리 1파운드의 값이다.', '공장과 전력망이 늘 때 먼저 오르는 편이다.'),
    C('btc', '비트코인', '위험 자산', .7, '달러', '달러', 0, (yahoo, 'BTC-USD'), None, {}, '위험을 지려는 돈이 먼저 드나드는 곳이다.', '크게 내리면 거래소와 비트코인을 가진 회사가 먼저 흔들린다.'),
    C('job', '새 일자리', '고용', 1.4, '만 명', '만 명', 1, (alfred, 'PAYEMS', jobs), 'lo', {0: '일자리가 줄기 시작하는 선'}, '농업을 뺀 미국 회사와 정부의 일자리가 한 달 새 늘어난 수다.', '줄면 소비가 식고, 연준이 금리를 올리기 어려워진다.', per='달', plus=1),
    C('un', '실업률', '고용', 1.3, '%', '%p', 1, (alfred, 'UNRATE'), 'hi', {4.5: '', 5: ''}, '일하려는 사람 가운데 일자리가 없는 사람의 몫이다.', '빠르게 오르면 경기가 꺾이는 신호로 본다.', per='달'),
    C('claim', '새 실업수당 신청', '고용', .7, '만 명', '만 명', 1, (alfred, 'ICSA', by(1e4)), 'hi', {25: '해고가 늘었다고 보는 선'}, '한 주 동안 실업수당을 새로 신청한 사람 수다.', '해고가 느는지 가장 빨리 보여 준다.', per='주'),
    C('jolts', '빈 일자리', '고용', 1, '만 개', '만 개', 0, (alfred, 'JTSJOL', by(10)), 'lo', {}, '회사가 사람을 구하고 있는 자리의 수다.', '줄면 임금이 덜 오르고, 소비도 느려질 수 있다.', per='달'),
    C('core', '근원 소비자물가', '물가', 1.45, '%', '%p', 1, (alfred, 'CPILFESL', yoy), 'hi', {3: ''}, '식품과 에너지를 뺀 물가가 1년 전보다 오른 폭이다.', '높으면 연준이 금리를 내리기 어렵다.', per='달'),
    C('cpi', '소비자물가', '물가', 1.35, '%', '%p', 1, (alfred, 'CPIAUCSL', yoy), 'hi', {3: '', 4: ''}, '미국 소비자가 사는 물건과 서비스가 1년 전보다 오른 폭이다.', '높으면 연준이 금리를 내리기 어렵다.', per='달'),
    C('pce', '근원 개인소비 물가', '물가', 1.25, '%', '%p', 1, (alfred, 'PCEPILFE', yoy), 'hi', {3: ''}, '연준이 2%를 목표로 가장 눈여겨보는 물가다.', '2%에서 멀수록 금리가 높게 머문다.', per='달'),
    C('ppi', '생산자물가', '물가', 1, '%', '%p', 1, (alfred, 'PPIFIS', yoy), 'hi', {}, '회사가 물건을 넘길 때 받는 값이 1년 전보다 오른 폭이다.', '소비자물가보다 먼저 움직일 때가 있다.', per='달'),
    C('bei', '5년 기대 물가', '물가', .85, '%', '%p', 2, (fred, 'T5YIE'), 'hi', {2: '', 2.5: '', 3: ''}, '채권 시장이 내다보는 앞으로 5년의 평균 물가다.', '오르면 금리가 내려갈 여지가 줄어든다.'),
    C('sales', '소매판매', '경기', 1.15, '%', '%p', 1, (alfred, 'RSAFS', mom), 'lo', {0: '소비가 줄기 시작하는 선'}, '미국 가게와 온라인의 매출이 한 달 새 늘어난 폭이다.', '줄면 유통과 여가 회사의 다음 실적이 약해질 수 있다.', per='달', plus=1),
    C('gdp', '미국 성장률', '경기', 1.1, '%', '%p', 1, (alfred, 'A191RL1Q225SBEA'), 'lo', {0: '경제가 줄기 시작하는 선'}, '한 분기 성장을 1년 속도로 바꾼 값이다.', '회사 전체의 매출이 늘 바탕이 된다.', per='분기', plus=1),
    C('now', '이번 분기 성장 추정', '경기', 1, '%', '%p', 1, (gdpnow, ''), 'lo', {0: '경제가 줄기 시작하는 선', 1: ''}, '애틀랜타 연준이 나온 지표로 이번 분기 성장률을 미리 셈한 값이다.', '빠르게 내리면 경기에 기대는 회사부터 약해질 수 있다.', plus=1),
    C('ip', '산업생산', '경기', .85, '%', '%p', 1, (alfred, 'INDPRO', mom), 'lo', {0: ''}, '공장과 광산, 발전소의 생산이 한 달 새 늘어난 폭이다.', '줄면 산업재와 소재 회사의 주문이 약해질 수 있다.', per='달', plus=1),
    C('house', '새로 짓는 집', '경기', .85, '만 채', '만 채', 0, (alfred, 'HOUST', by(10)), 'lo', {}, '한 달에 짓기 시작한 집을 1년 수로 바꾼 값이다.', '줄면 건설 자재와 가전 회사의 매출이 뒤따라 줄기 쉽다.', per='달'),
]
BY = {c['id']: c for c in CARDS}


def load(h, keep=None):
    """원천을 모두 받는다. 못 받은 것은 이유만 남긴다"""
    if keep and os.path.exists(keep):
        with open(keep, encoding='utf-8') as f:
            return json.load(f)
    def one(c):
        try:
            return c['id'], c['src'][0](c['src'][1], h)
        except Exception as e:  # noqa: BLE001  한 지표가 막혀도 나머지는 나간다
            return c['id'], {'bad': f'{type(e).__name__} {e}'[:120]}
    with ThreadPoolExecutor(6) as p:
        R = dict(p.map(one, CARDS))
    holes(R)
    if keep:
        with open(keep, 'w', encoding='utf-8') as f:
            json.dump(R, f)
    return R


def asof(c, r, day):
    """그날(한국 아침)에 보이던 값. 돌려주는 것: 줄, 마지막 값이 처음 보인 날"""
    if 'vint' in r:
        V = [(D(v) + DAY, s) for v, s in r['vint'] if D(v) + DAY <= day and s]
        if not V:
            return [], None
        last = V[-1][1][-1][0]
        seen = next(k for k, s in V if s[-1][0] >= last)
        seen = None if seen == V[0][0] else seen   # 받은 것 가운데 첫 판이면 언제 나왔는지 모른다
        f = c['src'][2] if len(c['src']) > 2 else None
        s = V[-1][1]
        return [(d, round(v, 4)) for d, v in (f(s) if f else s)], seen
    k = dt.timedelta(days=r['lag'])
    s = [x for x in r['rows'] if D(x[0]) + k <= day]
    if not s:
        return [], None
    d = D(s[-1][0])
    if c.get('step') == 'fed':   # 바뀐 날만 새 소식이다
        d = next((D(b[0]) for a, b in zip(reversed(s[:-1]), reversed(s)) if a[1] != b[1]), D(s[0][0]))
    return s, d + k


def mean(a):
    a = list(a)
    return sum(a) / len(a) if a else 0


def num(x, dp, plus=False):
    return (('+' if plus and round(x, dp) > 0 else '−' if round(x, dp) < 0 else '') + f'{abs(x):,.{dp}f}')


def eul(t):
    """을, 를"""
    e = t[-1]
    return ('을' if (ord(e) - 0xAC00) % 28 else '를') if '가' <= e <= '힣' else '를' if e in '%p2459' else '을'


def md(d):
    return f'{d.month}월 {d.day}일'


def judge(c, s, seen, day, jump=(), gap=None):
    """세 기준의 점수와 까닭. 점수는 견주려고만 쓰고 화면에는 내지 않는다"""
    slow = bool(c.get('per'))
    gap = gap or {}
    v, p, last = s[-1][1], s[-2][1] + gap.get(s[-1][0], 0), D(s[-1][0])
    p5 = s[-6][1] + sum(gap.get(x[0], 0) for x in s[-5:]) if len(s) > 5 else v
    step = bool(c.get('step'))
    W = s[-37:] if slow else s[-251:]
    a1 = mean(abs(b[1] - a[1]) for a, b in zip(W, W[1:])) or 1e-9
    a5 = mean(abs(b[1] - a[1]) for a, b in zip(W, W[5:])) or 1e-9
    fresh = (day - seen).days if seen else 99   # 0이면 오늘 아침에 처음 보는 값
    r1, r5 = abs(v - p) / a1, abs(v - p5) / a5
    skip = [x[0] in jump for x in s[-5:]]
    u, dp = c['cu'] or c['u'], c['dp']
    out = []
    up, down = ('늘었다', '줄었다') if u.startswith('만') else ('올랐다', '내렸다')   # 사람과 집은 수가 는다
    told = seen and seen - DAY
    if c.get('step') == 'fed':
        p = next((x[1] for x in reversed(s) if x[1] != v), v)   # 바뀌기 앞의 금리
        while told.weekday() != 2:   # 시행일 앞의 수요일이 결정한 날이다
            told -= DAY
    # 1. 새로 나온 것: 발표되는 지표만. 나온 날 아침이 가장 크고 며칠 안에 사라진다
    if (slow or c.get('step') == 'fed') and fresh < 7:
        decay = ([1, .3, 0, 0, 0, 0, 0] if c.get('per') == '주' else [1, .55, .4, .3, .2, .12, .08])[fresh]
        moved = f"앞선 값보다 {num(abs(v - p), dp)}{u} {up if v > p else down}" if round(v, dp) != round(p, dp) else '앞선 값과 같다'
        out.append((3 * decay * (1 + min(r1, 2) / 4), '새로 나옴', f'{md(told)} 발표, {moved}'))
    # 2. 평소보다 크게 움직인 것: 하루는 오늘 처음 보는 값일 때만. 장이 쉰 날 아침에는 닷새로 본다
    if not slow and c.get('step') != 'fed':
        if fresh == 0 and r1 >= 1.5 and not skip[-1]:
            out.append((min(r1 - 1, 3), '크게 움직임', f"하루 {num(abs(v - p), dp)}{u} {'올라' if v > p else '내려'} 평소의 {r1:.2g}배"))
        if r5 >= 1.5 and len(s) > 5 and not any(skip):
            out.append(((.75 if fresh == 0 else 1) * min(r5 - 1, 2.5), '크게 움직임', f"닷새 {num(abs(v - p5), dp)}{u} {'올라' if v > p5 else '내려'} 평소의 {r5:.2g}배"))
    # 3. 기준선 가까이: 평소 이틀 치 움직임 안이면 가깝다. 막 넘었으면 더 크다. 다달이 나오는 것은 나온 주에만
    if c['lines'] and (not slow or fresh < 7):
        k = .3 if slow else 1
        for L in c['lines']:
            gap = abs(v - L)
            L_ = f"{num(L, 0 if L == int(L) else 1)}{c['u']}"
            T = s[-21:]
            times = sum((x[1] - L) * (y[1] - L) < 0 for x, y in zip(T, T[1:]))   # 스무 날 사이 여러 번 오르내린 선은 새 소식이 아니다
            if (p - L) * (v - L) < 0 and round(v, dp) != L and fresh < (7 if slow else 3):
                out.append((k * 2 / (1 if slow else max(times, 1)), '기준선 가까이', f"{L_}{eul(L_)} {'넘어섰다' if v > L else '밑돌았다'}"))
            elif gap < 2 * a1:
                out.append((k * 1.3 * (1 - gap / (2 * a1)), '기준선 가까이', f"{L_}까지 {num(gap, dp)}{u} 남았다" if round(gap, dp) else f'기준선 {L_}에 닿았다'))
    # 한 해 동안의 끝에 닿은 것도 기준선으로 본다
    Y = [x for _, x in s[-252:]] if not slow and not step else []
    if len(Y) > 200 and v in (max(Y), min(Y)):
        again = sum(x in (max(Y[:len(Y) - 10 + i]), min(Y[:len(Y) - 10 + i])) for i, x in enumerate(Y[-10:-1], 1))   # 열흘 사이 벌써 몇 번 닿았나
        out.append(((1.1 if fresh == 0 else .6) / (1 + again / 3), '기준선 가까이', f"1년 사이 가장 {'높다' if v == max(Y) else '낮다'}"))
    R = [x for _, x in s[-36:]] if slow else [x for _, x in s[-756:]]
    rank = 100 * sum(x <= v for x in R) / len(R)
    lev = (.4 if max(rank, 100 - rank) >= 80 else .1) * abs(rank - 50) / 50 if not step and (not slow or fresh < 7) else 0
    if lev and len(R) > 30:
        out.append((lev, '높은 자리' if rank > 50 else '낮은 자리', f"지난 3년 가운데 {'위쪽' if rank > 50 else '아래쪽'} {max(1, round(100 - rank if rank > 50 else rank))}%에 있다"))
    if not out:
        return 0, None, None, False
    out.sort(key=lambda x: -x[0])
    hot = fresh == 0 and (out[0][1] == '새로 나옴' or r1 >= 2 and not slow)
    # 가장 큰 까닭이 이끌고 나머지는 거든다
    return c['w'] * (out[0][0] + .4 * sum(x[0] for x in out[1:])), out[0][1], out[0][2], hot


def choose(R, day, past):
    """그날의 다섯. past는 앞 날들의 다섯(최근이 끝). 한 묶음에서 하나, 앞 닷새에 나온 만큼 물러나되, 오늘 새 일이 있으면 그대로 둔다"""
    L = []
    for c in CARDS:
        r = R.get(c['id']) or {}
        if 'bad' in r or not r:
            continue
        s, seen = asof(c, r, day)
        if len(s) < 7 or not c.get('per') and not c.get('step') and (day - D(s[-1][0])).days > 5:   # 묵은 값은 오늘의 지표가 아니다
            continue
        sc, k, why, hot = judge(c, s, seen, day, r.get('jump') or (), r.get('gap'))
        if not k:
            continue
        G = [[BY[i]['g'] for i in P] for P in past[-5:]]   # 같은 묶음의 다른 이름으로 바꿔 나와도 되풀이로 센다
        run = sum(c['g'] in P for P in G)
        swap = .3 if past and c['g'] in G[-1] and c['id'] not in past[-1] else 0
        L.append((sc - (0 if hot else .25 * run + swap), c, s, seen, k, why, run))
    L.sort(key=lambda x: -x[0])
    out, used = [], set()
    for x in L:
        if x[1]['g'] not in used:
            used.add(x[1]['g'])
            out.append(x)
        if len(out) == 5:
            break
    return out, L


def roll(R, day, n=ROLL):
    past = []
    for i in range(n, 0, -1):
        past.append([x[1]['id'] for x in choose(R, day - i * DAY, past)[0]])
    return past


def ago(s, n=28):
    """n일 전까지 나온 마지막 값"""
    d = (D(s[-1][0]) - dt.timedelta(days=n)).isoformat()
    return next((r for r in reversed(s) if r[0] <= d), None)


def stat(s, dp, slow):
    """그린 기간 안의 자리, 5거래일과 한 달(28일, 유동성과 심리 탭과 같은 날) 전, 가장 높은 날과 낮은 날, 3년 안의 자리"""
    h = s[-36:] if slow else s[-N:]
    v = [x for _, x in h]
    far = lambda k: [h[-1 - k][0], round(v[-1] - v[-1 - k], dp)] if len(h) > k else None
    a = ago(s)
    y3 = [x for _, x in (s[-36:] if slow else s[-756:])]
    ok = len(y3) > (30 if slow else 600)
    rk = lambda x: round(100 * sum(y <= x for y in y3) / len(y3))
    return {'rank': round(100 * sum(x <= v[-1] for x in v) / len(v)), 'd5': None if slow else far(5), 'm1': a and [a[0], round(s[-1][1] - a[1], dp)], 'hi': max(h, key=lambda r: r[1]), 'lo': min(h, key=lambda r: r[1]),
            'avg': round(sum(v) / len(v), max(dp, 1)), 'rank3y': rk(v[-1]) if ok else None, 'was3y': rk(a[1]) if ok and a else None}


def side(i, v, t):
    """주식에 부담인가. 수준이 먼저고, 한 달 변화는 뚜렷할 때만 판정을 누그러뜨린다. 견주는 기간(3년), 한 달(28일), 뚜렷함(10)은 유동성과 심리 탭과 같다.
    부담: 3년 가운데 나쁜 쪽 4분의 1에 있고, 한 달 새 자리가 10 넘게 풀리지 않음. VIX는 20, MOVE는 100 이상도 부담.
    안심: 3년의 가운데보다 좋은 쪽에 있고, 한 달 새 자리가 10 넘게 나빠지지 않음. 나머지는 가운데.
    공포와 탐욕은 이미 1년과 견준 점수라 25 이하와 75 이상만 부담. 오르내림이 회사마다 달리 닿는 것(환율, 금, 구리 등)과 3년 자료가 없는 것은 가운데."""
    b = BY[i]['bad']
    if b == 'both':
        return '부담' if v <= 25 or v >= 75 else '가운데'
    if i == 'vix' and v >= 20 or i == 'move' and v >= 100:
        return '부담'
    r, was = t['rank3y'], t['was3y']
    if r is None or was is None or not b:
        return '가운데'
    if b == 'lo':
        r, was = 100 - r, 100 - was
    return '부담' if r >= 75 and r - was > -MOVE else '안심' if r <= 50 and r - was < MOVE else '가운데'


def where(t):
    r = t['rank3y']
    if r is None:
        return ''
    k = ['', '하나', '둘', '셋', '넷', '다섯', '여섯', '일곱', '여덟', '아홉'][min(9, max(r, 100 - r) // 10)]
    return '지난 3년의 가운데쯤이다.' if 35 < r < 65 else f"지난 3년의 열에 {k}보다 {'높다' if r > 50 else '낮다'}."


def label(c, s):
    """언제의 값인가"""
    d = D(s[-1][0])
    if c.get('per') == '달':
        return f'{d.month}월 치'
    if c.get('per') == '분기':
        return f'{(d.month + 2) // 3}분기'
    if c.get('per') == '주':
        return f'{md(d)} 주'
    return md(d)


def card(x, gap=None):
    _, c, s, seen, k, why, run = x
    slow, dp = bool(c.get('per')), c['dp']
    h = s[-36:] if slow else s[-N:]
    v, t = s[-1][1], stat(s, dp, slow)
    if t['d5'] and gap:
        t['d5'][1] = round(t['d5'][1] - sum(gap.get(r[0], 0) for r in s[-5:]), dp)
    near = [L for L in sorted(c['lines'], key=lambda L: abs(L - v)) if min(y for _, y in h) <= L <= max(y for _, y in h)][:1]
    o = {'id': c['id'], 'n': c['n'], 'v': num(v, dp, c.get('plus')), 'u': c['u'], 'chg': round(v - (next((b for _, b in reversed(s) if b != v), v) if c.get('step') == 'fed' else s[-2][1]) - (gap or {}).get(s[-1][0], 0), dp), 'cu': c['cu'], 'dp': dp, 'date': s[-1][0], 'dl': label(c, s),
         'pick': k, 'now': why, 'hist': [[d, round(y, max(dp, 2))] for d, y in h], 'by': c.get('by', ''), 'per': c.get('per', '날'),
         'rule': [{'v': L, 't': num(L, 0 if L == int(L) else 1)} for L in ((25, 75) if c['id'] == 'fg' else near)], 'why': ' '.join(filter(None, [c['mean'], where(t), c['so']])), 'stat': {**t, 'run': run}}
    o['side'] = side(c['id'], v, t)
    return o


def selftest():
    c = BY['t10']
    day = dt.date(2027, 1, 1)
    days = [(day - (400 - i) * DAY) for i in range(400)]
    base = [(d.isoformat(), 4.2 + .02 * (i % 2)) for i, d in enumerate(days) if d.weekday() < 5]
    hit = base[:-1] + [(base[-1][0], 4.35)]
    s, seen = asof(c, {'rows': hit, 'lag': 1}, day)
    assert judge(c, s, seen, day)[1] == '크게 움직임' and seen == day
    assert judge(c, [(d, v + .27) for d, v in base], day, day)[2].startswith('4.5%까지'), '기준선'
    assert [eul(x) for x in ('5%', '20', '25점', '80달러', '1,400원')] == ['를', '을', '을', '를', '을']
    u = BY['un']
    v = {'vint': [('2026-11-06', [[f'20{24 + i // 12}-{i % 12 + 1:02d}-01', 4.1] for i in range(34)]), ('2026-12-04', [[f'20{24 + i // 12}-{i % 12 + 1:02d}-01', 4.1 if i < 34 else 4.0] for i in range(35)])]}
    s, seen = asof(u, v, dt.date(2026, 12, 5))
    assert s[-1] == ('2026-11-01', 4.0) and seen == dt.date(2026, 12, 5)
    assert judge(u, s, seen, seen)[1:] == ('새로 나옴', '12월 4일 발표, 앞선 값보다 0.1%p 내렸다', True)
    assert asof(u, v, dt.date(2026, 12, 4))[0][-1][0] == '2026-10-01', '나오기 전 값은 쓰지 않는다'
    assert side('job', -.6, {'rank3y': 5, 'was3y': 50}) == '부담' and side('t10', 5.2, {'rank3y': 98, 'was3y': 97}) == '부담' and side('krw', 1, {'rank3y': 98, 'was3y': 97}) == '가운데'
    a = [('2026-12-29', 5.378), ('2026-12-30', 5.432), ('2026-12-31', 6.026)]
    b = [('2026-12-29', 5.436), ('2026-12-30', 5.479), ('2026-12-31', 6.026)]
    assert rolled(a, b) == {'2026-12-31': .047} and rolled(b, b) == {}, '1/1에 구리가 0.55 아닌 0.59 오른 것으로 나간 일'
    G = {i: {'rows': [(d, v) for d, v in base]} for i in ('t10', 'vix', 'usd', 'move')}
    G['move']['rows'] = base[:-2] + base[-1:]
    holes(G)
    assert G['move']['jump'] == [base[-1][0]] and not G['t10']['jump'], '하루 빠진 날'
    print('selftest 통과')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--out')
    ap.add_argument('--day', help='판이 나오는 날(한국). 안 적으면 오늘')
    ap.add_argument('--old')
    ap.add_argument('--keep', help='받은 자료를 두고 다시 쓰는 파일(시험할 때)')
    ap.add_argument('--back', type=int)
    a = ap.parse_args()
    day = D(a.day) if a.day else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
    if a.back:
        global BACK
        BACK = 36
    R = load(a.hub, a.keep)
    bad = [f"{BY[i]['n']}: {r['bad']}" for i, r in R.items() if 'bad' in r]
    if a.back:
        past, cnt = roll(R, day - a.back * DAY), {}
        for i in range(a.back - 1, -1, -1):
            d = day - i * DAY
            P = choose(R, d, past)[0]
            past.append([x[1]['id'] for x in P])
            for x in P:
                cnt.setdefault(x[1]['n'], []).append(x[4])
            print(d, '월화수목금토일'[d.weekday()], ' | '.join(f'{x[1]["n"]}[{x[4][:2]}] {x[5]}' for x in P))
        for n, k in sorted(cnt.items(), key=lambda x: -len(x[1])):
            print(f'{len(k):4d}일 {n}', {q: k.count(q) for q in set(k)})
    else:
        if not a.out:
            ap.error('--out이 있어야 한다')
        P, L = choose(R, day, roll(R, day))
        cards = [card(x, R[x[1]['id']].get('gap')) for x in P]
        big = [f"{x[1]['n']} {x[2][-1][0]}: {x[5]}" for x in P if (m := re.search(r'평소의 ([\d.]+)배', x[5])) and float(m[1]) >= 3]   # 자료 오류도 먼저 뽑힌다
        if len(cards) < 5 and a.old and os.path.exists(a.old):   # 원천이 여럿 막힌 날에도 비우지 않는다
            with open(a.old, encoding='utf-8') as f:
                cards += [c for c in json.load(f)['cards'] if c['id'] not in {x['id'] for x in cards}][:5 - len(cards)]
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump({'day': day.isoformat(), 'cards': cards, 'check': big, 'next': [f'{x[1]["n"]}: {x[5]}' for x in L if x[1]['id'] not in {c['id'] for c in cards}][:6], 'bad': bad}, f, ensure_ascii=False, indent=1)
        for c in cards:
            print(c['side'], c['n'], c['v'] + c['u'], c['chg'], c['dl'], '|', c['pick'], '|', c['now'], '|', json.dumps(c['stat'], ensure_ascii=False))
        if not cards:
            return 1
    if not a.back:
        print('\n'.join('다른 원천으로 볼 것 ' + b for b in big))
    print('\n'.join('못 받음 ' + b for b in bad))
    return 0


if __name__ == '__main__':
    sys.exit(selftest() if sys.argv[1:] == ['selftest'] else main())
