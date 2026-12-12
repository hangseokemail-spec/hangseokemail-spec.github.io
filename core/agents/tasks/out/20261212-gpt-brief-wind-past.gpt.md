<!-- 일감 20261212-gpt-brief-wind-past · gpt · 모델 codex · 2026-12-12T20:24:27+09:00 → 2026-12-12T20:38:35+09:00 -->
# 지난 호 '자세히' 겹창도 그날 값으로

# 석스 브리프 지난 호 겹창 수정

- 허브의 `brief/app.js`에서 읽을 수 있었던 사본은 지난 Brief의 `asof`를 숫자판에 전달하지만, 풍향계에는 전달하지 않습니다. Flow도 주소의 날짜를 화면을 여는 함수에 넘기지 않습니다. [허브의 `brief/app.js`](https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/brief/app.js)
- 서버 명령이 실행 전에 차단됐고, GitHub에서도 `desk/wind.js`, `brief/w1.js`, `brief/index.html`을 읽지 못했습니다. 읽힌 `brief/app.js` 사본에는 `pastBand`가 없었습니다.
- 겹창 코드, 안내 문구, 현재 `?v=` 번호를 확인해야 적용 가능한 diff를 만들 수 있습니다. 전략실 편지도 서버에 기록하지 못했습니다.

## diff

작업이 막혀 diff를 제공하지 못했습니다. 허브의 현재 `desk/wind.js`, `brief/w1.js`, `brief/app.js`, `brief/index.html` 원문이 필요합니다.

## 확인 방법

1. 허브 루트에서 `git apply --check`로 패치가 적용되는지 확인합니다.
2. `#brief/<날짜>`와 `#flow/<날짜>`에서 풍향계와 사분면 등의 ‘자세히’를 열고, 호의 `asof` 당일 값이 표시되며 그 뒤 날짜의 값이 섞이지 않는지 확인합니다.
3. `asof` 당일 값이 빠진 겹창에서는 머리에 `그날 값 없음 — 지금 값`이 한 줄 뜨고 최신 값이 표시되는지 확인합니다.
4. 날짜가 다른 지난 호를 거쳐 `#brief`와 `#flow`로 돌아가도 각 호의 날짜가 올바르게 적용되고, 최신 호에서는 기존처럼 현재 값이 표시되는지 확인합니다. 지난 호 안내에서 ‘자세히’ 겹창 관련 문구가 빠졌는지, 수정한 스크립트의 `?v=` 번호가 각각 1 올랐는지도 확인합니다.
