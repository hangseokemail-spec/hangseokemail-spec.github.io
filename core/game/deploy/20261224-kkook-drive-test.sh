#!/bin/bash
# 꼬옥 기록 드라이브 올리기 시험: 임시 기록과 시험 폴더로 세 번 올려 새 파일이 늘지 않는지 보고, 시험한 것은 지운다. 그다음 진짜 타이머를 켠다
set -euo pipefail
cd /; X=$(sudo -u kkook mktemp -d /tmp/kkt.XXXX); R='seoks-drive:AI/Seoks App/꼬옥 기록 시험'; P=0
end(){ [ $P = 0 ] || kill $P 2>/dev/null || true; rm -rf "$X"; sudo -H -u seoks rclone purge "$R" 2>/dev/null || true; }; trap end EXIT
ss -ltnH | grep -q ':18498 ' && { echo PORT_BUSY; P=0; exit 1; }
sudo -u kkook env PORT=18498 DATA_DIR=$X node --no-warnings /opt/game/kkook/server/server.js & P=$!
sleep 2
cat > /tmp/kkt-put.js <<'J'
(async()=>{const n=process.argv[2],b='http://127.0.0.1:18498/api/',h={'content-type':'application/json'};const p=(a,d,c)=>fetch(b+a,{method:'POST',headers:{...h,cookie:c||''},body:JSON.stringify(d)});
const id='시험'+n,r=await p('join',{id,pw:require('crypto').randomBytes(9).toString('hex')}),c=r.headers.get('set-cookie').split(';')[0],u=(await r.json()).cur;
const s=await p('save',{uid:u,save:{},plays:[{k:'testplay000'+n,mode:'race',score:1000*n,rows:9,log:Array.from({length:121},(_,i)=>i)}]},c);console.log('put',n,s.status)})()
J
up(){ KKOOK_DATA=$X KKOOK_DEST="$R" KKOOK_STATE=$X/sum /usr/local/sbin/kkook-drive; }
ids(){ sudo -H -u seoks rclone lsjson "$R" --drive-export-formats csv | python3 -c 'import json,sys;[print(x["ID"][:14],x["MimeType"],x["Name"]) for x in sorted(json.load(sys.stdin),key=lambda x:x["Name"])]'; }
node /tmp/kkt-put.js 1; up; ids > $X/a; cat $X/a; echo "--- same data"; up
sleep 2; node /tmp/kkt-put.js 2; echo "--- changed data"; up; ids > $X/b; cut -d' ' -f1 $X/a | diff - <(cut -d' ' -f1 $X/b) && echo "SAME_FILES $(wc -l < $X/b)"
sudo -H -u seoks rclone cat "$R/이번 주 순위.csv" --drive-export-formats csv; echo; rm -f /tmp/kkt-put.js
diff <(cut -d' ' -f1 $X/a) <(cut -d' ' -f1 $X/b) >/dev/null && [ "$(wc -l < $X/b)" = 3 ] || { echo DRIVE_TEST_FAILED; exit 1; }
systemctl enable -q --now kkook-drive.timer; systemctl start kkook-drive.service; systemctl is-active kkook-drive.timer; echo DRIVE_ON
