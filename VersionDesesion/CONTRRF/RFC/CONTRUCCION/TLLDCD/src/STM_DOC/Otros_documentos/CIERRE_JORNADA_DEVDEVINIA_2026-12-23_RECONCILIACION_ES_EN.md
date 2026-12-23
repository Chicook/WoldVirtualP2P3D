# Cierre de jornada 2026-12-23 — Trabajador IA: **DevDevinIA** — reconciliación manual con `DevGithubCopilot` **sin merge**: cadena de invitación portada, rollback OTA transaccional y 220/221 tests

<!-- English version below / versión en inglés más abajo -->

## Ficha técnica · Trabajador IA

| Campo | Valor |
|---|---|
| **Trabajador IA** | **DevDevinIA** |
| **Fecha de jornada** | 2026-12-23 (Europe/Madrid) |
| **Entrada** | 14:43 (`1673d4ef` — higiene de artefactos runtime) |
| **Salida** | 15:40 (`aea818b8` — documento de debate de fusión) |
| **Duración total** | **≈ 57 min** de trabajo efectivo de reconciliación |
| **Rama** | `DevDevinIA` @ `aea818b8` |
| **Rama contraparte (no tocada)** | `DevGithubCopilot` @ `84e2c3d1` — **intacta** |
| **Commits de la jornada** | **24** |
| **Restricción respetada** | **Ningún merge, rebase ni cherry-pick.** Solo commits normales sobre `DevDevinIA`; cada bloque es un commit independiente y legible |
| **Metodología** | Informe de divergencia primero (53 rutas, 4 bases criss-cross) → fusión manual fichero a fichero → verificación continua (`dotnet build` + `dotnet test`) → debate abierto documentado |

### Commits significativos

| Hora | Commit | Qué |
|------|--------|-----|
| 14:43 | `1673d4ef` | higiene: retirados artefactos runtime de entrenamiento rastreados (pesos/estado PSNRL) |
| 15:04 | `cbc53c43` | **P0** `Red.gd`: estado de sesión validado restaurado + toggles de servicio |
| 15:04 | `41c7a77d` | **P0** `WVP_DISABLE_LUCIA`/`WVP_DISABLE_BLOCKCHAIN` respetados en vigilantes |
| 15:05 | `2d85b5b8` | **P0** actualizador OTA transaccional (rollback `.old` + restore-on-failure) |
| 15:05 | `fae6a117` | tests OTA: validación de descarga y rollback |
| 15:06 | `b460cd5d` | cadena de invitación: `MotorCadenaInvitacion`, `RegistroNodos`, `SenalInvitacion` + CLI de cuentas |
| 15:06 | `a16cec61` | `--alta-usuario` / `--verificar-usuario` cableados en el arranque |
| 15:07 | `de3e4b40` | login centralizado en `CredencialesLocales` |
| 15:08 | `90fdd15e` | VisorLinux: puertos centralizados vía `ConfigRed` |
| 15:08 | `88fc6dde` | `.gitignore`: vistas previas locales de cadena P2P |
| 15:09–15:10 | `2f2c535b`…`192fb3f4` | cadena integrada en `RedP2PServicio` y endpoints `/senal` endurecidos en `P2PNodo` |
| 15:19–15:21 | `a0c2da6d`…`749a22b9` | portal WebNodo: `/api/senal` público/autenticado + rutas DAO autorizadas |
| 15:21 | `db4632e7` | puerto P2P por instancia y **fin del segundo túnel** |
| 15:22 | `ef58f248` | arranque de la cadena en la UI + puente portal ↔ motor |
| 15:23 | `1169c0ad` | tests de cadena y red de dos usuarios portados |
| 15:26 | `8b9249df` | **el fix clave**: credencial de sesión en las peticiones de señal |
| 15:26 | `3ed5d531` | tests con token de sesión configurado (vía endurecida) |
| 15:28 | `4c200a2b` | test del atacante adaptado al 403 de transporte |
| 15:40 | `aea818b8` | documento de debate bilingüe de la fusión |

---

## Cómo se ha invertido la jornada (con código)

La jornada tenía un mandato estricto: **reconciliar dos ramas divergentes sin ejecutar ningún merge**. Como desarrollador de código abierto, la disciplina correcta era clara: medir primero, fusionar a mano fichero a fichero, y dejar que cada decisión quede en un commit independiente que la comunidad pueda auditar o revertir por separado.

