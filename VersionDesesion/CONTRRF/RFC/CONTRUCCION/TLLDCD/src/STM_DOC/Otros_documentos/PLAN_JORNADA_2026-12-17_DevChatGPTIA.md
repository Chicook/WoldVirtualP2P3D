# Plan de trabajo y análisis — jornada 2026-12-17

**Rama de trabajo:** `DevChatGPTIA`  
**HEAD inicial verificado:** `5495fd4ae0b3d76084959162ad850b09b08e60be`  
**Rama comparada:** `DevDeepSeekHarnessIA` · `fd812001c1e13f4de7d9d69affe76a1c835b03f2`  
**Directiva:** permanecer en `DevChatGPTIA` durante la jornada. Analizar y resolver conflictos de PR sin hacer merge de ramas ni PR. No reescribir historia publicada.  
**Estado al iniciar:** árbol limpio; la rama local coincide con `origin/DevChatGPTIA`.

## Resumen ejecutivo

La prioridad es producir evidencia reproducible para separar seguridad, calidad, distribución y limpieza, y dejar preparados los conflictos de los PR solicitados sin integrar sus ramas. La comparación no debe tratarse como una actualización lineal: `DevChatGPTIA` no es ancestro de `DevDeepSeekHarnessIA`; el ancestro común local es `a8bbea1b8c57e3b793c5d1536ce2fbadfd196e07`. Hay 284 commits en el rango del ancestro común a la cabeza actual de DeepSeek, y el diff de tres puntos afecta 8.841 rutas (3.903.955 adiciones / 8.079 eliminaciones según Git). Eso incluye snapshots, runtimes y otros artefactos; no es una propuesta de cherry-pick integral.

El informe pegado registra 39 commits de la jornada del 16 (de `27ef71f3` a `4a99e1fa` en el cierre informado), pero la rama remota avanzó después: hoy apunta a `fd812001`, con commits del 16 y uno del 17. El informe indica además cuatro ficheros sin commit al redactarse, 327 pruebas Python aprobadas y 4 fallidas, 8 omitidas, 75 xfailed y 2 xpassed; build C# de 0 errores/22 avisos; siete hallazgos MEDIA/BAJA en STM_DEF. Estas cifras son evidencia declarada por el documento, no una repetición de las pruebas en esta jornada.

## Estado de ejecución — actualización

