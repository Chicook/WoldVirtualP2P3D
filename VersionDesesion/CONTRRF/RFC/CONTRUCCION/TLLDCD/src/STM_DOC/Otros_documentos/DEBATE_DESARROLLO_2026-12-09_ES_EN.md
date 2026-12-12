# Debate de desarrollo — 9 de diciembre de 2026
# Development debate — December 9, 2026

> **Rama de trabajo / Working branch:** `DevCursorIA` (`4debe1e3`)
>
> **Repositorio / Repository:** `Chicook/WoldVirtualP2P3D`. No es `Chicook/w`.
>
> **Merge cuando haya consenso / Merge once there is consensus:**
> base `DevDAO`, compare `DevCursorIA`.
> [DevDAO ← DevCursorIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDAO...DevCursorIA)
> GitHub dice **Able to merge**. Este documento no fusiona. El consenso entra en `DevDAO`, en este repositorio.
>
> **Acta técnica / Technical record:** `STM_DOC/Desarrollo/PLAN_DEUDA_2026-12-09.md`

## Resumen / Summary

### Español

Hoy se cerró la parte medible del plan de deuda del taller 2.9.5. Hay un semver
único, pytest del taller en 0 failed, 51 pruebas C# del visor en verde, los catch
que antes seguían en silencio dejan rastro, y el CI de la raíz está escrito para
ponerse rojo si Python, C# o la puerta STM_DEF fallan. El PCK no se reexportó y
no hubo release.

Quedan tres cosas que el código no cierra solo: el escudo sigue en MEDIA, el
workflow no se ha ejecutado todavía en GitHub, y D5, D8 y la LAN de dos equipos
esperan a una persona.

### English

Today closed the measurable part of the 2.9.5 workshop debt plan. There is one
semver, the workshop pytest run has 0 failed, the viewer’s 51 C# tests are green,
catches that used to continue in silence now leave a trace, and the root CI is
written to go red if Python, C#, or the STM_DEF door fails. The PCK was not
re-exported and there was no release.

Three items stay outside the code: the shield is still MEDIA, the workflow has
not run on GitHub yet, and D5, D8, and the two-machine LAN test wait for a person.

## 1. Una sola versión / One version

### Español

Windows anunciaba 2.9.5 y Linux 2.8.0. La arquitectura no puede tener dos
nombres para el mismo binario: el portal, el OTA y el motor leerían cifras
distintas. `src/VERSION.json` es la tabla. MSBuild la lee y corta el build si
falta el semver, en vez de inventar un número.

```csharp
<WoldVersion>$([System.Text.RegularExpressions.Regex]::Match($(WoldVersionJson), 'version&quot;\s*:\s*&quot;([0-9]+\.[0-9]+\.[0-9]+)').Groups.get_Item(1).Value)</WoldVersion>
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no contiene un semver en el campo version" />
```

El mundo Godot usa la misma tabla de puertos, no un literal suelto:

```gdscript
const PUERTO_WS := Red.PUERTO_WS
const PUERTO_BEACON := Red.PUERTO_BEACON
```

Eso importa porque el túnel HTTP solo transporta el WebSocket. Si el visor y
`ChunkManager.gd` discrepan en el puerto, el cliente remoto no entra.

### English

Windows announced 2.9.5 and Linux 2.8.0. The architecture cannot have two names
for the same binary: the portal, OTA, and the engine would read different
numbers. `src/VERSION.json` is the table. MSBuild reads it and stops the build
when the semver is missing, instead of inventing a number.

```csharp
<WoldVersion>$([System.Text.RegularExpressions.Regex]::Match($(WoldVersionJson), 'version&quot;\s*:\s*&quot;([0-9]+\.[0-9]+\.[0-9]+)').Groups.get_Item(1).Value)</WoldVersion>
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no contiene un semver en el campo version" />
```

The Godot world uses the same port table, not a loose literal:

```gdscript
const PUERTO_WS := Red.PUERTO_WS
const PUERTO_BEACON := Red.PUERTO_BEACON
```

