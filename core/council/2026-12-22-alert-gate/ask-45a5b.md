[시간] 저장소를 뒤지거나 명령을 돌리지 말고 아래 글만 읽고 답한다. 앞 일감은 시한을 넘겨 답이 오지 않았다.

너는 독립 검증자(아스트라)다. 한국어로만 답한다. 매수·매도 휴대폰 알림의 문을 다시 열어도 되는지 정하는 마지막 검토다. 실수가 나면 사람이 이미 사고판 뒤라 되돌릴 수 없다. 아래 코드만 읽고 손으로 계산해라. 편들지 말고 흠을 찾아라.

[배경] 트리거 한 장에는 약속(verify, 모두 맞아야 울림)과 풀림(release_verify, 판단 뒤 한 번이라도 닿으면 그 장은 닫히고 매수·매도 글을 멈춤)이 있다. 잰 값은 맞음(True)·아님(False)·모름(None)이고, 하나라도 모름이면 '아직 사고팔지 마세요'만 나간다. 종가는 확정된 것만 쓴다. 이익 추정(rev·eps)은 하루에 한 번쯤 수집하고, 하루 틀린 값이 들어올 수 있어 이틀 확인을 한다(est_log = 수집 날짜별 맞음·아님·못 잼(None)).



[바로 앞 판에서 네가 낸 '꼭' 2건]
실제 값이 바뀐 날과 틀린 수집이 겹치면 두 번 이어 봐도 가를 수 없다. 풀림 쪽과 약속 쪽 모두 독립된 두 번째 원천으로 같은 기준일을 대조하고, 어긋나거나 못 재면 모름으로 돌리라고 했다.

[이번 고침 — 네 제안대로]
- verify()에 줄 하나를 더했다. 약속이나 풀림에 이익 추정(rev·eps)이 하나라도 든 장은 est_ok가 지금 쓰는 수집 날짜(F['est']['at'])와 똑같을 때만 True, 아니면 None(기다리는 중)이다. 다른 줄이 아님이면 아님이 이긴다.
- 나머지가 다 맞으면 서버가 판단 쪽에 '추정 대조' 일감을 만들고, 휴대폰에는 '아직 사고팔지 마세요 — 남은 확인: 이익 추정을 다른 원천과 대조'만 나간다. 판단 쪽(사람이 아니라 다른 AI 협의체)이 야후가 아닌 원천으로 확인해 그 장에 est_ok 날짜를 적으면 다음 회차에 매매 글이 나간다. 못 찾거나 어긋나면 적지 않는다.
- 새 수집이 들어오면 날짜가 달라져 다시 대조해야 한다. 이미 울린 장은 이때 다시 알림만 쉬고 울린 기록은 남는다.
- 발송 직전 다시 재기도 같은 verify()를 부르므로, 대조 뒤 발송 전에 새 수집이 들어오면 보류된다.
- 매매 글이 이미 나가 유효한 장에는 다시 묻지 않는다. 못 나갔거나 '확인되면 다시 알려 드립니다'라고 거둔 장은 다시 대조 일감을 만든다(장면 시험으로 확인).
- 화면용 선(cond)이 추정인 장도 대조 대상이다.
- 이익 추정이 없는 장은 그대로다(다른 위원이 실제 장부 사본으로 앞 판과 똑같음을 확인).
- 시험 457개 통과(대조 전·앞 날짜 대조·맞는 대조·다음 수집을 약속 쪽과 풀림 쪽 모두 감시+발송으로).

[물음]
가. 2건이 막혔나. 나. 이 차이가 새로 만든 구멍이 있나. 다. 켜도 되나(예/아니오). '아니오'는 이것만: 고장 없이, 또는 틀린 자료 하나로 (1) 틀린 매수·매도 글이 나가거나 (2) 꼭 가야 할 글을 아무 말 없이 영영 잃는 것. 하루 이틀 늦는 것, '확인하지 못했습니다'가 대신 나가는 것, 다시 판단으로 넘어가는 것, 고장이 둘 넘게 겹쳐야 하는 것은 '켠 뒤'에 적는다.
이미 '켠 뒤'로 적어 둔 것(다시 적지 말 것): 감시가 수집을 통째로 놓침, 추정이 계속 오가 기한까지 모름, 기다리는 중 다른 약속이 아님이 되어 발동을 거두는 것, 같은 날짜 재수집 실패 때 앞 값을 쓰는 것, 기다리다 선에서 벗어나면 끝 안내가 없는 것.

[출력] JSON 하나만: {"answer":"예|아니오","fixed":[{"n":1,"ok":true,"why":"…"},{"n":2,"ok":true,"why":"…"}],"must":[{"where":"함수·줄","scene":"수집·종가 차례를 구체로","result":"…","fix":"…"}],"later":[{"where":"…","what":"…"}],"unsure":["이 재료만으로 확인하지 못한 것"]}



