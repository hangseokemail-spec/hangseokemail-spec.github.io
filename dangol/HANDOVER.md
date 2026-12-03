# 단골 책방 인수 카드 — 마지막 갱신 2026-12-03 07:45 (계정 B)

## 한 줄
선생님 혼자 보는 맞춤 서가. 책 8칸 + 영상 4칸(국내·해외 영화·드라마), 칸마다 TOP10 중 5위까지, 선호 풀 우선 + 리뷰·인기 종합 추천. v1.2 운영 중.

## 지금 상태
- 버전·주소: v1.3 · https://seoks.app/dangol/ (열쇠로 여는 암호화 서가)
- 마지막으로 한 일: 영상 탭(장르·볼 곳 칩) 추가, 칸마다 TOP10·6~10위 대기 명단, 추천 순서를 '선호 풀 먼저 → 취향+리뷰+인기'로 바꿈, 상세 화면에 세 점수. 영상 첫 자료 60편(드라이브 「단골 책방 영상 DB」). 빌드 도구·일요일 예약 지시문 갱신.
- 하다 만 일: 없음. 책의 리뷰·인기 점수(W·X열)는 비어 있음 → 일요일 예약이 30줄씩 채움.
- 알려진 문제: 없음. 영상 리뷰·볼 곳은 2026-12-03 TMDB 실제 값(서버 media-tmdb·media-kobis, 일 19:30 → 비공개 seoks-ledger snap/tmdb·snap/kobis)으로 바꿈.

## 이어받는 법 (계정 A가 그대로 따라 한다)
1. 허브 저장소를 붙인다(add_repo push) → 허브 CLAUDE.md → 이 파일 → dangol/README.md 순서로 읽는다.
2. 비공개 자료(예약 지시문 전문·프로젝트 설명·설계 요약): seoks-ledger `docs/dangol/`.
3. 본부 편지: 허브 core/signal/dangol/inbox/(+done/).
4. 바로 다음 할 일: 선생님이 API 키(TMDB·KOBIS·알라딘)를 주시면 전략실과 공동 데이터 풀 원천으로 붙이고, 일요일 예약이 그 풀을 읽게 한다.

## 자원 (값은 쓰지 않는다 — 이름만)
- 서버: 안 씀(정적 파일, 허브 deploy-site가 seoks.app에 배포)
- 키 이름: 서가 열쇠(드라이브 빌드 도구 '열쇠.json'), 시트 연결 토큰(같은 파일), 물어보기용 Claude API 키(선생님 기기 localStorage에만). 요청 중: TMDB_API_KEY, KOBIS_API_KEY, ALADIN_TTB_KEY
- 외부 서비스: 구글 드라이브 'AI/단골 책방'(시트 「단골 책방 DB」·「단골 책방 영상 DB」, 빌드 도구 폴더)
- 그림·음악: 없음
- 연결한 커넥터·로그인: Google Drive·Sheets

## 계정 B에만 있는 것 (A로 옮길 때 다시 만들어야 함)
- 예약: 「단골 책방 새 작품 모으기 — 책·영상 (매주 일요일 20:41)」 — 전문 seoks-ledger docs/dangol/routines/sunday-collect.md
- 프로젝트 설명 칸: seoks-ledger docs/dangol/b-project-instructions.md
- 프로젝트 문서 '설계안-요약': seoks-ledger docs/dangol/design-summary.md
- 이 앱용 스킬: 없음

## 지난 기록
- 2026-12-03 v1.3 TMDB·KOBIS 실제 평점·볼 곳 반영, 화면 아래 TMDB 출처
- 2026-12-03 v1.2 영상 탭·TOP10·선호 풀 우선 추천
- 2026-12-01 v1.1 매주 새 서가
- 2026-11-27 물어보기·대화 기록 학습
- 2026-11-24 v1.0 개인판 첫 공개
