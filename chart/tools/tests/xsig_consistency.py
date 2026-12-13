# 화면 계산(최근 1000봉, chart/tools/xsig.py BARS)과 전체 기간 계산의 신호가 같은지 검사 — 협의 최종안 C-2 '값 일치 검사'.
# 자료: stock/data/px(조정 종가만, 1985~) — 칼만은 종가만 써서 그대로 비교. 돌리기: python3 chart/tools/tests/xsig_consistency.py
import json, sys, os, datetime as dt
import pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))
import tvpicks as TV, xsig as XS


def px(t):
    d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', f'{t}.json')))
    s = str(d['d0']); cur = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); dates = [cur]
    for g in d['dd'][:len(d['c']) - 1]:
        cur += dt.timedelta(days=g); dates.append(cur)
    c = pd.Series(d['c'], index=pd.to_datetime(dates))
    return pd.DataFrame({'o': c, 'h': c, 'l': c, 'c': c, 'v': 1.0})


bad = 0
for t in ('AAPL', 'NVDA', 'MSFT', 'JPM', 'XOM', 'KO'):
    D = px(t).iloc[-6000:]
    for sid, f in XS.IMPL.items():
        full = f(D, None).iloc[-250:]; part = f(D.iloc[-XS.BARS:], None).iloc[-250:]
        n = int((full.fillna(False) != part.fillna(False)).sum()); bad += n
        print(t, sid, '불일치', n)
print('합계 불일치', bad)
sys.exit(1 if bad else 0)
