# Plan de Desarrollo — Rama `DevDAO`

> **Versión del documento:** v1.0
> **Fecha de inicio del plan:** lunes, **14 de diciembre de 2026**
> **Rama de trabajo:** `DevDAO`
> **Ámbito:** adaptar al proyecto todo lo que aporta la rama `DevDAO` y arreglar la conexión automática por invitación encadenada.
> **Prioridad inicial (P0):** *Cadena de conexión automática por señal de invitación P2P* (descrita en el §3).


Actúa como un arquitecto de software y especialista en gobernanza de repositorios Git.

Necesito que redactes un documento completo en formato Markdown (`GIT_WORKFLOW_ROADMAP.md`) que defina la hoja de ruta, arquitectura de ramas y protocolo de trabajo para nuestro repositorio (`WoldVirtualP2P3D`), diseñado específicamente para coordinar múltiples agentes/entornos de IA y desarrolladores humanos sin generar un grafo caótico ni conflictos de integración.

### Contexto del proyecto
- **Ramas principales y funcionales detectadas:** `main`, `DevDAO`, y ramas experimentales por entorno/agente de IA (`DevChatGPTIA`, `DevAntigravityIDEIA`, `DevDeepSeekHarnessIA`, `DevDevinIA`, `DevOpenCodeIA`, `DevTraeIA`).
- **Módulos y componentes clave:** Visor, Wold UX, módulo DAO P2P / blockchain local, e integración de `LucIA` (incluyendo su sistema de backups periódicos).
- **Colaboradores:** Humanos (`Juan Angel Lopez Diaz`, `SirG9`, `umarG9`) + agentes IA operando en paralelo.
- **Problema actual:** El grafo de commits muestra demasiadas ramas paralelas cruzándose, *merges* bidireccionales frecuentes (`DevDAO` <-> ramas IA <-> `main`), falta de limpieza tras integrar y mezcla de mensajes de commit convencionales con *merges* automáticos.

### Estructura requerida para el `.md` de salida
El documento debe ser práctico, accionable y contener:

1. **Diagnóstico y Objetivos de la Hoja de Ruta**
   - Resumen de los problemas actuales del grafo y cómo este estándar los resuelve.
2. **Arquitectura de Ramas (Modelo Jerárquico Limpio)**
   - Definición estricta de responsabilidades y permisos para:
     - `main` (producción / releases estables como `v2.9.6`, protegida, solo recibe código probado).
     - `develop` o `DevDAO` (rama de integración principal donde convergen los cambios antes de pasar a `main`).
     - `ia/<nombre-agente>/<feature>` o `Dev<Agente>IA` (ramas efímeras de trabajo aislado para cada IA, prohibiendo cruces directos entre ramas de distintas IAs).
     - `backup/<motivo>-YYYYMMDD` (política de retención y borrado tras validar el *merge*).
   - Incluye un diagrama ASCII del flujo ideal (unidireccional: `rama IA/feature` -> `DevDAO` -> `main`).
3. **Reglas de Sincronización e Integración (Cómo evitar el "espagueti" en el grafo)**
   - Uso de `git rebase` o `squash merge` al integrar ramas de agentes IA hacia `DevDAO` para mantener un historial lineal y legible.
   - Regla de oro: nunca hacer *merge* directo de una rama de IA a `main` ni cruzar ramas de IA entre sí.
   - Protocolo obligatorio de cierre y borrado de ramas tras aceptar un Pull Request.
4. **Convención de Commits y Pull Requests (Para Humanos e IAs)**
   - Estándar *Conventional Commits* adaptado a nuestros módulos (`feat(visor):`, `fix(dao):`, `refactor(higiene):`, `chore(lucia):`, `docs:`, etc.).
   - Plantilla breve de Pull Request que cualquier agente de IA deba rellenar antes de pedir revisión (qué cambió, archivos tocados, pruebas realizadas).
5. **Hoja de Ruta de Implementación en 4 Fases (Checklist accionable)**
   - **Fase 1 (Saneamiento inmediato):** Congelar creación de ramas nuevas, auditar ramas abiertas y limpiar ramas ya fusionadas o backups obsoletos.
   - **Fase 2 (Protección y reglas en GitHub):** Configuración de *Branch Protection Rules* en `main` y `DevDAO` (requerir PR, bloquear *force-push*, habilitar *squash/rebase merge*).
   - **Fase 3 (Instrucciones para Agentes IA):** Añadir este documento (o un `AGENTS.md` / `.cursorrules`) en la raíz del repo para que ChatGPT, DeepSeek, Devin, Trae, Antigravity y OpenCode sigan el flujo automáticamente.
   - **Fase 4 (Automatización y Releases):** Flujo estándar para etiquetar versiones (`v2.9.x` -> `v3.0.0`) y generación automática de *changelogs*.

Redacta el resultado final directamente en español, listo para copiar y guardar en la raíz del repositorio, usando tablas, listas de verificación (`- [ ]`) y bloques de comandos Git listos para ejecutar.

---

## Qué es, en criollo

**WoldVirtualP2P3D** quiere ser un **metaverso 3D descentralizado**: un mundo virtual con islas, donde cada usuario tiene su espacio y todos se juntan en una plaza central (una "DAO" con una asistente con IA y voz que se llama LucIA). La idea es que los usuarios se conecten **entre ellos (P2P)**, sin depender de un servidor central, y que haya un registro compartido tipo "ledger", algo parecido a una blockchain casera.

Cómo está armado:
- Una app de escritorio en **C#/.NET 8** para Windows.
- **Godot 4** como motor 3D.
- **Python** para la IA de LucIA.
- Túneles de **Cloudflare/SSH** para conectar los equipos.

Lo desarrolla una persona sola que coordina **8 agentes de IA** (ChatGPT, Devin, Cursor y otros), y cada agente trabaja en su propia rama.

## ¿Está bien hecho?

**Lo bueno, que es genuino:**
- **El README es honesto.** Dice textualmente que *no es todavía un metaverso estable ni una red descentralizada*, que la conexión P2P entre dos PCs **no está probada** y que no tiene CI activa. Pocos proyectos se animan a decir eso de sí mismos.
- Hay detalles de seguridad bien resueltos. Por ejemplo, las contraseñas se guardan con PBKDF2-SHA256 con sal y hay migración desde el formato viejo. Eso es lo correcto.
- El nodo P2P solo escucha en `localhost`, así que no queda expuesto a Internet por error.

**Las falencias, y acá está el problema de fondo:**

1. **El repo es un depósito de todo, no un repositorio de código.** Pesa ~1,2 GB y tiene ~9.700 archivos. De eso:
   - **~570 MB son dependencias commiteadas**: paquetes NuGet del runtime de .NET, un Python portable entero con scipy y otros 2.600 archivos de `site-packages`, cachés de builds.
   - **~4.900 archivos son duplicados exactos** (~735 MB). El mismo `fallback.py` aparece en 8 carpetas distintas: `release210`, `release211`, `release298`…
   - Texturas 4K de 27 MB, también repetidas.

2. **Usa carpetas como si fueran control de versiones.** Hay `Actualizaciones/v2.8.5`, `v2.8.6`, `rebuild287`, `CopiaDeReferencia`, `tmp`… ¡Para eso existe Git! Con tantas copias no sabés cuál es el código "verdadero", y un bug arreglado en una copia sigue vivo en las otras.

3. **La estructura no se entiende.** Todo vive bajo rutas como `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/MTBGT/...`, con abreviaturas crípticas. Un dev nuevo se pierde en 5 minutos.

