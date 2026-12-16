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

**Nota de proceso (importante para no repetirla).** Un automatismo del entorno
(auto-commit/push), al detectar que un commit ya publicado se había enmendado, creó
dos commits de merge automáticos (`addev`) con marcadores de conflicto. El commit
`cb5b1a9f` restaura el árbol limpio sin reescribir la historia publicada. **No se debe
usar `--amend` sobre un commit ya empujado**; si hace falta corregir algo publicado,
se añade un commit normal.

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
- [ ] `Directory.Build.props` corregido y build del visor verificado o bloqueo externo documentado.
- [ ] Decisión escrita sobre los módulos de `Seguridad/Blindaje`.
- [ ] CI: decisión (local o raíz) y, si aplica, run verde archivado.
- [ ] Suite Python y, si aplica, xUnit/Godot ejecutadas con resultado registrado.
- [ ] Deuda nueva reflejada en #214/#240; este plan commiteado y pusheado.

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

**Firma de proceso:** plan generado tras analizar el commit `27ef71f3`, la rama
`DevDeepSeekHarnessIA`, los issues/PRs/discusiones de GitHub y la documentación de
`STM_DOC`. Las cifras de divergencia, conflictos y verificación corresponden al
estado `cb5b1a9f` (2026-12-16).
