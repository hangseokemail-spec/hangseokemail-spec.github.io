# 석스 가판대 — 이 저장소에서 가판대를 고치는 Claude에게

> **2026-11-28 16:37 선생님 결정(최종)**: seoks.app 맨 위는 **옛 가판대 디자인 그대로**(index.html·hub.js), 탭만 **오늘(=안 본 새 호, 예전 '새로 나온 것') · 금융 · 놀이 · 사람 · 생명 · 서재 · 전체 · 설정** 순서로 바꿈(호기심 탭은 11/29 Seok's Question 폐간으로 없앰)(projects.json `tabs`와 각 프로그램 `tab`). 금융 = bridge·news·seokonomy·guru13f·stock·chart(증시 풍향계 seoks는 12/2 선생님 결정으로 가판대에서 내리고 Bridge Wind 탭으로 통합 — 풍향계 앱·수집은 그대로 운용) / 놀이 = gugutop·blockpang·omok·chilgyo·paldo·art·mongle(11/29 21:59 선생님 결정으로 결·모둠결을 사람 탭으로 옮겨 6장 한 줄 — 12/3 몽글시티로 7장, 탭 나누기는 선생님 확인 중) / 사람 = gyeol·modum / 생명 = bioinfo / 서재 = nova·dangol·aimanual(16:45 산책을 둘로 나눔, 16:58 잡지를 서재로 합침 — 선생님 결정; 바이오스는 11/29 폐간으로 뺌). **섹션 전용 주소** `market/` `play/` `people/` `bio/` `library/` = index.html 복사본(`magazine/`은 /library/로 넘기는 한 쪽짜리, `curious/`는 11/29 질문 폐간으로 지움)에 `<html data-scope="탭 id">`·`<base href="/">` — hub.js가 그 탭 하나만 보여 줌(index.html을 고치면 다섯 복사본도 같이 고친다). hub.js를 고치면 여섯 페이지의 `<script src="hub.js?v=…">` 꼬리표도 바꾼다(seoks.app은 js를 4시간 캐시). 잠깐 있었던 편집지형 새 홈(home/)과 /stand/는 지웠다. 홈에 '내 장부'는 두지 않는다(잠금은 각 앱 안 특정 탭). 3절 표의 '탭' 칸은 옛 이름이니 위 배치가 우선.

https://hangseokemail-spec.github.io/ 는 석스님(선생님)이 만든 것을 한 화면에 모아 보는 페이지다.
처음부터 끝까지 읽고 그대로 따른다. 문서는 셋뿐이다: 이 지침(규칙·지금 실린 것), README.md(형식·동작·읽는 곳), claude.ai 프로젝트 「Seoks App(통합 전략팀)」의 `claude/가판대-인수인계서.md`(선생님 결정 이력·남은 일만, 짧게). 운영 메모는 2026-11-26에 없앴다(README로 옮김).

**관리 주체(2026-11-26 선생님 결정)**: 가판대는 이제 **Seoks 통합 지휘 본부**(claude.ai 프로젝트 「Seoks App(통합 전략팀)」)가 직접 관리한다. 옛 프로젝트 「석스 가판대」에서는 더 작업하지 않는다. 예약 「가판대 요약 쓰기」는 2026-12-02 껐다 — 요약은 각 앱이 직접 써서 넘긴다(5절 '요약').

## 0. 범위 — 이 지침은 맨 위 폴더의 가판대 파일에만 해당한다
- 가판대 파일: `index.html` `market/` `magazine/` `play/` `people/` `bio/` `library/`(섹션 전용 주소 — index.html 복사본) `hub.js` `home.js` `projects.json` `summaries.json` `manifest.webmanifest` `icons/` `tools/` `README.md` `CLAUDE.md` `.nojekyll`
- 같은 저장소의 `question/`(Seok's Question — 2026-11-29 폐간, 코드 창고로만 남김·seoks.app 배포에서 뺌) `stock/`(Seok's Stock) `chart/`(Seok's Picker — 예전 이름 Seok's Chart) `ai-guide/`(AI 잘 쓰는 법) `dangol/`(단골 책방)은 **다른 작업의 앱**이다. 가판대 작업은 그 폴더를 고치지 않고(단골 책방 단추 한 줄만 예외), 그 앱 작업은 각 폴더의 지침을 따른다(stock은 `stock/CLAUDE.md`, chart는 `chart/CLAUDE.md`).
- `core/`(수집·휴장일·신선도 감시·통합 계획서 PLAN.md·Bridge 협의체와 모델 엔진)·`desk/`(Seok's Bridge)와 `.github/workflows/core-*.yml`·`bridge-model.yml`도 같은 지휘 본부 소유다. 다른 앱은 `core/STATUS.md`의 자기 줄만 고친다.
- 다른 작업이 가판대 파일을 고칠 수 있는 곳은 둘뿐: `summaries.json`에 자기 호의 요약 한 줄, `projects.json`에 자기 프로그램 등록 한 덩어리.

## 1. 꼭 지킬 것
- 새 기능·새 앱을 만들 때는 먼저 `core/data/CATALOG.md`(자료 지도)를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청(허브 `core/signal/hq/inbox/`) (2026-12-03 O-hq-자료지도 — 가판대 표지·카드에 숫자를 쓸 때도 같다).
- 그림·음악·목소리·영상(표지 그림 포함)은 `core/assets/README.md` — 공용 자료실(드라이브 AI/공용 자료실, 목록 시트 「공용 자료실 목록」). 새로 만들기 전에 목록에서 먼저 찾는다(2026-11-29).
- **한국어로만** 쓴다 — 보고, 진행 설명, 작업 목록, 커밋 메시지, 하위 에이전트 지시까지.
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
| `index.html` | 디자인 전부(애플 홈페이지 느낌, Pretendard + Playfair Display, Noto Serif KR 900). 반응형 4가지: PC·태블릿 가로(세로 카드) / 태블릿 세로·휴대폰 가로(가로 카드 2줄) / 휴대폰 세로(1줄 목록) / 낮은 가로 화면(압축) |
| `summaries.json` | `프로그램 id → 호 키 → 핵심 한 문장`. 호 키는 `python3 tools/latest.py`가 알려 준다 |
| `home.js` | 각 프로그램 화면의 떠 있는 '가판대' 단추(끌어서 옮기기, 기기마다 자리 기억) |
| `tools/latest.py` | 프로그램마다 최신 호 키와 요약 유무(summaries.json 기준) — 앱이 요약을 빠뜨렸는지 볼 때만 |
| `tools/check.py` | 기기 7가지 × 탭마다 오류·카드 높이·줄 맞춤·가로 넘침·한 화면 넘침 점검. 기본은 문제·넘침 줄과 합계만 출력(`--all`이면 전부), 탭 이름을 주면 그 탭만. 화면은 `/tmp/hub_check/` |

브라우저 저장(기기마다 따로, 서버로 안 보냄): `seoks-hub-seen-v1`(어느 호까지 눌러 봤나) · `seoks-hub-tab-v1`(마지막 탭, sessionStorage에도) · `seoks-home-pos-v1`(단추 자리) · `seoks-home-hint-v1`.
호 키: 목록형은 `날짜|라벨`(예 `2026-11-21|제7호`), 풍향계는 미국장 날짜, 13F는 분기 말 날짜, 도구·게임은 없음(읽음 표시 없음).

## 3. 지금 실린 것 (2026-11-26)
| 탭 | id | 이름 | 주소 | 주기(projects.json `schedule`) | 누가 발행 |
|---|---|---|---|---|---|
| 시장·투자 | bridge | Seok's Bridge | /desk/ | 화~토 08:30(대기판을 08:27 서버 bridge-release가 공개 — 12/2 선생님 결정, 예전 08:10), `usMarket`(`hub` 어댑터 `core/bridge/hub.json`, 요약은 발행 때 publish.py가 직접 넣음) — 아침 총평·모델 둘(Alpha·Keel)·종목 렌즈 | Seoks 통합 지휘 본부(claude.ai 「Seoks App」, `desk/`·`core/`) |
| 시장·투자 | news | Seok's Paper | /news/ | 화~토 07:00(06:30 풍향계 반영 — 11/28 선생님 결정, 예전 06:20), 미국 휴장 다음 날 쉼(`usMarket`) | news-data 아침 신문 작업(12/1부터 계정 A 「Seok's Paper 편집국」) |
| (내림 12/2) | seoks | 증시 풍향계 → Bridge Wind 탭 | /desk/#wind (원본 /seoks/ 운용 유지) | 화~토 06:30(11/28 선생님 결정, 예전 06:20), `usMarket` | seoks 저장소 |
| 시장·투자 | seokonomy | SEOKONOMY | /news/seokonomy/ | 토 07:30(그날 06:20 일간지까지 반영 — 11/28 선생님 지시, 예전 08:00) | 주간지 채팅(news-data `WEEKLY.md`) — 발행 뒤 summaries.json에 요약을 직접 넣음 |
| 시장·투자 | guru13f | 구루들의 움직임 | /guru13f/ | 분기마다(분기 말+45일) | guru13f 저장소 |
| 투자 도구 | stock | Seok's Stock | /stock/#backtest | 언제든(시세 매일 자동) | 이 저장소 stock/ 작업 |
| 투자 도구 | chart | Seok's Picker(2026-11-26 Seok's Chart에서 이름 바꿈) | /chart/ | 언제든(판정 화~토 06:35 KST 자동, 장중 15분 가격) — 카드는 오늘의 TOP10 종가 판정 | 이 저장소 chart/ 작업(claude.ai 프로젝트 「기술적 분석 앱」) |
| (폐간) | bios | 바이오스 | (없음 — /bios/는 홈으로 넘김) | — | **2026-11-29 선생님 결정으로 폐간** — projects.json에서 뺌(summaries.json 줄은 기록으로 둠), 예약 4개는 지휘 본부가 끔. 11:09 "지난호 주소도 다 없애줘"로 배포 묶음·deploy-site·신호줄에서도 뺌(주문 O-hq-바이오스폐간-2) |
| 과학 | nova | Nova | /nova/ | 금 22:00(`publishAt`) | Nova 예약(nova 저장소) |
| 과학 | bioinfo | 바이오인포 매뉴얼 | /bioinfo-manual/ | 언제든(수업용 실습 매뉴얼 20주제) | bioinfo-manual 저장소 |
| AI | aimanual | AI 사용설명서 | /ai-manual/ | 언제든(따라 하는 AI 활용 매뉴얼, 7개 코스·카드 49장) | ai-manual 저장소(이 저장소의 `ai-guide/` 'AI 잘 쓰는 법'과는 다른 앱) |
| (폐간) | question | Seok's Question | (없음 — /question/·/curious/는 홈으로 302) | — | **2026-11-29 선생님 결정으로 폐간**(토큰이 많이 든다고 하심, 12:51 "호기심 탭 없애주고.. 가판대에서 질문 다 지워줘. 이거 폐간") — projects.json에서 호기심 탭·카드를 뺌(summaries.json 줄은 기록으로 둠), `curious/` 지움, 배포 묶음 `CLOSED`(core/tools/deploy_cf.py)로 주소 닫음. 허브 `question/` 폴더는 지우지 않음(선생님 몫) — 주문 O-hq-질문폐간 |
| 사람 | gyeol | 결 | /gyeol/ | 언제든(성향 검사 도구) | gyeol 저장소(claude.ai 프로젝트 '결') |
| 사람 | modum | 모둠결 | /gyeol/modum/#/ | 언제든(결의 학교판, 조 짜기) | gyeol 저장소 `modum/` |
| 사람 | dangol | 단골집(옛 단골 책방, 12/3 v2.1 이름 바꿈) | /dangol/ | 언제든(열쇠로 여는 비공개 맞춤 서가, 2주마다 갱신) | 이 저장소 `dangol/` 작업(원본은 선생님 드라이브) — 카드에 작품 이름은 쓰지 않는다 |
| 놀이 | gugutop | 구구탑 | https://gugutop.seoks.app/ | 언제든(가족 전용 · 입장 암호) | 구구탑 프로젝트(서버 설치·운영은 구구탑이 독립적으로 — 11/28 선생님 결정). 11/28 16:00 https 확인, 같은 날 옛 주소 http://3.34.169.45/ 에서 교체 |
| 놀이 | blockpang | 블록팡 | https://blockpang.seoks.app/ | 언제든(동물 젤리 친구 맞추기 퍼즐, 휴대폰용 — 11/28 19시 테트리스에서 새 판으로 바뀌어 카드·표지 갱신) | 구구탑 프로젝트(구구탑 서버에 올림, 서버는 구구탑 몫 — 11/28 선생님 요청으로 등록, O-hq-10). 11/28 19:09 blockpang.seoks.app 열려 주소 교체(옛 sslip.io 주소에서) |
| 놀이 | omok | 오목 별빛 대모험 | /omok/ | 언제든(초등학생 오목 게임) | omok 저장소 |
| 놀이 | chilgyo | 칠교 놀이 섬 | https://chilgyo.seoks.app/ | 언제든(칠교 퍼즐, 섬 6곳·그림 26가지·난이도 5단계·자유 만들기, 휴대폰용) | 칠교 앱 프로젝트(서버는 앱 몫) — 11/28 선생님 요청으로 등록. 아이들 전체 화면 게임이라 가판대 단추 없음 |
| 놀이 | art | 명화 탐정 | https://art.seoks.app/ | 언제든(명화 틀린그림 찾기, 대전 순위·도감, v1.4 107판(11/30 v1.2~1.3 편지로 문구 갱신) — 우리나라 36·동양 12·서양 59, 사조 18개) | 명화 탐정 앱(계정 B, 서버 /opt/art, 저장소 hangseokemail-spec/art 비공개, 서버는 앱 몫) — 11/29 21:26 등록 편지(신호 수신기)로 등록, 21:56 v1.1 편지로 판 수 갱신. 아이들 게임이라 가판대 단추 없음 |
| 놀이 | paldo | 팔도유람 마블 | https://paldomarble.seoks.app/ | 언제든(팔도 명소 33곳·40칸 보드게임, 방 번호로 최대 4명, 휴대폰용) | 팔도유람 마블 앱(서버는 앱 몫) — 11/29 선생님 지시로 등록(O-hq-팔도마블). 아이들 게임이라 가판대 단추 없음 |
| 놀이 | mongle | 몽글시티 | https://mongle.seoks.app/ | 언제든(가족 경제 놀이 — 채널당 4명·초대 코드, 직업 17종·세금·금리·주식·부동산, 밤 21~07시 마을 잠듦, 휴대폰용) | 몽글시티 앱(계정 B 프로젝트 「힐링 게임」, 서버 /opt/mongle·127.0.0.1:18200, 저장소 hangseokemail-spec/mongle 비공개, 서버는 앱 몫) — 12/3 17:55 등록 편지(옛 이름 maeul·솔내, 선생님 "일단 올려봐")로 등록. 놀이 탭 7장이 됨(탭 나누기는 선생님 확인 중). 카드 요약은 앱에 요청. 아이들 게임이라 가판대 단추 없음 |

