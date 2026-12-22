# pick.py 시험 (2026-12-23)

허브 `core/design/study/pick.py`를 `/home/user/study/pick.py`로 복사해 일터의 elements(시험 중 104장에서 113장으로 바뀌었다)와 허브에서 복사한 `grid.json`으로 돌렸다. 나온 요소의 실물 그림 39장을 직접 열어 판정했다. 판정은 내 눈이고 석스님의 눈이 아니다.

## 고치기 전에 어긋난 것
| 명령 | 어긋난 요소 | 실물에서 본 까닭 |
|---|---|---|
| `glance trend --field app` | a1-answer-row | 버스 출발 시각 8:12가 주인인 화면이다. 추세 그림이 없다. 상황만 맞았는데 여섯 안에 들었다 |
| `decide compare --field app` | a1-answer-row | 위와 같다 |
| `stage one --field ppt` | b1-held-frame, b4-growing-axis, b3-bars-on-table | 관계 그림, 추세 묶음, 열일곱 칸짜리 보고용 표다. 한쪽만 맞았다. 첫 줄 '쓰지 말 것'은 앱 요소 a4-solid-hangul의 말인데 그 요소는 갈래가 달라 나오지 않았다 |
| `play image --field game` | 어긋난 것 없음. 다만 c2가 셋이고 첫 화면과 고르기 요소(c1, c4)가 이름순에 밀렸다 | c3-forge-hitstop은 그림이 아니라 손맛 값이지만 칸의 also에 있어 그대로 둔다 |
| `read text --field mag` | d1-stack-type이 첫 줄, d3-half-half는 빠짐 | 앞의 것은 표지다(read가 셋째 상황). 뒤의 것이 다섯 단 긴 글 펼침면인데 같은 점수에서 이름순으로 밀렸다 |

원인은 셋이다. 상황과 내용 가운데 하나만 맞아도 둘 다 맞은 것과 같은 줄에 섰고, 같은 점수는 이름순이라 a1, b1, c1, d1이 늘 앞섰고, `--field`가 칸의 첫째 요소를 걸러 내도 알려 주지 않았다.

## 고친 것 (`/home/user/study/pick.py`, 105줄)
1. 카드의 `sit`, `con`에서 맨 앞에 적힌 것을 본업으로 본다. 첫째 3점, 둘째 2점, 그 뒤 1점.
2. 둘 다 맞는 요소를 먼저 여섯까지. 한쪽만 맞는 요소는 자리가 남을 때 둘까지만 `※내용만 맞음`, `※상황만 맞음`을 달아 채운다. 내용만 맞는 쪽이 먼저다.
3. 같은 자리(id 앞머리)의 요소가 이어 나오면 1점씩 깎아 여러 자리가 섞이게 했다.
4. 칸의 first와 also가 다른 갈래라 걸러졌으면 '다른 갈래에서 짜임만 빌릴 것' 한 줄로 셋까지 보여 준다. '쓰지 말 것'이 다른 갈래 요소의 말이면 `(app 요소 기준)`을 붙인다.
5. 볼 곳과 재료도 같은 법으로 고른다. `sources/*.jsonl`을 모두 읽는다(일터에는 `sources.jsonl`이 없고 자리별 파일만 있었다).
6. 4천 자는 줄 가운데서 자르지 않고 넘치는 줄부터 버린다. '석스님 선택 0'은 적지 않는다. 쓰는 중이라 못 읽는 카드는 건너뛴다.

## 고친 뒤
| 명령 | 나온 요소 | 판정 |
|---|---|---|
| `glance trend --field app` | a1-now-on-curve, a5-daylight-ruler, a3-period-strip, a3-twelve-grid, a2-one-meaning-color, ※내용만 a2-direct-label | 넷은 맞다. a5-daylight-ruler는 '동지' 한 장을 넘겨 보는 판이라 몇 초 훑기보다 무대에 가깝다. grid의 also라 남겼다 |
| `decide compare --field app` | a2-axis-ledger, a4-specimen-rows, a3-bar-rows, a2-verdict-title, a2-direct-label, ※내용만 a2-one-meaning-color | 맞다. a4-specimen-rows는 글자 모양을 고를 때만 |
| `stage one --field ppt` | b1-two-numbers, b6-hundred-coins, b5-try-first, b2-one-sentence, b6-size-is-value, ※내용만 b3-bars-on-table | 다섯은 맞다. b3-bars-on-table은 꼬리표대로 큰 숫자 +328% 쓰는 법만 빌린다 |
| `play image --field game` | c2-shadow-cast, c3-forge-hitstop, c2-three-tone, c1-back-to-goal, c2-white-mask, c4-pick-friend-gate | 맞다. c4-title-is-puzzle은 `stage process`와 `play process` 칸에서 나온다 |
| `read text --field mag` | d2-ground-line-spread, d3-half-half, d2-text-hugs-letter, d3-first-word, d2-six-unit-front, d3-image-between | 다섯은 맞다. d3-image-between은 여는 면의 제목이다 |

출력은 다섯 명령이 1,100~2,000자였고, 상황 9 × 내용 12 × 갈래(없음과 넷) 540가지를 모두 돌려 가장 긴 것이 2,222자, 오류 0, 맞는 조각이 없는 칸 2였다. `--get`과 `--help`는 허브 것과 같다.

## 남은 것
- 허브의 pick.py는 그대로다. 이 판을 올릴지는 의장이 정한다. SKILL.md의 `※` 꼬리표 설명은 이 판에만 맞는다.
- 카드의 분류가 넉넉하게 달린 곳은 도구로 못 고친다. a5-daylight-ruler의 glance, d1-stack-type의 read, c3-forge-hitstop의 image는 팀이 다시 볼 만하다.
- b1-two-numbers의 demo-1과 demo-2에는 큰 숫자 둘이 없다(제목 장과 문제 장). 카드 이름대로의 장은 demo-3이다. 먼저 열리는 그림을 바꾸는 편이 낫다.
- a2-direct-label 실물은 다섯째 주기의 깊은 잠을 0분으로 그렸다. `facts/대조.md`가 b5-zoom-wedge에서 바로잡은 값과 어긋난다.
- 시험 도중 D팀이 d1-stack-type을 d3-quote-fill에 합쳐 `merged/`로 옮겼다. 고친 뒤 표에는 그래서 나오지 않는다.
- 석스님이 고르신 것이 없어 가점은 한 번도 쓰이지 않았다.
