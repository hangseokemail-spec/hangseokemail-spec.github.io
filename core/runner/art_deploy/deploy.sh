#!/bin/bash
# seoks-art-deploy SRC  — root helper for 명화 탐정(art) auto deploy (O-hq-art자동배포, 2026-12-04 선생님 승인).
# Installed as /usr/local/sbin/seoks-art-deploy (root:root 0755) by core/runner/art_deploy/install.sh.
# The runner user `seoks` may run ONLY this file via sudo (sudoers line written by install.sh).
# Changing this hub file does nothing until install.sh is run again (the root copy is what runs).
# Steps: check SRC → VERSION bigger than server? → backup /opt/art/app (tgz, no node_modules) →
#        copy server.js game.json puzzles.json package*.json VERSION www/ (never /opt/art/data) →
#        npm ci only if package-lock changed → restart art only if server-side files changed →
#        /api/health + puzzles count + screen version → on failure restore backup and restart.
# Output: English only (Lightsail terminal). Last line "RESULT ..." is read by core/runner/art_deploy.py.
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root LC_ALL=C
APP=/opt/art/app; BK=/opt/art/backup; PORT=18120; SVC=art
SRVFILES="server.js game.json puzzles.json package.json package-lock.json"
die(){ echo "RESULT fail $*"; exit 1; }

