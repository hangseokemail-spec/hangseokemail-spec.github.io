"""chart-daily 멈춤 진단(12/23 금융 신선도): 슈퍼트렌드 계산이 서버에서만 수십 분 걸리는 까닭을 서버에서 직접 잰다.
읽기만 함 — 캐시(chart_px)·패키지를 바꾸지 않는다. 결과는 core/ops/chart_st_diag.txt 한 장."""
import os, sys, time, glob, subprocess, importlib, json

out = sys.argv[1] if len(sys.argv) > 1 else 'core/ops/chart_st_diag.txt'
L = []
say = lambda *a: L.append(' '.join(str(x) for x in a))
say('# chart-daily 슈퍼트렌드 진단', time.strftime('%F %T'), 'KST' if time.tzname else '')
say('python', sys.version.split()[0], sys.executable)
for m in ('numpy', 'pandas', 'pandas_ta_classic', 'numba', 'talib', 'ta'):
    try:
        x = importlib.import_module(m); say('pkg', m, getattr(x, '__version__', '?'), getattr(x, '__file__', ''))
    except Exception as e:
        say('pkg', m, '없음', type(e).__name__)
try:
    say('loadavg', open('/proc/loadavg').read().strip())
    a = open('/proc/stat').readline().split()[1:]; time.sleep(5); b = open('/proc/stat').readline().split()[1:]
    d = [int(y) - int(x) for x, y in zip(a, b)]; tot = sum(d) or 1
    say('cpu 5초', 'user%.0f%% sys%.0f%% idle%.0f%% steal%.0f%%' % (100 * d[0] / tot, 100 * d[2] / tot, 100 * d[3] / tot, 100 * (d[7] if len(d) > 7 else 0) / tot))
except Exception as e:
    say('cpu', repr(e))
cache = os.path.join(os.environ.get('RUNNER_CACHE', '/srv/seoks/cache'), 'chart_px')
fs = glob.glob(os.path.join(cache, '*.csv'))
sz = sorted(((os.path.getsize(f), f) for f in fs), reverse=True)
say('cache', cache, len(fs), '파일', '합 %.1fMB' % (sum(s for s, _ in sz) / 1e6))
for s, f in sz[:8]:
    n = sum(1 for _ in open(f, encoding='utf-8', errors='replace'))
    say('큰 파일', os.path.basename(f), '%.2fMB' % (s / 1e6), n, '줄')
try:
    import numpy as np, pandas as pd, pandas_ta_classic as pta

    def load_csv(path):                           # chart/tools/signals.py load_csv와 같은 조정(talib 없이)
        df = pd.read_csv(path)
        df['date'] = pd.to_datetime(df.ts, unit='s').dt.normalize()
        df = df.drop_duplicates('date').set_index('date').sort_index()
        f = df.adjclose / df.close
        for k in ('open', 'high', 'low'): df[k] = df[k] * f
        df['close'] = df.adjclose
        return df[['open', 'high', 'low', 'close', 'volume']].astype(float)
    tm, t0 = [], time.time()
    for s, f in sz:
        if time.time() - t0 > 200: say('200초 넘어 멈춤', len(tm), '개 잼'); break
        d = load_csv(f)
        h, l, c = d['high'], d['low'], d['close']
        t = time.time()
        pta.supertrend(h, l, c, 10, 3.0)
        tm.append((time.time() - t, os.path.basename(f), len(d)))
    tm.sort(reverse=True)
    say('supertrend', len(tm), '종목 합 %.1f초' % sum(x[0] for x in tm))
    for x in tm[:6]: say('  느림', x[1], x[2], '봉', '%.2f초' % x[0])
except Exception as e:
    import traceback; say('시험 실패', traceback.format_exc()[-800:])
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L))
