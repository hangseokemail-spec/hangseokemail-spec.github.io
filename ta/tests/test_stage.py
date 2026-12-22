"""추세의 자리(stage.py) 검사: 앞날을 보지 않는다(날을 잘라 다시 재도 같다). 조정의 시작이 시험에 쓴 계산과 같다.
  python3 ta/research/test_stage.py [티커 ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import data as D
import rules as R
import stage as G

bad = n = 0
for t in sys.argv[1:] or ['AAPL', 'NVDA', 'OKTA', 'XOM', 'JPM', 'INTC', 'TSLA', 'KO']:
    b = D.bars(t, None)
    N, was = len(b['close']), None
    for e in range(R.MIN_BARS + 6, N + 1):
        x = {k: (v[:e] if isinstance(v, list) and len(v) == N else v) for k, v in b.items()}
        r = G.find(x)
        c, hi, a = x['close'], max(x['close'][-252:]), G.atr(x['high'], x['low'], x['close'])[-1]
        n += 1
        ok = 0 < r['line'] and r['peak'] >= c[-1] - 1e-9
        if r['stage'] == G.END:
            ok &= c[-1] < r['line'] * 1.002                         # 끝 = 파는 선 아래
        if r['stage'] in (G.TRIM, G.HOLD):
            ok &= 0 <= r['p'] <= 1 and c[-1] <= r['peak']
            ok &= r['stage'] == G.HOLD or c[-r['cor_days']] <= r['peak'] - G.DEEP * G.atr(x['high'], x['low'], c)[-r['cor_days']] + 1e-6
        if was and was['stage'] in (G.TURN, G.LOAD) and r['stage'] == G.HOLD:
            ok = False                                              # 조정은 반드시 '덜어 낼 때'를 거친다
        if was and was['stage'] in (G.TRIM, G.HOLD) and r['stage'] in (G.TURN, G.LOAD):
            ok &= c[-1] > was['peak']                               # 조정은 새 고점으로만 끝난다
        bad += not ok
        if not ok:
            print('다름', t, x['date'][-1], r['stage'], was and was['stage'])
        was = r
print(f'{n}날 검사, 어긋남 {bad}')
sys.exit(bad > 0)
