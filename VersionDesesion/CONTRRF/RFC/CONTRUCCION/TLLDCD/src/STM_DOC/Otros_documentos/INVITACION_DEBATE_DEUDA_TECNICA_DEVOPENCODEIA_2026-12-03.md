# Invitación al debate · Deuda técnica y rebase de `DevOpenCodeIA` (2026-12-03)

**Fecha de la invitación / Invitation date:** 2026-12-03
**Rama / Branch:** `DevOpenCodeIA`
**HEAD remoto / Remote HEAD:** `1c38c9c5` (rebaseada sobre `DevDevinIA`)
**Base de debate / Debate base:** `origin/DevDevinIA`
**Naturaleza / Nature:** invitación a revisión y decisión. No ejecuta cambios de
ramas, releases ni binarios. / invitation for review and decision. Does not
perform branch, release or binary changes.

---

## 1. Resumen ejecutivo / Executive summary

### ES
Hoy se ejecutó el plan de deuda técnica de la rama `DevOpenCodeIA` por fases
(F0-F5, R-01…R-08) y se resolvieron los conflictos de integración con
`DevDevinIA` mediante **rebase** (sin merge commit). El trabajo incluye:
endurecimiento del canal IPC (fail-closed), eliminación de `async void`
no-handler, centralización de `HttpClient`, sustitución de capturas vacías,
conversión de `Thread.Sleep` en `Task.Delay`, partición del god class
`MainWindow` (de 4.958 a 679 líneas), unificación de `webnodo`, alineación de
versiones (servidor 2.9.5, Linux derivada del ensamblado) y ampliación de la
suite de tests a 76/76.

### EN
Today the technical-debt plan on branch `DevOpenCodeIA` was executed in phases
(F0-F5, R-01…R-08) and the integration conflicts with `DevDevinIA` were
resolved via **rebase** (no merge commit). The work includes: hardening the IPC
channel (fail-closed), removing non-handler `async void`, centralizing
`HttpClient`, replacing empty catches, converting `Thread.Sleep` to
`Task.Delay`, splitting the `MainWindow` god class (from 4,958 to 679 lines),
unifying `webnodo`, aligning versions (server 2.9.5, Linux derived from the
assembly) and expanding the test suite to 76/76.

---

## 2. Qué se hizo hoy / What was done today

| Ítem / Item | Descripción / Description | Commit |
|---|---|---|
| F0 | Baseline de builds/tests / build & test baseline | — |
| F1.1+F1.2 | IPC fail-closed + `async void` con try/catch | `5db14ae5` |
| F2 (R-03) | `HttpClient` centralizado / centralized | `ce98deb0` |
| F2.2 (R-04) | Capturas vacías en críticos / empty catches in criticals | `7d27d24a`, `ef56a548`, `371cac70` |
| F2.3 (R-05) | `Thread.Sleep` → `Task.Delay` | `60a4baad` |
| F3 (R-05) | `MainWindow` en partials (679 líneas) | `132c4fd7`, `1e18d417` |
| R-06 | Paridad `webnodo` / webnodo parity | `5086b5e2` |
| R-07 | Versiones servidor/Linux / version alignment | `a3e480b1` |
| R-08 | Tests ampliados a 76/76 / tests expanded to 76/76 | `01f72bea` |
| F5 | Capturas en self-tests / self-test catches | `91ae3284` |
| D1-D4 | Decisiones documentadas / decisions documented | `896fb329` |

### ES
- **Refactor `MainWindow`:** se dividió en partial classes por dominio (Chat,
  Actualización, Cuenta, Mundo, Red). `MainWindow.xaml.cs` pasó de 4.958 a 679
  líneas. Los bloques se verificaron byte a byte contra HEAD (SHA-256).
- **Versiones:** el servidor ASP.NET quedó en 2.9.5 (reportado en `/` y
  `/api/health`); la versión de VisorLinux se deriva del ensamblado.
- **Tests:** suite xUnit de 51 → **76/76** (IPC seguro + parseo de conexión).

### EN
- **`MainWindow` refactor:** split into partial classes by domain (Chat,
  Update, Account, World, Network). `MainWindow.xaml.cs` went from 4,958 to
  679 lines. Blocks were verified byte-for-byte against HEAD (SHA-256).
- **Versions:** the ASP.NET server is now 2.9.5 (reported on `/` and
  `/api/health`); the VisorLinux version is derived from the assembly.
- **Tests:** xUnit suite from 51 to **76/76** (secure IPC + connection parsing).

---

## 3. Rebase sin merge / Rebase without merge

