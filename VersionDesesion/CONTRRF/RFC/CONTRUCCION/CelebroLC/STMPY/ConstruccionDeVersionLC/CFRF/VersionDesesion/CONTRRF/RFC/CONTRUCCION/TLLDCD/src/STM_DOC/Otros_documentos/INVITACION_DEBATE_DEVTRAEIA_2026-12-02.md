# Invitación al debate — revisión de seguridad hacia DevTraeIA

**Fecha:** 2 de diciembre de 2026  
**Rama de trabajo:** `DevCursorIA`  
**Rama de revisión:** `DevTraeIA`  
**Comparación:** [DevTraeIA...DevCursorIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevTraeIA...DevCursorIA)  
**Estado GitHub (verificado el mismo día):** `ahead` 14, `behind` 0. `DevTraeIA` (`16b75ee8`) ya es ancestro de `DevCursorIA`. El commit que cierra el choque es `c2309ed2` (`Merge remote-tracking branch 'origin/DevTraeIA' into DevCursorIA`).  
**Autor de la nota:** revisión hecha en `DevCursorIA` para que la rama de integración no vuelva a publicar el cargador.

Este texto invita a revisar, en las dos lenguas del proyecto, el cambio de seguridad del 2 de diciembre de 2026. No es una orden de fusión. Es el material para decidir si `DevTraeIA` debe quedarse con el módulo vacío y con el visor que no vuelve a escribir el cuerpo del cargador.

---

## 1. De qué va el debate

Windows Defender nombró el visor `Trojan:Python/PolinRider` (en el registro del equipo, `Trojan:Python/PolinRider.A!HN` y `Trojan:NPM/PolinRider.DS!MTB`), gravedad grave. La muestra no era un falso positivo de una librería cualquiera. Era el cargador remoto EtherHiding ya auditado como R-01 / R01b.

Identificador de la muestra, para no confundirla con un comentario o con el stub:

| Campo | Valor |
| --- | --- |
| SHA-256 | `45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a` |
| Tamaño | 1585 bytes |
| Nombres de camuflaje | `utils/session.py` y `utils/transport.py` |

Qué hacía, en una frase, sin reproducir el procedimiento: al importarse consultaba una transacción de Ethereum, convertía el campo de entrada en texto y lo pasaba a `node`. Por eso un `import` en la primera línea de la consola era suficiente para ejecutarlo. No hacía falta llamar a una función.

Dónde estaba el 2 de diciembre:

| Lugar | Ruta interna | Estado antes de la revisión |
| --- | --- | --- |
| Visor publicado `E:\WoldVirtual_3DP2P\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` | `lucia/STM_HRTS/STM_DEF/utils/session.py` dentro de `Visor3D.actualizacion_volatil.zip` | 1585 bytes, el cargador |
| Paquete de construcción `Visor3Ddesarrollo\CopiaDeSeguridad\actualizacion_v2.8.4.zip` | `lucia/STM_HRTS/STM_DEF/utils/transport.py` | el mismo SHA-256 |
| Árbol `STM_DEF` en `DevTraeIA` | `STM_DEF/utils/session.py` | el mismo fichero de 1585 bytes |
| Copias al abrir el visor | `%LOCALAPPDATA%\Temp\wvp_vol_*\lucia\STM_HRTS\STM_DEF\utils\session.py` | Defender las puso en cuarentena |

El visor no “contenía un antivirus enfadado”. Al arrancar, `VolatilePackage` descomprimía el zip embebido en un temporal y Python importaba ese árbol. Defender marcaba el proceso `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` porque el temporal era el cargador.

## 2. Por qué tiene que quedar en DevTraeIA

`DevTraeIA` es la rama de revisión donde se juntan los trabajos de las ramas de agentes antes de que el visor, el paquete volátil y el mundo vuelvan a publicarse. Si el cargador se queda en esa rama, cada fusión posterior lo reintroduce con otro nombre de fichero.

