#!/usr/bin/env bash
# Seoks 서버 실행기 설치 — 구구탑 서버(3.34.169.45)에서 구구탑 프로젝트가 한 번 돌린다. 여러 번 돌려도 같다(멱등).
# 구구탑 게임의 서비스·포트·nginx·인증서·방화벽은 건드리지 않는다. 들어오는 포트를 열지 않는다(밖으로만 나감).
#
#   깃허브 토큰: 구구탑 프로젝트가 /etc/seoks/secrets.env 에 GITHUB_TOKEN= 한 줄로 넣고 `sudo seoks-set-token`으로 바꾼다(2026-11-28).
#     실행기는 GITHUB_TOKEN을 먼저, 없으면 예전 이름 GH_TOKEN을 읽는다. 그 줄은 이 스크립트가 지우거나 바꾸지 않는다.
#   쓰는 법(서버 터미널 한 줄 — 토큰은 root 셸이 파일에서 읽어 쓰고 화면·명령 기록·auth.log·ps에 안 남는다. sudo -E 쓰지 않음):
#     sudo bash -c 'T=$(sed -n "s/^GITHUB_TOKEN=//p" /etc/seoks/secrets.env | head -1 | tr -d "\042\047"); curl -fsSL -H @<(printf "Authorization: Bearer %s\n" "$T") -H "Accept: application/vnd.github.raw" https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/contents/core/runner/bootstrap.sh -o /tmp/seoks-bootstrap.sh && bash /tmp/seoks-bootstrap.sh'
#   (토큰 줄이 아직 없을 때만: root 셸 안에서 환경 변수 GITHUB_TOKEN(또는 GH_TOKEN)을 주면 GITHUB_TOKEN 줄로 넣는다.)
#   다시 돌릴 때: sudo bash /srv/seoks/hub/core/runner/bootstrap.sh   (줄이 늘었거나 패키지 판이 바뀌었을 때)
#   선택: --no-swap(zram·스왑 파일을 만들지 않음)  --no-start(타이머를 켜지 않음)
#   2GB 모드(2026-11-29 주문 O-hq-15 — 서버 2GB로 올림, 예전 1GB 모드 O-hq-9): 큰 자리 하나(타이머 seoks-runner@all, 무거운 작업 포함 한 번에 하나)
#     + 작은 자리 하나(타이머 seoks-runner@light, 예상 100MB 아래 가벼운 작업만 동시에 하나), zram(zstd, 메모리 50%)+디스크 스왑 2GB(뒤 순위),
#     seoks.slice 메모리 한도는 seoks-memmode가 1분마다 시간대별로(21~13시 1250M/1400M, 13~21시 게임 시간 620M/700M — jobs.json server.mem),
#     게임(:80)·Caddy(:443)·Nova(:8787)는 OOMScoreAdjust=-500(drop-in만, 서비스 파일 본문·재시작 없음), 본부 작업은 +500.
set -euo pipefail

ROOT=/srv/seoks
ETC=/etc/seoks
SEC=$ETC/secrets.env
HUBURL=https://github.com/hangseokemail-spec/hangseokemail-spec.github.io.git
NODE_VER=v20.18.1
SWAP=1; START=1
for a in "$@"; do case "$a" in --no-swap) SWAP=0;; --no-start) START=0;; esac; done

