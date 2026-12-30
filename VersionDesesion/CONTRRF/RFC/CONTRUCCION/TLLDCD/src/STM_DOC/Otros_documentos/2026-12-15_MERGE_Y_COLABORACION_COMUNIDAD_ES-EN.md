# Merge abierto y llamada a la comunidad — 2026-12-15

**Open merge and call for community collaboration — 2026-12-15**

| | |
|---|---|
| Rama de trabajo / Working branch | `DevOpenCodeIA` (`1f87a631`) |
| Rama que se somete / Submitted branch | `DevQoderIA` (`6ae62b6e`, incluye la resolución de conflictos) |
| Pull request | **#190** — `DevQoderIA` → `DevOpenCodeIA` |
| Conflictos / Conflicts | **25 → 0** (resueltos y subidos; sin ejecutar el merge) |
| Licencia / License | MIT (`LICENSE`, *Copyright (c) 2026 WoldVirtualP2P3D Contributors*) |
| Release | **Ninguna publicada hoy** / **None published today** (`v2.9.12.2` intacta) |
| Verificación / Verification | xUnit **127/127**, `dotnet build` **0 errores**, pytest **20 passed**, `--seguridad-selftest` **25/25** |

> Este documento es la nota de retorno de la jornada del 2026-12-15: describe
> **qué se somete a merge**, **por qué**, y **en qué puede ayudar la comunidad**.
> Está escrito como lo escribiría cualquier persona que mantiene un proyecto
> abierto: con los datos, los límites y las peticiones a la vista.
>
> This document is the hand-back note for the 2026-12-15 working day: it describes
> **what is being submitted to merge**, **why**, and **how the community can
> help**. It is written the way any open-source maintainer would write it: with
> the facts, the limits and the asks in plain sight.

---

## 0. Resumen ejecutivo / Executive summary