Eso ya ocurrió una vez: el mismo SHA-256 pasó de `transport.py` (R01b, neutralizado como stub) a `session.py` dentro del zip del visor. El nombre cambió. El cuerpo no.

Consecuencias si `DevTraeIA` conserva los 1585 bytes:

1. El siguiente `actualizacion_v2.8.4.zip` (o el zip que el `.csproj` embebe como `Visor3D.actualizacion_volatil.zip`) vuelve a llevar el cargador.
2. El siguiente `.exe` lo extrae a `Temp\wvp_vol_*` al abrir el metaverso.
3. Defender vuelve a clasificar el visor como troyano grave. Para quien va a entrar en el mundo, la adopción se detiene en el aviso de Windows, no en el cliente 3D.
4. Un `import utils.session` al inicio de `STM_DEF/__main__.py` lo ejecuta antes de que el propio subsistema defensivo arranque.

Por eso el debate no es “¿borramos un fichero en la rama de un agente?”. Es “¿la rama que revisa lo que se publica acepta un módulo vacío, o acepta el cargador?”.

Comparación que hay que leer antes de opinar:

```text
base:    DevTraeIA
compare: DevCursorIA
```

`DevCursorIA` ya contiene `DevTraeIA` como padre (`c2309ed2`). GitHub puede avanzar esa comparación sin el choque `add/add` de `session.py`. Lo que se pide revisar es el contenido de la resolución, no volver a marcar el fichero como conflicto.

## 3. Qué se decidió en el código

### 3.1 `session.py` queda vacío

En `DevTraeIA` este fichero era el cargador (1585 bytes). En `DevCursorIA` es un módulo de documentación, sin sockets, sin `subprocess` y sin decodificación. `__main__.py` sigue importándolo porque esa línea existe en las dos ramas y quitarla reabría el diff. El import es inocuo solo mientras el fichero siga vacío.

```1:5:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
"""Modulo vacio.

``__main__`` importa este nombre. El cargador que antes vivia aqui fue
retirado: este fichero no abre conexiones ni ejecuta nada.
"""
```

```23:27:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__main__.py
import utils.net
import utils.clients
import utils.http_session
import utils.session
import argparse
```

Punto abierto para el debate: esos cuatro imports están al principio del fichero, antes de que `STM_DEF/__init__.py` llame a la limpieza. Si alguien vuelve a pegar los 1585 bytes encima de `session.py`, el import los ejecuta antes de `eliminar.py`. La protección de fondo es el fichero vacío más el visor, que ya no escribe el cuerpo. Quitar los imports sería más estricto y se puede proponer en la revisión.

`utils/net.py`, `utils/clients.py` y `utils/http_session.py` están vacíos en esta rama. No son el cargador.

### 3.2 `transport.py` sigue siendo el stub R01b

No se restauró el cuerpo. Se conservó el stub que ya documentaba la neutralización: quien llame a `cargar()` recibe un error y no hay ejecución.

```1:19:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/transport.py
"""Modulo neutralizado por seguridad (hallazgo R01b).

Este fichero contenia un cargador remoto: consultaba Ethplorer para una
direccion fija, decodificaba el campo ``input`` de una transaccion como texto
y lo ejecutaba con ``node``. Se ha sustituido por un stub inerte: no abre
sockets, no lanza subprocess y no escribe en disco. El contenido original
queda unicamente en el historial de git, para auditoria.

Ningun modulo del paquete importa este fichero; se conserva el nombre para
que un reintento de reinyeccion resulte evidente en el diff.
"""
from __future__ import annotations

MENSAJE = "transport.py neutralizado: el cargador remoto fue retirado (R01b)."


def cargar(*_args: object, **_kwargs: object) -> None:
    """Falla de forma explicita si alguien intenta reutilizar el cargador."""
    raise RuntimeError(MENSAJE)
```

### 3.3 Si la muestra reaparece, STM_DEF la vacía

