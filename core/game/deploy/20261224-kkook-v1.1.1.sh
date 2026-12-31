#!/bin/bash
# 꼬옥! 이불공방 v1.1.1(아이디를 본인이 바꾸기): 화면과 server.js를 함께 바꾸고 kkook을 다시 켠다. 기록(data)과 표 구조는 그대로
# 되돌리기: /opt/game/kkook 에서 www·server 를 www.bak.<때>·server.bak.<때> 로 되돌리고 systemctl restart kkook. 기록 사본은 data/bak/
set -euo pipefail
H=d0e0c38338b9c795013771acb65207ece8b3daca
U=https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/$H/core/signal/game/files/kkook
K=/opt/game/kkook
T=$(mktemp -d $K/.new.XXXX); trap 'rm -rf "$T"' EXIT; chmod 755 $T; cd $T
curl -fsS -o app.sha256 $U/app.sha256; echo "6231a64699450458d1ab89daf26bd65c1f585cb095dd8073a7e068bea74fb277  app.sha256" | sha256sum -c --quiet
cp -a $K/server server   # 바뀐 두 파일만 새로 받고 나머지는 지금 것
{ sed 's/^[0-9a-f]*  \.\//app\//' app.sha256; echo server/server.js; echo server/test.js; } | while read -r f; do echo "url = \"$U/$f\""; echo "output = \"$f\""; done > list
curl -fsS --retry 3 --create-dirs --parallel --parallel-max 8 -K list
sha256sum -c --quiet <<'S'
0ad36a376357aec4f9fe79d2a160e1d3b38dbd2b51c579fcd4629af0bf8d1392  server/admin.js
7beb221df3b646a4f91b55d6623fdfc9b5b43208d68232ca8af420aceb496466  server/export.js
40afe8a448f4d5526f91208ae7d1af2ac875fffe9211d9770ac893a95a480ad6  server/save.js
29fbb01ebe40e35d00e6cf384bae77927bc6425e56a8f694d405e021245467ff  server/server.js
94b0ebe20fa5cc4612993ec0cddf66c906bbfa9b07743047086039cc07ae66e3  server/test.js
S
(cd app; sha256sum -c --quiet ../app.sha256; [ "$(find . -type f | wc -l)" = 107 ])
chown -R root:root app server; find app server -type d -exec chmod 755 {} +; find app server -type f -exec chmod 644 {} +
echo "TEST $(cd $T/server && sudo -u kkook node --no-warnings test.js 2>&1 | tail -1)" | tee result; grep -q '41개 가운데 41개' result
B=$(date +%m%d-%H%M%S); D=$K/data
count(){ sudo -u kkook node --no-warnings -e 'const{DatabaseSync:D}=require("node:sqlite");const d=new D(process.argv[1],{readOnly:true});const n=t=>d.prepare("SELECT COUNT(*) n FROM "+t).get().n;console.log("users="+n("users")+" plays="+n("plays"))' "$1"; }
sudo -u kkook mkdir -p -m 700 $D/bak
sudo -u kkook node --no-warnings -e 'const{DatabaseSync:D}=require("node:sqlite");new D(process.argv[1]).exec("VACUUM INTO \x27"+process.argv[2]+"\x27")' $D/kkook.db $D/bak/kkook-$B.db
A=$(count $D/bak/kkook-$B.db); echo "DB_COPY $A"
mv $K/server $K/server.bak.$B; mv server $K/server; mv $K/www $K/www.bak.$B; mv app $K/www
back(){ echo ROLLBACK; mv $K/server $K/server.bad.$B; mv $K/server.bak.$B $K/server; mv $K/www $K/www.bad.$B; mv $K/www.bak.$B $K/www; systemctl restart kkook; exit 1; }
systemctl restart kkook || back; sleep 3; curl -fsS -m 10 http://127.0.0.1:18400/health || back; echo
Z=$(count $D/kkook.db) || back; echo "DB_NOW $Z"
echo "WWW v$(cat $K/www/VERSION) backup=$B"
for p in / /api/me /VERSION /data/ /data/bak/ /server/server.js; do curl -s -m 20 -o /dev/null -w "%{http_code} $p\n" https://kkook.seoks.app$p || true; done
systemctl is-active caddy kkook kkook-drive.timer mongle mongle-0184.timer | tr '\n' ' '; echo; echo INSTALLED
