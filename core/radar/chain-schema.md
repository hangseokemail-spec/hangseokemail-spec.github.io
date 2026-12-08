# 실·관계도 부품 약속 (radar-chain, 2026-12-08)

부품 `chain.js` 하나, 실 정의 `chains.json` 하나. 순수 JS·SVG, 외부 라이브러리 없음. CSS는 부품이 `<style id="cr-style">`로 스스로 넣고 모든 이름이 `.cr-`로 시작한다. 글꼴은 페이지의 Pretendard를 물려받는다.

## 1. 부르는 법
```js
ChainRadar.use(chains);                                     // chains.json 통째 한 번(이름·home·alias 등록)
ChainRadar.thread(el, chains, radar, {onPick, id, focus});  // 시작 화면 실 전체. → {line, chain}
ChainRadar.mini(el, chains, radar, 'NVDA', {onPick});       // 회사 한 장 실 띠. → {line, place, chain, node, state} (실 밖이면 line=null, el은 비움)
ChainRadar.graph(el, radar.companies.NVDA.links, radar, {center:'NVDA', onPick}); // 관계도. → {line, sub, counts}
ChainRadar.summarize('ai_infra', radar);                    // 그림 없이 제목 문장만. → {line, reach[], bottleneck[], slow[]}
ChainRadar.nodeStateOf('ai_infra/chip', radar);              // {state, word, n, total, short} — 산업 온도 칸 색·말을 실 띠와 같은 규칙으로
ChainRadar.placeOf('NVDA');                                 // 'ai_infra/chip' (실 밖이면 null)
```
- `radar` 자리에는 radar.json 통째 / `radar.companies` / signals.json 통째 / `{티커: signal}` 무엇이든 된다.
- `onPick(ticker)`: 실의 회사 칩, 띠의 마디(그 마디 대표 회사), 관계도의 회사를 한 번 누르면 부름. 관계도 가운데 회사는 누를 수 없음.
- `thread` 옵션: `id`(처음 보일 실, 기본 ai_infra) · `switcher:false`(실 고르는 단추 숨김) · `focus`(강조할 티커) · `mode:'row'|'scroll'|'col'`(억지로 정할 때만) · `onChain(id)`.
- `mini` 옵션: `title:false`(제목 문장을 부품 밖에서 쓸 때) · `window`(이 회사 마디 앞뒤 몇 칸, 기본: 폭 720px 미만이면 2, 넓으면 전부) · `place:'ai_use/apps'`(home 말고 다른 자리로).
- `graph` 옵션: `max`(한쪽에 그릴 회사 수, 기본 8 — 넘치면 '외 N곳', 전부는 '연결 근거 보기'에).
- 크기 바뀜은 thread·graph가 스스로 다시 그림(ResizeObserver). mini는 회사를 바꿀 때 다시 부르면 됨.

## 2. 읽는 칸
| 어디 | 칸 | 쓰는 곳 |
|---|---|---|
| `companies[T].signal` | `state` accel·hold·slow (또는 `signal` up·flat·down), `value`, `num.label`(또는 `label`), `say`, `short_supply`(또는 `tight`) | 마디 색·숫자·한마디·병목, 관계도 선 색 |
| `companies[T].ko` | 이름 | 없으면 chains.json `names` |
| `companies[T].links[]` | `ticker`, `rel` supplier·customer·partner·competitor(가운데 회사 기준: supplier = 가운데에 파는 곳), `conf` confirmed·said·guess, `line`(사람 말 한 줄) | 관계도 |
| `node_temp["실/마디"]` | `phase`(가속·유지·둔화), `line` | 마디에 발표한 회사가 하나도 없을 때만 색으로 씀(있으면 회사 신호가 먼저 — 칩 색과 마디 색이 어긋나지 않게). `line`은 한마디가 없을 때 대신 보여 줌 |

신호 없는 회사(`signal` 없음·null)는 회색 빈 원. 티커는 chains.json `alias`로 바꿔 읽는다(ANTHROPIC→ANT, 000660.KS→SKHY, BRK.B→BRK-A).

