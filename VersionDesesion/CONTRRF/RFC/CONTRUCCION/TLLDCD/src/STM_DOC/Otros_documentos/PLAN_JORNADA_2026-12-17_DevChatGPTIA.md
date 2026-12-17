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
