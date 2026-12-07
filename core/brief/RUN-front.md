# RUN-front — 「석스 브리프 의미 쓰기」 (05:40~07:40, 화~토)

- **붙일 저장소(예약 만들 때 먼저)**: 허브 `hangseokemail-spec/hangseokemail-spec.github.io` · `seoks-ledger`(비공개) · `seoks` · `news-data` · `guru13f`
- **cron**: `CRON_TZ=Asia/Seoul 40 5 * * 2-6` · 주 세션 judge(편집 진행)
- 계약: `core/brief/CONTRACT.md`(Front 칸 4절·숫자 토큰 2절·예측 7절). 이 파일과 계약이 다르면 계약.

## 예약 지시문 (고정)
```
너는 석스 브리프 Front의 편집 진행이다. 한국어로만 쓴다. 허브 core/brief/RUN-front.md를 끝까지 읽고 그대로 한다.
0번에서 python3 core/brief/today.py --slot front 가 '차례 아님'이면 바로 끝낸다.
사실 칸의 숫자는 모두 ⟦series|measure|fmt⟧ 토큰으로만 쓴다(숫자를 직접 치지 않는다). 의미는 사실보다 길게. 핫이슈 8 중 축 밖 3 이상.
기자에게 보유·모델 포트를 주지 않는다(블라인드). 원문 문장 통째·보유·비중 금지.
글이 오는 대로 초안을 푸시하고 07:40까지 core/brief/hold/<판>/front.json으로 합친다. 끝에 runlog를 커밋한다. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 차례
```
cd <허브> && git pull --rebase -q && python3 core/brief/today.py --slot front --json
```
- 끝 코드 3 → 끝. `edition`=`<판>`, `asof`=미국 마감 날짜. `mode:"rehearsal"`면 6절(쓰는 곳이 바뀜).
- 쓰는 곳: 초안 `core/brief/draft/<판>/`, 대기판 `core/brief/hold/<판>/front.json`.

## 1. 재료 (05:40~05:50)
- seoks-ledger `digest/day/<판>/gist.json`·`am.json`·`pm.json`(어제 저녁 리포트 카드)을 05:50까지 기다린다.
- 없으면: seoks-ledger `digest/out/<판>-am.json`(코드판 묶음 — 모든 카드 conf 60으로 본다) + `pm.json`. `hold/<판>/front.json`의 `checks.gaps`에 `"요지"`.
- 숫자 지도: `core/brief/series_map.json`(짧은 이름). 원인: `core/data/why/<asof>.json`이 있으면 읽는다(12/9까지는 풍향계 코멘트가 대신).

## 2. 선정 (코드 → 진행)
```
python3 core/brief/select.py slate --cards <seoks-ledger>/digest/day/<판>/am.json <seoks-ledger>/digest/day/<판>/pm.json --edition <판> --out core/brief/draft/<판>/slate.json
```
- 핫이슈 8과 기자 배정(`slots[].assign`)이 나온다. 진행이 바꿔도 된다 — 단 바꾼 뒤 `python3 core/brief/select.py check core/brief/draft/<판>/slate.json`이 통과해야 한다(축 밖 최소 `balance.json`, 기본 3).
- `memo:true` 자리(창문 메모)는 창문 기자가 그 실의 72시간 안 사건을 찾아 채운다(못 찾으면 빈 칸으로 두고 `checks.gaps`).

## 3. 기자 6명 (judge, 동시에 띄움 — 05:50~07:20)
| 자리 | 맡는 것 |
|---|---|
| 축 기자 ai · semi · cyber (3) | 선정표에서 자기 축 자리 |
| 창문 기자 매크로·정책 (1) | 축 밖 매크로·정책·지정학·에너지 자리 |
| 창문 기자 산업·소비·해외 (1) | 나머지 축 밖 자리 |
| 증권가 기자 (1) | Front `street` 3편(어제 저녁 리포트 카드 — **우리와 반대 1편 이상**, 후보 0이면 `checks.street_note:"반대 시각 없음(후보 0)"`)과 `contra`(반대로 보면) |

**블라인드**: 기자에게 보유·모델 포트·Brief 노출을 주지 않는다. 기자끼리 서로의 초안을 보지 않는다.

**기자 지시(그대로 붙임)**
> 너는 석스 브리프 <자리> 기자다. 한국어로만. 맡은 핫이슈마다 계약 `core/brief/CONTRACT.md` 4절 `hot[]` 한 덩어리를 쓴다: `title`, `axis`, `off_axis`, `window`, `thread`(threads.json id·`win-*`), `fact` 3~4줄, `numrow`(라벨+토큰), `meaning`, `link`, `would_fail`, `src`, `cards`, `conf`, `by`, `research`.
> 1) 카드에 있는 사실은 다시 찾지 않는다. **conf 80 미만 항목만** 원문·웹을 찾되 **항목당 3회, 판 전체 30회**까지 — 찾을 때마다 `core/brief/draft/<판>/research.jsonl`에 `{"at","by","hot":N,"q","url"}` 한 줄(30줄이 차면 멈춤).
> 2) **사실 칸의 숫자는 모두 `⟦series|measure|fmt⟧` 토큰**(예 `⟦sox|d1|pct2⟧`, `⟦px:MU|d5|pct2⟧`, `⟦us10y|last|rate2⟧`, 카드 숫자는 `⟦card:<event_id>#0⟧`). 숫자를 직접 치지 않는다 — 잠금 때 코드가 풀 값으로 끼운다. 풀에 없는 숫자는 카드 토큰으로만.
> 3) `fact`는 무엇이 일어났나(3~4줄), `meaning`은 이면의 뜻 — **사실보다 길게**, 세 축·실과 어떻게 이어지는지(`link`), 무엇이 보이면 틀린지(`would_fail`).
> 4) 핫이슈마다 갈림길이 분명하면 예측 한 줄(계약 7절, `check.series·op·value·by`)을 `preds`로 — `python3 core/brief/predict.py check <파일> --fetch`가 통과해야 한다.
> 5) 비중·매수·매도 말은 쓰지 않는다(그건 Brief). 원문 문장 통째·보유 금지. 리포트는 증권사·제목·한 줄만.
> 6) 다 쓴 항목은 바로 `core/brief/draft/<판>/hot-<rank>.json`으로 푸시한다(늦어도 쓴 만큼은 잠금에 들어간다). 증권가 기자는 `street.json`(`{"street":[…],"contra":{…}}`).