say() { printf '\n[seoks] %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "sudo로 돌려 주세요: sudo bash $0"; exit 1; }
command -v apt-get >/dev/null || { echo "apt-get이 없는 서버 — 지휘 본부에 알려 주세요(패키지 설치 줄을 바꿔야 함)"; exit 1; }

say "1/10 기본 패키지(이미 있으면 그대로 — 컴파일 도구는 TA-Lib가 바퀴 파일로 안 깔릴 때만)"
NEED=""
for p in git python3 python3-venv curl ca-certificates logrotate util-linux kmod poppler-utils; do
  dpkg -s "$p" >/dev/null 2>&1 || NEED="$NEED $p"
done
if [ -n "$NEED" ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q && apt-get install -y -q --no-install-recommends $NEED
fi
PYV=$(python3 -c 'import sys;print("%d%02d"%sys.version_info[:2])')
[ "$PYV" -ge 310 ] || { echo "파이썬 3.10 이상이 필요(지금 $(python3 -V)) — 지휘 본부에 알려 주세요"; exit 1; }

say "2/10 메모리 늘리기(zram zstd 50% 먼저, 디스크 스왑 2GB 뒤 순위, swappiness 60)"
MEM_MB=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)
NCPU=$(nproc)
cat > /usr/local/sbin/seoks-zram <<'ZR'
#!/bin/sh
# zram 스왑(zstd, 메모리의 50% — 2GB 서버면 약 1GB, 순위 100). 이미 zram 스왑이 있으면 그대로(크기를 바꾸려면 swapoff 뒤 다시).
grep -q '^/dev/zram' /proc/swaps && exit 0
modprobe zram 2>/dev/null || exit 1
KB=$(( $(awk '/MemTotal/{print $2}' /proc/meminfo) * 50 / 100 ))
DEV=$(zramctl --find --size ${KB}KiB --algorithm zstd 2>/dev/null) || DEV=$(zramctl --find --size ${KB}KiB) || exit 1
mkswap -q "$DEV" >/dev/null && swapon -p 100 "$DEV"
ZR
chmod 755 /usr/local/sbin/seoks-zram
if [ "$SWAP" = 1 ]; then
  if ! /usr/local/sbin/seoks-zram; then
    echo "zram 모듈이 없음 — 커널 추가 모듈을 한 번 깔아 봄"
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q "linux-modules-extra-$(uname -r)" >/dev/null 2>&1 || true
    /usr/local/sbin/seoks-zram || echo "zram을 못 켬 — 디스크 스왑만 씀(느리지만 안전)"
  fi
  cat > /etc/systemd/system/seoks-zram.service <<'ZU'
[Unit]
Description=Seoks zram 스왑(zstd)
DefaultDependencies=no
Before=swap.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/seoks-zram
[Install]
WantedBy=swap.target
ZU
  systemctl daemon-reload; systemctl enable -q seoks-zram.service 2>/dev/null || true
  # 디스크 스왑: zram 밖의 스왑이 없으면 2GB 파일(순위 10 — zram 다음). 이미 있는 스왑은 그대로 둔다
  if ! grep -v '^/dev/zram' /proc/swaps | tail -n +2 | grep -q . && [ ! -f /swapfile-seoks ]; then
    fallocate -l 2G /swapfile-seoks && chmod 600 /swapfile-seoks && mkswap -q /swapfile-seoks >/dev/null && swapon -p 10 /swapfile-seoks
  fi
  if [ -f /swapfile-seoks ]; then
    sed -i '/swapfile-seoks/d' /etc/fstab; echo '/swapfile-seoks none swap sw,pri=10 0 0' >> /etc/fstab
  fi
  printf 'vm.swappiness=60\nvm.page-cluster=0\n' > /etc/sysctl.d/90-seoks-mem.conf
  sysctl -q -p /etc/sysctl.d/90-seoks-mem.conf || true
  swapon --show || true
fi

say "3/10 사용자 seoks와 폴더 $ROOT"
id seoks >/dev/null 2>&1 || useradd --system --home-dir $ROOT/home --shell /usr/sbin/nologin seoks
mkdir -p $ROOT/{hub,repos,state,cache,logs,tmp,home,bin}
chown -R seoks:seoks $ROOT
# 서버 우편함은 그룹 seoks-mail(ubuntu·seoks)이어야 한다 — 위 chown이 덮으니 되돌림(11/29 20:15 칠교가 못 들어간 일)
if [ -d $ROOT/mailbox ] && getent group seoks-mail >/dev/null; then chgrp -R seoks-mail $ROOT/mailbox; find $ROOT/mailbox -type d -exec chmod 2770 {} +; find $ROOT/mailbox -type f -exec chmod g+rw {} +; command -v setfacl >/dev/null && setfacl -R -m g:seoks-mail:rwX $ROOT/mailbox && setfacl -R -d -m g:seoks-mail:rwX -m u::rwX -m o::--- $ROOT/mailbox; fi
[ -d $ETC ] || install -d -m 750 -o root -g seoks $ETC

say "4/10 비밀값 파일 $SEC (값은 화면에 안 보임 — 주인 root, 그룹 seoks, 640)"
# 구구탑의 seoks-set-token이 파일을 root 600으로 다시 써도 실행기(seoks)가 읽게: 돌 때마다 이 도우미가 그룹 읽기만 되돌린다(줄 내용은 안 건드림)
cat > /usr/local/sbin/seoks-fixperm <<'FIX'
#!/bin/sh
F=/etc/seoks/secrets.env
[ -d /etc/seoks ] && chgrp seoks /etc/seoks 2>/dev/null && chmod 750 /etc/seoks 2>/dev/null
[ -f "$F" ] || exit 0
chown root:seoks "$F" 2>/dev/null; chmod 640 "$F" 2>/dev/null
exit 0
FIX
chmod 755 /usr/local/sbin/seoks-fixperm
if [ ! -f "$SEC" ]; then
  umask 077; : > "$SEC"
fi
/usr/local/sbin/seoks-fixperm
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
  /usr/local/sbin/seoks-fixperm
}
getval() { grep -E "^$1=" "$SEC" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\042\047'; }
tokval() { t=$(getval GITHUB_TOKEN); [ -n "$t" ] || t=$(getval GH_TOKEN); printf '%s' "$t"; }
TOKIN=${GITHUB_TOKEN:-${GH_TOKEN:-}}
if [ -n "$TOKIN" ]; then
  if [ -z "$(tokval)" ]; then printf '%s' "$TOKIN" | setval GITHUB_TOKEN; echo "GITHUB_TOKEN 넣음"
  else echo "토큰 줄이 이미 있음 — 그대로 둠(바꿀 때는 sudo seoks-set-token)"; fi
fi
unset TOKIN GH_TOKEN GITHUB_TOKEN

say "5/10 깃 인증 도우미(토큰은 비밀값 파일에서만 읽음 — 저장소 설정에 안 씀)"
cat > $ROOT/bin/git-cred <<EOF
#!/bin/sh
[ "\$1" = get ] || exit 0
t=\$(grep -E '^GITHUB_TOKEN=' $SEC 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\042\047')
[ -n "\$t" ] || t=\$(grep -E '^GH_TOKEN=' $SEC 2>/dev/null | head -1 | cut -d= -f2- | tr -d '\042\047')
[ -n "\$t" ] && { echo username=x-access-token; echo "password=\$t"; }
exit 0
EOF
chmod 755 $ROOT/bin/git-cred
sudo -u seoks HOME=$ROOT/home git config --global credential.https://github.com.helper "$ROOT/bin/git-cred"
sudo -u seoks HOME=$ROOT/home git config --global user.name hangseokemail-spec
sudo -u seoks HOME=$ROOT/home git config --global user.email hangseokemail-spec@users.noreply.github.com
sudo -u seoks HOME=$ROOT/home git config --global pull.rebase true
sudo -u seoks HOME=$ROOT/home git config --global init.defaultBranch main

if [ -z "$(tokval)" ]; then
  echo "깃허브 토큰이 아직 없어요 → sudo seoks-set-token(구구탑) 또는 sudo seoks-secret GITHUB_TOKEN 으로 넣은 뒤 이 스크립트를 다시 돌려 주세요."
fi

say "6/10 허브 저장소(작업표·실행기 코드) $ROOT/hub"
if [ ! -d $ROOT/hub/.git ]; then
  rm -rf $ROOT/hub
  sudo -u seoks HOME=$ROOT/home git clone -q --depth 1 "$HUBURL" $ROOT/hub
else
  sudo -u seoks HOME=$ROOT/home git -C $ROOT/hub fetch -q --depth 1 origin main
  sudo -u seoks HOME=$ROOT/home git -C $ROOT/hub reset -q --hard FETCH_HEAD
fi
R=$ROOT/hub/core/runner

say "7/10 노드(배포 wrangler·Codex용, $ROOT/node — 서버의 다른 노드와 섞이지 않게 따로)"
case "$(uname -m)" in x86_64) NA=x64;; aarch64|arm64) NA=arm64;; *) echo "모르는 CPU $(uname -m)"; exit 1;; esac
if [ ! -x $ROOT/node/bin/node ] || [ "$($ROOT/node/bin/node -v)" != "$NODE_VER" ]; then
  curl -fsSL "https://nodejs.org/dist/$NODE_VER/node-$NODE_VER-linux-$NA.tar.xz" -o /tmp/seoks-node.tar.xz
  rm -rf $ROOT/node && mkdir -p $ROOT/node
  tar -xJf /tmp/seoks-node.tar.xz -C $ROOT/node --strip-components=1 && rm -f /tmp/seoks-node.tar.xz
  chown -R seoks:seoks $ROOT/node
