# Issue draft — deuda técnica de la jornada 2026-12-17 (DevChatGPTIA)

> Borrador bilingüe para publicar como issue de GitHub. Corte local: `DevChatGPTIA` en `9842bf3fb126230a72099c0ae844f508f6c55fba` (17-12-2026). No es una auditoría de terceros ni una declaración de vulnerabilidad explotada. Los vectores se describen como riesgos potenciales que requieren validación.

## Título propuesto

**[Deuda técnica] Cierre de seguridad, procedencia y distribución tras la jornada 2026-12-17 / [Technical Debt] Close security, provenance, and distribution gaps after 2026-12-17**

Etiquetas sugeridas: `DeudaTegnica`, `seguridad`, `priority-high`, `enhancement` (confirmar que sigan disponibles al publicar).

---

# Español

## Contexto y evidencia

La jornada amplió los subsistemas Python y C# de diagnóstico de conflictos, auditoría de procedencia y creación/verificación de respaldos; también incluyó cambios de red P2P, distribución Windows/Linux, blockchain local, runtime y workflows. El rango local desde `5495fd4ae0b3d76084959162ad850b09b08e60be` contiene 304 commits hasta `9842bf3fb126230a72099c0ae844f508f6c55fba`; `git diff --shortstat` informa 8.506 rutas, 3.899.904 inserciones y 2.289 eliminaciones. Estas cifras incluyen runtime, dependencias, snapshots y artefactos, por lo que no representan volumen de código fuente revisado.

El documento de deuda del 16-12 informa 327 pruebas Python aprobadas, 4 fallidas, 8 omitidas, 75 xfailed y 2 xpassed; build C# con 0 errores y 22 avisos; y gate STM_DEF abierto con siete hallazgos MEDIOS/BAJOS. Son resultados históricos declarados por dicho documento, no una ejecución reproducida en este issue.

La rama contiene ahora un prototipo de diagnóstico Python y una biblioteca/CLI C# bajo `.dev`, además de `auditoria_procedencia.py` y `respaldos.py`. Hay pruebas locales documentadas en el plan, pero no se ha verificado aquí una ejecución de GitHub Actions asociada al SHA actual. La auditoría de procedencia valida evidencia proporcionada por una fuente externa; no consulta por sí misma GitHub ni autentica una attestation remota.

En el árbol actualmente apuntado por `HEAD` aparecen marcadores de conflicto en workflows y código Godot, por ejemplo:

```text
.github/workflows/ci.yml
.github/workflows/stm_def.yml
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd
```

Los marcadores de Godot están en código ejecutable y pueden impedir el parseo/exportación. En workflows pueden impedir que Actions analice el YAML. Deben reproducirse contra el SHA de publicación y clasificarse los marcadores encontrados en documentación o fuentes vendorizadas para no confundir texto literal con un conflicto real.

## Deuda priorizada

### P0 — Conflictos residuales y evidencia de integración

- Añadir un gate que escanee workflows, código activo y fuentes empaquetadas en el SHA exacto; distinguir código ejecutable, YAML y documentación/datos vendorizados.
- No reportar una rama como mergeable basándose solo en refs locales: comparar los SHAs vigentes de base y head y adjuntar la simulación con resultado completo.
- Obtener al menos una ejecución real de Actions en el SHA final, con nombres, estados y conclusiones de jobs requeridos. `merge-tree`, build local y presencia de workflow no acreditan CI remoto.
- No resolver automáticamente los solapamientos semánticos ni hacer merge de ramas/PR como parte de esta deuda.

### P1 — Confianza de SSH y exposición del túnel

`P2PTunnelManager.cs`, `P2PTunnelSupervisor.cs`, `SshTunnelWatchdog.cs`, `CatalogoProveedoresTunel.cs` y variantes históricas configuran OpenSSH con validación de host desactivada. Fragmento observado:

```csharp
"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ... -R 80:localhost:{0} serveo.net"
```

