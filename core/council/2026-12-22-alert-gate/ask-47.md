저장소를 뒤지거나 명령을 돌리지 말고 아래 글만 읽고 답한다. 한국어로만. 서두르지 말고 풀림 처리까지 손으로 따라가라.
너는 독립 검증자(아스트라)다. 매수·매도 휴대폰 알림의 문을 다시 열어도 되는지 정하는 검토다. 실수가 나면 이미 사고판 뒤라 되돌릴 수 없다. 편들지 말고 흠을 찾아라.

[배경] 트리거 한 장에는 약속(verify, 모두 맞아야 울림)과 풀림(release_verify, 판단 뒤 한 번이라도 닿으면 그 장은 닫히고 매수·매도 글을 멈춤)이 있다. 잰 값은 맞음(True)·아님(False)·모름(None)이고, 하나라도 모름이면 '아직 사고팔지 마세요'만 나간다. 종가는 확정된 것만 쓴다. 이익 추정(rev·eps)은 하루에 한 번쯤 수집하고, 하루 틀린 값이 들어올 수 있어 이틀 확인을 한다(est_log = 수집 날짜별 맞음·아님·못 잼(None)).

[앞 판까지]
- 45a523777에서 네가 '아니오'(추정이 든 장을 오늘 날짜만 대조한 est_ok로 열어 주던 것). 다음 판에서 est_ok를 없애고, 추정이 든 장은 verify()에 늘 모름 줄을 붙여 매매 글이 나갈 길을 없앴다. 너는 '예', 못 확인한 것으로 '틀린 수집 하나와 실제 풀림 하루가 이어져 이틀 풀림으로 잘못 읽히면 장이 말없이 닫히나'를 적었다.
- 페이블이 그 길을 실제로 돌려 확인했다: 말없이 '해제'됐다.
[이번 고침]
- 풀림이 맞음이어도 이익 추정이 든 항목을 뺀 풀림만으로 다시 재서(released(no_est=True)) 그것도 맞을 때만 닫는다. 추정 때문에만 풀린 것으로 나오면 '대기'로 두고 est_rel에 수집 날짜를 적어 협의체 일감을 만든다. 그 사이 verify의 '풀림 조건에 안 닿음' 줄이 아님이라 매매 글은 안 나간다. 다음 수집에서 풀림이 아님으로 돌아오면 장은 살아 있고, 약속이 맞으면 '아직 사고팔지 마세요'와 일감이 나간다.
- 일감 글에 화면용 선(eps_cut)도 대조 대상으로 적었다. 묶음(any·all)의 모르는 칸은 린트가 막는다.
- 시험: 되돌려 보기 463, 알림 문 27, 알림 150, 자산관리사 201, 방향 60, 장부 84 통과. 추정 없는 장은 45a523777과 상태·알림이 같음(페이블이 실제 장부 사본 124장으로 확인, 이번 고침 앞 판 기준).

[물음]
가. 구멍이 막혔나(fixed n=1: 말없이 닫힘, n=2: 추정 장이 매매 글을 냄). 나. 새로 만든 구멍이 있나. 다. 켜도 되나(예/아니오). '아니오'는 이것만: 고장 없이, 또는 틀린 자료 하나로 (1) 틀린 매수·매도 글이 나가거나 (2) 꼭 가야 할 글을 아무 말 없이 영영 잃는 것. 늦는 것, 협의체로 넘어가는 것, 고장이 둘 넘게 겹쳐야 하는 것은 '켠 뒤'.

[출력] JSON 하나만: {"answer":"예|아니오","fixed":[{"n":1,"ok":true,"why":"…"},{"n":2,"ok":true,"why":"…"}],"must":[{"where":"함수·줄","scene":"수집·종가 차례를 구체로","result":"…","fix":"…"}],"later":[{"where":"…","what":"…"}],"unsure":["이 재료만으로 확인하지 못한 것"]}

