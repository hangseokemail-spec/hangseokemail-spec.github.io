// 창이 열리면 왼쪽은 바뀐 파일 목록, 오른쪽은 '바뀐 것 보기' 글로 시작한다. 탭을 모두 닫으면 안내 글을 다시 연다.
// 설정만으로는 안 돼서 둔 작은 확장이고 하는 일은 이것뿐이다.
const vscode = require('vscode');

exports.activate = async (context) => {
  const f = (vscode.workspace.workspaceFolders || [])[0];
  if (!f) return;
  const guide = () => vscode.commands.executeCommand('vscode.openWith', vscode.Uri.joinPath(f.uri, '바뀐 것 보기.md'), 'vscode.markdown.preview.editor');
  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
  await guide();
  await vscode.commands.executeCommand('workbench.view.scm');
  context.subscriptions.push(vscode.window.tabGroups.onDidChangeTabs(() => {
    if (vscode.window.tabGroups.all.every((g) => g.tabs.length === 0)) guide();
  }));
};
