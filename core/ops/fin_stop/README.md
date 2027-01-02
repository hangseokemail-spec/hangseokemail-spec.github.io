# 금융 일 멈춤 (2026-12-28 20:04, 석스님)

석스님 말씀: "모든 금융과 관련된 앱 다 멈춰. 다시 시작하는거야", "금융과 관련된 모든 일을 멈추고 전면 재검토해서 다시 가자". 화면, 자료, 기록, 코드는 그대로 두고 저절로 도는 것만 껐다.

## 브리프 멈춤 (2026-12-30 22:48, 이 절이 아래보다 먼저)
석스님 "브리프를 가판대에서 내리고 내일 해야 할것들 다 멈춰.. 이거 틀을 좀 다시 짜야겠다", "금융데이터 수집을 코드로 하는건 그대로 유지하고". 지난 호와 주소, 자료 받기는 그대로 둔다. 새 말씀이 있을 때만 되살린다.
- 멈춘 것: 서버 작업 brief-precheck, brief-lock, brief-release, brief-live-check. 넘김표의 brief-daily, brief-study(`brief_stopped`로 옮김). 깃허브 작업 brief-safari.yml. 공개는 core/publish/stop/brief.json이 막는다. 가판대 카드는 projects.json의 `hidden`.
- 되살리기: `fin_stop.py on --names brief-precheck,brief-lock,brief-release,brief-live-check`, HANDOFF.json의 `brief_stopped`를 `jobs`로, stop/brief.json 지우기, `hidden` 지우기, `gh api -X PUT repos/<저장소>/actions/workflows/brief-safari.yml/enable`.

## 자료 받기는 끄지 않는다 (2026-12-30 09:34 석스님 "정보 막으면 다 받아 이제", 이 절이 아래보다 먼저)
앱을 멈출 때 자료 받기까지 꺼서 12/30 브리프가 옛 시세로 막혔다. 그래서 자료를 받기만 하는 작업은 앱이 멈춰도 계속 돈다.
- 목록과 '비면 막히는 것'은 `feeds.json` 한 곳. `fin_stop.py off`는 이것을 끄지 않고, 서버 작업 watchdog이 30분마다 꺼진 것을 찾아 편지와 텔레그램으로 알린다.
- 모두 AI를 부르지 않는다. 브리프와 미국 종가가 쓰는 저장소 사본을 쥐지 않게 자료 받기용 사본(허브 `yf`, 장부 `late`)에서 돌고, 오래 걸리는 것은 04:20~08:45에 시작하지 않는다.
- 일부러 안 켠 것

| 작업 | 까닭 |
|---|---|
| toss-us-close, kiwoom-us, stock-data | 미국 종가는 prices-daily가 받고 예비는 alpaca-daily |
| toss-kr-flow | 국내 투자자별 매매는 kiwoom-kr이 받음 |
| fv-insider | 임원 매매는 fh-weekly가 받음 |
| earnings-watch | 공시는 filings-pull이 받음 |
| feed-reports, core-reports, tg-getfeed | 리포트는 report-pick이 하루 5~7편 고름 |
| etf-funetf-rise | 그쪽이 자동 수집을 막음. RISE 보유는 rise-relay와 ETFro로 받음 |
| kr-stocks-daily | 국내 전 종목. 쓰는 앱이 없음 |
| prices-live, alpaca-live, toss-us-live 등 장중 시세 | 켜 둔 앱 가운데 읽는 곳이 없음 |
| hint-day, grok-x-pull | AI를 부름. 모은 글은 fin-read가 읽음 |
| 추천, 매매 알림, 협의체, 기자단, 옛 앱 화면 | 석스님 말씀이 있어야 켬 |

## 지금 상태: 넷만 간다 (2026-12-29 09:12, 이 절이 아래보다 먼저)
석스님 12/29 08:53 "음.. 석스 브리프 보니까 금융과 관련된 모든 것은 현시간부로 스톱". 그 앞에 다시 켠 것을 모두 껐다. 지운 것은 없다. 그 뒤 석스님이 계속하자고 하신 것은 넷이다. 나머지는 석스님의 새 말씀 없이 켜지 않는다.

