#!/bin/bash
# 꼬옥! 이불공방 v1.0 올리기. 정한 커밋에서 받아 확인표와 맞춘 뒤 www 폴더를 통째로 바꾼다
# 되돌리기: cd /opt/game/kkook && mv www www.bad && mv <백업 폴더> www
set -eu
H=ff81728414151f415d1e5a07a818129c2850db36
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/kkook
T=$(mktemp -d /opt/game/kkook/.new.XXXX); trap 'rm -rf "$T"' EXIT
curl -fsS -o $T/app.sha256 $U/app.sha256
echo "74ae419e6c2b2e92c2f52dad3082d76bbcb8c4ee1e18068a0ae50bb66dd33f78  $T/app.sha256" | sha256sum -c --quiet
mkdir $T/app; cd $T/app
sed 's/^[0-9a-f]*  \.\///' ../app.sha256 | while read -r f; do echo "url = \"$U/app/$f\""; echo "output = \"$f\""; done > ../list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K ../list
sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = 105 ]
find . -type d -exec chmod 755 {} +; find . -type f -exec chmod 644 {} +; chown -R root:root .
cd /opt/game/kkook; B=www.bak.$(date +%m%d-%H%M%S)
mv www $B; mv $T/app www
echo "DEPLOYED v$(cat www/VERSION) files=$(find www -type f | wc -l) backup=$B"
