#!/bin/bash
# 헌터 필드 점수판 API 설치 — 서버(Ubuntu-2gb)에서 한 줄:  sudo bash /srv/seoks/hub/city-monster/server/install.sh
# 하는 일: 사용자 city-monster · /opt/city-monster/{app,data} · 서비스 city-monster-api(127.0.0.1:18300)
#          · 10분마다 허브 사본의 server.js가 바뀌면 복사·재시작 · Caddy hunter 블록에 /api/* 만 이 서버로
# 남의 서비스·포트·Caddy 블록은 건드리지 않는다. 다시 돌려도 안전(멱등).
set -euo pipefail
PORT=18300
SRC=/srv/seoks/hub/city-monster/server/server.js
[ -f "$SRC" ] || { echo "no $SRC (hub copy not updated yet?)"; exit 1; }

# 1) 포트 확인
if ss -ltnpH "sport = :$PORT" | grep -q . && ! systemctl is-active --quiet city-monster-api; then
  echo "port $PORT busy:"; ss -ltnpH "sport = :$PORT"; exit 1; fi

# 2) 사용자·폴더·코드
id city-monster >/dev/null 2>&1 || useradd -r -s /usr/sbin/nologin city-monster
install -d -o root -g root -m 755 /opt/city-monster/app
install -d -o city-monster -g city-monster -m 750 /opt/city-monster/data
install -o root -g root -m 644 "$SRC" /opt/city-monster/app/server.js

# 3) 서비스
cat > /etc/systemd/system/city-monster-api.service <<EOF
[Unit]
Description=Hunter Field score API
After=network.target
[Service]
User=city-monster
WorkingDirectory=/opt/city-monster/app
Environment=PORT=$PORT
Environment=DATA=/opt/city-monster/data
ExecStart=/usr/bin/node /opt/city-monster/app/server.js
Restart=always
RestartSec=3
MemoryMax=120M
[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now city-monster-api
systemctl restart city-monster-api
sleep 1
curl -s "http://127.0.0.1:$PORT/api/health"; echo

# 4) 코드 자동 맞춤(10분마다, 바뀌었을 때만) + 화면 폴더 동기화에서 server/ 빼기
cat > /etc/cron.d/city-monster-api <<'EOF'
# 헌터 필드 점수판 API — 허브 사본의 server.js가 바뀌면 복사하고 다시 시작
*/10 * * * * root cmp -s /srv/seoks/hub/city-monster/server/server.js /opt/city-monster/app/server.js || (install -m 644 /srv/seoks/hub/city-monster/server/server.js /opt/city-monster/app/server.js && systemctl restart city-monster-api)
EOF
chmod 644 /etc/cron.d/city-monster-api
if [ -f /etc/cron.d/city-monster-sync ] && ! grep -q "exclude server" /etc/cron.d/city-monster-sync; then
  cp /etc/cron.d/city-monster-sync /root/city-monster-sync.bak.$(date +%m%d-%H%M)
  sed -i 's#rsync #rsync --exclude server #' /etc/cron.d/city-monster-sync
fi
rm -rf /opt/city-monster/www/server

# 5) Caddy: hunter 블록에서 /api/* 만 점수판으로
CF=/etc/caddy/Caddyfile
if ! grep -q "reverse_proxy 127.0.0.1:$PORT" "$CF"; then
  cp "$CF" "$CF.bak.$(date +%m%d-%H%M)"
  python3 - "$CF" "$PORT" <<'PY'
import sys,re
p,port=sys.argv[1],sys.argv[2]
s=open(p).read()
i=s.find('hunter.seoks.app')
if i<0: sys.exit('hunter block not found')
j=s.find('{',i); depth=0; k=j
while True:
    if s[k]=='{': depth+=1
    elif s[k]=='}':
        depth-=1
        if depth==0: break
    k+=1
blk=s[j:k+1]
m=re.search(r'\n(\s*)root \* /opt/city-monster/www\s*\n\s*file_server[^\n]*',blk)
if not m: sys.exit('root/file_server lines not found in hunter block')
ind=m.group(1)
new=(f"\n{ind}handle /api/* {{\n{ind}\treverse_proxy 127.0.0.1:{port}\n{ind}}}\n"
     f"{ind}handle {{\n{ind}\troot * /opt/city-monster/www\n{ind}\tfile_server\n{ind}}}")
blk2=blk[:m.start()]+new+blk[m.end():]
open('/tmp/Caddyfile.new','w').write(s[:j]+blk2+s[k+1:])
PY
  caddy validate --config /tmp/Caddyfile.new --adapter caddyfile >/dev/null 2>&1 || { echo "caddy validate FAILED - Caddyfile not changed"; exit 1; }
  cp /tmp/Caddyfile.new "$CF"
  systemctl reload caddy
fi
sleep 2
echo "health: $(curl -s https://hunter.seoks.app/api/health)"
echo "site:   $(curl -s -o /dev/null -w '%{http_code}' https://hunter.seoks.app/)"
systemctl is-active city-monster-api caddy gugutop | tr '\n' ' '; echo
echo "DONE city-monster-api on 127.0.0.1:$PORT"
