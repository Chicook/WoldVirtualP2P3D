# F3 explicado paso a paso: túneles 429/502, cuarentena con rotación y motor único (2026-12-14)

# F3 explained step by step: 429/502 tunnels, quarantine with rotation and a single engine (2026-12-14)

> Documento didáctico bilingüe (ES + EN) del desarrollo F3 del
> `PLAN_DESARROLLO_MAESTRO_DEVDAO.md`, ejecutado el 2026-12-14 sobre la rama `DevDAO`.
> Registro formal de ejecución: §9.5 del plan maestro.
> Deuda técnica generada: https://github.com/Chicook/WoldVirtualP2P3D/issues/238
>
> Bilingual teaching document (ES + EN) of the F3 development phase of the
> `PLAN_DESARROLLO_MAESTRO_DEVDAO.md` master plan, executed on 2026-12-14 on branch `DevDAO`.
> Formal execution record: §9.5 of the master plan.
> Technical debt generated: https://github.com/Chicook/WoldVirtualP2P3D/issues/238

---

# PARTE 1 — ESPAÑOL

## 1. Qué se desarrolló hoy (mapa del cambio)

El visor publica su mundo P2P a Internet mediante **túneles efímeros** (Cloudflare
TryCloudflare, srv.us, Pinggy, localhost.run, serveo.net, zrok). Antes de hoy había
tres problemas serios:

1. **Un 429 se consideraba "túnel sano"** → el visor anunciaba una URL que el
   proveedor estaba estrangulando, y los invitados recibían errores.
2. **Reintentos en bucle contra el mismo proveedor** → tormentas de 502 y
   estrangulamiento creciente (el proveedor castigaba más a quien más insistía).
3. **Varios "motores" de túnel en el código** → riesgo de procesos duplicados y
   huérfanos (dos dueños del mismo proceso SSH/cloudflared).

Los commits del día (todos en `DevDAO`, sin push):

| Bloque | Commit | Contenido |
|---|---|---|
| F3-1 | `91fe7b9a`…`b87eef97` | Porte de TNLC# a `RedP2P/Tuneles/` (5 clases) + catálogo ampliado + 29 tests |
| F3-2 (E3) | `08d57c9e` | 429 nunca es salud OK; cuarentena inmediata + rotación en `P2PTunnelManager` |
| F3-3a | `c53fa3a2` | Supervisor = fachada (−923 líneas), `ConfigRed`, bandera canario, watchdog borrado |
| Registro | `c8db5b07` | §9.5 del plan maestro |

Archivos clave (rutas relativas a `TLLDCD/src/VSC#/Visor3Ddesarrollo/`):

- `RedP2P/Tuneles/VerificadorSalud.cs` — clasifica la salud HTTP de la URL pública.
- `RedP2P/Tuneles/RotadorTuneles.cs` — decide qué proveedor toca y cuándo hay cuarentena.
- `RedP2P/Tuneles/CatalogoProveedoresTunel.cs` — catálogo único de proveedores.
- `RedP2P/P2PTunnelManager.cs` — el único motor que lanza procesos de túnel.
- `RedP2P/P2PTunnelSupervisor.cs` — fachada de observabilidad por slot (ya no lanza procesos).
- `RedP2P/ConfigRed.cs` — tabla única de puertos + bandera `WVP_TUNNEL_ROTATION`.

---

## 2. El bug original: por qué «HTTP < 500 = sano» está mal

Este era el código real antes de la corrección (`P2PTunnelManager.cs`, versión
anterior a `08d57c9e`):

```csharp
private enum ResultadoSonda { Ok, DnsPendiente, Fallo }

private static async Task<ResultadoSonda> RespondeAsync(
    HttpClient http, string url, string rutaSalud, CancellationToken token)
{
    // ...
    using var resp = await http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, token);
    return (int)resp.StatusCode < 500 ? ResultadoSonda.Ok : ResultadoSonda.Fallo;
    // ...
}
```

**La lección:** un código de estado HTTP no es un booleano. La línea
`< 500 ? Ok : Fallo` mete en el mismo saco:

- `200 OK` → el túnel funciona. ✔ correcto.
- `404 Not Found` → el túnel **está vivo** (el servidor del túnel respondió),
  solo que la ruta no existe. Tratarlo como fallo reconectaría un túnel sano.
- `429 Too Many Requests` → el proveedor nos está **limitando**. Tratarlo como
  «sano» es el bug grave: anunciamos una URL que devuelve errores a los invitados,
  y seguimos golpeando al proveedor que ya nos pidió parar. Cada reintento
  empeora el estrangulamiento (de ahí los 502 en cascada).

Un health-check debe **clasificar**, no solo «hacer ping».

## 3. Lección: clasificar con un `switch` de rangos — `VerificadorSalud`

La corrección (E3) sustituye la sonda por una clasificación explícita
(`RedP2P/Tuneles/VerificadorSalud.cs`):

```csharp
private static ResultadoSalud Clasificar(int codigo, TimeSpan? retryAfter) => codigo switch
{
    >= 200 and < 400 => new ResultadoSalud(true,  "ok",          codigo),
    401 or 403       => new ResultadoSalud(true,  "protegido",   codigo),
    404              => new ResultadoSalud(true,  "sin-ruta",    codigo),
    429              => new ResultadoSalud(false, "limite-429",  codigo, retryAfter),
    >= 500           => new ResultadoSalud(false, "servidor-" + codigo, codigo, retryAfter),
    _                => new ResultadoSalud(false, "http-" + codigo, codigo)
};
```

