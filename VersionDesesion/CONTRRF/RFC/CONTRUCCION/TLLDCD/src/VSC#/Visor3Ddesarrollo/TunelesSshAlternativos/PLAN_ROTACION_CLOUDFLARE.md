# Plan de rotación cuando Cloudflare llega a sus límites

| dato | valor |
|---|---|
| **Fecha** | 2026-12-13 |
| **Ámbito** | `Visor3Ddesarrollo`: WebNodo, portal, motor 8911, API P2P y validación LucIA |
| **Estado** | Plan. No se modificó código del producto. |
| **Documento relacionado** | [`README.md`](./README.md) — candidatos y orden de respaldo |
| **Código de referencia** | `RedP2P/CatalogoProveedoresTunel.cs`, `RedP2P/P2PTunnelSupervisor.cs` |

## 1. Objetivo

Tener un plan escrito, implementable en C#, para que el visor **pase solo** de Cloudflare
Quick Tunnel a un proveedor alternativo cuando aparezcan sus límites (429 por 200 peticiones
en vuelo, falta de SSE, túnel caído), sin intervención del usuario y sin cambiar la URL
anunciada hasta que el sustituto responda `200`.

El plan no añade proveedores nuevos: **ordena e implementa la rotación** entre los que ya
están en el catálogo y en `README.md`.

## 2. Límites que disparan la rotación

| Señal | Umbral | Acción |
|---|---|---|
| `429` en la URL pública | 3 veces en 60 s | Reintento con espera; si persiste → rotar |
| Proceso `cloudflared` termina sin URL | 25 s sin imprimir URL | Rotar |
| `5xx` o timeout de health-check | 3 fallos seguidos | Rotar |
| Falta de SSE (`text/event-stream` cortado) | 2 cortes en 5 min | Rotar (solo si el consumidor lo necesita) |
| Proveedor alternativo alcanza su límite | Pinggy 55 min, serveo anónimo 10 min | Renovar o rotar al siguiente |

Reglas comunes:

- Un solo `429` **no** rota. Se reintenta con espera exponencial + `ConJitter` (ya en
  `CatalogoProveedoresTunel.cs:186`).
- 3 fallos seguidos → el proveedor entra en **cuarentena** de 10 min y pasa al final.
- Nunca se anuncia una URL nueva hasta que el health-check responda `200`.

## 3. Orden de rotación

Salida de Cloudflare, en este orden (mismo criterio que `README.md` §2):

1. **Cloudflare Quick Tunnel** (inicial).
2. **srv.us** — SSH, sin cuenta, URL estable.
3. **Pinggy** — SSH por 443, sin cuenta, renuevo a los 55 min.
4. **localhost.run** — SSH, ya integrado (1 túnel/IP → mutex por proveedor).
5. **serveo.net con cuenta** — SSH, 3 túneles activos.
6. **zrok** — con cuenta, 5 GB/día.
7. **Tailscale Funnel** — solo si hay tailnet.
8. **frp / Pangolin en VPS** — último recurso.

Vuelta a Cloudflare solo cuando salga de cuarentena (10 min) y el health-check original
responda.

## 4. Máquina de estados (implementable en C#)

```
            ┌─────────────────────────────────────────────┐
            │                                             │
            ▼                                             │
      ┌──────────┐  señal límite   ┌──────────┐    cuarentena    ┌────────────┐
      │ ACTIVO   │ ──────────────► │ ROTANDO  │ ───────────────► │ CUARENTENA │
      │ (provee- │                 │ (cambio  │                  │ (10 min,   │
      │  dor N)  │ ◄────────────── │  a N+1)  │                  │  al final  │
      └──────────┘  URL con 200    └──────────┘                  │  de lista) │
            ▲                                                 └────────────┘
            │              health-check falla 3× en ACTIVO             │
            └─────────────────────────────────────────────────────────┘
```

Estados:

| Estado | Comportamiento |
|---|---|
| `Activo` | Health-check `HEAD` cada 20 s; cuenta fallos; gestiona renovación por tiempo (Pinggy 55 min). |
| `Rotando` | Cierra el proceso actual, limpia la URL, coge el turno del siguiente candidato, espera URL (25 s), health-check antes de anunciar. |
| `Cuarentena` | Proveedor excluido 10 min; tras ese tiempo vuelve al final de la lista. |

