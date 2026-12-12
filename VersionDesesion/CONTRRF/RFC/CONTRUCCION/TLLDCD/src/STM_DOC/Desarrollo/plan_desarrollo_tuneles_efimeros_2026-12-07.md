# Wold Virtual P2P 3D — Plan de desarrollo: Túneles efímeros estables · 2026-12-07

| dato | valor |
|---|---|
| **Rama / HEAD del análisis** | `DevTraeIA` · `873190ec` (último commit 2026-12-07 12:47 +0100) |
| **Estado del árbol** | limpio (`git status` sin cambios; no se tocó código del producto para escribir este plan) |
| **Versión en el árbol** | `2.9.5` (`Visor3D.csproj`, `AssemblyName = DAOLCDMWoldVirtualP2P3Dv2.9.5`) |
| **Ruta canónica** | `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src` |
| **Ámbito del análisis** | Subsistema de túneles efímeros del Visor3D C# (SSH inverso + Cloudflare Quick Tunnel) |
| **Documento de cabecera que respeta** | `STM_DOC/Desarrollo/README_DESARROLLO.md` + `README_PLAN_DE_DESARROLLO.md` (§17 blindaje permanente) |
| **Naturaleza** | Plan basado en **análisis estático** del árbol vigente; ningún hallazgo se dio por reproducido en runtime |

---

## 0. Línea base verificada (2026-12-07)

El subsistema de túneles está **funcional pero fragmentado**. Conviven **cuatro implementaciones en paralelo**
del mismo problema (elegir proveedor, lanzar el proceso, parsear la URL pública, cerrar el proceso). Medido
sobre el árbol trackeado:

| Elemento | Estado real (verificado) |
|---|---|
| `RedP2P/P2PTunnelManager.cs` | Presente. Motor canónico: backoff exponencial (máx 30 s), barrido de huérfanos, eventos. Slot fijo `"p2p"`. |
| `RedP2P/TunnelProcessRegistry.cs` | Presente. Persiste PID + hora de arranque en `%LOCALAPPDATA%\WoldVirtualP2P3D\tunnel-{slot}.pid`, valida proceso `ssh`/`cloudflared` y barre huérfanos. |
| `p2pipfsCS/EphemeralTunnelRunner.cs` | Presente. Lanzador genérico de un solo intento (sin backoff, **sin persistir PID**). |
| `Services/WebNodoService.cs` | Presente. Portal `localhost:3030`; su túnel lo gestiona `MainWindow` de forma externa (`PublicTunnelUrl`). |
| `HerraMientas/MainWindow.xaml.cs` (`EstablecerTunelEfimeroCoreAsync`) | Presente. Túnel del WebNodo: candidatos y descarga de `cloudflared` propios; **un solo intento**, slot `"webnodo"`. |
| `WoldVirtual3DP2P3D/Servidor/Modulos/Tuneles/TunnelModule.cs` | Presente. Loop con backoff 1.5× (máx 30 s); **sin persistir PID**. |
| Instancias de `P2PTunnelManager` | `RedP2PServicio` (7890), `LucIAValidacionManager` (8545 isla + 8766 DAO). **Tres managers, un único slot `"p2p"`.** |
| Watchdog de URL pública | **No existe** en ninguno de los cuatro motores. |
| Health-check de la URL | **No existe**. Solo `ssh` tiene `ServerAliveInterval=30`. |

**Lo importante:** la base de “efimeridad” (registro de PID + barrido + kill de árbol) ya está bien resuelta en
`P2PTunnelManager`/`TunnelProcessRegistry`; el problema es que **no se aplica de forma uniforme** y que el
registro de PID **colisiona entre managers**.

---

## 1. Cómo leer este documento

| Prefijo | Significado |
|---|---|
| **H-nn** | Hallazgo (bloqueante / alto / medio) |
| **FT-n** | Fase (orden de ejecución) |
| **TT-nn** | Tarea concreta dentro de una fase |
| **D-nn** | Decisión pendiente |
| **E-nn** | Evidencia exigida para cerrar una tarea |
| **S / M / L / XL** | Esfuerzo: S ≤ 2 h · M ≈ medio día · L ≈ 1–3 días · XL > 3 días |

