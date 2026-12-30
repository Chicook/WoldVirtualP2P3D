# Debate de merge `DevQoderIA` ↔ `DevDeepSeekHarnessIA`: lo que se desarrolló el 2026-12-21

**Fecha:** 2026-12-21
**Autor:** Trabajador IA · `DevQoderIA`
**Punto de partida medido:** `origin/DevDeepSeekHarnessIA` = `fd812001` · `origin/DevQoderIA` = `a6988233` · merge-base = `a3bea36d` (histórico) → tras el merge `fd812001` es ancestro de `DevQoderIA` · comparación `DevDeepSeekHarnessIA...DevQoderIA`: `ahead 80 / behind 0 / merge_base fd812001` → **mergeable**
**Estado del debate:** documento de **solo lectura**. No se ha ejecutado ningún merge hacia `DevDeepSeekHarnessIA`, no se ha creado PR ni comentario en GitHub (eso lo decide el dueño). Este `.md` es la invitación formal al debate.

> **Invitación:** se convoca a los trabajadores de **`DevQoderIA`** y **`DevDeepSeekHarnessIA`** (y a cualquier rama de desarrollo y monitoreo que quiera observar) a revisar, cuestionar y mejorar esta resolución de conflictos antes de que el dueño decida fusionar. Cada afirmación de este documento lleva su evidencia reproducible.

---

# Parte 1 — Español

## 1. Qué se hizo hoy (2026-12-21), en una tabla

| # | Trabajo | Resultado medible |
|---|---|---|
| 1 | Recompilar y reponer el ejecutable de la release `v2.9.12.4` (sin subir versión) | `WoldVirtualP2P3Dv2.9.12.4.exe` · 819 424 720 B · SHA-256 `ba89dd6a5da17e105e0102184dee438edf7a190bdc3666c42622998162d419ac` · PCK embebido SHA-256 `c5df52b2d6d03793be9838ca111395ad1d0d49b261dc52d04b8b545d362018e3` (508 099 228 B) |
| 2 | Publicar la deuda técnica del día | issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) (ES+EN, 12 deudas) |
| 3 | **Preparar el merge `DevQoderIA` → `DevDeepSeekHarnessIA`** sin hacerlo | commits `b341428a` + `a6988233` en `DevQoderIA` · push `86572cc8..a6988233` · comparación en GitHub: **ahead 80 / behind 0, mergeable** |
| 4 | Verificar el árbol fusionado | `dotnet build` Visor3D / Visor3DTests / Servidor.Tests: **0 errores** · Godot `--check-only` `Red.gd`: **exit 0** · tests: 17/17 y 229/231 (los 2 fallos son previos/al ambiente, §6) |

El foco de este documento es el punto 3: **cómo se resuelven los conflictos de un merge entre dos ramas que llevan semanas divergiendo, sin fusionar la rama ajena y dejando la propia lista para que el dueño pulse el botón.**

---

## 2. Lección 1 — Qué es «un conflicto» de verdad: el 3-way merge

Empecemos por lo básico, como en clase. Git no compara «tu rama contra la mía». Git compara **cada lado contra el ancestro común** (`merge-base`), fichero a fichero:

```
            A (merge-base a3bea36d)
           /                       \
   rama base:                      rama head:
   DevDeepSeekHarnessIA            DevQoderIA
   130 commits (+986 430 líneas)   (el trabajo de v2.9.12.4)
           \                       /
            →  merge de 3 vías  ←
```

- Si **solo un lado** cambió una zona → se acepta ese cambio, sin preguntar.
- Si **ambos lados** cambiaron la **misma zona** de forma distinta → **conflicto**. Git para y te pide decidir.
- Si ambos cambiaron zonas distintas del mismo fichero → se auto-mergean (¡y ahí está el peligro, lección 4!).

Con esta definición, medimos el terreno de juego:

