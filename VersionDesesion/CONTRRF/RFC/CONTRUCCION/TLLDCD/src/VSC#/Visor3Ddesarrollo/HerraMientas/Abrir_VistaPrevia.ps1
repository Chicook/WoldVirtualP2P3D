$ErrorActionPreference = "Stop"
$herramientas = $PSScriptRoot
$src = [System.IO.Path]::GetFullPath((Join-Path $herramientas "..\..\.."))
$construccion = [System.IO.Path]::GetFullPath((Join-Path $herramientas "..\..\..\..\.."))
$cs = Join-Path $construccion ".dev\CS"
$godot = Join-Path $cs "runtime\Godot\Godot_v4.7.2-stable_win64.exe"
$cloudflared = Join-Path $cs "runtime\cloudflared\cloudflared.exe"
$server = Join-Path $cs "Publicacion\Servidor\WoldVirtualP2P3D.Servidor.exe"
$project = Join-Path $src "MTBGT\WoldVirtualP2P3D"
$exe = Join-Path $herramientas "bin\Debug\net8.0-windows\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe"
$logs = Join-Path $cs "runtime\logs"
$buildLog = Join-Path $logs "visor-preview-build.log"
New-Item -ItemType Directory -Force -Path $logs | Out-Null

try {
    foreach ($required in @($godot, $cloudflared, $server, (Join-Path $project "project.godot"))) {
        if (-not (Test-Path $required)) { throw "No se encuentra el requisito: $required" }
    }

    $env:DOTNET_CLI_HOME = Join-Path $cs ".dotnet"
    $env:NUGET_PACKAGES = Join-Path $cs ".nuget\packages"
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = "1"
    $env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = "1"
    $env:TEMP = Join-Path $cs "tmp"
    $env:TMP = $env:TEMP
    $env:APPDATA = Join-Path $cs "runtime\roaming"
    $env:LOCALAPPDATA = Join-Path $cs "runtime\local"
    $env:WVP_DATA_DIR = Join-Path $cs "runtime\datos"
    $env:WVP_IPC_DIR = Join-Path $cs "runtime\ipc"
    $env:WVP_SERVER_EXE = $server
    $env:WVP_LAUNCH_SERVER = "1"
    $env:WVP_MODULAR_DAO = "1"
    $env:WVP_IPC_ONLY = "1"
    $env:WVP_TUNNEL_PROVIDER = "cloudflare"
    $env:WVP_PORT = "8765"
    $env:WVP_GODOT_EXE = $godot
    $env:CLOUDFLARED_EXE = $cloudflared
    $env:WVP_INSTANCE_ID = "preview"
    foreach ($folder in @($env:DOTNET_CLI_HOME, $env:NUGET_PACKAGES, $env:TEMP, $env:APPDATA, $env:LOCALAPPDATA, $env:WVP_DATA_DIR, $env:WVP_IPC_DIR)) {
        New-Item -ItemType Directory -Force -Path $folder | Out-Null
    }

    Push-Location $herramientas
    try {
        & dotnet build (Join-Path $herramientas "Visor3D.csproj") --no-restore -v:minimal -m:1 -nodeReuse:false -p:GodotSourcePreview=true -p:SkipGodotAssets=true -p:UseAppHost=true -p:SelfContained=false -p:PublishSingleFile=false *> $buildLog
        $buildCode = $LASTEXITCODE
    }
    finally { Pop-Location }
    if ($buildCode -ne 0) { throw "La compilación falló (código $buildCode). Registro: $buildLog" }
    if (-not (Test-Path $exe)) { throw "No se generó el ejecutable del visor. Registro: $buildLog" }

    Start-Process -FilePath $exe -WorkingDirectory $herramientas
}
catch {
    Add-Content -LiteralPath $buildLog -Value ("{0} ERROR {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $_.Exception.Message)
}
