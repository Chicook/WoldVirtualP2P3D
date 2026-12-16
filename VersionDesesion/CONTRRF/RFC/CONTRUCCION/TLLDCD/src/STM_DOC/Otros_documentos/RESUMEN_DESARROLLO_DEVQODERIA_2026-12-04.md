# Resumen de desarrollo · `DevQoderIA` — 2026-12-04
# Development summary · `DevQoderIA` — 2026-12-04

**Fecha / Date:** 2026-12-04
**Rama / Branch:** `DevQoderIA` (integración con `DevOpenCodeIA` preparada y subida; **sin mergear**)
**Naturaleza / Nature:** resumen bilingüe de lo desarrollado hoy, con fragmentos de código e
invitación al debate y a la revisión del código **antes de aprobar el merge**.
/ Bilingual summary of today's work, with code fragments and an invitation to debate and
review the code **before approving the merge**.

---

## 1. Resumen ejecutivo / Executive summary

### ES
Hoy se cerraron 15 commits en `DevQoderIA` que cubren cinco frentes: **(1)** la
integración de `DevOpenCodeIA` (8 conflictos resueltos y los cambios propios portados a
las clases parciales de la partición F3), **(2)** seguridad (retirada de un dropper
EtherHiding, núcleo de presencia zero-trust con anti-replay, cierre de exposiciones en
IPC/WebNodo/P2PNodo), **(3)** restauración de la API real de la red neuronal ENRN,
**(4)** subsistema de reducción de deuda técnica (C#+Python en `.dev`) y **(5)** el
documento de respuesta al debate de versionado del protocolo P2P (P-01…P-08). La
verificación completa terminó en **VERDE** (242 passed / 10 skipped / 86 xfailed; build
WPF 0 errores / 0 avisos).

### EN
Today 15 commits landed on `DevQoderIA` across five fronts: **(1)** integrating
`DevOpenCodeIA` (8 conflicts resolved and our changes ported to the F3 partition's
partial classes), **(2)** security (removal of an EtherHiding dropper, a zero-trust
presence core with anti-replay, closing exposures in IPC/WebNodo/P2PNodo), **(3)**
restoring the real ENRN neural-network API, **(4)** a technical-debt reduction subsystem
(C#+Python in `.dev`), and **(5)** the response document to the P2P protocol-versioning
debate (P-01…P-08). The full verification finished **GREEN** (242 passed / 10 skipped /
86 xfailed; WPF build 0 errors / 0 warnings).

---

## 2. Commits del día / Today's commits

| Commit | Área / Area |
|---|---|
| `138b3a3c` merge: integrar DevOpenCodeIA en DevQoderIA (PR auto-fusionable) | Integración / Integration |
| `73b7dc60` chore(verificacion): hacer fail-closed las puertas y el build | Verificación / Verification |
| `f043ae9f` fix(neuronal): restaurar la API real de ENRN y sus espejos | Neuronal / Neural |
| `f6fbfd7f` fix(seguridad): cerrar replay y exposiciones en presencia e IPC | Seguridad / Security |
| `b2ccbc9b` chore(deuda): incluir gestor_entorno y verificar.ps1 | Deuda técnica / Tech debt |
| `42c335ec` feat(deuda): subsistema de reduccion de deuda tecnica C#+Python | Deuda técnica / Tech debt |
| `4218394a` feat(dq7): GestorCachePytestDQ7 (fachada del provider por defecto) | Deuda técnica / Tech debt |
| `94c015eb` chore(entorno): cache de ruff centralizada en .dev | Entorno / Tooling |
| `c3485e5c` feat(presencia): STM_PRESENCIA — nucleo PoP zero-trust | Seguridad / Security |
| `f8772600` test(deuda): DT-06 y DQ-3 con xfail fechado; acta F1 | Deuda técnica / Tech debt |
| `d8629b12` fix(godot): DQ-2 contar escenas — el verde ciego ahora falla | Deuda técnica / Tech debt |
| `a7ab37a9` test(deuda): F4 triage xfail en s4/s5 | Deuda técnica / Tech debt |
| `b3ebaf1d` docs(review): adenda al PR #174 con F0, D6 y DQ-3/DQ-7 (ES/EN) | Revisión / Review |
| `d6d27f2f` fix(deuda): F3 resolver D6/DQ-7/DQ-8 y colocar el PCK real | Deuda técnica / Tech debt |
| `eb63ab0a` fix(seguridad): F0 retirar el dropper EtherHiding | Seguridad / Security |

Además quedan dos documentos **sin commitear** (este y
`RESPUESTA_DEBATE_VERSIONADO_PROTOCOLO_P2P_2026-12-04.md`). / Additionally two documents
remain uncommitted (this one and the protocol-debate response).

---

## 3. Detalle por área con fragmentos de código / Detail by area with code fragments

### 3.1 Integración `DevOpenCodeIA` → `DevQoderIA` (merge preparado, sin ejecutar)

**ES — Qué se hizo.** Se resolvieron los 8 ficheros en conflicto del merge y los cambios
propios se portaron a las clases parciales que introduce la partición F3 de la base
(`MainWindow.Red.cs`, `MainWindow.Mundo.cs`, `MainWindow.Chat.cs`); `MainWindow.xaml.cs`
quedó reducido a 632 líneas. El commit del merge (`138b3a3c`) se subió con push normal
(fast-forward, sin force). **No se mergeó** en `DevOpenCodeIA` ni se tocó ningún PR.

**EN — What was done.** The 8 conflicted files were resolved and our changes were ported
to the partial classes introduced by the base's F3 partition (`MainWindow.Red.cs`,
`MainWindow.Mundo.cs`, `MainWindow.Chat.cs`); `MainWindow.xaml.cs` was reduced to 632
lines. The merge commit (`138b3a3c`) was pushed normally (fast-forward, no force). It was
**not merged** into `DevOpenCodeIA` and no PR was touched.

**Fragmento / Fragment — `MainWindow.Red.cs:54` (puerto dinámico de nodos LAN):**
```csharp
int puerto = _puertosRedLan.TryGetValue(ip, out int p) ? p : DescubrimientoP2P.PuertoGodot;
```
> Si la baliza LAN anunció un puerto (`_WS_`), se usa ese; si no, el puerto por defecto
> de Godot. Evita fijar 8911 y respeta la resolución dinámica (H3).
> If the LAN beacon advertised a port (`_WS_`), use it; otherwise Godot's default. Avoids
> hard-coding 8911 and respects dynamic resolution (H3).

**Fragmento / Fragment — `MainWindow.Red.cs:978-1040` (túnel Cloudflare, idempotente):**
```csharp
private async Task EstablecerTunelEfimeroCoreAsync()
{
    // Idempotente: si ya hay un túnel activo con URL, no volver a levantarlo
    if (_tunnelProcess != null && !_tunnelProcess.HasExited && !string.IsNullOrWhiteSpace(App.WebNodo.PublicTunnelUrl))
    { /* ...reutiliza la URL y actualiza la UI... */ return; }

    TunnelProcessRegistry.BarrerHuerfano(TunelWebNodoSlot);      // mata cloudflared huérfano
    if (!App.WebNodo.IsRunning) App.WebNodo.Start();

    string? cfExe = await BuscarODescargarCloudflaredAsync(CancellationToken.None);
    var res = await TryRunProcessTunnelAsync(
        cfExe,
        $"tunnel --url http://127.0.0.1:{webPort} --http-host-header 127.0.0.1:{webPort} --no-autoupdate",
        @"https://[\w\-]+\.trycloudflare\.com", 12000, CancellationToken.None, /*...*/);
    if (res != null && !string.IsNullOrEmpty(res.Url))
    {
        _tunnelProcess = res.Process;
        VigilarCaidaTunel(res.Process);                          // reconexión automática
        TunnelProcessRegistry.Persistir(TunelWebNodoSlot, res.Process.Id);
    }
}
```
> Publica el WebNodo por Cloudflare (único proveedor habilitado), barre procesos huérfanos
> de ejecuciones anteriores y extrae la URL pública con Regex.
> Publishes the WebNodo through Cloudflare (only enabled provider), sweeps orphan
> processes from previous runs and extracts the public URL with Regex.

**Fragmento / Fragment — `MainWindow.Red.cs:1092-1119` (vigilancia y reconexión):**
```csharp
private void VigilarCaidaTunel(Process proceso)
{
    proceso.EnableRaisingEvents = true;
    proceso.Exited += (_, _) =>
    {
        // ... invalida la invitación y la URL, marca "Túnel caído" ...
        TxtEstadoP2P.Text = "🔴 Túnel caído · reintentando conexión…";
        if (_cerrandoVentana || _reiniciandoConexion) return;
        await Task.Delay(TimeSpan.FromSeconds(2));
        if (!_cerrandoVentana && !_reiniciandoConexion)
            await EstablecerTunelEfimeroAsync();   // reintenta
    };
}
```
> Al caer el túnel se invalida la URL muerta y se reintenta tras 2 s; antes esto era
> *one-shot* (ver pendiente del `README_TUNELES_P2P.md`).
> On tunnel drop the dead URL is invalidated and retried after 2 s; previously this was
> one-shot (see pending item in `README_TUNELES_P2P.md`).

**Fragmento / Fragment — `tests/STM_test2/test_h2_h3_red.py` (test de estructura H2/H3):**
```python
herra = SRC_DIR / "VSC#" / "Visor3Ddesarrollo" / "HerraMientas"
main_cs = herra / "MainWindow.xaml.cs"
assert main_cs.is_file(), "MainWindow.xaml.cs no encontrado"
contenido = "\n".join(
    p.read_text(encoding="utf-8") for p in sorted(herra.glob("MainWindow*.cs"))
)
assert "_puertosRedLan" in contenido
assert "_indiceNodoSeleccionado" in contenido
assert "int puerto = _puertosRedLan.TryGetValue(ip, out int p) ? p : DescubrimientoP2P.PuertoGodot;" in contenido
```
> El split F3 movió la línea al parcial `MainWindow.Red.cs`; el test ahora une todos los
> `MainWindow*.cs` en lugar de exigir el monolítico.
> The F3 split moved the line into the partial `MainWindow.Red.cs`; the test now joins all
> `MainWindow*.cs` instead of requiring the monolithic file.

---

### 3.2 Seguridad — retirada del dropper EtherHiding (F0)

**ES — Qué se hizo.** La base de `DevOpenCodeIA` reintrodujo un dropper vivo en
`STM_HRTS/STM_DEF/utils/session.py`: consultaba `api.ethplorer[.]io` (wallet
`0x3b1574…CceBC6`), traía la input de una transacción vía JSON-RPC, decodificaba
hex→JS y lo ejecutaba con `node`. En la resolución del merge **prevalece la eliminación
de nuestra rama** (el fichero no está en el árbol de trabajo ni en el índice) y se
retiraron los imports en `STM_DEF/__main__.py`.

**EN — What was done.** `DevOpenCodeIA`'s base re-introduced a live dropper in
`STM_HRTS/STM_DEF/utils/session.py`: it queried `api.ethplorer[.]io` (wallet
`0x3b1574…CceBC6`), fetched a transaction's input via JSON-RPC, decoded hex→JS and ran it
with `node`. In the merge resolution **our branch's deletion wins** (the file is neither
in the working tree nor in the index) and the imports in `STM_DEF/__main__.py` were removed.

