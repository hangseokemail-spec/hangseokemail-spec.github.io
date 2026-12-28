#!/usr/bin/env bash
# 바뀐 앱의 '전후 그림'을 만든다. 앱의 화면 코드가 바뀌었을 때만 실제 주소를 크롬으로 한 장 찍고, 앞의 그림은 '바뀌기 전'으로 남긴다.
#   bash shots.sh <검토 폴더> list    바뀐 앱과 달라진 점을 shots/list.tsv에 적는다(몇 초)
#   bash shots.sh <검토 폴더> shoot   아직 찍지 않은 앱을 찍는다(한 앱에 5~10초, 창을 연 뒤 뒤에서 돈다)
set -uo pipefail
export LC_ALL=C.UTF-8 TZ=KST-9
BASE="$1" HERE="$(cd "$(dirname "$0")" && pwd)" S="$1/shots"
since=$(cat "$BASE/since" 2>/dev/null || echo $(($(date +%s) - 86400)))
mkdir -p "$S"
CODE=('*.html' '*.js' '*.css')
each() {   # 앱마다 $1을 부른다. id name repo url code changed
  local id name rname paths url repo g b spec p c
  while IFS=$'\t' read -r id name rname paths url; do
    url="${url%$'\r'}"
    [ -z "$id" ] || [ "${id#\#}" != "$id" ] && continue
    repo=$(awk -F'\t' -v n="$rname" '{sub(/\r$/,"")} $2==n{print $1}' "$HERE/repos.tsv")
    g="$BASE/src/$repo.git"
    [ -d "$g" ] || continue
    b=$(git -C "$g" symbolic-ref --short HEAD)
    spec=()
    for p in $paths; do
      case "$p" in *.*[a-z]) spec+=("$p") ;; .) spec+=("${CODE[@]}") ;; *) for c in "${CODE[@]}"; do spec+=("$p/$c"); done ;; esac
    done
    spec+=(':!radar/v3/c' ':!*.min.js' ':!**/vendor/**')
    "$1" "$id" "$name" "$rname" "$url" "$g" "$b" "${spec[@]}"
  done < "$HERE/apps.tsv"
}
say() {   # 커밋 제목을 사람이 읽을 한 문장으로. 본문에 '달라진 점:' 줄이 있으면 그것을 쓴다
  awk -v RS='\036' -F'\037' 'NF>1 { sub(/^\n+/, "", $1)
    t = $2; if (match($3, /(^|\n)달라진 점: [^\n]+/)) { t = substr($3, RSTART, RLENGTH); sub(/^\n?달라진 점: /, "", t) }
    else { if (t ~ /\(서버[^)]*\)$/ || t ~ /^(Merge |선점|회차|작업실 한 줄|끝난 장부)/) next
      sub(/ *\(#[0-9]+\)$/, "", t); sub(/^[^:]{1,20}: /, "", t); gsub(/ *\((듀엣|석스님|신호)[^)]*\)/, "", t) }
    gsub(/[\t\r\n]/, " ", t); if (!seen[t]++) print $1 "\t" t }'
}
row() {
  local id="$1" name="$2" rname="$3" url="$4" g="$5" b="$6"; shift 6
  git -C "$g" log --first-parent --since="@$since" --format='%ct%x1f%s%x1f%b%x1e' "$b" -- "$@" 2>/dev/null | say > "$S/say"
  [ -s "$S/say" ] || return 0
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$id" "$name" "$rname" "$(head -1 "$S/say" | cut -f1)" "$([ -n "$url" ] && echo 1)" "$(cut -f2 "$S/say" | head -6 | paste -sd$'\037')" >> "$S/list.new"
}
chrome() {
  local c
  for c in "${SEOKS_CHROME:-}" "${PROGRAMFILES:-}/Google/Chrome/Application/chrome.exe" "${LOCALAPPDATA:-}/Google/Chrome/Application/chrome.exe" "${PROGRAMFILES:-} (x86)/Microsoft/Edge/Application/msedge.exe"; do
    [ -n "$c" ] || continue
    command -v cygpath >/dev/null && c=$(cygpath -u "$c")
    [ -x "$c" ] && { echo "$c"; return; }
  done
}
shoot() {
  local id="$1" url="$4" g="$5" b="$6" at out; shift 6
  [ -n "$url" ] || return 0
  at=$(git -C "$g" log -1 --first-parent --format=%h "$b" -- "$@" 2>/dev/null)
  [ -n "$at" ] || at=old
  [ -f "$S/$id.png" ] && [ "$(cat "$S/$id.at" 2>/dev/null)" = "$at" ] && return 0
  out="$S/$id.tmp.png"; rm -f "$out"
  command -v cygpath >/dev/null && out=$(cygpath -w "$S")\\$id.tmp.png
  # 평소 쓰는 크롬과 따로 된 빈 자리로 열어, 로그인된 내용이 찍히지 않는다
  timeout 60 "$CH" --headless=new --disable-gpu --hide-scrollbars --mute-audio --no-first-run --user-data-dir="$PROFILE" ${SEOKS_CHROME_ARGS:-} \
    --window-size=1366,1024 --force-device-scale-factor=1 --virtual-time-budget=12000 --screenshot="$out" "$url" </dev/null >/dev/null 2>&1
  [ -s "$S/$id.tmp.png" ] || return 0
  if [ -f "$S/$id.png" ]; then mv -f "$S/$id.png" "$S/$id.before.png"; cp "$S/$id.when" "$S/$id.before.when"; fi
  mv -f "$S/$id.tmp.png" "$S/$id.png"; date +%s > "$S/$id.when"; echo "$at" > "$S/$id.at"
}
case "${2:-list}" in
  list) : > "$S/list.new"; each row; sort -t$'\t' -k4,4nr "$S/list.new" > "$S/list.tsv"; rm -f "$S/list.new" "$S/say" ;;
  shoot) CH=$(chrome); [ -n "$CH" ] || exit 0
    PROFILE="$BASE/shot-profile"; command -v cygpath >/dev/null && PROFILE=$(cygpath -w "$PROFILE")
    each shoot; date +%s > "$S/done" ;;
esac
