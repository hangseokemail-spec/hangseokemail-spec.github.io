/* 집 도면에서 빠져 있던 가구 바닥을 더한다: 소파 앉는 자리와 긴 자리, 바구니. 그림에서 잰 자리다. 상황실에 이을 때 house.json으로 옮긴다 */
export const LOW = ['소파 앉는 자리', '소파 긴 자리', '조리대 뒤 여유', '침대 이불'];   // 걸어 들어갈 수 없지만 앉은 몸을 가리지는 않는 것
export function fixHouse(h) {
  const m = structuredClone(h), H = m.blockOwnerHeight; if (m.block.some(b => b[0] === '바구니')) return m;
  m.block.push(['소파 앉는 자리', 480, 544, 610, 571], ['소파 긴 자리', 480, 571, 517, 642], ['바구니', 614, 546, 640, 564], ['조리대 뒤 여유', 412, 380, 564, 396]); H['조리대 뒤 여유'] = ['lounge', 0]; H['소파 앉는 자리'] = ['lounge', 10]; H['소파 긴 자리'] = ['lounge', 10]; H['바구니'] = ['lounge', 20]; H['소파 등받이'] = ['lounge', 35];
  H['침대 이불'] = ['waitroom', 10]; for (const x of [830, 880, 930, 980]) m.block.push(['침대 이불', x - 19, 392, x + 19, 446]);
  for (const s of m.seats) { if (s.kind === '침대') s.approach = [s.foot[0], 462]; if (/^waitroom[5-8]$/.test(s.id)) s.lift = (s.lift || 0) - 15; if (/^lounge[1-4]$/.test(s.id)) { s.approach = [Math.max(s.foot[0], 533), 583]; s.lift = (s.lift || 0) + 7; } if (/^lounge[56]$/.test(s.id)) s.approach = [529, s.foot[1]]; } return m;
}
