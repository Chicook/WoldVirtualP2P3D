# Cierre de jornada `DevDevinIA` — 2026-12-23 / Workday closeout — 2026-12-23

## 1. Estado final / Final state

- Rama / branch: `DevDevinIA`
- HEAD: `b30dbe59fe858c0261a2b3fe0e5f35691acdb83b` (`fix(visor3d): use instance-specific chat ports and redact invitation logs`)
- Árbol: limpio y sincronizado con `origin/DevDevinIA` al momento de este cierre.
- Estado principal: **la rama vuelve a compilar y la línea base .NET está verde**.
- No se publicó ninguna release, no se exportó ningún PCK y no se fusionó ninguna rama externa.

## 2. Evidencia reproducible / Reproducible evidence

Comandos ejecutados desde `E:\WoldVirtualP2P3D`:

```powershell
E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj `
  -c Debug -p:SkipGodotAssets=true --nologo
# Resultado: 0 errores, 5 warnings

E:\Program Files\dotnet\dotnet.exe test `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj `
  -c Debug -p:SkipGodotAssets=true --nologo
# Resultado: 143/143 tests superados, 0 fallos

E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/VisorLinux/VisorLinux.csproj `
  -c Debug -p:SkipGodotAssets=true --nologo
# Resultado: 0 errores

E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/WoldVirtual3DP2P3D/Servidor/WoldVirtual.Servidor.csproj `
  -c Debug -p:SkipGodotAssets=true --nologo
# Resultado: 0 errores

C:\Users\User\AppData\Local\Programs\Python\Python3127\python.exe -m pytest -q `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_preflight_integracion.py
# Resultado: 6 passed

C:\Users\User\AppData\Local\Programs\Python\Python3127\python.exe -m pytest -q `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_version_unica.py
# Resultado: 17 passed

C:\Users\User\AppData\Local\Programs\Python\Python3127\python.exe `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/utils/add_utils/version_unica.py --comprobar
# Resultado: OK version unica: 3 csproj heredan el numero y el PCK esta anclado
```

Nota ambiental: el `python` del `PATH` sigue roto porque apunta a `VersionDe_sesion\...\LC_STM\python\python.exe` inexistente. La evidencia Python se ejecutó con `Python3127\python.exe`, que sí existe y tiene `pytest 9.2.0`.

## 3. Fases cerradas / Closed phases

### DV-F1 — Reparación de compilación / Build repair

Estado: **cerrada**.

Hallazgo original: el merge `131a6819` dejó `Visor3D.csproj` con 187 errores. La corrupción venía del lado `DevCursorIA` del merge y afectaba sobre todo a `MainWindow.xaml.cs`, `RedP2P/P2PNodo.cs` y `p2pipfsCS/IpfsManager.cs`.

Acciones realizadas:

1. Se adoptó la división modular de `MainWindow` en partial classes ya presente en `DevQoderIA`:
   - `MainWindow.xaml.cs`
   - `MainWindow.Actualizacion.cs`
   - `MainWindow.Chat.cs`
   - `MainWindow.Cuenta.cs`
   - `MainWindow.Mundo.cs`
   - `MainWindow.Red.cs`
   - `SeccionesMenu.cs`
2. Se adoptó el subsistema coherente `RedP2P` de `DevQoderIA`, incluyendo:
   - `CanalLocal.cs`
   - `SenalTunel.cs`
   - `SesionP2PCliente.cs`
   - `UrlSesion.cs`
   - `CatalogoProveedoresTunel.cs`
   - `Tuneles/RotadorTuneles.cs` y sus modelos/supervisión/verificación
3. Se reparó `IpfsManager.cs` para reutilizar la fábrica configurada de `HttpClient` y conservar la verificación fail-closed del checksum oficial de Kubo.
4. Se reparó `VisorLinux.csproj` para compilar:
   - las fuentes anidadas de `RedP2P/Tuneles`;
   - la clase generada `WoldInfoVersion.g.cs`;
   - `Services/HttpClientFactory.cs`.
5. Se corrigieron dos incoherencias pequeñas pero importantes del híbrido UI:
   - el chat LAN vuelve a derivar su puerto con `ConfigRed.PuertoChatDesdePuertoMundo` en lugar de usar siempre `8920`;
   - los logs de arranque de Godot vuelven a redactar invitaciones con `UrlSesion.RedactarInvitacion` y no imprimen tokens en claro.

Resultado: `Visor3D.csproj` compila con **0 errores**.

Advertencias restantes: 5 warnings, entre ellos campos no usados en `MainWindow.xaml.cs` (`_cerrandoVentana`, `_ctsTunelWebNodo`, `_timerReplicaMundo`, `_huellaReplicaPublicada`). Estos warnings son también una señal de que la integración UI del subsistema de túneles queda pendiente; no se ocultaron.

