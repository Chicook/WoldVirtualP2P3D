$ErrorActionPreference = 'Stop'

# Lanzador de la vista previa del visor v2.9.12.3.
# Verifica las huellas antes de arrancar: si el visor o el mundo han cambiado,
# se cancela en lugar de arrancar una mezcla sin verificar.
#
# Spanish: Lanzador de la vista previa del visor v2.9.12.3.
# English: Launcher for the v2.9.12.3 viewer preview.

$visor = Join-Path $PSScriptRoot 'WoldVirtualP2P3Dv2.9.12.3.exe'
$pck = Join-Path $PSScriptRoot 'WoldVirtual3DP2P_pckof.pck'
$esperadoExe = 'f5c3d626217de7a4d33ca62a90659d717196919af0fca329c07a43a73bc496bb'
$esperadoPck = '6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c'

function Verificar-Huella([string], [string], [string]) {
    if (-not (Test-Path -LiteralPath  -PathType Leaf)) {
        throw "No se encontro el : "
    }
     = (Get-FileHash -LiteralPath  -Algorithm SHA256).Hash.ToLowerInvariant()
    if ( -ne ) {
        throw "La huella del  no coincide; se cancela la vista previa."
    }
}
Verificar-Huella $visor $esperadoExe 'visor'
Verificar-Huella $pck $esperadoPck 'mundo (PCK)'

Write-Host 'Visor v2.9.12.3 verificado. Arrancando...' -ForegroundColor Cyan
Start-Process -FilePath $visor -WorkingDirectory $PSScriptRoot
