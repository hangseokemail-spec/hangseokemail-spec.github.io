// 화면 맨 아래 버전 표시(2026-11-23).
// 코드(js·css·index.html)를 바꿔 올릴 때마다 `node tests/version.mjs --bump "바뀐 것 한 줄"`로 올린다.
// 그러면 이 파일과 version.json이 같이 바뀌고, 앱은 version.json(캐시 없이)과 비교해 새 버전이 있으면 알려 준다.
export const APP_VERSION = '2026.12.08-2';
export const APP_BUILT = '2026-12-08 16:45';
export const APP_NOTE = '자산관리사 안 백테스트만 모드(?only=bt)·기간 고르기 정리(직접 고르기일 때만 달 입력, 고른 기간을 실제 달로 표시)';
