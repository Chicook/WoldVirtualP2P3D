# Plan de desarrollo · `DevQoderIA` · jornada 2026-12-30

**Fecha de jornada:** 30 de diciembre de 2026
**Rama de trabajo:** `DevQoderIA` (`254fac31`, al día con `origin/DevQoderIA`) — todo commit de esta jornada va solo a `DevQoderIA`; push tras verificación local en verde.
**Materia analizada:**
- Ramas `DevQoderIA` y `DevOpenCodeIA` (investigación a fondo: divergencia, merges, contenido peligroso).
- PR [#190](https://github.com/Chicook/WoldVirtualP2P3D/pull/190) — «Resumen de desarrollo · DevQoderIA — 2026-12-04». Base `DevOpenCodeIA` ← cabeza `DevQoderIA`.
- PR [#242](https://github.com/Chicook/WoldVirtualP2P3D/pull/242) — «Merge abierto y llamada a la comunidad — 2026-12-15». Base `DevQoderIA` ← cabeza `DevOpenCodeIA` (dirección inversa).
- Issue [#277](https://github.com/Chicook/WoldVirtualP2P3D/issues/277) — deuda técnica 2026-12-29 (`DevTraeIA`).
- PR [#272](https://github.com/Chicook/WoldVirtualP2P3D/pull/272) — propuesta de merge `DevGithubCopilot` ← `DevDeepSeekHarnessIA`.
- Discussion [#278](https://github.com/Chicook/WoldVirtualP2P3D/discussions/278) — cierre de jornada 2026-12-29 (`DevTraeIA`).
- Release [v2.9.12.5](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.5) — destino del respaldo *«separa el polvo de la paja»*.
- Modificación pedida por el dueño: pesos neuronales de `TLLDCD/src/STM_CH/PSNRL` **efímeros** (viven solo durante la sesión; antes de borrarse se vuelcan a RAM/VRAM y generan un `.md` explicativo en lenguaje natural).

> **Alcance duro:** solo `E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src` y solo la rama `DevQoderIA`. Este plan **no ejecuta merges, no cierra PRs/issues, no toca otras ramas, no cambia versión ni release** y **no sube ni borra nada sin confirmación explícita del dueño** (§10 y §11).
> Anclaje: toda cifra de este documento está **medida hoy sobre el árbol real y contra GitHub**, no copiada de documentos previos.

---

## 1. Resumen ejecutivo del análisis

1. **`DevQoderIA` está al día con su remoto**: `HEAD = origin/DevQoderIA = 254fac31` (30-12 11:00, commit automático del host `addev`). El último commit de trabajo real anterior es `01bfd8b5` (21-12).
2. **`DevQoderIA` y `DevOpenCodeIA` están divergidas**: merge-base `74503cc1`; `DevQoderIA` va **257 commits por delante** y **164 por detrás** de `origin/DevOpenCodeIA` (`6558555a`, 18-12). El diff de tres puntos es de **8.256 ficheros, +89.258 / −2.044.854** — coincide con lo que reporta la API del PR #190: es la foto de dos líneas separadas, no un parche de una función.
3. **PR #190: se conserva como informe, NO se integra.** Es un PR de *informe/debate* (base `DevOpenCodeIA` ← cabeza `DevQoderIA`), abierto el 04-12, `OPEN · CONFLICTING · DIRTY`, actualizado hoy `2026-12-30T10:00:07Z` porque el auto-commit `254fac31` empujó la cabeza. Los commits del informe del 04-12 (`eb63ab0a`, `138b3a3c`, `ad01c903`, …) **siguen siendo ancestros de `HEAD`** y su trabajo sigue vigente en la rama. Integrarlo hoy arrastraría 257 commits de divergencia contra una base que se movió 164 commits: cerrarlo o fusionarlo no es de esta jornada ni de esta rama.
4. **`DevOpenCodeIA` no es «la rama atrasada»**: recibió merges de otras líneas (`#258` DevDevinIA, `#257` DevCursorIA, `#256`/`#255` DevTraeIA, `#228`, `#196`, `#194`, `#193`, …) hasta el 18-12. **Sigue conteniendo el dropper** `STM_HRTS/STM_DEF/utils/session.py` (verificado hoy con `git cat-file`: existe en `origin/DevOpenCodeIA`, ausente en `DevQoderIA`). Regla: **jamás re-aceptar ese archivo**.
5. **Issue #277 es deuda de `DevTraeIA`, no nuestra**: sus marcadores (`VigilanteSaludTunel`, `CadenaSenales`, `_tunelModoDegradado`) **no existen en fuentes** de `DevQoderIA` (solo aparecen dentro de DLL/PDB compilados en `HerraMientas/bin|obj`, que además son polvo de limpieza). Se mantiene **abierta**, sin acción desde esta rama; se toma su lección (cascada de 378 diagnósticos del IDE = falsos positivos; la verdad la da el `dotnet build` real).
6. **PR #272 es ajeno** (`DevGithubCopilot` ← `DevDeepSeekHarnessIA`): `OPEN · MERGEABLE · CLEAN`, 8.564 ficheros, +3.928.549 / −4.043; 28-12. Ni propuesta para `DevQoderIA` ni asunto de esta rama: sin acción.
7. **Discussion #278** es el cierre de jornada del 2026-12-29 de `DevTraeIA` (0 comentarios): guía de estilo bilingüe ES+EN para un cierre de jornada, pero publicar es una acción externa y queda **pendiente de confirmación** (§11).
8. **PSNRL efímero: implementado, cableado y probado** (§9). Módulo nuevo `STM_CH/STM_herramientas/pesos_efimeros.py`, 8 ficheros cableados (principal CLI + `celebro_3D`/puente Godot + refuerzo), 7 tests nuevos. Al cerrar sesión: vuelca a RAM (registro verificado con huella SHA-256), intenta VRAM (honesto: sin backend GPU dice «NO disponible» con motivo, nunca simula), escribe un `.md` en lenguaje natural **fuera** de PSNRL y solo entonces vacía PSNRL. El ledger nunca se borra (H1 intacto).
9. **Verificación local**: `tests/STM_test1` → **72 passed, 10 xfailed, 0 failed** tras el cierre de F6 (§13.2; antes 70 passed, 10 xfailed y 1 fallo preexistente por XPASS estricto en `test_config_red.py`, triado y resuelto el 30-12). `py_compile` OK en los 10 ficheros. Smoke de cableado en directorios temporales: OK (§13).
10. **Respaldo y limpieza «separa el polvo de la paja» → release v2.9.12.5**: **ejecutado el 30-12** con confirmación del dueño (resultados medidos en §13.1): 19 volúmenes zip (~27,2 GiB) subidos y verificados 19/19 en el tag, y polvo borrado del directorio. Este punto resume el plan previo a la ejecución; el estado real está en §13.1.
11. **`DevTraeIA_rebase_test` (instrucción de merge recibida el 30-12): veredicto NO-MERGE y rama eliminada** (§7-bis). Su árbol tiene **3 ficheros** (`.gitignore` y dos `.gitignore` de `lucia3D`) frente a 4.742 de `DevQoderIA`; frente al merge-base `74503cc1` **borra 10.135 ficheros / −3.383.576 líneas** y solo añade 3 líneas de `.gitignore` que `HEAD` ya tiene (líneas 361–362); además su `.gitignore` es una variante vieja que regresaría entradas de `HEAD`. `git merge-tree` sale con código 1 (conflictos modify/delete en cascada). No aporta nada y fusionarla vaciaría el repositorio, así que **se descartó el merge**; la rama (remota, local y su worktree temporal `wvp_prep`) se eliminó el 30-12, y todo el trabajo queda en `DevQoderIA`.

---

## 2. Estado medido de ramas y artefactos (2026-12-30)

| Ref | SHA | Fecha | Nota |
|---|---|---|---|
| `origin/DevQoderIA` (= rama activa) | `254fac31` | 2026-12-30 11:00 | `addev` (auto-commit del host); HEAD local idéntico |
| `origin/DevOpenCodeIA` | `6558555a` | 2026-12-18 14:53 | Merge PR #258 (`DevDevinIA`) |
| `origin/DevTraeIA` | `19614c30` | 2026-12-29 13:35 | cierre de jornada 29-12 (Discussion #278) |
| `origin/DevDeepSeekHarnessIA` | `d3751768` | 2026-12-28 23:52 | cabeza del PR #272 |
| `origin/DevGithubCopilot` | `8894d19d` | 2026-12-28 23:51 | base del PR #272 |
| `origin/DevDevinIA` | `425d43c3` | 2026-12-23 15:52 | — |
| `origin/DevCursorIA` | `789c492b` | 2026-12-18 14:50 | — |
| `origin/DevTraeIA_rebase_test` | `2c73a338` | 2026-12-29 10:03 | resto de herramienta (`wvp_prep`), árbol de 3 ficheros; veredicto NO-MERGE §7-bis; **eliminada el 30-12 (remota, local y worktree)** |
| merge-base `DevQoderIA ↔ DevOpenCodeIA` | `74503cc1` | 2026-12-12 | — |

| Artefacto | Estado | Números |
|---|---|---|
| PR #190 | `OPEN · CONFLICTING · DIRTY` | base `DevOpenCodeIA` ← `DevQoderIA` · 8.256 ficheros · +89.258 / −2.044.854 · creado 04-12 · actualizado 30-12 10:00Z |
| PR #242 | `OPEN · CONFLICTING · DIRTY` | base `DevQoderIA` ← `DevOpenCodeIA` · 6.683 ficheros · +35.319 / −2.937.852 · actualizado 18-12 |
| PR #272 | `OPEN · MERGEABLE · CLEAN` | base `DevGithubCopilot` ← `DevDeepSeekHarnessIA` · 8.564 ficheros · +3.928.549 / −4.043 · actualizado 28-12 22:52Z |
| Issue #277 | `OPEN` | deuda técnica 2026-12-29 `DevTraeIA` (etiquetas `DeudaTegnica`, `seguridad`, `godot`, `lucIA`, `prototype`, `priority-high`, `enhancement`, `network`, `Optimización`) |
| Discussion #278 | 0 comentarios | cierre de jornada 29-12 `DevTraeIA`, categoría «Show and tell» |
| Release v2.9.12.5 | publicada 23-12 13:15Z | 3 assets: `release.json` 604 B, `SHA256SUMS` 175 B, `WoldVirtualP2P3Dv2.9.12.5.exe` 819.613.615 B |

Divergencia medida hoy:

```
git rev-list --left-right --count origin/DevOpenCodeIA...HEAD
  => 164   257          (164 solo en DevOpenCodeIA · 257 solo en DevQoderIA)
git rev-list --count 74503cc1..origin/DevOpenCodeIA
  => 164
git diff --shortstat origin/DevOpenCodeIA...HEAD
  => 8256 files changed, 89258 insertions(+), 2044854 deletions(-)
```

Merges en `DevOpenCodeIA` desde el merge-base (últimos, `git log --merges`):

```
6558555a 2026-12-18 Merge pull request #258 from Chicook/DevDevinIA
a49fc794 2026-12-18 Merge pull request #257 from Chicook/DevCursorIA
789c492b 2026-12-18 Merge pull request #256 from Chicook/DevTraeIA_merge_DevOpenCodeIA
832e7c2c 2026-12-18 Merge pull request #255 from Chicook/DevTraeIA_preRebase_2026-12-18
ca599eb5 2026-12-18 merge(prep): integrar DevOpenCodeIA en DevTraeIA (preparado para debatir, sin fusionar)
b589cfc3 2026-12-12 Merge pull request #228 from Chicook/revert-199-DevDevinIA
c1c01019 2026-12-07 Merge pull request #194 from Chicook/swarm-merger-0b232c53
6c8eba8c 2026-12-07 Merge pull request #193 from Chicook/swarm-dev-org-72c6cfd0
```

---

## 3. Análisis 1 — PR #190: ¿integración o informe?

**Qué es.** PR de *informe/debate* abierto el 2026-12-04 con el cuerpo bilingüe «Resumen de desarrollo · DevQoderIA — 2026-12-04» (con fragmentos de código e invitación a revisar antes de aprobar un merge). Su cabeza es la propia rama viva `DevQoderIA`: por eso «crece» cada vez que trabajamos en ella (la API lista 100 commits — tope de página de `gh` — con `eb63ab0a`…`ad01c903` del bloque del 04-12; el total real ahead es 257).

**Qué cambios siguen vigentes.** Verificado: los commits del informe del 04-12 (`eb63ab0a` retirada del dropper, `138b3a3c` merge de DevOpenCodeIA, `ad01c903` resumen) son **ancestros de `HEAD`**. Aquello que anunciaba el informe y sigue en la rama:
- dropper `STM_HRTS/STM_DEF/utils/session.py` **ausente** en `DevQoderIA` (y ausente en la lista de archivos de fuentes);
- `STM_PRESENCIA` (núcleo PoP zero-trust), gestor de deuda, `GestorCachePytestDQ7`, API real de ENRN, puertas fail-closed, guardianes de `.dev` y series de tests — presentes en el árbol actual.

**¿Requiere integración?** **No.** Motivos medidos:
1. El PR no es un parche acotado: su diff de tres puntos son 8.256 ficheros con −2.044.854 líneas, casi todo *borrados* de ficheros que solo existen en `DevOpenCodeIA`, porque la base se quedó en el 12-12. Fusionarlo sería un mega-merge de dos líneas divergidas, decisión del dueño en su debate, no de esta jornada.
2. Su función es documental (informe + debate); el estado `CONFLICTING/DIRTY` no degrada el árbol de `DevQoderIA`, que es donde vive el trabajo.
3. El PR inverso #242 (`DevOpenCodeIA` → `DevQoderIA`, del 15-12) está igualmente obsoleto (foto del 18-12) y tampoco procede tocarlo hoy.

**Decisión del plan:** **conservar #190 como informe** (no mergear, no cerrar, no comentar sin confirmación del dueño). Si el dueño quiere refrescarlo al final de la jornada, se hará como comentario bilingüe ES+EN gated (§11).

---

## 4. Análisis 2 — `DevOpenCodeIA` a fondo

- **Viva pero ajena**: 164 commits desde `74503cc1`, con merges de `DevDevinIA`, `DevCursorIA` y `DevTraeIA` (PRs #255–#258 del 18-12) y merges previos (#228 reversión de #199, #194, #193, #196, …).
- **Contenido peligroso vigente**: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py` **sigue existiendo** en `origin/DevOpenCodeIA` (`git cat-file -e` OK) y **no existe** en `DevQoderIA`. Cualquier integración futura desde esa rama debe excluirlo (existe ya un guard de pre-commit y un test de seguridad en `DevQoderIA` contra ese fichero).
- **Qué necesitamos de ella hoy**: nada. El PSNRL efímero es trabajo propio de `DevQoderIA` sobre ficheros que ya están en nuestra rama. No hay cherry-pick ni dependencia.
- **Riesgo de tocarla**: alto (2 millones de líneas de diferencia, más el dropper). **No se toca.** Cualquier merge entre líneas es decisión del dueño en los debates (#190/#242) y no forma parte de este plan.

---

## 5. Análisis 3 — Issue #277 (deuda técnica `DevTraeIA` 2026-12-29)

- **Contenido** (leído hoy): deuda de la jornada `DevTraeIA` — TT-18 residual (el estado de salud del túnel no persiste), TT-17 (runner del Servidor), gossip de la cadena de señales sin verificar en red real, claves ECDSA efímeras por sesión, watchdog sin backoff/disyuntor, y la **cascada de 378 diagnósticos del IDE** como falso positivo (96 % CS0103; causa raíz 18 CS0234; `dotnet build` real 0 errores / 167 de 167 tests).
- **Pertenencia**: sus marcadores de código (`VigilanteSaludTunel`, `CadenaSenales`, `_tunelModoDegradado`) **no están en fuentes de `DevQoderIA`** — pertenece a la línea `DevTraeIA`.
- **Acción**: **ninguna** desde `DevQoderIA`; se mantiene abierta para su dueño. **Lección que sí aplicamos**: no fiarse de cascadas de diagnósticos de IDE/compilación sin medir el build real (la misma disciplina de honestidad que aplicamos en §9 al VRAM: no se anuncia un envío que no ha ocurrido).

---

## 6. Análisis 4 — PR #272 (propuesta de merge ajena)

- Cabeza `DevDeepSeekHarnessIA` `d3751768` (28-12 23:52) → base `DevGithubCopilot` `8894d19d` (28-12 23:51).
- Estado: `OPEN · MERGEABLE · CLEAN`, 8.564 ficheros, +3.928.549 / −4.043, actualizado 28-12 22:52Z.
- **No nos afecta ni es una propuesta para `DevQoderIA`**: es el par de otras dos ramas. Aunque GitHub lo marque fusionable, el tamaño del diff (millones de líneas añadidas) indica contenido masivo añadido que la decisión de sus dueños debe valorar. **Sin acción.**

---

## 7. Análisis 5 — Discussion #278 (cierre de jornada `DevTraeIA` 2026-12-29)

- Título: «[ES/EN] Cierre de jornada 2026-12-29 — Trabajador IA: DevTraeIA — señales P2P firmadas, cierre TT-13/15/18 y cascada de 378 diagnósticos del IDE»; 0 comentarios; autor `Chicook`; creada 29-12 13:00Z.
- Estructura: ficha técnica, lecciones con código, invitación a participar (PR #203, issue #277, prueba en red real), cierre ético («no se ha fusionado nada»).
- **Uso para nosotros**: plantilla de estilo bilingüe ES+EN si el dueño decide publicar un cierre de jornada de `DevQoderIA`. **No se publica nada hoy** sin confirmación.

---

## 7-bis. Ampliación 30-12 — `DevTraeIA_rebase_test`: instrucción de merge y veredicto (NO-MERGE, rama eliminada)

**Instrucción recibida (dueño, 30-12):** «haz un merge hacia tu rama (`DevQoderIA`) de esta rama sin conflictos y borra esta rama después; que `DevTraeIA_rebase_test` quede en `DevQoderIA`; tómalo como información adicional y añade las mejoras necesarias al plan de hoy».

**Qué es realmente la rama (medido antes de fusionar):**

| Medida | `DevQoderIA` (`9298f9b5`) | `origin/DevTraeIA_rebase_test` (`2c73a338`) |
|---|---|---|
| Ficheros en el árbol | 4.742 | **3** (`.gitignore`, `lucia3D/.gitignore`, `lucia3D/LcshLucIA/.gitignore`) |
| Diff vs merge-base `74503cc1` | — | **10.135 borrados, 1 modificación, 0 altas: +3 / −3.383.576 líneas** |
| `.gitignore` vs `HEAD` | blob `847ffe71` (contiene `STM_DEF/estado/` y `STM_DEF/cuarentena/` en líneas 361–362) | blob `b1850803` (variante **vieja**: esas 3 líneas coinciden, pero le faltan entradas que `HEAD` ya tiene → regresión y conflicto) |
| `git merge-tree --write-tree HEAD 2c73a338` | — | **exit 1**, ~2.092 líneas de conflicto modify/delete; borraría miles de ficheros de `DevQoderIA` |

- Historia: `a97a4b33` (18-12, rebase de `DevTraeIA` sobre el merge-base `74503cc1`) + tres commits automáticos `addev` del 29-12 10:02–10:03 (`eb6663ea` −3.515 ficheros, `411e0399` −221, `2c73a338` −289) que **vacían el árbol dejando solo 3 `.gitignore`**. El worktree local donde vivía estaba en `C:/Users/User/AppData/Local/Temp/wvp_prep` (herramienta de preparación), limpio, con 4 ficheros.
- Su único cambio diferencial frente a `74503cc1` (las 3 líneas de `.gitignore` sobre estado HMAC/cuarentena de `STM_DEF`) **ya está en `HEAD`**; no hay ninguna mejora que rescatar.

**Veredicto: NO-MERGE.** Un merge (aunque «sin conflictos» no lo sería — exit 1) vaciaría `DevQoderIA` y no aporta ni una línea nueva. Ninguna de sus 3 rutas es fuente, test ni documentación. No se hace merge ni cherry-pick.

**Eliminación ejecutada (autorizada explícitamente por el dueño al nombrar la rama):**
1. `git push origin --delete DevTraeIA_rebase_test` → remoto: `- [deleted] DevTraeIA_rebase_test`.
2. `git worktree remove C:/Users/User/AppData/Local/Temp/wvp_prep` (limpio) + `git worktree prune` → solo queda el worktree `E:/WoldVirtualP2P3D [DevQoderIA]`.
3. `git branch -D DevTraeIA_rebase_test` (era `2c73a338`) → sin refs locales ni remotas de la rama.

**Recuperación si hiciera falta:** `2c73a338` sigue en el reflog local durante el periodo de gracia de git; se podría republicar con `git push origin 2c73a338:refs/heads/DevTraeIA_rebase_test` (no recomendado: es un artefacto roto).

**Mejoras que sí aporta esta ampliación al plan:** (a) queda como caso de estudio la regla de higiene **«antes de fusionar una rama por su nombre, medir su árbol (`ls-tree | wc -l`) y su `merge-tree`»** — un nombre «rebase» no garantiza contenido útil; (b) refuerza la decisión de no tocar ramas ajenas de `DevTraeIA` y de mantener el trabajo solo en `DevQoderIA`; (c) el backlog (§8 F6) gana un punto: revisar periódicamente worktrees temporales huérfanos en `%TEMP%` y ramas `*_test`.

---

## 8. Plan por fases

| Fase | Objetivo | Estado hoy |
|---|---|---|
| **F0** | Evidencia: ramas, PRs, issue, discussion, release; mediciones reproducibles (§2, §12) | **Hecha** |
| **F1** | Este plan en `STM_DOC/Otros_documentos/` | **Hecha** (este documento) |
| **F2** | PSNRL efímero: módulo, cableado principal + `celebro_3D`, tests, H1 intacto (§9) | **Hecha y verificada** |
| **F2-bis** | Ampliación: `DevTraeIA_rebase_test` — analizar, veredicto NO-MERGE y eliminar la rama (§7-bis) | **Hecha** (rama eliminada en remoto, local y worktree) |
| **F3** | Respaldo y limpieza «separa el polvo de la paja» → release v2.9.12.5 (§10) | **Hecha** (resultados en §13.1) |
| **F4** | Verificación local (`pytest tests/STM_test1`, `py_compile`, smoke de cableado) | **Hecha** (resultados en §13) |
| **F5** | Commit y push de esta jornada **solo a `DevQoderIA`** (sin subir `informes_psnrl/` ni temporales) | **Hecha al cierre** (ver `git log -1`) |
| **F6** | Backlog de próximas jornadas | **Ejecutado 30-12** lo que no requiere escritos externos (§13.2); ítems 5 y 6 siguen pendientes del dueño |

**F6 — Backlog (estado al cierre del 30-12, detalle en §13.2):**
1. ✅ **Hecho**: `src/STM_CH/informes_psnrl/.gitignore` ignora `*` salvo `.gitignore` (la salida runtime del cierre efímero deja de ser rastreable). El `.gitignore` raíz no se toca (fuera de alcance).
2. ✅ **Hecho**: test de integración `tests/STM_test1/test_psnrl_efimeros.py::test_orquestador_inicializar_marca_sesion_y_cerrar_vacia_psnrl` — `mainLCSTM.OrquestadorSistemaLucIA.inicializar_subsistemas()` → marca `_sesion_activa.json` con el `sesion_id`; `cerrar_sistema()` → vuelca a RAM/VRAM, deja el `.md` fuera de PSNRL y vacía PSNRL. Hermético (stubs de blockchain/P2P/voz/SBSTM; PSNRL e informes en `tmp_path`).
3. ✅ **Hecho**: triaje xfail de `test_config_red.py::test_chunkmanager_y_sonda_no_repiten_el_literal_del_motor`: el XPASS estricto era legítimo (`ChunkManager.gd` usa `Red.PUERTO_WS`/`Red.PUERTO_BEACON`, declarados en `Red.gd`); se retira el `xfail` y se fecha en comentario (2026-12-30). Los otros 5 tests U4 siguen `xfail`: `VSC#/Nucleo/RedP2P/ConfigRed.cs` aún no existe.
4. ✅ **Hecho en §10**: 7 JSON `pesos_runtime_lucia_*.json` de `SBSTM/STM_CH/PSNRL` respaldados en `polvo_20261230_pck_raiz_part01.zip` y borrados.
5. ⏳ **Pendiente de confirmación explícita del dueño**: comentario bilingüe ES+EN de cierre en PR #190 (acción externa; no ejecutado).
6. ⏳ **Ajeno a esta rama**: debate de merges `DevQoderIA ↔ DevOpenCodeIA` (PRs #190/#242) cuando el dueño lo indique.
7. ✅ **Revisado (solo lectura)**: `git worktree list` → único worktree `E:/WoldVirtualP2P3D [DevQoderIA]`; ramas locales `*test*` → ninguna; `git ls-remote --heads origin "*test*"` → vacío. No hay residuos que retirar.

---

## 9. Diseño técnico — PSNRL efímero (implementado hoy)

### 9.1 Regla del dueño (30-12)

> Los pesos neuronales de `TLLDCD/src/STM_CH/PSNRL` solo están disponibles mientras la sesión está activa; al cerrar sesión se borran. Antes de borrarse se envían a **VRAM y RAM** y dan como respuesta un **`.md` explicativo en lenguaje natural** de lo que procesaron.

### 9.2 Módulo núcleo: `STM_CH/STM_herramientas/pesos_efimeros.py` (nuevo)

Solo stdlib en el nivel de módulo (numpy/torch/cupy son opcionales dentro de funciones), de modo que puede cargarse por ruta desde `celebro_3D` sin chocar con su propio paquete `STM_CH`.

| API | Efecto |
|---|---|
| `activar_sesion(psnrl_dir=None, sesion_id="", modelo="")` | Escribe la marca `_sesion_activa.json` (sesión, inicio, pid, modelo) en PSNRL y fija el inicio en memoria. |
| `sesion_activa(psnrl_dir=None)` | Lee la marca si existe. |
| `ultimo_envio_ram()` | Metadatos del último envío a RAM (clave, bytes, sha256, nº registros; sin el contenido). |
| `cerrar_sesion_efimera(psnrl_dir=None, informes_dir=None, motivo=..., sesion_id="", extra=None)` | Núcleo del cierre. **Nunca lanza.** Devuelve `{ok, psnrl, motivo, sesion_id, archivos, bytes, eliminados, errores, informe, ram, vram, …}`. |

**Flujo de `cerrar_sesion_efimera`** (en este orden):
1. Lee y resume cada archivo de PSNRL **antes** de borrar nada:
   - `.npz` → media/mín/máx de los pesos; si son 50 valores (5 capas × 10), media de cada capa (`ENRN, RF_EN, RF_SL, RNP, SLRN`), capa de más y de menos peso;
   - `memoria_*.json` → nº de turnos, tono dominante, valencia media, última pregunta;
   - `perfil_usuario.json`, marca de sesión, checkpoints con `etiqueta`/`neuronas`/`deriva` → frase en español;
   - `.pkl` → se describe **sin desempacar** (no se ejecuta pickle de binarios no confiables).
2. **RAM**: registro en memoria del proceso con los bytes de todos los archivos, huella SHA-256 global y pesos decodificados (`MAX_ENVIOS_RAM = 8` registros).
3. **VRAM**: intenta `torch.cuda` y luego `cupy`; **honesto por construcción** — si no hay backend GPU devuelve `{ok: False, disponible: False, motivo: "torch no instalado; cupy no instalado"}` y el informe lo dice («VRAM NO disponible — solo llegaron a la RAM»).
4. **Informe `.md`** en lenguaje natural (secciones: *Qué procesaron mis neuronas durante esta sesión*, *Destino de mis pesos*, *Archivos eliminados* con tabla nombre/bytes/SHA-256/tipo, *Datos del cierre*, *Cómo se generó este informe*). Se escribe **fuera** de PSNRL: `psnrl_dir.parent/informes_psnrl/informe_psnrl_<sesion>_<AAAAMMDD_HHMMSS>.md` (se puede desviar con `LUCIA_INFORMES_DIR`).
5. **Solo si el informe se escribió bien** vacía el contenido de PSNRL. Si falla la escritura del informe → `ok=False`, `informe=""`, `eliminados=[]` y **no se borra nada**.
6. PSNRL vacío → `ok=True, archivos=0, informe=""` (no se escribe informe vacío).

**Directorio de informes por instalación:**
- principal (canónico): `src/STM_CH/PSNRL` → informes en `src/STM_CH/informes_psnrl/`;
- `celebro_3D`: `%APPDATA%/Godot/app_userdata/WoldVirtualP2P3D/lucia/PSNRL` (o `LUCIA_PSNRL_DIR`) → informes en `…/lucia/informes_psnrl/`;
- tests: `tmp_path` → hermético.

### 9.3 Cableado (8 ficheros tocados)

| Fichero | Gancho | Qué hace |
|---|---|---|
| `STM_BKCH/stm_bkch1/BKSVCB.py` | `_cerrar_psnrl_efimero()` + llamada al final de `cerrar_sesion_y_subir_ipfs()` | Cierre efímero del PSNRL principal en **todos** los cierres que pasan por BKSVCB (CLI `mainLCSTM`, `MDstm2`, SBSTM, `bksvcb_net`). Devuelve `efimero` en el resultado e imprime nº de archivos e informe. El ledger **no se borra** (`ledger_borrado: False`). Import por paquete con recarga por ruta como respaldo para el proceso de `celebro_3D`. |
| `STMGNRL/SistemaGeneral/mainLCSTM.py` | `inicializar_subsistemas` (activación) y `cerrar_sistema` (mensajes) | Marca la sesión activa al arrancar; al cerrar imprime «Ledger CONSERVADO en disco» y la línea `[PSNRL efímero] … Informe: …`. |
| `STMGNRL/SistemaGeneral/STMMDL/MDstm2.py` | `cerrar_sistema` | Mismos mensajes honestos de ledger conservado y PSNRL efímero. |
| `SBSTM/SistemasLC/STM_SBTM_2/snsbstnprb_utils.py` | `cerrar_sesion` (hook de cierre) | Imprime `PSNRL efímero : N archivos volcados a RAM/VRAM y borrados | Informe: …`. |
| `celebro_3D/nucleo/orquestador_lucia.py` | `_pesos_efimeros()` (carga por ruta), `_activar_efimeros()`, `_dirs_psnrl()`, `cerrar_sesion()` | Activa la marca en el PSNRL de `celebro_3D` al construir `NucleoLucia`. `cerrar_sesion(motivo)` guarda pesos/memoria, cierra efímeramente **ambos** PSNRL (celebro y principal, donde escribe el refuerzo), devuelve `{ok, motivo, informes, psnrl}` y es **idempotente** (`_cerrado`). `estado()` informa la carpeta de informes. |
| `celebro_3D/puente_3D/servidor_lucia.py` | `_atender` (finally), `_cerrar_sesion`, `main()` (finally) | Cierra la sesión neuronal al desconectarse Godot, al detenerse el puente o con Ctrl+C. **Corregido bug durmiente**: el import del puente usaba `VersionDesesion.CONTRRF.TLLDCD…` (ruta inexistente); ahora `from STMGNRL.SistemaGeneral.mainLCSTM import LucIAPuenteComandos` con `src` en `sys.path` → el puente RFPRMN vuelve a cargar (`LucIAPuenteComandos`). |
| `celebro_3D/refuerzo/aprendizaje.py` | `_src_principal()` y `_conversor_principal()` | **Corregidos dos bugs durmientes**: buscaba `STMGNRL/mainLCSTM.py` (real: `STMGNRL/SistemaGeneral/mainLCSTM.py`) y `STM_BKCH/compat_local.py` (real: `STM_BKCH/stm_bkch1/compat_local.py`). Ahora el refuerzo carga el conversor principal (`conversor_cargado: True` en smoke). |
| `tests/STM_test1/test_h1_contencion.py` | Solo docstring y un comentario | Refleja la regla nueva (ledger siempre; PSNRL efímero deliberado). **Asserts sin cambios.** |

### 9.4 Invariantes H1 preservados

- El cierre **nunca** borra el ledger (`test_h1_cierre_no_borra_ledger`, `ledger_borrado is False`).
- El shim IPFS de `stm_bkch1` sigue siendo no-op (`subir_y_limpiar_psnrl()` → `ok=False`, `borrados=[]`, no borra); `limpiar()`/`limpiar_solo_cache()` no tocan ledger ni PSNRL; `borrar_datos_sesion_confirmado(confirmado=False)` rechaza; `IPFS_DISPONIBLE is False`; cadenas OTA fail-closed.
- El borrado de PSNRL ocurre **solo** por `pesos_efimeros.cerrar_sesion_efimera`, **después** de volcar a RAM/VRAM y escribir el `.md`.
- Los tests usan `tmp_path` (PSNRL e informes temporales): la suite sigue siendo hermética.

### 9.5 Honestidad y modos de fallo

- **RAM**: siempre verificable (registro con bytes + SHA-256 + pesos decodificados).
- **VRAM**: en esta máquina el entorno venv no tiene `torch` ni `cupy` → el informe dirá «VRAM NO disponible». Hay un test con un módulo `torch` simulado que cubre la rama `ok=True` (demuestra que el camino existe y reporta backend/dispositivo/bytes reales del backend).
- Sin numpy → el `.npz` se describe sin decodificar («no se pudo leer la matriz (X)») y los bytes crudos van igualmente a RAM.
- Informe fallido → nada se borra y `ok=False`.
- Módulo no encontrado en un proceso sin acceso al `src` principal → `ok=False` con motivo; nunca se anuncia aprendizaje o borrado que no ha ocurrido.
- `neuronas_reales` del refuerzo sigue siendo lo que reporta el conversor (`False` si las neuronas RF reales no están disponibles); no se maquilla.

### 9.6 Verificación declarada honestamente

- **Probado en unitario** (pytest, 7 tests): activación, volcado completo con 5 archivos (npz+3 json+pkl), sin-pesos, VRAM simulada, informe fallido no borra, estilo `celebro` con dirs explícitos, cierre `BKSVCB` efímero con ledger intacto.
- **Probado con smoke manual** (script en directorio temporal, sin tocar PSNRL real): `NucleoLucia` completo con `LUCIA_PSNRL_DIR` temporal, dos informes (celebro + principal), directorios vaciados, segundo cierre idempotente; `_cargar_puente()` → `LucIAPuenteComandos`; `refuerzo` → `conversor_cargado=True`.
- **No probado end-to-end** hoy: sesión real del CLI principal con Ollama y sesión real Godot→puente (requieren entorno interactivo/LLM local). El cableado de `mainLCSTM`/`MDstm2`/`snsbstnprb_utils` está verificado por `py_compile` + la ruta común `BKSVCB` (cubierta por test).

---

## 10. Plan de respaldo y limpieza — «separa el polvo de la paja» → release v2.9.12.5

> **ESTADO: EJECUTADO 30-12-2026** tras la confirmación del dueño («adelante con el plan de desarrollo»). Respaldo verificado en la release v2.9.12.5 (19/19 partes con digest remoto == `SHA256SUMS` local) y polvo borrado del directorio; resultado en §13.1. La release ya estaba publicada (23-12) con `release.json`, `SHA256SUMS` y `WoldVirtualP2P3Dv2.9.12.5.exe`; los assets nuevos se **añadieron**, no se reemplazó ninguno.

### 10.1 Criterio de separación

- **PAJA (se queda en el directorio)**: código fuente, documentación, tests, configuración, `.dev/`, y los **avatares** (`MTBGT/WoldVirtualP2P3D/avatares`, 711 MiB — **protegidos, nunca se borran ni se comprimen**).
- **POLVO (se respalda en .zip → release v2.9.12.5 → se borra del directorio)**: binarios ejecutables antiguos y descargables, salidas de compilación (`bin/`, `obj/`), copias de seguridad internas, PCK duplicados, zips de terceros, capturas, pesos obsoletos fuera del PSNRL canónico.
- **CONSULTA (no se toca sin decisión del dueño)**: elementos que pueden ser dependencia de ejecución (p. ej. `tts_models`, `ipfs.exe`, `gltfimport`, `IslaUnicaLucIA`, PCK anclado en `VERSION.json`).

### 10.2 Inventario medido (30-12, dentro de `TLLDCD/src`)

**Polvo — `VSC#/Visor3Ddesarrollo/` (≈ 28,3 GiB):**

| Ruta | Tamaño | Por qué es polvo |
|---|---:|---|
| `Actualizaciones/` | 15 GiB | Instaladores/PCK de versiones pasadas (`LCDMWoldVirtualP2P3Dv2.8.6` 3,2 G, `WoldVirtualP2P3Dv2.9.12.3.exe` 790 M, `VISTA_PREVIA…v2.9.7` 789 M, `…_v2.9.12.4_fix.pck` 485 M, `…pckof.pck` 485 M, `v2.9.4` 36 K, `.zip` 12 K; el `README.md` de 4 K puede quedarse) |
| `HerraMientas/` (solo `bin/` y `obj/`) | ≈ 4,3 GiB de 5,3 GiB | Salidas de compilación .NET; los `.cs`/`.xaml` fuente **se quedan** |
| `HerraMientas/*.exe` antiguos (`v2.9.4` 482 M, `v2.9.3` 482 M) | 964 MiB | Ejecutables de versiones pasadas |
| `WoldVirtual3DP2P3D/` exes antiguos (`v2.9.5` 708 M, `v2.9.4` 482 M + 482 M) y `*.pdb` (244 K) | ≈ 1,7 GiB | Ejecutables antiguos y símbolos; `Visor/` y `webnodo/` fuente se quedan; `cloudflared.exe` 53 M → consulta |
| `Tests/bin|obj` | ≈ 2,6 GiB | Salidas de compilación; los `.cs` se quedan |
| `VisorLinux/bin` (876 M) + `VisorLinux/obj` (582 M) | ≈ 1,4 GiB | Salidas de compilación; fuentes (`Vistas/`, `Linux/`, `.csproj`, `Program.cs`) se quedan |
| ~~`CopiaDeSeguridad/`~~ | 981 MiB | **RECLASIFICADO 30-12 → se queda (insumo activo de build)**: `Visor3D.csproj:193,206,215` embebe `godot_exe.zip`, `constructor_godot.zip`, `actualizacion_v2.8.4.zip` desde ahí; `GodotConfig.cs:308-313` y `DeltaPackManager.cs:87-93` lo usan como fuente en árbol de desarrollo; `empaquetar_actualizacion.ps1:33,37` escribe ahí. **NO se borra** |
| `.export_tmp/` | 1,4 GiB (medido 30-12: 1.509.464.920 B / 3 ficheros) | PCK temporales de exportación (`wvp3d_baseline.pck`, `wvp3d_refactor.pck`, `wvp3d_refactor2.pck`); no referenciados por `VERSION.json` |
| `capturas/` | 6,6 MiB | Capturas de pantalla |

**Polvo — raíz `VSC#/` y restos (≈ 1,1 GiB):**

| Ruta | Tamaño | Por qué es polvo |
|---|---:|---|
| `VSC#/wvp3d.pck` | 517.086.644 B | **Decisión del dueño 30-12**: el PCK oficial es `WoldVirtual3DP2P_pckof.pck`; `wvp3d.pck` (mismo contenido, sha `6ad8f0e6…` idéntico) se **respalda y se borra** |
| ~~`VSC#/WoldVirtual3DP2P_pckof.pck`~~ | 517.086.644 B | **PCK oficial (decisión del dueño 30-12) → SE QUEDA**. Mismo sha256 que el anclado en `VERSION.json` (`6ad8f0e6…`) |
| ~~`VSC#/Visor3Ddesarrollo/godot_linux.zip`~~ | 77.860.424 B | **RECLASIFICADO 30-12 → se queda (insumo activo de build)**: `VisorLinux.csproj:64-65` lo embebe sin condición de existencia (`SkipGodotAssets != true`); borrarlo rompería la build del visor Linux |
| `SBSTM/STM_CH/PSNRL/pesos_runtime_lucia_*.json` | 32 KiB (7 ficheros, 17-11 y 28-11) | PSNRL obsoleto fuera del canónico; ya no se usa y con la regla efímera menos |
| `lucia3D/_pruebas/` | 19 MiB | Material de pruebas de LucIA → consulta |
| `VSC#/Visor3Ddesarrollo/wvp3d.pck` | 517.091.524 B | **Consulta → se queda** (difiere del anclado, sha `ce040262…`; además `VisorLinux.csproj:66-67` lo embebe como recurso activo) |

**Resultado del juicio sobre lo dudoso (propuesta):**

| Ruta | Tamaño | Clasificación propuesta |
|---|---:|---|
| `SBSTM/SistemasLC/tts_models/` | 109 MiB | **Se queda** (dependencia de la voz de LucIA) |
| `MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/` | 91 MiB | **Se queda** (escena 3D de LucIA) |
| `MTBGT/WoldVirtualP2P3D/gltfimport/` | 246 MiB | **Consulta** (assets de importación GLTF) |
| `STMIPFS/ipfs.exe` | 88 MiB | **Consulta** (binario de terceros; descargable) |
| `WoldVirtual3DP2P3D/cloudflared.exe` | 53 MiB | **Consulta** (herramienta de túneles en uso) |
| `lucia3D/_pruebas/` | 19 MiB | **Consulta** |
| `WoldVirtual3DP2P_pckof.pck` | 494 MiB | **Se queda — PCK oficial** (decisión del dueño 30-12) |
| `Visor3Ddesarrollo/CopiaDeSeguridad/` | 981 MiB | **Se queda — insumo activo de build y herramientas** (`Visor3D.csproj:193-216`, `GodotConfig.cs:313`, `DeltaPackManager.cs:90-91`, `empaquetar_actualizacion.ps1:33,37`) |
| `Visor3Ddesarrollo/godot_linux.zip` | 74 MiB | **Se queda — insumo activo** (`VisorLinux.csproj:64-65`, sin condición de existencia) |
| `Visor3Ddesarrollo/wvp3d.pck` | 494 MiB | **Se queda — insumo activo** (`VisorLinux.csproj:66-67`) |

**PAJA explícita (no se toca):** `MTBGT/WoldVirtualP2P3D/avatares` (711 MiB, **protegido**), `STM_DOC` (20 MiB), `LC_STM`, `STM_HRTS`, `STMGNRL`, `STM_CH`, `STM_BKCH`, `STM_IA`, `SBSTM/SistemasLC/STM_SBTM_{1,2,3}`, `tests`, `STMIPFS/{SBSTMPYIPFS,nodo,STM_BAT_IPFS}`, resto de fuentes `.cs/.xaml/.csproj/.gd/.py`, `Directory.Build.*`, `Visor3D.sln`.

**Total polvo propuesto ≈ 29,4 GiB** (≈ 28,3 en `Visor3Ddesarrollo` + ≈ 1,1 en raíz `VSC#`/restos). **Medición exacta 30-12 de la lista revisada: 29.169.041.113 B (≈ 27,2 GiB)** = lista inicial 30.274.723.246 B − `CopiaDeSeguridad` (1.027.821.709 B, insumo activo) − `godot_linux.zip` (77.860.424 B, insumo activo); incluye `.export_tmp` (1,4 GiB) y el `VSC#/wvp3d.pck` no oficial (517.086.644 B); excluye `WoldVirtual3DP2P_pckof.pck` (oficial), `Visor3Ddesarrollo/wvp3d.pck` y `Actualizaciones/README.md` (se conservan).

### 10.3 Procedimiento gated (no ejecutado hoy)

1. **Confirmación del dueño** sobre la lista de §10.2 (polvo sí, consulta decide, paja no).
2. **Manifiesto**: generar `polvo_20261230_MANIFIESTO.txt` con ruta relativa, bytes y SHA-256 de cada fichero/grupo a retirar.
3. **Compresión en volúmenes ≤ 2 GiB**: límite de GitHub = 1 GiB «soportado», 2 GiB máximo por asset. Script Python (stdlib, mismo venv) que empaqueta por grupos (`actualizaciones`, `herramientas_build`, `exes_antiguos`, `tests_build`, `visorlinux_build`, `copiadeseguridad`, `pcK_duplicados`, `restos`) en partes `polvo_20261230_<grupo>_partNN.zip` de ≤ 1,9 GB cada una (un ZIP estándar por parte, legible sin herramientas de spanning).
4. **Huellas**: `polvo_20261230_SHA256SUMS.txt` con SHA-256 y tamaño de todas las partes.
5. **Subida a la release** (acción externa → solo con confirmación): `gh release upload v2.9.12.5 polvo_20261230_* --repo Chicook/WoldVirtualP2P3D`. No modifica `release.json`, `SHA256SUMS` ni el `.exe` existentes. **Staging local (corregido 30-12 por instrucción del dueño de no salir de `src`)**: los zips y el manifiesto se generan en `TLLDCD/src/_polvo_20261230_zip/` (dentro de `src`, nunca en una carpeta externa); esa carpeta es staging no rastreado y se elimina tras verificar la subida.
6. **Verificación remota**: `gh release view v2.9.12.5 --json assets` → comprobar nombres, tamaños y `digest` contra `SHA256SUMS` local.
7. **Solo tras verificar**: borrar del directorio **únicamente** las rutas confirmadas de la lista exacta (nunca `avatares`, nunca `.dev`, nunca fuentes/docs/tests). **PCK (decisión del dueño 30-12)**: `VSC#/WoldVirtual3DP2P_pckof.pck` es el oficial y se conserva; se respalda y borra `VSC#/wvp3d.pck`; `Visor3Ddesarrollo/wvp3d.pck` se queda (insumo de `VisorLinux.csproj`). Como el `.csproj` de Windows resolvía el mundo por defecto en `VSC#/wvp3d.pck`, `HerraMientas/Visor3D.csproj` (`MundoPckPath`) pasa a preferir `WoldVirtual3DP2P_pckof.pck` con `wvp3d.pck` como alternativa. **No se borran** `CopiaDeSeguridad/` ni `Visor3Ddesarrollo/godot_linux.zip`: son recursos embebidos activos (`Visor3D.csproj:193-216`, `VisorLinux.csproj:64-67`, `GodotConfig.cs:313`, `DeltaPackManager.cs:90-91`, `empaquetar_actualizacion.ps1:33,37`).
8. **Registro**: añadir a §13 los bytes liberados y las rutas retiradas; subir el manifiesto al repositorio de la jornada siguiente si el dueño quiere.

**Marcha atrás**: todo lo retirado se recupera descargando la parte correspondiente de la release y descomprimiéndola; nada se pierde de forma permanente.

---

## 11. Qué NO hace este plan

- No mergea, cierra ni comenta los PRs #190, #242, #272, #203; no cierra el issue #277; no publica la Discussion de cierre.
- No toca ni hace checkout de otras ramas (`DevOpenCodeIA`, `DevTraeIA`, `DevGithubCopilot`, `DevDeepSeekHarnessIA`, …); toda lectura es `git show/log/cat-file origin/…`.
- No cambia versión (`VERSION.json`), no crea tag ni release.
- No comprime, no sube assets a la release, no borra archivos de `src` hasta la confirmación explícita del dueño (§10).
- No borra ni comprime **avatares** ni el paquete `.dev`.
- No toca el `.gitignore` raíz (fuera de alcance; propuesta en §8 F6).
- No simula VRAM ni neuronas reales: lo que no ocurre se dice como que no ocurrió.
- No re-acepta el dropper `STM_HRTS/STM_DEF/utils/session.py` bajo ninguna forma.
- No fusiona ni «rescata» código de `DevTraeIA_rebase_test`: veredicto §7-bis (árbol de 3 ficheros que borra 10.135; `merge-tree` exit 1; 0 mejoras que rescatar). La rama se eliminó por instrucción explícita del dueño.

---

## 12. Evidencia reproducible

```bash
cd E:/WoldVirtualP2P3D
git rev-parse --short HEAD            # 254fac31
git for-each-ref --format="%(refname:short) %(objectname:short)" refs/remotes/origin
git rev-list --left-right --count origin/DevOpenCodeIA...HEAD   # 164  257
git merge-base HEAD origin/DevOpenCodeIA                        # 74503cc1
git rev-list --count 74503cc1..origin/DevOpenCodeIA             # 164
git diff --shortstat origin/DevOpenCodeIA...HEAD                # 8256 files, +89258, -2044854
git log --merges --format="%h %cs %s" 74503cc1..origin/DevOpenCodeIA
git cat-file -e origin/DevOpenCodeIA:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py  # existe (dropper)
git cat-file -e HEAD:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py 2>/dev/null || echo ausente

gh pr view 190 --repo Chicook/WoldVirtualP2P3D --json state,mergeable,mergeStateStatus,baseRefName,headRefName,changedFiles,additions,deletions,updatedAt
gh pr view 242 --repo Chicook/WoldVirtualP2P3D --json state,mergeable,mergeStateStatus,baseRefName,headRefName,changedFiles,additions,deletions
gh pr view 272 --repo Chicook/WoldVirtualP2P3D --json state,mergeable,mergeStateStatus,baseRefName,headRefName,changedFiles,additions,deletions,updatedAt
gh issue view 277 --repo Chicook/WoldVirtualP2P3D --json state,title,labels,updatedAt
gh api graphql -f query='{repository(owner:"Chicook",name:"WoldVirtualP2P3D"){discussion(number:278){title comments{totalCount}}}}'
gh release view v2.9.12.5 --repo Chicook/WoldVirtualP2P3D --json assets   # 3 assets: 604 B, 175 B, 819613615 B

# Análisis de la rama DevTraeIA_rebase_test antes de eliminarla (ampliación 30-12, §7-bis)
git ls-tree -r --name-only 2c73a338 | wc -l          # 3 (frente a 4742 de HEAD)
git diff --shortstat 74503cc1 2c73a338               # 10136 files changed, 3 insertions(+), 3383576 deletions(-)
git merge-tree --write-tree --name-only HEAD 2c73a338  # exit 1 (conflictos modify/delete)
git log --format="%h %ci %s" 74503cc1..2c73a338      # a97a4b33 + 3 commits addev (29-12 10:02-10:03) que vacían el árbol
git worktree list                                    # había un worktree temporal wvp_prep con la rama

# Tests y compilación de la jornada (solo capa Python, sin escribir cachés en src)
cd E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/venv/Scripts/python.exe" -m py_compile <10 ficheros tocados>
"E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/venv/Scripts/python.exe" -m pytest tests/STM_test1 -q -p no:cacheprovider
# => 1 failed (preexistente: test_config_red XPASS strict, deuda 2026-12-02), 70 passed, 10 xfailed
```

---

## 13. Estado de ejecución (30-12-2026)

| Comprobación | Resultado |
|---|---|
| `py_compile` de los ficheros tocados | OK (10/10) |
| `pytest tests/STM_test1` | **70 passed, 10 xfailed**, 1 failed preexistente (`test_config_red.py::test_chunkmanager_y_sonda_no_repiten_el_literal_del_motor`, `[XPASS(strict)]` deuda 2026-12-02, no tocado) |
| `test_psnrl_efimeros.py` (nuevo) | 7/7 passed |
| `test_h1_contencion.py` (H1) | sigue en verde, asserts intactos |
| Smoke de cableado (script temporal, sin tocar PSNRL real) | `_src_principal()` → `…/TLLDCD/src`; `_pesos_efimeros()` carga el módulo principal por ruta; `NucleoLucia` con `LUCIA_PSNRL_DIR` temporal → 2 informes (celebro + principal) y ambos PSNRL vaciados; 2.º cierre idempotente (`informes: 0`); refuerzo `conversor_cargado=True`; `_cargar_puente()` → `LucIAPuenteComandos` |
| `src/STM_CH/PSNRL` y `src/STM_CH/informes_psnrl` reales | sin cambios ni residuos (vacíos/ausentes) |
| Ampliación `DevTraeIA_rebase_test` (§7-bis) | árbol de 3 ficheros vs 4.742; −10.135 ficheros / −3.383.576 líneas vs merge-base; `.gitignore` ya presente en `HEAD`; `merge-tree` exit 1 → **NO-MERGE**; rama eliminada de remoto (`- [deleted]`), worktree temporal `wvp_prep` retirado y rama local borrada (`2c73a338`); `DevQoderIA` sigue en `9298f9b5` antes del commit de ampliación |
| Commit de la jornada | Solo a `DevQoderIA`, con los ficheros de la tarea (ver `git log -1`); sin temporales ni informes runtime |

**Ficheros de la jornada** (todos dentro de `TLLDCD/src`):
- Nuevos: `STM_CH/STM_herramientas/pesos_efimeros.py`, `tests/STM_test1/test_psnrl_efimeros.py`, `STM_DOC/Otros_documentos/PLAN_DESARROLLO_DEVQODERIA_2026-12-30.md`.
- Modificados: `STM_BKCH/stm_bkch1/BKSVCB.py`, `STMGNRL/SistemaGeneral/mainLCSTM.py`, `STMGNRL/SistemaGeneral/STMMDL/MDstm2.py`, `SBSTM/SistemasLC/STM_SBTM_2/snsbstnprb_utils.py`, `MTBGT/WoldVirtualP2P3D/lucia3D/GLTF_lucIA/celebro_3D/nucleo/orquestador_lucia.py`, `MTBGT/WoldVirtualP2P3D/lucia3D/GLTF_lucIA/celebro_3D/puente_3D/servidor_lucia.py`, `MTBGT/WoldVirtualP2P3D/lucia3D/GLTF_lucIA/celebro_3D/refuerzo/aprendizaje.py`, `tests/STM_test1/test_h1_contencion.py`.
- Ampliación del 30-12 (§7-bis): este mismo plan se actualizó en un segundo commit de la jornada; la rama `DevTraeIA_rebase_test` (`2c73a338`) se eliminó de remoto, local y worktree temporal, sin merge.

**Pendiente de confirmación explícita del dueño:** comentario bilingüe de cierre en PR #190 / discussion nueva (no ejecutado).

### 13.1 Ejecución de §10 — «separa el polvo de la paja» (30-12-2026)

| Paso | Resultado medido |
|---|---|
| Empaquetado | 19 volúmenes zip (`polvo_20261230_<grupo>_partNN.zip`), **0 errores**, **534 s**, 6.200 ficheros, **29.169.041.113 B** (≈ 27,2 GiB) de entrada; el mayor zip 1.747.668.811 B (< 2 GiB). Staging **dentro de `src`** (`_polvo_20261230_zip/`, no rastreado), retirado tras verificar la subida; no se usó ninguna carpeta externa |
| Manifiesto y sumas | `polvo_20261230_MANIFIESTO.tsv` (6.200 filas: grupo, bytes, sha256, ruta relativa), `polvo_20261230_SHA256SUMS.txt` (19 líneas), `polvo_20261230_RESUMEN.json` |
| Verificación del manifiesto | sin `avatares`, `CopiaDeSeguridad`, `godot_linux.zip`, `Visor3Ddesarrollo/wvp3d.pck` ni `VSC#/WoldVirtual3DP2P_pckof.pck`; incluye `VSC#/wvp3d.pck` (sha256 `6ad8f0e6…` = `VERSION.json`), capturas y 7 JSON PSNRL obsoletos de `SBSTM/STM_CH/PSNRL` |
| Subida a release v2.9.12.5 | 19 zips + `MANIFIESTO.tsv` + `SHA256SUMS.txt` + `RESUMEN.json` añadidos con `gh release upload`; **verificación remota 19/19**: nombre, tamaño y `digest sha256:` idénticos a `SHA256SUMS` local; los 3 assets previos (`release.json`, `SHA256SUMS`, `WoldVirtualP2P3Dv2.9.12.5.exe`) intactos |
| Borrado | ejecutado solo tras la verificación: dirs `Actualizaciones` (conservando `README.md`), `HerraMientas/{bin,obj}`, `WoldVirtual3DP2P3D/DAOLCDMWoldVirtualP2P3Dv2.9.4`, `Tests/{bin,obj}`, `VisorLinux/{bin,obj}`, `.export_tmp`, `capturas`; ficheros `DAOLCDM…v2.9.3.exe`, `DAOLCDM…v2.9.4.exe` (HerraMientas), `DAOLCDM…v2.9.4.exe`/`.pdb`/`…v2.9.5.exe` (WoldVirtual3DP2P3D), `VSC#/wvp3d.pck`, 7 JSON PSNRL de `SBSTM`. **Total liberado: 29.169.041.113 B** (2.º pase: 517.091.470 B). Incidencia: el 1.er pase abortó en el guardián antes de tocar el pck por una constante mal escrita (`PERMITIDO`), corregida y relanzada; los dirs y 5 exes ya borrados no se repitieron |
| Decisiones del dueño aplicadas | `VSC#/WoldVirtual3DP2P_pckof.pck` = **PCK oficial, se conserva**; `VSC#/wvp3d.pck` = respaldado y borrado. `HerraMientas/Visor3D.csproj` (`MundoPckPath`) pasa a preferir `..\..\WoldVirtual3DP2P_pckof.pck` con `..\..\wvp3d.pck` como alternativa para que la build de distribución no pierda el mundo |
| Reclasificados (NO se borraron) | `CopiaDeSeguridad/` (insumo embebido en `Visor3D.csproj:193-216`; usado por `GodotConfig.cs:308-313`, `DeltaPackManager.cs:87-93`, `empaquetar_actualizacion.ps1:33,37`) y `Visor3Ddesarrollo/{godot_linux.zip,wvp3d.pck}` (embebidos sin condición de existencia por `VisorLinux.csproj:64-67`) |
| Protegidos verificados presentes | `WoldVirtual3DP2P_pckof.pck`, `Visor3Ddesarrollo/wvp3d.pck`, `godot_linux.zip`, `CopiaDeSeguridad/` (4 ficheros), `Actualizaciones/README.md`, `HerraMientas/Visor3D.csproj`, `MTBGT/WoldVirtualP2P3D/avatares`; `VSC#/wvp3d.pck` ausente (borrado OK) |
| Rastreados afectados en git | 284 borrados (`D`): 258 `Actualizaciones/`, 19 `capturas/`, 7 `SBSTM/STM_CH/PSNRL/pesos_runtime_lucia_*.json`; 2 modificados: `Visor3D.csproj`, este plan. Liberado en disco: `E:` pasó de 77 G a 104 G libres (neto +27 G tras retirar los 25,5 G de staging) |
| Reversión | descargar de la release las partes necesarias y descomprimirlas en `TLLDCD/src` (rutas relativas del manifiesto); los 284 rastreados también están en el historial de git |

### 13.2 Ejecución de F6 — cierre del backlog (30-12-2026)

| Ítem F6 | Resultado medido |
|---|---|
| F6.1 `.gitignore` de informes | Creado `src/STM_CH/informes_psnrl/.gitignore` (`*` + `!.gitignore`). `git check-ignore` pasa a ignorar `informes_psnrl/x.md`; el `.gitignore` raíz no se modifica |
| F6.2 test de integración `mainLCSTM` | Nuevo `test_orquestador_inicializar_marca_sesion_y_cerrar_vacia_psnrl` en `tests/STM_test1/test_psnrl_efimeros.py`. Stubs: blockchain (`obtener_componentes_blockchain`), conversor, sesión P2P, `get_cliente_iafree=None`, `EstiloTerminalLucIA=None`, `GestorJSONLucIA/GestorHRTLucIA=None`, `_WATCHDOG_DISPONIBLE=False`, `limpiar_rutas_stmch` sin efecto, `SBSTM…{voice_engine,subsistema_neural,subsistema_evolutivo}` bloqueados en `sys.modules`; `psnrl_por_defecto` → `tmp_path`. Verifica: `inicializar_subsistemas() is True`, `activa is True`, `_sesion_activa.json` con `sesion_id == "LUCIA_INTEGRACION"`, siembra de pesos, `cerrar_sistema()` → PSNRL vacío, marca ausente, informe `.md` en `tmp_path/informes_psnrl` con motivo `cierre_integracion`, `servidor_bks=None`. `atexit.unregister` en `finally` |
| F6.3 triaje xfail | `pytest tests/STM_test1/test_config_red.py -rxX`: `xxFxxx` → solo `test_chunkmanager_y_sonda_no_repiten_el_literal_del_motor` hacía XPASS estricto. Evidencia de que aterrizó: `ChunkManager.gd:48-49` declara `const PUERTO_WS := Red.PUERTO_WS` / `const PUERTO_BEACON := Red.PUERTO_BEACON` y `Red.gd:7-8` los define (8911/8912); sin literales sueltos. Quitado el `xfail` de ese único test con comentario fechado; los otros 5 siguen `xfail` (ConfigRed.cs ausente) |
| F6.4 JSON PSNRL obsoletos | Ya ejecutado en §10 (7 ficheros en el zip `pck_raiz_part01` y borrados) |
| F6.5 / F6.6 | No ejecutados: requieren confirmación explícita del dueño / son ajenos a esta rama |
| F6.7 higiene de ramas/worktrees | Solo lectura: 1 worktree (`E:/WoldVirtualP2P3D [DevQoderIA]`), 0 ramas locales `*test*`, 0 ramas remotas `*test*` en `origin` |
| Suite local tras F6 | `pytest tests/STM_test1 -q -p no:cacheprovider` → **72 passed, 10 xfailed, 0 failed** (antes: 70 passed, 10 xfailed, 1 failed preexistente). `pytest test_psnrl_efimeros.py test_config_red.py` → 9 passed, 5 xfailed. Sin residuos: `STM_CH/PSNRL` real vacío, `informes_psnrl` real solo con `.gitignore` |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src`; sin subida, sin etiquetas, sin bump de versión, sin comentarios GitHub |

### 13.3 Ejecución de F7 — servidor C# unificado que cablea todo Python + C# (30-12-2026)

Nuevo proyecto `TLLDCD/src/VSC#/servidor/WoldVirtual.ServidorUnificado.csproj` (Web SDK `net8.0`, `AssemblyName WoldVirtualP2P3D.ServidorUnificado`, `RootNamespace WoldVirtual.Servidor`). No sustituye ni toca el servidor antiguo (`VSC#/Visor3Ddesarrollo/…/Servidor`) ni `FileBridgeModule`: hereda su versión desde `VSC#/Directory.Build.props` (`2.9.12`, motor `4.7.2`) y los reutiliza como código enlazado.

| Pieza | Cómo queda cableada |
|---|---|
| Módulos C# del servidor antiguo (enlazados como fuente) | `BlockchainModule` (cadena local demo, `WVP_DATA_DIR`), `DaoModule` (presencia DAO, mina `dao_member`), `SesionModule` (TTL 45 s, desafío nonce 60 s, latido/baja con `X-Sesion-Secreto`, SSE `/api/sesiones/stream`; persistencia configurable con `WVP_SESIONES_FILE`), `TunnelModule` (`WVP_DISABLE_TUNNEL=1`), `VersionInfo` |
| Piezas C# del visor (enlazadas como fuente) | `RedP2P/ConfigRed.cs` (tabla de puertos en `/api/red/puertos`), `Chat/ChatRelayServer.cs` + `ChatProtocol.cs` (relay de chat, loopback sin token / red solo con token canónico de 32 hex), `Seguridad/Blindaje/{SesionSegura,AuditoriaBlindaje,CriptoSegura,LimitesEntrada,UrlSegura}.cs`, `Services/VisorLog.cs` |
| LucIA Python TCP NDJSON (`servidor_lucia.py`, 8765) | `Modulos/Lucia/LuciaModule.cs` + `PuenteLuciaCliente.cs`: sondeo de fondo, `GET /api/lucia/estado`, `POST /api/lucia/{ping,consultar,iniciar,detener}`, `GET /api/lucia/stream` (SSE evento a evento + `cierre`); proceso gestionado opcional con `WVP_LUCIA_AUTOSTART` (adopta si ya escucha); `WVP_LUCIA_PUERTO/MODELO/SIN_VOZ/ESPERA_SEG/TIMEOUT_SEG` |
| Blockchain oficial Python HTTP (`servidor_oficial.py`, 8545) | `Modulos/BlockchainOficial/BlockchainOficialModule.cs`: sondeo `/status`, `GET /api/oficial/estado`, `POST /api/oficial/{iniciar,detener}`, proxy con lista blanca (`GET status,blocks,transform,mine,descargar-cuenta-zip`; `POST transaction,learn,alta-cuenta,migrar-cuenta,avatar-original`), cuerpo ≤ 64 KiB, 404/413/502/504; `WVP_OFICIAL_PUERTO/AUTOSTART/ESPERA_SEG/PERMITIR_REPETIR` |
| PSNRL efímero (`STM_CH/STM_herramientas/pesos_efimeros.py`) | `Modulos/Psnrl/PsnrlModule.cs` vía puente Python aislado (`python -I -u -B -X utf8 puente/puente_python.py --src <src> …`, una línea JSON por stdout): `GET /api/psnrl/estado`, `POST /api/psnrl/{activar,cerrar}`. Cada cierre correcto se mina además como bloque `psnrl_cierre` en la cadena local C# y la respuesta incluye `respaldo_local {hash, indice, cadena}`; `WVP_PSNRL_DIR`, `WVP_PSNRL_INFORMES_DIR` |
| Orquestador Python (`STMGNRL/SistemaGeneral/mainLCSTM.py`) | `Modulos/Orquestador/OrquestadorModule.cs`: diagnóstico periódico, `GET /api/orquestador/{estado,capacidades}`, `POST /api/orquestador/{detectar,comando}`; `comando` (RFPRMN, modifica ficheros) devuelve 403 salvo `WVP_PERMITIR_COMANDOS_RFPRMN=1`; `WVP_ORQUESTADOR_SONDEO_SEG` |
| Red, chat e IPC | `Modulos/Red/RedModule.cs` (`GET /api/red/puertos`), `Modulos/Chat/ChatModule.cs` (`GET /api/chat/estado`, `POST /api/chat/{iniciar,detener}`), `Modulos/Ipc/PuenteArchivosModule.cs` (mismo protocolo `requests/*.req → responses/*.res` que el antiguo `FileBridgeModule`, con rutas de todos los módulos; `WVP_IPC_DIR`), `Modulos/Comun/ResumenServidor.cs` (`/api/health` conserva claves antiguas y añade una por módulo) |
| Arranque/parada (`Program.cs`) | Orden: blockchain → DAO → LucIA → oficial → PSNRL → orquestador → chat → IPC → túnel; parada limpia de procesos Python gestionados; `WVP_IPC_ONLY=1` deja solo IPC sin HTTP; raíz `GET /` con módulos y puertos |

| Verificación declarada | Resultado medido |
|---|---|
| `dotnet build -nologo -v q` en `VSC#/servidor` | **0 errores, 0 advertencias** (SDK 10.0.405, runtime net8) |
| `python -B pruebas/verificar_servidor.py` (dll real + dobles stub TCP LucIA y HTTP oficial + dirs temporales; `WVP_PYTHON` = venv del repo) | **134 OK, 0 FALLO** de 134 comprobaciones: raíz, health, red, cadena local (mina/400), LucIA (ping/consultar/eventos/SSE/400), oficial (adopción de stub, estado, proxy permitido y 404/413, transaction eco), sesiones (desafío→alta 201→latido 204/403→union→baja 204/403), DAO (connect→register→conflicto 409→members→heartbeat→baja), PSNRL (estado 3 archivos→activar→4 archivos→cerrar con 4 eliminados, informe `.md` en lenguaje natural fuera de PSNRL, volcado RAM, VRAM honesta, bloque `respaldo_local` enlazado a la cadena local por hash, estado vacío, cierre idempotente), orquestador (diagnóstico real de `mainLCSTM`, capacidades, detección `refactorizar`, comando 403), chat (token inválido rechazado, loopback, doble arranque, parada) e IPC (salud, red, ping LucIA, PSNRL, mina, proxy oficial, comando 403, 404, `.req` borrada) |
| Aislamiento | Directorios `WVP_DATA_DIR`/`WVP_IPC_DIR`/`WVP_PSNRL_DIR`/`WVP_PSNRL_INFORMES_DIR`/`WVP_SESIONES_FILE` temporales; PSNRL real y `sesiones.json` real sin tocar; `PYTHONDONTWRITEBYTECODE=1` y `-B` |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src/VSC#/servidor` y este plan; sin bump de versión, sin etiquetas, sin release, sin comentarios GitHub |

### 13.4 Ejecución F8 — cadena efímera de túneles (30-12-2026)

Flujo objetivo del dueño: usuario 1 inicia sesión en el visor, crea su túnel y lanza su señal; usuario 2 inicia sesión, se conecta al túnel del usuario 1, crea su túnel y lanza su señal; usuario 3 se conecta al túnel del usuario 2, crea el suyo, lanza su señal, y así sucesivamente como una blockchain efímera. Refactorizado en `VSC#/Visor3Ddesarrollo/{p2pipfsCS, RedP2P, RedP2P/Tuneles}` y configurado en `VSC#/servidor`.

| Pieza | Cómo queda |
|---|---|
| Núcleo `RedP2P/CadenaEfimera.cs` (nuevo, enlazado como fuente en el servidor) | `CadenaEfimera` (`WVP-CADENA-V1`, máx. 2048 eslabones): génesis obliga `conectado_a` vacío; cada eslabón debe declarar como padre la URL normalizada de la cabeza vigente (query/fragmento/barra final ignorados); `anterior` = hash de la cabeza; `hash` = SHA-256 hex de `marca|indice|anterior|conectado_a|nodo_id|tunel_id|url|ws|emitida|firma`; rechaza `senal_invalida`, `tunel_repetido` (anti-replay), `padre_requerido`, `padre_no_es_cabeza`, `padre_desconocido`, `cadena_llena`; `Verificar()` recalcula toda la cadena; `Estado()`, `Resumen()`, `Instantanea()`, `Reiniciar()` |
| `RedP2P/SenalTunel.cs` (compartido) | `SenalTunelPublicada.Crear(url, tunelId, identidad)` firma ECDSA P-256 el túnel propio (`tunel_id` = `CriptoSegura.NuevoTokenHex()`, 32 hex) y `AObjetoPublico()` expone la señal en snake_case |
| `RedP2P/P2PNodo.cs` | `/info` publica `senal` firmada del control P2P propio para descubrimiento por el siguiente usuario |
| `RedP2P/RedP2PServicio.cs` | Nuevo constructor con `servidorCadena` (`WVP_SERVIDOR_URL`, por defecto `http://127.0.0.1:8765`) e `identidad`; `IniciarEnCadenaAsync(urlPadre)`, `ConectarAlTunelPadreAsync(urlPadre)` (lee `senal` de `/api/p2p-status` o `/info`, verifica firma y conserva `UrlPadre`/`SenalPadre`), `LanzarSenalAsync()` (firma URL pública y `POST /api/cadena/eslabon {senal, conectado_a, alias}`, cachea el eslabón por URL), auto-lanzamiento al obtener `UrlObtenida`, eventos `EslabonPublicado`/`CadenaFallida`, propiedades `SenalPropia`/`EslabonPropio`/`IndiceEnCadena`/`UltimoErrorCadena` |
| `p2pipfsCS/P2PWebNode.cs` | Sustituye su proceso cloudflared duplicado (descarga propia + serveo/localhost.run con `StrictHostKeyChecking=no`) por `P2PTunnelManager`/`CatalogoProveedoresTunel` de `RedP2P/Tuneles`; `ObtenerSenalActual()` firma la URL vigente con `IdentidadNodo.Compartida`, `/status` añade `tunnelActive`, `tunnelUrl` y `senal`; IPFS solo pisa `GatewayUrl` si no hay túnel activo |
| `RedP2P/LucIAValidacionManager.cs` | `Dispose()` ahora sí detiene los túneles (se quitó el guard `_disposeado` que lo impedía en `Detener()`) |
| Servidor (`Modulos/Cadena/CadenaEfimeraModule.cs` + `Program.cs` + IPC + health) | `GET /api/cadena/{estado,eslabones,cabeza,eslabon/{indice},verificar}`, `POST /api/cadena/{eslabon,reiniciar}` (201 con `eslabon,total,cabeza`; 400 `senal_invalida`; 409 con `codigo` y `cabeza_url`); mismas rutas por IPC (`api/cadena/*`); `/api/health` añade bloque `cadena {total, cabeza, cabeza_url, valida, motivo}`; `cadena-efimera-tuneles` en la lista de módulos |

| Verificación declarada | Resultado medido |
|---|---|
| `dotnet build -c Release --no-incremental` en `VSC#/servidor` | **0 errores, 0 advertencias** |
| `python -B pruebas/verificar_servidor.py` (dll real + firma P-256 pura en `pruebas/firma_p256.py`) | **157 OK, 0 FALLO** de 157: cadena vacía, génesis 201, replay 409, sin padre 409, padres con query/barra normalizados, padre no cabeza 409 con `cabeza_url`, padre desconocido 409, firma manipulada 400, señal incompleta 400, estado/eslabones/cabeza/verificar, `cadena` en health, mismas operaciones por IPC |
| `dotnet test Tests/Visor3DTests.csproj -p:SkipGodotAssets=true --filter …CadenaEfimeraTests` (`DOTNET_ROLL_FORWARD=Major`) | **5/5 superadas** (`Tests/CadenaEfimeraTests.cs`: génesis+3 usuarios encadenados, rechazos, anti-replay/firma falsa/reinicio, `RedP2PServicio` contra stub loopback que sirve `/api/p2p-status` y recibe `/api/cadena/eslabon`, `P2PWebNode` sin túnel con `TunelId` válido y `senal` nula) |
| Regresión P2P/túneles/replica/RedLan/catálogo/WebNodo/LucIA/descubrimiento | **129/129 superadas**. Se corrigió de paso la deriva preexistente R-06: `WoldVirtual3DP2P3D/webnodo/{fallback.py,public/index.html}` sincronizados byte a byte desde la fuente canónica `webnodo/` (drift desde el commit `620e4fd3` del 21-12) |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src`; sin bump de versión, sin etiquetas, sin release, sin comentarios GitHub |

### 13.5 Ajuste F8 — cadena efímera directa por Cloudflare Quick Tunnel (30-12-2026)

Petición del dueño: que el flujo de la cadena efímera use Cloudflare directamente. Reconfigurado sin tocar el catálogo de respaldo de los demás motores:

| Pieza | Cambio |
|---|---|
| `RedP2P/CatalogoProveedoresTunel.cs` | Nuevo `ObtenerSoloCloudflare()`: devuelve únicamente el proveedor `cloudflare` (Quick Tunnel, `--no-autoupdate`, patrón `*.trycloudflare.com`), siempre presente aunque `cloudflared.exe` falte porque `P2PTunnelManager.AsegurarCloudflaredAsync` lo descarga al primer intento; `UmbralFallos=int.MaxValue` y cuarentena de 20 s para que un fallo transitorio no deje la cadena sin túnel (solo un 429 explícito enfría brevemente) |
| `RedP2P/P2PTunnelManager.cs` | Constructor acepta `soloCloudflare: bool = false` (crea el `RotadorTuneles` con `ObtenerSoloCloudflare()`); propiedad `SoloCloudflare`; el camino sin rotación (`WVP_TUNNEL_ROTATION=0`) ahora usa `_rotador.Proveedores` en vez de releer el catálogo completo |
| `RedP2P/RedP2PServicio.cs` | El túnel de control del nodo P2P (señal/eslabón de la cadena) se crea con `soloCloudflare: true` |
| `p2pipfsCS/P2PWebNode.cs` | El túnel del portal WebNodo se crea con `soloCloudflare: true`; `TunelPruebas` interno para pruebas |
| Demás motores (`LucIAValidacionManager`, `P2PTunnelSupervisor`, `MainWindow`) | Sin cambios: siguen con el catálogo de respaldo (Cloudflare primero y SSH si hace falta) |

| Verificación declarada | Resultado medido |
|---|---|
| `dotnet test Tests/Visor3DTests.csproj -p:SkipGodotAssets=true --filter "CadenaEfimeraTests|CatalogoTunelesTests|TunelTests|RotacionTunelesTests"` (`DOTNET_ROLL_FORWARD=Major`) | **57/57 superadas**, incluidos `Solo_cloudflare_devuelve_unicamente_quick_tunnel_sin_cuarentena_por_fallos`, `Gestor_de_cadena_queda_restringido_a_cloudflare_y_el_normal_conserva_el_catalogo` y las aserciones de `RedP2PServicio`/`P2PWebNode` |
| `dotnet build -c Release --no-incremental` en `VSC#/servidor` + `verificar_servidor.py` | **0 errores, 0 advertencias**; **157 OK, 0 FALLO** de 157 |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src`; sin bump de versión, sin etiquetas, sin release, sin comentarios GitHub |

### 13.6 Sesión sin historial — cloudflared efímero y purga al cerrar sesión (30-12-2026)

Petición del dueño: «cada vez que se cierre sesión, que no haya historial de sesión anterior para que no reconozca el mismo PC en Cloudflare». Cada sesión arranca cloudflared con un perfil aislado propio y, al cerrar sesión, se borra todo lo persistido por la sesión; la siguiente sesión estrena identidad de nodo (nuevo `nodo_id`/clave ECDSA P-256).

| Pieza | Cambio |
|---|---|
| `RedP2P/Tuneles/EstadoSesionTunel.cs` (nuevo) | `CarpetaCloudflareSesion()` (carpeta temporal única por proceso `%TEMP%/WoldVirtualP2P3D/cf-sesion-<guid>`, override `WVP_CLOUDFLARE_SESION_DIR`); `AplicarPerfilEfimero(ProcessStartInfo)` redirige solo al proceso hijo `HOME`/`USERPROFILE` a esa carpeta y `APPDATA`/`LOCALAPPDATA` a su interior (`AppData/Roaming`, `AppData/Local`), de modo que cloudflared no lee ni escribe `%USERPROFILE%\.cloudflared` ni comparte estado entre sesiones; `LimpiarHistorialSesion()` idempotente y best-effort borra: carpeta efímera de cloudflared, `%USERPROFILE%\.cloudflared`, `%LOCALAPPDATA%\cloudflared`, todos los `tunnel-*.pid`, la identidad del nodo, `canal_local.json` y `p2p_session.json` (perfil local y Godot). Conserva `cloudflared.exe` (binario, no es identidad). Respeta overrides `WVP_PROFILE_ROOT`/`WVP_GODOT_USERDATA_ROOT`/`WVP_CLOUDFLARE_HOME`/`WVP_CANAL_LOCAL_RUTA`/`WVP_IDENTIDAD_RUTA`/`WVP_TUNNEL_PID_DIR` |
| `RedP2P/SenalTunel.cs` | `IdentidadNodo.Compartida` pasa de `Lazy<T>` a caché con bloqueo para poder olvidarla; nuevo `IdentidadNodo.OlvidarCompartida()` limpia la caché en memoria y borra el `identidad_nodo.json` persistido (devuelve la ruta borrada o `null`) |
| `RedP2P/TunnelProcessRegistry.cs` | Nuevo `OlvidarTodos()`: borra todos los `tunnel-*.pid` de la carpeta de PIDs y devuelve las rutas eliminadas |
| Lanzadores de cloudflared | `P2PTunnelManager.EjecutarIntentoAsync` y `GestorProcesosTunel.IniciarAsync` aplican `AplicarPerfilEfimero` cuando el proveedor es Cloudflare; `p2pipfsCS/EphemeralTunnelRunner.StartAsync` lo aplica cuando el ejecutable es cloudflared (túnel heredado del visor) |
| Cierre de sesión | `RedP2PServicio.Dispose()`, `P2PWebNode.Stop()` y `MainWindow` (`Closing` y `MostrarPantallaBienvenida`) llaman a `EstadoSesionTunel.LimpiarHistorialSesion()`; `ReiniciarConexionAsync` (reinicio a mitad de sesión) no purga identidad para no romper la cadena vigente |
| Pruebas | `Tests/EstadoSesionTunelTests.cs` (nuevo, `[Collection("Tuneles")]`): perfil aislado del usuario, purga completa + rotación de `NodoId` + idempotencia, conservación de `cloudflared.exe` y del resto del perfil; `EntornoAisladoSesion` aísla todas las rutas por variables de entorno y `CadenaEfimeraTests` lo usa para que el `Dispose` del servicio nunca toque el perfil real |

| Verificación declarada | Resultado medido |
|---|---|
| `dotnet test Tests/Visor3DTests.csproj -p:SkipGodotAssets=true --filter "EstadoSesionTunelTests|CadenaEfimeraTests|CatalogoTunelesTests|RotacionTunelesTests|TunelTests|SenalTunelTests"` (`DOTNET_ROLL_FORWARD=Major`) | **60/60 superadas** |
| Suite completa `dotnet test Tests/Visor3DTests.csproj -p:SkipGodotAssets=true` | **240/241**; único fallo `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, preexistente y ambiental (también falla aislado: con `SkipGodotAssets=true` no se copian los assets de Godot que necesita `AppExtractor.EnsureExtracted`); sin relación con este cambio |
| `dotnet build -c Release --no-incremental` en `VSC#/servidor` + `verificar_servidor.py` | **0 errores, 0 advertencias**; **157 OK, 0 FALLO** de 157 (`SenalTunel.cs` se enlaza como fuente en el servidor y compila con `OlvidarCompartida`) |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src`; sin bump de versión, sin etiquetas, sin release, sin comentarios GitHub |

### 13.7 Paquete local v2.9.12.6 — visor con todo lo desarrollado hoy + servidor unificado (30-12-2026)

Petición del dueño: con el PCK de referencia (`Actualizaciones/WoldVirtual3DP2P_pckof.pck`) y el visor de referencia (`Actualizaciones/WoldVirtualP2P3Dv2.9.7.exe`), crear `Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/` con todo lo necesario para incorporar a `WoldVirtualP2P3Dv2.9.12.6.exe` lo desarrollado hoy, **sin subirlo hasta probarlo bien**.

| Pieza | Detalle |
|---|---|
| `Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe` | Visor self-contained single-file `win-x64` publicado desde `DevQoderIA` (F7 servidor unificado, F8 cadena efímera, solo Cloudflare, sesión sin historial, PSNRL efímero). 828 468 704 B; SHA-256 `65cc9959db9454c492abc5a735c0e7ef4645cd99d8ba39fe34ca831676fa5d13`; PE `FileVersion`/`ProductVersion` `2.9.12.6`, `ProductName`/`OriginalFilename` `DAOLCDMWoldVirtualP2P3Dv2.9.12.6(.dll)`, `CompanyName` `WoldVirtualP2P3D` |
| Versión | Sin tocar `src/VERSION.json` (sigue `2.9.12`, semver de 3 partes que exige `version_unica.py`): `-p:WoldVersion=2.9.12.6 -p:AssemblyVersion=2.9.12.6 -p:FileVersion=2.9.12.6 -p:Version=2.9.12.6 -p:InformationalVersion=2.9.12.6 -p:IncludeSourceRevisionInInformationalVersion=false`, mismo patrón que 2.9.12.4/2.9.12.5. Se corrigió de paso `version_unica.py --comprobar` (variable `partes` sin definir tras el merge `a6988233`) |
| Insumos embebidos | PCK oficial `6ad8f0e6…` (517 086 644 B, `MundoPckPath=Actualizaciones/WoldVirtual3DP2P_pckof.pck`); `LuciaRuntimePath=<lucia_runtime.zip 703d112f… 59 844 384 B, 2160 entradas, testzip OK>` extraído íntegro de la copia local del exe `2.9.12.3` (`CONTRUCCION/CelebroLC/STMPY/.../Actualizaciones/WoldVirtualP2P3Dv2.9.12.3.exe`): es el runtime que usaron 2.9.12.4/2.9.12.5 y trae `src/STM_BKCH/stm_bkch1/servidor_oficial.py`; el del exe 2.9.7 de referencia es anterior (2107 entradas, sin `servidor_oficial.py`) y se descartó para embeber. `godot_exe.zip` `ef472613…` y `constructor_godot.zip` `dff13c89…` desde `CopiaDeSeguridad` (mismos hashes que 2.9.12.3). `OmitirPaqueteVolatil=true` |
| Verificación del exe | Carving por hash: `Visor3D.wvp3d.pck` `6ad8f0e6…` en offset 157 513 580 (517 086 644 B); ZIP embebidos `ef472613…` (86 155 888 B), `dff13c89…` (3 355 B), `703d112f…` (59 844 384 B); sin blob `actualizacion_v2.8.4.zip`. `dotnet publish` exit 0, 0 errores, 18 advertencias preexistentes |
| Autopruebas del exe | `--update-selftest` 4/4 OK; `--seguridad-selftest` 26 OK + 2 fallos (`ZeroTrust_PathTraversal_Rechazo`, `ZeroTrust_Argumentos_SinSupresion`) y `--webnodo-selftest` 9 OK + 1 fallo (`binario del visor localizable…`, por el renombrado público del asset), **idénticos al exe de referencia público `2.9.12.3`**: preexistentes/ambientales, no regresiones |
| `WoldVirtualServidorUnificado_v2.9.12.6.exe` + `.zip` portable | Publicación self-contained single-file del servidor F7 (`dotnet publish -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true`, versión `2.9.12.6`; 96 717 478 B, SHA-256 `cafadb7d…`; zip 41 697 272 B, SHA-256 `bd1cf074…` con `puente/puente_python.py` y `LEEME_SERVIDOR.txt`). Humo aislado: `GET /` 200 (`version 2.9.12.6`, 12 módulos), `/api/health ok:true`, `/api/cadena/estado` y `/api/cadena/verificar` válidos |
| Metadatos y documentación | `release.json` (621 B, SHA-256 `84f66888…`, esquema de 2.9.12.5 con URL futura de GitHub), `SHA256SUMS` (295 B: exe, zip del servidor, `release.json`), `NOTAS_DE_CAMBIO_v2.9.12.6.md` (ES+EN) y `README.md` (contenido, insumos, pruebas y pasos de prueba local). `*.exe`, `*.zip`, `**/release.json` y `**/SHA256SUMS` están en `.gitignore`; solo se versionan las notas y el README (y las eliminaciones de los temporales) |
| Pendiente | **Sin subir a GitHub** (ni release ni assets) hasta que el dueño pruebe y autorice. Comando previsto en `README.md` |

| Verificación declarada | Resultado medido |
|---|---|
| Publish del visor (`Visor3D.csproj -c Release -r win-x64 --self-contained true`, propiedades de versión/PCK/runtime arriba) | exit 0; 0 errores; 18 advertencias preexistentes (CS0105/CS0168/CS0169/CS0649/CS0414) |
| Recursos embebidos en el exe publicado (`verificar_exe.py` sobre el ejecutable final) | PCK `6ad8f0e6…`, `lucia_runtime.zip` `703d112f…`, `godot_exe.zip` `ef472613…`, `constructor_godot.zip` `dff13c89…`; sin `actualizacion_volatil.zip` |
| Metadatos PE (PowerShell `VersionInfo`) | `FileVersion=2.9.12.6`, `ProductVersion=2.9.12.6`, `ProductName=DAOLCDMWoldVirtualP2P3Dv2.9.12.6`, `CompanyName=WoldVirtualP2P3D`; servidor: `FileVersion/ProductVersion=2.9.12.6` |
| Autopruebas del exe publicado vs baseline `2.9.12.3` | `--update-selftest` 4/4 OK; `--seguridad-selftest` 2 fallos en ambos; `--webnodo-selftest` 1 fallo en ambos → sin regresiones |
| Prueba de humo del servidor publicado (env `WVP_*` aislado, túnel/LucIA apagados) | Arriba en <45 s; `/` `version 2.9.12.6`, 12 módulos; `/api/health` `ok:true`; cadena válida (`WVP-CADENA-V1`, 0 eslabones) |
| Alcance | Solo rama `DevQoderIA`, solo `TLLDCD/src` (lectura de insumos/referencia fuera de `src` sin escribir nada allí); sin bump en `VERSION.json`, sin etiquetas, sin release ni subida a GitHub, sin comentarios GitHub |

### 13.8 Publicación de la release `WoldVirtualP2P3Dv2.9.12.6` + respaldo de la jornada + limpieza (30-12-2026)

Petición del dueño (autorización expresa): crear en GitHub Releases un tag `WoldVirtualP2P3Dv2.9.12.6` con descripción bilingüe ES+EN de qué hace el visor y cómo probarlo, y publicar además una copia de seguridad de todo lo desarrollado hoy, con la consiguiente limpieza **tras** subirla; sin salir de `TLLDCD/src` ni de la rama `DevQoderIA`.

**Release** — tag = título `WoldVirtualP2P3Dv2.9.12.6` (nombre literal pedido por el dueño; los tags anteriores eran `v2.9.12.x`), apuntando a `bd003c869e3c79e4f4c3bc212232abff499e752d` (ya con `release.json` alineado al tag real), publicada 2026-12-30T13:29:59Z, `--latest`: https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6. Cuerpo bilingüe: qué hace el visor (F7 servidor C# unificado de 12 módulos, F8 cadena efímera de túneles solo Cloudflare con gracia `dns-pendiente`, sesión sin historial, PSNRL efímero, fixes WebNodo/isla), cómo probarlo (7 pasos ES + 7 EN), tabla de assets, recursos embebidos, verificación declarada honestamente y respaldo. Compatibilidad OTA comprobada en código: `UpdateChecker.ParseVersion` sobre "WoldVirtualP2P3Dv2.9.12.6" da 2.0.0.0 y `ParseAssetVersion` da 2.9.12.6 → `MaxVersion` 2.9.12.6; `ElegirAsset` desempata por orden de assets, por eso el servidor suelto **no** es asset (va solo dentro del respaldo de builds). `WebNodoService.LeerReleaseLocal` usa `version`/`tag`/`assets[].url` coherentes con el tag real.

| Asset de la release | Bytes | SHA-256 (verificado en remoto) |
|---|---|---|
| `WoldVirtualP2P3Dv2.9.12.6.exe` | 828 472 800 | `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68` |
| `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` | 41 697 272 | `bd1cf0747d32786bf0939a466471cfcb377e22116491570d4ea7efeba634dc99` |
| `release.json` | 668 | `1ec7eb713edc8fbf35662059cd370ec2fb63536c351b2e89fbd684396503e4f5` |
| `SHA256SUMS` | 292 | `b532495a1ac1a5a8aaf269bd348bb220b5803e79e0eab65b3d22c53ee689cc31` |

**Respaldo de la jornada** (`Respaldo_DevQoderIA_2026-12-30_*`, construido en staging `TLLDCD/src/_respaldo_20261230_zip/` con `crear_respaldo.py` y subido como assets de la misma release; 11 assets remotos en total):

| Asset del respaldo | Bytes | SHA-256 (verificado en remoto) | Contenido |
|---|---|---|---|
| `..._fuente_v2.9.12.6.zip` | 347 573 | `fd39dbc2c91dfb5c032f5537bf99d3745120c71e3dca63cb73b4e2136c6eef7b` | 64 ficheros A/M de hoy en `TLLDCD/src` (`git diff --name-status 254fac31..HEAD --diff-filter=AM`), + `release.json`/`SHA256SUMS` finales + `_respaldo_meta/git_log_today.txt` + `README_RESPALDO.txt`; rutas relativas a `TLLDCD/src` |
| `..._builds_v2.9.12.6_part01.zip` | 1 096 642 922 | `1a13867978eff98c2e44a00150f746bcad737046f000fa7346d26b503d30b563` | `HerraMientas/bin` (1002 ficheros, 1 526 323 002 B sin comprimir) |
| `..._builds_v2.9.12.6_part02.zip` | 1 367 661 507 | `fa0145204f7c7966ac659ba2e406e370f8b947646417cb288a74448c987c9362` | `HerraMientas/obj` + `Tests/bin` (223 ficheros, 1 726 130 607 B) |
| `..._builds_v2.9.12.6_part03.zip` | 96 019 617 | `7360dbfbef0ff71eec231a365112d60421eaf82596805cf3ff6eaef2e8a71741` | `Tests/obj`, `Servidor.Tests/{bin,obj}`, `servidor/{bin,obj}`, `.pytest_cache`, servidor suelto `.exe` (576 ficheros, 218 743 965 B) |
| `..._MANIFIESTO.tsv` | 432 261 | `d08e24a86f38ea712daeced50161f7f9cb9f5bbc60746455eb3d31e2d84aa0af` | 1867 filas `parte/grupo/bytes/sha256/ruta` |
| `..._RESUMEN.json` | 2 768 | `0c981dc0acc072bacfb0cd37d36d2871b5f41ed72d13db4a7eb445a4c3278b92` | commit, rango, tag, URL, totales y lista de limpieza |
| `..._SHA256SUMS.txt` | 715 | `f06904fbb51131960692ec04266a16e13e8a9eca78bb9b87c713d714cec1eac6` | sumas de los 6 assets anteriores |

Restauración: descargar la fuente + las partes necesarias de la release y descomprimir en `TLLDCD/src` (los builds son regenerables con `dotnet build`). Verificación remota: los 11 assets (`gh release view --json assets`) coinciden en nombre, tamaño y digest `sha256` con lo local antes de tocar el disco.

**Limpieza posterior (solo tras verificación remota):** `HerraMientas/{bin,obj}`, `Tests/{bin,obj}`, `Servidor.Tests/{bin,obj}`, `VSC#/servidor/{bin,obj}`, `.pytest_cache` (3 374 480 096 B en builds) + los 3 binarios del paquete (`WoldVirtualP2P3Dv2.9.12.6.exe`, `WoldVirtualServidorUnificado_v2.9.12.6.exe`, `..._win-x64.zip` = 966 842 550 B, ya assets o respaldados) + 14 `__pycache__` (702 464 B) + staging `_release_20261230` (870 190 967 B) y `_respaldo_20261230_zip` (2 561 117 708 B): **7 773 272 556 B (7,24 GiB) liberados**. Se conservan en el paquete solo `README.md`, `NOTAS_DE_CAMBIO_v2.9.12.6.md`, `release.json` y `SHA256SUMS`; intactos insumos protegidos, `MTBGT/WoldVirtualP2P3D/avatares`, `.godot`, `WoldVirtual3DP2P_pckof.pck`, exe de referencia 2.9.7, `CopiaDeSeguridad/`, `godot_linux.zip`, `wvp3d.pck` y `src/VERSION.json` (sigue `2.9.12`). Los ficheros de staging que habían quedado en el índice (`addev` los había añadido) se retiran en el commit de cierre.
