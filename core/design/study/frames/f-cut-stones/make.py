# 갈래마다 바탕색을 바꾸고 오른쪽 가장자리에서 잘린 다듬은 돌 넷을 같은 자리에 둔다. 속 장은 밝은 회색, 맨 아래 길잡이 줄. 960x540pt.
# 버스 숫자는 facts/버스.json(지어낸 예), 잠은 facts/수면.json.
import math
from bones import *
G = {'새벽': ('0B6B4F', '06412F', 'bg'), '햇살': ('EDB90F', '5A6410', 'ink'), '살구': ('FAAE94', '8A0A4C', 'ink'), '모래': ('F6D7A8', 'F2A37C', 'ink')}   # 바탕, 돌, 글
D = Deck({'dk1': '14261F', 'lt1': 'FFFFFF', 'dk2': '5C6661', 'lt2': 'F1F1F1', 'accent1': '0B6B4F', 'accent2': '0E5FCB', 'accent3': 'EDB90F', 'accent4': '8A0A4C'},
 {'갈래 문': [('제목', 'title', 0, 56, 200, 520, 130, 48, True, '갈래 이름', 'tx1', 'ctr'), ('받침', 'body', 11, 56, 344, 480, 70, 19, False, '한 줄 풀이', 'tx1')],
  '속 장': [('제목', 'title', 0, 104, 40, 800, 48, 32, True, '이 장이 말하는 것', 'tx1', 'ctr'), ('풀이', 'body', 11, 56, 128, 330, 330, 19, False, '풀이', 'tx1')]}, num=None)
CR = ['여는 말', '밤에 하는 일', '노선 고치기', '드는 돈', '묻고 답하기']
def serif(z):
    for p in z.shapes.title.text_frame.paragraphs:
        for r in p.runs: r.font.name = 'Noto Serif KR'; r._r.get_or_add_rPr().append(parse_xml(f'<a:ea {NS} typeface="Noto Serif KR"/>'))
def stone(cx, cy, r, rot):                                      # 한쪽이 깎인 다섯모. 모서리는 여덟 점으로 살짝 둥글린다
    base = [(-1, -.52), (-.18, -.98), (.86, -.66), (.92, .6), (-.42, .92)]; a = math.radians(rot); out = []
    for i, (x, y) in enumerate(base):
        (px, py), (nx, ny) = base[i - 1], base[(i + 1) % 5]; k = .16
        s, e = (x + (px - x) * k, y + (py - y) * k), (x + (nx - x) * k, y + (ny - y) * k)
        for t in [j / 6 for j in range(7)]:
            qx = (1 - t) ** 2 * s[0] + 2 * t * (1 - t) * x + t * t * e[0]; qy = (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * y + t * t * e[1]
            out.append((cx + r * (qx * math.cos(a) - qy * math.sin(a)), cy + r * (qx * math.sin(a) + qy * math.cos(a))))
    return out
def crumb(z, on, col='soft', hi='a2'):
    runs = []
    for i, c in enumerate(CR): runs += [(c, {'bold': i == on, 'color': hi if i == on else col})] + ([('   ›   ', {'color': col})] if i < 4 else [])
    text(z, '길잡이 줄', 56, 508, 848, 18, [runs], 13, align=AL.CENTER)
def gate(key, t, sub, on, note):
    bg, st, tx = G[key]; z = D.slide('갈래 문', {0: [[(t, {'color': tx})]], 11: [[(sub, {'color': tx})]]}, note); serif(z)
    z.background.fill.solid(); z.background.fill.fore_color.rgb = RGBColor.from_string(bg)
    for i, (x, y, r, ro) in enumerate([(738, 172, 98, 0), (738, 372, 98, 90), (908, 60, 98, 38), (908, 484, 98, 142)]): poly(z, f'돌 {i+1}', stone(x, y, r, ro), st)
    # 돌이 판 밖으로 나간 만큼은 판이 잘라 준다
    crumb(z, on, tx, tx); return z
gate('새벽', '밤에 하는 일', '잠이 기억을 굳히는 과정', 1, '갈래 문. 돌의 자리는 모든 갈래에서 같다. 바뀌는 것은 색 두 가지뿐이다.')
z = D.slide('속 장', {0: '자고 나면 덜 잊는다', 11: [[('논문 177편', {'bold': True, 'size': 30, 'color': 'a1'})], '표본 271개를 모아 견주었다', '', [('깬 채로 보낸 쪽보다', {})], [('자고 난 쪽이 더 기억했다', {'bold': True})], '차이의 크기는 0.44,', '보통이라고 부르는 정도다']}, 'Berres·Erdfelder 2021. 오른쪽 돌이 속 장에서는 글을 담는 그릇이 된다.', 'pale'); serif(z)
poly(z, '표식', [(28, 0), (84, 0), (84, 62), (56, 84), (28, 62)], 'a1')
for x, y, r, ro, f, a, b, c in [(560, 252, 112, 0, 'a1', '잔 쪽', '덜 잊음', 'bg'), (784, 312, 112, 90, 'a3', '깬 쪽', '더 잊음', 'ink')]:
    poly(z, a, stone(x, y, r, ro), f); text(z, a + ' 글', x - r, y - 34, 2 * r, 70, [[(a, {'bold': True, 'size': 26})], b], 18, c, align=AL.CENTER, sp=1.15)
text(z, '밝힘', 56, 474, 600, 18, 'Berres·Erdfelder 2021, 0.44는 표준화한 차이(g)', 13, 'soft'); crumb(z, 1)
gate('햇살', '노선 고치기', '24개 노선을 20개로. 지어낸 예(한빛시)', 2, '두 번째 갈래. 노랑 바탕에는 검은 글.')
gate('살구', '드는 돈', '처음 한 번 180억 원. 지어낸 예(한빛시)', 3, '세 번째 갈래. 살구 바탕과 자주 돌은 밝기 차이가 커서 멀리서도 갈린다.')
D.save('demo.pptx')
