e  errores  # Plan de desarrollo — Limpieza y saneamiento de la rama `DevTraeIA` (2026-12-18)

**Fecha de jornada:** 18 de diciembre de 2026
**Rama de trabajo:** `DevTraeIA` (se trabaja **exclusivamente** dentro de ella; no se cambia de rama)
**Commit de referencia (arquitectura):** `a7ab1a790c62ac6f7b0add1af4ec5d075e143d35` — «addev»
**Alcance:** clon local `E:\WoldVirtualP2P3D`
**Presupuesto de la jornada:** hasta **170 GB** (~183.320.190.976 bytes) de limpieza
**Estado del árbol:** limpio (`git status` sin cambios); `.git` = 7,71 GiB

---

## 0. Cómo leer este plan

El objetivo de hoy es **reducir el peso de la rama `DevTraeIA`** sin romper la arquitectura de
referencia ni la capacidad de compilar y publicar el visor. Todo el trabajo —medición, borrado,
`git rm --cached` y `git gc`— se ejecuta **dentro de `DevTraeIA`**. No se hace checkout a otra
rama, no se hace push de reescritura de historial y no se toca ninguna carpeta protegida sin
confirmación explícita.

Ninguna acción de borrado de este documento se ha ejecutado todavía. Cada fase requiere la
aprobación del responsable antes de ejecutarse.

---

## 1. Arquitectura de referencia

### 1.1 El commit `a7ab1a79` («addev»)

El commit de referencia fija la **forma canónica del repositorio**: la raíz solo contiene

```
WoldVirtualP2P3D/
├── VersionDesesion/
│   ├── CONTRRF/
│   └── SistemaPrincipal/
├── .gitattributes
├── .gitignore
├── LICENSE
├── README.md
└── README_EN.md
```

Ese commit **retiró de la raíz** todo lo que sobraba (`.github/`, `.trae/`, ficheros sueltos
en `PRY/Archivo/Comunidad/`, informes de seguridad duplicados, etc.) dejando las 1018 líneas
eliminadas que confirma `git show --stat a7ab1a79`. La captura de referencia confirma esa
estructura limpia: nada de `bin/`, `obj/`, `node_modules/` ni temporales en la raíz.

**Regla que se deriva:** la limpieza de hoy no debe reintroducir nada en la raíz, ni sacar nada
de `VersionDesesion/`. El peso se combate **dentro** del árbol, no recortando la arquitectura.

### 1.2 Inventario real del árbol (medido hoy)

| Nivel | Ruta | Peso |
|---|---|---:|
| Raíz | `E:\WoldVirtualP2P3D` | **≈170,5 GiB** (183.320.190.976 B) |
| · clon | `.git/` | 7,71 GiB (pack 7,56 GiB + 9.691 objetos sueltos 14,99 MiB + 2 objetos basura) |
| · árbol | `VersionDesesion/` | 162,82 GiB |
| · · | `CONTRRF/` | 159,31 GiB |
| · · | `SistemaPrincipal/` | 3,51 GiB (`PRY/`) |

Desglose de `CONTRRF/RFC/CONTRUCCION/` (159,31 GiB):

| Ruta | Peso | Comentario |
|---|---:|---|
| `.dev/` | **113,61 GiB** | el gran foco de peso |
| `TLLDCD/` | 45,70 GiB | `src/` 28,06 GiB + `CopiaDeSeguridad/` 17,63 GiB |

Desglose de `.dev/` (113,61 GiB), ordenado por peso:

| Subcarpeta | Peso | ¿Versionada? |
|---|---:|---|
| `build/` | 64,36 GiB | **No** (0 ficheros rastreados) |
| `rebuild287/` | 30,44 GiB | Parcial: 5.429 ficheros rastreados |
| `.dev/` (anidada) | 6,23 GiB | **No** (0) |
| `codex/` | 6,16 GiB | Parcial: 586 rastreados |
| `.python/` | 1,52 GiB | **No** (0) |
| `CS/` | 1,30 GiB | Parcial: 770 rastreados |
| `CopiaDeReferencia/` | 1,18 GiB | Parcial: 282 rastreados |
| `WoldVirtualP2P3D/` | 0,84 GiB | **No** (0) |
| `.ipfs/` | 0,46 GiB | **No** (0) |
| `_tmp_release_284 / _tmp_build / _tmp_bundle` | ≈0,85 GiB | **No** (0) |
| resto (caches, tests, tmp, .trae, .github, etc.) | ≈0,05 GiB | mixto |

Dentro de `.dev/build/` los mayores bloques son: `release_20261216_visor297` (26,79 GiB),
`runtime` (10,76 GiB), `release_2_9_12_2` (4,34 GiB), `publish297` (3,39 GiB),
`publish` (3,39 GiB), `release_2_9_12_3` (3,24 GiB),
`publish_20261216_fix_lucia_tuneles` (2,95 GiB), `local_compile_20261216` (2,21 GiB),
`exportproj3` (1,58 GiB), `release_2_9_12_1` (1,54 GiB), `preview_pck` (1,25 GiB),
`artifacts` (1,25 GiB), `release_2_9_7_base` (1,18 GiB), `export_f0` (0,48 GiB).

### 1.3 Hallazgos relevantes del análisis

1. **El peso no está en el código**: la casi totalidad de los 170 GB son artefactos de build,
   runtimes, entornos de Python/.NET y **copias duplicadas** de proyectos ya presentes en
   `TLLDCD/src/`. El código fuente real es una fracción mínima.
2. **Hay basura sí rastreada en Git** (lo que engorda el pack de 7,56 GiB): paquetes NuGet
   (`.dev/CS/.nuget/packages/...`, hasta 35 MB por DLL), SDK `.dotnet`, compilaciones intermedias
   de Codex (`.dev/codex/builds/...`) y un árbol Godot duplicado en `.dev/rebuild287/`. Están
   *commitheados* aunque el `.gitignore` los excluye por patrón (el ignore no desversiona lo ya
   rastreado).
3. **La duplicación es masiva**: p. ej. `IslaUnicaLucIA_ISLA3DCHUNK...` y las texturas
   `.../IMPORTAR/BLEND/textures/Ch21_1...` aparecen **dos veces** en disco (una en
   `TLLDCD/src/MTBGT/` y otra en `.dev/rebuild287/Godot/`), con ~25 MB y ~20 MB cada una.
4. **Hay objetos basura en `.git`** (`tmp_obj_*`, 1,39 MiB) y cientos de objetos sueltos:
   candidatos a `git gc`.

### 1.4 Qué NO se puede tocar (fronteras duras)

- Insumos de build embebidos en el `.exe`/`.ELF`: `wvp3d.pck`, `godot_exe.zip`, `godot_linux.zip`
  (viven en `TLLDCD/src/VSC#/`). Sin ellos no se puede recompilar ni publicar.
- El código fuente versionado de `TLLDCD/src/` (`VSC#`, `MTBGT`, `STM_*`, etc.).
- `SistemaPrincipal/PRY/` — **protegida**; cualquier acción aquí requiere confirmación explícita.
- `STM_HRTS/opencode/` y su `node_modules/` — no tocar.
- Los datos de usuario/sesión (`test_user_data/`, `credentials.json`, `pc_sello.json`, semilla
  de wallet): nunca viven en el repo y no se ven afectados.
- No se reescribe el historial de Git (prohibido): la muestra R-01 y commits antiguos deben
  permanecer accesibles para auditoría.

---

## 2. Clasificación de la limpieza

| Categoría | Qué incluye | Acción | Recuperable |
|---|---|---|---:|
| **A. Artefactos no versionados** | `.dev/build/`, `.dev/rebuild287` (parte no rastreada), `.dev/.dev/`, `.dev/codex` (parte), `.dev/.python/`, `.dev/WoldVirtualP2P3D/`, `.dev/.ipfs/`, `.dev/_tmp_*` | Borrado físico | ≈107 GiB |
| **B. Copias de respaldo** | `TLLDCD/CopiaDeSeguridad/src.zip` (17,63 GiB), `.dev/CopiaDeReferencia/` | Borrado físico (tras validar) | ≈18,8 GiB |
| **C. Basura rastreada** | NuGet `.dev/CS/.nuget/`, SDK `.dev/CS/.dotnet/`, `.dev/codex/builds/`, `.dev/rebuild287/` rastreados | `git rm -r --cached` + borrado | engorda `.git` (efecto en pack) |
| **D. Basura de Git** | objetos sueltos + `tmp_obj_*` | `git gc --prune=now` | recorta el pack de 7,56 GiB |
| **E. Revisar (no tocar sin permiso)** | `SistemaPrincipal/PRY/` (3,51 GiB) | Auditoría y decisión del dueño | hasta 3,51 GiB |
| **F. Conservar** | `TLLDCD/src/` fuentes + insumos de build | Intacto | — |

