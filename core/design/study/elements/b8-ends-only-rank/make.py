# 순위표에서 이름은 모두 두고 값은 맨 위와 맨 아래만. 숫자는 facts/버스.json(지어낸 예)의 지선 13개, 개편 첫해 하루 승객. 960x540pt.
import json, os
from bones import *
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../facts/버스.json')))
R = sorted([(r['이름'].split(' ↔ ')[0], r['번호'], r['개편 뒤']['하루 승객(번)']) for r in J['노선'] if r['갈래'] == '지선' and r['개편 뒤']], key=lambda t: -t[2]); assert len(R) == 13 and len({t[2] for t in R}) == 13
D = Deck({'dk1': '20242B', 'lt1': 'FFFFFF', 'dk2': '63686F', 'lt2': 'E6E8EB', 'accent1': 'A3195B', 'accent2': 'C4560A', 'accent3': '1D6B74'},
 {'순위': [('제목', 'title', 0, 48, 34, 864, 46, 34, True, '순위로 답할 물음'), ('밝힘', 'body', 11, 48, 510, 864, 18, 12, False, '무엇의 순위인가', 'tx2')]}, num=None)
Y0, H, X0, FULL = 100, 30.6, 268, 560                       # 막대는 0에서 시작, 1위의 길이가 560pt
def page(t, show, note, side=None):
    z = D.slide('순위', {0: t, 11: '하루에 타는 횟수, 개편 첫해 예상. 지어낸 예(한빛시)의 지선 13개. 막대 길이는 0에서 시작해 값에 비례한다'}, note)
    for i, (n, no, v) in enumerate(R):
        y = Y0 + i * H; on = i in show; col = show.get(i, 'ink')
        text(z, f'{i+1}위', 48, y, 34, H, str(i + 1), 17, col if on else 'soft', on, AL.RIGHT, AN.MIDDLE)
        text(z, f'{n} 이름', 96, y, 166, H, [[(n, {'bold': on}), (f'  {no}번', {'size': 13, 'color': 'soft'})]], 19, col if on else 'ink', False, AL.LEFT, AN.MIDDLE)
        if on:
            w = FULL * v / R[0][2]; shape(z, f'{n} 막대', S.RECTANGLE, X0, y + 6, w, H - 12, col, alt=f'{n} {v:,}번')
            text(z, f'{n} 값', X0 + w + 8, y, 90, H, f'{v:,}', 21, col, True, AL.LEFT, AN.MIDDLE)
    if side: text(z, '묻는 말', 470, 210, 442, 170, side, 44, 'soft', False, AL.LEFT, AN.MIDDLE, 1.3)
    morph(z); return z
page('어느 동네 버스가 가장 붐빌까?', {}, '이름만 보이고 멈춘다. 1위와 꼴찌가 몇 배쯤 차이 날지 객석이 먼저 말하게 한다.', [[('1위와 13위는\n', {}), ('몇 배', {'bold': True, 'color': 'ink'}), (' 차이일까요?', {})]])
page('1위와 13위는 다섯 배쯤 차이 난다', {0: 'a1', 12: 'a2'}, '값은 두 개뿐이다. 7,586을 1,541로 나누면 4.9배. 나머지 열한 곳의 값은 물으면 말로 답한다.')
page('딱 가운데인 들꽃마을은 1위의 절반이 조금 넘는다', {0: 'a1', 6: 'a3', 12: 'a2'}, '객석이 사는 동네 하나를 같은 자리에서 켠다. 켜는 줄은 늘 셋까지만.')
D.save('demo.pptx')