SRC=${1:-}
[ -n "$SRC" ] || die "no-src"
SRC=$(realpath -e -- "$SRC") || die "no-src"
case "$SRC" in /srv/seoks/*) ;; *) die "src-outside-/srv/seoks";; esac
[ -d "$APP" ] || die "no-$APP"
for f in VERSION $SRVFILES www/index.html; do
  [ -f "$SRC/$f" ] && [ ! -L "$SRC/$f" ] || die "missing-$f"
done
[ -z "$(find "$SRC/www" -type l -print -quit)" ] || die "symlink-in-www"

exec 9>/run/seoks-art-deploy.lock
flock -n 9 || die "busy"

ver(){ tr -dc '0-9.' < "$1" | head -c 20; }
NEW=$(ver "$SRC/VERSION")
[[ "$NEW" =~ ^[0-9]+(\.[0-9]+)*$ ]] || die "bad-version"
CUR=""
[ -f "$APP/VERSION" ] && CUR=$(ver "$APP/VERSION")
[ -n "$CUR" ] || CUR=$(grep -o 'class="version">v[0-9.]*' "$APP/www/index.html" 2>/dev/null | grep -o '[0-9.]*$' | head -1 || true)
[ -n "$CUR" ] || CUR=0
if [ "$NEW" = "$CUR" ] || [ "$(printf '%s\n%s\n' "$CUR" "$NEW" | sort -V | tail -1)" != "$NEW" ]; then
  echo "RESULT same v$CUR (repo v$NEW)"; exit 0
fi
grep -q "v$NEW" "$SRC/www/index.html" || die "screen-version-not-v$NEW"
node --check "$SRC/server.js" || die "server.js-syntax"
python3 -c 'import json,sys
for p in sys.argv[1:]: json.load(open(p))' "$SRC/game.json" "$SRC/puzzles.json" "$SRC/package.json" "$SRC/package-lock.json" || die "json-broken"
WANT=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$SRC/puzzles.json")

# disk: need room for backup + new copy
NEED=$(( $(du -sm --exclude=node_modules "$APP" | cut -f1) + $(du -sm "$SRC/www" | cut -f1) + 200 ))
FREE=$(df -Pm /opt | awk 'NR==2{print $4}')
[ "$FREE" -gt "$NEED" ] || die "disk-free-${FREE}MB-need-${NEED}MB"

sumsrv(){ { (cd "$1" && sha256sum $SRVFILES 2>/dev/null) || true; } | sha256sum | cut -c1-16; }
OLD_SRV=$(sumsrv "$APP"); OLD_LOCK=$(sha256sum "$APP/package-lock.json" 2>/dev/null | cut -c1-16 || echo none)

install -d -m 0750 "$BK"
TS=$(date +%Y%m%d-%H%M%S)
BACK="$BK/app-$TS-v$CUR.tgz"
tar czf "$BACK" --exclude=node_modules -C /opt/art app || die "backup"
ls -1t "$BK"/app-*.tgz 2>/dev/null | tail -n +3 | xargs -r rm -f   # keep newest 2
echo "backup $BACK ($(du -sh "$BACK" | cut -f1))"

health(){  # $1 = expected puzzles
  local i out
  for i in $(seq 1 30); do
    out=$(curl -fsS -m 3 "http://127.0.0.1:$PORT/api/health" 2>/dev/null || true)
    if [ -n "$out" ] && python3 -c 'import json,sys; d=json.loads(sys.argv[1]); sys.exit(0 if d.get("ok") and d.get("puzzles")==int(sys.argv[2]) else 1)' "$out" "$1"; then
      echo "health $out"; return 0; fi
    sleep 1
  done
  echo "health-bad ${out:-none}"; return 1
}

rollback(){
  echo "rollback from $BACK"
  local T; T=$(mktemp -d /opt/art/.rb.XXXX)
  tar xzf "$BACK" -C "$T"
  for f in $SRVFILES VERSION; do rm -f "$APP/$f"; [ -f "$T/app/$f" ] && cp -p "$T/app/$f" "$APP/$f"; done
  rm -rf "$APP/www.bad"; mv "$APP/www" "$APP/www.bad" 2>/dev/null || true; mv "$T/app/www" "$APP/www"; rm -rf "$APP/www.bad" "$T"
  if [ "$LOCK_CHANGED" = 1 ]; then (cd "$APP" && npm ci --omit=dev --ignore-scripts --no-audit --no-fund --loglevel=error) || true; fi
  chown -R root:root "$APP"; chmod -R a+rX,go-w "$APP"
  systemctl restart "$SVC" || true
  local P; P=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$APP/puzzles.json" 2>/dev/null || echo 0)
  if health "$P"; then echo "RESULT fail $1 (rolled back to v$CUR, healthy)"; else echo "RESULT fail $1 (rolled back to v$CUR, STILL UNHEALTHY)"; fi
  exit 1
}

LOCK_CHANGED=0
STAGE=$(mktemp -d /opt/art/.stage.XXXX)
cp -r "$SRC/www" "$STAGE/www"
for f in $SRVFILES VERSION; do cp "$SRC/$f" "$STAGE/$f"; done
chown -R root:root "$STAGE"; chmod -R a+rX,go-w "$STAGE"
for f in $SRVFILES VERSION; do mv -f "$STAGE/$f" "$APP/$f"; done
rm -rf "$APP/www.old"; mv "$APP/www" "$APP/www.old"; mv "$STAGE/www" "$APP/www"; rm -rf "$APP/www.old" "$STAGE"
echo "copied v$CUR -> v$NEW (data untouched)"

NEW_SRV=$(sumsrv "$APP"); NEW_LOCK=$(sha256sum "$APP/package-lock.json" | cut -c1-16)
NPM=no; RESTART=no
if [ "$NEW_LOCK" != "$OLD_LOCK" ] || [ ! -d "$APP/node_modules" ]; then
  LOCK_CHANGED=1; NPM=yes
  (cd "$APP" && npm ci --omit=dev --ignore-scripts --no-audit --no-fund --loglevel=error) || rollback "npm-ci"
  chown -R root:root "$APP/node_modules"; chmod -R a+rX,go-w "$APP/node_modules"
fi
if [ "$NEW_SRV" != "$OLD_SRV" ]; then
  RESTART=yes
  systemctl restart "$SVC" || rollback "restart"
fi
health "$WANT" || rollback "health"
grep -q "v$NEW" "$APP/www/index.html" || rollback "screen-version"
echo "RESULT ok v$CUR->v$NEW restart=$RESTART npm=$NPM puzzles=$WANT"
