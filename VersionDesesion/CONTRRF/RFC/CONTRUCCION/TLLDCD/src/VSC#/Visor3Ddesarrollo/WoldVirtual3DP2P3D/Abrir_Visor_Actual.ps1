$ErrorActionPreference = "Stop"

$visorRaiz = Split-Path -Parent $PSScriptRoot
$construccion = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\..\..\.."))
$src = Join-Path $construccion "TLLDCD\src"
$python = Join-Path $construccion ".dev\.python\python.exe"
$servidorBlockchain = Join-Path $src "STM_BKCH\stm_bkch1\servidor_oficial.py"
$logsBlockchain = Join-Path $construccion ".dev\CS\runtime\logs"
$logOut = Join-Path $logsBlockchain "blockchain-local-startup.log"
$logErr = Join-Path $logsBlockchain "blockchain-local-startup.err"
$lanzadorActual = Join-Path $visorRaiz "HerraMientas\Abrir_VistaPrevia.ps1"

if (-not (Test-Path -LiteralPath $lanzadorActual)) {
    throw "No se encuentra el lanzador actual del visor: $lanzadorActual"
}

if (-not (Test-Path -LiteralPath $python)) {
    throw "No se encuentra Python local para STM_BKCH: $python"
}
if (-not (Test-Path -LiteralPath $servidorBlockchain)) {
    throw "No se encuentra el servidor local STM_BKCH: $servidorBlockchain"
}

New-Item -ItemType Directory -Force -Path $logsBlockchain | Out-Null

function Test-BlockchainLocal {
    try {
        $estado = Invoke-RestMethod -Uri "http://127.0.0.1:8545/status" -TimeoutSec 2
        return ($estado.servidor -eq "CelebroBlockchainServer-BKSVCB" -and $estado.cadena_valida -eq $true)
    }
    catch {
        return $false
    }
}

if (-not (Test-BlockchainLocal)) {
    Write-Host "Iniciando la blockchain oficial local (puerto 8545)..." -ForegroundColor Cyan
    Start-Process -FilePath $python `
        -ArgumentList @($servidorBlockchain, "--puerto", "8545", "--sin-cuota-ubicacion") `
        -WorkingDirectory $src `
        -WindowStyle Hidden `
        -RedirectStandardOutput $logOut `
        -RedirectStandardError $logErr | Out-Null

    $blockchainLista = $false
    for ($intento = 0; $intento -lt 20; $intento++) {
        Start-Sleep -Milliseconds 500
        if (Test-BlockchainLocal) {
            $blockchainLista = $true
            break
        }
    }

    if (-not $blockchainLista) {
        Write-Warning "La blockchain no respondió en 127.0.0.1:8545. Revisa $logErr. Se abrirá el visor para conservar el diagnóstico."
    }
    else {
        Write-Host "Blockchain local activa; ledger íntegro." -ForegroundColor Green
    }
}
else {
    Write-Host "Blockchain local ya activa; se conserva la instancia existente." -ForegroundColor Green
}

# Reutiliza el arranque vigente del visor C# + Godot; evita abrir la antigua
# escena DAO autónoma que se lanza desde Lanzar_VistaPrevia.bat en esta carpeta.
& $lanzadorActual
