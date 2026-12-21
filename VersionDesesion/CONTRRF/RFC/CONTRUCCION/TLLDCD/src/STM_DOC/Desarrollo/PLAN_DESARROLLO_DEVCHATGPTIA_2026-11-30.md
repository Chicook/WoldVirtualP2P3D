# Plan de desarrollo y corrección — DevChatGPTIA

**Fecha de revisión:** 2026-11-30  
**Rama revisada:** `DevChatGPTIA`  
**HEAD:** `7c19644e` — merge del PR #148 desde `DevAntigravityIDEIA`  
**Estado local al revisar:** limpio y alineado con `origin/DevChatGPTIA`.

**Ejecución del plan:** Fase 0 completada; Fase 1 implementada en archivos, pendiente de ejecución de CI; correcciones estáticas prioritarias de Fase 2 aplicadas. El usuario fijó `.dev` como frontera obligatoria de configuración y artefactos Python, con Python 3.15.2.

## 1. Alcance y conclusión

La rama contiene trabajo reciente de visor, túneles y watchdog SSH, puente LucIA, servicios, mundo Godot y Comunidad/Proof of Presence. El último commit propio visible en la punta es un merge amplio; la rama incluye una diferencia de **602 archivos (+115.896/−1.930 líneas) respecto de `main`**, además de árboles históricos y de taller. Eso hace difícil saber qué fuente es ejecutable y cuál es referencia.

La prioridad inmediata no debe ser añadir nuevas funciones. Primero hay que establecer una línea base reproducible, aclarar qué árbol se compila y qué documentación describe este HEAD, y después cerrar los riesgos de actualización, red y seguridad con pruebas repetibles. Este análisis es estático: no se ejecutaron compilaciones ni pruebas, por lo que los riesgos indicados como “por reproducir” no se presentan como fallos confirmados en esta punta.

## 2. Hallazgos de la revisión

### Confirmados en el árbol/documentación

