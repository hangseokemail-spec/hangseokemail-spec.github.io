# 석스 가판대

https://hangseokemail-spec.github.io/ — 석스가 만든 것들을 한 화면에 모아 보는 페이지입니다.

- `index.html` 화면과 디자인
- `hub.js` 각 프로그램의 발행 기록을 읽어 최신 호 표지를 그리는 코드
- `projects.json` **프로그램 목록. 새로 만든 것은 여기에만 추가하면 됩니다.**
- `home.js` 각 프로그램 화면에 떠 있는 '가판대' 단추
- `summaries.json` 호마다 직접 쓴 핵심 한 문장
- `tools/latest.py` 프로그램마다 최신 호 키·요약 유무 확인 / `tools/check.py` 기기 7가지 × 탭마다 화면 점검(올리기 전에)
- `tools/GUIDE.md` 가판대를 고치는 Claude가 따르는 작업 지침(2026-12-22 맨 위 `CLAUDE.md`에서 옮김) · `CLAUDE.md` 이 저장소의 모든 세션에 맞는 공통 규칙
- 같은 저장소의 `question/`(2026-11-29 폐간 — 코드 창고, seoks.app 배포에서 뺌)·`stock/`·`chart/`·`ai-guide/`·`dangol/`은 다른 작업이 만드는 앱입니다(가판대 파일과 섞지 않음)

## 어떻게 바로 반영되나

이 페이지는 열릴 때마다 각 프로그램의 목록 파일(`/news/data/index.json`, `/nova/…` …)을 직접 읽습니다.
새 호가 올라가면 그 목록이 바뀌므로 가판대는 따로 고칠 필요가 없습니다. GitHub Pages 캐시 때문에 최대 10분쯤 늦을 수 있고, 켜 둔 화면은 20분마다 다시 읽습니다.

## 탭

- 맨 앞 **새로 나온 것**(아직 안 연 새 호만, 숫자 표시)과 맨 끝 **전체**는 저절로 생깁니다. 그 사이 분류 탭은 `projects.json`의 `tabs`(`id`·`name`·`note`)이고, 각 프로그램은 `tab` 값으로 그 탭에 들어갑니다(지금: 시장·투자 / 투자 도구 / 과학 / AI / 질문 / 사람 / 놀이). `tab`이 없거나 모르는 값이면 '그 밖의 것' 탭이 생깁니다.
- 안 본 새 호가 있는 탭에는 파란 점이 붙습니다. 위쪽 '안 본 것' 알약을 누르면 '새로 나온 것' 탭으로 갑니다.
- 처음 열면: 안 본 새 호가 있으면 '새로 나온 것', 없으면 지난번에 본 탭. 주소 끝에 `#market`처럼 탭 id를 붙이면 그 탭으로 바로 열립니다.
- 탭을 눌렀는데 카드가 화면 아래로 넘치면 탭 막대가 맨 위에 붙도록 올라가서, 한 탭의 카드가 한 화면에 들어옵니다.
- 탭 안에서는 자주 나오는 순서(매일 → 매주 → 분기 → 비정기 → 언제든)로 놓입니다. 탭에 `order`(프로그램 id 목록)를 주면 그 탭에서만 그 순서로 놓입니다 — 금융은 `["brief","seokonomy","radar","guru13f","lab","wealth","retire"]`(2026-12-08 석스 브리프 창간으로 3장 → 12/10 자료실 대신 구루들의 생각). '전체' 탭은 그대로 자주 나오는 순서입니다.

## 화면 배치

PC·태블릿 가로는 표지를 크게 세운 카드, 태블릿 세로·휴대폰 가로는 표지 왼쪽·요약 오른쪽 카드 두 줄, 휴대폰 세로는 한 줄 목록으로 바뀝니다.

