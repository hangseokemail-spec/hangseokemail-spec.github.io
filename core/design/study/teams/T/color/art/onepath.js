// 발표 한 장: 산호 바탕, 같은 계열의 짙은 글자, 길 하나만 흰색
const W = 1600, H = 900;
const P = {
  main: { bg: '#ff5a45', ink: '#451009', road: '#e3ecfb', pin: '#451009', key: '#ffd21f' },
  a: { bg: '#ffffff', ink: '#1f2937', road: '#3b82f6', pin: '#1f2937', key: '#ffd21f' },
  b: { bg: '#ff5a45', ink: '#ffffff', road: '#ffd21f', pin: '#2b59ff', key: '#19a974' },
};
const D = 'M190 690H390Q480 690 480 600V330Q480 240 570 240H760Q850 240 850 330V560Q850 650 940 650H1130Q1220 650 1220 560V420Q1220 330 1310 330H1452';
function draw(c, p) {
  box(c, 0, 0, W, H, p.bg);
  line(c, D, p.road, 128);
  // 길의 결: 바탕색을 다시 써서 나란한 줄 넷을 긋는다
  [[90, p.bg], [84, p.road], [46, p.bg], [40, p.road]].forEach(([w, k]) => line(c, D, k, w));
  // 끝은 버스의 앞머리
  at(c, 1440, 330, 1, () => { box(c, -96, -74, 184, 148, p.road, 30); box(c, 30, -52, 38, 104, p.pin, 12); [-78, -42, -6].forEach(x => box(c, x, -52, 26, 104, p.bg, 6)); box(c, 76, -50, 10, 22, p.pin, 5); box(c, 76, 28, 10, 22, p.pin, 5); });
  const S = [[190, 690, '3월', '가고 싶은 곳을\n반마다 셋씩', 150, 498], [480, 470, '5월', '교사 둘이\n먼저 다녀온다', 562, 480], [850, 440, '7월', '버스와 숙소를\n잡는다', 932, 420], [1220, 500, '9월', '방과 자리를\n학생이 짠다', 1304, 540]];
  S.forEach(([x, y, m, s, tx, ty], i) => { dot(c, x, y, i ? 27 : 46, p.pin); dot(c, x, y, i ? 10 : 34, i ? p.road : p.key); T(c, m, tx, ty, 62, p.ink, 'Do Hyeon', 400); T.lh = 1.32; T(c, s, tx, ty + 48, 32, p.ink, 'Pretendard', 700, 'left', -.02); T.lh = 1.3; });
  T(c, '10월에 떠나려면 3월에 묻는다', 1504, 838, 80, p.ink, 'Do Hyeon', 400, 'right', -.02);
  T(c, '수학여행 준비, 네 번의 정거장', 96, 112, 34, p.ink, 'Pretendard', 800);
  T(c, '출발', 1440, 456, 40, p.ink, 'Do Hyeon', 400, 'center');
  grain(c, W, H, .045);
}
