# Notas de cambio — WoldVirtualP2P3D v2.9.12.6 (30-12-2026)

> **Estado:** **publicada el 30-12-2026** en la release `WoldVirtualP2P3Dv2.9.12.6` con autorización expresa del responsable (https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6); el exe del asset es el de la 5.ª pasada (`7def6b65…`).
> **Rama:** `DevQoderIA` · **PCK:** `WoldVirtual3DP2P_pckof.pck` oficial (517 086 644 B, SHA-256 `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c`).

## Qué incorpora (todo lo desarrollado el 30-12-2026)

| Área | Cambio | Dónde |
|---|---|---|
| **F7 · Servidor C# unificado** | Nuevo servidor `WoldVirtualP2P3D.ServidorUnificado` que cablea Python y C#: blockchain local, DAO/presencia, sesiones P2P, túnel efímero, puente de archivos IPC, LucIA (`LuciaModule`/`PuenteLuciaCliente`), blockchain oficial, PSNRL, orquestador, configuración de red, relay de chat y cadena efímera. `GET /`, `GET /api/health`, `GET /api/cadena/estado|eslabones|cabeza|verificar`, `POST /api/cadena/eslabon|reiniciar`. | `VSC#/servidor/` · verificado con `pruebas/verificar_servidor.py` (**157/157**) |
| **F8 · Cadena efímera de túneles (WVP-CADENA-V1)** | Usuario 1 crea su túnel y lanza su señal (génesis); usuario 2 se conecta al túnel del usuario 1, crea el suyo y lanza su señal; usuario 3 se conecta al del usuario 2, y así sucesivamente. Cada eslabón queda encadenado al hash anterior y firmado/verificado con ECDSA P-256 (`SenalTunelPublicada`, `CadenaEfimera`, `RedP2PServicio.ConectarAlTunelPadreAsync`/`LanzarSenalAsync`, `CadenaEfimeraModule`). | `RedP2P/CadenaEfimera.cs`, `RedP2P/SenalTunel.cs`, `RedP2P/RedP2PServicio.cs`, `VSC#/servidor/Modulos/Cadena/` |
| **Solo Cloudflare Quick Tunnel** | El catálogo de proveedores queda fijado a Cloudflare (`CatalogoProveedoresTunel.ObtenerSoloCloudflare()`, `soloCloudflare: true` en `RedP2PServicio` y `P2PWebNode`). | `RedP2P/CatalogoProveedoresTunel.cs`, `RedP2P/RedP2PServicio.cs`, `p2pipfsCS/P2PWebNode.cs` |
| **Sesión sin historial (cloudflared efímero)** | Cada sesión usa un perfil cloudflared aislado (`EstadoSesionTunel.AplicarPerfilEfimero`: `HOME`/`USERPROFILE`/`APPDATA`/`LOCALAPPDATA` redirigidos a una carpeta temporal por sesión). Al cerrar sesión (`RedP2PServicio.Dispose`, `P2PWebNode.Stop`, `MainWindow` `Closing` y `MostrarPantallaBienvenida`) se purga: carpeta cf-sesion, `.cloudflared`, registro de PID de túneles, `canal_local`, `p2p_session.json` (perfil local y Godot) y se rota la identidad del nodo (`IdentidadNodo.OlvidarCompartida`). El binario `cloudflared.exe` y el resto del perfil no se tocan. | `RedP2P/Tuneles/EstadoSesionTunel.cs`, `RedP2P/SenalTunel.cs`, `RedP2P/TunnelProcessRegistry.cs`, `RedP2P/P2PTunnelManager.cs`, `RedP2P/Tuneles/GestorProcesosTunel.cs`, `p2pipfsCS/EphemeralTunnelRunner.cs`, `p2pipfsCS/P2PWebNode.cs`, `HerraMientas/MainWindow.xaml.cs` |
| **PSNRL efímero y limpieza** | Pesos neuronales de sesión efímeros (volcado a RAM/VRAM + informe `.md` al cerrar) y adelgazamiento del árbol (respaldo en release v2.9.12.5). | `STM_CH/STM_herramientas/pesos_efimeros.py`, `STM_CH/PSNRL/` |
| **Pruebas** | `EstadoSesionTunelTests` (3), `CadenaEfimeraTests` (5, con `[Collection("Tuneles")]`), `CatalogoTunelesTests`, `RotacionTunelesTests`… Suite C#: **240/241** (el único fallo, `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, es ambiental con `SkipGodotAssets=true` y también falla aislado). Filtradas de túneles/cadena/sesión: **60/60**. | `VSC#/Visor3Ddesarrollo/Tests/` |

