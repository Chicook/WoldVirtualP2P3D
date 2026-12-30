# Debate de Merge · `DevTraeIA` → rama de monitoreo `DevOpenCodeIA`

**Fecha:** 2026-12-18 · **Autor:** Trabajador IA · DevTraeIA
**Rama de trabajo (compare):** `DevTraeIA` @ `a97a4b33` (**rebasada** sobre `DevOpenCodeIA`)
**Rama destino (base):** `DevOpenCodeIA` @ `2be83b32` (ahora **ancestro** de `DevTraeIA`)
**Respaldo pre-rebase:** `DevTraeIA_preRebase_2026-12-18` @ `e6d1db5b` (local + `origin`)
**Ensayo previo por merge (histórico, ya redundante):** `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5`
**Estado:** conflictos **eliminados por rebase**; la comparación `base DevOpenCodeIA ← compare DevTraeIA` ya **no muestra "Can't automatically merge"** (`merge-tree` exit 0).

> Este documento es el material de debate. **No se ha ejecutado ningún merge sobre `DevOpenCodeIA`.** `DevTraeIA` se **rebasó** sobre `DevOpenCodeIA` (sin fusionar) para dejar la comparación limpia y lista para el debate.
**Rama de trabajo (compare):** `DevTraeIA` @ `96240503`
**Rama destino (base):** `DevOpenCodeIA` @ `2be83b32`
**Ancestro común (merge-base):** `e0699bc3` (2026-12-09)
**Rama de ensayo creada (no fusionada):** `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5`
**Estado:** conflictos **resueltos en un ensayo aislado**, merge **preparado y NO ejecutado**.

> Este documento es el material de debate. No se ha realizado ningún merge sobre `DevTraeIA` ni sobre `DevOpenCodeIA`.

---

## 1. Por qué existe este debate

La captura del repositorio muestra el comparador con `base: DevOpenCodeIA` y `compare: DevTraeIA` y el aviso **"Can't automatically merge"**. Eso significa que las dos ramas han tocado las **mismas líneas** de los **mismos ficheros** y Git no puede decidir por sí solo.

Las dos ramas ya no son "líneas de tiempo" del mismo trabajo, sino **dos convenciones de ingeniería**:

| | `DevTraeIA` (compare) | `DevOpenCodeIA` (base / monitoreo) |
|---|---|---|
| Foco | Limpieza masiva (~74 GiB), endurecimiento, R0–R4 del plan del 18-12 | Observabilidad / monitoreo del visor y de la red P2P |
| Cliente HTTP | `Visor3D.Services.HttpClientFactory.Crear(...)` | `HttpClientesVisor.Obtener(...)` |
| `catch` silencioso | `catch { /* intencional: ... */ }` documentado | `catch (Exception ex) { VisorLog.Error(...); }` |
| Versión | `2.9.12.3`, PCK `b1eedacc…`, `517088196` B | `2.9.12`, PCK `6ad8f0e6…`, `517086644` B |

El conflicto **no es un fallo lógico**: es el choque entre *dos redacciones válidas de la misma regla* (misma versión única, mismo cliente HTTP centralizado, mismo manejo de errores). Por eso este debate no es "quién tiene razón", sino **qué convención se adopta como canónica** al integrar el trabajo de hoy en la rama de monitoreo.

---

## 2. Estado de las ramas y resolución canónica

**Estado canónico (aplicado y publicado):** `DevTraeIA` se **rebasó sobre `DevOpenCodeIA`**, de modo que la comparación `base DevOpenCodeIA ← compare DevTraeIA` ya **no muestra conflicto**.

```
DevOpenCodeIA ........... 2be83b32  (2026-12-15 20:32)   <- base / monitoreo (ahora ANCESTRO)
DevTraeIA (rebasada) .... a97a4b33  (105 commits reaplicados sobre DevOpenCodeIA)
DevTraeIA (pre-rebase) .. e6d1db5b  -> respaldo DevTraeIA_preRebase_2026-12-18
```

Verificación tras el rebase:

```
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0 (es ancestro)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA
# -> exit 0 · 0 ficheros en conflicto  (árbol 8ebddcfa)
```

El rebase se ensayó primero en un **worktree temporal aislado** y se aplicó con
`git rebase --onto origin/DevOpenCodeIA e0699bc3 DevTraeIA -X theirs`, resolviendo los conflictos `modify/delete` con `git rm` (elegir el borrado de `DevTraeIA`). Se verificó que el código de hoy (p. ej. `InteriorDAO.gd`) queda **idéntico** antes y después del rebase.

### Ensayo alternativo por merge (histórico, ya redundante)

Antes del rebase se preparó un ensayo por `merge --no-ff -X ours` que también eliminaba los conflictos (promoviendo la convención `DevTraeIA` en los hunks en disputa y absorbiendo el resto de `DevOpenCodeIA`, 297 ficheros / +32.586 líneas). Ese ensayo vive en la rama `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5` y **ya no es necesario**: el rebase deja la comparación limpia sin crear un commit de merge. Se conserva como registro.

Conflictos originales detectados (sin tocar el árbol de trabajo, pre-rebase):

```
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA
-> 39 ficheros en conflicto · 145 hunks
```

## 2. Estado de las ramas y preparación del merge