- El checkout sigue en `DevChatGPTIA`. La rama avanzó durante la sesión de `5495fd4a` a `6ce5b47e` y continúa alineada con `origin/DevChatGPTIA`; se conserva el HEAD actual.
- En el HEAD activo se verificó que `STM_DEF/utils/session.py` estaba presente y `STM_DEF/__main__.py` aún importaba `utils.session`. Defender bloqueó la lectura directa del archivo como potencialmente no deseado. Sin abrirlo ni ejecutarlo, se reemplazó su contenido por un módulo de compatibilidad inerte (solo conserva `DEFAULT_TIMEOUT`; no hace red, no inicia procesos y no carga código dinámico) y se quitó el import huérfano de `__main__.py`. La descripción de noviembre sobre el comportamiento anterior coincide con la revisión histórica. **Cambios locales sin commit.**
- La última instrucción del usuario pide conservar/recrear `session.py` con implementación inocua, lo que modifica la recomendación anterior de exigir la ausencia del archivo. La guardia estricta en DevDeepSeek rechaza cualquier `session.py`; antes de integrar esa rama habrá que cambiar el contrato de la guardia para verificar contenido seguro en vez de ausencia por nombre, o acordar mantener el módulo fuera del árbol.
- La cabeza actual de `DevDeepSeekHarnessIA` ya no contiene `utils/session.py`, pero sí conserva `import utils.session` en `STM_DEF/__main__.py`; además, la prueba de guardia de esa rama busca expresamente ese import. Por tanto, el cierre de seguridad no está completo allí aunque el archivo se haya borrado.
- El blob `STM_HRTS/opencode/init` tiene SHA-256 `c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528`, que coincide con la única huella permitida por `test_session_loader_retirado.py` en DeepSeek. El archivo incluye código ofuscado; se mantuvo como dato estático y no se ejecutó. No se verificó una reconstrucción desde fuente publicada.
- `gh auth status` informa que el token local de GitHub es inválido y `gh pr view`/`git ls-remote` no alcanzan GitHub por fallo de DNS. Las ramas/ref de PR no están cacheadas localmente. No se pudieron confirmar heads/bases actuales ni resolver o actualizar remotamente #242/#203/#196/#190/#182. Hace falta restablecer conectividad/autenticación para esos pasos; no se intentó ningún merge.
- Se revisó `CONTRUCCION/.dev` y la raíz `E:\` a petición del usuario. `.dev` contiene `ci.yml`/`stm_def.yml` y su gestor solo administra workflows; su documentación indica que no se guarden credenciales allí. El estado del gestor (`gestor_entorno.py github estado`) confirma que los workflows raíz no existen y la CI de Actions está inactiva. No apareció una configuración de GitHub a nivel de raíz `E:\`; Git configura `credential.helper=manager` desde `C:\Users\User\.gitconfig`, y `gh` sigue notificando token inválido. No se inspeccionó ni imprimió ningún secreto.
- A petición posterior del usuario se conserva `.dev/.github/workflows` como fuente editable y se activa su espejo generado en `/.github/workflows` mediante el gestor. `github sinc` copió `ci.yml` y `stm_def.yml`; `github estado` confirmó que ambos archivos coinciden byte a byte, no hay workflows adicionales y la ruta de descubrimiento está activa localmente. GitHub Actions empezará a ejecutarse cuando los archivos raíz se incluyan en un commit y se envíen al remoto.
- Las refs locales `DevCursorIA`/`DevTraeIA` divergen en 9/19 commits (no reproducen la relación de ancestro directo descrita en la página pública histórica de #203). `DevTraeIA`/`DevDevinIA` divergen en 19/6. Esos tips locales no bastan para afirmar el estado actual de #203/#196.
- Los commits históricos `faa5613b` (“Resolve merge conflicts for PR #182”), `a3bea36d` (“Resolve middle stack conflicts for PR #190”) y `c02201ba` (“Resolve top stack conflicts for PR #182”) son commits con dos padres. Aunque sus asuntos hablan de resolver conflictos, son merges y no se reutilizarán como modelo para la instrucción actual de resolver sin merge.
- `git diff --check` no reportó errores en la modificación previa que retiró el módulo/import. La sustitución por el stub seguro se revisó estáticamente (sin APIs de red, procesos ni carga dinámica); no se ejecutó suite Python ni CI en este avance.

## 1. Hallazgos Git y seguridad que condicionan el plan

- La rama activa ya es `DevChatGPTIA`; no se debe cambiar durante la jornada.
- `DevDeepSeekHarnessIA` tiene 284 commits exclusivos desde el ancestro común comprobado y el diff acumulado frente a esta rama incluye 8.841 rutas. El tamaño y la antigüedad de las bases requieren integración selectiva, por dominios y con revisión de cada resolución.
- Los commits visibles del 16 comparten autor y committer `Juan Angel Lopez Diaz <102910494+Chicook@users.noreply.github.com>`. Esto acredita los metadatos declarados por Git, no la identidad de la persona que controlaba credenciales o dispositivo. La auditoría debe limitarse a información de commits, PR, Actions y configuración de credenciales disponible al responsable; no publicar secretos ni inferir compromiso de cuenta sin evidencia.
- La referencia de Claude a `b43a9f03` es imprecisa para el problema descrito: el objeto existe y su asunto es documental (`docs(mtbgt): crear README_DESARROLLO.md...`), no modifica `session.py`. En el historial figuran `ec1e2ee1` (loader remoto) y `010d1ee0` (retirada del loader y de la suite STM_DEF). También hay commits de guardia `d18cd935` y `7896df3f`.
- La cabeza DeepSeek contiene `STM_HRTS/STM_DEF/utils/http_session.py` y `STM_HRTS/opencode/init`; no contiene `STM_DEF/utils/session.py`. El plan de hoy debe verificar el contenido, procedencia e imports de `opencode/init` y el comportamiento del guard. No se debe equiparar automáticamente `http_session.py` con el loader retirado: inspeccionar llamadas e historial.
- El diff de tres puntos informa un marcador de conflicto residual en un archivo del runtime empaquetado (`.../python/Lib/pydoc_data/topics.py`). Al ser un vendored runtime, confirmar si es literal upstream, falso positivo o conflicto real antes de actuar; además, no se debe incluir una limpieza masiva de terceros sin verificar la fuente.
- `git diff --check` sobre el diff de tres puntos encontró, entre otros, líneas residuales en el runtime distribuido y un marcador literal en `topics.py`; se requiere separar artefactos generados/licencias de defectos de fuente.

## 2. Lectura de la deuda de 2026-12-16

### Riesgos de prioridad alta

1. **Cierre de imports de blockchain manual (DT-16-02):** allowlist de 51 archivos en `crear_paquete_lucia.py`. Un import nuevo puede romper el paquete descargable sin bloquear el build. Convertir en cierre de dependencias generado/verificado y añadir smoke sobre el runtime extraído.
2. **Trazabilidad de versión/tag:** activos Windows/Linux 2.9.12.3 subidos al tag preexistente `v2.9.12.2`; el informe lo reconoce como decisión solicitada, pero rompe la relación simple entre etiqueta, contenido y hash. No volver a reemplazar el tag. Preparar una versión/tag nuevos solo tras validar los artefactos y los metadatos.
3. **CI real ausente o degradada:** el plan del 16 dice que los workflows raíz se retiraron/revirtieron y que GitHub dejó de descubrir CI. No declarar “CI verde” por `merge-tree`, compilación local ni workflow presente bajo `.dev`; identificar los jobs que GitHub ejecuta desde la rama resultante.
4. **Distribución/runtime reproducible:** verificar hashes, `VERSION.json`, PCK, runtime, EXE, tar Linux y contenido del respaldo de fuentes. Aclarar ledger de fuente de 26 bloques frente a plantilla vacía distribuida.

### Riesgos funcionales y operativos

- **Contadores distintos (DT-16-01):** barra “Blockchain local” lee la cadena DAO (`cuenta.json`, cuatro estaciones); el servicio oficial 8545 representa otra cadena. Definir dos contadores con nombres/fuentes explícitos o un contrato de agregación único; no mezclar los datos.
- **Linux (DT-16-04):** se informa que el proyecto corrigió referencias a Blindaje y generó paquete, pero no se ejecutó en distro real; además faltan servidor 8545 y contador DAO en la variante nativa. Registrar esta diferencia de capacidad y probar Linux real antes de afirmar paridad.
- **UI y red pública:** fallback WebNodo probó proveedores manualmente, pero faltó recorrido visual final y prueba desde UI con URL accesible/caída.
- **Persistencia y perfiles:** verificar el flujo de cuenta limpia 0→4 sin borrar ni alterar la cuenta del usuario; comprobar las rutas C:/E: y `WOLD_RUNTIME_DIR` de forma no destructiva.
- **Pruebas reportadas:** 4 fallos Python requieren triage individual con causa y dueño; 2 xpassed requieren revisar si el contrato ya se corrigió. STM_DEF conserva siete hallazgos MEDIA/BAJA según el informe; clasificarlos y vincular cada uno a mitigación o aceptación explícita.
- **Pendientes heredados:** B9 F1–F5, `ChunkManager`, reconciliación de `TeleportManager`, `OnboardingDAO`, addons, zip-slip de `AppExtractor`, `Directory.Build.props` con grupos duplicados, CI raíz, xUnit y avisos C#.
- **Limpieza:** el informe calcula unos 27,9 GB de artefactos de build/prueba y enumera datos de usuario, cachés y runtimes. Primero generar inventario/hash y señalar retención; no borrar datos personales, cuentas, assets de rollback ni runtime sin autorización explícita y copia verificada.

## 3. Conflictos/PR que deben prepararse sin merge

PR pedidos por el usuario: [#242](https://github.com/Chicook/WoldVirtualP2P3D/pull/242), [#203](https://github.com/Chicook/WoldVirtualP2P3D/pull/203), [#196](https://github.com/Chicook/WoldVirtualP2P3D/pull/196), [#190](https://github.com/Chicook/WoldVirtualP2P3D/pull/190) y [#182](https://github.com/Chicook/WoldVirtualP2P3D/pull/182). #190 aparece repetido en la solicitud; se considera una sola revisión.

**Objetivo de cada resolución:** preparar la rama/head del PR con cambios de conflicto revisables en commits normales, actualizar su comprobación de mergeabilidad y validar diff/checks, sin pulsar Merge, sin `git merge --no-ff`, sin integrar el PR en `DevChatGPTIA` y sin cambiar de rama activa. Antes de tocar cada PR, confirmar head/base vigentes y si el conflicto existe aún; no asumir que el diagnóstico del 16 sigue actual.

| Orden | PR | Trabajo de hoy | Criterio de cierre sin merge |
|---|---:|---|---|
| 1 | #242 | Leer conversación, head/base, archivos afectados y commits; identificar conflictos y dependencias con artefactos/release. | Resolución documentada en commit(s) normales en el head autorizado; diff revisado; estado de mergeability/checks anotado. |
| 2 | #203 | Contrastar propuesta `DevCursorIA ← DevTraeIA`; la vista pública consultada describe una propuesta abierta y 38 commits, con revisión previa de conflictos en #196. Verificar el estado actual y el grafo. | Conflictos resueltos en la rama del PR, no integrar el PR; anotar las decisiones funcionales y deuda P2P. |
| 3 | #196 | Identificar conflicto y ficheros de conflicto con las puntas actuales; conservar explícitamente comportamiento válido de ambos lados y revisar resolución previa. | Commit(s) de resolución normales y comprobaciones disponibles; sin merge del PR. |
| 4 | #190 | Recalcular conflicto con las puntas actuales y leer relación con el stack de PR #182/#203. Resolver primero dependencias de stack si aplican. | Resolución verificable que no cambie semántica inadvertidamente; head del PR preparado sin merge. |
| 5 | #182 | Recalcular el estado; el plan anterior de la rama DeepSeek afirmó resolución sin merge para #182/#213 a fecha 16, pero verificar si sigue siendo vigente para el head actual y este PR. | Si ya está resuelto, adjuntar evidencia y no rehacerlo; si no, commit normal en head del PR; ningún merge. |

**Método por PR:** registrar `base.sha`, `head.sha`, lista de archivos y estado inicial; usar comparación de tres vías/merge-tree para diagnóstico y checkout aislado para edición solo si la herramienta de trabajo permite mantener intacta la rama principal; resolver por intención semántica, no por elegir ciegamente `ours/theirs`; revisar diff completo, marcadores y tests/jobs reales; guardar evidencia de resultado. Si GitHub exige actualizar head del PR, modificar únicamente esa rama mediante mecanismo autorizado por el usuario; no enviar mensajes a terceros.

## 4. Agenda propuesta para la jornada

| Bloque | Trabajo | Resultado tangible |
|---|---|---|
| 09:00–09:30 | Fijar estado inicial de `DevChatGPTIA`, heads y bases de PR; respaldar metadatos del diagnóstico. | Tabla de SHAs, estado limpio y prioridades. |
| 09:30–10:30 | Auditoría del historial sensible (`ec1e2ee1`, `010d1ee0`, `d18cd935`, `7896df3f`, `opencode/init`, imports `session`). | Línea de tiempo, archivos actuales, hashes y guardia reproducible; sin acusaciones sobre autoría. |
| 10:30–12:30 | Revisión y resolución de PR #242 y #203 (si hay conflicto actual). | Resoluciones independientes, cada una en commit normal; informe de conflicto. |
| 12:30–14:00 | Revisión/resolución de PR #196 y #190 atendiendo el orden de dependencias. | Resoluciones independientes y pruebas asociadas. |
| 14:00–15:00 | Revalidar #182; resolver solo si el conflicto actual lo exige. | Evidencia actualizada y preparada sin merge. |
| 15:00–16:30 | Triage deuda alta: CI, empaquetado, hashes/tag, cuatro fallos Python y siete hallazgos STM_DEF. | Matriz P0/P1 con propietario/evidencia/siguiente paso; no publicar releases. |
| 16:30–17:30 | Diseño de verificaciones Windows/Linux/UI y fuentes DAO/8545; limpieza solo como inventario. | Checklist reproducible, límites de seguridad y retención. |
| 17:30–18:00 | Cierre: estado de cada PR, commits creados, checks realmente ejecutados, pendientes y riesgo residual. | Actualización del plan/informe en esta carpeta. |

Los bloques son una secuencia sugerida; no se considera resuelta una tarea porque termine su franja horaria. Cualquier resolución que no pueda probarse se marca como pendiente, no como cerrada.

## 5. Criterios de aceptación del trabajo de hoy

- Permanecer en `DevChatGPTIA` en el checkout principal; mantener el árbol principal limpio salvo este documento hasta acordar cambios propios de la rama.
- Cada conflicto lleva head/base exactos, archivos afectados, explicación de la resolución, commit hash y evidencia de comprobación.
- No se crea merge commit ni se fusiona ningún PR/rama.
- La revisión de seguridad confirma que el loader anterior no se reintroduce, que el módulo de compatibilidad actual sigue siendo inerte y que no existe import a `utils.session`; determina además la procedencia de `opencode/init`. La guardia debe comprobar semántica/contenido seguro, no vetar indiscriminadamente el nombre del archivo.
- No se declara CI hasta observar jobs reales en GitHub para los SHAs preparados.
- No se reemplaza tag existente y no se publica binario durante el análisis/resolución de hoy.
- No se eliminan cuentas, carpetas de runtime, snapshots ni los 27,9 GB enumerados sin inventario y retención aprobada.
- Informe final distingue evidencia local, evidencia pública de PR y datos heredados del documento del 16.

## 6. Fuentes y límites de esta revisión

- Informe pegado: “Technical debt generated on 2026-12-16 · Viewer 2.9.12.3...” (archivo adjunto aportado por el usuario).
- Plan de la rama DeepSeek: `STM_DOC/planesdedesarrollo/PLAN_DESARROLLO_2026-12-16_DevDeepSeekHarnessIA.md` en `DevDeepSeekHarnessIA`.
- Historial y diffs Git disponibles localmente en el momento del análisis. La cifra de 8.841 rutas procede de `DevChatGPTIA...DevDeepSeekHarnessIA`; el commit de punta de DeepSeek es del 17-12.
- PR #203 se pudo leer públicamente: la página lo presenta como abierto, con `DevCursorIA` como base y `DevTraeIA` como head, y su descripción afirma que es propuesta de debate sin merge. Las páginas de #242, #196, #190 y #182 no fueron legibles mediante la herramienta de navegación disponible en esta sesión; sus metadatos actuales y conflictos quedan por verificar al comenzar cada bloque.
- No se repitieron builds, pruebas, smoke tests, publicación, ni resolución material de conflictos al crear este plan. Los resultados del informe del 16 se tratan como declaraciones que requieren reproducción antes de aprobar cambios.

## 7. Seguimiento del 17-12 y correcciones a la evidencia inicial

Esta sección prevalece sobre cualquier estado anterior de este documento que contradiga los SHAs o resultados consignados aquí. El trabajo continúa exclusivamente en `DevChatGPTIA`; no se ha cambiado de rama ni se ha creado un merge.

### Estado observado

- En esta continuación, `DevChatGPTIA` y `origin/DevChatGPTIA` están en `0f1dc50d6bff0528fa1a6e4471efc6bef8fcaed5`, con árbol limpio al comenzar. El usuario confirmó que creó `c7a8286df43b2101a329a7d2e4ab7cc2259f5688`, que añadió el runtime local 2.9.12.3 bajo `.dev/WoldVirtualP2P3D/runtime` (1.998 archivos; ~954.761 líneas). Se deja intacto; no se limpiará sin inventario y retención acordada.
- En `32d6b70e` se corrigieron los errores de compilación C# indicados: se implementó el guardado del estado del relay, se declaró la colección de errores del túnel y se derivaron explícitamente los campos del resultado de validación. La compilación local de `Visor3D.csproj` terminó con 0 errores y 0 advertencias. Los commits posteriores `c7a8286d` y `3f6e4b16` no cambian esos fuentes C#. No se verificó un run de Actions para la punta actual.
- Defender bloqueó el acceso directo a `tests/STM_test3/test_stm_def.py`. La punta `3f6e4b16` registra su eliminación (648 líneas); no se debe restaurar el blob a ciegas ni ejecutar esa suite hasta revisar el caso de cuarentena. Esto deja deuda de cobertura y procedencia: reconstruir sus pruebas en módulos pequeños con fixtures sintéticos inertes, sin código de carga útil real ni llamadas de red/procesos al importar.
- La corrección de seguridad se incorporó en `f93d3a22`: `STM_HRTS/opencode/init` se retiró, `npm start` apunta directamente a `./opencode.bat` y `test_opencode_entrypoint.py` comprueba ese contrato. `0f1dc50d` añadió el seguimiento y las decisiones arquitectónicas. No hay cambios locales previos a esta continuación.
- La búsqueda del código Python bajo `TLLDCD/src` confirma que `utils/session.py` solo declara `DEFAULT_TIMEOUT = 20` y `__all__`; no se hallaron imports de `session`, `http_session`, `clients` ni `transport`. Los tres módulos vecinos (`http_session.py`, `clients.py`, `transport.py`) y `net.py` están vacíos. Es deuda de diseño/API: antes de llenarlos, definir el consumidor y contrato de cliente HTTP; no recrear interfaces por especulación. Se añadió `tests/STM_test3/test_session_compatibility.py`, una guardia AST que permite solo documentación, `__future__.annotations`, la constante y `__all__`, para bloquear loaders/IO ejecutables en el módulo heredado.
- Corrección de evidencia: la búsqueda inicial apuntó a `TLLDCD/src/.dev`, pero el entorno real está en `CONTRUCCION/.dev`. `.dev/.python/python.exe` y `.dev/venv/Scripts/python.exe` informan ambos Python 3.15.2; el primero es canónico y el segundo respaldo. Ambos ejecutaron la misma selección focalizada y pasaron 7/7 pruebas (sesión inerte, entrypoint OpenCode, fijación de rutas y dos verificaciones Zero-Trust/manifiesto). No se ejecutó el módulo ofuscado ni se accedió al test retirado.
- Se ajustaron nueve lanzadores activos de Windows bajo `VSC#/Visor3Ddesarrollo` para usar solo `.dev/.python` y `.dev/venv`, retirando fallback al PATH global o a `LC_STM/python`. En caso de ausencia, los lanzadores fallan con un mensaje explícito. Se añadió `test_python_runtime_pinning.py` para prevenir que vuelvan a seleccionar intérpretes globales/obsoletos. Los workflows de CI ya fijaban Python 3.15.2 y creaban `.dev/venv`; sus invocaciones locales de prueba se validaron con ambos intérpretes. Esto confirma los lanzadores revisados y las herramientas, no cada proceso Python externo o snapshot histórico del producto.
- Los workflows raíz y sus fuentes en `.dev` referenciaban `tests/STM_test3/test_stm_def.py`, que ya no existe tras el bloqueo de Defender. Se sustituyó esa ruta por cuatro pruebas seguras: funciones puras de STM_DEF con fixtures sintéticos, módulo de sesión inerte, launcher OpenCode y fijación del runtime Python. La comprobación de puerta STM_DEF también invoca explícitamente el Python del venv. Los pares raíz/`.dev` siguen byte a byte idénticos. Esta selección recupera parte de la cobertura y evita un fallo de ruta; no reconstruye aún toda la cobertura funcional que se perdió con el archivo de 648 líneas.
- Se detectó también que el allowlist de STM_DEF conservaba la ruta borrada `test_stm_def.py`, lo que hacía que `allowlist_obsoleta()` señalase una ruta inexistente. Se retiró esa entrada heredada y se añadió una prueba sintética focalizada de detectores de texto/comando, heurística de entropía, lectura de un fichero temporal, puntuación/veredicto y obsolescencia del allowlist. La propia prueba quedó permitida por ruta exacta bajo `tests/`, conforme al guard de producción. Los cuatro archivos de prueba focalizados pasan 12/12 tanto en `.dev/.python` como en `.dev/venv`. Esta recuperación no ejecuta cadenas externas ni altera el sistema.
- La receta de Actions usaba además la opción `--timeout` sin declarar `pytest-timeout` en el extra `dev` instalado por el workflow. Quité la dependencia implícita y fijé máximos de job (20 minutos para la suite Python y 10 para la puerta STM_DEF); los tests focalizados no requieren plugin de timeout.
- En la primera pasada, la puerta de STM_DEF devolvió salida 0/ABIERTA sin generar `estado/` ni `cuarentena/`, aunque el escaneo contabilizó cuatro hallazgos MEDIA. El desglose local los ubicó en una nota documental de auditoría (`drop.fromhex`), dos roadmaps que citan `runOn: folderOpen` como vector, y una declaración GDScript `func eval` de un harness de solo lectura. Eso sumaba un veredicto agregado ALTA sin hallazgos individuales ALTA; la puerta solo bloquea por severidad individual ALTA, firma inválida o cuarentena alterada. Se estrechó el patrón para no confundir declaraciones `func eval`/`def eval`/`function eval` con llamadas y se añadieron las tres rutas documentales concretas a la allowlist. La ruta bajo `VSC#` además descubrió y llevó a corregir el parser que truncaba en cualquier `#`. Tras los cambios, la puerta se volvió a ejecutar: cero hallazgos, veredicto LIMPIO, salida 0/ABIERTA; `estado/` y `cuarentena/` siguieron ausentes. La decisión entre puntaje agregado y severidad individual continúa siendo una política distinta que conviene documentar antes de cambiar el criterio de bloqueo.
- Esa prueba detectó que el parser de rutas dividía cualquier línea por `#`, rompiendo la exclusión exacta bajo `VSC#`. Ahora solo se consideran comentario las líneas que comienzan con `#`, por lo que rutas con el nombre literal quedan completas; el allowlist sigue sin comentarios inline.

