# 오퍼스② 추가: 연도별 '늦은 값/피한 값' 분해(lag1), 국면맞춤 규칙 lag1·SMH 재검
import numpy as np, collections, datetime as dt
import bt_timing_o2 as m
R1q = m.table(m.M['QQQ'], 1, hs=(10,20,40)); R1s = m.table(m.M['SMH'], 1, hs=(10,20,40))
def cm(sel, key):
    g = collections.defaultdict(list)
    for x in sel:
        if key in x: g[x['d']].append(x[key])
    return np.mean([np.mean(v) for v in g.values()]) if g else np.nan
print('== 연도별 분해(QQQ, lag1, 날짜묶음): 통과율 | 통과군 바로−확인뒤(늦은 값) | 미통과군 바로(피한 값, −면 확인이 막아 줌)')
for k in 'AB':
    for h in (20, 40):
        for per in ['2022','2023','2024','2025','2026H1','2026H2']:
            if per.startswith('2026H'):
                a0 = dt.date(2026,1,1) if per=='2026H1' else dt.date(2026,7,1); a1 = dt.date(2026,6,30) if per=='2026H1' else dt.date(2026,12,31)
            else: a0, a1 = dt.date(int(per),1,1), dt.date(int(per),12,31)
            sel = [x for x in R1q if x['k']==k and a0<=x['d']<=a1 and ('바로',h) in x]
            yes = [x for x in sel if x[('conf',)]]; no = [x for x in sel if not x[('conf',)]]
            if len(sel) < 10: continue
            late = cm(yes, ('바로',h)) - cm(yes, ('이틀확인',h))
            print(f"{k} h{h} {per} n{len(sel)} 통과 {len(yes)/len(sel)*100:.0f}% | 늦은 값 {late:+.2f}%p | 피한 값 {cm(no,('바로',h)):+.2f} | 바로 전체 {cm(sel,('바로',h)):+.2f} 반+확인 {cm(sel,('반+확인',h)):+.2f}")
print('== 국면맞춤(원본 규칙) lag1, QQQ·SMH, 날짜묶음 평균')
def adaptive(x, h):
    r = ('바로' if x['fear'] else '반+확인') if x['k']=='A' else ('이틀확인' if x['vol'] else '바로')
    return x.get((r,h))
for bn, R in (('QQQ', R1q), ('SMH', R1s)):
    for nm, a0 in (('뒤2년', m.W['뒤2년']), ('1년', m.W['1년']), ('6개월', m.W['6개월'])):
        for k in 'AB':
            for h in (20, 40):
                sel = [x for x in R if x['k']==k and x['d']>=a0 and ('바로',h) in x]
                for x in sel: x[('ad',h)] = adaptive(x, h)
                print(f"{bn} {nm} {k} h{h} n{len(sel)}: 국면맞춤 {cm(sel,('ad',h)):+.2f} 바로 {cm(sel,('바로',h)):+.2f} 반+확인 {cm(sel,('반+확인',h)):+.2f} 이틀 {cm(sel,('이틀확인',h)):+.2f}")
