"""arrows.js가 쓸 자료: 긴 시세를 여러 날의 화면 파일처럼 잘라 앞 값(z)과 함께 줄마다 하나씩 낸다. 인자: 몇 번째 묶음/묶음 수"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import carry  # noqa: E402

CH = os.path.join(HERE, '..', '..', 'chart', 'data')
part, of = map(int, (sys.argv[1] if len(sys.argv) > 1 else '0/1').split('/'))
for f in sorted(os.listdir(os.path.join(CH, 't')))[part::of]:
    src = {'d': json.load(open(os.path.join(CH, 't', f), encoding='utf-8')).get('chart')}
    try:
        h = json.load(open(os.path.join(CH, 'h', f), encoding='utf-8'))
        src.update(w=h['w'], m=h['m'])
    except (OSError, KeyError, ValueError):
        pass
    for tf, n in (('d', 180), ('w', 160), ('m', 100)):
        c = src.get(tf)
        if not c or len(c['c']) < n + 140 or any(None in c[k] for k in 'ohlcv'):
            continue
        L, days, old = len(c['c']), [], None
        for back in (20, 5, 1, 0):                 # 20봉 전, 5봉 전, 어제, 오늘 만든 파일
            b = {k: c[k][:L - back] for k in 'tohlcv'}
            x = {k: b[k][-n:] for k in 'tohlcv'}
            x['z'] = carry.seed(b['h'], b['l'], b['c'], n)
            # 긴 시세가 없는 곳: 어제 파일의 앞 값을 이어 간다. 배당으로 지난 값이 통째로 2% 낮아진 경우를 함께 본다
            k = 1 if old is None else .98
            t = {q: [v * k for v in x[q]] for q in 'hlc'}
            x['next'] = carry.seed(t['h'], t['l'], t['c'], n, old, x['t'][0]) if old else None
            x['k'] = k
            days.append(x)
            old = x
        print(json.dumps(dict(f=f, tf=tf, days=days, full={k: c[k] for k in 'tohlcv'})))