4. **Lo central no está demostrado.** El P2P, que es justamente lo que le da nombre al proyecto, no se validó entre dos equipos reales. Además depende de un punto de encuentro central (el túnel de Cloudflare), así que hoy **no es descentralizado** de verdad.

5. **Hay muchos agentes de IA y poca integración.** Ocho ramas de IA divergiendo, PRs abiertos y 49 issues. Sin CI que valide automáticamente, nadie garantiza que lo que mete un agente no rompa lo de otro.

## Veredicto corto

La **idea es ambiciosa y la documentación es honesta**, pero la **ingeniería de base está floja**. El problema no es el código en sí sino la **higiene del repo**: dependencias commiteadas, copias en carpetas y nada de CI. Es como una obra con buenos planos donde nunca se retiró el escombro: cada piso nuevo se construye encima de la basura del anterior.

Si yo fuera el mantenedor, lo primero sería esto:
- Limpiar el repo: sacar dependencias y builds, y usar `.gitignore` + Git LFS para los assets.
- Quedarse con **una sola** copia del código fuente.
- Poner una CI mínima.
- Recién después, probar el P2P entre dos PCs reales.

Lo revisé por la API de GitHub, sin compilar ni ejecutar nada, y del código solo leí algunos archivos sueltos (contraseñas y nodo P2P).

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
---

## 9. Correcciones necesarias tras el trabajo del 13/12/2026

> **Estado real al cerrar la sesión del 13/12/2026:** prácticamente nada de lo desarrollado
> ese día produjo una **conexión activa** entre visores. La señal de invitación se genera,
> pero ningún segundo visor la consume. Las islas y los avatares de otras personas no se
> ven. Las cuatro versiones publicadas (`v2.9.8` … `v2.9.11`) arreglan fallos reales de la
> experiencia local, no la conexión.
>
> Informe completo de la sesión: issue **#232** del repositorio.

Esta sección **no sustituye** a nada de lo anterior. Se suma al plan. Las fases F0.1…F0.8
del §3 y los criterios de aceptación del §7 siguen vigentes.

### 9.1 Correcciones, por prioridad

| # | Corrección | Evidencia en el código | Acción |
|---|---|---|---|
| C1 | **El supervisor de túneles nunca arranca.** `IniciarSupervisorAsync()` (línea 218) y `ActivarSlotAsync()` (línea 244) no se llaman desde ningún sitio. El túnel real lo abre `P2PTunnelManager`, que no conoce slots. | `RedP2P/P2PTunnelSupervisor.cs`; cero llamadas en todo el árbol C# | Arrancar el supervisor desde `MainWindow` y activar los slots. O borrar el supervisor y llevar los slots a `P2PTunnelManager`. Una sola fuente. |
| C2 | **El slot `mundo` (8911) está registrado y no se usa.** | `RegistrarSlot(SlotMundo, ConfigRed.PuertoMotorWs)` en línea 198; `SlotMundo` solo aparece ahí y en un test | Activar el slot `mundo` y publicar su URL como `urlMundo` en la señal. |
| C3 | **La red del mundo (8911) no arranca en la DAO.** `ChunkManager` solo existe en la escena de la isla; `Boot.gd` solo lo menciona en comentarios. | `gdscrip/ChunkManager.gd:299` (`_ready`); `ESCENAS/sceneOPTM/constructor/chunk3DBLOCK/ISLA3Dblock.tscn`; `gdscrip/Boot.gd:65,70,136` (comentarios) | Abrir el WebSocket del mundo **al arrancar el visor**, no al entrar en la isla (lo pide el §3.1). |
| C4 | **La DAO se queda local sin sesión.** Con `multiplayer_peer == null`, `solicitar()` cae en `solicitud_local`. | `gdscrip/ServicioConexionModular.gd`, función `solicitar()` | Que la DAO use la señal y el nodo remoto aunque no haya mundo todavía. |
| C5 | **El servidor modular C# no se arranca nunca.** `WVP_LAUNCH_SERVER` no se define en C#. | `_iniciar_servidor_si_corresponde()` en `ServicioConexionModular.gd`; sin referencias en C# | Que el visor defina `WVP_SERVER_EXE` y `WVP_LAUNCH_SERVER` al lanzar el motor, o que arranque el servidor él mismo. |
| C6 | **Health-check del túnel siempre falla.** Se abren dos túneles a la vez y la URL se relanza cada 30 s. | `tunnel.log` 16:55–16:58 y 17:10–17:12 | Un solo túnel por slot, sondeo contra `/api/info` y espera de arranque antes del primer sondeo. |
| C7 | **No hay prueba de dos equipos.** En un PC lo impiden el mutex, los puertos fijos y `SesionUnicaGuarda`. | `WVP_INSTANCE_ID`, 7890/8911/3030, `SesionUnicaGuarda` | Añadir puertos e IPC por instancia para poder probar dos perfiles en un PC. Sin esto no hay forma de validar CA2. |
| C8 | **No se puede reexportar el `.pck` desde el árbol.** | `Parse Error: Could not find type "PhantomCameraHost"` | Importar el plugin `phantom_camera` o excluirlo del export. Sin esto, ningún arreglo de GDScript llega al usuario. |
| C9 | **La blockchain local está apagada.** | `[ERROR] [Blockchain] No se encontró el script del servidor oficial (nulo).` ×10 | Empaquetar el script o dar una ruta por defecto. |
| C10 | **LucIA Python falla al importar.** | `AttributeError: 'int' object has no attribute 'get'`; `ModuleNotFoundError: No module named 'STM_HRTS'` | Corregir el paquete y la lectura del mensaje. |

### 9.2 Orden recomendado

1. **C8 primero.** Sin exportar el `.pck` no se puede arreglar nada del motor.
2. **C3 y C2 juntos.** Mundo abierto al arrancar y su túnel publicado en la señal.
3. **C1 y C6.** Un solo motor de túneles y un health-check que no relance en falso.
4. **C4 y C5.** DAO compartida de verdad, con el servidor C# en marcha.
5. **C7.** Dos instancias en un PC para poder probar sin dos máquinas.
6. **C9 y C10.** Servicios de apoyo.

### 9.3 Reglas que no se deben romper

- Una sola fuente de plantillas de túnel (`CatalogoProveedoresTunel.cs`).
- Una sola versión: `src/VERSION.json`.
- Nada de binarios en git.
- `dotnet build` con 0 errores y 0 avisos antes de publicar.

---

## 10. ERRORES — informe minucioso del 13 de diciembre de 2026

> Esta sección es aparte. Cuenta qué hice ese día, con qué pruebas, y por qué creo que la
> conexión falla. Cuando algo es una hipótesis y no una prueba, lo dice.

### 10.1 Qué hice, en orden

**1. Arreglo del 504 de la DAO (`v2.9.9`).**
El visor abría la ventana, pero nunca leía el buzón de la DAO. `IniciarBucleIpcDao()` estaba
escrito y no se llamaba desde ningún sitio. Godot escribía su petición y esperaba 15 s. Lo
añadí al constructor de `MainWindow`:

```csharp
// HerraMientas/MainWindow.xaml.cs
IniciarBucleIpcDao();
```

Resultado **real y comprobado** en el registro del usuario:

```
16:37:23 [INFO] [Godot] [IslaUnicaLucIA] DAO conectada al metaverso.
         Túnel: https://…trycloudflare.com, DAO modular: true
```

