# 석스 브리프·석코노미 파일 계약 (1판, 2026-12-07 20:30)

화면(A)·공정(B)·서버(C)가 이 한 장만 보고 맞춘다. 근거: `core/council/2026-12-05-two-papers/runbook/RUNBOOK.md` 1절 판정표(1~20) > `S2-공정.md` 1절 > `S1-화면.md`. **이 문서와 설계서가 다르면 이 문서.** 칸을 바꿀 때는 이 문서를 먼저 고치고 같은 커밋에 코드를 고친다.
'선택'이라 적힌 칸은 없어도 된다(화면은 없으면 그 칸을 숨긴다 — 안내 문구를 쓰지 않는다).

## 0. 날짜 말
- `edition`(판) = 공개하는 KST 날짜 `YYYY-MM-DD`(12/8 화 = 제1호). 화~토, 미국 휴장 다음 날 쉼(`core/calendar.json`). 판정은 `python3 core/brief/today.py`.
- `asof` = 그 판이 쓴 미국 마감 날짜(12/8판 → 2026-12-07). 시험 판은 2026-12-04(판정 17).
- 시각은 모두 KST ISO(`2026-12-08T08:30:00+09:00`).

## 1. 경로 (쓰는 쪽 → 읽는 쪽)
| 무엇 | 경로 | 쓰는 쪽 | 읽는 쪽 | 공개 |
|---|---|---|---|---|
| 덩이 결과·합친 목록 | seoks-ledger `digest/day/<판>/tri/tri-N.jsonl` → `merged.json`(triage.py merge), `fringe.json`(select.py fringe) | 예약 ① am | 예약 ① am | 아니오 |
| 선정표 | `core/brief/draft/<판>/slate.json`(select.py slate) | 예약 ② | 예약 ②, lock.py --pre | 아니오 |
| 초안 조각 | `core/brief/draft/<판>/`(hot-N.json·street.json·slate.json·research.jsonl·r1-<자리>.md) | 예약 ②③ | 예약 ②③, lock.py --pre | 아니오(배포 묶음 제외) |
| 대기판 Front | `core/brief/hold/<판>/front.json` | 예약 ② 의미 쓰기(07:40까지), 편집장이 `meaning`만 덧씀 | lock.py | 아니오 |
| 대기판 Brief | `core/brief/hold/<판>/brief.json` | 예약 ③ 의장(08:05까지) | lock.py | 아니오 |
| 검사 결과 | `core/brief/check/<판>-<HHMM>.json` | lock.py --pre(08:05·08:12) | 예약 ③ | 아니오 |
| 잠근 판 | `core/brief/locked/<판>.json` | lock.py --lock(08:20, 숫자 끼움 끝난 판) | release.py, brief-switch(08:22) | 아니오 |
| **공개 판** | `core/brief/editions/<판>.json` | release.py(08:27) | 화면 `brief/` | 예 |
| 지난 호 목록 | `core/brief/editions/index.json` | release.py | 화면 | 예 |
| 가판대 | `core/brief/hub.json` | release.py | hub.js `hub` 어댑터 | 예 |
| 보유 암호문 | `core/brief/vault/<판>.json` = `{v,kdf,iter:250000,salt,iv,ct}` | release.py(서버 비밀값 `BRIEF_LOCK_PASS`) | 화면 lock.js | 예(암호문만) |
| 숫자 지도 | `core/brief/series_map.json` | 사람(본부) | numfill.py, predict.py | 예 |
| 시험 판 | `core/brief/rehearsal/<판>/{front,brief,locked,edition}.json`·`draft/` | 시험 모드의 예약 ②③·lock·release | 본부 | 아니오 |
| 시험 모드 스위치 | `core/brief/rehearsal/ON` | 본부 | today.py | 아니오 |
| 시험 소화물 | seoks-ledger `digest/rehearsal/<판>/am.json`·`gist.json`·`tri/`(비공개라 허브 아님) | 시험 모드 예약 ① am | 시험 모드 예약 ②③ | 아니오 |
| 표본 | `core/brief/sample/2026-12-08.json`(공개 판 모양)·`hold-front.json`(토큰 남은 대기판) | 본부 | 화면·코드 시험 | 예 |
| 소화물 | seoks-ledger `digest/day/<판>/am.json`·`pm.json`·`gist.json`, 사본 `digest/inbox/` | 예약 ① | 예약 ②③④ | 아니오(비공개 저장소) |
| 정리층 | seoks-ledger `digest/clean/<판>-am/chunk-N.jsonl`+`clean.done` | 서버 brief-clean | 예약 ① | 아니오 |
| 리포트 대기열 | seoks-ledger `digest/queue/<판>-reports.json`, 없으면 `digest/queue/latest.json` | 서버 pick | 예약 ① pm | 아니오 |
| 석코노미 대기 | `core/seokonomy/hold/<토>/seokonomy.json` | 예약 ④(09:50까지) | seokonomy-lock(토 09:50) | 아니오 |
| 석코노미 공개 | `core/seokonomy/issues/<토>.json` + `core/seokonomy/issues/index.json` | seokonomy-release(토 09:57) | 화면 `seokonomy/`, 가판대 index 어댑터 | 예 |

