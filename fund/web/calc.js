// engine/model.py의 dcf·irr·price_for를 그대로 옮긴 것. 상수는 index.json의 P에서 받는다. tests/parity.py가 파이썬 값과 맞는지 확인한다.
const Calc = {
  P: null,
  dcf(rev, gs, ms, conv, pay0, r) {
    const P = this.P, gT = P.gT, g5 = gs[4]; let pv = 0, ni = 0;
    for (let h = 0; h < 10; h++) {
      const g = h < 5 ? gs[h] : g5 + (gT - g5) * (h - 4) / 5;
      rev *= 1 + g; ni = rev * ms[h] * conv;
      const ss = 1 - Math.max(0, Math.min(.9, g / P.roeG)), w = Math.min(1, (h + 1) / P.fadeY);
      pv += ni * (pay0 * (1 - w) + ss * w) / Math.pow(1 + r, h + .5);
    }
    return pv + ni * (1 + gT) * (1 - gT / P.roeT) / (r - gT) / Math.pow(1 + r, 9.5);
  },
  irr(p, mc) {
    let lo = this.P.gT + .001, hi = .8;
    for (let i = 0; i < 36; i++) { const x = (lo + hi) / 2; if (this.dcf(p.rev, p.gs, p.ms, p.conv, p.pay0, x) > mc) lo = x; else hi = x; }
    return lo;
  },
  // 성장률(해마다 +dg), 이익률(+dm)을 바꾼 가정
  shift(p, dg, dm) { return { ...p, gs: p.gs.map(x => x + dg), ms: p.ms.map(x => Math.max(.001, x + dm)) }; },
  value(p, r) { return this.dcf(p.rev, p.gs, p.ms, p.conv, p.pay0, r); }
};
if (typeof module !== 'undefined') module.exports = Calc;
