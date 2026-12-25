// 로그인·가입과 계정별 암호화 저장소
// - 계정 정보에는 아이디 해시·솔트·검증값(PBKDF2)만 둔다. 비밀번호 원문은 어디에도 저장하지 않는다.
// - 마스터 계정: config/accounts.json (저장소에 커밋)
// - 가입 계정: 계정 저장소(구글 Apps Script 웹 앱, config/backend.json의 url)가 연결돼 있으면 거기에, 아니면 이 기기에 저장
// - 개인 데이터: 비밀번호에서 만든 AES-GCM 키로 암호화해 이 기기에 두고, 계정 저장소가 있으면 암호문을 올려 다른 기기와 맞춤
const enc = new TextEncoder(), dec = new TextDecoder();
const b64 = (u8) => { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export const PERSONAL = new Set(['ss.goal', 'ss.plans','ss.holdings', 'ss.snapshots', 'ss.bt', 'ss.btHistory', 'ss.planHistory', 'ss.priv', 'ss.finder', 'ss.qtyLog', 'ss.balanceDaily', 'ss.aiReport']);
const SESS = 'ss.sess', LOCAL_ACC = 'ss.accounts';
// 12/19 '이 기기 기억' 1년: 세션을 seoks.app /api/keep(HttpOnly 1년 쿠키, 서버 비밀로 잠근 암호문)에도 한 벌 — 공용 core/ui/keep.js
const KEEP_APP = 'stock-sess';
const seoksKeep = async () => window.SeoksKeep || (await import('/core/ui/keep.js?v=1').catch(() => 0), window.SeoksKeep);
const ITER = 310000;

let user = null;     // {h, name, role}
let aesKey = null;   // CryptoKey
let ver = null;      // 계정 저장소 인증용 검증값(세션 동안만)
let vault = null;    // {key: value, _at}
let guestMem = {};
let saveTimer = null, pushTimer = null;
let backendUrl;

async function sha256hex(s) { return [...new Uint8Array(await crypto.subtle.digest('SHA-256', enc.encode(s)))].map((b) => b.toString(16).padStart(2, '0')).join(''); }
/** 아이디는 대소문자·빈칸·전각 글자를 가리지 않는다(12/24 석스님 "대소문자 구분하지말자"). 만들 때부터 소문자라 이미 있는 계정도 그대로 */
const normId = (id) => String(id ?? '').normalize('NFKC').replace(/[\s\u200b-\u200d\ufeff]/g, '').toLowerCase();
const idHash = (id) => sha256hex(`ss-acct:${normId(id)}`);
// 비밀번호만 바꾸기(12/24 석스님 "창 하나로 모든 금융 앱 비번 통일"): 계정 저장소는 한 번 등록한 줄의 비밀번호를 못 바꾸므로
// 같은 아이디의 다음 줄(차례 1, 2 …)에 새 비밀번호로 등록하고, 옛 줄에는 '옮김' 표시(moved)만 남긴다. 아이디는 그대로다.
const genHash = (id, g) => (g ? sha256hex(`ss-acct:${normId(id)}#${g}`) : idHash(id));
const isMoved = (r) => !!(r?.ok && r.box?.moved);
const MOVED_MSG = '비밀번호가 바뀐 계정이에요. 비밀번호를 바꿀 때 넣은 아이디와 새 비밀번호로 로그인해 주세요.';
// config/accounts.json 표시: retired = 옛 비밀번호로 열리던 첫 줄을 닫음(새 차례 줄만 씀), alias = 같은 주인의 다른 아이디(자료가 있는 아이디를 이 아이디로만 풀리게 잠가 둠)
let movedAway = false, checkedAt = 0;
/** 이 기기의 로그인이 옛 비밀번호 것이라 풀렸는지(화면이 안내 글을 띄우게) */
export const wasMoved = () => movedAway;
/** 계정 저장소에 있는 이 아이디의 줄들 [{g, h, salt, iter}] — 차례대로, 빈 차례에서 멈춤 */
async function generations(id) {
  const one = async (g) => { const h = await genHash(id, g), s = await call('salt', { h }); if (s?.ok) return { g, h, salt: s.salt, iter: +s.iter }; if (s?.error === 'none') return null; throw new Error(s?.error || '응답 없음'); };
  const [g0, g1] = await Promise.all([one(0), one(1)]);
  const out = [g0, g1].filter(Boolean);
  for (let g = 2; g1 && g < 50; g++) { const x = await one(g); if (!x) break; out.push(x); }
  return out;
}
/** 옛 비밀번호로 열린 채 남은 로그인을 푼다 — 옛 자료를 다시 올리지 않게 user부터 비움 */
function dropMoved(h) {
  movedAway = true;
  clearTimeout(saveTimer); clearTimeout(pushTimer);
  user = null; aesKey = null; vault = null; ver = null;
  const same = (raw) => { try { return JSON.parse(raw).h === h; } catch { return false; } };
  for (const st of [sessionStorage, localStorage]) if (same(st.getItem(SESS))) st.removeItem(SESS);
  seoksKeep().then(async (K) => { if (K && same(await K.get(KEEP_APP))) K.del(KEEP_APP); }).catch(() => {});
}
async function cfg(path) { const r = await fetch(new URL(`../../config/${path}`, import.meta.url), { cache: 'no-cache' }); if (!r.ok) throw new Error(`${path}: ${r.status}`); return r.json(); }
async function masterAccounts() { try { return (await cfg('accounts.json')).accounts || []; } catch { return []; } }
function localAccounts() { try { return JSON.parse(localStorage.getItem(LOCAL_ACC) || '[]'); } catch { return []; } }
function saveLocalAccount(a) { const l = localAccounts().filter((x) => x.h !== a.h); l.push(a); localStorage.setItem(LOCAL_ACC, JSON.stringify(l)); }

// ---- 계정 저장소(Apps Script 웹 앱)
export async function backend() {
  if (backendUrl !== undefined) return backendUrl;
  const local = localStorage.getItem('ss.backendUrl'); // 마스터가 설정에서 넣은 주소(저장소 반영 전 시험용)
  try { backendUrl = local || (await cfg('backend.json')).url || null; } catch { backendUrl = local || null; }
  return backendUrl;
}
export function setBackendOverride(url) { if (url) localStorage.setItem('ss.backendUrl', url); else localStorage.removeItem('ss.backendUrl'); backendUrl = undefined; }
export async function pingBackend(url) {
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'text/plain;charset=utf-8' }, body: JSON.stringify({ action: 'ping' }), redirect: 'follow' });
  const j = await r.json(); return j?.ok && j.app === 'seoks-stock';
}
async function call(action, body = {}) {
  const url = await backend();
  if (!url) return null;
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'text/plain;charset=utf-8' }, body: JSON.stringify({ action, ...body }), redirect: 'follow' });
  if (!r.ok) throw new Error(`계정 저장소 오류 ${r.status}`);
  return r.json();
}

