#!/usr/bin/env python3
"""석스 콜의 "미래" 탭 자료: 가격이 맞는 회사를 나쁜 미래에 넣어 본 기대 수익. 시험 중이며 석스 콜의 답과 순위에는 쓰지 않는다.

    LEDGER=<seoks-ledger 폴더> python3 core/pb/future.py [나올 json]

- 펀더멘털 엔진(fund/engine)을 읽기만 한다. 아무것도 바꾸지 않으면 엔진과 같은 숫자가 나와야 한다.
- "나쁜 경우"의 크기는 과거 5년 전망 1,967번(314곳)과 실제를 견주어 잰 것이다. 9%와 확률 문턱은 처음 정해 본 값이고 시험으로 얻은 값이 아니다.
- 미달폭과 나쁜 경우까지 대비한 가격은 원장(pb/future)의 날마다 기록에서 읽는다. 없으면 비운다.
- 가설, 근거, 해자, 확인할 일은 사람과 AI가 정한 글이라 future_notes.json에 둔다.
AI를 부르지 않는다. 원장이나 엔진을 읽지 못하면 앞 파일을 그대로 둔다."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HUB, 'pb', 'future.json')
BUY, CUT = .09, .065
BAD10, BAD20 = dict(g=-.046, m=-.28, roe=-.25), dict(g=-.077, m=-.52, roe=-.36)      # 열에 한 번, 스무 번에 한 번
CANCEL, HALF, TAIL = .40, .10, .60                         # 사세요를 거두는 세 문턱(9%를 못 벌 확률, 반 토막 확률, 가장 나쁜 10%에서 잃는 몫)
GT, ROET, YEARS = .035, .15, 10


def read(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def flow(o, model, g=0., m=0.):
    """한 경우의 (해마다 주주 몫 현금 열 개, 끝 값). g는 5년 동안 해마다 성장 차이, m은 5년 뒤 이익률의 비율 변화"""
    if o['kind'] == 'bank':
        roe, avg, now = o['roe_used'], o['roe_avg'], o['roe']
        x = max(.001, roe * (1 + m))
        end = (.11 + .5 * (avg - .11) if avg > .11 else min(.11, max(avg, now) + .01)) + .6 * (x - roe)
        gr, b, cash = min(o['bg'], x * .8) + g, o['eq'], []
        for h in range(YEARS):
            q, k = x + (end - x) * h / 9, gr + (GT - gr) * h / 9
            cash.append(b * (q - k))
            b *= 1 + k
        return cash, b * (end - GT)
    p = o['p']
    ms = [max(.001, x * (1 + m * min(1, (h + 1) / 5))) for h, x in enumerate(p['ms'])]
    path = model.dcf(p['rev'], [x + g for x in p['gs']], ms, p['conv'], p['pay0'])[1]
    return [x['cash'] for x in path], path[-1]['ni'] * (1 + GT) * (1 - GT / ROET)


def worth(cash, end, r, start=0):
    return sum(c / (1 + r) ** (h + .5 - start) for h, c in enumerate(cash) if h >= start) + end / (r - GT) / (1 + r) ** (9.5 - start)


def rate(cash, end, mc):
    lo, hi = GT + .001, .8
    for _ in range(36):
        x = (lo + hi) / 2
        lo, hi = (x, hi) if worth(cash, end, x) > mc else (lo, x)
    return lo


def holds(a, b, p, mc):
    """확률 p로 나쁜 경우(b)가 온다고 보아도 사세요가 그대로인가"""
    cases = [(1 - p, *a), (p, *b)]
    if rate([sum(q * c[h] for q, c, _ in cases) for h in range(YEARS)], sum(q * e for q, _, e in cases), mc) < BUY:
        return False
    own = [(q, rate(c, e, mc), (sum(c[:5]) + max(0, worth(c, e, BUY, 5))) / mc) for q, c, e in cases]
    left, lost = .10, 0.
    for q, _, k in sorted(own, key=lambda x: x[2]):
        w = min(q, left)
        lost, left = lost + w * max(0, 1 - k), left - w
    return sum(q for q, r, _ in own if r < BUY) < CANCEL and sum(q for q, _, k in own if k <= .5) < HALF and lost / .10 < TAIL


def limit(a, b, mc):
    """나쁜 경우가 몇 % 넘게 일어날 것 같으면 답이 바뀌나. 확률이 얼마든 버티면 None"""
    if not holds(a, b, 0, mc):
        return 0.
    if holds(a, b, 1, mc):
        return None
    lo, hi = 0., 1.
    for _ in range(20):
        x = (lo + hi) / 2
        lo, hi = (x, hi) if holds(a, b, x, mc) else (lo, x)
    return lo


def kept(ledger):
    """원장의 날마다 기록 → ({티커: 미달폭}, {티커: 나쁜 경우까지 대비한 가격})"""
    short, px = {}, {}
    logs = sorted(glob.glob(os.path.join(ledger, 'pb/future/log/*.jsonl')))
    if logs:
        with open(logs[-1], encoding='utf-8') as f:
            last = json.loads(f.read().strip().split('\n')[-1])
        i = last['cols'].index('short')
        short = {r[0]: r[i] for r in last['rows']}
    path = os.path.join(ledger, 'pb/future/px.json')
    if os.path.exists(path):
        px = read(path)['rows']
    return short, px


def build(hub=HUB):
    sys.path.insert(0, os.path.join(hub, 'fund', 'engine'))
    os.environ.setdefault('HUB', hub)
    import engine
    import model
    import pool
    if not os.path.isdir(os.path.join(pool.LEDGER, 'radar', 'cards_api')):
        raise ValueError(f'어닝콜 자료가 없습니다({pool.LEDGER}). LEDGER=<seoks-ledger 폴더>를 주고 다시 돌리세요')
    lib, board, notes = engine.library(), read(os.path.join(hub, 'pb', 'board.json')), read(os.path.join(HERE, 'future_notes.json'))
    shown = {r['t']: r for r in read(os.path.join(hub, 'fund', 'index.json'))['rows']}
    up = read(os.path.join(hub, 'fund', 'engine', 'moat.json'))['t']
    (short, px), rows, off = kept(pool.LEDGER), [], []
    slim = lambda v: round(v, 4) if isinstance(v, float) else v  # noqa: E731
    for r in board['rows']:
        t, f = r['t'], shown.get(r['t']) or {}
        entry = 'buy' if f.get('why') == 'moat' else f.get('entry')      # 가격만 본 답. 어닝콜 확인이 남은 회사도 넣는다
        if entry != 'buy' and t not in notes['told']:
            continue
        o = engine.analyze(t, asof=None, lib=lib)
        if '_er' not in o:
            continue
        mc, a = o['mc'], flow(o, model)
        bad = [flow(o, model, *((0., k['roe']) if o['kind'] == 'bank' else (k['g'], k['m']))) for k in (BAD10, BAD20)]
        er = rate(*a, mc)
        if abs(er - (f.get('er') or er)) > .0006:
            off.append(t)
        x = dict(t=t, kind=o['kind'], entry=entry, er=er, er10=rate(*bad[0], mc), er20=rate(*bad[1], mc), limit=limit(a, bad[1], mc) if entry == 'buy' else None,
                 g=o.get('g5'), need=o.get('g_need'), short=short.get(t))
        if t in notes['told']:
            h = x['h'] = json.loads(json.dumps(notes['told'][t]))
            if h.get('w') and (up.get(t) or {}).get('up'):
                h['w']['cond'] = up[t]['up'].rstrip('.')
            if t in px and f.get('buy_px'):
                q = px[t]
                x['future'] = dict(a=q['a'], at=round(f['buy_px']), px=q['px'], lo=q['lo'], hi=q['hi'], low=q['low'])
        else:
            x.update(notes['seen'].get(t) or dict(small=0, w='AI가 이 사업을 어떻게 바꿀지 아직 살피지 않았습니다'))
        rows.append({k: slim(v) for k, v in x.items()})
    if len(off) > .03 * len(rows):
        raise ValueError(f'공개된 펀더멘털 화면과 숫자가 다른 회사 {len(off)}곳: {off[:8]}')
    if len(rows) < 5:
        raise ValueError(f'가격이 맞는 회사가 {len(rows)}곳뿐입니다')
    return dict(schema='pb.future/1', asof=board['asof'], bad10=BAD10, bad20=BAD20, rows=rows)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    try:
        d = build()
    except (ValueError, OSError, KeyError, ImportError) as e:
        sys.exit(f'미래 자료를 만들지 않음(앞 파일을 그대로 둠): {type(e).__name__} {e}')
    with open(out + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(out + '.tmp', out)
    n = sum(r['entry'] == 'buy' for r in d['rows'])
    print(d['asof'], f'가격이 맞는 {n}곳, 나쁜 미래에도 9%인 곳', sum(r['entry'] == 'buy' and r['er10'] >= BUY for r in d['rows']))


if __name__ == '__main__':
    main()
