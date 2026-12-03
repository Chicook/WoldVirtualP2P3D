# Wold Virtual P2P 3D — Hoja de ruta de desarrollo (versión detallada)

> **Documento derivado:** redacto a partir del plan de desarrollo elaborado sobre la rama `DevOpenCodeIA` para el directorio de trabajo `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src`.
> **Fecha:** 2026-12-02.
> **Rama analizada:** `DevOpenCodeIA` (HEAD `910b667b` — «Merge branch 'DevDAO' into DevOpenCodeIA»).
> **Ámbito:** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src`.
> **Formato:** redacción detallada de la hoja de ruta. No sustituye a los planes previos del taller (`STM_DOC/Desarrollo/README_DESARROLLO.md`, `README_PLAN_DE_DESARROLLO.md`); se toma como variante operativa sobre el estado detectado en esta rama.

---

## 1. Resumen del análisis (redactado a partir del plan)

### 1.1 Qué se analizó

En la rama `DevOpenCodeIA` se analizó el árbol fuente:

- `src/VSC#/Visor3Ddesarrollo/…` — visión WPF (`HerraMientas/`), visor Linux/Avalonia (`VisorLinux/`), servicios, chat, red P2P, seguridad, actualización, IPC, carga volátil.
- `src/VSC#/WoldVirtual3DP2P3D/Servidor/…` — servidor ASP.NET minimal API (blockchain, DAO, túneles, IPC).
- `src/VSC#/Tests/…` — proyecto xUnit hermano (`Visor3DTests`).
- Ficheros de soporte: Python (`webnodo`, `STM_*`), GDScript (`MTBGT/…`, `LC_STM/…`, `lucia3D/`), escenas y recursos Godot.

### 1.2 Estado detectado en esta rama

- Rama activa y actualizada con `origin/DevOpenCodeIA`; árbol de trabajo limpio.
- Versión del visor WPF: **2.9.5** (`HerraMientas/Visor3D.csproj:24-30`).
- Versión del servidor: **2.9.3-preview** (`WoldVirtual3DP2P3D/Servidor/Program.cs:22,30`).
- Último commit relevante: **merge de `DevDAO` en `DevOpenCodeIA`** (`910b667b`).

---

## 2. Mapa del código fuente (según el plan)

| Zona | Contenido | Estado en el plan |
|---|---|---|
| `HerraMientas/` | App WPF principal: MainWindow (4.422 líneas), diálogos, orquestación. | ❗ **God class en progreso** |
| `VisorLinux/` | Cliente Linux/Avalonia: Ventanas parciales. | 🟡 Separado del exe WPF |
| `RedP2P/` + `p2pipfsCS/` | Nodo P2P, túneles, webnodo, IPFS, port finders. | 🟡 Túneles y peers |
| `Seguridad/` | Cuentas, BIP39, hash, sesión única, SMTPLC, ZeroTrust, TPM. | 🟡 Stub IPC pendiente |
| `Services/` | Self-tests, servidores oficiales, WebNodo, logs. | 🟡 Cobertura en crecimiento |
| `Chat/` | Chat texto/voz/webcam, relay, amigos. | 🟡 Funcional |
| `STM_actualizar/` | UpdateChecker, UpdateDownloader, UpdateApplier. | 🟡 Fail-closed en curso |
| `CargaVolatil/` | Paquete volátil (mundo + LucIA). | 🟢 Diseño correcto |
| `WoldVirtual3DP2P3D/Servidor/` | Servidor blockchain/DAO/túnel/IPC por archivos. | 🟡 Versión 2.9.3-preview |
| `Tests/` | xUnit (`Visor3DTests`): PasswordHasher, UpdateChecker, WebNodoRelease. | 🟡 Mínimo |
| `webnodo/` (Python) | Portal de descarga y conexión. | 🟡 |
| `MTBGT/`, `LC_STM/`, `lucia3D/` (GDScript/Python) | Mundo, red neuronal, LucIA 3D. | 🟡 |

---

## 3. Hallazgos detectados (priorizados según el plan)

### 3.1 Bloqueos P0

