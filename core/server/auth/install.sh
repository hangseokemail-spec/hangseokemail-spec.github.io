#!/bin/bash
# seoks-auth: every password-locked site on this server remembers the same device for 1 year (2026-12-19 hq/B).
# Run as root on gugutop-aws (Lightsail web terminal):
#   sudo bash /srv/seoks/hub/core/server/auth/install.sh                         (install / re-run safely)
#   sudo bash /srv/seoks/hub/core/server/auth/install.sh --password album.seoks.app   (change one site's password;
#        every device of that site has to log in again)
#   sudo bash /srv/seoks/hub/core/server/auth/install.sh --update                (only refresh the login service code;
#        Caddy is not touched, devices stay logged in, the old code is put back if it does not start)
# What it does:
#   1. read-only scan of /etc/caddy (Caddyfile + imported files) for basic_auth blocks - nothing inside the sites is read
#   2. full backup of /etc/caddy -> /root/caddy-backup-seoksauth-<time>.tgz
#   3. service seoks-auth (127.0.0.1:8840, nobody:caddy) - login page + signed cookie per site (1 year, HttpOnly, Secure)
#   4. each basic_auth block -> forward_auth 127.0.0.1:8840 (the old user/hash kept as a comment, same password)
#      + internal password check block 127.0.0.1:8841 (/etc/caddy/seoks-auth/check.caddy)
#   5. caddy validate -> reload -> checks. Any failure: /etc/caddy is put back from the backup and caddy reloaded.
# Output is English only (the Lightsail web terminal cannot show Korean).
set -uo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HUB=/srv/seoks/hub/core/server/auth
STATE=/etc/caddy/seoks-auth
CF=/etc/caddy/Caddyfile
APORT=8840; PWPORT=8841      # port ledger: core/runner/ports.md
TS=$(date +%m%d-%H%M%S)
BK=/root/caddy-backup-seoksauth-$TS.tgz
CC="python3 -I $HUB/caddy_convert.py"
say(){ echo "== $*"; }
command -v caddy >/dev/null || { echo "caddy not found"; exit 1; }
V=$(caddy version | grep -o 'v2\.[0-9]*' | head -n1 | cut -d. -f2); [ -n "$V" ] || V=0
if [ "$V" -ge 8 ]; then BA=basic_auth; else BA=basicauth; fi

rollback(){
  echo "!! $1 - putting /etc/caddy back from $BK"
  tar -xzf "$BK" -C / && systemctl reload caddy && echo "caddy restored and reloaded (nothing changed)"
  exit 1
}

if [ "${1:-}" = "--update" ]; then
  P=/opt/seoks-auth/seoks_auth.py
  [ -f "$P" ] || { echo "seoks-auth is not installed - run without --update"; exit 1; }
  python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1], encoding="utf-8").read())' "$HUB/seoks_auth.py" || { echo "new code is broken - nothing changed"; exit 1; }
  cp -a "$P" "$P.old"
  install -o root -g root -m 644 "$HUB/seoks_auth.py" "$P"
  systemctl restart seoks-auth; sleep 2
  A=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$APORT/healthz")
  if [ "$A" != 204 ]; then cp -a "$P.old" "$P"; systemctl restart seoks-auth; echo "did not start ($A) - old code is back, nothing changed"; exit 1; fi
  echo "done. research.seoks.app now uses the same password as the other finance apps."
  exit 0
fi

if [ "${1:-}" = "--password" ]; then
  HOST="${2:-}"; [ -n "$HOST" ] || { echo "usage: --password <host>"; exit 1; }
  tar -czf "$BK" -C / etc/caddy
  for try in 1 2 3; do
    read -r -s -p "New password for $HOST (hidden): " P1; echo
    read -r -s -p "Type it again: " P2; echo
    [ -n "$P1" ] && [ "$P1" = "$P2" ] && break
    echo "empty or not the same - try again"; P1=
  done
  [ -n "${P1:-}" ] || { echo "password not set - stopped"; exit 1; }
  HASH=$(caddy hash-password --plaintext "$P1" | tail -n1); unset P1 P2
  case "$HASH" in \$2*) ;; *) echo "could not hash - stopped"; exit 1;; esac
  $CC set-hash "$HOST" "$HASH" --ba "$BA" || exit 1
  caddy validate --config "$CF" --adapter caddyfile >/dev/null 2>&1 || rollback "invalid config"
  systemctl reload caddy || rollback "reload failed"
  echo "done. $HOST has the new password; every device logs in again once."
  exit 0
