---
name: "seoks-aws-server"
description: "석스님 AWS 서버(Lightsail 이름 Ubuntu-2gb, 옛 gugutop-aws, 3.34.169.45)에 앱을 올리거나 https 주소 추가·Caddy·토큰·배포·서버 점검을 할 때 사용. 'AWS에 올려줘', '서버에 배포', 'Caddy 주소 추가', 'seoks.app 주소 붙여줘' 요청."
---

- **배포 3중 길(12/20 석스님)**: 1순위 GitHub Actions `.github/workflows/deploy-site.yml`(허브 main 푸시 즉시·10분 살피기) → 2순위 서버 `deploy-site`(25분 넘게 안 나가면, `core/tools/deploy_standby.py`) → 3순위 집 PC(45분). 급하면 `python3 core/tools/deploy_standby.py kick` 한 줄. 새 자동 작업은 1·2·3순위와 넘김 시간을 작업표에 같이 적는다.

# 석스 AWS 서버 올리기·운영 지침

> 판 2026-12-24 · 원본: 허브 `core/skills/seoks-aws-server/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/skills/seoks-aws-server/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

이 계정의 어느 채팅방이든 이 지침만 보고 바로 서버 작업을 할 수 있게 정리한 문서예요. 답과 보고는 한글로, 석스님께는 "선생님"이라고 불러요.

## 1. 서버 기본 정보

| 항목 | 값 |
|---|---|
| 서비스 | AWS Lightsail 서울(ap-northeast-2a), 계정 gugutop-family |
| 인스턴스 | `Ubuntu-2gb` (12/12 확인 — 옛 이름 gugutop-aws, Ubuntu 24.04, 2GB·2vCPU, Node v24, python3, 지휘 본부 실행기 /srv/seoks) |
| 고정 IP | 3.34.169.45 (`gugutop-ip`) |
| 방화벽 | 22(SSH), 80(구구탑 게임 http), 443(Caddy https) |
| 도메인 | seoks.app (Cloudflare). 하위 주소는 석스님이 A 레코드 → 3.34.169.45, **프록시 끔**으로 넣음 |

### 올라가 있는 것
앱·포트·서비스 목록은 여기 적지 않아요 — 허브 `core/runner/ports.md`와 서버에서 그때 확인해요.

작업 전에 실제 상태를 꼭 다시 확인해요(다른 채팅방이 바꿨을 수 있음): `sudo cat /etc/caddy/Caddyfile`, `sudo ss -ltnpH`, `ls /opt`.

## 2. 서버에 들어가는 법

- Claude 작업 공간(클라우드)의 셸은 3.34.169.45에 바로 닿지 않아요. 먼저 서버에 안 들어가고 되는 길을 봐요: 정해진 서버 작업을 한 번 돌리기만 하면 허브 `core/runner/kick/<작업>.txt`를 바꿔 푸시, 새 정기 작업은 `core/runner/jobs.json`에 한 줄(지휘 본부 몫 — 다른 프로젝트는 스킬 「전략실 연락」으로 부탁), seoks.app 화면 배포는 서버 `deploy-site`가 푸시를 알아채 스스로 해요. root가 필요한 일(Caddy·systemd·설치·/opt 아래 앱)만 **크롬(Claude in Chrome)으로 Lightsail 웹 터미널**을 써요.
- **서버에 들어가는 첫 길은 집 PC의 전용 열쇠예요(12/24 석스님 "키 만들어")**: 집 PC(DESKTOP-KNU9EAT)의 원격 조종 세션에서 `ssh seoks-server`(사용자 ubuntu). AWS 로그인이 필요 없어요. 열쇠 파일은 열거나 출력하거나 옮기지 않아요. PC가 꺼져 있으면 아래 웹 터미널을 써요.
  - 주소: `https://ap-northeast-2.console.aws.amazon.com/lightsail/remote/ap-northeast-2/instances/Ubuntu-2gb/terminal`
  - AWS 로그인·2단계 인증은 석스님이 해요. 로그인이 풀려 있으면 석스님께 로그인을 부탁하고 기다려요.
  - 콘솔 페이지가 "Unable to load content"면 몇 초 기다렸다 다시 읽어요.
