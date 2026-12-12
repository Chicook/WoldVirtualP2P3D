@echo off
setlocal
REM El lanzador completo corre oculto. La salida de compilacion va a un archivo
REM de diagnostico y la vista 3D queda libre de consolas de Godot/dotnet.
set "SCRIPT=%~dp0Abrir_VistaPrevia.ps1"
start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%SCRIPT%"
exit /b 0
