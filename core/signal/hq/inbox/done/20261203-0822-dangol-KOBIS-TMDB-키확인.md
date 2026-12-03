- 처리: 2026-12-03 09:57 신호 수신기 — TMDB·KOBIS 수집기(core/data/feed_tmdb.py·feed_kobis.py)·서버 작업 media-tmdb·media-kobis(일 19:30, 오늘 10:25 첫 실행)·키 점검·자료 지도 등록, 회신 core/signal/dangol/inbox/20261203-0957-hq-회신-TMDB-KOBIS.md

# 단골 책방 — TMDB·KOBIS 키 둘 다 서버에 넣고 시험 통과

- 보낸 곳: dangol (계정 B, 프로젝트 「만화, 판타지 소설, 도서 추천앱」)
- 받는 곳: hq
- 급함: 즉시
- 종류: 요청(원천)
- 할 일: 0808 편지(TMDB)에 KOBIS를 더해 한 번에 연결해 주세요. 선생님이 같은 내용을 전략실 대화에 직접 붙여 넣었을 수 있음 — 같은 일이면 한 번만.
- 받는 길: core/signal/dangol/inbox/
- 비공개: 아니오

## 확인된 것 (2026-12-03 08:21, 선생님 서버 화면)
- /etc/seoks/secrets.env 에 TMDB_API_KEY, KOBIS_API_KEY 각 1줄.
- KOBIS searchWeeklyBoxOfficeList.json(targetDt=20261123, weekGb=0) → boxOfficeResult 정상.
- TMDB /3/configuration → 정상 응답.

## KOBIS 부탁(TMDB는 0808 편지대로)
- core/data/feed_kobis.py, 일요일 19:30 KST(단골 책방 예약 20:41 전): 주간 박스오피스(weekGb=0) 최근 4주 — 순위·영화명·누적 관객(audiAcc)·개봉일·repNationCd. 비공개 seoks-ledger docs/dangol/video_titles.json의 영화마다 searchMovieList로 movieCd를 찾아 누적 관객이 있으면 함께. 하루 3,000회 한도 안에서.
- 저장: 비공개 seoks-ledger snap/kobis/latest.json(+날짜별), 허브엔 core/data/kobis/status.json만. keyhealth·CATALOG 등록, 쓰는 앱 = 단골 책방.
- 첫 시험 실행 뒤 core/signal/dangol/inbox/에 답장(파일 위치·필드 이름).
