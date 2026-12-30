# `WoldVirtualP2P3Dv2.9.12.6/` — paquete de release (publicado 30-12-2026)

Carpeta de staging creada el **30-12-2026** en la rama `DevQoderIA` con todo lo necesario para
incorporar a **WoldVirtualP2P3D v2.9.12.6** lo desarrollado hoy (F7 servidor C# unificado, F8 cadena
efímera de túneles, solo Cloudflare Quick Tunnel, sesión sin historial/cloudflared efímero, PSNRL
efímero).

> **PUBLICADO el 30-12-2026** con autorización expresa del responsable en la release **`WoldVirtualP2P3Dv2.9.12.6`**
> (https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6) junto con el respaldo de la
> jornada. Los binarios locales de esta carpeta se subieron como assets, se verificaron por digest contra
> `SHA256SUMS` y se retiraron del disco en la limpieza posterior (re-descargables de la release).

Detalle de cambios y verificación: [`NOTAS_DE_CAMBIO_v2.9.12.6.md`](NOTAS_DE_CAMBIO_v2.9.12.6.md).

## Contenido

| Fichero | Tamaño | SHA-256 | En Git |
|---|---|---|---|
| `WoldVirtualP2P3Dv2.9.12.6.exe` | 828 472 800 B | `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68` | ignorado (`*.exe`) |
| `WoldVirtualServidorUnificado_v2.9.12.6.exe` | 96 717 478 B | `cafadb7d53da2bc7557bd1c331f6e0cae7a45db1a7662af03600ebb5a59242bd` | ignorado (`*.exe`) |
| `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` | 41 697 272 B | `bd1cf0747d32786bf0939a466471cfcb377e22116491570d4ea7efeba634dc99` | ignorado (`*.zip`) |
| `release.json` | 668 B | `1ec7eb713edc8fbf35662059cd370ec2fb63536c351b2e89fbd684396503e4f5` | ignorado (`**/release.json`) |
| `SHA256SUMS` | 292 B | — | ignorado (`**/SHA256SUMS`) |
| `NOTAS_DE_CAMBIO_v2.9.12.6.md` | — | — | versionado |
| `README.md` (este) | — | — | versionado |

- El `.zip` portable del servidor contiene `WoldVirtualP2P3D.ServidorUnificado.exe`,
  `puente/puente_python.py` y `LEEME_SERVIDOR.txt`.
- El servidor suelto `WoldVirtualServidorUnificado_v2.9.12.6.exe` está pensado para ejecutarse desde
  esta carpeta dentro del árbol: resuelve solo `src` subiendo por los ancestros (`VERSION.json` +
  `STM_BKCH/stm_bkch1/servidor_oficial.py`) y el Python del entorno (`.dev/venv`). Escucha en
  `http://0.0.0.0:8765` (`WVP_PORT`), que es la URL por defecto que usa el visor para la cadena
  (`WVP_SERVIDOR_URL` la cambia).

## Cómo probar en local

1. Arranca el servidor: `WoldVirtualServidorUnificado_v2.9.12.6.exe` (doble clic). Comprueba
   `http://127.0.0.1:8765/api/health` → `ok:true`, `version:"2.9.12.6"` y
   `http://127.0.0.1:8765/api/cadena/estado`.
2. Arranca el visor: `WoldVirtualP2P3Dv2.9.12.6.exe`.
3. Prueba la cadena con dos equipos/instancias: usuario 2 abre la invitación del túnel de usuario 1
   (`https://…trycloudflare.com/?invitacion=…`); al cerrar sesión no debe quedar rastro en
   `%USERPROFILE%\.cloudflared`, `%LOCALAPPDATA%\WoldVirtualP2P3D\user\p2p_session.json` ni
   `%APPDATA%\Godot\app_userdata\WoldVirtualP2P3D\p2p_session.json`, y la siguiente sesión usa un
   `nodo_id` nuevo.

## Construcción y verificación ya realizada

