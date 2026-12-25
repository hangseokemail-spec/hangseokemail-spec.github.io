#!/bin/bash
# Radar earnings-call interpretation API installer (order O-hq-radar-v2, 2026-12-08). Run as root on gugutop-aws:
#   sudo bash /srv/seoks/hub/core/radar/server/install.sh            (install / re-run safely)
#   sudo bash /srv/seoks/hub/core/radar/server/install.sh --no-caddy  (skip the Caddy step)
# What it does (nothing else is touched — game, Nova, other Caddy blocks, firewall stay as they are):
#   1. group seoks-rq, system user seoks-radar (nologin); runner user seoks joins seoks-rq
#   2. data dir /srv/seoks/state/radar-data/{radar/calls_in,radar/calls_ko,radar/qa_cache,.state}  (seoks-radar:seoks-rq 2770)
#      (the runner job radar-sync copies private ledger files in, and saved interpretations back to the ledger)
#   3. /usr/local/sbin/seoks-radar-keys: copies ONLY the ANTHROPIC_API_KEY and ANTHROPIC_API_KEY_B lines of /etc/seoks/secrets.env
#      to /run/seoks-radar/keys.env (owner seoks-radar, 0400) — values never printed; seoks-radar-keys.path restarts the
#      service when the key values change (ExecStartPre=+ re-copies). A first, B on 401/403/429/no credit (12/17 shared-key rule)
#   4. systemd seoks-radar-api.service: 127.0.0.1:8830, --gate (password hash check, signed cookie), Restart=always,
#      restarts every 6h to pick up hub code, MemoryMax 80M
#   5. Caddy: backup -> append block radar.3-34-169-45.sslip.io (443 only, disable_http_challenge) -> validate -> reload
#      seoks.app/api/radar/* reaches it through the Cloudflare Pages function (hub core/radar/cf_functions)
#   6. checks: local /api/radar/health, https health, 401 without cookie, systemctl is-active caddy gugutop nova-ask seoks-radar-api
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
NO_CADDY=0; [ "${1:-}" = "--no-caddy" ] && NO_CADDY=1
HUB=/srv/seoks/hub
APP=$HUB/core/radar/qa_api.py
D=/srv/seoks/state/radar-data
HOST=radar.3-34-169-45.sslip.io
PORT=8830   # port ledger: core/runner/ports.md
say(){ echo "== $*"; }

say "0/6 checks"
[ -f "$APP" ] || { echo "missing $APP (hub not pulled yet?)"; exit 1; }
python3 -m py_compile "$APP" "$HUB/core/radar/qa_check.py" && echo "qa_api.py syntax ok"
if ss -ltnH "sport = :$PORT" | grep -q . && ! systemctl is-active -q seoks-radar-api 2>/dev/null; then
  echo "port $PORT is used by something else:"; ss -ltnpH "sport = :$PORT"; exit 1
fi

say "1/6 user and group"
getent group seoks-rq >/dev/null || groupadd --system seoks-rq
id seoks-radar >/dev/null 2>&1 || useradd --system --gid seoks-rq --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin seoks-radar
id seoks >/dev/null 2>&1 && usermod -aG seoks-rq seoks
id seoks | grep -q seoks-rq && echo 'seoks in seoks-rq: yes' || echo 'seoks in seoks-rq: NO'

say "2/6 data dir $D"
chmod o+x /srv/seoks /srv/seoks/state 2>/dev/null || true
install -d -o seoks-radar -g seoks-rq -m 2770 "$D" "$D/radar" "$D/radar/calls_in" "$D/radar/calls_ko" "$D/radar/qa_cache" "$D/.state"
chmod 2700 "$D/.state"   # cookie secret + daily counter: service only
ls -ld "$D" "$D/radar/qa_cache" "$D/.state"

say "3/6 key helper"
# 12/17 shared-key rule (hub core/WIKI.md 3): take BOTH ANTHROPIC_API_KEY and ANTHROPIC_API_KEY_B (nova style).
# The service tries A first and moves to B on 401/403/429/no credit. Values are never printed.
cat > /usr/local/sbin/seoks-radar-keys <<'EOK'
#!/bin/sh
# copy only ANTHROPIC_API_KEY / ANTHROPIC_API_KEY_B lines of /etc/seoks/secrets.env to /run/seoks-radar/keys.env (0400 seoks-radar).
D=/run/seoks-radar; F=$D/keys.env; S=/etc/seoks/secrets.env
umask 077
mkdir -p "$D"; chown seoks-radar:seoks-rq "$D"; chmod 750 "$D"
T=$(mktemp "$D/.k.XXXXXX")
for N in ANTHROPIC_API_KEY ANTHROPIC_API_KEY_B; do
  V=$(sed -n "s/^$N=//p" "$S" 2>/dev/null | tail -n1 | tr -d '\r\042\047')
  [ -n "$V" ] && printf '%s=%s\n' "$N" "$V" >> "$T"
