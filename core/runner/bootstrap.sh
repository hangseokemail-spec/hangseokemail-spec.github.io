#!/usr/bin/env bash
# Seoks 서버 실행기 설치 — 구구탑 서버(3.34.169.45)에서 구구탑 프로젝트가 한 번 돌린다. 여러 번 돌려도 같다(멱등).
# 구구탑 게임의 서비스·포트·nginx·인증서·방화벽은 건드리지 않는다. 들어오는 포트를 열지 않는다(밖으로만 나감).
#
#   쓰는 법(서버 터미널):
#     read -r -s -p "GH_TOKEN: " GH_TOKEN; echo; export GH_TOKEN
#     curl -fsSL -H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github.raw" \
#       https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/contents/core/runner/bootstrap.sh -o /tmp/seoks-bootstrap.sh
#     sudo -E bash /tmp/seoks-bootstrap.sh
#   (GH_TOKEN을 환경 변수로 주면 /etc/seoks/secrets.env 에 넣는다. 화면·기록에는 찍지 않는다.)
#   다시 돌릴 때: sudo bash /srv/seoks/hub/core/runner/bootstrap.sh   (줄이 늘었거나 패키지 판이 바뀌었을 때)
#   선택: --no-swap(메모리가 작아도 스왑 파일을 만들지 않음)  --no-start(타이머를 켜지 않음)
set -euo pipefail

ROOT=/srv/seoks
ETC=/etc/seoks
SEC=$ETC/secrets.env
HUBURL=https://github.com/hangseokemail-spec/hangseokemail-spec.github.io.git
NODE_VER=v20.18.1
SWAP=1; START=1
for a in "$@"; do case "$a" in --no-swap) SWAP=0;; --no-start) START=0;; esac; done