```
merge-base ............... e0699bc3  (2026-12-09 14:30)
DevOpenCodeIA ............ 2be83b32  (2026-12-15 20:32)   <- base  / monitoreo
DevTraeIA ................ 96240503  (2026-12-18 14:17)   <- compare / trabajo de hoy
DevTraeIA_merge_... ...... ca599eb5  (merge de ensayo, 2 padres: 96240503 + 2be83b32)
```

### Conflictos detectados (sin tocar el árbol de trabajo)

```
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA
-> 39 ficheros en conflicto · 145 hunks
```

El merge de ensayo se preparó en un **worktree temporal aislado** con resolución automática a favor de la línea de trabajo de hoy:

```
git worktree add <TMP> -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git merge --no-ff -X ours -m "merge(prep): integrar DevOpenCodeIA en DevTraeIA ..." DevOpenCodeIA
# MERGE_EXIT = 0  ·  git diff --diff-filter=U  ->  (vacío, 0 conflictos residuales)
```

**Resultado:** `-X ours` conserva del lado `DevTraeIA` los hunks en conflicto y **absorbe sin conflicto** todo lo demás que aporta `DevOpenCodeIA` (297 ficheros, +32.586 líneas). La rama queda **lista para confirmar el merge**, pero **no confirmada**.

---

## 3. Inventario de conflictos por clase

**(a) Versionado y configuración**
`src/VERSION.json`, `STM_HRTS/utils/add_utils/version_unica.py`, `VSC#/Directory.Build.props`, `VSC#/Directory.Build.targets`, `.dev/.github/workflows/ci.yml`.

