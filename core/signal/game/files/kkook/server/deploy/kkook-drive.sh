#!/bin/bash
# 기록 표 세 개를 만들어 석스님 구글 드라이브에 구글 시트로 올린다(바뀐 것이 있을 때만). rclone 설정이 있는 사용자가 10분마다 돌린다
# DATA에는 읽기 권한이 필요하므로 표는 kkook 사용자로 만들고(sudo -u kkook), 올리는 일만 rclone 사용자가 한다
set -euo pipefail
OUT=/opt/game/kkook/data/export; DEST="${KKOOK_DEST:-seoks-drive:AI/Seoks App/꼬옥 기록}"; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
sudo -u kkook node --no-warnings /opt/game/kkook/server/export.js /opt/game/kkook/data "$OUT"
sudo -u kkook tar -C "$OUT" -cf - . | tar -C "$TMP" -xf -
SUM=$(cd "$TMP" && cat *.csv | sha256sum | cut -c1-64); STATE="${XDG_STATE_HOME:-$HOME/.local/state}/kkook-drive.sum"; mkdir -p "$(dirname "$STATE")"
[ -f "$STATE" ] && [ "$(cat "$STATE")" = "$SUM" ] && exit 0
rclone copy "$TMP" "$DEST" --include '*.csv' --drive-import-formats csv --drive-export-formats csv
echo "$SUM" > "$STATE"