Esto reduce la autenticación del servidor remoto y puede permitir intermediación si el destino DNS/red es suplantado. El túnel inverso publica un servicio local en un proveedor tercero; una mala configuración puede exponer el portal o el relay más allá del destinatario previsto. No se afirma que haya ocurrido un ataque.

Trabajo: fijar/verificar claves de host o usar un transporte con identidad verificable; definir consentimiento explícito, duración, puertos/servicios permitidos, expiración y cierre; evitar exponer la API P2P; documentar qué proveedor recibe tráfico y datos; probar reconexión y cierre de procesos huérfanos.

### P1 — Sondeo de enlaces e interacción con la red local

`DescubrimientoP2P.ConsultarNodoAsync` acepta URLs HTTP(S) y realiza un GET al host indicado:

```csharp
using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(6) };
string json = await http.GetStringAsync(endpoint, ct);
```

Si una URL de invitación no confiable se sondea automáticamente, el cliente puede contactar servicios internos/loopback o seguir destinos/redirecciones no deseados. `GetStringAsync` tampoco establece aquí un límite de tamaño explícito para el cuerpo. Es un riesgo potencial de SSRF/sondeo desde el equipo cliente, sujeto al flujo real de UI y a la configuración de redirecciones.

Trabajo: política de destinos (esquemas, DNS/IP privadas y link-local, redirecciones, puertos), límites de bytes y tiempo, cancelación, y prueba con URLs adversariales en loopback/LAN sin enviar solicitudes externas reales.

### P1 — Beacon LAN sin autenticación

`Red.gd` acepta anuncios UDP cuyo contenido solo comienza por `WOLDVIRTUAL_HOST` y devuelve la IP emisora/puerto como host candidato. Un dispositivo de la LAN podría falsificar un anuncio y hacer que el cliente intente conectar con un peer controlado por el atacante. El beacon debe ser una sugerencia de descubrimiento, nunca una prueba de identidad o autorización.

Trabajo: validar estructura/versión y límites; vincular el descubrimiento a una invitación verificable o confirmación del usuario; autenticar el handshake del WebSocket y evitar confiar en IP/puerto anunciados sin autorización.

### P1 — Procedencia y publicación de artefactos

El informe del 16-12 declara que binarios 2.9.12.3 se añadieron al release asociado al tag existente `v2.9.12.2`. Verificar de forma independiente el release, assets y hashes actuales; no reemplazar tags/assets publicados. Cualquier distribución futura debe usar tag nuevo e inmutable, SHA de commit explícito, manifiesto de artefactos, hashes descargables y receta reproducible.

La política de procedencia falla de forma cerrada ante evidencia incompleta, pero actualmente consume evidencia JSON aportada externamente. La forma/URL de una ejecución no prueba por sí sola que GitHub la emitiera. Añadir recolección autenticada o attestation firmada/verificable y vincular commit, workflow, jobs requeridos y artefactos al mismo SHA.

La observación externa sobre `b43a9f03` debe tratarse como una hipótesis a reproducir, no como hallazgo confirmado: el análisis local descrito en el plan identifica ese SHA como documental; los commits que requieren inspección por loader son `ec1e2ee1` y `010d1ee0`. Completar auditoría de autor/committer, historial relacionado y rutas `opencode/` sin inferir compromiso de cuenta ni registrar secretos. `opencode/init` debe permanecer retirado o reconstruirse desde fuente revisable con hash publicado. La política no debe basarse en una allowlist de hash como prueba de seguridad.

### P1 — Restauración de backups aún incompleta

`respaldos.py` crea y verifica ZIP desde allowlist, con límites, SHA-256, CRC y rechazo de rutas/symlinks sensibles. La extracción/restauración segura y la prueba de restauración no están implementadas. No borrar archivos de origen hasta probar extracción en staging, build/smoke y hashes contra el manifiesto; separar datos de usuario y credenciales.

### P2 — Calidad, alcance y compatibilidad

