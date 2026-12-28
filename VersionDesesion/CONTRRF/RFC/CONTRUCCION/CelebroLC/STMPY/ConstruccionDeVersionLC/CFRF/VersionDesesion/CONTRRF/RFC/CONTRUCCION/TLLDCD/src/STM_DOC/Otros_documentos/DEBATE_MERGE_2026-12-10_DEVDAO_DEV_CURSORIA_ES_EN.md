# Debate de merge — `DevDAO` ← `DevCursorIA` — 10 de diciembre de 2026

# Merge debate — `DevDAO` ← `DevCursorIA` — December 10, 2026

> **Repositorio / Repository:** `Chicook/WoldVirtualP2P3D` (no `Chicook/w`).
>
> **Rama de trabajo / Working branch:** `DevDAO`
>
> **Comparación / Comparison:**
> [DevCursorIA...DevDAO](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevCursorIA...DevDAO)
>
> **Estado / Status:** el merge está **preparado y publicado en `DevDAO`**, sin
> fusionar todavía en `DevCursorIA`. GitHub lo muestra como *Able to merge*:
> `ahead 12 / behind 0`. / The merge is **prepared and published on `DevDAO`**,
> not yet merged into `DevCursorIA`. GitHub reports it as *Able to merge*:
> `ahead 12 / behind 0`.
>
> **Este documento no fusiona nada.** Su función es explicar el trabajo del día,
> documentar cómo se resolvieron los conflictos y abrir el debate de aceptación.
> / **This document does not merge anything.** Its purpose is to explain the
> day's work, document how the conflicts were resolved, and open the acceptance
> debate.

---

## 0. Resumen ejecutivo / Executive summary

**ES.** El 10 de diciembre se consolidó el trabajo de la línea `DevDAO`: se
añadió una capa de persistencia del mundo con journal verificable, snapshots
firmados y restauración con control de integridad; se endureció la presencia P2P
para que falle cerrada sin verificadores reales; se corrigió la carga de la isla
3D; y se reparó la publicación de túneles para que no anuncie un WebNodo que no
responde. Además se eliminó `STM_DEF/utils/session.py`, un dropper que ejecutaba
JavaScript descargado de una transacción de Ethereum. El día termina con tres
integraciones en `DevDAO`: el trabajo propio, la rama por defecto
`WoldVirtualP2P3D` y `DevCursorIA`. El merge con `DevCursorIA` trae 69 commits
ajenos y se resolvió con cinco conflictos. Queda pedir a la comunidad que lo
revise y decida si se acepta.

**EN.** On December 10 the `DevDAO` line was consolidated: a world-persistence
layer with a verifiable journal, signed snapshots and integrity-checked restore
was added; P2P presence was hardened to fail closed without real verifiers; the
3D island loading path was fixed; and tunnel publishing was repaired so it never
announces a WebNode that does not answer. `STM_DEF/utils/session.py`, a dropper
that executed JavaScript downloaded from an Ethereum transaction, was removed.
The day ends with three integrations on `DevDAO`: our own work, the default
branch `WoldVirtualP2P3D`, and `DevCursorIA`. The `DevCursorIA` merge brings 69
foreign commits and was resolved through five conflicts. The community is now
asked to review it and decide whether to accept it.

---

## 1. Qué se hizo hoy / What was done today

**ES.** Tres commits integran el día. La tabla refleja el orden real de la rama
`DevDAO`:

| Hora | Commit | Contenido |
|---|---|---|
| 15:10 | `b6830fbb` | Trabajo del día (cherry-pick de `bccf0368`) |
| 15:43 | `b1660904` | Merge de la rama por defecto `WoldVirtualP2P3D` |
| 15:55 | `67138d43` | Merge de `DevCursorIA` (69 commits) |

**EN.** Three commits make up the day. The table reflects the real order on
`DevDAO`:

| Time | Commit | Content |
|---|---|---|
| 15:10 | `b6830fbb` | The day's work (cherry-pick of `bccf0368`) |
| 15:43 | `b1660904` | Merge of the default branch `WoldVirtualP2P3D` |
| 15:55 | `67138d43` | Merge of `DevCursorIA` (69 commits) |

### 1.1 Procedencia / Provenance

**ES.** El trabajo se había empujado por error a `Chicook/w`. Se recuperó aquí
como `b6830fbb` (trabajo del 10-dic) y `033df98d` (trabajo del 20-nov), ambos
cherry-picks con su SHA original anotado en el mensaje. No se reescribió
historial ni se hizo force-push sobre `DevDAO`.

**EN.** The work had been pushed to `Chicook/w` by mistake. It was recovered
here as `b6830fbb` (Dec 10 work) and `033df98d` (Nov 20 work), both cherry-picks
with the original SHA recorded in the message. No history was rewritten and no
force-push was made to `DevDAO`.

### 1.2 Alcance medido / Measured scope

