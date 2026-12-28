---
name: "seoks-app-upload"
description: "만든 앱·게임을 출시하거나 업데이트할 때 사용 — 깃허브·석스 AWS 서버(3.34.169.45)에 올리고, 선생님께 DNS를 부탁하고, 등록되면 정식 주소를 확인해 전략실에 가판대 카드 편지까지 보낸다. '앱 올려줘', '서버에 배포', '업로드해줘', '출시해줘', 'DNS 했어', '전략실에 알려', '가판대에 올려 달라고 해' 요청."
---

# 앱 출시 (깃허브 → 서버 → DNS → 정식 주소 확인 → 전략실에 알리기)

> 판 2026-12-22 · 원본: 허브 `core/skills/seoks-app-upload/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://seoks.app/core/skills/seoks-app-upload/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

석스님(선생님)의 계정 B 프로젝트가 만든 앱을 세상에 내놓는 한 흐름이다. **1~5(올리고 DNS 부탁)에서 멈추고 기다렸다가, 선생님이 "DNS 했어"라고 하면 6부터 이어서** 정식 주소를 확인하고 전략실에 편지를 보낸다. 업데이트는 1·2 → 4 → 7이다.
모든 글은 한국어로, 선생님이라고 부른다. 질문은 꼭 필요할 때 한 번에 묶어서 한다.
관리 원칙: 이 앱은 Seoks 지휘 본부(전략실, 계정 A)가 관리한다 — 규칙 원본 `hangseokemail-spec/hangseokemail-spec.github.io`의 `core/b/README.md`(공개, 읽기만). 서버 세부(터미널 입력 요령·큰 파일 올리기·토큰)는 허브 `core/skills/seoks-aws-server/SKILL.md`가 원본이다 — 막히면 그 파일을 읽는다.

## 0. 먼저 정할 것 (대화에서 이미 정해졌으면 묻지 않는다)
- **앱 이름(영어 id)**: 영어 소문자·숫자·`-`(예 `paldo`, `blockpang`). 서버 폴더 `/opt/<id>/`, 우편함 `in/<id>/`, 주소 `<주소이름>.seoks.app`에 같이 쓴다. 이미 있는 이름(gugutop·blockpang·chilgyo·paldo·nova-ask 등)과 겹치면 안 된다.
- **종류**: ① 화면만(HTML·JS·그림·음악 파일만) ② 서버 프로그램 있음(Node·Python, 방·순위·저장 기능).
- **저장소**: 깃허브 `hangseokemail-spec/<id>`(같은 계정). 쓰지 않으면 서버에만 둔다(권장은 저장소 사용 — 지휘 본부가 고쳐 줄 수 있다).
- **새 앱인지 업데이트인지**: 업데이트면 1·2·4를 하고 7로(주소는 이미 있음).

## 1. 깃허브 저장소
1. 대화에 `add_repo`(owner `hangseokemail-spec`, repo `<id>`, access `push`)를 부른다. 저장소가 없으면 선생님께 "깃허브에 `<id>` 저장소(비공개 권장) 하나 만들어 주세요" 한 줄로 부탁하거나, 만들 권한이 있으면 만든다. 미리 curl로 있는지 확인하지 않는다(비공개는 404로 보임).
2. 저장소 맨 위에 `CLAUDE.md`(이 앱 규칙·실행 방법·서버 폴더·주소)와 `HQ_NOTES.md`(지휘 본부가 남기는 메모 자리, 처음엔 "비어 있음")를 둔다. CLAUDE.md 맨 위에 한 줄: "이 앱은 Seoks 지휘 본부가 관리한다 — 허브 core/b/README.md. 대화 시작 때 깃허브 허브 core/signal/<id>/inbox/(done/ 포함)의 새 본부 편지부터 읽는다." HQ_NOTES.md 맨 위에는 `마지막으로 읽은 본부 편지: 없음`.
3. 키·비밀번호·입장 암호는 저장소에 넣지 않는다(`.env.example`에 이름만). 커밋 메시지는 한국어, 끝에 대화가 알려 준 Co-Authored-By·Claude-Session 줄.

## 2. 서버에 올리기
- 서버: AWS Lightsail 서울 `Ubuntu-2gb`(2026-11-29 2GB로 올리며 이름 바뀜, 옛 이름 `gugutop-aws`), 고정 IP **3.34.169.45**, Ubuntu 24.04(Node 24, python3). 열린 포트 22·80(구구탑)·443(Caddy https). **새 포트를 방화벽에 열지 않는다** — 모두 Caddy(443) 뒤에 둔다.
- 들어가는 법: 작업 공간 셸은 서버에 바로 닿지 않는다. 먼저 집 PC(DESKTOP-KNU9EAT)나 노트북(DESKTOP-LC8O38I)의 원격 조종 세션에서 `ssh seoks-server`를 쓴다(AWS 로그인 필요 없음, 열쇠 파일은 열거나 옮기지 않는다). 둘 다 꺼져 있을 때만 **크롬(Claude in Chrome)으로 Lightsail 웹 터미널** `https://ap-northeast-2.console.aws.amazon.com/lightsail/remote/ap-northeast-2/instances/Ubuntu-2gb/terminal`. 로그인·2단계 인증은 선생님이 한다(풀려 있으면 부탁하고 기다림). "The requested connection doesn't exist(RESOURCE_NOT_FOUND)"가 뜨면 서버 이름이 또 바뀐 것 — Lightsail 첫 화면(`https://ap-northeast-2.console.aws.amazon.com/lightsail/webapp/home/instances`)에서 3.34.169.45인 서버 이름을 확인해 주소를 고친다.
- 터미널 요령: 명령은 영어로만(한글 입력 안 됨). 한글이 든 파일·스크립트는 작업 공간에서 만들고 `gzip|base64`로 바꿔 `echo … | base64 -d | gunzip | sudo tee 파일`로 넣은 뒤 `sha256sum`으로 같은지 확인. 출력이 길면 `| head`, `| cut -c1-120`. 명령마다 절대 경로.
- 작업 전 실제 상태 확인: `sudo cat /etc/caddy/Caddyfile`, `sudo ss -ltnpH`, `ls /opt`. **남의 앱 폴더·포트·서비스·Caddy 블록은 건드리지 않는다.**