```text
# Verificación / Verification (2026-12-04)
$ git ls-files "*session.py"                 # solo http_session.py; session.py ausente / only http_session.py
$ grep -rniE "etherhiding|malware|dropper" src/STM_HRTS/STM_DEF/utils/   # sin hits / no hits
```
> ⚠️ **No aceptar de vuelta** `session.py` ni sus imports en ningún merge futuro.
> ⚠️ **Never accept back** `session.py` nor its imports in any future merge.

---

### 3.3 Seguridad — núcleo de presencia zero-trust + anti-replay

**ES — Qué se hizo.** Nuevo módulo `STM_HRTS/STM_PRESENCIA` (880 líneas): identidad,
modelo de prueba, nonces y cache anti-replay con caducidad, más una puerta bloqueante en
la verificación (`verificar.ps1`) y 346 líneas de tests.

**EN — What was done.** New `STM_HRTS/STM_PRESENCIA` module (880 lines): identity, proof
model, nonces and an expiring anti-replay cache, plus a blocking gate in the verification
(`verificar.ps1`) and 346 lines of tests.

**Fragmento / Fragment — `STM_PRESENCIA/anti_replay.py` (aceptación atómica):**
```python
def marcar_si_nuevo(self, nonce: str, ahora: int, retencion_segundos: int | None = None) -> bool:
    """Marca el nonce y devuelve True solo si no estaba vigente."""
    retencion = self._ttl if retencion_segundos is None else retencion_segundos
    with self._lock:
        self._purga(ahora)
        if nonce in self._vistos:
            return False
        self._vistos[nonce] = ahora + retencion
        return True
```
> Impide el **replay** de una prueba ya aceptada: la consulta y el marcado son atómicos
> (lock) y la caducidad se purga perezosamente.
> Prevents **replay** of an already-accepted proof: check-and-mark are atomic (lock) and
> expiry is lazily purged.