===== 45a523777부터의 차이 =====
diff --git a/core/wealth/JUDGE.md b/core/wealth/JUDGE.md
index 977ca6f6b..55431ce60 100644
--- a/core/wealth/JUDGE.md
+++ b/core/wealth/JUDGE.md
@@ -90,7 +90,7 @@
 - **단계마다 말이 바뀜(12/15 "미리 걸어둔 기준에 따라 행동요령 말이 달라지게")**: 단계 = `far`(기다림) → `near`(준비, 선 3% 안) → `hit`(지금, 선에 닿음) → `past`(지나침, 닿은 뒤 `past_pct`% 넘게 더 감 — 기본 5) · `back`(발동 뒤 선 밖으로 되돌아옴) · `watch`(코드가 못 재는 조건). **판단 쪽은 트리거마다 `say`{far, near, hit, past, back} 글을 걸어 둔다** — 단계마다 석스님이 무엇을 할지(예: far "아직 아무것도 안 함", near "주문 창에 수량만 미리", hit "5% 담기", past "닿은 뒤 더 갔으면 이번엔 쉬고 다음 선을 기다림" — 12/20 크기 규칙: 나눠 담기 문구 쓰지 않음). 자리표 `{d}`(거리 %)·`{lv}`(선 가격)·`{now}`(지금 값)·`{action}`(행동 칸). 없으면 코드 기본 말. `past_pct`로 '지나침' 기준을 트리거마다 바꿀 수 있다. 서버 `trigger_watch.py stage_of·say_of`와 화면 `wealth/live.js stageOf·sayOf`가 같은 규칙(시험 `core/wealth/test_live.mjs`).
 - **'지금 할 일'은 발동한 것만(12/22)**: 선에 닿았어도 약속한 조건이 남았으면 화면은 "선에는 닿음 — 아직 할 일 아님. 남은 확인: …"이라고 말한다. 심리 지표·50일선 위 비율을 조건으로 쓰면 그 거래일 값이 들어온 뒤에만 울린다(50일선 위 비율은 한국 시각 오후에 들어옴). 풀렸다 다시 맞은 같은 할 일은 "○/○에 알린 것과 같은 할 일"을 앞에 붙인다.
 - **하루 30% 넘게 움직였다 되돌린 종가는 자료 오류로 의심해 '모름'(12/22)**: 진짜 움직임이면 원출처 둘로 확인한 뒤 비공개 장부 `wealth/jump_ok.json`에 `{"종목": {"YYYY-MM-DD": 확인한 종가}}`로 적으면 풀린다. 이익 추정 %는 '상향 5% 이상'·'하향 5% 이상'처럼 방향까지 적는다(못 읽으면 린트가 막음).