| 계속 가는 것 | 말씀 | 켜 둔 서버 작업 |
|---|---|---|
| 브리프(새 방식) | 08:56 "일단 브리프를 다시 내자" | brief-precheck, brief-lock, brief-release, brief-live-check(08:36 공개 확인), prices-daily(미국 종가. 직전 거래일 종가가 없으면 잠금이 열리지 않음, AI 안 부름) |
| 실적 레이더 | 09:03 "이번 실적에 한한 분석이 주를 이루면 좋겠고" | fh-earnings(발표 날짜), yf-est와 radar-consensus(시장 예상), filings-pull(공시), radar-call-chase(발표한 회사의 콜 원고), radar-numbers(분기 숫자, 토요일), radar-rebuild(두 앱의 화면 만들기), radar-api-card(새 실적 발표를 아스트라가 한 번 읽음, 회사 하나에 3만 4천 토큰) |
| 기업 TOP100 | 09:03 "기업별로 꾸준히 쌓아나가는 건 기업 top100이 맡아서 하자" | 위와 같은 자료를 함께 씀. top100-daily, top100-daily-late, top100-px(하루 종가와 시가총액. 12/24에 멈춰 있어 12/31 10:23 석스님이 카드에서 고르셔서 켬, AI 안 부름), top100-fund(표의 매출·이익 숫자를 레이더의 새 실적으로 고침. 레이더 화면이 바뀌면 이어 돎. 2027-01-02 07:27 석스님 "실적 레이더 업데이트 되면 기업 top100도 같이 업데이트", AI 안 부름) |
| 기술적 분석 | 09:04 "기술적 분석도 만들어줘" | tech-build(하루 시세 셈, 화~토 06:20). 허브 PR 656이 합쳐질 때부터 돎 |
| 자산관리사 계좌별 추천 회의 | 2027-01-01 11:13 "잘 만들고 여러 ai들의 피드백 받은 후 수정해서 바로 올려", "일단 보면서 고쳐나가야지" | wealth-acct(신호와 기록. 추천을 화면에 내기 전에 꼭 보는 「산 이유가 아직 맞는지」도 1/2부터 여기서 코드로 잼. 같은 것을 재던 wealth-triggers는 계속 꺼 둠), wealth-acct-ai(오퍼스와 아스트라를 부름, 회의 하나 40달러, 하루 30달러 한도), share-facts(발표된 실적과 지표, AI 안 부름), share-news(회사별 큰 소식, 하루 0.5달러 안팎), wealth-scout(후보 명단, AI 안 부름). share-board, 석스 콜, 대세 협의체는 켜지 않음. 급히 멈추기는 `core/wealth/acct_gate.json`의 paused |
| 기관과 대학 리서치 | 2027-01-02 07:42 "리서치 정보들이 매우 소중해서 이거 자동화 시켜서 내용을 확인하고 보고 싶은데" | inst-research(하루 한 번 받고 네온이 읽고 오퍼스가 고름. 장부 reports/inst) |
| 지켜보는 사인 | 12/31 18:24 "그 기업이 그 패턴에 딱 오면 매수 사인, 매도 사인 내고 이유 적어주면" | tech-watch(열 곳의 사인 120개를 적고 채점, 화~토 10:40). 화면에는 내지 않음, AI 안 부름 |
| 100곳 지표 묻기 | 12/31 19:20 "지금 아스트라 1,2 시켜서 100개 기업 다 찾아봐" | signal-ask(비공개 장부 future/signal/ask에 물음이 있을 때만 아스트라 둘이 답함. 없으면 바로 끝남) |
| 세 앱 보강(12/31 10:23 카드) | "추천 순서대로 모두" | earn-days(지난 실적 발표일), radar-gap(이익 예상과 주가가 엇갈린 회사, 이번 주 볼 회사). AI 안 부름 |
| 함께 쓰는 자료(12/29 13:04 "시작해") | 계획서의 자료 다섯과 무료 API | nd-telegram(1순위 폴더), feed-blogs(이웃 6곳), report-pick(하루 5~7편 고르기, 아스트라), feed-industry(반도체 현물가), index-watch(지수 편입), customs10(관세청 수출), fh-weekly(임원 매매, 일요일) |
| 모은 글 읽기(같은 말씀) | 달마다 오는 크레딧으로 하루 한 번 | fin-read(1월 1일부터, 한 달 40달러에서 멈춤) |
| 회사 설명과 새 회사(같은 말씀) | TOP100 회사 설명, 새로 더한 회사의 콜 | firm-story(크레딧, 1월 1일부터), firm-fill(아스트라, 1월 1일부터), radar-new-calls(AI 안 부름), radar-onepage(TOP100 화면 재기, AI 안 부름), radar-ko(새 콜의 문답 풀이, 네온, 12/29 19:59 석스님), top100-call-key(새 콜이 있는 회사만, 아스트라) |
| 회사 기록(같은 말씀) | 계획서의 부품 둘 | firm-promises(약속과 결과), firm-strength(이익의 튼튼함), firm-think(회사 기록), firm-front(첫 화면 자료), firm-about(회사 설명). 새 발표나 공시가 있을 때만 AI를 부름 |
| 멈춰 둔 이음 셋(12/31 17:00 카드에서 「셋 모두 켜기」) | 16:54 석스님 "이제 새로운 뭔가를 하기보다 날카롭게 있는걸 다듬어야 할듯" | fusion-score와 frame-score(옛 판단 채점, AI 안 부름), report-card(report-pick이 고른 5~7편을 아스트라가 끝까지 읽음. 유료 API와 클로드는 쓰지 않게 `CARD_PAID=0`. 밤 신문의 대조를 막지 않게 낮과 초저녁에만 시작) |
| 금융 노선도(12/30 18:45 "다시 켜자.") | 설명을 지금 코드와 맞추고, 코드가 바뀌면 저절로 따라가기 | finance-map(10분마다 다시 만듦), finance-map-put(화면 자료 놓기), fresh-map(자료 기준일 점검), finance-map-daily(코드나 연결, 앱, 작업이 바뀌면 40분 안쪽 간격으로 아스트라가 맞춤, 볼 것이 없으면 돌지 않음) |
| 자산관리사(12/30 05:29 "이제 자산관리사 쪽도 업데이트 할거 하자") | 장부, 비중, 성적만. **계좌별 추천, 매매 알림, 협의체, AI 글은 계속 끔** | wealth-book(화면 입력을 장부로), wealth-port-sync(보유가 바뀌면 아래를 깨움), wealth-daily(하루 한 장), wealth-etf-look(ETF 속 구성), wealth-perf(성적과 목표 셈), wealth-duel(지수와 비교), wealth-trades(매매기록과 달마다 셈, 1/1 석스님 "내 매매기록 알아서 잘 만들어서 한달마다 피드백 줘"), prices-daily(위 셋이 읽는 미국 종가). AI 안 부름 |

