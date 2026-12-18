# 여행 지도 MCP 서버 (core/travel)

「우리 가족 여행 지도」(비공개 claude.ai 아티팩트, 프로젝트 「여행-후기-앱」)가 숙소 찾기·시간표 짜기에서 부르는 읽기 전용 도구 다섯 개(+ 아고다 키가 들어오면 여섯째 agoda_rates).
2026-12-18 석스님 "둘 다 붙이자"(관광공사 API + 카카오 키).

| 도구 | 하는 일 | 원천 |
|---|---|---|
| tour_near | 좌표 둘레 숙박·관광지·음식점(가까운 순) | 한국관광공사 KorService2 `locationBasedList2` |
| tour_search | 이름·낱말로 찾기 | `searchKeyword2` |
| tour_detail | 소개·운영 시간·쉬는 날·주차, 숙박이면 체크인·객실 인원·비수기 최저가 | `detailCommon2`·`detailIntro2`·`detailInfo2` |
| kakao_place | 장소 이름 → 좌표·도로명 주소·전화 | 카카오 로컬 키워드 검색 |
| lodging_status | 숙소 이름 → 영업·휴업·폐업, 인허가일, 도로명 주소, 전화(시군 이름으로 거르기) | 행정안전부_문화_숙박업 조회서비스(공공데이터포털 15155124, `apis.data.go.kr/1741000/lodgings`). 같은 `DATA_GO_KR_KEY`로 열림(12/18 석스님 활용신청). 작업 주소가 문서에 없어 `/info`·없음·`/getInfo`를 차례로 시도해 맞은 것을 기억. 하루 500회 |
| kakao_route | 자동차 길찾기 분·km·통행료, 구간별 | 카카오모빌리티 길찾기(결과 저장 금지 — 캐시하지 않음) |
| agoda_rates | 실시간 1박 요금·할인율·조식·와이파이·평점(도시 번호로 최대 30곳, 또는 숙소 번호 목록) | 아고다 제휴 Long Tail 검색 API(Affiliate Lite API V2.0). **AGODA_SITE_ID·AGODA_API_KEY가 둘 다 있을 때만 목록에 나옴** — 없으면 조용히 빠짐. 요금 저장 안 함(제휴 약관 4.1.6) |

- 설치(석스님 한 번): `sudo bash /srv/seoks/hub/core/travel/server/install.sh` → 주소 `https://travel.seoks.app/mcp`(12/18부터, 예전 `https://travel-api.3-34-169-45.sslip.io/mcp`도 같은 서버로 열림. 포트 8850, ports.md).
- 키: `/etc/seoks/secrets.env`의 `DATA_GO_KR_KEY`(있음)·`KAKAO_REST_KEY`(`sudo seoks-secret KAKAO_REST_KEY`). 도우미가 두 줄만 `/run/seoks-travel/`로 옮기고, 비밀값 파일이 바뀌면 다시 옮긴다. 키 값은 응답·로그에 나오지 않는다.
- 아고다(12/18 준비, 제휴 승인 뒤): `sudo seoks-secret AGODA_SITE_ID` → `sudo seoks-secret AGODA_API_KEY` → (담당자가 다른 주소를 주면 `sudo seoks-secret AGODA_ENDPOINT`) → 설치 스크립트 한 번 더 실행(키 옮기는 도우미가 아고다 세 줄도 옮기게 바뀜) → `curl -s http://127.0.0.1:8850/health`에서 `agoda_key: true`. 아고다 도시 번호는 승인 뒤 파트너 센터 자료(숙소 목록 파일)에서 찾아 앱에 넣는다. 401이면 사이트 ID·키나 서버 IP 허용(3.34.169.45)을 담당자에게 확인.
- 확인: `curl -s 'http://127.0.0.1:8850/health?probe=1'` → 도구마다 ok 또는 까닭(관광공사 활용신청 안 됨, 카카오맵 사용 꺼짐, 길찾기 권한 없음).
- 상한: 관광공사 하루 900회(개발계정 1,000 아래), 카카오 장소 3,000·길찾기 1,500, 분당 60회.
- 앱 쪽: claude.ai 설정 > 커넥터에 사용자 지정 커넥터로 이 주소를 「석스 여행」이라는 이름으로 더한다(sslip 주소로 더해 「Sslip MCP」로 붙어도 앱은 두 이름을 다 찾는다). 커넥터가 없거나 도구가 실패하면 앱은 예전처럼 웹 검색으로 돌아간다.
- 개인 정보·가족 기록은 이 서버를 지나지 않는다(장소 이름·좌표만).

- 카카오맵 큰 화면(12/18): `https://travel.seoks.app/map#<핀>` — 앱의 '카카오맵으로 크게 보기' 단추가 연다. 핀(이름·좌표)은 주소 # 뒤에만 실려 서버로 오지 않는다. 카카오 JavaScript 키는 금고 `KAKAO_JS_KEY`(`sudo seoks-secret KAKAO_JS_KEY` 뒤 설치 스크립트 한 번 더). 카카오 콘솔 앱 「석스 여행」 JavaScript SDK 도메인에 `https://travel.seoks.app` 등록됨(12/18).