**Reglas no negociables (heredadas y vigentes):**

1. **No cambiar rutas canónicas.** Código en `TLLDCD/src/VSC#/Visor3Ddesarrollo`; temporales en `.dev`.
2. **Git**: `git add <fichero>` (nunca `-A`); una tarea = una rama = un commit en español con ID; `main` no
   se toca; `rebase` (no `merge`) para mantener historial lineal ([preferencia del dueño]).
3. **Nada de publicar / OTA / tag** sin confirmación explícita (`REGLAS_DE_ACTUALIZACION.md`).
4. **Nada de secretos** en código ni logs.
5. **Idioma**: docs, comentarios y commits en español. 4 espacios para `.cs`.
6. Los bloques `catch` vacíos intencionales se documentan con `/* intencional: ... */` (regla `STM_QA`
   `QA-CATCH-VACIO`) y el `HttpClient` se crea por `HttpClientFactory` (regla `QA-HTTPCLIENTE-DIRECTO`).

---

## 2. Objetivo del ciclo

Que el túnel efímero del Visor3D sea **estable** (se levanta a la primera, se auto-repara, no deja la URL
muerta anunciada) y **realmente efímero** (cero procesos `ssh.exe`/`cloudflared.exe` huérfanos tras cualquier
cierre, incluido crash o cierre forzado), **sin** multiplicar la lógica existente sino **unificándola** bajo un
único motor con slots por instancia.

---

## 3. Hallazgos

### Bloqueantes

#### H-01 · Colisión de slot en `P2PTunnelManager` (rompe a la vez estabilidad y efimeridad)
El slot está fijo en código (`P2PTunnelManager.cs`, `private const string Slot = "p2p";`), pero hay **tres**
instancias que lo comparten:
- `RedP2PServicio` → puerto 7890
- `LucIAValidacionManager` → puerto 8545 (isla)
- `LucIAValidacionManager` → puerto 8766 (DAO)

Consecuencias:
- `Persistir("p2p", pid)` **se sobrescribe** → solo se recuerda un PID de los tres.
- Cada `IniciarAsync()` llama `BarrerHuerfano("p2p")` y **mata el túnel legítimo de otro manager**.
- `Olvidar("p2p")` en el `finally` de cada intento **borra el registro de un proceso vivo** → el huérfano
  no se barre en el siguiente arranque.

El diseño está documentado (“un slot por túnel”), pero el código no lo cumple. *Cierre:* TT-11.

#### H-02 · `EphemeralTunnelRunner` no persiste el PID (huérfanos no efímeros)
`P2PWebNode.cs` guarda el proceso en `_tunnelProcess` pero **nunca** llama a `TunnelProcessRegistry.Persistir`.
Si el visor se cierra forzado o crashea, el `ssh.exe`/`cloudflared.exe` de `P2PWebNode` queda vivo y nadie lo
barre. Rompe el objetivo “efímero”. *Cierre:* TT-12.

#### H-03 · El túnel del WebNodo (MainWindow) es de un solo intento y sin vigilancia
`EstablecerTunelEfimeroCoreAsync`:
- No tiene bucle de reconexión ni backoff: si el proceso muere a mitad de sesión, no se relanza.
- El timeout de Cloudflare es **12 000 ms**, mientras los otros módulos dan 23–35 s. Cloudflare Quick Tunnel
  suele tardar 10–25 s → **falsos negativos** que descartan Cloudflare (el único sin límite por IP) y empujan
  a SSH.
- No hay watchdog que limpie `App.WebNodo.PublicTunnelUrl` cuando muere el proceso → `/api/p2p-status` sigue
  anunciando `online=true` con una URL muerta hasta cerrar sesión. *Cierre:* TT-13, TT-15.

