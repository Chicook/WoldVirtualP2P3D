@echo off
setlocal
title Wold Virtual 3D - Vista previa actual
set "SCRIPT=%~dp0Abrir_Visor_Actual.ps1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
exit /b %ERRORLEVEL%
