#!/bin/bash
# 명화 탐정(art) auto deploy — one-time root install (O-hq-art자동배포, 2026-12-04 선생님 "자동 배포 통로 승인").
#   sudo bash /srv/seoks/hub/core/runner/art_deploy/install.sh      (safe to re-run; re-run after deploy.sh changes)
# What it does (nothing else: no ports, no Caddy, no other services, no packages):
#   1. copies core/runner/art_deploy/deploy.sh -> /usr/local/sbin/seoks-art-deploy (root:root 0755)
#   2. /etc/sudoers.d/seoks-art-deploy: user seoks may run ONLY that file as root, no password (checked by visudo)
#   3. /opt/art/backup (root, 0750)
#   4. checks: can the runner token read the private repo hangseokemail-spec/art? art service + health now
# After this, runner job art-deploy (every 10 min) installs a new main when VERSION is bigger.
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HUB=/srv/seoks/hub; ROOT=/srv/seoks
say(){ echo "== $*"; }

say "0/4 checks"
id seoks >/dev/null 2>&1 || { echo "missing user seoks (runner not installed?)"; exit 1; }
[ -f "$HUB/core/runner/art_deploy/deploy.sh" ] || { echo "hub file missing - wait 1 minute for the runner to pull, then re-run"; exit 1; }
[ -d /opt/art/app ] || { echo "missing /opt/art/app"; exit 1; }

say "1/4 helper /usr/local/sbin/seoks-art-deploy"
install -o root -g root -m 0755 "$HUB/core/runner/art_deploy/deploy.sh" /usr/local/sbin/seoks-art-deploy
bash -n /usr/local/sbin/seoks-art-deploy && echo "helper ok ($(sha256sum /usr/local/sbin/seoks-art-deploy | cut -c1-12))"

say "2/4 sudoers"
T=$(mktemp); echo 'seoks ALL=(root) NOPASSWD: /usr/local/sbin/seoks-art-deploy' > "$T"
visudo -cf "$T" >/dev/null && install -o root -g root -m 0440 "$T" /etc/sudoers.d/seoks-art-deploy && echo "sudoers ok"
rm -f "$T"
sudo -u seoks sudo -n -l /usr/local/sbin/seoks-art-deploy >/dev/null 2>&1 && echo "seoks may run helper: yes" || echo "seoks may run helper: NO"

say "3/4 backup folder"
install -d -o root -g root -m 0750 /opt/art/backup; ls -ld /opt/art/backup

say "4/4 token can read private repo art?"
if sudo -u seoks env HOME=$ROOT/home GIT_TERMINAL_PROMPT=0 timeout 30 git ls-remote https://github.com/hangseokemail-spec/art refs/heads/main >/dev/null 2>&1; then
  echo "ART_REPO_READ: yes"
else
  echo "ART_REPO_READ: NO -> add repository 'art' (Contents: read) to the GitHub token in /etc/seoks/secrets.env, then: sudo seoks-set-token"
fi
systemctl is-active art || true
curl -s -m 5 127.0.0.1:18120/api/health; echo
grep -o 'class="version">v[0-9.]*' /opt/art/app/www/index.html | head -1 || true
echo "ART_DEPLOY_INSTALL_DONE - the runner job art-deploy will update within 10 minutes"
