# Seoks Call

> **1/2 08:50부터 첫 화면이 바뀌었다**(석스님 08:30 "석스 콜 바로 업로드 해줘").
> - `index.html`: 오늘의 콜, 관심, 상승 확률, 회사 화면. 자료는 `call/list.json`(목록)과 `call/t/<티커>.json.gz`(회사마다 사례와 차트).
> - `chart.html`: 전의 큰 차트와 보조지표 설명. 목록에 없는 지수와 ETF(`#SPY`)는 여기로 저절로 넘어간다.
> - `plan.js`, `plan.css`: 이제 안 쓰는 옛 첫 화면. 되돌릴 때만 쓴다(되돌리기는 이 커밋의 revert 한 번).
> - 화면과 자료를 만드는 코드, 날마다 갱신하는 설계는 비공개 장부 `future/signal/plan/call/`.
> - 관심 탭의 알림 단추는 보내는 길이 생길 때까지 숨겨 두었다.

화면 이름은 `index.html`의 `<title>` 한 곳에서 바꾼다. 회사 주소는 `/tech/#NVDA`처럼 쓴다.

## 화면

* 자료의 action은 모두 홀딩이지만 화면에는 '신호 없음'으로 쓴다. 통과한 규칙이 생기면 매수, 매도, 홀딩을 쓴다. 50일선과 200일선은 종가의 단순평균이다. 주가와 선의 차이가 1% 이내면 걸쳐 있다고 쓴다. 200일선은 20거래일 전과 비교한다.
* 색 띠는 종가가 200일선 위면 빨강, 아래면 파랑이다. 회사 수는 지수 둘과 옛 티커를 빼고 센다. `PSTG`를 찾거나 옛 주소를 열면 `P`로 간다.
* 네모로 지표를 켜고 이름을 눌러 뜻과 최신 값을 본다. 아래 차트는 두 개까지다. 5년 차트의 지표는 매주 마지막 거래일의 일봉 값이다.
* 후보 칸은 숨겼다. `data/signals.json`은 버전, 사용 여부, 기준일과 빈 표를 둔다. 행 순서는 티커, 판단, 조합 이름, 기준일이다. 지금은 화면에서 읽지 않는다.

## 자료

`core/pb/sp500.py`의 명단에 레이더와 기존 회사를 합친다. 일봉은 공동 시세에서 읽는다. 날짜를 공유하고 가격과 거래량은 숫자 배열로 둔다. 서버에서는 묵거나 빠진 종목만 다시 받는다.

`python3 tech/engine.py build --force`로 다시 만든다. `--offline`을 붙이면 외부 요청과 종가 대조를 생략한다. 이때 풀이 비면 앞 자료의 날짜와 가격을 유지한다. 새 지표가 없었다면 공개 일봉으로 채우고 `partial`로 표시한다. 앞선 주봉만으로 일봉 지표를 만들지 않는다.

서버에서는 알파카 통합 종가와 0.3% 넘게 다르면 해당 회사의 앞 자료를 유지한다. 앞 사흘도 같은 비율로 다르면 통과한다. SPY가 다르거나 기준일 자료가 명단의 90%에 못 미치면 갱신을 멈춘다. 대조 기록은 `data/index.json`의 `check`에 둔다.

`engine.py`에서 모든 지표를 계산한다. `d`는 최근 252거래일, `w`는 260주다. 기존 지표는 `i`, 새 지표는 `delta`에 있다. 첫 수는 배율이다. 뒤의 정수를 차례로 더해 배율로 나눈다. 빈 날은 합계를 바꾸지 않는다.

`er`은 실적 발표다. `p`는 지난 여덟 번의 발표일, 처음 반응한 거래일, 그날 시가와 종가가 전날 종가에서 움직인 %다. 발표일은 `core/data/earn_days.json`(SEC 접수 시각), 다음 예정일은 `core/data/earnings_cal*.json`에서 읽는다. 네 번이 안 되는 회사와 6-K를 내는 외국 회사는 그 자리에 미너비니 조건을 그대로 둔다. 이번 주 볼 회사는 `core/data/gap.json`의 `week`를 레이더와 함께 읽는다.

## 시험