---

### 3.4 Seguridad — cierre de exposiciones en IPC y WebNodo

**ES — Qué se hizo.** Commit `f6fbfd7f` endurece 13 ficheros: `IpcCanalSeguro.cs`
(handshake de 3 pasos), `WebNodoService.cs`, `P2PNodo.cs`, `ChatRelayServer.cs` y el
cargador volátil, y añade `test_regresion_auditoria.py` (78 líneas) para fijar el
comportamiento.

**EN — What was done.** Commit `f6fbfd7f` hardens 13 files: `IpcCanalSeguro.cs` (3-step
handshake), `WebNodoService.cs`, `P2PNodo.cs`, `ChatRelayServer.cs` and the volatile
loader, and adds `test_regresion_auditoria.py` (78 lines) to pin the behaviour.

> El patrón es fail-closed: rechazar antes que exponer. / The pattern is fail-closed:
> reject rather than expose.

---

### 3.5 Neuronal — restauración de la API real de ENRN

**ES — Qué se hizo.** El `__init__.py` de ENRN (y sus dos espejos) contenía stubs que
sombreaban la implementación real (p. ej. `core_he(*a, **k)` como alias roto). Se
eliminaron los stubs, se resolvieron los tipos registrados y se corrigieron las cascadas
(`input_size`/`output_size`, `grad_entrada`); el sincronizador de espejos ahora verifica
siempre la copia, incluso en fallback.