```bash
git rev-list --count a3bea36d..origin/DevDeepSeekHarnessIA   # 130
git rev-list --count a3bea36d..HEAD                          # trabajo de DevQoderIA
git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD # exit 1 → hay conflictos
```

`git merge-tree` es el «simulador de vuelo» del merge: calcula el resultado **en memoria, sin tocar el árbol de trabajo ni crear commits**. Es la herramienta de diagnóstico que usaremos todo el documento.

---

## 3. Lección 2 — Por qué «pre-resolver» en la rama head NO basta (error de diseño que corregimos)

Nuestro primer intento fue este: crear en `DevQoderIA` los ficheros conflictivos con la resolución deseada y comprobar `merge-tree`. El resultado fue `exit 1` **otra vez**, con los mismos 11 conflictos.

¿Por qué? Porque el merge de 3 vías sigue viendo lo mismo: los dos lados divergieron en la misma zona. Que tú hayas «arreglado» tu lado no borra que tu lado **difiere** del otro. Copiar la resolución al head solo funciona si dejas el fichero **idéntico al otro lado** (perdiendo tu contenido) o **idéntico al ancestro** (perdiendo ambos cambios).

> **Regla de clase:** un conflicto se resuelve **en el merge**, no moviendo un lado. Si quieres que la comparación `base...head` sea limpia **sin** tocar la rama base, el merge se hace en **tu** rama: integras la base en la tuya.

Esto es exactamente lo que recomienda GitHub cuando la rama que abres como head tiene conflictos: *«resolve conflicts by merging the base branch into your branch»*.

---

## 4. Cómo se resolvió, paso a paso

### Paso 1 — Merge sin commitear, en `DevQoderIA`

```bash
git merge --no-commit --no-ff origin/DevDeepSeekHarnessIA
# CONFLICT (content): 11 ficheros
git diff --name-only --diff-filter=U
```

Tras el commit de pre-resolución `b341428a` (que dejó tres ficheros idénticos al lado base: los marcadores runtime `.arranque_ok`, `.extracted` y el helper `.dev/rebuild287/crear_paquete_lucia.py`), los conflictos vivos quedaron en **11 ficheros**:

```
.gitignore
.../gdscrip/Red.gd
.../VSC#/Directory.Build.props
.../VSC#/Directory.Build.targets
.../HerraMientas/AppExtractor.cs
.../HerraMientas/GodotConfig.cs
.../HerraMientas/MainWindow.Red.cs
.../HerraMientas/MainWindow.xaml.cs
.../RedP2P/P2PTunnelManager.cs
.../Services/ServidorBlockchainOficial.cs
.../VisorLinux/VisorLinux.csproj
```

### Paso 2 — Criterio de resolución, fichero a fichero

La regla que aplicamos no es «gana el mío» por decreto, es **«conserva lo verificado hoy en `DevQoderIA`, incorpora lo compatible de la base»**. Ejemplos reales:

**a) `GodotConfig.cs` — dos declaraciones, misma intención.** El ancestro tenía dos líneas duplicadas (no compilaba); cada rama borró una distinta:

```csharp
// DevQoderIA (se conserva): el nombre del motor sale de VERSION.json vía WoldInfoVersion
string godotName = $"Godot_v{WoldInfoVersion.Motor}-stable_win64.exe";

// DevDeepSeekHarnessIA (descartada): misma idea, indirecta
string godotName = AppExtractor.NombreMotorWin;
```

**b) `Directory.Build.props` — guardas fail-closed.** Aquí se ve un caso bonito: la base añadió guardas redundantes; `DevQoderIA` ya tenía el puente único a `VERSION.json` con guardas propias:

```xml
<!-- DevQoderIA: sin tabla o sin campos, la compilación se corta -->
<Error Condition="!Exists('$(WoldVersionFile)')"
       Text="Falta VERSION.json en $(WoldVersionFile)" />
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no entrega 'version'..." />
<Error Condition="'$(WoldMotor)' == ''"  Text="VERSION.json no entrega 'motor'..." />
```

