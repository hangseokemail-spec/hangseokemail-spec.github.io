# seoks.app 배포 3순위 — 집 PC (2026-12-20 08:00 B 실행기(즉시))

## 한 일
- 새 `core/home/deploy.py`(5단계): worker.py 바퀴마다 → 10분에 한 번 `deploy_standby.py due --tier home --grace 45 --state seoks-hq/deploy` → 1이면 `claim.py take deploy-home`(PC 둘 겹침 막기) → 뒤에서 `deploy.py run`: 원천 11갈래(deploy-site.yml '원천 저장소 받기'와 같은 목록, 받는 곳 `seoks-hq/deploysrc/`, 하나라도 못 받으면 안 올림) → `deploy_cf.py --hub <허브> --src deploysrc --env <임시 0600 파일>`(`RUNNER_WHERE=home`·`DEPLOY_BY=home`, 끝나면 임시 env 지움) → '빠진 저장소 없음' 확인 → 작업실 `who: home` 한 줄(done/wait) → release.
- 열쇠: `seoks-hq/secrets.env`의 `CLOUDFLARE_API_TOKEN`·`CLOUDFLARE_ACCOUNT_ID` 두 이름만 읽음. 없으면 '열쇠 없음 — 3순위 대기만'(status.json `deploy`, 진단 `deploy_keys`). 값은 출력·기록하지 않음(실패 꼬리는 tasks.tail로 token·key·http 줄 거름).
- KEEP_SECRET: `seoks-hq/deploy/seoks/state/keep_secret.put`을 미리 둠(SEOKS_ROOT) — Actions와 같이 덮지 않음.
- wrangler: `shutil.which('wrangler')`(윈도우 wrangler.cmd), 없으면 `npm i -g -s wrangler@4` 하루 한 번 시도. 진단 `wrangler` 칸 더함.
- `config.json`: `deploy: true`·`deploy_grace_min: 45`·`second.deploy: false`. `runjobs.py` `NEVER = {'deploy-site'}` 그대로(문서 줄만 고침).
- 시험 `core/home/test_deploy.py` 통과 10(가짜 꼬리표 due 0/1/0 갈림 · 열쇠 없음 · CF 두 이름만 · 10분 간격 · 도는 중 건너뜀 · 2순위 끔), 기존 `test_runjobs.py` 통과 12.
- README `core/home/README.md` 5단계, 3단계의 '배포는 집에서 하지 않는다' 줄 바꿈.

## 석스님 몫(이름만)
- Cloudflare에서 **Pages 편집만 되는 좁은 API 토큰**을 새로 만들어 집 PC `seoks-hq\secrets.env`에 `CLOUDFLARE_API_TOKEN=`·`CLOUDFLARE_ACCOUNT_ID=` 두 줄. 넣기 전까지 집 길은 '대기만'(1·2순위는 그대로 돎).

## 못 한 것
- 윈도우 실제 설치에서 wrangler 확인은 이 클라우드 회차에서 못 함 — 집 PC가 켜지면 진단(`core/ops/home_worker.json`) `wrangler`·`deploy_keys` 칸에 하루 한 번 올라온다.
- 작업실 `who: home` 한 줄은 beat.py가 'home'을 모르는 이름이라 거절(서버 curl 길은 이 회차 403) — 집 PC가 켜지면 deploy.py가 서버 길로 직접 보냄. 이 회차는 cb로 남김.

## 소모
07:47~08:00, 웹 검색 0, 도구 호출 약 14, API $0
