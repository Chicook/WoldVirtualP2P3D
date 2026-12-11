# Vista previa · Visor 3D `DevDeepSeekHarnessIA`

**Versión:** 2.9.6 · **Fecha:** 2026-12-11 · **Commit:** `d8b9c259`
**Rama:** `DevDeepSeekHarnessIA` · **Build:** Release `win-x64`, autoextraíble, un solo `.exe`

---

## ES

### Qué contiene

| Fichero | Tamaño | Nota |
|---|---:|---|
| `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` | 1,19 GB | Visor completo: runtime .NET, mundo `wvp3d.pck` y LucIA embebidos |
| `Iniciar_Lucia_Visor.ps1` | 1,7 KB | Arranque con el servidor LucIA |
| `SHA256SUMS.txt` | 101 B | Huella del ejecutable |

Assets embebidos:

- `wvp3d.pck` — **517.081.172 B**, SHA-256 `f0ab9b14…` (anclado en `VERSION.json`).
- `lucia_runtime.zip` — 59 684 719 B (LucIA y sus avatares).
- Runtime .NET 8 autoextraíble.

Los assets y carpetas que ya estaban en `Actualizaciones/` **no se han tocado**;
esta vista previa es una carpeta nueva.

### Novedades incluidas

- Registro de sesiones P2P en el servidor: TTL 45 s, latido, `epoch`, *allowlist* de túneles, SSE y persistencia.
- Cliente del visor: publica el túnel WebNodo, late, se retira al cerrar y refresca la lista.
- Panel **Sesiones P2P** en la barra: al elegir una sesión pide su invitación y entra.
- Letrero de isla redimensionado bajo la barra (fuente 16, recorte con elipsis), botón **Construcción (B)** junto a **Conectar DAO** y explorador/constructor en el mismo recuadro izquierdo.
- `VERSION.json` reanclado al PCK real; gate `version_unica` en CI canónica.
- Herramientas centralizadas en `.dev` (build, cobertura, pre-commit, higiene, dependencias).
- Guard de seguridad con hash revisado de `opencode/init`.

### Cómo ejecutar

1. `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` (doble clic), o
2. `powershell -ExecutionPolicy Bypass -File Iniciar_Lucia_Visor.ps1`.

El primer arranque extrae el runtime a `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.6`.
Para modo portable: define `WOLD_RUNTIME_DIR` antes de abrir el `.exe`.

### Verificar

```powershell
Get-FileHash .\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe -Algorithm SHA256
# 02a171e01c08032324755713210d20ec0eb930e3bca049ca0bfe242e97a11b38
```

### Reproducir

```powershell
python .dev/gestor_entorno.py compilar visor
dotnet publish HerraMientas/Visor3D.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:MundoPckPath="...\src\VSC#\wvp3d.pck" `
  --artifacts-path .dev/build/publish
```

---

## EN

### Contents

| File | Size | Note |
|---|---:|---|
| `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` | 1.19 GB | Full viewer: .NET runtime, `wvp3d.pck` world and LucIA embedded |
| `Iniciar_Lucia_Visor.ps1` | 1.7 KB | Launcher with the LucIA server |
| `SHA256SUMS.txt` | 101 B | Executable checksum |

Embedded assets:

- `wvp3d.pck` — **517.081.172 B**, SHA-256 `f0ab9b14…` (anchored in `VERSION.json`).
- `lucia_runtime.zip` — 59,684,719 B (LucIA and its avatars).
- Self-extracting .NET 8 runtime.

Everything already present in `Actualizaciones/` is **untouched**; this preview is
a new folder.

### What's new

- P2P session registry on the server: 45 s TTL, heartbeat, `epoch`, tunnel
  allowlist, SSE and persistence.
- Viewer client: publishes the WebNodo tunnel, heartbeats, unregisters on close
  and refreshes the list.
- **Sessions P2P** panel in the toolbar: picking a session fetches its invite
  and joins.
- Island sign resized below the bar (16 pt, ellipsis trimming) and **Construcción (B)** moved next to **Conectar DAO**.
- `VERSION.json` re-anchored to the real PCK; `version_unica` gate in canonical CI.
- Tooling centralized under `.dev` (build, coverage, pre-commit, hygiene, deps).
- Security guard pinned to the reviewed `opencode/init` hash.

### Run

1. `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` (double click), or
2. `powershell -ExecutionPolicy Bypass -File Iniciar_Lucia_Visor.ps1`.

First launch extracts the runtime to `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.6`.
Portable mode: set `WOLD_RUNTIME_DIR` before opening the `.exe`.

### Verify

```powershell
Get-FileHash .\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe -Algorithm SHA256
# 02a171e01c08032324755713210d20ec0eb930e3bca049ca0bfe242e97a11b38
```

### Reproduce

```powershell
python .dev/gestor_entorno.py compilar visor
dotnet publish HerraMientas/Visor3D.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:MundoPckPath="...\src\VSC#\wvp3d.pck" `
  --artifacts-path .dev/build/publish
```
