/* 색 섞는 작은 함수들. 브라우저: script 태그로 mix.js를 부르고 → Mix.gradient(…)
   node: const Mix = require('./mix.js')
   셈은 study/tools/color.py와 같다(test.js가 맞춰 본다). 모든 색은 '#rrggbb'.

   ramp('#2f6fde', 9)                      같은 색의 단계 [{hex,L,C,h}…] 밝은 것부터
   gradient(['#ffd24a','#2456c8'], 7)      거쳐 가는 색. {in:'oklch'|'oklab'|'srgb', hue:'shorter'|'longer'}
   css(['#ffd24a','#2456c8'], '90deg')     위를 linear-gradient 문장으로
   shadow('#e8dcc4')                       바탕색에서 가져온 그림자 {hex, css}
   over('#0074bc', '#f6f5f0', 1, 'multiply')   겹친 결과 색. normal|multiply|screen|overlay|plus
   contrast('#111111', '#ffffff')          글자 대비(WCAG 2)
   fit('#e0a100', '#ffffff', 4.5)          대비가 될 때까지 밝기만 옮긴 색 {hex, contrast, moved, ok}
*/
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.Mix = make();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const clamp = (x, a = 0, b = 1) => Math.min(Math.max(x, a), b);
  const D = Math.PI / 180;

  function rgb(h) {
    h = String(h).trim().replace(/^#/, '');
    if (h.length === 3) h = [...h].map(c => c + c).join('');
    if (!/^[0-9a-f]{6}$/i.test(h)) throw new Error('색 값이 아님: ' + h);
    return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
  }
  const hexa = c => '#' + c.map(x => Math.round(clamp(x) * 255).toString(16).padStart(2, '0')).join('');
  const lin = c => c.map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
  const gam = c => c.map(x => x <= .0031308 ? 12.92 * x : 1.055 * Math.max(x, 0) ** (1 / 2.4) - .055);

  function oklab(hex) {
    const [r, g, b] = lin(rgb(hex));
    const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b);
    const m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b);
    const s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b);
    return [.2104542553 * l + .7936177850 * m - .0040720468 * s,
      1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
      .0259040371 * l + .7827717662 * m - .8086757660 * s];
  }
  const polar = ([L, a, b]) => [L, Math.hypot(a, b), (Math.atan2(b, a) / D + 360) % 360];
  const oklch = hex => polar(oklab(hex));

  function back(L, C, h) {
    const a = C * Math.cos(h * D), b = C * Math.sin(h * D);
    const l = (L + .3963377774 * a + .2158037573 * b) ** 3;
    const m = (L - .1055613458 * a - .0638541728 * b) ** 3;
    const s = (L - .0894841775 * a - 1.2914855480 * b) ** 3;
    return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
      -.0041960863 * l - .7034186147 * m + 1.7076147010 * s];
  }
  const fits = (L, C, h) => back(L, C, h).every(x => x >= -.0005 && x <= 1.0005);
  /** 화면이 못 내는 색이면 밝기와 색상은 두고 채도만 줄인다. [색, 실제로 쓴 채도] */
  function fromOklch(L, C, h) {
    if (!fits(L, C, h)) {
      let lo = 0, hi = C;
      for (let i = 0; i < 30; i++) { const mid = (lo + hi) / 2; if (fits(L, mid, h)) lo = mid; else hi = mid; }
      C = lo;
    }
    return [hexa(gam(back(L, C, h))), C];
  }

  const lum = hex => { const [r, g, b] = lin(rgb(hex)); return .2126 * r + .7152 * g + .0722 * b; };
  function contrast(a, b) { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); }

  /** 두 색 사이 t(0~1). 채도가 gray보다 낮은 끝은 색상을 상대에게서 빌린다(회색의 색상값은 뜻이 없다). */
  function mix(a, b, t, o = {}) {
    const space = o.in || 'oklch', gray = o.gray === undefined ? .02 : o.gray;
    const L = (x, y) => x + (y - x) * t;
    if (space === 'srgb') { const p = rgb(a), q = rgb(b); return hexa(p.map((x, i) => L(x, q[i]))); }
    if (space === 'oklab') { const p = oklab(a), q = oklab(b); return fromOklch(...polar(p.map((x, i) => L(x, q[i]))))[0]; }
    if (space !== 'oklch') throw new Error('모르는 자리: ' + space);
    const p = oklch(a), q = oklch(b);
    if (p[1] < gray && q[1] >= gray) p[2] = q[2];
    if (q[1] < gray && p[1] >= gray) q[2] = p[2];
    let d = q[2] - p[2];
    if (d > 180) d -= 360; else if (d < -180) d += 360;          // 짧은 길
    if (o.hue === 'longer') d = d > 0 ? d - 360 : d + 360;        // 긴 길
    return fromOklch(L(p[0], q[0]), L(p[1], q[1]), (p[2] + d * t + 360) % 360)[0];
  }
  /** 끝 색 둘 이상을 거쳐 가는 색 n개(양끝 포함) */
  function gradient(stops, n = 7, o = {}) {
    const k = stops.length - 1;
    if (k < 1 || n < 2) throw new Error('색 둘, 단계 둘부터');
    return Array.from({ length: n }, (_, i) => {
      const x = i / (n - 1) * k, j = Math.min(Math.floor(x), k - 1);
      return x === j ? hexa(rgb(stops[j])) : x === j + 1 ? hexa(rgb(stops[j + 1])) : mix(stops[j], stops[j + 1], x - j, o);
    });
  }
  /** 'in oklch'를 모르는 화면(PPT, 옛 브라우저)에서도 같은 색이 나오게 색을 뽑아 늘어놓는다 */
  const css = (stops, dir = '90deg', n = 9, o = {}) => `linear-gradient(${dir}, ${gradient(stops, n, o).join(', ')})`;

  /** 같은 색의 단계. 밝기는 같은 걸음, 채도는 원래 색의 밝기에서 가장 높고 양끝으로 준다.
      turn:[밝은 끝, 어두운 끝] 색상을 돌리는 각도. 안 주면 밝은 끝은 노랑(100) 쪽, 어두운 끝은 파랑(265) 쪽으로 8도.
      노랑(75~130)만은 어두운 끝을 주황(55) 쪽으로 많이 돌린다. 그대로 어둡게 하면 올리브색이 된다. */
  function ramp(hex, n = 9, o = {}) {
    const [L0, C0, h0] = oklch(hex), hi = o.light || .97, lo = o.dark || .24;
    const near = (to, max) => clamp(((to - h0 + 540) % 360) - 180, -max, max);
    const yellow = h0 > 75 && h0 < 130;
    const turn = o.turn || [near(100, 8), yellow ? near(55, 45) : near(265, 8)];
    const top = clamp(L0, lo + .05, hi - .05);
    return Array.from({ length: n }, (_, i) => {
      const L = hi + (lo - hi) * i / (n - 1);
      const light = L >= top, far = light ? (L - top) / (hi - top) : (top - L) / (top - lo);
      const u = light ? (1 - L) / (1 - top) : L / top;
      const h = (h0 + (light ? turn[0] : turn[1]) * far + 360) % 360;
      const [x, C] = fromOklch(L, C0 * u ** .7, h);
      return { hex: x, L, C, h };
    });
  }

  /** 바탕색에서 가져온 그림자. 색상은 바탕 그대로, 밝기는 바탕의 0.35배, 채도는 조금 올린다. */
  function shadow(bg, o = {}) {
    const [L, C, h] = oklch(bg), a = o.alpha || .28, y = o.y || 12;
    const x = fromOklch(Math.max(.14, L * .35), C < .004 ? 0 : clamp(C * 1.3, .02, .11), h)[0];
    const v = rgb(x).map(k => Math.round(k * 255)).join(' ');
    return { hex: x, css: `0 ${Math.round(y / 6)}px ${Math.round(y / 3)}px rgb(${v} / ${+(a * .6).toFixed(2)}), 0 ${y}px ${y * 2.5}px rgb(${v} / ${a})` };
  }

  const B = {                                                     // b 아래 색, s 위 색 (W3C compositing-1)
    normal: (b, s) => s,
    multiply: (b, s) => b * s,
    screen: (b, s) => b + s - b * s,
    overlay: (b, s) => b <= .5 ? 2 * b * s : 1 - 2 * (1 - b) * (1 - s),
    plus: (b, s) => Math.min(1, b + s),
  };
  /** 위 색 top을 투명도 alpha로 아래 색 bottom에 겹친 결과 */
  function over(top, bottom, alpha = 1, mode = 'normal') {
    if (!B[mode]) throw new Error('모르는 섞기: ' + mode);
    const s = rgb(top), b = rgb(bottom);
    // plus는 빛을 더하는 것이라 투명도가 위 색의 세기를 줄인다(CSS plus-lighter와 같은 값)
    return hexa(b.map((x, i) => mode === 'plus' ? Math.min(1, x + s[i] * alpha) : x + (B[mode](x, s[i]) - x) * alpha));
  }

  /** 색상과 채도는 두고 밝기만 옮겨 대비를 맞춘다. 양쪽 가운데 덜 옮기는 쪽. */
  function fit(fg, bg, target = 4.5) {
    const [L, C, h] = oklch(fg), now = contrast(fg, bg);
    if (now >= target) return { hex: hexa(rgb(fg)), contrast: now, moved: 0, ok: true };
    for (let d = .002; d <= 1; d += .002) {
      for (const l of [L - d, L + d]) {
        if (l < 0 || l > 1) continue;
        const x = fromOklch(l, C, h)[0], c = contrast(x, bg);
        if (c >= target) return { hex: x, contrast: c, moved: l - L, ok: true };
      }
    }
    const x = contrast('#000000', bg) > contrast('#ffffff', bg) ? '#000000' : '#ffffff';
    return { hex: x, contrast: contrast(x, bg), moved: null, ok: false };
  }

  return { rgb, hexa, oklab, oklch, fromOklch, contrast, mix, gradient, css, ramp, shadow, over, fit };
});
