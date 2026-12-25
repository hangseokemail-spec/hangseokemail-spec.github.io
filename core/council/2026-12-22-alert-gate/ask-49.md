저장소를 뒤지거나 명령을 돌리지 말고 아래 글만 읽고 답한다. 한국어로만. 코드를 손으로 따라가라.
너는 독립 검증자(아스트라)다. 매수·매도 휴대폰 알림의 문을 다시 열어도 되는지 정하는 검토다. 실수가 나면 이미 사고판 뒤라 되돌릴 수 없다. 편들지 말고 흠을 찾아라.

[배경] 트리거 한 장에는 약속(verify, 모두 맞아야 울림)과 풀림(release_verify, 판단 뒤 한 번이라도 닿으면 그 장은 닫히고 매수·매도 글을 멈춤)이 있다. 잰 값은 맞음(True)·아님(False)·모름(None)이고, 하나라도 모름이면 '아직 사고팔지 마세요'만 나간다. 종가는 확정된 것만 쓴다. 이익 추정(rev·eps)은 하루에 한 번쯤 수집하고, 하루 틀린 값이 들어올 수 있어 이틀 확인을 한다(est_log = 수집 날짜별 맞음·아님·못 잼(None)).

[앞 판 dbaad7bc0에서 네 답: 아니오 — '꼭' 3건, 다른 검증자 둘이 더 찾은 2건]
1. ^GSPC의 둘째 값이 SPY 대용이라 등락 차이만으로 둘이 함께 틀릴 수 있음. 2. 둘째 원천이 없는 옛 날(분할 전, 보관 밖)은 두 계산이 같은 첫 원천 값을 씀. 3. 종가와 나란히 둔 비중 풀림이 대조를 건너뜀. 4. 되짚는 날에 둘째가 없으면(국내 종목은 원래 없음) 첫 원천 하나로 닫힘. 5. '지나친 때의 말'을 첫 원천만으로 고름.
[이번 고침]
1. ^GSPC는 SPY 등락 ±0.5%를 두 번 재서 셋(첫 원천, +0.5%, −0.5%)이 모두 같은 답일 때만. 선에서 0.5% 안쪽이면 모름.
2. 답을 정한 날(마지막 days일, 되짚는 날 포함)은 둘째 종가가 꼭 있어야 하고 없으면 모름. 분할 전 날은 둘째 값을 분할 비율로 나눠 견줌. 이동평균 창의 옛 날 중 둘째가 없는 날은, 가장 큰 종가 하루가 ±30%(하루 급변 검사 문턱) 틀렸어도 답이 같을 때만 그 답(200일선이면 선에서 약 0.15%, 50일선이면 0.6% 안쪽이 모름). 1년 고점·최고 종가 돌파는 창 전부에 둘째가 있어야 함.
3. 비중은 _mix이거나 지난 기록을 읽을 때만 대조를 건너뛰고, 마지막 거래일의 지금 비중은 두 원천으로.
4. 위 2로 막힘. 국내 종목·다른 지수는 '둘째 원천이 없음'(stuck) — 판단 쪽 일감으로 넘김.
5. 지나친 때의 말이 따로 있는 장은 둘째 종가로도 단계를 재서 다르거나 없으면 '아직 사고팔지 마세요'.
- 알파카의 iex 대체 자료는 둘째 원천으로 쓰지 않는다. 둘째 원천을 못 읽으면 모두 모름.
- 마지막 거래일의 둘째 종가가 아직이면(보통 한국 08:40 전) 조용히 기다리고, 마감 8시간 뒤에도 없으면 '빠짐' → '아직 사고팔지 마세요'나 자료 빔 일감.
- 시험: 앞의 모든 장면을 두 원천이 같은 세상에서도 그대로 통과 + 새 장면, 모두 945개. 다른 시험도 통과.
[이미 정한 선] 발표 기관이 하나뿐인 값(미 10년물·하이일드 가산금리=FRED, 공포탐욕, 신용잔고), ^VIX의 CBOE 공식값, 석스님이 올린 보유, 분할 비율·날짜, 협의체가 정한 대세는 그 값을 믿는다. 이것을 흠으로 적으려면 '켠 뒤'에 적는다.

[물음]
가. fixed n=1~5: 위 다섯이 막혔나. 나. 새로 만든 구멍이 있나. 다. 켜도 되나(예/아니오). '아니오'는 이것만: 고장 없이, 또는 틀린 자료 하나로 (1) 틀린 매수·매도 글이 나가거나 (2) 꼭 가야 할 글을 아무 말 없이 영영 잃는 것. 늦는 것, 협의체·확인 일감으로 넘어가는 것, 고장이 둘 넘게 겹쳐야 하는 것은 '켠 뒤'.

[출력] JSON 하나만: {"answer":"예|아니오","fixed":[{"n":1,"ok":true,"why":"…"},{"n":2,"ok":true,"why":"…"}],"must":[{"where":"함수·줄","scene":"수집·종가 차례를 구체로","result":"…","fix":"…"}],"later":[{"where":"…","what":"…"}],"unsure":["이 재료만으로 확인하지 못한 것"]}

===== dbaad7bc0부터의 차이 =====
diff --git a/core/wealth/JUDGE.md b/core/wealth/JUDGE.md
index 736fbfdeb..01d9f653d 100644
--- a/core/wealth/JUDGE.md
+++ b/core/wealth/JUDGE.md
@@ -90,7 +90,7 @@
 - **단계마다 말이 바뀜(12/15 "미리 걸어둔 기준에 따라 행동요령 말이 달라지게")**: 단계 = `far`(기다림) → `near`(준비, 선 3% 안) → `hit`(지금, 선에 닿음) → `past`(지나침, 닿은 뒤 `past_pct`% 넘게 더 감 — 기본 5) · `back`(발동 뒤 선 밖으로 되돌아옴) · `watch`(코드가 못 재는 조건). **판단 쪽은 트리거마다 `say`{far, near, hit, past, back} 글을 걸어 둔다** — 단계마다 석스님이 무엇을 할지(예: far "아직 아무것도 안 함", near "주문 창에 수량만 미리", hit "5% 담기", past "닿은 뒤 더 갔으면 이번엔 쉬고 다음 선을 기다림" — 12/20 크기 규칙: 나눠 담기 문구 쓰지 않음). 자리표 `{d}`(거리 %)·`{lv}`(선 가격)·`{now}`(지금 값)·`{action}`(행동 칸). 없으면 코드 기본 말. `past_pct`로 '지나침' 기준을 트리거마다 바꿀 수 있다. 서버 `trigger_watch.py stage_of·say_of`와 화면 `wealth/live.js stageOf·sayOf`가 같은 규칙(시험 `core/wealth/test_live.mjs`).
 - **'지금 할 일'은 발동한 것만(12/22)**: 선에 닿았어도 약속한 조건이 남았으면 화면은 "선에는 닿음 — 아직 할 일 아님. 남은 확인: …"이라고 말한다. 심리 지표·50일선 위 비율을 조건으로 쓰면 그 거래일 값이 들어온 뒤에만 울린다(50일선 위 비율은 한국 시각 오후에 들어옴). 풀렸다 다시 맞은 같은 할 일은 "○/○에 알린 것과 같은 할 일"을 앞에 붙인다.
 - **하루 30% 넘게 움직였다 되돌린 종가는 자료 오류로 의심해 '모름'(12/22)**: 진짜 움직임이면 원출처 둘로 확인한 뒤 비공개 장부 `wealth/jump_ok.json`에 `{"종목": {"YYYY-MM-DD": 확인한 종가}}`로 적으면 풀린다. 이익 추정 %는 '상향 5% 이상'·'하향 5% 이상'처럼 방향까지 적는다(못 읽으면 린트가 막음).