## 4. 선생님이 정한 화면·글 원칙 (바꾸지 않는다)
- 큰 제목 "매일 한 뼘씩, 세상 읽기." + 영화 크레딧처럼 "Directed by Seoks". 딱딱하지 않게, 표지가 잘 보이게.
- **요약은 앱이 직접 쓰고 가판대는 받은 대로 전시한다(2026-12-02 선생님 "새로 제작한 앱이 요약 써서 너한테 주라고 하고..그거 받아서 가판대에 전시하자..가판대 앱이 따로 돌아서 요약하지 말고")** — 가판대·지휘 본부는 요약을 따로 읽고 쓰지 않는다. 앱이 지킬 원칙: 요약은 그 호 전체를 관통하는 핵심 생각을 완결된 한 문장으로 직접 쓴다.** "이런 내용이 들어 있어요"·"~를 다룹니다" 금지, 원문 문장 잘라 붙이기 금지, 결론으로 맺거나 질문으로 끝냄, **말줄임표로 끝내지 않음**. 제목을 되풀이하지 않는다. Nova는 해요체, 나머지는 한다체. 요약이 없으면 아무 문장이나 넣지 말고 비워 둔다.
- 카드 요약은 **양쪽 정렬**(글자 사이 줄바꿈), 카드 제목은 낱말을 쪼개지 않고 두 줄 길이를 고르게. 앞으로 새 카드도 같게.
- **카드 크기는 모두 같고**, 같은 줄 카드는 위아래가 맞는다. 글은 자르지 않는다.
- **탭마다 한 화면에** 다 보이게: 탭을 누르면 탭 막대가 위에 붙도록 올리고, 넓은 화면에서 한 줄에 안 들어가면 카드 너비를 줄여(최소 200px, 그래도 안 되면 카드 사이 14px·최소 176px `.narrow`) 한 줄에 담는다. 그래도 창 아래로 넘치면 `hub.js`가 판에 `.tight`를 붙여 카드 안 여백·줄 간격만 좁힌다(태블릿 세로는 표지 칸 33%). 좁혀도 안 들어가면 원래 크기로 둔다. 휴대폰 세로 목록은 제외. **표지 비율 3:4는 바꾸지 않는다** — 풍향계·13F·Stock·구구탑 SVG는 위아래 끝까지 글자가 있어 4:5로 자르면 잘린다. 높이 820px 이하 넓은 화면은 탭 막대 주변 여백도 줄인다. 탭 설정 `many: true`면 넓은 화면에서 가로 카드 3열(`.many` — 옛 질문 탭용, 11/29 폐간으로 지금 쓰는 탭 없음, 코드는 남김). 다른 탭('새로 나온 것' 포함)은 카드가 많아도 원래 세로 카드 그대로(2026-11-25 선생님 요청 — 다른 화면까지 가로 카드가 되니 볼품없다고 하심). 6장 탭은 세로 카드 한 줄(`.narrow`), 7장이 되면 탭을 나눈다(2026-11-26 선생님 결정). 높이 820px 이하 넓은 화면의 질문 탭 `.tight`는 표지 칸 20%.
- **탭 안 순서**: 기본은 자주 나오는 순서, 탭에 `order`가 있으면 그 순서. 시장·투자는 Seok's Bridge → Seok's Paper → 증시 풍향계 → SEOKONOMY → 구루들의 움직임, 투자 도구는 Seok's Stock → Seok's Picker(2026-11-25 선생님 요청 순서에서 11-26 ETF 트래커가 들어와 7장이 되자 선생님 결정으로 도구 둘을 '투자 도구' 탭으로 나눔 — 11-28 ETF 트래커는 폐간 예정이라 가판대에서 뺌).
- (폐간) 질문 탭 — 2026-11-29 Seok's Question 폐간으로 없앰. `stack` 카드(최근 여러 호) 규칙은 README에 남아 있다.
- **읽음 표시**: 새 호를 안 눌렀으면 파란 점 + "새로 나왔어요/아직 안 봤어요", 누르면 "봤어요". '새로 나온 것' 탭과 '안 본 것' 알약.
- 다음 호 안내와 늦어짐 표시는 실제 발행 일정과 맞아야 한다. 일정이 바뀐 프로그램은 `schedule`을 바로 고친다.
- 휴대폰 홈 화면에 추가하면 앱처럼 열린다(manifest, icons). 서비스 워커는 두지 않는다(같은 주소의 다른 앱에 끼어들어서).

