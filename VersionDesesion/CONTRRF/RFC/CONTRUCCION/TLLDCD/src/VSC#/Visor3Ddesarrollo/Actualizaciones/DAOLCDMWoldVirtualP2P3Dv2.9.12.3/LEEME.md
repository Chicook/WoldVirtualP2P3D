# Vista previa del visor WoldVirtual P2P 3D v2.9.12.3

**Visor:** `WoldVirtualP2P3Dv2.9.12.3.exe` (single-file, Windows x64, autocontenido)
**SHA-256:** `40b3f622a47141e65086b38853d6c3c084cdc4b429b77f78e2f2dfa59c3763df`

**Mundo:** `WoldVirtual3DP2P_pckof.pck`
**SHA-256:** `b1eedaccbca78a4bfbd0e654e244c055901a0c58ca371a054b1148359e096c6e`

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
