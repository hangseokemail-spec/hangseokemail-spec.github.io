#!/usr/bin/env node
// 석코노미 원문 링크 잠금(12/13 석스님 "원문 링크는 비번 친 사람만, 한 번 넣으면 그 기기에서는 자연스럽게").
// v2(공개 열쇠): 호 원고의 tabs[].refs[].url을 모아 {'탭id:번호': 주소}를 잠근다 — 일회용 X25519 열쇠 × 공개 열쇠(core/seokonomy/refs_pub.json)
//   → SHA-256 → AES-GCM. 공개 열쇠만 있으면 잠글 수 있어 서버·예약이 비밀번호 없이 매주 자동으로 잠근다. 푸는 쪽(seokonomy/v3.js)은
//   비밀번호 → PBKDF2-SHA256 20만 번(고정 소금) 32바이트 = X25519 비밀 열쇠. 비밀번호는 어디에도 쓰지 않는다.
// 쓰기: node core/seokonomy/tools/refs_lock.mjs <호.json> [<같은 내용 사본.json> …]
//   이미 잠긴 주소(refs_enc)가 있고 주소 없는 refs가 남으면, SEOKS_REF_PW(환경 변수)가 있을 때만 옛 잠금을 풀어 합친다 — 없으면 멈춘다(링크를 잃지 않게).
// 공개 열쇠를 처음 만들 때만: SEOKS_REF_PW=… node refs_lock.mjs --make-pub
import fs from 'node:fs';
import path from 'node:path';
import crypto, {webcrypto as C} from 'node:crypto';
import {fileURLToPath} from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const PUBF = path.join(ROOT, 'core', 'seokonomy', 'refs_pub.json');
const SALT = 'seokonomy-refs-salt-v1';
const P8 = Buffer.from('302e020100300506032b656e04220420', 'hex');
const b64 = u => Buffer.from(u).toString('base64');
const pw = process.env.SEOKS_REF_PW || '';

async function seedFrom(p) {
  const base = await C.subtle.importKey('raw', new TextEncoder().encode(p), 'PBKDF2', false, ['deriveBits']);
  return new Uint8Array(await C.subtle.deriveBits({name: 'PBKDF2', salt: new TextEncoder().encode(SALT), iterations: 200000, hash: 'SHA-256'}, base, 256));
}
function pubFromSeed(seed) {
  const priv = crypto.createPrivateKey({key: Buffer.concat([P8, Buffer.from(seed)]), format: 'der', type: 'pkcs8'});
  return crypto.createPublicKey(priv).export({format: 'der', type: 'spki'}).subarray(-32);
}
async function aes(raw, use) { return C.subtle.importKey('raw', raw, {name: 'AES-GCM'}, false, [use]); }

async function openOld(enc, seed) {
  let key;
  if ((enc.v || 1) < 2) key = await aes(seed, 'decrypt');
  else {
    const priv = await C.subtle.importKey('pkcs8', Buffer.concat([P8, Buffer.from(seed)]), {name: 'X25519'}, false, ['deriveBits']);
    const pub = await C.subtle.importKey('raw', Buffer.from(enc.epk, 'base64'), {name: 'X25519'}, false, []);
    key = await aes(await C.subtle.digest('SHA-256', await C.subtle.deriveBits({name: 'X25519', public: pub}, priv, 256)), 'decrypt');
  }
  const pt = await C.subtle.decrypt({name: 'AES-GCM', iv: Buffer.from(enc.iv, 'base64')}, key, Buffer.from(enc.ct, 'base64'));
  return JSON.parse(new TextDecoder().decode(pt));
}

async function lock(map, pubB64) {
  const pub = await C.subtle.importKey('raw', Buffer.from(pubB64, 'base64'), {name: 'X25519'}, false, []);
  const eph = await C.subtle.generateKey({name: 'X25519'}, true, ['deriveBits']);
  const key = await aes(await C.subtle.digest('SHA-256', await C.subtle.deriveBits({name: 'X25519', public: pub}, eph.privateKey, 256)), 'encrypt');
  const iv = C.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await C.subtle.encrypt({name: 'AES-GCM', iv}, key, new TextEncoder().encode(JSON.stringify(map))));
  return {v: 2, alg: 'X25519-SHA256-AESGCM', kdf: 'PBKDF2-SHA256-200000', salt: b64(new TextEncoder().encode(SALT)),
          epk: b64(new Uint8Array(await C.subtle.exportKey('raw', eph.publicKey))), iv: b64(iv), ct: b64(ct), n: Object.keys(map).length};
}

const args = process.argv.slice(2);
if (args[0] === '--make-pub') {
  if (!pw) { console.error('SEOKS_REF_PW 환경 변수가 필요하다(공개 열쇠를 처음 만들 때만)'); process.exit(2); }
  const pub = pubFromSeed(await seedFrom(pw));
  fs.writeFileSync(PUBF, JSON.stringify({_설명: '석코노미 원문 링크를 잠그는 공개 열쇠(X25519). 이것으로는 잠그기만 할 수 있고, 푸는 것은 석스님 비밀번호뿐. refs_lock.mjs', x25519: b64(pub)}, null, 1) + '\n');
  console.log('공개 열쇠를 썼다 →', path.relative(ROOT, PUBF));
  process.exit(0);
}
if (!args.length) { console.error('호 원고 경로가 필요하다'); process.exit(2); }
const pubB64 = JSON.parse(fs.readFileSync(PUBF, 'utf8')).x25519;
const doc = JSON.parse(fs.readFileSync(args[0], 'utf8'));
const map = {};
let need = 0;
for (const t of doc.tabs || []) for (const r of t.refs || []) {
  if (r.url) map[`${t.id}:${r.n}`] = r.url;
  else if (r.has) need++;
}
if (doc.refs_enc && doc.refs_enc.ct && !Object.keys(map).length) { console.log('새 주소 없음 — 잠금 그대로'); process.exit(0); }
if (doc.refs_enc && doc.refs_enc.ct && need) {
  if (!pw) { console.error(`이미 잠긴 주소 ${need}개가 있는데 비밀번호가 없어 합칠 수 없다 — 이 호는 다시 잠그지 않는다`); process.exit(3); }
  try { Object.assign(map, {...(await openOld(doc.refs_enc, await seedFrom(pw))), ...map}); }
  catch (e) { console.error('옛 잠금을 못 풂 — 비밀번호가 다르다'); process.exit(3); }
}
const enc = await lock(map, pubB64);
for (const f of args) {
  const d = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const t of d.tabs || []) for (const r of t.refs || []) { r.has = !!map[`${t.id}:${r.n}`]; delete r.url; }
  d.refs_enc = enc;
  fs.writeFileSync(f, JSON.stringify(d, null, 1) + '\n');
}
console.log(`원문 링크 ${enc.n}개 잠금(공개 열쇠) → ${args.join(', ')}`);
