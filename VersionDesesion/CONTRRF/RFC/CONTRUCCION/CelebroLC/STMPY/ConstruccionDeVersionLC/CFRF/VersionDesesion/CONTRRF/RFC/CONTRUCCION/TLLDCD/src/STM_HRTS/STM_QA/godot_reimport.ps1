<#
.SYNOPSIS
    Prepara la caché de clases globales de Godot 4.7.2 (.godot/global_script_class_cache.cfg)
    en src/MTBGT/WoldVirtualP2P3D para desbloquear PhantomCameraHost y exporta opcionalmente el .pck.
#>
[CmdletBinding()]
param(
    [string]$GodotExe = "",
    [string]$ProjectPath = "",
    [string]$ExportPckPath = "",
    [string]$Preset = "WindowsDesktop"
)

$ErrorActionPreference = 'Stop'

$srcRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$construccion = (Resolve-Path (Join-Path $srcRoot '..\..')).Path
if ([string]::IsNullOrWhiteSpace($ProjectPath)) {
    $ProjectPath = Join-Path $srcRoot 'MTBGT\WoldVirtualP2P3D'
}
$ProjectPath = (Resolve-Path $ProjectPath).Path

if ([string]::IsNullOrWhiteSpace($GodotExe)) {
    $candidatos = @(
        $env:WVP_GODOT_EXE,
        (Join-Path $construccion '.dev\CS\runtime\Godot\Godot_v4.7.2-stable_win64.exe'),
        (Join-Path $construccion '.dev\rebuild287\runtime\Servidor3D\Godot_v4.7.2-stable_win64.exe'),
        (Join-Path $srcRoot 'VSC#\Servidor3D\Godot_v4.7.2-stable_win64.exe')
    )
    foreach ($c in $candidatos) {
        if (-not [string]::IsNullOrWhiteSpace($c) -and (Test-Path -LiteralPath $c -PathType Leaf)) {
            $GodotExe = $c
            break
        }
    }
}

if ([string]::IsNullOrWhiteSpace($GodotExe) -or -not (Test-Path -LiteralPath $GodotExe -PathType Leaf)) {
    throw "No se encontró Godot_v4.7.2-stable_win64.exe. Especifica -GodotExe o WVP_GODOT_EXE."
}

$construccionRoot = $construccion
$roamingTemplates = Join-Path $construccionRoot '.dev\CS\runtime\roaming'
if (-not (Test-Path (Join-Path $roamingTemplates 'Godot\export_templates\4.7.2.stable'))) {
    $altRoaming = Join-Path $construccionRoot '.dev\codex\builds\DAOLCDMWoldVirtualP2P3Dv2.9.6\profile\roaming'
    if (Test-Path (Join-Path $altRoaming 'Godot\export_templates')) {
        $roamingTemplates = $altRoaming
    }
}
if (Test-Path (Join-Path $roamingTemplates 'Godot\export_templates')) {
    $env:APPDATA = $roamingTemplates
}
$localCache = Join-Path $construccionRoot '.dev\CS\runtime\localappdata'
New-Item -ItemType Directory -Path $localCache -Force | Out-Null
$env:LOCALAPPDATA = $localCache

$godotDir = Join-Path $ProjectPath '.godot'
$cacheFile = Join-Path $godotDir 'global_script_class_cache.cfg'
New-Item -ItemType Directory -Path $godotDir -Force | Out-Null

# Si la caché falta o no incluye PhantomCameraHost, sembrar escaneando class_name y validar con --import
$necesitaSemilla = -not (Test-Path -LiteralPath $cacheFile)
if (-not $necesitaSemilla) {
    $contenido = Get-Content -LiteralPath $cacheFile -Raw -ErrorAction SilentlyContinue
    if ([string]::IsNullOrWhiteSpace($contenido) -or $contenido -notmatch 'PhantomCameraHost') {
        $necesitaSemilla = $true
    }
}