**ES.** El commit del día toca **29 archivos** (+3 789 / −771). El merge con
`DevCursorIA` aporta a `DevDAO` **61 archivos** (+4 404 / −1 067) y absorbe 69
commits de esa rama.

**EN.** The day's commit touches **29 files** (+3,789 / −771). The `DevCursorIA`
merge contributes **61 files** to `DevDAO` (+4,404 / −1,067) and absorbs 69
commits from that branch.

---

## 2. Persistencia del mundo — `WorldStore`

**ES.** `STM_HRTS/estado/world_store.py` (712 líneas) es el núcleo nuevo. Guarda
assets inmutables direccionados por SHA-256, un journal NDJSON por isla y
metadatos en `manifest.json`. Tres propiedades sostienen el diseño:

1. **Idempotencia:** repetir un delta idéntico devuelve `False`, no duplica.
2. **Secuencia causal:** exige secuencia contigua por `origin_node_id`; un hueco
   lanza `SequenceGapError` en vez de aceptar datos fuera de orden.
3. **Fallo cerrado:** un journal truncado o un asset corrupto detienen la
   escritura antes de publicar estado parcial.

**EN.** `STM_HRTS/estado/world_store.py` (712 lines) is the new core. It stores
SHA-256-addressed immutable assets, one NDJSON journal per island, and metadata
in `manifest.json`. Three properties hold the design:

1. **Idempotency:** repeating an identical delta returns `False`, no duplicate.
2. **Causal sequence:** it requires a contiguous sequence per `origin_node_id`;
   a gap raises `SequenceGapError` instead of accepting out-of-order data.
3. **Fail-closed:** a truncated journal or a corrupt asset stops the write
   before partial state is published.

```python
entries = self._leer_journal(journal)
highest_by_origin: dict[str, int] = {}
for existing in entries:
    ...
    if existing_id == delta_id:
        if self._encode_json(existing) == encoded:
            return False
        raise DeltaConflictError("delta_id ya existe con contenido distinto")

expected = highest_by_origin.get(origin_id, 0) + 1
if sequence > expected:
    raise SequenceGapError(
        f"Falta secuencia para {origin_id}: esperada {expected}, recibida {sequence}"
    )
if sequence < expected:
    raise DeltaConflictError(
        f"Conflicto de secuencia para {origin_id}: siguiente {expected}, recibida {sequence}"
    )
```

**ES.** Los límites están declarados como provisionales y locales, no como
contrato de red: `MAX_PAYLOAD = 1 MiB` por delta y `MAX_SNAPSHOT_BYTES = 16 GiB`
de expansión ZIP. El manifiesto no se reconstruye solo: exige
`reconstruir_manifest(confirmar=True)` tras auditar los datos.

**EN.** Limits are declared provisional and local, not as a network contract:
`MAX_PAYLOAD = 1 MiB` per delta and `MAX_SNAPSHOT_BYTES = 16 GiB` of ZIP
expansion. The manifest is never silently rebuilt: it requires
`reconstruir_manifest(confirmar=True)` after auditing the data.

```python
def reconstruir_manifest(self, *, confirmar: bool = False) -> dict[str, Any]:
    """Reconstruye metadatos desde journals/assets verificados tras confirmación explícita."""
    if not confirmar:
        raise ManifestError("La reconstrucción requiere confirmar=True después de auditar los datos")
    with self._lock:
        actual = self._escanear_estado()
        return self._guardar_manifest(estado=actual, permitir_manifest_invalido=True)
```

**ES.** Los snapshots son ZIP verificables creados fuera del almacén; restaurar
nunca sobrescribe un destino existente y no publica el directorio si algo falla
a mitad. El módulo **no autentica pares ni decide permisos**: eso se delega
explícitamente a la capa siguiente.

**EN.** Snapshots are verifiable ZIPs created outside the store; restoring never
overwrites an existing destination and does not publish the directory if
anything fails midway. The module **does not authenticate peers or decide
permissions**: that is explicitly delegated to the next layer.

---

## 3. Seguridad — PoP, ACL y firmas ECDSA

**ES.** `world_security.py` define el contrato de presencia y la puerta de
escritura. `ProofOfPresence` es un `dataclass` inmutable con sujeto, audiencia,
caducidad, nonce y prueba opaca. La verificación real se **inyecta**: el módulo
no convierte el HMAC interno de LucIA ni los tokens C# en PoP interoperable.

**EN.** `world_security.py` defines the presence contract and the write gate.
`ProofOfPresence` is an immutable `dataclass` with subject, audience, expiry,
nonce and opaque proof. Real verification is **injected**: the module does not
turn LucIA's internal HMAC or C# tokens into interoperable PoP.

```python
@dataclass(frozen=True)
class ProofOfPresence:
    subject: str
    audience: str
    expires_at: datetime
    nonce: str
    proof: bytes

class ProofVerifier(Protocol):
    def verify(self, proof: ProofOfPresence, *, now: datetime) -> bool: ...

class AclAuthorizer(Protocol):
    def authorize(self, subject: str, action: str, resource: str) -> bool: ...
```

