# Verificacion unica de la rama: ruff + pytest + build WPF.
#
#   powershell -File .dev/verificar.ps1          # suite completa (por defecto)
#   powershell -File .dev/verificar.ps1 -Rapido  # solo tests/STM_test1
#   powershell -File .dev/verificar.ps1 -Cobertura  # suite + umbral 28% (F4-04)
#
# Puertas bloqueantes: E9+F821 (nombres indefinidos = NameError en runtime),
# la suite de tests y la compilacion WPF. Si falta el interprete, dotnet o el
# test de STM_DEF (antivirus), la verificacion falla: nunca imprime VERDE por
# omision de una puerta.
param(
    [switch]$Rapido,
    [switch]$Cobertura
)

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path -Parent $PSScriptRoot            # ...\CONTRUCCION
$Tlldcd = Join-Path $Raiz 'TLLDCD'
$Src = Join-Path $Tlldcd 'src'
$Py = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
$CacheRuff = Join-Path $PSScriptRoot '.ruff_cache'
$Dotnet = (Get-Command dotnet -ErrorAction SilentlyContinue).Source

if (-not (Test-Path $Py)) { throw "Falta el interprete: $Py" }
if (-not $Dotnet) { throw "dotnet no esta en PATH; instala el SDK o anadelo antes de verificar" }

$fallos = @()

$testStmDef = Join-Path $Src 'tests\STM_test3\test_stm_def.py'
if (-not (Test-Path $testStmDef)) {
    $fallos += 'falta tests/STM_test3/test_stm_def.py (antivirus?)'
    Write-Warning "No existe $testStmDef. Revisa la cuarentena del antivirus antes de verificar."
}

Write-Host '== ruff E9+F821 (bloqueante)'
& $Py -m ruff check $Src --select E9,F821 --cache-dir $CacheRuff
if ($LASTEXITCODE -ne 0) { $fallos += 'ruff E9+F821' }

Write-Host '== ruff F completo (informativo)'
& $Py -m ruff check $Src --select F --cache-dir $CacheRuff --exit-zero

$objetivo = if ($Rapido) { 'tests/STM_test1' } else { 'tests' }
$covArgs = @()
if ($Cobertura -and -not $Rapido) {
    $covArgs = @('--cov', '--cov-report=term', '--cov-fail-under=28')
}
Write-Host "== pytest $objetivo"
$entornoPrevio = @{ TMP = $env:TMP; TEMP = $env:TEMP; PYTHONPYCACHEPREFIX = $env:PYTHONPYCACHEPREFIX; COVERAGE_RCFILE = $env:COVERAGE_RCFILE; COVERAGE_FILE = $env:COVERAGE_FILE }
$env:TMP = Join-Path $PSScriptRoot '_tmp_tests'
$env:TEMP = $env:TMP
$env:PYTHONPYCACHEPREFIX = Join-Path $PSScriptRoot 'pycache'
$env:COVERAGE_RCFILE = Join-Path $PSScriptRoot 'coveragerc'
$env:COVERAGE_FILE = Join-Path $PSScriptRoot 'build\runtime\.coverage'
New-Item -ItemType Directory -Force -Path $env:TMP, (Split-Path -Parent $env:COVERAGE_FILE) | Out-Null
Push-Location $Src
try {
    & $Py -m pytest $objetivo -q -p no:cacheprovider @covArgs
    if ($LASTEXITCODE -ne 0) { $fallos += "pytest $objetivo" }
} finally {
    Pop-Location
    foreach ($clave in $entornoPrevio.Keys) { Set-Item -Path "env:$clave" -Value $entornoPrevio[$clave] }
}

Write-Host '== build WPF + tests'
# MSBuild crea subcarpetas en %TEMP%; el Temp del sistema puede estar
# restringido, asi que se redirige a .dev como en el resto del taller.
$tmpBuild = Join-Path $PSScriptRoot '_tmp_build'
New-Item -ItemType Directory -Force -Path $tmpBuild | Out-Null
$tmpPrevio = @{ TMP = $env:TMP; TEMP = $env:TEMP }
$env:TMP = $tmpBuild
$env:TEMP = $tmpBuild
try {
    & $Dotnet build (Join-Path $Src 'VSC#\Visor3Ddesarrollo\HerraMientas\Visor3D.csproj') `
        -c Debug -p:SkipGodotAssets=true --nologo -v q
    if ($LASTEXITCODE -ne 0) { $fallos += 'build WPF' }

    & $Dotnet build (Join-Path $Src 'VSC#\Visor3Ddesarrollo\Tests\Visor3DTests.csproj') `
        -c Debug -p:SkipGodotAssets=true --nologo -v q
    if ($LASTEXITCODE -ne 0) { $fallos += 'build tests C#' }
} finally {
    $env:TMP = $tmpPrevio.TMP
    $env:TEMP = $tmpPrevio.TEMP
}

if ($fallos.Count -gt 0) {
    Write-Host "VERIFICACION: ROJA -> $($fallos -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host 'VERIFICACION: VERDE' -ForegroundColor Green
exit 0