Se conservó la versión de `DevQoderIA` porque además comprueba que ningún `.csproj` de la rama base referencia las propiedades extra (`WoldVersionFull`, `WoldInfoCs`) que la nuestra no define:

```bash
grep -rn "WoldVersionFull\|WoldInfoCs" --include=*.csproj --include=*.props --include=*.targets .
# 0 usos reales
```

**c) `Red.gd` — un solo conflicto, ¡y era un comentario!** Aquí recordamos que un conflicto lo marca Git por **líneas**, no por gravedad: dos comentarios distintos en la misma línea producen conflicto. La versión de `DevQoderIA` documenta un campo nuevo que existe en el código (`nodo_id_corto`) y elimina la declaración duplicada de `_objetivo_validado`; se conserva.

**d) `MainWindow.Red.cs`, `MainWindow.xaml.cs`, `P2PTunnelManager.cs` — refactors paralelos.** Ambas ramas reescribieron por separado el mismo subsistema (túneles P2P, sesión P2P). Combinarlos a mano sería inventar código no probado; la versión de `DevQoderIA` es la que se compiló y verificó en v2.9.12.4 hoy (señal firmada `WVP-TUNEL-V1`, rotador de túneles, etc.). Se conserva íntegra.

**e) Ficheros add/add y modify/delete — la excepción.** Dos marcadores de runtime que ambas ramas crearon con timestamps distintos y un script de build que la base modificó mientras nosotros lo habíamos borrado: se dejaron **con el contenido de la base** para que el 3-way no tenga nada que decidir:

```bash
git checkout --theirs -- \
  ".../.dev/WoldVirtualP2P3D/runtime/.arranque_ok" \
  ".../.dev/WoldVirtualP2P3D/runtime/2.9.12.3/.extracted" \
  ".../.dev/rebuild287/crear_paquete_lucia.py"
git add -f ...   # crear_paquete_lucia.py vive en .dev/rebuild287/, ignorado por .gitignore
```

> **Nota de profesor:** `--ours` y `--theirs` dependen de la dirección. En un merge de `X` en `HEAD`: `ours` = `HEAD` (nuestra rama), `theirs` = `X` (la que integramos). Enumerad siempre con `git diff --name-only --diff-filter=U` antes de confiar en vuestros reflejos.

### Paso 3 — Commit del merge

```bash
git commit -F - <<'EOF'
merge: integrar origin/DevDeepSeekHarnessIA en DevQoderIA (conflictos resueltos)
...
EOF
# a6988233
```

---

## 5. Lección 3 — Los conflictos invisibles: el compilador es tu segundo revisor

Un `git status` limpio **no** significa que el merge esté bien. Cuando dos ramas editan zonas distintas del mismo fichero, Git auto-mergea sin avisar y puede generar código que **no compila** (conflicto semántico). Por eso la verificación empieza después del commit:

```bash
DOTNET_ROLL_FORWARD=Major dotnet build .../HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true
```

Y aquí saltaron dos bombas que `git` no vio:

**Bomba 1 — método duplicado en `RedP2PServicio.cs`.** Ambas ramas añadieron la misma línea en sitios distintos:

```csharp
// error CS0111: El tipo 'RedP2PServicio' ya define un miembro denominado 'ReiniciarTunelAsync'
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();   // línea 106 (DevQoderIA)
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();   // línea 150 (auto-merge de la base)
```

Resolución: eliminar la segunda (es idéntica a la primera, que ya estaba en `DevQoderIA`).

**Bomba 2 — XAML huérfano en `MainWindow.xaml`.** La rama base añadió un `ComboBox` con un evento:

```xml
<ComboBox x:Name="CmbSesionesP2P" ...
          SelectionChanged="OnSesionP2PSeleccionada"/>
```

…pero su manejador `OnSesionP2PSeleccionada` vive en **su** `MainWindow.Red.cs`, que nosotros sustituimos por el nuestro. Resultado: `error CS1061: "MainWindow" no contiene una definición para "OnSesionP2PSeleccionada"`. Resolución: revertir `MainWindow.xaml` a la versión de `DevQoderIA` para que XAML y code-behind sean coherentes.