- `dotnet publish` Release `win-x64` self-contained single-file (`PublishSingleFile=true`,
  `PublishTrimmed=false`, `EnableCompressionInSingleFile=false`,
  `IncludeNativeLibrariesForSelfExtract=true`), versión por MSBuild `2.9.12.6` (sin tocar
  `src/VERSION.json`, que sigue `2.9.12`), `OmitirPaqueteVolatil=true`,
  `MundoPckPath=Actualizaciones/WoldVirtual3DP2P_pckof.pck`,
  `LuciaRuntimePath=<lucia_runtime.zip 703d112f…>`. Resultado: 0 errores, 18 advertencias
  preexistentes.
- Metadatos PE del visor: `FileVersion 2.9.12.6`, `ProductVersion 2.9.12.6`,
  `ProductName/OriginalFilename DAOLCDMWoldVirtualP2P3Dv2.9.12.6(.dll)`, `CompanyName WoldVirtualP2P3D`.
- Recursos embebidos comprobados por hash dentro del exe: `Visor3D.wvp3d.pck` `6ad8f0e6…`
  (517 086 644 B, = PCK oficial `pckof`), `Visor3D.lucia_runtime.zip` `703d112f…` (59 844 384 B,
  2160 entradas), `Visor3D.godot_exe.zip` `ef472613…`, `Visor3D.constructor_godot.zip` `dff13c89…`,
  logo y BIP39; sin `Visor3D.actualizacion_volatil.zip` (no hay blob de 432 MB).
- Autopruebas del exe publicado (ejecutado como `DAOLCDMWoldVirtualP2P3Dv2.9.12.6.exe`):
  `--update-selftest` 4/4 OK (exit 0); `--seguridad-selftest` 25/25 OK (exit 0);
  `--webnodo-selftest` 21 líneas, 0 fallos (exit 0). Al ejecutarlo renombrado a
  `WoldVirtualP2P3Dv2.9.12.6.exe` dentro de esta carpeta vuelven los 3 fallos ambientales de la
  línea base `2.9.12.3` (`ZeroTrust_PathTraversal_Rechazo`, `ZeroTrust_Argumentos_SinSupresion`,
  `binario del visor localizable…`), preexistentes y no regresiones.
- **Recompilación (30-12, tras las primeras pruebas del dueño):** el exe se reconstruyó con dos
  arreglos de runtime — el portal WebNodo ya no lanza 500 a los health-check `HEAD` de los túneles
  (antes respondían con `ProtocolViolationException` y el vigilante marcaba `servidor-500` y rotaba
  el túnel) y `UrlPublicaSirvePortalAsync` da ~45 s de margen de propagación DNS a los subdominios
  nuevos `*.trycloudflare.com` antes de descartar el proveedor.
- **Recompilación (30-12, 2.ª pasada):** `P2PTunnelManager` (RedP2P) ya no entra en bucle cuando el
  health-check de Cloudflare devuelve `dns-pendiente`: mientras el proceso de `cloudflared` siga vivo,
  el subdominio nuevo se sigue esperando (aviso en `tunnel.log` cada 60 s) en lugar de relanzar el
  túnel cada ~90 s con una URL nueva; la muerte del proceso, el `429` y los fallos no-DNS (timeout,
  5xx…) siguen relanzando. Tests nuevos: `Gestor_cloudflare_dns_pendiente_no_relanza_el_tunel` y
  `Gestor_cloudflare_fallos_http_reales_si_relanzan_el_tunel` (suite filtrada WebNodo/Túnel/Rotación
  **79/79**). Solo afecta al visor; el servidor unificado no compila `P2PTunnelManager.cs`.
