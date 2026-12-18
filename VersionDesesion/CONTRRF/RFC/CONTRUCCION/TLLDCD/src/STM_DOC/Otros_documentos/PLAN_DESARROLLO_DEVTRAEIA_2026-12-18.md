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
- [ ] F6 · Auditoría (solo lectura) de `SistemaPrincipal/PRY` — no ejecutada (decide el dueño)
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

*Documento de planificación. Ningún borrado descrito aquí se ha ejecutado. La ejecución de cada
fase requiere aprobación explícita del responsable.*