### Altos

#### H-04 · `localhost.run` permite 1 túnel por IP → colisión entre managers
Documentado en `RedP2P/README_TUNELES_LUCIA.md`. Varios managers arrancan en paralelo contra localhost.run;
como la cuota es 1 túnel/IP, se rechazan mutuamente. Sumado a H-01, es la causa más probable de caídas
intermitentes. *Cierre:* TT-14.

#### H-05 · `TunnelModule` (Servidor) sin persistencia de PID
Hace `Kill(entireProcessTree: true)` al detener, pero si el servidor cae sin cierre limpio **deja huérfano**
(no usa `TunnelProcessRegistry`). *Cierre:* TT-16.

#### H-06 · Backoff sin *jitter*
`P2PTunnelManager` usa `2^n` y `TunnelModule` `1.5^n`, ambos deterministas. Varias instancias reconectan en
sincronía ("thundering herd") → ratelimits del proveedor. *Cierre:* TT-14.

#### H-07 · Sin health-check de la URL pública
Tras obtener la URL, nadie verifica que siga respondiendo. `ssh` tiene `ServerAliveInterval=30/CountMax=3`
(bien), pero Cloudflare puede morir en silencio sin que el proceso termine y la URL quede muerta. *Cierre:* TT-15.

### Medios

#### H-08 · Lógica de proveedores duplicada 4 veces, con parámetros divergentes
Candidatos `localhost.run`/`serveo`/Cloudflare, patrones regex, timeouts (12 s vs 23 s vs 25 s vs 35 s) y
argumentos (`--http-host-header`, `--no-autoupdate`, `--retries`) difieren entre copias. Cuatro rutas de
búsqueda de `cloudflared` distintas. *Cierre:* TT-11, TT-17.

#### H-09 · Sin señal visible de modo degradado
La UI no distingue claramente “Cloudflare” de “SSH gratuito” (más inestable). *Cierre:* TT-18.

#### H-10 · Seguridad: verificación de host SSH desactivada
`-o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL` desactiva la verificación de clave de host (riesgo
MITM). Aceptable para túneles efímeros, pero debe documentarse o fijarse fingerprint. *Cierre:* TT-19.

---

## 4. Fases y tareas

```
FT1 críticos (slots + PID + watchdog) ─▶ FT2 unificación de motores ─▶ FT3 robustez ─▶ FT4 verificación
```

### FT1 — Corregir los tres críticos (bloqueante · M/L)

| ID | Tarea | Esf. |
|---|---|---|
| TT-11 | **Slot por instancia** en `P2PTunnelManager`: derivar `Slot = $"p2p-{PuertoLocal}"` (o recibirlo por constructor). Verificar que `Persistir`/`BarrerHuerfano`/`Olvidar` operan sobre slots distintos para 7890/8545/8766. | M |
| TT-12 | Persistir PID en `EphemeralTunnelRunner`/`P2PWebNode` reutilizando `TunnelProcessRegistry` (nuevo slot, p. ej. `"webnodo-p2p"`); barrer huérfano antes de arrancar y olvidar en el cierre. | M |
| TT-13 | **Watchdog del túnel WebNodo** (MainWindow): bucle que detecte `_tunnelProcess.HasExited`, relance con backoff y **limpie `App.WebNodo.PublicTunnelUrl`** al caer. Timer de vigilancia (~5 s), no dentro de `EstablecerTunelEfimeroCoreAsync`. | M |

**Evidencia (E-FT1):** prueba con dos redes externas — con 3 módulos de túnel activos simultáneos los tres
obtienen URL propia y **ninguno mata a otro**; cerrar el visor desde el Administrador de tareas no deja
`ssh.exe`/`cloudflared.exe` vivos (`Get-Process` vacío); un proceso matado a mano dispara relanzado y la UI
deja de anunciar la URL muerta.

### FT2 — Unificar los cuatro motores (L)

