# Avances y pendientes de DevDAO — 10 de diciembre de 2026

**Rama:** `DevDAO`
**Punto de partida:** `a9ec0e1`
**Estado de integración:** sin merge; el trabajo se prepara para revisión en esta rama.

## Desarrollo realizado hoy

- **Herramientas `.dev`:** se endureció la exportación/centralización de workflows para detectar divergencias, conservar archivos existentes e informar obsoletos sin sobrescritura silenciosa. `.dev/gestor_entorno.py` sigue siendo el punto de entrada, con sus módulos bajo `.dev/modulos/`.
- **Persistencia del mundo:** se añadieron `WorldStore`, validación de manifiestos/snapshots firmados, una fachada para escritura/restauración y control de ciclo de vida mediante leases, presencia deduplicada y snapshots horarios/finales.
- **Presencia y seguridad:** `mainLCSTM.py` exige adaptadores explícitos de firma PoP y ACL antes de admitir presencia o persistencia; si faltan, rechaza la operación.
- **Túneles/visor:** se añadieron comprobaciones del servicio HTTP, manejo de puertos/slots y registro de procesos para evitar publicar un endpoint que no responde o detener el proceso equivocado. La conectividad real de túneles no se verificó.
- **Isla 3D:** en `src/MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd`, el terreno de cada jugador ahora se instancia desde el GLTF limpio; conserva el transform de la plantilla y recupera las colisiones. La entrada DAO → portal → isla permanece intacta. Si falla la instancia, se libera el índice y se registra el error.
- **Vista previa:** se generó `wvp3d_v2.9.7_preview.pck` desde el proyecto fuente, manteniendo el nombre de aplicación de vista previa para aislar `user://`. El PCK base 2.9.6 se conserva sin cambios. No se compiló el `.exe` del visor.

## Verificaciones realizadas

- La exportación de datos Godot terminó con código 0 y creó el PCK de vista previa.
- El PCK inicia la escena de recepción DAO. Con un perfil temporal aislado y `--sin-recepcion`, el registro mostró `Generando isla 0` y `Isla 0 preparada`.
- `git diff --check` y `git diff --cached --check` se verificaron sin errores antes del commit.
- La prueba anterior verifica la instanciación en modo headless; queda pendiente confirmar visualmente el cruce del portal y la isla visible en la ventana.

## Pendientes

### Visor y flujo DAO → portal → isla

1. Abrir la vista previa con `ABRIR_VISTA_3D.ps1`, entrar por la DAO, cruzar el portal y confirmar visualmente terreno, avatar y cámara en la isla.
2. Revisar el log de esa transición para verificar la señal `mi_isla_lista`, el índice asignado y la posición/cámara. No omitir el recorrido normal al validar.
3. Si la escena real sigue fallando, conservar el log de Godot y corregir el punto concreto de la transición; el PCK de vista previa no sustituye al ejecutable de distribución.
4. Antes de una futura compilación, comprobar avatares, LucIA 3D, registro de cuenta y persistencia de isla. No ejecutar reinicio/limpieza de cuenta como parte de la actualización.

### DevDAO y operación

1. Integrar adaptadores productivos C#–Python para emisión/verificación PoP, ACL autoritativa, trust store, rotación y revocación de claves. No habilitar persistencia de producción mientras falten.
2. Sustituir `InMemoryReplayCache` y leases locales por almacenamiento compartido con fencing/epoch antes de multiwriter o alta disponibilidad.
3. Conectar `WorldStore` solo detrás de la fachada autorizada; definir política de conflicto, secuencia causal, tamaño máximo de payload y retención mediante decisión versionada.
4. Probar restauración, backups horario/final, expiración de leases, reinicio de proceso y operación offline con datos reales de prueba aislados.
5. Validar protocolo y listener de cada túnel, WebSocket de visor, Quick Tunnel, reconexión y cierre idempotente en LAN y entre equipos. No asumir que un endpoint HTTP sirve como relay TCP.
6. Publicar/validar workflows de CI en el formato que GitHub Actions descubre; revisar los resultados remotos desde el commit de esta rama. En este trabajo no se lanzó CI remoto.
7. Resolver los elementos marcados `[NO VERIFICADO]` en el plan de consolidación; los checks y cifras reportados por otras ramas no se consideran evidencia local.
8. Repetir suites Python, `py_compile`, build/xUnit C# y pruebas de red/E2E en un entorno con runtimes soportados; registrar versión de SDK, logs y resultados reproducibles.
9. Excluir del control de versiones los residuos de ejecución `.dev/pytest-tmp/` y `.dev/dotnet-cli-home/`; conservar y revisar los fuentes/pruebas nuevos del trabajo.

## Alcance de rama

El commit y el push solicitados deben actualizar únicamente `DevDAO`. No se hará merge, rebase ni incorporación de otra rama. Los artefactos temporales de diagnóstico y las cachés de pruebas no deben entrar en el commit.
