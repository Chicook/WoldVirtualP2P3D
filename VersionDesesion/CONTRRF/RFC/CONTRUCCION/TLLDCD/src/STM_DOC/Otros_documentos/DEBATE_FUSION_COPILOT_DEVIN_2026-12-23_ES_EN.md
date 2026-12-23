# Debate abierto: fusión `DevGithubCopilot` ↔ `DevDevinIA`
# Open debate: `DevGithubCopilot` ↔ `DevDevinIA` merge

**Fecha / Date:** 2026-12-23
**Estado / Status:** Reconciliación manual aplicada en `DevDevinIA` — **sin merge ejecutado** / Manual reconciliation applied on `DevDevinIA` — **no merge executed**

---

## 🇪🇸 ESPAÑOL

### 1. Por qué existe este documento

GitHub sigue mostrando **"Can't automatically merge"** entre `DevGithubCopilot` (base) y `DevDevinIA` (compare). Este documento explica:

1. Qué se hizo hoy para reconciliar las dos ramas **sin ejecutar ningún merge**.
2. Qué conflictos reales se encontraron (algunos invisibles para Git).
3. Qué decisiones necesita tomar la comunidad antes de que el merge sea posible.

**Ningún merge, rebase ni cherry-pick se ha ejecutado.** Todo el trabajo son commits normales sobre `DevDevinIA`, revisables uno a uno en el historial de hoy.

### 2. La medida real de la divergencia

| Dato | Valor |
|---|---|
| `DevGithubCopilot` | `84e2c3d1` |
| `DevDevinIA` | `3b149c69` |
| Commits propios en Copilot | 228 |
| Commits propios en Devin | 189 |
| Bases de merge posibles | **4** (criss-cross: no hay una base limpia) |
| Rutas en conflicto en la simulación | 53 |

La existencia de cuatro bases de merge significa que las ramas se han entrelazado varias veces en el pasado. Cualquier merge futuro será delicado incluso con el contenido ya reconciliado.

### 3. Lo que se hizo hoy (con fragmentos)

#### 3.1 `Red.gd` — el script de Godot estaba roto (P0)

El `Red.gd` de `DevDevinIA` llamaba a funciones que **no existían en el archivo**:

```gdscript
static func resolver_objetivo() -> Dictionary:
	if sesion_validada():          # ← ¡sesion_validada no estaba definida!
		return _objetivo_validado.duplicate(true)   # ← ni _objetivo_validado
```

`Boot.gd`, `ChunkManager.gd` y `Sonda.gd` también las llaman: el proyecto Godot no cargaba. Se restauraron las funciones estáticas de la versión Copilot **conservando el endurecimiento propio de Devin** (validación de baliza `BALIZA_MARCA`/`BALIZA_MAX_BYTES`, redacción de tokens en logs, puertos por instancia):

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

#### 3.2 `UpdateApplier` — rollback transaccional + validación fail-closed (P0)

Copilot tenía rollback con respaldo `.old` pero validación débil. Devin tenía validación fuerte (rehash SHA-256, anti-reparseo, saneado del `.bat`) pero **había eliminado el rollback**. La fusión conserva ambos:

```csharp
internal static bool AplicarConRollback(
    string exeActual, string nuevoExe, string stateDir,
    Func<string, bool>? verificador = null)
{
    // 1. Respaldo .old → 2. copia del nuevo → 3. verificación
    // 4. si falla: restaurar respaldo (restore-on-failure)
    // 5. si verifica: limpiar residuos (cleanup-after-verify)
}
```

Y el script por lotes ahora restaura el binario original si la copia falla:

```bat
:rollback
rem --- Restore-on-failure: restaurar respaldo original ---
if exist "%EXE%.old" (
    if exist "%EXE%" del /f /q "%EXE%" >NUL 2>&1
    move /Y "%EXE%.old" "%EXE%" >NUL 2>&1
)
```

#### 3.3 Interruptores operativos restaurados

Copilot conservaba interruptores que Devin había eliminado; se restauraron en los servidores y en los vigilantes de la ventana:

```csharp
if (Environment.GetEnvironmentVariable("WVP_DISABLE_BLOCKCHAIN") == "1")
{
    VisorLog.Info("[Blockchain] Desactivado por WVP_DISABLE_BLOCKCHAIN=1.");
    return false;
}
```

#### 3.4 Credenciales centralizadas + CLI de cuentas

