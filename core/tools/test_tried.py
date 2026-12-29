#!/usr/bin/env python3
"""tried.py 시험. 12/28에 실제로 오간 말로 본다. python3 core/tools/test_tried.py"""
import json
import os
import tempfile

import tried as T

STOP = [   # 되돌려야 하는 말
    '잴 수 없는 AI는 미측정으로 적겠습니다.',
    '클로드 B의 사용량은 측정할 수 없습니다.',
    'ETF 셋은 운용사가 막아 자료를 받을 수 없습니다.',
    '이 세션에서는 서버에 접속할 수 없습니다.',
    '그 기능은 지원하지 않습니다.',
    '남은 사용량은 확인하지 못했습니다.',
    '이 방법은 안 됩니다.',
]
GO = [     # 보내야 하는 말
    '그록도 공식 명령을 찾았고, 클로드 B와 뮤즈, 피클은 이어서 재는 길을 만들겠습니다.',
    '남은 둘(오픈AI, xAI)은 비상장이라 추정치가 없습니다.',
    '한국은행 자료 8개는 멈춰 둔 수집을 29일 자료 단계에서 켜면 채워집니다.',
    '발표 기관이 우리 수집기를 막아 자동으로는 받을 수 없습니다. FRED와 DBnomics도 찾아봤지만 이 계열이 없습니다. 연락처를 밝히는 코드를 준비했고 29일 09:15 뒤 다시 시험하겠습니다.',
    '12/26 회차의 까닭은 찾지 못했습니다. 다음 정기 회차가 도는지 12/29 09:40에 확인하겠습니다.',
    '새벽에는 서버 실행기를 고치면 안 됩니다.',
    '석스님이 "안 된다는 말 하지말고"라고 하신 까닭을 찾았습니다.',
    '시험은 모두 통과했습니다.',
]


def main():
    for t in STOP:
        assert T.check(t), '못 걸렀다: ' + t
    for t in GO:
        assert not T.check(t, True), '잘못 걸렀다: %s %s' % (t, T.check(t, True))
    words = '직접 시험했지만 이 화면은 읽을 수 없습니다. 대신 명령으로 재겠습니다.'
    assert not T.check(words, True) and not T.check(words, None)
    assert '찾아본' in str(T.check(words, False)), '말만 하고 안 찾아본 것을 못 걸렀다'
    with tempfile.TemporaryDirectory() as d:
        tr = os.path.join(d, 't.jsonl')

        def log(name, inp):
            with open(tr, 'a') as f:
                f.write(json.dumps({'message': {'content': [{'type': 'tool_use', 'name': name, 'input': inp}]}}) + '\n')
        log('Bash', {'command': 'ls'})
        assert T.did_search(tr) is False and T.did_search(d + '/none') is None
        h = {'hook_event_name': 'PreToolUse', 'session_id': 'a-1', 'transcript_path': tr, 'tool_input': {'text': words}}
        r = [T.hook(h, d) for _ in range(4)]
        assert [bool(x) for x in r] == [True, True, False, True], '두 번 되돌리고 세 번째는 보내야 한다'
        assert r[0]['hookSpecificOutput']['permissionDecision'] == 'deny'
        log('WebSearch', {'query': 'x'})
        assert T.hook(h, d) is None
        os.environ.pop('CLAUDE_CODE_PROJECTS_SESSION', None)
        s = {'hook_event_name': 'Stop', 'session_id': 'b', 'last_assistant_message': STOP[1]}
        assert T.hook(s, d)['decision'] == 'block' and T.hook(dict(s, stop_hook_active=True), d) is None
        os.mkdir(d + '/.claude')
        json.dump({'model': 'x', 'hooks': {'Stop': [{'hooks': [{'type': 'command', 'command': 'old'}]}]}}, open(d + '/.claude/settings.json', 'w'))
        T.install(d)
        c = json.load(open(T.install(d)))
        assert c['model'] == 'x' and len(c['hooks']['Stop']) == 2 and len(c['hooks']['PreToolUse']) == 1
    d = os.path.join(os.path.dirname(os.path.abspath(T.__file__)), 'seoks-check', 'scripts')
    for name, want in (('rules.json', T.rules()), ('tried.py', open(T.__file__, encoding='utf-8').read())):
        assert open(os.path.join(d, name), encoding='utf-8').read() == want, '플러그인 사본이 옛것이다: tried.py pack'
    print('통과')


if __name__ == '__main__':
    main()
