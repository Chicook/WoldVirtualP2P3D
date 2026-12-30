# Resuelve los conflictos de un merge de DevQoderIA SIN crear el merge.
#
# Uso, solo cuando `git merge origin/DevQoderIA` ya está en curso y hay
# conflictos (la rama destino es DevDeepSeekHarnessIA):
#
#   powershell -File .dev/resolver_conflictos_qoder.ps1
#   git commit            # el merge lo confirma el propietario
#
# Política:
# - .dev/.github/workflows es el canónico de esta rama: se conserva.
# - .dev/SubSistemaRTS/.github se retiró en F5-03: se conserva la eliminación.
# - RTS, gestor y módulos se quedan con la versión de esta rama (ya incorporan
#   la semántica "raíz limpia" de DevQoderIA).
# - session.py y su import NO vuelven: son el dropper EtherHiding.
$ErrorActionPreference = 'Stop'

$raiz = (git rev-parse --show-toplevel)
if (-not $raiz) { throw 'No es un repositorio Git' }
Set-Location $raiz

$nuestros = @(
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows/ci.yml',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows/stm_def.yml',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/SubSistemaRTS/ReubicacionDRTSTM.py',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/gestor_entorno.py',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/modulos/entorno.py',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__main__.py',
    'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_reubicacion_drtstm.py'
)

foreach ($ruta in $nuestros) {
    if (Test-Path $ruta) {
        git checkout --ours -- $ruta
        git add $ruta
    }
}

# Workflows legacy del subsistema: esta rama ya los retiró.
git rm -f --quiet 'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/SubSistemaRTS/.github/workflows/ci.yml' 2>$null

# Dropper: fuera aunque DevQoderIA lo reintroduzca.
$session = 'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py'
if (Test-Path $session) {
    git rm -f --quiet $session
}

git add -A
Write-Host 'Conflictos resueltos. Revisa `git status` y confirma el merge con `git commit`.'