## 5. 할 일이 생겼을 때
- **새 프로그램 넣기**(선생님이 주소만 주면 끝까지 알아서):
  1. 그 사이트의 목록 JSON·호별 파일 구조를 읽고, 일정은 그 작업의 지침에서 확인한다(추측하지 않는다).
  2. `projects.json`에 한 덩어리: `id` `name` `kind` `desc` `group` `tab` `url` `schedule` `accent` `source` `cover` `read` `summaryTone`. 표지 그림이 없으면 그 프로그램다운 그림을 SVG로 그린다(풍향계 계기판, 13F 막대, Stock 곡선, 구구탑 탑, 블록팡 동물 젤리 친구 판, 칠교 무지개 일곱 조각, 팔도유람 마블 40칸 판과 더블 주사위, 명화 탐정 미술관 액자 둘과 돋보기 말랑이, SEOKONOMY 지면, 결 물결선, 모둠결 칠판, 오목 밤하늘 오목판, 바이오인포 서열 정렬, AI 사용설명서 겹친 카드, Chart 오늘의 TOP10처럼). 새 분야면 `tabs`에 탭과 `note`를 더하고, 그 탭 `note`도 고친다.
  3. 요약은 **앱이 편지(등록 틀 '카드 요약')로 준 문장**을 `source.summary`(도구·게임) 또는 앱 자료의 `summary` 칸 연결로 그대로 싣는다. 직접 읽고 쓰지 않는다. 편지에 없으면 그 앱 받는 길로 "카드 요약 한 문장을 보내 달라" 답장하고 카드는 요약 칸을 비운 채(설명만) 먼저 올린다. 석스님이 대화에서 직접 설명을 주면 그 문장을 그대로 쓴다(글자 수만 맞춤).
  4. 그 사이트 index.html 끝에 단추 한 줄(아래). 그 사이트가 다른 저장소·다른 작업 것이면 한 줄만 넣고 그 작업 지침에 "지우지 말 것"을 적어 둔다.
  5. `tools/check.py <탭>` → 전체 한 번 → 커밋·푸시 → 실제 주소 확인 → 이 지침 3절 표·README '읽는 곳' 표에 한 줄씩, 인수인계서 결정 이력에 한 줄. 이 순서는 스킬 「가판대 등록」(seoks-hub-register)에도 있다.