-- **확정 종가는 두 원천이 같은 답을 낼 때만(12/23 아스트라 19차)**: 종가·이동평균·고점·비중 조건은 공동 시세 풀과 둘째 원천(미국 종목·ETF = 알파카, 없는 날만 키움 · ^VIX = CBOE 공식 · ^GSPC = SPY 등락)으로 따로 재서, 선의 같은 쪽일 때만 맞음·아님이다(값이 조금 달라도 같은 쪽이면 통과). 다르면 모름, 둘째가 아직이면 조용히 기다렸다가(아침 8시 전후) 낸다. 해제도 같다. 국내 종목과 다른 지수는 둘째 원천이 없어 코드가 매매 글을 내지 않는다 — 협의체가 직접 확인해 판단으로 낸다. 금리·신용 가산금리·공포탐욕·신용잔고처럼 발표 기관이 하나뿐인 값은 그 기관의 값을 믿는다.
+- **확정 종가는 두 원천이 같은 답을 낼 때만(12/23 아스트라 19차)**: 종가·이동평균·고점·비중 조건은 공동 시세 풀과 둘째 원천(미국 종목·ETF = 알파카, 없는 날만 키움 · ^VIX = CBOE 공식 · ^GSPC = SPY 등락, 선에서 0.5% 안쪽이면 모름)으로 따로 재서, 선의 같은 쪽일 때만 맞음·아님이다(값이 조금 달라도 같은 쪽이면 통과). 다르면 모름, 둘째가 아직이면 조용히 기다렸다가(아침 8시 전후) 낸다. 해제도 같다. 지난 날을 되짚는 풀림도 그날 둘째 종가가 있어야 한다. 이동평균은 둘째가 없는 옛 하루가 30% 틀렸어도 답이 같을 때만, 1년 고점은 둘째 원천이 1년치 쌓일 때까지 모름이니 쓰지 않는다. 국내 종목과 다른 지수는 둘째 원천이 없어 코드가 매매 글을 내지 않는다 — 협의체가 직접 확인해 판단으로 낸다. 금리·신용 가산금리·공포탐욕·신용잔고처럼 발표 기관이 하나뿐인 값은 그 기관의 값을 믿는다.
 - **이익 추정 조건은 날짜가 다른 수집 두 번이 이어서 같을 때만 맞음(12/22)**: 하루 틀린 추정으로 매도가 나가지 않게 코드가 기다린다(`est_log`). 풀림 조건의 추정도 같다 — 기다리는 동안은 울리지도 풀리지도 않는다. **풀림에서 종가와 추정을 `all`로 묶지 않는다** — 종가만이나 추정만으로 따로 적거나 트리거를 나눈다(묶으면 린트가 막고 그 장은 울리지 않음). **이익 추정이 든 장(약속·풀림·화면용 선)은 코드가 매매 글을 내지 않는다(12/23 아스트라 18차)**: 원천이 하나라 어제 값이 틀렸거나 지난 풀림을 놓친 것을 코드가 가를 수 없다. 나머지 조건이 다 맞으면 휴대폰엔 '아직 사고팔지 마세요'만 가고 서버가 B 일감 `wealth-추정대조-<날짜>`를 만든다. 협의체(Fable 최종, 아스트라 필수)가 야후가 아닌 원천으로 이어진 두 수집 날짜의 값과 판단 뒤 풀림에 닿은 적이 있는지 확인하고, 맞으면 그 장을 '대체됨'으로 닫고 추정을 뺀 새 장(종가 조건, 확인한 값·날짜·원천은 `basis`)과 새 판단으로 낸다. 아니면 `est_note`에 이유 한 줄. 풀림도 같다 — 추정 때문에만 풀림에 닿은 장은 코드가 닫지 않고 `est_rel`을 적어 같은 일감으로 넘긴다(종가 등 다른 풀림이 닿으면 지금처럼 닫음). 옛 `est_ok` 칸은 이제 아무 일도 하지 않는다. **새로 거는 장에는 되도록 추정을 넣지 않는다.**
 - **`stuck` 칸이 생긴 장은 다시 판단해야 울린다(12/22)**: 계좌·판단 날짜가 없거나, 화면용 선을 못 재거나(verify가 뜻을 다 담으면 `cond_role: "screen"`), 같은 종목에 더 새 판단이 있거나, 글과 verify가 어긋난 장. 휴대폰 글 대신 B 일감 '다시판단'이 간다 — 아직 맞으면 고치고 `confirmed_at`, 아니면 '대체됨'.
 - **휴대폰의 할 일은 `action` 하나(12/22)**: 앱·텔레그램·B 알림이 모두 같은 글을 쓴다. `say.hit`은 쓰이지 않고(닿았을 때는 늘 기본 말 + `action`), `say.past`를 적으면 지나친 단계에서는 그 말이 세 채널의 할 일이 된다. `say.hit`·`say.past`의 크기(절반·전부·N주·N%)는 `action`에도 있어야 한다(다르면 린트가 막고 알림도 안 나감). 할 일을 고칠 때는 `action`을 고친다 — 근거·조건만 고치면 같은 할 일을 다시 알리지 않는다. `release_verify`에 `released`를 쓰면 `due`(발표 예정 때, 한국 시각 `YYYY-MM-DDTHH:MM`)를 꼭 적는다. 글에 '하향>상향'이라고 적었으면 `rev`의 `want`도 down. 대상이 둘이면 이익 추정 약속마다 종목을 적는다(안 적으면 린트가 막음). '지나침' 말로 울린 트리거는 값이 되돌아와도 그 말 그대로이고, 선 밖으로 되돌아온 동안에는 다시 알리지 않는다. 사는 조건의 `any` 갈래에 `released`를 쓸 때는 발표끼리만 묶는다(다른 조건은 밖에). 풀림은 판단한 뒤 확정 종가에 한 번이라도 닿았으면 풀린 것으로 본다(되돌아와도 다시 살아나지 않음 — 다시 쓰려면 새 판단). 발표 둘 중 하나로 풀리면 `any` 대신 `release_verify`에 발표마다 한 줄씩 적는다.
diff --git a/core/wealth/cond_check.py b/core/wealth/cond_check.py
index 0faa80988..4cb7ac1f2 100644
--- a/core/wealth/cond_check.py
+++ b/core/wealth/cond_check.py
@@ -52,7 +52,7 @@ DEFENSE = ('공격', '중립', '수비')
 LATE_H = 4               # 마감 뒤 이만큼 지나도 종가가 없으면 기다림이 아니라 자료 고장
 EST_WAIT = '이익 추정이 다음 수집에도 같은지 기다리는 중'
 EST_ASK = '협의체 확인을 기다리는 중'
-ALT_WAIT, ALT_MISS, ALT_DIFF = '둘째 원천의 종가를 기다림', '둘째 원천의 종가가 빠짐 — 시세 수집 확인', '두 원천의 종가가 서로 달라 확인'
+ALT_WAIT, ALT_MISS, ALT_DIFF, ALT_NONE = '둘째 원천의 종가를 기다림', '둘째 원천의 종가가 빠짐 — 시세 수집 확인', '두 원천으로 답이 안 정해짐 — 선에 아주 가깝거나 종가가 서로 다름', '종가를 대조할 둘째 원천이 없음'
 ALT_LATE_H = 8           # 알파카 일봉은 07:52~08:40에 들어옴 — 마감 뒤 이만큼 지나도 없으면 기다림이 아니라 고장
 LATE = (EST_WAIT, EST_ASK, ALT_WAIT, '확정 전', '아직 안 들어옴', '첫 종가를 기다림')      # 기다리면 풀리는 모름(마감 직후) — 할 일이 틀어진 것이 아님
 
@@ -259,7 +259,11 @@ def facts(hub, L, syms, t, pool_sym=lambda s, h=None: s, series=(), oldest=None)
             except Exception:  # noqa: BLE001
                 r[p] = []
         F['bars'][s] = [(str(b.get('date'))[:10], _num(b.get('close')), _num(b.get('split'))) for b in (r.get(p) or [])]
-    F['alt'] = alt_closes(hub, ps, F['bars'], t)
+    try:
+        F['alt'] = alt_closes(hub, ps, t)
+    except Exception as ex:  # noqa: BLE001 — 못 읽으면 종가 조건은 모두 '모름'
+        print(f'둘째 원천 종가 못 읽음: {type(ex).__name__}', file=sys.stderr)
+        F['alt'] = {}
     e = B.load(os.path.join(hub, 'core', 'data', 'yf_est.json'), {}) or {}
     F['est'] = {'at': str(e.get('at') or '')[:10], 'fail': e.get('fail') or [], 'data': e.get('data') or {}}
     for k, fn, get in (('fg', 'us_sentiment.json', lambda v: v.get('fg')), ('a50', 'us_breadth.json', lambda v: (v.get('spx') or {}).get('a50'))):
@@ -301,15 +305,20 @@ def facts(hub, L, syms, t, pool_sym=lambda s, h=None: s, series=(), oldest=None)
     return F
 
 