async function derive(id, pw, salt, iter) {
  const key = await crypto.subtle.importKey('raw', enc.encode(pw), 'PBKDF2', false, ['deriveBits']);
  const bits = new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: new Uint8Array([...unb64(salt), ...enc.encode(normId(id))]), iterations: iter }, key, 512));
  return { ver: b64(bits.slice(0, 32)), raw: bits.slice(32) };
}
async function importAes(raw) { return crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['encrypt', 'decrypt']); }
async function encryptObj(obj) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, aesKey, enc.encode(JSON.stringify(obj))));
  return { v: 1, iv: b64(iv), ct: b64(ct) };
}
async function decryptObj(box) { return JSON.parse(dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(box.iv) }, aesKey, unb64(box.ct)))); }
const vaultKey = () => `ss.vault.${user.h.slice(0, 16)}`;

async function openVault(remoteBox = null) {
  const raw = localStorage.getItem(vaultKey());
  vault = {};
  if (raw) { try { vault = await decryptObj(JSON.parse(raw)); } catch { vault = {}; throw new Error('저장된 데이터를 열지 못했어요(비밀번호가 바뀌었을 수 있어요).'); } }
  if (remoteBox) { // 다른 기기에서 더 최근에 고친 데이터면 그걸 씀
    try { const rv = await decryptObj(remoteBox); if ((rv._at || 0) > (vault._at || 0)) vault = rv; } catch { /* 무시 */ }
  }
  if (user.role === 'master') { // 예전(로그인 전) 평문 데이터를 옮기고 평문은 지움
    let moved = 0;
    for (const k of PERSONAL) {
      const old = localStorage.getItem(k);
      if (old == null) continue;
      if (vault[k] == null) { try { vault[k] = JSON.parse(old); moved++; } catch { /* 무시 */ } }
      localStorage.removeItem(k);
    }
    try { const s = JSON.parse(localStorage.getItem('ss.settings') || '{}'); if (s.apiKey) { vault['ss.priv'] = { ...(vault['ss.priv'] || {}), apiKey: s.apiKey, model: s.model }; delete s.apiKey; localStorage.setItem('ss.settings', JSON.stringify(s)); moved++; } } catch { /* 무시 */ }
    if (moved) vault._at = Date.now();
  }
  localStorage.setItem(vaultKey(), JSON.stringify(await encryptObj(vault)));
}
async function flush() {
  if (!user || !aesKey || !vault) return;
  const key = vaultKey(), h = user.h, v = ver, at = vault._at;   // 로그아웃이 바로 뒤따라도 저장되게 미리 잡아 둠(11/30)
  try {
    const box = await encryptObj(vault);
    localStorage.setItem(key, JSON.stringify(box));
    if (v && await backend()) { clearTimeout(pushTimer); pushTimer = setTimeout(() => push(h, v, box, at).catch((e) => console.warn('push', e)), 1500); }
  } catch (e) { console.warn('vault save', e); }
}
async function push(h, v, box, at) {
  if (Date.now() - checkedAt > 60000) { // 다른 기기에서 비밀번호를 바꿨으면 옛 줄에 덮어쓰지 않고 다시 로그인하게
    const r = await call('login', { h, ver: v }); checkedAt = Date.now();
    if (isMoved(r)) { if (user?.h === h) { dropMoved(h); location.reload(); } return; }
  }
  await call('push', { h, ver: v, box, at: new Date(at || Date.now()).toISOString() });
}
function startSession(acc, d, remember) {
  ver = d.ver;
  const sess = JSON.stringify({ h: acc.h, name: acc.name, role: acc.role, k: b64(d.raw), v: d.ver });
  sessionStorage.setItem(SESS, sess);
  if (remember) localStorage.setItem(SESS, sess); else localStorage.removeItem(SESS);
  seoksKeep().then((K) => K && (remember ? K.set(KEEP_APP, sess) : K.del(KEEP_APP)));
}