fi
sudo -u seoks HOME=$ROOT/home PATH=$ROOT/node/bin:/usr/bin:/bin npm install -g -q --no-audit --no-fund --prefix $ROOT/node @openai/codex wrangler@4 >/dev/null 2>&1 \
  || echo "노드 패키지 설치 실패 — 배포·Codex 작업만 막힘(다시 돌리면 이어서)"

say "8/10 파이썬 패키지($ROOT/venv)"
[ -x $ROOT/venv/bin/python ] || sudo -u seoks python3 -m venv $ROOT/venv
sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q --no-cache-dir --upgrade pip wheel
if ! sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q --no-cache-dir -r $R/requirements.txt; then
  echo "한 번에 안 깔림 — 컴파일 도구를 깔고 TA-Lib C 라이브러리를 만들어 다시 시도"
  DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends build-essential python3-dev
  if [ ! -f /usr/local/lib/libta-lib.so ] && [ ! -f /usr/local/lib/libta_lib.so ]; then
    curl -fsSL https://github.com/ta-lib/ta-lib/releases/download/v0.6.4/ta-lib-0.6.4-src.tar.gz -o /tmp/ta-lib.tgz
    (cd /tmp && tar xzf ta-lib.tgz && cd ta-lib-0.6.4 && ./configure --prefix=/usr/local -q && make -s -j2 && make -s install) && ldconfig
  fi
  sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/pip install -q --no-cache-dir -r $R/requirements.txt
