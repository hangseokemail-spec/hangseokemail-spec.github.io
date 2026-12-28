// 창이 열리면 바뀐 앱의 전후 그림과 달라진 점 한 문장을 먼저 보인다(page.html). 자료는 shots.sh가 만든 shots/ 폴더다.
// '바뀐 파일 보기'를 누르면 왼쪽에 바뀐 파일 목록이 열린다. 탭을 모두 닫으면 첫 화면으로 돌아온다.
const fs = require('fs');
const path = require('path');

const when = (s) => { const d = new Date(s * 1000 + 9 * 3600e3); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
const read = (f) => { try { return fs.readFileSync(f, 'utf8').trim(); } catch { return ''; } };

/** shots 폴더를 읽어 첫 화면에 넣을 자료로. link는 그림 파일을 화면에서 열 수 있는 주소로 바꾼다 */
function data(shots, link) {
  const pic = (f) => { const p = path.join(shots, f); try { return `${link(p)}?${Math.round(fs.statSync(p).mtimeMs)}`; } catch { return ''; } };
  const apps = read(path.join(shots, 'list.tsv')).split('\n').filter(Boolean).map((l) => {
    const [id, name, repo, at, open, say] = l.split('\t');
    const old = read(path.join(shots, `${id}.before.when`));
    // 이번 변경보다 먼저 찍은 그림은 '지금'이 아니다. 새로 찍기 전에는 그 그림을 '바뀌기 전'에 둔다
    const taken = +read(path.join(shots, `${id}.when`)) || 0, fresh = taken >= +at;
    return { id, name, repo, at: when(+at), open: !!open, say: say.split('\x1f'),
      before: open ? pic(fresh ? `${id}.before.png` : `${id}.png`) : '', beforeAt: fresh ? old && when(+old) : taken && when(taken), after: open && fresh ? pic(`${id}.png`) : '' };
  });
  return { since: `${when(+read(path.join(shots, '..', 'since')) || Date.now() / 1000)}부터`, apps };
}

function page(tpl, d, csp) {
  const nonce = Math.random().toString(36).slice(2) + Date.now().toString(36);
  return tpl.replace('{{csp}}', () => csp).replaceAll('{{nonce}}', nonce).replace('{{data}}', () => JSON.stringify(d).replace(/</g, '\\u003c'));
}

exports.data = data;
exports.page = page;
exports.activate = async (context) => {
  const vscode = require('vscode');
  const f = (vscode.workspace.workspaceFolders || [])[0];
  if (!f) return;
  const run = (...a) => vscode.commands.executeCommand(...a);
  const shots = path.join(path.dirname(f.uri.fsPath), 'shots');
  const tpl = fs.readFileSync(path.join(__dirname, 'page.html'), 'utf8');
  let panel = null;
  const draw = () => { if (panel) panel.webview.html = page(tpl, data(shots, (p) => panel.webview.asWebviewUri(vscode.Uri.file(p)).toString()), panel.webview.cspSource); };
  const first = () => {
    if (panel) return panel.reveal();
    panel = vscode.window.createWebviewPanel('review', '바뀐 화면', vscode.ViewColumn.One, { enableScripts: true, localResourceRoots: [vscode.Uri.file(shots)] });
    panel.onDidDispose(() => { panel = null; });
    panel.webview.onDidReceiveMessage((m) => { if (m && 'files' in m) run('workbench.view.scm'); });
    draw();
  };
  await run('workbench.action.closeAllEditors');
  await run('workbench.action.closeSidebar');
  first();
  // 그림은 창이 열린 뒤에 찍힌다. 다 찍히면 한 번 새로 그린다
  const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(vscode.Uri.file(shots), 'done'));
  w.onDidChange(draw); w.onDidCreate(draw);
  context.subscriptions.push(w, vscode.window.tabGroups.onDidChangeTabs(() => {
    if (vscode.window.tabGroups.all.every((g) => g.tabs.length === 0)) first();
  }));
};
