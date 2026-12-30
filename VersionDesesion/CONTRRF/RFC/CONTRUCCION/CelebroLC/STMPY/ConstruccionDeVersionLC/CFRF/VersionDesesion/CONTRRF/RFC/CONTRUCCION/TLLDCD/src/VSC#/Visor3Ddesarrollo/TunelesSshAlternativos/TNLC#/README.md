# TNLC# · Arquitectura de rotación de túneles

| dato | valor |
|---|---|
| **Fecha** | 2026-12-13 |
| **Ámbito** | Prototipo aislado de rotación de túneles para el Visor3D |
| **Estado** | Compila y pasa autopruebas. No integrado aún en el producto. |
| **Plan de referencia** | [`../PLAN_ROTACION_CLOUDFLARE.md`](../PLAN_ROTACION_CLOUDFLARE.md) |
| **Catálogo del producto** | `../../RedP2P/CatalogoProveedoresTunel.cs` |

## 1. Propósito

Implementar en C# la rotación entre Cloudflare Quick Tunnel y sus alternativas cuando
Cloudflare alcanza sus límites (429 por 200 peticiones en vuelo, falta de SSE, túnel caído).
El resultado es un prototipo ejecutable y comprobable que después se enlaza desde `RedP2P`
sin reescribir la lógica.

Principios:

- **Una sola fuente de verdad** para argumentos, patrón de URL y política de cada proveedor.
- **Lógica pura separada de efectos**: el rotador decide; el supervisor ejecuta.
- **Nada se anuncia sin health-check**: la URL pública solo se publica tras un `200` (o
  `401/403/404`, que también prueban que el túnel está vivo).
- **Un fallo no rota**: se toleran 2 fallos de salud y se rota al tercero; 3 fallos del
  proveedor lo mandan a cuarentena 10 min.

## 2. Estructura

```
TNLC#/
├── TNLC.csproj                     Proyecto ejecutable net8.0 (sin dependencias externas)
├── Program.cs                      CLI: --listar, --auto, --ejecutar <puerto>
├── Modelos/
│   ├── ProveedorTunel.cs           Record con args, patrón, timeout y política de rotación
│   └── EventosRotacion.cs          ResultadoSalud, EventoRotacion, InstantaneaProveedor
├── Catalogo/
│   └── CatalogoTuneles.cs          Orden de rotación y resolución de ejecutables
├── Rotacion/
│   ├── RotadorTuneles.cs           Máquina de estados: orden, fallos, cuarentena, renovación
│   ├── TurnoProveedor.cs           Mutex lógico por proveedor (1 túnel/IP)
│   ├── VerificadorSalud.cs         Health-check HEAD con clasificación de códigos
│   ├── GestorProcesosTunel.cs      Lanza el proceso, parsea la URL y crea SesionTunel
│   └── SupervisorRotacion.cs       Orquestador de un slot (webnodo, mundo, p2p…)
├── Utilidades/
│   ├── Tiempo.cs                   Jitter y backoff exponencial
│   └── RegistroTunel.cs            tunnel.log con el mismo formato que el visor
└── Pruebas/
    └── AutoPruebas.cs              Autopruebas sin red ni procesos externos
```

## 3. Componentes

| Componente | Responsabilidad | Depende de |
|---|---|---|
| `CatalogoTuneles` | Orden de rotación, argumentos, patrones y resolución de `cloudflared`/`ssh`/`zrok`. | BCL |
| `RotadorTuneles` | Siguiente proveedor, contadores de fallo, cuarentena, renovación por tiempo. Lógica pura con reloj inyectable. | Modelos, `Tiempo` |
| `TurnoProveedor` | Serializa conexiones del mismo proveedor para no chocar con límites por IP. | BCL |
| `VerificadorSalud` | `HEAD` (con reintento `GET` si 405) y clasificación: 2xx/3xx/401/403/404 = vivo; 429/5xx/timeout = fallo. | `HttpClient` |
| `GestorProcesosTunel` | `ProcessStartInfo`, lectura de stdout/stderr, regex de URL, timeout, limpieza del árbol de procesos. | BCL |
| `SupervisorRotacion` | Bucle por slot: pedir proveedor → lanzar → health → publicar → vigilar → rotar/renovar. | Todos los anteriores |
| `RegistroTunel` | Observabilidad en `%LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log`. | BCL |

## 4. Arquitectura

