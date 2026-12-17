# Plan de desarrollo · DevQoderIA · 2026-12-04

> Análisis de la deuda técnica registrada en los issues de GitHub
> (Chicook/WoldVirtualP2P3D, 31 abiertos), comparada con el estado medido de
> esta rama tras sincronizarla con `origin/DevQoderIA` (sin merge, `7512dd9b`).
> Sucesor de `PLAN_DESARROLLO_DEVQODERIA_2026-11-30.md`.
> **Este plan no ejecuta nada: cada fase requiere aprobación antes de empezar.**

---

## 1. Mapa de la deuda en GitHub (issues abiertos)

| Cluster | Issues | Núcleo |
|---|---|---|
| **Seguridad activa (P0)** | #186, #183 | Retirada PolinRider/EtherHiding a medias (DT-01…DT-08); `session.py` dropper en el histórico y la punta de DevQoderIA; guard de CI no obligatorio |
| **CI y topología** | #183 (P1), #176 (CG-1…CG-5), #120, #65 | Workflows fuera de la raíz → CI inerte; layout `.github` en debate; `pytest.ini` dividido; ramas sin absorber |
| **Tests y calidad** | #183, #176 (DQ-1/2/9/10), #83, #82, #81, #80, #79 | 81 xfail no estrictos (Stage 1/U4/G4 sin aterrizar); 12 defectos Godot; cobertura 29,89 % global sin mínimos por paquete; 816 avisos F de ruff |
| **Producto 3D / Godot** | #180 (DT3D-01…05), #172, #164, #131, #16 | OnboardingDAO.gd monolítico (~1.620 líneas), UIDs inválidos, examples de phantom_camera, verificación visual pendiente, PCK sin pipeline |
| **Empaquetado y assets** | #90, #87, #15, #183 (P3) | 357 binarios versionados, PNG 26,7 MB, `.git` ~9,1 GB, política LFS sin decidir; zip volátil y fuente no cuentan la misma historia (#186 DT-05) |
| **Módulos heredados** | #146, #143, #140, #122, #101, #85, #76, #69, #66, #48, #26, #1 | IPC por archivos + polling, hardening criptográfico, IPFS real, SMTPLC, configuración LAN IP/puerto |

## 2. Estado medido de DevQoderIA hoy (2026-12-04)

Hechos verificados en el árbol, no supuestos:

1. **P0 · La punta lleva el dropper.** El commit `7512dd9b` (tip sincronizado)
   añade `STM_HRTS/STM_DEF/utils/session.py` (58 líneas, muestra EtherHiding)
   y `import utils.session` en `STM_DEF/__main__.py:23`. Esto **contradice el
   guard propio de la rama** (`tests/STM_test3/test_session_loader_retirado.py`,
   que prohíbe ese import y ese fichero). Windows Defender cuarentena ambos
   ficheros en cada checkout (observado en vivo hoy; también coincide con lo
   registrado en el acta de DevOpenCodeIA del 2026-12-03). Es exactamente el
   P0 de #183 y el primo hermano de #186 DT-03.
