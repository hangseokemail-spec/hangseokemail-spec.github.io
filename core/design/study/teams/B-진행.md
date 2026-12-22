끝난 것: 1회차, 2회차, 3회차(최근 자료 스무 벌 남짓을 새로 보고 틀 일곱 `frames/f-*`와 요소 열둘 `b7-*` `b8-*`, `grid.json`의 빈칸 열넷을 채움, 답 `B/3회차-페이블1.md` `B/3회차-오퍼스1.md`).
하는 중: 없음. 바깥 평가 열다섯 줄(12/23 08:52 아스트라)은 디자인팀이 정하는 중(마감 12/24 04:00)이라 팀에서 정하지 않았다. 받기로 하면 `버스-persuade` 7·8장과 `실적-stage`를 고친다.
다음: 공개된 투자 제안서와 한국 공공기관 설명회 자료(이번에 못 찾음), 한글 실적 자료, 파워포인트에서 열어 보기, 처음 써 본 짜임(b8-map-meets-rows, b8-gap-in-sentence, b8-names-in-place, b7-numbers-on-tile-map)을 석스님이나 바깥 AI에게 보이기.

# B팀 진행 (PPT와 발표 자료)

## 자리별 실제 모델과 본 그림 수 (1회차)

| 자리 | 카드 | 실제 모델 | 직접 연 그림 | 원본 쪽 수 | 막힌 곳 |
|---|---|---|---|---|---|
| 페이블 1 (팀장) | b1, 7장 | claude-fable-5-2 | 38 | 104쪽 + 에어비앤비 4장, 보잉 1장 | 2(startups.com 429, upmetrics 403). 아이폰 2007, TED, Duarte 구조 그림은 장을 얻지 못함 |
| 페이블 2 | b2, 6장 | 기록 없음(Agent의 fable로 띄운 자리라 답 JSON이 없다. claude-fable-5-2로 추정) | 40(원본 26, 클로드가 만든 것 6, 자기 실물 8) | 104쪽 + 클로드 24쪽 | 1(SK하이닉스 뉴스룸 403) |
| 오퍼스 1 | b3, 7장 | claude-opus-5-6 (보조로 claude-haiku-5-5) | 34 | 141쪽 | 3(BCG 둘 403, 스포티파이 PDF 못 찾음) |
| 오퍼스 2 | b4, 6장 | claude-opus-5-6 (보조로 claude-haiku-5-5) | 34 | 201쪽 | 2(홀먼 404, 오클랜드 자료), 디자인 회사 제안서는 찾지 못함 |
| 오퍼스 3 | b5, 6장 | claude-opus-5-6 (보조로 claude-haiku-5-5) | 27 | 212쪽(빈 쪽 6쪽 포함) | 4(주커먼 연구소, assertion-evidence 403, 중소벤처기업부와 기업마당) |

모델 이름은 `log/B-오퍼스1.json`, `B-오퍼스2.json`, `B-오퍼스3.json`의 `modelUsage`에서 옮겼다. 그림 수와 쪽 수는 각 자리의 답 끝 목록 그대로다. 페이블 2가 지침 없이 만들게 한 세 자료의 모델은 그 답 JSON에 claude-opus-5-6으로 찍혔다.

팀장 정리 때 팀장이 더 연 것: 다른 자리의 실물 그림 58장(아홉 장씩 묶은 7장), card.json 25개, 답 4편.

## 합친 것
b2-agenda-dim, b1-dimmed-agenda → b3-standing-agenda / b1-axes-first → b4-growing-axis / b2-bridge-why → b3-bridge-with-units / b2-number-beside-bars → b3-bars-on-table. 진 쪽 폴더는 지우지 않았다.

## 남은 일
- 대조와 고침은 끝남.
- b2와 b4의 그림은 한글과 숫자 사이가 벌어진 채다. fodp 길(`refs-local/B5/rend.sh`, `refs-local/B1/build/build.sh`)로 다시 뜨면 된다. pptx는 고칠 것이 없다.
- 파워포인트에서 열어 보기(한 번도 못 함).