### ① 화면만 있는 앱
1. 파일을 `/opt/<id>/www`에(저장소가 있으면 서버에서 받아 복사 — 아래 토큰 모양, 없으면 base64로). 소유자 root, 읽기 권한만.
2. Caddy 블록(3절 순서로 추가):
```
<주소이름>.seoks.app, <id>.3-34-169-45.sslip.io {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	encode gzip
	header Cache-Control "no-cache"
	root * /opt/<id>/www
	file_server
}
```
### ② 서버 프로그램이 있는 앱
1. 전용 사용자(`sudo useradd -r -s /usr/sbin/nologin <id>`), 코드 `/opt/<id>/app`, 기록 `/opt/<id>/data`.
2. 127.0.0.1의 안 쓰는 포트를 고른다(`sudo ss -ltnpH`로 확인, 18000~18999 권장). systemd 서비스 `/etc/systemd/system/<id>.service`(`User=<id>`, `Restart=always`, `WorkingDirectory=/opt/<id>/app`) → `sudo systemctl enable --now <id>` → `systemctl is-enabled <id>`·`is-active`.
3. Caddy 블록은 ①과 같되 `root`·`file_server` 대신 `reverse_proxy 127.0.0.1:<포트>`.
4. 시험 서버를 띄웠으면 끝낼 때 **포트로 pid를 찾아 그 pid만** 끈다(`pkill -f` 금지).

### 토큰(깃허브 비공개 저장소를 서버에서 받을 때)
- 토큰은 `/etc/seoks/secrets.env`의 `GITHUB_TOKEN=` 줄(지휘 본부와 같이 씀 — **다른 줄은 절대 건드리지 않는다**). 값을 화면·로그·명령 인자에 남기지 않는다. 출력에 `| sed 's/github_pat_[A-Za-z0-9_]*/[hidden]/g'`.
- 모양: `sudo bash -c 'export GITHUB_TOKEN=$(sed -n "s/^GITHUB_TOKEN=//p" /etc/seoks/secrets.env | tail -n1); git -c credential.helper= -c "credential.helper=!f(){ echo username=x-access-token; echo password=\$GITHUB_TOKEN; }; f" clone -q https://github.com/hangseokemail-spec/<id>.git /root/<id>-work' 2>&1 | sed 's/github_pat_[A-Za-z0-9_]*/[hidden]/g'`
- `sudo --preserve-env`·`sudo env VAR=…`로 넘기지 않는다(기록에 남음). 토큰이 이 저장소를 못 읽으면(새 저장소는 토큰 목록에 없음) 선생님께 "깃허브 Seoks Server 토큰에 `<id>` 저장소를 더해 주세요" 부탁 — 그동안은 base64로 파일을 넣는다.

