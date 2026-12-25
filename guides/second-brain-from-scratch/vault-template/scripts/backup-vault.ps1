<#
.SYNOPSIS
  Zip a vault into a dated archive and delete archives older than N days.

.DESCRIPTION
  A file that another program has open is still copied when Windows allows it. If it is locked,
  the script tries again a few times. A file that stays locked is left out, and its name is shown
  and written to the log, so one locked file does not cost you the whole backup. Such a zip has
  "_incomplete" in its name and never replaces a complete one.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\backup-vault.ps1 -Destination "D:\VaultBackups" -KeepDays 30

  Works with any destination folder, including a cloud-synced one
  (Google Drive for desktop, OneDrive, Dropbox) so the backup leaves this PC.
#>
param(
    [string]$Source,          # without it: the vault this scripts folder is in
    [Parameter(Mandatory = $true)][string]$Destination,
    [int]$KeepDays = 30,
    [string]$LogFile = (Join-Path $env:LOCALAPPDATA 'vault-backup.log'),
    [int]$Tries = 4,          # per locked file
    [int]$WaitSeconds = 3     # between two tries
)
$ErrorActionPreference = 'Stop'

function Write-BackupLog([string]$Text) {
    # UTF-8, so folder names with accents stay readable
    [IO.File]::AppendAllText($LogFile, ("{0}  {1}`r`n" -f (Get-Date -Format 's'), $Text), (New-Object Text.UTF8Encoding $false))
}

$tmp = $null
$part = Join-Path $env:TEMP ('vault_part_' + [guid]::NewGuid())
try {
    if (-not $Source) { $Source = Split-Path -Parent $PSScriptRoot }
    if (-not (Test-Path -LiteralPath $Source)) { throw "Source not found: $Source" }
    $Source = (Resolve-Path -LiteralPath $Source).ProviderPath.TrimEnd('\')
    $Destination = $Destination.TrimEnd('"').TrimEnd('\')   # "...\" arrives here with a quote at the end
    if ($Destination -match '^[A-Za-z]:$') { $Destination += '\' }
    $destRoot = Split-Path -Qualifier $Destination -ErrorAction SilentlyContinue
    if ($destRoot -and -not (Test-Path -LiteralPath $destRoot)) {
        throw "Destination drive not found: $destRoot (is the sync app running?)"
    }
    if (-not (Test-Path -LiteralPath $Destination)) { New-Item -ItemType Directory -Path $Destination | Out-Null }

    $name = Split-Path -Leaf $Source
    $zip  = Join-Path $Destination ("{0}_{1}.zip" -f $name, (Get-Date -Format 'yyyy-MM-dd'))
    $zipIncomplete = $zip -replace '\.zip$', '_incomplete.zip'
    $tmp  = Join-Path $env:TEMP ("{0}_{1}.zip" -f $name, [guid]::NewGuid())

    # Build the archive in TEMP first, so a half-written zip never replaces a good one.
    # -Force includes hidden files (desktop.ini, .obsidian).
    Add-Type -AssemblyName System.IO.Compression
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $skipped = @()
    $archive = [IO.Compression.ZipFile]::Open($tmp, [IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($item in Get-ChildItem -LiteralPath $Source -Recurse -Force) {
            $entryName = $item.FullName.Substring($Source.Length + 1).Replace('\', '/')
            if ($item.PSIsContainer) {
                [void]$archive.CreateEntry($entryName + '/')
                continue
            }
            # Read the whole file first: a file can also be locked in the middle.
            $read = $false
            for ($try = 1; -not $read -and $try -le $Tries; $try++) {
                if ($try -gt 1) { Start-Sleep -Seconds $WaitSeconds }
                $in = $null; $out = $null
                try {
                    $in = [IO.File]::Open($item.FullName, 'Open', 'Read', 'ReadWrite, Delete')
                    $out = [IO.File]::Create($part)
                    $in.CopyTo($out)
                    $read = $true
                }
                catch { Write-Verbose $_.Exception.Message }
                finally {
                    if ($out) { $out.Dispose() }
                    if ($in) { $in.Dispose() }
                }
            }
            if (-not $read) { $skipped += $entryName; continue }
            $entry = $archive.CreateEntry($entryName, [IO.Compression.CompressionLevel]::Optimal)
            if ($item.LastWriteTime.Year -ge 1980 -and $item.LastWriteTime.Year -le 2107) { $entry.LastWriteTime = $item.LastWriteTime }
            $in = [IO.File]::OpenRead($part)
            $out = $entry.Open()
            try { $in.CopyTo($out) } finally { $out.Dispose(); $in.Dispose() }
        }
    }
    finally { $archive.Dispose() }
    if ($skipped.Count) { $zip = $zipIncomplete }
    Move-Item -LiteralPath $tmp -Destination $zip -Force
    if (-not $skipped.Count -and (Test-Path -LiteralPath $zipIncomplete)) { Remove-Item -LiteralPath $zipIncomplete -Force }

    $mine = '^' + [regex]::Escape($name) + '_\d{4}-\d{2}-\d{2}(_incomplete)?\.zip$'
    Get-ChildItem -LiteralPath $Destination -File | Where-Object { $_.Name -match $mine } |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-$KeepDays) } |
        Remove-Item -Force

    if ($skipped.Count) {
        Write-BackupLog ("INCOMPLETE  {0}  left out: {1}" -f $zip, ($skipped -join ', '))
        Write-Warning ("These files could not be read and are NOT in the backup: " + ($skipped -join ', '))
        Write-Output "Backup made, but not complete: $zip"
    }
    else {
        Write-BackupLog "OK  $zip"
        Write-Output "Backup OK: $zip"
    }
}
catch {
    Write-BackupLog ("ERROR  " + $_.Exception.Message)
    throw
}
finally {
    foreach ($left in $tmp, $part) {
        if ($left -and (Test-Path -LiteralPath $left)) { Remove-Item -LiteralPath $left -Force }
    }
}
