/* 집 그림 위에 몸, 그림자, 문을 그린다. 바닥 그림은 그대로 두고 투명한 도화지 하나만 갈아 그린다 */
import { LOW } from './house-fix.js';
import { Doer } from './mind.js';
import { Actor, Painter, FOOT, TILE, HPX } from './actor.js';
const { max, min, round, hypot, PI } = Math;
const TAU = PI * 2;
export class Stage {
  constructor(cv, HE, P) { this.cv = cv; this.x = cv.getContext('2d'); this.HE = HE; this.P = P || new Painter(192); this.tmp = document.createElement('canvas'); this.sil = document.createElement('canvas'); this.sil.width = this.sil.height = 72; this.view = { x: 0, y: 0, k: 1 };
    this.BLK = HE.blocks.filter(b => !LOW.includes(b.id)).map(b => ({ x0: b.rect[0], x1: b.rect[2], y0: HE.proj(0, b.rect[1], b.h)[1], y1: HE.proj(0, b.rect[3], 0)[1], chair: b.chair })); this.SEAT = Object.fromEntries(HE.m.seats.map(s => [s.id, s])); }
  doors() { const { HE, x } = this; for (const k of HE.DK) { const D = HE.doors[k], f = D.open; if (f > .99) continue; const [sx, sy] = HE.SLIDE[D.d.slide]; let [x0, y0, x1, y1] = D.d.rect; const w = (x1 - x0) * f, h = (y1 - y0) * f; if (sx < 0) x1 -= w; if (sx > 0) x0 += w; if (sy < 0) y1 -= h; if (sy > 0) y0 += h; const H = k === 'post' ? HE.m.wallHeight : 16, T = HE.proj(0, y0, H)[1], M = HE.proj(0, y1, H)[1], B = HE.proj(0, y1, 0)[1]; const W = x1 - x0; x.fillStyle = '#8d6240'; x.fillRect(x0, T, W, M - T); x.fillStyle = k === 'post' ? '#b98353' : '#c08d5c'; x.fillRect(x0, M, W, B - M); x.fillStyle = '#a67347'; for (let i = 7; i < W; i += 8) x.fillRect(x0 + i, M, 1, B - M);
    if (k === 'post') { x.fillStyle = '#bcd8ee'; x.fillRect(x0 + W * .27, M + (B - M) * .2, W * .46, (B - M) * .22); x.fillStyle = '#f3dca8'; x.beginPath(); x.arc(x0 + W * .12, M + (B - M) * .58, 1.6, 0, TAU); x.fill(); } x.strokeStyle = 'rgba(95,65,42,.4)'; x.lineWidth = .5; x.strokeRect(x0 + .35, T + .35, W - .7, B - T - .7); x.beginPath(); x.moveTo(x0, M); x.lineTo(x1, M); x.stroke(); } }
  draw(L) {
    const { x, cv, view: v, P } = this; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, cv.width, cv.height); x.setTransform(v.k, 0, 0, v.k, -v.x * v.k, -v.y * v.k); this.doors();
    const S = TILE * HPX, px = min(512, max(64, round(S * v.k))); P.size(px); if (this.tmp.width !== px) this.tmp.width = this.tmp.height = px; const X = this.tmp.getContext('2d'), Z = this.sil.getContext('2d');
    for (const b of L.slice().sort((a, c) => a.y - c.y)) {
      const [sx, sy] = this.HE.proj(b.x, b.y, 0), A = b.A; if ((sx - v.x) * v.k < -S * v.k || (sx - v.x) * v.k > cv.width + S * v.k || (sy - v.y) * v.k < -9 || (sy - v.y - S) * v.k > cv.height) continue; const base = A.base || 0, l = sx - S / 2, t = sy - S * FOOT, k = px / S; P.look(0); A.quality(px > 230 ? 'hi' : 'lo'); A.mat?.color?.setScalar(.88); P.draw(A); A.mat?.color?.setScalar(1);   /* 집 안은 바깥보다 조금 어둡다 */
      X.setTransform(1, 0, 0, 1, 0, 0); X.globalCompositeOperation = 'copy'; X.drawImage(P.canvas, 0, 0); X.globalCompositeOperation = 'source-over';
      // 그림자: 발밑의 짙은 자국(뜨면 옅고 작아짐) + 몸 모양 그대로 누운 옅은 그림자
      const lift = A.air + (b.sitting ? 0 : base), q = max(.25, 1 - lift * 2.2); if (!b.sitting) {
        Z.globalCompositeOperation = 'copy'; Z.drawImage(P.canvas, 0, 0, 72, 72); Z.globalCompositeOperation = 'source-in'; Z.fillStyle = '#3a2417'; Z.fillRect(0, 0, 72, 72);
        X.globalCompositeOperation = 'destination-over'; X.setTransform(k, 0, 0, k, -l * k, -t * k);   // 몸 뒤에 깔고, 아래에서 몸과 함께 가구에 가려진다
        X.save(); X.translate(sx, sy - 1); X.scale(1, .42); const g = X.createRadialGradient(0, 0, 1, 0, 0, 13 * (.6 + .4 * q)); g.addColorStop(0, `rgba(42,26,16,${.5 * q})`); g.addColorStop(1, 'rgba(42,26,16,0)'); X.fillStyle = g; X.beginPath(); X.arc(0, 0, 14, 0, TAU); X.fill(); X.restore();
        X.save(); X.translate(sx, sy); X.transform(1, 0, -.42, -.3, 0, 0); X.globalAlpha = .2; X.beginPath(); X.rect(-S, -S * FOOT, 2 * S, S * FOOT + 1); X.clip(); X.drawImage(this.sil, -S / 2, -S * FOOT, S, S); X.restore(); }
      if (b.sitting) {   // 앉은 자리에 닿는 그늘: 몸 모양을 살짝 비껴 깔아 방석에 얹힌 느낌을 준다
        Z.globalCompositeOperation = 'copy'; Z.drawImage(P.canvas, 0, 0, 72, 72); Z.globalCompositeOperation = 'source-in'; Z.fillStyle = '#3a2417'; Z.fillRect(0, 0, 72, 72);
        X.globalCompositeOperation = 'destination-over'; X.setTransform(k, 0, 0, k, -l * k, -t * k); for (const [dx, dy] of [[1.2, .8], [2.2, 1.4], [3.2, 1.8]]) { X.globalAlpha = .13; X.drawImage(this.sil, l + dx, t + dy, S, S); } X.globalAlpha = 1; }
      X.globalCompositeOperation = 'destination-out'; X.fillStyle = '#000'; X.setTransform(k, 0, 0, k, -l * k, -t * k); const inSeat = b.sitting && b.seat;
      for (const B of this.BLK) { if (B.y1 <= sy + 1 || B.x1 <= l + 6 || B.x0 >= l + S - 6 || B.y0 >= sy + 6) continue; if (B.chair && Math.abs(sx - (B.x0 + B.x1) / 2) < 24 && Math.abs(sy - (B.y1 - 6.8)) < 26) continue; X.fillRect(B.x0, B.y0, B.x1 - B.x0, B.y1 - B.y0); }
      if (inSeat) for (const F of b.seat.front || []) { X.beginPath(); F.forEach((p, i) => X[i ? 'lineTo' : 'moveTo'](p[0], p[1])); X.fill(); }
      if (inSeat && b.seat.cut) X.fillRect(l, sy + b.seat.lift0 - b.seat.cut, S, 60);
      const O = b.old; if (b.fade > 0 && O) { const f = b.fade / .22; x.globalAlpha = f; x.drawImage(O.c, O.l, O.t, S, S); x.globalAlpha = 1 - f; }
      x.drawImage(this.tmp, l, t, S, S); x.globalAlpha = 1;
      if (b.seat?.kind === '침대' && !(b.fade > 0)) { const o = b.old ||= { c: document.createElement('canvas') }; if (o.c.width !== px) o.c.width = o.c.height = px; const q = o.c.getContext('2d'); q.globalCompositeOperation = 'copy'; q.drawImage(this.tmp, 0, 0); o.l = l; o.t = t; }   // 눕거나 일어날 때 겹쳐 넘길 앞 모습
    }
  }
}
/* 가까이 보기: 같은 몸을 앞쪽에서. 몸이 돌아서면 보는 자리도 천천히 돌아 얼굴이 보인다 */
export class Closeup {
  constructor(cv) { this.cv = cv; this.x = cv.getContext('2d'); this.yaw = 0; }
  follow(b, dt) { const r = b.A.root.rotation.y, t = r - Math.sin(r * .5 + .3) * .3 - .12; let e = t - this.yaw; e = ((e + PI) % TAU + TAU) % TAU - PI; this.yaw += e * min(1, dt * 2.2); }
  draw(P, b, dt) { this.follow(b, dt); let A = b.A; if (A.p.lie > .3) { if (!this.nap) { const N = new Actor(A.B, A.mind); N.yaw = 0; this.nap = new Doer(N); this.nap.set('sleep', null); for (let i = 0; i < 40; i++) { this.nap.tick(1 / 30, { sit: true }); N.step(1 / 30); } } this.yaw = 0; A = this.nap.A; this.nap.tick(dt, { sit: true }); A.step(dt); }   // 침대에 누우면 여기서는 앉아 조는 모습
    const { x, cv } = this, w = cv.width, h = cv.height; const s = min(w * 1.6, h * 1.24), px = min(900, round(s)); P.size(px); A.quality('hi'); P.look(this.yaw, .16); const base = A.base; A.root.position.y -= base || 0; P.draw(A); A.root.position.y += base || 0;
    x.clearRect(0, 0, w, h); const fy = min(h * .93, h / 2 + s * .4); x.save(); x.translate(w / 2, fy); x.scale(1, .24); const q = max(.3, 1 - A.air * 1.6), g = x.createRadialGradient(0, 0, 4, 0, 0, s * .2); g.addColorStop(0, `rgba(80,48,28,${.42 * q})`); g.addColorStop(1, 'rgba(80,48,28,0)'); x.fillStyle = g; x.beginPath(); x.arc(0, 0, s * .2, 0, TAU); x.fill(); x.restore(); x.drawImage(P.canvas, w / 2 - s / 2, fy - s * FOOT, s, s); P.look(0);
   }
}