1. **God class en `HerraMientas/MainWindow.xaml.cs` (4.422 líneas).**
   - Mezcla UI, P2P, chat, túneles, updates, IPC, sesión, construcción Godot.
   - Acción: extraer controladores por dominio; `MainWindow` pasa a composición y wiring.

2. **`async void` fuera de eventos UI.**
   - Ejemplos: `IniciarP2P(string user)` (`MainWindow.xaml.cs:2287`), `EntrarAlMetaverso()` (`:823`), `UsarConstruccionEnIsla()` (`:1179`) — algunos con estado que deben pasar por dispatcher.
   - Riesgo: excepción no controlada puede tumbar el proceso.

3. **Stub de autorización en IPC.**
   - `Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs:490-508` — `ProcesarOperacion` devuelve eco (`Ok = true`) y tiene `TODO: Integrar con MotorAutorizacion`.
   - Riesgo: operación sensible operada sin autorización real. Bloqueo de diseño hasta decidir D5/D8 y política de denegación por defecto.

### 3.2 Deuda de robustez y mantenibilidad (P1)

4. **607 bloques `catch { }` vacíos** detectados en el código activo.
5. **14 archivos activos crean `new HttpClient`** (UpdateChecker ya usa singleton — buen patrón de referencia).
6. **27 usos de `Thread.Sleep`** en código activo.
7. **Duplicación interna** de módulos/servicios en `src/` (p.ej. WebNodo, Python, chat) y presencia de snapshots pesados (`bin/`, `obj/`, `.exe/.pdb`) dentro del árbol fuente.

### 3.3 Deuda de producto y release (P2)

8. **Deriva de versión:** visor 2.9.5 vs servidor 2.9.3-preview.
9. **Cobertura de tests mínima** (4 proyectos/3 clases de xUnit activas).
10. **Observabilidad inconsistente** (`Debug.WriteLine`, `Console.WriteLine` sin catálogo).

---

## 4. Hoja de ruta detallada propuesta (redacta a partir del plan)

### Fase 0 — Baseline y seguridad (1-2 días)

**Objetivo:** volver el árbol a estado verificable y decidir la vía del stub IPC.

| # | Tarea | Resultado esperado | Evidencia |
|---|---|---|---|
| 0.1 | Inventario de «fuente activa» vs «snapshot/artefacto» | Matriz clara de duplicados | Documento |
| 0.2 | Baseline de build/tests en máquina local | Build + `dotnet test` + pytest + `STM_DEF escanear` documentados | Logs |
| 0.3 | Decidir cerrar o desactivar `IpcCanalSeguro.ProcesarOperacion` | Decisión D1 (retirar/aislar el canal) | Registro |

### Fase 1 — Estabilización rápida (3-5 días)

1. Eliminar `async void` no-handler → `Task` + try/catch en borde UI.
2. Centralizar `HttpClient` (singleton nombrados / factory).
3. Reemplazar `catch {}` por captura de excepción + log en módulos críticos (OTA, red, extracción, seguridad).
4. Sustituir `Thread.Sleep` por `await Task.Delay`.

**Criterio de salida:** cero `async void` no-evento en activo; cero `new HttpClient` en módulos tocados; sin `catch {}` en críticos.

### Fase 2 — Refactor de arquitectura (1-2 semanas)

1. Partir de `MainWindow.xaml.cs` por controladores/servicios (sesión, P2P, chat, update, webnodo).
2. Introducir interfaces de contrato interno para P2P, chat, update, webnodo, sesión.
3. Mover lógica a servicios; UI queda como composición.
4. Añadir tests por controlador extraído.

**Criterio de salida:** `MainWindow.xaml.cs` por debajo del objetivo orientativo (~800 líneas); build/tests verdes.

### Fase 3 — Higiene de repo y release (2-4 días)

1. Política para `Actualizaciones/`: fuera de `src` o excepción documentada.
2. Unificar `webnodo` en fuente única; test de paridad de recurso embebido.
3. Alinear versiones (visor, servidor, health endpoint, docs).
4. Limpiar artefactos generados del árbol fuente.

### Fase 4 — Cobertura y endurecimiento (continuo)

