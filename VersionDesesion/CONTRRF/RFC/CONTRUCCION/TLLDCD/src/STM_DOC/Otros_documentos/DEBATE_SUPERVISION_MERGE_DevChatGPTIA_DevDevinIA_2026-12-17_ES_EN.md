# Debate de supervisión: DevChatGPTIA → DevDevinIA

**Invitación bilingüe a revisión técnica y debate**  
**Fecha de corte:** 2026-12-17  
**Rama propuesta para supervisión:** `DevDevinIA`  
**Rama de trabajo revisada:** `DevChatGPTIA`  
**HEAD local revisado:** `1e47121bf78965465bb855bb64d30d527d825b78` (`addeb`)  
**Referencia local de supervisión:** `DevDevinIA` = `02b00b021232b557a91a3c51df1a34d209fc78e5`  
**Alcance:** discusión, inspección y preparación técnica. Este documento no aprueba un merge ni declara que la rama esté lista para integrarse.

---

# Español

## Invitación

Se invita a las personas responsables de `DevDevinIA` y `DevChatGPTIA` a debatir una posible integración bajo supervisión. La pregunta central no es solo si Git puede combinar los árboles: hay que decidir si el código integrado conserva sus contratos de seguridad, red, distribución y diagnóstico, y si la evidencia corresponde a los SHAs que realmente se revisan.

La referencia local `DevDevinIA` es ancestro de `DevChatGPTIA` y Git cuenta 220 commits exclusivos de la rama de trabajo. Esto describe la relación entre las referencias locales inspeccionadas; no confirma que las refs remotas sigan en esos SHAs ni que el contenido sea correcto. Además, `HEAD` conserva marcadores de conflicto en workflows y archivos de código. Por ello, la conversación debe empezar por reproducir esos marcadores y decidir cada hunk antes de considerar cualquier promoción.

## Cómo leer el trabajo como programadores

La jornada incorporó subsistemas Python y C# para simular conflictos Git, detectar marcadores, analizar logs, auditar procedencia y verificar ZIPs de respaldo. El objetivo arquitectónico es que una herramienta observe y reporte; no que cambie ramas ni decida por sí sola el significado de un conflicto.

### 1. Simular un merge no es hacer un merge

El simulador Python valida las referencias, obtiene sus SHAs y busca un ancestro común. Después compara rutas cambiadas y usa `git merge-tree` en un directorio temporal:

```python
base_sha, head_sha = _resolver_commit(repo, base), _resolver_commit(repo, head)
merge_base = _git(repo, ["merge-base", base_sha, head_sha], timeout=timeout)

with tempfile.TemporaryDirectory(prefix=".merge-audit-", dir=repo) as temporal:
    env["GIT_OBJECT_DIRECTORY"] = str(Path(temporal) / "objects")
    proceso = _git(repo, [*atributos, "merge-tree", "--write-tree",
                          "--messages", "-z", base_sha, head_sha],
                   timeout=timeout, env=env)
```

**Qué enseña:** fijar los SHAs elimina la ambigüedad de nombres de ramas que pueden avanzar; el directorio temporal aísla los objetos escritos por la simulación; `merge-tree` calcula un resultado de contenido sin hacer checkout ni mover refs.

**Qué no demuestra:** que el programa compile, que el comportamiento de ambos lados sea compatible, que los workflows se ejecuten, ni que una ref remota coincida con la local. Los `solapamientos` sin conflicto textual todavía requieren revisión semántica. El simulador nunca debe convertir esos solapamientos en resoluciones automáticas.

### 2. C# pasa argumentos como datos, no como una orden de shell

El runner C# construye un proceso con `UseShellExecute=false` y añade cada argumento por separado:

```csharp
var start = new ProcessStartInfo
{
    FileName = "git",
    WorkingDirectory = _repositoryRoot,
    UseShellExecute = false,
    RedirectStandardOutput = true,
    RedirectStandardError = true,
};
foreach (string argument in arguments)
    start.ArgumentList.Add(argument);
```