- Triage individual de los cuatro fallos Python y dos xpassed reportados el 16-12; volver a ejecutar con runtime fijado y publicar los resultados actuales.
- Probar en Linux real el paquete nativo y documentar o cerrar la diferencia respecto al servidor local 8545/contador DAO.
- Separar el contador de cadena DAO (`cuenta.json`/estaciones DAO) del RPC 8545. La etiqueta “Blockchain local” no debe mezclar ambas fuentes.
- Convertir el cierre de imports del runtime LucIA en manifiesto generado/verificado y añadir smoke sobre el paquete extraído.
- El informe describe 284 borrados; la revisión local documentada en el plan halló 292 rutas borradas en otro baseline, 241 dentro de `LcshLucIA` (234 byte-idénticas y 7 variantes de código). Reconciliar el SHA/baseline y hash de cada ruta antes de cualquier limpieza; no tratar conteos de baselines distintos como contradictorios sin comparar los SHAs.
- No combinar seguridad/calidad con limpieza de duplicados ni con §9 del informe del 16-12. Mantener la limpieza en PR aparte, precedida de inventario, manifiesto y restauración probada.

## Criterios de aceptación

- [ ] Cero marcadores de conflicto en workflows y código activo del SHA candidato; falsos positivos documentados por ruta/clase.
- [ ] Simulación actual base/head limpia y registrada con ambos SHAs; el trabajo no crea ni ejecuta merge.
- [ ] CI remoto ejecutado sobre ese SHA; jobs requeridos en `success` y evidencia verificable.
- [ ] SSH verifica la identidad del host; el usuario entiende y acepta la exposición del servicio/túnel; el cierre es reproducible.
- [ ] Sondeo P2P limita destinos, redirecciones, tamaño y tiempo; las entradas hostiles no producen acceso no autorizado a red local.
- [ ] Beacon no otorga confianza; identidad del peer se valida en handshake/invitación.
- [ ] Artefactos asociados a tag nuevo, commit exacto y hashes reproducibles; no se mutan releases anteriores.
- [ ] ZIP restaurado de forma segura en staging y verificado antes de autorizar borrados.
- [ ] Fallos/pruebas históricas se sustituyen por resultados reproducidos; DAO y RPC 8545 aparecen separados.
- [ ] El alcance de PR se mantiene separado: seguridad/calidad, duplicados/limpieza y deuda del 16-12 (§9).

## Fragmentos de referencia

```python
# auditoria_procedencia.py valida una evidencia declarada; no consulta Actions.
comprobar(ci.get("head_sha") == result_sha, "ci_remoto_real_en_sha_resultante")
```

```csharp
// DiagnosticoRepositorio limita proceso y salida, pero la política no sustituye
// la verificación semántica ni la revisión humana de solapamientos.
start.ArgumentList.Add(argument);
```

## Vectores potenciales (no incidentes confirmados)

1. Suplantación/MITM del servidor SSH cuando no se comprueba host key.
2. Exposición pública accidental del portal o relay mediante túnel reverso.
3. Sondeo/SSRF desde enlaces P2P suministrados por terceros hacia servicios de la máquina/LAN.
4. Envenenamiento del descubrimiento LAN mediante datagramas UDP falsificados.
5. Evidencia CI/release fabricada, incompleta o vinculada a otro SHA si el recolector no autentica la fuente.
6. Filtración de secretos o datos personales por redacción heurística incompleta en logs/reportes.
7. Pérdida o extracción insegura si se limpia el workspace antes de probar restauración de los ZIP.

Este issue realiza seguimiento de diseño, hardening y verificación; no asegura que los vectores se hayan explotado ni atribuye intención a autores.

---

# English

## Context and evidence

The workday expanded the Python and C# conflict diagnostics, provenance auditing, and backup creation/verification subsystems; it also included P2P networking, Windows/Linux distribution, local blockchain, runtime, and workflow changes. The local range from `5495fd4ae0b3d76084959162ad850b09b08e60be` through `9842bf3fb126230a72099c0ae844f508f6c55fba` contains 304 commits; `git diff --shortstat` reports 8,506 paths, 3,899,904 insertions, and 2,289 deletions. This includes runtimes, dependencies, snapshots, and artifacts, so it is not the amount of source code reviewed.