## 3. Caddy에 주소 더하기 (항상 이 순서)
1. 백업 `sudo cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak.$(date +%m%d-%H%M)`
2. 새 설정을 `/tmp/Caddyfile.new`에(기존 내용 + 새 블록, root 파일이면 `| sudo tee`).
3. 검사 `sudo caddy validate --config /tmp/Caddyfile.new --adapter caddyfile` → "Valid configuration"일 때만.
4. 적용 `sudo cp /tmp/Caddyfile.new /etc/caddy/Caddyfile && sudo systemctl reload caddy`(restart 아님).
- 맨 위 전역 설정(`http_port 18080`, `auto_https disable_redirects`)과 각 블록의 `disable_http_challenge`는 지우지 않는다(80번은 구구탑).

## 4. 임시 주소로 확인
- `curl -s -o /dev/null -w '%{http_code} ssl=%{ssl_verify_result}\n' https://<id>.3-34-169-45.sslip.io/` → `200 ssl=0`. 기존 주소들(gugutop·blockpang·chilgyo·paldomarble .seoks.app)도 200인지 한 번씩.
- 끝나면 `systemctl is-active caddy gugutop`이 모두 active인지.
- 크롬으로 임시 주소를 열어 첫 화면이 뜨는지 한 번 본다(휴대폰용이면 좁은 창으로도).

## 5. 선생님께 DNS 부탁 (새 앱일 때 — 여기서 멈춘다)
아래를 그대로 선생님께 드리고 기다린다.
```
앱을 서버에 올렸어요. 임시 주소: https://<id>.3-34-169-45.sslip.io (지금 열려요)
정식 주소를 붙이려면 Cloudflare(seoks.app)에 하나만 넣어 주세요:
  종류 A · 이름 <주소이름> · 값 3.34.169.45 · 프록시 끔(회색 구름)
넣으신 뒤 이 대화에 "DNS 했어"라고 말씀해 주시면, 정식 주소를 확인하고 전략실(지휘 본부)에 알리기까지 하겠습니다.
```
- 업데이트(주소가 이미 있음)면 DNS 부탁 없이 바로 7로.
- 선생님이 고른 이름이 제안한 이름과 다를 수 있다(예: paldo → paldomarble). "DNS 했어"를 들으면 실제 이름부터 확인하고, 다르면 Caddy 블록 주소 줄에 그 이름을 3절 순서로 덧붙인다.

## 6. 정식 주소 확인 ("DNS 했어" 뒤)
- 서버(Lightsail 웹 터미널) 또는 크롬으로:
  - `dig +short <주소이름>.seoks.app A` → `3.34.169.45`
  - `curl -s -o /dev/null -w '%{http_code} ssl=%{ssl_verify_result}\n' https://<주소이름>.seoks.app/` → `200 ssl=0`
- 인증서가 아직이면 20초~2분 기다려 다시(`sudo journalctl -u caddy --since '-3min' | grep -i 'certificate obtained'`). 5분이 지나도 안 되면: A 레코드 값·**프록시 끔(회색 구름)** 을 선생님께 다시 확인 부탁하고, 편지에는 임시 주소를 쓰고 `확인 필요: 정식 주소 인증서` 한 줄을 넣어 그대로 보낸다(본부가 이어서 본다).
- 크롬으로 정식 주소를 열어 첫 화면이 뜨는지 본다.

