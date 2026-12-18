## DAOLCDMWoldVirtualP2P3Dv2.9.6

Actualización del visor del 20 de noviembre de 2026, preparada para probar la conexión de la DAO entre usuarios.

### Cambios
- Conexión P2P interna con Lucía como receptora/punto de encuentro de la sesión.
- Se conserva una única Lucía y una única DAO; los usuarios y sus islas se incorporan alrededor de ese espacio.
- Reconexión y diagnóstico del túnel WebNodo/Cloudflare, con el control de reinicio dentro de **Secciones**.
- Blockchain local integrada en el flujo de registro y consulta de salud.
- Chat y acceso al diagnóstico/log agrupados en **Secciones**; WebNodo junto al menú.
- Vista previa empaquetada desde el proyecto Godot actual y su escena principal `res://WoldVirtual3DP2P.tscn`.

### Prueba comunitaria solicitada
La compilación y exportación del paquete se completaron. Aún falta validar la conexión entre dos equipos distintos y confirmar que los usuarios se ven y se mantienen conectados. Se publica para esa prueba, no como garantía de estabilidad de red.

### Incidencias conocidas
- Cloudflare puede fallar si el equipo no resuelve `api.trycloudflare.com`; comprobar DNS/conectividad y usar **Secciones → Reiniciar conexión**.
- La exportación Godot todavía informa UID duplicados de recursos y una carpeta con otro `project.godot` que se omite.
- La compilación conserva una advertencia C# nullable en `SeguridadSelfTest.cs:248`.

**Archivo:** `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` (Windows x64, autónomo)  
**Tamaño:** 741.162.903 bytes  
**SHA-256:** `D0EE2D0F802A56A12855D7780C1BEB77AA11E7D2E7F9D17B7D93993A7DD99640`
