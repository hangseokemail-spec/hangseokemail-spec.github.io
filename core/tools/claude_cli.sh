#!/bin/bash
# 서버 헤드리스 Claude Code를 쓸 수 있는 판으로 맞춘다(12/9 19:3x 전략실 — 2.1.197이 Opus 5.5를 못 불러 API 실행기가 0턴으로 헛돈 까닭).
# 쓰는 법: source core/tools/claude_cli.sh  (PATH에 $RUNNER_CACHE/npm/bin을 앞에 두고, 판이 낮으면 최신으로 올림)
MIN="${CLAUDE_MIN_VERSION:-2.1.354}"   # 12/22 오퍼스 5.6이 도는 것을 확인한 판
export PATH="$RUNNER_CACHE/npm/bin:$PATH:$HOME/.local/bin"   # 끝의 ~/.local/bin = agy(12/22 API 실행기가 없음으로 보던 것)
cur="$(claude --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
if [ -z "$cur" ] || [ "$(printf '%s\n%s\n' "$MIN" "$cur" | sort -V | head -1)" != "$MIN" ]; then
  echo "Claude Code 판 올림: ${cur:-없음} → 최신(최소 $MIN)" >&2
  npm i -g --prefix "$RUNNER_CACHE/npm" @anthropic-ai/claude-code@latest >/dev/null 2>&1 || npm i -g --prefix "$RUNNER_CACHE/npm" @anthropic-ai/claude-code@latest 2>&1 | tail -3 >&2
  hash -r
fi
claude --version >&2
