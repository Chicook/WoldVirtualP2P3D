# Plan único de desarrollo y consolidación — WoldVirtualP2P3D / DevDAO

**Fecha:** 10 de diciembre de 2026
**Rama de trabajo:** `DevDAO`
**SHA de partida local:** `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`
**Alcance:** análisis y propuesta para aprobación comunitaria. Este documento no autoriza fusiones, cierres de debates, publicación ni mutaciones de ramas.

> **Límite de evidencia.** Se inspeccionó el repositorio local disponible, su HEAD y refs locales. No se consultó GitHub ni se ejecutaron workflows, suites de test, túneles o pruebas en tres PCs. Por tanto los números de PR, comentarios, checks remotos y resultados aportados en el texto de encargo quedan **[NO VERIFICADO]** salvo que se indique evidencia Git local. No convertir afirmaciones de las ramas en resultados comprobados.

## 1. Resumen ejecutivo

1. El árbol está en `DevDAO`, limpio al comenzar, en `a9ec0e1` (20-nov-2026).
2. Las nueve ramas de origen/destino existen localmente; sus SHAs quedan registrados en §3.
3. Los PRs/debates, su apertura y sus checks en GitHub son **[NO VERIFICADO]**; no hubo acceso a GitHub.
4. Los recuentos locales muestran divergencia e integraciones duplicadas; véase §3.
5. `.dev` es el área intencional de dependencias y herramientas, orquestada por `gestor_entorno.py` y `modulos/`. Allí se centraliza la fuente de workflows; el gestor puede exportarlos a la raíz para GitHub Actions y centralizarlos después. La ejecución remota efectiva sigue [NO VERIFICADO].
6. Cloudflare documenta Quick Tunnels como preview HTTP temporal; no se deben usar como relay TCP P2P. Persistencia, autenticación e implementación local siguen sin pruebas de ejecución.
7. Recomendación: consenso primero; consolidar después en DevDAO por puertas de seguridad, CI real y pruebas de red observables.
8. No se cambió ninguna rama distinta de DevDAO, no se borró ninguna rama y no se cerró debate alguno.

## 2. Tabla de debates

Los títulos y métricas siguientes proceden del texto proporcionado por el usuario; estado remoto = **[NO VERIFICADO]**. “Reportado” no equivale a ejecutado o reproducido.