### Recompilación 30-12 (segunda pasada, tras las primeras pruebas del dueño)

Tras probar el primer exe, el dueño reportó que el visor arrancó pero el túnel quedaba «inestable»
(se quedaba en el cielo tras crear la isla). Diagnóstico y arreglos en `DevQoderIA` (commit `245d45b4`):

| Síntoma | Causa | Arreglo |
|---|---|---|
| `WebNodo: error procesando la petición :: ProtocolViolationException: Bytes to be written to the stream exceed the Content-Length bytes size specified.` en cada health-check; túnel marcado `servidor-500` y rotado tras 3 fallos | `System.Net.HttpListener` fuerza `Content-Length` a 0 en peticiones `HEAD`; `WebNodoService` escribía el cuerpo igualmente (portada, `/api/info`, `/api/p2p-status`, `/descargar`, 403, 429) y la respuesta acababa en 500 | `WebNodoService.cs`: bandera `esHead` y escritura del cuerpo solo si no es `HEAD` (se conserva la longitud anunciada); `Responder429Async(..., bool esHead)` |
| Cloudflare Quick Tunnel descartado a los ~13 s («URL pública no accesible») aunque el túnel era válido | El subdominio recién creado `*.trycloudflare.com` tarda en resolver en DNS local y `UrlPublicaSirvePortalAsync` solo hacía 3 intentos rápidos | `MainWindow.Red.cs`: para `*.trycloudflare.com` se espera hasta ~45 s (intentos cada 2 s, timeout 8 s por intento); el resto de proveedores mantiene 3 intentos |

Verificación de la segunda pasada: `dotnet build` 0 errores; `dotnet test` filtrado WebNodo/Túnel/Rotación **77/77**;
recursos embebidos re-verificados por hash en el exe nuevo (PCK `6ad8f0e6…`, LucIA `703d112f…` re-extraído del exe
2.9.12.3 con `testzip` OK y 2160 entradas, `godot_exe.zip` `ef472613…`, `constructor_godot.zip` `dff13c89…`).
En la misma sesión se corrigió además el bloqueo de arranque de `STM_DEF` (imports del cargador retirado
reintroducidos por un merge; commit `2d224ee7`) y se regeneró la caché local `.godot/global_script_class_cache.cfg`
(ignorada por git) que causaba errores de parseo de `ChunkManager`/`TeleportManager` tras el merge.

### Recompilación 30-12 (tercera pasada: bucle `dns-pendiente` de RedP2P)

`tunnel.log` de la misma sesión mostraba un bucle en `[P2PTunnel]`: URL de Cloudflare publicada y, a los
~92 s, `Health-check sin respuesta 3/3 … (dns-pendiente)` → `URL sin respuesta 3 veces; se relanzará el túnel`,
tres veces seguidas con tres subdominios distintos (más un `429 [10000] Tunnelstore request failed` al aprovisionar).

| Síntoma | Causa | Arreglo |
|---|---|---|
| Recién publicado el túnel Cloudflare, `dns-pendiente` a los +52/+72/+92 s y relanzamiento en bucle cada ~90 s | En `P2PTunnelManager.VigilarSaludAsync` la gracia de DNS caducaba a los 45 s desde la publicación; el subdominio nuevo `*.trycloudflare.com` aún no propagaba (o quedaba en caché negativa del resolutor local) y cada relanzamiento creaba otro subdominio con el mismo retraso, gastaba cuota de aprovisionamiento (429) y cambiaba la URL publicada | `RedP2P/P2PTunnelManager.cs`: en Cloudflare, `dns-pendiente` no cuenta como fallo mientras el proceso siga vivo; se sigue comprobando cada 20 s con un aviso en `tunnel.log` cada 60 s. La muerte del proceso, el `429` y los fallos no-DNS (timeout, 5xx…) siguen relanzando/rotando igual. `HealthGraciaDnsSeg` se sustituye por `HealthAvisoDnsSeg = 60` |

