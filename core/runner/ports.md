# 구구탑 서버(gugutop-aws, 3.34.169.45) 포트 장부

새 서비스를 깔기 전에 이 장부를 먼저 보고 빈 포트를 고른다. 깔기 직전에는 서버에서 한 번 더 확인한다:
`sudo ss -ltnpH 'sport = :<포트>'`(아무것도 안 나오면 빈 포트). 깔고 나면 같은 작업 안에서 이 표에 한 줄 더한다.
밖으로 여는 포트는 80(구구탑)·443(Caddy)뿐이다 — 새 앱은 127.0.0.1의 빈 포트에 두고 Caddy(443) 뒤에 붙인다(스킬 seoks-aws-server).

2026-11-29 만듦(주문 O-picker-받는곳 마무리 — 8790을 Picker 받는 곳으로 계획했다가 블록팡 API와 겹친 일 때문에).

| 포트 | 듣는 곳 | 주인(서비스) | 앱·누가 운영 | 비고 |
|---|---|---|---|---|
| 80 | 0.0.0.0 | 구구탑 게임(gugutop) | 구구탑 프로젝트 | 밖으로 열림. Caddy는 80을 쓰지 않는다 |
| 443 | 0.0.0.0 | caddy | 지휘 본부(주소 블록) | 밖으로 열림. `disable_http_challenge` |
| 2019 | 127.0.0.1 | caddy 관리 API | — | Caddy 기본 |
| 8787 | 127.0.0.1 | nova-ask | Nova | OOMScoreAdjust -500 보호 대상 |
| 8790 | 127.0.0.1 | blockpang-api.service (`node /opt/blockpang/api/server.js`) | 블록팡(구구탑 프로젝트) | **Picker가 쓰면 안 됨** |
| 8795 | 127.0.0.1 | seoks-picker-api | 지휘 본부(Picker 받는 곳, https://picker-api.3-34-169-45.sslip.io) | 2026-11-29 11:59 설치 |
| 8801 | 127.0.0.1 | chilgyo.service(/opt/chilgyo/server/server.js) | 칠교 놀이 섬(계정 B) | 11/29 20:22 칠교 편지로 알려 옴 |
| 8810 | (앱 편지에 없음) | paldo.service(/opt/paldo) | 팔도유람 마블(계정 B) | 11/29 20:25 팔도 편지로 알려 옴 |
| 8820 | 127.0.0.1 | gyeol-ai.service(사용자 www-data, /opt/gyeol-ai/server.mjs, MemoryMax 150M) | 결 AI 중계(계정 B 결) | 12/5 04:57 결 편지로 알려 옴(앱이 직접 설치). Caddy "gyeol-ai.3-34-169-45.sslip.io" → reverse_proxy(flush_interval -1), 백업 /etc/caddy/Caddyfile.bak-before-gyeol-ai |
| 8830 | 127.0.0.1 | seoks-radar-api(사용자 seoks-radar, `core/radar/qa_api.py --gate`, MemoryMax 80M) | 지휘 본부(실적 레이더 어닝콜 해석 잠금 API) | 2026-12-08 설치 스크립트 `core/radar/server/install.sh`(root 한 번) — Caddy "radar.3-34-169-45.sslip.io" → reverse_proxy, seoks.app/api/radar/*는 Pages 함수가 넘김 · 12/9부터 같은 서비스·같은 잠금 쿠키(Path=/api)로 seoks.app/api/wealth/*(자산관리사 비중 받기·판단 재료, core/wealth/score.py)도 |
| 8840 | 127.0.0.1 | seoks-auth(사용자 nobody·그룹 caddy, /opt/seoks-auth/seoks_auth.py ← 허브 `core/server/auth/seoks_auth.py`, MemoryMax 60M) | 지휘 본부(비밀번호 사이트 전부 '같은 기기 1년 기억' 공용 로그인 — research·album 등 Caddy basic_auth 자리에 forward_auth) | 2026-12-19 B 실행기 — 설치 `sudo bash /srv/seoks/hub/core/server/auth/install.sh`(석스님 한 번). 12/14 research-auth(설치된 적 없음)를 대신함 |
| 8841 | 127.0.0.1 | caddy 내부 블록 /etc/caddy/seoks-auth/check.caddy(사이트마다 `handle /<id>` + 원래 basic_auth 해시 — `respond 204`) | 지휘 본부(seoks-auth 비밀번호 확인용) | 2026-12-19 같은 설치 스크립트(caddy_convert.py)가 씀 |
| 8850 | 127.0.0.1 | seoks-travel-mcp(사용자 seoks-travel, `core/travel/mcp_server.py`, MemoryMax 80M) | 여행-후기-앱(「우리 가족 여행 지도」 관광공사·카카오 MCP) | 2026-12-18 설치 스크립트 `core/travel/server/install.sh`(석스님 한 번). Caddy "travel.seoks.app, travel-api.3-34-169-45.sslip.io" → reverse_proxy(travel.seoks.app은 12/18 추가). 키는 DATA_GO_KR_KEY·KAKAO_REST_KEY 두 줄만 /run/seoks-travel/ 로 |
| 8860 | 127.0.0.1 | seoks-ai-gate(사용자 seoks-ai, `core/ai_gate/gate.py`, MemoryMax 120M) | 지휘 본부(서버 AI 통로, 앱이 키 없이 부름) | 12/30. 밖으로 열지 않음(Caddy 없음). 설치 `core/ai_gate/server/install.sh` |
| 8870 | 127.0.0.1 | soje.service(사용자 soje, MemoryMax 190M) | 소재함 | Caddy 443 뒤 |
| 18120 | 127.0.0.1 | art.service(사용자 art, /opt/art/app) | 명화 탐정(계정 B) | 11/29 21:26 출시 편지로 알려 옴. Caddy "art.seoks.app, art.3-34-169-45.sslip.io" → reverse_proxy |
| 18200 | 127.0.0.1 | mongle.service(사용자 mongle, /opt/mongle/app) | 몽글시티(계정 B) | 12/3 17:55 등록 편지로 알려 옴. Caddy "mongle.seoks.app, mongle.3-34-169-45.sslip.io" → reverse_proxy |
| 18300 | 127.0.0.1 | city-monster-api (/opt/city-monster/app/server.js) | 헌터 필드(계정 B) | 12/5 06:25 점수판 요청 편지로 알려 옴. 설치 `sudo bash /srv/seoks/hub/city-monster/server/install.sh`(선생님 대기). Caddy hunter 블록 `handle /api/*` → reverse_proxy 12/5 06:14 설치 끝(선생님 직접 실행, 06:15 /api/health ok — 06:20 편지). |
| 18400 | 127.0.0.1 | 꼬옥! 이불공방(kkook.service) | 게임 개발팀 | 12/24 v1.1.0. 기록 /opt/game/kkook/data, 주소 kkook.3-34-169-45.sslip.io, DNS 뒤 kkook.seoks.app |
| 18410 | 127.0.0.1 | 우르릉 사냥단(ururung.service) | 게임 개발팀 | 12/24 v0.5. 기록 /opt/game/ururung/data, 주소 ururung.seoks.app, 임시 ururung.3-34-169-45.sslip.io |
| 18420 | 127.0.0.1 | 종이비행단(plane.service) | 게임 개발팀 | 12/25 v1.0.0. 기록 /opt/game/plane/data, 주소 plane.seoks.app, 임시 plane.3-34-169-45.sslip.io |
| 18430 | 127.0.0.1 | 독서기록장(book.service) | 아이 앱 개발팀 | 12/25 v1. 주소 book.seoks.app, 설치 /opt/book, 매시 37분 book-drive.timer가 드라이브로 사본을 보냄 |
| 18080 | — | caddy `http_port` 설정값 | — | 80을 피하려는 전역 설정(지우지 않는다) |

- `game.seoks.app`(12/24)은 포트를 쓰지 않는다. Caddy가 `/opt/game/<게임 id>/www`를 경로마다 내보낸다. 이 주소 아래에 서버 프로그램이 붙는 게임이 생기면 게임마다 포트를 따로 적는다.
- 칠교 놀이 섬(chilgyo.seoks.app)·팔도유람 마블(paldomarble.seoks.app) 같은 앱 서버는 각 앱이 직접 운영한다(2026-11-28 선생님 결정). 8801·8810이 그쪽일 수 있으니 짐작으로 적지 말고 확인한 뒤 적는다.
- 앱이 우편함(seoks-ledger `mail/<앱>/in/`)으로 새 서버 포트를 알려 오면 이 표에 더한다.
- **서버 우편함**(O-hq-서버우편함 11/29)은 포트를 쓰지 않는다 — 폴더 `/srv/seoks/mailbox/`(그룹 `seoks-mail`)와 실행기 작업 `mailbox-bridge`뿐. B 앱이 새 포트를 쓰면 우편함 편지(등록 틀 13번 '서버 포트')로 알려 오고, 지휘 본부가 이 표에 더한다.
