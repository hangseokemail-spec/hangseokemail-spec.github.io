"""Stock Indicators 공개 예제의 숫자만 비교한다. 표준 입력 또는 Default.csv 경로를 받는다."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine as E


def check(rows):
    h, l, c, v = map(list, zip(*rows))
    assert len(h) == 502
    values = E.indicators(dict(h=h, l=l, c=c, v=v))
    values['trend14'] = E.supertrend(h, l, c, 14)
    # 예제의 돈치안 채널은 직전 20일, 화면은 그날까지 20일이다. 같은 20일끼리 본다.
    checks = [('ichi', 249, 257.15), ('base', 249, 253.085), ('cloudA', 249, 246.3125),
              ('cloudB', 249, 241.685), ('kc', 501, 262.1873), ('kcLow', 501, 236.5165),
              ('dc', 19, 217.02), ('dcLow', 19, 211.52), ('cmf', 49, .350596),
              ('cmf', 501, -.123754), ('srsi', 501, 89.8385), ('signal', 249, 33.2716),
              ('trend14', 14, 210.6157), ('trend14', 151, 232.8520), ('trend14', 152, 237.6436),
              ('trend14', 249, 253.8008), ('trend14', 501, 250.7954)]
    for key, i, ref in checks:
        assert round(values[key][i], 6 if key == 'cmf' else 4) == ref, (key, i, values[key][i])
    # Intraday.csv 첫 두 봉. 두 봉의 거래량 가중 평균을 대조한다.
    f = E.flows([367.62, 367.48], [367.36, 367.19], [367.46, 367.19], [407870, 173406], 2)
    assert round(f['vwap'][-1], 4) == 367.4223
    print('공개 예제 18개 통과')


if __name__ == '__main__':
    with (open(sys.argv[1], encoding='utf-8-sig') if len(sys.argv) > 1 else sys.stdin) as src:
        check([[float(r[k]) for k in ('high', 'low', 'close', 'volume')] for r in csv.DictReader(src)])