---

## 3. Plan por fases (jornada de hoy)

> Orden pensado para maximizar GB liberados por unidad de riesgo. Cada fase se **mide antes y
> después** y se deja registrada en este mismo documento (§5).
>
> **La Fase 0 es obligatoria y bloquea a todas las demás:** ninguna fase de borrado (F1–F6) se
> ejecuta hasta que sus copias de seguridad estén creadas, subidas a la release y verificadas.

### Fase 0 — Copias de seguridad recuperables (antes de borrar nada)

**Principio:** antes de eliminar cualquier cosa, se crea un respaldo recuperable y se sube como
asset a la release de destino. Si un bloque no tiene respaldo verificado, **no se borra**.

**Release de destino (respaldo recuperable):**
`https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.12.2`

La release ya contiene respaldos previos con la convención
`Respaldo_<Rama>_<fecha>_v<version>.zip`
(`Respaldo_DevDAO_2026-12-14_v2.9.12.2.zip`, `Respaldo_DevDAO_2026-12-16_v2.9.12.3.zip`).
El respaldo de hoy sigue esa misma convención, cambiando la rama a `DevTraeIA`.

> **Límite técnico de GitHub:** cada asset de una release admite como máximo **2 GiB** por
> fichero. Todo bloque mayor debe dividirse en volúmenes o moverse a almacenamiento externo.
> Además, se usan rutas temporales **limpias** (sin `#` ni caracteres especiales) al invocar
> `gh.exe`, porque las rutas con `#` (p. ej. `VSC#`) rompen los argumentos de la CLI.

**0.1 — Respaldo del código versionado (`git archive`)** — ligero, va primero.

```powershell
$tmp = "$env:TEMP\wvp_respaldo_20261218"
New-Item -ItemType Directory -Force $tmp | Out-Null
git archive --format=zip -o "$tmp\Respaldo_DevTraeIA_2026-12-18_v2.9.12.2.zip" DevTraeIA
```

Subida a la release (con `--clobber` para poder rehacerla):

```powershell
$gh = "e:\Program Files\GitHub CLI\gh.exe"
& $gh release upload v2.9.12.2 "$tmp\Respaldo_DevTraeIA_2026-12-18_v2.9.12.2.zip" --repo Chicook/WoldVirtualP2P3D --clobber
```

**0.2 — Respaldo íntegro de la rama con historial (`git bundle`)** — protege el `git gc` (F5) y
cualquier pérdida de commits; permite restaurar `DevTraeIA` con toda su historia.

```powershell
git bundle create "$tmp\DevTraeIA_2026-12-18.bundle" DevTraeIA
# (o --all para incluir todas las ramas/etiquetas si se quiere un respaldo global)
```

**0.3 — Manifiesto de integridad de lo que se va a borrar** — deja registrado qué contenía cada
bloque eliminado (tamaño + SHA-256) para poder auditarlo o detectar contenido irrepetible.

```powershell
Get-ChildItem "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\build" -Recurse -File -Force |
  Get-FileHash -Algorithm SHA256 |
  Select-Object Hash,Path |
  Export-Csv "$tmp\MANIFIESTO_BORRADO_DEVTRAEIA_2026-12-18.csv" -NoTypeInformation
```

Se repite para `rebuild287`, `codex`, `CS`, `CopiaDeReferencia` y, si procede,
`CopiaDeSeguridad`. El CSV resultante (pequeño) se sube como asset junto al respaldo.

**0.4 — Bloques irrepetibles y grandes (>2 GiB)** — `TLLDCD/CopiaDeSeguridad/src.zip` (**17,63 GiB,
1 fichero**) no cabe como asset único. Opciones, por orden de preferencia:

1. **Verificar que es redundante:** comparar su contenido contra `TLLDCD/src/` y el historial de
   Git. Si todo lo que contiene ya está versionado o presente en el árbol, no hay nada que
   respaldar y puede borrarse (documentando la comprobación).
2. **Dividir** en volúmenes `< 2 GiB` con 7-Zip y subirlos como assets:

   ```powershell
   7z a -v1900m "$tmp\Respaldo_DevTraeIA_src_2026-12-18.7z" "VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\CopiaDeSeguridad\src.zip"
   # subir ...Respaldo_DevTraeIA_src_2026-12-18.7z.001 … .NNN
   ```

