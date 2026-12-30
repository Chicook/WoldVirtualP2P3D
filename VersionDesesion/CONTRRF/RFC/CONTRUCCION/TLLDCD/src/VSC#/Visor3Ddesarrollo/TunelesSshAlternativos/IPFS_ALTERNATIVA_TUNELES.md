# IPFS como alternativa a los túneles del visor

| dato | valor |
|---|---|
| **Fecha** | 2026-12-13 |
| **Ámbito** | `Visor3Ddesarrollo`: WebNodo, portal, motor 8911, API P2P y validación LucIA |
| **Estado** | Análisis. No se modificó código del producto. |
| **Documento relacionado** | [`README.md`](./README.md) — proveedores de túnel y orden de respaldo |

## 1. Respuesta corta

IPFS **sí** puede sustituir el túnel para el archivo ZIP y para contenido estático.
IPFS **no** puede sustituir el túnel del portal en vivo, del WebSocket del motor ni de la API P2P.

El visor ya usa las dos cosas a la vez. IPFS no es un rival del túnel: es su complemento para los archivos grandes.

## 2. Qué hace hoy el visor

El flujo está en `p2pipfsCS/P2PWebNode.cs`:

1. Comprime el visor en un ZIP de unos 330 MB.
2. Abre un túnel al puerto 8082 y comparte `tunnelUrl/visor.zip`.
3. En paralelo, publica el ZIP en IPFS con un nodo Kubo local.
4. Crea una página `index.html`, la publica y obtiene una URL de gateway público.
5. Si el túnel falla, usa la URL de IPFS como enlace principal.
6. Si IPFS falla, sube el ZIP a Pixeldrain, GoFile, Transfer.sh o 0x0.st.

Componentes:

| Fichero | Función |
|---|---|
| `p2pipfsCS/P2PWebNode.cs` | ZIP, túnel, IPFS y CDN |
| `p2pipfsCS/IpfsManager.cs` | Descarga Kubo, inicia el daemon, API 5001 y gateway 8080 |
| `p2pipfsCS/IpfsPublisher.cs` | Publica archivos y directorios, fija el CID y genera URLs de gateway |
| `RedP2P/P2PTunnelSupervisor.cs` | Túneles de `p2p`, `webnodo`, `dao` y `mundo` |
| `RedP2P/ConfigRed.cs` | Puertos: 8911 motor, 7890 API P2P, 3030 portal, 8766 DAO |

## 3. Qué puede y qué no puede IPFS

| Función del visor | IPFS solo | Motivo |
|---|---|---|
| Descargar el ZIP del visor | **Sí** | El ZIP es un archivo inmutable. Se identifica por CID. |
| Servir una página estática | **Sí** | Un directorio con `index.html` se publica como un CID. |
| Portal con estado y API (`/api/info`, `/api/p2p-status`, `/api/senal`) | No | El portal responde con datos vivos. IPFS no ejecuta código. |
| WebSocket del motor (8911) | No | IPFS no mantiene una conexión bidireccional con un servidor local. |
| API P2P (7890) | No | Es una API HTTP viva, no un archivo. |
| Validación LucIA (8545 y 8766) | No | Necesita un servidor que escuche y responda. |
| Chat (`/chat`) | No | Es un proxy a un relay vivo. |

IPFS entrega **contenido por CID**. Un gateway HTTP traduce `https://<gateway>/ipfs/<CID>` a los bloques del archivo. No reenvía peticiones a un proceso local.

## 4. Disponibilidad: el punto débil

Publicar un CID no garantiza que el archivo esté siempre disponible.

- El código fija el CID en el nodo local con `pin add`. Eso evita que el recolector de basura lo borre en ese equipo.
- Si el visor se apaga y ningún otro nodo tiene los bloques, el gateway público no encuentra el archivo.
- El nodo usa `Routing.Type dhtserver`, UPnP y auto-relay. Eso ayuda a que otros nodos lo encuentren, pero no garantiza una transferencia rápida detrás de NAT.
- Un ZIP de 330 MB por un gateway público gratuito puede tardar mucho o agotar el tiempo de espera. Los gateways no son una CDN.

Para que el enlace sobreviva al cierre del visor hace falta **pinning remoto**:

| Servicio | Uso |
|---|---|
| Pinata | Fija el CID y sirve por su gateway |
| Filebase | Fija el CID con API compatible con S3 |
| Storacha (web3.storage) | Fija el CID y da una URL estable |