Ese fallo está cerrado. La DAO ya responde.

**2. Arreglo del avatar por ruta (`v2.9.10`).**
La consola repetía cada 8 s:

```
WARNING: [DAO] No se pudo cargar el avatar res://avatares/AVMJ1.tscn del miembro chicook
```

El catálogo de Godot trabaja con ids (`AVMJ1`) y la DAO guardaba una ruta. Añadí
`NormalizarAvatarId` en `MainWindow.Red.cs` y lo apliqué al guardar y al listar.

**3. Arreglo de tu copia duplicada (`v2.9.11`).**
En la foto salías dos veces. El visor guardaba tu propio registro como si fuera un vecino, y
esa copia llegaba sin avatar. Ahora se marca `esPropio = true` y se filtra de la lista:

```csharp
return _daoDaoMiembros.Values
    .Where(m => !(m.TryGetProperty("esPropio", out var p) &&
                  p.ValueKind == System.Text.Json.JsonValueKind.True))
```

**4. Trabajo de la cadena P2P (`v2.9.8`).**
Escribí `SenalInvitacion.cs`, `RegistroNodos.cs` y `MotorCadenaInvitacion.cs`, añadí el slot
`mundo` al supervisor, `/api/senal`, el indicador de cadena y sus pruebas.

**5. Cuentas sin interfaz.**
`CredencialesLocales.cs` y `AltaUsuarioCli.cs`. Creé `ana` y `beto`, y verifiqué el alta y el
rechazo de claves malas.

**6. Comprobaciones de cada tanda.**
`dotnet build`: 0 errores, 0 avisos. `dotnet test`: 149 correctas, 0 con error. Cuatro
versiones publicadas en GitHub con su SHA-256.

### 10.2 Por qué creo que falla la conexión

Ordenado por peso. Los cinco primeros son hechos comprobados en el código y en los registros.
El sexto es mi hipótesis.

**(1) El motor de túneles con slots nunca se ejecuta.**
El supervisor tiene la lista de slots y la función que abre cada túnel:

```csharp
// RedP2P/P2PTunnelSupervisor.cs
RegistrarSlot(SlotP2P,     ConfigRed.PuertoApiP2P);   // 195
RegistrarSlot(SlotWebNodo, 8082);                     // 196
RegistrarSlot(SlotDao,     7892);                     // 197
RegistrarSlot(SlotMundo,   ConfigRed.PuertoMotorWs);  // 198  (8911)
```

Pero `IniciarSupervisorAsync()` y `ActivarSlotAsync()` **no se llaman desde ningún sitio**.
El túnel que sí se abre sale de la clase antigua `P2PTunnelManager`, que no conoce slots.
Conclusión: el trabajo del slot `mundo` **está en una clase que no corre**. El mundo nunca
tiene túnel.

**(2) El mundo 3D no abre su red al arrancar.**
El registro de toda la sesión **no tiene ni una línea de `ChunkManager`** y el puerto 8911
nunca escucha. La razón está en el árbol del motor:

- `project.godot` solo tiene tres autoloads: `OptimizadorAvatares`, `Avatares` y
  `PhantomCameraManager`. `ChunkManager` no es autoload.
- `ChunkManager` se instancia con la escena de la isla
  (`ESCENAS/…/ISLA3Dblock.tscn`) y arranca en su `_ready()` (línea 299).
- `Boot.gd` solo lo nombra en comentarios (líneas 65, 70 y 136).

Mientras el jugador está en la DAO, **no hay red de mundo**. Y sin red de mundo no hay a
quién conectarse ni qué anunciar.

**(3) Sin mundo, la DAO responde a sí misma.**
En `ServicioConexionModular.gd`, la función `solicitar()` solo pasa por RPC si hay un
`multiplayer_peer` conectado. Si no lo hay, cae en `solicitud_local`:

```gdscript
var peer: MultiplayerPeer = api_multijugador.multiplayer_peer if api_multijugador != null else null
if peer != null and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
    ...
if OS.get_environment("WVP_LAUNCH_SERVER") == "1" or DirAccess.dir_exists_absolute(_raiz_ipc.path_join("requests")):
    return await solicitud_local(metodo, ruta, datos)
```

El buzón existe siempre (lo crea `_crear_buzones()`), así que **siempre** se responde en
local. Ese es el motivo de que la lista de vecinos solo tenga lo tuyo y de que la barra diga
`Cadena: solo este nodo`. No es un fallo de la señal: es que no hay sesión compartida.

**(4) El servidor modular C# no arranca.**
`WoldVirtualP2P3D.Servidor` tiene `/api/dao/register`, `/api/dao/members` y `/api/senal`, pero
solo se lanza si `WVP_LAUNCH_SERVER=1`, y esa variable **no se define en ningún punto del
código C#**. Nunca hay servidor compartido al que apuntar.

**(5) La comprobación del túnel falla siempre.**
De `tunnel.log`:

```
16:55:16 Túnel activo (Cloudflare Quick Tunnel): https://donald-admit-salon-trademark…
16:56:39 Túnel activo (Cloudflare Quick Tunnel): https://tower-teacher-leaves-bright…
16:57:09 Health-check sin respuesta 1/3
16:57:39 Health-check sin respuesta 2/3
16:58:09 Health-check sin respuesta 3/3
16:58:09 URL sin respuesta 3 veces; se relanzará el túnel
```

Dos detalles: se abren **dos túneles casi a la vez**, y ninguno responde. Aunque el mundo
estuviera abierto, el invitado no tendría una URL viva que usar. Sin la comprobación en
verde no se puede anunciar `urlMundo` con confianza.

**(6) Hipótesis que no he podido probar.**
Creo que, aun arreglando lo anterior, la primera conexión fallaría por el arranque en frío
del §6 R2: sin servidor central y sin baliza en otra red, el invitado necesita la primera
URL. No lo he comprobado porque **nunca hubo dos visores en dos equipos**. No afirmo que
esto sea un fallo; es lo que falta por medir.

### 10.3 Qué no pude probar, y por qué

| Prueba | Motivo |
|---|---|
| Dos visores en un PC | Mutex de instancia, puertos fijos 7890/8911/3030 y `SesionUnicaGuarda` |
| Dos visores en dos PCs | No hay un segundo equipo disponible en esta sesión |
| Arrancar el motor desde `src/MTBGT` | `Parse Error: Could not find type "PhantomCameraHost"` |
| Reexportar el `.pck` | Depende del punto anterior |
| Ver el mundo compartido | No hay red de mundo (8911 cerrado) |

### 10.4 Qué no sé

- Si `ChunkManager`, una vez arrancado, resuelve bien el rol de anfitrión e invitado con la
  URL del túnel.
- Si el WebSocket sobrevive a un túnel HTTP de Cloudflare con el tráfico del chunk.
- Si la firma de la señal se verifica de verdad al ingerir señales de otro nodo.
- Cuántos nodos aguanta la cadena antes de saturar el portal.

Cada una de estas preguntas necesita la prueba de dos equipos del §7 CA2.

---

*Sección añadida el 13/12/2026 tras la sesión de trabajo. No se ha borrado ninguna sección
anterior del plan.*


---

## 11. Plan de desarrollo técnico — Cadena P2P 1 → 2 → N (investigación del 13/12/2026, base `v2.9.11`)

> Sección nueva. Complementa el §3, el §9 y el §10, y no sustituye a ninguno. Fase de diagnóstico y planificación: **no se cambia la arquitectura hasta que se apruebe este plan**.

