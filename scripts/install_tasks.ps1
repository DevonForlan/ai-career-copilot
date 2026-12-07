# Registers ONE per-user scheduled task that runs scripts\daily_jobs.bat every day at 08:30.
# It only fetches public job postings, re-scores and backs up. It never posts, applies or sends anything.
# Run yourself:  powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1   (remove: -Uninstall)
param([switch]$Uninstall, [string]$At = "08:30")
$name = "AI Career Copilot - daily jobs"
if ($Uninstall) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; "removed"; exit 0 }
$root = Split-Path -Parent $PSScriptRoot
$action = New-ScheduledTaskAction -Execute "$root\scripts\daily_jobs.bat" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description "Fetch watchlist jobs, score, back up (no outbound actions)" -Force | Out-Null
"registered '$name' daily at $At (current user, runs only when logged on)"
