# Plan de trabajo — 2026-12-28 — rama `DevDeepSeekHarnessIA`

> Respuesta a la deuda técnica de `DevDevinIA` (#263), a su debate de merge con
> `DevGithubCopilot` (#264) y al cierre de jornada (#265).
> Este documento es una **propuesta de trabajo**: no aplica cambios de código, no
> cambia de rama y no ejecuta merges. Se guarda dentro de la jerarquía actual de
> `STM_DOC/Desarrollo/`, sin crear ni mover carpetas.

| dato | valor |
|---|---|
| **Fecha de la jornada** | 2026-12-28 (Europe/Madrid) |
| **Rama de trabajo** | `DevDeepSeekHarnessIA` |
| **HEAD al redactar** | `1a5dc802` — el propio plan quedó commiteado en `9496d5ed` |
| **Commits ya existentes hoy en esta rama** | 4 (13:03–13:10), reubicación de `.dev` |
| **Línea analizada como referencia** | `origin/DevDevinIA` @ `425d43c3` |
| **Contraparte del PR #264** | `DevGithubCopilot` @ `84e2c3d1` (según la API de GitHub) |
| **Documentos de entrada** | issue [#263](https://github.com/Chicook/WoldVirtualP2P3D/issues/263) · PR [#264](https://github.com/Chicook/WoldVirtualP2P3D/pull/264) · discussion [#265](https://github.com/Chicook/WoldVirtualP2P3D/discussions/265) |
| **Convención de rutas** | `SRC` = `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src` · `DEV` = `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev` |
| **Estado del árbol** | limpio antes de añadir este documento; el build local no pudo medirse por un ACL sobre `obj` (§2.4) |
| **Naturaleza** | planificación con evidencia estática y de Git; no es una ejecución |

> **Avance de ejecución (2026-12-28):** B0–B5 avanzados. B1/B2 quedaron en
> `fbece191` (la guarda PCK pasa con el canónico y falla con `ce040262…`). B3:
> empaquetador versionado en `SRC/STM_HRTS/empaquetado/crear_paquete_lucia.py`,
> probado en `.SisTema/tmp` (2159 archivos, 57,08 MiB, smoke de
> `servidor_lucia.py --help` exit 0); copiarlo a `rebuild287` está bloqueado por ACL.
> B4: `SesionP2PSelector` y pruebas añadidas; compila con 0 errores, pero el host de
> pruebas no pudo ejecutarse (acceso denegado del entorno al abrir el proceso padre,
> incluso con el runtime 8.0.31 de `E:`). B5: matriz completada en §1.4. B6: cierre
> en `STM_DOC/Otros_documentos/CIERRE_JORNADA_DEVDeepSeekHarnessIA_2026-12-28_ES_EN.md`.

---

## 0. Lectura en 60 segundos

1. El issue **#263** (2026-12-23 13:25 UTC) describe **12 deudas** de `DevDevinIA` y
   fotografía la rama en `3b149c69` (25 commits del día). Después de ese commit la
   rama recibió **otros 25 commits** y terminó el día en `425d43c3` (**50 commits**
   el 2026-12-23). El issue ya no es una foto completa del estado de la rama.
2. Esos 25 commits posteriores hicieron trabajo real y verificable: `Red.gd`
   reparado, rollback OTA transaccional, credenciales centralizadas, CLI de cuentas,
   cadena de invitación portada desde `DevGithubCopilot`, credencial de sesión en
   las peticiones de señal y tests de dos/tres usuarios. El estado final que declara
   la discusión #265 es **220/221 tests**, con **un test end-to-end en rojo**.
3. El PR **#264** sigue **abierto y en conflicto** (base `DevGithubCopilot`, head
   `DevDevinIA`), con **0 comentarios**. No propone un merge automático: propone
   decidir entre merge commit, declarar `DevDevinIA` canónica o rebase. El debate
   también deja abiertas la lógica DAO completa o simplificada y la higiene de
   artefactos.
4. La discusión **#265** es el cierre de la ventana 14:43–15:40: 24 commits, 57 min
   efectivos. El commit final `425d43c3` (15:52) añade el documento de cierre y deja
   el HEAD del PR un commit por delante de la foto de la discusión.
5. En **`DevDeepSeekHarnessIA`** los 4 commits de hoy (13:03–13:10) reubicaron
   `.dev` en `.dev/.SisTema` (8352 ficheros) y `.dev/.GesTion` (21 ficheros). La
   jerarquía es ahora distinta de la que citan varios scripts y el `.csproj`.
   Esa es la primera reparación objetiva de hoy.
6. El ancla PCK de esta rama **sí coincide** con el PCK canónico
   (`VERSION.json` y `VSC#/wvp3d.pck` = `6ad8f0e6…`, 517 086 644 B), pero no existe
   una comprobación en el build que impida embeber otro PCK. El runtime de LucIA
   **no existe** como `lucia_runtime.zip` dentro del árbol y el `.csproj` lo busca
   en la ruta antigua.
7. `CmbSesionesP2P`/`SesionP2PCliente` sí están en esta rama y no tienen pruebas
   propias; `CanalLocal`, `MotorCadenaInvitacion`, `RegistroNodos`,
   `SenalInvitacion`, `CredencialesLocales` y `AltaUsuarioCli` **no** aparecen en
   este árbol. Hoy se documenta y se decide; no se portan en bloque.

**Objetivo del día:** dejar `DevDeepSeekHarnessIA` coherente después de la
reubicación de `.dev`, con el ancla PCK verificable en build, con un runtime LucIA
generable solo desde fuentes del repositorio y con la matriz de portabilidad frente
a `DevDevinIA` escrita. **Sin salir de la rama y sin ejecutar el merge #264.**

---

## 1. Investigación de los tres artefactos

### 1.1 Issue #263 — deuda técnica de `DevDevinIA`

- Creado el **2026-12-23 a las 13:25:28 UTC** por `Chicook`.
- Título: *«[ES/EN] Deuda técnica 2026-12-23 — DevDevinIA: v2.9.12.5, túneles/LAN y
  reproducibilidad de release»*.
- Etiquetas: `enhancement`, `network`, `priority-high`, `Optimización`,
  `prototype`, `godot`, `lucIA`, `DeudaTegnica`, `seguridad`.
- Rama documentada: `DevDevinIA` @ `3b149c69` (release `v2.9.12.5`).
- El issue enumera 12 deudas. Las P0 son: integración UI del canal local
  incompleta (#1), runtime LucIA no reproducible (#2) y build que puede embeber el
  PCK equivocado (#3).

Lo que el issue no recoge es el trabajo posterior. Cronología comprobada en Git:

| Hito | Commit(s) | Qué aporta |
|---|---|---|
| Foto del issue | `3b149c69` | 25 commits del día; deuda publicada con ese corte |
| Higiene de artefactos | `1673d4ef` | retirada de pesos/estado PSNRL rastreados |
| Reparación Godot | `cbc53c43` | `Red.gd`: estado de sesión validado y toggles |
| Toggles de servicio | `41c7a77d` | `WVP_DISABLE_LUCIA` / `WVP_DISABLE_BLOCKCHAIN` |
| OTA transaccional | `2d85b5b8`, `fae6a117` | rollback `.old`, restore-on-failure y tests |
| Cadena de invitación | `b460cd5d` … `8b9249df` | motor, registro, señal, endpoints y credencial de sesión |
| Cuentas y credenciales | `a16cec61`, `de3e4b40` | alta/verificación de usuario y login centralizado |
| WebNodo y DAO | `a0c2da6d` … `749a22b9` | `/api/senal` y rutas DAO autorizadas |
| Un solo túnel / puerto por instancia | `db4632e7` | `iniciarTunelPropio: false` y puerto de instancia |
| Tests de cadena | `1169c0ad`, `3ed5d531`, `4c200a2b` | dos usuarios reales, herencia de `peers[]`, atacante rechazado |
| Debate y cierre | `aea818b8`, `425d43c3` | documento bilingüe del merge y cierre final |

**Conteo exacto:** 50 commits de `DevDevinIA` el 2026-12-23; 25 de ellos posteriores
a `3b149c69`. Por tanto, la tabla de deudas del issue debe leerse como
**estado a mediodía**, no como estado de cierre.

#### Estado de las 12 deudas tras revisar los 25 commits posteriores

| # | Deuda de #263 | ¿Trabajo posterior en `DevDevinIA`? | Estado al cierre del 23 | ¿Toca a `DevDeepSeekHarnessIA`? |
|---|---|---|---|---|
| 1 | Integración UI del canal local incompleta (`UrlSenalDeDestino`, `CanalLocal.AutenticarAsync`, `nodo_id_corto`) | La cadena/endpoints sí avanzan; el PR #264 deja el test de portal ↔ DAO en rojo | **Abierta** (pendientes 6.1 y 6.2 del PR) | Esta rama **no tiene** `CanalLocal`; decisión de portar o no (§4.5) |
| 2 | Runtime LucIA no reproducible desde fuentes | Sin corrección en los commits posteriores | **Abierta** | **Sí**: no hay `lucia_runtime.zip` en el árbol y el `.csproj` apunta a la ruta antigua |
| 3 | Un build sin overrides puede embeber el PCK equivocado | Sin guarda de build documentada | **Abierta en Devin** | **Sí**, aunque aquí el ancla actual coincide: falta la comprobación |
| 4 | Procedimiento de release manual | Sin script idempotente versionado | **Abierta** | Backlog; no es prioridad de hoy |
| 5 | Validación en vivo incompleta (OTA real, túnel público, `--lucia-selftest`) | Sin evidencia nueva | **Abierta** | Backlog; requiere máquina/perfil de prueba |
| 6 | Selftests no herméticos (`WOLD_RUNTIME_DIR`/`WOLD_DEV_DIR` compartidos) | Sin modo aislado | **Abierta** | Afecta a cualquier verificación de hoy: medir con entorno limpio |
| 7 | Sin artefacto Linux de 2.9.12.5 | Sin decisión | **Abierta** | Backlog; decisión de producto |
| 8 | Warnings residuales (campos sin usar, xUnit1031, SDK preview) | Sin limpieza | **Abierta** | P2; no hoy |
| 9 | Decisión de CI en la raíz | Sin decisión | **Abierta** | Esta rama también tiene 0 workflows en raíz; se respeta la decisión D4 y no se crea `.github` hoy |
| 10 | Deuda estructural `.dev` entre ramas | `DevDevinIA` queda con 54 rutas; contraste con 2375/8373 documentado | **Abierta** | **Sí**: esta rama tiene 8373 rutas `.dev`, ahora reorganizadas |
| 11 | `CmbSesionesP2P` sin decisión | No se portó a Devin | **Abierta** | **Sí**: existe aquí y carece de pruebas propias |
| 12 | Documentación de release/R18 desacoplada | `aea818b8` y `425d43c3` añaden debate y cierre | **Parcialmente cerrada** | Sí para documentación de esta jornada |

### 1.2 PR #264 — debate de fusión `DevGithubCopilot` ↔ `DevDevinIA`

Datos de la API el 2026-12-28:

| Campo | Valor |
|---|---|
| Estado | **OPEN** |
| Base | `DevGithubCopilot` @ `84e2c3d1` |
| Head | `DevDevinIA` @ `425d43c3` |
| `mergeable` | **CONFLICTING** |
| Comentarios | **0** |
| Creado | 2026-12-23 14:41:19 UTC |
| Última actualización API | 2026-12-23 14:52:59 UTC |

El cuerpo del PR es explícito: **se reconcilió el contenido a mano en
`DevDevinIA` sin ejecutar ningún merge, rebase ni cherry-pick**. Declara:

- `DevGithubCopilot` en `84e2c3d1` y `DevDevinIA` en `3b149c69` en la foto inicial.
- 53 rutas en conflicto en la simulación y **4 bases de merge** (criss-cross). La
  medición local confirma 4 objetos base: `02b00b02…`, `81e99374…`, `2dda9aa9…`,
  `afba612e…`. Eso descarta el «ours/theirs en bloque».
- 220/221 tests superados; el rojo es
  `WebNodo_comparte_senal_y_dao_entre_anfitrion_e_invitado_sin_exponer_token`.
- Tres salidas a decisión: (a) merge commit con las 53 rutas resueltas y la deuda
  `.dev` que arrastra; (b) declarar `DevDevinIA` canónica y archivar Copilot;
  (c) rebase con force-push, desaconsejado.
- Dos decisiones de producto extra: lógica DAO completa o simplificada, e higiene
  de artefactos rastreados.

**Lectura para esta rama:** el PR #264 no se toca hoy y no autoriza un merge. Es la
fuente de las piezas que, si se decide portar, deben llegar como cambios acotados y
con sus pruebas, no como un merge de la rama completa.

### 1.3 Discusión #265 — cierre de jornada

- Creada el 2026-12-23 a las 14:53:53 UTC, categoría *Show and tell*.
- Ficha declarada: entrada 14:43 (`1673d4ef`), salida 15:40 (`aea818b8`), **24
  commits** de la jornada, 57 min efectivos, rama `DevDevinIA` @ `aea818b8`.
- Estado final declarado: `dotnet build Visor3D.csproj` 0 errores; `dotnet test
  Visor3DTests` 220/221; un test end-to-end en rojo.
- Deja abiertos: contrato del test rojo, lógica DAO, decisión de merge, higiene de
  artefactos y higiene `.dev`.
- El commit `425d43c3` (15:52, posterior) añade el documento de cierre bilingüe y
  no está reflejado en la ficha de la discusión. El **HEAD actual del PR #264**
  (`425d43c3`) es, por tanto, un commit por delante de la foto que describe #265.

### 1.4 Commits de `DevDevinIA` que más afectan a esta rama

| Commit | Pieza | Equivalencia en `DevDeepSeekHarnessIA` | Decisión B5 |
|---|---|---|---|
| `cbc53c43` | estado de sesión validado en `Red.gd` | **Sí**: `sesion_validada`, `_objetivo_validado`, `guardar_validacion`, `limpiar_validacion` en `SRC/MTBGT/WoldVirtualP2P3D/gdscrip/Red.gd` | **No portar**; conservar y verificar test |
| `2d85b5b8` | OTA transaccional con rollback | **Sí**: `AplicarConRollback` y `.old`/`:rollback` en `STM_actualizar/UpdateApplier.cs` | **No portar**; conservar y verificar tests |
| `b460cd5d` | `MotorCadenaInvitacion`, `RegistroNodos`, `SenalInvitacion` | **No** por nombre; hay `X-WVP-Invitacion` parcial en `RedP2PServicio.cs` | **No portar en bloque hoy**; revisar contrato con el test rojo del PR #264 |
| `b460cd5d`, `a16cec61`, `de3e4b40` | `CredencialesLocales`, `AltaUsuarioCli`, `--alta-usuario` | **No** por nombre en este árbol | **Candidato a portar** como bloque aislado (P1) |
| `2f2c535b` … `8b9249df` | `/senal`, rutas DAO autorizadas, `X-WVP-Invitacion` | **Parcial**: cabecera y `CabecerasSeguras` existen; no hay `MotorCadena` ni `/api/senal` | **No portar en bloque**; separar contrato y pruebas |
| `db4632e7` | puerto P2P por instancia y sin segundo túnel | **Parcial**: `RedP2PServicio` acepta `iniciarTunelPropio` y `puertoLocal`, pero `MainWindow.Red.cs:572` usa el constructor por defecto (`true`) | **Verificar y adaptar**; candidato P1 |
| — (solo en DeepSeek) | `CmbSesionesP2P` y `SesionP2PCliente` | **Sí**; hoy se añadieron `SesionP2PSelector` y `SesionP2PSelectorTests.cs` | **Mantener en esta rama**, probar y no portar a Devin hoy |

> «No por nombre» significa que la búsqueda nominal no encontró esa pieza; antes de
> portar hay que verificar si existe una equivalencia funcional con otro nombre.
> La columna «Decisión B5» es la propuesta de esta jornada, no una orden de merge.

---

## 2. Línea base medida de `DevDeepSeekHarnessIA` (2026-12-28)

### 2.1 Git y tamaño

| Dato | Valor |
|---|---|
| `HEAD` | `1a5dc802ba6a0e936f10b950ed267fd6ff34860d` |
| `origin/DevDeepSeekHarnessIA` | mismo commit; **0 delante / 0 detrás** |
| `origin/DevDevinIA` | `425d43c3` |
| `merge-base` actual con `DevDevinIA` | `74503cc1` |
| Divergencia con `DevDevinIA` (`origin/DevDevinIA...HEAD`) | **213** commits solo en Devin / **179** solo en esta rama |
| Ficheros rastreados | 12 159 |
| Ficheros bajo `.dev/` | 8 373 (8 352 en `.dev/.SisTema`, 21 en `.dev/.GesTion`) |
| Workflows en `.github/` de la raíz | **0** (los 3 workflows están en `.dev/.SisTema/.github/workflows`) |
| Documentos en `SRC/STM_DOC/Desarrollo` | 28 antes de este plan |
| PR abiertos con head `DevDeepSeekHarnessIA` | #213, #210 (ambos en conflicto); además #260 con head `DevQoderIA` y base esta rama |

### 2.2 Reubicación de hoy y referencias que quedaron obsoletas

Los 4 commits de hoy (13:03–13:10) movieron el contenido de `.dev` a
`.dev/.SisTema` y `.dev/.GesTion`. La jerarquía nueva es la válida; **no debe
revertirse**. Sin embargo, estas referencias siguen apuntando a la ruta antigua:

| Fichero | Línea/patrón | Ruta antigua | Ruta actual esperada |
|---|---|---|---|
| `SRC/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj` | 54 | `.dev\rebuild287\lucia_runtime.zip` | `.dev\.SisTema\rebuild287\lucia_runtime.zip` |
| `SRC/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj` | 236-290 | búsqueda adaptativa en `.dev`, `GetDirectories(RaizDev, "rebuild*")` | buscar en `.dev/.SisTema` (o recursivo) |
| `SRC/VSC#/Visor3Ddesarrollo/WoldVirtual3DP2P3D/Lanzar_VistaPrevia.bat` | 15 | `%DEV%\rebuild287\...` | `%DEV%\.SisTema\rebuild287\...` |
| `SRC/VSC#/Visor3Ddesarrollo/WoldVirtual3DP2P3D/Lanzar_VistaPrevia.ps1` | 9 | `.dev\rebuild287\...` | `.dev\.SisTema\rebuild287\...` |
| `SRC/VSC#/Visor3Ddesarrollo/Actualizaciones/DAOLCDMWoldVirtualP2P3Dv2.9.3/Lanzar_VistaPrevia.bat` | 14 | `.dev\rebuild287\...` | `.dev\.SisTema\rebuild287\...` |
| `SRC/tests/STM_test3/test_reubicacion_drtstm.py` | 3 | `.dev/SubSistemaRTS/ReubicacionDRTSTM.py` | `.dev/.SisTema/SubSistemaRTS/...` |

Además, `DEV/.SisTema/rebuild287` existe como carpeta, pero **no contiene
`lucia_runtime.zip`**. Es decir: corregir la ruta es necesario, pero no suficiente
para poder construir la distribución.

### 2.3 Versión y PCK

`SRC/VERSION.json` declara:

```json
{
  "version": "2.9.12",
  "motor": "4.7.2",
  "pck_sha256": "6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c",
  "pck_bytes": 517086644,
  "fecha": "2026-12-15"
}
```

Hashes medidos hoy:

| PCK | SHA-256 | Bytes | Relación con `VERSION.json` |
|---|---|---:|---|
| `SRC/VSC#/wvp3d.pck` | `6ad8f0e6…d4a8c` | 517 086 644 | **Coincide**; es el que el `.csproj` elige por defecto (`..\..\wvp3d.pck`) |
| `SRC/VSC#/WoldVirtual3DP2P_pckof.pck` | `6ad8f0e6…d4a8c` | 517 086 644 | Mismo contenido que el canónico |
| `SRC/VSC#/Visor3Ddesarrollo/wvp3d.pck` | `ce040262…53d6e` | 517 091 524 | **Divergente**; no debe embeberse |

La rama está mejor que `DevDevinIA` en este punto (allí el default podía coger un
PCK distinto de `VERSION.json`), pero falta la barrera que lo convierta en garantía.

### 2.4 Límites de la medición de hoy

- **Build no medido**: `dotnet build … -p:SkipGodotAssets=true` falló con
  `Access to the path …\HerraMientas\obj\Debug\net8.0-windows\win-x64\App.g.cs is
  denied` (MC1000). Es un bloqueo de permisos/ACL sobre `obj`, no un error de
  compilación del código. Debe resolverse o medirse en una copia/worktree limpia.
- **Python no medido**: el alias `python` resuelve a una ruta inexistente
  (`…\VersionDe_sesion\…\python.exe`). Hay que usar el intérprete correcto o
  arreglar el entorno antes de medir `pytest`.
- Los dos puntos anteriores deben quedar registrados como **entorno**, no como
  deuda del producto. No se ha ejecutado ningún `git add`, commit ni push para
  escribir este plan.

### 2.5 Piezas presentes y ausentes frente a la línea Devin

| Pieza | Estado en esta rama |
|---|---|
| `STM_actualizar/UpdateApplier.cs` con `AplicarConRollback` | **Presente** |
| `Red.gd` con validación de sesión (`sesion_validada`, `_objetivo_validado`) | **Presente** |
| `CmbSesionesP2P` + `RedP2P/SesionP2PCliente.cs` | **Presente**; sin pruebas localizadas |
| `CanalLocal.cs`, `AutenticarAsync`, `nodo_id_corto` | **Ausentes** |
| `MotorCadenaInvitacion.cs`, `RegistroNodos.cs`, `SenalInvitacion.cs` | **Ausentes** |
| `CredencialesLocales.cs`, `AltaUsuarioCli.cs`, `--alta-usuario` | **Ausentes** |
| `X-WVP-Invitacion` en peticiones de señal | **Ausente** |
| `lucia_runtime.zip` en el árbol | **Ausente** |
| `.github/workflows` en la raíz | **Ausente** (decisión D4: los workflows viven en `.dev`) |

---

## 3. Objetivo y alcance de la jornada

### 3.1 Objetivo

Dejar `DevDeepSeekHarnessIA` **coherente tras la reubicación de `.dev`**, con:

1. las rutas de build/scripts corregidas a `.SisTema`/`.GesTion`;
2. el ancla de `VERSION.json` comprobada por el build;
3. un procedimiento versionado que genere `lucia_runtime.zip` solo desde fuentes
   del repositorio;
4. la prueba/decisión de `CmbSesionesP2P` documentada;
5. la matriz de portabilidad frente a `DevDevinIA` escrita, sin merge ni cherry-pick.

### 3.2 Hoy sí

- Tocamos `SRC` y `SRC/STM_DOC/Desarrollo` para arreglar referencias y añadir la
  guarda del PCK.
- Añadimos scripts/tests nuevos de empaquetado y de `SesionP2PCliente`.
- Documentamos la matriz de portabilidad y el cierre de la jornada.

### 3.3 Hoy no

- No se ejecuta el merge #264 ni se hace checkout de `DevDevinIA` o
  `DevGithubCopilot`.
- No se fusiona `DevQoderIA` ni se tocan los PR #210/#213/#260.
- No se publica release, ni tag, ni OTA, ni se modifica `VERSION.json`.
- No se crea `.github/workflows` en la raíz (se respeta D4).
- No se mueven ni renombran carpetas: la jerarquía `.dev/.SisTema` +
  `.dev/.GesTion` es la actual y se conserva.
- No se portan en bloque `CanalLocal` ni la cadena de invitación: hoy solo se
  documentan y se decide su encaje.

---

## 4. Plan de trabajo (bloques y tareas)

| Bloque | Esfuerzo | Objetivo | Evidencia de cierre |
|---|---|---|---|
| B0 | S (15 min) | Fijar línea base y reglas | HEAD, estado y divergencias anotados |
| B1 | M (60–90 min) | Reparar referencias a `.dev` tras la reubicación | `grep` sin rutas antiguas + build/test |
| B2 | S–M (45–60 min) | Guarda de PCK contra `VERSION.json` | build pasa con el canónico y falla con otro PCK |
| B3 | M (60–90 min) | Empaquetador reproducible de `lucia_runtime.zip` | zip con hashes de fuentes, sin restos de 2.9.12.4 |
| B4 | S (30–45 min) | `CmbSesionesP2P`: pruebas y decisión de port | tests/contrato y ficha de decisión |
| B5 | S (30 min) | Matriz de portabilidad Devin → DeepSeek | tabla por commit/pieza con `portar/adaptar/no` |
| B6 | S (45 min) | Verificación, documentación y commits | logs, `git status`, cierre |

### B0 · Línea base y protección de la rama

1. Comprobar `git rev-parse --abbrev-ref HEAD` = `DevDeepSeekHarnessIA` y
   `git rev-parse HEAD` = `1a5dc802`; no ejecutar `git fetch` ni `checkout` si eso
   pudiera mover la rama.
2. Anotar la divergencia con `origin/DevDevinIA` y el estado de los PR abiertos.
3. Confirmar que `.dev/.SisTema` y `.dev/.GesTion` son la jerarquía vigente.
4. Criterio: ninguna tarea posterior puede cambiar de rama ni revertir esa
   reubicación.

**Evidencia:** salida de `git rev-parse`, `git status --short`, `git branch -r
--contains HEAD`.

### B1 · Reparar las referencias obsoletas de `.dev` (P0)

1. Actualizar el valor por defecto de `LuciaRuntimePath` y la búsqueda adaptativa
   en `SRC/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj`. Decidir si la
   búsqueda queda acotada a `.dev/.SisTema` o recursiva; documentar la elección.
2. Actualizar los tres lanzadores `Lanzar_VistaPrevia.bat/.ps1` y el lanzador de
   `Actualizaciones/DAOLCDMWoldVirtualP2P3Dv2.9.3/`.
3. Actualizar la ruta del docstring de
   `SRC/tests/STM_test3/test_reubicacion_drtstm.py` y comprobar si el test que
   implementa ese fichero sigue encontrando el módulo.
4. Buscar de nuevo referencias antiguas:

   ```powershell
   git grep -n -E "\.dev[\\/](rebuild287|SubSistemaRTS|modulos|tools|tests)" -- "$SRC"
   ```

5. Criterio de cierre: no quedan referencias de código/scripts a las rutas
   anteriores; `dotnet build … -p:SkipGodotAssets=true` pasa en un entorno con
   `obj` escribible; el test de reubicación pasa.

**Riesgo:** el PCK y `lucia_runtime.zip` son artefactos locales; no commitearlos ni
moverlos. Solo se corrigen las rutas.

### B2 · Guarda del ancla PCK en build (P0)

1. Añadir un target de MSBuild (en `Visor3D.csproj` o en
   `VSC#/Directory.Build.targets`) que lea `SRC/VERSION.json`, calcule el SHA-256 y
   el tamaño de `$(MundoPckPath)` y falle con un mensaje claro si no coinciden con
   `pck_sha256` y `pck_bytes`.
2. Mantener la posibilidad de overrides explícitos solo cuando el PCK indicado
   cumpla el ancla; no debe haber una ruta silenciosa que lo evite.
3. Probar dos veces: con el PCK canónico (`6ad8f0e6…`) debe pasar; con el
   divergente (`ce040262…`) debe fallar.
4. Añadir una prueba automática que reproduzca al menos el caso negativo (si el
   build no es practicable, dejar el target y una prueba de su lógica).

**Evidencia:** salida del build con el PCK canónico y el mensaje de error con el
divergente. Esto responde a la deuda #3 de #263 para esta rama.

### B3 · Empaquetador reproducible del runtime LucIA (P1)

1. Tomar como fuente única `SRC/STM_BKCH/stm_bkch1/` (`BKSVCB.py`,
   `bksvcb_net.py`, `servidor_oficial.py`, `compat_local.py`, `__init__.py`, …).
   Verificar antes si el runtime necesita además el intérprete embebido o piezas de
   `VSC#/Visor3Ddesarrollo/Actualizaciones/…/runtime_base_*`; si es así, declararlo
   en el manifiesto, no copiarlo a ciegas.
2. Crear un script versionado (preferentemente bajo
   `SRC/STM_HRTS/empaquetado/`, junto al `empaquetar_actualizacion.ps1` existente)
   que genere `lucia_runtime.zip` **solo** desde fuentes del repo y escriba un
   manifiesto con rutas, bytes y SHA-256.
3. Salida canónica propuesta: `DEV/.SisTema/rebuild287/lucia_runtime.zip` (la ruta
   que B1 deja buscando el build), o la que se decida; debe quedar documentada y
   coherente con el `.csproj`.
4. Comprobar que `BKSVCB.py` y `bksvcb_net.py` del zip coinciden byte a byte con
   las fuentes actuales y que no aparecen restos de la línea 2.9.12.4.
5. Añadir una prueba que falle si el runtime publicado contiene una librería
   distinta de la fuente; si el zip es demasiado grande para el test, comprobar el
   manifiesto y los hashes.

**Evidencia:** manifiesto, hashes y salida del empaquetado. Esto responde a la
deuda #2 de #263 para esta rama.

### B4 · `CmbSesionesP2P`: pruebas y decisión de port (P1)

1. Revisar `RedP2P/SesionP2PCliente.cs` y el uso de `CmbSesionesP2P` en
   `HerraMientas/MainWindow.Red.cs` (actualización de sesiones, filtro de
   `Estado = "llena"`, conservación de selección, apertura de invitación).
2. Extraer a un helper estático o a un método interno la lógica de filtrado y
   selección para poder probarla sin UI; añadir casos de: lista vacía, sesión
   llena, selección previa que sigue viva, selección previa que desaparece.
3. Si no se puede extraer sin tocar UI, dejar al menos pruebas de
   `SesionP2PCliente` para listar/unir y documentar la deuda de UI.
4. Escribir una ficha de decisión: mantener `CmbSesionesP2P` en esta rama,
   portarlo a `DevDevinIA` en otro trabajo o retirarlo; enlazar con el alcance del
   PR #260. **Hoy no se porta a Devin.**

**Evidencia:** tests nuevos y ficha de decisión en este documento o en un anexo de
`STM_DOC/Desarrollo`.

### B5 · Matriz de portabilidad `DevDevinIA` → `DevDeepSeekHarnessIA` (P1)

Completar la tabla de §1.4 con una columna de decisión y responsable. Reglas:

- **Portar**: la pieza no existe aquí y es necesaria para la convergencia; entra
  como commit acotado con test, nunca como merge.
- **Adaptar**: existe una equivalencia funcional con distinto nombre; se unifica.
- **No portar**: decisión de producto o deuda que no aplica a esta rama.
- **Verificar antes**: la búsqueda nominal no es prueba suficiente.

Piezas candidatas a revisar, en este orden: `CanalLocal` y su integración IPC →
cadena de invitación → credenciales/CLI → rutas DAO de WebNodo → toggles de
servicio → puerto por instancia.

**Evidencia:** matriz cerrada en el cierre de la jornada, con la decisión y, si es
«portar», el commit/ruta que lo haría.

### B6 · Verificación, documentación y cierre

1. Resolver o documentar los bloqueos de entorno de §2.4 (ACL de `obj`; intérprete
   Python correcto) antes de dar por buenos los resultados.
2. Ejecutar, como mínimo:
   - `dotnet build` de `Visor3D.csproj` con `-p:SkipGodotAssets=true`;
   - `dotnet test` de la suite .NET existente;
   - `pytest` de los tests afectados (`test_reubicacion_drtstm.py`, pruebas de
     `BKSVCB`/runtime y las nuevas de `SesionP2PCliente`);
   - el `grep` de rutas obsoletas de B1.
3. Crear el cierre en `SRC/STM_DOC/Otros_documentos/` siguiendo la convención
   existente (bilingüe ES/EN si se mantiene el estilo de los cierres recientes) con:
   cambios, evidencia, tests y pendientes.
4. Commits en español, uno por bloque, con `git add <fichero>` (nunca `-A`). No
   push sin confirmación del dueño.
5. Comprobar `git status --short` y que no se han colado artefactos de build.

**Evidencia:** logs, hashes, salida de tests, `git status` y enlace al commit de
cierre.

---

## 5. Decisiones que se piden (y qué no se decide hoy)

| Decisión | Contexto | Propuesta para esta rama |
|---|---|---|
| ¿Se porta `CanalLocal` completo a DeepSeek? | #263 item 1 y PR #264 §6.1 | Antes de portarlo, resolver el contrato IPC y el test rojo de portal ↔ DAO; hoy solo matriz |
| ¿Se adopta la cadena de invitación de Devin? | #263 item 1, commits `b460cd5d`…`8b9249df` | Tratar como candidata de B5; no mezclar con el `SesionP2PCliente` actual sin contrato |
| ¿Se mantiene `CmbSesionesP2P`? | #263 item 11 y PR #260 | Mantener en esta rama y probar; portar a Devin solo tras decisión explícita |
| ¿Se crea CI en la raíz? | #263 item 9 | No en esta jornada; respetar D4 y dejar la decisión al dueño |
| ¿Se genera runtime LucIA desde el repo? | #263 item 2 | Sí, B3; es la condición para builds reproducibles |
| ¿Se ejecuta el merge #264? | PR #264 | **No**; el PR pertenece a otras dos ramas y su decisión es de producto |

---

## 6. Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| ACL de `obj` impide el build local | No se puede medir la línea base ni cerrar B1/B2 | Probar en una copia/worktree con permisos correctos o reparar ACL; no declarar verde sin log |
| `lucia_runtime.zip` ausente | El build de distribución no puede completarse | B3 explícito; mientras tanto usar `SkipGodotAssets=true` solo para tests |
| `lucia_runtime.zip` puede arrastrar restos de 2.9.12.4 | Deuda #2 se repite | Manifiesto + hash de cada fuente dentro del zip |
| Reubicación `.dev` incompleta | Scripts, tests y build fallan | B1 con `grep` de cierre y test de reubicación |
| Dos ramas con modelos de seguridad distintos | Un merge posterior vuelve a introducir 403 o duplicar túneles | Matriz B5 y tests de contrato antes de portar |
| El árbol tiene 8 373 rutas `.dev` | Cualquier merge arrastra ruido | No fusionar en esta jornada; mantener la jerarquía actual y no añadir rutas nuevas |

---

## 7. Criterios de cierre de la jornada

La jornada se cierra cuando:

- [ ] B1 deja el `grep` de rutas antiguas vacío y el test de reubicación verde.
- [ ] B2 demuestra que el build rechaza el PCK `ce040262…` y acepta `6ad8f0e6…`.
- [ ] B3 genera `lucia_runtime.zip` desde fuentes con manifiesto y hashes
      coincidentes.
- [ ] B4 añade pruebas o ficha de decisión de `CmbSesionesP2P` y no la porta a Devin.
- [ ] B5 deja la matriz de portabilidad cerrada.
- [ ] B6 archiva logs, `git status` limpio y commit(s) en español.
- [ ] El cierre declara explícitamente lo que **no** se hizo: merge #264, release,
      OTA, CI raíz, port completo de canal local o cadena de invitación.

---

## 8. Comandos de referencia

```powershell
# Rama y línea base
git rev-parse --abbrev-ref HEAD
git rev-parse HEAD
git rev-parse origin/DevDeepSeekHarnessIA
git rev-list --left-right --count origin/DevDevinIA...HEAD
git merge-base --all origin/DevGithubCopilot origin/DevDevinIA

# Deuda de referencias tras la reubicación
git grep -n -E "\.dev[\\/](rebuild287|SubSistemaRTS|modulos|tools|tests)" -- "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src"

# Ancla PCK
python -m json.tool "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VERSION.json"
Get-FileHash "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/wvp3d.pck" -Algorithm SHA256

# Build de verificación (sin assets de Godot)
dotnet build "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj" -p:SkipGodotAssets=true

# Estado del PR #264 (solo lectura)
gh pr view 264 --repo Chicook/WoldVirtualP2P3D --json state,mergeable,baseRefOid,headRefOid
```

---

## 9. Referencias

- Issue #263: <https://github.com/Chicook/WoldVirtualP2P3D/issues/263>
- PR #264: <https://github.com/Chicook/WoldVirtualP2P3D/pull/264>
- Discussion #265: <https://github.com/Chicook/WoldVirtualP2P3D/discussions/265>
- Documento de debate de `DevDevinIA`:
  `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/DEBATE_FUSION_COPILOT_DEVIN_2026-12-23_ES_EN.md`
  (en la rama `DevDevinIA`)
- Cierre de reconciliación de `DevDevinIA`:
  `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/CIERRE_JORNADA_DEVDEVINIA_2026-12-23_RECONCILIACION_ES_EN.md`
  (en la rama `DevDevinIA`)
- Plan vigente de esta rama: `PLAN_DESARROLLO_2026-12-11.md` (M7, túneles y
  registro de sesiones P2P)
- PRs abiertos relacionados: #210, #213 (head esta rama), #260 (debate
  `DevQoderIA` ↔ `DevDeepSeekHarnessIA`)
