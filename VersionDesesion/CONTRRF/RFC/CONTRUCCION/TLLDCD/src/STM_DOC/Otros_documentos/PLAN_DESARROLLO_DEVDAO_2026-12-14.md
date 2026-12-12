# Plan de Desarrollo — Rama `DevDAO`

> **Versión del documento:** v1.0
> **Fecha de inicio del plan:** lunes, **14 de diciembre de 2026**
> **Rama de trabajo:** `DevDAO`
> **Ámbito:** adaptar al proyecto todo lo que aporta la rama `DevDAO` y arreglar la conexión automática por invitación encadenada.
> **Prioridad inicial (P0):** *Cadena de conexión automática por señal de invitación P2P* (descrita en el §3).

---

## 1. Contexto

La rama `DevDAO` es la línea de trabajo donde se está integrando la evolución del visor
**Wold Virtual P2P 3D**: red P2P, túneles efímeros, presencia, chat, islas 3D, DAO con
blockchain local y el portal WebNodo. El objetivo de este plan es:

1. **P0 — Conexión automática encadenada (nueva función).** Automatizar el paso del
   enlace de invitación entre usuarios para que la red crezca sola, sin servidor central
   de pago.
2. **P1..Pn — Adaptar al proyecto todo lo que hay en la rama.** Consolidar y dejar
   coherentes todos los subsistemas que hoy conviven en la rama (túneles, presencia, DAO,
   blockchain, chat, isla 3D, portal, actualizador, seguridad, build Linux, documentación).

---

## 2. Inventario de la rama `DevDAO`

Raíz del visor: `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/`

| Subsistema | Ubicación | Contenido principal | Estado |
|---|---|---|---|
| Túneles P2P | `RedP2P/` | `CatalogoProveedoresTunel.cs`, `P2PTunnelManager.cs`, `P2PTunnelSupervisor.cs`, `SshTunnelWatchdog.cs`, `TunnelProcessRegistry.cs`, `TunelLog.cs`, `ConfigRed.cs`, `P2PNodo.cs`, `RedP2PServicio.cs` | Endurecido (watchdog, slots por instancia, backoff+jitter) |
| Descubrimiento / presencia de red | `Services/DescubrimientoP2P.cs` | Baliza UDP (8912), sonda `/api/p2p-status`, sondeo de enlaces | Funcional |
| Portal WebNodo | `Services/WebNodoService.cs`, `webnodo/` | Portal HTTP, `/api/info`, `/api/p2p-status`, `/descargar`, proxy WebSocket con `?invitacion=` | Funcional |
| Servidores oficiales | `Services/ServidorBlockchainOficial.cs`, `Services/ServidorLucIAOficial.cs` | Puntos de arranque/bootststrap gratuitos | Funcional |
| Presencia / PoP | `Seguridad/Presencia/` | `ProofOfPresence.cs`, `PresenceLedger.cs` (nonce ≥128 bits, HMAC/Ed25519) | Funcional |
| Seguridad de sesión | `Seguridad/SeguridadSesionUnica/` | Sello de cuenta, TPM, canal IPC seguro, Zero-Trust (`FronteraSeguraZeroTrust.cs`) | Funcional |
| Anti-VM/VPN | `Seguridad/SMTPLC/` | `VmDetector.cs`, `VpnDetector.cs`, `LocationFingerprinter.cs` | Funcional |
| Chat | `Chat/` | `ChatClient`, `ChatProtocol`, `ChatRelayServer`, `ChatVoice`, `ChatWebcam`, `FriendsStore` | Funcional |
| Isla 3D / constructor | `ConstructorGodot/` | Plugin `constructor_isla`, `escena.tscn`, `project.godot` | Funcional |
| DAO + Blockchain local | `WoldVirtual3DP2P3D/Servidor/Modulos/` | `DaoModule.cs`, `Blockchain/BlockchainModule.cs`, `IPC/FileBridgeModule.cs`, `Tuneles/TunnelModule.cs` | En curso |
| Visor DAO (Godot) | `WoldVirtual3DP2P3D/Visor/` | `DAO.tscn`, `scripts/dao_preview.gd` | En curso |
| Carga volátil / delta | `CargaVolatil/VolatilePackage.cs`, `HerraMientas/DeltaPackManager.cs` | Paquetes volátiles y parches delta | Funcional |
| Actualizador | `STM_actualizar/` | `UpdateChecker`, `UpdateDownloader`, `UpdateApplier`, `ReleaseInfo` | Funcional |
| Build Linux | `STM_LBR/`, `VisorLinux/` | Scripts Linux/Wine + port de visor a Linux (Avalonia) | En curso |
| UI WPF | `HerraMientas/MainWindow.*.cs` | Parciales: `Red`, `Mundo`, `Chat`, `Cuenta`, `Actualizacion` | Funcional |
| Pruebas C# | `Tests/` | xUnit: `TunelTests`, `ConexionParseoTests`, `ProofOfPresenceTests`, `WebNodo*Tests`, `Update*Tests` | Funcional |
| Históricos | `Actualizaciones/DAOLCDMWoldVirtualP2P3Dv2.8.5 … v2.9.4` | Copias completas de versiones anteriores | **Duplicidad a limpiar** |
| Documentación | `STM_DOC/` | Hojas de ruta, informes, READMEs | Funcional |

