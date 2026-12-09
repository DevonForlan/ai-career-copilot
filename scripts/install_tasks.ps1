# Registers ONE per-user scheduled task: the daily background run (copilot.ops.runner) at 08:30.
# It runs with pythonw.exe, so NO console window opens. Steps: backup -> fetch public job postings -> re-score ->
# refresh topic ideas -> optional review drafts (settings ops.daily_drafts, default 0 = off) -> reminder summary.
# It never posts, applies, sends messages/InMail/email or buys anything. Logs: logs\daily-YYYY-MM-DD.jsonl
#   install:   powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1 [-At 08:30]
#   run now:   Start-ScheduledTask -TaskName "AI Career Copilot - daily"
#   remove:    powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1 -Uninstall
param([switch]$Uninstall, [string]$At = "08:30")
$name = "AI Career Copilot - daily"
$old = "AI Career Copilot - daily jobs"          # round-3 task name (ran a .bat that flashed a window)
if (Get-ScheduledTask -TaskName $old -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $old -Confirm:$false }
if ($Uninstall) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $name -Confirm:$false }
    "removed"; exit 0
}
$root = Split-Path -Parent $PSScriptRoot
$pyw = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pyw)) { throw "missing $pyw - run start.bat once first" }
$action = New-ScheduledTaskAction -Execute $pyw -Argument "-m copilot.cli daily" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew -Priority 7
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings `
    -Description "AI Career Copilot daily local run (no outbound actions). Logs in logs\daily-*.jsonl" -Force | Out-Null
"registered '$name' daily at $At (current user, runs only when logged on, no window)"