## 5. Diseño en C#

Reutiliza `ProveedorTunel`, `ObtenerCandidatos()`, `AdquirirTurnoAsync()` y `ConJitter()`
de `CatalogoProveedoresTunel.cs`. No duplica catálogos.

> **Implementación de referencia:** la arquitectura de este apartado está desarrollada,
> compilada y con autopruebas en [`TNLC#/README.md`](./TNLC%23/README.md). Ese prototipo
> añade `RotadorTuneles`, `TurnoProveedor`, `VerificadorSalud`, `GestorProcesosTunel` y
> `SupervisorRotacion`; no modifica el código del producto.

### 5.1 Nuevos tipos

```csharp
// Estado de un proveedor en el rotador.
public enum EstadoProveedor { Activo, EnEspera, Cuarentena }

// Resultado del health-check de una URL pública.
public record ResultadoHealth(bool Ok, int? CodigoHttp, string? Causa);

// Registro de un cambio de proveedor (para tunnel.log y la UI).
public record EventoRotacion(
    DateTime Hora, string ClaveAnterior, string ClaveNueva, string Causa);
```

### 5.2 Componente nuevo: `RotadorTuneles`

Responsabilidad única: decidir **qué** proveedor está activo y **cuándo** cambiar.
No lanza procesos: eso ya lo hace `P2PTunnelSupervisor`.

```csharp
public sealed class RotadorTuneles
{
    // Claves en orden + estado por clave (cuarentena con marca de tiempo).
    // Consumir ObtenerCandidatos() como orden base.

    // Devuelve el siguiente proveedor libre (no en cuarentena), con turno adquirido.
    public Task<ProveedorTunel?> SiguienteAsync(TimeSpan esperaMax, CancellationToken ct);

    // Registra un fallo: 3 seguidos → cuarentena 10 min + EventoRotacion.
    public void RegistrarFallo(string clave, string causa);

    // Registra un éxito: resetea el contador de fallos.
    public void RegistrarExito(string clave);

    // Decide si hay que renovar por tiempo (Pinggy 55 min, serveo anónimo 10 min).
    public bool DebeRenovar(string clave, DateTime inicioSesion);
}
```

### 5.3 Señales de entrada (del supervisor al rotador)

| Método actual del supervisor | Señal al rotador |
|---|---|
| URL no aparece en 25 s | `RegistrarFallo(clave, "sin-url")` |
| Proceso termina | `RegistrarFallo(clave, "proceso")` |
| Health-check `429`/`5xx`/timeout 3× | `RegistrarFallo(clave, "health")` |
| Health-check `200` | `RegistrarExito(clave)` |
| `DebeRenovar()` true | cierre limpio + `RegistrarFallo(clave, "limite-tiempo")` |

### 5.4 Flujo del bucle de rotación (pseudocódigo)

```
loop:
    proveedor = await Rotador.SiguienteAsync(30 s)
    si proveedor == null: esperar con jitter; continuar   // todos en cuarentena

    using turno = await AdquirirTurnoAsync(proveedor.Clave, 10 s)
    proceso = lanzar(proveedor)                            // ya existente
    url = esperar URL (proveedor.TimeoutMs)                // ya existente

    si url == null:
        Rotador.RegistrarFallo(clave, "sin-url"); cerrar proceso; continuar

    health = HEAD cada 20 s
    si 3 fallos seguidos:
        Rotador.RegistrarFallo(clave, "health"); limpiar URL; cerrar proceso; continuar

    si Rotador.DebeRenovar(clave, inicio):
        Rotador.RegistrarFallo(clave, "limite-tiempo"); cerrar proceso; continuar

    anunciar url en la UI
    RegistrarExito(clave)
```

## 6. Añadir srv.us, Pinggy y zrok al catálogo

Antes de que la rotación tenga sentido, el catálogo necesita los tres primeros sustitutos.
Cambios en `CatalogoProveedoresTunel.cs` (ver `README.md` §6):

