"""'이렇게 되면'의 주가 선이 진짜인지: 선의 1% 안쪽과 바깥쪽 값으로 분석을 처음부터 다시 돌려, 적힌 답이 바깥쪽에서만 나오는지 본다."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import engine, pool, when

L = engine.library(); n = bad = 0; T = pool.screen()[0][::int(sys.argv[1]) if len(sys.argv) > 1 else 4]
real = engine.moat
# 두 번 돈다. 지금 읽은 결과 그대로, 그리고 모든 회사가 탄탄하다고 쳤을 때(가격 선 자체가 맞는지)
for name, f in (('지금', real), ('탄탄', lambda *a: dict(moat=True, read=dict(a='solid', st='')))):
    engine.moat = f
    for t in T:
        o = engine.analyze(t, lib=L)
        if name == '지금' and o.get('moat') is False and o.get('buy_px'):   # 해자를 확인하지 못하면 아무리 싸도 사세요가 아니다
            n += 1
            if o['entry'] == 'buy' or engine.analyze(t, price=o['buy_px'] * .9, lib=L).get('entry') == 'buy': bad += 1; print(t, '확인 없이 사세요')
        for x in when.conditions(o):
            assert x['what'] and x['gap'] and x['now'] != x['line'], (t, x)
            if x['id'] != 'price' or 'x' not in x: continue
            s = -1 if x['to'] == 'buy' else 1; k = 'holder' if x['to'] == 'sell' else 'entry'; got = [when.ANS.get(engine.analyze(t, price=x['x'] * (1 + s * d), lib=L).get(k)) for d in (-.01, .01)]
            if None in got: continue   # 시가총액 확인에 걸려 보류되는 값
            n += 1
            if got[1] != x['ans'] or got[0] == x['ans']: bad += 1; print(name, t, x['what'], x['ans'], got)
print(f'{len(T)}곳, 확인 {n}개 가운데 어긋난 것 {bad}개'); sys.exit(bool(bad))
