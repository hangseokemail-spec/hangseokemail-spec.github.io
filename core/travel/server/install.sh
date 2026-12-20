#!/bin/bash
# Seoks travel MCP server installer (2026-12-18, project "travel review app"). Run as root on gugutop-aws:
#   sudo bash /srv/seoks/hub/core/travel/server/install.sh            (install / re-run safely)
#   sudo bash /srv/seoks/hub/core/travel/server/install.sh --no-caddy (skip the Caddy step)
#   sudo bash /srv/seoks/hub/core/travel/server/install.sh --public   (2026-12-20 plan-only public app: no password door,
#       no family records or photos served, photo inbox timer off; AI / saved courses still need the owner key)
# What it does (nothing else is touched):
#   1. system user seoks-travel (nologin)
#   2. /usr/local/sbin/seoks-travel-key: root copies ONLY the DATA_GO_KR_KEY, KAKAO_REST_KEY and (optional, 12/18)
#      AGODA_SITE_ID, AGODA_API_KEY, AGODA_ENDPOINT lines of
#      /etc/seoks/secrets.env to /run/seoks-travel/ (owner seoks-travel, 0400). Values are never printed.
#   3. systemd: seoks-travel-mcp.service (127.0.0.1:8850), seoks-travel-key.path watches secrets.env
#   4. Caddy: backup -> block 'travel.seoks.app, travel-api.3-34-169-45.sslip.io' (443 only) -> validate -> reload
#      (an old sslip-only block gets travel.seoks.app added to its first line; DNS: A -> 3.34.169.45, proxy off)
#   2b. family app data: /usr/local/sbin/seoks-travel-sync copies private ledger travel/ to /var/lib/seoks-travel/private (timer 30min)
#   2c. photos (12/18): seoks-travel-photos.timer runs photo_inbox.py as user seoks (rclone seoks-drive:) every 6h,
#       reading Drive 'AI/<travel photo inbox>' (iPhone shortcut, every 2 weeks) and Takeout/*.zip once ->
#       /var/lib/seoks-travel-inbox (seoks:seoks-travel 2750). libheif-examples converts HEIC from Takeout.
#   5. checks: local /health, https /health, probe of each tool (ok / reason only)
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
NO_CADDY=0; PUBLIC=0
for A_ in "$@"; do case "$A_" in --no-caddy) NO_CADDY=1 ;; --public) PUBLIC=1 ;; esac; done
# keep public mode once set (re-running without --public does not lock the app again; remove the file to go back)
[ "$PUBLIC" = 1 ] && { mkdir -p /etc/seoks; touch /etc/seoks/travel-public; }
[ -f /etc/seoks/travel-public ] && PUBLIC=1
PUBFLAG=""; [ "$PUBLIC" = 1 ] && PUBFLAG="--public"
HUB=/srv/seoks/hub
APP=$HUB/core/travel/mcp_server.py
HOST=travel.seoks.app
OLD=travel-api.3-34-169-45.sslip.io   # kept as a second address
PORT=8850   # port ledger: core/runner/ports.md
U=seoks-travel
say(){ echo "== $*"; }

say "0/5 checks"
[ -f "$APP" ] || { echo "missing $APP (hub not pulled yet? wait a minute and re-run)"; exit 1; }
python3 -m py_compile "$APP" && echo "mcp_server.py syntax ok"
if ss -ltnH "sport = :$PORT" | grep -q . && ! systemctl is-active -q seoks-travel-mcp 2>/dev/null; then
  echo "port $PORT is used by something else:"; ss -ltnpH "sport = :$PORT"; exit 1
fi

say "1/5 user"
id $U >/dev/null 2>&1 || useradd --system --user-group --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin $U
id $U