Se portaron `Seguridad/CredencialesLocales.cs` y `HerraMientas/AltaUsuarioCli.cs` de Copilot, y `MainWindow.Cuenta.cs` ahora usa la validación centralizada (misma regla PBKDF2 para login y pruebas). El visor acepta de nuevo:

```
Visor.exe --alta-usuario <usuario> <clave>
Visor.exe --verificar-usuario <usuario> <clave>
```

imprescindibles para preparar pruebas multiusuario con `WVP_PROFILE_ROOT`.

#### 3.5 VisorLinux sin literales de puerto

Los tres ficheros de VisorLinux volvieron a la forma correcta de Copilot:

```csharp
// Antes (regresión Devin):          // Ahora (centralizado):
bool ok = _relay.Start(8920, 10);     bool ok = _relay.Start(
                                           ConfigRed.PuertoChat,
                                           ConfigRed.RangoChat);
```

#### 3.6 El subsistema de cadena de invitación (el bloque grande)

Se portaron desde Copilot `MotorCadenaInvitacion.cs`, `RegistroNodos.cs` y `SenalInvitacion.cs`, y se integraron en la arquitectura endurecida de Devin:

- `RedP2PServicio` ganó `IniciarCadenaAsync`, `ConectarYEncadenarAsync`, `ConstruirSenal`, `Registro`, `NodoId`.
- `P2PNodo` ganó `/senal` GET/POST con lectura acotada y validación JSON fail-closed.
- `WebNodoService` ganó `/api/senal` público para lectura, `/api/senal` POST autenticado, y las rutas DAO `/api/dao/register|heartbeat|members` + `/api/session/connect` autenticadas por invitación.
- `MainWindow.Red.cs` arranca la cadena y puente portal ↔ motor.

Decisión de seguridad deliberada: **la invitación privada nunca viaja en la señal pública**:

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

Y se eliminó el túnel duplicado: el servicio P2P ya no abre un segundo cloudflared porque el portal WebNodo ya publica el enlace único con `/p2p`:

```csharp
_p2pServicio = new RedP2PServicio(user, ConfigRed.PuertoApiP2PInstancia, iniciarTunelPropio: false);
```

### 4. El conflicto que Git no podía ver

El hallazgo más importante del día **no aparece en ninguna lista de conflictos textuales**. Los tests end-to-end lo revelaron:

> El `P2PNodo` endurecido de Devin exige credencial de sesión en **todas** las rutas:

```csharp
if (!CabecerasSeguras.TokenValido(req, TokenSesion, "invitacion"))
{
    AuditoriaBlindaje.Amenaza("P2PNodo", "token_invalido", ...);
    await ResponderAsync(res, 403, new { error = "forbidden" });
    return;
}
```

> …pero el motor de cadena de Copilot fue diseñado contra un nodo abierto de LAN y no enviaba ninguna credencial. Resultado: la cadena entera habría quedado rechazada con 403 aunque el merge textual hubiera sido limpio.

La solución fusionada: el motor adjunta la credencial de la sesión en cada petición:

```csharp
private HttpRequestMessage CrearMensaje(HttpMethod metodo, string url, string? cuerpo = null)
{
    var mensaje = new HttpRequestMessage(metodo, url);
    if (!string.IsNullOrWhiteSpace(_secreto))
        mensaje.Headers.TryAddWithoutValidation("X-WVP-Invitacion", _secreto);
    // ...
}
```

Consecuencia verificada por tests: un atacante sin la credencial de sesión **ya ni siquiera puede transportar una señal falsa** (403 en transporte), y aunque la transportara, la verificación de firma la rechazaría. El test del nodo falso se adaptó para documentar este comportamiento endurecido.

### 5. Estado de verificación hoy

```
dotnet build Visor3D.csproj   → 0 errores
dotnet test  Visor3DTests     → 220 / 221 superados
```

Los tests portados desde Copilot que hoy pasan incluyen: rollback del actualizador, rechazos del actualizador, descargador OTA, firma de señales, cadena de dos usuarios real sobre HTTP loopback y herencia de `peers[]` por un tercer usuario.

### 6. Lo que falta — decisiones que necesita la comunidad

#### 6.1 Un test end-to-end aún en rojo

`WebNodo_comparte_senal_y_dao_entre_anfitrion_e_invitado_sin_exponer_token` levanta dos portales WebNodo reales y espera el cableado completo de señal y DAO entre ellos. **Se necesita**: revisar el contrato exacto que el test espera entre `ProveedorSenalJson`/`ProcesadorDao` y el despachador en memoria, y decidir si el comportamiento correcto es el del test o si el test debe adaptarse al endurecimiento.