say() { printf '\n[seoks] %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "sudo로 돌려 주세요: sudo -E bash $0"; exit 1; }
command -v apt-get >/dev/null || { echo "apt-get이 없는 서버 — 지휘 본부에 알려 주세요(패키지 설치 줄을 바꿔야 함)"; exit 1; }

say "1/9 기본 패키지(이미 있으면 그대로)"
NEED=""
for p in git python3 python3-venv python3-dev build-essential curl ca-certificates logrotate; do
  dpkg -s "$p" >/dev/null 2>&1 || NEED="$NEED $p"
done
if [ -n "$NEED" ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q && apt-get install -y -q --no-install-recommends $NEED
fi
PYV=$(python3 -c 'import sys;print("%d%02d"%sys.version_info[:2])')
[ "$PYV" -ge 310 ] || { echo "파이썬 3.10 이상이 필요(지금 $(python3 -V)) — 지휘 본부에 알려 주세요"; exit 1; }

say "2/9 사용자 seoks와 폴더 $ROOT"
id seoks >/dev/null 2>&1 || useradd --system --home-dir $ROOT/home --shell /usr/sbin/nologin seoks
mkdir -p $ROOT/{hub,repos,state,cache,logs,tmp,home,bin}
chown -R seoks:seoks $ROOT
install -d -m 750 -o root -g seoks $ETC

say "3/9 비밀값 파일 $SEC (값은 화면에 안 보임)"
if [ ! -f "$SEC" ]; then
  umask 077; : > "$SEC"
fi
chown seoks:seoks "$SEC"; chmod 600 "$SEC"
setval() {  # 이름, 값(표준 입력으로 받아 ps에 안 보이게)
  python3 - "$SEC" "$1" <<'PY'
import os, sys
p, name = sys.argv[1], sys.argv[2]
val = sys.stdin.read().strip()
lines = open(p).read().splitlines() if os.path.exists(p) else []
out, done = [], False
for l in lines:
    if l.split('=', 1)[0].strip() == name:
        out.append(f'{name}={val}'); done = True
    else:
        out.append(l)
if not done:
    out.append(f'{name}={val}')
tmp = p + '.tmp'
with open(tmp, 'w') as f:
    f.write('\n'.join(out) + '\n')
os.chmod(tmp, 0o600)
os.replace(tmp, p)
PY
  chown seoks:seoks "$SEC"; chmod 600 "$SEC"
}
if [ -n "${GH_TOKEN:-}" ]; then printf '%s' "$GH_TOKEN" | setval GH_TOKEN; echo "GH_TOKEN 넣음"; fi
getval() { grep -E "^$1=" "$SEC" 2>/dev/null | head -1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//'; }

say "4/9 깃 인증 도우미(토큰은 비밀값 파일에서만 읽음 — 저장소 설정에 안 씀)"
cat > $ROOT/bin/git-cred <<EOF
#!/bin/sh
[ "\$1" = get ] || exit 0
t=\$(grep -E '^GH_TOKEN=' $SEC 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"')
[ -n "\$t" ] && { echo username=x-access-token; echo "password=\$t"; }
exit 0
EOF
chmod 755 $ROOT/bin/git-cred
sudo -u seoks HOME=$ROOT/home git config --global credential.https://github.com.helper "$ROOT/bin/git-cred"
sudo -u seoks HOME=$ROOT/home git config --global user.name hangseokemail-spec
sudo -u seoks HOME=$ROOT/home git config --global user.email hangseokemail-spec@users.noreply.github.com
sudo -u seoks HOME=$ROOT/home git config --global pull.rebase true
sudo -u seoks HOME=$ROOT/home git config --global init.defaultBranch main

if [ -z "$(getval GH_TOKEN)" ]; then
  echo "GH_TOKEN이 아직 없어요 → sudo seoks-secret GH_TOKEN 으로 넣은 뒤 이 스크립트를 다시 돌려 주세요."
fi

say "5/9 허브 저장소(작업표·실행기 코드) $ROOT/hub"
if [ ! -d $ROOT/hub/.git ]; then
  rm -rf $ROOT/hub
  sudo -u seoks HOME=$ROOT/home git clone -q --depth 1 "$HUBURL" $ROOT/hub
else
  sudo -u seoks HOME=$ROOT/home git -C $ROOT/hub fetch -q --depth 1 origin main
  sudo -u seoks HOME=$ROOT/home git -C $ROOT/hub reset -q --hard FETCH_HEAD
fi
R=$ROOT/hub/core/runner

say "6/9 노드(배포 wrangler·Codex용, $ROOT/node — 서버의 다른 노드와 섞이지 않게 따로)"
case "$(uname -m)" in x86_64) NA=x64;; aarch64|arm64) NA=arm64;; *) echo "모르는 CPU $(uname -m)"; exit 1;; esac
if [ ! -x $ROOT/node/bin/node ] || [ "$($ROOT/node/bin/node -v)" != "$NODE_VER" ]; then
  curl -fsSL "https://nodejs.org/dist/$NODE_VER/node-$NODE_VER-linux-$NA.tar.xz" -o /tmp/seoks-node.tar.xz
  rm -rf $ROOT/node && mkdir -p $ROOT/node
  tar -xJf /tmp/seoks-node.tar.xz -C $ROOT/node --strip-components=1 && rm -f /tmp/seoks-node.tar.xz
  chown -R seoks:seoks $ROOT/node
fi
sudo -u seoks HOME=$ROOT/home PATH=$ROOT/node/bin:/usr/bin:/bin npm install -g -q --prefix $ROOT/node @openai/codex wrangler@4 >/dev/null 2>&1 \
  || echo "노드 패키지 설치 실패 — 배포·Codex 작업만 막힘(다시 돌리면 이어서)"

say "7/9 파이썬 패키지($ROOT/venv)"
[ -x $ROOT/venv/bin/python ] || sudo -u seoks python3 -m venv $ROOT/venv
sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q --upgrade pip wheel
if ! sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q -r $R/requirements.txt; then
  echo "한 번에 안 깔림 — TA-Lib C 라이브러리를 만들어 다시 시도"
  if [ ! -f /usr/local/lib/libta-lib.so ] && [ ! -f /usr/local/lib/libta_lib.so ]; then
    curl -fsSL https://github.com/ta-lib/ta-lib/releases/download/v0.6.4/ta-lib-0.6.4-src.tar.gz -o /tmp/ta-lib.tgz
    (cd /tmp && tar xzf ta-lib.tgz && cd ta-lib-0.6.4 && ./configure --prefix=/usr/local -q && make -s -j2 && make -s install) && ldconfig
  fi
  sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q -r $R/requirements.txt
fi
sha1sum $R/requirements.txt | cut -d' ' -f1 > $ROOT/state/requirements.sha; chown seoks:seoks $ROOT/state/requirements.sha

say "8/9 명령 둘(seoks-secret·seoks-runner), 로그 돌리기, 메모리"
cat > /usr/local/sbin/seoks-secret <<'EOF'
#!/bin/bash
# 비밀값 넣기: sudo seoks-secret 이름   |  sudo seoks-secret --list   |  sudo seoks-secret --from-ledger
set -e
SEC=/etc/seoks/secrets.env
[ "$(id -u)" = 0 ] || { echo "sudo seoks-secret …"; exit 1; }
put() { python3 -c '
import os,sys
p,n=sys.argv[1],sys.argv[2]; v=sys.stdin.read().strip()
L=open(p).read().splitlines() if os.path.exists(p) else []
o=[];d=False
for l in L:
    if l.split("=",1)[0].strip()==n: o.append(n+"="+v); d=True
    else: o.append(l)
if not d: o.append(n+"="+v)
open(p+".tmp","w").write("\n".join(o)+"\n"); os.chmod(p+".tmp",0o600); os.replace(p+".tmp",p)' "$SEC" "$1"; chown seoks:seoks "$SEC"; chmod 600 "$SEC"; }
case "${1:-}" in
  ""|-h|--help) echo "sudo seoks-secret 이름 (값은 화면에 안 보이게 물어봄) | --list | --from-ledger"; exit 0;;
  --list)
    for n in $(grep -oE '^[A-Z_0-9]+=' /srv/seoks/hub/core/runner/secrets.example | tr -d '='); do
      v=$(grep -E "^$n=" "$SEC" | head -1 | cut -d= -f2-); [ -n "$v" ] && echo "  있음  $n" || echo "  비어 있음  $n"; done; exit 0;;
  --from-ledger)
    T=$(grep -E '^GH_TOKEN=' "$SEC" | head -1 | cut -d= -f2-); [ -n "$T" ] || { echo "GH_TOKEN 먼저"; exit 1; }
    D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
    git -c "http.extraHeader=Authorization: Basic $(printf 'x-access-token:%s' "$T" | base64 -w0)" clone -q --depth 1 --filter=blob:none --sparse https://github.com/hangseokemail-spec/seoks-ledger "$D/l"
    git -C "$D/l" sparse-checkout set secrets >/dev/null 2>&1
    for n in CLOUDFLARE_API_TOKEN CLOUDFLARE_ACCOUNT_ID; do
      v=$(grep -E "^$n=" "$D/l/secrets/cloudflare.env" | head -1 | cut -d= -f2-); [ -n "$v" ] && printf '%s' "$v" | put "$n" && echo "  넣음 $n"
    done; exit 0;;
  *) read -r -s -p "$1 값(화면에 안 보임): " v; echo; [ -n "$v" ] || { echo "빈 값 — 그대로 둠"; exit 1; }
     printf '%s' "$v" | put "$1"; echo "넣음: $1";;
