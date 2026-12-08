# Claude API 공용 통로 + 1차 이관 (B 실행기, 2026-12-08 22시)

## ① 공용 통로 `core/tools/claude_api.py` — 완료
| 요구 | 한 것 |
|---|---|
| 등급만 | `call(meter, label, 'work', …)`처럼 등급 이름을 주면 `core/models/roles.json` 지금 모델(옛 id는 `replaced`) |
| 키 나눔 | 그달 A(`ANTHROPIC_API_KEY`) 180달러 → B(`ANTHROPIC_API_KEY_B`) 180달러 → 둘 다 넘으면 `BudgetStop` + hq 편지 '몫소진'(한 달 한 번). `urgent=True`만 합계 400까지(예비 40). 크레딧·한도 오류(402·400 credit·429 spend)면 그 호출은 다른 키로 |
| 반값·캐싱 | `batch()`(Message Batches, 실패 건은 None → 부른 쪽이 `call()`로), system 끝과 `(글, True)` 블록에 `cache_control` |
| 장부 | 호출마다 `core/ops/ask/ledger/<YYYY-MM>.jsonl` 한 줄 {at, app, job, label, model, key A·B, batch, in, out, cw, cr, usd} — 질문·답 내용 없음, 키 값 없음 |
| 경보 | 하루 15달러·달 350달러 넘으면 `core/signal/hq/inbox/*-API통로-하루경보|달경보.md`(급함 즉시), 같은 경보 하루·한 달 한 번(`$RUNNER_ROOT/state/claude_api_alert.json`) |
| 몫 보기 | `python3 core/tools/claude_api.py status` · 시험 호출 `ping [등급]`(fast, 1센트 안) |
| 키별 합계 | 장부 + Picker runs(다른 앱 코드라 장부를 안 거침 — A 키 먼저 쓰므로 A로) + 장부 생기기 전 레이더 runs(A) |

시험(키 없이 가짜 서버): 첫 호출 A → A 크레딧 오류 때 B로 넘김 → A 180 채우면 B → B 180 채우면 멈춤·편지 → urgent는 통과 → 하루·달 경보 편지 생김. 지금 몫: A $24.15 / B $0 (12월).

## ② 이미 API를 부르던 곳 → 통로 (동작 같게)
| 곳 | 바꾼 것 |
|---|---|
| `core/radar/qa_api.py` | 서버 키 길만 통로(`radar|qa` 장부 줄 — 예전엔 어디에도 안 셈). 보는 사람 자기 키·시험 키 파일 길은 예전 그대로(서버 몫과 무관). 실패는 예전처럼 502 |
| `core/radar/monthly.py` | `ask()`가 통로(`radar|monthly`), `RUNS`·runs 파일 기록은 그대로 |
| `core/radar/api_card.py` | `chart/tools/claude_api.py` 대신 통로(호출 꼴 같음 — call·parse_json·Meter·_keys). 시험 `api_card_test.py` 44/44 통과(장부는 임시 폴더로) |
| `core/tools/ask_usage.py` | 장부 읽기 + README에 '키별' 표. runs 파일로 이미 세는 `radar|api-card`·`radar|monthly`는 앱 표에서 빼 두 번 세지 않음 |
| 안 바꾼 것 | `chart/tools/claude_api.py`(Picker — 다른 앱 지침, 사요 폐지로 거의 안 돎, A 몫으로 셈) · `signal_watch`·`dispatch`(루틴 깨우기 — Messages 아님, 돈 0) · `model_watch`(모델 목록 GET, 돈 0) · 브라우저 앱(wealth·stock ai.js — 보는 사람 키) |