**Qué enseña:** `ArgumentList` conserva los límites de cada argumento y evita interpolar entrada del usuario en una cadena de shell. El runner también limita el tiempo y el tamaño de stdout/stderr. Aun así, las referencias, variables de entorno, configuración local y rutas deben seguir tratándose como entradas no confiables.

**Pregunta de revisión:** ¿los límites y errores son iguales en las implementaciones Python y C#? ¿un timeout, salida truncada o inventario incompleto bloquea con un código estable, en vez de parecer un resultado limpio?

### 3. El escáner de marcadores necesita distinguir señal de ruido

El escáner Python limita extensiones y tamaños, y marca el diagnóstico incompleto si el inventario supera sus límites:

```python
if tamano > max_bytes_fichero:
    incompleto = True
    continue
...
if _MARCADORES.match(linea):
    hallazgos.append({"ruta": relativa, "linea": numero,
                      "marcador": linea[:7]})
```

**Qué enseña:** los límites previenen lecturas ilimitadas; `incompleto=True` debe significar “no se pudo verificar todo”, nunca “sin conflictos”.

**Riesgo que requiere clasificación:** marcadores `<<<<<<<`, `=======` y `>>>>>>>` también pueden ser texto literal en documentación o ejemplos. En cambio, esos marcadores en YAML ejecutable, C# o GDScript son bloqueos probables. Hace falta inventario por ruta y parser consciente del formato, además de fixtures que cubran literales y conflictos reales.

### 4. La evidencia de procedencia es una entrada, no una attestation

La política compara el SHA declarado en CI con el SHA evaluado:

```python
comprobar(ci.get("head_sha") == result_sha,
          "ci_remoto_real_en_sha_resultante")
```

**Qué enseña:** una evidencia asociada a otro commit no debe aprobar la promoción.

**Límite:** esa comparación solo comprueba el JSON recibido. No demuestra que GitHub haya emitido el run, que los jobs existan ni que sus resultados no se hayan inventado. Para usarlo como gate se necesita un recolector autenticado o attestation verificable, nombres de jobs requeridos y relación criptográfica con el SHA exacto. Los valores de tokens y credenciales no deben entrar en el informe.

### 5. El ZIP se verifica antes de pensar en borrar

El creador de respaldos calcula hashes por archivo y exige manifiesto/CRC consistentes:

```python
rows.append({"path": name, "size": size, "sha256": sha})
...
verificar_inventario(temporary, expected_commit=source_commit)
os.replace(temporary, output_zip)
```

**Qué enseña:** la escritura temporal y la verificación previa reducen la posibilidad de dejar un archivo parcial con nombre de respaldo válido.

**Límite:** crear y verificar un archivo no demuestra que pueda restaurarse. Antes de retirar cualquier fuente o artefacto hay que implementar extracción segura, bloquear zip-slip/colisiones/symlinks, restaurar en staging y ejecutar smoke/build con hashes verificados. No se deben incluir perfiles, secretos ni datos del usuario.

## Temas prioritarios para la supervisión

### P0 — Marcadores de conflicto presentes en el HEAD revisado

La búsqueda de marcadores en el commit local `1e47121b` encuentra, entre otros, estos archivos:

```text
.github/workflows/ci.yml
.github/workflows/stm_def.yml
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd
TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/ConfigRed.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/RedP2PServicio.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs
```

Estos marcadores están guardados en el commit, no son solo el estado temporal del índice. Los de workflows pueden invalidar YAML; los de C#/GDScript pueden impedir build, análisis o exportación. Revisar y resolver por hunk, preservar ambas funciones cuando sean compatibles y añadir una prueba del escáner. No aceptar una simulación limpia como sustituto de limpiar el propio contenido.

### P1 — Confianza del túnel SSH y exposición pública

En `P2PTunnelManager.cs` y variantes se observa esta familia de opciones:

```csharp
"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ... -R 80:localhost:{0} serveo.net"
```