배포 예외 경로(판정 16): `brief/** seokonomy/** core/brief/editions/** core/brief/hub.json core/seokonomy/issues/**`만. `hold/ locked/ draft/ check/ rehearsal/`는 배포를 부르지 않는다.
상태 흐름: 초안(draft) → 대기(hold) → 잠금(locked) → 공개(published) → 수정판(revised, `lock.py --revise`가 `revisions[]`에 한 줄 더하고 다시 release).

## 2. 숫자 토큰 — 쓰는 글에는 `⟦…⟧` 하나뿐 (판정 7)
- AI가 쓰는 모든 글(대기판)의 숫자는 `⟦series|measure|fmt⟧`. 사람·AI가 숫자를 직접 치지 않는다(사실 칸이면 lock이 막고, 의미 칸이면 경고).
  - series: `px:<티커>`(시세 풀 종가, `prices.get_daily(allow_fetch=False)`) · `fred:<id>`·`ecos:<id>`(`ledger.get_series(asof)`) · `json:<허브 경로>#<점 경로>`(예 `json:core/data/odds.json#fomc.cut`) · 짧은 이름(`spx`, `us10y` …)은 `series_map.json`이 풀어 줌.
  - measure: `last`(값) · `d1`·`d5`·`d20`(그 영업일 전 대비 — 수익률은 %, 금리는 bp 차) · `ytd` · `pctile1y`(1년 백분위 0~100) · `date`(기준일).
  - fmt: `pct1`·`pct2`(부호 붙은 %) · `bp`(부호 붙은 bp) · `num0`·`num1`·`num2` · `usd`(달러, 소수 둘) · `krw`(원, 소수 하나) · `rate2`(금리 수준 %, 부호 없음) · `date`(M/D). 금리 계열(`series_map.json` `rate:true`)의 `d1·d5·d20·ytd`는 bp 차이로 셈(`bp`), 다른 계열은 % 변화.
  - 카드 숫자: `⟦card:<event_id>#<n>⟧`(그 카드 `nums[n]`의 `v`·`u` 그대로).
- 08:20 잠금 때 `numfill.py`가 토큰을 차례대로 `{{n1}}`·`{{n2}}`…로 바꾸고(같은 토큰은 같은 번호) 겉봉 `nums`를 채운다:
  `nums.n1 = {"v": -4.47, "unit": "%", "asof": "2026-12-04", "src": "시세 풀", "tok": "px:MU|d1|pct2"}` — `v`는 fmt대로 반올림한 수(날짜면 문자열), `unit`은 `% bp $ 원 ''` 중 하나, `tok`은 감사용(화면은 안 씀).
