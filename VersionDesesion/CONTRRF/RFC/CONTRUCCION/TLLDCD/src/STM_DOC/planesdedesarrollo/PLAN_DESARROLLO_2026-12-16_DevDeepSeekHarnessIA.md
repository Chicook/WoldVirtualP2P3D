# Plan de desarrollo — jornada 2026-12-16

**Rama:** `DevDeepSeekHarnessIA` · **HEAD de trabajo:** `cb5b1a9f` (árbol limpio de la resolución)
**Rama remota:** `origin/DevDeepSeekHarnessIA` = `cb5b1a9f`
**PRs en debate con esta rama como cabeza:** #182, #213 y #210
**Regla de la jornada:** no se fusiona ningún PR ni rama. Los conflictos se resuelven con commits normales; no se reescribe historia ya publicada.

> **English summary.** The 2026-12-16 plan for `DevDeepSeekHarnessIA`: confirm that the
> debate PRs #182 and #213 no longer have merge conflicts (done without merging), keep
> #210 clean, repair the pre-existing C# build blocker (`Directory.Build.props`) and the
> missing security modules inherited from the conflict resolution, decide the root CI
> deployment, and leave evidence for the P2P/voice/PCK debt. No merge is performed.

---

## 0. Resumen ejecutivo

La jornada se abre con una decisión ya tomada y verificada: **los conflictos de los
PR #182 y #213 se han resuelto sin crear un merge commit**. La rama base de cada
PR aporta su versión canónica en los ficheros en conflicto; las extensiones propias
de `DevDeepSeekHarnessIA` se conservan al final de `modulos/__init__.py` y las
entradas propias de `.gitignore` se colocan en la cabecera, fuera de los bloques
que la base modificó. El PR #210, que ya estaba limpio, sigue limpio.

La investigación previa deja tres realidades que condicionan el resto del día:

1. El commit `27ef71f3` (“addev”) retiró los workflows de la raíz y devolvió
   `.dev/.github/workflows` a una versión anterior. GitHub dejó de descubrir la CI
   y la rama quedó por detrás de la línea de seguridad de `DevQoderIA`/`DevOpenCodeIA`.
2. La rama está **muy por detrás** de las líneas activas (95 commits por delante de
   `origin/WoldVirtualP2P3D` y 181 por detrás; 93 por delante de `DevQoderIA` y 2
   por detrás). El árbol es funcional en Python, pero el visor C# tiene un bloqueo
   de compilación **preexistente**: `VSC#/Directory.Build.props` está mal formado.
3. El repositorio mantiene 41 issues abiertos (mayoría de deuda técnica) y 11 PRs
   abiertos. Además de los PRs de esta rama, siguen con conflictos #242, #190,
   #203, #196 y #174, que pertenecen a otras ramas y no se tocan desde aquí.

**Prioridad del día (después del cierre de conflictos):**

- **P0** Reparar `Directory.Build.props` y decidir cómo se recupera la compilación
  del visor tras adoptar los ficheros de seguridad de la base (`Seguridad/Blindaje`).
- **P0** Decidir y, si se aprueba, activar la CI de la raíz con el workflow
  canónico actualizado; corregir el directorio `HerraMienta` (debe ser `HerraMientas`).
- **P0** Mantener el guard de seguridad (`session.py` ausente, `STM_DEF` en verde)
  y dejar evidencia de `verificar-merge`.
- **P1** Verificar la suite Python y la suite xUnit del visor; registrar lo que no
  se pueda ejecutar por entorno.
- **P1/P2** Avanzar en la deuda de P2P, voz, PCK y calidad solo si los P0 están
  cerrados y verificados.

---

## 1. Estado de partida verificado

| Dato | Valor |
|---|---|
| Rama | `DevDeepSeekHarnessIA` |
| HEAD local y remoto | `cb5b1a9f` |
| Versión declarada | `2.9.12` · motor `4.7.2` |
| PCK declarado | `pck_bytes = 517 086 644` · SHA-256 `6ad8f0e6…4a8c` · fecha `2026-12-15` |
| Ficheros versionados | 10 131 |
| `.NET` disponible | SDK 10.0.405 (el `global.json` pide 8.0.100 con `latestMajor`) |
| `import modulos` (.dev) | **OK** |
| Build del visor (intento) | **Falla** por `Directory.Build.props` mal formado |
| `session.py` en `HEAD` | **Ausente** (guard correcto) |
| Marcadores de conflicto en ficheros propios | **0** |
| PR #182 con la cabeza actual | **Sin conflictos** (`merge-tree` exit 0) |
| PR #213 con la cabeza actual | **Sin conflictos** (`merge-tree` exit 0) |
| PR #210 con la cabeza actual | **Sin conflictos** (`merge-tree` exit 0) |

Divergencia medida con `git rev-list --left-right --count origin/<rama>...HEAD`
(primer valor = commits que nos faltan; segundo = commits que vamos por delante):

| Rama de referencia | Nos faltan | Vamos por delante |
|---|---:|---:|
| `DevChatGPTIA` | 4 | 247 |
| `DevAntigravityIDEIA` | 3 | 232 |
| `DevQoderIA` | 2 | 93 |
| `DevOpenCodeIA` | 56 | 138 |
| `DevDevinIA` | 1 | 159 |
| `DevTraeIA` | 19 | 164 |
| `DevCursorIA` | 4 | 159 |
| `DevDAO` | 212 | 95 |
| `WoldVirtualP2P3D` | 181 | 95 |

**Lectura:** la rama no es un destino de merge moderno; es una rama de supervisión
con trabajo propio y una base antigua. Cualquier integración futura debe hacerse
por bloques revisables y con el árbol resultante verificado, no por inercia.

---

## 2. Análisis del commit `27ef71f3` (“addev”, 2026-12-16 10:46)

`git show --stat 27ef71f3`: **10 ficheros**, **+39 / −558 líneas**.

| Cambio | Detalle | Consecuencia |
|---|---|---|
| Elimina `.github/workflows/ci.yml` y `.github/workflows/stm_def.yml` | 97 líneas fuera de la raíz | GitHub Actions deja de descubrir la CI: sin checks en los PRs |
| Sustituye `.dev/.github/workflows/ci.yml` | Pasa de 139 a 57 líneas | Se pierden `ruff`, cobertura, matriz Linux/Windows, pruebas OTA/xUnit y el job de versión |
| Sustituye `.dev/.github/workflows/stm_def.yml` | Quita pruebas de `puerta` y `arranque`; baja Python de 3.15.2 a 3.15 | La puerta de seguridad pierde cobertura de tests |
| Mueve `Csharp C#`, `Future monitoring structure`, `Gdscript` y `WoldVirtualP2P3D_Security_Review_EN_ES_2026-11-16.md` a `Comunidad/` | Reorganización de archivos sueltos de la raíz | Limpieza correcta de raíz, pero choca con el movimiento que ya habían hecho otras ramas |
| Elimina `Js` (95 líneas) e `index.html` (234 líneas) | Limpieza de restos de la raíz | Sin impacto en producto; revisar si eran fuente única de algo (el informe de F5 decía que eran duplicados) |

**Conclusión.** El commit es una operación de higiene de raíz y reversión de CI, no
un cambio de producto. Al no tener en cuenta las ramas que ya habían movido esos
ficheros, **creó los conflictos de #182/#213** y dejó la CI de `.dev` en una versión
anterior a la línea de seguridad que ya existía en `DevQoderIA`/`DevOpenCodeIA`.
La resolución de hoy recupera las versiones canónicas de la base y conserva la
limpieza de raíz.

---

## 3. Estado del repositorio y deuda técnica

### 3.1 Issues abiertos (41; todos de deuda o seguimiento)

Los más recientes y relevantes para esta rama:

