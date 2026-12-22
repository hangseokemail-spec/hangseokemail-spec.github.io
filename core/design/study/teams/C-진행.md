끝난 것: 1회차와 2회차. 카드 23장, 정리, 분류 20칸, 시안 셋(`specimens/game/omok-1`, `omok-2`, `chilgyo-1`), `C/2회차.md`.
하는 중: 없음.
다음: 3회차. 다시 만들기 시험에서 떨어진 카드 고치기, 게임 안 화면 열 곳 더 보기.

# C팀 진행 (게임)

## 자리별 실제 모델과 본 그림 수 (1회차)

| 자리 | 카드 | 실제 모델 | 직접 연 원본 그림 | 본 곳 | 막힌 곳 |
|---|---|---|---|---|---|
| 페이블 1 (팀장) | c1, 5장 | claude-fable-5-2 | 30 | 24 | kirby(빈 바탕), wilmot(502). unpacking, sayonara는 찍고 열지 않음 |
| 오퍼스 1 | c2, 7장 | claude-opus-5-6(답 파일에 적힌 것) | 32 | 답에 곳 수를 따로 적지 않음 | 미디엄 글 403, 스팀 세 곳은 플레이 화면이 비어 있음, kirby-1 |
| 오퍼스 2 | c3, 6장 | 답 파일에 claude-opus-5-6 (띄운 쪽 modelUsage로 확인) | 26(근거로 센 것 23) | 15 | 헥스트리스 502, neal.fun 403, juicy-break 403 |
| 오퍼스 3 | c4, 6장 | 답 파일에 claude-opus-5-6 (띄운 쪽 modelUsage로 확인) | 36(우리 게임 28, 바깥 8) | 15 | 몽글시티(기다리는 화면만), 구구탑(암호) |

오퍼스 2와 3의 실제 모델은 답 파일에 없어서 적지 않았다. 띄운 쪽의 답 JSON(`modelUsage`)으로 확인해야 한다.

## 팀장 정리에서 한 일

- 답 4편과 카드 24장, 실물 그림 24장을 직접 열었다.
- 그림을 새로 그린 카드: c1-one-face, c1-back-to-goal, c1-scatter-props, c2-white-mask, c2-three-tone.
- 합친 카드: c2-cutout-tiles → c4-tile-loader.
- 카드 값과 실물 코드 대조(색, 시간, 곡선): 어긋난 것 0. 자리와 크기 숫자는 전부 대조하지 못했다.
- 분류 고침: c1-letter-prop, c3-chain-count, c4-next-stop-map, c2-cutout-tiles.
