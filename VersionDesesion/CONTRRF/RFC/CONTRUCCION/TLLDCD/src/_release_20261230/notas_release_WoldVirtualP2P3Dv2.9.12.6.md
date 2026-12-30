# WoldVirtualP2P3Dv2.9.12.6 — 2026-12-30

**ES — Resumen.** Release Windows del visor **WoldVirtualP2P3D v2.9.12.6**, construida desde la rama `DevQoderIA` con todo lo desarrollado el 30-12-2026: servidor C# unificado (F7), cadena efímera de túneles WVP-CADENA-V1 (F8), túneles solo por Cloudflare Quick Tunnel, sesión sin historial (perfil `cloudflared` efímero y purga al cerrar), PSNRL efímero y los arreglos de runtime detectados en las pruebas del responsable (health-check `HEAD` del WebNodo, margen DNS de Cloudflare, protección `dns-pendiente` en `P2PTunnelManager`/`SupervisorRotacion`/`MainWindow.Red`, y la isla que «desaparecía en lugar de crearse»).

**EN — Summary.** Windows release of the **WoldVirtualP2P3D v2.9.12.6** viewer, built from branch `DevQoderIA` with everything developed on 2026-12-30: the unified C# server (F7), the ephemeral tunnel chain WVP-CADENA-V1 (F8), Cloudflare Quick Tunnel-only providers, history-free sessions (ephemeral `cloudflared` profile and purge on close), ephemeral PSNRL weights, and the runtime fixes found in the owner's tests (WebNodo `HEAD` health check, Cloudflare DNS grace window, `dns-pendiente` protection in `P2PTunnelManager`/`SupervisorRotacion`/`MainWindow.Red`, and the island that "disappeared instead of being created").

---

## Qué hace este visor / What this viewer does