/** 주인의 아이디가 둘이면 어느 쪽을 넣어도 자료가 있는 아이디로(12/24) */
const aliasKey = async (id) => {
  const k = await crypto.subtle.importKey('raw', enc.encode(id), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt: enc.encode('ss-alias'), iterations: ITER }, k, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
};
async function realId(id) {
  id = normId(id);
  if (!id) return id;
  const h = await idHash(id), a = (await masterAccounts()).find((x) => x.h === h)?.alias;
  if (!a) return id;
  try { return dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(a.iv) }, await aliasKey(id), unb64(a.ct))); } catch { return id; }
}
/** 합친 아이디의 옛 줄에 길 안내를 남긴다 — 그 아이디로 로그인이 남아 있던 다른 기기도 다시 묻지 않고 이어지게.
 *  옛 줄의 열쇠로 잠그므로 그 줄에 로그인했던 기기만 풀 수 있다. 비밀번호가 다르면 조용히 건너뜀 */
async function leaveTrail(from, pw) {
  try {
    const sess = sessionStorage.getItem(SESS), last = (await generations(from)).pop();
    if (!sess || !last) return;
    const h = last.h, d = await derive(from, pw, last.salt, last.iter), r = await call('login', { h, ver: d.ver });
    if (!isMoved(r)) return;
    const k = await importAes(d.raw), iv = crypto.getRandomValues(new Uint8Array(12));
    if (r.box.to) { try { if (dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(r.box.to.iv) }, k, unb64(r.box.to.ct))) === sess) return; } catch { /* 새로 */ } }
    const to = { iv: b64(iv), ct: b64(new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, k, enc.encode(sess)))) };
    await call('push', { h, ver: d.ver, box: { moved: 1, to }, at: new Date().toISOString() });
  } catch { /* 다음 로그인 때 다시 */ }
}
/** 같은 비밀번호로 잠긴 서버 장부·레이더도 함께 연다 — 앱마다 다시 묻지 않게(12/24 석스님 "여러번 쓰게 하지 말고") */
async function openServer(pw) {
  try {
    if ((await (await fetch('/api/radar/me', { cache: 'no-store' })).json()).unlocked) return;
    await fetch('/api/radar/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw }) });
  } catch { /* 서버가 없으면 그 화면에서 */ }
}

/** 로그인 → {ok, error} */
export async function login(id, pw, remember = true) {
  const typed = normId(id), real = await realId(typed), clean = String(pw || '').normalize('NFKC').trim();
  let used = String(pw || ''), r = await loginOne(real, used, remember);
  if (!r.ok && r.bad && clean && clean !== used) { used = clean; r = await loginOne(real, used, remember); } // 앞뒤 빈칸·전각 숫자
  if (r.ok && r.user.role === 'master') await Promise.race([Promise.all([openServer(used), real !== typed && leaveTrail(typed, used)]), new Promise((f) => setTimeout(f, 6000))]);
  return r;
}
async function loginOne(id, pw, remember) {
  if (!id || !pw) return { ok: false, error: '아이디와 비밀번호를 입력해 주세요.' };
  const h = await idHash(id);
  const mAcc = (await masterAccounts()).find((a) => a.h === h);
  const bad = async () => { await new Promise((r) => setTimeout(r, 400)); return { ok: false, bad: true, error: '아이디나 비밀번호가 맞지 않아요.' }; };
  // 1) 마스터 → 2) 이 기기에 저장된 계정 → 3) 계정 저장소
  let acc = (mAcc && mAcc.salt ? mAcc : null) || localAccounts().find((a) => a.h === h);
  let remote = null;
  // 0) 비밀번호를 바꾼 적이 있는 아이디면 가장 새 줄부터(12/24). 못 물어보면 이 기기에 남은 기록으로
  const mRole = mAcc ? { role: 'master', name: mAcc.name } : { role: 'member', name: id };
  const enter = async (g, d, r) => {
    user = { h: g.h, name: mAcc ? mAcc.name : (r?.name || id), role: mRole.role };
    aesKey = await importAes(d.raw); checkedAt = r ? Date.now() : 0; movedAway = false;
    saveLocalAccount({ h: g.h, salt: g.salt, iter: g.iter, ver: d.ver, ...mRole });
    try { await openVault(r?.box || null); } catch (e) { return { ok: false, error: e.message }; }
    startSession(user, d, remember);
    return { ok: true, user };
  };
  let later = null;
  if (await backend()) { try { later = (await generations(id)).filter((g) => g.g > 0).reverse(); } catch { later = null; } }
  if (later) {
    for (const g of later) {
      const d = await derive(id, pw, g.salt, g.iter), r = await call('login', { h: g.h, ver: d.ver }).catch(() => null);
      if (r?.error === 'locked') return { ok: false, error: '비밀번호를 여러 번 틀려 15분 동안 잠겼어요.' };
      if (isMoved(r)) return { ok: false, error: MOVED_MSG };
      if (r?.ok && r.box) return enter(g, d, r); // 자료가 없는 줄은 바꾸다 끊긴 것이라 건너뜀
    }
  } else {
    for (let n = 9; n > 0; n--) {
      const h1 = await genHash(id, n), g = localAccounts().find((a) => a.h === h1);
      if (g) { const d = await derive(id, pw, g.salt, g.iter); if (d.ver === g.ver) return enter(g, d, null); }
    }
  }
  try {
    // 마스터 줄에 솔트·검증값이 없으면(remote) 비밀번호 검증은 계정 저장소에서만 — 공개 저장소에 검증값을 두지 않으려고(11/30)
    if (!acc && mAcc && await backend()) { const s = await call('salt', { h }); if (s?.ok) acc = { h, salt: s.salt, iter: +s.iter, role: 'master', name: mAcc.name, remoteOnly: true }; }
    if (!acc && await backend()) { const s = await call('salt', { h }); if (s?.ok) acc = { h, salt: s.salt, iter: +s.iter, role: 'member', name: id, remoteOnly: true }; }
  } catch (e) { return { ok: false, error: `계정 저장소에 연결하지 못했어요. ${e.message}` }; }
  if (!acc) return bad();
  if (mAcc) acc = { ...acc, role: 'master', name: mAcc.name };   // 마스터 줄이 있으면 이 기기에 남은 옛 기록(회원)보다 앞섬(12/01)
  const d = await derive(id, pw, acc.salt, acc.iter);
  if (acc.ver && d.ver !== acc.ver) return bad();
  try {
    if (await backend()) {
      remote = await call('login', { h, ver: d.ver });
      if (remote && !remote.ok && remote.error === 'none') { await call('register', { h, id, email: acc.email || '', name: acc.name || id, salt: acc.salt, iter: acc.iter, ver: d.ver }); remote = await call('login', { h, ver: d.ver }); }
      if (remote && !remote.ok) {
        if (remote.error === 'locked') return { ok: false, error: '비밀번호를 여러 번 틀려 15분 동안 잠겼어요.' };
        if (remote.error === 'wrong' || acc.remoteOnly) return bad();
      }
      if (isMoved(remote)) return { ok: false, error: MOVED_MSG };
    }
  } catch (e) { if (acc.remoteOnly) return { ok: false, error: `계정 저장소에 연결하지 못했어요. ${e.message}` }; remote = null; }
  if (mAcc?.retired) return { ok: false, error: MOVED_MSG }; // 닫은 옛 줄 — 새 차례 줄로만 들어감
  user = { h, name: acc.role === 'master' ? acc.name : (remote?.name || acc.name || id), role: acc.role === 'master' ? 'master' : 'member' };
  checkedAt = remote ? Date.now() : 0; movedAway = false;
  aesKey = await importAes(d.raw);
  if (acc.remoteOnly) saveLocalAccount({ h, salt: acc.salt, iter: acc.iter, ver: d.ver, name: user.name, role: user.role });
  try { await openVault(remote?.box || null); } catch (e) { return { ok: false, error: e.message }; }
  startSession(user, d, remember);
  return { ok: true, user };
}

/** 옛 줄에 '옮김' 표시 → 옛 비밀번호로는 더 열리지 않음. 실패하면 이 기기에 적어 두고 다음에 다시 */
const PEND = 'ss.oldmark';
async function markMoved(h, v) {
  const list = (() => { try { return JSON.parse(localStorage.getItem(PEND) || '[]'); } catch { return []; } })().filter((x) => x.h !== h);
  if (h) list.push({ h, v });
  const left = [];
  for (const x of list) {
    let ok = false;
    for (let i = 0; i < 2 && !ok; i++) {
      try { const r = await call('push', { h: x.h, ver: x.v, box: { moved: 1 }, at: new Date().toISOString() }); ok = !!r?.ok && isMoved(await call('login', { h: x.h, ver: x.v })); } catch { /* 다시 */ }
    }
    if (!ok) left.push(x);
  }
  if (left.length) localStorage.setItem(PEND, JSON.stringify(left)); else localStorage.removeItem(PEND);
  return !left.length;
}

/** 아이디는 그대로 두고 비밀번호만 바꾸기 → {ok, already, empty, oldOpen, need, error}
 *  옛 비밀번호를 묻지 않는다(12/24 19:58 석스님 "아이디 패스워드 치면 하나로 다 통일"). 이 기기에 로그인이 남아 있거나 cur가 맞으면
 *  자료까지 옮기고, 둘 다 없으면 새 비밀번호로 빈 자리(_fresh)만 만든다(empty) — 옛 자료는 그대로 두었다가,
 *  로그인이 남은 기기에서 이 함수를 한 번 더 부르면 그때 옮긴다. 자료는 비밀번호로 잠겨 있어 서버도 대신 못 연다.
 *  옮길 때는 새 비밀번호로 다시 받아 풀어 보고 똑같은지 확인한 뒤에만 옛 줄을 닫는다. */
export async function changePassword({ id, pw, cur }) {
  id = await realId(id); pw = String(pw || ''); cur = String(cur || '');
  if (!id) return { ok: false, need: 'id', error: '아이디를 넣어 주세요.' };
  if (!pw) return { ok: false, error: '새 비밀번호를 넣어 주세요.' };
  const seal = async (k, plain) => { const iv = crypto.getRandomValues(new Uint8Array(12)); return { v: 1, iv: b64(iv), ct: b64(new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, k, enc.encode(plain)))) }; };
  const unseal = async (k, box) => dec.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(box.iv) }, k, unb64(box.ct)));
  try {
    if (!(await backend())) return { ok: false, error: '계정 저장소가 연결돼 있지 않아요.' };
    const gens = await generations(id);
    if (!gens.length) return { ok: false, need: 'id', error: '이 아이디로 만든 계정이 없어요. 아이디를 확인해 주세요.' };
    /** 이 비밀번호로 열리는 가장 새 줄 */
    const open = async (p) => {
      for (const g of [...gens].reverse()) {
        const d = await derive(id, p, g.salt, g.iter), r = await call('login', { h: g.h, ver: d.ver });
        if (r?.error === 'locked') throw new Error('여러 번 틀려 15분 동안 잠겼어요');
        if (r?.ok && r.box?.ct) { const k = await importAes(d.raw); return { ...g, d, k, v: JSON.parse(await unseal(k, r.box)) }; }
      }
      return null;
    };
    const h0 = await idHash(id), m = (await masterAccounts()).find((a) => a.h === h0), name = m ? m.name : id, role = m ? 'master' : 'member';
    let src = null;
    if (!user) await restoreSession();
    // 주인의 계정이 둘일 때(옛 아이디와 지금 아이디): 넣은 아이디와 다른 계정으로 로그인돼 있어도 그 자료를 넣은 아이디로 옮겨 하나로 만든다(12/24 20:10)
    const foreign = !!user && !gens.some((g) => g.h === user.h);
    if (user && ver && (!foreign || (role === 'master' && user.role === 'master'))) {
      const r = await call('login', { h: user.h, ver });
      if (r?.ok && !isMoved(r)) {
        let v = vault; if (r.box) { const rv = await decryptObj(r.box); if ((rv._at || 0) > (vault._at || 0)) v = rv; }
        src = { h: user.h, d: { ver }, v };
      }
    }
    if (cur && (!src || src.v._fresh)) { const o = await open(cur); if (o && !o.v._fresh) src = o; }
    let dst = await open(pw);
    if (foreign && src && dst && !dst.v._fresh && !src.v._fresh && (src.v._at || 0) > (dst.v._at || 0)) dst = null; // 옛 아이디의 묵은 자료 대신 지금 쓰는 자료로 새 줄
    const real = src && !src.v._fresh && src.h !== dst?.h ? src : null, write = !dst || (dst.v._fresh && real);
    clearTimeout(saveTimer); clearTimeout(pushTimer);
    const next = !dst ? (real ? { ...real.v, _at: Date.now() } : { _at: 1, _fresh: 1 }) : dst.v._fresh && real ? { ...real.v, ...dst.v, _at: Date.now() } : dst.v;
    if (real) delete next._fresh;
    const plain = JSON.stringify(next);
    if (!dst) {
      const salt = b64(crypto.getRandomValues(new Uint8Array(16))), d = await derive(id, pw, salt, ITER);
      for (let g = Math.max(...gens.map((x) => x.g)) + 1, i = 0; i < 3 && !dst; g++, i++) {
        const h = await genHash(id, g), r = await call('register', { h, id, email: '', name: id, salt, iter: ITER, ver: d.ver });
        if (r?.ok) dst = { h, salt, iter: ITER, d, k: await importAes(d.raw) }; else if (r?.error !== 'dup') throw new Error(r?.error || '등록 실패');
      }
      if (!dst) throw new Error('새 자리를 만들지 못했어요');
    }
    const box = await seal(dst.k, plain);
    if (write) {
      const put = await call('push', { h: dst.h, ver: dst.d.ver, box, at: new Date().toISOString() });
      if (!put?.ok) throw new Error(put?.error || '자료를 올리지 못함');
      const back = await call('login', { h: dst.h, ver: dst.d.ver });
      if (!(back?.ok && back.box?.ct) || await unseal(dst.k, back.box) !== plain) throw new Error('새 비밀번호로 연 자료가 달라요');
    }
    const oldKey = real && `ss.vault.${real.h.slice(0, 16)}`;
    user = { h: dst.h, name, role }; aesKey = dst.k; vault = next; checkedAt = Date.now(); movedAway = false;
    localStorage.setItem(vaultKey(), JSON.stringify(box));
    saveLocalAccount({ h: dst.h, salt: dst.salt, iter: dst.iter, ver: dst.d.ver, name, role });
    startSession(user, dst.d, true);
    const closed = await markMoved(real && write ? real.h : null, real?.d.ver);
    if (real && write && closed) { localStorage.removeItem(oldKey); localStorage.setItem(LOCAL_ACC, JSON.stringify(localAccounts().filter((a) => a.h !== real.h))); }
    return { ok: true, already: !write, empty: !!next._fresh, joined: !!(real && write && foreign), oldOpen: !closed };
  } catch (e) { return { ok: false, error: `바꾸지 못했어요. 옛 비밀번호와 자료는 그대로예요(${e.message}).` }; }
}