if ($necesitaSemilla) {
    $backupCache = Join-Path $construccionRoot '.dev\build\exportproj3\.godot\global_script_class_cache.cfg'
    if (Test-Path -LiteralPath $backupCache) {
        Copy-Item -LiteralPath $backupCache -Destination $cacheFile -Force
        Write-Host "[godot_reimport] Caché base copiada desde exportproj3."
    } else {
        Write-Host "[godot_reimport] Escaneando class_name en $ProjectPath..."
        $entries = New-Object System.Collections.Generic.List[string]
        Get-ChildItem -Path $ProjectPath -Recurse -Filter *.gd | Sort-Object FullName | ForEach-Object {
            $rel = $_.FullName.Substring($ProjectPath.Length).TrimStart('\', '/').Replace('\', '/')
            if ($rel.StartsWith('.godot/')) { return }
            $lines = Get-Content -LiteralPath $_.FullName -TotalCount 40 -ErrorAction SilentlyContinue
            $className = ""
            $baseClass = "RefCounted"
            $isTool = "false"
            foreach ($line in $lines) {
                if ($line -match '^@tool\b') { $isTool = "true" }
                elseif ($line -match '^extends\s+([A-Za-z0-9_."]+)') { $baseClass = $Matches[1].Trim('"') }
                elseif ($line -match '^class_name\s+([A-Za-z0-9_]+)') { $className = $Matches[1] }
            }
            if (-not [string]::IsNullOrWhiteSpace($className)) {
                $entries.Add("{`n`"base`": &`"$baseClass`",`n`"class`": &`"$className`",`n`"icon`": `"`",`n`"is_abstract`": false,`n`"is_tool`": $isTool,`n`"language`": &`"GDScript`",`n`"path`": `"res://$rel`"`n}")
            }
        }
        $cfgText = "list=[" + ($entries -join ", ") + "]`n"
        [System.IO.File]::WriteAllText($cacheFile, $cfgText, [System.Text.UTF8Encoding]::new($false))
    }
}

function Invoke-Godot {
    param([string[]]$ArgsList)
    $outFile = [System.IO.Path]::GetTempFileName()
    $errFile = [System.IO.Path]::GetTempFileName()
    try {
        $proc = Start-Process -FilePath $GodotExe -ArgumentList $ArgsList -NoNewWindow -Wait -PassThru -RedirectStandardOutput $outFile -RedirectStandardError $errFile
        $lines = @()
        if (Test-Path $outFile) { $lines += Get-Content -LiteralPath $outFile -ErrorAction SilentlyContinue }
        if (Test-Path $errFile) { $lines += Get-Content -LiteralPath $errFile -ErrorAction SilentlyContinue }
        return @{ Output = $lines; ExitCode = $proc.ExitCode }
    } finally {
        Remove-Item -LiteralPath $outFile,$errFile -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "[godot_reimport] Ejecutando importación headless en $ProjectPath..."
$imp = Invoke-Godot @('--headless', '--path', $ProjectPath, '--import')
$imp.Output | Select-Object -Last 20 | ForEach-Object { Write-Host $_ }
if ($imp.ExitCode -ne 0) {
    throw "Godot --headless --import falló con código $($imp.ExitCode)"
}

$cacheOk = (Test-Path -LiteralPath $cacheFile) -and ((Get-Content -LiteralPath $cacheFile -Raw) -match 'PhantomCameraHost')
if (-not $cacheOk) {
    throw "No se generó global_script_class_cache.cfg con PhantomCameraHost en $cacheFile"
}
Write-Host "[godot_reimport] OK: PhantomCameraHost registrado en $cacheFile"

if (-not [string]::IsNullOrWhiteSpace($ExportPckPath)) {
    $outDir = Split-Path -Parent $ExportPckPath
    if (-not [string]::IsNullOrWhiteSpace($outDir)) {
        New-Item -ItemType Directory -Path $outDir -Force | Out-Null
    }
    Write-Host "[godot_reimport] Exportando PCK ($Preset) -> $ExportPckPath..."
    $exp = Invoke-Godot @('--headless', '--path', $ProjectPath, '--export-pack', $Preset, $ExportPckPath)
    $exp.Output | Select-Object -Last 25 | ForEach-Object { Write-Host $_ }
    if ($exp.ExitCode -ne 0) {
        throw "Godot --export-pack falló con código $($exp.ExitCode)"
    }
    if (-not (Test-Path -LiteralPath $ExportPckPath) -or (Get-Item -LiteralPath $ExportPckPath).Length -le 0) {
        throw "El archivo .pck exportado no existe o está vacío: $ExportPckPath"
    }
    $sizeMb = [Math]::Round((Get-Item -LiteralPath $ExportPckPath).Length / 1MB, 2)
    Write-Host "[godot_reimport] OK: PCK exportado ($sizeMb MB) en $ExportPckPath"
}