#### 6.2 La lógica DAO completa (decisión de producto)

`MainWindow.Red.cs` tiene un `ProcesarLlamadaDao` simplificado respecto al de Copilot. El de Copilot distingue ids estables por nick, `esPropio` vs `remoto`, normalización de avatares y filtrado contextual de miembros. **Se necesita**: decidir si se porta esa lógica completa endurecida o si la simplificada basta para la 2.9.x.

#### 6.3 El merge en sí — la decisión que no se ha tomado

Aunque el contenido ya está reconciliado, **GitHub seguirá mostrando "Can't automatically merge" hasta que exista un commit de merge** (o un rebase con force-push, desaconsejado). Esto es inevitable: Git compara historiales, no contenido. Opciones sobre la mesa:

1. **Merge commit** de `DevGithubCopilot` en `DevDevinIA` con resolución manual de las 53 rutas siguiendo la matriz del informe. Traerá también deuda estructural de `.dev` y artefactos que habría que limpiar después.
2. **Declarar `DevDevinIA` rama canónica** y archivar `DevGithubCopilot` sin merge, una vez portado lo único pendiente (6.1 y 6.2). Es la opción más limpia en opinión de quien documenta, porque evita arrastrar miles de archivos de deuda estructural.
3. **Rebase**: reescribe historia y exige force-push. Desaconsejado.

#### 6.4 Deuda estructural y artefactos

Copilot arrastra miles de archivos bajo `.dev/` y artefactos de runtime rastreados (`blocks.json`, `seq2seq.json`, `cierre_sesion_blockchain.json`, pesos `pesos_runtime_lucia_*.json`). **Se necesita**: acuerdo de higiene — qué se desrastrea con `git rm --cached` y qué se documenta como runtime local.

#### 6.5 Documentación y CI en conflicto

Los planes/resultados T1 y los workflows de CI difieren estructuralmente (Copilot usa venv aislado + más gates; Devin añade el gate STM_QA). **Se necesita**: unión manual de workflows y decisión sobre dónde vive la documentación de la iteración T1.

### 7. Qué puede hacer la comunidad ahora mismo

1. **Revisar los commits de hoy** en `DevDevinIA` — cada bloque es un commit independiente y legible.
2. **Probar el flujo multiusuario**: `--alta-usuario` para crear dos cuentas, dos instancias con `WVP_INSTANCE_ID=1/2`, entrar con un único enlace y verificar que ambos usuarios se ven.
3. **Pronunciarse sobre 6.2 y 6.3**: ¿DAO completa o simplificada? ¿Merge commit o rama canónica?
4. **Aportar diagnóstico** para el test end-to-end restante (6.1), especialmente quienes conocen el contrato original del portal WebNodo.
5. **No ejecutar merges automáticos**: la historia criss-cross (4 bases) hace que cualquier resolución automática sea arriesgada.

---

## 🇬🇧 ENGLISH

### 1. Why this document exists

GitHub still shows **"Can't automatically merge"** between `DevGithubCopilot` (base) and `DevDevinIA` (compare). This document explains:

1. What was done today to reconcile both branches **without executing any merge**.
2. Which real conflicts were found (some invisible to Git).
3. What the community must decide before the merge becomes possible.

**No merge, rebase or cherry-pick has been executed.** All work is regular commits on `DevDevinIA`, individually reviewable in today's history.

### 2. The real measure of divergence

| Data | Value |
|---|---|
| `DevGithubCopilot` | `84e2c3d1` |
| `DevDevinIA` | `3b149c69` |
| Own commits in Copilot | 228 |
| Own commits in Devin | 189 |
| Possible merge bases | **4** (criss-cross: no single clean base) |
| Conflicted paths in simulation | 53 |

### 3. What was done today (with fragments)

#### 3.1 `Red.gd` — the Godot script was broken (P0)

Devin's `Red.gd` called functions **not defined in the file** (`sesion_validada`, `_objetivo_validado`), and `Boot.gd`/`ChunkManager.gd`/`Sonda.gd` call them too. The static validation block was restored from Copilot while keeping Devin's hardening (beacon validation, token redaction in logs, per-instance ports). Fragments in section 3.1 above are bilingual-safe GDScript.

#### 3.2 `UpdateApplier` — transactional rollback + fail-closed validation (P0)

Copilot had rollback but weak validation; Devin had strong validation (SHA-256 rehash, anti-reparse, batch sanitization) but **had dropped the rollback**. The fusion keeps both: `AplicarConRollback` with backup `.old`, verify, restore-on-failure and cleanup-after-verify — in both the C# API and the generated batch script (fragments above).

