#!/bin/bash
# 종이비행단 v1.0.4: 서버 프로그램(127.0.0.1:18420), 화면, 주소, 드라이브 기록 타이머. root로 한 번 돌린다. 다시 돌려도 된다(기록은 그대로)
# 되돌리기는 server/SERVER.md 맨 아래
set -euo pipefail
H=46d8889fbab19ce20b361bf4d1811b86b7a86ea7
A=46e8393afa5a38b74a45d978610d26d068715db54df1ad2e125e7ed79e8b369b
N=82
SERVER_FILES='fd17b9c5c0e1a93ebb8eb83a5a0422e10b7eae6b39e1f7ffc923b9790e2c31e3  server/SERVER.md
9a7f3cca0286f98df8947e7dd370121640ac8e8fd33c85884f51a7d71390c963  server/admin.js
8c3c279c9ba35b78729ab461e4dae0a306ea60e7710b9bd22b8a656ab072a228  server/deploy/caddy-block.txt
d281fbd7316e445211a78f9637a1ff8163c7199ab6765a9246e057232f7ede91  server/deploy/plane-drive.service
08dddf914e780c8d56e3a6ad4a12a26b635b8d820dd0f507f9e3b4a43a4e56ca  server/deploy/plane-drive.sh
324546d57a6a7a2f2a4ee08aa769342647fab57e0d8ab7977ad667a691b034a0  server/deploy/plane-drive.timer
eef44a750cb738b878a7cd6081663d7ab7670221de223aa02f5f05f2c14460dc  server/deploy/plane.service
ec86f2a2ff7114c6e30d1ca07baf09f4fc0e6d5e18b66a6bee295e6487978453  server/export.js
d2cb1495f3741c0d556c7f6a443109064f4a50fdc001caf34eb9d9417d60f693  server/score.js
f05b4cfee5c6ab60a5ad036f71c5d643aa25d0f6da94c877fa05708676d8c77c  server/server.js
ba91d0fc553fcdc62f6c36af4f1a63e35173a45268faa1b6bf9803bc0824ea93  server/test.js'
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/plane
K=/opt/game/plane; C=/etc/caddy/Caddyfile; TMPH=plane.3-34-169-45.sslip.io; REAL=plane.seoks.app
[ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
[ "$(/usr/bin/node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || { echo "NODE_OLD"; exit 1; }
if ! systemctl is-active -q plane && ss -ltnH | grep -q ':18420 '; then echo PORT_BUSY; exit 1; fi
mkdir -p $K; T=$(mktemp -d $K/.new.XXXX); trap 'rm -rf "$T"' EXIT; chmod 755 "$T"; cd "$T"
echo "$SERVER_FILES" > server.sha256
curl -fsS --retry 3 -o app.sha256 $U/app.sha256; echo "$A  app.sha256" | sha256sum -c --quiet
{ sed 's/^[0-9a-f]*  //' server.sha256; sed 's/^[0-9a-f]*  \.\//app\//' app.sha256; } | while read -r f; do echo "url = \"$U/$f\""; echo "output = \"$f\""; done > list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K list
sha256sum -c --quiet server.sha256; (cd app; sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = "$N" ])
chown -R root:root app server; find app server -type d -exec chmod 755 {} +; find app server -type f -exec chmod 644 {} +
id plane >/dev/null 2>&1 || useradd -r -M -d /nonexistent -s /usr/sbin/nologin plane
echo "TEST $(cd "$T/server" && sudo -u plane node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '42개 가운데 42개' result
B=$(date +%m%d-%H%M%S); mkdir -p $K/data; chown -R plane:plane $K/data; chmod 700 $K/data
if [ -d $K/server ]; then mv $K/server $K/server.bak.$B; fi; mv server $K/server
cp $K/server/deploy/plane.service $K/server/deploy/plane-drive.service $K/server/deploy/plane-drive.timer /etc/systemd/system/
install -m 755 $K/server/deploy/plane-drive.sh /usr/local/sbin/plane-drive
systemctl daemon-reload; systemctl enable -q plane; systemctl restart plane; sleep 3; curl -fsS http://127.0.0.1:18420/health; echo
if [ -d $K/www ]; then mv $K/www $K/www.bak.$B; fi; mv app $K/www; echo "WWW v$(cat $K/www/VERSION)"
if ! grep -q "$TMPH" $C; then
  W=$T/Caddyfile; S0=$(sha256sum < $C); cp $C "$W"; { echo; cat $K/server/deploy/caddy-block.txt; } >> "$W"
  caddy validate --config "$W" --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo CADDY_INVALID; exit 1; }
  L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
  codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve "$h":443:127.0.0.1 "https://$h/" || true)"; done; }
  Q=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
  cp -p $C $C.bak.$B-plane; cat "$W" > $C
  if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$Q" = "$Z" ]; then echo "CADDY sites=$(echo "$L" | wc -l) same backup=$C.bak.$B-plane"
  else echo ROLLBACK; diff <(echo "$Q") <(echo "${Z:-}") || true; cat $C.bak.$B-plane > $C; systemctl reload caddy; exit 1; fi
fi
systemctl enable -q --now plane-drive.timer; sleep 15
for h in $TMPH $REAL; do for p in / /api/me /score.js /data/plane.db /server/server.js; do curl -s -m 20 -o /dev/null -w "%{http_code} ssl=%{ssl_verify_result} $h$p\n" "https://$h$p" || true; done; done
systemctl is-active caddy plane plane-drive.timer | tr '\n' ' '; echo; echo INSTALLED
