# research.seoks.app '이 기기 기억' 로그인 (12/14 B 실행기)

## 만든 것 (허브 커밋 3bfc2ba)
- `core/research/server/auth.py` — 표준 라이브러리 로그인 서비스(127.0.0.1:8840). 비밀번호 화면 한 장(한국어, 휴대폰 크기) → 맞으면 `rs_auth` 쿠키(HttpOnly·Secure·SameSite=Lax·365일). 쿠키는 `v1.<만료>.<난수>.<HMAC-SHA256>` — 비밀번호·해시 없음. 서명 열쇠 = sha256(pepper + 지금 bcrypt 해시)라 `install.sh --password`로 비번을 바꾸면 모든 기기 토큰이 바로 무효. 비교는 `hmac.compare_digest`, 틀린 시도는 주소마다 1분 5번·전체 1분 30번. `/logout`, `next`는 같은 사이트 경로만(열린 넘김 막음).
- 비밀번호 확인은 bcrypt를 파이썬에서 풀지 않고, Caddy 내부 블록(127.0.0.1:8841, 같은 해시의 basic_auth)에 한 번 물어 봄 — 새 패키지 0, 기존 해시 그대로.
- `install.sh` — pepper 파일(root:caddy 640, 처음 한 번)·`/opt/research-auth`·systemd `research-auth`(nobody·그룹 caddy·MemoryMax 60M), Caddy 블록을 basic_auth → `forward_auth /check` + `/login`·`/logout` 넘김으로. 비밀번호를 묻지 않고 기존 해시 유지(새로 깔 때·`--password` 둘 다 같은 길). 점검: 쿠키 없이 302, /login 200, 서비스 204, 내부 확인 401. 검색엔진 차단 헤더 그대로.
- `test_auth.py` 6개 통과(서명·만료·1년 만료값, 비번 바꾼 뒤 무효, 쿠키 없으면 로그인 화면으로, 로그인→쿠키→바로 열림·로그아웃, 속도 제한, 열린 넘김).
- 포트 장부 `core/runner/ports.md`에 8840·8841.

## 석스님이 붙여 넣을 한 줄 (Lightsail 웹 터미널, 비밀번호는 묻지 않음)
```
sudo bash /srv/seoks/hub/core/research/server/install.sh
```
- 끝 줄에 `without cookie: 302 ssl=0`, `login page: 200`, `auth service: 204`, `password check without password: 401`, `research-auth: active`가 나오면 끝.
- 그다음 아이폰·아이패드 사파리에서 https://research.seoks.app/ → 비밀번호 한 번 → 닫았다 다시 열어 바로 열리는지 확인(석스님 몫).
- B 클라우드는 seoks.app에 닿지 않아(프록시 403) 배포 뒤 curl ①②③은 서버 점검 줄이 대신함.

## 두 번째 시각(GPT·제미나이, 20261214-084309-so-code) — 받음/버림
- 받음: 동시 요청이 한도를 함께 넘던 것(잠금 안에서 자리 잡기, 확인 중 주소마다 1·전체 4) · next의 탭·제어 문자 거절과 한글 퍼센트 인코딩(열린 넘김) · 비ASCII 쿠키·잘못된/음수 Content-Length(400·411) · 확인 서버 장애·열쇠 못 읽음은 503(실패로 안 셈) · pepper 처음부터 0600 임시 파일→640 이동 · 서비스 안 뜨거나 내부 점검 실패면 설치가 멈춤 · X-Forwarded-For 마지막 값 · 요청 줄 오류 때 로그 예외 · 열쇠 캐시에 크기·inode. 시험 9개 통과.
- 버림: 전체 1분 30번 한도에 걸리면 진짜 사용자도 1분 막힘 — 비밀번호 대입 막기가 우선(석스님 한 사람, 1분 뒤 풀림) · 실제 Caddy로 로그인 성공 시험 — 설치 점검이 내부 블록 401과 서비스 204를 확인하고, 비밀번호 넣은 성공은 석스님 사파리 확인으로.