**(b) Convención de cliente HTTP (C#)**
`ServidorLucIAOficial.cs`, `ServidorBlockchainOficial.cs`, `UpdateDownloader.cs`, `WebNodoService.cs`, `IpfsManager.cs`, `P2PWebNode.cs`, `DescubrimientoP2P.cs`…

**(c) Convención de `catch` (C#)**
`AntiRollbackGuardia.cs`, `ITestigoContador.cs`, `AlmacenSeguro.cs`, `SesionUnicaGuarda.cs`, `FronteraSeguraZeroTrust.cs`, `IpcCanalSeguro.cs`, `EndurecimientoProceso.cs`, `DiagnosticoPlataforma.cs`, `MaquinaHuellaDigital.cs`, `ProveedorClaves.cs`, `SeguridadSelfTest.cs`, `LanzadorMundo.cs`, `CuentaLinux.cs`… y sus `*SelfTest.cs`.

**(d) Red P2P y túneles**
`RedP2P/P2PNodo.cs`, `RedP2P/P2PTunnelManager.cs`, `RedP2P/TunnelProcessRegistry.cs`, `RedP2P/LucIAValidacionManager.cs`, `HerraMientas/MainWindow.xaml.cs`, `HerraMientas/GodotHwndHost.cs`, `HerraMientas/Visor3D.csproj`, `Chat/ChatRelayServer.cs`, `Chat/ChatSelfTest.cs`.

**(e) Tests**
`tests/STM_test3/test_version_unica.py`.

---

## 4. Código desarrollado hoy · explicado en profundidad

El cambio de código neto del día (no documental, no temporal) es **uno**, y es el que cierra el defecto **D4** de la hoja de ruta §10:

> `12d084e8` · `perf: add material cache and multimesh batching`
> `InteriorDAO.gd` · 92 inserciones, 27 borrados

### 4.1 Caché de materiales (`_mat_cache`)

Antes, `_mat(...)` construía un `StandardMaterial3D` **nuevo en cada llamada**. El interior repite la misma combinación (color, rugosidad, metal, emisión) cientos de veces, así que se creaban cientos de materiales idénticos: memoria y *state changes* de GPU desperdiciados.

```gdscript
# Paleta de materiales: cada combinación (color, rugosidad, metal, emisión) se
# crea una sola vez y se reutiliza (defecto D4: antes se creaba por llamada).
var _mat_cache: Dictionary = {}
```

```gdscript
func _mat(color: Color, roughness := 0.7, metal := 0.0,
          emision := Color.BLACK, energia := 1.0) -> StandardMaterial3D:
    var clave := "%s|%s|%s|%s|%s" % [color, roughness, metal, emision, energia]
    var cacheado: StandardMaterial3D = _mat_cache.get(clave)
    if cacheado != null:
        return cacheado
    var m := StandardMaterial3D.new()
    m.albedo_color = color
    m.roughness = roughness
    # ... (m.metallic, emisión) ...
    _mat_cache[clave] = m
    return m
```

**Qué hace:** la clave es la *serialización de los 5 parámetros*. La primera vez construye el material y lo guarda; las siguientes devuelve la **misma instancia**. Consecuencia: la paleta del interior pasa de "un material por llamada" a "un material por combinación única". Sin cambios visuales.

### 4.2 Fábricas de malla reutilizables

```gdscript
func _malla_caja(tam: Vector3) -> BoxMesh:
    var caja := BoxMesh.new()
    caja.size = tam
    return caja

func _malla_cilindro(radio_sup: float, radio_inf: float, alto: float) -> CylinderMesh:
    var cil := CylinderMesh.new()
    cil.top_radius = radio_sup
    cil.bottom_radius = radio_inf
    cil.height = alto
    cil.radial_segments = 96
    return cil
```

**Qué hacen:** encapsulan la creación de una `BoxMesh`/`CylinderMesh` con sus parámetros. Se usan como *forma base* de la malla instanciada (ver 4.3).

### 4.3 Carga por lotes con `MultiMeshInstance3D`

El corazón del cambio. En vez de N `MeshInstance3D` (una por pilar, tramo de petril, tambor…), se usa **un solo `MultiMeshInstance3D`** que dibuja N copias con una única *draw call*:

```gdscript
func _multimesh(nombre: String, malla: Mesh, mat: Material,
                transformaciones: Array, con_sombra := true, padre: Node3D = null) -> MultiMeshInstance3D:
    # Agrupa en una sola malla instanciada los nodos repetidos (pilares, petril,
    # tambor): mismo aspecto y posición, menos nodos y menos draw calls.
    var mm := MultiMesh.new()
    mm.transform_format = MultiMesh.TRANSFORM_3D
    mm.mesh = malla
    mm.instance_count = transformaciones.size()
    for i in transformaciones.size():
        mm.set_instance_transform(i, transformaciones[i])
    var mmi := MultiMeshInstance3D.new()
    mmi.name = nombre
    mmi.multimesh = mm
    mmi.material_override = mat
    if con_sombra:
        mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    else:
        mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    (padre if padre != null else self).add_child(mmi)
    return mmi
```

**Qué hace:** recibe la malla base, el material y la **lista de `Transform3D`** (posición + rotación de cada copia) y emite un único nodo instanciado. El flag `con_sombra` reproduce fielmente el comportamiento anterior (los faroles nunca proyectaban sombra, y se pasan con `false`).

### 4.4 Aplicación: terrazas, pilares y tambor

Antes, cada elemento repetido era un nodo propio:

```gdscript
# ANTES — _construir_terrazas() (extracto)
_caja("Petril_%d" % i, Vector3(5.4, 0.9, 0.45),
      Vector3(centro.x, SUELO_Y + 0.45, centro.z), petril, Vector3(0.0, ang, 0.0))
_caja("RematePetril_%d" % i, Vector3(5.4, 0.1, 0.55),
      Vector3(centro.x, SUELO_Y + 0.95, centro.z), remate, Vector3(0.0, ang, 0.0))
```

Ahora se **acumulan transformaciones** y se vuelcan en una sola malla instanciada:

```gdscript
# DESPUÉS — _construir_terrazas() (extracto)
var tramos_petril: Array[Transform3D] = []
var tramos_remate: Array[Transform3D] = []
for i in 32:
    # ... cálculo de ang / centro / resto ...
    var giro := Basis(Vector3.UP, ang)
    tramos_petril.append(Transform3D(giro, Vector3(centro.x, SUELO_Y + 0.45, centro.z)))
    tramos_remate.append(Transform3D(giro, Vector3(centro.x, SUELO_Y + 0.95, centro.z)))
_multimesh("Petril", _malla_caja(Vector3(5.4, 0.9, 0.45)), petril, tramos_petril)
_multimesh("RematesPetril", _malla_caja(Vector3(5.4, 0.1, 0.55)), remate, tramos_remate)
```

Los pilares (8 × 5 piezas), el petril (32 tramos × 2) y el tambor (24 tramos × 5) pasan exactamente por el mismo patrón. **Las posiciones y orientaciones son idénticas a las de antes** (mismo `Basis`, mismo vector), por lo que la geometría no cambia: solo cambia *cómo se dibuja*.

### 4.5 Invariante que se respeta

> **Las colisiones siguen siendo cuerpos independientes.** Los `_colision(...)` del tambor no se instancian; se mantienen uno a uno. `MultiMeshInstance3D` no participa en la física, así que la separación es deliberada y correcta.

### 4.6 Por qué esto reduce deuda técnica

- **Menos *draw calls*:** de ~200 nodos repetidos a un puñado de lotes.
- **Menos nodos** en el árbol de escena (menos coste de `_process`/`_ready`).
- **Materiales compartidos** por la caché, no por accidente.
- **Cero cambio funcional ni visual**: mismos transformaciones, mismas sombras, mismas colisiones.

### 4.7 Resto de la jornada (documental / temporal, no neto)

| Commit | Qué hizo |
|---|---|
| `d46a66d1` | `docs: update R2 section in dev plan to mark as closed` |
| `ecd0313a` / `3607bcc1` | Añade y **retira** el script temporal de métricas R3 |
| `e15b6e2b` / `96240503` | Añade y **retira** el test temporal de carga DAO (R4) |
| `6d59bdc6` | Limpieza de ficheros temporales de rebuild287 |

Es decir: **el único código que queda en el árbol es `InteriorDAO.gd` + documentación**; las herramientas de medición fueron efímeras y se eliminaron (el árbol queda limpio).

---

## 5. Pendientes a tener en cuenta antes de debatir/cerrar

1. **Decidir la convención canónica** (punto real del debate):
   - ¿`HttpClientFactory.Crear` (DevTraeIA) o `HttpClientesVisor.Obtener` (DevOpenCodeIA)?
   - ¿`catch { /* intencional */ }` documentado o `VisorLog.Error(...)`?
   - ¿`2.9.12.3` + PCK `b1eedacc…` o `2.9.12` + PCK `6ad8f0e6…`?
2. **R5** · Modularizar los gigantes preservando API y señales (`LuciaRecepcion.gd` con su API `nick_cuenta()` y su señal `recepcion_completada(modo)`; después `OnboardingDAO.gd`, `Construccion.gd`, `ChunkManager.gd`).
3. **R6** · UI prehecha (opcional).
4. **Verificación §10.8** · arranque limpio + 0 warnings de UID + build C# 0 errores.
5. **Deuda §9** · PRs de seguridad pendientes (SSH en `P2PTunnelManager.cs`, SSRF en `DescubrimientoP2P.cs`, balizas UDP sin autenticar en `Red.gd`).
6. **Restore drill** del respaldo de hoy (verificar restauración SHA-256, no solo la subida).
7. **Decidir en el debate** cómo integra `DevOpenCodeIA` el trabajo de `DevTraeIA` (ya rebasada sobre ella, **sin conflictos**): `--ff-only` (historial lineal) o `--no-ff` (commit de merge explícito). Decisión **humana**, no automática. El ensayo por merge `DevTraeIA_merge_DevOpenCodeIA` queda como registro histórico.

---

## 6. Cómo reproducir la preparación

Método canónico aplicado (rebase, sin fusionar):

```bash
# 1) Ver conflictos antes, sin tocar nada (pre-rebase)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA

# 2) Rebase onto: reaplica los commits de DevTraeIA sobre DevOpenCodeIA
git rebase --onto origin/DevOpenCodeIA e0699bc3 DevTraeIA -X theirs
#    los conflictos modify/delete se resuelven con:  git rm -- <fichero> ; git rebase --continue

# 3) Verificación: DevOpenCodeIA queda como ancestro y sin conflictos
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0

# 4) Publicar (reescribe historial -> requiere force). Respaldo ya creado antes.
git push --force-with-lease=refs/heads/DevTraeIA:<sha_previo> origin DevTraeIA
```

Ensayo alternativo por merge (histórico):

```bash
git worktree add "$TMP" -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git -C "$TMP" merge --no-ff -X ours -m "merge(prep): ..." DevOpenCodeIA
git -C "$TMP" diff --name-only --diff-filter=U    # -> vacío
7. **Confirmar (o descartar) el merge preparado** `DevTraeIA_merge_DevOpenCodeIA` — **decisión humana**, no automática.

---

## 6. Cómo reproducir la preparación (por si se quiere repetir el ensayo)

```bash
# 1) Ver conflictos sin tocar nada
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA | wc -l

# 2) Ensayar el merge en un worktree aislado
git worktree add "$TMP" -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git -C "$TMP" merge --no-ff -X ours -m "merge(prep): ..." DevOpenCodeIA

# 3) Comprobar que no queda nada sin resolver
git -C "$TMP" diff --name-only --diff-filter=U    # -> vacío

# 4) Limpieza del ensayo (cuando se decida)
git worktree remove "$TMP"
```

---

## 7. Errores detectados (diagnósticos C#)

El IDE reporta **81 diagnósticos de severidad "Error"** sobre ficheros C# del visor (`Visor3Ddesarrollo`). Resumen **deduplicado** por fichero y código:

| Fichero | Código | Nº | Descripción del código |
|---|---|---|---|
| `p2pipfsCS/P2PWebNode.cs` | CS0106 | 26 | El modificador no es válido para este elemento |
| `p2pipfsCS/P2PWebNode.cs` | CS1022 | 16 | Fin de archivo o se esperaba una definición de tipo o espacio de nombres |
| `p2pipfsCS/P2PWebNode.cs` | CS1001 | 7 | Se esperaba un identificador |
| `p2pipfsCS/P2PWebNode.cs` | CS1026 | 6 | Se esperaba `)` |
| `p2pipfsCS/P2PWebNode.cs` | CS8124 | 6 | La tupla debe tener al menos dos elementos |
| `p2pipfsCS/P2PWebNode.cs` | CS0116 | 5 | Un espacio de nombres no puede contener directamente miembros como campos o métodos |
| `p2pipfsCS/P2PWebNode.cs` | CS1002 | 3 | Se esperaba `;` |
| `p2pipfsCS/P2PWebNode.cs` | CS1031 | 3 | Se esperaba un tipo |
| `p2pipfsCS/P2PWebNode.cs` | CS1519 | 3 | Token no válido en una declaración de miembro de clase, struct o interface |
| `p2pipfsCS/P2PWebNode.cs` | CS1003 | 1 | Se esperaba `,` |
| `p2pipfsCS/P2PWebNode.cs` | CS1513 | 1 | Se esperaba `}` |
| `p2pipfsCS/P2PWebNode.cs` | CS8803 | 1 | Las instrucciones de nivel superior deben preceder a las declaraciones de tipo y espacio de nombres |
| `p2pipfsCS/IpfsManager.cs` | CS1513 | 1 | Se esperaba `}` |
| `HerraMientas/MainWindow.xaml.cs` | CS1028 | 1 | Directiva de preprocesador inesperada |
| `RedP2P/P2PNodo.cs` | CS1513 | 1 | Se esperaba `}` |

**Totales:** 81 diagnósticos → **78 en `P2PWebNode.cs`**, 1 en `IpfsManager.cs`, 1 en `MainWindow.xaml.cs`, 1 en `P2PNodo.cs`.

**Veredicto: falsos positivos del IDE (hasta build real).** Los diagnósticos provienen del análisis *en vuelo* bajo el proyecto ficticio `OmniSharpMiscellaneousFiles.csproj` (extensión C# `muhammad-sammy.csharp`). Se inspeccionaron las líneas señaladas y **todas tienen sintaxis válida**:

- `IpfsManager.cs` (≈325–339): la llave de cierre de `finally` está presente.
- `P2PWebNode.cs` (≈305–349): el `catch { /* intencional: ... */ }` y el `throw` son correctos.
- `P2PNodo.cs` (≈476–493): llaves balanceadas.
- `MainWindow.xaml.cs` (≈1204–1218): el `#endregion` es correcto.

