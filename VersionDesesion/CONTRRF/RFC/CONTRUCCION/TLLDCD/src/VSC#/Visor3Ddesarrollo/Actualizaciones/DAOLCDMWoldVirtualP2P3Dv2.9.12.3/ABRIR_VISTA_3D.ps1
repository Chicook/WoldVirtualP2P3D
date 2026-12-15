$ErrorActionPreference = 'Stop'

# Lanzador de la vista previa del visor v2.9.12.3.
# Verifica las huellas antes de arrancar: si el visor o el mundo han cambiado,
# se cancela en lugar de arrancar una mezcla sin verificar.
#
# Spanish: Lanzador de la vista previa del visor v2.9.12.3.
# English: Launcher for the v2.9.12.3 viewer preview.

$visor = Join-Path $PSScriptRoot 'WoldVirtualP2P3Dv2.9.12.3.exe'
$pck = Join-Path $PSScriptRoot 'WoldVirtual3DP2P_pckof.pck'
$esperadoExe = '7c19e45703327f3716ff37628e0a4c21e8a6863cb3176a72078540cd3d8cbfd9'
$esperadoPck = 'b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e'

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
