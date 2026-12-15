# Vista previa del visor WoldVirtual P2P 3D v2.9.12.3

**Visor:** `WoldVirtualP2P3Dv2.9.12.3.exe` (single-file, Windows x64, autocontenido)
**SHA-256:** `f5c3d626217de7a4d33ca62a90659d717196919af0fca329c07a43a73bc496bb`

**Mundo:** `WoldVirtual3DP2P_pckof.pck`
**SHA-256:** `6ad8f0e6a5c3d83564f491cb9c50465d5e7f9d483c1c0a0045ba81584ddd4a8c`

## Como probarlo

1. Doble clic en `ABRIR_VISTA_3D.ps1` (o `.\ABRIR_VISTA_3D.ps1` en PowerShell).
2. El lanzador verifica ambas huellas y solo entonces arranca el visor.
3. Si una huella no coincide, se cancela: nunca se arranca una mezcla sin verificar.

## Que lleva esta version

- Todo el blindaje transversal de la jornada del 2026-12-15 (credenciales de sesion,
  limites de entrada, rutas confinadas, cabeceras de seguridad, auditoria).
- Cierre de la escalada de privilegio del portal: la credencial publica ya no
  revela el enlace de invitacion de sesion.
- Path traversal de la frontera zero-trust corregido (el self-test paso de 23/25 a 25/25).
- Visor Linux reparado (el .csproj no incluia los modulos del blindaje).
- Extraccion del runtime robusta: reutiliza el runtime valido, extrae de forma
  aislada y sobrevive a un runtime bloqueado por otro proceso.
- Mundo re-exportado desde esta rama con el motor Godot 4.7.2.

## English

Preview of the WoldVirtual P2P 3D v2.9.12.1 viewer.

Run `ABRIR_VISTA_3D.ps1`: it verifies the SHA-256 of the executable and of the
world (PCK) before starting, and cancels if either fingerprint does not match.
