# 계정 B 관리판 — 지휘 본부가 계정 B 앱도 맡는다 (2026-11-29 19:41 선생님 결정)

선생님 말씀: "계정 b쪽도 너가 다 관리하자. 그쪽은 주로 개별적인 앱을 만들긴 할 텐데 어차피 … 유료 계정, api, 저장소 등이 모두 동일하니까 너가 관리할 수 있을 거야. 그쪽도 필요하면 너가 연락할 수 있게 장치를 마련해 놓고."
13:11 "계정 B 사라짐" 결정은 이것으로 바뀐다. 계정 B는 주로 **개별 앱(게임 등)을 만드는 작업실**로 남고, 관리(규칙·등록·연락·공용 자원)는 지휘 본부(계정 A 「Seoks App(통합 전략팀)」)가 한다. 규칙을 바꿀 때는 이 파일만 고친다.

## 1. 같이 쓰는 것 (계정만 다르고 자원은 하나)
- **자료 지도(12/3)**: 새 기능·새 앱을 만들 때는 먼저 `core/data/CATALOG.md`(자료 지도)를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청(허브 `core/signal/hq/inbox/`) — B 앱도 같다(데이터 풀 `core/data/`, 원천 요청은 서버 우편함이나 신호줄로).
| 자원 | 무엇 | 계정 B가 쓰는 법 |
|---|---|---|
| GitHub | `hangseokemail-spec` 계정 하나 | 앱 저장소는 이 계정에. 허브 저장소에는 직접 쓰지 않는다(편지로) |
| 서버 | AWS `gugutop-aws`(3.34.169.45), 앱 폴더 `/opt/<앱>/` | 자기 앱 폴더·포트·서비스만. 새 포트는 등록 편지 13번 칸에 |
| 주소 | `<앱>.seoks.app`(Cloudflare) | 새 주소는 편지로 요청 — 지휘 본부가 붙인다 |
| 그림·음악 | 힉스필드·수노(같은 계정), 드라이브 `AI/공용 자료실` | `core/assets/README.md` — 프롬프트 맨 앞에 `[앱 이름]` |
| 키·API | 서버 `/etc/seoks/secrets.env`(이름만 주고받음) | 새 키가 필요하면 편지에 **이름만** — 값은 선생님이 넣는다 |
| 홈페이지 | seoks.app 놀이 탭 카드 | 등록·업데이트는 편지(등록 틀) — 지휘 본부가 카드·표지를 맡는다 |

## 2. 연락 장치 — 1순위 깃허브, 2순위 서버 우편함 (11/29 20:15 선생님 "너희들끼리 대화할 창구를 확실하게 열어")
선생님이 말을 나르지 않는다. 서버 터미널(Lightsail 웹 콘솔)은 동시 접속 한도(CLIENT_TOO_MANY)·로그인 풀림이 있어서 **깃허브를 기본 창구**로 한다(같은 GitHub 계정 — 계정 B 크롬에 로그인돼 있음).

**① 깃허브 (기본)** — 허브 저장소 `hangseokemail-spec/hangseokemail-spec.github.io`(공개)
- **B → 본부**: `core/signal/hq/inbox/<YYYYMMDD-HHMM>-<앱 id>-<짧은 제목>.md`에 편지를 커밋한다. 방법 둘 중 되는 쪽:
  - Claude 대화에 깃허브 연결이 있으면 `add_repo`(push)로 붙여 파일을 커밋·푸시(`git pull --rebase` 먼저, 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com).
  - 아니면 크롬으로 `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/new/main/core/signal/hq/inbox` 를 열어 파일 이름 칸에 `<YYYYMMDD-HHMM>-<앱 id>-<제목>.md`, 본문에 편지, "Commit changes"(main에 바로).
  - 서버가 1분 안에 보고, `급함: 즉시`면 신호 수신기가 몇 분 안에 처리한다.
- **본부 → B**: 지휘 본부가 `core/signal/<앱 id>/inbox/`에 쓴다(서버 우편함 `out/<앱>/`에도 같은 것이 복사된다). 서버 다리가 처리하면 `inbox/done/`으로 옮겨지므로 **B는 `inbox/`와 `inbox/done/` 둘 다**에서 지난번에 읽은 것보다 파일 이름(날짜)이 새 편지를 읽는다. 주소: `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/tree/main/core/signal/<앱 id>/inbox`. 마지막으로 읽은 파일 이름은 그 앱 저장소 `HQ_NOTES.md` 맨 위 `마지막으로 읽은 본부 편지:` 줄에 적는다.
- 공개 저장소다 — 키·비밀번호·아이 이름·학교는 쓰지 않는다. 비공개가 꼭 필요하면 서버 우편함에 `- 비공개: 예`로.