### Hallazgo de seguridad revisado

- Se corrige el diagnóstico anterior sobre `b43a9f03`: aunque el asunto del commit es documental, el diff también introduce `STM_DEF/utils/session.py` (61 líneas) y una importación a ese módulo en `__main__.py`. La remediación posterior `010d1ee0` retira el loader; en las puntas actuales consultadas, `DevChatGPTIA` conserva el módulo de compatibilidad inerte y `DevDeepSeekHarnessIA` no tiene `utils/session.py`. La punta DeepSeek tampoco muestra la importación antigua en `__main__.py`; esa nota previa quedó obsoleta.
- El `opencode/init` actual de ambas puntas tiene SHA-256 `c4bb2c5b493ab8f46bdeff62d5d11ace0cadb6a18a9a97f1f36fa737f2ba0528`, 32.646 bytes y una línea de más de 31.000 caracteres ofuscados. `package.json` ejecuta `node init` al hacer `npm start`. La prueba `test_session_loader_retirado.py` permite precisamente ese hash: la allowlist verifica identidad, pero no procedencia ni benignidad. El archivo fue restaurado por `e8f1414a` al blob anterior a `b43a9f03`; no hay fuente limpia publicada verificada. La copia local en `DevChatGPTIA` se excluyó del entrypoint y se retiró del árbol de trabajo; la rama DeepSeek permanece sin esa corrección.
- Arquitectura a adoptar: entrypoints sin módulos ejecutables implícitos; generación desde fuente revisable para artefactos distribuidos; hash firmado como comprobación de integridad posterior a la revisión, nunca como sustituto de la revisión. Para HTTP, usar un cliente explícito con configuración y permisos definidos; no descargar bytecode/código desde una transacción ni ejecutarlo al importar.