> **Regla de clase:** el merge se resuelve **dos veces**: una para Git (texto) y otra para el compilador (semántica). No aceptéis un merge hasta compilar y, si toca GDScript, hasta que Godot valide el script:

```bash
Godot_v4.7.2-stable_win64_console.exe --headless --path .../WoldVirtualP2P3D \
  --check-only --script res://gdscrip/Red.gd   # exit 0
```

---

## 6. Verificación medida (sin maquillaje)

| Comprobación | Resultado | Lectura honesta |
|---|---|---|
| `dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true` | **0 errores** (12 warnings CS0105 preexistentes) | El árbol fusionado compila |
| `dotnet build Visor3DTests.csproj` / `Servidor.Tests.csproj` | **0 errores** | Los proyectos de prueba enlazan |
| `dotnet test Servidor.Tests` | **17/17** | Verde |
| `dotnet test Visor3DTests` | **229/231** | 2 fallos **no imputables al merge**: (1) `WebNodoParityTests` ya fallaba en `DevQoderIA` antes del merge (la copia de distribución `WoldVirtual3DP2P3D/webnodo` no sigue a la fuente `webnodo`); (2) `AppExtractorTests.CacheValida_SeReutilizaSinExtraer` falla solo en esta máquina porque la build local embebió el `VSC#/wvp3d.pck` que hay en disco; en un worktree limpio sin ese PCK pasa (comprobado). |
| Godot `--check-only` `Red.gd` | **exit 0** | El script parsea |
| `git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD` | **exit 0** | Sin conflictos |
| GitHub compare `DevDeepSeekHarnessIA...DevQoderIA` | `status: ahead`, `ahead_by: 80`, `behind_by: 0`, `merge_base: fd812001` | La base es ancestro del head: **mergeable** |

**Honestidad primero:** 229/231 no es «todo verde»; es «verde, con dos fallos documentados que ya existían o son de entorno». El detalle está arriba para que nadie tenga que creérnoslo bajo palabra.

---

## 7. Qué trae el merge para cada lado (para el debate)

- **`DevQoderIA` gana:** convergencia con la base (la comparación queda `behind_by: 0`), el código verificado de v2.9.12.4 conservado íntegro en los 11 ficheros en conflicto y los dos conflictos semánticos corregidos.
- **`DevQoderIA` incorpora de la base (sin conflicto):** p. ej. `RedP2P/SesionP2PCliente.cs`, `Servidor/Modulos/Sesiones/SesionModule.cs`, el addon `phantom_camera`, pruebas nuevas (`UpdateApplierTests`, `SesionRegistroTests`), y a la vez asume las limpiezas de la base: los workflows `.github/` pasan a `.dev/.github/` y se elimina la carpeta heredada `Visor3Ddesarrollo/WoldVirtual3DP2P3D/Desarrollo/HerraMientas`.
- **`DevDeepSeekHarnessIA` no se ha tocado.** Queda como estaba (`fd812001`). Cuando el dueño decida, la fusión de `DevQoderIA` sobre ella será un fast-forward limpio (base = ancestro), y su contenido en los ficheros en conflicto será el de `DevQoderIA`.
- **Puntos abiertos que este documento NO resuelve y que son de decisión humana (⚑):**
  1. ⚑ **Ramas de monitoreo:** ¿quién observa el merge y con qué criterios de aceptación?
  2. ⚑ **Workflows:** la base movió `.github/workflows/*` a `.dev/.github/`; si se fusiona, los Actions dejan de ejecutarse desde la raíz. ¿Es intencional?
  3. ⚑ **`RedP2PServicio` / `MainWindow.xaml`:** confirmar que no se pierde funcionalidad deseada de la base al conservar el código de `DevQoderIA` (p. ej. el selector `CmbSesionesP2P`).
  4. ⚑ **Forma del merge** (`--no-ff` vs fast-forward) y momento.
  5. ⚑ **Publicación** de este debate en GitHub (issue/discussion/PR).