-- **이익 추정 조건은 날짜가 다른 수집 두 번이 이어서 같을 때만 맞음(12/22)**: 하루 틀린 추정으로 매도가 나가지 않게 코드가 기다린다(`est_log`). 풀림 조건의 추정도 같다 — 기다리는 동안은 울리지도 풀리지도 않는다. **풀림에서 종가와 추정을 `all`로 묶지 않는다** — 종가만이나 추정만으로 따로 적거나 트리거를 나눈다(묶으면 린트가 막고 그 장은 울리지 않음). **이익 추정이 든 장(약속·풀림)은 다른 원천 대조가 있어야 매매 글이 나간다**: 나머지 조건이 다 맞으면 서버가 B 일감 `wealth-추정대조-<날짜>`를 만들고 휴대폰엔 '아직 사고팔지 마세요'만 간다. 야후가 아닌 원천으로 같은 종목·기간을 보고 맞으면 그 장에 `est_ok: "<수집 날짜>"`(장의 `est_ask` 값 그대로), 아니면 `est_note`에 까닭. 새 수집이 오면 다시 대조한다.
+- **이익 추정 조건은 날짜가 다른 수집 두 번이 이어서 같을 때만 맞음(12/22)**: 하루 틀린 추정으로 매도가 나가지 않게 코드가 기다린다(`est_log`). 풀림 조건의 추정도 같다 — 기다리는 동안은 울리지도 풀리지도 않는다. **풀림에서 종가와 추정을 `all`로 묶지 않는다** — 종가만이나 추정만으로 따로 적거나 트리거를 나눈다(묶으면 린트가 막고 그 장은 울리지 않음). **이익 추정이 든 장(약속·풀림·화면용 선)은 코드가 매매 글을 내지 않는다(12/23 아스트라 18차)**: 원천이 하나라 어제 값이 틀렸거나 지난 풀림을 놓친 것을 코드가 가를 수 없다. 나머지 조건이 다 맞으면 휴대폰엔 '아직 사고팔지 마세요'만 가고 서버가 B 일감 `wealth-추정대조-<날짜>`를 만든다. 협의체(Fable 최종, 아스트라 필수)가 야후가 아닌 원천으로 이어진 두 수집 날짜의 값과 판단 뒤 풀림에 닿은 적이 있는지 확인하고, 맞으면 그 장을 '대체됨'으로 닫고 추정을 뺀 새 장(종가 조건, 확인한 값·날짜·원천은 `basis`)과 새 판단으로 낸다. 아니면 `est_note`에 이유 한 줄. 풀림도 같다 — 추정 때문에만 풀림에 닿은 장은 코드가 닫지 않고 `est_rel`을 적어 같은 일감으로 넘긴다(종가 등 다른 풀림이 닿으면 지금처럼 닫음). 옛 `est_ok` 칸은 이제 아무 일도 하지 않는다. **새로 거는 장에는 되도록 추정을 넣지 않는다.**
 - **`stuck` 칸이 생긴 장은 다시 판단해야 울린다(12/22)**: 계좌·판단 날짜가 없거나, 화면용 선을 못 재거나(verify가 뜻을 다 담으면 `cond_role: "screen"`), 같은 종목에 더 새 판단이 있거나, 글과 verify가 어긋난 장. 휴대폰 글 대신 B 일감 '다시판단'이 간다 — 아직 맞으면 고치고 `confirmed_at`, 아니면 '대체됨'.
 - **휴대폰의 할 일은 `action` 하나(12/22)**: 앱·텔레그램·B 알림이 모두 같은 글을 쓴다. `say.hit`은 쓰이지 않고(닿았을 때는 늘 기본 말 + `action`), `say.past`를 적으면 지나친 단계에서는 그 말이 세 채널의 할 일이 된다. `say.hit`·`say.past`의 크기(절반·전부·N주·N%)는 `action`에도 있어야 한다(다르면 린트가 막고 알림도 안 나감). 할 일을 고칠 때는 `action`을 고친다 — 근거·조건만 고치면 같은 할 일을 다시 알리지 않는다. `release_verify`에 `released`를 쓰면 `due`(발표 예정 때, 한국 시각 `YYYY-MM-DDTHH:MM`)를 꼭 적는다. 글에 '하향>상향'이라고 적었으면 `rev`의 `want`도 down. 대상이 둘이면 이익 추정 약속마다 종목을 적는다(안 적으면 린트가 막음). '지나침' 말로 울린 트리거는 값이 되돌아와도 그 말 그대로이고, 선 밖으로 되돌아온 동안에는 다시 알리지 않는다. 사는 조건의 `any` 갈래에 `released`를 쓸 때는 발표끼리만 묶는다(다른 조건은 밖에). 풀림은 판단한 뒤 확정 종가에 한 번이라도 닿았으면 풀린 것으로 본다(되돌아와도 다시 살아나지 않음 — 다시 쓰려면 새 판단). 발표 둘 중 하나로 풀리면 `any` 대신 `release_verify`에 발표마다 한 줄씩 적는다.
 - **한 축 한 방향(12/18 석스님 "사자, 팔자가 한꺼번에 오면 이상한거 아냐" — 협의체 결정)**: 같은 축(예: 반도체 지수와 그 ETF 묶음)에 걸린 살아 있는 트리거끼리 반대 방향으로 울릴 수 없다. '같은 날'이 아니라 **조건 구간이 겹치는가**로 본다(구간으로 못 바꾸는 조건은 겹치는 것으로 침). 느린 계좌끼리·같은 계좌 안은 막고, 빠른 계좌와 느린 계좌 사이는 경고.
@@ -146,7 +146,8 @@
     - 언제: **매주 토요일** — 07:20 서버가 안건 묶음(코드, 토큰 0) → 07:30 세 자리에 동시 요청 → 11:00 마감 → 11:30 Fable 결정 → 13:00까지 Opus 반영. 바꾼 포트는 **다음 미국 종가(월요일)** 체결. 일요일 07:00 석코노미가 결정을 싣는다.
     - 안건 묶음(`core/wealth/ports_council.py dossier` → 장부 `wealth/ports/council/<YYYY-Www>/dossier.json`, 포트 넷 각각): ① **펀더** — 그 주 실적 발표 종목의 결과·가이던스·추정치 변화(실적 레이더·yf_est), `break_rule` 깨짐(P9) ② **점선면** — 담은 종목과 이어진 기업(공급사·고객사·경쟁사 — `core/thesis` 축·TOP100 체인)이 그 주 실적·가이던스·주가로 어떻게 반응했나 ③ **센티** — 시장 심리 지표(공포탐욕·풋콜·분산일·과열) + 뮤즈 분위기 ④ **매크로** — 브리프 국면·금리·달러·유가·그 주 지표 ⑤ 한 주 방아쇠 기록(P1~P9) ⑥ 포트 성적(주·체결 뒤, SPY·QQQ 대비, 잣대까지 거리) ⑦ 대체 후보 점수표(아래 '대체 종목 고르기' 점수 — 참고 목록일 뿐 1위를 자동으로 넣지 않음).
     - 자리(서로 안 보게, 같은 안건): **뮤즈** = 센티·현장(스레드·인스타·X 개인 투자자 분위기, 원문 확인 — agent-post 통로, 보유·비중 없이 추천 포트만) · **제미나이** = 매크로·과거 비슷한 국면 사례(council.py to gemini) · **아스트라(GPT 6.3)** = 로직·판단 반론(근거에서 결론으로 건너뛴 곳, 시장이 이미 반영한 것 — council.py to gpt) · **Fable(top)** = 세 의견과 안건을 받아 **최종 결정**: 포트마다 유지 / 비중 조정 / 교체(무엇을 빼고 무엇을 넣고 비중 몇 %) + 이유. 잣대는 16절 — 이 변화가 앞으로 2~3개월 기대 수익률을 안 할 때보다 높이나(위험은 숫자로), 숫자 규칙(break_rule·한 번에 3종목·잣대)은 참고 조건. **Opus(judge)** = 의장·실무: 안건 해석 한 장, 의견 모으기, 결정대로 판단 파일·`port_changes`(빼는 까닭·넣는 까닭 자세히, `considered`, 바꾸기 전·후 백테스트)·`port_checks`·화면·알림 반영. Opus는 결정을 바꾸지 않는다(숫자 잘못만 되묻기).
