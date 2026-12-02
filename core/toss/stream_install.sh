#!/bin/bash
# 토스 웹소켓 실시간 데몬 설치(root 한 번) — 주문 O-hq-토스실시간(2026-12-02).
#   sudo bash /srv/seoks/hub/core/toss/stream_install.sh
# 하는 일: systemd 서비스 seoks-toss-stream 하나(사용자 seoks, seoks.slice, 메모리 50M, OOM +500 — 본부 작업과 같게)를 만들고 켠다.
# - 데몬은 미국 정규장에만 연결하고 그 밖에는 잔다. 멈추면 WatchdogSec(3분)로 systemd가 다시 켠다.
# - 허브 코드가 바뀌면(서버가 5분마다 당김) 데몬이 스스로 끝나고 Restart=always로 새 코드로 켜진다 — 다시 설치할 필요 없음.
# - 비밀값은 데몬이 /etc/seoks/secrets.env 에서 TOSS_ 두 줄만 읽는다(EnvironmentFile 안 씀). 값은 어디에도 찍지 않는다.
# 되돌리기: sudo systemctl disable --now seoks-toss-stream && sudo rm /etc/systemd/system/seoks-toss-stream.service
set -euo pipefail
ROOT=${SEOKS_ROOT:-/srv/seoks}
HUB=$ROOT/hub
[ "$(id -u)" = 0 ] || { echo "root로 돌려 주세요: sudo bash $0"; exit 1; }
[ -f "$HUB/core/toss/stream.py" ] || { echo "허브가 $HUB 에 없어요"; exit 1; }
install -d -o seoks -g seoks "$ROOT/share/toss/live" "$ROOT/state/toss"
cat > /etc/systemd/system/seoks-toss-stream.service <<EOF
[Unit]
Description=Seoks 토스 웹소켓 실시간 시세(미국 정규장, 조회 전용)
After=network-online.target
Wants=network-online.target
[Service]
Type=notify
NotifyAccess=main
User=seoks
Group=seoks
Slice=seoks.slice
Nice=10
MemoryMax=50M
OOMScoreAdjust=500
Environment=HOME=$ROOT/home RUNNER_ROOT=$ROOT RUNNER_HUB=$HUB SEOKS_SECRETS=/etc/seoks/secrets.env PYTHONUNBUFFERED=1
ExecStartPre=+/usr/local/sbin/seoks-fixperm
ExecStart=/usr/bin/python3 $HUB/core/toss/stream.py
Restart=always
RestartSec=20
WatchdogSec=180
TimeoutStartSec=60
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now seoks-toss-stream.service
sleep 3
systemctl --no-pager --lines=0 status seoks-toss-stream.service | head -5 || true
echo "상태 파일: $ROOT/share/toss/live/status.json (장 밖이면 sleeping '장 밖')"
cat "$ROOT/share/toss/live/status.json" 2>/dev/null | head -c 400; echo