fi
sha1sum $R/requirements.txt | cut -d' ' -f1 > $ROOT/state/requirements.sha; chown seoks:seoks $ROOT/state/requirements.sha
# Street MP·많이 본 리포트(core/mp, core/reports — 2026-11-29): 네이버 리서치 공개 화면을 여는 크롬(헤드리스). 시스템 라이브러리는 root, 브라우저 파일은 seoks 홈에
if [ -x $ROOT/venv/bin/playwright ]; then
  $ROOT/venv/bin/playwright install-deps chromium >/dev/null 2>&1 || echo "크롬 라이브러리 설치 실패 — 지휘 본부에 알려 주세요"
  sudo -u seoks HOME=$ROOT/home $ROOT/venv/bin/playwright install chromium >/dev/null 2>&1 || echo "크롬 받기 실패 — 지휘 본부에 알려 주세요"
fi

say "9/10 명령(seoks-secret·seoks-runner·seoks-memmode), 로그 돌리기"
cat > /usr/local/sbin/seoks-secret <<'EOF'
#!/bin/bash
# 비밀값 넣기: sudo seoks-secret 이름   |  sudo seoks-secret --list   |  sudo seoks-secret --from-ledger  |  sudo seoks-secret --normalize
set -e
SEC=/etc/seoks/secrets.env
[ "$(id -u)" = 0 ] || { echo "sudo seoks-secret …"; exit 1; }
# 값에 공백·특수문자가 있으면 작은따옴표로 감싸 쓴다(12/12 수신기 판정 — 14번째 줄 공백 때문에 '. secrets.env'가 깨짐). 값은 출력하지 않는다.
put() { python3 -c '
import os,re,sys
Q=chr(39)
def q(v):
    if not v or re.fullmatch(r"[A-Za-z0-9_./:+=@,%-]*", v) or (len(v)>1 and v[0]==v[-1] and v[0] in (Q, chr(34))): return v
    return Q+v.replace(Q, Q+chr(92)+Q+Q)+Q
p,n=sys.argv[1],sys.argv[2]; v=sys.stdin.read().strip()
L=open(p).read().splitlines() if os.path.exists(p) else []
o=[];d=False
for l in L:
    if l.split("=",1)[0].strip()==n: o.append(n+"="+q(v)); d=True
    else: o.append(l)
if not d: o.append(n+"="+q(v))
open(p+".tmp","w").write("\n".join(o)+"\n"); os.chmod(p+".tmp",0o600); os.replace(p+".tmp",p)' "$SEC" "$1"; /usr/local/sbin/seoks-fixperm; }
normalize() { python3 -c '
import os,re,sys
Q=chr(39)
p=sys.argv[1]; L=open(p).read().splitlines(); o=[]; ch=[]
for i,l in enumerate(L,1):
    m=re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", l)
    if m and m.group(2) and not re.fullmatch(r"[A-Za-z0-9_./:+=@,%-]*", m.group(2)) and not (len(m.group(2))>1 and m.group(2)[0]==m.group(2)[-1] and m.group(2)[0] in (Q, chr(34))):
        v=m.group(2).strip(); o.append(m.group(1)+"="+Q+v.replace(Q, Q+chr(92)+Q+Q)+Q); ch.append(f"{i}번째 줄 {m.group(1)}")
    else: o.append(l)
open(p+".tmp","w").write("\n".join(o)+"\n"); os.chmod(p+".tmp",0o600); os.replace(p+".tmp",p)
print("따옴표로 감쌈:", ", ".join(ch) or "없음")' "$SEC"; /usr/local/sbin/seoks-fixperm
  ( set -a; . "$SEC" ) >/dev/null 2>&1 && echo "읽기 시험: 0(오류 없음)" || echo "읽기 시험: 실패(종료 코드 $?) — 줄 이름만 seoks-secret --list로 확인"; }
case "${1:-}" in
  ""|-h|--help) echo "sudo seoks-secret 이름 (값은 화면에 안 보이게 물어봄) | --list | --from-ledger | --normalize(공백 든 값 따옴표로, 값은 안 보임)"; exit 0;;
  --normalize) normalize; exit 0;;
  --list)
    for n in $(grep -oE '^[A-Z_0-9]+=' /srv/seoks/hub/core/runner/secrets.example | tr -d '='); do
      v=$(grep -E "^$n=" "$SEC" | head -1 | cut -d= -f2-); [ -n "$v" ] && echo "  있음  $n" || echo "  비어 있음  $n"; done; exit 0;;
  --from-ledger)
    T=$(grep -E '^GITHUB_TOKEN=' "$SEC" | head -1 | cut -d= -f2- | tr -d '\042\047'); [ -n "$T" ] || T=$(grep -E '^GH_TOKEN=' "$SEC" | head -1 | cut -d= -f2- | tr -d '\042\047')
    [ -n "$T" ] || { echo "깃허브 토큰(GITHUB_TOKEN) 먼저"; exit 1; }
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
sudo /usr/local/sbin/seoks-fixperm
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
# 시간대별 메모리 한도 + 게임·Caddy·Nova 보호 — root가 1분마다(seoks-memmode.timer). jobs.json server 칸을 읽는다.
cat > /usr/local/sbin/seoks-memmode <<'MM'
#!/bin/bash
J=/srv/seoks/hub/core/runner/jobs.json
read -r MODE HIGH MAX PORTS < <(python3 - "$J" <<'PY'
import json, sys, datetime as dt
try:
    s = json.load(open(sys.argv[1])).get('server', {})
except Exception:
    s = {}
g = s.get('game_hours', ['13:00', '21:00'])
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
x, f = now.hour * 60 + now.minute, (lambda t: int(t[:2]) * 60 + int(t[3:]))
mode = 'game' if f(g[0]) <= x < f(g[1]) else 'night'
v = s.get('mem', {}).get(mode, {})
print(mode, v.get('high', '620M' if mode == 'game' else '1250M'), v.get('max', '700M' if mode == 'game' else '1400M'),
      ','.join(str(p) for p in s.get('protect_ports', [80, 443, 8787])))
PY
)
[ -n "$MAX" ] || exit 0
want=$(numfmt --from=iec "$MAX"); cur=$(systemctl show -p MemoryMax --value seoks.slice 2>/dev/null)
if [ "$want" != "$cur" ]; then
  systemctl set-property --runtime seoks.slice MemoryHigh="$HIGH" MemoryMax="$MAX" && echo "seoks.slice 메모리 $MODE: $HIGH/$MAX"