---

## 3. P0 — Cadena de conexión automática por señal de invitación P2P

### 3.1 Idea funcional (especificación del usuario)

> Usuario 1 se conecta al metaverso (no hay nadie más). Inicia el visor, se registra y está
> en su isla. **Desde el momento de iniciar el visor se genera el túnel efímero para esa
> sesión, y la URL generada lanza una señal.** Al conectarse otro visor, este se conecta a
> esa señal y **se crea otro túnel efímero para la sesión del usuario 2**, y la URL que se
> genera lanza otra señal para cuando se conecte un tercer usuario, y así sucesivamente.
> La idea es como pasar la URL de invitación entre usuarios, pero **más automatizado y sin
> necesidad de un servidor central de pago**.

Resumen: convertir el enlace de invitación manual en una **señal viva** que cada nodo
genera y re-emite, de forma que la red crezca sola en cadena.

### 3.2 Cómo funciona hoy (base sobre la que construimos)

- Cada nodo levanta un **túnel efímero** de su sesión (`P2PTunnelManager` / `P2PTunnelSupervisor`)
  y publica una URL pública.
- El enlace de invitación actual tiene el formato `https://<portal>?host=<raíz>&invitacion=<token>`
  (`MainWindow.Red.cs`: `_hostSesionUrl`, `TokenInvitacion`, `EsTokenInvitacion`, `AdoptarTokenInvitacion`).
- Al conectar con un par ya se hace *ping* + **anuncio** (`RedP2PServicio.ConectarConParAsync` →
  `P2PNodo.AnunciarseAlParAsync` → `POST /peer`).
- El portal sirve `/api/p2p-status` (público) como señal de presencia, y el resto de `/api/*`
  exige el token de sesión.

Es decir: **ya existen las piezas** (túnel por sesión + anuncio de par + portal). Falta
encadenarlas y automatizarlas.

### 3.3 Diseño propuesto: la "señal" y su propagación

**Definición de «señal».** Un registro ligero, firmado y con TTL que cada nodo publica en su
propio portal y re-emite a sus pares. Se sirve en un endpoint **público** nuevo
`GET /api/senal` (y se amplía `/api/p2p-status`). Campos propuestos:

```
{
  "nodoId":        "<P2PNodeIdFactory>",
  "mundoId":       "<id de la sesión/isla>",
  "urlMundo":      "https://<tunel-del-motor-8911>",
  "urlPortal":     "https://<portal>",
  "anfitrionRaiz": "https://<raiz>",
  "invitacion":    "<token de sesión, si aplica>",
  "peers":         [ "https://<nodoA>", "https://<nodoB>", ... ],
  "presencia":     { "nonce": "...", "firma": "...", "ttl": 60 },
  "version":       "0.1.0",
  "ts":            "<ISO-8601>"
}
```

**Propagación (gossip).** Cuando un nodo se conecta a un par, además del *ping* envía su
propia señal (`POST /peer` ampliado o `POST /senal`). El par la incorpora a su lista y la
**re-sirve**. Resultado: cualquier nodo vivo de la cadena conoce (y publica) a los demás →
el siguiente usuario solo necesita **un** enlace, y a partir de ahí el descubrimiento es
automático.

