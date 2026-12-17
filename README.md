# WoldVirtualP2P3D

### DAO 3D y visor de escritorio con conexión P2P en fase de validación

[![Release](https://img.shields.io/badge/release-v2.9.12.2-2ea043?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2)
[![.NET 8](https://img.shields.io/badge/.NET-8-512bd4?style=for-the-badge&logo=dotnet&logoColor=white)](https://dotnet.microsoft.com)
[![Godot](https://img.shields.io/badge/Godot-4.x-478cbf?style=for-the-badge&logo=godotengine&logoColor=white)](https://godotengine.org)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-yellow?style=for-the-badge)](LICENSE)

**[Descargar v2.9.12.2](https://github.com/Chicook/WoldVirtualP2P3D/releases/download/v2.9.12.2/WoldVirtualP2P3Dv2.9.12.2.exe)** · **[Releases](https://github.com/Chicook/WoldVirtualP2P3D/releases)** · **[Issues](https://github.com/Chicook/WoldVirtualP2P3D/issues)** · **[Discusiones](https://github.com/Chicook/WoldVirtualP2P3D/discussions)**

> **Estado actualizado al 14 de diciembre de 2026.** La última versión publicada es **v2.9.12.2** (14 de diciembre de 2026). Es una compilación de prueba: la cadena P2P entre varios visores y la DAO compartida están incluidas, pero la conexión entre dos equipos independientes en redes distintas todavía requiere validación. Este README distingue la versión publicada del trabajo que sigue en ramas de desarrollo y de las decisiones que aún están en debate.

## Qué es el proyecto

WoldVirtualP2P3D es un prototipo de mundo 3D/DAO con un visor de escritorio C#/.NET que integra Godot. La versión publicada busca probar una sesión compartida: usuarios e islas alrededor de una DAO, con Lucía como punto de encuentro y conexión mediante el túnel de WebNodo/Cloudflare. Incluye también un ledger local integrado en el flujo de registro.

**No es todavía un metaverso estable ni una red descentralizada sin autoridad:** la sesión utiliza un punto de encuentro y la validación real entre usuarios sigue abierta. La descripción de funciones implementadas aquí se limita a lo indicado en la release y en los informes públicos enlazados; las ramas de desarrollo no equivalen a funciones incluidas en el instalador.

## Versión disponible: v2.9.12.2

- **Plataforma del asset publicado:** Windows x64, ejecutable autónomo (single-file).
- **Tamaño:** 827.588.511 bytes (aprox. 789 MiB); en el primer arranque extrae el runtime en `%LOCALAPPDATA%`.
- **SHA-256:** `16e451b21ed8b9bcc48452f1f0c44dfd4bff0bde85776066b25e2ffc5fe7f0ae`.
- **Cambios principales:** túneles públicos endurecidos (un 429 nunca se trata como túnel sano: cuarentena inmediata y rotación de proveedor; un único motor de procesos de túnel); cadena LAN/UDP corregida (contrato camelCase, señal por HTTP y mundo por WebSocket, token de invitación redactado en los logs); admisión de presencia fail-closed (LucIA) e identidad confiable en el registro de presencia. Avatares verificados dentro del PCK exportado (8/8). Sobre la base de v2.9.12.1: cadena P2P (1 → 2 → 3 → N), apertura temprana del mundo (8911), DAO compartida y preferencia Cloudflare Quick Tunnel.
- **Otros assets de la release:** paquete Linux `WoldVirtualP2P3Dv2.9.12.2-linux.tar.gz` (517.976.488 B, SHA-256 `5b8e2a8f28232e275aadb8bef7b84c6c2672225923aacda2b2552fbf8ac75ede`; visor autocontenido con motor Godot 4.7.2 oficial para Linux y el mismo mundo embebidos; **sin prueba de ejecución en una máquina Linux real**) y zip de respaldo del día `Respaldo_DevDAO_2026-12-14_v2.9.12.2.zip` (1.362.881 B).
- **Corrección del mismo día:** la primera publicación llevaba un PCK con `project.binary` vacío (el visor abría el Project Manager de Godot). Los assets se sustituyeron el 14-dic por binarios reconstruidos con el PCK sano; las huellas de arriba son las definitivas. Si descargaste los assets antes de la corrección, vuelve a descargarlos.
- **Pendiente de validar:** la conexión y el descubrimiento entre dos instalaciones en redes distintas aún no están demostrados de extremo a extremo; el registro compartido requiere un host común.

La release documenta también límites de autorización P2P y aspectos de empaquetado/reconstrucción pendientes. Consulta las [notas completas de la v2.9.12.2](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2) y la [deuda técnica #214](https://github.com/Chicook/WoldVirtualP2P3D/issues/214).

## Equipo y flujo de desarrollo asistido

El desarrollo, prototipado y validación de **WoldVirtualP2P3D** se coordina mediante un flujo híbrido dirigido por el mantenedor del repositorio junto a un equipo especializado de agentes y entornos de ingeniería asistida por IA:

<div align="center">
  <img width="486" height="254" alt="Equipo de desarrollo y agentes IA de WoldVirtualP2P3D" src="https://github.com/user-attachments/assets/32fabbba-5015-4de1-b82f-52908ec4c091" />
</div>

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

La rama por defecto del repositorio es [`WoldVirtualP2P3D`](https://github.com/Chicook/WoldVirtualP2P3D/tree/WoldVirtualP2P3D). El desarrollo reciente también se organiza en ramas `Dev*` —entre ellas `DevDAO`, `DevCursorIA`, `DevDeepSeekHarnessIA`, `DevAntigravityIDEIA`, `DevTraeIA` y `DevDevinIA`— con cambios y propuestas de integración que **no deben darse por incluidos en la v2.9.12.2**.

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
- **Prueba comunitaria de la v2.9.12.2:** consulta la [release](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2) y registra resultados o bloqueos en la [deuda técnica #214](https://github.com/Chicook/WoldVirtualP2P3D/issues/214); indica sistema operativo, tipo de red y pasos reproducibles.

**Votación:** los hilos enlazados plantean debates y solicitan decisiones, pero no son una encuesta formal con opciones y conteo vinculante. Para que la postura quede clara, responde en el hilo pertinente con tu opción, condiciones y evidencia. En las propuestas de merge, añade también la revisión correspondiente al PR. No interpretes un comentario, una reacción o el estado *Able to merge* como aprobación técnica automática.

Para proponer arquitectura o contribuir, consulta la [guía comunitaria #153](https://github.com/Chicook/WoldVirtualP2P3D/discussions/153). Antes de descargar, ten en cuenta que el ejecutable es grande y que la versión publicada está orientada a pruebas.

## Licencia

Este proyecto se distribuye bajo la [licencia MIT](LICENSE).

## Diario de desarrollo y rotación de merges a debate (5 semanas)

Este calendario organiza revisiones y contrastes entre ramas. Las semanas del  1 a 4 muestran la rotación general; la **semana 5 (28 de diciembre de 2026–1 de enero de 2027)** se limita a debates ya abiertos y usa cruces distintos de los anteriores. La columna «Merge a debate» indica qué rama se revisa, no una autorización para fusionar: cada integración exige revisión y pruebas. El 1 de enero es festivo y no se programan merges.

## Semana 1

| Día | Rama Principal | Merge a Debate (Revisión / Contraste) |
| :--- | :--- | :--- |
| **Lunes** | `DevAntigravityIDEIA` | `DevDevinIA` |
| **Martes** | `DevChatGPTIA` | `DevCursorIA` |
| **Miércoles** | `DevCursorIA` | `DevQoderIA` |
| **Jueves** | `DevDeepSeekHarnessIA` | `DevDAO` |
| **Viernes** | `DevOpenCodeIA` | `DevTraeIA` |

## Semana 2

| Día | Rama Principal | Merge a Debate (Revisión / Contraste) |
| :--- | :--- | :--- |
| **Lunes** | `DevCursorIA` | `DevOpenCodeIA` |
| **Martes** | `DevDevinIA` | `DevDeepSeekHarnessIA` |
| **Miércoles** | `DevTraeIA` | `DevChatGPTIA` |
| **Jueves** | `DevQoderIA` | `DevAntigravityIDEIA` |
| **Viernes** | `DevAntigravityIDEIA` | `DevDAO` |

## Semana 3

| Día | Rama Principal | Merge a Debate (Revisión / Contraste) |
| :--- | :--- | :--- |
| **Lunes** | `DevDAO` | `DevCursorIA` |
| **Martes** | `DevOpenCodeIA` | `DevQoderIA` |
| **Miércoles** | `DevDeepSeekHarnessIA` | `DevAntigravityIDEIA` |
| **Jueves** | `DevChatGPTIA` | `DevDevinIA` |
| **Viernes** | `DevTraeIA` | `DevOpenCodeIA` |

## Semana 4

| Día | Rama Principal | Merge a Debate (Revisión / Contraste) |
| :--- | :--- | :--- |
| **Lunes** | `DevQoderIA` | `DevDeepSeekHarnessIA` |
| **Martes** | `DevAntigravityIDEIA` | `DevChatGPTIA` |
| **Miércoles** | `DevDevinIA` | `DevTraeIA` |
| **Jueves** | `DevDAO` | `DevOpenCodeIA` |
| **Viernes** | `DevCursorIA` | `DevFreebuff` |

## Semana 5 · del 28 de diciembre de 2026 al 1 de enero de 2027

Los cruces de esta semana son únicos frente a las semanas desde la 1 a la 4 y corresponden a propuestas que ya están abiertas; no se crean debates duplicados. El objetivo es revisar, resolver observaciones y dejar una decisión documentada. No se presupone que los PR estén aprobados ni que deban fusionarse.

<table>
<thead>
<tr>
<th>Fecha</th>
<th>Rama Principal</th>
<th>Merge a Debate (Revisión / Contraste)</th>
<th>Objetivo</th>
</tr>
</thead>
<tbody>
<tr>
<td><strong>Lunes 28 dic.</strong></td>
<td><code>DevDeepSeekHarnessIA</code></td>
<td><code>DevChatGPTIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/213">PR #213</a>)</td>
<td>Dividir/revisar el alcance amplio y sus checks; sin merge hasta validar la deuda de #214.</td>
</tr>
<tr>
<td><strong>Martes 29 dic.</strong></td>
<td><code>DevTraeIA</code></td>
<td><code>DevCursorIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/203">PR #203</a>)</td>
<td>Atender los cambios solicitados y volver a ejecutar las verificaciones.</td>
</tr>
<tr>
<td><strong>Miércoles 30 dic.</strong></td>
<td><code>DevQoderIA</code></td>
<td><code>DevOpenCodeIA</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/190">PR #190</a>)</td>
<td>Confirmar qué cambios siguen vigentes y si el PR requiere integración o solo conservarse como informe.</td>
</tr>
<tr>
<td><strong>Jueves 31 dic.</strong></td>
<td><code>DevOpenCodeIA</code></td>
<td><code>DevFreebuff</code> (<a href="https://github.com/Chicook/WoldVirtualP2P3D/pull/188">PR #188</a>)</td>
<td>Resolver observaciones pendientes y dejar decisión/evidencia; no forzar merge por cierre de año.</td>
</tr>
<tr>
<td colspan="4"><strong>Viernes 1 ene. — Año Nuevo:</strong> Invitación a probar el metaverso de la <a href="https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2">release v2.9.12.2</a>, comprobar si funciona como se espera y compartir resultados o bloqueos en la <a href="https://github.com/Chicook/WoldVirtualP2P3D/issues/214">deuda técnica #214</a>; la experiencia ayudará a orientar el desarrollo al retomarlo.</td>
</tr>
</tbody>
</table>