fi
# 게임·Caddy·Nova(열린 포트의 프로세스와 같은 묶음): 메모리가 모자라면 본부 작업이 먼저 죽게 -500으로(서비스 재시작 없음)
for port in ${PORTS//,/ }; do
  for pid in $(ss -ltnpH "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); do
    cg=$(sed -n 's/^0:://p' /proc/$pid/cgroup 2>/dev/null)
    case "$cg" in *seoks.slice*) continue;; esac
    for p in $(cat "/sys/fs/cgroup$cg/cgroup.procs" 2>/dev/null || echo "$pid"); do
      a=$(cat /proc/$p/oom_score_adj 2>/dev/null) || continue
      [ "$a" -gt -500 ] && echo -500 > /proc/$p/oom_score_adj 2>/dev/null
    done
  done
done
exit 0
MM
chmod 755 /usr/local/sbin/seoks-memmode
# 다시 시작해도 -500이 남게: 그 포트의 서비스에 drop-in 한 장(본문은 안 고침, 지금 재시작하지 않음 — 다음 재시작부터)
for port in 80 443 8787; do
  for pid in $(ss -ltnpH "sport = :$port" 2>/dev/null | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u); do
    U=$(sed -n 's/^0:://p' /proc/$pid/cgroup 2>/dev/null | grep -o '[^/]*\.service$' || true)
    case "$U" in ""|seoks-*) continue;; esac
    mkdir -p "/etc/systemd/system/$U.d"
    printf '[Service]\nOOMScoreAdjust=-500\n' > "/etc/systemd/system/$U.d/seoks-oom.conf"
    echo "보호: $U(:$port) → OOMScoreAdjust=-500"
  done
