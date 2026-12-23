# 토스증권 자료 `core/toss/` — 한 곳에서 받고, 앱은 읽기만

**2026-11-29 선생님 결정**("토스증권 api야. 너가 말하는 방식으로 가자"): 토스증권 Open API 키는 **아마존 서버 한 곳**에만 두고, 서버 수집기 하나가 정해진 시각에 받아 나눠 준다. **앱은 토스에 직접 가지 않는다.** 주문 O-hq-토스.

왜 한 곳인가
- 토스는 **클라이언트당 유효한 토큰이 1개**다. 앱 둘이 각자 토큰을 받으면 나중 것이 앞 것을 바로 끊는다 → 앱마다 연결하면 서로 끊는다.
- 허용 IP를 등록해야 부를 수 있다. 서버 고정 IP(3.34.169.45) 하나만 등록되어 있으므로 클라우드(Claude 예약)·선생님 컴퓨터에서는 403이 난다.
- 같은 시세를 앱마다 받지 않는다(통합 계획 "원천은 한 번만 부른다" — PLAN.md 1절).

## 1. 무엇을 언제 받나 (서버 작업표 `core/runner/jobs.json`의 `toss-*`, 시각은 KST)
| 작업 | 시각 | 받는 것 → 파일(`<종류>.json`) |
|---|---|---|
| toss-master | 매일 05:20 | 종목 마스터 `master_kospi`·`master_kosdaq`·`master_nyse`·`master_nasdaq`·`master_amex`, 장 캘린더 `calendar`(KR·US), 일요일엔 `sectors`(토스 섹터 목록) |
| **toss-us-close** | 화~토 **06:07 첫 판 → 06:20 확정 판**(07:05 예비) | 미국 유니버스 약 590종목(Picker 유니버스·모델 포트 ETF·시장 ETF): `us_daily`(수정주가 일봉 최근 5개 — **종가는 이것**), `us_prices`(마감 직후 현재가 — 애프터마켓이 섞일 수 있음), `us_rank`(시장 거래대금·급등·급락·**토스 고객 거래대금** 상위 100, 섹터 랭킹 — 토요일엔 1주도), `fx`(원/달러), `calendar_us` |
| **웹소켓 실시간(O-hq-토스실시간, 12/2)** | 미국 정규장 상주(개장 5분 전~마감 20분 뒤 연결, 정규장 체결만 기록) | systemd `seoks-toss-stream` = `core/toss/stream.py` — 연결 **1개**(계정 한도 2개 중 하나는 예비), 구독 **100종목**(연결당 한도 — 시장 ETF·모델 ETF·규칙 모델 보유·시총 상위 100 순, 나머지는 아래 REST·풀 그대로), 텍스트 PING 60초, 끊기면 지수 백오프, 토큰은 toss.py 파일 재사용(만료 5분 전·`auth-revoked`면 새로) → 서버 `share/toss/live/quotes.json`(2초마다, `{"at","source":"toss-ws","q":{종목:{"p","t"}}}`)·`status.json`. 읽기는 `prices.get_quote`·`read.live_map()`·Picker `toss_check.live`가 3분 안 값을 먼저. 그림자: 1분마다 REST `us_live`와 차이 → 서버 `state/toss/shadow_ws.jsonl`, 08:50 허브 `core/toss/shadow_ws.jsonl` 하루 한 줄 → 12/4 판단(0.3% 안 95%↑면 toss-us-live를 예비로). 감시 `toss-stream-watch`(5분, 3번 연달아 묵으면 hq 편지)·확인 `toss-stream-report`(23:40·08:50 → `core/toss/live_check.json`). 다시 켜기는 systemd WatchdogSec 180초·Restart=always, 허브 코드가 바뀌면 스스로 끝나고 새 코드로. 설치 root 한 번 `sudo bash /srv/seoks/hub/core/toss/stream_install.sh`. 문서 원본 원장 `snap/toss/docs/2026-12-02/`(asyncapi.json) |
| **훑기(12/23 석스님 "최대한 땡겨")** | 미국·국내 정규장 | 같은 데몬 안의 스레드 `core/toss/sweep.py` — 현재가 조회(한 번에 200종목)로 웹소켓 밖 미국 약 530·국내 약 1,360종목을 화면이 보고 있으면 4초, 아니면 30초마다 → 서버 `share/toss/live/sweep.json` `{"at","q":{야후 기호:[가격, 체결 초]}}`. 읽는 곳은 화면 창구 `picker_api /quote` 하나(화면이 보는 종목은 `state/picker/want.json`). **표시용 — 매수·매도 판단·트리거·점수는 읽지 않는다(확정 종가).** 시험 `python3 core/toss/test_live_quotes.py`, 재기 `core/runner/kick/toss-live-probe.txt` → `core/toss/live_probe.json` |
| toss-us-live | 미국 장중 :00·:30 | `us_live`(현재가·환율) — **서버 공유 폴더에만**(커밋 안 함) |
| toss-kr-close | 월~금 15:45(16:20 예비) | `kr_index`(코스피·코스닥·국채 2·3·5·10·20·30년 지금 값과 일봉), `kr_rank`(국내 랭킹·섹터 랭킹, 금요일엔 1주도), `fx` — 국내 장 없는 날 건너뜀 |
| toss-kr-flow | 월~금 18:30·20:40 | `kr_flow`(코스피·코스닥 투자자별 매수·매도 대금 최근 5일 — 개인·외국인·기관 세부, 투자자별 순매수·순매도 상위) |

