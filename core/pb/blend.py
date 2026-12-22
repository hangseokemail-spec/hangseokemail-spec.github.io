"""세 앱의 점수를 시기마다 다른 가중치로 합친다. 과거 시험과 실제 답이 이 파일의 같은 함수를 쓴다.

유전자 하나 = {id, split: 시기를 보는 법, target: 배운 목표(일), weights: {시기: {f, t, m}}, born}. 가중치의 합은 1이다.
"""
import statistics

SPLITS = ('one', 'trend', 'cycle', 'vol', 'trend_vol')
SEASON = {   # 화면과 답에 쓰는 이름
    'all': '시기를 나누지 않음', 'up': '지수가 200일선 위', 'down': '지수가 200일선 아래',
    'bull': '상승장', 'bear': '하락장(반등 포함)', 'calm': '잔잔한 장', 'rough': '출렁이는 장',
    'up_calm': '200일선 위, 잔잔한 장', 'up_rough': '200일선 위, 출렁이는 장', 'down_calm': '200일선 아래, 잔잔한 장', 'down_rough': '200일선 아래, 출렁이는 장'}
PARTS = ('f', 't', 'm')
NAME = {'f': '펀더멘털', 't': '차트', 'm': '매크로'}
BUY, WAIT = 60, 45          # 이 점수부터 사세요 / 기다리세요
MARKET, MARKET_BEAR = .25, .40   # 매크로 몫. 하락장 표본이 적어 배우지 않고 정해 둔다
HALF, FULL_TILT = 36, .10   # 이만큼의 달이 쌓이면 증거를 절반 믿는다 / 순위 상관 차이가 이만큼이면 한쪽으로 다 기운다


def season(split, day):
    """day: {'above': 200일선 위인가, 'bear': 하락장인가, 'rough': 출렁이는가}"""
    a, v = 'up' if day['above'] else 'down', 'rough' if day['rough'] else 'calm'
    return {'one': 'all', 'trend': a, 'cycle': 'bear' if day['bear'] else 'bull', 'vol': v, 'trend_vol': f'{a}_{v}'}[split]


def seasons(split):
    return {'one': ['all'], 'trend': ['up', 'down'], 'cycle': ['bull', 'bear'], 'vol': ['calm', 'rough'],
            'trend_vol': [f'{a}_{v}' for a in ('up', 'down') for v in ('calm', 'rough')]}[split]


def ranks(v):
    """같은 값에는 같은 순위(평균)를 준다."""
    at = sorted(range(len(v)), key=v.__getitem__)
    out, i = [0.0] * len(v), 0
    while i < len(at):
        j = i
        while j + 1 < len(at) and v[at[j + 1]] == v[at[i]]:
            j += 1
        for k in at[i:j + 1]:
            out[k] = (i + j) / 2
        i = j + 1
    return out


def rank_corr(a, b):
    a, b = ranks(a), ranks(b)
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5
    return num / den if den else 0.0


def tilt(edges):
    """달마다 잰 (펀더멘털 순위 상관 - 차트 순위 상관) → 둘 가운데 펀더멘털의 몫(0~1). 증거가 없으면 절반."""
    if not edges:
        return .5
    lean = max(-1, min(1, statistics.fmean(edges) / FULL_TILT))
    return .5 + .5 * lean * len(edges) / (len(edges) + HALF)


def learn(split, months):
    """months: [{'day': 시기 자료, 'edge': 그달의 순위 상관 차이}] → {시기: 가중치}"""
    out = {}
    for z in seasons(split):
        ms = [m for m in months if season(split, m['day']) == z]
        bear = sum(m['day']['bear'] for m in ms) * 2 > len(ms)
        m, share = MARKET_BEAR if bear else MARKET, tilt([x['edge'] for x in ms])
        out[z] = {'f': round((1 - m) * share, 4), 't': round((1 - m) * (1 - share), 4), 'm': m}
    return out


def score(w, s):
    return sum(w[k] * s[k] for k in PARTS)


def verdict(value, guards=()):
    """guards: 가중치가 덮지 못하는 까닭들. 있으면 '사세요'만 막는다."""
    if value >= BUY:
        return 'wait' if guards else 'buy'
    return 'wait' if value >= WAIT else 'avoid'