say "2/5 key helper"
cat > /usr/local/sbin/seoks-travel-key <<'KEOF'
#!/bin/sh
# copy only the travel keys (TourAPI, Kakao, optional Agoda) to /run/seoks-travel (0400 seoks-travel). Never prints values.
D=/run/seoks-travel; S=/etc/seoks/secrets.env
umask 077
mkdir -p "$D"; chown seoks-travel:seoks-travel "$D"; chmod 750 "$D"
for N in DATA_GO_KR_KEY KAKAO_REST_KEY KAKAO_JS_KEY AGODA_SITE_ID AGODA_API_KEY AGODA_ENDPOINT ANTHROPIC_API_KEY ANTHROPIC_API_KEY_B TRAVEL_ROUTINE_TOKEN; do
  V=$(sed -n "s/^$N=//p" "$S" 2>/dev/null | tail -n1 | tr -d '\r\042\047')
  T=$(mktemp "$D/.k.XXXXXX"); printf '%s' "$V" > "$T"; chown seoks-travel:seoks-travel "$T"; chmod 400 "$T"
  if [ -f "$D/$N" ] && cmp -s "$T" "$D/$N"; then rm -f "$T"; else mv -f "$T" "$D/$N"; fi
done
exit 0
KEOF
chmod 755 /usr/local/sbin/seoks-travel-key
/usr/local/sbin/seoks-travel-key
for N in DATA_GO_KR_KEY KAKAO_REST_KEY; do
  [ -s /run/seoks-travel/$N ] && echo "$N: set" || echo "$N: EMPTY (add with: sudo seoks-secret $N)"
done
[ -s /run/seoks-travel/TRAVEL_ROUTINE_TOKEN ] && echo "TRAVEL_ROUTINE_TOKEN: set (course requests wake the scheduled task at once)" || echo "TRAVEL_ROUTINE_TOKEN: EMPTY (course requests wait for the hourly run; add with: sudo seoks-secret TRAVEL_ROUTINE_TOKEN)"
[ -s /run/seoks-travel/ANTHROPIC_API_KEY ] && echo "ANTHROPIC_API_KEY: set (course/stay recommendations in the app)" || echo "ANTHROPIC_API_KEY: EMPTY (app recommendations stay off)"
for N in KAKAO_JS_KEY AGODA_SITE_ID AGODA_API_KEY AGODA_ENDPOINT; do
  [ -s /run/seoks-travel/$N ] && echo "$N: set" || echo "$N: not set (optional - agoda_rates stays hidden until AGODA_SITE_ID and AGODA_API_KEY are set)"
done

