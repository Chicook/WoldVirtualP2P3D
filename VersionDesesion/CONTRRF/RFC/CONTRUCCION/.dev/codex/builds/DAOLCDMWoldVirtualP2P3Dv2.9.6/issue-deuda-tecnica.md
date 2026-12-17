## Contexto

La actualización v2.9.6 integra cambios en la conexión P2P de la DAO, reconexión del túnel WebNodo/Cloudflare, blockchain local para el registro y organización del visor. La escena empaquetada es `res://WoldVirtual3DP2P.tscn` y el diseño debe mantener una sola Lucía y una sola DAO, con usuarios e islas alrededor.

La build C# y la exportación del PCK terminaron. Todavía no se ha completado una prueba de extremo a extremo entre dos ordenadores independientes.

## Deuda técnica pendiente

1. **Prueba P2P entre equipos reales.** Verificar conexión desde dos redes, visibilidad mutua, identidad/presencia, movimiento entre DAO e islas y que no aparezcan una segunda Lucía o DAO.
2. **Túneles y DNS.** Probar Cloudflare con DNS real, desconexión y recuperación; evitar estado “online” si no existe un endpoint utilizable; comprobar que el botón de reinicio cancela/reemplaza correctamente la sesión anterior.
3. **Blockchain local y alta.** Probar el alta con ledger activo, ledger detenido, puerto 8545 ocupado y reinicio del proceso; documentar la respuesta que ve el usuario cuando el ledger no está disponible.
4. **Paquete distribuido.** Ejecutar la v2.9.6 final desde un equipo limpio y comprobar extracción, apertura de la escena principal y recursos embebidos. La validación multiusuario sigue pendiente.
5. **Limpieza de exportación Godot.** Resolver los UID duplicados de avatares, la subcarpeta ignorada por contener otro `project.godot` y el UID inválido que cae a una ruta de archivo `.blend`.
6. **Advertencia C# nullable.** Revisar `Seguridad/SeguridadSesionUnica/SeguridadSelfTest.cs:248`.
7. **Reproducibilidad del empaquetado.** Mantener alineados los nombres reales de carpetas con `empaquetar_actualizacion.ps1`; esta sesión corrigió la ruta de `IALOCAL`, pero hace falta una comprobación automática de todos los componentes opcionales antes de publicar.

## Criterios de cierre

- Dos equipos independientes se conectan a la misma sesión y se ven en la DAO.
- Se mantiene una sola DAO y una sola Lucía durante reconexiones y visitas a islas.
- El estado de túnel y blockchain corresponde a comprobaciones de salud reales.
- El ejecutable descargado arranca desde cero y coincide con la versión y SHA-256 publicados.
- Exportación Godot sin errores de scripts y con las advertencias de UID resueltas o explicadas.