Al omitir validación de host, una suplantación del destino podría facilitar un intermediario. El túnel inverso también publica un servicio local por un proveedor tercero. Debatir fijación de claves, alcance exacto del servicio, consentimiento, expiración, límites por puerto y cierre efectivo. Se trata de un vector potencial, no de un ataque confirmado.

### P1 — Sondar URLs P2P desde el escritorio

`DescubrimientoP2P.ConsultarNodoAsync` acepta HTTP(S) y descarga la respuesta con `GetStringAsync`. Si la UI sondea enlaces no confiables, un enlace puede inducir solicitudes desde el equipo del usuario a servicios internos o loopback; el cuerpo no tiene un límite de tamaño explícito en el código observado. Revisar redirecciones, DNS/IP privadas y link-local, puertos, tamaño máximo, cancelación y si el sondeo es automático.

### P1 — Descubrimiento UDP no autenticado

`Red.gd` reconoce el prefijo `WOLDVIRTUAL_HOST` y toma IP/puerto del paquete como peer candidato. Un emisor en la LAN puede falsificar el anuncio. El descubrimiento debe iniciar una validación, no conceder identidad ni confianza; autenticar el handshake y confirmar la invitación antes de aceptar el peer.

### P1 — Versiones, pruebas y diferencias funcionales

- El informe del 16-12 declara que assets 2.9.12.3 se publicaron en el tag existente `v2.9.12.2`. Verificar tag, release y SHA de cada asset; no modificar retrospectivamente un tag publicado. Para nuevos binarios: tag nuevo, manifiesto, hashes y commit de origen.
- El conteo histórico del informe (327/4/8/75/2 para passed/failed/skipped/xfail/xpass) no se ha repetido en este documento. Obtener resultado actual por SHA y separar fallo funcional, entorno y prueba obsoleta.
- Probar el paquete Linux en una máquina Linux real. Documentar o cerrar la diferencia de capacidades con el servidor RPC 8545 y la cadena DAO.
- Mostrar por separado el contador DAO (`cuenta.json`/estaciones) y el estado/contador RPC 8545; son fuentes distintas.
- No borrar datos para “probar desde cero”: usar perfil sintético aislado.

### P2 — Procedencia histórica y limpieza

- La observación de Claude requiere auditoría, pero no es prueba humana ni evidencia reproducida. El plan local señala `b43a9f03` como documental y los commits `ec1e2ee1`/`010d1ee0` como relevantes para revisar el loader. Confirmar contenido, autoría/metadatos y rutas `opencode/`; no inferir compromiso de cuenta ni registrar valores secretos.
- `opencode/init` debe permanecer retirado o reconstruirse desde fuente revisable y hash publicado; una allowlist por hash no prueba que el contenido sea benigno.
- Reconciliar el conteo de 284 borrados del informe con el baseline y hashes exactos. El análisis local del plan empleó otra comparación (292 rutas; 241 bajo `LcshLucIA`, 234 byte-idénticas y 7 variantes de código). No autorizar limpieza hasta identificar el baseline, comparar cada hash y revisar las variantes.
- Separar cambios de calidad/seguridad de limpieza de duplicados y del trabajo §9 del 16-12.

## Preguntas para el debate

1. ¿Qué SHA de `DevDevinIA` y `DevChatGPTIA` debe ser el par oficial de revisión? ¿Quién confirma que coinciden con las refs remotas?
2. ¿Quién revisa cada marcador P0 y deja el razonamiento de cada resolución? ¿Qué archivos deben tratarse como código, workflow, documentación o vendorizado?
3. ¿Qué límites de seguridad son obligatorios antes de considerar el detector como gate de CI?
4. ¿Qué modelo de host keys, consentimiento y expiración debe usar el túnel SSH?
5. ¿El sondeo de invitaciones debe bloquear IP privadas por defecto? ¿Qué casos de LAN legítimos necesitan excepción explícita?
6. ¿Qué protocolo autentica los peers descubiertos por UDP?
7. ¿Qué SHA, workflow y jobs constituirán la evidencia CI aceptable? ¿Cómo se autenticará esa evidencia?
8. ¿Debe abordarse primero seguridad/calidad en una revisión separada de distribución, duplicados y limpieza?

