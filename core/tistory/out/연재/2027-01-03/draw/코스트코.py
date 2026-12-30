"""코스트코 글의 그림 한 장. 막대 높이는 금액을 물건 판 돈 743.55억 달러로 나눠 셈한다."""
import sys
from kit import *
start(sys.argv[1])
SOLD, GOODS, OPS, FEE = 743.55, 660.02, 68.45, 14.12
d = lambda v: v / SOLD * 100; LEFT = SOLD - GOODS - OPS
VIO, LIL = '#4b3fa0', '#8a7bd8'
x0, x1, bot, k = 500, 790, 1120, 6.4
t1 = bot - d(GOODS) * k; t2 = t1 - d(OPS) * k; t3 = t2 - d(LEFT) * k
m, B, z = 645, 1085, 190
save('1-회원비', bg('#d6caf7') + title('회원비가', 232, 100, 140, RED, -1) + title('물건 팔아', 742, 91, 140, INK, -1) + title('남긴 돈만큼', 232, 238, 140, INK, -1)
     + hand('2026년 11월 22일까지 12주', 1492, 300, 58, at='r')
     + hand('판 돈을 100달러로 보면', 232, 402, 62)
     + box(VIO, x0, t1, x1, bot, False) + box(LIL, x0, t2, x1, t1, False, False) + box(INK, x0, t3, x1, t2, False, False)
     + num('물건값', m, t1 + 60, 72, '#fff', at='c') + num('88.8달러', m, t1 + 155, 74, '#fff', at='c') + hand('660.02억', m, t1 + 255, 64, '#fff', at='c')
     + hand('운영비와', 480, t2 - 12, 58, at='r') + hand('인건비 등', 480, t2 + 50, 58, at='r') + num('9.2달러', 480, t2 + 118, 62, at='r') + hand('68.45억', 480, t2 + 188, 58, at='r')
     + photo('수레.webp', 84, 762, 350) + hand('판 돈 743.55억', m, bot + 20, 60, at='c')
     + line([(x1, t3), (872, 410)], INK, 5, '14 14') + line([(x1, t2), (872, 1185)], INK, 5, '14 14')
     + box('#fdfdfc', 870, 405, 1494, 1192) + hand('남은 돈과 회원비를 확대', 1182, 434, 60, at='c')
     + box(INK, 905, B - d(LEFT) * z, 1160, B, False, False) + box(RED, 1204, B - d(FEE) * z, 1459, B, False, False) + line([(890, B), (1474, B)])
     + num('2.0달러', 1032, B - d(LEFT) * z - 88, 78, at='c') + num('1.9달러', 1332, B - d(FEE) * z - 100, 78, RED, at='c') + pen(1332, B - d(FEE) * z - 60, 146, 58, 12)
     + hand('15.08억', 1032, 850, 72, '#fff', at='c') + hand('달러', 1032, 928, 72, '#fff', at='c') + hand('14.12억', 1332, 850, 72, '#fff', at='c') + hand('달러', 1332, 928, 72, '#fff', at='c')
     + hand('팔아 남긴 돈', 1032, B + 24, 60, at='c') + hand('회원비', 1332, B + 18, 70, RED, at='c'))
finish()
