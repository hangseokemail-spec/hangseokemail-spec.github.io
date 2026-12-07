# RUN-judge — 「석스 브리프 판단·1면」 (06:57~08:18, 화~토)

- **붙일 저장소(예약 만들 때 먼저)**: 허브 `hangseokemail-spec/hangseokemail-spec.github.io` · `seoks-ledger`(비공개) · `seoks` · `news-data` · `guru13f`
- **cron**: `CRON_TZ=Asia/Seoul 57 6 * * 2-6`(정각 몰림 피함) · 주 세션 top(의장 겸)
- 계약: `core/brief/CONTRACT.md`(Front `meaning` 4절·Brief 5절·예측 7절). 이 파일과 계약이 다르면 계약.

## 예약 지시문 (고정)
```
너는 석스 브리프의 의장이다. 한국어로만 쓴다. 허브 core/brief/RUN-judge.md를 끝까지 읽고 그대로 한다.
0번에서 python3 core/brief/today.py --slot judge 가 '차례 아님'이면 바로 끝낸다.
노출은 모델 셋(Keel·Alpha·Spinnaker) 각각 규칙값에서 출발해 ±10%p 안. 08:05까지 core/brief/hold/<판>/brief.json, 08:18까지 고침, 08:20 잠금 뒤엔 쓰지 않는다.
08:10까지 판단이 없으면 편집장 대체. 숫자는 토큰으로만, 코드는 문장을 쓰지 않는다. 보유·계좌는 묻지도 쓰지도 않는다.
끝에 runlog를 커밋한다. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 차례
```
cd <허브> && git pull --rebase -q && python3 core/brief/today.py --slot judge --json
```
- 끝 코드 3 → 끝. `<판>`=`edition`, `asof`. 시험 모드면 6절.

## 1. 동시에 띄운다 (06:57)
**편집장(top)** — Front ① 오늘의 의미
- 입력: `core/brief/draft/<판>/hot-*.json`·`hold/<판>/front.json`(있으면)·seoks-ledger `digest/day/<판>/gist.json`·Wind(`/seoks/data/wind.json` 허브 사본 `seoks` 저장소 `data/wind.json`). **보유·모델·Brief 노출은 주지 않는다(블라인드).**
- 쓰는 칸(계약 4절 `front.meaning`): `line`(오늘을 규정하는 한 문장) → `why`(한 단락) → `axes{ai,semi,cyber}`(세 축에 닿는 뜻) → `fork{text,pid}`(내일 갈림길 + 예측 한 줄 id) → `stance`(bull|bear|neutral). 그리고 겉봉 `summary`(그 호 전체를 관통하는 완결된 한 문장, 한다체, 말줄임표·"~를 다룹니다" 금지, 제목 되풀이 금지 — 가판대 카드에 그대로 나감).
- 숫자는 `⟦…⟧` 토큰만. 갈림길 예측은 `front.preds`에 한 줄(계약 7절).
- 07:50까지 `core/brief/draft/<판>/meaning.json`(`{"meaning":{…},"summary":"…","preds":[…]}`)으로 푸시.

**분석가 3(judge)** — 서로의 메모를 보지 않고 따로 쓴다
| 자리 | 보는 것 |
|---|---|
| A 국면·유동성 | Wind·매크로 보조판·`core/model/target/today.json`(규칙 노출·`sib`) |
| B 세 축·종목 | Chart(`chart/data/top10.json`·`market_turn.json`·`sectors.json`)·논리 카드·리포트 카드(`pm.json`) |
| C **변방 자리** | 변방 5건(`gist.fringe` 카드)과 score 낮은 카드를 **직접** 읽고, 주류 판단이 놓친 위험·기회를 찾음 |
- 공통 입력: 소화물·숫자 지도·채점표 `core/fusion/scorecard.json`(있으면)·`core/model/target/today.json`. **어제 판단 성적을 먼저 본다**(`core/brief/editions/<어제 판>.json`의 `brief`와 채점표).
- 모델마다 노출을 **규칙값(rule)에서 출발해 ±10%p 안**에서 낸다. 벗어나는 만큼(dev_pp ≠ 0) 이유와 반증 조건(예측 한 줄 → `pid`)을 쓴다. 형제 범위(`sib`) 밖이면 이유를 한 줄 더.
- 07:50까지 `core/brief/draft/<판>/r1-<A|B|C>.md`.

## 2. 의장이 합침 (07:50~08:05)
- 세 메모를 읽고 `core/brief/hold/<판>/brief.json`(계약 5절: `regime{name,pctile,why}`·`exposure{Keel,Alpha,Spinnaker:{rule,sib,brief,dev_pp,why,pid}}`·`todo`(있을 때만)·`seats`·`by:"의장"`·`fallback:false`·`preds`)을 **08:05까지** 푸시.
- 갈리면 의장이 판정하고 `why`에 이유를 남긴다. `rule`·`sib`는 `today.json`에서 그대로 옮긴다(손으로 바꾸지 않음). `dev_pp = brief − rule`, |dev_pp| ≤ 10.
- 편집장 `meaning.json`을 `hold/<판>/front.json`의 `front.meaning`·`summary`·`front.preds`에 넣는다(front.json이 아직 없으면 `meaning.json`을 그대로 두면 lock.py가 합침).
- 검사: `python3 core/brief/predict.py check core/brief/hold/<판>/brief.json --write --fetch` · `python3 core/brief/numfill.py bare core/brief/hold/<판>/brief.json`.

## 3. 고침 (08:05~08:18)
- 서버 `brief-precheck`가 08:05·08:12에 `core/brief/check/<판>-<HHMM>.json`을 쓴다(숫자·형식·금지어·빠짐·축 밖·±10%p·예측). `git pull`해서 '고칠 것'을 08:18까지 고친다.
- **08:20에 서버가 잠근다(`locked/<판>.json`) — 그 뒤엔 hold에 쓰지 않는다.** 잠금 뒤 고칠 것은 `lock.py --revise`(수정판, 본부 몫).

## 4. 대체 순서 (15절 — 휴간 없음, 08:30 지킴)
1. 08:10까지 `brief.json`이 없으면 **편집장 대체**: 규칙값 그대로(`brief=rule`, `dev_pp=0`)·국면 한 줄·이유 한 단락을 편집장이 써서 `by:"편집장 대체"`, `fallback:true`.
2. 그래도 08:20에 없으면 lock.py가 **규칙값 숫자만** 넣고 `by:"규칙값"`, `judgment_missing:true` — 문장 칸은 빈 채(코드는 문장을 쓰지 않는다, 화면은 '판단 빠짐'만 표시).
3. Front `meaning`이 없으면 빈 칸(화면 숨김). 핫이슈는 쓴 만큼만.

## 5. 지키기
- 행동 조언(비중·늘림·줄임)은 **Brief에만**. 확신 80 미만은 '확신 N'으로 밝힌다. 모의 모델 기준임을 `why`에 밝힌다.
- 보유·계좌는 묻지도 쓰지도 않는다(보유 잠금 칸은 열쇠를 받은 뒤 별도 사슬 — 지금은 `lock:false`).
- 숫자는 `⟦…⟧` 토큰. 코드는 문장을 쓰지 않는다. 화면 안내 문구를 파일에 넣지 않는다.

## 6. 시험 모드
- 축소: 편집장 + 분석가 1(B) + 의장. 쓰는 곳 `core/brief/rehearsal/<판>/draft/`·`rehearsal/<판>/brief.json`(그리고 `rehearsal/<판>/front.json`의 `meaning`). `hold/`·`outcomes.jsonl`은 건드리지 않는다.
- 편집장 대체 길도 한 번 시험할 때는 의장 단계를 건너뛰고 `by:"편집장 대체"`로 쓴다. runlog 작업 이름 `판단-시험`.

## 7. 끝 (runlog — 첫 회부터 의무)
```
python3 core/tools/runlog.py add brief 판단 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …     # 편집장·분석가마다
python3 core/tools/runlog.py run brief 판단 --start HH:MM --end HH:MM --note "by=<의장|편집장 대체>"
# core/fusion/subjects/invest.md '최근 발견'에 한 줄(오늘 판단에서 새로 안 것)
git add core/ops/run_log.jsonl core/brief/hold core/brief/draft core/fusion/subjects/invest.md && git commit -m "브리프 <판> 판단·1면" && git pull --rebase -q && git push -q
```
