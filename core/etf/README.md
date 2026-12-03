# core/etf — Active ETF 판 (Seok's Bridge 'Active ETF' 탭)

2026-11-30 선생님 결정: Street MP(증권사 모델 포트, 꾸준히 모을 곳이 부족) 자리에 **국내 상장 액티브 ETF의 미국 주식 보유**를 매일 보여 준다.
"비중은 뭘 많이 가지고 있는지, 오늘 하루 뭘 사고 뭘 팔았는지, 공통적으로 많이 들고 있는게 뭔지 … 하우스 별로 … 각 Etf별로 … 수익률 … 공통 top10 … 시장을 이긴(S&P·나스닥 중 선택) 상품들만 모아서 어떤걸 들고 있는지"

- 만드는 곳: 서버 작업 `etf-board`(평일 20:45, 예비 화~토 03:50) — `board.py`
- 입력: `etf-us-changes`(평일 20:10)가 채우는 원장 `snap/etf/us_hold/state.json`(ETF 52개, 운용사 12곳, 종목별 수량·비중)
- 수익률: 토스증권 일봉(core/toss), 기준은 같은 원화 ETF — TIGER 미국S&P500(360750)·TIGER 미국나스닥100(133690). 1주·1·3·6개월·200거래일
- 샀다/팔았다: ETF마다 바로 앞 보유일 대비 **수량** ±2% (비중은 주가 따라 변해서), 새로 담음·뺌 따로. 지난 보유는 원장 `snap/etf/board_hist/<보유일>.json`
- 결과: `core/etf/board.json`(공개 — 운용사가 매일 공개하는 보유와 우리 계산만) → desk `#etf` 탭, Brief의 'Active ETF' 칸
- 화면에서 고르는 것(브라우저 계산): 기준(S&P500/나스닥100) · 기간 · 운용사 · ETF

## 원천 한 장 (O-etf-새원천정리, 2026-12-03 — 판은 원천을 직접 부르지 않고 아래 파일만 읽는다)
| 칸 | 원천 | 만드는 곳(서버 작업·시각) | 판이 읽는 파일 | 지위 |
|---|---|---|---|---|
| 그날 보유(52~53개) | 운용사 홈페이지 PDF(TIME·ACE·KODEX·KoAct·TIGER·KIWOOM·SOL·HANARO·PLUS·에셋플러스·마이티), 없거나 실패하면 WiseReport(하루 늦음) | `etf-us-changes` 평일 20:10, 예비 21:40·03:30(`--if-late`) | 원장 `snap/etf/us_hold/state.json` | 주 원천 |
| RISE 2개 그날 보유 | 집 컴퓨터 내장 브라우저 → kbam API(서버 IP 시간 초과라) | 컴퓨터 예약(전략실이 만듦 — 12/3 21시 기준 아직 파일 없음) → 원장 `snap/etf/home/RISE-<YYYYMMDD>.json` | `us_changes.py`가 홈페이지 실패 때 이 파일을 src=site로 | 보충 |
| 괴리율·NAV·추적오차 | 키움 REST ka40003(조회 전용, 토큰·ka40003 두 주소만 허용) | `etf-kiwoom-nav` 평일 16:25, 예비 18:05 | `core/etf/nav.json`(상태 `nav_status.json`) | 주 원천 |
| 설정·환매 어림(최근 5일 유입) | 공공데이터 금융위원회_증권상품시세(T+1, 상장좌수·순자산) | `etf-krx-daily` 평일 14:10, 예비 17:10 — 키 등록 대기(`dg-key-retry`가 매일 다시 시험) | `core/data/krx_etf/flows.json` → board.json `etfs[].fund` | 그림자(키 통하면) |
| 수익률·YTD | 토스증권 일봉(core/toss 서버 토큰 공유, 300봉) · 기준 TIGER 미국S&P500·나스닥100 | `etf-board` 안에서 | board.json `etfs[].ret` | 주 원천 |
- 키 값은 어디에도 쓰지 않는다. 키움·알파카·토스는 조회만. 새 원천은 `core/data/README.md` ①~⑦ 순서로 풀에 먼저 넣고 이 표에 한 줄.
