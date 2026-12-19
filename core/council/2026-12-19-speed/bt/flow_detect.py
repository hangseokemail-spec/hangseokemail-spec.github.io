# 2·3번: 흐름 전환 감지기 정의와 성적. python3 core/council/2026-12-19-speed/bt/flow_detect.py
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
def share_above(k, n):
    u = np.zeros(N); c = np.zeros(N)
    for t in MEM[k]:
        s = sma(P[t], n); ok = ~np.isnan(s); u[ok] += P[t][ok] > s[ok]; c[ok] += 1
    return np.where(c > 0, u / np.maximum(c, 1), np.nan)
SPYC = M['SPY']
def once(x, gap=5):
    """같은 신호가 이어지면 첫날만(gap 거래일 쉼)"""
    o = np.zeros(N, bool); last = -99
    for i in np.where(x)[0]:
        if i - last > gap: o[i] = True
        last = i if o[i] else last
    return o
def detect(k, dd=-0.10, up=1.5, jump=0.5):
    a = TI[k]; r = TR[k]; sd = rstd(r, 60); h20 = rmax(a, 20); l5 = rmin(a, 5); l20 = rmin(a, 20)
    draw = a / h20 - 1; s10 = share_above(k, 10); rs = a / SPYC; rs10 = sma(rs, 10); rs5 = mom(rs, 5)
    sdrs = rstd(rets(rs), 60) * 5 ** .5; rlo = rmin(rs, 60); rhi = rmax(rs, 60)
    lag = lambda x, n: np.r_[np.full(n, np.nan), x[:-n]]
    recent_dd = rmin(draw, 5) <= dd
    z2 = (a / lag(a, 2) - 1) / (sd * 2 ** .5); z1 = r / sd
    adv = np.nanmean(np.array([R[t] > 0 for t in MEM[k]], float), axis=0)
    D = {}
    # 들어옴(+)
    D['a_급락뒤반등'] = recent_dd & ((z2 >= up) | (z1 >= up))                                     # 20일 고점 −10% 찍은 지 5일 안, 하루·이틀 상승이 평소 변동의 1.5배
    D['b_상대강도바닥전환'] = (rmin(rs / rlo, 10) <= 1.0000001) & (rs > rs10) & (lag(rs, 1) <= lag(rs10, 1)) & (rs5 > sdrs * 0.7)   # 60일 상대강도 바닥이 10일 안, 10일 평균 위로
    D['c_폭뒤집힘'] = ((s10 - lag(s10, 1) >= jump) | (s10 - lag(s10, 2) >= jump + .2)) & (adv >= .75) & (z1 > .5)   # 10일선 위 비율이 하루 50%p
    # 나감(−)
    runup = a / l20 - 1; recent_up = rmax(runup, 5) >= 0.10
    D['a-_급등뒤꺾임'] = recent_up & ((z2 <= -up) | (z1 <= -up))
    D['b-_상대강도천장꺾임'] = (rmax(rs / rhi, 10) >= .9999999) & (rs < rs10) & (lag(rs, 1) >= lag(rs10, 1)) & (rs5 < -sdrs * 0.7)
    D['c-_폭무너짐'] = ((s10 - lag(s10, 1) <= -jump) | (s10 - lag(s10, 2) <= -jump - .2)) & (adv <= .25) & (z1 < -.5)
    D = {n: np.nan_to_num(v).astype(bool) for n, v in D.items()}
    near = lambda x: np.array([x[max(0, i-2):i+1].any() for i in range(N)])
    c3 = sum(near(D[n]).astype(int) for n in ('a_급락뒤반등', 'b_상대강도바닥전환', 'c_폭뒤집힘'))
    c4 = sum(near(D[n]).astype(int) for n in ('a-_급등뒤꺾임', 'b-_상대강도천장꺾임', 'c-_폭무너짐'))
    D['겹침2+'] = c3 >= 2; D['겹침3'] = c3 >= 3; D['겹침2-'] = c4 >= 2
    return D, c3, c4
CACHE = {k: detect(k) for k in THEMES}
def ev_rows(name, themes=THEMES, B='SPY'):
    out = []
    for k in themes:
        for i in np.where(once(CACHE[k][0][name]))[0]:
            if i < F0 - 0: continue
            out.append((i, k, *[(fwd(TI[k], i, h) - fwd(M[B], i, h)) * 100 for h in (5, 10, 20)]))
    return out
def base(themes, i0, i1, B='SPY'):
    """아무 날이나 샀을 때(기저율): 같은 테마·같은 기간 모든 날"""
    o = {h: [] for h in (5, 10, 20)}
    for k in themes:
        for h in (5, 10, 20):
            a = TI[k]; b = M[B]; e = min(i1, N - h - 1)
            if e > i0: o[h].append((a[i0+h+1:e+h+1] / a[i0+1:e+1] - b[i0+h+1:e+h+1] / b[i0+1:e+1]) * 100)
    return {h: (np.mean(np.concatenate(v)), np.mean(np.concatenate(v) > 0)) if v else (np.nan, np.nan) for h, v in o.items()}
