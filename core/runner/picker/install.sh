#!/bin/bash
# Picker request API installer (order O-picker-받는곳, 2026-11-29). Run as root on gugutop-aws:
#   sudo bash /srv/seoks/hub/core/runner/picker/install.sh          (install / re-run safely)
#   sudo bash /srv/seoks/hub/core/runner/picker/install.sh --no-caddy  (skip the Caddy step)
# What it does (nothing else is touched — game, Nova, other Caddy blocks, firewall stay as they are):
#   1. group seoks-pq, system user seoks-picker (nologin), runner user seoks joins seoks-pq
#   2. queue dir /srv/seoks/state/picker/{req,wake}  (seoks-picker:seoks-pq 2770)
#   3. /usr/local/sbin/seoks-picker-key  (root: copies ONLY the PICKER_REQ_KEY line of /etc/seoks/secrets.env
#      to /run/seoks-picker/key, owner seoks-picker, 0400 — value never printed)
#   4. systemd: seoks-picker-api.service (127.0.0.1:8795, Restart=always — 8790 is blockpang-api), seoks-picker-key.path (+ .service)
#   5. Caddy: backup -> append block picker-api.3-34-169-45.sslip.io (443 only, disable_http_challenge) -> validate -> reload
#   6. checks: local /health, https /health, systemctl is-active caddy gugutop nova-ask seoks-picker-api
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
NO_CADDY=0; [ "${1:-}" = "--no-caddy" ] && NO_CADDY=1
HUB=/srv/seoks/hub
APP=$HUB/core/runner/picker_api.py
Q=/srv/seoks/state/picker
HOST=picker-api.3-34-169-45.sslip.io
PORT=8795   # 8790 = blockpang-api (do not use). Port ledger: core/runner/ports.md
say(){ echo "== $*"; }

say "0/6 checks"
[ -f "$APP" ] || { echo "missing $APP (hub not pulled yet?)"; exit 1; }
python3 -c 'import sys; assert sys.version_info >= (3, 8)' || { echo "python3 too old"; exit 1; }
python3 -m py_compile "$APP" && echo "picker_api.py syntax ok"
if ss -ltnH "sport = :$PORT" | grep -q . && ! systemctl is-active -q seoks-picker-api 2>/dev/null; then
  echo "port $PORT is used by something else:"; ss -ltnpH "sport = :$PORT"; exit 1
fi

say "1/6 user and group"
getent group seoks-pq >/dev/null || groupadd --system seoks-pq
id seoks-picker >/dev/null 2>&1 || useradd --system --gid seoks-pq --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin seoks-picker
id seoks >/dev/null 2>&1 && usermod -aG seoks-pq seoks
id seoks-picker; id seoks | grep -q seoks-pq && echo 'seoks in seoks-pq: yes' || echo 'seoks in seoks-pq: NO'

say "2/6 queue dir $Q"
chmod o+x /srv/seoks /srv/seoks/state 2>/dev/null || true
install -d -o seoks-picker -g seoks-pq -m 2770 "$Q" "$Q/req" "$Q/wake"
ls -ld "$Q" "$Q/req" "$Q/wake"

say "3/6 key helper"
cat > /usr/local/sbin/seoks-picker-key <<'EOF'
#!/bin/sh
# copy only PICKER_REQ_KEY from /etc/seoks/secrets.env to /run/seoks-picker/key (0400 seoks-picker). Never prints the value.
D=/run/seoks-picker; F=$D/key; S=/etc/seoks/secrets.env
umask 077
mkdir -p "$D"; chown seoks-picker:seoks-pq "$D"; chmod 750 "$D"
V=$(sed -n 's/^PICKER_REQ_KEY=//p' "$S" 2>/dev/null | tail -n1 | tr -d '\r\042\047')
T=$(mktemp "$D/.k.XXXXXX"); printf '%s' "$V" > "$T"; chown seoks-picker:seoks-pq "$T"; chmod 400 "$T"
if [ -f "$F" ] && cmp -s "$T" "$F"; then rm -f "$T"; else mv -f "$T" "$F"; fi
exit 0
EOF
chmod 755 /usr/local/sbin/seoks-picker-key
/usr/local/sbin/seoks-picker-key
[ -s /run/seoks-picker/key ] && echo "PICKER_REQ_KEY: set" || echo "PICKER_REQ_KEY: EMPTY (API rejects all until: sudo seoks-secret PICKER_REQ_KEY)"