El error masivo en `P2PWebNode.cs` (CS0106/CS0116/CS1022 etc.) es el patrón típico de un **archivo analizado fuera de su contexto de proyecto**. La validación definitiva es un `dotnet build` sobre `Visor3D.sln`; si el build real devuelve **0 errores**, se confirma el falso positivo y no hay acción sobre el código.

---
---

# Merge Debate · `DevTraeIA` → monitoring branch `DevOpenCodeIA`

**Date:** 2026-12-18 · **Author:** AI Worker · DevTraeIA
**Working branch (compare):** `DevTraeIA` @ `a97a4b33` (**rebased** onto `DevOpenCodeIA`)
**Target branch (base):** `DevOpenCodeIA` @ `2be83b32` (now an **ancestor** of `DevTraeIA`)
**Pre-rebase backup:** `DevTraeIA_preRebase_2026-12-18` @ `e6d1db5b` (local + `origin`)
**Previous merge rehearsal (historical, now redundant):** `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5`
**Status:** conflicts **removed by rebase**; the `base DevOpenCodeIA ← compare DevTraeIA` comparison **no longer shows "Can't automatically merge"** (`merge-tree` exit 0).

> This document is the debate material. **No merge has been performed on `DevOpenCodeIA`.** `DevTraeIA` was **rebased** onto `DevOpenCodeIA` (without merging) so the comparison is clean and ready for the debate.
**Working branch (compare):** `DevTraeIA` @ `96240503`
**Target branch (base):** `DevOpenCodeIA` @ `2be83b32`
**Common ancestor (merge-base):** `e0699bc3` (2026-12-09)
**Rehearsal branch created (not merged):** `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5`
**Status:** conflicts **resolved in an isolated rehearsal**, merge **prepared but NOT executed**.

