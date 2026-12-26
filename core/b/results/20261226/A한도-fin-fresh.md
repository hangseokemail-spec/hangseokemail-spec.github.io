# 금융: 데이터 신선도 오전 확인 (12/26, 듀엣 A)

- 본 때: 11:10~11:25 KST. 12/25 휴장이라 기대 종가는 12/24.
- **앱 종가**: 10:41 서버 점검에서 열 곳 모두 12/24 종가(core/ops/app_fresh.json).
- **순환 점검**: 07:48 회차는 작업표에 없음(칸은 06:48, 09:48). 06:49에 빈 곳 103, 09:48 칸은 10:48에 돌아 97.
- **45분 넘게 늦은 정시 칸 27개**(06:00~11:00 칸, 10:25까지 기록): chart-live 06:02→09:31, kiwoom-us 06:20→09:32, feed-sec 06:42→09:44, macro-tga-daily 06:40→09:36, seokonomy-pool 07:00→09:43, kr-fin 07:20→09:37, egzion-pickle 07:55→10:05, alpaca-daily 07:52→09:48, kis-kr-funds 07:15→08:55, ta-build 07:55→09:30, earnings-collect 07:40→09:10, freeze 08:40→10:06, wealth-daily 07:30→08:37, wealth-ma-levels 07:50→08:49 등. 모두 끝에는 성공했음.
- **지목된 작업**: wealth-score 07:34(뒤잇기로 제때), wealth-triggers 08:19·11:09, wealth-perf 06:47·07:51(집 PC, 제때). radar-sync라는 작업은 지금 작업표에 없음(radar-rebuild 06:37, 10:58 빌드 올라감).
- **made 날짜**: wealth/cal.json 12/26 07:51, model/summary.json 12/26 07:51, score.json 12/26 07:34.

## 밀림의 원인 (11:23 대기 54, 가장 긴 것 124분)
1. 집 PC가 09:09 뒤로 조용함(마지막 켜짐 기록 09:06). 낮 작업을 서버 혼자 맡음.
2. 10:01~10:18에 여러 세션이 main에 잇달아 올리면서 서버 올리기가 부딪힘. radar-rebuild 15분, finance-map 10분을 쓰고 실패.
3. 10:28~10:50 chart-daily가 허브 공용 사본을 쥠. 차트 섹터 코드를 고쳐 올린 것을 보고 다시 셈한 것.
4. **실행기 버그 하나**: home_first 작업 열하나(macro-eia, tg-getfeed, pb-live, core-decisions 등)는 PC가 꺼져 있어도 30분마다 다시 묻고, 그때마다 되찾은 시각이 새로 적혀 '120분 지나면 맨 앞' 규칙에 닿지 못함. macro-eia는 12/25 21:07부터 6시간 동안 열두 번 되물었음.

## 고침
- 4번: runner.py home_blocked. 시험 `core/runner/test_home_blocked.py`. 올린 커밋과 검토 결과는 서버경보-정리.md.
- 2번 대안: 여러 세션이 함께 일할 때 선점과 결과를 한 커밋으로 묶어 올리기.
- 3번 대안: 차트 계산 코드는 밤에 올리거나, chart-daily에 제 사본을 주기. 아침 핵심 작업이라 이번에는 건드리지 않음.
- jobs.json 우선순위와 시각은 바꾸지 않음(굶음 규칙은 workroom-assign, hk-pickle-pull 둘만).