1. Tests para IPC auth, update selection, tunnel fallback, sesión única, webnodo release.
2. CI Windows: build + test + análisis estático (reglas para `async void`, `catch {}`, `new HttpClient`).
3. Observabilidad: log estructurado y catálogo de errores.

---

## 5. Backlog inicial ordenado (desde el plan)

| ID | Prioridad | Tarea | Archivos iniciales | Criterio de aceptación |
|---|---|---|---|---|
| R-01 | P0 | Auditar y cerrar stub IPC (`ProcesarOperacion`) | `Seguridad/SeguridadSesionUnica/IpcCanalSeguro.cs` | Auth real o canal declarado inactivo; test negativo/positivo |
| R-02 | P0 | Eliminar `async void` no-handler | `HerraMientas/MainWindow.xaml.cs`, `VisorLinux/Vistas/VentanaPrincipal.*.cs` | Sin `async void` no-evento en activo |
| R-03 | P1 | `HttpClient` centralizado | `STM_actualizar/*`, `Services/*`, `p2pipfsCS/*`, `Seguridad/SMTPLC/*` | Clientes reutilizados y configurados |
| R-04 | P1 | Capturas vacías en críticos | Módulos P2P/update/webnodo/seguridad | Sin `catch {}` en críticos |
| R-05 | P1 | Partir `MainWindow` | `HerraMientas/MainWindow.xaml.cs` | Responsabilidades extraídas, build/test OK |
| R-06 | P2 | Unificar webnodo | `webnodo/*`, `WoldVirtual3DP2P3D/webnodo/*`, `HerraMientas/Visor3D.csproj` | Una fuente, paridad validada |
| R-07 | P2 | Alinear versión/docs | `Visor3D.csproj`, `Servidor/Program.cs`, READMEs | Versión coherente en binario/API/docs |
| R-08 | P2 | Ampliar tests | `Tests/*` | Cobertura de flujos críticos añadida |

---

## 6. Verificación recomendada al implementar

```powershell
# Build
dotnet build ...\HerraMientas\Visor3D.csproj -c Release
dotnet build ...\WoldVirtual3DP2P3D\Servidor\WoldVirtual.Servidor.csproj -c Release
dotnet build ...\Tests\Visor3DTests.csproj -c Release

# Tests
dotnet test ...\Tests\Visor3DTests.csproj -c Release

# Guardrails de patrones
git grep -n "async void" -- "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo"
git grep -n "new HttpClient" -- "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo"
git grep -n "catch { }" -- "VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo"
```

---

## 7. Decisiones tomadas (registradas durante la implementación)

1. **D1 · `Actualizaciones/`:** se conserva como histórico dentro de `src` (no se toca). Se añadió `Actualizaciones/README.md` explicando qué es y que lo recomendado a futuro es moverla fuera de `src` y excluirla del guardrail de patrones. Queda fuera de los inventarios de deuda (`catch {}`, etc.).
2. **D2 · Prioridad:** se ejecutaron primero los P0/P1 (stub IPC, `async void`, `HttpClient`, capturas, `Thread.Sleep`) y después el refactor de `MainWindow` (R-05). Ambas vertientes completadas en esta rama.
3. **D3 · Rol del servidor:** conviven. El servidor externo `WoldVirtual3DP2P3D/Servidor` (ASP.NET 2.9.5) es la dirección de desarrollo/despliegue y pruebas de la cadena; el servidor embebido en el visor WPF es el fallback local del visor publicado. Documentado en `WoldVirtual3DP2P3D/README.md`.
4. **D4 · Guardrails y CI:** no se crea `.github/workflows/` en la raíz. Los guardrails de patrones (`async void`, `catch {}`, `new HttpClient`) y la configuración de build/tests quedan centralizados en `VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev` (entorno de desarrollo canónico), que no debe salir de esa ubicación.

---

## 8. Conclusión redactada

La rama `DevOpenCodeIA` contiene un visor funcional en desarrollo (2.9.5), pero con deuda estructural y de robustez (God class, `async void`, stub IPC, capturas vacías, duplicación) y con deriva de versión entre paquetes. La hoja de ruta prioriza **seguridad y estabilidad** (stub IPC, async/await, capturas, HttpClient) antes de cualquier refactor de arquitectura (Fase 2).