- 못 찾으면 그 자리를 `[숫자 빠짐]`으로 바꾸고 `checks.missing_nums[]`에 토큰을 적는다. 공개 판에 `⟦`가 남으면 release가 멈춘다.
- 화면: 글 속 `{{nK}}`를 `nums.nK`로 그린다(부호 색·마우스 올리면 기준일·출처). `nums`에 없는 키는 그리지 않는다.

## 3. 공개 판 `core/brief/editions/<판>.json` (= 잠근 판 모양)
```json
{"v":1,"edition":"2026-12-08","no":1,"asof":"2026-12-07","state":"published",
 "published_at":"2026-12-08T08:30:00+09:00","revisions":[{"at":"2026-12-08T09:12:00+09:00","what":"핫이슈 3 숫자 고침"}],
 "summary":"한 문장(가판대 카드·지난 호 목록)",
 "nums":{"n1":{"v":-4.47,"unit":"%","asof":"2026-12-04","src":"시세 풀","tok":"px:MU|d1|pct2"}},
 "checks":{"nums":"ok","missing_nums":[],"bare_nums":[],"off_axis":3,"street_diff":1,"preds":"ok","banned":0,"by":"lock.py"},
 "front":{…4절…},"brief":{…5절…}}
```
- `no` 판 번호(1부터), `state` `draft|hold|locked|published|revised`. `revisions[]`는 수정판 때만(첫 판은 `[]`).
- `published_at`은 실제 공개 시각(창간호는 08:30보다 늦을 수 있음 — 판 머리에 그대로 보임).
- 지난 호 `editions/index.json` = `{"v":1,"latest":"2026-12-08","issues":[{"edition","no","asof","summary","published_at","revised":false}]}`(최신이 앞).
- 가판대 `hub.json` = 지금 `core/bridge/hub.json`과 같은 칸: `{"key":"<판>","date":"<판>","label":"제N호","title":"<front.meaning.line>","summary":"<summary>","link":"/brief/","publishedAt":"<UTC ISO>"}`. 선택 칸 `cover`(표지 경로, 기본 `/icons/brief-cover.svg` — release.py가 씀).

## 4. Front 칸 (`front`)
```json
{"tape":["spx","ndx","sox","us10y","vix","usdkrw"],
 "meaning":{"line":"오늘을 규정하는 한 문장","why":"왜 — 한 단락","axes":{"ai":"","semi":"","cyber":""},
            "fork":{"text":"내일 갈림길","pid":"P-brief-2026-12-08-1"},"stance":"bull|bear|neutral"},
 "hot":[{"rank":1,"title":"","axis":["semi"],"off_axis":false,"window":null,"thread":"memory-cycle",
         "fact":["사실 한 줄 {{n3}}","…"],"numrow":[{"label":"MU","tok":"{{n3}}"}],
         "meaning":"이면의 의미(사실보다 길게)","link":"세 축·실 연결 한 줄","would_fail":"틀리려면 보여야 할 것",
         "src":[{"name":"","url":"","grade":"A"}],"cards":["event_id"],"conf":85,"by":"축 기자 semi","research":0}],
 "street":[{"broker":"","title":"","url":"","grade":"A","thesis":"논지 한 줄","view":"up|keep|down|new|none",
            "tp_chg_pct":null,"same_as_us":true,"card":"event_id"}],
 "contra":{"text":"반대로 보면 — 한 단락","target":"무엇에 대한 반대인지","would_show":"맞으려면 보여야 할 것"},
 "calendar":[{"date":"","time":"","what":""}],
 "preds":[…7절…]}
```
- `tape` 선택: `series_map.json` 짧은 이름. 화면이 띠로 그림(잠금 때 numfill이 `nums`에 `tape.<이름>.last`·`tape.<이름>.d1` 키로 함께 채움).
- `hot` 8개(창간호 축소 시험은 4). `axis`는 `ai·semi·cyber`만, 축 밖이면 `[]`이고 `off_axis:true` — **축 밖 ≥3**(`select.py check`, `balance.min_off`). `window`는 창문 실 id(`win-macro` 등) 또는 null. `fact` 3~4줄, 숫자는 토큰만. `meaning`이 `fact` 합보다 길어야 한다(lock 경고).
- `street` 3편, `same_as_us:false` 1편↑(후보 0이면 `street_diff:0`과 `checks.street_note:"반대 시각 없음(후보 0)"`). 목표가 숫자는 공개하지 않는다 — `view`와 변화율 `tp_chg_pct`만(판정 9).
- `contra.would_show` 필수. `calendar` 선택. 비중·매수·매도 문장은 Front에 쓰지 않는다(금지어 검사).
- Front에서 AI가 못 쓴 칸은 빈 문자열/빈 배열로 두고 `checks.gaps[]`에 칸 이름 — 화면은 숨김(판정 2절 '빠짐' — 문장은 코드가 쓰지 않음).