**ES.** `WorldStoreGuard` es la única puerta hacia el almacén y deniega por
defecto: sin PoP bien formado, con audiencia correcta, nonce válido, sin caducar,
sin replay y con ACL favorable, no hay escritura.

**EN.** `WorldStoreGuard` is the only gate into the store and denies by default:
without a well-formed PoP, correct audience, valid nonce, unexpired, non-replayed,
and a favorable ACL, there is no write.

```python
def _authorize(self, proof: ProofOfPresence | None, action: str, resource: str) -> None:
    now = datetime.now(timezone.utc)
    if (not isinstance(proof, ProofOfPresence) or self._proof_verifier is None or self._acl is None
            or not isinstance(proof.subject, str) or not proof.subject.strip()
            or proof.audience != self._audience or not nonce_is_valid(proof.nonce)
            or not isinstance(proof.proof, bytes) or not proof.proof
            or not isinstance(proof.expires_at, datetime) or proof.expires_at.tzinfo is None
            or proof.expires_at <= now):
        raise AuthorizationDenied("PoP ausente, mal formado, expirado o con audiencia incorrecta")
    try:
        if self._proof_verifier.verify(proof, now=now) is not True:
            raise AuthorizationDenied("ProofOfPresence inválido")
        if not self._replay_cache.consume(proof.subject, proof.nonce, proof.expires_at, now=now):
            raise AuthorizationDenied("Nonce PoP repetido o cache anti-replay saturada")
        if self._acl.authorize(proof.subject, action, resource) is not True:
            raise AuthorizationDenied("ACL denegó la operación")
```

**ES.** Los artefactos se firman con ECDSA P-256/SHA-256. El sobre es explícito
y verificable campo a campo; `trusted_keys` es obligatorio y la clave firmante
debe pertenecer al conjunto confiable.

**EN.** Artifacts are signed with ECDSA P-256/SHA-256. The envelope is explicit
and field-by-field verifiable; `trusted_keys` is mandatory and the signing key
must belong to the trusted set.

```python
def _firmar_digest(self, purpose: str, digest: str) -> dict[str, Any]:
    signed = {"format": _SIGNATURE_FORMAT, "schema_version": _SIGNATURE_SCHEMA,
              "algorithm": _ALGORITHM, "purpose": purpose, "key_id": self.key_id,
              "payload_sha256": digest}
    signature = self._private_key.sign(_canonical_json(signed), ec.ECDSA(hashes.SHA256()))
    return {**signed, "signature": base64.b64encode(signature).decode("ascii")}
```

**ES.** La canonicalización JSON usa `sort_keys`, separadores compactos,
`allow_nan=False` y límite de 1 MiB: dos implementaciones que serialicen distinto
no podrán verificar la misma firma, y eso es intencionado.

**EN.** JSON canonicalization uses `sort_keys`, compact separators,
`allow_nan=False` and a 1 MiB limit: two implementations that serialize
differently will not verify the same signature, and that is intentional.

---

## 4. Ciclo de vida — leases y snapshots

**ES.** `lifecycle.py` gestiona leases de presencia deduplicados por sujeto y
programa snapshots horarios y finales. Reglas duras: TTL máximo de 120 s,
intervalo de backup de exactamente 3600 s y un único snapshot final cuando el
último usuario se va. El estado del último backup se persiste para que reiniciar
el proceso no dispare un backup inmediato.

**EN.** `lifecycle.py` manages presence leases deduplicated per subject and
schedules hourly and final snapshots. Hard rules: max TTL 120 s, backup interval
of exactly 3600 s, and a single final snapshot when the last user leaves. The
last backup timestamp is persisted so restarting the process does not trigger an
immediate backup.

```python
def tick(self) -> None:
    """Expira leases y ejecuta como máximo un backup horario debido."""
    now = self._now()
    with self._lock:
        self._expire_leases(now)
        if self._pending_final_id is not None and not self._final_snapshot_done:
            self._finalize_cycle()
        if self._active_subjects(now) and now >= self._next_hourly_due:
            snapshot_id = f"hourly-{int(now // self._backup_interval_s):012d}"
            self._crear_snapshot("hourly", snapshot_id)
            self._last_hourly_snapshot_at = now
            self._persist_state()
            self._next_hourly_due = now + self._backup_interval_s
        elif not self._active_subjects(now):
            # El tiempo ocioso no genera ráfagas de snapshots al siguiente ingreso.
            self._next_hourly_due = now + self._backup_interval_s
```

**ES.** El scheduler se detiene sin dejar hilos vivos y expone
`last_scheduler_error` para que un fallo no quede silencioso. Los leases son
locales al proceso: coordinación distribuida y *fencing* quedan fuera de fase.

