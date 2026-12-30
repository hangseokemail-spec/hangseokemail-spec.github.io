/* 땅 위의 몸: 실제 집 도면(house1) 위에서 가속하고, 멈추고, 문 앞에서 기다리고, 서로 비켜 가고, 의자에 올라앉는다.
   자리 x, y는 바닥 단위. 화면 자리는 HE.proj. 빠르기는 바닥 단위/초 */
import { Doer } from './mind.js';
import { wrapA, HPX } from './actor.js';
const { sin, cos, abs, min, max, PI, hypot, atan2, sqrt, sign } = Math, clamp = (x, a, b) => min(b, max(a, x));
const YAW = { B: PI, F: 0, FR: .45, P: PI / 2, PR: -PI / 2, S: 0 };
export class Body {
  constructor(id, A, HE, at) { Object.assign(this, { id, A, HE, x: at[0], y: at[1], vx: 0, vy: 0, yaw: 0, path: [], seat: null, sitting: false, plan: [], box: false, low: false, mood: '', greet: {} }); this.D = new Doer(A); this.stats = { slip: 0, over: 0, near: 99 }; }
  walkTo(p) { this.path = this.HE.path([this.x, this.y], p) || []; this.spot = null; for (const k of this.HE.DK) if (this.HE.doors[k].holder === this && !this.path.some(q => q.door === k)) { this.HE.doorDone(this, k); this.HE.doors[k].gap = this.T + .4; } this.stuckT = 0; return this.path.length > 0; }
  /* 할 일 차례: {go:[x,y]} {sit:자리} {act:[…]} {box:true|false} {base:[행동, 갈래]} {face:각} {wait:초} */
  todo(L) { this.plan = L.slice(); this.step = null; if (this.sitting) { const i = this.plan.findIndex(q => !q.wait || q.both); this.plan.splice(i < 0 ? this.plan.length : i, 0, { stand: 1 }); } this.D.now(); }
  next(dt) {
    let s = this.step; if (!s) { s = this.step = this.plan.shift() || null; this.sT = 0; if (!s) return;
      if (s.go) this.walkTo(s.go); if (s.act) this.D.play(...s.act); if (s.sit) { this.seat = s.sit; } if (s.base) this.D.set(...s.base); if ('mood' in s) this.mood = s.mood; }
    this.sT += dt; const end = () => { this.step = null; };
    if (s.go) { if (!this.path.length && hypot(this.vx, this.vy) < 3) end(); }
    else if (s.face != null) { this.want = s.face; if (abs(wrapA(this.yaw - s.face)) < .12) end(); }
    else if (s.sit) this.sit(dt, s, end);
    else if (s.stand) this.stand(dt, end);
    else if (s.act) { if (!this.D.busy()) end(); }
    else if (s.wait) { if (this.sT > s.wait && (!s.both || this.sT > 12 || this.all.every(o => o.step?.both || o.step?.go && o.plan.every(q => !q.both)))) end(); }
    else if ('box' in s && this.A.mind.nohand) { this.box = false; end(); }   // 상자는 손 있는 이만 나른다
    else if ('box' in s) { if (!s.did) { s.did = 1; this.D.now(s.box ? 'lift' : 'put'); } if (s.box && this.D.t > .6) this.box = true; if (!s.box && this.D.t > .7) this.box = false; if (!this.D.busy()) { this.box = s.box; end(); } }
    else end();
  }
  /* 앉기: 의자를 등지고 → 몸을 낮춰 힘을 모으고 → 살짝 뛰어 엉덩이부터 올라앉아 → 출렁임이 잦아든다 */
  /* 눕기와 일어나기: 이불 위를 밟지 않게 침대 앞에 섰다가, 자리를 바꾸고 앞 모습과 0.22초 겹쳐 넘긴다(stage.js가 fade를 보고 그림) */
  swap(at, base, yaw, o) { const A = this.A; [this.x, this.y] = at; this.vx = this.vy = 0; this.pose = ''; this.sitting = !!o.sit; A.base = o.base || 0; A.x = at[0]; A.y = at[1]; A.vx = A.vy = A.ax = A.ay = 0; A.yaw = this.yaw = this.want = yaw; this.D.now(); this.D.set(base, null); for (let i = 0; i < 36; i++) { this.D.tick(1 / 30, o); A.step(1 / 30); } this.fade = .22; }
  /* 앉는 높이. 키가 작은 이(닷, 버드)는 책상 너머로 얼굴이 보이게, 침대에서는 이불 밖으로 나오게 조금 올린다 */
  high() { const S = this.seat; return -(S.lift || 0) / HPX + (S.kind === '침대' || S.id.startsWith('dev') && S.face === 'F' ? min(this.A.mind.perch || 0, S.kind === '침대' ? .12 : 1) : 0); }
  sit(dt, s, end) {
    if (this.seat.kind === '침대') { this.want = 0; if (abs(wrapA(this.yaw)) > .25 || (s.t = (s.t || 0) + dt) < .35) return; this.swap(this.seat.foot, 'lie', 0, { sit: true, base: this.high() }); end(); return; }
    const S = this.seat, A = this.A, yaw = YAW[S.face] ?? 0; this.want = yaw; if (!s.p) { if (abs(wrapA(this.yaw - yaw)) > .25) return; s.p = 1; s.t = 0; s.from = [this.x, this.y]; this.D.now(); }
    s.t += dt; const t = s.t, T0 = .28, L = .36; if (t < T0) { this.pose = 'crouch'; return; }
    const u = clamp((t - T0) / L, 0, 1), h = this.high(); this.x = s.from[0] + (S.foot[0] - s.from[0]) * u; this.y = s.from[1] + (S.foot[1] - s.from[1]) * u; this.pose = u < .55 ? 'hop' : ''; A.base = h * u + .13 * 4 * u * (1 - u); if (u > .35) this.sitting = true;
    if (u >= 1) { A.base = h; A.v.s -= 1.5; A.v.hy -= .5; this.pose = ''; end(); }
  }
  stand(dt, end) {
    if (this.seat.kind === '침대') { this.swap(this.seat.approach, 'stand', 0, {}); this.seat = null; end(); return; }
    const S = this.seat, s = this.step, A = this.A; if (!s.t) { s.t = 0; s.b = A.base || 0; s.from = [this.x, this.y]; } s.t += dt; if (s.t < .25) { this.pose = 'crouch'; return; }
    const u = clamp((s.t - .25) / .34, 0, 1); this.x = s.from[0] + (S.approach[0] - s.from[0]) * u; this.y = s.from[1] + (S.approach[1] - s.from[1]) * u; this.pose = u < .6 ? 'hop' : ''; A.base = s.b * (1 - u) + .1 * 4 * u * (1 - u); if (u > .3) this.sitting = false;
    if (u >= 1) { A.base = 0; A.v.s -= 1.6; this.pose = ''; this.seat = null; end(); }
  }
  /* 문 차례: 한 번에 한 명. 앞사람이 다 지나고 0.4초 뒤에 다음 사람이 간다. 기다리는 동안은 나오는 길을 비워 문 옆에 선다 */
  doorWait(p, d) {
    const HE = this.HE, D = HE.doors[p.door], N = D.d, ex = HE.zoneAt(this.x, this.y) === N.owner; if (d > 62) return false;
    const rk = HE.doorRank(this, p.door, ex), free = !D.holder || D.holder === this; if (free && !rk && this.T >= (D.gap || 0)) { if (d >= 7) return false; return !HE.doorAsk(this, p.door, ex); }
    const f = ex ? N.outside : N.inside, nx = p.x - f[0], ny = p.y - f[1], L = hypot(nx, ny) || 1, ux = nx / L, uy = ny / L, ok = (x, y) => HE.MASK.person[HE.key(x, y)];
    this.face = atan2(p.x - ux * 18 - this.x, p.y - uy * 18 - this.y); if (this.spot) return true;
    let best = null, bs = 1e9; for (const a of [34, -34, 62, -62, 90, -90]) for (const b of [0, 14, 30]) { const x = p.x + ux * b + (abs(ux) > .5 ? 0 : a), y = p.y + uy * b + (abs(ux) > .5 ? a : 0); if (!ok(x, y)) continue; let see = true; for (let q = .1; q < 1 && see; q += .1) see = ok(this.x + (x - this.x) * q, this.y + (y - this.y) * q) && ok(p.x + (x - p.x) * q, p.y + (y - p.y) * q); if (!see || this.all.some(o => o !== this && hypot((o.spot || [o.x, o.y])[0] - x, (o.spot || [o.x, o.y])[1] - y) < 29)) continue; const c = hypot(x - this.x, y - this.y) + abs(a) * .6; if (c < bs) { bs = c; best = [x, y]; } }
    if (best) { this.spot = best; return true; } return d < 24 * max(1, rk) + 6;
  }
  tick(dt, all) {
    if (this.sitting && !this.step && !this.plan.length && !this.pose && !(this.fade > 0)) { this.lag = (this.lag || 0) + dt; if (this.lag < 1 / 30 - .002) return; dt = this.lag; } else if (this.lag) dt += this.lag; this.lag = 0;   // 자리에 앉은 이는 초당 30번만 셈한다
    this.all = all; this.T = (this.T || 0) + dt; if (this.fade > 0) this.fade -= dt; this.next(dt); const HE = this.HE, A = this.A, M = A.mind, vmax = M.walk * (this.box ? .74 : 1) * (this.low ? .62 : 1) * (this.mood === 's' ? .82 : this.mood === 'j' ? 1.14 : 1);
    if (this.path.length && !this.hold && !this.sitting) { const m = this.mark ||= { x: this.x, y: this.y, t: this.T }; if (hypot(m.x - this.x, m.y - this.y) > 8) { m.x = this.x; m.y = this.y; m.t = this.T; } else if (this.T - m.t > 2.5) { this.slip = this.T + 1.6; this.mark = null; } } else this.mark = null;   // 서로 밀며 꼼짝 못 하면 잠깐 스쳐 지나가게 한다
    const slip = this.slip > this.T; let ux = 0, uy = 0, look = 0; this.hold = false; const ovx = this.vx, ovy = this.vy;
    if (this.path.length && !this.sitting) {
      let p = this.path[0], dx = p.x - this.x, dy = p.y - this.y, d = hypot(dx, dy), stop = false;
      let spot = null, dr = null, dd = d; for (let i = 0; i < 4 && this.path[i]; i++) { const w = this.path[i]; if (i) dd += hypot(w.x - this.path[i - 1].x, w.y - this.path[i - 1].y); if (w.door) { if (w.side === 'near') dr = w; break; } }
      if (dr) { stop = this.doorWait(dr, dd); if (stop) { spot = this.spot; if (spot) { dx = spot[0] - this.x; dy = spot[1] - this.y; d = hypot(dx, dy); } } else this.spot = null; this.hold = stop; } else this.spot = null;
      if (!stop && !slip && (this.yieldT || 0) < 4 && all.some(o => { if (o === this || o.sitting || o.path.length || hypot(o.vx, o.vy) > 6) return false; const rx = o.x - this.x, ry = o.y - this.y, D = hypot(rx, ry), al = (rx * dx + ry * dy) / (d || 1), sd = (rx * dy - ry * dx) / (d || 1); if (D > 34 || al < 6 || al > d + 14 || abs(sd) > 19) return false; const F = (x, y) => HE.MASK.person[HE.key(x, y)], nx = -dy / (d || 1), ny = dx / (d || 1); return ![24, -24].some(q => F(o.x + nx * q, o.y + ny * q)); })) { stop = true; this.yieldT = (this.yieldT || 0) + dt; } else if (!stop && this.yieldT) this.yieldT = max(0, this.yieldT - dt * .3);   // 좁은 데서 멈춰 선 이를 뚫고 지나지 않고 잠깐 기다린다
      const q = this.path[1], see = !stop && q && [4, 8, 12, 16].every(k => { const L = hypot(q.x - this.x, q.y - this.y) || 1, u = min(1, k / L); return HE.MASK.person[HE.key(this.x + (q.x - this.x) * u, this.y + (q.y - this.y) * u)]; });   // 모퉁이는 다음 길이 트였을 때만 미리 돈다
      if (!stop && d < (see ? 6 : 1.2)) { if (p.door && p.side === 'far') { HE.doorDone(this, p.door); HE.doors[p.door].gap = this.T + .4; } this.path.shift(); p = this.path[0]; if (p) { dx = p.x - this.x; dy = p.y - this.y; d = hypot(dx, dy); } else { this.vx *= .3; this.vy *= .3; } }
      if (p) {
        let rest = d; if (!stop) for (let i = 1; i < this.path.length; i++) rest += hypot(this.path[i].x - this.path[i - 1].x, this.path[i].y - this.path[i - 1].y);
        const wy = atan2(dx, dy), off = abs(wrapA(wy - this.yaw)); const idle = stop && (!spot || d < 3); this.want = idle ? this.face : wy; let v = idle ? 0 : min(vmax, sqrt(2 * 95 * max(0, rest - .4)) + 2) * max(.12, cos(min(1.45, off)));   // 돌아선 만큼만 나아가고, 남은 거리에 맞춰 미리 줄인다
        ux = dx / (d || 1) * v; uy = dy / (d || 1) * v;
        for (const o of all) if (o !== this && !slip && !(o.slip > this.T) && !(o.hold && !o.spot && !this.hold)) {   // 문 차례를 기다리는 이는 길을 막지 않음. 비켜 가기: 곧 부딪힐 사이면 저마다 오른쪽으로, 자리가 없으면 한쪽이 기다린다
          const rx = o.x - this.x, ry = o.y - this.y, D = hypot(rx, ry); if (D > 90) continue; const wx = ux - o.vx, wyv = uy - o.vy, w2 = wx * wx + wyv * wyv || 1, tc = clamp((rx * wx + ry * wyv) / w2, 0, 1.8), mx = rx - wx * tc, my = ry - wyv * tc, md = hypot(mx, my), ahead = (rx * dx + ry * dy) > 0;
          if (D < 70 && ahead) { look = clamp(wrapA(atan2(rx, ry) - this.yaw), -.8, .8); const T = performance.now() / 1000; if (!(T - (this.greet[o.id] || -99) < 25) && D < 60 && !this.D.busy() && !this.box && !this.low) { this.greet[o.id] = T; this.D.play(M.greet); } }
          if (md < 31 && ahead && D > 1) { const nx = -dy / d, ny = dx / d, side = abs(mx * nx + my * ny) > 5 ? -sign(mx * nx + my * ny) : 1, k = (31 - md) / 31 * vmax * 1.25, ok = q => HE.MASK.person[HE.key(this.x + nx * q * 9, this.y + ny * q * 9)]; const sd = ok(side) ? side : hypot(o.vx, o.vy) < 4 && ok(-side) ? -side : 0; ux += nx * sd * k; uy += ny * sd * k; if (!sd || D < 34) { const yl = !sd ? (this.id > o.id ? .45 : .8) : .8; ux *= yl; uy *= yl; } this.stats.dodge = (this.stats.dodge || 0) + 1; }
        }
      }
    }
    const amax = 150 * (this.box ? .7 : 1), ex = ux - this.vx, ey = uy - this.vy, el = hypot(ex, ey), k = min(1, amax * dt / (el || 1)); this.vx += ex * k; this.vy += ey * k;
    let nx = this.x + this.vx * dt, ny = this.y + this.vy * dt; const F = (x, y) => HE.MASK.person[HE.key(x, y)];
    if (!this.sitting && !this.step?.sit && !this.step?.stand && F(this.x, this.y) && !F(nx, ny)) { if (F(nx, this.y)) { ny = this.y; this.vy = 0; } else if (F(this.x, ny)) { nx = this.x; this.vx = 0; } else { nx = this.x; ny = this.y; this.vx = this.vy = 0; } }
    if (!this.sitting && !this.step?.sit && !this.step?.stand) for (const o of all) if (o !== this && !slip && !(o.slip > this.T) && !o.sitting && o.hold === this.hold) { const dx = nx - o.x, dy = ny - o.y, D = hypot(dx, dy); this.stats.near = min(this.stats.near, D); const g = this.path.length ? 17 : 27;   // 서 있을 때는 몸 너비만큼 벌리고, 걷는 길은 막지 않음
      if (D < g && D > .01) { const q = min(g - D, (g > 17 ? 40 : 200) * dt) * .5; if (F(nx + dx / D * q, ny + dy / D * q)) { nx += dx / D * q; ny += dy / D * q; } } }
    this.x = nx; this.y = ny; const sp = hypot(this.vx, this.vy); if (this.path.length && sp < 2 && !this.hold) { this.stuckT += dt; if (this.stuckT > 3) { const g = this.path[this.path.length - 1]; HE.doorDrop(this); this.walkTo([g.x, g.y]); } } else this.stuckT = 0;
    if (this.want != null) { const e = wrapA(this.want - this.yaw), a = clamp(e * 60 - (this.yv || 0) * 14, -90, 90); this.yv = clamp((this.yv || 0) + a * dt, -6.5, 6.5); this.yaw = wrapA(this.yaw + this.yv * dt); }
    A.x = this.x; A.y = this.y; A.ax += ((this.vx - ovx) / dt - A.ax) * min(1, dt * 12); A.ay += ((this.vy - ovy) / dt - A.ay) * min(1, dt * 12); A.vx = this.vx; A.vy = this.vy; A.yaw = this.yaw; A.yawV = this.yv || 0;
    this.D.tick(dt, { walk: sp > 6 || this.path.length > 0, sit: this.sitting, box: this.box, low: this.low, mood: this.mood, look });
    if (this.pose === 'crouch') { A.T.s = .82; A.T.hrx = .3; A.T.lz = A.T.rz = -.1; } if (this.pose === 'hop') { A.T.s = 1.08; A.T.ly = A.T.ry = .42; }
    A.step(dt);
  }
}