1. **Documentación desfasada e inconsistente.** El README raíz todavía anuncia v2.8.1, describe el estado con fechas de octubre y afirma que sólo queda una instantánea consolidada. En paralelo, la punta integra trabajo posterior (incluido PR #148) y el árbol contiene rutas de `TLLDCD`, `Refactorizacion`, versiones de refuerzo y código de Comunidad. Las instrucciones y el mapa del proyecto no identifican una única fuente de verdad para este HEAD.
2. **La punta de la rama es un merge masivo.** La integración reciente incorpora cientos de archivos, varias generaciones del visor y cambios de subsistemas distintos. Sin inventario de procedencia ni matriz de compilación, es fácil arreglar un snapshot no publicado o duplicar código.
3. **No hay garantía visible de CI efectivo desde la raíz.** La documentación describe un workflow ubicado dentro del árbol de código, fuera de `.github/workflows` en la raíz, y una ruta de pruebas que ya no coincide. Esto debe comprobarse contra todos los workflows actuales, pero si sigue así, las validaciones no son automáticas.
4. **La evidencia de prueba está mezclada con afirmaciones históricas.** README y planes citan resultados, versiones y fechas antiguas. No hay una matriz que relacione cada afirmación con el commit, el árbol, el comando y el artefacto que la produjo.

### Riesgos heredados que se deben verificar antes de etiquetarlos como bugs actuales

- La deuda del plan de desarrollo señala cobertura insuficiente de reanudación OTA, validación del hash de extracción en el primer arranque, IPv6 en descubrimiento LAN y prueba de red con dos equipos. Hay que inspeccionar la implementación vigente y reproducir cada caso.
- El mismo documento menciona riesgos históricos del vault Python, el shim IPFS y la seguridad de las herramientas de mantenimiento. No se debe asumir que los componentes siguen activos ni que el comportamiento descrito permanece igual sin contrastarlo con el código actual.
- Se documenta lógica grande de identidad/anti-rollback, TPM, IPC, WebNodo y watchdog de túneles. Dado el impacto de esos límites, requieren revisión de amenazas y pruebas negativas; el volumen de código por sí solo no demuestra seguridad.
- La conexión multiusuario, chat, voz/webcam y construcción se describen como pendientes de validación física entre equipos en documentación anterior. El estado debe actualizarse sólo con evidencia reciente de esta rama.

## 3. Plan priorizado

### Fase 0 — Congelar y mapear la línea base (P0)

1. Inventariar todos los `*.sln`, `*.csproj`, `project.godot`, `pyproject.toml`/`pytest.ini`, workflows y scripts de publicación.
2. Elegir para cada producto (visor Windows, visor Linux, mundo Godot, servicios y LucIA) la ruta canónica, versión, punto de entrada y comando soportado. Etiquetar el resto como snapshot, prototipo o archivo histórico.
3. Trazar los archivos del PR #148 a sus subsistemas y documentar qué se compila y empaqueta realmente. No borrar snapshots durante esta fase.
4. Corregir el README y los mapas para que sus rutas, versión/estado y fechas coincidan con la rama, distinguiendo código presente, código empaquetado y funciones verificadas.

**Cierre:** una persona nueva puede localizar un solo proyecto ejecutable por producto y reproducir sus comandos desde una guía vigente; no hay afirmaciones de versión heredadas sin etiqueta histórica.

**Resultado aplicado:** el mapa permanece en [`MAPA_LINEA_BASE_DEVCHATGPTIA.md`](MAPA_LINEA_BASE_DEVCHATGPTIA.md), junto a este plan. Se distinguieron la release v2.9.6 (cuyo commit no es ancestro de esta rama), el visor WPF/Linux, el proyecto Godot y la vista previa DAO 2.9.3 independiente. README ES/EN enlazan a esta ubicación y separan el estado publicado del estado de rama. Python quedó fijado al intérprete `.dev/.python` 3.15.2; la caché raíz solicitada se retiró tras redirigir los lanzadores.

La raíz `.dev` ahora resuelve sus rutas mediante `GestorRutas` y `RUTAS`, documentados en la guía `.dev`. Las rutas históricas quedan como aliases compatibles; la migración completa de cada consumidor se hará gradualmente.

### Fase 1 — CI mínimo y diagnóstico reproducible (P0)

1. Colocar workflows operativos en `.github/workflows/` raíz y corregir sus working directories/rutas de prueba.
2. Separar jobs rápidos (validación de rutas, análisis Python, build de proyectos C# y parseo/importación Godot) de los jobs dependientes de Windows, Linux o assets locales.
3. Hacer que las pruebas fallen con código distinto de cero y adjunten logs/versiones de SDK; no declarar éxito por salida textual ni por mocks que eluden la operación real.
4. Publicar una matriz de lo ejecutado y lo omitido por falta de assets, dispositivo o sistema operativo.

**Cierre:** cada PR recibe señal automática y reproducible, y el reporte identifica claramente límites del runner.

**Decisión de ubicación del usuario:** los workflows quedan únicamente en `.dev/.github/workflows`; un módulo de `modulos` fija e informa esa ubicación y `gestor_entorno.py` lo importa. La carpeta `/.github` se retiró de la raíz por petición expresa. GitHub Actions solo descubre workflows en `/.github/workflows`, así que la CI remota deja de activarse mientras se mantenga esta ubicación exclusiva.

**Implementado en archivos:** la CI fuente usa Python 3.15.2 y ubica venv, pip, bytecode y pytest bajo `.dev`; se eliminó `continue-on-error` de la suite completa. Se añadió compilación WPF sin assets locales y pasos de selftest/xUnit. No habrá ejecución automática desde GitHub mientras no se reponga `/.github/workflows`. No se ejecutaron pruebas en esta sesión.

### Fase 2 — Corregir rutas de alto impacto (P0/P1)

**Correcciones de seguridad y diagnóstico aplicadas en esta sesión:** se retiró `STM_DEF/utils/session.py`, cuyo código hacía una petición a datos de transacciones Ethereum, escribía JavaScript a un temporal e intentaba ejecutarlo con Node. También se eliminaron sus imports de nivel superior en `STM_DEF/__main__.py` (eran innecesarios y la importación de `utils.session` podía fallar tras retirar el módulo). La auditoría disponible documenta este patrón como cargador remoto crítico; esta edición elimina ese vector del árbol de trabajo, pero todavía falta revisar imports indirectos y validar por CI en un entorno aislado. El gestor del visor ahora busca la DLL por patrón de nombre derivado de la versión y compila su build diagnóstico con `SkipGodotAssets=true`, evitando la ruta de nombre obsoleta `v2.8.4` y el requisito de asset local para ese modo.

**OTA/extracción — corrección estática:** la reutilización de una extracción aceptaba como válido un marcador sin `godot_sha256`, porque el hash vacío se consideraba éxito. Ahora ese estado debe invalidar la caché y provocar extracción de nuevo. El flujo también falla explícitamente si no aparece el ejecutable de Godot o si no puede calcularse su hash antes de guardar el marcador.

La descarga OTA rechazaba digests ausentes o incorrectos, pero el aplicador volvía a buscar cualquier `.exe` en la carpeta y no verificaba contra el estado persistido. Ahora el nombre se restringe a un `.exe` simple y el aplicador exige que nombre, ruta, tamaño y SHA-256 coincidan antes de crear el script de reemplazo. La aceptación por CI y la revisión de quoting del `.bat` siguen pendientes.

1. **OTA y extracción:** verificar política fail-closed ante digest ausente/incorrecto, descargas truncadas, reanudación, rollback, archivos temporales y hash de los componentes extraídos tanto en primera ejecución como en reutilización.
2. **Red y túneles:** validar análisis de endpoint IPv4/IPv6/hostname/puerto, cancelación y cierre de procesos, expiración de URL, reintentos y límites de recursos. Evitar que fallos parciales de SSH dejen procesos o estado obsoleto.
3. **WebNodo/API:** cubrir autorización, límites por IP, rutas malformadas, concurrencia, respuestas de error y consistencia de la versión/asset anunciado después de OTA.
4. **Identidad/sesión:** probar reinicio, migración y estados intermedios con almacenamiento temporal; documentar degradaciones y recuperación antes de cambiar datos persistentes.
5. **Python/almacenamiento:** confirmar que toda ruta de cierre preserva datos hasta que una restauración comprobable tenga éxito. Si IPFS, vault o herramientas destructivas no pertenecen al flujo activo, marcarlos explícitamente como no activos en vez de mantener promesas ambiguas.

**Cierre:** cada caso de fallo tiene prueba automatizada o un procedimiento manual repetible con resultado y evidencia asociados al commit.

### Fase 3 — Prueba de integración real (P1)

1. Ejecutar dos instancias/equipos en LAN: descubrimiento, conexión, identidad/avatar, desconexión y reconexión.
2. Repetir por túnel público: invitación, llegada al host, caída/reinicio del túnel y estado del portal.
3. Validar chat, voz/webcam y construcción por separado; verificar autoridad del host, permisos, datos sincronizados y limpieza de sesión.
4. Ejecutar OTA desde una versión anterior soportada y comprobar el primer arranque posterior, tanto con sesión como sin ella.
5. Repetir humo del visor Linux en Ubuntu y del mundo Godot en headless; las pruebas de interfaz quedan identificadas aparte.

**Cierre:** se conservan logs, versión/commit, topología y resultados. “Implementado” y “probado en dos máquinas” permanecen como estados diferentes.

### Fase 4 — Seguridad, deuda y reducción de complejidad (P1/P2)

1. Revisar fronteras de confianza de anti-rollback, TPM, almacenamiento, IPC, firmas, tokens y datos personales; especificar atacante, propiedad protegida y recuperación.
2. Revisar secretos y fixtures sin imprimir sus valores; reemplazar datos sospechosos por fixtures sintéticos y definir rotación si hubo exposición.
3. Consolidar duplicación únicamente después de mapear dependencias y seleccionar la ruta canónica. No eliminar variantes sólo por parecer duplicadas.
4. Medir arranque, FPS, tamaño del paquete y recursos de red con procedimiento repetible; optimizar sólo con una línea base.
5. Mantener la economía/blockchain, la integración nueva de LucIA y otras funciones de producto fuera del trabajo de estabilización hasta cerrar P0/P1.

**Cierre:** riesgos aceptados documentados, rutas obsoletas clasificadas y métricas antes/después disponibles.

## 4. Orden de ejecución y entregables

| Orden | Entregable | Prioridad | Dependencia |
|---|---|---:|---|
| 1 | Inventario de proyectos y rutas canónicas | P0 | Ninguna |
| 2 | README/guía de desarrollo alineados con el HEAD | P0 | 1 |
| 3 | CI raíz mínimo y comandos reproducibles | P0 | 1 |
| 4 | Casos automatizados OTA, extracción, red y estado | P0/P1 | 1, 3 |
| 5 | Informe de validación entre equipos y sistemas | P1 | 2, 3, 4 |
| 6 | Revisión de seguridad y decisión sobre deuda heredada | P1 | 1, 4 |
| 7 | Limpieza/consolidación y rendimiento medido | P2 | 1–6 |

Trabajar cada bloque en commits pequeños y trazables; mantener el árbol intacto hasta conocer su función. No publicar binarios, cambiar releases ni integrar ramas como parte de este plan sin autorización específica.

## 5. Límites de esta revisión

- No se ejecutaron tests ni builds; este plan no certifica que el código compile o que los fallos heredados sigan presentes.
- La documentación de desarrollo más detallada consultada conserva una línea base de noviembre anterior y sirve como inventario de riesgos, no como estado actual verificado.
- Próximo paso técnico recomendado: completar la Fase 0 en una revisión separada y, a partir del mapa canónico, convertir los riesgos “por verificar” en bugs reproducibles o descartarlos con evidencia.