- 터미널 요령
  - 터미널을 한 번 클릭하고, 명령을 `type` → `Return` → 기다림 → `zoom`으로 결과를 읽어요. 출력이 길면 `| head`, `| cut -c1-120`, `| fold -w 75`로 줄여요.
  - 앱 안 브라우저(built-in)에서는 `type`이 안 먹을 수 있어요. 그때는 `key`로 한 글자씩(빈칸 space, 엔터 Return), 한 번에 95토막까지 나눠 보내요. 클립보드 붙여 넣기는 막혀 있어요. 다른 탭을 쓴 뒤에는 터미널을 다시 한 번 클릭해요.
  - **수십 KB가 넘는 파일은 타이핑하지 않아요.** 묶음(tgz)을 `split -b 3000000 -d`로 3MB씩 나눠 드라이브 AI 폴더 아래 임시 폴더에 올리고(드라이브 업로드는 묻지 않아도 돼요 — 11/29 석스님), 서버에서 조각 id마다 `sudo -u seoks -H rclone backend copyid seoks-drive: <id> <seoks가 쓸 수 있는 폴더>/a.00`로 받아 순서대로 `cat`으로 합치고 → `sha256sum`으로 묶음·파일 지문 확인 → 풀기. (12/24 석스님이 AI 폴더를 「제한됨」으로 바꾸셔서 링크 주소를 `curl`로 받는 옛 방법은 안 돼요. 다시 공유로 풀지 않아요.) 끝나면 드라이브 임시 폴더는 휴지통, 서버 `/tmp`는 지워요. 긴 명령도 같은 방법으로 스크립트를 받아 지문을 확인한 뒤 `bash`로 돌려요.
  - **한글 입력이 안 들어가요.** 명령은 영어로만. 한글이 든 파일·커밋 메시지·긴 스크립트는 작업 공간에서 만들고 `gzip|base64`로 바꿔 `echo ... | base64 -d | gunzip | sudo tee 파일`로 넣어요. 넣은 뒤 `sha256sum`으로 원본과 같은지 확인해요.
  - 한글 출력은 네모로 깨져 보이지만 내용은 정상이에요. 필요하면 `sed 's/[^\x00-\x7F]\+/~/g'`로 영어만 남겨 읽어요.
  - ubuntu 사용자는 `/opt/gugutop`에 들어갈 수 없어요 → `sudo -u gugutop -H git -C /opt/gugutop/app ...`, `sudo cat`, `sudo sh -c "grep ... /opt/.../*.js"`(별표는 sudo 셸 안에서 펼쳐지게).
  - 셸의 `cd`·변수는 다음 명령에 이어지지 않을 수 있으니 명령마다 절대 경로를 써요.

## 3. 비밀 값(토큰) 규칙 — 가장 중요