## 5. Brief 칸 (`brief`)
```json
{"regime":{"name":"","pctile":62,"why":""},
 "exposure":{"Keel":{"rule":60,"sib":[50,60,70],"brief":55,"dev_pp":-5,"why":"","pid":"P-brief-2026-12-08-2"},
             "Alpha":{…},"Spinnaker":{…}},
 "todo":[],"yesterday":{"text":"","hit":0,"n":0},"seats":{"A":"","B":"","C":""},
 "by":"의장|편집장 대체|규칙값","fallback":false,"judgment_missing":false,"lock":false,"preds":[…7절…]}
```
- 노출은 모델 셋 각각(판정 6). `rule`·`sib`는 코드(`core/model/target/today.json`), `brief`는 판단, `dev_pp = brief − rule`, |dev_pp| ≤ 10(넘으면 lock이 10으로 자르고 `checks.dev_clipped[]`). `sib`는 12/9부터(없으면 `[]`). `pid`는 이탈 반증 예측 id(이탈 0이면 null).
- 대체 순서(15절): 의장 → 08:10 편집장 대체(`by:"편집장 대체"`, `fallback:true`) → 그래도 없으면 lock이 `rule`만 넣고 `brief`=`rule`, `by:"규칙값"`, `judgment_missing:true`, 문장 칸은 빈 채(코드는 문장을 쓰지 않음).
- `lock:true`면 화면이 `vault/<판>.json` 잠금 칸을 그림(열쇠 받기 전엔 false, 칸 숨김).
- `seats`·`yesterday`·`todo` 선택.

## 6. 카드 (소화물 공통 — `core/data/digest.py`)
S2 1-1 공통 칸 + `report{}`(S3 칸, 판정 8):
```json
{"event_id":"news:…|cl:2026-12-08:nvda-hearing|gist:2026-12-08|report:<rid>","type":"event|report|blog|fringe|gist","cls":"매크로",
 "claim":"완결된 한 줄","nums":[{"v":"23.5","u":"%","what":"HBM 가격","date":"2026-12-07","src":0,"page":null}],
 "syms":[],"inds":[],"axis":["semi"],"thr":["memory-cycle"],"window":null,"conf":85,"score":72,"stance":"bull|bear|neutral",
 "src":[{"name":"","url":"","grade":"A","src_key":"report:갑증권"}],"members":[],"valid_until":"2026-12-15","by":"judge",
 "report":{"rid":"","broker":"","title":"","date":"","analyst":"","grade":"A","pages":0,"thesis":"",
           "evidence":[],"view":{"rating":"up|keep|down|new|none","target":"…","estimate":"…"},"target_chg_pct":null,
           "vs_consensus":"같음|다른 점","risks":[],"drive":"리포트함 파일 이름","read":"full|abstract"}}
```
- 필수: `event_id·cls·claim`. 기본값: `type`(kind=report→report, 아니면 event)·`conf` 50(0~100 자름)·`score` 0·`axis` `[]`(ai·semi·cyber 밖은 버림)·`thr` `[]`(threads.json id 또는 `new:…`, 하루 새 실 2개)·`stance` neutral.
- 하루 상한(type별): event 60·report A5·B15(`report.grade`)·blog 20·fringe 5.
- 원문 문장 통째·목표가 숫자 공개 금지(카드는 비공개 저장소에만, 공개 판엔 `view`·`tp_chg_pct`만).

