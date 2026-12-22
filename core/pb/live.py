"""장중 재료: 화면(pb/live.js)이 지금 주가로 답을 다시 계산하는 데 필요한 숫자만 회사마다 한 줄로 모은다 → pb/live.json

    python3 core/pb/live.py build

석스님 12/23 05:13 "석스콜 종목들 시세가 하루 단위면 안되고 그것보다는 짧아야 하는데 … 하루 전 종가면 말이 안되지".
서버가 500곳을 몇 분마다 다시 계산하는 대신, 어제까지의 합계를 하루 한 번 적어 두고 화면이 오늘 값 하나만 더한다. AI는 부르지 않는다.
규칙은 새로 짓지 않는다. 기술적 분석은 ta/rules.py·score.py, 회사 가치는 fund가 펴낸 가격 선, 종합은 policy.py의 것을 그대로 쓴다.
"""
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(HUB, 'ta'), HERE]            # core/pb에도 score.py가 있어 ta를 앞에 둔다
import policy  # noqa: E402
import rules as R  # noqa: E402
import score as S  # noqa: E402
import watch  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
OUT = os.path.join(HUB, 'pb', 'live.json')
A3, H3 = ('buy', 'wait', 'avoid'), ('hold', 'trim', 'sell')
TCOL = ('close', 'state', 'days', 's199', 'ma20', 'mom', 'h251', 's198', 'r', 'rr', 'sb', 'ss', 'shake')
FCOL = ('er', 'buy', 'avoid', 'rf', 'over', 'ar', 'next')


def read(*p):
    with open(os.path.join(HUB, *p), encoding='utf-8') as f:
        return json.load(f)


def sig(x, n=8):
    return float(f'{x:.{n}g}')


def tech(c, state, days, sb, ss):
    """어제까지의 종가 c → 오늘 값 하나만 더하면 ta-2 판정과 점수가 나오는 합계들. 이름은 TCOL"""
    n, r = len(c), [math.log(b / a) for a, b in zip(c[-60:-1], c[-59:])]
    return [c[-1], state, days if state == R.AVOID else 0, sig(sum(c[-199:])), sig(sum(c[n - 219:n - 19]) / 200), int(c[n - 21] > c[n - 252]), max(c[-251:]),
            sig(sum(c[-198:])), sig(sum(r)), sig(sum(v * v for v in r)), sb, ss, sig(watch.shake(c[-61:]), 5)]


def fund(g, row):
    """펀더멘털이 펴낸 값 → [[주가, 기대수익률] …, 이 값 아래면 사세요, 이 값 위면 비쌉니다, 이 값 위면 줄이기, 그때의 답, 네 영역 점수, 다음 실적]. 이름은 FCOL"""
    pts = [(g['price'], g['er'])] + [(g[k], v) for k, v in (('buy_px', .09), ('avoid_px', .065), ('rf_px', .05)) if g.get(k)]
    if g.get('kind') != 'bank' and g.get('p') and g.get('sh'):
        sys.path.insert(0, os.path.join(HUB, 'fund', 'engine'))
        try:
            import model
        finally:
            sys.path.pop(0)
        pts += [(g['price'] * k, model.expected(g['p'], g['price'] * k * g['sh'])) for k in (.8, .9, .95, 1.05, 1.1, 1.25)]
    at = [x for x in g.get('when') or [] if x.get('when') == 'price' and x.get('x') and x.get('id') == 'price']
    near = [x['x'] for x in at if x['to'] == ('buy' if g['entry'] != 'buy' else 'careful')]
    out, last = [], None
    for p, e in sorted(pts):                               # 주가가 오르면 기대수익률은 내려간다. 반올림으로 뒤집힌 점은 뺀다
        if last is None or e < last:
            out.append([sig(p, 6), round(e, 5)])
            last = e
    bad = set(g.get('bad') or [])
    # '사세요'의 위쪽 끝은 다른 확인 항목까지 넣어 잰 when의 선. 어떤 값에도 사세요가 안 되면 None
    top = (min(near) if near else g.get('buy_px')) if g['entry'] == 'buy' else max(near, default=None)
    return [out, top, g.get('avoid_px'), g.get('rf_px'),
            'sell' if bad & {'growth', 'margin'} and 'oneoff' not in bad else 'trim', [row['ar'][k] for k in ('growth', 'margin', 'own', 'risk')], g.get('next')]