- 깃허브 토큰은 `/etc/seoks/secrets.env`(root:root, 600)의 `GITHUB_TOKEN=` 한 줄에 있어요. 이 파일은 지휘 본부 서버 실행기도 같이 써요. **다른 줄은 절대 건드리지 않아요.**
- 토큰 값을 화면·채팅·로그·git 설정·명령 인자에 남기지 않아요. 출력에는 `| sed 's/github_pat_[A-Za-z0-9_]*/[hidden]/g'`를 붙여요.
- 토큰 넣기·바꾸기: 석스님이 직접 해요. 웹 터미널에서 `sudo seoks-set-token`을 실행해 숨김 입력 칸을 띄우고 석스님께 부탁해요(글자가 안 보이는 게 정상, 한 번만 붙여 넣고 Enter). 이 스크립트는 GITHUB_TOKEN 줄만 바꾸고, 받은 글자 수를 보여 주고(Fine-grained 토큰 약 93자), Lightsail 터미널이 두 번 붙여 넣은 경우 하나만 남기고, gugutop 읽기를 시험해 결과를 알려 줘요.
- 토큰: fine-grained "Seoks Server", Contents 읽기·쓰기, 저장소 seoks·hangseokemail-spec.github.io·news·news-data·bios·nova·gugutop·guru13f·gyeol·omok·bioinfo-manual·science-inquiry-manager·top100·etf-tracker·top100-work·ai-manual·seoks-ledger.
- **`sudo --preserve-env`나 `sudo env VAR=...`로 토큰을 넘기지 않아요.** sudo가 그 값을 `/var/log/auth.log`와 journal에 적어요(2026-11-28 실제로 겪음). 다른 사용자로 넘길 때는 `GITHUB_TOKEN="$TOK" runuser -u <사용자> -m -- env HOME=<홈> git ...`처럼 runuser를 써요.
- root 셸 안에서 git을 쓸 때 쓰는 모양(토큰이 명령 인자에 안 나타남):
  ```
  sudo bash -c 'export GITHUB_TOKEN=$(sed -n "s/^GITHUB_TOKEN=//p" /etc/seoks/secrets.env | tail -n1); git -c credential.helper= -c "credential.helper=!f(){ echo username=x-access-token; echo password=\$GITHUB_TOKEN; }; f" clone -q https://github.com/hangseokemail-spec/<저장소>.git /root/<저장소>-work' 2>&1 | sed 's/github_pat_[A-Za-z0-9_]*/[hidden]/g'
  ```
- 토큰 값이 기록에 남은 걸 알게 되면: 원인을 먼저 막고(자동 작업 멈춤), `auth.log`는 `sed -i`로 가리고, 석스님께 깃허브에서 Regenerate 후 `sudo seoks-set-token`으로 다시 넣으시라고 알려요.

### 드라이브(rclone `seoks-drive:`, 사용자 seoks)
- 12/12부터 **서버 전용 OAuth 클라이언트**(구글 클라우드 프로젝트 seoks-paper-research, 앱 「Seoks Server rclone」, 프로덕션 게시, 클라이언트 「seoks-server-rclone」)로 붙음 — 공용 rclone 클라이언트는 RATE_LIMIT_EXCEEDED로 목록이 빈 채 끝났다. 다시 붙여야 하면 석스님이 `sudo -u seoks -H bash /srv/seoks/hub/core/tools/drive_reauth.sh`(비밀값 숨김 입력, 구글 허용 뒤 localhost 주소 붙여 넣기). 옛 설정은 `/srv/seoks/home/.config/rclone/rclone.conf.bak.*`.

- **AI 키는 서버 공용 키 하나(석스님 12/17 20:18·20:19 "하나하나 키 넣지 말고" · "내가 앞으로 만드는 모든 곳에 다 적용")**: 질의응답·요약·캡처 읽기 등 Claude API가 필요한 기능은 앱마다 키를 만들거나 석스님께 넣어 달라고 하지 않는다. 서버 `/etc/seoks/secrets.env`의 `ANTHROPIC_API_KEY`·`ANTHROPIC_API_KEY_B`(전략실 관리·key-health 감시)를 systemd `ExecStartPre=+`로 그 두 줄만 뽑아 `EnvironmentFile=-`로 읽고, 첫 키가 401·403·429·잔액 부족이면 둘째 키, `<앱>-keys.path`(PathChanged=secrets.env)로 키가 바뀌면 다시 켬(본보기 nova `편집실/site/ask_server/`). 화면(브라우저) 기능은 서버 길을 거친다(본보기 자산관리사 `POST /api/wealth/claude` — 잠금 쿠키·예산판 `ask` 칸). 서버 밖(Actions)은 저장소 시크릿을 새로 만들지 말고 키 없는 방식부터 검토. 새 키는 공용 키 자체를 갈 때만(만료 길게).

