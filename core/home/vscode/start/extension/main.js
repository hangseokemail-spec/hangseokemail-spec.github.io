// 창이 열리면 바뀐 앱의 전후 그림과 달라진 점 한 문장을 먼저 보인다(page.html). 자료는 shots.js가 만든 shots/ 폴더다.
// '바뀐 파일 보기'를 누르면 왼쪽에 바뀐 파일 목록이 열린다. 탭을 모두 닫으면 첫 화면으로 돌아온다.
const fs = require('fs');
const path = require('path');

const when = (s) => { const d = new Date(s * 1000 + 9 * 3600e3); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
const read = (f) => { try { return fs.readFileSync(f, 'utf8').trim(); } catch { return ''; } };

/** shots.js가 적은 자료에 그림 주소를 붙인다. link는 그림 파일을 화면에서 열 수 있는 주소로 바꾼다 */
function data(shots, link) {
  let D = { apps: [], done: false };
  try { D = JSON.parse(read(path.join(shots, 'data.json'))); } catch { /* 아직 한 번도 받지 못했다 */ }
  const pic = (a, side) => link(path.join(shots, `${a.shot.id}.${side}.png`));
  return { done: D.done, sinceText: D.since ? `${when(D.since)}부터` : '', apps: D.apps.map((a) => ({ ...a, when: when(a.at), ...(a.shot ? { before: pic(a, 'before'), after: pic(a, 'after') } : {}) })) };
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
  const w = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(vscode.Uri.file(shots), 'data.json'));
  w.onDidChange(draw); w.onDidCreate(draw);
  context.subscriptions.push(w, vscode.window.tabGroups.onDidChangeTabs(() => {
    if (vscode.window.tabGroups.all.every((g) => g.tabs.length === 0)) first();
  }));
};