===== 차이 =====
diff --git a/core/wealth/JUDGE.md b/core/wealth/JUDGE.md
index 652128d22..977ca6f6b 100644
--- a/core/wealth/JUDGE.md
+++ b/core/wealth/JUDGE.md
@@ -88,11 +88,11 @@
 - **시세 빠르게(12/15 같은 지시)**: 감시는 미국·국내 장중 **1분마다**(새 시세가 없으면 건너뜀 — 공동 시세 풀 quote.json·토스 웹소켓·국내는 야후 직접). 국내 6자리 대상도 잰다(전엔 시세를 못 찾아 영영 안 울렸음). 화면(행동 요령·추천 수익률·계좌)은 1분마다 지금 값으로 다시 잰다.
 - **크기 규칙(12/20 09:36 석스님, 기준판 `sizing_rule` — 이 문서보다 위)**: 모든 바꾸기·덜기·사기 권고는 **전부(100%) 또는 절반(50%) 한 번에**. 나눠 사기·나눠 팔기·"남은 몫은 다음 주"·1/3씩 같은 분할 권고를 내지 않는다. 확신이 없으면 생길 때까지 기다리고, 생기면 그 자리에서 바로.
 - **단계마다 말이 바뀜(12/15 "미리 걸어둔 기준에 따라 행동요령 말이 달라지게")**: 단계 = `far`(기다림) → `near`(준비, 선 3% 안) → `hit`(지금, 선에 닿음) → `past`(지나침, 닿은 뒤 `past_pct`% 넘게 더 감 — 기본 5) · `back`(발동 뒤 선 밖으로 되돌아옴) · `watch`(코드가 못 재는 조건). **판단 쪽은 트리거마다 `say`{far, near, hit, past, back} 글을 걸어 둔다** — 단계마다 석스님이 무엇을 할지(예: far "아직 아무것도 안 함", near "주문 창에 수량만 미리", hit "5% 담기", past "닿은 뒤 더 갔으면 이번엔 쉬고 다음 선을 기다림" — 12/20 크기 규칙: 나눠 담기 문구 쓰지 않음). 자리표 `{d}`(거리 %)·`{lv}`(선 가격)·`{now}`(지금 값)·`{action}`(행동 칸). 없으면 코드 기본 말. `past_pct`로 '지나침' 기준을 트리거마다 바꿀 수 있다. 서버 `trigger_watch.py stage_of·say_of`와 화면 `wealth/live.js stageOf·sayOf`가 같은 규칙(시험 `core/wealth/test_live.mjs`).
 - **'지금 할 일'은 발동한 것만(12/22)**: 선에 닿았어도 약속한 조건이 남았으면 화면은 "선에는 닿음 — 아직 할 일 아님. 남은 확인: …"이라고 말한다. 심리 지표·50일선 위 비율을 조건으로 쓰면 그 거래일 값이 들어온 뒤에만 울린다(50일선 위 비율은 한국 시각 오후에 들어옴). 풀렸다 다시 맞은 같은 할 일은 "○/○에 알린 것과 같은 할 일"을 앞에 붙인다.
 - **하루 30% 넘게 움직였다 되돌린 종가는 자료 오류로 의심해 '모름'(12/22)**: 진짜 움직임이면 원출처 둘로 확인한 뒤 비공개 장부 `wealth/jump_ok.json`에 `{"종목": {"YYYY-MM-DD": 확인한 종가}}`로 적으면 풀린다. 이익 추정 %는 '상향 5% 이상'·'하향 5% 이상'처럼 방향까지 적는다(못 읽으면 린트가 막음).