Tests nuevos en `Tests/RotacionTunelesTests.cs`: `Gestor_cloudflare_dns_pendiente_no_relanza_el_tunel` (más de
`HealthFallosMax` comprobaciones en `dns-pendiente` → una sola URL, sin `TunnelMuerto`, sin fallos en el rotador) y
`Gestor_cloudflare_fallos_http_reales_si_relanzan_el_tunel` (502 → relanza y suma 1 fallo). `dotnet test` filtrado
WebNodo/Túnel/Rotación **79/79**. `SupervisorRotacion` no se toca (solo lo usan los tests; en producción el gestor es
`P2PTunnelManager`); el Servidor Unificado no compila `P2PTunnelManager.cs`, así que su exe/zip no cambian.

### Recompilación 30-12 (cuarta pasada: `dns-pendiente` en SupervisorRotacion y WebNodo)

El mismo `dns-pendiente` que hacía relanzar `P2PTunnelManager` en bucle también se trataba como fallo en el
supervisor de rotación (`SupervisorRotacion`, usado por los tests) y en la validación/vigilancia del WebNodo de
`MainWindow.Red.cs`. Se aplica en ambos la misma protección: en Cloudflare, `dns-pendiente` no cuenta como fallo
mientras el proceso del túnel siga vivo.

| Dónde | Antes | Ahora |
|---|---|---|
| `RedP2P/Tuneles/SupervisorRotacion.cs` · `SaludInicialConGraciaAsync` | Gracia acotada a 45 s; al caducar, `health-inicial:dns-pendiente` descartaba el proveedor y rotaba | Mientras el motivo sea `dns-pendiente`, el proceso viva y el proveedor sea Cloudflare, se reintenta (aviso cada 60 s) sin descartar el túnel; si el proceso muere, devuelve el resultado y rota. Espera entre reintentos ajustable en pruebas (`IntervaloGraciaDns`, 5 s por defecto) |
| `RedP2P/Tuneles/SupervisorRotacion.cs` · `VigilarAsync` | `dns-pendiente` sumaba fallos y a los 3 rotaba el proveedor | En Cloudflare no suma fallos mientras el proceso viva (aviso cada 60 s); OK los limpia; 429, muerte del proceso y fallos no-DNS rotan igual |
| `HerraMientas/MainWindow.Red.cs` · `UrlPublicaSirvePortalAsync` | 45 s fijos desde el inicio para `*.trycloudflare.com`; al caducar, «URL pública no accesible» y descarte del proveedor | Mientras la espera sea de DNS (`HostNotFound`/`TryAgain`), el proveedor sea Cloudflare y el proceso viva, se sigue intentando (aviso cada 60 s) y la espera de DNS no consume el margen de 45 s de fallos reales; si el proceso muere, se descarta. Con DNS resuelto pero sin portal se mantiene el margen de 45 s (SSH: 3 intentos) |
| `HerraMientas/MainWindow.Red.cs` · `VigilarSaludTunelWebNodoAsync` | `dns-pendiente` sumaba fallos (`Health-check 1/3…`) y a los 3 mataba el proceso para reconectar (nuevo subdominio → mismo retraso) | En Cloudflare no suma fallos mientras el proceso viva (aviso cada 60 s); 429, muerte del proceso y fallos no-DNS siguen reconectando |

Tests nuevos en `Tests/RotacionTunelesTests.cs`: `Supervisor_cloudflare_dns_pendiente_tras_publicar_no_relanza_el_tunel`
(más de 3 comprobaciones en `dns-pendiente` tras publicar → una sola URL, sin `TunelCaido`, sin fallos en el rotador) y
`Supervisor_cloudflare_dns_pendiente_inicial_reintenta_y_solo_rota_si_muere_el_proceso` (proceso `cmd` real con `ping`
breve: reintenta sin fallos mientras vive y rota con `health-inicial:dns-pendiente` al morir). `dotnet test` filtrado
WebNodo/Túnel/Rotación **81/81**. `MainWindow.Red.cs` compila dentro del visor (métodos privados de red, sin test
unitario); el Servidor Unificado no compila estos archivos, así que su exe/zip no cambian.

### Recompilación 30-12 (quinta pasada: la isla desaparecía en lugar de crearse)

Tras la cuarta pasada el dueño reportó que «sigue desapareciendo la isla en lugar de crearse»: el visor
arrancaba y se quedaba en la pantalla de carga del motor (25 s de timeout) sin isla. Cadena de causa
probada en los logs (`godot.log`, `visor-20261230.log`):

1. El anfitrión Godot (`_iniciar_como_servidor`) escribía `_mi_ip` (su IP LAN, p. ej. `192.168.1.103`) en
   `user://session_host.txt` cuando todavía no había URL de túnel.
