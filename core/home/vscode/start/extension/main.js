// 창이 열리면 왼쪽은 바뀐 파일 목록, 오른쪽은 '바뀐 것 보기' 글로 시작한다. 설정만으로는 안 돼서 둔 작은 확장이고 하는 일은 이것뿐이다.
const vscode = require('vscode');

exports.activate = async () => {
  const f = (vscode.workspace.workspaceFolders || [])[0];
  if (!f) return;
  await vscode.commands.executeCommand('workbench.action.closeAllEditors');
  await vscode.commands.executeCommand('vscode.openWith', vscode.Uri.joinPath(f.uri, '바뀐 것 보기.md'), 'vscode.markdown.preview.editor');
  await vscode.commands.executeCommand('workbench.view.scm');
};
