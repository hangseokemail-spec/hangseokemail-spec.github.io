# Windows version of tried.py (Windows PowerShell 5.1, nothing to install). Keep this file ASCII only:
# 5.1 misreads UTF-8 without a BOM. All Korean text and patterns come from rules.json, made by "tried.py pack".
$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Emit($o) {
  $b = $utf8.GetBytes((ConvertTo-Json $o -Depth 6 -Compress))
  $s = [Console]::OpenStandardOutput(); $s.Write($b, 0, $b.Length); $s.Flush()
}
function Searched($path, $r) {
  # $true / $false / $null when the transcript cannot be read
  if (-not $path -or -not [IO.File]::Exists($path)) { return $null }
  $re = New-Object regex ('"name"\s*:\s*"[^"]*(' + $r.search_tool + ')|"command"\s*:\s*"(\\.|[^"\\])*(' + $r.search_cmd + ')')
  $fs = New-Object IO.FileStream($path, 'Open', 'Read', 'ReadWrite')
  $rd = New-Object IO.StreamReader($fs, $utf8)
  try {
    while ($null -ne ($ln = $rd.ReadLine())) {
      if ($ln.Contains('"tool_use"') -and $re.IsMatch($ln)) { return $true }
    }
  } finally { $rd.Close() }
  return $false
}
function Check($text, $searched, $r) {
  $t = [regex]::Replace($text, '(?s)```.*?```', ' ')
  $t = [regex]::Replace($t, '(?m)^\s*>.*$', ' ')
  $t = [regex]::Replace($t, $r.quotes, ' ')
  $t = [regex]::Replace($t, '\]\([^)]*\)', ']')
  $ss = @([regex]::Split($t, '(?<=[.?!])\s+|\n+') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
  for ($i = 0; $i -lt $ss.Count; $i++) {
    $s = $ss[$i]
    $hard = [regex]::IsMatch($s, $r.hard); $soft = [regex]::IsMatch($s, $r.soft)
    if ((-not $hard -and -not $soft) -or $s.EndsWith('?')) { continue }
    $near = $ss[([Math]::Max(0, $i - 2))..([Math]::Min($ss.Count - 1, $i + 2))] -join ' '
    $miss = @()
    if (-not [regex]::IsMatch($near, $r.next)) { $miss += $r.miss[0] }
    if ($hard -and -not $soft) {
      if (-not [regex]::IsMatch($near, $r.tried)) { $miss += $r.miss[1] }
      if ($searched -eq $false -and $null -ne $searched) { $miss += $r.miss[2] }
    }
    if ($miss.Count) { $r.row -f $s.Substring(0, [Math]::Min(90, $s.Length)), ($miss -join ', ') }
  }
}
try {
  $r = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'rules.json'), $utf8) | ConvertFrom-Json
  $h = (New-Object IO.StreamReader([Console]::OpenStandardInput(), $utf8)).ReadToEnd() | ConvertFrom-Json
  $ev = $h.hook_event_name
  if ($ev -eq 'Stop') {
    if ($h.stop_hook_active -or $env:CLAUDE_CODE_PROJECTS_SESSION) { exit 0 }
    $text = [string]$h.last_assistant_message
  } elseif ($ev -eq 'PreToolUse') {
    $text = @([string]$h.tool_input.text, [string]$h.tool_input.context, [string]$h.tool_input.see_more) -join "`n"
  } else { exit 0 }
  $id = [regex]::Replace([string]$h.session_id, '\W', ''); if (-not $id) { $id = 'x' }
  $sp = Join-Path ([IO.Path]::GetTempPath()) ('tried-' + $id.Substring(0, [Math]::Min(40, $id.Length)) + '.txt')
  $n = 0; if ([IO.File]::Exists($sp)) { [void][int]::TryParse([IO.File]::ReadAllText($sp), [ref]$n) }
  $bad = @(Check $text (Searched ([string]$h.transcript_path) $r) $r)
  $stop = $bad.Count -gt 0 -and $n -lt $r.limit
  $next = 0; if ($stop) { $next = $n + 1 }
  [IO.File]::WriteAllText($sp, [string]$next)
  if (-not $stop) { exit 0 }
  $msg = (@($r.head) + @($bad | Select-Object -First 4) + @($r.tail)) -join "`n"
  if ($ev -eq 'Stop') { Emit @{ decision = 'block'; reason = $msg } }
  else { Emit @{ hookSpecificOutput = @{ hookEventName = 'PreToolUse'; permissionDecision = 'deny'; permissionDecisionReason = $msg } } }
} catch {
  # a broken check must never hold back a report
  [Console]::Error.WriteLine('tried.ps1: ' + $_)
}
exit 0
