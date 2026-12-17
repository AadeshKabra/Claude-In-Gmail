<#
.SYNOPSIS
  Starts the local rephrase server (server/app.py) automatically, with no window,
  every time you log in to Windows. Uses Task Scheduler; no admin rights needed.

.EXAMPLE
  .\scripts\install-autostart.ps1              # install and start it now
  .\scripts\install-autostart.ps1 -Uninstall   # remove it and stop the server
#>
param([switch]$Uninstall)
$ErrorActionPreference = 'Stop'

$taskName = 'GmailRephraseServer'
$root     = Split-Path -Parent $PSScriptRoot
$app      = Join-Path $root 'server\app.py'

function Stop-RephraseServer {
    Get-NetTCPConnection -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}

if ($Uninstall) {
    if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
        Write-Host "Removed the '$taskName' task."
    } else {
        Write-Host "No '$taskName' task to remove."
    }
    Stop-RephraseServer
    return
}

# pythonw.exe runs Python with no console window; it sits next to python.exe.
$python  = (& python -c "import sys; print(sys.executable)").Trim()
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { throw "pythonw.exe not found next to $python" }

$action   = New-ScheduledTaskAction -Execute $pythonw -Argument "`"$app`"" -WorkingDirectory $root
$trigger  = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew `
            -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings `
    -Description 'Local server for the Gmail Rephrase extension (Claude-In-Gmail).' -Force | Out-Null
Write-Host "Registered '$taskName': starts $app at every login."

# Start it now too, replacing any server already running by hand.
Stop-RephraseServer
Start-ScheduledTask -TaskName $taskName
Start-Sleep -Seconds 3
try {
    $health = Invoke-RestMethod http://127.0.0.1:8787/health -TimeoutSec 5
    Write-Host "Server is running (provider: $($health.provider)). Logs: server\logs\server.log"
} catch {
    Write-Warning "The task started, but the server didn't answer yet. Check server\logs\server.log."
}
