# 차트 칸 기술적 분석 업그레이드(검증된 보조 신호) 인수 카드 — 마지막 갱신 2026-12-14 07:10 (계정 B)

## 한 줄
트레이딩뷰 에디터 픽 지표를 우리 자료로 검증해 차트에 올리는 '한 길'(xsig)을 만들었다. 첫 회차 공식 채택 0 · 그림자 2 · 기각 12, 매달 자동 회차 구조와 화면(Picker·TOP10·브리프 Chart 공용)까지 올림.

## 지금 상태
- 12/13 밤 변곡점(매수·매도 시점) 회차 반영: 33개 통과 0 → 차트 표시 0, 그림자 `panic_rebound_loser`(화면 0, chart-daily가 data/xsig/log에 매일 기록), 새 가설 `hold_warning`(사전 등록, 화면 0). 검증 현황 팝업에 '변곡점 신호 검증' 단락·33행 표(세 화면 공용). 정리 chart/TURNPTS.md, 협의 core/council/2026-12-13-turnpts/. 아스트라 구현 검증 조건부 통과 → 지적 6개 고침(034c645). 전략실 보고 core/signal/hq/inbox/20261213-2312-brief-chart-변곡점검증-보고.md.
- 12/14 새벽 변곡점 '참고(검증 미달)' 표시 구현(석스님 A 선택, 합의안 core/council/2026-12-13-turnpts/ref_final.md): 사후 기준 통과 5개를 속 빈 무채색 ◇ 분할매수 참고(panic_rebound_loser)·□ 매수 보류 참고(hold_warning 구성 넷)로 20거래일 — 종목 머리 칩·차트 표식·TOP10/목록 축소 도형·범례·팝업·검증 현황 '참고 표시' 단락, 시장 꼭지·바닥 칸 아래 '시장 한 줄'. 매일 계산 tools/xref.py(engine `_ref_attach`, 약 7초·+13MB), 끄기 등록부 `ref_display`. 정리 chart/TURNPTS.md 14절. 아스트라 검증 조건부 통과 → must_fix 6개 고침 + 켬·끔 회귀 검사 ref_onoff(ec56e7f).
- 12/14 아침 엘더 임펄스(주봉) 3차 사전 등록·시험(prereg3, result_elder*.json): 관문 0/4, 빨강 주 건너뛰기 9개 중 7개 손해 → 쓰지 않음, N 114(TURNPTS.md 15절).
- 12/14 아침 '평소 매매 기준'(언제 사고 언제 파나): Fable·아스트라 → 실전 규칙 6개 사전 등록 시험(prereg4, result_practice_c/d.json, 복원 비중 exposure_hist.json) → 합의 core/council/2026-12-14-practice/final.md. 화면 문구 교체(c7eb998, TURNPTS.md 16절). 아스트라 문구 검증 의뢰 20261214-gpt-practice-verify.
- 12/14 오전 신호 묶음(투표) 시험(prereg5, result_vote_*.json): 매수 반대 부호 유의 = hold_warning 되풀이 기록만, 매도 판단 불가(검정력 부족). 새 표시 없음, N 118(TURNPTS.md 17절, 8078514).
- 주소: seoks.app/brief/#chart(브리프 Chart 탭), seoks.app/chart/view.html#<티커>. 지금 화면엔 '검증 현황' 단추·팝업만(꼬리표 0개 — 그림자는 숨김).
- 마지막으로 한 일: 백테스트 3단계·Claude·GPT·Fable 협의(core/council/2026-12-13-chart-ta/), 등록부·xsig.py(chart-daily 안)·xsig.js(세 화면 공용, PC·모바일 스크린샷 확인)·xsig_gate.py·xsig_track.py, 문서 chart/XSIG.md·MONTHLY.md 2-4·CLAUDE.md·WIKI 한 줄. 커밋 5879f7f, 4662eda.
- 하다 만 일: 서버 작업 `chart-xsig-monthly` 추가를 전략실에 요청(core/signal/hq/inbox/20261213-1758-…). 답은 core/signal/brief-chart/inbox/.
- 알려진 문제: GPT 좌석이 서버 샌드박스에서 저장소 파일을 못 읽음 → 다음 회차 전 경로 열기 또는 의뢰문에 표 첨부. 생존 편향(과거 구성 종목 자료 없음).

## 이어받는 법
1. 허브 저장소를 붙이고 chart/CLAUDE.md → chart/XSIG.md → 이 파일 순서로 읽는다.
2. 본부 편지: core/signal/brief-chart/inbox/(+done/).
3. 바로 다음 할 일: (아스트라 문구 검증 조건부 통과 → must_fix 1~6 고침 9b040be, w1.js는 본부 몫) 12/15 첫 계산 확인. 남은 것: 고정 목표+주간 +5%p 밴드 결합 시험(다음 월간 후보), 자산관리사 비중 점검 안내는 본부에 제안함(편지 20261214-07xx-brief-chart-평소매매기준). 12/15(화) chart-daily 출력의 '참고 표시: N 종목' 줄과 data/t `ref`·index `rf` 칸 확인(없으면 '참고 표시 계산 실패' 줄). 12/15(화) chart-daily 뒤 chart/data/xsig/log/ 첫 기록과 data/t 파일의 xsig 칸이 생겼는지 확인(로그에 `mkt.panic_rebound_loser` 칸이 있는지도 — 없으면 출력의 '변곡점 그림자 계산 실패' 줄). 2027-01-02 월간에서 MONTHLY.md 2-4 첫 자동 회차.

## 자원 (이름만)
- 서버: chart-daily(기존), chart-xsig-monthly(전략실이 매달 3일 00:30 KST로 등록, 1.0GB). 키 없음.
- GPT: core/agents/tasks/req/(model gpt-6.3-astra).
- 일회성 계산: core/heavy allow.json의 tvpicks·tvpicks_robust·turnpts_buy/sell·turnpts2_buy/sell·turnpts_mkt·turnpts_case·turnpts_elder·turnpts_elder_idx·practice_c·practice_d(정기 반복 금지). req 푸시 직전 heavy.yml 진행·대기 0건 확인(겹치면 결과 충돌).

## 계정 B에만 있는 것
- 예약·루틴: 없음(월간은 계정 A의 Picker 월간 예약 안의 2-4단계).
- 프로젝트 메모: 프로젝트 메모리 ta-upgrade.md(위치·결정 요약 — 내용은 이 파일과 XSIG.md에 다 있음).

## 지난 기록
- 2026-12-13 첫 회차 완료·화면·월간 구조 반영.
- 2026-12-13 밤 변곡점 회차(33개, 표시 0·그림자 1·hold_warning 사전 등록) 등록부·팝업·매일 그림자 기록·TURNPTS.md 반영.
- 2026-12-14 새벽 변곡점 참고(검증 미달) 표시 구현(TURNPTS.md 14절).