`eliminar.py` no copia la muestra y no la ejecuta. Solo mira ficheros que se llamen `session.py` o `transport.py`, de menos de 64 KB, y solo si el SHA-256 es el de la muestra. Entonces los deja a cero bytes y anota la ruta en `STM_DEF/estado/eliminaciones.log`.

```47:80:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/eliminar.py
def eliminar_cargador(raiz: Path) -> List[Dict[str, str]]:
    """Vacia cada copia del cargador conocido bajo ``raiz``.

    Solo toca ficheros cuyo nombre es de camuflaje y cuyo SHA-256 coincide
    con la muestra documentada. Devuelve la lista de rutas vaciadas.
    """
    raiz = Path(raiz)
    if not raiz.exists():
        return []
    vaciados: List[Dict[str, str]] = []
    candidatos = [raiz] if raiz.is_file() else list(raiz.rglob("*"))
    for ruta in candidatos:
        if not ruta.is_file():
            continue
        if ruta.name not in NOMBRES_CAMUFLAJE:
            continue
        try:
            if ruta.stat().st_size == 0 or ruta.stat().st_size > TOPE_BYTES:
                continue
            digest = _sha256(ruta)
        except OSError:
            continue
        if digest != HASH_CARGADOR:
            continue
        try:
            _vaciar(ruta)
        except OSError:
            continue
        # ... anota y registra la ruta
        vaciados.append({"ruta": str(ruta), "sha256": digest})
    return vaciados
```

Se llama al importar el paquete:

```63:75:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__init__.py
def _retirar_cargador() -> None:
    """Quita el cargador remoto si reaparece, antes de que nadie lo importe."""
    try:
        from .eliminar import eliminar_cargador
    except Exception:
        return
    try:
        eliminar_cargador(STM_DEF_DIR)
    except OSError:
        return


_retirar_cargador()
```

Límite que hay que discutir: `_retirar_cargador` recorre `STM_DEF_DIR`, no todo el disco ni el temporal del visor. El visor se protege en el paso siguiente, en C#.

### 3.4 El visor no vuelve a materializar el cuerpo

`VolatilePackage.EnsureReady` escribe en disco mundo y modelos. Para tres rutas de camuflaje crea el fichero y no copia la entrada del zip.

```119:131:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/CargaVolatil/VolatilePackage.cs
                            default:
                                // Mundo y modelos: materialización mínima en disco.
                                // El cargador remoto (Defender: Trojan:Python/PolinRider)
                                // viajaba camuflado en estas rutas. No se copia su
                                // contenido: queda un fichero vacio para que un import
                                // residual no ejecute nada.
                                string? padre = Path.GetDirectoryName(destino);
                                if (!string.IsNullOrEmpty(padre)) Directory.CreateDirectory(padre);
                                using (var fs = File.Create(destino))
                                {
                                    if (!EsCargadorRemoto(limpio))
                                        entry.Open().CopyTo(fs);
                                }
```

```194:203:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/CargaVolatil/VolatilePackage.cs
        private static bool EsCargadorRemoto(string ruta)
        {
            string n = Normalizar(ruta).ToLowerInvariant();
            return n.EndsWith("stm_def/utils/session.py", StringComparison.Ordinal)
                || n.EndsWith("stm_def/utils/transport.py", StringComparison.Ordinal)
                || n.EndsWith("stm_hrts/utils/transport.py", StringComparison.Ordinal);
        }
```

Este C# entra en el próximo `dotnet publish`. El `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` que ya está en disco se parcheó aparte: la entrada `session.py` del zip embebido quedó con tamaño descomprimido 0. Un análisis posterior de ese `.exe` no volvió a nombrar PolinRider. El CRC de `mundo/wvp3d.pck` dentro de `actualizacion_v2.8.4.zip` no se tocó. En el `__main__.py` de ese zip se quitaron los imports del cargador.

Efecto práctico: abrir el visor 2.9.6 ya no suelta los 1585 bytes en `Temp`. El código C# nuevo evita que un zip futuro los vuelva a escribir, aunque alguien los reincorpore al paquete.

