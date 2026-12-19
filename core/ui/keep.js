/* 석스 공용 '이 기기 기억'(2026-12-19 석스님 "같은 기기일 경우 1년 동안 다시 묻지 마") — seoks.app Pages 함수 /api/keep 의 화면 쪽.
   localStorage에만 두던 잠금 열쇠를 서버가 내려 주는 HttpOnly 1년 쿠키에도 한 벌 둔다(사파리가 7일 넘게 안 연 사이트의 저장소를 지워도 남음).
   쓰는 법(어느 화면이든, 스크립트 줄 없이):
     const K = await seoksKeep();                     // 아래 한 줄 함수를 화면에 두거나 window.SeoksKeep 바로 사용
     K.set('앱', 값) · await K.get('앱') → 값|null · K.del('앱')
   한 줄 함수: const seoksKeep = async () => window.SeoksKeep || (await import('/core/ui/keep.js?v=1').catch(() => 0), window.SeoksKeep);
   - 실패(github.io 주소·오프라인·서버 비밀 없음)는 모두 조용히 null — 화면은 localStorage만으로 예전처럼 돈다.
   - 값은 1500자 안 문자열. 비밀번호를 바꾸면 되살린 값이 맞지 않으니 화면이 del() 하고 다시 묻는다. 규칙 core/skills/seoks-dev/SKILL.md 4-1절. */
(() => {
  if (window.SeoksKeep) return;
  const url = app => '/api/keep/' + encodeURIComponent(app);
  const ok = () => /^https:$/.test(location.protocol) && !/github\.io$/.test(location.hostname);
  const send = (app, init) => ok() ? fetch(url(app), { credentials: 'same-origin', cache: 'no-store', ...init }).catch(() => null) : Promise.resolve(null);
  window.SeoksKeep = {
    async get(app) {
      const r = await send(app, {});
      if (!r || !r.ok) return null;
      try { const j = await r.json(); return j && j.ok && typeof j.v === 'string' ? j.v : null; } catch (e) { return null; }
    },
    set(app, v) {
      if (typeof v !== 'string' || !v || v.length > 1500) return Promise.resolve(false);
      return send(app, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ v }) }).then(r => !!(r && r.ok));
    },
    del(app) { return send(app, { method: 'DELETE' }).then(r => !!(r && r.ok)); },
  };
})();
