# Informe de desarrollo — 7 de diciembre de 2026
# Development report — December 7, 2026

> **Ramas para revisión / Branches under review:** `DevTraeIA` → `DevDevinIA`
>
> **Alcance / Scope:** resumen bilingüe del trabajo registrado hoy y propuesta de debate
> para que el equipo revise la integración. Este documento no realiza ni autoriza el merge.
>
> **Comparación GitHub / GitHub comparison:** [DevDevinIA ← DevTraeIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDevinIA...DevTraeIA)

## Resumen ejecutivo / Executive summary

### Español

La jornada se centró en endurecer la seguridad y la fiabilidad del visor, prevenir
regresiones mediante STM_QA y estabilizar los túneles P2P. También se mejoraron el
entorno de desarrollo, la solución C# y las comprobaciones de CI.

La comparación de GitHub observada para `DevDevinIA` (base) y `DevTraeIA` (compare)
incluye 20 commits exclusivos de la rama de desarrollo y 1 commit exclusivo de la base.
La interfaz mostrada indica **“Able to merge”**. Esto es una invitación a revisar y debatir
la integración, no una afirmación de que se haya realizado.

### English

Today’s work focused on strengthening viewer security and reliability, preventing
regressions with STM_QA, and stabilizing P2P tunnels. The development environment, C#
solution, and CI checks were also improved.

The GitHub comparison observed for `DevDevinIA` (base) and `DevTraeIA` (compare) contains
20 commits exclusive to the development branch and 1 commit exclusive to the base. The
displayed GitHub page reports **“Able to merge.”** This is an invitation to review and
discuss integration, not a statement that a merge has occurred.

## 1. Seguridad Zero Trust y prueba de presencia / Zero Trust security and proof of presence

### Español

Se incorporó un sistema de prueba de presencia (PoP) con afirmaciones canónicas,
nonces criptográficamente seguros de 128 bits, firmas ECDSA P-256 y caché anti-replay
con expiración. Se endureció IPC con validación de mensajes, enum y nonce, y se añadieron
pruebas de protocolo y presencia. Los manejadores `async void` revisados reciben manejo
de excepciones y protección frente a reentrada; los `catch` vacíos intencionales se
documentan explícitamente.

Fragmento representativo de `ProofOfPresence.cs`:

```csharp
public const int NonceBytes = 16;

return new PresenceClaim(
    issuerId, witnessId, chunk ?? string.Empty,
    Math.Round((double)x, 2), Math.Round((double)y, 2), Math.Round((double)z, 2),
    timestampUnix ?? DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
    Convert.ToHexString(RandomNumberGenerator.GetBytes(NonceBytes)).ToLowerInvariant());
```

### English

A proof-of-presence (PoP) system was added with canonical claims, cryptographically
secure 128-bit nonces, ECDSA P-256 signatures, and an expiring anti-replay cache. IPC
validation was strengthened for messages, enums, and nonces, with protocol and presence
tests added. Reviewed `async void` handlers now include exception handling and
re-entrancy protection; intentional empty `catch` blocks are explicitly documented.

Representative excerpt from `ProofOfPresence.cs`:

```csharp
public const int NonceBytes = 16;

return new PresenceClaim(
    issuerId, witnessId, chunk ?? string.Empty,
    Math.Round((double)x, 2), Math.Round((double)y, 2), Math.Round((double)z, 2),
    timestampUnix ?? DateTimeOffset.UtcNow.ToUnixTimeSeconds(),
    Convert.ToHexString(RandomNumberGenerator.GetBytes(NonceBytes)).ToLowerInvariant());
```

## 2. Reutilización de conexiones HTTP / HTTP connection reuse

### Español

Se centralizó la construcción de `HttpClient` en `HttpClientFactory`, migrando las
instancias directas identificadas. El handler compartido recicla conexiones cada cinco
minutos para conservar el pool y adaptarse a cambios DNS, reduciendo el riesgo de
agotamiento de puertos efímeros (`TIME_WAIT`).

```csharp
private static readonly SocketsHttpHandler HandlerCompartido = new()
{
    PooledConnectionLifetime = TimeSpan.FromMinutes(5),
};

public static HttpClient Crear(TimeSpan? timeout = null)
    => Construir(HandlerCompartido, timeout);
```

### English

