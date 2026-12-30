# Mapa de línea base — DevChatGPTIA

Revisión de solo lectura de la rama `DevChatGPTIA` en `7c19644e` (30-11-2026).

## Versiones y procedencia

| Elemento | Estado observado | Ruta o evidencia |
|---|---|---|
| Última release publicada consultada | v2.9.6, publicada el 20-11-2026 en el commit `5cac5e9` | [Release v2.9.6](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/v2.9.6). Ese commit no es ancestro de `DevChatGPTIA`; no se debe atribuir esa release al código actual de la rama. |
| Rama de trabajo | `DevChatGPTIA`, HEAD `7c19644e`, merge del PR #148 | El HEAD contiene trabajo posterior/alternativo que la release no necesariamente incluye. |
| Visor WPF de desarrollo | Proyecto .NET 8 con módulos compartidos bajo `Visor3Ddesarrollo`; necesita parámetros/recursos locales para una distribución completa | `TLLDCD/src/VSC#/Visor3Ddesarrollo/HerraMientas/Visor3D.csproj`. La compilación UI aislada usa `SkipGodotAssets=true`. |
| Visor Linux | Proyecto Avalonia .NET 8, enlaza servicios comunes y recursos Godot/Linux | `TLLDCD/src/VSC#/Visor3Ddesarrollo/VisorLinux/VisorLinux.csproj`. |
| Pruebas unitarias C# | Proyecto xUnit existente, referencia al visor WPF | `TLLDCD/src/VSC#/Visor3Ddesarrollo/Tests/Visor3DTests.csproj`. |
| Mundo Godot integrado | Proyecto activo fijado por el gestor de rutas del entorno | `TLLDCD/src/MTBGT/WoldVirtualP2P3D/project.godot`; gestor en `.dev/modulos/rutas.py`. |
| Vista previa DAO 2.9.3 | Producto experimental separado: exporta `Visor/` y publica `Servidor/`; no equivale a la release 2.9.6 | `.dev/CS/scripts/Compilar_2.9.3.ps1`; su API declara `2.9.3-preview` en `TLLDCD/src/VSC#/Visor3Ddesarrollo/WoldVirtual3DP2P3D/Servidor/Program.cs`. README de esa carpeta lo identifica como independiente. |
| Snapshots/versiones | Referencias históricas para comparar; no son raíz de desarrollo por el mero hecho de contener código | `VSC#/Visor3Ddesarrollo/Actualizaciones/` y `WoldVirtual3DP2P3D/Desarrollo/HerraMientas` (este último csproj fija 2.8.4). |

## Python y frontera de artefactos

| Función | Ruta canónica |
|---|---|
| Intérprete privado exacto | `CONTRRF/RFC/CONTRUCCION/.dev/.python/python.exe` — comprobado localmente como Python 3.15.2 |
| Módulos del gestor | `CONTRRF/RFC/CONTRUCCION/.dev/modulos/` |
| Configuración pytest y VS Code | `.dev/pytest.ini`, `.dev/.vscode/`; abrir VS Code con `.dev` como workspace |
| Bytecode, cachés y temporales | `.dev/pycache/`, `.dev/.pytest_cache/`, `.dev/.ruff_cache/`, `.dev/tmp/` |
| Entorno de respaldo | `.dev/venv/`; su intérprete local también informa Python 3.15.2, pero `.dev/.python` es prioritario y el gestor bloquea versiones distintas |
| Código/pruebas Python | `TLLDCD/src/`; las dependencias declaradas por el paquete están en `STM_HRTS/utils/add_utils/pyproject.toml` |
| Config pytest duplicada encontrada | `TLLDCD/src/STM_HRTS/utils/add_utils/pytest.ini`; debe consolidarse con `.dev/pytest.ini` y dejar de ser usada |

La carpeta `.dev/.github/workflows/` conserva las fuentes editables de CI. Por petición del usuario se elimina `/.github` de la raíz y el módulo `.dev/modulos/github_actions.py` fija la ubicación y la consulta desde `gestor_entorno.py`. GitHub Actions solo descubre workflows bajo `/.github/workflows`, por lo que la automatización remota permanece inactiva mientras no se habilite esa ubicación.

La clase `GestorRutas` de `.dev/modulos/rutas.py` es la fuente canónica para resolver las rutas del runtime, herramientas y proyectos; `RUTAS` es su instancia compartida. Los aliases de módulo conservan compatibilidad temporal con los componentes existentes.

## Decisiones para el trabajo que sigue

1. Tratar v2.9.6 como release externa publicada y `DevChatGPTIA` como rama no alineada con ese tag.
2. Mantener la vista previa DAO 2.9.3 como experimento independiente; no mezclar sus rutas con el pipeline del visor WPF.
3. Usar `.dev/.python/python.exe` (3.15.2) localmente y `.dev` para cachés/configuración/temporales. En CI se selecciona la misma versión exacta en el runner y se dirige el bytecode a `.dev/pycache`.
4. Mantener una única configuración pytest en `.dev`; quitar la copia bajo el código fuente después de actualizar todos sus consumidores.