/** 로그인한 채로 아이디·비밀번호 바꾸기 → {ok, error, h}
 *  지금 풀려 있는 개인 데이터를 새 키로 다시 잠가 이 기기와 계정 저장소에 옮긴다(데이터 그대로).
 *  계정 저장소에 새 아이디로 등록하고 검증값은 거기에만 둔다(공개 저장소 config/accounts.json에는 쓰지 않음). */
export async function changeCredentials({ id, pw, pw2 }) {
  if (!user || !vault) return { ok: false, error: '먼저 로그인해 주세요.' };
  id = normId(id); pw = String(pw || '');
  if (!/^[a-z0-9_.-]{3,20}$/.test(id)) return { ok: false, error: '아이디는 영문 소문자·숫자·_ . - 로 3~20자예요(대문자로 넣어도 소문자로 저장돼요).' };
  if (pw.length < 6) return { ok: false, error: '비밀번호는 6자 이상으로 해 주세요.' };
  if (pw !== pw2) return { ok: false, error: '비밀번호 확인이 달라요.' };
  if (!(await backend())) return { ok: false, error: '계정 저장소가 연결돼 있어야 바꿀 수 있어요.' };
  const h = await idHash(id);
  const salt = b64(crypto.getRandomValues(new Uint8Array(16)));
  const d = await derive(id, pw, salt, ITER);
  try {
    const r = await call('register', { h, id, email: '', name: user.name || id, salt, iter: ITER, ver: d.ver });
    if (!r?.ok) return { ok: false, error: r?.error === 'dup' ? '이미 있는 아이디예요(같은 아이디로 다시 바꾸려면 다른 아이디를 쓰거나 운영자에게 예전 기록 정리를 부탁하세요).' : `바꾸지 못했어요(${r?.error || '알 수 없음'}).` };
  } catch (e) { return { ok: false, error: `계정 저장소에 연결하지 못했어요. ${e.message}` }; }
  const oldKey = vaultKey(), role = user.role, name = user.name;
  clearTimeout(saveTimer); clearTimeout(pushTimer);
  user = { h, name, role };
  aesKey = await importAes(d.raw); ver = d.ver;
  vault._at = Date.now();
  const box = await encryptObj(vault);
  localStorage.setItem(vaultKey(), JSON.stringify(box));
  try { const r = await call('push', { h, ver, box, at: new Date(vault._at).toISOString() }); if (!r?.ok) throw new Error(r?.error || 'push'); }
  catch (e) { return { ok: false, error: `새 아이디로 데이터를 올리지 못했어요(이 기기에는 옮겨 뒀어요). ${e.message}` }; }
  if (oldKey !== vaultKey()) localStorage.removeItem(oldKey);
  saveLocalAccount({ h, salt, iter: ITER, ver: d.ver, name, role });
  startSession(user, d, !!localStorage.getItem(SESS));
  return { ok: true, h };
}