- 국내 예비(12/23): 토스가 두 번 잇따라 실패하거나 국내 값이 2분 넘게 멈추면 한투(core/kis, 30종목씩)로 받고, 토스가 살아나면 돌아온다. 상태 sweep.json의 st.src(toss·kis)·kis_err. 데몬은 Restart=always와 부팅 때 시작(enable), 코드가 바뀌면 스스로 다시 켜진다.

미국 거래일 기준: `us_*`의 `date`는 **미국 거래일**(예: 12/1 화 아침 판 = 11/30 월 미국장). 국내 `kr_*`의 `date`는 그날 국내 날짜.

## 2. 어디서 읽나
| 누가 | 어디 | 어떻게 |
|---|---|---|
| 서버 작업(풍향계·Picker·Stock·TOP100·Bridge 엔진·Paper 수집) | 서버 공유 폴더 `$RUNNER_ROOT/share/toss/latest/<종류>.json` | `read.py`(아래) — 같은 서버라 바로, 가장 새것 |
| Claude 예약·클라우드 세션(편집국·총평·검증실…) | 비공개 원장 `seoks-ledger` `snap/toss/latest/<종류>.json`(날짜별은 `snap/toss/<날짜>/`) | 원장이 붙은 세션은 그 파일을 읽거나 `TOSS_LEDGER=<원장 폴더> python3 core/toss/read.py us_daily`, 안 붙었으면 `GITHUB_TOKEN`으로 `read.py`가 API로 읽음 |

```python
import os, sys; sys.path.insert(0, os.path.join(os.environ.get('RUNNER_HUB', '.'), 'core/toss'))
from read import load, close_map, price_map
closes = close_map('us_daily')        # {'AAPL': {'d': '2026-11-30', 'c': 278.1}, …} — 없거나 20시간 넘게 묵었으면 {}
live = price_map('us_live', max_age_h=1)
doc = load('us_rank', max_age_h=20)   # 파일 전체 — {"source","kind","asof_kst","date","n","failed","data"}
```
- **없으면 원래 원천으로**: `load`가 None이면(키 없음·실패·묵음) 앱은 지금까지 쓰던 원천(야후·Finviz·네이버)을 그대로 쓴다. 토스 때문에 발행이 멈추면 안 된다.
- 묵음 판단은 `asof_kst`(받은 시각)와 `date`(거래일)를 함께 본다. 못 받은 종목은 `failed`에.
- 모든 숫자는 문자열로 온다(토스 원형) — `read.py`의 `close_map`·`price_map`은 float로 바꿔 준다.