El proyecto ya usa `gateway.pinata.cloud` como gateway, pero **no fija** el contenido allí. Añadir pinning remoto requiere una cuenta y una clave de API. La clave no debe ir al repositorio ni a los logs.

## 5. Arquitectura recomendada

Mantener el túnel para lo vivo y usar IPFS para lo pesado:

```
Visor del anfitrión
├── Portal 3030 ──────────────► túnel (Cloudflare o SSH)
├── Motor 8911 (WebSocket) ───► túnel
├── API P2P 7890 ─────────────► túnel
└── ZIP del visor 8082
    ├── IPFS local ───────────► gateway público (CID)
    ├── Pinning remoto ───────► Pinata / Filebase / Storacha
    └── CDN de respaldo ──────► Pixeldrain / GoFile / Transfer.sh
```

Ventajas:

- El túnel mueve poco tráfico: solo el portal y el WebSocket.
- El límite de 200 peticiones en vuelo de Cloudflare Quick Tunnel deja de ser un problema.
- El ZIP se descarga por IPFS o por CDN, no por el túnel.
- El enlace del ZIP puede ser estable si se fija el CID en un servicio remoto.

## 6. Si se quiere quitar el túnel de la parte viva

Hay tres caminos. Ninguno está en la configuración actual.

### 6.1 Conexión directa

Abrir un puerto en el router y usar la IP pública. Es lo que el túnel evita. No sirve para usuarios detrás de CGNAT.

### 6.2 libp2p, WebRTC o WebTransport

Añadir una capa P2P nueva al visor. El navegador o el cliente se conectan al anfitrión sin túnel HTTP. Es un cambio grande: hay que transportar el WebSocket del motor y la API P2P por esa capa.

### 6.3 `ipfs p2p`

Kubo tiene `ipfs p2p` para reenviar TCP sobre libp2p. Es experimental y el cliente debe ejecutar Kubo o un cliente compatible. No es un reemplazo directo de una URL HTTPS para el navegador.

## 7. Cambios concretos si se implementa

No se hicieron cambios de código. Para llevar la alternativa a producción:

1. Añadir un servicio de pinning remoto en `IpfsPublisher` (Pinata, Filebase o Storacha).
2. Publicar el ZIP y la landing, y fijar ambos CID en el servicio remoto.
3. Usar la URL del gateway del servicio de pinning como enlace principal.
4. Mantener el túnel solo para el portal y el WebSocket.
5. Añadir una prueba que confirme que el CID responde por el gateway remoto después de apagar el nodo local.
6. Medir el tiempo de descarga de un ZIP de 330 MB por el gateway elegido.

## 8. Observaciones del código actual

- `IpfsPublisher.PublicGateways` incluye `cloudflare-ipfs.com` y `cf-ipfs.com`. Cloudflare redirige ese tráfico a `ipfs.io` o `dweb.link` desde 2024. No son gateways independientes.
- `IpfsPublisher.GetBestPublicUrl()` siempre devuelve `https://ipfs.io/ipfs/<CID>`, aunque `SelectBestGatewayUrlAsync` haya elegido otro gateway.
- `IpfsManager` usa Kubo 0.28.0. Conviene revisar la versión antes de producción.
- `IpfsManager.KillAllIpfsProcesses()` mata todos los procesos `ipfs` del equipo. Puede afectar a otro visor o a un nodo IPFS del usuario.
- El ZIP se publica con `--cid-version=1`. Es correcto para gateways modernos.
- El pinning es solo local. No hay pinning remoto.

## 9. Conclusión

IPFS no elimina los túneles del visor. Elimina la parte del túnel que mueve el ZIP.

La configuración actual ya aplica esa idea: túnel para lo vivo, IPFS para el archivo. El siguiente paso útil no es quitar el túnel, sino añadir pinning remoto para que el enlace del ZIP no dependa de que el anfitrión esté encendido.

## 10. Fuentes

- IPFS, gateway HTTP: <https://docs.ipfs.tech/concepts/ipfs-gateway/>
- IPFS en aplicaciones web y límites del navegador: <https://docs.ipfs.tech/how-to/ipfs-in-web-apps/>
- Cloudflare, transición de su gateway IPFS: <https://blog.cloudflare.com/cloudflares-public-ipfs-gateways-and-supporting-interplanetary-shipyard>
- Pinata: <https://pinata.cloud/>
- Filebase: <https://filebase.com/>
- Storacha: <https://storacha.network/>
