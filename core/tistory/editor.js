// 티스토리 글쓰기 화면(/manage/newpost/)에 글 한 편을 넣는다. 크롬의 javascript 도구로 이 글을 통째로 돌린다. 12/29에 다섯 편을 이대로 올렸다.
// 1) 아래 BASE의 커밋과 날짜를 채워 돌린 뒤 __load(순위)를 부르고 10초 기다린다. 2) __st가 'done'이면 __put()을 부른다(그림 수, 글자 수, 제목을 돌려준다).
// 3) 분류 '오늘의 미국 주식', 첫 그림 '대표', 태그는 화면에서 누른다. 미리보기를 본 뒤 완료, 주소 칸을 짧게, 공개 발행.
// __fig의 내용을 그대로 돌려받으려 하면 도구가 막는다. 개수만 본다.
window.BASE = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/<커밋>/core/tistory/out/<날짜>/post/';
window.__load = async (n) => {
  window.__fig = []; window.__st = 'start';
  const nap = ms => new Promise(r => setTimeout(r, ms));
  try {
    while (!(window.tinymce && tinymce.get('editor-tistory') && tinymce.get('editor-tistory').initialized)) await nap(300);
    const ed = tinymce.get('editor-tistory');
    window.__p = await (await fetch(BASE + n + '.json')).json();
    for (const m of window.__p.html.matchAll(/\{\{(.+?)\|/g)) {
      ed.setContent('<p><br></p>');
      const b = await (await fetch(BASE + m[1])).blob(), dt = new DataTransfer();
      dt.items.add(new File([b], m[1], { type: b.type.startsWith('image/') ? b.type : 'image/jpeg' }));
      ed.focus();
      ed.getBody().dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
      let c = '';
      for (let i = 0; i < 40 && !c.includes('_Image|'); i++) { await nap(500); c = ed.getContent(); }
      if (!c.includes('_Image|')) throw m[1] + ' 올라가지 않음';
      window.__fig.push(c);
    }
    window.__st = 'done';
  } catch (e) { window.__st = 'err ' + e; }
};
window.__put = () => {
  const ed = tinymce.get('editor-tistory'); let i = 0;
  const h = window.__p.html.replace(/\{\{(.+?)\}\}/g, (m, s) => {
    const [f, c, a] = s.split('|'), g = window.__fig[i++], x = g.lastIndexOf('|{'), y = g.lastIndexOf('}_##]');
    return g.slice(0, x + 1) + JSON.stringify({ originWidth: 1720, originHeight: 1290, style: 'alignCenter', caption: c || '', alt: a || '' }) + g.slice(y + 1);
  });
  ed.undoManager.transact(() => ed.setContent(h)); ed.setDirty(true); ed.fire('input'); ed.fire('change'); ed.nodeChanged();
  const t = document.querySelector('#post-title-inp');
  Object.getOwnPropertyDescriptor(t.constructor.prototype, 'value').set.call(t, window.__p.title);
  t.dispatchEvent(new Event('input', { bubbles: true })); t.dispatchEvent(new Event('change', { bubbles: true }));
  return [i, ed.getBody().querySelectorAll('img').length, ed.getBody().innerText.length, t.value, window.__p.tags.join(',')].join(' / ');
};
'ok'
