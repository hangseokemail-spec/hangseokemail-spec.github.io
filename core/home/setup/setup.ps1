# 2순위 PC 일꾼 설치 — PowerShell에 한 줄: irm https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/home/setup/setup.ps1 | iex
# 하는 일: 깃·파이썬·노드가 없으면 winget으로 깔기 → 허브 사본 → GPT(codex) 명령줄 → 로그인 두 번(깃허브·ChatGPT) → 로그온 때 자동 시작. 관리자 권한 안 씀.
# 지우기: 시작프로그램의 SeoksHomeWorker.vbs 와 사용자 폴더의 seoks-hq 폴더를 지우면 끝.
$ErrorActionPreference = 'Stop'
$B = Join-Path $env:USERPROFILE 'seoks-hq'; $H = Join-Path $B 'hub'
function Say($t) { Write-Host "`n>> $t" -ForegroundColor Cyan }
function Fresh { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ';' + (Join-Path $env:APPDATA 'npm') }
function Need($cmd, $id, $name) {
  if (Get-Command $cmd -ErrorAction SilentlyContinue) { return }
  Say "$name 설치"; winget install --id $id -e --scope user --accept-source-agreements --accept-package-agreements --silent
  Fresh
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { winget install --id $id -e --accept-source-agreements --accept-package-agreements --silent; Fresh }
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { throw "$name 설치가 안 됐습니다. 이 창을 닫고 새 창에서 같은 줄을 한 번 더 붙여 넣어 주세요." }
}
function Py { if (Get-Command py -ErrorAction SilentlyContinue) { $p = (& py -3 -c "import sys;print(sys.executable)" 2>$null); if ($p) { return $p } }
  foreach ($c in (Get-Command python -All -ErrorAction SilentlyContinue)) { if ($c.Source -notmatch 'WindowsApps') { return $c.Source } } }

New-Item -ItemType Directory -Force $B | Out-Null
Need 'git' 'Git.Git' '깃'
Need 'node' 'OpenJS.NodeJS.LTS' '노드'
if (-not (Py)) { Say '파이썬 설치'; winget install --id Python.Python.3.13 -e --scope user --accept-source-agreements --accept-package-agreements --silent; Fresh }
$P = Py; if (-not $P) { throw '파이썬을 찾지 못했습니다. 이 창을 닫고 새 창에서 같은 줄을 한 번 더 붙여 넣어 주세요.' }

if (-not (Test-Path (Join-Path $H '.git'))) { Say '허브 사본 받기(1~3분)'; git clone -q --depth 200 --branch main https://github.com/hangseokemail-spec/hangseokemail-spec.github.io.git $H; if ($LASTEXITCODE) { throw '허브를 받지 못했습니다.' } }
git -C $H config core.autocrlf false; git -C $H config user.name hangseokemail-spec; git -C $H config user.email hangseokemail-spec@users.noreply.github.com
git -C $H fetch -q origin main; git -C $H reset -q --hard origin/main

Say '로그인 1/2 — 깃허브 창이 뜨면 로그인해 주세요(계정 hangseokemail-spec)'
git -C $H push --dry-run origin HEAD:main; if ($LASTEXITCODE) { throw '깃허브 로그인이 안 됐습니다. 같은 줄을 한 번 더 붙여 넣으면 이어서 합니다.' }

if (-not (Get-Command codex -ErrorAction SilentlyContinue)) { Say 'GPT 명령줄(codex) 설치'; npm.cmd install -g '@openai/codex' --silent; Fresh }
if (-not (Test-Path (Join-Path $env:USERPROFILE '.codex\auth.json'))) { Say '로그인 2/2 — ChatGPT 창이 뜨면 로그인해 주세요'; codex.cmd login }

if (-not (Test-Path (Join-Path $B 'venv\Scripts\python.exe'))) { Say '파이썬 방 만들기'; & $P -m venv (Join-Path $B 'venv') }
Copy-Item (Join-Path $H 'core\home\setup\launch.py') (Join-Path $B 'launch.py') -Force
$vbs = Join-Path ([Environment]::GetFolderPath('Startup')) 'SeoksHomeWorker.vbs'
$line = 'CreateObject("WScript.Shell").Run """' + (Join-Path $B 'venv\Scripts\pythonw.exe') + '"" ""' + (Join-Path $B 'launch.py') + '""", 0, False'
Set-Content -Path $vbs -Value $line -Encoding Unicode
& wscript.exe $vbs
Say '켜는 중 — 1분만 기다려 주세요'; Start-Sleep 60
$S = Join-Path $B 'status.json'
if (Test-Path $S) { Say '다 됐습니다. 지금 상태:'; Get-Content $S -Encoding UTF8 } else { Say '아직 상태 파일이 없습니다. 아래 기록을 대화에 붙여 주세요.'; Get-Content (Join-Path $B 'log.txt') -Tail 15 -Encoding UTF8 }
