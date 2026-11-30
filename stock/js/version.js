// 화면 맨 아래 버전 표시(2026-11-23).
// 코드(js·css·index.html)를 바꿔 올릴 때마다 `node tests/version.mjs --bump "바뀐 것 한 줄"`로 올린다.
// 그러면 이 파일과 version.json이 같이 바뀌고, 앱은 version.json(캐시 없이)과 비교해 새 버전이 있으면 알려 준다.
export const APP_VERSION = '2026.12.01-1';
export const APP_BUILT = '2026-12-01 04:59';
export const APP_NOTE = '지금 가격: seoks.app에서 열면 Picker 서버가 1분마다 받는 야후 시세로 마지막 날 값을 채움(백테스트·내 자산)';
