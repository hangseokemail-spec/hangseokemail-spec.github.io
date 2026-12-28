#!/usr/bin/env bash
# VS Code에 든 node로 스크립트를 돌린다. 노트북처럼 node가 없는 컴퓨터에서도 된다.
if [ -z "${LOCALAPPDATA:-}" ]; then exec node "$@"; fi
CODE="$(cygpath -u "$LOCALAPPDATA")/Programs/Microsoft VS Code/Code.exe"
[ -f "$CODE" ] || CODE="$(cygpath -u "$PROGRAMFILES")/Microsoft VS Code/Code.exe"
a=(); for x in "$@"; do case "$x" in /*) a+=("$(cygpath -w "$x")") ;; *) a+=("$x") ;; esac; done
ELECTRON_RUN_AS_NODE=1 exec "$CODE" "${a[@]}"