`HttpClient` construction was centralized in `HttpClientFactory`, and the identified
direct instances were migrated. The shared handler recycles connections every five
minutes, preserving connection pooling while allowing DNS changes and reducing the risk
of ephemeral-port exhaustion (`TIME_WAIT`).

```csharp
private static readonly SocketsHttpHandler HandlerCompartido = new()
{
    PooledConnectionLifetime = TimeSpan.FromMinutes(5),
};

public static HttpClient Crear(TimeSpan? timeout = null)
    => Construir(HandlerCompartido, timeout);
```

## 3. Túneles efímeros P2P / Ephemeral P2P tunnels

### Español

Se consolidó la definición de proveedores, argumentos y patrones de URL en
`CatalogoProveedoresTunel`, consumida por los motores del visor y servidor. El ciclo de
vida persiste PID por túnel y slot, valida proceso y hora de inicio antes de barrer
huérfanos, registra eventos y verifica periódicamente la URL pública mediante `HEAD`.
Ante fallos consecutivos relanza el túnel con backoff y jitter para evitar reconexiones
sincronizadas. Se añadieron pruebas del catálogo, PID, jitter y salud, además de la regla
STM_QA que impide reintroducir plantillas de túnel duplicadas.

```csharp
private const int HealthIntervaloSeg = 20;
private const int HealthTimeoutSeg = 10;
private const int HealthFallosMax = 3;

int espera = CatalogoProveedoresTunel.ConJitter(baseEspera);
```

### English

Provider definitions, arguments, and URL patterns were consolidated in
`CatalogoProveedoresTunel`, shared by the viewer and server tunnel engines. The lifecycle
persists a PID per tunnel slot, validates the process and start time before cleaning up
orphans, logs tunnel events, and periodically probes the public URL with `HEAD`. After
consecutive failures, it restarts the tunnel with backoff and jitter to avoid synchronized
retries. Tests cover the catalog, PID handling, jitter, and health checks; an STM_QA rule
prevents duplicate tunnel templates from being reintroduced.

```csharp
private const int HealthIntervalSeconds = 20;
private const int HealthTimeoutSeconds = 10;
private const int MaxHealthFailures = 3;

int delay = CatalogoProveedoresTunel.ConJitter(baseDelay);
```

The English identifiers are explanatory translations of the implementation identifiers.

## 4. STM_QA y puerta de calidad / STM_QA and quality gate

### Español

Se creó STM_QA con implementaciones Python y C# que comparten `catalogo.json` como
fuente de reglas. La puerta detecta, entre otros casos, creación directa de `HttpClient`,
`catch` vacío sin justificación, `async void` sin manejo/guarda y definiciones de motor
de túnel fuera del catálogo único. Se añadieron pruebas y workflows reutilizables para CI.

Ejemplo de regla compartida:

```json
{
  "id": "QA-HTTPCLIENTE-DIRECTO",
  "severidad": "ALTA",
  "descripcion": "Instanciacion directa de HttpClient",
  "preventivo": "Usa HttpClientFactory con handler compartido."
}
```

### English

STM_QA was introduced with Python and C# implementations sharing `catalogo.json` as the
single source of rules. The gate detects, among other cases, direct `HttpClient`
construction, undocumented empty `catch` blocks, `async void` methods without exception
handling/re-entry guards, and tunnel-engine definitions outside the unified catalog.
Tests and reusable CI workflows were added.

Example shared rule:

```json
{
  "id": "QA-HTTPCLIENTE-DIRECTO",
  "severidad": "ALTA",
  "descripcion": "Instanciacion directa de HttpClient",
  "preventivo": "Usa HttpClientFactory con handler compartido."
}
```

The code remains unchanged in both language versions; its fields are explained here in
English: severity is high, the rule detects direct `HttpClient` construction, and the
prevention is to use `HttpClientFactory` with a shared handler.

## 5. Entorno, solución y flujo de trabajo / Development environment, solution, and workflow

### Español

- Se trasladó la configuración de Trae al workspace técnico `.dev` y se incorporó
  `traer-trae` al gestor de entorno, con rutas portables.
- Se añadió `Visor3D.sln` para cargar conjuntamente visor y pruebas en el IDE.
- Se agregó `.editorconfig` para controlar severidades de estilo C# y reducir diagnósticos
  cosméticos.
- Se verificó que los temporales de pytest en `.dev/tmp/` queden ignorados. El commit
  `3fedd8f1` los retiró del índice (89 artefactos) sin borrarlos del disco.