-    - 자리가 11:00까지 안 오면 그 자리 없이 진행하고 `council[]`에 '불참'으로 남긴다(기다리지 않음). Fable 자리가 안 되면 Opus 둘(서로 안 보게)로 대신하고 다음 주 Fable이 다시 본다.
+    - **아스트라 없이는 바꾸지 않는다(12/23 — 12/20 회의에서 아스트라 답 "유지"가 21분 늦어 Fable 혼자 비중을 바꾼 일)**: 11:00에 아스트라 의견이 없으면 정기는 30시간, 임시는 6시간까지 기다리며 4시간마다 다시 묻는다(그 사이 온 다른 자리 의견도 받음). 끝내 안 오면 넷 다 유지. 구성을 바꾸는 결정은 Fable이 정하고 아스트라가 참석했을 때만 반영되고(코드가 막음), Fable이 안 되면 Opus 둘은 유지만 쓴다. 뮤즈·제미나이는 안 와도 진행하고 `council[]`에 '불참'. 놓친 토요일은 서버 tick이 스스로 열고, 결정·반영이 5시간 멈추면 B에 다시 맡긴다.
+    - **소식 화면의 글(12/23 석스님 "시각화가 메인 … 설득할 수 있는 논리 … 소넷 5.6 윤문")**: 바뀐 포트마다 반영 때 공개 `core/wealth/ports/words.json` say의 `<포트>|<새 판단 파일 이름, .json 뺌>`에 head·why·ev(근거 그림의 숫자)·moves·risk를 쉬운 말로 쓴다. 숫자는 dossier·decision에 있는 것만. 쓴 뒤 소넷에게 화면 사진과 함께 윤문을 맡기되 문장만 다듬고, 숫자·방향·조건이 달라진 문장은 원문으로 되돌린다. **words.json을 판단 파일보다 먼저 올린다**(12/23 석스님 "변경이 일어나는 즉시") — 판단 파일이 장부에 올라가는 순간 화면에 '바꾸기로 함 · 언제 종가부터'로 뜨고, 체결되면 '바뀜'으로 바뀐다. 판단 파일의 at은 실제 저장 시각, port_changes에는 port·weights_before·weights_after·summary가 늘 있어야 한다.
     - 주중 방아쇠(P1~P9)는 **결정하지 않고 다음 토요일 안건에 쌓는다.** 예외 = **임시 협의체**(같은 자리·같은 순서, 그날 안에): 담은 종목의 사고·가이던스 대폭 하향(내년 매출 추정 −10% 이상)·하루 −15% 이상, 또는 포트 낙폭 P1 선을 넘음.
     - 기록: `wealth/ports/council/<주>/`에 dossier·seat_<자리>·decision(Fable)·applied(Opus). 화면 추천 탭 '바뀐 기록'에 주마다 '협의체 결정' 한 줄(유지여도). — 판단 파일 `port_councils[]` = {week, at, by, lines[{port, stance, why, seats{muse,gemini,gpt: 한 줄}}]}(Opus가 apply 때 `plan.json`의 port_council을 붙임), 화면은 자리별 요지를 접어 둠. 코드·일정: `core/wealth/ports_council.py`(dossier·ask·decide·apply·tick·publish) · 서버 `wealth-ports-weekly`(토 07:20)·`wealth-ports-council`(토 11:00 마감 뒤 15분마다·평소 매시) · 공개 결정 한 줄 `core/wealth/ports/council.json`·`core/seokonomy/week/<토>-council.json`(석코노미 일요판 2차 재료).
   - 남기는 것: 바꾸면 새 판단 파일(최신 판 복사, 바뀐 포트의 picks·model_ports만 — fill_at 없이 → 다음 미국 종가 체결)과 `port_changes[]`(앞 기록 이어 붙임) 한 줄 = {at, port, trigger[], out[{ticker, weight, why — 왜 빼나: 방아쇠·숫자·날짜·출처·처음 넣은 까닭이 어떻게 깨졌나}], in[{ticker, weight, why — 왜 넣나: 실적·추정치·밸류·추세·자금·잣대에 어떻게 맞나}], considered[{ticker, why_not}], before/after 백테스트, summary(두세 문장)}. 유지면 `port_checks[]`에 {at, port, trigger[], why_keep}. 끝나면 장부 wealth/alerts.jsonl에 kind 'port' 한 줄(휴대폰 알림 — 종목 이름은 앱 안에서). 화면: 브리프 Port 탭·자산관리사 추천 탭의 '바뀐 기록'.
