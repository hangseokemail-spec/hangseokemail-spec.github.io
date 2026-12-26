# 허브 저장소 — 여기서 일하는 모든 Claude에게

이 저장소에는 가판대(seoks.app 홈)와 여러 앱·지휘 본부 자료가 함께 있다. 이 파일은 **누구에게나 맞는 규칙**만 담는다. 나머지는 하는 일에 맞는 것 하나만 더 읽는다(2026-12-22 — 가판대 지침 39KB가 모든 세션에 실리던 것을 나눔).

| 하는 일 | 먼저 읽을 것 |
|---|---|
| **가판대**(맨 위 폴더의 `index.html` `hub.js` `home.js` `projects.json` `summaries.json` `icons/` `market/` `play/` `people/` `bio/` `library/` `tools/`)·프로그램 등록 | **고치기 전에 `tools/GUIDE.md`를 처음부터 끝까지**. 다른 문서에 적힌 '허브 CLAUDE.md 0~6절'은 모두 그 파일의 절 번호다 |
| `chart/` `stock/` `dangol/` `wealth/` `radar/` `brief/` 등 앱 폴더 | 그 폴더의 지침(`chart/CLAUDE.md`·`stock/CLAUDE.md` …). 다른 작업의 앱은 고치지 않는다 |
| **게임**(구구탑·블록팡·오목·칠교·팔도유람·명화 탐정·몽글시티·헌터 필드 `city-monster/`·비트 팡팡·새 게임) | `core/game/README.md` — 지휘는 게임 개발팀(game, 12/24 석스님) |
| **게임이 아닌 아이용 앱**(배우기·읽기와 쓰기·습관·그리기와 만들기·기록) | `core/kids/README.md` — 아이 앱 개발팀(kids, 12/24 석스님) |
| 계정 B 실행기 | `core/b/CHANNEL.md` |
| 그 밖의 지휘 본부 일 | `core/NOW.md` → `core/WIKI.md`에서 필요한 절만 → `core/projects/hq.md` 해당 줄 |

## 꼭 지킬 것
- **금융 앱의 기본 모토**(12/23 석스님 "이게 기본 모토야"): 금융 앱에서 판단하거나 의견을 쓰기 전에 `core/future/MOTTO.md`를 읽는다. 이미 와 있는 미래를 먼저 찾고, 해자와 실적으로 확인한다. 앱마다의 방식은 그대로 둔다.
- **한국어로만** 쓴다 — 보고, 진행 설명, 작업 목록, 커밋 메시지. 호칭은 석스님(선생님). 석스님이 보시는 글(작업실·텔레그램 포함)은 구체적으로 쓰고, **AI끼리만 보는 글**(편지 본문·일감·하위 에이전트 지시)은 언어와 형식이 자유다(12/24 석스님 — `core/projects/hq.md` 공통 규칙 「석스님이 보는 글은 구체적으로, AI끼리는 자유롭게」).
- **공개 저장소다.** 키·비밀번호·보유 종목·비중·계좌·가족·개인 정보는 어디에도 쓰지 않는다. 비공개 내용은 seoks-ledger.
- **올리기 전에 반드시 `git pull --rebase`.** 서버와 여러 세션이 함께 고친다. 커밋 신원: `git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit …`
- **겹치지 않게**: 일을 시작하기 전에 `python3 core/tools/claim.py take <작업키> --by "<누가>"`. 화면·설정을 바꾸기 전에는 `python3 core/tools/decision_guard.py check`.
- **아침 발행 창**(화~토 04:20~08:45)에는 허브 `chart/`·`desk/`·`core/bridge`와 금융 앱 저장소에 쓰지 않는다(급한 고침만).
- **선생님께 일을 넘기지 않는다.** 설정·예약·지침은 알아서 고치고, 보고는 한 일과 결과만. 선생님만 할 수 있는 일(로그인 등)만 한 번 짧게. 문제를 말할 때는 구체적인 대안을 함께 낸다.
- **사람이 읽을 글과 화면 문구는 스킬 「석스 글 거르기」로 거른 뒤 내보낸다**(12/23 석스님, 번역체 금지): `core/skills/seoks-writing/SKILL.md`. 적어도 `python3 core/skills/seoks-writing/check.py scan <파일>`의 막음 0.
- **자료·그림을 새로 만들기 전에** `core/data/CATALOG.md`(자료 지도)와 `core/assets/README.md`(공용 자료실)를 먼저 본다. 그림·동작·캐릭터 시트·음악 등은 만든 것 하나하나 모두 만든 쪽이 바로 공용 자료실에 모으고 적는다(12/25 석스님, 모든 AI 공통).
- **글은 처음부터 경제지 말투로**(12/23 석스님) — 쓰기 전에 `core/polish/STYLE.md`(기사체·총평은 사설체·금융 아닌 앱은 제 말투), 올리기 전에 `python3 core/polish/plain.py --diff`에 걸린 문장을 쓴 사람이 고친다.
- **화면·게임·발표·신문을 만들거나 고치기 전에 「디자인 뱅크」에서 꺼낸다**(12/24 석스님 "내가 만드는 모든 곳에 적용되는게 포인트"): `python3 core/design/study/pick.py --work 게임/놀이판`. 쓰는 법 `core/design/study/꺼내쓰기.md`.
- **화면을 고쳤으면 내보내기 전에 화면 문을 통과시킨다**(12/24 석스님 "내보내기 전에 점검해"): `node core/ui/gate/gate.js <앱>`. 비공개 시안도 `call --dir <폴더>`로 똑같이. 통과하지 못한 금융 앱의 화면은 배포되지 않고 앞 화면이 남는다. 쓰는 법 `core/ui/gate/README.md`. **한 앱의 모든 탭은 같은 높이에서 끝나고, 그 높이를 내용으로 채운다**(빈칸을 넣거나 글을 잘라 맞추지 않는다, 같은 문서 「탭 높이」).
- **화면의 글**은 공용 `core/ui/textfit.js`로 짠다(양쪽 정렬 + 글자 사이 고르게, 12/10 석스님 "앞으로 모든글 적용"). 화면 맨 아래 스크립트 줄을 지우지 않는다. 쓰는 법 `core/ui/README.md`.
- **GPT·제미나이는 무조건 CLI로**(12/20 10:54 석스님) — 순서는 스킬 seoks-cli-agents(`core/skills/seoks-cli-agents/SKILL.md`).
- **새 버전이 나오면 말 없이도 더 나은 지능으로 바꾸고, 점검하고, 나온 오류는 바로 고친다**(12/22 05:43 석스님, 상시) — 원문·절차 `core/models/README.md` 0절, 지금 모델 이름은 `core/models/roles.json` 등급으로 읽는다.
- **토큰 아끼기**: 큰 파일은 `grep -n`으로 자리를 찾아 그 근처만 읽고, 같은 내용을 여러 문서에 되풀이해 적지 않는다(규칙은 한 곳, 나머지는 가리키기).
- 고친 뒤에는 그 앱의 시험을 돌리고, 올린 뒤 실제 주소에서 한 번 더 본다.
