# 석스 가판대 — 이 저장소에서 가판대를 고치는 Claude에게

> 2026-12-22 허브 맨 위 `CLAUDE.md`에서 옮겨 왔다(글·절 번호 그대로). 다른 문서의 '허브 CLAUDE.md n절'은 이 파일의 n절이다. 모두에게 맞는 규칙은 맨 위 `CLAUDE.md`.

> **2026-12-24 12:54 석스님이 새 첫 화면을 고르심(가장 새것 — 이 파일의 옛 카드·표지·접기·갈래 단추 설명보다 우선).** 11:17 "접기를 안해도 되게.. 탭을 두고 구분 … 원하는걸 빠르게 찾을 수 있는", 12:36 "잡지는 이 형식(책꽂이)이 좋은데 다른 게임 탭 같은건 안어울리는데" 뒤의 결정. 디자인은 디자인팀(design)이 맡고, 가판대 관리는 그대로 지휘 본부.
> - **탭마다 모양이 다르다**(`hub.js`의 함수 이름): 읽을거리(`shelf: read`)는 책꽂이 `books`, 도구는 책장 칸 `bays`, 놀이는 만화 칸 `comic`, 사람은 책상 위 물건 `desk`, 생명은 서열 한 장 `sheet`, 전체와 찾기는 갈래별 이름 목록 `index`. 오늘 = 안 본 새 호(최근 것이 앞표지) + `projects.json` `dock` 여덟 앱.
> - **2026-12-24 17:39 석스님**: 유리 물건으로 다시 그린 판은 접고 그림은 이 판 그대로 살린다. 다듬은 것만 적으면 ① 비율은 디자인 뱅크의 잡지를 재어 둘로 맞춘다(18:02 석스님 "디자인 뱅크를 참고해서 약간만 조정"): 앞표지와 작은 칸은 잡지 한 쪽(0.733), 금융과 서재의 그림 칸은 펼친 두 쪽(1.465)에 가깝게. 오늘의 책등 폭은 높이의 0.31배, 남는 폭은 앞표지 몫 ② 금융과 서재는 이름 아래 `tile.about` 한 줄(책등은 아래 두 줄, 끊을 자리에 `\n`). 새 앱은 `about`을 꼭 적는다 ③ 생명은 늘리지 않고 잡지 한 쪽 비율로 가운데 ④ 금융과 서재 칸은 길게 눌러(마우스는 바로) 끌면 나머지가 비켜선다 ⑤ 'AI 잘 쓰는 법' 표지는 디자인팀이 그린 나무 카드 상자에 `01`만 얹었다. 위가 빈 표지 그림에는 `tile.hush`를 켜면 가림막 없이 이름과 설명만 얹힌다.
> - **만화 칸의 그림은 제 칸 밖으로 나가지 않는다**(12/24 23:11 석스님 "이거 배치 제대로..막 튀어나오고 이럼 안됨"). 크기와 자리는 `hub.js` `comic`이 셈한다: 캐릭터(`fg`)는 이름 아래, 기울어진 두 변 사이에 온전히 들어가는 가장 큰 크기. 배경에 인물이 그려져 있으면 `keep` [그림 폭, 높이, 왼쪽, 위, 오른쪽, 아래](픽셀)에 꼭 보여야 할 자리를 적는다. 그 둘레에 여유가 없으면 바탕을 넓힌 그림을 `tall`에 둔다. 이름은 모든 칸이 같은 크기이고 좁은 칸은 띄어쓰기 자리에서 두 줄이 된다. 휴대폰에서 게임 수가 홀수면 `lead`를 켠 게임이 넓은 칸 하나를 차지한다. 옛 `pop`은 없앴다.
> - **접는 칸, 갈래 단추, 큰 무지개 제목, 카드 요약 문단, 3:4 표지는 없다.** 앱이 늘면 칸이 나뉘어 늘 한 화면을 채운다. 다시 넣지 않는다.
> - **앱마다 `tile` 한 칸이 겉모습의 원본**이다(없으면 이름과 `accent` 색만 나온다): `line` 짧은 한마디 · `img` 그림(`/icons/tile/`, webp 200KB 아래) · `wide` 넓은 칸용 · `spine` 좁은 책등용 · `fg` 앞에 선 캐릭터(투명 배경, 빈 둘레는 잘라 낸다)와 `ratio` 그 그림의 가로÷세로 · `slim`·`slimRatio` 키가 큰 칸에 쓸 세로로 쌓은 캐릭터 · `tall`·`keep` 배경에 인물이 그려진 그림(아래 만화 칸 줄) · `bg` 바탕색 · `tone` 글자(`light`·`dark`) · `pos` 그림 중심 · `face` 제호 글꼴(serif·song·batang·black·jua·hyeon·bagel·pen·gaegu·play) · `lock` 자물쇠 · `find` 찾기말 · `draw` `hub.js` `DRAW`의 그래프 이름 · `obj` 책상 위 물건(photo·map·slab·board) · `below`·`fit`·`airy`·`top`·`closeup` 그림 놓는 법. 앱의 진짜 그림이나 제 그래프를 쓴다.
> - 잠긴 앱은 `tile.lock`을 켜고 이름과 그림에 내용(종목·숫자·아이 이름·장소)을 쓰지 않는다. 자산관리사 그림은 넷으로 똑같이 나눈 모양일 뿐이다.
> - **크기와 여백(12/24 13:28 "약간의 여백이 있어야 … 아이콘이 너무 커서 부담", 13:39 "위에 글씨를 좀 더 키워줘 … 황금 비율.. 중간 정도로")**: 둘레 여백과 배수는 `hub.js` `MX`·`MY`·`FS`·`POP`·`OBJZ` 한 줄. 탭 글자 34와 곁글자 21, 머리 높이 89, 칸 사이 8·13·21, 책꽂이와 도구의 나눔 0.382와 0.618을 지킨다. 도구 이름은 그림 아래 흰 자리에 쓴다.
> - **오늘 탭의 책꽂이는 안 본 새 호만**(11/28 결정). 다 읽으면 "새 호를 다 읽으셨어요"와 `dock` 여덟 앱.
> - **게임이 열둘을 넘으면** 자주 여는 여섯(휴대폰 넷)만 만화 칸, 나머지는 아래 작은 칸에 모두(`minis`). 연 횟수는 그 기기에만(`seoks-hub-open-v1`).
> - 순서는 탭 `order`(놀이는 `subs`의 갈래가 한 줄씩). 보는 사람이 바꾸려면 '순서 바꾸기'나 길게 누르기 — 그 기기에만(`seoks-hub-order-v1`). 새 호는 빨간 서표, '모두 읽음'과 큰 제목("매일 한 뼘씩, 세상 읽기. Directed by Seoks")은 전체 탭 맨 아래.
> - 옛 주소 `#market/read`·`#market/tool`·`#play/…`는 그 탭으로 열린다. 탭 전용 주소 다섯 곳에는 그 탭과 '‹ 가판대'만 있다.
> - **`index.html`이나 `hub.js`를 고치면 `python3 tools/copy_tabs.py`** — 다섯 쪽 복사와 꼬리표(`?v=`)를 한 번에 맞춘다.
> - 옛 화면은 `tools/old/gapandae-20261224/`에 있다. 되돌리려면 그 `index.html`·`hub.js`를 맨 위로 옮기고 `python3 tools/copy_tabs.py`(`projects.json`은 그대로 두어도 된다). `tools/check.py`·`core/runner/ui_probe.py`는 새 화면을 재는 것이라 그 커밋 앞 것으로 함께 되돌린다.

