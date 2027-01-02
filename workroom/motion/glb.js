/* 그림에서 뽑은 3D 몸(glb)을 끼우는 곳. 움직임 셈(actor.js)과 행동(mind.js)은 그대로 쓰고, 셈한 뼈를 glb의 뼈로 옮긴다.
   glb의 뼈: hip > body > head > earL/R, body > armL/R > (foreL/R >) handL/R, hip > legL/R > (footL/R), hip > tail0~3. 괄호는 있으면 쓰고 없으면 넘어간다.
   mat(mesh)는 그 몸의 물감을 만드는 함수(없으면 glb의 것을 그대로) */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), S2 = ['R', 'L'], UP = V(0, 1, 0), w4 = new THREE.Quaternion();

export async function glbBody(url, { name, mat, hand, wing, radius } = {}) {
  const g = await (url.startsWith('data:') ? new GLTFLoader().parseAsync(Uint8Array.from(atob(url.split(',')[1]), c => c.charCodeAt(0)).buffer, '') : new GLTFLoader().loadAsync(url)), at = {}; g.scene.updateMatrixWorld(true); let mesh; g.scene.traverse(o => { if (o.isBone) at[o.name] = o.getWorldPosition(V()); if (o.isSkinnedMesh) mesh = o; });
  /* 팔다리가 없는 몸(닷): 빠진 뼈는 자리만 잡아 두고 그리지 않는다. 구르는 뼈는 ball, 눈이 붙어 늘 앞을 보는 뼈는 face(없으면 몸 전체가 구름) */
  for (const [n, x, y, z] of [['body', 0, .02, 0], ['head', 0, .1, 0], ['earR', .1, .3, 0], ['armR', .22, .08, 0], ['handR', .3, -.04, .04], ['legR', .1, -.12, 0], ['tail0', 0, 0, -.1], ['tail1', 0, 0, -.16], ['tail2', 0, 0, -.22]]) at[n] ??= at.hip.clone().add(V(x, y, z));
  const z0 = at.hip.z, p = (n, y) => { const v = at[n]; return [v.x, y ?? v.y, v.z - z0]; }, mid = (a, b) => at[a].clone().add(at[b]).multiplyScalar(.5).sub(V(0, 0, z0)).toArray();
  const joint = { hips: p('hip'), chest: p('body'), head: p('head'), ear: p('earR'), ua: p('armR'), fa: at.foreR ? p('foreR') : mid('armR', 'handR'), ha: p('handR'), th: p('legR'), ft: at.footR ? p('footR') : p('legR', .035), t0: p('tail0'), t1: p('tail1'), t2: p('tail2') };
  return { name, joint, hand: hand || [joint.ha[0] - .05, joint.ha[1] - .05, .03], bones: [], reach: .07, turn: .49, radius: radius || at.hip.y, model: { scene: g.scene, z0, mat, wing } };
}
/* 몸 하나에 입히기. 돌려주는 함수를 걸음마다 부르면 셈한 뼈(b)가 glb로 옮겨 간다 */
export function dress(A) {
  const { scene, z0, mat, wing } = A.B.model, o = clone(scene), m = {}, at = {}; o.traverse(q => { if (q.isBone) { m[q.name] = q; at[q.name] = q.position.clone(); } if (q.isMesh) { q.frustumCulled = false; if (mat) A.mat = q.material = mat(q); } });   // 재질 하나가 얼굴 하나라 몸마다 따로
  o.position.z = -z0; A.sq.add(o); const b = A.bone, d = V(), v = V(), w = V(), iq = new THREE.Quaternion(), up = {};
  for (const s of S2) if (m['arm' + s]) up[s] = m['fore' + s] ? { a: at['fore' + s].clone().normalize(), h: at['hand' + s].clone().normalize() } : { a: at['hand' + s].clone().normalize(), l: at['hand' + s].length() };
  if (m.glasses) A.specs = { position: { y: 0 } };
  return () => {
    const H = b.hips; m.hip.position.copy(H.position); m.hip.position.z += z0; m.hip.quaternion.copy(H.quaternion); if (A.ballQ) { m.hip.position.y = Math.max(m.hip.position.y, A.B.radius); const yq = w4.setFromAxisAngle(UP, -A.root.rotation.y), ball = m.ball || m.hip; ball.quaternion.copy(yq).multiply(A.ballQ).multiply(yq.invert()); if (!m.ball) ball.quaternion.premultiply(H.quaternion); } iq.copy(H.quaternion).invert();
    for (const [k, n] of [['body', 'chest'], ['head', 'head'], ['earL', 'earL'], ['earR', 'earR'], ['tail0', 't0'], ['tail1', 't1'], ['tail2', 't2']]) m[k]?.quaternion.copy(b[n].quaternion);
    m.body?.scale.copy(b.chest.scale); if (m.tail3) m.tail3.quaternion.copy(b.t2.quaternion).slerp(m.tail2.quaternion, .5);
    if (m.glasses) { m.glasses.position.y = at.glasses.y + A.specs.position.y; m.glasses.scale.setScalar(A.p.lie > .6 ? .001 : 1); }   // 안경 밀어 올리기, 누우면 벗기
    for (const s of S2) { if (!up[s]) continue;
      const ua = b['ua' + s].position, ha = b['ha' + s].position, arm = m['arm' + s], hd = m['hand' + s], q = up[s];
      if (q.h) { const el = w.copy(b['fa' + s].position); if (wing) el.lerp(v.copy(ua).add(ha).multiplyScalar(.5), .7);   // 날개는 팔꿈치가 덜 굽음
        const fo = m['fore' + s]; d.copy(el).sub(ua); arm.quaternion.setFromUnitVectors(q.a, v.copy(d).normalize()); fo.position.copy(q.a).multiplyScalar(d.length()); d.copy(ha).sub(el).applyQuaternion(arm.quaternion.clone().invert()); fo.quaternion.setFromUnitVectors(q.h, v.copy(d).normalize()); hd.position.copy(q.h).multiplyScalar(d.length()); }
      else { d.copy(ha).sub(ua); arm.quaternion.setFromUnitVectors(q.a, v.copy(d).normalize()); hd.position.copy(q.a).multiplyScalar(d.length()); }
      const th = b['th' + s], L = m['leg' + s]; if (!L) continue; L.position.copy(th.position).sub(H.position).applyQuaternion(iq); L.quaternion.copy(iq).multiply(th.quaternion); L.scale.copy(th.scale);
      if (m['foot' + s]) m['foot' + s].quaternion.copy(th.quaternion).invert().multiply(b['ft' + s].quaternion);   // 발목이 있으면 발바닥은 땅과 나란히
    }
  };
}
/* 감정 값(actor.js의 p)을 얼굴 조각으로 바꾼다. 눈: open smile shut frown half, 입: smile big yawn sulk */
export function look(A, kind, open) {
  const p = A.p, e = kind === 'happy' ? 'smile' : kind === 'shut' ? 'shut' : kind === 'squint' ? 'frown' : open < .2 ? 'shut' : open < .62 ? 'half' : 'open';
  const m = A.expr === 'yawn' && p.mouth > .35 ? 'yawn' : p.mouth > .35 ? 'big' : p.smile < -.1 ? 'sulk' : 'smile', a = Math.abs(p.bang) + Math.abs(p.brow);
  A.mat.face({ e, m, b: [Math.min(1, Math.max(0, a * 3 - .6)), p.bang * .45, -p.brow * .01], l: [p.lx2 * .008, -p.ly2 * .008], c: Math.min(1, p.blush * .6) });
}