| ID | Tarea | Esf. |
|---|---|---|
| TT-14 | Extraer un **catálogo único de proveedores** (`CatalogoProveedoresTunel`: nombre, args, patrón, timeout, orden) y que los cuatro puntos de creación lo consuman. Añadir **jitter** (≈±20 %) al backoff y un **mutex por proveedor** para no chocar con el límite 1-túnel/IP de localhost.run. | L |
| TT-16 | Hacer que `TunnelModule` delegue en el motor común (o, si debe ser autónomo, al menos persistir PID + `BarrerHuerfano` al arrancar). | M |
| TT-17 | Alinear **timeouts y argumentos**: Cloudflare ≥ 25 s en todos; unificar `--no-autoupdate`; evaluar `--retries 5` (cloudflared) y `-o TCPKeepAlive=yes` (ssh); priorizar Cloudflare (sin límite por IP) y usar SSH como respaldo. | M |

**Evidencia (E-FT2):** una sola fuente de verdad del catálogo (grep sin copias divergentes); prueba forzada
`WVP_TUNNEL_PROVIDER=ssh` y `=cloudflare` con resultado correcto; reconexión sin sincronía entre instancias.

### FT3 — Robustez y observabilidad (M)

| ID | Tarea | Esf. |
|---|---|---|
| TT-15 | **Health-check** periódico de la URL pública (HEAD cada ~20 s); si falla N veces, emitir `TunnelMuerto`/limpiar URL y relanzar con backoff. | M |
| TT-18 | UI: distinguir “Cloudflare” vs “Modo degradado (SSH gratuito)” en la barra de estado del visor. | S |
| TT-20 | Observabilidad: log de túnel a fichero (`%LOCALAPPDATA%\WoldVirtualP2P3D\logs\tunnel.log`) en lugar de `Debug.WriteLine`/`Console.WriteLine` (perdidos en WinExe), con la causa real del fallo. | S |
| TT-19 | Documentar (y valorar fijar fingerprint de) `StrictHostKeyChecking`/`UserKnownHostsFile`; dejar constancia del riesgo MITM aceptado en túneles efímeros. | S |

**Evidencia (E-FT3):** un fallo simulado del proveedor queda registrado con causa en el log y dispara
reconexión; la UI refleja el modo real; decisión de seguridad escrita.

### FT4 — Verificación (paralelo · M)

| ID | Tarea | Esf. |
|---|---|---|
| TT-21 | xUnit: prueba del **barrido de huérfanos** con PID reciclado (validación de `StartTime`) y de **slots independientes** (no se pisan entre puertos). | M |
| TT-22 | Prueba de ciclo de vida: `Iniciar → obtener URL → caída forzada → reconexión → Detener` sin procesos vivos residuales. | M |
| TT-23 | Puerta de calidad `STM_QA`: regla que detecte nuevos puntos de creación de proceso de túnel fuera del motor unificado (evitar regresión de duplicación). | S |

**Evidencia (E-FT4):** suites xUnit en verde; `dotnet build` 0 errores / 0 advertencias; `STM_QA` bloqueante
en verde.

---

## 5. Decisiones pendientes

| ID | Decisión | Opciones | Recomendación | Bloquea |
|---|---|---|---|---|
| **D1** | ¿Un solo motor `P2PTunnelManager` para todo, o motor + adaptadores? | (a) todo delega en `P2PTunnelManager`; (b) catálogo común pero cada módulo conserva su bucle | **(a)** — menos superficie, elimina la duplicación que causa H-08 | FT2 |
| **D2** | `cloudflared.exe`: ¿embebido o descarga en runtime? | (a) descargar a `%LOCALAPPDATA%`; (b) embebido como recurso | **(a)** — evita engordar el `.exe` y `*.exe` en git | TT-17 |
| **D3** | ¿El health-check debe cerrar y relanzar el túnel, o solo marcar “degradado”? | (a) relanzar; (b) solo avisar | **(a)** para Cloudflare; **(b)** si el proveedor está caído de forma global | TT-15 |
| **D4** | ¿Se fija fingerprint SSH o se mantiene `StrictHostKeyChecking=no`? | (a) mantener (efímero); (b) fijar huella de los hosts conocidos | **(a)** por ahora, documentado; revisar si el túnel pasa a producción | TT-19 |