2. El C# `ComprobarHostMigrado` (temporizador de 4 s) la adoptaba como anfitrión ajeno:
   `[Migracion] Nuevo anfitrión de sesión: 192.168.1.103`.
3. Cualquier `GuardarP2PSessionConfig()` posterior (eventos `UrlTunnelLista`, reinicio del motor con
   `ReiniciarMotor3D`…) escribía `p2p_session.json` con `peerUrl:"192.168.1.103", esCliente:true,
   rolEfectivo:"cliente_remoto", remoteIp:"192.168.1.103", esPrimerUsuario:false`.
4. El siguiente arranque de Godot leía ese JSON, entraba como `CLIENTE FORZADO / CLIENTE_REMOTO ->
   192.168.1.103`, el WebSocket fallaba (nada escuchando) y el cliente explícito no se degrada a
   servidor local (`_on_connected_fail`): `_iniciar_como_servidor`/`_spawn_island_for_player`/
   `_activar_mi_isla` nunca se ejecutaban.

| Dónde | Antes | Ahora |
|---|---|---|
| `MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd` · `_iniciar_como_servidor`, `_promover_a_servidor`, `_actualizar_mi_url` | `_escribir_host_sesion(_mi_url if not _mi_url.is_empty() else _mi_ip)` | `_escribir_host_sesion(_mi_url)` (si aún no hay URL no escribe nada; el uso de `_mi_ip` en el roster queda igual, fuera de alcance) |
| `HerraMientas/MainWindow.Red.cs` · `ComprobarHostMigrado` | Adoptaba cualquier valor de `session_host.txt`, incluida la propia IP LAN o el propio túnel | Ignora loopback y la IP LAN propia (`EsHostLocalPropio`); si el valor es el propio túnel público (`EsTunelPublicoPropio`) fija `_hostSesionUrl = _urlPublica` (anfitrión) |
| `HerraMientas/MainWindow.Red.cs` · `GuardarP2PSessionConfig` | Escribía `esCliente:true` siempre que hubiera `_hostSesionUrl`, aunque fuese la máquina propia | Nuevo `ResolverDestinoSesion(hostSesionUrl, urlAmigoPendiente, urlPublicaPropia)`: sin destino remoto real guarda `esCliente:false, rolEfectivo:"servidor_local", hostResuelto:"127.0.0.1", remoteIp:""`; una invitación explícita a la propia IP LAN sigue siendo cliente (flujo multinstancia «Usar este nodo»); loopback o el propio túnel → anfitrión |
| `HerraMientas/MainWindow.Red.cs` · `TryParseConnectionTarget` | No reconocía `ws://` / `wss://` | Los quita antes de `woldvirtual://` |
| `HerraMientas/MainWindow.Mundo.cs` · `IniciarGodotMain` | Toda invitación pendiente lanzaba Godot como `--client` | Si la invitación pendiente resuelve al propio túnel público, rama anfitrión (`MostrarDireccionAnfitrion` + `EstablecerTunelEfimeroAsync`) |
| `RedP2P/Tuneles/EstadoSesionTunel.cs` · `LimpiarHistorialSesion` | No borraba `session_host.txt` ni el `p2p_session.json` del directorio del proyecto Godot | Los borra también al cerrar sesión |

Tests nuevos en `Tests/HostPropioSesionTests.cs` (11): loopback, túnel propio, IP LAN propia anunciada en
`session_host.txt`, anfitrión ajeno, anfitrión sin invitación (ni de su IP ni de su túnel) → servidor
local, invitado conserva destino remoto, invitación a la propia IP LAN sigue siendo cliente, invitado
promovido a anfitrión apunta a su túnel, invitación loopback → servidor local. Compilación 0 errores;
`dotnet test` filtrado (Host/Red/Túneles/Rotación/Conexión) **116/116**; suite completa **261/262**, el
único fallo es el preexistente `AppExtractorTests.CacheValida_SeReutilizaSinExtraer` (ambiental con
`SkipGodotAssets=true`, `AppExtractor` no se tocó). Cambio GDScript trivial no ejecutado en motor
(no hay Godot dentro de `src`); flujo de UI no probado a mano.

## Artefacto

