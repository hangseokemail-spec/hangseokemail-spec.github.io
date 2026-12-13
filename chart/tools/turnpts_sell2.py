"""sell 쪽 변곡점 후보 수식 — 사전 등록 chart/db/turnpts/prereg2.json의 'stock_panel.sell' 목록(prereg2.json)을 원문 그대로 옮긴다(파라미터 바꾸지 않음).
함수 모양: def <id>(d, ctx) -> bool Series (원조건 F, d.index 기준). d 칸 o,h,l,c,v(조정가).
ctx: spy(DataFrame o,h,l,c,v), vix(Series 또는 None), C/R(전 종목 종가·로그수익 DataFrame), breadth50, udB, sector(dict 티커→섹터), t(지금 티커), cache(dict, 횡단면 계산 재사용).
첫날만(F & ~F.shift)·앞 250봉 버림은 turnpts.py가 한다. t 종가 이후 값을 쓰면 안 됨(python3 chart/tools/turnpts.py --side sell --local --check).

해석 메모(원문이 모호한 곳 — 가장 문자 그대로)
- 아스트라 수식의 'ATR20'은 G1.json method_notes ①대로 Wilder ATR20(turnpts.atr_w, 첫 값 = 첫 20개 TR 산술평균).
- Fable buy_climax의 'tr = (위와 같음)'은 sell_climax와 같은 TR, atr20 = tr.rolling(20).mean()(단순 평균, 원문 그대로).
- rolling(...).apply(raw=True)는 창 안에 NaN이 하나라도 있으면 NaN(pandas 기본 min_periods=창 길이) — numpy 판도 같게.
- 파이썬 슬라이스 표기 x[a:b]는 b 미포함.
"""
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as _swv

from turnpts import atr_w

CANDS = {}


