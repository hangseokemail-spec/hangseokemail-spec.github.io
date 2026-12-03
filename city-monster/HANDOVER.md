# 생활 속 몬스터 잡기(city-monster) — 인수인계

- 마지막: 2026-12-03 16:35 (계정 B 「생활 속 몬스터 잡기」)
- 지금: 시험판 v0.1 — `city-monster/index.html` 한 파일. 주소 https://hangseokemail-spec.github.io/city-monster/ (seoks.app/city-monster/ 는 deploy-site 반영 뒤)
- 들어간 것: 오픈스트리트맵(Leaflet 1.9.4) 지도·내 위치(watchPosition) · 약 50m 칸 × 15분 단위 같은 계산으로 몬스터 배치(서버 없음, 반경 320m) · '근처에 부르기(시험)' 단추(12~27m) · 60m 안이면 카메라 화면(getUserMedia 뒤 카메라) + 나침반(webkitCompassHeading)·기울기(beta)로 몬스터 위치 · 공을 위로 쓸어 던지기·명중 판정·흔들림 3번·잡힘 확률 · 도감 6종(창작: 이끼콩·물방울깨비·불씨눈·번개떡·바람솜·돌멩구) localStorage · 시속 15km 넘으면 잡기 멈춤 · 아래 v0.1 표시
- 아티팩트로는 못 올림(카메라·위치·센서가 막힌 틀) → 허브 저장소 폴더로 올림.
- 다음 한 걸음: 석스님이 아이폰(사파리·크롬)으로 시험 → 느낀 점 받기 → 카카오맵 키(KAKAO_MAP_JS_KEY) 받으면 지도 교체·장소 종류별 몬스터, 몬스터 그림은 공용 자료실/힉스필드로.
- 가판대(projects.json)에는 아직 안 올림 — 시험판.
