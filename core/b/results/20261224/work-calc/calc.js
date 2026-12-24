/* 업무 관리 앱 계산 모듈 — 견적 맞추기·품의/집행 대조·할 일 찾기
   순수 계산만 한다(화면·저장·통신 없음). 돈은 원 단위 정수, 날짜는 'YYYY-MM-DD' 글자. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Calc = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const isInt = (v) => Number.isSafeInteger(v);

  /* ---------- 날짜: 글자 ↔ 날 수(시각대 없음) ---------- */
  const DAY = 86400000;
  function toDays(s) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
    if (!m) return null;
    const y = +m[1], mo = +m[2], d = +m[3];
    const t = Date.UTC(y, mo - 1, d);
    const back = new Date(t);
    if (back.getUTCMonth() !== mo - 1 || back.getUTCDate() !== d) return null;
    return Math.round(t / DAY);
  }
  function fromDays(n) {
    const d = new Date(n * DAY);
    const p = (x) => String(x).padStart(2, '0');
    return d.getUTCFullYear() + '-' + p(d.getUTCMonth() + 1) + '-' + p(d.getUTCDate());
  }
  // 0=일 … 6=토
  const weekday = (n) => (((n + 4) % 7) + 7) % 7; // 1970-01-01은 목요일
  const lastDay = (y, mo) => new Date(Date.UTC(y, mo, 0)).getUTCDate();
  const WD = { 일: 0, 월: 1, 화: 2, 수: 3, 목: 4, 금: 5, 토: 6 };

  /* ================= 1. fitQuote ================= */
  function fitQuote(input) {
    const lines = input && input.lines;
    const target = input && input.target;
    const fail = (why, now) => ({ now: now == null ? 0 : now, target, options: [], partial: false, why });
    if (!Array.isArray(lines) || lines.length === 0) return fail('품목 목록이 비어 있습니다.');
    if (!isInt(target) || target < 0) return fail('예산은 0 이상의 정수(원)여야 합니다.');
    const L = [];
    let now = 0;
    for (const ln of lines) {
      const unit = ln.unit, qty = ln.qty;
      const name = ln.name || ln.id;
      if (!isInt(unit) || unit < 0) return fail(`'${name}'의 단가가 0 이상의 정수가 아닙니다.`);
      if (!isInt(qty) || qty < 0) return fail(`'${name}'의 수량이 0 이상의 정수가 아닙니다.`);
      const min = ln.min == null ? 0 : ln.min;
      const max = ln.max == null ? Math.max(qty * 2, qty + 10) : ln.max;
      if (!isInt(min) || !isInt(max) || min < 0 || max < min) return fail(`'${name}'의 수량 범위(min·max)가 잘못되었습니다.`);
      if (qty < min || qty > max) return fail(`'${name}'의 지금 수량이 범위(${min}~${max}) 밖입니다.`);
      const lock = !!ln.lock || unit === 0; // 단가 0원 줄은 수량을 바꿔도 합계가 같으니 그대로 둔다
      L.push({ id: ln.id, unit, qty, min: lock ? qty : min, max: lock ? qty : max });
      now += unit * qty;
    }
    if (!isInt(now)) return fail('합계가 너무 커서 셀 수 없습니다.', 0);

    // 큰 단가부터 찾으면 가지치기가 잘 된다
    const order = L.map((_, i) => i).sort((a, b) => L[b].unit - L[a].unit);
    const n = order.length;
    const sufMin = new Array(n + 1).fill(0), sufMax = new Array(n + 1).fill(0);
    for (let k = n - 1; k >= 0; k--) {
      const l = L[order[k]];
      sufMin[k] = sufMin[k + 1] + l.unit * l.min;
      sufMax[k] = sufMax[k + 1] + l.unit * l.max;
    }
    if (sufMin[0] > target) return fail('수량을 가장 적게 잡아도 예산을 넘습니다.', now);

    const best = []; // [{key:[left,changed,delta], q:[...]}] 최대 3개
    const cmp = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2];
    const worse = (key) => best.length === 3 && cmp(key, best[2].key) >= 0;
    const q = L.map((l) => l.qty);
    const t0 = Date.now();
    let nodes = 0, partial = false;

    function dfs(k, total, changed, delta) {
      if (partial) return;
      if ((++nodes & 4095) === 0 && Date.now() - t0 > 800) { partial = true; return; }
      if (k === n) {
        const key = [target - total, changed, delta];
        if (worse(key)) return;
        best.push({ key, q: q.slice() });
        best.sort((a, b) => cmp(a.key, b.key));
        if (best.length > 3) best.pop();
        return;
      }
      const i = order[k], l = L[i];
      const room = target - total - sufMin[k + 1];
      const hi = Math.min(l.max, l.unit ? Math.floor(room / l.unit) : l.max);
      if (hi < l.min) return;
      // 그대로 두는 값을 먼저, 그다음 큰 값부터
      const tryQ = (v) => {
        const c = changed + (v !== l.qty ? 1 : 0), d = delta + Math.abs(v - l.qty);
        const t = total + l.unit * v;
        const lb = Math.max(0, target - t - sufMax[k + 1]);
        if (worse([lb, c, d])) return lb > (best.length === 3 ? best[2].key[0] : Infinity) ? 'stop' : 'skip';
        q[i] = v;
        dfs(k + 1, t, c, d);
        q[i] = l.qty;
        return 'ok';
      };
      if (l.qty >= l.min && l.qty <= hi) tryQ(l.qty);
      for (let v = hi; v >= l.min && !partial; v--) {
        if (v === l.qty) continue;
        if (tryQ(v) === 'stop') break;
      }
    }
    dfs(0, 0, 0, 0);

    const options = best.map((b) => {
      let total = 0;
      const out = L.map((l, i) => { total += l.unit * b.q[i]; return { id: l.id, qty: b.q[i], was: l.qty, sum: l.unit * b.q[i] }; });
      return { total, left: target - total, exact: total === target, lines: out, changed: b.key[1] };
    });
    const res = { now, target, options, partial };
    if (!options.length) res.why = partial ? '시간 안에 예산에 맞는 조합을 찾지 못했습니다.' : '예산 안에 드는 조합이 없습니다.';
    return res;
  }

  /* ================= 2. reconcile ================= */
  const norm = (s) => String(s || '').replace(/[\s\-_.,·()\[\]{}'"/]+/g, '').toLowerCase();
  function grams(s) {
    const t = norm(s), g = new Set();
    if (t.length === 1) g.add(t);
    for (let i = 0; i < t.length - 1; i++) g.add(t.slice(i, i + 2));
    return g;
  }
  function sim(a, b) {
    const A = grams(a), B = grams(b);
    if (!A.size || !B.size) return 0;
    let inter = 0;
    for (const x of A) if (B.has(x)) inter++;
    return inter / Math.min(A.size, B.size) * 0.5 + inter / (A.size + B.size - inter) * 0.5;
  }
  const won = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '원';

  function reconcile(input) {
    const plan = (input && input.plan) || [], reqs = (input && input.requests) || [], pays = (input && input.pays) || [];
    const notes = [];
    for (const [arr, nm] of [[plan, '계획'], [reqs, '품의'], [pays, '집행']]) {
      for (const r of arr) if (!isInt(r.amount)) notes.push(`${nm} '${r.id || r.item || r.title || r.what}'의 금액이 정수가 아닙니다.`);
    }
    const usedP = new Set(), usedR = new Set();
    const pairs = [];
    const okDate = (r, p) => !r.date || !p.date || p.date >= r.date;
    const sameItem = (r, p) => !r.item || !p.item || r.item === p.item;
    const pos = pays.filter((p) => p.amount > 0);

    const greedy = (cond, sure) => {
      const cand = [];
      reqs.forEach((r, ri) => {
        if (usedR.has(ri)) return;
        pays.forEach((p, pi) => {
          if (usedP.has(pi) || !(p.amount > 0)) return;
          const s = sim(r.title, p.what);
          if (cond(r, p, s)) cand.push({ ri, pi, s: s + (sameItem(r, p) ? 0.2 : 0) + (okDate(r, p) ? 0.1 : 0) });
        });
      });
      cand.sort((a, b) => b.s - a.s);
      for (const c of cand) {
        if (usedR.has(c.ri) || usedP.has(c.pi)) continue;
        usedR.add(c.ri); usedP.add(c.pi);
        const r = reqs[c.ri], p = pays[c.pi];
        pairs.push({ request: r, pays: [p], gap: p.amount - r.amount, sure: sure(r, p, sim(r.title, p.what)) });
      }
    };
    // ① 금액이 같고 제목이 비슷한 것
    greedy((r, p, s) => p.amount === r.amount && s >= 0.3,
      (r, p, s) => s >= 0.45 && sameItem(r, p) && okDate(r, p));
    // ② 나눠 집행(합이 같으면 짝) — 비슷한 제목이나 같은 비목의 집행 가운데 부분합
    reqs.forEach((r, ri) => {
      if (usedR.has(ri) || !(r.amount > 0)) return;
      const c = [];
      pays.forEach((p, pi) => {
        if (usedP.has(pi) || !(p.amount > 0) || p.amount >= r.amount) return;
        const s = sim(r.title, p.what);
        if (s >= 0.3 || (r.item && p.item === r.item && s >= 0.15)) c.push({ pi, s, a: p.amount });
      });
      if (c.length < 2) return;
      c.sort((a, b) => b.s - a.s);
      const cc = c.slice(0, 14);
      let found = null;
      for (let mask = 1; mask < (1 << cc.length) && !found; mask++) {
        if ((mask & (mask - 1)) === 0) continue; // 한 건짜리는 ①에서 본다
        let sum = 0;
        for (let k = 0; k < cc.length; k++) if (mask & (1 << k)) sum += cc[k].a;
        if (sum === r.amount) found = cc.filter((_, k) => mask & (1 << k));
      }
      if (!found) return;
      usedR.add(ri);
      found.forEach((f) => usedP.add(f.pi));
      const ps = found.map((f) => pays[f.pi]).sort((a, b) => (a.date || '').localeCompare(b.date || ''));
      pairs.push({ request: r, pays: ps, gap: 0, sure: found.every((f) => f.s >= 0.45) && ps.every((p) => sameItem(r, p) && okDate(r, p)) });
      notes.push(`품의 '${r.title}': ${ps.length}번에 나눠 집행되었습니다.`);
    });
    // ③ 제목이 비슷하고 금액이 다른 것
    greedy((r, p, s) => s >= 0.5 || (s >= 0.3 && r.item && p.item === r.item), () => false);
    // ④ 금액·비목이 같은데 제목이 덜 닮은 것(확실하지 않음)
    greedy((r, p, s) => p.amount === r.amount && r.item && p.item === r.item && s >= 0.1, () => false);

    // 환불(음수 집행): 제목이 닮은 짝에 붙인다
    pays.forEach((p, pi) => {
      if (usedP.has(pi) || !(p.amount < 0)) return;
      let bestPair = null, bs = 0.3;
      for (const pr of pairs) {
        const s = Math.max(sim(pr.request.title, p.what), ...pr.pays.map((x) => sim(x.what, p.what)));
        if (s >= bs) { bs = s; bestPair = pr; }
      }
      if (bestPair) {
        usedP.add(pi);
        bestPair.pays.push(p);
        bestPair.gap += p.amount;
        notes.push(`환불 '${p.what}' ${won(-p.amount)}: 품의 '${bestPair.request.title}'의 집행에서 뺐습니다.`);
      } else {
        notes.push(`환불 '${p.what}' ${won(-p.amount)}: 맞는 품의를 찾지 못했습니다.`);
      }
    });

    const onlyRequest = reqs.filter((_, i) => !usedR.has(i));
    const onlyPay = pays.filter((_, i) => !usedP.has(i));
    for (const pr of pairs) {
      if (pr.gap !== 0) notes.push(`품의 '${pr.request.title}': 품의 ${won(pr.request.amount)}, 집행 합계 ${won(pr.request.amount + pr.gap)}로 ${won(Math.abs(pr.gap))} ${pr.gap > 0 ? '더 썼습니다' : '덜 썼습니다'}.`);
      for (const p of pr.pays) {
        if (pr.request.item && p.item && pr.request.item !== p.item) notes.push(`집행 '${p.what}': 비목(${p.item})이 품의 비목(${pr.request.item})과 다릅니다.`);
        if (!okDate(pr.request, p)) notes.push(`집행 '${p.what}': 품의(${pr.request.date})보다 먼저(${p.date}) 집행되었습니다.`);
      }
    }
    for (const r of onlyRequest) notes.push(`품의 '${r.title}' ${won(r.amount)}: 맞는 집행이 없습니다.`);
    for (const p of onlyPay) if (p.amount >= 0) notes.push(`집행 '${p.what}' ${won(p.amount)}: 맞는 품의가 없습니다.`);

    // 비목별 합계: 집행의 비목을 그대로 쓴다(빈 비목은 짝지은 품의의 비목도 보지 않고 '비목 없음'으로 둔다)
    const items = new Map();
    const get = (k) => { if (!items.has(k)) items.set(k, { item: k, plan: 0, paid: 0, left: 0 }); return items.get(k); };
    for (const p of plan) get(p.item || '').plan += isInt(p.amount) ? p.amount : 0;
    for (const p of pays) get(p.item || '').paid += isInt(p.amount) ? p.amount : 0;
    for (const p of pays) if (!p.item) notes.push(`집행 '${p.what}': 비목이 비어 있습니다.`);
    for (const r of reqs) if (!r.item) notes.push(`품의 '${r.title}': 비목이 비어 있습니다.`);
    const itemList = [...items.values()].map((x) => ({ ...x, left: x.plan - x.paid }));
    for (const x of itemList) {
      if (x.left < 0) notes.push(`비목 '${x.item || '비목 없음'}': 계획보다 ${won(-x.left)} 더 썼습니다.`);
      if (x.item && x.plan === 0 && x.paid !== 0) notes.push(`비목 '${x.item}': 계획에 없는 비목입니다.`);
    }
    const tp = itemList.reduce((a, x) => a + x.plan, 0), tpaid = itemList.reduce((a, x) => a + x.paid, 0);
    return { pairs, onlyRequest, onlyPay, items: itemList, total: { plan: tp, paid: tpaid, left: tp - tpaid }, notes };
  }

  /* ================= 3. findJobs ================= */
  const ACTS = [
    ['신청', /신청|접수|등록/],
    ['회신', /회신|회답|답변|답장|알려\s*주|의견/],
    ['제출', /제출|보고|송부|올려|업로드|보내|내\s*주|발송|탑재|입력/],
    ['참석', /참석|참여|모여|오시/],
  ];
  const HOW = [
    ['업무관리시스템', /업무\s?관리\s?시스템|업무관리/], ['K-에듀파인', /에듀파인/], ['나이스', /나이스|NEIS/i],
    ['이메일', /이메일|전자\s?우편|메일/], ['메신저', /메신저|쪽지/], ['구글폼', /구글\s?폼|설문\s?링크/],
    ['공문', /공문으로|공문\s?회신/], ['팩스', /팩스|FAX/i], ['우편', /우편|등기/], ['방문', /방문|직접 제출|인편/],
  ];
  const NOT_DUE = /(일\s*시|기\s*간|시행일|시행\s*\d|작성일|행사|개최|교육\s*일|운영\s*기간|접수\s*기간|발신|문서번호|등록번호|연수\s*일)\s*[:：]?/;
  const DUE_MARK = /^\s*(\([월화수목금토일]\))?\s*(?:(?:행사|당일|회의|모임)\s*){0,2}(오전|오후|정오|퇴근\s*전)?\s*(\d{1,2}\s*(시|:\d{2})\s*(\d{1,2}\s*분|반)?)?\s*(중으로|중에?|까지|마감|한|이내|전까지|안에|안으로|내로|내에)/;
  const TO_BAN = /^(중|안|내|아래|다음|별첨|붙임|메일|이메일|전자우편|메신저|쪽지|공문|팩스|우편|등기|나이스|구글폼|설문|시스템|업무관리시스템|에듀파인|K-에듀파인|오늘|내일|모레|금일|월말|기한|방법|자료|결과|서류|이것)$|까지$|시$|일$|요일$|시스템$/;
  const TO_RE = /([가-힣A-Za-z0-9\-]+(?:\s(?:선생님|부장님|부장|담당자|교감님|교장님|주무관님|주무관))?)\s*(?:에게|께|으로|로|에)\s+(?:[가-힣]+\s+)?(?:제출|회신|송부|보내|신청|접수|알려|보고|올려|발송|내\s*주)/g;

  function findJobs(text, base) {
    const b = toDays(base);
    if (b == null) return [];
    const by = +base.slice(0, 4), bm = +base.slice(5, 7);
    const out = [];
    const lines = String(text || '').split(/\r?\n/);
    // 공문에서 '방법:'·'제출처:' 줄이 따로 있으면 그 줄에서 방법·받는 곳을 읽는다
    const howLine = lines.find((l) => /방\s*법\s*[:：]/.test(l)) || '';
    const toM = /(제출처|회신처|보낼\s*곳|접수처)\s*[:：]\s*([가-힣A-Za-z0-9 ]+)/.exec(String(text || ''));
    const toLine = toM ? toM[2].trim() : '';
    const subject = (lines.find((l) => /^\s*제\s*목\s*[:：]?/.test(l)) || '').replace(/^\s*제\s*목\s*[:：]?\s*/, '').trim();

    lines.forEach((raw) => {
      const line = raw.trim();
      if (!line) return;
      const hits = []; // {idx, len, day, calc, wd}
      const push = (m, day, calc, wd) => hits.push({ idx: m.index, len: m[0].length, day, calc, wd });
      let m;
      // 숫자 날짜: 2026. 12. 28. / 12.28.(월) / 12. 28 / 12/28 / 12월 28일
      const reNum = /(?<![\d\-.:,])(?:(20\d{2})\s*[.\-/년]\s*)?(\d{1,2})\s*(?:\.|\/|월)\s*(\d{1,2})\s*(?:\.|일)?(?![\d%배억만원점])(\s*\(([월화수목금토일])\))?/g;
      while ((m = reNum.exec(line))) {
        const mo = +m[2], d = +m[3];
        if (mo < 1 || mo > 12 || d < 1 || d > 31) continue;
        // '12.28'처럼 점만 있고 끝 점도 요일도 '까지'도 없으면 소수일 수 있다
        let y = m[1] ? +m[1] : by;
        if (!m[1] && mo < bm - 6) y = by + 1;
        if (d > lastDay(y, mo)) continue;
        const day = toDays(`${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`);
        push(m, day, false, m[5] ? WD[m[5]] : null);
      }
      // 날짜만: 28일까지(이번 달, 지났으면 다음 달)
      const reD = /(?<![\d월.\/])(\d{1,2})일\s*(?=\([월화수목금토일]\))?/g;
      while ((m = reD.exec(line))) {
        if (hits.some((h) => m.index >= h.idx && m.index < h.idx + h.len)) continue;
        const d = +m[1];
        if (d < 1 || d > 31) continue;
        let y = by, mo = bm;
        if (d < +base.slice(8, 10)) { mo++; if (mo > 12) { mo = 1; y++; } }
        if (d > lastDay(y, mo)) continue;
        push(m, toDays(`${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`), true, null);
      }
      // 말로 된 날
      const rel = [
        [/오늘|금일/g, () => b], [/내일|익일|명일/g, () => b + 1], [/모레/g, () => b + 2],
        [/(이번\s*주|금주)\s*([월화수목금토일])요일?/g, (mm) => b - ((weekday(b) + 6) % 7) + ((WD[mm[2]] + 6) % 7)],
        [/(다음\s*주|차주|담주)\s*([월화수목금토일])요일?/g, (mm) => b - ((weekday(b) + 6) % 7) + 7 + ((WD[mm[2]] + 6) % 7)],
        [/이번\s*주(?!\s*[월화수목금토일]요?일?)/g, () => -(b - ((weekday(b) + 6) % 7) + 4) - 10], // 이번 주까지 → 금요일
        [/(다음\s*주|차주)(?!\s*[월화수목금토일]요?일?)/g, () => -(b - ((weekday(b) + 6) % 7) + 11) - 10], // 다음 주 중 → 다음 주 금요일
        [/(\d{1,2})월\s*말/g, (mm) => { const mo = +mm[1]; if (mo < 1 || mo > 12) return -1; const y = mo < bm - 6 ? by + 1 : by; return toDays(`${y}-${String(mo).padStart(2, '0')}-${lastDay(y, mo)}`); }],
        [/(?<![가-힣]|지난\s*주?\s*|저번\s*주?\s*)([월화수목금토일])요일/g, (mm) => b + ((WD[mm[1]] - weekday(b) + 7) % 7)], // 그냥 '금요일까지' → 다가오는 금요일
        [/(이번\s*달|금월)?\s*월말/g, () => toDays(`${by}-${String(bm).padStart(2, '0')}-${lastDay(by, bm)}`)],
      ];
      for (const [re, f] of rel) {
        re.lastIndex = 0;
        while ((m = re.exec(line))) {
          if (hits.some((h) => m.index >= h.idx && m.index < h.idx + h.len)) continue;
          const dd = f(m);
          // 음수는 '주 단위로만 말한 날'(금요일로 셈, 확실하지 않음) 표시
          if (dd <= -10) { push(m, -dd - 10, true, null); hits[hits.length - 1].weekOnly = true; }
          else if (dd >= 0) push(m, dd, true, null);
        }
      }
      if (!hits.length) return;
      hits.sort((a, b2) => a.idx - b2.idx);

      for (const h of hits) {
        const after = line.slice(h.idx + h.len);
        const before = line.slice(0, h.idx);
        const marked = DUE_MARK.test(after) || /(기\s*한|마\s*감|제출\s*일|회신\s*일|신청\s*기한|까지)\s*[:：]?\s*$/.test(before);
        const attend = /참석|참여|모여|오시/.test(after) && /(바랍|주시|해\s*주|부탁|하세요|합시다|요\b|요\.)/.test(line) && !NOT_DUE.test(before);
        if (!marked && !attend) continue;
        if (NOT_DUE.test(before) && !/까지|마감|기\s*한/.test(after.slice(0, 15))) continue;
        if (h.day < b) continue; // 지난 날짜는 마감이 아니다
        // 시각
        let time = '';
        const tm = /^\s*(?:\([월화수목금토일]\))?\s*(?:(?:행사|당일|회의|모임)\s*){0,2}(오전|오후)?\s*(\d{1,2})\s*(?:시\s*(?:(\d{1,2})\s*분|(반))?|:(\d{2}))/.exec(after);
        if (tm) {
          let hh = +tm[2];
          const mm = tm[4] ? 30 : +(tm[3] || tm[5] || 0);
          // 오전·오후 없이 1~6시면 업무 시간인 오후로 읽는다(README에 적음)
          if ((tm[1] === '오후' || (!tm[1] && hh >= 1 && hh <= 6)) && hh < 12) hh += 12;
          if (hh <= 24 && mm < 60) time = String(hh).padStart(2, '0') + ':' + String(mm).padStart(2, '0');
        } else {
          const hm = /^\s*(?:\([월화수목금토일]\))?\s*(?:(?:행사|당일|회의|모임)\s*){0,2}(오전|오후|정오|퇴근\s*전)/.exec(after);
          if (hm) time = hm[1] === '정오' ? '12:00' : hm[1].replace(/\s+/g, ' ');
        }
        let act = '그 밖';
        for (const [a, re] of ACTS) if (re.test(line)) { act = a; break; }
        let how = '';
        const howIn = (s) => { for (const [w, re] of HOW) if (re.test(s)) return w; return ''; };
        how = howIn(line) || howIn(howLine);
        let to = '';
        for (const tm2 of line.matchAll(TO_RE)) { const w = tm2[1].trim().replace(/^\S*(까지|중으로|중에?|으로|에게)\s+/, ''); if (!TO_BAN.test(w)) { to = w; break; } }
        if (!to && toLine) to = toLine;
        let sure = true;
        if (h.wd != null && weekday(h.day) !== h.wd) sure = false;
        if (h.weekOnly) sure = false;
        let title = line.replace(/^[\s\d가-힣]{0,2}[.)]\s*/, '').replace(/\s+/g, ' ').trim();
        if (title.replace(/[^가-힣A-Za-z]/g, '').length < 8 && subject) title = subject;
        if (title.length > 60) title = title.slice(0, 60) + '…';
        out.push({ title, due: fromDays(h.day), time, to, how, act, line: raw, sure, calc: h.calc });
        break; // 한 줄에 마감 하나
      }
    });
    return out;
  }

  return { fitQuote, reconcile, findJobs, _date: { toDays, fromDays, weekday } };
});
