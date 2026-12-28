$devDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $devDir "..\..\..\python\3.15\python.exe"
if (-not (Test-Path $py)) {
    $py = Join-Path $devDir "..\..\..\lucIA\Scripts\python.exe"
}
if (-not (Test-Path $py)) {
    $py = Join-Path $devDir ".python\python.exe"
}
if (-not (Test-Path $py)) {
    $py = Join-Path $devDir "venv\Scripts\python.exe"
}
$env:PYTHONPYCACHEPREFIX = Join-Path $devDir "pycache"
$env:PYTEST_ADDOPTS = "-o cache_dir=$devDir\.pytest_cache -c $devDir\pytest.ini"
if (-not (Test-Path $py)) { throw "No se encontro Python privado dentro de .dev." }
& $py (Join-Path $devDir "gestor_entorno.py") pytest $args
