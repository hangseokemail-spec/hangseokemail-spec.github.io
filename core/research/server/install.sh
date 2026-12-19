#!/bin/bash
# research.seoks.app installer (daily global research sheet, private) - 2026-12-12 hq.
# Run as root on gugutop-aws (Lightsail web terminal):
#   sudo bash /srv/seoks/hub/core/research/server/install.sh              (install, or re-run safely)
#   sudo bash /srv/seoks/hub/core/research/server/install.sh --password   (only change the password)
# What it does (game, Nova, other Caddy blocks, firewall stay as they are):
#   1. folder /srv/seoks/www/research  (owner seoks, group caddy, 2750) - runner job research-sync fills it
#      from the private ledger seoks-ledger research/www
#   2. asks the owner to type a password (hidden). Only a bcrypt hash is kept, in /etc/caddy/research.caddy (root:caddy 640)
#   3. Caddyfile: backup -> one line "import /etc/caddy/research.caddy" -> validate -> reload (443 only, disable_http_challenge)
#   4. shared login core/server/auth/install.sh (checks: 401 login page without the cookie, services alive)
# 2026-12-19 'remember this device 1 year': step 4 runs the shared installer core/server/auth/install.sh
#   (service seoks-auth, 127.0.0.1:8840) which turns this basic_auth into a login page + 1-year cookie.
#   The hash stays in a '# seoks-auth-was:' comment, so re-running this script keeps the password.
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HOST=research.seoks.app
USERNAME=seoks
WWW=/srv/seoks/www/research
SITE=/etc/caddy/research.caddy
CF=/etc/caddy/Caddyfile
ONLY_PW=0; [ "${1:-}" = "--password" ] && ONLY_PW=1
say(){ echo "== $*"; }

if [ "$ONLY_PW" = 0 ]; then
  say "1/4 folder $WWW"
  id seoks >/dev/null 2>&1 || { echo "user seoks missing (runner not installed?)"; exit 1; }
  getent group caddy >/dev/null || { echo "group caddy missing"; exit 1; }
  chmod o+x /srv/seoks 2>/dev/null || true
  install -d -o root -g root -m 755 /srv/seoks/www
  install -d -o seoks -g caddy -m 2750 "$WWW" "$WWW/sheets"
  # first fill now (the runner job keeps it fresh after this)
  SRC=$(ls -d /srv/seoks/repos/*/seoks-ledger@main/research/www 2>/dev/null | head -n1 || true)
  if [ -n "$SRC" ] && [ -f "$SRC/index.html" ]; then
    runuser -u seoks -- python3 -I /srv/seoks/hub/core/research/server/sync.py --src "$SRC" --dst "$WWW" || true
  else
    echo "ledger copy not on server yet - runner job research-sync will fill it within a few minutes"
  fi
  ls -l "$WWW" | head -n 8
fi

say "2/4 password for https://$HOST (user name: $USERNAME)"
if [ "$ONLY_PW" = 1 ] || [ ! -s "$SITE" ] || ! grep -q '\$2[aby]\$' "$SITE"; then
  for try in 1 2 3; do
    read -r -s -p "Type a new password (hidden): " P1; echo
    read -r -s -p "Type it again: " P2; echo
    if [ -z "$P1" ]; then echo "empty - try again"; continue; fi
    if [ "$P1" != "$P2" ]; then echo "not the same - try again"; continue; fi
    break
  done
  [ -n "${P1:-}" ] && [ "$P1" = "${P2:-}" ] || { echo "password not set - stopped"; exit 1; }
  HASH=$(printf '%s\n%s\n' "$P1" "$P1" | caddy hash-password 2>/dev/null | tail -n1 || true)
  case "$HASH" in \$2*) ;; *) HASH=$(caddy hash-password --plaintext "$P1" | tail -n1) ;; esac
  unset P1 P2
  case "$HASH" in \$2*) echo "hash ok (${#HASH} chars)";; *) echo "could not hash password - stopped"; exit 1;; esac
else
  HASH=$(grep -o '\$2[aby]\$[^ ]*' "$SITE" | head -n1); echo "keeping the existing password"
fi

# basic_auth (Caddy 2.8+) or basicauth (older)
V=$(caddy version | grep -o 'v2\.[0-9]*' | head -n1 | cut -d. -f2); [ -n "$V" ] || V=0
if [ "$V" -ge 8 ]; then BA=basic_auth; else BA=basicauth; fi
TMP=$(mktemp /tmp/research.caddy.XXXXXX)
cat > "$TMP" <<EOC
# research.seoks.app - daily global research sheet (private). Written by hub core/research/server/install.sh
$HOST {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	encode gzip
	header {
		Cache-Control "no-cache"
		X-Robots-Tag "noindex, nofollow"
		Referrer-Policy "no-referrer"
		X-Content-Type-Options "nosniff"
		-Server
	}
	handle {
		$BA {
			$USERNAME $HASH
		}
		root * $WWW
		file_server
	}
}
EOC

say "3/4 caddy"
B=$CF.bak.$(date +%m%d-%H%M%S); cp -a "$CF" "$B"; echo "backup: $B"
[ -f "$SITE" ] && cp -a "$SITE" "$SITE.bak.$(date +%m%d-%H%M%S)"
install -o root -g caddy -m 640 "$TMP" "$SITE.new"; rm -f "$TMP"
cp "$CF" /tmp/Caddyfile.research.new
grep -q "^import $SITE" "$CF" || printf '\nimport %s\n' "$SITE" >> /tmp/Caddyfile.research.new
# validate with the new site file in place of the old one
sed "s|^import $SITE\$|import $SITE.new|" /tmp/Caddyfile.research.new > /tmp/Caddyfile.research.check
if caddy validate --config /tmp/Caddyfile.research.check --adapter caddyfile 2>&1 | tail -n 3 | grep -q "Valid configuration"; then
  mv -f "$SITE.new" "$SITE"
  cp /tmp/Caddyfile.research.new "$CF"
  systemctl reload caddy && echo "caddy reloaded"
else
  caddy validate --config /tmp/Caddyfile.research.check --adapter caddyfile 2>&1 | tail -n 5
  rm -f "$SITE.new"; echo "INVALID - nothing changed (backup kept at $B)"; exit 1
fi
rm -f /tmp/Caddyfile.research.new /tmp/Caddyfile.research.check

say "4/4 remember this device for 1 year (shared login for every password site)"
bash /srv/seoks/hub/core/server/auth/install.sh