#### 3.3 Operational kill switches restored

`WVP_DISABLE_BLOCKCHAIN=1` and `WVP_DISABLE_LUCIA=1` are honored again in both servers and in the window watchdogs.

#### 3.4 Centralized credentials + account CLI

`CredencialesLocales` and `AltaUsuarioCli` were ported; login now uses the same PBKDF2 rule as tests; `--alta-usuario`/`--verificar-usuario` are wired again.

#### 3.5 VisorLinux free of port literals

The three VisorLinux files use `ConfigRed` centralized ports again instead of hardcoded 7890/8911/8920.

#### 3.6 The invitation chain subsystem (the big block)

`MotorCadenaInvitacion`, `RegistroNodos` and `SenalInvitacion` were ported and integrated into Devin's hardened architecture:

- `RedP2PServicio`: `IniciarCadenaAsync`, `ConectarYEncadenarAsync`, `ConstruirSenal`, `Registro`, `NodoId`.
- `P2PNodo`: hardened `/senal` GET/POST (bounded reads, fail-closed JSON validation).
- `WebNodoService`: public `GET /api/senal`, authenticated `POST /api/senal`, authenticated DAO routes.
- Deliberate security decision: **the private invitation never travels in the public signal** (`Invitacion = null`).
- No duplicate tunnel: the P2P service no longer opens a second cloudflared (`iniciarTunelPropio: false`); the WebNodo portal publishes the single public link with `/p2p`.

### 4. The conflict Git could not see

The most important finding of the day **appears in no textual conflict list**. The end-to-end tests revealed it:

> Devin's hardened `P2PNodo` requires the session credential on **every** route (403 otherwise) — but Copilot's chain engine was designed against an open LAN node and sent no credential. The entire chain would have been rejected even if the textual merge had been clean.

The fused solution: the engine attaches `X-WVP-Invitacion` to every request. Verified consequence: an attacker without the session credential **cannot even transport a forged signal** — and even if they could, signature verification would reject it.

### 5. Verification status today

```
dotnet build Visor3D.csproj   → 0 errors
dotnet test  Visor3DTests     → 220 / 221 passed
```

### 6. What is missing — decisions the community must make

1. **One end-to-end test still red** (`WebNodo_comparte_senal_y_dao_entre_anfitrion_e_invitado_sin_exponer_token`): the exact contract between the portal hooks and the in-memory DAO dispatcher must be reviewed, and the community must decide whether the test or the implementation defines correct behavior.
2. **Full DAO logic (product decision)**: Copilot's `ProcesarLlamadaDao` is richer (stable ids, `esPropio`/remote, avatar normalization). Port it hardened, or is the simplified one enough for 2.9.x?
3. **The merge itself — the undecided decision**: GitHub will keep showing "Can't automatically merge" until a merge commit exists. This is unavoidable: Git compares histories, not content. Options:
   - **Merge commit** with manual resolution of the 53 paths — will also pull `.dev` structural debt and artifacts needing cleanup.
   - **Declare `DevDevinIA` canonical** and archive `DevGithubCopilot` without merging, once 6.1 and 6.2 are ported. In the writer's opinion this is the cleanest path.
   - **Rebase**: rewrites history, requires force-push. Not recommended.
4. **Structural debt and artifacts**: tracked runtime artifacts (`blocks.json`, `seq2seq.json`, `pesos_runtime_lucia_*.json`, thousands of `.dev` files) need a hygiene agreement — what gets untracked with `git rm --cached`.
5. **Conflicting docs and CI**: T1 plans/results and CI workflows diverge structurally; a manual union is needed.

### 7. What the community can do right now

1. **Review today's commits** on `DevDevinIA` — each block is an independent, readable commit.
2. **Test the multi-user flow**: `--alta-usuario` to create two accounts, two instances with `WVP_INSTANCE_ID=1/2`, join with a single link, verify both users see each other.
3. **Vote on 6.2 and 6.3**: full or simplified DAO? Merge commit or canonical branch?
4. **Contribute diagnostics** for the remaining end-to-end test, especially those who know the original WebNodo portal contract.
5. **Do not run automatic merges**: the criss-cross history (4 bases) makes any automatic resolution risky.

---

*Documento de debate abierto — los comentarios y posiciones deben añadirse como secciones nuevas con fecha y autoría, no editando las posiciones ajenas.*
*Open debate document — comments and positions should be added as new dated, authored sections, not by editing others' positions.*
