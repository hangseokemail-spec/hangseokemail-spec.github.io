/* 석스 가판대 — projects.json에 적힌 프로그램마다 발행 기록을 읽어 최신 호 표지를 보여 준다.
   새 호가 나오면 각 프로그램의 목록 파일이 바뀌므로, 이 페이지는 따로 고칠 필요가 없다.
   읽음 표시는 이 기기(브라우저)의 localStorage에 "어느 호까지 눌러 봤는지"만 적어 둔다. */
(() => {
  'use strict';

  const SITE = 'https://hangseokemail-spec.github.io';
  const SAME = /(^|\.)hangseokemail-spec\.github\.io$/.test(location.hostname);
  const KST = 9 * 3600e3, H = 3600e3, DAY = 24 * H;
  const WD = '일월화수목금토';
  const REFRESH = 20 * 60e3;
  const STORE = 'seoks-hub-seen-v1';
  const TABSTORE = 'seoks-hub-tab-v1';

  const abs = (p) => !p ? p : /^[a-z]+:/i.test(p) ? p : p[0] === '/' ? (SAME ? p : SITE + p) : p;
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const get = (o, path) => !path ? o : String(path).split('.').reduce((a, k) => (a == null ? a : a[k]), o);
  // "{no|pad2}"처럼 쓰면 두 자리로 채운다.
  const fill = (tpl, ctx) => tpl == null ? null : String(tpl).replace(/\{([\w.]+)(?:\|pad(\d))?\}/g, (_, k, n) => {
    const v = get(ctx, k);
    return v == null ? '' : n ? String(v).padStart(+n, '0') : v;
  });
  // 한 번 다시 읽는 동안(refresh) 같은 주소는 한 번만 받는다 — 여러 호를 카드로 보이는 프로그램이 같은 목록을 함께 쓴다.
  let memo = null;
  const getJSON = (u) => {
    const url = abs(u);
    if (memo && memo.has(url)) return memo.get(url);
    const pr = (async () => {
      const r = await fetch(url, { cache: 'no-cache' });
      if (!r.ok) throw new Error(r.status + ' ' + u);
      return r.json();
    })();
    if (memo) memo.set(url, pr);
    return pr;
  };
  const $ = (s, el = document) => el.querySelector(s);
  // 여러 후보 중 처음으로 값이 있는 것
  const pick = (t, ctx) => (Array.isArray(t) ? t : [t]).map((x) => fill(x, ctx)).find((v) => v && String(v).trim()) || '';
  // 앞에서 n문장만 (0이면 전부). 5.12% 같은 소수점은 문장 끝으로 보지 않는다.
  const sentences = (t, n) => {
    t = String(t || '').replace(/\s+/g, ' ').trim();
    if (!n) return t;
    const ends = []; const re = /[.!?](?=\s|$)/g; let m;
    while ((m = re.exec(t))) ends.push(m.index + 1);
    if (!ends.length) return t;
    if (n > 0) return t.slice(0, ends[Math.min(n, ends.length) - 1]);
    const k = ends.length + n; // 뒤에서 |n|문장
    return k <= 0 ? t : t.slice(ends[k - 1]).trim();
  };
  async function summaryOf(s, ctx) {
    let t = s.summary ? pick(s.summary, ctx) : '';
    if (!t && s.summaryHtml) {
      try {
        const r = await fetch(abs(fill(s.summaryHtml.url, ctx)), { cache: 'no-cache' });
        const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
        const el = doc.querySelector(s.summaryHtml.selector);
        t = el ? el.textContent : '';
      } catch (err) { t = ''; }
    }
    if (s.summaryAfter && t.includes(s.summaryAfter)) t = t.split(s.summaryAfter).slice(1).join(s.summaryAfter);
    return sentences(t, s.sentences == null ? 1 : s.sentences);
  }

  /* ---------- 한국 시각 ---------- */
  const dayKey = (t) => new Date(t + KST).toISOString().slice(0, 10);
  const at = (key, hm) => Date.parse(`${key}T${hm || '00:00'}:00+09:00`);
  // 목록의 공개 시각이 날짜만이면 한국 0시로 읽는다(Date.parse는 UTC 0시 = 한국 09:00로 읽어 일요일 07:00 새 호가 두 시간 늦게 떴다)
  const pubMs = (v) => (/^\d{4}-\d\d-\d\d$/.test(v) ? at(v) : Date.parse(v));
  const wdOf = (key) => new Date(key + 'T00:00:00Z').getUTCDay();
  const hm = (t) => { const d = new Date(t + KST); return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0'); };
  const fmtDay = (key) => { const [, m, d] = key.split('-').map(Number); return `${m}월 ${d}일(${WD[wdOf(key)]})`; };
  const fmtWhen = (t, now) => {
    const k = dayKey(t);
    if (k === dayKey(now)) return `오늘 ${hm(t)}`;
    if (k === dayKey(now + DAY)) return `내일(${WD[wdOf(k)]}) ${hm(t)}`;
    return `${fmtDay(k)} ${hm(t)}`;
  };
  const relDay = (t, now) => {
    const n = Math.round((Date.parse(dayKey(now)) - Date.parse(dayKey(t))) / DAY);
    return n <= 0 ? '오늘' : n === 1 ? '어제' : n < 7 ? `${n}일 전` : fmtDay(dayKey(t));
  };
  // usMarket: true 인 일정은 전날(미국 날짜)이 주말·휴장이면 그 한국 아침은 쉰다(Seok's Paper·풍향계).
  const usClosed = (k) => {
    const us = dayKey(Date.parse(k + 'T12:00:00Z') - DAY);
    return [0, 6].includes(wdOf(us)) || ((state.cfg && state.cfg.usMarketClosed) || []).includes(us);
  };
  const occ = (sch, now, dir) => {
    for (let i = 0; i <= 12; i++) {
      const k = dayKey(now + dir * i * DAY);
      if (!sch.days.includes(wdOf(k))) continue;
      if (sch.usMarket && usClosed(k)) continue;
      const t = at(k, sch.time);
      if (dir < 0 ? t <= now : t > now) return t;
    }
    return null;
  };
  const nextQuarterEnd = (period) => {
    const [y, m] = period.split('-').map(Number);
    const nm = m + 3, ny = y + (nm > 12 ? 1 : 0), mm = ((nm - 1) % 12) + 1;
    const last = new Date(Date.UTC(ny, mm, 0)).getUTCDate();
    return `${ny}-${String(mm).padStart(2, '0')}-${last}`;
  };
  const cadText = (p) => {
    if (p.cad) return p.cad; // 일정을 읽을 수 없는 도구(잠긴 앱 등)는 적어 둔 주기 글을 그대로(예: "평일 밤 갱신")
    const s = p.schedule;
    if (s && s.every === 'quarter') return '분기마다';
    if (!s) return p.group === 'always' ? '언제든' : '';
    const d = s.days.slice().sort((a, b) => a - b);
    if (d.length === 7) return `매일 ${s.time}`;
    if (d.length === 1) return `매주 ${WD[d[0]]} ${s.time}`;
    const run = d.every((x, i) => !i || x === d[i - 1] + 1);
    return (run ? `${WD[d[0]]}~${WD[d[d.length - 1]]}` : d.map((x) => WD[x]).join('·')) + ' ' + s.time;
  };
  const greet = (now) => {
    const h = new Date(now + KST).getUTCHours();
    return h < 5 ? '늦은 밤이에요' : h < 11 ? '좋은 아침이에요' : h < 17 ? '좋은 오후예요' : h < 22 ? '좋은 저녁이에요' : '늦은 밤이에요';
  };

  /* ---------- 프로그램별 읽는 법 ---------- */
  const ADAPTERS = {
    // 목록 JSON에서 가장 최근 호를 고른다. 대부분의 프로그램은 이것으로 충분하다.
    async index(s) {
      const raw = await getJSON(s.index);
      let list = get(raw, s.list);
      if (!Array.isArray(list)) list = [];
      const now = Date.now(), dk = s.dateKey || 'date';
      if (s.publishAt) list = list.filter((e) => !e[s.publishAt] || pubMs(e[s.publishAt]) <= now);
      const byNo = s.stackBy === 'no'; // 여러 호를 늘어놓을 때는 번호 큰 순(개정판 날짜가 바뀌어도 순서가 그대로)
      list = list.filter((e) => e && e[dk]).sort((a, b) => byNo
        ? (+b.no || 0) - (+a.no || 0) || String(b[dk]).localeCompare(String(a[dk]))
        : String(b[dk]).localeCompare(String(a[dk])) || (+b.no || 0) - (+a.no || 0));
      const e = list[s.pick || 0];
      if (!e) return s.pick ? { key: null, absent: true } : { key: null, empty: true, count: 0 };
      const ctx = { ...e };
      // 예: "lookup": {"cat": {"list": "categories", "key": "id", "field": "category"}} → {cat.name}
      Object.entries(s.lookup || {}).forEach(([name, L]) => {
        const arr = get(raw, L.list);
        ctx[name] = Array.isArray(arr) ? arr.find((x) => x && x[L.key || 'id'] === e[L.field]) || {} : {};
      });
      if (s.detail) { try { ctx.d = await getJSON(fill(s.detail, ctx)); } catch (err) { ctx.d = {}; } }
      let title = pick(s.title, ctx);
      if (s.cut && title.includes(s.cut)) title = title.split(s.cut)[0];
      const summary = await summaryOf(s, ctx);
      const date = String(e[dk]).slice(0, 10);
      const label = fill(s.label, ctx);
      return {
        key: date + '|' + (label || ''),
        date, label, title, summary,
        cover: s.cover ? abs(fill(s.cover, ctx)) : null,
        svg: s.svg ? get(ctx, s.svg) : null,
        chip: s.chip ? fill(s.chip, ctx) : null,
        count: list.length,
        publishedAt: s.publishAt && e[s.publishAt] ? pubMs(e[s.publishAt]) : null,
        link: s.link ? abs(fill(s.link, ctx)) : null,
        // 종이 표지에 그림이 없을 때 그림 자리에 까는 글(부제·본문·아래 줄). 없으면 안 쓴다.
        deck: s.deck ? fill(s.deck, ctx) : null,
        body: s.body ? fill(s.body, ctx) : null,
        foot: s.foot ? fill(s.foot, ctx) : null,
        ctx, // ai.js: read 주소의 {date}·{file} 채우기와 이 호 정보
      };
    },

    // Seoks 증시 풍향계: 점수 계기판을 표지로 그린다.
    async 'seoks-wind'(s) {
      const [w, lt] = await Promise.all([getJSON(s.wind), getJSON(s.latest).catch(() => ({}))]);
      let i = w.w.length - 1;
      while (i >= 0 && (w.w[i] == null || isNaN(w.w[i]))) i--;
      if (i < 0) throw new Error('풍향계 값 없음');
      const score = +w.w[i];
      const marketDate = w.dates[i + (w.dates.length - w.w.length)];
      const zone = (w.zones || []).filter((z) => score >= z.from).pop() || {};
      let c = null;
      try { c = await getJSON(fill(s.comment, { date: lt.date || marketDate })); } catch (err) { /* 코멘트 없이도 표지는 그린다 */ }
      const wc = (c && c.wind) || {};
      const g = lt.generated && String(lt.generated).match(/(\d{4}-\d\d-\d\d)\D+(\d\d:\d\d)/);
      const [, mm, dd] = marketDate.split('-').map(Number);
      return {
        key: marketDate,
        ctx: { date: lt.date || marketDate },
        date: g ? g[1] : marketDate,
        label: `미국 ${mm}/${dd} 마감`,
        dateText: '',
        title: wc.verdict || wc.headline || [zone.name, zone.act].filter(Boolean).join(' · '),
        summary: (c && c.summary) || '',
        publishedAt: g ? at(g[1], g[2]) : null,
        wind: { score, zone, zones: w.zones || [], spark: w.w.slice(Math.max(0, i - 59), i + 1).map(Number) },
      };
    },

    // 구루 13F: 가장 최근 공시 분기와 그 분기에 많이 산·판 종목(ETF 제외, 사이트와 같은 순위).
    async guru13f(s) {
      const [st, ko] = await Promise.all([getJSON(s.stats), getJSON(s.names).catch(() => [])]);
      const info = st.find((x) => x.sec === 'info') || {};
      const q = st.filter((x) => x.sec === 'quarter').pop() || {};
      const period = info.latest || q.p;
      if (!period) throw new Error('분기 정보 없음');
      const KO = {}; (Array.isArray(ko) ? ko : []).forEach((x) => { if (x && x.k) KO[x.k] = x.ko; });
      const row = (r) => ({ t: r[0], n: KO[r[0]] || '', v: +r[3], c: +r[4] });
      const buys = (q.buy10 || []).slice(0, 4).map(row), sells = (q.sell10 || []).slice(0, 3).map(row);
      const [y, mo] = period.split('-').map(Number), qn = Math.ceil(mo / 3);
      const pub = Date.parse(period + 'T00:00:00+09:00') + (s.lagDays || 45) * DAY; // 13F 공시 기한
      const px = info.price_asof ? info.price_asof.split('-').map(Number) : null;
      const nm = (x) => (x ? x.n || x.t : '');
      return {
        key: period, period, date: dayKey(pub), publishedAt: pub,
        label: `${y}년 ${qn}분기`,
        dateText: `공시 기준일 ${y}.${mo}.${+(period.split('-')[2] || 0) || ''}.`,   // 12/10 석스님 결정 ④ — 13F 분기 말(보유 기준일)
        title: buys[0] && sells[0] ? `가장 많이 산 ${nm(buys[0])}, 가장 많이 판 ${nm(sells[0])}` : '',
        summary: info.summary || '', // 13F 앱이 stats.json info 줄에 직접 쓴 요약
        guru: { buys, sells, n: info.gurus_n || 0, qlabel: `${y}년 ${qn}분기` },
      };
    },

    // Seok's Stock: 호가 없는 도구. 그 앱의 시세 파일로 대표 백테스트(기준 종목, 시작일부터 배당 재투자)를 계산해 표지에 쓴다.
    async stock(s) {
      const meta = await getJSON(s.meta);
      const upd = meta.updated ? Date.parse(meta.updated) : null;
      let bt = null;
      try {
        const o = await getJSON(fill(s.px, { k: s.bench }));
        const ymd = (v) => { const t = String(v).replace(/-/g, ''); return Date.UTC(+t.slice(0, 4), +t.slice(4, 6) - 1, +t.slice(6, 8)); };
        const n = o.c.length, day = new Array(n);
        day[0] = ymd(o.d0);
        for (let i = 1; i < n; i++) day[i] = day[i - 1] + o.dd[i - 1] * DAY;
        const div = new Float64Array(n), pos = new Map(day.map((d, i) => [d, i]));
        (o.dv || []).forEach(([d, a]) => { const i = pos.get(ymd(d)); if (i !== undefined) div[i] += a; });
        const tr = new Float64Array(n); tr[0] = o.c[0];
        for (let i = 1; i < n; i++) { const b = o.c[i - 1] > div[i] ? o.c[i - 1] - div[i] : o.c[i - 1]; tr[i] = tr[i - 1] * o.c[i] / b; }
        const st = Math.max(0, day.findIndex((d) => d >= ymd(s.start || o.d0)));
        const step = Math.max(1, Math.floor((n - st) / 90)), pts = [];
        for (let i = st; i < n; i += step) pts.push([day[i], tr[i] / tr[st]]);
        pts.push([day[n - 1], tr[n - 1] / tr[st]]);
        bt = { x: tr[n - 1] / tr[st], from: day[st], to: day[n - 1], pts };
      } catch (err) { bt = null; }
      const y0 = bt ? new Date(bt.from).getUTCFullYear() : '';
      const times = bt ? (bt.x >= 10 ? Math.round(bt.x) : bt.x.toFixed(1)) : '';
      return {
        key: null,
        label: meta.fetched ? `종목 ${meta.fetched}개` : '',
        dateText: upd ? `시세 ${fmtDay(dayKey(upd))} 갱신` : '',
        title: bt ? `${y0}년 ${s.benchName || s.bench}에 넣은 돈은 지금 ${times}배` : '',
        summary: s.summary || '',
        stock: bt ? { ...bt, times, bench: s.bench, benchName: s.benchName || s.bench } : null,
        status: upd ? (Date.now() - upd > 4 * DAY
          ? { cls: 'late', text: `시세 갱신이 늦어지고 있어요 · 마지막 ${fmtDay(dayKey(upd))}` }
          : { cls: 'ok', text: `시세 ${fmtWhen(upd, Date.now())} 갱신 · 매일 자동` }) : null,
      };
    },

    // Seok's Picker(예전 이름 Seok's Chart, 주소 /chart/): 호가 없는 도구. 매일 코드가 쓰는 오늘의 TOP10(data/top10.json)으로 종가 기준 후보 수·종목·시장 상태를 표지에 쓴다.
    // 앱 화면은 지금 가격(15~30분 지연)으로 한 번 더 거르므로 개수가 다를 수 있다 → 카드엔 '종가 판정'이라고 적는다.
    async chart(s) {
      const d = await getJSON(s.top10);
      const pool = Array.isArray(d.pool) ? d.pool : [];
      const by = new Map(pool.map((z) => [z.t, z]));
      const picks = (d.picks_close || []).map((t) => by.get(t)).filter(Boolean);
      const k = (d.rule && d.rule.atr_k) || 1;
      const near = picks.length ? [] : pool
        .filter((z) => z.buy && z.buy[0] != null && z.atr)
        .map((z) => ({ ...z, gap: ((z.buy[0] + k * z.atr) / z.close - 1) * 100 }))
        .filter((z) => z.gap < 0) // 값이 매수 자리보다 위에 있는 후보만(얼마나 내려와야 하나)
        .sort((a, b) => b.gap - a.gap).slice(0, 3);
      const m = d.market || {}, tn = m.turn || {};
      const made = d.made ? Date.parse(d.made) : null;
      const asof = d.asof || (m.asof || '');
      const [, mm, dd] = asof.split('-').map(Number);
      const n = picks.length, tk = picks.slice(0, 3).map((z) => z.t).join('·');
      return {
        key: null,
        label: `시총 상위 100${m.state ? ' · 시장 ' + m.state : ''}`,
        dateText: mm ? `미국 ${mm}/${dd} 종가 판정` : '',
        title: n ? `오늘 살 만한 종목 ${n}개, ${tk}${n > 3 ? ' 등' : ''}` : '오늘은 살 만한 종목이 없다',
        summary: s.summary || '',
        chart: { n, picks, near, asof: mm ? `${mm}/${dd}` : '', state: m.state || '', top: tn.top_score, band: tn.top_band || '', exp: tn.exposure },
        status: made ? (Date.now() - made > 5 * DAY
          ? { cls: 'late', text: `판정 갱신이 늦어지고 있어요 · 마지막 ${fmtDay(dayKey(made))}` }
          : { cls: 'ok', text: `판정 ${fmtWhen(made, Date.now())} 갱신 · 화~토 자동` }) : null,
      };
    },

    // 발행 주기가 없는 것(게임·도구): 적어 둔 그대로.
    async static(s) {
      return { key: null, label: s.label, title: s.title, summary: s.summary || '', cover: s.cover ? abs(s.cover) : null, icon: s.icon ? abs(s.icon) : null };
    },

    // 앞으로 만드는 프로그램용 표준: 저장소에 hub.json 하나만 두면 된다(README 참고).
    async hub(s) {
      const d = await getJSON(s.feed);
      const base = new URL(abs(s.feed), location.href);
      const rel = (u) => (u ? new URL(u, base).href : null);
      return { key: d.key || d.date, date: d.date, label: d.label, title: d.title, summary: d.summary || '', cover: rel(d.cover) || (s.cover ? abs(s.cover) : null), link: rel(d.link), publishedAt: d.publishedAt ? Date.parse(d.publishedAt) : null };
    },
  };

  /* ---------- 표지 ---------- */
  const safeSVG = (str) => {
    if (!str || typeof str !== 'string') return null;
    try {
      const doc = new DOMParser().parseFromString(str, 'image/svg+xml');
      const svg = doc.documentElement;
      if (!svg || svg.nodeName.toLowerCase() !== 'svg' || doc.querySelector('parsererror')) return null;
      svg.querySelectorAll('script,foreignObject,iframe').forEach((n) => n.remove());
      [svg, ...svg.querySelectorAll('*')].forEach((n) => [...n.attributes].forEach((a) => {
        if (/^on/i.test(a.name) || /^\s*javascript:/i.test(a.value)) n.removeAttribute(a.name);
      }));
      svg.removeAttribute('width'); svg.removeAttribute('height');
      svg.setAttribute('preserveAspectRatio', 'xMidYMid slice');
      return document.importNode(svg, true);
    } catch (err) { return null; }
  };

  const windSVG = (W) => {
    const { score, zone, zones, spark } = W;
    const cx = 150, cy = 182, r = 98;
    const pt = (v, rr) => { const a = Math.PI * (1 - Math.max(0, Math.min(100, v)) / 100); return [cx + rr * Math.cos(a), cy - rr * Math.sin(a)]; };
    const arc = (a, b) => { const [x1, y1] = pt(a, r), [x2, y2] = pt(b, r); return `M${x1.toFixed(1)} ${y1.toFixed(1)}A${r} ${r} 0 0 1 ${x2.toFixed(1)} ${y2.toFixed(1)}`; };
    const segs = zones.map((z, k) => {
      const last = k === zones.length - 1;
      return `<path d="${arc(z.from + (k ? 0.8 : 0), (last ? 100 : zones[k + 1].from - 0.8))}" stroke="${esc(z.color)}" stroke-width="20" fill="none" opacity="${z === zone ? 1 : 0.38}"/>`;
    }).join('');
    const [nx, ny] = pt(score, r - 16);
    const lo = Math.min(...spark, 40) - 2, hi = Math.max(...spark, 60) + 2;
    const sx = (k) => 30 + (240 * k) / Math.max(1, spark.length - 1);
    const sy = (v) => 352 - ((v - lo) / (hi - lo)) * 46;
    const line = spark.map((v, k) => `${k ? 'L' : 'M'}${sx(k).toFixed(1)} ${sy(v).toFixed(1)}`).join('');
    const shown = Number.isInteger(score) ? score : score.toFixed(1);
    const col = esc(zone.color || '#94a3b8');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="풍향계 ${shown}점 ${esc(zone.name || '')}">
      <defs><linearGradient id="wbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d3363"/><stop offset="1" stop-color="#0b1530"/></linearGradient></defs>
      <rect width="300" height="400" fill="url(#wbg)"/>
      <text x="22" y="42" fill="#fff" font-size="22" font-weight="800" letter-spacing="-.5">증시 풍향계</text>
      <text x="22" y="62" fill="#9fb3d9" font-size="12">Seoks · 심리 60 : 유동성 40</text>
      <path d="${arc(0, 100)}" stroke="#ffffff" stroke-opacity=".06" stroke-width="20" fill="none"/>
      ${segs}
      <line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/>
      <circle cx="${cx}" cy="${cy}" r="8" fill="#fff"/>
      <text x="${cx}" y="${cy + 50}" fill="#fff" font-size="46" font-weight="800" text-anchor="middle" letter-spacing="-1">${shown}</text>
      <rect x="${cx - 46}" y="${cy + 62}" width="92" height="24" rx="12" fill="${col}"/>
      <text x="${cx}" y="${cy + 79}" fill="#0b1530" font-size="13" font-weight="800" text-anchor="middle">${esc([zone.name, zone.act].filter(Boolean).join(' · '))}</text>
      <text x="30" y="296" fill="#9fb3d9" font-size="11">최근 석 달</text>
      <rect x="30" y="${sy(55).toFixed(1)}" width="240" height="${(sy(45) - sy(55)).toFixed(1)}" fill="#fff" opacity=".06"/>
      <path d="${line}" stroke="#cddcff" stroke-width="1.8" fill="none" stroke-linejoin="round"/>
      <circle cx="${sx(spark.length - 1).toFixed(1)}" cy="${sy(score).toFixed(1)}" r="4" fill="${col}" stroke="#0b1530" stroke-width="1.5"/>
      <text x="22" y="384" fill="#6f84ad" font-size="10.5">45~55 무풍 · 55 위 순풍 · 45 아래 역풍</text>
    </svg>`;
  };

  // 구구탑: 99층 탑을 오르는 모험 이야기 표지. 열린 층은 불이 켜지고, 그 위는 구름 속에 잠겨 있다.
  const towerSVG = (c) => {
    const total = c.total || 99, reached = Math.max(1, c.reached || 1), F = c.floors || [];
    const hs = [32, 30, 28, 23, 19, 16, 13, 11, 9];
    const stars = [[24,22,1.2],[58,46,.9],[92,18,1.1],[214,26,1],[252,52,1.3],[276,18,.8],[40,96,.8],[268,104,1],[18,150,1],[284,160,.9],[70,130,.7],[236,138,.7]];
    const P = [];
    let y = 364, w = 140, here = null;
    hs.forEach((h, i) => {
      const k = i + 1, top = y - h, x = 150 - w / 2, lit = k <= reached;
      const f = F.find((o) => o.n === k) || {};
      const body = lit ? (f.color || '#ffd54a') : '#5d4c9c';
      P.push(`<rect x="${x}" y="${top}" width="${w}" height="${h - 2}" rx="3" fill="${esc(body)}" stroke="#24174d" stroke-width="2"${lit ? '' : ' opacity=".8"'}/>`);
      P.push(`<rect x="${x - 4}" y="${top - 3}" width="${w + 8}" height="5" rx="2" fill="${lit ? '#fff1c1' : '#7f70bd'}" stroke="#24174d" stroke-width="1.4"/>`);
      const nw = Math.max(1, Math.round(w / 30)), ww = Math.max(3, h * 0.3);
      for (let j = 0; j < nw; j++) {
        const wx = x + (w / nw) * (j + 0.5) - ww / 2;
        P.push(`<rect x="${wx.toFixed(1)}" y="${(top + h * 0.28).toFixed(1)}" width="${ww.toFixed(1)}" height="${(ww * 1.25).toFixed(1)}" rx="1.5" fill="${lit ? '#fff8cf' : '#33276a'}"${lit ? ' filter="url(#tg)"' : ''}/>`);
      }
      if (k === reached + 1) P.push(`<text x="150" y="${(top + h * 0.78).toFixed(1)}" fill="#e9e2ff" font-size="${Math.round(h * 0.7)}" font-weight="900" text-anchor="middle" opacity=".85">?</text>`);
      if (k === reached) here = { top, right: x + w, f, k };
      y = top - 3; w -= k < 3 ? 12 : 13;
    });
    const spireBase = y;
    const flag = here ? `<line x1="${here.right - 6}" y1="${here.top - 2}" x2="${here.right - 6}" y2="${here.top - 24}" stroke="#24174d" stroke-width="2"/>
      <path d="M${here.right - 6} ${here.top - 24}l16 5-16 5z" fill="#ff5d73" stroke="#24174d" stroke-width="1.2"/>
      <g transform="translate(${Math.min(here.right + 10, 176)},${here.top - 64})">
        <path d="M0 0h112a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8H24l-12 10 2-10H8a8 8 0 0 1-8-8V8a8 8 0 0 1 8-8z" fill="#fff" stroke="#24174d" stroke-width="1.6"/>
        <text x="10" y="16" fill="#ff5d73" font-size="10.5" font-weight="800">지금 여기!</text>
        <text x="10" y="31" fill="#24174d" font-size="10.5" font-weight="700">${esc(here.k + '층 ' + (here.f.short || here.f.name || ''))}</text>
      </g>` : '';
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '')} ${total}층 중 ${reached}층까지">
      <defs>
        <linearGradient id="tsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#170f3d"/><stop offset=".45" stop-color="#4a2fa0"/><stop offset=".78" stop-color="#b65fd2"/><stop offset="1" stop-color="#ffa3c2"/></linearGradient>
        <linearGradient id="tgold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff6c4"/><stop offset="1" stop-color="#ffc23d"/></linearGradient>
        <radialGradient id="thalo"><stop offset="0" stop-color="#fff3b0" stop-opacity=".9"/><stop offset="1" stop-color="#fff3b0" stop-opacity="0"/></radialGradient>
        <filter id="tg" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>
      <rect width="300" height="400" fill="url(#tsky)"/>
      ${stars.map(([x, yy, r]) => `<circle cx="${x}" cy="${yy}" r="${r}" fill="#fff" opacity=".85"/>`).join('')}
      <path d="M252 70a16 16 0 1 0 12 26a13 13 0 1 1-12-26z" fill="#fff4c9" opacity=".9"/>
      <text x="150" y="36" fill="#ffe7a3" font-size="11.5" font-weight="700" text-anchor="middle" letter-spacing="2">${esc(c.kicker || '')}</text>
      <text x="150" y="84" fill="url(#tgold)" stroke="#2a1a5e" stroke-width="6" paint-order="stroke" stroke-linejoin="round" font-size="50" font-weight="900" text-anchor="middle" letter-spacing="-1">${esc(c.title || '')}</text>
      <circle cx="150" cy="${spireBase - 40}" r="26" fill="url(#thalo)"/>
      <path d="M144 ${spireBase} L150 ${spireBase - 30} L156 ${spireBase} Z" fill="#7f70bd" stroke="#24174d" stroke-width="1.4"/>
      <path d="M150 ${spireBase - 52}l4.4 9 9.9 1.4-7.2 7 1.7 9.8-8.8-4.6-8.8 4.6 1.7-9.8-7.2-7 9.9-1.4z" fill="#ffd84a" stroke="#24174d" stroke-width="1.5" filter="url(#tg)"/>
      <text x="150" y="${spireBase - 37}" fill="#24174d" font-size="7.5" font-weight="900" text-anchor="middle">${total}</text>
      ${P.join('')}
      <g fill="#fff" opacity=".55"><ellipse cx="96" cy="${spireBase + 54}" rx="46" ry="9"/><ellipse cx="206" cy="${spireBase + 62}" rx="52" ry="10"/><ellipse cx="150" cy="${spireBase + 70}" rx="40" ry="7"/></g>
      ${flag}
      <g fill="#fff"><ellipse cx="40" cy="372" rx="58" ry="20"/><ellipse cx="128" cy="380" rx="64" ry="20"/><ellipse cx="224" cy="374" rx="70" ry="22"/><ellipse cx="292" cy="382" rx="40" ry="18"/><rect x="0" y="380" width="300" height="20"/></g>
      <g transform="translate(150 380)">
        <path d="M-104 -11h208l-8 11 8 11h-208l8-11z" fill="#3a2477" stroke="#ffd84a" stroke-width="1.5"/>
        <text y="4.5" fill="#fff" font-size="12" font-weight="800" text-anchor="middle">${total}층 중 ${reached}층까지 열렸어요</text>
      </g>
    </svg>`;
  };

  // 구루 13F 표지: 이번 분기에 많이 산 종목(빨강)과 많이 판 종목(파랑)을 막대로.
  const guruSVG = (G, c) => {
    const all = [...G.buys, ...G.sells].map((r) => Math.abs(r.v));
    const max = Math.max(1, ...all);
    const eok = (v) => { const a = Math.abs(v) / 1e8; return (v < 0 ? '−' : '+') + (a >= 10 ? Math.round(a) : a.toFixed(1)) + '억'; };
    const rows = (list, y0, col) => list.map((r, i) => {
      const y = y0 + i * 30, w = Math.max(6, (Math.abs(r.v) / max) * 112);
      return `<text x="22" y="${y + 12}" fill="#0b0b0b" font-size="13" font-weight="800">${esc(r.t)}</text>
        <text x="22" y="${y + 25}" fill="#898781" font-size="9.5">${esc(r.n)}</text>
        <rect x="112" y="${y + 4}" width="${w.toFixed(1)}" height="13" rx="3" fill="${col}"/>
        <text x="${(116 + w).toFixed(1)}" y="${y + 14.5}" fill="${col}" font-size="11" font-weight="800">${eok(r.v)}</text>
        <text x="280" y="${y + 14.5}" fill="#898781" font-size="10.5" text-anchor="end">${r.c}곳</text>`;
    }).join('');
    const yb = 120, ys = yb + G.buys.length * 30 + 30;
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(G.qlabel)} 구루 13F">
      <rect width="300" height="400" fill="#fbfaf6"/>
      <rect x="0" y="0" width="300" height="6" fill="#0b0b0b"/>
      <text x="22" y="36" fill="#c42f2e" font-size="11" font-weight="800" letter-spacing="1.5">${esc(c.kicker || '13F TRACKER')}</text>
      <text x="22" y="66" fill="#0b0b0b" font-size="27" font-weight="900" letter-spacing="-1">${esc(c.mast || '')}</text>
      <text x="22" y="88" fill="#52514e" font-size="12" font-weight="600">${esc(G.qlabel)} · 구루 ${G.n}곳</text>
      <line x1="22" y1="100" x2="278" y2="100" stroke="#0b0b0b" stroke-width="1.2"/>
      <text x="22" y="${yb - 4}" fill="#c42f2e" font-size="11" font-weight="800">▲ 많이 산 종목</text>
      ${rows(G.buys, yb + 2, '#e34948')}
      <text x="22" y="${ys - 4}" fill="#2a78d6" font-size="11" font-weight="800">▼ 많이 판 종목</text>
      ${rows(G.sells, ys + 2, '#2a78d6')}
      <text x="22" y="388" fill="#898781" font-size="9.5">금액 = 구루들이 사고판 합계(달러) · N곳 = 사고판 구루 수 · ETF 제외</text>
    </svg>`;
  };

  // Seok's Stock 표지: 앱처럼 어두운 바탕에 대표 백테스트(배당 재투자) 곡선, 로그 눈금.
  const stockSVG = (B) => {
    const X0 = 24, X1 = 276, Y0 = 344, Y1 = 196;
    const lv = B.pts.map(([, v]) => Math.log(v)), lo = Math.min(0, ...lv), hi = Math.max(...lv);
    const t0 = B.pts[0][0], t1 = B.pts[B.pts.length - 1][0];
    const sx = (t) => X0 + (X1 - X0) * (t - t0) / Math.max(1, t1 - t0);
    const sy = (v) => Y0 - (Y0 - Y1) * (Math.log(v) - lo) / Math.max(1e-9, hi - lo);
    const line = B.pts.map(([t, v], i) => `${i ? 'L' : 'M'}${sx(t).toFixed(1)} ${sy(v).toFixed(1)}`).join('');
    const area = `${line}L${X1} ${Y0}L${X0} ${Y0}Z`;
    const yA = new Date(t0).getUTCFullYear(), yB = new Date(t1).getUTCFullYear();
    const ticks = [];
    for (let y = Math.ceil(yA / 10) * 10; y < yB; y += 10) ticks.push(y);
    const tk = ticks.map((y) => { const x = sx(Date.UTC(y, 0, 1)); return `<line x1="${x.toFixed(1)}" y1="${Y1 - 6}" x2="${x.toFixed(1)}" y2="${Y0}" stroke="#ffffff" stroke-opacity=".07"/><text x="${x.toFixed(1)}" y="${Y0 + 16}" fill="#7d8a8c" font-size="10" text-anchor="middle">${y}</text>`; }).join('');
    const ex = sx(t1), ey = sy(B.pts[B.pts.length - 1][1]);
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(B.benchName)} ${yA}년부터 ${B.times}배">
      <defs><linearGradient id="sbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#14201f"/><stop offset="1" stop-color="#0b1112"/></linearGradient>
        <linearGradient id="sar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#19c3a6" stop-opacity=".45"/><stop offset="1" stop-color="#19c3a6" stop-opacity="0"/></linearGradient></defs>
      <rect width="300" height="400" fill="url(#sbg)"/>
      <rect x="22" y="26" width="26" height="26" rx="7" fill="#00756b"/>
      <path d="M28 44l5-6 4 3 6-8" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="56" y="45" fill="#fff" font-size="19" font-weight="800" letter-spacing="-.4">Seok's Stock</text>
      <text x="22" y="74" fill="#8fa3a5" font-size="11.5">백테스트 · 목표·노후 · 내 자산</text>
      <text x="22" y="122" fill="#9fb5b6" font-size="12">${yA}년 1월 ${esc(B.benchName)}에 넣은 돈은</text>
      <text x="22" y="168" fill="#2ee0bf" font-size="44" font-weight="900" letter-spacing="-1.5">${esc(B.times)}배</text>
      <text x="${22 + String(B.times).length * 25 + 40}" y="168" fill="#9fb5b6" font-size="12">${yB}년 지금</text>
      ${tk}
      <path d="${area}" fill="url(#sar)"/>
      <path d="${line}" stroke="#2ee0bf" stroke-width="2" fill="none" stroke-linejoin="round"/>
      <circle cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="4" fill="#2ee0bf" stroke="#0b1112" stroke-width="2"/>
      <text x="22" y="384" fill="#5f6e70" font-size="9.5">배당 재투자 · 달러 기준 · 과거 성과는 미래를 보장하지 않아요</text>
    </svg>`;
  };

  // 결 표지: 한지 바탕에 오행 색 물결선이 왼쪽 아래에서 오른쪽 위로 흐르고, 옹이(동심 고리)에서 휘어 돈다(결 앱의 og 그림과 같은 느낌).
  // 늘 같은 그림이 나오도록 씨앗을 고정한 난수로 그린다.
  const smooth = (pts) => pts.reduce((d, p, i) => {
    if (!i) return `M${p[0].toFixed(1)} ${p[1].toFixed(1)}`;
    const p0 = pts[i - 2] || pts[i - 1], p1 = pts[i - 1], p3 = pts[i + 1] || p;
    return d + `C${(p1[0] + (p[0] - p0[0]) / 6).toFixed(1)} ${(p1[1] + (p[1] - p0[1]) / 6).toFixed(1)} ${(p[0] - (p3[0] - p1[0]) / 6).toFixed(1)} ${(p[1] - (p3[1] - p1[1]) / 6).toFixed(1)} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`;
  }, '');
  const gyeolSVG = (c) => {
    let s = 20261123;
    const R = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    const COL = ['#E0583F', '#2E5A8C', '#C69447', '#B9654A', '#E0583F', '#5C7FA8', '#3F8F5E', '#9AA3B2', '#B9654A', '#26221D'];
    const knots = [[196, 214, 34], [118, 300, 26], [246, 120, 24]];
    const lines = [];
    for (let i = 0; i < 22; i++) {
      const y0 = 150 + i * 12.5 + (R() - 0.5) * 10, slope = 0.32 + R() * 0.22;
      const a = 4 + R() * 12, f = 0.6 + R() * 1.1, ph = R() * 6.28, a2 = R() * 5, ph2 = R() * 6.28;
      const pts = [];
      for (let x = -20; x <= 320; x += 17) {
        let y = y0 - slope * x + a * Math.sin((x / 300) * 6.28 * f + ph) + a2 * Math.sin((x / 300) * 15 + ph2);
        for (const [kx, ky, kr] of knots) {
          const dx = x - kx, dy = y - ky, d2 = dx * dx + dy * dy;
          if (d2 < (kr * 3.2) ** 2) y += (dy >= 0 ? 1 : -1) * kr * 0.9 * Math.exp(-d2 / (2 * (kr * 1.15) ** 2));
        }
        pts.push([x, y]);
      }
      const w = i % 7 === 3 ? 3.2 : 0.8 + R() * 1.6, op = 0.32 + R() * 0.55;
      lines.push(`<path d="${smooth(pts)}" stroke="${COL[i % COL.length]}" stroke-width="${w.toFixed(2)}" stroke-opacity="${op.toFixed(2)}"/>`);
    }
    const rings = knots.map(([x, y, r], k) => [0.32, 0.62, 0.95].map((t) =>
      `<ellipse cx="${x}" cy="${y}" rx="${(r * t * 0.62).toFixed(1)}" ry="${(r * t * 0.36).toFixed(1)}" stroke="${k === 1 ? '#2E5A8C' : '#E0583F'}" stroke-opacity=".6" stroke-width="1.3"/>`).join('')).join('');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '결')} 표지">
      <defs><linearGradient id="gpaper" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F5F0E5"/><stop offset="1" stop-color="#EDE4D2"/></linearGradient>
        <linearGradient id="gfade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#F3EEE2" stop-opacity=".92"/><stop offset=".62" stop-color="#F3EEE2" stop-opacity=".55"/><stop offset="1" stop-color="#F3EEE2" stop-opacity="0"/></linearGradient></defs>
      <rect width="300" height="400" fill="url(#gpaper)"/>
      <g fill="none" stroke-linecap="round">${lines.join('')}${rings}</g>
      <rect x="0" y="22" width="220" height="150" fill="url(#gfade)"/>
      <text x="24" y="122" fill="#26221D" font-family="'Noto Serif KR','AppleMyungjo',serif" font-size="98" font-weight="900" letter-spacing="-2">${esc(c.title || '결')}</text>
      <text x="26" y="156" fill="#26221D" font-family="'Noto Serif KR','AppleMyungjo',serif" font-size="16" font-weight="900">${esc(c.sub || '')}</text>
      <rect x="0" y="362" width="300" height="38" fill="#F2ECDF" opacity=".86"/>
      <text x="24" y="386" fill="#6E5D3E" font-size="11" font-weight="600">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 모둠결 표지: 칠판에 분필로 1~4조를 그린다. 조마다 역할(말문·계획·아이디어·잇기·중심)이 고르게 섞인 학생 넷.
  const modumSVG = (c) => {
    const ROLE = { 말문: '#F2A69C', 계획: '#A9CCE6', 아이디어: '#F2D46B', 잇기: '#BFE0A8', 중심: '#EEF1E8' };
    const teams = c.teams || [['말문', '계획', '아이디어', '잇기'], ['중심', '아이디어', '말문', '계획'], ['잇기', '중심', '계획', '아이디어'], ['말문', '잇기', '중심', '계획']];
    const box = teams.slice(0, 4).map((t, i) => {
      const x = 26 + (i % 2) * 128, y = 126 + Math.floor(i / 2) * 108;
      const kids = t.slice(0, 4).map((r, j) => {
        const cx = x + 34 + (j % 2) * 52, cy = y + 38 + Math.floor(j / 2) * 36;
        return `<circle cx="${cx}" cy="${cy}" r="10.5" fill="${ROLE[r] || '#EEF1E8'}" fill-opacity=".9"/>
          <path d="M${cx - 6} ${cy - 1}q3-3.4 6 0t6 0M${cx - 6} ${cy + 3.4}q3-3.4 6 0t6 0" stroke="#2D4B3F" stroke-width="1.3" fill="none" stroke-linecap="round"/>
          <text x="${cx}" y="${cy + 21}" fill="#EEF1E8" fill-opacity=".7" font-size="8.6" text-anchor="middle">${esc(r)}</text>`;
      }).join('');
      return `<rect x="${x}" y="${y}" width="120" height="100" rx="10" fill="none" stroke="#EEF1E8" stroke-opacity=".55" stroke-width="1.6" stroke-dasharray="5 3.5"/>
        <text x="${x + 10}" y="${y + 18}" fill="#F2D46B" font-size="12" font-weight="800">${i + 1}조</text>${kids}`;
    }).join('');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '모둠결')} 표지">
      <defs><linearGradient id="mboard" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#335446"/><stop offset="1" stop-color="#233C32"/></linearGradient></defs>
      <rect width="300" height="400" fill="#A7ACA4"/>
      <rect x="9" y="9" width="282" height="362" rx="5" fill="url(#mboard)"/>
      <g stroke="#EEF1E8" stroke-opacity=".06" stroke-width="16" stroke-linecap="round" fill="none"><path d="M40 330c60-14 120-10 200-22"/><path d="M190 60c30 4 60 0 84-8"/></g>
      <text x="28" y="44" fill="#F2D46B" font-size="11.5" font-weight="700" letter-spacing="1.5">${esc(c.kicker || '')}</text>
      <text x="26" y="84" fill="#EEF1E8" font-size="40" font-weight="800" letter-spacing="-1">${esc(c.title || '모둠결')}</text>
      <path d="M28 94c40-5 92-5 136 0" stroke="#F2D46B" stroke-width="2.4" fill="none" stroke-linecap="round"/>
      <text x="28" y="114" fill="#EEF1E8" fill-opacity=".72" font-size="12.5">${esc(c.sub || '')}</text>
      ${box}
      <text x="28" y="362" fill="#EEF1E8" fill-opacity=".72" font-size="11">${esc(c.foot || '')}</text>
      <rect x="0" y="371" width="300" height="29" fill="#8E938B"/>
      <rect x="0" y="371" width="300" height="4" fill="#B9BEB6"/>
      <rect x="46" y="380" width="26" height="7" rx="3.5" fill="#F4F4EE"/><rect x="82" y="381" width="18" height="6" rx="3" fill="#F2D46B"/>
      <rect x="208" y="377" width="46" height="13" rx="2.5" fill="#3B3F3C"/><rect x="208" y="377" width="46" height="5" rx="2" fill="#6E6A60"/>
    </svg>`;
  };

  // 오목 별빛 대모험 표지: 보랏빛 밤하늘과 별, 나무 오목판 위에 흑돌 다섯이 대각선으로 이어져 금빛으로 빛난다.
  const omokSVG = (c) => {
    let s = 5150;
    const R = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    const stars = Array.from({ length: 34 }, () => {
      const x = (R() * 300).toFixed(1), y = (R() * 150).toFixed(1), r = (0.6 + R() * 1.3).toFixed(2), o = (0.45 + R() * 0.5).toFixed(2);
      return `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" opacity="${o}"/>`;
    }).join('');
    const spark = (x, y, k, col) => `<path d="M${x} ${y - k}Q${x} ${y} ${x + k} ${y}Q${x} ${y} ${x} ${y + k}Q${x} ${y} ${x - k} ${y}Q${x} ${y} ${x} ${y - k}Z" fill="${col}"/>`;
    const X0 = 58, Y0 = 168, G = 23, P = (i) => X0 + i * G;
    let grid = '';
    for (let i = 0; i < 9; i++) grid += `<path d="M${P(0)} ${Y0 + i * G}H${P(8)}M${P(i)} ${Y0}V${Y0 + 8 * G}"/>`;
    const dots = [[2, 2], [6, 2], [4, 4], [2, 6], [6, 6]].map(([a, b]) => `<circle cx="${P(a)}" cy="${Y0 + b * G}" r="2.6" fill="#8A6230" opacity=".6"/>`).join('');
    const win = [[2, 6], [3, 5], [4, 4], [5, 3], [6, 2]];
    const black = [...win, [4, 6], [2, 3]], white = [[3, 3], [4, 5], [5, 4], [2, 4], [6, 5], [5, 6], [3, 6]];
    const stone = ([a, b], w) => `<circle cx="${P(a)}" cy="${Y0 + b * G}" r="10" fill="url(#${w ? 'ow' : 'ob'})" stroke="${w ? '#c9c6da' : '#000'}" stroke-width=".8"/>`;
    const [s0, s4] = [win[0], win[4]];
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '오목')} 표지">
      <defs>
        <linearGradient id="osky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E2270"/><stop offset=".45" stop-color="#6B4FE8"/><stop offset="1" stop-color="#F4C3DC"/></linearGradient>
        <radialGradient id="ob" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#6a6a78"/><stop offset=".55" stop-color="#1d1d24"/><stop offset="1" stop-color="#050507"/></radialGradient>
        <radialGradient id="ow" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset=".7" stop-color="#f1f0f8"/><stop offset="1" stop-color="#cfcce0"/></radialGradient>
        <linearGradient id="owood" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F6D597"/><stop offset="1" stop-color="#E5B56C"/></linearGradient>
      </defs>
      <rect width="300" height="400" fill="url(#osky)"/>
      ${stars}${spark(246, 46, 9, '#FFE38A')}${spark(214, 86, 5, '#fff')}${spark(268, 120, 6, '#FFE38A')}
      <text x="26" y="42" fill="#FFE38A" font-size="11.5" font-weight="700" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="24" y="96" fill="#fff" font-size="52" font-weight="900" letter-spacing="-1.5">${esc(c.title || '오목')}</text>
      <text x="26" y="130" fill="#fff" font-size="25" font-weight="800" letter-spacing="-.5">${esc(c.sub || '')}</text>
      <rect x="44" y="156" width="220" height="220" rx="16" fill="#3A2A86" opacity=".28"/>
      <rect x="40" y="150" width="220" height="220" rx="16" fill="url(#owood)" stroke="#C99A4E" stroke-width="2"/>
      <g stroke="#8A6230" stroke-opacity=".5" stroke-width="1.1">${grid}</g>${dots}
      <path d="M${P(s0[0])} ${Y0 + s0[1] * G}L${P(s4[0])} ${Y0 + s4[1] * G}" stroke="#FFD84D" stroke-width="26" stroke-opacity=".35" stroke-linecap="round"/>
      ${white.map((p) => stone(p, true)).join('')}${black.map((p) => stone(p, false)).join('')}
      <path d="M${P(s0[0])} ${Y0 + s0[1] * G}L${P(s4[0])} ${Y0 + s4[1] * G}" stroke="#FFE38A" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="1 7"/>
      ${spark(P(s4[0]) + 14, Y0 + s4[1] * G - 14, 8, '#FFE38A')}
      <text x="150" y="391" fill="#4B3A8F" font-size="11" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 칠교 놀이 섬 표지: 앱 첫 화면의 분홍→하늘→민트 파스텔 바탕, 무지개 조각 무늬(앱 기본 색) 칠교 일곱 조각이 정사각형으로 모였고
  // 평행사변형 한 조각만 빠져나와 기울어진 채 제자리(점선)로 돌아가는 중. 색은 앱의 rainbow 조각 색.
  const chilgyoSVG = (c) => {
    const U = 46, X0 = 58, Y0 = 158, C = ['#ff5f6d', '#4aa8ff', '#ffc53d', '#47d17a', '#b06cff', '#ff8a4c', '#25cfd6'];
    const pt = ([x, y]) => [X0 + x * U, Y0 + y * U];
    const shrink = (ps, k) => { const cx = ps.reduce((a, q) => a + q[0], 0) / ps.length, cy = ps.reduce((a, q) => a + q[1], 0) / ps.length; return ps.map(([x, y]) => [cx + (x - cx) * k, cy + (y - cy) * k]); };
    const poly = (ps, fill, extra = '') => `<path d="${shrink(ps.map(pt), 0.94).map(([x, y], i) => (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1)).join('')}Z" fill="${fill}" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"${extra}/>`;
    const P = [
      [[[0, 0], [4, 0], [2, 2]], C[0]], [[[0, 0], [2, 2], [0, 4]], C[1]], [[[2, 4], [4, 4], [4, 2]], C[2]],
      [[[2, 2], [3, 1], [3, 3]], C[3]], [[[2, 2], [3, 3], [2, 4], [1, 3]], C[4]], [[[1, 3], [2, 4], [0, 4]], C[6]],
    ];
    const para = [[3, 1], [4, 0], [4, 2], [3, 3]];
    const hole = `<path d="${para.map(pt).map(([x, y], i) => (i ? 'L' : 'M') + x + ' ' + y).join('')}Z" fill="#fff" fill-opacity=".55" stroke="#ff6fae" stroke-width="1.8" stroke-dasharray="4 4"/>`;
    const spark = (x, y, k, col) => `<path d="M${x} ${y - k}Q${x} ${y} ${x + k} ${y}Q${x} ${y} ${x} ${y + k}Q${x} ${y} ${x - k} ${y}Q${x} ${y} ${x} ${y - k}Z" fill="${col}"/>`;
    const [hx, hy] = pt([3.5, 1.5]);
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '칠교')} 표지">
      <defs><linearGradient id="cgsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd9ec"/><stop offset=".6" stop-color="#d8ecff"/><stop offset="1" stop-color="#e6fff4"/></linearGradient></defs>
      <rect width="300" height="400" fill="url(#cgsky)"/>
      <circle cx="252" cy="58" r="30" fill="#fff" opacity=".55"/><circle cx="272" cy="70" r="20" fill="#fff" opacity=".55"/>
      ${spark(236, 112, 7, '#ffc53d')}${spark(30, 150, 5, '#4aa8ff')}${spark(270, 138, 5, '#ff6fae')}
      <text x="26" y="42" fill="#ff5ea2" font-size="11.5" font-weight="800" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="24" y="98" fill="#3b3355" font-size="54" font-weight="900" letter-spacing="-1.5">${esc(c.title || '칠교')}</text>
      <text x="26" y="132" fill="#7a6f96" font-size="24" font-weight="800" letter-spacing="-.5">${esc(c.sub || '')}</text>
      <rect x="${X0 - 6}" y="${Y0 - 6}" width="${4 * U + 12}" height="${4 * U + 12}" rx="14" fill="#fff" opacity=".6"/>
      ${hole}${P.map(([ps, col]) => poly(ps, col)).join('')}
      <g transform="translate(${hx + 34} ${hy - 50}) rotate(-24)"><path d="${[[-.5, -.5], [.5, -1.5], [.5, .5], [-.5, 1.5]].map(([x, y], i) => (i ? 'L' : 'M') + (x * U * .94).toFixed(1) + ' ' + (y * U * .94).toFixed(1)).join('')}Z" fill="${C[5]}" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/></g>
      <path d="M${hx + 22} ${hy - 22}q-8 10 -14 16" stroke="#ff6fae" stroke-width="2" fill="none" stroke-linecap="round" stroke-dasharray="2 5"/>
      <text x="150" y="391" fill="#7a6f96" font-size="11" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 팔도유람 마블 표지: 앱 아이콘의 주황 바탕, 게임 판 그대로 40칸(모서리 출발·독도 탐사·지킴이 기금·KTX,
  // 변마다 도 넷씩 앱의 도 색 — 강원→충북→충남→전북→전남→경남·부산→경북→제주→서울·경기)을 돌고, 가운데 '더블' 주사위 둘,
  // 명소 칸 몇 곳에 깃발, 말 넷(최대 4명). 글자는 앱 테마 남색.
  const paldoSVG = (c) => {
    const X0 = 50, Y0 = 158, L = 200, K = 30, n = 9, w = (L - 2 * K) / n, ink = '#1b2a4a';
    const RC = { gw: '#3fae5a', cb: '#9acd32', cn: '#4fb6e8', jb: '#f2c230', jn: '#f08a24', gn: '#f06aa8', gb: '#9b6be0', jj: '#14a3a3', sg: '#e84a4a' };
    const sides = [['gw', 'gw', 'gw', 'gw', 'tm', 'cb', 'cb', 'cb', 'cb'], ['cn', 'cn', 'cn', 'cn', 'tm', 'jb', 'jb', 'jb', 'jb'],
      ['jn', 'jn', 'jn', 'jn', 'tm', 'gn', 'gn', 'gn', 'gn'], ['gb', 'gb', 'gb', 'gb', 'jj', 'sg', 'sg', 'sg', 'sg']];
    // 출발은 오른쪽 아래, 시계 반대 방향 없이 아래 변을 오른쪽→왼쪽, 왼쪽 변 아래→위, 위 변 왼쪽→오른쪽, 오른쪽 변 위→아래.
    const cell = (si, i) => {
      const t = K + (n - 1 - i) * w;
      if (si === 0) return [X0 + t, Y0 + L - K, w, K, 'b'];
      if (si === 1) return [X0, Y0 + t, K, w, 'l'];
      if (si === 2) return [X0 + K + i * w, Y0, w, K, 't'];
      return [X0 + L - K, Y0 + K + i * w, K, w, 'r'];
    };
    let tiles = '', flags = [];
    sides.forEach((row, si) => row.forEach((k, i) => {
      const [x, y, cw, ch, d] = cell(si, i);
      if (k === 'tm') { tiles += `<rect x="${(x + 1).toFixed(1)}" y="${(y + 1).toFixed(1)}" width="${(cw - 2).toFixed(1)}" height="${(ch - 2).toFixed(1)}" rx="2.5" fill="#fff6e8"/><text x="${(x + cw / 2).toFixed(1)}" y="${(y + ch / 2 + 3.5).toFixed(1)}" text-anchor="middle" font-size="10" fill="#c9701a" font-weight="900">?</text>`; return; }
      const band = 7;
      const bx = d === 'r' ? x : d === 'l' ? x + cw - band : x, by = d === 'b' ? y : d === 't' ? y + ch - band : y;
      const bw = d === 'l' || d === 'r' ? band : cw, bh = d === 't' || d === 'b' ? band : ch;
      tiles += `<rect x="${(x + 1).toFixed(1)}" y="${(y + 1).toFixed(1)}" width="${(cw - 2).toFixed(1)}" height="${(ch - 2).toFixed(1)}" rx="2.5" fill="#fff"/>` +
        `<rect x="${(bx + 1).toFixed(1)}" y="${(by + 1).toFixed(1)}" width="${(bw - 2).toFixed(1)}" height="${(bh - 2).toFixed(1)}" rx="2" fill="${k === 'jj' ? RC.jj : RC[k]}"/>`;
      if ((si === 0 && i === 2) || (si === 1 && i === 6) || (si === 2 && i === 3) || (si === 3 && i === 7)) flags.push([x + cw / 2, y + ch / 2, ['#e84a4a', '#3f7ee8', '#2fb36b', '#f2c230'][si]]);
    }));
    const corners = [[X0 + L - K, Y0 + L - K, '출발', '#ffe28a'], [X0, Y0 + L - K, '독도', '#bfe7ff'], [X0, Y0, '기금', '#ffd0e4'], [X0 + L - K, Y0, 'KTX', '#d9ccff']]
      .map(([x, y, t, f]) => `<rect x="${x + 1}" y="${y + 1}" width="${K - 2}" height="${K - 2}" rx="5" fill="${f}"/><text x="${x + K / 2}" y="${y + K / 2 + 3.5}" text-anchor="middle" font-size="9" font-weight="900" fill="${ink}">${t}</text>`).join('');
    const flag = ([x, y, col]) => `<g><path d="M${(x - 3).toFixed(1)} ${(y + 6).toFixed(1)}V${(y - 9).toFixed(1)}" stroke="${ink}" stroke-width="1.4" stroke-linecap="round"/><path d="M${(x - 3).toFixed(1)} ${(y - 9).toFixed(1)}l9 2.6l-9 2.8Z" fill="${col}" stroke="#fff" stroke-width=".8"/></g>`;
    const pawn = (x, y, col) => `<g><ellipse cx="${x}" cy="${y + 7}" rx="6" ry="2.2" fill="${ink}" opacity=".18"/><path d="M${x - 5} ${y + 7}Q${x} ${y - 4} ${x + 5} ${y + 7}Z" fill="${col}" stroke="#fff" stroke-width="1.2"/><circle cx="${x}" cy="${y - 4}" r="4.2" fill="${col}" stroke="#fff" stroke-width="1.2"/></g>`;
    const pips = { 3: [[-1, -1], [0, 0], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]] };
    const die = (cx, cy, r, v, rot) => `<g transform="rotate(${rot} ${cx} ${cy})"><rect x="${cx - r}" y="${cy - r + 3}" width="${2 * r}" height="${2 * r}" rx="${r * .32}" fill="${ink}" opacity=".15"/><rect x="${cx - r}" y="${cy - r}" width="${2 * r}" height="${2 * r}" rx="${r * .32}" fill="#fff" stroke="#f3d3b0" stroke-width="1.5"/>` +
      pips[v].map(([a, b]) => `<circle cx="${cx + a * r * .5}" cy="${cy + b * r * .5}" r="${r * .15}" fill="${v === 3 ? '#e84a4a' : ink}"/>`).join('') + '</g>';
    const spark = (x, y, k, col) => `<path d="M${x} ${y - k}Q${x} ${y} ${x + k} ${y}Q${x} ${y} ${x} ${y + k}Q${x} ${y} ${x - k} ${y}Q${x} ${y} ${x} ${y - k}Z" fill="${col}"/>`;
    const mx = X0 + L / 2, my = Y0 + L / 2;
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '팔도유람')} 표지">
      <defs><linearGradient id="pdbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb24a"/><stop offset="1" stop-color="#ff8a1f"/></linearGradient></defs>
      <rect width="300" height="400" fill="url(#pdbg)"/>
      <circle cx="262" cy="46" r="40" fill="#fff" opacity=".16"/><circle cx="24" cy="132" r="26" fill="#fff" opacity=".12"/>
      ${spark(240, 104, 8, '#fff3c4')}${spark(270, 128, 5, '#fff')}
      <text x="26" y="42" fill="#7a2f00" font-size="11.5" font-weight="800" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="24" y="98" fill="${ink}" font-size="50" font-weight="900" letter-spacing="-2">${esc(c.title || '팔도유람')}</text>
      ${c.sub ? `<text x="27" y="132" fill="#fff" font-size="24" font-weight="900" letter-spacing="-.5">${esc(c.sub)}</text>` : ''}
      <rect x="${X0 - 7}" y="${Y0 - 7 + 5}" width="${L + 14}" height="${L + 14}" rx="16" fill="#9a4200" opacity=".22"/>
      <rect x="${X0 - 7}" y="${Y0 - 7}" width="${L + 14}" height="${L + 14}" rx="16" fill="${ink}"/>
      <rect x="${X0 + K}" y="${Y0 + K}" width="${L - 2 * K}" height="${L - 2 * K}" rx="6" fill="#fff4e3"/>
      ${tiles}${corners}${flags.map(flag).join('')}
      <text x="${mx}" y="${my - 30}" text-anchor="middle" font-size="12" font-weight="900" fill="#e8741a" letter-spacing="1">더블!</text>
      ${die(mx - 20, my + 4, 17, 3, -12)}${die(mx + 20, my + 8, 17, 3, 10)}
      ${spark(mx - 46, my - 22, 6, '#f2c230')}${spark(mx + 46, my - 18, 5, '#f06aa8')}${spark(mx + 40, my + 38, 4, '#4fb6e8')}
      ${pawn(X0 + L - K / 2 - 6, Y0 + L - K / 2 - 2, '#e84a4a')}${pawn(X0 + L - K / 2 + 6, Y0 + L - K / 2 + 2, '#3f7ee8')}
      ${pawn(X0 + K / 2, Y0 + K + w * 2.5, '#2fb36b')}${pawn(X0 + K + w * 6.5, Y0 + K / 2, '#f2c230')}
      <text x="150" y="391" fill="#7a2f00" font-size="11" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 명화 탐정 표지: 미술관 벽(따뜻한 자주 바탕, 아래 걸레받이)에 금빛 액자 둘이 나란히 걸렸고, 같은 풍경화인데 오른쪽 그림만
  // 해·구름·나무 열매·새가 조금씩 달라 빨간 동그라미로 찾은 자리를 표시. 아래에는 돋보기를 든 말랑이 탐정이 그림을 살핀다.
  const artSVG = (c) => {
    const ink = '#3a1f2b', gold = '#d8a640', goldDk = '#9c6f1d';
    const painting = (x, y, w, h, alt) => {
      const sx = (v) => (x + v * w).toFixed(1), sy = (v) => (y + v * h).toFixed(1);
      return `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#arsky)"/>` +
        `<circle cx="${sx(.74)}" cy="${sy(.22)}" r="${alt ? 9 : 11}" fill="${alt ? '#ff8a4c' : '#ffd84d'}"/>` +
        `<ellipse cx="${sx(.3)}" cy="${sy(.2)}" rx="13" ry="5" fill="#fff" opacity=".9"/>` + (alt ? '' : `<ellipse cx="${sx(.4)}" cy="${sy(.16)}" rx="8" ry="4" fill="#fff" opacity=".9"/>`) +
        `<path d="M${x} ${sy(.66)}Q${sx(.3)} ${sy(.46)} ${sx(.62)} ${sy(.62)}T${x + w} ${sy(.56)}V${y + h}H${x}Z" fill="#7fb36a"/>` +
        `<path d="M${x} ${sy(.8)}Q${sx(.5)} ${sy(.66)} ${x + w} ${sy(.78)}V${y + h}H${x}Z" fill="#4f8f4a"/>` +
        `<rect x="${sx(.24)}" y="${sy(.5)}" width="4" height="${(h * .2).toFixed(1)}" fill="#7a4b2a"/>` +
        `<circle cx="${(x + w * .24 + 2).toFixed(1)}" cy="${sy(.46)}" r="12" fill="#2f7a3f"/>` +
        (alt ? `<circle cx="${(x + w * .24 - 3).toFixed(1)}" cy="${sy(.44)}" r="2.4" fill="#e84a4a"/><circle cx="${(x + w * .24 + 6).toFixed(1)}" cy="${sy(.49)}" r="2.4" fill="#e84a4a"/>` : '') +
        (alt ? `<path d="M${sx(.52)} ${sy(.34)}q4 -4 8 0q4 -4 8 0" stroke="${ink}" stroke-width="1.6" fill="none" stroke-linecap="round"/>` : '') +
        `<path d="M${sx(.62)} ${sy(.62)}l9 -9l9 9v11h-18Z" fill="#f3e2c4"/><path d="M${sx(.62)} ${sy(.62)}l9 -9l9 9Z" fill="#c4553c"/>`;
    };
    const frame = (x, y, w, h, alt) => `<rect x="${x - 2}" y="${y + 6}" width="${w + 20}" height="${h + 20}" rx="3" fill="#000" opacity=".22"/>` +
      `<rect x="${x - 10}" y="${y - 10}" width="${w + 20}" height="${h + 20}" rx="3" fill="${gold}" stroke="${goldDk}" stroke-width="1.6"/>` +
      `<rect x="${x - 4}" y="${y - 4}" width="${w + 8}" height="${h + 8}" fill="${goldDk}"/>` + painting(x, y, w, h, alt);
    const ring = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="#ff2d55" stroke-width="2.6"/>`;
    const spark = (x, y, k, col) => `<path d="M${x} ${y - k}Q${x} ${y} ${x + k} ${y}Q${x} ${y} ${x} ${y + k}Q${x} ${y} ${x - k} ${y}Q${x} ${y} ${x} ${y - k}Z" fill="${col}"/>`;
    const FX = 42, FY = 172, FW = 96, FH = 118, GX = 170;
    const mx = 214, my = 338;
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '명화')} 표지">
      <defs><linearGradient id="arwall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f7e6d6"/><stop offset="1" stop-color="#ecc9b4"/></linearGradient>
        <linearGradient id="arsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fd3f5"/><stop offset="1" stop-color="#e5f4ff"/></linearGradient>
        <radialGradient id="arglass" cx=".35" cy=".35" r=".7"><stop offset="0" stop-color="#ffffff" stop-opacity=".85"/><stop offset="1" stop-color="#bfe3ff" stop-opacity=".35"/></radialGradient></defs>
      <rect width="300" height="400" fill="url(#arwall)"/>
      <path d="M0 150H300" stroke="#c89a82" stroke-width="1.2" opacity=".6"/>
      <rect y="352" width="300" height="48" fill="#8a3f4f"/><rect y="352" width="300" height="5" fill="#6d2f3d"/>
      <path d="M70 0L110 150H190L230 0Z" fill="#fff8e6" opacity=".35"/>
      <text x="26" y="42" fill="#a2384f" font-size="11.5" font-weight="800" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="24" y="98" fill="${ink}" font-size="52" font-weight="900" letter-spacing="-1.5">${esc(c.title || '명화')}</text>
      <text x="26" y="132" fill="#a2384f" font-size="25" font-weight="800" letter-spacing="-.5">${esc(c.sub || '')}</text>
      ${spark(242, 70, 8, '#d8a640')}${spark(266, 104, 5, '#ff8aa6')}
      ${frame(FX, FY, FW, FH, false)}${frame(GX, FY, FW, FH, true)}
      ${ring(GX + FW * .74, FY + FH * .22, 14)}${ring(GX + FW * .24 + 2, FY + FH * .46, 16)}${ring(GX + FW * .6, FY + FH * .32, 12)}
      <rect x="${FX + FW / 2 - 16}" y="${FY + FH + 16}" width="32" height="8" rx="2" fill="#fff" opacity=".8"/>
      <rect x="${GX + FW / 2 - 16}" y="${FY + FH + 16}" width="32" height="8" rx="2" fill="#fff" opacity=".8"/>
      <ellipse cx="${mx}" cy="${my + 22}" rx="26" ry="5" fill="${ink}" opacity=".2"/>
      <path d="M${mx - 26} ${my + 20}Q${mx - 30} ${my - 24} ${mx} ${my - 26}Q${mx + 30} ${my - 24} ${mx + 26} ${my + 20}Q${mx} ${my + 26} ${mx - 26} ${my + 20}Z" fill="#ffc7d6" stroke="#e58aa3" stroke-width="1.6"/>
      <ellipse cx="${mx - 9}" cy="${my - 14}" rx="8" ry="4" fill="#fff" opacity=".7"/>
      <path d="M${mx - 20} ${my - 20}Q${mx} ${my - 40} ${mx + 20} ${my - 20}Z" fill="#7a4b2a"/><rect x="${mx - 24}" y="${my - 22}" width="48" height="5" rx="2.5" fill="#5a3520"/>
      <circle cx="${mx - 9}" cy="${my - 4}" r="2.4" fill="${ink}"/><circle cx="${mx + 9}" cy="${my - 4}" r="2.4" fill="${ink}"/>
      <path d="M${mx - 4} ${my + 5}q4 4 8 0" stroke="${ink}" stroke-width="1.6" fill="none" stroke-linecap="round"/>
      <circle cx="${mx - 17}" cy="${my + 3}" r="3" fill="#ff6f9f" opacity=".4"/><circle cx="${mx + 17}" cy="${my + 3}" r="3" fill="#ff6f9f" opacity=".4"/>
      <path d="M${mx - 34} ${my + 8}L${mx - 50} ${my - 10}" stroke="#5a3520" stroke-width="5" stroke-linecap="round"/>
      <circle cx="${mx - 58}" cy="${my - 20}" r="15" fill="url(#arglass)" stroke="${goldDk}" stroke-width="4"/>
      ${spark(mx - 62, my - 25, 4, '#fff')}
      <text x="150" y="391" fill="#fbe3e8" font-size="11" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 블록팡 표지: 분홍·하늘 파스텔 바탕, 둥근 판 안에 동물 젤리 친구(곰·토끼·고양이·병아리·개구리·돼지·펭귄 느낌의 7색)가 줄지어 있고,
  // 가운데 줄 세 친구가 웃는 얼굴로 '팡!' 터지며, 옆의 로켓 특수 친구는 별눈으로 놀라 빛줄기를 쏜다. 색은 게임 화면의 색.
  const blockpangSVG = (c) => {
    const S = 26, X0 = 59, Y0 = 150, COLS = 7, ROWS = 8;
    const F = { p: ['#ff9cc0', '#e5679a', 'cat'], m: ['#7fdcc4', '#4fbea3', 'frog'], s: ['#8cc8ff', '#5fa6e8', 'bunny'], l: ['#ffd93d', '#e9b81f', 'chick'],
      v: ['#c7a8ff', '#9d83ec', 'bear'], o: ['#ffc36b', '#ec9a3c', 'bear'], r: ['#ff7f9e', '#e0587a', 'cat'] };
    const ink = '#4a3f5c';
    const star = (x, y, k, col) => { let d = ''; for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? k * 0.45 : k; d += (i ? 'L' : 'M') + (x + rr * Math.cos(a)).toFixed(1) + ' ' + (y + rr * Math.sin(a)).toFixed(1); } return `<path d="${d}Z" fill="${col}"/>`; };
    const spark = (x, y, k, col) => `<path d="M${x} ${y - k}Q${x} ${y} ${x + k} ${y}Q${x} ${y} ${x} ${y + k}Q${x} ${y} ${x - k} ${y}Q${x} ${y} ${x} ${y - k}Z" fill="${col}"/>`;
    const friend = (cx, cy, k, mood = 'calm', sc = 1) => {
      const [fill, dk, kind] = F[k], r = 10.5 * sc;
      let ears = '';
      if (kind === 'cat') ears = `<path d="M${cx - r * .85} ${cy - r * .35}L${cx - r * .7} ${cy - r * 1.25}L${cx - r * .15} ${cy - r * .85}Z M${cx + r * .85} ${cy - r * .35}L${cx + r * .7} ${cy - r * 1.25}L${cx + r * .15} ${cy - r * .85}Z" fill="${fill}" stroke="${dk}" stroke-width="1.1" stroke-linejoin="round"/>`;
      if (kind === 'bunny') ears = `<ellipse cx="${cx - r * .42}" cy="${cy - r * 1.05}" rx="${r * .26}" ry="${r * .6}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/><ellipse cx="${cx + r * .42}" cy="${cy - r * 1.05}" rx="${r * .26}" ry="${r * .6}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/>`;
      if (kind === 'bear') ears = `<circle cx="${cx - r * .72}" cy="${cy - r * .72}" r="${r * .34}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/><circle cx="${cx + r * .72}" cy="${cy - r * .72}" r="${r * .34}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/>`;
      if (kind === 'frog') ears = `<circle cx="${cx - r * .5}" cy="${cy - r * .82}" r="${r * .34}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/><circle cx="${cx + r * .5}" cy="${cy - r * .82}" r="${r * .34}" fill="${fill}" stroke="${dk}" stroke-width="1.1"/>`;
      if (kind === 'chick') ears = `<path d="M${cx - 2} ${cy - r * .95}q2 -5 4 -1q2 -4 3 1" stroke="${dk}" stroke-width="1.4" fill="none" stroke-linecap="round"/>`;
      const ex = r * .36, ey = cy - r * .05;
      let eyes;
      if (mood === 'star') eyes = star(cx - ex, ey, 3.6 * sc, '#fff8b0') + star(cx + ex, ey, 3.6 * sc, '#fff8b0') +
        `<ellipse cx="${cx}" cy="${cy + r * .45}" rx="${2.4 * sc}" ry="${2.8 * sc}" fill="${ink}"/>`;
      else if (mood === 'happy') eyes = `<path d="M${cx - ex - 2.4} ${ey + 1}q2.4 -3.4 4.8 0M${cx + ex - 2.4} ${ey + 1}q2.4 -3.4 4.8 0" stroke="${ink}" stroke-width="1.5" fill="none" stroke-linecap="round"/>` +
        `<path d="M${cx - 3.6} ${cy + r * .3}Q${cx} ${cy + r * .3 + 5} ${cx + 3.6} ${cy + r * .3}Z" fill="${ink}"/>`;
      else eyes = `<circle cx="${cx - ex}" cy="${ey}" r="1.5" fill="${ink}"/><circle cx="${cx + ex}" cy="${ey}" r="1.5" fill="${ink}"/>` +
        (kind === 'chick' ? `<path d="M${cx - 2.2} ${cy + r * .28}L${cx} ${cy + r * .5}L${cx + 2.2} ${cy + r * .28}Z" fill="#ff9a3c"/>` : `<path d="M${cx - 2.2} ${cy + r * .32}Q${cx} ${cy + r * .32 + 2.4} ${cx + 2.2} ${cy + r * .32}" stroke="${ink}" stroke-width="1.1" fill="none" stroke-linecap="round"/>`);
      return `<g>${ears}<circle cx="${cx}" cy="${cy}" r="${r}" fill="${fill}" stroke="${dk}" stroke-width="1.2"/>` +
        `<ellipse cx="${cx - r * .38}" cy="${cy - r * .5}" rx="${r * .32}" ry="${r * .18}" fill="#fff" opacity=".7"/>${eyes}` +
        `<circle cx="${cx - r * .66}" cy="${cy + r * .3}" r="${1.7 * sc}" fill="#ff6f9f" opacity=".35"/><circle cx="${cx + r * .66}" cy="${cy + r * .3}" r="${1.7 * sc}" fill="#ff6f9f" opacity=".35"/></g>`;
    };
    // 위에서 아래로 7칸씩. 넷째 줄(row 3)의 2~4칸이 터지는 병아리 셋, 5칸은 로켓 특수 친구 자리.
    const rows = ['psvmorp', 'mvlpsom', 'oprsvlr', 'vslllRm', 'rmopvsp', 'slvrmop', 'pomsrvl', 'vrpmlso'];
    const at = (col, row) => [X0 + col * S + S / 2, Y0 + row * S + S / 2];
    const POP = 3;
    let pieces = '';
    rows.forEach((r, row) => [...r].forEach((k, col) => {
      if (row === POP && col >= 2 && col <= 5) return;
      const [cx, cy] = at(col, row); pieces += friend(cx, cy, k);
    }));
    const [rx, ry] = at(5, POP);
    const beams = [-1, 1].map((d) => `<rect x="${d < 0 ? X0 - 6 : rx}" y="${ry - 5}" width="${d < 0 ? rx - X0 + 6 : X0 + COLS * S - rx + 6}" height="10" rx="5" fill="url(#bpbeam${d < 0 ? 'l' : 'r'})"/>`).join('');
    const ring = `<circle cx="${rx}" cy="${ry}" r="19" fill="none" stroke="#fff" stroke-width="2.5" opacity=".9"/><circle cx="${rx}" cy="${ry}" r="25" fill="none" stroke="#ffd93d" stroke-width="1.6" opacity=".7"/>`;
    const bolt = (x, y) => `<path d="M${x} ${y}l-5 9h5l-4 9 10-12h-5l4-6Z" fill="#ffd93d" stroke="#fff" stroke-width="1"/>`;
    let pop = '';
    [2, 3, 4].forEach((col, i) => { const [cx, cy] = at(col, POP); pop += friend(cx, cy - (i === 1 ? 5 : 2), 'l', 'happy', 1.08); });
    const rocket = friend(rx, ry, 'r', 'star', 1.15) +
      `<path d="M${rx + 9} ${ry - 12}l7 -6l-1 8Z" fill="#fff" stroke="#e0587a" stroke-width="1"/>`;
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '블록팡')} 표지">
      <defs>
        <linearGradient id="bpbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1f7"/><stop offset="1" stop-color="#e3f0ff"/></linearGradient>
        <linearGradient id="bpbeaml" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#ffe98a" stop-opacity=".8"/><stop offset="1" stop-color="#ffe98a" stop-opacity="0"/></linearGradient>
        <linearGradient id="bpbeamr" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff"/><stop offset=".6" stop-color="#ffe98a" stop-opacity=".8"/><stop offset="1" stop-color="#ffe98a" stop-opacity="0"/></linearGradient>
      </defs>
      <rect width="300" height="400" fill="url(#bpbg)"/>
      <circle cx="262" cy="40" r="46" fill="#ffc2d8" opacity=".45"/><circle cx="30" cy="150" r="34" fill="#c9e4ff" opacity=".55"/>
      <text x="26" y="42" fill="#e5679a" font-size="11.5" font-weight="700" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="24" y="98" fill="${ink}" font-size="54" font-weight="900" letter-spacing="-2">${esc(c.title || '블록팡')}</text>
      ${c.sub ? `<text x="28" y="126" fill="#8a7f9c" font-size="13" font-weight="700">${esc(c.sub)}</text>` : ''}
      ${spark(250, 74, 9, '#ffd93d')}${spark(276, 104, 5, '#ff9cc0')}${spark(226, 110, 4, '#7fdcc4')}
      <rect x="${X0 - 12}" y="${Y0 - 12}" width="${COLS * S + 24}" height="${ROWS * S + 24}" rx="20" fill="#b49cc9" opacity=".22" transform="translate(0 6)"/>
      <rect x="${X0 - 12}" y="${Y0 - 12}" width="${COLS * S + 24}" height="${ROWS * S + 24}" rx="20" fill="#fff" stroke="#f0e4f2" stroke-width="2"/>
      <rect x="${X0}" y="${Y0}" width="${COLS * S}" height="${ROWS * S}" rx="8" fill="#faf6ff"/>
      ${pieces}
      <rect x="${X0 - 8}" y="${at(0, POP)[1] - 17}" width="${COLS * S + 16}" height="34" rx="14" fill="#ffd93d" opacity=".28"/>
      ${beams}${ring}${pop}${rocket}
      ${bolt(X0 + 52, at(0, POP)[1] - 34)}${bolt(rx + 18, ry + 14)}
      ${spark(X0 + 4, ry - 18, 7, '#fff')}${spark(X0 + COLS * S - 2, ry + 18, 8, '#ffd93d')}${spark(at(3, POP)[0] + 4, ry - 24, 6, '#ff9cc0')}
      <g transform="rotate(-8 ${X0 + COLS * S - 14} ${Y0 - 4})">
        <rect x="${X0 + COLS * S - 52}" y="${Y0 - 26}" width="62" height="30" rx="15" fill="#ff7f9e" stroke="#fff" stroke-width="2.5"/>
        <text x="${X0 + COLS * S - 21}" y="${Y0 - 5.5}" fill="#fff" font-size="17" font-weight="900" text-anchor="middle">팡!</text>
      </g>
      <text x="150" y="391" fill="#8a7f9c" font-size="11" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 바이오인포매틱스 실습 매뉴얼 표지: 청록 머리띠 아래 인슐린 A사슬 정렬(매뉴얼 1번 주제의 실제 서열,
  // 소만 A8·A10이 다름 — Clustal 표기 *·:), 가상 전기영동과 계통수 작은 그림.
  const bioinfoSVG = (c) => {
    const rows = c.rows || [['사람', 'GIVEQCCTSICSLYQLENYCN'], ['돼지', 'GIVEQCCTSICSLYQLENYCN'], ['소', 'GIVEQCCASVCSLYQLENYCN']];
    const ref = rows[0][1], X = 76, W = 9.2;
    const cons = [...ref].map((ch, i) => (rows.every((r) => r[1][i] === ch) ? '*' : ':')).join('');
    const line = (seq, y, mark) => [...seq].map((ch, i) => {
      const diff = mark && ch !== ref[i], x = X + i * W;
      return (diff ? `<rect x="${(x - 4.6).toFixed(1)}" y="${y - 11}" width="9.2" height="15" rx="2" fill="#fbe4ec"/>` : '') +
        `<text x="${x.toFixed(1)}" y="${y}" text-anchor="middle" fill="${diff ? '#c2255c' : '#13201b'}" font-weight="${diff ? 700 : 500}">${ch}</text>`;
    }).join('');
    const seqs = rows.map(([n, s], k) => `<text x="30" y="${206 + k * 20}" fill="#5a6a64" font-size="10" font-family="Pretendard,sans-serif">${esc(n)}</text>${line(s, 206 + k * 20, k > 0)}`).join('');
    const consRow = [...cons].map((ch, i) => `<text x="${(X + i * W).toFixed(1)}" y="268" text-anchor="middle" fill="${ch === '*' ? '#8aa39b' : '#c2255c'}">${ch}</text>`).join('');
    const lanes = [[18, 34, 52], [22, 40], [16, 30, 44, 58], [26, 48]];
    const gel = lanes.map((b, i) => {
      const x = 34 + i * 26;
      return `<rect x="${x - 7}" y="306" width="14" height="5" rx="1.5" fill="#3a4a44"/>` + b.map((yy) => `<rect x="${x - 8}" y="${305 + yy}" width="16" height="3.4" rx="1.5" fill="#3cc1b6" opacity="${(0.55 + (yy % 3) * 0.15).toFixed(2)}"/>`).join('');
    }).join('');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '바이오인포매틱스')} 표지">
      <rect width="300" height="400" fill="#eef2f0"/>
      <rect width="300" height="150" fill="#0b6e69"/>
      <text x="22" y="38" fill="#bfe7e3" font-size="11.5" font-weight="700" letter-spacing="1.2">${esc(c.kicker || '')}</text>
      <text x="20" y="84" fill="#fff" font-size="30" font-weight="800" letter-spacing="-1">${esc(c.title || '')}</text>
      <text x="22" y="114" fill="#fff" font-size="20" font-weight="700">${esc(c.sub || '')}</text>
      <text x="22" y="138" fill="#fff" fill-opacity=".38" font-size="10" font-family="'IBM Plex Mono',ui-monospace,monospace" letter-spacing="2">ATG GCC CTG TGG ATG CGC CTC CTG</text>
      <rect x="18" y="164" width="264" height="114" rx="10" fill="#fff" stroke="#d3dcd8"/>
      <text x="30" y="183" fill="#0b6e69" font-size="10" font-weight="700">인슐린 A사슬 정렬</text>
      <g font-size="10.5" font-family="'IBM Plex Mono',ui-monospace,monospace">${seqs}</g>
      <g font-size="10" font-family="'IBM Plex Mono',ui-monospace,monospace">${consRow}</g>
      <rect x="18" y="288" width="128" height="84" rx="10" fill="#13201b"/>
      ${gel}
      <text x="26" y="300" fill="#e4ece8" fill-opacity=".6" font-size="8.5">가상 전기영동</text>
      <rect x="154" y="288" width="128" height="84" rx="10" fill="#fff" stroke="#d3dcd8"/>
      <text x="162" y="300" fill="#5a6a64" font-size="8.5">계통수</text>
      <g stroke="#0b6e69" stroke-width="1.6" fill="none"><path d="M168 340H180M180 318V356M180 318H206M206 312V324M206 312H222M206 324H222M180 356H214M214 348V364M214 348H222M214 364H222"/></g>
      <g fill="#13201b" font-size="8.5"><text x="226" y="315">사람</text><text x="226" y="327">침팬지</text><text x="226" y="351">생쥐</text><text x="226" y="367">닭</text></g>
      <text x="150" y="390" fill="#5a6a64" font-size="10.5" font-weight="600" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // 단골 책방 표지: 호두나무 책장 네 단, 칸마다(웹소설·웹툰·무협·판타지·만화·경제·심리·생물) 책 다섯 권. 작품 이름은 쓰지 않는다(비공개 서가).
  const dangolSVG = (c) => {
    let s = 2626;
    const R = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    const COL = ['#c2410c', '#1d4ed8', '#15803d', '#b91c1c', '#7c3aed', '#0f766e', '#a16207', '#be185d', '#334155', '#ea580c', '#0e7490', '#4d7c0f'];
    const shelves = c.shelves || ['웹소설', '웹툰', '무협', '판타지', '만화', '경제', '심리', '생물'];
    let books = '', labels = '';
    for (let r = 0; r < 4; r++) {
      const top = 122 + r * 66, bottom = top + 50;
      [[36, 146], [154, 264]].forEach(([x0, x1], h) => {
        let x = x0 + 4;
        for (let b = 0; b < 5; b++) {
          const w = 15 + Math.round(R() * 5), ht = 34 + Math.round(R() * 14), col = COL[Math.floor(R() * COL.length)];
          const lean = b === 4 && R() > 0.5 ? ` transform="rotate(-7 ${x + w} ${bottom})"` : '';
          books += `<g${lean}><rect x="${x}" y="${bottom - ht}" width="${w}" height="${ht}" rx="2" fill="${col}"/><rect x="${x + 2}" y="${bottom - ht + 5}" width="${w - 4}" height="2.4" fill="#fff" opacity=".55"/><rect x="${x + 2}" y="${bottom - 9}" width="${w - 4}" height="1.6" fill="#fff" opacity=".35"/></g>`;
          x += w + 2;
        }
        const name = shelves[r * 2 + h];
        if (name) labels += `<text x="${(x0 + x1) / 2}" y="${top + 64}" fill="#f3e3cf" fill-opacity=".8" font-size="8.6" font-weight="600" text-anchor="middle">${esc(name)}</text>`;
      });
    }
    const boards = [0, 1, 2, 3].map((r) => `<rect x="30" y="${172 + r * 66}" width="240" height="6" fill="#b07f55"/>`).join('');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || '단골 책방')} 표지">
      <rect width="300" height="400" fill="#f5f5f7"/>
      <text x="24" y="36" fill="#86868b" font-size="11.5" font-weight="700" letter-spacing="1">${esc(c.kicker || '')}</text>
      <text x="22" y="76" fill="#1d1d1f" font-size="36" font-weight="800" letter-spacing="-1.2">${esc(c.title || '단골 책방')}</text>
      <g fill="none" stroke="#1d1d1f" stroke-width="3" stroke-linecap="round"><circle cx="236" cy="62" r="8"/><path d="M244 62H272M264 62V70M270 62V68"/></g>
      <text x="24" y="102" fill="#6e6e73" font-size="12.5">${esc(c.sub || '')}</text>
      <rect x="22" y="114" width="256" height="276" rx="8" fill="#7a5134"/>
      <rect x="30" y="120" width="240" height="264" fill="#2e2019"/>
      <rect x="148" y="120" width="4" height="264" fill="#7a5134"/>
      ${books}${boards}${labels}
    </svg>`;
  };

  // AI 사용설명서 표지: 밝은 회색 바탕, 파란 AI 표시, 코스 색 띠를 단 카드 세 장이 겹친 모습(맨 앞은 요청문 복사 칸), 아래 7개 코스 색 점.
  const aimanualSVG = (c) => {
    const COURSE = ['#0c8599', '#5f3dc4', '#2b8a3e', '#1971c2', '#d9480f', '#d6336c', '#5f3dc4'];
    const back = (x, y, rot, col) => `<g transform="rotate(${rot} ${x + 100} ${y + 75})">
        <rect x="${x + 2}" y="${y + 4}" width="200" height="150" rx="14" fill="#15181e" opacity=".06"/>
        <rect x="${x}" y="${y}" width="200" height="150" rx="14" fill="#fff" stroke="#e1e4ea"/>
        <rect x="${x + 16}" y="${y + 16}" width="44" height="8" rx="4" fill="${col}" opacity=".85"/>
        <rect x="${x + 16}" y="${y + 38}" width="130" height="9" rx="4.5" fill="#15181e" opacity=".75"/>
        <rect x="${x + 16}" y="${y + 56}" width="160" height="6" rx="3" fill="#8a92a0" opacity=".45"/>
        <rect x="${x + 16}" y="${y + 68}" width="120" height="6" rx="3" fill="#8a92a0" opacity=".45"/></g>`;
    const chip = (x, y, w, t, fg, bg) => `<rect x="${x}" y="${y}" width="${w}" height="18" rx="9" fill="${bg}"/><text x="${x + w / 2}" y="${y + 12.5}" fill="${fg}" font-size="9" font-weight="600" text-anchor="middle">${t}</text>`;
    const dots = COURSE.map((col, i) => `<circle cx="${30 + i * 13}" cy="381" r="4.6" fill="${col}"/>`).join('');
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || 'AI 사용설명서')} 표지">
      <rect width="300" height="400" fill="#f5f6f8"/>
      <rect x="22" y="22" width="28" height="28" rx="7" fill="#3b5bdb"/>
      <text x="36" y="41" fill="#fff" font-size="12.5" font-weight="800" text-anchor="middle">AI</text>
      <text x="58" y="40.5" fill="#5d6573" font-size="11.5" font-weight="700">${esc(c.kicker || '')}</text>
      <text x="21" y="90" fill="#15181e" font-size="34" font-weight="800" letter-spacing="-1.2">${esc(c.title || 'AI 사용설명서')}</text>
      <text x="23" y="114" fill="#5d6573" font-size="12.5">${esc(c.sub || '')}</text>
      ${back(70, 140, 9, '#d6336c')}${back(46, 150, -6, '#5f3dc4')}
      <rect x="40" y="174" width="226" height="186" rx="16" fill="#15181e" opacity=".07"/>
      <rect x="36" y="168" width="226" height="186" rx="16" fill="#fff" stroke="#e1e4ea"/>
      <text x="52" y="194" fill="#0c8599" font-size="10.5" font-weight="800">기본 0-2</text>
      <text x="52" y="216" fill="#15181e" font-size="15" font-weight="800">스킬 설치하는 법</text>
      <rect x="52" y="226" width="176" height="6" rx="3" fill="#8a92a0" opacity=".45"/>
      <rect x="52" y="238" width="140" height="6" rx="3" fill="#8a92a0" opacity=".45"/>
      <rect x="52" y="254" width="194" height="58" rx="10" fill="#e8edff"/>
      <text x="62" y="272" fill="#3b5bdb" font-size="9.5" font-weight="800">요청문</text>
      <rect x="62" y="280" width="120" height="5.5" rx="2.75" fill="#3b5bdb" opacity=".35"/>
      <rect x="62" y="291" width="92" height="5.5" rx="2.75" fill="#3b5bdb" opacity=".35"/>
      <rect x="196" y="262" width="42" height="20" rx="10" fill="#3b5bdb"/>
      <text x="217" y="275.5" fill="#fff" font-size="9.5" font-weight="700" text-anchor="middle">복사</text>
      ${chip(52, 324, 34, '15분', '#5d6573', '#f0f2f5')}${chip(92, 324, 34, '입문', '#5d6573', '#f0f2f5')}${chip(132, 324, 50, '▶ 영상 1', '#3b5bdb', '#e8edff')}
      <path d="M232 326l5 5 9-10" fill="none" stroke="#2b8a3e" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      ${dots}
      <text x="276" y="385" fill="#5d6573" font-size="10.5" font-weight="600" text-anchor="end">${esc(c.foot || '')}</text>
    </svg>`;
  };

  // Seok's Picker 표지: 앱처럼 밝은 회색 바탕, 빨강·파랑 촛대 로고, 오늘의 TOP10 그림(개수에 따라 네 가지)과 개수, 종가로 고른 종목, 시장 상태 띠.
  const chartSVG = (C, c) => {
    const tier = C.n === 0 ? 0 : C.n <= 3 ? 1 : C.n <= 7 ? 2 : 3;
    const SAY = [['오늘은 살 기업이', '없네요.'], [`딱 ${C.n}개만`, '눈에 띄네요.'], ['살 만한 게', `${C.n}개 있네요.`], ['오늘은', '살 게 많네요!']][tier];
    const art = abs(fill(c.art || '/chart/img/top10-{tier}.webp', { tier }));
    const cut = (s, n) => (String(s || '').length > n ? String(s).slice(0, n - 1) + '…' : String(s || ''));
    const VC = { '매수': ['#e03131', '#fff0f0'], '분할매수': ['#e8590c', '#fff4e6'] };
    const rows = (C.n ? C.picks.slice(0, 4) : C.near).map((z, i) => {
      const y = 248 + i * 26;
      const right = C.n
        ? (() => { const [fg, bg] = VC[z.v] || ['#4b5563', '#f6f7f9']; const w = 12 + String(z.v).length * 10.5;
          return `<rect x="${278 - w}" y="${y + 1}" width="${w}" height="18" rx="9" fill="${bg}"/><text x="${278 - w / 2}" y="${y + 14}" fill="${fg}" font-size="10" font-weight="800" text-anchor="middle">${esc(z.v)}</text>`; })()
        : `<text x="278" y="${y + 14}" fill="#1c7ed6" font-size="10.5" font-weight="700" text-anchor="end">매수 자리까지 ${z.gap < 0 ? '−' : '+'}${Math.abs(z.gap).toFixed(1)}%</text>`;
      return `<circle cx="27" cy="${y + 10}" r="8.5" fill="${C.n ? '#111418' : '#c4c9d1'}"/><text x="27" y="${y + 13.6}" fill="#fff" font-size="10" font-weight="800" text-anchor="middle">${i + 1}</text>
        <text x="42" y="${y + 14.5}" fill="#111418" font-size="13.5" font-weight="800">${esc(z.t)}</text>
        <text x="96" y="${y + 14}" fill="#8a929c" font-size="10">${esc(cut(z.n, C.n ? 18 : 12))}</text>${right}`;
    }).join('');
    const more = C.n > 4 ? `<text x="282" y="238" fill="#8a929c" font-size="10" text-anchor="end">${C.n}개 중 4개 · 나머지는 앱에서</text>` : '';
    const bandCol = /위험|경계/.test(C.band) ? '#e03131' : /주의/.test(C.band) ? '#e8590c' : '#2b8a3e';
    const mk = [C.state && `시장 ${C.state}`, C.top != null && `꼭지 ${C.top}${C.band ? ' ' + C.band : ''}`, C.exp != null && `제안 비중 ${C.exp}%`].filter(Boolean);
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Seok's Picker 오늘의 TOP10 ${C.n}개">
      <defs><clipPath id="ctart"><rect x="22" y="76" width="134" height="134" rx="10"/></clipPath></defs>
      <rect width="300" height="400" fill="#f4f5f7"/>
      <g transform="translate(18 18) scale(.95)"><rect x="3" y="12" width="5" height="12" rx="1.5" fill="#e03131"/><rect x="5" y="8" width="1" height="20" fill="#e03131"/><rect x="13" y="6" width="5" height="14" rx="1.5" fill="#1c7ed6"/><rect x="15" y="3" width="1" height="21" fill="#1c7ed6"/><rect x="23" y="9" width="5" height="11" rx="1.5" fill="#e03131"/><rect x="25" y="5" width="1" height="19" fill="#e03131"/></g>
      <text x="54" y="35" fill="#111418" font-size="19" font-weight="800" letter-spacing="-.4">Seok's Picker</text>
      <text x="54" y="51" fill="#8a929c" font-size="10.5">${esc(c.sub || '살 종목과 살 자리를 골라 드려요')}</text>
      <rect x="14" y="68" width="272" height="150" rx="14" fill="#fff" stroke="#e7e9ed"/>
      <rect x="22" y="76" width="134" height="134" rx="10" fill="#f6f7f9"/>
      <image href="${esc(art)}" x="22" y="76" width="134" height="134" clip-path="url(#ctart)" preserveAspectRatio="xMidYMid slice"/>
      <text x="168" y="98" fill="#4b5563" font-size="12" font-weight="700">오늘의 TOP10</text>
      <text x="166" y="150" fill="${C.n ? '#e03131' : '#8a929c'}" font-size="50" font-weight="900" letter-spacing="-1">${C.n}<tspan font-size="17" font-weight="800" fill="#111418" dx="3">개</tspan></text>
      <text x="168" y="176" fill="#111418" font-size="12.5" font-weight="700">${esc(SAY[0])}</text>
      <text x="168" y="192" fill="#111418" font-size="12.5" font-weight="700">${esc(SAY[1])}</text>
      <text x="168" y="208" fill="#8a929c" font-size="9.5">${esc(C.asof ? C.asof + ' 종가 기준' : '종가 기준')}</text>
      <text x="18" y="238" fill="#8a929c" font-size="10.5" font-weight="800">${C.n ? '종가로 고른 종목' : '가장 가까운 후보'}</text>
      ${rows}${more}${!C.n && !C.near.length ? '<text x="18" y="264" fill="#4b5563" font-size="11.5">현금도 종목이에요. 조건이 맞으면 여기 올라와요.</text>' : ''}
      <rect x="14" y="356" width="272" height="30" rx="10" fill="#fff" stroke="#e7e9ed"/>
      <circle cx="28" cy="371" r="4" fill="${bandCol}"/>
      <text x="38" y="375" fill="#4b5563" font-size="10.5" font-weight="700">${esc(mk.join(' · '))}</text>
    </svg>`;
  };

  const bridgeSVG = (c) => {
    const NAVY = '#0b1f3a', GOLD = '#c8962f', ORG = '#d9822b', FG = '#f5f5f7', MU = '#9aa6b8';
    const arc = (cx, cy, r, f, col) => { const a = Math.PI * (1 - f), x = cx + r * Math.cos(a), y = cy - r * Math.sin(a); return `<path d="M${cx - r} ${cy}a${r} ${r} 0 0 1 ${2 * r} 0" fill="none" stroke="#24395a" stroke-width="9" stroke-linecap="round"/><path d="M${cx - r} ${cy}A${r} ${r} 0 0 1 ${x.toFixed(1)} ${y.toFixed(1)}" fill="none" stroke="${col}" stroke-width="9" stroke-linecap="round"/><line x1="${cx}" y1="${cy}" x2="${(cx + (r - 6) * Math.cos(a)).toFixed(1)}" y2="${(cy - (r - 6) * Math.sin(a)).toFixed(1)}" stroke="${FG}" stroke-width="2.6" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="4" fill="${FG}"/>`; };
    const tile = (x, y, t, k) => `<rect x="${x}" y="${y}" width="125" height="44" rx="10" fill="#132b4d"/><text x="${x + 12}" y="${y + 20}" fill="${FG}" font-size="12.5" font-weight="800">${t}</text><text x="${x + 12}" y="${y + 35}" fill="${MU}" font-size="9.5">${k}</text>`;
    return `<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${esc(c.title || "Seok's Bridge")} 표지">
      <rect width="300" height="400" fill="${NAVY}"/>
      <text x="22" y="36" fill="${GOLD}" font-size="10.5" font-weight="800" letter-spacing="1.6">${esc(c.kicker || 'INTEGRATED DESK')}</text>
      <text x="21" y="70" fill="${FG}" font-size="28" font-weight="900" letter-spacing="-1">Seok’s <tspan font-family="Playfair Display,Georgia,serif" font-style="italic" font-weight="600" fill="${GOLD}">Bridge</tspan></text>
      <text x="22" y="92" fill="${MU}" font-size="12">${esc(c.sub || '')}</text>
      <line x1="22" y1="106" x2="278" y2="106" stroke="#24395a" stroke-width="1"/>
      ${arc(86, 172, 44, 0.86, GOLD)}${arc(214, 172, 44, 0.62, ORG)}
      <text x="86" y="196" fill="${FG}" font-size="11" font-weight="800" text-anchor="middle">방향</text>
      <text x="214" y="196" fill="${FG}" font-size="11" font-weight="800" text-anchor="middle">위험</text>
      ${tile(20, 220, 'Brief', '오늘의 총평')}${tile(155, 220, 'Lens', '종목 렌즈')}
      ${tile(20, 272, 'Alpha', '시장을 이겨라')}${tile(155, 272, 'Keel', '낙폭은 작게')}
      <rect x="14" y="350" width="272" height="34" rx="17" fill="#132b4d"/>
      <text x="150" y="371.5" fill="${MU}" font-size="10.5" font-weight="700" text-anchor="middle">${esc(c.foot || '')}</text>
    </svg>`;
  };

  const coverShowsTitle = (p) => ['overlay', 'paper', 'type', 'tower', 'guru', 'stock', 'chart', 'gyeol', 'modum'].includes(p.cover && p.cover.style);

  function buildCover(p, it) {
    const st = (p.cover && p.cover.style) || 'plain';
    const c = p.cover || {};
    const el = document.createElement('div');
    const alt = `${p.name} ${it.label || ''} 표지`.trim();
    const fallback = () => {
      el.className = 'cv cv-fb';
      el.innerHTML = `<div class="fb-kind">${esc(p.kind || '')}</div><div class="fb-name">${esc(p.name)}</div>${it.title ? `<div class="fb-title">${esc(it.title)}</div>` : ''}`;
    };
    const img = (cls) => {
      const im = document.createElement('img');
      im.className = cls; im.alt = alt; im.decoding = 'async'; im.src = it.cover;
      im.addEventListener('error', fallback, { once: true });
      return im;
    };

    if (st === 'stock' && it.stock) {
      el.className = 'cv cv-wind';
      el.innerHTML = stockSVG(it.stock);
    } else if (st === 'chart' && it.chart) {
      el.className = 'cv cv-wind';
      el.innerHTML = chartSVG(it.chart, c);
    } else if (st === 'guru' && it.guru) {
      el.className = 'cv cv-wind';
      el.innerHTML = guruSVG(it.guru, c);
    } else if (st === 'tower') {
      el.className = 'cv cv-wind';
      el.innerHTML = towerSVG(c);
    } else if (st === 'gyeol') {
      el.className = 'cv cv-wind';
      el.innerHTML = gyeolSVG(c);
    } else if (st === 'modum') {
      el.className = 'cv cv-wind';
      el.innerHTML = modumSVG(c);
    } else if (st === 'omok') {
      el.className = 'cv cv-wind';
      el.innerHTML = omokSVG(c);
    } else if (st === 'blockpang') {
      el.className = 'cv cv-wind';
      el.innerHTML = blockpangSVG(c);
    } else if (st === 'chilgyo') {
      el.className = 'cv cv-wind';
      el.innerHTML = chilgyoSVG(c);
    } else if (st === 'paldo') {
      el.className = 'cv cv-wind';
      el.innerHTML = paldoSVG(c);
    } else if (st === 'art') {
      el.className = 'cv cv-wind';
      el.innerHTML = artSVG(c);
    } else if (st === 'bioinfo') {
      el.className = 'cv cv-wind';
      el.innerHTML = bioinfoSVG(c);
    } else if (st === 'dangol') {
      el.className = 'cv cv-wind';
      el.innerHTML = dangolSVG(c);
    } else if (st === 'bridge') {
      el.className = 'cv cv-wind';
      el.innerHTML = bridgeSVG(c);
    } else if (st === 'aimanual') {
      el.className = 'cv cv-wind';
      el.innerHTML = aimanualSVG(c);
    } else if (st === 'type') {
      el.className = 'cv cv-type';
      el.innerHTML = `<div class="ty-mast">${esc(c.mast || p.name)}</div><div class="ty-q" aria-hidden="true">?</div>
        <div class="ty-body"><div class="ty-no">${esc(it.empty ? 'Q00' : it.label || '')}</div>
        ${it.chip ? `<span class="ty-chip">${esc(it.chip)}</span>` : ''}
        <div class="ty-title">${esc(it.empty ? (c.empty || '첫 질문을 기다리는 중') : it.title || '')}</div></div>
        ${c.sub ? `<div class="ty-sub">${esc(c.sub)}</div>` : ''}`;
    } else if (st === 'wind' && it.wind) {
      el.className = 'cv cv-wind';
      el.innerHTML = windSVG(it.wind);
    } else if (st === 'paper') {
      el.className = 'cv cv-paper';
      const [, m, d] = (it.date || '--').split('-');
      el.innerHTML = `<div class="pt"><span>${esc(it.label || '')}</span><span>${it.date ? `${+m}.${+d}` : ''}</span></div>
        <div class="pm"${c.mastSize ? ` style="font-size:${+c.mastSize}cqw"` : ''}>${esc(c.mast || p.name)}</div><div class="ps">${esc(c.sub || '')}</div>
        <div class="pa"></div><div class="ph">${esc(it.title || '')}</div>`;
      const svg = safeSVG(it.svg);
      if (svg) $('.pa', el).appendChild(svg);
      else if (it.cover) $('.pa', el).appendChild(img('full'));
      else {
        // 그림이 없는 종이 표지(예: SEOKONOMY): 큰 제목 → 부제 → 두 단 본문 → 아래 줄로 지면처럼 채운다.
        $('.pa', el).remove();
        el.classList.add('cv-paper-text');
        if (p.accent) el.style.setProperty('--pacc', p.accent);
        el.insertAdjacentHTML('beforeend', `${it.deck ? `<div class="pd">${esc(it.deck)}</div>` : ''}
          ${it.body ? `<div class="pb">${esc(it.body)}</div>` : '<div class="pb"></div>'}
          ${it.foot ? `<div class="pf">${esc(it.foot)}</div>` : ''}`);
      }
    } else if (st === 'overlay' && it.cover) {
      el.className = 'cv cv-overlay';
      el.appendChild(img('full'));
      el.insertAdjacentHTML('beforeend', `<div class="top">${it.icon ? `<img class="icon" src="${esc(it.icon)}" alt="">` : ''}<div><div class="mast">${esc(c.mast || p.name)}</div>${c.sub ? `<div class="sub">${esc(c.sub)}</div>` : ''}</div></div>
        <div class="bot">${it.label && it.date ? `<div class="lab">${esc(it.label)}</div>` : ''}<div class="hd">${esc(it.title || '')}</div></div>`);
    } else if (it.cover) {
      el.className = 'cv cv-plain';
      el.appendChild(img('full'));
      // 12/12 석스님(글로벌 리서치 A안): 석스님만 열리는 카드는 표지에 자물쇠 띠 — cover.lock
      if (c.lock) el.insertAdjacentHTML('beforeend', `<div class="cv-lock" style="position:absolute;right:5cqw;bottom:5cqw;z-index:3;display:flex;align-items:center;gap:1.6cqw;padding:1.6cqw 3.4cqw;border-radius:99px;background:rgba(20,24,28,.78);color:#fff;font-size:4.6cqw;font-weight:800;letter-spacing:.02em"><svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg>${esc(c.lock === true ? '비공개' : c.lock)}</div>`);
    } else {
      fallback();
    }
    return el;
  }

  /* ---------- 읽음 기록 (이 기기) ---------- */
  const seenAll = () => { try { return JSON.parse(localStorage.getItem(STORE)) || {}; } catch (err) { return {}; } };
  const seenSave = (o) => { try { localStorage.setItem(STORE, JSON.stringify(o)); } catch (err) { /* 저장 못 하는 브라우저면 표시만 생략 */ } };
  function markSeen(ids) {
    const o = seenAll(), now = Date.now();
    ids.forEach((id) => {
      const it = state.items[id], p = state.cfg && state.cfg.projects.find((x) => x.id === id);
      o[id] = { key: it ? it.key : null, at: now };
      if (p && p.sid && it && it.key) o[p.sid + '@' + it.key] = { key: it.key, at: now }; // 여러 호 카드: 호마다 기억해 자리가 밀려도 그대로
    });
    seenSave(o);
  }
  // 이 카드의 호를 본 적이 있나. 보통 카드는 id 하나로, 여러 호 카드는 첫 장 기록·호마다 기록까지 본다.
  const seenOf = (p, it, seen) => {
    const s = seen[p.id];
    if (!p.sid || !it.key || (s && s.key === it.key)) return s;
    const b = seen[p.sid];
    return b && b.key === it.key ? b : seen[p.sid + '@' + it.key] || null;
  };

  /* ---------- 상태 ---------- */
  const pubTime = (p, it) => it.publishedAt || (it.date ? at(it.date, (p.schedule && p.schedule.time) || '00:00') : null);
  const isFresh = (p, it, now) => {
    const t = pubTime(p, it);
    if (!t || t > now) return false;
    if (p.group === 'daily') return dayKey(t) === dayKey(now);
    return now - t < (p.schedule && p.schedule.every === 'quarter' ? 14 : 3) * DAY;
  };

  function statusOf(p, it, now) {
    if (it.empty) return { cls: 'idle', text: p.emptyText || '첫 호를 기다리는 중' };
    if (it.status) return it.status;
    if (!p.schedule) return { cls: p.group === 'always' ? 'idle' : 'ok', text: fill(p.statusText, it) || '언제든 열려 있어요' };
    if (p.schedule.every === 'quarter' && it.period) {
      const nq = nextQuarterEnd(it.period), due = Date.parse(nq + 'T00:00:00+09:00') + (p.schedule.lagDays || 45) * DAY;
      const [ny, nm] = nq.split('-').map(Number);
      if (now > due + 10 * DAY) return { cls: 'late', text: `예정보다 늦어지고 있어요 · ${ny}년 ${Math.ceil(nm / 3)}분기 공시` };
      const dk = dayKey(due), yr = dk.slice(0, 4) !== dayKey(now).slice(0, 4) ? dk.slice(0, 4) + '년 ' : '';
      return { cls: 'ok', text: `다음 공시 ${yr}${fmtDay(dk)} 무렵` };
    }
    const last = occ(p.schedule, now, -1), next = occ(p.schedule, now, +1);
    const t = pubTime(p, it);
    const pubKey = t ? dayKey(t) : it.date;
    if (last && pubKey && pubKey < dayKey(last)) {
      if (now - last < 3 * H) return { cls: 'wait', text: `새 호 준비 중 · ${hm(last)} 예정` };
      return { cls: 'late', text: `예정보다 늦어지고 있어요 · 마지막 호 ${fmtDay(pubKey)}` };
    }
    return { cls: 'ok', text: next ? `다음 호 ${fmtWhen(next, now)}` : '' };
  }

  /* ---------- 화면 ---------- */
  const state = { cfg: null, items: {}, last: 0 };
  const visible = () => state.cfg.projects.filter((p) => !p.hidden);

  function cardShell(p) {
    const a = document.createElement('a');
    a.className = 'card';
    a.href = abs(p.url);
    a.id = 'p-' + p.id;
    a.dataset.id = p.id;
    a.dataset.sid = p.sid || p.id;
    if (p.extra) { a.dataset.extra = '1'; a.dataset.absent = '1'; } // 둘째 호부터는 읽어서 호가 있을 때만 보인다
    a.style.setProperty('--ac', p.accent || '#86868b');
    a.innerHTML = `<div class="cvwrap"><div class="cv cv-loading"></div><i class="ud" aria-hidden="true"></i></div>
      <div class="meta">
        <div class="r0"><span class="eb"></span><span class="cad">${esc(cadText(p))}</span></div>
        <b class="name">${esc(p.name)}</b>
        <div class="r2">${esc(p.kind || '')}</div>
        <p class="hl" data-textfit="off" hidden></p>
        <p class="sm">${esc(p.desc || '')}</p>
        <i class="gap"></i>
        <div class="st"><i class="dot"></i><span>불러오는 중</span></div>
      </div>`;
    const mark = () => { markSeen([p.id]); recordUse(p.sid || p.id); paintRead(); };
    a.addEventListener('click', mark);
    a.addEventListener('auxclick', (e) => { if (e.button === 1) mark(); });
    return a;
  }

  function fillCard(p, it, now) {
    const a = document.getElementById('p-' + p.id);
    if (!a) return;
    state.items[p.id] = it;
    a.dataset.absent = it.absent ? '1' : '';
    if (it.absent) return;
    if (it.link) a.href = it.link;
    $('.cv', a).replaceWith(buildCover(p, it));
    const dateText = it.dateText != null ? it.dateText : it.date ? fmtDay(it.date) : '';
    $('.r2', a).textContent = it.empty ? `${p.kind || ''} · 아직 발행 전` : [it.label, dateText].filter(Boolean).join(' · ') || p.kind || '';
    const hl = $('.hl', a), sm = $('.sm', a);
    hl.textContent = it.title || '';
    hl.hidden = !it.title;
    hl.classList.toggle('dup', coverShowsTitle(p)); // 표지에 이미 제목이 있으면 큰 화면에선 숨김
    // 요약은 앱이 직접 써서 준 것만 전시한다(2026-12-02 선생님 "가판대가 따로 돌아서 요약하지 말고"):
    // 앱 자료의 summary 칸(목록 JSON·hub.json·코멘트) > summaries.json(앱이 직접 넣은 줄·지난 호 기록) > 설명
    const curated = ((state.summaries || {})[p.sid || p.id] || {})[it.key];
    sm.textContent = it.summary || curated || ((it.empty || !it.title) ? p.desc || '' : '');
    sm.hidden = !sm.textContent;
    const s = p.extra ? { cls: 'idle', text: fill(p.source.stackStatus, it) || '지난 호' } : statusOf(p, it, now);
    $('.st', a).className = 'st ' + s.cls;
    $('.st span', a).textContent = s.text;
    a.dataset.fresh = isFresh(p, it, now) ? '1' : '';
  }

  function failCard(p, err) {
    const a = document.getElementById('p-' + p.id);
    if (!a) return;
    if (p.extra) { state.items[p.id] = { key: null, absent: true }; a.dataset.absent = '1'; return; } // 목록을 못 읽으면 첫 장만 알린다
    const old = state.items[p.id];
    if (old && !old.failed) { // 앞서 읽은 카드가 있으면 그대로 두고 상태 줄만 알린다(연결이 잠깐 끊긴 것)
      $('.st', a).className = 'st idle';
      $('.st span', a).textContent = '연결이 끊겨 앞서 읽은 것을 보여 드려요';
      console.warn('[가판대]', p.id, err);
      return;
    }
    state.items[p.id] = { key: null, failed: true };
    $('.cv', a).replaceWith(buildCover({ ...p, cover: { style: 'plain' } }, { title: p.desc }));
    $('.hl', a).hidden = true;
    $('.sm', a).textContent = p.desc || '';
    $('.sm', a).hidden = false;
    $('.st', a).className = 'st err';
    $('.st span', a).textContent = '목록을 읽지 못했어요 · 눌러서 바로 가기';
    console.warn('[가판대]', p.id, err);
  }

  // 읽음/안 읽음 표시를 다시 칠한다.
  function paintRead() {
    const seen = seenAll(), now = Date.now();
    let unread = 0, first = null;
    visible().forEach((p) => {
      const a = document.getElementById('p-' + p.id), it = state.items[p.id];
      if (!a || !it || it.absent) return;
      const s = seenOf(p, it, seen);
      const eb = $('.eb', a);
      let cls = '', text = '';
      if (it.failed) { cls = ''; text = ''; }
      else if (!it.key) { if (s) { cls = 'seen'; text = `마지막으로 연 날 · ${relDay(s.at, now)}`; } }
      else if (s && s.key === it.key) { cls = 'seen'; text = `봤어요 · ${relDay(s.at, now)}`; }
      else { cls = 'new'; text = a.dataset.fresh ? '새로 나왔어요' : '아직 안 봤어요'; }
      const counts = cls === 'new' && (!p.extra || !!a.dataset.fresh); // 지난 호는 새로 나온 것일 때만 셈
      if (counts) { unread++; first = first || a; }
      eb.className = 'eb ' + cls;
      eb.textContent = text;
      a.classList.toggle('unread', counts);
    });
    const pill = $('#unread');
    pill.hidden = !unread;
    $('#unread-n').textContent = unread;
    pill.onclick = () => showTab('new', true);
    state.unread = unread;
    paintTabs();
    document.title = (unread ? `(${unread}) ` : '') + (state.cfg.title || '석스 가판대');
  }

  // 모든 카드를 가장 큰 카드 높이에 맞춘다(글은 자르지 않고, 남는 자리는 상태 줄 위로).
  // 탭의 카드가 한 줄에 다 들어가면 좋으니, 넘칠 때는 카드 너비를 조금 줄여 한 줄에 담는다.
  // (넓은 화면 모드에서만 효과가 있다. 2열·1열 모드는 CSS가 --cw를 쓰지 않는다.)
  // 200px까지 줄여도 안 들어가면 카드 사이를 14px로 좁히고 176px까지 줄인다(시장·투자 6장이 PC·노트북·태블릿 가로에서 한 줄 — 2026-11-26).
  // 그래도 CW_MIN2보다 좁아지면 줄이지 않고 다음 줄로 넘긴다('전체' 탭처럼 많은 경우).
  const CW_MIN = 200, CW_GAP = 22, CW_MIN2 = 176, CW_GAP2 = 14;
  function fitCols(cards) {
    const board = $('#main');
    if (!board) return;
    board.style.removeProperty('--cw');
    board.style.removeProperty('--cg');
    board.classList.remove('narrow');
    if (HCARD.matches || LIST_MODE.matches || board.classList.contains('many')) return; // 2열·1열 모드와 질문 탭 가로 카드(.many)는 CSS가 --cw를 쓰지 않는다
    const cs = getComputedStyle(board);
    const base = parseFloat(cs.getPropertyValue('--cw')) || 236;
    const n = cards.length;
    if (n < 2) return;
    const w = board.clientWidth - parseFloat(cs.paddingLeft || 0) - parseFloat(cs.paddingRight || 0);
    if (n * base + (n - 1) * CW_GAP <= w) return;
    const cw = Math.floor((w - (n - 1) * CW_GAP) / n);
    if (cw >= CW_MIN) { board.style.setProperty('--cw', cw + 'px'); return; }
    const cw2 = Math.floor((w - (n - 1) * CW_GAP2) / n);
    if (cw2 >= CW_MIN2) {
      board.style.setProperty('--cw', Math.min(cw2, CW_MIN) + 'px');
      board.style.setProperty('--cg', CW_GAP2 + 'px');
      board.classList.add('narrow');
    }
  }
  // 탭마다 한 화면: 탭 막대를 위에 붙였을 때 카드가 창 아래로 넘치면 카드 안 여백·글 간격을 좁힌다(.tight).
  // 표지 비율(3:4)과 글자는 그대로라 표지 그림이 잘리지 않는다. 좁혀도 안 들어가면(전체 탭처럼) 원래 크기로 둔다.
  // 휴대폰 세로 목록은 원래 내려 읽으니 건드리지 않는다. 요약 길이가 매일 달라도 열 때마다 다시 잰다.
  const LIST_MODE = window.matchMedia ? matchMedia('(max-width:600px) and (orientation:portrait)') : { matches: false };
  const FIT_PAD = 10;
  function fitsScreen(withFold) { // withFold: 접힌 목록 줄까지 한 화면에 드는가
    const main = $('#main'), grid = $('#grid'), bar = $('.tabsbar'), nav = $('.gnav');
    if (!main || !grid || !bar || !nav) return true;
    const fold = $('#fold'), end = withFold && fold && !fold.hidden ? fold : grid;
    const need = end.getBoundingClientRect().bottom - main.getBoundingClientRect().top; // 스크롤과 상관없는 탭 막대 아래 높이
    const room = innerHeight - nav.getBoundingClientRect().height - bar.getBoundingClientRect().height - FIT_PAD;
    return need <= room;
  }
  function sizeCards(cards) {
    document.querySelectorAll('.card').forEach((c) => { c.style.minHeight = ''; });
    fitCols(cards);
    const max = Math.max(0, ...cards.map((c) => c.getBoundingClientRect().height));
    if (max > 0) cards.forEach((c) => { c.style.minHeight = Math.ceil(max) + 'px'; });
  }
  // 탭 설정에 many:true가 있는 탭만(옛 질문 탭 — 2026-11-29 Seok's Question 폐간으로 지금은 없음, 코드는 남겨 둠): 넓은 화면에서 카드가 6장 이상이면 세로 카드 두 줄이 한 화면을 넘으니,
  // 가로 카드(표지 왼쪽)를 3열(6장까지)·4열로 놓는다(.many). 다른 탭은 원래 세로 카드.
  const HCARD = window.matchMedia ? matchMedia('(max-width:1024px) and (orientation:portrait), (max-width:1024px) and (max-height:540px), (orientation:landscape) and (max-height:540px)') : { matches: false };
  function equalize() {
    // 글자 맞춤(core/ui/textfit.js)이 앞 폭에 맞춰 둔 자간을 걷고 잰 뒤 다시 다듬는다 — 카드 요약은 줄을 늘리지 않으니 높이가 그대로
    const TF = window.TextFit; if (TF && TF.on) document.querySelectorAll('.card .sm').forEach(TF.reset);
    try { equalizeCards(); } finally { if (TF && TF.on && $('#main')) TF.run($('#main')); }
  }
  function equalizeCards() {
    const board = $('#main');
    const cards = [...document.querySelectorAll('.card')].filter((c) => !c.hidden);
    if (board) {
      // 가로 카드 여러 열은 탭 설정에 many:true가 있는 탭(질문)에서만 — 다른 탭('새로 나온 것' 등)은 원래 세로 카드 그대로(2026-11-25 선생님 요청)
      const manyTab = !!((state.tabs || []).find((t) => t.id === state.tab) || {}).many;
      const many = manyTab && !HCARD.matches && !LIST_MODE.matches && cards.length > 5;
      board.classList.toggle('many', many);
      board.classList.toggle('many6', manyTab && cards.length > 5); // 2열 가로 카드(태블릿 세로)에서도 6장 넘으면 좁힐 때 표지 칸을 더 줄인다
      board.style.setProperty('--mc', cards.length > 6 ? 4 : 3);
      board.classList.remove('tight');
    }
    sizeCards(cards);
    if (!board || !cards.length || LIST_MODE.matches || fitsScreen(true)) return;
    board.classList.add('tight');
    sizeCards(cards);
    if (!fitsScreen()) { board.classList.remove('tight'); sizeCards(cards); } // 접힌 줄이 조금 넘쳐도 카드가 다 들면 좁힌 채로 둔다
  }
  let eqTimer = 0;
  const equalizeSoon = () => { clearTimeout(eqTimer); eqTimer = setTimeout(equalize, 120); };

  /* ---------- 자주 쓴 순서 · 탭 안 갈래 · 접기 (2026-12-03 선생님 "최근에 많이 이용한 순으로 한 줄, 나머지는 접어두자 … 탭 안에 탭") ---------- */
  // 카드를 누른 시각을 기기에만 적는다(서버로 안 보냄). 순서는 월요일(KST)마다 한 번, 지난 7일 연 횟수로 정하고 주중엔 바꾸지 않는다.
  // 새로 올라온 앱(projects.json added 날짜부터 7일)은 맨 앞. 갈래(탭 설정 subs, 또는 split:"shelf"의 정보지·도구)가 있는 탭만: 갈래 칩 + '전체'일 때 한 줄 넘는 카드는 접힌 목록으로.
  const USESTORE = 'seoks-hub-use-v1';
  function useLoad() { try { return JSON.parse(localStorage.getItem(USESTORE)) || {}; } catch (err) { return {}; } }
  function useSave(u) { try { localStorage.setItem(USESTORE, JSON.stringify(u)); } catch (err) { /* 저장 못 해도 그만 */ } }
  function weekStart(t) { // 이번 주 월요일 0시(KST)의 시각
    const d = new Date(t + KST); const wd = (d.getUTCDay() + 6) % 7;
    return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - wd) - KST;
  }
  function recordUse(id) {
    const u = useLoad(); u.log = u.log || {};
    const now = Date.now(), cut = now - 35 * DAY;
    u.log[id] = (u.log[id] || []).filter((t) => t > cut).concat(now).slice(-200);
    useSave(u);
  }
  function weeklyCounts() {
    const u = useLoad(), ws = weekStart(Date.now());
    if (u.rank && u.rank.week === ws) return u.rank.counts || {};
    const counts = {};
    Object.entries(u.log || {}).forEach(([id, ts]) => { const n = ts.filter((t) => t >= ws - 7 * DAY && t < ws).length; if (n) counts[id] = n; });
    u.rank = { week: ws, counts }; useSave(u);
    return counts;
  }
  const projOf = (sid) => (state.cfg.projects || []).find((p) => (p.sid || p.id) === sid) || {};
  function addedFresh(sid) { const a = projOf(sid).added; return !!a && Date.now() - new Date(a + 'T00:00:00+09:00').getTime() < 7 * DAY; }
  function rankCards(cards, ord) {
    const counts = weeklyCounts();
    const base = (c, i) => (Array.isArray(ord) && ord.indexOf(c.dataset.sid) >= 0 ? ord.indexOf(c.dataset.sid) : 50 + i);
    return cards.map((c, i) => ({ c, i, f: addedFresh(c.dataset.sid), a: projOf(c.dataset.sid).added || '', n: counts[c.dataset.sid] || 0, b: base(c, i) }))
      .sort((x, y) => (y.f - x.f) || (x.f && y.f ? y.a.localeCompare(x.a) : 0) || (y.n - x.n) || (x.b - y.b))
      .map((x) => x.c);
  }
  /* ---------- 내 순서 (2026-12-08 석스님 "앱 순서 내가 옮길 수 있도록 … 사람마다 보는 순서가 다를 수도") ---------- */
  // 탭마다 보는 사람이 정한 순서를 이 기기에만 적는다(서버로 안 보냄). 정해 두면 그 탭은 자주 쓴 순서 대신 이 순서 — 앞 6장이 카드, 나머지는 접힌 목록.
  // 순서에 없는 새 앱은 added 7일 동안 맨 앞, 그 뒤엔 맨 뒤. '기본 순서로'를 누르면 지운다.
  const ORDSTORE = 'seoks-hub-order-v1';
  function ordLoad() { try { return JSON.parse(localStorage.getItem(ORDSTORE)) || {}; } catch (err) { return {}; } }
  function ordSave(o) { try { localStorage.setItem(ORDSTORE, JSON.stringify(o)); } catch (err) { /* 저장 못 하는 브라우저면 이번 화면에서만 */ } }
  const myOrder = (tid) => { const o = ordLoad()[tid]; return Array.isArray(o) && o.length ? o : null; };
  function applyMine(mine, cards) {
    const pos = (sid) => { const i = mine.indexOf(sid); return i >= 0 ? i : addedFresh(sid) ? -1 : 1000; };
    const r = cards.map((c, i) => ({ c, i })).sort((x, y) => pos(x.c.dataset.sid) - pos(y.c.dataset.sid) || x.i - y.i).map((x) => x.c);
    r.forEach((c, i) => { c.style.order = i; });
    return r;
  }
  const sidsOf = (cards) => [...new Set(cards.map((c) => c.dataset.sid))];
  function defaultOrder(t, cards) {
    const ord = t && t.order;
    if (t && (t.rank || (Array.isArray(t.subs) && t.subs.length))) return rankCards(cards, ord);
    if (Array.isArray(ord)) { const ix = (c) => { const i = ord.indexOf(c.dataset.sid); return i < 0 ? 99 : i; }; return cards.map((c, i) => ({ c, i })).sort((x, y) => ix(x.c) - ix(y.c) || x.i - y.i).map((x) => x.c); }
    return cards.slice();
  }
  const tabCards = () => [...document.querySelectorAll('#grid .card')].filter((c) => !c.hidden);
  state.edit = null; state.editList = null;
  function startEdit() {
    const t = (state.tabs || []).find((x) => x.id === state.tab);
    if (!t || t.id === 'new') return;
    const cards = [...document.querySelectorAll('#grid .card')].filter((c) => c.dataset.absent !== '1' && (t.id === 'all' ? !c.dataset.extra : c.dataset.tab === t.id))
      .map((c, i) => ({ c, i })).sort((x, y) => (+x.c.style.order || 0) - (+y.c.style.order || 0) || x.i - y.i).map((x) => x.c);
    state.edit = t.id; state.editList = sidsOf(cards);
    showTab(t.id);
  }
  function endEdit() { state.edit = null; state.editList = null; showTab(state.tab); }
  function saveEdit() { const o = ordLoad(); o[state.edit] = state.editList.slice(); ordSave(o); }
  function resetEdit() {
    const o = ordLoad(); delete o[state.edit]; ordSave(o);
    const t = (state.tabs || []).find((x) => x.id === state.edit);
    state.editList = sidsOf(defaultOrder(t, tabCards()));
    showTab(state.edit);
  }
  function moveBy(sid, d) {
    const L = state.editList, i = L.indexOf(sid), j = i + d;
    if (i < 0 || j < 0 || j >= L.length) return;
    [L[i], L[j]] = [L[j], L[i]];
    saveEdit(); applyMine(L, tabCards()); equalizeSoon();
  }
  function paintEdit() {
    $('#subs').hidden = true; $('#fold').hidden = true;
    $('#main').classList.add('editing');
    const cards = tabCards();
    applyMine(state.editList, cards);
    cards.forEach((c) => {
      const w = $('.cvwrap', c);
      if (!w || $('.edc', w)) return;
      w.insertAdjacentHTML('beforeend', '<span class="edc"><button type="button" class="mv" data-mv="-1" aria-label="앞으로">‹</button><span class="grip" role="img" aria-label="끌어서 옮기기">⠿</span><button type="button" class="mv" data-mv="1" aria-label="뒤로">›</button></span>');
    });
  }
  function clearEdit() {
    const m = $('#main'); if (m) m.classList.remove('editing');
    document.querySelectorAll('#grid .edc').forEach((e) => e.remove());
  }
  function bindEdit() {
    const grid = $('#grid');
    // 고치는 동안 카드를 눌러도 앱이 열리지 않게(화살표만 받는다)
    grid.addEventListener('click', (e) => {
      if (!state.edit) return;
      const card = e.target.closest('.card'); if (!card) return;
      e.preventDefault(); e.stopPropagation();
      const b = e.target.closest('[data-mv]');
      if (b) moveBy(card.dataset.sid, +b.dataset.mv);
    }, true);
    grid.addEventListener('dragstart', (e) => { if (state.edit) e.preventDefault(); });
    let drag = null;
    grid.addEventListener('pointerdown', (e) => {
      if (!state.edit || e.button > 0) return;
      const card = e.target.closest('.card');
      if (!card || e.target.closest('[data-mv]')) return;
      const grip = e.target.closest('.grip');
      if (e.pointerType !== 'mouse' && !grip) return; // 손가락은 손잡이로만 끈다(카드 위는 화면 내리기)
      e.preventDefault();
      drag = { sid: card.dataset.sid, x: e.clientX, y: e.clientY, id: e.pointerId, on: false };
      try { (grip || card).setPointerCapture(e.pointerId); } catch (err) { /* 무시 */ }
    });
    window.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.on) {
        if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
        drag.on = true;
        document.querySelectorAll('#grid .card').forEach((c) => c.classList.toggle('dragging', c.dataset.sid === drag.sid));
      }
      e.preventDefault();
      const under = document.elementFromPoint(e.clientX, e.clientY);
      const tc = under && under.closest('#grid .card');
      const L = state.editList;
      if (tc && tc.dataset.sid !== drag.sid && L) {
        const to = L.indexOf(tc.dataset.sid);
        if (to >= 0) { L.splice(L.indexOf(drag.sid), 1); L.splice(to, 0, drag.sid); applyMine(L, tabCards()); saveEdit(); }
      }
      if (e.clientY < 70) scrollBy(0, -14); else if (e.clientY > innerHeight - 70) scrollBy(0, 14);
    }, { passive: false });
    const drop = (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      document.querySelectorAll('#grid .card.dragging').forEach((c) => c.classList.remove('dragging'));
      drag = null; equalizeSoon();
    };
    window.addEventListener('pointerup', drop);
    window.addEventListener('pointercancel', drop);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && state.edit) endEdit(); });
  }
  function rowCap() { // 이 기기에서 카드 한 줄에 들어가는 장 수
    if (LIST_MODE.matches || HCARD.matches) return 4;
    const board = $('#main'); if (!board) return 6;
    const cs = getComputedStyle(board);
    const w = board.clientWidth - parseFloat(cs.paddingLeft || 0) - parseFloat(cs.paddingRight || 0);
    return Math.max(2, Math.floor((w + CW_GAP2) / (CW_MIN2 + CW_GAP2)));
  }
  state.sub = {}; state.open = {};
  /* ---------- 정보지 · 도구 (2026-12-22 석스님 "가판대를 정보지와 활용할 수 있는 도구로 나눠서 볼 수 있게") ---------- */
  // 프로그램의 shelf 값(read 정보지 · tool 도구 · play 놀이)이 원본. 안 적힌 새 카드도 사라지지 않게 일정이 있으면 정보지, 없으면 도구로 본다.
  // 탭 설정 split:"shelf"인 탭('전체' 포함)만 스위치를 띄운다. 마지막에 고른 쪽은 이 기기에만 적는다.
  const SHELFSTORE = 'seoks-hub-shelf-v1';
  const SHELVES = [
    { id: 'read', name: '정보지', hint: '읽는 것', icon: '<path d="M4 5.5h12.5v12a2 2 0 0 0 2 2H6a2 2 0 0 1-2-2z"/><path d="M16.5 9H20v8.5a2 2 0 0 1-2 2"/><path d="M7 9h6.5M7 12.5h6.5M7 16h4"/>' },
    { id: 'tool', name: '도구', hint: '써 보는 것', icon: '<path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h7M15 17h5"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="13" cy="17" r="2"/>' },
    { id: 'play', name: '놀이', hint: '노는 것', icon: '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M9 9h.01M15 9h.01M12 12h.01M9 15h.01M15 15h.01"/>' },
  ];
  // 안쪽 탭(갈래 단추)은 금융·놀이 두 탭에만 있고 모양은 하나다(2026-12-22 석스님 "탭을 넣는건 금융과 놀이만, 이 둘의 버튼을 통일시켜").
  // 갈래마다 아이콘과 색 하나. 새 갈래를 projects.json subs에 더하면 여기에도 한 줄 적는다(안 적으면 '모두' 아이콘·먹색).
  const SUBART = {
    all: { ac: '#1d1d1f', icon: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.8"/>' },
    read: { ac: '#c8432c', icon: SHELVES[0].icon },
    tool: { ac: '#0068d1', icon: SHELVES[1].icon },
    puzzle: { ac: '#8440cf', icon: '<path d="M4.5 8.5h4a2.3 2.3 0 1 1 4 0h4v4a2.3 2.3 0 1 1 0 4v3.5h-12z"/>' },
    together: { ac: '#1a7f54', icon: '<circle cx="8.5" cy="8.5" r="3"/><circle cx="16.5" cy="9.5" r="2.4"/><path d="M3 19c.3-3.4 2.4-5.2 5.5-5.2S13.7 15.6 14 19"/><path d="M15.5 14.3c3-.4 5 1.2 5.5 4.2"/>' },
    challenge: { ac: '#b6530c', icon: '<path d="M6 21V4"/><path d="M6 5c4-2.2 7.5 2.2 12.5 0v8.5c-5 2.2-8.5-2.2-12.5 0"/>' },
  };
  const shelfOf = (sid) => { const p = projOf(sid); return SHELVES.some((g) => g.id === p.shelf) ? p.shelf : p.tab === 'play' ? 'play' : p.schedule ? 'read' : 'tool'; };
  const shelfLoad = () => { try { return JSON.parse(localStorage.getItem(SHELFSTORE)) || {}; } catch (err) { return {}; } };
  const isShelf = (t) => !!t && t.split === 'shelf';
  function subsOf(t, cards) {
    if (!isShelf(t)) return t && Array.isArray(t.subs) ? t.subs : [];
    const list = SHELVES.map((g) => ({ ...g, ids: sidsOf(cards).filter((sid) => shelfOf(sid) === g.id) })).filter((g) => g.ids.length);
    return list.length > 1 ? list : [];
  }
  const curSub = (t, subs) => {
    const want = state.sub[t.id] || (isShelf(t) ? shelfLoad()[t.id] || t.start : null);
    return subs.some((g) => g.id === want) ? want : 'all';
  };
  function pickSub(t, id) {
    state.sub[t.id] = id;
    if (isShelf(t)) {
      const o = shelfLoad(); o[t.id] = id;
      try { localStorage.setItem(SHELFSTORE, JSON.stringify(o)); } catch (err) { /* 저장 못 해도 그만 */ }
      try { history.replaceState(null, '', '#' + t.id + '/' + id); } catch (err) { /* 무시 */ }
    }
  }
  // 주소 #market/tool 처럼 탭과 갈래를 함께 적을 수 있다. 탭 id를 돌려준다(모르는 탭이면 null).
  function fromAddress() {
    let h = ''; try { h = decodeURIComponent(location.hash.slice(1)); } catch (err) { h = ''; }
    const [tab, sub] = h.split('/');
    const t = state.tabs.find((x) => x.id === tab);
    if (!t) return null;
    if (sub && (sub === 'all' || SHELVES.some((g) => g.id === sub))) state.sub[t.id] = sub;
    return t.id;
  }
  function paintSubs(t, cards, ord) {
    const box = $('#subs'), fold = $('#fold');
    if (!box || !fold) return;
    box.hidden = true; fold.hidden = true; box.innerHTML = ''; fold.innerHTML = '';
    if (!t) return false;
    const mine = t.id !== 'new' ? myOrder(t.id) : null; // 보는 사람이 정한 순서가 있으면 그 순서(자주 쓴 순서보다 먼저)
    const subs = subsOf(t, cards);
    if (!subs.length) { // 갈래 없는 탭('전체'·'오늘' 포함)도 6장 넘으면 나머지는 접는다(2026-12-04 선생님 "가판대 전체에서 보여지는 건 6개까지만")
      const vis = mine ? applyMine(mine, cards) : cards.slice().sort((a, b) => (+a.style.order || 0) - (+b.style.order || 0));
      return foldRest(t, vis, MAXSHOW);
    }
    const cur = curSub(t, subs);
    const shelf = isShelf(t);
    const has = sidsOf(cards);
    const btn = (g) => {
      const art = SUBART[g.id] || SUBART.all;
      const n = g.id === 'all' ? has.length : g.ids.filter((sid) => has.includes(sid)).length;
      return `<button type="button" class="sub" data-sub="${esc(g.id)}" style="--sa:${art.ac}" aria-pressed="${g.id === cur}" aria-label="${esc(g.name)} ${n}개"><span class="si"><svg viewBox="0 0 24 24" aria-hidden="true">${art.icon}</svg></span><span class="sn">${esc(g.name)}</span><span class="sc">${n}</span><i class="sdot" aria-hidden="true"></i></button>`;
    };
    box.innerHTML = `<div class="sw">${[{ id: 'all', name: '모두' }, ...subs].map(btn).join('')}</div>`;
    box.hidden = false;
    box.querySelectorAll('.sub').forEach((b) => b.addEventListener('click', () => { pickSub(t, b.dataset.sub); showTab(t.id); }));
    const ranked = mine ? applyMine(mine, cards) : defaultOrder(t, cards); // 자주 쓴 순서는 subs가 있거나 rank:true인 탭만
    ranked.forEach((c, i) => { c.style.order = i; });
    if (cur !== 'all') {
      const ids = (subs.find((g) => g.id === cur) || {}).ids || [];
      ranked.forEach((c) => { if (!ids.includes(c.dataset.sid)) c.hidden = true; });
      if (shelf) { paintSubDots(); return foldRest(t, ranked.filter((c) => !c.hidden), Math.min(rowCap(), MAXSHOW), t.id + '/' + cur); }
      return true;
    }
    paintSubDots();
    return foldRest(t, ranked, Math.min(rowCap(), MAXSHOW));
  }
  // 갈래 단추의 파란 점: 그쪽에 아직 안 본 새 호가 있을 때
  function paintSubDots() {
    const t = (state.tabs || []).find((x) => x.id === state.tab);
    const unread = [...document.querySelectorAll('#grid .card.unread')].filter((c) => c.dataset.tab === state.tab).map((c) => c.dataset.sid);
    document.querySelectorAll('#subs .sub').forEach((b) => {
      const g = !isShelf(t) && ((t && t.subs) || []).find((x) => x.id === b.dataset.sub);
      b.classList.toggle('has-new', unread.some((sid) => (g ? g.ids.includes(sid) : shelfOf(sid) === b.dataset.sub)));
    });
  }
  const MAXSHOW = 6; // 한 화면에 카드로 보이는 최대 장 수 — 나머지는 접힌 목록(2026-12-04 선생님)
  function foldRest(t, ranked, cap, key = t.id) {
    const fold = $('#fold');
    if (ranked.length <= cap) return true;
    const rest = ranked.slice(cap);
    if (!state.open[key]) rest.forEach((c) => { c.hidden = true; });
    const mini = rest.map((c) => {
      const cv = $('.cv', c);
      // 표지 SVG의 id를 바꿔 붙인다(같은 id가 숨은 카드 안에 있으면 그라데이션이 비어 보임)
      const art = cv ? cv.innerHTML.replace(/id="([^"]+)"/g, 'id="$1-mini"').replace(/url\(#([^)]+)\)/g, 'url(#$1-mini)').replace(/href="#([^"]+)"/g, 'href="#$1-mini"') : '';
      return `<a class="mini" href="${esc(c.getAttribute('href'))}" data-sid="${esc(c.dataset.sid)}" style="--ac:${esc(c.style.getPropertyValue('--ac'))}"><span class="mcv ${cv ? esc(cv.className) : ''}">${art}</span><span class="mn">${esc(($('.name', c) || {}).textContent || '')}</span></a>`;
    }).join('');
    fold.innerHTML = state.open[key]
      ? `<button type="button" class="foldbtn" id="foldbtn">접기 ▴</button>`
      : `<span class="fl">나머지 ${rest.length}개</span><div class="minis">${mini}</div><button type="button" class="foldbtn" id="foldbtn">모두 펼치기 ▾</button>`;
    fold.hidden = false;
    fold.querySelectorAll('.mini').forEach((m) => m.addEventListener('click', () => { recordUse(m.dataset.sid); markSeen([m.dataset.sid]); }));
    $('#foldbtn').addEventListener('click', () => { state.open[key] = !state.open[key]; showTab(t.id); });
    return true;
  }

  /* ---------- 탭 ---------- */
  // 탭: '새로 나온 것'(안 본 호) · projects.json의 tabs · '전체'. 프로젝트는 tab 값으로 들어간다.
  const tabOf = (p) => ((state.cfg.tabs || []).some((t) => t.id === p.tab) ? p.tab : 'etc');
  // 섹션 전용 주소(/market/ /play/ /bio/ /library/ — 2026-11-29 /curious/는 질문 폐간으로 지움): <html data-scope="탭 id"> 이면 그 탭 하나만 보인다(2026-11-28 선생님 요청 — 학생에게 생명만 주기 등).
  const SCOPE = document.documentElement.getAttribute('data-scope') || '';
  function buildTabs(cfg) {
    const ps = cfg.projects.filter((p) => !p.hidden);
    const tabs = (cfg.tabs || []).filter((t) => ps.some((p) => p.tab === t.id));
    if (SCOPE) return tabs.filter((t) => t.id === SCOPE);
    if (ps.some((p) => tabOf(p) === 'etc')) tabs.push({ id: 'etc', name: '그 밖의 것', note: '' });
    return [{ id: 'new', name: '오늘' }, ...tabs, { id: 'all', name: '전체', note: cfg.allNote || '' }]; // 설정 탭(브라우저 Claude 요약)은 2026-12-02 없앰
  }

  function layout(cfg) {
    const gi = (id) => { const i = (cfg.groups || []).findIndex((g) => g.id === id); return i < 0 ? 99 : i; };
    const ps = cfg.projects.filter((p) => !p.hidden).map((p, i) => ({ p, i }))
      .sort((x, y) => gi(x.p.group) - gi(y.p.group) || x.i - y.i).map((x) => x.p); // 자주 나오는 순서
    state.tabs = buildTabs(cfg);
    const bar = $('#tabs');
    const GEAR = '<svg class="gear" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8.6a3.4 3.4 0 1 0 0 6.8 3.4 3.4 0 0 0 0-6.8Zm8.1 4.6-1.6-.4a6.8 6.8 0 0 0-.5-1.3l.9-1.4a.6.6 0 0 0-.1-.8l-1.1-1.1a.6.6 0 0 0-.8-.1l-1.4.9a6.8 6.8 0 0 0-1.3-.5l-.4-1.6a.6.6 0 0 0-.6-.5h-1.6a.6.6 0 0 0-.6.5l-.4 1.6a6.8 6.8 0 0 0-1.3.5l-1.4-.9a.6.6 0 0 0-.8.1L5.1 8.3a.6.6 0 0 0-.1.8l.9 1.4a6.8 6.8 0 0 0-.5 1.3l-1.6.4a.6.6 0 0 0-.5.6v1.6c0 .3.2.5.5.6l1.6.4c.1.5.3.9.5 1.3l-.9 1.4a.6.6 0 0 0 .1.8l1.1 1.1c.2.2.5.2.8.1l1.4-.9c.4.2.8.4 1.3.5l.4 1.6c.1.3.3.5.6.5h1.6c.3 0 .5-.2.6-.5l.4-1.6c.5-.1.9-.3 1.3-.5l1.4.9c.3.1.6.1.8-.1l1.1-1.1c.2-.2.2-.5.1-.8l-.9-1.4c.2-.4.4-.8.5-1.3l1.6-.4c.3-.1.5-.3.5-.6v-1.6a.6.6 0 0 0-.5-.6Z"/></svg>';
    bar.innerHTML = state.tabs.map((t) => t.settings
      ? `<button class="tab tab-set" role="tab" type="button" data-tab="${esc(t.id)}" aria-selected="false" aria-label="설정">${GEAR}<span class="tl">${esc(t.name)}</span></button>`
      : `<button class="tab" role="tab" type="button" data-tab="${esc(t.id)}" aria-selected="false">${esc(t.name)}<i class="tdot" aria-hidden="true"></i><em class="tn"></em></button>`).join('');
    bar.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => showTab(b.dataset.tab, true)));
    const main = $('#main');
    main.innerHTML = '<p class="tabnote" id="tabnote" hidden></p><div class="subs" id="subs" role="group" aria-label="갈래" hidden></div><div class="grid" id="grid"></div><div class="fold" id="fold" hidden></div><p class="empty" id="empty" hidden></p><section class="settings" id="settings" hidden></section>';
    ps.forEach((p) => { const c = cardShell(p); c.dataset.tab = tabOf(p); $('#grid').appendChild(c); });
  }

  function paintTabs() {
    const unreadCards = [...document.querySelectorAll('#grid .card.unread')];
    document.querySelectorAll('.tab').forEach((b) => {
      const t = b.dataset.tab;
      if (t === 'settings') return;
      const n = t === 'new' ? unreadCards.length : t === 'all' ? 0 : unreadCards.filter((c) => c.dataset.tab === t).length;
      $('.tn', b).textContent = t === 'new' && n ? n : '';
      b.classList.toggle('has-new', t !== 'new' && n > 0);
    });
    paintSubDots();
    paintTabNote();
  }

  function paintTabNote() {
    const el = $('#tabnote');
    if (!el) return;
    if (state.tab === 'new') {
      const n = state.unread || 0;
      el.innerHTML = n ? `아직 안 본 새 호가 <b>${n}개</b> 있어요.<button class="textbtn" id="allread" type="button">모두 봤어요로 표시 ›</button>` : '';
      const btn = $('#allread');
      if (btn) btn.addEventListener('click', () => {
        markSeen(visible().filter((p) => state.items[p.id] && state.items[p.id].key).map((p) => p.id));
        paintRead(); showTab('new');
      });
    } else if (state.edit && state.edit === state.tab) {
      el.innerHTML = '<span class="edhint">손잡이 ⠿를 끌거나 화살표로 자리를 바꿔요 · 이 기기에만 저장돼요</span><button class="textbtn" id="ordreset" type="button">기본 순서로</button><button class="pillbtn" id="orddone" type="button">완료</button>';
      $('#ordreset').addEventListener('click', resetEdit);
      $('#orddone').addEventListener('click', endEdit);
    } else {
      const t = (state.tabs || []).find((x) => x.id === state.tab) || {};
      const can = state.tab !== 'new' && sidsOf([...document.querySelectorAll('#grid .card')].filter((c) => c.dataset.absent !== '1' && (state.tab === 'all' || c.dataset.tab === state.tab))).length > 1;
      const cur = isShelf(t) ? curSub(t, subsOf(t, [...document.querySelectorAll('#grid .card')].filter((c) => state.tab === 'all' || c.dataset.tab === state.tab))) : '';
      el.innerHTML = esc((t.notes || {})[cur] || t.note || '') + (can ? '<button class="textbtn ordbtn" id="ordstart" type="button">순서 바꾸기 ›</button>' : '');
      const b = $('#ordstart'); if (b) b.addEventListener('click', startEdit);
    }
    el.hidden = !el.textContent.trim();
  }

  function showTab(id, byUser) {
    if (!(state.tabs || []).some((t) => t.id === id)) id = state.tabs[1] ? state.tabs[1].id : state.tabs[0] ? state.tabs[0].id : 'all';
    if (state.edit && state.edit !== id) { state.edit = null; state.editList = null; }
    state.tab = id;
    document.querySelectorAll('.tab').forEach((b) => b.setAttribute('aria-selected', b.dataset.tab === id ? 'true' : 'false'));
    let shown = 0;
    const ord = ((state.tabs || []).find((t) => t.id === id) || {}).order;
    document.querySelectorAll('#grid .card').forEach((c) => {
      // 데이터를 읽기 전에는 '새로 나온 것'을 가릴 수 없으니 모두 보여 준다. '전체' 탭은 프로그램마다 한 장(여러 호 카드는 첫 장만).
      const on = c.dataset.absent !== '1' && (id === 'all' ? !c.dataset.extra : id === 'new' ? (!state.ready || c.classList.contains('unread')) : c.dataset.tab === id);
      c.hidden = !on;
      // 탭에 순서(order: 프로그램 id 목록)가 있으면 그 순서로. 같은 프로그램의 여러 호는 붙어 있다.
      if (Array.isArray(ord)) { const i = ord.indexOf(c.dataset.sid); c.style.order = i < 0 ? 99 : i; } else c.style.order = '';
      if (on) shown++;
    });
    const tcfg = (state.tabs || []).find((t) => t.id === id);
    if (state.edit === id) paintEdit(); else { clearEdit(); paintSubs(tcfg, [...document.querySelectorAll('#grid .card')].filter((c) => !c.hidden), ord); }
    const empty = $('#empty');
    empty.hidden = shown > 0 || id === 'settings';
    // 설정 탭: 카드 대신 설정 화면(ai.js가 그린다)
    const set = $('#settings');
    if (set) {
      set.hidden = id !== 'settings';
      if (id === 'settings' && !set.dataset.mounted && window.HubAI) { window.HubAI.mount(set); set.dataset.mounted = '1'; }
    }
    empty.textContent = id === 'new' ? '새로 나온 건 모두 봤어요. 다음 호를 기다리는 중이에요.' : '아직 여기에 놓인 것이 없어요.';
    paintTabNote();
    try { sessionStorage.setItem(TABSTORE, id); } catch (err) { /* 무시 */ }
    if (byUser) {
      try { localStorage.setItem(TABSTORE, id); } catch (err) { /* 저장 못 해도 그만 */ }
      try { history.replaceState(null, '', '#' + id); } catch (err) { /* 무시 */ }
      const act = $('.tab[aria-selected="true"]');
      if (act) act.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' });
    }
    equalize();
    // 탭을 눌렀는데 카드가 화면 아래로 넘치면, 탭 막대가 위에 붙도록 올려서 한 화면에 담는다.
    if (byUser) {
      const bar = $('.tabsbar'), grid = $('#grid');
      const navH = $('.gnav').getBoundingClientRect().height;
      const barTop = bar.getBoundingClientRect().top + scrollY - navH;
      if (grid.getBoundingClientRect().bottom > innerHeight && scrollY < barTop - 2) scrollTo({ top: barTop, behavior: 'smooth' });
    }
  }

  function paintEyebrow(now) {
    const k = dayKey(now), [, m, d] = k.split('-').map(Number), o = state.cfg && state.cfg.owner;
    $('#eyebrow').textContent = `${m}월 ${d}일 ${WD[wdOf(k)]}요일 · ${greet(now)}${o ? ', ' + o : ''}`;
  }

  async function refresh() {
    const now = Date.now();
    state.last = now;
    paintEyebrow(now); // 켜 둔 채 날이 바뀌어도 오늘 날짜로
    let failed = 0;
    memo = new Map();
    state.summaries = await getJSON('summaries.json').catch(() => state.summaries || {});
    await Promise.all(visible().map(async (p) => {
      const ad = ADAPTERS[(p.source && p.source.type) || 'static'];
      try {
        if (!ad) throw new Error('모르는 형식: ' + (p.source && p.source.type));
        fillCard(p, await ad(p.source || {}), now);
      } catch (err) { failed++; failCard(p, err); }
    }));
    memo = null;
    clearTimeout(state.retry);
    state.tries = failed ? (state.tries || 0) + 1 : 0;
    if (failed && state.tries <= 3) state.retry = setTimeout(refresh, 60e3); // 하나라도 못 읽었으면 1분 뒤 다시(세 번까지, 그 뒤엔 20분마다)
    if (!failed || !state.okAt) state.okAt = now;
    $('#checked').textContent = `마지막 확인 ${hm(state.okAt)}`;
    paintRead();
    if (state.ready) showTab(state.tab); else equalize();
    // 설정 탭에 Claude API 키가 있으면: 요약 없는 새 호·바뀐 앱의 카드 문장을 바로 쓴다(ai.js, 끝나는 대로 카드에 들어감)
    if (window.HubAI) window.HubAI.run().catch(() => { /* 실패는 설정 화면에 적힌다 */ });
  }

  async function start() {
    try {
      state.cfg = await getJSON('projects.json');
    } catch (err) {
      $('#main').innerHTML = '<p class="oops">목록(projects.json)을 읽지 못했어요. 잠시 뒤 새로 고쳐 주세요.</p>';
      return;
    }
    const cfg = state.cfg;
    // 여러 호를 카드로 보이는 프로그램(source.stack: 최대 8): 최근 호부터 카드를 늘린다. 첫 장은 원래 id, 나머지는 id--2, id--3…
    if (SCOPE) cfg.projects = cfg.projects.filter((p) => p.tab === SCOPE);
    cfg.projects = cfg.projects.flatMap((p) => {
      const n = Math.min(8, Math.max(1, Math.floor(+(p.source && p.source.stack) || 1)));
      if (n < 2) return [p];
      return Array.from({ length: n }, (_, k) => ({ ...p, id: k ? `${p.id}--${k + 1}` : p.id, sid: p.id, extra: k > 0, source: { ...p.source, pick: k } }));
    });
    paintEyebrow(Date.now());
    if (cfg.title) { $('#brand').textContent = cfg.title; document.title = cfg.title; }
    if (cfg.headline) $('#headline').textContent = cfg.headline;
    if (cfg.credit) {
      const m = String(cfg.credit).match(/^(.*\bby)\s+(.+)$/i);
      $('#credit').innerHTML = m ? `<span>${esc(m[1])}</span> <em>${esc(m[2])}</em>` : `<em>${esc(cfg.credit)}</em>`;
    } else $('#credit').hidden = true;
    layout(cfg);
    bindEdit();
    if (window.HubAI) window.HubAI.init({
      projects: visible,
      item: (id) => state.items[id],
      summaries: () => state.summaries,
      fill,
      repaint: (p) => { const it = state.items[p.id]; if (!it) return; fillCard(p, it, Date.now()); paintRead(); equalizeSoon(); },
    });
    // 다른 주소의 앱이 '가판대'로 돌아오며 ?seen=<id>.<호 키(YYYY-MM-DD)>를 붙이면 그 호까지 읽음으로 적는다
    // (research.seoks.app은 비밀번호 뒤라 여기서 읽었는지 알 수 없어서 — 2026-12-16 석스님 "안 읽었으면 안 읽었다고").
    try {
      const q = new URLSearchParams(location.search).get('seen');
      const m = q && /^([a-z0-9]+)\.(\d{4}-\d{2}-\d{2})$/.exec(q);
      if (m && state.cfg.projects.some((x) => x.id === m[1])) {
        const o = seenAll(), cur = o[m[1]];
        if (!cur || !cur.key || String(cur.key) < m[2]) { o[m[1]] = { key: m[2], at: Date.now() }; seenSave(o); }
      }
      if (q) history.replaceState(null, '', location.pathname + location.hash);
    } catch (err) { /* 무시 */ }
    const asked = fromAddress();
    let saved = null; try { saved = localStorage.getItem(TABSTORE); } catch (err) { saved = null; }
    let comeback = null;
    try { const r = document.referrer ? new URL(document.referrer) : null; if (r && r.origin === location.origin && !/^\/(index\.html)?$/.test(r.pathname)) comeback = sessionStorage.getItem(TABSTORE); } catch (err) { comeback = null; }
    showTab(asked || (state.tabs.some((t) => t.id === comeback) ? comeback : 'new'));
    $('#forget').addEventListener('click', (e) => { e.preventDefault(); try { localStorage.removeItem(STORE); } catch (err) { /* 무시 */ } paintRead(); });
    await refresh();
    state.ready = true;
    // 주소에 탭이 없으면: 안 본 새 호가 있을 때 '새로 나온 것', 없으면 지난번에 본 탭(없으면 첫 분류)
    const fallback = saved && saved !== 'new' && saved !== 'settings' && state.tabs.some((t) => t.id === saved) ? saved : (state.tabs[1] || state.tabs[0]).id;
    // 프로그램을 보다가 '가판대' 단추로 돌아왔으면, 떠날 때 보던 탭 그대로
    let back = null;
    try {
      const r = document.referrer ? new URL(document.referrer) : null;
      if (r && r.origin === location.origin && !/^\/(index\.html)?$/.test(r.pathname)) back = sessionStorage.getItem(TABSTORE);
    } catch (err) { back = null; }
    if (back && !state.tabs.some((t) => t.id === back)) back = null;
    showTab(asked || back || (state.unread ? 'new' : fallback));
    window.addEventListener('hashchange', () => { const h = fromAddress(); if (h) showTab(h); });
    setInterval(() => { if (!document.hidden) refresh(); }, REFRESH);
    document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - state.last > 5 * 60e3) refresh(); });
    window.addEventListener('online', () => { state.tries = 0; refresh(); }); // 연결이 돌아오면 바로
    window.addEventListener('pageshow', (e) => { if (e.persisted) paintRead(); }); // 뒤로 가기로 돌아왔을 때
    let rzTimer = 0;
    window.addEventListener('resize', () => { clearTimeout(rzTimer); rzTimer = setTimeout(() => showTab(state.tab), 150); }); // 한 줄 장 수가 바뀌니 접기부터 다시
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(equalize);
    window.addEventListener('storage', (e) => { if (e.key === STORE) paintRead(); }); // 다른 탭에서 읽었을 때
  }

  start();
})();
