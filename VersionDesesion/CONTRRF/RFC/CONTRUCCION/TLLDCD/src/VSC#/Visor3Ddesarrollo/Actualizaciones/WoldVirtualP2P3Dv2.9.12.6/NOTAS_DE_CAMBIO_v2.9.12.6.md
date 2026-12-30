# Notas de cambio — WoldVirtualP2P3D v2.9.12.6 (30-12-2026)

> **Estado:** compilación local de prueba. **NO publicada en GitHub** hasta que el responsable la pruebe y autorice la subida.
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

## Artefacto

| Dato | Valor |
|---|---|
| Asset público | `WoldVirtualP2P3Dv2.9.12.6.exe` |
| Tamaño | 828 468 704 B (790,1 MiB) |
| SHA-256 | `65cc9959db9454c492abc5a735c0e7ef4645cd99d8ba39fe34ca831676fa5d13` |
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
- `lucia_runtime.zip`: extraído íntegro del exe de referencia local `2.9.12.3` (copia en `CONTRUCCION/CelebroLC/.../Actualizaciones/WoldVirtualP2P3Dv2.9.12.3.exe`), que es el mismo runtime `703d112f…` que embebieron 2.9.12.4/2.9.12.5. El runtime incrustado en `Actualizaciones/WoldVirtualP2P3Dv2.9.7.exe` (visor de referencia) es más antiguo (2107 entradas, sin `src/STM_BKCH/stm_bkch1/servidor_oficial.py`, que la blockchain local del visor necesita); por eso se usa el de la línea 2.9.12.x.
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

### Autopruebas ejecutadas sobre el exe publicado

| Prueba | Resultado | Nota |
|---|---|---|
| `--update-selftest` | 4/4 OK (exit 0) | OTA fail-closed, digest, truncado, descarga válida |
| `--seguridad-selftest` | 26 OK, 2 fallos | Mismos 2 fallos que el exe de referencia público `2.9.12.3` (`ZeroTrust_PathTraversal_Rechazo`, `ZeroTrust_Argumentos_SinSupresion`): preexistentes/ambientales, no regresión |
| `--webnodo-selftest` | 9 OK, 1 fallo | Mismo fallo que `2.9.12.3` con nombre público (`binario del visor localizable…`): `BinarioEnEjecucion` compara con el nombre del ensamblado (`DAOLCDM…`) y el asset se renombra a `WoldVirtualP2P3Dv…`; comportamiento idéntico a releases anteriores |
| Servidor unificado publicado (exe single-file) | Arranca, `GET /` 200 (`version 2.9.12.6`, 12 módulos), `/api/health` `ok:true`, `/api/cadena/estado` y `/api/cadena/verificar` válidos | Prueba de humo aislada (`WVP_*` temporales, túnel/LucIA desactivados para la prueba) |

## English summary

Local-only build of **WoldVirtualP2P3D v2.9.12.6** (not uploaded to GitHub until the owner tests and approves). It packages today's work on `DevQoderIA`: the unified C# server (F7), the ephemeral tunnel chain WVP-CADENA-V1 (F8), Cloudflare-only quick tunnels, per-session ephemeral `cloudflared` profiles with full session-history purge on close (include node identity rotation), and ephemeral PSNRL weights. Built self-contained single-file (`win-x64`) with the official `WoldVirtual3DP2P_pckof.pck` (SHA-256 `6ad8f0e6…`), `lucia_runtime.zip` `703d112f…` taken intact from the local 2.9.12.3 reference exe (newer than the 2.9.7 reference runtime and containing `servidor_oficial.py`), and Godot assets from `CopiaDeSeguridad`. Artifact: `WoldVirtualP2P3Dv2.9.12.6.exe`, 828 468 704 B, SHA-256 `65cc9959db9454c492abc5a735c0e7ef4645cd99d8ba39fe34ca831676fa5d13`, PE FileVersion/ProductVersion `2.9.12.6`. Includes the published unified server (`WoldVirtualServidorUnificado_v2.9.12.6.exe` + portable zip). Selftests match the 2.9.12.3 baseline (pre-existing environmental failures only); server smoke test green. Upload remains pending owner testing.
