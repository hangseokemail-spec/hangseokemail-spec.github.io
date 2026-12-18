#!/bin/bash
# 작업실 자동 보고 고리 설치 — 클라우드 환경 '설정 스크립트'에서 한 번(세션 시작 전). 실패해도 세션은 뜬다.
# 쓰는 법: 환경 변수 WORKROOM_WHO=ca(계정 A) 또는 cb(계정 B), 설정 스크립트에 아래 두 줄.
#   curl -fsSL https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/workroom/hook_setup.sh -o /tmp/wr_setup.sh
#   bash /tmp/wr_setup.sh || true
H=${HOME:-/root}
mkdir -p "$H/.claude"
curl -fsSL https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/workroom/hook.py -o "$H/.claude/workroom-hook.py" || exit 0
python3 - "$H" <<'PY'
import json, os, sys
h = sys.argv[1]; p = os.path.join(h, '.claude', 'settings.json')
try: s = json.load(open(p))
except Exception: s = {}
cmd = 'python3 ' + os.path.join(h, '.claude', 'workroom-hook.py')
hooks = s.setdefault('hooks', {})
for ev, extra in (('UserPromptSubmit', {}), ('PostToolUse', {'matcher': '*'}), ('Stop', {}), ('SessionEnd', {})):
    lst = hooks.setdefault(ev, [])
    if not any(cmd in json.dumps(x) for x in lst):
        lst.append(dict(extra, hooks=[{'type': 'command', 'command': cmd, 'timeout': 5}]))
json.dump(s, open(p, 'w'), indent=1)
print('작업실 고리 설치:', p)
PY
