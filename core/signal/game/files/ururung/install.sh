#!/bin/bash
# 우르릉 사냥단 v0.6.2: 서버 프로그램(127.0.0.1:18410), 화면, 주소, 드라이브 기록 타이머. root로 한 번 돌린다. 다시 돌려도 된다(기록은 그대로)
# 되돌리기는 server/SERVER.md 맨 아래
set -euo pipefail
H=3ec39eb8bf829cf38ee0912293bd19c21e7e5b6a
A=562e477c808e9a2b29c016d62c60b0f29c3664dc7d7c596276d42d7f2e15ea39
N=122
SERVER_FILES='0f1a45ddb5a837d00d0915d93b671d8717f02ea00b75002aaf099494602f44b6  server/SERVER.md
71d698fa341e03e04dff692386dd430d4c23a6143864181d447b1ae3eb716c40  server/admin.js
8609d284a8ece6ae0b56b28be293dce78aa871c6aefc71f18a7fbf93871c140f  server/deploy/caddy-block.txt
064c82641342c94d8054e48416c15da144e30181773d8f5bcfcf6c001cc33089  server/deploy/ururung-drive.service
7e9cdaa2783648db51b4ef9bf090a998c34027d8218ac3fc8d6470c311f13950  server/deploy/ururung-drive.sh
c41d65694ebf6ddb15a197c95b94b721b35f63969166f3b1a9d86a21043e7cba  server/deploy/ururung-drive.timer
e7647250b82721683e34b16581efd20ae74b252a064dcd2a97fe05ff258bb465  server/deploy/ururung.service
ab58ae1f9a37f86d582478580d43beb6f7f254314159258f593ddea050920e3a  server/export.js
21e7e32d393cca1952e6cda04ddee3e53549e7b16f19d64dedaed02bcbdbc0f2  server/run.js
d0fbfc6c044209b6d40597d0e1357a868fe9110381d56b271e7a1afeed58665d  server/server.js
afd2d69794a77cbbfe21b751b7c4f78a1afd92f594dbe3ff9c0fcff2e1c96f64  server/test.js'
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/ururung
K=/opt/game/ururung; C=/etc/caddy/Caddyfile; TMPH=ururung.3-34-169-45.sslip.io; REAL=ururung.seoks.app
[ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
[ "$(/usr/bin/node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || { echo "NODE_OLD"; exit 1; }
if ! systemctl is-active -q ururung && ss -ltnH | grep -q ':18410 '; then echo PORT_BUSY; exit 1; fi
mkdir -p $K; T=$(mktemp -d $K/.new.XXXX); trap 'rm -rf "$T"' EXIT; chmod 755 "$T"; cd "$T"
echo "$SERVER_FILES" > server.sha256
curl -fsS --retry 3 -o app.sha256 $U/app.sha256; echo "$A  app.sha256" | sha256sum -c --quiet
{ sed 's/^[0-9a-f]*  //' server.sha256; sed 's/^[0-9a-f]*  \.\//app\//' app.sha256; } | while read -r f; do echo "url = \"$U/$f\""; echo "output = \"$f\""; done > list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K list
sha256sum -c --quiet server.sha256; (cd app; sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = "$N" ])
chown -R root:root app server; find app server -type d -exec chmod 755 {} +; find app server -type f -exec chmod 644 {} +
id ururung >/dev/null 2>&1 || useradd -r -M -d /nonexistent -s /usr/sbin/nologin ururung
echo "TEST $(cd "$T/server" && sudo -u ururung node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '46개 가운데 46개' result
B=$(date +%m%d-%H%M%S); mkdir -p $K/data; chown -R ururung:ururung $K/data; chmod 700 $K/data
if [ -d $K/server ]; then mv $K/server $K/server.bak.$B; fi; mv server $K/server
cp $K/server/deploy/ururung.service $K/server/deploy/ururung-drive.service $K/server/deploy/ururung-drive.timer /etc/systemd/system/
install -m 755 $K/server/deploy/ururung-drive.sh /usr/local/sbin/ururung-drive
systemctl daemon-reload; systemctl enable -q ururung; systemctl restart ururung; sleep 3; curl -fsS http://127.0.0.1:18410/health; echo
if [ -d $K/www ]; then mv $K/www $K/www.bak.$B; fi; mv app $K/www; echo "WWW v$(cat $K/www/VERSION)"
if ! grep -q "$TMPH" $C; then
  W=$T/Caddyfile; S0=$(sha256sum < $C); cp $C "$W"; { echo; cat $K/server/deploy/caddy-block.txt; } >> "$W"
  caddy validate --config "$W" --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo CADDY_INVALID; exit 1; }
  L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
  codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve "$h":443:127.0.0.1 "https://$h/" || true)"; done; }
  Q=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
  cp -p $C $C.bak.$B-ururung; cat "$W" > $C
  if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$Q" = "$Z" ]; then echo "CADDY sites=$(echo "$L" | wc -l) same backup=$C.bak.$B-ururung"
  else echo ROLLBACK; diff <(echo "$Q") <(echo "${Z:-}") || true; cat $C.bak.$B-ururung > $C; systemctl reload caddy; exit 1; fi
fi
systemctl enable -q --now ururung-drive.timer; sleep 15
for h in $TMPH $REAL; do for p in / /api/me /stages/s1.js /data/ururung.db /server/server.js; do curl -s -m 20 -o /dev/null -w "%{http_code} ssl=%{ssl_verify_result} $h$p\n" "https://$h$p" || true; done; done
systemctl is-active caddy ururung ururung-drive.timer | tr '\n' ' '; echo; echo INSTALLED
