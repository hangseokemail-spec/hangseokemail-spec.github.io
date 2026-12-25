#!/bin/bash
# 허브를 편지·일감에 쓰는 폴더만 받는다(12/22 오퍼스 5.6 점검 — 전체 678MB → 약 30MB).
#   bash core/tools/hub_light.sh <새 폴더>            스크립트만 먼저 있으면 어디서든. 깃 인증은 그 기기 설정을 그대로 쓴다
#   git sparse-checkout add '/stock/'                  폴더가 더 필요할 때(받은 폴더 안에서)
#   git add --sparse <파일>                            안 받은 폴더(core/b/results 등)에 새 파일을 넣을 때
set -euo pipefail
D=${1:?받을 새 폴더 이름}
[ -e "$D" ] && { echo "이미 있음: $D"; exit 1; }
git clone -q --depth 1 --filter=blob:none --no-checkout -b main "${HUB_URL:-https://github.com/hangseokemail-spec/hangseokemail-spec.github.io}" "$D"
cd "$D"
git sparse-checkout set --no-cone '/*.md' '/*.json' '/core/*.md' '/core/a/' '/core/b/' '!/core/b/results/' \
  '/core/signal/' '/core/tools/' '/core/runner/' '/core/claims/' '/core/models/' '/core/decisions/' '/core/projects/' \
  '/core/orders/' '/core/ops/done/' '/core/agents/*.md' '/core/agents/*.json' '/core/agents/collab/' '/core/workroom/*.py' '/core/workroom/live/'
git checkout -q main
echo "받음: $D ($(du -sh . | cut -f1))"
