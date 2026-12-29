# 피클 앱의 「나의 피클」 화면에 보이는 '하루 사용량 %' 하나만 한 번 재어 상황실로 보내고 끝난다. (Windows PowerShell 5.1, UTF-8 BOM)
# 앱을 켜지 않고, 쓰고 계시면 건너뛴다. 대화 칸(chat_)에는 들어가지 않는다. 앱의 자료 폴더, 토큰, 네트워크는 보지 않는다.
# 숫자가 또렷하지 않으면 보내지 않는다(0으로 적지 않음). 마지막 줄에 결과 한 줄만 낸다. 종료 코드: 보냄 0, 실패 1, 건너뜀 3.
# 50분마다 돌리는 것은 core/home/worker.py의 pickle(). 끄려면 core/home/config.json의 "pickle"을 false로.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false } catch {}
$TO = 'https://seoks.app/api/workroom/scan'
$MINE = '나의 피클'; $BACK = '기본 채팅'; $TITLE = '일일 사용량 한도'
$REST = 60   # 마지막 입력 뒤 이만큼(초) 지나야 움직인다

function Get-Idle { $l = New-Object PickleEye+LASTINPUT; $l.size = 8; [void][PickleEye]::GetLastInputInfo([ref]$l); ([uint32]([PickleEye]::GetTickCount() - $l.time -band 0xFFFFFFFFL)) / 1000 }

# 화면을 위에서부터 훑되 chat_ 칸은 이름도 읽지 않고 그 아래로도 내려가지 않는다.
function Get-Parts($root) {
  $found = New-Object Collections.ArrayList
  $todo = New-Object Collections.Queue
  $todo.Enqueue($root)
  while ($todo.Count) {
    foreach ($e in $todo.Dequeue().FindAll('Children', [Windows.Automation.Condition]::TrueCondition)) {
      try {
        if ($e.Current.ClassName -like 'chat_*') { continue }
        $kind = $e.Current.ControlType.ProgrammaticName
        if ($kind -eq 'ControlType.Text' -or $kind -eq 'ControlType.Button') { [void]$found.Add([pscustomobject]@{ el = $e; kind = $kind; name = $e.Current.Name }) }
        elseif ($kind -eq 'ControlType.Edit') { [void]$found.Add([pscustomobject]@{ el = $e; kind = $kind; name = '' }) }
        $todo.Enqueue($e)
      } catch [Windows.Automation.ElementNotAvailableException] {}
    }
  }
  , $found
}
function Test-Mine($parts) { @($parts | Where-Object { $_.kind -eq 'ControlType.Text' -and $_.name -eq $TITLE }).Count -gt 0 }
function Push-Button($parts, $name) {
  $b = @($parts | Where-Object { $_.kind -eq 'ControlType.Button' -and $_.name -eq $name })
  if ($b.Count -ne 1) { throw "'$name' 단추를 하나로 못 찾음" }
  $b[0].el.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
# 보내지 않은 글이 입력칸에 남아 있는지만 본다(한 글자까지만 보고 내용은 남기지 않음).
function Test-Draft($parts) {
  foreach ($p in @($parts | Where-Object { $_.kind -eq 'ControlType.Edit' })) {
    $t = $null
    if ($p.el.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern, [ref]$t) -and $t.DocumentRange.GetText(1).Trim()) { return $true }
  }
  $false
}

$say = '실패: 알 수 없음'; $code = 1; $win = $null; $moved = $false; $front = [IntPtr]::Zero
$clock = [Diagnostics.Stopwatch]::StartNew()
try {
  Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
  Add-Type @'
using System; using System.Runtime.InteropServices;
public class PickleEye {
  public struct LASTINPUT { public uint size; public uint time; }
  [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LASTINPUT l);
  [DllImport("kernel32.dll")] public static extern uint GetTickCount();
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
'@
  $h = [IntPtr]::Zero
  foreach ($p in @(Get-Process PickleWindows -ErrorAction SilentlyContinue)) { if ($p.MainWindowHandle -ne [IntPtr]::Zero) { $h = $p.MainWindowHandle } }
  $front = [PickleEye]::GetForegroundWindow()
  if ($h -eq [IntPtr]::Zero) { $say = '건너뜀: 꺼짐'; $code = 3 }
  elseif ((Get-Idle) -lt $REST -or $front -eq $h) { $say = '건너뜀: 쓰는 중'; $code = 3 }
  else {
    $win = [Windows.Automation.AutomationElement]::FromHandle($h)
    $parts = Get-Parts $win
    $was = Test-Mine $parts
    if (-not $was -and (Test-Draft $parts)) { $say = '건너뜀: 쓰는 중'; $code = 3 }
    else {
      if (-not $was) {
        $moved = $true
        Push-Button $parts $MINE
        $wait = [Diagnostics.Stopwatch]::StartNew()
        do { Start-Sleep -Milliseconds 250; $parts = Get-Parts $win } while (-not (Test-Mine $parts) -and $wait.Elapsed.TotalSeconds -lt 5)
      }
      if (-not (Test-Mine $parts)) { throw '사용량 화면이 안 열림' }
      $hit = @($parts | Where-Object { $_.kind -eq 'ControlType.Text' -and $_.name -match '^\d{1,3}% 사용$' })
      if ($hit.Count -ne 1) { throw '숫자를 하나로 못 읽음' }
      $used = [int]($hit[0].name -replace '%.*$')
      if ($used -gt 100) { throw '숫자가 100을 넘음' }
      $now = [DateTimeOffset]::UtcNow.ToOffset([TimeSpan]::FromHours(9))
      $reset = New-Object DateTimeOffset $now.Year, $now.Month, $now.Day, 4, 0, 0, $now.Offset
      if ($reset -le $now) { $reset = $reset.AddDays(1) }
      $iso = 'yyyy-MM-ddTHH:mm:sszzz'; $inv = [Globalization.CultureInfo]::InvariantCulture
      $body = @{ device = 'self-pickle'; seen = @{ id = 'pickle'; at = $now.ToString($iso, $inv); windows = @(@{ name = '하루'; left_pct = 100 - $used; reset = $reset.ToString($iso, $inv) }) } } | ConvertTo-Json -Depth 6 -Compress
      [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
      [void](Invoke-WebRequest $TO -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($body)) -UseBasicParsing -TimeoutSec 15)
      $say = "보냄: $used% 사용"; $code = 0
    }
  }
} catch { $say = '실패: ' + ($_.Exception.Message -replace '\s+', ' '); $code = 1 }
finally {
  if ($moved) {
    try { $parts = Get-Parts $win; if (Test-Mine $parts) { Push-Button $parts $BACK; Start-Sleep -Milliseconds 400 } }
    catch { $say = '실패: 대화 화면으로 못 돌아감'; $code = 1 }
    # 그사이 아무 입력이 없었는데 맨 앞 창이 피클로 바뀌었으면 원래 창으로 돌려놓는다. 직접 누르신 것이면 그대로 둔다.
    try { if ([PickleEye]::GetForegroundWindow() -eq $h -and (Get-Idle) -gt $clock.Elapsed.TotalSeconds) { [void][PickleEye]::SetForegroundWindow($front) } } catch {}
  }
}
Write-Output $say
exit $code
