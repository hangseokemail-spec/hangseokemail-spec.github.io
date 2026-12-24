#!/bin/bash
# U팀 저장: save.sh <자리> "<한 줄>" — 제 폴더만 묶어 제 갈래에 올린다. 여럿이 함께 불러도 줄을 선다
set -e
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
S=core/design/study; exec 9>/tmp/u-save.lock; flock 9
if [ "$1" = all ]; then P="$S/teams/U $S/teams/U.md"; for f in $S/teams/U-진행.md $S/sources/U.jsonl; do [ -e "$f" ] && P="$P $f"; done; ls -d $S/elements/u-* >/dev/null 2>&1 && P="$P $(ls -d $S/elements/u-*)"
else P=""; for f in $S/elements/u-$1-* $S/teams/U/survey/$1.jsonl $S/teams/U/methods-$1.jsonl $S/teams/U/정리-$1.md; do [ -e "$f" ] && P="$P $f"; done; fi
[ -z "$P" ] && { echo "저장할 것 없음"; exit 0; }
git add -A -- $P
git diff --cached --quiet && { echo "바뀐 것 없음"; exit 0; }
git -c user.name="hangseokemail-spec" -c user.email="hangseokemail-spec@users.noreply.github.com" commit -q -m "디자인 연구 U팀(공간) $1: $2

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01AmPJk4c4f62DuQc6r5nWgS"
B=$(git branch --show-current)
for i in 1 2 3 4; do git push -q -u origin "$B" && { echo "올림 $(git rev-parse --short HEAD)"; exit 0; }; sleep $((i*3)); done
echo "커밋은 됨, 올리기 실패"; exit 1