## 7. 예측 줄 (`front.preds[]`·`brief.preds[]` → lock이 `core/fusion/outcomes.jsonl`로)
```json
{"kind":"predict","id":"P-brief-2026-12-08-1","ed":"2026-12-08","area":"brief-front|brief|seokonomy|explore","seat":"의장",
 "claim":"한 문장","axis":"semi","thread":"memory-cycle","horizon":"1d|1w|4w|13w","confidence":0.62,
 "check":{"series":"px:MU","op":">=","value":0,"by":"2026-12-15","measure":"rel","ref":"2026-12-07","vs":"px:SOXX"},
 "base":{"persist":true,"clim":0.53,"clim_n":750}}
```
- 클라우드 예약(풀 없음)에서는 `predict.py check … --fetch`로 검사만 한다(야후 직접 — 숫자 끼우기는 서버 lock.py가 풀로만).
- 필수 `check.series·op·value·by`. `op` `> >= < <=`. `measure` `level|chg|rel`(rel이면 `vs` 필수). `series`가 풀에 없으면 `predict.py check`가 거절. `base`는 predict.py가 넣는다(쓰는 쪽은 비움). 말로만 가릴 예측(check 없음)은 `area:"explore"`로 주 2건까지.

## 8. 석코노미 (S1 3절, 판정 12)
- 대기 `core/seokonomy/hold/<토>/seokonomy.json`, 공개 `core/seokonomy/issues/<토>.json`. 겉봉은 브리프와 같음(`v·issue·date·asof·published_at·revisions[]·summary·nums{}·checks{}`), 본문:
```json
{"story":{"one":"","threads":[{"title":"","path":[],"text":"","react":["{{n1}}"]}],"eye":{"right":[],"wrong":[],"why":""},"window":[]},
 "depth":{"axes_table":[],"industry":{},"report":{},"street_map":[{"sector":"","up":0,"hold":0,"down":0}],"probe":{},"f13":null,"balance":{"inside":0.6,"outside":0.4}},
 "verdict":{"axes":[{"axis":"","move":"strong|same|weak","dist":"","evidence":[]}],"contra":{"text":"","would_show":""}},
 "next":{"sectors":[{"name":"","why":"","frame":"","break":"","leader":""}],"swap":"","watch":[],"preds":[]}}
```
- `index.json` = `{"issues":[{"issue":"제1호","date":"2026-12-12","headline":"","summary":"","reading":"","range":""}]}`(지금 가판대 index 어댑터 칸 그대로). 1호 2026-12-12(토), 제작 08:35 → 잠금 09:50 → 공개 09:57.
- `depth.f13`은 분기 특집 주에만 `{quarter,flows:[{axis,buy,sell}],text}`.

## 9. 코드가 지키는 것
- 판단 문장은 코드가 쓰지 않는다(빈 칸은 숨김). 화면 안내 문구('준비 중' 등)를 파일에 넣지 않는다.
- 공개 판에는 보유·비중·계좌·목표가 숫자·원문 문장이 없다. 보유는 `vault/` 암호문만.
- 시험 모드(`rehearsal/ON`)에서는 `rehearsal/<판>/`에만 쓰고 `editions/`·`hub.json`·`outcomes.jsonl`·`deviation.jsonl`을 건드리지 않는다.