지금 켜 둔 것과 tech-build는 radar-api-card, report-pick, firm-promises, firm-strength, firm-think, firm-about, report-card를 빼고 AI를 부르지 않는다. 작업을 더 켤 때는 이 표와 `core/tools/fin_stop.py`의 KEEP에 이름을 더한다. KEEP에 없으면 `off`를 다시 돌릴 때 함께 꺼진다.

- 12/29 08:57에 끈 서버 작업 80개: finance-map, finance-map-put, feed-sec, feed-macro, feed-industry, feed-reports, feed-blogs, freeze, nd-collect, nd-telegram, nd-telegram-rocket, etf-us-changes, etf-us-changes-kick, ui-probe-brief, grok-main-pull, fh-earnings, alpaca-daily, alpaca-news, macro-tga-daily, macro-event-odds, index-watch, toss-master, toss-us-close, toss-kr-close, toss-kr-flow, kis-us-close, kis-us-news, kis-kr-funds, kis-kr-view, etf-krx-daily, kiwoom-kr, kiwoom-us, report-univ, report-feeds, report-sync, prices-daily, prices-kr, prices-doctor, seoks-fg, fusion-score, macro-ecos, macro-cmdty, macro-more-daily, macro-more-short, macro-more-weekly, dup-check, macro-us, earnings-collect, radar-call-chase, newhigh-keep, brief-late-audit, wealth-scoreboard, gemini-sheet-sync, report-pick, report-card, fv-insider, sec-boards, yf-est, yf-est-sp500, radar-consensus, numcheck-daily, late-fill-fresh, frame-score, fresh-gate-brief, datagokr-more-daily, customs10, filings-pull, analyst-score, report-global, rise-relay, future-public, pool-pack, fresh-map, tg-rooms, est-backup-probe, data-normal, firm-strength, hint-day, sec-small, lead-day
- 되살리기: `python3 core/tools/fin_stop.py on --names 이름1,이름2` 뒤 PR을 만들어 합친다. 석스님의 새 말씀이 있을 때만 한다.
- 깃허브 작업 `map-watch.yml`도 다시 껐다. 되살리기: `gh api -X PUT repos/<저장소>/actions/workflows/map-watch.yml/enable`
- 예약 「금융 자료 받기·채점·고장 알림 켜기」(12/29 09:15, trig_01Da8RLo9pc2XouQkJz6dvch)는 돌기 전에 껐다.

