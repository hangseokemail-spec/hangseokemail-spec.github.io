# '최근에 통한 규칙을 따라가는' 메타 규칙(전진 시험): 신호일마다, 그날까지 결과가 확정된(신호일+h가 지난) 최근 L거래일 신호들의
# 성적이 가장 좋은 진입 규칙을 고른다. 석스님 12/19 "모든 룰을 최대한 트렌드에 맞게".
exec(open('bt_timing.py').read().split('# 국면 맞춤 규칙')[0])
import numpy as np
rows_s = sorted(rows, key=lambda x: x['d'])
for x in rows_s: x['i'] = idx[dt.date.fromisoformat(x['d'])]
def meta(kind, h, L, hmeasure=20):
    out = []
    sel = [x for x in rows_s if x['kind'].startswith(kind)]
    for x in sel:
        i = x['i']
        past = [y for y in sel if i - L <= y['i'] and y['i'] + hmeasure <= i]
        if len(past) < 8: continue
        best = max(RULES, key=lambda r: np.mean([y[(r, hmeasure)] for y in past if y[(r, hmeasure)] is not None] or [-99]))
        v = x[(best, h)]
        if v is not None: out.append((x['d'], best, v, x[('바로 사기', h)], x[('반은 지금·반은 확인 뒤', h)], x[('이틀 확인 뒤', h)]))
    return out
for kind in ('A', 'B'):
    for L in (40, 60, 120):
        for h in (20, 40):
            o = meta(kind, h, L)
            for nm, a0 in (('5년', '2021-12-17'), ('뒤 2년', '2024-12-18'), ('최근 1년', '2025-12-17'), ('최근 6개월', '2026-06-17'), ('최근 3개월', '2026-09-17')):
                z = [r for r in o if r[0] >= a0]
                if len(z) < 10: continue
                m = np.array([r[2] for r in z]); n = np.array([r[3] for r in z]); hc = np.array([r[4] for r in z]); c2 = np.array([r[5] for r in z])
                pick = collections.Counter(r[1] for r in z).most_common(2)
                print(f"{kind} 최근{L}일 보고 고름 h{h} {nm} n{len(z)}: 메타 {m.mean():+.2f}/하위10 {np.percentile(m,10):+.1f} | 바로 {n.mean():+.2f} | 반+확인 {hc.mean():+.2f} | 이틀 {c2.mean():+.2f} | 많이 고른 {pick}")