```
                         ┌──────────────────────────────┐
                         │       SupervisorRotacion     │  (un slot)
                         │  webnodo | mundo | p2p | dao │
                         └──────────────┬───────────────┘
                                        │ 1. Siguiente()
                                        ▼
                         ┌──────────────────────────────┐
                         │        RotadorTuneles        │
                         │ orden · fallos · cuarentena  │
                         │ renovación · jitter          │
                         └──────────────┬───────────────┘
                                        │ 2. ProveedorTunel
                                        ▼
      ┌──────────────┐        ┌────────────────────┐        ┌──────────────┐
      │ TurnoProveedor│──────►│ GestorProcesosTunel│──────►│   Proceso    │
      │ 1 por clave  │        │  args + regex URL  │        │ cloudflared  │
      └──────────────┘        └─────────┬──────────┘        │ ssh, zrok…   │
                                        │ SesionTunel       └──────────────┘
                                        ▼
                              ┌────────────────────┐
                              │  VerificadorSalud  │  HEAD cada 20 s
                              │ 200 · 429 · 5xx    │
                              └─────────┬──────────┘
                                        │ 3. solo si OK
                                        ▼
                              ┌────────────────────┐
                              │  UrlPublicada      │  evento → UI / portal
                              └────────────────────┘
```

Estados del proveedor:

```
Disponible ──fallo──► Disponible (contador++) ──3 fallos──► Cuarentena (10 min)
     ▲                                                              │
     └──────────────────────── expira la cuarentena ───────────────┘

Activo ──proceso muerto / 3 health-check fallidos──► se rota al siguiente
Activo ──VidaMaxima - RenovarAntes──► se reconecta el MISMO proveedor
```

## 5. Flujo de un ciclo

```csharp
var rotador = new RotadorTuneles();
using var supervisor = new SupervisorRotacion(rotador, slot: "webnodo");

supervisor.UrlPublicada    += (slot, url, degradado) => { /* anunciar en UI */ };
supervisor.RotacionOcurrida += evt => { /* tunnel.log / diagnóstico */ };
supervisor.TunelCaido      += (slot, causa) => { /* marcar modo degradado */ };

await supervisor.EjecutarAsync(puertoLocal: 8082, cancellationToken);
```

Pasos internos de `SupervisorRotacion.EjecutarAsync`:

1. `RotadorTuneles.Siguiente(null)` devuelve Cloudflare (o el primero no en cuarentena).
2. `TurnoProveedor.AdquirirAsync(clave, 10 s)` evita conexiones simultáneas del mismo proveedor.
3. `GestorProcesosTunel.IniciarAsync` lanza el proceso y espera la URL (`TimeoutMs`).
4. `VerificadorSalud.ComprobarAsync` valida la URL **antes** de publicarla.
5. `UrlPublicada` informa a la UI; `RotadorTuneles.MarcarActivo` fija el proveedor activo.
6. `VigilarAsync` revisa cada 20 s:
   - proceso terminado → `proceso-terminado`;
   - `DebeRenovar` → `limite-tiempo` (reconecta el mismo);
   - 3 health-check fallidos → `salud:<motivo>`.
7. `FallarYRotar` registra el fallo y avanza al siguiente proveedor. Al tercer fallo, cuarentena.

## 6. Política de rotación

| Señal observable | Umbral | Acción |
|---|---|---|
| URL no aparece | `ProveedorTunel.TimeoutMs` (25 s / 30 s) | Rotar al siguiente |
| Proceso termina | inmediato | Rotar al siguiente |
| Health-check `429` | 3 seguidos | Rotar; el proveedor suma un fallo |
| Health-check `5xx`/timeout | 3 seguidos | Rotar |
| Health-check `200/3xx/401/403/404` | — | Túnel vivo (no rota) |
| 3 fallos acumulados del proveedor | 3 | Cuarentena 10 min, al final de la lista |
| Pinggy a 55 min | `VidaMaxima` 60 min | Reconectar el mismo proveedor |
| Todos en cuarentena | — | Esperar con backoff + jitter |

Reglas de oro:

- Un solo `429` **no** cambia de proveedor.
- La URL nueva no se anuncia hasta que el health-check la acepta.
- La cuarentena es por clave de proveedor, no global.
- La renovación conserva el proveedor; la rotación avanza al siguiente.

## 7. API pública

```csharp
// Catálogo
IReadOnlyList<ProveedorTunel> CatalogoTuneles.Predeterminados();

// Rotador (lógica pura)
ProveedorTunel? rotador.Siguiente(string? claveActual = null);
ProveedorTunel? rotador.PorClave(string clave);
bool            rotador.RegistrarFallo(string clave, string causa); // true = cuarentena
void            rotador.RegistrarExito(string clave);
bool            rotador.DebeRenovar(string clave, DateTimeOffset inicioSesion);
bool            rotador.EnCuarentena(string clave);
EstadoProveedor rotador.EstadoDe(string clave);
IReadOnlyList<InstantaneaProveedor> rotador.Instantaneas();

// Supervisor (efectos)
Task supervisor.EjecutarAsync(int puertoLocal, CancellationToken token);
string? supervisor.UrlActual { get; }
string? supervisor.ProveedorActual { get; }
event Action<string, string, bool>? UrlPublicada;   // slot, url, degradado
event Action<EventoRotacion>?       RotacionOcurrida;
event Action<string, string>?       TunelCaido;      // slot, causa
```

## 8. Compilar, ejecutar y probar