-- **이익 추정 조건은 날짜가 다른 수집 두 번이 이어서 같을 때만 맞음(12/22)**: 하루 틀린 추정으로 매도가 나가지 않게 코드가 기다린다(`est_log`). 풀림 조건의 추정도 같다 — 기다리는 동안은 울리지도 풀리지도 않는다. **풀림에서 종가와 추정을 `all`로 묶지 않는다** — 종가만이나 추정만으로 따로 적거나 트리거를 나눈다(묶으면 린트가 막고 그 장은 울리지 않음).
+- **이익 추정 조건은 날짜가 다른 수집 두 번이 이어서 같을 때만 맞음(12/22)**: 하루 틀린 추정으로 매도가 나가지 않게 코드가 기다린다(`est_log`). 풀림 조건의 추정도 같다 — 기다리는 동안은 울리지도 풀리지도 않는다. **풀림에서 종가와 추정을 `all`로 묶지 않는다** — 종가만이나 추정만으로 따로 적거나 트리거를 나눈다(묶으면 린트가 막고 그 장은 울리지 않음). **이익 추정이 든 장(약속·풀림)은 다른 원천 대조가 있어야 매매 글이 나간다**: 나머지 조건이 다 맞으면 서버가 B 일감 `wealth-추정대조-<날짜>`를 만들고 휴대폰엔 '아직 사고팔지 마세요'만 간다. 야후가 아닌 원천으로 같은 종목·기간을 보고 맞으면 그 장에 `est_ok: "<수집 날짜>"`(장의 `est_ask` 값 그대로), 아니면 `est_note`에 까닭. 새 수집이 오면 다시 대조한다.
 - **`stuck` 칸이 생긴 장은 다시 판단해야 울린다(12/22)**: 계좌·판단 날짜가 없거나, 화면용 선을 못 재거나(verify가 뜻을 다 담으면 `cond_role: "screen"`), 같은 종목에 더 새 판단이 있거나, 글과 verify가 어긋난 장. 휴대폰 글 대신 B 일감 '다시판단'이 간다 — 아직 맞으면 고치고 `confirmed_at`, 아니면 '대체됨'.
 - **휴대폰의 할 일은 `action` 하나(12/22)**: 앱·텔레그램·B 알림이 모두 같은 글을 쓴다. `say.hit`은 쓰이지 않고(닿았을 때는 늘 기본 말 + `action`), `say.past`를 적으면 지나친 단계에서는 그 말이 세 채널의 할 일이 된다. `say.hit`·`say.past`의 크기(절반·전부·N주·N%)는 `action`에도 있어야 한다(다르면 린트가 막고 알림도 안 나감). 할 일을 고칠 때는 `action`을 고친다 — 근거·조건만 고치면 같은 할 일을 다시 알리지 않는다. `release_verify`에 `released`를 쓰면 `due`(발표 예정 때, 한국 시각 `YYYY-MM-DDTHH:MM`)를 꼭 적는다. 글에 '하향>상향'이라고 적었으면 `rev`의 `want`도 down. 대상이 둘이면 이익 추정 약속마다 종목을 적는다(안 적으면 린트가 막음). '지나침' 말로 울린 트리거는 값이 되돌아와도 그 말 그대로이고, 선 밖으로 되돌아온 동안에는 다시 알리지 않는다. 사는 조건의 `any` 갈래에 `released`를 쓸 때는 발표끼리만 묶는다(다른 조건은 밖에). 풀림은 판단한 뒤 확정 종가에 한 번이라도 닿았으면 풀린 것으로 본다(되돌아와도 다시 살아나지 않음 — 다시 쓰려면 새 판단). 발표 둘 중 하나로 풀리면 `any` 대신 `release_verify`에 발표마다 한 줄씩 적는다.
 - **한 축 한 방향(12/18 석스님 "사자, 팔자가 한꺼번에 오면 이상한거 아냐" — 협의체 결정)**: 같은 축(예: 반도체 지수와 그 ETF 묶음)에 걸린 살아 있는 트리거끼리 반대 방향으로 울릴 수 없다. '같은 날'이 아니라 **조건 구간이 겹치는가**로 본다(구간으로 못 바꾸는 조건은 겹치는 것으로 침). 느린 계좌끼리·같은 계좌 안은 막고, 빠른 계좌와 느린 계좌 사이는 경고.
 - **구간은 셋(바닥·중간·꼭지)**, 축의 기준 지수 하나로 잰다. 느린 계좌(자녀·연금·절세)는 기존 보유를 **가격 조건으로 중간·바닥 구간에서 팔지 않는다** — 줄이기는 꼭지 구간 조건이거나 논리 깨짐(실적·추정)일 때만. 늘리기는 새 납입으로만, 중간 구간이면 화면에만 보이는 '납입 안내'(푸시 없음).
 - **가족 띠는 문**: 느린 계좌 합산 축 비중 띠(숫자는 비공개 장부)는 사자를 막는 문으로만 쓰고, 넘쳤다고 팔지 않는다. 넘친 계좌는 새 납입을 다른 칸으로 돌린다. **울릴 때도 본다(12/22)** — 평가액이나 상한 값이 비면 느린 계좌의 사자는 '확인 필요'로 두고 할 일로 말하지 않는다.
