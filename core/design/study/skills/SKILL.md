---
name: seoks-design-pick
description: 석스님의 앱 화면·발표 자료·게임·잡지 지면을 새로 만들거나 크게 고치기 전에 사용. 상황과 내용의 꼴을 먼저 정하고, 연구 창고에서 맞는 요소만 pick.py로 꺼내 그 치수대로 만든다.
---

# 석스 디자인 고르기 (초안 2026-12-23, 중간본)

판정은 석스님의 눈이다. `picks.jsonl`은 아직 0줄이라 아래 순서는 팀의 눈으로 정한 것이다. 근거는 `REPORT.md`. seoks-design의 협의체와 검수는 그대로 쓰고, 이 스킬은 그 앞에 온다. **부딪치면 석스님이 정한 원칙이 이긴다**(맨 아래 표).

## 1. 만들기 전에 세 가지를 적는다
1. **상황 하나**: glance 매일 몇 초 / decide 몇 분 보고 정함 / explore 눌러 가며 파고듦 / read 혼자 읽음 / report 아는 사람에게 바뀐 것 / teach 처음 듣는 사람 / persuade 다음 행동을 얻음 / stage 멀리서 한 번 / play 놀며 만짐.
2. **내용의 꼴 하나**: one 숫자 하나, compare, trend, rank, part, process, relation, place, range, list, text, image.
3. **제목 문장**: 숫자가 든 판정으로 쓴다('구루들의 움직임' ✗, '반등 중, 아직 판단 보류' ○). 못 쓰면 아직 그릴 때가 아니다. 찾아 쓰는 목록 화면만 예외. 자동 제목은 그날 숫자와 맞는지 검사한다.

## 2. pick.py (창고를 통째로 읽지 않는다)
```
python3 core/design/study/pick.py glance trend --field app   # 요소 여섯, 볼 곳, 재료. 4천 자 안
python3 core/design/study/pick.py --get a1-now-on-curve a3-period-strip   # 카드 전체와 파일 자리
```
- `--field`는 app, ppt, game, mag. 첫 줄 '쓰지 말 것'부터 읽는다. `※내용만 맞음`, `※상황만 맞음`이 붙은 줄은 그대로 쓰지 않는다. '다른 갈래에서 짜임만 빌릴 것'은 비율과 위계만 옮긴다.
- 쓸 요소는 둘이나 셋. `--get`으로 `values`를 읽고 `demo.html`이나 `make.py`를 연다. 낯선 요소는 한 화면에 하나.
- 석스님이 고르시면 `picks.jsonl`에 `{"els":["요소 id"]}`를 넣는다(다음부터 가점).

## 3. 갈래마다 먼저 정할 것과 하지 말 것
**앱 (1366×1024, 스크롤 없이)**
- 물음이 하나면 답을 본문의 2배 넘게(잰 곳 36~92px), 여럿을 견주면 가장 큰 숫자를 본문의 1.3배 안에 두고 같은 자와 세로줄로 가른다.
- 읽을 글은 17~18px, 13px 아래는 쓰지 않는다. 본문 한 줄 30~45자, 10자 칸에는 낱말과 숫자만.
- 같은 크기 상자를 넷 넘게 늘어놓지 않는다. 1px 선과 함께 쓰는 자로 묶는다. 범례 상자 대신 선 끝과 막대 옆에 이름과 값.
- 색 글자는 전체 글자의 5% 아래, 색 하나에 뜻 하나, 뜻이 6개를 넘으면 자리나 글로.
- 움직임: 훑는 화면과 보고 화면은 0~1가지. 자주 누르는 것 100ms 안팎, 화면 절반을 덮는 창 200ms 안팎, 끄는 동안 지연 0. 값이 옮겨 간 길에만 쓴다.

**발표**
- 옆에서 말해 주는 사람이 있는지부터. 한 장의 낱말은 무대 30 아래, 말하며 넘기는 보고 40~70, 혼자 읽는 자료 80~150. 34~69 사이에 본문 14~20pt는 지침 없는 AI가 서는 자리다.
- 제목, 큰 숫자, 상자 글 가운데 한 곳에 결론. 가장 큰 글자는 제목의 2배 넘게. 무대 제목은 쪽 높이의 5~9%.
- 서너 장에서 아홉 장을 한 묶음으로, 묶음 안에서 틀을 1pt도 옮기지 않고 한 장에 하나만 새로 생긴다. 문장 하나만 둔 장을 넣되 연달아 두 장은 안 된다.
- 글은 글상자, 차트는 차트 개체. 한글 폭은 글꼴 따라 12%까지 다르니 글상자에 그만큼 남긴다.

**게임**
- 첫 놀이까지 누르기 2번 이하, 글자 치기 0, 설명 창 0. 로그인과 이름은 첫 판 뒤. 첫 화면에 놀이 도구가 있고 되도록 그것이 첫 판이다.
- 주인공과 바로 뒤의 명도 차 30 이상(CIELAB L). 61px로 줄여 먼저 고른다.
- 손맛: 맞는 순간 멈춤 50~100ms, 찌그러짐 가로 1.4 세로 0.6에서 125~250ms에 복귀, 늦은 누름 100ms 받아 주기. 흔들림 끄기 단추.
- 쓰지 않는다: 연속 출석, 사라지는 보상, 뽑기, 빨간 숫자 배지, 자물쇠로 덮인 지도.