## 4. 깃허브 저장소 다루기

1. 먼저 작업 공간에서 `add_repo`(access push)를 불러요. 미리 `curl`·`gh`로 확인하지 말아요(비공개라 404로 보임).
2. 거절되면 서버에서 3장의 모양으로 토큰을 써서 `/root/<저장소>-work`에 받아 고치고 커밋·push 해요.
   - 커밋 메시지는 **한글**(석스님 규칙). 작업 공간에서 만든 메시지를 base64로 넣고 `git commit -F 파일`.
   - 끝에 그 대화의 Claude 표시 줄(시스템이 알려 준 Co-Authored-By·Claude-Session 줄)을 붙여요.
   - 작성자: 그 저장소 지침(CLAUDE.md)에 커밋 신원이 있으면 그대로(허브는 `hangseokemail-spec` / `hangseokemail-spec@users.noreply.github.com`), 없으면 `git -c user.name=Claude -c user.email=noreply@anthropic.com commit ...`
   - 올리기 전에 최신을 받고(`git pull --rebase`), 서버에 아직 반영 안 된 남의 커밋이 있으면 석스님께 먼저 알려요.
3. 고치기 전에 반드시 시험해요. 시험 서버는 임시 데이터 폴더와 안 쓰는 포트(예: 3200)로 띄우고, 끝나면 **포트로 pid를 찾아(`sudo ss -ltnpH | grep :3200`) 그 pid만** 꺼요. `pkill -f`로 이름을 맞추면 진짜 서비스까지 꺼질 수 있어요.

## 5. 올리는 방법 (앱 종류별)

### A. 구구탑(게임)
- 저장소 `hangseokemail-spec/gugutop`의 `main`에 push하면 서버가 20초마다 받아서 새 판으로 바꿔요(`gugutop-update.timer` → `/opt/gugutop/update.sh`, 토큰으로 https에서 받음, 기록 `/opt/gugutop/update.log`).
- 올리기 전: `shared/data.js`의 VERSION 올리기, 시험, 한글 커밋. 화면 쪽 hello에는 `v: 1`이 꼭 있어야 해요.
- 접속한 아이가 있는지 먼저 봐요: `curl -s 127.0.0.1/status`. 큰 변경은 아이들이 쉬는 시간에.
- 서버 DB `/opt/gugutop/data/gugutop.db`는 읽기만(입장 암호·부모님 비밀번호가 들어 있음).
- update.sh·timer는 저장소에서 저절로 안 바뀌어요. 저장소 `tools/aws-update.sh`를 고쳤으면 `sudo install -m 755 ... /opt/gugutop/update.sh`로 직접 설치해요.

### B. 정적 웹앱(블록팡처럼 HTML·JS 파일만 있는 앱)
1. 파일을 `/opt/<앱>/www`에 둬요(깃허브 저장소가 있으면 거기서 받아 복사, 없으면 base64로 넣기). 소유자는 root, 읽기 권한만.
2. Caddy에 블록을 더해요(아래 C의 순서로):
   ```
   <앱>.seoks.app, <앱>.3-34-169-45.sslip.io {
   	tls {
   		issuer acme {
   			disable_http_challenge
   		}
   	}
   	encode gzip
   	header Cache-Control "no-cache"
   	root * /opt/<앱>/www
   	file_server
   }
   ```
3. 서버 프로그램이 있는 앱은 systemd 서비스로 등록(`Restart=always`, 전용 사용자, 127.0.0.1의 안 쓰는 포트)하고 Caddy 블록에서 `reverse_proxy 127.0.0.1:<포트>`로 넘겨요. 서버가 다시 켜져도 살아나는지 `systemctl is-enabled`로 확인해요.

