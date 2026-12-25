<#
.SYNOPSIS
  Sets up a daily backup of your vault, for example into your Google Drive folder.
.DESCRIPTION
  Runs backup-vault.ps1 once now, so you see that it works, and then registers a daily
  Windows task for the signed-in user. If the PC was off at that time, the task runs as
  soon as it can afterwards. Run the script again to change the time or the folder.
.EXAMPLE
  .\scripts\schedule-backup.ps1 -Destination "G:\My Drive\VaultBackups"
.EXAMPLE
  .\scripts\schedule-backup.ps1 -Remove
#>
param(
    [string]$Destination,
    [string]$Source = (Split-Path -Parent $PSScriptRoot),
    [ValidatePattern('^([01]\d|2[0-3]):[0-5]\d$')][string]$Time = '21:00',
    [int]$KeepDays = 30,
    [string]$TaskName = 'VaultBackup',
    [switch]$Remove
)
$ErrorActionPreference = 'Stop'
if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Output "Removed the daily task '$TaskName'. Your backup files are still there."
    return
}
if (-not $Destination) { throw 'Give a folder, for example: -Destination "G:\My Drive\VaultBackups"' }
$Source = (Resolve-Path -LiteralPath $Source).ProviderPath.TrimEnd('\')
$Destination = $Destination.TrimEnd('"').TrimEnd('\')   # "...\" arrives here with a quote at the end
if ($Destination -match '^[A-Za-z]:$') { throw 'Give a folder on that drive, for example: -Destination "G:\My Drive\VaultBackups"' }
if (-not (Test-Path -LiteralPath (Join-Path $Source 'AGENTS.md'))) { throw "No AGENTS.md in $Source. Copy the scripts folder into your vault, or give -Source." }
if (($Destination + '\').StartsWith($Source + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'The backup folder must be outside the vault.' }

$backup = Join-Path $PSScriptRoot 'backup-vault.ps1'
& $backup -Source $Source -Destination $Destination -KeepDays $KeepDays

$arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Source "{1}" -Destination "{2}" -KeepDays {3}' -f $backup, $Source, $Destination, $KeepDays
$action   = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arguments
$trigger  = New-ScheduledTaskTrigger -Daily -At $Time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Output "Daily backup is set: every day at $Time, from $Source to $Destination, kept $KeepDays days."