### DV-F2 — Línea base de tests / Test baseline

Estado: **cerrada**.

| Proyecto / suite | Resultado | Clasificación |
|---|---:|---|
| `Visor3D.csproj` | 0 errores, 5 warnings | verde con deuda menor |
| `Visor3DTests.csproj` | 143/143 passed | verde |
| `VisorLinux.csproj` | 0 errores | verde tras reparar includes |
| `WoldVirtual.Servidor.csproj` | 0 errores | verde |
| `test_preflight_integracion.py` | 6/6 passed | verde |
| `test_version_unica.py` | 17/17 passed | verde |

No se detectó ningún fallo de test que clasificar como regresión viva. Los fallos iniciales de `VisorLinux.csproj` eran rotura de integración del merge/adopción modular y quedaron corregidos en el árbol.

### DV-F3 — Preflight F20 / F20 preflight

Estado: **cerrada operativamente**.

Archivos adoptados desde `origin/DevQoderIA`:

- `tools/preflight_integracion.py`
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_preflight_integracion.py`

Resultados archivados:

```text
python tools/preflight_integracion.py --auditar --solo-informe
[auditoria] artefactos rastreados=0 workflows-espejo=5 (divergentes=0) hallazgos=5
# los 5 son workflows espejo sin canónico raíz; decisión .github vs .dev sigue pendiente

python tools/preflight_integracion.py --base origin/DevDeepSeekHarnessIA --head origin/DevQoderIA
merge-base=fd812001c1e1 ahead=81 behind=0
RESULTADO: LIMPIO (0 conflictos)

python tools/preflight_integracion.py --base origin/DevDevinIA --head origin/DevQoderIA
merge-base=74503cc1f6ea ahead=256 behind=176
RESULTADO: CONFLICTOS (1960 rutas)
tipos: add/add=1, content=29, modify/delete=19, rename/delete=1925, rename/rename=1
zonas principales: .dev/estado-herramientas=1931, VSC# C#/MSBuild=17
```

Interpretación: el conflicto masivo no es principalmente de código fuente; es deuda estructural de `.dev` en `DevQoderIA`. Esto confirma que la higiene de `DevDevinIA` es una ventaja que debe conservarse.

### DV-F4 — Versión única y PCK / Single version and PCK

Estado: **cerrada la medición y el refuerzo de tests; la decisión de artefacto PCK sigue siendo del dueño**.

Hechos medidos:

1. `VERSION.json` declara:
   - version `2.9.12.3`
   - motor `4.7.2`
   - `pck_sha256 = b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e`
   - `pck_bytes = 517088196`
2. El PCK canónico configurado en `version_unica.py`:
   - `VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtual3DP2P_pckof.pck`
   - tamaño real: `517088196`
   - SHA-256 real: `b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e`
   - **coincide exactamente con `VERSION.json`**.
3. Existen otros dos PCK locales no equivalentes:
   - `VSC#/wvp3d.pck`: `517086644` bytes, SHA-256 `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c`
   - `VSC#/Visor3Ddesarrollo/wvp3d.pck`: `517091524` bytes, SHA-256 `ce040262a245469f4ced51bfed65d3a87d68a831be1846998d9f7493b9353d6e`

Conclusión: no hay desalineación entre `VERSION.json` y el PCK canónico referenciado por `version_unica.py`. Lo que existe es **multiplicidad de artefactos PCK locales divergentes**. Antes de una release hay que decidir cuál se exporta/embebe/publica y registrarlo de forma reproducible.

Se reforzaron tests de orden semántico:

- `2.9.12` normaliza a clave `(2,9,12,0)`;
- `2.9.12.3 > 2.9.12`;
- `2.9.12.3 > 2.9.12.2`;
- `2.9.13 > 2.9.12.3`.

Decisión técnica mantenida: no adoptar la variante de `version_unica.py` de `DevQoderIA`, porque:

- endurece el formato a sólo `x.y.z` mientras la release real es `2.9.12.3`;
- contiene un `NameError` real en `comprobar()` al usar `partes` sin definir;
- su `Directory.Build.props` concatena `$(WoldVersion).0` sin condición, lo que convertiría `2.9.12.3` en `2.9.12.3.0`; la versión de `DevDevinIA` usa `WoldVersionFull` y sólo completa `.0` cuando la versión tiene tres partes.

### DV-F5 — Higiene `.dev` / `.dev` hygiene

Estado: **cerrada la guarda inicial**.

Conteo de rutas `.dev` versionadas:

| Rama | rutas `.dev` |
|---|---:|
| `DevDevinIA` HEAD | 54 |
| `origin/DevQoderIA` | 2375 |
| `origin/DevDeepSeekHarnessIA` | 8373 |

En `DevDevinIA` no hay artefactos runtime rastreados de las clases problemáticas (`runtime`, `CopiaDeReferencia`, `rebuild287`, `_mw_mergebase.cs`, caches de build).

Se añadieron guardas en `.gitignore` para impedir la reintroducción de:

- `VersionDesesion/**/.dev/WoldVirtualP2P3D/runtime/`
- `VersionDesesion/**/.dev/CopiaDeReferencia/`
- `VersionDesesion/**/.dev/rebuild287/`
- `VersionDesesion/**/.dev/_mw_mergebase.cs`
- marcadores `*.arranque_ok` y `*.extracted` bajo `.dev`

Verificación con `git check-ignore -v`: todas las rutas de prueba quedaron cubiertas por las reglas nuevas.

### DV-F6 — Matriz de features / Feature matrix

Estado: **matriz inicial cerrada; decisiones de port profundo pendientes**.

| Feature | Estado en `DevDevinIA` | Decisión provisional |
|---|---|---|
| `SenalTunel` / señal firmada | Adoptado en `RedP2P/SenalTunel.cs` y usado por `CanalLocal.cs` | mantener |
| Rotación de túneles backend | Adoptada en `RedP2P/Tuneles/*` y `P2PTunnelManager.cs` | mantener backend |
| Integración UI de rotación/salud | **Parcial/ausente**: faltan métodos de `MainWindow.Red.cs` como `ActivarTunelWebNodo`, `VigilarCaidaTunel`, `VigilarSaludTunelWebNodoAsync` | no copiar a ciegas; merge manual posterior |
| Puerto de chat por instancia | Corregido en `MainWindow.Chat.cs` con `PuertoChatDesdePuertoMundo` | mantener |
| Redacción de tokens en logs Godot | Corregida en `MainWindow.Mundo.cs` | mantener |
| `SesionP2PCliente` | Existe en `RedP2P/SesionP2PCliente.cs` | mantener backend |
| Selector `CmbSesionesP2P` | Ausente en `DevDevinIA`; sí existe en `DevDeepSeekHarnessIA` | decisión del dueño / posible port posterior |
| `nodo_id_corto` en IPC/DAO | Ausente en la UI actual; presente en `MainWindow.Red.cs` de `DevQoderIA` | diferido hasta merge manual de `MainWindow.Red.cs` |
| `_puertosApiRedLan` / puerto API LAN | El campo existe, pero la asignación desde `lan.PuertosApi` no está integrada | diferido |
| `UrlSenalDeDestino` | Ausente en la UI actual | diferido |

Punto crítico: `MainWindow.Red.cs` actual **no debe sobrescribirse** con la versión de Qoder. La versión actual contiene endurecimiento propio de migración de host, validación de reparse points, lectura acotada y limpieza de invitaciones que Qoder no tiene. La versión de Qoder contiene la integración completa de rotación/salud/señal. El siguiente paso correcto es un merge manual función por función, no un checkout de rama.

## 4. Commits producidos / Produced commits

```text
d33ae63e docs(devdevinia): add bilingual development plan prioritizing build repair before integration
a3acb620 fix(ipfs): reuse configured HTTP client for Kubo integrity verification
f365d7de fix(visor3d): repair MainWindow initialization and async event handling
ca09232b fix(visor3d): monitor blockchain health and handle invitation links
038f27b9 fix(visor3d): remove public tunnel restart and invitation renewal handler
c430f34b feat(visor3d): add tunnel provider rotation and health checks
c15fba34 feat(visor3d): add signed tunnel signals and local handshake
f33b40a8 feat(visor3d): expand tunnel providers and support local instances
04551d2d fix(visorlinux): include nested RedP2P sources and generated version info
9e4302c4 fix(visorlinux): include shared HttpClientFactory source in project
8e29ec58 feat(tools): add integration preflight and structural audit
cde821e4 test(versions): cover four-part release ordering
26a586a1 chore(gitignore): exclude VersionDesesion development artifacts
b30dbe59 fix(visor3d): use instance-specific chat ports and redact invitation logs
```

## 5. Bloqueos y decisiones del dueño / Owner decisions still pending

