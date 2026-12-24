# 석코노미 막대 표지, 금융 프로젝트에 넘길 자료
상태: 석스님 승인(12/24 22:53, 「이 표지로 열기」). 26일 호부터 맨 앞 탭

- 허브 `seokonomy/new/`의 app.js와 app.css는 고치지 않았습니다. 더할 것과 고칠 자리만 여기에 따로 둡니다.
- cover.js: 더할 함수 하나. cover.css: app.css 맨 끝에 더할 것.
- attach.py: `python3 attach.py <app.js와 app.css가 있는 폴더>`로 붙임. `--check`를 붙이면 자리만 확인. 자리가 하나라도 안 맞으면 아무것도 바꾸지 않음. 폴더를 다시 만든 뒤에도 다시 돌리면 됨.
- cover.json: 제3호 시안 자료로 채운 본보기. 새 글 파일의 n3.cover에 넣음. 이 칸이 없으면 표지 탭 없이 지금처럼 「이번 주 핵심」부터 나옴(확인함).
- 26일 호는 그날 확정 원고의 숫자로 다시 채울 것. 본보기 숫자를 그대로 쓰지 말 것.

## 손으로 붙일 때 찾을 자리
모두 app.js이고, 찾을 글은 지금 한 번씩만 나옵니다.

| 자리 | 찾을 글 | 할 일 |
|---|---|---|
| essay() 앞의 estep | `const estep = e =>` | 바로 앞에 cover.js를 통째로 넣음 |
| PG(탭마다 그리는 함수 목록) | `const PG = { must,` | `const PG = { cover, must,` |
| 같은 줄의 T3(탭 이름) 앞 | `T3 = () => ['must',` | `T3 = () => (N3().cover ? [['cover', '표지']] : []).concat(['must',` |
| 같은 줄의 T3 뒤 | `.map(k => [k, N3()[k].tab]).concat(` | `.map(k => [k, N3()[k].tab])).concat(` (괄호 하나 더) |
| route() 주소 | `R.t = a === 'fore' \|\| PG[a] \|\|` | `PG[a]`를 `(PG[a] && (a !== 'cover' \|\| N3().cover))`로 |
| route() 첫 화면 | `? a : 'must'; R.s` | `? a : N3().cover ? 'cover' : 'must'; R.s` |
| #iss의 onchange | `v === now.date ? go('must')` | `v === now.date ? go(N3().cover ? 'cover' : 'must')` |

cover.js가 쓰는 화면 쪽 도구: N3, day3, esc, NW, 그리고 누르면 글을 여는 data-mu(자세히 보기와 같은 것). cover.css가 쓰는 변수: --k(글자 배율), --g, --card, --ink, --ink2, --line, --serif(.ser).

## 숫자 고르기
- 큰 막대: 이번 호 제목을 가장 잘 보여 주는 두 값. 단위가 같고 0부터 그려 비율이 그대로일 것. 앞 값이 뒤 값의 0.3~0.55배이면 제목 자리가 남음. 뒤 값이 더 커야 함.
- 맞는 숫자가 없으면 억지로 만들지 말고 cover 칸을 뺌.
- 제목은 석 줄, 줄마다 네 글자 안팎. 막대 제목 두 줄, 줄마다 열 글자 안팎. 설명은 무슨 숫자/무슨 뜻/조심할 것 세 줄, 저마다 서른 자 안. 조심할 것에는 반대되는 사실을 씀.
- 오른쪽 세 줄: must.cards의 나머지 셋(mu가 그 순번, 누르면 자세한 글). 막대 이름은 다섯 글자 안.
- 색은 화면의 자주색 하나와 그 옅은 색. 파는 쪽과 사는 쪽처럼 편이 갈리는 호에만 초록(#0E6B4A, #A9CDB9)을 더함.

## 본 크기
허브 core/ui/gate/sizes.json의 열일곱 크기 모두(글자 1.12배 포함)에서 겹침·잘림·가로 넘침 0. 공용 화면 문(gate.js)은 돌리지 않았으니 올리기 전에 돌릴 것. 실제 아이패드 미확인.

## 본문 높이
아이패드 가로에서 화면 아래 20px 위까지 찬다. 위는 날짜 줄 다음 자리(127px)로 다른 다섯 탭과 같다. 1376×948, 1376×880(글자 1.12배), 1366×905, 1366×1000에서 여섯 탭을 견주어 쟀고, 아래 끝은 표지 20px, 다른 탭 19px, 스크롤은 없다.

## cover 칸마다 가져올 자리
아래 자리는 모두 새 글 파일(core/seokonomy/issues/n3/<토>.json)의 n3.must 안이다. cards 번호는 0부터 센다. 괄호 안은 제3호 시안의 값.

| cover 칸 | 가져올 자리 |
|---|---|
| kick + title | must.title을 쉼표에서 나눔. 앞은 kick(이번 주 악재 네 가지), 뒤는 title 세 줄(추격 / 매수는 / 이르다) |
| big.mu | 큰 막대로 뽑은 카드의 번호(2, 오라클 가산금리) |
| big.a | cards[mu].fig.items에서 견줄 앞 시점의 name과 v(6월, 1.6) |
| big.b | cards[mu].fig.items에서 hot이 true인 줄의 name과 v(12월 셋째 주, 3.56). cards[mu].v와 같아야 함 |
| big.unit | cards[mu].fig.sub의 단위(%포인트) |
| big.h, facts 1 | cards[mu].vs와 fig.title을 쉬운 말로 풀어 씀. 만기 10년도 vs에 있음 |
| big.gap | 계산값: big.b − big.a(3.56 − 1.6 = 1.96). 원고에 없는 숫자이니 꼭 다시 계산. '반년'은 두 시점의 간격 |
| facts 2 | cards[mu].h(나흘 연속 상승, 회사채 불안) |
| facts 3 | cards[mu].body의 '반대 근거' 문단(한 주 전 3.89). fig.items의 12월 둘째 주와 같은 값 |
| rows[].mu | 큰 막대로 쓰지 않은 카드 번호. 순서는 원고대로(0, 1, 3) |
| rows[].h, p, so | cards[mu].h, p, act를 줄여 씀 |
| rows[0].bars | 331은 cards[0].v, 290은 cards[0].table.rows '거부' 줄의 재의결 기준 |
| rows[1].bars | cards[1].fig.items의 11월과 12월 발표치(102.4, 92.2). p의 85%는 cards[1].v |
| rows[2].bars | cards[3].fig.items의 '변동성 확대 기준'과 '22일 종가'(7275, 7318). 앞 값은 cards[3].v와 같음 |
| rows[2].h의 0.6% | 계산값: (7318 − 7275) ÷ 7318. 이 기준선은 원고에 '1차 자료로 확인하지 못한 추정치'라고 적혀 있어 '커질 수 있다'로 씀 |

토요일 원고에서 소식이 바뀌면 위 규칙으로 카드부터 다시 고른다. 견줄 두 값이 없는 소식은 rows에 넣지 말고, 셋이 채워지지 않으면 cover 칸을 뺀다.
