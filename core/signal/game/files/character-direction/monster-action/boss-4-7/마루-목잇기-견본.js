// 마루의 목 잇기 견본. 게임 파일이 아니라 디자인팀이 v0.6.1에서 시험한 조각입니다.
// 보스를 만든 뒤 neck(__g, __g.boss, THREE)로 불러 봅니다. 마음에 들면 자리 값만 s7boss.js의 spot()과 lay()에 옮기면 됩니다.
export function neck(g, B, THREE) {
  const HIGH = 1.75;   // 평소에 머리를 드는 높이(지금은 .55)
  const CUT = 0.1;     // 머리 모형에서 목 잘린 면의 앞뒤 자리
  // 목에 가까운 마디 셋: [앞뒤, 위아래, 옆]
  const NECK = [[0.1, -0.25, 0], [-0.75, -0.8, 0.25], [-1.85, -0.75, 0.7]];
  const fight = () => g.G.mode === 'fight';
  const front = () => new THREE.Vector3(Math.sin(B.yaw), 0, Math.cos(B.yaw));

  B.alt = HIGH;
  const calm = B.calmDown.bind(B);
  B.calmDown = () => { calm(); B.alt = HIGH; };

  const spot = B.spot.bind(B);
  B.spot = (i, out) => {
    spot(i, out);
    if (!fight()) return out;
    const f = front(), side = new THREE.Vector3(f.z, 0, -f.x), t = g.G.t;
    if (i < 3) {
      const [back, up, w] = NECK[i];
      return out.copy(B.pos).addScaledVector(f, back + CUT).addScaledVector(side, w).setY(Math.max(0.75, B.y + up));
    }
    const k = i - 2;
    return out.copy(B.pos).addScaledVector(f, -1.85 - k * 0.95)
      .addScaledVector(side, 0.7 + Math.sin(k * 0.8 + t * 1.5) * 1.3)
      .setY(Math.max(0.75, B.y - 0.7 + Math.sin(k * 0.7 + t) * 0.7 + k * 0.18));
  };

  // 첫 마디는 잘린 면 바로 아래에 세워 붙인다
  const lay = B.lay.bind(B);
  B.lay = (now, dt) => {
    lay(now, dt);
    if (!fight()) return;
    const first = B.seg[0].g;
    first.rotation.set(-1.15, B.yaw, 0);
    first.position.copy(B.pos).addScaledVector(front(), CUT - 0.12).setY(B.y - 0.12);
  };
}