-def alt_closes(hub, ps, bars, t, days_back=60):
-    """둘째 원천의 확정 종가 {대상: {날짜: 종가}} — 종가 하나가 틀려 매수·매도 글이 나가거나 장이 닫히지 않게 대조용(12/23 아스트라 19차).
-    미국 종목·ETF = 서버에 이미 받아 둔 알파카 일봉(없는 날만 키움), ^VIX = CBOE 공식값, ^GSPC = 앞날 종가에 SPY(알파카)의 그날 등락을 곱한 값. 바깥 호출 없음."""
+def alt_closes(hub, ps, t, days_back=140):
+    """둘째 원천의 확정 종가 {대상: {날짜: 종가}}(분할 반영 전 값) — 종가 하나가 틀려 매수·매도 글이 나가거나 장이 닫히지 않게 대조용(12/23 아스트라 19·20차).
+    미국 종목·ETF = 서버에 이미 받아 둔 알파카 일봉(SIP만, 없는 날은 키움), ^VIX = CBOE 공식값. ^GSPC는 독립 종가가 없어 SPY 등락으로 견줌(_two). 바깥 호출 없음."""
     want, got = set(ps.values()) | {'SPY'}, {}
     for src in ('alpaca', 'kiwoom'):
-        base, mine = P.alt_root(src), {}
+        base, mine, sat = P.alt_root(src), {}, False
         for i in range(days_back + 1) if base else ():
-            j = B.load(os.path.join(base, (t.date() - dt.timedelta(days=i)).isoformat(), 'us_daily.json'), None)   # 새 파일부터 — 고쳐진 값이 이김
-            syms = j.get('syms') if isinstance(j, dict) else None
+            d = t.date() - dt.timedelta(days=i)
+            sat = False if d.weekday() == 6 else sat
+            if i > 7 and sat:   # 파일마다 최근 5거래일이 들어 있어 지난 주는 토요일 것 하나면 됨
+                continue
+            j = B.load(os.path.join(base, d.isoformat(), 'us_daily.json'), None)   # 새 파일부터 — 고쳐진 값이 이김
+            syms = j.get('syms') if isinstance(j, dict) and (src != 'alpaca' or j.get('feed') == 'sip') else None   # 거래소 한 곳(iex) 값은 공식 종가와 달라 안 씀
+            sat = sat or bool(syms) and d.weekday() == 5
             for p in want if isinstance(syms, dict) else ():
                 for r in syms.get(p) or syms.get(p.replace('.', '-')) or []:
                     if isinstance(r, list) and len(r) > 4 and _num(r[4]):
@@ -318,30 +327,62 @@ def alt_closes(hub, ps, bars, t, days_back=60):
             got[p] = {**z, **got.get(p, {})}
     cb = (B.load(os.path.join(hub, 'core', 'series', 'us_cboe.json'), {}) or {}).get('data')
     got['^VIX'] = {str(d)[:10]: _num(v.get('vix')) for d, v in cb.items() if isinstance(v, dict) and _num(v.get('vix'))} if isinstance(cb, dict) else {}
-    spy, spx = got.get('SPY') or {}, [(r[0], r[1]) for r in bars.get('^GSPC') or [] if r[1]]
-    got['^GSPC'] = {d: c0 * spy[d] / spy[d0] for (d0, c0), (d, _) in zip(spx, spx[1:]) if spy.get(d) and spy.get(d0)}
-    return {s: got.get(p) or {} for s, p in ps.items()}
+    return {**{s: got.get(p) or {} for s, p in ps.items()}, 'SPY': got.get('SPY') or {}}
+
+
+SPY_GAP = .005   # SPY와 S&P500의 하루 등락 차이(배당락일 0.3%쯤)보다 넉넉하게 — 선에서 이보다 가까우면 SPY로는 못 가림
+
+
+def _seen(F, k, rows, gap=0.0):
+    """둘째 원천의 종가를 첫 원천과 같은 기준으로 {날짜: 값} — 분할 전 날은 분할 비율로 나눔. ^GSPC는 앞날 종가 × SPY 등락 × (1+gap)."""
+    A = F['alt'].get(k) or {}
+    if k == '^GSPC' and not A:
+        spy = _seen(F, 'SPY', F['bars'].get('SPY') or [(d, 1, None) for d in sorted(F['alt'].get('SPY') or {})])
+        return {b[0]: a[1] * spy[b[0]] / spy[a[0]] * (1 + gap) for a, b in zip(rows, rows[1:]) if a[1] and spy.get(a[0]) and spy.get(b[0])}
+    out, f = {}, 1.0
+    for d, _, sp in reversed(rows):
+        if A.get(d):
+            out[d] = A[d] / f
+        if sp not in (None, 0, 1):
+            f *= sp
+    return out
 
 
 def _two(v, x, F, floor):
-    """종가로 재는 항목을 두 원천으로 — 답이 같을 때만 그 답. 다르면 모름, 마지막 거래일의 둘째 종가가 아직이면 기다림.
-    지난 거래일은 둘째 종가가 있는 날만 바꿔 넣어 잼(대조는 그날 이미 했고, 없는 날은 첫 원천 그대로)."""
-    G = {**F, '_alt': True}
+    """종가로 재는 항목을 두 원천으로 — 답이 같을 때만 그 답, 다르면 모름. 답을 정한 날(마지막 days일)마다 둘째 종가가 있어야 하고(되짚는 날도), 아직이면 기다림.
+    창(이동평균)에만 드는 옛 날은 둘째가 없을 수 있음 — 그 가운데 하루가 급변 검사에 안 걸릴 만큼(30%) 틀렸어도 답이 같을 때만. 최고 종가를 보는 조건은 창 전부에 둘째가 있어야 함."""
+    G, ty = {**F, '_alt': True}, v.get('type')
     r = one(v, x, G, floor)
     if r['ok'] is None or r['ok'] is False and any(w in str(r['now']) for w in ('지남', '아직 시작 전', '기한 안에 못 맞춤')):   # 날짜로 정해진 '아님'은 종가 값과 상관없음
         return r
-    ks = list((F['hold'].get(str(v.get('account') or x.get('account') or '')) or {})) if v.get('type') == 'weight' else [str(v.get('ticker') or '')]
-    bars = dict(F['bars'])
+    n = int(v.get('days', 1)) if ty != 'weight' else 1
+    ks = list(F['hold'].get(str(v.get('account') or x.get('account') or '')) or {}) if ty == 'weight' else [str(v.get('ticker') or '')]
+    win = {'ma': int(v.get('ma') or 1), 'from_high': 252, 'roll_high': int(v.get('window') or 0) + 1}.get(ty, 1)
+    after = max((z for z in (start_ts(x, F), floor) if z), default=None)
+    sets = [{**F['bars']} for _ in range(2 if '^GSPC' in ks and not F['alt'].get('^GSPC') else 1)]
     for k in ks:
-        A, s = F['alt'].get(k) or {}, session(F['market'].get(k, 'us'), F['t'])[0]
-        if s.isoformat() not in A and not F.get('_now_t'):
-            slow = (F['t'] - close_ts(F['market'].get(k, 'us'), s)).total_seconds() > ALT_LATE_H * 3600
-            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {s.month}/{s.day} {ALT_MISS if slow else ALT_WAIT}"}
-        rows = F['bars'].get(k) or []
-        cut = max((z[0] for z in rows if z[2] not in (None, 0, 1)), default='')   # 분할 전 날은 둘째 원천이 옛 가격이라 견줄 수 없음
-        bars[k] = [(z[0], A[z[0]], z[2]) if z[0] >= cut and A.get(z[0]) else z for z in rows]
-    q = one(v, x, {**G, 'bars': bars}, floor)
-    return r if q['ok'] is r['ok'] else {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}"}
+        m = F['market'].get(k, 'us')
+        s, rows = session(m, F['t'])[0].isoformat(), F['bars'].get(k) or []
+        if not F['alt'].get(k) and (m != 'us' or k.startswith('^') and k != '^GSPC'):
+            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {ALT_NONE}", 'stuck': True}
+        for i, b in enumerate(sets):
+            A = _seen(F, k, rows, SPY_GAP * (1 - 2 * i) if len(sets) > 1 else 0.0)
+            b[k] = [(d, A.get(d, c), sp) for d, c, sp in rows]
+        use = [z for z in rows if z[0] <= s]
+        day = [z[0] for z in use[-n:] if z[0] == s or r['ok'] is True or not (v.get('since') and z[0] < v['since']) and (after is None or close_ts(m, dt.date.fromisoformat(z[0])) > after)]
+        miss = [d for d in ([z[0] for z in use[-(win + n - 1):]] if ty in ('from_high', 'roll_high') else day) if d not in A]
+        if miss:
+            wait = miss == [s] and (F.get('_now_t') or F['t']) - close_ts(m, dt.date.fromisoformat(s)) <= dt.timedelta(hours=ALT_LATE_H)
+            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {_md(miss[-1])} {ALT_WAIT if wait else ALT_MISS}"}
+        old = [z for z in use[-(win + n - 1):] if z[0] not in A and z[1]]
+        if old:
+            d = max(old, key=lambda z: z[1])[0]
+            sets += [{**b, k: [(z[0], z[1] / (1 + g), z[2]) if z[0] == d else z for z in b[k]]} for b in sets[:] for g in (JUMP, -JUMP)]
+    for b in sets:
+        q = one(v, x, {**G, 'bars': b}, floor)
+        if q['ok'] is not r['ok']:
+            return {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}"}
+    return r
 
 
 def _spike(rows, i, real=()):