### C. Caddy에 주소 더하기·바꾸기 (항상 이 순서)
- 전제: 석스님이 Cloudflare에 `<이름>.seoks.app` A → 3.34.169.45(프록시 끔)를 넣었는지 `dig +short <이름>.seoks.app A`로 확인. 안 잡혀 있으면 석스님께 부탁.
- 80번은 구구탑이 쓰므로 Caddy는 **443번만** 써요. 맨 위 전역 설정(`http_port 18080`, `auto_https disable_redirects`)과 각 블록의 `disable_http_challenge`를 지워선 안 돼요.
- 순서:
  1. 백업: `sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak.$(date +%m%d-%H%M)`
  2. 새 설정을 `/tmp/Caddyfile.new`에 만들기(기존 블록에 주소를 더할 때는 그 블록 첫 줄에 `, 새주소`를 붙임. 예: `sudo sed 's/^blockpang.3-34-169-45.sslip.io {$/blockpang.3-34-169-45.sslip.io, blockpang.seoks.app {/' /etc/caddy/Caddyfile | sudo tee /tmp/Caddyfile.new >/dev/null`). `/tmp` 파일이 root 것이면 `> 파일` 대신 `| sudo tee`를 써요.
  3. 검사: `sudo caddy validate --config /tmp/Caddyfile.new --adapter caddyfile` → "Valid configuration"일 때만 다음으로.
  4. 적용: `sudo cp /tmp/Caddyfile.new /etc/caddy/Caddyfile && sudo systemctl reload caddy` (restart 말고 reload)
  5. 20초쯤 뒤 확인: 새 주소와 **기존 주소 전부**를 `curl -s -o /dev/null -w '%{http_code} ssl=%{ssl_verify_result}'`로 확인(200, ssl=0), `sudo journalctl -u caddy --since '-1min' | grep -i 'certificate obtained'`.
- 남의 앱 블록은 요청받은 것 외에는 건드리지 않아요.

### D. 방화벽 포트 열기
- Lightsail → `Ubuntu-2gb` → Networking → IPv4/IPv6 Firewall에서 규칙 추가. 새 앱은 되도록 새 포트를 열지 말고 Caddy(443) 뒤에 두세요.

## 6. 안전 규칙

- 되돌릴 수 없는 일, 돈이 드는 일, 밖으로 새 포트를 여는 일은 석스님께 먼저 확인해요. 그 밖의 설치·서비스 추가는 요청받은 일을 끝내는 데 필요하고 백업·되돌리는 길이 있으며 확신 80 이상이면 하고 보고에 적어요. Caddy 주소 추가, 정적 파일 교체처럼 요청받은 일은 바로 해요.
- 서비스를 끄거나 다시 켜기 전에 구구탑 접속자를 확인하고, 끝나면 `systemctl is-active caddy gugutop nova-ask`로 모두 살아 있는지 봐요.
- 바꾸는 파일은 먼저 백업(`.bak.날짜`)하고, 고친 뒤 검사(`caddy validate`, `bash -n`, `node --check`)를 통과할 때만 적용해요.
- 비밀번호·입장 암호·토큰은 Claude가 묻지도, 넣지도 않아요. 석스님이 직접 넣어요.

## 7. 끝나면

- 석스님께 짧게 보고: 최종 주소, 고친 것, 설정 파일 위치, 남은 일(석스님이 할 일은 따로 표시).
- 지휘 본부에 알려야 하는 일이면 스킬 「전략실 연락」(seoks-hq-contact)의 길로 편지를 넣어요(공개해도 되는 내용은 허브 `core/signal/hq/inbox/`, 비공개는 `hangseokemail-spec/seoks-ledger`의 `mail/<앱 id>/in/`). 새 포트를 썼으면 편지에 포트를 적어 `core/runner/ports.md`에 실리게 해요.
- 구구탑 프로젝트 문서 「AWS-서버-깃허브-퍼블리싱」이 보이는 채팅이면 거기에도 바뀐 것을 적어요.