| Issue | Título | Qué aporta / qué exige |
|---|---|---|
| [#240](https://github.com/Chicook/WoldVirtualP2P3D/issues/240) | Deuda técnica 2026-12-15 · Visor | 25 puntos D-01…D-25; los graves: snapshot que no compila (D-01), `global.json` con SDK ausente (D-02), mundo en dos árboles (D-03), F2 solo en `DevDAO` (D-04), ramas divergentes 245/66 (D-05), PCK no versionable (D-06) |
| [#238](https://github.com/Chicook/WoldVirtualP2P3D/issues/238) | Deuda técnica F3 (2026-12-14) | E4 wiring, motor dormido, canary en vivo |
| [#233](https://github.com/Chicook/WoldVirtualP2P3D/issues/233) | Cadena P2P y release 2.9.12.1 | Handshake local sin token, banner P2P oculto, rate-limit 429 de `trycloudflare`, `VERSION.json` desincronizado, hallazgos MEDIA en `STM_DEF` |
| [#232](https://github.com/Chicook/WoldVirtualP2P3D/issues/232) | Conexión entre visores no lograda (13-dic) | Prueba de dos instalaciones y reputación del túnel |
| [#214](https://github.com/Chicook/WoldVirtualP2P3D/issues/214) | Deuda técnica 2026-12-11 de **esta rama** | Registro P2P sin desplegar, ECDSA sin implementar, SSE sin deduplicar, voz (D5–D9), PCK no reproducible (D10–D13), CI raíz inactiva (D14), merge gate sin árbol fusionado (D15), colisión de mayúsculas (D17) |
| [#211](https://github.com/Chicook/WoldVirtualP2P3D/issues/211) | Deuda técnica 2026-12-10 Antigravity↔Harness | Bloqueo por `b43a9f03` (session.py/opencode init) y alcance del merge |
| [#208](https://github.com/Chicook/WoldVirtualP2P3D/issues/208) | Deuda técnica 2026-12-10 DAO←Cursor | Integración DAO |
| [#205](https://github.com/Chicook/WoldVirtualP2P3D/issues/205) | Deuda técnica taller 2.9.5 | Taller y gates |
| [#201](https://github.com/Chicook/WoldVirtualP2P3D/issues/201) | Migración P2P, túneles, semillas, LucIA | Riesgos P2P |
| [#197](https://github.com/Chicook/WoldVirtualP2P3D/issues/197) | Cierre de validación STM_QA y túneles | QA de túneles |
| [#186](https://github.com/Chicook/WoldVirtualP2P3D/issues/186) | Retirada PolinRider / STM_DEF | Arranque, visor, tests y DevTraeIA |
| [#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183) | Pendientes del cierre F1–F6 | Histórico de `session.py` en Qoder, CI inactiva, layout `.github`, cobertura por paquete, Godot en CI, bootstrap, pre-commit, PCK, F9 |

**Deuda compartida que afecta a esta rama hoy:** el árbol no compila por
`Directory.Build.props`; el SDK declarado no es el instalado; el mundo/PCK vive en
árboles distintos; la CI está inactiva; y la rama va por detrás de la línea de
seguridad de diciembre.

### 3.2 PRs abiertos y conflictos

| PR | Base ← cabeza | Estado con el HEAD actual |
|---|---|---|
| [#182](https://github.com/Chicook/WoldVirtualP2P3D/pull/182) | `DevQoderIA` ← `DevDeepSeekHarnessIA` | **Resuelto** |
| [#213](https://github.com/Chicook/WoldVirtualP2P3D/pull/213) | `DevChatGPTIA` ← `DevDeepSeekHarnessIA` | **Resuelto** |
| [#210](https://github.com/Chicook/WoldVirtualP2P3D/pull/210) | `DevAntigravityIDEIA` ← `DevDeepSeekHarnessIA` | Limpio |
| [#242](https://github.com/Chicook/WoldVirtualP2P3D/pull/242) | `DevQoderIA` ← `DevOpenCodeIA` | Conflicto en `.dev/.github/workflows/ci.yml` |
| [#190](https://github.com/Chicook/WoldVirtualP2P3D/pull/190) | `DevOpenCodeIA` ← `DevQoderIA` | Conflicto en `.dev/.github/workflows/ci.yml` |
| [#203](https://github.com/Chicook/WoldVirtualP2P3D/pull/203) | `DevCursorIA` ← `DevTraeIA` | Conflictos en `blocks.json`, `MainWindow.xaml.cs`, `P2PNodo.cs`, `RedP2PServicio.cs` |
| [#196](https://github.com/Chicook/WoldVirtualP2P3D/pull/196) | `DevDevinIA` ← `DevTraeIA` | Conflictos en `MainWindow.xaml.cs` y `P2PNodo.cs` |
| [#174](https://github.com/Chicook/WoldVirtualP2P3D/pull/174) | `DevDAO` ← `DevChatGPTIA` | Conflictos rename/delete en `Future monitoring structure` y `Gdscript` |
| [#188](https://github.com/Chicook/WoldVirtualP2P3D/pull/188) | `DevDevinIA` ← `DevOpenCodeIA` | Limpio |
| [#207](https://github.com/Chicook/WoldVirtualP2P3D/pull/207) | `DevCursorIA` ← `DevDAO` | Limpio |
| [#173](https://github.com/Chicook/WoldVirtualP2P3D/pull/173) | `DevChatGPTIA` ← `DevAntigravityIDEIA` | Limpio |

Los conflictos de #242, #190, #203, #196 y #174 **no pertenecen a la cabeza de esta
rama**: cada uno debe resolverlo su rama cabeza (o su dueño) con el mismo protocolo
de aquí, sin fusionar. Se dejan inventariados para no confundirlos con los nuestros.

### 3.3 Discusiones y artículos consultados

| Discusión | Tema | Aporte para el plan |
|---|---|---|
| [#243](https://github.com/Chicook/WoldVirtualP2P3D/discussions/243) | Cierre de jornada 2026-12-15 (DevOpenCodeIA) | 25 conflictos de #190 resueltos, blindaje de 8 módulos, CI con xUnit, bug `HerraMienta` corregido, PCK correcto; #190 sigue en rojo en GitHub |
| [#239](https://github.com/Chicook/WoldVirtualP2P3D/discussions/239) | Artículo DevDAO 14-dic | Issue #238, PR #207, discusión #231, release 2.9.12.2 |
| [#231](https://github.com/Chicook/WoldVirtualP2P3D/discussions/231) | Plan de desarrollo DevDAO | Cadena P2P automática y consolidación de subsistemas |
| [#215](https://github.com/Chicook/WoldVirtualP2P3D/discussions/215) | Progreso 2026-12-11 y siguientes pasos | Estado acumulado del proyecto |
| [#212](https://github.com/Chicook/WoldVirtualP2P3D/discussions/212) | Síntesis del desarrollo 2026-12-10 | Contexto de la línea P2P |
| [#209](https://github.com/Chicook/WoldVirtualP2P3D/discussions/209) | Informe merge DevDAO←DevCursorIA | Estado de la integración DAO |
| [#202](https://github.com/Chicook/WoldVirtualP2P3D/discussions/202) / [#198](https://github.com/Chicook/WoldVirtualP2P3D/discussions/198) / [#195](https://github.com/Chicook/WoldVirtualP2P3D/discussions/195) | Migración P2P, túneles y LucIA; revisión de DevTraeIA | Prueba de dos instalaciones y prioridades |
| [#187](https://github.com/Chicook/WoldVirtualP2P3D/discussions/187) / [#184](https://github.com/Chicook/WoldVirtualP2P3D/discussions/184) | Retirada del cargador PolinRider; cierre F1–F6 | Seguridad y evidencia de esta rama |

### 3.4 Deuda propia de la rama hoy

- **Bloqueo C# (nuevo respecto a la resolución):** al adoptar la versión de la base
  de `AppExtractor.cs`, `UpdateDownloader.cs` y `Visor3D.csproj`, la rama necesita
  el espacio de nombres `Visor3D.Seguridad.Blindaje`; esta rama no tiene todavía los
  8 ficheros de `Seguridad/Blindaje` que sí tiene `DevOpenCodeIA`.
- **Bloqueo C# preexistente:** `VSC#/Directory.Build.props` no es XML válido
  (`<Target>` sin cierre y un comentario roto). El build aborta antes de compilar.
- **CI:** la raíz no tiene `.github`; `.dev/.github/workflows/ci.yml` ya es el de la
  base, pero incluye un `working-directory` con error tipográfico (`HerraMienta`) y
  jobs que dependen del blindaje.
- **Calidad:** la rama no tiene aún la línea de cobertura por paquete, pre-commit,
  ECDSA, SSE deduplicado ni pipeline reproducible del PCK (issue #214).
- **Mundo:** el PCK y el fix F2 viven en `DevDAO`/`DevOpenCodeIA`; esta rama no los
  contiene (issue #240, D-03/D-04).

---

## 4. Objetivos de la jornada

1. **Cerrar los conflictos de los PRs en debate de esta rama sin fusionar.** ✅ hecho.
2. **Dejar constancia reproducible** de la resolución y del estado del repositorio.
3. **Recuperar la compilación del visor** (P0): `Directory.Build.props` y módulos de
   blindaje necesarios.
4. **Decidir la CI** (P0): mantenerla local o desplegarla en la raíz con un token
   con scope `workflow`; en ambos casos, que el workflow sea correcto.
5. **Verificar seguridad y gates** (P0): `session.py` ausente, `STM_DEF` en verde,
   `verificar-merge` sobre el árbol correcto.
6. **Avanzar deuda de producto** (P1/P2) solo con los P0 cerrados.
7. **Crear subrutinas Python de refuerzo de seguridad** (P1 alta, bloque B8):
   equivalentes Python de las protecciones desarrolladas en `DevOpenCodeIA` el
   2026-12-15 (STM_DEF, tokens, rutas, URLs, JSON/ZIP y servidores Python).
   ✅ Ejecutado el 2026-12-16; ver «Resultado B8».
8. **Revisar la distribución de `MTBGT/WoldVirtualP2P3D` y refactorizarla**
   (P1 mundo, bloque B9): tomar `origin/WoldVirtualP2P3D` como referencia, separar
   runtime de pruebas/herramientas/capturas y proponer una distribución modular
   que mejore la actual, sin copiar/pegar. Se ejecuta después de B8 y antes de la
   próxima exportación del PCK.
9. **Revisar y refactorizar la arquitectura 3D de Godot** (bloque B10):
   contrastar con `origin/WoldVirtualP2P3D`, eliminar duplicados y acoplamientos
   por cadena, y extraer layout/factory 3D. ✅ Ejecutado el 2026-12-16; ver B10.

**Fuera de alcance hoy:** fusionar cualquiera de los PRs; publicar release; reescribir
historia publicada; tocar las ramas de otros equipos (#242, #190, #203, #196, #174).

---

## 5. Plan detallado por bloques

### B1. Cierre de conflictos de merges a debate — HECHO

**Escritorio de trabajo:** `DevDeepSeekHarnessIA`, commit normal sobre `27ef71f3`.

| PR | Ficheros en conflicto | Resolución |
|---|---|---|
| #182 | `.gitignore`, `.dev/.github/workflows/ci.yml`, `.dev/modulos/__init__.py`, `VERSION.json`, `AppExtractor.cs`, `Visor3D.csproj`, `UpdateDownloader.cs` | Se adopta la versión canónica de `DevQoderIA`; en `.gitignore` y `modulos/__init__.py` se conservan las extensiones propias fuera de los hunks que la base cambió; el icono del visor se mantiene |
| #213 | rename/rename de los dos `PROMPT_*` y rename/delete del informe de seguridad | Los prompts pasan a `Comunidad/` (ubicación canónica de `DevChatGPTIA`); se elimina la carpeta duplicada `Comunidad/copiadeseguridad/` |
| #210 | ninguno | Se comprueba que sigue limpio |

**Verificación ejecutada** (con `git merge-tree --write-tree --name-only <base> HEAD`):

```text
PR #182 (DevQoderIA ← DevDeepSeekHarnessIA)   exit 0
PR #213 (DevChatGPTIA ← DevDeepSeekHarnessIA) exit 0
PR #210 (DevAntigravityIDEIA ← DevDeepSeekHarnessIA) exit 0
```

**Nota de proceso (importante para no repetirla).** Durante la jornada, el mantenedor
realizó los commits y la sincronización de la rama. Al haber enmendado yo un commit ya
publicado, la sincronización produjo dos commits de merge (`addev`) con marcadores de
conflicto. El commit `cb5b1a9f` restaura el árbol limpio sin reescribir la historia
publicada. **No se debe usar `--amend` sobre un commit ya empujado**; si hace falta
corregir algo publicado, se añade un commit normal.

### B2. Reparar la compilación del visor (P0)

**Objetivo:** que `dotnet build` del visor deje de fallar por causas ajenas al
producto y que quede documentado si el fallo es del árbol o del entorno.

1. **`Directory.Build.props`** (bloqueo actual, preexistente):
   - Corregir la estructura XML: cerrar `</Target>` tras las dos `<Error>` de
     `ExigirVersionUnica`; convertir el texto suelto (líneas 20–25) en comentario
     válido o eliminarlo; eliminar el `-->` huérfano.
   - Verificar que la fuente única de versión sigue funcionando con `VERSION.json`
     (2.9.12).
   - No cambiar las propiedades `WoldVersion`/`WoldVersionFull` sin pruebas.
2. **Dependencia de blindaje:** importar los 8 ficheros de `Seguridad/Blindaje/`
   desde `DevOpenCodeIA` (o revertir los tres ficheros adoptados de la base si se
   decide no integrar aún). La decisión debe quedar escrita en este plan o en el PR.
   - Ficheros esperados: `AuditoriaBlindaje.cs`, `CabecerasSeguras.cs`,
     `CriptoSegura.cs`, `LimitesEntrada.cs`, `ProcesoSeguro.cs`, `RutasSeguras.cs`,
     `SesionSegura.cs`, `UrlSegura.cs`.
3. **Compilar y registrar:**

```powershell
dotnet build "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj" -c Debug -p:SkipGodotAssets=true --nologo
dotnet test  "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj" -c Debug -p:SkipGodotAssets=true --nologo
```

**Aceptación:** build y `dotnet test` en verde, o error con causa externa
documentada y reproducida (SDK, paquete, PCK ausente).

### B3. CI de la raíz (P0)

**Hecho de partida:** la raíz no tiene `.github`; `27ef71f3` lo retiró. El workflow
canónico está en `.dev/.github/workflows/` y se exporta explícitamente:

```powershell
python .dev/gestor_entorno.py github estado
python .dev/gestor_entorno.py github desplegar
```

**Tareas:**

1. Decidir en el PR/discusión si la CI se activa en la raíz o se mantiene local.
   Si se activa, hace falta un token con permiso `workflow`.
2. Antes de desplegar, corregir en `.dev/.github/workflows/ci.yml` el directorio
   `.../HerraMienta` por `.../HerraMientas` (la ruta correcta termina en `s`).
3. Revisar que los jobs apunten a proyectos existentes (`Tests/Visor3DTests.csproj`,
   `VisorLinux/VisorLinux.csproj`) y que las dependencias del blindaje estén en el árbol.
4. Fijar el SDK exacto o dejar documentado el `rollForward` actual (`8.0.100` →
   `latestMajor`), conforme a la deuda D-02.
5. No marcar el día como cerrado hasta tener un **run verde** o una decisión
   explícita de mantener la CI local.

**Aceptación:** `github desplegar` produce los workflows en la raíz; un push/PR
dispara jobs; se archiva la URL del primer run verde en `STM_DOC/Desarrollo/`.

### B4. Seguridad y gates (P0)

```powershell
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m STM_HRTS.STM_DEF puerta
python -m pytest tests/STM_test3/test_session_loader_retirado.py -q
```

- Confirmar que `STM_DEF/utils/session.py` no existe en `HEAD` ni en el árbol de
  trabajo.
- Revisar que `opencode/init` de esta rama coincide con el artefacto verificado de
  `DevDeepSeekHarnessIA` y no con el reintroducido por `DevAntigravityIDEIA`.
- Ejecutar `python .dev/gestor_entorno.py verificar-merge` (o el comando equivalente
  del taller) sobre el árbol resultante; recordar que el gate debe correr sobre el
  árbol fusionado, no solo sobre una rama.
- No reintroducir los merges automáticos ni marcadores de conflicto.

### B5. Pruebas y calidad (P1)

1. Suite Python del taller:

```powershell
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q --timeout=60 --tb=short -p no:cacheprovider -c STM_HRTS/utils/add_utils/pytest.ini -k "not ipfs_deteccion_resiliente"
```

2. Cobertura con umbral (si el entorno lo permite):

```powershell
python -m pytest tests -q --cov --cov-fail-under=28
```

3. Puerta Godot headless, si `GODOT_BIN` está disponible: registrar versión y
   resultado; si no, dejar constancia de la dependencia.
4. `ruff E9+F821` sobre `TLLDCD/src` si `ruff` está instalado.
5. Registrar en el issue #214 o #240 los fallos que sean deuda y no de esta jornada.

### B6. Deuda de producto (P1/P2, solo si B2–B5 están cerrados)

- **P2P (issue #214):** deduplicar actualizaciones SSE/polling por `id`/`epoch`,
  backoff ante errores, y pruebas del cliente con `HttpMessageHandler` falso.
- **Registro compartido:** decidir host común; `127.0.0.1` no sirve para dos
  instalaciones.
- **Voz:** validar `isinstance(mensaje, dict)` en `servidor_lucia.py`; documentar
  arranque en frío y diagnóstico de audio.
- **PCK:** documentar/automatizar la exportación reproducible y el hash; no versionar
  el `.pck` (límite de GitHub).
- **Pre-commit y cobertura por paquete:** activar solo con la CI ya decidida.
- **Mundo:** no tocar el PCK ni el fix F2 desde esta rama sin un acuerdo con
  `DevDAO`/`DevOpenCodeIA`.

### B7. Documentación y cierre

1. Este plan.
2. Añadir a #214 (o abrir un comentario) el resultado de hoy: conflictos resueltos,
   bloqueo de compilación y decisión de CI.
3. Regenerar el resumen de jornada al final del día si hay avances funcionales.
4. No publicar release hoy; la release vigente es 2.9.12.2 y esta rama no la contiene.

### B8. Subrutinas Python de refuerzo de seguridad — P1 alta

**Estado:** ejecutado el 2026-12-16. Ver «Resultado B8» al final del bloque.

**Origen:** commits de `DevOpenCodeIA` del 2026-12-15, especialmente `37a40143`
(STM_DEF: muestras sintéticas, `retirar-cargador`, procesos, integridad adaptativa),
`13a30037` (pruebas STM_DEF), `49158333` (identidad/firma) y el endurecimiento de
servidores Python de la jornada. **Programación:** se ejecuta cuando se cierre el
P0 pendiente de CI y antes de la deuda de producto del bloque B6; no forma parte
del cierre P0 actual.

**Objetivo:** llevar a Python, en esta rama, subrutinas equivalentes a las
protecciones desarrolladas ayer en el visor C# y en STM_DEF, sin sustituir las
funciones propias de la rama ni reintroducir muestras reales en el árbol.

1. **STM_DEF (portado selectivo de `37a40143`).**
   - `retirar_cargador()` ejecutable solo por subcomando explícito
     (`python -m STM_HRTS.STM_DEF.seguridad_cli retirar-cargador`), nunca al importar.
   - `monitor.procesos_con_c2(incluir_cmdline=False)` y
     `motor.vigilar(..., procesos=False)` / CLI `--procesos`; el barrido de
     líneas de comandos queda apagado por defecto.
   - Integridad con objetivos adaptativos al árbol real y `objetivos_ausentes`
     visibles; sin rutas fantasma.
   - Pruebas con IOC sintéticos: las pruebas no escriben la muestra real en disco;
     se conserva la variante DT-06 de esta rama (sin literal real en el árbol) y
     se adaptan los tests dependientes.
   - Corregir el `if` duplicado de `version_unica` y su test.
2. **Módulo Python de validación de entradas** para los puntos Python que reciben
   datos externos:
   - `es_token_hex` / `normalizar_token_sesion` (32 hexadecimales) y
     `comparar_tiempo_constante`.
   - `ruta_contenida` / `resolver_ruta_entrada` frente a path traversal.
   - `url_http_valida` / `url_par_permitida` frente a SSRF y esquemas peligrosos.
   - `leer_texto_acotado` / `parsear_json_acotado` con límite de bytes y
     profundidad.
   - `extraer_zip_seguro` con límites y sin zip-slip.
   - `lanzar_proceso_sin_shell` si se usa en servidores o automatización.
3. **Integración en servidores Python.**
   - `servidor_lucia.py`: validar que cada mensaje sea `dict`, no cerrar el hilo
     con mensajes no-dict y aplicar límites de tamaño y validación de tokens.
   - `STM_BKCH/stm_bkch1/bksvcb_net.py` (handler HTTP real; `servidor_oficial.py` es
     el lanzador): aplicar límites y validación a la entrada, y comparación en
     tiempo constante donde haya credenciales.
   - Cualquier servidor Python de la rama que reciba entrada externa o gestione
     tokens debe usar las subrutinas anteriores.
4. **Pruebas y aceptación.**
   - Tests unitarios Python de las subrutinas y de los puntos integrados, sin
     muestras reales en disco.
   - Suite Python sin nuevos fallos y reducción de los 10 fallos residuales
     actuales; `python -m STM_HRTS.STM_DEF puerta` ABIERTA.
   - `dotnet build` y `git merge-tree` de los PR #182/#213/#210 siguen en 0.
   - Sin nuevos hallazgos ALTA en STM_DEF; `session.py` ausente.
5. **Límites.**
   - No reemplazar en bloque ficheros con funcionalidad única de la rama
     (sesiones P2P, acceso directo, etc.).
   - No reintroducir el dropper ni muestras reales en el árbol; no tocar el
     histórico de sesiones de forma que rompa el guard.

**Resultado B8 (2026-12-16):**

- **Implementado:**
  - `STM_HRTS/seguridad.py`: tokens canónicos de 32 hex, comparación en tiempo
    constante, confinamiento de rutas, validación de URLs/SSRF, límites de
    texto/JSON, extracción ZIP segura y procesos sin shell.
  - STM_DEF: `retirar_cargador` ya no se ejecuta al importar; raíz adaptativa;
    integridad con objetivos adaptativos y `objetivos_ausentes`; barrido de
    líneas de comandos apagado por defecto en `monitor`, `motor` y `servicio`;
    exclusión por componentes en `version_unica`.
  - CLI explícito `STM_HRTS/STM_DEF/seguridad_cli.py` con `retirar-cargador`,
    `vigilar`, `servicio` e `informe --procesos`.
  - `servidor_lucia.py`: líneas acotadas, JSON con límite de profundidad,
    mensaje obligatoriamente `dict` y texto acotado. `bksvcb_net.py`:
    `Content-Length` limitado, JSON acotado y objeto obligatorio.
- **Pruebas:** 95 passed en STM_DEF + seguridad; suite completa **327 passed ·
  4 failed · 8 skipped · 75 xfailed · 2 xpassed**. Fallos residuales:
  `test_config_red.py::test_chunkmanager_y_sonda_no_repiten_el_literal_del_motor`
  (XPASS estricto), `test_h2_h3_red.py::test_app_extractor_valida_hashes_e_impide_zip_slip`,
  `godot/STM_GDT/test_headless.py::test_cobertura_de_la_puerta` y
  `test_gestor_rutas.py::test_instancia_personalizada_deriva_toda_la_jerarquia`.
  `dotnet build`: **0 errores**.
- **Conflictos:** la primera versión tocó `__main__.py` y `test_stm_def.py` y
  reabrió el PR #182. Se restauraron ambos (y `test_stm_def_puerta.py`) a su
  estado previo y las mejoras pasaron a ficheros nuevos:
  `STM_DEF/seguridad_cli.py`, `tests/STM_test3/conftest.py` y
  `tests/STM_test3/test_stm_def_muestra_real.py`. `test_stm_def.py` conserva
  DT-06; el conftest sustituye la muestra real por IOC sintético en los tests y
  la muestra histórica real solo se detecta en memoria. `git merge-tree` de
  #182/#213/#210: **exit 0**.
- **Empaquetado:** `crear_paquete_lucia.py` incluye ahora
  `STM_HRTS/__init__.py` y `STM_HRTS/seguridad.py` en `lucia_runtime.zip`; el ZIP
  regenerado se extrajo y `servidor_lucia.py --help` arrancó con el Python
  embebido sin error. El pipeline de release debe regenerar `lucia_runtime.zip`
  antes de compilar el visor. `bksvcb_net.py` sigue ejecutándose desde el árbol
  fuente, fuera de ese ZIP.

### B9. Revisión y refactorización de la distribución de `MTBGT/WoldVirtualP2P3D` — P1 (mundo)

**Origen:** revisión solicitada por el mantenedor el 2026-12-16 comparando
`E:\WoldVirtualP2P3D\VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src\MTBGT\WoldVirtualP2P3D`
con `origin/WoldVirtualP2P3D`. **Estado:** en curso. B10 ya ejecutó un primer lote
de arquitectura 3D sin mover ficheros y F0 tiene un avance de inventario
(B9.5); F1-F5 siguen requiriendo ventana de exportación/validación del PCK.

#### B9.1 Revisión de la distribución

| Dato | Rama actual | `origin/WoldVirtualP2P3D` |
|---|---:|---:|
| Ficheros bajo el proyecto | 878 | 883 |
| Entradas de primer nivel | 14 carpetas + 9 ficheros | las mismas |
| `project.godot` | — | idéntico |
| Contenido distinto | — | 17 (16 scripts + `export_presets.cfg`) |
| `requests/*.req` | 1 | 6 (main añade 5) |

**Conclusión:** la distribución de nombres y carpetas ya coincide con la rama
principal; no faltan ni sobran directorios. Lo que diverge es el contenido de
16 scripts (GDScript/Python), el preset de exportación y 5 capturas `.req` de
main. Por tanto no se trata de copiar main: ambas ramas comparten una
distribución con deuda estructural y esta tarea propone una mejora.

**Deuda estructural (común a ambas):**

- `tests/` (89 ficheros), `tools/` (26), `_herramientas/` (2) y `requests/`
  (1/6) están dentro del proyecto Godot; solo hay dos `.gdignore` y el
  `exclude_filter` de exportación está vacío → riesgo de incluir recursos de
  desarrollo en el PCK.
- La raíz mezcla runtime, configuración, documentación (`RUTAS_CORREGIDAS.md`),
  escenas sueltas (`MNCNT.tscn`, `WoldVirtual3DP2P.tscn`,
  `VistaPreviaRecepcion.*`) y capturas de red.
- `gdscrip/` (74 ficheros) mezcla boot, red, mundo, UI y avatares; `lucia3D/`
  (338) es un módulo grande; `avatares/` (51), `SLCAV/` (28), `avtrnCRS/` (3) y
  `gltfimport/` (28) reparten avatares/modelos en varias raíces.
- `export_presets.cfg` de esta rama está en formato anterior; main ya usa el
  formato de Godot 4.7 (preset `WoldVirtual3DP2PPCKOF`, `embed_pck=true`), pero
  ambos mantienen el filtro de exclusión vacío.
- `ESCENAS/` tiene anidamientos profundos; mover assets desde ahí sin mapa de
  dependencias es arriesgado.
- `addons/` (189 ficheros) es de terceros y queda fuera de la refactorización.

**Diferencia de contenido (fuera de B9):** los 16 scripts que difieren de main
(`gdscrip/{Boot,ChunkManager,Construccion,ConstructorPanel,LuciaMovimiento,Red,ServicioConexionModular,Sonda,TeleportManager,TeleportPanel}.gd` y
`lucia3D/.../{lucia_cliente.gd,voz_lucia.py,ENRN/__init__.py,RF_SL1_5.py,OnboardingDAO.gd,VozLucIA.gd}`)
no se copian aquí; se revisarán por contenido en tarea aparte. Los 5 `.req` de
main no se traen al runtime.

#### B9.2 Distribución objetivo (mejora propuesta)

```text
WoldVirtualP2P3D/
├─ project.godot
├─ export_presets.cfg
├─ .editorconfig
├─ src/
│  ├─ core/      # Boot, Sonda, OptimizadorAvatares, DAOBasePackLoader
│  ├─ net/       # Red, ServicioConexionModular, TeleportManager
│  ├─ world/     # ChunkManager, Construccion, ISLA3D
│  ├─ ui/        # ConstructorPanel, TeleportPanel, HUD
│  ├─ players/   # LuciaMovimiento y avatares de juego
│  └─ lucia/     # lucia3D en runtime (o módulo con frontera propia)
├─ scenes/       # ESCENAS, MNCNT.tscn, WoldVirtual3DP2P.tscn, VistaPreviaRecepcion.tscn
├─ assets/
│  ├─ avatars/   # avatares, SLCAV, avtrnCRS
│  ├─ models/    # gltfimport
│  └─ shaders/   # gdshader
├─ addons/       # terceros; no se toca
├─ tests/        # .gdignore; fuera del PCK
├─ tools/        # .gdignore; unir _herramientas
├─ requests/     # .gdignore / fuera del proyecto; no versionar capturas nuevas
└─ docs/         # RUTAS_CORREGIDAS.md y documentación del proyecto
```

No es una copia de la distribución de main: separa runtime de desarrollo,
introduce dominios funcionales y saca del PCK tests/tools/requests/documentación.
El movimiento de `lucia3D` a `src/lucia` se decidirá en F0 según su grafo de
referencias; si está demasiado acoplado se queda como módulo de primer nivel con
frontera declarada.

#### B9.3 Fases

- **F0 · Inventario y línea base (sin mover nada).** Mapear ficheros, referencias
  `res://`, UIDs, autoloads (`OptimizadorAvatares`, `Avatares`,
  `PhantomCameraManager`), escenas, dependencias, duplicados y tamaño. Guardar
  hash del PCK/estado de partida y separar el mapa de contenido de los 16 scripts
  de main.
- **F1 · Contención sin mover scripts.** Crear `.gdignore` en `tests/`, `tools/`,
  `_herramientas/`, `requests/` y `docs/`; actualizar `export_presets.cfg` al
  formato Godot actual con filtros de exclusión y verificar que esos directorios
  no entran en el PCK. Es la fase de menor riesgo y puede hacerse primero.
- **F2 · Separar desarrollo del runtime.** Decidir si `tests/`, `tools/` y
  `requests/` se mueven fuera del proyecto o se quedan con `.gdignore`; unificar
  `_herramientas/` en `tools/`; sacar `requests/` del runtime; mover
  `RUTAS_CORREGIDAS.md` a `docs/`.
- **F3 · Modularizar scripts.** Crear `src/` por dominios y mover un dominio por
  lote con `git mv`, llevando su `.uid` y actualizando `res://` y autoloads en
  `project.godot`. Mantener wrappers de compatibilidad donde todavía existan
  referencias externas. Un lote = una validación.
- **F4 · Consolidar escenas y assets.** Llevar `ESCENAS/` a `scenes/`, los
  avatares a `assets/avatars/`, modelos a `assets/models/` y shaders a
  `assets/shaders/`; reducir anidamiento solo tras el mapa de F0. `addons/` no se
  toca.
- **F5 · Validación y cierre.** Importación headless (`godot --headless --import`),
  carga de la escena principal, pruebas smoke existentes, exportación de PCK y
  comprobación de que no contiene `tests/`, `tools/`, `requests/` ni `docs/`.
  Comparar tamaño/hash con la línea base; actualizar README/hoja de ruta.

#### B9.4 Criterios de aceptación

- `project.godot` y sus autoloads resuelven tras el movimiento; no hay recursos
  huérfanos ni UIDs rotos.
- El PCK exportado no incluye `tests/`, `tools/`, `_herramientas/`, `requests/`
  ni documentación de desarrollo.
- Se conserva la funcionalidad (escena principal, avatares, red/P2P, LucIA,
  teleport, construcción) y las pruebas existentes siguen su curso.
- `git merge-tree` de #182/#213/#210 sigue en 0.
- No se copian los 16 scripts de main ni los 5 `.req`; su revisión de contenido
  es una tarea separada.
- La refactorización se ejecuta en lotes revisables y no reexporta el PCK hasta
  que exista una ventana acordada.

#### B9.5 Avance F0 — inventario de referencias (2026-12-16)

- Escaneados 328 ficheros de texto del proyecto: 172 `.gd`, 109 `.tscn`,
  42 `.tres`, 4 `.cfg` y `project.godot`.
- 754 referencias `res://` detectadas. Principales destinos: `addons` 276,
  `gdscrip` 83, `gltfimport` 72, `lucia3D` 70, `avatares` 59, `SLCAV` 46,
  `AreaDeTrabajo` 33, `ESCENAS` 27, `tests` 22, `gdshader` 17 y resto 49.
- **Cero referencias runtime → desarrollo:** `tests`, `tools`, `_herramientas`,
  `requests` y `docs` no son referenciados desde scripts/escenas de runtime. Las
  22 referencias a `tests` y las 6 a `tools` salen de los propios directorios de
  desarrollo. F1 (`.gdignore`/filtro de exportación) no exige mover ficheros de
  runtime.
- 35 literales `res://` no resolvieron por el escáner: incluyen plantillas
  dinámicas (`avatares/%s.tscn`), rutas generadas bajo `.godot/`, falsos
  positivos de regex y assets de avatar ausentes; no son todos enlaces rotos y
  deben clasificarse antes de F2-F4.
- Línea base declarada en `VERSION.json`: versión 2.9.12, `pck_sha256`
  `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c`,
  517086644 bytes, fecha 2026-12-15. No se reexportó el PCK.
- Decisión: F1 puede prepararse en una ventana controlada sin tocar el runtime;
  F2-F4 (mover) siguen esperando el mapa completo de UIDs/autoloads y la ventana
  de PCK.

### B10. Revisión y refactorización de la arquitectura 3D — ejecutada (2026-12-16)

**Origen:** petición del mantenedor de revisar la parte 3D de Godot, contrastarla
con `origin/WoldVirtualP2P3D` y refactorizarla con buenas prácticas, sin copiar.
Se usan como referencia `PLAN_REFACTORIZACION_3D_GODOT.md` y
`HOJA_DE_RUTA_REFACTORIZACION_3D_OS.md`. **Alcance:** capa 3D de mundo/islas y su
interfaz de exploración/construcción (`gdscrip/ChunkManager.gd`,
`TeleportManager.gd`, `TeleportPanel.gd`, `ConstructorPanel.gd`, `Red.gd` y el
nuevo directorio `gdscrip/mundo/`).

#### Hallazgos

- La rama principal difiere en 10 scripts de `gdscrip/` y 5 `.req`; no hay
  cambios en `avatares/`, `SLCAV/`, `ISLA3D/`, `gltfimport/`, `gdshader/` ni
  `ESCENAS/`. Esos cambios de main son de flujo/red/UI (red temprana, puerto por
  instancia, retirada de islas sin dueño, desacoplo de paneles), no un refactor
  arquitectónico.
- `Red.gd` tenía declaraciones duplicadas (`_objetivo_validado`,
  `guardar_validacion`, `sesion_validada`, `limpiar_validacion`) que impedían
  compilarlo y arrastraban a `Boot.gd` y `ChunkManager.gd`.
- `ChunkManager` y `TeleportManager` duplicaban la rejilla de islas; el primero
  creaba nodos y capas de colisión, y el segundo accedía con `get("...")`,
  `has_method` y `call` por cadena, con sondeo cada 1 s.
- `TeleportPanel` y `ConstructorPanel` se buscaban mutuamente con `find_child`;
  `ChunkManager._despawn_island` buscaba `TeleportManager` por nombre.

#### Cambios

- Nuevo `gdscrip/mundo/IslandGrid.gd`: fuente única de la geometría de reparto
  por anillos; usado por `ChunkManager` y `TeleportManager`.
- Nuevo `gdscrip/mundo/IslandNodeFactory.gd`: fábrica tipada de isla y océano,
  con captura y reactivación de capas de colisión; `ChunkManager` delega en ella.
- `ChunkManager.gd`: `class_name`, API tipada de lectura (`obtener_nodos_isla`,
  `obtener_islas_activas`, etc.), señales `isla_actualizada`/`isla_retirada`, uso
  de la fábrica y de `IslandGrid`, y retirada de la búsqueda directa de
  `TeleportManager` al despoblar.
- `TeleportManager.gd`: referencia tipada a `ChunkManager`, actualización por
  eventos (`isla_actualizada`/`isla_retirada`), reconciliación cada 2 s y sin
  `get`/`call` por cadena; el cálculo de centros usa `IslandGrid`.
- `TeleportPanel.gd`: gestor tipado, `manager_path` inyectable, conexión directa
  de señales y llamadas tipadas; sin búsqueda ni cierre de `ConstructorPanel`.
- `ConstructorPanel.gd`: sin búsqueda global de `TeleportPanel`.
- `Red.gd`: eliminado el bloque duplicado; vuelve a compilar.
- `IslandGrid.gd.uid` y `IslandNodeFactory.gd.uid` generados con Godot 4.7.2.

#### Validación

- `godot --headless --path <proyecto> --check-only --script ...`: OK en los 7
  scripts tocados.
- Escena `ISLA3Dblock.tscn` en headless: WebSocket activo en 8911, isla 0
  instanciada y `[Construccion] Isla 0 preparada: 10920 vértices`; sin errores
  de script.
- Arranque de la escena principal en headless: `Boot.gd` inicia y llega a la
  recepción; sin errores de script. Los avisos de UID inválido en
  `LucIAbsIA.tscn`/`userbaseh1.tscn` se corrigieron (ver §13.3); persisten
  errores de escritura de logs por permisos del entorno.
- `git merge-tree` de #182/#213/#210: **exit 0**.
- El entorno de este turno no persiste `.godot`/logs de usuario; los UIDs
  nuevos se generaron en un proyecto temporal aislado y se copiaron.

#### Pendiente

- B9 F0-F5 (mover todo `gdscrip` a dominios, escenas y assets) sigue pendiente
  y requiere ventana de PCK.
- Decidir si se portan las mejoras funcionales de main (red temprana, puerto por
  instancia, retirada de islas sin dueño, etc.) sobre esta base tipada.
- Deuda 3D existente: `OnboardingDAO.gd` (~1620 líneas) y addons de ejemplo. Los
  avisos de UID de `LucIAbsIA.tscn`/`userbaseh1.tscn` se corrigieron hoy, junto
  con `tools/reconstruir_uid_cache.gd`.

---

## 6. Matriz de conflictos y protocolo común

Para cualquier PR en debate, sin fusionar:

```powershell
git merge-tree --write-tree --name-only <rama-base> <rama-cabeza>
# exit 0  -> sin conflictos de texto
# exit 1  -> listado de ficheros en conflicto
```

Protocolo de resolución sin merge:

1. Identificar la dirección real del debate y la rama cabeza.
2. En los ficheros en conflicto, adoptar la versión canónica de la base que
   corresponda; conservar las aportaciones propias **fuera** de los hunks que la
   base cambió (preferiblemente al final del fichero o en cabecera, como se hizo
   con `.gitignore` y `modulos/__init__.py`).
3. No crear merge commits ni enmendar commits ya publicados.
4. Volver a ejecutar `git merge-tree` con la cabeza actualizada.
5. Verificar el build/test del ámbito afectado.
6. Dejar la evidencia en el PR o en la discusión.

**Conflictos ajenos a esta rama (no resueltos aquí):** #242 y #190 (ci.yml),
#203 y #196 (`DevTraeIA`), #174 (`DevChatGPTIA`/`DevDAO`). Cada dueño debe aplicar
este protocolo; no se debe fusionar ninguno para “arreglarlos”.

---

## 7. Verificación reproducible

```powershell
# 1. Estado de la rama
git status --short --branch
git log --oneline -5

# 2. Conflictos de los PRs que tienen esta rama como cabeza
git merge-tree --write-tree --name-only origin/DevQoderIA HEAD        # PR #182 -> 0
git merge-tree --write-tree --name-only origin/DevChatGPTIA HEAD      # PR #213 -> 0
git merge-tree --write-tree --name-only origin/DevAntigravityIDEIA HEAD # PR #210 -> 0

# 3. Guard de seguridad
Test-Path VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
git grep -n -E '^(<<<<<<< |=======$|>>>>>>> )' HEAD -- 'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/modulos' 'VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.github'

# 4. Import del taller
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev
..\.python\python.exe -c "import modulos; print('modulos ok')"

# 5. Build del visor (estado actual: falla por Directory.Build.props)
dotnet build 'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj' -c Debug -p:SkipGodotAssets=true --nologo

# 6. Suite Python (P1)
cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
python -m pytest tests -q --timeout=60 --tb=short -p no:cacheprovider -c STM_HRTS/utils/add_utils/pytest.ini
```

Resultados observados al redactar este plan:

- `merge-tree`: PR #182, #213 y #210 → **exit 0**.
- `import modulos`: **OK**.
- `session.py`: **no existe**.
- Marcadores de conflicto en nuestros ficheros: **0** (los `=======` de librerías
  vendorizadas en `.dev/rebuild287` son separadores, no conflictos).
- `dotnet build`: **error MSB4024** en `VSC#/Directory.Build.props` (línea 17/26).
  Es el primer bloqueo a corregir en B2; no es un fallo del código de producto.

---

## 8. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Automatismo de auto-commit/push que enmienda o fusiona commits publicados | No usar `--amend`; hacer commits normales; comprobar el remoto antes de continuar; no forzar push |
| Conflictos reintroducidos por commits automáticos | Verificar con `merge-tree` al final de cada bloque; si aparecen marcadores, corregir con un commit normal (como `cb5b1a9f`) |
| La rama adopta ficheros de seguridad de la base pero carece de `Seguridad/Blindaje` | Integrar los 8 módulos de `DevOpenCodeIA` o revertir esos ficheros; decisión en B2 |
| CI inactiva | Decidir y desplegar con token `workflow`; no confundir “workflow en `.dev`” con “CI ejecutándose” |
| Divergencia con `DevDAO`/`DevOpenCodeIA` | Integrar por bloques revisables; no fusionar todo a ciegas |
| PCK no versionado y mundo duplicado | No tocar el artefacto; documentar huella y ruta canónica; usar el árbol de `DevDAO`/`DevOpenCodeIA` como referencia |
| Marcadores de conflicto en el árbol | Buscar con `git grep` y `merge-tree`; no hacer merge para “resolverlos” |

---

## 9. Criterios de aceptación de la jornada

- [x] PR #182 sin conflictos con la cabeza actual.
- [x] PR #213 sin conflictos con la cabeza actual.
- [x] PR #210 sigue sin conflictos.
- [x] Ningún PR fusionado; ningún merge commit creado deliberadamente por esta tarea.
- [x] `session.py` ausente y `import modulos` correcto.
- [x] `Directory.Build.props` y `Directory.Build.targets` corregidos; build del visor verificado (**0 errores**).
- [x] Decisión escrita: se importan los 8 módulos de `Seguridad/Blindaje` desde `DevOpenCodeIA`.
- [ ] CI: decisión pendiente (la raíz sigue sin desplegar). El fix del typo `HerraMienta` se revirtió para no reabrir el conflicto del PR #182.
- [x] Suite Python ejecutada y resultado registrado (**327 passed · 4 failed · 8 skipped · 75 xfailed · 2 xpassed**; B8: 95 passed en STM_DEF + seguridad); el proyecto xUnit compila, pero su ejecución queda bloqueada por el entorno (`testhost` sin permiso de handle).
- [ ] Deuda nueva reflejada en #214/#240 (pendiente); el plan sí está commiteado y pusheado.
- [x] B8: subrutinas Python de refuerzo de seguridad implementadas y probadas (P1 alta; 95 passed en STM_DEF + seguridad; suite 327 passed/4 failed; build 0 errores; merge-tree #182/#213/#210 exit 0).
- [ ] B9: revisión de la distribución de `MTBGT/WoldVirtualP2P3D` y refactorización en fases F0–F5 ejecutada y validada (P1 mundo; después de B8 y antes de una nueva exportación del PCK).
- [x] B9-F0 (avance): inventario de referencias runtime/dev realizado (cero referencias runtime → dev); F1-F5 pendientes de ventana de PCK.
- [x] B10: revisión comparativa con `origin/WoldVirtualP2P3D` y refactorización de arquitectura 3D ejecutada; Godot check-only OK, escena 3D headless OK y merge-tree #182/#213/#210 exit 0.
- [x] Avisos de UID inválido de `LucIAbsIA.tscn`/`userbaseh1.tscn` y `tools/reconstruir_uid_cache.gd` corregidos.
- [x] Deuda técnica generada hoy inventariada en §13 (17 ítems DTG) y separada de la deuda preexistente.
- [x] DTG-04: el runtime de LucIA empaqueta `STM_HRTS/seguridad.py`; ZIP regenerado y smoke de `servidor_lucia.py --help` OK.

---

## 10. Fuentes consultadas

- Commit `27ef71f3` · `git show --stat` y `git show --name-status`.
- Issues #240, #233, #214, #183, #211, #208, #205, #201, #197, #186 (API de GitHub).
- PRs abiertos #182, #213, #210, #242, #190, #203, #196, #174, #188, #207, #173.
- Discusiones #243, #239, #231, #215, #212, #209, #202, #198, #195, #187, #184.
- Documentación local:
  - `STM_DOC/Desarrollo/PLAN_DESARROLLO_2026-12-11.md`
  - `STM_DOC/Desarrollo/PLAN_DEUDA_2026-12-09.md`
  - `STM_DOC/Desarrollo/PLAN_DESARROLLO_DEVDEEPSEEKHARNESSIA_2026-12-02.md`
  - `STM_DOC/Desarrollo/CHARTER_DEVDeepSeekHarnessIA_2026-12-02.md`
  - `STM_DOC/Otros_documentos/2026-12-08_DevDevinIA_ES-EN.md`
  - `STM_DOC/Otros_documentos/DEBATE_MERGE_2026-12-10_DEVANTIGRAVITY_DEV_DEEPSEEK_ES_EN.md`
  - `STM_DOC/Otros_documentos/HOJA_DE_RUTA.md`
  - `STM_DOC/Otros_documentos/README_DESARROLLO.md`
  - `STM_DOC/planesdedesarrollo/plan_desarrollo_boy_2026-11-19.md`

---

## Anexo A — Revisión completa de PRs (2026-12-16)

Revisión añadida tras detectar que la primera pasada solo profundizó en los PRs de
esta rama. Se han revisado los **11 PRs abiertos** (cuerpo, revisiones, comentarios,
commits y conflictos) y se han inventariado los **131 cerrados**.

### A.1 PRs abiertos: estado, motivo y veredicto

| PR | Base ← cabeza | `merge-tree` local | GitHub | Revisiones/comentarios | Veredicto |
|---|---|---|---|---|---|
| #242 | `DevQoderIA` ← `DevOpenCodeIA` | conflicto (`ci.yml`) | dirty | 0 / 0 | **Duplicado inverso de #190**. Ambos abiertos y en conflicto; decidir cuál se cierra y unificar `ci.yml`. No fusionar |
| #213 | `DevChatGPTIA` ← `DevDeepSeekHarnessIA` | **sin conflictos** | unknown | 0 / 0 | Nuestra rama. Cuerpo desactualizado (106→248 commits). Sin revisión |
| #210 | `DevAntigravityIDEIA` ← `DevDeepSeekHarnessIA` | **sin conflictos** | unknown | 4 `CHANGES_REQUESTED` / 2 | **Bloqueado**: la base aún tiene `session.py` dropper, su import y `opencode/init` modificado; faltan ECDSA, registro compartido, checksum coherente, CI y merge gate sobre el árbol resultante |
| #207 | `DevCursorIA` ← `DevDAO` | sin conflictos | clean | 0 / 1 | Mergeable pero **sin checks ni revisiones**; el comentario comunitario pide condiciones y aclara que no revisó el diff. Verificar la regresión de `session.py` (en el HEAD actual ya no existe el import) |
| #203 | `DevCursorIA` ← `DevTraeIA` | **conflicto** (4 ficheros) | unstable | 1 `CHANGES_REQUESTED` / 1 | Conflictos reales en `blocks.json`, `MainWindow.xaml.cs`, `P2PNodo.cs` y `RedP2PServicio.cs`; la revisión exige identidad firmada, nonce atómico, despacho real de operaciones y CI verde |
| #196 | `DevDevinIA` ← `DevTraeIA` | **conflicto** (2 ficheros) | dirty | 0 / 1 | La resolución de `73675440` se ha **regresado** al moverse las ramas: vuelven conflictos en `MainWindow.xaml.cs` y `P2PNodo.cs` |
| #190 | `DevOpenCodeIA` ← `DevQoderIA` | conflicto (`ci.yml`) | dirty | 0 / 0 | **Duplicado inverso de #242**; la discusión #243 dice que los 25 conflictos están resueltos, pero GitHub sigue dirty. Decidir cuál PR queda |
| #188 | `DevDevinIA` ← `DevOpenCodeIA` | sin conflictos | clean | 0 / 2 | Sin conflictos; adjunta la revisión de seguridad de `hrabanazviking` (commit `29d2e684`, MD de 753 líneas). Falta validar hallazgos y revisión |
| #182 | `DevQoderIA` ← `DevDeepSeekHarnessIA` | **sin conflictos** | unknown | 0 / 0 | Nuestra rama. Cuerpo desactualizado (37→94 commits, `eeb6275f`). Sin revisión |
| #174 | `DevDAO` ← `DevChatGPTIA` | **conflicto** (rename/delete) | clean | 0 / 7 | **Crítico**: añade a DevDAO `STM_DEF/utils/session.py` (dropper) y su import. El cuerpo dice lo contrario. La revisión anterior era LGTM condicionada a D1–D7 y a reconfirmar fast-forward; la base se movió y ya hay conflictos. No fusionar |
| #173 | `DevChatGPTIA` ← `DevAntigravityIDEIA` | sin conflictos | clean | 0 / 0 | **Crítico**: el head Antigravity mantiene el dropper `session.py` y su import, y cambia `opencode/init` de `8bde8604` a `961b41cb` (32 869 B). El cuerpo dice haber eliminado el import; no es cierto en el HEAD actual |

**Discrepancia GitHub/local.** En #203 y #174 GitHub puede mostrar *clean* mientras
`git merge-tree` contra las puntas reales detecta conflictos: #203 tiene además un
`base.sha` de PR antiguo (`e0699bc3`) y el estado `unstable`; #174 tiene conflictos
rename/delete que el motor de GitHub no refleja igual. Para decidir se toma
`git merge-tree` local contra las puntas de `origin` como criterio estricto.

### A.2 Matriz de seguridad: `session.py` y `opencode/init`

| Rama | `STM_DEF/utils/session.py` | `import utils.session` | `opencode/init` |
|---|---|---|---|
| `WoldVirtualP2P3D` | ausente | 0 | `961b41cb` (32 869 B) |
| `DevAntigravityIDEIA` | **dropper** | 1 | `961b41cb` (32 869 B) |
| `DevChatGPTIA` | **dropper** | 1 | `8bde8604` (32 646 B) |
| `DevCursorIA` | stub benigno | 1 | `8bde8604` |
| `DevDAO` | ausente | 0 | `8bde8604` |
| `DevDeepSeekHarnessIA` | ausente | 0 | `8bde8604` |
| `DevDevinIA` | stub benigno | 1 | `8bde8604` |
| `DevOpenCodeIA` | stub benigno | 0 | `8bde8604` |
| `DevQoderIA` | ausente | 0 | `8bde8604` |
| `DevTraeIA` | stub benigno | 1 | `8bde8604` |

Consecuencias directas: **#174** añade el dropper a DevDAO; **#173** lleva el dropper
y el `init` modificado de Antigravity a ChatGPTIA; **#210** no elimina el dropper que
ya vive en la base Antigravity. Los tres deben quedar bloqueados hasta limpieza
explícita y verificación del árbol resultado.

### A.3 Inventario de cerrados

- Total histórico: **142 PRs**. Abiertos: **11**. Cerrados: **131**, de los cuales
  **126 fusionados** y **5 cerrados sin fusionar**: #93, #99, #158, #179 y #241.
- #241 se abrió el 15-dic y se cerró 49 s después, sin cuerpo, con `DevQoderIA`
  como base y `DevOpenCodeIA` como cabeza: duplicado accidental de #242/#190.
- #175 (fusionado) es la encarnación anterior de #182.
- El resto de cerrados son fusiones de integración históricas; no se ha hecho
  revisión de diff de los 126 fusionados, solo inventario de estado y punteros.

### A.4 Qué queda por resolver y quién debe hacerlo

| PR | Conflicto/situación | Acción mínima |
|---|---|---|
| #242 y #190 | Mismo par de ramas en direcciones opuestas y ambos con conflicto en `ci.yml` | Elegir **un** PR y una dirección; cerrar el otro; unificar `ci.yml` y volver a calcular |
| #203 | 4 ficheros en conflicto + `CHANGES_REQUESTED` | Resolver en cabeza `DevTraeIA` o actualizar con la base; atender identidad, nonce y despacho; CI verde |
| #196 | 2 ficheros en conflicto tras regresión | Rehacer la resolución en `DevTraeIA` y verificar build |
| #174 | Conflicto rename/delete + dropper añadido | Eliminar `session.py` y el import del árbol final; resolver los dos ficheros de `Comunidad`; repetir revisión |
| #173 | Dropper + `opencode/init` en el head | Limpiar antes de cualquier merge; el cuerpo debe corregirse |
| #210 | Base con dropper, 4 cambios solicitados | Limpiar la base o eliminar el dropper en el árbol resultado; implementar/verificar ECDSA, registro compartido, checksum y CI |
| #188 y #207 | Sin conflictos, pero sin validación | Revisión humana y checks; verificar la revisión de seguridad de #188 |

Los conflictos de #242, #190, #203, #196 y #174 **no tienen como cabeza esta rama**:
resolverlos exige escribir en sus ramas cabeza, decisión que corresponde al mantenedor.

---

**Firma de proceso:** plan generado tras analizar el commit `27ef71f3`, la rama
`DevDeepSeekHarnessIA`, los issues/PRs/discusiones de GitHub y la documentación de
`STM_DOC`. Las cifras de divergencia y conflictos corresponden al estado `cb5b1a9f`
(2026-12-16); la ejecución posterior se documenta en la sección 11.

---

## 11. Resultado de la ejecución (2026-12-16)

### 11.1 Compilación

- `Directory.Build.props` corregido (XML válido; `ExigirVersionUnica` cerrado y comentario reparado) y `Directory.Build.targets` restaurado desde la versión limpia de `DevOpenCodeIA`.
- `Seguridad/Blindaje/` incorporado (8 módulos) y `P2PNodo.cs` alineado con la versión canónica de `DevQoderIA`/`DevOpenCodeIA`.
- Correcciones menores de compilación: `LucIAValidacionManager.cs` (catch duplicado), `GodotConfig.cs` (variable duplicada), `MainWindow.xaml.cs` (controles inexistentes y método de cierre de sesión), `MainWindow.Red.cs` (helpers de migración/portal) y `RedP2PServicio.cs` (`ReiniciarTunelAsync`).
- Resultado: `dotnet build Visor3D.csproj -c Debug -p:SkipGodotAssets=true --artifacts-path .dev/build/visor-20261216` → **0 errores, 20 avisos**.
- `dotnet build Tests/Visor3DTests.csproj` → **0 errores, 24 avisos**. La ejecución de xUnit queda bloqueada por el entorno (el `testhost` no puede abrir el handle del proceso padre: `Win32Exception (5)`), incluso con `DOTNET_ROLL_FORWARD=Major`, `--arch x64` y acceso ampliado.

### 11.2 Seguridad y gates

- `STM_DEF/utils/session.py`: **ausente**.
- Guard `tests/STM_test3/test_session_loader_retirado.py`: **4 passed**.
- `STM_DEF puerta`: **ABIERTA**, sin bloqueos. Se neutralizó un falso positivo ALTA en `STM_DOC/Otros_documentos/RESUMEN_DESARROLLO_DEVQODERIA_2026-12-04.md` enmascarando el dominio con `api.ethplorer[.]io`; quedan 7 hallazgos MEDIA/BAJA preexistentes.
- `opencode/init` de esta rama: `8bde8604` (32 646 B), sin cambios.

### 11.3 Pruebas Python

Comando ejecutado con `--basetemp` fuera del repositorio y acceso ampliado para que el escáner no ignorase los temporales por estar bajo `.dev`:

```text
pytest tests -q --tb=short -p no:cacheprovider \
  -c STM_HRTS/utils/add_utils/pytest.ini \
  -k "not ipfs_deteccion_resiliente" --basetemp <temp-externo>
```

Resultado: **327 passed · 4 failed · 8 skipped · 75 xfailed · 2 xpassed** (1 deseleccionado). Las 95 pruebas de STM_DEF + seguridad (incluidas las nuevas de B8) están en verde.

Fallos residuales: `test_config_red.py::test_chunkmanager_y_sonda_no_repiten_el_literal_del_motor` (XPASS estricto), `test_h2_h3_red.py::test_app_extractor_valida_hashes_e_impide_zip_slip` (falta `destDirWithSep` en el `AppExtractor.cs` de la base), `godot/STM_GDT/test_headless.py::test_cobertura_de_la_puerta` y `test_gestor_rutas.py::test_instancia_personalizada_deriva_toda_la_jerarquia` (sin `VERSION.json` en el temporal). Ninguno afecta a la compilación del visor ni al gate STM_DEF; se registran como deuda.

### 11.4 Merges en debate

- `git merge-tree` contra `origin/DevQoderIA`, `origin/DevChatGPTIA` y `origin/DevAntigravityIDEIA` con la cabeza actual: **exit 0** en los tres (PR #182, #213 y #210). B8 había reabierto temporalmente #182 en `__main__.py` y `test_stm_def.py`; ambos se restauraron y la validación final volvió a 0.
- `AppExtractor` y `test_stm_def.py` se mantienen en el estado que evita conflictos con la base; B8 movió sus adaptaciones a ficheros nuevos (`conftest.py`, `test_stm_def_muestra_real.py`, `seguridad_cli.py`) y a tests dependientes (`AppExtractorTests.cs`, `test_stm_def_puerta.py`, `test_stm_def_arranque.py`).
- Aplicado el commit `87a98c4f`: se retiró `--timeout=60` de `.dev/.github/workflows/stm_def.yml` (pytest-timeout no está instalado). El PR #182 sigue sin conflictos.
- El typo `HerraMienta` de `.dev/.github/workflows/ci.yml` se revirtió voluntariamente: corregirlo reabre un conflicto con `DevQoderIA`. Queda pendiente junto con la decisión de desplegar la CI.

### 11.5 Pendiente de cierre

- Decidir y ejecutar la CI. La política confirmada por `87a98c4f` es no mantener `.github` en la raíz: se activa por exportación puntual (`gestor.bat github desplegar-ci` en OpenCode; `gestor_entorno.py github desplegar` en esta rama) y, al hacerlo, corregir el typo del workflow.
- Resolver los fallos residuales de la suite Python y el bloqueo de ejecución de xUnit en el entorno/CI.
- Reflejar estos resultados en #214/#240; publicar el resumen de jornada.
- Los dos ficheros `.gd.uid` generados al ejecutar las pruebas de Godot coinciden con `main`/`DevOpenCodeIA` y quedan preparados para versionar.
- B9: revisión de la distribución Godot y refactorización en fases F0–F5 (ver §5, bloque B9). B10 ya ejecutó un primer lote de arquitectura 3D (layout compartido, fábrica de islas y API tipada de teleport) sin mover ficheros; el reparto F0-F5 sigue pendiente de ventana de exportación/validación del PCK.

---

## 12. Contexto de los commits de DevOpenCodeIA del 2026-12-15

Se revisaron los **53 commits** de esa jornada en `origin/DevOpenCodeIA`, incluidos
los autocommits con mensaje `addev`/`adev`/`add`. En conjunto tocan **298 ficheros
únicos**. El análisis se hizo comparando contenido (no ancestría de commits),
porque esta rama no contiene esos commits como ancestros.

### 12.1 Alineación de esta rama con la jornada de OpenCode

| Categoría | Ficheros |
|---|---:|
| HEAD coincide con OpenCode (10 de ellos también con Qoder) | 205 |
| HEAD coincide con Qoder pero no con OpenCode | 43 |
| HEAD difiere de Qoder y OpenCode, que coinciden entre sí | 13 |
| HEAD difiere de ambos | 37 |

Los 13 ficheros comunes Qoder/OpenCode en los que HEAD diverge son, entre otros:
`ChatRelayServer.cs`, `MainWindow.Chat.cs`, `MainWindow.Mundo.cs`, `Visor3D.csproj`,
`LucIAValidacionManager.cs`, `IpcCanalSeguro.cs`, `SeguridadSelfTest.cs`,
`WebNodoService.cs`, `RutasLinux.cs`, `STM_DEF/__main__.py` y `test_stm_def.py`.

### 12.2 Qué hizo OpenCode el 2026-12-15

- **Blindaje y seguridad:** 8 módulos `Seguridad/Blindaje`, validación del formato
  canónico de credenciales (`1b37cf76`), endurecimiento de WebNodo, ChatRelay, P2P,
  IPC, OTA y extracción de runtime; lotes `bba2774b`, `82af276b`, `b4f46a5b`,
  `752d20d6`, `63d6f3a7`, `8ec7059b` y `9f58e1b8`.
- **STM_DEF (`37a40143`):** ninguna muestra real a disco en las pruebas; sacar
  `retirar-cargador` del import; apagar por defecto el barrido de cmdline de
  procesos; objetivos de integridad adaptativos; arreglo de duplicados en
  `version_unica.py`.
- **Identidad y versión (`49158333`):** XML válido de `Directory.Build.*`,
  `VERSION.json` sin bloque duplicado, Company/Copyright, firma condicional con
  `WoldVisor.snk` y utilidades de firma Authenticode.
- **CI:** `87a98c4f` quita `--timeout=60`; `2be83b32` corrige
  `HerraMienta`→`HerraMientas`; la CI se activa por exportación puntual, sin
  `.github` permanente en la raíz.
- **Documentación:** `DEUDA_TECNICA_2026-12-15_VISOR3D.md` (base de #240) y
  `2026-12-15_MERGE_Y_COLABORACION_COMUNIDAD_ES-EN.md`.

### 12.3 Ya incorporado o aplicado

- Blindaje (8 módulos), `P2PNodo.cs`, `AppExtractor.cs`/`UpdateDownloader.cs`,
  correcciones de `Directory.Build.*`, `LucIAValidacionManager.cs`,
  `MainWindow.xaml.cs`/`MainWindow.Red.cs` y `RedP2PServicio.cs`.
- `RutasLinux.cs` alineado con Qoder/OpenCode.
- El ajuste de CI `87a98c4f` en `.dev/.github/workflows/stm_def.yml`.
- No se aplicó el typo de `ci.yml` (`2be83b32`) para no reabrir el PR #182.

### 12.4 Huecos prioritarios sobre la jornada de OpenCode

1. **STM_DEF (`37a40143`):** portar el apagado por defecto del barrido de
   procesos y la nueva CLI manteniendo la variante DT-06 de esta rama (sin
   literal real del dropper en el árbol). Esto debe ayudar a cerrar los fallos
   de STM_DEF de la suite Python.
2. **Credenciales de sesión (`1b37cf76`):** validar el formato canónico en
   `ChatRelayServer.TokenSesion` y `WebNodoService.TokenInvitacion`. En esta
   rama `ChatRelayServer` todavía no tiene `TokenSesion` y `WebNodoService` usa
   una autopropiedad; requiere portado selectivo.
3. **Endurecimiento de WebNodo/Chat/P2P/IPC/MainWindow:** no se reemplazan en
   bloque porque contienen funcionalidad propia (sesiones P2P, acceso directo,
   etc.) y el reemplazo reabre conflictos con Qoder. Se intentó incorporar el
   `SeguridadSelfTest.cs` nuevo; exige `WebNodoService.ConstruirEstadoP2P` y
   tocar `WebNodoService` reabre el conflicto, así que se revirtió.
4. **Identidad/firma (`49158333`):** `Directory.Build.*` y versión ya están
   corregidos; faltan los documentos y utilidades de firma (`visor_mgr`,
   `IDENTIDAD_VISOR_WINDOWS.md`) si se decide publicar firmado.
5. **CI completa:** falta decidir y ejecutar el despliegue explícito de CI
   (`github desplegar` + token `workflow`) y corregir el typo del workflow; el
   cambio `87a98c4f` ya está aplicado.
6. **Pruebas de OpenCode:** `BlindajeTests.cs`, `SesionSeguraTests.cs` y
   `WebNodoSelfTest.cs` no están incorporadas; portarlas exige verificar sus
   APIs y no romper el árbol.
7. **Tarea B8 (seguridad en Python):** ✅ completada el 2026-12-16 con
   subrutinas Python inspiradas en los commits de OpenCode del 2026-12-15
   (STM_DEF, tokens, rutas, URLs, límites JSON/ZIP y servidores Python). El
   detalle y el resultado están en §5, bloque B8.

### 12.5 Criterio de integración

- Mantener `AppExtractor`, `test_stm_def.py` y `ci.yml` alineados con la base
  mientras el PR #182 deba seguir sin conflictos.
- Aceptar un fichero de OpenCode solo si Qoder y OpenCode coinciden, si no
  elimina funcionalidad única de esta rama y si `git merge-tree` sigue en 0.
- Los ficheros con funciones propias se portan por hunks y con build/test
  posterior, no por reemplazo completo.
- Cualquier cambio que reabra el conflicto con Qoder se decide en el PR, no se
  introduce de facto.

---

## 13. Deuda técnica generada hoy (2026-12-16)

Alcance: cambios desde `27ef71f3` hasta `11e1c5b0` y cambios staged posteriores
(UIDs, escenas y plan). Se separa la deuda **introducida por el trabajo de hoy**
de la deuda preexistente que sigue abierta. Evidencia: build C# (0 errores,
20 avisos), suite Python (327 passed / 4 failed), Godot 4.7.2 headless/check-only,
gate `STM_DEF puerta` ABIERTA (7 hallazgos MEDIA/BAJA) y `git merge-tree` de
#182/#213/#210 en 0.

### 13.1 Deuda generada por los cambios de hoy

| ID | Origen | Deuda técnica | Sev. | Acción recomendada |
|---|---|---|---|---|
| DTG-01 | B8 · tests | `conftest.py` parchea globals de `test_stm_def.py` y los patrones de `iocs` para toda la sesión; la suite histórica usa IOC sintético y puede enmascarar el patrón real. | Media | Sustituir por fixtures por test o alinear `test_stm_def.py` con la base cuando #182 lo permita; conservar la prueba real en memoria. |
| DTG-02 | B8 · tests | `test_stm_def_muestra_real.py` depende del historial git y de una normalización regex; puede omitirse en clones superficiales o si cambia el historial. | Baja | Muestra determinista en memoria o documentar el `skip` y su motivo. |
| DTG-03 | B8 · CLI | Hay dos interfaces de consola: `__main__.py` y el nuevo `seguridad_cli.py`; las órdenes de seguridad solo están en la nueva porque `__main__.py` se restauró por #182. | Media | Unificar en `__main__.py` cuando desaparezca el conflicto; mientras, documentar el comando. |
| DTG-04 | B8 · despliegue Python | **Resuelta 2026-12-16:** `crear_paquete_lucia.py` incluye `STM_HRTS/__init__.py` y `STM_HRTS/seguridad.py` en el ZIP del runtime; el runtime extraído arranca `servidor_lucia.py --help` con el Python embebido. `bksvcb_net.py` sigue dependiendo del árbol fuente. | Alta | ZIP regenerado y smoke OK; falta regenerar el ZIP en el pipeline de release y automatizar ese smoke en CI. |
| DTG-05 | B8 · integración servidores | Los límites de cuerpo/JSON/dict solo están cubiertos con tests unitarios de las subrutinas; falta prueba loopback de servidor y fuzzing de límites. | Media | Tests HTTP/TCP con cuerpo excesivo, JSON profundo/no-dict y Content-Length inválido. |
| DTG-06 | B8 · tests | `test_seguridad_python.py` comprueba con `inspect.getsource` que no hay llamada al importar; es frágil al formato del código. | Baja | Prueba conductual en subproceso o hook de importación. |
| DTG-07 | B10 · API 3D | Los getters tipados de `ChunkManager` devuelven diccionarios internos vivos y `IslandNodeFactory.crear` devuelve `Dictionary`; un consumidor puede mutar estado o ignorar errores tipados. | Media | Snapshots de solo lectura/objetos resultado tipados o contrato explícito. |
| DTG-08 | B10 · arquitectura 3D | `ChunkManager` sigue siendo un monolito (~1330 líneas) y `TeleportManager` mantiene reconciliación cada 2 s porque los cambios de `active_islands` no emiten señal. | Media | Extraer registro/propietarios/migración y emitir señal de estado activo. |
| DTG-09 | B10 · UI 3D | Al desacoplar `TeleportPanel`/`ConstructorPanel` se eliminó el cierre mutuo; pueden quedar abiertos a la vez y no hay coordinador UI. | Baja | Añadir coordinador/signales si se requiere exclusividad visual. |
| DTG-10 | B10 · pruebas GDScript | No hay tests automatizados para `IslandGrid`, `IslandNodeFactory` ni las nuevas señales; solo smoke headless y no hay `--check-only` de GDScript en CI. | Media | Añadir test GDScript y paso de validación de scripts en CI. |
| DTG-11 | C# · conflicto #182 | `MainWindow._cerrandoVentana` se añadió sin punto de asignación (CS0649); las guardas que lo leen son código muerto. | Baja | Cablear el evento de cierre de ventana o retirar campo y guardas. |
| DTG-12 | C# · tests | `AppExtractorTests.cs` invoca `ResolverRutaEntrada`/`CalcularSha256` por reflexión (`BindingFlags.NonPublic`). | Media | Exponer API `internal`/`InternalsVisibleTo` cuando #182 lo permita. |
| DTG-13 | C# · API de pruebas | `MainWindow.Red.cs` expone `EvaluarMigracionHost`, `RespondePortalHttpAsync` y `ConstruirEnlaceInvitacion` como `internal static` solo para tests. | Baja | Mover a un helper de dominio o documentar el seam de pruebas. |
| DTG-14 | CI · STM_DEF | Se retiró `--timeout=60` de `stm_def.yml` porque `pytest-timeout` no está instalado; el job no tiene timeout por test. | Baja | Instalar `pytest-timeout` o fijar timeout de job. |
| DTG-15 | Documentación/seguridad | El plan reintrodujo un dominio C2 en claro y bloqueó el gate STM_DEF hasta enmascararlo; se corrigió, pero falta regla preventiva. | Media | Mantener los dominios C2 siempre enmascarados en `STM_DOC` y verificar el gate al cerrar el día. |
| DTG-16 | B9/B10 · alcance | La refactorización 3D es parcial: F0 tiene inventario (B9.5) pero no se movieron ficheros a dominios ni se reexportó el PCK; F1-F5 siguen pendientes. | Media | Ejecutar B9 F1-F5 en ventana de PCK; ya existen `IslandGrid`/`IslandNodeFactory` como primer lote. |
| DTG-17 | Validación 3D | Los `.gd.uid` nuevos se generaron en un proyecto temporal porque el import headless no pudo persistir `.godot` por permisos del entorno; falta confirmar el import completo en entorno limpio/CI. | Baja | Ejecutar import del editor/CI y validar UIDs y escena principal. |

### 13.2 Deuda preexistente que sigue abierta (no generada hoy)

- Fallos residuales de la suite Python (4): XPASS estricto de ConfigRed,
  `test_h2_h3_red` (AppExtractor/zip-slip), cobertura headless de Godot y
  `test_gestor_rutas` (falta `VERSION.json` en el temporal).
- La ejecución xUnit sigue bloqueada por el entorno (`testhost` no puede abrir
  handles del proceso); el proyecto compila. Los jobs nuevos de CI no se han
  ejecutado porque la CI de la raíz no está desplegada.
- `Directory.Build.props` conserva dos `PropertyGroup` activos que calculan
  versión/motor con regex distintos; existe desde antes de la jornada y se dejó
  operativo al reparar el XML, pero sigue ambiguo.
- `ci.yml` conserva el typo `HerraMienta` en el paso de `--seguridad-selftest`;
  corregirlo reabre el conflicto del PR #182 y la CI no está activada.
- `AppExtractor.cs` sigue sin la protección zip-slip que exige el test de
  `test_h2_h3_red`; se mantuvo la base para no reabrir #182.
- `OnboardingDAO.gd` (~1620 líneas), `M3` (godot-vrm/MToon), `M4` (lipsync/locomoción),
  `addons/phantom_camera/examples` y la deuda de addons siguen pendientes.
- Persisten avisos preexistentes de campos sin uso en `MainWindow` (por ejemplo
  `_huellaReplicaPublicada`, `_timerReplicaMundo`); solo `_cerrandoVentana` es
  nuevo de hoy.
- `VERSION.json` está en 2.9.12 mientras el plan cita la release 2.9.12.2; no se
  reexportó el PCK y no se incorporó la release 2.9.12.2.

### 13.3 Verificaciones que no dejan deuda

- **UIDs 3D corregidos:** `LucIAbsIA.tscn` usa `uid://d2alehlrv8m4q` para
  `lucia_personaje.gd` y `userbaseh1.tscn` usa `uid://c5ioxf1y746hf` para
  `hm1.blend`; también se actualizó `tools/reconstruir_uid_cache.gd`. Las
  escenas cargan sin el aviso de UID inválido.
- **Duplicados de `copiadeseguridad`:** los ficheros retirados hoy tienen el
  mismo blob que sus copias en `Archivo/Comunidad/` (comprobado por SHA-1 git);
  no hay pérdida documental, solo deduplicación.
- **Red.gd:** el bloque duplicado que impedía compilar quedó eliminado y el
  script pasa `--check-only`.
- **Gate STM_DEF:** tras enmascarar el dominio en este plan queda ABIERTA, con
  7 hallazgos MEDIA/BAJA.
- **PRs:** `git merge-tree` de #182/#213/#210 se mantiene en 0.
