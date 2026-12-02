# Borra de la cuarentena y del historial de Defender solo PolinRider.
# No restaura muestras y no toca otras amenazas.
$ErrorActionPreference = 'Continue'
$log = 'E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\defender_limpieza.log'
function Log([string]$m) {
    Add-Content -LiteralPath $log -Value ("{0} {1}" -f (Get-Date -Format o), $m) -Encoding utf8
}
Set-Content -LiteralPath $log -Value '' -Encoding utf8
Log 'inicio selectivo'

$purge = 'E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\quitar_defender_system.ps1'
@'
$ErrorActionPreference = "Continue"
$log = "E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\defender_limpieza.log"
function Log([string]$m) {
    Add-Content -LiteralPath $log -Value ("{0} SYSTEM {1}" -f (Get-Date -Format o), $m) -Encoding utf8
}
function Marcado([byte[]]$bytes) {
    if (-not $bytes -or $bytes.Length -eq 0) { return $false }
    $ascii = [Text.Encoding]::ASCII.GetString($bytes)
    $uni = [Text.Encoding]::Unicode.GetString($bytes)
    $polin = ($ascii -match "PolinRider|PollinRider") -or ($uni -match "PolinRider|PollinRider")
    $otro = ($ascii -match "MalTask") -or ($uni -match "MalTask")
    return @{ polin = $polin; otro = $otro }
}
$bases = @(
    "C:\ProgramData\Microsoft\Windows Defender\Quarantine\Entries",
    "C:\ProgramData\Microsoft\Windows Defender\Quarantine\Resources",
    "C:\ProgramData\Microsoft\Windows Defender\Scans\History\Service\DetectionHistory"
)
$guids = New-Object System.Collections.Generic.HashSet[string]
$borrados = 0
foreach ($dir in $bases) {
    if (-not (Test-Path -LiteralPath $dir)) { Log ("no existe {0}" -f $dir); continue }
    $archivos = @(Get-ChildItem -LiteralPath $dir -Force -Recurse -File -ErrorAction SilentlyContinue)
    Log ("revisar {0} n={1}" -f $dir, $archivos.Count)
    foreach ($archivo in $archivos) {
        try { $bytes = [IO.File]::ReadAllBytes($archivo.FullName) } catch { Log ("lectura {0}" -f $archivo.Name); continue }
        $m = Marcado $bytes
        if (-not $m.polin -or $m.otro) { continue }
        $texto = [Text.Encoding]::Unicode.GetString($bytes) + [Text.Encoding]::ASCII.GetString($bytes)
        foreach ($g in [regex]::Matches($texto, "[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}")) {
            [void]$guids.Add($g.Value.ToLower())
        }
        try {
            Remove-Item -LiteralPath $archivo.FullName -Force -ErrorAction Stop
            $borrados++
        } catch {
            Log ("no se borro {0}: {1}" -f $archivo.Name, $_.Exception.Message)
        }
    }
}
$datos = "C:\ProgramData\Microsoft\Windows Defender\Quarantine\ResourceData"
if (Test-Path -LiteralPath $datos) {
    foreach ($archivo in @(Get-ChildItem -LiteralPath $datos -Force -Recurse -File -ErrorAction SilentlyContinue)) {
        $nombre = $archivo.Name.ToLower()
        $coincide = $false
        foreach ($g in $guids) { if ($nombre.Contains($g)) { $coincide = $true; break } }
        if (-not $coincide) { continue }
        try {
            Remove-Item -LiteralPath $archivo.FullName -Force -ErrorAction Stop
            $borrados++
        } catch {
            Log ("recurso {0}: {1}" -f $archivo.Name, $_.Exception.Message)
        }
    }
}
Log ("borrados={0} guids={1}" -f $borrados, $guids.Count)
'@ | Set-Content -LiteralPath $purge -Encoding utf8

$task = 'WVP-QuitarPolinRider'
Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument ("-NoProfile -ExecutionPolicy Bypass -File `"{0}`"" -f $purge)
$principal = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName $task -Action $action -Principal $principal -Force | Out-Null
Start-ScheduledTask -TaskName $task
$limite = (Get-Date).AddMinutes(3)
do {
    Start-Sleep -Seconds 1
    $estado = (Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue).State
} while ($estado -eq 'Running' -and (Get-Date) -lt $limite)
Log ("tarea {0}" -f $estado)
Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $purge -Force -ErrorAction SilentlyContinue

$despues = & "$env:ProgramFiles\Windows Defender\MpCmdRun.exe" -Restore -ListAll 2>&1 | Out-String
$quedaPolin = $despues -match 'PolinRider|PollinRider'
$quedaMal = $despues -match 'MalTask'
Log ("queda PolinRider={0} MalTask={1}" -f $quedaPolin, $quedaMal)
$amenazas = @(Get-MpThreat | ForEach-Object { '{0} {1}' -f $_.ThreatID, $_.ThreatName })
if ($amenazas.Count -eq 0) { Log 'amenazas activas: ninguna' } else { $amenazas | ForEach-Object { Log $_ } }
Log 'fin'
exit 0
