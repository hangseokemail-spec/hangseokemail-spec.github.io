#!/bin/bash
# 우르릉 사냥단 v0.9.1: 시험용 주소만. 서버 프로그램(127.0.0.1:18411), 화면, 주소. root로 한 번 돌린다. 다시 돌려도 된다(기록은 그대로)
# 본 게임(ururung)의 폴더, 기록, 서비스는 건드리지 않는다. 걷어내기는 server/SERVER.md 「시험용 주소」
set -euo pipefail
H=6bf10bc005b4843c27675b849c90ec9b30457d74
A=e3e4fb58b1ba67db59c7edf32a2e3b9268576b1f0fb0528e2fcfef604803c04a
N=294
SERVER_FILES='6df482c34f37f1f361ad67a6cac5bc5daad112877287694b7d8061672a89b5b8  server/SERVER.md
71d698fa341e03e04dff692386dd430d4c23a6143864181d447b1ae3eb716c40  server/admin.js
8609d284a8ece6ae0b56b28be293dce78aa871c6aefc71f18a7fbf93871c140f  server/deploy/caddy-block.txt
064c82641342c94d8054e48416c15da144e30181773d8f5bcfcf6c001cc33089  server/deploy/ururung-drive.service
7e9cdaa2783648db51b4ef9bf090a998c34027d8218ac3fc8d6470c311f13950  server/deploy/ururung-drive.sh
c41d65694ebf6ddb15a197c95b94b721b35f63969166f3b1a9d86a21043e7cba  server/deploy/ururung-drive.timer
e7647250b82721683e34b16581efd20ae74b252a064dcd2a97fe05ff258bb465  server/deploy/ururung.service
6389042e32baff7097585a5be0db20771dd78b3c19b53a474344caee17c10c7d  server/export.js
720e5dd7a4f7acaae73803fe5e733dd624af908371d7518d53329dce759e0daa  server/run.js
41a5cb2d1e654d531a5029ceb1ecd65fa5ca54c9e392afbf70a95d8644073fd9  server/server.js
87f77d3a8dc9169bdc147be416d32763f9e461322b70ad612c047c055db03447  server/test.js'
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/ururung
K=/opt/game/ururung-test; C=/etc/caddy/Caddyfile; TMPH=ururung-test.3-34-169-45.sslip.io; REAL=ururung-test.seoks.app
[ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
[ "$(/usr/bin/node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || { echo "NODE_OLD"; exit 1; }
if ! systemctl is-active -q ururung-test && ss -ltnH | grep -q ':18411 '; then echo PORT_BUSY; exit 1; fi
mkdir -p $K; T=$(mktemp -d $K/.new.XXXX); trap 'rm -rf "$T"' EXIT; chmod 755 "$T"; cd "$T"
echo "$SERVER_FILES" > server.sha256
curl -fsS --retry 3 -o app.sha256 $U/app.sha256; echo "$A  app.sha256" | sha256sum -c --quiet
{ sed 's/^[0-9a-f]*  //' server.sha256; sed 's/^[0-9a-f]*  \.\//app\//' app.sha256; } | while read -r f; do echo "url = \"$U/$f\""; echo "output = \"$f\""; done > list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K list
sha256sum -c --quiet server.sha256; (cd app; sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = "$N" ])
chown -R root:root app server; find app server -type d -exec chmod 755 {} +; find app server -type f -exec chmod 644 {} +
id ururung-test >/dev/null 2>&1 || useradd -r -M -d /nonexistent -s /usr/sbin/nologin ururung-test
echo "TEST $(cd "$T/server" && sudo -u ururung-test node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '54개 가운데 54개' result
B=$(date +%m%d-%H%M%S); mkdir -p $K/data; chown -R ururung-test:ururung-test $K/data; chmod 700 $K/data
if [ -d $K/server ]; then mv $K/server $K/server.bak.$B; fi; mv server $K/server
sed -e "s#/opt/game/ururung/#/opt/game/ururung-test/#g; s#18410#18411#; s#^User=.*#User=ururung-test#; s#^Group=.*#Group=ururung-test#; s#^ReadWritePaths=.*#ReadWritePaths=$K/data#; s#^Description=.*#Description=우르릉 사냥단 시험판#" $K/server/deploy/ururung.service > /etc/systemd/system/ururung-test.service
systemctl daemon-reload; systemctl enable -q ururung-test; systemctl restart ururung-test; sleep 3; curl -fsS http://127.0.0.1:18411/health; echo
if [ -d $K/www ]; then mv $K/www $K/www.bak.$B; fi; sed -i "s/content=\"우르릉\"/content=\"우르릉 시험\"/; s/<title>우르릉 사냥단/<title>우르릉 시험판/" app/index.html; sed -i "s/\"우르릉\"/\"우르릉 시험\"/; s/\"우르릉 사냥단\"/\"우르릉 시험판\"/" app/manifest.json; mv app $K/www; echo "WWW v$(cat $K/www/VERSION)"
if ! grep -q "$TMPH" $C; then
  W=$T/Caddyfile; S0=$(sha256sum < $C); cp $C "$W"; { echo; sed -e "s#^ururung\.seoks\.app, .*#$REAL, $TMPH {#; s#/opt/game/ururung/#/opt/game/ururung-test/#; s#18410#18411#; s#^\theader {#\theader {\n\t\tX-Robots-Tag noindex#" $K/server/deploy/caddy-block.txt; } >> "$W"
  caddy validate --config "$W" --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo CADDY_INVALID; exit 1; }
  L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
  codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve "$h":443:127.0.0.1 "https://$h/" || true)"; done; }
  Q=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
  cp -p $C $C.bak.$B-ururung-test; cat "$W" > $C
  if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$Q" = "$Z" ]; then echo "CADDY sites=$(echo "$L" | wc -l) same backup=$C.bak.$B-ururung-test"
  else echo ROLLBACK; diff <(echo "$Q") <(echo "${Z:-}") || true; cat $C.bak.$B-ururung-test > $C; systemctl reload caddy; exit 1; fi
fi
sleep 15
for h in $TMPH $REAL; do for p in / /api/me /stages/s1.js /data/ururung.db /server/server.js; do curl -s -m 20 -o /dev/null -w "%{http_code} ssl=%{ssl_verify_result} $h$p\n" "https://$h$p" || true; done; done
systemctl is-active caddy ururung-test ururung | tr '\n' ' '; echo; echo INSTALLED
