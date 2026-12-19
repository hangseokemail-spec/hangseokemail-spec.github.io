# 미래값 시험: 자료를 중간에서 잘라도 그날까지의 신호·요인·경보·비중이 전체 자료로 낸 것과 같은가. 다르면 앞날 값을 쓴 것.
#   python3 core/council/2026-12-19-speed/bt/flow_leak.py
import subprocess, sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
ONE = r'''
import sys, json, io, contextlib; sys.path.insert(0, %r)
import json as J; J.dump = lambda *a, **k: None
with contextlib.redirect_stdout(io.StringIO()):
    from flow_lib import *
    from flow_detect import CACHE, once
    from flow_pick import feats
    import res_sig as W
CUT = dt.date.fromisoformat(sys.argv[1]); e = max(i for i, d in enumerate(DATES) if d <= CUT); o = {}
for k in THEMES:
    for n, v in CACHE[k][0].items(): o['감지 ' + k + n] = [int(x) for x in np.where(once(v)[:e+1])[0]]
    for i in (e, e - 37):
        for t in MEM[k]:
            f = feats(k, t, i); o[f'요인 {t} {i}'] = None if f is None else [round(float(x), 8) if x == x else None for x in f.values()]
for n, v in W.SIG.items(): o['경보 ' + n] = [int(x) for x in np.where(v[:e+1])[0]]
L = W.PICK5
o['3단 비중'] = [round(float(x), 6) for x in W.staged(W.sc(L))[:e+1]]
print(J.dumps(o, ensure_ascii=False))
''' % HERE
bad = 0
for cut in ('2025-04-08', '2025-09-30', '2026-06-30', '2026-11-02'):
    r = [json.loads(subprocess.run([sys.executable, '-c', ONE, cut], capture_output=True, text=True, check=True, env={**os.environ, **e}).stdout) for e in ({}, {'FLOW_END': cut})]
    d = [k for k in r[0] if r[0][k] != r[1].get(k)]; bad += len(d); print(cut, '견준 것', len(r[0]), '다른 것', len(d), d[:5])
print('미래값 새는 곳 없음' if not bad else '확인 필요'); sys.exit(bool(bad))