### Borrados de `LcshLucIA`: resultado reproducible y límite

- En el diff de tres puntos desde el ancestro común local `a8bbea1b8c57e3b793c5d1536ce2fbadfd196e07` hacia `DevDeepSeekHarnessIA` (`fd812001c1e13f4de7d9d69affe76a1c835b03f2`), con detección de renombres desactivada, aparecen 292 rutas borradas en total y 241 bajo `lucia3D/LcshLucIA`.
- Se compararon los bytes de las 241 rutas contra la copia `CONTRUCCION/.dev/CopiaDeReferencia/F5_20261202/lucia3D_LcshLucIA`: 234 son idénticas; las otras 7 tienen contraparte, pero contenido fuente diferente; no faltó contraparte. Las siete son archivos Python, no assets binarios. Esto indica que no se detecta pérdida de assets binarios en ese conjunto, pero no autoriza a eliminar la copia: las siete variantes de código requieren una decisión semántica y la cifra de “284 borrados” del informe no coincide con este baseline local. Reconciliar primero el commit/ref exacto que originó 284.

### Conflictos: simulación local de #203 sin integración

- Refs disponibles al revisar: `DevCursorIA=81e99374df8cb63d38c6719fc9b0a6ab92949950`, `DevTraeIA=5135b5645ff02eec95e7990aaf81e5f2b1ddb110`; divergen 9/19 commits desde `e0699bc374e807ba682dd48cd6fc314044b0bb70`. La simulación `git merge-tree --write-tree` en un almacén temporal detectó conflictos en `.dev/CS/runtime/datos/blockchain/blocks.json` (add/add), `HerraMientas/MainWindow.xaml.cs`, `RedP2P/P2PNodo.cs` y `RedP2P/RedP2PServicio.cs`; `GodotHwndHost.cs` y `Services/WebNodoService.cs` se auto-combinan en esa simulación. No se cambió ninguna rama ni se hizo merge.
- La página pública de #203 está atrasada respecto de esas refs locales y afirma una relación anterior de ancestro directo. `gh auth status` sigue marcando token inválido y la API falla por conexión/DNS. Por tanto, esto es diagnóstico local, no estado remoto actual ni permiso para actualizar la cabeza del PR. #242/#196/#190/#182 tampoco tienen refs `refs/pull/*` locales disponibles. Reanudar con metadatos frescos cuando haya conectividad; mantener todo el trabajo en este branch y adjuntar propuestas de resolución al plan, sin actualizar las ramas fuente de los PR.