diff --git a/core/wealth/cond_check.py b/core/wealth/cond_check.py
index dfbc088a8..8281d900a 100644
--- a/core/wealth/cond_check.py
+++ b/core/wealth/cond_check.py
@@ -39,20 +39,22 @@ import prices as P  # noqa: E402
 ET = ZoneInfo('America/New_York')
 SETTLE_MIN = 20       # 마감 뒤 이만큼 지나야 종가를 확정으로 봄
 JUMP = 0.30           # 하루에 이보다 크게 움직인 종가는 자료 오류일 수 있어 사람이 확인
 EST_MAX_DAYS = 4      # 이익 추정 자료 나이
 EST_TWICE = True      # 이익 추정은 수집 두 번(다른 날) 이어서 같은 쪽일 때만 — 하루 틀린 값으로 울리지 않게(12/22 페이블)
+EST_OTHER = True   # 이익 추정이 든 장은 다른 원천 대조(est_ok) 없이 매매 글을 내지 않음 — 시험만 끔
 IND_MAX_DAYS = {'fg': 2, 'a50': 2, 'dgs10': 3, 'hy': 3}   # 그 값 뒤로 지난 미국 거래일 수(연휴에 달력 날짜로 세면 멀쩡한 값이 막힘)
 MARGIN_MAX_DAYS = 70
 OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
 OPKO = {'>': '위', '>=': '이상', '<': '아래', '<=': '이하'}
 IND_KO = {'fg': '공포탐욕', 'a50': '50일선 위 종목 비율', 'dgs10': '미 10년물 금리', 'hy': '하이일드 가산금리', 'margin_dd': '신용잔고 고점 대비'}
 RATES = ('^TNX', '^FVX', '^TYX', '^IRX')
 DEFENSE = ('공격', '중립', '수비')
 LATE_H = 4               # 마감 뒤 이만큼 지나도 종가가 없으면 기다림이 아니라 자료 고장
 EST_WAIT = '이익 추정이 다음 수집에도 같은지 기다리는 중'
-LATE = (EST_WAIT, '확정 전', '아직 안 들어옴', '첫 종가를 기다림')      # 기다리면 풀리는 모름(마감 직후) — 할 일이 틀어진 것이 아님
+EST_ASK = '다른 원천으로 대조하기를 기다리는 중'
+LATE = (EST_WAIT, EST_ASK, '확정 전', '아직 안 들어옴', '첫 종가를 기다림')      # 기다리면 풀리는 모름(마감 직후) — 할 일이 틀어진 것이 아님
 
 
 def norm(k):
     """종목 이름 하나로 — 'KRX:390390'·'390390.KS'·'390390' → '390390'."""
     k = str(k or '').split(':')[-1].strip().upper()
@@ -1046,10 +1048,15 @@ def verify(x, F, trs=(), stale_acc=()):
         rows.append({'text': '글로 적은 풀림 조건', 'ok': None, 'now': '코드가 잴 수 없어 사람이 확인', 'asof': None, 'free': True})
     if not isinstance(items, list) or not items:
         rows.append({'text': '함께 약속한 조건', 'ok': None, 'now': '코드가 확인할 모양으로 적혀 있지 않음', 'asof': None})
     else:
         rows = [one(v, x, F) for v in items] + rows
+    line = from_cond(x.get('cond'), x.get('target'))   # 화면용 선이 추정인 것도(12/22 페이블)
+    if EST_OTHER and any(v.get('type') in ('rev', 'eps') for k in (items, _rel_items(x), [line] if line else []) for v in leaves(k)):
+        # 이익 추정은 원천이 하나라, 실제로 바뀐 날과 틀린 날이 겹치면 몇 번을 이어 봐도 가를 수 없음(12/22 아스트라 17차) — 판단 쪽이 같은 수집 날짜를 다른 원천으로 대조해 est_ok에 그 날짜를 적은 뒤에만 매매 글이 나감
+        at = str((F.get('est') or {}).get('at') or '')[:10]
+        rows.append({'text': '이익 추정을 다른 원천과 대조', 'ok': True if at and x.get('est_ok') == at else None, 'now': f'{at} 대조함' if at and x.get('est_ok') == at else EST_ASK, 'asof': at or None, 'est_ask': True})
     oks = [r['ok'] for r in rows]
     ok = False if False in oks else True if oks and all(o is True for o in oks) else None
     unk = [r for r in rows if r['ok'] is None]
     late = ok is None and all(any(w in str(z['now']) for w in LATE) for r in unk for z in _unk(r))
     return {'ok': ok, 'late': late, 'stuck': [r['text'] for r in rows if r.get('stuck')], 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True],
diff --git a/core/wealth/trigger_watch.py b/core/wealth/trigger_watch.py
index e171891b9..1ef7ed569 100644
--- a/core/wealth/trigger_watch.py
+++ b/core/wealth/trigger_watch.py
@@ -929,10 +929,11 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
     SENT = {**{k: z for k, z in LOC_.items() if z.get('done')}, **((LOG_ or {}).get('sent') or {})}   # 서버에만 적힌 것(장부에 못 올라간 회차)도 나간 것으로
     TOLD = {**LOC_, **SENT}   # 보내다 멈춰 나갔을 수도 있는 것까지
     blind, unsure = [], []   # 자료가 비어 못 잰 것 · 알린 뒤 모르게 된 것
     STANCE = stance_now(hub)
     pend, rearm, clash, again = [], [], [], []
