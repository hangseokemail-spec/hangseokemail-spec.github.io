#!/bin/bash
# 꼬옥! 이불공방 v1.1.0: 서버 프로그램(127.0.0.1:18400), 화면, 임시 주소, 드라이브 기록 타이머
# 되돌리기: 화면은 /opt/game/kkook 에서 mv www www.bad && mv <백업 폴더> www, 주소는 Caddyfile 백업을 되돌리고 reload, systemctl disable --now kkook kkook-drive.timer
set -euo pipefail
H=81bb000d2b6422cfad87f9d3421ad17fddb43cc5
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/kkook
K=/opt/game/kkook; C=/etc/caddy/Caddyfile; TMPH=kkook.3-34-169-45.sslip.io
[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || { echo "NODE_OLD $(node -v)"; exit 1; }
[ -x /usr/bin/node ] || { echo NO_USR_BIN_NODE; exit 1; }
if ! systemctl is-active -q kkook && ss -ltnH | grep -q ':18400 '; then echo PORT_BUSY; exit 1; fi
T=$(mktemp -d $K/.new.XXXX); trap 'rm -rf "$T"' EXIT; chmod 755 $T; cd $T
cat > server.sha256 <<'S'
0ad36a376357aec4f9fe79d2a160e1d3b38dbd2b51c579fcd4629af0bf8d1392  server/admin.js
e1a1a51f409206b488d9f68ed7942f4399bcf1faed404b43668e665b92e02719  server/deploy/caddy-block.txt
4392ed986fc53edd99f90e82ed6d2c8f033b85af485564f23613430aec4fb41d  server/deploy/kkook-drive.sh
886c8b0dcc1090c46453eaf79978de6aaa3d37863048581f6488aaf3c90b1f19  server/deploy/kkook.service
7beb221df3b646a4f91b55d6623fdfc9b5b43208d68232ca8af420aceb496466  server/export.js
261808bdb7f152614f3dd76ac01822753db82ce2a78298b36a5ecb26c2dbfb31  server/move/index.html
40afe8a448f4d5526f91208ae7d1af2ac875fffe9211d9770ac893a95a480ad6  server/save.js
f8b9b2e514d6f0e8c55a7f5bc0fffa34c8a5f0af0d319207bc092cb5dc0da6e0  server/server.js
798b20df61627eb7e36a6207c7f93321f48fe98b130881108139e682f81b7a70  server/test.js
S
curl -fsS -o app.sha256 $U/app.sha256; echo "26b3ae74050f13fd1a173cf707fd51c2698b9a65434648648ad5d81f32c0512f  app.sha256" | sha256sum -c --quiet
{ sed 's/^[0-9a-f]*  //' server.sha256; sed 's/^[0-9a-f]*  \.\//app\//' app.sha256; } | while read -r f; do echo "url = \"$U/$f\""; echo "output = \"$f\""; done > list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K list
sha256sum -c --quiet server.sha256; (cd app; sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = 107 ])
chown -R root:root app server; find app server -type d -exec chmod 755 {} +; find app server -type f -exec chmod 644 {} +
id kkook >/dev/null 2>&1 || useradd -r -M -d /nonexistent -s /usr/sbin/nologin kkook
echo "TEST $(cd $T/server && sudo -u kkook node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '38개 가운데 38개' result
B=$(date +%m%d-%H%M%S)
[ -d $K/server ] && mv $K/server $K/server.bak.$B; mv server $K/server
chown -R kkook:kkook $K/data; chmod 700 $K/data
cp $K/server/deploy/kkook.service /etc/systemd/system/kkook.service
systemctl daemon-reload; systemctl enable -q kkook; systemctl restart kkook; sleep 3
curl -fsS http://127.0.0.1:18400/health; echo
mv $K/www $K/www.bak.$B; mv app $K/www; echo "WWW v$(cat $K/www/VERSION) backup=www.bak.$B"
if ! grep -q "^$TMPH" $C; then
  N=$T/Caddyfile; S0=$(sha256sum < $C); cp $C $N
  # 저장소의 블록에 이 서버 공통 tls 설정을 더하고, DNS가 들어오기 전이라 임시 주소만 넣는다
  { echo; sed "1s/.*/$TMPH {\n\ttls {\n\t\tissuer acme {\n\t\t\tdisable_http_challenge\n\t\t}\n\t}/" $K/server/deploy/caddy-block.txt; } >> $N
  caddy validate --config $N --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo CADDY_INVALID; exit 1; }
  L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
  codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve $h:443:127.0.0.1 https://$h/ || true)"; done; }
  A=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
  cp -p $C $C.bak.$B-kkook; cat $N > $C
  if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$A" = "$Z" ]; then echo "CADDY sites=$(echo "$L" | wc -l) same backup=$C.bak.$B-kkook"
  else echo ROLLBACK; diff <(echo "$A") <(echo "${Z:-}") || true; cat $C.bak.$B-kkook > $C; systemctl reload caddy; exit 1; fi
fi
sleep 15; for p in / /api/me /data/ /data/kkook.db /server/ /server/server.js; do curl -s -m 20 -o /dev/null -w "%{http_code} ssl=%{ssl_verify_result} $p\n" https://$TMPH$p || true; done
# 드라이브: 표는 kkook이 만들고, 올리는 일은 rclone 설정이 있는 seoks가 한다. seoks에 sudo 권한을 주지 않으려고 root 서비스가 둘을 이어 준다
cat > /usr/local/sbin/kkook-drive <<'D'
#!/bin/bash
set -euo pipefail
DATA="${KKOOK_DATA:-/opt/game/kkook/data}"; DEST="${KKOOK_DEST:-seoks-drive:AI/Seoks App/꼬옥 기록}"; STATE="${KKOOK_STATE:-/var/lib/kkook-drive/sum}"
cd /; TMP=$(sudo -H -u seoks mktemp -d); trap 'rm -rf "$TMP"' EXIT
sudo -u kkook node --no-warnings /opt/game/kkook/server/export.js "$DATA" "$DATA/export"
sudo -u kkook tar -C "$DATA/export" -cf - . | sudo -u seoks tar --no-same-permissions -C "$TMP" -xf -
SUM=$(cat "$TMP"/*.csv | sha256sum | cut -c1-64); [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$SUM" ] && exit 0
sudo -H -u seoks rclone copy "$TMP" "$DEST" --include '*.csv' --drive-import-formats csv --drive-export-formats csv
mkdir -p "$(dirname "$STATE")"; echo "$SUM" > "$STATE"; echo UPLOADED
D
chmod 755 /usr/local/sbin/kkook-drive
printf '[Unit]\nDescription=꼬옥 기록을 드라이브 시트로\nAfter=network-online.target\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/kkook-drive\nTimeoutStartSec=300\n' > /etc/systemd/system/kkook-drive.service
printf '[Unit]\nDescription=꼬옥 기록 10분마다\n[Timer]\nOnBootSec=5min\nOnUnitActiveSec=10min\n[Install]\nWantedBy=timers.target\n' > /etc/systemd/system/kkook-drive.timer
systemctl daemon-reload
systemctl is-active caddy gugutop nova-ask mongle kkook mongle-0184.timer | tr '\n' ' '; echo; echo INSTALLED