## 7. 편지 내용 모으기 (대화·저장소 CLAUDE.md에서)
등록 틀 13칸 + 자료 목록. **키·비밀번호·입장 암호 값, 아이 이름·학년·학교는 쓰지 않는다**(키는 이름만).
1 이름(한글) · 2 한 줄 소개(25자 안팎, 아이들이 하는 게임이면 그렇게) · 3 섹션(보통 놀이 — 금융·놀이·사람·생명·서재 중) · 4 누가 쓰나(가족·학생·누구나) · 5 실행 주소(정식 주소) · 6 저장소(owner/이름, 공개 여부, 브랜치 — 없으면 '서버만') · 7 종류(화면만 / 서버 필요) · 8 정기 작업(없음 또는 시각과 할 일) · 9 필요한 키 이름(값 금지) · 10 잠금(없음 / 입장 암호 / 숨김) · 11 표지(파일 경로, 또는 '본부가 그려 줘' + 게임 캐릭터·배경 그림 경로) · 12 바뀐 점(업데이트일 때 — 버전과 무엇이 바뀌었는지) · 13 서버 포트(쓰면 번호·서비스 이름).
그리고:
- **자료 목록**: 이 앱이 쓰는 그림·음악·목소리·영상. 힉스필드·수노로 만든 것은 본부가 자동으로 모으니 "힉스필드·수노: 프롬프트 앞 [앱 이름] 붙임"(안 붙였으면 대략 만든 날짜·시간)만. 그 밖의 것(GPT 웹·일레븐랩스·직접 그림·코드로 그린 그림)은 줄마다 `서버 파일 경로 | 한 줄 설명 | 쓰는 화면 | 공개(가능·가족만·안 됨)`. 남의 캐릭터를 닮은 그림·아이 얼굴·이름이 든 것은 `안 됨`.
- **가판대 단추**: 아이들 전체 화면 게임이면 "단추 넣지 않음"(본부 규칙), 아니면 "넣어도 됨".

