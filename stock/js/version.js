// 화면 맨 아래 버전 표시(2026-11-23).
// 코드(js·css·index.html)를 바꿔 올릴 때마다 `node tests/version.mjs --bump "바뀐 것 한 줄"`로 올린다.
// 그러면 이 파일과 version.json이 같이 바뀌고, 앱은 version.json(캐시 없이)과 비교해 새 버전이 있으면 알려 준다.
export const APP_VERSION = '2026.12.01-2';
export const APP_BUILT = '2026-12-01 09:01';
export const APP_NOTE = '가격 신선도: 묵은 미국 시세 표시, 장중 값은 백테스트에 안 붙임, 월말 전 멈춘 자료는 그 달 미완결, AI 프롬프트 캐시';