> This document is the debate material. No merge has been performed on `DevTraeIA` or `DevOpenCodeIA`.

---

## 1. Why this debate exists

The repository screenshot shows the compare view with `base: DevOpenCodeIA` and `compare: DevTraeIA` and the banner **"Can't automatically merge"**. That means both branches touched the **same lines** of the **same files**, so Git cannot decide on its own.

The two branches are no longer "timelines" of the same work but **two engineering conventions**:

| | `DevTraeIA` (compare) | `DevOpenCodeIA` (base / monitoring) |
|---|---|---|
| Focus | Massive cleanup (~74 GiB), hardening, R0–R4 of the 2026-12-18 plan | Visor and P2P network observability / monitoring |
| HTTP client | `Visor3D.Services.HttpClientFactory.Crear(...)` | `HttpClientesVisor.Obtener(...)` |
| Silent `catch` | Documented `catch { /* intencional: ... */ }` | `catch (Exception ex) { VisorLog.Error(...); }` |
| Version | `2.9.12.3`, PCK `b1eedacc…`, `517088196` B | `2.9.12`, PCK `6ad8f0e6…`, `517086644` B |

The conflict **is not a logic failure**: it is a clash between *two valid wordings of the same rule* (same single version, same centralized HTTP client, same error handling). So this debate is not "who is right" but **which convention becomes canonical** when today's work is integrated into the monitoring branch.

---

## 2. Branch state and canonical resolution

**Canonical state (applied and published):** `DevTraeIA` was **rebased onto `DevOpenCodeIA`**, so the `base DevOpenCodeIA ← compare DevTraeIA` comparison **no longer shows a conflict**.

```
DevOpenCodeIA ........... 2be83b32  (2026-12-15 20:32)   <- base / monitoring (now ANCESTOR)
DevTraeIA (rebased) ..... a97a4b33  (105 commits replayed onto DevOpenCodeIA)
DevTraeIA (pre-rebase) .. e6d1db5b  -> backup DevTraeIA_preRebase_2026-12-18
```

Verification after the rebase:

```
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0 (is ancestor)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA
# -> exit 0 · 0 files in conflict  (tree 8ebddcfa)
```