### 11.1 Diagnóstico raíz (causa → efecto)

| # | Causa (evidencia) | Efecto en U1 → U2 → UN |
|---|---|---|
| **R1** | **Hay dos motores de túnel distintos y ninguno es el supervisor.** `RedP2PServicio` crea `P2PTunnelManager(7890)` (`RedP2PServicio.cs:49`) y lo arranca en `IniciarP2P` (`MainWindow.Red.cs:623`). A la vez, `EstablecerTunelEfimeroAsync()` (`MainWindow.Red.cs:649`, 943-1060) abre un **segundo** `cloudflared` contra el WebNodo (`8082`) con plantillas escritas a mano **fuera de `CatalogoProveedoresTunel`**, rompiendo la regla `QA-TUNEL-MOTOR-UNICO`. Nadie instancia `P2PTunnelSupervisor` (los slots `mundo`/`dao` no corren). | Explica los dos túneles casi simultáneos de `16:55:16` y `16:56:39`: uno es `7890` y el otro es WebNodo. No es un relanzamiento del mismo túnel. |
| **R2** | **El health-check vigila el túnel equivocado y con una sonda débil.** `P2PTunnelManager.VigilarSaludAsync` (`P2PTunnelManager.cs:272-310`) ejecuta un `HEAD /` cada `20 s`, con timeout de `10 s` y `3` fallos máximos. Ese túnel apunta a `7890`, un `HttpListener` con prefijos `localhost`/`127.0.0.1` (`P2PNodo.cs:52-53`). La plantilla Cloudflare del catálogo (`CatalogoProveedoresTunel.cs:63`) **no lleva `--http-host-header`**, mientras que la de WebNodo sí lo lleva (`MainWindow.Red.cs:1009`). Hipótesis por orden: (a) el subdominio `trycloudflare.com` recién creado aún no resuelve desde la propia máquina (caché DNS negativa), fallando por DNS/timeout aunque el túnel esté vivo; (b) aunque resuelva, `http.sys` rechaza el `Host` público (`400 Invalid Hostname`), y un `GET /senal` remoto en `7890` nunca llega al nodo. | Se relanza en bucle y se publica una URL que se mata a los `60-80 s`. |
| **R3** | **El invitado no abre su propio túnel ni emite señal encadenable.** Si llega `_urlAmigoPendiente`, se omite `EstablecerTunelEfimeroAsync()` (`MainWindow.Red.cs:648-649`), y `_urlPublica` acaba con la URL del anfitrión (`MainWindow.Red.cs:965`). | U2 nunca produce una URL propia y U3 no puede colgarse de U2. La cadena queda en estrella con un único punto de fallo, incumpliendo el §3.1 y `CA3`. |
| **R4** | **La señal se publica vieja y a veces vacía.** `IniciarCadenaAsync` asigna `Nodo.SenalPropia` **una sola vez** (`RedP2PServicio.cs:107`), antes de que exista el túnel. Además, `urlMundo` es la URL del portal con `?invitacion=` (`MainWindow.Red.cs:630`), no un túnel real del motor. `/api/senal` del WebNodo solo se actualiza en `CadenaCambiada`. | Quien consulta la señal inicialmente recibe datos vacíos o desactualizados respecto al túnel activo. |
| **R5** | **Firma `D12`/`CA4` basada en HMAC con `TokenSesionP2P` como secreto** (`SenalInvitacion.cs:87-105`, `MotorCadenaInvitacion.cs:99`). Solo la verifica quien ya tiene el token, pero ese mismo token viaja **dentro** de la señal pública (`Invitacion = secreto`, `RedP2PServicio.cs:125`), por lo que la firma no protege frente a terceros que lean `/api/senal`. Cada anfitrión genera su propio token, de modo que un nodo unido por otra rama rechaza señales legítimas. | Impide validar señales entre ramas distintas de la cadena y anula la protección frente a suplantación. Hay que decidir: Ed25519 por nodo (clave pública en la señal ligada a `nodoId`) más un token de malla que no se publique. |
| **R6** | **El mundo (`8911`) no escucha.** `ChunkManager` solo existe dentro de `ISLA3Dblock.tscn` y arranca en `_ready()` (`ChunkManager.gd:299`). Con la DAO abierta no se ejecuta `create_server` (`ChunkManager.gd:420, 875`). El proxy WebSocket del WebNodo (que reenvía `?invitacion=` a `8911`) apunta a un puerto cerrado. | No hay red de mundo activa: ni avatares ni islas remotas. |
| **R7** | **La DAO compartida se resuelve siempre en local.** En `ServicioConexionModular.gd:56`, si no hay `multiplayer_peer` se cae en `solicitud_local`, porque el buzón `requests/` siempre existe. `WVP_LAUNCH_SERVER` y `WVP_SERVER_EXE` (`ServicioConexionModular.gd:127-139`) no se definen en C#, así que el servidor modular `8765` (`/api/dao/members`, `/api/dao/register`, `/api/senal`) nunca arranca. | Aparece `Cadena: solo este nodo` y la lista de vecinos solo muestra el propio registro. |
| **R8** | **No se puede reexportar el `.pck`.** El addon `addons/phantom_camera` **sí existe** y está activado en `project.godot:21,30`. El error `Could not find type "PhantomCameraHost"` encaja con la ausencia de la caché de clases globales (`.godot/global_script_class_cache.cfg`, excluida de git) al abrir o exportar en frío. | Bloquea abrir el proyecto desde `src/MTBGT` y reexportar cambios de GDScript al `.pck`; se corrige con una pasada de importación headless antes de abrir o exportar. |
| **R9** | **No hay prueba con dos instancias en un PC.** `WVP_INSTANCE_ID` solo se lee en `Services/InstanciaUnica.cs:173`. Los puertos `7890`/`8911`/`3030` son fijos y `SesionUnicaGuarda` bloquea la segunda sesión. | Impide validar `CA2` en una sola máquina sin disponer de dos equipos físicos. |

En síntesis: la conexión falla por la suma de **R1+R2** (no hay URL viva y estable), **R3+R4** (la señal no se encadena), **R6+R7** (no hay mundo ni DAO compartidos a los que conectarse) y **R8+R9** (no se puede probar ni publicar el arreglo).

---

### 11.2 Qué se expone por túnel (hoy vs. objetivo)

| Servicio | Puerto | ¿Túnel hoy? | Objetivo |
|---|---|---|---|
| **API P2P (`P2PNodo`)** | `7890` | Sí, sin `--http-host-header` y con sonda fallida | Se integra en el WebNodo y deja de necesitar túnel propio. |
| **WebNodo** (portal + `/api/senal` + `/api/p2p-status` + proxy WS) | `8082` | Sí, con plantilla fuera del catálogo | **Único túnel público por nodo**, gestionado por `CatalogoProveedoresTunel`. |
| **Mundo (WebSocket Godot)** | `8911` | No (puerto cerrado al inicio) | Por el proxy WS del WebNodo (`/ws?invitacion=`) o por el slot `mundo`. A decidir en Hito 1 midiendo si el WS aguanta con Cloudflare. |
| **Servidor modular DAO** | `8765` | No (no arranca) | Accesible a través del proxy del WebNodo (`/dao/*`). |
| **Slot `dao` (`P2PTunnelSupervisor`)** | `7892` | Slot registrado y no usado | Revisar si se retira al unificar todo en WebNodo o se absorbe en el catálogo único. |

