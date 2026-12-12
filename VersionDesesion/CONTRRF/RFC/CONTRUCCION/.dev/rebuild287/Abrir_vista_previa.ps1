$ErrorActionPreference = 'Stop'
$raiz = $PSScriptRoot
$temporal = Join-Path $raiz 'temp'
New-Item -ItemType Directory -Force -Path $temporal | Out-Null
$env:TEMP = $temporal
$env:TMP = $temporal
$env:DOTNET_BUNDLE_EXTRACT_BASE_DIR = $temporal
$env:WOLD_RUNTIME_DIR = Join-Path $raiz 'runtime_conexion'
$env:WOLD_DEV_DIR = $raiz
$env:WVP_PYTHON = Join-Path (Split-Path $raiz -Parent) '.python\python.exe'
& (Join-Path $raiz 'preview\DAOLCDMWoldVirtualP2P3Dv2.8.7.exe') @args
exit $LASTEXITCODE