* `python3 tech/tests/test_engine.py`로 공식과 공개 예제, 앞뒤 날짜, 종가 대조를 확인한다.
* `python3 tech/tests/test_examples.py Default.csv`로 [추가 예제](https://github.com/facioquo/stock-indicators-python/tree/main/tests)와 [공개 일봉](https://raw.githubusercontent.com/facioquo/stock-indicators-python/main/test_data/quotes/Default.csv)을 대조한다. VWAP은 [분봉](https://raw.githubusercontent.com/facioquo/stock-indicators-python/main/test_data/quotes/Intraday.csv) 첫 두 줄을 쓴다.
* `node tech/tests/test_screen.js`로 차트와 설명을 확인한다. 실제 화면 배치는 `node core/ui/gate/gate.js tech --max 14 --part 1/4`부터 `4/4`까지 따로 본다.
* 스타일이나 스크립트가 바뀌면 `index.html`의 버전도 올린다.

## 사고팔 계획(12/31)
비밀번호 없이(12/31 22:56 석스님) `plan.js`와 `plan.css`가 계획 화면을 먼저 보인다. 첫 화면은 「사」 여섯, 「말아」 여섯 카드와 더 보기, 카드를 누르면 회사 화면(`#MSFT`)이다. 값은 `/api/radar/plan`에서만 오고 서버 작업 tech-watch가 놓는다. 셈과 근거는 비공개 장부 `future/signal/plan/README.md`. 회사별 값과 조건은 이 저장소에 적지 않는다. 내보낼 칸은 `core/radar/plan_pub.py`가 이름으로 고르고, 적지 않은 칸은 나가지 않는다. 자료를 못 받으면 지금까지의 차트가 뜬다. 석스님 말씀이 있을 때까지 검색에는 걸리지 않게 둔다(noindex).
색의 뜻은 하나씩: 초록은 사는 값, 빨강은 번 때, 파랑은 잃은 때, 남색은 팔 때, 회색은 참고.

## 조건으로 고르기(1/1)
`screen.html`, `screen.js`, `screen.css`가 화면이고 `screen.py`가 표 한 장을 만든다. **표, 묶음, 묶음의 지난 성적은 공개 저장소에 두지 않고** 비공개 장부 `future/signal/screen/`의 `table.json`, `sets.json`, `past.json`에 있다. 화면은 거르고 공의 자리만 잡는다. 공 모으기는 `d3.js`(d3-force, d3-hierarchy에서 쓰는 것만 묶음)가 하고, 누른 회사의 1년 주가는 `data/t/<티커>.json`을 읽는다. 표는 서버 작업 `tech-screen`이 주가(`tech-build`)나 재무(`earn-days`)가 바뀐 뒤 다시 만들어 장부에 적고, 잠금 API가 읽는 서버 자료 폴더(`radar-data/tech/`)에 놓는다.
* 재무는 `core/data/fin.json`(보고서, `fin.py`), 발표한 날의 빠른 숫자는 `fin_quick.json`(8-K 보도자료, `fin_quick.py`), 회사가 말한 전망은 `fin_next.json`(`fin_next.py`)이다. 다른 앱도 이 셋을 읽는다. 보고서가 나오면 빠른 숫자를 갈아 끼우고 차이를 `log`에 남긴다.
* 빠른 숫자는 지난해 같은 분기 값이 SEC 값과 맞는 줄만 쓴다. 못 맞추면 비운다. 회사가 말한 값과 우리가 셈한 값(`nx`, `nxd`)은 칸을 나눈다.
* 묶음은 `sets.json`, 그 성적은 `past.json`. 묶음의 조건을 바꾸면 성적도 장부 `future/signal/screen/묶음성적.py`로 다시 센다. 성적이 없으면 세지 못했다고 적힌다.
* 못 찾은 값은 0으로 적지 않고 비운다(`python3 tech/tests/test_zero.py`). 마지막 분기가 155일 넘게 묵은 회사는 재무를 모두 비운다.
* 공매도는 `core/data/short_int.py`가 FINRA API로 받는다. 돈을 받지 않는 쓰임만 되고 출처를 적어야 한다. 화면에 광고나 요금을 붙이면 먼저 뺀다.
* 시험은 `node tech/tests/test_pick.js`. 핀비즈와 견준 표는 장부 `future/signal/screen/핀비즈표.md`.
- **지금은 석스님만 본다**(1/1 17:01 "일단 어느정도 완성될때까지는 나만 보게"). 표는 비밀번호를 연 기기에만 `/api/radar/screen`이 준다. 같은 이름의 파일이 저장소에 다시 생겨도 `.gitignore`와 배포기(`core/tools/deploy_cf.py`의 NOT_SERVED와 GONE)가 막는다. 「지금 사?」에서 들어가는 길은 `index.html`이 연 기기에서만 보인다. 열 때는 이 세 곳을 되돌린다. 모양은 디자인팀 시안 「모이는 지도」다(1/1 17:21 석스님 "모이는 지도로 가자"). 모양과 움직임을 바꿀 때는 디자인팀 시안부터 받는다.
- **이 화면은 후보를 추리는 데까지다.** 사고파는 판단은 회사별 카드에서만 한다(1/1 석스님). 묶음이나 조건만으로 사라, 팔라로 읽히는 말을 쓰지 않는다. 카드가 있는 회사는 `/api/radar/plan`의 `show`만 보고(값을 보여도 되는지는 그 표시 하나로 정한다), 이름 아래에 「카드」를 붙인다. 없는 회사에는 아무것도 적지 않고 「카드 있는 곳만」으로 거른다.
- **새로 든 곳**: 바로 앞 거래일에는 묶음에 안 들었다가 오늘 든 회사. 표의 `new`가 화면에 나가고, `day`에는 오늘과 앞날의 명단이 들어 있어 다음 날 견줄 때 쓴다(지우면 하루 쉰다). 자료가 채워져 든 회사는 뺀다.
