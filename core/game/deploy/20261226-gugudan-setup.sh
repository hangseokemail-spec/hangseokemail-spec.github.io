#!/bin/bash
# 구구단 게임(gugudan.seoks.app). root로 실행. 순서: check → addr → auto
#  check  서버의 기존 토큰으로 gugu81을 읽을 수 있는지만 봄(아무것도 바꾸지 않음)
#  addr   정한 커밋의 파일 둘을 놓고 주소를 엶. 다른 주소의 응답이 달라지면 되돌림
#  auto   gugu81의 main에 새 dist/nine이 올라오면 5분 안에 받아 가는 타이머를 켬
# 새 키, 토큰, 포트를 만들지 않음. /etc/seoks/secrets.env는 읽기만 함
set -uo pipefail
COMMIT=76cfa4db2aabda8687a88c800ed7d46f27f8a39b
SUM_I=fa09001d5a4e151d6f6feca2358666b796279375e74e9ffb91ed62e72815b07b
SUM_P=1e047a0686635ac09108e8e15f99e67ab0affa1f492d4efe11f4187d5693d1a9
R=${GD_ROOT:-/opt/gugudan}; URL=${GD_URL:-https://github.com/hangseokemail-spec/gugu81.git}
SEC=${GD_SEC:-/etc/seoks/secrets.env}; C=/etc/caddy/Caddyfile; G=$R/repo.git

hide(){ sed -E 's/(github_pat_|gh[a-z]_)[A-Za-z0-9_]*/[hidden]/g'; }
g(){ ( export GIT_TERMINAL_PROMPT=0 GITHUB_TOKEN="$(sed -n 's/^GITHUB_TOKEN=//p' "$SEC" 2>/dev/null | tail -n1 | tr -d "\"'")"
  git -c credential.helper= -c 'credential.helper=!f(){ echo username=x-access-token; echo password=$GITHUB_TOKEN; }; f' "$@" ) 2> >(hide >&2); }

case ${1:-} in
check) g ls-remote "$URL" refs/heads/main | grep -q . && echo READ_OK || { echo READ_FAIL; exit 1; };;

update) # 타이머가 부름. main의 dist/nine이 바뀌었을 때만 바꿔 끼움
  exec 9>"$R/.lock"; flock -n 9 || exit 0
  [ -d "$G" ] || git init -q --bare "$G" || exit 1
  g -C "$G" fetch -q --depth 1 "$URL" main || { echo FETCH_FAIL; exit 1; }
  H=$(git -C "$G" rev-parse FETCH_HEAD:dist/nine 2>/dev/null) || exit 0
  [ "$H" = "$(cat "$R/.tree" 2>/dev/null)" ] && exit 0
  T=$(mktemp -d "$R/new.XXXX"); trap 'rm -rf "$T"' EXIT
  for f in index.html pongdang.html; do
    git -C "$G" cat-file blob "$H:$f" > "$T/$f" || { echo "BAD $f missing"; exit 1; }
    [ "$(stat -c %s "$T/$f")" -gt 100000 ] && head -c 200 "$T/$f" | grep -qi '<!doctype html' && tail -c 200 "$T/$f" | grep -qi '</html>' || { echo "BAD $f"; exit 1; }
  done
  rm -rf "$R/www.prev"; cp -a "$R/www" "$R/www.prev"
  for f in pongdang.html index.html; do install -m 644 "$T/$f" "$R/www/.$f.new" && mv "$R/www/.$f.new" "$R/www/$f" || exit 1; done
  echo "$H" > "$R/.tree"; echo "UPDATED $(git -C "$G" rev-parse --short FETCH_HEAD)";;