That matters because the HTTP tunnel only carries the WebSocket. If the viewer
and `ChunkManager.gd` disagree on the port, the remote client never joins.

## 2. Los catch dejan rastro / Catches leave a trace

### Español

Un `catch { }` vacío traga el fallo. En un visor P2P eso esconde túneles caídos,
borrados de sesión y puertos que no arrancan. `VisorLog.FalloMudo` escribe tipo,
mensaje y el sitio de la llamada. No lanza: si el disco del log falla, el visor
sigue. Los catch de `VisorLog` siguen vacíos a propósito, para no recursar.

```csharp
public static void FalloMudo(Exception ex,
    [CallerMemberName] string miembro = "",
    [CallerLineNumber] int linea = 0) =>
    Warn($"catch {miembro}:{linea} :: {ex.GetType().Name}: {ex.Message}");
```

El servidor no ve `VisorLog`. `TunnelModule`, `FileBridgeModule` y la
persistencia de `BlockchainModule` escriben en su consola. `TcpPortFinder` no
se tocó: ahí la excepción significa que el puerto está libre.

`dotnet build` del visor, de Linux (sin empaquetar el PCK) y del servidor: 0
errores. `dotnet test` de `Visor3DTests`: **51 superadas, 0 errores**.

### English

An empty `catch { }` swallows the failure. In a P2P viewer that hides dead
tunnels, session deletes, and ports that never start. `VisorLog.FalloMudo`
writes the type, the message, and the call site. It does not throw: if the log
disk fails, the viewer continues. `VisorLog`’s own catches stay empty on
purpose, so logging a log failure cannot recurse.

```csharp
public static void FalloMudo(Exception ex,
    [CallerMemberName] string miembro = "",
    [CallerLineNumber] int linea = 0) =>
    Warn($"catch {miembro}:{linea} :: {ex.GetType().Name}: {ex.Message}");
```

The server cannot see `VisorLog`. `TunnelModule`, `FileBridgeModule`, and
`BlockchainModule` persistence write to the server console. `TcpPortFinder` was
left as it is: there the exception means the port is free.

`dotnet build` of the viewer, of Linux (without packing the PCK), and of the
server: 0 errors. `dotnet test` of `Visor3DTests`: **51 passed, 0 failed**.

## 3. La bóveda ya no lee el XOR antiguo sola / The vault no longer reads legacy XOR by itself

### Español

El formato con prefijo `V` sigue siendo el de hoy. El XOR sin sal, más viejo,
solo se descifra si el operador pone `OPENROUTER_VAULT_LEGACY=1`. Sin el flag
lanza `ValueError`. `obtener_key` convierte esa excepción en clave vacía, así
que un blob antiguo no se abre en silencio.

```python
if data[:1] == b"V":
    _, sal, enc = data[0:1], data[1:17], data[17:]
    key = _derive_key(m, sal)
    return bytes(a ^ b for a, b in zip(enc, key * (len(enc) // 32 + 1))).decode()
if not legado_permitido():
    raise ValueError("blob legado XOR; hace falta OPENROUTER_VAULT_LEGACY=1")
```

Importa porque una clave de API que se descifra con un algoritmo retirado no
debe ser el camino por defecto de cada clon. Los 3 tests de la bóveda pasan.
La pregunta para el debate es si el flag basta o si el siguiente paso es AEAD
y retirar el XOR del todo.

### English

The `V` prefix format remains today’s format. The older unsalted XOR decrypts
only when the operator sets `OPENROUTER_VAULT_LEGACY=1`. Without the flag it
raises `ValueError`. `obtener_key` turns that exception into an empty key, so
an old blob does not open quietly.

```python
if data[:1] == b"V":
    _, sal, enc = data[0:1], data[1:17], data[17:]
    key = _derive_key(m, sal)
    return bytes(a ^ b for a, b in zip(enc, key * (len(enc) // 32 + 1))).decode()
if not legado_permitido():
    raise ValueError("blob legado XOR; hace falta OPENROUTER_VAULT_LEGACY=1")
```