**EN.** The scheduler stops without leaving live threads and exposes
`last_scheduler_error` so a failure never stays silent. Leases are process-local:
distributed coordination and fencing are out of scope for this phase.

---

## 5. Fachada de LucIA — cerrada por defecto

**ES.** `lucia_world_facade.py` es la API que LucIA usa para escribir o
restaurar. Su constructor exige audiencia, verificador PoP, ACL, firmante y
conjunto de claves confiables; si falta algo, no hay objeto. Cada escritura
verifica el manifiesto firmado previo, escribe y vuelve a firmar. Si un snapshot
falla a mitad, se elimina lo creado para no dejar un artefacto aparentemente
válido.

**EN.** `lucia_world_facade.py` is the API LucIA uses to write or restore. Its
constructor requires audience, PoP verifier, ACL, signer and a trusted key set;
if anything is missing, there is no object. Every write verifies the previous
signed manifest, writes, and signs again. If a snapshot fails midway, whatever
was created is removed so no apparently valid artifact is left behind.

```python
def crear_snapshot(self, proof: ProofOfPresence, destino: Path | str) -> str:
    self._verificar_estado_firmado_si_existe()
    path = Path(destino).expanduser().resolve()
    digest = self._guard.crear_snapshot(proof, path)
    try:
        self._firmar_manifest_actual()
        envelope = self._signer.firmar_snapshot(path)
        self._guardar_json_atomico(self._signature_path(path), envelope)
        ArtifactSigner.verificar_snapshot(path, self._leer_json(self._signature_path(path)), self._trusted_keys)
    except Exception:
        # El archivo lo creó esta llamada y todavía no se entrega como snapshot válido.
        path.unlink(missing_ok=True)
        self._signature_path(path).unlink(missing_ok=True)
        raise
    return digest
```

**ES.** No hay *fallback* de desarrollo. Sin claves reales, la fachada no se
construye y el `WorldStore` queda deshabilitado para LucIA.

**EN.** There is no development fallback. Without real keys the facade cannot be
constructed and the `WorldStore` stays disabled for LucIA.

---

## 6. Presencia en `mainLCSTM.py`

**ES.** `Comunidad` era una presencia "optimista": guardaba firmas sin
verificarlas. Ahora recibe `presence_verifier`, `presence_authorizer` y
`presence_audience`; si no están, **deniega**. La validación comprueba tipos,
timestamps finitos, TTL de 30 s entre `ts` y `expires_at`, nonce hexadecimal de
128–512 bits y audiencia exacta. Después llama al verificador y a la ACL para
emisor y testigo antes de tocar el ledger.

**EN.** `Comunidad` used to be "optimistic" presence: it stored signatures
without verifying them. It now receives `presence_verifier`, `presence_authorizer`
and `presence_audience`; if they are missing it **denies**. Validation checks
types, finite timestamps, a 30 s TTL between `ts` and `expires_at`, a 128–512-bit
hex nonce and exact audience. It then calls the verifier and the ACL for issuer
and witness before touching the ledger.

```python
if (self._presence_verifier is None or self._presence_authorizer is None
        or not self._presence_audience):
    return {"ok": False, "motivo": "PoP/ACL no configurados; denegación fail-closed"}
...
try:
    if self._presence_verifier(prueba) is not True:
        return {"ok": False, "motivo": "firma PoP ausente o inválida"}
    recurso = f"chunk:{chunk}"
    if (self._presence_authorizer(issuer, "presence.issuer.attest", recurso) is not True
            or self._presence_authorizer(witness, "presence.witness.attest", recurso) is not True):
        return {"ok": False, "motivo": "ACL denegó la atestación de presencia"}
except Exception:
    return {"ok": False, "motivo": "fallo del verificador/ACL; denegación fail-closed"}
```

**ES.** Además, `SistemaGeneral` gana puntos de entrada únicos para el mundo
(`aplicar_delta_mundo`, `guardar_asset_mundo`, `crear_snapshot_mundo`,
`restaurar_snapshot_mundo`) que lanzan `RuntimeError` si no hay fachada. La
documentación del módulo deja de afirmar que la ruta Python equivale a
`ProofOfPresence` de C#: no hay verificador C#–Python conectado todavía.

**EN.** In addition, `SistemaGeneral` gains single entry points for the world
(`aplicar_delta_mundo`, `guardar_asset_mundo`, `crear_snapshot_mundo`,
`restaurar_snapshot_mundo`) that raise `RuntimeError` when there is no facade.
The module documentation no longer claims the Python path equals C#
`ProofOfPresence`: there is still no C#–Python verifier connected.

---

## 7. Túneles y visor (C#) — no anunciar lo que no responde

**ES.** Tres cambios C# con el mismo objetivo: que el visor no publique una URL
pública si el WebNodo local no está sirviendo el portal.

