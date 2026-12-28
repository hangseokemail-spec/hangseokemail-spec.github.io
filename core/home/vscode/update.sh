#!/usr/bin/env bash
# 'AI 작업 검토' 창의 자료를 새로 받는다. 지난번 연 때(적어도 하루 전)와 지금을 견주어 바뀐 글과 화면만 모은다.
# 원격 저장소로 이어지는 길이 없는 별도 폴더에 모으므로, 이 창에서 무엇을 눌러도 실제 앱과 저장소는 바뀌지 않는다.
#   bash update.sh [검토 폴더]        기본 ~/seoks-review
set -uo pipefail
export LC_ALL=C.UTF-8 TZ=KST-9 GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
BASE="${1:-$HOME/seoks-review}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$BASE/src" OUT="$BASE/view" TMP="$BASE/tmp"
OWNER="${SEOKS_REVIEW_FROM:-https://github.com/hangseokemail-spec}"
mkdir -p "$SRC" "$OUT" && rm -rf "$TMP" && mkdir -p "$TMP/old" "$TMP/new"
now=$(date +%s)
last=$(cat "$BASE/last-open" 2>/dev/null || echo 0)
day=$((now - 86400)) week=$((now - 7 * 86400))
since=$day
[ "$last" -gt 0 ] && [ "$last" -lt "$day" ] && since=$last
[ "$since" -lt "$week" ] && since=$week
since=${SEOKS_REVIEW_SINCE:-$since}   # 시험할 때만: 언제부터 볼지(초)
ok=0
# 사람이 읽을 것만: 글, 화면, 코드. 자동으로 쌓이는 자료와 AI끼리의 편지는 뺀다
PICK=('*.md' '*.html' '*.js' '*.css' '*.py' ':!core/signal' ':!core/workroom/live' ':!core/claims' ':!core/agents/tasks' ':!core/b/inbox' ':!radar/v3/c' ':!core/agents/gemchat' ':!core/ops/fin_stop' ':!core/orders' ':!core/b/results' ':!*.min.js' ':!**/vendor/**')
{
  echo "# 바뀐 것 보기"
  echo
  echo "$(date -d "@$since" '+%m월 %d일 %H:%M')부터 $(date -d "@$now" '+%m월 %d일 %H:%M')까지 바뀐 것입니다. 왼쪽 목록에서 파일을 누르면 왼편에 바뀌기 전, 오른편에 바뀐 뒤가 나란히 보입니다. 빨강은 없어진 줄, 초록은 새로 생긴 줄입니다."
  echo
  echo "여기는 보기만 하는 사본입니다. 무엇을 눌러도 실제 앱은 바뀌지 않습니다. 고칠 것이 보이면 클로드 채팅에 파일 이름과 함께 말씀해 주세요."
} > "$TMP/top.md"
: > "$TMP/list.md"
while IFS=$'\t' read -r repo name; do
  repo="${repo%$'\r'}" name="${name%$'\r'}"
  [ -z "$repo" ] || [ "${repo#\#}" != "$repo" ] && continue
  echo "$name 받는 중"
  g="$SRC/$repo.git"
  [ -d "$g" ] || git clone -q --bare --filter=blob:none --shallow-since="10 days ago" --single-branch "$OWNER/$repo.git" "$g" 2>/dev/null || git clone -q --bare --filter=blob:none --depth 1 "$OWNER/$repo.git" "$g" 2>>"$TMP/err.txt" || { rm -rf "$g"; printf '\n## %s\n\n이번에는 받지 못했습니다.\n' "$name" >> "$TMP/list.md"; continue; }
  b=$(git -C "$g" symbolic-ref --short HEAD)
  stale=
  git -C "$g" fetch -q origin "+refs/heads/$b:refs/heads/$b" 2>>"$TMP/err.txt" && ok=1 || stale=' (새로 받지 못해 지난번 것입니다)'
  new=$(git -C "$g" rev-parse "$b")
  old=$(git -C "$g" rev-list -1 --first-parent --before="$since" "$b")
  if [ -z "$old" ] || [ "$old" = "$new" ]; then printf '\n## %s\n\n바뀐 것이 없습니다.%s\n' "$name" "$stale" >> "$TMP/list.md"; continue; fi
  git -C "$g" diff --numstat "$old" "$new" -- "${PICK[@]}" > "$TMP/num"   # 앞뒤 파일 내용을 한꺼번에 받아 두는 구실도 한다
  for side in old new; do
    [ $side = old ] && at=$old f=DM || { at=$new; f=AM; }
    git -C "$g" diff --no-renames --name-only -z --diff-filter=$f "$old" "$new" -- "${PICK[@]}" > "$TMP/files"
    [ -s "$TMP/files" ] || continue
    GIT_INDEX_FILE="$TMP/index" git -C "$g" read-tree "$at"
    mkdir -p "$TMP/$side/$name"
    GIT_INDEX_FILE="$TMP/index" git --git-dir="$g" --work-tree="$TMP/$side/$name" checkout-index -q -z --stdin < "$TMP/files"
    rm -f "$TMP/index"
  done
  { printf '\n## %s\n\n글과 화면 파일 %s개가 바뀌었습니다.%s\n\n' "$name" "$(wc -l < "$TMP/num" | tr -d ' ')" "$stale"
    # 서버가 때마다 올리는 자료 기록은 빼고, 사람이나 AI가 한 일만 제목으로 보인다
    git -C "$g" log --first-parent --format='%ad %s' --date=format-local:'%m/%d %H:%M' "$old..$new" -- "${PICK[@]}" | grep -vE '\(서버[^)]*\)$|^.{11} (선점|회차|끝난 장부|작업실 한 줄)|잡을 일감 없음' | head -25 | sed 's/^/- /'; } >> "$TMP/list.md"
done < "$HERE/repos.tsv"
if [ $ok = 0 ] && [ -f "$OUT/바뀐 것 보기.md" ]; then echo "인터넷에 닿지 못해 지난번 것을 엽니다."; exit 0; fi
[ -d "$OUT/.git" ] || git init -q "$OUT"
r() { git -C "$OUT" -c user.name=review -c user.email=review@localhost -c core.autocrlf=false -c core.longpaths=true "$@"; }
swap() { find "$OUT" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} + ; cp -r "$TMP/$1/." "$OUT/"; }
printf '바뀐 것 보기.md\n' > "$OUT/.git/info/exclude"
swap old; r add -A 2>/dev/null; r commit -q --allow-empty -m "바뀌기 전"
swap new; r add -A -N 2>/dev/null
cat "$TMP/top.md" "$TMP/list.md" > "$OUT/바뀐 것 보기.md"
echo "$now" > "$BASE/last-open"; echo "$since" > "$BASE/since"
bash "$HERE/node.sh" "$HERE/shots.js" "$BASE" list
rm -rf "$TMP"
