# 아스트라 코드 검토: 실적 레이더 현금 칸(PR 874)
아래 바뀐 줄만 보고 한국어로 답한다. 첫 줄은 `통과` 또는 `고칠 것`. 이어서 결과가 틀리는 입력과 그때의 잘못된 값, 고칠 줄을 급한 순서로 적는다. 취향과 문턱 값(10%, 5%)은 따지지 않는다.
특히 볼 것: 네 분기 합의 분기 짝짓기(53주, 빠진 분기, 같은 분기 두 줄), 적자와 빈 분기 처리, 두 순이익 칸을 섞는지, 문장이 숫자와 어긋나는 경우.

```diff
diff --git a/core/radar/cash_gap.py b/core/radar/cash_gap.py
new file mode 100644
index 0000000000..d82c088cb7
--- /dev/null
+++ b/core/radar/cash_gap.py
@@ -0,0 +1,74 @@
+#!/usr/bin/env python3
+"""실적 레이더 현금 칸: 이익은 늘었는데 영업으로 번 현금은 따라오지 않은 회사를 가린다(12/30 석스님 "현금 칸만 넣기").
+
+정의는 12/30 검증 때 그대로다. 바꾸면 cash_gap_test.py의 숫자(켜짐 738건)가 어긋난다.
+  최근 네 분기 합을 1년 전 네 분기 합과 견준다.
+  켜짐 = 순이익이 두 번 다 흑자이고 10% 넘게 늘었는데, 영업현금은 5%보다 적게 늘었거나 줄었다.
+  은행, 보험, 자산운용은 영업현금의 뜻이 달라 셈하지 않는다.
+실적을 다시 살펴볼 표시일 뿐이다. 매도 신호, 추천 점수, 판단 기준에 넣지 않는다(1년 주가는 차이가 없었다).
+
+  gap(분기 목록, 티커, 오늘) → {'lit': True|False|None, 'why': None일 때 이유, 'end', 'ni', 'ni_p', 'cfo', 'cfo_p'}
+  say(gap 결과) → 화면에 놓을 세 문장(켜졌을 때만)
+분기 목록은 장부 radar/v2/numbers.json의 quarters 모양(end, net_income, net_any, op_cash, 달러).
+"""
+import datetime as D
+
+FIN = {'AXP', 'BAC', 'BLK', 'BRK-A', 'BRK-B', 'BX', 'C', 'CB', 'COIN', 'GS', 'HOOD', 'HSBC', 'JPM', 'KKR', 'MS', 'MUFG', 'PGR', 'RY', 'SAN',
+       'SCHW', 'SOFI', 'TD', 'WFC'}
+NI_UP, CFO_UP = .10, .05
+STALE = 200      # 마지막 분기가 이보다 오래됐으면 켜지 않고 모름으로 둔다
+PAST = {'n': 738, 'lit': 32, 'rest': 20}   # 2009~2026년 미국 159곳: 켜진 뒤 1년 안에 이익이 20% 넘게 줄거나 적자가 된 비율(%)
+
+
+def _t(s):
+    return s if isinstance(s, D.date) else D.date.fromisoformat(str(s)[:10])
+
+
+def _sum4(q, i, k):
+    if i is None or i < 3:
+        return None
+    if not 250 < (_t(q[i]['end']) - _t(q[i - 3]['end'])).days < 300:   # 분기가 빠졌으면 네 분기 합이 아니다
+        return None
+    x = [q[j].get(k) for j in range(i - 3, i + 1)]
+    return None if any(v is None for v in x) else sum(x)
+
+
+def gap(quarters, ticker=None, today=None, at=None):
+    q = sorted((x for x in quarters or [] if x.get('end')), key=lambda x: str(x['end']))
+    no = lambda w, **k: {'lit': None, 'why': w, **k}
+    if ticker in FIN:
+        return no('금융사')
+    if not q:
+        return no('분기 숫자 없음')
+    i = len(q) - 1 if at is None else at
+    end = _t(q[i]['end'])
+    if today and (_t(today) - end).days > STALE:
+        return no('숫자가 오래됨', end=str(end))
+    want = end - D.timedelta(days=round(91.31 * 4))
+    p = next((j for j in range(len(q)) if abs((_t(q[j]['end']) - want).days) <= 20), None)
+    # 순이익 칸이 하나라도 비면 여덟 분기 모두 같은 다른 칸(net_any)으로 셈한다. 두 칸을 섞지 않는다
+    ni, ni_p = next(((a, b) for a, b in ((_sum4(q, i, k), _sum4(q, p, k)) for k in ('net_income', 'net_any')) if a is not None and b is not None), (None, None))
+    cfo, cfo_p = _sum4(q, i, 'op_cash'), _sum4(q, p, 'op_cash')
+    if None in (ni, ni_p, cfo, cfo_p):
+        return no('여덟 분기가 다 있지 않음', end=str(end))
+    v = {'end': str(end), 'ni': ni, 'ni_p': ni_p, 'cfo': cfo, 'cfo_p': cfo_p}
+    if ni <= 0 or ni_p <= 0 or cfo_p <= 0:
+        return no('적자가 섞여 견줄 수 없음', **v)
+    return {'lit': bool((ni - ni_p) / ni_p > NI_UP and (cfo - cfo_p) / cfo_p < CFO_UP), 'why': None, **v}
+
+
+def usd(v):
+    a = abs(v)
+    return f'{a / 1e8:,.0f}억 달러' if a >= 1e10 else f'{a / 1e8:.1f}억 달러' if a >= 1e8 else f'{round(a / 1e6) * 100:,}만 달러'
+
+
+def say(g):
+    if not g or not g.get('lit'):
+        return None
+    a, b = g['cfo_p'], g['cfo']
+    cash = (f'영업으로 번 현금은 {usd(a)}였는데, 이제는 영업에서 {usd(b)}가 빠져나갔다' if b < 0 else
+            f'영업으로 번 현금은 {usd(a)}에서 {usd(b)}로 줄었다' if b < a * .995 and usd(a) != usd(b) else
+            f'영업으로 번 현금은 {usd(b)}로 1년 전과 비슷하다')
+    return {'head': '이익은 늘었는데 영업으로 번 현금은 따라오지 않았다',
+            'now': f"최근 네 분기 순이익은 {usd(g['ni_p'])}에서 {usd(g['ni'])}로 늘었다. {cash}.",
+            'past': f"팔라는 신호는 아니다. 예전에 이랬던 회사도 100곳 중 {100 - PAST['lit']}곳은 1년 뒤 이익이 크게 줄지 않았다(다른 회사는 {100 - PAST['rest']}곳)."}
diff --git a/core/radar/v3/company.html b/core/radar/v3/company.html
index 45dbfcb60e..9ff5512fb8 100644
--- a/core/radar/v3/company.html
+++ b/core/radar/v3/company.html
@@ -29,6 +29,8 @@ body{padding-top:var(--hd)}.top{position:fixed;top:0;left:0;right:0;z-index:40;b
 .dark{background:var(--nv);color:#fff}.dark h3{color:#9fb6d8}.dark .en{color:#7f9cc4}
 .cv{flex:1;min-height:90px;position:relative}.cv svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
 .row{display:grid;gap:9px;min-height:0}
+/* 이익은 느는데 영업현금은 그대로인 회사만 */
+@media (min-width:901px) and (min-height:561px){.c:has(.cgap) .cv{min-height:76px}}.cgap{flex:none;margin-top:4px;padding:5px 10px;border-radius:9px;background:#f3f6fb;font-size:calc(13px*var(--g,1));line-height:1.45}.cgap b{display:block;font-weight:800}.cgap p{margin:1px 0 0}.cgap .m{color:#4b5563}
 .kt{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;justify-content:space-around;flex:1}.kt li{position:relative;padding:3px 0 3px 25px;font-size:calc(15px*var(--g,1));line-height:1.5;font-weight:600}
 .kt li:before{content:attr(data-n);position:absolute;left:0;top:6px;width:18px;height:18px;border-radius:50%;background:#2b4d7d;font-size:11px;text-align:center;line-height:18px;color:#fff}.kt li.r:before{background:var(--rd)}
 .chip{display:inline-block;border-radius:6px;padding:1px 6px;font-size:11.5px;font-weight:800;color:#fff;white-space:nowrap}.up{background:var(--gr)}.dn{background:var(--rd)}.eq{background:#6b7280}
@@ -394,7 +396,7 @@ else if(M1)p2.push([1.25,`<div class="c"><h3>매출 100달러당 비용과 ${(pa
 if(hasM&&(!TOP||Q.filter(q=>q.om!=null||q.gm!=null).length>1))p2.push([1,`<div class="c"><h3>이익률 추이 <small>매출 대비${Q.some(q=>q.gm!=null)&&Q.some(q=>q.om!=null)?'. 누르면 그것만 진해진다':''}</small></h3><div class="cv"><svg id="c_mg"></svg></div></div>`]);
 /* 1억이 안 되는 회사는 만 달러로 적는다 */
 const fcS=U==='억 달러'&&Math.max(0,...Q.map(q=>Math.max(Math.abs(q.ocf||0),Math.abs(q.fcf||0))))<1,fcU=fcS?'만 달러':U,fcF=v=>fcS?Math.round(v*1e4/100)*100===0?'0':(Math.round(v*100)*100).toLocaleString('en-US'):f0(v);
-if(hasF)p2.push([1.25,`<div class="c"><h3>현금흐름 <small>${(()=>{const a=Q.filter(q=>q.fcf!=null&&q.ocf!=null);return a.length&&Math.max(...a.map(q=>Math.abs(q.ocf-q.fcf)))<.12*Math.max(...a.map(q=>Math.abs(q.fcf)))?`잉여현금, ${esc(fcU)}. 설비에 쓴 돈이 적어 영업현금과 비슷하다`:`숫자와 진한 칸은 잉여현금(${esc(fcU)}), 옅은 칸은 영업현금`})()}${Q.filter(q=>q.fcf!=null).length>1?'. 누르면 그것만 진해진다':''}</small></h3><div class="cv"><svg id="c_fcf"></svg></div>${lagX?`<div class="s k" style="font-size:.86em">현금 숫자는 ${esc(LX.lab)} 기준이다. 이번 분기 보고서가 나오면 바뀐다.</div>`:''}</div>`]);
+if(hasF)p2.push([1.25,`<div class="c"><h3>현금흐름 <small>${(()=>{const a=Q.filter(q=>q.fcf!=null&&q.ocf!=null);return a.length&&Math.max(...a.map(q=>Math.abs(q.ocf-q.fcf)))<.12*Math.max(...a.map(q=>Math.abs(q.fcf)))?`잉여현금, ${esc(fcU)}. 설비에 쓴 돈이 적어 영업현금과 비슷하다`:`숫자와 진한 칸은 잉여현금(${esc(fcU)}), 옅은 칸은 영업현금`})()}${Q.filter(q=>q.fcf!=null).length>1?'. 누르면 그것만 진해진다':''}</small></h3><div class="cv"><svg id="c_fcf"></svg></div>${D.cash_gap?`<div class="cgap"><b>${esc(D.cash_gap.head)}</b><p>${esc(D.cash_gap.now)}</p><p class="m">${esc(D.cash_gap.past)}</p></div>`:''}${lagX?`<div class="s k" style="font-size:.86em">현금 숫자는 ${esc(LX.lab)} 기준이다. 이번 분기 보고서가 나오면 바뀐다.</div>`:''}</div>`]);
 const GR=[];if(PX){const g=(k)=>LX[k]!=null&&PX[k]?(LX[k]/PX[k]-1)*100:null;[['매출','rev'],['매출채권','ar'],['재고','inv'],['설비투자','capex'],['연구개발비','rnd']].forEach(([n,k])=>{const v=g(k);if(v!=null&&isFinite(v)&&LX[k]>0&&PX[k]>0)GR.push([n,v,k])})}
 /* 이익의 튼튼함: 최근 네 분기를 그 앞 네 분기와 견준다. 답 한 줄, 그다음은 두 막대씩 */
 const usd=v=>{const a=Math.abs(v),n=v<0?'−':'';return a>=1e10?n+Math.round(a/1e8).toLocaleString('en-US')+'억':a>=1e8?n+(a/1e8).toFixed(1)+'억':n+(Math.round(a/1e6)*100).toLocaleString('en-US')+'만'};
diff --git a/core/radar/v3/gen.py b/core/radar/v3/gen.py
index 1dddb4f996..6401c49797 100644
--- a/core/radar/v3/gen.py
+++ b/core/radar/v3/gen.py
@@ -18,6 +18,7 @@ HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
 sys.path.insert(0, HERE)
 sys.path.insert(1, os.path.dirname(HERE))   # y1.py
 import company as old  # noqa: E402  (브로드컴 손질판 — 8-K·답 요지·번역)
+import cash_gap  # noqa: E402
 
 SINCE = '2026-11-15'
 MET = {  # 콜 카드 지표 → (한국어, 영어 약어)
@@ -830,6 +831,10 @@ def build(t, R, led, chains, web, K, XALL=None, EST=None):
          'chain': {'id': (ch or {}).get('id'), 'name': (ch or {}).get('name'), 'q': (ch or {}).get('question')}, 'web': webd,
          'tenq': C.get('tenq'), **({'scout': C['scout']} if C.get('scout') else {}), 'top100': C.get('group') == 'top100', 'built': R.get('built_at'),
          'src': {'xbrl': bool(xq), 'cards': [c['call_date'] for c in cs]}}
+    # 이익은 느는데 영업현금이 따라오지 않으면 현금흐름 칸에 세 문장(12/30 석스님 "현금 칸만 넣기"). 점수와 판단 기준에는 넣지 않는다
+    cg = cash_gap.say(cash_gap.gap(xq, t, dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()))
+    if cg:
+        D['cash_gap'] = cg
     return D
 
 
```