## 3. 규칙
1. **토스를 직접 부르지 않는다.** 키를 묻지도, 다른 곳에 두지도 않는다. 필요한 자료가 없으면 지휘 본부에 편지(`core/signal/hq/inbox/`, `급함: 다음 정기`)로 "이 종류를 이 시각까지" 부탁한다.
2. **조회만.** 수집기(`toss.py`)는 주문·정정·취소·조건주문·매수가능금액 주소를 코드에서 막는다. 계좌·보유·거래내역도 기본으로 막혀 있다(선생님이 따로 정하면 비공개 원장에만).
3. **교차 확인 원천으로 먼저.** 첫 달은 토스를 야후의 대신이 아니라 **두 번째 원천**으로 쓴다: 같은 종가가 0.5% 넘게 다르면 기록하고(앱 자기 로그), 야후가 실패한 종목만 토스 값으로 채운다. 한 달 기록을 보고 주 원천을 바꿀지 정한다(core/decisions에 남김).
4. **공개 화면에는 계산한 결과만.** 토스 원자료 파일을 공개 저장소·화면에 통째로 다시 올리지 않는다(원자료는 비공개 원장에). 글·표에 쓸 때 출처는 "토스증권".
5. 더 받고 싶은 미국 종목은 지휘 본부가 `core/toss/extra_us.txt`(한 줄에 하나, `#` 뒤는 메모)에 더한다. 지금 유니버스는 `chart/db/universe.json` + `core/model/universe.json`의 ETF + 시장 ETF 25개.

## 4. 앱별로 쓰는 곳과 시각 (권장 — 각 앱이 자기 코드·지침에 넣는다)
| 앱 | 읽을 때 | 쓰는 종류 | 쓰임 |
|---|---|---|---|
| 증시 풍향계(seoks) | 06:20·06:35 keys-work 회차(발간 06:30) | `fx`, `us_rank`(급등·급락 수 — 폭 보조), `kr_index`(코스피·국채), `kr_flow`(외국인 순매수) | 원/달러 교차 확인, 한국 쪽 위험 심리 보조 지표(새 팩터는 그림자부터 — 가중치 규칙대로) |
| Seok's Picker(검증실) | chart-daily 06:35 · chart-live :02·:32 | `us_daily`, `us_live` | 야후 종가 교차 확인·실패 종목 보충, 장중 값 보충 |
| Seok's Stock | stock-data 06:40 | `us_daily`, `master_*` | 미국 종가 보충, 국내·미국 종목 목록(상장·폐지) 확인 |
| TOP100 | top100-daily 06:52 · top100-quotes :02·:32 | `us_daily`, `us_live` | 종가·장중 시세 보충(야후 막힘 대비) |
| Seok's Paper(편집국) | 마감 06:45 전(06:20 확정 판 뒤), 주간지 토 07:30 | `us_rank`(**토스 고객 거래대금 상위 = 서학개미 관심 종목** → 센티먼트 지면), 급등·급락, 섹터 랭킹, `kr_index`·`kr_rank`·`kr_flow`(국내 칸), `fx` · 주간지는 토요일 1주 랭킹 | 숫자는 파일 값 그대로(원문에 없는 숫자 금지 규칙 유지) |
| Seok's Bridge | 총평 06:43 · 엔진 07:25 | `us_daily`(엔진 평가 교차 확인), `us_rank`·`kr_flow`(총평 재료), `fx`(원화 환산) | 모델 포트 매매 판단 근거로 쓸 때는 링크 대신 "토스증권 ○○ 순위" 문장 |
| 지휘 본부 | 언제든 | `_meta.json`(종류별 받은 시각·개수·실패) | 신선도 감시(core/fresh)에 토스 줄 추가 예정 |

## 5. 설치·운영 (지휘 본부)
- 비밀값: 서버 터미널 `sudo seoks-secret TOSS_CLIENT_ID` · `sudo seoks-secret TOSS_CLIENT_SECRET`(선생님이 직접). 허용 IP에 3.34.169.45.
- 시험: 서버 `seoks-runner --run toss-master` 뒤 `python3 /srv/seoks/hub/core/toss/read.py calendar fx` — 날짜·개수가 나오면 됨.
- 토큰 파일 `/srv/seoks/state/toss/token.json`(600, seoks). 지우면 다음 호출 때 새로 받는다(앞 토큰은 토스 쪽에서 끊김 — 수집기 말고는 쓰는 곳이 없으니 괜찮음).
- 호출 수는 원장 `data/ops/api_log.jsonl`(api `tossinvest`, 그룹별)에 — 주간 보고가 읽음. 무료.
- 한도(2026-11 문서): 시세 초당 15·일봉 초당 20·랭킹 5·종목 마스터 1 … 수집기는 그보다 15% 느리게 부르고 429면 쉬었다 다시.
- 모의 시험(키 없이): 가짜 서버를 띄우고 `TOSS_BASE=http://127.0.0.1:<포트> TOSS_CLIENT_ID=x TOSS_CLIENT_SECRET=y python3 collect.py us-close --share /tmp/sh --state /tmp/st --hub ../..` (11/29 591종목 51초·793회).
