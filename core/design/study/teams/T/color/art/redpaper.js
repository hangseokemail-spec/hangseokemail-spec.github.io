// 온 지면을 벽돌빛 하나로, 그림만 제 색: 토요판 한 장
const W = 930, H = 1024;
const P = {
  main: { bg: '#a23a24', bg2: '#97341f', ln: '#e9c58a', tx: '#fff1da', pink: '#e98bb0', blue: '#2f6f93', sky: '#a9d5dc', green: '#3f6b45', leaf: '#8fbf8a', yel: '#f0b93c', win: '#8aa9a2', hill: '#7b8a5c', low: '#4b553a', cream: '#f6ecd6', ink: '#23221f' },
  a: { bg: '#fbf9f4', bg2: '#f1ece1', ln: '#8d8578', tx: '#23221f', pink: '#e98bb0', blue: '#2f6f93', sky: '#a9d5dc', green: '#3f6b45', leaf: '#8fbf8a', yel: '#f0b93c', win: '#8aa9a2', hill: '#7b8a5c', low: '#4b553a', cream: '#ffffff', ink: '#23221f' },
  b: { bg: '#1f3a5f', bg2: '#1a3254', ln: '#8fb0cc', tx: '#eef5fb', pink: '#e98bb0', blue: '#2f6f93', sky: '#a9d5dc', green: '#3f6b45', leaf: '#8fbf8a', yel: '#f0b93c', win: '#8aa9a2', hill: '#7b8a5c', low: '#4b553a', cream: '#f6ecd6', ink: '#23221f' },
};
function draw(c, p) {
  const r = rng(12);
  box(c, 0, 0, W, H, p.bg);
  for (let i = 0; i < 420; i++) { const x = r() * W, y = r() * H, L = 40 + r() * 120, v = r() < .5, pts = []; for (let k = 0; k < 6; k++) pts.push(v ? [x + r() * 4, y + k / 5 * L] : [x + k / 5 * L, y + r() * 4]); brush(c, pts, 10 + r() * 22, al(p.bg2, .1 + r() * .22), r); }
  const L = (d, w = 3) => line(c, d, p.ln, w);
  T(c, '토요일의 방', 54, 128, 92, p.tx, 'Song Myung', 400, 'left', -.05);
  T(c, '2026년 12월 26일 토요일', 876, 74, 19, p.tx, 'Pretendard', 600, 'right'); T(c, '주말판 1면', 876, 102, 19, p.tx, 'Pretendard', 600, 'right');
  L('M54 154H876', 2);
  // 방: 선은 바탕에서 긁어낸 듯 한 색
  L('M54 640L300 560H876M300 560V186M300 186H876');
  L('M620 200a34 34 0 1 0 .1 0M620 214V234L634 244M604 268L596 398H644L636 268M596 398H644V552H596Z');   // 괘종시계
  L('M330 420H560M330 434H560M344 434V556M546 434V556M344 492H546M430 463h28M430 524h28');                   // 서랍장
  L('M716 618V474Q776 444 836 474V618M734 486V612M758 476V612M794 476V612M818 486V612M700 618H852L874 662H678ZM690 662V742M862 662V742M716 662V700M836 662V700'); // 의자
  L('M84 742L470 700L612 806L180 872ZM180 872V990M612 806V952M100 744V812');                                    // 탁자
  L('M330 330V404M322 404H338M330 330Q312 312 330 294Q348 312 330 330');                                        // 촛대
  L('M92 250H226V470H92ZM159 250V470M92 360H226');                                                              // 창틀
  // 제 색을 지닌 것
  box(c, 96, 254, 60, 102, p.win); box(c, 163, 254, 59, 102, p.win); box(c, 96, 364, 60, 102, p.win); box(c, 163, 364, 59, 102, p.win);
  fill(c, 'M96 330Q120 312 156 326V356H96ZM163 322Q190 306 222 330V356H163Z', p.hill); fill(c, 'M96 364H156V430Q120 410 96 438ZM163 364H222V420Q196 438 163 424Z', p.hill); box(c, 96, 432, 60, 34, p.low); box(c, 163, 428, 59, 38, p.low);
  at(c, 392, 286, 1, () => { box(c, -52, -66, 118, 146, p.yel); box(c, -44, -58, 102, 130, p.cream); fill(c, 'M-44 72V20Q-10-6 58 26V72Z', p.blue); dot(c, 26, -26, 17, p.sky); line(c, 'M-20 40Q-14 4-22-20M-20 14Q-36 6-34-10M-18 4Q-2-4-4-20', p.green, 6); });
  at(c, 494, 262, 1, () => { box(c, -30, -36, 78, 78, p.cream); fill(c, 'M-22 34V4L4-16L22 2L40-8V34Z', p.green); dot(c, 26, -20, 8, p.yel); });
  at(c, 761, 312, 1.2, () => { box(c, -84, -88, 176, 200, p.cream); box(c, -72, -76, 152, 176, p.blue); fill(c, 'M-72 100V40Q-20 10 80 52V100Z', p.yel); fill(c, 'M-34 58Q-44-8 4-38Q50-8 38 58Z', p.pink); dot(c, 3, -44, 17, p.ink); line(c, 'M-26 24Q4 40 32 22', p.cream, 5); });
  at(c, 468, 410, 1, () => { fill(c, 'M-16 10Q-34-14-16-34H16Q34-14 16 10Z', p.blue); line(c, 'M-20-16Q0-8 20-16', p.cream, 3); [[-20, -62, p.pink], [2, -78, p.yel], [24, -58, p.pink]].forEach(([x, y, k]) => { line(c, `M0-32Q${x / 2} -46 ${x} ${y}`, p.leaf, 4); dot(c, x, y, 12, k); dot(c, x, y, 4.500, p.ink); }); });
  at(c, 254, 774, 1, () => { dot(c, 0, 0, 74, p.cream, 32); dot(c, 0, 0, 54, p.sky, 22); [[-20, -8], [8, -14], [22, 2], [-4, 4]].forEach(([x, y]) => { dot(c, x, y, 19, p.yel, 15, -.4); dot(c, x + 15, y - 7, 4, p.yel); dot(c, x - 5, y - 5, 5, p.cream, 3, -.4); }); });
  at(c, 424, 762, 1, () => { fill(c, 'M-62 12L38-10L66 20L-32 46Z', p.green); fill(c, 'M-32 46L66 20V30L-32 57ZM-62 12L-32 46V57L-62 22Z', p.cream); fill(c, 'M-26 12L16 3L28 16L-14 26Z', p.blue); });
  at(c, 536, 770, 1, () => { fill(c, 'M-20-30H20L15 26H-15Z', p.cream); fill(c, 'M-17-12H17L15 24H-14Z', p.ink); });
  T(c, '비우고 나니\n남은 다섯 가지', 660, 800, 38, p.tx, 'Song Myung', 400, 'left', -.03);
  T.lh = 1.5; T(c, '한 해가 끝나기 전 방을 비웠다.\n가구는 벽과 한 몸이 되고\n마지막까지 제 색을 지킨 것은\n그림과 꽃, 레몬과 책, 커피였다.', 660, 884, 17, p.tx, 'Pretendard', 500); T.lh = 1.3;
  grain(c, W, H, .07);
}