@@ -456,7 +497,7 @@ def _ind_then(v, F, floor):
 def one(v, x, F, floor=None):
     """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
     ty = v.get('type') if isinstance(v, dict) else None
-    if ty in (*PX, 'weight') and 'alt' in F and not F.get('_alt') and not (ty == 'weight' and F.get('_past') is not None):
+    if ty in (*PX, 'weight') and 'alt' in F and not F.get('_alt') and not (ty == 'weight' and F.get('_past') is not None and (F.get('_mix') or not F.get('_cur'))):
         return _two(v, x, F, floor)
     acc = str(v.get('account') or x.get('account') or '') if isinstance(v, dict) else ''
     if F.get('_past') is not None and ty in NOW_ONLY and (F.get('_mix') or not F.get('_cur')):   # 지난 날을 다시 볼 때 — 추정·지표·보유의 지난 값은 되짚을 수 없음. 지금 값을 그날 종가와 섞지 않고,
diff --git a/core/wealth/trigger_watch.py b/core/wealth/trigger_watch.py
index 9f3e49020..f2b085f04 100644
--- a/core/wealth/trigger_watch.py
+++ b/core/wealth/trigger_watch.py
@@ -220,6 +220,13 @@ def fire_stage(x, m, F):
     got = [(*stage_of(x, z), z) for z in (m, m2)]
     got = [s for s in got if s[0] != 'watch']
     past = [s for s in got if s[0] == 'past']
+    two = CC._seen(F, k, rows) if rows and 'alt' in F else {}
+    if rows and 'alt' in F and rest_at(x, 'past'):   # 지나친 때의 말이 따로 있는 장 — 둘째 원천의 종가로도 같은 쪽일 때만(12/23)
+        if rows[-1][0] not in two:
+            return None
+        z = measure(x.get('cond'), k, {'px': {k: two[rows[-1][0]]}, 'bars': {k: [{'date': d, 'close': two.get(d, c), 'adjclose': two.get(d, c), 'volume': 1} for d, c, _ in rows]}, 'ind': {}, 'eps': {}})
+        if (stage_of(x, z)[0] == 'past') != (stage_of(x, m2)[0] == 'past'):
+            return None
     if past:
         return past[0]
     if not got and rest_at(x, 'past') and (x.get('cond') or {}).get('type') in ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high'):


===== alt_closes()·_seen()·_two()·_spike()·closes() 지금 모습 =====
def alt_closes(hub, ps, t, days_back=140):
    """둘째 원천의 확정 종가 {대상: {날짜: 종가}}(분할 반영 전 값) — 종가 하나가 틀려 매수·매도 글이 나가거나 장이 닫히지 않게 대조용(12/23 아스트라 19·20차).
    미국 종목·ETF = 서버에 이미 받아 둔 알파카 일봉(SIP만, 없는 날은 키움), ^VIX = CBOE 공식값. ^GSPC는 독립 종가가 없어 SPY 등락으로 견줌(_two). 바깥 호출 없음."""
    want, got = set(ps.values()) | {'SPY'}, {}
    for src in ('alpaca', 'kiwoom'):
        base, mine, sat = P.alt_root(src), {}, False
        for i in range(days_back + 1) if base else ():
            d = t.date() - dt.timedelta(days=i)
            sat = False if d.weekday() == 6 else sat
            if i > 7 and sat:   # 파일마다 최근 5거래일이 들어 있어 지난 주는 토요일 것 하나면 됨
                continue
            j = B.load(os.path.join(base, d.isoformat(), 'us_daily.json'), None)   # 새 파일부터 — 고쳐진 값이 이김
            syms = j.get('syms') if isinstance(j, dict) and (src != 'alpaca' or j.get('feed') == 'sip') else None   # 거래소 한 곳(iex) 값은 공식 종가와 달라 안 씀
            sat = sat or bool(syms) and d.weekday() == 5
            for p in want if isinstance(syms, dict) else ():
                for r in syms.get(p) or syms.get(p.replace('.', '-')) or []:
                    if isinstance(r, list) and len(r) > 4 and _num(r[4]):
                        mine.setdefault(p, {}).setdefault(str(r[0])[:10], _num(r[4]))
        for p, z in mine.items():
            got[p] = {**z, **got.get(p, {})}
    cb = (B.load(os.path.join(hub, 'core', 'series', 'us_cboe.json'), {}) or {}).get('data')
    got['^VIX'] = {str(d)[:10]: _num(v.get('vix')) for d, v in cb.items() if isinstance(v, dict) and _num(v.get('vix'))} if isinstance(cb, dict) else {}
    return {**{s: got.get(p) or {} for s, p in ps.items()}, 'SPY': got.get('SPY') or {}}


SPY_GAP = .005   # SPY와 S&P500의 하루 등락 차이(배당락일 0.3%쯤)보다 넉넉하게 — 선에서 이보다 가까우면 SPY로는 못 가림


def _seen(F, k, rows, gap=0.0):
    """둘째 원천의 종가를 첫 원천과 같은 기준으로 {날짜: 값} — 분할 전 날은 분할 비율로 나눔. ^GSPC는 앞날 종가 × SPY 등락 × (1+gap)."""
    A = F['alt'].get(k) or {}
    if k == '^GSPC' and not A:
        spy = _seen(F, 'SPY', F['bars'].get('SPY') or [(d, 1, None) for d in sorted(F['alt'].get('SPY') or {})])
        return {b[0]: a[1] * spy[b[0]] / spy[a[0]] * (1 + gap) for a, b in zip(rows, rows[1:]) if a[1] and spy.get(a[0]) and spy.get(b[0])}
    out, f = {}, 1.0
    for d, _, sp in reversed(rows):
        if A.get(d):
            out[d] = A[d] / f
        if sp not in (None, 0, 1):
            f *= sp
    return out


def _two(v, x, F, floor):
    """종가로 재는 항목을 두 원천으로 — 답이 같을 때만 그 답, 다르면 모름. 답을 정한 날(마지막 days일)마다 둘째 종가가 있어야 하고(되짚는 날도), 아직이면 기다림.
    창(이동평균)에만 드는 옛 날은 둘째가 없을 수 있음 — 그 가운데 하루가 급변 검사에 안 걸릴 만큼(30%) 틀렸어도 답이 같을 때만. 최고 종가를 보는 조건은 창 전부에 둘째가 있어야 함."""
    G, ty = {**F, '_alt': True}, v.get('type')
    r = one(v, x, G, floor)
    if r['ok'] is None or r['ok'] is False and any(w in str(r['now']) for w in ('지남', '아직 시작 전', '기한 안에 못 맞춤')):   # 날짜로 정해진 '아님'은 종가 값과 상관없음
        return r
    n = int(v.get('days', 1)) if ty != 'weight' else 1
    ks = list(F['hold'].get(str(v.get('account') or x.get('account') or '')) or {}) if ty == 'weight' else [str(v.get('ticker') or '')]
    win = {'ma': int(v.get('ma') or 1), 'from_high': 252, 'roll_high': int(v.get('window') or 0) + 1}.get(ty, 1)
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)
    sets = [{**F['bars']} for _ in range(2 if '^GSPC' in ks and not F['alt'].get('^GSPC') else 1)]
    for k in ks:
        m = F['market'].get(k, 'us')
        s, rows = session(m, F['t'])[0].isoformat(), F['bars'].get(k) or []
        if not F['alt'].get(k) and (m != 'us' or k.startswith('^') and k != '^GSPC'):
            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {ALT_NONE}", 'stuck': True}
        for i, b in enumerate(sets):
            A = _seen(F, k, rows, SPY_GAP * (1 - 2 * i) if len(sets) > 1 else 0.0)
            b[k] = [(d, A.get(d, c), sp) for d, c, sp in rows]
        use = [z for z in rows if z[0] <= s]
        day = [z[0] for z in use[-n:] if z[0] == s or r['ok'] is True or not (v.get('since') and z[0] < v['since']) and (after is None or close_ts(m, dt.date.fromisoformat(z[0])) > after)]
        miss = [d for d in ([z[0] for z in use[-(win + n - 1):]] if ty in ('from_high', 'roll_high') else day) if d not in A]
        if miss:
            wait = miss == [s] and (F.get('_now_t') or F['t']) - close_ts(m, dt.date.fromisoformat(s)) <= dt.timedelta(hours=ALT_LATE_H)
            return {**r, 'ok': None, 'now': f"{r['now']} — {k} {_md(miss[-1])} {ALT_WAIT if wait else ALT_MISS}"}
        old = [z for z in use[-(win + n - 1):] if z[0] not in A and z[1]]
        if old:
            d = max(old, key=lambda z: z[1])[0]
            sets += [{**b, k: [(z[0], z[1] / (1 + g), z[2]) if z[0] == d else z for z in b[k]]} for b in sets[:] for g in (JUMP, -JUMP)]
    for b in sets:
        q = one(v, x, {**G, 'bars': b}, floor)
        if q['ok'] is not r['ok']:
            return {**r, 'ok': None, 'now': f"{r['now']} · 둘째 원천 {q['now']} — {ALT_DIFF}"}
    return r


def _spike(rows, i, real=()):
    """i번째 종가가 하루에 크게 튀었다가 다음 날 튀기 전 값에 더 가깝게 돌아왔거나, 아직 다음 종가가 없어 가릴 수 없나 — 자료 오류 의심. real = 사람이 진짜 움직임이라고 확인한 날짜들."""
    a, b = rows[i - 1][1] if i > 0 else None, rows[i][1]
    if not a or not b or round(abs(b / a - 1), 9) <= JUMP or rows[i][0] in real:   # 딱 30%(국내 상한가)는 급변이 아님
        return False
    nxt = rows[i + 1][1] if i + 1 < len(rows) else None   # 다음 종가가 이어지면 오류가 아니라 진짜 움직임
    return not (nxt and round(abs(nxt / b - 1), 9) <= JUMP and abs(math.log(nxt / b)) < abs(math.log(nxt / a)))


def _real(F, k):
    """장부 wealth/jump_ok.json {종목: {날짜: 확인한 종가}} — 하루 급변이 자료 오류가 아니라고 확인한 날. 그 뒤 종가가 달라졌으면 확인은 무효."""
    j = F.get('jump_ok')
    v = next((v for z, v in j.items() if norm(z) == norm(k)), None) if isinstance(j, dict) else None
    now = {r[0]: r[1] for r in F['bars'].get(k) or []}
    return [d for d, c in v.items() if _num(c) and now.get(d) and abs(now[d] / _num(c) - 1) < .001] if isinstance(v, dict) else []


def closes(F, k, need=1, since_made=None, days=1):
    """→ (확정 종가 [(날짜, 값)…], None) 또는 (None, 까닭). 마지막은 반드시 끝난 마지막 거래일, 뒤에서 need일은 빠진 날 없이. 셈에 쓰는 마지막 days일은 급변도 봄."""
    m = F['market'].get(k, 'us')
    if m == 'none':
        return None, f'{k}는 정규장 종가가 없는 대상'
    try:
        s, final = session(m, F['t'])
    except ValueError:
        return None, '휴장일 표가 없어 거래일을 못 정함'
    if not final:
        return None, f'{s.month}/{s.day} 종가 확정 전'
    rows = [r for r in F['bars'].get(k) or [] if r[0] <= s.isoformat()]
    if not rows or rows[-1][0] != s.isoformat():
        slow = (F['t'] - close_ts(m, s)).total_seconds() > LATE_H * 3600
        return None, f'{k} {s.month}/{s.day} 종가가 ' + ('빠짐 — 시세 수집 확인' if slow else '아직 안 들어옴')
    d = s
    if len(rows) < need:
        return None, f'{k} 일봉이 모자람({len(rows)}/{need}일)'
    for r in rows[::-1][:need]:
        if r[0] != d.isoformat() or r[1] is None or r[1] <= 0:
            return None, f'{k} {d.month}/{d.day} 종가가 비었음'
        try:
            d = prev_session(m, d)
        except ValueError:
            return None, '휴장일 표가 없는 해까지 거슬러 가야 함'
    every = F['bars'].get(k) or []
    for i in range(len(rows) - 1, max(len(rows) - 1 - days, 0), -1):   # 연속으로 세는 날마다 — 첫날만 튄 자료로 '이틀 연속'이 맞지 않게(12/22 아스트라 9차)
        if _spike(every, i, _real(F, k)):
            return None, f'{k} {_md(rows[i][0])} 하루 {(rows[i][1] / rows[i - 1][1] - 1) * 100:+.0f}% — 자료 오류인지 확인'
    if since_made and (k in F.get('_split', ()) or any(r[2] not in (None, 0, 1) for r in rows if r[0] >= since_made)):
        return None, f'{k} 판단 뒤 주식 분할 — 기준 가격 다시 정함'
    return [(r[0], r[1]) for r in rows], None



===== one() 전체 =====
def one(v, x, F, floor=None):
    """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
    ty = v.get('type') if isinstance(v, dict) else None
    if ty in (*PX, 'weight') and 'alt' in F and not F.get('_alt') and not (ty == 'weight' and F.get('_past') is not None and (F.get('_mix') or not F.get('_cur'))):
        return _two(v, x, F, floor)
    acc = str(v.get('account') or x.get('account') or '') if isinstance(v, dict) else ''
    if F.get('_past') is not None and ty in NOW_ONLY and (F.get('_mix') or not F.get('_cur')):   # 지난 날을 다시 볼 때 — 추정·지표·보유의 지난 값은 되짚을 수 없음. 지금 값을 그날 종가와 섞지 않고,
        # 종가와 한 묶음이면 그날 적어 둔 기록(rel_log)으로, 기록이 없으면 모름. 그 밖은 '그때 안 닿음'(지금 값은 released가 따로 잼)
        if not F.get('_mix'):
            return {'text': str(ty), 'ok': False, 'now': '', 'asof': None}
        if _dated(v):
            return _ind_then(v, F, floor)
        ok = F['_past'].get(_leaf_id(v))
        if F.get('_cur'):   # 마지막 거래일 — 앞 회차에 적어 둔 것과 지금 값 가운데 하나라도 맞으면 맞음 — 적어 둔 '아님'은 지금의 '모름'을 덮지 않음(종가만 늦게 온 사이 추정이 뒤집힌 것, 12/22 아스트라 6차)
            c = one(v, x, {**F, '_past': None}, floor)
            return {**c, 'ok': True, 'now': f"{c['now']}(이 거래일에 앞서 잰 기록 맞음)"} if ok is True and c['ok'] is not True else c
        return {'text': str(ty), 'ok': ok, 'now': '그날 잰 기록' if ok is not None else NO_LOG, 'asof': None}
    made = made_of(x)
    after = max((z for z in (start_ts(x, F), floor) if z), default=None)

    def out(text, ok, now='', asof=None):
        return {'text': text, 'ok': ok, 'now': now, 'asof': asof}

    def fresh(k, vals):   # 판단·발표 뒤에 나온 종가만
        m = F['market'].get(k, 'us')
        end = _until(x)   # 기한 뒤에 나온 종가도 안 셈(미국·한국이 섞인 조건)
        if vals and vals[-1][0] > end:
            return []
        early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)   # 금리 지수는 주식보다 한 시간 먼저 끝남
        return [z for z in vals if after is None or close_ts(m, dt.date.fromisoformat(z[0])) - early > after]
    relf = max((z for z in (*rel_ts(x.get('verify'), F), floor) if z), default=None)

    def span(k, n, since=None):
        """뒤에서 실제로 셀 날 수(1~n) — 판단·발표·since 앞이라 안 셀 날의 빠진 일봉 때문에 막히지 않게."""
        m, c = F['market'].get(k, 'us'), 0
        try:
            d = session(m, F['t'])[0]
            early = dt.timedelta(hours=1 if str(k).upper() in RATES else 0)
            while c < n and (after is None or close_ts(m, d) - early > after) and (not since or d.isoformat() >= since):
                c, d = c + 1, prev_session(m, d)
        except ValueError:
            return n
        return max(c, 1)

    def wait(text, c):   # 셀 종가가 아직 없음. 기한 뒤 종가만 남았으면 기다려도 안 옴(미국·한국이 섞인 조건)
        if c[-1][0] > _until(x):
            return out(text, False, '기한 안에 못 맞춤', c[-1][0])
        return out(text, None, '판단 뒤 첫 종가를 기다림', c[-1][0])
    try:
        if ty in ('any', 'all'):
            if ty == 'all':   # 이 갈래 안에 발표 조건이 있으면 그 발표 뒤 종가만
                floor = max((z for z in (floor, *rel_ts(v['of'], F)) if z), default=None)
                if F.get('_past') is not None and any(z.get('type') in PX for z in leaves(v['of'])):
                    F = {**F, '_mix': True}
            sub = [one(s, x, F, floor) for s in v['of']]
            if not sub:
                raise ValueError
            oks = [s['ok'] for s in sub]
            if ty == 'all':
                ok = False if False in oks else None if None in oks else True
            else:
                ok = True if True in oks else None if None in oks else False
            return {**out((' 또는 ' if ty == 'any' else ' 그리고 ').join(s['text'] for s in sub), ok,
                          ' / '.join(str(s['now']) for s in sub if s['now'])), 'of': sub}
        if ty == 'human':
            return {**out(str(v['text']), None, '코드가 잴 수 없어 사람이 확인'), 'free': True}
        k = str(v.get('ticker') or '')
        n = int(v.get('days', 1))
        if ty in ('close', 'ma', 'from_high', 'roll_high') and n < 1:
            raise ValueError
        if ty in ('close', 'ma'):
            lim, op = float(v['value'] if ty == 'close' else v['pct']), v['op']
            OPS[op]
            w = int(v['ma']) if ty == 'ma' else 1
            text = (f'{k} 종가 {lim:g} {OPKO[op]}' if ty == 'close' else f'{k} 종가가 {w}일선 대비 {lim:+g}% {OPKO[op]}') + (f' {n}일 연속' if n > 1 else '')
            if v.get('since'):
                text += f"({_md(v['since'])}{'~' + _md(v['until']) if v.get('until') else '부터'})"
            try:
                if v.get('since') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() < v['since']:   # 되짚는 날이 셈을 시작하기 전 — 그 무렵 빠진 일봉에 막히지 않게
                    return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전")
                if v.get('until') and session(F['market'].get(k, 'us'), F['t'])[0].isoformat() > v['until']:
                    return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남")
            except ValueError:
                pass
            e = span(k, n, v.get('since'))
            c, why = closes(F, k, w + e - 1, made if ty == 'close' else None, days=e)
            if why:
                return out(text, None, why)
            if v.get('until') and c[-1][0] > v['until']:
                return out(text, False, f"정해 둔 날짜({_md(v['until'])}) 지남", c[-1][0])
            idx = range(len(c) - e, len(c))
            vals = [(c[i][0], c[i][1] if ty == 'close' else _pct(c[i][1], sum(z for _, z in c[i - w + 1:i + 1]) / w)) for i in idx]
            vals = fresh(k, vals)
            if not vals:
                return wait(text, c)
            vals = [z for z in vals if not v.get('since') or z[0] >= v['since']]
            if not vals:
                return out(text, False, f"{_md(v['since'])}부터 셈 — 아직 시작 전", c[-1][0])
            ok, now = _streak(vals, op, lim, n, (lambda z: f'{z:g}') if ty == 'close' else (lambda z: f'{z:+.1f}%'))
            return out(text, ok, now, c[-1][0])
        if ty == 'from_high':
            text = f"{k} 1년 고점보다 {abs(float(v['pct'])):g}% 이상 아래"
            e = span(k, n)
            c, why = closes(F, k, 252 + e - 1, made, days=e)   # 1년 고점은 빠진 날 없는 252거래일로만, 날마다 그날까지의 고점
            if why:
                return out(text, None, why)
            every = F['bars'].get(k) or []
            if any(_spike(every, max(range(i - 251, i + 1), key=lambda z: c[z][1]), _real(F, k)) for i in range(len(c) - e, len(c))):   # 하루만 튄 값이 1년 고점이 되어 '많이 내렸다'가 되지 않게
                return out(text, None, f'{k} 1년 고점이 하루만 튄 값 — 자료 오류인지 확인')
            vals = fresh(k, [(c[i][0], _pct(c[i][1], max(z for _, z in c[i - 251:i + 1]))) for i in range(len(c) - e, len(c))])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '<=', -abs(float(v['pct'])), n, lambda z: f'{z:+.1f}%')
            return out(text, ok, now, c[-1][0])
        if ty == 'roll_high':
            w = int(v['window'])
            c, why = closes(F, k, w + n, made, days=n)
            text = f'{k} 종가가 그 전 {w}일 최고 종가 위' + (f' {n}일 연속' if n > 1 else '')
            if why:
                return out(text, None, why)
            hi = max(z for _, z in c[-w - n:-n])   # n일 연속이면 넘기 시작한 날 전까지의 최고
            vals = fresh(k, c[-n:])
            if not vals:
                return wait(text, c)
            ok, now = _streak(vals, '>', hi, n, lambda z: f'{z:g}')
            return out(text, ok, f'{now} (최고 {hi:g})', c[-1][0])
        if ty in ('rev', 'eps'):
            pe = v.get('period') or '+1y'
            pko = {'0y': '올해', '+1y': '내년', '0q': '이번 분기', '+1q': '다음 분기'}[pe]
            text = (f"{k} {pko} 이익 추정 30일 {'상향이 하향보다 많음' if v['want'] == 'up' else '하향이 상향보다 많음'}" if ty == 'rev'
                    else f"{k} {pko} 이익 추정 {int(v['days'])}일 변화 {float(v['value']):g}% {OPKO[v['op']]}")
            E = F['est']

            def twice(text, ok, now):   # 풀림도 같음 — 하루 틀린 값으로 매도 장이 닫히지 않게(12/22 페이블). 기다리는 동안은 울리지도 풀리지도 않음
                if not EST_TWICE or F.get('_raw'):
                    return out(text, ok, now, E['at'])
                old = x['est_log'].get(_leaf_id(v)) if isinstance(x.get('est_log'), dict) else None
                old = old if isinstance(old, dict) else {}
                old = {d: o for d, o in old.items() if d < E['at'] and (dt.date.fromisoformat(E['at']) - dt.date.fromisoformat(d)).days <= EST_MAX_DAYS + 3}
                seq = [old[d] for d in sorted(old)] + [ok]
                if seq[-2:] != [ok, ok] and (ok or F.get('_rel') or _sure(seq)):   # 매매를 일으키는 쪽(약속의 맞음, 풀림의 맞음·아님)은 마지막 두 수집이 모두 같을 때만. 약속의 아님은 앞서 두 번 이어 맞았던 것이면 하루 더 기다림(하루 튄 아님으로 '풀렸습니다'가 안 나가게)
                    return out(text, None, f'{now} — {EST_WAIT}', E['at'])
                return out(text, ok, now, E['at'])
            age = (F['t'].date() - dt.date.fromisoformat(E['at'])).days if E.get('at') else 999
            if not 0 <= age <= EST_MAX_DAYS or k in [str(z.get('ticker') if isinstance(z, dict) else z) for z in (E.get('fail') or [])] or k not in E['data']:
                return out(text, None, '이익 추정 자료가 없거나 오래됨', E.get('at'))
            if ty == 'rev':
                r = (E['data'][k].get('eps_revisions') or {}).get(pe) or {}
                u, d = _num(r.get('upLast30days')), _num(r.get('downLast30days'))
                if u is None or d is None or u + d == 0:
                    return out(text, None, '추정을 바꾼 곳이 없음', E['at'])
                return twice(text, u > d if v['want'] == 'up' else d > u, f'상향 {u:g} · 하향 {d:g}')
            r = (E['data'][k].get('eps_trend') or {}).get(pe) or {}
            a, b = _num(r.get('current')), _num(r.get(f"{int(v['days'])}daysAgo"))
            if a is None or not b or b <= 0:   # 적자에서 % 변화는 방향이 뒤집힘
                return out(text, None, '추정 자료 없음(또는 적자라 % 비교가 안 됨)', E['at'])
            g = _pct(a, b)
            return twice(text, OPS[v['op']](g, float(v['value'])), f'{g:+.1f}%')
        if ty == 'ind':
            s = v['series']
            lim = float(v['value'])
            text = f'{IND_KO[s]} {lim:g} {OPKO[v["op"]]}'
            got = F['ind'].get(s)
            if not got or got[1] is None or not ind_fresh(s, got[0], F['t']):
                return out(text, None, '자료가 없거나 오래됨', got and got[0])
            # 신용잔고는 한 달 늦게 나오는 월간 자료라 일부러 뺌 — 발표 뒤 값을 기다리면 한 달 넘게 막힘
            if relf and s != 'margin_dd' and close_ts('us', dt.date.fromisoformat(str(got[0])[:10])) <= relf:
                return out(text, None, '발표 뒤 값 — 첫 종가를 기다림', got[0])   # 발표를 함께 약속했으면 발표 뒤에 끝난 날의 지표만(이익 추정은 거시 발표와 무관해 그대로)
            if s in ('fg', 'a50') and x:   # 매 거래일 나오는 지표 — 전날 값으로 할 일을 말하지 않음(하루 늦게 나오는 금리와 월간 자료는 날짜를 적고 씀. 대세 무효선 {}도 그대로)
                last, final = session('us', F['t'])
                if not final:   # 마감 직후 — 전날 값으로 정하지 않고 오늘 값을 기다림
                    return out(text, None, f'{last.month}/{last.day} 값 확정 전')
                c = _ind_then(v, {**F, '_ind_day': last}, relf)
                return {**c, 'now': f"{c['now']}({_md(c['asof'])})"} if c['ok'] is not None else c
            return out(text, OPS[v['op']](got[1], lim), f'{got[1]:g}({_md(got[0])})', got[0])
        if ty == 'released':
            text = f"{v['series']} {v['period'][:7]}월분 발표됨"
            got = (F.get('rel') or {}).get(v['series'])
            if not got:
                return out(text, None, '발표 자료를 못 읽음')
            at = got.get(v['period'])   # 바로 그 달 값 — 더 새 달이 있어도 대신하지 않음
            if at is None or at > F['t']:
                if at is not None and F.get('_past') is not None:   # 지난 날을 다시 볼 때 — 그날은 아직 발표 전이었음을 이제 앎
                    return out(text, False, '그날은 발표 전', v['period'])
                if v.get('due') and F['t'] >= due_ts(v):   # 예정 때가 지났는데 값이 없음 — 발표가 밀렸는지 수집이 늦는지 모름(풀림 조건이면 '아직 안 풀림'으로 읽히던 길)
                    return out(text, None, '발표 예정 때가 지났는데 값이 안 들어옴', max(got))
                return out(text, False, f'마지막으로 들어온 달 {max(got)[:7]}', max(got))
            return out(text, True, f'{at.astimezone(B.KST):%m/%d %H:%M} 들어옴', v['period'])
        if ty == 'stance':
            s = F.get('stance') or {}
            if not s.get('direction') or str(s.get('valid_until') or '')[:10] < F['t'].date().isoformat():
                return out('대세 방향', None, '대세 판단 기간이 지남')
            return out(f"대세가 {'·'.join(v['is'])}", s['direction'] in v['is'], str(s['direction']))
        if ty in ('held', 'not_held'):
            if acc not in F['hold']:
                return out(f'{k} 보유 확인', None, '계좌 보유 자료 없음')
            has = norm(k) in {norm(h) for h in F['hold'][acc]}
            return out(f"{k}를 {'갖고 있음' if ty == 'held' else '아직 사지 않음'}", has if ty == 'held' else not has, '보유' if has else '없음')
        if ty == 'weight':
            lim = float(v['value'])
            text = f'{k} 비중 {lim:g}% {OPKO[v["op"]]}'
            row = F['hold'].get(acc)
            if not row or F['cash'].get(acc):   # 현금이 있으면 환율까지 있어야 해서 모름으로
                return out(text, None, '비중을 잴 수 없음')
            cur = {r.get('cur') or '' for r in row.values()}
            if len(cur) > 1 or (cur == {''} and len({F['market'].get(s, 'us') for s in row}) > 1):
                return out(text, None, '통화가 섞여 비중을 못 잼')
            val = {}
            for s, r in row.items():
                c, why = closes(F, s)
                if why:
                    return out(text, None, why)
                if not fresh(s, c[-1:]):
                    return wait(text, c)
                val[s] = r['qty'] * c[-1][1]
            w = round(sum(z for s, z in val.items() if norm(s) == norm(k)) / sum(val.values()) * 100, 9)
            return out(text, OPS[v['op']](w, lim), f'{w:.1f}%')
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        pass
    return out('약속을 읽지 못함', None, '조건 모양 틀림')