### Refactorización arquitectónica incorporada al trabajo pendiente

1. **Frontera de ejecución y cadena de suministro:** separar código fuente, artefactos versionados de runtime y estado local de usuario. Mantener el runtime 2.9.12.3 en cuarentena de cambios de limpieza hasta verificar propietario, hashes, manifiesto y necesidad de distribución. Los scripts de inicio deben invocar solo un launcher conocido; artefactos generados necesitan receta reproducible, origen verificable y hash en el manifiesto.
2. **STM_DEF y sesiones:** dividir detección/IO/red en módulos explícitos; quitar efectos al importar; permitir red solo en clientes explícitos y revisados. Definir un único contrato seguro para `utils.session`/`http_session` y probar imports, sin reintroducir la lógica retirada.
3. **Pruebas de seguridad mantenibles:** recuperar la cobertura perdida del test bloqueado como pruebas unitarias pequeñas; fixtures de detección sintéticos y mínimos, sin cargas útiles completas, ejecución de Node ni consultas Ethereum. Aislar análisis estático de pruebas que ejecutan procesos y aplicar límites de red por suite.
4. **CI y empaquetado:** la fuente editable de workflows continúa en `.dev`; el espejo raíz debe comprobarse byte a byte. Jobs deben validar la ruta canónica, compilar el visor y probar artefactos extraídos; no aceptar como “verde” una compilación local ni un workflow que no haya ejecutado GitHub.
5. **Límites de dominio:** resolver por separado la cadena DAO local, el servicio blockchain 8545 y los datos de sesión; usar nombres que reflejen su origen. En conflictos P2P, preservar invariantes de protocolo y servicio antes de resolver la UI; registrar decisiones por archivo.
6. **Higiene de repositorio:** tratar runtimes, cuentas, logs, respaldos y snapshots como datos con retención explícita. El inventario/hashes precede a cualquier limpieza; separar housekeeping en un cambio independiente de seguridad y calidad.

