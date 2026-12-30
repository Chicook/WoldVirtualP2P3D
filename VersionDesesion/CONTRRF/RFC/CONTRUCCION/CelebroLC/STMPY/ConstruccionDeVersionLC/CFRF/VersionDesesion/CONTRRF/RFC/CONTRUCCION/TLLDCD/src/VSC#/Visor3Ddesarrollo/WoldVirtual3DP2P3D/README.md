# WoldVirtualP2P3D · Vista preliminar 2.9.5

Reconstrucción pequeña e independiente para comprobar el alta DAO y la conexión con Lucía anfitriona. No modifica el visor 2.9.5 ni copia sus dependencias a esta carpeta.

## Módulos

- `Servidor/Modulos/Blockchain`: cadena local SHA-256 con prueba de trabajo; mina el bloque de inicio y un bloque por alta.
- `Servidor/Modulos/Dao`: conexión preliminar, alta, heartbeat y listado de participantes presentes. Lucía permanece como anfitriona en el origen de la sede.
- `Servidor/Modulos/Tuneles`: intenta Cloudflare Quick Tunnel y luego OpenSSH/localhost.run; informa de URL y estado.
- `Servidor/Modulos/IPC`: buzón JSON local por archivos compartidos entre Godot y el servidor; evita el socket de loopback. Los invitados remotos continúan por HTTPS a través del túnel.

La conexión local entre visor y servidor usa un buzón JSON por archivos compartidos, sin socket loopback. La conexión con otros usuarios sigue siendo cliente-anfitrión a través del endpoint HTTPS publicado por Lucía. No incluye todavía ICE/WebRTC ni una malla de transporte P2P directa; esa fase requiere negociación NAT y queda fuera de esta vista preliminar.

## Compilar

Desde la raíz del repositorio ejecuta `VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\CS\scripts\Compilar_2.9.3.ps1`. El preset está centralizado en `.dev\CS\config` y el script exporta desde una copia temporal aislada. Los paquetes NuGet, temporales, cachés, exportación y runtime de Godot se guardan bajo `CONTRUCCION\.dev\CS`. Se reutilizan Godot 4.7.2 y la plantilla Windows que ya están instalados; solo se copian a `.dev\CS`.

## Abrir

Después de compilar, ejecuta `VersionDesesion\CONTRRF\RFC\CONTRUCCION\.dev\CS\scripts\Preparar_y_Abrir_Previa.ps1`. El visor arranca el servidor local. La blockchain de prueba se escribe en `.dev\CS\runtime\datos`.

Para desactivar el túnel mientras se prueba solo en local, configura `WVP_DISABLE_TUNNEL=1` antes de abrir. En una instalación publicada, la cadena se conserva en `%LOCALAPPDATA%\WoldVirtualP2P3D\2.9.3`. Ese `2.9.3` es el namespace de datos estable (constante `VersionInfo.DataDirVersion`), no la versión del producto: no cambia al subir el servidor para no dejar huérfanas las cadenas existentes.

La carpeta de cuenta `AppData\Local\WoldVirtualP2P3D\user` no forma parte de este prototipo; se revisará después del flujo de conexión para conservar las cuentas sin mantener ese directorio durante la sesión.

## Rol de cada servidor

Existen dos servidores que conviven y tienen roles distintos; ambos son la
dirección oficial en su ámbito:

- **Servidor externo (`WoldVirtual3DP2P3D/Servidor`, ASP.NET 2.9.5):**
  proyecto independiente publicado en `.dev\CS` para la vista preliminar y para
  despliegue. Expone `Blockchain`, `Dao`, `Tuneles` e `IPC` por HTTP/WebSocket
  y es la referencia para probar el alta DAO y la conexión con Lucía anfitriona.
  Se arranca junto al visor y reporta su versión en `/` y `/api/health`.

- **Servidor embebido en el visor WPF:** el visor (`HerraMientas/MainWindow*`)
  y el motor Godot (`ServicioConexionModular.gd`) resuelven la conexión local
  sin levantar el proceso ASP.NET: usan un buzón JSON por archivos compartidos
  (`PollIpcDao`) y un túnel efímero. Es el camino que usa el visor publicado
  cuando no se invoca el servidor externo.

Conviven: el servidor externo es la dirección para desarrollo/despliegue y
pruebas de la cadena; el embebido es el fallback local del visor publicado para
no depender de un proceso aparte.




