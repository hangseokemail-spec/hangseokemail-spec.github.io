"""세 앱의 점수를 시기마다 다른 가중치로 합친다. 과거 시험과 실제 답이 이 파일의 같은 함수를 쓴다.

방법과 까닭은 BLEND.md. 유전자 하나 = {id, split: 시기를 보는 법, target: 배운 목표, share: {시기: 펀더멘털의 몫}, born}.
"""
import math
import statistics

from contract import BANDS

SPLITS = ('one', 'trend', 'cycle', 'vol', 'trend_vol', 'stress')
TARGETS = {'low60': 3, 'r252': 12}     # 배우는 목표: 60일 안 가장 깊은 하락 / 1년 수익. 값은 겹치지 않게 세는 달 수
SEASON = {   # 화면과 답에 쓰는 이름
    'all': '시기를 나누지 않음', 'up': '지수가 200일선 위', 'down': '지수가 200일선 아래',
    'bull': '상승장', 'bear': '하락장(반등 포함)', 'quiet': '출렁임이 작은 장', 'rough': '출렁임이 큰 장',
    'up_quiet': '200일선 위, 작은 출렁임', 'up_rough': '200일선 위, 큰 출렁임',
    'down_quiet': '200일선 아래, 작은 출렁임', 'down_rough': '200일선 아래, 큰 출렁임', 'calm': '잔잔함', 'tense': '긴장'}
PARTS = ('f', 't', 'm')
NAME = {'f': '펀더멘털', 't': '차트', 'm': '매크로'}
BUY, WAIT = 60, 45                     # 이 점수부터 사세요 / 기다리세요
MACRO = {'buy': 85, 'wait': 55, 'avoid': 20}
MARKET, MARKET_MORE = .25, .15         # 매크로 몫 = 25% + 15% × 긴장도. 하락장 표본이 적어 배우지 않고 정해 둔다
TILT = .3                              # 펀더멘털과 차트가 나누는 몫이 절반에서 벗어날 수 있는 폭
YEARS3 = 756


def days(spx, credit):
    """spx: [(날짜, 종가)], credit: {날짜: 위험한 회사채 ÷ 국채} → {날짜: {above, rough, stress, ...}}. 그날까지의 값만 쓴다."""
    px, out, s, ratio = [r[1] for r in spx], {}, 0.0, []
    gap, vol, fall = [], [], []
    for i, (d, x) in enumerate(spx):
        s += x - (px[i - 200] if i >= 200 else 0)
        ratio.append(credit.get(d, ratio[-1] if ratio else None))
        if i < 200 or ratio[i - 63] is None:
            continue
        r = [math.log(px[k] / px[k - 1]) for k in range(i - 19, i + 1)]
        gap.append(1 - x / (s / 200))                       # 200일선보다 아래로 간 정도
        vol.append(statistics.pstdev(r))
        fall.append(1 - ratio[i] / ratio[i - 63])           # 석 달 동안 회사채가 밀린 정도
        if len(gap) < YEARS3:
            continue
        parts = [sum(v < q[-1] for v in q[-YEARS3:]) / (YEARS3 - 1) for q in (gap, vol, fall)]
        out[d] = {'above': gap[-1] < 0, 'rough': parts[1] > .5, 'stress': statistics.fmean(parts), 'parts': parts}
    return out


def mix(split, day):
    """그날이 어느 시기에 얼마나 드는가 → {시기: 비율}. day에는 above, bear, rough, stress가 있다."""
    a, v = 'up' if day['above'] else 'down', 'rough' if day['rough'] else 'quiet'
    if split == 'stress':
        return {'calm': 1 - day['stress'], 'tense': day['stress']}
    return {{'one': 'all', 'trend': a, 'cycle': 'bear' if day['bear'] else 'bull', 'vol': v, 'trend_vol': f'{a}_{v}'}[split]: 1.0}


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


def learn(split, target, months):
    """months: [{'day': 시기 자료, 'edge': 그달의 (펀더멘털 - 차트) 순위 상관}] → {시기: 펀더멘털과 차트 가운데 펀더멘털의 몫}"""
    got = {}
    for m in months:
        for z, a in mix(split, m['day']).items():
            got.setdefault(z, []).append((a, m['edge']))
    sd_all = statistics.pstdev([m['edge'] for m in months]) if len(months) > 1 else 0
    out = {}
    for z, v in got.items():
        n = sum(a for a, _ in v)
        if n < TARGETS[target]:                             # 겹치지 않는 관측이 하나도 안 되면 절반
            continue
        mean = sum(a * e for a, e in v) / n
        sd = max(sd_all, (sum(a * (e - mean) ** 2 for a, e in v) / n) ** .5)
        se2 = sd * sd * TARGETS[target] / n
        out[z] = round(.5 + TILT * math.copysign(mean * mean / (mean * mean + se2), mean), 4) if mean else .5
    return out


def weights(gene, day):
    """gene: {split, share: {시기: 펀더멘털의 몫}} → {f, t, m}"""
    m = MARKET + MARKET_MORE * day['stress']
    q = sum(a * gene['share'].get(z, .5) for z, a in mix(gene['split'], day).items())
    return {'f': (1 - m) * q, 't': (1 - m) * (1 - q), 'm': m}


def judge(w, s, f_buy, blocked, may_buy):
    """→ (점수, 답, 고친 까닭). s: {f, t, m} 점수, f_buy: 펀더멘털이 사세요인가, blocked: 가중치가 덮지 못하는 경고가 있는가,
    may_buy: 가중치만으로 새로 사세요를 낼 수 있는가(시험을 통과한 뒤에만)"""
    raw, why = sum(w[k] * s[k] for k in PARTS), None
    x = raw
    if blocked and x >= BUY:
        x, why = BUY - .1, 'blocked'
    elif f_buy and not blocked and x < BUY:
        x, why = float(BUY), 'value'
    elif not f_buy and x >= BUY and not may_buy:
        x, why = BUY - .1, 'unproven'
    return x, 'buy' if x >= BUY else 'wait' if x >= WAIT else 'avoid', why


# ── 지금 쓰는 점수 ──
# 과거 시험에서 합격한 가중치가 없어 답은 policy.py가 정하고, 가중치는 그 답의 칸 안에서 자리(점수와 순위)를 정한다.
MACRO_SELL = {'hold': 20, 'trim': 55, 'sell': 85}


def place(answer, kind, w, s):
    """→ {value, raw, parts}. kind: 'buy' | 'sell'. 칸은 세 앱과 같은 contract.BANDS, 칸 안의 자리는 가중 평균이 정한다."""
    lo, hi = BANDS[kind][1][answer]
    span = (hi - lo) / 100
    parts = [{'id': 'base', 'name': '답', 'points': lo, 'max': lo}] + [
        {'id': k, 'name': NAME[k], 'points': round(span * w[k] * s[k], 1), 'max': round(span * w[k] * 100, 1)} for k in PARTS]
    top = hi if hi == 100 else hi - .1                      # 칸의 맨 위는 다음 칸의 시작이라 넘지 않게
    return {'value': min(top, round(sum(p['points'] for p in parts), 1)), 'raw': round(sum(w[k] * s[k] for k in PARTS), 2), 'parts': parts}
