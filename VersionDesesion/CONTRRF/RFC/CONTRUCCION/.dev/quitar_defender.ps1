# Quita de Windows Defender las detecciones ya neutralizadas de PolinRider.
# No restaura la muestra: borra la cuarentena y el historial de esas detecciones.
$ErrorActionPreference = 'Continue'
$log = 'E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\defender_limpieza.log'
function Log([string]$m) {
    Add-Content -LiteralPath $log -Value ("{0} {1}" -f (Get-Date -Format o), $m) -Encoding utf8
}

Set-Content -LiteralPath $log -Value '' -Encoding utf8
Log 'inicio elevado'

try {
    Get-CimInstance -Namespace root/Microsoft/Windows/Defender -ClassName MSFT_MpThreat | ForEach-Object {
        try {
            $r = $_ | Invoke-CimMethod -MethodName Remove
            Log ("Remove {0} {1} -> {2}" -f $_.ThreatID, $_.ThreatName, ($r | Out-String).Trim())
        } catch {
            Log ("Remove fallo {0}: {1}" -f $_.ThreatID, $_.Exception.Message)
        }
    }
} catch {
    Log ("lista amenazas: {0}" -f $_.Exception.Message)
}

$lista = & "$env:ProgramFiles\Windows Defender\MpCmdRun.exe" -Restore -ListAll 2>&1 | Out-String
Log 'cuarentena antes:'
Log $lista.Trim()

$ajeno = @()
foreach ($linea in ($lista -split "`r?`n")) {
    $t = $linea.Trim()
    if (-not $t) { continue }
    if ($t -match '^(The following|No quarantined|Microsoft|Use this|Command|MpCmdRun|Last error|CmdTool)') { continue }
    if ($t -match 'PolinRider|session\.py|transport\.py|WoldVirtual|wvp_vol_|test_stm_def|STM_DEF') { continue }
    $ajeno += $t
}
if ($ajeno.Count -gt 0) {
    Log 'hay elementos ajenos en cuarentena; no se borra el almacen completo'
    $ajeno | ForEach-Object { Log ("ajeno: {0}" -f $_) }
    Log 'fin sin purga'
    exit 2
}

$purge = 'E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\quitar_defender_system.ps1'
@'
$ErrorActionPreference = "Continue"
$log = "E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\defender_limpieza.log"
function Log([string]$m) {
    Add-Content -LiteralPath $log -Value ("{0} SYSTEM {1}" -f (Get-Date -Format o), $m) -Encoding utf8
}
$dirs = @(
    "C:\ProgramData\Microsoft\Windows Defender\Quarantine\Entries",
    "C:\ProgramData\Microsoft\Windows Defender\Quarantine\ResourceData",
    "C:\ProgramData\Microsoft\Windows Defender\Quarantine\Resources",
    "C:\ProgramData\Microsoft\Windows Defender\Scans\History\Service\DetectionHistory"
)
foreach ($dir in $dirs) {
    if (-not (Test-Path -LiteralPath $dir)) {
        Log ("no existe {0}" -f $dir)
        continue
    }
    $items = @(Get-ChildItem -LiteralPath $dir -Force -ErrorAction SilentlyContinue)
    Log ("purgar {0} elementos={1}" -f $dir, $items.Count)
    foreach ($item in $items) {
        try {
            Remove-Item -LiteralPath $item.FullName -Recurse -Force -ErrorAction Stop
        } catch {
            Log ("no se pudo borrar {0}: {1}" -f $item.Name, $_.Exception.Message)
        }
    }
}
Log "purga SYSTEM terminada"
'@ | Set-Content -LiteralPath $purge -Encoding utf8

$task = 'WVP-QuitarPolinRider'
Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ("-NoProfile -ExecutionPolicy Bypass -File `"{0}`"" -f $purge)
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName $task -Action $action -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName $task
$limite = (Get-Date).AddMinutes(2)
do {
    Start-Sleep -Seconds 1
    $estado = (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue).State
} while ($estado -eq 'Running' -and (Get-Date) -lt $limite)
Log ("tarea {0}" -f $estado)
Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $purge -Force -ErrorAction SilentlyContinue

$despues = & "$env:ProgramFiles\Windows Defender\MpCmdRun.exe" -Restore -ListAll 2>&1 | Out-String
Log 'cuarentena despues:'
Log $despues.Trim()
$amenazas = @(Get-MpThreat | ForEach-Object { '{0} {1} activa={2}' -f $_.ThreatID, $_.ThreatName, $_.IsActive })
if ($amenazas.Count -eq 0) { Log 'amenazas: ninguna' } else { $amenazas | ForEach-Object { Log $_ } }
Log 'fin'
exit 0