---

## 6. Secuencia sugerida

| Tramo | Trabajo | Deja en verde |
|---|---|---|
| 1 | FT1 (TT-11, TT-12, TT-13) | túneles simultáneos sin colisión; cero huérfanos; URL muerta deja de anunciarse |
| 2 | FT2 (TT-14, TT-16, TT-17) | un único catálogo de proveedores; reconexión estable |
| 3 | FT3 (TT-15, TT-18, TT-20, TT-19) | auto-reparación + log con causa + UI honesta |
| 4 | FT4 (TT-21…TT-23) en paralelo | pruebas y puerta de calidad antirregresión |

---

## 7. Protocolo de ingeniería (obligatorio)

- Una tarea = una rama (`tunel/TT-11-slot-por-instancia`) = un commit en español con ID = una evidencia.
- Antes de commitear: `git status` y revisar staged; prohibido `\.env$|ghp_|*.exe|*.pck|*.zip`.
- Puertas antes de dar por hecha cualquier tarea de red:
  ```powershell
  cd VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src
  python -m pytest -q
  python -m STM_HRTS.STM_DEF escanear
  cd "VSC#/Visor3Ddesarrollo" ; dotnet build -p:Platform=x64
  # y tras tocar red/túneles: selftests de red y cierre de sesión
  ```
- Lo que no se pueda verificar se marca **«no verificado»**; nada de afirmar verde sin salida adjunta.
- `rebase` (no `merge`) para mantener el historial lineal.

---

## 8. Métricas objetivo

| Métrica | Base 2026-12-07 | Meta |
|---|---|---|
| Slots de PID distintos | 1 (`"p2p"`) compartido por 3 managers | 1 slot por instancia (7890/8545/8766/webnodo) |
| Túneles simultáneos sin colisión | 0 (se matan entre sí) | 3 simultáneos estables |
| Procesos huérfanos tras cierre forzado | ≥ 1 (`P2PWebNode`, `TunnelModule`) | 0 |
| Copias de la lógica de proveedores | 4 | 1 (catálogo único) |
| Auto-reparación del túnel WebNodo | ausente (un solo intento) | watchdog + backoff |
| URL muerta anunciada | hasta cerrar sesión | ≤ 1 ciclo de health-check (~20 s) |
| Log de causa de fallo | `Debug.WriteLine` (perdido) | `tunnel.log` con causa |

---

## 9. Riesgos

| # | Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|---|
| R1 | Cambiar el slot (TT-11) rompe el barrido de huérfanos ya persistidos con `"p2p"` | Media | Medio | Migración tolerante: barrer tanto `"p2p"` como `"p2p-{puerto}"` durante una versión |
| R2 | Unificar motores (FT2) introduce regresiones en el túnel del WebNodo | Media | Alto | Migrar motor por motor con evidencia de dos redes antes de borrar el código antiguo |
| R3 | El health-check genera tráfico y ratelimits del proveedor | Media | Medio | Intervalo ≥ 20 s, HEAD sin cuerpo, backoff ante fallos |
| R4 | Probar sin red real (proveedores colgados en el momento de la prueba) | Media | Medio | Probar con dos redes externas y con `WVP_TUNNEL_PROVIDER` forzado |
| R5 | Deriva de las copias en `Actualizaciones/LCDMWold…v2.8.x` | Media | Bajo | Corregir solo en el árbol canónico; no propagar a snapshots congelados |

---

*Generado el 2026-12-07 a partir del análisis estático directo del árbol en `DevTraeIA` (`873190ec`). Todos los
hallazgos citan ficheros reales del subsistema de túneles; ninguno se dio por reproducido en runtime. No se
modificó ningún fichero del producto para escribir este plan.*