**ES.** `WoldVirtualP2P3Dv2.9.12.6.exe` es el visor 3D P2P del metaverso WoldVirtualP2P3D para Windows x64: un **único ejecutable autocontenido** (.NET 8 single-file, sin instalador) que embebe y extrae en `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\<versión>\`:

- el **motor Godot 4.7.2** (`Visor3D.godot_exe.zip`) y el constructor de isla (`Visor3D.constructor_godot.zip`);
- el **mundo 3D oficial** (`Visor3D.wvp3d.pck` = `WoldVirtual3DP2P_pckof.pck`);
- el **runtime de LucIA** (`Visor3D.lucia_runtime.zip`, Python con la blockchain local y `servidor_oficial.py`);
- icono/logo de inicio y la lista BIP39.

Al arrancar abre la portada y el visor con el mundo. Cada nodo puede ser **anfitrión** o **invitado**: crea su isla, publica su nodo con un **túnel Cloudflare Quick Tunnel** y un **portal WebNodo** (página de descarga directa del visor y estado del nodo), comparte invitaciones firmadas (ECDSA P-256) y **encadena túneles** con otros usuarios para formar la sesión P2P. Incluye actualizador **OTA** contra GitHub Releases (con verificación de digest SHA-256) y, en esta versión, el **servidor C# unificado** `WoldVirtualP2P3D.ServidorUnificado` que cablea Python y C# en 12 módulos (blockchain local, blockchain oficial, cadena efímera, chat, DAO, IPC, LucIA, orquestador, PSNRL, red, sesiones y túneles).

**EN.** `WoldVirtualP2P3Dv2.9.12.6.exe` is the WoldVirtualP2P3D metaverse P2P 3D viewer for Windows x64: a **single self-contained executable** (.NET 8 single-file, no installer) that embeds and extracts into `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\<version>\`:

- the **Godot 4.7.2 engine** (`Visor3D.godot_exe.zip`) and the island builder (`Visor3D.constructor_godot.zip`);
- the **official 3D world** (`Visor3D.wvp3d.pck` = `WoldVirtual3DP2P_pckof.pck`);
- the **LucIA runtime** (`Visor3D.lucia_runtime.zip`, Python with the local blockchain and `servidor_oficial.py`);
- splash icon/logo and the BIP39 list.

On start it opens the splash screen and the viewer with the world. Each node can be a **host** or a **guest**: it creates its island, publishes its node with a **Cloudflare Quick Tunnel** and a **WebNodo portal** (direct viewer download page and node status), shares signed invitations (ECDSA P-256) and **chains tunnels** with other users to form the P2P session. It includes an **OTA** updater against GitHub Releases (with SHA-256 digest verification) and, in this version, the **unified C# server** `WoldVirtualP2P3D.ServidorUnificado` wiring Python and C# across 12 modules (local blockchain, official blockchain, ephemeral chain, chat, DAO, IPC, LucIA, orchestrator, PSNRL, network, sessions and tunnels).

## Novedades de esta versión (30-12-2026) / What's new in this version

- **F7 · Servidor C# unificado / Unified C# server** — nuevo servidor `WoldVirtualP2P3D.ServidorUnificado`: `GET /`, `GET /api/health`, `GET /api/cadena/estado|eslabones|cabeza|verificar`, `POST /api/cadena/eslabon|reiniciar` y módulos de blockchain local/oficial, LucIA (`LuciaModule`/`PuenteLuciaCliente`), PSNRL, chat, sesiones, túneles, DAO, IPC, orquestador y red. Puente Python aislado (`puente/puente_python.py`, una línea JSON por stdout). Verificado con `pruebas/verificar_servidor.py`: **157/157**. / New unified server verified 157/157.
- **F8 · Cadena efímera de túneles WVP-CADENA-V1 / Ephemeral tunnel chain** — usuario 1 crea su túnel y lanza su señal (génesis); usuario 2 se conecta al túnel del usuario 1, crea el suyo y lanza su señal; usuario 3 se conecta al del usuario 2, y así sucesivamente. Cada eslabón queda encadenado al hash anterior y firmado/verificado con ECDSA P-256 (`CadenaEfimera`, `SenalTunelPublicada`, `RedP2PServicio.ConectarAlTunelPadreAsync`/`LanzarSenalAsync`, `CadenaEfimeraModule`). / Each link is chained to the previous hash and signed/verified with ECDSA P-256.
- **Solo Cloudflare Quick Tunnel / Cloudflare Quick Tunnel only** — el catálogo de proveedores queda fijado a Cloudflare (`CatalogoProveedoresTunel.ObtenerSoloCloudflare()`, `soloCloudflare: true`). / Provider catalog pinned to Cloudflare.
- **Sesión sin historial / History-free session** — cada sesión usa un perfil `cloudflared` aislado (`EstadoSesionTunel.AplicarPerfilEfimero`). Al cerrar sesión se purga: carpeta cf-sesion, `.cloudflared`, registro de PID de túneles, `canal_local`, `p2p_session.json` (perfil local y Godot), `session_host.txt` y se rota la identidad del nodo (`IdentidadNodo.OlvidarCompartida`): la siguiente sesión estrena `nodo_id`. El binario `cloudflared.exe` no se toca. / Per-session ephemeral `cloudflared` profile; on close everything the session persisted is purged (including node identity rotation); the next session gets a new `nodo_id`.
- **PSNRL efímero / Ephemeral PSNRL** — pesos neuronales de sesión efímeros: al cerrar se vuelcan a RAM/VRAM, se escribe un informe `.md` en `STM_CH/informes_psnrl/` y se borran; el ledger queda intacto (`STM_CH/STM_herramientas/pesos_efimeros.py`). / Session neural weights are dumped, reported and deleted on close; ledger untouched.
- **WebNodo sin 500 en `HEAD` / WebNodo no 500 on `HEAD`** — `HttpListener` fuerza `Content-Length: 0` en `HEAD`; el portal ya no escribe cuerpo en `HEAD`, así que los health-checks de los túneles dejan de responder `ProtocolViolationException`/500 (antes el vigilante marcaba `servidor-500` y rotaba el túnel). / Tunnel health checks no longer get 500.
- **Margen DNS de Cloudflare ~45 s / ~45 s Cloudflare DNS grace** — `UrlPublicaSirvePortalAsync` espera la propagación DNS de los subdominios nuevos `*.trycloudflare.com`. / New `*.trycloudflare.com` subdomains get propagation time.
- **Protección `dns-pendiente` / `dns-pendiente` protection** — en Cloudflare, mientras el proceso `cloudflared` siga vivo, `dns-pendiente` ya no cuenta como fallo (aviso en `tunnel.log` cada 60 s) en `P2PTunnelManager`, `SupervisorRotacion` y la validación/vigilancia WebNodo de `MainWindow.Red.cs`; la muerte del proceso, el `429` y los fallos no-DNS (timeout, 5xx…) siguen relanzando/rotando. / While cloudflared is alive, `dns-pendiente` no longer counts as a failure in P2PTunnelManager, SupervisorRotacion and the WebNodo validation/watch; process death, 429 and non-DNS failures still relaunch/rotate.
- **La isla ya no «desaparece» / Island no longer "disappears"** — el anfitrión Godot ya no escribía su IP LAN en `session_host.txt` (`ChunkManager.gd` escribe solo `_mi_url`); `ComprobarHostMigrado` ignora loopback/IP LAN propia y adopta el propio túnel; `GuardarP2PSessionConfig` (`ResolverDestinoSesion`) guarda anfitrión local sin destino remoto (`esCliente:false, rolEfectivo:"servidor_local"`) en vez de `cliente_remoto` hacia sí mismo; `IniciarGodotMain` toma la rama anfitrión si la invitación pendiente es el propio túnel; `TryParseConnectionTarget` acepta `ws://`/`wss://`; `LimpiarHistorialSesion` borra también `session_host.txt` y el `p2p_session.json` del proyecto Godot. Tests nuevos `HostPropioSesionTests` (11). / Full host-self fix so the island is created reliably.