---

## 8. Cómo unirse al debate

1. Leer este documento y el issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) (deuda técnica del día).
2. Reproducir la medición en cualquier clon:

```bash
git fetch origin
git merge-base origin/DevDeepSeekHarnessIA origin/DevQoderIA   # a3bea36d (ancestro historico)
git merge-base --is-ancestor origin/DevDeepSeekHarnessIA origin/DevQoderIA && echo "base es ancestro: mergeable"
git merge-tree --write-tree origin/DevDeepSeekHarnessIA origin/DevQoderIA   # exit 0
```

3. Responder por escrito (en el foro que abra el dueño, bilingüe ES+EN) a estas tres preguntas:
   - ¿Alguna resolución de los 11 ficheros en conflicto sacrifica funcionalidad que `DevDeepSeekHarnessIA` necesita?
   - ¿Los dos conflictos semánticos (`ReiniciarTunelAsync`, `OnSesionP2PSeleccionada`) tienen una resolución mejor que la aplicada?
   - ¿Qué condiciones de monitoreo definimos para dar el merge por bueno (build, tests, arranque headless)?

Se invita expresamente a **`DevQoderIA`**, **`DevDeepSeekHarnessIA`** y a las ramas de **desarrollo y monitoreo** a participar. Este documento no fusiona nada: prepara la conversación para que el merge lo decida quien manda.

---

# Part 2 — English

## 1. What was done today (2026-12-21), in one table

| # | Work | Measurable result |
|---|---|---|
| 1 | Recompile and replace the executable of release `v2.9.12.4` (no version bump) | `WoldVirtualP2P3Dv2.9.12.4.exe` · 819,424,720 B · SHA-256 `ba89dd6a5da17e105e0102184dee438edf7a190bdc3666c42622998162d419ac` · embedded PCK SHA-256 `c5df52b2d6d03793be9838ca111395ad1d0d49b261dc52d04b8b545d362018e3` (508,099,228 B) |
| 2 | Publish the day's technical debt | issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) (ES+EN, 12 items) |
| 3 | **Prepare the merge `DevQoderIA` → `DevDeepSeekHarnessIA`** without doing it | commits `b341428a` + `a6988233` on `DevQoderIA` · push `86572cc8..a6988233` · GitHub compare: **ahead 80 / behind 0, mergeable** |
| 4 | Verify the merged tree | `dotnet build` Visor3D / Visor3DTests / Servidor.Tests: **0 errors** · Godot `--check-only` `Red.gd`: **exit 0** · tests: 17/17 and 229/231 (the 2 failures are pre-existing/environmental, §6) |

This document focuses on item 3: **how to resolve the conflicts of a merge between two branches that have been diverging for weeks, without touching the other branch and leaving our own ready for the owner to press the button.**

---

## 2. Lesson 1 — What "a conflict" really is: the 3-way merge

Basics first. Git does not compare "your branch against mine". Git compares **each side against the common ancestor** (`merge-base`), file by file:

```
            A (merge-base a3bea36d)
           /                       \
   base branch:                    head branch:
   DevDeepSeekHarnessIA            DevQoderIA
   130 commits (+986,430 lines)    (the v2.9.12.4 work)
           \                       /
            →  3-way merge  ←
```

- If **only one side** changed a region → that change is accepted, no questions asked.
- If **both sides** changed the **same region** differently → **conflict**. Git stops and asks you to decide.
- If both changed different regions of the same file → auto-merged (and that is where the danger hides — lesson 4!).

With this definition we measure the playing field:

```bash
git rev-list --count a3bea36d..origin/DevDeepSeekHarnessIA   # 130
git rev-list --count a3bea36d..HEAD                          # DevQoderIA work
git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD # exit 1 → conflicts
```