This matters because an API key decrypted by a retired algorithm must not be
the default path of every clone. The 3 vault tests pass. The debate question is
whether the flag is enough, or whether the next step is AEAD and removing XOR.

## 4. El CI de la raíz puede ponerse rojo / Root CI can go red

### Español

GitHub solo ejecuta `.github/workflows` de la raíz. El workflow anidado en
`STM_HRTS` no se ve. `ci.yml` lanza Python, el visor C# y la puerta STM_DEF.
Ningún job lleva `continue-on-error`. Un fallo de cualquiera de los tres falla
el workflow. Los selftests usan un `WOLD_RUNTIME_DIR` temporal para no tocar
el perfil de quien corre el job.

El fichero está en la rama. Todavía no hay una ejecución verde en GitHub. Hasta
que la haya, no se publica ni se reexporta el PCK.

### English

GitHub only runs `.github/workflows` at the repository root. The workflow nested
under `STM_HRTS` is invisible. `ci.yml` runs Python, the C# viewer, and the
STM_DEF door. No job sets `continue-on-error`. A failure of any of the three
fails the workflow. Selftests use a temporary `WOLD_RUNTIME_DIR` so they do not
touch the profile of whoever runs the job.

The file is on the branch. There is no green GitHub run yet. Until there is
one, there is no publish and no PCK re-export.

## 5. El peso del mundo / The weight of the world

### Español

`wvp3d.pck` sigue en 508.086.360 bytes (484,55 MiB). No se abrió ni se
reexportó. El fuente que lo alimenta, `MTBGT/WoldVirtualP2P3D`, pesa así:

| Carpeta | MiB | Lo que pesa |
|---|---:|---|
| `avatares/` | 710,07 | fbx 380,82; glb 89,39; blend y blend1 80,47 cada uno |
| `gltfimport/` | 245,56 | png 222,01; bin 18,22 |
| `lucia3D/` | 201,74 | png 124,87; glb 45,06 |
| caché `.godot/` | 508,34 | ctex 331,05; scn 153,00 |

**D3, para debatir.** La meta escrita es **250 MiB** para el PCK base de
Windows. La decisión propuesta es partir el pack: el base se queda con el
mundo y los scripts; `avatares/` y `gltfimport/` salen a paquetes aparte.
Antes de exportar hay que retirar los pares `.blend`/`.blend1` y elegir una
sola copia de LucIA (`LcshLucIA` 49,21 MiB o `GLTF_lucIA` 37,11 MiB).

### English

`wvp3d.pck` is still 508,086,360 bytes (484.55 MiB). It was not opened and not
re-exported. The source that feeds it, `MTBGT/WoldVirtualP2P3D`, weighs:

| Folder | MiB | What weighs |
|---|---:|---|
| `avatares/` | 710.07 | fbx 380.82; glb 89.39; blend and blend1 80.47 each |
| `gltfimport/` | 245.56 | png 222.01; bin 18.22 |
| `lucia3D/` | 201.74 | png 124.87; glb 45.06 |
| `.godot/` cache | 508.34 | ctex 331.05; scn 153.00 |

**D3, for debate.** The written target is **250 MiB** for the Windows base PCK.
The proposed decision is to split the pack: the base keeps the world and the
scripts; `avatares/` and `gltfimport/` move to separate packs. Before any
export, the `.blend`/`.blend1` pairs go, and one LucIA copy stays (`LcshLucIA`
49.21 MiB or `GLTF_lucIA` 37.11 MiB).

## 6. Qué se midió y qué no / What was measured, and what was not

### Español

- Pytest del taller, CPython 3.15.2: **153 passed, 64 skipped, 12 xfailed, 0 failed**. Los 64 skip son el contrato de noviembre que el fuente de hoy no declara. El motivo está en `pytest.ini`. No se reescribieron para tapar la deriva.
- Suite STM_DEF: **54 passed**. `escanear` sigue en **MEDIA** (4 hallazgos). `arranque` PERMITIDO. `puerta` ABIERTA. No es LIMPIO: quedan `opencode/init` y el `eval` de `ziva_input_harness.gd:3120`. No se ejecutó el cargador y no se allowlisteó ese código.
- Compresión del single-file: sigue en `false`. No hay exe 2.9.5 publicado en el árbol, y esta jornada no publicó.

