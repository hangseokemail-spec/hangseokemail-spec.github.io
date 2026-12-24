#!/bin/bash
# 몽글시티 v0.1.8.4 올리기(12/24 21시 뒤 한 번). 준비: prep, 올리기: run
# 준비 때 비공개 장부에서 변경분 묶음을 받아 두고, 올리기가 실패하면 옛 판으로 되돌린다.
# app/data는 서버에서 /opt/mongle/data로 가는 연결이라 git reset --hard를 쓰지 않는다(연결이 지워짐). 되돌릴 때는 폴더째 바꾼다.
set -u
W=/opt/mongle/deploy-0184; A=/opt/mongle/app; OLD=98c39e3; NEW=e44fd9926c01bb9aaee0bdee8d99dda54865d6bb
SUM=0693fa5e3e5afac714733949065726a5b5caedf07941184c795a6b5a876bcf47
REF=fca6d938a0960507493b1e28df405e98a40342af
g(){ runuser -u mongle -- env HOME=/opt/mongle git -C $A "$@"; }
ready(){ echo "$SUM  $W/m.bundle" | sha256sum -c --quiet && [ "$(g rev-parse --short=7 HEAD)" = $OLD ] && [ "$(g status --porcelain | tr -d ' \n')" = "Ddata/.gitkeep??data" ] && [ -L $A/data ] && g bundle verify -q $W/m.bundle; }
health(){ for i in $(seq 20); do curl -fsS -m 3 127.0.0.1:18200/health 2>/dev/null | grep -q "\"$1\"" && return 0; sleep 2; done; return 1; }
case "${1:-}" in
prep)
  mkdir -p $W; T=$(sed -n 's/^GITHUB_TOKEN=//p' /etc/seoks/secrets.env | tail -n1)
  curl -fsS -H @<(printf 'Authorization: Bearer %s\n' "$T") -H 'Accept: application/vnd.github.raw' -o $W/m.bundle "https://api.github.com/repos/hangseokemail-spec/seoks-ledger/contents/mail/game/files/mongle-v0.1.8.4.bundle?ref=$REF"
  chmod 755 $W; chmod 644 $W/m.bundle; ready && echo READY || { echo NOT_READY; exit 1; } ;;
run)
  exec >>$W/log 2>&1; date; ready || { echo NOT_READY; exit 1; }
  # 접속한 사람이 있으면 최대 1시간 기다린다
  for i in $(seq 60); do curl -fsS -m 3 127.0.0.1:18200/health | grep -q '"online":0' && break; [ $i = 60 ] && { echo BUSY; exit 1; }; sleep 60; done
  systemctl stop mongle; cp -a /opt/mongle/data $W/data-before && cp -a $A $W/app-before || { systemctl start mongle; echo BACKUP_FAILED; exit 1; }
  if g fetch -q $W/m.bundle main && g merge -q --ff-only $NEW && [ -L $A/data ] && systemctl start mongle && health v0.1.8.4; then echo "DEPLOYED $(date)"
  else echo ROLLBACK; systemctl stop mongle; mv $A $W/app-failed && cp -a $W/app-before $A; systemctl start mongle; health v0.1.8.3 && echo "RESTORED $(date)"; exit 1; fi ;;
esac