- 카드 요약은 양쪽 정렬입니다(글자 사이에서 줄을 바꿔 오른쪽 끝을 맞춤). 제목은 낱말을 쪼개지 않고 두 줄 길이를 고르게 맞춥니다(양쪽 정렬하면 낱말 사이가 크게 벌어져서).
- 칸 제목은 늘 한 줄입니다. 설명까지 다 안 들어가면 설명을 빼고 이름만 보여서, 옆 칸 카드와 높이가 어긋나지 않습니다.
- 모든 카드는 가장 큰 카드의 높이에 맞춥니다(글은 자르지 않음).
- 넓은 화면에서 한 탭의 카드가 한 줄에 다 안 들어가면 카드 너비를 조금 줄여(최소 200px) 한 줄에 담습니다. 200px로도 안 되면 카드 사이를 22→14px로 좁히고 176px까지 줄입니다(`.narrow`, 카드 안 좌우 여백도 14px — 6장 탭이 PC·노트북·태블릿 가로에서 한 줄. 7장은 176px로도 안 되니 탭을 나눈다). 그래도 안 되면 다음 줄로 넘깁니다('전체' 탭처럼 많은 경우). 질문 탭 가로 카드(`.many`)에는 걸지 않습니다. 카드 5장이 놓이도록 카드 판은 1320px(1440px 넘는 화면은 1480px)까지 넓어집니다.
- 그래도 카드가 창 아래로 넘치면(1366×768 노트북, 태블릿 세로의 5장 탭 등) 카드 안 여백과 줄 간격을 좁혀 한 화면에 담습니다(`.tight`, 열 때·창 크기가 바뀔 때마다 다시 잼). 표지 비율(3:4)과 글자 크기는 그대로라 표지 그림이 잘리지 않고, 좁혀도 안 들어가면 원래 크기로 둡니다. 휴대폰 세로 목록은 원래 내려 읽습니다.
- 탭 설정에 `"many": true`가 있는 탭(옛 질문 탭 — 2026-11-29 폐간으로 지금은 없음)은 넓은 화면에서 카드가 6장 이상이면 가로 카드(표지 왼쪽·글 오른쪽)를 3열(6장까지)·4열로 놓습니다(`.many`). 다른 탭('새로 나온 것' 포함)은 카드가 많아도 원래 세로 카드 그대로입니다(2026-11-25 선생님 요청). 좁힐 때(`.tight`)는 표지 칸을 24%(태블릿 세로 2열은 27%, 높이 820px 이하 넓은 화면은 20%와 줄 간격 조금 더)로 줄여 글 칸을 넓힙니다 — 질문 제목이 세 줄이어도 1366×768 노트북에서 한 화면.
- 휴대폰 홈 화면에 추가하면 앱처럼 열립니다(manifest.webmanifest, icons/).

## 요약 문장 — 앱이 직접 써서 넘긴다 (2026-12-02)

카드 요약은 **각 앱이 발행할 때 직접 쓴 한 문장**을 가판대가 받은 그대로 보여 줍니다. 가판대·지휘 본부는 따로 읽고 쓰지 않습니다(예약 「가판대 요약 쓰기」와 브라우저 요약 ai.js·설정 탭은 2026-12-02 없앰).
- 원칙(앱이 지킴): 그 호 전체를 관통하는 핵심 생각을 완결된 한 문장, 80자 안팎, 결론이나 질문으로 끝맺음, 말줄임표·"이런 내용이 있어요" 식 소개 금지, 제목 되풀이 금지. 문체는 `projects.json` `summaryTone`.
- 보여 주는 순서(hub.js): 앱 자료의 `summary`(목록 JSON 그 호 항목·`hub.json`·풍향계 코멘트·13F `stats.json` info 줄) > `summaries.json`(`프로그램 id → 호 키 → 문장`, 앱이 직접 넣은 줄과 지난 호 기록) > 설명. 둘 다 없으면 요약 없이 제목만(아무 문장이나 뽑지 않음).
- 호가 없는 도구·게임은 등록·업데이트 편지의 '카드 요약'을 본부가 `projects.json` `source.summary`에 그대로 넣습니다.
- `python3 tools/latest.py`는 최신 호 키와 summaries.json 유무만 봅니다 — 앱이 요약을 빠뜨렸는지 확인할 때.

