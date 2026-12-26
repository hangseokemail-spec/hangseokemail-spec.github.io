#!/bin/bash
# 올린 커밋을 못 박은 설치 대본을 만든다: mkinstall.sh <커밋> > install.sh
H=$1; cd "$(dirname "$0")"
cat <<E
#!/bin/bash
# 종이비행단 v$(cat app/VERSION): 서버 프로그램(127.0.0.1:18420), 화면, 주소, 드라이브 기록 타이머. root로 한 번 돌린다. 다시 돌려도 된다(기록은 그대로)
# 되돌리기는 server/SERVER.md 맨 아래
set -euo pipefail
H=$H
A=$(sha256sum app.sha256 | cut -c1-64)
N=$(wc -l < app.sha256)
SERVER_FILES='$(find server -type f | sort | xargs sha256sum)'
E
cat <<'E'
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
echo "TEST $(cd "$T/server" && sudo -u plane node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '40개 가운데 40개' result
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
E
