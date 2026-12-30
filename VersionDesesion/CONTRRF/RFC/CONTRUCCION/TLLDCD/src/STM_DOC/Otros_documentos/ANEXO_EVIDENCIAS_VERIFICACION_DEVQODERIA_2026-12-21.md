# Anexo de evidencias · línea base y verificación §10.8 · jornada 2026-12-21

**Fecha de medición:** 21 de diciembre de 2026
**Rama de trabajo:** `DevQoderIA` (el anexo y el dictamen se commitean solo aquí; ninguna otra rama se modifica)
**Fase del plan:** F0 (evidencia congelada) + F3 (verificación §10.8) de `PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md`
**Método:** solo lectura sobre las refs verificadas (`origin/DevTraeIA`, `origin/DevOpenCodeIA`, `a97a4b33`) mediante worktrees temporales dentro de `.git/` (ya retirados al terminar) y salidas de compilación/arranque en carpetas temporales bajo `.dev/` (logs borrados tras extraer las cifras). Ninguna escritura tocó las ramas verificadas.

**Veredicto global de §10.8 a fecha de hoy: ROJO.** Ni el build C# ni el arranque headless de `DevTraeIA` pasan. El §7 del debate 18-12 («los 81 diagnósticos C# son falsos positivos del IDE») queda **refutado por medición**: el mismo estado que se debatió (`a97a4b33`) ya fallaba en `dotnet build` con 80 errores reales; la punta actual (`172e66b0`) falla con 191.

---

## 1. Entorno usado

| Herramienta | Versión / ruta |
|---|---|
| SDK .NET | `10.0.405` — único instalado (`dotnet --list-sdks` → `10.0.405 [C:\Program Files\dotnet\sdk]`) |
| Godot | `C:/Users/User/Desktop/AreaDeTrabajo/Godot_v4.7.2-stable_win64_console.exe` (variante consola) |
| Build | `dotnet build <worktree>/.../HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true --nologo -v q` con `TMP`/`TEMP` → `.dev/_tmp_build*` |
| Worktrees temporales (retirados) | `.git/wt_verify_20261221` (`172e66b0`), `.git/wt_verify_open_20261221` (`6558555a`), `.git/wt_verify_debate_20261221` (`a97a4b33`) |

No confundir con el rojo ambiental de builds descrito en jornadas anteriores: aquí el build **restaura y compila** (3 s, 0 advertencias) y termina con errores `CS` de sintaxis localizados en tres ficheros concretos; no es un fallo de entorno.

---

## 2. Línea base reproducible (F0)

```
git log -1 --format="%h %cd %s" --date=format:'%Y-%m-%d %H:%M' origin/DevTraeIA
  172e66b0 2026-12-20 20:29 Merge branch 'DevDevinIA' into DevTraeIA
git log -1 --format="%h %cd %s" --date=format:'%Y-%m-%d %H:%M' origin/DevOpenCodeIA
  6558555a 2026-12-18 14:53 Merge pull request #258 from Chicook/DevDevinIA
git merge-base origin/DevOpenCodeIA origin/DevTraeIA
  a49fc79468606efb945b03707631e2220545c26f   # Merge PR #257 (DevCursorIA)
git merge-base --is-ancestor origin/DevOpenCodeIA origin/DevTraeIA ; echo $?
  1        # DevOpenCodeIA YA NO es ancestro de DevTraeIA (la afirmación del debate 18-12 está obsoleta)
git merge-base --is-ancestor a97a4b33 origin/DevTraeIA ; echo $?
  0        # a97a4b33 sí sigue siendo ancestro
git diff --shortstat origin/DevOpenCodeIA...origin/DevTraeIA
  2023 files changed, 955650 insertions(+), 609 deletions(-)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevTraeIA >/dev/null ; echo $?
  0        # sin conflictos; el PR #254 sigue MERGEABLE / CLEAN
git diff --stat origin/DevOpenCodeIA origin/DevTraeIA -- ".../TLLDCD/src/VERSION.json" | wc -l
  0        # VERSION.json idéntico en ambas ramas
```

`VERSION.json` (idéntico en `172e66b0` y `6558555a`):

```json
{
  "version": "2.9.12.3",
  "motor": "4.7.2",
  "pck_sha256": "b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e",
  "pck_bytes": 517088196,
  "fecha": "2026-12-18"
}
```

Metadatos de GitHub consultados hoy (`gh pr view 254 --json ...` y `gh api repos/Chicook/WoldVirtualP2P3D/pulls/254`):

