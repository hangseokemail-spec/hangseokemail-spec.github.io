# '이 기업 사요? 마요?' — 요청 때 절차 (채팅에서 "NVDA 사요?" "애플 살까?" 같은 말을 받으면 — 앱의 '판정 의뢰하기' 단추가 복사해 주는 문구도 같다)

선생님 지시(2026-11-25): 기술적 분석 + 기업 세부 분석(TOP100) + 증시 풍향계·현황판 + 석스 페이퍼를 보고 "나만의 자산관리사처럼 냉철하고 철저하게" 사요·기다려요·마요를 답한다. 판단은 **오퍼스 3명(기술·기업·시장 담당) + 페이블 1명(자산관리사, 최종)**. 판정은 **요청할 때만** 만든다(정기 판정 없음).
저장소 맨 위 CLAUDE.md와 chart/CLAUDE.md 규칙을 따른다(한국어, `git pull --rebase`, 커밋 신원, 화면에 모델 이름 금지).

## 1. 준비 (5~10분)
1. `cd chart/tools && git pull --rebase`. 패키지는 WEEKLY.md 0단계.
2. 그 종목이 이 앱 분석 대상(`data/t/<티커>.json`)에 없으면: `db/watch.json`에 더하고 `python3 universe.py --offline` → `python3 fetch.py /tmp/chart_px`(처음이면 전부, 2~3분) → `python3 engine.py /tmp/chart_px <티커>`. 있어도 종가가 이틀 넘게 묵었으면 같은 방법으로 그 종목만 다시 계산.
3. `python3 sayo.py prep <티커>` → `/tmp/sayo/<티커>/packet.json`(기술·TOP100 기업 자료·풍향계·현황판 해설·석스 페이퍼 최근 두 호).
   - **지난 판정이 있으면 자동으로 '갱신' 묶음**(선생님 지시 2026-11-25 "한번 판단한 정보는 데이터베이스에 남겨서 … 새롭게 갱신된 정보만 추가해서"): 지난 판정 + 그 뒤 바뀐 것(코드 비교) + 지금 자료 중 바뀐 부분만. 담당·자산관리사는 지난 근거에서 출발해 바뀐 것만 따진다(prompts/sayo.md '갱신 판정'). 처음부터 다시 보려면 `--full`.

## 2. 담당 셋 (오퍼스, 동시에 — 서로 모르게)
Agent 세 개를 한 메시지에서 띄운다: model "opus", subagent_type "general-purpose". 지시는 `chart/prompts/sayo.md`의 '공통' + 각자 역할 부분을 그대로 붙이고,
"묶음: /tmp/sayo/<티커>/packet.json, 결과: /tmp/sayo/<티커>/opinion_{tech|biz|macro}.json"을 알려 준다. 형식이 틀리면 그 담당에게만 다시 맡긴다.

## 3. 자산관리사 (페이블, 최종)
Agent 하나: model "fable", subagent_type "general-purpose". '공통' + '자산관리사' 부분 + 묶음·세 답 파일 경로, 결과 `/tmp/sayo/<티커>/final.json`.
페이블을 부를 수 없으면 네가 대신하고 화면 기록(`panel_note`)과 보고에 적는다.

## 4. 기록·올리기
- `python3 sayo.py write <티커>` → `data/sayo/<티커>.json`(화면용 이력, 최신이 앞, 다음 비교용 숫자 `snap` 포함) + `data/sayo/index.json`(판정 난 종목 목록) + **`db/sayo/<티커>/<날짜-시각>.json`(근거 데이터베이스: 묶음·담당 셋 의견·최종 결론 통째)**.
- `cd ../.. && git pull --rebase && git add chart/data/sayo chart/db/sayo chart/db/watch.json chart/data && git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -m "차트: <티커> 사요? 마요? <판정>" && git -c push.negotiate=true push origin main` → 1~10분 뒤 실제 주소 `/chart/#<티커>`의 '사요? 마요?' 탭 확인.
- 프로젝트 도구가 있으면 `claude/ta-db/tickers/<티커>.md`에 한 단락(날짜, 판정, 한 줄 결론, 가격 계획).

## 5. 채팅 답 (짧게)
판정과 한 줄 결론 → 지금 할 일 → 가격 계획(매수·손절·줄이기) → 볼 것 → 가장 큰 위험 → 주소. 끝에 "차트·기업 자료로 본 참고 판단이며 투자 권유가 아닙니다".

## 화면 (선생님 지시 2026-11-25: 첫 페이지에서는 사요? 마요?를 모두 빼고, 이 탭 안에서 묻는 것만 답한다)
- 종목 화면 위 탭 **차트 분석 | 사요? 마요?** 에만 있다. 판정이 있으면 최신 판정(지난 판정 대비 바뀐 점 포함)과 지난 판정 목록, '다시 물어보기'.
- 판정이 없으면 '판정 의뢰하기' 단추: 의뢰 문구("<티커> 사요? …")를 복사하고 Claude의 「기술적 분석 앱」 프로젝트를 연다 → 선생님이 채팅에 붙여 보내면 이 절차대로 판정해 답하고 탭에 올린다.
- 판정은 의뢰한 종목만 만든다(매일·매주 미리 만들지 않음).
