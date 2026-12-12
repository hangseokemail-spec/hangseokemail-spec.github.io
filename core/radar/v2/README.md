# 실적 레이더 v2 화면 코드 (12/8 석스님 피드백 뒤 새 디자인)
설계: 작업 폴더 `DESIGN.md`(radar-lead). **첫 화면 맨 위(12/11 석스님)**: ① 새로 들어온 분석 달력(`radar/updates.json`, 안 읽은 것 파란 점 — 이 기기 localStorage `radar_read_v1`, 회사를 열면 읽음) ② 실적 발표 달력 이번 달·다음 달(`core/data/earnings_cal.json`·`earnings_cal_ahead.json` + 카드 발표일 + `core/radar/period/index.json`, 도장 완료·숫자·대기, 누르면 그 회사로). 탭 없이 **검색 → 회사 한 장**(판정 → 숫자 → 달라진 말 → 실 → 얽힌 회사 → 산업 온도·다음에 볼 것 → 준비 발언 → 질의응답)과 **시작 화면**(시즌 한 문장·실 전체·최근 발표·경고·곧 발표).
- 본문 문단은 공용 `core/ui/textfit.js` 한 줄로 짠다(양쪽 정렬 + 줄마다 글자 사이 고르게, 2026-12-10 석스님 "앞으로 모든글 적용") — 화면 맨 아래 스크립트 줄을 지우지 말 것, 자간·양쪽 정렬을 따로 흉내 내지 않음. 쓰는 법 `core/ui/README.md`. `app.html`에 들어 있고 `data-sel`로 `.bwhat`·`.qs`도 다듬는다.
  - **12/12부터 `data-all`(모든 글 모드, `textfit.js?v=4`)** — 석스님 "이제 이거 그만좀 얘기하게 해줘". 칸 이름을 `text-overflow:ellipsis`로 자르지 않고 감는다. **올리기 전 `python3 core/ui/audit_textfit.py --url <이 화면> --sizes 세로,가로,폰` 들쭉 0**(규칙 core/WRITING.md 3절).
**이 폴더에는 코드만.** radar.json(카드·요지·인용)은 비공개 seoks-ledger `radar/v2/`.

| 파일 | 하는 일 |
|---|---|
| `app.html` | 화면 틀(CSS·JS 전부). 자리표 `/*__DATA__*/{}`·`/*__CHAINS__*/null`·`/*__CHAINJS__*/` |
| `render.py` | app.html + radar.json + chains.json + chain.js → 한 장 index.html |
| `stub.py` | 1차 data.json → v2 모양 시험 자료(개발용) |
| `../chain.js`·`../chains.json` | 실·관계도 부품(radar-chain, `core/radar/`) — `ChainRadar.use/thread/mini/graph`. 없으면 app.html의 대체 그림 |

`python3 core/radar/v2/render.py --data radar.json --chains core/radar/chains.json --chainjs core/radar/chain.js --out index.html`