===== released() =====
def released(x, F, no_est=False):
    """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차).
    no_est = 이익 추정이 든 항목을 빼고 봄 — 장을 닫는 것은 코드가 믿고 잴 수 있는 것으로만(12/23 페이블)."""
    items = _rel_items(x)
    if no_est:
        items = [v for v in items if not any(z.get('type') in ('rev', 'eps') for z in leaves([v]))]
    if not items:
        return None
    if not x.get('release_verify') and items[0].get('type') == 'human':
        return {'text': '풀림 조건', 'ok': None, 'now': '코드가 잴 수 없음', 'asof': None}
    if est_mixed(items):
        return {'text': '풀림 조건', 'ok': None, 'now': EST_MIX, 'asof': None, 'stuck': True}
    rel, y, G = {'type': 'any', 'of': items}, {**x, 'verify': None}, {**_rel_early(items, F), '_rel': True}
    px = [v for v in leaves(items) if v.get('type') in PX]
    after = start_ts(y, G)
    log = (x['rel_log'].get('days') or {}) if isinstance(x.get('rel_log'), dict) and x['rel_log'].get('sig') == rel_sig(x) else {}
    G['_split'] = {k for k in {str(v.get('ticker') or '') for v in px} if any(r[2] not in (None, 0, 1) and r[0] >= (made_of(x) or '') for r in (F.get('bars') or {}).get(k) or [])}   # 판단 뒤 분할 — 옛 가격 선과 견줄 수 없음. 다른 갈래는 그대로 되짚음
    ms = _px_markets(items, F)
    try:
        # 마지막 거래일 — 종가와 묶인 것은 그날의 값(적어 둔 것·지금 것, 지표는 그 날짜 값)으로, 따로 적은 것은 지금 값으로
        last, day = {}, None
        for m in ms:
            d, final = session(m, F['t'])
            last.update(log.get(f'{m}:{d.isoformat()}') or {} if final else {})
            u = session('us', close_ts(m, d) + dt.timedelta(minutes=30))[0]
            day = max(day or u, u)
        now = one(rel, y, {**G, '_past': last, '_cur': True, '_ind_day': day} if ms else G)
        if now['ok'] is True or not px or after is None:
            return now
        unk = None
        for m in ms:
            d = prev_session(m, session(m, F['t'])[0])
            while close_ts(m, d) > after:
                T = close_ts(m, d) + dt.timedelta(minutes=max(SETTLE_MIN, 30))
                if d.isoformat() <= _until(x):
                    r = one(rel, y, {**G, 't': T, '_past': log.get(f'{m}:{d.isoformat()}') or {}, '_ind_day': session('us', T)[0], '_now_t': F['t']})
                    if r['ok'] is True:
                        return {**r, 'now': f"{d.month}/{d.day}에 이미 닿음 — {r['now']}"}
                    if r['ok'] is None and unk is None:
                        why = [str(z['now']) for z in _unk(r)]
                        if not all('모자람' in z or '첫 종가를 기다림' in z or z == '조건 모양 틀림' for z in why):
                            unk = (d, why)
                d = prev_session(m, d)
    except ValueError:
        return {'text': '풀림 조건', 'ok': None, 'now': '휴장일 표가 없어 지난 종가를 못 봄', 'asof': None}
    if now['ok'] is False and unk:
        d, why = unk
        if all(z == IND_LATE for z in why):   # 하루 늦게 나오는 금리 — 들어오면 저절로 가려짐
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]}', 'asof': now['asof']}
        if all(z in (NO_LOG, IND_GAP) for z in why):   # 되짚을 수 없음 — 판단을 다시 확인(confirmed_at)하면 그 뒤부터만 봄
            return {'text': now['text'], 'ok': None, 'now': f'{d.month}/{d.day}에 가격은 풀림 조건에 닿았는데 {why[0]} — 판단을 다시 확인', 'asof': now['asof']}
        return {'text': now['text'], 'ok': None, 'now': f'지난 종가 때({d.month}/{d.day}) 닿았는지 못 잼 — 시세·자료 수집 확인', 'asof': now['asof']}
    return now



