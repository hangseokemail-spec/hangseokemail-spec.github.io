#!/bin/bash
# 시험용 주소 설치 대본: bash dev/mktest.sh <커밋> > install-test.sh
# 본 게임 설치 대본을 바탕으로 폴더, 사용자, 서비스, 포트, 주소를 모두 ururung-test 것으로 바꾸고 드라이브 기록은 뺀다. 본 게임은 건드리지 않는다
set -euo pipefail; cd "$(dirname "$0")/.."
bash dev/mkinstall.sh "$1" | python3 -c '
import re,sys
s=sys.stdin.read()
s="\n".join(l for l in s.split("\n") if "ururung-drive.sh" not in l or l.startswith(" ") or "server/deploy/ururung-drive.sh" in l and re.search(r"[0-9a-f]{64}",l))
def r(a,b,n=1):
    global s
    assert s.count(a)>=n,a
    s=s.replace(a,b)
r("K=/opt/game/ururung;","K=/opt/game/ururung-test;")
r("ururung.3-34-169-45","ururung-test.3-34-169-45"); r("REAL=ururung.seoks.app","REAL=ururung-test.seoks.app")
r(":18410",":18411",3)
r("is-active -q ururung ","is-active -q ururung-test ")
r("id ururung >","id ururung-test >"); r("nologin ururung\n","nologin ururung-test\n")
r("sudo -u ururung ","sudo -u ururung-test "); r("chown -R ururung:ururung ","chown -R ururung-test:ururung-test ")
r("cp $K/server/deploy/ururung.service $K/server/deploy/ururung-drive.service $K/server/deploy/ururung-drive.timer /etc/systemd/system/","sed -e \"s#/opt/game/ururung/#/opt/game/ururung-test/#g; s#18410#18411#; s#^User=.*#User=ururung-test#; s#^Group=.*#Group=ururung-test#; s#^ReadWritePaths=.*#ReadWritePaths=$K/data#; s#^Description=.*#Description=우르릉 사냥단 시험판#\" $K/server/deploy/ururung.service > /etc/systemd/system/ururung-test.service")
r("enable -q ururung;","enable -q ururung-test;"); r("restart ururung;","restart ururung-test;")
r("cat $K/server/deploy/caddy-block.txt;","sed -e \"s#^ururung\\.seoks\\.app, .*#$REAL, $TMPH {#; s#/opt/game/ururung/#/opt/game/ururung-test/#; s#18410#18411#; s#^\\theader {#\\theader {\\n\\t\\tX-Robots-Tag noindex#\" $K/server/deploy/caddy-block.txt;")
r("$B-ururung","$B-ururung-test",3)
r("systemctl enable -q --now ururung-drive.timer; sleep 15","sleep 15"); r("is-active caddy ururung ururung-drive.timer","is-active caddy ururung-test ururung")
r("mv app $K/www;","sed -i \"s/content=\\\"우르릉\\\"/content=\\\"우르릉 시험\\\"/; s/<title>우르릉 사냥단/<title>우르릉 시험판/\" app/index.html; sed -i \"s/\\\"우르릉\\\"/\\\"우르릉 시험\\\"/; s/\\\"우르릉 사냥단\\\"/\\\"우르릉 시험판\\\"/\" app/manifest.json; mv app $K/www;")
s=s.replace("화면, 주소, 드라이브 기록 타이머","화면, 주소").replace("서버 프로그램(127.0.0.1:18411)","시험용 주소만. 서버 프로그램(127.0.0.1:18411)").replace("# 되돌리기는 server/SERVER.md 맨 아래","# 본 게임(ururung)의 폴더, 기록, 서비스는 건드리지 않는다. 걷어내기는 server/SERVER.md 「시험용 주소」")
print(s,end="")'
