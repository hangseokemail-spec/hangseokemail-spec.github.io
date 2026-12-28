# 바탕화면에 'AI 작업 검토'를 만든다. 평소 쓰는 VS Code의 설정과 확장은 건드리지 않고, 자리는 모두 %USERPROFILE%\seoks-review 아래다.
#   powershell -ExecutionPolicy Bypass -File setup.ps1
# 없애려면 바탕화면 아이콘과 %USERPROFILE%\seoks-review 폴더를 지우면 된다.
param([switch]$NoIcon)   # 바탕화면 아이콘 없이 깔기만(디자인팀 검수 전 확인용)
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:USERPROFILE 'seoks-review'
$bin = Join-Path $base 'bin'
$user = Join-Path $base 'app\User'
New-Item -ItemType Directory -Force $bin, $user, (Join-Path $base 'ext') | Out-Null
foreach ($f in 'open.sh', 'update.sh', 'node.sh', 'shots.js', 'repos.tsv', 'apps.tsv', 'notes.tsv') {
  $t = [IO.File]::ReadAllText((Join-Path $PSScriptRoot $f)) -replace "`r`n", "`n"
  [IO.File]::WriteAllText((Join-Path $bin $f), $t, (New-Object Text.UTF8Encoding $false))
}
Copy-Item -Force (Join-Path $PSScriptRoot 'settings.json') (Join-Path $user 'settings.json')

$code = @("$env:LOCALAPPDATA\Programs\Microsoft VS Code", "$env:ProgramFiles\Microsoft VS Code") | Where-Object { Test-Path "$_\Code.exe" } | Select-Object -First 1
if (-not $code) { throw 'VS Code가 없습니다. winget install Microsoft.VisualStudioCode 로 깐 뒤 다시 돌립니다.' }
$bash = @("$env:ProgramFiles\Git\bin\bash.exe", "$env:LOCALAPPDATA\Programs\Git\bin\bash.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $bash) { throw 'Git이 없습니다. winget install Git.Git 으로 깐 뒤 다시 돌립니다.' }
# 메뉴를 한국어로(마이크로소프트가 만든 무료 언어 팩, 이 창에만)
& "$code\bin\code.cmd" --user-data-dir (Join-Path $base 'app') --extensions-dir (Join-Path $base 'ext') --install-extension MS-CEINTL.vscode-language-pack-ko
# 바뀐 파일 목록과 안내 글이 먼저 뜨게 하는 작은 확장(start 폴더, 이 창에만)
Add-Type -AssemblyName System.IO.Compression.FileSystem
$vsix = Join-Path $base 'review-start.vsix'
if (Test-Path $vsix) { Remove-Item $vsix }
[IO.Compression.ZipFile]::CreateFromDirectory((Join-Path $PSScriptRoot 'start'), $vsix)
& "$code\bin\code.cmd" --user-data-dir (Join-Path $base 'app') --extensions-dir (Join-Path $base 'ext') --install-extension $vsix --force

if ($NoIcon) { Write-Output '아이콘 없이 깔았습니다.'; exit }
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'AI 작업 검토.lnk'))
$lnk.TargetPath = $bash
$lnk.Arguments = '"' + (Join-Path $bin 'open.sh') + '"'
$lnk.WorkingDirectory = $base
$lnk.IconLocation = "$code\Code.exe,0"
$lnk.WindowStyle = 7
$lnk.Description = 'AI가 바꾼 파일을 전과 후로 나란히 보기'
$lnk.Save()
Write-Output "만들었습니다: $($lnk.FullName)"
