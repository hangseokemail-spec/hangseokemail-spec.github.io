// 화면 코드(js·html)에서 사람이 읽는 한국어 글만 뽑고(ext), 다듬은 문장을 제자리에 되돌려 넣는다(put).
//   node extract.mjs ext  <파일…> > items.json            [{path:"파일#번호", text, segs}]
//   node extract.mjs put  <final.json> <items.json>       파일을 고친다. 문법이 깨지면 그 파일은 쓰지 않는다.
// 비교·검색에 쓰이는 문자열(===, includes, indexOf, 객체 열쇠, switch 값)과 주석은 뽑지 않는다. 식(${…})과 태그는 ⟦번호⟧로 가린다.
// acorn이 필요하다: npm i acorn 한 폴더를 ACORN=<…/acorn.mjs>로 준다.
import fs from 'fs';
const acorn = await import(process.env.ACORN || 'acorn');
const KO = /[가-힣]/, SENT = /[가-힣]{1,}[^⟦⟧]*\s[^⟦⟧]*[가-힣]{2,}/;
const BADCALL = new Set(['includes', 'indexOf', 'startsWith', 'endsWith', 'match', 'test', 'split', 'replace', 'replaceAll', 'querySelector', 'querySelectorAll', 'getElementById', 'getItem', 'setItem', 'has', 'get', 'set', 'search', 'RegExp', 'log', 'warn', 'error', 'require', 'import', 'fetch']);
const parse = s => { for (const t of ['module', 'script']) try { return acorn.parse(s, { ecmaVersion: 'latest', sourceType: t, allowReturnOutsideFunction: true, allowHashBang: true }); } catch (e) { if (t === 'script') throw e; } };