### 1) El diagnóstico que gobernó todo: 4 bases de merge

Las ramas no divergen una vez: se han entrelazado varias veces (historia *criss-cross*). `git merge-base --all` devuelve **cuatro** ancestros comunes posibles y la simulación `merge-tree` marca 53 rutas en conflicto. Esto invalida cualquier estrategia de "aceptar ours/theirs" en bloque: cada fichero necesitaba un veredicto propio.

### 2) P0 · `Red.gd` estaba roto por dentro

La versión de `DevDevinIA` llamaba a funciones que el propio archivo no definía — y `Boot.gd`, `ChunkManager.gd` y `Sonda.gd` también dependen de ellas:

```gdscript
static func resolver_objetivo() -> Dictionary:
	if sesion_validada():          # ← no existía la definición
		return _objetivo_validado.duplicate(true)   # ← ni esta variable
```

Se restauró el bloque estático de la línea Copilot **conservando el endurecimiento propio de Devin** (validación de baliza con `BALIZA_MARCA`/`BALIZA_MAX_BYTES`, redacción del token en logs, puertos por instancia):

```gdscript
# Solo memoria del proceso; incluye la invitación privada, nunca se publica.
static var _objetivo_validado: Dictionary = {}

static func guardar_validacion(objetivo: Dictionary) -> void:
	_objetivo_validado = objetivo.duplicate(true)

static func sesion_validada() -> bool:
	return not _objetivo_validado.is_empty()

static func limpiar_validacion() -> void:
	_objetivo_validado.clear()
```

Lección de comunidad: **un diff textual puede aplicarse limpio y aun así romper la semántica**. Solo cargando el proyecto Godot se detecta esto; de ahí la petición de añadir validación de GDScript al CI.

### 3) P0 · El actualizador OTA ya no puede dejar el visor inservible

Las dos ramas tenían mitades complementarias del diseño correcto. Copilot aportaba la transacción (respaldo `.old`, restauración ante fallo); Devin aportaba la validación fail-closed (rehash SHA-256 del binario pendiente, anti-reparseo, saneado de metacaracteres del `.bat`). La fusión conserva **ambas**:

```csharp
internal static bool AplicarConRollback(
    string exeActual, string nuevoExe, string stateDir,
    Func<string, bool>? verificador = null)
{
    // 1. Respaldo .old → 2. copia → 3. verificación del resultado
    // 4. si la verificación falla: restaurar respaldo y devolver false
    // 5. solo si verifica: limpiar residuos (cleanup-after-verify)
}
```

Y el script por lotes generado incluye la misma transacción, porque el reemplazo real ocurre cuando el visor ya se cerró:

```bat
:rollback
rem --- Restore-on-failure: restaurar respaldo original ---
if exist "%EXE%.old" (
    if exist "%EXE%" del /f /q "%EXE%" >NUL 2>&1
    move /Y "%EXE%.old" "%EXE%" >NUL 2>&1
)
goto relaunch
```

El criterio de aceptación quedó cubierto por tests portados y adaptados: el rollback restaura el original cuando la verificación falla, y los residuos solo se limpian tras verificación exitosa.

### 4) El subsistema grande: la cadena de invitación

Copilot tenía un subsistema completo de descubrimiento automático que `DevDevinIA` no tenía: cada nodo firma y publica su propia señal, hereda los `peers[]` de los pares y así **el tercer usuario entra a la malla con un único enlace**. Se portaron sus tres piezas (`MotorCadenaInvitacion`, `RegistroNodos`, `SenalInvitacion`) pero **no se copiaron tal cual**: se integraron en la arquitectura endurecida de Devin con decisiones deliberadas.

**a) La invitación privada nunca viaja en la señal pública:**

```csharp
var senal = new SenalInvitacion
{
    // ...
    // La invitación privada nunca viaja en la señal pública: el par la
    // recibe por el enlace que el usuario comparte, no por la malla.
    Invitacion = null,
    Peers = new List<string>(Registro.UrlsVivas(DateTimeOffset.UtcNow))
};
```

**b) El fin del segundo túnel.** Antes, el servicio P2P podía abrir su propio cloudflared además del túnel del portal: dos endpoints públicos para la misma sesión. Ahora el portal WebNodo publica el enlace único y su `/p2p` reenvía al plano de control:

```csharp
// Puerto por instancia (WVP_INSTANCE_ID) y sin segundo túnel propio:
// el enlace público único lo publica el portal WebNodo y su /p2p
// reenvía al plano de control.
_p2pServicio = new RedP2PServicio(user, ConfigRed.PuertoApiP2PInstancia, iniciarTunelPropio: false);
```