> **2026-11-28 16:37 선생님 결정(최종)**: seoks.app 맨 위는 **옛 가판대 디자인 그대로**(index.html·hub.js), 탭만 **오늘(=안 본 새 호, 예전 '새로 나온 것') · 금융 · 놀이 · 사람 · 생명 · 서재 · 전체 · 설정** 순서로 바꿈(호기심 탭은 11/29 Seok's Question 폐간으로 없앰)(projects.json `tabs`와 각 프로그램 `tab`). 금융 = brief·globaldaily·seokonomy·radar·guru13f·lab·wealth·retire(12/12 석스님 — 「하루 1장 글로벌 리서치」(globaldaily) 카드를 더해 8장이 되어 탭 안 갈래 읽기(brief·globaldaily·seokonomy·guru13f)·도구(radar·lab·wealth·retire)로 나눔. 리포트 내용이라 석스님만 열리는 서버 주소 https://research.seoks.app/(비밀번호, 12/12 16:16 아티팩트에서 옮김)로 연결, 카드·표지에 내용 없음 / 12/10 석스님 — 자료실(shelf) 카드 내리고 「구루들의 생각」(guru13f) 되살림, /shelf/→/radar/ / 12/8 17:06 석스님 — Stock 개인 탭을 「노후 설계」 카드로 / 12/8 15:23 석스님 "가판대에 올리고 비번 걸어" — 자산관리사 카드, 표지 자물쇠·'비공개', 앱은 Stock 계정 비밀번호로 잠김. 이 카드만 '홈에 내 장부 두지 않음'의 예외 — 카드엔 숫자 없음 / 12/8 13:05 석스님 — Stock 백테스트·전략 찾기를 자료실에서 빼 「전략 실험실」 카드로, 2026-12-08 석스 브리프 창간으로 옛 bridge·news·seokonomy·guru13f·stock·chart 6장을 3장으로 — Stock·13F·TOP100은 자료실 안으로, 풍향계·Picker는 브리프 Wind·Chart 탭으로. 앱·수집은 그대로 운용) / 놀이 = ururung(12/24)·kkook(12/24)·gugutop·blockpang·omok·chilgyo·paldo·art·mongle·hunter·beat(11/29 21:59 선생님 결정으로 결·모둠결을 사람 탭으로 옮겨 6장 한 줄 — 12/3 몽글시티로 7장, 같은 날 헌터 필드로 8장, 12/4 비트 팡팡으로 9장 — 12/3 20:43 선생님 결정으로 탭을 늘리지 않고 탭 안 갈래 퍼즐·함께·도전 + 접힌 목록) / 사람 = gyeol·modum·album·travel(12/18 석스님 — 「여행 지도」 잠긴 카드, 앱 안 비밀번호, 표지 icons/travel-cover.webp = 지도 그림만·가족 사진 없음 / 12/18 석스님 — 「성장 앨범」 잠긴 카드, 표지 icons/album-cover.webp = 힉스필드·제미나이·GPT 시안 중 GPT안, 실제 인물 없음, 주소는 앨범 샘플 아티팩트 → 서버 앨범 주소 생기면 바꿈) / 생명 = bioinfo / 서재 = nova·dangol·aimanual·workroom(12/18 석스님 — 「AI 작업실」 잠긴 카드, 실적 레이더와 같은 비밀번호 / 16:45 산책을 둘로 나눔, 16:58 잡지를 서재로 합침 — 선생님 결정; 바이오스는 11/29 폐간으로 뺌). **섹션 전용 주소** `market/` `play/` `people/` `bio/` `library/` = index.html 복사본(`magazine/`은 /library/로 넘기는 한 쪽짜리, `curious/`는 11/29 질문 폐간으로 지움)에 `<html data-scope="탭 id">`·`<base href="/">` — hub.js가 그 탭 하나만 보여 줌(index.html을 고치면 다섯 복사본도 같이 고친다). hub.js를 고치면 여섯 페이지의 `<script src="hub.js?v=…">` 꼬리표도 바꾼다(seoks.app은 js를 4시간 캐시). 잠깐 있었던 편집지형 새 홈(home/)과 /stand/는 지웠다. 홈에 '내 장부'는 두지 않는다(잠금은 각 앱 안 특정 탭). 3절 표의 '탭' 칸은 옛 이름이니 위 배치가 우선.

https://hangseokemail-spec.github.io/ 는 석스님(선생님)이 만든 것을 한 화면에 모아 보는 페이지다.
처음부터 끝까지 읽고 그대로 따른다. 문서는 셋뿐이다: 이 지침(규칙·지금 실린 것), README.md(형식·동작·읽는 곳), claude.ai 프로젝트 「Seoks App(통합 전략팀)」의 `claude/가판대-인수인계서.md`(선생님 결정 이력·남은 일만, 짧게). 운영 메모는 2026-11-26에 없앴다(README로 옮김).

**관리 주체(2026-11-26 선생님 결정)**: 가판대는 이제 **Seoks 통합 지휘 본부**(claude.ai 프로젝트 「Seoks App(통합 전략팀)」)가 직접 관리한다. 옛 프로젝트 「석스 가판대」에서는 더 작업하지 않는다. 예약 「가판대 요약 쓰기」는 2026-12-02 껐다 — 요약은 각 앱이 직접 써서 넘긴다(5절 '요약').

> **(2026-12-24 새 첫 화면에서 갈래 단추는 없앴다. `shelf`는 그대로 원본 — 정보지는 책꽂이, 도구는 책장 칸으로 나뉘어 한 화면에 함께 보인다. 아래는 옛 기록.)** **2026-12-22 13:36 석스님 "가판대를 정보지와 이걸 활용할 수 있는 도구로 나눠서 볼 수 있게" — 정보지·도구 스위치.** 프로그램마다 `shelf` 칸이 원본이다: `read` 정보지(펼쳐서 읽는 것) · `tool` 도구(직접 눌러 답을 얻는 것) · `play` 놀이. **새 카드는 `tab` 바로 아래에 `shelf`를 꼭 적는다**(안 적으면 일정이 있는 것은 정보지, 없는 것은 도구로 보여 카드가 사라지지는 않음). 한 앱이 둘 다면 주로 하는 일 쪽으로 넣고, 읽는 글과 도구의 주소가 다르면 카드를 둘로 나눈다. **안쪽 탭(갈래 단추)은 금융과 놀이에만 있고 모양은 하나다**(12/22 석스님 "탭을 넣는건 금융과 놀이만.. 이 둘의 버튼을 통일시켜") — 금융은 `split:"shelf"`, 놀이는 `subs`, 둘 다 `hub.js` `paintSubs`가 같은 단추(이름+장 수, 첫 단추 '모두')로 그린다. 서재·전체·다른 탭에 다시 넣지 않는다. 모양은 제목의 무지개색이 옅게 비치는 유리 버튼(석스님이 고름, "좀 더 색을 투명하게.. 연하게", 글씨 진하기는 그대로) — CSS는 여섯 `index.html`의 `/* 안쪽 탭(갈래 단추)` 자리에 똑같이. 어두운 버튼·색 아이콘 단추·표지 묶음은 퇴짜라 다시 내지 않는다. 크기는 위 메뉴 막대가 크고(글자 18px) 갈래 버튼이 작다(높이 38px·글자 14.5px, 12/22 석스님 "위에 메뉴 단추의 크기를 좀 더 키워주고 아래 연하게 채워진 단추의 크기를 줄여줘"). 버튼은 작아도 누르는 자리는 `.hit`로 45px 이상. 금융은 `start:"read"`(정보지 먼저). 고른 쪽은 그 기기에만 기억(`seoks-hub-shelf-v1`). 바로 가는 주소: `/#market/read` `/#market/tool` `/market/#market/tool`. 갈래 안에서도 카드는 최대 6장, 나머지는 접힌 목록. 안내 줄은 탭 `notes`(`all`·`read`·`tool`). 금융의 옛 `subs`(읽기·도구 목록)는 없앴다. 놀이 탭의 `subs`는 그대로. `rank:true`인 탭과 `subs` 탭만 자주 쓴 순서로 줄 세운다.

## 0. 범위 — 이 지침은 맨 위 폴더의 가판대 파일에만 해당한다
- 가판대 파일: `index.html` `market/` `magazine/` `play/` `people/` `bio/` `library/`(섹션 전용 주소 — index.html 복사본) `hub.js` `home.js` `projects.json` `summaries.json` `manifest.webmanifest` `icons/` `tools/` `README.md` `CLAUDE.md` `tools/GUIDE.md` `.nojekyll`
- 같은 저장소의 `question/`(Seok's Question — 2026-11-29 폐간, 코드 창고로만 남김·seoks.app 배포에서 뺌) `stock/`(Seok's Stock) `chart/`(Seok's Picker — 예전 이름 Seok's Chart) `ai-guide/`(AI 잘 쓰는 법) `dangol/`(단골 책방)은 **다른 작업의 앱**이다. 가판대 작업은 그 폴더를 고치지 않고(단골 책방 단추 한 줄만 예외), 그 앱 작업은 각 폴더의 지침을 따른다(stock은 `stock/CLAUDE.md`, chart는 `chart/CLAUDE.md`).
- `wealth/`(석스 자산관리사 — 2026-12-08, 비공개·noindex, 12/8 15:23부터 금융 탭 잠긴 카드)도 지휘 본부 몫의 다른 앱이다. 가판대 작업은 고치지 않는다. 보유·비중은 화면 코드·저장소 어디에도 쓰지 않는다(모두 Stock 계정 금고 안).
- `core/`(수집·휴장일·신선도 감시·통합 계획서 PLAN.md·Bridge 협의체와 모델 엔진)·`desk/`(Seok's Bridge)와 `.github/workflows/core-*.yml`·`bridge-model.yml`도 같은 지휘 본부 소유다. 다른 앱은 `core/STATUS.md`의 자기 줄만 고친다.
- 다른 작업이 가판대 파일을 고칠 수 있는 곳은 둘뿐: `summaries.json`에 자기 호의 요약 한 줄, `projects.json`에 자기 프로그램 등록 한 덩어리.

## 1. 꼭 지킬 것
- 새 기능·새 앱을 만들 때는 먼저 `core/data/CATALOG.md`(자료 지도)를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청(허브 `core/signal/hq/inbox/`) (2026-12-03 O-hq-자료지도 — 가판대 표지·카드에 숫자를 쓸 때도 같다).
- 그림·음악·목소리·영상(표지 그림 포함)은 `core/assets/README.md` — 공용 자료실(드라이브 AI/공용 자료실, 목록 시트 「공용 자료실 목록」). 새로 만들기 전에 목록에서 먼저 찾는다(2026-11-29).
- 본문 문단은 공용 `core/ui/textfit.js` 한 줄로 짠다(양쪽 정렬 + 줄마다 글자 사이 고르게, 2026-12-10 석스님 "앞으로 모든글 적용") — 화면 맨 아래 스크립트 줄을 지우지 말 것, 자간·양쪽 정렬을 따로 흉내 내지 않음. 쓰는 법 `core/ui/README.md`. 가판대 판(`#stand`)은 이름과 그림뿐이라 건너뛴다(12/24). 자산관리사·석코노미·브리프·실적 레이더 화면도 같은 줄.
  - (옛 화면) **12/12부터 가판대도 `data-all`**(`textfit.js?v=4 data-all data-chars=".sm" data-skip=".cvwrap,.st"`) — 표지·아래 상태 줄은 빼고, 카드 큰 글(`.hl`)은 4절 원칙(낱말 안 쪼갬·두 줄 고르게)대로 `data-textfit="off"`(hub.js). 카드 이름(`.name`)은 말줄임표 대신 감기. 올리기 전 `python3 core/ui/audit_textfit.py --url / --sizes 세로,가로,폰` 들쭉 0 + `tools/check.py`.
- **한국어로만** 쓴다 — 보고, 진행 설명, 작업 목록, 커밋 메시지, 하위 에이전트 지시까지.
- **새 버전이 나오면 말 없이도 더 나은 지능으로 바꾸고, 점검하고, 나온 오류는 묻지 않고 바로 고친다(12/22 05:43 석스님, 상시 규칙)** — 원문·절차 허브 `core/models/README.md` 0절, 지금 모델은 `core/models/roles.json` 등급으로 읽는다.
- **올리기 전에 반드시 `git pull --rebase`.** 이 저장소는 stock 시세 갱신(하루 몇 번 자동 커밋), stock·question 작업, 주간지(SEOKONOMY) 채팅이 함께 고친다.
- 커밋 신원: `git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit …`
- 공개 저장소다. 키·비밀번호·개인 정보는 어디에도 쓰지 않는다.
- **선생님께 일을 넘기지 않는다.** 설정·예약·지침은 알아서 고치고, 보고는 한 일과 결과만. 선생님만 할 수 있는 일(로그인 등)만 한 번 짧게 말한다.
- 문제를 말할 때는 **구체적인 대안**을 함께 낸다(선생님 기본 요청).
- 고친 뒤에는 `python3 tools/check.py <고친 탭>`, 올리기 직전에 `python3 tools/check.py` 전체를 한 번 돌리고, 올린 뒤에는 실제 주소에서 한 번 더 본다(서버 deploy-site가 푸시를 알아채 seoks.app에 몇 분 안에 반영). 아래 6절(토큰 아끼기)을 따른다.
- 선생님 결정이나 남은 일이 바뀌면 같은 작업 안에서 프로젝트 문서 `claude/가판대-인수인계서.md`의 그 줄만 고친다(대화에 프로젝트 도구가 있을 때). 지침·README 내용을 인수인계서에 되풀이해 적지 않는다.

## 2. 파일과 동작
| 파일 | 하는 일 |
|---|---|
| `projects.json` | 탭(`tabs`), 칸 순서(`groups`), 프로그램 목록(`projects`), 큰 제목(`headline`·`credit`), 미국 휴장일(`usMarketClosed`). **새 프로그램은 여기에 한 덩어리만 더한다.** |
| `hub.js` | 열 때마다 각 프로그램의 목록 JSON을 직접 읽어(캐시 없이) 최신 호 카드를 그린다. 20분마다·화면에 돌아올 때 다시 읽는다. 어댑터: `index`(목록 JSON) · `seoks-wind` · `guru13f` · `stock` · `chart`(Chart의 `data/top10.json`) · `hub`(hub.json 한 개) · `static`. `source.stack`(최대 8)이면 최근 호마다 카드(`id--2`…)를 늘린다 |
| `index.html` | 모양(CSS)만. 칸 자리는 `hub.js`가 화면 크기에 맞춰 계산한다(폭 600px 아래 휴대폰, 세로가 긴 태블릿, 넓은 화면) |
| `summaries.json` | `프로그램 id → 호 키 → 핵심 한 문장`. 호 키는 `python3 tools/latest.py`가 알려 준다 |
| `home.js` | 이전·가판대 단추. **금융 앱은 머리줄 모드**(12/22 석스님 "링크로 넘어가면 이전으로") — `data-head`·`data-head-into`, 링크로 넘어오면 '‹ 브리프'처럼 돌아갈 곳이 가판대 앞에 뜬다. 새 앱을 더하면 파일 안 `NAMES`에 이름 한 줄. 그 밖의 앱은 떠 있는 단추(끌어서 옮기기). 고치면 `?v=`를 모두 올리고 `node tools/test_home.mjs` |
| `tools/latest.py` | 프로그램마다 최신 호 키와 요약 유무(summaries.json 기준) — 앱이 요약을 빠뜨렸는지 볼 때만 |
| `tools/check.py` | 기기 11가지 × 탭마다 이름 넘침, 누르면 다른 앱이 열리는 곳, 44px보다 작은 칸, 빠진 그림, 못 읽은 자료, 빠진 앱을 본다(1분쯤). 탭 이름을 주면 그 탭만, `--all`이면 좋음 줄까지. 화면은 `/tmp/hub_check/` |
| `tools/copy_tabs.py` | 맨 위 `index.html`을 탭 전용 주소 다섯 곳에 옮기고 `hub.js?v=`를 새로 붙인다 |

브라우저 저장(기기마다 따로, 서버로 안 보냄): `seoks-hub-seen-v1`(어느 호까지 눌러 봤나) · `seoks-hub-tab-v1`(마지막 탭, sessionStorage에도) · `seoks-home-pos-v1`(단추 자리) · `seoks-home-hint-v1` · `seoks-hub-order-v1`(탭마다 보는 사람이 정한 앱 순서) · `seoks-hub-items-v2`(지난번에 읽은 최신 호 자료 — 다음에 열 때 바로 그리려고).
호 키: 목록형은 `날짜|라벨`(예 `2026-11-21|제7호`), 풍향계는 미국장 날짜, 13F는 분기 말 날짜, 도구·게임은 없음(읽음 표시 없음).

## 3. 지금 실린 것 (2026-11-26)
| 탭 | id | 이름 | 주소 | 주기(projects.json `schedule`) | 누가 발행 |
|---|---|---|---|---|---|
| 금융 | brief | 석스 브리프 | /brief/ | 화~토 08:30(`usMarket`, 서버 brief-lock 08:20 → brief-release 08:27, 창간호 12/8만 다 고친 뒤 공개) — `hub` 어댑터 `core/brief/hub.json`(release.py가 `summary`·`cover`=/icons/brief-cover.svg를 직접 넣음) | Seoks 통합 지휘 본부(`brief/`·`core/brief/`, 2026-12-08 창간 — 옛 bridge·news·풍향계·chart 화면을 한 판으로) |
| 금융 | globaldaily | 하루 1장 글로벌 리서치(카드 이름 「글로벌 리서치」) | https://research.seoks.app/ (서버 Caddy, 비밀번호 — 아이디 seoks) | 매일 06:00 무렵 — `hub` 어댑터 `core/research/hub.json`(날짜만 — 12/16 석스님 "안 읽었으면 안 읽었다고.. 새로 나왔다고 알림", 서버 research-hub가 만듦, 읽음은 `?seen=globaldaily.<날짜>`로도), 표지 `icons/global-daily-cover.webp`(Higgsfield), `noAI`. 전략실 예약 「하루 1장 글로벌 리서치」(trig_01PCsHVr48T51gWWTntb11Dv, 05:47)가 비공개 seoks-ledger `research/www/sheets/`에 한 장 더함 → 서버 research-sync가 복사 | 지휘 본부(12/12 석스님 "듀엣한테 전달 받아서 너가 관리해" — duet 채널 「글로벌-리서치-브리핑」에서 넘겨받음, 옛 아티팩트는 보관) |
| 금융 | seokonomy | 석코노미 | /seokonomy/(옛 /news/seokonomy/는 MOVED가 넘김) | 일 07:00(12/12 석스님 — 토 10:00에서 옮김) — 12/13 새 제1호까지 `static` 표지, 그 뒤 `index` 어댑터 `core/seokonomy/issues/index.json` | Seoks 통합 지휘 본부(예약 ④ 토 08:35 제작 → seokonomy-lock 일 06:50·release 일 06:57) |
| 금융 | guru13f | 구루들의 생각 | /guru13f/ | 분기(`quarter`, lagDays 45 — 13F 2·5·8·11월 중순 갱신) — `guru13f` 어댑터(stats.json·names_ko.json), 표지 `guru` 그림, 카드 날짜 칸 '공시 기준일'(13F 분기 말) | 13F 앱(hangseokemail-spec/guru13f). **12/10 석스님 결정(실적 레이더 합치기 협의체)**으로 자료실(shelf) 카드를 내리고 되살림 — 옛 /shelf/는 배포 `MOVED`가 /radar/로 넘김(shelf 파일·`icons/shelf-cover.svg`는 그대로). TOP100은 /top100/ 그대로(레이더와 합치기는 2주 차) |
| 금융 | lab | 전략 실험실 | /stock/?only=lab#backtest | 언제든 — `static`, 표지 `icons/lab-cover.svg`(overlay) | Seok's Stock(`stock/`)의 백테스트·전략 찾기 두 탭만 여는 모드(`?only=lab` — stock `js/app.js` LAB, 개인 탭·로그인 창 숨김). 12/8 등록 |
| 금융 | retire | 노후 설계 | /stock/?only=retire#plan | 언제든 — `static`, 표지 `icons/retire-cover.svg`(해와 우상향 곡선 — 12/8 17:19 자물쇠 뺌) | Seok's Stock(`stock/`)의 목표·노후·리포트 세 탭만 여는 모드(`?only=retire` — 내 자산은 자산관리사 몫이라 숨김, 백테스트·전략 찾기 숨김). 누구나 가입해 들어오고, 입력은 Stock 계정 저장소(구글 Apps Script, 비밀번호로 암호화)에 남아 다음에도 그대로. 12/8 17:06 등록, 17:19 석스님 "자물쇠 없애주고 내 자산도 없애줘 … 아이디 비번 치고 오면 데이터베이스에 기록해 놨다가 다음에도"
| 금융 | regime | 시장 국면 | /regime/ | 화~토 06:44·07:54, 매일 18:25(서버 `regime-daily`) — `static`, 표지 `icons/regime-cover.svg` | regime 앱(프로젝트 「최고의 금융 앱 개발」, 이 저장소 `regime/`·`core/regime/`). 12/22 등록. 카드 문구는 앱 편지 그대로, 머리에 '‹ 가판대' 링크가 있어 떠 있는 단추 없음(12/22 화면 개편) |
| 금융 | ta | 타점 | /ta/ | 화~토 아침 갱신(서버 `ta-build` 06:50·07:55) — `static`, 표지 `icons/ta-cover.svg`(신호등·가격선) | ta 앱(프로젝트 「최고의 금융 앱 개발」, 이 저장소 `ta/`). 12/22 등록. 카드 문구는 앱 편지 그대로, 떠 있는 가판대 단추는 `ta/index.html`에 있음 |
| 금융 | fund | 펀더멘털 저울 | /fund/ | 화~토 09:05, 매일 17:50(서버 `fund-daily`) — `static`, 표지 `icons/fund-cover.svg` | fund 앱(프로젝트 「최고의 금융 앱 개발」, 이 저장소 `fund/`). 12/22 등록, `shelf` 도구. 머리에 '‹ 가판대' 링크가 있어 떠 있는 단추 없음 |
| 금융 | pb | 석스 콜 | /pb/ | 화~토 09:25, 매일 18:40(서버 `pb-board`) — `static`, 표지 `icons/pb-cover.svg`(비중 막대, 종목 없음) | pb 앱(프로젝트 「최고의 금융 앱 개발」, 이 저장소 `pb/`·`core/pb/`). 12/22 등록, 같은 날 19:22 석스님이 이름을 「석스 콜」로 정함(옛 이름 사 말아). 카드 문구는 앱 편지 그대로(수익을 약속하는 말 금지). 머리에 '‹ 가판대' 링크가 있어 떠 있는 단추 없음 |
| 금융 | wealth | 자산관리사 | /wealth/ | 언제든 — `static`, `noAI`, 표지 `icons/wealth-cover.svg`(자물쇠·'비공개') | Seoks 통합 지휘 본부(`wealth/`) — Seok's Stock 계정 비밀번호로 잠김(로그인 안 하면 탭·도구 숨김, 둘러보기 없음). 카드·표지에 보유·숫자 쓰지 않음. 12/8 15:23 등록 · 12/10 단순화 → 같은 날 2판(장부·세 입력·서버 판단·앱 안 백테스트·알림 — 탭 넷: 계좌·올리기·기록·백테스트, 정본 비공개 장부 `wealth/db`, `/api/wealth/book`) |
| 금융 | map | 금융 앱 노선도 | /map/ | 언제든 — `static`, `lock`(다른 금융 앱과 같은 비밀번호 `/api/radar/login`), 그림은 `hub.js`의 `DRAW.map` | 「금융 앱 노선도 관리하기」 스레드 — 내용은 비공개 장부 `finance-map/`, 고치는 법 `core/map/README.md` |
| 금융 | radar | 실적 레이더 | /radar/ (12/17 석스님 — 옛 화면 없애고 새 틀 /radar/v3/ 하나로, 회사 상세 /radar/v3/c/<티커>.html·어닝콜 #p5·일정 #f1·어닝콜 모음 #f4) | 언제든(실적 시즌마다 카드 갱신 — 시총 50위 + AI 체인 8개사, 검색 105곳) — 화면은 누구나, **어닝콜 해석(준비 발언 요지·질의응답 풀이)만 비밀번호**(석스님 12/8 08:49 "기기 기억하게" — 서명 쿠키 1년, 해시만 둠) · 12/9 20:46 석스님 "어디서든 옵션에 api키 넣으면 되게 … 비번만 맞추면" — Claude API 키·풀이 모델은 설정(⚙)에서 한 번 넣으면 서버 금고(서비스 state 폴더 `radar_opt.json`, 0600)에 하나만 두고 모든 기기가 같이 씀, 화면엔 끝 네 글자만). 해석은 `seoks.app/api/radar/*` → Pages 함수(`core/radar/cf_functions`) → 서버 `seoks-radar-api`(127.0.0.1:8830, `core/radar/server/install.sh`) | Seoks 통합 지휘 본부(`core/radar/` — 공개판 `radar/index.html`은 `core/radar/v2_build.py`·`v2/render.py --qa-api /api`로 만듦, 비공개 원본 seoks-ledger `radar/`). 12/8 등록 |
| (내림 12/8) | bridge·news·seokonomy(옛)·guru13f·stock·chart | 옛 금융 카드 6장 | /desk/ /news/ /seoks/ /chart/ → /brief/(배포 때 `core/tools/deploy_cf.py` `MOVED`가 index.html만 넘김 쪽으로 — 받는 쪽 파일이 묶음에 있을 때만, 저장소 파일·data는 그대로) | — | 2026-12-08 석스 브리프 전환(RUNBOOK 판정 11, 갈래 wip/brief-switch를 08:22 brief-switch가 합침). summaries.json 줄은 기록으로 둠. 옛 화면 파일 정리는 12/21 |
| (내림 12/2) | seoks | 증시 풍향계 → Bridge Wind 탭 | /desk/#wind (원본 /seoks/ 운용 유지) | 화~토 06:30(11/28 선생님 결정, 예전 06:20), `usMarket` | seoks 저장소 |
| (폐간) | bios | 바이오스 | (없음 — /bios/는 홈으로 넘김) | — | **2026-11-29 선생님 결정으로 폐간** — projects.json에서 뺌(summaries.json 줄은 기록으로 둠), 예약 4개는 지휘 본부가 끔. 11:09 "지난호 주소도 다 없애줘"로 배포 묶음·deploy-site·신호줄에서도 뺌(주문 O-hq-바이오스폐간-2) |
| 과학 | nova | Nova | /nova/ | 금 22:00(`publishAt`) | Nova 예약(nova 저장소) |
| 과학 | bioinfo | 바이오인포 매뉴얼 | /bioinfo-manual/ | 언제든(수업용 실습 매뉴얼 20주제, 104단계마다 영상·시뮬레이터 22종, 물어보기 단추 — 12/4 등록 편지로 명부·숫자 갱신) | bioinfo-manual 저장소 |
| AI | aimanual | AI 잘 쓰는 법 | /ai-manual/ | 언제든(카드 49장·원칙·프롬프트 350개·매뉴얼) | ai-manual 저장소(2026-12-24 옛 `ai-guide/`와 합침. `/ai-guide/`는 새 앱으로 이어 주기만 함) |
| 서재 | reading | 독서기록장 | https://book.seoks.app/ (AWS 서버) | 언제든(아이디로 들어감) — `static`, `lock`. 그림은 `icons/tile/reading.webp`와 길게 서는 책등 `reading-long.webp`(12/25 14:56 석스님 "길게") | 아이 앱 개발팀. 서버 book.service(18430), 코드는 비공개 |
| 서재 | workroom | AI 작업실 | /workroom/ | 언제든(잠김 — 실적 레이더·자산관리사와 같은 비밀번호 `/api/radar/login`, 기기 1년. 아이패드 가로 한 장, 상태는 서버 `workroom-state`가 `core/workroom/build_state.py`로 2분마다 — 공개 허브 기록만) — `static`, `noAI`, 표지 `icons/workroom-cover.webp`(Higgsfield, lock) | 프로젝트 「워크 스페이스 구축」(이 저장소 `workroom/`·`core/workroom/`). 12/18 등록. 머리에 '‹ 가판대' 링크가 있어 떠 있는 단추 없음 |
| (폐간) | question | Seok's Question | (없음 — /question/·/curious/는 홈으로 302) | — | **2026-11-29 선생님 결정으로 폐간**(토큰이 많이 든다고 하심, 12:51 "호기심 탭 없애주고.. 가판대에서 질문 다 지워줘. 이거 폐간") — projects.json에서 호기심 탭·카드를 뺌(summaries.json 줄은 기록으로 둠), `curious/` 지움, 배포 묶음 `CLOSED`(core/tools/deploy_cf.py)로 주소 닫음. 허브 `question/` 폴더는 지우지 않음(선생님 몫) — 주문 O-hq-질문폐간 |
| 사람 | gyeol | 결 | /gyeol/ | 언제든(성향 검사 도구 — 3.11: 내 결·관계·'미래 엿보기'(오늘·주·달·2027 총평), 해석 먼저·근거는 접기) | gyeol 저장소(계정 B 프로젝트 '결', 12/4 등록 편지). AI 풀이는 앱 서버 결 AI 중계(gyeol-ai, 127.0.0.1:8820, 서버는 앱 몫) |
| 사람 | modum | 모둠결 | /gyeol/modum/#/ | 언제든(결의 학교판, 조 짜기) | gyeol 저장소 `modum/` |
| 사람 | album | 성장 앨범 | https://album.seoks.app/ (AWS 서버, Caddy 비밀번호 잠금 — 12/18 앨범 샘플 아티팩트에서 바꿈) | 언제든 — `static`, `noAI`, 표지 `icons/album-cover.webp`(lock — 힉스필드 Soul Cinema·제미나이 Nano Banana 3·GPT Image 2.6 시안 셋 중 GPT안, 실제 인물 없음) | 프로젝트 「아이들의 성장 앨범」. 12/18 등록. 카드·표지에 아이 이름·사진·장소를 쓰지 않는다 |
| 사람 | travel | 여행 계획 세우기(옛 여행 지도) | https://travel.seoks.app/ (서버 core/travel, 12/20부터 누구나 보는 공개판 — 가족 기록은 뺌, 코스 저장·받기만 열쇠, 카카오맵) | 언제든 — `static`, `noAI`, 표지 `icons/travel-cover.webp`(lock — 한국 지도 그림과 쪽지만) | 프로젝트 「여행-후기-앱」. 12/18 등록. 카드·표지에 가족 사진·장소·날짜를 쓰지 않는다 |
| 사람 | dangol | 단골집(옛 단골 책방, 12/3 v2.1 이름 바꿈) | /dangol/ | 언제든(누구나 보는 맞춤 서가·별점만 열쇠·회원 로그인, 성인용, 서가는 매주 월요일·새 작품은 2주마다) | 이 저장소 `dangol/` 작업(원본은 선생님 드라이브) — 카드에 작품 이름은 쓰지 않는다 |
| 놀이 | gugutop | 구구탑 | https://gugutop.seoks.app/ | 언제든(가족 전용 · 입장 암호) | 구구탑 프로젝트(서버 설치·운영은 구구탑이 독립적으로 — 11/28 선생님 결정). 11/28 16:00 https 확인, 같은 날 옛 주소 http://3.34.169.45/ 에서 교체 |
| 놀이 | blockpang | 블록팡 | https://blockpang.seoks.app/ | 언제든(동물 젤리 친구 맞추기 퍼즐, 휴대폰용 — 11/28 19시 테트리스에서 새 판으로 바뀌어 카드·표지 갱신) | 구구탑 프로젝트(구구탑 서버에 올림, 서버는 구구탑 몫 — 11/28 선생님 요청으로 등록, O-hq-10). 11/28 19:09 blockpang.seoks.app 열려 주소 교체(옛 sslip.io 주소에서) |
| 놀이 | omok | 오목 별빛 대모험 | /omok/ | 언제든(초등학생 오목 게임) | omok 저장소 |
| 놀이 | chilgyo | 칠교 놀이 섬 | https://chilgyo.seoks.app/ | 언제든(칠교 퍼즐, v2.9 섬 9곳·그림 46가지 + 왕칠교 성(두 벌 14조각) 20가지·난이도 5단계·가족 대전·업적 64, 휴대폰용 — 12/5 자유 만들기 메뉴 뺌) | 칠교 앱 프로젝트(서버는 앱 몫) — 11/28 선생님 요청으로 등록. 아이들 전체 화면 게임이라 가판대 단추 없음 |
| 놀이 | art | 명화 탐정 | https://art.seoks.app/ | 언제든(명화 틀린그림 찾기, 대전 순위·도감, v1.9 155판 — 우리나라 67·동양 29·서양 59, 사조 20개, 탐정 모드 사건 5개(12/7 편지 1조가 12/4 v1.5~1.9·카드 문구 세트 편지로 갱신)) | 명화 탐정 앱(계정 B, 서버 /opt/art, 저장소 hangseokemail-spec/art 비공개, 서버는 앱 몫) — 11/29 21:26 등록 편지(신호 수신기)로 등록, 21:56 v1.1 편지로 판 수 갱신. 아이들 게임이라 가판대 단추 없음 |
| 놀이 | paldo | 팔도유람 마블 | https://paldomarble.seoks.app/ | 언제든(팔도 명소 33곳·40칸 보드게임, 방 번호로 최대 4명, 휴대폰용) | 팔도유람 마블 앱(서버는 앱 몫) — 11/29 선생님 지시로 등록(O-hq-팔도마블). 아이들 게임이라 가판대 단추 없음 |
| 놀이 | mongle | 몽글시티 | https://mongle.seoks.app/ | 언제든(가족 경제 놀이 — 채널당 4명·초대 코드, 직업 17종·세금·금리·주식·부동산, 밤 21~07시 마을 잠듦, 휴대폰용) | 몽글시티 앱(계정 B 프로젝트 「힐링 게임」, 서버 /opt/mongle·127.0.0.1:18200, 저장소 hangseokemail-spec/mongle 비공개, 서버는 앱 몫) — 12/3 17:55 등록 편지(옛 이름 maeul·솔내, 선생님 "일단 올려봐")로 등록. 12/4 v0.1.8(직업 7개·스승 견습·몽글 증권) 카드 문구 세트로 갱신(12/7 편지 1조), 지금 v0.1.8.3. 아이들 게임이라 가판대 단추 없음 |
| 놀이 | hunter | 헌터 필드 | https://hunter.seoks.app/ | 언제든(v4.6 제자리에서 몸을 돌려 싸우는 몬스터 사냥 — 우리 집 카메라 숨바꼭질·360° 전장(도전 전장 3곳 더함, 전장마다 초급·중급·고급)·하늘 비행, 몬스터 33·보스 12, 콤보 20·콤보 실험실, 전장 점수 순위판(앱 서버 127.0.0.1:18300 `/api/*`), 휴대폰용 — 12/4 v3.6 선생님 결정으로 걸어 다니기 뺌) | 헌터 필드 앱(계정 B 프로젝트 「생활 속 몬스터 잡기」, 원본 허브 `city-monster/`·서버 /opt/city-monster/www 정적, 서버는 앱 몫) — 12/3 20:40 등록 편지(신호 수신기)로 등록, 카드 요약은 편지 그대로. 표지 `icons/hunter-cover.svg`(앱의 성벽 360° 배경 + 성벽 골렘 보스 + 조준점). 놀이 탭 8장(탭 나누기는 선생님 확인 중). 아이들 게임이라 가판대 단추 없음 |
| 놀이 | beat | 비트 팡팡 | https://beat.seoks.app/ | 언제든(v2.0 리빌딩 — 고정 주인공 넷(사람 3 + 로봇 1)과 치는 팝 일러스트 리듬게임, 15곡·곡마다 레벨 1~10·커버 홈·뽑기·오늘의 곡, 휴대폰 세로 · 둘이서 대결은 태블릿·PC) | 비트 팡팡 앱(계정 B, 저장소 hangseokemail-spec/beat 비공개, 서버 /opt/beat/www 정적, 서버는 앱 몫) — 12/4 08:30 등록 편지로 등록, 갈래 '도전'. 12/5 v2.0 편지로 표지를 `icons/beat-cover-v2.jpg`(앱 키비주얼 game/img/v2/key.jpg를 3:4로 자름 — 옛 `beat-cover.svg`는 남김), 카드 문구는 card-sync가 반영. 아이들 게임이라 가판대 단추 없음 |
| 놀이 | ururung | 우르릉 사냥단 | https://ururung.seoks.app/ | 언제든(게임 개발팀, 휴대폰 세로 3D 액션, 12/24 등록. 그림을 바꿀 때는 파일 이름도 새로 짓는다(브라우저가 옛 그림을 4시간 들고 있음). 그림 `icons/tile/ururung*.webp`는 게임 캐릭터 시트로 새로 그림(`-ft`는 키 큰 칸용). 도전 줄 맨 앞, 휴대폰에서는 맨 위 넓은 칸) |
| 놀이 | plane | 종이비행단 | https://plane.seoks.app/ | 언제든(게임 개발팀, 휴대폰 세로 비행 슈팅, 12/25 등록. 그림은 게임 표지 「파란 하늘의 용」의 다람쥐·하늘·마을과 보스 종이 용을 합친 것) |
| 놀이 | kkook | 꼬옥! 이불공방 | https://kkook.seoks.app/ | 언제든(게임 개발팀, 아이들 블록 게임. 12/24 13:28 석스님 "왜 안보이지?"로 등록) |

## 4. 선생님이 정한 화면·글 원칙 (바꾸지 않는다)
- 제목 "매일 한 뼘씩, 세상 읽기." + 영화 크레딧처럼 "Directed by Seoks"(12/24부터 전체 탭 맨 아래). 딱딱하지 않게.
- **요약은 앱이 직접 쓰고 가판대는 받은 대로 전시한다(2026-12-02 선생님 "새로 제작한 앱이 요약 써서 너한테 주라고 하고..그거 받아서 가판대에 전시하자..가판대 앱이 따로 돌아서 요약하지 말고")** — 가판대·지휘 본부는 요약을 따로 읽고 쓰지 않는다. 앱이 지킬 원칙: 요약은 그 호 전체를 관통하는 핵심 생각을 완결된 한 문장으로 직접 쓴다.** "이런 내용이 들어 있어요"·"~를 다룹니다" 금지, 원문 문장 잘라 붙이기 금지, 결론으로 맺거나 질문으로 끝냄, **말줄임표로 끝내지 않음**. 제목을 되풀이하지 않는다. Nova는 해요체, 나머지는 한다체. 요약이 없으면 아무 문장이나 넣지 말고 비워 둔다.
- (2026-12-24 새 첫 화면으로 카드 크기·표지 3:4·`.tight`·`many`·접힌 목록·최대 6장·`seoks-hub-use-v1` 자주 쓴 순서 규칙은 없어짐 — 맨 위 12/24 상자. 옛 글은 이 파일의 깃 기록)
- **탭을 늘리지 않는다**(12/03 석스님) — 앱이 늘면 그 탭의 칸이 나뉜다. 새 놀이 앱은 `added`와 놀이 `subs` 갈래에 id를 꼭 더한다(안 넣으면 가장 짧은 줄에 들어간다).
- (폐간) 질문 탭 — 2026-11-29 Seok's Question 폐간으로 없앰. `stack` 카드(최근 여러 호) 규칙은 README에 남아 있다.
- **읽음 표시**: 새 호를 안 눌렀으면 책 위와 탭 이름 옆에 빨간 서표, 누르면 사라진다. 늦어진 호는 화면에 글로 쓰지 않고 칸의 `data-st`에 적어 서버 점검(`ui_probe`)이 읽는다.
- 다음 호 안내와 늦어짐 표시는 실제 발행 일정과 맞아야 한다. 일정이 바뀐 프로그램은 `schedule`을 바로 고친다.
- 휴대폰 홈 화면에 추가하면 앱처럼 열린다(manifest, icons). 서비스 워커는 두지 않는다(같은 주소의 다른 앱에 끼어들어서) — 자산관리사 /wealth/ 범위 push 전용(`wealth/sw.js`, 캐시 안 함)은 예외(12/10 석스님 요청).

## 5. 할 일이 생겼을 때
- **새 프로그램 넣기**(선생님이 주소만 주면 끝까지 알아서):
  1. 그 사이트의 목록 JSON·호별 파일 구조를 읽고, 일정은 그 작업의 지침에서 확인한다(추측하지 않는다).
  2. `projects.json`에 한 덩어리: `id` `name` `kind` `desc` `group` `tab` `shelf`(정보지 read·도구 tool·놀이 play) `url` `schedule` `accent` `source` `cover` `read` `summaryTone`. **겉모습은 `tile` 칸**(맨 위 12/24 상자) — 앱의 진짜 그림을 `icons/tile/`에 두거나 `DRAW`에 그래프를 그린다. 옛 `cover`는 되돌릴 때를 위해 남긴 것이라 새로 그리지 않아도 된다. (옛 방식 기록: 표지 그림이 없으면 그 프로그램다운 그림을 SVG로 그린다(풍향계 계기판, 13F 막대, Stock 곡선, 구구탑 탑, 블록팡 동물 젤리 친구 판, 칠교 무지개 일곱 조각, 팔도유람 마블 40칸 판과 더블 주사위, 명화 탐정 미술관 액자 둘과 돋보기 말랑이, 헌터 필드 성벽 전장과 보스·조준점(앱 그림 합성), 비트 팡팡 v2.0 키비주얼(앱 그림 3:4 자름), SEOKONOMY 지면, 결 물결선, 모둠결 칠판, 오목 밤하늘 오목판, 바이오인포 서열 정렬, AI 잘 쓰는 법 겹친 카드, Chart 오늘의 TOP10처럼)). 새 분야면 `tabs`에 탭과 `note`를 더하고, 그 탭 `note`도 고친다.
  3. 요약은 **앱이 편지(등록 틀 '카드 요약')로 준 문장**을 `source.summary`(도구·게임) 또는 앱 자료의 `summary` 칸 연결로 그대로 싣는다. 직접 읽고 쓰지 않는다. 편지에 없으면 그 앱 받는 길로 "카드 요약 한 문장을 보내 달라" 답장하고 카드는 요약 칸을 비운 채(설명만) 먼저 올린다. 석스님이 대화에서 직접 설명을 주면 그 문장을 그대로 쓴다(글자 수만 맞춤).
  4. 그 사이트 index.html 끝에 단추 한 줄(아래). 그 사이트가 다른 저장소·다른 작업 것이면 한 줄만 넣고 그 작업 지침에 "지우지 말 것"을 적어 둔다.
  5. `tools/check.py <탭>` → 전체 한 번 → 커밋·푸시 → 실제 주소 확인 → 이 지침 3절 표·README '읽는 곳' 표에 한 줄씩, 인수인계서 결정 이력에 한 줄. 이 순서는 스킬 「가판대 등록」(seoks-hub-register)에도 있다.
- **가판대 단추 한 줄**: `<!-- 석스 가판대로 돌아가는 단추: 가판대 저장소의 home.js (지우지 마세요) -->` + `<script src="https://hangseokemail-spec.github.io/home.js" defer></script>`. 아래쪽 단추와 겹치면 `data-lift="60"`. 넣지 않는 곳: 구구탑·블록팡·오목·칠교·팔도유람 마블·명화 탐정·몽글시티·헌터 필드·비트 팡팡(아이들 전체 화면 게임이라 떠 있는 단추를 잘못 누를 수 있음 — 넣는다면 게임 설정 메뉴 안), stock·chart·`regime/`(머리에 '‹ 가판대' 링크가 있음), 석스 브리프 `brief/`(12/12 18:49 석스님 "메뉴에 가판대로 가는 게 있어서 괜찮다" — 머리 링크만). Seok's Bridge(`desk/`)는 머리 링크와 떠 있는 단추를 둘 다 둔다(선생님 요청 11/26). bios(2026-11-29 폐간)는 발행 때 news-data `seokscope/site/index.html`로 덮어쓰므로 그 원본에도 들어 있다. 결·모둠결은 gyeol 저장소 `index.html`·`modum/index.html`(모둠결은 조 편성 화면 아래 저장 막대 때문에 `data-lift="80"`), 두 README에 "지우지 말 것". 화면 전체를 덮는 발표 화면이 있으면 `data-hide-over="선택자"`로 그동안 숨긴다(바이오인포 매뉴얼 `data-hide-over="#classmode, .ask-panel.cover"` — 수업 모드·휴대폰 물어보기 패널(12/4 bioinfo 등록 편지로 늘림), README에 "지우지 말 것"; AI 잘 쓰는 법 `data-hide-over="#focus"` — 한 단계씩 보기, ai-manual 저장소가 처음부터 넣어 두었고 그 README·CLAUDE.md·AGENTS.md에 "지우지 말 것"). 단골 책방 `dangol/index.html`에도 한 줄(`dangol/README.md`에 "지우지 말 것"). 액티브 ETF 트래커는 2026-11-28 가판대에서 뺐다(선생님 결정 — 폐간 예정). etf-tracker `docs/index.html` 끝의 단추 한 줄은 폐간 작업 때 함께 정리한다. 잠긴 앱은 데이터를 읽지 않고 카드·표지에 내용(종목·운용사 이름)을 쓰지 않는다. 잠긴 앱을 등록할 때는 `projects.json`에 `"noAI": true`도 넣는다(ai.js가 읽지 않게).
- **요약(2026-12-02부터 앱이 직접)**: 예약 「가판대 요약 쓰기」(trig_01XA8qd26LEev9cTaikgUWeL)와 브라우저 요약(ai.js·설정 탭)은 껐다. 카드 문장은 hub.js가 **앱 자료의 `summary` > `summaries.json` > 설명** 순서로 보여 준다. 앱마다 쓰는 곳: 석코노미 = `core/seokonomy/issues/index.json` 그 호 항목 `summary` · 석스 브리프 = `core/brief/hub.json` `summary`(release.py) · Nova = `editions/index.json` 그 호 `summary`(해요체) · 풍향계 = `data/comments/<날짜>.json` 맨 위 `summary` · 13F = `data/stats.json`의 `sec: info` 줄 `summary` · 도구·게임(호 없음) = 등록·업데이트 편지의 '카드 요약' → 본부가 `projects.json` `source.summary`에 그대로. 허브에 쓸 수 있는 앱은 `summaries.json`에 자기 줄을 직접 넣어도 된다. 요약이 비면 빈 채로 둔다(본부가 채우지 않음 — 그 앱에 편지). **2026-12-05부터 자동(선생님 "발행할때 요약본 제대로 보내라고 해서 가판대 올라올때 설명 자동으로")**: 도구·게임의 편지 `## 가판대 카드` 칸은 서버 `card-sync`(`core/tools/card_sync.py`)가 `source.title`·`label`·`summary`·`desc`에 그대로 넣고, 칸이 없거나 규칙에 어긋나면 앱에 자동 되묻기. 호 있는 앱 요약 빠짐은 서버 `card-check`가 되묻는다. 틀은 `core/signal/README.md` 2-1절.
- **해마다 12월**: `projects.json`의 `usMarketClosed`에 다음 해 미국 휴장일을 더한다(news-data `config/us_market_holidays.json`과 같게). 지금 2026·2027년까지.
- **앱이 쓰는 서버(2026-11-28 선생님 결정)**: 게임·앱 서버의 설치·운영은 각 앱 프로젝트가 독립적으로 한다. 지휘 본부는 받은 이름·한 줄 소개·주소·표지로 홈페이지 배치(섹션·카드·홈 링크)만 맡는다. 앱 연락은 seoks-ledger `mail/<앱>/in/`.
- **구구탑에 새 층이 열리면**: 구구탑의 `cover.reached`·`cover.floors`·`source.summary`.
- 예전 주소 `/?tab=…`은 `/seoks/`로 넘긴다(index.html 맨 앞 스크립트) — 지우지 않는다.

## 6. 토큰 아끼며 일하는 법 (2026-11-26 선생님과 정함 — 품질은 그대로, 같은 일을 되풀이하지 않기)
- **한 작업 = 새 채팅 하나.** 프로그램 등록·화면 수정 같은 작업은 새 채팅에서 이 지침과 인수인계서만 읽고 시작한다. 한 채팅을 길게 이어 가지 않는다.
- **문서는 바뀐 줄만.** 인수인계서는 결정 이력·남은 일만 담은 짧은 문서로 유지하고, 바뀐 줄만 고친다(프로젝트 문서는 통째로 다시 써야 하니 짧게 둘수록 싸다). 같은 내용을 지침·README·인수인계서에 겹쳐 적지 않는다 — 규칙은 지침, 형식·동작은 README.
- **점검은 고친 탭만, 전체는 올리기 직전 한 번.** `check.py`는 기본으로 문제 줄만 낸다. 스크린샷은 새 표지나 문제가 난 화면 한 장만 열어 보고, 표지는 그 요소만 잘라 찍는다. 숫자 점검(넘침·줄 맞춤·높이)이 통과하면 화면 전부를 눈으로 보지 않는다.
- **다른 저장소는 고칠 때만 붙인다.** 읽기만 할 때는 공개 주소(`curl`)나 얕은 복제로 읽고 add_repo로 붙이지 않는다(붙이면 그 지침이 매 턴 따라붙는다). 단추 한 줄을 넣어야 할 때만 push 권한으로 붙인다.
- **파일은 필요한 곳만 읽는다.** `hub.js`·`index.html`은 크니 `grep -n`으로 자리를 찾고 그 근처만 읽는다.
- **모델**: 주소를 받아 등록하는 일처럼 절차가 정해진 일은 Sonnet으로도 충분하다. 표지 디자인을 새로 짜거나 배치를 크게 바꾸는 일은 Opus.
- 실제 주소 확인은 반영될 때까지 1분 간격으로 몇 번만 다시 본다(긴 반복 금지).