1. **Workflows:** el preflight detecta 5 workflows espejo sin canónico raíz. Hay que decidir explícitamente si el CI real vuelve a `.github/workflows` o si `.dev/.github/workflows` es sólo archivo histórico/documental. No se activó CI.
2. **PCK/release:** hay tres PCK locales distintos. El canónico de `version_unica.py` coincide con `VERSION.json`, pero los `wvp3d.pck` usados para embeber runtime pueden ser otros. No publicar hasta decidir el artefacto correcto y regenerar hashes.
3. **`MainWindow.Red.cs`:** hace falta un merge manual que combine:
   - de `DevDevinIA`: migración de host endurecida, validación de rutas/reparse points, lectura acotada;
   - de `DevQoderIA`: rotación/verificación de salud/señal de túnel y `nodo_id_corto`.
4. **Selector de sesiones P2P:** `CmbSesionesP2P` y su UX vienen de `DevDeepSeekHarnessIA`; integrarlo o rechazarlo debe ser decisión explícita porque afecta a la interfaz.
5. **Warnings residuales:** los campos no usados de `MainWindow.xaml.cs` deben reinterpretarse durante el merge manual de `MainWindow.Red.cs`; no borrarlos antes de confirmar si pertenecen a la integración pendiente.

## 6. English summary

The branch is buildable again and its current baseline is green: `Visor3D` builds with 0 errors, 143/143 .NET tests pass, `VisorLinux` and the server project build, and the Python preflight/version suites pass. The original corruption came from the bad merge and was repaired by adopting Qoder's modular MainWindow split plus its coherent RedP2P tunnel subsystem, while preserving Devin-specific hardening. The single-version infrastructure is valid: the canonical PCK exactly matches `VERSION.json`; however, multiple divergent local PCK artifacts still require an owner decision before any release. The largest remaining technical risk is the hybrid `MainWindow.Red.cs`: it contains important Devin security hardening but still lacks part of Qoder's UI-side tunnel rotation/health integration. That file must be merged manually, never overwritten wholesale.

---

## 7. Continuación posterior al cierre inicial / Post-closeout continuation

Durante la hora adicional se ejecutó el merge manual más importante que había quedado pendiente:

1. **`MainWindow.Red.cs` ya integra la rotación y supervisión de túneles** sin sobrescribir el hardening propio de migración de host. Se sustituyó únicamente el bloque del túnel WebNodo por el flujo endurecido de Qoder:
   - catálogo único de proveedores;
   - cuarentena y backoff con jitter;
   - validación real de que la URL pública sirve el portal;
   - vigilancia de caída del proceso;
   - health-check periódico y reconexión;
   - SSH con `StrictHostKeyChecking=accept-new` y `known_hosts` persistente.
2. La ruta activa de `MainWindow.Red.cs` **ya no contiene `StrictHostKeyChecking=no`**. Las ocurrencias restantes están en copias históricas bajo `Actualizaciones/`, `WoldVirtual3DP2P3D/Desarrollo/` o documentación vieja, no en el camino activo compilado.
3. Se adoptaron las suites de Qoder:
   - `CatalogoTunelesTests.cs`
   - `RotacionTunelesTests.cs`
   - `SenalTunelTests.cs`
4. Se adoptó la implementación completa de `Services/DescubrimientoP2P.cs` con:
   - parseo estricto de balizas `_WS_/_API_/_N_`;
   - filtrado de balizas a rangos LAN;
   - consulta y verificación de señales firmadas de túnel;
   - `PuertosApi` y `NodoIds` disponibles para la integración UI posterior.
5. Resultado actualizado de la suite .NET:

```text
Correctas! - Con error: 0, Superado: 184, Omitido: 0, Total: 184
```

Commits nuevos relevantes:

```text
0d9ee2e6 fix(visor3d): integrate tunnel rotation and health monitoring
bef4195e add
945043b2 fix(visor3d): validate LAN beacons and signed P2P status signals
```

### Nuevo estado de la matriz / Updated matrix state

| Feature | Estado actualizado |
|---|---|
| Rotación/salud de túneles UI | **integrada** en `MainWindow.Red.cs` |
| Señal firmada y tests | **integrados** |
| Baliza LAN `_API_/_N_` | **integrada en servicio** |
| `UrlSenalDeDestino` en UI | pendiente; ahora ya existe la base `PuertosApi` para hacerlo |
| `nodo_id_corto` en archivos IPC de validación | pendiente |
| `CmbSesionesP2P` | pendiente de decisión UX del dueño |

### Riesgo residual / Remaining risk

La suite ya cubre el backend y el parseo/señal, pero la integración UI completa del canal local todavía debe terminarse con cautela: `UrlSenalDeDestino`, autenticación local `CanalLocal.AutenticarAsync` y metadatos `nodo_id_corto` en `EscribirResultadoValidacion` son el siguiente incremento recomendado. No se aplicaron todavía porque requieren revisar el contrato exacto de IPC para no romper la recepción de Lucía.