function groups(src, base) {              // 한 문장이 될 조각 묶음들: [[{s,e}|null …]]
  const out = [], done = new Set();
  const flat = (n, a) => {                // 'a' + x + `b${y}` → 조각과 구멍
    if (n.type === 'BinaryExpression' && n.operator === '+') { done.add(n); flat(n.left, a); flat(n.right, a); }
    else if (n.type === 'Literal' && typeof n.value === 'string') { done.add(n); a.push({ s: n.start + 1, e: n.end - 1, q: src[n.start] }); }
    else if (n.type === 'TemplateLiteral') { done.add(n); n.quasis.forEach((q, i) => { a.push({ s: q.start, e: q.end, q: '`' }); if (i < n.expressions.length) a.push(null); }); }
    else a.push(null);
  };
  const walk = (n, bad) => {
    if (!n || typeof n !== 'object') return;
    if (Array.isArray(n)) return n.forEach(x => walk(x, bad));
    if (!n.type) return;
    let b = false;
    if (n.type === 'BinaryExpression' && /^(==|===|!=|!==|in|<|>)/.test(n.operator)) b = true;
    if (n.type === 'SwitchCase') { walk(n.test, true); return walk(n.consequent, false); }
    if (n.type === 'CallExpression' || n.type === 'NewExpression') {
      const c = n.callee, nm = c.type === 'MemberExpression' ? c.property.name : c.name;
      walk(c, false); return n.arguments.forEach((x, i) => walk(x, BADCALL.has(nm) && !(/^replace/.test(nm) && i === 1)));
    }
    if (n.type === 'Property' && !n.computed) return walk(n.value, false);
    if (n.type === 'MemberExpression' && n.computed) { walk(n.object, false); return walk(n.property, true); }
    if (n.type === 'TaggedTemplateExpression') return;
    if (!bad && !done.has(n) && ((n.type === 'BinaryExpression' && n.operator === '+') || n.type === 'TemplateLiteral' || (n.type === 'Literal' && typeof n.value === 'string'))) {
      const a = []; flat(n, a);
      if (a.some(x => x && KO.test(src.slice(x.s, x.e)))) out.push(a.map(x => x && { s: x.s + base, e: x.e + base, q: x.q }));
    }
    for (const k in n) if (k !== 'type' && k !== 'start' && k !== 'end') walk(n[k], b);
  };
  walk(parse(src).body, false);
  return out;
}
function units(file) {
  const src = fs.readFileSync(file, 'utf8');
  let g = [];
  if (/\.m?js$/.test(file)) g = groups(src, 0);
  else {
    const rx = /<(script|style)\b([^>]*)>([\s\S]*?)<\/\1>|<!--[\s\S]*?-->/g; let last = 0, m, gaps = [];
    while ((m = rx.exec(src))) {
      gaps.push([last, m.index]); last = rx.lastIndex;
      if (m[1] === 'script' && !/\bsrc=|json/.test(m[2]) && m[3].trim()) g.push(...groups(m[3], m.index + m[0].indexOf('>') + 1));
    }
    gaps.push([last, src.length]);
    for (const [a, b] of gaps) for (const p of src.slice(a, b).matchAll(/<(p|li|h[1-6]|td|th|figcaption|summary|title|button|dt|dd|label|small|div|a|span)\b[^>]*>((?:(?!<\/?(?:p|li|h[1-6]|td|th|figcaption|summary|title|button|dt|dd|label|div|section|ul|ol|table)\b)[\s\S])*?)<\/\1>/g))
      if (KO.test(p[2])) { const s = a + p.index + p[0].indexOf('>') + 1; g.push([{ s, e: s + p[2].length, q: '<' }]); }
  }
  const items = [];
  g.forEach(a => {
    // 태그도 구멍으로: 조각을 다시 쪼갠다(태그가 식을 품고 두 조각에 걸치면 그 사이도 태그로 본다)
    let inTag = false; const seq = [];
    for (const x of a) {
      if (!x) { seq.push(null); continue; }
      let s = x.s; const t = src.slice(x.s, x.e);
      for (let i = 0; i < t.length; i++) {
        if (!inTag && t[i] === '<' && /[a-zA-Z/!]/.test(t[i + 1] || '')) { if (x.s + i > s) seq.push({ s, e: x.s + i, q: x.q }); seq.push(null); inTag = true; }
        else if (inTag && t[i] === '>') { inTag = false; s = x.s + i + 1; }
      }
      if (!inTag && s < x.e) seq.push({ s, e: x.e, q: x.q });
    }
    let text = '', k = 0; const segs = []; let hole = false, start = true;
    for (const x of seq) {
      if (!x) { hole = true; continue; }
      if (hole || !start) text += `⟦${++k}⟧`;       // 이웃한 조각 사이는 늘 구멍 하나
      hole = false; start = false;
      text += src.slice(x.s, x.e); segs.push(x);
    }
    if (text.replace(/⟦\d+⟧/g, ' ').split(/\s{2,}|⟦/).some(t => KO.test(t)) && KO.test(text)) items.push({ text, segs });
  });
  return { src, items };
}
const [, , cmd, ...rest] = process.argv;
if (cmd === 'ext') {
  const out = [];
  for (const f of rest) {
    let u; try { u = units(f); } catch (e) { console.error('건너뜀', f, e.message); continue; }
    u.items.forEach((x, i) => { if (SENT.test(x.text) || process.env.LABELS) out.push({ path: `${f}#${i}`, text: x.text, segs: x.segs }); });
  }
  console.log(JSON.stringify(out));
} else if (cmd === 'put') {
  const fin = JSON.parse(fs.readFileSync(rest[0])), its = new Map(JSON.parse(fs.readFileSync(rest[1])).map(x => [x.path, x]));
  const by = {};
  let bad = 0;
  for (const x of fin) {
    const o = its.get(x.path); if (!o) { bad++; continue; }
    const f = x.path.replace(/#\d+$/, ''), A = o.text.split(/⟦\d+⟧/), B = x.text.split(/⟦\d+⟧/);
    if (A.length !== B.length || String(o.text.match(/⟦\d+⟧/g)) !== String(x.text.match(/⟦\d+⟧/g))) { bad++; console.error('자리 순서 달라짐 — 원문 유지', x.path); continue; }
    const k = A.length - o.segs.length;      // 구멍으로 시작하면 앞에 빈 조각이 하나 더 있다
    A.forEach((a, i) => { if (a !== B[i]) { if (i < k) bad++; else (by[f] ||= []).push({ ...o.segs[i - k], a, b: B[i] }); } });
  }
  for (const f in by) {
    let s = fs.readFileSync(f, 'utf8');
    by[f].sort((p, q) => q.s - p.s);
    let ok = true; const all = by[f]; by[f] = all.filter((r, i) => !i || r.e <= all[i - 1].s );
    for (const r of by[f]) {
      if (s.slice(r.s, r.e) !== r.a) { ok = false; break; }
      const esc = r.q === '<' ? r.b : r.b.replace(/\\?(['"`])/g, (m, c) => m[0] === '\\' ? m : c === r.q ? '\\' + c : m);
      s = s.slice(0, r.s) + esc + s.slice(r.e);
    }
    if (!ok) { console.error('파일이 그새 바뀜 — 다시 뽑을 것', f); process.exitCode = 1; continue; }
    if (/\.m?js$/.test(f)) try { parse(s); } catch (e) { console.error('문법 깨짐 — 쓰지 않음', f, e.message); process.exitCode = 1; continue; }
    fs.writeFileSync(f, s); console.log('고침', f, by[f].length);
  }
  if (bad) console.log('원문 유지', bad);
}