### English

- Workshop pytest, CPython 3.15.2: **153 passed, 64 skipped, 12 xfailed, 0 failed**. The 64 skips are the November contract that today’s source does not declare. The reason is in `pytest.ini`. Those assertions were not rewritten to hide the drift.
- STM_DEF suite: **54 passed**. `escanear` is still **MEDIA** (4 findings). `arranque` PERMITIDO. `puerta` ABIERTA. It is not LIMPIO: `opencode/init` and the `eval` at `ziva_input_harness.gd:3120` remain. The loader was not executed and that code was not allowlisted.
- Single-file compression stays `false`. There is no published 2.9.5 exe in the tree, and this day did not publish.

## 7. Llamada al debate / Call for debate

### Español

Se pide a quien revise `DevCursorIA` que comente antes de fusionar. Cuando la
comunidad llegue a un consenso, el merge es el de la foto: `DevCursorIA` entra
en `DevDAO`. GitHub ya dice que esas dos ramas se pueden fusionar. No se fusiona
en `DevTraeIA`.

Lo que se espera de la comunidad:

1. Revisar [DevDAO ← DevCursorIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDAO...DevCursorIA) y comentar ahí. El merge, cuando se haga, tiene esa base.
2. Confirmar o corregir D3: partir el PCK hacia 250 MiB, o aceptar 484 MiB y escribir esa aceptación.
3. Decidir D5: SMTPLC con bloqueo duro, o solo puntuación.
4. Decidir D8: qué hace el ledger de ubicación. `ExportJson` y `MergeExternalRecords` siguen sin llamador productivo.
5. Quien tenga dos equipos en la misma red, correr la prueba LAN y `--red-selftest` en cada uno. El código no puede inventar esa captura.
6. No ejecutar `opencode/init` ni `STM_DEF/utils/transport.py`. No silenciarlos en la allowlist para pintar el escudo de verde.
7. Esperar una ejecución real del workflow de la raíz antes de publicar o de reexportar `wvp3d.pck`.
8. Decir si el flag `OPENROUTER_VAULT_LEGACY` basta o si la bóveda debe pasar a AEAD.

Al resolver conflictos previos se conservó el texto de `DevCursorIA` donde otra
rama tocaba las mismas líneas, incluido el arranque de túnel. Si esa elección
es la peor, el comentario en la comparación con `DevDAO` es el sitio para
decirlo. Este documento no fusiona nada.

### English

Reviewers of `DevCursorIA` are asked to comment before anyone merges. When the
community reaches consensus, the merge is the one in the screenshot:
`DevCursorIA` lands on `DevDAO`. GitHub already says those two branches can be
merged. It is not merged into `DevTraeIA`.

What the community is asked to do:

1. Review [DevDAO ← DevCursorIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDAO...DevCursorIA) and comment there. When the merge happens, that is the base.
2. Confirm or correct D3: split the PCK toward 250 MiB, or accept 484 MiB and write that acceptance down.
3. Decide D5: SMTPLC with a hard block, or a score only.
4. Decide D8: what the location ledger is for. `ExportJson` and `MergeExternalRecords` still have no production caller.
5. Whoever has two machines on the same network, run the LAN test and `--red-selftest` on each. The code cannot invent that capture.
6. Do not execute `opencode/init` or `STM_DEF/utils/transport.py`. Do not allowlist them to paint the shield green.
7. Wait for a real run of the root workflow before publishing or re-exporting `wvp3d.pck`.
8. Say whether the `OPENROUTER_VAULT_LEGACY` flag is enough, or whether the vault should move to AEAD.

When earlier conflicts were resolved, `DevCursorIA` was kept wherever another
branch edited the same lines, including the tunnel startup. If that choice is
the worse one, the comment on the `DevDAO` comparison is the place to say so.
This document does not merge anything.
