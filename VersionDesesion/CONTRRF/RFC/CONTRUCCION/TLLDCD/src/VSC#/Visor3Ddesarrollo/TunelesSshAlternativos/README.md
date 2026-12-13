# Túneles SSH alternativos a Cloudflare Tunnel

| dato | valor |
|---|---|
| **Fecha de comprobación** | 2026-12-13 |
| **Ámbito** | Proveedores de túnel para el Visor3D (WebNodo, motor 8911, P2P y validación LucIA) |
| **Estado** | Investigación. No se modificó código del producto. |
| **Catálogo actual** | `RedP2P/CatalogoProveedoresTunel.cs`: Cloudflare → localhost.run → serveo.net |

## 1. Propósito

Cloudflare Quick Tunnel no tiene cuota mensual, pero sí límites reales: **200 peticiones
simultáneas en vuelo** por túnel (después responde `429`), **no admite Server-Sent Events** y
**no garantiza disponibilidad**. Cuando se alcanza uno de esos límites, el visor necesita otro
proveedor que entregue una URL HTTPS pública sin abrir puertos en el router.

Este documento lista los candidatos, sus límites gratuitos, el comando de arranque y el orden
de respaldo propuesto. La fuente de verdad del código sigue siendo `CatalogoProveedoresTunel.cs`.

## 2. Decisión propuesta

Orden de respaldo para el visor:

1. **Cloudflare Quick Tunnel** (actual, sin cuenta).
2. **srv.us** (SSH, sin cuenta, URL estable ligada a la clave SSH).
3. **Pinggy** (SSH por el puerto 443, sin cuenta, túnel de 60 minutos).
4. **localhost.run** (SSH, sin cuenta; ya integrado).
5. **serveo.net con cuenta gratuita** (SSH; la modalidad anónima caduca a los 10 minutos).
6. **zrok** (requiere cuenta; 5 GB al día).
7. **Tailscale Funnel** (solo si el usuario ya tiene una tailnet).
8. **frp o Pangolin en un VPS propio** (último recurso; sin límite de un tercero).

**Descartados para el reemplazo directo:** bore.pub (solo TCP, sin hostname HTTPS),
localtunnel (página de advertencia que pide la IP pública del visitante), ngrok (1 GB y 20 000
peticiones al mes, poca cuota), tunnelto (cuenta y sesiones cortas; límites poco claros).

## 3. Cuándo se cambia de proveedor

Los proveedores no publican una cuota restante consultable. El cambio debe depender de señales
observables, no de un contador local.

| Señal | Causa probable | Acción |
|---|---|---|
| `cloudflared` termina o no imprime URL en 25 s | Fallo de red o del servicio | Pasar al siguiente proveedor |
| La URL responde `429` varias veces seguidas | Límite de 200 peticiones en vuelo | Reintentar con espera; si sigue, cambiar |
| La URL responde `5xx` o agota el tiempo 3 veces seguidas | Túnel muerto en silencio | Limpiar la URL y cambiar |
| El proceso SSH termina | Corte del proveedor o de la red | Relanzar con espera y luego cambiar |
| Pinggy llega a 55 minutos | Límite de 60 minutos | Renovar el túnel antes del corte |
| serveo anónimo llega a 10 minutos | Límite de la modalidad anónima | Usar cuenta gratuita o cambiar |
| localhost.run rechaza la conexión | Límite de 1 túnel por IP | Esperar el turno o cambiar |
| zrok devuelve error de cuota | 5 GB al día | Cambiar de proveedor |

Reglas:

- Un solo `429` no justifica el cambio. Se reintenta con espera y *jitter*.
- Un proveedor que falla 3 veces seguidas pasa al final de la lista durante 10 minutos.
- Antes de cambiar, se borra la URL pública anterior y se registra la causa en `tunnel.log`.
- El cambio se anuncia en la UI como «modo degradado».

## 4. Tabla comparativa

| Proveedor | Tipo | Cuenta | Límite gratuito | URL pública | ¿Reemplazo directo? |
|---|---|---|---|---|---|
| Cloudflare Quick | `cloudflared` | No | 200 peticiones en vuelo; sin SSE; sin SLA | `https://<aleatorio>.trycloudflare.com` | Actual |
| **srv.us** | SSH | No (clave SSH) | Sin límite publicado | `https://<aleatorio>.srv.us` | **Sí** |
| **Pinggy** | SSH por 443 | No | 60 minutos por túnel; datos ilimitados | `https://<aleatorio>.a.pinggy.link` | **Sí** |
| **localhost.run** | SSH | No | Dominio rotativo; ancho de banda compartido; 1 túnel/IP | `https://<aleatorio>.lhr.life` | **Sí** |
| **serveo.net** | SSH | Opcional | Anónimo: 10 minutos. Cuenta: 3 túneles y sin temporizador | `https://<sub>.serveo.net` | Sí, con cuenta |
| bore.pub | Binario | No | Sin límite publicado | `bore.pub:<puerto>` (TCP) | No |
| localtunnel | npm | No | Sin límite publicado | `https://<sub>.loca.lt` | Parcial |
| zrok | Agente | Sí | 5 GB al día; 50 recursos | `https://<nombre>.shares.zrok.io` | Sí, con cuenta |
| Tailscale Funnel | Agente | Sí | Beta; ancho de banda no publicado | `https://<equipo>.<tailnet>.ts.net` | Solo con tailnet |
| ngrok | Agente | Sí | 1 GB y 20 000 peticiones al mes; 3 extremos | `https://<sub>.ngrok-free.app` | Parcial |
| frp / Pangolin | Autoalojado | No | Ninguno del proveedor; cuesta el VPS | Dominio propio | Sí, con VPS |

