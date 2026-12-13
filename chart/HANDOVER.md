# 차트 칸 기술적 분석 업그레이드(검증된 보조 신호) 인수 카드 — 마지막 갱신 2026-12-14 06:00 (계정 B)

## 한 줄
트레이딩뷰 에디터 픽 지표를 우리 자료로 검증해 차트에 올리는 '한 길'(xsig)을 만들었다. 첫 회차 공식 채택 0 · 그림자 2 · 기각 12, 매달 자동 회차 구조와 화면(Picker·TOP10·브리프 Chart 공용)까지 올림.

## 지금 상태
- 12/13 밤 변곡점(매수·매도 시점) 회차 반영: 33개 통과 0 → 차트 표시 0, 그림자 `panic_rebound_loser`(화면 0, chart-daily가 data/xsig/log에 매일 기록), 새 가설 `hold_warning`(사전 등록, 화면 0). 검증 현황 팝업에 '변곡점 신호 검증' 단락·33행 표(세 화면 공용). 정리 chart/TURNPTS.md, 협의 core/council/2026-12-13-turnpts/. 아스트라 구현 검증 조건부 통과 → 지적 6개 고침(034c645). 전략실 보고 core/signal/hq/inbox/20261213-2312-brief-chart-변곡점검증-보고.md.
- 12/14 새벽 변곡점 '참고(검증 미달)' 표시 구현(석스님 A 선택, 합의안 core/council/2026-12-13-turnpts/ref_final.md): 사후 기준 통과 5개를 속 빈 무채색 ◇ 분할매수 참고(panic_rebound_loser)·□ 매수 보류 참고(hold_warning 구성 넷)로 20거래일 — 종목 머리 칩·차트 표식·TOP10/목록 축소 도형·범례·팝업·검증 현황 '참고 표시' 단락, 시장 꼭지·바닥 칸 아래 '시장 한 줄'. 매일 계산 tools/xref.py(engine `_ref_attach`, 약 7초·+13MB), 끄기 등록부 `ref_display`. 정리 chart/TURNPTS.md 14절. 다음: GPT 아스트라 구현 검증.
- 주소: seoks.app/brief/#chart(브리프 Chart 탭), seoks.app/chart/view.html#<티커>. 지금 화면엔 '검증 현황' 단추·팝업만(꼬리표 0개 — 그림자는 숨김).
- 마지막으로 한 일: 백테스트 3단계·Claude·GPT·Fable 협의(core/council/2026-12-13-chart-ta/), 등록부·xsig.py(chart-daily 안)·xsig.js(세 화면 공용, PC·모바일 스크린샷 확인)·xsig_gate.py·xsig_track.py, 문서 chart/XSIG.md·MONTHLY.md 2-4·CLAUDE.md·WIKI 한 줄. 커밋 5879f7f, 4662eda.
- 하다 만 일: 서버 작업 `chart-xsig-monthly` 추가를 전략실에 요청(core/signal/hq/inbox/20261213-1758-…). 답은 core/signal/brief-chart/inbox/.
- 알려진 문제: GPT 좌석이 서버 샌드박스에서 저장소 파일을 못 읽음 → 다음 회차 전 경로 열기 또는 의뢰문에 표 첨부. 생존 편향(과거 구성 종목 자료 없음).

## 이어받는 법
1. 허브 저장소를 붙이고 chart/CLAUDE.md → chart/XSIG.md → 이 파일 순서로 읽는다.
2. 본부 편지: core/signal/brief-chart/inbox/(+done/).
3. 바로 다음 할 일: 아스트라 참고 표시 검증 결과 반영. 12/15(화) chart-daily 출력의 '참고 표시: N 종목' 줄과 data/t `ref`·index `rf` 칸 확인(없으면 '참고 표시 계산 실패' 줄). 12/15(화) chart-daily 뒤 chart/data/xsig/log/ 첫 기록과 data/t 파일의 xsig 칸이 생겼는지 확인(로그에 `mkt.panic_rebound_loser` 칸이 있는지도 — 없으면 출력의 '변곡점 그림자 계산 실패' 줄). 2027-01-02 월간에서 MONTHLY.md 2-4 첫 자동 회차.

## 자원 (이름만)
- 서버: chart-daily(기존), chart-xsig-monthly(전략실이 매달 3일 00:30 KST로 등록, 1.0GB). 키 없음.
- GPT: core/agents/tasks/req/(model gpt-6.3-astra).
- 일회성 계산: core/heavy allow.json의 tvpicks·tvpicks_robust·turnpts_buy/sell·turnpts2_buy/sell·turnpts_mkt·turnpts_case(정기 반복 금지). req 여러 장은 한 커밋에(따로 푸시하면 실행기가 겹쳐 결과 충돌).

## 계정 B에만 있는 것
- 예약·루틴: 없음(월간은 계정 A의 Picker 월간 예약 안의 2-4단계).
- 프로젝트 메모: 프로젝트 메모리 ta-upgrade.md(위치·결정 요약 — 내용은 이 파일과 XSIG.md에 다 있음).

## 지난 기록
- 2026-12-13 첫 회차 완료·화면·월간 구조 반영.
- 2026-12-13 밤 변곡점 회차(33개, 표시 0·그림자 1·hold_warning 사전 등록) 등록부·팝업·매일 그림자 기록·TURNPTS.md 반영.
- 2026-12-14 새벽 변곡점 참고(검증 미달) 표시 구현(TURNPTS.md 14절).