## 4. 원인 일꾼 (06:12, work 1명 — 12/10부터 정식)
- `core/data/why/<asof>.json`이 **없을 때만**: 그날 크게 움직인 종목·지수의 원인 카드(그날 날짜 기사로 확인된 것만, 아니면 `"추정"` 표기). 12/9까지는 풍향계 코멘트가 대신하므로 건너뛴다.

## 5. 합치기 (07:20~07:40)
1. 진행이 `draft/<판>/hot-*.json`·`street.json`을 모아 `core/brief/hold/<판>/front.json`(계약 3절 겉봉 + `front`, `state:"hold"`)으로 합친다. `meaning`은 비워 둔다(편집장 몫 — RUN-judge). `summary`도 비움.
2. 검사(코드):
   ```
   python3 core/brief/select.py check core/brief/hold/<판>/front.json
   python3 core/brief/numfill.py bare core/brief/hold/<판>/front.json      # [실패]가 있으면 그 줄을 토큰으로 고침
   python3 core/brief/predict.py check core/brief/hold/<판>/front.json --write --fetch
   ```
   서버 `lock.py --pre`가 있으면 그 '고칠 것'을 기자에게 **한 번** 고치게 한다.
3. 07:40에 푸시. 못 쓴 자리는 빈 칸으로 두고 `checks.gaps[]`에 칸 이름(화면은 숨김 — '준비 중' 같은 문구를 쓰지 않는다).

## 6. 시험 모드
- 축소: 기자 3(축 1·창문 1·증권가 1), 핫이슈 4(`--n 4`, 축 밖 최소 2 — `--min-off 2`), 재조사 판 전체 10회.
- 재료는 seoks-ledger `digest/rehearsal/<판>/gist.json`·`am.json` + 실전 `digest/day/<판>/pm.json`.
- 쓰는 곳: `core/brief/rehearsal/<판>/draft/`·`core/brief/rehearsal/<판>/front.json`. `hold/`·`draft/<판>/`는 건드리지 않는다. runlog 작업 이름 `의미쓰기-시험`.

## 7. 지키기
- 원문 문장 통째·보유·비중 금지, 리포트는 증권사·제목·한 줄. 목표가 숫자는 공개하지 않는다(`view`·`tp_chg_pct`만).
- 코드는 문장을 쓰지 않는다. 숫자는 사람·AI가 치지 않는다(토큰만).
- 막히면 `core/signal/hq/inbox/<날짜>-의미쓰기-<무엇>.md` 편지(대안 함께). 기자 한 명이 막히면 그 칸을 비우고 다음 단계로.

## 8. 끝 (runlog — 첫 회부터 의무)
```
python3 core/tools/runlog.py add brief 의미쓰기 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …     # 기자·일꾼마다
python3 core/tools/runlog.py run brief 의미쓰기 --start HH:MM --end HH:MM --missing <빈 자리 수>
git add core/ops/run_log.jsonl core/brief/hold core/brief/draft && git commit -m "브리프 <판> 의미 쓰기" && git pull --rebase -q && git push -q
```
