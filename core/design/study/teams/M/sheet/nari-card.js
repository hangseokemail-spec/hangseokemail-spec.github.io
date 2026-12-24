/* 나리 시트에 들어가는 글과 칸 */
(function (root) {
  const N = root.Nari, C = N.C;
  (root.Cards = root.Cards || {}).nari = {
    name: '나리', en: 'NARI', role: '지도 그리는 열 살 아이', draw: N.draw, hand: N.hand, faces: root.NariFaces,
    top: 3.04, half: .82, heads: 3, headTop: 2.755, unitHead: .9, bg: '#EDECE8', accent: C.red,
    small: '뻗친 머리, 노란 옷, 지도통',
    lines: [[2.755, '머리 끝'], [1.79, '턱'], [.70, '옷단'], [0, '발바닥']],
    palette: [['웃옷', C.coat, C.coatS], ['바지와 지도통', C.teal, C.tealS], ['목수건과 신발', C.red, C.redS], ['머리', C.hair, C.hairS], ['살', C.skin, C.skinS], ['양말', C.sock, C.sockS], ['눈동자', C.iris, C.irisL], ['입안과 혀', C.mouth, C.tongue], ['잉크 얼룩', C.ink, C.ink]],
    marks: ['정수리에 뻗친 머리 한 가닥', '왼쪽 양말만 흘러내림', '오른쪽 소매에 잉크 얼룩 셋', '지도통은 늘 왼쪽 어깨 위로'],
    faceBox: { y: 1.52, h: 1.56 },
    /* 아래 줄: 눈과 입, 손, 신발과 지도통을 크게 */
    close: ({ at, txt }) => {
      let s = txt(620, 818, '얼굴', 19, 700, '#26292b'), id = 0; const face = (x, f, n) => { const k = 'nc' + (++id); return `<clipPath id="${k}"><rect x="${x}" y="838" width="190" height="158" rx="12"/></clipPath><g clip-path="url(#${k})"><rect x="${x}" y="838" width="190" height="158" fill="#fff" opacity=".6"/>${at(x + 95, 838 + 158 / 2 + 2.12 * 186, 186, N.draw({ face: f, bust: 1 }))}</g>` + txt(x + 95, 1018, n, 15, 600, '#4b5053', 'middle'); };
      s += face(620, {}, '뜬 눈') + face(822, { lidU: 0 }, '감은 눈') + txt(1050, 818, '손', 19, 700, '#26292b');
      [['rest', '쉼'], ['open', '펴기'], ['point', '가리키기'], ['fist', '주먹'], ['grip', '쥐기']].forEach(([k, n], i) => { const x = 1096 + (i % 3) * 142, y = 884 + (i / 3 | 0) * 96; s += at(x, y, 290, `<rect x="-.185" y="-.082" width=".12" height=".164" rx=".03" fill="${C.coatL}"/>` + N.hand(k, 0, 0, 0, 1)) + txt(x, y + 45, n, 15, 600, '#4b5053', 'middle'); });
      return s;
    },
    poses: [
      { name: '저쪽이야!', note: '궁금하면 몸이 먼저 기운다', o: { yaw: 32, face: { mouthOpen: .6, mouthCurve: 1.1, mouthW: 1.1, teeth: 1, tongue: 1, browIn: .5, browOut: .6, look: [.8, .2] }, pose: { lean: 7, armL: { elbow: [.50, 1.62, .22], hand: [.66, 1.74, .56], shape: 'point', thumb: 1, z: 2 }, armR: { out: 38, fwd: -18 }, legL: { foot: [.20, 0, .24] }, legR: { foot: [-.18, .02, -.22], pitch: -14 } } } },
      { name: '달리기', note: '생각보다 발이 먼저 나간다', o: { yaw: 52, face: { mouthOpen: .5, mouthCurve: 1, teeth: 1, tongue: 1, browIn: -.2, browOut: .4 }, pose: { lean: 13, tilt: -5, wind: -.12, armL: { elbow: [.38, 1.36, -.26], hand: [.34, 1.42, -.02], shape: 'fist' }, armR: { elbow: [-.38, 1.34, .22], hand: [-.24, 1.56, .42], shape: 'fist', thumb: 1, z: 2 }, legL: { foot: [.16, .16, .50], knee: [.16, .62, .34], pitch: 22, turn: 0 }, legR: { foot: [-.16, .42, -.50], knee: [-.16, .46, -.02], pitch: -62, turn: 0 } } } },
      { name: '여기가 어디지?', note: '길을 잃어도 말하지 않는다', o: { yaw: 14, tilt: 6, face: { browIn: .95, browOut: -.1, look: [-.9, -.2], mouthOpen: 0, mouthCurve: .2, mouthW: .8, wavy: 1, cheek: .95, fx: ['sweat'] }, pose: { armL: { elbow: [.50, 1.36, .10], hand: [.40, 1.22, .40], shape: 'grip', z: 3 }, armR: { elbow: [-.50, 1.36, .10], hand: [-.40, 1.22, .40], shape: 'grip', z: 3 } }, map: 1 } },
      { name: '찾았다!', note: '두 발이 땅에서 떨어진다', o: { yaw: 18, tilt: -5, lift: .26, face: { browIn: .9, browOut: .7, lidU: 0, closed: 'up', mouthOpen: .84, mouthCurve: 1.2, mouthW: 1.5, mouthY: .045, teeth: 1, tongue: 1, cheek: .95 }, pose: { lean: -3, armL: { elbow: [.60, 1.78, .02], hand: [.72, 2.10, .06], shape: 'open', thumb: 1, z: 2 }, armR: { elbow: [-.60, 1.78, .02], hand: [-.74, 2.08, .06], shape: 'open', thumb: -1, z: 2 }, legL: { foot: [.30, .12, -.06], knee: [.30, .55, .16], pitch: -34, turn: 30 }, legR: { foot: [-.26, .22, -.20], knee: [-.24, .52, .16], pitch: -40, turn: -20 } } } },
    ],
  };
})(typeof window !== 'undefined' ? window : globalThis);