**잡지와 신문**
- 표지의 주인은 하나. 그림이 주인이면 75% 이상에 제목 글자 높이 4~9%, 글자가 주인이면 제목 덩이 55% 이상. 그림 40~60%에 제목 덩이 셋 이상은 안 된다. 제호 자리는 호마다 같게.
- 본문 단은 270px 이상에 한 줄 20자 이상, 네 단까지. 줄 높이 1.6~1.7. 한글 제목 줄 높이는 고딕 1.1, 명조 1.2부터이고 0.85는 받침이 겹친다.
- 그림은 단 폭의 배수. 재주는 한 지면에 하나. Nova는 펼침면 오른쪽 18~22%에 해 보기 띠, 정답은 다른 쪽에.

## 4. AI 티로 짚인 것과 고치는 법
F팀 블라인드 1회차에서 AI 심판이 짚은 단서다. 심판은 만든 이와 같은 모델이고, 영어 짝뿐이고, 사람 원본 9장 중 8장은 알아본 것이었다.

| 표지(짚인 횟수) | 고치는 법 |
|---|---|
| 짙은 초록·청록 한 색 (27) | 색은 그 내용에서 가져온다. 갈래의 서명 색일 때만 쓴다 |
| 화면이 스스로를 풀이하는 글 (19) | "세로 눈금이 다르다" 같은 만드는 쪽 말은 지운다. 읽는 법은 눌러서 연다 |
| 같은 틀, 같은 말의 되풀이 (18) | 같은 숫자를 표, 차트, 큰 숫자로 세 번 쓰지 않는다 |
| 한 글꼴에 자간만 좁힌 큰 제목 (14) | 체언 굵게 조사 가늘게, 또는 칸을 늘린다(`d3-quote-fill`) |
| 마지막 막대만 진하게 (13) | 강조는 제목이 가리키는 곳에. 그 곳이 마지막일 때만 |
| 기본 도형 아이콘 (10) | 빼거나, 한 벌로 그린 그 화면만의 그림으로 |
| 크림 바탕 (13), 세리프 큰 제목 (5) | 신문 갈래에만. 다른 갈래는 `--get`한 요소의 바탕과 글꼴을 따른다 |
| 양쪽 맞춤으로 벌어진 낱말 (4) | 양쪽 정렬은 지킨다. `textfit.js`로 글자 사이에 나누고, 낱말 틈이 보이는 줄은 문구 길이, 칸 너비 순으로 고친다 |
| 영어 자료의 한국식 등락색 (12) | 석스님이 보시는 화면은 빨강 상승, 파랑 하락 그대로. `▲ +` `▼ −`를 함께 적는다. 바깥 독자용 영어 자료는 디자인팀이 따로 정한다 |

## 5. 상황별 색인 (칸의 첫째 요소. 나머지는 pick.py)
| 상황 | 내용: 요소 id |
|---|---|
| glance | one a1-answer-row, trend a1-now-on-curve, list a1-date-ledger, part a2-share-band, compare a3-twelve-grid, rank a2-axis-ledger |
| decide | one a2-verdict-title, compare a2-axis-ledger, trend a3-period-strip, range a3-side-bell, list a5-drag-tray, place b4-reach-map |
| explore | trend a3-bar-rows, range a5-ghost-paths, part a3-heat-map, relation a5-moon-words, image a4-wide-break |
| read | text a4-hairline-front(잡지는 d3-half-half), trend a2-direct-label, list b3-title-beside-ledger, rank b3-banded-rank |
| report | one a2-verdict-title, compare a3-twelve-grid, trend b3-bars-on-table, process a3-profit-bridge, list b3-title-beside-ledger |
| teach | process a5-moon-words, compare b5-same-ruler, part b5-zoom-wedge, text b5-sentence-anatomy, one b5-try-first |
| persuade | one b1-two-numbers, compare a2-one-meaning-color, process a1-twotone-rule, text b4-calm-turn, place b4-reach-map |
| stage | one a4-solid-hangul(발표는 b1-two-numbers), text b2-one-sentence, image d1-pedestal, compare b4-two-voices, process c4-title-is-puzzle |
| play | image c2-shadow-cast, process c4-title-is-puzzle, place c2-depth-ladder, relation c4-gaze-lesson, rank c3-merge-pop, part c4-tile-loader |

## 6. 기존 seoks-design과 부딪치는 곳
| 기존 스킬 | 연구에서 나온 것 | 따를 쪽 |
|---|---|---|
| 같은 줄 카드 크기와 높이 고르게 | 같은 크기 상자의 되풀이가 AI 티 | 석스님 원칙. 카드는 높이를 맞추되, 넷 넘게 늘어놓기 전에 줄과 같은 자로 바꿀 수 있는지 본다 |
| 모든 글 양쪽 정렬 | 벌어진 낱말이 단서, 읽기에 낫다는 근거 없음 | 석스님 원칙. 4절대로 벌어짐만 없앤다 |
| 한국식 색 | 영어 자료에서 단서 | 석스님 원칙 |
| 신문 서명: 따뜻한 종이 바탕, 짙은 초록 3px 선 | 크림과 짙은 초록이 가장 많이 짚임 | 신문 갈래는 서명 그대로. 다른 갈래로 번지지 않게 한다 |
| 여백이 고급스러움을 만든다, 색은 절제 | 치수 없는 말은 실패. 여백은 정보와 자리를 다툼 | 석스님 순서(시각화, 정보 충분, 전하는 바가 먼저) |
| 글자 위계 세 단, 제목은 본문의 1.8배 | 답 하나면 2배 넘게, 견주면 1.3배 안 | 물음이 하나인지 여럿인지로 가른다(디자인팀이 정할 것) |