`git merge-tree` is the merge "flight simulator": it computes the result **in memory, without touching the working tree or creating commits**. It is the diagnostic tool used throughout this document.

---

## 3. Lesson 2 — Why "pre-resolving" on the head branch is NOT enough (a design mistake we fixed)

Our first attempt was this: create the conflicted files on `DevQoderIA` with the desired resolution and check `merge-tree`. Result: `exit 1` **again**, same 11 conflicts.

Why? Because the 3-way merge still sees the same thing: both sides diverged in the same region. "Fixing" your side does not erase that your side **differs** from the other. Copying the resolution to the head only works if the file becomes **identical to the other side** (losing your content) or **identical to the ancestor** (losing both changes).

> **Classroom rule:** a conflict is resolved **in the merge**, not by moving one side. If you want the `base...head` comparison to be clean **without** touching the base branch, the merge happens on **your** branch: you bring the base into yours.

This is exactly what GitHub recommends when the head branch has conflicts: *"resolve conflicts by merging the base branch into your branch"*.

---

## 4. How it was resolved, step by step

### Step 1 — Merge without committing, on `DevQoderIA`

```bash
git merge --no-commit --no-ff origin/DevDeepSeekHarnessIA
# CONFLICT (content): 11 files
git diff --name-only --diff-filter=U
```

After pre-resolution commit `b341428a` (which made three files identical to the base side: runtime markers `.arranque_ok`, `.extracted` and helper `.dev/rebuild287/crear_paquete_lucia.py`), the live conflicts were **11 files**:

```
.gitignore
.../gdscrip/Red.gd
.../VSC#/Directory.Build.props
.../VSC#/Directory.Build.targets
.../HerraMientas/AppExtractor.cs
.../HerraMientas/GodotConfig.cs
.../HerraMientas/MainWindow.Red.cs
.../HerraMientas/MainWindow.xaml.cs
.../RedP2P/P2PTunnelManager.cs
.../Services/ServidorBlockchainOficial.cs
.../VisorLinux/VisorLinux.csproj
```

### Step 2 — Resolution criterion, file by file

The rule is not "mine wins" by decree; it is **"keep what was verified today on `DevQoderIA`, incorporate what is compatible from the base"**. Real examples:

**a) `GodotConfig.cs` — two declarations, same intent.** The ancestor had two duplicate lines (it did not compile); each branch deleted a different one:

```csharp
// DevQoderIA (kept): engine name comes from VERSION.json via WoldInfoVersion
string godotName = $"Godot_v{WoldInfoVersion.Motor}-stable_win64.exe";

// DevDeepSeekHarnessIA (dropped): same idea, indirect
string godotName = AppExtractor.NombreMotorWin;
```

**b) `Directory.Build.props` — fail-closed guards.** A neat case: the base added redundant guards; `DevQoderIA` already had the single bridge to `VERSION.json` with its own guards:

```xml
<!-- DevQoderIA: missing table or fields aborts the build -->
<Error Condition="!Exists('$(WoldVersionFile)')"
       Text="Falta VERSION.json en $(WoldVersionFile)" />
<Error Condition="'$(WoldVersion)' == ''" Text="VERSION.json no entrega 'version'..." />
<Error Condition="'$(WoldMotor)' == ''"  Text="VERSION.json no entrega 'motor'..." />
```

Our version was kept also because it verifies no `.csproj` on the base branch references the extra properties (`WoldVersionFull`, `WoldInfoCs`) our side does not define:

```bash
grep -rn "WoldVersionFull\|WoldInfoCs" --include=*.csproj --include=*.props --include=*.targets .
# 0 actual usages
```

**c) `Red.gd` — one conflict, and it was a comment!** Reminder: Git flags conflicts by **lines**, not by severity: two different comments on the same line produce a conflict. The `DevQoderIA` version documents a new field that actually exists in the code (`nodo_id_corto`) and removes the duplicate declaration of `_objetivo_validado`; kept.