The 2026-12-16 debt report states 327 Python tests passed, 4 failed, 8 skipped, 75 xfailed, and 2 xpassed; a C# build with 0 errors and 22 warnings; and an open STM_DEF gate with seven MEDIUM/LOW findings. These are historical results reported by that document, not a test run reproduced for this issue.

The branch now contains Python diagnostics and a C# library/CLI under `.dev`, plus `auditoria_procedencia.py` and `respaldos.py`. The plan records local tests, but a GitHub Actions run tied to the current SHA was not verified here. The provenance auditor validates supplied evidence; it does not fetch GitHub data or authenticate a remote attestation itself.

The tree currently referenced by `HEAD` contains conflict markers in workflows and Godot code, including:

```text
.github/workflows/ci.yml
.github/workflows/stm_def.yml
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd
```

Markers in Godot source can prevent parsing/export. Markers in workflows can prevent Actions from parsing YAML. Reproduce against the candidate SHA and classify markers in documentation or vendored sources so literal text is not mistaken for an unresolved conflict.

## Prioritized debt

### P0 — Residual conflicts and integration evidence

- Add a gate that scans workflows, active code, and packaged sources at the exact candidate SHA; distinguish executable code/YAML from documentation and vendored data.
- Do not claim mergeability from local refs alone: compare current base/head SHAs and retain the complete simulation result.
- Require a real Actions run on the final SHA, with required job names, statuses, and conclusions. `merge-tree`, a local build, or the presence of a workflow is not remote CI evidence.
- Do not auto-resolve semantic overlaps or merge branches/PRs as part of this debt item.

### P1 — SSH trust and tunnel exposure

`P2PTunnelManager.cs`, `P2PTunnelSupervisor.cs`, `SshTunnelWatchdog.cs`, `CatalogoProveedoresTunel.cs`, and legacy variants configure OpenSSH with host checking disabled. Observed fragment:

```csharp
"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ... -R 80:localhost:{0} serveo.net"
```

This weakens remote server authentication and can allow interception if the DNS/network destination is spoofed. A reverse tunnel publishes a local service through a third-party provider; misconfiguration can expose the portal or relay beyond the intended audience. No attack is claimed to have occurred.

Work: pin/verify host keys or use an identity-verifiable transport; define explicit consent, lifetime, allowed ports/services, expiry, and shutdown; avoid exposing the P2P API; document which provider receives traffic/data; test reconnection and orphan-process cleanup.

### P1 — Link probing and local network access

`DescubrimientoP2P.ConsultarNodoAsync` accepts HTTP(S) URLs and issues a GET to the supplied host:

```csharp
using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(6) };
string json = await http.GetStringAsync(endpoint, ct);
```

If an untrusted invitation URL is probed automatically, the client may contact internal/loopback services or follow undesired destinations/redirects. This call also has no explicit response-size cap. This is a potential client-side SSRF/network-probing risk, subject to the actual UI flow and redirect configuration.

Work: enforce destination policy (schemes, private/link-local DNS/IP, redirects, ports), byte/time limits and cancellation; test adversarial loopback/LAN URLs without sending real external requests.

### P1 — Unauthenticated LAN beacon

`Red.gd` accepts UDP announcements whose content merely starts with `WOLDVIRTUAL_HOST` and returns the sender IP/port as a candidate host. A device on the LAN could spoof an announcement and make a client attempt to connect to an attacker-controlled peer. A beacon must be a discovery hint, never proof of identity or authorization.

Work: validate structure/version and bounds; bind discovery to a verifiable invitation or user confirmation; authenticate the WebSocket handshake and do not trust an advertised IP/port without authorization.

### P1 — Artifact provenance and publishing

The 2026-12-16 report says 2.9.12.3 binaries were added to the release associated with the existing `v2.9.12.2` tag. Independently verify the current release, assets, and hashes; do not replace published tags/assets. Future distributions need a new immutable tag, explicit commit SHA, artifact manifest, downloadable hashes, and a reproducible build recipe.