+    est_ask = set()   # 나머지가 다 맞아 이익 추정의 다른 원천 대조만 남은 장
     stuck = {}   # 기다려도 '모름'이 안 풀리는 장 {id: 이번 회차에 선에 닿았나}
     MAL = MA.load(L)   # 서버 wealth-ma-levels가 매 거래일 종가 뒤 씀 — 없으면 선 줄만 빠짐
     STALE = stale_accounts(L)
     STALE_ = STALE or set()
     RULE_ = rule_accounts(L)
@@ -940,10 +941,17 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
     def look(x):   # 12/22 — 약속 전부 확인. 문이 닫혀 있으면 다 맞아도 '모름'으로 둔다
         v = look_at(x, F, trs, STALE)
         if v.get('stuck') and x.get('verify'):
             stuck[str(x.get('id'))] = False
         x['checks'] = [{k: r.get(k) for k in ('text', 'ok', 'now', 'asof')} for r in v['rows']]
+        left = [r for r in v['rows'] if r.get('ok') is not True]
+        told = x.get('fire_id') and not x.get('told_hold') and (LOG_ is None or x['fire_id'] in TOLD)   # 이미 매매 글이 나갔고 거두지도 않은 장은 다시 물을 것 없음. 못 나갔거나 '확인되면 다시 알려 드립니다'라고 한 장은 물음(12/22 페이블)
+        if left and all(r.get('est_ask') for r in left) and not told:
+            est_ask.add(str(x.get('id')))
+            x['est_ask'] = str((F.get('est') or {}).get('at') or '')[:10]
+        else:
+            x.pop('est_ask', None)
         x.pop('stuck', None)
         if v.get('stuck') and x.get('verify'):
             x['stuck'] = v['stuck']
         return v
     try:   # 글 release → release_note(장부도 이 회차에 고쳐 씀 — judge_lint와 같은 규칙)
@@ -1258,10 +1266,22 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
         if str(x.get('state') or '') != '발동':
             continue
         if not dry and B.queue_alert(L, rec):
             repeat.append(rec['id'])
         x.setdefault('repeated', {})[today] = rec['id']
