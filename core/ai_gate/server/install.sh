#!/bin/bash
# Seoks AI gate installer. Run as root: sudo bash /srv/seoks/hub/core/ai_gate/server/install.sh   (safe to re-run)
#   1. system user seoks-ai  2. /srv/seoks/state/ai-gate  3. key helper: copies only the AI key lines of /etc/seoks/secrets.env
#   4. seoks-ai-gate.service on 127.0.0.1:8860 (no Caddy, not reachable from outside)  5. checks
# Nothing else is touched. Apps are moved one by one later (core/ai_gate/README.md). Key values are never printed.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HUB=/srv/seoks/hub; APP=$HUB/core/ai_gate/gate.py; D=/srv/seoks/state/ai-gate; PORT=8860
python3 -m json.tool "$HUB/core/ai_gate/apps.json" >/dev/null
if ss -ltnH "sport = :$PORT" | grep -q . && ! systemctl is-active -q seoks-ai-gate; then echo "port $PORT is used by something else"; exit 1; fi

id seoks-ai >/dev/null 2>&1 || useradd --system --user-group --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin seoks-ai
install -d -o seoks-ai -g seoks-ai -m 755 "$D" "$D/ledger"

cat > /usr/local/sbin/seoks-ai-keys <<'EOK'
#!/bin/sh
# copy only the AI key lines of /etc/seoks/secrets.env to /run/seoks-ai/keys.env (0400 seoks-ai). The gate re-reads it on every call.
D=/run/seoks-ai; S=/etc/seoks/secrets.env
umask 077
mkdir -p "$D"; chown seoks-ai:seoks-ai "$D"; chmod 700 "$D"
T=$(mktemp "$D/.k.XXXXXX")
grep -E '^(ANTHROPIC_API_KEY|ANTHROPIC_API_KEY_B|OPENAI_API_KEY|GEMINI_RESEARCH_KEY|GEMINI_API_KEY)=' "$S" | tr -d '\r' > "$T" || true
chown seoks-ai:seoks-ai "$T"; chmod 400 "$T"; mv -f "$T" "$D/keys.env"
EOK
chmod 755 /usr/local/sbin/seoks-ai-keys

cat > /etc/systemd/system/seoks-ai-gate.service <<EOS
[Unit]
Description=Seoks AI gate (127.0.0.1:$PORT, the one place that holds Claude, OpenAI and Google keys for apps)
After=network.target
[Service]
User=seoks-ai
Group=seoks-ai
RuntimeDirectory=seoks-ai
RuntimeDirectoryMode=0700
RuntimeDirectoryPreserve=yes
ExecStartPre=+/usr/local/sbin/seoks-ai-keys
ExecStart=/usr/bin/python3 -I $APP
Environment=PYTHONDONTWRITEBYTECODE=1
Restart=always
RestartSec=3
MemoryMax=120M
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=$D
[Install]
WantedBy=multi-user.target
EOS
cat > /etc/systemd/system/seoks-ai-keys.path <<'EOS'
[Unit]
Description=Copy AI keys to the gate when /etc/seoks/secrets.env changes
[Path]
PathChanged=/etc/seoks/secrets.env
[Install]
WantedBy=multi-user.target
EOS
cat > /etc/systemd/system/seoks-ai-keys.service <<'EOS'
[Unit]
Description=Copy AI keys to the gate
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-ai-keys
EOS
systemctl daemon-reload
systemctl enable --quiet --now seoks-ai-keys.path
systemctl enable --quiet seoks-ai-gate; systemctl restart seoks-ai-gate; sleep 2
echo "gate: $(systemctl is-active seoks-ai-gate), health $(curl -s -m 5 http://127.0.0.1:$PORT/health)"
echo "listens on: $(ss -ltnH "sport = :$PORT" | awk '{print $4}')"
echo "keys the gate holds: $(cut -d= -f1 /run/seoks-ai/keys.env | tr '\n' ' ')"
echo "unknown user is refused: $(sudo -u nobody curl -s -o /dev/null -w '%{http_code}' -m 5 -d '{"messages":[]}' http://127.0.0.1:$PORT/v1/messages) (want 403)"