## 읽음 표시

카드를 누르면 그 기기 브라우저에 "어느 호까지 눌러 봤는지"를 적어 둡니다(localStorage, 서버로 보내지 않음).
더 새로운 호가 나오면 파란 점과 주황색 "새로 나왔어요 / 아직 안 봤어요"가 다시 켜집니다.
휴대폰과 PC는 따로 기억하고, 가판대를 거치지 않고 각 사이트를 직접 열면 기록되지 않습니다.
여러 호 카드는 호마다 따로 기억합니다(`질문@호 키`). 그래서 새 호가 나와 카드 자리가 한 칸씩 밀려도 본 호는 '봤어요'로 남습니다. 지난 호는 '아직 안 봤어요'만 보이고, '안 본 것' 수와 '새로 나온 것' 탭에는 새로 나온 지 3일 안의 호만 셉니다.

## 새 프로그램 추가하기

`projects.json`의 `projects`에 한 덩어리를 더합니다. `tab`은 들어갈 분류 탭 id, `group`은 `daily`·`weekly`·`quarterly`·`irregular`·`always` 중 하나(새 칸이 필요하면 `groups`에 추가).

### 1) 목록 JSON이 이미 있는 경우 — `index`

```json
{
  "id": "새이름",
  "name": "보일 이름",
  "kind": "종류(예: 주간 매거진)",
  "desc": "한 줄 소개",
  "group": "weekly",
  "tab": "science",
  "url": "/새이름/",
  "schedule": { "days": [5], "time": "19:00" },
  "accent": "#3b82f6",
  "source": {
    "type": "index",
    "index": "/새이름/data/index.json",
    "list": "issues",
    "label": "제{no}호",
    "title": "{title}",
    "cover": "/새이름/img/{date}/cover.jpg"
  },
  "cover": { "style": "plain" }
}
```