**d) `MainWindow.Red.cs`, `MainWindow.xaml.cs`, `P2PTunnelManager.cs` — parallel refactors.** Both branches independently rewrote the same subsystem (P2P tunnels, P2P session). Hand-combining them would mean inventing untested code; the `DevQoderIA` version is the one compiled and verified in v2.9.12.4 today (signed `WVP-TUNEL-V1` signal, tunnel rotator, etc.). Kept whole.

**e) add/add and modify/delete files — the exception.** Two runtime markers both branches created with different timestamps, and a build script the base modified while we had deleted it: they were left **with the base content** so the 3-way has nothing to decide:

```bash
git checkout --theirs -- \
  ".../.dev/WoldVirtualP2P3D/runtime/.arranque_ok" \
  ".../.dev/WoldVirtualP2P3D/runtime/2.9.12.3/.extracted" \
  ".../.dev/rebuild287/crear_paquete_lucia.py"
git add -f ...   # crear_paquete_lucia.py lives in .dev/rebuild287/, ignored by .gitignore
```

> **Teacher's note:** `--ours` and `--theirs` depend on direction. In a merge of `X` into `HEAD`: `ours` = `HEAD` (our branch), `theirs` = `X` (the one we integrate). Always list with `git diff --name-only --diff-filter=U` before trusting your reflexes.

### Step 3 — Merge commit

```bash
git commit -F - <<'EOF'
merge: integrar origin/DevDeepSeekHarnessIA en DevQoderIA (conflictos resueltos)
...
EOF
# a6988233
```

---

## 5. Lesson 3 — Invisible conflicts: the compiler is your second reviewer

A clean `git status` does **not** mean the merge is right. When two branches edit different regions of the same file, Git auto-merges silently and may produce code that **does not compile** (a semantic conflict). Verification therefore starts after the commit:

```bash
DOTNET_ROLL_FORWARD=Major dotnet build .../HerraMientas/Visor3D.csproj -c Debug -p:SkipGodotAssets=true
```

Two bombs Git did not see:

**Bomb 1 — duplicate method in `RedP2PServicio.cs`.** Both branches added the same line at different places:

```csharp
// error CS0111: type 'RedP2PServicio' already defines a member named 'ReiniciarTunelAsync'
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();   // line 106 (DevQoderIA)
public Task ReiniciarTunelAsync() => Tunel.ReiniciarAsync();   // line 150 (auto-merged from base)
```

Resolution: remove the second one (identical to the first, already on `DevQoderIA`).

**Bomb 2 — orphan XAML in `MainWindow.xaml`.** The base branch added a `ComboBox` with an event:

```xml
<ComboBox x:Name="CmbSesionesP2P" ...
          SelectionChanged="OnSesionP2PSeleccionada"/>
```

…but its handler `OnSesionP2PSeleccionada` lives in **their** `MainWindow.Red.cs`, which we replaced with ours. Result: `error CS1061: "MainWindow" does not contain a definition for "OnSesionP2PSeleccionada"`. Resolution: revert `MainWindow.xaml` to the `DevQoderIA` version so XAML and code-behind stay consistent.

> **Classroom rule:** a merge is resolved **twice**: once for Git (text) and once for the compiler (semantics). Do not accept a merge until it builds and, for GDScript, until Godot validates the script:

```bash
Godot_v4.7.2-stable_win64_console.exe --headless --path .../WoldVirtualP2P3D \
  --check-only --script res://gdscrip/Red.gd   # exit 0
```

---

## 6. Measured verification (no makeup)

