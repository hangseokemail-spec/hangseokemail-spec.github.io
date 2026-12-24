# 꼬옥! 이불공방 서버에 올리기 (v1.0.1)
- 주소: https://game.seoks.app/kkook/ (끝의 / 가 꼭 있어야 한다. `/kkook` 은 `/kkook/` 으로 넘기기)
- 올릴 것: 이 폴더의 `app/` 안 전부(정적 파일만, 서버 프로그램·데이터베이스 없음). 확인은 `app` 안에서 `sha256sum -c ../app.sha256`
- 캐시: `index.html`, `manifest.json`, `VERSION` 은 `no-cache`. 나머지는 하루까지 괜찮다. js·css 는 주소 뒤 판 번호(`?v=1.0.1`)로 새것을 받는다
- 형식: `.woff2` `font/woff2`, `.webp` `image/webp`, `.mp3` `audio/mpeg`, `.json` `application/json`
- 로그인 없음. 서버로 보내는 기록 없음. 진행은 그 기기 브라우저의 localStorage 에만 남는다: `kkook2`(첫 이름표), `kkook2.1`~`kkook2.3`(나머지 이름표), `kkook.tags`(이름과 지금 고른 이름표). 쿠키·IndexedDB·서비스 워커·전체 지우기 없음, 바깥 주소 요청 없음
- 새 판을 올릴 때는 `app/` 을 통째로 바꾸고, 옛 폴더는 되돌릴 수 있게 하나 남긴다
