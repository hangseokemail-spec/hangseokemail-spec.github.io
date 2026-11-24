# '이 기업 사요? 마요?' — 요청 때 절차 (채팅에서 "NVDA 사요?" "애플 살까?" 같은 말을 받으면)

선생님 지시(2026-11-25): 기술적 분석 + 기업 세부 분석(TOP100) + 증시 풍향계·현황판 + 석스 페이퍼를 보고 "나만의 자산관리사처럼 냉철하고 철저하게" 사요·기다려요·마요를 답한다. 판단은 **오퍼스 3명(기술·기업·시장 담당) + 페이블 1명(자산관리사, 최종)**. 판정은 **요청할 때만** 만든다(정기 판정 없음).
저장소 맨 위 CLAUDE.md와 chart/CLAUDE.md 규칙을 따른다(한국어, `git pull --rebase`, 커밋 신원, 화면에 모델 이름 금지).

## 1. 준비 (5~10분)
1. `cd chart/tools && git pull --rebase`. 패키지는 WEEKLY.md 0단계.
2. 그 종목이 이 앱 분석 대상(`data/t/<티커>.json`)에 없으면: `db/watch.json`에 더하고 `python3 universe.py --offline` → `python3 fetch.py /tmp/chart_px`(처음이면 전부, 2~3분) → `python3 engine.py /tmp/chart_px <티커>`. 있어도 종가가 이틀 넘게 묵었으면 같은 방법으로 그 종목만 다시 계산.
3. `python3 sayo.py prep <티커>` → `/tmp/sayo/<티커>/packet.json`(기술·TOP100 기업 자료·풍향계·현황판 해설·석스 페이퍼 최근 두 호).

## 2. 담당 셋 (오퍼스, 동시에 — 서로 모르게)
Agent 세 개를 한 메시지에서 띄운다: model "opus", subagent_type "general-purpose". 지시는 `chart/prompts/sayo.md`의 '공통' + 각자 역할 부분을 그대로 붙이고,
"묶음: /tmp/sayo/<티커>/packet.json, 결과: /tmp/sayo/<티커>/opinion_{tech|biz|macro}.json"을 알려 준다. 형식이 틀리면 그 담당에게만 다시 맡긴다.

## 3. 자산관리사 (페이블, 최종)
Agent 하나: model "fable", subagent_type "general-purpose". '공통' + '자산관리사' 부분 + 묶음·세 답 파일 경로, 결과 `/tmp/sayo/<티커>/final.json`.
페이블을 부를 수 없으면 네가 대신하고 화면 기록(`panel_note`)과 보고에 적는다.

## 4. 기록·올리기
- `python3 sayo.py write <티커>` → `data/sayo/<티커>.json`(이력, 최신이 앞) + `data/sayo/index.json`(모아 보기 목록).
- `cd ../.. && git pull --rebase && git add chart/data/sayo chart/db/watch.json chart/data && git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -m "차트: <티커> 사요? 마요? <판정>" && git -c push.negotiate=true push origin main` → 1~10분 뒤 실제 주소 `/chart/#<티커>`의 '사요? 마요?' 탭 확인.
- 프로젝트 도구가 있으면 `claude/ta-db/tickers/<티커>.md`에 한 단락(날짜, 판정, 한 줄 결론, 가격 계획).

## 5. 채팅 답 (짧게)
판정과 한 줄 결론 → 지금 할 일 → 가격 계획(매수·손절·줄이기) → 볼 것 → 가장 큰 위험 → 주소. 끝에 "차트·기업 자료로 본 참고 판단이며 투자 권유가 아닙니다".

## 화면
- 종목 화면 위 탭 **차트 분석 | 사요? 마요?** — 판정이 없으면 "아직 판정이 없어요"와 요청 방법.
- 머리의 **사요? 마요?** 링크 → 모아 보는 페이지(`#sayo`, 판정 난 종목 목록 → 누르면 그 종목의 탭).
- 오늘의 TOP10 칸에서도 종목마다 '사요? 마요?'로 바로 갈 수 있다(판정이 있을 때).
