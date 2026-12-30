@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.python\python.exe"
if not exist "%PY%" set "PY=%~dp0venv\Scripts\python.exe"
if not exist "%PY%" (
  echo ERROR: No se encontro Python 3.15.2 dentro de .dev.
  exit /b 1
)
set "PYTHONPYCACHEPREFIX=%~dp0pycache"
set "PYTEST_ADDOPTS=-o cache_dir=%~dp0.pytest_cache -c %~dp0pytest.ini"
"%PY%" gestor_entorno.py pytest %*