**② 서버 우편함 (터미널이 열릴 때)** — `/srv/seoks/mailbox/`
- B → 본부 `in/<앱>/<YYYY-MM-DD-HHMM>-제목.md`, 본부 → B `out/<앱>/`(읽은 것은 `out/<앱>/read/`). 틀·금지는 `core/runner/mailbox/README.md`(우편함 뿌리에 사본).
- 권한: 그룹 `seoks-mail`(ubuntu·seoks). 11/29 20:15 bootstrap 재실행으로 그룹이 `seoks`로 덮인 일이 있어, 서버 다리(mailbox-bridge)가 돌 때마다 그룹·권한을 스스로 되돌린다(1~2분). 그래도 막히면 깃허브로 "우편함 권한 막힘" 편지를 보낸다.

**공통**
- 편지 틀: `# 제목` / `- 보낸 곳: <앱 id>` / `- 받는 곳: hq` / `- 급함: 즉시 | 다음 정기` / `- 할 일: …` / `- 읽을 파일: …` / `- 마감: …`.
- **B 대화는 시작할 때마다** ① 깃허브 `core/signal/<앱 id>/inbox/`(+`done/`)의 새 편지, ② 터미널이 열려 있으면 `out/<앱>/` 순서로 읽는다.
- **서버를 안 쓰는 B 앱**도 깃허브 창구를 그대로 쓴다.
- **인수 카드(11/30 08:53 선생님 "계정 A가 끝까지 남는다")**: B 대화는 작업을 멈출 때마다 스킬 seoks-handover로 앱 저장소 `HANDOVER.md`를 갱신한다(계정 A 이어받기 대비 — `core/b/TAKEOVER.md`, 스킬 원본 `core/b/skills/seoks-handover/SKILL.md`). 선생님 수정 요청은 같은 저장소 `FEEDBACK.md`에 한 줄씩(스킬 3-1절).
- **새 B 앱**: 깃허브 `core/signal/hq/inbox/`(또는 우편함 `in/<새이름>/`)에 등록 편지 → 지휘 본부가 `routes.json`에 `via: mailbox`로 더하고(그러면 `core/signal/<새이름>/inbox/` 답장 폴더가 생김) 아래 3절 표에 한 줄.
- 지휘 본부가 B 앱 저장소를 직접 고칠 수도 있다(같은 GitHub). 고치기 전에 그 앱에 편지로 알리고, 그 저장소의 CLAUDE.md를 따른다.

