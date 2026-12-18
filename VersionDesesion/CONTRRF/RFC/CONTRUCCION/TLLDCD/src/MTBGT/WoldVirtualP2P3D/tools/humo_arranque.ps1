# humo_arranque.ps1 - R0: arranque de humo reproducible de la escena principal
# Hoja de ruta 3D, PLAN_DESARROLLO_DEVTRAEIA_2026-12-18.md §10.6 (R0) / §10.8.1.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File tools\humo_arranque.ps1
#   powershell -ExecutionPolicy Bypass -File tools\humo_arranque.ps1 -Godot "<ruta al exe 4.7.2>"
#
# Arranca res://WoldVirtual3DP2P.tscn en headless con el motor oficial y comprueba
# los marcadores de arranque frente a tools\referencia_arranque_R0.log.
# Solo observa: no modifica el proyecto.

param(
    [string]$Godot = "e:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src\VSC#\Visor3Ddesarrollo\Actualizaciones\DAOLCDMWoldVirtualP2P3Dv2.9.7.exe\.preview_runtime_v2.9.6\Godot_v4.7.2-stable_win64.exe",
    [int]$Frames = 400
)

$ErrorActionPreference = "Stop"
$proj = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

if (-not (Test-Path $Godot)) {
    Write-Error "No se encontro el motor Godot en: $Godot"
    exit 2
}

$out = Join-Path $env:TEMP "wvp3d_humo_out.log"
$err = Join-Path $env:TEMP "wvp3d_humo_err.log"

Write-Host "[humo] Proyecto: $proj"
Write-Host "[humo] Motor:    $Godot"

$p = Start-Process -FilePath $Godot `
    -ArgumentList '--headless', '--path', $proj, '--quit-after', $Frames `
    -Wait -PassThru -NoNewWindow `
    -RedirectStandardOutput $out -RedirectStandardError $err

$stdout = Get-Content $out -Raw
$stderr = Get-Content $err -Raw

# Marcadores obligatorios de STDOUT (contrato del flujo de arranque).
$marcadores = @(
    "Godot Engine v4.7.2.stable",
    "[OptimizadorAvatares] Sistema de optimiza",
    "[Boot.gd] Arranque WoldVirtualP2P3D iniciado",
    "[Boot.gd] Argumentos motor (get_cmdline_args)",
    "[Boot] Recepci",
    "[Red/WS] Args evaluados"
)

$fallos = 0
foreach ($m in $marcadores) {
    if ($stdout.Contains($m)) {
        Write-Host "[humo][OK]   $m"
    } else {
        Write-Host "[humo][FALLO] falta el marcador: $m"
        $fallos++
    }
}

# Avisos conocidos de STDERR (D1: 2 UID invalidos; handshake WS esperado sin servidor).
$warningsUid = ([regex]::Matches($stderr, "invalid UID")).Count
Write-Host "[humo] WARNING invalid UID: $warningsUid (referencia R0: 2 -> defecto D1, se limpia en R1)"

if ($p.ExitCode -ne 0) {
    Write-Host "[humo][FALLO] exit code = $($p.ExitCode)"
    $fallos++
}

if ($fallos -eq 0) {
    Write-Host "[humo] RESULTADO: OK (arranque conforme a la referencia R0)"
    exit 0
} else {
    Write-Host "[humo] RESULTADO: FALLO ($fallos comprobacion(es))"
    exit 1
}