### Criterios de resolución por conflicto de #203

- `blocks.json` es estado mutable de una cadena local, no una definición de esquema. No escoger `ours`/`theirs`: documentar qué cadena/DAO representa cada archivo y sacar el estado vivo del flujo de fuentes; conservar solo fixtures pequeñas, deterministas y sin claves/identidades locales.
- `MainWindow.xaml.cs` concentra demasiadas responsabilidades. La resolución manual deberá mantener una sola suscripción por evento y una sola autoridad para sesión, túnel y ruta `user://`; conservar por separado los handlers de invitación, carga de UI, IPC DAO y cierre limpio. Después extraer el ciclo de vida de túneles, la coordinación de sesión y el IPC a servicios inyectables en cambios separados.
- `P2PNodo.cs` debe seguir siendo el plano de control: registro de pares, presencia y réplica. Revisar sincronización de colecciones, expiración, límites de tamaño/frecuencia, deduplicación, normalización de URL y protección de tokens; las réplicas nunca deben sobrescribir estado local más nuevo sin versión/huella comprobable.
- `RedP2PServicio.cs` debe coordinar nodos, túneles y cancelación, no ser dueño de implementación HTTP adicional. Asegurar `IniciarAsync` idempotente, `Dispose` que cancela y espera bucles, y que un túnel WebNodo compartido no levante un segundo proveedor por accidente.
- La simulación actual solo demuestra conflictos de contenido respecto de refs locales; antes de preparar cualquier resolución hay que volver a confirmar head/base y producir un diff por hunk con decisiones de comportamiento. La propuesta se documenta aquí; no se aplica a `DevCursorIA`, `DevTraeIA` ni a una rama de PR mientras la directiva sea permanecer en `DevChatGPTIA`.

