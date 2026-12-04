# 헌터 필드 점수판 API (서버 프로그램)

- `server.js` — 바깥 패키지 없는 Node 서버. 127.0.0.1:18300, 기록 `/opt/city-monster/data/scores.json`(3초마다 저장, 끌 때 저장).
- 게임(hunter.seoks.app)은 같은 주소의 `/api/score`(점수 보내기)·`/api/rank`(순위 받기)를 부른다. Caddy가 `/api/*`만 이 서버로 넘기고 나머지는 그대로 /opt/city-monster/www 파일.
- 기록하는 것: 별명(12자)·점수(급 배율 들어감)·마릿수·전장·방·급·클리어 여부·날짜. IP는 1분 12번 제한에만 쓰고 저장하지 않음.
- 서버 설치: 사용자 `city-monster`, 서비스 `city-monster-api`, 코드 `/opt/city-monster/app/server.js`(허브 사본에서 10분마다 맞춤 — 바뀌면 다시 시작).