- **Recompilación (30-12, 3.ª pasada):** la misma protección de `dns-pendiente` se aplica a
  `SupervisorRotacion` (`SaludInicialConGraciaAsync` y `VigilarAsync`: en Cloudflare, `dns-pendiente` no
  descarta el túnel ni suma fallos mientras el proceso viva; aviso cada 60 s; la muerte del proceso, el
  `429` y los fallos no-DNS siguen rotando) y a la validación del WebNodo en `MainWindow.Red.cs`
  (`UrlPublicaSirvePortalAsync` y `VigilarSaludTunelWebNodoAsync`, con la misma regla). Tests nuevos:
  `Supervisor_cloudflare_dns_pendiente_tras_publicar_no_relanza_el_tunel` y
  `Supervisor_cloudflare_dns_pendiente_inicial_reintenta_y_solo_rota_si_muere_el_proceso` (suite filtrada
  WebNodo/Túnel/Rotación **81/81**). Solo visor; servidor unificado sin cambios.
- **Recompilación (30-12, isla ausente):** «sigue desapareciendo la isla en lugar de crearse». El anfitrión
  Godot escribía su IP LAN en `session_host.txt`; `ComprobarHostMigrado` la adoptaba como anfitrión ajeno y
  `GuardarP2PSessionConfig` guardaba `p2p_session.json` como `cliente_remoto` hacia la propia IP, así que
  el siguiente arranque de Godot fallaba como cliente explícito sin degradar a servidor local. Arreglo:
  `ChunkManager.gd` escribe solo `_mi_url`; `ComprobarHostMigrado` ignora loopback/IP LAN propia y adopta
  el propio túnel; `ResolverDestinoSesion` en `GuardarP2PSessionConfig` guarda anfitrión local sin destino
  remoto real; `IniciarGodotMain` rama anfitrión si la invitación pendiente es el propio túnel;
  `TryParseConnectionTarget` acepta `ws://`/`wss://`; `LimpiarHistorialSesion` borra también
  `session_host.txt` y el `p2p_session.json` del proyecto Godot. Tests nuevos
  `Tests/HostPropioSesionTests.cs` (11); filtradas **116/116**, suite completa **261/262** (único fallo:
  `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, preexistente con `SkipGodotAssets=true`).
  GDScript no ejecutado en motor (no hay Godot en `src`); UI no probada a mano.
- Servidor unificado publicado (single-file): prueba de humo aislada OK (`/` 200 `version 2.9.12.6`
  con 12 módulos, `/api/health ok:true`, `/api/cadena/estado` y `/api/cadena/verificar` válidos).

## Insumos usados

| Insumo | Origen | SHA-256 |
|---|---|---|
| PCK oficial | `Actualizaciones/WoldVirtual3DP2P_pckof.pck` (referencia del dueño; idéntico a `VSC#/WoldVirtual3DP2P_pckof.pck`) | `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c` |
| `lucia_runtime.zip` | Extraído íntegro del exe de referencia local `2.9.12.3` (copia en `CONTRUCCION/CelebroLC/STMPY/.../Actualizaciones/WoldVirtualP2P3Dv2.9.12.3.exe`); es el runtime `703d112f…` de 2.9.12.4/2.9.12.5, con `src/STM_BKCH/stm_bkch1/servidor_oficial.py`. El runtime del exe de referencia `Actualizaciones/WoldVirtualP2P3Dv2.9.7.exe` es anterior (2107 entradas, sin `servidor_oficial.py`) y no se usó para embeber. En la recompilación final (isla ausente) se re-extrajo del recurso `Visor3D.lucia_runtime.zip` del propio exe local `2.9.12.6`: mismo hash `703d112f…` | `703d112fe370e03b74969b86d5cfde1d00d21678792ef4cc15b948ed465f78e9` |
| `godot_exe.zip` | `Visor3Ddesarrollo/CopiaDeSeguridad/godot_exe.zip` | `ef472613f249c1123f17655417aeade55a628c59994be0c4befd508bb9ca6137` |
| `constructor_godot.zip` | `Visor3Ddesarrollo/CopiaDeSeguridad/constructor_godot.zip` | `dff13c8968dc6b22b2b07a06f2979e14ee3ec66cf9a7fc3e3463e7e87d495f40` |

## Publicación (30-12-2026)

Ejecutada con autorización expresa del responsable: release **`WoldVirtualP2P3Dv2.9.12.6`** (tag y título
`WoldVirtualP2P3Dv2.9.12.6`) con cuerpo bilingüe ES+EN (qué hace el visor y cómo probarlo), assets
`WoldVirtualP2P3Dv2.9.12.6.exe`, `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip`, `release.json` y
`SHA256SUMS` (digest remoto verificado contra `SHA256SUMS`), más el respaldo de la jornada
(`Respaldo_DevQoderIA_2026-12-30_*`: fuente, builds, manifiesto, huellas y resumen). `release.json` se
actualizó al tag real (`WoldVirtualP2P3Dv2.9.12.6`); el servidor suelto
`WoldVirtualServidorUnificado_v2.9.12.6.exe` (idéntico byte a byte al `.exe` interior del `.zip`) va dentro
del respaldo de builds y no como asset (evita que el OTA elija un segundo `.exe` con la misma versión).
Los 7 assets del respaldo se verificaron en remoto (nombre, tamaño y digest `sha256` frente a
`Respaldo_DevQoderIA_2026-12-30_SHA256SUMS.txt`; el propio fichero de sumas, `f06904fb…`). Solo después
se limpió el disco: builds (`bin/`/`obj/` de HerraMientas, Tests, Servidor.Tests y servidor; `.pytest_cache`;
`__pycache__`), los tres binarios del paquete y los directorios de staging (`_release_20261230`,
`_respaldo_20261230_zip`) → 7 773 272 556 B liberados; se conservan notas, README, `release.json` y
`SHA256SUMS`.

## English summary

Staging folder for **WoldVirtualP2P3D v2.9.12.6**, **published on 2026-12-30** as release
**`WoldVirtualP2P3Dv2.9.12.6`** with the owner's explicit approval (bilingual ES+EN notes, assets verified
by digest against `SHA256SUMS`, plus the day's backup `Respaldo_DevQoderIA_2026-12-30_*`; local binaries
were removed after the verified upload and are re-downloadable from the release). Contains the
self-contained single-file visor exe (828 472 800 B, SHA-256
`7def6b65…`, PE 2.9.12.6; rebuilt four times after the owner's tests: WebNodo `HEAD` health-check
fix, Cloudflare Quick Tunnel DNS grace window, RedP2P `P2PTunnelManager` no longer relaunching
the tunnel in a loop while Cloudflare reports `dns-pendiente` and the process is alive, the same
`dns-pendiente` protection applied to `SupervisorRotacion` and to the WebNodo validation/watch in
`MainWindow.Red.cs`, and the "island disappears instead of being created" fix: the Godot host no
longer writes its LAN IP to `session_host.txt`, `ComprobarHostMigrado` ignores loopback/own LAN IP
and adopts its own public tunnel, `GuardarP2PSessionConfig` (`ResolverDestinoSesion`) no longer saves
the host as `cliente_remoto` toward itself, `IniciarGodotMain` takes the host branch when the pending
invite resolves to its own tunnel, `TryParseConnectionTarget` accepts `ws://`/`wss://`, and
`LimpiarHistorialSesion` purges Godot `session_host.txt` and the project-dir `p2p_session.json`) built from
`DevQoderIA` with
today's unified C# server (F7), ephemeral
tunnel chain (F8), Cloudflare-only tunnels, ephemeral `cloudflared` session profiles with purge on
session close, and ephemeral PSNRL weights; the official `pckof` PCK (`6ad8f0e6…`) and the
`lucia_runtime.zip` `703d112f…` are embedded and hash-verified. Also ships the published unified
server (loose exe + portable zip) with a green isolated smoke test. Selftests run unrenamed are
green (25/25 security, 0 webnodo failures); run renamed in this folder they reproduce only the 3
pre-existing 2.9.12.3 environmental failures.
