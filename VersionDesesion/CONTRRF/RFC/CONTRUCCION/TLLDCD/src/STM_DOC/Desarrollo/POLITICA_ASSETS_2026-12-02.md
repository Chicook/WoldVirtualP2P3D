# Política de assets y tamaño del repositorio (F5-07)

**Fecha:** 2026-12-02 · **Estado:** propuesta para decisión del propietario.

## Medición

| Dato | Valor |
|---|---|
| Binarios versionados (png/jpg/glb/gltf/blend/zip/exe/dll/pck) | 357 |
| Fichero mayor versionado | PNG de 26,7 MB (`IslaUnicaLucIA_ISLA3DCHUNK_rocky_terrain_02_diff_4k.png`) |
| Remoto declarado por GitHub | ~372.802 KB (~364 MB) |
| `.git` local | 9,1 GB (objetos históricos y artefactos) |
| LFS en `.gitattributes` | **no configurado** |

## Opciones

| Opción | Ventaja | Coste |
|---|---|---|
| **A. Git LFS** para binarios > 5 MB | Clona rápido; el repo deja de crecer con cada reexport | Requiere `git lfs` en cada máquina y CI; reescribir o migrar historial |
| **B. Sacar assets del repo** (release/almacenamiento externo + descarga verificada) | Repo pequeño y auditable | Cambia el flujo de build y el PCK; requiere pipeline de descarga |
| **C. Aceptar el peso con umbral escrito** | Cero cambios técnicos | Cada reexport suma; clones lentos; GitHub limita 100 MB por fichero |

## Recomendación

1. **Corto plazo (sin reescribir historial):** aceptar el peso actual y prohibir nuevos binarios > 5 MB en el repo; los assets nuevos van a release o LFS.
2. **Medio plazo:** migrar a LFS los binarios > 5 MB cuando se planifique una ventana de reescritura (afecta a todos los clones).
3. **Nunca** volver a versionar `*.pck`, `.zip` de motor o builds (`bin/`, `obj/`): ya están en `.gitignore`.

## Regla operativa propuesta

- `> 5 MB` y no es fuente editable (`.blend`/`.gltf` sí pueden serlo): **fuera del repo** o LFS.
- Texturas 4K de trabajo: se guardan localmente para exportar; al repo solo la versión usada por el PCK.
- Cada release registra `pck_sha256` y `pck_bytes` en `VERSION.json` (F5-04).
