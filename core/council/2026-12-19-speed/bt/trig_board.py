# 5번: 지금 트리거판 — chart/data/t 마지막 날(12/18) 종가 기준, 주요 테마 대기 후보마다 사기·덜기 트리거 가격 (12/19 B). 결과 trig_board.json
# 사기: ① 받기 = 20일 최고 종가 − 1.5 ATR, 스윙저점(앞뒤 3일 저가), 50일선 가운데 지금 값 아래 가장 가까운 것 ② 돌파 = 20일 최고 종가(지금 아래일 때만)
# 덜기: 스윙저점 − 1 ATR 와 200일선 가운데 지금 값 아래 더 높은 것(그 아래로 종가가 닫히면 덜기). 크기 = 1 ÷ 60일 베타(SPY), 0.3~1.5로 묶음.
# 시험(trig_test·shadow retro) 결과 어느 트리거도 '아무 날'보다 테마 대비 낫지 않았다 — 이 표는 '언제 살지'의 약속을 숫자로 적어 두는 용도이고 알파 표가 아니다.
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import MEM  # noqa
B = os.path.dirname(os.path.abspath(__file__))
TH = ['메모리·저장', '반도체 장비', 'AI 연산칩', '네트워크칩', '파운드리', '광·네트워크장비', 'AI 서버·냉각', '전력·원전', '소프트웨어', '사이버보안', '대형 플랫폼']
spy = json.load(open('chart/data/t/SPY.json'))['chart']
sd = {d: i for i, d in enumerate(spy['t'])}
out = {'about': '공개 허브 — 보유·비중·계좌 없음. 매매 권유가 아니라 그림자 장부와 같은 규칙으로 계산한 대기 가격표.', 'asof': spy['t'][-1], 'themes': {}}
for th in TH:
    rows = []
    for t in MEM[th]:
        f = f'chart/data/t/{t}.json'
        if not os.path.exists(f):
            continue
        c = json.load(open(f))['chart']
        T = c['t']; C, H, L = (np.array(c[k], float) for k in ('c', 'h', 'l'))
        if len(T) < 200 or T[-1] != spy['t'][-1]:
            continue
        i = len(T) - 1
        tr = np.maximum(H - L, np.maximum(np.abs(H - np.r_[np.nan, C[:-1]]), np.abs(L - np.r_[np.nan, C[:-1]])))
        atr = float(np.nanmean(tr[i - 13:i + 1]))
        h20 = float(np.nanmax(C[i - 19:i + 1]))
        s50, s200 = float(np.nanmean(C[i - 49:i + 1])), float(np.nanmean(C[i - 199:i + 1]))
        sw = None
        for j in range(i - 3, i - 60, -1):
            if L[j] == np.min(L[j - 3:j + 4]) and L[j] < C[i]:   # 이미 깨진 저점은 건너뜀(두 번째 시각)
                sw = float(L[j]); break
        px = float(C[i])
        cand = {'20일 고점 −1.5ATR': h20 - 1.5 * atr, '스윙저점': sw, '50일선': s50}
        below = {k: v for k, v in cand.items() if v and v < px}
        buy_k, buy_v = (max(below.items(), key=lambda kv: kv[1]) if below else (None, None))
        top = min(px, buy_v) if buy_v else px   # 덜기는 늘 받기 아래(두 번째 시각 — 덜기가 받기보다 높던 5종목)
        trim = [v for v in ((sw - atr) if sw else None, s200) if v and v < top]
        trim_v = max(trim) if trim else (round(buy_v - atr, 2) if buy_v else None)
        ri = np.diff(C[i - 60:i + 1]) / C[i - 60:i]
        sc = np.array([spy['c'][sd[d]] if d in sd else np.nan for d in T[i - 60:i + 1]], float)
        rm = np.diff(sc) / sc[:-1]
        okb = ~(np.isnan(ri) | np.isnan(rm))
        beta = float(np.cov(ri[okb], rm[okb])[0, 1] / np.var(rm[okb], ddof=1))
        rows.append({'종목': t, '종가': round(px, 2), '사기(받기)': None if buy_v is None else round(buy_v, 2), '받기 근거': buy_k,
                     '받기까지%': None if buy_v is None else round((buy_v / px - 1) * 100, 1),
                     '사기(돌파)': round(h20, 2) if h20 >= px else None, '돌파까지%': round((h20 / px - 1) * 100, 1) if h20 >= px else None,
                     '덜기': None if trim_v is None else round(trim_v, 2), '덜기 근거': None if trim_v is None else ('200일선' if trim_v == s200 else ('스윙저점−1ATR' if sw and trim_v == sw - atr else '받기−1ATR')),
                     '덜기까지%': None if trim_v is None else round((trim_v / px - 1) * 100, 1),
                     '200일선 위': px > s200, 'ATR%': round(atr / px * 100, 1), '베타60': round(beta, 2), '크기(1÷베타)': round(min(1.5, max(0.3, 1 / beta)) if beta > 0 else 1.5, 2)})
    out['themes'][th] = rows
json.dump(out, open(os.path.join(B, 'trig_board.json'), 'w'), ensure_ascii=False, indent=1)
print(out['asof'], sum(len(v) for v in out['themes'].values()))