**Descubrimiento del siguiente nodo.**
1. **LAN (automático):** la baliza UDP ya existente (puerto 8912) permite auto-unirse a
   nodos de la misma red sin intervención.
2. **Internet (automático tras el primer enlace):** al ingerir `peers[]` de la señal, el
   nodo intenta conectar a los nodos vivos con reintentos y backoff (sin volver a pegar URLs).
3. **Arranque en frío:** el primer enlace se comparte una vez (o se resuelve vía servidores
   oficiales gratuitos ya presentes: `ServidorLucIAOficial` / `ServidorBlockchainOficial`).

### 3.4 Brechas detectadas en el código actual (a resolver)

| # | Brecha | Evidencia | Acción |
|---|---|---|---|
| B1 | **No existe túnel para el WebSocket del motor (8911).** El supervisor solo registra `p2p`(7890), `webnodo`(8082) y `dao`(7892). Sin túnel del motor, ningún usuario remoto entra al 3D. | `P2PTunnelSupervisor` constructor | Añadir slot **`mundo` → 8911** al catálogo/supervisor y anunciarlo como `urlMundo`. |
| B2 | Conexión a pares **manual**: `ConectarConParAsync(urlPar)` exige pegar la URL. | `RedP2PServicio.cs` | Motor de cadena que auto-conecta desde `peers[]`. |
| B3 | `P2PNodo.Pares` es lista en memoria, **sin TTL, sin firma, sin dedup por nodoId, sin persistencia**. | `P2PNodo.cs` | Sustituir por registro de nodos con TTL, dedup y firma. |
| B4 | `/api/p2p-status` **solo indica online**, no lleva la cadena. | `WebNodoService.cs` | Añadir `/api/senal` y ampliar el estado. |
| B5 | **No hay heartbeat ni expiración** de la cadena; sin re-anuncio periódico. | — | Latido + renovación de TTL + poda de nodos muertos. |
| B6 | **Señales sin firma** → riesgo de señuelos/poisoning de la cadena. | — | Firmar cada señal (HMAC/Ed25519) y verificar al ingerir. |
| B7 | No hay estado/indicador de cadena en la UI. | `MainWindow.Red.cs` | Mostrar enlace de cadena, nodos vivos y estado. |

### 3.5 Fases y tareas del P0

| Fase | Tarea | Entregable |
|---|---|---|
| **F0.1** | Contrato de la señal | `SenalInvitacion.cs` (modelo + JSON) y esquema de firma |
| **F0.2** | Túnel del motor | Slot `mundo`(8911) en `CatalogoProveedoresTunel`/`P2PTunnelSupervisor` + test |
| **F0.3** | Endpoint de señal | `GET /api/senal` + ampliación de `/api/p2p-status` en `WebNodoService` |
| **F0.4** | Motor de cadena | `MotorCadenaInvitacion.cs`: gossip, ingesta, dedup por `nodoId`, TTL, heartbeat, reconexión |
| **F0.5** | Registro de nodos | Reemplazo de `P2PNodo.Pares` por registro con TTL/firma/persistencia |
| **F0.6** | Auto-conexión | LAN (baliza UDP) + Internet (peers de la señal), con backoff |
| **F0.7** | UI | Indicador de cadena en `MainWindow.Red.cs` |
| **F0.8** | Pruebas y QA | xUnit (`TunelTests`, `ConexionParseoTests`, `WebNodoParityTests`) + regla QA |

---

## 4. P1..Pn — Adaptar al proyecto todo lo que hay en la rama

Objetivo: cada subsistema del §2 debe quedar **coherente, sin duplicidad y cubierto por
pruebas y por la puerta de calidad**.

