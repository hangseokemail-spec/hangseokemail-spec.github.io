"""점수와 순위(fs-1). 판정은 engine.decide가 정하고, 점수는 같은 판정 안에서의 순서만 가른다.

살 점수: 사세요 70~100, 기다리세요 40~70, 비쌉니다 0~40.  팔 점수: 파세요 70~100, 일부 줄이세요 40~70, 그대로 0~40.
판정 구간의 절반은 '값'(지금 값에서 기대되는 연 수익률), 나머지 절반은 네 영역이 나눠 갖는다.
영역마다 먼저 100점 만점으로 재고, 그 점수에 몫을 곱해 더한다. 몫은 시험으로 고른 것이 아니라 정해 둔 출발값이다.
점수는 확률이 아니다. 봉인 시험에서 이 앱의 판정은 오를 종목을 고르지 못했다(SEALED_TEST.md)."""
import json, os
from engine import BUY, AVOID, RF

VERSION = 'fs-1'
PENDING = dict(short='나빠진 근거를 확인 중', why='실적이 나빠졌다는 숫자를 공시로 아직 확인하지 못했습니다. 계산 방법이나 한 번뿐인 손익 때문일 수 있어, 확인하기 전에는 팔라고 하지 않습니다.')
W = dict(growth=.30, margin=.20, own=.25, risk=.25)
NAME = dict(value='값', growth='성장', margin='이익률', own='자기 과거 대비 값', risk='위험')
BAND = dict(buy=dict(buy=(70, 100), wait=(40, 70), avoid=(0, 40)), sell=dict(sell=(70, 100), trim=(40, 70), hold=(0, 40)))
SPAN = dict(buy=(BUY, .15), wait=(AVOID, BUY), avoid=(.02, AVOID)), dict(hold=(.12, RF), trim=(RF, .02), sell=(RF, .02))  # 구간 안에서 0점과 만점이 되는 기대수익률
PROOF = '이 점수로 순위를 매긴 성적은 아직 시험하지 않았습니다. 바탕이 되는 판정은 처음 보는 회사 286곳에서 오를 종목을 고르지 못했고(\'사세요\'였던 회사의 3년 수익이 다른 회사들의 중간값보다 나은 비율 50.5%, 오차 범위 45.7~55.3%), 크게 손실 보기 쉬운 가격대를 가려내는 시험만 통과했습니다.'

clip = lambda x: max(0., min(1., x))
pc = lambda x, n=0: f'{x * 100:.{n}f}%'


def recheck(o):
    """규칙은 '파세요'이지만 실적이 나빠졌다는 숫자를 공시로 아직 확인하지 못한 회사의 말. 판정과 점수에는 쓰지 않는다."""
    return PENDING if o.get('holder') == 'sell' and (o.get('note') or {}).get('r') != 'bad' else None


def areas(o):
    """네 영역을 100점 만점으로. {이름: (점수, 까닭)}"""
    bank = o['kind'] == 'bank'; g = o['bg'] if bank else o['g5']; A = {}
    A['growth'] = (100 * clip((g + .02) / .20), f"{'자기자본이' if bank else '매출이'} 앞으로 5년 매년 {pc(g)}쯤 늘 것으로 추정" if g >= 0 else f'매출이 앞으로 5년 매년 {pc(-g)}쯤 줄 것으로 추정')
    if bank: A['margin'] = (60 * clip(o['roe'] / .18) + 40 * clip((o['roe'] - o['roe_avg'] + .03) / .06), f"지난 4분기 자기자본이익률 {pc(o['roe'], 1)}, 5년 평균 {pc(o['roe_avg'], 1)}")
    else:
        d = o.get('dm'); A['margin'] = (60 * clip(o['m'] / .30) + 40 * (clip((d + .03) / .06) if d is not None else .5), f"지난 4분기 이익률 {pc(o['m'], 1)}" + (f", 1년 전보다 {d * 100:+.1f}%p".replace('-', '−') if d is not None else ''))
    k = next((k for k in (('pb',) if bank else ('pe', 'pb', 'ps')) if o['own'][k].get('pct') is not None and o['own'][k].get('now')), None)
    if k: x = o['own'][k]; A['own'] = (100 * (1 - x['pct']), f"{dict(pe='PER', pb='PBR', ps='PSR')[k]} {x['now']:.1f}배({dict(pe='지난 4분기 이익', pb='지난 분기 말 자본', ps='지난 4분기 매출')[k]} 기준), 이 회사의 과거에서 {'싼 쪽 ' + pc(max(x['pct'], .01)) if x['pct'] < .5 else '비싼 쪽 ' + pc(max(1 - x['pct'], .01))}")
    else: A['own'] = (50., '비교할 과거 기록이 3년보다 짧아 중간 점수를 줌')
    bad = [c for c in o['checks'] if c['ok'] is False]; un = [c for c in o['checks'] if c['ok'] is None]; w = max(0, o['er'] - o['er_lo'])
    A['risk'] = (max(0., 100 - 25 * len(bad) - 8 * len(un) - (15 if o.get('late') else 0) - 30 * clip((w - .01) / .04)), (f"확인 항목 {len(o['checks'])}개 중 {len(bad)}개 탈락" if bad else '확인 항목에서 탈락 없음') + (f", {len(un)}개는 자료 없음" if un else '') + f", 추정이 빗나가면 연 {pc(o['er_lo'], 1)}")
    return A