## 되살리는 법
| 자리 | 멈춘 방식 | 되살리기 |
|---|---|---|
| 서버 작업(집 PC가 대신 돌리는 것 포함) | `core/runner/jobs.json`에 `enabled: false`와 `fin_stop` 시각. 시각표와 나머지 설정은 그대로 | `python3 core/tools/fin_stop.py on --names 이름1,이름2` 뒤 올리기. 5분 안에 서버가 읽음 |
| 계정 B 정기 몫 | `core/a/HANDOFF.json`의 `fin_stopped`로 옮김 | 위 명령에 몫의 id를 함께 적음 |
| 계정 B 일감 | `core/b/inbox/hold/`로 옮김 | 아직 쓸모 있는 것만 `core/b/inbox/`로 되돌림 |
| 계정 B 편지함의 금융 편지 16장 | `core/ops/fin_stop/a-takeover/`로 옮김 | 아직 쓸모 있는 것만 `core/signal/a-takeover/inbox/`로 되돌림 |
| 계정 A 예약 | 예약을 끔. 이름과 시각은 아래 표 | 예약 화면에서 켜기, 또는 Claude에게 이름을 말하기 |
| 옛 브리프·석코노미 글쓰기 | `core/brief/WRITER.json`이 있으면 정해진 스레드만 씀. `core/brief/RUN-*.md` 맨 위 상자도 같은 뜻 | 그 파일과 상자를 지움 |
| 깃허브 작업 | 워크플로를 끔(아래 표) | `gh api -X PUT repos/<저장소>/actions/workflows/<파일>/enable` |

원래 상태와 멈춘 시각은 `20261228.json`에 한 줄씩 있다. 전부 한 번에 켜려면 `on --all`인데, 재검토 전에는 쓰지 않는다. 이미 꺼져 있던 작업(표시 없음)은 `on`으로도 켜지지 않는다.

## 다시 켠 것 (12/29 새 브리프용, 12/28 20:15)
석스님 12/28 20:07 말씀(브리프는 되면 29일, 늦어도 30일 아침)에 따라 「12월 30일 아침 새 브리프 내기」 스레드가 요청한 17개만 원래 시각으로 켰다.

- 시세와 거시: prices-daily, toss-us-close, feed-macro, macro-us, macro-cmdty, late-fill-fresh, fresh-gate-brief, pool-pack
- 소식 원문: index-watch, feed-sec, alpaca-news, fh-earnings
- 검사와 발행: brief-precheck, brief-lock, brief-release, brief-late-audit, ui-probe-brief

## 순서대로 다시 켜기 (12/28 20:31 석스님 승인)
> **12/28 22:50 석스님 "모든 금융앱은 없다고 생각하면되.. 지금 이게 틀을 잡고 나면 그때 자산관리앱도 있는거야", 22:51 "하나씩 완성해 나가면 됨".** 이 말씀이 아래 표보다 새것이다. 12/31과 1/4에 옛 앱을 켜는 일정은 멈춘다. 석스님의 새 말씀 없이는 켜지 않는다. 새 신문과 12/29 낮의 자료 받기, 채점, 고장 알림은 틀의 바탕이라 그대로 한다. 옛 앱의 화면만 새로 고치는 작업(etf-board 등)은 켜지 않는다. 옛 코드와 자료는 지우지 않는다.

대협의회(SC27-1228) 결론을 석스님이 결정 카드에서 고르셨다. 켜는 일은 대협의회 스레드가 맡고, 시험을 통과한 앱만 켠다.

