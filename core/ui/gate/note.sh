#!/bin/bash
# 장부(screen-gate 갈래)에 적고 올린다. 앱마다 따로 돌아 여럿이 함께 부르므로, 밀려나면 새 장부를 받아 처음부터 다시 적는다.
# 쓰는 법: note.sh <결과 폴더> [--main]. ALLOW와 WHY가 있으면 검사 없이 내보낼 앱을 적는다. TOK은 깃허브 열쇠
set -u
IN="$1"; R="https://x-access-token:$TOK@github.com/$GITHUB_REPOSITORY.git"; H="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$IN"; done=
for i in 1 2 3 4 5 6 7 8 9 10; do
  L="$RUNNER_TEMP/note$i"
  git clone -q --depth 1 -b screen-gate "$R" "$L" || { sleep $((i * 2)); continue; }
  cp "$L/good.json" "$RUNNER_TEMP/before.json" 2>/dev/null || echo '{}' > "$RUNNER_TEMP/before.json"
  if [ -n "${ALLOW:-}" ]; then python3 "$H/hold.py" allow "$ALLOW" --why "$WHY" --ledger "$L" || exit 1; else python3 "$H/hold.py" record "$IN" --ledger "$L" ${2:-} || exit 1; fi
  git -C "$L" add -A; git -C "$L" diff --cached --quiet && { done=1; break; }
  git -C "$L" -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -qm "화면 문 ${GATE_APP:-} $GITHUB_EVENT_NAME ${GITHUB_SHA:0:8}"
  git -C "$L" push -q origin screen-gate && { done=1; break; }
  sleep $((i * 2 + RANDOM % 6))
done
[ -n "$done" ] || { echo "::error::장부에 적지 못함"; exit 1; }
echo "LED=$L" >> "$GITHUB_ENV"; cmp -s "$L/good.json" "$RUNNER_TEMP/before.json" || echo "NEW=1" >> "$GITHUB_ENV"
