#!/bin/bash
# 우르릉 사냥단 v0.9.0: 서버 프로그램(127.0.0.1:18410), 화면, 주소, 드라이브 기록 타이머. root로 한 번 돌린다. 다시 돌려도 된다(기록은 그대로)
# 되돌리기는 server/SERVER.md 맨 아래
set -euo pipefail
H=677db43f409cb9350e66ca4501932a060f7219d3
A=3d57fa66a5f2258ababa68dbcf39ac5f9169fa49ac8be985f9b339bb8894e9dd
N=294
SERVER_FILES='ee84f4c1df70f1f24c751975540080170c901325f3a2a32d958a90d4c6f71584  server/SERVER.md
4b878553f7ca075d5515acf4fbf55f41dda94cc76c77cd921e1e744715974476  server/admin.js
4c8eb6fb9731fd62862bd7afdbadf267698338fdfd5362cb23164d9fed5ebb48  server/deploy/caddy-block.txt
34c634650b95f4074d138aac539df8a6690e7b50c9ff0276425a267c66d77226  server/deploy/ururung-drive.service
60f77c33c8faf24bcb511b6d4cb6f69287c5a9fdc34b6809544b1a0a606a2e8a  server/deploy/ururung-drive.sh
7a799bc601947c7d69dd08e24747aa49a9228e6368b810b2f2e07337742d5229  server/deploy/ururung-drive.timer
10ee3211884dc406f6f17866d4775559dfd7e5992bfc5166bb053c61c12a2c0d  server/deploy/ururung.service
e6b94cabbf7a8809a0dc0f1e3e970cd691c97c11f3a59a445678c1be2e1f2e44  server/export.js
9ff0be4e7e63adfb66ed1635794a700f5cdffe580f59fdd5ef0218956e127a2a  server/run.js
c6a76b0aec2600e779c5a58848f8e8b4360f7ffa84330622c7aeab979063543d  server/server.js
803b4eafb386e46f40c279b8ca05d236f76ae27f26948c8ebdd1637a04eba62c  server/test.js'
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
echo "TEST $(cd "$T/server" && sudo -u ururung node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '54개 가운데 54개' result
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