esac
EOF
chmod 700 /usr/local/sbin/seoks-secret
cat > /usr/local/bin/seoks-runner <<EOF
#!/bin/sh
# 상태 보기·손으로 돌리기: seoks-runner --dry | seoks-runner --run <작업> | seoks-runner list | seoks-runner queue <작업>
exec sudo -u seoks env HOME=$ROOT/home SEOKS_ROOT=$ROOT SEOKS_SECRETS=$SEC $ROOT/venv/bin/python $ROOT/hub/core/runner/runner.py "\$@"
EOF
chmod 755 /usr/local/bin/seoks-runner
cat > $ROOT/bin/seoks-tick <<EOF
#!/bin/sh
# 타이머가 부르는 것. 실행기 코드가 깨져도 허브를 5분마다 다시 당겨 고친 판을 받는다(서버에 다시 들어갈 일 없게).
ST=$ROOT/state/fallback.stamp
if [ ! -f "\$ST" ] || [ \$(( \$(date +%s) - \$(stat -c %Y "\$ST") )) -gt 300 ]; then
  touch "\$ST"
  ( flock -w 60 9 && git -C $ROOT/hub fetch -q --depth 1 origin main && git -C $ROOT/hub reset -q --hard FETCH_HEAD ) 9>$ROOT/state/locks/control.lock 2>/dev/null || true