## 5. Fichas de los candidatos

### 5.1 srv.us (primera opción SSH)

- **Ventaja:** gratis, código abierto, sin cuenta, varias URL por sesión y URL estable derivada
  de la clave SSH. Es el que mejor sustituye a Cloudflare sin registro.
- **Requisito:** una clave SSH. Si no existe: `ssh-keygen -t ed25519`.
- **Comando:**
  ```
  ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 ^
      -o ServerAliveCountMax=3 -o TCPKeepAlive=yes -o ConnectTimeout=15 ^
      -o ExitOnForwardFailure=yes -R 1:127.0.0.1:8080 srv.us
  ```
  En una sola línea, sin `^`, para `ProcessStartInfo`.
- **Salida:** `1: https://<aleatorio>.srv.us/, https://<usuario>.gh.srv.us/`
- **Patrón:** `https://(?:[\w\-]+\.)+srv\.us`
- **Límite:** no publicado. El túnel dura mientras viva la sesión SSH.
- **Riesgo:** proyecto pequeño. La URL estable depende de la clave; hay que custodiar la clave.

### 5.2 Pinggy (segunda opción SSH)

- **Ventaja:** funciona por el puerto 443, útil cuando el 22 está bloqueado. Sin cuenta.
  Soporta HTTP, TCP, TLS y UDP.
- **Comando:**
  ```
  ssh -p 443 -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ^
      -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ConnectTimeout=15 ^
      -R0:127.0.0.1:8080 free.pinggy.io
  ```
  En una sola línea para `ProcessStartInfo`.
- **Salida:** `https://<aleatorio>.a.pinggy.link` (también puede aparecer `pinggy-free.link`).
- **Patrón:** `https?://[\w\-]+(?:\.[\w\-]+)?\.(?:pinggy\.link|pinggy-free\.link)`
- **Límite:** 60 minutos por túnel y URL nueva al reconectar. Conviene renovar a los 55 minutos.
- **Riesgo:** un visitante de navegador ve una página de aviso una vez. Los clientes API no.

### 5.3 localhost.run (ya integrado)

- **Ventaja:** sin cuenta, solo SSH. Ya es el respaldo actual.
- **Comando:**
  ```
  ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 ^
      -o ServerAliveCountMax=3 -o TCPKeepAlive=yes -o ConnectTimeout=15 ^
      -o ExitOnForwardFailure=yes -R 80:127.0.0.1:8080 nokey@localhost.run
  ```
- **Salida:** `https://<aleatorio>.lhr.life`
- **Patrón:** `https?://[\w\-]+\.lhr\.life`
- **Límite:** dominio rotativo, ancho de banda compartido. La documentación interna del proyecto
  indica **1 túnel por IP**; por eso el catálogo ya usa un mutex por proveedor.
- **Riesgo:** el dominio cambia; no sirve para enlaces permanentes.

### 5.4 serveo.net (ya integrado, con cambio importante)

- **Cambio 2026:** el túnel HTTP **anónimo caduca a los 10 minutos**. La cuenta gratuita con
  clave SSH mantiene el túnel mientras viva la sesión y permite 3 túneles activos.
- **Comando con cuenta (clave añadida al panel):**
  ```
  ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o ServerAliveInterval=30 ^
      -o ServerAliveCountMax=3 -o TCPKeepAlive=yes -o ConnectTimeout=15 ^
      -o ExitOnForwardFailure=yes -R 80:127.0.0.1:8080 serveo.net
  ```
- **Salida:** `https://<sub>.serveo.net`
- **Patrón:** `https?://(?!console\b)[\w\-]+\.serveo\.net|https?://[\w\-]+\.serveousercontent\.com`
- **Límite:** 3 túneles activos en la cuenta gratuita. Página intersticial para navegadores.
- **Decisión:** sin cuenta, serveo debe bajar al último puesto o retirarse del catálogo.

### 5.5 bore.pub (solo TCP)

- **Ventaja:** sin cuenta, sin límite publicado, autoalojable. Útil para el puerto TCP del motor.
- **Comando:** `bore local 8080 --to bore.pub`
- **Salida:** `bore.pub:<puerto>`; para HTTP sería `http://bore.pub:<puerto>`.
- **Patrón:** `bore\.pub:(\d+)`
- **Límite:** no publicado. El puerto es aleatorio salvo que se autoaloje el servidor.
- **No sirve** como reemplazo del WebNodo HTTPS: no da hostname TLS.