1. Nuevas claves: `ClaveSrvUs = "srv.us"`, `ClavePinggy = "pinggy"`, `ClaveZrok = "zrok"`.
2. Plantillas de args (una línea, sin `^`, para `ProcessStartInfo`):
   - srv.us: `{OpcionesSsh} -R 1:localhost:{0} srv.us`
   - Pinggy: `-p 443 {OpcionesSsh} -R0:localhost:{0} free.pinggy.io`
3. Patrones de URL:
   - srv.us: `https://(?:[\w\-]+\.)+srv\.us`
   - Pinggy: `https?://[\w\-]+(?:\.[\w\-]+)?\.(?:pinggy\.link|pinggy-free\.link)`
4. Insertar **después** de Cloudflare y **antes** de localhost.run en `ObtenerCandidatos()`.
5. Mantener el mutex por proveedor y el jitter actuales.
6. `TimeoutMs`: 25 000 para srv.us; 25 000 para Pinggy.
7. Campo nuevo opcional `MinutosVida` (null = ilimitado, Pinggy = 60) para que el rotador
   renueve a los 55 min.

## 7. Plan por fases

| Fase | Trabajo | Ficheros | Criterio de hecho |
|---|---|---|---|
| **1** | Añadir srv.us y Pinggy al catálogo | `CatalogoProveedoresTunel.cs` | Prueba: cada proveedor imprime su URL en un entorno de prueba |
| **2** | `RotadorTuneles` con cuarentena y contadores | archivo nuevo en `RedP2P/` | Prueba unitaria: 3 fallos → cuarentena 10 min → vuelve al final |
| **3** | Conectar el rotador al supervisor | `P2PTunnelSupervisor.cs` | Rotación automática sin reiniciar el visor |
| **4** | Health-check `HEAD` 20 s + eventos a `tunnel.log` | supervisor | Un `429` sostenido cambia de proveedor y registra la causa |
| **5** | Renovación por tiempo (Pinggy 55 min) | rotador | Túnel de Pinggy sobrevive > 60 min con URL nueva |
| **6** | Anuncio «modo degradado» en la UI | portal/UI | El usuario ve el proveedor activo y el motivo del cambio |
| **7** | zrok / Tailscale / frp como reserva | catálogo | Solo si las fases 1-6 no cubren el caso de uso |

Orden recomendado: 1 → 2 → 3 → 4 primero; 5-7 según necesidad real.

## 8. Pruebas mínimas

1. **Rotación por 429:** simular 3 respuestas `429` → el rotador pasa a srv.us y limpia la URL anterior.
2. **Rotación por proceso muerto:** matar `cloudflared` → se pasa al siguiente sin perder el turno.
3. **Cuarentena:** un proveedor que falla 3 veces no se vuelve a intentar en 10 min.
4. **Sin anuncios prematuros:** la URL nueva no aparece en la UI antes del health-check `200`.
5. **Renovación Pinggy:** el temporizador dispara a los 55 min con URL nueva y `200`.
6. **Todos en cuarentena:** el bucle espera con jitter en lugar de fallar en bucle.

## 9. Seguridad

- Mantener las decisiones D4 del proyecto: `StrictHostKeyChecking=no` solo en túneles
  efímeros; fijar fingerprints antes de producción.
- La clave SSH de srv.us identifica al usuario: ni repositorio ni logs.
- `tunnel.log` guarda causas y claves de proveedor, nunca tokens ni claves.
- Los límites gratuitos cambian sin aviso: este plan es una foto del 2026-12-13.

## 10. Fuentes

- Catálogo y límites actuales: [`README.md`](./README.md)
- IPFS como complemento para el ZIP: [`IPFS_ALTERNATIVA_TUNELES.md`](./IPFS_ALTERNATIVA_TUNELES.md)
- srv.us: <https://docs.srv.us/>
- Pinggy (60 min): <https://pinggy.io/> · <https://pinggy.io/docs/http_tunnels/>
- localhost.run: <https://localhost.run/>
- serveo: <https://serveo.net/docs>
- zrok (5 GB/día): <https://zrok.io/pricing>