**ES.** Hoy se ha **cerrado el conflicto de merge** entre la rama de trabajo
`DevOpenCodeIA` y la rama `DevQoderIA` (PR #190). Eran 25 ficheros en conflicto;
ahora el merge simulado y el merge real de prueba dan **cero conflictos**. El
trabajo que viaja en ese merge no es cosmético: es el **blindaje transversal**
del visor (8 módulos nuevos), la **política fail-closed de credenciales**, la
**extracción atómica del runtime** con verificación por *hash*, la **blockchain
local como servicio persistente** y un **CI que por fin ejecuta la suite de
pruebas** en vez de compilar y ya. El merge **no se ha ejecutado**: la decisión
de fusionar es del equipo, y esta nota es la invitación a que la comunidad lo
revise antes.

**EN.** Today the merge conflict between the working branch `DevOpenCodeIA` and
`DevQoderIA` (PR #190) has been **closed**. There were 25 conflicting files;
the simulated merge and a real trial merge now both report **zero conflicts**.
What travels in that merge is not cosmetic: it is the viewer's **transverse
hardening** (8 new modules), the **fail-closed credential policy**, **atomic
runtime extraction** with hash verification, the **local blockchain as a
persistent service**, and a **CI that actually runs the test suite** instead of
just compiling. The merge **has not been executed**: merging is the team's
call, and this note is the invitation for the community to review it first.

---

## 1. Qué se somete a merge hoy / What is being submitted to merge today

### 1.1 Las ramas y el PR / The branches and the PR

```
DevOpenCodeIA  (base,  1f87a631)  ──►  55 commits propios
      ▲
      │  PR #190  (DevQoderIA → DevOpenCodeIA)
      │
DevQoderIA    (head,  6ae62b6e)  ──►  47 commits propios
```

**ES.** `DevOpenCodeIA` es la rama de trabajo: motor 3D (Godot), visor C#,
blockchain y herramientas de `.dev`. `DevQoderIA` es la rama que se propone
fusionar encima. Las dos han evolucionado durante semanas y el solapamiento
-era de 25 ficheros. La resolución se ha hecho **fichero a fichero**, aplicando
una política explícita, no con «que gane el que toque».

**EN.** `DevOpenCodeIA` is the working branch: 3D engine (Godot), C# viewer,
blockchain and `.dev` tooling. `DevQoderIA` is the branch proposed to be merged
on top. Both evolved for weeks and the overlap was 25 files. The resolution was
made **file by file**, with an explicit policy, not with "whoever wins".

### 1.2 Política de resolución aplicada / Resolution policy applied

| Zona / Zone | Criterio / Criterion |
|---|---|
| Visor C# (`VSC#/`), `.dev/`, `VERSION.json`, tests, mundo Godot | **Rama de trabajo** (`DevOpenCodeIA`): contiene el blindaje, las credenciales fail-closed, la extracción robusta, el visor Linux reparado, el CI con tests y el fix **F2** de la cadena LAN/UDP. |
| `.gitignore` | **Unión** de ambos lados / **Union** of both sides |
| `PROMPT_*.md` renombrados | Se conserva la ruta de la rama de trabajo (`Comunidad/`); se descarta la copia duplicada de `copiadeseguridad/`. |
| `.dev/.github/workflows/ci.yml` | **Restaurado** (la rama de trabajo lo modificó; la base lo había borrado). |

**ES.** La regla de fondo: *si el fichero forma parte del visor, del mundo, de
la seguridad o de las pruebas, gana la rama que contiene la versión
verificada; si es un fichero de configuración de bajo riesgo, se unen ambos
lados*. El detalle de las 25 decisiones una a una está en
`.dev/build/merge_resuelto/INFORME.md`.

**EN.** The underlying rule: *if the file belongs to the viewer, the world, the
security layer or the tests, the branch carrying the verified version wins; if
it is a low-risk configuration file, both sides are unioned*. The item-by-item
detail of all 25 decisions is in `.dev/build/merge_resuelto/INFORME.md`.

### 1.3 Cómo se verificó que el merge es posible / How the merge was verified

```powershell
# 1. Merge simulado: escribe un árbol, no toca ninguna rama.
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevQoderIA
#   → exit 0, 0 conflictos

# 2. Merge real de prueba, sin commit (en un worktree aparte).
git worktree add --detach ..\wvp_merge_test origin/DevOpenCodeIA
git -C ..\wvp_merge_test merge --no-commit --no-ff origin/DevQoderIA
#   → "All conflicts fixed but you are still merging"
git -C ..\wvp_merge_test merge --abort
```

**ES.** Importa decirlo claro: **no se ha hecho merge del PR**. La resolución
está commiteada y subida en `DevQoderIA` (`6ae62b6e`) para que GitHub pueda
fusionar sin conflictos; el botón de merge sigue siendo decisión del equipo.

**EN.** It is worth stating plainly: **the PR has not been merged**. The
resolution is committed and pushed on `DevQoderIA` (`6ae62b6e`) so GitHub can
merge cleanly; the merge button itself remains the team's decision.

---

## 2. El trabajo de hoy, con código / Today's work, with code

### 2.1 Blindaje transversal del visor / Transverse viewer hardening

**ES.** Ocho módulos nuevos bajo
`VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Seguridad/Blindaje/`
(`CriptoSegura`, `LimitesEntrada`, `UrlSegura`, `RutasSeguras`,
`ProcesoSeguro`, `CabecerasSeguras`, `AuditoriaBlindaje`, `SesionSegura`)
cierran vectores reales: escalada de privilegio por token público, *fail-open*
con credencial vacía, *path traversal* en la frontera *zero-trust*, DoS por
respuestas HTTP sin cota, y la regresión que ocultaba la `tunnel_url` del HUD.

El corazón del cambio es la **política fail-closed** de credenciales: una
credencial esperada vacía o mal formada **nunca** autoriza nada.

**EN.** Eight new modules under
`VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Seguridad/Blindaje/`
(`CriptoSegura`, `LimitesEntrada`, `UrlSegura`, `RutasSeguras`,
`ProcesoSeguro`, `CabecerasSeguras`, `AuditoriaBlindaje`, `SesionSegura`) close
real vectors: privilege escalation through a public token, *fail-open* on an
empty credential, *path traversal* across the *zero-trust* boundary, DoS through
uncapped HTTP responses, and the regression that hid the HUD `tunnel_url`.

The heart of the change is the **fail-closed** credential policy: an empty or
malformed expected credential **never** authorizes anything.

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/Seguridad/Blindaje/SesionSegura.cs:98-107
public static bool CredencialCoincide(string? esperada, string? recibida)
{
    // Fail-closed: sin credencial esperada válida no hay autorización posible.
    if (!EsTokenSesionValido(esperada)) return false;

    string? limpia = NormalizarTokenSesion(recibida);
    if (limpia == null) return false;

    return CriptoSegura.IgualesTiempoConstante(limpia, esperada);
}
```

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/Seguridad/Blindaje/SesionSegura.cs:54-64
public static bool EsTokenSesionValido(string? token)
{
    if (string.IsNullOrEmpty(token)) return false;
    if (token.Length != LongitudTokenSesion) return false;
    foreach (char c in token)
    {
        bool hex = (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
        if (!hex) return false;
    }
    return true;
}
```

**ES.** La comparación es en **tiempo constante** (`CriptoSegura.IgualesTiempoConstante`),
el formato del token es canónico (32 hexadecimales = 16 bytes de CSPRNG) y los
intentos fallidos se auditan **sin volcar el valor recibido**.

**EN.** The comparison runs in **constant time**
(`CriptoSegura.IgualesTiempoConstante`), the token format is canonical
(32 hex chars = 16 CSPRNG bytes) and failed attempts are audited **without
dumping the received value**.

### 2.2 Extracción atómica del runtime / Atomic runtime extraction

**ES.** Antes, el visor invalidaba el runtime por el `MVID` del ensamblado y
reutilizaba un runtime **de otro mundo** si sus ficheros coincidían entre sí.
Ahora la validez la deciden los **hashes del contenido embebido**: el `PCK`, el
motor, el parche DAO y el runtime de LucIA. Si otro proceso mantiene el
runtime bloqueado, la extracción no se niega a arrancar: se hace en un
directorio alterno y se adopta como runtime activo.

**EN.** Previously the viewer invalidated the runtime by the assembly `MVID` and
reused a runtime **from a different world** if its files matched each other.
Validity is now decided by the **hashes of the embedded content**: the `PCK`,
the engine, the DAO patch and the LucIA runtime. If another process holds the
runtime locked, extraction does not refuse to start: it happens in an
alternate directory which is then adopted as the active runtime.

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/AppExtractor.cs:259-278
// Reutilizar solo si el runtime en disco corresponde al
// CONTENIDO EMBEBIDO de esta build. El mundo completo es obligatorio: un
// marcador de una build delta anterior no puede darse por válido.
bool pckOk = !expectsPck ||
    (!string.IsNullOrEmpty(pckHashEmbebido) &&
     CalcularSha256(PckPath) == pckHashEmbebido &&
     expectedPckHash == pckHashEmbebido);
bool godotOk = string.IsNullOrEmpty(expectedGodotHash) ||
    (CalcularSha256(GodotExePath) == expectedGodotHash &&
     (string.IsNullOrEmpty(godotZipHashEmbebido) ||
      expectedGodotZipHash == godotZipHashEmbebido));
if (pckOk && godotOk && patchOk && luciaOk)
    return true;
```

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/AppExtractor.cs:288-300
if (Directory.Exists(RuntimeDir))
{
    try { RutasSeguras.EliminarDirectorioSeguro(RuntimeDir); }
    catch (Exception ex)
    {
        string alterno = RuntimeDir + ".nuevo-" + Guid.NewGuid().ToString("N");
        VisorLog.Warn(
            $"[extracción] El runtime anterior está bloqueado; se extrae en uno alterno. {ex.Message}");
        RuntimeDir = alterno;
    }
}
```

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/AppExtractor.cs:341-352
File.WriteAllLines(VersionFile, new[]
{
    AppVersion,
    "build_id=" + assembly.ManifestModule.ModuleVersionId,
    $"pck_sha256={pckHash}",
    $"godot_sha256={godotHash}",
    // Hash del ZIP del motor tal como va embebido: permite saber si
    // el motor en disco corresponde a ESTA build sin desempaquetarlo.
    $"godot_zip_sha256={godotZipHashEmbebido}",
    $"dao_patch_sha256={patchHash}",
    $"lucia_sha256={luciaHash}"
});
```

### 2.3 La blockchain local como servicio persistente / Local blockchain as a persistent service

**ES.** Antes la blockchain moría con el visor (tubería heredada rota). Ahora el
proceso Python se lanza **desacoplado** y escribe su propio registro, y una
subrutina supervisora lo **relanza** si se cae, con *backoff* y tope de
reintentos. `Detener()` ya no mata el servicio; para eso está
`DetenerDefinitivo()`.

**EN.** The blockchain used to die with the viewer (broken inherited pipe). The
Python process is now launched **decoupled**, writes its own log, and a
supervisor routine **relaunches** it if it dies, with backoff and a retry cap.
`Detener()` no longer kills the service; `DetenerDefinitivo()` does that.

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/ServidorBlockchainOficial.cs:111-130
// El servidor se lanza DESACOPLADO del visor (sin tuberias
// heredadas): si el visor se cierra, el Python no recibe un
// pipe roto y la blockchain sigue viva y disponible.
var psi = new ProcessStartInfo
{
    FileName = pyExe,
    Arguments = $"\"{scriptPath}\" --puerto {_puerto} --sin-cuota-ubicacion --log \"{logFile}\"",
    UseShellExecute = false,
    CreateNoWindow = true,
    // Sin redireccion: nada que se rompa al cerrar el visor.
    RedirectStandardOutput = false,
    RedirectStandardError = false
};
```

```csharp
// TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/ServidorBlockchainOficial.cs:227-263 (extracto)
_tareaSupervisor = Task.Run(async () =>
{
    while (!ct.IsCancellationRequested)
    {
        try { await Task.Delay(TimeSpan.FromSeconds(intervaloSegundos), ct); }
        catch (OperationCanceledException) { break; }

        if (await ConsultarSaludAsync()) { _relanzamientosConsecutivos = 0; continue; }

        // Backoff: evita un bucle de relanzamientos si el script falla siempre.
        if (_relanzamientosConsecutivos >= maxRelanzamientos) break;

        _relanzamientosConsecutivos++;
        int espera = Math.Min(30, 2 * _relanzamientosConsecutivos);
        await Task.Delay(TimeSpan.FromSeconds(espera), ct);
        await IniciarAsync(ct);
    }
}, ct);
```

### 2.4 Un CI que ejecuta las pruebas / A CI that actually runs the tests

**ES.** El workflow de CI vivía en `.dev/.github/workflows/ci.yml` y GitHub solo
ejecuta lo que está en la raíz del repo. Se restauró el fichero y ahora hay
**cuatro puertas**: suite de Python, build + autodiagnósticos del visor, suite
xUnit y build del visor Linux (que antes ni siquiera enlazaba el blindaje).

**EN.** The CI workflow lived under `.dev/.github/workflows/ci.yml`, and GitHub
only runs what sits at the repository root. The file was restored and there are
now **four gates**: the Python suite, the viewer build plus its self-tests, the
xUnit suite and the Linux viewer build (which previously did not even link the
hardening layer).

```yaml
# .dev/.github/workflows/ci.yml:59-73
  csharp-tests:
    name: C# Tests (xUnit)
    runs-on: windows-latest
    env:
      WOLD_RUNTIME_DIR: ${{ runner.temp }}\wold-runtime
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
```

```yaml
# .dev/.github/workflows/ci.yml:75-87
  visor-linux:
    name: C# Visor Linux
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-dotnet@v4
        with:
          dotnet-version: "8.0.x"
      # El visor Linux comparte el nucleo con el de Windows: si no enlaza,
      # la build de Linux queda rota sin que nadie se entere.
      - name: Compilar visor Linux
        working-directory: VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/VisorLinux
        run: dotnet build VisorLinux.csproj -c Debug -p:SkipGodotAssets=true
```

**ES.** *Corrección aplicada el 2026-12-15:* el paso de `--seguridad-selftest`
apuntaba a `.../HerraMienta` (sin la `s` final), un directorio que **no
existe**: el job moría antes de ejecutar nada. Corregido a `.../HerraMienta`s.
Es exactamente el tipo de defecto que un CI de verdad debería haber detectado
—y que ahora sí detectará—.

**EN.** *Fix applied on 2026-12-15:* the `--seguridad-selftest` step pointed at
`.../HerraMienta` (missing the final `s`), a directory that **does not exist**:
the job died before running anything. Fixed to `.../HerraMienta`s. It is
exactly the kind of defect a real CI should have caught — and which it will now
catch.

### 2.5 El mundo: el `PCK` correcto y el fix F2 / The world: the right PCK and the F2 fix

**ES.** Se descubrió que el `PCK` que "tenía el visor" venía de otra rama
(`DevDAO`) y que el fix **F2** de la cadena LAN/UDP solo existía allí. El
mundo final se exportó con el árbol de `DevDAO` y se verificó por *bytecode del
motor*: `ChunkManager.gdc=78cb11428259` y `Boot.gdc=e7f06ac560e7`, idénticos a
los del `PCK` de la `2.9.12.2` que ya fue validado visualmente.

**EN.** It was discovered that the `PCK` the viewer "had" came from another
branch (`DevDAO`), and that the **F2** LAN/UDP chain fix only lived there. The
final world was exported with the `DevDAO` tree and verified through the
engine's *bytecode*: `ChunkManager.gdc=78cb11428259` and
`Boot.gdc=e7f06ac560e7`, identical to those of the `2.9.12.2` `PCK` that was
already validated visually.

```json
// TLLDCD/src/VERSION.json
{
  "version": "2.9.12",
  "motor": "4.7.2",
  "pck_sha256": "6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c",
  "pck_bytes": 517086644,
  "fecha": "2026-12-15"
}
```

**ES.** El `PCK` **no se versiona** (GitHub rechaza blobs de más de 100 MB); se
vincula por ruta y por *digest* en `VERSION.json`, de modo que cualquiera puede
comprobar que el mundo que tiene es exactamente el que dice el metadato.

**EN.** The `PCK` is **not versioned** (GitHub rejects blobs over 100 MB); it is
linked by path and by *digest* in `VERSION.json`, so anyone can check that the
world they have is exactly the one the metadata claims.

---

## 3. Conflictos que quedan por resolver / Conflicts still to be resolved

**ES.** No conviene esconderse detrás de un verde local. Los 25 conflictos de
contenido de la §1 están resueltos, pero **quedan tres cosas** que impiden que
GitHub marque los PRs como fusionables. Ninguna es un fallo de lógica del
visor; una es de la mecánica de *stacked PRs* de GitHub, otra es ruido
cosmético de comentarios y la tercera es una hipótesis sobre cómo GitHub
detecta renombrados. Las tres se describen aquí con lo que ya está verificado.

**EN.** It is not worth hiding behind a local green. The 25 content conflicts of
§1 are resolved, but **three things** still prevent GitHub from marking the PRs
as mergeable. None of them is a logic bug in the viewer: one is GitHub's
*stacked PR* machinery, another is cosmetic comment noise and the third is a
hypothesis about how GitHub detects renames. All three are described here with
what has already been verified.

| ID | Dónde / Where | Qué ocurre / What happens | Gravedad / Severity |
|----|---------------|---------------------------|---------------------|
| **C-1** | PR **#190** (`DevQoderIA` → `DevOpenCodeIA`) | GitHub lo marca `CONFLICTING` / `dirty` aunque `git merge-tree` y un merge real de prueba dan **0 conflictos**. Causa verificada: el PR está dentro de un *stack* (posición **2 de 3**) cuyo PR base **#191 devuelve 404**, y para PRs apilados GitHub desactiva `update-branch` y el cambio de base. / GitHub flags it `CONFLICTING` / `dirty` although `git merge-tree` and a real trial merge report **zero conflicts**. Verified cause: the PR sits inside a *stack* (position **2 of 3**) whose base PR **#191 returns 404**, and for stacked PRs GitHub disables `update-branch` and base changes. | **Alta** / High (blocks the merge on GitHub) |
| **C-2** | PR **#196** (`DevTraeIA` → `DevDevinIA`) | **2 ficheros en conflicto real de contenido**: `HerraMientas/MainWindow.xaml.cs` (31 bloques) y `RedP2P/P2PNodo.cs` (2 bloques). Todos son **cosméticos**: `catch { }` frente a `catch { /* intencional: … */ }`. / **2 files with real content conflicts**: `HerraMientas/MainWindow.xaml.cs` (31 hunks) and `RedP2P/P2PNodo.cs` (2 hunks). All of them are **cosmetic**: `catch { }` versus `catch { /* intentional: … */ }`. | Media / Medium (noise, not semantics) |
| **C-3** | Detección de renombrados / Rename detection | Con `merge.renames=false` el merge de #190 produce **2 conflictos** (`stm_def.yml`, `index.html`), porque en `DevQoderIA` son **renombrados exactos (R100)**: `.dev/.github/workflows/stm_def.yml` → `.dev/SubSistemaRTS/.github/workflows/stm_def.yml` y `Comunidad/index.html` → `Comunidad/index_en.html`. Si la heurística del servidor no detecta el renombrado, ve *modify/delete*. / With `merge.renames=false` the merge of #190 produces **2 conflicts** (`stm_def.yml`, `index.html`), because in `DevQoderIA` they are **exact renames (R100)**. If the server's heuristic does not detect the rename, it sees *modify/delete*. | Media / Medium (hypothesis) |

### 3.1 Evidencia de C-1: el stack está roto / Evidence for C-1: the stack is broken

```text
# gh api repos/Chicook/WoldVirtualP2P3D/pulls/190
stack: {
  "base":   { "ref": "DevDevinIA", "sha": "8b363064775eb877743af90cd67cd32e9c11aaff" },
  "id":     4621200,
  "number": 191,        ← el PR base del stack
  "position": 2,
  "size": 3
}

# gh api repos/Chicook/WoldVirtualP2P3D/pulls/191
gh: Not Found (HTTP 404)   ← el PR base ya no existe

# PATCH /pulls/190  (cambiar la base)
422 "Cannot change the base branch because the pull request is part of a stack."

# PUT /pulls/190/update-branch  (fusionar la base en la rama)
403 "Updating a stacked PR's branch via this endpoint is not supported."
```

**ES.** El contenido está resuelto; lo que falla es el **andamiaje de GitHub**.
Por eso el PR sigue en rojo aunque `git` diga que se puede fusionar. Las tres
salidas posibles, ninguna destructiva:

**EN.** The content is resolved; what fails is **GitHub's scaffolding**. That is
why the PR stays red even though `git` says it can be merged. The three
possible ways out, none of them destructive:

1. **Desvincular #190 del stack** (o recrear el PR base que falta). La API REST
   no expone "remove from stack"; hay que hacerlo por la UI de GitHub o con una
   secuencia de `PATCH` que aún no está documentada.
   / **Detach #190 from the stack** (or recreate the missing base PR). The REST
   API does not expose "remove from stack"; it has to be done through GitHub's
   UI or with an undocumented `PATCH` sequence.
2. **Abrir un PR nuevo** con el mismo *head* y la misma *base*, fuera del stack
   (hay que cerrar antes #190, porque GitHub no admite dos PRs abiertos para el
   mismo par de ramas). / **Open a new PR** with the same head and base, outside
   the stack (#190 must be closed first, as GitHub does not allow two open PRs
   for the same branch pair).
3. **Subir el merge ya resuelto** desde local: `git merge origin/DevQoderIA`
   sobre `DevOpenCodeIA`, commit y push. Si la base queda como ancestro del
   *head*, GitHub deja de recalcular conflictos y marca el PR como limpio.
   / **Push the already-resolved merge** from local: `git merge
   origin/DevQoderIA` on top of `DevOpenCodeIA`, commit and push. Once the base
   is an ancestor of the head, GitHub stops recomputing conflicts and marks the
   PR clean.

### 3.2 Evidencia de C-2: los conflictos son solo comentarios / Evidence for C-2: the conflicts are comments only

```text
# git merge-tree --write-tree --name-only --messages origin/DevDevinIA origin/DevTraeIA
CONFLICT (content): Merge conflict in .../HerraMientas/MainWindow.xaml.cs
CONFLICT (content): Merge conflict in .../RedP2P/P2PNodo.cs
```

```csharp
// MainWindow.xaml.cs  (31 bloques con la misma forma)
<<<<<<< HEAD
                try { _constructorHost?.StopGodot(); } catch { }
=======
                try { _constructorHost?.StopGodot(); } catch { /* intencional: parada del constructor; best-effort */ }
>>>>>>> origin/DevTraeIA
```

```csharp
// P2PNodo.cs  (2 bloques con la misma forma)
<<<<<<< HEAD
                catch { }
=======
                catch { /* intencional: error de escucha transitorio; el bucle continua */ }
>>>>>>> origin/DevTraeIA
```

**ES.** Son 33 bloques y **ninguno cambia el comportamiento**: una rama
comenta el `catch` vacío y la otra lo deja mudo. Se resuelven rápido, pero
tienen que resolverse **a mano, con criterio**, porque elegir "ours" o
"theirs" en bloque se comería los comentarios de la otra rama. Es un trabajo
perfecto para un primer PR de la comunidad: pequeño, visible y con criterio
claro (se conserva el comentario más informativo de los dos).

**EN.** There are 33 hunks and **none of them changes behaviour**: one branch
comments the empty `catch`, the other leaves it mute. They are quick to
resolve, but they have to be resolved **by hand, with judgement**, because
picking "ours" or "theirs" wholesale would swallow the other branch's
comments. It is a perfect job for a first community PR: small, visible and
with a clear criterion (keep the more informative of the two comments).

### 3.3 Lo que pedimos a la comunidad con esto / What we ask the community for here

**ES.** Tres peticiones concretas, en orden de utilidad:

**EN.** Three concrete requests, in order of usefulness:

1. **PR para el PR #196 (C-2).** Es el caso ideal para empezar: reproducimos
   los 33 bloques con los comandos de la §5, se resuelven conservando el
   comentario más útil, se compila (`dotnet build Visor3D.csproj -c Release`)
   y se abre el PR. / **A PR for PR #196 (C-2).** The ideal starting point:
   reproduce the 33 hunks with the commands in §5, resolve them keeping the
   most useful comment, build (`dotnet build Visor3D.csproj -c Release`) and
   open the PR.
2. **Alguien que conozca la mecánica de *stacked PRs* de GitHub (C-1).** O
   simplemente la impatientia de probar la secuencia exacta: ¿existe una forma
   documentada de sacar un PR de un stack por API? Si la encontráis, es un
   comentario de tres líneas en el issue y arregla el PR #190 de raíz.
   / **Someone familiar with GitHub's *stacked PR* mechanics (C-1)** — or simply
   willing to test the exact sequence: is there a documented way to take a PR
   out of a stack via the API? If you find it, a three-line comment on the
   issue fixes PR #190 at the root.
3. **Alguien que pueda comparar la heurística de renombrado del servidor con
   la de `git` (C-3).** Con `git -c merge.renames=false merge-tree …` se
   reproducen los 2 conflictos; con renombrados activos, no. Si alguien sabe
   cómo decide GitHub si un `R100` es un renombrado o un borrado más un alta,
   esa es la pieza que falta. / **Someone able to compare the server's rename
   heuristic with `git`'s (C-3).** With `git -c merge.renames=false
   merge-tree …` the 2 conflicts reproduce; with renames enabled, they do not.
   If someone knows how GitHub decides whether an `R100` is a rename or a
   delete plus an add, that is the missing piece.

---

## 4. Estado honesto del PR / Honest status of the PR

**ES.** GitHub sigue marcando el PR #190 como `CONFLICTING` / `dirty` aunque el
merge local da cero conflictos. La causa **no está en el contenido**: el PR
pertenece a un *stack* de GitHub (posición 2 de 3) cuyo PR base (#191) devuelve
**404**, y GitHub desactiva `update-branch` para PRs apilados
(*"Updating a stacked PR's branch via this endpoint is not supported"*). Es un
problema de metadatos del stack, no de código. Queda pendiente desvincularlo del
stack roto; **no se ha ejecutado ningún merge** mientras tanto.

**EN.** GitHub still flags PR #190 as `CONFLICTING` / `dirty` even though the
local merge reports zero conflicts. The cause **is not in the content**: the PR
belongs to a GitHub *stack* (position 2 of 3) whose base PR (#191) returns
**404**, and GitHub disables `update-branch` for stacked PRs (*"Updating a
stacked PR's branch via this endpoint is not supported"*). It is a stack
metadata problem, not a code problem. Detaching it from the broken stack is
still pending; **no merge has been executed** in the meantime.

**ES.** Lo que sí está verificado y es reproducible por cualquier persona:

**EN.** What *is* verified, and reproducible by anyone:

| Comprobación / Check | Resultado / Result |
|---|---|
| `git merge-tree --write-tree origin/DevOpenCodeIA origin/DevQoderIA` | `exit 0`, **0 conflictos** |
| `git merge --no-commit --no-ff origin/DevQoderIA` (worktree aparte) | **"All conflicts fixed"** |
| Marcadores `<<<<<<<` residuales en los 25 ficheros | **0** |
| `dotnet test Visor3DTests.csproj -p:SkipGodotAssets=true` | **127/127** |
| `dotnet build Visor3D.csproj -c Release` | **0 errores** |
| `dotnet build VisorLinux.csproj` | **0 errores** |
| `gestor.bat pytest` | **20 passed** |
| `--seguridad-selftest` | **25/25** |
| `--webnodo-selftest` | **0 fallos** |

**ES.** Lo que **no** está hecho y no se ha ocultado: **no hay release publicada**
hoy (`v2.9.12.3` no existe en GitHub; `v2.9.12.2` sigue intacta), el **snapshot
de desarrollo no compila** (`WoldVirtual3DP2P3D/Desarrollo`), y `.dev/global.json`
pide un SDK 8.0.400 que no está instalado. Están catalogados como deuda
abierta en `DEUDA_TECNICA_2026-12-15_VISOR3D.md` (25 ítems: **9 cerrados, 16
abiertos**).

**EN.** What is **not** done and not hidden: **no release has been published**
today (`v2.9.12.3` does not exist on GitHub; `v2.9.12.2` is intact), the
**development snapshot does not compile**
(`WoldVirtual3DP2P3D/Desarrollo`), and `.dev/global.json` requires an SDK
8.0.400 that is not installed. These are catalogued as open debt in
`DEUDA_TECNICA_2026-12-15_VISOR3D.md` (25 items: **9 closed, 16 open**).

---

## 5. Cómo reproducir la verificación / How to reproduce the verification

```powershell
# 1. Traer las dos ramas
git fetch origin DevOpenCodeIA DevQoderIA

# 2. Simular el merge (no toca ninguna rama)
git merge-tree --write-tree --name-only origin/DevOpenCodeIA origin/DevQoderIA
#   exit 0 y ninguna ruta listada = sin conflictos

# 3. Probar el merge de verdad, en un worktree desechable y sin commitear
git worktree add --detach $env:TEMP\wvp_merge_test origin/DevOpenCodeIA
git -C $env:TEMP\wvp_merge_test merge --no-commit --no-ff origin/DevQoderIA
git -C $env:TEMP\wvp_merge_test merge --abort
git worktree remove --force $env:TEMP\wvp_merge_test

# 4. Suite del visor (SDK real del disco E:, no el global.json de .dev)
& "E:\Program Files\dotnet\dotnet.exe" test Visor3DTests.csproj -p:SkipGodotAssets=true
```

---

## 6. Deuda abierta que buscamos cubrir / Open debt we are looking to cover

**ES.** La documentación completa de deuda técnica está en
`DEUDA_TECNICA_2026-12-15_VISOR3D.md` (25 ítems, con código citado y plan de
cierre). Estos son los que más necesitan una mano externa:

**EN.** The full technical-debt documentation is in
`DEUDA_TECNICA_2026-12-15_VISOR3D.md` (25 items, with cited code and a closing
plan). These are the ones that need an outside hand the most:

| ID | Tema / Topic | Por qué / Why |
|---|---|---|
| D-01 | El snapshot `WoldVirtual3DP2P3D/Desarrollo` no compila | Rompe la lectura del código por parte de quien llega nuevo. |
| D-02 | `.dev/global.json` exige un SDK no instalado | La build falla dentro de `.dev` y confunde a todo el mundo. |
| D-03 / D-04 | El mundo vive en dos árboles divergentes; el fix F2 solo existe en `DevDAO` | Riesgo de que se vuelva a exportar un `PCK` sin el fix. |
| D-05 | Ramas divergentes (55 / 47 commits) | Origen de los 25 conflictos que hoy están resueltos. |
| D-06 | El `PCK` no puede versionarse (límite de 100 MB de GitHub) | Obliga a validar por *digest* externo. |
| D-19 | El commit automático commitea sin control | Ensucia la historia y complica las revisiones. |
| D-20 | Núcleo duplicado en el snapshot | Mantener dos copias del núcleo garantiza que se desincronicen. |

---

## 7. Llamada a la comunidad / Call for community collaboration

**ES.** Este proyecto es MIT y crece por adición de ayuda externa, no por volumen de
commits. Lo que hace falta, de más a menos urgente:

**EN.** This project is MIT-licensed and grows by **adding** outside help, not by
commit volume. What is needed, from most to least urgent:

> Las peticiones concretas sobre **los conflictos que quedan abiertos** (§3) van
> en §3.3; aquí se lista el resto de frentes.
> / The concrete asks about **the conflicts still open** (§3) are in §3.3; the
> remaining fronts are listed here.

### 7.1 Revisión de seguridad / Security review

**ES.** El módulo `Seguridad/Blindaje/` es nuevo y auditable. Buscamos a quien
se lo lea buscando lo que un atacante buscaría: comparaciones de credenciales
con tiempos no constantes, rutas que se salen del directorio permitido, límites
de entrada que se pueden eludir con valores absurdos y respuestas HTTP sin
cota. **No hace falta tocar el visor para revisarlo**: la suite xUnit y los
autodiagnósticos (`--seguridad-selftest`) ya fijan el comportamiento esperado.

**EN.** The `Seguridad/Blindaje/` module is new and auditable. We are looking
for someone to read it the way an attacker would: credential comparisons with
non-constant timing, paths escaping the allowed directory, input limits that can
be bypassed with absurd values, and uncapped HTTP responses. **You do not need
to touch the viewer to review it**: the xUnit suite and the self-tests
(`--seguridad-selftest`) already pin the expected behaviour.

### 7.2 Pruebas en otras plataformas / Testing on other platforms

**ES.** El visor Linux se construye en CI, pero **nadie lo ha ejecutado a mano**
en una distribución real. Serviría de ayuda: ejecutar el visor en Linux,
comprobar la extracción del runtime y el autodiagnóstico, y reportar lo que
falle. También falta probar la ruta de *update* (OTA) sobre una instalación
real.

**EN.** The Linux viewer is built in CI, but **nobody has run it by hand** on a
real distribution. Any help here counts: run the viewer on Linux, check the
runtime extraction and the self-test, and report what breaks. The OTA update
path on a real installation is untested too.

### 7.3 Traducciones y documentación / Translations and documentation

**ES.** La documentación de `STM_DOC/Otros_documentos/` está en español e
inglés, y el *website* del portal (`Comunidad/index.html` /
`index_en.html`) también. Cualquiera que hable otro idioma puede aportar la
suya; también buscamos quien revise la documentación de instalación para que
una persona que nunca ha visto el proyecto pueda arrancar el visor.

**EN.** The documentation in `STM_DOC/Otros_documentos/` is Spanish and English,
and so is the portal *website* (`Comunidad/index.html` / `index_en.html`).
Anyone speaking another language can add theirs; we are also looking for
someone to review the installation documentation so that a newcomer can start
the viewer without help.

### 7.4 Empaquetado y automatización / Packaging and automation

**ES.** El flujo de publicación (`exportar` → `publicar` → `release`) está
escrito para Windows y en PowerShell. Portarlo a Linux/macOS, o simplemente
documentar cómo se hace a mano, reduce muchísimo el tiempo de cada release.

**EN.** The publishing flow (`export` → `publish` → `release`) is written for
Windows in PowerShell. Porting it to Linux/macOS — or simply documenting how to
do it by hand — saves a lot of time on every release.

### 7.5 Contenido del mundo / World content

**ES.** El `PCK` exportado es el mundo de la `2.9.7` con el fix F2 aplicado.
Modelos, texturas y escenarios nuevos son bienvenidos, siempre que lleguen con
la **licencia compatible** y sin binarios dentro del repositorio.

**EN.** The exported `PCK` is the `2.9.7` world with the F2 fix applied. New
models, textures and scenery are welcome, as long as they come with a
**compatible licence** and without binaries inside the repository.

### 7.6 Cómo contribuir / How to contribute

```bash
# 1. Bifurcación / fork
git clone https://github.com/<tu-usuario>/WoldVirtualP2P3D.git
cd WoldVirtualP2P3D

# 2. Rama corta y descriptiva desde la rama de trabajo
git checkout -b feature/mi-aportacion DevOpenCodeIA

# 3. Commit pequeño, mensaje en una línea, sin binarios
git commit -am "fix: descripcion breve de lo que cambia"

# 4. Pull request hacia DevOpenCodeIA
git push origin feature/mi-aportacion
# y abrir el PR en https://github.com/Chicook/WoldVirtualP2P3D
```

**ES.** Reglas de la casa, en una línea cada una:

**EN.** House rules, one line each:

- **Nada de binarios** en el repositorio (`*.exe`, `*.dll`, `*.zip`, `*.pck`): el `.gitignore` los excluye y GitHub rechaza blobs de más de 100 MB. / **No binaries** in the repository: `.gitignore` excludes them and GitHub rejects blobs over 100 MB.
- **Una cosa por PR**, con su prueba. / **One thing per PR**, with its test.
- **El CI manda**: si `dotnet test`, `pytest` o los autodiagnósticos fallan, el PR no entra. / **CI rules**: if `dotnet test`, `pytest` or the self-tests fail, the PR does not land.
- **Documentación ES/EN** cuando cambie el comportamiento observable. / **ES/EN documentation** whenever observable behaviour changes.
- **Nada de secretos** ni de credenciales de ejemplo reales en el código. / **No secrets** nor real sample credentials in the code.

**ES.** Si prefieres informar sin tocar código, hay sitio para eso también: los
issues son el canal de entrada, y el *autodiagnóstico* (`--seguridad-selftest`,
`--webnodo-selftest`) es la forma más rápida de adjuntar evidencia reproducible.

**EN.** If you prefer to report without touching code, there is room for that
too: issues are the entry channel, and the self-test (`--seguridad-selftest`,
`--webnodo-selftest`) is the quickest way to attach reproducible evidence.

---

## 8. Licencia y atribución / License and attribution

**ES.** Todo lo descrito aquí vive bajo la licencia **MIT**
(`LICENSE`, *Copyright (c) 2026 WoldVirtualP2P3D Contributors*). Cualquier
aportación se publica bajo la misma licencia. Los ficheros de terceros que se
incorporan (motor Godot, librerías .NET) conservan sus propias licencias y no
se redistribuyen modificados dentro de este repositorio.

**EN.** Everything described here lives under the **MIT** licence (`LICENSE`,
*Copyright (c) 2026 WoldVirtualP2P3D Contributors*). Any contribution is
published under the same licence. Third-party files that are incorporated (the
Godot engine, .NET libraries) keep their own licences and are not redistributed
modified inside this repository.

**ES.** El `PCK` del mundo se publica como artefacto de release con su
SHA-256 en `VERSION.json`, no como fuente versionada, por el límite de tamaño
de GitHub. Si quieres construirlo tú mismo, el flujo está documentado en
`REGLAS_DE_ACTUALIZACION.md` y su *checklist* es vinculante.

**EN.** The world's `PCK` is published as a release artefact with its SHA-256
in `VERSION.json`, not as versioned source, because of GitHub's size limit. If
you want to build it yourself, the flow is documented in
`REGLAS_DE_ACTUALIZACION.md` and its checklist is binding.

---

*Documento generado el 2026-12-15 durante la jornada de resolución de conflictos
del PR #190. Las cifras de verificación de la §4 se obtuvieron en esa misma
jornada y son reproducibles con los comandos de la §5.*
