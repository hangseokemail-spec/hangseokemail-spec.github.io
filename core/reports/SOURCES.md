# 증권사 리포트·자료 받는 법 (지침 원본)

2026-11-29 선생님 지시 "지금 받을 수 있는 방법 다 지침에 두고". 모든 앱(Paper·Bridge·풍향계·Picker·Stock·TOP100·13F)은 증권사 리포트가 필요하면 **새로 수집하지 말고 아래에서 읽는다.** 새 원천을 찾으면 이 문서에 한 줄 더하고 지휘 본부에 편지(`core/signal/hq/inbox/`).

> **2026-12-01 20:27 선생님: 찾은 리포트는 모두 드라이브 `AI/경제 리포트함` 한 곳에(서버가 받자마자 올림), 반영하면 반영완료, 지우지 않음 — 규칙 `core/reports/README.md` 2판.** 아래 '드라이브 `AI/Seoks App/리포트/<YYYY-MM>/`' 자리는 리포트함으로 바뀜.
> **2026-12-08 19:01 석스님: 원문은 하루 10편(20쪽↑·미국, 주말 포함, 한 번 고른 건 다시 안 고름)만 받는다 — 규칙 `core/reports/README.md` 3판, 코드 `daily10.py`·`card.py`·`lens.py`.** 아래 2절의 길들은 '후보를 찾는 길'로 쓰고, 원문 보관은 고른 10편만이다. 원문 자리는 드라이브 `AI/경제 리포트함` 하나(서버 rclone `seoks-drive:` — 12/1부터 연결됨, 옛 'seoks-ledger reports/ 임시 창고' 문장은 지난 일).

> **판정에 쓸 때의 가중치(리포트 > 기사 > SNS, 긴 리포트일수록 높게)와 화자 명부는 `core/reports/WEIGHTS.md`(11/30 선생님).**

## 1. 어디에 쌓이나
| 무엇 | 위치 | 공개 | 만드는 곳 |
|---|---|---|---|
| 그날 많이 본 리포트 목록(조회수 순, 제목·증권사·주소) | `core/reports/latest.json`, `core/reports/daily/<날짜>.json` (`top10` 국내종목 뺀 10건 · `top10_company` 국내종목 10건 · `all` 전체) | 공개 | 서버 작업 `core-reports`(월~금 10:07·21:27) |
| 증권사 모델 포트폴리오(Street MP) | `core/mp/latest.json`, `core/mp/<시리즈>/<발간일>.json` — 시리즈·상태는 `core/mp/README.md` | 공개(티커·편입/편출·주소만) | 서버 작업 `core-mp`(월~금 21:47·23:47) |
| 리포트 원문 PDF | 드라이브 `AI/경제 리포트함`(고른 10편) · 서버 `share/reports/`(후보·전문 글) | **비공개** | `report-pick`(12/8부터 — 위 두 작업은 목록만) |
| 텔레그램 '석학들의 마켓 (인)사이트 PRO'(@getfeed) 글·리포트 링크 | seoks-ledger `reports/telegram/getfeed/<날짜>.jsonl`, `links.json` | **비공개** | 서버 작업 `tg-getfeed`(2시간마다 :17) |
| 그 링크의 리포트 원문 | seoks-ledger `reports/<YYYY-MM>/` | **비공개** | 서버 작업 `tg-getfeed-pdf`(10:37·22:37, 한 번에 40건) |

- 리포트에는 대부분 "무단 배포 금지"가 적혀 있다. **원문·문장·비중 숫자는 공개 저장소·공개 화면에 두지 않는다.** 공개 쪽은 제목·증권사·종목 티커·주소와 우리 계산 결과만.