fi

say "1/5 scan (read only)"
$CC scan; RC=$?
[ "$RC" = 0 ] || { echo "no password-locked site found - nothing to do"; exit 0; }

say "2/5 backup"
tar -czf "$BK" -C / etc/caddy && echo "backup: $BK"

say "3/5 login service seoks-auth"
install -d -o root -g caddy -m 750 "$STATE"
if [ ! -s "$STATE/pepper" ]; then (umask 077; T=$(mktemp "$STATE/pepper.XXXXXX"); head -c 32 /dev/urandom | base64 > "$T"; chown root:caddy "$T"; chmod 640 "$T"; mv -f "$T" "$STATE/pepper"); fi
chown root:caddy "$STATE/pepper"; chmod 640 "$STATE/pepper"
install -d -o root -g root -m 755 /opt/seoks-auth
install -o root -g root -m 644 "$HUB/seoks_auth.py" /opt/seoks-auth/seoks_auth.py
# the 12/14 research-only service (never installed, but in case) used the same port
if systemctl list-unit-files research-auth.service >/dev/null 2>&1 && systemctl cat research-auth >/dev/null 2>&1; then
  systemctl disable --now research-auth >/dev/null 2>&1; echo "old research-auth stopped"
fi
cat > /etc/systemd/system/seoks-auth.service <<EOS
[Unit]
Description=seoks-auth - password sites remember the same device for 1 year
After=network.target
[Service]
User=nobody
Group=caddy
Environment=SA_PORT=$APORT SA_PWCHECK=http://127.0.0.1:$PWPORT SA_STATE=$STATE
ExecStart=/usr/bin/python3 -I /opt/seoks-auth/seoks_auth.py
Restart=always
MemoryMax=60M
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
[Install]
WantedBy=multi-user.target
EOS
systemctl daemon-reload
systemctl enable seoks-auth >/dev/null 2>&1

say "4/5 caddy: basic_auth -> forward_auth"
$CC apply --ba "$BA" || rollback "convert failed"
systemctl restart seoks-auth; sleep 1
systemctl is-active --quiet seoks-auth || rollback "seoks-auth did not start (journalctl -u seoks-auth -n 20)"
OUT=$(caddy validate --config "$CF" --adapter caddyfile 2>&1); echo "$OUT" | grep -q "Valid configuration" || { echo "$OUT" | tail -n 5; rollback "invalid config"; }
systemctl reload caddy || rollback "caddy reload failed"
echo "caddy reloaded"

say "5/5 checks"
A=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$APORT/healthz"); echo "seoks-auth: $A (want 204)"
[ "$A" = 204 ] || rollback "seoks-auth cannot read its settings"
FAIL=0
for ID in $(python3 -c "import json;print(' '.join(sorted({s['id'] for s in json.load(open('$STATE/sites.json'))['sites'].values()})))"); do
  P=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PWPORT/$ID"); echo "password check $ID without password: $P (want 401)"
  [ "$P" = 401 ] || FAIL=1
done
for H in $(python3 -c "import json;print(' '.join(sorted(json.load(open('$STATE/sites.json'))['sites'])))"); do
  case "$H" in *.*) ;; *) continue;; esac
  R=""
  for i in 1 2 3; do
    R=$(curl -s -o /dev/null -D - --max-time 10 --resolve "$H:443:127.0.0.1" "https://$H/" | tr -d '\r' | awk 'NR==1{c=$2} tolower($1)=="x-seoks-auth:"{m=$2} END{print c" "m}')
    case "$R" in "401 login") break;; esac; sleep 5
  done
  echo "https://$H/ without cookie: $R (want 401 login)"
  case "$R" in "401 login") ;; *) FAIL=1;; esac
done
[ "$FAIL" = 0 ] || rollback "a site did not show the new login page"
for s in caddy seoks-auth gugutop nova-ask; do printf '%s: ' $s; systemctl is-active $s 2>/dev/null || true; done
echo "done. On the iPad open each site, type the password once - this device is remembered for 1 year."
echo "logout on a site: https://<site>/__seoks_auth/logout   backup kept: $BK"