===== fire_stage() =====
def fire_stage(x, m, F):
    """울릴 때의 단계 — 조건을 확인한 바로 그 확정 종가와 지금 값 가운데 더 간 쪽. 지나쳤는지 모르는데 지나친 때의 말이 따로 있으면 None."""
    k = x.get('target')
    rows = (F.get('bars') or {}).get(k) or []
    m2 = measure(x.get('cond'), k, {'px': {k: rows[-1][1]}, 'bars': {k: [{'date': d, 'close': c, 'adjclose': c, 'volume': 1} for d, c, _ in rows]}, 'ind': {}, 'eps': {}}) if rows else {}
    got = [(*stage_of(x, z), z) for z in (m, m2)]
    got = [s for s in got if s[0] != 'watch']
    past = [s for s in got if s[0] == 'past']
    two = CC._seen(F, k, rows) if rows and 'alt' in F else {}
    if rows and 'alt' in F and rest_at(x, 'past'):   # 지나친 때의 말이 따로 있는 장 — 둘째 원천의 종가로도 같은 쪽일 때만(12/23)
        if rows[-1][0] not in two:
            return None
        z = measure(x.get('cond'), k, {'px': {k: two[rows[-1][0]]}, 'bars': {k: [{'date': d, 'close': two.get(d, c), 'adjclose': two.get(d, c), 'volume': 1} for d, c, _ in rows]}, 'ind': {}, 'eps': {}})
        if (stage_of(x, z)[0] == 'past') != (stage_of(x, m2)[0] == 'past'):
            return None
    if past:
        return past[0]
    if not got and rest_at(x, 'past') and (x.get('cond') or {}).get('type') in ('price_above', 'price_below', 'price_range', 'ma_gap', 'from_high'):
        return None
    return next((s for s in got if s[0] == 'hit'), ('hit', 0.0, m or m2))