## 3. 계정 B 앱
| 앱 | 우편함 이름 | 서버 폴더 | 주소 | 비고 |
|---|---|---|---|---|
| 구구탑 | gugutop | /opt/gugutop | gugutop.seoks.app | 가족 전용·입장 암호. 저장소 hangseokemail-spec/gugutop(비공개) |
| 블록팡 | blockpang | /opt/blockpang | blockpang.seoks.app | 11/29 v2.2.1 '팡팡 순위'로 이름 바꿈·끝 보너스 없앰(카드 글 고침). **저장소 없음** — 11/30 블록팡이 만들어 달라 함(선생님 몫: github.com/new 비공개 + Claude 깃허브 앱 대상). 생기면 본부가 편지 20261130-0933(done/)의 인수 카드·지침을 HANDOVER.md·CLAUDE.md로, HQ_NOTES.md 새로 |
| 칠교 놀이 섬 | chilgyo | /opt/chilgyo | chilgyo.seoks.app | v2.4. **저장소 없음** — 선생님 몫(위와 같은 방법). 생기면 칠교가 직접 커밋(인수 카드는 그동안 칠교 프로젝트 문서 맨 위) |
| 팔도유람 마블 | paldo | /opt/paldo | paldomarble.seoks.app | **저장소 없음** — 선생님 몫(11/30 09:40 신호 수신기 회신) |
| 명화 탐정(명화 틀린그림 찾기) | art | /opt/art/app(코드)·/opt/art/data(기록) | art.seoks.app(임시 art.3-34-169-45.sslip.io) | 11/29 20:10 등록·21:26 v1.0 출시·21:56 v1.1(서양 59판 더해 107판) 편지 → 가판대 놀이 탭 카드(신호 수신기). Node 서버 127.0.0.1:18120, systemd `art`(사용자 art), Caddy 블록 추가. 저장소 hangseokemail-spec/art(비공개, main — 11/29 생김, CLAUDE.md·HQ_NOTES.md·HANDOVER.md). 계정은 앱 안 가입. 11/30 v1.2('가족 순위'→'대전 순위', 꾸미기 아이템)·v1.3(같은 아이디 두 기기 막음·결과 문구)·v1.4 운영. 서버 자동 배포 통로: 12/4 02:55 선생님 승인 → 실행기 작업 `art-deploy`(10분, VERSION 비교 → 백업·복사·필요할 때만 npm ci·재시작 → 상태 확인·실패 시 되돌림, core/runner/art_deploy/). root 도우미 설치 한 줄(`sudo bash /srv/seoks/hub/core/runner/art_deploy/install.sh`)은 선생님 몫 |
| 오목 별빛 대모험 | omok | /opt/omok/www(정적) | 카드 seoks.app/omok/ · 서버 임시 omok.3-34-169-45.sslip.io | 11/29 20:22 등록. 저장소 hangseokemail-spec/omok, 파이어베이스 omok-byeolbit(무료) |
| 데스크 마스코트 | deskmascot | (서버 안 씀) | (없음 — 윈도우 exe zip) | 11/29 20:25 등록. 가판대 카드 없음. 남의 캐릭터 닮은 그림은 가족판에만. 저장소 hangseokemail-spec/deskmascot(비공개, 11/30 생김 — v1.9 소스·CLAUDE.md·HANDOVER.md·HQ_NOTES.md) |
| 단골 책방 | dangol | (서버 안 씀 — 허브 `dangol/` 정적, 자료 vault.json 암호화) | seoks.app/dangol/ (가판대 서재 카드) | 12/3 07:25 등록(신호 수신기). 프로젝트 「만화, 판타지 소설, 도서 추천앱」, 예약 일 20:41(trig_01DqtKhMAWMr9xX85MLfEXME). 영상 탭 착수 — 원천 TMDB·KOBIS(서버 비밀값, 12/3) |
| 몬스터 사냥 | monster-hunt | (아직 없음) | (아직 없음 — 비공개 아티팩트 시험판) | 12/3 11:42 등록(드라이브 지시서 → 신호 수신기). 폰 세로 액션 몬스터 게임, 웹 타격감 시험판 v0.1(1:1 AI 대전·콤보·필살기·히트스톱·진동). 저장소·서버·가판대 카드는 선생님이 방향 정한 뒤. 받는 길 드라이브 `AI/Seoks App/회신함/monster-hunt/` |
| 몽글시티(옛 솔내·힐링 경제 게임) | mongle(옛 maeul) | /opt/mongle/app(코드)·/opt/mongle/data(기록, secret.key 스스로 만듦) | mongle.seoks.app(임시 mongle.3-34-169-45.sslip.io) | 12/3 12:21 등록, 15:05 v0.1, 17:34 몽글시티로 이름 변경(돈 단위 '몽')·v0.1.5 그래픽 개편, **17:53 배포·17:55 등록 편지(선생님 "일단 올려봐") → 가판대 놀이 탭 카드(신호 수신기)**. Node.js+ws+SQLite+Phaser 3, 127.0.0.1:18200, systemd `mongle.service`(사용자 mongle), Caddy 블록 mongle.seoks.app. 저장소 hangseokemail-spec/mongle(비공개, main). 가족 멀티플레이 경제 체험(직업 17종·세금·금리·주식·부동산, 채널 4명·초대 코드, 부모 중앙은행 모드), 밤 21~07시 마을 잠듦. 힉스필드 그림 125장·수노 음악 4곡 공용 자료실 등록. 카드 요약은 아직 안 옴(회신으로 요청) |
| 헌터 필드(옛 생활 속 몬스터 잡기) | city-monster | /opt/city-monster/www(정적, root 읽기만) | hunter.seoks.app(임시 city-monster.3-34-169-45.sslip.io) | 12/3 16:15 등록·18:05 v0.4·20:05 v2.0(주소 이름 hunter — 선생님)·**20:40 v2.1 등록 편지 → 가판대 놀이 탭 카드(신호 수신기)**. 전용 저장소 없음(그 세션이 만들 권한 없음) — 허브 `city-monster/`가 원본, 서버가 /etc/cron.d/city-monster-sync로 10분마다 rsync. Caddy 블록 `hunter.seoks.app, city-monster.3-34-169-45.sslip.io`, 새 포트·서비스 없음. 힉스필드 스프라이트 41장·360° 배경 4장(약 77크레딧). 아이들 전체 화면 게임이라 가판대 단추 없음 |