1. `WebNodoService.ComprobarSaludAsync()` hace una petición HTTP real a
   `127.0.0.1:{ActivePort}` y exige que el HTML contenga `Portal WebNodo`.
   `IsRunning` solo miraba el listener local.
2. `MainWindow.EstablecerTunelEfimeroAsync()` reintenta 8 veces cada 250 ms y,
   si no hay salud, lanza y cancela la publicación.
3. `P2PTunnelManager` acepta `slot` y `sondaServicio`; `TunnelProcessRegistry`
   olvida un PID solo si coincide con el esperado, para no matar el proceso de
   un túnel ajeno.

**EN.** Three C# changes with one goal: the viewer must not publish a public URL
if the local WebNode is not serving the portal.

1. `WebNodoService.ComprobarSaludAsync()` performs a real HTTP request to
   `127.0.0.1:{ActivePort}` and requires the HTML to contain `Portal WebNodo`.
   `IsRunning` only checked the local listener.
2. `MainWindow.EstablecerTunelEfimeroAsync()` retries 8 times every 250 ms and,
   if there is no health, throws and cancels publishing.
3. `P2PTunnelManager` accepts `slot` and `sondaServicio`; `TunnelProcessRegistry`
   forgets a PID only if it matches the expected one, so it never kills another
   tunnel's process.

```csharp
App.WebNodo.PublicTunnelUrl = null;
bool webNodoSaludable = false;
for (int intento = 0; intento < 8; intento++)
{
    if (await App.WebNodo.ComprobarSaludAsync())
    {
        webNodoSaludable = true;
        break;
    }
    await Task.Delay(250);
}

if (!webNodoSaludable)
{
    throw new InvalidOperationException(
        $"WebNodo no respondió con el portal esperado en el puerto {App.WebNodo.ActivePort}; se cancela la publicación para no anunciar un túnel sin servicio.");
}
```

```csharp
public P2PTunnelManager(
    int puertoLocal = 7890,
    string slot = "p2p",
    Func<CancellationToken, Task<bool>>? sondaServicio = null)
{
    if (puertoLocal is < 1 or > 65535)
        throw new ArgumentOutOfRangeException(nameof(puertoLocal));
    if (string.IsNullOrWhiteSpace(slot) || !Regex.IsMatch(slot, "^[A-Za-z0-9_-]{1,48}$"))
        throw new ArgumentException("El slot solo puede contener letras, números, guion y guion bajo.", nameof(slot));

    PuertoLocal = puertoLocal;
    _slot = slot;
    _sondaServicio = sondaServicio ?? (ct => ComprobarP2PNodoAsync(puertoLocal, ct));
}
```

**ES.** `LucIAValidacionManager` pasa ahora el puerto real del WebNodo
(`Visor3D.App.WebNodo.ActivePort`) y una sonda de servicio, en lugar de asumir el
8545 de la API blockchain. El túnel de la DAO mantiene su puerto 8766 con
`slot: "dao-p2p"`.

**EN.** `LucIAValidacionManager` now passes the WebNode's real port
(`Visor3D.App.WebNodo.ActivePort`) and a service probe, instead of assuming the
blockchain API's 8545. The DAO tunnel keeps its 8766 port with
`slot: "dao-p2p"`.

---

## 8. Isla 3D — `ChunkManager.gd`

**ES.** El fallo: cada isla se creaba con `original_island.duplicate()`, y la
plantilla original se oculta en `_ready()`. La copia heredaba estado oculto y
capas de colisión desactivadas. Ahora se instancia la escena GLTF limpia, se
conserva el transform de la plantilla y, si falla, se libera el índice y se
registra el error.

**EN.** The bug: each island was created with `original_island.duplicate()`, and
the original template is hidden in `_ready()`. The copy inherited hidden state
and disabled collision layers. It now instantiates the clean GLTF scene, keeps
the template transform and, on failure, releases the index and logs the error.

```gdscript
const ISLAND_TERRAIN: PackedScene = preload("res://gltfimport/terrenoblok/ISLA3DCHUNK.gltf")
...
# Instanciar el GLTF original evita heredar el estado oculto y las capas
# de colisión desactivadas de la plantilla que se oculta en _ready().
new_island = ISLAND_TERRAIN.instantiate()
if new_island == null:
    spawned_indices.erase(index)
    push_error("No se pudo instanciar el terreno GLTF de la isla %d" % index)
    return
new_island.name = "IslaJugador_%d" % index
new_island.transform = original_island.transform
```

**ES.** El flujo DAO → portal → isla no se tocó. La verificación fue headless:
el log mostró `Generando isla 0` e `Isla 0 preparada`. **No** se confirmó
visualmente el cruce del portal ni la isla en ventana.

**EN.** The DAO → portal → island flow was not touched. Verification was
headless: the log showed `Generando isla 0` and `Isla 0 preparada`. The portal
crossing and the island in a window were **not** visually confirmed.

---

## 9. Entorno y CI — `.dev`

