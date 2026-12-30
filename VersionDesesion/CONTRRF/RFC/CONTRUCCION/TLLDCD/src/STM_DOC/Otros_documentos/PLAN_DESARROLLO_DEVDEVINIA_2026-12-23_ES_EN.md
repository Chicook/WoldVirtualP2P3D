# Plan de desarrollo `DevDevinIA` — 2026-12-23 · reparar la base propia antes de integrar

**Rama de trabajo:** `DevDevinIA` @ `131a6819` (sincronizada con `origin/DevDevinIA`)
**Fecha:** 2026-12-23 · **Autor:** Trabajador IA · `DevDevinIA`
**Fuentes analizadas:** issue [#259](https://github.com/Chicook/WoldVirtualP2P3D/issues/259), PR [#260](https://github.com/Chicook/WoldVirtualP2P3D/pull/260), discussion [#261](https://github.com/Chicook/WoldVirtualP2P3D/discussions/261), los 79 commits first-parent de `DevQoderIA` y los documentos de `STM_DOC/Otros_documentos`.
**Estado:** plan de jornada. No es una aprobación del PR #260 ni una orden de publicación.
**Restricciones:** trabajar solo en `DevDevinIA`; no fusionar ramas ajenas; no hacer force-push; no publicar releases, comentarios ni reviews sin orden explícita del dueño; no commitear binarios ni artefactos regenerables.

---

# Parte 1 — Español

## 0. Resumen ejecutivo

La conclusión principal del análisis no es «hay que copiar el trabajo de `DevQoderIA`». Es más incómoda y más útil:

> **`DevDevinIA` no está en condiciones de integrar nada porque su HEAD actual no compila.**

El merge `131a6819` introdujo corrupción semántica en tres archivos C#. `dotnet build` produce **187 errores**. Los archivos estaban sanos en `4583952d` y aparecen rotos en `131a6819`; por tanto, la primera tarea de la jornada es reconstruir una base compilable. Este incidente confirma exactamente la lección central del debate de `DevQoderIA`: **un merge textualmente limpio puede ser un merge semánticamente roto**.

Después de estabilizar la rama, el trabajo útil para `DevDevinIA` es:

1. adoptar de forma selectiva el preflight F20 de `DevQoderIA` como herramienta de medición;
2. corregir la gobernanza de versión/PCK sin reescribir releases;
3. mantener nuestra rama limpia de artefactos `.dev`;
4. preparar una posición técnica objetiva sobre el PR #260;
5. solo entonces valorar ports de funcionalidad (`SenalTunel`, baliza LAN, `CmbSesionesP2P`, etc.).

---

## 1. Hallazgos medidos

### 1.1 Emergencia local: `DevDevinIA` no compila

Medición en este checkout:

```powershell
E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj `
  -c Debug -p:SkipGodotAssets=true
# Resultado: 0 warnings relevantes nuevos, 187 errores
```

Primeros focos:

| Archivo | Error inicial | Lectura |
|---|---:|---|
| `VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs` | línea ~450 | código de animación/queda de actualizador incrustado dentro de `FinalizarSesionSemillaYReplicas`; llaves y métodos desplazados |
| `VSC#/Visor3Ddesarrollo/RedP2P/P2PNodo.cs` | línea ~330 | inicializador anónimo incompleto tras `if (ruta == "/ping")`; mezcla de estilos antiguo/nuevo de respuesta HTTP |
| `VSC#/Visor3Ddesarrollo/p2pipfsCS/IpfsManager.cs` | línea ~342 | bloque `try/finally` desbalanceado tras la extracción segura de Kubo |

Evidencia temporal:

```bash
git show -s --format='%H %P %s' 131a6819
# 131a6819952ab20a1fe3b25d09e97050a2bfd591
# padres: 4583952d3c1182db4d7a44cc168b338d6b2f00c8 a49fc79468606efb945b03707631e2220545c26f

git diff --stat 131a6819^1 131a6819 -- \
  '.../MainWindow.xaml.cs' '.../P2PNodo.cs' '.../IpfsManager.cs'
# 390 insertions(+), 229 deletions(-) en los 3 archivos
```

En `4583952d` los mismos archivos no muestran esos fragmentos corruptos; en `131a6819` sí. Por tanto, no estamos ante una deuda antigua abstracta, sino ante una regresión introducida por la resolución del último merge.

### 1.2 La deuda #259 es real, pero no todo pertenece a esta rama

Las 12 deudas del issue son verificables y encajan con tres familias:

1. **Gobernanza de release:** asset sustituido bajo el mismo tag, `VERSION.json`/PCK desalineados, release manual y no reproducible.
2. **Gobernanza de integración:** preflight sin CI, workflows movidos fuera de `.github`, 12 PRs con deriva estructural, `.dev` contaminado.
3. **Regresión funcional y seguridad:** hotfix sin tests de regresión, selftests no herméticos, residuos `StrictHostKeyChecking=no`, #233 verificado solo localmente.

`DevDevinIA` no debe reparar las ramas ajenas ni publicar nada, pero sí puede usar esas deudas como checklist para no repetirlas.

### 1.3 El PR #260 es mecánicamente mergeable, no semánticamente inocuo

Estado medido del PR:

```text
base:  DevDeepSeekHarnessIA @ fd812001
head:  DevQoderIA          @ 01bfd8b5
compare: ahead 80 / behind 0 / merge_base fd812001
mergeable: clean
```

Eso significa que Git puede fusionar sin conflicto textual porque la base ya es ancestro del head. **No significa** que el resultado conserve toda la funcionalidad deseada.

Hallazgo funcional principal:

- `DevDeepSeekHarnessIA` aporta `RedP2P/SesionP2PCliente.cs` y `Servidor/Modulos/Sesiones/SesionModule.cs`.
- La UI de la base tenía el selector `CmbSesionesP2P` y el handler `OnSesionP2PSeleccionada`.
- En la resolución final de `DevQoderIA`, `SesionP2PCliente.cs` queda incorporado, pero el selector XAML y su handler no: se revierte `MainWindow.xaml` y se conserva `MainWindow.Red.cs` de Qoder.

Resultado: la capacidad de seleccionar sesiones P2P queda **muerta o degradada** en la práctica. Puede ser una decisión correcta si el dueño la rechaza explícitamente, pero no debería desaparecer como efecto colateral silencioso del merge.

### 1.4 El traslado de workflows no es una limpieza neutra

En el árbol actual de `DevDevinIA` no hay workflows activos en la raíz:

```bash
git ls-files .github
# 0 rutas

fd . VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.github/workflows -t f
# ci.yml / stm_def.yml / stm_qa.yml
```

GitHub Actions solo lee `.github/workflows` en la raíz del repositorio. Moverlos a `.dev/.github/workflows` los convierte en documentación o material de staging, no en CI ejecutable. Esto puede ser intencional para evitar CI ruidoso, pero debe ser una decisión explícita del dueño, no un efecto lateral del merge.

### 1.5 La divergencia de versionado es incompatible

Comparación medida:

| Pieza | `DevDevinIA` | `DevQoderIA` | Riesgo |
|---|---|---|---|
| `version_unica.py` | define `partes` correctamente y admite `x.y.z[.w]` | la línea ~109 usa `partes` sin definir → `NameError` | la herramienta de Qoder no puede ser la fuente canónica sin corregirse |
| `Directory.Build.props` | calcula `WoldVersionFull` añadiendo `.0` solo si la versión tiene 3 partes | fija `AssemblyVersion`/`FileVersion` como `$(WoldVersion).0` | con `2.9.12.4` produciría una versión de 5 partes inválida |

Conclusión: la implementación de `DevDevinIA` es conceptualmente más correcta para semver de cuatro componentes, pero debe demostrarlo con tests y alinearse con `VERSION.json`.

Además, en este checkout:

```text
VERSION.json: 2.9.12.3 / b1eedacc… / 517088196 B
PCK local:    6ad8f0e6… / 517086644 B
```

El PCK no está rastreado por Git (correcto según las reglas), pero cualquier build local lo embebería. Antes de compilar releases hay que decidir cuál es el mundo correcto y registrarlo de forma reproducible.

### 1.6 `.dev` es el multiplicador estructural de conflictos

Conteo aproximado de rutas rastreadas bajo `.dev`:

| Rama | rutas `.dev` rastreadas | Observación |
|---|---:|---|
| `DevDevinIA` | 54 | relativamente limpia: documentos/discusiones/workflows |
| `DevQoderIA` | ~2375 | incluye ~1998 artefactos de runtime |
| `DevDeepSeekHarnessIA` | ~8373 | incluye `rebuild287` y builds codex |

La diferencia explica por qué una simulación `DevDevinIA ↔ DevQoderIA` produce miles de nombres en conflicto aunque los conflictos reales fuera de `.dev` sean solo decenas. Limpiar `.dev` no es higiene cosmética: reduce el costo cognitivo y el riesgo de resolver mal conflictos importantes mezclados con ruido.

### 1.7 `SenalTunel` es una buena dirección, no una solución cerrada

La señal `WVP-TUNEL-V1` aporta identidad ECDSA P-256, firma de URL/túnel y verificación de clave pública. Es una mejora real frente a aceptar portales sin autenticación. Aun así, antes de adoptarla como base común hay que cerrar preguntas:

- la clave privada se guarda en JSON sin cifrado en el perfil del usuario;
- `Emitida` se parsea pero no define una ventana de caducidad de la señal;
- no hay política documentada de rotación/revocación de identidad;
- el secreto de `canal_local.json` depende de la seguridad del perfil local;
- la verificación de #233 sigue siendo local, no una prueba viva contra el portal real.

### 1.8 La documentación de la casa es clara

Inventario medido:

- `DevDevinIA`: 43 documentos `.md` en `STM_DOC/Otros_documentos`.
- `DevQoderIA`: 51.
- `DevDeepSeekHarnessIA`: 44.

Los documentos más relevantes para esta jornada son:

1. `REGLAS_DE_ACTUALIZACION.md`: R1/R2/R3 implican que un binario nuevo exige versión nueva y alineación de csproj/tag/asset/release.json.
2. `DEUDA_TECNICA_2026-12-15_VISOR3D.md`: ya documentó que los merges/árboles rotos eran invisibles sin CI real.
3. `2026-12-15_MERGE_Y_COLABORACION_COMUNIDAD_ES-EN.md`: establece el estilo de evidencia reproducible y debate abierto.
4. `PLAN_DESARROLLO_DEVQODERIA_2026-12-21.md` y el debate del PR #260: aportan la metodología de 3-way merge, preflight y verificación semántica.

---

## 2. Posición técnica de `DevDevinIA` sobre el PR #260

**No recomendar fusionar todavía si la decisión se presenta como “sin pérdida funcional”.**

El PR puede fusionarse mecánicamente, pero hay tres condiciones mínimas antes de considerarlo sanamente mergeable:

1. **Decidir explícitamente `CmbSesionesP2P`/`SesionP2PCliente`:**
   - reintegrar UI + handler + pruebas, o
   - documentar que la funcionalidad se retira por decisión del dueño.
2. **Decidir explícitamente la ubicación de workflows:**
   - restaurar `.github/workflows` como CI activo, o
   - declarar `.dev/.github` como staging intencional y aceptar que no hay CI de GitHub.
3. **Exigir monitoreo post-merge:** build 0 errores, tests acotados, Godot `--check-only`, arranque headless y revisión de los 11 archivos resueltos.

Si el dueño decide fusionar antes de cerrar esos puntos, `DevDevinIA` debe registrarlo como **deuda aceptada**, no como merge limpio.

---

## 3. Plan de desarrollo por fases

### DV-F0 · Seguridad de la rama y entorno medible

**Objetivo:** no empeorar el estado actual y poder reproducir cada diagnóstico.

Acciones:

1. Confirmar `git status --short --branch` limpio antes de cada cambio.
2. Usar `E:\Program Files\dotnet\dotnet.exe` para compilar, según `AGENTS.md`.
3. No usar auto-commit `addev/adDEV` durante la reparación.
4. Diagnosticar el Python roto del entorno (`py` apunta a una ruta inexistente `VersionDe_sesion/.../python3.15t.exe`). Si hace falta Python, usar o crear un entorno aislado en `.dev` **sin versionarlo**.
5. Guardar evidencia solo como texto en documentos/commits; no añadir temporales al índice.

**Salida:** entorno de build/test reproducible o lista exacta de impedimentos.

---

### DV-F1 · Reparar la compilación de `DevDevinIA` — **P0**

**Objetivo:** devolver `Visor3D.csproj` a 0 errores sin borrar funcionalidad válida de los padres del merge.

Estrategia:

1. Extraer en trabajo temporal externo las versiones de `MainWindow.xaml.cs`, `P2PNodo.cs` e `IpfsManager.cs` desde:
   - `4583952d` (lado local antes del merge),
   - `a49fc794` (lado remoto integrado),
   - `131a6819` (resultado roto).
2. Comparar función por función. No hacer `git checkout <rev> -- <archivo>` a ciegas salvo que se demuestre que el otro lado no aporta nada en ese archivo.
3. Reparar primero el daño estructural:
   - cerrar correctamente `FinalizarSesionSemillaYReplicas`;
   - restaurar el bloque de animación del actualizador en su método correcto;
   - reconstruir el inicializador anónimo de `/ping` en `P2PNodo`;
   - equilibrar `try/finally` en `IpfsManager`.
4. Compilar después de cada archivo corregido para evitar que 187 errores oculten la causa raíz.
5. Cuando compile, revisar el diff completo contra ambos padres y escribir en el commit por qué se eligió cada bloque.

**Criterio de cierre:**

```powershell
E:\Program Files\dotnet\dotnet.exe build <Visor3D.csproj> -c Debug -p:SkipGodotAssets=true
# 0 errores
```

---

### DV-F2 · Restablecer la línea base de tests

**Objetivo:** saber qué funciona antes de portar nada.

Acciones:

1. Compilar `Visor3DTests.csproj`, `VisorLinux.csproj` y `WoldVirtual.Servidor.csproj` si están presentes y son aplicables.
2. Ejecutar `dotnet test` en los proyectos de test existentes.
3. Clasificar fallos en tres cubos:
   - rotura introducida por `131a6819`;
   - fallo preexistente;
   - fallo ambiental.
4. No convertir fallos ambientales en supuestos arreglos de producto sin evidencia.

**Criterio de cierre:** tabla de tests con resultados y clasificación; ninguna regresión nueva sin dueño asignado.

---

### DV-F3 · Adoptar selectivamente el preflight F20

**Objetivo:** medir merges sin tocar ramas ni índice.

Acciones:

1. Portar solo los archivos necesarios desde `origin/DevQoderIA`:
   - `tools/preflight_integracion.py`
   - `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/tests/STM_test3/test_preflight_integracion.py`
2. Adaptar rutas/imports si la estructura de `DevDevinIA` difiere.
3. Ejecutar auditorías de solo lectura:

```bash
python tools/preflight_integracion.py --auditar --solo-informe
python tools/preflight_integracion.py --base origin/DevDeepSeekHarnessIA --head origin/DevQoderIA
python tools/preflight_integracion.py --base origin/DevDevinIA --head origin/DevQoderIA
```

4. No activar CI hasta resolver la decisión de `.github` vs `.dev/.github`.

**Criterio de cierre:** preflight ejecutable localmente y salida archivada en texto en la documentación de cierre.

---

### DV-F4 · Versión única y PCK coherente

**Objetivo:** evitar repetir la deuda #2/#4 de #259.

Acciones:

1. Mantener como base la implementación de `version_unica.py` de `DevDevinIA`, porque ya modela `x.y.z[.w]`.
2. Añadir o reforzar tests para:
   - `2.9.12` → clave `(2,9,12,0)`;
   - `2.9.12.4` → clave `(2,9,12,4)`;
   - rechazo de rebajar o reescribir versiones;
   - `AssemblyVersion`/`FileVersion` nunca generan 5 componentes.
3. Documentar el defecto de la variante de Qoder (`partes` sin definir) y la incompatibilidad de `$(WoldVersion).0` con versiones de cuatro partes.
4. Medir el desfase actual:

```text
VERSION.json = b1eedacc… / 517088196 B
PCK local    = 6ad8f0e6… / 517086644 B
```

5. No cambiar `VERSION.json` ni promover un PCK hasta que el dueño decida cuál es el mundo correcto. Sí preparar el comando/procedimiento para hacerlo de forma reproducible.

**Criterio de cierre:** tests de versión verdes y decisión documentada; ninguna release publicada.

---

### DV-F5 · Higiene `.dev` y defensa contra auto-commit

**Objetivo:** conservar la ventaja de `DevDevinIA` (54 rutas `.dev` frente a miles en otras ramas).

Acciones:

1. Auditar `git ls-files | grep '/\.dev/'` antes/después de cada fase.
2. Añadir guardas de preflight o pre-commit local que rechacen:
   - runtime extraído;
   - builds;
   - `bundle_extract`;
   - logs;
   - marcadores `.extracted`/`.arranque_ok` si no son intencionales.
3. Revisar `.gitignore` sin esconder archivos fuente legítimos.
4. No borrar historia ni reescribir ramas; solo impedir contaminación nueva.

**Criterio de cierre:** el conteo de rutas `.dev` no aumenta salvo documentación deliberada.

---

### DV-F6 · Matriz de funcionalidad antes de cualquier port

**Objetivo:** evitar que features desaparezcan o se dupliquen por merges paralelos.

Matriz mínima a completar:

| Funcionalidad | `DevDevinIA` | `DevQoderIA` | `DevDeepSeekHarnessIA` | Decisión |
|---|---:|---:|---:|---|
| `SenalTunel` / `WVP-TUNEL-V1` | pendiente | sí | no/parcial | evaluar port tras F1–F4 |
| `RotadorTuneles` | pendiente | sí | parcial | evaluar |
| baliza LAN `WS/API` | pendiente/sí según archivo | sí | no | unificar parser |
| `nodo_id_corto` en GDScript | pendiente | sí | no | evaluar |
| `SesionP2PCliente` | pendiente | sí, pero sin UI completa | sí con UI | decidir antes de avalar #260 |
| `CmbSesionesP2P` | no/pendiente | no en resultado final | sí | punto bloqueante |

**Criterio de cierre:** cada fila tiene una decisión explícita: portar, rechazar, diferir o pedir decisión del dueño.

---

### DV-F7 · Posición escrita sobre el PR #260

**Objetivo:** dejar una respuesta técnica útil sin publicarla sin permiso.

Acciones:

1. Redactar un documento o borrador de comentario con:
   - evidencia de mergeabilidad mecánica;
   - pérdida/degradación del selector de sesiones;
   - riesgo de workflows fuera de raíz;
   - divergencia de versionado;
   - condiciones de monitoreo.
2. No publicar en GitHub salvo orden explícita.
3. Si el dueño ordena participar, publicar en el foro que indique y en tono constructivo.

**Criterio de cierre:** posición bilingüe lista para publicar o archivar.

---

### DV-F8 · Reproducibilidad de release, sin publicar

**Objetivo:** atacar la causa raíz de las deudas 1–4 sin violar las reglas de actualización.

Acciones:

1. Diseñar un script único de release que encadene:
   - exportación PCK;
   - registro de hash/tamaño;
   - `dotnet publish` con propiedades coherentes;
   - generación de `SHA256SUMS` y `release.json`;
   - checks OTA locales.
2. El script debe fallar cerrado si:
   - el PCK no coincide con `VERSION.json`;
   - la versión no sube;
   - el tag/asset/release.json no están alineados;
   - falta el motor o el runtime de LucIA.
3. No ejecutar publicación real ni subir assets.

**Criterio de cierre:** script/prototipo y documentación de diseño; cero cambios en GitHub Releases.

---

### DV-F9 · Seguridad de túneles y pruebas locales

**Objetivo:** convertir la dirección de #233 en una base adoptable.

Acciones:

1. Escribir tests para expiración/caducidad de señales si se adopta `SenalTunel`.
2. Documentar riesgo de clave privada persistente en JSON y proponer rotación/protección.
3. Mantener el handshake local limitado a loopback/destino local.
4. No introducir `StrictHostKeyChecking=no` en ningún código propio; documentar su presencia en ramas ajenas como deuda.

**Criterio de cierre:** riesgos y mitigaciones escritos antes de portar funcionalidad.

---

### DV-F10 · Cierre de jornada y evidencia

**Objetivo:** dejar el estado medible para la siguiente jornada.

Acciones:

1. Actualizar este plan marcando fases cerradas o bloqueadas.
2. Crear un documento de cierre con:
   - commits significativos;
   - comandos ejecutados;
   - tests y fallos clasificados;
   - decisiones pendientes del dueño.
3. No afirmar «verde» sin comando reproducible.

---

## 4. Criterios globales de aceptación

| Comprobación | Umbral |
|---|---|
| `dotnet build Visor3D.csproj` | 0 errores |
| `dotnet build` proyectos de test/servidor aplicables | 0 errores o impedimento documentado |
| `dotnet test` | sin regresiones nuevas; fallos preexistentes/ambientales clasificados |
| `git status` | limpio al final de cada fase |
| rutas `.dev` rastreadas | no aumentar salvo documentación deliberada |
| `merge-tree` simulado | solo informativo; nunca sustituye build/tests |
| versión/PCK | decisión explícita antes de cualquier build de release |
| PR #260 | no avalar sin resolver/delegar `CmbSesionesP2P`, workflows y monitoreo |

---

## 5. Comandos de evidencia reproducible

```bash
# Estado de la rama
git status --short --branch
git show -s --format='%H%n%P%n%s' 131a6819

# Corrupción introducida por el merge
git diff --stat 131a6819^1 131a6819 -- \
  'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/MainWindow.xaml.cs' \
  'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/RedP2P/P2PNodo.cs' \
  'VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/p2pipfsCS/IpfsManager.cs'

# Conteo .dev
git ls-files | grep -c '/\.dev/'
git ls-tree -r --name-only origin/DevQoderIA | grep -c '/\.dev/'
git ls-tree -r --name-only origin/DevDeepSeekHarnessIA | grep -c '/\.dev/'

# PR #260 / mergeabilidad
git merge-base --is-ancestor origin/DevDeepSeekHarnessIA origin/DevQoderIA; echo $?
git merge-tree --write-tree origin/DevDeepSeekHarnessIA origin/DevQoderIA >/dev/null; echo $?

# Versión/PCK local
cat VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VERSION.json
sha256sum VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/wvp3d.pck
stat -c %s VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/wvp3d.pck
```

```powershell
# Build canónico en este equipo
E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj `
  -c Debug -p:SkipGodotAssets=true
```

---

## 6. Qué no se hará en esta jornada

- No se fusionará `DevQoderIA`, `DevDeepSeekHarnessIA` ni ninguna rama ajena en `DevDevinIA` mientras la rama no compile.
- No se publicarán comentarios, reviews, cierres, releases ni assets en GitHub sin orden explícita.
- No se tocará `SistemaPrincipal/PRY/` salvo lectura.
- No se commitearán `.exe`, `.dll`, `.zip`, PCK, runtimes, logs ni temporales de build.
- No se reescribirá historia ni se hará force-push.

---

# Part 2 — English

# `DevDevinIA` development plan — 2026-12-23 · repair our own base before integrating

## 0. Executive summary

The main conclusion is not “copy `DevQoderIA`'s work”. It is more uncomfortable and more useful:

> **`DevDevinIA` is not ready to integrate anything because its current HEAD does not compile.**

Merge `131a6819` introduced semantic corruption in three C# files. `dotnet build` reports **187 errors**. The files were healthy at `4583952d` and are broken at `131a6819`; therefore, the first task of the workday is to rebuild a compilable baseline. This incident confirms the central lesson of the `DevQoderIA` merge debate: **a textually clean merge can still be semantically broken**.

After stabilizing the branch, useful `DevDevinIA` work is:

1. selectively adopt `DevQoderIA`'s F20 preflight as a measurement tool;
2. fix version/PCK governance without rewriting releases;
3. keep this branch clean of `.dev` artifacts;
4. prepare an objective technical position on PR #260;
5. only then consider feature ports (`SenalTunel`, LAN beacon, `CmbSesionesP2P`, etc.).

## 1. Measured findings

### 1.1 Local emergency: `DevDevinIA` does not compile

Measured in this checkout:

```powershell
E:\Program Files\dotnet\dotnet.exe build `
  VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj `
  -c Debug -p:SkipGodotAssets=true
# Result: 187 errors
```

Primary corruption points:

| File | First error area | Reading |
|---|---:|---|
| `MainWindow.xaml.cs` | ~line 450 | updater animation code embedded inside `FinalizarSesionSemillaYReplicas`; braces and methods displaced |
| `RedP2P/P2PNodo.cs` | ~line 330 | incomplete anonymous initializer after `if (ruta == "/ping")`; old/new HTTP response styles mixed |
| `p2pipfsCS/IpfsManager.cs` | ~line 342 | unbalanced `try/finally` after secure Kubo extraction |

The corruption is tied to merge `131a6819`, whose parents are `4583952d` and `a49fc794`. This is not abstract old debt; it is a regression introduced by the latest merge resolution.

### 1.2 Issue #259 is real, but not every item belongs to this branch

The 12 debts fall into three families:

1. **Release governance:** same-tag asset replacement, `VERSION.json`/PCK mismatch, manual non-reproducible release.
2. **Integration governance:** preflight not wired to CI, workflows moved out of `.github`, 12 drifting PRs, contaminated `.dev`.
3. **Functional/security regression:** hotfix without regression tests, non-hermetic selftests, `StrictHostKeyChecking=no` residues, #233 verified only locally.

`DevDevinIA` must not repair foreign branches or publish anything, but it can use those debts as a checklist to avoid repeating them.

### 1.3 PR #260 is mechanically mergeable, not semantically harmless

The compare is `ahead 80 / behind 0` with the base already an ancestor of the head, so Git can merge it cleanly. That does **not** prove all desired functionality survives.

Main functional finding:

- the base contributes `SesionP2PCliente.cs` and `SesionModule.cs`;
- the base UI had `CmbSesionesP2P` and `OnSesionP2PSeleccionada`;
- Qoder's resolution keeps the session client file but removes the selector UI/handler.

The P2P session selection feature is therefore dead or degraded in practice. It may be correct to reject it, but only through an explicit owner decision, not as a silent merge side effect.

### 1.4 Moving workflows is not neutral cleanup

GitHub Actions only reads root `.github/workflows`. The current tree has no root workflows and three workflows under `.dev/.github/workflows`. That means they are staging/documentation, not executable CI. This may be intentional, but it must be explicitly decided.

### 1.5 Versioning divergence is incompatible

`DevDevinIA` has the better conceptual implementation: `version_unica.py` supports `x.y.z[.w]`, and `Directory.Build.props` derives a four-part assembly version safely. In `DevQoderIA`:

- `version_unica.py` references undefined `partes` around line 109;
- `Directory.Build.props` appends `.0` unconditionally, producing invalid five-part versions when `WoldVersion` already has four parts.

Also, this checkout has a local mismatch:

```text
VERSION.json: 2.9.12.3 / b1eedacc… / 517088196 B
local PCK:    6ad8f0e6… / 517086644 B
```

The PCK is untracked, as required, but a local build would embed it. No release build should happen until the correct world is chosen and recorded reproducibly.

### 1.6 `.dev` is the structural conflict multiplier

Approximate tracked `.dev` counts:

| Branch | tracked `.dev` paths |
|---|---:|
| `DevDevinIA` | 54 |
| `DevQoderIA` | ~2375 |
| `DevDeepSeekHarnessIA` | ~8373 |

This explains why merge simulations produce thousands of noisy conflicts while only dozens are meaningful. Cleaning `.dev` is not cosmetic; it protects important conflicts from being buried in generated noise.

### 1.7 `SenalTunel` is a good direction, not a finished solution

`WVP-TUNEL-V1` adds ECDSA P-256 node identity and signed tunnel URLs. That is a real improvement. Before adopting it as common base, however, the following need closure:

- private key persisted as plaintext JSON in the user profile;
- `Emitida` is parsed but no signal expiry window is enforced;
- no documented identity rotation/revocation policy;
- `canal_local.json` secret depends on local profile security;
- #233 remains locally verified, not proven against the live portal.

## 2. Technical position on PR #260

**Do not recommend merging yet if the claim is “no functional loss”.**

Minimum conditions before calling it healthy:

1. explicitly decide the fate of `CmbSesionesP2P`/`SesionP2PCliente`;
2. explicitly decide root `.github/workflows` vs `.dev/.github` staging;
3. require post-merge monitoring: 0-error build, scoped tests, Godot `--check-only`, headless boot and review of the 11 resolved files.

If the owner chooses to merge before those points are closed, record it as **accepted debt**, not as a clean merge.

## 3. Phased execution plan

### DV-F0 · Branch safety and measurable environment

- confirm clean `git status` before each change;
- use `E:\Program Files\dotnet\dotnet.exe`;
- disable/avoid auto-commit during repair;
- diagnose the broken Python launcher before using Python tools;
- keep scratch files outside Git or inside untracked `.dev` space.

### DV-F1 · Repair `DevDevinIA` compilation — **P0**

- compare `MainWindow.xaml.cs`, `P2PNodo.cs`, `IpfsManager.cs` across `4583952d`, `a49fc794` and `131a6819`;
- reconstruct coherent functions instead of blind checkout;
- compile after each file;
- document why each block was kept.

Exit: `Visor3D.csproj` builds with 0 errors.

### DV-F2 · Restore the test baseline

Build and run the applicable test/server projects. Classify failures as merge regression, pre-existing failure or environmental failure. Do not hide environmental failures as product fixes.

### DV-F3 · Selectively adopt F20 preflight

Port only `tools/preflight_integracion.py` and its test. Run read-only audits against `DevQoderIA`, `DevDeepSeekHarnessIA` and `DevDevinIA`. Do not wire CI until workflow location is decided.

### DV-F4 · Coherent single version and PCK

Keep `DevDevinIA`'s four-part-aware implementation, add regression tests, document Qoder's incompatibility, and measure the current local `VERSION.json`/PCK mismatch. Do not publish or promote a PCK without owner decision.

### DV-F5 · `.dev` hygiene and auto-commit defense

Keep the branch's advantage: only 54 tracked `.dev` paths. Add guards against runtime artifacts, bundle extraction, logs and build scratch. Do not rewrite history.

### DV-F6 · Feature matrix before ports

Complete a branch-by-branch matrix for `SenalTunel`, tunnel rotation, LAN beacon, `nodo_id_corto`, `SesionP2PCliente` and `CmbSesionesP2P`. Every row must end as port, reject, defer or owner decision.

### DV-F7 · Written position on PR #260

Prepare a bilingual technical response covering mechanical mergeability, session-selector degradation, workflow risk, version divergence and monitoring requirements. Publish only on explicit owner order.

### DV-F8 · Release reproducibility, without publishing

Design a single release pipeline: PCK export, hash registration, coherent publish properties, `SHA256SUMS`, `release.json`, OTA checks and fail-closed validation. Do not run a real publication.

### DV-F9 · Tunnel security and local tests

Add expiry/rotation tests if `SenalTunel` is adopted, document private-key storage risk, keep handshake local-only and never introduce `StrictHostKeyChecking=no` in our own code.

### DV-F10 · Workday closeout

Update this plan with closed/blocked phases, write a closeout with evidence commands, test results and owner decisions still pending. Never claim “green” without a reproducible command.

## 4. Global acceptance criteria

| Check | Threshold |
|---|---|
| `dotnet build Visor3D.csproj` | 0 errors |
| applicable test/server builds | 0 errors or documented blocker |
| `dotnet test` | no new regressions; old/environmental failures classified |
| `git status` | clean at the end of each phase |
| tracked `.dev` paths | no growth except deliberate documentation |
| version/PCK | explicit decision before any release build |
| PR #260 | no endorsement until session selector, workflows and monitoring are decided |

## 5. Non-goals for this workday

- no foreign branch merges while `DevDevinIA` does not compile;
- no GitHub comments, reviews, closures, releases or assets without explicit owner order;
- no writes under `SistemaPrincipal/PRY/` except reading;
- no binaries, PCKs, runtimes, logs or build temporaries committed;
- no history rewriting or force-push.

---

*Fin del plan / End of plan.*
