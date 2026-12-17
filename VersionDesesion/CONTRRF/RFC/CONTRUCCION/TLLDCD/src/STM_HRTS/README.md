# STM_HRTS — retirada del cargador (2 de diciembre de 2026)

Windows Defender marcaba el visor como `Trojan:Python/PolinRider` (gravedad grave). La muestra era el cargador remoto EtherHiding, ya documentado en la auditoría R-01. Iba camuflado y se ejecutaba al importar el módulo.

SHA-256 de esa muestra: `45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a` (1585 bytes).

| Dónde estaba | Nombre con el que aparecía |
| --- | --- |
| Visor `E:\WoldVirtual_3DP2P\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe`, dentro de `actualizacion_volatil.zip` | `lucia/STM_HRTS/STM_DEF/utils/session.py` |
| Paquete de construcción `Visor3Ddesarrollo\CopiaDeSeguridad\actualizacion_v2.8.4.zip` | `lucia/STM_HRTS/STM_DEF/utils/transport.py` |
| Árbol de `STM_DEF` | `utils/session.py` (Defender ya lo había puesto en cuarentena). `utils/transport.py` estaba vacío. |

`STM_DEF/__main__.py` importaba `utils.session` y `utils.transport` al arrancar, antes de cualquier comprobación.

## Qué se hizo

1. **Se vació la muestra, sin copiarla.** En el ejecutable del visor la entrada `session.py` quedó a 0 bytes. En el zip de construcción, `transport.py` quedó a 0 bytes y se quitaron esos dos `import` del `__main__.py` empaquetado. El mundo `mundo/wvp3d.pck` no cambió de CRC. Un análisis posterior del `.exe` no volvió a marcar PolinRider.

2. **STM_DEF ya no importa el cargador.** En `STM_DEF/__main__.py` se retiraron los imports de arranque `utils.net`, `utils.clients`, `utils.http_session`, `utils.transport` y `utils.session`.

3. **Si el fichero reaparece, se vacía al importar STM_DEF.** `STM_DEF/eliminar.py` solo toca `session.py` o `transport.py` de menos de 64 KB cuyo SHA-256 coincide con la muestra. No guarda copia. Anota ruta, hash y fecha en `STM_DEF/estado/eliminaciones.log`. `STM_DEF/__init__.py` llama a esa limpieza al cargar el paquete.

4. **El visor no vuelve a escribir el cuerpo.** En `VSC#/Visor3Ddesarrollo/CargaVolatil/VolatilePackage.cs`, al montar el paquete volátil, estas rutas se materializan vacías:

   - `stm_def/utils/session.py`
   - `stm_def/utils/transport.py`
   - `stm_hrts/utils/transport.py`

   El cambio del visor entra en el próximo build. El `.exe` 2.9.6 ya lleva la entrada vacía, así que no hace falta recompilar para dejar de soltar el cargador.

## Qué no pudo quitarse solo

Defender conserva las copias en cuarentena y las sigue listando en **Historial de protección** (`Amenaza en cuarentena`, grave). El almacén está bloqueado por el propio servicio: ni el cmdlet de eliminación ni una tarea del sistema pudieron borrar esas entradas. Hay que quitarlas en Seguridad de Windows, tarjeta a tarjeta, con **Acciones → Quitar**. **Restaurar** devolvería el archivo al disco.

En esa misma cuarentena hay otra detección anterior, `Trojan:Script/MalTask.A`, sobre `.vscode/tasks.json`. No se tocó.

Las copias que el visor había extraído en `%LOCALAPPDATA%\Temp\wvp_vol_*` quedaron vacías o las retiró Defender.