| Dato | Valor |
|---|---|
| Asset público | `WoldVirtualP2P3Dv2.9.12.6.exe` |
| Tamaño | 828 472 800 B (790,1 MiB) |
| SHA-256 | `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68` (recompilación 30-12, 5.ª pasada; builds previos `12f39b08…`, `65cc9959…`, `8421013a…` y `273deba8…` ya reemplazados) |
| PE `FileVersion` / `ProductVersion` | `2.9.12.6` / `2.9.12.6` |
| PE `ProductName` / `OriginalFilename` | `DAOLCDMWoldVirtualP2P3Dv2.9.12.6` / `DAOLCDMWoldVirtualP2P3Dv2.9.12.6.dll` |
| PE `CompanyName` | `WoldVirtualP2P3D` |
| Servidor unificado | `WoldVirtualServidorUnificado_v2.9.12.6.exe` (96 717 478 B, SHA-256 `cafadb7d…`) + `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` (41 697 272 B, SHA-256 `bd1cf074…`) |

### Recursos embebidos verificados por hash en el exe

| Recurso | Tamaño | SHA-256 |
|---|---|---|
| `Visor3D.wvp3d.pck` (PCK oficial `pckof`) | 517 086 644 B | `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c` |
| `Visor3D.lucia_runtime.zip` (runtime LucIA, 2160 entradas, `testzip` OK) | 59 844 384 B | `703d112fe370e03b74969b86d5cfde1d00d21678792ef4cc15b948ed465f78e9` |
| `Visor3D.godot_exe.zip` | 86 155 888 B | `ef472613f249c1123f17655417aeade55a628c59994be0c4befd508bb9ca6137` |
| `Visor3D.constructor_godot.zip` | 3 355 B | `dff13c8968dc6b22b2b07a06f2979e14ee3ec66cf9a7fc3e3463e7e87d495f40` |
| `Visor3D.Assets.logo_inicio.png`, `Visor3D.Seguridad.bip39-english.txt` | — | presentes |
| `Visor3D.actualizacion_volatil.zip` | — | **omitido** (`OmitirPaqueteVolatil=true`), sin blob de 432 MB en el exe |

Origen de los insumos:
- PCK: `Actualizaciones/WoldVirtual3DP2P_pckof.pck` (indicado por el responsable).
- `lucia_runtime.zip`: extraído íntegro del exe de referencia local `2.9.12.3` (copia en `CONTRUCCION/CelebroLC/.../Actualizaciones/WoldVirtualP2P3Dv2.9.12.3.exe`), que es el mismo runtime `703d112f…` que embebieron 2.9.12.4/2.9.12.5. El runtime incrustado en `Actualizaciones/WoldVirtualP2P3Dv2.9.7.exe` (visor de referencia) es más antiguo (2107 entradas, sin `src/STM_BKCH/stm_bkch1/servidor_oficial.py`, que la blockchain local del visor necesita); por eso se usa el de la línea 2.9.12.x. En la 5.ª pasada se re-extrajo del recurso `Visor3D.lucia_runtime.zip` del propio exe local del paquete `2.9.12.6` (mismo hash `703d112f…`, 59 844 384 B).
- `godot_exe.zip` y `constructor_godot.zip`: `Visor3Ddesarrollo/CopiaDeSeguridad/` (mismos hashes que el exe 2.9.12.3).

### Compilación

```
dotnet publish Visor3D.csproj -c Release -r win-x64 --self-contained true
  -p:WoldVersion=2.9.12.6 -p:AssemblyVersion=2.9.12.6 -p:FileVersion=2.9.12.6
  -p:Version=2.9.12.6 -p:InformationalVersion=2.9.12.6
  -p:IncludeSourceRevisionInInformationalVersion=false
  -p:OmitirPaqueteVolatil=true
  -p:MundoPckPath=<Actualizaciones/WoldVirtual3DP2P_pckof.pck>
  -p:LuciaRuntimePath=<lucia_runtime.zip>
```

Resultado: exit 0, 0 errores, 18 advertencias preexistentes (CS0105/CS0168/CS0169/CS0649/CS0414). `src/VERSION.json` no se modifica (sigue `2.9.12`, semver de 3 partes); el cuarto segmento `.6` viaja como propiedad MSBuild, igual que en 2.9.12.4/2.9.12.5.

### Autopruebas ejecutadas sobre el exe publicado (recompilación 30-12)