**ES.** `sincronizar_github_workflows` ya no decide por `mtime` ni borra
`.github` a ciegas. Compara por SHA-256, reporta divergencias, conserva archivos
ajenos y solo retira `.yml` idénticos. El cambio importa porque un `mtime` no es
evidencia de contenido y una limpieza agresiva podía borrar workflows que GitHub
debe descubrir.

**EN.** `sincronizar_github_workflows` no longer decides by `mtime` or wipes
`.github` blindly. It compares by SHA-256, reports divergences, preserves foreign
files and only removes identical `.yml` files. The change matters because mtime
is not content evidence and an aggressive cleanup could delete workflows GitHub
must discover.

```python
hash_raiz = hashlib.sha256(ruta_raiz.read_bytes()).digest()
hash_dev = hashlib.sha256(destino_dev.read_bytes()).digest()
if hash_raiz != hash_dev:
    resultado["divergencias"].append(ruta_raiz.name)
    resultado["errores"].append(
        f"Workflow divergente entre raíz y .dev: {ruta_raiz.name}; resolver manualmente, no se sobrescribe"
    )
```

---

## 10. Eliminación del dropper `session.py`

**ES.** Se eliminó `STM_HRTS/STM_DEF/utils/session.py`. El archivo descargaba
una transacción de Ethereum desde `api.ethplorer[.]io`, decodificaba su `input` y
lo ejecutaba con `node` en un temporal. Es una cadena de ejecución remota de
código sin verificación. La prueba `test_stm_def.py` de `DevCursorIA` conserva
un patrón del dropper como muestra de detección: no lo ejecuta.

**EN.** `STM_HRTS/STM_DEF/utils/session.py` was removed. The file downloaded an
Ethereum transaction from `api.ethplorer[.]io`, decoded its `input` and executed it
with `node` in a temporary file. That is an unverified remote-code-execution
chain. `DevCursorIA`'s `test_stm_def.py` keeps a dropper pattern as a detection
sample: it does not execute it.

**ES.** Consecuencia conocida: `STM_DEF/__main__.py` conserva
`import utils.session`, que ya no existe. Queda señalado como deuda, no se tocó
para no ampliar el alcance del merge.

**EN.** Known consequence: `STM_DEF/__main__.py` still has
`import utils.session`, which no longer exists. It is flagged as debt and was
not touched to keep the merge scope bounded.

---

## 11. El merge `DevCursorIA` — conflictos y resoluciones

**ES.** El merge partía de `e0699bc3` (`DevCursorIA`, 69 commits) y `b1660904`
(`DevDAO`). GitHub no podía fusionarlo automáticamente: cinco conflictos. Se
resolvieron así:

**EN.** The merge started from `e0699bc3` (`DevCursorIA`, 69 commits) and
`b1660904` (`DevDAO`). GitHub could not merge it automatically: five conflicts.
They were resolved as follows:

| Archivo / File | Decisión / Decision | Motivo / Rationale |
|---|---|---|
| `STM_DEF/utils/session.py` | Eliminado / Deleted | Dropper RCE; `DevDAO` ya lo había quitado |
| `STM_DEF/utils/…/test_stm_def.py` | Versión de `DevCursorIA` | Mejorada a 48 líneas; el borrado de `DevDAO` era limpieza |
| `RedP2P/LucIAValidacionManager.cs` | Versión limpia de `DevDAO` + UTF-8 | La copia de `DevCursorIA` tenía `using` y `try/catch` duplicados y mojibake; además estaba en UTF-16 |
| `RedP2P/P2PTunnelManager.cs` | Fusión real | `ConfigRed.PuertoApiP2P` + `slot`/`sondaServicio` + `pidProceso` + `VisorLog` |
| `RedP2P/TunnelProcessRegistry.cs` | Fusión real | `VisorLog.FalloMudo` + `Olvidar(slot, pidEsperado.Value)` |

```csharp
// Conflicto del constructor: ambas ramas cambiaron la firma.
// Resultado: el valor por defecto de DevCursorIA y los parámetros de DevDAO.
public P2PTunnelManager(
    int puertoLocal = ConfigRed.PuertoApiP2P,
    string slot = "p2p",
    Func<CancellationToken, Task<bool>>? sondaServicio = null)
```

```csharp
// Conflicto de secuencia/olvido: se conserva el seguimiento de PID de DevDAO
// y el registro de fallos de DevCursorIA.
int? pidProceso = null;
try { if (proc != null) pidProceso = proc.Id; } catch { }
try { cts?.Cancel(); } catch (Exception exFallo) { VisorLog.FalloMudo(exFallo); }
...
if (pidProceso.HasValue)
    TunnelProcessRegistry.Olvidar(_slot, pidProceso.Value);
```