---

### 11.3 Arquitectura objetivo (flujo)

```mermaid
sequenceDiagram
    participant U1 as "Visor U1 - Anfitrión"
    participant T1 as "Túnel Único U1"
    participant U2 as "Visor U2 - Invitado/Relé"
    participant T2 as "Túnel Único U2"
    participant U3 as "Visor U3 - Nuevo nodo"

    U1->>U1: Arranca WebNodo 8082 + DAO 8765 + Mundo 8911
    U1->>T1: Abre túnel único tras OK local en /api/info
    T1-->>U1: URL pública estable tras health-check verde
    U1->>U1: Firma señal Ed25519 y publica en /api/senal

    U2->>T1: GET /api/senal
    T1-->>U2: Señal U1 con urlMundo y peers
    U2->>U2: Verifica firma Ed25519 y registra U1
    U2->>T1: Conecta cliente WS mundo wss U1 /ws
    U2->>T2: Abre su propio túnel único y publica señal con peers U1
    U2->>T1: POST /api/senal para anunciar U2

    U3->>T2: GET /api/senal desde enlace de U2
    T2-->>U3: Señal U2 con lista peers U1 y U2
    U3->>T1: Conecta al mundo y gossip con U1 y U2
```

1. **Alta (U1):** se arranca primero el WebNodo (`8082`), después el servidor modular (`8765`) y el mundo (`8911`, rol anfitrión), y solo entonces el túnel único. La sonda local (`/api/info`) debe estar en verde antes de lanzar `cloudflared`.
2. **Anuncio:** cuando el health-check de la URL pública pasa (`GET /api/p2p-status` contra la URL pública, con reintento DNS), se construye la señal (`urlPortal`, `urlMundo`, `peers[]`, `ts`, `ttl=60`, firma Ed25519 y clave pública) y se publica en `/api/senal`. La señal se regenera en cada latido.
3. **Consumo (U2):** U2 abre `https://<U1>/?invitacion=…` → consulta `GET /api/senal` → verifica la firma → registra a U1 → se conecta al mundo de U1 como cliente (`wss://<U1>/ws?invitacion=`) → abre **su propio** túnel y publica su señal con `peers=[U1]` → envía `POST /api/senal` a U1.
4. **Propagación:** en cada latido (≈`20 s`), los nodos hacen gossip (`GET`/`POST /api/senal`) con los pares vivos, deduplicando por `nodoId`.
5. **U3:** entra por cualquier URL viva (U1 o U2) y aprende todos los `peers[]` de la cadena.
6. **Poda y migración:** si caduca el TTL (`3` latidos sin respuesta), el nodo se poda. Si cae el anfitrión del mundo, el nodo vivo más antiguo pasa a anfitrión (reutilizando `session_host.txt`) y el resto reconecta con backoff (`CA3`).
7. **Cierre:** `Detener()` mata el proceso de túnel y `TunnelProcessRegistry.Olvidar` limpia el registro (`CA5`).

---

### 11.4 Plan por fases (P0 / Hito 1 primero)

| Fase | Tareas | Archivos | Criterio de aceptación | Riesgo / mitigación |
|---|---|---|---|---|
| **H0 — Desbloqueo de pruebas (`C8`, `C7`)** | Crear script `STM_QA/godot_reimport.ps1` (`Godot_v4.7.2-stable_win64.exe --headless --path src/MTBGT/WoldVirtualP2P3D --import`) previo a abrir/exportar y un preset de export reproducible. Extender `WVP_INSTANCE_ID=N` para desplazar puertos (`7890+N·10`, `8911+N`, `3030+N`, `8765+N`), IPC y perfil, relajando `SesionUnicaGuarda` solo en modo desarrollo. | `project.godot`, `Services/InstanciaUnica.cs`, `RedP2P/ConfigRed.cs`, `Seguridad/SeguridadSesionUnica/SesionUnicaGuarda.cs` | El `.pck` se exporta sin errores de parseo (`PhantomCameraHost`) y arrancan dos instancias simultáneas en un mismo PC. | Que `SesionUnicaGuarda` quede relajada en producción → controlarlo mediante bandera de compilación o variable exclusiva de desarrollo. |
| **H1a — Un solo motor de túnel (`C1`, `C6`)** | Llevar la plantilla de WebNodo a `CatalogoProveedoresTunel` con `--http-host-header`; un único túnel por nodo; health-check por `GET` contra endpoint conocido, espera inicial y reintento DNS (o resolución vía `1.1.1.1`); no anunciar la URL hasta el primer OK. Retirar o absorber `P2PTunnelSupervisor`. | `RedP2P/CatalogoProveedoresTunel.cs`, `RedP2P/P2PTunnelManager.cs`, `HerraMientas/MainWindow.Red.cs`, `RedP2P/P2PTunnelSupervisor.cs` | Un solo `cloudflared` por nodo en el Administrador de tareas; `10 min` sin `Health-check sin respuesta`; `0` procesos huérfanos al cerrar (`CA1`, `CA5`). | Inestabilidad del proveedor gratuito → probar `localhost.run` como respaldo inmediato. |
| **H1b — Mundo al arrancar (`C2`, `C3`)** | Extraer/arrancar el servicio de red del mundo como autoload (o desde `Boot.gd`) para abrir `8911` al iniciar el visor, independiente de la escena de la isla, exponiendo `urlMundo` a través del proxy WS del WebNodo. | `gdscrip/ChunkManager.gd`, `gdscrip/Boot.gd`, `project.godot`, `Services/WebNodoService.cs` | El log muestra líneas de `ChunkManager`, `8911` queda en `LISTEN` (`netstat`) y el WebSocket responde a través del túnel. | El WebSocket puede no aguantar sobre Cloudflare Quick Tunnel → medirlo en prueba real; si falla, usar el slot `mundo` dedicado. |
| **H1c — Señal encadenable (`B6`, `R3`, `R4`, `CA4`)** | Hacer que el invitado también abra su propio túnel; regenerar la señal en cada latido; firmar con Ed25519 por nodo; no incluir el token secreto en el payload público de la señal. | `RedP2P/SenalInvitacion.cs`, `RedP2P/MotorCadenaInvitacion.cs`, `RedP2P/RedP2PServicio.cs`, `RedP2P/RegistroNodos.cs`, `HerraMientas/MainWindow.Red.cs` | `/api/senal` de U2 lista a U1 en `peers[]` y U3 entra usando solo la URL de U2; tests xUnit de firma válida y rechazo de manipulaciones en verde. | Compatibilidad hacia atrás con `v2.9.11` → versionar el esquema con el campo `version`. |
| **H2 — DAO compartida (`C4`, `C5`)** | Que C# arranque el servidor modular (definiendo `WVP_LAUNCH_SERVER`/`WVP_SERVER_EXE` o lanzándolo directamente); en `solicitar()`, usar el nodo remoto vía señal cuando no haya `multiplayer_peer`; sincronizar `/api/dao/members` entre vecinos. | `gdscrip/ServicioConexionModular.gd`, `HerraMientas/MainWindow.*.cs`, `WoldVirtual3DP2P3D/Servidor/Program.cs`, `WoldVirtual3DP2P3D/Servidor/Modulos/DaoModule.cs` | U1 y U2 se ven mutuamente en la lista de vecinos de la DAO con su avatar correcto. | Conflictos de escritura concurrente → designar al anfitrión como autoridad del estado. |
| **H3 — Robustez y UI (`CA3`, `B7`)** | Poda automática por expiración de TTL, migración automática de anfitrión ante caída e indicador de cadena con conteo de nodos vivos. | `RedP2P/RegistroNodos.cs`, `HerraMientas/MainWindow.Red.cs` | Al matar U1, U2 y U3 permanecen conectados entre sí en menos de `60 s`. | Pérdida de estado durante la migración → reutilizar `session_host.txt` y reconexión con backoff. |

