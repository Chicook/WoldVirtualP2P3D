# Verificacion unica de la rama: ruff + pytest + build WPF.
#
#   powershell -File .dev/verificar.ps1                    # suite completa (por defecto)
#   powershell -File .dev/verificar.ps1 -Rapido            # solo tests/STM_test1
#   powershell -File .dev/verificar.ps1 -Completo          # fuerza suite completa
#   powershell -File .dev/verificar.ps1 -Cobertura         # suite + umbral 28% (F4-04)
#   powershell -File .dev/verificar.ps1 -SinBuild           # omite la compilacion WPF
#
# Puertas bloqueantes: E9+F821 (nombres indefinidos = NameError en runtime),
# la suite de tests y la compilacion WPF. Si falta el interprete, dotnet o el
# test de STM_DEF (antivirus), la verificacion falla: nunca imprime VERDE por
# omision de una puerta.
param(
    [switch]$Rapido,
    [switch]$Cobertura,
    [switch]$Completo,
    [switch]$SinBuild
)

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path -Parent $PSScriptRoot            # ...\CONTRUCCION
$Tlldcd = Join-Path $Raiz 'TLLDCD'
$Src = Join-Path $Tlldcd 'src'
$Py = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
$CacheRuff = Join-Path $PSScriptRoot '.ruff_cache'
$Dotnet = (Get-Command dotnet -ErrorAction SilentlyContinue).Source
$PytestIni = Join-Path $PSScriptRoot 'pytest.ini'
$CachePytest = Join-Path $PSScriptRoot '.pytest_cache'

if (-not (Test-Path $Py)) { throw "Falta el interprete: $Py" }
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

$objetivo = if ($Rapido -and -not $Completo) { 'tests/STM_test1' } else { 'tests' }
$covArgs = @()
if ($Cobertura -and $objetivo -eq 'tests') {
    $covArgs = @('--cov', '--cov-report=term', '--cov-fail-under=28')
}
Write-Host "== pytest $objetivo"
$entornoPrevio = @{
    TMP = $env:TMP
    TEMP = $env:TEMP
    PYTHONPYCACHEPREFIX = $env:PYTHONPYCACHEPREFIX
    COVERAGE_RCFILE = $env:COVERAGE_RCFILE
    COVERAGE_FILE = $env:COVERAGE_FILE
}
New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot '_tmp_tests') | Out-Null
$env:TMP = Join-Path $PSScriptRoot '_tmp_tests'
$env:TEMP = $env:TMP
$env:PYTHONPYCACHEPREFIX = Join-Path $PSScriptRoot 'pycache'
$env:COVERAGE_RCFILE = Join-Path $PSScriptRoot 'coveragerc'
$env:COVERAGE_FILE = Join-Path $PSScriptRoot 'build\runtime\.coverage'
New-Item -ItemType Directory -Force -Path $env:TMP, (Split-Path -Parent $env:COVERAGE_FILE) | Out-Null
Push-Location $Src
try {
    # DQ-7: provider de cache por defecto; el ini .dev fija cache_dir absoluto
    # (-o cache_dir) para esquivar la no-normalizacion de pytest 9 (_join_within).
    & $Py -m pytest $objetivo -q -c $PytestIni -o "cache_dir=$CachePytest" @covArgs
    if ($LASTEXITCODE -ne 0) { $fallos += "pytest $objetivo" }
} finally {
    Pop-Location
    foreach ($clave in $entornoPrevio.Keys) { Set-Item -Path "env:$clave" -Value $entornoPrevio[$clave] }
}

if ($SinBuild) {
    Write-Host '== build WPF omitido (-SinBuild)'
} elseif (-not $Dotnet -or -not (Test-Path $Dotnet)) {
    $fallos += 'build WPF (dotnet no encontrado)'
} else {
    Write-Host '== build WPF + tests'
    # MSBuild crea subcarpetas en %TEMP%; el Temp del sistema puede estar
    # restringido, asi que se redirige a .dev como en el resto del taller.
    $tmpBuild = Join-Path $PSScriptRoot '_tmp_build'
    New-Item -ItemType Directory -Force -Path $tmpBuild | Out-Null
    $tmpPrevio = @{ TMP = $env:TMP; TEMP = $env:TEMP }
    $env:TMP = $tmpBuild
    $env:TEMP = $tmpBuild
    try {
        # El SDK se resuelve segun el directorio de trabajo: .dev/global.json fija 8.0.400
        # y desde aqui no hay SDK compatible. Construir desde el proyecto usa el SDK
        # instalado sin tocar ese pin.
        Push-Location (Join-Path $Src 'VSC#\Visor3Ddesarrollo\HerraMientas')
        try {
            & $Dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true --nologo -v q
            if ($LASTEXITCODE -ne 0) { $fallos += 'build WPF' }
        } finally {
            Pop-Location
        }
        Push-Location (Join-Path $Src 'VSC#\Visor3Ddesarrollo\Tests')
        try {
            & $Dotnet build Visor3DTests.csproj -c Debug -p:SkipGodotAssets=true --nologo -v q
            if ($LASTEXITCODE -ne 0) { $fallos += 'build tests C#' }
        } finally {
            Pop-Location
        }
    } finally {
        $env:TMP = $tmpPrevio.TMP
        $env:TEMP = $tmpPrevio.TEMP
    }
}

Write-Host '== STM_DEF puerta (bloqueante)'
$entornoPuerta = @{ TMP = $env:TMP; TEMP = $env:TEMP }
$env:TMP = Join-Path $PSScriptRoot '_tmp_tests'
$env:TEMP = $env:TMP
Push-Location $Src
try {
    & $Py -m STM_HRTS.STM_DEF puerta
    if ($LASTEXITCODE -ne 0) { $fallos += 'STM_DEF puerta' }
} finally {
    Pop-Location
    $env:TMP = $entornoPuerta.TMP
    $env:TEMP = $entornoPuerta.TEMP
}

Write-Host '== STM_PRESENCIA puerta (bloqueante)'
$entornoPresencia = @{ TMP = $env:TMP; TEMP = $env:TEMP }
$env:TMP = Join-Path $PSScriptRoot '_tmp_tests'
$env:TEMP = $env:TMP
Push-Location $Src
try {
    & $Py -m STM_HRTS.STM_PRESENCIA puerta
    if ($LASTEXITCODE -ne 0) { $fallos += 'STM_PRESENCIA puerta' }
} finally {
    Pop-Location
    $env:TMP = $entornoPresencia.TMP
    $env:TEMP = $entornoPresencia.TEMP
}

Write-Host '== red_neuronal sincronizada (bloqueante, DQ-8)'
& $Py (Join-Path $PSScriptRoot 'sincronizar_red_neuronal.py')
if ($LASTEXITCODE -ne 0) { $fallos += 'red_neuronal deriva' }

Write-Host '== deuda tecnica (informativo, no bloquea)'
& $Py (Join-Path $PSScriptRoot 'gestor_entorno.py') deuda

if ($fallos.Count -gt 0) {
    Write-Host "VERIFICACION: ROJA -> $($fallos -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host 'VERIFICACION: VERDE' -ForegroundColor Green
exit 0
