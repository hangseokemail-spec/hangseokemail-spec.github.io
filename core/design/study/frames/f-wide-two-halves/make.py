# 가로로 긴 판(10:3)을 둘로 갈라, 한쪽은 사진 한쪽은 말. 숫자는 반투명으로 사진 위에 눕힌다. 960x288pt.
# 숫자: 96분은 facts/수면.json(Cajochen 2024), 버스는 facts/버스.json(지어낸 예).
from bones import *
import art
from pptx.enum.shapes import MSO_SHAPE as S
D = Deck({'dk1': '000000', 'lt1': 'FFFFFF', 'dk2': 'B9BCC4', 'lt2': '3A3A3C', 'accent1': 'FFFFFF'},
 {'반반': [('제목', 'title', 0, 34, 30, 400, 96, 38, True, '한 문장', 'bg1'), ('곁말', 'body', 11, 34, 206, 400, 52, 16, False, '언제, 어디서', 'bg1', 'b')],
  '오른쪽 말': [('제목', 'title', 0, 512, 34, 414, 110, 38, True, '한 문장', 'bg1'), ('곁말', 'body', 11, 512, 206, 414, 52, 16, False, '언제, 어디서', 'bg1', 'b')]}, num=None)
D.p.slide_height = E(288)
def pic(z, nm, b, x, w, alt_, crop=None):
    p = z.shapes.add_picture(b, E(x), 0, E(w), E(288)); p.name = nm; alt(p, alt_)
    if crop: p.crop_left, p.crop_right = crop
    z.shapes._spTree.remove(p._element); z.shapes._spTree.insert(2, p._element); return p
def ghost(z, t, x, w, size, a=74, y=26, h=200):                   # 반투명 큰 숫자. 글자는 살아 있다
    b = text(z, '큰 숫자', x, y, w, h, t, size, 'bg', True, AL.CENTER, AN.MIDDLE, .9)
    for f in b._element.xpath('.//a:solidFill/*'): f.append(parse_xml(f'<a:alpha {NS} val="{a*1000}"/>'))
    b.text_frame.word_wrap = False; return b
z = D.slide('반반', {0: '밤이 하는 일', 11: '잠이 기억을 굳히는 과정\n한 주기는 90분 남짓, 여러 밤의 가운데값이 96분'}, '왼쪽 바다에서 시작해 오른쪽 숫자로 눈을 옮긴다. 가운데 경계가 숨 쉬는 자리다.', 'ink')
pic(z, '왼쪽 그림: 밤바다', art.sea(), 0, 480, '해 진 뒤의 바다'); pic(z, '오른쪽 그림: 느린 물결', art.threads(), 480, 480, '느린 물결이 겹쳐 빛나는 그림'); ghost(z, '96분', 480, 480, 176)
z = D.slide('반반', {0: '방금 놓쳤다', 11: '산업단지 정류장, 400번\n지어낸 예(한빛시)'}, '왼쪽은 검게 비우고 말만 둔다. 숫자는 오른쪽 사진이 받는다.', 'ink')
pic(z, '오른쪽 그림: 밤 도시', art.city(), 480, 480, '창에 불이 켜진 밤 도시', (.1, .4)); ghost(z, '13분', 480, 480, 176)
z = D.slide('오른쪽 말', {0: '차는 그대로인데\n하루 126,000번 탄다', 11: '개편 첫해 예상. 지어낸 예(한빛시)'}, '그림 한 장을 가운데 경계까지만 펴고, 오른쪽은 검은 판에 말을 놓는다.', 'ink')
pic(z, '왼쪽 그림: 밤 도시', art.city(), 0, 480, '창에 불이 켜진 밤 도시', (.5, 0)); ghost(z, '180대', 0, 480, 150)
D.save('demo.pptx')