## Cómo probarlo / How to test it

**ES**

1. **Autopruebas del ejecutable** (PowerShell/cmd en la carpeta del exe):
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --update-selftest` → **4/4 OK**, salida 0 (OTA fail-closed, digest, truncado, descarga válida).
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --seguridad-selftest` → **25/25 OK** si se ejecuta con el nombre interno del ensamblado (`DAOLCDMWoldVirtualP2P3Dv2.9.12.6.exe`). Con el nombre publicado `WoldVirtualP2P3Dv2.9.12.6.exe` aparecen 2 fallos **de línea base 2.9.12.3** (ambientales, no regresión): `ZeroTrust_PathTraversal_Rechazo` y `ZeroTrust_Argumentos_SinSupresion`.
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --webnodo-selftest` → **21 líneas, 0 fallos** con el nombre interno; con el nombre publicado, 1 fallo de línea base: `binario del visor localizable…` (el binario se renombra al nombre del asset).
2. **Arranque normal:** doble clic en `WoldVirtualP2P3Dv2.9.12.6.exe`. Debe extraer el runtime en `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.12.6\` y abrir el visor con el mundo; al crear la isla, esta **debe aparecer** (no quedarse en la pantalla de carga).
3. **Portal WebNodo y túnel:** con la sesión iniciada, abrir la dirección que muestra la app (`https://…trycloudflare.com`). El portal debe servirse (portada + descarga); en `tunnel.log` no deben verse bucles de relanzamiento con URLs nuevas (solo avisos `dns-pendiente` cada 60 s como máximo mientras `cloudflared` viva).
4. **Cadena efímera (2–3 equipos o instancias):** el usuario 1 crea su isla y su túnel; el usuario 2 abre la invitación del usuario 1 (`https://…trycloudflare.com/?invitacion=…`), se conecta al túnel del usuario 1, crea el suyo y lanza su señal; el usuario 3 se conecta al del usuario 2. Cada eslabón debe encadenar el hash del anterior y verificar la firma P-256.
5. **Sesión sin historial:** anotar el `nodo_id` de la sesión y cerrar sesión desde la app. Comprobar que **no** existen: `%USERPROFILE%\.cloudflared`, `%LOCALAPPDATA%\WoldVirtualP2P3D\user\p2p_session.json`, `%APPDATA%\Godot\app_userdata\WoldVirtualP2P3D\p2p_session.json` ni `session_host.txt`; la siguiente sesión debe usar un `nodo_id` **nuevo**.
6. **Servidor C# unificado (opcional):** descomprimir `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` y ejecutar `WoldVirtualP2P3D.ServidorUnificado.exe` (junto a `puente/`). Comprobar `http://127.0.0.1:8765/api/health` → `ok:true`, `version:"2.9.12.6"`; `GET http://127.0.0.1:8765/` → 200 con 12 módulos; `GET /api/cadena/estado` y `GET /api/cadena/verificar` válidos (`WVP_PORT` cambia el puerto; `WVP_SERVIDOR_URL` es la URL que usa el visor).
7. **OTA:** desde una versión anterior (p. ej. 2.9.12.5) buscar actualización: debe anunciar `WoldVirtualP2P3Dv2.9.12.6.exe` (tag `WoldVirtualP2P3Dv2.9.12.6`, versión 2.9.12.6) y verificar el digest antes de instalar.

