/* 석스 브리프 Brief 보유 잠금 칸 — 단골집(dangol/index.html openVault) 방식 그대로(S1 2-2, 계약 1·4절).
   암호문 core/brief/vault/<판>.json = {v:1,kdf:"PBKDF2-SHA256",iter:250000,salt,iv,ct}(base64). 열쇠는 이 기기 localStorage에 1년(12/19 석스님 "같은 기기면 1년 동안 다시 묻지 마").
   app.js가 brief.locked_seat가 있을 때만 부른다 — 없으면 아무것도 그리지 않는다(안내 문구 없음). 평문 모양을 모르면 표로 펼친다. */
(() => {
  const KEY = 'seoks-brief-lock-v1', YEAR = 365 * 864e5, APP = 'brief-lock';
  /* 12/19 사파리 7일 정리 막기: 열쇠를 서버 HttpOnly 1년 쿠키(/api/keep, 서버 비밀로 잠근 암호문)에도 한 벌 — localStorage가 비면 거기서 되살림(core/ui/keep.js) */
  const seoksKeep = async () => window.SeoksKeep || (await import('/core/ui/keep.js?v=1').catch(() => 0), window.SeoksKeep);
  const keep = { get() { try { const v = JSON.parse(localStorage.getItem(KEY) || sessionStorage.getItem(KEY) || 'null'); if (typeof v === 'string') return v; return v && Date.now() - v.at < YEAR ? v.p : null; } catch (e) { try { return sessionStorage.getItem(KEY); } catch (_) { return null; } } },
    set(p) { try { localStorage.setItem(KEY, JSON.stringify({p, at: Date.now()})); } catch (e) { try { sessionStorage.setItem(KEY, p); } catch (_) {} } seoksKeep().then(K => K && K.set(APP, p)); },
    del() { try { localStorage.removeItem(KEY); sessionStorage.removeItem(KEY); } catch (e) {} seoksKeep().then(K => K && K.del(APP)); } };
  const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  async function open(v, pass) {
    const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pass.normalize('NFC')), 'PBKDF2', false, ['deriveKey']);
    const key = await crypto.subtle.deriveKey({name: 'PBKDF2', salt: b64(v.salt), iterations: v.iter || 250000, hash: 'SHA-256'}, base, {name: 'AES-GCM', length: 256}, false, ['decrypt']);
    let pt; try { pt = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b64(v.iv)}, key, b64(v.ct)); } catch (e) { throw new Error('key'); }
    return JSON.parse(new TextDecoder().decode(pt));
  }
  const cell = x => x == null ? '–' : typeof x === 'number' ? fmt(x, Math.abs(x) < 100 && x % 1 ? 2 : 0) : esc(typeof x === 'object' ? JSON.stringify(x) : x);
  function table(rows) {
    if (!rows.length) return '';
    const cols = [...new Set(rows.flatMap(r => Object.keys(r)))];
    return `<table class="board num"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${cols.map(c => `<td>${cell(r[c])}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  function draw(p) {
    if (p.html_safe_text) return `<p>${esc(p.html_safe_text)}</p>`;
    const parts = [];
    if (p.line || p.text) parts.push(`<p data-g>${esc(p.line || p.text)}</p>`);
    Object.entries(p).forEach(([k, v]) => { if (Array.isArray(v) && v.length && typeof v[0] === 'object') parts.push(`<h3 class="lk-h">${esc(k)}</h3>${table(v)}`); else if (Array.isArray(v)) parts.push(`<ul class="bf-todo">${v.map(x => `<li>${esc(x)}</li>`).join('')}</ul>`); });
    return parts.join('') || table([p]);
  }
  function mount(box, v) {
    box.innerHTML = `<h2 class="sec">보유 <small>열쇠가 있어야 열린다</small></h2><div class="lk"><form class="ch-find lk-f" autocomplete="off"><label for="lk-p">열쇠</label><input id="lk-p" type="password" name="p" style="text-transform:none" autocomplete="current-password"><button type="submit">열기</button><span class="note lk-e" role="alert"></span></form><div class="lk-body"></div></div>`;
    const f = box.querySelector('form'), body = box.querySelector('.lk-body'), err = box.querySelector('.lk-e');
    const go = async pass => {
      try { const p = await open(v, pass); keep.set(pass); f.hidden = true; body.innerHTML = draw(p); gloss(body); }
      catch (e) { if (e.message === 'key') keep.del(); err.textContent = e.message === 'key' ? '열쇠가 맞지 않는다.' : '열지 못했다.'; }
    };
    f.onsubmit = ev => { ev.preventDefault(); err.textContent = ''; const p = f.p.value; if (p) go(p); };
    (async () => { let saved = keep.get(); if (!saved) { const K = await seoksKeep(); saved = K && await K.get(APP); } if (saved) go(saved); })();
  }
  window.BRIEF_LOCK = {mount};
})();