## Propuesta de criterios antes de considerar la promoción

- [ ] Marcadores en YAML y código activo revisados y resueltos; los literales documentales quedan justificados.
- [ ] Simulación actual contra SHAs acordados y lista de solapamientos semánticos revisada manualmente.
- [ ] CI remoto real y pruebas focalizadas identificadas por SHA; se publican fallos y avisos, no solo el resumen verde.
- [ ] Túneles SSH, sondeo HTTP y beacon LAN tienen contrato de seguridad, límites y pruebas negativas.
- [ ] Procedencia de releases y hashes verificada; tags previos preservados.
- [ ] Restauración de respaldo probada antes de cualquier retirada de archivos.
- [ ] Dueños, orden y PR separado para limpieza, §9 del 16-12 y seguridad/calidad.

## Cómo participar

Comentar con el SHA revisado, archivo/hunk, comportamiento elegido, evidencia/prueba que lo respalda y riesgo residual. Si se discrepa, proponer la alternativa y su efecto sobre Windows, Linux, Godot, CI y distribución. Las observaciones de seguridad deben indicar si son un defecto reproducido o un riesgo potencial.

**La invitación es a revisar y debatir una eventual integración en la rama de supervisión `DevDevinIA`. No se ha realizado el merge.**

---

# English

## Invitation

Maintainers of `DevDevinIA` and `DevChatGPTIA` are invited to discuss a possible supervised integration. The key question is not only whether Git can combine the trees: reviewers should decide whether the integrated code preserves its security, networking, distribution, and diagnostic contracts, and whether the evidence is tied to the exact SHAs being reviewed.

The local `DevDevinIA` ref is an ancestor of `DevChatGPTIA`; Git reports 220 commits exclusive to the working branch. This describes the local refs inspected. It does not confirm that remote refs still point to those SHAs or that the code is correct. The current `HEAD` also contains conflict markers in workflows and source files. Discussion should start by reproducing those markers and reviewing each hunk before considering promotion.

## Reading the work as programmers

The workday added Python and C# subsystems for Git conflict simulation, marker detection, log parsing, provenance auditing, and backup ZIP verification. The architectural goal is for tools to observe and report, not to change branches or decide the meaning of a conflict by themselves.

### 1. Simulating a merge is not performing a merge

The Python simulator validates refs, resolves them to SHAs, and finds a merge base. It then compares changed paths and runs `git merge-tree` inside a temporary directory:

```python
base_sha, head_sha = _resolver_commit(repo, base), _resolver_commit(repo, head)
merge_base = _git(repo, ["merge-base", base_sha, head_sha], timeout=timeout)

with tempfile.TemporaryDirectory(prefix=".merge-audit-", dir=repo) as temporal:
    env["GIT_OBJECT_DIRECTORY"] = str(Path(temporal) / "objects")
    proceso = _git(repo, [*atributos, "merge-tree", "--write-tree",
                          "--messages", "-z", base_sha, head_sha],
                   timeout=timeout, env=env)
```

**What this teaches:** exact SHAs remove ambiguity from branch names that can move; a temporary directory isolates objects written by the simulation; `merge-tree` computes a content result without checking out files or moving refs.

**What it does not prove:** that the program compiles, that both behaviors are compatible, that workflows run, or that a remote ref matches the local one. Textually clean `overlaps` still need semantic review. The simulator must never turn those overlaps into automatic resolutions.

### 2. C# passes arguments as data, not as a shell command

The C# runner creates a process with `UseShellExecute=false` and adds each argument separately:

```csharp
var start = new ProcessStartInfo
{
    FileName = "git",
    WorkingDirectory = _repositoryRoot,
    UseShellExecute = false,
    RedirectStandardOutput = true,
    RedirectStandardError = true,
};
foreach (string argument in arguments)
    start.ArgumentList.Add(argument);
```

**What this teaches:** `ArgumentList` preserves argument boundaries and avoids interpolating user input into a shell string. The runner also bounds time and stdout/stderr size. Refs, environment variables, local configuration, and paths still need to be treated as untrusted input.

**Review question:** are limits and failure modes equivalent in Python and C#? Does a timeout, truncated output, or incomplete inventory block with a stable diagnostic code instead of looking clean?

### 3. A marker scanner must distinguish signal from noise

The Python scanner limits extensions and file sizes, and marks the result incomplete when it cannot inspect everything:

```python
if tamano > max_bytes_fichero:
    incompleto = True
    continue
...
if _MARCADORES.match(linea):
    hallazgos.append({"ruta": relativa, "linea": numero,
                      "marcador": linea[:7]})
```

**What this teaches:** limits prevent unbounded reads; `incompleto=True` must mean “not everything could be checked,” never “no conflicts.”

**Classification risk:** `<<<<<<<`, `=======`, and `>>>>>>>` can be literal examples in documentation. The same markers in executable YAML, C#, or GDScript are likely blockers. The scanner needs a path inventory and format-aware handling, with fixtures for both literal text and real conflicts.

### 4. Provenance evidence is input, not an attestation

The policy compares the CI-declared SHA with the SHA under review:

```python
comprobar(ci.get("head_sha") == result_sha,
          "ci_remoto_real_en_sha_resultante")
```

**What this teaches:** evidence for a different commit must not approve promotion.

**Limit:** this only checks the received JSON. It does not prove GitHub issued the run, that the jobs exist, or that their results were not fabricated. A promotion gate needs authenticated collection or a verifiable attestation, required job names, and a cryptographic relationship to the exact SHA. Tokens and credential values must never enter reports.

### 5. Verify the ZIP before considering deletion

The backup creator hashes each file and requires a consistent manifest/CRC:

```python
rows.append({"path": name, "size": size, "sha256": sha})
...
verificar_inventario(temporary, expected_commit=source_commit)
os.replace(temporary, output_zip)
```

**What this teaches:** writing to a temporary file and verifying before rename reduces the chance of leaving a partial file with a valid backup name.

**Limit:** creating and verifying an archive does not prove that it can be restored. Before removing any source or artifact, implement safe extraction, block zip-slip/collisions/symlinks, restore to staging, and run smoke/build checks against verified hashes. User profiles, secrets, and personal data must stay out.

## Priority topics for supervision

### P0 — Conflict markers in the reviewed HEAD

The marker search against local commit `1e47121b` finds, among others:

```text
.github/workflows/ci.yml
.github/workflows/stm_def.yml
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd
TLLDCD/src/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd
TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/ConfigRed.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/RedP2PServicio.cs
TLLDCD/src/VSC#/Visor3Ddesarrollo/Services/WebNodoService.cs
```

These markers are committed content, not merely a temporary index state. Workflow markers can invalidate YAML; C#/GDScript markers can prevent build, analysis, or export. Review and resolve each hunk, preserve both behaviors when compatible, and add scanner tests. A clean merge simulation is not a substitute for cleaning committed source.

### P1 — SSH tunnel trust and public exposure

`P2PTunnelManager.cs` and variants contain this family of options:

```csharp
"-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL ... -R 80:localhost:{0} serveo.net"
```

Without host checking, a spoofed destination could enable interception. A reverse tunnel also publishes a local service through a third-party provider. Discuss host-key pinning, exact service scope, consent, expiry, port restrictions, and reliable shutdown. This is a potential vector, not a confirmed attack.

### P1 — Probing P2P URLs from the desktop