| Prioridad | Línea de trabajo | Acción de adaptación |
|---|---|---|
| P1 | **Limpiar `Actualizaciones/`** (v2.8.5 … v2.9.4) | Eliminar copias completas duplicadas; conservar solo deltas/documentación histórica necesaria. Reducir tamaño del repo (ver `HOJA_DE_RUTA_REDUCCION_TAMANO.md`). |
| P1 | **Unificar túneles** | Garantizar que ningún motor define plantillas fuera de `CatalogoProveedoresTunel.cs` (regla `QA-TUNEL-MOTOR-UNICO`). Supervisores y managers consumen la misma fuente. |
| P2 | **DAO + Blockchain local** | Consolidar `DaoModule`/`BlockchainModule`/`FileBridgeModule`/`TunnelModule` del servidor y su reflejo en el visor (`DAO.tscn`, `dao_preview.gd`). |
| P2 | **Presencia / PoP** | Integrar `ProofOfPresence` + `PresenceLedger` con la señal de cadena (presencia firmada en cada nodo). |
| P3 | **Portal WebNodo** | Homogeneizar `webnodo/` y `WoldVirtual3DP2P3D/webnodo/` (una sola fuente de plantilla) y sus endpoints. |
| P3 | **Chat** | Revisar `ChatRelayServer` para que use el motor/túnel unificado y no abra puertos en paralelo. |
| P3 | **Isla 3D / constructor** | Integrar `ConstructorGodot` con la carga persistida y el `TeleportPanel`. |
| P4 | **Actualizador / delta** | Alinear `STM_actualizar`, `AppExtractor` y `DeltaPackManager`; conservar `test_user_data`. |
| P4 | **Seguridad de sesión** | Validar `SeguridadSesionUnica`, `FronteraSeguraZeroTrust` y SMTPLC anti-VM/VPN. |
| P4 | **Build Linux** | Completar `VisorLinux` (Avalonia) y `STM_LBR` para paridad con Windows. |
| P5 | **Documentación** | Actualizar READMEs y hojas de ruta en `STM_DOC`. |

---

## 5. Hoja de ruta (a partir del lunes 14/12/2026)

1. **Hito 1 — Señal viva (P0 núcleo):** F0.1 → F0.4. La cadena se propaga y cualquiera
   puede entrar en automático desde la señal. *Criterio: dos visores en máquinas distintas
   se ven sin pegar más que el primer enlace.*
2. **Hito 2 — Robustez (P0):** F0.5 → F0.6 (TTL/firma/auto-conexión/reconexión).
3. **Hito 3 — Experiencia (P0):** F0.7 → F0.8 (UI + pruebas + QA).
4. **Hito 4 — Consolidación (P1/P2):** limpieza de duplicidad, unificación de túneles, DAO
   y presencia.
5. **Hito 5 — Cierre (P3..P5):** portal, chat, isla, actualizador, seguridad, Linux, docs.

---

## 6. Riesgos y dependencias

- **R1 — Proveedores gratuitos inestables** (localhost.run/serveo/cloudflared): mitigado con
  catálogo unificado, watchdog, health-check y backoff+jitter.
- **R2 — Sin servidor central, el arranque en frío necesita un ancla:** mitigado con baliza
  LAN + servidores oficiales gratuitos + primer enlace compartido una sola vez.
- **R3 — Poisoning de la cadena:** mitigado con firma y verificación de señales (§3.4 B6).
- **R4 — Fuga de procesos huérfanos:** mitigado con `TunnelProcessRegistry` (PID por slot).
- **R5 — Colisión de mayúsculas en Windows** (`Index.html` vs `index.html` en `PRY`):
  evitar duplicidades que solo difieran en mayúsculas.
- **R6 — Regresiones en migración de anfitrión:** mantener el flujo actual de
  `session_host.txt` + `?host=`/`?invitacion=` y cubrirlo con pruebas.

---

## 7. Criterios de aceptación

- **CA1:** Un usuario inicia el visor y obtiene automáticamente su túnel de sesión y su señal.
- **CA2:** Un segundo usuario entra con un único enlace y **sin pasos manuales**; su señal se
  encadena y un tercero puede entrar igual.
- **CA3:** Los nodos caídos se podan (TTL) y el resto sigue siendo alcanzable (malla viva).
- **CA4:** Cada señal va firmada y se verifica al ingerir.
- **CA5:** No hay procesos de túnel huérfanos al cerrar sesión.
- **CA6:** `dotnet build` sin errores/avisos y pruebas xUnit/pytest en verde; puerta de
  calidad de `STM_QA` superada.

---

## 8. Primer paso inmediato (lunes 14/12/2026)

Empezar por **F0.1 + F0.2**: definir el modelo `SenalInvitacion` con su firma y añadir el
slot de túnel **`mundo` (puerto 8911)** al catálogo/supervisor, con su prueba. Son el
cimiento sobre el que se monta toda la cadena automática descrita en §3.
