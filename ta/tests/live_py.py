"""장중 계산 확인: 하루를 떼어 낸 뒤 화면 계산(live.js)이 그 하루를 붙인 결과와, 파이썬 규칙이 처음부터 다시 낸 결과를 견준다.

    python3 ta/tests/live_py.py [며칠=12]

지난 며칠을 하루씩 떼어 보고, 실제 봉에 더해 ±12%까지 흔든 봉도 넣어 단계가 바뀌는 자리를 고루 지난다. 시세는 티커 파일의 320일만 쓴다."""
import json
import os
import subprocess
import sys

TA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, TA)
import intraday as I  # noqa: E402
import rules as R  # noqa: E402
import score as P  # noqa: E402
import stage as G  # noqa: E402

JS = """const fs=require('fs');global.window={PBLive:require('%s/../pb/live.js')};const T=require('%s/live.js'),X=JSON.parse(fs.readFileSync(0,'utf8'));T.use(X.D);
process.stdout.write(JSON.stringify(X.L.map(([q,v,on])=>T.step(q,v,on))))""" % (TA, TA)


def judge(b, on):
    c = b['close']
    st, n = R.states(c), len(c)
    k = n - 1
    while k > R.MIN_BARS and st[k - 1] == st[-1]:
        k -= 1
    lv = R.next_day_levels(c)
    a = dict(state=st[-1], since_days=n - k, close=c[-1], sell=lv['sell'], checks=R.trend_checks(c, R.sma(c, 200), R.rolling_max(c, 252), n - 1))
    s = P.scores(a, R.vol60(c))
    return a, s, G.find(b, on)


def main(days=12):
    L, want, D = [], [], json.load(open(os.path.join(TA, 'data', 'live.json'), encoding='utf-8'))
    at = 1000 * 0 + __import__('calendar').timegm(__import__('time').strptime(D['next'] + ' 15', '%Y-%m-%d %H'))
    names = [f[:-5] for f in sorted(os.listdir(os.path.join(TA, 'data', 't')))]
    for j, t in enumerate(names):
        if t.endswith(('.KS', '.KQ')):
            continue
        k = json.load(open(os.path.join(TA, 'data', 't', t + '.json'), encoding='utf-8'))['chart']
        if len(k['c']) < 320:
            continue
        for e in range(1, days + 1):
            cut = lambda x: x[:len(x) - e]                 # noqa: E731,B023
            b = dict(close=cut(k['c']), high=cut(k['h']), low=cut(k['l']), date=cut(k['t']))
            on = (j + e) % 2 == 0
            a, s, g = judge(b, on)
            q = I.row(b, a['state'], a['since_days'], None, None, s['buy']['value'], s['sell']['value'], g)
            i, w = len(b['close']), [1, .88, .95, .98, 1.02, 1.05, 1.12][(j + e) % 7]
            c, h, l = k['c'][i] * w, k['h'][i] * w, k['l'][i] * w
            v = [c, 0, at, b['close'][-1], None, h, l]
            L.append([q, v, on])
            want.append((t, e, w, judge({x: y + [z] for (x, y), z in zip(b.items(), (c, h, l, 'x'))}, on)))
    got = json.loads(subprocess.run(['node', '-e', JS], input=json.dumps(dict(D=D, L=L)), capture_output=True, text=True, check=True).stdout)
    bad, seen = 0, {}
    for (t, e, w, (a, s, g)), o in zip(want, got):
        z = o['g']
        seen[g['stage']] = seen.get(g['stage'], 0) + 1
        far = [n for n, x, y in (('atr', g['atr'], z['atr']), ('peak', g['peak'], z['peak']), ('cut', g['cut'], z['cut']), ('line', a['sell'], o['line']), ('mom', g['mom'], z['vm']), ('p', g.get('p', 0), z.get('p') or 0), ('gain', 1 + g.get('gain', 0), 1 + (z.get('gain') or 0))) if abs(x - y) > 2e-4 * max(1, abs(x))]
        far += [n for n, x, y in (('state', a['state'], o['state']), ('days', a['since_days'], o['days']), ('stage', g['stage'], z['stage']), ('tdays', g['days'], z['days']), ('more', g['more'], z['more']), ('back', bool(g.get('back')), bool(z.get('back'))), ('cor', g.get('cor_days'), z.get('cor_days'))) if x != y]
        far += ['fit'] if abs(g['fit'] * g['slope'] - z['vf']) > 1e-3 * max(1, abs(z['vf'])) else []
        far += [n for n, x, y in (('buy', s['buy']['value'], o['buy']), ('sell', s['sell']['value'], o['hold'])) if abs(x - y) > .11]
        if far:
            bad += 1
            if bad <= 15:
                print('틀림', t, e, w, far, {x: (g.get(x), z.get(x)) for x in ('stage', 'days', 'back', 'cor_days')}, a['state'], o['state'])
    print(f'{len(got)}번 견줌, 틀림 {bad}. 지나간 단계 {seen}')
    sys.exit(bad > 0)


if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))
