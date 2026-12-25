# Self-test for the backup scripts in vault-template/scripts, in a temporary folder. It creates no scheduled task.
# powershell -NoProfile -ExecutionPolicy Bypass -File tests\test_backup.ps1
$ErrorActionPreference = 'Stop'
$script:fails = 0
function Confirm-Test([string]$Name, [bool]$Ok) {
    if ($Ok) { Write-Output "ok    $Name" } else { Write-Output "FAIL  $Name"; $script:fails++ }
}
function Invoke-Script([string]$File, [string[]]$More) {
    $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    $text = & powershell -NoProfile -ExecutionPolicy Bypass -File $File @More 2>&1 | Out-String
    $ErrorActionPreference = $old
    [pscustomobject]@{ Code = $LASTEXITCODE; Text = $text }
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
function Get-ZipNames([string]$Zip) {
    $z = [IO.Compression.ZipFile]::OpenRead($Zip)
    try { $z.Entries | ForEach-Object { $_.FullName } } finally { $z.Dispose() }
}

$work = Join-Path $env:TEMP ('backup_test_' + [guid]::NewGuid())
try {
    # an apostrophe, spaces and letters outside English, as in some languages' name for the Drive folder
    $vault = Join-Path $work ("Anna's Vault " + [char]0x15F + [char]0x131)
    $dest = Join-Path $work ("Drive'" + [char]0x131 + "m\Vault Backups")
    New-Item -ItemType Directory -Path $work | Out-Null
    Copy-Item -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'vault-template') -Destination $vault -Recurse
    $backup = Join-Path $vault 'scripts\backup-vault.ps1'
    $restore = Join-Path $vault 'scripts\test-restore.ps1'
    $log = Join-Path $work 'backup.log'
    $common = @('-Destination', $dest, '-LogFile', $log, '-Tries', '4', '-WaitSeconds', '1')

    New-Item -ItemType Directory -Path (Join-Path $vault 'empty folder') | Out-Null
    Set-Content -LiteralPath (Join-Path $vault 'raw\notes\hidden.txt') -Value 'x' -Encoding ASCII
    (Get-Item -LiteralPath (Join-Path $vault 'raw\notes\hidden.txt')).Attributes = 'Hidden'
    $r = Invoke-Script $backup $common
    $zip = Get-ChildItem -LiteralPath $dest -Filter '*.zip'
    Confirm-Test 'backup without -Source: takes the vault the script is in' ($r.Code -eq 0 -and $r.Text -match 'Backup OK' -and @($zip).Count -eq 1)
    $names = @(Get-ZipNames $zip.FullName)
    Confirm-Test 'hidden files and empty folders are in the zip' ($names -contains 'raw/notes/hidden.txt' -and $names -contains 'empty folder/')
    Confirm-Test 'the log keeps letters outside English' ([IO.File]::ReadAllText($log).Contains($vault.Substring($work.Length + 1)))
    $r = Invoke-Script $restore @('-Destination', $dest)
    Confirm-Test 'restore: same number of files, doctor clean' ($r.Code -eq 0 -and $r.Text -notmatch 'differ' -and $r.Text -match 'ERROR 0 \| WARNING 0')

    $file = Join-Path $vault 'wiki\log.md'
    $h = [IO.File]::Open($file, 'Open', 'ReadWrite', 'ReadWrite')
    try { $r = Invoke-Script $backup $common } finally { $h.Dispose() }
    Confirm-Test 'a file that is open in another program is copied' ($r.Text -match 'Backup OK' -and @(Get-ZipNames $zip.FullName) -contains 'wiki/log.md')

    $h = [IO.File]::Open($file, 'Open', 'ReadWrite', 'None')
    try { $r = Invoke-Script $backup $common } finally { $h.Dispose() }
    $partial = $zip.FullName -replace '\.zip$', '_incomplete.zip'
    $names = @(Get-ZipNames $partial)
    Confirm-Test 'a locked file is left out and named, the rest is saved' ($r.Code -eq 0 -and $r.Text -match 'not complete' -and
        $names -notcontains 'wiki/log.md' -and $names -contains 'wiki/INDEX.md' -and [IO.File]::ReadAllText($log) -match 'INCOMPLETE.*wiki/log.md')

    Confirm-Test 'the complete zip of that day is kept' (@(Get-ZipNames $zip.FullName) -contains 'wiki/log.md')

    $h = [IO.File]::Open($file, 'Open', 'ReadWrite', 'ReadWrite')
    try { $h.Lock(0, 10); $r = Invoke-Script $backup $common } finally { $h.Dispose() }
    Confirm-Test 'a file that is locked only in part is left out too' ($r.Code -eq 0 -and $r.Text -match 'not complete' -and @(Get-ZipNames $partial) -notcontains 'wiki/log.md')

    $job = Start-Job { param($f) $h = [IO.File]::Open($f, 'Open', 'ReadWrite', 'None'); 'locked'; Start-Sleep 5; $h.Dispose() } -ArgumentList $file
    while (-not (Receive-Job $job -Keep)) { Start-Sleep -Milliseconds 100 }
    $r = Invoke-Script $backup @('-Destination', $dest, '-LogFile', $log, '-Tries', '15', '-WaitSeconds', '1')
    Remove-Job $job -Force
    Confirm-Test 'a file that is locked for a moment is tried again' ($r.Text -match 'Backup OK' -and @(Get-ZipNames $zip.FullName) -contains 'wiki/log.md' -and -not (Test-Path -LiteralPath $partial))

    $r = Invoke-Script $restore @('-Destination', ($dest + '\'))
    Confirm-Test 'a backslash after the folder name is accepted' ($r.Code -eq 0 -and $r.Text -match 'ERROR 0')

    $r = Invoke-Script $backup @('-Source', (Join-Path $work 'nothing'), '-Destination', $dest, '-LogFile', $log)
    Confirm-Test 'a missing vault: error and a log line' ($r.Code -ne 0 -and [IO.File]::ReadAllText($log) -match 'ERROR  Source not found')
}
finally {
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
}
if ($script:fails) { Write-Output "FAILED: $($script:fails)"; exit 1 }
Write-Output 'PASSED'
