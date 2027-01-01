# WoldVirtualP2P3D

### DAO 3D y visor de escritorio con conexión P2P en fase de validación

[![Release](https://img.shields.io/badge/release-v2.9.12.6-2ea043?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6)
[![.NET 8](https://img.shields.io/badge/.NET-8-512bd4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com)
[![Godot](https://img.shields.io/badge/Godot-4.x-478cbf?style=for-the-badge&logo=godotengine&logoColor=white)](https://godotengine.org)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-yellow?style=for-the-badge)](LICENSE)

**[Descargar v2.9.12.6](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe)** · **[Releases](https://github.com/Chicook/WoldVirtualP2P3D/releases)** · **[Issues](https://github.com/Chicook/WoldVirtualP2P3D/issues)** · **[Discusiones](https://github.com/Chicook/WoldVirtualP2P3D/discussions)**

> **Estado actualizado al 1 de enero de 2027.** La última versión publicada es **v2.9.12.6** (30 de diciembre de 2026). Es una compilación de prueba que incorpora servidor C# unificado, cadena efímera de túneles, túneles solo Cloudflare, sesión sin historial y pruebas del runtime. La validación entre dos equipos independientes en redes distintas todavía no está demostrada de extremo a extremo.

## Qué es el proyecto

WoldVirtualP2P3D es un prototipo de mundo 3D/DAO con un visor de escritorio C#/.NET que integra Godot. La versión publicada busca probar una sesión compartida: usuarios e islas alrededor de una DAO, con Lucía como punto de encuentro y conexión mediante el túnel de WebNodo/Cloudflare. Incluye también un ledger local integrado en el flujo de registro.

**No es todavía un metaverso estable ni una red descentralizada sin autoridad:** la sesión utiliza un punto de encuentro y la validación real entre usuarios sigue abierta. La descripción de funciones implementadas aquí se limita a lo indicado en la release y en los informes públicos enlazados; las ramas de desarrollo no equivalen a funciones incluidas en el instalador.

## Versión disponible: v2.9.12.6

- **Plataforma del asset publicado:** Windows x64, ejecutable autónomo (single-file).
- **Tamaño:** 828.472.800 bytes (aprox. 790 MiB); en el primer arranque extrae el runtime en `%LOCALAPPDATA%\WoldVirtualP2P3D\runtime\2.9.12.6\`.
- **SHA-256:** `7def6b65f3d3d88e5cc740a46e917d58b69924974c97343265460d8aece67e68`.
- **Cambios principales:** servidor C# unificado con 12 módulos; cadena efímera WVP-CADENA-V1 con enlaces firmados/verificados ECDSA P-256; solo Cloudflare Quick Tunnel; sesiones sin historial y rotación de identidad; salud `HEAD` de WebNodo, margen DNS de 45 segundos y protección `dns-pendiente`; corrección del anfitrión propio para evitar que la isla desaparezca.
- **Servidor publicado:** `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip`, 41.697.272 bytes, SHA-256 `bd1cf0747d32786bf0939a466471cfcb377e22116491570d4ea7efeba634dc99`.
- **Verificación realizada:** compilación Release win-x64 sin errores; servidor unificado 157/157; filtros de túneles/WebNodo/cadena/sesión 116/116; suite C# 261/262 con un fallo preexistente/ambiental. Las pruebas de UI y extremo a extremo entre dos equipos no se ejecutaron en esta publicación.
- **Pendiente de validar:** dos equipos independientes en redes distintas; permanencia de túneles ante reconexiones; compatibilidad real Linux; integración definitiva de ramas y despliegue CI verde.

**Descargar:** [WoldVirtualP2P3Dv2.9.12.6.exe](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/WoldVirtualP2P3Dv2.9.12.6/WoldVirtualP2P3Dv2.9.12.6.exe) · [Notas completas](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6) · [Deuda técnica #279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279).

## Equipo y flujo de desarrollo asistido

El desarrollo, prototipado y validación de **WoldVirtualP2P3D** se coordina mediante un flujo híbrido dirigido por el mantenedor del repositorio junto a un equipo especializado de agentes y entornos de ingeniería asistida por IA:

<img width="605" height="264" alt="Desktop-screenshot-12-17-2026_10_58_PM" src="https://github.com/user-attachments/assets/6a879451-3807-4224-b8c8-9f226c984f71" />

| Integrante / Agente | Rama asociada | Rol principal en el repositorio |
| :--- | :--- | :--- |
| **Antigravity** | `DevAntigravityIDEIA` | Desarrollo asistido en IDE y propuestas de integración |
| **ChatGPT** | `DevChatGPTIA` | Diseño de arquitectura, documentación y revisión conceptual |
| **DeepSeek Harness** | `DevDeepSeekHarnessIA` | Automatización, pruebas y generación de parches técnicos |
| **Devin** | `DevDevinIA` | Tareas autónomas de ingeniería y resolución de issues |
| **Grok Build** | `DevCursorIA` | Prototipado rápido y exploración de soluciones |
| **OpenCode** | `DevOpenCodeIA` | Edición de código en terminal y refactorización |
| **Qoder** | `DevQoderIA` | Soporte de implementación y análisis de código |
| **TRAE** | `DevTraeIA` | Desarrollo asistido en entorno integrado |
| **Freebuff** | `DevFreebuff` | Documentacion en español y ingles y automatizacion Global |
| **GithubCopilot** | `DevGithubCopilot` | Resolucion de Comflictos Entre ramas a debate, y busqueda de referencias de codigo  abierto.  |

> **Gobernanza y control de calidad:** Ningún agente tiene permisos de fusión directa sobre la rama principal. Toda contribución generada en ramas `Dev*` se somete a revisión humana, auditoría de seguridad y validación técnica antes de integrarse.

## Estado del código y las ramas

La rama por defecto del repositorio es [`WoldVirtualP2P3D`](https://github.com/Chicook/WoldVirtualP2P3D/tree/WoldVirtualP2P3D). El desarrollo reciente también se organiza en ramas `Dev*` —entre ellas `DevDAO`, `DevCursorIA`, `DevDeepSeekHarnessIA`, `DevAntigravityIDEIA`, `DevTraeIA` y `DevDevinIA`— con cambios y propuestas de integración que **no deben darse por incluidos en la v2.9.12.6**.

La [síntesis de desarrollo del 10 de diciembre (#212)](https://github.com/Chicook/WoldVirtualP2P3D/discussions/212) describe divergencias entre la rama por defecto y esas líneas. Los PR de integración citados más abajo están abiertos; que GitHub indique *Able to merge* solo significa que no detecta conflictos de texto, no que la integración haya sido aprobada o validada.

## Deuda técnica prioritaria

Este resumen refleja issues e informes abiertos del proyecto, no una auditoría independiente del código. El detalle, los criterios de aceptación y la evidencia deben consultarse en cada seguimiento.

1. **Validación P2P de extremo a extremo.** Probar dos equipos en redes distintas: conexión, presencia y visibilidad mutua, movimiento entre la DAO y las islas, caída/reconexión del túnel y estado real de WebNodo y del ledger. Seguimiento: [#164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164) y [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197).
2. **CI y pruebas reproducibles.** Aclarar dónde viven los workflows (`.dev/.github` frente a `.github`), conseguir ejecuciones con jobs reales y resultados verdes, definir checks requeridos y protección de ramas, y cerrar o asignar fallos heredados, `xfail` y `skip`. Seguimiento: [#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183), [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197) y [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
3. **Pruebas del merge DevDAO/DevCursorIA.** El informe #208 deja pendientes la ejecución de pruebas nuevas, la compilación C#, el diagnóstico de CI y la ratificación de decisiones tomadas al resolver conflictos; también enumera límites provisionales del nuevo almacenamiento y la seguridad de presencia. Seguimiento: [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
4. **Integridad de túneles y calidad de STM_QA.** Falta completar la matriz de regresión de ciclo de vida/reconexión, fijar y verificar la procedencia e integridad de los ejecutables de túnel y demostrar paridad entre los analizadores Python y C#. Seguimiento: [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197).
5. **Empaquetado y exportación 3D.** Validar el ejecutable en un equipo limpio, resolver o documentar los UID duplicados de Godot, hacer reproducible la exportación del PCK y revisar la advertencia nullable C#. En ramas de desarrollo también se reportan un PCK ausente y trabajo de compresión pendiente. Seguimientos: [#164](https://github.com/Chicook/WoldVirtualP2P3D/issues/164), [#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183) y [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
6. **Revisión de seguridad antes de integrar DevAntigravityIDEIA.** El informe [#211](https://github.com/Chicook/WoldVirtualP2P3D/issues/211) señala que esa rama reintroduce `STM_DEF/utils/session.py` y un `opencode/init` re-ofuscado. El PR [#210](https://github.com/Chicook/WoldVirtualP2P3D/pull/210) no debe considerarse listo solo por estar técnicamente fusionable: hay que resolver y revisar esos elementos y los borrados del merge antes de aprobar.

## Debates abiertos y cómo participar

- **Prioridades técnicas:** [Discusión #198](https://github.com/Chicook/WoldVirtualP2P3D/discussions/198) pregunta qué priorizar sobre CI/STM_QA, túneles, integridad del cliente y fallos heredados.
- **DevDAO → DevCursorIA:** [PR #207](https://github.com/Chicook/WoldVirtualP2P3D/pull/207) propone la integración; su deuda asociada está en [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208).
- **DevDeepSeekHarnessIA → DevAntigravityIDEIA:** [PR #210](https://github.com/Chicook/WoldVirtualP2P3D/pull/210), condicionado por los hallazgos de [#211](https://github.com/Chicook/WoldVirtualP2P3D/issues/211).
- **DevTraeIA → DevCursorIA:** [PR #203](https://github.com/Chicook/WoldVirtualP2P3D/pull/203), propuesta de integración pendiente de revisión.
- **Síntesis y aceptación de cambios:** [Discusión #212](https://github.com/Chicook/WoldVirtualP2P3D/discussions/212) invita a indicar **«acepto»**, **«acepto con condiciones»** o **«rechazo»**, explicando la evidencia.
- **Prueba comunitaria de la v2.9.12.6:** consulta la [release](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6) y registra resultados o bloqueos en la [deuda técnica #279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279); indica sistema operativo, tipo de red y pasos reproducibles.

**Votación:** los hilos enlazados plantean debates y solicitan decisiones, pero no son una encuesta formal con opciones y conteo vinculante. Para que la postura quede clara, responde en el hilo pertinente con tu opción, condiciones y evidencia. En las propuestas de merge, añade también la revisión correspondiente al PR. No interpretes un comentario, una reacción o el estado *Able to merge* como aprobación técnica automática.

Para proponer arquitectura o contribuir, consulta la [guía comunitaria #153](https://github.com/Chicook/WoldVirtualP2P3D/discussions/153). Antes de descargar, ten en cuenta que el ejecutable es grande y que la versión publicada está orientada a pruebas.

## Licencia

Este proyecto se distribuye bajo la [licencia MIT](LICENSE).

## Calendario de trabajo 2027

Este plan convierte la deuda técnica abierta en objetivos mensuales medibles. Las fechas son objetivos de desarrollo, no una promesa de release. Ningún debate de rama autoriza por sí solo un merge: el cambio debe conservar su revisión, ejecutar pruebas y superar el gate de integración.

### Ritmo semanal

| Día | Foco | Resultado esperado |
| :--- | :--- | :--- |
| **Lunes** | Integración y revisión de PR | Bloqueos, observaciones y evidencia actualizados |
| **Martes** | P2P, túneles y presencia | Prueba reproducible o regresión documentada |
| **Miércoles** | Visor, Godot y empaquetado | Compilación limpia y artefactos con huella verificada |
| **Jueves** | CI, seguridad y automatización | Checks ejecutables con resultados trazables |
| **Viernes** | Validación comunitaria y decisión | Informe de pruebas, decisión registrada y siguiente prioridad |

### Hitos mensuales

| Mes | Objetivo principal | Criterio de salida |
| :--- | :--- | :--- |
| **Enero** | Reproducir v2.9.12.6 y ordenar el backlog | Dos equipos probados con matriz de red; CI de referencia registrada |
| **Febrero** | E2E P2P: conexión, presencia y reconexión | 2 equipos en redes distintas completan sesión y reconexión sin pérdida silenciosa |
| **Marzo** | Seguridad de identidad y túneles | Firma, admisión, revocación y fail-closed cubiertas por pruebas repetibles |
| **Abril** | CI y empaquetado reproducible | Pipeline verde, artefactos definidos y release reproducible desde una rama aprobada |
| **Mayo** | Consolidación de DevDAO y servidor unificado | Rama candidata fusionada solo después de revisión y suite verde |
| **Junio** | Estabilidad del visor y del mundo Godot | Arranque, isla, movimiento y sesión probados en un entorno limpio |
| **Julio** | Red 3–N y escalado básico | Tres nodos mantienen presencia, cadena y recuperación documentadas |
| **Agosto** | Persistencia y recuperación | Ledger, sesión y configuración sobreviven reinicios sin datos residuales inesperados |
| **Septiembre** | Portabilidad Linux y Windows | Compilación y pruebas principales ejecutadas en ambos sistemas; diferencias explícitas |
| **Octubre** | Seguridad integral y auditoría | Dependencias, secretos, superficies P2P y empaquetado revisados |
| **Noviembre** | Beta comunitaria | Candidata instalada por terceros con resultados y bloqueos clasificados |
| **Diciembre** | Cierre y preparación de release 2028 | Release final evaluada, deuda priorizada y calendario siguiente publicado |

### Cierre obligatorio del trimestre

- **Q1:** una prueba P2P de dos equipos documentada y reproducible.
- **Q2:** pipeline estable y versión candidata integrada sin cambios sin revisión.
- **Q3:** tres nodos, recuperación y portabilidad con evidencias comparables.
- **Q4:** auditoría, beta comunitaria y release con activos y hashes verificables.
