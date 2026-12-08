// 화면 맨 아래 버전 표시(2026-11-23).
// 코드(js·css·index.html)를 바꿔 올릴 때마다 `node tests/version.mjs --bump "바뀐 것 한 줄"`로 올린다.
// 그러면 이 파일과 version.json이 같이 바뀌고, 앱은 version.json(캐시 없이)과 비교해 새 버전이 있으면 알려 준다.
export const APP_VERSION = '2026.12.08-3';
export const APP_BUILT = '2026-12-08 17:08';
export const APP_NOTE = '모드는 그리기 전에 정함(전략 실험실 개인 탭 깜빡임 없앰) + 노후 설계 모드(?only=retire — 내 자산·목표·노후·리포트만, 로그인해야 열림)';
