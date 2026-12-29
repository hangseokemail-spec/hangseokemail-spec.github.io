# 상황실 감시기 설치(허브 사본이 없는 컴퓨터용). 관리자 권한과 로그인 없음.
# 하는 일: 사용자 폴더의 seoks-watch에 watch.py를 받고, 5분마다 떠 있는지 보는 예약 작업 SeoksWatch를 건다. 떠 있으면 아무 일도 안 한다.
# 지우기: Unregister-ScheduledTask SeoksWatch 한 뒤 seoks-watch 폴더를 지운다.
param([string]$Kind = '노트북')
$ErrorActionPreference = 'Stop'
$D = Join-Path $env:USERPROFILE 'seoks-watch'; New-Item -ItemType Directory -Force $D | Out-Null
$R = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/'
Invoke-WebRequest -UseBasicParsing ($R + 'workroom/watch.py') -OutFile (Join-Path $D 'watch.py')
Invoke-WebRequest -UseBasicParsing ($R + 'runner/ai_usage.py') -OutFile (Join-Path $D 'ai_usage.py')
$P = & py -3 -c "import sys;print(sys.executable)" 2>$null
if (-not $P) { $P = (Get-Command python -All | Where-Object { $_.Source -notmatch 'WindowsApps' } | Select-Object -First 1).Source }
if (-not $P) { throw '파이썬을 찾지 못했습니다' }
$W = Join-Path (Split-Path $P) 'pythonw.exe'
$A = New-ScheduledTaskAction -Execute $W -Argument ('"' + (Join-Path $D 'watch.py') + '" loop --alone --kind "' + $Kind + '"') -WorkingDirectory $D
$T = @((New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME), (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)))
$S = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
Register-ScheduledTask -TaskName 'SeoksWatch' -Action $A -Trigger $T -Settings $S -Description '상황실에 지금 도는 AI를 알림' -Force | Out-Null
Start-ScheduledTask -TaskName 'SeoksWatch'
Get-ScheduledTask -TaskName 'SeoksWatch' | Select-Object TaskName, State