```powershell
cd "TunelesSshAlternativos\TNLC#"

dotnet build -c Release
dotnet run -c Release -- --listar
dotnet run -c Release -- --auto
dotnet run -c Release -- --ejecutar 8082     # rotación real; Ctrl+C para salir
```

Salida actual de `--auto`:

```
ok · orden del catálogo: cloudflare|srv.us|pinggy|localhost.run|serveo.net|zrok
ok · 3 fallos seguidos → cuarentena
ok · tras 11 min la cuarentena expira
ok · Pinggy se renueva a los 55 min
ok · 429 → límite de Cloudflare
...
OK: todas las autopruebas pasaron.
```

## 9. Integración con el visor

El prototipo no está en ningún `.sln`. Para llevarlo al producto hay dos caminos:

### 9.1 Enlazar los ficheros (recomendado para el prototipo)

En `WoldVirtual.Servidor.csproj` y en el `.csproj` del visor:

```xml
<Compile Include="..\Visor3Ddesarrollo\TunelesSshAlternativos\TNLC#\Modelos\**\*.cs" />
<Compile Include="..\Visor3Ddesarrollo\TunelesSshAlternativos\TNLC#\Catalogo\**\*.cs" />
<Compile Include="..\Visor3Ddesarrollo\TunelesSshAlternativos\TNLC#\Rotacion\**\*.cs" />
<Compile Include="..\Visor3Ddesarrollo\TunelesSshAlternativos\TNLC#\Utilidades\**\*.cs" />
```

No enlazar `Program.cs` ni `Pruebas/` (son del ejecutable aislado).

### 9.2 Sustituir el bucle actual

`P2PTunnelSupervisor.BucleSlotAsync` ya recorre Cloudflare y luego SSH con un índice
(`sshIdx`). La integración mínima:

1. Crear un `RotadorTuneles` por supervisor y un `SupervisorRotacion` por slot.
2. Reemplazar el bloque `while` de `BucleSlotAsync` por `SupervisorRotacion.EjecutarAsync`.
3. Reenviar `UrlPublicada` al evento `UrlObtenida` existente y `RotacionOcurrida` a
   `TunnelLogger.Escribir`.
4. Mapear `TunnelSlotInfo` desde `supervisor.UrlActual` / `ProveedorActual` y
   `rotador.Instantaneas()`.

### 9.3 Unificar el modelo de proveedor

`Modelos/ProveedorTunel.cs` replica los campos de `RedP2P/CatalogoProveedoresTunel.cs` y
añade `VidaMaxima`, `RenovarAntes`, `UmbralFallos` y `Cuarentena`. En la integración:

- o se amplía el record del producto con esos cuatro campos,
- o se mantiene un diccionario `clave → política` en el rotador.

## 10. Puntos de extensión

| Necesidad | Dónde |
|---|---|
| Añadir un proveedor | `CatalogoTuneles.Predeterminados()` + patrón y args |
| Cambiar umbral o cuarentena | Campos del `ProveedorTunel` |
| Detectar cortes de SSE | Extender `VerificadorSalud` o añadir un `VigilanteSse` en `SupervisorRotacion` |
| Persistir historial | `EventoRotacion` → `RegistroTunel` o base de datos |
| Rotación multi-slot coordinada | Compartir un `RotadorTuneles` entre supervisores; `TurnoProveedor` ya es global |
| Forzar proveedor | Variable `WVP_TUNNEL_PROVIDER=cloudflare\|ssh` (pendiente de aplicar en `Siguiente`) |

## 11. Pruebas

`--auto` cubre:

1. Orden exacto del catálogo.
2. Un fallo avanza al siguiente sin cuarentena.
3. Tres fallos → cuarentena y salto en `Siguiente`.
4. Expiración de cuarentena a los 10 min (reloj falso).
5. Renovación de Pinggy a los 55 min y no antes.
6. Jitter dentro de ±20 %.
7. Clasificación de salud: 200, 429, 502 y 403.

Pruebas pendientes (fase 3-4 del plan):

- Matar `cloudflared` y comprobar la rotación completa del supervisor.
- Servidor HTTP local que devuelva 429 durante N segundos.
- Confirmar que `UrlPublicada` no se dispara antes del `200`.

## 12. Seguridad

- `StrictHostKeyChecking=no` y `UserKnownHostsFile=NUL` solo para túneles efímeros
  (decisión D4 del proyecto). Antes de producción, fijar fingerprints.
- La clave SSH de srv.us identifica al usuario: no va al repositorio ni a los logs.
- `RegistroTunel` guarda claves de proveedor y causas, nunca tokens ni claves.
- Un túnel gratuito publica el servicio en Internet: no exponer paneles ni secretos.

## 13. Relación con los documentos

- [`../PLAN_ROTACION_CLOUDFLARE.md`](../PLAN_ROTACION_CLOUDFLARE.md): plan y fases.
- [`../README.md`](../README.md): candidatos, límites y comandos.
- [`../IPFS_ALTERNATIVA_TUNELES.md`](../IPFS_ALTERNATIVA_TUNELES.md): IPFS para el ZIP.
