#!/usr/bin/env node
// 석코노미 원문 링크 잠금(12/13 석스님 "원문 링크는 비번 친 사람만, 한 번 넣으면 그 기기에서는 자연스럽게").
// 호 원고의 tabs[].refs[].url을 모아 {번호: 주소}를 AES-GCM으로 잠그고(키 = 비밀번호 PBKDF2-SHA256 20만 번), refs에서는 url을 지운다.
// 화면(seokonomy/v3.js)은 refs_enc를 비밀번호로 풀어 연다. 비밀번호는 환경 변수로만 받는다 — 파일·저장소·로그 어디에도 쓰지 않는다.
// 쓰기: SEOKS_REF_PW=… node core/seokonomy/tools/refs_lock.mjs <호.json> [<같은 내용 사본.json> …]
//   한 호 안에서 번호는 탭마다 따로 매겨도 된다 — 화면은 '탭id:번호'로 찾는다(refs_enc 안 키도 같음).
import fs from 'node:fs';
import {webcrypto as C} from 'node:crypto';

const pw = process.env.SEOKS_REF_PW;
if (!pw) { console.error('SEOKS_REF_PW 환경 변수가 없다(비밀번호는 파일에 쓰지 않는다)'); process.exit(2); }
const files = process.argv.slice(2);
if (!files.length) { console.error('호 원고 경로가 필요하다'); process.exit(2); }
const b64 = u => Buffer.from(u).toString('base64');

const doc = JSON.parse(fs.readFileSync(files[0], 'utf8'));
const map = {};
for (const t of doc.tabs || []) for (const r of t.refs || []) {
  if (r.url) map[`${t.id}:${r.n}`] = r.url;
}
// 이미 잠긴 것이 있으면 풀어서 합친다(같은 비밀번호)
async function key(salt) {
  const base = await C.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
  return C.subtle.deriveKey({name: 'PBKDF2', salt, iterations: 200000, hash: 'SHA-256'}, base, {name: 'AES-GCM', length: 256}, false, ['encrypt', 'decrypt']);
}
let old = {};
if (doc.refs_enc && doc.refs_enc.ct) {
  try {
    const k = await key(Buffer.from(doc.refs_enc.salt, 'base64'));
    const pt = await C.subtle.decrypt({name: 'AES-GCM', iv: Buffer.from(doc.refs_enc.iv, 'base64')}, k, Buffer.from(doc.refs_enc.ct, 'base64'));
    old = JSON.parse(new TextDecoder().decode(pt));
  } catch (e) { console.error('이전 잠금을 못 풂 — 비밀번호가 다르면 새로 잠근다'); }
}
const all = {...old, ...map};
// 소금은 모든 호가 같다 — 한 기기에 한 번 넣은 비밀번호(로 만든 키)가 다음 호에도 그대로 열리게. 소금은 비밀이 아니다.
const salt = new TextEncoder().encode('seokonomy-refs-salt-v1'), iv = C.getRandomValues(new Uint8Array(12));
const k = await key(salt);
const ct = new Uint8Array(await C.subtle.encrypt({name: 'AES-GCM', iv}, k, new TextEncoder().encode(JSON.stringify(all))));
const enc = {v: 1, kdf: 'PBKDF2-SHA256-200000', salt: b64(salt), iv: b64(iv), ct: b64(ct), n: Object.keys(all).length};
for (const f of files) {
  const d = JSON.parse(fs.readFileSync(f, 'utf8'));
  for (const t of d.tabs || []) for (const r of t.refs || []) { r.has = !!all[`${t.id}:${r.n}`]; delete r.url; }
  d.refs_enc = enc;
  fs.writeFileSync(f, JSON.stringify(d, null, 1) + '\n');
}
console.log(`원문 링크 ${enc.n}개 잠금 → ${files.join(', ')}`);