## 2. 받는 방법 (되는 것)
### 2-1. 네이버 증권 리서치 — 주 원천
- 주소: `https://stock.naver.com/research/<칸>` — 칸: `daily`(데일리) `invest`(투자전략) `industry`(산업분석) `company`(국내종목) `economy`(경제분석) `debenture`(채권분석). 옛 `finance.naver.com/research/…`는 여기로 넘어간다.
- **방법: 공개 화면을 헤드리스 크롬(playwright)으로 열고, 화면이 스스로 받아 오는 목록을 그대로 읽는다.** 아래로 굴리면 15건씩 더 온다(투자전략은 하루 약 15건). 목록 한 건에 `nid` `title` `brokerName` `brokerCode` `writeDate` `readCount`(조회수)가 있다.
- 원문 PDF: 리포트 화면 `https://stock.naver.com/research/<칸>/<nid>`을 열면 화면이 `https://stock.pstatic.net/stock-research/…pdf`를 불러온다 — 그 주소를 받아 내려받는다.
- 서울 서버 시험 작업: `mp-probe`(깨우기 `core/kick/mp-probe.txt`, 결과 `core/mp/probe/result.json`).
- 하지 않는 것: 화면 뒤의 내부 주소를 직접 두드리기(지휘 본부 작업 공간에서 막힘), 로그인.
- 코드: `core/mp/collect.py`(`scan`·`pdf_url`·`pdf_text`), `core/reports/top.py`. 서버에 크롬·poppler가 있어야 한다(`core/runner/bootstrap.sh`).
- 텍스트: `pdftotext -layout`(poppler). pypdf·pdfplumber는 표 모양이 깨져 시리즈 해석이 안 됨(11/29 시험).

### 2-2. 정기 시리즈 (네이버에서 확인한 것)
| 증권사 | 시리즈 | 칸 | 주기 | 쓰임 |
|---|---|---|---|---|
| 신한 | Daily 신한생각 — 1면 '해외 주식 및 ETF 추천 종목' | 데일리 | 영업일 | Street MP(월간 탑픽 10선을 매일 실음) |
| 신한 | 12월 해외주식 탑픽 10선 | 데일리 | 월말 | 같은 목록의 원본 |
| 신한 | 참신한 자산전략 — 신한 포트폴리오(자산배분·글로벌 주식) | 투자전략 | 월초 | Street MP |
| 신한 | 신한 M.R.I, ETF 수급 Weekly | 투자전략 | 주간 | 시황·수급 |
| iM | [Global Watchlist] | 투자전략 | 약 2주 | Street MP |
| 하나 | [Global ETF] ETF 트렌드 & 포트폴리오 | 투자전략 | 화요일 | Street MP |
| 하나 | [실전 퀀트(Quant MP)], 화수분전략 | 투자전략 | 주간 | 참고 |
| 한화 | [MP전략] — **국내** 모델 포트폴리오 | 투자전략 | 월 중순 | 국내 참고(미국 5050 MP는 2026년 네이버에 없음) |
| 키움 | Kiwoom ETF Weekly | 투자전략 | 월요일 | 미국 상장 ETF 자금 흐름·수익률(추천 목록 없음) |
| KB | KB 리서치 모닝코멘트 · 장마감코멘트 | 데일리 | 영업일 | 시황(11/25·11/27 원문엔 추천 종목 표 없음 — 확인 중) |

