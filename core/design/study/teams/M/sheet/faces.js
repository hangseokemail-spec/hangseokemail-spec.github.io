/* 나리의 표정 아홉. 차례는 약한 것에서 센 것으로. 값은 nari.js의 FACE 칸 */
(function (root) {
  root.NariFaces = [
    { id: 'neutral', name: '평소', note: '궁금한 눈, 입꼬리만 살짝', yaw: 20, face: { mouthCurve: .5, browOut: .1 } },
    { id: 'joy', name: '기쁨', note: '아랫눈꺼풀이 먼저 올라온다', yaw: 20, tilt: 4, face: { browIn: .5, browOut: .5, lidL: .55, mouthOpen: .55, mouthCurve: 1.1, mouthW: 1.15, teeth: 1, tongue: 1, cheek: .85, shine: 1 } },
    { id: 'laugh', name: '크게 웃음', note: '입은 여기까지만 벌린다', yaw: 20, tilt: -7, face: { browIn: .9, browOut: .7, lidU: 0, closed: 'up', mouthOpen: .84, mouthCurve: 1.2, mouthW: 1.5, mouthY: .045, teeth: 1, tongue: 1, cheek: .95 } },
    { id: 'mischief', name: '장난', note: '눈썹 하나, 입꼬리 하나', yaw: 28, tilt: 7, face: { browIn: -.35, browOut: .25, browSkew: .95, lidU: .72, lidL: .35, look: [.8, 0], mouthCurve: 1.0, mouthSkew: 1.1, mouthW: 1.1 } },
    { id: 'surprise', name: '놀람', note: '눈동자가 작아진다', yaw: 14, face: { browIn: 1.15, browOut: 1.05, lidU: 1.2, pupil: .68, mouthOpen: .72, mouthCurve: -1.1, mouthW: .5, mouthY: .03, mouthSq: 2, cheek: .35, fx: ['shock'] } },
    { id: 'fluster', name: '당황', note: '길 잃은 걸 숨길 때', yaw: 20, tilt: 3, face: { browIn: .95, browOut: -.15, look: [-1, .25], pupil: .85, mouthOpen: .16, mouthCurve: .1, mouthW: 1.05, wavy: 1, teeth: 2, cheek: 1, flush: 1, fx: ['sweat'] } },
    { id: 'sad', name: '슬픔', note: '눈썹 안쪽이 올라간다', yaw: 20, tilt: 9, face: { browIn: 1.15, browOut: -.75, lidU: .74, slant: -.55, look: [0, -.6], mouthCurve: -1.5, mouthW: .8, tear: 1, cheek: .6 } },
    { id: 'angry', name: '화남', note: '눈썹 안쪽이 눈까지 내려온다', yaw: 20, tilt: 5, face: { browIn: -1.35, browOut: .75, lidU: .78, slant: .75, lidL: .25, pupil: .85, mouthOpen: .42, mouthCurve: -1.2, mouthW: 1.05, teeth: 2, cheek: .75, fx: ['anger'] } },
    { id: 'scared', name: '무서움', note: '눈빛을 지운다', yaw: 14, tilt: -3, face: { fear: 1, browIn: 1.45, browOut: .1, lidU: 1.15, pupil: .5, shine: 0, mouthOpen: .42, mouthCurve: -.7, mouthW: 1.25, wavy: 1, teeth: 2, cheek: 0, fx: ['sweat'] } },
  ];
})(typeof window !== 'undefined' ? window : globalThis);