## ③ 1차 이관
| 일 | 상태 | 등급 | 다음 |
|---|---|---|---|
| 어닝콜 카드 1차(숫자·주장 뽑기) | **이미 API**(api_card 추출, 메우기 12/9부터) → 통로로 옮김 | work | 그림자: api_card `--test` 카드(드라이브 06_레이더카드_B/api-test) 대 B 세션 카드 3일 — A 실행기가 빠진 숫자·틀린 사실 건수 비교 |
| 가이던스 방향(up·keep·down) | **이미 API**(api_card `guide.vs_prev` 올림·유지·내림 + 코드 said_vs_done) | work | 2/15 예정분은 이 칸을 읽으면 됨 — 따로 만들 것 없음 |
| 레이더 '이 발표가 남긴 것' 3줄 | **이미 API**(api_card `left` ≤3, judge) | judge | 12/14 화면 연결만 |
| 리포트 카드 1차 | 못 함 | work·Batches | 리포트 원문·카드 코드가 비공개 seoks-ledger에 있어 B가 쓸 수 없음(CHANNEL 4절). 대안: A 실행기가 `claude_api.batch()`로 감싸 한 회차 그림자 |
| 소화 카드 `hits`·무게 | 못 함 | fast·work | `digest.py`(seoks-ledger) 안 `clean_hits`·`card_weight`는 점선면-2로 코드가 됨 — 남은 건 카드 쓰는 세션이 붙이던 hits 후보를 API로: A 실행기가 `digest.py`에 `CA.call(m,'hits','fast',…)` 한 단계(사전 밖 버림은 기존 `clean_hits`) |
| 일요일 결정판 초안 | 못 함 | judge | 결정판 원천이 비공개 쪽 — A 실행기가 `CA.call(…,'judge')`로 `core/WRITING.md`를 system 캐시에 두고 초안만, 최종은 브리핑 예약 |

이관하지 않음(세션 유지): 브리프 1면·판단, 석코노미 인뎁스, 석스님 대화, 협의체 — 손대지 않았음.

## 아낀 것 어림
- 이번 일감은 코드 길만 바꿈(새로 옮긴 세션 일 0) — 세션 시간 절감은 ③을 A가 붙인 뒤 일요일 토큰 보고에서 셈.
- API 시험 비용 $0(가짜 서버로 시험, 실호출은 서버에서 `ping` 한 번 권함 — 1센트 안).

## 덧붙임 — 예산판 읽기 (일감 20261208-2212)
| 할 일 | 한 것 |
|---|---|
| 1 예산판 | `claude_api.budget()`이 호출마다 `core/agents/api_budget.json`을 읽음: 키 순서·상한(`keys[].cap_usd`), `month_usd`, `alarm`. `plan_call()`: 칸(`bucket`) 상한 닿으면 그 칸만 `BudgetStop` + hq 편지 '칸상한-<칸>'(하루 한 장) — `ask`는 멈추지 않고 work로 낮춤 · 그달 사용이 날짜 비례 예산보다 20% 넘게 앞서면 judge→work + '속도경보'(하루 한 장) · `model=None`이면 칸 등급 · top은 judge로(규칙 'top은 API로 안 씀'). 호출은 `call(…, bucket=)` 또는 `Meter(…, bucket=)`, 장부 줄에 `bucket` |
| 2 표 | `ask_usage.py` README에 '키별' 표 아래 '칸별' 표(등급·batch·이번 달·상한·%, 칸 안 붙인 호출은 따로 한 줄) |
| 3 칸 붙이기 | 레이더 qa_api = `ask` · monthly = `earnings` · api_card 추출(인용 다시 포함) = `report_card`, 병목·'남긴 것' 판정 = `earnings` |

시험(가짜 서버): 칸 등급으로 haiku, digest_tag 상한 5달러에서 멈춤, ask 상한 뒤 sonnet으로 낮춤, 칸상한·속도경보 편지 생김. api_card 시험 44/44.
- batch 여부는 칸 설정을 부르는 쪽이 보고 `batch()`를 고름(통로가 강제로 바꾸지 않음 — 실시간 일이 몇 시간 늦어지지 않게).