### 2-3. 증권사 자체 사이트
| 증권사 | 상태 | 대안 |
|---|---|---|
| 미래에셋 | **12/9 붙음 — feeds.json `mirae-global`(해외기업 categoryId=1531)·`mirae-industry`(1535)·`mirae-strategy`(1539), 목록 쪽 `javascript:downConfirm` 안 `/bbs/download/<n>.pdf` (EUC-KR)**. 서울 서버에서 원문 PDF 받기 됨(11/29 17:41 시험, 200·PDF). 원문 PDF는 공개(`securities.miraeasset.com/bbs/maildownload/…`, 로그인 없음). 게시판 목록(`bbs/board/message/list.do?categoryId=1539`)이 해외 자동 접속에 빈 화면 | 서울 서버에서 시험 → 안 되면 선생님 PC Claude 앱 브라우저(로그인 불필요, 수집 시각에 PC만 켜져 있으면 됨) |
| 삼성 | 12/9 20:15 시험 때 사이트 전체 '긴급 점검' 화면 — feeds.json `samsung-global` status find 그대로(다음 회차 다시). `samsungpop.com` 원문 PDF가 해외 접속에 410 → **서울 서버에서는 받기 됨(11/29 17:41, 200·PDF)**. 새 호 목록 화면은 아직 못 찾음(`?MENU_CODE=…`는 안내 화면으로 넘어감) | 최신 호 주소를 찾는 길만 남음 — 선생님이 보시는 목록 주소를 받으면 붙임 |
| 하나 | **12/9 붙음 — feeds.json `hana-gstrategy`·`hana-gindustry`·`hana-gcompany`(`hanaw.com …list.cmd?pid=8&cid=1~3`, `download.cmd?bbsSeq=…`)** | — |
| 한투·KB·키움·NH·신한 | 12/9 시험: 한투 원문은 로그인, KB·키움·신한은 목록이 자바스크립트로만, NH는 서울 서버 접속 안 됨 — feeds.json에 off로 까닭만(우회 안 함, 네이버로 들어오는 것만 씀) | — |
| 신한금융 아카이브 | `shinhangroup.com/kr/archive/business/detail/1008` 참신한 자산전략 요약 공개 | 네이버로 충분 |

### 2-4. 텔레그램
- **@getfeed '석학들의 마켓 (인)사이트 PRO'**: 매일 '데일리 리포트(조회수 순 10건)'와 전략 보고서 링크가 올라온다. 링크는 네이버 리서치 화면·PDF로 간다.
  - **공개 미리보기 `https://t.me/s/getfeed`(채널 목록 화면)는 로그인 없이 글 본문과 링크 주소가 모두 나온다**(11/29 확인). 20건씩, `?before=<번호>`로 앞 글. 코드 `core/reports/telegram.py`.
  - 하루 글 약 150건: '1.📚 Top 리포트'·'5.📚 데일리 리포트'(08:45·10:00 기준, 조회수 순 + 네이버 리서치 링크), 블로그 요약·(In)sight, 해외 속보 번역, 기타.
  - KB증권 리포트(모닝코멘트·장마감코멘트)는 데일리 리포트 1·2위로 매일 들어온다.
  - (`https://t.me/getfeed/<번호>` 한 글 화면은 링크가 빠지니 쓰지 않는다.)
  - 조회수 순 목록 자체는 2-1에서 같은 것을 만든다(`core/reports`, 11/27 1위 KB 모닝코멘트로 일치 확인).
  - **원문 규칙(선생님 지시 11/29 18:01, 편지 20261129-1805-paper → 지휘 본부 확정)**: 서버 `tg-getfeed-pdf`(10:37·22:37, 한 번에 40건)가 링크마다 PDF를 열어 `links.json` 한 건에 `pages`(쪽수)·`us`(미국 주식 여부)·`kept`(원문 보관)·`mp`(모델 포트)를 적는다.
    - 국내 종목분석(`company`)은 열지 않고 뺀다. 나머지는 제목 + 앞 2쪽 글의 미국 말(미국·S&P·나스닥·연준·빅테크·티커 등) 점수 6 이상이면 `us: true` — 국내·미국이 섞인 전략 리포트도 넘으면 미국(Paper가 미국 부분만 씀).
    - **미국이면 쪽수와 상관없이 원문 보관**(11/29 18:20 선생님 "구글 드라이브는 용량 매우 많으니 여기 넣어두면 몇년을 쓸 수 있음" — 18:01의 '15쪽 이상만'을 넓힘): seoks-ledger `reports/<YYYY-MM>/` + 15쪽 이상은 `reports/telegram/getfeed/deep_queue.jsonl`(깊은 분석), 15쪽 미만은 `brief_queue.jsonl`(요지 한 줄). 미국 아님·국내 종목은 쪽수·제목만 남기고 PDF는 지운다.
    - **긴 보관 = 구글 드라이브 `AI/Seoks App/리포트/<YYYY-MM>/`**(백업 폴더 `AI/Seoks App/백업/`과 나란히). 서버 `tg-getfeed-pdf`가 `GDRIVE_RCLONE_TOKEN`(backup-drive와 같은 키 — 선생님 몫 한 번)이 있으면 받자마자 올리고 `links.json`·큐 줄에 `drive` 경로를 적는다. 키가 오기 전에는 seoks-ledger가 임시 창고 — 키가 들어오면 지휘 본부가 그동안 쌓인 원문을 한 번에 올리고, 드라이브에 있는 것은 seoks-ledger에서 뺀다(깃허브에는 경로·쪽수·제목만).
    - 보관한 원문에 모델 포트(모델 포트폴리오·Top Pick·Watchlist 등 + 편입·편출·비중 표)가 보이면 `mp_queue.jsonl`에도 한 줄 → 분석실 = **Seok's Bridge**(Street MP·Brief)가 읽는다(`core/mp/README.md`). 공개 쪽은 티커·편입/편출·주소만, 비중 숫자·문장은 비공개에만.
    - **분석 글(리포트가 아닌 것)**: `tg-getfeed`(2시간마다)가 새 글 중 리포트 목록(📚·네이버 리서치 링크)이 아닌 글 — (In)sight·블로그 요약·해외 속보 번역 등 — 에서 미국 주식 말이 있는 것만 `reports/telegram/getfeed/analysis/<날짜>.jsonl`(`kind` insight·blog·news·etc, `us_score`, 본문 앞 1500자, 링크)로 따로 모은다(11/29 18:20 "텔레그램에 리포트나 분석 자료들이 많으니 잘 활용… pdf나 링크들 잘 활용해봐"). 쓰임: 일간지 센티먼트·핫이슈 후보, 주간지 리포트 인뎁스 보조. 지면에는 요지·출처만.
    - 깊은 분석은 **Paper 저녁 점검(매일 18:40)**이 맡는다(`brief_queue.jsonl` 새 줄은 같은 점검이 원문을 훑어 요지 한 줄만 `report_brief.json`에) — `deep_queue.jsonl`의 새 줄을 끝까지 읽고 news-data `work/<다음 발행일>/report_deep.json`(요지·근거 숫자·미국 종목 영향, 원문 문장 옮기지 않음) → 일간지 총평·주간지 '리포트 인뎁스' 재료. 쪽수 기준은 `TG_MIN_PAGES`(기본 15).
    - 드라이브 키가 늦어 seoks-ledger가 무거워지면(reports 1GB 넘으면) 리포트 원문 전용 비공개 저장소로 옮긴다(선생님 허락 11/29 18:02 "저장소는 더 만들어도 됨").