## 8. 전략실에 편지 보내기 — 1순위 깃허브, 2순위 서버 우편함
편지 모양(둘 다 같음):
```
# <앱 이름> <등록|업데이트 vX.Y> — 홈페이지 카드·공용 자료실

- 보낸 곳: <id>
- 받는 곳: hq
- 급함: 즉시
- 할 일: 선생님 지시("전략실에 알려"). 아래 등록 틀로 ① 계정 B 앱 표·우편함 등록 ② seoks.app 홈페이지(가판대) 카드 등록·갱신 ③ 공용 자료실 목록에 이 앱 자료가 들어갔는지 점검해 주세요.
- 읽을 파일: <저장소 CLAUDE.md 경로 또는 없음>
- 마감: 없음

## 등록 틀
1 … 13 …

## 자료 목록
…

## 가판대 단추
…

## 가판대 카드
- 카드 굵은 줄: <30자 안 — 숫자·규모 위주>
- 카드 작은 줄: <30자 안 — 어디서·어떻게>
- 카드 요약: <핵심을 완결된 한 문장, 80자 안팎 — 무엇이고 왜 해 볼 만한지. 말줄임표·"~를 다룹니다"·버전 소식만은 안 됨. 아이들 앱은 해요체>
- 한 줄 소개: <40자 안>
```
**`## 가판대 카드` 칸은 이 낱말 그대로 반드시 넣는다**(12/5 석스님 — 서버가 그대로 카드에 올린다. 업데이트 편지에 빠지면 되묻는 편지가 오고, 새 앱은 조용히 빠진다). 바뀐 게 없는 작은 고침이면 `카드 문구: 그대로` 한 줄. 규칙 원본 허브 `core/signal/README.md` 2-1절.
**① 깃허브(기본 — 서버 터미널이 필요 없다)**: 허브 저장소 `hangseokemail-spec/hangseokemail-spec.github.io`(공개)의 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-<id>-<등록 또는 업데이트>.md`. **게임 업데이트 편지는 `core/signal/game/inbox/`로**(게임 개발팀, 12/24 석스님 — 카드 칸은 거기서도 읽힌다). 새 게임 등록은 카드·주소가 필요하니 hq로 보내고 게임 개발팀에도 한 줄.
- 대화에 깃허브 연결이 있으면 `add_repo`(push)로 붙여 그 파일 하나만 커밋·푸시(`git pull --rebase` 먼저, 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com). 허브의 다른 파일은 고치지 않는다.
- 없으면 크롬으로 `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/new/main/core/signal/hq/inbox` → 파일 이름 칸에 `<YYYYMMDD-HHMM>-<id>-등록.md` → 본문 붙여 넣기 → "Commit changes"(main에 바로).
- 1분 뒤 그 주소에 파일이 보이면 끝. 공개 저장소라 키·비밀번호·아이 이름·학교는 절대 쓰지 않는다(비공개가 필요하면 ②로 `- 비공개: 예`).

**② 서버 우편함(터미널이 열릴 때, 또는 비공개 편지)**: `/srv/seoks/mailbox/in/<id>/<YYYY-MM-DD-HHMM>-<등록 또는 업데이트>.md`.
- 한글 편지는 작업 공간에서 써서 `gzip|base64` → 터미널에서 `echo … | base64 -d | gunzip > 파일`, `sha256sum` 확인. 다 쓴 뒤 저장(쓰는 중 15초는 안 옮겨짐), 64KB 안.
- 1~2분 뒤 `ls /srv/seoks/mailbox/in/<id>/sent/`에 옮겨졌는지. `held/`로 갔으면 키처럼 보이는 글자가 있다는 뜻 — 빼고 다시 쓰고 원본은 지운다.
- 권한이 막히면(Permission denied) 1~2분 기다렸다 다시(서버가 스스로 고침). 그래도 막히거나 터미널이 안 열리면(CLIENT_TOO_MANY) 기다리지 말고 ①로 보낸다.

## 9. 답장 받기
- 지휘 본부 답장은 깃허브 `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/tree/main/core/signal/<id>/inbox` 와 그 안 `done/`에 온다(서버 우편함 `out/<id>/`에도 같은 것이 복사됨). 보통 몇 분~2시간.
- 이 대화든 다음 대화든 **시작할 때 그 두 곳에서 지난번보다 새 파일(이름의 날짜)부터 읽고**, 마지막으로 읽은 파일 이름을 앱 저장소 `HQ_NOTES.md` 맨 위 `마지막으로 읽은 본부 편지:` 줄에 적는다. 터미널이 열려 있으면 `out/<id>/`에서 읽은 것을 `out/<id>/read/`로 옮긴다.
- 답장에 앱이 할 일(표지 파일 경로 보내기, 자료 다시 올리기 등)이 있으면 그대로 하고 다시 편지.

## 10. 선생님께 보고
짧게 세 줄: 정식 주소(열림 확인) · 지휘 본부에 보낸 편지(깃허브 또는 우편함, 파일 이름) · 남은 일(있으면 선생님 몫 따로 표시).

## 지킬 것
- 원래 계획에 없던 설치·포트 열기·되돌릴 수 없는 일은 선생님께 먼저. 요청받은 배포·Caddy 추가는 바로.
- 비밀번호·입장 암호·토큰은 묻지도, 넣지도 않는다(선생님이 직접 `sudo seoks-secret <이름>` 등으로).
- 그림·음악은 공용 자료실(드라이브 `AI/공용 자료실`, 시트 「공용 자료실 목록」)에서 먼저 찾고, 새로 만들면 힉스필드 프롬프트·수노 제목 맨 앞에 `[앱 이름]`. 남의 캐릭터를 닮은 그림·아이 얼굴·이름은 공개 사이트에 쓰지 않는다.
- AWS 로그인은 선생님이 직접 한다. 서버 재시작·전체 업데이트(apt upgrade)는 하지 않는다(구구탑이 멈춤). 서버에 명령을 넣기 전에 무엇을 하는지 한 줄로 알리고, 점검은 읽기 전용부터.
- 확인은 GET 상태 코드로 한다(구구탑은 HEAD에 401을 돌려준다). 앱 화면에 버전 표시가 있는지 올리기 전에 본다.
- 정기 작업(cron·타이머)은 직접 만들지 않고 편지로 요청한다. 새 포트는 허브 `core/runner/ports.md`와 겹치지 않게 고르고 편지 13번 칸에 적는다.
- 홈페이지 카드·표지·섹션은 지휘 본부 몫이다 — 허브의 다른 파일은 고치지 않는다. 주소·이름 바꾸기, 앱 내리기, 돈 드는 일, 새 키는 선생님 확인 뒤.
- 이번에 바꾼 것(서버 폴더·서비스·포트·Caddy 블록)은 앱 저장소 `CLAUDE.md`에 적고, 끝나면 스킬 seoks-handover로 인수 카드를 남긴다.

원본: 허브 `core/skills/seoks-app-upload/SKILL.md`. 옛 스킬 seoks-hq-report·app-launch·aws-server-deploy는 2026-12-22 여기로 합쳤다(우편함은 seoks-hq-contact).