**ES.** El conflicto de `LucIAValidacionManager.cs` era de codificación además de
contenido: la versión de `DevDAO` se había guardado en UTF-16 y la de
`DevCursorIA` llegó con caracteres doblemente codificados (`Ã³` por `ó`). Se
normalizó a UTF-8 y se quedó la versión funcional, que incluye la sonda del
WebNodo. Las ediciones de `VisorLog` de `DevCursorIA` en ese archivo eran
duplicadas y no compilables en su forma original; se descartaron y se señalan
aquí para revisión.

**EN.** The `LucIAValidacionManager.cs` conflict was about encoding as well as
content: the `DevDAO` version had been saved as UTF-16 and the `DevCursorIA` one
arrived double-encoded (`Ã³` instead of `ó`). It was normalized to UTF-8 and the
functional version was kept, including the WebNode probe. `DevCursorIA`'s
`VisorLog` edits in that file were duplicated and not compilable in their
original form; they were dropped and are flagged here for review.

**ES.** El merge se publicó como `67138d43` con dos padres
(`b1660904`, `e0699bc3`). GitHub lo muestra ahora *Able to merge*. **No** se ha
fusionado en `DevCursorIA`; esa decisión es de la comunidad.

**EN.** The merge was published as `67138d43` with two parents
(`b1660904`, `e0699bc3`). GitHub now reports it *Able to merge*. It has **not**
been merged into `DevCursorIA`; that decision belongs to the community.

---

## 12. Verificación y evidencia / Verification and evidence

**ES.** Lo comprobado:

- `.dev/modulos/entorno.py`, `world_store.py`, `world_security.py`,
  `lifecycle.py`, `lucia_world_facade.py` y `mainLCSTM.py` pasan `py_compile`.
- El índice del merge resuelto no contiene marcadores de conflicto y conserva
  las cinco decisiones de la tabla anterior.
- Según el informe del día: `git diff --check` sin errores antes del commit, y el
  PCK de vista previa arrancó la escena de recepción con `Generando isla 0` e
  `Isla 0 preparada` en modo headless.

**EN.** What was checked:

- `.dev/modulos/entorno.py`, `world_store.py`, `world_security.py`,
  `lifecycle.py`, `lucia_world_facade.py` and `mainLCSTM.py` pass `py_compile`.
- The resolved merge index has no conflict markers and keeps the five decisions
  from the table above.
