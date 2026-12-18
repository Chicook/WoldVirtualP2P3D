# Deuda técnica generada el 2026-12-15 · Visor WoldVirtual P2P 3D

**Technical debt generated on 2026-12-15 · WoldVirtual P2P 3D viewer**

| | |
|---|---|
| Rama / Branch | `DevOpenCodeIA` (HEAD `1b37cf76` → `2d4f5862`) |
| Alcance / Scope | `TLLDCD/src/VSC#` (visor C#), `TLLDCD/src/MTBGT` (mundo Godot), `TLLDCD/src/STM_BKCH` (blockchain), `TLLDCD/src/STM_HRTS`, `.dev` (entorno, CI) |
| Commits de la jornada / Day commits | **53** (mayoría automáticos: `adev`, `addev`, `addve`) |
| Ficheros tocados / Files touched | **296** |
| Suite xUnit | **127/127** al cierre (partía de 114) |
| Autodiagnóstico / Self-test | `--seguridad-selftest` **25/25** (partía de 23/25) |

> Documento generado a partir del análisis de la conversación de la jornada y del
> historial de commits del 2026-12-15. No se ha publicado ninguna release.
>
> Generated from the analysis of the day's conversation and the commit history for
> 2026-12-15. No release has been published.

---

## 0. Resumen ejecutivo / Executive summary

**ES.** La jornada se dedicó a cerrar vectores de ataque reales del visor y, sobre
todo, a **reparar la cadena de distribución**: el ejecutable, el mundo (`PCK`) y
las ramasayn no formaban un todo coherente. Se descubrió que el `PCK` que
"tenía el visor" provenía de **otra rama** (`DevDAO`), que la rama de trabajo no
contenía el fix **F2** de la cadena LAN/UDP, y que el visor se negaba a
arrancar cuando otro proceso mantenía bloqueado su runtime. Se introdujeron el
módulo de blindaje transversal (8 ficheros), la política de credenciales de
sesión (`SesionSegura`), la extracción atómica del runtime, la persistencia de la
blockchain local y un CI que por fin ejecuta la suite de pruebas.

Quedan **25 puntos de deuda** catalogados abajo: 9 cerrados hoy, 16 abiertos. Los
abiertos más graves son la divergencia entre ramas (D-05), el snapshot de
desarrollo que no compila (D-01) y el `global.json` que exige un SDK ausente
(D-02).

**EN.** The day was spent closing real attack vectors in the viewer and, above
all, **repairing the distribution chain**: the executable, the world (`PCK`) and
the branches were not a coherent whole. It was discovered that the `PCK` the
viewer "had" came from **another branch** (`DevDAO`), that the working branch did
not contain the **F2** LAN/UDP chain fix, and that the viewer refused to start
when another process held its runtime locked. The day introduced the transverse
blindness module (8 files), the session-credential policy (`SesionSegura`),
atomic runtime extraction, local blockchain persistence and a CI that finally
runs the test suite.

**25 debt items** are catalogued below: 9 closed today, 16 still open. The most
serious open ones are the branch divergence (D-05), the development snapshot that
does not compile (D-01) and the `global.json` demanding a missing SDK (D-02).

---

## 1. Tabla resumen / Summary table

| ID | Severidad | Área / Area | Estado / Status | Título |
|----|-----------|-------------|----------------|--------|
| D-01 | **Alta** | Build / Compilación | ⬜ Abierto | El snapshot `WoldVirtual3DP2P3D/Desarrollo` no compila |
| D-02 | **Alta** | Entorno / Toolchain | ⬜ Abierto | `.dev/global.json` exige un SDK no instalado |
| D-03 | **Alta** | Mundo / World | ⬜ Abierto | El mundo vive en dos árboles divergentes |
| D-04 | **Alta** | Mundo / World | ⬜ Abierto | El fix F2 solo existe en `DevDAO` |
| D-05 | **Alta** | VCS | ⬜ Abierto | Ramas divergentes 245/66 commits |
| D-06 | Media | VCS | ⬜ Abierto | El PCK no puede versionarse (límite 100 MB de GitHub) |
| D-07 | Media | Build / Distribución | ⬜ Abierto | Un worktree no sirve para exportar el mundo |
| D-08 | **Alta** | Arranque / Startup | ✅ Cerrado | El runtime se invalidaba por el MVID |
| D-09 | **Alta** | Arranque / Startup | ✅ Cerrado | Reutilización sin comprobar el embebido |
| D-10 | **Alta** | Portal / WebNodo | ✅ Cerrado | Ocultar `tunnel_url` rompió el HUD del mundo |
| D-11 | **Alta** | Blockchain | ✅ Cerrado | La blockchain moría con el visor |
| D-12 | Media | Blockchain | ✅ Cerrado | No había supervisión de la blockchain |
| D-13 | Media | QA / Autodiagnóstico | ✅ Cerrado | `--webnodo-selftest` roto desde el 14-dic |
| D-14 | **Alta** | Seguridad / Zero-Trust | ✅ Cerrado | La frontera no detectaba path traversal |
| D-15 | **Crítica** | Seguridad / Credenciales | ✅ Cerrado | La API pública podía revelar el secreto |
| D-16 | **Alta** | Seguridad / Credenciales | ✅ Cerrado | Fail-open con credencial esperada vacía |
| D-17 | **Alta** | Build / Multi-plataforma | ✅ Cerrado | `VisorLinux` no enlazaba el blindaje |
| D-18 | Media | QA / CI | ✅ Cerrado | El CI no ejecutaba los tests |
| D-19 | Media | VCS / Proceso | ⬜ Abierto | El commit automático commitea sin control |
| D-20 | Media | Estructura / Structure | ⬜ Abierto | Núcleo duplicado en el snapshot |
| D-21 | Baja | Calidad / Code smell | ⬜ Abierto | `RegistrarSalida` quedó código muerto |
| D-22 | Media | Versionado / Versioning | ⬜ Abierto | `VERSION.json` no refleja la release publicada |
| D-23 | Baja | Entorno / Temporal | ⬜ Abierto | Artefactos temporales en `.dev/build` |
| D-24 | Media | Mundo / World | ⬜ Abierto | El PCK canónico se sustituye a mano |
| D-25 | Baja | Limpieza / Cleanup | ⬜ Abierto | Runtimes huérfanos `*.nuevo-<guid>` sin purgar |

---

## 2. Deuda abierta / Open debt

### D-01 · El snapshot de desarrollo no compila / The development snapshot does not compile

**Severidad / Severity:** Alta / High
**Ámbito / Scope:** `TLLDCD/src/VSC#/Visor3Ddesarrollo/WoldVirtual3DP2P3D/Desarrollo/`

El `.csproj` del snapshot enlaza ficheros del **árbol principal** pero su copia
local de `RedP2P` está incompleta: falta `ConfigRed.cs`.

The snapshot's `.csproj` links files from the **main tree** but its local
`RedP2P` copy is incomplete: `ConfigRed.cs` is missing.

```xml
<!-- WoldVirtual3DP2P3D/Desarrollo/HerraMienta/Visor3D.csproj -->
<Compile Include="..\..\..\Chat\ChatRelayServer.cs" ... />
<Compile Include="..\..\..\Services\DescubrimientoP2P.cs" ... />
<Compile Include="..\RedP2P\**\*.cs" ... />   <!-- falta ConfigRed.cs -->
```

```csharp
// ChatRelayServer.cs:106 — no resuelve en el snapshot
public bool Start(int puertoPreferido = ConfigRed.PuertoChat,
                   int intentos = ConfigRed.RangoChat)
```

```
error CS0103: El nombre 'ConfigRed' no existe en el contexto actual
```

**Preexistente**, no introducido hoy, pero invisible porque el CI no compila ese
proyecto. **Preexisting**, not introduced today, but invisible because the CI does
not build that project.

---

### D-02 · `.dev/global.json` exige un SDK no instalado

**Severidad:** Alta · **Ámbito:** `.dev/global.json`

```json
{
  "sdk": {
    "version": "8.0.400",
    "rollForward": "latestFeature",
    "allowPrerelease": true
  }
}
```

`latestFeature` **no** sube de major: con `10.0.405` como único SDK instalado,
cualquier build lanzado dentro de `.dev` aborta:

```
A compatible .NET SDK was not found.
Requested SDK version: 8.0.400
```

**Impacto:** obliga a compilar desde fuera de `.dev` (ruta con `#`, que además
MSBuild interpreta como inicio de comentario en la línea de comandos).

**Impact:** forces building from outside `.dev` (a path containing `#`, which
MSBuild also treats as a comment start on the command line).

---

### D-03 · El mundo vive en dos árboles divergentes

**Severidad:** Alta · **Ámbito:** `MTBGT/WoldVirtualP2P3D` y `.dev/rebuild287/Godot`

| Fichero / File | `MTBGT` (15-dic 17:00) | `.dev/rebuild287/Godot` (14-dic 00:54) |
|---|---|---|
| `Red.gd` | `40857b33cc` | distinto |
| `ChunkManager.gd` | `18e3f8b9ae` | `1213eb990f7f` |
| `Sonda.gd` | `68fb05baff` | `402b45478b8e` |
| `Boot.gd` | `8574cc773f` | `ba15d15a88` |

No hay ninguna fuente única de verdad del mundo: el export del PCK puede salir
de cualquiera de los dos. El primer PCK exportado hoy salió de `MTBGT` con el
mundo del 12-dic, que **no** incluye el fix F2.

There is no single source of truth for the world: the PCK export can come from
either tree. The first PCK exported today came from `MTBGT` with the 12-Dec world,
which **does not** include the F2 fix.

---

### D-04 · El fix F2 solo existe en `DevDAO`

**Severidad:** Alta · **Ámbito:** VCS

```
$ git branch -a --contains 55fe00ff
  DevDAO
  remotes/origin/DevDAO
```

El commit `55fe00ff` — *"fix(F2): destino y esquema de la cadena LAN — señal por
HTTP a la API, mundo por WS"* (14-dic 13:05) — **no** está en `DevOpenCodeIA`
ni en `WoldVirtualP2P3D` (la principal). Por eso el PCK de esta rama arrastraba
un mundo sin la corrección de la cadena LAN/UDP.

The `55fe00ff` commit is **not** in `DevOpenCodeIA` nor in `WoldVirtualP2P3D`,
which is why this branch's PCK carried a world without the LAN/UDP chain fix.

---

### D-05 · Ramas divergentes 245/66 commits

**Severidad:** Alta · **Ámbito:** VCS

```
$ git rev-list --count DevOpenCodeIA..WoldVirtualP2P3D   → 245
$ git rev-list --count WoldVirtualP2P3D..DevOpenCodeIA   →  66
```

Un merge real de `WoldVirtualP2P3D` a `DevOpenCodeIA` produce:

```
3.227 ficheros en estado · ~50 conflictos
CONFLICT (content): .../Seguridad/SeguridadSesionUnica/AlmacenSeguro.cs
CONFLICT (content): .../HerraMienta/MainWindow.Red.cs
CONFLICT (content): .../Seguridad/Blindaje/CabecerasSeguras.cs
CONFLICT (modify/delete): .gitignore
CONFLICT (content): .dev/.github/workflows/ci.yml
```

Riesgo: el merge pisaría el blindaje de la jornada, los workflows de `.dev` y el
`.gitignore`. **Mitigación aplicada:** merge limitado al subárbol del mundo
(`git checkout DevDAO -- MTBGT/WoldVirtualP2P3D`), sin tocar el C#.

Risk: the merge would overwrite the day's blindness work, the `.dev` workflows and
the `.gitignore`. **Mitigation applied:** merge limited to the world subtree.

---

### D-06 · El PCK no puede versionarse

**Severidad:** Media · **Ámbito:** `.gitignore`

```
*.pck
*.pck.bak*
*.zip
godot_exe.zip
wvp3d.pck
```

El PCK pesa 517 MB y **GitHub rechaza blobs de más de 100 MB**: un
`git add -f` haría fallar el `push` del repositorio entero. La vinculación del
mundo con la rama es por **ruta + digest en `VERSION.json`**, no por historial:

```json
{
  "version": "2.9.12",
  "motor": "4.7.2",
  "pck_sha256": "6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c",
  "pck_bytes": 517086644,
  "fecha": "2026-12-15"
}
```

---

### D-07 · Un worktree no sirve para exportar el mundo

**Severidad:** Media · **Ámbito:** Distribución

Se creó un worktree de `WoldVirtualP2P3D` para exportar el mundo "desde la otra
rama". El exportó un PCK de **154 MB** en vez de 517 MB, con
`project.binary` de 5.164 B: los assets pesados (avatares GLB, texturas PNG) están
en `.gitignore` y **no viajan en un worktree**.

```
PCK del worktree: 161.596.568 B   ← incompleto
PCK del árbol real: 517.088.068 B
```

**Regla operativa:** el PCK se exporta **siempre** desde el árbol de trabajo
completo, nunca desde un worktree.

---

### D-19 · El commit automático commitea sin control

**Severidad:** Media · **Ámbito:** Proceso

53 commits en la jornada, la mayoría con mensajes `adev`, `addev`, `addve`,
`DEVADD`. El historial no describe el cambio, no hay autoría técnica y no hay
trazabilidad entre commit y cambio real.

---

### D-20 · Núcleo duplicado en el snapshot

**Severidad:** Media · **Ámbito:** `WoldVirtual3DP2P3D/Desarrollo/`

El snapshot replica `Chat`, `Services`, `RedP2P`, `p2pipfsCS` y `Seguridad`
**sin** `ConfigRed.cs` ni los módulos de `Seguridad/Blindaje/`. Es una copia
mantenida a mano que ya no compila (D-01).

---

### D-21 · `RegistrarSalida` quedó código muerto

**Severidad:** Baja · **Ámbito:** `Services/ServidorBlockchainOficial.cs`

Tras desacoplar el proceso Python (D-11), el log ya lo escribe el propio script
(`--log`), de modo que el `AppendAllText` desde C# ya no se invoca:

```csharp
// Ya no se usa: el script escribe su propia salida en --log.
void RegistrarSalida(string? linea)
{
    lock (logLock)
        File.AppendAllText(logFile, $"[{DateTime.Now:yyyy-MM-dd HH:mm:ss}] {linea}{Environment.NewLine}");
}
```

**Deuda:** eliminar el método y la variable `logLock`, o recuperar la captura
como red de seguridad.

---

### D-22 · `VERSION.json` no refleja la release publicada

**Severidad:** Media · **Ámbito:** Versionado

`VERSION.json` declaraba `2.9.5` mientras la release publicada era `2.9.12.x`.
El número real se pasaba por línea de comandos (la "excepción documentada D-C"):

```
dotnet publish ... -p:WoldVersion=2.9.12 -p:AssemblyVersion=2.9.12.3 ...
```

Consecuencia: `version_unica.py --comprobar` da el árbol por bueno porque solo
compara el **PCK**, no el **número**. La fuente única de verdad del número está
partida en dos sitios.

**Today:** `VERSION.json` queda en `2.9.12` (el número mayor) y el patch
`2.9.12.3` sigue por CLI. Sigue sin unificarse.

---

### D-23 · Artefactos temporales en `.dev/build`

**Severidad:** Baja · **Ámbito:** `.dev/build/release_2_9_12_3/`

- `src\` → **junction** creada para poder editar el proyecto sinFallar con el
  nombre de carpeta en mayúsculas (`HerraMienta` + `s`).
- `runtime_verificacion\`, `perfil_real\`, `godot_perfil_*\`, `bundle_extract\`.
- Worktree externo en `%TEMP%\opencode\wvp_mundo_principal` (debe retirarse).

**Deuda:** limpiar los worktree/junction al cerrar la jornada y decidir qué
scripts de build se versionan y cuáles son de un solo uso.

---

### D-24 · El PCK canónico se sustituye a mano

**Severidad:** Media · **Ámbito:** `VSC#/wvp3d.pck`

Durante la jornada el fichero canónico cambió tres veces sin más registro que
el digest de `VERSION.json`:

| Momento | SHA-256 | Procedencia |
|---|---|---|
| Inicio | `a749b3f8…` | v2.9.7 |
| Export local | `b1eedacc…` | mundo de `MTBGT` (12-dic) |
| Final | `6ad8f0e6…` | mundo de `DevDAO` (14-dic, con F2) |

**Deuda:** un procedure reproducible (`exportar_pck_en.ps1`) ya existe en
`.dev/build/release_2_9_12_3/`, pero debe pasar a formar parte del flujo
canónico (`gestor.bat`) para que la sustitución del PCK no dependa de la
memoria.

---

### D-25 · Runtimes huérfanos `*.nuevo-<guid>` sin purgar

**Severidad:** Baja · **Ámbito:** `AppExtractor`

Cuando el runtime anterior está bloqueado, la corrección lo deja en su sitio y
adopta un directorio alterno:

```csharp
catch (Exception ex)
{
    string alterno = RuntimeDir + ".nuevo-" + Guid.NewGuid().ToString("N");
    VisorLog.Warn($"[extracción] El runtime anterior está bloqueado; se extrae en uno alterno. {ex.Message}");
    RuntimeDir = alterno;
}
```

`RuntimeCleaner` purga las **versiones** dentro de la raíz canónica, pero no
estos directorios alternos hermanos. Cada arranque con el runtime bloqueado
deja ~870 MB huérfanos.

**Deuda:** purgar `runtime\*.nuevo-*` en `RuntimeCleaner.EjecutarAlArrancar()`.

---

## 3. Deuda cerrada hoy / Debt closed today

### D-08 · El runtime se invalidaba por el MVID — **CERRADO**

**Severidad:** Alta · **Fichero:** `HerraMienta/AppExtractor.cs`

El runtime se reutilizaba solo si el `build_id` (MVID del ensamblado) coincidía.
Un bundle single-file y un build normal del **mismo código** tienen MVID
distinto → el visor reextraía 870 MB en cada arranque; si otro proceso lo
bloqueaba, se negaba a arrancar con *"Error de extracción"*.

The runtime was reused only when the `build_id` (assembly MVID) matched. A
single-file bundle and a normal build of the **same code** have different
MVIDs, so the viewer re-extracted 870 MB on every start; if another process held
it locked, the viewer refused to start.

```csharp
// ANTES / BEFORE
if (lines.Length > 0 && lines[0].Trim() == AppVersion &&
    Array.Exists(lines, line => line == "build_id=" + assembly.ManifestModule.ModuleVersionId))
```

```csharp
// AHORA / NOW: solo la version decide; el MVID se guarda como informacion
if (lines.Length > 0 && lines[0].Trim() == AppVersion)
```

Además se añadió el **directorio alterno** ante bloqueo y el `RuntimeDir` pasó a
ser mutable para poderlo adoptar.

---

### D-09 · Reutilización sin comprobar el contenido embebido — **CERRADO**

**Severidad:** Alta · **Fichero:** `HerraMienta/AppExtractor.cs`

Al quitar el MVID, la comparación quedó entre el **marcador** y el **disco**: un
runtime de una build anterior se reutilizaba aunque el ejecutable llevara otro
mundo. La corrección compara contra el **recurso embebido del ensamblado en
ejecución**.

When the MVID check was dropped, the comparison was left between the *marker* and
the *disk*: a runtime from an older build was reused even though the executable
carried a different world. The fix compares against the **embedded resource of
the running assembly**.

```csharp
// Hashes del CONTENIDO EMBEBIDO de esta build: son la referencia para
// decidir si el runtime en disco sirve.
string pckHashEmbebido = "";
if (expectsPck)
{
    using var pckStream = assembly.GetManifestResourceStream("Visor3D.wvp3d.pck")
        ?? throw new InvalidDataException("No se pudo leer el mundo embebido.");
    pckHashEmbebido = CalcularSha256(pckStream) ?? "";
}

bool pckOk = !expectsPck ||
    (!string.IsNullOrEmpty(pckHashEmbebido) &&
     CalcularSha256(PckPath) == pckHashEmbebido &&
     expectedPckHash == pckHashEmbebido);
```

Se añadió `godot_zip_sha256` al marcador para poder comparar el motor sin
desempaquetarlo.

---

### D-10 · Ocultar `tunnel_url` rompió el HUD del mundo — **CERRADO**

**Severidad:** Alta · **Fichero:** `Services/WebNodoService.cs`

Al endurecer la credencial del portal se ocultó también `tunnel_url`. El HUD del
metaverso lo consulta **sin credencial** para pintar el botón *"WebNodo
(Online)"* → el botón se quedaba sin URL.

When the portal credential was hardened, `tunnel_url` was hidden too. The
metaverse HUD queries it **without a credential** to paint the *"WebNodo
(Online)"* button → the button lost its URL.

```csharp
// ANTES / BEFORE  (tunel condicional)
string tunnelVisible = (credencialApi || invitacionValida) ? tunnelUrl : "";

// AHORA / NOW: el tunel es publico; lo secreto es la invitacion
string tunnelVisible = tunnelUrl;

string invitacion = "";
if (online && invitacionValida)
{
    string token = tokenInvitacion!;
    invitacion = ConstruirEnlaceInvitacion(tunnelUrl, hostRaiz, token);
}
```

**Lección / Lesson:** la URL pública del túnel es pública por diseño (ya está en
el HTML del portal y en el enlace que se comparte); el único material sensible es
el **token de invitación**.

Fijado con tests en `Tests/SesionSeguraTests.cs`
(`El_tunel_es_publico_pero_la_invitacion_no`).

---

### D-11 / D-12 · La blockchain moría con el visor y no había supervisión — **CERRADO**

**Severidad:** Alta / Media · **Ficheros:** `Services/ServidorBlockchainOficial.cs`,
`STM_BKCH/stm_bkch1/servidor_oficial.py`, `HerraMienta/MainWindow.xaml.cs`

El proceso Python se lanzaba con `RedirectStandardOutput/Error = true`: al cerrar
el visor, los pipes se rompían y el servidor caía; además `Detener()` lo mataba
explícitamente. No había nada que lo relanzara si caía por un error propio.

The Python process was launched with redirected pipes: when the viewer closed, the
pipes broke and the server died; `Detener()` also killed it explicitly. Nothing
brought it back if it crashed on its own.

**1. El script escribe su propio log** (`--log`), de modo que no depende de la
consola del visor:

```python
parser.add_argument(
    "--log",
    default="",
    help=(
        "Fichero donde escribir la salida del servidor. Permite lanzarlo "
        "desacoplado del visor: al redirigir aqui stdout y stderr, el "
        "servidor no depende de la consola del visor y sobrevive a su cierre."
    ),
)
...
if args.log:
    try:
        _registro = open(args.log, "a", encoding="utf-8", buffering=1)
        sys.stdout = _registro
        sys.stderr = _registro
    except OSError:
        pass
```

**2. El visor lo lanza desacoplado** (sin tuberías heredadas):

```csharp
var psi = new ProcessStartInfo
{
    FileName = pyExe,
    Arguments = $"\"{scriptPath}\" --puerto {_puerto} --sin-cuota-ubicacion --log \"{logFile}\"",
    WorkingDirectory = Path.GetDirectoryName(scriptPath) ?? "",
    UseShellExecute = false,
    CreateNoWindow = true,
    WindowStyle = ProcessWindowStyle.Hidden,
    // Sin redireccion: nada que se rompa al cerrar el visor.
    // El script escribe su propia salida en --log.
    RedirectStandardOutput = false,
    RedirectStandardError = false
};
```

**3. Subrutina de persistencia** (supervisor) que vigila y relanza:

```csharp
public void IniciarSupervisor(int intervaloSegundos = 5, int maxRelanzamientos = 5)
{
    if (_tareaSupervisor != null && !_tareaSupervisor.IsCompleted) return;

    _ctsSupervisor?.Dispose();
    _ctsSupervisor = new CancellationTokenSource();
    CancellationToken ct = _ctsSupervisor.Token;

    _tareaSupervisor = Task.Run(async () =>
    {
        while (!ct.IsCancellationRequested)
        {
            try { await Task.Delay(TimeSpan.FromSeconds(intervaloSegundos), ct); }
            catch (OperationCanceledException) { break; }

            if (ct.IsCancellationRequested) break;
            if (await ConsultarSaludAsync())
            {
                _relanzamientosConsecutivos = 0;
                continue;
            }

            // El servidor no responde: se relevanta. El backoff evita un
            // bucle de relanzamientos si el script falla siempre.
            if (_relanzamientosConsecutivos >= maxRelanzamientos) { ... break; }

            _relanzamientosConsecutivos++;
            int espera = Math.Min(30, 2 * _relanzamientosConsecutivos);
            ...
            await IniciarAsync(ct);
        }
    }, ct);
}
```

**4. `Detener()` ya no mata el servidor** (queda como servicio persistente);
`DetenerDefinitivo()` hace el apagado explícito.

```csharp
public void Detener()
{
    DetenerSupervisor();
    try
    {
        if (_proceso != null && !_proceso.HasExited)
            VisorLog.Info(
                "[Blockchain] El servidor oficial sigue encendido: la blockchain local " +
                "es persistente y queda disponible en el puerto.");
    }
    ...
}
```

**Verificado:** el servidor desacoplado **sigue respondiendo** tras cerrarse
quien lo lanzó (`/status` → `bloques=21`).

---

### D-13 · `--webnodo-selftest` roto desde el 14-dic — **CERRADO**

**Severidad:** Media · **Fichero:** `Services/WebNodoSelfTest.cs`

El commit `f8d4841f` cambió la versión sembrada a `VersionInstalada`; el test
seguía esperando el tamaño sembrado (`11.8`) mientras el portal anuncia el
**tamaño real del binario local**. El fallo dormía porque el CI no ejecutaba ese
self-test.

The `f8d4841f` commit changed the seeded version; the test still expected the
seeded size while the portal correctly announces the **real local binary size**.
The failure slept because the CI never ran that self-test.

```csharp
// Con la version instalada en vigor el portal sirve el binario LOCAL, asi que
// el tamano anunciado debe ser el REAL de ese binario.
long bytesLocales = new FileInfo(binario).Length;
string esperadoLocal = (bytesLocales / 1048576.0).ToString("0.0", CultureInfo.InvariantCulture);
check("/api/info anuncia el tamano real del binario local",
      raiz.GetProperty("tamano_mb").GetString() == esperadoLocal,
      $"{raiz.GetProperty("tamano_mb").GetString()} vs {esperadoLocal}");
```

Se añadió además el caso complementario (release remota sin binario local).

---

### D-14 · La frontera zero-trust no detectaba path traversal — **CERRADO**

**Severidad:** Alta · **Fichero:** `Seguridad/SeguridadSesionUnica/FronteraSeguraZeroTrust.cs`

`EsRutaPermitida` normalizaba con `GetFullPath` **antes** de validar:
`../../Windows/System32/cmd.exe` resolvía dentro de la raíz canónica y pasaba el
filtro de prefijo.

`EsRutaPermitida` normalized with `GetFullPath` **before** validating:
`../../Windows/System32/cmd.exe` resolved inside the canonical root and passed
the prefix filter.

```csharp
// ANTES / BEFORE: normalizar antes de validar convertia un intento de
// travesía en una ruta aparentemente inocua.
// if (lines.Length > 0 && ... build_id ...)  →  se llego a:
// string res = Path.GetFullPath(ruta);   ← primero normalizaba

// AHORA / NOW: se examina la ruta ORIGINAL
if (ContieneSegmentoTravesia(ruta))
    return false;
```

```csharp
/// <summary>
/// True si la ruta contiene algún segmento de travesía «..».
/// Se examina la ruta ORIGINAL, no la normalizada: normalizar con
/// <c>GetFullPath</c> resolvería el «..» y ocultaría el intento de escape.
/// </summary>
private static bool ContieneSegmentoTravesia(string ruta)
{
    foreach (string segmento in ruta.Split('/', '\\'))
    {
        if (segmento == "..") return true;
    }
    return false;
}
```

El self-test pasó de **23/25 a 25/25**.

---

### D-15 / D-16 · Credenciales: escalada de privilegio y fail-open — **CERRADO**

**Severidad:** Crítica / Alta · **Ficheros:** `Seguridad/Blindaje/SesionSegura.cs`
(nuevo), `Services/WebNodoService.cs`, `Chat/ChatRelayServer.cs`, `RedP2P/P2PNodo.cs`

**D-15.** El token de API del portal viaja **embebido en el HTML que sirve
cualquiera**, y `ConstruirEstadoP2P` lo aceptaba como credencial suficiente
para devolver `invitacion_url`: el **token de invitación de sesión**, que
gobierna el proxy WebSocket (`/chat` y la raíz del motor), el plano `/p2p` y la
API del nodo P2P. Cualquier visitante del portal escalaba al secreto de la
sesión.

The portal API token travels **embedded in the HTML served to anyone**, and
`ConstruirEstadoP2P` accepted it as sufficient to return `invitacion_url`: the
**session invitation token**, which governs the WebSocket proxy, the `/p2p` plane
and the P2P node API. Any portal visitor could escalate to the session secret.

**D-16.** `CriptoSegura.IgualesTiempoConstante("", "")` devuelve **true**: si
`TokenInvitacion` quedaba vacío o mal formado, `?invitacion=` colaba en el
proxy WebSocket.

`CriptoSegura.IgualesTiempoConstante("", "")` returns **true**: if
`TokenInvitacion` were empty or malformed, `?invitacion=` got through the
WebSocket proxy.

**Módulo nuevo / New module** — `Seguridad/Blindaje/SesionSegura.cs`:

```csharp
/// <summary>
/// Política única de credenciales de sesión del visor. Decide qué token es
/// aceptable, en qué formato y qué puede revelar cada uno.
/// </summary>
/// <remarks>
/// Spanish: Política única de credenciales de sesión del visor.
/// Centraliza el formato del token (32 hexadecimales = 16 bytes CSPRNG), la
/// comparación en tiempo constante y, sobre todo, el principio <b>fail-closed</b>:
/// una credencial esperada vacía o mal formada NUNCA autoriza nada.
///
/// English: Single policy for the viewer's session credentials. Centralizes the
/// token format (32 hex chars = 16 CSPRNG bytes), the constant-time comparison
/// and, above all, the <b>fail-closed</b> principle: an empty or malformed
/// expected credential NEVER authorizes anything.
/// </remarks>
public static class SesionSegura
{
    public const int LongitudTokenSesion = 32;
    public const int BytesTokenSesion = LongitudTokenSesion / 2;

    public static bool EsTokenSesionValido(string? token) { ... }

    public static bool CredencialCoincide(string? esperada, string? recibida)
    {
        // Fail-closed: sin credencial esperada válida no hay autorización posible.
        if (!EsTokenSesionValido(esperada)) return false;

        string? limpia = NormalizarTokenSesion(recibida);
        if (limpia == null) return false;

        return CriptoSegura.IgualesTiempoConstante(limpia, esperada);
    }
}
```

Aplicado en los **cinco** puntos de comparación: proxy WebSocket, plano `/p2p`,
superficie `/api/*`, handshake del relay de chat y los setters de token del nodo
P2P, del relay y del portal.

---

### D-17 · `VisorLinux` no enlazaba — **CERRADO**

**Severidad:** Alta · **Fichero:** `VisorLinux/VisorLinux.csproj`

```xml
<!-- Blindaje transversal (Visor3D.Seguridad.Blindaje): criptografía, límites de
     entrada, validación de URL, confinamiento de rutas, lanzamiento de procesos,
     cabeceras de seguridad, auditoría y política de credenciales de sesión.
     El núcleo compartido (WebNodo, RedP2P, Chat, actualizador) depende de él:
     sin estos ficheros el visor Linux no enlaza. -->
<Compile Include="../Seguridad/Blindaje/*.cs" Link="Comun/Seguridad/Blindaje/%(Filename)%(Extension)" />
```

La build de Linux no compilaba **desde la creación del módulo**; nadie lo notó
porque el CI no la compilaba.

---

### D-18 · El CI no ejecutaba los tests — **CERRADO**

**Severidad:** Media · **Fichero:** `.dev/.github/workflows/ci.yml`

Antes solo compilaba el proyecto WPF principal. Ahora:

```yaml
  csharp-tests:
    name: C# Tests (xUnit)
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with:
          dotnet-version: "8.0.x"
      # La suite xUnit fija el comportamiento del blindaje transversal:
      # credenciales de sesion, limites de entrada, rutas, ZIP y procesos.
      - name: Suite xUnit del visor
        working-directory: VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests
        run: dotnet test Visor3DTests.csproj -c Debug --nologo -v:minimal

  visor-linux:
    name: C# Visor Linux
    runs-on: ubuntu-latest
    steps:
      ...
      - name: Compilar visor Linux
        working-directory: VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/VisorLinux
        run: dotnet build VisorLinux.csproj -c Debug -p:SkipGodotAssets=true
```

Y se añadieron los self-tests de WebNodo y de seguridad al job principal.

---

## 4. Deuda funcional añadida hoy / Functional debt added today

### D-24 bis · El mundo y el código pueden volver a desalinearse

El visor con la **v2.9.12.3** lleva el mundo de `DevDAO` (14-dic, con F2), pero
el **código C#** de esta rama es el de hoy. La cadena LAN/UDP del motor (F2)
habla con la API P2P del visor mediante un contrato que **esta rama no
contiene**. El arranque y la sesión funcionan (verificado visualmente: DAO,
ciudadanía, vecinos y carrusel), pero la **conexión entre dos equipos en redes
distintas sigue sin validarse de extremo a extremo**.

The v2.9.12.3 viewer carries the `DevDAO` world (with F2) while this branch's
**C# code** is today's. The F2 LAN/UDP chain talks to the viewer's P2P API
through a contract **this branch does not contain**. Boot and session work
(verified visually), but **end-to-end connectivity between two machines on
different networks is still unvalidated**.

**Deuda:** alinear esta rama con `DevDAO` en el contrato F2 (o portar F2 aquí)
antes de publicar la release.

---

## 5. Plan de cierre propuesto / Proposed closure plan

| Orden | Acción / Action | Deuda que cierra |
|---|---|---|
| 1 | Portar el fix F2 de `DevDAO` a `DevOpenCodeIA` (o mergear `DevDAO` limitado al mundo y a `Red.gd`/`Sonda.gd`/`ChunkManager.gd`) | D-04, D-24 bis |
| 2 | Añadir `ConfigRed.cs` al snapshot `Desarrollo/RedP2P` y a su `.csproj` | D-01, D-20 |
| 3 | Relajar `.dev/global.json` (`rollForward: latestMajor`) o instalar el SDK 8.0.400 | D-02 |
| 4 | Unificar el número: que `VERSION.json` porte también el patch (`2.9.12.3`) y eliminar la excepción D-C | D-22 |
| 5 | Purgar `runtime\*.nuevo-*` en `RuntimeCleaner` | D-25 |
| 6 | Eliminar `RegistrarSalida` y `logLock` de `ServidorBlockchainOficial` | D-21 |
| 7 | Retirar el worktree y la junction; versionar `exportar_pck_en.ps1` como flujo canónico | D-23, D-24 |
| 8 | Documentar la política de commits (desactivar el commit automático o exigir mensajes con formato Conventional Commits) | D-19 |
| 9 | Reconciliar `MTBGT` y `.dev/rebuild287/Godot` en un único árbol fuente del mundo | D-03 |
| 10 | Planificar la convergencia de ramas (245/66) con integration tests por Areas | D-05 |

---

## 6. Verificaciones del cierre / Closure verifications

| Comprobación / Check | Resultado |
|---|---|
| `dotnet build Visor3D.csproj -c Release` | 0 errores |
| `dotnet build VisorLinux.csproj` | 0 errores |
| `dotnet test Visor3DTests.csproj` | **127/127** |
| `--seguridad-selftest` | **25/25** |
| `--webnodo-selftest` | 22 líneas, **0 fallos** |
| `--chat` / `--red` / `--cuenta` / `--update` | 0 fallos |
| `gestor.bat pytest` | **20 passed** |
| `gestor.bat validar-frontera` | aislamiento íntegro |
| `version_unica.py --comprobar` | OK: 3 csproj heredan el número y el PCK está anclado |
| Arranque real del visor | DAO, ciudadanía, vecinos, carrusel, Blockchain 8545 (21 blk), LucIA 8765, WebNodo Online |
| Persistencia de la blockchain | sigue respondiendo tras cerrarse quien la lanzó |

---

*Fin del documento / End of document.*