| Prueba | Resultado | Nota |
|---|---|---|
| `--update-selftest` | 4/4 OK (exit 0) | OTA fail-closed, digest, truncado, descarga válida |
| `--seguridad-selftest` | 25/25 OK (exit 0) sin renombrar; 2 fallos al ejecutarlo renombrado en esta carpeta | Los 2 fallos con el nombre final (`ZeroTrust_PathTraversal_Rechazo`, `ZeroTrust_Argumentos_SinSupresion`) son los mismos de la línea base pública `2.9.12.3`: ambientales, no regresión |
| `--webnodo-selftest` | 21 líneas, 0 fallos (exit 0) sin renombrar; 1 fallo al ejecutarlo renombrado en esta carpeta | Mismo fallo de línea base con nombre público (`binario del visor localizable…`): `BinarioEnEjecucion` compara con el nombre del ensamblado (`DAOLCDM…`) y el asset se renombra a `WoldVirtualP2P3Dv…`; comportamiento idéntico a releases anteriores |
| Servidor unificado publicado (exe single-file) | Arranca, `GET /` 200 (`version 2.9.12.6`, 12 módulos), `/api/health` `ok:true`, `/api/cadena/estado` y `/api/cadena/verificar` válidos | Prueba de humo aislada (`WVP_*` temporales, túnel/LucIA desactivados para la prueba) |

## English summary

Build of **WoldVirtualP2P3D v2.9.12.6**, **published on 2026-12-30** as release `WoldVirtualP2P3Dv2.9.12.6` with the owner's explicit approval. It packages today's work on `DevQoderIA`: the unified C# server (F7), the ephemeral tunnel chain WVP-CADENA-V1 (F8), Cloudflare-only quick tunnels, per-session ephemeral `cloudflared` profiles with full session-history purge on close (include node identity rotation), and ephemeral PSNRL weights. Built self-contained single-file (`win-x64`) with the official `WoldVirtual3DP2P_pckof.pck` (SHA-256 `6ad8f0e6…`), `lucia_runtime.zip` `703d112f…` taken intact from the local 2.9.12.3 reference exe (newer than the 2.9.7 reference runtime and containing `servidor_oficial.py`), and Godot assets from `CopiaDeSeguridad`. Artifact: `WoldVirtualP2P3Dv2.9.12.6.exe`, 828 472 800 B, SHA-256 `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68` (rebuilt on 30-12 after the owner's tests; earlier builds were `12f39b08…`, `65cc9959…`, `8421013a…` and `273deba8…`), PE FileVersion/ProductVersion `2.9.12.6`. The rebuilds add the WebNodo `HEAD` health-check fix (HttpListener no longer answers 500 to tunnel health checks, which previously made the tunnel rotate as unstable), the Cloudflare Quick Tunnel DNS propagation grace window (~45 s) in `UrlPublicaSirvePortalAsync`, the `dns-pendiente` protection: for Cloudflare, `dns-pendiente` no longer counts as a failure while the cloudflared process is alive — in RedP2P `P2PTunnelManager`, in `SupervisorRotacion` (initial check and watch loop), and in the WebNodo validation/watch of `MainWindow.Red.cs` (`UrlPublicaSirvePortalAsync`, `VigilarSaludTunelWebNodoAsync`): it waits and logs a notice every 60 s instead of relaunching the tunnel in a ~90 s loop with a new URL each time; process death, 429 and non-DNS failures still relaunch/rotate — and the "island disappears instead of being created" fix: the Godot host no longer writes its LAN IP to `session_host.txt` (`ChunkManager.gd` writes only `_mi_url`), `ComprobarHostMigrado` ignores loopback/own LAN IP and adopts its own public tunnel, `GuardarP2PSessionConfig` uses `ResolverDestinoSesion` so a host with no real remote destination saves `esCliente:false, rolEfectivo:"servidor_local", remoteIp:""` instead of a `cliente_remoto` pointing at itself, `IniciarGodotMain` takes the host branch when the pending invite resolves to its own tunnel, `TryParseConnectionTarget` accepts `ws://`/`wss://`, and `LimpiarHistorialSesion` also purges Godot `session_host.txt` and the project-dir `p2p_session.json` (`Tests/HostPropioSesionTests.cs`, 11 tests; filtered suite 116/116). Includes the published unified server (`WoldVirtualServidorUnificado_v2.9.12.6.exe` + portable zip). Selftests: update 4/4, security 25/25 and webnodo 0 failures when run unrenamed; run renamed in this folder they reproduce only the 3 pre-existing 2.9.12.3 environmental failures. Server smoke test green. Upload remains pending owner testing.