def table(themes, B):
    T = {}
    per = [('고르기 2021~24', F0, ISPL), ('밖 2025~26', ISPL, N)] + [(n, IDX[min(x for x in DATES if x >= d)], N) for n, d in WIN]
    for name in CACHE[next(iter(THEMES))][0]:
        rows = ev_rows(name, themes, B); sgn = -1 if '-' in name else 1
        for pn, i0, i1 in per:
            z = [r for r in rows if i0 <= r[0] < i1]; bs = base(themes, i0, i1, B); o = {'n': len(z), '날짜수': len({r[0] for r in z})}
            for j, h in enumerate((5, 10, 20)):
                v = np.array([r[2+j] for r in z], float); d = np.array([r[0] for r in z]); ok = ~np.isnan(v)
                if ok.sum() < 5: continue
                lo, hi = boot(d, v - bs[h][0])
                o[f'h{h}'] = dict(평균=round(float(np.nanmean(v)), 2), 기저=round(float(bs[h][0]), 2), 차=round(float(np.nanmean(v) - bs[h][0]), 2), 구간=[round(lo, 2), round(hi, 2)],
                                  맞음=round(float(np.mean(sgn * v[ok] > 0)) * 100), 기저맞음=round(float(bs[h][1] if sgn > 0 else 1 - bs[h][1]) * 100), n=int(ok.sum()))
            T[f'{name}|{pn}'] = o
    return T
def waves(k, up=0.10, B='SPY', hz=25):
    """흐름 물결: 시장 대비 상대강도가 바닥에서 25거래일 안 +10%(나감은 −10%) 움직인 구간의 시작(바닥)일"""
    rs = TI[k] / M[B]; out = []; i = F5
    while i < N - 5:
        w = rs[i:i+hz+1]; j = int(np.argmax(w >= rs[i] * (1 + up))) if np.any(w >= rs[i] * (1 + up)) else 0
        if j and rs[i] <= rs[max(0, i-5):i+6].min() * 1.0001:
            e = i + int(np.argmax(rs[i:i+hz+1])); out.append((i, i + j, e)); i = e + 1
        else: i += 1
    return out
def lead():
    """물결마다 감지기가 바닥에서 며칠 뒤 울렸나, 울린 다음 날 사면 몫의 몇 %가 남았나, +10% 도달 며칠 전인가"""
    res = {}
    for grp, th in (('전체', list(THEMES)), ('반도체', SEMI)):
        for name in ('a_급락뒤반등', 'b_상대강도바닥전환', 'c_폭뒤집힘', '겹침2+', '겹침3'):
            for pn, d0 in WIN:
                i0 = IDX[min(x for x in DATES if x >= d0)]; n = hit = 0; lags, left, early = [], [], []
                for k in th:
                    rs = TI[k] / SPYC; D = CACHE[k][0][name]
                    for b, t10, e in waves(k):
                        if b < i0: continue
                        n += 1; f = [i for i in range(b, min(e, N-2)) if D[i]]
                        if f:
                            hit += 1; i = f[0]; lags.append(i - b); early.append(t10 - i); left.append((rs[e] / rs[min(i+1, e)] - 1) / (rs[e] / rs[b] - 1) * 100)
                res[f'{grp}|{name}|{pn}'] = dict(물결=n, 잡음=round(100 * hit / n) if n else None, 바닥뒤_일=float(np.median(lags)) if lags else None, 도달10까지_일=float(np.median(early)) if early else None, 남은몫=round(float(np.median(left))) if left else None)
    return res
def false_alarm():
    """거짓 경보: 울린 다음 날부터 10일 안에 테마−시장이 +5%보다 −5%를 먼저 찍음(둘 다 아니면 '흐지부지')"""
    o = {}
    for name in ('a_급락뒤반등', 'b_상대강도바닥전환', 'c_폭뒤집힘', '겹침2+', '겹침3', 'a-_급등뒤꺾임', 'b-_상대강도천장꺾임', 'c-_폭무너짐', '겹침2-'):
        s = -1 if '-' in name else 1
        for grp, th in (('전체', list(THEMES)), ('반도체', SEMI), ('기술 전체', TECH)):
            for pn, d0 in WIN:
                i0 = IDX[min(x for x in DATES if x >= d0)]; c = [0, 0, 0]
                for k in th:
                    rs = TI[k] / SPYC
                    for i in np.where(once(CACHE[k][0][name]))[0]:
                        if i < i0 or i + 11 >= N: continue
                        w = s * (rs[i+2:i+12] / rs[i+1] - 1); u = np.argmax(w >= .05) if (w >= .05).any() else 99; d = np.argmax(w <= -.05) if (w <= -.05).any() else 99
                        c[0 if u < d else 1 if d < u else 2] += 1
                t = sum(c); o[f'{name}|{grp}|{pn}'] = dict(n=t, 맞음=round(100*c[0]/t) if t else None, 거짓=round(100*c[1]/t) if t else None, 흐지부지=round(100*c[2]/t) if t else None)
    return o
if __name__ == '__main__':
    out = {'성적_SPY대비_전체': table(list(THEMES), 'SPY'), '성적_SPY대비_반도체': table(SEMI, 'SPY'), '성적_QQQ대비_기술': table(TECH, 'QQQ'), '선행': lead(), '거짓경보': false_alarm()}
    json.dump(out, open(os.path.join(os.path.dirname(__file__), 'flow_detect.json'), 'w'), ensure_ascii=False, indent=0)
    for s in ('성적_SPY대비_전체', '성적_SPY대비_반도체', '성적_QQQ대비_기술'):
        print('==', s)
        for k, v in out[s].items():
            if 'h10' in v: print(f"{k:28s} n{v['n']:4d} " + ' | '.join(f"h{h} {v[f'h{h}']['평균']:+.2f}(차{v[f'h{h}']['차']:+.2f} {v[f'h{h}']['구간']} 맞{v[f'h{h}']['맞음']}/{v[f'h{h}']['기저맞음']})" for h in (5, 10, 20) if f'h{h}' in v))
    print('== 선행'); [print(k, v) for k, v in out['선행'].items() if '5년' in k or '1년' in k or '3개월' in k]
    print('== 거짓'); [print(k, v) for k, v in out['거짓경보'].items() if '5년' in k or '1년' in k]