- `schedule`: `{"days":[…],"time":"HH:MM"}`(0=일 … 6=토, 한국 시각) 또는 분기마다 `{"every":"quarter","lagDays":45}`(분기 말 + 45일 = 13F 공시 기한).
  - `schedule.days`: 0=일 … 6=토, `time`: 한국 시각.
  - `"usMarket": true`이면 전날(미국 날짜)이 주말이거나 `usMarketClosed`(미국 증시 휴장일)인 한국 아침은 발행이 없는 날로 칩니다(Seok's Paper·풍향계). 휴장일 목록은 해마다 news-data의 `config/us_market_holidays.json`과 맞춰 더합니다. 다음 호 안내와 "예정보다 늦어지고 있어요" 표시에 씁니다. 비정기면 빼고 `statusText`를 씁니다.
- `list`: 목록 배열이 있는 자리(배열이 파일 맨 위면 `""`). 각 항목에 `date`(YYYY-MM-DD)가 있어야 합니다.
- `label`·`title`·`cover`·`link`: `{필드}` 자리에 그 호의 값이 들어갑니다. `{no|pad2}`는 두 자리(01)로 채웁니다.
- `summary`: 카드에 넣을 핵심 한 문장. 후보를 여러 개 적으면 처음으로 값이 있는 것을 씁니다(예: `["{summary}", "{lead}"]`). `summaryAfter`는 그 글자 뒤만, `sentences`는 몇 문장을 쓸지(기본 1 = 첫 문장, -1 = 마지막 문장, 0 = 전부), `summaryHtml`은 호별 HTML에서 `selector`로 뽑습니다.
  **발행할 때 목록 JSON의 각 호에 `summary`(핵심 한 문장)를 같이 적어 두면 그 문장이 그대로 카드에 실립니다.**
  요약은 결론을 맺거나("…입니다.") 질문으로 끝나는("…일까?") 완결된 한 문장으로 씁니다. 화면에서 자르지 않으므로 말줄임표로 끝나지 않게 합니다.
- `publishAt`: 미리 올려 두고 정해진 시각에 공개하는 경우 그 필드 이름.
- `stack`: 최근 몇 호까지 카드로 보일지(최대 8). 2 이상이면 첫 장은 원래 id, 나머지는 `id--2`, `id--3`…으로 카드가 늘고, 호가 그보다 적으면 남는 칸은 숨습니다. '전체' 탭에는 첫 장만. `stackBy: "no"`면 번호 큰 순(개정판으로 날짜가 바뀌어도 순서가 그대로), `stackStatus`는 둘째 장부터의 상태 줄(예: "지난 질문"). 지금 Seok's Question이 `stack: 6`(최근 6호, 7번째가 나오면 가장 오래된 호부터 질문 탭에서 빠짐).
- `detail`: 표지 정보가 호별 파일 안에 있을 때 그 파일 주소. 그 안의 값은 `{d.필드}`로 씁니다.
- `cover.style`: `plain`(표지 그림 그대로) · `overlay`(그림 위에 `mast` 제호와 제목) · `paper`(종이 신문, SVG 그림. 제호가 길면 `mastSize`로 글자 크기를 줄인다 — 기본 25, 카드 너비의 %(cqw). 예: SEOKONOMY 14. 그림(`svg`·`cover`)이 없으면 큰 제목 아래 `source.deck`(부제)·`source.body`(두 단 본문)·`source.foot`(아래 줄)로 지면처럼 채운다 — SEOKONOMY는 `{reading}`·`{summary}`·`{range}`) · `type`(글자만) · `wind`(풍향계 전용) · `tower`(구구탑 전용: 탑 그림) · `blockpang`(블록팡 전용: 젤리 블록 판과 터지는 한 줄) · `guru`(구루 13F 전용: 많이 산·판 종목 막대) · `stock`(Seok's Stock 전용: S&P500 몇 배 곡선, `source.type`도 `stock`) · `chart`(Seok's Chart 전용, `source.type`도 `chart`: 앱의 `data/top10.json`을 읽어 촛대 로고, 개수에 따라 바뀌는 오늘의 TOP10 그림(`/chart/img/top10-{0~3}.webp`, `cover.art`로 바꿀 수 있음)과 종가 기준 개수·종목 4개(0개면 매수 자리에 가장 가까운 후보), 시장 상태·꼭지 점수·제안 비중 띠. 앱 화면은 지금 가격으로 한 번 더 거르므로 카드엔 '종가 판정'이라고 적는다. 판정이 5일 넘게 안 바뀌면 늦어짐 표시) · `gyeol`(결 전용: 한지 바탕 오행 색 물결선과 옹이 고리, `title`·`sub`·`foot`) · `modum`(모둠결 전용: 칠판에 1~4조, 조마다 역할이 고르게 섞인 학생 넷, `kicker`·`title`·`sub`·`foot`) · `omok`(오목 별빛 대모험 전용: 보랏빛 밤하늘과 별, 나무 오목판에 금빛으로 이어진 흑돌 다섯, `kicker`·`title`·`sub`·`foot`) · `chilgyo`(칠교 놀이 섬 전용: 분홍·하늘·민트 파스텔 바탕, 무지개 칠교 조각이 정사각형으로 모이고 평행사변형 한 조각이 점선 제자리로 돌아오는 중, `kicker`·`title`·`sub`·`foot`) · `paldo`(팔도유람 마블 전용: 앱 아이콘의 주황 바탕, 게임 판 그대로 40칸(모서리 출발·독도·기금·KTX, 도 색 띠)에 깃발 넷과 말 넷, 가운데 더블 주사위, `kicker`·`title`·`sub`·`foot`) · `art`(명화 탐정 전용: 미술관 벽에 금빛 액자 둘, 같은 풍경인데 오른쪽만 해·구름·열매·새가 달라 빨간 동그라미, 돋보기 든 말랑이 탐정, `kicker`·`title`·`sub`·`foot`) · `bioinfo`(바이오인포매틱스 실습 매뉴얼 전용: 청록 머리띠, 인슐린 A사슬 실제 서열 정렬·가상 전기영동·계통수, `kicker`·`title`·`sub`·`foot`, 정렬 줄은 `rows`로 바꿀 수 있음) · `dangol`(단골 책방 전용: 호두나무 책장 네 단 여덟 칸에 책 다섯 권씩, 열쇠 그림, `kicker`·`title`·`sub`, 칸 이름은 `shelves`. 작품 이름은 쓰지 않음) · `aimanual`(AI 잘 쓰는 법 전용: 밝은 회색 바탕에 파란 AI 표시, 코스 색 띠를 단 카드 세 장이 겹치고 맨 앞 카드에 요청문 복사 칸, 아래 7개 코스 색 점, `kicker`·`title`·`sub`·`foot`).
- 구구탑에 새 층이 열리면 `projects.json`의 구구탑 `cover.reached`와 `floors`, `source.summary`를 고칩니다.

### 2) 새로 만드는 프로그램 — `hub.json` 하나만 두기

저장소에 아래 파일을 두고 발행할 때마다 갱신하면, `"source": { "type": "hub", "feed": "/새이름/hub.json" }`로 연결됩니다.

```json
{ "date": "2026-11-20", "label": "제3호", "title": "이번 호 제목", "summary": "핵심 한 문장", "cover": "img/2026-11-20/cover.jpg", "publishedAt": "2026-11-20T19:00:00+09:00" }
```

`cover`·`link`는 hub.json 위치 기준 상대 주소도 됩니다.

### 3) 발행이 없는 것(게임·도구) — `static`

표지 그림을 `assets/`에 넣고 `"source": { "type": "static", "label": "…", "title": "…", "cover": "assets/그림.jpg" }`. 상태 줄은 `statusText`, 카드 오른쪽 위 주기 글은 일정(`schedule`)이 없으면 '언제든'인데, 잠긴 앱처럼 일정을 읽을 수 없지만 정해진 주기가 있으면 `"cad": "평일 밤 갱신"`처럼 적는다.

## 프로그램별 읽는 곳 (2026-11-26 운영 메모에서 옮김)

| id | 읽는 곳 | 표지 |
|---|---|---|
| brief | `core/brief/hub.json`(`hub` 어댑터 — 판의 `summary`·`label` 제N호·`title` 오늘의 의미 한 줄, release.py가 씀) | 그림 표지 `icons/brief-cover.svg`(hub.json `cover`, `cover.style: plain`) |
| globaldaily | `hub` 어댑터 `core/research/hub.json` — **날짜만**(새 장 알림용, 서버 research-hub가 비공개 장부 목록에서 만듦, 12/16). 내용은 석스님만 열리는 research.seoks.app(비밀번호)이라 싣지 않음. research.seoks.app의 '가판대' 단추가 `?seen=globaldaily.<읽은 날짜>`로 돌아오면 hub.js가 읽음으로 적음 | 그림 표지 `icons/global-daily-cover.webp`(`cover.style: plain`) |
| guru13f | `/guru13f/data/stats.json`(info 줄 latest·summary·gurus_n, quarter 줄 buy10·sell10)·`names_ko.json` | 표지 `guru` 그림(많이 산·판 종목 막대), 날짜 칸 '공시 기준일'(12/10 — 자료실 shelf 카드 대신) |
| seokonomy(12/8~) | 12/12까지 static, 그 뒤 `core/seokonomy/issues/index.json` | 종이 지면 SVG(그대로) |
| ~~bridge~~ (2026-12-08 내림 — 석스 브리프로) | static(읽는 자료 없음, 카드 문구는 projects.json) | `bridgeSVG` 그림(계기판 두 개·탭 네 개) |
| ~~news~~ (2026-12-08 내림) | `news/data/index.json`, 카드 제목은 호별 JSON의 `column.title` | `data/covers/{날짜}.jpg` |
| seoks | `seoks/data/wind.json`·`latest.json` | 계기판 SVG |
| ~~seokonomy(옛 SEOKONOMY)~~ (2026-12-08 내림) | `news/seokonomy/data/index.json` | 종이 지면 SVG |
| ~~guru13f~~ (2026-12-08 내림) | `guru13f/data/stats.json` + `names_ko.json` | 막대 SVG |
| ~~stock~~ (2026-12-08 내림) | `stock/data/meta.json` + `stock/data/px/SPY.json` (시세 4일 넘게 그대로면 늦어짐) | 곡선 SVG |
| ~~chart~~ (2026-12-08 내림) | `chart/data/top10.json` (`asof`·`made`·`market`·`pool`·`picks_close`·`rule.atr_k`, 판정 5일 넘게 그대로면 늦어짐) | TOP10 SVG + `chart/img/top10-{0~3}.webp` |
| ~~bios~~ (2026-11-29 폐간 — 카드 뺌) | `bios/issues/index.json` | `img/{날짜}/cover.webp` |
| nova | `nova/editions/index.json`(`publishAt` 지나야 표시) | 호별 JSON의 `figs.cover` |
| regime | 읽지 않음(static, 카드 문구는 projects.json) — 화면 `regime/index.html`, 자료 `regime/verdict.json`(서버 `regime-daily`) | `icons/regime-cover.svg`(다섯 빛깔 띠·지수 선) |
| ta | 읽지 않음(static, 카드 문구는 projects.json) — 화면 `ta/index.html`, 자료 `ta/data`(서버 `ta-build`) | `icons/ta-cover.svg`(신호등·가격선, 종목 없음) |
| pb | 읽지 않음(static, 카드 문구는 projects.json) — 화면 `pb/index.html`, 자료 `pb/board.json`(서버 `pb-board`) | `icons/pb-cover.svg`(세 빛깔 비중 막대, 종목 없음) |
| radar | 읽지 않음(static, 카드 문구는 projects.json) — 화면 `radar/index.html`→새 틀 `radar/v3/`(12/17 하나로, 공개판, 어닝콜 해석은 `/api/radar/*` 잠금) | `icons/radar-cover.svg`(레이더·점·선·면, 회사·숫자 없음) |
| wealth | 읽지 않음(static, `noAI` — 카드에 보유·숫자 없음) — 화면 `wealth/`는 Seok's Stock 계정 비밀번호로 잠김 | `icons/wealth-cover.svg`(금빛 자물쇠 + '비공개', `cover.style` 없음 = 그림 그대로) |
| ~~question~~ (2026-11-29 폐간 — 호기심 탭·카드 뺌, /question/·/curious/ 302) | `question/data/index.json`(`stack: 6`), 링크 `/question/#/t/{id}` | 글자 표지 |
| bioinfo·aimanual·gyeol·modum·album·travel·dangol·gugutop·blockpang·omok·chilgyo·paldo·art | 읽지 않음(static) | 각 전용 SVG |
| mongle | 읽지 않음(static) | 그림 표지 `icons/mongle-cover.svg`(앱 title.webp를 3:4로 잘라 제호를 얹음, `cover.style: plain`) |
| hunter | 읽지 않음(static) | 그림 표지 `icons/hunter-cover.svg`(앱 pano_castle을 3:4로 잘라 성벽 골렘 보스 b6·조준점·제호를 얹음, `cover.style: plain`) |
| beat | 읽지 않음(static) | 그림 표지 `icons/beat-cover-v2.jpg`(12/5 v2.0 — 앱 키비주얼 game/img/v2/key.jpg를 3:4·600×800으로 자름, `cover.style: plain`. 옛 v1 표지 `icons/beat-cover.svg`는 남김) |

## 가판대로 돌아가는 단추 (home.js)

각 프로그램 화면 왼쪽 아래에 '가판대' 단추가 떠 있습니다. 각 사이트의 index.html 맨 끝에 다음 한 줄이 들어 있고, 모양·동작은 이 저장소의 `home.js` 하나만 고치면 모든 사이트에 함께 바뀝니다.

```html
<script src="https://hangseokemail-spec.github.io/home.js" defer></script>
```

- 아래로 읽어 내려가면 숨고, 조금이라도 올리면 다시 나옵니다. 누르면 가판대로 오고, 떠날 때 보던 탭이 그대로 열립니다.
- **꾹 눌러 끌면 원하는 자리로 옮길 수 있습니다.** 놓으면 가까운 왼쪽·오른쪽 가장자리에 붙고, 그 자리는 이 기기에 기억됩니다(그 사이트 자리 + 아직 옮긴 적 없는 다른 사이트에도 같은 자리). 처음 한 번은 '꾹 눌러 끌면…' 말풍선이 뜹니다. 기억은 브라우저의 `seoks-home-pos-v1`.
- 옮기기 전 처음 자리는 `data-pos`(bottom-left·bottom-right·top-left·top-right), 아래쪽 단추와 겹치면 `data-lift="60"`처럼 올립니다(Nova는 60, 모둠결은 80).
- 화면 전체를 덮는 발표 화면 같은 것이 열려 있는 동안 숨기려면 `data-hide-over="#classmode"`처럼 그 요소의 선택자를 줍니다(바이오인포 매뉴얼의 수업 모드 `#classmode`, AI 잘 쓰는 법의 한 단계씩 보기 `#focus`). 그 요소가 보이면 숨고, 닫히면 다시 나옵니다.
- 새 프로그램을 만들 때도 index.html 끝에 이 한 줄을 넣습니다.
- 넣지 않은 곳: 구구탑·블록팡·오목(아이들이 전체 화면으로 노는 게임), Seok's Stock·Seok's Picker(앱 머리에 '‹ 가판대' 링크가 이미 있음). 다른 화면 안에 iframe으로 끼워 넣은 경우에는 단추가 저절로 안 뜹니다.

## 예전 주소

예전처럼 `https://hangseokemail-spec.github.io/?tab=wind`로 들어오면 증시현황판(`/seoks/`)으로 넘어갑니다.


## 정보지·도구 스위치 (2026-12-22)
- 프로그램 `shelf: "read" | "tool" | "play"` + 탭 설정 `split: "shelf"`(처음 보일 쪽 `start`, 안내 줄 `notes`) → 정보지·도구 스위치. 규칙은 `tools/GUIDE.md` 맨 위.

## 탭 안 갈래·접기 (2026-12-03)
- 탭 설정 `subs: [{id, name, ids: [프로그램 id…]}]` → 갈래 칩, '전체'는 한 줄 + 접힌 목록. 순서는 브라우저 `seoks-hub-use-v1`(누른 시각, 35일 보관 — 서버로 안 보냄)로 월요일마다 한 번 정함. 프로그램 `added: "YYYY-MM-DD"`면 7일간 맨 앞. 지금 쓰는 탭: 놀이(퍼즐·함께·도전).
- 내 순서: 탭 안내 줄의 '순서 바꾸기 ›'로 보는 사람이 직접 끌어 옮김 → 브라우저 `seoks-hub-order-v1`(`{탭 id: [프로그램 id…]}`, 서버로 안 보냄)에 저장, 있으면 자주 쓴 순서·`order`보다 먼저.
