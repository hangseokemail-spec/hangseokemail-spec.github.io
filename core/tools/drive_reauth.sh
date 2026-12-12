#!/usr/bin/env bash
# 서버 rclone 원격 seoks-drive를 '서버 전용 출입증'(석스님 구글 클라우드 OAuth 클라이언트)으로 바꾸기 — 2026-12-12
# 까닭: rclone 기본 공용 클라이언트가 드라이브 API RATE_LIMIT_EXCEEDED에 자주 걸려 제미나이 채팅 결과·드라이브 보관이 막힘.
# 쓰는 법(서버, 석스님이 직접): sudo -u seoks -H bash /srv/seoks/hub/core/tools/drive_reauth.sh
#   1) client_id 붙여 넣기(보임)  2) client_secret 붙여 넣기(안 보임)
#   3) 화면에 나온 구글 주소를 PC 브라우저로 열어 허용 → 'localhost에 연결할 수 없음' 화면의 주소창 주소 전체를 복사해 붙여 넣기
# 비밀값은 화면·로그·파일 밖에 남기지 않는다(rclone.conf 안에만, 원래 그 파일 권한 그대로). 옛 설정은 rclone.conf.bak.<시각>.
set -u
REMOTE="${1:-seoks-drive}"
CONF="$(rclone config file | tail -n1)"
[ -f "$CONF" ] || { echo "rclone 설정 파일 없음: $CONF"; exit 1; }
cp -p "$CONF" "$CONF.bak.$(date +%m%d-%H%M)" && echo "옛 설정 백업: $CONF.bak.*"
rclone listremotes | grep -qx "$REMOTE:" || { echo "원격 $REMOTE 없음"; exit 1; }

read -r -p "client_id 붙여 넣기: " CID
read -r -s -p "client_secret 붙여 넣기(화면에 안 보임): " CSEC; echo
[ -n "$CID" ] && [ -n "$CSEC" ] || { echo "비어 있음 — 그만둠"; exit 1; }

TMP="$(mktemp -d)"; chmod 700 "$TMP"
trap 'kill $AUTHPID 2>/dev/null; rm -rf "$TMP"; unset CSEC' EXIT
rclone authorize drive "$CID" "$CSEC" --auth-no-open-browser >"$TMP/out" 2>"$TMP/err" &
AUTHPID=$!
for i in $(seq 1 30); do grep -q '127.0.0.1:53682/auth' "$TMP/err" "$TMP/out" 2>/dev/null && break; sleep 1; done
LOCAL="$(grep -ho 'http://127.0.0.1:53682/auth?state=[A-Za-z0-9_-]*' "$TMP/err" "$TMP/out" | head -n1)"
[ -n "$LOCAL" ] || { echo "rclone 인증 창을 못 띄움:"; tail -5 "$TMP/err"; exit 1; }
GURL="$(curl -s -o /dev/null -w '%{redirect_url}' "$LOCAL")"
echo
echo "=== 아래 주소 전체를 PC 브라우저(석스님 구글 계정)로 여세요 ==="
echo "$GURL"
echo "=== '확인되지 않은 앱'이 뜨면 고급 → Seoks Server rclone(으)로 이동 → 허용 ==="
echo
read -r -p "허용 뒤 'localhost'로 시작하는 주소창 주소 전체 붙여 넣기: " BACK
BACK="$(printf '%s' "$BACK" | sed 's#^https\?://localhost:53682#http://127.0.0.1:53682#')"
case "$BACK" in http://127.0.0.1:53682/*code=*) ;; *) echo "주소 모양이 다름(code= 가 없음) — 그만둠"; exit 1;; esac
curl -s -o /dev/null "$BACK"
for i in $(seq 1 30); do grep -q 'End paste' "$TMP/out" && break; sleep 1; done
TOKEN="$(sed -n '/--->/,/<---/p' "$TMP/out" | sed '1d;$d' | tr -d '\n')"
[ -n "$TOKEN" ] || { echo "토큰을 못 받음:"; tail -5 "$TMP/err"; exit 1; }
rclone config update "$REMOTE" client_id "$CID" client_secret "$CSEC" token "$TOKEN" --non-interactive >/dev/null \
  && echo "설정 바꿈: $REMOTE (서버 전용 출입증)"
unset TOKEN
echo "시험: 드라이브 맨 위 폴더 5개"
rclone lsf "$REMOTE:" --dirs-only --max-depth 1 2>&1 | head -5