`DescubrimientoP2P.ConsultarNodoAsync` accepts HTTP(S) and fetches the response with `GetStringAsync`. If the UI probes untrusted links, a link may induce requests from the user's machine to internal or loopback services; the observed code has no explicit response-size limit. Review redirects, private and link-local DNS/IPs, ports, maximum size, cancellation, and whether probing is automatic.

### P1 — Unauthenticated UDP discovery

`Red.gd` recognizes the `WOLDVIRTUAL_HOST` prefix and takes the packet's IP/port as a candidate peer. A LAN sender can forge this announcement. Discovery should start validation, not grant identity or trust; authenticate the handshake and verify the invitation before accepting the peer.

### P1 — Versions, tests, and feature differences

- The 2026-12-16 report says 2.9.12.3 assets were published under existing tag `v2.9.12.2`. Verify the tag, release, and each asset SHA; do not mutate a published tag retrospectively. Future binaries need a new tag, manifest, hashes, and source commit.
- The historical report's test counts (327/4/8/75/2 passed/failed/skipped/xfail/xpass) were not rerun for this document. Obtain current results by SHA and classify code, environment, and stale-test failures.
- Test the Linux package on real Linux. Document or close the feature difference between the local RPC service 8545 and the DAO chain.
- Report the DAO counter (`cuenta.json`/DAO stations) separately from the RPC 8545 status/counter; these are different data sources.
- Do not delete data to “test from zero”; use an isolated synthetic profile.

### P2 — Historical provenance and cleanup

- Claude's observation warrants an audit, but is not a human review or reproduced evidence. The local plan identifies `b43a9f03` as documentation-only and `ec1e2ee1`/`010d1ee0` as loader-related commits. Verify contents, author metadata, and `opencode/` paths; do not infer account compromise or record secret values.
- Keep `opencode/init` removed or rebuild it from reviewable source with a published hash; a hash allowlist does not prove benign behavior.
- Reconcile the report's 284 deletions against the exact baseline and hashes. The local analysis in the plan used a different comparison (292 paths; 241 under `LcshLucIA`, 234 byte-identical and 7 code variants). Identify the baseline, compare every hash, and review variants before authorizing cleanup.
- Separate quality/security changes from duplicate cleanup and §9 of the 2026-12-16 work.

## Questions for debate

1. Which `DevDevinIA` and `DevChatGPTIA` SHAs are the official review pair? Who confirms they match remote refs?
2. Who reviews each P0 marker and records the resolution rationale? Which paths are code, workflows, documentation, or vendored content?
3. Which safety limits are mandatory before treating the detector as a CI gate?
4. What host-key, consent, and expiry model should SSH tunnels use?
5. Should invitation probing block private IPs by default? Which legitimate LAN scenarios require an explicit exception?
6. What protocol authenticates peers discovered through UDP?
7. Which SHA, workflow, and required jobs make CI evidence acceptable? How is that evidence authenticated?
8. Should security/quality be reviewed separately from distribution, duplicate cleanup, and archival work?

## Proposed criteria before promotion is considered

- [ ] Markers in YAML and active code are reviewed/resolved; literal documentation examples are justified.
- [ ] Current simulation against the agreed SHAs and manual review of semantic overlaps are recorded.
- [ ] Real remote CI and focused tests are identified by SHA; failures and warnings are shown, not hidden behind a green summary.
- [ ] SSH tunnels, HTTP probing, and LAN beacons have security contracts, limits, and negative tests.
- [ ] Release provenance and hashes are verified; previous tags remain unchanged.
- [ ] Backup restoration is proven before any files are removed.
- [ ] Owners, order, and separate PRs are agreed for cleanup, 2026-12-16 §9, and security/quality.

## How to participate

Comment with the reviewed SHA, file/hunk, chosen behavior, supporting evidence/test, and residual risk. If you disagree, propose the alternative and its effects on Windows, Linux, Godot, CI, and distribution. Security comments should say whether the issue is reproduced or only a potential risk.

**This is an invitation to review and debate a possible integration into the supervision branch `DevDevinIA`. No merge has been performed.**

