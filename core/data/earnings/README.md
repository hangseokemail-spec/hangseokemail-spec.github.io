# 어닝콜 녹취 모으기 — 규칙 원본 (2026-12-05 석스님 지시)

석스님(12/5 10:26): "gpt, gemini, 클로드 계정 b … 어닝콜 정보를 너가 알아볼 수 있는 특정 장소에 모집하는 일을 해보자. 어떤 루트를 통해서 수집했는지 다 기록하게 하고 자동화 시킬 수 있는지 여부를 파악해서 … 최소 시총 60위 안 기업은 모두 모아보자. 이렇게 해도 안 되면 나한테 말하면 내가 긁어다 줄게."

판단·종합·최종 자동화 결정은 전략실(지휘 본부). GPT·제미나이·클로드 계정 B는 아래 몫만 한다 — **같은 일을 둘이 하지 않는다**(공통 규칙 '조사 중복 금지').

## 1. 대상
- 시총 1~60위: TOP100 앱 `https://seoks.app/top100/data/top100.json`의 `rank` 1~60(외국 ADR 포함). 12/1 스냅숏 기준:
  `AAPL NVDA MSFT GOOGL AMZN TSM SPCX META TSLA AVGO LLY BRK-A ANT WMT SKHY JPM MU V AMD JNJ XOM MA ASML ABBV COST KO CVX PG PLTR CSCO HD ORCL MRK BAC GE INTC UNH PANW PM HSBC NVS AMAT AZN MS TXN SHEL RTX LRCX RY TMO CAT TM AMGN WFC NFLX GS LIN SAP ANET IBM`
- 분기: **최근 1분기를 60곳 모두 먼저**, 그다음 그 앞 3분기(모두 4분기). 어닝콜을 하지 않는 회사(예: BRK-A는 주주총회만)·상장 직후라 콜이 없는 회사는 `none`으로 적고 넘어간다.

## 2. 놓는 곳 (원문은 비공개, 공개 허브에는 목록만)
| 무엇 | 서버(작업 자리) | 드라이브(영구 — 전략실이 읽는 곳) |
|---|---|---|
| 녹취 원문 | `/srv/seoks/data/earnings/<티커>/<티커>_FY<연도>Q<n>_<콜날짜>.md` | `AI/원장 보관/어닝콜/<티커>/…`(같은 이름) |
| 대상·경로 지도(제미나이) | `/srv/seoks/data/earnings/_ops/targets.json` | `AI/원장 보관/어닝콜/_ops/` |
| 수집 목록(GPT) | `/srv/seoks/data/earnings/_ops/index.json` | 〃 |
| 검수 기록(제미나이) | `/srv/seoks/data/earnings/_ops/checks.jsonl`(더하기만 — GPT 수집기가 돌 때 index.json `check`에 합침) | 〃 |
| 경로 기록(모두) | `/srv/seoks/data/earnings/_ops/routes.jsonl`(한 줄씩 더하기만) | 〃 |
| 자동화 판정(계정 B) | — | `AI/원장 보관/어닝콜/_ops/자동화판정-B.md`(드라이브에 직접) |
- 서버 작업 `earnings-sync`(30분마다, 토큰 0)가 서버 자리 → 드라이브로 복사하고(지우지 않음), `_ops`의 목록 넷은 **원문 없이** 허브 `core/data/earnings/`에도 올린다.
- **녹취 원문은 공개 저장소(허브)에 절대 올리지 않는다** — 남의 저작물이다. 개인 연구용으로 비공개 자리에만.
- 석스님이 손으로 긁어 준 것은 드라이브 `AI/원장 보관/어닝콜/<티커>/`에 같은 이름 규칙으로(경로 `M-manual`).

### 원문 파일 머리
```
---
ticker: AAPL
fiscal: FY2026 Q4
call_date: 2026-10-30
route: R1-alphavantage
source_url: <받은 주소 — 키·토큰이 든 주소는 키를 지우고>
fetched_at: 2026-12-05T11:20+09:00
fetched_by: gpt
words: 9800
has_qa: true
---
**이름 (직함)**: 발언
```