def grades(o):
    """화면의 '점수' 탭에 쓰는 다섯 가지 이유. 점수와 같은 숫자를 쉬운 말과 좋음, 보통, 나쁨으로 옮긴 것이라 판정과 점수에는 쓰지 않는다.
    [(등급, 한 문장, 덧붙이는 말)] 등급: good 좋음, mid 보통, bad 나쁨, mix 엇갈림"""
    from report import px, WHY
    bank = o['kind'] == 'bank'; e, g = o['er'], o['bg'] if bank else o['g5']; A = areas(o); step = lambda v, hi, lo: 'good' if v >= hi else 'mid' if v >= lo else 'bad'; what = '자기자본이' if bank else '매출이'
    out = [(step(e, BUY, AVOID), f"{px(o['price'])}에 사면 매년 {pc(e, 1)}를 벌 것으로 추정합니다", f"성장과 이익률을 낮게 잡으면 연 {pc(o['er_lo'], 1)}입니다. 국채 이자를 연 {pc(RF)}로 보고, 주식은 연 {pc(BUY)}가 넘어야 살 만하다고 봅니다")]
    n = o.get('g_need') if not bank else None
    s = '' if n is None else f"{'다만 ' if n > g + .05 else ''}지금 주가에 사서 연 {pc(BUY)}를 벌려면 매년 {pc(n)}씩 늘어야 합니다" if n > .005 else f"매출이 매년 {pc(-n)}씩 줄어도 연 {pc(BUY)}를 벌 수 있는 주가입니다" if n < -.005 else f"매출이 늘지 않아도 연 {pc(BUY)}를 벌 수 있는 주가입니다"
    out.append((step(g, .10, .05), f"{what} 앞으로 5년 동안 매년 {pc(abs(g))}쯤 {'늘' if g >= 0 else '줄'} 것으로 추정합니다", s))
    if bank: out.append((step(A['margin'][0], 60, 35), f"최근 1년 동안 자기자본 100달러로 {o['roe'] * 100:.1f}달러를 벌었습니다", f"5년 평균은 {o['roe_avg'] * 100:.1f}달러입니다"))
    else:
        m, d = o['m'], o.get('dm'); k = '영업이익' if o.get('use') == 'oi_a' else '순이익'; say = lambda x: f'{x * 100:.1f}달러' if x >= 0 else f'{-x * 100:.1f}달러 손실'
        out.append((step(A['margin'][0], 60, 35), f"최근 1년 동안 100달러어치를 팔아 {k} {m * 100:.1f}달러를 남겼습니다" if m >= 0 else f"최근 1년 동안 100달러어치를 팔 때마다 {-m * 100:.1f}달러씩 손해를 봤습니다", f"그 전 1년에는 {say(m - d)}{'이었습니다' if m - d < 0 else '였습니다'}" if d is not None else ''))
    H = o.get('note') or {}
    if H.get('margin'): out[-1] = (*out[-1][:2], H['margin'])
    k = next((k for k in (('pb',) if bank else ('pe', 'pb', 'ps')) if o['own'][k].get('pct') is not None and o['own'][k].get('now')), None)
    if not k: out.append(('mid', '과거와 비교할 기록이 아직 3년이 안 됩니다', ''))
    else:
        NM = dict(pe='이익과 견준 주가(PER)', pb='순자산과 견준 주가(PBR)', ps='매출과 견준 주가(PSR)'); at = lambda q: '가장 싼 편' if q < .1 else '싼 편' if q <= .4 else '중간쯤' if q <= .65 else '비싼 편' if q <= .9 else '가장 비싼 편'
        x = o['own'][k]; q = x['pct']; far = next((j for j in ('ps', 'pe', 'pb') if j != k and not bank and o['own'][j].get('pct') is not None and abs(o['own'][j]['pct'] - q) > .5), None)
        gr = 'good' if q <= .4 else 'mid' if q <= .65 else 'bad'
        if far: out.append(('mix', '이 회사의 과거와 비교하면, 무엇으로 재느냐에 따라 답이 다릅니다', f"{x['since'][:4]}년 이후로 보면 {NM[k]}는 {at(q)}이고, {NM[far]}는 {at(o['own'][far]['pct'])}입니다"))
        else: out.append((gr, f"이 회사의 {x['since'][:4]}년 이후 주가 수준과 비교하면 {at(q)}입니다", f"{NM[k]} {x['now']:.1f}배, {'그동안 기록의 ' + pc(1 - q) + '가 지금보다 비쌌습니다' if q < .5 else '그동안 기록의 ' + pc(q) + '가 지금보다 쌌습니다'}"))
    bad = [c for c in o['checks'] if c['ok'] is False]; un = [c for c in o['checks'] if c['ok'] is None]; N = len(o['checks']); see = '매출과 이익률' if bank else '매출, 이익률, 현금'
    if bad:
        w = [('자기자본이익률이 평소보다 크게 떨어졌습니다' if bank and c['id'] == 'margin' else WHY[c['id']]) for c in sorted(bad, key=lambda c: c['id'] == 'fcf')]
        if any(c['id'] == 'growth' for c in bad) and o['y0'] < 0 and w[0] == WHY['growth']: w[0] = f"최근 분기 매출이 1년 전 같은 분기보다 {pc(-o['y0'])} 줄었습니다"
        out.append(('bad', w[0], f"{see}을 보는 항목 {N}개 가운데 {len(bad)}개에서 걸렸습니다" + (". 이런 문제가 풀리기 전에는 싸도 '사세요'라고 하지 않습니다" if {c['id'] for c in bad} - {'fcf'} or len(bad) > 1 else '')))
    elif un: out.append(('mid', f"{see}을 보는 항목 {N}개 가운데 {len(un)}개는 자료가 없어 확인하지 못했습니다", '나머지에는 문제가 없습니다'))
    else: out.append(('good', f"{see}에 눈에 띄는 문제가 없습니다", f"기본 확인 항목 {N}개를 모두 통과했습니다"))
    return out