done
# 예전 판(줄마다 저장소 한 벌씩)의 폴더는 지운다 — 이제 저장소마다 한 벌(repos/all)
for d in "$ROOT"/repos/*/; do
  b=$(basename "$d"); [ -n "$b" ] && [ "$b" != all ] && [ "$b" != "*" ] && rm -rf -- "$ROOT/repos/$b"
done
# 실행기 묶음 처음 값(밤 한도) — 그 뒤로는 seoks-memmode가 시간대별로 바꿈
read -r HIGHM MAXM < <(python3 -c "import json;m=json.load(open('$R/jobs.json')).get('server',{}).get('mem',{}).get('night',{});print(m.get('high','1250M'),m.get('max','1400M'))")
QUOTA=$(( NCPU > 1 ? (NCPU - 1) * 100 : 60 ))

say "10/10 systemd(seoks.slice · seoks-runner@all·@light 1분마다 · seoks-memmode 1분마다)"
cat > /etc/systemd/system/seoks.slice <<EOF
[Unit]
Description=Seoks 서버 실행기 묶음(구구탑 게임보다 뒤로)
[Slice]
MemoryHigh=${HIGHM}
MemoryMax=${MAXM}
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
# 메모리가 모자라면 본부 작업이 먼저 죽는다(게임·Caddy·Nova는 -500)
OOMScoreAdjust=500
Environment=HOME=$ROOT/home SEOKS_ROOT=$ROOT SEOKS_SECRETS=$SEC
# + = root로: 비밀값 파일 그룹 읽기를 되돌린 뒤(구구탑 seoks-set-token이 root 600으로 바꿔도) seoks로 돈다
ExecStartPre=+/usr/local/sbin/seoks-fixperm
ExecStart=$ROOT/bin/seoks-tick %i
TimeoutStartSec=infinity
EOF
cat > /etc/systemd/system/seoks-memmode.service <<EOF
[Unit]
Description=Seoks 시간대별 메모리 한도·게임 보호
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/seoks-memmode
EOF
cat > /etc/systemd/system/seoks-memmode.timer <<EOF
[Unit]
Description=Seoks 메모리 한도 1분 시계
[Timer]
OnCalendar=*-*-* *:*:30
AccuracySec=5s
[Install]
WantedBy=timers.target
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
TIMERS="all light light2"   # 12/25 작은 자리 둘째(light2, 남은 메모리 450MB 넘을 때만 — jobs.json server.light_slots 1이면 쉼) · 2GB 모드: 큰 자리(all)·작은 자리(light) — 둘 다 모든 줄을 본다(줄은 순서·상태 이름만)
systemctl daemon-reload
systemctl enable --now -q seoks-memmode.timer
/usr/local/sbin/seoks-memmode || true
if [ "$START" = 1 ] && [ -n "$(tokval)" ]; then
  for L in $TIMERS; do systemctl enable --now -q "seoks-runner@$L.timer"; done
  # 작업표에서 빠진 줄의 타이머는 끈다
  for U in $(systemctl list-units --all --plain --no-legend 'seoks-runner@*.timer' | awk '{print $1}'); do
    L=${U#seoks-runner@}; L=${L%.timer}; echo " $TIMERS " | grep -q " $L " || systemctl disable --now -q "$U"
  done
  echo "켠 타이머: seoks-runner@{$TIMERS}(큰 자리 하나 + 작은 자리 하나 — 줄: $LANES)"
else
  echo "타이머는 아직 안 켬(깃허브 토큰 없음 또는 --no-start)"
fi

say "끝 — 메모리 ${MEM_MB}MB·CPU ${NCPU}개 → 실행기 몫 지금 $(systemctl show -p MemoryMax --value seoks.slice | numfmt --to=iec)·CPU ${QUOTA}% (13~21시 700M, 그 밖 1400M)"
swapon --show || true
sudo -u seoks env HOME=$ROOT/home SEOKS_ROOT=$ROOT SEOKS_SECRETS=$SEC $ROOT/venv/bin/python $R/runner.py --dry | head -60 || true
echo
echo "비밀값 상태: sudo seoks-secret --list   ·   넣기: sudo seoks-secret 이름   ·   Cloudflare 두 값: sudo seoks-secret --from-ledger"
echo "구구탑 확인: 게임 서비스·nginx·포트는 이 스크립트가 바꾸지 않았다(systemctl status 로 그대로인지 한 번 보기)"
