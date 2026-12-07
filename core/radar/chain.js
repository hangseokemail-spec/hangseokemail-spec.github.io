/* 실적 레이더 v2 — 실(밸류 체인)·관계도 부품 (radar-chain, 2026-12-08)
 * 순수 JS + SVG. 외부 라이브러리 없음. CSS는 .cr- 접두사로 부품이 스스로 넣는다.
 *
 *   ChainRadar.thread(el, chains, signals, opts)        실 전체(시작 화면). → {line}
 *   ChainRadar.mini(el, chains, signals, ticker, opts)  회사 한 장의 실 띠 + 제목 문장. → {line, place, chain, node}
 *   ChainRadar.graph(el, links, signals, opts)          관계도(가운데 = opts.center 고정). → {line, sub}
 *   ChainRadar.summarize(chain, signals, nodeTemp)      제목 문장만(그림 없이). → {line, reach, bottleneck, slow}
 *
 * chains  = chains.json 통째(또는 그 안 chains[i] 하나 — 이름·home·alias는 마지막에 받은 통째 값을 씀)
 * signals = radar.json 통째 / radar.json의 companies / signals.json 통째 / {티커: signal} 아무거나
 * opts.onPick(ticker)  회사를 누르면 부름(회사 한 장으로 이동)
 * opts.nodeTemp        radar.json node_temp (없으면 signals가 radar.json 통째일 때 거기서 꺼냄)
 * 모양 약속은 chain-schema.md.
 */
