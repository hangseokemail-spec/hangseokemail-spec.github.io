#!/bin/bash
# 꼬옥 주소: addr = kkook.seoks.app 열기, move = game.seoks.app/kkook/ 을 새 주소로 넘기는 한 장으로 바꾸기
# 둘 다 Caddyfile을 백업하고 검사한 뒤 다시 읽히며, 다른 주소의 응답이 달라지면 되돌린다
set -euo pipefail
C=/etc/caddy/Caddyfile; K=/opt/game/kkook; B=$C.bak.$(date +%m%d-%H%M%S)-kkook-$1; N=$(mktemp); trap 'rm -f $N' EXIT; S0=$(sha256sum < $C)
case $1 in
addr) sed 's/^kkook\.3-34-169-45\.sslip\.io {$/kkook.seoks.app, kkook.3-34-169-45.sslip.io {/' $C > $N;;
move) curl -fsS https://kkook.seoks.app/api/me | grep -q '"kkook":1' || { echo NEW_ADDR_NOT_READY; exit 1; }
  install -d -m 755 $K/move; install -m 644 $K/server/move/index.html $K/move/index.html
  awk '/^game\.seoks\.app /{g=1} g&&/root \* \/opt\/game\/kkook\/www$/{sub(/www$/,"move")} {print} /^}/{g=0}' $C > $N;;
*) exit 2;;
esac
diff $C $N && { echo NO_CHANGE; exit 1; }
caddy validate --config $N --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo INVALID; exit 1; }
L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve $h:443:127.0.0.1 https://$h/ || true)"; done; }
A=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
cp -p $C $B; cat $N > $C
if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$A" = "$Z" ]; then echo "OK $1 sites=$(echo "$L" | wc -l) same backup=$B"
else echo ROLLBACK; diff <(echo "$A") <(echo "${Z:-}") || true; cat $B > $C; systemctl reload caddy; exit 1; fi