say "4/6 systemd units"
cat > /etc/systemd/system/seoks-picker-api.service <<EOF
[Unit]
Description=Seoks Picker request API (127.0.0.1:$PORT, order O-picker-recv)
After=network.target

[Service]
User=seoks-picker
Group=seoks-pq
UMask=0007
RuntimeDirectory=seoks-picker
RuntimeDirectoryMode=0750
RuntimeDirectoryPreserve=yes
ExecStartPre=+/usr/local/sbin/seoks-picker-key
ExecStart=/usr/bin/python3 -I $APP serve --host 127.0.0.1 --port $PORT --dir $Q --key-file /run/seoks-picker/key
Restart=always
RestartSec=3
# restart every 6h so hub code updates are picked up without a login
RuntimeMaxSec=6h
MemoryMax=80M
Nice=5
OOMScoreAdjust=-100
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=$Q
CapabilityBoundingSet=
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX

[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/seoks-picker-key.service <<'EOF'
[Unit]
Description=Copy PICKER_REQ_KEY for the Picker request API

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-picker-key
EOF
cat > /etc/systemd/system/seoks-picker-key.path <<'EOF'
[Unit]
Description=Watch /etc/seoks/secrets.env for PICKER_REQ_KEY changes

[Path]
PathChanged=/etc/seoks/secrets.env
Unit=seoks-picker-key.service

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now seoks-picker-key.path >/dev/null
systemctl enable seoks-picker-api >/dev/null
systemctl restart seoks-picker-api
sleep 2
systemctl is-active seoks-picker-api
curl -fsS "http://127.0.0.1:$PORT/health" && echo

if [ "$NO_CADDY" = 0 ]; then
  say "5/6 Caddy block $HOST"
  CF=/etc/caddy/Caddyfile
  if grep -q "^$HOST" "$CF"; then
    echo "block already in Caddyfile - skip"
  else
    B=$CF.bak.$(date +%m%d-%H%M%S); cp -a "$CF" "$B"; echo "backup: $B"
    cp "$CF" /tmp/Caddyfile.new
    cat >> /tmp/Caddyfile.new <<EOF

# Picker request API (order O-picker-recv 2026-11-29) - hub core/runner/picker_api.py
$HOST {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	request_body {
		max_size 8KB
	}
	header -Server
	reverse_proxy 127.0.0.1:$PORT
}
EOF
    if caddy validate --config /tmp/Caddyfile.new --adapter caddyfile 2>&1 | tail -n 3 | grep -q "Valid configuration"; then
      cp /tmp/Caddyfile.new "$CF"; systemctl reload caddy; echo "caddy reloaded"
    else
      caddy validate --config /tmp/Caddyfile.new --adapter caddyfile 2>&1 | tail -n 5
      echo "INVALID - Caddyfile NOT changed (backup kept at $B)"; exit 1
    fi
  fi
  say "6/6 https check (waits up to 60s for the certificate)"
  for i in 1 2 3 4 5 6; do
    sleep 10
    if curl -fsS "https://$HOST/health" 2>/dev/null; then echo; echo "https ok"; break; fi
    echo "waiting for certificate ($i)"
  done
fi

say "services"
systemctl is-active caddy gugutop nova-ask seoks-picker-api || true
for u in https://gugutop.seoks.app/ https://blockpang.seoks.app/ https://$HOST/health; do
  printf '%s %s\n' "$(curl -s -o /dev/null -w '%{http_code} ssl=%{ssl_verify_result}' "$u")" "$u"
done
echo "done. next: sudo seoks-secret PICKER_REQ_KEY   (then: curl -s https://$HOST/health  -> key_set true)"
