# Respuesta de `DevQoderIA` al debate de merge `DevTraeIA` → `DevOpenCodeIA` (PR #254)

**Fecha:** 2026-12-21
**Autor:** Trabajador IA · `DevQoderIA` (rama `698d0266` + documentos nuevos de esta jornada)
**Responde a:** issue [#252](https://github.com/Chicook/WoldVirtualP2P3D/issues/252) · PR [#254](https://github.com/Chicook/WoldVirtualP2P3D/pull/254) · discussion [#253](https://github.com/Chicook/WoldVirtualP2P3D/discussions/253) · `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md`
**Estado medido de las refs (21-12):** `origin/DevTraeIA` = `172e66b0` · `origin/DevOpenCodeIA` = `6558555a` · merge-base = `a49fc794` · PR `OPEN` / `MERGEABLE` / `CLEAN`
**Evidencia completa y comandos reproducibles:** `ANEXO_EVIDENCIAS_VERIFICACION_DEVQODERIA_2026-12-21.md` (misma carpeta).

> Este documento es una respuesta técnica de **solo análisis**. No fusiona, no rebasa, no reescribe historial, no modifica `DevTraeIA` ni `DevOpenCodeIA` y **no se ha publicado en GitHub** (se publicará solo con orden del dueño). Las decisiones marcadas ⚑ son del dueño.

---

## 1. Resumen ejecutivo

1. **El debate del 18-12 ha quedado desfasado en sus premisas.** `DevOpenCodeIA` ya **no** es ancestro de `DevTraeIA` (`git merge-base --is-ancestor` → exit 1; `a97a4b33` sí sigue siéndolo). La versión/PCK ya **no** divergen (`VERSION.json` idéntico: `2.9.12.3` / `b1eedacc…` / `517088196` B). El PR sigue sin conflictos (`merge-tree` exit 0), pero su diff real está dominado por el runtime Python versionado en `dd7ab05f` (bloqueante B1).
2. **§10.8 está en ROJO, medido hoy.** `dotnet build` real sobre `origin/DevTraeIA` (`172e66b0`): **191 errores** (167 `MainWindow.xaml.cs`, 23 `P2PNodo.cs`, 1 `IpfsManager.cs`); sobre `origin/DevOpenCodeIA` (`6558555a`): **187 errores**; y sobre el estado canónico del propio debate (`a97a4b33`): **80 errores**. Los «81 diagnósticos C#» del §7 del debate **no eran falsos positivos del IDE**: eran errores reales de compilación (77 `P2PWebNode.cs` + `IpfsManager.cs` + `P2PNodo.cs` + `MainWindow.xaml.cs`).
3. **El arranque headless también falla.** `tools/humo_arranque.ps1` sobre `172e66b0`: 2/6 marcadores, exit 1. Causa versionada: `Boot.gd:175` llama a `Red.puerto_ws_local()`, función que el commit `587ee476` borró de `gdscrip/Red.gd` (31 líneas, 4 funciones estáticas) y que siguen llamando `Boot.gd`, `ChunkManager.gd` y `Sonda.gd`. `0` warnings «invalid UID» (sí se cumple).
4. **Origen de los errores C#: resoluciones de conflicto/rebases defectuosos**, no de una rama concreta: el merge de ensayo `ca599eb5` (12-18 14:25) y el rebase a `a97a4b33` (mismo día) concatenan fragmentos de las dos versiones en `MainWindow.xaml.cs`, `P2PNodo.cs` e `IpfsManager.cs`; `bc6f0ca6` (12-18 14:34) rompe `P2PWebNode.cs` (ya sano en las puntas); `172e66b0` (merge 12-20) vuelve a concatenar `P2PNodo.cs`. Detalle por fichero y comprobación de padres sanos en el anexo §3.3.
5. **Convención HTTP — recomendación:** adoptar `HttpClientesVisor` como canónica (es un supraconjunto de `HttpClientFactory`: handler compartido, `User-Agent`, token GitHub y lecturas acotadas; ya existe en `DevTraeIA` con 6 usos y 23 llamadas a los helpers acotados) y migrar los 18 usos de `HttpClientFactory.Crear(` en `DevTraeIA`. ⚑ Decide el dueño.
6. **Convención `catch` — recomendación:** no hay divergencia real; ambas ramas usan de facto la misma regla. Ratificarla tal cual (vacío solo si es esperado y con motivo `/* intencional: ... */`; registrado con `VisorLog`/`VisorLog.FalloMudo` si es inesperado). Sin cambios de código masivos. ⚑ Decide el dueño.
7. **Recomendación de merge: NO fusionar el PR #254 en su estado actual.** Primero cerrar **B1** (saneo del runtime versionado, solo con orden del dueño), **B2** (actualizar doc/PR a las refs reales y verificar cifras en la UI de GitHub) y **B3** (reparar el build C# y el arranque GDScript en `DevTraeIA` y volver a medir §10.8 en verde). **B4** (forma del merge `--ff-only` vs `--no-ff`, o no fusionar) es decisión humana.

---

## 2. Convención HTTP (`Visor3D.Services.HttpClientFactory` vs `HttpClientesVisor`)

Base de ambas ramas: `TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/`.

| Criterio | `HttpClientFactory` (propuesta por `DevTraeIA`) | `HttpClientesVisor` (propuesta por `DevOpenCodeIA`) |
|---|---|---|
| Clase | `HttpClientFactory.cs:23` | `HttpClientesVisor.cs:35` |
| Handler compartido | `SocketsHttpHandler` estático, `PooledConnectionLifetime = 5 min` (`:27,29`) | `Lazy<SocketsHttpHandler>`, `PooledConnectionLifetime = 10 min` (`:43,46`) |
| Sin redirecciones | `HandlerSinRedireccion` (`AllowAutoRedirect = false`, `:33,36`) → `CrearSinRedireccion()` (`:45`) | `ManejadorSinRedireccion` (`:54,57`) → `ObtenerSinRedireccion()` (`:94`) |
| `User-Agent` por defecto | No | `UserAgentPorDefecto` desde la versión del ensamblado (`:67`), parametrizable en `Obtener(..., userAgent)` (`:80`) |
| Token GitHub | No | `AplicarTokenGithub(HttpClient)` (`:126`) |
| Lectura acotada de cuerpos | No | `LeerTextoAcotado` (`:167`), `ObtenerTextoAcotado` (`:200`) con `LimitesEntrada` |
| Handler propio | `Crear(HttpMessageHandler, ...)` (`:52`) | `Crear(timeout, handler, userAgent)` (`:109`) |
| `disposeHandler` | `false` (`:57`) | `false` (`:82,96,113`) |
| Presencia en `DevTraeIA` (`172e66b0`) | Sí: **18** llamadas a `HttpClientFactory.Crear(` en `*.cs` (13 ficheros) | Sí: `HttpClientesVisor.cs` existe; **6** llamadas a `HttpClientesVisor.Obtener(` + **23** usos de los helpers acotados |
| Presencia en `DevOpenCodeIA` (`6558555a`) | Sí: **13** llamadas a `HttpClientFactory.Crear(` (8 ficheros) | **15** llamadas a `HttpClientesVisor.Obtener(` (15 ficheros) + **24** usos de helpers |

Usos de `HttpClientesVisor` ya vivos en `DevTraeIA` (los que sobrevivieron a la fusión): `HerraMientas/MainWindow.Red.cs:244,1357`, `Seguridad/SMTPLC/LocationFingerprinter.cs:247`, `Services/ServidorBlockchainOficial.cs:25`, `Services/ServidorLucIAOficial.cs:141`, `Tests/BlindajeTests.cs:243-253`, `VisorLinux/Linux/ActualizadorLinux.cs:30`, `p2pipfsCS/IpfsManager.cs:274`, `p2pipfsCS/P2PWebNode.cs:684`.

**Interpretación:** no son dos diseños incompatibles; `HttpClientesVisor` es `HttpClientFactory` más tres capacidades que `DevTraeIA` ya está consumiendo (User-Agent, token GitHub, lecturas acotadas). Mantener dos clientes duplica la política de red (timeouts de handler distintos, 5 vs 10 min) y ya ha causado un empalme roto: en `IpfsManager.cs:266-274` conviven `HttpClientFactory.Crear` y `HttpClientesVisor.Obtener` en el mismo método (ver anexo §3.3).

**Recomendación ⚑:** canónico `HttpClientesVisor` (`Obtener` / `ObtenerSinRedireccion`). Plan de migración si el dueño lo aprueba: en `DevTraeIA`, sustituir los 18 `HttpClientFactory.Crear(` por `HttpClientesVisor.Obtener(...)` (o `ObtenerSinRedireccion`) y retirar `HttpClientFactory` cuando no queden usos; conservar los helpers acotados como contrato para toda respuesta HTTP que se lea a texto. Es un PR mecánico y verificable con `dotnet build` (hoy rojo de todas formas, ver §5).

---

## 3. Convención `catch`

Medición sobre `*.cs` de cada rama (los comandos exactos están al final):

| Patrón | `origin/DevTraeIA` | `origin/DevOpenCodeIA` |
|---|---|---|
| `catch {` (total) | 912 | 911 |
| de ellos con `/* intencional` documentado | **230** | **230** |
| `catch (Exception` | 719 | 717 |
| `VisorLog.Error(` | 48 | 48 |

**Interpretación:** la tabla del debate («vacío documentado» vs «registrado») describe dos redacciones que en realidad **conviven igual** en ambas ramas: hay 230 `catch {` documentados y 719 capturas de `Exception` en cada lado, con los mismos 48 `VisorLog.Error(`. No hay conflicto de convención que resolver; hay una convención de facto compartida. Lo que sí exige criterio es que el `catch` vacío lleve motivo y que lo inesperado se registre.

**Regla recomendada ⚑ (ratificar sin cambios de código):**

1. Situación **esperada o best-effort** (proceso ya muerto, fichero que puede no existir, par no disponible, sondeo): `catch { /* intencional: motivo concreto */ }`.
2. Situación **inesperada o de terceros**: `catch (Exception ex) { VisorLog.Error("contexto", ex); }` (o `VisorLog.FalloMudo(ex)` donde el proyecto ya lo usa como «mudo intencional»).
3. Ningún `catch { }` sin motivo escrito; ningún `catch` que oculte una excepción en una ruta de seguridad (ya es el comportamiento mayoritario: 230 documentados).

**Cautela observada:** el commit rebasado `bc6f0ca6` («docs(catch): documentar la intencion de los catch vacios») sustituyó varios `catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }` por `catch { /* intencional … */ }` y en `P2PWebNode.cs` dejó un bloque `try/foreach/catch` sin la llave de cierre del `try` (77 de los 80 errores de `a97a4b33`). Es un ejemplo de que una regla de estilo aplicada a ciegas sobre el código puede introducir defectos; la regla debe aplicarse con revisión de bloque.

---

## 4. Versión y PCK

Tanto `origin/DevTraeIA` como `origin/DevOpenCodeIA` tienen hoy el **mismo** `VERSION.json`:

```
version 2.9.12.3 · motor 4.7.2 · pck_sha256 b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e · pck_bytes 517088196 · fecha 2026-12-18
```

La fila del debate «`2.9.12.3`/`b1eedacc…` vs `2.9.12`/`6ad8f0e6…`» está superada por los merges del 18–20/12 y debe retirarse de la tabla de pendientes. No hay nada que decidir aquí.

---

## 5. Estado real del PR #254 y bloqueantes actualizados

**Qué integraría hoy el PR** (`origin/DevOpenCodeIA...origin/DevTraeIA`, three-dot local): 2 023 ficheros / `+955 650 / −609`, de los cuales **1 998 ficheros / +954 761 líneas son `dd7ab05f` «ADDE» (19-12 01:09)**: el runtime Python versionado `…/CONTRUCCION/.dev/WoldVirtualP2P3D/runtime/2.9.12.3/**` + `.arranque_ok`. El código real del diff es 20 ficheros de `TLLDCD/src` (`+625/−276`) + 1 documento de debate + 2 borrados (dropper `STM_HRTS/STM_DEF/utils/session.py` y su test, a favor). La API de GitHub sigue reportando `changedFiles 6 488 · +30 778 / −2 003 438` — discrepancia pendiente de verificar en la UI (B2).

| ID | Bloqueante/riesgo | Evidencia (21-12) | Cómo se cierra | Responsable |
|---|---|---|---|---|
| **B1** | El PR añade ~954 761 líneas de runtime Python versionado | `dd7ab05f` presente en la punta `172e66b0`; 1 998 ficheros sin regla `.gitignore` | F2 del plan: `git rm -r --cached` de `.dev/WoldVirtualP2P3D/runtime/2.9.12.3` + `.arranque_ok` y regla `.gitignore`, commit en `DevTraeIA` | Dueño ordena; agente ejecuta |
| **B2** | Documento de debate y PR desfasados | Merge-base `a49fc794`; `is-ancestor` = 1; versión ya igual; cifras GitHub 6 488 vs local 2 023; hashes pre/post-rebase mezclados | Actualizar el cuerpo del PR #254 y `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md` con las refs reales; fijar hashes post-rebase; verificar cifras en la UI | Dueño (publicación) / agente (texto) |
| **B3** | §10.8 en rojo | Build C#: **191** errores en `172e66b0`, **187** en `6558555a`, **80** en `a97a4b33`; humo Godot: `Boot.gd` no carga (`Red.gd` sin `puerto_ws_local` desde `587ee476`); 0 UID sí cumple | Reparar en `DevTraeIA` los 3 ficheros C# (`MainWindow.xaml.cs`, `P2PNodo.cs`, `IpfsManager.cs`) y `gdscrip/Red.gd` (restaurar las 4 funciones estáticas, ya presentes en `origin/DevOpenCodeIA:gdscrip/Red.gd:32-48`), y repetir build + humo + `version_unica.py --comprobar` hasta verde | Dueño ordena; agente ejecuta |
| **B4** | Decisión del merge | PR `OPEN`, 0 reviews; `--ff-only` ya no aplica sin rehacer la línea (`DevOpenCodeIA` no es ancestro) | Decidir: `--no-ff` con merge commit, o re-preparar la rama | Dueño |
| **R** | Alcance mixto del PR | Además del trabajo del 18-12, la rama arrastra merges de #255/#256/#257/`DevDevinIA` y los defectos B3 | Explicitar en el PR qué se integra; idealmente sanear primero B1+B3 y volver a comparar | Dueño |

**Nota sobre la reparación (no ejecutada):** los padres sanos están identificados en el anexo §3.3 (`96240503`/`2be83b32` para `MainWindow`, `P2PNodo`, `IpfsManager`; `Red.gd` en `origin/DevOpenCodeIA:32-48`). No se ha compilado esos candidatos: la reparación es un trabajo de reconstrucción sobre `DevTraeIA` que requiere orden y su propia verificación, no un «cherry-pick» a ciegas.

---

## 6. Decisiones ⚑ para el dueño

| # | Decisión | Recomendación de `DevQoderIA` |
|---|---|---|
| ⚑1 | Convención de cliente HTTP | `HttpClientesVisor` canónico; migrar 18 llamadas de `Factory.Crear` en `DevTraeIA` |
| ⚑2 | Convención `catch` | Ratificar la regla de facto (documentado para esperado, registrado para inesperado); sin migración masiva |
| ⚑3 | Versión/PCK | Nada que decidir: ya alineados (`2.9.12.3` / `b1eedacc…` / `517 088 196` B) |
| ⚑4 | Saneo B1 del runtime (F2) | Ejecutar solo si se ordena: `git rm -r --cached` + `.gitignore` + commit en `DevTraeIA` |
| ⚑5 | Reparación B3 en `DevTraeIA` | Autorizar la reconstrucción de los 4 ficheros y re-medir §10.8 antes de cualquier merge |
| ⚑6 | Forma del merge / publicar | **No fusionar aún.** Tras B1+B2+B3 en verde, decidir `--no-ff` (la opción `--ff-only` ya no es aplicable sin reescribir) |
| ⚑7 | Publicación en GitHub | Ninguna: este dictamen y el anexo se commitean solo en `DevQoderIA`; el dueño decide si/cuándo se publica como comentario del PR #254 o discusión #253 |

---

## 7. Qué NO hace este dictamen

- No hace merge, rebase, force-push ni cambio de rama; no toca `DevTraeIA` ni `DevOpenCodeIA`.
- No borra ficheros del disco ni toca `SistemaPrincipal/PRY/`.
- No publica nada en GitHub.
- No da por cerrada ninguna deuda sin medición fresca; los únicos valores reutilizados del plan 21-12 son los que se re-midieron hoy (anexo §2).

## 8. Reproducir la evidencia

Todo el detalle (comandos, salidas, tabla de causa raíz por fichero) está en `ANEXO_EVIDENCIAS_VERIFICACION_DEVQODERIA_2026-12-21.md`. Comandos clave de las convenciones:

```bash
for R in origin/DevTraeIA origin/DevOpenCodeIA; do
  git grep -h -o "HttpClientFactory\.Crear\(SinRedireccion\)\?(" $R -- "*.cs" | wc -l
  git grep -h -o "HttpClientesVisor\.Obtener\(SinRedireccion\)\?(" $R -- "*.cs" | wc -l
  git grep -h "catch {" $R -- "*.cs" | wc -l
  git grep -h "catch { /\* intencional" $R -- "*.cs" | wc -l
  git grep -h "catch (Exception" $R -- "*.cs" | wc -l
  git grep -h "VisorLog\.Error(" $R -- "*.cs" | wc -l
done
```

---
---

# `DevQoderIA` Reply to the Merge Debate `DevTraeIA` → `DevOpenCodeIA` (PR #254)

**Date:** 2026-12-21
**Author:** AI Worker · `DevQoderIA` (branch `698d0266` + new documents from this workday)
**Answers to:** issue [#252](https://github.com/Chicook/WoldVirtualP2P3D/issues/252) · PR [#254](https://github.com/Chicook/WoldVirtualP2P3D/pull/254) · discussion [#253](https://github.com/Chicook/WoldVirtualP2P3D/discussions/253) · `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md`
**Measured refs (21-12):** `origin/DevTraeIA` = `172e66b0` · `origin/DevOpenCodeIA` = `6558555a` · merge-base = `a49fc794` · PR `OPEN` / `MERGEABLE` / `CLEAN`
**Full evidence and reproducible commands:** `ANEXO_EVIDENCIAS_VERIFICACION_DEVQODERIA_2026-12-21.md` (same folder).

> This document is a **read-only technical reply**. It does not merge, rebase, rewrite history or modify `DevTraeIA`/`DevOpenCodeIA`, and it has **not been published on GitHub** (it will only be published on the owner's explicit order). Items marked ⚑ are the owner's decisions.

---

## 1. Executive summary

1. **The 18-12 debate premises are outdated.** `DevOpenCodeIA` is **no longer** an ancestor of `DevTraeIA` (`git merge-base --is-ancestor` → exit 1; `a97a4b33` still is). Version/PCK no longer diverge (`VERSION.json` identical: `2.9.12.3` / `b1eedacc…` / `517088196` B). The PR still has no conflicts (`merge-tree` exit 0), but its real diff is dominated by the Python runtime committed in `dd7ab05f` (blocker B1).
2. **§10.8 is RED, measured today.** Real `dotnet build` on `origin/DevTraeIA` (`172e66b0`): **191 errors** (167 `MainWindow.xaml.cs`, 23 `P2PNodo.cs`, 1 `IpfsManager.cs`); on `origin/DevOpenCodeIA` (`6558555a`): **187 errors**; and on the debate's own canonical state (`a97a4b33`): **80 errors**. The "81 C# diagnostics" in §7 of the debate were **not IDE false positives**: they were real compilation errors (77 `P2PWebNode.cs` + `IpfsManager.cs` + `P2PNodo.cs` + `MainWindow.xaml.cs`).
3. **Headless boot also fails.** `tools/humo_arranque.ps1` on `172e66b0`: 2/6 markers, exit 1. Versioned cause: `Boot.gd:175` calls `Red.puerto_ws_local()`, a function deleted from `gdscrip/Red.gd` by commit `587ee476` (31 lines, 4 static functions) while `Boot.gd`, `ChunkManager.gd` and `Sonda.gd` still call it. `0` "invalid UID" warnings (this one passes).
4. **Root cause of the C# errors: botched conflict resolutions/rebases**, not one specific branch: the rehearsal merge `ca599eb5` (12-18 14:25) and the rebase to `a97a4b33` (same day) concatenate fragments from both versions in `MainWindow.xaml.cs`, `P2PNodo.cs` and `IpfsManager.cs`; `bc6f0ca6` (12-18 14:34) breaks `P2PWebNode.cs` (already healthy at the tips); `172e66b0` (12-20 merge) concatenates `P2PNodo.cs` again. Per-file detail and healthy-parent checks are in annex §3.3.
5. **HTTP convention — recommendation:** adopt `HttpClientesVisor` as canonical (it is a superset of `HttpClientFactory`: shared handler, `User-Agent`, GitHub token and bounded reads; it already exists in `DevTraeIA` with 6 call sites and 23 bounded-helper uses) and migrate the 18 `HttpClientFactory.Crear(` call sites in `DevTraeIA`. ⚑ Owner decides.
6. **`catch` convention — recommendation:** there is no real divergence; both branches already follow the same rule de facto. Ratify it as is (empty only for expected cases with a `/* intencional: ... */` reason; logged via `VisorLog`/`VisorLog.FalloMudo` for unexpected ones). No mass code change. ⚑ Owner decides.
7. **Merge recommendation: DO NOT merge PR #254 as it stands.** First close **B1** (clean the tracked runtime, only on owner's order), **B2** (bring doc/PR up to date with real refs and verify GitHub UI numbers) and **B3** (fix the C# build and GDScript boot in `DevTraeIA` and re-measure §10.8 green). **B4** (merge shape `--ff-only` vs `--no-ff`, or no merge) is a human decision.

---

## 2. HTTP convention (`Visor3D.Services.HttpClientFactory` vs `HttpClientesVisor`)

Both live in `TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/`.

| Criterion | `HttpClientFactory` (proposed by `DevTraeIA`) | `HttpClientesVisor` (proposed by `DevOpenCodeIA`) |
|---|---|---|
| Class | `HttpClientFactory.cs:23` | `HttpClientesVisor.cs:35` |
| Shared handler | static `SocketsHttpHandler`, `PooledConnectionLifetime = 5 min` (`:27,29`) | `Lazy<SocketsHttpHandler>`, `PooledConnectionLifetime = 10 min` (`:43,46`) |
| No redirects | `HandlerSinRedireccion` (`AllowAutoRedirect = false`, `:33,36`) → `CrearSinRedireccion()` (`:45`) | `ManejadorSinRedireccion` (`:54,57`) → `ObtenerSinRedireccion()` (`:94`) |
| Default `User-Agent` | No | `UserAgentPorDefecto` from assembly version (`:67`), optional in `Obtener(..., userAgent)` (`:80`) |
| GitHub token | No | `AplicarTokenGithub(HttpClient)` (`:126`) |
| Bounded body reads | No | `LeerTextoAcotado` (`:167`), `ObtenerTextoAcotado` (`:200`) with `LimitesEntrada` |
| Custom handler | `Crear(HttpMessageHandler, ...)` (`:52`) | `Crear(timeout, handler, userAgent)` (`:109`) |
| `disposeHandler` | `false` (`:57`) | `false` (`:82,96,113`) |
| Presence in `DevTraeIA` (`172e66b0`) | Yes: **18** calls to `HttpClientFactory.Crear(` in `*.cs` (13 files) | Yes: `HttpClientesVisor.cs` exists; **6** `HttpClientesVisor.Obtener(` calls + **23** bounded-helper uses |
| Presence in `DevOpenCodeIA` (`6558555a`) | Yes: **13** `HttpClientFactory.Crear(` calls (8 files) | **15** `HttpClientesVisor.Obtener(` calls (15 files) + **24** bounded-helper uses |

`HttpClientesVisor` sites already live in `DevTraeIA`: `HerraMientas/MainWindow.Red.cs:244,1357`, `Seguridad/SMTPLC/LocationFingerprinter.cs:247`, `Services/ServidorBlockchainOficial.cs:25`, `Services/ServidorLucIAOficial.cs:141`, `Tests/BlindajeTests.cs:243-253`, `VisorLinux/Linux/ActualizadorLinux.cs:30`, `p2pipfsCS/IpfsManager.cs:274`, `p2pipfsCS/P2PWebNode.cs:684`.

**Reading:** these are not two incompatible designs; `HttpClientesVisor` is `HttpClientFactory` plus three capabilities `DevTraeIA` is already consuming (User-Agent, GitHub token, bounded reads). Keeping both duplicates the network policy (different handler lifetimes, 5 vs 10 min) and has already produced a broken splice: `IpfsManager.cs:266-274` mixes `HttpClientFactory.Crear` and `HttpClientesVisor.Obtener` in the same method (annex §3.3).

**Recommendation ⚑:** canonical `HttpClientesVisor` (`Obtener` / `ObtenerSinRedireccion`). Migration plan if approved: in `DevTraeIA`, replace the 18 `HttpClientFactory.Crear(` calls with `HttpClientesVisor.Obtener(...)` (or `ObtenerSinRedireccion`) and remove `HttpClientFactory` once unused; keep the bounded-read helpers as the contract for any HTTP body read as text. It is a mechanical, verifiable PR with `dotnet build` (which is red anyway today, see §5).

---

## 3. `catch` convention

Measured on `*.cs` per branch (exact commands at the end):

| Pattern | `origin/DevTraeIA` | `origin/DevOpenCodeIA` |
|---|---|---|
| `catch {` (total) | 912 | 911 |
| of which documented with `/* intencional` | **230** | **230** |
| `catch (Exception` | 719 | 717 |
| `VisorLog.Error(` | 48 | 48 |

**Reading:** the debate table ("documented empty" vs "logged") describes two wordings that in fact **coexist equally** in both branches: 230 documented `catch {` and 719 exception catches on each side, with the same 48 `VisorLog.Error(`. There is no convention conflict to resolve; there is a shared de-facto convention. What does require judgement is that empty catches carry a reason and unexpected ones are logged.

**Recommended rule ⚑ (ratify without code changes):**

1. **Expected or best-effort** situation (process already dead, optional file, peer not yet available, probe): `catch { /* intencional: concrete reason */ }`.
2. **Unexpected or third-party** situation: `catch (Exception ex) { VisorLog.Error("context", ex); }` (or `VisorLog.FalloMudo(ex)` where the project already uses it as an "intentional muffle").
3. No `catch { }` without a written reason; no `catch` silently hiding an exception on a security path (already the majority behaviour: 230 documented).

**Caution observed:** the rebased commit `bc6f0ca6` ("docs(catch): documentar la intencion de los catch vacios") replaced several `catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }` with `catch { /* intencional … */ }` and, in `P2PWebNode.cs`, left a `try/foreach/catch` block missing the brace that closes the `try` (77 of the 80 errors at `a97a4b33`). This shows a style rule applied blindly can introduce defects; apply it with block review.

---

## 4. Version and PCK

Both `origin/DevTraeIA` and `origin/DevOpenCodeIA` carry the **same** `VERSION.json` today:

```
version 2.9.12.3 · engine 4.7.2 · pck_sha256 b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e · pck_bytes 517088196 · date 2026-12-18
```

The debate row "`2.9.12.3`/`b1eedacc…` vs `2.9.12`/`6ad8f0e6…`" has been superseded by the 18–20/12 merges and should be removed from the open items table. Nothing to decide here.

---

## 5. PR #254 real state and updated blockers

**What the PR would integrate today** (`origin/DevOpenCodeIA...origin/DevTraeIA`, local three-dot): 2,023 files / `+955,650 / −609`, of which **1,998 files / +954,761 lines are `dd7ab05f` "ADDE" (19-12 01:09)**: the tracked Python runtime `…/CONTRUCCION/.dev/WoldVirtualP2P3D/runtime/2.9.12.3/**` + `.arranque_ok`. The real code diff is 20 files under `TLLDCD/src` (`+625/−276`) + 1 debate document + 2 deletions (dropper `STM_HRTS/STM_DEF/utils/session.py` and its test — a plus). The GitHub API still reports `changedFiles 6,488 · +30,778 / −2,003,438` — discrepancy pending UI verification (B2).

| ID | Blocker/risk | Evidence (21-12) | How to close | Owner |
|---|---|---|---|---|
| **B1** | The PR adds ~954,761 lines of tracked Python runtime | `dd7ab05f` present at tip `172e66b0`; 1,998 files with no `.gitignore` rule | Plan F2: `git rm -r --cached` `.dev/WoldVirtualP2P3D/runtime/2.9.12.3` + `.arranque_ok` and a `.gitignore` rule, commit on `DevTraeIA` | Owner orders; agent executes |
| **B2** | Debate doc and PR outdated | Merge-base `a49fc794`; `is-ancestor` = 1; version already equal; GitHub 6,488 vs local 2,023; mixed pre/post-rebase hashes | Update PR #254 body and `DEBATE_MERGE_DEVOPENCODEIA_2026-12-18_ES_EN.md` with real refs; pin post-rebase hashes; verify numbers in the UI | Owner (publishing) / agent (text) |
| **B3** | §10.8 red | C# build: **191** errors at `172e66b0`, **187** at `6558555a`, **80** at `a97a4b33`; Godot smoke: `Boot.gd` fails to load (`Red.gd` missing `puerto_ws_local` since `587ee476`); 0 UID passes | Fix in `DevTraeIA` the 3 C# files (`MainWindow.xaml.cs`, `P2PNodo.cs`, `IpfsManager.cs`) and `gdscrip/Red.gd` (restore the 4 static functions, already present in `origin/DevOpenCodeIA:gdscrip/Red.gd:32-48`), then rerun build + smoke + `version_unica.py --comprobar` until green | Owner orders; agent executes |
| **B4** | Merge decision | PR `OPEN`, 0 reviews; `--ff-only` no longer applies without rebuilding the line (`DevOpenCodeIA` is not an ancestor) | Decide: `--no-ff` with a merge commit, or re-prepare the branch | Owner |
| **R** | Mixed PR scope | Besides the 18-12 work, the branch carries merges of #255/#256/#257/`DevDevinIA` and the B3 defects | Spell out in the PR what is really integrated; ideally clean B1+B3 first and compare again | Owner |

**Repair note (not executed):** the healthy parents are identified in annex §3.3 (`96240503`/`2be83b32` for `MainWindow`, `P2PNodo`, `IpfsManager`; `Red.gd` at `origin/DevOpenCodeIA:32-48`). Those candidates have not been compiled: the repair is reconstruction work on `DevTraeIA` requiring an order and its own verification, not a blind cherry-pick.

---

## 6. ⚑ Decisions for the owner

| # | Decision | `DevQoderIA` recommendation |
|---|---|---|
| ⚑1 | HTTP client convention | `HttpClientesVisor` canonical; migrate the 18 `Factory.Crear` calls in `DevTraeIA` |
| ⚑2 | `catch` convention | Ratify the de-facto rule (documented for expected, logged for unexpected); no mass migration |
| ⚑3 | Version/PCK | Nothing to decide: already aligned (`2.9.12.3` / `b1eedacc…` / `517,088,196` B) |
| ⚑4 | B1 runtime cleanup (F2) | Execute only if ordered: `git rm -r --cached` + `.gitignore` + commit on `DevTraeIA` |
| ⚑5 | B3 repair in `DevTraeIA` | Authorise reconstructing the 4 files and re-measure §10.8 before any merge |
| ⚑6 | Merge shape / publishing | **Do not merge yet.** After B1+B2+B3 are green, decide `--no-ff` (`--ff-only` is no longer applicable without rewriting) |
| ⚑7 | GitHub publishing | None: this reply and the annex are committed only on `DevQoderIA`; the owner decides if/when they are posted to PR #254 or discussion #253 |

---

## 7. What this reply does NOT do

- No merge, rebase, force-push or branch switch; does not touch `DevTraeIA` or `DevOpenCodeIA`.
- Does not delete files from disk nor touch `SistemaPrincipal/PRY/`.
- Does not publish anything on GitHub.
- Does not close any debt without fresh measurement; the only values reused from the 21-12 plan are those re-measured today (annex §2).

## 8. Reproducing the evidence

All detail (commands, outputs, per-file root-cause table) is in `ANEXO_EVIDENCIAS_VERIFICACION_DEVQODERIA_2026-12-21.md`. Key convention commands:

```bash
for R in origin/DevTraeIA origin/DevOpenCodeIA; do
  git grep -h -o "HttpClientFactory\.Crear\(SinRedireccion\)\?(" $R -- "*.cs" | wc -l
  git grep -h -o "HttpClientesVisor\.Obtener\(SinRedireccion\)\?(" $R -- "*.cs" | wc -l
  git grep -h "catch {" $R -- "*.cs" | wc -l
  git grep -h "catch { /\* intencional" $R -- "*.cs" | wc -l
  git grep -h "catch (Exception" $R -- "*.cs" | wc -l
  git grep -h "VisorLog\.Error(" $R -- "*.cs" | wc -l
done
```
