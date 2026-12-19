# 연구석 ① 경보 신호 정의와 3단 덜기 비중(시험·미래값 점검이 같이 쓴다)
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import *
SPY, QQQ, SMH, VIX = M['SPY'], M['QQQ'], M['SMH'], M['IDX_VIX']
def lag(x, n): return np.r_[np.full(n, np.nan), x[:-n]]
ab = np.array([(P[t] > sma(P[t], 50)).astype(float) + np.where(np.isnan(sma(P[t], 50)), np.nan, 0) for t in P]); BR = np.nanmean(ab, 0) * 100
hi = np.array([P[t] >= rmax(P[t], 252) * .9999 for t in P]).sum(0); lo = np.array([P[t] <= rmin(P[t], 252) * 1.0001 for t in P]).sum(0); NHL = hi - lo
rv = lambda r, n: rstd(r, n) * 252 ** .5 * 100
HI = M['HYG'] / M['IEF']; DEF = (M['XLP'] / SPY + M['XLU'] / SPY * (M['XLP'][0] / M['XLU'][0]))
SIG = {
 '시장 폭: 50일선 위 10일에 −15%p': BR - lag(BR, 10) <= -15, '시장 폭: 50일선 위 45% 아래': BR < 45,
 '내린 날 많음(25일 중 −0.2%↓ 13일↑)': sma((RM['SPY'] < -.002).astype(float), 25) * 25 >= 13,
 '반도체 상대강도: SMH/SPY 10일 −4%': mom(SMH / SPY, 10) <= -.04, '반도체 상대강도 20일선 아래': (SMH / SPY) < sma(SMH / SPY, 20),
 '출렁임 급증(10일÷60일 1.4배↑)': rv(RM['SPY'], 10) / rv(RM['SPY'], 60) >= 1.4, '신저가>신고가': sma(NHL.astype(float), 3) < 0,
 'QQQ 10일선 아래': QQQ < sma(QQQ, 10), 'QQQ 20일선 아래': QQQ < sma(QQQ, 20), 'QQQ 50일선 아래': QQQ < sma(QQQ, 50),
 '신용: HYG/IEF 10일 −1%': mom(HI, 10) <= -.01, '신용: HYG/IEF 20일선 아래': HI < sma(HI, 20), 'VIX 20일 평균 1.2배↑': VIX >= 1.2 * sma(VIX, 20), 'VIX 20 위': VIX > 20, 'VIX 25 위': VIX > 25,
 '금리: IEF 10일 −1.5%': mom(M['IEF'], 10) <= -.015, '방어주로 이동: 10일 +2%': mom(DEF, 10) >= .02, 'QQQ 과열(50일선 +7%↑)': QQQ / sma(QQQ, 50) >= 1.07}
SIG = {k: np.nan_to_num(v).astype(bool) for k, v in SIG.items()}
def staged(score, th=(2, 3, 4), rel=1, hold=3):
    w = np.ones(N); cur = 0
    for i in range(1, N):
        s = score[i]; lv = 3 if s >= th[2] else 2 if s >= th[1] else 1 if s >= th[0] else 0
        if lv > cur: cur = lv
        elif s <= rel and max(score[max(0, i-hold+1):i+1]) <= rel: cur = 0
        elif lv < cur - 1: cur = lv + 1
        w[i] = [1, 2/3, 1/3, 0][cur]
    return w
sc = lambda L: sum(SIG[x].astype(int) for x in L)
PICK5 = ['금리: IEF 10일 −1.5%', 'QQQ 과열(50일선 +7%↑)', '방어주로 이동: 10일 +2%', '반도체 상대강도: SMH/SPY 10일 −4%', 'VIX 20 위']   # 2021~24 적중률로 고른 다섯(res_warn.selected)
