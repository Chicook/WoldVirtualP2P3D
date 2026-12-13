# Plan de desarrollo — 2026-12-11

**Rama que lo custodia:** `DevDeepSeekHarnessIA`
**Ramas implicadas:** `DevDAO` (trabajo del 10-dic), `DevCursorIA` (destino del merge), `DevTraeIA`/`DevDevinIA` (código de replicación revisado)
**Estado:** propuesta de trabajo para mañana. No fusiona nada ni adelanta cambios de producto.

> **English summary.** This plan turns the two *Request changes* reviews, issue #208
> (H1–H6 / D1–D5), discussion #209 and the debt already tracked on this branch
> (#183) into one day of work. Priority: unblock the merge review, not add
> product. Six blocks cover CI diagnosis, presence/IPC security, replication and
> proxy limits, split-brain design, CI enforcement and three-peer evidence.
> Nothing is merged into `DevCursorIA`; this branch only receives this document
> as a commit.

---

## 0. Lectura en 60 segundos

1. **El bloqueo real no es el merge: es el CI.** Las cuatro ejecuciones registradas
   (`2` en `DevCursorIA` el 9-dic, `2` en `DevDAO` el 10-dic) terminan en
   `failure` y la última devuelve **0 jobs**: el workflow no llega a crear
   trabajos. Sin un run verde no hay aprobación posible.
2. **Hay un import roto desde ayer:** `STM_DEF/__main__.py` importa
   `utils.session`, borrado por el commit `b6830fbb`. Es P0 y se arregla en 10
   minutos.
3. **La revisión de presencia/IPC es accionable en `DevDAO`:** `PresenceLedger`
   verifica firmas con claves que vienen en la propia prueba y `IpcCanalSeguro`
   usa *check-then-store* para el nonce. Ambas cosas tienen archivo y línea.
4. **La revisión de replicación/proxy no es de esta línea:** `ReplicadorEstadoMundo`
   y `ProxyControlP2PAsync` viven en `DevTraeIA`/`DevDevinIA`, no en `DevDAO`. Se
   corrigen allí y se enlazan aquí como bloqueo cruzado.
5. **`DevDeepSeekHarnessIA` está sana de seguridad pero dormida:** no tiene
   workflows en la raíz (CI inactiva por diseño), va 66 commits por detrás de
   `DevDAO`, no tiene PCK y su deuda viva está en el issue #183.
6. **Mañana no se publica ni se reexporta nada.** El objetivo es dejar el PR en
   condiciones de ser revisado: CI con jobs, seguridad de presencia/IPC cerrada,
   límites de replicación/proxy fijados y evidencia de migración.

---

## 1. Estado medido

| Dato | Valor |
|---|---|
| `DevDAO` | `67138d43` — *Merge remote-tracking branch 'origin/DevCursorIA' into DevDAO* — 2026-12-10 15:55 |
| `DevCursorIA` | `e0699bc3` — 2026-12-09 14:30 |
| `DevDeepSeekHarnessIA` | `ef014e6d` — 2026-12-02 15:13 |
| Rama por defecto | `WoldVirtualP2P3D` — `a1f730e1` — 2026-11-28 |
| Divergencia `DevDeepSeekHarnessIA` vs `DevDAO` | 66 delante / 66 detrás (base `26ebbfd`) |
| Divergencia vs rama por defecto | 66 delante / 67 detrás |
| Ficheros versionados en `DevDeepSeekHarnessIA` | 3 736 |
| Pruebas en `DevDeepSeekHarnessIA` | 29 ficheros `test_*.py`, 291 `def test_` |
| CI en GitHub | 4 runs, 4 `failure`, último con `0` jobs |
| Pruebas nuevas del 10-dic | 46, sin ejecutar (no hay `pytest` en el entorno local) |
| Deuda registrada | #208 (H1–H6, D1–D5), #205, #183 |

Documentos que alimentan este plan:

- Dos revisiones *Request changes* (presencia/IPC y replicación/proxy).
- `STM_DOC/Otros_documentos/DEBATE_MERGE_2026-12-10_DEVDAO_DEV_CURSORIA_ES_EN.md`.
- `STM_DOC/Otros_documentos/INFORME_AVANCES_PENDIENTES_DEVDAO_2026-12-10.md`.
- `STM_DOC/Desarrollo/PLAN_DEUDA_2026-12-09.md` (#205).
- `STM_DOC/Desarrollo/CHARTER_DEVDeepSeekHarnessIA_2026-12-02.md` e issue #183.
- Discusión [#209](https://github.com/Chicook/WoldVirtualP2P3D/discussions/209) e issue [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).

---

## 2. Análisis de `DevDeepSeekHarnessIA`

**Qué es.** La pista cognitiva y de calidad del proyecto (charter del 2-dic):
LucIA, IPFS, suite, cobertura, `STM_DEF` y documentación de deuda. No es rama de
release y no debe recibir merges sin PR y suite verde.

**Qué está bien.**

- `session.py` **no existe** en su árbol y hay un guard:
  `tests/STM_test3/test_session_loader_retirado.py`.
- Tiene `VERSION.json` y 291 pruebas declaradas; el charter fija reglas útiles
  (una evidencia por cambio, sin `xfail` nuevo sin issue, sin binarios > 5 MB).
- Su deuda está escrita y priorizada en #183, no dispersa.

**Qué la bloquea.**

- **CI inactiva por diseño:** los workflows viven en `.dev/.github/workflows` y la
  raíz no tiene `.github`; GitHub no los descubre.
- **66 commits por detrás** de `DevDAO`: no puede ser la rama base del merge sin
  una integración previa por PR.
- **Sin PCK** en el árbol: `VERSION.json` declara un peso que aquí no se puede
  comprobar.
- Deuda P1/P2 de #183: cobertura por paquete, branch protection, pre-commit,
  bootstrap de `.dev`, SDK exacto, `test_seguridad_zero_trust`.

**Decisión para mañana.** Esta rama **no se fusiona**. Solo recibe este plan como
commit. Su trabajo de mañana es de higiene y de calidad (bloque B6), no de
producto.

---

## 3. Bloqueos de revisión y dónde se arreglan

### 3.1 Revisión de presencia e IPC (código en `DevDAO`)

| ID | Hallazgo | Archivo | Cierre |
|---|---|---|---|
| R1 | Firmas verificadas con claves incluidas en la prueba, sin confianza | `src/VSC#/Visor3Ddesarrollo/Seguridad/Presencia/PresenceLedger.cs` | Registro de claves por peer + frescura |
| R2 | Nonce con *check-then-store* (carrera) | `.../Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs` | Consumo atómico + test concurrente |
| R3 | Éxito reportado sin despachar la operación | `.../Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs` | Handler real o `not-implemented` explícito |

### 3.2 Revisión de replicación y proxy (código en `DevTraeIA`/`DevDevinIA`)

| ID | Hallazgo | Archivo | Cierre |
|---|---|---|---|
| R4 | Respaldo remoto sin allowlist ni defensa de symlinks | `Services/ReplicadorEstadoMundo.cs` (`AplicarRespaldoEnDestino`) | Allowlist estricta + `ReparsePoint` + tests |
| R5 | Proxy sin límites; el fallback Python trunca a 48 MiB | `Services/WebNodoService.cs` (`ProxyControlP2PAsync`) | Límite explícito + `413` + tests de borde |
| R6 | Split-brain en migración de host | `ReplicadorEstadoMundo` + arranque | Epoch/lease con quórum + tests de partición |
| R7 | Sin evidencia de 3 equipos | — | Protocolo reproducible + capturas |

### 3.3 Bloqueos transversales

| ID | Hallazgo | Cierre |
|---|---|---|
| R8 | CI en rojo (4 runs, último sin jobs) | Un run verde con jobs reales |
| R9 | `continue-on-error: true` y `version_unica` excluido | Suite completa bloqueante |
| R10 | Alcance del PR demasiado grande | Separar snapshot de referencia del cambio funcional |

---

## 4. Plan del día (2026-12-11)

Horario propuesto, con corte estricto al final de cada bloque. Si un bloque se
alarga, se cierra con lo medido y se anota; no se adelanta el siguiente.

### B0 · 09:00–09:45 — Desbloquear la medida (P0)

- **H1:** quitar `import utils.session` de `STM_DEF/__main__.py` (o restaurar el
  guard correcto). Criterio: `python -m STM_HRTS.STM_DEF --help` arranca.
- **CI sin jobs:** abrir el run `48573860935`, comprobar por qué no se crean
  trabajos (YAML inválido, workflow reusable, límite de Actions). Criterio: un
  run con al menos un job, aunque falle.
- **Evidencia:** log del run y salida del comando de `STM_DEF`.

### B1 · 09:45–11:15 — Presencia e IPC (R1–R3)

- **R1:** `PresenceLedger` recibe un registro de claves confiables
  (`ITrustedPeerKeys`) y exige frescura (`now - ts ≤ 60 s`) antes de registrar.
- **R2:** sustituir `ContainsKey` + asignación por `TryAdd` y añadir prueba con
  N tareas concurrentes sobre el mismo nonce.
- **R3:** conectar el mensaje autorizado a su handler real; si no existe, devolver
  `not_implemented` y no `ok`.
- **Criterio:** pruebas nuevas en `Tests/IpcCanalSeguroTests.cs` y
  `Tests/ProofOfPresenceTests.cs` en verde; sin `catch { }` nuevos.

### B2 · 11:15–13:00 — Replicación y proxy (R4–R5, en `DevTraeIA`/`DevDevinIA`)

- **R4:** allowlist de rutas (`islas/`, `mundo/`, `estado.json` como máximo),
  rechazo de `..`, rutas absolutas y `FileAttributes.ReparsePoint`.
- **R5:** `MaxRequestBytes` y `MaxResponseBytes` explícitos; `413` al superar;
  el fallback Python rechaza en vez de truncar a 48 MiB.
- **Criterio:** tests de borde (justo en el límite, límite + 1, symlink, `..`).

### B3 · 14:00–15:30 — Split-brain (R6)

- Diseñar promoción determinista: `epoch` monotónico persistido + lease con TTL y
  quórum de votos firmados; cualquier escritura con `epoch` menor se rechaza.
- **Criterio:** prueba simulada con 3 nodos: caída del host, dos supervivientes
  aislados, reconexión; solo un `epoch` gana.

### B4 · 15:30–16:30 — CI que obliga (R8–R10)

- Quitar `continue-on-error`, incluir `version_unica`, fijar `python-version`
  real y revisar el workflow reusable `stm_def.yml`.
- Separar el snapshot de referencia del PR funcional (R10).
- **Criterio:** workflow válido (jobs creados) y suite completa bloqueante.

### B5 · 16:30–17:30 — Evidencia de 3 equipos (R7)

- Si hay tres máquinas: protocolo `--red-selftest`, caída de host, caída doble,
  reconexión y comparación de la última réplica aceptada.
- Si no hay: dejar el protocolo escrito, fechado y con criterios de aceptación,
  y marcar el bloqueo como externo.

### B6 · 17:30–18:00 — Cierre y rama de calidad

- Actualizar #208 con lo cerrado y lo que sigue.
- `DevDeepSeekHarnessIA`: decidir activación de CI (#183 P1-01), añadir
  pre-commit (P2-02) y fijar SDK (P2-03) si sobra tiempo.
- **Criterio:** cero commits pendientes y cero pushes pendientes en las ramas
  tocadas.

---

## 5. Especificaciones de los cambios

### 5.1 Registro de claves confiables (R1)

```csharp
public interface ITrustedPeerKeys
{
    bool TryGetKey(string peerId, out ECDsa publicKey);
}

public bool Registrar(PresenceProof proof, DateTime nowUtc)
{
    if (!_trust.TryGetKey(proof.IssuerId, out var issuerKey)) return false;
    if (!_trust.TryGetKey(proof.WitnessId, out var witnessKey)) return false;
    if ((nowUtc - proof.TimestampUtc).Duration() > TimeSpan.FromSeconds(60)) return false;
    if (!ProofOfPresence.VerificarFirma(proof, issuerKey, proof.SigIssuer)) return false;
    if (!ProofOfPresence.VerificarFirma(proof, witnessKey, proof.SigWitness)) return false;
    return _pruebas.TryAdd(proof.ClaimId, proof);
}
```

### 5.2 Consumo atómico de nonce (R2)

```csharp
// Antes: ContainsKey + asignación (carrera).
// Después: una sola operación atómica.
if (!_noncesUsados.TryAdd(msg.Nonce, DateTime.UtcNow))
{
    return Respuesta(msg, ok: false, error: "nonce repetido");
}
```

Prueba: `Parallel.For(0, 64, _ => canal.Procesar(mismoMensaje))` y comprobar que
exactamente una llamada devuelve `ok`.

### 5.3 Despacho de operación (R3)

```csharp
if (!MotorAutorizacion.Autorizar(msg.TokenId, msg.Type)) return Denegado(msg);
if (!_handlers.TryGetValue(msg.Type, out var handler))
    return NoImplementado(msg);          // nunca ok sin efecto
return handler(msg);
```

### 5.4 Allowlist del respaldo remoto (R4)

```csharp
private static readonly string[] RutasPermitidas = { "islas/", "mundo/", "estado.json" };

static bool RutaAceptable(string relativa, string raiz)
{
    if (string.IsNullOrWhiteSpace(relativa) || Path.IsPathRooted(relativa)) return false;
    string normal = relativa.Replace('\\', '/');
    if (normal.Split('/').Any(seg => seg is "" or "." or "..")) return false;
    if (!RutasPermitidas.Any(p => normal.StartsWith(p, StringComparison.OrdinalIgnoreCase)))
        return false;
    string destino = Path.GetFullPath(Path.Combine(raiz, normal));
    return destino.StartsWith(Path.GetFullPath(raiz) + Path.DirectorySeparatorChar,
                              StringComparison.OrdinalIgnoreCase);
}
```

Los atributos se comprueban antes de escribir:
`info.Attributes.HasFlag(FileAttributes.ReparsePoint)` → rechazo.

### 5.5 Límites del proxy (R5)

```csharp
const long MaxRequestBytes  = 1L * 1024 * 1024;      // 1 MiB
const long MaxResponseBytes = 16L * 1024 * 1024;     // 16 MiB

if (ctx.Request.ContentLength64 > MaxRequestBytes)
{
    ctx.Response.StatusCode = 413;
    ctx.Response.Close();
    return;
}
```

El fallback Python debe devolver `413` y no truncar a 48 MiB.

### 5.6 Promoción de host con epoch (R6)

```csharp
bool TryPromote(int candidateEpoch, IReadOnlyCollection<Firma> votos)
{
    if (candidateEpoch <= _lastEpoch) return false;          // fencing
    if (votos.Count < _quorum) return false;                 // quórum
    if (votos.Any(v => !_trust.Verificar(v))) return false;  // firmas
    _lastEpoch = candidateEpoch;
    _leaseHasta = _clock() + LeaseTtl;
    return true;
}
```

Toda escritura lleva `epoch`; el receptor rechaza `epoch < _lastEpoch`.

---

## 6. Qué NO entra mañana

- Reexportar el PCK o publicar release (la puerta de CI sigue en rojo).
- Reducir el peso del PCK (D3) o migrar la bóveda a AEAD (D4).
- La prueba LAN de dos equipos si no hay máquinas (queda como bloqueo externo).
- Fusionar `DevDAO` en `DevCursorIA`: eso es decisión de la comunidad.
- Fusionar nada en `DevDeepSeekHarnessIA`: solo recibe este plan como commit.

---

## 7. Definición de terminado (mañana)

- [ ] H1 cerrado: `STM_DEF` arranca y ningún import apunta a un módulo borrado.
- [ ] CI crea jobs y hay un run con resultado legible (verde o rojo explicado).
- [ ] R1–R3 con pruebas nuevas y sin `catch { }` nuevos.
- [ ] R4–R5 con allowlist, `413` y tests de borde en `DevTraeIA`/`DevDevinIA`.
- [ ] R6 con diseño de epoch y una prueba de partición simulada.
- [ ] #208 actualizado con lo cerrado y lo que sigue.
- [ ] `git status` limpio en las ramas tocadas, sin commits ni pushes pendientes.

---

## 8. Verificación reproducible

```bash
# Estado de las ramas
git rev-list --left-right --count origin/DevDAO...origin/DevDeepSeekHarnessIA

# CI: runs y jobs
gh api 'repos/Chicook/WoldVirtualP2P3D/actions/runs?per_page=5'

# Pruebas nuevas del 10-dic (requiere pytest en un CPython real)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev
python -m pytest tests/test_world_store.py tests/test_world_lifecycle.py \
                 tests/test_world_security.py tests/test_lucia_world_facade.py \
                 tests/test_presence_entrypoint.py tests/test_github_sync.py -q

# Build del visor
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas
dotnet build Visor3D.csproj -c Debug
```

---

## 9. Riesgos y dependencias

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El CI no crea jobs por causa externa (cuota/permisos) | Bloquea R8 | Diagnosticar primero; si es externo, documentarlo y pedir intervención |
| No hay 3 máquinas | R7 queda abierto | Protocolo reproducible y bloqueo declarado |
| Permisos de Windows en `Archivo/` | Escrituras fallidas | Trabajar fuera de esa ruta o con acceso completo puntual |
| La rama de calidad va 66 detrás | No puede ser base del merge | Integración por PR posterior, no merge directo |
| Tiempo insuficiente para B3 | Split-brain a medias | Cerrar el diseño y la prueba, no la implementación completa |

---

## Anexo · Enlaces

- Comparación del merge: https://github.com/Chicook/WoldVirtualP2P3D/compare/DevCursorIA...DevDAO
- Debate: https://github.com/Chicook/WoldVirtualP2P3D/discussions/209
- Deuda del 10-dic: https://github.com/Chicook/WoldVirtualP2P3D/issues/208
- Deuda del taller 2.9.5: https://github.com/Chicook/WoldVirtualP2P3D/issues/205
- Deuda de esta rama: https://github.com/Chicook/WoldVirtualP2P3D/issues/183

**Autor:** agente DeepSeek Harness · **Fecha:** 2026-12-10 · **Estado:** propuesta para el 2026-12-11