The provenance policy fails closed on incomplete evidence but currently consumes externally supplied JSON. A run URL/shape alone does not prove that GitHub issued it. Add authenticated collection or a verifiable signed attestation and bind commit, workflow, required jobs, and artifacts to the same SHA.

Treat the external observation about `b43a9f03` as a hypothesis to reproduce, not a confirmed finding: the local analysis recorded in the plan identifies that SHA as documentation-only; the loader-related commits to inspect are `ec1e2ee1` and `010d1ee0`. Complete an author/committer, related-history, and `opencode/` path audit without inferring account compromise or recording secrets. Keep `opencode/init` removed or rebuild it from reviewable source with a published hash. A hash allowlist alone is not proof of safety.

### P1 — Backup restoration is incomplete

`respaldos.py` creates and verifies allowlisted ZIP files with limits, SHA-256, CRC, and rejection of unsafe/sensitive paths and symlinks. Safe extraction/restoration and restore tests are not implemented. Do not delete source files until staged extraction, build/smoke, and hashes against the manifest pass; keep user data and credentials out.

### P2 — Quality, scope, and compatibility

- Triage each of the four Python failures and two xpasses reported on 2026-12-16; rerun under the pinned runtime and publish current results.
- Test the native Linux package on real Linux and document or close the feature gap versus local service 8545/DAO counter.
- Separate the DAO chain (`cuenta.json`/DAO stations) from RPC 8545. The label “Local blockchain” must not conflate both sources.
- Turn the LucIA runtime import closure into a generated/verified manifest and add a smoke test against the extracted package.
- The report says 284 deletions; the local review recorded in the plan found 292 deleted paths against a different baseline, 241 under `LcshLucIA` (234 byte-identical and 7 code variants). Reconcile the baseline SHA and hash each path before cleanup; do not treat counts from different baselines as contradictory without comparing their SHAs.
- Keep security/quality separate from duplicate cleanup and from §9 of the 2026-12-16 report. Cleanup belongs in a separate PR preceded by an inventory, manifest, and proven restoration.

## Acceptance criteria

- [ ] No conflict markers remain in workflows or active code at the candidate SHA; false positives are documented by path/class.
- [ ] Current base/head simulation is clean and records both SHAs; this work does not create or execute a merge.
- [ ] Remote CI ran on that SHA; required jobs succeeded with verifiable evidence.
- [ ] SSH verifies server identity; users understand and consent to tunnel/service exposure; shutdown is reproducible.
- [ ] P2P probing constrains destinations, redirects, size, and time; hostile inputs do not cause unauthorized local network access.
- [ ] Beacons do not grant trust; peer identity is validated by handshake/invitation.
- [ ] Artifacts map to a new tag, exact commit, and reproducible hashes; previous releases remain immutable.
- [ ] ZIP is safely restored in staging and verified before deletion is authorized.
- [ ] Historical test results are replaced with reproduced results; DAO and RPC 8545 are reported separately.
- [ ] PR scope stays separated: security/quality, duplicate cleanup, and 2026-12-16 debt (§9).

## Reference fragments

```python
# auditoria_procedencia.py checks declared evidence; it does not query Actions.
comprobar(ci.get("head_sha") == result_sha, "ci_remoto_real_en_sha_resultante")
```

```csharp
// DiagnosticoRepositorio bounds process/output, but policy does not replace
// semantic verification or human review of overlapping changes.
start.ArgumentList.Add(argument);
```

## Potential attack vectors (not confirmed incidents)

1. SSH server spoofing/MITM while host keys are not checked.
2. Accidental public exposure of the portal or relay through a reverse tunnel.
3. Client-side SSRF/probing of machine/LAN services through third-party P2P links.
4. LAN discovery poisoning through forged UDP datagrams.
5. Fabricated, incomplete, or wrong-SHA CI/release evidence if its source is not authenticated.
6. Secret/personal-data leakage due to incomplete heuristic log/report redaction.
7. Data loss or unsafe extraction if workspace cleanup precedes restore testing.

This issue tracks design, hardening, and verification; it does not claim exploitation or attribute intent to any contributor.
