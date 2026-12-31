#!/bin/bash
# 서버의 게임 여덟에 새 홈 화면 아이콘을 넣는다(root). 다시 돌려도 된다. 오목과 헌터 필드는 main에 합치면 따로 올라간다.
#   bash apply-server.sh <허브 커밋 전체 값>          넣기
#   bash apply-server.sh undo <사본 폴더>              index.html과 매니페스트를 되돌리기
# 바꾸는 것은 새 이름의 그림 셋과 index.html·매니페스트의 연결 줄뿐이다. 기록과 서버 프로그램은 건드리지 않고 서비스도 다시 켜지 않는다.
set -euo pipefail
GAMES="ururung:/opt/game/ururung/www:manifest.json kkook:/opt/game/kkook/www:manifest.json plane:/opt/game/plane/www:app.webmanifest
art:/opt/art/app/www:manifest.webmanifest beat:/opt/beat/www: blockpang:/opt/blockpang/www: mongle:/opt/mongle/app/client:manifest.webmanifest paldo:/opt/paldo/www:manifest.webmanifest"
[ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
if [ "${1:-}" = undo ]; then
  for x in $GAMES; do IFS=: read -r g w m <<<"$x"; for f in index.html $m; do [ ! -f "$2/$g/$f" ] || cat "$2/$g/$f" > "$w/$f"; done; done; echo UNDONE; exit 0
fi
H=${1:?허브 커밋 전체 값}; U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/icons-20261225
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T"; mkdir 홈-화면
curl -fsS --retry 3 -o files.sha256 "$U/files.sha256"
while read -r _ f; do curl -fsS --retry 3 -o "$f" "$U/$(python3 -c 'import sys,urllib.parse as u;print(u.quote(sys.argv[1]))' "$f")"; done < files.sha256
sha256sum -c --quiet files.sha256
B=/var/backups/icons-$(date +%m%d-%H%M%S); mkdir -p "$B"; BAD=0
for x in $GAMES; do
  IFS=: read -r g w m <<<"$x"
  [ -f "$w/index.html" ] || { echo "$g 폴더 없음: $w"; BAD=1; continue; }
  mkdir "$B/$g"; for f in index.html $m; do cp -p "$w/$f" "$B/$g/"; done
  python3 -I icons.py "$g" "$w" || { echo "$g 건너뜀"; BAD=1; continue; }
  find "$w" -name '*-1225.png' -exec chmod --reference="$w/index.html" {} + -exec chown --reference="$w/index.html" {} +
done
echo "사본 $B"; [ $BAD = 0 ] && echo ICONS_OK || { echo ICONS_PARTIAL; exit 1; }