+    if est_ask and not dry:   # 공개 편지엔 수만. 하루 한 장
+        at = str((F.get('est') or {}).get('at') or '')[:10]
+        B.task_file(hub, 'b', f"wealth-추정대조-{at}-{B.alert_id('est', ','.join(sorted(est_ask)), at)[:6]}", f"""# 자산관리사 — 매매 글을 내기 전 이익 추정 대조 {len(est_ask)}개 ({t:%Y-%m-%d})
+- 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 즉시 · 실행: B만
+- 할 때: 바로
+- 모델: judge
+- 까닭: 약속한 조건이 모두 맞았고, 이익 추정이 틀린 값이 아닌지 다른 원천으로 대조하는 일만 남았다. 대조가 끝나야 휴대폰에 매매 글이 나간다.
+- 할 일: 비공개 장부 wealth/triggers.json의 `est_ask`가 {at}인 장마다 이익 추정 조건(약속과 풀림의 rev·eps)을 야후가 아닌 원천 하나 이상으로 다시 본다(같은 종목·같은 기간·최근 30일 방향과 폭). 약속이 맞고 풀림에 안 닿은 것이 확인되면 그 장에 `"est_ok": "{at}"`를 적는다. 어긋나거나 못 찾으면 적지 말고 `est_note`에 까닭 한 줄. 새 수집이 들어오면 날짜가 바뀌어 다시 대조한다.
+
+## 막힌 것
+없음
+""", t)
     if stuck and not dry:   # 선에 닿은 것이 있으면 그날, 아니면 한 주에 한 번. 공개 편지엔 수만
         hot = sum(stuck.values())
         B.task_file(hub, 'b', f"wealth-다시판단-{t:%m%d}-닿음" if hot else f"wealth-다시판단-{'-'.join(map(str, t.isocalendar()[:2]))}주", f"""# 자산관리사 — 다시 판단해야 울릴 수 있는 트리거 {len(stuck)}개 ({t:%Y-%m-%d})
 - 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: {'즉시' if hot else '다음 정기'} · 실행: B만
 - 할 때: 바로

===== verify() 전체 =====
def verify(x, F, trs=(), stale_acc=()):
    """→ {'ok': True|False|None, 'rows': […], 'at', 'left': 아직·모름 글}. verify 칸이 없거나 비면 None."""
    items = x.get('verify')
    rows = always(x, F, trs, stale_acc)
    bad = lint(x)
    if bad and items:
        rows.append({'text': '글과 확인 조건이 맞음', 'ok': None, 'now': '; '.join(bad)[:160], 'asof': None, 'free': True, 'stuck': True})
    if isinstance(items, list) and items and x.get('cond_role') != 'screen':   # cond_role 'screen' = 선은 화면용일 뿐이라고 판단이 밝힘
        w = from_cond(x.get('cond'), x.get('target'))
        if w is None:
            if isinstance(x.get('cond'), dict) and x['cond'].get('type'):
                rows.append({'text': '걸어 둔 선', 'ok': None, 'now': '코드가 잴 수 없는 조건', 'asof': None, 'stuck': True})
        elif not covered(w, items):
            c = one(w, x, F)
            rows.append({**c, 'text': '걸어 둔 선 — ' + c['text']})
    c = released(x, F)   # 풀림 조건은 판단 뒤 한 번도 '안 닿음'이 확인돼야 함(하나라도 맞으면 풀림) — 사는 조건이 기다리는 발표와 무관
    if c:
        rows.append({**c, 'text': '풀림 조건에 안 닿음 — ' + c['text'], 'ok': None if c['ok'] is None else not c['ok'], 'release': True})
    if x.get('release_note') and not x.get('release_verify'):
        rows.append({'text': '글로 적은 풀림 조건', 'ok': None, 'now': '코드가 잴 수 없어 사람이 확인', 'asof': None, 'free': True})
    if not isinstance(items, list) or not items:
        rows.append({'text': '함께 약속한 조건', 'ok': None, 'now': '코드가 확인할 모양으로 적혀 있지 않음', 'asof': None})
    else:
        rows = [one(v, x, F) for v in items] + rows
    line = from_cond(x.get('cond'), x.get('target'))   # 화면용 선이 추정인 것도(12/22 페이블)
    if EST_OTHER and any(v.get('type') in ('rev', 'eps') for k in (items, _rel_items(x), [line] if line else []) for v in leaves(k)):
        # 이익 추정은 원천이 하나라, 실제로 바뀐 날과 틀린 날이 겹치면 몇 번을 이어 봐도 가를 수 없음(12/22 아스트라 17차) — 판단 쪽이 같은 수집 날짜를 다른 원천으로 대조해 est_ok에 그 날짜를 적은 뒤에만 매매 글이 나감
        at = str((F.get('est') or {}).get('at') or '')[:10]
        rows.append({'text': '이익 추정을 다른 원천과 대조', 'ok': True if at and x.get('est_ok') == at else None, 'now': f'{at} 대조함' if at and x.get('est_ok') == at else EST_ASK, 'asof': at or None, 'est_ask': True})
    oks = [r['ok'] for r in rows]
    ok = False if False in oks else True if oks and all(o is True for o in oks) else None
    unk = [r for r in rows if r['ok'] is None]
    late = ok is None and all(any(w in str(z['now']) for w in LATE) for r in unk for z in _unk(r))
    return {'ok': ok, 'late': late, 'stuck': [r['text'] for r in rows if r.get('stuck')], 'rows': rows, 'at': B.stamp(F['t']), 'left': [f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True],
            'safe': [SAY_LINT if r['text'].startswith('글과 확인') else '사람이 확인할 조건이 남음' if _free(r) else f"{r['text']} — {r['now']}" for r in rows if r['ok'] is not True]}

===== released() =====
def released(x, F):
    """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차)."""
    items = _rel_items(x)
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




===== one()의 앞부분 =====
def one(v, x, F, floor=None):
    """항목 하나 → {'text', 'ok', 'now', 'asof'}."""
    ty = v.get('type') if isinstance(v, dict) else None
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
            if any(_spike(ever

===== 발송 직전(push.py에서 look_at을 부르는 둘레) =====
:
                if cur:
                    out.append(cur)
                cur = pc
    if cur:
        out.append(cur)
    if len(out) > 1:
        out = [f'({i}/{len(out)}) ' + c if len(c) + 8 <= n + 8 else c for i, c in enumerate(out, 1)]
    return out


def tg_send_all(text, sender=None):
    rs = [(sender or tg_send)(c) for c in tg_chunks(text)]
    return ' · '.join(str(r) for r in rs) if rs else '보낼 글 없음'


def tg_parts(text, sender=None):
    """→ (결과 글, 하나라도 나갔나, 못 나간 조각들). 긴 글이 나뉘어 일부만 나가면 못 나간 조각만 다시 보내게."""
    rs = [(c, (sender or tg_send)(c)) for c in tg_chunks(text)]
    bad = [c for c, r in rs if not _good(r)]
    return ' · '.join(str(r) for _, r in rs) or '보낼 글 없음', len(bad) < len(rs), bad


def tg_send(text):
    try:
        sys.path.insert(0, os.path.join(B.HUB, 'core', 'notify'))
        import send as N  # noqa
        r = N.send_direct(text)
        return r or '없음(비밀값 TELEGRAM_BOT_TOKEN·TELEGRAM_CHAT_ID)'
    except Exception as e:  # noqa: BLE001
        return f'실패 {type(e).__name__}'


# ───────────── 보내기 ─────────────
def payload_of(a):
    return {'title': a.get('title') or '자산관리사', 'body': a.get('push') or a.get('title') or '', 'tag': a.get('id'),
            'url': a.get('url') or '/wealth/#alerts', 'level': a.get('level', 'mid')}


def gate_state():
    """가짜 판단 한 줄을 실제 문에 넣어 본 결과."""
    z = AG.guard({'id': 'z', 'kind': 'judgment', 'title': '새 판단 AAA', 'push': 'AAA 절반 매도'})
    return ('열림' if AG.is_open() else '닫힘') + ' · 협의체 글 ' + ('내용까지' if 'AAA' in json.dumps(payload_of(z), ensure_ascii=False) + tg_text([z], True) + said_of(z) else "'앱에서 확인'만")


def live_of(L, hub, t, facts=None):
    """보내는 순간 장부의 트리거를 다시 재는 함수 → live(ids) = {id: {state, fires, ok, acked}}. 자료는 처음 부를 때 한 번만 읽는다."""
    import trigger_watch as TW
    box, got = {}, TW.read_triggers(L)

    def live(ids):
        if 'trs' not in box:
            box['trs'] = [x for x in (got[1] if got else []) if isinstance(x, dict)]
            box['F'] = facts if facts is not None else TW.facts_for(hub, L, box['trs'], t)
            box['stale'] = TW.stale_accounts(L)
            box['F'].setdefault('band', TW.AX.family_now(L))
        out = {}
        for x in box['trs']:
            if str(x.get('id')) in ids:
                same = bool(x.get('hold_sig')) and x['hold_sig'] == TW.hold_sig(box['F'], x)   # 지문이 없으면 계좌를 확인한 적이 없는 것
                out[str(x['id'])] = {'state': x.get('state'), 'fires': {str(v) for v in (x.get('fire_id'), *(x['repeated'] if isinstance(x.get('repeated'), dict) else {}).values()) if v},
                                     'ok': TW.look_at(x, box['F'], box['trs'], box['stale'])['ok'] if same else False, 'acked': x.get('acked'),
                                     'moved': TW.moved(x) or bool(x.get('broken')), 'sig': TW.CC.act_sig(x), 'fire_id': x.get('fire_id'), 'x': x}
        return out
    live.bad = got is None and (os.path.exists(os.path.join(L, 'wealth', 'triggers.json'))   # 못 읽음은 '트리거 없음'이 아님 — 부르는 쪽이 이번 회차를 쉼
                                or any(a.get('src') == 'trigger_watch' for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl'))))
    return live


def superseded(a, live, st=None):
    """'아직 사고팔지 마세요' 같은 안내인데 그 트리거가 그사이 전부 확인돼 울렸나 — 그러면 옛 안내는 거둔다."""
    if not a.get('note'):
        return False
    sent = (st or {}).get('sent') or {}
    return any(v['state'] == '발동' and v['ok'] is True or any(str((sent.get(i) or {}).get('at') or '') > str(a.get('at') or '') for i in v['fires'])   # 이 안내 뒤에 할 일이 이미 나갔으면(그새 하셨어도) 옛 안내는 거둠
               for v in live(AG.ids_of(a)).values())


def due(L, t=None, live=None, hub=None, ack=None, st=None):
    ack = ack or {}
    t = t or B.now()
    live = live or live_of(L, hub or B.HUB, t)
    st = st if st is not None else B.sent_log(L, t) or {}   # 보내는 회차는 이미 읽은 것을 그대로 — 두 번째 읽기 실패가 '안 보냄'이 되지 않게
    sent = st.get('sent') or {}
    out = []
    for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')):
        if a.get('id') in sent or a.get('shadow') or a.get('quiet'):
            continue
        if str(a.get('send_at') or '') > t.isoformat(timespec='minutes'):
            continue
        if str(a.get('at') or '') < (t - __import__('datetime').timedelta(days=2)).isoformat(timespec='minutes'):
            continue   # 이틀 넘게 묵은 것은 보내지 않음(밀린 알림 폭탄 막기)
        again = '다시 알림' in str(a.get('title') or '')
        if a.get('kind') == 'trigger' and AG.is_open() and superseded(a, live, st):
            continue
        if a.get('kind') == 'trigger' and not a.get('note'):
            now_ = live(AG.ids_of(a))
            if a.get('id') in ack or any(B.acked(v['x'], ack) for v in now_.values()):
                continue   # 줄 선 뒤에 '봤음'을 눌렀어도 안 나감
            first = [sent.get(v.get('fire_id')) for v in now_.values()]
            if again and (not all(first) or any(str(f.get('at') or '') > (t - __import__('datetime').timedelta(hours=12)).isoformat(timespec='minutes') for f in first)):
                continue   # 처음 알림이 아직 안 갔거나 방금 갔으면 다시 알림을 겹쳐 보내지 않음
        g = AG.guard(a, t, live)
        if g is not a and a.get('kind') == 'trigger' and not a.get('gate') and not a.get('note'):
            if again:
                conti

===== 회차마다 도는 곳(trigger_watch.step 한 토막) =====
        rl = None
        if st not in ('해제', '만료', '대체됨', '닫음'):
            g = CC.est_log(x, F)   # 대세로 쉬거나 시세가 묵은 날에도 수집마다 적음 — 빠진 날을 건너 '이어진 두 번'이 되지 않게(12/22 아스트라 13차)
            x.pop('est_log', None) if g is None else x.update(est_log=g)
        if st in ('대기', GATED, '발동', AG.NEED):
            see_release(x, F)
            rl = CC.released(x, F)
        if st in ('발동', AG.NEED):   # 12/22 울린 뒤에도 회차마다 약속을 다시 확인 — 풀리면 되돌리고, 모르면 할 일로 말하지 않음
            v = look(x)
            if OPEN and x.get('fire_id') and v['ok'] is None and v.get('late'):   # 새 종가를 기다리는 중 — 울린 기록은 그대로, 다시 알림만 쉼
                x['checked'], x['recheck'] = B.stamp(t), '새 종가나 다음 이익 추정 수집을 기다리는 중'
                return
            x.pop('recheck', None)
            if v['ok'] is False:
                if x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD):
                    cooled.append((x, v))   # 진짜로 알렸던 것만 '풀렸음'을 한 번 알림 — '봤음'을 눌렀어도(보고 아직 안 했을 수 있음)
                x.update(state='대기', cooled_at=B.stamp(t), cooled_why='; '.join(v['left'])[:300], unfired=x.get('fired_at'))
                for k in ('fired_at', 'fired_value', 'check_why', 'verified', 'fire_id', 'hold_sig', 'repeated', 'acked', 'told_hold'):
                    x.pop(k, None)
                st = '대기'
            elif v['ok'] is None or not OPEN or not x.get('verified'):
                if st == '발동' and x.get('fire_id') and (LOG_ is None or x['fire_id'] in TOLD) and OPEN and not B.acked(x, ack):
                    unsure.append((x, v))
                    x['told_hold'] = B.alert_id('trigger', tid, f"hold:{x.get('fire_n')}:{today}")   # '확인되면 다시 알려 드립니다'라고 했으니 다시 맞으면 새로 알림
                x['state'] = AG.NEED
                x['check_why'] = check_why(v)
                st = AG.NEED
            if st == AG.NEED:
                if not px_stale(x.get('target'), q, t.date()):
                    x['measure'] = measure(x.get('cond'), x.get('target'), q) or x.get('measure')
                x['checked'], x['stage'], x['say_now'] = B.stamp(t), 'watch', x['check_why']
                if v['ok'] is None and not v.get('late') and any(r['ok'] is None and not CC._free(r) for r in v['rows']):
                    blind.append(tid)
                if not (v['ok'] is True and OPEN):
                    return
                if LOG_ is None and x.get('told_hold'):   # 보낸 기록을 이번에 못 읽음 — '다시 알려 드립니다'라고 했는지 모르니 다음 회차에 정함
                    return
                if x.get('fire_id') and (not x.get('told_hold') or x['told_hold'] is not True and x['told_hold'] not in SENT or B.acked(x, ack)):   # 그 안내가 실제로 나간 적이 없으면(자료를 한 번 못 읽은 것) 새 번호로 또 말하지 않음. 이미 알린 할 일이 다시 확인됨 — 새로 알리지 않고 이어 감(같은 말을 두 번 하지 않게)
                    x['state'] = st = '발동'
                    x.pop('told_hold', None)
                    x.pop('check_why', None)
                else:
                    x['state'] = st = '대기'   # 이제 다 확인됨 — 아래에서 정식으로 발동
                    for k in ('told_hold', 'fire_id', 'repeated', 'acked'):
                        x.pop(k, None)