**Aislamiento de dependencias secundarias (`F6`, `F8`, `D8`–`D11`, `D13`):**
- Blockchain local (`[Blockchain] No se encontró el script del servidor oficial`), LucIA Python (`AttributeError: 'int' object has no attribute 'get'`), RutasSync (`ModuleNotFoundError: No module named 'STM_HRTS'`) y las plantillas duplicadas de `webnodo/` **no bloquean el P0**.
- Durante el Hito 1 se desactivan por bandera o se degradan a aviso (no error bloqueante) y se resuelven en el Hito 4.
- Excepción: el indicador de estado de cadena en la UI (`D13`) se implementa en **H3**.

---

### 11.5 Plan de pruebas reproducible

1. **Prueba local en un PC (tras H0):**
   - Lanzar dos instancias con `WVP_INSTANCE_ID=1` y `WVP_INSTANCE_ID=2`.
   - Comprobar compilación y tests: `dotnet build` (`0` errores, `0` avisos) y `dotnet test` (todo en verde).
   - Verificar puertos en escucha: `netstat -ano | findstr "8911 8912 7890 8765"`.
   - Verificar señales locales: `curl http://127.0.0.1:<puerto>/api/senal`.
2. **Prueba por túnel (dos PCs o PC + VM sin LAN compartida):**
   - Arrancar U1 y anotar su URL pública de sesión.
   - Desde otra red, verificar `curl https://<U1>/api/p2p-status` y `curl https://<U1>/api/senal`.
   - Abrir la URL de U1 en U2; verificar que U2 genera su propia URL y que `GET https://<U2>/api/senal` incluye a U1 en `peers[]`.
   - Conectar U3 usando únicamente la URL de U2.
   - Matar el proceso de U1 y verificar poda por TTL y continuidad de la malla U2 ↔ U3.
3. **Logs y métricas a revisar:**
   - `tunnel.log`: un único `Túnel activo` por nodo y `0` entradas de `Health-check sin respuesta`.
   - Log de Godot: presencia de líneas de `ChunkManager` y eventos `peer connected`.
   - Latencia del WebSocket de mundo sobre el túnel y conteo de procesos `cloudflared` antes y después de cerrar los visores (`0` huérfanos).
4. **Comprobación visual:**
   - Avatar remoto visible y moviéndose en tiempo real en ambos visores.
   - Isla del otro usuario visible.
   - Lista de miembros de la DAO con `2+` participantes y sin copia duplicada propia.
   - Barra de estado mostrando `Cadena: N nodos`.
5. **Puerta de etiquetado:**
   - Superar `CA1`–`CA6` más la prueba real de `2+` nodos documentada (capturas y logs adjuntos al issue) antes de etiquetar `v2.9.12`.

---

### 11.6 Re-plan si

- La medición en prueba real demuestra que el WebSocket del puerto `8911` no aguanta a través de Cloudflare Quick Tunnel.
- Tras ejecutar la reimportación headless de Godot, `PhantomCameraHost` sigue sin resolverse.
- La migración de anfitrión en `ChunkManager.gd` no resulta viable sin rehacer el netcode.

---

## 12. Integración de la arquitectura de rotación de túneles (`TNLC#`) en el visor actual

> **Sección añadida el 14/12/2026. Solo documentación: en esta entrega no se modifica código.**
> Desarrolla cómo llevar el prototipo [`TNLC#`](../../VSC%23/Visor3Ddesarrollo/TunelesSshAlternativos/TNLC%23/README.md)
> al visor que hoy se publica. Complementa el §11 y no sustituye ninguna fase anterior.

### 12.1 Punto de partida y versiones de referencia

| Referencia | Qué aporta | Implicación para integrar `TNLC#` |
|---|---|---|
| **`v2.9.7`** | Ventana inicial con logo y botón «Empezar»; voz de LucIA; HUD del mundo; **registro de sesiones P2P** (nonce obligatorio, IDs opacos, secreto por sesión para latido/baja, época persistente, `WVP_REGISTRO_URL`); arreglo del bucle IPC de la DAO; gate de merge. | La rotación no debe arrancar antes de «Empezar» ni demorar la DAO. **Cambiar de URL no debe crear una sesión nueva en el registro**: se conserva `sessionId` y secreto, y solo se actualiza la URL con el mismo latido. |
| **`v2.9.11`** | Corrige el registro propio duplicado (`esPropio`) y normaliza la ruta de avatar a id. Sigue fallando el health-check del túnel, el mundo `8911`, la DAO compartida y la cadena «solo este nodo». | `TNLC#` ataca **solo** el health-check y la rotación. No promete mundo, DAO ni cadena: eso sigue en H1b/H2 del §11. |
| **`v2.9.12.1`** (latest) | Vista previa de la cadena P2P `1 → 2 → 3 → N`, apertura temprana del mundo `8911`, DAO compartida, preferencia por Cloudflare Quick Tunnel y barra de enlace oculta (negociación interna). | Es la base real de integración. La rotación debe convivir con la cadena y el registro; no puede reintroducir el doble motor ni ocultar el estado del túnel. |
| **Issue #233** | Deudas: (1) apretón de manos LAN sin token; (2) `BannerP2P` oculto; (3) `429` en Cloudflare y `502` en SSH; (4) `VERSION.json` desfasado; (5) hallazgos `MEDIA` en `STM_DEF`. | La deuda 3 es exactamente el objeto de `TNLC#`. Las deudas 1 y 2 condicionan la UI; la 4 y la 5 son puerta de entrega, no código de túnel. |

### 12.2 Qué resuelve `TNLC#` y qué no

| Deuda de #233 | ¿La resuelve `TNLC#`? | Observación |
|---|---|---|
| **1. Apretón de manos LAN sin `?invitacion=`** | **No.** | La rotación no autentica. El intercambio de token firmado o canal de confianza local sigue siendo trabajo de H1c y de seguridad. La señal pública **nunca** debe llevar el token. |
| **2. `BannerP2P` oculto** | **Parcial.** | Se añade un indicador de proveedor y un botón de copiar enlace **solo** cuando no haya descubrimiento remoto automático. La barra no vuelve a mostrarse en el flujo LAN normal. |
| **3. `429` en `trycloudflare.com` y `502` en SSH** | **Sí. Es el núcleo.** | El `RotadorTuneles` ya implementa backoff con jitter, cuarentena de 10 min, clasificación de `429`/`5xx` y rotación a srv.us/Pinggy/localhost.run/serveo. |
| **4. `VERSION.json` desfasado** | **No.** | Checklist de release: actualizar `src/VERSION.json`, ejecutar `test_version_unica.py --fijar` y etiquetar. |
| **5. Hallazgos `MEDIA` en `STM_DEF`** | **No.** | La puerta de calidad se mantiene; se documentan los hallazgos preexistentes, no se saltan. |

### 12.3 Condición previa: un solo motor de túnel

Según el §11.1 (R1) y el informe #232, el fallo de conexión nace de **dos motores de túnel**:

