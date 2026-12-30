@echo off
setlocal
title Gestor de Entorno WoldVirtualP2P3D (.dev)
cd /d "%~dp0"
set "PY=%~dp0..\..\..\python\3.15\python.exe"
if not exist "%PY%" set "PY=%~dp0..\..\..\lucIA\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0.python\python.exe"
if not exist "%PY%" set "PY=%~dp0venv\Scripts\python.exe"
if not exist "%PY%" (
  echo ERROR: No se encontro Python 3.15 en E:\CelebroLC.
  exit /b 1
)

rem Bytecode del ecosistema dentro de .dev, nunca __pycache__ en el arbol fuente
set "PYTHONPYCACHEPREFIX=%~dp0pycache"

"%PY%" gestor_entorno.py %*
if "%1"=="" pause
