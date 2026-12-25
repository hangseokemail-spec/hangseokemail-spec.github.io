#!/bin/bash
# game.seoks.app 주소와 게임별 폴더 만들기. 백업 → 검사 → 다시 읽기 → 기존 주소 비교, 달라지면 되돌림
set -u
C=/etc/caddy/Caddyfile; B=$C.bak.$(date +%m%d-%H%M)-game; N=$(mktemp /tmp/caddy.XXXX)
trap 'rm -f $N' EXIT
grep -q '^game\.seoks\.app' $C && { echo ALREADY; exit 1; }
S0=$(sha256sum < $C)
install -d -m 755 /opt/game /opt/game/kkook /opt/game/kkook/www
install -d -m 700 /opt/game/kkook/data
[ -e /opt/game/kkook/www/index.html ] || cat > /opt/game/kkook/www/index.html <<'H'
<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>꼬옥</title><body style="margin:0;min-height:100vh;display:grid;place-items:center;font:600 20px/1.6 sans-serif;color:#3b3550;background:#fff6ee"><p>꼬옥을 준비하고 있어요</p></body></html>
H
chmod 644 /opt/game/kkook/www/index.html
cp $C $N; cat >> $N <<'K'

# game.seoks.app: one path per game, files in /opt/game/<id>/www, records in /opt/game/<id>/data (never served)
game.seoks.app {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	encode gzip
	header Cache-Control "no-cache"
	redir /kkook /kkook/ 308
	handle_path /kkook/* {
		root * /opt/game/kkook/www
		file_server {
			hide .*
		}
	}
	handle {
		respond "Not found" 404
	}
}
K
caddy validate --config $N --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo INVALID; exit 1; }
sites(){ grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | grep -v '^game\.seoks' | sort; }
codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve $h:443:127.0.0.1 https://$h/)"; done; }
L=$(sites); echo "sites $(echo "$L" | wc -l)"; A=$(codes)
[ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
cp -p $C $B; cat $N > $C
if systemctl reload caddy && sleep 4 && D=$(codes) && [ "$A" = "$D" ]; then echo "RELOADED backup=$B"; echo "$D" | column -c 150
else echo ROLLBACK; diff <(echo "$A") <(echo "${D:-}"); cat $B > $C; systemctl reload caddy; exit 1; fi
sleep 15; curl -s -m 20 -o /dev/null -w 'game /kkook/ %{http_code} ssl=%{ssl_verify_result}\n' https://game.seoks.app/kkook/
systemctl is-active caddy gugutop nova-ask mongle mongle-0184.timer | tr '\n' ' '; echo