- `git diff --check` clean before the day's commit (per the day's report).
- The preview PCK started the reception scene with `Generando isla 0` and
  `Isla 0 preparada` in headless mode (per the day's report).

**ES.** Lo que **no** se verificó, y debe decirse antes de votar:

- Las 46 pruebas Python nuevas (`world_store` 18, `lifecycle` 7, `security` 6,
  `facade` 5, `presence` 6, `github_sync` 4) **no se ejecutaron aquí**: el
  entorno no tiene `pytest`.
- No se compiló el visor C# ni se corrieron sus pruebas.
- No se ejecutó ningún workflow de CI en GitHub.
- No se probó el túnel real entre dos máquinas ni el relay WebSocket.
- No se confirmó visualmente el cruce del portal en ventana.

**EN.** What was **not** verified, and must be stated before voting:

- The 46 new Python tests (`world_store` 18, `lifecycle` 7, `security` 6,
  `facade` 5, `presence` 6, `github_sync` 4) were **not executed here**: the
  environment has no `pytest`.
- The C# viewer was not built and its tests were not run.
- No GitHub CI workflow was executed.
- The real two-machine tunnel and the WebSocket relay were not tested.
- The portal crossing in a window was not visually confirmed.

---

## 13. Riesgos y preguntas abiertas / Risks and open questions

**ES.** Para el debate, no como bloqueo:

1. **`MAX_PAYLOAD = 1 MiB`** es un guard local. ¿Se ratifica como límite de
   transporte o se fija otro en el protocolo?
2. **Un solo escritor por raíz.** ¿Cómo se pasa a multiwriter con
   *fencing*/epoch sin romper el journal actual?
3. **`InMemoryReplayCache` y leases locales.** ¿Qué almacén compartido se exige
   antes de producción multi-nodo?
4. **Canonicalización C#–Python del claim PoP.** ¿Quién define el formato
   `WVP1` definitivo y cómo se prueba entre lenguajes?
5. **`trusted_keys`.** Falta política de rotación y revocación.
6. **Retención de snapshots.** Hoy hay horario + final, sin política de purga.
7. **`session.py`.** ¿Se acepta el borrado como corrección de seguridad? ¿Alguien
   consumía el módulo?
8. **`LucIAValidacionManager.cs`.** ¿Se acepta descartar las ediciones
   duplicadas de `VisorLog` de `DevCursorIA`?
9. **Alcance del merge.** Trae 69 commits y ~7 438 archivos de `DevCursorIA`.
   ¿Se acepta la línea completa o se prefiere un merge más estrecho?
10. **`Index.html` vs `index.html`.** La colisión de mayúsculas en Windows sigue
    abierta y ensucia el estado de git.

**EN.** For debate, not as blockers:

1. **`MAX_PAYLOAD = 1 MiB`** is a local guard. Is it ratified as the transport
   limit, or is another value fixed in the protocol?
2. **Single writer per root.** How do we move to multiwriter with fencing/epoch
   without breaking the current journal?
3. **`InMemoryReplayCache` and local leases.** Which shared store is required
   before multi-node production?
4. **C#–Python PoP claim canonicalization.** Who defines the final `WVP1`
   format, and how is it tested across languages?
5. **`trusted_keys`.** Rotation and revocation policy is missing.
6. **Snapshot retention.** Hourly + final today, no purge policy.
7. **`session.py`.** Is the deletion accepted as a security fix? Did anyone
   consume the module?
8. **`LucIAValidacionManager.cs`.** Is dropping `DevCursorIA`'s duplicated
   `VisorLog` edits accepted?
9. **Merge scope.** It brings 69 commits and ~7,438 files from `DevCursorIA`.
   Accept the whole line, or prefer a narrower merge?
10. **`Index.html` vs `index.html`.** The Windows case collision is still open
    and keeps git dirty.

---

## 14. Invitación al debate / Invitation to debate

**ES.** Se abre un periodo de revisión para aceptar o rechazar este merge. La
propuesta es revisar el código, reproducir las pruebas y dejar una postura
argumentada en la comparación de GitHub.

**EN.** A review window is opened to accept or reject this merge. The proposal is
to review the code, reproduce the tests and leave a reasoned position on the
GitHub comparison.

**ES.** Cómo participar:

1. Lee este documento y el diff completo:
   [DevCursorIA...DevDAO](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevCursorIA...DevDAO).
2. Ejecuta lo que puedas reproducir (pytest, build C#, PCK) y adjunta versión de
   SDK, comando y resultado.
3. Comenta en la comparación o abre un issue con la etiqueta `debate`
   indicando: **acepto**, **acepto con condiciones** o **rechazo**, y por qué.
4. Si propones cambios, enlaza la línea y el commit; no hace falta reescribir el
   merge para opinar.

**EN.** How to participate:

1. Read this document and the full diff:
   [DevCursorIA...DevDAO](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevCursorIA...DevDAO).
2. Run what you can reproduce (pytest, C# build, PCK) and attach SDK version,
   command and result.
3. Comment on the comparison or open an issue tagged `debate` stating:
   **accept**, **accept with conditions** or **reject**, and why.
4. If you propose changes, link the line and the commit; you do not need to
   rewrite the merge to have a say.

### Criterios de aceptación propuestos / Proposed acceptance criteria

**ES.**

- [ ] Las 46 pruebas Python nuevas pasan en un entorno con `pytest`.
- [ ] El visor C# compila y sus pruebas pasan.
- [ ] Al menos un workflow de CI se ejecuta en verde en GitHub.
- [ ] El túnel real funciona entre dos equipos y el WebSocket atraviesa el relay.
- [ ] Hay decisión explícita sobre `session.py` y sobre `LucIAValidacionManager.cs`.
- [ ] No quedan marcadores de conflicto ni archivos de diagnóstico en el árbol.

**EN.**

- [ ] The 46 new Python tests pass in an environment with `pytest`.
- [ ] The C# viewer builds and its tests pass.
- [ ] At least one CI workflow runs green on GitHub.
- [ ] The real tunnel works between two machines and the WebSocket crosses the relay.
- [ ] There is an explicit decision on `session.py` and on `LucIAValidacionManager.cs`.
- [ ] No conflict markers or diagnostic artifacts remain in the tree.

**ES.** Si no hay objeciones argumentadas en el periodo de revisión, el merge se
considerará aceptado y se fusionará en `DevCursorIA` con el commit ya preparado.
La decisión final y la fecha se anunciarán en la comparación.

**EN.** If there are no reasoned objections within the review window, the merge
will be considered accepted and merged into `DevCursorIA` with the prepared
commit. The final decision and date will be announced on the comparison.

---

## 15. Anexo — comandos reproducibles / Annex — reproducible commands

```bash
# Ver el trabajo del día
git show --stat b6830fbb

# Comparar las dos ramas del merge
git diff --stat e0699bc3 67138d43

# Reproducir las pruebas Python nuevas (requiere pytest)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev
python -m pytest tests/test_world_store.py tests/test_world_lifecycle.py \
                 tests/test_world_security.py tests/test_lucia_world_facade.py \
                 tests/test_presence_entrypoint.py tests/test_github_sync.py -q

# Comprobar que no quedan marcadores de conflicto
git grep -nE '^(<<<<<<< |>>>>>>> )' HEAD -- '*.cs' '*.py'
```

---

**Autor / Author:** Juan Angel Lopez Diaz
**Fecha / Date:** 2026-12-10
**Rama / Branch:** `DevDAO`
**Commit de referencia / Reference commit:** `67138d43`