### 5.6 localtunnel (parcial)

- **Ventaja:** sin cuenta, servidor autoalojable.
- **Comando:** `npx localtunnel --port 8080`
- **Salida:** `https://<sub>.loca.lt`
- **Límite:** no publicado.
- **Problema:** el visitante debe introducir la IP pública del anfitrión en una página de aviso.
  Mala experiencia para jugadores. Solo vale para pruebas internas.

### 5.7 zrok (con cuenta)

- **Ventaja:** 5 GB al día gratis, sin tarjeta, código abierto y autoalojable.
- **Comando:** `zrok share public 127.0.0.1:8080 --headless`
- **Salida:** `https://<nombre>.shares.zrok.io`
- **Límite:** 5 GB al día; 25 entornos; 50 recursos. Página intersticial hasta añadir tarjeta.
- **Coste:** requiere registro y descargar el agente. Es el mejor respaldo si Cloudflare falla
  de forma global y se acepta una cuenta.

### 5.8 Tailscale Funnel (solo con tailnet)

- **Ventaja:** HTTPS con certificado, sin abrir puertos.
- **Comando:** `tailscale funnel 8080`
- **Salida:** `https://<equipo>.<tailnet>.ts.net`
- **Límite:** solo puertos 443, 8443 y 10000; beta; ancho de banda no publicado.
- **Coste:** cuenta y tailnet. No vale para un usuario nuevo sin registro.

### 5.9 frp o Pangolin en VPS propio (último recurso)

- **Ventaja:** sin límite de un tercero; control total; dominio propio.
- **Coste:** un VPS y mantenimiento. `frp` es Apache-2.0; Pangolin tiene edición Community.
- **Uso:** solo si todos los proveedores gratuitos fallan o el túnel pasa a producción.

## 6. Orden de respaldo en el código

`CatalogoProveedoresTunel.ObtenerCandidatos()` ya devuelve la lista en orden. Para añadir los
nuevos proveedores:

1. Añadir claves estables: `srv.us`, `pinggy`, `zrok`, `tailscale`, `frp`.
2. Insertar `srv.us` y `pinggy` después de Cloudflare y antes de localhost.run.
3. Reutilizar `TimeoutSshMs` (25 s) y las opciones SSH actuales.
4. Añadir el patrón de URL de cada proveedor (sección 5).
5. Mantener el mutex por proveedor (`AdquirirTurnoAsync`) y el *jitter*.
6. Actualizar `README_TUNELES_LUCIA.md` y las pruebas de orden.

Pseudocódigo del bucle:

```
para cada proveedor en orden:
    si el proveedor está en cuarentena: continuar
    si no hay turno libre: continuar
    lanzar proceso
    esperar URL (25 s)
    si no hay URL: cerrar proceso, anotar fallo, siguiente
    health-check HEAD cada 20 s
    si 3 fallos seguidos: cerrar, limpiar URL, anotar fallo, siguiente
    si el proceso muere: relanzar con espera + jitter (máx. 30 s)
    si el proveedor tiene límite de tiempo: renovar antes del corte
```

No se debe cambiar de proveedor por un solo error. Tampoco se debe anunciar la URL nueva hasta
que el health-check responda `200`.

## 7. Seguridad

- Los túneles SSH actuales usan `StrictHostKeyChecking=no` y `UserKnownHostsFile=NUL`. Es un
  riesgo MITM aceptado y documentado en `README_TUNELES_LUCIA.md` (decisión D4). Se mantiene
  solo para túneles efímeros. Antes de producción, fijar el fingerprint de cada host.
- La clave SSH de srv.us identifica al usuario y produce una URL estable. No debe ir en el
  repositorio ni en los logs.
- Un túnel gratuito publica el servicio en Internet. No exponer paneles de administración,
  secretos ni datos de jugadores sin autenticación.
- Los límites gratuitos cambian sin aviso. Este documento es una foto del 2026-12-13.

## 8. Fuentes

- Cloudflare Quick Tunnel, límites de 200 peticiones en vuelo y sin SSE:
  <https://ngrok.alternative.to/> y <https://tunnl.gg/compare>
- srv.us, documentación oficial: <https://docs.srv.us/>
- Pinggy, precios y límite de 60 minutos: <https://pinggy.io/> · URLs:
  <https://pinggy.io/docs/http_tunnels/>
- localhost.run: <https://localhost.run/>
- Serveo, caducidad anónima de 10 minutos y 3 túneles: <https://serveo.net/docs> ·
  <https://serveo.net/>
- bore.pub: <https://localtunnel.alternative.to/> (ficha comparada)
- zrok, plan gratuito de 5 GB al día: <https://zrok.io/pricing>
- Tailscale Funnel, puertos y límites: <https://tailscale.com/docs/features/tailscale-funnel>
- localtunnel: <https://localtunnel.alternative.to/>
- ngrok, plan gratuito: <https://ngrok.com/pricing>
