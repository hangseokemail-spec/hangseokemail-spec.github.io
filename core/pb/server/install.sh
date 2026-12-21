#!/bin/bash
# 통합 PB 텔레그램 봇 설치. gugutop-aws에서 root로 한 번. 다시 돌려도 된다.
#   sudo bash /srv/seoks/hub/core/pb/server/install.sh            설치
#   sudo bash /srv/seoks/hub/core/pb/server/install.sh --remove   끄고 지우기(답 기록은 남김)
# 하는 일은 셋뿐이다: 상태 폴더 하나, /usr/local/sbin/seoks-pb-env, systemd의 seoks-pb.service.
# 포트를 열지 않고 Caddy, 실행기 작업표, 기존 봇, 자산관리사는 건드리지 않는다.
# 웹 터미널이 한글을 못 보여 줘서 화면 글은 영어로만 쓴다.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
ROOT=/srv/seoks; HUB=$ROOT/hub; APP=$HUB/core/pb; ST=$ROOT/state/pb; PY=$ROOT/venv/bin/python
LEDGER=$ROOT/repos/all/seoks-ledger@main
SEC=/etc/seoks/secrets.env; UNIT=/etc/systemd/system/seoks-pb.service
say(){ echo "== $*"; }

if [ "${1:-}" = "--remove" ]; then
  systemctl disable --now seoks-pb 2>/dev/null || true
  rm -f "$UNIT" /usr/local/sbin/seoks-pb-env; systemctl daemon-reload
  echo "removed. Records are kept in $ST"; exit 0
fi

say "1/5 files"
for f in "$APP/telegram.py" "$HUB/core/regime/engine.py" "$HUB/ta/engine.py" "$HUB/fund/app.py" "$PY"; do
  [ -e "$f" ] || { echo "missing: $f (merge PR 25-28 first, then wait 5 minutes)"; exit 1; }
done
id seoks >/dev/null
[ -d "$LEDGER/radar/cards_api" ] && echo "earnings-call cards: found" || echo "WARNING: $LEDGER/radar/cards_api not found, fundamental answers will miss earnings calls"
install -d -o seoks -g seoks -m 700 "$ST" "$ST/cache"

say "2/5 bot token"
has(){ grep -qE "^$1=.+" "$SEC"; }
if ! has PB_BOT_TOKEN; then
  echo "Paste the NEW bot token from BotFather, then press Enter. It stays hidden."
  /usr/local/sbin/seoks-secret PB_BOT_TOKEN
fi
has PB_BOT_TOKEN || { echo "no token, stopped"; exit 1; }
# 다른 봇의 토큰이면 두 프로그램이 서로 글을 빼앗는다
python3 - "$SEC" <<'PY' || { echo "This token is already used by another bot here. Make a new bot in BotFather, run: sudo seoks-secret PB_BOT_TOKEN"; exit 1; }
import sys
v = {}
for l in open(sys.argv[1], encoding='utf-8'):
    k, eq, x = l.strip().partition('=')
    if eq:
        v[k] = x.strip('\'"')
sys.exit(any(k != 'PB_BOT_TOKEN' and x == v['PB_BOT_TOKEN'] for k, x in v.items()))
PY

say "3/5 service"
# 금고에서 이 서비스가 쓰는 줄만 건넨다. 값은 화면에 나오지 않는다
cat > /usr/local/sbin/seoks-pb-env <<'EOK'
#!/bin/sh
umask 077
T=$(mktemp /run/seoks-pb/.e.XXXXXX)
for N in PB_BOT_TOKEN ANTHROPIC_API_KEY ANTHROPIC_API_KEY_B; do
  V=$(sed -n "s/^$N=//p" /etc/seoks/secrets.env | tail -n1 | tr -d '\r\042\047')
  [ -n "$V" ] && printf '%s=%s\n' "$N" "$V" >> "$T"
done
mv -f "$T" /run/seoks-pb/env   # root 0600. systemd가 읽어 서비스에 넣는다
EOK
chmod 755 /usr/local/sbin/seoks-pb-env
paired(){ python3 -c "import json,sys;sys.exit(not json.load(open('$ST/telegram.json')).get('owner'))" 2>/dev/null; }
if paired; then rm -f "$ST/pair.env"
elif [ ! -s "$ST/pair.env" ]; then
  ( umask 077; python3 -c "import secrets;print('PB_PAIR_CODE=%08d' % secrets.randbelow(10**8))" > "$ST/pair.env" )
fi
cat > "$UNIT" <<EOS
[Unit]
Description=Seoks PB telegram bot (core/pb)
After=network-online.target
Wants=network-online.target
[Service]
User=seoks
Group=seoks
UMask=0077
Slice=seoks.slice
MemoryMax=600M
Nice=5
OOMScoreAdjust=500
RuntimeDirectory=seoks-pb
RuntimeDirectoryPreserve=yes
ExecStartPre=+/usr/local/sbin/seoks-pb-env
# '-'는 첫 줄(ExecStartPre)이 이 파일을 만들기 전에도 넘어가라는 뜻. 봇은 그 뒤에 읽는다
EnvironmentFile=-/run/seoks-pb/env
EnvironmentFile=-$ST/pair.env
Environment=HOME=$ROOT/home PATH=$ROOT/venv/bin:$ROOT/node/bin:/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
Environment=PB_STATE=$ST FUND_CACHE=$ST/cache LEDGER=$LEDGER
# GPT는 계정 B 로그인만 쓴다. 계정 A의 로그인은 실행기 작업이 매번 꺼내고 되넣는 것이라, 여기서 갱신하면 그 작업들이 끊긴다
Environment=CODEX_HOME=$ROOT/home/.codex-b SEOKS_CODEX_STATE=$ST/codex_state.json
ExecStart=$PY $APP/telegram.py
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
EOS
systemctl daemon-reload

say "4/5 checks (one real question to every app and model, 1 to 4 minutes)"
systemctl stop seoks-pb 2>/dev/null || true
install -d -o seoks -g seoks -m 755 /run/seoks-pb; /usr/local/sbin/seoks-pb-env
# 서비스와 똑같은 환경에서 한 번 물어본다. 텔레그램으로는 아무것도 보내지 않는다
systemd-run --quiet --pipe --wait --collect --uid=seoks --gid=seoks --slice=seoks.slice \
  -p "EnvironmentFile=/run/seoks-pb/env" -p "MemoryMax=600M" \
  $(sed -n 's/^Environment=//p' "$UNIT" | tr ' ' '\n' | sed 's/^/--setenv=/') \
  "$PY" "$APP/server/check.py" || { echo "check failed, the service was NOT started. Send this screen to Claude."; exit 1; }

say "5/5 start"
systemctl enable --quiet seoks-pb; systemctl restart seoks-pb; sleep 5
systemctl is-active seoks-pb
paired || echo "Now open the new bot in Telegram and send this number: $(cut -d= -f2 "$ST/pair.env")"