### 2-5. (12/8 꺼 둠 — 하루 10편 `report-pick`으로 바뀜) 쓸 만한 리포트 보관 — 같은 꼴을 꾸준히 받는 길 (11/30 선생님 "9시에 한번 돌려보고 … 보관해놔 … 동일한 형태로 지속적으로 확인해서 가져올 방법")
- **서버 작업 `report-keep`(월~금 09:00, 코드 `core/reports/keep.py`)**: 2-1 네이버 리서치 전 칸 + 2-4 getfeed 링크에서 아래 셋만 골라 원문을 서버 `share/reports/keep/<종류>/<YYYY-MM>/`에, 목록을 seoks-ledger `reports/keep/index.json`(누적)·`<날짜>.json`(그날 새로)에 둔다. 한 번 본 리포트는 `seen`에 남아 다시 받지 않는다.
  - `rec` 월간·주간 추천(제목에 Weekly·Monthly·월간·주간·탑픽·Top Pick·MP·포트폴리오 등, 2쪽 이상) / `industry` 산업분석 20쪽 이상 / `indepth` 30쪽 이상 또는 '인뎁스·Deep Dive·전망' 20쪽 이상.
  - `voice` 한경·매경 베스트 애널리스트가 쓴 리포트 중 해외 내용이 있는 것(쪽수 상관없음, `WEIGHTS.md` 2-1). 화자별 해외 비율은 원장 `reports/keep/voices.json`.
  - 첫 실행(11/30 09:00): 112건 — 추천 56·산업 54·인뎁스 2(첫날이라 지난 2~3주치가 함께 들어옴, 다음부터 하루 10~20건 예상).
