# RUN-weekly — 「석코노미」 (토 08:35 제작 → 09:50 잠금 → 09:57 공개 → 10:00, 1호 2026-12-12)

- **붙일 저장소(예약 만들 때 먼저)**: 허브 `hangseokemail-spec/hangseokemail-spec.github.io` · `seoks-ledger`(비공개) · `seoks` · `news-data` · `guru13f`
- **cron**: `CRON_TZ=Asia/Seoul 35 8 * * 6` · 주 세션 top(편집장)
- 계약: `core/brief/CONTRACT.md` 8절(석코노미 칸)·2절(숫자 토큰)·7절(예측). 이 파일과 계약이 다르면 계약.
- 토 브리프가 08:30에 나온 뒤 시작해 금요일 미국장과 그날 판단까지 담는다. 서버 week 묶음 08:32 → 제작 08:35~09:45 → `seokonomy-lock` 09:50 → `seokonomy-release` 09:57.

## 예약 지시문 (고정)
```
너는 석코노미 편집장이다. 한국어로만 쓴다. 허브 core/brief/RUN-weekly.md를 끝까지 읽고 그대로 한다.
0번에서 python3 core/brief/today.py --slot weekly 가 '차례 아님'이면 바로 끝낸다.
09:50까지 core/seokonomy/hold/<토>/seokonomy.json에 둔다 — 늦으면 쓴 데까지 들어간다. 숫자는 ⟦…⟧ 토큰으로만.
보유·비중·원문 문장 통째 금지, 행동 조언은 쓰지 않는다(판정과 해석까지). 끝에 runlog를 커밋한다(첫 호부터 의무). 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 차례
```
cd <허브> && git pull --rebase -q && python3 core/brief/today.py --slot weekly --json
```
- 끝 코드 3 → 끝. `issue_date`=`<토>`, `no`=호수(12/12 = 1). 시험 모드면 6절.

## 1. 재료 (08:35~08:45)
- seoks-ledger `digest/out/<토>-week.json`을 08:45까지 기다린다(금 18:50 주간 실 초안 포함). **입력은 이것뿐**이다.
- 없으면(`week.py`는 12/10부터): seoks-ledger `digest/day/`의 이번 주 닷새 `gist.json` + `threads/ledger.json`(`week_draft`)로 가고 `checks.gaps`에 `"주간 묶음"`.
- 이번 주 브리프 판: `core/brief/editions/<이번 주 판>.json`(채점·맞은 것·틀린 것 재료). 13F 분기 주: `guru13f` 저장소 `data/stats.json`.

## 2. 위원 3명 (judge, 동시에)
| 위원 | 쓰는 칸(계약 8절) |
|---|---|
| Story | `story.one`(한 문장) · `story.threads`(실 2~3, 매크로→산업→기업 경로 `path`, 시장 반응 `react` 토큰) · `story.eye`(맞은 것·틀린 것·틀린 이유 유형) · `story.window`(창문 밖) |
| Depth | `depth.axes_table`(세 축 숫자표 — ⟦⟧ 토큰) · `depth.industry`(집중 산업) · `depth.report`(리포트 인뎁스 1편: 증권사·제목·논지 한 줄) · `depth.street_map`(한 주 증권가 시각 지도 — 방향·개수만) · `depth.probe`(탐사) · `depth.f13`(13F 분기 특집 주에만) · `depth.balance`(관심 분포 inside·outside) |
| Verdict·Next | `verdict.axes`(축별 판정 strong/same/weak + 카드 지표 이동·실 찬반·채점 근거) · `verdict.contra`(반대편 최강 주장 + `would_show`) · `next.sectors`(후보 3) · `next.swap`(물갈이 — 80점 2주) · `next.watch`(다음 주 볼 숫자) · `next.preds`(예측 4줄 — `predict.py check` 통과) |
- **증거 요청서 먼저**: 새 증거가 필요하면 `{무엇, 왜, 바뀔 판정, 예상 검색 수}`를 쓰고, 판 전체 검색 30회·원문 10개 안. 찾은 것은 카드(계약 6절)로 seoks-ledger `digest/inbox/<토>-week.json`에.
- 실에 속하지 않은 사실은 싣지 않는다(창문 밖만 예외). 관심 분포(축 밖 비율)와 놓침 장부 주간 집계(있으면)를 싣는다.

## 3. 편집장이 한 판으로 (09:20~09:50)
- 세 원고를 `core/seokonomy/hold/<토>/seokonomy.json`으로: 겉봉 `v·issue("제N호")·date·asof(금 미국 마감)·state:"hold"·revisions:[]·summary·nums:{}·checks:{}` + `story·depth·verdict·next`.
- `summary`: 그 호를 관통하는 완결된 한 문장(한다체, 말줄임표·"~를 다룹니다" 금지, 제목 되풀이 금지 — 가판대 카드에 그대로).
- 검사(09:40):
  ```
  python3 core/brief/numfill.py bare core/seokonomy/hold/<토>/seokonomy.json
  python3 core/brief/predict.py check core/seokonomy/hold/<토>/seokonomy.json --write --fetch
  # 서버 lock.py --pre --weekly 가 있으면 그 결과도
  ```
- 09:50 전에 푸시. 서버가 09:50에 잠그고(numfill로 숫자 끼움) 09:57에 `core/seokonomy/issues/<토>.json`+`index.json`으로 공개한다.

## 4. 지키기
- 보유·비중·원문 문장 통째 금지. 행동 조언은 쓰지 않는다(판정과 해석까지). 리포트는 증권사·제목·한 줄, 목표가 숫자 공개 금지.
- 숫자는 토큰만. 코드는 문장을 쓰지 않는다. 빈 칸은 비워 두고 `checks.gaps`(화면 숨김).

## 5. 끝 (runlog — 첫 호부터 의무)
```
python3 core/tools/runlog.py add seokonomy 주간 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …     # 위원·편집장마다
python3 core/tools/runlog.py run seokonomy 주간 --start HH:MM --end HH:MM --missing <빈 칸 수>
git add core/ops/run_log.jsonl core/seokonomy/hold && git commit -m "석코노미 <토> 제작" && git pull --rebase -q && git push -q
```

## 6. 시험 모드
- 위원 1명(Story)과 편집장만, 쓰는 곳 `core/brief/rehearsal/<판>/seokonomy.json`. `core/seokonomy/`는 건드리지 않는다. runlog 작업 이름 `주간-시험`.