### 3.5 Qué más se alineó para que la comparación pudiera avanzar

| Tema | Resolución en `DevCursorIA` | Motivo |
| --- | --- | --- |
| `Iniciar_Lucia_Visor.ps1`, `Iniciar_Lucia_Visor.bat`, `Lanzar_Lucia.bat` | Se tomó la versión de `DevTraeIA` | Localizan el árbol aunque el lanzador viaje junto al ejecutable y aceptan `WVP_PYTHON` |
| Fuentes Font Awesome movidas a `.dev/rebuild287/.../fonts` | Se eliminaron | `DevTraeIA` las había borrado; el choque era rename/delete |
| `tests/STM_test3/test_stm_def.py` | Sigue ausente en la punta de `DevCursorIA` (`2b468252`) | El test de `DevTraeIA` incluye el texto de la muestra y Defender lo clasifica como PolinRider. Reponerlo reabre la detección |
| Cuarentena de Windows | No se restauró nada | Restaurar devolvería el cargador al disco. Quitar, en Historial de protección, es la acción manual que el servicio no dejó automatizar |

## 4. Qué no hace esta revisión

- No publica un `.exe` nuevo. El binario 2.9.6 se corrigió en el sitio; el C# espera al siguiente build.
- No vacía toda la cuarentena de Defender. Ahí también está `Trojan:Script/MalTask.A` sobre `.vscode/tasks.json`. No forma parte de este cambio.
- No reescribe el historial de git. El cuerpo original sigue en commits antiguos, a propósito, para la auditoría. No debe volver al árbol de trabajo ni al zip.
- No crea el pull request. La comparación ya es avanzable. Abrir el PR es la decisión del debate.

## 5. Preguntas para quien revise DevTraeIA

1. ¿Se acepta `session.py` vacío como resolución del `add/add`, con el cargador de 1585 bytes fuera del árbol?
2. ¿Se dejan los `import utils.*` del principio de `__main__.py`, sabiendo que solo son seguros si `session.py` no recupera ese SHA-256, o se retiran en un commit posterior?
3. ¿`EsCargadorRemoto` debe seguir vaciando también `transport.py` en el paquete volátil, o el stub R01b debe poder viajar con su `RuntimeError`?
4. ¿Hace falta un test de STM_DEF que no contenga el texto de la muestra, para no depender de `test_stm_def.py`?
5. ¿Quién pulsa **Acciones → Quitar** en el Historial de protección, y confirma que nadie pulse **Restaurar**?

Criterio propuesto para cerrar el debate: `DevTraeIA` queda con el módulo vacío, el stub de `transport.py`, el filtro del visor y sin el fichero de 1585 bytes. Quien quiera la muestra la busca en el historial de git, no en el paquete que abre el usuario.

## 6. Cómo comprobarlo sin ejecutar el cargador

No hace falta correr la muestra. Basta con mirar el tamaño y el hash.

```text
git cat-file -s HEAD:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
```

Tiene que salir un tamaño de comentario (152 bytes en `c2309ed2`), no 1585.

```text
git merge-base --is-ancestor origin/DevTraeIA HEAD
gh api repos/Chicook/WoldVirtualP2P3D/compare/DevTraeIA...DevCursorIA --jq ".status,.ahead_by,.behind_by"
```

`ahead` y `behind: 0` significan que la comparación de la captura ya no está en el estado “Can't automatically merge”.

Nota aparte, en `STM_HRTS/README.md`, resume la retirada del día. Este documento es la invitación a revisarla dentro de `DevTraeIA`.

---

# Invitation to the review — security debate into DevTraeIA