- `P2PTunnelManager` abriendo `7890`.
- `MainWindow.Red.cs` abriendo a mano un segundo `cloudflared` contra `8082` con plantillas **fuera** de `CatalogoProveedoresTunel`.

`TNLC#` no arregla eso por sí solo: lo **presupone cerrado**. La integración empieza por dejar un único dueño de los procesos:

```
P2PTunnelSupervisor  (único motor, un bucle por slot)
   ├── CatalogoProveedoresTunel   fuente única de args, patrón y política
   ├── RotadorTuneles             orden, fallos, cuarentena, renovación
   ├── TurnoProveedor             1 conexión por proveedor
   ├── GestorProcesosTunel        lanza, parsea URL, mata el árbol
   ├── VerificadorSalud           GET /api/info, 429/5xx/timeout
   └── SupervisorRotacion         publica URL, vigila, rota/renueva
```

Regla: `P2PTunnelSupervisor` es el único que abre procesos. `P2PTunnelManager` y
`EstablecerTunelEfimeroAsync()` se retiran o se convierten en envoltorios sin plantillas
propias. Se mantiene `QA-TUNEL-MOTOR-UNICO`.

> **Matiz sobre §9.1 (C1) y §11.4 (H1a).** Esas secciones dejan abiertas dos opciones:
> arrancar el supervisor o retirarlo y llevar los slots a `P2PTunnelManager`. El §12 elige
> explícitamente la primera: **se conserva `P2PTunnelSupervisor`** (ya tiene los cuatro slots)
> y se retira el túnel manual de `MainWindow`/`P2PTunnelManager`. No es una contradicción: es
> la decisión de implementación que permite enchufar `SupervisorRotacion` sin duplicar slots.

### 12.4 Cambios por fichero

| Fichero | Cambio |
|---|---|
| `RedP2P/CatalogoProveedoresTunel.cs` | Añadir `VidaMaxima`, `RenovarAntes`, `UmbralFallos` y `Cuarentena` al record (o un diccionario de políticas). Añadir `srv.us`, `pinggy` y `zrok` en orden. Incluir `--http-host-header` en la plantilla de Cloudflare (R2 del §11.1). |
| `RedP2P/Tuneles/RotadorTuneles.cs` (nuevo) | Porte de `TNLC#/Rotacion/RotadorTuneles.cs`. Lógica pura con reloj inyectable y pruebas. |
| `RedP2P/Tuneles/TurnoProveedor.cs` (nuevo) | Porte del mutex por proveedor. Evita el `1 túnel/IP` de localhost.run. |
| `RedP2P/Tuneles/VerificadorSalud.cs` (nuevo) | Health-check `HEAD` con reintento `GET` y clasificación `2xx/3xx/401/403/404` = vivo; `429/5xx/timeout` = fallo. |
| `RedP2P/Tuneles/GestorProcesosTunel.cs` (nuevo) | Lanzamiento, parseo de URL, timeout y limpieza del árbol de procesos. |
| `RedP2P/Tuneles/SupervisorRotacion.cs` (nuevo) | Bucle de un slot: lanzar → health → publicar → vigilar → rotar o renovar. |
| `RedP2P/P2PTunnelSupervisor.cs` | Sustituir `BucleSlotAsync` e `IntentarProveedorAsync` por `SupervisorRotacion`. Mantener `TunnelProcessRegistry` y exponer eventos de URL, rotación y caída. |
| `RedP2P/P2PTunnelManager.cs` | Retirar la apertura de túnel o reducirla a fachada del supervisor. No debe quedar ninguna plantilla `cloudflared`/`ssh` fuera del catálogo. |
| `HerraMientas/MainWindow.Red.cs` | Eliminar la plantilla manual de `EstablecerTunelEfimeroAsync()`. Arrancar el supervisor **después** de que `/api/info` local responda. Suscribirse a `UrlPublicada`, `RotacionOcurrida` y `TunelCaido`. |
| `Services/WebNodoService.cs` | Sin cambios de contrato. El health-check apunta a `/api/info`; opcionalmente añadir `/api/tunel` de diagnóstico (proveedor, desde cuándo, última rotación). |
| `RedP2P/RedP2PServicio.cs`, `MotorCadenaInvitacion.cs`, `RegistroNodos.cs`, `SenalInvitacion.cs` | Al cambiar la URL: actualizar la señal y el registro con el **mismo** `sessionId`/secreto, re-firmar, re-latir y **revocar la URL vieja** tras el primer OK de la nueva. |
| `HerraMientas/MainWindow.xaml.cs`, ventana inicial | No abrir túnel antes de «Empezar». No demorar `IniciarBucleIpcDao()`. No tocar la voz de LucIA ni el HUD de `v2.9.7`. |
| `src/VERSION.json`, `tests/STM_test3/test_version_unica.py` | Actualizar versión y hash en la entrega; ejecutar `--fijar`. |
| `.csproj` del visor y del Servidor | Si `TNLC#` no se mueve a `RedP2P/Tuneles/`, enlazar solo `Modelos/`, `Catalogo/`, `Rotacion/` y `Utilidades/` con `<Compile Include>`. **No** enlazar `Program.cs` ni `Pruebas/`. |

### 12.5 Fases de integración

| Fase | Tareas | Criterio de aceptación | Depende de |
|---|---|---|---|
| **I0 — Línea base** | Congelar `v2.9.12.1`; contar procesos `cloudflared` por nodo; decidir `P2PTunnelSupervisor` como único motor; bandera temporal `WVP_TUNNEL_ROTATION=0`. | Un solo proceso de túnel por nodo antes de tocar código; la bandera devuelve el flujo actual. | — |
| **I1 — Catálogo y política** | Añadir srv.us, Pinggy y zrok; campos de política; `--http-host-header`; pruebas de orden y de patrón de URL. | `CatalogoProveedoresTunel` es la única fuente; ninguna plantilla manual; pruebas en verde. | H1a (§11.4) |
| **I2 — Rotador puro** | Portar `RotadorTuneles`, `TurnoProveedor` y `VerificadorSalud`; convertir las autopruebas de `TNLC#` a xUnit en `Tests/`. | Orden, 3 fallos → cuarentena, expiración a 10 min, renovación de Pinggy a 55 min y clasificación `429/5xx` cubiertas. | I1 |
| **I3 — Un solo motor** | Portar `GestorProcesosTunel` y `SupervisorRotacion`; cablear `P2PTunnelSupervisor`; `MainWindow` arranca solo tras `/api/info` local; retirar el túnel manual y el de `P2PTunnelManager`. | Un `cloudflared` por nodo; `10 min` sin «Health-check sin respuesta»; `0` huérfanos al cerrar. | I2, R1 cerrado |
| **I4 — Cadena y registro** | Re-publicar señal y registro al rotar; conservar sesión/secreto; revocar URL vieja; TTL y latido. | Tras una rotación, `RegistroNodos` y `/api/senal` muestran la URL nueva; la vieja deja de responder al expirar el TTL. | I3, H1c |
| **I5 — UI** | Indicador de proveedor activo y modo degradado; botón «copiar enlace» solo si no hay descubrimiento remoto; deuda #2 de #233. | El usuario ve qué túnel usa y puede invitar por Internet sin reabrir `BannerP2P` en el flujo LAN. | I3 |
| **I6 — QA y release** | Inyección de `429`/`502`, prueba de dos instancias, `dotnet build`/`dotnet test`, `STM_DEF`, `VERSION.json`, etiqueta. | Criterios de §7 y §12.9; deudas 4 y 5 de #233 cerradas o documentadas. | I3–I5 |

