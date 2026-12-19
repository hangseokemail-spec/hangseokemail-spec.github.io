"""ANT 락업 압력·안전층 선 계산 (B 실행기 2026-12-19). 입력: stock/data/px/ANT.json + Mavros 그림 숫자."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
px = json.load(open(os.path.join(H, '../../../stock/data/px/ANT.json')))
c = px['c']; so = px['sh'][-1][1]
IPO = 83.0
FA = 0.09 * so  # 유통 = 상장주식의 9% 가정
FLOAT_B = 1.2e9
steps = [("2027-01-05",303e6),("2027-01-19",353e6),("2027-02-02",353e6),("2027-03말(연간실적 뒤)",4.1e9),
         ("2027-05-17까지(창업자)",3.0e9),("1분기 실적 뒤(4단계)",1.8e9),("2분기 실적 뒤(6단계)",3.1e9),("2027-11-18까지 나머지",1.9e9)]
rows=[]; fl=FLOAT_B
for d,n in steps:
    rows.append({"when":d,"shares":n,"vs_float_now":round(n/FLOAT_B,3),"vs_float_cum":round(n/fl,3),"vs_so":round(n/so,3)})
    fl += n
ten = c[-11]*0.97 if len(c)>10 else None
out = {"close":c[-1],"ipo":IPO,"vs_ipo":round(c[-1]/IPO-1,3),"shares_out":so,"float_9pct":round(FA),
       "cut_line_10d_-3pct_today":round(ten,2),"cut_line_next_session":round(c[-10]*0.97,2),"rebuy_20d_high_close":max(c[-20:]),
       "high_close":max(c),"ma10":round(sum(c[-10:])/10,2),"ma20":round(sum(c[-20:])/20,2),
       "vwap_proxy_mean_close":round(sum(c)/len(c),2),"first_close":c[0],
       "ret_5d":round(c[-1]/c[-6]-1,3),"ret_10d":round(c[-1]/c[-11]-1,3),"lockup":rows,
       "note":"1.2B는 그림 'Trades today'(지금 거래 가능한 주식)로 읽음 — 하루 거래량 아님. 9%×13.09B≈1.18B로 맞아떨어짐."}
json.dump(out, open(os.path.join(H,'calc.json'),'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
