# 여행 지도 — 사진 안 보임 고치기 + 추억 사진 계속 바뀌게 (2026-12-19 B 실행기(즉시))

앞선 일감 '앨범 여행 68개 화면 시험'(travel-album-trips-ui.md)과 같은 시험 틀로 이어서 했다.

## 바꾼 것 (VERSION 2.6.1 → 2.6.2)
| 파일 | 자리 | 무엇 |
|---|---|---|
| core/travel/mcp_server.py | 21~22줄 | VERSION 2.6.2, `ALBUM_THUMBS`(환경 변수 `TRAVEL_ALBUM_THUMBS`, 기본 `/srv/album/out/thumbs`) |
| 〃 | app_get `for pre, root` 줄(985줄 근처) | `('/at/', 'album')` — 로그인한 사람만, 이름은 `[A-Za-z0-9_\-]{1,80}.webp`만, `_safe_join`, 없으면 404, `image/webp`로 **읽어 보내기만**(복사·저장 없음) |
| 〃 | /health(553줄) | `album_thumbs: true/false` — 여행 서버 사용자(seoks-travel)가 미리보기 폴더를 읽을 수 있는지 A가 /health로 바로 확인 |
| core/travel/server/photo_inbox.py | 195~210줄 | `ALBUM_PER_STOP=6`, `_at()`(사진 번호 → `/at/<id>.webp`, 이상한 번호 뺌) |
| 〃 | `plan(index, per_stop)`·`build_from_album` | 대신 만드는 trips.json에 장소마다 사진 번호 최대 6장(예전 3장) |
| 〃 | `album_trips()` | stop마다 `ph`를 그 장소 사진으로 채움, 없는 장소는 여행 사진(안 쓴 것)을 앞에서부터 나눠 담음, 여행 `cover`=첫 장. `album_mode()`의 photos/ 지우기는 그대로 |
| core/travel/app/index.html | `memo()`(1525줄~) | 열 때마다 무작위, 20초마다 다음 사진(0.45초 페이드), 같은 여행 연달아 안 나옴, 씨앗 /photos/ + 앨범 /at/ 모두, 못 읽는 사진은 미리 불러 보고 건너뜀, 패널·시트 열림·창 숨김 때 멈춤, '닫기'면 그만, 줄이기 설정이면 페이드 없음. '이름 찾는 중'은 글에서 뺌 |
| 〃 | 1521줄 근처 | 못 읽는 사진은 깨진 칸 대신 숨김(사진 벽·날짜별), 표지는 기본 그라데이션으로 |
| 〃 | 196줄 CSS | #memo img 페이드, `prefers-reduced-motion`이면 끔 |

## 시험 (가짜 자료만)
- 화면: `node core/b/results/20261219/travel-album-trips-harness/run.js`에 `PH=1 MEMO_MS=1500`(시험에서만 20초 → 1.5초). 가짜 원래 여행 3개 + 가짜 앨범 여행 68개(ph = `/at/…webp` 장소마다 최대 6장), 장소마다 첫·여섯째 장과 여행 하나 전부를 404로.
- photo_inbox: 가짜 index.jsonl(집 근처 60장 + 먼 곳 두 여행 20장 + `../` 번호 1장)과 가짜 앨범 trips.json(장소 사진 있음/없음 섞음).
- /at/: 가짜 thumbs 폴더로 app_get 직접 호출.

| 확인 | 아이패드 가로 | 아이패드 세로 | 휴대폰 |
|---|---|---|---|
| ① 앨범 여행 사진 벽 | 22칸 중 16장 보임·404 6장 숨김·깨진 칸 0 | 같음 | 같음 |
| ① 날짜별 사진 | 23장 중 16장·404 7장 숨김·깨진 칸 0 | 같음 | 같음 |
| ① 표지(첫 장이 404) | 그라데이션으로 바뀜 | 같음 | 같음 |
| ② '앨범에서 사진 보기 · N장' | 맨 위·링크 맞음 | 같음 | 같음 |
| ③ #memo | 10.5초에 4번 바뀜(1.5초 간격+불러오기+페이드), 다른 사진 5장, 404 사진 0번 보임, 깨진 칸 0 | 4번·5장·0 | 원래대로 안 보임(≤560px에서 숨기는 설정 그대로) |
| ④ 콘솔 오류 | 0 | 0 | 0 |
| ⑤ 압정 71개 첫 그리기 | 0.9초 | 0.8초 | 0.8초 |

| 단위 시험 | 결과 |
|---|---|
| build_from_album → album_trips | 여행 2개, 장소당 최대 4~5장(사진 수만큼, 상한 6), 모두 `/at/…webp`, `../` 번호 빠짐, cover 첫 장 |
| 앨범 판(장소 사진 일부만) | 사진 없는 두 장소에 여행 사진 6장씩 나눔, 있는 장소는 그대로 |
| /at/ 로그인 전 | 7가지 주소 모두 401 |
| /at/ 로그인 후 | 있는 것 200 image/webp · 없는 id 404 · `../`·`%2e%2e`·`..%2F` 404 · .jpg 404 · 하위 폴더 404 |

화면 사진(가짜): `travel-album-trips-harness/shots-ph/` (ipadL-0-memo · ipadL-3-trip · ipadP-4-days)

## 남은 위험
- **권한**: 여행 서버는 `seoks-travel` 사용자로 돈다. `/srv/album/out/thumbs`를 이 사용자가 못 읽으면 /at/가 모두 404 → 앱은 깨진 칸 없이 사진만 숨김(지금과 같은 모양). 반영 뒤 `/health`의 `album_thumbs`가 false면 앨범 쪽에서 thumbs 폴더에 그룹 읽기(예: `seoks-travel` 그룹 r-x)를 줘야 한다 — 앨범 서버 몫.
- 미리보기 이름이 `<id>.webp`가 아니면(확장자·하위 폴더) 404. 환경 변수로 폴더만 바꿀 수 있다.
- 지금 서버에 있는 trips_from_album.json은 장소당 3장으로 만들어졌다 — 다음 photo_inbox 회차(6시간마다)에 6장 판으로 다시 써진다.
- **반영**: 서버는 6시간마다 재시작으로 반영된다. 석스님이 install.sh를 다시 돌리면 즉시 반영.