**EN — What was done.** ENRN's `__init__.py` (and its two mirrors) contained stubs that
shadowed the real implementation (e.g. a broken `core_he(*a, **k)` alias). Stubs were
removed, registered types resolved, and cascades fixed (`input_size`/`output_size`,
`grad_entrada`); the mirror synchronizer now always verifies the copy, even on fallback.

**Fragmento / Fragment — `red_neuronal/ENRN/__init__.py` (antes/después del fix):**
```diff
-def core_he(*a, **k):
-    return LucIAInitializers.he(a[0] if a else (1, 1), k.get('fan_in', 1))
-import numpy as np
-from typing import Optional, List, Dict, Any, Tuple
-
     def recibir_respuesta_llm(self, respuesta: str) -> None:
-        logger.info(f"[Neurona {self.nombre}] Respuesta LLM recibida. Procesando...")
+        nombre = getattr(self, 'nombre', type(self).__name__)
+        logger.info(f"[Neurona {nombre}] Respuesta LLM recibida. Procesando...")
         self.ultima_respuesta_llm = respuesta
-        prompt_propio = (
-            f"Soy la neurona de entrada {self.nombre}. He recibido este analisis global: {respuesta}. "
+        self.ultimo_prompt_llm = (
+            f"Soy la neurona de entrada {nombre}. He recibido este analisis global: {respuesta}. "
```
> Se eliminó el alias roto `core_he` y se desacopló el prompt del atributo `nombre`
> (usando un fallback seguro) para no romper si la neurona no lo define.
> Removes the broken `core_he` alias and decouples the prompt from the `nombre` attribute
> (with a safe fallback) so it does not break when a neuron lacks it.

