# ============================================================
#  repath_scheduled_tasks.ps1  (2026-12-04, Cowork)
#  ASCII ONLY - do not add Korean text (PowerShell 5.1 / CP949).
#
#  Rewrites old paths left in Windows scheduled task ACTIONS:
#    C:\Users\TOOLKOREA\Desktop\cnc-wiki -> D:\cnc-wiki
#    C:\Users\HAN\Desktop\cnc-wiki       -> D:\cnc-wiki
#    C:\Users\TOOLKOREA\                 -> C:\Users\HAN\
#  Both old paths open the same folders today through the junctions
#  (decisions 2026-11-19 (1), 2026-11-27 (1)), so behaviour is unchanged.
#  Junctions are NOT removed by this script.
#
#  1) Dry run (default) - lists what would change, changes nothing:
#       powershell -ExecutionPolicy Bypass -File scripts\repath_scheduled_tasks.ps1
#  2) Apply - backs up each changed task to outputs\task_backup_20261204\*.xml first
#     (run in an ADMINISTRATOR PowerShell):
#       powershell -ExecutionPolicy Bypass -File scripts\repath_scheduled_tasks.ps1 -Apply
#  Rollback for one task:
#       Register-ScheduledTask -TaskName <name> -TaskPath <path> -Xml (Get-Content outputs\task_backup_20261204\<file>.xml -Raw) -Force
# ============================================================
param([switch]$Apply)
$ErrorActionPreference = 'Stop'

$Map = @(
    @('C:\Users\TOOLKOREA\Desktop\cnc-wiki', 'D:\cnc-wiki'),
    @('C:\Users\HAN\Desktop\cnc-wiki',       'D:\cnc-wiki'),
    @('C:\Users\TOOLKOREA\',                 'C:\Users\HAN\')
)
function Repath([string]$v) {
    if ([string]::IsNullOrEmpty($v)) { return $v }
    foreach ($m in $Map) {
        $v = [regex]::Replace($v, [regex]::Escape($m[0]), $m[1].Replace('$','$$'), 'IgnoreCase')
    }
    return $v
}

$Root = Split-Path -Parent $PSScriptRoot
$BackupDir = Join-Path $Root 'outputs\task_backup_20261204'
$tasks = Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\Microsoft\*' }
$changed = 0; $failed = 0

foreach ($t in $tasks) {
    $acts = @($t.Actions | Where-Object { $_.CimClass.CimClassName -eq 'MSFT_TaskExecAction' })
    if ($acts.Count -eq 0) { continue }
    $diff = $false
    $newActs = @()
    foreach ($a in $acts) {
        $e0 = [string]$a.Execute; $g0 = [string]$a.Arguments; $w0 = [string]$a.WorkingDirectory
        $e = Repath $e0; $g = Repath $g0; $w = Repath $w0
        # 2026-12-04 fix: compare as strings ($null vs "" counted as a change - NVIDIA/OneDrive false hits)
        if ($e -cne $e0 -or $g -cne $g0 -or $w -cne $w0) { $diff = $true }
        $p = @{ Execute = $e }
        if ($g) { $p.Argument = $g }
        if ($w) { $p.WorkingDirectory = $w }
        $newActs += New-ScheduledTaskAction @p
    }
    if (-not $diff) { continue }
    $changed++
    Write-Host ""
    Write-Host ("== " + $t.TaskPath + $t.TaskName + "   (LogonType: " + $t.Principal.LogonType + ")")
    for ($i = 0; $i -lt $acts.Count; $i++) {
        Write-Host ("  OLD: " + $acts[$i].Execute + " " + $acts[$i].Arguments + "   [wd] " + $acts[$i].WorkingDirectory)
        Write-Host ("  NEW: " + $newActs[$i].Execute + " " + $newActs[$i].Arguments + "   [wd] " + $newActs[$i].WorkingDirectory)
    }
    if ($Apply) {
        if (-not (Test-Path $BackupDir)) { New-Item -ItemType Directory -Path $BackupDir | Out-Null }
        $safe = ($t.TaskPath + $t.TaskName).Trim('\') -replace '[\\/:*?"<>| ]', '_'
        Export-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath | Out-File -FilePath (Join-Path $BackupDir ($safe + '.xml')) -Encoding unicode
        try {
            Set-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -Action $newActs | Out-Null
            Write-Host "  APPLIED (backup saved)"
        } catch {
            $failed++
            Write-Host ("  FAILED: " + $_.Exception.Message)
        }
    }
}

Write-Host ""
if ($Apply) {
    Write-Host ("Done. changed: " + $changed + "  failed: " + $failed + "  backup: " + $BackupDir)
} else {
    Write-Host ("DRY RUN - nothing changed. Tasks that would change: " + $changed)
    Write-Host "Apply in an ADMINISTRATOR PowerShell with -Apply"
}
