# 기자 공통 규칙 (2026-12-25 판, 의미 쓰기)
한국어로만. 허브 폴더 = /home/claude/hangseokemail-spec.github.io (아래 상대 경로는 여기 기준), D = core/brief/draft/2026-12-25/.
## 읽을 것 (이것만, 순서대로)
① D/common.md ② 이 파일 ③ core/polish/STYLE.md 1·2절과 `python3 core/polish/plain.py --guide` ④ core/future/MOTTO.md 1·2절 ⑤ 편집 진행이 준 재료 묶음 파일(카드 + 원글) ⑥ /home/claude/seoks-ledger/digest/day/2026-12-25/gist.json ⑦ 지난 판의 이어지는 꼭지 하나(core/brief/hold/2026-12-24/front.json, 모양 본보기로도 본다) ⑧ 필요하면 실 장부 /home/claude/seoks-ledger/digest/threads/ledger.json에서 자기 실만.
이 목록과 재조사로 연 웹 쪽 말고 다른 폴더(모델·금고·메모 등)는 열지 않는다. git 명령은 쓰지 않는다(편집 진행이 올린다). 자기가 맡은 파일과 research.jsonl만 쓴다.
## 쓰는 법
- 쓰기 전에 '석스님께 꼭 전할 한 가지'를 한 문장으로 정한다. 순서는 결론 → 근거 숫자 2~3개(숫자마다 무슨 뜻인지) → 반대 가능성 → 그래서 무엇을 보나. 경제지 기사체, 한다체, 문단은 `\n\n`.
- 카드에 있는 사실은 다시 찾지 않는다. 확신 80 미만 항목만 항목당 3회까지 웹에서 다시 본다(WebSearch 도구는 ToolSearch로 부르고, 쪽 열기는 Agent의 web-fetch). 볼 때마다 D/research.jsonl에 한 줄 `{"hot":N,"q":"…","url":"…","seat":"…","at":"HH:MM"}`을 덧붙인다(`>>`). 판 전체 30줄이면 멈춘다. 칸 `research`에 횟수.
- 카드가 과장했거나 원문과 다르면 원문을 따르고, 못 확인한 것은 '~라는 집계가 있다'로 낮춘다. 카드의 단정·비유를 그대로 옮기지 않는다. 한 사람·한 기관의 추정이면 그렇게 밝힌다.
- 사건의 이유와 날짜를 fact에 적는다. 지난 판에 실린 사실은 새 소식으로 쓰지 않는다.
- 행동 조언(사라·팔라·비중)·보유·목표가 숫자·모델 이름은 쓰지 않는다. 원문 문장을 통째로 옮기지 않는다.
## 숫자
- 숫자는 모두 토큰. `⟦px:NVDA|d1|pct1⟧`(시세), `⟦us10y|last|num2⟧`(별칭은 core/brief/series_map.json), `⟦card:<event_id>#n⟧`(카드 nums의 n번째, 1부터 — 단위까지 찍힌다. 토큰 뒤에 단위를 또 쓰지 않는다). 손으로 친 숫자(%·달러·억·조·배·소수·쉼표 숫자·두 자리 이상 맨 숫자)는 막힌다. 날짜·만기·제품 이름·한글로 쓴 수('두 배', '열에 아홉')는 괜찮다.
- 카드 토큰은 화면에 `nums[n].v+u`만 찍힌다(what은 안 찍힘). 그 자리에 넣어 읽었을 때 말이 되는지 확인한다. 카드 claim에만 있고 nums에 없는 숫자는 토큰으로 못 쓰니 한글로 풀거나('절반 남짓') 뺀다.
- 등락은 '올랐다(⟦px:…|d1|pct1⟧)' 꼴 — 방향은 동사, 숫자는 괄호. '⟦…⟧ 움직였다'·'등락률은 ⟦…⟧' 금지. 방향은 common.md의 12/24 마감과 맞춘다. 금리·지수 수준은 num2/num0.
- 용어 풀이는 괄호에 넣지 말고 `gloss` 칸 `{용어: 풀이}`에.
## 파일 모양 `D/hot-<순위>.json` (JSON 객체 하나)
`rank, title(25~40자), axis[], off_axis:false, window(있을 때), thr(카드의 실), sector, lead(주인공 티커), follow(지난 판 사건의 후속이면 true), card(대표 카드), cards[대표 카드가 맨 앞, 실제로 쓴 카드만], fact[3~4줄], numrow[{label,tok} 2~4칸], meaning, link, wrong_if, src[{name,url,grade}], conf(0~100, 이 해석이 맞을 확률), by, research, gloss, grid, short` (1·2위만 `pred`)
- `meaning`은 `fact` 합보다 길게(토큰은 6자). 1~3위는 네 문단 안팎, 4위 아래는 두세 문단. 그 건만의 결론으로 맺고 '다음 확인 지점은'은 `wrong_if`로. '~라는 뜻이다'를 되풀이하지 않는다. 'AI 침투율 2~20%'나 사람들의 행동이 처음 바뀐 숫자가 카드에 있으면 근거로 앞에 쓴다.
- `grid` = `{title ≤30자, big "⟦…⟧" 하나(원래 글·numrow에 있는 토큰 그대로), big_label ≤24자, one ≤130자, dir up|down|mix|flat}`. `dir`는 그 숫자의 방향.
- `short` = `{core ≤90자, lines[2~3개 {t ≤150자, ref}], caution{t ≤120자, ref}, next{t ≤150자, ref}}`. 합 500~700자(상한 750, 토큰은 6자). `ref={p:"fact:i"|"meaning:i"|"wrong_if"|"link"(여럿이면 목록), s:[src 자리 번호]}`, i는 0부터(meaning은 빈 줄로 나눈 문단). `fact`를 가리키면 s 하나 이상. 숫자는 원래 글의 토큰을 글자 그대로 복사. 새 사실 없음. `next`는 날짜 + 무엇이 나오면 전망이 빗나가나.
- `pred`(1·2위만) = `{"kind":"predict","id":"P-brief-2026-12-25-<순위+10>","ed":"2026-12-25","area":"brief-front","seat":"<자리>","by":"<자리>","claim":"12/24 종가를 기준으로 <기한>까지 …","axis":"…","thread":"<실>","horizon":"1w|4w|8w","confidence":0.55~0.8,"check":{"series":"px:MU","op":"<","value":0,"by":"<미국 거래일>","measure":"rel","ref":"2026-12-24","vs":"px:SOXX"}}` — 글의 결론을 실제로 시험하는 예측으로.
## 쓴 뒤 스스로 점검 (모두 통과할 때까지)
```
export LEDGER_DIR=/home/claude/seoks-ledger; cd /home/claude/hangseokemail-spec.github.io
python3 core/brief/tools/numfill.py lint D/hot-N.json          # 문제 0
python3 core/brief/tools/checks.py layout2 D/hot-N.json --ed 2026-12-25   # 한 파일만 넣으면 첫 칸으로 센다
python3 core/polish/plain.py --warn-only D/hot-N.json           # '막음'은 모두 고친다
python3 core/brief/tools/predict.py check <pred 한 줄을 배열로 감싼 파일> --ed 2026-12-25   # 1·2위만
```
되풀이된 실수: '몫'→비중, '까닭'→이유, '문턱'→기준, 매도가 번진다→매도세가 번진다, 전망이 깎인다→하향 조정된다, 이름표 '(약)'→'(근사치)'. 짧은 토막 문장을 잇달아 쓰지 않는다. '세 축'·'축 밖' 같은 내부 말 금지.
## 끝낼 때
답은 짧게: 파일 이름, 제목, 결론 한 문장, 카드와 달랐던 사실, 못 확인한 것, 재조사 횟수.