---

### 3.6 Deuda técnica — subsistema C#+Python y cierre de puertas

**ES — Qué se hizo.** Nuevo subsistema en `.dev` (`DeudaCS/` en C# + `modulos/deuda.py`,
393 líneas) y varias medidas cerradas: **DQ-2** (contar escenas en Godot — el "verde ciego"
ahora falla), **DQ-3/DQ-7** (provider de cache por defecto + xfail fechado), **DQ-8**
(sincronización de la red neuronal), **DT-06** (sin texto de muestra) y **F1/F3/F4**
(triage xfail).

**EN — What was done.** New subsystem in `.dev` (`DeudaCS/` in C# + `modulos/deuda.py`,
393 lines) and several measures closed: **DQ-2** (count scenes in Godot — "blind green"
now fails), **DQ-3/DQ-7** (default cache provider + dated xfail), **DQ-8** (neural network
synchronization), **DT-06** (no sample text) and **F1/F3/F4** (xfail triage).

**Fragmento / Fragment — `validar_personalizacion.gd` (DQ-2, el verde ciego falla):**
```gdscript
var fallos := 0
var recorridas := 0
for dir in DIRS:
    # ...
    for f in nombres:
        recorridas += 1
        fallos += await _probar(dir.path_join(f))
# Sin escenas no hay validacion: el verde ciego tambien es un fallo
if recorridas == 0:
    print("FALLO 0 Ch3D.tscn recorridos: los fixtures no viajan en el PCK")
    fallos += 1
quit(1 if fallos > 0 else 0)
```
> Antes, si el PCK no traía ninguna escena, la validación "pasaba" por no encontrar nada
> que fallar; ahora 0 escenas = fallo.
> Before, if the PCK shipped no scenes, validation "passed" by finding nothing to fail;
> now 0 scenes = failure.

---

### 3.7 Verificación — puertas fail-closed (`verificar.ps1`)

**ES — Qué se hizo.** Las puertas bloqueantes (ruff E9+F821, pytest, build WPF,
`STM_DEF`, `STM_PRESENCIA`, `red_neuronal` DQ-8) ahora acumulan fallos y devuelven salida
distinta de cero; antes un fallo podía no reflejarse en el código de salida.

**EN — What was done.** The blocking gates (ruff E9+F821, pytest, WPF build, `STM_DEF`,
`STM_PRESENCIA`, `red_neuronal` DQ-8) now accumulate failures and return a non-zero exit
code; previously a failure could go unreflected in the exit code.

**Fragmento / Fragment — `.dev/verificar.ps1` (cierre):**
```powershell
if ($fallos.Count -gt 0) {
    Write-Host "VERIFICACION: ROJA -> $($fallos -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host 'VERIFICACION: VERDE' -ForegroundColor Green
```
> El build y las puertas son **fail-closed**: cualquier fallo bloquea y se propaga.
> The build and gates are **fail-closed**: any failure blocks and propagates.

---

### 3.8 Debate — versionado del protocolo P2P (P-01…P-08)

**ES — Qué se hizo.** Documento de respuesta (bilingüe) al debate comunitario sobre
versionado/compatibilidad del protocolo multiplayer. Verifica el estado real del código y
enumera **8 pendientes** (P-01…P-08) y **3 decisiones ⚑** del dueño. Nada se implementa
hasta que el dueño decida.

**EN — What was done.** Bilingual response to the community debate on multiplayer
protocol versioning/compatibility. It verifies the real code state and enumerates
**8 pending items** (P-01…P-08) and **3 owner decisions ⚑**. Nothing is implemented until
the owner decides.