| Check | Result | Honest reading |
|---|---|---|
| `dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true` | **0 errors** (12 pre-existing CS0105 warnings) | The merged tree compiles |
| `dotnet build Visor3DTests.csproj` / `Servidor.Tests.csproj` | **0 errors** | Test projects link |
| `dotnet test Servidor.Tests` | **17/17** | Green |
| `dotnet test Visor3DTests` | **229/231** | 2 failures **not caused by the merge**: (1) `WebNodoParityTests` already failed on `DevQoderIA` before the merge (distribution copy `WoldVirtual3DP2P3D/webnodo` lags behind its source `webnodo`); (2) `AppExtractorTests.CacheValida_SeReutilizaSinExtraer` fails only on this machine because the local build embedded the `VSC#/wvp3d.pck` present on disk; in a clean worktree without that PCK it passes (checked). |
| Godot `--check-only` `Red.gd` | **exit 0** | Script parses |
| `git merge-tree --write-tree origin/DevDeepSeekHarnessIA HEAD` | **exit 0** | No conflicts |
| GitHub compare `DevDeepSeekHarnessIA...DevQoderIA` | `status: ahead`, `ahead_by: 80`, `behind_by: 0`, `merge_base: fd812001` | Base is an ancestor of head: **mergeable** |

**Honesty first:** 229/231 is not "all green"; it is "green, with two documented failures that already existed or are environmental". Details are above so nobody has to take our word for it.

---

## 7. What the merge brings to each side (for the debate)

- **`DevQoderIA` gains:** convergence with the base (comparison becomes `behind_by: 0`), the verified v2.9.12.4 code preserved intact in the 11 conflicted files, and both semantic conflicts fixed.
- **`DevQoderIA` absorbs from the base (conflict-free):** e.g. `RedP2P/SesionP2PCliente.cs`, `Servidor/Modulos/Sesiones/SesionModule.cs`, the `phantom_camera` addon, new tests (`UpdateApplierTests`, `SesionRegistroTests`), and at the same time takes on the base's cleanups: `.github/` workflows move to `.dev/.github/` and the legacy `Visor3Ddesarrollo/WoldVirtual3DP2P3D/Desarrollo/HerraMientas` folder is removed.
- **`DevDeepSeekHarnessIA` was not touched.** It stays as it was (`fd812001`). Whenever the owner decides, merging `DevQoderIA` onto it will be a clean fast-forward (base = ancestor), and its content in the conflicted files will be `DevQoderIA`'s.
- **Open points this document does NOT resolve and that belong to a human decision (⚑):**
  1. ⚑ **Monitoring branches:** who watches the merge and with which acceptance criteria?
  2. ⚑ **Workflows:** the base moved `.github/workflows/*` to `.dev/.github/`; if merged, Actions stop running from the repository root. Is that intentional?
  3. ⚑ **`RedP2PServicio` / `MainWindow.xaml`:** confirm no wanted base functionality is lost by keeping `DevQoderIA`'s code (e.g. the `CmbSesionesP2P` selector).
  4. ⚑ **Merge shape** (`--no-ff` vs fast-forward) and timing.
  5. ⚑ **Publication** of this debate on GitHub (issue/discussion/PR).

---

## 8. How to join the debate

1. Read this document and issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259) (the day's technical debt).
2. Reproduce the measurement on any clone:

```bash
git fetch origin
git merge-base origin/DevDeepSeekHarnessIA origin/DevQoderIA   # a3bea36d (historic ancestor)
git merge-base --is-ancestor origin/DevDeepSeekHarnessIA origin/DevQoderIA && echo "base is ancestor: mergeable"
git merge-tree --write-tree origin/DevDeepSeekHarnessIA origin/DevQoderIA   # exit 0
```

3. Answer in writing (in whatever forum the owner opens, bilingual ES+EN) these three questions:
   - Does any of the resolutions of the 11 conflicted files sacrifice functionality that `DevDeepSeekHarnessIA` needs?
   - Do the two semantic conflicts (`ReiniciarTunelAsync`, `OnSesionP2PSeleccionada`) have a better resolution than the one applied?
   - What monitoring conditions do we define to sign the merge off (build, tests, headless boot)?

**`DevQoderIA`**, **`DevDeepSeekHarnessIA`** and the development/monitoring branches are expressly invited to take part. This document merges nothing: it prepares the conversation so that whoever is in charge makes the merge decision.