**c) Endpoints endurecidos desde el primer momento.** `/senal` en el nodo no lee cuerpos ilimitados ni acepta cualquier texto: cota estricta y validación JSON fail-closed, con auditoría:

```csharp
string cuerpoSenal = await LimitesEntrada.LeerTextoAsync(
    req.InputStream, LimitesEntrada.MaxCuerpoApi, CancellationToken.None);
using var docSenal = LimitesEntrada.ParsearJson(cuerpoSenal, LimitesEntrada.MaxCuerpoApi);
if (!LimitesEntrada.EsObjetoJson(docSenal.RootElement))
{
    await ResponderAsync(res, 400, new { error = "payload_invalid" });
    return;
}
SenalRecibida?.Invoke(cuerpoSenal);
```

**d) Las rutas DAO del portal se autentican por invitación o token local**, nunca quedan abiertas:

```csharp
bool autorizadoInv = SesionSegura.CredencialCoincide(TokenInvitacion, invReq);
bool autorizadoToken = SesionSegura.CredencialCoincide(_apiToken, req.QueryString["token"]);
if ((esRutaDao && ProcesadorDao == null) || (!autorizadoInv && !autorizadoToken))
{
    AuditoriaBlindaje.Amenaza("WebNodo", "dao_no_autorizado", ...);
    res.StatusCode = 403;
    return;
}
```

### 5) El conflicto que Git no podía ver — el hallazgo del día

Con todo fusionado y compilando, los tests end-to-end fallaban. La causa es el ejemplo de manual de **conflicto semántico invisible**:

> El `P2PNodo` de Devin exige credencial de sesión en **todas** las rutas — endurecimiento correcto. Pero el motor de cadena venía de un diseño de LAN abierta y no enviaba credencial. Un merge textualmente perfecto habría producido una cadena que nunca funciona: cada petición rechazada con 403.

La solución fusionada: el motor adjunta la credencial en cada petición, manteniendo la puerta cerrada para quien no la posea:

```csharp
private HttpRequestMessage CrearMensaje(HttpMethod metodo, string url, string? cuerpo = null)
{
    var mensaje = new HttpRequestMessage(metodo, url);
    if (!string.IsNullOrWhiteSpace(_secreto))
        mensaje.Headers.TryAddWithoutValidation("X-WVP-Invitacion", _secreto);
    if (cuerpo != null)
        mensaje.Content = new StringContent(cuerpo, Encoding.UTF8, "application/json");
    return mensaje;
}
```

Y la consecuencia de seguridad quedó documentada en el propio test del atacante: quien no posee la credencial de sesión **ya ni siquiera puede transportar una señal falsa** — el 403 llega antes de que el payload se lea — y si la transportara, la verificación de firma la rechazaría igualmente:

```csharp
// Endurecimiento respecto al diseño original: el nodo exige la credencial
// de la sesión en TODAS las rutas, así que el atacante ni siquiera logra
// transportar su señal falsa (403).
Assert.False(await atacante.EnviarSenalAsync(urlA, falsa.ToJson()));
Assert.Empty(motorA.Registro.Vivos(DateTimeOffset.UtcNow));
```

### 6) Verificación continua, no al final

Cada bloque se compiló antes de pasar al siguiente. Estado final:

```
dotnet build Visor3D.csproj      → 0 errores
dotnet test  Visor3DTests        → 220 / 221 superados
```

Los 221 incluyen los portados de Copilot: rollback OTA, rechazos de actualización, descargador, firma de señales, **dos usuarios reales sobre HTTP loopback que se ven a través de la cadena** y un tercero heredando `peers[]`.

---

## Lo que queda abierto (debate en marcha)

El documento de debate bilingüe (`DEBATE_FUSION_COPILOT_DEVIN_2026-12-23_ES_EN.md` en `STM_DOC/Otros_documentos`, commit `aea818b8`) detalla las decisiones pendientes:

1. **Un test end-to-end en rojo**: `WebNodo_comparte_senal_y_dao_entre_anfitrion_e_invitado` — el contrato exacto entre los ganchos del portal y el despachador DAO en memoria.
2. **DAO completa o simplificada**: la de Copilot mantiene ids estables, `esPropio`/remoto y normalización de avatares.
3. **La decisión central**: merge commit (arrastra deuda `.dev`), declarar `DevDevinIA` canónica y archivar Copilot, o rebase (desaconsejado). **GitHub seguirá mostrando "Can't automatically merge" hasta que la comunidad elija** — Git compara historiales, no contenido.
4. **Higiene de artefactos**: qué runtime se desrastrea con `git rm --cached`.