| Campo | Valor |
|---|---|
| PR #254 | `OPEN` · `MERGEABLE` · `CLEAN` · base `DevOpenCodeIA` ← cabeza `DevTraeIA` · `updatedAt 2026-12-20T19:29:12Z` |
| API GitHub | `changed_files 6488` · `additions 30778` · `deletions 2003438` · `commits 218` |
| Cálculo local three-dot | `2023` ficheros · `+955650 / −609` (de ellos `dd7ab05f` = 1998 ficheros / +954761) |
| Issue #252 | `OPEN` · 0 comentarios |

> La discrepancia GitHub (6 488) vs cálculo local (2 023) sigue sin explicar desde el sandbox; requiere mirar la UI de GitHub antes de citar cifras en el debate (bloqueante B2).

---

## 3. Verificación §10.8 (F3)

### 3.1 Build C# real (`dotnet build`) — ROJO en los tres estados medidos

Cada error aparece dos veces en el log (una en la lista de errores del proyecto, otra en el resumen de MSBuild); las cifras «únicas» son de `sort -u` y coinciden con la línea `N Errores` del compilador.

| Árbol compilado | Commit | Resultado | Errores únicos | Reparto por fichero |
|---|---|---|---|---|
| `origin/DevTraeIA` | `172e66b0` | **191 errores**, 0 advertencias, exit 1 | **191** | `HerraMientas/MainWindow.xaml.cs` 167 · `RedP2P/P2PNodo.cs` 23 · `p2pipfsCS/IpfsManager.cs` 1 |
| `origin/DevOpenCodeIA` | `6558555a` | **187 errores**, 0 advertencias, exit 1 | **187** | `HerraMientas/MainWindow.xaml.cs` 167 · `RedP2P/P2PNodo.cs` 19 · `p2pipfsCS/IpfsManager.cs` 1 |
| `a97a4b33` (estado canónico del debate 18-12) | `a97a4b33` | **80 errores**, 0 advertencias, exit 1 | **80** | `p2pipfsCS/P2PWebNode.cs` 77 · `p2pipfsCS/IpfsManager.cs` 1 · `RedP2P/P2PNodo.cs` 1 · `HerraMientas/MainWindow.xaml.cs` 1 |

**Contraste con el §7 del debate (18-12):** los «81 diagnósticos» (78 `P2PWebNode.cs` + 1 `IpfsManager.cs` + 1 `MainWindow.xaml.cs` + 1 `P2PNodo.cs`) **no eran falsos positivos del IDE**: el `dotnet build` real sobre `a97a4b33` devuelve 80 errores únicos en esos mismos cuatro ficheros. La «inspección visual» del debate juzgó sanas zonas que el compilador rechaza:

- `P2PWebNode.cs:304-316` (`a97a4b33`): `try {` abre en 305; `if (pathEnv)` 307-314 con `foreach` 309-313; en 314 se cierra el `if`, pero **falta la llave de cierre del `try` antes de `catch` (315)** → el `catch` cae dentro del `try` y el fichero queda desbalanceado hasta EOF (`P2PWebNode.cs(1297,1): error CS1022`).
- `MainWindow.xaml.cs:1213` (`a97a4b33`): `#endregion` sin `#region` de apertura → `CS1028`.
- `P2PNodo.cs:482-487` (`a97a4b33`): `else { VisorLog.Error("P2PNodo: error procesando petición", ex); try { res.StatusCode = 500; } ... }` — la rama `else` ocupa el lugar de un `catch (Exception ex)` y usa `ex`/`res`, que no están en ámbito en ese método → `CS1513` en 487,14.
- `IpfsManager.cs:269-275` (`a97a4b33`): ver §3.3.

### 3.2 Humo de arranque headless Godot (`172e66b0`) — FALLO

Comando (desde el project root del worktree):

```
powershell -ExecutionPolicy Bypass -File tools/humo_arranque.ps1 -Godot "C:/Users/User/Desktop/AreaDeTrabajo/Godot_v4.7.2-stable_win64_console.exe"
```

Pasos previos necesarios en un worktree limpio (ambientales, no del producto):

1. Un worktree no trae `.godot/` (import cache, gitignored): el primer intento abortó con `ERROR: Main scene's path could not be resolved from UID. Make sure the project is imported first.`
2. Importación en el worktree: `Godot_v4.7.2-stable_win64_console.exe --headless --path <wt>/.../WoldVirtualP2P3D --editor --quit` → `exit=0` (el log registra 28 líneas `ERROR`, principalmente recursos de `addons/phantom_camera` en la primera pasada; no impiden el import ni están relacionados con el fallo descrito abajo).
3. El árbol tampoco trae los gltf de avatares locales (`gltfimport/avatares/**` es gitignored; sí existen en el árbol real de trabajo), lo que produce `Resource file not found: res://gltfimport/avatares/AVH1.gltf` (y `AVMJ1.gltf`) durante el arranque. **Es ambiental del worktree** y se lista solo para separarlo del fallo real.