addr)
  [ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
  grep -q '^gugudan\.seoks\.app' $C && { echo ALREADY; exit 1; }
  echo "players: $(curl -s -m 5 127.0.0.1/status | head -c 200)"
  install -d -m 755 $R $R/www; T=$(mktemp -d); N=$(mktemp); trap 'rm -rf $T $N' EXIT
  if [ -n "${2:-}" ]; then cp "$2/index.html" "$2/pongdang.html" "$T/"   # 파일을 따로 옮긴 경우 그 폴더
  else
    git init -q --bare $G; g -C $G fetch -q --depth 1 "$URL" $COMMIT || { echo FETCH_FAIL; exit 1; }
    for f in index.html pongdang.html; do git -C $G cat-file blob FETCH_HEAD:dist/nine/$f > $T/$f; done
  fi
  printf '%s  %s\n' $SUM_I $T/index.html $SUM_P $T/pongdang.html | sha256sum -c --quiet || { echo SUM_DIFF; exit 1; }
  install -m 644 $T/*.html $R/www/; echo FILES_OK
  S0=$(sha256sum < $C); cp $C $N; cat >> $N <<'K'

# gugudan: static files only, /opt/gugudan/www
gugudan.seoks.app, gugudan.3-34-169-45.sslip.io {
	tls {
		issuer acme {
			disable_http_challenge
		}
	}
	encode gzip
	header Cache-Control "no-cache"
	root * /opt/gugudan/www
	file_server {
		hide .*
	}
}
K
  caddy validate --config $N --adapter caddyfile 2>&1 | tail -1 | grep -q 'Valid configuration' || { echo INVALID; exit 1; }
  L=$(grep -oE '^[a-z0-9.,: -]+\{' $C | tr -d ' {' | tr ',' '\n' | grep -E 'seoks\.app|sslip\.io' | sort)
  codes(){ for h in $L; do echo "$h $(curl -s -m 10 -o /dev/null -w '%{http_code}/%{ssl_verify_result}' --resolve $h:443:127.0.0.1 https://$h/)"; done; }
  A=$(codes); [ "$(sha256sum < $C)" = "$S0" ] || { echo CHANGED_BY_OTHER; exit 1; }
  B=$C.bak.$(date +%m%d-%H%M%S)-gugudan; cp -p $C $B; cat $N > $C
  if systemctl reload caddy && sleep 4 && Z=$(codes) && [ "$A" = "$Z" ]; then echo "RELOADED sites=$(echo "$L" | wc -l) same backup=$B"
  else echo ROLLBACK; diff <(echo "$A") <(echo "${Z:-}"); cat $B > $C; systemctl reload caddy; exit 1; fi
  for i in 1 2 3 4 5 6; do sleep 10; O=$(curl -s -m 10 -o /dev/null -w '%{http_code} ssl=%{ssl_verify_result}' https://gugudan.seoks.app/); [ "$O" = "200 ssl=0" ] && break; done
  echo "gugudan $O / pongdang $(curl -s -m 20 -o /dev/null -w '%{http_code}' https://gugudan.seoks.app/pongdang.html)"
  echo "active: $(systemctl is-active caddy gugutop | tr '\n' ' ')";;

auto)
  [ "$(id -u)" = 0 ] || { echo NEED_ROOT; exit 1; }
  [ -s $R/www/index.html ] || { echo RUN_ADDR_FIRST; exit 1; }
  "$0" check || { echo "NO_AUTO: token cannot read gugu81"; exit 1; }
  install -m 755 "$0" /usr/local/sbin/gugudan-setup
  cat > /etc/systemd/system/gugudan-update.service <<'U'
[Unit]
Description=gugudan static update from gugu81 main
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/gugudan-setup update
TimeoutStartSec=120
Nice=10
U
  cat > /etc/systemd/system/gugudan-update.timer <<'U'
[Unit]
Description=gugudan update every 5 minutes
[Timer]
OnBootSec=3min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
U
  systemctl daemon-reload && systemctl enable --now gugudan-update.timer && systemctl start gugudan-update.service
  echo "timer: $(systemctl is-active gugudan-update.timer) last: $(systemctl show -p Result --value gugudan-update.service)";;
*) echo "check | addr [folder] | auto | update"; exit 2;;
esac