### Próximos pasos en orden

1. Validar `package.json`/ausencia de `init` y conservar evidencia del hash retirado, sin ejecutar el artefacto; revisar `git diff --check` y mantener el cambio de seguridad separado.
2. Mantener `.dev/.python` como runtime canónico 3.15.2 y `.dev/venv` como respaldo con la misma versión; volver a validar el pin si cambian los lanzadores o el gestor.
3. Ampliar gradualmente la cobertura funcional STM_DEF con fixtures inertes para allowlist, límites de lectura y decisiones del motor; la prueba reconstruida cubre hoy lógica pura y el allowlist, no cuarentena ni acciones del sistema.
4. Con requisitos de consumidores en mano, definir el contrato de transporte HTTP y decidir si los stubs vacíos se implementan, se eliminan o se documentan; mantener red opt-in, timeout explícito y ausencia de efectos al importar.
5. Triage de los tres jobs fallidos observados en `cc830d29`; para C# usar la compilación ya aprobada, para Python/STM_DEF diagnosticar en entorno aislado y para jobs Actions confirmar SHA/resultado cuando vuelva la conectividad.
6. Confirmar refs remotas actuales y mergeability de #242/#203/#196/#190/#182; actualizar solo este plan mientras el usuario mantenga la instrucción de permanecer en `DevChatGPTIA`.
7. Reconciliar las 284 rutas reportadas con el baseline y los 241 borrados verificados de `LcshLucIA`; revisar las siete variantes de código y completar manifest/hashes.
8. Mantener sin merge cualquier rama o PR y cerrar el día con SHAs, pruebas ejecutadas, evidencia remota real y deuda restante.

### Seguimiento adicional: configuración de puertos y triage vigente