Orden recomendado: **I0 → I1 → I2 → I3 → I4 → I5 → I6**. I1 e I2 pueden ir en paralelo si el
catálogo no cambia de firma.

### 12.6 Cableado mínimo

```csharp
// MainWindow.Red.cs — tras comprobar que /api/info local responde
var rotador = new RotadorTuneles(CatalogoProveedoresTunel.ObtenerProveedores());
using var supervisor = new SupervisorRotacion(
    rotador,
    slot: P2PTunnelSupervisor.SlotWebNodo,
    intervaloSalud: TimeSpan.FromSeconds(20));

supervisor.UrlPublicada += (slot, url, degradado) =>
{
    _urlPublica = url;
    ActualizarIndicadorTunel(proveedor: rotador.EstadoDe(rotador.Proveedores[0].Clave).ToString(), degradado);
    _ = MotorCadenaInvitacion.PublicarSenalAsync(url, degradado);
};

supervisor.RotacionOcurrida += evt =>
    TunnelLogger.Escribir(slot, $"Rotación {evt.ClaveAnterior} → {evt.ClaveNueva}: {evt.Causa}", "WARN");

await supervisor.EjecutarAsync(8082, tokenSesion);
```

El ejemplo es orientativo: los nombres definitivos se ajustan al portar los ficheros. La
regla es que **nadie más** abra un proceso de túnel.

### 12.7 Compatibilidad con `v2.9.7` y `v2.9.12.1`

- **Registro de sesiones P2P (`v2.9.7`).** La rotación cambia la URL, no la identidad. Se
  conserva `sessionId`, nonce y secreto por sesión; se actualiza la URL con el mismo latido y
  se da de baja la anterior. Crear una sesión nueva por rotación rompería el registro y la
  cadena.
- **IDs opacos.** Ni `tunnel.log` ni la UI deben exponer IP, token de invitación ni secreto de
  sesión. El log guarda clave de proveedor y causa.
- **Arranque (`v2.9.7`).** La ventana inicial, el logo y «Empezar» no se tocan. El primer túnel
  nace después de «Empezar» y después del health local.
- **DAO (`v2.9.7`).** `IniciarBucleIpcDao()` sigue arrancando con la ventana. La rotación no
  puede reintroducir la espera de 15 s.
- **Cadena y mundo (`v2.9.12.1`).** La rotación no sustituye la cadena: solo le entrega una URL
  viva. Si el túnel rota, la cadena debe re-anunciar; si el mundo `8911` aún no escucha, la
  rotación no lo arregla (H1b).
- **Barra oculta (`v2.9.12.1` + deuda #2).** Se mantiene oculta por defecto. El nuevo
  indicador de túnel y el botón de copiar aparecen solo cuando no hay descubrimiento remoto.

### 12.8 Seguridad

- `StrictHostKeyChecking=no` y `UserKnownHostsFile=NUL` siguen siendo **solo** para túneles
  efímeros (decisión D4). Antes de producción se fijan fingerprints.
- La clave SSH de srv.us produce una URL estable y ligada al usuario: no va al repositorio ni
  a los logs.
- La rotación **no** sustituye la autenticación de la deuda #1. El token de invitación no se
  publica en `/api/senal` ni en la URL del túnel.
- La deuda R5 del §11.1 (firma HMAC con el token como secreto) sigue abierta. `TNLC#` no la
  toca; si se adopta Ed25519 por nodo, la rotación debe conservar la clave pública del nodo.
- Un proveedor gratuito publica el servicio en Internet: no exponer paneles de administración,
  secretos ni datos de jugadores sin autenticación.

### 12.9 Pruebas

1. **Unitarias (`I2`).** Porte de las 17 autopruebas de `TNLC#`: orden, cuarentena, expiración,
   renovación de Pinggy, jitter y clasificación de salud.
2. **`429` real o simulado.** Repetir lanzamientos desde la misma IP o usar un stub que
   devuelva `429`; comprobar que no hay más de un proceso por nodo y que la cuarentena evita
   el bucle de relanzamiento.
3. **`502` de SSH.** Forzar el fallo de serveo y verificar que se pasa al siguiente proveedor
   sin anunciar la URL caída.
4. **URL viva.** `tunnel.log` muestra `Rotación` y `URL` solo después del health-check; la URL
   vieja deja de responder tras el TTL.
5. **Registro y cadena.** Con dos instancias (`WVP_INSTANCE_ID=1/2`), el nodo que rota
   actualiza `RegistroNodos` y `/api/senal` sin cambiar `sessionId`.
6. **Huérfanos.** Cerrar el visor con túnel activo; `TunnelProcessRegistry` no deja procesos.
7. **No regresión.** `v2.9.7` (inicio, logo, voz, HUD), `v2.9.11` (filtro `esPropio`, avatar
   por id) y `v2.9.12.1` (indicador de cadena) siguen funcionando.

### 12.10 Riesgos y reversión

| Riesgo | Mitigación |
|---|---|
| Reintroducir el doble motor | Puerta `QA-TUNEL-MOTOR-UNICO` + prueba que cuenta procesos `cloudflared`. |
| `429` compartido por IP/NAT | Backoff exponencial con jitter, cuarentena 10 min y escalonado entre nodos. |
| Pinggy corta a los 60 min | Renovación a los 55 min con URL nueva y re-anuncio en cadena. |
| srv.us pierde la URL estable | Custodiar la clave SSH; documentar la rotación si se pierde. |
| Todos los proveedores en cuarentena | Modo «sin túnel» informado en UI; no bloquear el visor ni la DAO. |
| MITM en SSH | D4 aceptado solo en efímero; fingerprints antes de producción. |
| Rotación rompe el registro | Conservar `sessionId`/secreto y actualizar solo la URL. |

Reversión: durante el canario, `WVP_TUNNEL_ROTATION=0` restaura el flujo anterior. La bandera
se retira cuando I3 e I4 estén estables y las pruebas de dos instancias pasen.

### 12.11 Versión y entrega

- La integración apunta a **`v2.9.12.2`** o **`v2.9.13`**; no se reutiliza `v2.9.12.1`.
- Actualizar `src/VERSION.json` (hoy en `2.9.11` según #233.4), ejecutar `--fijar` y
  `tests/STM_test3/test_version_unica.py`.
- `dotnet build` y `dotnet test` con 0 errores y 0 avisos; `STM_DEF` con los hallazgos
  preexistentes documentados.
- Publicar con el gate de merge de `v2.9.7` y adjuntar evidencia de la prueba de dos nodos.

### 12.12 Definition of Done

1. Un solo `cloudflared`/`ssh`/`zrok` por nodo; ningún proceso huérfano al cerrar.
2. `10 min` sin `Health-check sin respuesta`; la URL solo se anuncia tras el primer OK.
3. `429` y `502` no provocan bucles: hay backoff, cuarentena y rotación observable.
4. Una rotación actualiza `RegistroNodos` y `/api/senal` conservando `sessionId`.
5. UI muestra proveedor y modo degradado; el enlace se puede copiar cuando no hay LAN.
6. `dotnet build`, `dotnet test`, `STM_DEF` y `version_unica` en verde.
7. `VERSION.json`, notas de release y documentación de `STM_DOC` actualizados.
8. Criterios `CA1`–`CA6` del §7 siguen vigentes y se validan en la prueba real de `2+` nodos.