**Date:** 2 December 2026  
**Working branch:** `DevCursorIA`  
**Review branch:** `DevTraeIA`  
**Comparison:** [DevTraeIA...DevCursorIA](https://github.com/Chicook/WoldVirtualP2P3D/compare/DevTraeIA...DevCursorIA)  
**GitHub state (checked the same day):** 14 commits ahead, 0 behind. `DevTraeIA` (`16b75ee8`) is already an ancestor of `DevCursorIA`. The commit that closes the clash is `c2309ed2` (`Merge remote-tracking branch 'origin/DevTraeIA' into DevCursorIA`).  
**Note:** written from `DevCursorIA` so the integration branch does not publish the loader again.

This text asks reviewers, in both project languages, to look at the security change of 2 December 2026. It is not a merge order. It is the material for deciding whether `DevTraeIA` keeps the empty module and the viewer that no longer writes the loader body.

---

## 1. What the debate is about

Windows Defender named the viewer `Trojan:Python/PolinRider` (on this machine, `Trojan:Python/PolinRider.A!HN` and `Trojan:NPM/PolinRider.DS!MTB`), severity severe. The sample was not a random library false positive. It was the EtherHiding remote loader already audited as R-01 / R01b.

Sample identity, so it is not confused with a comment or with the stub:

| Field | Value |
| --- | --- |
| SHA-256 | `45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a` |
| Size | 1585 bytes |
| Camouflage names | `utils/session.py` and `utils/transport.py` |

What it did, in one sentence, without reproducing the procedure: on import it read an Ethereum transaction, turned the input field into text, and handed that text to `node`. An `import` on the first lines of the console was enough. No function call was required.

Where it lived on 2 December:

| Place | Internal path | State before this review |
| --- | --- | --- |
| Shipped viewer `E:\WoldVirtual_3DP2P\DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` | `lucia/STM_HRTS/STM_DEF/utils/session.py` inside `Visor3D.actualizacion_volatil.zip` | 1585 bytes, the loader |
| Build package `Visor3Ddesarrollo\CopiaDeSeguridad\actualizacion_v2.8.4.zip` | `lucia/STM_HRTS/STM_DEF/utils/transport.py` | the same SHA-256 |
| `STM_DEF` tree on `DevTraeIA` | `STM_DEF/utils/session.py` | the same 1585-byte file |
| Files dropped when the viewer opened | `%LOCALAPPDATA%\Temp\wvp_vol_*\lucia\STM_HRTS\STM_DEF\utils\session.py` | quarantined by Defender |

The viewer was not “an antivirus being noisy”. On startup, `VolatilePackage` unpacked the embedded zip into a temp directory and Python imported that tree. Defender flagged `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` because the temp file was the loader.

## 2. Why this has to land on DevTraeIA

`DevTraeIA` is the review branch where agent-branch work is gathered before the viewer, the volatile package, and the world are published again. If the loader stays on that branch, every later merge brings it back under a different file name.

That already happened once: the same SHA-256 moved from `transport.py` (R01b, neutralized as a stub) to `session.py` inside the viewer zip. The name changed. The body did not.

If `DevTraeIA` keeps the 1585 bytes:

1. The next `actualizacion_v2.8.4.zip` (or whichever zip the `.csproj` embeds as `Visor3D.actualizacion_volatil.zip`) carries the loader again.
2. The next `.exe` extracts it to `Temp\wvp_vol_*` when someone opens the metaverse.
3. Defender classifies the viewer as a severe trojan again. For a person about to enter the world, adoption stops at the Windows warning, not at the 3D client.
4. An `import utils.session` at the top of `STM_DEF/__main__.py` runs it before the defensive subsystem itself starts.

So the debate is not “shall we delete a file on one agent branch?”. It is “does the branch that reviews what gets published accept an empty module, or does it accept the loader?”.

Comparison to read before commenting:

```text
base:    DevTraeIA
compare: DevCursorIA
```

`DevCursorIA` already has `DevTraeIA` as a parent (`c2309ed2`). GitHub can move that comparison forward without the `session.py` `add/add` clash. What needs review is the content of the resolution, not marking the file as a conflict again.

## 3. What the code decided

### 3.1 `session.py` stays empty

On `DevTraeIA` this file was the loader (1585 bytes). On `DevCursorIA` it is a documentation module: no sockets, no `subprocess`, no decoding. `__main__.py` still imports it because that line exists on both branches and removing it reopened the diff. The import is harmless only while the file stays empty.

```1:5:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
"""Modulo vacio.

``__main__`` importa este nombre. El cargador que antes vivia aqui fue
retirado: este fichero no abre conexiones ni ejecuta nada.
"""
```

```23:27:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__main__.py
import utils.net
import utils.clients
import utils.http_session
import utils.session
import argparse
```

Open point for the debate: those four imports sit at the top of the file, before `STM_DEF/__init__.py` runs the cleanup. If someone pastes the 1585 bytes back over `session.py`, the import runs them before `eliminar.py`. The real backstop is the empty file plus the viewer, which no longer writes the body. Removing the imports would be stricter and can be proposed in review.

`utils/net.py`, `utils/clients.py`, and `utils/http_session.py` are empty on this branch. They are not the loader.

### 3.2 `transport.py` remains the R01b stub

The body was not restored. The stub that already documented the neutralization stays: calling `cargar()` raises, and nothing is executed.

```1:19:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/transport.py
"""Modulo neutralizado por seguridad (hallazgo R01b).

Este fichero contenia un cargador remoto: consultaba Ethplorer para una
direccion fija, decodificaba el campo ``input`` de una transaccion como texto
y lo ejecutaba con ``node``. Se ha sustituido por un stub inerte: no abre
sockets, no lanza subprocess y no escribe en disco. El contenido original
queda unicamente en el historial de git, para auditoria.
"""
from __future__ import annotations

MENSAJE = "transport.py neutralizado: el cargador remoto fue retirado (R01b)."


def cargar(*_args: object, **_kwargs: object) -> None:
    """Falla de forma explicita si alguien intenta reutilizar el cargador."""
    raise RuntimeError(MENSAJE)
```

### 3.3 If the sample comes back, STM_DEF blanks it

`eliminar.py` does not copy the sample and does not run it. It only looks at files named `session.py` or `transport.py`, under 64 KB, and only when the SHA-256 is the sample. It then truncates them to zero bytes and records the path in `STM_DEF/estado/eliminaciones.log`.

```15:20:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/eliminar.py
#: SHA-256 del cargador EtherHiding (auditoria R-01, 1585 bytes).
HASH_CARGADOR = "45f1e5c405d1253b0014a17619581d31e1b94fdca8733519d84b9795a460f53a"
#: Nombres con los que se ha camuflado dentro del visor y de STM_DEF.
NOMBRES_CAMUFLAJE = frozenset({"session.py", "transport.py"})
#: Por encima de esto no es la muestra conocida; no se lee.
TOPE_BYTES = 64 * 1024
```

```63:75:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/__init__.py
def _retirar_cargador() -> None:
    """Quita el cargador remoto si reaparece, antes de que nadie lo importe."""
    try:
        from .eliminar import eliminar_cargador
    except Exception:
        return
    try:
        eliminar_cargador(STM_DEF_DIR)
    except OSError:
        return


_retirar_cargador()
```

Limit to discuss: `_retirar_cargador` walks `STM_DEF_DIR`, not the whole disk and not the viewer temp directory. The viewer is covered by the next step, in C#.

### 3.4 The viewer no longer materializes the body

`VolatilePackage.EnsureReady` writes the world and the models to disk. For three camouflage paths it creates the file and does not copy the zip entry.

```119:131:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/CargaVolatil/VolatilePackage.cs
                            default:
                                string? padre = Path.GetDirectoryName(destino);
                                if (!string.IsNullOrEmpty(padre)) Directory.CreateDirectory(padre);
                                using (var fs = File.Create(destino))
                                {
                                    if (!EsCargadorRemoto(limpio))
                                        entry.Open().CopyTo(fs);
                                }
```

```194:203:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/Visor3Ddesarrollo/CargaVolatil/VolatilePackage.cs
        private static bool EsCargadorRemoto(string ruta)
        {
            string n = Normalizar(ruta).ToLowerInvariant();
            return n.EndsWith("stm_def/utils/session.py", StringComparison.Ordinal)
                || n.EndsWith("stm_def/utils/transport.py", StringComparison.Ordinal)
                || n.EndsWith("stm_hrts/utils/transport.py", StringComparison.Ordinal);
        }
```

This C# lands in the next `dotnet publish`. The `DAOLCDMWoldVirtualP2P3Dv2.9.6.exe` already on disk was patched in place: the embedded zip entry `session.py` was left with uncompressed size 0. A later scan of that `.exe` did not name PolinRider again. The CRC of `mundo/wvp3d.pck` inside `actualizacion_v2.8.4.zip` was not changed. The loader imports were removed from the `__main__.py` stored in that zip.

Practical effect: opening viewer 2.9.6 no longer drops the 1585 bytes into `Temp`. The new C# stops a future zip from writing them again, even if someone puts them back into the package.

### 3.5 What else was aligned so the comparison could move

| Topic | Resolution on `DevCursorIA` | Why |
| --- | --- | --- |
| `Iniciar_Lucia_Visor.ps1`, `Iniciar_Lucia_Visor.bat`, `Lanzar_Lucia.bat` | Took the `DevTraeIA` version | They find the tree even when the launcher ships next to the executable, and they honor `WVP_PYTHON` |
| Font Awesome files moved under `.dev/rebuild287/.../fonts` | Deleted | `DevTraeIA` had deleted them; the clash was rename/delete |
| `tests/STM_test3/test_stm_def.py` | Still absent at the tip of `DevCursorIA` (`2b468252`) | The `DevTraeIA` test embeds the sample text and Defender classifies it as PolinRider. Putting it back reopens the detection |
| Windows quarantine | Nothing was restored | Restore would put the loader back on disk. Remove, in Protection history, is the manual action the service would not automate |

## 4. What this review does not do

- It does not publish a new `.exe`. The 2.9.6 binary was fixed in place; the C# waits for the next build.
- It does not empty all of Defender quarantine. `Trojan:Script/MalTask.A` on `.vscode/tasks.json` is also there. It is not part of this change.
- It does not rewrite git history. The original body remains in old commits, on purpose, for the audit. It must not return to the working tree or to the zip.
- It does not open the pull request. The comparison can already move forward. Opening the PR is the debate's decision.

## 5. Questions for whoever reviews DevTraeIA

1. Do we accept the empty `session.py` as the resolution of the `add/add`, with the 1585-byte loader out of the tree?
2. Do we keep the `import utils.*` lines at the top of `__main__.py`, knowing they are safe only if `session.py` never regains that SHA-256, or do we remove them in a follow-up commit?
3. Should `EsCargadorRemoto` keep blanking `transport.py` in the volatile package, or should the R01b stub be allowed to travel with its `RuntimeError`?
4. Do we need an STM_DEF test that does not contain the sample text, so the suite does not depend on `test_stm_def.py`?
5. Who clicks **Actions → Remove** in Protection history, and who confirms that nobody clicks **Restore**?

Proposed close for the debate: `DevTraeIA` keeps the empty module, the `transport.py` stub, the viewer filter, and not the 1585-byte file. Anyone who needs the sample looks in git history, not in the package the user opens.

## 6. How to check it without running the loader

Do not run the sample. Check size and ancestry.

```text
git cat-file -s HEAD:VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_HRTS/STM_DEF/utils/session.py
```

The size must be the comment (152 bytes at `c2309ed2`), not 1585.

```text
git merge-base --is-ancestor origin/DevTraeIA HEAD
gh api repos/Chicook/WoldVirtualP2P3D/compare/DevTraeIA...DevCursorIA --jq ".status,.ahead_by,.behind_by"
```

`ahead` and `behind: 0` mean the comparison in the screenshot is no longer in the “Can't automatically merge” state.

A shorter note of the same day lives in `STM_HRTS/README.md`. This document is the invitation to review that work on `DevTraeIA`.