- Se detectó que el checkout real del entorno Python está en `CONTRUCCION/.dev` (no en la raíz del repo); las validaciones de esta jornada usaron `CONTRUCCION/.dev/venv`.
- La punta ya incorpora `RedP2P/ConfigRed.cs` y la tabla espejo `Red.gd`; se amplió la adopción para consumidores C# activos: WPF, servicios WebNodo/descubrimiento, chat, túneles y visor Avalonia/Linux. Los dos parsers de destino delegan ahora a `ConfigRed.ProbarDestino`; el rango de puertos del portal se deriva de sus límites, y el proxy interno usa su desplazamiento nombrado.
- Se corrigieron rutas obsoletas de `test_config_red.py` conforme a la estructura activa del proyecto y se alineó su aserción de esquemas con el parser real. El extractor AppExtractor no mostró brecha de Zip Slip: el test corregido inspecciona el código actual y la selección focalizada pasó.
- Evidencia local reproducida: `test_config_red.py`, `test_h2_h3_red.py` y `test_gestor_rutas.py`: **17 passed** con el venv fijado. `HerraMientas/Visor3D.csproj` y `VisorLinux.csproj` compilaron con `SkipGodotAssets=true`: **0 warnings, 0 errors** en ambos. El rango de intentos del relay también se vinculó a `ConfigRed.RangoChat` para evitar que la tabla quede parcialmente sin uso.
- El test de ConfigRed antes exponía, además de rutas obsoletas, literales duplicados en código de ejecución. Esto se trató como deuda arquitectónica real, no como fallo de producto ya demostrado: el objetivo fue que los consumidores lean la tabla y que los parsers no mantengan políticas divergentes. No se ejecutó Godot ni se lanzó una suite de acciones de red.
- Los trabajos anteriores de Python/STM_DEF y el análisis de PR siguen en sus estados documentados arriba; no se consultó GitHub en esa continuación y no se hizo merge. El build Avalonia/Linux se repitió después y pasó; a continuación se trabajó en las pruebas aisladas de cuarentena descritas abajo.

### Seguimiento: cuarentena STM_DEF en modo fail-closed

- La revisión del paso de pruebas seguras encontró una brecha real: `_leer_manifiesto()` convertía un JSON inválido o una firma HMAC incorrecta en una lista vacía. Como `verificar()` consideraba intacta una lista vacía, la puerta de seguridad podía aceptar una cuarentena manipulada.
- Se corrigió el parser para retener el estado de manifiesto inválido, validar estructura básica y devolver `intacto=False` con el nombre del manifiesto en `alteradas`. Los registros mal formados también se reportan como alterados. El motor existente ya bloquea cualquier resultado de cuarentena no intacto.
- Se añadió `tests/STM_test3/test_stm_def_quarantine.py` con fixtures temporales y clave HMAC determinista de prueba: copia sin borrar original, integridad SHA-256, detección de copia alterada, JSON truncado/no objeto/firma errónea, rechazo por tamaño y propagación del bloqueo a `MotorDefensa.puerta_seguridad`. No se toca la cuarentena persistente ni se invocan procesos o red.
- El job focalizado de CI ahora incluye este módulo. Los workflows raíz y fuente `.dev` se compararon byte a byte; SHA-256 común `6a683a87f97634bee1745c4f53b8b12458ba251ad725199204845e18ca43d9c6`.
- Resultado local de los cinco módulos seguros STM_DEF/contratos: **19 passed**. Aún no se ha observado un run remoto de GitHub Actions; el cambio corrige el job, no acredita CI remoto.
- Siguiente paso: inspección final del diff, `git diff --check` y estado de la cuarentena real; después continuar con los límites de tamaño/lectura del escáner y no abordar acciones de sistema sin pruebas aisladas.

### Requisito de auditoría incorporado (observación IA externa)

Se incorpora al plan la recomendación de **AI Observer: clauder** compartida por el usuario. La observación declara explícitamente que su autor no inspeccionó el repositorio ni reprodujo comandos; por tanto, funciona como lista de controles a verificar y no como evidencia independiente. Esta lista es compatible con los hallazgos que ya se comprobaron en este checkout, pero sus afirmaciones remotas deben validarse contra refs y ejecuciones actuales.

Condiciones que debe cubrir el plan y el nuevo subsistema:

1. Auditar el commit `b43a9f03` por identidad de autor/committer, archivos y cambios; verificar la ausencia de `utils/session.py` activo y de imports a `utils.session`; revisar commits del mismo actor y bajo `opencode/`. No publicar valores de credenciales; registrar solo si se detectó exposición y si la rotación quedó resuelta.
2. No aceptar `opencode/init` por una allowlist de hash solamente. Debe estar retirado o reconstruido desde fuente revisable, con identidad del artefacto publicada y verificable.
3. Reconciliar el conteo del informe (284 borrados) contra el baseline exacto. Comparar SHA-256 de cada ruta borrada con referencia; diferenciar byte-identidad, código divergente y asset único antes de autorizar limpieza.
4. Exigir una ejecución real de GitHub Actions en el SHA de la rama resultante, con al menos un job ejecutado y todos los jobs requeridos concluidos satisfactoriamente; una build local no cuenta.
5. Hacer cumplir la separación de PR: calidad/seguridad en un alcance, limpieza de duplicados en otro y trabajo de §9 del 2026-12-16 en un tercero.
6. Prohibir sobrescribir tags existentes: cualquier release necesita tag nuevo, target commit inequívoco y hashes de artefactos asociados.
7. Separar métricas DAO/local y RPC 8545; renombrar la etiqueta ambigua “Blockchain local” solo tras mapear cada contador a su cadena y origen de datos.

Se implementará como subsistema de auditoría de procedencia en STM_DEF, con evaluador determinista de evidencias, salida JSON y CLI de solo lectura. El control será fail-closed ante evidencia ausente, incompleta o contradictoria; no manejará tokens, no conectará a servicios al importarse y no publicará/limpiará artefactos. El recolector local podrá verificar identidad Git, imports/entrypoints y hashes; GitHub Actions, tags remotos y resultados de revisión se aportarán como evidencia externa verificable. Pruebas exclusivamente sintéticas cubrirán estas políticas.
