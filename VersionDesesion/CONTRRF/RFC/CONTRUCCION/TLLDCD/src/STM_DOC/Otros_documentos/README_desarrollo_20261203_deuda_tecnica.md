# README de desarrollo · 2026-12-03 · Deuda técnica y rebase de `DevOpenCodeIA`

> Sesión en la rama `DevOpenCodeIA` de `E:\WoldVirtualP2P3D`. Se ejecutó el
> plan de deuda técnica por fases (F0-F5, R-01…R-08) y se resolvieron los
> conflictos de merge con `DevDevinIA` mediante rebase (sin merge commit).

---

## 1. Plan de deuda técnica ejecutado

| Ítem | Descripción | Commit | Estado |
|---|---|---|---|
| F0 | Baseline de builds/tests (Visor3D, VisorLinux, Servidor) | — | 0 errores; 51/51 |
| F1.1+F1.2 | `IpcCanalSeguro.ProcesarOperacion` fail-closed + `async void` con try/catch | `5db14ae5` | push |
| F2 (R-03) | Centralizar `HttpClient` en `HttpClientesVisor` | `ce98deb0` | push |
| F2.2 (R-04) | Capturas vacías en rutas críticas (3 tandas) | `7d27d24a`, `ef56a548`, `371cac70` | push |
| F2.3 (R-05) | `Thread.Sleep` → `Task.Delay` en contexto asíncrono | `60a4baad` | push |
| F3 paso 1 (R-05) | Dividir `MainWindow` en partials (Chat, Actualizacion, Cuenta) | `132c4fd7` | push |
| F3 paso 2 (R-05) | Extraer dominios de red y mundo (`MainWindow.Red.cs`, `MainWindow.Mundo.cs`) | `1e18d417` | push |
| R-06 | Paridad `webnodo` fuente/copia (test) | `5086b5e2` | push |
| R-07 | Alinear versión servidor 2.9.5 y derivar la de Linux del ensamblado | `a3e480b1` | push |
| R-08 | Ampliar tests (IPC seguro + parseo de conexión) | `01f72bea` | push |
| F5 | Capturas vacías en self-tests y dos puntos Linux | `91ae3284` | push |
| D1-D4 | Decisiones de producto/estructura documentadas | `896fb329` | push |

**Verificación final:** builds Visor3D/VisorLinux/Servidor 0 errores · tests **76/76** ·
`--red-selftest`, `--update-selftest`, `--cuenta-selftest`, `--chat-selftest` 0 fallos ·
`--webnodo-selftest` solo el fallo preexistente (tamaño 0.1 vs 11.8).

---

## 2. Refactor de `MainWindow` (R-05)

`MainWindow.xaml.cs` pasó de 4.958 a **679 líneas** (objetivo ~800), dividido en
partial classes por dominio, con los bloques verificados byte a byte contra
HEAD (SHA-256):

- `MainWindow.Chat.cs` (~1.536): chat texto/voz/webcam, presencia, amigos.
- `MainWindow.Actualizacion.cs` (~243): actualizador OTA de la UI.
- `MainWindow.Cuenta.cs` (~437): importación de cuenta, login, credenciales.
- `MainWindow.Mundo.cs` (~625): arranque/reinicio y diagnóstico del motor Godot.
- `MainWindow.Red.cs` (~1.584): red P2P, portal WebNodo, túneles, tokens, IPC DAO.

---

## 3. Decisiones registradas (D1-D4)

1. **D1 · `Actualizaciones/`** — se conserva como histórico dentro de `src` (no se toca).
   Se añadió `Actualizaciones/README.md` con la recomendación de moverla fuera de `src`
   a futuro y excluirla del guardrail de patrones.
2. **D2 · Prioridad** — se ejecutaron primero los P0/P1 (seguridad/estabilidad) y luego
   el refactor de `MainWindow`; ambas vertientes completadas.
3. **D3 · Rol del servidor** — conviven. El servidor externo
   (`WoldVirtual3DP2P3D/Servidor`, ASP.NET 2.9.5) es la dirección de desarrollo/despliegue
   y pruebas de la cadena; el embebido en el visor WPF es el fallback local del visor
   publicado. Documentado en `WoldVirtual3DP2P3D/README.md`.