def answers(fw, mw, macro):
    """policy.py에 가능한 판정을 모두 넣어 본 표. {entry: {f+c: 답}, holder: {f+c: 답}}"""
    hold = {'buy': 'hold', 'wait': 'hold', 'avoid': 'sell'}
    m = {'state': 'ok', 'entry': macro['entry'], 'holder': macro['holder'], 'weak': mw}
    ok = lambda e, h, w: {'state': 'ok', 'entry': e, 'holder': h, 'weak': w}  # noqa: E731
    used = list(policy.ORDER)
    return {'entry': {f + c: policy._entry({'fundamental': ok(f, 'hold', fw), 'macro': m, 'technical': ok(c, hold[c], False)}, used)[0] for f in A3 for c in A3},
            'holder': {h + c: policy._holder({'fundamental': ok('wait', h, fw), 'macro': m, 'technical': ok(c, hold[c], False)}, used, False)[0] for h in H3 for c in A3}}


def soon(date, today):
    return bool(date) and 0 <= (dt.date.fromisoformat(date) - today).days <= policy.EVENT_DAYS


def fit(board, F, T):
    """약한 신호 여부는 공개 자료에 없으므로, 점수판의 답을 가장 잘 되살리는 쪽을 고른다. → (표, 어긋난 회사)"""
    day, best = dt.datetime.fromisoformat(board['made']).date(), None
    for fw in (False, True):
        for mw in (False, True):
            t = answers(fw, mw, board['macro'])
            odd = []
            for r in board['rows']:
                f = F.get(r['t'])
                if not f:
                    continue
                e = t['entry'][r['f'] + r['c']]
                e = 'wait' if e == 'buy' and soon(f['next'], day) else e
                if e != r['buy']['a'] or f['entry'] == r['f'] and t['holder'][f['holder'] + r['c']] != r['sell']['a']:
                    odd.append(r['t'])
            if best is None or len(odd) < len(best[1]):
                best = t, odd
    return best


def make():
    board, index = read('pb', 'board.json'), read('fund', 'index.json')
    F = {}
    for i in range(8):
        F |= read('fund', f'g{i}.json')
    rows = {r['t']: r for r in index['rows']}
    T, out, day = {}, {}, None
    for r in board['rows']:
        t, g, w = r['t'], F.get(r['t']), rows.get(r['t'])
        try:
            x = read('ta', 'data', 't', t + '.json')
            n, c = x['detail']['numbers'], x['chart']['c']
            if len(c) < R.MIN_BARS or not g or g.get('er') is None or not w.get('ar') or x['status'] != 'ok':
                continue
            T[t] = x['chart']['t'][-1]
            state = 'wait' if n['state'] == R.EDGE else n['state']
            out[t] = [tech(c, state, n['since_days'], *(x['scores'][k]['value'] for k in ('buy', 'sell'))), fund(g, w)]
        except (OSError, KeyError, TypeError, ValueError) as e:
            print(f'{t} 건너뜀: {type(e).__name__} {e}', file=sys.stderr)
    day = max(T.values())
    out = {t: v for t, v in out.items() if T[t] == day}
    table, odd = fit(board, F, T)
    if len(out) < .9 * len(board['rows']) or len(odd) > .03 * len(board['rows']):
        raise ValueError(f'장중 재료를 만들지 않음: {len(out)}곳, 점수판과 답이 다른 회사 {len(odd)}곳({", ".join(odd[:6])})')
    import data as D
    B = watch.TABLE
    return {'schema': 'pb.live/1', 'made': dt.datetime.now(KST).isoformat(timespec='seconds'), 'asof': day, 'next': D.next_sessions(day, 1), 'board': board['asof'],
            'policy': policy.VERSION, 'rules': [R.VERSION, S.VERSION], 'event_days': policy.EVENT_DAYS, 'span': watch.SPAN, 'reach': B,
            'ta': {'near': R.NEAR_HIGH, 'sell': R.SELL_LINE, 'vol': S.FIT['vol'], 'under': S.FIT['under'], 'over': S.FIT['over']}, 'answers': table, 'cols': [TCOL, FCOL], 'q': out}, odd


def main():
    try:
        out, odd = make()
    except ValueError as e:
        sys.exit(str(e))
    with open(OUT + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(OUT + '.tmp', OUT)
    print(out['asof'], '다음 장', out['next'], len(out['q']), '곳', os.path.getsize(OUT) // 1024, 'KB', '점수판과 다른 답', odd)


if __name__ == '__main__':
    main()