## 4. 계정 B가 혼자 하는 것 / 본부에 묻는 것
- 혼자: 자기 앱 코드·화면·게임 내용, 자기 서버 폴더 안 배포, 힉스필드·수노로 자료 만들기(프롬프트 앞 `[앱 이름]`), 멈출 때마다 인수 카드(`HANDOVER.md`) 갱신. 새 게임 시작·업데이트 때 `core/b/GAME_PLAYBOOK.md`를 먼저 읽고 '늘 넣는 것'을 처음부터 넣는다. 선생님 수정 요청은 앱 저장소 `FEEDBACK.md`에 한 줄씩(스킬 seoks-handover 3-1절).
- 편지로(본부가 처리): 홈페이지 카드 등록·변경, 새 주소, 새 포트, 공용 자료실 목록에 없는 것 올리기, 다른 앱과 겹치는 일.
- 선생님 확인 뒤(본부가 여쭘): 돈이 드는 일, 새 키·계정, 앱 내리기, 이름·주소 바꾸기.
- 키·비밀번호·아이 이름·학교는 편지·저장소·시트 어디에도 쓰지 않는다.
- **대화 중 선생님 메시지(12/3 maeul 알림)**: 계정 B에서 보조 에이전트가 도는 동안 선생님이 메시지를 보내면 그 에이전트가 멈춘다. 요구가 계속 나오는 일(게임 기획 등)은 덧붙일 것을 다 받은 뒤 선생님이 '시작'이라고 하면 그때 보조 에이전트를 돌린다. 멈췄으면 받은 것까지 합쳐 다시 돌린다.
- **질문은 그릴미 방식(12/3 maeul 알림)**: 선생님께 물을 때는 한 번에 하나씩, 제 추천 답을 함께. 계정 B에 grill-me 스킬이 없어 원본을 `core/b/skills/grill-me/SKILL.md`에 두었다(계정 A와 같은 판) — 선생님이 계정 B 설정 › 스킬에 올리면 된다. 올리기 전에도 같은 방식으로 묻는다.

## 5. 앱이 올라오면 — 흐름과 지휘 본부 접수 절차 (2026-11-29 19:44 선생님)
**카드 요약은 앱이 쓴다(2026-12-02 선생님)**: 「전략실에 알리기」 편지 등록 틀에 **14 카드 요약**(앱이 직접 쓴 핵심 한 문장, 80자 안팎, 완결된 문장, 말줄임표·"~를 다룹니다" 금지, 아이들 게임은 해요체)을 꼭 넣는다(2026-12-03 선생님 재지시 — 빠진 등록 편지는 끝난 것으로 치지 않고 되묻는다). 업데이트 편지도 바뀐 점이 있으면 새 카드 요약을 함께.
흐름: **계정 B 스킬 「앱 올리기」**(seoks-app-upload — 깃허브 저장소·AWS 서버·임시 주소 확인, 선생님께 DNS 부탁) → **선생님 DNS 등록** → **계정 B 스킬 「전략실에 알리기」**(seoks-hq-report — 정식 주소 확인, 등록 틀 13칸·자료 목록 편지를 `in/<앱>/`에 `급함: 즉시`) → **지휘 본부 접수**(아래). 두 스킬 원본은 claude.ai 프로젝트 「Seoks App(통합 전략팀)」 문서와 선생님께 드린 zip.

지휘 본부(신호 수신기·주문서 실행기·지휘 본부 대화 누구든)가 등록·업데이트 편지를 받으면:
1. **정리**: 이 파일 3절 표에 한 줄(새 앱이면 `routes.json`에 `via: mailbox`, 이름·폴더·주소·포트), 포트는 서버 포트 장부에. 저장소가 있으면 그 `HQ_NOTES.md`에 받은 날짜 한 줄. `core/b/TAKEOVER.md` 앱 표에도 한 줄. ('인수카드' 편지가 오면 TAKEOVER.md 표만 갱신한다.)
2. **가판대 등록**: 허브 CLAUDE.md 5절(스킬 「가판대 등록」 seoks-hub-register) 그대로 — `projects.json` 한 덩어리(섹션·표지 SVG — '본부가 그려 줘'면 게임 그림을 보고 그림), **편지의 '카드 요약'을 그대로**(본부가 따로 쓰지 않음 — 없으면 앱에 요청하고 요약 칸 비워 둠, 2026-12-02 선생님), CLAUDE.md 3절 표·README 읽는 곳 표, 배포(seoks.app) 뒤 실제 주소 확인. 업데이트면 카드 문구·표지만 바꾼다. 아이들 전체 화면 게임은 가판대 단추를 넣지 않는다.
3. **공용 자료실 점검**: 시트 「공용 자료실 목록」에 `[앱 이름]`이 붙은 힉스필드·수노 줄이 들어왔는지(밤 정리 전이면 그 자리에서 이 앱 것만 더함), 편지의 '그 밖의 자료'를 `drive:`/서버 경로로 한 줄씩, 공개 칸(남의 캐릭터·아이 얼굴은 `안 됨`) 확인.
4. **답장**: `core/signal/<앱>/inbox/`에 한 장(한 일·정식 카드 주소·앱이 할 일) → 서버 `out/<앱>/`로 간다. 선생님께 PushNotification 한 줄 "<앱> 등록 — 가판대 <탭> 카드, 자료 N줄". 선생님 확인이 필요한 일(돈·키·이름 바꾸기)이 섞였으면 그 부분만 남기고 회신에 적는다.