2. **CI inerte.** No existe `.github/` en la raíz; los workflows viven en
   `.dev/SubSistemaRTS/.github/workflows/` (`ci.yml`, `stm_def.yml`).
   GitHub Actions no los descubre (#183 P1, #176 CG-1). Además D4 del acta de
   DevOpenCodeIA decide *no* crear `.github` en la raíz: hay decisión cruzada
   pendiente de ratificar.
3. **Deuda DQ-1…DQ-11 de #176 vigente** en lo esencial: 81 xfail no estrictos,
   12 defectos Godot con fecha, PCK ausente en `VSC#/wvp3d.pck` (DQ-3),
   `cache_dir` relativo que exige `-p no:cacheprovider` (DQ-7), sincronizador
   neuronal fuera del verificador (DQ-8), 816 avisos F (DQ-9), fixtures
   `test_user_data` inexistentes (DQ-10).
4. **Colisión de mayúsculas real (nuevo hallazgo de hoy).** El repo versiona a
   la vez `Comunidad/Index.html` (ES) y `Comunidad/index.html` (EN, blob
   antiguo). En Windows solo puede existir uno en disco → cambio "fantasma"
   permanente y checkout inestable. Encaja con el hook de "colisión de
   mayúsculas" pedido en #183 P2.
5. **DQ-11 (reubicaciones del usuario)** sigue pendiente de decisión; los
   movidos observados hoy están preservados en stashes con tag
   (`qoder-20261204-movido-comunidad-devopencodeia`,
   `qoder-20261204-pre-rebase-devqoderia`).
6. **Activos propios de esta rama** que otras no tienen: `.dev/verificar.ps1`,
   puerta/arranque/firma Ed25519 de `STM_DEF`, `ReubicacionDRTSTM.py`,
   sincronizador idempotente de `red_neuronal`, guard del cargador retirado.
   PR #174 sigue con CHANGES_REQUESTED (D1/D6 abiertas).

### Comparación cruzada

- Lo que GitHub registra como deuda **común a todas las ramas** (CI inerte,
  xfail, cobertura, assets) está presente aquí tal cual.
- Lo que GitHub registra como deuda **específica de DevQoderIA** (#183 P0:
  dropper en `7512dd9b`) se confirmó hoy en el árbol: es la única deuda P0
  propia y la primera a cerrar.
- Lo que otras ramas ya cerraron y aquí falta: neutralización del stub
  `transport.py` con comentario bilingüe (DevDevinIA/DevOpenCodeIA), refactor
  de `MainWindow` en partials (DevOpenCodeIA, 4.958→679 líneas), fixes de
  `mainLCSTM.py` (DevChatGPTIA). Llegarán por el merge debatido, no se
  duplican aquí.

## 3. Plan por fases (cada fase: commits solo en DevQoderIA, push tras verde local)

### F0 · Seguridad P0 — neutralizar el dropper en la punta (bloqueante)

Referencia: #183 P0, #186 DT-02/DT-03. Decisión recomendada (la tercera vía
que el propio #183 ofrece): **neutralizar en la punta, conservar el histórico
como evidencia de auditoría, guard permanente**. Sin reescritura de historia.

- [x] Commit que retire `import utils.session` de `__main__.py` y elimine
      `utils/session.py` del árbol. **Desviación registrada:** el guard propio
      (`test_session_py_no_existe`) exige la *ausencia* del fichero, no un
      módulo vacío; se sigue el contrato de la rama (patrón `d32217f2`).
- [x] Verificar: `test_session_loader_retirado.py` verde (3 passed) + puerta
      STM_DEF ABIERTA + suite completa sin regresiones.
- [ ] Registrar la decisión (ES/EN) en la respuesta al PR #174 / issue #183.
- Criterio de cierre: ningún checkout de la punta vuelve a disparar Defender;
      el guard pasa; el histórico sigue intacto para auditoría.

### F1 · Línea base verificable

- [x] Ejecutar suite completa con `-p no:cacheprovider` y `.dev/verificar.ps1`;
      registrar métricas (passed/skipped/xfail/xpassed, cobertura, ruff E9/F821).
      Resultado: 156/1/86/0/0 (285,74 s), cobertura 17 %, ruff 0; WPF rojo
      ambiental declarado en el acta (§5).
- [x] Publicar el estado en `STM_DOC/Desarrollo/` como acta del día.
- Criterio: 0 failed, 0 xpassed inesperados; acta commiteada.

### F2 · Decisión CI y layout `.github` (D4 vs #183)

- [ ] Llevar al debate la contradicción: D4 (no `.github` en raíz) vs #183
      (CI obligatoria con checks requeridos). Opciones: desplegar con
      `gestor_entorno.py github desplegar` solo para release, o mantener
      verificación local como puerta única.
- [x] Mínimo cumplido en local: la puerta STM_DEF (guard del dropper) y el
      sincronizador neuronal corren como puertas bloqueantes de
      `.dev/verificar.ps1` (respeta D4: sin `.github` en raíz).
- Criterio: decisión registrada y primer run verde archivado (si se despliega).

### F3 · Arreglos pequeños de alto valor (DQ-3, DQ-7, DQ-8, colisión de caso)

- [x] Colisión `Index.html`/`index.html` (D6 del PR #174, ratificada con este
      plan): ES → `index.html`, EN → `index_en.html`. Sin referencias al
      nombre exacto en el código; `mainLCSTM.py` escanea el directorio.
- [x] DQ-7: `cache_dir` corregido a `../../../../../.dev/.pytest_cache`
      (relativo al rootdir real = `add_utils`). **Hallazgo:** pytest 9.2 no
      normaliza `cache_dir` y rechaza cualquier `..` (`_join_within`); queda
      documentado en el ini y el flag `-p no:cacheprovider` sigue siendo
      obligatorio hasta que upstream lo arregle.
- [x] DQ-3 (parcial): PCK 2.9.6 real extraído del zip a `VSC#/wvp3d.pck`
      (gitignored). **Hallazgo nuevo:** `VERSION.json` declara
      `9c9439…`/509.257.972 B pero el artefacto real es
      `5d1ddef9…`/508.086.360 B (ni el 2.8.7 coincide). Decisión pendiente:
      actualizar la declaración o localizar el artefacto declarado.
- [x] DQ-8: `sincronizar_red_neuronal.py` (modo comprobación) y puerta
      STM_DEF añadidos como puertas bloqueantes de `.dev/verificar.ps1`.
- Criterio: cada punto con test o comprobación reproducible; sin cambios de
      rutas canónicas (invariante del proyecto).

### F4 · Calidad de tests y estático (DQ-1, DQ-2, DQ-9, #183 P1)

- [x] Triage de los 81 xfail no estrictos: **hecho en s4/s5** (commit
      `a7ab37a9`): 6 contratos ya aterrizados pasan sin marca; xfail por test
      solo en los 19 pendientes. Resto de módulos: decisión por módulo
      pendiente (implementar Stage 1/U4/G4 o retirar con fecha).
- [ ] Re-medir los 12 defectos Godot con PCK exportado (depende de F3/DQ-3).
- [ ] Atacar F403/F405 (6 `import *`) primero; luego F401/F811 por tandas.
- [ ] Cobertura por paquete con baseline versionado (propuesta de mínimos).
- Criterio: reducción medible y registrada de xfail/avisos; ningún verde ciego.

### F5 · Producto 3D (elegir 3 ítems medibles, #183 F6-06 / #180)

- [ ] Candidatos: DT3D-04 (extraer `DialogoOnboarding.gd`/`EstacionesDAO.gd`),
      DT3D-02 (regenerar UIDs), DT3D-01 (retirar examples de phantom_camera).
- [ ] Cada ítem cerrado con captura/test real (escena con ventana, no headless
      para lo visual; quirks del sandbox documentados).
- Criterio: 3 ítems con evidencia visual commiteada.

### F6 · Higiene y assets (#183 P3, #90, #15)

- [ ] Decidir migración LFS con la política `POLITICA_ASSETS_2026-12-02.md`.
- [ ] Link checker para las 85 referencias históricas del README.
- [ ] Resolver DQ-11 con el usuario (stashes con tag disponibles).
- Criterio: decisión escrita + primer barrido medido (antes/después en MB).

## 4. Qué NO hace este plan

- No mergea ramas, no reescribe historia, no restaura nada de la cuarentena
  de Defender, no toca los ficheros reubicados por el usuario.
- No duplica trabajo ya hecho en otras ramas (MainWindow partials, fixes
  mainLCSTM): entra por el merge debatido cuando se ratifique.
- No publica releases ni bumps de versión.

## 5. Evidencia reproducible del estado de hoy

```bash
git log --oneline -3                                   # 7512dd9b en la punta
git show 7512dd9b --stat                               # dropper + import
grep -n "import utils.session" \
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__main__.py
git ls-files "VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/" | grep -i "^.*index.html$"
ls .github                                             # inexistente → CI inerte
```