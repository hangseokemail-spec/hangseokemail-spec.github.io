#!/bin/bash
# Seoks server mailbox installer (order O-hq-mailbox, 2026-11-29). Run as root on gugutop-aws (Lightsail Ubuntu-2gb):
#   sudo bash /srv/seoks/hub/core/runner/mailbox/install.sh        (install / re-run safely)
# What it does (nothing else is touched - no ports, no services, no Caddy, no firewall, no packages):
#   1. group seoks-mail; users ubuntu (app accounts use the Lightsail terminal) and seoks (runner) join it
#   2. /srv/seoks/mailbox/{in,out}/<app>/ (+ in/<app>/{sent,held}) owner seoks, group seoks-mail, mode 2770
#      apps: paldo gugutop blockpang chilgyo (more are created later by the runner job mailbox-bridge)
#   3. default ACL group rwX if setfacl exists (so files written by either side stay group-writable)
#   4. README.md copied from the hub (core/runner/mailbox/README.md)
#   5. checks: ubuntu and seoks can write a test file, then it is removed
# Output is English only (the Lightsail web terminal cannot show Korean).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
HUB=/srv/seoks/hub
M=/srv/seoks/mailbox
APPS="paldo gugutop blockpang chilgyo"
say(){ echo "== $*"; }

say "0/5 checks"
[ -d /srv/seoks ] || { echo "missing /srv/seoks (runner not installed?)"; exit 1; }
id seoks >/dev/null 2>&1 || { echo "missing user seoks (runner not installed?)"; exit 1; }
[ -f "$HUB/core/runner/mailbox/README.md" ] || echo "note: hub README not found yet - step 4 skipped, the runner job copies it later"

say "1/5 group seoks-mail"
getent group seoks-mail >/dev/null || groupadd --system seoks-mail
usermod -aG seoks-mail seoks
if id ubuntu >/dev/null 2>&1; then usermod -aG seoks-mail ubuntu; fi
getent group seoks-mail

say "2/5 folders $M"
chmod o+x /srv/seoks 2>/dev/null || true
install -d -o seoks -g seoks-mail -m 2770 "$M" "$M/in" "$M/out"
for a in $APPS; do
  install -d -o seoks -g seoks-mail -m 2770 "$M/in/$a" "$M/in/$a/sent" "$M/in/$a/held" "$M/out/$a"
done
# existing files (re-run): keep group seoks-mail and group rw
chgrp -R seoks-mail "$M"
find "$M" -type d -exec chmod 2770 {} +
find "$M" -type f -exec chmod g+rw {} +

say "3/5 default ACL"
if command -v setfacl >/dev/null 2>&1; then
  setfacl -R -m g:seoks-mail:rwX "$M"
  setfacl -R -d -m g:seoks-mail:rwX -m u::rwX -m o::--- "$M"
  echo "ACL set"
else
  echo "setfacl not found - skipped (setgid group + umask still work)"
fi

say "4/5 README"
if [ -f "$HUB/core/runner/mailbox/README.md" ]; then install -o seoks -g seoks-mail -m 0660 "$HUB/core/runner/mailbox/README.md" "$M/README.md"; echo "README copied"; else echo "README skipped"; fi

say "5/5 write test"
T=".install-test-$$"
if id ubuntu >/dev/null 2>&1; then
  sudo -u ubuntu -g seoks-mail sh -c "touch '$M/in/paldo/$T' && rm -f '$M/in/paldo/$T'" && echo "ubuntu can write in/: yes" || echo "ubuntu can write in/: NO"
  sudo -u ubuntu -g seoks-mail sh -c "ls '$M/out/paldo' >/dev/null" && echo "ubuntu can read out/: yes" || echo "ubuntu can read out/: NO"
fi
sudo -u seoks -g seoks-mail sh -c "touch '$M/out/paldo/$T' && rm -f '$M/out/paldo/$T'" && echo "seoks can write out/: yes" || echo "seoks can write out/: NO"
ls -ld "$M" "$M/in" "$M/out" "$M"/in/* "$M"/out/*
echo
echo "DONE. ubuntu: open a NEW terminal tab (or run: newgrp seoks-mail) so the new group applies."
echo "The runner job mailbox-bridge picks up letters within about 1-2 minutes."
