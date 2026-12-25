# core/etf — Active ETF 판 (Seok's Bridge 'Active ETF' 탭)

> **기본 모토(12/23 석스님)**: 판단하거나 고르거나 의견을 쓰기 전에 `core/future/MOTTO.md`를 읽는다. 운용사들이 새로 담기 시작한 기업은 변화의 흔적으로 볼 수 있다. 집계는 코드가 하므로 모토로 바뀌지 않는다.

2026-11-30 선생님 결정: Street MP(증권사 모델 포트, 꾸준히 모을 곳이 부족) 자리에 **국내 상장 액티브 ETF의 미국 주식 보유**를 매일 보여 준다.
"비중은 뭘 많이 가지고 있는지, 오늘 하루 뭘 사고 뭘 팔았는지, 공통적으로 많이 들고 있는게 뭔지 … 하우스 별로 … 각 Etf별로 … 수익률 … 공통 top10 … 시장을 이긴(S&P·나스닥 중 선택) 상품들만 모아서 어떤걸 들고 있는지"

- 만드는 곳: 서버 작업 `etf-board`(평일 20:45, 예비 화~토 03:50) — `board.py`
- 입력: `etf-us-changes`(평일 20:10)가 채우는 원장 `snap/etf/us_hold/state.json`(ETF 52개, 운용사 12곳, 종목별 수량·비중)
- 수익률: 토스증권 일봉(core/toss), 기준은 같은 원화 ETF — TIGER 미국S&P500(360750)·TIGER 미국나스닥100(133690). 1주·1·3·6개월·200거래일
- 샀다/팔았다: ETF마다 바로 앞 보유일 대비 **수량** ±2% (비중은 주가 따라 변해서), 새로 담음·뺌 따로. **12/17부터 설정·환매 몫을 뺀다** — 그 ETF 공통 보유 수량 변화의 중앙값(돈이 들고 나서 다 같이 늘고 준 몫, `chg.scale` %)을 빼고 ±2% 넘게 다른 종목만 매니저 매매로 센다(행 끝 칸 = 뺀 뒤 %). 12/2~12/16 표시분 2,252건 중 약 39%가 이런 같이 움직임이었다(근거 claude.ai 프로젝트 문서 「액티브ETF-변경정보-백테스트-1판-2026-12-17」). 지난 보유는 원장 `snap/etf/board_hist/<보유일>.json`
- 결과: `core/etf/board.json`(공개 — 운용사가 매일 공개하는 보유와 우리 계산만) → desk `#etf` 탭, Brief의 'Active ETF' 칸
- 화면에서 고르는 것(브라우저 계산): 기준(S&P500/나스닥100) · 기간 · 운용사 · ETF

## 원천 한 장 (O-etf-새원천정리, 2026-12-03 — 판은 원천을 직접 부르지 않고 아래 파일만 읽는다)
| 칸 | 원천 | 만드는 곳(서버 작업·시각) | 판이 읽는 파일 | 지위 |
|---|---|---|---|---|
| 그날 보유(52~53개) | 운용사 홈페이지 PDF(TIME·ACE·KODEX·KoAct·TIGER·KIWOOM·SOL·HANARO·PLUS·에셋플러스·마이티), 없거나 실패하면 WiseReport(하루 늦음) | `etf-us-changes` 평일 20:10, 예비 21:40·03:30(`--if-late`) | 원장 `snap/etf/us_hold/state.json` | 주 원천 |
| RISE 2개 그날 보유 | 집 컴퓨터 내장 브라우저 → kbam API(서버 IP 시간 초과라) | 컴퓨터 예약(월~토 08:10·19:10, 첫 파일 2026-12-03) → 원장 `snap/etf/home/RISE-<YYYYMMDD>.json` | `us_changes.py`가 홈페이지 실패 때 이 파일을 src=site로(**`etfs[코드].days[YYYYMMDD]`만 읽음** — 12/21 고침 전엔 집 파일이 `rows`뿐이라 12/3부터 한 번도 못 읽고 WiseReport로 갔다. 이제 `home_days.py`가 `days`를 붙임: rise_relay·etf-gem-fill이 돌 때마다 폴더 전체). 제미나이 빈칸 채움(RISE·HANARO, `gem_fill.py` 07:35)도 같은 집 파일로. 원장에 못 쓴 날은 예약이 드라이브 `AI/원장 보관/ETF-RISE-중계/`에 올리고 서버 `rise-relay`(09:40·13:05·20:35, 12/19)가 원장으로 옮김 | 보충 |
| 괴리율·NAV·추적오차 | 키움 REST ka40003(조회 전용, 토큰·ka40003 두 주소만 허용) | `etf-kiwoom-nav` 평일 16:25, 예비 18:05 | `core/etf/nav.json`(상태 `nav_status.json`) | 주 원천 |
| 설정·환매 어림(최근 5일 유입) | 공공데이터 금융위원회_증권상품시세(T+1, 상장좌수·순자산) | `etf-krx-daily` 평일 14:10, 예비 17:10 — 키 등록 대기(`dg-key-retry`가 매일 다시 시험) | `core/data/krx_etf/flows.json` → board.json `etfs[].fund` | 그림자(키 통하면) |
| 수익률·YTD | 토스증권 일봉(core/toss 서버 토큰 공유, 300봉) · 기준 TIGER 미국S&P500·나스닥100 | `etf-board` 안에서 | board.json `etfs[].ret` | 주 원천 |
- 키 값은 어디에도 쓰지 않는다. 키움·알파카·토스는 조회만. 새 원천은 `core/data/README.md` ①~⑦ 순서로 풀에 먼저 넣고 이 표에 한 줄.

## 새로 상장한 액티브 ETF (O-etf-신규편입, 2026-12-08 선생님 "새로 나오면 그것도 바로 편입하여 분석할 수 있는 시스템 필요")
- 범위는 원래 날마다 네이버 ETF 전체 목록에서 다시 고른다 — 규칙(액티브·주식형·미국 관련, 커버드콜·재간접 제외)에 맞는 새 ETF는 그날 20:10 수집에 저절로 들어간다.
- 보이게 하는 장부: etf-tracker `pipeline/newcomers.py` → 원장 `snap/etf/universe/seen.json`(코드마다 처음 본 날·상태·까닭·원천). 첫 실행 때 있던 175개는 `seed`(신규 아님).
- 원천 자동 찾기: TIGER(ISIN)·KIWOOM·SOL(검색)·KoAct(삼성액티브 목록)·**ACE(펀드 목록 API, 12/8 더함)**는 대응표 없이 그날 보유. 나머지 집(KODEX·TIME·RISE·PLUS·HANARO·에셋플러스·마이티·처음 보는 운용사)의 신규는 우선 WiseReport(하루 늦음)로 들어가고, board.py가 hq 편지 `core/signal/hq/inbox/<시각>-etf-새ETF원천-<코드>.md`를 코드마다 한 번 → 실행기가 `registry.py`에 한 줄.
- 판: board.json `etfs[].new`(`first`·`days`)와 `newcomers`(상태·까닭, 편입이면 상위 5·공통 TOP30과 겹친 수·다른 ETF엔 없는 종목·가장 닮은 ETF와 겹친 비중). 신규의 첫 보유는 비교할 앞날이 없으니 n/N에서 빠진 것으로 세지 않는다. 화면은 브리프 `#models/etf` '새로 들어온 ETF' 칸·목록 [NEW].
