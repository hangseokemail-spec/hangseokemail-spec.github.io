#!/bin/bash
# 기록 표 세 개를 드라이브 시트로 올린다. 서버의 /usr/local/sbin/kkook-drive 와 같은 파일이고 kkook-drive.timer 가 10분마다 root로 돌린다
# 표는 kkook이 만들고, 올리는 일은 rclone 설정이 있는 seoks가 한다. seoks에 sudo 권한을 주지 않으려고 root가 둘을 이어 준다
set -euo pipefail
DATA="${KKOOK_DATA:-/opt/game/kkook/data}"; DEST="${KKOOK_DEST:-seoks-drive:AI/Seoks App/꼬옥 기록}"; STATE="${KKOOK_STATE:-/var/lib/kkook-drive/sum}"
cd /; TMP=$(sudo -H -u seoks mktemp -d); trap 'rm -rf "$TMP"' EXIT
sudo -u kkook node --no-warnings /opt/game/kkook/server/export.js "$DATA" "$DATA/export"
sudo -u kkook tar -C "$DATA/export" -cf - . | sudo -u seoks tar --no-same-permissions -C "$TMP" -xf -
SUM=$(cat "$TMP"/*.csv | sha256sum | cut -c1-64); [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$SUM" ] && exit 0
sudo -H -u seoks rclone copy "$TMP" "$DEST" --include '*.csv' --drive-import-formats csv --drive-export-formats csv
mkdir -p "$(dirname "$STATE")"; echo "$SUM" > "$STATE"; echo UPLOADED
