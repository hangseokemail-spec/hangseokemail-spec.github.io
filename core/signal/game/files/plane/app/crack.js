// 금이 먼저 가고, 떨어진 조각이 다음 적을 부순다. 디자인 연구 카드 q-crack-then-break의 짜임을 종이에 맞춘 것
// 좌표는 모두 적 그림의 가운데를 0으로 본 값(px)이다. 조각의 mx, my는 그 가운데에서 떨어진 거리다
const Crack = (() => {
  const JAG = 4;
  // 맞은 자리에서 뻗는 금. 금과 금 사이가 나중에 떨어질 조각이 된다
  function make(o, x, y) {
    const n = o.w > 150 ? 8 : o.w > 90 ? 6 : 5, far = Math.hypot(o.w, o.h), a0 = Math.random() * 6.283, rays = [];
    for (let i = 0; i < n; i++) {
      const a = a0 + (i + (Math.random() - .5) * .45) / n * 6.283, p = [[x, y]];
      for (let k = 1; k <= JAG; k++) { const d = far * (k / JAG) ** 1.35, b = a + (k < JAG ? (Math.random() - .5) * .5 : 0); p.push([x + Math.cos(b) * d, y + Math.sin(b) * d]) }
      rays.push(p);
    }
    return { x, y, rays, stage: 0, t: 0 };
  }
  const cell = (c, i) => c.rays[i].concat(c.rays[(i + 1) % c.rays.length].slice(1).reverse());
  const mid = (o, c, i) => { let x = 0, y = 0, n = 0; for (const p of cell(c, i)) { x += Math.max(-o.w / 2, Math.min(o.w / 2, p[0])); y += Math.max(-o.h / 2, Math.min(o.h / 2, p[1])); n++ } return [x / n, y / n] };
  const path = (g, p) => { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])) };
  const Z = 2, pad = document.createElement('canvas'), q = pad.getContext('2d');
  // 금 간 적: 1단계는 짧은 금, 2단계는 조각 사이가 벌어진다. 금은 0.095초에 걸쳐 뻗는다
  function draw(g, o, c) {
    if (c.done && c.doneAt === c.stage && c.from === o) return void g.drawImage(c.done, -o.w / 2, -o.h / 2, o.w, o.h);
    const grow = Math.min(1, c.t / .095), w = Math.ceil(o.w * Z), h = Math.ceil(o.h * Z);
    if (pad.width < w || pad.height < h) { pad.width = Math.max(pad.width, w); pad.height = Math.max(pad.height, h) }
    q.setTransform(1, 0, 0, 1, 0, 0); q.globalCompositeOperation = 'source-over'; q.clearRect(0, 0, pad.width, pad.height); q.setTransform(Z, 0, 0, Z, w / 2, h / 2);
    if (c.stage < 2) q.drawImage(o.img, -o.w / 2, -o.h / 2, o.w, o.h);
    else c.rays.forEach((_, i) => { const m = mid(o, c, i), d = Math.hypot(m[0] - c.x, m[1] - c.y) || 1, k = 3.2 * grow; q.save(); q.translate((m[0] - c.x) / d * k, (m[1] - c.y) / d * k); path(q, cell(c, i)); q.clip(); q.drawImage(o.img, -o.w / 2, -o.h / 2, o.w, o.h); q.restore() });
    // 찢어진 종이의 흰 속살과 그 옆 그늘
    q.globalCompositeOperation = 'source-atop'; q.lineJoin = 'miter';
    const len = c.stage < 2 ? .55 * grow : 1;
    const fine = o.w < 90 ? .55 : 1; // 작은 적은 금도 가늘게
    for (const [off, wd, col] of [[1.2 * fine, 3.4 * fine, '#3b2417'], [0, (c.stage < 2 ? 2.4 : 3) * fine, '#fffaf0']]) {
      q.strokeStyle = col; q.lineWidth = wd;
      for (const r of c.rays) { const s = r.length - 1, u = len * s, p = r.slice(0, Math.floor(u) + 1).map(v => [v[0] + off, v[1] + off]), k = Math.floor(u); if (k < s) p.push([r[k][0] + (r[k + 1][0] - r[k][0]) * (u - k) + off, r[k][1] + (r[k + 1][1] - r[k][1]) * (u - k) + off]); path(q, p); q.stroke() }
    }
    if (grow < 1) return void g.drawImage(pad, 0, 0, w, h, -o.w / 2, -o.h / 2, o.w, o.h);
    const d = c.done || document.createElement('canvas'); d.width = w; d.height = h; d.getContext('2d').drawImage(pad, 0, 0); c.done = d; c.doneAt = c.stage; c.from = o;
    g.drawImage(d, -o.w / 2, -o.h / 2, o.w, o.h);
  }
  // 금 모양 그대로 떨어지는 조각. 적 그림을 잘라 만든다
  function shards(o, c) {
    return c.rays.map((_, i) => {
      const p = cell(c, i).map(v => [Math.max(-o.w / 2, Math.min(o.w / 2, v[0])), Math.max(-o.h / 2, Math.min(o.h / 2, v[1]))]), xs = p.map(v => v[0]), ys = p.map(v => v[1]);
      const x0 = Math.min(...xs), y0 = Math.min(...ys), w = Math.max(4, Math.max(...xs) - x0), h = Math.max(4, Math.max(...ys) - y0), cv = document.createElement('canvas'), g = cv.getContext('2d');
      cv.width = Math.ceil(w * Z); cv.height = Math.ceil(h * Z); g.setTransform(Z, 0, 0, Z, -x0 * Z, -y0 * Z);
      g.save(); path(g, cell(c, i)); g.clip(); g.drawImage(o.img, -o.w / 2, -o.h / 2, o.w, o.h); g.restore();
      g.globalCompositeOperation = 'source-atop'; g.strokeStyle = '#fffaf0'; g.lineWidth = o.w < 90 ? 2.6 : 5; path(g, cell(c, i)); g.stroke();
      return { img: cv, w, h, mx: x0 + w / 2, my: y0 + h / 2 };
    });
  }
  return { make, draw, shards };
})();