4. **D4 · Guardrails y CI** — no se crea `.github/workflows/` en la raíz. Los guardrails
   de patrones (`async void`, `catch {}`, `new HttpClient`) y la configuración de
   build/tests quedan centralizados en `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev`,
   que no debe salir de esa ubicación.

---

## 4. Rebase de `DevOpenCodeIA` sobre `DevDevinIA` (sin merge)

**Problema:** GitHub mostraba `base: DevDevinIA` ← `compare: DevOpenCodeIA` con
*Can't automatically merge*. Ambas ramas divergieron desde `5980d330`
(`DevOpenCodeIA` 2 detrás y 27 adelante).

**Solución:** rebase de `DevOpenCodeIA` sobre `DevDevinIA` + force-push, sin crear
merge commit. Se hizo en un worktree aislado para no tocar los cambios ajenos del
working tree principal.

**Conflicto resuelto** (único): `src/STM_HRTS/STM_DEF/__main__.py` y
`src/STM_HRTS/STM_DEF/utils/transport.py`. El commit `8720f065` (multilingual)
añadía `import utils.transport` y vaciaba `transport.py`; `DevDevinIA` ya lo había
neutralizado por seguridad (hallazgo R01b, stub fail-closed). Resolución:

- `__main__.py`: se conserva `import utils.transport` y se añade comentario bilingüe
  (ES/EN) sobre los módulos del subsistema defensivo.
- `transport.py`: se mantiene el stub neutralizado (más seguro que vaciarlo) y se
  añade comentario bilingüe (ES/EN).

**Resultado:** `origin/DevOpenCodeIA` quedó **0 detrás / 19 adelante** de `DevDevinIA`
y `git merge-tree` devuelve **0 conflictos**. GitHub ya puede mergear.

**Commits rebaseados** (nuevos hashes, contenido idéntico salvo la resolución):
`5c81d9a6`, `0c8454d2`, `184c1301`, `ff34712b`, `83ef61e7`, `91f0a468`, `4c822dcd`,
`eb9a5f0b`, `1f0e2ee9`, `9ce7da4d`, `a984f399`, `61c6eaf0`, `1c38c9c5`.

**Backup de seguridad:** `backup/DevOpenCodeIA-pre-rebase-20261203` apunta al estado
pre-rebase (`896fb329`).

---

## 5. Estado de las ramas (final de sesión)

- `origin/DevOpenCodeIA` → `1c38c9c5` (rebaseada, mergeable con `DevDevinIA`).
- `DevOpenCodeIA` local → `896fb329` (commit pre-rebase; pendiente de sincronizar).
- `backup/DevOpenCodeIA-pre-rebase-20261203` → `896fb329`.
- Cambios ajenos del working tree principal (no tocados ni stageados):
  - Borrados por antivirus: `src/STM_HRTS/STM_DEF/utils/session.py`,
    `src/tests/STM_test3/test_stm_def.py`.
  - Borrados en raíz: `Csharp C#`, `Gdscript`, `Js`, `Future monitoring structure`,
    `WoldVirtualP2P3D_Security_Review_EN_ES_2026-11-16.md`.
  - Untracked: `VersionDesesion/SistemaPrincipal/PRY/Archivo/Comunidad/`.

---

## 6. Cómo verificar

```powershell
# Builds (desde .../src/VSC#/Visor3Ddesarrollo)
dotnet build HerraMientas/Visor3D.csproj -c Release -p:SkipGodotAssets=true
dotnet build VisorLinux/VisorLinux.csproj -c Release -p:SkipGodotAssets=true
dotnet build WoldVirtual3DP2P3D/Servidor/WoldVirtual.Servidor.csproj -c Release

# Tests
dotnet test Tests/Visor3DTests.csproj -c Release

# Sin conflictos entre ramas
git merge-tree --write-tree origin/DevDevinIA origin/DevOpenCodeIA
```