@@ -263,5 +264,13 @@
 - 파는 쪽(덜기·손절)에는 이 규칙을 쓰지 않는다 — 약정·트리거대로. 실제 주문은 석스님이 직접.
 - 공개 저장소다 — 이 절에는 규칙 문장만 둔다(종목·비중·계좌는 비공개 장부 `wealth/criteria/v4.json`과 판단 장에만).
 
+## 19. 첫 화면 글 — 장부 `wealth/screen.json` (석스님 12/22 승인)
+
+앱 첫 화면(추천·내 계좌·물어보기, `wealth/today.js`)의 글은 이 파일 하나에서 온다. **판단을 새로 쓴 회차가 같은 커밋에서 이 파일도 고친다.**
+- 계좌 판단을 썼으면 `accounts.<id>`의 `tag·line·now·next·no`를 고치고 `jid`(`<id>/<판단 파일 이름>`)·`fp`(그때 `db/holdings.json`의 fp)·`date`를 맞춘다. 안 고치면 화면은 그 계좌를 '새 판단'으로만 보인다. 보유가 바뀌면 '다시 판단'이 되고 옛 할 일은 숨는다.
+- `until` = 이 정리를 믿어도 되는 끝 시각(다음 큰 발표나 다음 점검, 길어도 3일). 지나면 화면이 "새 정리가 나올 때까지 사고팔지 마세요"로 바뀌고 할 일이 모두 숨는다. 다시 정리할 때 `at·until·asof·next·after`와 `wait`(조건마다 `[y|n|q, 조건, 지금 값]`, 확인이 덜 됐으면 q)를 확정 종가로 다시 적는다. 재지 않은 값을 그대로 둔 채 `until`만 늘리지 않는다.
+- 답을 쓴 회차는 `qa` 맨 앞에 `{ids, g(1 시장·2 종목·3 포트), s(섹터 0~4), q, a, d, r, n}`을 더하고, 뒤집힌 옛 답에는 `old` 한 줄을 붙인다.
+- 글은 처음 보는 사람도 알게 짧게: `line` 두 문장·40자 안쪽, 기업 이름 옆에 티커, '오늘·내일' 대신 날짜.
+
 ## 글자 맞춤 (12/12)
 - 화면(`wealth/index.html`)은 공용 `core/ui/textfit.js?v=4`를 **`data-all`**로 붙인다(모든 글 양쪽 정렬 + 자간 고르게, 석스님 12/12). 칸 이름은 말줄임표로 자르지 않고 감는다. 올리기 전 `python3 core/ui/audit_textfit.py --url /wealth/ --sizes 세로,가로,폰` 들쭉 0.
diff --git a/core/wealth/cond_check.py b/core/wealth/cond_check.py
index 8281d900a..3c1acd2b2 100644
--- a/core/wealth/cond_check.py
+++ b/core/wealth/cond_check.py
@@ -41,7 +41,7 @@ SETTLE_MIN = 20       # 마감 뒤 이만큼 지나야 종가를 확정으로 
 JUMP = 0.30           # 하루에 이보다 크게 움직인 종가는 자료 오류일 수 있어 사람이 확인
 EST_MAX_DAYS = 4      # 이익 추정 자료 나이
 EST_TWICE = True      # 이익 추정은 수집 두 번(다른 날) 이어서 같은 쪽일 때만 — 하루 틀린 값으로 울리지 않게(12/22 페이블)