**EN**

1. **Executable self-tests** (PowerShell/cmd in the exe folder):
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --update-selftest` → **4/4 OK**, exit 0 (OTA fail-closed, digest, truncated download, valid download).
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --seguridad-selftest` → **25/25 OK** when run with the internal assembly name (`DAOLCDMWoldVirtualP2P3Dv2.9.12.6.exe`). With the published name `WoldVirtualP2P3Dv2.9.12.6.exe` two **2.9.12.3 baseline** failures show up (environmental, not regressions): `ZeroTrust_PathTraversal_Rechazo` and `ZeroTrust_Argumentos_SinSupresion`.
   - `.\WoldVirtualP2P3Dv2.9.12.6.exe --webnodo-selftest` → **21 lines, 0 failures** with the internal name; with the published name, 1 baseline failure: `binario del visor localizable…` (the binary is renamed to the asset name).
2. **Normal start:** double-click `WoldVirtualP2P3Dv2.9.12.6.exe`. It must extract the runtime to `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.12.6\` and open the viewer with the world; when creating the island, it **must appear** (not stuck on the loading screen).
3. **WebNodo portal and tunnel:** with the session started, open the address the app shows (`https://…trycloudflare.com`). The portal must be served (landing page + download); `tunnel.log` must not show relaunch loops with new URLs (only `dns-pendiente` notices every 60 s at most while `cloudflared` is alive).
4. **Ephemeral chain (2–3 machines or instances):** user 1 creates the island and its tunnel; user 2 opens user 1's invite (`https://…trycloudflare.com/?invitacion=…`), connects to user 1's tunnel, creates its own and publishes its signal; user 3 connects to user 2's. Each link must chain the previous hash and verify the P-256 signature.
5. **History-free session:** note the session's `nodo_id` and close the session from the app. Check that these do **not** exist: `%USERPROFILE%\.cloudflared`, `%LOCALAPPDATA%\WoldVirtualP2P3D\user\p2p_session.json`, `%APPDATA%\Godot\app_userdata\WoldVirtualP2P3D\p2p_session.json` or `session_host.txt`; the next session must use a **new** `nodo_id`.
6. **Unified C# server (optional):** unzip `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` and run `WoldVirtualP2P3D.ServidorUnificado.exe` (next to `puente/`). Check `http://127.0.0.1:8765/api/health` → `ok:true`, `version:"2.9.12.6"`; `GET http://127.0.0.1:8765/` → 200 with 12 modules; `GET /api/cadena/estado` and `GET /api/cadena/verificar` valid (`WVP_PORT` changes the port; `WVP_SERVIDOR_URL` is the URL the viewer uses).
7. **OTA:** from an older version (e.g. 2.9.12.5) check for updates: it must announce `WoldVirtualP2P3Dv2.9.12.6.exe` (tag `WoldVirtualP2P3Dv2.9.12.6`, version 2.9.12.6) and verify the digest before installing.

