/* 매매 일기의 자료 쪽: 서버와 주고받기, 신호 없을 때 두었다 보내기, 한 줄 읽기, 종목 찾기.
   화면(app.js)을 모르므로 다른 앱의 탭으로 옮길 때 이 파일을 그대로 가져가면 된다.
   const d = Diary({demo: '/wealth/diary/demo.json'})  demo를 주면 표본만 읽고 아무것도 저장하지 않는다. */
window.Diary = ({demo} = {}) => {
  class Locked extends Error {}                             // 잠금이 안 풀린 기기
  const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('diary.' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('diary.' + k, JSON.stringify(v)) } catch {} }};
  const call = async (url, body) => {
    const r = await fetch(url, body ? {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {cache: 'no-store'});
    const j = await r.json().catch(() => ({}));
    if (r.status === 401) throw new Locked(j.error);
    if (!r.ok) throw Object.assign(new Error(j.error || '서버가 응답하지 않습니다'), {said: r.status === 400});      // said: 서버가 까닭을 대고 받지 않음
    return j;
  };
  let U = [], names = new Map();
  const api = {
    Locked, view: null,
    async load() {
      api.view = demo ? await (await fetch(demo)).json() : (await call('/api/wealth/diary')).diary;
      if (api.view.names) U = Object.entries(api.view.names).map(([t, n]) => ({t, n, keys: [n.toLowerCase(), t.toLowerCase()]}));
      else if (!U.length) try { U = (await (await fetch('/stock/data/universe.json')).json()).items.filter(x => x.t === 'stock' || x.t === 'etf').map(x => ({t: x.y, n: x.n, keys: [x.n, x.y, ...(x.al || [])].map(k => k.toLowerCase()).filter(k => k.length > 1)})) } catch { U = [] }
      names = new Map(U.map(u => [u.t, u.n]));
    },
    unlock: pw => call('/api/radar/login', {pw}),
    async send(body) { if (demo) return false; api.view = (await call('/api/wealth/book', {op: 'diary', ...body})).diary; return true },
    later(body) { keep.set('out', [...keep.get('out', []), body]) },
    async flush(refused) {                                  // 이름표(id)가 같아 두 번 가도 한 번만 남는다. 보낸 수를 돌려준다
      let n = 0; if (demo) return n;
      for (const b of keep.get('out', [])) {
        try { await api.send(b); n++ } catch (e) { if (e instanceof Locked || !e.said) return n; refused?.(e) }
        keep.set('out', keep.get('out', []).filter(x => x.id !== b.id));
      }
      return n;
    },
    draft: {get: () => demo ? null : keep.get('draft', null), set: d => { if (!demo) keep.set('draft', d) }},
    newId: () => [...crypto.getRandomValues(new Uint8Array(8))].map(x => x.toString(16).padStart(2, '0')).join(''),
    name: t => names.get(t) || t,

    /* 한 줄 읽기: 규칙은 서버가 준 것을 그대로 쓴다(core/wealth/diary.py) */
    readSide(t) { const R = api.view.rx; return new RegExp(R.ask).test(t) && !/[살팔]까 ?하다/.test(t) ? null : /팔까 ?하다/.test(t) ? 'keep' : (R.side.find(([, s]) => new RegExp(s).test(t)) || [])[0] || null },
    readTags: t => Object.entries(api.view.rx.tag).filter(([, s]) => new RegExp(s, 'i').test(t)).map(([k]) => k),
    readStop: t => (t.match(new RegExp(api.view.rx.stop)) || [''])[0].trim(),
    readTicker(t) {                                         // 가장 먼저 나온 종목. 까닭에 나온 다른 회사는 뒤에 온다
      const low = ' ' + t.toLowerCase() + ' '; let best = null;
      for (const u of U) for (const n of u.keys) {
        const i = low.indexOf(n); if (i < 1) continue;
        const a = low[i - 1], z = low.slice(i + n.length), latin = /^[a-z.\-]+$/.test(n);
        if (/[가-힣a-z0-9]/.test(a) || !(latin ? /^[^a-z0-9]/ : /^(?:은|는|이|가|을|를|도|만|주식|주)?[^가-힣a-z0-9]/).test(z)) continue;
        if (latin && n.length < 3 && !t.includes(n.toUpperCase())) continue;
        if (!best || i < best.i || (i === best.i && n.length > best.n)) best = {i, n: n.length, u};
      }
      return best?.u || null;
    },
    search(s) {
      const flat = x => String(x).toLowerCase().replace(/\s+/g, ''), q = flat(s); if (!q) return [];
      const rank = u => { const t = u.t.toLowerCase(), n = flat(u.n); return t === q || n === q ? 0 : n.startsWith(q) ? 1 : t.startsWith(q) ? 2 : u.keys.some(k => flat(k).includes(q)) ? 3 : 9 };
      return U.map(u => [rank(u), u]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1].n.length - b[1].n.length).slice(0, 5).map(x => x[1]);
    },
  };
  return api;
};