### ES
`DevOpenCodeIA` y `DevDevinIA` divergieron desde `5980d330`. Para que GitHub
pudiera mergear sin conflictos se re-basó `DevOpenCodeIA` sobre `DevDevinIA`
en un worktree aislado (sin tocar el working tree principal) y se hizo
force-push. El único conflicto de contenido fue en
`src/STM_HRTS/STM_DEF/__main__.py` y `utils/transport.py`, resuelto conservando
`import utils.transport` y el stub neutralizado de seguridad (R01b), con
comentarios bilingües (ES/EN). Resultado: **0 conflictos** y `DevOpenCodeIA`
**0 detrás / 19 adelante** de `DevDevinIA`.

### EN
`DevOpenCodeIA` and `DevDevinIA` diverged from `5980d330`. To let GitHub merge
without conflicts, `DevOpenCodeIA` was rebased onto `DevDevinIA` in an isolated
worktree (without touching the main working tree) and force-pushed. The only
content conflict was in `src/STM_HRTS/STM_DEF/__main__.py` and
`utils/transport.py`, resolved by keeping `import utils.transport` and the
security-neutralized stub (R01b), with bilingual (ES/EN) comments. Result:
**0 conflicts**, `DevOpenCodeIA` **0 behind / 19 ahead** of `DevDevinIA`.

---

## 4. Puntos de debate / Debate points

### ES — Temas abiertos a la comunidad
1. **`Actualizaciones/` en `src`:** se conserva como histórico con un README que
   recomienda moverla fuera de `src`. ¿Debe moverse ya o esperar a una fase de
   higiene de release?
2. **Rol del servidor:** conviven el servidor externo (ASP.NET 2.9.5) y el
   embebido en el WPF. ¿Es la separación actual correcta o conviene consolidar?
3. **Guardrails en `.dev`:** se decidió NO crear `.github/workflows/` en la raíz;
   los guardrails de patrones (`async void`, `catch {}`, `new HttpClient`) quedan
   centralizados en `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`. ¿Basta con
   comandos documentados o hace falta CI automatizado?
4. **Fallo preexistente del tamaño (0.1 vs 11.8) en `--webnodo-selftest`:** no se
   tocó por ser preexistente. ¿Se corrige en una fase posterior?
5. **Rebase vs merge:** se optó por rebase + force-push para dejar la rama
   mergeable. ¿Es aceptable reescribir la historia compartida o se prefiere merge
   commit en el futuro?

### EN — Open topics for the community
1. **`Actualizaciones/` in `src`:** kept as history with a README recommending
   moving it out of `src`. Should it move now or wait for a release-hygiene phase?
2. **Server role:** the external server (ASP.NET 2.9.5) and the WPF-embedded one
   coexist. Is the current split correct, or should it be consolidated?
3. **Guardrails in `.dev`:** it was decided NOT to create `.github/workflows/` at
   the root; pattern guardrails (`async void`, `catch {}`, `new HttpClient`)
   remain centralized in `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`. Is
   documented commands enough, or is automated CI needed?
4. **Preexisting size failure (0.1 vs 11.8) in `--webnodo-selftest`:** left
   untouched as preexisting. Should it be fixed in a later phase?
5. **Rebase vs merge:** rebase + force-push was chosen to leave the branch
   mergeable. Is rewriting shared history acceptable, or should merge commits be
   preferred in the future?

---

## 5. Petición a la comunidad / Request to the community

### ES
Se invita a revisar los puntos de la §4, validar la evidencia de la §2 y §3 y
decidir sobre los temas abiertos. La rama `DevOpenCodeIA` está rebaseada sobre
`DevDevinIA` y es mergeable sin conflictos.

### EN
The community is invited to review the points in §4, validate the evidence in
§2 and §3, and decide on the open topics. Branch `DevOpenCodeIA` is rebased onto
`DevDevinIA` and is mergeable without conflicts.

---

## 6. Cómo verificar / How to verify

```powershell
# Sin conflictos entre ramas / No conflicts between branches
git merge-tree --write-tree origin/DevDevinIA origin/DevOpenCodeIA

# Builds (desde / from .../src/VSC#/Visor3Ddesarrollo)
dotnet build HerraMientas/Visor3D.csproj -c Release -p:SkipGodotAssets=true
dotnet build VisorLinux/VisorLinux.csproj -c Release -p:SkipGodotAssets=true
dotnet build WoldVirtual3DP2P3D/Servidor/WoldVirtual.Servidor.csproj -c Release

# Tests
dotnet test Tests/Visor3DTests.csproj -c Release
```