- **가판대 단추 한 줄**: `<!-- 석스 가판대로 돌아가는 단추: 가판대 저장소의 home.js (지우지 마세요) -->` + `<script src="https://hangseokemail-spec.github.io/home.js" defer></script>`. 아래쪽 단추와 겹치면 `data-lift="60"`. 넣지 않는 곳: 구구탑·블록팡·오목·칠교·팔도유람 마블·명화 탐정(아이들 전체 화면 게임이라 떠 있는 단추를 잘못 누를 수 있음 — 넣는다면 게임 설정 메뉴 안), stock·chart(머리에 '‹ 가판대' 링크가 있음). Seok's Bridge(`desk/`)는 머리 링크와 떠 있는 단추를 둘 다 둔다(선생님 요청 11/26). bios(2026-11-29 폐간)는 발행 때 news-data `seokscope/site/index.html`로 덮어쓰므로 그 원본에도 들어 있다. 결·모둠결은 gyeol 저장소 `index.html`·`modum/index.html`(모둠결은 조 편성 화면 아래 저장 막대 때문에 `data-lift="80"`), 두 README에 "지우지 말 것". 화면 전체를 덮는 발표 화면이 있으면 `data-hide-over="선택자"`로 그동안 숨긴다(바이오인포 매뉴얼 `data-hide-over="#classmode"` — 수업 모드, README에 "지우지 말 것"; AI 사용설명서 `data-hide-over="#focus"` — 한 단계씩 보기, ai-manual 저장소가 처음부터 넣어 두었고 그 README·CLAUDE.md·AGENTS.md에 "지우지 말 것"). 단골 책방 `dangol/index.html`에도 한 줄(`dangol/README.md`에 "지우지 말 것"). 액티브 ETF 트래커는 2026-11-28 가판대에서 뺐다(선생님 결정 — 폐간 예정). etf-tracker `docs/index.html` 끝의 단추 한 줄은 폐간 작업 때 함께 정리한다. 잠긴 앱은 데이터를 읽지 않고 카드·표지에 내용(종목·운용사 이름)을 쓰지 않는다. 잠긴 앱을 등록할 때는 `projects.json`에 `"noAI": true`도 넣는다(ai.js가 읽지 않게).
- **요약(2026-12-02부터 앱이 직접)**: 예약 「가판대 요약 쓰기」(trig_01XA8qd26LEev9cTaikgUWeL)와 브라우저 요약(ai.js·설정 탭)은 껐다. 카드 문장은 hub.js가 **앱 자료의 `summary` > `summaries.json` > 설명** 순서로 보여 준다. 앱마다 쓰는 곳: Paper·SEOKONOMY = 자기 `data/index.json` 그 호 항목 `summary` · Nova = `editions/index.json` 그 호 `summary`(해요체) · 풍향계 = `data/comments/<날짜>.json` 맨 위 `summary` · 13F = `data/stats.json`의 `sec: info` 줄 `summary` · Bridge = `core/bridge/hub.json` `summary`(publish.py) · 도구·게임(호 없음) = 등록·업데이트 편지의 '카드 요약' → 본부가 `projects.json` `source.summary`에 그대로. 허브에 쓸 수 있는 앱은 `summaries.json`에 자기 줄을 직접 넣어도 된다. 요약이 비면 빈 채로 둔다(본부가 채우지 않음 — 그 앱에 편지).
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
