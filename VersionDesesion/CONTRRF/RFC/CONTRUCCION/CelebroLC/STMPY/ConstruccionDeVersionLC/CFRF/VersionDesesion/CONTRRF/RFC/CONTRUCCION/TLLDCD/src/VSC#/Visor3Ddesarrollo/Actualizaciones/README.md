# `Actualizaciones/` — snapshots de release (histórico)

> **Estado:** se conserva tal cual. No se modifica ni se borra; ver
> [Recomendación](#recomendación) al final.

## Qué es

Carpeta dentro del árbol fuente `src` que guarda snapshots de distribución
versionados (2.8.5 … 2.9.4). Cada subcarpeta replica el árbol de la aplicación
de esa versión: `gdscrip/`, `ISLA3D/`, `RedP2P/`, `webnodo/`, lanzadores
(`Iniciar_Lucia_Visor.ps1`, `Lanzar_VistaPrevia.bat`) y notas de cambios.

## Para qué se usa

- **Referencia histórica** de cada release publicada.
- El lanzador `WoldVirtual3DP2P3D/Iniciar_Lucia_Visor.ps1` localiza el árbol
  activo incluso cuando viaja dentro de `Actualizaciones/<versión>` junto al
  ejecutable, por lo que estas carpetas se consideran parte de la distribución.

## Contenido actual

| Entrada | Tipo |
|---|---|
| `LCDMWoldVirtualP2P3Dv2.8.5/` | snapshot de release |
| `LCDMWoldVirtualP2P3Dv2.8.6/` | snapshot de release |
| `DAOLCDMWoldVirtualP2P3Dv2.8.7/` | snapshot de release |
| `DAOLCDMWoldVirtualP2P3Dv2.9.3/` | snapshot de release |
| `DAOLCDMWoldVirtualP2P3Dv2.9.4/` | snapshot de release |
| `DAOLCDMWoldVirtualP2P3Dv2.9.4.zip` | paquete comprimido de release |

## Recomendación

- **No usar estas carpetas como base de cambios.** La fuente canónica del
  código es el árbol de trabajo (p. ej. `HerraMientas/`, `webnodo/`,
  `VisorLinux/`). Los cambios se hacen ahí y se publican con su versión.
- **No tocar a mano** los binarios ni las carpetas de cada versión: son
  artefactos de distribución versionados y algunos lanzadores los referencian.
- A futuro, **mover esta carpeta fuera de `src`** (p. ej. a un directorio de
  `release/` o `archivo/` de distribución) y dejarla **fuera del guardrail de
  patrones** (`async void`, `catch {}`, `new HttpClient`) y fuera de la
  compilación, salvo que se documente la excepción.
- Mientras no se mueva, excluirla de los guardrails de patrones y del análisis
  de deuda técnica (ya se excluye en los inventarios de `catch {}`).
