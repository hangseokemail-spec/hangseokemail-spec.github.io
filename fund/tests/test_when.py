"""'이렇게 되면'의 주가 선이 진짜인지: 선의 1% 안쪽과 바깥쪽 값으로 분석을 처음부터 다시 돌려, 적힌 답이 바깥쪽에서만 나오는지 본다."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import engine, pool, when

L = engine.library(); n = bad = 0; T = pool.screen()[0][::int(sys.argv[1]) if len(sys.argv) > 1 else 4]
for t in T:
    o = engine.analyze(t, lib=L)
    for x in when.conditions(o):
        assert x['what'] and x['gap'] and x['now'] != x['line'], (t, x)
        if x['id'] != 'price': continue
        s = -1 if x['to'] == 'buy' else 1; k = 'holder' if x['to'] == 'sell' else 'entry'; got = [when.ANS.get(engine.analyze(t, price=x['x'] * (1 + s * d), lib=L).get(k)) for d in (-.01, .01)]
        if None in got: continue   # 시가총액 확인에 걸려 보류되는 값
        n += 1
        if got[1] != x['ans'] or got[0] == x['ans']: bad += 1; print(t, x['what'], x['ans'], got)
print(f'{len(T)}곳, 주가 선 {n}개 가운데 어긋난 것 {bad}개'); sys.exit(bool(bad))