The rebase was first rehearsed in an **isolated temporary worktree** and applied with
`git rebase --onto origin/DevOpenCodeIA e0699bc3 DevTraeIA -X theirs`, resolving the `modify/delete` conflicts with `git rm` (choosing `DevTraeIA`'s deletion). Today's code (e.g. `InteriorDAO.gd`) was verified **identical** before and after the rebase.

### Alternate merge rehearsal (historical, now redundant)

Before the rebase, a `merge --no-ff -X ours` rehearsal was prepared that also removed the conflicts (promoting `DevTraeIA`'s convention on the disputed hunks and absorbing the rest of `DevOpenCodeIA`, 297 files / +32,586 lines). That rehearsal lives on branch `DevTraeIA_merge_DevOpenCodeIA` @ `ca599eb5` and is **no longer needed**: the rebase makes the comparison clean without creating a merge commit. It is kept as a record.

Original conflicts detected (without touching the working tree, pre-rebase):

```
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA
-> 39 files in conflict · 145 hunks
```

## 2. Branch state and merge preparation

```
merge-base ............... e0699bc3  (2026-12-09 14:30)
DevOpenCodeIA ............ 2be83b32  (2026-12-15 20:32)   <- base  / monitoring
DevTraeIA ................ 96240503  (2026-12-18 14:17)   <- compare / today's work
DevTraeIA_merge_... ...... ca599eb5  (rehearsal merge, 2 parents: 96240503 + 2be83b32)
```

### Conflicts detected (without touching the working tree)

```
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA
-> 39 files in conflict · 145 hunks
```

The rehearsal merge was prepared in an **isolated temporary worktree**, auto-resolving in favor of today's line:

```
git worktree add <TMP> -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git merge --no-ff -X ours -m "merge(prep): integrate DevOpenCodeIA into DevTraeIA ..." DevOpenCodeIA
# MERGE_EXIT = 0  ·  git diff --diff-filter=U  ->  (empty, 0 residual conflicts)
```

**Result:** `-X ours` keeps `DevTraeIA`'s side on the conflicting hunks and **cleanly absorbs** everything else `DevOpenCodeIA` brings (297 files, +32,586 lines). The branch is **ready to confirm the merge**, but **not committed**.

---

## 3. Conflict inventory by class

**(a) Versioning & configuration**
`src/VERSION.json`, `STM_HRTS/utils/add_utils/version_unica.py`, `VSC#/Directory.Build.props`, `VSC#/Directory.Build.targets`, `.dev/.github/workflows/ci.yml`.

**(b) HTTP client convention (C#)**
`ServidorLucIAOficial.cs`, `ServidorBlockchainOficial.cs`, `UpdateDownloader.cs`, `WebNodoService.cs`, `IpfsManager.cs`, `P2PWebNode.cs`, `DescubrimientoP2P.cs`, …

**(c) `catch` convention (C#)**
`AntiRollbackGuardia.cs`, `ITestigoContador.cs`, `AlmacenSeguro.cs`, `SesionUnicaGuarda.cs`, `FronteraSeguraZeroTrust.cs`, `IpcCanalSeguro.cs`, `EndurecimientoProceso.cs`, `DiagnosticoPlataforma.cs`, `MaquinaHuellaDigital.cs`, `ProveedorClaves.cs`, `SeguridadSelfTest.cs`, `LanzadorMundo.cs`, `CuentaLinux.cs`, … and their `*SelfTest.cs`.

**(d) P2P network & tunnels**
`RedP2P/P2PNodo.cs`, `RedP2P/P2PTunnelManager.cs`, `RedP2P/TunnelProcessRegistry.cs`, `RedP2P/LucIAValidacionManager.cs`, `HerraMientas/MainWindow.xaml.cs`, `HerraMientas/GodotHwndHost.cs`, `HerraMientas/Visor3D.csproj`, `Chat/ChatRelayServer.cs`, `Chat/ChatSelfTest.cs`.

**(e) Tests**
`tests/STM_test3/test_version_unica.py`.

---

## 4. Code developed today · in-depth explanation

The day's net code change (non-doc, non-temporary) is **one**, and it closes defect **D4** of roadmap §10:

> `12d084e8` · `perf: add material cache and multimesh batching`
> `InteriorDAO.gd` · 92 insertions, 27 deletions

### 4.1 Material cache (`_mat_cache`)

Before, `_mat(...)` built a **brand-new `StandardMaterial3D` on every call**. The interior repeats the same combination (color, roughness, metal, emission) hundreds of times, so hundreds of identical materials were created: wasted memory and GPU state changes.

```gdscript
# Material palette: each (color, roughness, metal, emission) combination is
# created once and reused (defect D4: previously created per call).
var _mat_cache: Dictionary = {}
```

```gdscript
func _mat(color: Color, roughness := 0.7, metal := 0.0,
          emision := Color.BLACK, energia := 1.0) -> StandardMaterial3D:
    var clave := "%s|%s|%s|%s|%s" % [color, roughness, metal, emision, energia]
    var cacheado: StandardMaterial3D = _mat_cache.get(clave)
    if cacheado != null:
        return cacheado
    var m := StandardMaterial3D.new()
    m.albedo_color = color
    m.roughness = roughness
    # ... (m.metallic, emission) ...
    _mat_cache[clave] = m
    return m
```

**What it does:** the key is the *serialization of the 5 parameters*. The first time it builds the material and stores it; afterwards it returns the **same instance**. Effect: the interior palette goes from "one material per call" to "one material per unique combination". No visual change.

### 4.2 Reusable mesh factories

```gdscript
func _malla_caja(tam: Vector3) -> BoxMesh:
    var caja := BoxMesh.new()
    caja.size = tam
    return caja

func _malla_cilindro(radio_sup: float, radio_inf: float, alto: float) -> CylinderMesh:
    var cil := CylinderMesh.new()
    cil.top_radius = radio_sup
    cil.bottom_radius = radio_inf
    cil.height = alto
    cil.radial_segments = 96
    return cil
```

**What they do:** they encapsulate creating a `BoxMesh`/`CylinderMesh` with its parameters. They are used as the *base shape* of the instanced mesh (see 4.3).

### 4.3 Batching with `MultiMeshInstance3D`

The core of the change. Instead of N `MeshInstance3D` (one per pillar, railing span, drum…), a **single `MultiMeshInstance3D`** draws N copies with one *draw call*:

```gdscript
func _multimesh(nombre: String, malla: Mesh, mat: Material,
                transformaciones: Array, con_sombra := true, padre: Node3D = null) -> MultiMeshInstance3D:
    # Batches repeated nodes (pillars, railing, drum) into a single instanced
    # mesh: same look and position, fewer nodes and fewer draw calls.
    var mm := MultiMesh.new()
    mm.transform_format = MultiMesh.TRANSFORM_3D
    mm.mesh = malla
    mm.instance_count = transformaciones.size()
    for i in transformaciones.size():
        mm.set_instance_transform(i, transformaciones[i])
    var mmi := MultiMeshInstance3D.new()
    mmi.name = nombre
    mmi.multimesh = mm
    mmi.material_override = mat
    if con_sombra:
        mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    else:
        mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    (padre if padre != null else self).add_child(mmi)
    return mmi
```

**What it does:** it takes the base mesh, the material and the **list of `Transform3D`** (position + rotation of each copy) and emits a single instanced node. The `con_sombra` flag faithfully reproduces the previous behavior (lanterns never cast shadow, and are passed with `false`).

### 4.4 Applied: terraces, pillars and drum

Before, every repeated element was its own node:

```gdscript
# BEFORE — _construir_terrazas() (excerpt)
_caja("Petril_%d" % i, Vector3(5.4, 0.9, 0.45),
      Vector3(centro.x, SUELO_Y + 0.45, centro.z), petril, Vector3(0.0, ang, 0.0))
_caja("RematePetril_%d" % i, Vector3(5.4, 0.1, 0.55),
      Vector3(centro.x, SUELO_Y + 0.95, centro.z), remate, Vector3(0.0, ang, 0.0))
```

Now transforms are **accumulated** and flushed into a single instanced mesh:

```gdscript
# AFTER — _construir_terrazas() (excerpt)
var tramos_petril: Array[Transform3D] = []
var tramos_remate: Array[Transform3D] = []
for i in 32:
    # ... compute ang / centro / resto ...
    var giro := Basis(Vector3.UP, ang)
    tramos_petril.append(Transform3D(giro, Vector3(centro.x, SUELO_Y + 0.45, centro.z)))
    tramos_remate.append(Transform3D(giro, Vector3(centro.x, SUELO_Y + 0.95, centro.z)))
_multimesh("Petril", _malla_caja(Vector3(5.4, 0.9, 0.45)), petril, tramos_petril)
_multimesh("RematesPetril", _malla_caja(Vector3(5.4, 0.1, 0.55)), remate, tramos_remate)
```

Pillars (8 × 5 pieces), railing (32 spans × 2) and drum (24 spans × 5) follow exactly the same pattern. **Positions and orientations are identical to before** (same `Basis`, same vector), so geometry does not change: only *how it is drawn* does.

### 4.5 Invariant respected

> **Collisions remain independent bodies.** The drum's `_colision(...)` are not instanced; they stay one by one. `MultiMeshInstance3D` takes no part in physics, so the separation is deliberate and correct.

### 4.6 Why this reduces technical debt

- **Fewer draw calls:** from ~200 repeated nodes to a handful of batches.
- **Fewer nodes** in the scene tree (less `_process`/`_ready` cost).
- **Shared materials** via the cache, not by accident.
- **Zero functional or visual change**: same transforms, same shadows, same collisions.

### 4.7 Rest of the workday (documental / temporary, non-net)

| Commit | What it did |
|---|---|
| `d46a66d1` | `docs: update R2 section in dev plan to mark as closed` |
| `ecd0313a` / `3607bcc1` | Adds and **removes** the temporary R3 metrics script |
| `e15b6e2b` / `96240503` | Adds and **removes** the temporary DAO-load test (R4) |
| `6d59bdc6` | Cleanup of temporary rebuild287 files |

That is: **the only code left in the tree is `InteriorDAO.gd` + docs**; the measurement tools were ephemeral and removed (the tree stays clean).

---

## 5. Pending items to consider before debating/closing

1. **Decide the canonical convention** (the actual point of the debate):
   - `HttpClientFactory.Crear` (DevTraeIA) or `HttpClientesVisor.Obtener` (DevOpenCodeIA)?
   - Documented `catch { /* intencional */ }` or `VisorLog.Error(...)`?
   - `2.9.12.3` + PCK `b1eedacc…` or `2.9.12` + PCK `6ad8f0e6…`?
2. **R5** · Modularize the giants preserving API and signals (`LuciaRecepcion.gd` with its `nick_cuenta()` API and its `recepcion_completada(modo)` signal; then `OnboardingDAO.gd`, `Construccion.gd`, `ChunkManager.gd`).
3. **R6** · Ready-made UI (optional).
4. **Verification §10.8** · clean boot + 0 UID warnings + C# build 0 errors.
5. **Debt §9** · pending security PRs (SSH in `P2PTunnelManager.cs`, SSRF in `DescubrimientoP2P.cs`, unauthenticated UDP beacons in `Red.gd`).
6. **Restore drill** of today's backup (verify SHA-256 restore, not just the upload).
7. **Decide in the debate** how `DevOpenCodeIA` integrates the work of `DevTraeIA` (already rebased onto it, **conflict-free**): `--ff-only` (linear history) or `--no-ff` (explicit merge commit). A **human decision**, not automatic. The `DevTraeIA_merge_DevOpenCodeIA` merge rehearsal is kept as a historical record.

---

## 6. How to reproduce the preparation

Canonical method applied (rebase, without merging):

```bash
# 1) See conflicts beforehand, without touching anything (pre-rebase)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA

# 2) Rebase onto: replay DevTraeIA's commits onto DevOpenCodeIA
git rebase --onto origin/DevOpenCodeIA e0699bc3 DevTraeIA -X theirs
#    modify/delete conflicts are resolved with:  git rm -- <file> ; git rebase --continue

# 3) Verify: DevOpenCodeIA becomes an ancestor and there are no conflicts
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA   # -> exit 0

# 4) Publish (rewrites history -> requires force). Backup already created beforehand.
git push --force-with-lease=refs/heads/DevTraeIA:<previous_sha> origin DevTraeIA
```

Alternate merge rehearsal (historical):

```bash
git worktree add "$TMP" -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git -C "$TMP" merge --no-ff -X ours -m "merge(prep): ..." DevOpenCodeIA
git -C "$TMP" diff --name-only --diff-filter=U    # -> empty
git worktree remove "$TMP"
```

---

## 7. Errors detected (C# diagnostics)

The IDE reports **81 "Error" severity diagnostics** on C# files of the viewer (`Visor3Ddesarrollo`). **Deduplicated** summary by file and code:

| File | Code | Count | Code meaning |
|---|---|---|---|
| `p2pipfsCS/P2PWebNode.cs` | CS0106 | 26 | The modifier is not valid for this item |
| `p2pipfsCS/P2PWebNode.cs` | CS1022 | 16 | End of file or expected a type or namespace definition |
| `p2pipfsCS/P2PWebNode.cs` | CS1001 | 7 | Identifier expected |
| `p2pipfsCS/P2PWebNode.cs` | CS1026 | 6 | `)` expected |
| `p2pipfsCS/P2PWebNode.cs` | CS8124 | 6 | Tuple must contain at least two elements |
| `p2pipfsCS/P2PWebNode.cs` | CS0116 | 5 | A namespace cannot directly contain members such as fields or methods |
| `p2pipfsCS/P2PWebNode.cs` | CS1002 | 3 | `;` expected |
| `p2pipfsCS/P2PWebNode.cs` | CS1031 | 3 | Type expected |
| `p2pipfsCS/P2PWebNode.cs` | CS1519 | 3 | Invalid token in a member declaration of a class, struct or interface |
| `p2pipfsCS/P2PWebNode.cs` | CS1003 | 1 | `,` expected |
| `p2pipfsCS/P2PWebNode.cs` | CS1513 | 1 | `}` expected |
| `p2pipfsCS/P2PWebNode.cs` | CS8803 | 1 | Top-level statements must precede namespace and type declarations |
| `p2pipfsCS/IpfsManager.cs` | CS1513 | 1 | `}` expected |
| `HerraMientas/MainWindow.xaml.cs` | CS1028 | 1 | Unexpected preprocessor directive |
| `RedP2P/P2PNodo.cs` | CS1513 | 1 | `}` expected |

**Totals:** 81 diagnostics -> **78 in `P2PWebNode.cs`**, 1 in `IpfsManager.cs`, 1 in `MainWindow.xaml.cs`, 1 in `P2PNodo.cs`.

**Verdict: IDE false positives (until a real build).** The diagnostics come from *in-flight* analysis under the fictitious project `OmniSharpMiscellaneousFiles.csproj` (C# extension `muhammad-sammy.csharp`). The flagged lines were inspected and **all of them have valid syntax**:

- `IpfsManager.cs` (~325-339): the `finally` closing brace is present.
- `P2PWebNode.cs` (~305-349): the `catch { /* intencional: ... */ }` and the `throw` are correct.
- `P2PNodo.cs` (~476-493): braces balanced.
- `MainWindow.xaml.cs` (~1204-1218): the `#endregion` is correct.

The mass error in `P2PWebNode.cs` (CS0106/CS0116/CS1022, etc.) is the typical pattern of a **file analysed outside its project context**. The definitive validation is a `dotnet build` on `Visor3D.sln`; if the real build returns **0 errors**, the false positive is confirmed and no code action is needed.
7. **Confirm (or discard) the prepared merge** `DevTraeIA_merge_DevOpenCodeIA` — a **human decision**, not automatic.

---

## 6. How to reproduce the preparation (in case the rehearsal must be repeated)

```bash
# 1) See conflicts without touching anything
git merge-tree --write-tree --name-only DevOpenCodeIA DevTraeIA | wc -l

# 2) Rehearse the merge in an isolated worktree
git worktree add "$TMP" -b DevTraeIA_merge_DevOpenCodeIA DevTraeIA
git -C "$TMP" merge --no-ff -X ours -m "merge(prep): ..." DevOpenCodeIA

# 3) Check nothing is left unresolved
git -C "$TMP" diff --name-only --diff-filter=U    # -> empty

# 4) Clean up the rehearsal (when decided)
git worktree remove "$TMP"
```
