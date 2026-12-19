/* 자연광 계산 하나로(12/20 석스님 "날씨가 흐리면 자연광의 광량 알아서 조절 … 다 코드화, 그때그때 말하게 하지 말고, 날씨와 자동 연동"):
   해 고도 + 실효 운량 + 비·눈·안개 (+ 있으면 일사량 예보) → 직사광 D, 전체 광량 T(맑은 날=1), 눈에 느껴지는 밝기 L, 흐린 날 덮개 veil, 실내등 필요 lamp.
   화면은 이 값만 쓴다 — 날씨 종류별로 따로 고치지 않는다. 모두 이어진 식이라 구름이 늘면 조금씩 어두워진다. 검사 node workroom/house1/light.test.js */
(function (root) {
  'use strict';
  const R = Math.PI / 180, cl = (x, a, b) => Math.min(b, Math.max(a, x)), sm = (a, b, x) => { const t = cl((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const ghi0 = el => { if (el <= 0) return 0; const s = Math.sin(el * R); return 1098 * s * Math.exp(-0.057 / s); };                 // 맑은 하늘 수평면 일사 W/m²(Haurwitz)
  const dni0 = el => el <= 0 ? 0 : 1353 * Math.pow(0.7, Math.pow(1 / Math.sin(Math.max(el, 1) * R), 0.678));                         // 맑은 하늘 직달 일사(Meinel)
  /* 층별 구름 → 빛을 가리는 정도: 높은 구름은 얇아 35%만, 중간 80%, 낮은 구름 전부 */
  const cover = (low, mid, high, all) => [low, mid, high].some(v => v == null) ? (all == null ? null : cl(all / 100, 0, 1)) : 1 - (1 - cl(low / 100, 0, 1)) * (1 - .8 * cl(mid / 100, 0, 1)) * (1 - .35 * cl(high / 100, 0, 1));
  function model(o) {   // o: {el 해 고도, cover 0~1, kind ''|rain|storm|snow|fog, pow 0~1, ghi, dni}
    const N = cl(o.cover || 0, 0, 1), p = cl(o.pow || 0, 0, 1), k = o.kind || '', wet = k === 'rain' || k === 'storm';
    let T = (1 - 0.75 * Math.pow(N, 3.4)) * (wet ? 1 - .5 * p : k === 'snow' ? 1 - .25 * p : k === 'fog' ? .7 : 1) * (k === 'storm' ? .75 : 1);   // Kasten–Czeplak 운량식 + 비구름 두께
    let D = Math.pow(1 - N, 1.1) * (wet || k === 'snow' ? 1 - .9 * sm(0, .25, p) : k === 'fog' ? .1 : 1);
    if (o.el > 8) {   // 일사량 예보가 있으면 반씩 섞음(해가 낮을 땐 시각 차이로 틀리기 쉬워 식만)
      if (o.ghi != null) T = T * .5 + cl(o.ghi / ghi0(o.el), .04, 1.05) * .5;
      if (o.dni != null) D = D * .5 + cl(o.dni / dni0(o.el), 0, 1) * .5;
    }
    T = cl(T, .04, 1); D = cl(D, 0, 1);
    const E = ghi0(o.el) * T, L = Math.sqrt(T), day = sm(-5, 5, o.el);
    return { D, T, L, E, veil: .78 * (1 - L) * day, lamp: 1 - sm(40, 130, E) };   // lamp: 흐려서 어두운 낮·해 질 녘이면 사람 있는 방에 불
  }
  root.DAYLIGHT = { model, cover, ghi0, dni0 };
  if (typeof module !== 'undefined') module.exports = root.DAYLIGHT;
})(typeof window !== 'undefined' ? window : globalThis);