done
chown seoks-radar:seoks-rq "$T"; chmod 400 "$T"
if [ -f "$F" ] && cmp -s "$T" "$F"; then rm -f "$T"; exit 0; fi
mv -f "$T" "$F"
rm -f "$D/key"   # old single-key file (before 12/17)
exit 0
EOK
chmod 755 /usr/local/sbin/seoks-radar-keys
# 12/24: other jobs re-set permissions on secrets.env about once a minute, which also fires PathChanged.
# Restart only when the key values really changed (an unconditional restart cut answers off with 502).
cat > /usr/local/sbin/seoks-radar-keys-apply <<'EOK'
#!/bin/sh
F=/run/seoks-radar/keys.env
A=$(sha256sum < "$F" 2>/dev/null)
/usr/local/sbin/seoks-radar-keys
[ "$A" = "$(sha256sum < "$F" 2>/dev/null)" ] || systemctl restart seoks-radar-api.service
EOK
chmod 755 /usr/local/sbin/seoks-radar-keys-apply
# old single-key helper/units (before 12/17) -> off
systemctl disable --now seoks-radar-key.path >/dev/null 2>&1 || true
rm -f /etc/systemd/system/seoks-radar-key.path /etc/systemd/system/seoks-radar-key.service /usr/local/sbin/seoks-radar-key
/usr/local/sbin/seoks-radar-keys
grep -q '^ANTHROPIC_API_KEY=' /run/seoks-radar/keys.env && echo "ANTHROPIC_API_KEY: set" || echo "ANTHROPIC_API_KEY: EMPTY"
grep -q '^ANTHROPIC_API_KEY_B=' /run/seoks-radar/keys.env && echo "ANTHROPIC_API_KEY_B: set" || echo "ANTHROPIC_API_KEY_B: EMPTY (no fallback key)"

say "4/6 systemd units"
cat > /etc/systemd/system/seoks-radar-api.service <<EOS
[Unit]
Description=Seoks radar earnings-call interpretation API (127.0.0.1:$PORT, password gate)
After=network.target

[Service]
User=seoks-radar
Group=seoks-rq
UMask=0007
RuntimeDirectory=seoks-radar
RuntimeDirectoryMode=0750
RuntimeDirectoryPreserve=yes
ExecStartPre=+/usr/local/sbin/seoks-radar-keys
EnvironmentFile=-/run/seoks-radar/keys.env
ExecStart=/usr/bin/python3 -I $APP --ledger $D --port $PORT --state $D/.state --gate --cap 300
Restart=always
RestartSec=3
RuntimeMaxSec=6h
MemoryMax=80M
Nice=5

[Install]
WantedBy=multi-user.target
EOS
cat > /etc/systemd/system/seoks-radar-keys.path <<'EOS'
[Unit]
Description=Restart the radar API when /etc/seoks/secrets.env changes (shared Claude keys A/B)
[Path]
PathChanged=/etc/seoks/secrets.env
[Install]
WantedBy=multi-user.target
EOS
cat > /etc/systemd/system/seoks-radar-keys.service <<'EOS'
[Unit]
Description=Re-read shared Claude keys for the radar API (restart only when they changed)
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-radar-keys-apply
EOS
systemctl daemon-reload
systemctl enable --now seoks-radar-keys.path >/dev/null
systemctl enable seoks-radar-api >/dev/null
systemctl restart seoks-radar-api
sleep 2
systemctl is-active seoks-radar-api && systemctl is-enabled seoks-radar-api

say "5/6 caddy"
if [ "$NO_CADDY" = 1 ]; then echo "skipped (--no-caddy)";
elif grep -q "^$HOST" /etc/caddy/Caddyfile; then echo "block for $HOST already there";
else
  cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak.$(date +%m%d-%H%M%S)
  cp /etc/caddy/Caddyfile /tmp/Caddyfile.radar.new
  cat >> /tmp/Caddyfile.radar.new <<EOC

$HOST {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	encode gzip
	header Cache-Control "no-store"
	reverse_proxy 127.0.0.1:$PORT {
		header_up X-Real-IP {remote_host}
	}
}
EOC
  caddy validate --config /tmp/Caddyfile.radar.new --adapter caddyfile 2>&1 | tail -1
  cp /tmp/Caddyfile.radar.new /etc/caddy/Caddyfile && systemctl reload caddy && echo "caddy reloaded"
fi

say "6/6 checks"
curl -s -o /dev/null -w "local health %{http_code}\n" http://127.0.0.1:$PORT/api/radar/health
curl -s -o /dev/null -w "local qa without cookie %{http_code} (want 401)\n" "http://127.0.0.1:$PORT/api/radar/qa?call=NVDA-FY2027Q3&n=1"
curl -s -o /dev/null -w "local wealth/claude without cookie %{http_code} (want 401)\n" -X POST -H "content-type: application/json" -d '{"messages":[]}' "http://127.0.0.1:$PORT/api/wealth/claude"
sleep 15
curl -s -o /dev/null -w "https health %{http_code} ssl=%{ssl_verify_result}\n" https://$HOST/api/radar/health || true
for s in caddy gugutop nova-ask seoks-radar-api; do printf '%s: ' $s; systemctl is-active $s || true; done
echo "done. The runner job radar-sync fills $D within 30 minutes (kick: core/runner/kick/radar-sync.txt)."
