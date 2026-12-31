#!/usr/bin/env bash
# 아스트라, 네온, 오퍼스가 같은 파일을 보고 고치는 공동 폴더를 만든다.
#   bash setup.sh [만들 자리] [갈래]
# 허브에서 필요한 폴더만 받는다. 올리는 길은 막아 두어, 여기서 무엇을 고쳐도 실제 앱은 바뀌지 않는다.
# 되돌리려면 만든 폴더를 지우면 된다.
set -euo pipefail
DIR="${1:-/c/Claude/ai-bench}"
BRANCH="${2:-claude/project-thread-xg3169}"
SRC="${SEOKS_HUB:-https://github.com/hangseokemail-spec/hangseokemail-spec.github.io.git}"
[ -e "$DIR" ] && { echo "이미 있습니다: $DIR. 덮어쓰지 않습니다."; exit 1; }
git clone -q --depth 50 --filter=blob:none --sparse --single-branch -b "$BRANCH" "$SRC" "$DIR"
cd "$DIR"
git sparse-checkout set core/workroom core/design/review core/design/desk core/ops/fin_stop core/agents/collab workroom/now
git remote set-url --push origin no-push
# codex와 agy가 폴더를 열면 맨 먼저 읽는 글. 저장소에는 올라가지 않게 한다
cat > AGENTS.md <<'R'
# 공동 폴더 규칙
- 한국어로 쓴다. 이 폴더 안의 파일만 읽고 고친다. 깃 명령, 올리기, 설치는 하지 않는다.
- 공개 저장소의 사본이다. 비밀번호, 열쇠, 보유 종목, 비중, 가족과 학생 이야기를 쓰지 않는다.
- 맡은 차례의 일만 한다. 만들거나 고친 AI는 같은 일을 통과시키지 못한다.
- 통과를 줄 때는 직접 열어 본 파일과 확인한 것을 적는다. 모르는 것은 모른다고 쓴다.
R
cp AGENTS.md GEMINI.md
printf 'AGENTS.md\nGEMINI.md\n' >> .git/info/exclude
echo "만들었습니다: $DIR ($(du -sh . | cut -f1), 파일 $(git ls-files -t | grep -c '^H')개)"