(function (root) {
  'use strict';

  var COL = { up: '#1a7f37', flat: '#8e8e93', down: '#d1242f', none: '#c7c7cc', ink: '#1d1d1f', sub: '#6e6e73', blue: '#0071e3', wire: '#d2d2d7' };
  var WORD = { up: '가속', flat: '유지', down: '둔화', none: '미발표' };
  var CONF = { confirmed: '공시로 확인', said: '콜에서 말로만', guess: '추정' };
  var CONF_RANK = { confirmed: 3, said: 2, guess: 1 };
  var REL = { supplier: '공급사', customer: '고객', partner: '협력', competitor: '경쟁' };

  var DEFS = { names: {}, alias: {}, home: {}, chains: [] };
  var TEMP_FIRST = false; // true면 radar.json node_temp.phase가 회사 신호보다 먼저

  // ---------- 기본 도구 ----------
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function el$(html) { var d = document.createElement('div'); d.innerHTML = html; return d.firstElementChild; }
  function key(t) { return t == null ? t : (DEFS.alias[t] || t); }

  // 한국어 조사: 받침 있으면 a, 없으면 b
  function hasJong(word) {
    var s = String(word || '').replace(/[\s)\]'"”’·.]+$/, '');
    if (!s) return false;
    var ch = s.charAt(s.length - 1), code = ch.charCodeAt(0);
    if (code >= 0xac00 && code <= 0xd7a3) return (code - 0xac00) % 28 !== 0;
    if (/[0-9]/.test(ch)) return '013678'.indexOf(ch) >= 0;
    if (/[a-zA-Z]/.test(ch)) return 'lmnrLMNR'.indexOf(ch) >= 0;
    return false;
  }
  function josa(word, a, b) { return word + (hasJong(word) ? a : b); }

  function stateOf(v) {
    if (v == null) return null;
    v = String(v).toLowerCase();
    if (v === 'accel' || v === 'up' || v === '가속') return 'up';
    if (v === 'hold' || v === 'flat' || v === '유지') return 'flat';
    if (v === 'slow' || v === 'down' || v === '둔화') return 'down';
    return null;
  }

  // 받은 데이터를 장부에 담기
  function use(chains) {
    if (!chains) return DEFS;
    if (chains.chains) {
      DEFS.chains = chains.chains;
      DEFS.names = chains.names || DEFS.names;
      DEFS.alias = chains.alias || DEFS.alias;
      DEFS.home = chains.home || DEFS.home;
    }
    return DEFS;
  }
  function chainList(chains) {
    if (!chains) return DEFS.chains;
    if (chains.chains) { use(chains); return chains.chains; }
    if (chains.steps) return [chains];
    if (Array.isArray(chains)) return chains;
    return DEFS.chains;
  }

  // signals → get(t) = {state, value, label, say, short, name, has}
  function sigReader(signals) {
    var map = signals || {};
    if (map.companies) map = map.companies;
    else if (map.by) map = map.by;
    var norm = {};
    Object.keys(map).forEach(function (t) { norm[key(t)] = map[t]; });
    return function (t) {
      t = key(t);
      var e = norm[t], s = e;
      var name = DEFS.names[t] || t;
      if (e && e.ko) name = e.ko; else if (e && e.name) name = e.name;
      if (e && e.signal && typeof e.signal === 'object') s = e.signal;
      if (!s || typeof s !== 'object') return { state: null, name: name, t: t };
      var st = stateOf(s.state != null ? s.state : (typeof s.signal === 'string' ? s.signal : null));
      var num = s.num || {};
      return {
        t: t, name: name, state: st,
        value: s.value != null ? s.value : num.value,
        label: num.label || s.label || '',
        say: s.say || '',
        short: !!(s.short_supply != null ? s.short_supply : s.tight)
      };
    };
  }
  function tempOf(signals, opts) {
    if (opts && opts.nodeTemp) return opts.nodeTemp;
    return (signals && signals.node_temp) || {};
  }

  // ---------- 마디 상태 ----------
  function nodeState(chain, node, get, temp) {
    var priv = node.private || [];
    var members = (node.tickers || []).map(key).filter(function (t) { return priv.map(key).indexOf(t) < 0; });
    var rows = members.map(get), rep = null, sum = 0, n = 0, shorts = 0;
    rows.forEach(function (r) {
      if (!r.state) return;
      n++; sum += r.state === 'up' ? 1 : r.state === 'down' ? -1 : 0;
      if (r.short) shorts++;
      if (!rep) rep = r;
    });
    var st = null;
    if (n) { var m = sum / n; st = m >= 0.3 ? 'up' : m <= -0.3 ? 'down' : 'flat'; }
    var nt = temp && temp[chain.id + '/' + node.id];
    if (nt && stateOf(nt.phase) && (!n || TEMP_FIRST)) st = stateOf(nt.phase);
    // 발표한 회사 중 공급 부족을 말한 회사가 있으면 병목 — 대표는 그 회사로
    if (shorts) rows.some(function (r) { if (r.state && r.short) { rep = r; return true; } return false; });
    return {
      id: node.id, node: node, chain: chain.id, state: st, n: n, total: members.length,
      shorts: shorts, short: shorts > 0, rep: rep, rows: rows, members: members,
      privates: priv.map(key), line: nt && nt.line
    };
  }

  function summarize(chain, signals, nodeTemp) {
    var get = typeof signals === 'function' ? signals : sigReader(signals);
    var temp = nodeTemp || tempOf(signals);
    var steps = chain.steps.map(function (s, i) {
      return s.nodes.map(function (nd) { var x = nodeState(chain, nd, get, temp); x.idx = i; return x; });
    });
    var all = [].concat.apply([], steps);
    var reachIdx = -1;
    all.forEach(function (x) { if (x.state === 'up' && x.idx > reachIdx) reachIdx = x.idx; });
    var reach = reachIdx >= 0 ? steps[reachIdx].filter(function (x) { return x.state === 'up'; }) : [];
    var bott = all.filter(function (x) { return x.short; })
      .sort(function (a, b) { return (b.shorts - a.shorts) || (b.idx - a.idx); }).slice(0, 2);
    var slow = all.filter(function (x) { return x.state === 'down'; });
    var names = function (arr) { return arr.map(function (x) { return x.node.short && x.node.name.length > 5 ? x.node.short : x.node.name; }).join('·'); };
    var line;
    if (!all.some(function (x) { return x.state; })) line = '아직 이 실에서 발표한 회사가 없다';
    else {
      var p1;
      if (reachIdx < 0) p1 = '가속하는 마디가 없다';
      else if (reachIdx === firstDataIdx(steps)) p1 = names(reach) + '만 가속';
      else p1 = '수요는 ' + names(reach) + '까지 번졌다';
      var p2 = bott.length ? '병목은 ' + names(bott) : '공급 부족을 말한 곳은 없다';
      var slowOnly = slow.filter(function (x) { return bott.indexOf(x) < 0; });
      var p3 = slowOnly.length ? ' · ' + josa(names(slowOnly), '은', '는') + ' 둔화' : '';
      line = p1 + ' — ' + p2 + p3;
    }
    return { line: line, reach: reach, bottleneck: bott, slow: slow, steps: steps };
  }
  function firstDataIdx(steps) {
    for (var i = 0; i < steps.length; i++) if (steps[i].some(function (x) { return x.state; })) return i;
    return -1;
  }

  // ---------- CSS ----------
  var CSS = [
    '.cr-root{font-family:Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:#1d1d1f;line-height:1.45;word-break:keep-all;-webkit-font-smoothing:antialiased}',
    '.cr-root *{box-sizing:border-box}',
    '.cr-title{font-size:19px;font-weight:700;letter-spacing:-.01em;margin:0 0 4px}',
    '.cr-q{font-size:13px;color:#6e6e73;margin:0 0 10px}',
    '.cr-legend{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:#6e6e73;margin:0 0 12px;align-items:center}',
    '.cr-legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;vertical-align:-1px}',
    '.cr-legend .cr-lw{display:inline-block;width:22px;height:0;border-top:3px solid #1a7f37;margin-right:4px;vertical-align:3px}',
    '.cr-legend .cr-ls{display:inline-block;width:22px;height:0;margin-right:4px;vertical-align:3px;border-top-color:#8e8e93;border-top-style:solid}',
    '.cr-switch{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px}',
    '.cr-switch button{font:inherit;font-size:13px;border:1px solid #d2d2d7;background:#fff;color:#1d1d1f;border-radius:999px;padding:5px 12px;cursor:pointer}',
    '.cr-switch button[aria-pressed="true"]{background:#1d1d1f;color:#fff;border-color:#1d1d1f}',
    '.cr-dot{display:inline-block;width:12px;height:12px;border-radius:50%;flex:none;border:2px solid transparent}',
    '.cr-dot.s-up{background:#1a7f37}.cr-dot.s-flat{background:#8e8e93}.cr-dot.s-down{background:#d1242f}.cr-dot.s-none{background:#fff;border-color:#c7c7cc}',
    '.cr-badge{display:inline-block;font-size:11px;font-weight:700;color:#fff;background:#1d1d1f;border-radius:4px;padding:1px 5px;margin-left:4px;vertical-align:1px}',
    /* thread */
    '.cr-scroll{position:relative}',
    '.cr-mode-scroll .cr-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:6px}',
    '.cr-steps{position:relative;display:flex;gap:22px;align-items:center}',
    '.cr-wire{position:absolute;left:0;top:0;pointer-events:none;overflow:visible}',
    '.cr-step{display:flex;flex-direction:column;gap:10px;flex:1 1 0;min-width:0;position:relative;z-index:1}',
    '.cr-mode-scroll .cr-step{flex:0 0 156px}',
    '.cr-node{background:#fff;border:1px solid #e5e5ea;border-radius:12px;padding:9px 10px 10px;position:relative}',
    '.cr-node.is-focus{border-color:#0071e3;box-shadow:0 0 0 2px rgba(0,113,227,.18)}',
    '.cr-nhead{display:flex;align-items:center;gap:6px;font-size:14px;font-weight:700;line-height:1.25}',
    '.cr-nhead b{min-width:0}',
    '.cr-phase{font-size:12px;margin-top:3px;color:#6e6e73}',
    '.cr-phase strong{font-weight:700}',
    '.cr-phase .s-up{color:#1a7f37}.cr-phase .s-flat{color:#6e6e73}.cr-phase .s-down{color:#d1242f}.cr-phase .s-none{color:#8e8e93}',
    '.cr-num{margin-top:6px;font-size:12px;color:#6e6e73;line-height:1.3}',
    '.cr-num b{display:block;font-size:17px;color:#1d1d1f;font-weight:700;letter-spacing:-.01em}',
    '.cr-say{margin-top:5px;font-size:12px;color:#1d1d1f;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}',
    '.cr-cos{display:flex;flex-wrap:wrap;gap:4px;margin-top:7px}',
    '.cr-co{font:inherit;font-size:11.5px;display:inline-flex;align-items:center;gap:4px;border:1px solid #e5e5ea;background:#fafafa;border-radius:999px;padding:2px 7px 2px 5px;cursor:pointer;color:#1d1d1f;white-space:nowrap}',
    '.cr-co:hover,.cr-co:focus-visible{border-color:#0071e3;outline:none}',
    '.cr-co .cr-dot{width:8px;height:8px;border-width:1.5px}',
    '.cr-co.is-focus{border-color:#0071e3;background:#f0f6ff;font-weight:700}',
    '.cr-co.is-priv{cursor:default;color:#6e6e73}',
    '.cr-more{font:inherit;font-size:11.5px;color:#0071e3;padding:2px 4px;background:none;border:0;cursor:pointer}',
    '.cr-jump{font:inherit;font-size:12px;color:#0071e3;background:none;border:0;padding:0;margin-top:7px;cursor:pointer}',
    /* 세로(휴대폰) */
    '.cr-mode-col .cr-steps{display:block;padding-left:28px}',
    '.cr-mode-col .cr-step{display:block}',
    '.cr-mode-col .cr-step+.cr-step{margin-top:12px}',
    '.cr-mode-col .cr-node+.cr-node{margin-top:8px}',
    '.cr-mode-col .cr-step.is-par .cr-node{margin-left:14px}',
    '.cr-mode-col .cr-node>.cr-nhead>.cr-dot{position:absolute;left:-27px;top:12px}',
    '.cr-mode-col .cr-step.is-par .cr-node>.cr-nhead>.cr-dot{left:-33px}',
    '.cr-mode-col .cr-say{-webkit-line-clamp:unset;display:block}',
    '.cr-par-tag{display:none;font-size:11px;color:#6e6e73;margin:0 0 4px 14px}',
    '.cr-mode-col .is-par .cr-par-tag{display:block}',
    /* mini */
    '.cr-mini .cr-title{font-size:17px}',
    '.cr-place{font-size:13px;color:#6e6e73;margin:0 0 10px}',
    '.cr-band{display:flex;align-items:flex-start;margin:4px 0 10px;position:relative;max-width:820px}',
    '.cr-bi{flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;position:relative;background:none;border:0;font:inherit;color:inherit;padding:0;cursor:pointer}',
    '.cr-bi::before{content:"";position:absolute;top:13px;right:50%;width:100%;height:2px;background:#d2d2d7;z-index:0}',
    '.cr-bi.hot::before{background:#1a7f37;height:3px;top:12.5px}',
    '.cr-bi.first::before{display:none}',
    '.cr-bi .cr-dots{height:28px;display:flex;align-items:center;gap:3px;position:relative;z-index:1;background:transparent}',
    '.cr-bi .cr-dots .cr-dot{box-shadow:0 0 0 3px #fff}',
    '.cr-bi.is-focus .cr-dots .cr-dot.is-me{width:18px;height:18px;box-shadow:0 0 0 3px #fff,0 0 0 5px #0071e3}',
    '.cr-bl{font-size:11.5px;line-height:1.25;text-align:center;color:#1d1d1f;max-width:100%;overflow-wrap:anywhere}',
    '.cr-bl small{display:block;color:#6e6e73;font-size:10.5px}',
    '.cr-bi.is-focus .cr-bl{font-weight:700;color:#0071e3}',
    '.cr-here{position:absolute;top:-16px;font-size:10px;font-weight:700;color:#0071e3;white-space:nowrap}',
    '.cr-gap{flex:0 0 18px;text-align:center;color:#8e8e93;font-size:13px;line-height:28px;position:relative}',
    '.cr-gap::before{content:"";position:absolute;top:13px;left:0;right:0;border-top:2px dotted #d2d2d7}',
    '.cr-gap span{position:relative;background:#fff;padding:0 1px}',
    '.cr-ctx{font-size:13px;margin:0;padding:0;list-style:none}',
    '.cr-ctx li{margin:4px 0;display:flex;gap:6px;align-items:baseline}',
    '.cr-ctx .cr-k{flex:none;color:#6e6e73;font-size:12px;width:44px}',
    '.cr-peers{display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin-top:8px;font-size:12px;color:#6e6e73}',
    /* graph */
    '.cr-graph svg{display:block;width:100%;height:auto;overflow:visible}',
    '.cr-gnode{cursor:pointer;outline:none}',
    '.cr-gnode rect{fill:#fff;stroke:#d2d2d7;stroke-width:1}',
    '.cr-gnode:hover rect,.cr-gnode:focus-visible rect{stroke:#0071e3;stroke-width:1.5}',
    '.cr-gnode text{font-size:12.5px;fill:#1d1d1f}',
    '.cr-gcenter rect{fill:#f0f6ff;stroke:#0071e3;stroke-width:2}',
    '.cr-gcenter text.cr-gt{font-size:15px;font-weight:700}',
    '.cr-gcenter text.cr-gs{font-size:11.5px;fill:#6e6e73}',
    '.cr-gcenter{cursor:default}',
    '.cr-glab{font-size:11.5px;fill:#6e6e73}',
    '.cr-details{margin-top:10px;font-size:13px}',
    '.cr-details summary{cursor:pointer;color:#0071e3;font-size:13px}',
    '.cr-details ul{margin:8px 0 0;padding:0;list-style:none}',
    '.cr-details li{padding:6px 0;border-top:1px solid #f2f2f2}',
    '.cr-details li b{font-weight:700}',
    '.cr-details .cr-mut{color:#6e6e73;font-size:12px}',
    '.cr-empty{font-size:13px;color:#6e6e73}'
  ].join('\n');
  function injectCSS() {
    if (document.getElementById('cr-style')) return;
    var s = document.createElement('style'); s.id = 'cr-style'; s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  function dot(st, extra) { return '<span class="cr-dot s-' + (st || 'none') + (extra ? ' ' + extra : '') + '"></span>'; }
  function legendStates() {
    return '<span><i style="background:' + COL.up + '"></i>가속</span><span><i style="background:' + COL.flat + '"></i>유지</span>' +
      '<span><i style="background:' + COL.down + '"></i>둔화</span><span><i style="background:#fff;border:1.5px solid ' + COL.none + ';width:8px;height:8px"></i>미발표</span>';
  }

  // ---------- 실 전체 ----------
  function thread(el, chains, signals, opts) {
    opts = opts || {}; injectCSS();
    var list = chainList(chains);
    var get = sigReader(signals), temp = tempOf(signals, opts);
    var cur = opts.id || (list[0] && list[0].id);
    var focus = key(opts.focus);
    var showSwitch = opts.switcher !== false && list.length > 1;
    var result = {};
    if (el._crRO) { el._crRO.disconnect(); el._crRO = null; }

    function render() {
      var chain = list.filter(function (c) { return c.id === cur; })[0] || list[0];
      if (!chain) { el.innerHTML = ''; return; }
      var sm = summarize(chain, get, temp);
      result.line = sm.line; result.chain = chain.id;
      var sw = showSwitch ? '<div class="cr-switch" role="group" aria-label="실 고르기">' + list.map(function (c) {
        return '<button type="button" data-chain="' + esc(c.id) + '" aria-pressed="' + (c.id === chain.id) + '">' + esc(c.name) + '</button>';
      }).join('') + '</div>' : '';
      var html = '<div class="cr-root cr-thread">' + sw +
        '<h3 class="cr-title">' + esc(sm.line) + '</h3>' +
        '<p class="cr-q">' + esc(chain.name) + ' 실 · ' + esc(chain.question || '') + ' — 왼쪽(위)이 돈을 쓰는 쪽, 오른쪽(아래)이 공급하는 쪽</p>' +
        '<div class="cr-legend">' + legendStates() +
        '<span><span class="cr-badge" style="margin:0 4px 0 0">병목</span>공급이 모자란다고 말한 마디</span>' +
        '<span><span class="cr-lw"></span>초록 실 = 수요가 이어져 번진 구간</span></div>' +
        '<div class="cr-scroll"><div class="cr-steps">' +
        sm.steps.map(function (step) {
          var par = step.length > 1;
          return '<div class="cr-step' + (par ? ' is-par' : '') + '">' +
            (par ? '<div class="cr-par-tag">갈래 ' + step.length + '곳 — ' + esc(step.map(function (x) { return x.node.name; }).join(' · ')) + '</div>' : '') +
            step.map(function (x) { return nodeHTML(x, focus, opts); }).join('') + '</div>';
        }).join('') +
        '<svg class="cr-wire" aria-hidden="true"></svg></div></div></div>';
      el.innerHTML = html;
      el.querySelectorAll('.cr-switch button').forEach(function (b) {
        b.addEventListener('click', function () { cur = b.getAttribute('data-chain'); render(); if (opts.onChain) opts.onChain(cur); });
      });
      bindPick(el, opts);
      el.querySelectorAll('.cr-jump').forEach(function (b) {
        b.addEventListener('click', function () {
          var to = b.getAttribute('data-chain');
          if (list.some(function (c) { return c.id === to; })) { cur = to; render(); if (opts.onChain) opts.onChain(cur); }
        });
      });
      layout(sm);
    }

    function layout(sm) {
      var root = el.querySelector('.cr-thread'); if (!root) return;
      var W = root.clientWidth, n = sm.steps.length, per = (W - (n - 1) * 22) / n;
      var mode = opts.mode || (per >= 128 ? 'row' : W >= 640 ? 'scroll' : 'col');
      root.classList.remove('cr-mode-row', 'cr-mode-scroll', 'cr-mode-col');
      root.classList.add('cr-mode-' + mode);
      root._mode = mode; root._w = W;
      wires(root, sm, mode);
    }

    render();
    if (typeof ResizeObserver !== 'undefined') {
      var t = null;
      el._crRO = new ResizeObserver(function () {
        clearTimeout(t);
        t = setTimeout(function () {
          var root = el.querySelector('.cr-thread');
          if (root && Math.abs(root.clientWidth - (root._w || 0)) > 4) render();
        }, 80);
      });
      el._crRO.observe(el);
    }
    return result;
  }

  function nodeHTML(x, focus, opts) {
    var nd = x.node, st = x.state;
    var isFocus = focus && x.members.concat(x.privates).indexOf(focus) >= 0;
    var phase = x.privates.length && !x.members.length
      ? '<span class="s-none">상장 전 — 실적 공개 없음</span>'
      : '<strong class="s-' + (st || 'none') + '">' + (st ? WORD[st] : '아직 발표 전') + '</strong>' +
        (x.total ? (x.n ? ' · ' + x.total + '곳 중 ' + x.n + '곳 발표' : ' · ' + x.total + '곳') : '');
    var rep = x.rep;
    var num = rep && rep.value != null && rep.value !== ''
      ? '<div class="cr-num"><b>' + esc(rep.value) + '</b>' + esc(rep.name) + (rep.label ? ' ' + esc(rep.label) : '') + '</div>' : '';
    var sayWho = num ? '' : esc(rep && rep.name) + ' ';
    var say = rep && rep.say ? '<div class="cr-say" title="' + esc(rep.name + ': ' + rep.say) + '">' + sayWho + '“' + esc(rep.say) + '”</div>' : '';
    if (!say && x.line) say = '<div class="cr-say">' + esc(x.line) + '</div>';
    var cos = x.privates.map(function (t) {
      return '<span class="cr-co is-priv" title="상장 전">' + esc(DEFS.names[t] || t) + '</span>';
    }).concat(x.rows.slice().sort(function (a, b) { return (b.state ? 1 : 0) - (a.state ? 1 : 0); }).map(function (r) {
      return '<button type="button" class="cr-co' + (r.t === focus ? ' is-focus' : '') + '" data-pick="' + esc(r.t) + '" aria-label="' + esc(r.name + ' ' + (r.state ? WORD[r.state] : '미발표')) + '">' + dot(r.state) + esc(r.name) + '</button>';
    }));
    var cap = x.n ? (opts.chipCap || 3) : (x.privates.length ? 9 : 0), more = '';
    if (cos.length > cap) { more = '<button type="button" class="cr-more" title="모두 보기">' + (cap ? '+' + (cos.length - cap) + '곳' : '회사 ' + cos.length + '곳 보기') + '</button>'; }
    var shown = cos.slice(0, cap).join('') + more;
    var full = cos.join('');
    var jump = nd.to_chain ? '<button type="button" class="cr-jump" data-chain="' + esc(nd.to_chain) + '">→ ' + esc(chainName(nd.to_chain)) + ' 실로 이어짐</button>' : '';
    return '<div class="cr-node s-' + (st || 'none') + (isFocus ? ' is-focus' : '') + (x.short ? ' is-short' : '') + '" data-node="' + esc(nd.id) + '" title="' + esc(nd.role || '') + '">' +
      '<div class="cr-nhead">' + dot(st) + '<b>' + esc(nd.name) + '</b>' + (x.short ? '<span class="cr-badge">병목</span>' : '') + '</div>' +
      '<div class="cr-phase">' + phase + '</div>' + num + say +
      '<div class="cr-cos" data-full="' + esc(full) + '">' + shown + '</div>' + jump + '</div>';
  }
  function chainName(id) {
    var c = DEFS.chains.filter(function (c) { return c.id === id; })[0];
    return c ? c.name : id;
  }
  function bindPick(scope, opts) {
    scope.querySelectorAll('[data-pick]').forEach(function (b) {
      b.addEventListener('click', function (ev) {
        ev.stopPropagation();
        if (opts.onPick) opts.onPick(b.getAttribute('data-pick'));
      });
    });
    // 세로 모드에선 회사 칩을 모두 펼침
    var root = scope.querySelector('.cr-thread');
    scope.querySelectorAll('.cr-more').forEach(function (m) {
      m.style.cursor = 'pointer';
      m.addEventListener('click', function () {
        var box = m.parentNode; box.innerHTML = box.getAttribute('data-full'); bindPick(box, opts);
      });
    });
    void root;
  }

  function wires(root, sm, mode) {
    var box = root.querySelector('.cr-steps'), svg = root.querySelector('.cr-wire');
    if (!box || !svg) return;
    if (mode === 'col') {
      root.querySelectorAll('.cr-cos').forEach(function (c) {
        var m = c.querySelector('.cr-more');
        if (m && m.textContent.charAt(0) === '+') { c.innerHTML = c.getAttribute('data-full'); }
      });
      bindPickOnce(root);
    }
    var B = box.getBoundingClientRect();
    svg.setAttribute('width', box.scrollWidth); svg.setAttribute('height', box.scrollHeight);
    svg.style.width = box.scrollWidth + 'px'; svg.style.height = box.scrollHeight + 'px';
    var stepEls = Array.prototype.slice.call(box.querySelectorAll('.cr-step'));
    var pts = stepEls.map(function (s, i) {
      return Array.prototype.slice.call(s.querySelectorAll('.cr-node')).map(function (n, j) {
        var r = n.getBoundingClientRect(), d = n.querySelector('.cr-dot').getBoundingClientRect();
        return {
          l: r.left - B.left, r: r.right - B.left, y: d.top + d.height / 2 - B.top,
          dx: d.left + d.width / 2 - B.left, st: sm.steps[i][j].state
        };
      });
    });
    var paths = [];
    for (var i = 0; i < pts.length - 1; i++) {
      pts[i].forEach(function (a) {
        pts[i + 1].forEach(function (b) {
          var hot = a.st === 'up' && b.st === 'up', d;
          if (mode === 'col') {
            var dy = Math.max(12, (b.y - a.y) / 2);
            d = 'M' + a.dx + ' ' + a.y + ' C' + a.dx + ' ' + (a.y + dy) + ' ' + b.dx + ' ' + (b.y - dy) + ' ' + b.dx + ' ' + b.y;
          } else {
            var mx = (a.r + b.l) / 2;
            d = 'M' + a.r + ' ' + a.y + ' C' + mx + ' ' + a.y + ' ' + mx + ' ' + b.y + ' ' + b.l + ' ' + b.y;
          }
          paths.push({ d: d, hot: hot });
        });
      });
    }
    paths.sort(function (a, b) { return a.hot - b.hot; });
    svg.innerHTML = paths.map(function (p) {
      return '<path d="' + p.d + '" fill="none" stroke="' + (p.hot ? COL.up : COL.wire) + '" stroke-width="' + (p.hot ? 3 : 2) + '" stroke-linecap="round"/>';
    }).join('');
  }
  function bindPickOnce(root) {
    var host = root.parentNode, opts = host && host._crOpts;
    root.querySelectorAll('[data-pick]').forEach(function (b) {
      if (b._crb) return; b._crb = 1;
      b.addEventListener('click', function (ev) { ev.stopPropagation(); if (opts && opts.onPick) opts.onPick(b.getAttribute('data-pick')); });
    });
  }

  // ---------- 회사 한 장의 실 띠 ----------
  function findPlace(list, t, prefer) {
    var h = prefer || DEFS.home[t];
    if (h === null && !prefer) return null;
    if (h) {
      var p = h.split('/');
      var c = list.filter(function (c) { return c.id === p[0]; })[0];
      if (c) for (var i = 0; i < c.steps.length; i++)
        for (var j = 0; j < c.steps[i].nodes.length; j++)
          if (c.steps[i].nodes[j].id === p[1]) return { chain: c, idx: i, node: c.steps[i].nodes[j] };
    }
    for (var a = 0; a < list.length; a++)
      for (var b = 0; b < list[a].steps.length; b++)
        for (var k = 0; k < list[a].steps[b].nodes.length; k++)
          if ((list[a].steps[b].nodes[k].tickers || []).map(key).indexOf(t) >= 0)
            return { chain: list[a], idx: b, node: list[a].steps[b].nodes[k] };
    return null;
  }

  function mini(el, chains, signals, ticker, opts) {
    opts = opts || {}; injectCSS();
    var list = chainList(chains), t = key(ticker);
    var get = sigReader(signals), temp = tempOf(signals, opts);
    var place = findPlace(list, t, opts.place);
    if (!place) { el.innerHTML = ''; return { line: null, place: null, chain: null, node: null }; }
    var chain = place.chain, sm = summarize(chain, get, temp), fi = place.idx;
    var me = get(t), win = opts.window != null ? opts.window : ((el.clientWidth || 0) >= 720 ? 99 : 2);
    var last = chain.steps.length - 1, lo = Math.max(0, fi - win), hi = Math.min(last, fi + win);
    var need = 2 * win - (hi - lo);
    if (need > 0) { if (lo === 0) hi = Math.min(last, hi + need); else if (hi === last) lo = Math.max(0, lo - need); }
    var focusState = sm.steps[fi].filter(function (x) { return x.node.id === place.node.id; })[0];
    var placeLine = josa(me.name, '은', '는') + ' ' + chain.name + ' 실의 ' + place.node.name + ' 마디 — ' +
      (focusState.state ? '이 마디는 ' + WORD[focusState.state] : '이 마디는 아직 발표 전') +
      (focusState.short ? ', 공급 부족을 말함(병목)' : '');

    var items = [];
    if (lo > 0) items.push('<div class="cr-gap" title="' + esc(chain.steps.slice(0, lo).map(function (s) { return s.nodes.map(function (n) { return n.name; }).join('·'); }).join(' → ')) + '"><span>…</span></div>');
    for (var i = lo; i <= hi; i++) {
      var step = sm.steps[i], isF = i === fi;
      var prev = i > 0 ? sm.steps[i - 1] : null;
      var hot = prev && prev.some(function (x) { return x.state === 'up'; }) && step.some(function (x) { return x.state === 'up'; });
      var dots, label;
      if (step.length === 1) {
        var x = step[0];
        dots = dot(x.state, isF ? 'is-me' : '');
        label = esc(x.node.short || x.node.name) + (x.short ? '<small>병목</small>' : '');
      } else {
        dots = step.map(function (x) { return dot(x.state, isF && x.node.id === place.node.id ? 'is-me' : ''); }).join('');
        if (isF) label = esc(place.node.short || place.node.name) + '<small>갈래 ' + step.length + '</small>';
        else label = step.map(function (x) { return esc(x.node.short || x.node.name); }).join('·') + (step.some(function (x) { return x.short; }) ? '<small>병목 있음</small>' : '');
      }
      var pickT = (step.filter(function (x) { return isF ? x.node.id === place.node.id : true; })[0] || step[0]);
      var target = isF ? t : ((pickT.rep && pickT.rep.t) || pickT.members[0] || '');
      items.push('<button type="button" class="cr-bi' + (i === lo && lo === 0 ? ' first' : '') + (i === lo && lo > 0 ? '' : '') + (hot ? ' hot' : '') + (isF ? ' is-focus' : '') + '"' +
        (target && !isF ? ' data-pick="' + esc(target) + '"' : '') +
        ' aria-label="' + esc(step.map(function (x) { return x.node.name + ' ' + (x.state ? WORD[x.state] : '발표 전'); }).join(', ')) + '"' +
        ' title="' + esc(step.map(function (x) { return x.node.name + ' ' + (x.state ? WORD[x.state] : '발표 전') + (x.short ? ' · 병목' : ''); }).join(' / ')) + '">' +
        (isF ? '<span class="cr-here">여기</span>' : '') +
        '<span class="cr-dots">' + dots + '</span><span class="cr-bl">' + label + '</span></button>');
    }
    if (hi < chain.steps.length - 1) items.push('<div class="cr-gap" title="' + esc(chain.steps.slice(hi + 1).map(function (s) { return s.nodes.map(function (n) { return n.name; }).join('·'); }).join(' → ')) + '"><span>…</span></div>');

    // 앞·뒤 마디 한 줄씩
    function ctx(idx, label) {
      if (idx < 0 || idx >= sm.steps.length) return '';
      var step = sm.steps[idx];
      var pick = step.filter(function (x) { return x.short; })[0] || step.filter(function (x) { return x.rep; })[0] || step[0];
      var name = step.length > 1 ? step.map(function (x) { return x.node.name; }).join('·') : pick.node.name;
      var st = step.length > 1
        ? step.map(function (x) { return x.node.name + ' ' + (x.state ? WORD[x.state] : '발표 전'); }).join(', ')
        : (pick.state ? WORD[pick.state] : '아직 발표 전');
      var say = pick.rep && pick.rep.say ? ' — ' + esc(pick.rep.name) + ' “' + esc(pick.rep.say) + '”' : '';
      return '<li><span class="cr-k">' + label + '</span><span>' + (step.length > 1 ? '' : '<b>' + esc(name) + '</b> ') + esc(st) + (pick.short ? ' · <b>병목</b>' : '') + say + '</span></li>';
    }
    var peers = focusState.rows.filter(function (r) { return r.t !== t; }).map(function (r) {
      return '<button type="button" class="cr-co" data-pick="' + esc(r.t) + '">' + dot(r.state) + esc(r.name) + '</button>';
    }).join('');

    el.innerHTML = '<div class="cr-root cr-mini">' +
      (opts.title === false ? '' : '<h3 class="cr-title">' + esc(sm.line) + '</h3>') +
      '<p class="cr-place">' + esc(placeLine) + '</p>' +
      '<div class="cr-band" style="margin-top:18px">' + items.join('') + '</div>' +
      '<ul class="cr-ctx">' + ctx(fi - 1, '수요 쪽') + ctx(fi + 1, '공급 쪽') + '</ul>' +
      (peers ? '<div class="cr-peers">같은 마디' + peers + '</div>' : '') +
      '</div>';
    el.querySelectorAll('[data-pick]').forEach(function (b) {
      b.addEventListener('click', function () { if (opts.onPick) opts.onPick(b.getAttribute('data-pick')); });
    });
    return { line: sm.line, place: placeLine, chain: chain.id, node: place.node.id, state: focusState.state };
  }

  // ---------- 관계도 (노출도) ----------
  function graph(el, links, signals, opts) {
    opts = opts || {}; injectCSS();
    var get = sigReader(signals), c = key(opts.center), C = get(c);
    if (el._crRO) { el._crRO.disconnect(); el._crRO = null; }
    // 같은 회사·같은 관계는 가장 확실한 것 하나만
    var seen = {};
    (links || []).forEach(function (l) {
      var t = key(l.ticker || l.t); if (!t || t === c) return;
      var rel = REL[l.rel] ? l.rel : 'partner', k = t + '|' + rel;
      var conf = CONF[l.conf] ? l.conf : 'guess';
      if (!seen[k] || CONF_RANK[conf] > CONF_RANK[seen[k].conf]) seen[k] = { t: t, rel: rel, conf: conf, line: l.line || '', s: get(t) };
    });
    var all = Object.keys(seen).map(function (k) { return seen[k]; });
    var by = function (rel) {
      return all.filter(function (x) { return x.rel === rel; }).sort(function (a, b) {
        return (CONF_RANK[b.conf] - CONF_RANK[a.conf]) || ((b.s.state ? 1 : 0) - (a.s.state ? 1 : 0)) || a.s.name.localeCompare(b.s.name, 'ko');
      });
    };
    var sup = by('supplier'), cus = by('customer'), par = by('partner'), com = by('competitor');

    var cn = C.name;
    var n = sup.length + cus.length;
    var line, sub;
    if (!all.length) { line = josa(cn, '과', '와') + ' 이어진 회사가 아직 확인되지 않았다'; sub = ''; }
    else {
      line = n ? josa(cn, '이', '가') + ' 흔들리면 직접 영향받는 회사 ' + n + '곳' : josa(cn, '과', '와') + ' 함께 일하는 회사 ' + par.length + '곳';
      var parts = [];
      if (sup.length) {
        var sd = sup.filter(function (x) { return x.s.state === 'down'; }).length;
        parts.push(cn + '에 파는 공급사 ' + sup.length + '곳(공시로 확인 ' + sup.filter(function (x) { return x.conf === 'confirmed'; }).length + ')' + (sd ? ' — 그중 둔화 ' + sd + '곳' : ''));
      }
      if (cus.length) {
        var cnt = { up: 0, flat: 0, down: 0, none: 0 };
        cus.forEach(function (x) { cnt[x.s.state || 'none']++; });
        var ss = ['up', 'flat', 'down'].filter(function (k) { return cnt[k]; }).map(function (k) { return WORD[k] + ' ' + cnt[k]; });
        if (cnt.none) ss.push('미발표 ' + cnt.none);
        parts.push(cn + '에서 사는 고객 ' + cus.length + '곳 — 고객 신호: ' + ss.join(' · '));
      }
      if (par.length) parts.push('협력 ' + par.length + '곳');
      sub = parts.join(' / ');
    }

    var MAX = opts.max || 8;
    function draw() {
      var W = Math.max(300, el.clientWidth || 600);
      var wide = W >= 560;
      var svg = wide ? layoutWide(W) : layoutNarrow(W);
      var details = all.length ? '<details class="cr-details"><summary>연결 근거 보기 (' + all.length + '개)</summary><ul>' +
        ['supplier', 'customer', 'partner', 'competitor'].map(function (rel) {
          return all.filter(function (x) { return x.rel === rel; }).map(function (x) {
            return '<li>' + dot(x.s.state) + ' <b>' + esc(x.s.name) + '</b> <span class="cr-mut">' + REL[rel] + ' · ' + CONF[x.conf] +
              (x.s.state ? ' · 이번 분기 ' + WORD[x.s.state] : ' · 미발표') + '</span>' + (x.line ? '<br>' + esc(x.line) : '') + '</li>';
          }).join('');
        }).join('') + '</ul></details>' : '';
      el.innerHTML = '<div class="cr-root cr-graph">' +
        '<h3 class="cr-title">' + esc(line) + '</h3>' + (sub ? '<p class="cr-q">' + esc(sub) + '</p>' : '') +
        (all.length ? '<div class="cr-legend"><span><span class="cr-ls" style="border-top-width:3.5px"></span>공시로 확인</span>' +
          '<span><span class="cr-ls" style="border-top-width:1.6px"></span>콜에서 말로만</span>' +
          '<span><span class="cr-ls" style="border-top-width:1.6px;border-top-style:dashed"></span>추정</span>' +
          '<span style="color:#1d1d1f">색 = 상대 회사 이번 분기:</span>' + legendStates() + '</div>' : '') +
        svg +
        (com.length ? '<p class="cr-q" style="margin-top:8px">경쟁: ' + com.map(function (x) { return esc(x.s.name); }).join(', ') + '</p>' : '') +
        (all.length ? '<p class="cr-q" style="margin:4px 0 0">회사를 누르면 그 회사 화면으로 갑니다.</p>' : '') +
        details + '</div>';
      el.querySelectorAll('.cr-gnode[data-pick]').forEach(function (g) {
        var go = function () { if (opts.onPick) opts.onPick(g.getAttribute('data-pick')); };
        g.addEventListener('click', go);
        g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
      });
      el._crW = W;
    }

    function nodeSVG(x, cx, cy, w, h) {
      var s = x.s, fs = s.name.length > 8 ? 11 : s.name.length > 6 ? 11.5 : 12.5;
      var dc = s.state ? COL[s.state] : '#fff', ds = s.state ? COL[s.state] : COL.none;
      return '<g class="cr-gnode" data-pick="' + esc(x.t) + '" role="button" tabindex="0" aria-label="' + esc(s.name + ', ' + REL[x.rel] + ', ' + CONF[x.conf] + ', ' + (s.state ? WORD[s.state] : '미발표')) + '">' +
        '<title>' + esc(s.name + ' · ' + REL[x.rel] + ' · ' + CONF[x.conf] + (x.line ? '\n' + x.line : '')) + '</title>' +
        '<rect x="' + (cx - w / 2) + '" y="' + (cy - h / 2) + '" width="' + w + '" height="' + h + '" rx="8"/>' +
        '<circle cx="' + (cx - w / 2 + 12) + '" cy="' + cy + '" r="5" fill="' + dc + '" stroke="' + ds + '" stroke-width="1.5"/>' +
        '<text x="' + (cx - w / 2 + 23) + '" y="' + (cy + 4.5) + '" style="font-size:' + fs + 'px">' + esc(s.name) + '</text></g>';
    }
    function centerSVG(cx, cy, w, h) {
      var st = C.state, info = (st ? WORD[st] : '미발표') + (C.value ? ' · ' + C.value : '') + (C.short ? ' · 병목' : '');
      return '<g class="cr-gnode cr-gcenter" aria-label="' + esc(cn) + '">' +
        '<rect x="' + (cx - w / 2) + '" y="' + (cy - h / 2) + '" width="' + w + '" height="' + h + '" rx="12"/>' +
        '<text class="cr-gt" x="' + cx + '" y="' + (cy - 2) + '" text-anchor="middle">' + esc(cn) + '</text>' +
        '<text class="cr-gs" x="' + cx + '" y="' + (cy + 15) + '" text-anchor="middle" style="fill:' + (st ? COL[st] : COL.sub) + '">' + esc(info) + '</text></g>';
    }
    function edge(x1, y1, x2, y2, x, vertical) {
      var col = x.s.state ? COL[x.s.state] : COL.none;
      var w = x.conf === 'confirmed' ? 3.5 : 1.6, dash = x.conf === 'guess' ? ' stroke-dasharray="5 4"' : '';
      var d;
      if (vertical) { var my = (y1 + y2) / 2; d = 'M' + x1 + ' ' + y1 + ' C' + x1 + ' ' + my + ' ' + x2 + ' ' + my + ' ' + x2 + ' ' + y2; }
      else { var mx = (x1 + x2) / 2; d = 'M' + x1 + ' ' + y1 + ' C' + mx + ' ' + y1 + ' ' + mx + ' ' + y2 + ' ' + x2 + ' ' + y2; }
      return '<path d="' + d + '" fill="none" stroke="' + col + '" stroke-width="' + w + '"' + dash + ' stroke-linecap="round" opacity=".9"/>';
    }
    function cap(arr) { return arr.length > MAX ? arr.slice(0, MAX - 1) : arr; }
    function moreN(arr) { return arr.length > MAX ? arr.length - (MAX - 1) : 0; }

    function layoutWide(W) {
      var nw = Math.min(150, Math.round(W * 0.24)), nh = 30, gap = 10, cw = Math.min(190, Math.round(W * 0.28)), ch = 54;
      var L = cap(sup), R = cap(cus), P = par.slice(0, Math.max(1, Math.min(6, Math.floor((W - 60) / (nw + 12)))));
      var lm = moreN(sup), rm = moreN(cus);
      var rows = Math.max(L.length + (lm ? 1 : 0), R.length + (rm ? 1 : 0), 1);
      var top = 26, colH = rows * (nh + gap) - gap;
      var cy = top + Math.max(colH, ch) / 2;
      var lx = nw / 2 + 2, rx = W - nw / 2 - 2, cx = W / 2;
      var pr = P.length ? 1 : 0;
      var py0 = top + Math.max(colH, ch) + 46;
      var H = py0 + (pr ? pr * (nh + gap) + 4 : -30);
      var out = [], nodes = [];
      var ys = function (k, len) { var h = len * (nh + gap) - gap; return cy - h / 2 + k * (nh + gap) + nh / 2; };
      if (L.length) out.push('<text class="cr-glab" x="2" y="14">공급사 — ' + esc(cn) + '에 판다</text>');
      if (R.length) out.push('<text class="cr-glab" x="' + (W - 2) + '" y="14" text-anchor="end">고객 — ' + esc(cn) + '에서 산다</text>');
      var lLen = L.length + (lm ? 1 : 0), rLen = R.length + (rm ? 1 : 0);
      L.forEach(function (x, k) { var y = ys(k, lLen); out.push(edge(lx + nw / 2, y, cx - cw / 2, cy, x)); nodes.push(nodeSVG(x, lx, y, nw, nh)); });
      R.forEach(function (x, k) { var y = ys(k, rLen); out.push(edge(cx + cw / 2, cy, rx - nw / 2, y, x)); nodes.push(nodeSVG(x, rx, y, nw, nh)); });
      if (lm) nodes.push('<text class="cr-glab" x="' + lx + '" y="' + (ys(L.length, lLen) + 4) + '" text-anchor="middle">외 ' + lm + '곳 (근거 보기)</text>');
      if (rm) nodes.push('<text class="cr-glab" x="' + rx + '" y="' + (ys(R.length, rLen) + 4) + '" text-anchor="middle">외 ' + rm + '곳 (근거 보기)</text>');
      if (P.length) {
        var x0 = cx - (P.length - 1) / 2 * (nw + 12) - nw / 2;
        out.push('<text class="cr-glab" x="' + (x0 - 8) + '" y="' + (py0 + nh / 2 + 4) + '" text-anchor="end">협력' + (par.length > P.length ? ' 외 ' + (par.length - P.length) : '') + '</text>');
        P.forEach(function (x, k) {
          var px = cx + (k - (P.length - 1) / 2) * (nw + 12), py = py0 + nh / 2;
          out.push(edge(cx, cy + ch / 2, px, py - nh / 2, x, true)); nodes.push(nodeSVG(x, px, py, nw, nh));
        });
      }
      nodes.push(centerSVG(cx, cy, cw, ch));
      return '<svg viewBox="0 0 ' + W + ' ' + Math.max(H, cy + ch / 2 + 6) + '" role="img" aria-label="' + esc(line) + '">' + out.join('') + nodes.join('') + '</svg>';
    }

    function layoutNarrow(W) {
      var cols = W >= 420 ? 3 : 2, gx = 8, nw = Math.floor((W - (cols - 1) * gx) / cols), nh = 30, gy = 8;
      var cw = Math.min(220, W - 40), ch = 52;
      var y = 0, out = [], nodes = [], cx = W / 2;
      function grid(arr, label, more) {
        if (!arr.length) return null;
        out.push('<text class="cr-glab" x="0" y="' + (y + 12) + '">' + esc(label) + (more ? ' (외 ' + more + '곳)' : '') + '</text>');
        y += 20;
        var pos = arr.map(function (x, k) {
          var r = Math.floor(k / cols), inRow = Math.min(cols, arr.length - r * cols), j = k % cols;
          var px = cx + (j - (inRow - 1) / 2) * (nw + gx), py = y + r * (nh + gy) + nh / 2;
          return { x: x, px: px, py: py };
        });
        y += Math.ceil(arr.length / cols) * (nh + gy) - gy;
        return pos;
      }
      var S = grid(cap(sup), '공급사 — ' + cn + '에 판다', moreN(sup));
      y += S ? 34 : 0;
      var cy = y + ch / 2; y += ch + 34;
      var Cc = grid(cap(cus), '고객 — ' + cn + '에서 산다', moreN(cus));
      if (Cc) y += 26;
      var Pp = grid(par.slice(0, 6), '협력 (선 없이)', par.length > 6 ? par.length - 6 : 0);
      (S || []).forEach(function (p) { out.push(edge(p.px, p.py + nh / 2, cx, cy - ch / 2, p.x, true)); nodes.push(nodeSVG(p.x, p.px, p.py, nw, nh)); });
      (Cc || []).forEach(function (p) { out.push(edge(cx, cy + ch / 2, p.px, p.py - nh / 2, p.x, true)); nodes.push(nodeSVG(p.x, p.px, p.py, nw, nh)); });
      (Pp || []).forEach(function (p) { nodes.push(nodeSVG(p.x, p.px, p.py, nw, nh)); }); // 휴대폰: 협력은 선 없이(고객 선과 엉키지 않게)
      nodes.push(centerSVG(cx, cy, cw, ch));
      return '<svg viewBox="0 0 ' + W + ' ' + (y + 4) + '" role="img" aria-label="' + esc(line) + '">' + out.join('') + nodes.join('') + '</svg>';
    }

    draw();
    if (typeof ResizeObserver !== 'undefined') {
      var tm = null;
      el._crRO = new ResizeObserver(function () {
        clearTimeout(tm);
        tm = setTimeout(function () { if (Math.abs((el.clientWidth || 0) - (el._crW || 0)) > 4) draw(); }, 80);
      });
      el._crRO.observe(el);
    }
    return { line: line, sub: sub, counts: { supplier: sup.length, customer: cus.length, partner: par.length, competitor: com.length } };
  }

  root.ChainRadar = {
    version: '2026-12-08',
    use: use,
    thread: function (el, chains, signals, opts) { el._crOpts = opts || {}; return thread(el, chains, signals, opts); },
    mini: mini,
    graph: graph,
    summarize: function (chain, signals, nodeTemp) {
      var c = typeof chain === 'string' ? DEFS.chains.filter(function (x) { return x.id === chain; })[0] : chain;
      var r = summarize(c, signals, nodeTemp);
      return { line: r.line, reach: r.reach.map(function (x) { return x.id; }), bottleneck: r.bottleneck.map(function (x) { return x.id; }), slow: r.slow.map(function (x) { return x.id; }) };
    },
    // 마디 하나의 상태(산업 온도 칸과 실 띠 색을 같은 규칙으로 맞출 때). key = 'ai_infra/chip'
    nodeStateOf: function (key2, signals, nodeTemp) {
      var p = String(key2 || '').split('/'), c = DEFS.chains.filter(function (x) { return x.id === p[0]; })[0];
      if (!c) return null;
      for (var i = 0; i < c.steps.length; i++) for (var j = 0; j < c.steps[i].nodes.length; j++) {
        var nd = c.steps[i].nodes[j];
        if (nd.id !== p[1]) continue;
        var x = nodeState(c, nd, sigReader(signals), nodeTemp || tempOf(signals));
        return { state: x.state, word: x.state ? WORD[x.state] : '아직 발표 전', n: x.n, total: x.total, short: x.short };
      }
      return null;
    },
    placeOf: function (ticker) { var p = findPlace(DEFS.chains, key(ticker)); return p ? p.chain.id + '/' + p.node.id : null; },
    _josa: josa
  };
})(typeof window !== 'undefined' ? window : this);