/** 가입 → {ok, error, where:'remote'|'local'} */
export async function signup({ id, email, pw, pw2, remember = true }) {
  id = normId(id); email = String(email || '').trim(); pw = String(pw || '');
  if (!/^[a-z0-9_.-]{3,20}$/.test(id)) return { ok: false, error: '아이디는 영문 소문자·숫자·_ . - 로 3~20자예요.' };
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return { ok: false, error: '이메일 형식을 확인해 주세요.' };
  if (pw.length < 6) return { ok: false, error: '비밀번호는 6자 이상으로 해 주세요.' };
  if (pw !== pw2) return { ok: false, error: '비밀번호 확인이 달라요.' };
  const h = await idHash(id);
  const mAcc = (await masterAccounts()).find((a) => a.h === h);
  // 마스터 줄이 검증값 없이(remote) 비어 있으면 그 아이디로 처음 한 번 가입할 수 있다 — 계정 저장소가 중복을 막음(11/30, 비밀번호 잊었을 때 새로 시작)
  if ((mAcc && !(mAcc.remote && await backend())) || localAccounts().some((a) => a.h === h)) return { ok: false, error: '이미 있는 아이디예요.' };
  const role = mAcc ? 'master' : 'member', name = mAcc ? mAcc.name : id;
  const salt = b64(crypto.getRandomValues(new Uint8Array(16)));
  const d = await derive(id, pw, salt, ITER);
  let where = 'local';
  try {
    if (await backend()) {
      const r = await call('register', { h, id, email, name, salt, iter: ITER, ver: d.ver });
      if (!r?.ok) return { ok: false, error: r?.error === 'dup' ? '이미 있는 아이디예요.' : `가입하지 못했어요(${r?.error || '알 수 없음'}).` };
      where = 'remote';
    }
  } catch (e) { return { ok: false, error: `계정 저장소에 연결하지 못했어요. ${e.message}` }; }
  saveLocalAccount({ h, salt, iter: ITER, ver: d.ver, name, role, email });
  user = { h, name, role };
  aesKey = await importAes(d.raw);
  await openVault(null);
  startSession(user, d, remember);
  return { ok: true, where };
}