| Rama origen → destino | Estado | Tests reportados (evidencia) | Riesgo |
|---|---|---|---|
| DevCursorIA → DevDAO (#204 indicado) | Debate abierto/no fusionar según encargo; remoto [NO VERIFICADO] | 51 C#; pytest 153 passed / 64 skipped / 12 xfailed; CI no ejecutado, 484,55 MiB reportados [NO VERIFICADO] | Alto: CI, skips, PCK, bóveda heredada |
| DevCursorIA → DevTraeIA | Relación fast-forward indicada; PR/debate [NO VERIFICADO] | No cifra de suite atribuida aquí [NO VERIFICADO] | Alto: validación multi-PC, referencia de 6.000 archivos y política de host |
| DevDevinIA → DevCursorIA | Merge preparado indicado; no se ejecutó aquí | Métricas no aportadas verificables [NO VERIFICADO] | Crítico: split-brain, sonda HTTP/WebSocket, falta validación 3 PC |
| DevTraeIA → DevDevinIA | 20 ahead / 1 behind reportado; remoto [NO VERIFICADO] | 85 xUnit; 107 fallos pytest “preexistentes” [NO VERIFICADO] | Alto: fallos existentes y criterios de aceptación |
| DevQoderIA → DevOpenCodeIA | Merge 138b3a3c indicado; remoto [NO VERIFICADO] | 242 passed / 10 skipped / 86 xfailed [NO VERIFICADO] | Alto: CI, skips/xfails, revisión de seguridad |
| DevOpenCodeIA → DevDevinIA | Rebase/force-push indicado; remoto [NO VERIFICADO] | 76 tests [NO VERIFICADO] | Alto: reescritura histórica y compatibilidad |
| DevQoderIA → DevDeepSeekHarnessIA | Fast-forward remoto indicado; [NO VERIFICADO] | 216 passed / 16 skipped / 81 xfailed [NO VERIFICADO] | Alto: política de workflows y destino duplicado |
| DevChatGPTIA → DevDAO | Debate del 30-nov indicado; remoto [NO VERIFICADO] | No cifra atribuida [NO VERIFICADO] | Alto: OTA fail-closed, CI solo en .dev, Python estricto |
| DevAntigravityIDEIA → DevChatGPTIA | Debate/PR probablemente #148, según encargo; [NO VERIFICADO] | No cifra atribuida [NO VERIFICADO] | Alto: rollback OTA, puerto 9875, URL por sesión |

## 3. Grafo y referencias entre ramas

### 3.1 Referencias locales en este checkout

SHAs completos de las refs locales al redactar:

| Rama | SHA |
|---|---|
| DevDAO (punto de partida) | `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c` |
| DevCursorIA | `7577d419cf08ff1115bcfa7c2428aca407d3b5f2` |
| DevTraeIA | `85ca38a2885ebaae89e9427ece6d23c51a35ef4b` |
| DevDevinIA | `b564128c0d032031ebc20f7d97dd3c04bb806831` |
| DevQoderIA | `fbc1293817b91dc7f1bf5b90c5c2f4c21becc989` |
| DevOpenCodeIA | `d9b14d786ef4a27db6ae44fd04fa40fd4df71f7e` |
| DevDeepSeekHarnessIA | `ef014e6dbe1fd8c0eb3f9e9ec8ae71f2f592eafa` |
| DevChatGPTIA | `4b0e2cadb8367971e8a1de48280a4a44e82afc09` |
| DevAntigravityIDEIA | `a48149a8a9bc2abecf1601b634f6a9bc8b49875f` |

Las refs locales no son prueba de que coincidan con el remoto ni con los hashes mencionados en debates.

### 3.2 Relaciones observadas con Git local

Se ejecutaron `git merge-base --is-ancestor` y `git rev-list --left-right --count A...B`:

- `DevCursorIA` es ancestro de `DevTraeIA`; `DevCursorIA...DevTraeIA = 45/0` (45 commits exclusivos del lado Trae).
- `DevDAO...DevCursorIA = 24/68`: Cursor tiene 68 commits que DevDAO no contiene y DevDAO tiene 24 que Cursor no contiene.
- `DevDAO...DevChatGPTIA = 1/44`.
- `DevQoderIA...DevOpenCodeIA = 1/44`.
- `DevQoderIA...DevDeepSeekHarnessIA = 134/0`.
- `DevTraeIA...DevDevinIA = 37/39`.

Las cifras son relativas a las refs locales capturadas, no a GitHub. El texto indica además relaciones Devin → Cursor, Trae → Devin y OpenCode → Devin que no se dan por confirmadas sin comparar sus commits concretos.

**Grafo indicado para revisión:** Cursor → DAO (#204); Cursor → Trae → Devin; Devin → Cursor (merge preparado: posible ciclo de propuesta); Qoder → OpenCode → Devin y Qoder → DeepSeek (dos destinos); Antigravity → ChatGPT → DAO. Mantener ambas rutas Qoder en revisión sin integrar ambas automáticamente.

## 4. Matriz de contradicciones

| Tema | Ramas implicadas | Verificado / no verificado | Resolución recomendada |
|---|---|---|---|
| `session.py` / EtherHiding / `transport.py` | Cursor, DeepSeek, OpenCode, Qoder, DevDAO | DevDAO contiene `STM_HRTS/STM_DEF/utils/session.py` y `transport.py` en HEAD (árbol Git); funcionalidad, stub/dropper e historial: [NO VERIFICADO] | Inspección estática y dinámica aislada; retirar código malicioso y referencias/imports activos. Conservar evidencia forense bajo acceso restringido. Rotar secretos solo si el análisis confirma exposición; revisar historial y credenciales sin reescribir ramas |
| Ubicación de CI | Cursor, Qoder, OpenCode, DeepSeek, ChatGPT, Antigravity | DevDAO mantiene workflows fuente en `.dev/.github/workflows/`; `gestor_entorno.py github desplegar-ci` puede exportarlos a raíz. En HEAD no hay exportación raíz activa; la ruta reutilizable indicada por el workflow debe validarse en el bundle exportado. Runs remotos [NO VERIFICADO] | Conservar `.dev` como fuente canónica; revisar `modulos/entorno.py` y `sincronizar_github_workflows`, exportar mediante el gestor, validar el resultado raíz y comprobar que el modo de centralización no destruya una copia requerida para CI |
| Ciclo cloudflared y trycloudflare | Trae, Qoder, OpenCode, Devin/Cursor, Antigravity | DevDAO rastrea `RedP2P/P2PTunnelManager.cs`, `TunnelProcessRegistry.cs`, `P2PTunnelSupervisor.cs`, `EphemeralTunnelRunner.cs` y `Servidor/Modulos/Tuneles/TunnelModule.cs`; ejecución local [NO VERIFICADA]. Documentación oficial: Quick Tunnels exponen servicio HTTP temporal; TCP arbitrario requiere hostname/túnel configurado y `cloudflared` en cliente/servidor [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [Arbitrary TCP](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/non-http/cloudflared-authentication/arbitrary-tcp/) | Separar preview HTTP `trycloudflare` del transporte P2P TCP/SSH. No basar relay TCP en Quick Tunnel. Usar hostname estable con Access y cliente `cloudflared`, o evaluar alternativa P2P; comprobar autenticación, duración y reconexión |
| Puerto/servicio publicado por LucIA | DevDAO, Devin/Cursor y ramas con túnel | `P2PTunnelManager` por defecto usa 7890 y publica `http://127.0.0.1:{port}` mediante Quick Tunnel. `LucIAValidacionManager` instancia ese gestor con 8545 y comenta WebNodo; `bksvcb_net.py` identifica 8545 como API HTTP de blockchain. La misma clase crea otro túnel a 8766; no se localizó listener 8766 en el árbol consultado. El WebSocket del visor aparece comprobado en 8911. Evidencia estática; conectividad real [NO VERIFICADA] | No publicar puertos por comentario/número supuesto. Descubrir listener propietario, protocolo y ruta de salud en runtime; asignar endpoint por servicio (WebNodo HTTP, WebSocket de visor, API blockchain) y rechazar la activación si no coincide el protocolo esperado |
| URL invitación y carga de islas | lucIA, visor3D | [NO VERIFICADO] como implementación de descubrimiento | Registro firmado con TTL, audiencia/sesión, revocación y anti-replay; descubrimiento automático con fallback manual. No tratar URL como secreto suficiente |
| Relay PC1→PC2→PC3 | varias | [NO VERIFICADO] | Modelo explícito de topología, rutas, expiración y reelección con epoch/quórum; evitar promoción concurrente y split-brain |
| Caché/persistencia de islas | varias | [NO VERIFICADO] | Réplica local versionada por eventos/deltas, IDs idempotentes, checksum, tombstones y política de conflictos. Garantizar navegación offline con prueba de desconexión |
| Último usuario y backup horario | lucIA | Requisito deseado; implementación [NO VERIFICADO] | Lease/heartbeat con expiración; mantener nodos con usuarios activos ≥1; backup atómico horario y final al llegar a cero, con retención y restauración probada |
| HttpClient centralizado vs Factory | Trae, OpenCode | [NO VERIFICADO] comparativa de ramas | Elegir un cliente tipado/centralizado mediante DI, política de timeout y resiliencia; evitar dobles pools |
| PoP ECDSA vs STM_PRESENCIA | Trae, Qoder | [NO VERIFICADO] | Una especificación de firma y claims; validar claves, nonce, expiración, audience y revocación. Una implementación de referencia y vectores compartidos |
| IPC seguro | Trae, OpenCode, Qoder | [NO VERIFICADO] | Un protocolo versionado con ACL de usuario/pipe, nonce, tamaño máximo, autenticación mutua local y rechazo por defecto |
| MainWindow parciales vs restauración | OpenCode, Qoder, Antigravity | [NO VERIFICADO] por ramas; existen varios MainWindow históricos en DevDAO | Mantener parciales por responsabilidad, constructor fino y pruebas de navegación; no reintegrar lógica en archivo monolítico |
| `mainLCSTM.py`: LCsistema vs LcStm/9875 | ChatGPT, Antigravity | [NO VERIFICADO] | Definir interfaz y puerto configurable, compatibilidad temporal documentada y prueba de contrato; eliminar alias solo tras migración |
| Versiones 2.9.5 vs 2.9.6 | Cursor, Antigravity | [NO VERIFICADO] | Una fuente única versionada y validación de consistencia de DLL, README, artefactos y protocolo |
| Métricas/skip/xfail | todas | Todas las cifras del encargo [NO VERIFICADO] | Inventario de colecciones, razones y dueños de skip/xfail; tendencia y baseline por commit; fallos preexistentes no eximen de puerta roja |
| Rebase/force-push | OpenCode, DeepSeek | relatos [NO VERIFICADO]; historia local comparada arriba | Ramas de debate inmutables; consolidación en rama DevDAO mediante merge no fast-forward después del consenso; prohibir force push a ramas protegidas |
| Qoder con dos destinos | Qoder → OpenCode y DeepSeek | La divergencia local prueba dos líneas distintas, no que ambos PR estén abiertos | Un único conjunto de cambios fuente; evaluar commits/cherry-pick selectivo solo tras consenso y registrar destino elegido |
| `CopiaDeReferencia` (~6.000 archivos) | Antigravity, Cursor | [NO VERIFICADO] tamaño/estado exacto | No versionar copia derivada sin manifiesto; medir tamaño, licencia y reproducibilidad; usar LFS/artefactos si se aprueba |
| IDs D1–D7 repetidos | todas | Presente como riesgo documental en el encargo | Prefijos permanentes por rama: Cursor-D3, ChatGPT-D1, OpenCode-D2, Antigravity-D1, etc. |

## 5. Errores y riesgos priorizados

| Severidad | Riesgo / causa raíz | Debates afectados | Evidencia / estado |
|---|---|---|---|
| Crítico | Exposición de código o credenciales por dropper/historial no revisado; secretos reutilizados | Cursor, Qoder, OpenCode, DeepSeek, #204 | Módulos presentes en DevDAO; dropper e historial completos [NO VERIFICADO] |
| Crítico | Pérdida/divergencia de islas al caer PC1/PC2; ausencia de réplica con consistencia y elección segura | Trae, Devin/Cursor, Antigravity, ChatGPT | Requisito pendiente; implementación [NO VERIFICADO] |
| Crítico | Instancias no enlazan islas por URL de túnel sin descubrimiento/propagación automática | Trae, Qoder, OpenCode, Devin/Cursor, Antigravity | Diseño solicitado; ejecución [NO VERIFICADO] |
| Crítico | Quick Tunnel `trycloudflare` no es el transporte general para relay TCP; el plan original mezcla URL temporal HTTP con `access tcp` y protocolo persistente | Todas las ramas de túneles | Cloudflare documenta Quick Tunnels como HTTP temporal, sin SLA, con hostname cambiante, límite de 200 solicitudes en vuelo y sin SSE; el URL puede ser público. TCP arbitrario requiere configuración Access/domain y cliente `cloudflared` ([docs](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [TCP](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/non-http/cloudflared-authentication/arbitrary-tcp/)) |
| Crítico | El túnel de LucIA etiqueta el puerto 8545 como WebNodo aunque el código Python lo asigna a la API HTTP de blockchain; un segundo túnel apunta a 8766 sin listener localizado | DevDAO, Cursor/Devin y debates de propagación | `LucIAValidacionManager.cs`, `P2PTunnelManager.cs`, `bksvcb_net.py`; correlación estática, no prueba de ejecución |
| Alto | Fuga de procesos `cloudflared.exe` por cierres no supervisados o hijos huérfanos | Todas las implementaciones de túnel | Hay TunnelProcessRegistry en árbol; garantía efectiva [NO VERIFICADO] |
| Alto | Túneles efímeros aislados por exponer solo localhost del nodo | Topología PC1→PC2→PC3 | Inherente al diseño descrito; relay aún no verificado |
| Alto | Split-brain/promoción simultánea sin fencing/epoch | Devin, Cursor, Trae | Riesgo descrito; pruebas [NO VERIFICADO] |
| Alto | CI no ejecutado/ubicado en subárbol, sin gate obligatorio | Todos | CI local bajo `.dev/.github`; checks remotos [NO VERIFICADO] |
| Alto | IPC/PoP duplicados y protocolos incompatibles | Trae, Qoder, OpenCode | [NO VERIFICADO] |
| Alto | OTA/artefacto publicado sin CI verde o rollback probado | ChatGPT, Antigravity, Cursor | [NO VERIFICADO] |
| Medio | Test suites no comparables y xfail/skip encubren deriva | Todos | Métricas solo autoinformadas |
| Medio | Versiones divergentes, PCK sobredimensionado y copia pesada | Cursor, Antigravity | [NO VERIFICADO] |
| Bajo | Colisión de IDs de decisión y documentación vieja/desalineada | Todos | Antigüedad visible en documentos existentes |

## 6. Orden de consolidación recomendado en DevDAO (solo tras consenso)

1. Congelar y respaldar (Fase 0); preservar refs y PRs.
2. Elegir un único baseline mediante comparación de cambios, no por el conteo de tests reportado.
3. Incorporar primero correcciones de seguridad verificables; bloquear secretos expuestos y eliminar carga activa de dropper.
4. Unificar CI, versión y rutas; obtener primer run verde real y reproducible.
5. Unificar IPC y presencia con especificación/vector de pruebas común.
6. Separar preview HTTP efímero `trycloudflare` del canal P2P TCP autenticado. Validar opción Access con hostname configurado (o alternativa) en dos nodos; después relay 3 nodos. Quick Tunnel no se considera disponible para producción ni para TCP arbitrario.
7. Implementar réplica local de islas y recuperación offline; solo entonces promoción y ciclo de vida autónomo.
8. OTA, PCK y artefactos al final, con rollback ensayado. No reexportar ni publicar antes de CI verde.
9. Cerrar debates obsoletos únicamente con aprobación comunitaria; conservar las refs históricas.

No se recomienda integrar ramas completas de forma automática. Qoder tiene dos destinos y varias ramas comparten commits; seleccionar cambios atómicos y conservar procedencia.

## 7. Plan por fases posterior al consenso

### Fase 0 — Congelación operativa, preservación y punto de restauración

**Tareas**
- Mantener las ramas enumeradas en §3 intactas: prohibido borrar, renombrar, rebasear, fusionar, hacer commit o force-push en ellas. Solo lectura para auditoría (`git log`, `git diff`, `git show`, consulta de PR).
- Solicitar a mantenedores detener aportes no consensuados en los nueve debates sin cerrarlos. Este documento no envía avisos ni cambia estado remoto.
- Registrar HEAD DevDAO y los SHAs de ramas de §3; antes de trabajo futuro, actualizar inventario de refs remotas.
- Tras autorización comunitaria para preparación técnica, generar bundle completo (`git bundle create … --all`) y verificarlo (`git bundle verify`). No se generó en esta tarea.
- Documentar el tag de restauración sugerido `devdao-preconsolidacion-20261210` apuntando al SHA de partida; no crear el tag en este turno.
- Bloqueo: ningún merge a DevDAO ni a otra rama hasta consenso explícito.

**Responsable sugerido:** Release Manager + mantenedores de ramas.
**Aceptación:** inventario firmado de refs; bundle verificado; procedimiento de restauración ensayado; debates abiertos; acta de consenso registrada.
**Riesgos:** refs remotas cambien mientras se toma snapshot.
**Rollback:** restaurar desde bundle y tag, sin sobrescribir ramas de debate.
**Checklist**
- [ ] Congelación anunciada y confirmada por mantenedores.
- [ ] SHA DevDAO y ramas capturados.
- [ ] Bundle completo verificado.
- [ ] Tag DevDAO de restauración creado tras autorización.
- [ ] Cero merges antes del consenso.

### Fase 1 — Estabilización

**Tareas:** preservar `.dev` como raíz de dependencias/herramientas y fuente de workflows; auditar `.dev/gestor_entorno.py`, `.dev/modulos/__init__.py`, `rutas.py`, `entorno.py`, `dependencias.py` y `seguridad_entorno.py`. **Implementado en el árbol de trabajo DevDAO:** comparación de contenidos ante divergencias, exportación que informa obsoletos sin absorberlos, no sobrescritura silenciosa y centralización sin borrado recursivo; cuatro pruebas aisladas pasaron. También se añadió a `RedP2P/P2PTunnelManager.cs` una sonda de servicio previa al túnel, slots PID parametrizables y orden idempotente para no barrer el proceso activo; `LucIAValidacionManager.cs` usa el puerto dinámico de `App.WebNodo`, valida el portal HTTP y asigna slots distintos al WebNodo y al endpoint DAO. Esto es cambio local sin commit y no implica CI/build verde. Pendiente compilar, validar el destino `8766` real, verificar YAML/referencias sobre staging temporal y resolver publicación raíz reproducible. GitHub debe recibir los workflows antes de descubrirlos; un job no puede instalar su archivo inicial. Auditar además `P2PTunnelSupervisor.cs`, `TunnelProcessRegistry.cs`, `p2pipfsCS/EphemeralTunnelRunner.cs` y los listeners en `Servidor/Modulos/Tuneles/`; definir fuente única de versión. No convertir la exportación en segunda fuente de verdad.
**Responsable:** mantenedor CI + responsable de red + Release Manager.
**Aceptación:** workflow corre en GitHub sobre DevDAO y resulta verde; cobertura y exclusiones documentadas; versión de código/artefactos consistente; chequeo de puerto/protocolo comprobable.
**Riesgos:** workflow duplicado o rutas que omitan subsistemas.
**Rollback:** revertir solo el cambio en DevDAO y conservar logs/artefactos.
**Checklist**
- [x] Sincronizador `.dev` endurecido con cuatro pruebas aisladas y `git diff --check` limpio.
- [ ] Sonda local y slots separados de túnel: implementación en el árbol; pendiente build y revisión de protocolo/ciclo de proceso.
- [ ] `.dev` validado como fuente canónica; publicación a raíz previa y reproducible; sin workflows obsoletos ni pérdida de archivos de `.github`; referencias presentes/parseables durante CI.
- [ ] CI remoto ejecutado, no inferido.
- [ ] Inventario de tests y skips publicado.
- [ ] Versión única definida.
- [ ] Auditoría estática y revisión de protocolo de túneles terminada.

### Fase 2 — Seguridad

**Tareas:** revisar `STM_HRTS/STM_DEF/utils/session.py`, `transport.py`, imports y Git history; inspección antimalware en entorno aislado; evaluar credenciales y rotarlas si hay exposición; adoptar AEAD autenticado en lugar de XOR como protección criptográfica; definir PoP e IPC común; resolver escudo `STM_DEF` con correcciones reales, nunca allowlist para forzar verde.
**Responsable:** seguridad + mantenedores Python/C#.
**Aceptación:** revisión firmada, import graph limpio, secretos rotados cuando proceda, vectores de interoperabilidad y pruebas negativas.
**Riesgos:** falso positivo o evidencia histórica sensible.
**Rollback:** revertir la implementación en DevDAO; credenciales revocadas no se restauran.
**Checklist**
- [ ] Código e historial revisados.
- [ ] Secretos clasificados y acciones registradas.
- [ ] IPC/PoP versionados.
- [ ] Escudo pasa sin silenciar hallazgos.

### Fase 3 — Red P2P, túneles efímeros y persistencia de lucIA

**Tareas**
- Definir interfaces separadas: (A) Quick Tunnel temporal solo para preview HTTP; (B) transporte P2P con protocolo TCP/SSH aprobado, hostname configurado, Access/credenciales de servicio o alternativa. La documentación de Cloudflare establece que Quick Tunnels exponen un servicio HTTP temporal y son para desarrollo; no tienen SLA, el hostname cambia al reiniciar y el acceso por URL puede ser público. El TCP arbitrario requiere cuenta/dominio, túnel configurado y `cloudflared` en cliente y servidor. Para flujos largos Cloudflare recomienda Client-to-Tunnel; validar que sirve al caso de juego antes de adoptarlo. Referencias: [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [Arbitrary TCP](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/non-http/cloudflared-authentication/arbitrary-tcp/), [protocolos](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/protocols/).
- Definir interfaz de proceso cloudflared: ruta del binario, argumentos por protocolo, captura stdout/stderr, timeout de arranque, validación de URL y estado DNS/listening, cancelación y espera de salida.
- Resolver el mapeo 8545/8766/7890/8911 antes de abrir túneles: 8545 está documentado como API HTTP blockchain; 7890 es el default del gestor/API P2P; 8911 se consulta como WebSocket local; 8766 no tiene listener localizado en el árbol analizado. Validar puerto, protocolo y proceso dueño en runtime; si no coincide, fail-closed y no emitir URL.
- PC1 publica endpoint TCP solo mediante transporte aprobado y con hostname/Access; Quick Tunnel HTTP queda únicamente para preview. El registro de invitación debe usar token firmado, TTL, audiencia, nonce y revocación; URL pública no equivale a autenticación Zero Trust.
- PC2 conecta como cliente mediante modo compatible con el protocolo real; si expone relay para PC3, documentar salto, límites, ACL, cuotas, cifrado y reconexión. Confirmar con PoC que `access tcp` corresponde a la topología y al patrón de conexión larga; separar el cliente Access del Quick Tunnel HTTP.
- Mantener registro de procesos por PID/árbol de procesos y job object; en cierre normal, cancelación, crash recovery y logout, terminar hijos propios y verificar ausencia de huérfanos.
- Descubrimiento en lucIA con API local autenticada para visor3D; fallback manual con validación y expiración.
- Réplica de isla/assets por eventos versionados; sincronización de deltas idempotentes y almacenamiento local verificable.
- Último usuario: contador basado en leases/heartbeats; nodos con usuarios activos ≥1 siguen vivos. Backup consistente cada hora y al cierre final; restauración probada.
- Protocolo hello/proto P-01…P-08, prevención de split-brain por epoch/fencing; sonda WebSocket real.
- Validación en laboratorio de tres PCs: PC1 host, PC2 relay, PC3 superviviente; apagar PC1 y PC2 y verificar lectura local de ambas islas.

**Rutas candidatas:** `VSC#/Visor3Ddesarrollo/RedP2P/`, `VSC#/Visor3Ddesarrollo/p2pipfsCS/`, `VSC#/Visor3Ddesarrollo/Servidor/Modulos/Tuneles/`, `STMGNRL/SistemaGeneral/mainLCSTM.py`, módulos de persistencia de islas bajo `MTBGT/WoldVirtualP2P3D/`. Confirmar ruta canónica durante implementación; no duplicar en carpetas de versiones antiguas.
**Responsable:** líder P2P + responsable lucIA + QA de red.
**Aceptación:** sesiones autenticadas y expirables; PC3 conserva islas offline; reconexión y elección sin split-brain; cero procesos huérfanos tras pruebas; backup horario/restauración pasa.
**Riesgos:** consistencia eventual, permisos de túnel y exposición de servicios locales.
**Rollback:** feature flag de topología nueva a modo single-host; conservar snapshots y logs de sesión.
**Checklist**
- [ ] Listener, proceso dueño y protocolo detectados antes de túnel; asignación 8545/8766/7890/8911 resuelta; Quick Tunnel restringido a preview HTTP.
- [ ] URL registrada/resuelta con PoP y TTL.
- [ ] Relay PC1→PC2→PC3 con reconexión y fencing.
- [ ] Terminación de procesos probada en salida normal y abrupta.
- [ ] Réplica offline de ambas islas comprobada.
- [ ] Backup horario y último usuario validados.
- [ ] Protocolo hello y ensayo de 3 PCs completados.

### Fase 4 — Artefactos

**Tareas:** medir PCK y dependencias; estudiar partición hacia objetivo aproximado 250 MiB sin pérdida; auditar `CopiaDeReferencia` (tamaño, licencia, necesidad, reproducibilidad); probar OTA con rollback y firma. No reexportar PCK ni publicar mientras CI no esté verde.
**Responsable:** Release Manager + Godot/build engineer.
**Aceptación:** CI verde, artefactos con hashes reproducibles, rollback OTA probado y tamaño dentro del límite aprobado.
**Riesgos:** incompatibilidad de recursos/versiones.
**Rollback:** conservar artefacto previo firmado y ruta de reversión.
**Checklist**
- [ ] Inventario y tamaño de artefactos.
- [ ] Política de referencia votada.
- [ ] Reexportación solo tras CI verde.
- [ ] Rollback OTA ensayado.

### Fase 5 — Consolidación y cierre gobernado

**Tareas:** integrar cambios aprobados exclusivamente en DevDAO en unidades revisables; ejecutar suites completas; resolver skips/xfails con propietario y fecha de vencimiento; publicar matriz de trazabilidad y notas de versión; solicitar voto/cierre a la comunidad sin borrar ramas históricas.
**Responsable:** integrador DevDAO + QA + comunidad.
**Aceptación:** CI requerido verde, criterios de cada debate cubiertos y acta de aprobación; historial de ramas preservado.
**Riesgos:** regresiones al resolver conflictos o diferencias de ambiente.
**Rollback:** revert de commits de consolidación en DevDAO; bundle/tag de Fase 0.
**Checklist**
- [ ] Cada decisión votada y prefijada por rama.
- [ ] Suites y checks reproducibles.
- [ ] Skips/xfails explicados o retirados.
- [ ] Comunidad aprueba y solo entonces se cierran debates elegibles.
- [ ] Ramas históricas intactas.

## 8. Estrategia anti-conflictos

- **Política:** ramas de debate congeladas y de solo lectura durante auditoría; preservación sin borrado; desarrollo de consolidación únicamente en DevDAO después del consenso; no merges antes del voto.
- **Integración:** evitar rebase/force-push de ramas compartidas. Tras consenso, merge no fast-forward en DevDAO por conjunto lógico, con procedencia y revisión. Cherry-pick solo para aislar cambios y con SHA documentado.
- **Plantilla de PR:** objetivo; decisión/ID prefijado; rama y SHA fuente; archivos/cambios; amenaza/riesgo; test plan y logs; skips/xfails; rollback; evidencia de consenso; checklist de artefactos.
- **CODEOWNERS:** exigir propietario de Python, C#/WPF, red/seguridad y release por rutas; establecerlo en DevDAO tras decisión de mantenedores.
- **Protecciones:** impedir force-push/borrado en ramas protegidas; requerir CI remoto, review de CODEOWNERS y conversación resuelta; bloquear merge por checks faltantes.
- **Conflictos:** resolver por módulo/contrato; evitar integrar dos implementaciones de PoP, IPC, HttpClient o túneles; registrar ADR y pruebas de contrato.

## 9. Decisiones para votación comunitaria

| ID propuesto | Pregunta y recomendación | Pros | Contras |
|---|---|---|---|
| Cursor-D3 | Partir PCK si supera límite acordado (objetivo ~250 MiB) | descargas y releases manejables | mayor complejidad de montaje/versionado |
| Cursor-D5 | Resolver SMTPLC mediante ADR con política explícita y evidencia; no relajar controles por conveniencia | previsibilidad y auditoría | posible fricción de usuario |
| Cursor-D8 | Ledger con esquema versionado, append-only y protección de integridad | trazabilidad | almacenamiento/migración |
| Cursor-VAULT-01 (ID original [NO VERIFICADO]) | Flag heredado vs AEAD: AEAD autenticado; flag solo configura compatibilidad, nunca cifra | confidencialidad e integridad | migración y compatibilidad |
| Cursor-SESSION-HIST | Retirar ejecución/import activo del dropper; preservar evidencia histórica inaccesible al runtime | reduce riesgo actual | no elimina riesgo de secretos expuestos en historial |
| OpenCode-HISTORY-01 | No rebase compartido; consolidar con merge auditado tras consenso | conserva trazabilidad | historia menos lineal |
| Cursor-REFERENCE-01 / Antigravity-REFERENCE-01 | No incorporar `CopiaDeReferencia` (~6.000 archivos reportados) sin necesidad, licencia y manifiesto | repo manejable y reproducible | referencias pueden requerir proceso adicional |
| Qoder-P-01…P-08 | Someter cada campo/compatibilidad del protocolo `hello/proto` a votación separada | decisiones explícitas y negociables | coste de revisión |
| Qoder-FLAG-01…03 | El inventario menciona tres decisiones `⚑`, pero no incluye su contenido: recuperar texto/diff original y votar cada una sin inferir su significado | evita decisiones inventadas | requiere recopilar el material original antes de votar |
| ChatGPT-D1…D7 | El inventario solo aporta IDs, no el texto de las siete preguntas; recuperar debate y proponer una papeleta individual para cada ID | conserva trazabilidad y evita colisiones | bloquea voto informado hasta recuperar fuente |
| Antigravity-D1…D7 | El inventario solo aporta IDs, no su contenido; recuperar ADR y someter cada decisión a pros/contras antes de consolidar | preserva ADR y contexto | requiere inspección del documento original |
| OpenCode-D1…D5 | Preguntas mencionadas sin contenido en el inventario; recuperar el hilo fuente antes de redactar recomendación | evita atribuirles decisiones incorrectas | trabajo documental previo |
| CI-REMOTE | CI remoto obligatorio antes de todo merge/release; publicar workflows raíz desde la fuente `.dev` en un paso previo al evento CI | evidencia reproducible | exige sincronización/publicación previa |
| CI-LAYOUT | Mantener `.dev/.github/workflows` como fuente y versionar un export raíz reproducible, o elegir un publicador externo previo | .dev conserva función central de herramientas | puede haber deriva entre fuente y exportación |
| PYTHON-VERSION | Resolver `.dev` Python 3.15.2 vs CI Python 3.12 con matriz explícita y dependencias probadas | entorno de CI/dev comprensible | coste de matriz y posibles incompatibilidades |
| DOTNET-SDK | Alinear `.dev/global.json` 8.0.400 con CI 8.0.x o fijar versión en ambos | build reproducible | menor flexibilidad de runner |
| VERSION-CATALOG | Definir relación entre catálogo `.dev/dependencias.json` 2.8.4 y producto `VERSION.json` 2.9.5 | separa versión de herramientas y producto | requiere aclarar semántica y actualizar documentos |
| THREE-PC | Ensayo de 3 PCs antes de merge de la fase de red | detecta fallos reales | disponibilidad de hardware |
| TUNNEL-TOPOLOGY | Preview `trycloudflare` solo para HTTP; para P2P TCP decidir Cloudflare Tunnel + Access con hostname/cliente o transporte alternativo, y empezar con relay PC1→PC2→PC3 antes de evaluar malla | evita sobrecargar un Quick Tunnel y permite controles por identidad | dominio/cuenta, cliente cloudflared y disponibilidad sin SLA de preview; relay puede ser cuello de botella |
| AUTO-DISCOVERY | Descubrimiento interno firmado con TTL; URL manual solo fallback | UX y propagación | exige servicio de coordinación seguro |
| BACKUP-CADENCE | Backup horario más final al quedar cero usuarios | recuperación durante sesión | I/O y retención |
| PRESENCE | Unificar PoP C# y STM_PRESENCIA Python con contrato/versiones comunes | interoperabilidad | migración |
| MAINWINDOW | Mantener clases parciales por responsabilidad | reduce monolito | requiere disciplina de límites |

IDs heredados de rama se conservan; los IDs sin origen conocido deben asignarse tras localizar la decisión original, sin inventar equivalencias.

## 10. Verificación final

- [x] Los nueve debates enumerados en el encargo están cubiertos; estados y métricas remotos no accesibles se identifican como **[NO VERIFICADO]**.
- [x] Se cubrieron las contradicciones solicitadas y se añadieron resolución recomendada.
- [x] La congelación, snapshot, bundle/tag recomendados y prohibición de merges sin consenso quedan especificados. Bundle/tag son acciones futuras, no ejecutadas.
- [x] Túneles aislados, propagación automática, relay, procesos huérfanos, pérdida de islas, respaldo y ciclo de vida están cubiertos con criterios de prueba.
- [x] Ninguna rama de debate fue modificada/borrada; `DevDAO` conserva cambios locales sin commit de trabajo previo. No se cerró ningún debate ni se ejecutó merge.

## Anexo A — Registro de evidencia local

- Rama y HEAD base: `DevDAO`, `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`. El árbol estaba limpio al iniciar la redacción del plan. Estado actual: cambios locales sin commit en `.dev/gestor_entorno.py`, `.dev/modulos/entorno.py`, `.dev/tests/test_github_sync.py`; el plan y la adenda siguen sin seguimiento. Esto es estado de workspace, no commits publicados.
- HEAD: `a9ec0e1ccdf3750e36f525d1f486a68e49620a7c`; fecha/asunto local: 2026-11-20, “feat(devdao): scripts de lanzamiento de vista previa, tuneles cloudflare y debate v2.9.6”.
- Ramas y SHAs, ancestros y recuentos: §3.
- Rutas localizadas: `.dev/gestor_entorno.py`, `.dev/modulos/{__init__,rutas,entorno,dependencias,seguridad_entorno}.py`, `.dev/.github/workflows/{ci,stm_def}.yml`, `.dev/README.md`, `.dev/DEPENDENCIAS.md`; además workflows anidados en `TLLDCD/src/STM_HRTS/.github/workflows/`. La consulta del árbol no encontró workflows raíz en HEAD; esto coincide con la estrategia de centralización descrita por el gestor, por lo que la ausencia no prueba una configuración errónea. El workflow exportado y sus referencias deben validarse durante el paso de despliegue.
- `TLLDCD/src/VERSION.json` informa versión `2.9.5`, motor `4.7.2`, PCK `509257972` bytes y fecha `2026-11-19`; no se comprobó el hash contra un PCK presente ni la versión de todas las DLL.
- Proyectos C# localizados incluyen visor principal `VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj`, tests `Tests/Visor3DTests.csproj`, servidor y dos snapshots históricos. No se ejecutó build; se debe seleccionar explícitamente el proyecto canónico para CI y evitar compilar snapshots.
- No se ejecutaron las suites generales, CI remota ni pruebas multi-PC. Sí se ejecutaron cuatro pruebas locales focalizadas de `.dev/tests/test_github_sync.py` (4 passed) y `git diff --check` pasó; pytest mostró el warning `Unknown config option: cache_dir`. Métricas del encargo, checks, estado de PR y comentarios remotos siguen [NO VERIFICADO].
- Afirmación verificada con documentación oficial de Cloudflare: Quick Tunnels son temporales para servicios HTTP de desarrollo; TCP arbitrario requiere túnel/hostname configurado y `cloudflared` en host y cliente; no se deben asumir equivalentes. Véanse [Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), [Arbitrary TCP](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/non-http/cloudflared-authentication/arbitrary-tcp/) y [protocolos de servicios](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/protocols/).

## 11. Hoja de ruta ejecutable exhaustiva — propuesta para revisión y voto

**Estado de este anexo: PROPUESTA; pendiente de revisión y consenso comunitario.** Los pasos, comandos, firmas, rutas nuevas y criterios que siguen describen trabajo futuro. No se ha creado el bundle ni el tag de restauración aquí indicados, no se han cerrado debates y esta sección no habilita merges, releases ni reexportaciones. Las ramas de referencia se consultarán solo en modo lectura; cualquier adaptación posterior se implementará en `DevDAO` después de aprobar la fase correspondiente.

### 11.1 Resumen ejecutivo

1. Consolidar exclusivamente en `DevDAO` el runtime `lucIA` + `visor3D.exe`, preservando sin mutación ni borrado las ramas de debate.
2. Separar Quick Tunnel HTTP de transporte P2P TCP/WebSocket: no tratar `*.trycloudflare.com` como relay TCP transparente.
3. Resolver descubrimiento firmado, conexiones multi-salto, réplicas locales y elección de nodo superviviente antes de habilitar modo multi-nodo.
4. Persistir islas/assets por eventos versionados; la experiencia offline no dependerá de que PC1 o PC2 sigan encendidos.
5. Hacer cumplir cierre de procesos, regla de último usuario y backups horarios con pruebas observables.
6. Ejecutar fases 0–5 con gates, rollback y evidencia; el CI verde real precederá a cualquier artefacto/release.
7. El `.dev` del repositorio seguirá limitado a herramientas/dependencias y será orquestado desde `.dev/gestor_entorno.py` y `.dev/modulos/`.
8. Todo estado remoto, comportamiento runtime y resultado de laboratorio no observado directamente permanece **[NO VERIFICADO]**.

### 11.2 Recorrido operativo PC1 → PC2 → PC3

#### Arranque y publicación de PC1 (host inicial)

1. `lucIA` arranca el visor y obtiene el manifiesto local del proceso/servicio hijo que declara el endpoint de sesión. No infiere el puerto desde `8545`, `8766`, `7890`, `8911` ni desde la UI.
2. El supervisor comprueba PID/imagen esperada, dirección loopback, transporte y estado `LISTENING`; ejecuta una sonda del protocolo real (HTTP health, WebSocket upgrade o handshake TCP según ADR). Muestreo sugerido: hasta 10 intentos cada 250 ms, máximo 2.5 s; si falla, no crea túnel.
3. Seleccionado un endpoint HTTP de portal, `cloudflared tunnel --url http://127.0.0.1:<puerto>` publica solo ese portal. Para WebSocket, se valida el upgrade sobre el servicio HTTP que termina `/ws`; para TCP no se usa Quick Tunnel: exige túnel nombrado, hostname y cliente/Access, o transporte alternativo aprobado.
4. Supervisor drena stdout y stderr concurrentemente, sin bloquear; limita cada buffer, elimina secretos de logs y detecta la URL Quick Tunnel por regex estricta. Valida HTTPS, hostname `trycloudflare.com`, proceso vivo, respuesta HTTP esperada y resolución/conectividad externa.
5. El estado pasa `STARTING → VALIDATING → READY` solo al cumplir health y política de autenticación; URL y metadatos se registran atómicamente en rendezvous con `node_id`, `session_id`, protocolo, `issued_at`, `expires_at`, `epoch`, health, huella de clave y firma. El Quick Tunnel no se considera por sí solo autenticación.

#### Incorporación y relay de PC2

6. Tras autenticarse con nonce y `ProofOfPresence`/credencial de sesión efímera, PC2 pide una invitación a `lucIA` local. El rendezvous valida firma, audiencia, caducidad, permiso y health del host; devuelve la dirección de sesión lógica y el token de invitación, nunca credenciales persistentes.
7. El visor de PC2 recibe automáticamente esa invitación por IPC local autenticado y establece el handshake de juego. El input manual queda como fallback, sujeto a las mismas comprobaciones.
8. Para un endpoint P2P TCP protegido con Cloudflare Access, PC2 abre `cloudflared access tcp --hostname <hostname-configurado> --url 127.0.0.1:<puerto-local>` y apunta el cliente de juego al proxy local. `URL_1` de un Quick Tunnel no debe pasarse a `access tcp` suponiendo que ofrece ese servicio: la URL HTTP efímera no configura por sí misma TCP arbitrario.
9. Si el diseño aprobado incluye relay, PC2 valida autorización y topología, abre un relay de aplicación que termina conexiones y reenvía mensajes permitidos con límites de cola, tamaño, tasa y TTL. Su endpoint público para PC3 será un hostname/túnel que soporte el protocolo; el relay no puede consistir en otro Quick Tunnel HTTP dirigido a un socket TCP sin adaptación.
10. Solo después de que PC2 esté sincronizado y su health de relay responda, publica `URL_2` (o identificador lógico de nodo) al directorio. PC3 se conecta con el mismo flujo: discovery → auth → proxy/relay → handshake → sincronización. No se anuncian nodos `STARTING`, expirados o solo locales.

#### Caídas, promoción y apagado

11. Pérdida de health del túnel: marcar `DEGRADED`, retirar la invitación del directorio o invalidarla por epoch, reintentar con backoff exponencial con jitter y límite configurable; mantener sesiones y copia local disponibles. No reutilizar URL caducada.
12. DNS/conectividad lenta: continuar `VALIDATING` solo hasta timeout total configurable; no marcar `READY` por haber encontrado regex en stdout. Al agotar el tiempo, terminar el proceso propio, marcar `FAILED`, publicar diagnóstico sin secretos y aplicar retry limitado.
13. Caída abrupta de PC2: heartbeat expira; PC3 invalida ese padre, consulta nodos alternativos autorizados, se conecta a PC1 si sigue vivo o se promueve como relay/root conforme al protocolo de elección con `epoch`/fencing. Sin quorum/autorización, queda en modo local de solo lectura y no crea dos raíces.
14. Apagado de PC1/PC2: sincronizar deltas confirmados, emitir `NODE_LEAVE`, cerrar relay y procesos hijos propios. PC3 mantiene mundo local de PC1 y PC2 con `origin_node_id` conservado y marca datos locales/desactualizados; no borra assets por ausencia del origen.
15. Cuando el conteo de leases válidos llega a cero, esperar ventana breve de expiración para heartbeats tardíos, confirmar `usuarios_activos == 0`, drenar deltas, verificar commit del snapshot final, notificar salida, terminar procesos por Job Object/grupo y apagar `lucIA`. Si hay al menos un lease, cancelar apagado.
16. Mientras la sesión siga activa, un scheduler realiza backup consistente cada 3600 s sin generar un backup duplicado en cada arranque. Registrar `last_success_utc`, ID/hash del snapshot y errores; fallo de backup alerta y reintenta según política, no detiene la persistencia activa.

### 11.3 Mapa de módulos, contratos y persistencia propuestos

Las rutas con **existente** se localizaron en el árbol DevDAO; las rutas **propuestas** son destino de diseño y aún no existen salvo comprobación posterior. No duplicar código bajo `Actualizaciones/` ni snapshots históricos. La clasificación de puertos y los módulos Python referidos en debates permanecen **[NO VERIFICADO]** hasta confirmar proceso/protocolo en runtime.

| Área | Ruta en DevDAO | Trabajo / interfaz propuesta |
|---|---|---|
| Herramientas, no runtime | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/gestor_entorno.py`, `.dev/modulos/{rutas,entorno,dependencias,seguridad_entorno}.py` (existentes) | Resolver entornos, dependencias, CI y rutas; no colocar aquí servidor de relay, estado de sesión ni caché de islas. |
| Launcher lucIA | `TLLDCD/src/STMGNRL/SistemaGeneral/mainLCSTM.py` (existente) y package entry `TLLDCD/src/STM_HRTS/utils/add_utils/pyproject.toml` (existente) | Unificar entry point con ADR sobre `LCsistema`/`LcStm` y puerto 9875; `async def main() -> int`. El import/call path actual completo es **[NO VERIFICADO]**. |
| Red Python | `TLLDCD/src/STM_HRTS/red/` (propuesta: `tunnel_supervisor.py`, `rendezvous.py`, `relay.py`, `protocol.py`, `processes.py`) | `async def iniciar_tunel_efimero(endpoint: Endpoint, policy: TunnelPolicy) -> TunnelLease`; `async def conectar_proxy_cliente(invite: Invite, bind: Endpoint) -> ProxyLease`; `async def iniciar_relay_nodo(upstream: Invite, listen: Endpoint) -> RelayLease`; `async def limpiar_procesos_cloudflared(grace_s: float = 5.0) -> CleanupReport`. |
| Descubrimiento | `TLLDCD/src/STM_HRTS/red/rendezvous.py` (propuesta) + IPC local de `src/STMGNRL/SistemaGeneral/mainLCSTM.py` | `async def resolver_url_invitacion_lucia(session_id: str, proof: ProofOfPresence) -> Invite`; actualización/retirada atómica con CAS por `epoch`. |
| Réplica | `TLLDCD/src/STM_HRTS/estado/world_store.py` y `estado/__init__.py` (primera capa local implementada); completar con módulos de integración/backup | `WorldStore.guardar_asset(bytes)`, `WorldStore.aplicar_delta(dict)`, `secuencia_esperada(island_id, origin_node_id)`, `crear_manifest()`, `verificar_manifest()`, `crear_snapshot(path)`, `WorldStore.restaurar_snapshot(snapshot, destino, ...)`; el llamador debe verificar PoP/ACL. |
| Contrato Godot | `TLLDCD/src/MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/` (existente; escenas/scripts concretos a inventariar) | Adaptar cliente de sesión, carga de islas y escritura de deltas; no tratar caché como autoridad de permisos. |
| Visor túneles | `TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/P2PTunnelManager.cs`, `TunnelProcessRegistry.cs`, `P2PTunnelSupervisor.cs`, `p2pipfsCS/EphemeralTunnelRunner.cs` (existentes) | Separar proveedor HTTP del transporte P2P; propiedad de procesos/hijos y cancelación estructurada. |
| WebNodo/IPC/vida de ventana | `.../Services/WebNodoService.cs`, `.../HerraMientas/MainWindow.xaml.cs`, clases parciales a establecer en `.../HerraMientas/` | Health HTTP no equivale a health del juego. `ValueTask<ShutdownDecision> gestor_ciclo_vida_ultimo_usuario(CancellationToken ct)` debe pertenecer al coordinador de sesión, no a evento UI. |
| Contratos C# | `TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/` (propuesta `TunnelLease.cs`, `InviteContract.cs`, `WorldDelta.cs`, tests en `Tests/`) | Tipos versionados comunes, parseo estricto, rechazo fail-closed y compatibilidad explícita. |

#### Contrato de protocolo sugerido (sujeto a ADR/voto P-01…P-08)

Un mensaje por línea UTF-8 NDJSON con newline final. El almacén local exporta `STM_HRTS.estado.MAX_PAYLOAD = 1 MiB` como guard provisional por delta; **no es el límite del protocolo de red y no está ratificado para interop**. El `MAX_PAYLOAD` wire y el límite de frame WebSocket siguen **[NO VERIFICADO]** y requieren ADR/voto antes de integrar transporte. Rechazar línea mayor al límite configurado antes de persistir, JSON duplicado/ambiguo, campos críticos inválidos, timestamps fuera de tolerancia, TTL vencido, nonce repetido, versión incompatible y firma inválida. El WebSocket transporta los mismos objetos de protocolo, uno por frame de texto, con límite wire acordado.

Campos de sobre: `proto` (entero), `type`, `msg_id` (UUID), `session_id`, `node_id`, `epoch` (uint64), `issued_at` y `expires_at` (UTC RFC3339), `nonce`, `auth` (`key_id`, `alg`, `signature`, `audience`, `scopes`) y `body`. Firma canónica del mensaje sin campo `signature`; no guardar bearer ni tokens en logs. Token de invitación de un solo uso, vinculado a sesión/audiencia y con expiración corta aprobada por ADR.

| Tipo de mensaje | Datos mínimos de `body` y regla |
|---|---|
| `HELLO` / `HELLO_ACK` | capacidades, versión de protocolo, reto mutuo, clave/PoP, transporte permitido; negar downgrade. |
| `NODE_READY` / `NODE_LEAVE` | endpoint lógico, transporte, `health`, `expires_at`, `epoch`, firma; no publicar credencial Access. |
| `HEARTBEAT` | `node_id`, lease ID, contador de usuarios por nodo, último sequence aplicado, health; conteo global se deriva de leases únicos autorizados, no de suma no deduplicada. |
| `INVITE_RESOLVE` / `INVITE_RESULT` | `session_id`, prueba, audiencia; respuesta con URL/hostname, esquema/protocolo, TTL, invitación opaca, hash de identidad y epoch. |
| `WORLD_SNAPSHOT` | mundo/islas, vector de versión, hashes de assets y cursor de eventos; chunks con límites. |
| `WORLD_DELTA` / `DELTA_ACK` | `delta_id`, `origin_node_id`, `island_id`, secuencia, `base_version`, `new_version`, operación, ACL, hash, payload/tamaño; idempotente por ID y secuencia. |
| `NODE_PROMOTE` | epoch anterior/nuevo, candidato, evidencia de lease expirados/quorum; rechazar epoch antiguo y prevenir split-brain. |
| `BACKUP_STATUS` / `SHUTDOWN_ACK` | snapshot ID/hash/tiempo, último delta confirmado y resultado de cierre, sin secretos. |

#### Caché persistente sugerida

Ubicación: directorio de datos de usuario de `lucIA`, fuera del repositorio y fuera de `.dev`; ruta concreta por SO se resolverá con `GestorRutas` y permisos mínimos (**[NO VERIFICADO]**). Organización lógica:

```text
world-cache/v1/
  manifest.json                 # schema, world_id, epoch, updated_at, signature
  nodes/<node_id>.json          # último lease observado, origen y estado; TTL no concede permisos
  islands/<island_id>/meta.json # owner/origin, ACL, versión/vector, scene hash
  assets/sha256/<prefix>/<hash> # blobs content-addressed, inmutables
  events/<island_id>/<seq>.ndjson # deltas firmados y aplicados (append-only)
  snapshots/<UTC>-<snapshot_id>/ # manifiesto + referencias verificadas + journal cursor
  backups/hourly/               # snapshots completos o incrementales consistentes
  journal/pending.ndjson        # operaciones locales aún no confirmadas
```

Aplicación transaccional: validar ACL/firma/tamaño → escribir blob temporal → verificar SHA-256 → fsync/renombrar atómico → insertar evento si `delta_id` y secuencia no vistos → actualizar cursor/manifiesto. Conflictos concurrentes conservan origen y ramas causales; no usar “última escritura gana” para permisos o construcciones. PC3 al perder upstream permite lectura y edición local según ACL offline, conserva datos y marca estado de sincronización. Backups horario/final incluyen manifest, eventos y referencias de assets, producen hash verificable y se restauran en directorio temporal antes del swap atómico.

### 11.4 Plan ejecutable por fases 0–5

Los comandos de esta tabla son **esperados para la ejecución futura**, no resultados de esta edición documental. Rutas de tests y nombre de workflow deben confirmarse en Fase 0/1 antes de ejecutar; no inventar un check remoto verde a partir de tests locales.

#### Fase 0 — Congelación y punto de restauración

- **Objetivo:** preservar refs y estado de DevDAO, preparar restauración comprobable sin alterar debates.
- **Pasos:** (1) verificar `git branch --show-current` == `DevDAO`, `git status --short --branch`, `git show-ref --heads`; (2) capturar SHA de DevDAO y refs externas local/remoto con `git show-ref` y `git ls-remote --heads origin` (solo lectura); (3) guardar inventario firmado/fecha UTC fuera del checkout; (4) después de aprobación expresa, crear bundle de todos los refs locales en destino de backup autorizado y verificar; (5) después de aprobación expresa, crear tag anotado en DevDAO apuntando al SHA de restauración; (6) registrar hash, ubicación, permisos y ensayo de restore en clon temporal. No operar ramas remotas salvo lecturas.
- **Rutas:** documentación en `.../STM_DOC/Desarrollo/`; bundle en medio de backup autorizado (no dentro de `.dev`, que es herramientas/dependencias); tag propuesto `devdao-preconsolidacion-20261210`.
- **Comandos esperados:** `git branch --show-current`; `git status --short --branch`; `git show-ref --heads`; `git ls-remote --heads origin`; propuestos, solo tras voto: `git bundle create <backup>/devdao-20261210.bundle --all`, `git bundle verify <backup>/devdao-20261210.bundle`, `git tag -a devdao-preconsolidacion-20261210 <SHA_DEVDAO> -m "Restauración previa DevDAO"`. Esperado: rama `DevDAO`, refs inventariadas, bundle verificable y tag apuntando al SHA capturado. Ninguno se ejecutó como parte de este plan.
- **DoD:** 100% de ramas enumeradas con SHA o ausencia declarada; hashes SHA-256 del inventario y bundle registrados; restore probado sin tocar ramas originales; cero merge/PR cerrado; approvals archivadas.
- **Riesgos/rollback:** refs remotas cambian durante captura; repetir inventario y bundle, no sobrescribir bundle previo. Restore solo a directorio aislado; nunca resetear refs compartidas.
- **Checklist:** [ ] autorización de congelación; [ ] branch confirmada; [ ] inventario; [ ] bundle y verify; [ ] tag anotado; [ ] restore aislado; [ ] preservar debates.

#### Fase 1 — Inventario runtime, contratos y CI base

- **Objetivo:** establecer fuente de verdad de endpoints, versiones y build reproducible antes de rediseñar.
- **Pasos:** (1) inventariar `.dev/gestor_entorno.py`, `.dev/modulos/`, workflows fuente/exportados; (2) inspeccionar `P2PTunnelManager.cs`, `TunnelProcessRegistry.cs`, `P2PTunnelSupervisor.cs`, `EphemeralTunnelRunner.cs`, `WebNodoService.cs`, `MainWindow.xaml.cs`, `ServidorLucIAOficial.cs`, `STM_HRTS/utils/add_utils/pyproject.toml`, `STMGNRL/SistemaGeneral/mainLCSTM.py` y servidores reales; (3) documentar PID/imagen/socket/protocolo/health con captura runtime; (4) resolver versiones Python 3.15.2 estricta, Godot/.NET y `src/VERSION.json`; sin fallback Python silencioso; (5) separar responsabilidades de ventana en clases parciales con interfaces antes de mover; (6) exportar workflows desde `.dev` a staging temporal, parsear YAML, validar `uses`, permisos, triggers y paths; publicar workflows raíz solo con decisión y mantener `.dev` como fuente; (7) ejecutar workflow remoto en GitHub en `DevDAO` y guardar URL/logs. Un job que aún no está publicado no puede auto-publicarse.
- **Rutas:** las existentes del mapa §11.3; tests `.dev/tests/`, `VSC#/Visor3Ddesarrollo/Tests/`, workflows `.dev/.github/workflows/` y cualquier destino raíz confirmado.
- **Comandos esperados:** `py -3.15 --version` debe mostrar 3.15.2; `dotnet --info`; `dotnet build <Visor3D.csproj> -c Debug`; `dotnet test <Visor3DTests.csproj> -c Debug`; `python -m pytest <ruta-tests-confirmada> -ra`; `git diff --check`; workflow_dispatch/push según workflow, resultado verde en checks de GitHub. Si runtime no ofrece 3.15.2 o un fallback, detener y reportar.
- **DoD:** inventario firmado de todos endpoints con PID y protocolo; no endpoint se expone sin health; un catálogo único de versión; CI remoto verde real en DevDAO; salida de `pytest` y xUnit incluye skips/xfails visibles y clasificados, no ocultos. Build/tests no se han ejecutado por esta edición del plan.
- **Riesgos/rollback:** split de clases altera WPF/XAML; hacer refactor por archivo parcial con compilación por paso, revert solo commits DevDAO. Si CI layout no puede ser bootstrappeado, mantener publicación externa aprobada temporal sin borrar `.dev`.
- **Checklist:** [ ] árbol canónico confirmado; [ ] Python exacto; [ ] sockets mapeados; [ ] workflow staging válido; [ ] CI remoto verde; [ ] métricas testeadas registradas.

#### Fase 2 — Endurecimiento Zero Trust

- **Objetivo:** quitar vectores no aprobados y consolidar identidad, IPC y secretos con migración compatible y reversible.
- **Pasos:** (1) localizar `session.py`/EtherHiding, imports, empaquetado y Git history; preservar evidencia según política, remover el código ejecutable y referencias, sin dejar stub importable ni allowlist STM_DEF; (2) clasificar secretos históricos y rotar/revocar lo expuesto; (3) inventariar bóveda XOR y formato, diseñar migrador AEAD autenticado con versión de envelope, nonce único, KDF documentado y manejo seguro de clave; (4) desplegar lectura legacy únicamente durante migración controlada, escribir solo AEAD y retirar legacy al cumplir población; (5) definir contrato común `ProofOfPresence` ECDSA entre Python/C#, key IDs, curva, canonicalización, expiración y revocación; (6) IPC local con ACL/peer identity, nonce, límite payload, esquema versionado, replay defense y respuesta fail-closed; (7) remediar alertas STM_DEF por causa raíz y registrar antes/después.
- **Rutas:** localizar en `src/STM_HRTS/STM_DEF/`, módulos Python de presencia bajo `src/`, C# `Visor3Ddesarrollo/Seguridad/` y `RedP2P/`, tests Python/C# existentes. No asumir archivos exactos hasta inventario.
- **Comandos esperados:** búsquedas `rg -n "session|EtherHiding|XOR|ProofOfPresence" <raíces-confirmadas>`; `python -m pytest <tests-seguridad> -ra`; `dotnet test <tests-CSharp> --filter Category=Security`; ejecución STM_DEF en entorno aislado con reporte JSON comparativo. Esperado: cero imports/rutas runtime a `session.py`, vectores AEAD válidos/inválidos, replay y firma mala rechazados, alertas corregidas sin allowlist.
- **DoD:** búsqueda estática y grafo de imports sin `session.py`/EtherHiding activo ni stub; 100% datos legacy clasificados con plan de migración/backup; prueba de modificación de ciphertext falla autenticación; misma suite PoP pasa en Python y C#; STM_DEF `LIMPIO` por remediación aprobada, evidencia registrada; IPC rechaza timeout/identidad/esquema inválidos.
- **Riesgos/rollback:** pérdida de acceso durante migración; mantener snapshot cifrado y migrador idempotente, feature gate de lectura legacy temporal, nunca retornar a XOR para escrituras. Secretos revocados no se “restauran”; corregir consumidores y emitir nuevas claves.
- **Checklist:** [ ] historial y credenciales revisados; [ ] EtherHiding removido; [ ] AEAD migración/restore probado; [ ] PoP vectors compartidos; [ ] IPC negativo; [ ] STM_DEF sin allowlist.

#### Fase 3 — Red multi-nodo, réplica y ciclo de vida

- **Objetivo:** habilitar transporte, discovery, relay, persistencia offline y terminación segura desde PC1 hasta PC3.
- **Pasos:** (1) aprobar ADR Quick Tunnel HTTP vs transporte P2P TCP/WebSocket; no exponer listener hasta elegir; (2) implementar supervisor de socket/protocolo y proceso `cloudflared` con streams concurrentes, límites, URL regex, DNS/health/backoff/TTL y cancelación; (3) implementar registro firmado de `NODE_READY/LEAVE`, rendezvous y resolución transparente de invitaciones al visor; (4) implementar proxy Access solo con hostname/cliente permitido y relay de aplicación para PC2, ACL, colas, límites y reconexión/fencing; (5) adoptar `HELLO` y P-01…P-08 con tests de contrato y máximo payload; (6) implementar store transaccional de isla/assets por hash, eventos idempotentes, reconciliación causal y modo offline de PC3; (7) integrar leases/heartbeats y conteo deduplicado de usuarios; (8) scheduler de snapshot cada 3600 s y snapshot final único en transición a cero; (9) Job Object Windows para cada cloudflared/child Python/C#, manejo de cancelación, crash recovery y cierre de app; (10) ejecutar matriz de 3 PCs incluyendo caída abrupta.
- **Rutas:** nuevas propuestas `src/STM_HRTS/red/{tunnel_supervisor,rendezvous,relay,protocol,processes}.py`, `src/STM_HRTS/estado/{store,delta,backup,lifecycle}.py`; C# `VSC#/Visor3Ddesarrollo/RedP2P/` y `Services/`; Godot `src/MTBGT/WoldVirtualP2P3D/lucia3D/IslaUnicaLucIA/`. Adaptar, tras revisión solo lectura y autorización, piezas de las ramas `DevCursorIA`, `DevTraeIA`, `DevDevinIA`, `DevQoderIA`, `DevOpenCodeIA`, `DevDeepSeekHarnessIA`, `DevChatGPTIA` y `DevAntigravityIDEIA`; SHA, archivo y licencia/procedencia deben añadirse a ADR antes de portar. No hay pieza fuente seleccionada/verificada aún.
- **Comandos esperados:** unit suites Python/C#; `dotnet test <Visor3DTests.csproj>`; harness loopback con procesos fake para stdout/stderr grande, timeout, DNS fail y cancelación; `Get-NetTCPConnection -State Listen` y comprobación de PID/imagen en cada PC; pruebas WebSocket/relay; verificación de procesos tras cierre `Get-CimInstance Win32_Process | Where-Object Name -eq 'cloudflared.exe'`; harness de almacenamiento compara hashes y restaura snapshot aislado. Esperado: no proceso propio al finalizar, no `READY` sin health, sincronización idempotente y ninguna isla desaparece en PC3.
- **DoD:** 0 proceso hijo propio tras cierre normal/forzado supervisado; URL nunca `READY` antes de DNS+protocolo+auth health; 3 PCs alcanzan ambas islas automáticamente sin copiar URL; PC3 pasa al modo superviviente luego de apagar PC1/PC2 y conserva 100% hashes de snapshot/deltas ACK; promoción evita epoch split-brain; backup horario ocurre una vez por intervalo y restaura; cero usuarios produce un único snapshot final y cierre.
- **Riesgos/rollback:** Quick Tunnel no es TCP; seguridad de token/Access, consistencia y conflictos; cuello de botella relay; falsas promociones. Rollback por feature flag en DevDAO a single-host/preview HTTP, mantener el store anterior en read-only y snapshot íntegro; no borrar datos durante downgrade.
- **Checklist:** [ ] ADR transport; [ ] probes; [ ] discovery/PoP; [ ] PC2 relay; [ ] PC3; [ ] pérdida de upstream; [ ] cache offline; [ ] horario/final backups; [ ] process tree clean; [ ] protocolo P-01…P-08; [ ] QA de 3 PCs.

#### Fase 4 — Artefactos, tamaño y OTA

- **Objetivo:** producir artefactos reproducibles y actualizaciones recuperables sin publicar antes de CI verde.
- **Pasos:** medir `.pck`, DLL y runtime; decidir particionado con manifiesto/hash y descarga reanudable; inspeccionar `CopiaDeReferencia` (inventario reportado ~6.000 archivos **[NO VERIFICADO]**) por licencia, uso y reproducibilidad; definir OTA con firma, staging, health post-update y rollback atómico; generar artefactos únicamente después de CI verde real; no reexportar `.pck` por el hecho de estar en esta fase.
- **Rutas:** `TLLDCD/src/VERSION.json`, export Godot y scripts de empaquetado en `STM_HRTS/empaquetado/` confirmados; implementador OTA en ruta existente tras localizarlo; `.dev` solo herramienta, no artefactos de runtime.
- **Comandos esperados:** workflow CI en GitHub verde; scripts de build reproducible con hashes antes/después; inventario de tamaños y manifiesto; pruebas OTA en sandbox (firma inválida, interrupción a mitad, disco lleno, health fail, rollback). Esperado: versión/hash coinciden y rollback recupera versión previa; cada fragmento del PCK ≤250 MiB si se ratifica el límite.
- **DoD:** decisión aprobada para `CopiaDeReferencia`; artefactos firmados y hash reproducible; fragmentos no mayores de 250 MiB o excepción votada; OTA pasa fallas forzadas y no activa artefacto no firmado; CI verde del SHA que se empaqueta.
- **Riesgos/rollback:** pérdida de recursos o actualización parcialmente aplicada; staging separado, manifest firmado y swap atómico a versión previa; retener paquete release previo según política.
- **Checklist:** [ ] tamaño medido; [ ] licencia/manifiesto referencia; [ ] límite decidido; [ ] CI verde; [ ] firma y hashes; [ ] OTA fault injection; [ ] rollback verificado.

#### Fase 5 — Deuda de pruebas, documentación y gobernanza de debates

- **Objetivo:** cerrar las brechas de evidencia y dejar consolidación votable/auditable, preservando historia.
- **Pasos:** inventariar cada skip/xfail de pytest/xUnit con ID, causa, dueño, fecha y si bloquea; convertir skips ocultos en resultado visible; reparar o retirar con evidencia, no borrar checks para lograr verde; completar runbooks/ADR/protocolo/amenazas/rollback en `STM_DOC/Desarrollo/`; publicar matriz trazable debate→decisión→commit DevDAO→test→CI; elevar propuesta formal a comunidad para declarar debates obsoletos/cerrables; ejecutar cierre remoto solo por mantenedor autorizado y voto/proceso comunitario aplicable; jamás borrar ramas históricas.
- **Rutas:** `.dev/tests/`, pruebas `VSC#/Visor3Ddesarrollo/Tests/`, tests Godot/Python confirmados, `STM_DOC/Desarrollo/`.
- **Comandos esperados:** `python -m pytest <tests> -ra --strict-markers`; `dotnet test <Visor3DTests.csproj> -c Release --logger "trx;LogFileName=devdao.trx"`; validación Godot headless si el proyecto y binario se confirman; consultas checks/status GitHub de SHA exacto. Esperado: inventario completo sin skips/xfails sin dueño ni caducidad; todos los checks requeridos verdes o excepción explícita votada.
- **DoD:** cada debate tiene decisión documentada o queda abierto por bloqueo; matriz y evidencia en DevDAO; ninguna rama externa mutada; ningún PR/debate cerrado unilateralmente; release solo después de CI verde, aprobación y gates de fase 4.
- **Riesgos/rollback:** métricas suben al hacer visibles tests antes omitidos; priorizar defectos por severidad, permitir solo excepciones temporales aprobadas con expiración. Revert documental/código en DevDAO preservando actas, tags y ramas.
- **Checklist:** [ ] skips/xfails clasificados; [ ] suites visibles; [ ] CI exacto verde; [ ] documentación enlazada; [ ] propuesta comunitaria; [ ] cierre solo con aprobación; [ ] ramas históricas intactas.

### 11.5 Matriz E2E mínima para laboratorio de tres PCs

Cada caso registra SHA DevDAO, versiones de Windows/Godot/Python/.NET, puertos reales, PID/imagen, URL redactada, logs correlacionados por `session_id`, hashes de islas/assets y proceso antes/después. Tokens, IPs públicas sensibles y credenciales se anonimizan.

| ID | Escenario y pasos | Resultado medible requerido |
|---|---|---|
| E2E-01 | PC1 inicia visor, identifica socket correcto, publica servicio y rendezvous | Estado `READY` solo tras health; URL firma/TTL válidos; probe HTTP/WS/TCP coincide con protocolo. |
| E2E-02 | PC2 resuelve invitación desde lucIA sin copiar URL y entra | Handshake PoP aceptado; visor recibe invite por IPC; ve isla PC1; token replay/expirado falla. |
| E2E-03 | PC2 abre relay y PC3 entra vía URL/endpoint PC2 | PC3 ve islas PC1 y PC2; ACL se preserva; secuencia/delta duplicado se aplica una sola vez. |
| E2E-04 | DNS lento/fallo, Cloudflare no da URL, servicio local muere | No estado READY; timeout bounded; proceso hijo terminado; UI muestra diagnóstico útil sin secreto. |
| E2E-05 | Matar abruptamente cloudflared de PC2 o apagar PC2 | PC3 detecta lease vencido, invalida padre, reconecta PC1 o promueve con epoch único; sin loop infinito. |
| E2E-06 | Apagar PC1 y PC2, dejar PC3 activo | PC3 navega ambas islas; manifiestos/eventos/assets mantienen hashes esperados; estado upstream se marca stale/offline, no se borra. |
| E2E-07 | Ejecutar construcción/edit en isla; reiniciar PC3 | Delta pasa MAX_PAYLOAD y ACL; snapshot/replay reproduce estado y hash; asset corrupto se rechaza. |
| E2E-08 | Mantener sesión ≥3600 s con ≥1 usuario | Un backup horario consistente aparece en ventana configurada; no backup redundante por cada arranque; restore temporal pasa hash. |
| E2E-09 | Cerrar usuarios hasta cero y luego cerrar visor/lucIA | Conteo deriva a cero por leases; exactamente un final snapshot; NODE_LEAVE; Job Object/grupo termina todos los hijos; no cloudflared del proceso en lista. |
| E2E-10 | Cerrar un usuario mientras otro sigue activo | `usuarios_activos >= 1`; ningún apagado global; relay y sesión siguen respondiendo. |

**Puerta de salida Fase 3:** E2E-01…E2E-10 completados en tres PCs físicos/VM aisladas; 0 huérfanos en cada caso de cierre; ambas islas y assets verificados por hash; logs y evidencia revisables. Un mock local no sustituye la prueba de tres nodos.

### 11.6 Consensos que bloquean ejecución

Antes de Fase 0 operativa: aprobar ventana de congelación, inventario/bundle/tag, custodio y ubicación segura. Antes de Fase 1: versión Python 3.15.2, fuente de workflows y nombre/versionado único. Antes de Fase 2: política de retención de evidencia, migración/rotación de secretos y contrato PoP/AEAD. Antes de Fase 3: protocolo de transporte (Quick Tunnel solo HTTP frente a hostname/túnel configurado para TCP), autoridad de discovery, duración de TTL/leases, quorum/fencing, ACL offline, tamaño `MAX_PAYLOAD`, conflicto/consistencia y retención/cifrado de backups. Antes de Fase 4: umbral de 250 MiB, licencia/criterio de `CopiaDeReferencia`, política de firma/OTA. Antes de Fase 5: autoridad de cierre de debates y criterios de excepción para skips/xfails. Ningún consenso se infiere de este documento ni de las ramas de referencia.

### 11.7 Material integrado y límites de evidencia

Este anexo incorpora los requisitos del material adjunto recibido en esta iteración: URL dinámica y expiración, resolución automática para evitar pegado manual, túnel host y Access client separados por protocolo, relay PC1→PC2→PC3, promoción y réplica offline en PC3, deltas NDJSON limitados por `MAX_PAYLOAD`, control de último usuario, backups horarios/finales, seis fases con tareas verificables, Zero Trust, CI y conservación de ramas. Las afirmaciones adjuntas sobre `#172`, conteos, puertos, tamaño de referencia o estado de debates son contexto proporcionado, no observación de runtime. Puertos/proceso dueño, límite `MAX_PAYLOAD` del wire, identidad de entry points activos, duración/tamaño tolerables, estado GitHub y funcionamiento en tres PCs siguen **[NO VERIFICADO]** hasta ejecutar la evidencia especificada en cada fase; el guard local de 1 MiB de `world_store.py` es provisional y no equivale a ese límite de red.

### 11.8 ADR propuesto y puerta de seguridad del WorldStore (pendiente de consenso)

**Contrato wire propuesto:** considerar `MAX_PAYLOAD = 1 MiB` en bytes UTF-8 del frame serializado completo, con rechazo previo al parseo y negociación explícita de versión/límite. Mantener separado el límite local provisional de `WorldStore`. Cada delta identifica isla/origen/secuencia y declara dependencias causales; retener huecos de forma acotada, solicitar faltantes al origen y aplicar tras satisfacer dependencias. Para concurrencia sin relación causal, usar resolución por semántica de operación o intervención explícita, nunca LWW global implícito. Cuotas del buffer, compactación, epochs y conflicto quedan por acordar. Esta propuesta **no está votada ni aprobada** y no habilita interop wire.

**Contrato PoP/ACL propuesto:** claim versionado con `issuer`, `subject`, `key_id`, `audience`, `issued_at`, `expires_at`, `nonce`, `action`, `resource`, `acl_epoch` y firma ECDSA P-256/SHA-256 DER sobre serialización canónica domain-separated. ACL autoriza tuple exacto por política/epoch independiente; permisos del claim no autoautorizan. TTL propuesto máximo 30 s, nonce de al menos 128 bits con registro anti-replay compartido antes de multiwriter. `key_id` sería SHA-256(SPKI DER); clave incluida por emisor nunca establece confianza. Rotación con clave nueva registrada, convivencia anterior limitada por TTL y revocación inmediata. La propuesta no está votada ni implementada entre servicios.

**Estado de la capa autenticada:** `STM_HRTS/estado/world_security.py` contiene firma/verificación ECDSA P-256/SHA-256 de manifiesto canónico y bytes de snapshot con hash/propósito/key id; claves confiables se inyectan desde fuera. `lucia_world_facade.py` persiste firmas de manifiesto/snapshot y requiere verificación antes de posteriores escrituras/restores. `WorldStoreGuard` exige verificador PoP y ACL explícitos y falla cerrado. `mainLCSTM.py` expone entradas hacia esa fachada y falla si no está configurada.

**Brecha bloqueante de integración:** `Comunidad.registrar_prueba_presencia()` ahora deniega por defecto y exige campos/firma/verificador/ACL; faltan el adaptador productivo y el emisor C# común. `TokenSesion` C# tampoco incluye audiencia ni `key_id`. La fachada no tiene clave de servicio ni ACL fuente de autoridad, así que no se configura automáticamente; fixtures no se usan como identidad productiva. La prueba AST bloquea imports estáticos directos de `WorldStore` desde app code, aunque Python aún permite saltarse esa convención con import dinámico/reflexión. Primero aprobar contrato, implementar emisor/verificador/ACL y claves, configurar fachada y snapshotter en LucIA, y retirar rutas antiguas inseguras.


### 11.9 Base local de presencia segura y ciclo de vida

`Comunidad` exige ahora `issuer_key_id`, `witness_key_id`, `audience`, `expires_at`, nonce hexadecimal ASCII estricto de 128–512 bits, ambas firmas, verificador criptográfico y ACL para ambas partes. Rechaza claims viejos, futuros fuera de skew, caducados, con TTL >30 s o campos ausentes antes de mutar el ledger. `configurar_verificacion_presencia()` y `OrquestadorSistemaLucIA.configurar_seguridad_presencia()` permiten inyectar adaptadores antes de arrancar el socket; sin ellos, el punto de entrada devuelve denegación. El contrato C#–Python descrito en §11.8 continúa como propuesta; el formato de presencia de socket actual no se ha migrado y el emisor C# falta.

La prueba AST `test_presence_entrypoint.py` limita imports estáticos directos de `WorldStore` a las capas de acceso bajo nivel/fachada. `WorldLifecycleManager` implementa leases por lease_id y conteo deduplicado por sujeto, valida PoP/ACL y nonce local, vence leases, emite una sola llamada final al snapshotter por transición a cero y programa backup cada 3600 s mientras haya usuarios. Persiste la última hora del backup para evitar backup al iniciar. El scheduler es opt-in y se detiene desde `cerrar_sistema()` cuando fue configurado.

**Límites:** leases y anti-replay por defecto son por proceso; para varias instancias se debe inyectar ReplayCache compartido y añadir quorum/epoch/fencing. El snapshotter debe conectarse explícitamente a `LucIAWorldFacade` con autorización renovable; el manager no se configura ni inicia en runtime automáticamente. No se ejecutan túneles ni relay en esta fase.

**Evidencia final de este bloque:** suite Python completa **79/79**; `py_compile` de módulos Python modificados correcto; build C# 0 errores/advertencias con SDK observado **10.0.405**; `git diff --check` limpio; sin procesos activos `cloudflared`, `dotnet` o `testhost`; hash SHA-256 del documento desplazado coincide. xUnit, CI remoto, runtime de túneles/puertos y laboratorio de tres PCs continúan **[NO VERIFICADO]**.

**Secuencia siguiente:** (1) contrato PoP/ACL/keys pendiente de voto y emisor/verificador productivos C#–Python, configurar fachada y snapshotter, migrar/retirar el parser de presencia no firmado; (2) desplegar replay cache compartida, leases distribuidos con epoch/fencing y validar backup horario/final en dos nodos; (3) transporte, Quick Tunnel HTTP frente a Access/TCP/WebSocket, discovery automático de URLs para ambas islas y relay PC1→PC2→PC3 con réplica offline PC3; (4) xUnit, CI remoto verde y laboratorio de tres PCs. La ubicación/hash del documento de debate desplazado y evidencia se registran en la adenda; no se cierra ni mueve debate por este plan.

**Evidencia de iteración previa:** pruebas focalizadas de store/seguridad/fachada 34/34; suite Python completa 58/58; `Visor3D.csproj --no-restore` compiló con 0 errores/advertencias usando SDK observado 10.0.405. La evidencia posterior de presencia/ciclo de vida se registra en §11.9.