say "2b/5 family data (private ledger travel/ -> /var/lib/seoks-travel/private)"
cat > /usr/local/sbin/seoks-travel-sync <<'SEOF'
#!/bin/sh
# copy the private ledger folder travel/ (photos, seed, gate hash) to the app's private dir. Never prints contents.
SRC=$(ls -d /srv/seoks/repos/*/seoks-ledger@main/travel 2>/dev/null | head -n1)
DST=/var/lib/seoks-travel/private
[ -n "$SRC" ] && [ -f "$SRC/seed.json" ] || { echo "ledger travel/ not found yet"; exit 0; }
mkdir -p "$DST"
if command -v rsync >/dev/null 2>&1; then rsync -a --delete "$SRC/" "$DST/"; else cp -a "$SRC/." "$DST/"; fi
chown -R seoks-travel:seoks-travel /var/lib/seoks-travel
chmod -R go-rwx /var/lib/seoks-travel
exit 0
SEOF
chmod 755 /usr/local/sbin/seoks-travel-sync
mkdir -p /var/lib/seoks-travel
id $U >/dev/null && /usr/local/sbin/seoks-travel-sync
[ -f /var/lib/seoks-travel/private/seed.json ] && echo "private data: $(ls /var/lib/seoks-travel/private/photos 2>/dev/null | wc -l) photo files, seed ok" || echo "private data: NOT YET (the runner pulls seoks-ledger every few minutes; re-run later)"

say "2c/5 photo inbox (Drive -> trips found from photos)"
IN=/var/lib/seoks-travel-inbox
if id seoks >/dev/null 2>&1 && command -v rclone >/dev/null 2>&1; then
  command -v heif-dec >/dev/null 2>&1 || command -v heif-convert >/dev/null 2>&1 || \
    (DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libheif-examples >/dev/null 2>&1 && echo "libheif-examples installed") || echo "libheif-examples: install failed (HEIC photos skipped)"
  python3 -c "import PIL" 2>/dev/null || (DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-pil >/dev/null 2>&1 && echo "python3-pil installed") || true
  mkdir -p "$IN/photos"; chown -R seoks:seoks-travel "$IN"; chmod 2750 "$IN" "$IN/photos"
  cat > /etc/systemd/system/seoks-travel-photos.service <<UEOF
[Unit]
Description=Find trips from family photos on Drive (photo inbox + Takeout)
After=network-online.target

[Service]
Type=oneshot
User=seoks
Group=seoks-travel
UMask=0027
Environment=HOME=/srv/seoks/home
Nice=10
TimeoutStartSec=4h
ExecStartPre=+-/bin/chown seoks:seoks /srv/seoks/home/.config/rclone/rclone.conf
ExecStart=/usr/bin/python3 -I $HUB/core/travel/server/photo_inbox.py --out $IN
UEOF
  cat > /etc/systemd/system/seoks-travel-photos.timer <<'UEOF'
[Unit]
Description=Look for new travel photos every 6 hours

[Timer]
OnBootSec=10min
OnUnitActiveSec=6h
Persistent=true

[Install]
WantedBy=timers.target
UEOF
  # saved course sets (app 'crs_' docs) -> files here (seoks-travel:seoks-travel 2770; the Drive job runs as seoks with group seoks-travel) -> Drive every 30 min
  CD=/var/lib/seoks-travel-courses
  mkdir -p "$CD/res"; chown seoks-travel:seoks-travel "$CD" "$CD/res"; chmod 2770 "$CD" "$CD/res"
  cat > /etc/systemd/system/seoks-travel-courses.service <<UEOF
[Unit]
Description=Travel course queue and saved courses <-> Drive

[Service]
Type=oneshot
User=seoks
Group=seoks-travel
UMask=0007
Environment=HOME=/srv/seoks/home
TimeoutStartSec=10min
ExecStartPre=+-/bin/chown seoks:seoks /srv/seoks/home/.config/rclone/rclone.conf
ExecStart=/usr/bin/python3 -I $HUB/core/travel/server/photo_inbox.py --courses
UEOF
  cat > /etc/systemd/system/seoks-travel-courses.timer <<'UEOF'
[Unit]
Description=Travel course queue <-> Drive every 2 minutes

[Timer]
OnBootSec=3min
OnUnitActiveSec=2min
AccuracySec=20s

[Install]
WantedBy=timers.target
UEOF
  PHOTOS_OK=1
else
  echo "photo inbox: user seoks or rclone missing - skipped"; PHOTOS_OK=0
fi

say "3/5 systemd units"
cat > /etc/systemd/system/seoks-travel-mcp.service <<UEOF
[Unit]
Description=Seoks travel MCP server (TourAPI + Kakao, 127.0.0.1:$PORT)
After=network-online.target
Wants=network-online.target

[Service]
User=$U
Group=$U
RuntimeDirectory=seoks-travel
RuntimeDirectoryMode=0750
RuntimeDirectoryPreserve=yes
StateDirectory=seoks-travel
ExecStartPre=+/usr/local/sbin/seoks-travel-key
ExecStart=/usr/bin/python3 -I $APP serve --host 127.0.0.1 --port $PORT --key-dir /run/seoks-travel --state /var/lib/seoks-travel --private /var/lib/seoks-travel/private --inbox /var/lib/seoks-travel-inbox --courses /var/lib/seoks-travel-courses $PUBFLAG
Restart=always
RestartSec=3
# restart every 6h so hub code updates are picked up
RuntimeMaxSec=6h
MemoryMax=200M
Nice=5
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=-/var/lib/seoks-travel-courses
ProtectHome=yes
PrivateTmp=yes
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=multi-user.target
UEOF
cat > /etc/systemd/system/seoks-travel-key.service <<'UEOF'
[Unit]
Description=Copy travel API keys for the travel MCP server

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-travel-key
UEOF
cat > /etc/systemd/system/seoks-travel-key.path <<'UEOF'
[Unit]
Description=Watch /etc/seoks/secrets.env for travel API key changes

[Path]
PathChanged=/etc/seoks/secrets.env
Unit=seoks-travel-key.service

[Install]
WantedBy=multi-user.target
UEOF
cat > /etc/systemd/system/seoks-travel-sync.service <<'UEOF'
[Unit]
Description=Copy private travel family data from the ledger checkout

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-travel-sync
UEOF
cat > /etc/systemd/system/seoks-travel-sync.timer <<'UEOF'
[Unit]
Description=Sync private travel data every 30 minutes

[Timer]
OnBootSec=3min
OnUnitActiveSec=30min

[Install]
WantedBy=timers.target
UEOF
systemctl daemon-reload
systemctl enable --now seoks-travel-sync.timer >/dev/null
if [ "$PUBLIC" = 1 ]; then
  systemctl disable --now seoks-travel-photos.timer >/dev/null 2>&1 || true; echo "public mode: photo inbox timer off (family trips live in the album now)"
else
  [ "${PHOTOS_OK:-0}" = 1 ] && systemctl enable --now seoks-travel-photos.timer >/dev/null && systemctl start --no-block seoks-travel-photos.service && echo "photo inbox: first run started (journalctl -u seoks-travel-photos)"
fi
[ "${PHOTOS_OK:-0}" = 1 ] && systemctl enable --now seoks-travel-courses.timer >/dev/null && echo "course queue <-> Drive: timer on (2 min)"
systemctl enable --now seoks-travel-key.path >/dev/null
systemctl enable seoks-travel-mcp >/dev/null
systemctl restart seoks-travel-mcp
sleep 2
systemctl is-active seoks-travel-mcp
curl -fsS "http://127.0.0.1:$PORT/health" && echo

if [ "$NO_CADDY" = 0 ]; then
  say "4/5 Caddy block $HOST"
  CF=/etc/caddy/Caddyfile
  if grep -q "^$HOST" "$CF"; then
    if sed -n "/^$HOST/,/^}/p" "$CF" | grep -q "max_size 64KB"; then
      B=$CF.bak.$(date +%m%d-%H%M%S); cp -a "$CF" "$B"; echo "backup: $B"
      sed "/^$HOST/,/^}/ s/max_size 64KB/max_size 10MB/" "$CF" > /tmp/Caddyfile.new
      if caddy validate --config /tmp/Caddyfile.new --adapter caddyfile 2>&1 | tail -n 3 | grep -q "Valid configuration"; then
        cp /tmp/Caddyfile.new "$CF"; systemctl reload caddy; echo "caddy: body limit 10MB for photo uploads, reloaded"
      else echo "INVALID - Caddyfile NOT changed (backup kept at $B)"; fi
    else
      echo "block already in Caddyfile - skip"
    fi
  else
    B=$CF.bak.$(date +%m%d-%H%M%S); cp -a "$CF" "$B"; echo "backup: $B"
    if grep -q "^$OLD {\$" "$CF"; then
      echo "adding $HOST to the existing $OLD block"
      sed "s/^$OLD {\$/$HOST, $OLD {/" "$CF" > /tmp/Caddyfile.new
    else
    cp "$CF" /tmp/Caddyfile.new
    cat >> /tmp/Caddyfile.new <<CEOF

# Seoks travel MCP server (2026-12-18) - hub core/travel/mcp_server.py
$HOST, $OLD {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	request_body {
		max_size 10MB
	}
	header -Server
	reverse_proxy 127.0.0.1:$PORT
}
CEOF
    fi
    if caddy validate --config /tmp/Caddyfile.new --adapter caddyfile 2>&1 | tail -n 3 | grep -q "Valid configuration"; then
      cp /tmp/Caddyfile.new "$CF"; systemctl reload caddy; echo "caddy reloaded"
    else
      caddy validate --config /tmp/Caddyfile.new --adapter caddyfile 2>&1 | tail -n 5
      echo "INVALID - Caddyfile NOT changed (backup kept at $B)"; exit 1
    fi
  fi
  say "5/5 https check (waits up to 60s for the certificate)"
  for i in 1 2 3 4 5 6; do
    sleep 10
    if curl -fsS "https://$HOST/health" 2>/dev/null; then echo; echo "https ok ($HOST)"; curl -s -o /dev/null -w "old address $OLD: %{http_code}\n" "https://$OLD/health"; break; fi
    echo "waiting for certificate ($i)"
  done
fi

say "tool probe (ok or reason; key values are never shown)"
curl -sS "http://127.0.0.1:$PORT/health?probe=1"; echo
say "services"
systemctl is-active caddy gugutop seoks-travel-mcp || true
echo "done. app: https://$HOST/ ($([ "$PUBLIC" = 1 ] && echo public plan-only || echo password door))   connector URL: https://$HOST/mcp"
echo "if KAKAO_REST_KEY is EMPTY: sudo seoks-secret KAKAO_REST_KEY   (then: curl -s 'http://127.0.0.1:$PORT/health?probe=1')"
