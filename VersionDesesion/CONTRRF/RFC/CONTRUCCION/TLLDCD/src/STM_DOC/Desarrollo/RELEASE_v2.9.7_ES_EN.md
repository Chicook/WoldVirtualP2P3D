# WoldVirtualP2P3D v2.9.7 — 2026-12-11

## Español

### Novedades

- **Ventana inicial con el logo oficial y botón «Empezar»**: al pulsarlo continúa el flujo normal del visor.
- **Logotipo integrado** en la ventana y como icono del ejecutable.
- **Voz de LucIA restaurada**: se usa su propia síntesis (`voz_lucia.py`: gTTS es-ES + DSP 1.16x y *fallback* OneCore), con búsqueda del Python del runtime y temporal escribible.
- **HUD del mundo**: letrero de isla redimensionado bajo la barra, panel de explorador/construcción en el mismo lado y botón **Construcción (B)** junto a **Conectar DAO**.
- **Registro de sesiones P2P**: nonce obligatorio, IDs opacos, secreto de sesión para latido/baja, época persistente y endpoint configurable (`WVP_REGISTRO_URL`).
- **Corrección DAO**: el bucle IPC del visor arranca al abrir la ventana; el alta de la DAO ya no espera 15 s ni muestra «servidor modular no respondió».
- **Herramientas y seguridad**: gate de merge (`verificar-merge`), guard de `session.py`/`opencode/init`, cobertura por paquete, higiene de raíz y compilación confinada en `.dev/build`.

### Instalación

1. Descarga `WoldVirtualP2P3Dv2.9.7.exe`.
2. Ejecútalo y deja que prepare el mundo la primera vez (extrae ~1,2 GB en `%LOCALAPPDATA%`).
3. Pulsa **Empezar**.

### Verificación

- `VERSION.json` 2.9.7, motor 4.7.2, PCK anclado.
- PCK: `a749b3f8f4080f5b6d5cfad8dbfa1dd0ca8e87450fcc8743b19561ddb47c63aa` · 517 081 764 B.
- Ejecutable: SHA-256 `cbcc02a270ce3eb7b0372ddb7a2ed5f514fc97e5c6c4c46b649001eab08d0de8`.
- `version_unica --comprobar` → OK; `verificar-pck` → OK.

### Limitaciones conocidas

- El registro P2P compartido requiere desplegar un host común; `127.0.0.1:8765` es solo para desarrollo.
- La CI raíz sigue pendiente de un token con scope `workflow`.
- La unión de sesiones privadas requiere la invitación; las sesiones abiertas muestran solo la URL.

---

## English

### What's new

- **Startup window with the official logo and an «Empezar» (Start) button** that continues into the normal viewer flow.
- **Logo integrated** in the window and as the executable icon.
- **LucIA voice restored** using its own synthesis (`voz_lucia.py`: gTTS es-ES + 1.16x DSP and OneCore fallback), with runtime Python discovery and a writable temp dir.
- **World HUD**: island sign resized below the toolbar, explorer/construction panel on the same side, and **Construcción (B)** next to **Conectar DAO**.
- **P2P session registry**: mandatory nonce, opaque IDs, per-session secret for heartbeat/delete, persistent epoch and configurable endpoint (`WVP_REGISTRO_URL`).
- **DAO fix**: the viewer IPC loop now starts with the main window; DAO onboarding no longer waits 15 s for a non-responsive modular server.
- **Tooling and security**: merge gate (`verificar-merge`), `session.py`/`opencode/init` guard, per-package coverage, root hygiene and confined builds under `.dev/build`.

### Install

1. Download `WoldVirtualP2P3Dv2.9.7.exe`.
2. Run it and let it prepare the world on first launch (~1.2 GB extracted to `%LOCALAPPDATA%`).
3. Press **Empezar**.

### Verification

- `VERSION.json` 2.9.7, engine 4.7.2, PCK anchored.
- PCK: `a749b3f8f4080f5b6d5cfad8dbfa1dd0ca8e87450fcc8743b19561ddb47c63aa` · 517,081,764 B.
- Executable: SHA-256 `cbcc02a270ce3eb7b0372ddb7a2ed5f514fc97e5c6c4c46b649001eab08d0de8`.
- `version_unica --comprobar` → OK; `verificar-pck` → OK.

### Known limitations

- The shared P2P registry needs a deployed common host; `127.0.0.1:8765` is dev-only.
- Root CI still depends on a token with `workflow` scope.
- Private session joining requires the invitation; open sessions expose only the URL.