## Assets de esta release / Release assets

| Asset | Tamaño / Size | SHA-256 |
|---|---:|---|
| `WoldVirtualP2P3Dv2.9.12.6.exe` | 828 472 800 B | `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68` |
| `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` | 41 697 272 B | `bd1cf0747d32786bf0939a466471cfcb377e22116491570d4ea7efeba634dc99` |
| `release.json` | 668 B | `1ec7eb713edc8fbf35662059cd370ec2fb63536c351b2e89fbd684396503e4f5` |
| `SHA256SUMS` | 292 B | (huellas de los 3 anteriores / hashes of the 3 above) |

- `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` contiene `WoldVirtualP2P3D.ServidorUnificado.exe` (96 717 478 B, SHA-256 `cafadb7d53da2bc7557bd1c331f6e0cae7a45db1a7662af03600ebb5a59242bd`), `puente/puente_python.py` y `LEEME_SERVIDOR.txt`.
- `WoldVirtualP2P3Dv2.9.12.6.exe`: PE `FileVersion`/`ProductVersion` `2.9.12.6`, `ProductName`/`OriginalFilename` `DAOLCDMWoldVirtualP2P3Dv2.9.12.6`/`.dll`, `CompanyName` `WoldVirtualP2P3D`.
- `release.json` apunta al tag real `WoldVirtualP2P3Dv2.9.12.6` (esquema `{tag_name, name, version, assets[]}` que leen el WebNodo y el OTA).

## Recursos embebidos verificados en el exe / Embedded resources verified inside the exe

| Recurso / Resource | Tamaño / Size | SHA-256 |
|---|---:|---|
| `Visor3D.wvp3d.pck` (PCK oficial `pckof`) | 517 086 644 B | `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c` |
| `Visor3D.lucia_runtime.zip` (runtime LucIA, 2160 entradas) | 59 844 384 B | `703d112fe370e03b74969b86d5cfde1d00d21678792ef4cc15b948ed465f78e9` |
| `Visor3D.godot_exe.zip` (Godot 4.7.2) | 86 155 888 B | `ef472613f249c1123f17655417aeade55a628c59994be0c4befd508bb9ca6137` |
| `Visor3D.constructor_godot.zip` | 3 355 B | `dff13c8968dc6b22b2b07a06f2979e14ee3ec66cf9a7fc3e3463e7e87d495f40` |
| `Visor3D.Assets.logo_inicio.png`, `Visor3D.Seguridad.bip39-english.txt` | — | presentes / present |
| `Visor3D.actualizacion_volatil.zip` | — | omitido / omitted (`OmitirPaqueteVolatil=true`) |

## Verificación realizada / Verification performed

