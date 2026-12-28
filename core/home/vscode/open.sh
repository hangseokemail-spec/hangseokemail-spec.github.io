#!/usr/bin/env bash
# 바탕화면 'AI 작업 검토'가 부르는 파일. 자료를 새로 받고, 평소 VS Code와 따로 된 창을 연다.
BASE="$HOME/seoks-review"
HERE="$(cd "$(dirname "$0")" && pwd)"
echo "바뀐 것을 받아 옵니다. 창은 저절로 열립니다."
bash "$HERE/update.sh" "$BASE"
CODE="$(cygpath -u "$LOCALAPPDATA")/Programs/Microsoft VS Code/Code.exe"
[ -f "$CODE" ] || CODE="$(cygpath -u "$PROGRAMFILES")/Microsoft VS Code/Code.exe"
unset ELECTRON_RUN_AS_NODE
"$CODE" --locale ko --user-data-dir "$(cygpath -w "$BASE/app")" --extensions-dir "$(cygpath -w "$BASE/ext")" \
  "$(cygpath -w "$BASE/view")" >/dev/null 2>&1 &
disown
bash "$HERE/node.sh" "$HERE/shots.js" "$BASE" shoot   # 그림은 창이 열린 뒤에 찍고, 다 되면 창이 스스로 바꿔 보인다
sleep 2
