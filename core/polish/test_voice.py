"""말투 막음 시험 — python3 core/polish/test_voice.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plain  # noqa: E402
import voice  # noqa: E402

BAD = ['이 법의 대통령 결정 기한도 어제 쓴 1/3 전후가 아니라 1/1로 바로잡는다.', '이 판단은 바로잡는다.', '어제 이 지면은 앤트로픽의 급반등을 수급 영향으로 봤다.',
       '어제 2위 기사의 설명은 거둔다.', '지수가 올랐다 ' * 14 + '고 전했다.']
GOOD = ['결정 기한은 당초 알려진 1/3 전후가 아니라 1/1이다.', '회사는 잘못 적힌 매출을 바로잡아 다시 공시했다.', 'S&P500은 200일선 위에서 마감했다.',
        '지난해 매출은 {{n1}}, 영업이익은 {{n2}}였다.']


def main():
    for t in BAD:
        assert voice.check([('x', t)]), t
    for t in GOOD:
        assert not voice.check([('x', t)]), t
    # 되풀이: 짧은 글에서 '것이다.'를 다섯 번 쓰면 막고 두 번은 봐준다
    assert voice.check([('x', '매도세가 줄어든 것이다. ' * 5)]) and not voice.check([('x', '매도세가 줄어든 것이다. ' * 2)])
    # 자리: 브리프는 front·brief만, 석코노미는 화면 글만
    assert [p for p, _ in voice.items({'front': {'summary': '글', 'src': '출처'}, 'checks': {'a': '글'}})] == ['front.summary']
    assert all(not p.startswith(('keep', 'review')) for p, _ in voice.items({'title': '제목', 'tabs': [{'id': 'w', 'title': '탭', 'blocks': [{'t': 'p', 'text': '글'}]}], 'keep': {'a': '글'}}))
    # 글 쓰는 지시문에 되풀이된 실수가 저절로 붙는다
    b = json.load(open(os.path.join(HERE, 'book.json'), encoding='utf-8'))['rows']
    assert len(b) >= 5 and '[되풀이된 실수]' in plain.guide() and b[0]['ex'][1] in plain.guide()
    # 기록장의 '고친 뒤' 예는 스스로 걸리지 않는다
    for r in b:
        assert not voice.check([('x', r['ex'][1])]), r['ex'][1]
    # 다시 쓴 12/25 판은 통과, 처음 나간 글은 막힌다
    ed = os.path.join(HERE, '..', 'brief')
    assert not voice.lines(json.load(open(os.path.join(ed, 'editions', '2026-12-25.json'), encoding='utf-8')))
    h = {k: json.load(open(os.path.join(ed, 'hold', '2026-12-25', k + '.json'), encoding='utf-8')) for k in ('front', 'brief')}
    assert len(voice.lines(h)) > 50
    print('통과')


if __name__ == '__main__':
    main()