- `dotnet publish` Release `win-x64` self-contained single-file → 0 errores / 0 errors (18 advertencias preexistentes).
- Suite C#: **261/262**; único fallo `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, preexistente/ambiental con `SkipGodotAssets=true`. Filtradas de túneles/WebNodo/cadena/sesión: **116/116**. Tests nuevos de esta versión: `HostPropioSesionTests` (11), `EstadoSesionTunelTests` (3), `CadenaEfimeraTests` (5), `RotacionTunelesTests` (4 nuevos).
- Servidor unificado: `pruebas/verificar_servidor.py` **157/157**; prueba de humo del exe publicado: `GET /` 200 (`version 2.9.12.6`, 12 módulos), `/api/health` `ok:true`, `/api/cadena/estado` y `/api/cadena/verificar` válidos.
- Autopruebas del exe: `--update-selftest` 4/4 (exit 0), `--seguridad-selftest` 25/25 (exit 0), `--webnodo-selftest` 0 fallos (exit 0) con el nombre interno; con el nombre publicado solo los 3 fallos ambientales de la línea base 2.9.12.3.
- **Honestidad / Honesty:** el arreglo GDScript (`ChunkManager.gd`) no se ejecutó en el motor Godot durante la compilación (no hay Godot dentro de `src`) y el flujo de UI no se probó a mano; las pruebas anteriores son de compilación, unitarias y autopruebas. La prueba de extremo a extremo en UI y entre dos equipos queda del lado del responsable (los pasos de arriba son la guía). / The GDScript fix was not run in the Godot engine at build time and the UI flow was not manually tested; compile, unit and selftests were run. End-to-end UI and two-machine testing is left to the owner (the steps above are the guide).

## Metadatos y base / Metadata and base

- Tag / release: `WoldVirtualP2P3Dv2.9.12.6` (marcada como **Latest**)
- Rama / Branch: `DevQoderIA`
- Commit base / Base commit: `bd003c869e3c79e4f4c3bc212232abff499e752d` (código validado en `90afe8bf`/`eb1af1b7`; `bd003c86` solo alinea la documentación y `release.json` al tag real)
- Notas completas / Full change notes: `VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/NOTAS_DE_CAMBIO_v2.9.12.6.md` y `README.md`
- Los assets del respaldo *«separa el polvo de la paja»* del 30-12 siguen en la release `v2.9.12.5` (no se movieron). / The 30-12 *"separate dust from straw"* backup assets remain on release `v2.9.12.5` (untouched).

## Respaldo de la jornada / Day backup (30-12-2026)

Copia de seguridad de todo lo desarrollado hoy en `DevQoderIA`, subida a esta release y verificada por digest antes de la limpieza local (el staging se retiró tras verificar):

| Asset de respaldo / Backup asset | Contenido / Contents |
|---|---|
| `Respaldo_DevQoderIA_2026-12-30_fuente_v2.9.12.6.zip` | Contenido final de los 64 ficheros añadidos/modificados hoy en `TLLDCD/src` (C# visor, RedP2P, servidor unificado, Python PSNRL, tests, docs, `release.json`/`SHA256SUMS`) + `git_log_today.txt` + `README_RESPALDO.txt` |
| `Respaldo_DevQoderIA_2026-12-30_builds_v2.9.12.6_part01..03.zip` | Salidas de compilación de hoy (3.374.480.096 B, 1800 ficheros): `HerraMientas/{bin,obj}`, `Tests/{bin,obj}`, `Servidor.Tests/{bin,obj}`, `VSC#/servidor/{bin,obj}`, `.pytest_cache` y el servidor suelto `WoldVirtualServidorUnificado_v2.9.12.6.exe` (idéntico byte a byte al `.exe` interior del zip portable) |
| `Respaldo_DevQoderIA_2026-12-30_MANIFIESTO.tsv` | Grupo, bytes, SHA-256 y ruta relativa de cada fichero respaldado |
| `Respaldo_DevQoderIA_2026-12-30_SHA256SUMS.txt` | SHA-256 y tamaño de las partes y metadatos del respaldo |
| `Respaldo_DevQoderIA_2026-12-30_RESUMEN.json` | Resumen de la jornada, commit, tag y totales |

Tras verificar la subida se hizo la limpieza local (rutas exactas respaldadas): se borraron los `bin/`/`obj/` regenerados hoy, `.pytest_cache` y los binarios ya publicados en esta release. Los hashes definitivos de las partes están en `RESUMEN.json` / `SHA256SUMS.txt`.