Puntos didácticos:

1. **`switch` con patrones de rango y `or`** (C# 9+): `>= 200 and < 400` y
   `401 or 403` hacen la tabla legible como una especificación. Cada rama devuelve
   un registro inmutable `ResultadoSalud(Ok, Motivo, Codigo, RetryAfter)` — el
   *motivo* viaja con el resultado para que el orquestador decida qué hacer.
2. **401/403/404 = túnel vivo.** Un portal protegido o una ruta inexistente
   demuestran que el tráfico llega al otro lado. Solo 429, 5xx, timeout y DNS
   son fallos.
3. **429 captura `Retry-After`.** El estándar HTTP permite al servidor decir
   «vuelve en N segundos» (delta) o «vuelve a partir de esta fecha»:

```csharp
private static TimeSpan? LeerRetryAfter(HttpResponseMessage respuesta)
{
    var ra = respuesta.Headers.RetryAfter;
    if (ra is null) return null;
    if (ra.Delta is { } delta) return delta;          // "Retry-After: 120"
    if (ra.Date is { } fecha)                          // "Retry-After: Wed, 14 Dec 2026 19:00:00 GMT"
    {
        var espera = fecha - DateTimeOffset.UtcNow;
        return espera > TimeSpan.Zero ? espera : TimeSpan.Zero;
    }
    return null;
}
```

4. **HEAD → GET de reserva.** Se pide primero `HEAD` (barato, sin cuerpo); si el
   servidor responde `405 Method Not Allowed`, se reintenta con `GET`. Ambos usan
   `HttpCompletionOption.ResponseHeadersRead` para no descargar el cuerpo.
5. **Filtros de excepción (`when`)** para distinguir timeout de DNS pendiente:

```csharp
catch (OperationCanceledException) when (!token.IsCancellationRequested)
{
    return new ResultadoSalud(false, "timeout", null);   // timeout del HttpClient, no cancelación nuestra
}
catch (HttpRequestException ex) when (ex.InnerException is SocketException sock &&
    (sock.SocketErrorCode == SocketError.HostNotFound ||
     sock.SocketErrorCode == SocketError.TryAgain))
{
    return new ResultadoSalud(false, "dns-pendiente", null);  // el subdominio nuevo aún no propaga
}
```

   El matiz `when (!token.IsCancellationRequested)` es clave: `HttpClient` lanza
   `OperationCanceledException` tanto por timeout propio como por cancelación
   externa. Solo el primer caso es un fallo de salud; el segundo debe propagarse.

## 4. Lección: separar la lógica pura de los efectos — `RotadorTuneles`

El rotador **no lanza procesos ni hace HTTP**. Es una máquina de estado con
reloj inyectable, y por eso se prueba sin red ni procesos:

```csharp
public RotadorTuneles(
    IEnumerable<ProveedorTunel>? proveedores = null,
    Func<DateTimeOffset>? reloj = null)
{
    _proveedores = (proveedores ?? CatalogoProveedoresTunel.ObtenerCandidatos()).ToArray();
    _reloj = reloj ?? (() => DateTimeOffset.UtcNow);
    // ...
}
```

**Inyección de reloj:** en producción `_reloj()` es la hora UTC real; en los tests
es una variable que el test avanza a voluntad. Así «cuarentena de 10 minutos» se
prueba en milisegundos sin `Thread.Sleep`.

### 4.1 Elegir proveedor saltando cuarentenas

```csharp
public ProveedorTunel? Siguiente(string? claveActual = null)
{
    lock (_sync)
    {
        DateTimeOffset ahora = _reloj();
        int inicio = 0;
        if (claveActual is not null)
        {
            int idx = IndexOf(claveActual);
            if (idx >= 0) inicio = idx + 1;      // empezar DESPUÉS del que acaba de fallar
        }
        for (int i = 0; i < _proveedores.Length; i++)
        {
            ProveedorTunel p = _proveedores[(inicio + i) % _proveedores.Length];  // orden circular
            EstadoInterno e = _estado[p.Clave];
            NormalizarCuarentena(e, ahora);       // cuarentena vencida → limpiar
            if (e.CuarentenaHasta is { } hasta && hasta > ahora) continue;  // saltar
            return p;
        }
        return null;                              // TODOS en cuarentena
    }
}
```

Detalles que importan: `(inicio + i) % Length` implementa el recorrido circular;
devolver `null` cuando todos están en cuarentena es una señal explícita para que
el orquestador **espere** en vez de forzar un proveedor castigado.

### 4.2 Dos clases de fallo, dos respuestas

```csharp
// Fallo "normal" (proceso muerto, 5xx, timeout): umbral de 3 antes de la cuarentena.
public bool RegistrarFallo(string clave, string causa)
{
    // ...
    e.FallosSeguidos++;
    int umbral = p?.UmbralFallos ?? 3;
    if (e.FallosSeguidos < umbral) return false;
    e.CuarentenaHasta = ahora + (p?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10));
    e.FallosSeguidos = 0;
    e.Rotaciones++;
    return true;
}

// 429: cuarentena INMEDIATA, sin esperar al umbral (E3).
public void PonerEnCuarentena(string clave, string causa, TimeSpan? minimo = null)
{
    // ...
    TimeSpan duracion = PorClave(clave)?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10);
    if (minimo is { } m && m > duracion) duracion = m;   // respetar Retry-After si es mayor
    e.CuarentenaHasta = ahora + duracion;
    e.FallosSeguidos = 0;
    // ...
}
```

**La regla E3:** un 429 no es «un fallo más» — es el proveedor pidiendo que
paremos. Reintentar pronto solo empeora el estrangulamiento, así que la
cuarentena es inmediata y dura `max(10 min, Retry-After)`. Los demás fallos
toleran 3 intentos seguidos (un 502 puntual no debe expulsar a un proveedor).
`RegistrarExito` limpia fallos y cuarentena: el proveedor se rehabilita solo.

### 4.3 Backoff exponencial acotado con jitter

```csharp
public TimeSpan EsperaAntesDeReintentar(int intento)
{
    if (intento < 1) intento = 1;
    double seg = Math.Min(30, 5 * Math.Pow(2, Math.Min(intento - 1, 4)));  // 5,10,20,30,30…
    return CatalogoProveedoresTunel.ConJitter(TimeSpan.FromSeconds(seg));  // ±20 %
}
```

**Por qué jitter:** si diez instancias fallan a la vez y todas esperan
exactamente 20 s, las diez vuelven a la vez y el proveedor ve otra vez un pico
(«thundering herd»). El ±20 % aleatorio las desincroniza. El tope de 30 s evita
esperas absurdas; el crecimiento exponencial da aire al proveedor.

## 5. Lección de C#: `Nullable<record struct>` y el patrón `is not { }`

`ProveedorTunel` es un `readonly record struct`. Cuando un método devuelve
`ProveedorTunel?`, el tipo real es `Nullable<ProveedorTunel>` — **no** una
referencia que pueda ser `null`. Este error dio 18 errores de compilación:

```csharp
// MAL: compila, pero el analizador de flujo NO estrecha el tipo dentro del if.
if (objetivo is null) { /* ... */ }
// objetivo sigue siendo ProveedorTunel? aquí → error al usar objetivo.Clave

// BIEN: patrón de propiedad con deconstrucción; 'elegido' ya es ProveedorTunel.
if (_rotador.Siguiente(claveAnterior) is not { } elegido)
{
    // todos en cuarentena → esperar con backoff
}
cand = elegido;   // tipo no anulable, sin .Value
```

`is not { } x` significa «si NO es un valor cualquiera (no-null), entra; si lo
es, liga el valor a `x`». Es el idioma correcto para structs anulables en C# 9+.

## 6. Lección: orquestación — el bucle del `P2PTunnelManager`

El gestor es el **único** que lanza procesos. Su bucle
(`RedP2P/P2PTunnelManager.cs`, `BucleAsync`) combina las piezas anteriores:

```csharp
bool rotacion = ConfigRed.RotacionTunelesActiva;   // bandera canario (ver §7.3)

while (!token.IsCancellationRequested && QuiereActivo())
{
    ProveedorTunel cand;
    if (rotacion)
    {
        if (_rotador.Siguiente(claveAnterior) is not { } elegido)
        {
            // Todos en cuarentena: esperar con backoff, NO forzar un proveedor castigado.
            TimeSpan esperaQ = _rotador.EsperaAntesDeReintentar(++vueltasSinProveedor);
            Reintentando?.Invoke(++intento, (int)Math.Ceiling(esperaQ.TotalSeconds));
            await Task.Delay(esperaQ, token);
            claveAnterior = null;
            continue;
        }
        cand = elegido;
    }
    else { /* canario revertido: ciclado clásico idx % count */ }

    // ... EjecutarIntentoAsync lanza el proceso, espera la URL y vigila la salud ...

    if (rotacion)
    {
        if (saludFallo is { Motivo: "limite-429" })
            _rotador.PonerEnCuarentena(cand.Clave, causa, saludFallo.RetryAfter);  // inmediata
        else
            _rotador.RegistrarFallo(cand.Clave, causa);                            // umbral 3
    }

    // Tras una sesión que funcionó el contador se reinicia; si falló, crece.
    intento = establecido ? 1 : intento + 1;
    int baseEspera = (int)Math.Min(BackoffMaxSeg, Math.Pow(2, Math.Min(intento, 5)));
    int espera = CatalogoProveedoresTunel.ConJitter(baseEspera);   // jitter ±20 %
    await Task.Delay(TimeSpan.FromSeconds(espera), token);
}
```

Y la vigilancia de la URL ya publicada (`VigilarSaludAsync`) trata el 429 de
forma especial — **corta y devuelve inmediatamente**, sin gastar los 3 intentos:

```csharp
ResultadoSalud salud = await verificador.ComprobarAsync(destino, token);
if (salud.Ok)
{
    fallos = 0;
    _rotador.RegistrarExito(cand.Clave);            // el proveedor se rehabilita
}
else if (salud.Motivo == "dns-pendiente" && cand.EsCloudflare &&
         (DateTime.UtcNow - inicio).TotalSeconds < HealthGraciaDnsSeg)
{
    // 45 s de gracia: los subdominios *.trycloudflare.com recién creados tardan en propagar
}
else if (salud.Motivo == "limite-429")
{
    return salud;   // corte inmediato → el bucle pondrá cuarentena y rotará
}
else
{
    fallos++;
    if (fallos >= HealthFallosMax) return salud;    // 3 fallos seguidos → túnel muerto
}
```

**Patrón general:** el que *detecta* (verificador) no decide; el que *decide*
(rotador) no ejecuta; el que *ejecuta* (gestor) no clasifica. Cada pieza se
prueba por separado y el comportamiento emerge de componerlas.

## 7. Lección: un solo dueño de procesos (F3-3a)

### 7.1 El supervisor pasa de motor a fachada

`P2PTunnelSupervisor` tenía su propio motor de túneles (lanzar procesos,
health-checks, reconexiones): **duplicaba** al `P2PTunnelManager`. Se reescribió
como fachada: cada slot (`p2p`, `webnodo`, `dao`, `mundo`) delega en un gestor:

```csharp
private void ArrancarGestor(SlotInterno slot)
{
    if (slot.Gestor == null)
    {
        var gestor = new P2PTunnelManager(slot.PuertoLocal, slot.Slot, "/");
        gestor.UrlObtenida  += url => { /* log + eventos de observabilidad */ };
        gestor.TunnelMuerto += _   => { /* TunnelCaido si estaba activo */ };
        gestor.Reintentando += (intento, espera) => { slot.Reconexiones++; /* log */ };
        slot.Gestor = gestor;
    }
    _ = slot.Gestor.IniciarAsync();
}
```

Resultado: −923 líneas, cero `ProcessStartInfo`/`new Process`/`.Kill` en el
supervisor. Además se borró `SshTunnelWatchdog.cs` tras verificar **cero
referencias** en todo el repositorio (borrar código exige demostrar que nadie lo
usa, no «creer» que está muerto).

### 7.2 Guardas QA: el diseño se defiende con un test

Para que nadie vuelva a meter un motor dentro del supervisor, hay un test que
inspecciona el código fuente:

- `QA_TUNEL_MOTOR_UNICO_el_supervisor_no_lanza_procesos_propios`: falla si
  `P2PTunnelSupervisor.cs` contiene `ProcessStartInfo`, `new Process` o `.Kill(`,
  o si algún archivo de `RedP2P/` (salvo el catálogo) contiene argumentos SSH
  inversos (`-R 1:localhost:`).

**Lección:** una decisión de arquitectura («un solo motor») que no se verifica
automáticamente se erosionará. Un test-guarda convierte la decisión en una
regla ejecutable.

### 7.3 Puertos centralizados y bandera de reversión (canario)

Los puertos que antes eran constantes mágicas (8082, 7892) viven ahora en
`ConfigRed` con desplazamiento por instancia, igual que el resto:

```csharp
public const int PuertoWebNodo = 8082;
public const int PuertoDaoPuente = 7892;
public static int PuertoWebNodoInstancia  => PuertoWebNodo  + DesplazamientoInstancia;
public static int PuertoDaoPuenteInstancia => PuertoDaoPuente + DesplazamientoInstancia;

// WVP_TUNNEL_ROTATION=0 → ciclado clásico sin cuarentenas (reversión del canario).
public static bool RotacionTunelesActiva =>
    !string.Equals(Environment.GetEnvironmentVariable("WVP_TUNNEL_ROTATION"), "0", StringComparison.Ordinal);
```

**Matiz importante del canario:** la bandera solo desactiva la *rotación con
cuarentena*; la *clasificación* (429 nunca es OK) se mantiene siempre, porque es
corrección, no una función nueva. Un flag de reversión debe revertir el
comportamiento nuevo, no reintroducir bugs.

## 8. Lección: conservar la identidad al rotar

Rotar de proveedor cambia la URL pública, pero **no puede cambiar quién eres**
en la red P2P. Verificado en el flujo real:

- `RedP2PServicio.IniciarCadenaAsync` captura `secreto` y `NodoId` **una vez**;
  `ConstruirSenal(...)` se re-evalúa con cada URL nueva.
- `MainWindow.AplicarUrlTunelWebNodo` (MainWindow.Red.cs:1073–1104) re-firma la
  señal con el mismo secreto/NodoId en cada URL nueva, la difunde y guarda la
  configuración de sesión.
- `RedP2PServicio` arranca en `IniciarSoloNodoAsync`: su `Tunel` interno nunca
  inicia en el flujo real → un solo dueño de procesos también en ejecución.

Así, un invitado que conocía tu señal sigue reconociéndote aunque tu túnel haya
rotado de Cloudflare a srv.us: la firma es la misma, solo cambia la dirección.

## 9. Lección: tests fiables (tres bugs de test reales de hoy)

1. **Un handler falso síncrono no simula un timeout.** El handler falso devolvía
   `Task.FromResult(...)` tras un `Thread.Sleep(500)`: bloqueaba el hilo y el
   timeout del `HttpClient` nunca se observaba. La corrección es un handler
   genuinamente asíncrono:

```csharp
protected override async Task<HttpResponseMessage> SendAsync(
    HttpRequestMessage request, CancellationToken cancellationToken)
{
    if (_retraso > TimeSpan.Zero)
        await Task.Delay(_retraso, cancellationToken);   // Task.Delay SÍ respeta el timeout
    return _responder(request);
}
```

2. **Tests que mutan variables de entorno no pueden correr en paralelo.** xUnit
   paraleliza por clase; cuatro clases tocaban `WVP_INSTANCE_ID`,
   `WVP_TUNNEL_PID_DIR` o el puerto UDP. Solución: `[Collection("Tuneles")]` en
   las cuatro → se serializan entre sí sin frenar el resto de la suite.

3. **UDP en pruebas = ventanas de escucha, no un solo datagrama.** La baliza LAN
   del test se perdía si el listener aún no había hecho `Bind` cuando llegaba el
   único envío. Solución: reenviar la baliza cada 150 ms hasta que la tarea de
   escucha complete (ventana 3000 ms). Un test de red debe ser tolerante al
   scheduling, no depender de la suerte.

## 10. Verificación y deuda pendiente

- Build: WPF / VisorLinux (`SkipGodotAssets`) / Servidor → **0 errores, 0 warnings**.
- xUnit: **214/215** (único fallo: `AppExtractorTests` = deuda F1 preexistente).
- pytest: `test_config_red` + `test_h2_h3_red` **15/15**; STM_test1+2 **153/0**.
- Los 8 fallos de la suite pytest ampliada son preexistentes (version_unica ×4,
  Godot headless ×4), ajenos a F3.

Deuda generada hoy (F3-3b, documentada en el issue): cableado E4 completo en
MainWindow (el supervisor aún no es el motor vivo tras «Empezar»), motor dormido
`P2PWebNode`/`EphemeralTunnelRunner`, canario en vivo de 10 minutos, y la
desviación documentada del mutex de turno (`TurnoProveedor` de TNLC# no portado;
se usa `CatalogoProveedoresTunel.AdquirirTurnoAsync`).

---

# PART 2 — ENGLISH

## 1. What was built today (change map)

The visor publishes its P2P world to the Internet through **ephemeral tunnels**
(Cloudflare TryCloudflare, srv.us, Pinggy, localhost.run, serveo.net, zrok).
Before today there were three serious problems:

1. **A 429 was treated as "healthy tunnel"** → the visor advertised a URL the
   provider was throttling, and guests got errors.
2. **Retry loops against the same provider** → 502 storms and growing
   throttling (the provider punishes whoever insists the most).
3. **Several tunnel "engines" in the code** → risk of duplicated and orphan
   processes (two owners of the same SSH/cloudflared process).

Today's commits (all on `DevDAO`, not pushed):

| Block | Commit | Content |
|---|---|---|
| F3-1 | `91fe7b9a`…`b87eef97` | TNLC# port to `RedP2P/Tuneles/` (5 classes) + extended catalog + 29 tests |
| F3-2 (E3) | `08d57c9e` | 429 is never health OK; immediate quarantine + rotation in `P2PTunnelManager` |
| F3-3a | `c53fa3a2` | Supervisor = facade (−923 lines), `ConfigRed`, canary flag, watchdog deleted |
| Record | `c8db5b07` | §9.5 of the master plan |

Key files (paths relative to `TLLDCD/src/VSC#/Visor3Ddesarrollo/`):

- `RedP2P/Tuneles/VerificadorSalud.cs` — classifies the public URL's HTTP health.
- `RedP2P/Tuneles/RotadorTuneles.cs` — decides which provider is next and when to quarantine.
- `RedP2P/Tuneles/CatalogoProveedoresTunel.cs` — the single provider catalog.
- `RedP2P/P2PTunnelManager.cs` — the only engine that spawns tunnel processes.
- `RedP2P/P2PTunnelSupervisor.cs` — per-slot observability facade (no longer spawns processes).
- `RedP2P/ConfigRed.cs` — single port table + `WVP_TUNNEL_ROTATION` flag.

## 2. The original bug: why "HTTP < 500 = healthy" is wrong

This was the real code before the fix (`P2PTunnelManager.cs`, version prior to
`08d57c9e`):

```csharp
private enum ResultadoSonda { Ok, DnsPendiente, Fallo }

private static async Task<ResultadoSonda> RespondeAsync(
    HttpClient http, string url, string rutaSalud, CancellationToken token)
{
    // ...
    using var resp = await http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead, token);
    return (int)resp.StatusCode < 500 ? ResultadoSonda.Ok : ResultadoSonda.Fallo;
    // ...
}
```

**The lesson:** an HTTP status code is not a boolean. The line
`< 500 ? Ok : Fallo` lumps together:

- `200 OK` → the tunnel works. ✔ correct.
- `404 Not Found` → the tunnel **is alive** (the tunnel's server answered), the
  route just doesn't exist. Treating it as failure would reconnect a healthy tunnel.
- `429 Too Many Requests` → the provider is **rate-limiting us**. Treating it as
  "healthy" is the serious bug: we advertise a URL that returns errors to guests,
  and we keep hammering the provider that already asked us to stop. Every retry
  worsens the throttling (hence the cascading 502s).

A health check must **classify**, not just "ping".

## 3. Lesson: classify with a range `switch` — `VerificadorSalud`

The fix (E3) replaces the probe with an explicit classification
(`RedP2P/Tuneles/VerificadorSalud.cs`):

```csharp
private static ResultadoSalud Clasificar(int codigo, TimeSpan? retryAfter) => codigo switch
{
    >= 200 and < 400 => new ResultadoSalud(true,  "ok",          codigo),
    401 or 403       => new ResultadoSalud(true,  "protegido",   codigo),   // "protected"
    404              => new ResultadoSalud(true,  "sin-ruta",    codigo),   // "no-route"
    429              => new ResultadoSalud(false, "limite-429",  codigo, retryAfter),
    >= 500           => new ResultadoSalud(false, "servidor-" + codigo, codigo, retryAfter),
    _                => new ResultadoSalud(false, "http-" + codigo, codigo)
};
```

Teaching points:

1. **`switch` with range and `or` patterns** (C# 9+): `>= 200 and < 400` and
   `401 or 403` read like a specification. Each branch returns an immutable
   record `ResultadoSalud(Ok, Motivo, Codigo, RetryAfter)` — the *reason* travels
   with the result so the orchestrator can decide what to do.
2. **401/403/404 = alive tunnel.** A protected portal or a missing route prove
   traffic reaches the other side. Only 429, 5xx, timeouts and DNS are failures.
3. **429 captures `Retry-After`.** The HTTP standard lets the server say "come
   back in N seconds" (delta) or "come back after this date":

```csharp
private static TimeSpan? LeerRetryAfter(HttpResponseMessage respuesta)
{
    var ra = respuesta.Headers.RetryAfter;
    if (ra is null) return null;
    if (ra.Delta is { } delta) return delta;          // "Retry-After: 120"
    if (ra.Date is { } fecha)                          // "Retry-After: Wed, 14 Dec 2026 19:00:00 GMT"
    {
        var espera = fecha - DateTimeOffset.UtcNow;
        return espera > TimeSpan.Zero ? espera : TimeSpan.Zero;
    }
    return null;
}
```

4. **HEAD → GET fallback.** `HEAD` is requested first (cheap, no body); if the
   server answers `405 Method Not Allowed`, it retries with `GET`. Both use
   `HttpCompletionOption.ResponseHeadersRead` to avoid downloading the body.
5. **Exception filters (`when`)** to tell timeouts apart from pending DNS:

```csharp
catch (OperationCanceledException) when (!token.IsCancellationRequested)
{
    return new ResultadoSalud(false, "timeout", null);   // HttpClient's own timeout, not our cancellation
}
catch (HttpRequestException ex) when (ex.InnerException is SocketException sock &&
    (sock.SocketErrorCode == SocketError.HostNotFound ||
     sock.SocketErrorCode == SocketError.TryAgain))
{
    return new ResultadoSalud(false, "dns-pendiente", null);  // the fresh subdomain hasn't propagated yet
}
```

   The `when (!token.IsCancellationRequested)` nuance is key: `HttpClient` throws
   `OperationCanceledException` both for its own timeout and for external
   cancellation. Only the first is a health failure; the second must propagate.

## 4. Lesson: separate pure logic from side effects — `RotadorTuneles`

The rotator **spawns no processes and does no HTTP**. It is a state machine with
an injectable clock, which is why it is testable without network or processes:

```csharp
public RotadorTuneles(
    IEnumerable<ProveedorTunel>? proveedores = null,
    Func<DateTimeOffset>? reloj = null)
{
    _proveedores = (proveedores ?? CatalogoProveedoresTunel.ObtenerCandidatos()).ToArray();
    _reloj = reloj ?? (() => DateTimeOffset.UtcNow);
    // ...
}
```

**Clock injection:** in production `_reloj()` is real UTC time; in tests it is a
variable the test advances at will. So a "10-minute quarantine" is tested in
milliseconds without `Thread.Sleep`.

### 4.1 Choosing a provider while skipping quarantines

```csharp
public ProveedorTunel? Siguiente(string? claveActual = null)
{
    lock (_sync)
    {
        DateTimeOffset ahora = _reloj();
        int inicio = 0;
        if (claveActual is not null)
        {
            int idx = IndexOf(claveActual);
            if (idx >= 0) inicio = idx + 1;      // start AFTER the one that just failed
        }
        for (int i = 0; i < _proveedores.Length; i++)
        {
            ProveedorTunel p = _proveedores[(inicio + i) % _proveedores.Length];  // circular order
            EstadoInterno e = _estado[p.Clave];
            NormalizarCuarentena(e, ahora);       // expired quarantine → clear
            if (e.CuarentenaHasta is { } hasta && hasta > ahora) continue;  // skip
            return p;
        }
        return null;                              // ALL quarantined
    }
}
```

Details that matter: `(inicio + i) % Length` implements the circular walk;
returning `null` when everyone is quarantined is an explicit signal for the
orchestrator to **wait** instead of forcing a punished provider.

### 4.2 Two kinds of failure, two responses

```csharp
// "Normal" failure (dead process, 5xx, timeout): threshold of 3 before quarantine.
public bool RegistrarFallo(string clave, string causa)
{
    // ...
    e.FallosSeguidos++;
    int umbral = p?.UmbralFallos ?? 3;
    if (e.FallosSeguidos < umbral) return false;
    e.CuarentenaHasta = ahora + (p?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10));
    e.FallosSeguidos = 0;
    e.Rotaciones++;
    return true;
}

// 429: IMMEDIATE quarantine, no threshold waiting (E3).
public void PonerEnCuarentena(string clave, string causa, TimeSpan? minimo = null)
{
    // ...
    TimeSpan duracion = PorClave(clave)?.CuarentenaEfectiva ?? TimeSpan.FromMinutes(10);
    if (minimo is { } m && m > duracion) duracion = m;   // honor Retry-After when larger
    e.CuarentenaHasta = ahora + duracion;
    e.FallosSeguidos = 0;
    // ...
}
```

**The E3 rule:** a 429 is not "one more failure" — it is the provider asking us
to stop. Retrying soon only worsens the throttling, so quarantine is immediate
and lasts `max(10 min, Retry-After)`. Other failures tolerate 3 consecutive
attempts (a one-off 502 must not evict a provider). `RegistrarExito` clears
failures and quarantine: the provider rehabilitates itself.

### 4.3 Bounded exponential backoff with jitter

```csharp
public TimeSpan EsperaAntesDeReintentar(int intento)
{
    if (intento < 1) intento = 1;
    double seg = Math.Min(30, 5 * Math.Pow(2, Math.Min(intento - 1, 4)));  // 5,10,20,30,30…
    return CatalogoProveedoresTunel.ConJitter(TimeSpan.FromSeconds(seg));  // ±20 %
}
```

**Why jitter:** if ten instances fail at once and all wait exactly 20 s, all ten
come back at once and the provider sees another spike ("thundering herd"). The
random ±20 % desynchronizes them. The 30 s cap prevents absurd waits; the
exponential growth gives the provider air.

## 5. C# lesson: `Nullable<record struct>` and the `is not { }` pattern

`ProveedorTunel` is a `readonly record struct`. When a method returns
`ProveedorTunel?`, the actual type is `Nullable<ProveedorTunel>` — **not** a
reference that can be `null`. This mistake produced 18 compile errors:

```csharp
// WRONG: compiles, but the flow analyzer does NOT narrow the type inside the if.
if (objetivo is null) { /* ... */ }
// objetivo is still ProveedorTunel? here → error when using objetivo.Clave

// RIGHT: property pattern with capture; 'elegido' is already ProveedorTunel.
if (_rotador.Siguiente(claveAnterior) is not { } elegido)
{
    // everyone quarantined → wait with backoff
}
cand = elegido;   // non-nullable type, no .Value needed
```

`is not { } x` means "if it is NOT some (non-null) value, enter; if it is, bind
the value to `x`". This is the correct idiom for nullable structs in C# 9+.

## 6. Lesson: orchestration — the `P2PTunnelManager` loop

The manager is the **only** process spawner. Its loop
(`RedP2P/P2PTunnelManager.cs`, `BucleAsync`) composes the previous pieces:

```csharp
bool rotacion = ConfigRed.RotacionTunelesActiva;   // canary flag (see §7.3)

while (!token.IsCancellationRequested && QuiereActivo())
{
    ProveedorTunel cand;
    if (rotacion)
    {
        if (_rotador.Siguiente(claveAnterior) is not { } elegido)
        {
            // All quarantined: wait with backoff, do NOT force a punished provider.
            TimeSpan esperaQ = _rotador.EsperaAntesDeReintentar(++vueltasSinProveedor);
            Reintentando?.Invoke(++intento, (int)Math.Ceiling(esperaQ.TotalSeconds));
            await Task.Delay(esperaQ, token);
            claveAnterior = null;
            continue;
        }
        cand = elegido;
    }
    else { /* reverted canary: classic idx % count cycling */ }

    // ... EjecutarIntentoAsync spawns the process, waits for the URL and watches health ...

    if (rotacion)
    {
        if (saludFallo is { Motivo: "limite-429" })
            _rotador.PonerEnCuarentena(cand.Clave, causa, saludFallo.RetryAfter);  // immediate
        else
            _rotador.RegistrarFallo(cand.Clave, causa);                            // threshold 3
    }

    // After a session that worked the counter resets; if it failed, it grows.
    intento = establecido ? 1 : intento + 1;
    int baseEspera = (int)Math.Min(BackoffMaxSeg, Math.Pow(2, Math.Min(intento, 5)));
    int espera = CatalogoProveedoresTunel.ConJitter(baseEspera);   // ±20 % jitter
    await Task.Delay(TimeSpan.FromSeconds(espera), token);
}
```

And the watch over the already-published URL (`VigilarSaludAsync`) treats 429
specially — **it cuts and returns immediately**, without spending the 3 attempts:

```csharp
ResultadoSalud salud = await verificador.ComprobarAsync(destino, token);
if (salud.Ok)
{
    fallos = 0;
    _rotador.RegistrarExito(cand.Clave);            // the provider rehabilitates
}
else if (salud.Motivo == "dns-pendiente" && cand.EsCloudflare &&
         (DateTime.UtcNow - inicio).TotalSeconds < HealthGraciaDnsSeg)
{
    // 45 s grace: freshly created *.trycloudflare.com subdomains take time to propagate
}
else if (salud.Motivo == "limite-429")
{
    return salud;   // immediate cut → the loop will quarantine and rotate
}
else
{
    fallos++;
    if (fallos >= HealthFallosMax) return salud;    // 3 consecutive failures → tunnel dead
}
```

**General pattern:** the one who *detects* (verifier) doesn't decide; the one who
*decides* (rotator) doesn't execute; the one who *executes* (manager) doesn't
classify. Each piece is tested in isolation and the behavior emerges from
composing them.

## 7. Lesson: a single process owner (F3-3a)

### 7.1 The supervisor goes from engine to facade

`P2PTunnelSupervisor` had its own tunnel engine (spawning processes,
health checks, reconnections): it **duplicated** `P2PTunnelManager`. It was
rewritten as a facade: each slot (`p2p`, `webnodo`, `dao`, `mundo`) delegates to
a manager:

```csharp
private void ArrancarGestor(SlotInterno slot)
{
    if (slot.Gestor == null)
    {
        var gestor = new P2PTunnelManager(slot.PuertoLocal, slot.Slot, "/");
        gestor.UrlObtenida  += url => { /* log + observability events */ };
        gestor.TunnelMuerto += _   => { /* TunnelCaido if it was active */ };
        gestor.Reintentando += (intento, espera) => { slot.Reconexiones++; /* log */ };
        slot.Gestor = gestor;
    }
    _ = slot.Gestor.IniciarAsync();
}
```

Result: −923 lines, zero `ProcessStartInfo`/`new Process`/`.Kill` in the
supervisor. `SshTunnelWatchdog.cs` was also deleted after verifying **zero
references** repo-wide (deleting code requires proving nobody uses it, not
"believing" it is dead).

### 7.2 QA guards: the design defends itself with a test

So nobody reintroduces an engine inside the supervisor, a test inspects the
source code:

- `QA_TUNEL_MOTOR_UNICO_el_supervisor_no_lanza_procesos_propios`: fails if
  `P2PTunnelSupervisor.cs` contains `ProcessStartInfo`, `new Process` or `.Kill(`,
  or if any `RedP2P/` file (except the catalog) contains reverse-SSH arguments
  (`-R 1:localhost:`).

**Lesson:** an architecture decision ("a single engine") that isn't automatically
verified will erode. A guard test turns the decision into an executable rule.

### 7.3 Centralized ports and a rollback (canary) flag

Ports that used to be magic constants (8082, 7892) now live in `ConfigRed` with
per-instance offset, like the rest:

```csharp
public const int PuertoWebNodo = 8082;
public const int PuertoDaoPuente = 7892;
public static int PuertoWebNodoInstancia  => PuertoWebNodo  + DesplazamientoInstancia;
public static int PuertoDaoPuenteInstancia => PuertoDaoPuente + DesplazamientoInstancia;

// WVP_TUNNEL_ROTATION=0 → classic cycling without quarantines (canary rollback).
public static bool RotacionTunelesActiva =>
    !string.Equals(Environment.GetEnvironmentVariable("WVP_TUNNEL_ROTATION"), "0", StringComparison.Ordinal);
```

**Important canary nuance:** the flag only disables *rotation with quarantine*;
the *classification* (429 is never OK) always stays, because it is a correctness
fix, not a new feature. A rollback flag must revert the new behavior, not
reintroduce bugs.

## 8. Lesson: preserve identity across rotation

Rotating providers changes the public URL, but **cannot change who you are** on
the P2P network. Verified in the live flow:

- `RedP2PServicio.IniciarCadenaAsync` captures `secreto` and `NodoId` **once**;
  `ConstruirSenal(...)` is re-evaluated for each new URL.
- `MainWindow.AplicarUrlTunelWebNodo` (MainWindow.Red.cs:1073–1104) re-signs the
  señal with the same secret/NodoId on every new URL, broadcasts it and saves the
  session configuration.
- `RedP2PServicio` starts in `IniciarSoloNodoAsync`: its internal `Tunel` never
  starts in the live flow → a single process owner at runtime too.

So a guest who knew your señal still recognizes you even if your tunnel rotated
from Cloudflare to srv.us: the signature is the same, only the address changes.

## 9. Lesson: reliable tests (three real test bugs from today)

1. **A synchronous fake handler cannot simulate a timeout.** The fake handler
   returned `Task.FromResult(...)` after a `Thread.Sleep(500)`: it blocked the
   thread and the `HttpClient` timeout was never observed. The fix is a genuinely
   asynchronous handler:

```csharp
protected override async Task<HttpResponseMessage> SendAsync(
    HttpRequestMessage request, CancellationToken cancellationToken)
{
    if (_retraso > TimeSpan.Zero)
        await Task.Delay(_retraso, cancellationToken);   // Task.Delay DOES respect the timeout
    return _responder(request);
}
```

2. **Tests that mutate environment variables cannot run in parallel.** xUnit
   parallelizes per class; four classes touched `WVP_INSTANCE_ID`,
   `WVP_TUNNEL_PID_DIR` or the UDP port. Fix: `[Collection("Tuneles")]` on all
   four → they serialize against each other without slowing the rest of the suite.

3. **UDP in tests = listening windows, not a single datagram.** The test's LAN
   beacon was lost when the listener hadn't called `Bind` yet at the moment of
   the single send. Fix: resend the beacon every 150 ms until the listening task
   completes (3000 ms window). A network test must tolerate scheduling, not rely
   on luck.

## 10. Verification and pending debt

- Build: WPF / VisorLinux (`SkipGodotAssets`) / Servidor → **0 errors, 0 warnings**.
- xUnit: **214/215** (only failure: `AppExtractorTests` = pre-existing F1 debt).
- pytest: `test_config_red` + `test_h2_h3_red` **15/15**; STM_test1+2 **153/0**.
- The 8 failures in the extended pytest suite are pre-existing (version_unica ×4,
  Godot headless ×4), unrelated to F3.

Debt generated today (F3-3b, documented in the issue): full E4 wiring in
MainWindow (the supervisor is not yet the live engine behind "Empezar"), dormant
`P2PWebNode`/`EphemeralTunnelRunner` engine, the 10-minute live canary, and the
documented turn-mutex deviation (TNLC#'s `TurnoProveedor` not ported;
`CatalogoProveedoresTunel.AdquirirTurnoAsync` is used instead).

---

*Documento generado el 2026-12-14 como parte del cierre F3 (registro §9.5 del
plan maestro). / Document generated on 2026-12-14 as part of the F3 closure
(master plan record §9.5).*