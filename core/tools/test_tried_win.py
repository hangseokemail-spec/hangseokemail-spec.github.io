#!/usr/bin/env python3
"""윈도우용 검사(tried.ps1)가 tried.py와 같은 판정을 내는지 실제 powershell.exe로 본다. GitHub의 윈도우에서 돈다."""
import json
import os
import subprocess
import sys
import tempfile

import tried as T
from test_tried import GO, STOP

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seoks-check')
HOOK = json.load(open(os.path.join(ROOT, 'hooks', 'hooks.json'), encoding='utf-8'))['hooks']['PreToolUse'][0]['hooks'][0]


def run(h):
    a = [HOOK['command']] + [x.replace('${CLAUDE_PLUGIN_ROOT}', ROOT) for x in HOOK['args']]
    e = {k: v for k, v in os.environ.items() if k != 'CLAUDE_CODE_PROJECTS_SESSION'}
    p = subprocess.run(a, input=json.dumps(h, ensure_ascii=False).encode(), capture_output=True, timeout=60, env=e)
    assert p.returncode == 0 and not p.stderr, p.stderr.decode('utf-8', 'replace')
    return json.loads(p.stdout.decode('utf-8')) if p.stdout.strip() else None


def main():
    sid = 'w%d' % os.getpid()
    with tempfile.TemporaryDirectory() as d:
        no, yes = os.path.join(d, 'no.jsonl'), os.path.join(d, 'yes.jsonl')
        for p, name in ((no, 'Read'), (yes, 'WebSearch')):
            with open(p, 'w', encoding='utf-8') as f:
                f.write(json.dumps({'message': {'content': [{'type': 'tool_use', 'name': name, 'input': {'q': '가'}}]}}, ensure_ascii=False) + '\n')
        words = '직접 시험했지만 이 화면은 읽을 수 없습니다. 대신 명령으로 재겠습니다.'
        for i, (t, tr) in enumerate([(t, yes) for t in STOP + GO] + [(words, no), (words, yes), (words, d + '/none')]):
            bad = T.check(t, T.did_search(tr))
            r = run({'hook_event_name': 'PreToolUse', 'session_id': '%s-%d' % (sid, i), 'transcript_path': tr, 'tool_input': {'text': t}})
            got = r['hookSpecificOutput']['permissionDecisionReason'] if r else None
            assert got == (T.message(bad) if bad else None), '다르다: %s\n%s' % (t, got)
        h = {'hook_event_name': 'PreToolUse', 'session_id': sid, 'transcript_path': no, 'tool_input': {'text': words}}
        assert [bool(run(h)) for _ in range(4)] == [True, True, False, True]
        s = {'hook_event_name': 'Stop', 'session_id': sid + 's', 'last_assistant_message': STOP[0]}
        assert run(s)['decision'] == 'block' and run(dict(s, stop_hook_active=True)) is None
    print('통과')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