## 3. 화면이 말하는 것 (코드 규칙)
**실 제목** = "수요는 {가장 먼 가속 마디}까지 번졌다 — 병목은 {마디} · {마디}는 둔화"
- 마디 색: 그 마디에서 발표한 회사 신호 평균(가속 +1·유지 0·둔화 −1) ≥ 0.3 가속, ≤ −0.3 둔화, 나머지 유지. 발표 0곳 = 빈 원 '아직 발표 전'.
- 번진 끝: 수요 쪽에서 가장 멀리 있는 가속 마디(갈래면 가속인 갈래 이름을 ·로). 첫 마디뿐이면 "{마디}만 가속", 없으면 "가속하는 마디가 없다".
- 병목: 발표한 회사 중 `short_supply`가 있는 마디. 많으면 그런 회사 수 → 공급 쪽 깊은 순으로 2개까지 제목에, 그림엔 전부 '병목' 표.
- 초록 실: 이웃한 두 마디가 모두 가속인 구간 = 수요가 이어져 번진 곳.

**관계도 제목** = "{회사}가 흔들리면 직접 영향받는 회사 N곳"(공급사+고객) / 부제 "공급사 S곳(공시로 확인 k) — 그중 둔화 d곳 / 고객 C곳 — 고객 신호: 가속 a · 유지 b · 둔화 c · 미발표 e / 협력 P곳".
- 그림: 왼쪽 공급사 → 가운데 회사 → 오른쪽 고객, 아래 협력(휴대폰은 위→아래, 협력은 선 없이). 경쟁은 그림 밖 한 줄.
- 선 굵기·모양 = 얼마나 확실한가: 굵은 실선 공시로 확인 / 가는 실선 콜에서 말로만 / 점선 추정. 선 색 = 상대 회사의 이번 분기 신호.
- 신뢰도 점수·R 규칙·협의체 말은 쓰지 않는다. 근거는 '연결 근거 보기'(접힘)에 `line`만.

## 4. 기기
- 실 전체: 넓으면 왼→오 한 줄(마디당 128px 이상), 640px 이상인데 좁으면 가로로 밀기, 640px 미만(휴대폰 세로)은 위→아래.
- 실 띠: 390px에서 가로 넘침 없음(이 회사 마디 ±2칸 + 양끝 '…').
- 관계도: 560px 이상 세 칸, 그 아래는 위→아래.

## 5. chains.json
`chains[]` = `{id, name, question, steps[]}`, `steps[]` = `{nodes[]}`(둘 이상이면 갈래), 노드 = `{id, name, short, role, tickers[], private[], to_chain}`.
`home` = 회사 한 장 기본 자리 `"실/마디"` — **radar.json `companies[T].chain/node`는 이 값을 나눠 쓴다.** `null` = 실 밖(통신·리츠 — 띠를 숨김). `names` = 한국어 이름, `alias` = 다른 이름 티커.
한 회사가 여러 마디 `tickers`에 있으면 home 말고는 **보조 자리**(radar.json `companies[T].also`) — 예 CAT·LIN 집은 실물 경기, 보조는 AI 인프라 전력.
`peers[]` = `{id, name, role, tickers[]}` 실 밖 동종 비교 묶음(통신 TMUS·VZ·T, 리츠 WELL) — 실 띠 대신 같은 업종끼리 숫자 비교.
실 6개: AI 인프라(8칸) · AI 활용(3칸) · 소비·결제(3칸) · 금융(3칸) · 헬스케어(3칸) · 실물 경기(4칸: 기계·항공 → 부품 → 화물 → 소재·에너지, 2026-12-08). 새 실·마디는 이 파일만 고치면 부품이 따라온다.
명부(시총 100위·실 핵심·실 밖)는 `universe.json`(`universe.py` — 매달 첫 미국 거래일, 들어오기 95위 안·나가기 110위 밖 2달), 체인 밖 넣기·빼기 점수는 `candidates.json`(`chain_candidates.py` — 매달 첫 일요일).
