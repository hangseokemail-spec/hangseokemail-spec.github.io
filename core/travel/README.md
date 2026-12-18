# 여행 지도 MCP 서버 (core/travel)

「우리 가족 여행 지도」(비공개 claude.ai 아티팩트, 프로젝트 「여행-후기-앱」)가 숙소 찾기·시간표 짜기에서 부르는 읽기 전용 도구 다섯 개.
2026-12-18 석스님 "둘 다 붙이자"(관광공사 API + 카카오 키).

| 도구 | 하는 일 | 원천 |
|---|---|---|
| tour_near | 좌표 둘레 숙박·관광지·음식점(가까운 순) | 한국관광공사 KorService2 `locationBasedList2` |
| tour_search | 이름·낱말로 찾기 | `searchKeyword2` |
| tour_detail | 소개·운영 시간·쉬는 날·주차, 숙박이면 체크인·객실 인원·비수기 최저가 | `detailCommon2`·`detailIntro2`·`detailInfo2` |
| kakao_place | 장소 이름 → 좌표·도로명 주소·전화 | 카카오 로컬 키워드 검색 |
| kakao_route | 자동차 길찾기 분·km·통행료, 구간별 | 카카오모빌리티 길찾기(결과 저장 금지 — 캐시하지 않음) |

- 설치(석스님 한 번): `sudo bash /srv/seoks/hub/core/travel/server/install.sh` → 주소 `https://travel.seoks.app/mcp`(12/18부터, 예전 `https://travel-api.3-34-169-45.sslip.io/mcp`도 같은 서버로 열림. 포트 8850, ports.md).
- 키: `/etc/seoks/secrets.env`의 `DATA_GO_KR_KEY`(있음)·`KAKAO_REST_KEY`(`sudo seoks-secret KAKAO_REST_KEY`). 도우미가 두 줄만 `/run/seoks-travel/`로 옮기고, 비밀값 파일이 바뀌면 다시 옮긴다. 키 값은 응답·로그에 나오지 않는다.
- 확인: `curl -s 'http://127.0.0.1:8850/health?probe=1'` → 도구마다 ok 또는 까닭(관광공사 활용신청 안 됨, 카카오맵 사용 꺼짐, 길찾기 권한 없음).
- 상한: 관광공사 하루 900회(개발계정 1,000 아래), 카카오 장소 3,000·길찾기 1,500, 분당 60회.
- 앱 쪽: claude.ai 설정 > 커넥터에 사용자 지정 커넥터로 이 주소를 「석스 여행」이라는 이름으로 더한다(sslip 주소로 더해 「Sslip MCP」로 붙어도 앱은 두 이름을 다 찾는다). 커넥터가 없거나 도구가 실패하면 앱은 예전처럼 웹 검색으로 돌아간다.
- 개인 정보·가족 기록은 이 서버를 지나지 않는다(장소 이름·좌표만).