Resultado del script:

```
[humo] Proyecto: ...\WoldVirtualP2P3D
[humo] Motor:    C:/Users/User/Desktop/AreaDeTrabajo/Godot_v4.7.2-stable_win64_console.exe
[humo][OK]   Godot Engine v4.7.2.stable
[humo][OK]   [OptimizadorAvatares] Sistema de optimiza
[humo][FALLO] falta el marcador: [Boot.gd] Arranque WoldVirtualP2P3D iniciado
[humo][FALLO] falta el marcador: [Boot.gd] Argumentos motor (get_cmdline_args)
[humo][FALLO] falta el marcador: [Boot] Recepci
[humo][FALLO] falta el marcador: [Red/WS] Args evaluados
[humo] WARNING invalid UID: 0 (referencia R0: 2 -> defecto D1, se limpia en R1)
[humo] RESULTADO: FALLO (4 comprobacion(es))
exit=1
```

Stderr (causa raíz del fallo, **código versionado**, no ambiental):

```
SCRIPT ERROR: Parse Error: Static function "puerto_ws_local()" not found in base "Red".
   at: GDScript::reload (res://gdscrip/Boot.gd:175)
ERROR: Failed to load script "res://gdscrip/Boot.gd" with error "Parse error".
```

- En `172e66b0`, `gdscrip/Red.gd` **no define** `puerto_ws_local()` (tampoco `indice_instancia`, `puerto_api_local` ni `puerto_api_desde_ws`).
- Los llamadores siguen vivos: `gdscrip/Boot.gd:175` (`red.puerto_ws_local()`), `gdscrip/ChunkManager.gd:416,420,422,905`, `gdscrip/Sonda.gd:108`.
- Origen: commit `587ee476` (12-18 14:34, mensaje «addev», padre `91a6d08d`) — **borra 31 líneas de `gdscrip/Red.gd`** (`git show --stat 587ee476` → `Red.gd | 31 ---------------------`, 1 file changed, 31 deletions). `587ee476` es ancestro de `a97a4b33`; por inspección estática `a97a4b33` tiene el mismo estado (llamadores presentes, definición ausente), aunque el humo no se re-ejecutó sobre `a97a4b33`.
- En `origin/DevOpenCodeIA` la definición **sí existe** (`gdscrip/Red.gd:32`), es decir, la pérdida es exclusiva de la línea de `DevTraeIA`.

Lectura del resultado:

| Comprobación §10.8 | Estado medido (172e66b0) |
|---|---|
| Build C# 0 errores | **NO** — 191 errores (167 + 23 + 1) |
| Arranque headless conforme a `referencia_arranque_R0.txt` | **NO** — 2/6 marcadores; `Boot.gd` no carga por error de parseo |
| 0 warnings «invalid UID» | **SÍ** — 0 (referencia R0: 2) |
| Señales `onboarding_completado`, `avatar_confirmed`, `aspecto_confirmado`, `mi_isla_lista` cableadas | Sí estáticamente (`Boot.gd:319,406,433,592` conecta las cuatro; `emit`/`connect` en sus emisores). No se pudo ejercitar en ejecución porque `Boot.gd` no carga |
| `version_unica.py --comprobar` | **No ejecutado** — requiere el PCK local (`Actualizaciones/WoldVirtual3DP2P_Pckof.pck`, gitignored) y el árbol activo es `DevQoderIA`; queda pendiente para un árbol con `DevTraeIA` + PCK |

### 3.3 Causa raíz de los errores C# (por fichero)

Los tres ficheros rotos en `172e66b0` son **concatenaciones de dos versiones** producidas por resoluciones de conflicto/rebases defectuosos. Evidencia por fichero:

| Fichero | Defecto en `172e66b0` | Primer commit con el defecto | Propagación verificada |
|---|---|---|---|
| `HerraMientas/MainWindow.xaml.cs` | **461-468**: `#if !GODOT_SOURCE_PREVIEW` + `if (_sesionSemilla.SesionActiva) {` (apertura de la rama de sesión) con el cuerpo de `IniciarPulso` (`AutoReverse = true, RepeatBehavior... }; GlowActualizar.BeginAnimation(...)`) y `}` de cierre. El `#if` sin `#endif` abre en cascada 167 errores. | merge **`ca599eb5`** (12-18 14:25, «merge(prep): integrar DevOpenCodeIA en DevTraeIA — conflictos resueltos a favor de DevTraeIA»). Padres `96240503` y `2be83b32`: ambos **sanos** | Roto en `789c492b` (PR #256), `a49fc794` (PR #257), `6558555a` (PR #258) y `172e66b0`. Sano en `dd7ab05f`. En `a97a4b33` no está este bloque, pero sí el `CS1028` de 1213 |
| `p2pipfsCS/IpfsManager.cs` | **`DownloadKuboAsync`**: quedan las dos aperturas superpuestas — 266 `using var http = HttpClientFactory.Crear(...)` + 272 `await using (var fs = File.Create(zipPath))` (lado Factory) y 274 `using var http = HttpClientesVisor.Obtener(...)` + 300 `await using (var fs = new FileStream(zipPath, ...))` (lado OpenCodeIA) → llaves desbalanceadas; `CS1513` en 342,14 | Dos orígenes independientes del mismo error: commit rebasado **`41f978aa`** (12-18 14:34, «refactor(http): centralizar HttpClient en HttpClientFactory»; padre `ad999054` sano) y merge **`ca599eb5`** (padres `96240503` y `2be83b32` sanos) | Presente en `a97a4b33`, `dd7ab05f`, `172e66b0` y `6558555a`: es el único error C# común a todos los estados medidos |
| `RedP2P/P2PNodo.cs` | **Dos defectos superpuestos**. (a) `ProcesarPeticionAsync` 413-431: `var info = new` seguido de `if (!CabecerasSeguras.TokenValido(req, TokenSesion, "invitacion")) {...}` + `if (ruta == "/ping") { nodo = _nombreUsuario, ... };` (inicializador de objeto sin `new { }`). (b) 490-506: `else` suelto + `}` y bloque `else if (ruta == "/peer" ...)` duplicado. Usa `req`/`res` de otro ámbito | Defecto (a): merge **`ca599eb5`**. Defecto (b): linaje rebasado (`a97a4b33`, `dd7ab05f`: `else { VisorLog.Error(..., ex); ... res ... }`). **`172e66b0`** (merge 12-20 20:29) concatena ambos | `6558555a` tiene (a) (19 errores únicos); `a97a4b33` y `dd7ab05f` tienen (b); `172e66b0` tiene (a)+(b) (23 errores únicos) |
| `p2pipfsCS/P2PWebNode.cs` | Bloque `try/foreach/catch` 304-316 sin la llave que cierra el `try` antes de `catch` | commit rebasado **`bc6f0ca6`** (12-18 14:34, «docs(catch): documentar la intencion de los catch vacios»; padre `41f978aa`) | 77 errores en `a97a4b33`; **sano en `172e66b0` y `6558555a`** (las líneas 318-335 de las puntas están balanceadas) |

Nota de trazabilidad de la jornada: el ensayo `ca599eb5` es citado en el debate 18-12 como «redundante»; sin embargo, es el punto donde nacen los defectos de `MainWindow.xaml.cs`, `P2PNodo.cs` (a) e `IpfsManager.cs` del linaje actual. El rebase `a97a4b33` (el estado «canónico» del debate) no estaba sano: 80 errores de build y `Red.gd` mutilado.

---

## 4. Qué se ha verificado y qué no

Verificado con medición fresca (hoy, 2026-12-21):

- Línea base de ramas (SHAs, merge-base, is-ancestor, shortstat three-dot, merge-tree, `VERSION.json`, metadatos GitHub del PR #254 e issue #252).
- `dotnet build` real sobre `172e66b0`, `6558555a` y `a97a4b33`.
- Causa raíz por fichero del build rojo (tabla §3.3) con comprobación de blobs en los padres de cada merge.
- Humo headless `tools/humo_arranque.ps1` sobre `172e66b0` (tras importación del proyecto en el worktree) y causa raíz del parseo de `Boot.gd`.
- Cableado estático de las cuatro señales de onboarding en `172e66b0` (`Boot.gd:319,406,433,592`).

No verificado / pendiente:

- `version_unica.py --comprobar` (necesita PCK local; §3.2).
- Ejecución efectiva de las señales de onboarding en el mundo (bloqueada por el parseo de `Boot.gd`).
- Verificación en la UI de GitHub de la discrepancia de cifras del PR #254 (6 488 vs 2 023).
- Arreglo de cualquiera de los defectos: este anexo solo mide; el dictamen `DEBATE_MERGE_DEVOPENCODEIA_RESPUESTA_DEVQODERIA_2026-12-21_ES_EN.md` propone y el dueño decide.

---

*Evidencia recogida en solo lectura. Worktrees temporales, logs y carpetas de build bajo `.dev/` fueron retirados al cerrar la medición; `git status` queda limpio salvo los documentos nuevos de esta jornada.*