===== step()의 대기 처리 =====
        if st in ('대기', GATED):   # 대세로 쉬는 동안에도 풀림은 봄(12/22 네온 7차). 확정 자료로만 — 장중에 잠깐 닿은 것으로 손절 선이 사라지지 않게
            x.pop('est_rel', None)
            if rl and rl['ok'] is True and CC.EST_OTHER and not CC.expired(x, F) and (CC.released(x, F, no_est=True) or {}).get('ok') is not True:
                x['est_rel'] = str((F.get('est') or {}).get('at') or '')[:10]   # 닫지 않고 기다림. verify의 풀림 줄이 '아님'이라 그 사이 매매 글은 나가지 않음
                est_rel.add(tid)
            elif rl and rl['ok'] is True and not CC.expired(x, F):
                x.update(state='해제', closed_at=B.stamp(t), closed_why=str(rl.get('now') or '')[:200])
                return
        if st in ('대기', GATED, '발동'):   # 12/18 JUDGE 17절 — 대세와 어긋난 트리거는 쉬게(알림 없음), 닿으면 재료 큐에만
            g = gate_ok(x, STANCE)
            if g is False:
                if st == '발동':   # 12/18 수신기 판정 0943-0950 ③ — 이미 발동한 것도 문 밖이면 쉼(다시 알림 멈춤, 발동 기록은 gated_from에)
                    x['gated_from'] = {'state': '발동', 'fired_at': x.get('fired_at'), 'at': B.stamp(t)}
                if st in ('대기', '발동'):
                    x.update(state=GATED, gate_why=f"지금 대세 {STANCE.get('direction')}({STANCE.get('day')}) — 이 트리거는 {', '.join(map(str, gate_list(x)))}에서만")
                hit_g, now_g = check(x.get('cond'), x.get('target'), q)
                if hit_g and x.get('gate_hit_day') != today:
                    x['gate_hit_day'] = today
                    if not dry:
                        B.append_jsonl(os.path.join(L, 'wealth', 'stance', 'queue.jsonl'),
                                       {'at': B.stamp(t), 'trigger': tid, 'target': x.get('target'), 'now': now_g,
                                        'stance': STANCE.get('direction'), 'gate': gate_list(x)})
                    gated.append(tid)
                return
            if st == GATED:
                x['state'] = st = '대기'
                x.pop('gate_why', None)
        if st == '대기':
            if set(CC.accounts_of(x)) & STALE_:
                x['port_stale'] = PORT_NOTE
            else:
                x.pop('port_stale', None)
            if CC.expired(x, F):
                x.update(state='만료', closed_at=B.stamp(t))
                return
            sd_ = px_stale(x.get('target'), q, t.date())
            if sd_:
                x['stale_px'] = sd_
                x['checked'] = B.stamp(t)
                stale.append(tid)
                return   # 묵은 시세로 발동·가까워짐을 판정하지 않는다(경보는 아래 한 번)
            x.pop('stale_px', None)
            v = look(x)
            now_s = ' · '.join(str(r['now']) for r in v['rows'][:len(x.get('verify') or [])] if r.get('now'))[:160]
            line, line_s = check(x.get('cond'), x.get('target'), q)   # 화면용 선 — 알림을 정하지 않음
            now_s = now_s or line_s
            hit = v['ok'] is True or (v['ok'] is None and (bool(line) or closes_met(x, v)))
            if v['ok'] is None and not v.get('late') and not hit and x.get('verify') and not any(r['ok'] is False for r in v['rows']):
                blind.append(tid)
            m = measure(x.get('cond'), x.get('target'), q)
            x['measure'] = m
            x['distance'] = m.get('dist_pct') if m.get('kind') == 'price' else None
            x['checked'] = B.stamp(t)
            st_, d_ = stage_of(x, m)
            x['stage'], x['say_now'] = st_, say_of(x, m, st_, d_)
            if not hit:
                # 12/15 석스님 "텔레그램 알림은 미리 주지 말고 기준선에 오면 연락" — 가까워짐은 화면 표시(near_at)만, 알림 줄·편지 없음
                if is_near(m):
                    if x.get('near_day') != today:
                        x['near_day'] = today
                        near.append(tid)
                    x['near_at'] = x.get('near_at') or B.stamp(t)
                elif x.get('near_at') and (m.get('dist_pct') is None or abs(m['dist_pct']) >= FAR_PCT):
                    x.pop('near_at', None)
                return
            alt_ = [z for r in v['rows'] if r['ok'] is None for z in CC._unk(r)]
            if v['ok'] is None and alt_ and all(CC.ALT_WAIT in str(z['now']) for z in alt_):   # 둘째 원천의 종가만 기다림(아침 8시쯤) — 곧 가려지니 '아직 사고팔지 마세요'를 먼저 보내지 않음. 늦으면 ALT_MISS가 되어 알림
                x['say_now'] = check_why(v)
                return
            fire_n = int(x.get('fire_n') or 0) + 1   # 울림 번호 — 풀렸다 다시 맞으면 새 번호라 새 알림(12/22, 전에는 같은 id라 조용히 버려짐)
            x.update(state='발동', fired_at=B.stamp(t), fired_value=now_s)
            rid = B.alert_id('trigger', tid, f"fire:{fire_n}:{sess_of(x, F)}:{CC.act_sig(x)}")   # 할 일이 바뀌면 다른 알림
            lv = {'high': 'strong'}.get(x.get('level'), x.get('level') or 'strong')
            rec = {'id': rid, 'at': B.stamp(t), 'send_at': B.stamp(t), 'src': 'trigger_watch', 'kind': 'trigger', 'target': f'trig:{tid}',
                   'trigger': tid, 'name': str(x.get('target') or ''), 'level': lv, 'loud': lv == 'strong', 'title': f'걸어 둔 트리거 발동 — {x.get("target")}',
                   'push': T.text(f'{x.get("target")} {now_s} — 미리 걸어 둔 조건에 닿음', x.get('basis') or '',
                                  '', '{do}', x.get('if_not') or '정해 둔 행동을 미루면 그 구간의 기회·방어를 놓친다'),
                   'url': f'/wealth/#trigger={tid}'}
            fs = fire_stage(x, m, F)
            if fs is None and v['ok'] is True:   # 지나친 때의 말이 따로 있는데 지나쳤는지 못 잼
                v = {**v, 'ok': None, 'late': False, 'left': ['선을 얼마나 지나쳤는지 — 시세가 모자라 못 잼'], 'safe': ['선을 얼마나 지나쳤는지 — 시세가 모자라 못 잼']}
                blind.append(tid)
            st2, d2, ms = fs or ('hit', 0.0, m)   # 발동 = 닿음(지표·EPS 조건 포함)
            if v['ok'] is not True or not OPEN:   # 확인 안 된 닿음 — 중립 문구로 한 번만, 매수·매도 문구는 held 칸에
                x.update(state=AG.NEED, stage='watch', check_why=check_why(v))
                x['say_now'] = x['check_why']
                rec['push'] = rec['push'].replace('{do}', x.get('action') or '')
                rec['tg'] = fire_tg(x, m, now_s, ma_rec(MAL, x))
                rec['left'] = v.get('safe') or []
                if tid in stuck:   # '확인이 끝나면 다시 알려 드립니다'를 지킬 수 없음 — 휴대폰 대신 판단 쪽에
                    stuck[tid] = True
                elif x.get('level') != 'low' and not dry:
                    B.queue_alert(L, {**AG.neutral(rec), 'id': B.alert_id('trigger', tid, f'need:{today}')})   # 진짜 울림과 다른 번호
                need.append(tid)
                return

