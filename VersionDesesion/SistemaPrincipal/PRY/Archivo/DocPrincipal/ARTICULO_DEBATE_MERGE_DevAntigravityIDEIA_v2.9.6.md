# Debate técnico: ¿integramos los avances de v2.9.6 en `DevAntigravityIDEIA`?

**Propuesta para la comunidad de Wold Virtual P2P 3D**  
**Rama de trabajo actual:** `DevDAO`  
**Rama propuesta para debatir como destino de desarrollo:** `DevAntigravityIDEIA`  
**Referencia:** commit `5cac5e9` · tag/release [`v2.9.6`](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.6)

## Español

### Queremos debatir la integración antes de continuar

Durante el trabajo de hoy se integraron cambios de conexión P2P, túneles WebNodo/Cloudflare, blockchain local y navegación del visor en `DevDAO`. Proponemos revisar con la comunidad si estos cambios deben incorporarse a `DevAntigravityIDEIA` para continuar su desarrollo allí, y qué ajustes o condiciones deberían cumplirse antes de integrarlos.

**Esta publicación abre el debate; no anuncia que el merge a `DevAntigravityIDEIA` ya se haya realizado.** Los cambios de v2.9.6 siguen identificados por el commit y el tag indicados arriba. Tampoco se ha hecho merge a `main`.

### Qué se trabajó hoy