- **텔레그램 검색(`core/mp/probe/tg_search.py`, 작업 `tg-mp-search`)으로 찾은 정기 시리즈** — 파일 이름 꼴이 일정해 다음부터 같은 이름으로 다시 찾을 수 있다: 신한 '월간 해외주식 탑픽 10선'·'해외주식 Weekly', 하나 '[Global ETF] ETF 트렌드 & 포트폴리오'·'Weekly Monitor', 한투 '주요 국가 아마존 뷰티'. 모두 네이버 리서치에도 올라와 report-keep이 이미 받는다 → 텔레그램은 **네이버에 없는 것 찾기용 보조**로만.
  - 지킬 것: 공개 검색(`public:`)은 20번쯤 부르면 텔레그램이 7시간 넘게 막는다(11/30 FloodWait 26,600초). 공개 검색 결과는 쇼핑 광고가 대부분이라 쓸모가 적다 → **내 채널 검색(`mine:`) 위주, 공개 검색은 하루 10번 이하·주 1회**. 세션은 읽기만(글쓰기·가입 안 함).
- **산업·종목 나눠 두기(남은 일)**: 국내종목 칸(`company`) 중 시총 100위 안 종목 리포트를 `keep/company/`로 따로 두는 것 — 종목 이름표는 core 쪽 TOP100 명단을 쓴다.


### 2-6. 리타민 목록 + 한경 컨센서스 원문 (12/07 research 편지)
- **리타민(에프앤가이드 앱)은 목록(TOP30)만 본다** — 유료 가입이 없어 원문은 무료 길에서. 웹판 와이즈리포트(`wisereport.co.kr`) '조회수 Top30'은 로그인(유료)이라 못 쓴다.
- **한경 컨센서스 산업 리포트**: 원문 `https://consensus.hankyung.com/analysis/downpdf?report_idx=<번호>`(로그인 없음). 빠르게 받으면 429 → 4초 간격. 클라우드 컨테이너는 프록시 403, 크롬 확장은 됨, 서울 서버는 아직 시험 안 함(주문 O-hq-한경큰리포트).
- **먼저 리포트함에서 찾기**: 네이버 리서치에 올라오는 20쪽 이상 산업·30쪽 이상 인뎁스는 2-5절 `report-keep`이 평일 09:00 이미 리포트함에 넣는다(11/23~12/07 95건). 한경에만 있는 것(예 LS증권)만 따로 받는다.
- 드라이브 연결 도구 업로드는 파일당 약 3MB 한도 — 큰 PDF는 서버 rclone(`seoks-drive:`, `core/reports/drive.py`)이 올린다.