/** 새로 고침해도 로그인 유지(계정 저장소가 있으면 다른 기기에서 고친 데이터를 받아 옴) */
export async function restoreSession() {
  let raw = sessionStorage.getItem(SESS) || localStorage.getItem(SESS);
  if (!raw) {   // 12/19 사파리 7일 정리 막기 — localStorage가 비면 서버 HttpOnly 1년 쿠키(/api/keep)에서 되살림
    const K = await seoksKeep(); raw = K && await K.get(KEEP_APP);
    if (raw) { sessionStorage.setItem(SESS, raw); localStorage.setItem(SESS, raw); }
  }
  if (!raw) return null;
  try {
    const s = JSON.parse(raw);
    user = { h: s.h, name: s.name, role: s.role };
    try { const m = (await masterAccounts()).find((a) => a.h === s.h); if (m?.retired) { dropMoved(s.h); return null; } if (m) user = { ...user, role: 'master', name: m.name }; } catch { /* 오프라인 */ }
    aesKey = await importAes(unb64(s.k));
    ver = s.v || null;
    let box = null;
    if (ver && await backend()) {
      try { const r = await call('login', { h: s.h, ver }); if (r?.ok) { checkedAt = Date.now(); if (isMoved(r)) {
        const next = r.box.to && await decryptObj(r.box.to).catch(() => null); // 합친 아이디로 이어 감
        if (!next || next.h === s.h) { dropMoved(s.h); return null; }
        const kept = !!localStorage.getItem(SESS), raw2 = JSON.stringify(next);
        sessionStorage.setItem(SESS, raw2); if (kept) { localStorage.setItem(SESS, raw2); seoksKeep().then((K) => K && K.set(KEEP_APP, raw2)); }
        return restoreSession();
      } box = r.box; } } catch { /* 오프라인 */ }
    }
    await openVault(box);
    return user;
  } catch { logout(false); return null; }
}
export function logout(reload = true) {
  clearTimeout(saveTimer);
  if (user && vault) flush();
  sessionStorage.removeItem(SESS); localStorage.removeItem(SESS);
  seoksKeep().then((K) => K && K.del(KEEP_APP));
  user = null; aesKey = null; vault = null; ver = null; guestMem = {};
  if (reload) setTimeout(() => location.reload(), 300);
}
export function currentUser() { return user; }
export function isGuest() { return !user; }