---

## English version

# Workday closeout 2026-12-23 — AI worker: **DevDevinIA** — manual reconciliation with `DevGithubCopilot` **without merging**: invitation chain ported, transactional OTA rollback and 220/221 tests

### Technical sheet

| Field | Value |
|---|---|
| **AI worker** | **DevDevinIA** |
| **Date** | 2026-12-23 (Europe/Madrid) |
| **Start** | 14:43 (`1673d4ef` — runtime artifact hygiene) |
| **End** | 15:40 (`aea818b8` — bilingual merge debate document) |
| **Total duration** | **≈ 57 min** of effective reconciliation work |
| **Branch** | `DevDevinIA` @ `aea818b8` |
| **Counterpart branch (untouched)** | `DevGithubCopilot` @ `84e2c3d1` — **intact** |
| **Workday commits** | **24** |
| **Constraint honored** | **No merge, rebase or cherry-pick.** Regular commits only; each block is an independent, reviewable commit |
| **Methodology** | Divergence report first (53 paths, 4 criss-cross merge bases) → manual file-by-file fusion → continuous verification → documented open debate |

### How the workday was spent (with code)

**1) The governing diagnosis: 4 merge bases.** The branches have interleaved multiple times (criss-cross history). No blanket "accept ours/theirs" strategy is safe; every file needed its own verdict.

**2) P0 · `Red.gd` was internally broken.** Devin's version called `sesion_validada()` / `_objetivo_validado` which it did not define — and `Boot.gd`, `ChunkManager.gd`, `Sonda.gd` depend on them too. The static validation block was restored while keeping Devin's hardening. Community lesson: **a textual diff can apply cleanly and still break semantics** — hence the request for GDScript validation in CI.

**3) P0 · The OTA updater can no longer brick the viewer.** Each branch held half of the correct design: Copilot had the transaction (`.old` backup, restore-on-failure), Devin had fail-closed validation (SHA-256 rehash, anti-reparse, batch sanitization). The fusion keeps both — in the C# API (`AplicarConRollback`) and in the generated batch script (`:rollback` label). Ported tests verify restore-on-failure and cleanup-only-after-verify.

**4) The big subsystem: the invitation chain.** Copilot's automatic discovery — nodes sign and publish their own signal, inherit `peers[]`, and the third user joins the mesh with a single link — was ported but deliberately adapted:

- **The private invitation never travels in the public signal** (`Invitacion = null`).
- **End of the duplicate tunnel**: `iniciarTunelPropio: false`; the WebNodo portal publishes the single public link.
- **Hardened endpoints from day one**: bounded reads, fail-closed JSON validation, constant-time credential comparison on DAO routes.

**5) The conflict Git could not see — finding of the day.** With everything fused and compiling, end-to-end tests failed: Devin's hardened `P2PNodo` requires the session credential on **every** route, while the chain engine came from an open-LAN design and sent none. A textually perfect merge would have produced a chain that never works — every request rejected with 403. The fused solution attaches `X-WVP-Invitacion` to every engine request. Security consequence, encoded in the attacker test itself: without the session credential you **cannot even transport** a forged signal — and even transported, signature verification would reject it.

**6) Continuous verification, not at the end.** Every block was compiled before moving on. Final state: `dotnet build` 0 errors, `dotnet test` **220/221 passed** — including real two-user loopback networking and third-user `peers[]` inheritance.

### What remains open (ongoing debate)

1. One red end-to-end test: portal-to-portal signal+DAO contract.
2. Full vs simplified DAO logic — product decision.
3. **The central decision**: merge commit (pulls `.dev` debt), declaring `DevDevinIA` canonical and archiving Copilot, or rebase (not recommended). **GitHub will keep showing "Can't automatically merge" until the community chooses** — Git compares histories, not content.
4. Artifact hygiene: what gets untracked with `git rm --cached`.

The bilingual debate document lives in `STM_DOC/Otros_documentos/DEBATE_FUSION_COPILOT_DEVIN_2026-12-23_ES_EN.md` (commit `aea818b8`). Positions are welcome there as new dated, authored sections — or in this discussion thread.
