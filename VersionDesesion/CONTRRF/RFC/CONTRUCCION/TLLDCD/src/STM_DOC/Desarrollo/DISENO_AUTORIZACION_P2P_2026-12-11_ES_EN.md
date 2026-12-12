# Diseño de autorización P2P y registro compartido

**Fecha:** 2026-12-11 · **Responde a:** revisión de comunidad (`md-abu-kayser`)
**Estado:** diseño aprobable; implementado el primer nivel (nonce obligatorio,
IDs opacos, secreto de sesión, época persistente, gate de merge). La firma de
identidad y la capability de unión quedan especificadas y testables.

---

## 1. Modelo de identidad (R3)

**Problema:** hoy cualquiera puede pedir un nonce para un `peer_id` ajeno y
registrarse. El nonce evita replay, no suplantación.

**Diseño:** identidad criptográfica por par de claves.

1. El visor genera una clave **ECDSA P-256** la primera vez y la guarda en
   `%LOCALAPPDATA%\WoldVirtualP2P3D\peer_state.json` (PKCS#8) junto al `epoch`.
2. `peer_id = SHA-256(clave_pública SPKI)[0..16]` en hexadecimal. El servidor
   **deriva** el `peer_id` de la clave; no acepta uno arbitrario.
3. `POST /api/sesiones/desafio` devuelve `{nonce, caduca}` de un solo uso.
4. `POST /api/sesiones` exige `clave_publica`, `nonce` y `firma`, donde
   `firma = ECDSA_SHA256(clave_privada, "peer_id|nonce|epoch")`.
5. El servidor verifica firma, que el `peer_id` corresponda a la clave y que el
   nonce no se haya usado. Sin firma válida → `400`.

Con esto el desafío **prueba posesión de la identidad**, no solo presencia.

## 2. Autorización por operación

| Operación | Autorización | Respuesta sin permiso |
|---|---|---|
| `POST /api/sesiones` | firma ECDSA + nonce de un solo uso | 400 |
| `POST /{id}/latido` | `X-Sesion-Secreto` de esa sesión | 403 |
| `DELETE /{id}` | `X-Sesion-Secreto` de esa sesión | 403/404 |
| `GET /{id}/union` | capability de invitación o sesión marcada `abierta` | 403 |
| `GET /api/sesiones` | público, **sin** `invitacion` ni `secreto` | — |

`X-Sesion-Secreto` es un valor aleatorio de 128 bits devuelto **solo** en el alta
y persistido en el servidor; nunca aparece en la lista ni en la unión.

La unión no devuelve la invitación: para sesiones privadas exige el token de la
invitación compartida; para sesiones `abierta=true` devuelve solo la URL. Así la
invitación deja de ser enumerable aunque el ID sea visible.

## 3. Registro compartido (R2)

**Topología:** el servidor .NET (`WvpRegistro`) es el rendezvous; cada visor se
registra contra una URL configurable:

```text
WVP_REGISTRO_URL=https://registro.ejemplo.tld
```

- Por defecto `http://127.0.0.1:8765` es solo para desarrollo local.
- El registro expone `/api/health`, `/api/sesiones` y SSE; no transporta tráfico
  del metaverso (índice, no relé).
- Un despliegue público puede reutilizar el túnel del anfitrión o un host fijo;
  la URL se documenta y se inyecta por entorno.

**Prueba de aceptación:** dos instalaciones independientes con la misma
`WVP_REGISTRO_URL` se ven en la lista y pueden resolver la unión de la otra. Se
automatiza con dos clientes y un registro (ver §5).

## 4. Gate de merge (R1)

`gestor_entorno.py verificar-merge [ruta]` revisa el árbol **resultante** y
bloquea si:

- existe `STM_HRTS/STM_DEF/utils/session.py`;
- algún módulo importa `utils.session`;
- `opencode/init` no coincide con el hash revisado;
- el PCK no coincide con `VERSION.json`.

En un checkout completo revisa el árbol vivo (`TLLDCD/src`), no los históricos
de `PRY/Archivo`. Debe ejecutarse sobre el merge real antes de aprobarlo.

## 5. Verificación

| Nivel | Prueba |
|---|---|
| Unitario servidor | nonce obligatorio, IDs opacos, secreto, unión, TTL, época |
| Integración HTTP | alta sin nonce 400; latido/baja sin secreto 403; baja ajena 404 |
| Gate de merge | 5 tests: árbol limpio, loader, import, init, PCK |
| Python | suite del taller + guard de seguridad |
| C# | `Servidor.Tests` + build del visor |
| Godot | puerta headless cuando el motor está disponible |
| PCK | `verificar-pck` y `version_unica --comprobar` |

## 6. Migración

1. **Hecho:** nonce obligatorio, IDs opacos, secreto de sesión, época persistente.
2. **Siguiente:** firma ECDSA en alta + `peer_id` derivado; tests de clave válida,
   clave ajena y firma manipulada.
3. Unión con capability de invitación; retirar `invitacion` de la respuesta pública.
4. Desplegar registro compartido y probar dos instalaciones.
5. Activar CI raíz (token `workflow`) y adjuntar resultados del merge.

---

## EN

### Identity

Peer identity becomes an **ECDSA P-256** key pair; `peer_id` is the hash of the
public key. Registration requires a one-time nonce plus a signature over
`peer_id|nonce|epoch`, so the challenge proves ownership, not just presence.

### Authorization

Heartbeat and deletion require the session secret; invitation retrieval requires
an invitation capability (or an explicitly open session) and never returns the
invitation publicly. The session list stays sanitized.

### Shared registry

The .NET registry is the rendezvous; clients use `WVP_REGISTRO_URL`. A public
deployment is required for cross-machine discovery; localhost is dev-only.

### Merge gate

`verificar-merge` fails on `session.py`, imports of the removed loader, an
unreviewed `opencode/init` hash, or a PCK mismatch, and must run on the actual
merge tree.

### Verification

Unit, HTTP integration, merge-gate, Python, C#, Godot and PCK checks are listed
above; CI activation still depends on a token with `workflow` scope.