/** 개인 데이터 읽기/쓰기(동기 — 화면 코드가 그대로 쓰게) */
export function vaultGet(k) { return user ? (vault?.[k] ?? null) : (guestMem[k] ?? null); }
export function vaultSet(k, v) {
  if (!user) { guestMem[k] = v; return; }
  if (!vault) return;
  if (v == null) delete vault[k]; else vault[k] = v;
  vault._at = Date.now();
  clearTimeout(saveTimer);
  saveTimer = setTimeout(flush, 300);
}
window.addEventListener('pagehide', () => { if (user && vault) { clearTimeout(saveTimer); flush(); } });

/** 기기 옮기기: 암호화된 백업(같은 계정으로 로그인해야 풀림) */
export async function exportVault() { if (!user) return null; return { app: 'seoks-stock', kind: 'vault', h: user.h.slice(0, 16), at: new Date().toISOString(), box: await encryptObj(vault) }; }
export async function importVault(d) {
  if (!user) throw new Error('먼저 로그인해 주세요.');
  if (d.kind !== 'vault') throw new Error('암호화 백업 파일이 아니에요.');
  if (d.h !== user.h.slice(0, 16)) throw new Error('다른 계정의 백업이에요.');
  vault = await decryptObj(d.box); vault._at = Date.now(); await flush();
}