### 2-7. 매일 심층 리포트 고르기 — research 몫 (**12/8부터 멈춤** — 하루 10편은 서버 `report-pick`이 네이버·텔레그램·한경에서 직접 고른다. research는 서버가 닿지 않는 원천의 20쪽↑·미국 리포트를 찾았을 때만 회신으로 알린다 — 지휘 본부가 대기열에 넣음) (12/07 21:21 선생님 "꾸준히 매일 찾아서 올리는 역할을 하자, 하루 최대 10개까지!!")
- **나눠 맡기**: 기계 몫 = 서버 `report-keep`(네이버 20쪽↑ 산업·30쪽↑ 인뎁스) + 한경 컨센서스(서버가 닿으면 report-keep에 더함 — 주문 O-hq-한경큰리포트 2). research(계정 B 「자료조사」) 몫 = **서버가 못 닿는 원천에서 고르고 올리기**, 하루 새로 올리는 것 최대 10건, 넣으면 `반영 기록` 시트에 한 줄.
- **원천 순서**: ① 리포트함·반영완료에 같은 제목이 있으면 건너뜀 ② 한경 컨센서스 산업·시장(전략)·경제 — 서버가 받기 전까지 ③ 리타민 TOP30(선생님 화면 목록이 올 때) ④ 네이버·한경에 안 올라오는 증권사 리서치 사이트(미래에셋·삼성은 2-3절, NH·KB·한투·키움·메리츠 등). 유료·로그인 원천은 안 씀.
- **고르는 기준**: 20쪽 이상, 정기물(Daily·Weekly·Monthly·주간·월간·Morning·MP) 빼고. 산업·인뎁스·전략이 먼저, 기업 리포트는 30쪽 이상 인뎁스·커버리지 개시만, 연간전망은 넣음. 빼는 분야는 없음 — 대신 **약 7건은 관심 축**(AI 인프라: 반도체·장비·네트워킹·냉각·전력 / 에너지: 가스·전력망·원전·연료전지 / 방산 / AI 활용 SW·사이버보안 / 헬스케어·AI 신약), **약 3건은 그 밖**(새 테마·돈의 흐름 — 12/5 선생님 "편협·관심사만 주지 않는 장치"). 국내 산업이라도 미국 공급망과 이어지는 것 먼저.
- **10건이 넘으면**: 관심 축 → 쪽수 많은 것(30쪽↑ 등급 1.5) → 화자 명부(`core/voices/speakers.json`, 한경·매경 베스트) → 리타민 TOP30에 든 것 → 최신 순. 한 증권사 하루 3건·같은 섹터 3건까지(쏠림 방지).
- **시트 메모 칸**: `research | 분류(산업·인뎁스·전략·기업·연간전망) | 섹터 | N쪽 | 고른 이유(관심 축·그 밖·TOP30 n위·베스트 애널) | 원천(한경 idx=… / 증권사 사이트)`.

### 2-8. 메일로 받는 리서치
- 지메일 「석스-리서치」 — 시킹알파 워치리스트 Seoks Research(세 축 대표 13종목)·Wall Street Breakfast·FactSet·야데니 QuickTakes, 필터로 자동 보관·읽음, 기존 「시킹 알파」 라벨도 저녁 소화가 읽음, 2026-12-07

### 2-9. 고정 원천 틀 (12/9 석스님 "틀이 잡히면 거기서 지속적으로 얻으면 될것 같아. 지금처럼 뭐 할때마다 사방을 찾는게 아니라")
- 원천 목록은 `core/reports/feeds.json` 한 곳 — 연준(베이지북·통화정책·금융안정)·BIS 분기·EIA 단기 에너지 전망·JP모건 Guide to the Markets·ECB(Economic Bulletin·금융안정)·뱅가드 VEMO·SSGA 섹터 차트 팩(시험), 미래에셋 3칸·하나 3칸(12/9 붙음), 삼성증권(점검 중 — find). 꺼 둔 것(까닭은 칸 `why`): IMF·CBO·IEA(403 봇 차단)·블랙록(동의 화면)·세계은행 GEP(최신 호 순서 보장 안 됨)·한투·KB·키움·NH·신한.
- **월 등급(12/9 B 설계)**: `core/reports/feeds_grade.py`(토큰 0) — 원천별 받음·선별 통과·고름·좋은 카드·쓰임·실패를 세어 A(몫 `per_run` +1)·B·C(끔)로, 장부 `reports/feeds/grade.json`. 새 원천은 찾으러 다니지 않고 feeds.json `status: probe`로만 들어온다. 설계 `core/b/results/20261210/리포트원천-지속설계.md`. 서버 `report-feeds`(20:50)가 새 원문만 받아 두고 `report-pick`이 같은 선별로 고른다. 붙었는지는 seoks-ledger `reports/feeds/probe.json`. 원천 늘리기·등급 매기기는 계정 B 일감 `core/b/inbox/20261209-1945-…`.

## 3. 못 쓰는 것
- 깃허브 Actions(11/28부터 안 씀 — 모든 정기 작업은 아마존 서버 `core/runner/jobs.json`).
- 웹 읽기 도구(WebFetch)는 네이버·텔레그램 일부를 막는다 — 확인용으로만.
- 한화 미국주식 5050 MP: 2026년 공개 원천 없음.