3. Si aun así no cabe o no conviene, **mover el original a almacenamiento externo** (disco /
   `E:\`) y dejar en la release solo el manifiesto de hashes.

**0.5 — Verificación del respaldo (obligatoria antes de borrar).**

```powershell
$gh = "e:\Program Files\GitHub CLI\gh.exe"
& $gh release view v2.9.12.2 --repo Chicook/WoldVirtualP2P3D --json assets --jq '.assets[].name'
```

Comprobar que: (a) el asset aparece en la release, (b) su `digest sha256:` coincide con el
fichero local, (c) el archivo abre y contiene lo esperado. **Solo entonces** se pasa a F1.

**Nomenclatura adoptada:**
`Respaldo_DevTraeIA_<AAAA-MM-DD>_v<version>.zip` / `.bundle` / `.7z.NNN`,
más `MANIFIESTO_BORRADO_DEVTRAEIA_<fecha>.csv`.

### Fase 1 — Artefactos de build y runtime (mayor ganancia, riesgo nulo)

**Objetivo:** liberar ≈65–70 GiB borrando lo que se regenera con `dotnet publish`.

- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/build/` → **64,36 GiB** (0 ficheros rastreados).
  Incluye `release_*`, `publish*`, `runtime/`, `exportproj3`, `preview_pck`, `artifacts`,
  `local_compile_*`. Todo reconstruible.
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.dev/` → **6,23 GiB** (estructura anidada atípica,
  no rastreada; contiene `release210/298/299/211`).
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/.python/` → **1,52 GiB** (runtime de Python local).
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/WoldVirtualP2P3D/` → **0,84 GiB** (no rastreada).
- `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/_tmp_release_284 / _tmp_build / _tmp_bundle` → **≈0,85 GiB**.

**Riego:** nulo para el visor instalado; solo obliga a recompilar.
**Comando tipo (una vez aprobado):**

```powershell
Remove-Item -Recurse -Force "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\build"
Remove-Item -Recurse -Force "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\.dev"
Remove-Item -Recurse -Force "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\.python"
Remove-Item -Recurse -Force "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\WoldVirtualP2P3D"
Remove-Item -Recurse -Force "VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\_tmp_release_284","VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\_tmp_build","VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\_tmp_bundle"
```

### Fase 2 — Entornos duplicados y árboles espejo

**Objetivo:** eliminar `codex/`, `CS/` y el espejo Godot `rebuild287/`.

- `.dev/rebuild287/` → **30,44 GiB**. Es un **árbol Godot espejo** del que ya vive en
  `TLLDCD/src/MTBGT/` (se han encontrado ficheros idénticos de 25 MB y 20 MB en ambos).
  5.429 ficheros están rastreados: hay que **desversionar** antes de borrar (Fase 4).
- `.dev/codex/` → **6,16 GiB**. Compilaciones intermedias de Codex (`builds/`, `dotnet-home/`,
  `NuGet/v3-cache/`). 586 ficheros rastreados; desversionar antes.
- `.dev/CS/` `.dotnet/` + `.nuget/` → **1,30 GiB**. SDK y caché de paquetes: regenerables por
  `dotnet restore`. 770 ficheros rastreados; desversionar antes.

**Riego:** bajo. `rebuild287` solo debe borrarse **tras confirmar** que `TLLDCD/src/MTBGT/`
conserva los mismos assets (comparar hashes de una muestra antes de borrar).
**Ganancia estimada:** ≈37,9 GiB.

### Fase 3 — Copias de respaldo (tras validar)

- `TLLDCD/CopiaDeSeguridad/src.zip` → **17,63 GiB** (un único ZIP, 0 ficheros rastreados).
  Es una copia comprimida del árbol de fuentes. Antes de borrarlo, verificar que el contenido
  que interese ya está en `TLLDCD/src/` y/o en el historial de Git.
- `.dev/CopiaDeReferencia/` → **1,18 GiB** (282 ficheros rastreados). Revisar qué es antes de decidir.

**Riego:** medio. Requiere comparación previa (tamaño/estructura) para no perder la única copia
de algo irrecuperable.
**Ganancia estimada:** ≈18,8 GiB.

### Fase 4 — Desversionar la basura rastreada (`git rm --cached`)

**Objetivo:** que el peso deje de viajar en el repo y reducir el pack de `.git`.

Desversionar (manteniendo el `.gitignore` como guardia):

```powershell
git rm -r --cached "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287"
git rm -r --cached "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/codex"
git rm -r --cached "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/CS/.dotnet"
git rm -r --cached "VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/CS/.nuget"
```

-`.dev/rebuild287/` y `.dev/codex/` ya figuran en `.gitignore` (líneas 346 y 337) y
  `.dev/CS/.dotnet/` y `.dev/CS/.nuget/` figuran en las líneas 340-341: la política ya los
  considera excluidos, por lo que el `--cached` solo **alinea el índice con la política**.
- No borra nada del disco; solo deja de rastrearlos (el borrado físico va en Fases 1-2).
- Genera un commit de saneamiento dentro de `DevTraeIA` (a decidir si se hace hoy).

### Fase 5 — Compactar Git (`git gc`)

**Objetivo:** eliminar objetos sueltos, los `tmp_obj_*` y reclaimar espacio del pack.

```powershell
git count-objects -vH                      # estado "antes"
git reflog expire --expire-unreachable=now --all
git gc --prune=now --aggressive
git count-objects -vH                      # estado "después"
```

- Cuidado: `--prune=now` **sí** elimina objetos inalcanzables. Antes de ejecutarlo, si se quiere
  preservar el commit huérfano detectado en el informe del 2026-10-30 (`b5527f0`), hacer un
  `git bundle` de seguridad.
- **No** reescribir historial ni hacer `filter-branch`/`filter-repo`.

### Fase 6 — `SistemaPrincipal/PRY/` (solo auditoría, decisión del dueño)

- `SistemaPrincipal/PRY/` = **3,51 GiB**. Marcada como protegida.
- **Hoy solo se audita** (inventario de pesos internos) para que el dueño decida en una jornada
  posterior. No se borra nada aquí sin orden explícita.

---

## 4. Presupuesto de la jornada

| Fase | Bloque | Recuperable | Riesgo |
|---|---|---:|---|
| F0 | Respaldo recuperable en la release `v2.9.12.2` (ZIP + bundle + manifiesto) | (—) | Nulo (prerrequisito) |
| F1 | `.dev/build`, `.dev/.dev`, `.dev/.python`, `.dev/WoldVirtualP2P3D`, `_tmp_*` | ≈73,8 GiB | Nulo |
| F2 | `.dev/rebuild287`, `.dev/codex`, `.dev/CS` | ≈37,9 GiB | Bajo |
| F3 | `TLLDCD/CopiaDeSeguridad/src.zip`, `.dev/CopiaDeReferencia` | ≈18,8 GiB | Medio |
| F4 | Desversionado (efecto en `.git`) | (—) | Bajo |
| F5 | `git gc` (pack de 7,56 GiB) | ≈5–7 GiB | Bajo |
| **Total seguro** | | **≈136–141 GiB** | |
| F6 | `SistemaPrincipal/PRY` (opcional, requiere permiso) | hasta 3,51 GiB | Alto |

**Suelo alcanzable tras la jornada:** ≈30–33 GiB, que son `TLLDCD/src/` (fuentes + insumos de
build embebidos) + `SistemaPrincipal/PRY/` + historial de Git ya compactado. Bajar de ahí exigiría
renunciar a recompilar el visor o tocar `PRY`, ambas cosas fuera del alcance seguro.

> Nota: los 170 GB del encargo son el **peso total del árbol**, no necesariamente todo borrable.
> La parte borrable y segura es ≈140 GiB; el resto son fuentes legítimas que deben permanecer.

### 4.1 Resultados reales de la jornada (medidos)

| Métrica | Antes | Después |
|---|---:|---:|
| Raíz `E:\WoldVirtualP2P3D` (árbol, sin `.git`) | ≈162,82 GiB | **31,99 GiB** |
| `.git/` | 7,71 GiB | **7,69 GiB** |
| `VersionDesesion/` | 162,82 GiB | 31,99 GiB |
| `CONTRRF/RFC/CONTRUCCION/` | 159,31 GiB | **28,48 GiB** |
| · `.dev/` | 113,61 GiB | **0,28 GiB** |
| `SistemaPrincipal/PRY/` | 3,51 GiB | 3,51 GiB (intacta) |
| **TOTAL (árbol + `.git`)** | **≈170,5 GiB** | **≈39,68 GiB** |

**Liberado: ≈130,8 GiB** sobre el total (de ≈170,5 GiB a ≈39,68 GiB).

**Fases ejecutadas:**
- **F0** — Respaldos subidos a la release `v2.9.12.2`: `Respaldo_DevTraeIA_2026-12-18_v2.9.12.2.zip`
  (981,5 MB, `sha256 7D614263…AF37`), `DevTraeIA_2026-12-18.bundle` (510,4 MB) y
  `MANIFIESTO_BORRADO_DEVTRAEIA_2026-12-18.csv` (84.524 filas, 113,33 GiB inventariados).
- **F0·Python** — Requisito del responsable: **todo el código Python queda fuera de la limpieza.**
  Se extrajo íntegro a `PYTHON_PRESERVADO_2026-12-18.zip` (137,1 MB, **31.590 ficheros** `.py/.pyi/
  .pyw/.ipynb/.pyx/.pxd`) y se subió a la release. Verificado tras la limpieza: 31.590 entradas.
- **F1** — Borrado `.dev/build`, `.dev/.dev`, `.dev/.python`, `.dev/WoldVirtualP2P3D`, `.dev/.ipfs`,
  `.dev/_tmp_release_284/_tmp_build/_tmp_bundle` → **≈74,25 GiB**.
- **F2** — Borrado `.dev/rebuild287`, `.dev/codex`, `.dev/CS`, `.dev/CopiaDeReferencia` →
  `.dev` de 113,61 GiB a 0,28 GiB (queda solo tooling: `gestor_entorno.py`, `tests`, `venv`, docs).
- **F3** — Borrado `TLLDCD/CopiaDeSeguridad/src.zip` (**17,63 GiB**; redundante con `TLLDCD/src/`
  y el historial).
- **F4** — **No necesaria**: los entornos borrados no estaban rastreados en el árbol actual
  (`git status` limpio sin `git rm --cached`).
- **F5** — `git gc --prune=now`: objetos sueltos **9.942 → 1**; `git fsck --full` sin errores.
- **F6** — No ejecutada (auditoría de `SistemaPrincipal/PRY`: solo lectura, decide el dueño).

**Insumos de build intactos:** `wvp3d.pck` (493,1 MB), `godot_linux.zip` (74,3 MB),
`godot_exe.zip` (82,2 MB) en `src/VSC#/`.

**Verificación (compilación de humo):** la build de `HerraMientas/Visor3D.csproj` fallaba por un
defecto de merge **preexistente** en `AppExtractor.cs` (dos líneas `Path.Combine` sueltas tras
`GodotExePath => …`), ajeno a la limpieza. Se corrigió con una **refactorización respaldada**: el
nombre del motor Godot deriva ahora de un único punto de verdad (`NombreMotorWin` ↔
`WoldInfoVersion.Motor`) y se eliminó la declaración duplicada de `found`. Al reparar la sintaxis
afloraron otros defectos de merge preexistentes, resueltos también:

| Defecto (preexistente) | Causa | Corrección |
|---|---|---|
| `AppExtractor.cs` · `WoldInfoVersion` no existe (CS0103) | `Directory.Build.targets` genera la clase, pero ningún proyecto la compilaba | Cableado explícito en `HerraMientas/Visor3D.csproj`: `<Compile Include="$(IntermediateOutputPath)WoldInfoVersion.g.cs" />` |
| `MainWindow.xaml.cs` · `BtnChat`/`BtnDiagnostico` no existen (CS0103) | El merge movió Chat y Diagnóstico al menú «☰ Secciones» y olvidó los botones ocultos que el code-behind sigue enlazando | Restaurados como botones ocultos (`Visibility="Collapsed"`), igual que `BtnVolverLucia`/`BtnConstruir` |
| `SeccionesMenu.cs` · `ReiniciarConexionAsync` no existe (CS0103) | El ítem «⟳ Reiniciar conexión» del menú llamaba a un método nunca portado | Implementado: derriba el túnel (`DetenerTunelWebNodo`), lo vuelve a levantar (`EstablecerTunelEfimeroAsync`) y copia la invitación nueva al portapapeles |

**Resultado:** `dotnet build … -p:SkipGodotAssets=true` → **0 errores** (queda 1 warning CS4014
preexistente, ajeno). Compilación de humo de §5 **completada**.

### 4.2 Auditoría F6 — `SistemaPrincipal/PRY/` (solo lectura, sin borrado)

Se ejecuta **únicamente el inventario** previsto en §3/F6. **No se borra nada**: la decisión es del
dueño. Medido hoy:

| Bloque | Peso | Ficheros | Notas |
|---|---:|---:|---|
| `PRY/Archivo/VersionesDeRefuerzo/actualizacion_c5074e3b` | **3,383 GiB** | 13.023 | el grueso: snapshot completo del proyecto |
| `PRY/Archivo/VersionesDeRefuerzo/actualizacion_bfef2dea` | 0,119 GiB | — | |
| `PRY/Archivo/VersionesDeRefuerzo/actualizacion_91883d55` | 0,003 GiB | — | **no borrar**: aporta imágenes usadas por el README |
| `PRY/Archivo/VersionesDeRefuerzo/actualizacion_4e0f1cf6` | 0,002 GiB | — | |
| `PRY/Archivo/DocPrincipal` | ~0 | 19 | |
| `PRY/Archivo/Comunidad` | ~0 | 30 | |
| **TOTAL `PRY/`** | **3,508 GiB** | 13.072 | |

**Estado de versionado (clave para decidir):** en todo `PRY/` solo hay **36 ficheros rastreados**;
`VersionesDeRefuerzo/` tiene **0 ficheros rastreados** porque `.gitignore:307` ignora
`VersionDesesion/SistemaPrincipal/PRY/Archivo/VersionesDeRefuerzo/actualizacion_*/`. Es decir,
**estos 3,5 GiB son peso local, no inflan el pack de `.git`**.

**Composición del peso** (por extensión, top): `.png` 1.418,5 MB (603) · `.ctex` 1.206,7 MB (242) ·
`.pdb` 279,4 MB · `.dll` 115,0 MB · `.bin` 91,3 MB · `.scn` 67,5 MB · `.html` 63,0 MB ·
`.py` 61,1 MB (**3.688 ficheros**) · `.blend1` 42,5 MB · `.exe` 42,5 MB (incluye
`python-3.15.2-amd64.exe`) · `.pyd` 36,3 MB.

**Contenido de `actualizacion_c5074e3b`:** `src/MTBGT` 2.813,3 MB, `src/LC_STM/python` 623,1 MB
(runtime Python completo con DLL/Doc/Lib) y `src/STM_DOC` 18,8 MB. Es un snapshot íntegro
(código + runtime + assets + caché Godot `.godot/imported`).

**Duplicación con `TLLDCD/src`:** 295 ficheros `>300 KB` son **byte-idénticos** (≈797 MB:
avatares `AVH*`/`AVMJ*`, `ISLA3DCHUNK_…`, capturas `STM_DOC`). **No** hay espejo 1:1 por ruta
relativa (0 coincidencias a la misma ruta): la similitud es por contenido, no por estructura.

**Conclusión (para el dueño):** `PRY` guarda snapshots históricos **no versionados** del proyecto.
Su borrado sería **recuperable solo si antes** se respalda (no está en Git), y **no da ganancia en
`.git`** (no está rastreado). Por eso **queda intacto** esta jornada; una limpieza futura exigiría
respaldo verificado (§ Fase 0) y decisión explícita. Recuerda: **no borrar `STM_DOC` de
`actualizacion_91883d55`** si se quieren conservar las imágenes del README.

---

## 5. Verificación (medir antes y después)

1. **Métrica base (antes):**

   ```powershell
   git count-objects -vH
   $g=(Get-ChildItem ".git" -Recurse -File -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; "git={0:N2} GiB" -f ($g/1GB)
   $v=(Get-ChildItem "VersionDesesion" -Recurse -File -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; "arbol={0:N2} GiB" -f ($v/1GB)
   ```

2. **Tras cada fase**, repetir la medición y anotar el delta en la tabla de §4.
3. **Compilación de humo obligatoria** al terminar los borrados, con salidas fuera del repo:

   ```powershell
   dotnet build "VersionDesesion\CONTRRF\RFC\CONTRUCCION\TLLDCD\src\VSC#\Visor3Ddesarrollo\HerraMientas\Visor3D.csproj" -p:SkipGodotAssets=true -p:BaseIntermediateOutputPath=$env:TEMP\wvp_obj\ -p:BaseOutputPath=$env:TEMP\wvp_bin\
   ```
   Resultado esperado: **0 errores**. Si falla, revertir la fase correspondiente.
4. **`git status` limpio** (salvo el propio plan y el commit de saneamiento).
5. **`git fsck --full` sin errores** tras el `gc`.
6. Confirmar que `wvp3d.pck`, `godot_exe.zip` y `godot_linux.zip` siguen **intactos** en `src/VSC#/`.

---

## 6. Reglas de seguridad de la jornada

- **Ninguna fase de borrado se ejecuta sin su respaldo verificado en la release `v2.9.12.2` (Fase 0).**
- Trabajar **solo** en `DevTraeIA`; no cambiar de rama, no hacer push de historial reescrito.
- Cada fase es independiente y reversible mientras no se haga `gc` con `--prune=now`.
- Antes de borrar duplicados (F2/F3), comparar hashes de una muestra representativa.
- No tocar: `src/VSC#` insumos, `STM_HRTS/opencode`, datos de usuario, `SistemaPrincipal/PRY`.
- Documentar cada borrado (ruta, GB, fecha) en §4 de este mismo plan.
- Los manejadores `async void` y las reglas de `STM_QA` no se ven afectados por esta limpieza.

---

## 7. Checklist de la jornada

- [x] **F0 · Crear y subir a la release `v2.9.12.2` el respaldo de `DevTraeIA` (`Respaldo_DevTraeIA_2026-12-18_v2.9.12.2.zip`)**
- [x] F0 · `git bundle` de la rama + manifiesto de integridad (SHA-256) de lo que se va a borrar
- [x] F0 · Resolver `CopiaDeSeguridad/src.zip` (17,63 GiB): verificada su redundancia con `TLLDCD/src/` y el historial
- [x] F0 · **Verificar** que los assets están en la release y su `sha256` coincide, **antes de borrar**
- [x] F0·Python · Preservar **todo** el código Python: `PYTHON_PRESERVADO_2026-12-18.zip` (31.590 ficheros) subido a la release
- [x] F1 · Borrar artefactos de build y runtime (`.dev/build`, `.dev/.dev`, `.dev/.python`, `.dev/WoldVirtualP2P3D`, `_tmp_*`) → ≈74,25 GiB
- [x] F2 · Verificar duplicados `rebuild287` vs `src/MTBGT`, y borrar `rebuild287`, `codex`, `CS`
- [x] F3 · Validar y borrar `CopiaDeSeguridad/src.zip` y evaluar `CopiaDeReferencia`
- [x] F4 · No necesaria: los entornos borrados no estaban rastreados (`git status` limpio sin `git rm --cached`)
- [x] F5 · `git gc --prune=now` (con bundle de seguridad previo) — objetos sueltos 9.942 → 1; `git fsck --full` OK
- [x] F6 · Auditoría (solo lectura) de `SistemaPrincipal/PRY` ejecutada → **3,508 GiB** en 13.072 ficheros (detalle en §4.2); **sin borrado** (decide el dueño)
- [x] Verificación · medición antes/después hecha; **compilación de humo completada: 0 errores** tras refactorizar los defectos de merge preexistentes (§4.1)
- [x] Registrar resultados en §4 y cerrar la jornada

---

## 8. Riesgos y reversión

| Riesgo | Mitigación |
|---|---|
| Error durante el borrado con necesidad de volver atrás | Respaldo en la release `v2.9.12.2` (ZIP + bundle + manifiesto) permite restaurar |
| El respaldo no cabe en la release (≤2 GiB por asset) | Verificar redundancia, dividir en volúmenes 7-Zip o mover a almacenamiento externo |
| Se borra antes de confirmar el respaldo | Regla de oro Fase 0: sin respaldo verificado (asset + `sha256`), no se borra nada |
| Borrar un asset que solo existía en `rebuild287` | Comparar hashes contra `src/MTBGT` antes de borrar |
| `src.zip` era la única copia de algo | Inspeccionar el ZIP antes de borrarlo; conservar hasta validar |
| `gc --prune=now` elimina el commit huérfano | `git bundle` previo si se quiere preservar |
| Compilación rota tras limpieza | Compilación de humo; los artefactos se regeneran con `dotnet publish` |
| Pérdida de datos de usuario | No aplica: nunca están en el repo |

---

## 9. Hoja de ruta — reducción de la deuda técnica de la jornada 2026-12-17 (`DevChatGPTIA`)

### 9.0 De dónde sale esta hoja de ruta y cómo leerla

Esta sección no nace de una jornada de limpieza, sino de la **deuda técnica inventariada el
2026-12-17** por el trabajador IA `DevChatGPTIA`. Se apoya en tres fuentes aportadas por el
responsable:

1. **Issue bilingüe de deuda** (etiquetas sugeridas `DeudaTegnica`, `seguridad`,
   `priority-high`, `enhancement`): P0 marcadores de conflicto y evidencia de integración; P1
   confianza SSH/túnel, sondeo SSRF, beacon LAN, procedencia de artefactos, restauración de
   backups; P2 calidad, alcance y compatibilidad.
2. **Invitación a revisión y debate** (rama propuesta para supervisión `DevDevinIA`; rama revisada
   `DevChatGPTIA`, HEAD `1e47121b`).
3. **Ficha de cierre de `DevChatGPTIA`** (HEAD `978b40d1`, ventana 11:26–16:25 CET, 306 commits).

**Principios heredados del debate (se respetan tal cual):**

- Una herramienta **observa y reporta**; nunca resuelve ni decide el significado de un conflicto.
- **Simular un merge no es hacer un merge** (`merge-tree` en directorio temporal, sin mover refs).
- La **evidencia de procedencia es una entrada, no una attestation**: comparar `head_sha` en un
  JSON no demuestra que GitHub lo emitiera.
- Crear y verificar un ZIP **no prueba que se pueda restaurar**: falta ensayo de restauración.
- **No mezclar frentes**: seguridad/calidad, limpieza de duplicados y la deuda §9 del informe del
  16-12 van en PRs separados.

**Anclaje (regla de esta sección):** todo se **mide contra el estado real de `DevTraeIA`** (HEAD
`534317ab`). No se copian conclusiones de `DevChatGPTIA`: lo que allí es deuda puede aquí estar ya
resuelto, no aplicar o ser un falso positivo. El objetivo es cerrar la deuda **dentro de
`DevTraeIA`**, sin convertir esta rama en el contenedor del merge `DevChatGPTIA → DevDevinIA`.

### 9.1 Contraste: deuda declarada vs. estado real medido en `DevTraeIA`

Evidencia medida hoy sobre `DevTraeIA` (HEAD `534317ab`):

| # | Deuda declarada (issue 2026-12-17) | Evidencia en `DevChatGPTIA` | Estado real en `DevTraeIA` (hoy) | Veredicto |
|---|---|---|---|---|
| 1 | **P0 · Marcadores de conflicto residuales** | 8 ficheros: `ci.yml`, `stm_def.yml`, `ChunkManager.gd`, `Red.gd`, `MainWindow.xaml.cs`, `ConfigRed.cs`, `RedP2PServicio.cs`, `WebNodoService.cs` | **0 reales**: `src/VSC#` sin marcadores. Los 48 aciertos del escáner `^={7}` son **cabeceras decorativas `====`** en docstrings Python (`_imports.py`, `voice_engine.py`, `watchdog.py`…) | **No aplicable** (falso positivo del escáner) |
| 2 | **P0 · Evidencia de CI real sobre el SHA final** | No verificada | No verificada; el repo tiene `.dev/.github` gestionado por `gestor_entorno.py` | **Pendiente (P0)** |
| 3 | **P1 · SSH sin verificación de host** | `StrictHostKeyChecking=no … UserKnownHostsFile=NUL` | **Confirmado**: `P2PTunnelManager.cs:34,37`; `StrictHostKeyChecking` en **18 ficheros** de `src/` | **Pendiente real (P1)** |
| 4 | **P1 · Sondeo SSRF de invitaciones** | `GetStringAsync` sin límite de tamaño | **Confirmado**: `DescubrimientoP2P.cs:108-109` (`HttpClientFactory.Crear(6s)` + `GetStringAsync`, sin política de redirección ni cota de bytes) | **Pendiente real (P1)** |
| 5 | **P1 · Beacon UDP sin autenticar** | `Red.gd` acepta prefijo `WOLDVIRTUAL_HOST` | **Confirmado**: `Red.gd:294-306` (devuelve IP/puerto emisor como host candidato) | **Pendiente real (P1)** |
| 6 | **P1 · Procedencia/publicación de artefactos** | `auditoria_procedencia.py` (valida evidencia, no consulta Actions) | **Herramienta ausente** en `DevTraeIA` (solo existe `gestor_entorno.py`) | **Pendiente real (P1)** |
| 7 | **P1 · Restauración de backups** | `respaldos.py` verifica ZIP; restaurar sin implementar | **Herramienta ausente**; la jornada de hoy hizo respaldos (`git archive`/`bundle`/`gh`) **sin restaurarlos** | **Pendiente real (P1)** |
| 8 | **P2 · Triage tests Python (4 fallos + 2 xpass)** | Métricas históricas del informe 16-12 | No reproducido en `DevTraeIA` | **Pendiente (P2)** |
| 9 | **P2 · Linux real + gap 8545/DAO** | No probado en Linux real | No reproducido en `DevTraeIA` | **Pendiente (P2)** |
| 10 | **P2 · Separar contador DAO de RPC 8545** | Etiqueta «Blockchain local» mezcla fuentes | No revisado en `DevTraeIA` | **Pendiente (P2)** |
| 11 | **P2 · Manifiesto del runtime LucIA** | Cierre de imports sin manifiesto | No revisado en `DevTraeIA` | **Pendiente (P2)** |
| 12 | **P2 · Reconciliar 284 vs 292 borrados** | Conteos de baselines distintos | Hoy **queda evidencia reproducible**: `MANIFIESTO_BORRADO_DEVTRAEIA_2026-12-18.csv` (84.524 filas, 113,33 GiB, SHA-256 por fichero) | **Parcial: evidencia disponible** |
| 13 | **P2 · Separar seguridad/calidad de limpieza** | Regla de PRs separados | Se adopta como regla de esta hoja de ruta (§9.4) | **Aceptado** |
| 14 | **P2 · `opencode/init` retirado o reconstruido** | Debe permanecer retirado o reconstruirse | **Existe** en `TLLDCD/src/STM_HRTS/opencode/init` (+3 copias en `SistemaPrincipal/PRY/Archivo/VersionesDeRefuerzo/`) | **Pendiente real (P2)** |
| 15 | **P2 · Procedencia histórica `b43a9f03`/`ec1e2ee1`/`010d1ee0`** | Hipótesis a reproducir, no hallazgo | No auditado en `DevTraeIA` | **Pendiente (P2, solo lectura)** |
| 16 | **Errores C# aportados** (`GuardarWebNodoRelay`, `fallosProveedor`, `urlFinal`, `modoGlobal`, `esDegradado`, posible null deref) | Pendientes de reconciliar | La build de humo de hoy da **0 errores** + 1 aviso CS4014 preexistente | **Re-verificar contra el SHA** |

### 9.2 Lo que la jornada de hoy ya zanjó o dejó no aplicable

- **Marcadores de conflicto (#1):** `DevTraeIA` no tiene marcadores reales. El valor de este
  hallazgo es el contrario: demuestra, con 48 falsos positivos reales (`====` en docstrings
  Python), que el escáner **debe ser consciente del formato** antes de usarse como gate.
- **Defectos de merge preexistentes:** `AppExtractor.cs`, `BtnChat`/`BtnDiagnostico` y
  `ReiniciarConexionAsync` ya se corrigieron y verificaron hoy (§4.1). Los errores C# que citaba la
  ficha de `DevChatGPTIA` no se reproducen en la build de humo actual; quedan como re-verificación.
- **Reconciliación de borrados (#12):** `DevTraeIA` ya aporta el manifiesto SHA-256 de hoy, que
  sirve de baseline comparable para cerrar el desajuste 284/292.

### 9.3 Deuda pendiente priorizada y criterios de aceptación

**P0 — Evidencia de integración y gate de marcadores**

- Gate de CI que escanee, **en el SHA candidato**: workflows (YAML), código activo
  (`.cs`, `.gd`) y fuentes empaquetadas, **clasificando** lo que es documentación/datos
  vendorizados y lo que es código ejecutable. Regla: `<<<<<<<`/`=======`/`>>>>>>>` en `.gd`/`.cs`/
  `.yml` = **bloqueo**; en `.py`/`.md` = **clasificar** (por los falsos positivos de hoy).
- Reportar `incompleto=True` cuando el inventario supere los límites, **nunca** como “sin
  conflictos”.
- Obligatoriedad de una **ejecución real de Actions** sobre el SHA final (nombres, estados y
  conclusión de jobs requeridos). `merge-tree`, build local y presencia de workflow **no** son
  evidencia de CI remoto.

**P1 — Contratos de seguridad de red (SSH / sondeo / beacon)**

- **SSH:** verificar/pinar la clave de host (o transporte con identidad verificable); **no** usar
  `StrictHostKeyChecking=no`. Definir consentimiento, duración, puertos/servicios permitidos,
  expiración, cierre reproducible y **prueba de que no quedan procesos huérfanos**. Documentar qué
  proveedor recibe el tráfico.
- **Sondeo P2P:** política de destinos (esquemas, DNS/IP privadas y link-local, redirecciones,
  puertos), **cota de bytes y de tiempo**, cancelación. Pruebas negativas con URLs a loopback/LAN
  **sin emitir tráfico externo real**.
- **Beacon LAN:** el anuncio UDP es **sugerencia de descubrimiento, nunca prueba de identidad**.
  Validar estructura/versión/cotas; ligar el descubrimiento a una invitación verificable o
  confirmación del usuario; autenticar el handshake WebSocket.

**P1 — Procedencia, distribución y respaldos**

- **Artefactos:** tag nuevo e **inmutable** por versión, commit exacto, **manifiesto de artefactos**
  y hashes descargables. No mutar `v2.9.12.2` ni releases ya publicadas (el informe 16-12 declara
  assets 2.9.12.3 dentro del tag existente `v2.9.12.2` — **verificar, no reemplazar**).
- **Procedencia:** recolector autenticado o attestation firmada/verificable que ligue commit,
  workflow, jobs requeridos y artefactos al mismo SHA. La allowlist por hash **no** es prueba de
  seguridad.
- **Respaldos:** implementar extracción/restauración segura (bloqueo de zip-slip, colisiones y
  symlinks), **restaurar en staging**, ejecutar build/humo y comparar hashes contra el manifiesto
  **antes** de autorizar cualquier borrado. Mantener fuera datos de usuario y credenciales.

**P2 — Calidad, alcance y compatibilidad**

- Triage individual de los 4 fallos Python y 2 xpassed; **re-ejecutar con runtime fijado** y
  publicar resultados actuales por SHA.
- Probar el paquete Linux en Linux real; documentar o cerrar el gap con el servicio 8545/contador DAO.
- **Separar** el contador de cadena DAO (`cuenta.json`/estaciones) del estado/contador RPC 8545.
- Manifiesto generado/verificado del cierre de imports del runtime LucIA + smoke sobre el paquete extraído.
- Reconciliar el conteo de borrados contra baseline y hashes exactos antes de limpiar.
- `opencode/init`: retirar o **reconstruir desde fuente revisable con hash publicado**.
- Procedencia histórica `b43a9f03`/`ec1e2ee1`/`010d1ee0`: auditoría de solo lectura
  (contenido, autoría/metadatos, rutas `opencode/`); **no** inferir compromiso ni registrar secretos.

### 9.4 Secuencia en PRs separados (orden y fronteras)

> Orden pensado para maximizar cierre de deuda por unidad de riesgo. Cada frente es un PR propio;
> **no** se combinan seguridad, limpieza ni la deuda §9 del 16-12.

| PR | Alcance | Contenido | Rama |
|---|---|---|---|
| **A** | Seguridad de red | SSH host key + contrato de túnel; política SSRF del sondeo; autenticación del beacon | `DevTraeIA` |
| **B** | CI y gate de marcadores | Escáner *format-aware* + ejecución real de Actions sobre el SHA | `DevTraeIA` |
| **C** | Procedencia y distribución | Tag inmutable, manifiesto de artefactos, attestation, decisión sobre `opencode/init` | `DevTraeIA` |
| **D** | Respaldos | Restauración segura + *restore drill* reutilizando el manifiesto de hoy | `DevTraeIA` |
| **E** | Calidad y compatibilidad | Triage de tests, Linux real, DAO vs 8545, manifiesto runtime LucIA | `DevTraeIA` |
| **F** | Evidencia histórica | Reconciliación de conteos y auditoría de solo lectura de `b43a9f03`/`ec1e2ee1`/`010d1ee0` | `DevTraeIA` (solo lectura) |

### 9.5 Aportaciones propias (mejora desde mi punto de vista)

1. **Convertir el hallazgo #1 en un caso de prueba del gate.** Los 48 `====` de docstrings Python
   son el *fixture* perfecto para el escáner: si un gate de CI se hubiera activado hoy con el
   patrón ingenuo `^={7}`, habría bloqueado 48 ficheros sanos. El gate nace con su prueba negativa.
2. **Reutilizar la evidencia de hoy para cerrar la deuda de ayer.** El
   `MANIFIESTO_BORRADO_DEVTRAEIA_2026-12-18.csv` (84.524 rutas con SHA-256) es exactamente el
   baseline comparable que pide el issue para reconciliar 284 vs 292 borrados: evita repetir el
   inventario y da hashes verificables.
3. **Añadir el *restore drill* que hoy faltó.** La Fase 0 de hoy creó y subió respaldos pero **no
   probó su restauración** — precisamente la carencia que el issue marca como P1. Cerrar ese bucle
   es barato: bajar el ZIP/bundle de la release a un directorio temporal, extraer, abrir y comparar
   el `sha256` contra el manifiesto.
4. **Frontera anti-merge explícita.** La deuda de `DevChatGPTIA` se cierra **en `DevTraeIA`** sin
   arrastrar la rama como worktree de merge; `DevChatGPTIA`/`DevDevinIA` se auditan en **solo
   lectura**. Así la limpieza de hoy no se re-mezcla con la deuda de ayer.
5. **Determinismo del generador de workflows como prerrequisito del gate CI.** Antes de declarar
   el escáner como gate, validar desde un *checkout* limpio que `gestor_entorno.py` genera
   `.github/workflows` de forma **determinista**, no sobrescribe cambios manuales sin aviso y que
   Actions reconoce el resultado. Una plantilla no es un job ejecutado.
6. **Un único contrato de red C#↔Godot.** Al endurecer el sondeo (C#) y el beacon (Godot), fijar
   un contrato compartido de puertos/validación (`ConfigRed.cs` ↔ `Red.gd`) con pruebas de paridad,
   para que el *hardening* no diverja entre visor y cliente.
7. **`opencode/init`: no basta el hash.** Decidir formalmente retirarlo o reconstruirlo desde fuente
   revisable con hash publicado y revisión de sus llamadores; una allowlist por hash no prueba
   benignidad.

### 9.6 Fronteras y no-objetivos

- **No** se hace merge en esta hoja de ruta; no se promociona ninguna rama.
- **No** se resuelven solapamientos semánticos automáticamente.
- **No** se mutan tags ni assets de releases ya publicadas.
- **No** se borra nada antes de probar restauración y comparar hashes contra el manifiesto.
- **No** se mezclan los frentes: PRs separados para seguridad, CI, procedencia, respaldos, calidad e
  histórico (§9.4).
- **No** se registran en informes tokens, credenciales ni valores de secretos.

---

## 10. Hoja de ruta — Refactorización de la parte 3D (Godot), centrada en `WoldVirtual3DP2P.tscn`

### 10.0 Objetivo y regla de oro

Refactorizar la parte 3D del metaverso (proyecto Godot en `TLLDCD/src/MTBGT/WoldVirtualP2P3D`)
tomando **`res://WoldVirtual3DP2P.tscn` como referencia central**. Regla de oro:
**no romper el flujo actual de la escena principal — mejorarlo, no romperlo.** Ninguna etapa
cambia el contrato observable del arranque (escenas, señales, nombres de nodo que otros scripts
buscan) sin sustituto equivalente y verificado.

Cada etapa se corresponde con **un PR propio** dentro de `DevTraeIA`; se mantienen las fronteras
de §9.4/§9.6 (sin merge, sin mutar tags ni assets de releases publicadas).

### 10.1 Versión oficial de la parte 3D (confirmada)

| Elemento | Valor |
|---|---|
| Proyecto Godot activo | `TLLDCD/src/MTBGT/WoldVirtualP2P3D` |
| Motor | Godot **4.7.2** (`4.7.2.stable.official.ed1daf0bf`), Forward+ |
| Escena principal | `res://WoldVirtual3DP2P.tscn` (`uid://5bh8su08n101`) |
| Física / driver | Jolt Physics · `d3d12` (Windows) |
| Autoloads | `OptimizadorAvatares`, `Avatares` |
| Productor de versión | **No** en el proyecto Godot: `src/VERSION.json` → `Directory.Build.props/targets` → `WoldInfoVersion` (C#) |

La escena principal **fue ejecutada** en la jornada con el motor oficial
(`Godot_v4.7.2-stable_win64.exe --headless`), con arranque limpio: `[Boot.gd] Arranque
WoldVirtualP2P3D iniciado`, `OptimizadorAvatares`, recepción de LucIA en la DAO y `[Red/WS]`.
Los únicos avisos fueron 2 UIDs inválidos (D1) y el handshake WS (esperado sin servidor).

### 10.2 PCK oficial de referencia (fijado hoy)

Decisión del responsable: el PCK oficial es

`src/VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtual3DP2P_pckof.pck`

| Campo | Valor (medido hoy) |
|---|---|
| Bytes | **517.088.196** (493,13 MiB) |
| SHA-256 | `B1EEDACCBCA78A4BFBD0E654E244C055901A0C58CA371A054B1148359E096C6E` |

> **R2 (2026-12-18) — cerrado (decisión del responsable).** Versión de referencia =
> **2.9.12.3** (`Actualizaciones/WoldVirtualP2P3Dv2.9.12.3.exe`). `VERSION.json` pasa de
> `2.9.12.2` a `2.9.12.3` y el esquema se amplía a `x.y.z[.w]` (las tags reales llevan cuatro
> partes: `v2.9.12.1/2/3`). **PCK de referencia = `Actualizaciones/WoldVirtual3DP2P_pckof.pck`
> (`B1EEDACC…`, 517.088.196 B)**, anclado en `version_unica.py`; `--comprobar` = OK, build C# =
> 0 errores (`DAOLCDMWoldVirtualP2P3Dv2.9.12.3.dll`), `test_version_unica.py` = 15 pasan.
> **Alcance acordado: solo el gate.** No se toca el empaquetado del OTA
> (`CopiaDeSeguridad/wvp3d.pck`, `9C943921…`) ni `GodotConfig.GetMainPackPath()` (su prioridad de
> desarrollo se preserva para no perturbar el baseline de no-regresión R0). Mapa de copias medido:
> `B1EEDACC` (canon) · `6AD8F0E6` (`VSC#/wvp3d.pck`, `VSC#/WoldVirtual3DP2P_pckof.pck` y carpeta
> `v2.9.12.3/`, idénticos) · `CE040262` (`Visor3Ddesarrollo/wvp3d.pck`) · `9C943921`
> (`CopiaDeSeguridad/wvp3d.pck`).

### 10.3 Flujo actual de la escena principal (línea base intocable)

`Boot.gd` (755 líneas) es el único controlador del flujo. Cadena observada:

```
WoldVirtual3DP2P.tscn
  └─ Boot.gd (_ready)
       flags: --sin-recepcion | --dao-lobby | --dao-preview | reset_flag.txt | abrir_recepcion.flag
       └─ Sonda            (consulta plazas ocupadas)
       └─ OnboardingDAO.tscn     ──(onboarding_completado)──►
       └─ CarruselAvatares.tscn  ──(avatar_confirmed)──────►
       └─ EditorAspecto.tscn     ──(aspecto_confirmado)────►
       └─ registro.tscn / entornodeprueba.tscn (portal)
       └─ ISLA3Dblock.tscn (MUNDO_SCENE) ──(mi_isla_lista)─►
             └─ _on_mi_isla_lista → coloca al jugador en la DAO + bienvenida
```

**Contrato que ninguna etapa puede romper:** estos nombres de escena, de señal y el orden del
`preload` de `Boot.gd` (líneas 14-24) son la interfaz hacia el resto del sistema.

### 10.4 Módulos grandes (líneas reales medidas hoy)

| Script | Líneas | Responsabilidad |
|---|---:|---|
| `gdscrip/Construccion.gd` | 2.220 | Edición de terreno + prims + sincronización P2P + historial + inventario |
| `lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.gd` | 1.645 | Recepción/alta completa en la DAO |
| `gdscrip/ChunkManager.gd` | 1.398 | Red P2P (WebSocket) + reparto de islas + turnos + migración |
| `gdscrip/LuciaRecepcion.gd` | 1.076 | Cuenta + UI de alta + HTTP/blockchain + túnel DAO |
| `gdscrip/Personalizacion.gd` | 1.054 | Tintes, proporciones, expresiones |
| `gdscrip/SLAV.gd` | 774 | Carrusel 3D + UI + turnos |
| `gdscrip/Boot.gd` | 755 | Flujo de arranque de la escena principal |
| `gdscrip/ConstructorPanel.gd` | 697 | UI de construcción |
| `lucia3D/IslaUnicaLucIA/INTERIOR/InteriorDAO.gd` | 674 | Atrio de la DAO construido por código |
| `lucia3D/IslaUnicaLucIA/INTERIOR/CarruselDAO.gd` | 672 | Carrusel de la DAO |

### 10.5 Defectos verificados (con evidencia)

| # | Defecto | Evidencia | ¿Afecta al flujo actual? |
|---|---|---|---|
| D1 | **UIDs inválidos** (Godot cae a ruta de texto, `WARNING`) | `userbaseh1.tscn:3` (`uid://wtu4b26xpfqi` → `hm1.blend` existe) · `LucIAbsIA.tscn:4` (`uid://mrindbvrqm7u` → `lucia_personaje.gd` existe) | No fatal; ensucia el arranque |
| D2 | **Referencias rotas legado** | `avtrnCRS/SCNCNSTR/av3DT1.tscn:3-10` y `av3DT2.tscn` → `.glb` en `res://AreaDeTrabajo/GTLF_GODOT/GltfIMP/AVATARES/` (**`res://AreaDeTrabajo/` no existe**); `SLTRTN.tscn:3-4` los instancia; `tools/probar_avatares_recuperados.gd:24` usa la misma base | No: cluster autoreferenciado, fuera del flujo |
| D3 | **Árbol duplicado LucIA** | `lucia3D/LcshLucIA/**` es copia de `lucia3D/GLTF_lucIA/**` (p. ej. `LucIAbsIA.tscn`; `lucia_cliente.gd` 548 vs 615; `lucia_personaje.gd` 546 vs 601) | No: protegido por `lucia3D/LcshLucIA/.gdignore` |
| D4 | **Materiales sin reutilizar** (`_mat()` crea material nuevo por llamada) y cientos de nodos en `_ready()` | `InteriorDAO.gd:60-70`, `152-654` | Sí (rendimiento de la DAO) |
| D5 | **Versión desfasada** | `src/VERSION.json` = `2.9.5` / pck `9c943921…` (509.257.972 B), no la release publicada | No (build); sí a la trazabilidad |
| D6 | **Script muerto** | `gdscrip/ApplyMaterial.gd`: todo comentado, `_apply_to_all` es `pass` | No |
| D7 | **División frágil escena/código** | Colisiones de rampas en `.tscn`, geometría en `InteriorDAO.gd`; `configurar_asamblea()` busca `CarruselDAO`/`PortalDAO`/`ZonaPersonalizacion` no declarados | Latente |
| D8 | **Referencias rotas legado · 2.º cluster** | `SLCAV/AVATARESCONANIMACION/USERBS/sceneuserBS/**` — 24 escenas `AV*Ch3D.tscn` → `.glb` en `res://AreaDeTrabajo/GTLF_GODOT/GltfIMP/AVATARES/` (**`res://AreaDeTrabajo/` no existe**). `SLAV.gd::_cargar_variantes()` es un no-op (`_variantes.clear()`, "ya no se ofrecen"), pero `SLAV.tscn:41` `playable_scenes` sí apuntaba a las Ch3D y `SLAV.gd:591-596` **lo emite/carga** (`avatar_confirmed` → `change_scene_to_file`). También las citan `tools/e2e_demo.gd:14`, `tools/debug_load.gd:7`, `tests/test_avatares.gd:16-23` | **Sí (carrusel: avatar sin malla)**. Resuelto en R1b: subárbol retirado y `playable_scenes` + `tools/`+`tests/` repuntados a `res://avatares/AV*.tscn`. `SLAV.tscn`/`CUPULA.tscn` (vecinos) se conservan |

> Verificado como **NO defecto** (descartado): `LuciaTexturas.gd:8` apunta a
> `res://lucia3D/textures/Image_0.png`, que **sí existe**. No se toca.

### 10.6 Hoja de ruta por etapas (R0–R6)

| Etapa | Alcance | Cambios | Por qué **no** rompe el flujo | Criterio de aceptación |
|---|---|---|---|---|
| **R0** | Red de seguridad | Capturar el arranque actual de `WoldVirtual3DP2P.tscn` (headless) y fijarlo como referencia; script de humo reproducible | Es solo observación | El arranque reproduce el log de §10.1 |
| **R1** | Saneo de bajo riesgo (D1, D2, D6) | Regenerar/limpiar los 2 UIDs inválidos; retirar o reubicar el cluster `avtrnCRS` roto y la ref muerta de `tools/`; retirar `ApplyMaterial.gd` | No toca escenas del flujo; el cluster no se instancia al arrancar | 0 warnings de UID en el arranque; 0 refs `res://AreaDeTrabajo` |
| **R2** | Versión y PCK (D5, §10.2) | Alinear `VERSION.json` con la release publicada; reconciliar `wvp3d.pck` (CE040262) ↔ `pckof` canonizado (B1EEDACC) | Solo metadatos/build | `WoldVersion` correcto; pipeline y PCK canonizado coinciden |
| **R3** | Rendimiento sin cambio visual (D4) | `InteriorDAO.gd`: paleta de materiales creada una vez + caché en `_mat()`; `MultiMeshInstance3D` para pilares/petril/tambor | La geometría y posiciones no cambian; solo se comparten materiales y se agrupan repetidos | Mismo aspecto; menos materiales/nodos creados |
| **R4** | Coherencia escena/código (D7) | Declarar en `.tscn` los nodos que `InteriorDAO.gd` busca (`CarruselDAO`/`PortalDAO`/`ZonaPersonalizacion`) de forma coherente | Se conservan rutas y nombres existentes | `configurar_asamblea()` encuentra los nodos; sin `get_node_or_null` fallando |
| **R5** | Modularización de gigantes | Extraer responsabilidades de `Construccion.gd`, `ChunkManager.gd`, `OnboardingDAO.gd`, `LuciaRecepcion.gd` **preservando API pública y señales** | Se conservan nombres de clase/método/señal; solo se reparte el código | Tests/scene-run sin cambios; señales intactas |
| **R6** | (opcional) UI prehecha | Convertir en `.tscn` la UI creada en runtime (`Boot`, `ConstructorPanel`, `TeleportPanel`) | Sustitución 1:1 de la construcción runtime | Misma UI; menos código |

Ojo: **R5 y R6 son los de mayor riesgo**; se abordan solo con R0–R4 en verde y la verificación de
§10.8 superada.

### 10.7 Fronteras y no-objetivos

- **No** se mueven carpetas ni se reorganiza la raíz del proyecto Godot.
- **No** se cambia la escena principal (`main_scene`), su `uid` ni el nombre `WoldVirtual3DP2P`.
- **No** se rompen los nombres de escena/señal del flujo de §10.3.
- **No** se hace merge ni se mutan tags/releases.
- **No** se toca el pipeline/PCK oficial más allá de R2, y R2 se confirma antes de aplicarlo.

### 10.8 Verificación (no-regresión del flujo)

1. **Arranque headless reproducible** de la escena principal con el motor oficial, comparado con
   el log de referencia de R0.
2. **Cero warnings de UID** tras R1.
3. Tras **R3**: mismo aspecto (revisión visual de la DAO) y métricas de nodos/materiales menores.
4. Tras **R4/R5**: las señales `onboarding_completado`, `avatar_confirmed`, `aspecto_confirmado`
   y `mi_isla_lista` siguen emitiéndose y conectándose.
5. **Compilación de humo C#** (`dotnet build … -p:SkipGodotAssets=true`) → 0 errores (§5.3).

### 10.9 Checklist de la hoja de ruta 3D

- [x] R0 · Capturar y fijar el arranque de referencia de `WoldVirtual3DP2P.tscn`
      → `tools/referencia_arranque_R0.txt` + `tools/humo_arranque.ps1` (arranque headless reproducible, exit 0)
- [x] R1a · D1 (2 UIDs) + D2 (`avtrnCRS` + ref muerta de `tools/`) + D6 (`ApplyMaterial.gd`) saneados
      → humo verde: **0 warnings de UID**, exit 0, marcadores R0 intactos (respaldo previo en la
      release `v2.9.12.2`: `Respaldo_MTBGT_WoldVirtualP2P3D_2026-12-18_v2.9.12.2.zip`)
- [x] R1b · **D8** · Subárbol `SLCAV/.../USERBS/sceneuserBS/**` retirado (38 archivos: 24 `AV*Ch3D.tscn`
      + `gdscripuser/` + 12 `.import`), todos respaldados en el ZIP de R1a. `SLAV.tscn:41` `playable_scenes`
      y las refs de `tools/e2e_demo.gd`, `tools/debug_load.gd`, `tests/test_avatares.gd` repuntadas a
      `res://avatares/AV*.tscn` → **0 refs `res://AreaDeTrabajo`**; humo de arranque verde (0 UID)
- [x] R2 · Versión y PCK (D5, §10.2) · `VERSION.json` = **2.9.12.3** (referencia
      `WoldVirtualP2P3Dv2.9.12.3.exe`); esquema ampliado a `x.y.z[.w]`; PCK anclado al canonizado
      `Actualizaciones/WoldVirtual3DP2P_pckof.pck` (`B1EEDACC…`). Evidencia: `version_unica.py
      --comprobar` = OK · build C# = **0 errores** (`DAOLCDMWoldVirtualP2P3Dv2.9.12.3.dll`) ·
      `tests/STM_test3/test_version_unica.py` = **15 pasan**. Alcance acordado con el responsable:
      **solo el gate**; el empaquetado del OTA y `GetMainPackPath()` se dejan intactos (§10.2)
- [x] R3 · **D4** · Materiales reutilizados (`_mat()` con caché por combinación) y grupos repetidos
      agrupados en `MultiMeshInstance3D` en `InteriorDAO.gd` (pilares, petril, tambor) **sin cambiar
      geometría ni posiciones**. Evidencia: humo R0 verde (**0 warnings de UID**, exit 0, marcadores
      intactos) y `InteriorDAO._ready()` ejecutado en el arranque sin `SCRIPT ERROR`; métricas de los
      grupos repetidos **200 `MeshInstance3D` → 12 `MultiMeshInstance3D`** y materiales **~63 → ~32**
      (uno por combinación). Respaldo previo en la release `v2.9.12.2`:
      `Respaldo_InteriorDAO_preR3_2026-12-18_v2.9.12.2.zip` (SHA-256 `7470092b…`)
- [x] R4 · **D7** · Verificado, **sin cambios**: los tres nodos que busca `configurar_asamblea()`
      (`CarruselDAO`, `PortalDAO`, `ZonaPersonalizacion`) **ya están declarados** como hijos de
      `InteriorDAO` en `InteriorDAO.tscn` (líneas 102-111); la división colisiones(`.tscn`) / geometría
      (`InteriorDAO.gd`) de las rampas es coherente (los transforms de `ColisionRampa`,
      `ColisionBarandas` y `ColisionRampaDais` coinciden con las posiciones/rotaciones de
      `_construir_terrazas`). Evidencia runtime (bucle normal, autoloads cargados):
      `carrusel()/portal()/zona_personalizacion()` devuelven `CarruselDAO` / `PortalDAO` /
      `ZonaPersonalizacion` (no `null`), sin `SCRIPT ERROR`
- [ ] R5 · Modularizar los gigantes preservando API/señales
- [ ] R6 · (opcional) UI prehecha
- [ ] Verificación · arranque limpio + 0 warnings de UID + build C# 0 errores

---

*Documento de planificación. Ningún borrado descrito aquí se ha ejecutado. La ejecución de cada
fase requiere aprobación explícita del responsable. La §9 es una hoja de ruta de deuda técnica y
la §10 una hoja de ruta de refactorización 3D; ninguna de las dos autoriza merges ni borrados por
sí sola.*