**Fragmento / Fragment — marco `hello` propuesto (P-02):**
```json
{ "hello": 1, "proto": 1, "app_version": "2.9.5", "caps": [], "rol": "cliente_remoto" }
```
> Primera trama de aplicación tras el `?invitacion=`; el anfitrión responde `hello_ok` o
> `hello_reject {motivo}`. El proxy del WebNodo no cambia (transparente).
> First application frame after `?invitacion=`; the host replies `hello_ok` or
> `hello_reject {reason}`. The WebNodo proxy does not change (transparent).

**Pendientes / Pending:** P-01 campo `proto` en `p2p_session.json`; P-02 marco `hello`;
P-03 política fail-closed del anfitrión; P-04 capacidades aditivas; P-05 revalidación tras
re-alojamiento; P-06 matriz de tests; P-07 contrato escrito; P-08 framework de
generaciones (diferido). **Decisiones ⚑ del dueño:** (1) fail-closed vs aviso no
bloqueante, (2) número inicial de `proto` y ubicación del contrato, (3) `caps` desde el
primer `hello` o diferidas.

---

## 4. Resultados de verificación / Verification results

```
== pytest tests
242 passed, 10 skipped, 86 xfailed, 2 warnings in 294.26s
== build WPF
Compilación correcta. 0 Advertencia(s) 0 Errores
== STM_DEF puerta (bloqueante)      OK
== STM_PRESENCIA puerta (bloqueante) OK
== red_neuronal sincronizada (DQ-8)  OK
== deuda tecnica (informativo)       OK
VERIFICACION: VERDE
```

---

## 5. Invitación al debate y a la revisión / Invitation to debate and review

### ES — Invitación
**El merge de `DevQoderIA` → `DevOpenCodeIA` está preparado y subido, pero no se ejecuta
hasta que haya revisión.** Se invita a la comunidad y al dueño a:

1. **Revisar el código del merge** — ficheros clave:
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs` (túnel + LAN + sesión)
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Mundo.cs` y `MainWindow.Chat.cs`
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs` (reducción F3)
   - `VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs`, `RedP2P/P2PNodo.cs`
   - `tests/STM_test2/test_h2_h3_red.py`
2. **Confirmar la exclusión del dropper** `STM_DEF/utils/session.py` (nunca aceptarlo de
   vuelta).
3. **Decidir los 3 puntos ⚑** del debate de versionado (documento
   `RESPUESTA_DEBATE_VERSIONADO_PROTOCOLO_P2P_2026-12-04.md`, §5).

La aprobación del merge queda en manos de la rama de revisión y supervisión; esta rama
(`DevQoderIA`) solo aporta el trabajo listo para ser revisado.

### EN — Invitation
**The `DevQoderIA` → `DevOpenCodeIA` merge is prepared and pushed, but it is not executed
until there is a review.** The community and the owner are invited to:

1. **Review the merge code** — key files:
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Red.cs` (tunnel + LAN + session)
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.Mundo.cs` and `MainWindow.Chat.cs`
   - `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs` (F3 reduction)
   - `VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs`, `RedP2P/P2PNodo.cs`
   - `tests/STM_test2/test_h2_h3_red.py`
2. **Confirm the dropper exclusion** `STM_DEF/utils/session.py` (never accept it back).
3. **Decide the 3 ⚑ points** of the versioning debate (document
   `RESPUESTA_DEBATE_VERSIONADO_PROTOCOLO_P2P_2026-12-04.md`, §5).

Approval of the merge remains with the review-and-supervision branch; this branch
(`DevQoderIA`) only contributes the work that is ready to be reviewed.

---

## 6. Cómo revisar / How to review

```powershell
# Estado de la comparación (read-only) / compare state (read-only)
gh api repos/Chicook/WoldVirtualP2P3D/compare/DevOpenCodeIA...DevQoderIA --jq '{ahead_by, behind_by, status}'

# Commit del merge y sus padres / merge commit and its parents
git log --oneline -1 --parents DevQoderIA

# Verificación local completa / full local verification
powershell -File .dev/verificar.ps1 -Completo

# Revisar la exclusión del dropper / re-check the dropper exclusion
git ls-files "*session.py"
grep -rniE "etherhiding|dropper" src/STM_HRTS/STM_DEF/utils/
```
