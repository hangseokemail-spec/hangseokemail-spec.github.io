/* 석스 가판대 — projects.json에 적힌 프로그램마다 발행 기록을 읽어 최신 호 표지를 보여 준다.
   새 호가 나오면 각 프로그램의 목록 파일이 바뀌므로, 이 페이지는 따로 고칠 필요가 없다.
   화면(2026-12-24 석스님이 고르심): 탭마다 모양이 다르다. 읽을거리는 책꽂이(books), 도구는 책장 칸(bays), 놀이는 만화 칸(comic), 사람은 책상 위(desk), 생명은 한 장(sheet), 전체는 목록(index). 탭에 look: card를 적으면 카드(cards). 접는 칸이 없다.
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


  /* ---------- 표지 ---------- */
  // 앱마다 projects.json의 tile 칸이 원본: line(짧은 한마디) · img(그림) · fg(앞에 서는 캐릭터) · bg(바탕색) · tone(글자 dark|light) · pos(그림 중심) · draw(아래 DRAW 이름).
  // tile이 없는 새 앱도 source.cover 그림과 이름으로 저절로 표지가 된다.
  const state = { cfg: null, items: {}, last: 0, tab: null, q: '', edit: false, un: new Set() };
  const R1 = (n) => Math.round(n * 10) / 10;
  const lineOf = (pts) => pts.map((p, i) => (i ? 'L' : 'M') + R1(p[0]) + ' ' + R1(p[1])).join('');
  const scale = (v, a, b, c, d) => c + (v - a) / ((b - a) || 1) * (d - c);
  const ST = { up: '#d2382b', bottom: '#ee9642', hold: '#77716a', deadcat: '#6fa5df', down: '#1f4e9e', top: '#7a3f9d' };
  const ST_KO = { up: '상승', bottom: '바닥', hold: '보류', deadcat: '반짝 반등', down: '하락', top: '꺾임' };
  // 그림 함수: (w, h, 이름 자리 높이, 그 앱 자료, 붙박이 점 자료) → SVG 안쪽. 자료가 없어도 그려져야 한다.
  const DRAW = {
    regime(w, h, t, it) {
      const v = it.regime; let s = '';
      const bh = h < 130 ? Math.max(8, h * 0.14) : Math.max(34, Math.min(76, h * 0.2)), by = h - bh;
      const sc = v ? v.scores.filter((x) => x.score >= 4) : [{ id: 'hold', score: 1 }, { id: 'bottom', score: 1 }, { id: 'down', score: 1 }];
      const sum = sc.reduce((a, x) => a + x.score, 0); let x = 0;
      sc.forEach((q, i) => {
        const bw = w * q.score / sum, f = Math.min(17, Math.max(13, bh * 0.3));
        s += `<rect class="grow" style="--i:${i}" x="${R1(x)}" y="${by}" width="${R1(bw + 1)}" height="${bh}" fill="${ST[q.id]}"/>`;
        if (bh > 28 && ST_KO[q.id].length * f < bw - 8) s += `<text x="${R1(x + bw / 2)}" y="${by + bh / 2 + f * 0.36}" text-anchor="middle" font-size="${f}" font-weight="700" fill="${q.id === 'bottom' || q.id === 'deadcat' ? '#14161c' : '#fff'}">${ST_KO[q.id]}</text>`;
        x += bw;
      });
      const c = v ? v.chart.slice(-110) : []; if (c.length < 5) return s;
      const lo = Math.min(...c.map((k) => k[1])), hi = Math.max(...c.map((k) => k[1]));
      const P = c.map((k, i) => [scale(i, 0, c.length - 1, 0, w - 22), scale(k[1], lo, hi, by - (h - t < 70 ? 5 : 14), t + (h - t < 70 ? 7 : 12)), k[3]]);
      let seg = [P[0]];
      for (let i = 1; i < P.length; i++) { seg.push(P[i]); if (i === P.length - 1 || P[i][2] !== P[i - 1][2]) { s += `<path d="${lineOf(seg)}" fill="none" stroke="${ST[P[i - 1][2]]}" stroke-width="${w > 420 ? 5 : 3.6}" stroke-linejoin="round" stroke-linecap="round"/>`; seg = [P[i]]; } }
      const e = P[P.length - 1];
      return `<g class="wipe">${s.slice(s.indexOf('<path'))}</g>` + s.slice(0, s.indexOf('<path')) + `<circle class="pop" cx="${e[0]}" cy="${R1(e[1])}" r="${h - t < 70 ? 5 : 8}" fill="#14161c" stroke="#fff" stroke-width="${h - t < 70 ? 2 : 3}"/>`;
    },
    radar(w, h, t, it, D) {
      const cx = w * D.rx, cy = h * 0.6, r = Math.max(3.2, Math.min(8, Math.sqrt(w * h) / 72));
      let s = `<rect width="${w}" height="${cy}" fill="#ffd9dc"/><rect y="${cy}" width="${w}" height="${h - cy}" fill="#d5e4fb"/><path d="M${cx} ${t}V${h}M0 ${cy}H${w}" stroke="#14213a" stroke-width="1.5" opacity=".55"/>`;
      D.radar.forEach(([x, y, up], i) => {
        const px = r + x * (w - 2 * r), py = up ? scale(y, 0, D.ry, r + 4, cy - r) : scale(y, D.ry, 1, cy + r, h - r - 4);
        if (py < t + r) return; // 이름 자리는 비운다
        s += `<circle class="pop" style="--i:${i % 16}" cx="${R1(px)}" cy="${R1(py)}" r="${r}" fill="${up ? '#d0364a' : '#2563c9'}" opacity="${x > D.rx ? 0.95 : 0.42}"/>`;
      });
      return s;
    },
    ta(w, h, t, it, D) {
      const C = D.candle, n = Math.min(C.length, Math.max(18, Math.floor(w / 13))), tight = h - t < 110 || w < 200;
      let c = C.slice(-n), bs = -1; // 바닥이 앞, 꼭대기가 뒤에 오는 구간을 고른다
      for (let o = 0; o + n <= C.length; o++) { const q = C.slice(o, o + n), a = q.reduce((m, k, i) => (k[2] < q[m][2] ? i : m), 0), z = q.reduce((m, k, i) => (k[1] > q[m][1] ? i : m), 0); if (a < n * 0.12 || a > n * 0.45 || z < n * 0.6 || z > n * 0.88) continue; const g = q[z][1] / q[a][2]; if (g > bs) { bs = g; c = q; } }
      const lo = Math.min(...c.map((k) => k[2])), hi = Math.max(...c.map((k) => k[1]));
      const y = (v) => scale(v, lo, hi, h - (h - t < 70 ? 12 : tight ? 18 : 46), t + (h - t < 70 ? 12 : tight ? 18 : 38)), step = w / n; let s = '', mi = 0, ma = 0;
      c.forEach((k, i) => { if (k[2] < c[mi][2]) mi = i; if (k[1] > c[ma][1]) ma = i; });
      c.forEach((k, i) => { const x = step * (i + 0.5), up = k[3] >= k[0], col = up ? '#ff5a52' : '#5b9bff', a = y(Math.max(k[0], k[3])), b = y(Math.min(k[0], k[3]));
        s += `<g class="grow" style="--i:${Math.round(i / 3)}"><path d="M${R1(x)} ${R1(y(k[1]))}V${R1(y(k[2]))}" stroke="${col}" stroke-width="1.6"/><rect x="${R1(x - step * 0.33)}" y="${R1(a)}" width="${R1(step * 0.66)}" height="${R1(Math.max(2, b - a))}" fill="${col}" rx="1"/></g>`; });
      const tag = (i, up) => { const x = Math.max(38, Math.min(w - 38, step * (i + 0.5))), yy = up ? y(c[i][2]) + 9 : y(c[i][1]) - 33; return `<g class="pop" style="--i:14"><rect x="${x - 30}" y="${yy}" width="60" height="25" rx="7" fill="${up ? '#25a45c' : '#fff'}"/><text x="${x}" y="${yy + 17.5}" text-anchor="middle" font-size="14" font-weight="800" fill="${up ? '#fff' : '#14211f'}">${up ? '매수' : '매도'}</text></g>`; };
      const flag = (i, up) => { const x = step * (i + 0.5), yy = up ? Math.min(h - 13, y(c[i][2]) + 4) : Math.max(t + 1, y(c[i][1]) - 15); return `<path class="pop" style="--i:14" d="${up ? `M${R1(x)} ${R1(yy)}l8 11h-16z` : `M${R1(x)} ${R1(yy + 11)}l8 -11h-16z`}" fill="${up ? '#2fc46f' : '#fff'}"/>`; };
      return s + (tight ? flag(mi, true) + flag(ma, false) : tag(mi, true) + tag(ma, false));
    },
    fund(w, h, t, it, D) { // 싼 회사와 비싼 회사를 저울 두 접시에 올린다
      const neg = D.fund.filter((v) => v < 0).length, pos = D.fund.length - neg, H = h - t, big = H > 120 && w > 200, cx = w / 2, arm = w * 0.29, tilt = Math.min(H * 0.08, 24);
      const pw = w * 0.36, base = h - (big ? 18 : 8), piv = t + H * (big ? 0.27 : 0.3), yL = piv - tilt, yR = piv + tilt, drop = H * (big ? 0.28 : 0.32), fs = Math.min(24, H * 0.13, Math.max(13, pw * 0.2));
      const pan = (x, y, n, col, tx) => { // 접시 하나: 줄 + 그릇 + 쌓인 공 (공 하나 = 회사 열둘쯤)
        const py = y + drop, br = Math.max(3, Math.min(pw * 0.085, H * 0.055)), k = Math.max(1, Math.round(n / D.fund.length * 21)); let g = '', left = k, row = 0;
        while (left > 0) { const m = Math.min(left, 7 - row); if (m < 1) break; for (let q = 0; q < m; q++) g += `<circle class="pop" style="--i:${row * 3 + q}" cx="${R1(x + (q - (m - 1) / 2) * br * 2.08)}" cy="${R1(py - br - row * br * 1.8)}" r="${R1(br)}" fill="${col}"/>`; left -= m; row++; }
        return `<path d="M${R1(x)} ${R1(y)}L${R1(x - pw / 2)} ${R1(py)}M${R1(x)} ${R1(y)}L${R1(x + pw / 2)} ${R1(py)}" stroke="#4a5263" stroke-width="1.6" fill="none"/>${g}<path d="M${R1(x - pw / 2)} ${R1(py)}h${R1(pw)}q${R1(-pw * 0.12)} ${R1(H * 0.1)} ${R1(-pw / 2)} ${R1(H * 0.1)}t${R1(-pw / 2)} ${R1(-H * 0.1)}z" fill="${col}"/>${big ? `<text x="${R1(x)}" y="${R1(py + H * 0.1 + fs * 1.05)}" text-anchor="middle" font-size="${R1(fs)}" font-weight="800" fill="${tx[1]}">${tx[0]}</text>` : ''}`; };
      return `<path d="M${cx} ${R1(piv)}V${R1(base)}M${R1(cx - w * 0.09)} ${R1(base)}h${R1(w * 0.18)}M${R1(cx - arm)} ${R1(yL)}L${R1(cx + arm)} ${R1(yR)}" stroke="#1d2433" stroke-width="${big ? 6 : 4}" stroke-linecap="round" fill="none"/>` + pan(cx - arm, yL, neg, '#1d9a57', ['싸다', '#0d6b39']) + pan(cx + arm, yR, pos, '#8a94a6', ['비싸다', '#3f4858']) + `<circle cx="${cx}" cy="${R1(piv)}" r="${big ? 9 : 6}" fill="#1d2433"/>`;
    },
    pb(w, h, t) {
      const L = [['사세요', '#22a05a', '#fff', 1.45], ['기다리세요', '#f3b52e', '#1b1608', 1], ['사지 마세요', '#d9402f', '#fff', 1]], tot = 3.45, H = h - t - 4; let y = t + 4, s = '';
      L.forEach(([a, c, f, k], i) => { const bh = H * k / tot, fs = Math.min(bh * 0.5, w * (i ? 0.085 : 0.125), i ? 30 : 46); s += `<g class="slide" style="--i:${i * 3}"><rect x="0" y="${R1(y)}" width="${w}" height="${R1(bh + 1)}" fill="${c}"/><text x="${w > 280 ? 20 : 14}" y="${R1(y + bh / 2 + fs * 0.36)}" font-size="${R1(fs)}" font-weight="800" letter-spacing="-.03em" fill="${f}">${w < 190 ? '' : a}</text></g>`; y += bh; });
      return s;
    },
    guru(w, h, t, it) {
      const g = it.guru; if (!g) return '';
      const room = Math.floor((h - t - 10) / 23), many = room >= 6 ? 3 : room >= 4 ? 2 : 1, rows = [...g.buys.slice(0, Math.max(many, room === 5 ? 3 : room === 3 ? 2 : many)).map((x) => ({ ...x, b: 1 })), ...g.sells.slice(0, many)], mx = Math.max(...rows.map((r) => Math.abs(r.v))) || 1, rh = (h - t - 14) / rows.length, f = Math.min(17, Math.max(12, Math.min(rh * 0.5, w * 0.066))); let s = '';
      const nm = (r) => { const n = r.n || r.t; return n.length > (w < 230 ? 5 : 7) ? n.split(' ')[0] : n; }, thin = w < 190, nw = thin ? 0 : Math.min((w > 280 ? 20 : 14) + f * 0.96 * Math.max(...rows.map((r) => nm(r).length)) + 10, w * 0.56);
      rows.forEach((r, i) => { const y = t + 4 + i * rh, bw = Math.max(10, (w - nw - 18) * Math.abs(r.v) / mx);
        s += `<text x="${w > 280 ? 20 : 14}" y="${R1(y + rh / 2 + f * 0.36)}" font-size="${R1(f)}" font-weight="700" fill="#22242b">${thin ? '' : esc(nm(r))}</text><rect class="growx" style="--i:${i * 2}" x="${R1(nw)}" y="${R1(y + rh * 0.16)}" width="${R1(bw)}" height="${R1(rh * 0.68)}" rx="3" fill="${r.b ? '#d8343f' : '#2f6fd6'}"/>${!thin && bw > f * 3.4 ? `<text x="${R1(nw + bw - 9)}" y="${R1(y + rh / 2 + f * 0.34)}" text-anchor="end" font-size="${R1(f * 0.86)}" font-weight="700" fill="#fff">${r.b ? '샀다' : '팔았다'}</text>` : ''}`; });
      return s;
    },
    lab(w, h, t) {
      const n = 28, b = h - Math.min(18, (h - t) * 0.16), H = b - t - Math.min(34, (h - t) * 0.2), A = [], B = []; let a = 0, z = 0;
      for (let i = 0; i < n; i++) { z += 1 + Math.sin(i * 1.7) * 1.5; a += 1.75 + Math.sin(i * 1.1 + 1) * 1.9 - (i === 11 || i === 12 ? 4.2 : 0); A.push(a); B.push(z); }
      const mx = Math.max(...A), P = (Q) => Q.map((v, i) => [scale(i, 0, n - 1, 0, w - 26), scale(v, 0, mx, b, b - H)]), pa = P(A), pb = P(B), ea = pa[n - 1], eb = pb[n - 1], f = Math.min(17, w * 0.055);
      return `<path class="fadein" d="${lineOf(pa)}L${ea[0]} ${h}L0 ${h}Z" fill="#0f8f7d" opacity=".16"/><g class="wipe"><path d="${lineOf(pb)}" fill="none" stroke="#7d8f8c" stroke-width="3" stroke-dasharray="2 7" stroke-linecap="round"/><path d="${lineOf(pa)}" fill="none" stroke="#0b7f6e" stroke-width="${w > 420 ? 6 : 4.5}" stroke-linejoin="round" stroke-linecap="round"/></g><circle class="pop" style="--i:12" cx="${R1(ea[0])}" cy="${R1(ea[1])}" r="8" fill="#0b7f6e" stroke="#fff" stroke-width="3"/><text x="${R1(ea[0] - 6)}" y="${R1(ea[1] - 15)}" text-anchor="end" font-size="${f}" font-weight="800" fill="#075e51">${w < 200 ? '' : '내 전략'}</text><text x="${w - 14}" y="${R1(Math.min(h - 10, eb[1] + 30))}" text-anchor="end" font-size="${f * 0.9}" font-weight="700" fill="#5d6f6c">${w < 200 ? '' : '지수'}</text>`;
    },
    wealth(w, h, t) { // 값은 싣지 않는다. 똑같이 넷으로 나눈 그림일 뿐이다
      const H = h - t - 14, side = w > H * 1.75, R = Math.min(H / 2 - 4, w * (side ? 0.24 : 0.36)), sw = R * 0.42, cx = side ? w * 0.3 : w / 2, cy = t + 2 + H / 2, C = ['#e6c15a', '#8fd0b0', '#f0efe4', '#6fb7d8'], r = R - sw / 2, L = 2 * Math.PI * r; let s = '';
      if (h - t < 120) return C.map((c, i) => `<rect class="growx" style="--i:${i * 2}" x="${R1(10 + i * (w - 16) / 4)}" y="${R1(t + (h - t) * 0.2)}" width="${R1((w - 16) / 4 - 6)}" height="${R1((h - t) * 0.6)}" fill="${c}"/>`).join('');
      if (w < 200) return C.map((c, i) => `<rect class="grow" style="--i:${i * 2}" x="${R1(w * 0.2)}" y="${R1(t + 16 + i * (h - t - 26) / 4)}" width="${R1(w * 0.6)}" height="${R1((h - t - 26) / 4 - 10)}" fill="${c}"/>`).join('');
      C.forEach((c, i) => { s += `<circle class="fadein" cx="${R1(cx)}" cy="${R1(cy)}" r="${R1(r)}" fill="none" stroke="${c}" stroke-width="${R1(sw)}" stroke-dasharray="${R1(L / 4 - 4)} ${R1(L)}" transform="rotate(${i * 90 - 90} ${R1(cx)} ${R1(cy)})"/>`; });
      if (side) C.forEach((c, i) => { const y = cy + (i - 1.5) * R * 0.48, u = Math.max(3, R * 0.075); s += `<g class="slide" style="--i:${i * 2}"><circle cx="${R1(w * 0.6)}" cy="${R1(y)}" r="${R1(u * 1.7)}" fill="${c}"/>${[0, 1, 2, 3, 4].map((k) => `<circle cx="${R1(w * 0.68 + k * u * 3)}" cy="${R1(y)}" r="${R1(u)}" fill="#fff" opacity=".85"/>`).join('')}</g>`; });
      return s;
    },
    retire(w, h, t) {
      const b = h - 30, sx = w * 0.7, R = Math.min(w, h) * 0.17, P = []; for (let i = 0; i <= 30; i++) { const x = i / 30; P.push([x * w, b - (b - t) * (0.2 + 0.52 * Math.exp(-((x - 0.42) ** 2) / 0.075) + 0.1 * x)]); }
      return `<circle class="rise" cx="${R1(sx)}" cy="${R1(t + (b - t) * 0.42)}" r="${R1(R * (w < 200 ? 1.7 : 1))}" fill="#fff3d6"/><path class="fadein" d="${lineOf(P)}L${w} ${h}L0 ${h}Z" fill="#b8472a"/><g class="wipe"><path d="${lineOf(P)}" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></g>` + (w < 220 ? [] : [60, 70, 80, 90]).map((a, i) => `<text x="${R1(w * (0.12 + i * 0.255))}" y="${h - 11}" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">${a}세</text>`).join('');
    },
    bio(w, h, t) {
      const q = 'ATGGCCGAGGTGTTGCGGACGCTGGCCGGAAAACCAAAATGCCACGCACTTCGACCT', C = { A: '#17794a', T: '#c2352b', G: '#a8630b', C: '#2456b8' };
      const fs = Math.max(19, Math.min(58, Math.sqrt(w * h) / 15)), cw = fs * 0.98, lh = fs * 1.5, cols = Math.max(1, Math.floor((w - (w < 100 ? 8 : 24)) / cw)), rows = Math.floor((h - t - 6) / lh), y0 = t + (h - t - rows * lh) / 2, m0 = cols < 3 ? 0 : Math.max(1, Math.floor(cols * 0.42)), mw = Math.max(1, Math.min(6, cols - m0)); let s = '';
      s += `<rect class="slide" x="${R1(12 + m0 * cw - 2)}" y="${R1(y0 - 2)}" width="${R1(mw * cw + 2)}" height="${R1(rows * lh + 4)}" rx="10" fill="#fff"/>`;
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { let ch = q[(c + 3) % q.length]; if ((c * 7 + r * 13) % 11 === 0 && (c < m0 || c >= m0 + mw)) ch = 'ATGC'[(c + r) % 4]; const hit = c >= m0 && c < m0 + mw; s += `<text class="pop" style="--i:${(c + r) % 18}" x="${R1(12 + c * cw + cw / 2)}" y="${R1(y0 + r * lh + lh * 0.7)}" text-anchor="middle" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="${R1(fs)}" font-weight="700" fill="${C[ch]}" opacity="${hit ? 1 : 0.5}">${ch}</text>`; }
      return s;
    },
  };
  DRAW.prompt = (w, h, t) => { // 막연한 부탁을 지우고 또렷하게 고쳐 쓴다
    const H = h - t, bad = '알아서 해 줘', good = ['표로', '세 줄만', '쉬운 말로'], ink = '#14161c', red = '#e4002b', bg = `<rect y="${t}" width="${w}" height="${H}" fill="#fff"/>`;
    if (H < w * 1.25) { const f = Math.min(w * 0.13, H * 0.3), y = t + H / 2; return `${bg}<text x="8" y="${R1(y - f * 0.35)}" font-size="${R1(f)}" font-weight="700" letter-spacing="-.03em" fill="#8a8f9b">${bad}</text><path class="growx" d="M5 ${R1(y - f * 0.7)}h${R1(f * 5.2)}" stroke="${red}" stroke-width="2.500"/><text x="8" y="${R1(y + f * 0.95)}" font-size="${R1(f * 1.15)}" font-weight="800" letter-spacing="-.03em" fill="${ink}">표로, 세 줄만</text><path d="M8 ${R1(y + f * 1.22)}h${R1(f * 6.2)}" stroke="${red}" stroke-width="2"/>`; }
    if (w < 190) { // 책등: 세로로 '대충'을 지우고 '표로 세 줄만'
      const f = Math.min(w * 0.6, H / 11), x = w / 2, V = (s, y, c, wt) => [...s].map((ch, i) => `<text x="${R1(x)}" y="${R1(y + i * f * 1.06)}" text-anchor="middle" font-size="${R1(f)}" font-weight="${wt}" fill="${c}">${ch}</text>`).join(''), y0 = t + f * 1.5, k = Math.max(2.5, f * 0.1);
      return `${bg}${V('대충', y0, '#9a9fab', 700)}<path class="grow" d="M${R1(x)} ${R1(y0 - f)}v${R1(f * 2.3)}" stroke="${red}" stroke-width="${R1(k)}"/>${V('표로', y0 + f * 2.8, ink, 800)}${V('세줄만', y0 + f * 5.4, ink, 800)}<path d="M${R1(x + f * 0.68)} ${R1(y0 + f * 1.9)}v${R1(f * 6.4)}" stroke="${red}" stroke-width="${R1(k * 0.8)}"/>`;
    }
    const f = Math.min(w * 0.17, H * 0.13, 84), x = Math.max(18, w * 0.05), y = t + H * 0.2, st = (H * 0.68) / 3;
    return `${bg}<text x="${x}" y="${R1(y)}" font-size="${R1(f)}" font-weight="700" letter-spacing="-.04em" fill="#9a9fab">${bad}</text><path class="growx" d="M${x - 6} ${R1(y - f * 0.33)}h${R1(f * 4.9)}" stroke="${red}" stroke-width="${R1(f * 0.11)}"/>` + good.map((g, i) => { const Y = y + st * (i + 1), F = f * 1.3; return `<g class="slide" style="--i:${i * 3 + 6}"><text x="${x}" y="${R1(Y)}" font-size="${R1(F)}" font-weight="800" letter-spacing="-.04em" fill="${ink}">${g}</text><path d="M${x} ${R1(Y + F * 0.24)}h${R1(F * 0.86 * [...g.replace(' ', '')].length + (g.includes(' ') ? F * 0.2 : 0))}" stroke="${red}" stroke-width="${R1(F * 0.07)}"/></g>`; }).join('');
  };

  /* ---------- 앱 ---------- */
  const visible = () => state.cfg.projects.filter((p) => !p.hidden);
  const byId = (id) => state.cfg.projects.find((p) => p.id === id);
  const itemOf = (p) => state.items[p.id] || {};
  const tileOf = (p) => p.tile || { bg: p.accent, img: itemOf(p).cover || (p.source || {}).cover };
  const own = (u) => (/^\/icons\//.test(u || '') ? u.slice(1) : abs(u)); // 표지 그림은 이 저장소 것
  const lum = (c) => { const h = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c || ''); if (!h) return 1; const x = h[1].length === 3 ? [...h[1]].map((v) => v + v) : h[1].match(/../g); return x.reduce((a, v, i) => a + parseInt(v, 16) / 255 * [0.3, 0.59, 0.11][i], 0); };
  const tone = (p) => tileOf(p).tone || (lum(tileOf(p).bg) > 0.5 ? 'dark' : 'light');
  const LOCK = '<svg class="lock" viewBox="0 0 20 20" role="img" aria-label="비밀번호로 열어요"><path d="M5.5 9V6.5a4.5 4.5 0 0 1 9 0V9M4.2 9h11.6v8.2H4.2z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>';
  const nameTag = (p) => `<b class="n" data-face="${esc(tileOf(p).face || '')}">${esc(p.name)}${tileOf(p).lock ? LOCK : ''}</b>`;
  const lineOfApp = (p) => tileOf(p).line || p.kind || '';
  const isNew = (p) => { const it = itemOf(p); if (!it.key) return false; const s = seenOf(p, it, seenAll()); return !(s && s.key === it.key); };
  const OPENS = 'seoks-hub-open-v1'; // 앱마다 연 횟수(이 기기에만). 게임이 많아지면 자주 연 것이 큰 칸에 남는다
  const mark = (p) => { markSeen([p.id]); const o = load(OPENS); o[p.id] = (o[p.id] || 0) + 1; save(OPENS, o); setTimeout(draw, 500); };

  /* ---------- 순서와 찾기 ---------- */
  const ORDSTORE = 'seoks-hub-order-v1', ITEMSTORE = 'seoks-hub-items-v2';
  const load = (k) => { try { return JSON.parse(localStorage.getItem(k)) || {}; } catch (err) { return {}; } };
  const save = (k, o) => { try { localStorage.setItem(k, JSON.stringify(o)); } catch (err) { /* 저장 못 하는 브라우저면 이번 화면에서만 */ } };
  const SCOPE = document.documentElement.getAttribute('data-scope') || '';
  const myOrder = (id) => { const o = load(ORDSTORE)[id]; return Array.isArray(o) && o.length ? o : null; };
  const isRead = (p) => (p.shelf ? p.shelf === 'read' : !!p.schedule);
  function ordered(t) { // 그 탭 앱을 놓을 순서. 보는 사람이 옮겨 두었으면 그 순서, 아니면 7일 안의 새 앱 → 탭 order → 목록 순서
    const ps = visible().filter((p) => p.tab === t.id), ord = myOrder(t.id) || t.order || [];
    const fresh = (p) => p.added && Date.now() - at(p.added) < 7 * DAY && Date.now() >= at(p.added);
    const pos = (p) => { const i = ord.indexOf(p.id); return i >= 0 ? i : fresh(p) ? -1 : 500; };
    return ps.map((p, i) => ({ p, i })).sort((x, y) => pos(x.p) - pos(y.p) || x.i - y.i).map((x) => x.p);
  }
  function rowsOf(t, ps) { // 놀이 갈래(subs)마다 한 줄. 갈래에 적지 않은 앱은 가장 짧은 줄로
    const mine = myOrder(t.id), R = (t.subs || []).map((s) => (mine ? ps.filter((p) => s.ids.includes(p.id)) : s.ids.map((id) => ps.find((p) => p.id === id)).filter(Boolean))).filter((a) => a.length);
    const put = R.flat();
    ps.filter((p) => !put.includes(p)).forEach((p) => { if (R.length) R.reduce((a, b) => (b.length < a.length ? b : a)).push(p); else R.push([p]); });
    return R;
  }
  const CHO = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ';
  const cho = (s) => [...s].map((c) => { const k = c.charCodeAt(0) - 0xac00; return k >= 0 && k < 11172 ? CHO[Math.floor(k / 588)] : c; }).join('');
  const norm = (s) => String(s || '').toLowerCase().replace(/\s+/g, '');
  function found(q) { // 이름 앞 → 이름 안 → 한마디·찾기말 → 설명. 첫소리(ㅂㄹㅍ)로도 찾는다
    const k = norm(q), only = /^[ㄱ-ㅎ]+$/.test(k);
    const rank = (p) => { const n = norm(p.name), T = tileOf(p), more = norm([T.line, p.kind, T.find].join(' ')); if (only) { const c = cho(n); return c.startsWith(k) ? 0 : p.name.split(/\s+/).some((x) => cho(norm(x)).startsWith(k)) ? 1 : k.length > 1 && c.includes(k) ? 2 : 9; } return n.startsWith(k) ? 0 : n.includes(k) ? 1 : more.includes(k) ? 2 : k.length > 2 && norm(p.desc).includes(k) ? 3 : 9; };
    return visible().map((p, i) => ({ p, i, r: rank(p) })).filter((x) => x.r < 9).sort((x, y) => x.r - y.r || x.i - y.i).map((x) => x.p.id);
  }

  /* ---------- 표지 한 칸 그리기 ---------- */
  const root = $('#stand'), REDUCED = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const phone = () => innerWidth <= 600;
  // 여백과 크기(12/24 13:39 석스님: 조금 덜어낸 판과 많이 덜어낸 판의 중간, 비율은 황금 비율). 글자와 사이는 8·13·21·34에서, 나눔은 0.618과 0.382에서 고른다
  const PHI = 0.618, MX = 0.077, MY = 0.055, FS = 0.7, POP = 0.84, OBJZ = 0.85; // 둘레 여백(폭·높이의 몇 배), 이름 크기, 만화 주인공과 책상 위 물건의 크기
  const gapOf = () => (phone() ? 8 : innerWidth < innerHeight || innerHeight < 500 ? 13 : 21), big = (n) => n * FS;
  const px = (n) => R1(n) + 'px', box = (x, y, w, h) => `left:${px(x)};top:${px(y)};width:${px(w)};height:${px(h)};`;
  const widths = {};
  function em(p, cap) { // 이름 폭(글자 크기 1일 때). 글꼴마다 달라 실제로 놓아 보고 잰다. cap은 그림 아래에 쓰는 이름(모두 같은 글꼴)
    const key = p.id + (cap ? ':' : ''); if (widths[key]) return widths[key];
    const m = document.createElement('div'); m.style.cssText = 'position:absolute;visibility:hidden;--fs:100px;top:0;left:0'; m.innerHTML = nameTag(p); if (cap) m.className = 'cap';
    root.appendChild(m); const w = m.querySelector('.n').offsetWidth / 100; m.remove(); return (widths[key] = w || 1);
  }
  const img = (src, cls, st, fb) => (src ? `<img class="${cls}" alt="" draggable="false" decoding="async"${st ? ` style="${st}"` : ''} src="${esc(own(src))}"${fb ? ` data-fb="${esc(own(fb))}"` : ''}>` : '');
  const SMALLEST = 10.5; // 그림 속 글자가 이보다 작아지면 지운다
  function drawn(p, w, h, top) {
    const T = tileOf(p), k = T.draw === 'ta' && h < 125 ? 100 / h : T.draw === 'guru' && h > 34 && w < 185 ? 1 : Math.max(1, 120 / h, 130 / w); let s = '';
    w *= k; h *= k;
    try { s = DRAW[T.draw](Math.round(w), Math.round(h), Math.max(2, top * k), itemOf(p), state.snap); } catch (err) { console.warn('[표지]', p.id, err); }
    if (T.draw === 'ta') s = s.replace(/<g class="pop"[^>]*><rect[^>]*><text[^>]*?font-size="([\d.]+)"[^>]*>[^<]*<\/text><\/g>/g, (m, f) => (f / k < SMALLEST ? '' : m));
    if (!/prompt|bio/.test(T.draw)) s = s.replace(/<text[^>]*?font-size="([\d.]+)"[^>]*>[^<]*<\/text>/g, (m, f) => (f / k < SMALLEST || (T.draw === 'lab' && h / k < 110) ? '' : m));
    const n = (s.match(/<text/g) || []).length;
    if ((T.draw === 'pb' && n < 3) || (T.draw === 'regime' && n < (s.match(/<rect/g) || []).length)) s = s.replace(/<text[^>]*>[^<]*<\/text>/g, ''); // 몇 칸만 글자가 남으면 모두 뺀다
    if (T.draw === 'fund') s = `<g transform="translate(${R1(w * 0.04)} 0) scale(.92 1)">${s}</g>`;
    return `<svg viewBox="0 0 ${Math.round(w)} ${Math.round(h)}" preserveAspectRatio="none" aria-hidden="true">${s}</svg>`;
  }
  function art(p, w, h, top = 0, st = '') { // top은 이름이 놓이는 높이
    const T = tileOf(p), it = itemOf(p);
    if (T.paper && h - top > 170 && it.title) { const f = Math.min(Math.max(w * 0.105, 15), 34); return `<div class="sk pp" style="top:${px(top + 4)};font-size:${px(w * 0.118)}"><span>SEOKONOMY</span><strong style="font-size:${px(f)};-webkit-line-clamp:${Math.max(2, Math.floor((h - top - w * 0.25) / (f * 1.32)))}">${esc(it.title)}</strong></div>`; }
    if (T.paper) return `<div class="sk" style="font-size:${px(Math.min(w / 8.8, h / 2.2))}">SEOKONOMY</div>`;
    if (DRAW[T.draw]) return drawn(p, w, h, top);
    const spine = w / h < 0.62 && T.spine, src = spine || (T.wide && w / (h - top) > 1.3 ? T.wide : it.tileImg || T.img);
    if (T.below || spine || T.wide) st = `top:${px(top)};height:calc(100% - ${px(top)});${st}`;
    const fit = T.fit || (T.airy && w / (h - top) > 1.25 ? 'contain' : '');
    return img(src, 'im ' + fit, st, T.img) + (spine ? '' : img(T.fg, 'fg', `top:${px(top * 0.85)};height:calc(97% - ${px(top * 0.85)})`));
  }
  addEventListener('error', (e) => { const i = e.target; if (i && i.tagName === 'IMG' && i.dataset.fb && i.getAttribute('src') !== i.dataset.fb) i.src = i.dataset.fb; }, true);
  function cell(p, cls, st, inner, i = 0) {
    const it = itemOf(p), s = it.key || !p.schedule ? statusOf(p, it, Date.now()) : {}, T = tileOf(p), fresh = state.un.has(p.id);
    return `<a class="it ${cls} ${tone(p)}${fresh ? ' new' : ''}" data-id="${esc(p.id)}" data-cls="${s.cls || ''}" data-st="${esc(it.failed ? '자료를 읽지 못했어요' : s.text || '')}" aria-label="${esc(p.name + ', ' + lineOfApp(p) + (fresh ? ', 새 호' : ''))}" href="${esc(it.link || abs(p.url))}" draggable="false" style="${st}--bg:${T.bg || '#dfe3ea'};--pos:${T.pos || '50% 50%'};--i:${i}">${inner}</a>`;
  }

  /* ---------- 탭마다 제 모양 ---------- */
  // 읽을거리: 책꽂이. 맨 앞 책은 앞표지, 나머지는 책등. 휴대폰은 눕혀 쌓는다
  function books(ps, W, H, o = {}) {
    if (!ps.length) return '';
    if (o.lie) {
      const g = gapOf(), lead = ps.length > 1 ? o.lead || 0 : Math.min(H, o.most || H), h = Math.min(o.most ? 74 : 1e4, (H - lead + (lead ? 0 : g)) / Math.max(1, ps.length - (lead ? 1 : 0))); let y = 0;
      return ps.map((p, i) => {
        const L = lead && !i, bh = (L ? lead : h) - (L && ps.length < 2 ? 0 : g), fs = L ? Math.min(26, W * 0.8 / em(p)) : Math.min(21, h * 0.46, W * 0.5 / em(p)), st = box(0, y, W, bh) + `--fs:${px(fs)};`; y += bh + g;
        return L ? cell(p, 'bk front', st, cover(p, W, bh, fs, true), i) : cell(p, 'bk lie', st, `<div class="ar" style="left:56%">${art(p, W * 0.44, bh)}</div>${nameTag(p)}`, i);
      }).join('');
    }
    const g = gapOf(), lead = o.fronts ? 0 : Math.min(W * (o.lead || 0), H * 0.82), from = Math.min(50, H * 0.17), k = Math.min((W + g) / (ps.length + (ps.length > 1 ? 0.2 : 0)), H * 0.82), w = (W + g - lead) / Math.max(1, ps.length - (lead ? 1 : 0)); let x = 0;
    return ps.map((p, i) => {
      const front = o.fronts || (lead && !i), slot = o.fronts ? (!i && ps.length > 1 ? k * 1.2 : k) : front ? lead : w, bw = slot - g, latin = /^[a-z]/i.test(p.name);
      const len = p.name.replace(/ /g, '').length + (p.name.split(' ').length - 1) * 0.9 + (tileOf(p).lock ? 1.6 : 0); // 세로로 쓴 길이
      const fs = front ? Math.min((bw - 78) / em(p), big(72)) : Math.min(bw * 0.5, big(64), Math.min(H * 0.53, H * 0.6 - from - 4) / (latin ? em(p) : len)), st = box(x, 0, bw, H) + `--fs:${px(fs)};--t:${px(from)};`; x += slot;
      return front ? cell(p, 'bk front', st, cover(p, bw, H, fs), i) : cell(p, 'bk spine' + (latin ? ' lat' : ''), st, `<div class="ar" style="top:auto;height:${px(H * 0.4)}">${art(p, bw, H * 0.4)}</div>${nameTag(p)}`, i);
    }).join('');
  }
  function cover(p, w, h, fs, small) {
    if (tileOf(p).draw) { const top = small ? 0 : fs * 1.9, left = small ? 0 : 26; return `<div class="ar" style="top:${px(top)};left:${left}px;right:14%">${art(p, w * 0.86 - 26, h - top)}</div>${nameTag(p)}`; }
    const it = itemOf(p), say = tileOf(p).lock ? lineOfApp(p) : it.summary || it.title || lineOfApp(p);
    return `<div class="ar full">${art(p, w, h, fs * 1.4)}</div>${nameTag(p)}<p class="say" style="font-size:${px(small ? 15 : Math.min(25, w * 0.066))}">${esc(sentences(say, 1))}</p>`;
  }
  // 도구: 책장 칸마다 제 그래프를 켜 둔다
  function minis(ps, x0, y0, W, H) { // 작은 칸: 그림 하나와 아래에 이름. 몇 개든 이 자리에 다 들어가게 줄 수를 고른다
    const g = phone() ? 8 : 14, n = ps.length, fit = (k) => { const r = Math.ceil(n / k), w = (W + g) / k - g, h = (H + g) / r - g; return { k, w, h, s: Math.min(w / 1.5, h - 20) }; };
    const B = Array.from({ length: n }, (_, i) => fit(i + 1)).reduce((a, b) => (b.s > a.s ? b : a)), f = Math.max(phone() ? 11 : 13, Math.min(phone() ? 13 : 17, B.h * 0.2, ...ps.map((p) => (B.w - 2) / em(p, 1))));
    return ps.map((p, i) => cell(p, 'bay cap', box(x0 + (i % B.k) * (B.w + g), y0 + Math.floor(i / B.k) * (B.h + g), B.w, B.h) + `--fs:${px(Math.min(f, (B.w - 2) / em(p, 1)))};`, `<div class="in" style="height:${px(B.h - f * 1.55)}">${img(tileOf(p).img, 'im')}${img(tileOf(p).fg, 'fg', 'top:6%;height:92%')}</div>${nameTag(p)}`, 6 + i)).join('');
  }
  function bays(ps, x0, y0, W, H, k, o = {}) {
    const n = Math.ceil(ps.length / k); let out = '', q = 0;
    for (let r = 0; r < n; r++) {
      const a = ps.slice(q, q + Math.round((ps.length - q) / (n - r)));
      a.forEach((p, c) => { // 이름은 그림 아래 흰 자리에
        const g = gapOf(), cw = (W + g) / a.length - g, ch = (H + g) / n - g, up = tileOf(p).top && cw > ch ? `object-position:${tileOf(p).top}` : '';
        const f = Math.min(o.small ? (phone() ? 16 : 19) : phone() ? 18 : 24, ch * 0.2, (cw - 2) / em(p, 1)), h = ch - f * 1.75;
        out += cell(p, 'bay cap', box(x0 + c * (cw + g), y0 + r * (ch + g), cw, ch) + `--fs:${px(f)};`, `<div class="in" style="height:${px(h)}"><div class="ar">${art(p, cw, h, 0, up)}</div></div>${nameTag(p)}`, q + c);
      });
      q += a.length;
    }
    return out;
  }
  // 판(pane): 연한 색 한 장에 이름, 바로 아래 설명, 오른쪽 아래 그림 하나. 금융·오늘·생명·서재가 같이 쓴다. 색은 tile.tint(갈래마다 하나), 그림은 tile.glass(없으면 실제 표지), 설명은 tile.about(뜻이 끊기는 자리에 \n)
  const aboutOf = (p) => tileOf(p).about || lineOfApp(p);
  function textEm(s) { // 설명 글의 폭(글자 크기 1일 때)
    const key = '?' + s; if (widths[key]) return widths[key];
    const m = document.createElement('p'); m.className = 'ab'; m.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font-size:100px'; m.textContent = s;
    root.appendChild(m); const w = m.offsetWidth / 100; m.remove(); return (widths[key] = w || 1);
  }
  function slots(n, W, H, k) { // n장을 k줄에 빈칸 없이 나눈 자리
    const g = phone() ? 8 : Math.min(16, gapOf()), rows = Math.ceil(n / k), ch = (H + g) / rows - g, out = [];
    for (let r = 0; r < rows; r++) { const m = Math.round((n - out.length) / (rows - r)), cw = (W + g) / m - g; for (let c = 0; c < m; c++) out.push([c * (cw + g), r * (ch + g), cw, ch]); }
    return out;
  }
  const lines = (s, a, w) => String(s).split('\n').reduce((n, x) => n + Math.max(1, Math.ceil(textEm(x) * a * 1.08 / w)), 0); // 몇 줄로 놓일지 넉넉히 센다
  function pane(p, cls, [x, y, w, h], o) { // o: f 이름 크기, a 설명 크기, pad, most 그림의 가장 큰 크기, say 설명 대신 쓸 글, side 그림을 글 오른쪽에
    const T = tileOf(p), pad = o.pad, say = o.say === undefined ? aboutOf(p) : o.say, ow = o.side ? Math.min(o.most, w * 0.34) : Math.min(o.most, w - 2 * pad), tw = w - 2 * pad - (o.side ? ow + pad * 0.6 : 0), nl = o.split && p.name.includes(' ') ? 2 : 1, n = say ? lines(say, o.a, tw) : 0;
    const top = pad + o.f * 1.12 * nl + (n ? o.a * 0.5 + n * o.a * 1.4 : 0), oh = o.side ? Math.min(o.most, h - pad) : Math.min(o.most, h - (o.over ? pad + o.f * 1.3 : top + pad * 0.4) - pad * 0.6), obj = (h > w && T.glassTall) || T.glass || T.fg, pic = obj ? img(obj, '') : img(itemOf(p).tileImg || T.img, 'cv', '', T.img); // 유리 물건이나 오려 낸 캐릭터, 없으면 실제 그림
    return cell(p, 'pa ' + cls, box(x, y, w, h) + `--fs:${px(o.f)};--as:${px(o.a)};--pad:${px(pad)};--nl:${nl};--tint:${T.tint || '#e6ebf2'};`, `${oh > 30 ? `<span class="ob${o.side ? ' mid' : ''}${obj ? '' : ' cvb'}" style="width:${px(ow)};height:${px(oh)}">${pic}</span>` : ''}${nl > 1 ? nameTag({ ...p, name: p.name.replace(' ', '\n') }) : nameTag(p)}${say ? `<p class="ab" style="width:${px(tw)}">${esc(say)}</p>` : ''}`, o.i || 0);
  }
  // 금융: 카드. 끌어서 자리를 바꾼다
  function cards(ps, W, H, k, cls = 'cd', y0 = 0) {
    const ph = phone(), at = slots(ps.length, W, H, k).map((q) => [q[0], q[1] + y0, q[2], q[3]]), w = Math.min(...at.map((q) => q[2])), h = at[0][3], pad = Math.max(11, Math.min(21, w * 0.075)), tw = w - 2 * pad;
    const f = Math.min(27, h * 0.17, ...ps.map((p) => (tw - (ph ? 12 : 26)) / em(p, 1))), one = Math.max(...ps.map((p) => textEm(aboutOf(p).replace(/\n/g, ' ')))) * 1.03, a = Math.max(ph ? 12.5 : 13, Math.min(17, f * PHI + 0.4, tw / one > 13.5 ? tw / one : 17)), flat = !ph && one * a <= tw; // 오른쪽 위는 새 호 서표 자리
    return ps.map((p, i) => pane(p, cls, at[i], { f, a, pad, i, most: ph ? 62 : Math.min(128, h * 0.52), say: flat ? aboutOf(p).replace(/\n/g, ' ') : aboutOf(p), over: ph || !flat })).join('');
  }
  // 새 호: 책 모양 판. 맨 앞 권이 넓고 그날의 글을 그대로 싣는다. 휴대폰은 눕혀 쌓는다
  function vols(ps, W, H, ph, big = 0) { // big은 세로로 세운 아이패드
    const g = gapOf(), n = ps.length, news = (p, i) => { const it = itemOf(p); return tileOf(p).lock ? aboutOf(p) : sentences((i ? it.title || it.summary : it.summary || it.title) || aboutOf(p).replace(/\n/g, ' '), 1); };
    if (ph) {
      const top = n > 1 ? (big ? H * (n > 4 ? 0.34 : 0.42) : Math.max(140, H - (n - 1) * (66 + g))) : H, h = n > 1 ? (H - top) / (n - 1) - g : 0;
      return ps.map((p, i) => pane(p, 'vol', i ? [0, top + g + (i - 1) * (h + g), W, h] : [0, 0, W, top], { f: big ? (i ? 27 : 47) : i ? 19 : 25, a: big ? (i ? 17 : 26) : i ? 13 : 15, pad: big ? (i ? 16 : 28) : i ? 12 : 14, i, side: 1, most: big ? (i ? 84 : 160) : i ? 52 : 80, say: i ? (itemOf(p).title && !tileOf(p).lock && textEm(itemOf(p).title) * 13 < W * 0.6 ? itemOf(p).title : aboutOf(p).replace(/\n/g, ' ')) : news(p, 0) })).join('');
    }
    const lead = n > 1 ? W * (n > 2 ? 1 - PHI : 0.54) : W, w = n > 1 ? (W - lead) / (n - 1) - g : 0, cut = ps.slice(1).some((p) => (w - 78) / em(p) < 27), long = (p) => Math.max(...p.name.split(' ').map((x) => [...x].length)) * 0.98, f = Math.min(cut ? 27 : 30, ...ps.slice(1).map((p) => (w - (cut ? 56 : 78)) / (cut ? long(p) : em(p) + 0.3))); // 자리가 좁으면 이름을 두 줄로
    return ps.map((p, i) => pane(p, 'vol', i ? [lead + g + (i - 1) * (w + g), 0, w, H] : [0, 0, lead, H], { f: i ? f : Math.min(47, (lead - 90) / em(p)), a: i ? (w < 190 ? 16 : 18) : lead < 431 ? 21 : n < 3 ? 34 : 26, pad: i ? 22 : 28, i, most: Math.min(i ? 128 : n < 3 ? 210 : 160, H * 0.42), say: news(p, i), split: i && cut })).join('');
  }
  // 자주 쓰는 앱: 이름과 그림만 있는 작은 판
  function dockOf(ps, x0, y0, W, H, k) {
    const g = gapOf() * (phone() ? 1 : 0.76), r = Math.ceil(ps.length / k), w = (W + g) / k - g, h = (H + g) / r - g, side = w > h * 1.5, pad = Math.max(10, Math.min(18, w * 0.1)), ow = side ? Math.min(h * 0.72, w * 0.32, 96) : 0;
    const f = Math.min(side ? 21 : 17, ...ps.map((p) => (w - 2 * pad - (side ? ow + 4 : 0)) / em(p, 1)));
    return ps.map((p, i) => pane(p, 'sm' + (side ? ' row' : ''), [x0 + (i % k) * (w + g), y0 + Math.floor(i / k) * (h + g), w, h], { f, a: 13, pad, i: 4 + i, say: '', side, most: side ? ow : Math.min(w - 2 * pad, h * 0.6, 104) })).join('');
  }
  // 서재: 이번 호 표지가 큰 한 권, 나머지는 그 옆
  function shelf(ps, W, H, ph, tall) {
    const g = gapOf(), n = ps.length, two = (i, x, y, w, h) => { const f = Math.min(ph ? 22 : 34, (w - 60) / em(ps[i], 1)); return pane(ps[i], 'li', [x, y, w, h], { f, a: ph ? 14 : 20, pad: ph ? 16 : 28, i, side: 1, most: ph ? 100 : Math.min(224, h * 0.86), say: ph ? aboutOf(ps[i]) : aboutOf(ps[i]).replace(/\n/g, ' ') }); };
    const lead = (w, h) => pane(ps[0], 'li first', [0, 0, w, h], { f: ph ? 34 : 47, a: ph ? 15 : 21, pad: ph ? 16 : 28, i: 0, side: ph, most: ph ? h * 0.8 : h - 172, say: ph ? aboutOf(ps[0]) : aboutOf(ps[0]).replace(/\n/g, ' ') });
    if (n < 2) return lead(W, H);
    if (ph) { const top = H * (1 - PHI) - g, h = (H - top) / (n - 1) - g; return lead(W, top) + ps.slice(1).map((p, i) => two(i + 1, 0, top + g + i * (h + g), W, h)).join(''); }
    const w = W * (tall ? 0.5 : 1 - PHI), R = ps.slice(1), rows = R.length > 4 ? Math.ceil(R.length / 2) : R.length, rh = (H + g) / rows - g, X = w + g; let out = lead(w, H), q = 0;
    for (let r = 0; r < rows; r++) { const m = Math.floor((R.length - q) / (rows - r)), cw = (W - X + g) / m - g; for (let c = 0; c < m; c++, q++) out += two(q + 1, X + c * (cw + g), r * (rh + g), cw, rh); }
    return out;
  }
  // 놀이: 기울어진 만화 칸. 주인공(tile.fg)은 tile.pop [칸 폭의 몇 배, 칸 높이의 몇 배]만큼 커서 칸 밖으로 나온다
  function comic(t, ps, W, H, ph) {
    const g = ph ? 8 : 13, m = 3, most = ph ? 4 : 6; let sub = rowsOf(t, ps), rows = [], rest = '';
    if (ps.length > 12) { // 게임이 많으면 자주 여는 것만 만화 칸에, 나머지는 아래 작은 칸에 모두
      const o = state.opens || (state.opens = load(OPENS)), all = sub.flat(), top = [...all].sort((a, b) => (o[b.id] || 0) - (o[a.id] || 0) || all.indexOf(a) - all.indexOf(b)).slice(0, most), S = all.filter((p) => top.includes(p)), hb = H * (ph ? 1 - PHI : PHI) - (ph ? 0 : 13), y = hb + (ph ? 13 : 21);
      rest = minis(all.filter((p) => !top.includes(p)), m, y, W - 2 * m, H - y); H = hb; sub = ph ? [S] : [S.slice(0, 3), S.slice(3)];
    }
    if (ph) {
      const flat = sub.flat();
      if (flat.length % 2) { const big = Math.max(0, flat.findIndex((p) => (tileOf(p).pop || [0])[0] > 1)); rows.push(flat.splice(big, 1)); }
      for (let i = 0; i < flat.length; i += 2) rows.push(flat.slice(i, i + 2));
    } else {
      rows = sub.flatMap((a) => (a.length > 5 ? [a.slice(0, Math.ceil(a.length / 2)), a.slice(Math.ceil(a.length / 2))] : [a]));
      if (rows.length === 3) rows = [rows[2], rows[0], rows[1]];
    }
    const R = rows.length, rh = (H - 2 * m) / R, SK = ph ? 0.1 : 0.12, TL = ph ? 5 : 13; // 칸 선은 줄마다 반대로 기운다
    const yAt = (r, x) => (r === 0 ? m : r === R ? H - m : m + r * rh + (r % 2 ? 1 : -1) * TL * (x / W * 2 - 1));
    let out = '', ink = '', fg = '', names = '', i = 0;
    rows.forEach((a, r) => {
      const wt = a.map((p, c) => 1 + ((c + r) % 2 ? -0.1 : 0.12) + ((tileOf(p).pop || [0])[0] > 1.1 ? 0.3 : 0)), S = wt.reduce((x, y) => x + y, 0), X = [0]; let acc = 0; wt.forEach((q) => X.push((acc += q / S)));
      const xAt = (c, top) => (c === 0 ? m : c === a.length ? W - m : m + X[c] * (W - 2 * m) + (top ? 1 : -1) * ((r + c) % 2 ? 1 : -1) * rh * SK);
      a.forEach((p, c) => {
        const L = c ? g / 2 : 0, Rr = c < a.length - 1 ? g / 2 : 0, l0 = xAt(c, 1) + L, r0 = xAt(c + 1, 1) - Rr, l1 = xAt(c, 0) + L, r1 = xAt(c + 1, 0) - Rr, up = r ? g / 2 : 0, dn = r < R - 1 ? g / 2 : 0;
        const Q = [[l0, yAt(r, l0) + up], [r0, yAt(r, r0) + up], [r1, yAt(r + 1, r1) - dn], [l1, yAt(r + 1, l1) - dn]], x = Math.min(l0, l1), y = Math.min(Q[0][1], Q[1][1]), w = Math.max(r0, r1) - x, h = Math.max(Q[2][1], Q[3][1]) - y, T = tileOf(p);
        const f = Math.min(ph ? 23 : big(54), h * 0.24, (Math.min(r0, r1) - Math.max(l0, l1)) * 0.8 / em(p)), right = c === a.length - 1 && a.length > 1 && r % 2 === 1, pop = T.fg && T.pop;
        const wide = T.wide && !pop && !T.closeup && w / h > 1.15;
        out += cell(p, 'pn', box(x, y, w, h) + `clip-path:polygon(${Q.map((q) => px(q[0] - x) + ' ' + px(q[1] - y)).join(',')});`, `<div class="ar">${img(wide ? T.wide : T.img, 'im')}</div>`, i);
        ink += `<path data-ink="${esc(p.id)}" d="M${Q.map((q) => q.map(R1).join(' ')).join('L')}Z"/>`;
        if (pop) { const fw = w * pop[0] * POP, fh = h * pop[1] * POP; fg += img(T.fg, 'hero', `${box(x + (w - fw) / 2 + (l1 - l0) / 3, y + h * 0.97 - fh, fw, fh)}--i:${i}`).replace('<img', `<img data-for="${esc(p.id)}"`); }
        const nx = right ? `right:${px(W - Math.min(r0, r1) + f * 0.3)};` : `left:${px(Math.max(l0, l0 + (l1 - l0) * (f * 1.2) / h) + f * 0.3)};`, ny = `top:${px(Math.max(Q[0][1], Q[1][1]) + f * 0.16)};`;
        names += `<span class="nm2" data-for="${esc(p.id)}" style="${nx}${ny}--fs:${px(f)};--i:${i};--r:${(i % 3 - 1) * 1.5}deg">${nameTag(p)}</span>`; i++;
      });
    });
    return `${out}<svg class="ink" width="${W}" height="${H}" aria-hidden="true">${ink}</svg><div class="over">${fg}${names}</div>${rest}`;
  }
  // 사람: 책상 위에 놓인 물건. tile.obj가 물건 이름이고, 없으면 사진 한 장으로 놓는다
  const OBJ = {
    photo: (p, w, h, f) => { const e = Math.max(9, w * 0.035), ph = h - e - f * 1.5; return `<div class="photo" style="padding:${px(e)} ${px(e)} 0"><div class="pic" style="height:${px(ph)}">${art(p, w - 2 * e, ph)}</div>${nameTag(p)}</div>`; },
    map: (p) => `<div class="map">${img(tileOf(p).img, 'im')}<i></i>${nameTag(p)}</div>`,
    slab: (p) => `<div class="slab">${img(tileOf(p).img, 'im')}<em>${esc(lineOfApp(p))}</em></div>`,
    board: (p, w, h, f) => { const T = tileOf(p); return `<div class="board"><div class="pic" style="top:${px(f * 1.45)}">${img(T.wide && w / (h - f * 1.5) > 1 ? T.wide : T.img, 'im', 'object-fit:contain')}</div>${nameTag(p)}<b class="chalk"></b></div>`; },
  };
  const DESK = [['photo', [0.025, 0.04, 0.3, 0.9, -2.5], [0.03, 0.015, 0.6, 0.44, -2]], ['map', [0.335, 0.045, 0.385, 0.56, 1.8], [0.5, 0.2, 0.48, 0.27, 2.5]], ['slab', [0.735, 0.05, 0.24, 0.525, -1.6], [0.04, 0.5, 0.44, 0.46, 1.5]], ['board', [0.37, 0.585, 0.59, 0.375, 0.8], [0.47, 0.5, 0.5, 0.47, -1.2]]]; // 물건 · 넓은 화면 자리 · 세로 화면 자리 [x, y, 폭, 높이, 기울기]
  function desk(t, ps, W, H, ph, tall) {
    const of = (o) => ps.find((p) => tileOf(p).obj === o), four = ps.length === 4 && DESK.every((d) => of(d[0])), L = four && !myOrder(t.id) ? DESK.map((d) => of(d[0])) : ps, k = tall ? 2 : Math.ceil(ps.length / 2), n = Math.ceil(ps.length / k);
    return L.map((p, i) => {
      const q = four ? DESK[i][tall ? 2 : 1] : [(i % k + 0.04) / k, (Math.floor(i / k) + 0.05) / n, 0.92 / k, 0.9 / n, [-1.8, 1.4, -1.2][i % 3]], z = OBJZ, w = q[2] * W * z, h = q[3] * H * z, f = Math.min(ph ? 21 : big(50), (w - 40) / em(p), h * 0.16);
      return cell(p, 'obj', box((q[0] + q[2] * (1 - z) / 2) * W, (q[1] + q[3] * (1 - z) / 2) * H, w, h) + `--fs:${px(f)};--rot:${q[4]}deg;z-index:${four && i === 3 ? 2 : 1};`, (OBJ[tileOf(p).obj] || OBJ.photo)(p, w, h, f), i);
    }).join('');
  }
  // 생명: 이중 나선이 가로지르는 한 장
  function sheet(ps, W, H, ph) {
    const g = gapOf(), w = (W + g) / ps.length - g;
    return ps.map((p, i) => pane(p, 'sheet', [i * (w + g), 0, w, H], { f: Math.min(ph ? 34 : 55, (w - 60) / em(p, 1)), a: ph ? 16 : 21, pad: ph ? 20 : 34, i, most: 1e4 })).join('');
  }
  // 전체와 찾기: 갈래마다 이름 목록. 넓은 화면은 찾은 앱만 남고 나머지는 자리에서 흐려진다
  function index(G, hit, W, H, ph) {
    if (ph && hit) G = G.map((t) => ({ ...t, ps: t.ps.filter((p) => hit.includes(p.id)) })).filter((t) => t.ps.length);
    const one = ph && hit, col = one || G.length < 2 ? 1 : ph ? 2 : 3, C = Array.from({ length: col }, () => []), size = (a) => a.reduce((s, t) => s + t.ps.length + 0.8, 0);
    [...G].sort((a, b) => b.ps.length - a.ps.length).forEach((t) => C.reduce((a, b) => (size(b) < size(a) ? b : a)).push(t)); // 긴 갈래부터 가장 짧은 줄에
    C.forEach((a) => a.sort((x, y) => G.indexOf(x) - G.indexOf(y)));
    const m = ph ? 12 : 28, w = (W - m * (col + 1)) / col, rows = Math.max(1, ...C.map(size)), foot = hit ? 0 : 58, rh = Math.max(44, Math.min(ph ? 60 : 78, (H - 12 - foot) / rows)), tw = ph ? 40 : Math.min(120, w * 0.28), f = Math.min(ph ? 19 : 32, rh * 0.56, ...G.flatMap((t) => t.ps).map((p) => (w - tw - 14) / em(p))); let out = '';
    C.forEach((a, i) => {
      let y = 4; const x = m + i * (w + m);
      a.forEach((t) => {
        out += `<h2 style="${box(x, y, w, rh * 0.8)}">${esc(t.name)}</h2>`; y += rh * 0.8;
        t.ps.forEach((p) => { out += cell(p, 'ro' + (!hit || hit.includes(p.id) ? '' : ' off'), box(x, y, w, rh) + `--fs:${px(f)};`, `<div class="ar" style="${tileOf(p).glass ? `background:${tileOf(p).tint};` : ''}width:${px(tw)};height:${px(rh - 6)}">${tileOf(p).glass ? img(tileOf(p).glass, 'gl') : art(p, tw, rh - 6)}</div><span style="left:${px(tw + 12)}">${nameTag(p)}</span>`); y += rh; });
      });
    });
    if (hit && !hit.length) return out + '<p class="no">그런 이름의 앱은 없어요</p>';
    return out + (hit ? '' : `<div class="foot" style="top:${px(Math.max(rows * rh + 12, H - 52))}"><p>${esc(state.cfg.headline || '')} <span>Directed by <em>Seoks</em></span></p>${state.un.size ? '<button type="button" data-do="read">모두 읽음</button>' : ''}</div>`);
  }

  /* ---------- 화면 ---------- */
  const groups = () => (state.cfg.tabs || []).map((t) => ({ ...t, ps: ordered(t) })).filter((t) => t.ps.length);
  const tabList = () => (SCOPE ? groups() : [{ id: 'new', name: '오늘' }, ...groups(), { id: 'all', name: '전체' }]);
  function build() {
    root.innerHTML = `<header>${SCOPE ? '<a class="home" href="/">‹ 가판대</a>' : ''}<div class="tb" role="tablist" aria-label="갈래"></div><span class="dt"></span><button type="button" class="ed rs" data-do="reset" hidden>기본 순서로</button><button type="button" class="ed" data-do="edit">순서 바꾸기</button><form class="fd" role="search"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M13.2 13.2 18 18M15 8.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg><input type="search" placeholder="앱 찾기" aria-label="앱 찾기" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="go"></form></header><main class="st"></main><div class="bar" hidden><span>끌어서 자리를 바꾸세요</span><button type="button" data-do="reset">기본 순서로</button><button type="button" data-do="done">다 옮겼어요</button></div>`;
    const S = $('.st', root), Q = $('.fd input', root);
    root.addEventListener('click', (e) => {
      const b = e.target.closest('[data-tab],[data-do]'); if (!b) return;
      if (b.dataset.tab) return showTab(b.dataset.tab, true);
      ({ edit: () => edit(true), done: () => edit(false), reset: () => { const o = load(ORDSTORE); delete o[state.tab]; save(ORDSTORE, o); draw(); }, read: () => { markSeen(visible().filter((p) => itemOf(p).key).map((p) => p.id)); draw(); } })[b.dataset.do]();
    });
    S.addEventListener('click', (e) => {
      const a = e.target.closest('.it'); if (!a) return;
      if (state.edit || state.dragged) { e.preventDefault(); state.dragged = false; return; }
      mark(byId(a.dataset.id)); if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); launch(a);
    });
    S.addEventListener('auxclick', (e) => { const a = e.target.closest('.it'); if (a && e.button === 1) mark(byId(a.dataset.id)); });
    const light = (id) => S.querySelectorAll('[data-for],[data-ink]').forEach((n) => n.classList.toggle('me', (n.dataset.for || n.dataset.ink) === id));
    ['pointerover', 'pointerdown', 'focusin'].forEach((n) => S.addEventListener(n, (e) => { const a = e.target.closest('.pn'); light(a ? a.dataset.id : ''); }));
    S.addEventListener('pointerleave', () => light(''));
    const typed = () => { if (state.edit) edit(false); state.q = Q.value.trim(); draw(true); };
    Q.addEventListener('input', typed);
    $('.fd', root).addEventListener('submit', (e) => { e.preventDefault(); const id = state.q && found(state.q)[0], a = id && $(`.it[data-id="${id}"]`, S); if (a) { mark(byId(id)); launch(a); } });
    addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (state.edit) edit(false); else if (state.q) { Q.value = ''; typed(); } } else if (state.edit && /^Arrow/.test(e.key) && document.activeElement.classList.contains('cd')) { // 자판으로도 옮긴다
        const L = [...S.querySelectorAll('.cd')], id = document.activeElement.dataset.id, i = L.findIndex((x) => x.dataset.id === id), row = L.filter((x) => x.offsetTop === L[0].offsetTop).length, j = i + { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -row, ArrowDown: row }[e.key]; e.preventDefault(); if (!L[j]) return;
        const ids = L.map((x) => x.dataset.id); ids.splice(j, 0, ids.splice(i, 1)[0]); const o = load(ORDSTORE); o[state.tab] = ids; save(ORDSTORE, o); draw(); $(`.cd[data-id="${id}"]`, S).focus();
      } else if (e.key === '/' && document.activeElement !== Q) { e.preventDefault(); Q.focus(); } });
    bindTouch(S);
  }
  const canEdit = () => !state.q && state.tab !== 'new' && state.tab !== 'all' && visible().filter((p) => p.tab === state.tab).length > 1;
  const isCards = () => { const t = !state.q && (state.cfg.tabs || []).find((x) => x.id === state.tab); return !!t && t.look === 'card'; };
  function draw(anim) {
    if (!state.cfg || !state.tab || state.drag) return;
    if (!$('.st', root)) build();
    root.style.height = innerHeight - (parseFloat(getComputedStyle(document.body).paddingTop) || 0) + 'px';
    const S = $('.st', root), ph = phone(), fw = S.clientWidth, fh = S.clientHeight, mx = ph ? 13 : Math.round(fw * MX * (innerHeight < 500 ? 0.4 : 1)), my = ph ? 16 : Math.round(fh * MY), W = fw - 2 * mx, tall = W < fh - 2 * my, G = groups(), hit = state.q ? found(state.q) : null, tab = hit ? 'all' : state.tab, t = G.find((x) => x.id === tab); let H = fh - 2 * my;
    state.un = new Set(visible().filter(isNew).map((p) => p.id));
    $('.dt', root).textContent = (([, m, d]) => `${+m}월 ${+d}일 ${WD[wdOf(dayKey(Date.now()))]}요일`)(dayKey(Date.now()).split('-'));
    $('.tb', root).innerHTML = tabList().map((x) => `<button type="button" role="tab" class="tab" data-tab="${esc(x.id)}" aria-selected="${!hit && state.tab === x.id}">${esc(x.name)}${x.ps && x.ps.some((p) => state.un.has(p.id)) ? '<i></i>' : ''}</button>`).join('');
    $('.ed:not(.rs)', root).hidden = !canEdit() || state.edit; $('.rs', root).hidden = state.edit || !isCards() || !myOrder(tab); $('.bar', root).hidden = !state.edit; root.classList.toggle('editing', !!state.edit);
    root.style.setProperty('--mx', mx + 'px');
    let h = '', longer = false;
    if (['new', 'bio', 'library'].includes(tab) && !ph && H < 520) { H = 520; longer = true; } // 눕힌 휴대폰은 내려 본다
    if (tab === 'all') h = index(G, hit, W + (ph ? 24 : 56), fh, ph);
    else if (tab === 'new') { // 안 본 새 호 + 자주 쓰는 앱
      const T = (p) => pubTime(p, itemOf(p)) || 0, iss = visible().filter((p) => p.schedule && isRead(p) && state.un.has(p.id)).sort((a, b) => T(b) - T(a)), dock = (state.cfg.dock || []).map(byId).filter((p) => p && !p.hidden).slice(0, 8), n = iss.length, g = gapOf();
      if (!n) h = `<p class="done">새 호를 다 읽으셨어요</p>` + cards(dock, W, H - 56, ph || tall ? 2 : 4, 'dk', 56);
      else if (ph) { const r = Math.ceil(dock.length / 2), dh = r * (50 + g), vh = Math.max(H - dh, 140 + (n - 1) * (66 + g)); longer = vh + dh > H + 1; h = vols(iss, W, vh, 1) + dockOf(dock, 0, vh + g, W, dh - g, 2); }
      else if (n < 3 && !tall) { const bw = W * (n > 1 ? PHI : 0.5); h = vols(iss, bw, H) + dockOf(dock, bw + g, 0, W - bw - g, H, 2); }
      else { const bh = H * PHI; h = vols(iss, W, bh, tall, tall) + dockOf(dock, 0, bh + g, W, H - bh - g, 4); }
    }
else if (t.id === 'play') h = comic(t, t.ps, W, H, ph);
    else if (t.id === 'people') h = desk(t, t.ps, W, H, ph, ph || tall);
    else if (t.id === 'bio') h = sheet(t.ps, W, H, ph);
    else if (t.id === 'library') h = shelf(t.ps, W, H, ph, tall);
    else if (t.look === 'card') { // 옮기는 동안은 아래 막대 자리를 비운다
      const k = ph && innerHeight > innerWidth ? 2 : tall ? 3 : 4, foot = state.edit ? (ph ? 52 : 40) : ph ? 26 : 0, least = Math.ceil(t.ps.length / k) * (ph && k < 3 ? 111 : 152) - 8; longer = least > H - foot; // 낮은 화면은 카드 높이를 지키고 내려 본다
      const ch = Math.max(H - foot, least); h = cards(t.ps, W, ch, k) + (ph ? `<p class="tip" style="top:${px(ch + 6)};${state.edit ? 'visibility:hidden;height:64px' : ''}">카드를 길게 눌러 끌면 자리가 바뀌어요</p>` : '');
    }
    else { // 읽을거리는 책, 도구는 책장 칸
      const b = t.ps.filter(isRead), u = t.ps.filter((p) => !isRead(p));
      if (ph) { const bh = !u.length ? H : b.length ? H * (u.length > 4 ? 0.33 : 0.44) : 0; h = books(b, W, bh, { lie: 1, lead: b.length < 3 ? bh * 0.6 : 0 }) + bays(u, 0, bh + gapOf(), W, H - bh - gapOf(), u.length > 3 ? 2 : 1, {}); }
      else { const bw = !u.length ? W : b.length ? W * (b.length > 2 ? (tall ? 0.46 : 1 - PHI) : 0.56) : 0; const g = b.length ? gapOf() * 1.5 : 0; h = books(b, bw, H, { fronts: b.length < 3 }) + bays(u, bw + g, 0, W - bw - g, H, u.length > 6 ? (tall ? 2 : 3) : u.length > 3 ? 2 : 1, {}); }
    }
    S.className = `st s-${tab}${longer ? ' long' : ''}${anim && !REDUCED ? ' go' : ''}`; S.innerHTML = `<div class="zone" style="${tab === 'all' ? box(mx - (ph ? 12 : 28), 0, W + (ph ? 24 : 56), fh) : box(mx, my, W, H)}">${h}</div>`; if (anim) S.scrollTop = 0;
    clearTimeout(state.go); state.go = setTimeout(() => S.classList.remove('go'), 1200);
    document.title = (state.un.size ? `(${state.un.size}) ` : '') + (state.cfg.title || '석스 가판대');
  }
  function showTab(id, byUser) {
    const L = tabList(); if (!L.some((t) => t.id === id)) id = L[0].id;
    state.edit = false; state.q = ''; const q = $('.fd input', root); if (q) q.value = ''; state.tab = id; draw(true);
    try { sessionStorage.setItem(TABSTORE, id); if (byUser) localStorage.setItem(TABSTORE, id); } catch (err) { /* 무시 */ }
    if (byUser) try { history.replaceState(null, '', '#' + id); } catch (err) { /* 무시 */ }
  }
  function launch(a) { // 누른 표지가 화면만큼 커지며 열린다
    const go = () => { location.href = a.href; }; if (REDUCED) return go();
    const r = a.getBoundingClientRect(), f = document.createElement('div'), p = byId(a.dataset.id);
    f.className = 'fly'; f.style.cssText = `${box(r.left, r.top, r.width, r.height)}background:${a.classList.contains('pa') ? tileOf(p).tint : tileOf(p).bg || '#fff'}`; f.innerHTML = a.classList.contains('pa') || DRAW[tileOf(p).draw] ? '' : img(tileOf(p).img, 'im'); document.body.appendChild(f);
    f.animate([{ transform: 'none', opacity: 0.4 }, { opacity: 1, offset: 0.3 }, { transform: `translate(${innerWidth / 2 - r.left - r.width / 2}px,${innerHeight / 2 - r.top - r.height / 2}px) scale(${innerWidth / r.width},${innerHeight / r.height})`, opacity: 1 }], { duration: 280, easing: 'cubic-bezier(.5,0,.3,1)', fill: 'forwards' });
    setTimeout(go, 260); setTimeout(() => f.remove(), 6000);
  }

  /* ---------- 자리 바꾸기 (이 기기에만 저장) ---------- */
  function edit(on) { state.edit = on; draw(); }
  function mates(id) { // 자리를 맞바꿀 수 있는 앱: 같은 모양으로 놓인 것끼리
    const t = groups().find((x) => x.id === state.tab), p = byId(id);
    return (t.id === 'play' ? rowsOf(t, t.ps).find((r) => r.includes(p)) : ['people', 'bio', 'library'].includes(t.id) ? t.ps : t.ps.filter((q) => isRead(q) === isRead(p))).map((q) => q.id);
  }
  function swap(a, b) {
    const t = groups().find((x) => x.id === state.tab), L = (myOrder(t.id) ? t.ps : t.id === 'play' ? rowsOf(t, t.ps).flat() : t.id === 'people' ? [...t.ps].sort((x, y) => DESK.findIndex((d) => d[0] === tileOf(x).obj) - DESK.findIndex((d) => d[0] === tileOf(y).obj)) : t.ps).map((p) => p.id), i = L.indexOf(a), j = L.indexOf(b);
    L[i] = b; L[j] = a; const o = load(ORDSTORE); o[t.id] = L; save(ORDSTORE, o);
  }
  function bindTouch(S) {
    let d = null, hold = 0;
    // 카드: 카드가 손가락을 따라오고 나머지가 비켜선다. 놓은 자리에 끼어든다
    const seat = () => d.list.forEach((id, i) => { if (id !== d.id) { const e = d.els[id], q = d.at[i]; e.style.cssText += box(...q); } });
    const lift = () => {
      const all = [...S.querySelectorAll('.cd')]; state.drag = true; state.dragged = true; d.els = Object.fromEntries(all.map((e) => [e.dataset.id, e])); d.list = all.map((e) => e.dataset.id);
      d.at = all.map((e) => [e.offsetLeft, e.offsetTop, e.offsetWidth, e.offsetHeight]); d.c = d.els[d.id]; d.from = d.at[d.list.indexOf(d.id)]; S.classList.add('moving'); d.sc = S.scrollTop; d.end = S.scrollHeight - S.clientHeight; d.c.classList.add('held'); carry(d.x, d.y);
      const g = d, roll = () => { // 위아래 끝에 가져가면 화면이 따라 움직인다(휴대폰)
        if (d !== g) return; const r = S.getBoundingClientRect(), up = r.top + 56 - g.py, dn = g.py - (Math.min(r.bottom, innerHeight) - (state.edit ? 110 : 64)), v = up > 0 ? -Math.min(12, up / 5 + 2) : dn > 0 ? Math.min(12, dn / 5 + 2) : 0, was = S.scrollTop;
        if (v) { S.scrollTop = Math.min(d.end, was + v); if (S.scrollTop !== was) carry(g.px, g.py); } requestAnimationFrame(roll);
      };
      if (S.classList.contains('long')) requestAnimationFrame(roll);
    };
    const carry = (x, y) => {
      d.px = x; d.py = y; y += S.scrollTop - d.sc;
      d.c.style.transform = `translate(${R1(x - d.x)}px,${R1(y - d.y)}px) scale(1.04)`; const cx = d.from[0] + d.from[2] / 2 + x - d.x, cy = d.from[1] + d.from[3] / 2 + y - d.y, i = d.list.indexOf(d.id);
      const far = (q) => Math.hypot(q[0] + q[2] / 2 - cx, q[1] + q[3] / 2 - cy), j = d.at.reduce((a, q, n) => (far(q) < far(d.at[a]) - 1 ? n : a), i);
      if (j !== i) { d.list.splice(j, 0, d.list.splice(i, 1)[0]); seat(); }
    };
    const settle = (q, keep) => { // 손을 떼면 빈자리로 들어간다. 전화나 알림으로 끊기면 제자리로
      const back = [...S.querySelectorAll('.cd')].map((e) => e.dataset.id), moved = keep && q.list.some((id, i) => id !== back[i]), to = q.at[(keep ? q.list : back).indexOf(q.id)];
      if (!keep) back.forEach((id, i) => { if (id !== q.id) q.els[id].style.cssText += box(...q.at[i]); });
      q.c.classList.add('down'); q.c.style.transform = `translate(${R1(to[0] - q.from[0])}px,${R1(to[1] - q.from[1])}px)`;
      if (moved) { const o = load(ORDSTORE); o[state.tab] = q.list; save(ORDSTORE, o); }
      setTimeout(() => { state.drag = false; S.classList.remove('moving'); if (moved && phone()) state.edit = true; draw(); }, REDUCED ? 0 : 200);
    };
    const grab = () => { const p = byId(d.id), g = document.createElement('div'); state.drag = true; state.dragged = true; g.className = 'ghost ' + tone(p); g.style.setProperty('--bg', tileOf(p).bg); g.style.setProperty('--fs', phone() ? '24px' : '34px'); g.innerHTML = nameTag(p); document.body.appendChild(g); d.g = g; d.can = mates(d.id); S.querySelectorAll('.it').forEach((n) => n.classList.toggle('stay', !d.can.includes(n.dataset.id))); go(d.x, d.y); };
    const go = (x, y) => { d.g.style.transform = `translate(${R1(x)}px,${R1(y)}px) translate(-50%,-120%) rotate(-3deg)`; const o = document.elementsFromPoint(x, y).map((n) => n.closest && n.closest('.it')).find(Boolean), id = o && o.dataset.id; d.to = id && id !== d.id && d.can.includes(id) ? id : null; S.querySelectorAll('.it').forEach((n) => n.classList.toggle('to', n.dataset.id === d.to)); };
    S.addEventListener('pointerdown', (e) => {
      const a = e.target.closest('.it'); state.dragged = false; if (!a || e.button) return;
      if (state.drag) return; d = { id: a.dataset.id, x: e.clientX, y: e.clientY, pid: e.pointerId }; clearTimeout(hold);
      if (a.classList.contains('cd')) { d.card = true; d.now = e.pointerType === 'mouse' || (state.edit && !S.classList.contains('long')); if (!d.now) hold = setTimeout(() => { if (d) { try { S.setPointerCapture(d.pid); } catch (err) { /* 무시 */ } lift(); } }, 350); return; }
      if (state.edit) { try { S.setPointerCapture(e.pointerId); } catch (err) { /* 무시 */ } } else if (canEdit()) hold = setTimeout(() => { if (d) { state.edit = true; root.classList.add('editing'); $('.bar', root).hidden = false; $('.ed:not(.rs)', root).hidden = true; try { S.setPointerCapture(d.pid); } catch (err) { /* 무시 */ } grab(); } }, 520);
    });
    S.addEventListener('pointermove', (e) => {
      if (!d || e.pointerId !== d.pid) return; const far = Math.hypot(e.clientX - d.x, e.clientY - d.y) > 9;
      if (d.card) { if (d.c) carry(e.clientX, e.clientY); else if (far) { clearTimeout(hold); if (d.now) { try { S.setPointerCapture(d.pid); } catch (err) { /* 무시 */ } lift(); carry(e.clientX, e.clientY); } } return; }
      if (d.g) go(e.clientX, e.clientY); else if (far) { clearTimeout(hold); if (state.edit) grab(); }
    });
    const drop = (e) => { clearTimeout(hold); if (!d) return; const q = d; d = null; if (q.c) return settle(q, e.type === 'pointerup'); if (!q.g) return; q.g.remove(); state.drag = false; if (q.to && e.type === 'pointerup') swap(q.id, q.to); draw(); };
    addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
    S.addEventListener('touchmove', (e) => { if ((state.drag || (state.edit && !S.classList.contains('long'))) && e.cancelable) e.preventDefault(); }, { passive: false });
    S.addEventListener('contextmenu', (e) => { if (e.target.closest('.it') && matchMedia('(pointer:coarse)').matches) e.preventDefault(); });
    S.addEventListener('dragstart', (e) => e.preventDefault());
    let s = null; // 휴대폰: 옆으로 밀면 옆 탭
    S.addEventListener('touchstart', (e) => { const t = e.touches[0]; s = e.touches.length === 1 ? { x: t.clientX, y: t.clientY, at: Date.now() } : null; }, { passive: true });
    S.addEventListener('touchend', (e) => {
      if (!s || !phone() || SCOPE || state.edit || state.dragged || state.q || Date.now() - s.at > 600) return; const t = e.changedTouches[0], x = t.clientX - s.x, y = t.clientY - s.y;
      if (Math.abs(x) < 70 || Math.abs(x) < Math.abs(y) * 1.8 || s.x < 24 || s.x > innerWidth - 24) return;
      const L = tabList(), n = L[L.findIndex((q) => q.id === state.tab) - Math.sign(x)]; if (n) { state.dragged = true; showTab(n.id, true); }
    }, { passive: true });
  }

  /* ---------- 읽어 오기 ---------- */
  const KEEP = ['key', 'date', 'period', 'label', 'title', 'summary', 'publishedAt', 'link', 'tileImg', 'cover', 'empty', 'status', 'regime', 'guru'];
  async function refresh() {
    state.last = Date.now(); let failed = 0; memo = new Map();
    state.summaries = await getJSON('summaries.json').catch(() => state.summaries || {});
    await Promise.all(visible().map(async (p) => {
      const s = p.source || {}, T = p.tile || {};
      try {
        const it = await (ADAPTERS[s.type || 'static'] || ADAPTERS.static)(s);
        if (!it.summary && it.key) it.summary = (state.summaries[p.id] || {})[it.key] || '';
        if (T.draw === 'regime') { const v = await getJSON('/regime/verdict.json').catch(() => null); if (v && v.usable) it.regime = { scores: v.scores, chart: v.chart.slice(-110) }; }
        if (T.liveImg && it.ctx) it.tileImg = fill(T.liveImg, it.ctx);
        state.items[p.id] = it;
      } catch (err) { failed++; state.items[p.id] = { ...itemOf(p), failed: true }; console.warn('[가판대]', p.id, err); }
    }));
    memo = null; const keep = {}; visible().forEach((p) => { const it = itemOf(p); if (it.key) keep[p.id] = Object.fromEntries(KEEP.filter((k) => it[k] != null).map((k) => [k, it[k]])); else if (it.regime) keep[p.id] = { regime: it.regime }; });
    save(ITEMSTORE, { ...load(ITEMSTORE), ...keep }); // 탭 전용 주소에서는 그 탭 것만 새로 적는다. 다음에 열 때 기다리지 않고 바로 그린다
    clearTimeout(state.retry); state.tries = failed ? (state.tries || 0) + 1 : 0;
    if (failed && state.tries <= 3) state.retry = setTimeout(refresh, 60e3);
    const sig = JSON.stringify(keep); if (sig !== state.sig) { state.sig = sig; draw(); } root.dataset.ready = '1';
  }
  function fromAddress() { // #market, #market/read 같은 옛 주소도 그 탭으로
    let h = ''; try { h = decodeURIComponent(location.hash.slice(1)).split('/')[0]; } catch (err) { h = ''; }
    return tabList().some((t) => t.id === h) ? h : null;
  }
  async function start() {
    try { [state.cfg, state.snap] = await Promise.all([getJSON('projects.json'), getJSON('icons/tile/snap.json').catch(() => null)]); }
    catch (err) { root.innerHTML = '<p class="no">목록을 읽지 못했어요. 잠시 뒤 새로 고쳐 주세요.</p>'; return; }
    state.snap = state.snap || { radar: [], rx: 0.35, ry: 0.64, fund: [], candle: [[1, 3, 0, 2], [2, 4, 1, 3]] };
    const cfg = state.cfg; if (SCOPE) cfg.projects = cfg.projects.filter((p) => p.tab === SCOPE);
    try { // 다른 주소의 앱이 ?seen=<id>.<호 키>를 붙여 돌아오면 그 호까지 읽음
      const q = new URLSearchParams(location.search).get('seen'), m = q && /^([a-z0-9]+)\.(\d{4}-\d{2}-\d{2})$/.exec(q);
      if (m && byId(m[1])) { const o = seenAll(), cur = o[m[1]]; if (!cur || !cur.key || String(cur.key) < m[2]) { o[m[1]] = { key: m[2], at: Date.now() }; seenSave(o); } }
      if (q) history.replaceState(null, '', location.pathname + location.hash);
    } catch (err) { /* 무시 */ }
    state.items = load(ITEMSTORE); state.sig = JSON.stringify(state.items);
    let back = null; // 가판대에서 연 앱에서 돌아오면 보던 탭으로
    try { const r = document.referrer ? new URL(document.referrer) : null; if (r && (r.host !== location.host ? /seoks\.app$/.test(r.host) : !/^\/(index\.html)?$/.test(r.pathname))) back = sessionStorage.getItem(TABSTORE); } catch (err) { back = null; }
    const first = Object.keys(state.items).length ? null : refresh(); // 처음 온 기기는 자료를 잠깐 기다린다
    await Promise.race([Promise.all([first, document.fonts ? document.fonts.load('800 30px "Pretendard Variable"', '석스').catch(() => 0) : 0]), new Promise((r) => setTimeout(r, 900))]);
    showTab(fromAddress() || back || tabList()[0].id);
    if (document.fonts) { let t = 0; const again = () => { clearTimeout(t); t = setTimeout(() => { Object.keys(widths).forEach((k) => delete widths[k]); draw(); }, 60); }; document.fonts.addEventListener('loadingdone', again); document.fonts.ready.then(again); }
    addEventListener('hashchange', () => { const h = fromAddress(); if (h) showTab(h); });
    setInterval(() => { if (!document.hidden) refresh(); }, REFRESH);
    document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - state.last > 5 * 60e3) refresh(); });
    addEventListener('online', () => { state.tries = 0; refresh(); });
    addEventListener('pageshow', (e) => { if (e.persisted) { document.querySelectorAll('.fly').forEach((f) => f.remove()); draw(); } });
    let rz = 0; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(draw, 80); });
    addEventListener('storage', (e) => { if (e.key === STORE) draw(); });
    await (first || refresh());
  }
  start();
})();