-EST_OTHER = True   # 이익 추정이 든 장은 다른 원천 대조(est_ok) 없이 매매 글을 내지 않음 — 시험만 끔
+EST_OTHER = True   # 이익 추정이 든 장은 코드가 매매 글을 내지 않고 협의체로 넘김 — 시험만 끔
 IND_MAX_DAYS = {'fg': 2, 'a50': 2, 'dgs10': 3, 'hy': 3}   # 그 값 뒤로 지난 미국 거래일 수(연휴에 달력 날짜로 세면 멀쩡한 값이 막힘)
 MARGIN_MAX_DAYS = 70
 OPS = {'>': lambda a, b: a > b, '>=': lambda a, b: a >= b, '<': lambda a, b: a < b, '<=': lambda a, b: a <= b}
@@ -51,7 +51,7 @@ RATES = ('^TNX', '^FVX', '^TYX', '^IRX')
 DEFENSE = ('공격', '중립', '수비')
 LATE_H = 4               # 마감 뒤 이만큼 지나도 종가가 없으면 기다림이 아니라 자료 고장
 EST_WAIT = '이익 추정이 다음 수집에도 같은지 기다리는 중'
-EST_ASK = '다른 원천으로 대조하기를 기다리는 중'
+EST_ASK = '협의체 확인을 기다리는 중'
 LATE = (EST_WAIT, EST_ASK, '확정 전', '아직 안 들어옴', '첫 종가를 기다림')      # 기다리면 풀리는 모름(마감 직후) — 할 일이 틀어진 것이 아님
 
 
@@ -799,10 +799,13 @@ def rel_log(x, F):
     return out
 
 