fi
exec $ROOT/venv/bin/python $ROOT/hub/core/runner/runner.py tick --lane "\$1"
EOF
chmod 755 $ROOT/bin/seoks-tick; mkdir -p $ROOT/state/locks; chown -R seoks:seoks $ROOT/state $ROOT/bin
cat > /etc/logrotate.d/seoks <<EOF
$ROOT/logs/*.log {
  weekly
  rotate 8
  compress
  missingok
  notifempty
  copytruncate
  su seoks seoks
}
EOF
MEM_MB=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)
NCPU=$(nproc)
if [ "$SWAP" = 1 ] && [ "$MEM_MB" -lt 2600 ] && [ -z "$(swapon --show=NAME --noheadings)" ] && [ ! -f /swapfile-seoks ]; then
  echo "메모리 ${MEM_MB}MB에 스왑이 없어 2GB 스왑 파일(/swapfile-seoks)을 만든다(--no-swap이면 안 만듦)"
  fallocate -l 2G /swapfile-seoks && chmod 600 /swapfile-seoks && mkswap -q /swapfile-seoks && swapon /swapfile-seoks
  grep -q swapfile-seoks /etc/fstab || echo '/swapfile-seoks none swap sw 0 0' >> /etc/fstab
fi
# 실행기 전체가 쓸 수 있는 몫: 메모리 55%(넘으면 실행기 작업만 멈춤·죽음 — 게임은 안전), CPU는 코어 하나 남김
MAXM=$(( MEM_MB * 55 / 100 )); HIGHM=$(( MEM_MB * 45 / 100 ))
QUOTA=$(( NCPU > 1 ? (NCPU - 1) * 100 : 60 ))

say "9/9 systemd(seoks.slice · seoks-runner@<줄>.service/.timer — 1분마다)"
cat > /etc/systemd/system/seoks.slice <<EOF
[Unit]
Description=Seoks 서버 실행기 묶음(구구탑 게임보다 뒤로)
[Slice]
MemoryHigh=${HIGHM}M
MemoryMax=${MAXM}M
CPUWeight=20
IOWeight=20
CPUQuota=${QUOTA}%
EOF
cat > /etc/systemd/system/seoks-runner@.service <<EOF
[Unit]
Description=Seoks 서버 실행기 — 줄 %i
After=network-online.target
Wants=network-online.target
[Service]
Type=oneshot
User=seoks
Group=seoks
Slice=seoks.slice
Nice=15
IOSchedulingClass=idle
Environment=HOME=$ROOT/home SEOKS_ROOT=$ROOT SEOKS_SECRETS=$SEC
ExecStart=$ROOT/bin/seoks-tick %i
TimeoutStartSec=infinity
EOF
cat > /etc/systemd/system/seoks-runner@.timer <<EOF
[Unit]
Description=Seoks 서버 실행기 1분 시계 — 줄 %i
[Timer]
OnCalendar=*-*-* *:*:00
AccuracySec=5s
[Install]
WantedBy=timers.target
EOF
LANES=$(python3 -c "import json;print(' '.join(json.load(open('$R/jobs.json'))['lanes']))")
echo "$LANES" > $ROOT/state/lanes.txt; chown seoks:seoks $ROOT/state/lanes.txt
systemctl daemon-reload
if [ "$START" = 1 ] && [ -n "$(getval GH_TOKEN)" ]; then
  for L in $LANES; do systemctl enable --now -q "seoks-runner@$L.timer"; done
  # 작업표에서 빠진 줄의 타이머는 끈다
  for U in $(systemctl list-units --all --plain --no-legend 'seoks-runner@*.timer' | awk '{print $1}'); do
    L=${U#seoks-runner@}; L=${L%.timer}; echo " $LANES " | grep -q " $L " || systemctl disable --now -q "$U"
  done
  echo "켠 줄: $LANES"
else
  echo "타이머는 아직 안 켬(GH_TOKEN 없음 또는 --no-start)"
fi

say "끝 — 메모리 ${MEM_MB}MB·CPU ${NCPU}개 → 실행기 몫 메모리 최대 ${MAXM}MB·CPU ${QUOTA}%"
sudo -u seoks env HOME=$ROOT/home SEOKS_ROOT=$ROOT SEOKS_SECRETS=$SEC $ROOT/venv/bin/python $R/runner.py --dry | head -60 || true
echo
echo "비밀값 상태: sudo seoks-secret --list   ·   넣기: sudo seoks-secret 이름   ·   Cloudflare 두 값: sudo seoks-secret --from-ledger"
echo "구구탑 확인: 게임 서비스·nginx·포트는 이 스크립트가 바꾸지 않았다(systemctl status 로 그대로인지 한 번 보기)"
