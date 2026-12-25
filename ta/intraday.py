"""장중 재료: 화면(live.js)이 지금 주가 하나로 답, 점수, 추세 단계, 순위를 다시 내는 데 필요한 합계를 종목마다 한 줄로 모은다 → data/live.json

    python3 ta/intraday.py            ta/data의 티커 파일만 읽어 다시 만든다(engine.py build가 끝에 부른다)

석스님 2026-12-23 06:17 "타점은 어차피 기술적 분석이니까 이건 장중에도 바뀔 수 있다면 그게 좋겠다".
서버가 장중에 다시 계산하지 않는다. 어제까지의 합계를 하루 한 번 적어 두고, 화면이 오늘 값 하나만 더한다. AI는 부르지 않는다.
규칙은 rules.py, score.py, stage.py가 주인이고 tests/live_py.py가 두 계산이 같은지 견준다.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules as R  # noqa: E402
import score as P  # noqa: E402
import stage as G  # noqa: E402

FAR = 99                                                  # 오래전 일이거나 없었음
COL = ('close', 'was', 'bad', 's199', 'ma20', 'mom', 'h251', 's198', 'r', 'rr', 'sb', 'ss',          # 여기까지는 석스 콜의 PBLive.tech가 받는 꼴
       'state', 'days', 'need', 'early', 'mom1',
       'run', 'tdays', 'more', 'base', 'pk', 'cdays', 'near', 'atr', 'm19', 's49', 'm9', 'dip', 'back', 'y', 'xy', 'yy', 'vm', 'vf', 'vm1')


def sig(x, n=8):
    return float(f'{x:.{n}g}') if isinstance(x, float) else x


def row(b, state, days, need, early, sb, ss, g):
    """일봉 b(어제까지)와 그날의 판정·점수·추세(stage.find) → COL 차례의 한 줄. 추세가 없으면 추세 칸은 비운다."""
    c, h, l = b['close'], b['high'], b['low']
    n, r = len(c), [math.log(v / u) for u, v in zip(c[-60:-1], c[-59:])]
    out = [c[-1], 'wait' if state == R.EDGE else state, days if state == R.AVOID else 0, sum(c[-199:]), sum(c[n - 219:n - 19]) / 200, int(c[n - 21] > c[n - 252]), max(c[-251:]), sum(c[-198:]), sum(r), sum(v * v for v in r), sb, ss,
           state, days, need, early, c[n - 21] / c[n - 252] - 1]
    if not g:
        return [sig(x) for x in out] + [None] * (len(COL) - len(out))
    st, a, hi = R.states(c), G.atr(h, l, c), R.rolling_max(c, 252)
    run = 'gain' in g
    dip = back = FAR
    live = False                                          # 그날 추세가 살아 있었나. 지난 추세의 눌림도 새 추세의 첫날에 쓰인다
    for k in range(R.MIN_BARS, n):
        live = (live or st[k] == R.BUY or run and k > n - 1 - g['days']) and st[k] != R.AVOID
        dip, back = min(dip + 1, FAR), min(back + 1, FAR) if st[k] != R.AVOID else FAR
        if not live:
            continue
        if c[k] < max(c[k - 19:k + 1]) - G.DEEP * a[k] or c[k] < sum(c[k - 49:k + 1]) / 50:
            dip = 0
        if st[k] == R.BUY and c[k] >= max(c[k - G.NEW + 1:k + 1]) and dip <= G.NEW and c[k] > c[k - 1]:
            back = 0
    y = [math.log(v) for v in c[-89:]]
    return [sig(x) for x in out + [int(run), g['days'], int(g['more']), c[-1] / (1 + g['gain']) if run else None, g['peak'] if g.get('cor_days') else None, g.get('cor_days', 0), int(c[-1] > hi[-1] - G.DEEP * g['atr']), g['atr'], max(c[-19:]), sum(c[-49:]), max(c[-9:]), dip, back,
                                   sum(y), sum(i * v for i, v in enumerate(y)), sum(v * v for v in y), g['mom'], g['fit'] * g['slope'], c[-20] / c[-251] - 1]]


def build(out, nxt):
    """out: ta/data, nxt: 다음 미국 거래일"""
    with open(os.path.join(out, 'index.json'), encoding='utf-8') as f:
        ix = json.load(f)
    rows, spy, asof = {}, None, ix['asof']
    for z in ix['rows']:
        with open(os.path.join(out, 't', z[0] + '.json'), encoding='utf-8') as f:
            o = json.load(f)
        k, a, s = o['chart'], o['detail']['numbers'], o.get('scores')
        if z[0] == 'SPY':
            spy = k
        if not s or o['inputs'][0]['as_of'] != asof or len(k['c']) < 253:
            continue
        rows[z[0]] = row(dict(close=k['c'], high=k['h'], low=k['l']), a['state'], a['since_days'], a.get('need'), a.get('earliest'), s['buy']['value'], s['sell']['value'], o['detail'].get('trend'))
    m = dict(ix.get('market') or {})
    if m and 's199' not in m and spy and abs(m['close'] / spy['c'][-1] - 1) < 1e-4:      # 지수 자료가 없는 곳에서 만든 옛 파일
        m.update(src='SPY', s199=sum(spy['c'][-199:]))
    with open(os.path.join(out, 'live.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(schema='ta.live/1', asof=asof, next=nxt, col=COL, ta=dict(near=R.NEAR_HIGH, sell=R.SELL_LINE, vol=P.FIT['vol'], under=P.FIT['under'], over=P.FIT['over']), table=G.TABLE, market=m if 's199' in m else None, q=rows), f, ensure_ascii=False, separators=(',', ':'))
    print(f'장중 재료 {len(rows)}종목', file=sys.stderr)


if __name__ == '__main__':
    import data as D
    d = os.path.join(HERE, 'data')
    with open(os.path.join(d, 'index.json'), encoding='utf-8') as f:
        build(d, D.next_sessions(json.load(f)['asof'], 1))