-def released(x, F):
+def released(x, F, no_est=False):
     """풀림 조건에 판단 뒤 한 번이라도 닿았나 → 줄(ok True = 풀림) 또는 None(풀림 조건 없음).
-    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차)."""
+    가장 최근 종가만 보면, 닿은 날 자료가 늦었거나 대세로 쉬는 사이 닿았다가 되돌아온 것을 잊고 나중에 울린다(12/22 네온 7차).
+    no_est = 이익 추정이 든 항목을 빼고 봄 — 장을 닫는 것은 코드가 믿고 잴 수 있는 것으로만(12/23 페이블)."""
     items = _rel_items(x)
+    if no_est:
+        items = [v for v in items if not any(z.get('type') in ('rev', 'eps') for z in leaves([v]))]
     if not items:
         return None
     if not x.get('release_verify') and items[0].get('type') == 'human':
@@ -1052,9 +1055,9 @@ def verify(x, F, trs=(), stale_acc=()):
         rows = [one(v, x, F) for v in items] + rows
     line = from_cond(x.get('cond'), x.get('target'))   # 화면용 선이 추정인 것도(12/22 페이블)
     if EST_OTHER and any(v.get('type') in ('rev', 'eps') for k in (items, _rel_items(x), [line] if line else []) for v in leaves(k)):
-        # 이익 추정은 원천이 하나라, 실제로 바뀐 날과 틀린 날이 겹치면 몇 번을 이어 봐도 가를 수 없음(12/22 아스트라 17차) — 판단 쪽이 같은 수집 날짜를 다른 원천으로 대조해 est_ok에 그 날짜를 적은 뒤에만 매매 글이 나감
-        at = str((F.get('est') or {}).get('at') or '')[:10]
-        rows.append({'text': '이익 추정을 다른 원천과 대조', 'ok': True if at and x.get('est_ok') == at else None, 'now': f'{at} 대조함' if at and x.get('est_ok') == at else EST_ASK, 'asof': at or None, 'est_ask': True})
+        # 이익 추정은 원천이 하나라, 실제로 바뀐 날과 틀린 날이 겹치면 몇 번을 이어 봐도 가를 수 없음(12/22 아스트라 17차). 오늘 수집만 대조해도 어제 값이 틀렸거나 지난 풀림을 놓친 것은 못 잡음(12/23 18차)
+        # → 추정이 든 장은 코드가 매매 글을 내지 않는다. 나머지가 다 맞으면 협의체에 넘기고, 협의체가 추정을 확인해 추정을 뺀 새 장으로 다시 건다. 장에 적힌 어떤 표시도 이 줄을 열지 못함
+        rows.append({'text': '이익 추정을 협의체가 직접 확인', 'ok': None, 'now': EST_ASK, 'asof': str((F.get('est') or {}).get('at') or '')[:10] or None, 'est_ask': True})
     oks = [r['ok'] for r in rows]
     ok = False if False in oks else True if oks and all(o is True for o in oks) else None
     unk = [r for r in rows if r['ok'] is None]
@@ -1094,6 +1097,9 @@ def lint(x):
                 bad.append('released: due 날짜가 틀림')
         if ty == 'ind' and v.get('series') not in IND_KO:
             bad.append('ind: 모르는 지표')
+        odd = sorted(k for k in v if ty in ('any', 'all') and k not in ('type', 'of', 'text', 'note'))
+        if odd:   # 안에 든 조건을 다른 칸에 적으면 아무도 못 봄(12/23 페이블)
+            bad.append(f"{ty}: 모르는 칸 {'·'.join(odd)}")
         for s in v.get('of') or []:
             walk(s)
     items = x.get('verify')
diff --git a/core/wealth/trigger_watch.py b/core/wealth/trigger_watch.py
index 1ef7ed569..c05407054 100644
--- a/core/wealth/trigger_watch.py
+++ b/core/wealth/trigger_watch.py
@@ -931,7 +931,8 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
     blind, unsure = [], []   # 자료가 비어 못 잰 것 · 알린 뒤 모르게 된 것
     STANCE = stance_now(hub)
     pend, rearm, clash, again = [], [], [], []
-    est_ask = set()   # 나머지가 다 맞아 이익 추정의 다른 원천 대조만 남은 장
+    est_ask = set()   # 나머지가 다 맞아 이익 추정을 협의체가 확인할 일만 남은 장
+    est_rel = set()   # 이익 추정 때문에 풀림에 닿은 것으로 나온 장 — 틀린 추정으로 말없이 닫히지 않게 협의체가 정함
     stuck = {}   # 기다려도 '모름'이 안 풀리는 장 {id: 이번 회차에 선에 닿았나}
     MAL = MA.load(L)   # 서버 wealth-ma-levels가 매 거래일 종가 뒤 씀 — 없으면 선 줄만 빠짐
     STALE = stale_accounts(L)
@@ -1054,7 +1055,11 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
                     for k in ('told_hold', 'fire_id', 'repeated', 'acked'):
                         x.pop(k, None)
         if st in ('대기', GATED):   # 대세로 쉬는 동안에도 풀림은 봄(12/22 네온 7차). 확정 자료로만 — 장중에 잠깐 닿은 것으로 손절 선이 사라지지 않게
-            if rl and rl['ok'] is True and not CC.expired(x, F):
+            x.pop('est_rel', None)
+            if rl and rl['ok'] is True and CC.EST_OTHER and not CC.expired(x, F) and (CC.released(x, F, no_est=True) or {}).get('ok') is not True:
+                x['est_rel'] = str((F.get('est') or {}).get('at') or '')[:10]   # 닫지 않고 기다림. verify의 풀림 줄이 '아님'이라 그 사이 매매 글은 나가지 않음
+                est_rel.add(tid)
+            elif rl and rl['ok'] is True and not CC.expired(x, F):
                 x.update(state='해제', closed_at=B.stamp(t), closed_why=str(rl.get('now') or '')[:200])
                 return
         if st in ('대기', GATED, '발동'):   # 12/18 JUDGE 17절 — 대세와 어긋난 트리거는 쉬게(알림 없음), 닿으면 재료 큐에만
@@ -1268,14 +1273,14 @@ def run(L, hub, data, dry=False, t=None, q=None, F=None):
         if not dry and B.queue_alert(L, rec):
             repeat.append(rec['id'])
         x.setdefault('repeated', {})[today] = rec['id']
-    if est_ask and not dry:   # 공개 편지엔 수만. 하루 한 장
+    if (est_ask or est_rel) and not dry:   # 공개 편지엔 수만. 하루 한 장
         at = str((F.get('est') or {}).get('at') or '')[:10]
-        B.task_file(hub, 'b', f"wealth-추정대조-{at}-{B.alert_id('est', ','.join(sorted(est_ask)), at)[:6]}", f"""# 자산관리사 — 매매 글을 내기 전 이익 추정 대조 {len(est_ask)}개 ({t:%Y-%m-%d})
+        B.task_file(hub, 'b', f"wealth-추정대조-{at}-{B.alert_id('est', ','.join(sorted(est_ask | est_rel)), at)[:6]}", f"""# 자산관리사 — 이익 추정을 협의체가 확인할 트리거 {len(est_ask | est_rel)}개 ({t:%Y-%m-%d})
 - 보낸 곳: 서버 wealth-trigger-watch(자동) · 받는 곳: b · 급함: 즉시 · 실행: B만
 - 할 때: 바로
-- 모델: judge
-- 까닭: 약속한 조건이 모두 맞았고, 이익 추정이 틀린 값이 아닌지 다른 원천으로 대조하는 일만 남았다. 대조가 끝나야 휴대폰에 매매 글이 나간다.
-- 할 일: 비공개 장부 wealth/triggers.json의 `est_ask`가 {at}인 장마다 이익 추정 조건(약속과 풀림의 rev·eps)을 야후가 아닌 원천 하나 이상으로 다시 본다(같은 종목·같은 기간·최근 30일 방향과 폭). 약속이 맞고 풀림에 안 닿은 것이 확인되면 그 장에 `"est_ok": "{at}"`를 적는다. 어긋나거나 못 찾으면 적지 말고 `est_note`에 까닭 한 줄. 새 수집이 들어오면 날짜가 바뀌어 다시 대조한다.
+- 모델: top
+- 이유: 약속한 조건 가운데 코드가 믿고 잴 수 있는 것이 모두 맞은 장 {len(est_ask)}개, 이익 추정 때문에 풀림에 닿은 것으로 나온 장 {len(est_rel)}개. 이익 추정이 든 트리거는 코드가 매매 글을 내지도, 추정만으로 닫지도 않으므로 협의체가 정해야 한다.
+- 할 일: 비공개 장부 wealth/triggers.json의 `est_ask`나 `est_rel`이 {at}인 장마다 JUDGE.md 9절대로 협의체(Fable 최종, 아스트라 필수)로 다시 판단한다. 이익 추정 조건(약속·풀림의 rev·eps와 화면용 선 eps_cut)은 야후가 아닌 원천으로 같은 종목·같은 기간을 보고, 이어진 두 수집 날짜의 값과 판단한 뒤 풀림에 닿은 적이 있는지까지 확인한다. 풀림이 진짜면 그 장을 '해제'로 닫는다. 약속이 맞고 풀림에 안 닿았으면 그 장을 '대체됨'으로 닫고, 추정을 뺀 새 장(종가 조건, 확인한 추정의 값·날짜·원천은 `basis`에)과 새 판단으로 낸다. 어긋나거나 못 찾으면 그대로 두고 `est_note`에 이유 한 줄.
 
 ## 막힌 것
 없음


===== cond_check.py released() 전체 =====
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



===== cond_check.py est_log()·_sure() =====
def est_log(x, F):
    """약속·풀림의 이익 추정 항목마다 수집한 날의 맞음·아님(못 잰 수집은 None) — one()의 twice가 앞 수집과 견줌. 항목이 없으면 None."""
    ask = [v for k in (x.get('verify'), _rel_items(x)) for v in leaves(k) if v.get('type') in ('rev', 'eps')]
    w = from_cond(x.get('cond'), x.get('target'))
    ask += [v for v in leaves([w] if w else []) if v.get('type') in ('rev', 'eps')]
    if not ask:
        return None
    out_, was, at = {}, x.get('est_log') if isinstance(x.get('est_log'), dict) else {}, str((F.get('est') or {}).get('at') or '')[:10]
    for v in ask:
        k, r = _leaf_id(v), one(v, x, {**F, '_raw': True})
        row = {d: o if o is None else bool(o) for d, o in was[k].items()} if isinstance(was.get(k), dict) else {}
        if at and at <= F['t'].date().isoformat() and (r['ok'] is not None or at not in row):
            row[at] = r['ok']
        out_[k] = {d: row[d] for d in sorted(row)[-30:]}
    return out_


def _sure(seq):
    """수집 차례대로 본 값에서 마지막으로 두 번 이어진 값. 없으면 아님. 못 잰 수집(None)은 이어진 것을 끊음."""
    sure = False
    for a, b in zip(seq, seq[1:]):
        sure = b if b is not None and a is b else sure
    return sure



===== trigger_watch.py step()의 풀림 처리 =====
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
        if st in ('대기', GATED):   # 대세로 쉬는 동안에도 풀림은 봄(12/22 네온 7차). 확정 자료로만 — 장중에 잠깐 닿은 것으로 손절 선이 사라지지 않게
            x.pop('est_rel', None)
            if rl and rl['ok'] is True and CC.EST_OTHER and not CC.expired(x, F) and (CC.released(x, F, no_est=True) or {}).get('ok') is not True:
                x['est_rel'] = str((F.get('est') or {}).get('at') or '')[:10]   # 닫지 않고 기다림. verify의 풀림 줄이 '아님'이라 그 사이 매매 글은 나가지 않음
                est_rel.add(tid)
            elif rl and rl['ok'] is True and not CC.expired(x, F):
                x.update(state='해제', closed_at=B.stamp(t), closed_why=str(rl.get('now') or '')[:200])
                return