- Se ajustó el flujo de invitación P2P para que el portal WebNodo pueda generar una URL de invitación con `host` e `invitacion`, y ofrecer el acceso al visor mediante el esquema `woldvirtual://join`.
- Se añadió un reinicio coordinado del túnel y, al elegir Cloudflare, se evita cambiar silenciosamente a SSH cuando esa preferencia está seleccionada.
- Se mejoró el diagnóstico de la blockchain local: se captura la salida estándar y de error del proceso Python, se registra en archivo y se informa cuando el servicio no responde.
- Se ampliaron las rutas de búsqueda del servidor blockchain para localizarlo en el proyecto y en el paquete distribuido.
- Se movieron Chat y Log al menú **Secciones** y se añadió allí el acceso a reiniciar la conexión. WebNodo permanece junto a ese menú.
- Se ajustó el onboarding/DAO para conservar una sola Lucía y una sola DAO; los usuarios y sus islas se incorporan alrededor de ese espacio.
- Se preparó el ejecutable autónomo de Windows usando el proyecto Godot actual y la escena `res://WoldVirtual3DP2P.tscn`.
- Se publicó el release [`v2.9.6`](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.6), junto con el [issue de deuda técnica #164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164).

### Fragmentos representativos del código

Los siguientes extractos muestran la intención de algunos cambios del commit. Son fragmentos ilustrativos; la referencia completa es el código de la rama/tag `v2.9.6`.

**1. Detener el ciclo anterior antes de reiniciar el túnel** — `RedP2P/P2PTunnelManager.cs`:

```csharp
public async Task ReiniciarAsync()
{
    Task? bucleAnterior;
    lock (_sync) bucleAnterior = _bucle;
    Detener();

    if (bucleAnterior != null)
    {
        try { await bucleAnterior.WaitAsync(TimeSpan.FromSeconds(5)).ConfigureAwait(false); }
        catch (TimeoutException) { }
        catch (OperationCanceledException) { }
    }

    await IniciarAsync().ConfigureAwait(false);
}
```

**2. Construir la URL WebNodo para la sesión** — `Services/WebNodoService.cs`:

```csharp
private static string ConstruirEnlaceInvitacion(
    string tunnel, string? hostRaiz, string token)
{
    if (string.IsNullOrWhiteSpace(tunnel)) return "";

    var enlace = new StringBuilder(tunnel.TrimEnd('/', '?', '&'));
    char separador = '?';

    if (Uri.TryCreate(hostRaiz, UriKind.Absolute, out var hostUri) &&
        (hostUri.Scheme == Uri.UriSchemeHttp || hostUri.Scheme == Uri.UriSchemeHttps) &&
        !string.Equals(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/'),
            tunnel.TrimEnd('/'), StringComparison.OrdinalIgnoreCase))
    {
        enlace.Append(separador).Append("host=")
            .Append(Uri.EscapeDataString(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/')));
        separador = '&';
    }

    enlace.Append(separador).Append("invitacion=")
        .Append(Uri.EscapeDataString(token));
    return enlace.ToString();
}
```

**3. Capturar la salida del proceso blockchain para diagnosticar fallos** — `Services/ServidorBlockchainOficial.cs`:

```csharp
RedirectStandardOutput = true,
RedirectStandardError = true
```

```csharp
_proceso.OutputDataReceived += (_, e) => RegistrarSalida(e.Data);
_proceso.ErrorDataReceived += (_, e) => RegistrarSalida(e.Data);
_proceso.BeginOutputReadLine();
_proceso.BeginErrorReadLine();
```

**4. Atender una invitación dirigida a una instancia ya abierta** — `Services/InstanciaUnica.cs`:

```csharp
string? enlace = await reader.ReadLineAsync().ConfigureAwait(false);
if (!string.IsNullOrWhiteSpace(enlace) && enlace.Length <= 4096)
    recibir(enlace.Trim());
```

### La pregunta que todavía no podemos responder

**¿La conexión permite realmente que dos usuarios en equipos y redes diferentes se vean dentro de la misma DAO?** El código y el empaquetado están preparados, pero aún falta una prueba de extremo a extremo con dos ordenadores independientes. Ver el indicador “P2P online” por sí solo no demuestra que el otro usuario recibió la invitación, entró en la sesión y se está replicando correctamente.

También se observó un fallo de DNS de `api.trycloudflare.com` en una de las pruebas. Por tanto, todavía no podemos asegurar que la URL de invitación y la reconexión funcionen de forma estable en todas las redes.

Invitamos a quienes quieran ayudar a probar la versión desde redes distintas. Descarguen el [ejecutable v2.9.6](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v2.9.6/DAOLCDMWoldVirtualP2P3Dv2.9.6.exe), entren a la DAO y compartan en esta discusión:

1. Si ambos equipos llegan a la sesión y se ven mutuamente.
2. Si se mantiene una sola Lucía y una sola DAO mientras aparecen los usuarios y sus islas.
3. Qué ocurre al desconectarse y usar **Secciones → Reiniciar conexión**.
4. El estado de WebNodo, blockchain y el mensaje del Log si algo falla.
5. Sistema operativo, tipo de red (sin incluir datos privados) y pasos para reproducir el problema.

### Preguntas para el debate del merge

- ¿Conviene integrar `DevDAO` en `DevAntigravityIDEIA` ahora, o esperar a tener evidencia de una prueba P2P entre dos equipos?
- ¿Qué revisión de conflictos y qué validaciones deben ser requisito previo?
- ¿Qué rama debe ser la fuente de verdad para continuar el trabajo de conexión y del visor?
- ¿Podemos organizar una prueba conjunta y registrar resultados reproducibles antes de decidir?
- ¿Qué cambios deberían dividirse en commits separados para facilitar la revisión?

Por favor, comenten con argumentos técnicos, resultados de pruebas y riesgos concretos. El objetivo es decidir en comunidad cómo seguir desarrollando, sin dar por validada una conexión que todavía necesita pruebas reales.

---

## English

### Let's discuss the integration before continuing

Today's work added changes for P2P connectivity, WebNodo/Cloudflare tunnels, the local blockchain, and viewer navigation on `DevDAO`. We propose reviewing with the community whether these changes should be brought into `DevAntigravityIDEIA` for continued development there, and what adjustments or conditions should be required before integration.

**This post opens the discussion; it does not announce that a merge into `DevAntigravityIDEIA` has already happened.** The v2.9.6 changes remain identified by the commit and tag above. No merge to `main` has been made either.

### Work completed today

- Updated the P2P invitation flow so the WebNodo portal can build an invitation URL with `host` and `invitacion`, and offer viewer access through the `woldvirtual://join` scheme.
- Added a coordinated tunnel restart and, when Cloudflare is explicitly preferred, stopped silently switching to SSH.
- Improved local blockchain diagnostics by capturing the Python process's standard output and error, writing them to a log file, and reporting when the service does not respond.
- Expanded blockchain server path discovery for both the project checkout and the packaged distribution.
- Moved Chat and Log into the **Sections** menu and added the connection restart action there. WebNodo remains next to that menu.
- Adjusted the DAO/onboarding flow to preserve one Lucía and one DAO, with users and their islands joining around that shared space.
- Prepared the standalone Windows executable from the current Godot project and `res://WoldVirtual3DP2P.tscn`.
- Published release [`v2.9.6`](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.6) and the [technical-debt issue #164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164).

### Representative code excerpts

These excerpts show the intent behind selected changes in the commit. They are illustrative; the complete reference is the code at branch/tag `v2.9.6`.

**1. Stop the previous loop before restarting the tunnel** — `RedP2P/P2PTunnelManager.cs`:

```csharp
public async Task ReiniciarAsync()
{
    Task? bucleAnterior;
    lock (_sync) bucleAnterior = _bucle;
    Detener();

    if (bucleAnterior != null)
    {
        try { await bucleAnterior.WaitAsync(TimeSpan.FromSeconds(5)).ConfigureAwait(false); }
        catch (TimeoutException) { }
        catch (OperationCanceledException) { }
    }

    await IniciarAsync().ConfigureAwait(false);
}
```

**2. Build the WebNodo session invitation URL** — `Services/WebNodoService.cs`:

```csharp
private static string ConstruirEnlaceInvitacion(
    string tunnel, string? hostRaiz, string token)
{
    if (string.IsNullOrWhiteSpace(tunnel)) return "";

    var enlace = new StringBuilder(tunnel.TrimEnd('/', '?', '&'));
    char separador = '?';

    if (Uri.TryCreate(hostRaiz, UriKind.Absolute, out var hostUri) &&
        (hostUri.Scheme == Uri.UriSchemeHttp || hostUri.Scheme == Uri.UriSchemeHttps) &&
        !string.Equals(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/'),
            tunnel.TrimEnd('/'), StringComparison.OrdinalIgnoreCase))
    {
        enlace.Append(separador).Append("host=")
            .Append(Uri.EscapeDataString(hostUri.GetLeftPart(UriPartial.Path).TrimEnd('/')));
        separador = '&';
    }

    enlace.Append(separador).Append("invitacion=")
        .Append(Uri.EscapeDataString(token));
    return enlace.ToString();
}
```

**3. Capture blockchain process output for diagnostics** — `Services/ServidorBlockchainOficial.cs`:

```csharp
RedirectStandardOutput = true,
RedirectStandardError = true
```

```csharp
_proceso.OutputDataReceived += (_, e) => RegistrarSalida(e.Data);
_proceso.ErrorDataReceived += (_, e) => RegistrarSalida(e.Data);
_proceso.BeginOutputReadLine();
_proceso.BeginErrorReadLine();
```

**4. Deliver an invitation to an already-running instance** — `Services/InstanciaUnica.cs`:

```csharp
string? enlace = await reader.ReadLineAsync().ConfigureAwait(false);
if (!string.IsNullOrWhiteSpace(enlace) && enlace.Length <= 4096)
    recibir(enlace.Trim());
```

### The question we still cannot answer

**Can two users on separate computers and networks actually see each other inside the same DAO?** The code and package are prepared, but an end-to-end test with two independent computers is still outstanding. Seeing “P2P online” by itself does not prove that another user received the invitation, joined the session, and is being replicated correctly.

A DNS failure for `api.trycloudflare.com` was also observed during one test. We therefore cannot yet guarantee that invitations and reconnection will work reliably across all networks.

We invite anyone willing to help test the build from different networks. Download the [v2.9.6 executable](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v2.9.6/DAOLCDMWoldVirtualP2P3Dv2.9.6.exe), enter the DAO, and share in this discussion:

1. Whether both computers join the session and see each other.
2. Whether there is still only one Lucía and one DAO as users and their islands appear.
3. What happens after disconnecting and choosing **Sections → Restart connection**.
4. The WebNodo and blockchain status, plus the Log message if anything fails.
5. Operating system, network type (without sharing private information), and reproducible steps.

### Questions for the merge discussion

- Should `DevDAO` be integrated into `DevAntigravityIDEIA` now, or should we first gather evidence from a two-computer P2P test?
- Which conflict review and validation checks should be required before integration?
- Which branch should be the source of truth for continued connectivity and viewer work?
- Can we organize a joint test and record reproducible results before deciding?
- Which changes should be split into separate commits to make review easier?

Please respond with technical reasoning, test results, and concrete risks. The goal is to decide together how development should proceed without claiming the connection is proven before real-world testing.
