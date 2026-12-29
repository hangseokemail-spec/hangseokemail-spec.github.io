/* 그림에서 뽑은 3D 몸(glb)을 끼우는 곳. 움직임 셈(actor.js)과 행동(mind.js)은 그대로 쓰고, 셈한 뼈를 glb의 뼈로 옮긴다.
   glb의 뼈: hip > body > head > earL/R, body > armL/R > (foreL/R >) handL/R, hip > legL/R > (footL/R), hip > tail0~3. 괄호는 있으면 쓰고 없으면 넘어간다.
   mat(mesh)는 그 몸의 물감을 만드는 함수(없으면 glb의 것을 그대로) */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), S2 = ['R', 'L'];

export async function glbBody(url, { name, mat, hand } = {}) {
  const g = await new GLTFLoader().loadAsync(url), at = {}; g.scene.updateMatrixWorld(true); let mesh; g.scene.traverse(o => { if (o.isBone) at[o.name] = o.getWorldPosition(V()); if (o.isSkinnedMesh) mesh = o; });
  if (mat) mesh.material = mat(mesh);
  const z0 = at.hip.z, p = (n, y) => { const v = at[n]; return [v.x, y ?? v.y, v.z - z0]; }, mid = (a, b) => at[a].clone().add(at[b]).multiplyScalar(.5).sub(V(0, 0, z0)).toArray();
  const joint = { hips: p('hip'), chest: p('body'), head: p('head'), ear: p('earR'), ua: p('armR'), fa: at.foreR ? p('foreR') : mid('armR', 'handR'), ha: p('handR'), th: p('legR'), ft: at.footR ? p('footR') : p('legR', .035), t0: p('tail0'), t1: p('tail1'), t2: p('tail2') };
  return { name, joint, hand: hand || [joint.ha[0] - .05, joint.ha[1] - .05, .03], bones: [], reach: .07, model: { scene: g.scene, z0 } };
}
/* 몸 하나에 입히기. 돌려주는 함수를 걸음마다 부르면 셈한 뼈(b)가 glb로 옮겨 간다 */
export function dress(A) {
  const { scene, z0 } = A.B.model, o = clone(scene), m = {}, at = {}; o.traverse(q => { if (q.isBone) { m[q.name] = q; at[q.name] = q.position.clone(); } if (q.isMesh) q.frustumCulled = false; });
  o.position.z = -z0; A.sq.add(o); const b = A.bone, d = V(), v = V(), iq = new THREE.Quaternion(), up = {};
  for (const s of S2) up[s] = m['fore' + s] ? { a: at['fore' + s].clone().normalize(), h: at['hand' + s].clone().normalize() } : { a: at['hand' + s].clone().normalize(), l: at['hand' + s].length() };
  return () => {
    const H = b.hips; m.hip.position.copy(H.position); m.hip.position.z += z0; m.hip.quaternion.copy(H.quaternion); iq.copy(H.quaternion).invert();
    for (const [k, n] of [['body', 'chest'], ['head', 'head'], ['earL', 'earL'], ['earR', 'earR'], ['tail0', 't0'], ['tail1', 't1'], ['tail2', 't2']]) m[k].quaternion.copy(b[n].quaternion);
    m.body.scale.copy(b.chest.scale); if (m.tail3) m.tail3.quaternion.copy(b.t2.quaternion).slerp(m.tail2.quaternion, .5);
    for (const s of S2) {
      const ua = b['ua' + s].position, ha = b['ha' + s].position, arm = m['arm' + s], hd = m['hand' + s], q = up[s];
      if (q.h) { const el = b['fa' + s].position, fo = m['fore' + s]; d.copy(el).sub(ua); arm.quaternion.setFromUnitVectors(q.a, v.copy(d).normalize()); fo.position.copy(q.a).multiplyScalar(d.length()); d.copy(ha).sub(el).applyQuaternion(arm.quaternion.clone().invert()); fo.quaternion.setFromUnitVectors(q.h, v.copy(d).normalize()); hd.position.copy(q.h).multiplyScalar(d.length()); }
      else { d.copy(ha).sub(ua); arm.quaternion.setFromUnitVectors(q.a, v.copy(d).normalize()); hd.position.copy(q.a).multiplyScalar(d.length()); }
      const th = b['th' + s], L = m['leg' + s]; L.position.copy(th.position).sub(H.position).applyQuaternion(iq); L.quaternion.copy(iq).multiply(th.quaternion); L.scale.copy(th.scale);
      if (m['foot' + s]) m['foot' + s].quaternion.copy(th.quaternion).invert().multiply(b['ft' + s].quaternion);   // 발목이 있으면 발바닥은 땅과 나란히
    }
  };
}