- Se actualizaron lanzadores de LucIA/visor, componentes de inicio y archivos de
  configuración asociados.

### English

- Trae configuration was moved into the technical `.dev` workspace and `traer-trae` was
  added to the environment manager, with portable paths.
- `Visor3D.sln` was added so the IDE can load the viewer and its tests together.
- `.editorconfig` now controls C# style severities and reduces cosmetic diagnostics.
- Pytest temporary files under `.dev/tmp/` are ignored. Commit `3fedd8f1` removed 89
  artifacts from Git's index without deleting them from disk.
- LucIA/viewer launchers, startup components, and related configuration files were updated.

## 6. Pruebas y estado de validación / Tests and validation status

### Español

La validación registrada tras el rebase reportó compilación .NET sin errores ni
advertencias y 85 pruebas xUnit superadas. Se reportaron también 107 fallos preexistentes
en pytest, relacionados con `montar_pck` y el directorio de trabajo de pruebas de versión;
no se atribuyeron al rebase. El commit final de higiene solo dejó de rastrear artefactos
temporales y no cambió código ejecutable. No se volvieron a ejecutar las suites durante
la preparación de este documento.

### English

Validation recorded after the rebase reported a .NET build with zero errors and warnings
and 85 passing xUnit tests. It also reported 107 pre-existing pytest failures related to
`montar_pck` and working-directory assumptions in version tests; they were not attributed
to the rebase. The final hygiene commit only stopped tracking temporary artifacts and did
not change executable code. Test suites were not rerun while preparing this document.

## 7. Debate propuesto: integrar en supervisión / Proposed discussion: integrate into supervision

### Español

Invitamos a revisar la rama **`DevTraeIA`** y debatir su integración en la rama de
supervisión **`DevDevinIA`**:

- Comparación: [DevDevinIA ← DevTraeIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDevinIA...DevTraeIA)
- Comparación consultada: 20 commits por delante en `DevTraeIA` y 1 commit exclusivo en
  `DevDevinIA`; la página mostrada indica que GitHub permite el merge.
- Temas para revisar: cobertura STM_QA/CI, seguridad PoP e IPC, ciclo de vida de túneles,
  impacto del commit exclusivo de la base y resultados de pruebas en el entorno de
  supervisión.
- Solicitamos comentarios, observaciones de compatibilidad y aprobación de los
  responsables antes de integrar.

Se invita a **@Chicook** y **@radiocantantesmesl-hue** a participar en la revisión y se
agradecen comentarios del resto de colaboradores. **No se ha creado un merge ni se ha
modificado `DevDevinIA`; la integración queda pendiente de la decisión del equipo.**

### English

We invite the team to review **`DevTraeIA`** and discuss integrating it into the
supervision branch **`DevDevinIA`**:

- Comparison: [DevDevinIA ← DevTraeIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevDevinIA...DevTraeIA)
- Comparison checked: `DevTraeIA` is 20 commits ahead, while `DevDevinIA` has 1 exclusive
  commit; the displayed GitHub page says the branches are able to merge.
- Review topics: STM_QA/CI coverage, PoP and IPC security, tunnel lifecycle, the
  base-exclusive commit's impact, and test results in the supervision environment.
- Please share review comments, compatibility concerns, and maintainer approval before
  integration.

**@Chicook** and **@radiocantantesmesl-hue** are invited to join the review; feedback from
the other contributors is welcome. **No merge has been created and `DevDevinIA` has not
been modified; integration remains subject to the team's decision.**

## Referencias / References

- [ProofOfPresence.cs](../../../../TLLDCD/src/VSC%23/Visor3Ddesarrollo/Seguridad/Presencia/ProofOfPresence.cs)
- [HttpClientFactory.cs](../../../../TLLDCD/src/VSC%23/Visor3Ddesarrollo/Services/HttpClientFactory.cs)
- [CatalogoProveedoresTunel.cs](../../../../TLLDCD/src/VSC%23/Visor3Ddesarrollo/RedP2P/CatalogoProveedoresTunel.cs)
- [TunnelProcessRegistry.cs](../../../../TLLDCD/src/VSC%23/Visor3Ddesarrollo/RedP2P/TunnelProcessRegistry.cs)
- [STM_QA/catalogo.json](../../../../TLLDCD/src/STM_HRTS/STM_QA/catalogo.json)
- [Workflow CI](../../../../.dev/.github/workflows/ci.yml)