### 목록 틀
- `index.json`: `{"updated": "...", "items": [{"t","fy","fq","call_date","route","file","words","has_qa","speakers","check":"ok|partial|bad|unchecked","checked_by","note"}]}` — **원문 문장을 넣지 않는다**(note는 100자 안).
- `routes.jsonl` 한 줄: `{"at","by":"gpt|gemini|claude-b","t","fq","route","url","result":"ok|empty|blocked|paywall|limit|error|none","ms","note","auto":"yes|maybe|no"}` — 실패도 반드시 적는다(자동화 판정의 재료).
- `checks.jsonl` 한 줄: `{"at","t","fy","fq","check":"ok|partial|bad","why"}` — why 100자 안, 원문 문장 금지.
- `targets.json`: `[{"t","rank","name","ir_url","official_transcript":"html|pdf|prepared_remarks|none","sec_exhibit":true|false,"webcast_url","last_call":{"date","fq"},"next_call","public_sites":[{"site","url","robots":"allow|disallow|unknown","tos_note"}],"note"}]`

## 3. 경로(루트) 이름 — 기록할 때 이 이름만
| 이름 | 길 | 조건 |
|---|---|---|
| R1-alphavantage | Alpha Vantage `EARNINGS_CALL_TRANSCRIPT`(서버 비밀값 `ALPHAVANTAGE_KEY`) | 무료 하루 25회(keyhealth 기록) — 하루 23회까지만 쓰고 2회는 남긴다 |
| R2-sec | SEC EDGAR 8-K·6-K 첨부(EX-99 준비 발언·녹취) | `SEC_UA` 접속 이름, 초당 10회 아래 |
| R3-ir | 회사 IR 공식 녹취·준비 발언(HTML·PDF) | 제미나이 `targets.json`의 주소 |
| R4-public | 로그인 없이 열리는 공개 녹취 페이지 | robots.txt 허용 + 약관이 막지 않을 때만, 한 사이트 하루 30쪽 아래, 막히면 그날 중단 |
| R5-audio | 웹캐스트 다시듣기 → 받아쓰기 | **판정만**(계정 B). 실제 받아쓰기는 전략실 결정 뒤 |
| R6-mail | 시킹알파 실적 콜 메일 알림(지메일) | 전략실 몫(지메일은 본부가 관리) |
| M-manual | 석스님이 손으로 | 다 안 될 때만 — 계정 B가 목록을 만든다 |

**금지**: 로그인이 필요한 유료 사이트 자동 긁기(시킹알파 포함), 캡차·봇 차단 우회, 약관이 금지한 사이트, 키 값을 파일·편지·로그에 쓰기.

## 4. 몫
- **제미나이 — 정찰·검수**: ① 60곳 `targets.json`(IR 녹취 유무·SEC 첨부 여부·지난 콜·다음 콜·공개 사이트와 robots) ② GPT가 받은 원문 검수(분기 맞음·Q&A 있음·잘림 없음 → `checks.jsonl`, index.json은 GPT만 쓴다).
- **GPT — 수집 엔지니어**: 수집기 하나(`/srv/seoks/work/earnings/collect.py`)를 짜서 R1 → R2 → R3 → R4 순으로 받고 `index.json`·`routes.jsonl`을 쓴다. 허브 코드는 고치지 않는다(전략실이 옮겨 붙임).
- **클로드 계정 B — 자동화 판정관**: 기록을 읽고 경로마다 자동화 가능(합법·안정·한도·지연·비용) 판정, 앞으로 돌릴 방식(실적 달력 `core/data/earnings_cal.json` → 콜 다음 날 받기) 설계, 끝내 빈 칸은 석스님께 드릴 목록.
- 끝나면 각자 전략실에 결과 편지(`core/agents/AGENTS.md` 4절 틀, `급함: 다음 정기`).

## 5. 전략실이 이어서 할 것
- 판정서를 받으면 자동화 경로를 서버 작업(`core/runner/jobs.json`)으로 굳히고 `core/data/README.md` ①~⑦로 자료 지도에 올린다. 쓰는 곳: 석코노미(깊이)·석스 브리프(실적 사건)·논리 카드(`core/thesis/cards.py`의 실적 직후 한 줄)·TOP100.