def scores(o):
    """판정이 있는 회사만. 순위는 rank()가 붙인다."""
    if 'er' not in o or not o.get('entry') or o['status'] == 'unsupported': return None
    A = areas(o); out = {}; e = o['er']
    for side, v, sp in (('buy', o['entry'], SPAN[0]), ('sell', o['holder'], SPAN[1])):
        lo, hi = BAND[side][v]; half = (hi - lo) / 2; a, b = sp[v]; P = [('value', lo + half * clip((e - a) / (b - a)), lo + half, f'지금 주가에 사면 매년 {pc(e, 1)}를 기대할 수 있음')]
        P += [(k, half * w * (A[k][0] if side == 'buy' else 100 - A[k][0]) / 100, half * w, A[k][1]) for k, w in W.items()]
        P = [dict(name=NAME[k], points=round(p, 1), max=round(m, 1), text=t) for k, p, m, t in P]; tot = round(sum(p['points'] for p in P), 1)
        if v in ('wait', 'trim', 'avoid', 'hold') and tot >= hi: P[0]['points'] = round(P[0]['points'] - (tot - hi + .1), 1); tot = round(hi - .1, 1)
        out[side] = dict(value=tot, parts=P)
    out['areas'] = {k: round(x[0]) for k, x in A.items()}
    return out


def rank(S):
    """{티커: scores} 전체에 순위를 붙인다. 같은 점수는 같은 순위."""
    for side in ('buy', 'sell'):
        V = sorted((s[side]['value'] for s in S.values()), reverse=True)
        for s in S.values(): s[side] |= dict(rank=V.index(s[side]['value']) + 1, of=len(V))
    return S


def public(s): return {k: s[k] for k in ('buy', 'sell')}


def prebuilt(root):
    p = os.environ.get('FUND_LIST') or os.path.join(root, 'list.json')
    return json.load(open(p)) if os.path.exists(p) else None


def place(s, t, L):
    """미리 만든 목록 속에서 이 종목의 순위."""
    for side in ('buy', 'sell'):
        V = [r['scores'][side]['value'] for r in L['rows'] if r.get('scores') and r['ticker'] != t]
        s[side] |= dict(rank=1 + sum(v > s[side]['value'] for v in V), of=len(V) + 1)
    return s


def listing(rows, o_until, data_as_of, computed_at, engine_version):
    return dict(schema='pb.list/1', engine='fundamental', engine_version=engine_version, score_version=VERSION, computed_at=computed_at, data_as_of=data_as_of, valid_until=o_until, proof=dict(passed=False, text=PROOF), rows=rows)