| 때 | 켜는 것 | 상태 |
|---|---|---|
| 12/28 밤 | 지나면 다시 못 받는 자료: etf-us-changes, etf-us-changes-kick, rise-relay, yf-est, yf-est-sp500, radar-consensus, kis-us-close, macro-event-odds (etf-funetf-rise는 23:32에 다시 끔. FunETF가 자동 접근을 막음) | 켬 |
| 12/29 낮 | 나머지 자료 받기, 채점, 고장 알림 | 48개 켬(08:45). 새 작업 lead-day(앞선 날수 장부), hint-day(10배 힌트), sec-small(작은 미국 회사 공시)도 더함. 이름은 20261228.json에서 확인 |
| 12/31 | 실적 레이더, TOP100, 시장국면, 저울, 타점(급락 위험만) | 멈춤(틀이 선 뒤 다시 정함) |
| 1/4 | 대세, 판단 기준, 석스 콜, 추천 포트를 '검증 전' 표시로 석스님만 보게 | 멈춤(틀이 선 뒤 다시 정함) |
| 계속 끔 | 계좌별 추천과 매매 알림(석스님 말씀이 있어야 켬) | 끔 |

## 계정 A 예약 (이번에 끔)
| 이름 | 원래 시각(KST) | 예약 id |
|---|---|---|
| 표지 그림실 | 매일 05:46, 20:46 | trig_01LxQFrgeDomq8bTfkxBvft4 |
| 금융 기준 월간 평가팀 | 매달 1일 07:13 | trig_01Xc5ARuSorB7mDxC2QKjQhh |
| 금융 기준 월간 대협의체 | 매달 3일 07:27 | trig_01JACVcqExUtuDYUY8HnxNTs |
| Picker 월간 재조정 | 매달 4일 10:37 | trig_01MfyH4Z5yM1RnuEY9nUMArT |
| 석코노미 ⑤ 일요 점검·잠금 | 일 06:31 | trig_01K2HjP8eEc9yDMUjQd8aazx |
| 13F 구루 분기 갱신 | 2·5·8·11월 18일 10:23 | trig_014qJ6JTPQqwQWAXAqksq4By |
| TipRanks 실적 점검 MU | 한 번, 2027-01-02 09:13 | trig_01Mnj9e5ifNeYdkMoRDt7QLi |
| 추천 포트 한 달 점검 | 한 번, 2027-01-10 09:30 | trig_01Jpys2ncA8gX9wwJ8dsnBcM |
| 빅테크 실적 점검 1차 | 한 번, 2027-01-29 07:20 | trig_01PE6fDHEhd8wEofvGpZPR2u |
| 빅테크 실적 점검 2차 | 한 번, 2027-02-06 07:20 | trig_01AAW9kZkaURA8LjZfUs3orW |
| 의회 AI 규제 방향 감시 | 한 번씩 이어 걸기, 다음 2027-01-10 19:47 | trig_011HSAZmuMyGtdGYp1ETkKWK |

## 깃허브 작업 (이번에 끔)
| 저장소 | 파일 | 원래 |
|---|---|---|
| 허브 | map-watch.yml | 15분마다 |
| 허브 | bridge-model, chart-api, chart-daily, chart-live, core-fresh, stock-add-ticker, stock-data, stock-fund | 손으로 부를 때만 |

## 일부러 남긴 것
그록 X 수집은 석스님 말씀(12/28 20:17)으로 계속한다. 글은 `core/grok/inbox/`에 쌓이기만 하고, 평가와 다른 앱으로 넘기는 일은 멈춰 있다.

게임, 아이 앱, 독서기록장, 학교, Nova, 단골집, 앨범, 가판대 배포, 서버 백업과 디스크 점검, 텔레그램과 장애 알림. 여러 일을 함께 맡는 편지 전달, 주문서 실행기, 지휘 결과 줍기, 일요일 성장 정리, AI 일감 통로도 남겼다. 이 통로에 금융 일감이 새로 들어오면 맨 위 규칙(CLAUDE.md)에 따라 하지 않는다.

## 노선도 감시만 먼저 켬(12/28 23:15)
석스님이 12/28 23:10 디자인팀 채팅에서 "노선도 자동 갱신도 오늘 만들어서 내일 어침에 바로 보여줘"라고 하셔서(전략팀이 전함) 12/29 낮에 켤 고장 감시 가운데 노선도 몫을 당겼다. 켠 것: 서버 작업 finance-map, finance-map-put, fresh-map, 깃허브 작업 map-watch.yml. AI를 부르지 않고 옛 앱의 작업을 깨우지 않는다. finance-map-daily는 AI를 부르므로 그대로 쉰다.
되돌리기: 세 이름을 jobs.json에서 enabled false로, `gh api -X PUT repos/hangseokemail-spec/hangseokemail-spec.github.io/actions/workflows/map-watch.yml/disable`.
