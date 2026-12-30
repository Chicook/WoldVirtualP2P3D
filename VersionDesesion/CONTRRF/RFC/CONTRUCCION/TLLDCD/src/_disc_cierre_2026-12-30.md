# Cierre de jornada 2026-12-30 — Trabajador IA: **DevQoderIA** — servidor C# unificado, cadena efímera de túneles por Cloudflare y release `WoldVirtualP2P3Dv2.9.12.6`

<!-- English version below -->

## Ficha técnica · Trabajador IA

| Campo | Valor |
|---|---|
| **Trabajador IA** | **DevQoderIA** |
| **Fecha de jornada** | 2026-12-30 (Europe/Madrid) |
| **Entrada** | 11:18 (`9298f9b5`) |
| **Salida** | 14:41 (`9e8d6213`) |
| **Duración total** | **≈ 3 h 23 min** |
| **Rama** | `DevQoderIA` @ `9e8d6213` (sin cambio de rama; push solo a `DevQoderIA`) |
| **Commits del día** | **51** (16 significativos + 35 automáticos `addev`/`adev`/`ADDEV`) |
| **Cambios del día** | 348 ficheros · +7660 / −72400 (346 en `TLLDCD/src` · +7655 / −72395) |
| **Restricción respetada** | Trabajo solo dentro de `TLLDCD/src` y solo en `DevQoderIA`; **ningún merge**; PR #190 actualizado **solo en su cuerpo** (sin comentarios) |
| **Metodología** | Plan por fases F6–F8 (`PLAN_DESARROLLO_DEVQODERIA_2026-12-30.md`, §13.1–§13.8) + verificación local antes de `push` + release con respaldo verificado por digest en remoto |

### Commits significativos (no `addev`)

| Hora | Commit | Qué |
|------|--------|-----|
| 11:18 | `9298f9b5` | **PSNRL efímero**: pesos neuronales volcados a RAM/VRAM al cerrar sesión + plan DevQoderIA 2026-12-30 |
| 11:20 | `99cddcc9` | `docs(plan)`: ampliación 30-12 — `DevTraeIA_rebase_test` NO-MERGE y rama eliminada |
| 12:04 | `439350e3` | **Polvo**: respaldo verificado en release `v2.9.12.5` y limpieza (~27,2 GiB) |
| 12:20 | `6d1217d0` | **F6**: cierre de backlog — integración `mainLCSTM`, triaje xfail ConfigRed y `.gitignore` de informes |
| 12:32 | `1e9dffb5` | **F7**: servidor C# unificado que cablea Python y C# (134/134 verificado) |
| 12:54 | `f5ef65a4` | **F8**: cadena efímera de túneles (`WVP-CADENA-V1`; 157/157 servidor, 5/5 `CadenaEfimera`, 129/129 regresión) |
| 12:56 | `e5025579` | **F8 Cloudflare**: cadena efímera directa por Cloudflare Quick Tunnel (`soloCloudflare`) |
| 13:03 | `85e9ff1e` | **Sesión sin historial**: perfil `cloudflared` efímero y purga al cerrar sesión (60/60 tests, 157/157 servidor) |
| 13:25 | `2d224ee7` | `fix(stm_def)`: quitar imports del cargador retirado reintroducidos por el merge |
| 13:40 | `b738dfd7` | `fix(visor)`: WebNodo sin 500 en `HEAD` y margen DNS Cloudflare; paquete 2.9.12.6 recompilado |
| 13:45 | `f62e9d1b` | `fix(p2ptunnel)`: `dns-pendiente` en Cloudflare ya no relanza el túnel en bucle |
| 13:52 | `3165736c` | `fix(tuneles)`: `dns-pendiente` tampoco relanza en `SupervisorRotacion` ni en la validación WebNodo de `MainWindow` |
| 14:11 | `90afe8bf` | `fix(sesion)`: `EsTunelPublicoPropio` normaliza URL/host y `TryParseConnectionTarget` acepta `ws://` y `wss://` (isla ausente) |
| 14:16 | `778940ee` | **Entrega**: paquete 2.9.12.6 quinta recompilación (`7def6b65`) con arreglo de isla ausente |
| 14:29 | `bd003c86` | **Release** `WoldVirtualP2P3Dv2.9.12.6` publicada; `release.json` alineado al tag real |
| 14:41 | `9e8d6213` | **Cierre**: respaldo de la jornada subido y verificado, limpieza (7,24 GiB) y retirada de staging (plan §13.8) |

---

## Cómo se ha invertido la jornada (con código)

La jornada ha tenido cuatro patas: **(1)** cerrar el ciclo de vida de los datos con PSNRL efímero, **(2)** cablear todo el código Python y C# en un único servidor, **(3)** la cadena efímera de túneles por Cloudflare y la sesión sin historial, y **(4)** dejar una release publicada, verificada y respaldada. Además se resolvieron los fallos de campo que aparecieron al probar el visor con el dueño.

### 1) PSNRL efímero · los pesos no sobreviven a la sesión

`9298f9b5` añade `STM_CH/STM_herramientas/pesos_efimeros.py` (564 líneas): al cerrar sesión se examina PSNRL, se retiene una copia de los pesos en la RAM del proceso con huella SHA-256, se intenta copiar a VRAM con el primer backend GPU real y se redacta un informe `.md` en `informes_psnrl` (carpeta hermana, fuera de PSNRL) antes de vaciar PSNRL. El ledger H1 no se toca. Honestidad por contrato: si no hay GPU, se dice.

```python
def _enviar_a_ram(clave: str, psnrl: Path, examinados: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Retiene una copia de los pesos en la memoria del proceso."""
    ...
    sello = resumen.hexdigest()
    registro = {
        "clave": clave, "creado": time.time(), "psnrl": str(psnrl),
        "bytes": bytes_totales, "sha256": sello, "archivos": archivos, "pesos": pesos,
    }
    with _LOCK:
        _ENVIOS_RAM.append(registro)
        del _ENVIOS_RAM[:-MAX_ENVIOS_RAM]
    return {"ok": True, "bytes": bytes_totales, "sha256": sello, "clave": clave, ...}

def _enviar_a_vram(examinados: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Intenta copiar los pesos a VRAM con el primer backend GPU real.

    Honesto por construccion: sin backend devuelve ``disponible=False`` y el
    motivo; nunca simula un envio que no ha ocurrido.
    """
    try:
        import torch
        if torch.cuda.is_available():
            ...
            tensor = torch.frombuffer(bytearray(item["datos"]), dtype=torch.uint8).to("cuda")
            ...
            return {"ok": True, "disponible": True, "backend": "torch.cuda", ...}
```

### 2) F7 · un solo servidor C# que cablea todo Python y C#

`VSC#/servidor/WoldVirtual.ServidorUnificado.csproj` (Web SDK net8.0, `EnableDefaultCompileItems=false`): `Program.cs` + `Modulos/**/*.cs` enlazan como fuente los módulos del servidor antiguo y piezas del visor. Doce módulos registrados y arrancados en orden intencional; `verificar_servidor.py` los ejerce contra la dll real con dobles TCP/HTTP y directorios temporales (**157/157**).

```csharp
builder.Services.AddSingleton<BlockchainModule>();
builder.Services.AddSingleton<DaoModule>();
builder.Services.AddSingleton<TunnelModule>();
builder.Services.AddSingleton<SesionModule>(_ => { ... });
builder.Services.AddSingleton<LuciaModule>();
builder.Services.AddSingleton<BlockchainOficialModule>();
builder.Services.AddSingleton<PsnrlModule>();
builder.Services.AddSingleton<OrquestadorModule>();
builder.Services.AddSingleton<RedModule>();
builder.Services.AddSingleton<ChatModule>();
builder.Services.AddSingleton<CadenaEfimeraModule>();
builder.Services.AddSingleton<PuenteArchivosModule>();
...
// Orden intencional de inicio: cadena local, presencia DAO, cableado Python
// (LucIA, blockchain oficial, PSNRL, orquestador), relay de chat, puente IPC
// y, por último, el túnel efímero.
await blockchainModule.IniciarAsync(stop);
await daoModule.IniciarAsync(stop);
await luciaModule.IniciarAsync(stop);
await oficialModule.IniciarAsync(stop);
await psnrlModule.IniciarAsync(stop);
await orquestadorModule.IniciarAsync(stop);
await chatModule.IniciarAsync(stop);
await ipcModule.StartAsync(stop);

var ipcOnly = Environment.GetEnvironmentVariable("WVP_IPC_ONLY") == "1";
if (!ipcOnly) await tunnelModule.IniciarAsync(port, stop);
else Console.WriteLine("[servidor] Modo IPC local: HTTP y túneles desactivados.");
```

### 3) F8 · cadena efímera de túneles `WVP-CADENA-V1`

El usuario 1 crea su túnel y lanza una señal firmada; el 2 se conecta al túnel del 1 y lanza la suya; el 3 al del 2, y así sucesivamente como blockchain efímera. `RedP2P/CadenaEfimera.cs` (268 líneas) encadena cada eslabón con el hash del anterior y valida firma ECDSA P-256 (`SenalTunel`), URL normalizada del padre, anti-replay (`tunel_repetido`) y tope (`MaximoEslabones`). `CadenaEfimeraModule` lo sirve por `/api/cadena/*` y por IPC.

```csharp
public static string CalcularHash(int indice, string anterior, string conectadoA, SenalTunelPublicada senal)
{
    string canonico = string.Join("|",
        Marca, indice.ToString(CultureInfo.InvariantCulture), anterior ?? "",
        NormalizarUrl(conectadoA), senal.NodoId ?? "", senal.TunelId ?? "",
        senal.Url ?? "", senal.Ws ?? "", senal.Emitida ?? "", senal.Firma ?? "");
    return CriptoSegura.Sha256Hex(canonico);
}
```

```csharp
if (_eslabones.Count == 0)
{
    if (conectado.Length > 0) return ResultadoCadena.Fallo("padre_desconocido", ...);
    anterior = HashGenesis;          // new('0', SenalTunel.LongitudNodoId)
}
else
{
    EslabonCadenaEfimera cabeza = _eslabones[^1];
    if (conectado.Length == 0) return ResultadoCadena.Fallo("padre_requerido", ...);
    if (!string.Equals(conectado, NormalizarUrl(cabeza.Url), ...))
        return esAnterior ? ResultadoCadena.Fallo("padre_no_es_cabeza", ...)
                          : ResultadoCadena.Fallo("padre_desconocido", ...);
    anterior = cabeza.Hash;
}
```

**Lección de open source:** igual que en un bloque de blockchain, cambiar un solo campo de un eslabón rompe su hash y todos los posteriores (`Verificar()` recomputa la cadena desde `HashGenesis`). 5/5 `CadenaEfimeraTests`, 157/157 servidor, 129/129 regresión P2P.

### 4) Decisión del dueño · directamente con Cloudflare Quick Tunnel

A petición expresa («si puede ser directamente con cloudflare… mejor que mejor»), el flujo de cadena usa solo Cloudflare Quick Tunnel: sin rotación a proveedores SSH y con `cloudflared.exe` descargado al primer intento. Los demás motores conservan el catálogo con Cloudflare primero y SSH después.

```csharp
public static IReadOnlyList<ProveedorTunel> ObtenerSoloCloudflare()
{
    string? cf = ResolverCloudflared();
    return new[]
    {
        new ProveedorTunel(
            ClaveCloudflare, "Cloudflare Quick Tunnel", cf ?? "cloudflared",
            ArgsCloudflare, PatronCloudflare, TimeoutCloudflareMs, true,
            UmbralFallos: int.MaxValue,
            Cuarentena: TimeSpan.FromSeconds(20))
    };
}
```

### 5) Sesión sin historial · que Cloudflare no reconozca el mismo PC

`RedP2P/Tuneles/EstadoSesionTunel.cs` da a cada sesión un perfil `cloudflared` efímero propio (`cf-sesion-<guid>` en `%TEMP%`) y, al cerrar, borra todo el historial local: perfil de sesión, `~/.cloudflared`, PIDs, identidad del nodo, `canal_local.json`, `p2p_session.json` y `session_host.txt`.

```csharp
public static void AplicarPerfilEfimero(ProcessStartInfo psi)
{
    ...
    psi.Environment["HOME"] = dir;
    psi.Environment["USERPROFILE"] = dir;
    psi.Environment["APPDATA"] = roaming;
    psi.Environment["LOCALAPPDATA"] = local;
}

public static IReadOnlyList<string> LimpiarHistorialSesion()
{
    ...
    if (dirSesion != null) BorrarCarpeta(dirSesion, eliminados);
    BorrarCarpeta(Path.Combine(RaizUsuario, ".cloudflared"), eliminados);
    if (Env("WVP_CLOUDFLARE_HOME") == null)
        BorrarCarpeta(Path.Combine(RaizPerfil, "cloudflared"), eliminados);
    eliminados.AddRange(TunnelProcessRegistry.OlvidarTodos());
    string? rutaId = IdentidadNodo.OlvidarCompartida();
    ...
}
```

### 6) Lecciones de campo · los fallos que salieron al probar el visor

Tras las pruebas del dueño se encadenaron cinco arreglos y cinco recompilaciones del paquete:

- **`dns-pendiente` no es un túnel caído** (`P2PTunnelManager.cs`): con Cloudflare, un subdominio recién creado puede tardar en propagarse; relanzar el túnel solo crearía otro subdominio con el mismo retraso y gastaría cuota (429). Se registra un aviso cada 60 s (`HealthAvisoDnsSeg`) y el túnel sigue publicado. Misma protección en `SupervisorRotacion` y en la validación WebNodo de `MainWindow.Red`.

```csharp
else if (salud.Motivo == "dns-pendiente" && cand.EsCloudflare)
{
    DateTime ahora = DateTime.UtcNow;
    if (ultimoAvisoDns == DateTime.MinValue ||
        (ahora - ultimoAvisoDns).TotalSeconds >= HealthAvisoDnsSeg)
    {
        ultimoAvisoDns = ahora;
        TunelLog.Info($"[P2PTunnel] Esperando propagación DNS local para {url}; el túnel sigue publicado y no se relanza.");
    }
}
```

- **WebNodo y `HEAD`** (`Services/WebNodoService.cs:1024`): HttpListener rechaza con `ProtocolViolationException` cualquier byte escrito en un `HEAD` (longitud forzada a 0), lo que devolvía 500 a los health-checks de los túneles. Ahora se conserva la longitud anunciada pero sin cuerpo.

```csharp
// HttpListener rechaza con ProtocolViolationException cualquier byte escrito
// en un HEAD (Content-Length forzado a 0): los health-check de los túneles
// usan HEAD, así que se conserva la longitud anunciada pero sin cuerpo.
bool esHead = string.Equals(req.HttpMethod, "HEAD", StringComparison.OrdinalIgnoreCase);
...
if (!esHead) await res.OutputStream.WriteAsync(prohibido, 0, prohibido.Length);
```

- **«La isla desaparece»** (`HerraMientas/MainWindow.Red.cs:507` + `MTBGT/WoldVirtualP2P3D/gdscrip/ChunkManager.gd`): el anfitrión escribía su propia IP LAN como destino en `p2p_session.json` y Godot entraba como cliente explícito de un anfitrión que no aceptaba conexiones locales → mundo sin isla. `ResolverDestinoSesion` decide el destino: sin invitación explícita se es anfitrión local; con invitación a loopback o al propio túnel público, también. `TryParseConnectionTarget` acepta `ws://` y `wss://`.

```csharp
internal static (string PeerUrl, string RemoteIp, int RemotePort, bool EsClienteRemoto) ResolverDestinoSesion(
    string? hostSesionUrl, string? urlAmigoPendiente, string? urlPublicaPropia)
{
    const int puertoPorDefecto = 8911;
    string invitacion = (urlAmigoPendiente ?? "").Trim();
    if (invitacion.Length == 0) return ("", "", puertoPorDefecto, false);

    string peerUrl = !string.IsNullOrWhiteSpace(hostSesionUrl) ? hostSesionUrl.Trim() : invitacion;
    if (!TryParseConnectionTarget(peerUrl, out string host, out int port) || string.IsNullOrEmpty(host))
        return ("", "", puertoPorDefecto, false);
    if (EsLoopback(host) || EsTunelPublicoPropio(host, urlPublicaPropia))
        return ("", "", puertoPorDefecto, false);
    return (peerUrl, host, port, true);
}
```

```gdscript
	_broadcast_roster()
	# En modo local no hay anfitrión que anunciar en p2p_session.json.
	if not modo_local:
		_escribir_host_sesion(_mi_url)
```

- **`STM_DEF` no arrancaba** (`2d224ee7`): un merge había reintroducido imports del cargador retirado; se quitaron y el árbol de tests volvió a verde.

### 7) Entrega · release `WoldVirtualP2P3Dv2.9.12.6`, respaldo y limpieza

Publicada con autorización expresa del dueño (tag literal sin `v`; target `bd003c86`; 2026-12-30 13:29:59Z; `--latest`) con **11 assets**, todos verificados por digest en remoto antes de limpiar:

| Artefacto | Tamaño | SHA-256 (prefijo) |
|---|---|---|
| `WoldVirtualP2P3Dv2.9.12.6.exe` | 828 472 800 B | `7def6b65…` |
| `WoldVirtualServidorUnificado_v2.9.12.6_win-x64.zip` | 41 697 272 B | `bd1cf074…` |
| `release.json` / `SHA256SUMS` | 668 B / 292 B | `1ec7eb71…` / `b532495a…` |
| `Respaldo_DevQoderIA_2026-12-30_fuente_v2.9.12.6.zip` | 347 573 B | `fd39dbc2…` |
| `Respaldo_…_builds_v2.9.12.6_part01/02/03.zip` | 1 096 642 922 / 1 367 661 507 / 96 019 617 B | `1a138679…` / `fa014520…` / `7360dbfb…` |
| `Respaldo_…_MANIFIESTO.tsv` (1867 filas) / `RESUMEN.json` / `SHA256SUMS.txt` | 432 261 / 2 768 / 715 B | `d08e24a8…` / `0c981dc0…` / `f06904fb…` |

Nota OTA: el `.exe` suelto del servidor **no** se sube como asset (misma versión 2.9.12.6 y `ElegirAsset` desempata por orden de assets). Después se liberó el staging y los binarios locales del paquete: **7 773 272 556 B (7,24 GiB)**, que sumados a la limpieza del polvo de la mañana (29 169 041 113 B, respaldada en la release `v2.9.12.5`) dejan **≈ 36,9 GB (34,4 GiB) liberados hoy**. La deuda técnica de la jornada quedó en la issue **#279** (24 filas, ES+EN).

---

## Verificación (sin maquillaje)

| Comprobación | Resultado |
|---|---|
| `pytest tests/STM_test1` | **72 passed, 10 xfailed, 0 failed** |
| `verificar_servidor.py` (dll real + stubs TCP LucIA / HTTP oficial) | **157/157** |
| `dotnet build -c Release --no-incremental VSC#/servidor` | **0 errores, 0 advertencias** |
| `dotnet test` filtrado Host/Red/Tuneles/Rotacion/Conexion | **116/116** |
| `dotnet test` suite completa (`SkipGodotAssets=true`, `DOTNET_ROLL_FORWARD=Major`) | **261/262** (único fallo: `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, ambiental preexistente) |
| Selftests del exe sin renombrar | `--update-selftest` **4/4** · `--seguridad-selftest` **25/25** · `--webnodo-selftest` **0 fallos** |
| Release `WoldVirtualP2P3Dv2.9.12.6` | **11 assets** con digest SHA-256 verificado en remoto |
| Limpieza posterior | **7 773 272 556 B** liberados |

Prueba real pendiente: la cadena efímera y la sesión sin historial están verificadas con dobles (TCP/HTTP) y pruebas de lógica pura; falta validarlas con 2–3 PCs en red real, que es exactamente lo que propone el punto 3 de la invitación.

---

## Llamada al debate y al monitoreo de la deuda técnica

Desde este cierre se invita a la comunidad, a `DevQoderIA` y a las ramas de desarrollo y monitoreo a:

1. **Probar la release** [`WoldVirtualP2P3Dv2.9.12.6`](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6): su descripción (ES+EN) trae los 7 pasos de prueba.
2. **Monitorear la deuda técnica** del issue [#279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279): 24 deudas verificadas (tag OTA sin `v`, empate en `ElegirAsset`, release manual de 5 builds, respaldo de 2,5 GB en la release, dos servidores C#, pruebas con stubs, cadena en RAM, política doble de túneles, purga global `~/.cloudflared`, GDScript sin probar en motor, VRAM no implementada, etc.).
3. **Validar en red real (2–3 PCs)**: la cadena efímera de túneles y la rotación de identidad/sesión.
4. **Reproducir la medición** antes de opinar:

```bash
git fetch origin
git log --oneline 254fac31..9e8d6213 | wc -l          # 51 commits
python -B VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/VSC#/servidor/pruebas/verificar_servidor.py
gh release view WoldVirtualP2P3Dv2.9.12.6 --json assets --jq '.assets[] | "\(.name)\t\(.size)\t\(.digest)"'
```

5. **Debate del PR [#190](https://github.com/Chicook/WoldVirtualP2P3D/pull/190)**: su cuerpo se actualizó hoy (ES/EN, sin comentarios nuevos) con el veredicto **se conserva como informe; NO requiere integración** (`CONFLICTING/DIRTY`, `ahead_by 308`, `behind_by 164`, `diverged`, merge-base `74503cc1`) y la tabla de vigencia de lo publicado el 04-12. ⚠️ `origin/DevOpenCodeIA` sigue conteniendo el dropper `STM_DEF/utils/session.py`: **jamás re-aceptar**.

---

## Tareas pendientes (para la próxima jornada)

- [ ] **Prueba real con 2–3 PCs** de la cadena efímera `WVP-CADENA-V1` y de la sesión sin historial.
- [ ] **Decisiones ⚑ del dueño** del debate de versionado del protocolo P2P (P-01…P-08, sin implementar).
- [ ] **Reducir la deuda de #279** (24 filas): tag OTA, release reproducible, servidor sin `P2PTunnelManager`, VRAM real, GDScript en motor, etc.
- [ ] **PR #190**: mantenerlo como informe; su cierre o integración no es de esta rama.
- [ ] Residuo menor: alias muerto `core_he(*a, **k)` en el espejo ENRN de `celebro_3D` (sombreado por la definición real posterior; no rompe).
- [ ] `src/VERSION.json` sigue `2.9.12` mientras el ejecutable publicado es `2.9.12.6` (documentado en #279).

---

## Materiales entregados hoy

- **Release `WoldVirtualP2P3Dv2.9.12.6`:** https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6
- **Issue de deuda técnica (ES/EN):** https://github.com/Chicook/WoldVirtualP2P3D/issues/279
- **PR #190 (cuerpo actualizado ES/EN, sin comentarios):** https://github.com/Chicook/WoldVirtualP2P3D/pull/190
- **Plan de la jornada (§13.1–§13.8):** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/PLAN_DESARROLLO_DEVQODERIA_2026-12-30.md`
- **Notas de cambio y README de la release:** `TLLDCD/src/VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/`
- **Commits clave:** `9298f9b5` (entrada) · `439350e3` (polvo) · `6d1217d0` (F6) · `1e9dffb5` (F7) · `f5ef65a4`, `e5025579` (F8 + Cloudflare) · `85e9ff1e` (sesión) · `b738dfd7`, `f62e9d1b`, `3165736c`, `90afe8bf`, `778940ee` (arreglos del visor) · `bd003c86` (release) · `9e8d6213` (salida)

---
---

# Workday close 2026-12-30 — AI worker: **DevQoderIA** — unified C# server, Cloudflare ephemeral tunnel chain and `WoldVirtualP2P3Dv2.9.12.6` release

## AI worker data sheet

| Field | Value |
|---|---|
| **AI worker** | **DevQoderIA** |
| **Workday date** | 2026-12-30 (Europe/Madrid) |
| **Clock-in** | 11:18 (`9298f9b5`) |
| **Clock-out** | 14:41 (`9e8d6213`) |
| **Total duration** | **≈ 3 h 23 min** |
| **Branch** | `DevQoderIA` @ `9e8d6213` (no branch switch; push to `DevQoderIA` only) |
| **Commits today** | **51** (16 significant + 35 automatic `addev`/`adev`/`ADDEV`) |
| **Day changes** | 348 files · +7660 / −72400 (346 in `TLLDCD/src` · +7655 / −72395) |
| **Constraint respected** | Work only inside `TLLDCD/src` and only on `DevQoderIA`; **no merge**; PR #190 updated **body only** (no comments) |
| **Method** | Phase plan F6–F8 (`PLAN_DESARROLLO_DEVQODERIA_2026-12-30.md`, §13.1–§13.8) + local verification before `push` + release with backup digest-verified remotely |

### Significant commits (non-`addev`)

| Time | Commit | What |
|------|--------|------|
| 11:18 | `9298f9b5` | **Ephemeral PSNRL**: neural weights dumped to RAM/VRAM on session close + DevQoderIA 2026-12-30 plan |
| 11:20 | `99cddcc9` | `docs(plan)`: 30-12 addendum — `DevTraeIA_rebase_test` NO-MERGE and branch deleted |
| 12:04 | `439350e3` | **Dust**: backup verified in release `v2.9.12.5` and cleanup (~27.2 GiB) |
| 12:20 | `6d1217d0` | **F6**: backlog closure — `mainLCSTM` integration, ConfigRed xfail triage and reports `.gitignore` |
| 12:32 | `1e9dffb5` | **F7**: unified C# server wiring Python and C# (134/134 verified) |
| 12:54 | `f5ef65a4` | **F8**: ephemeral tunnel chain (`WVP-CADENA-V1`; 157/157 server, 5/5 `CadenaEfimera`, 129/129 regression) |
| 12:56 | `e5025579` | **F8 Cloudflare**: ephemeral chain straight through Cloudflare Quick Tunnel (`soloCloudflare`) |
| 13:03 | `85e9ff1e` | **History-free session**: ephemeral `cloudflared` profile and purge on session close (60/60 tests, 157/157 server) |
| 13:25 | `2d224ee7` | `fix(stm_def)`: drop imports of the retired loader reintroduced by the merge |
| 13:40 | `b738dfd7` | `fix(viewer)`: WebNodo without 500 on `HEAD` and Cloudflare DNS grace; 2.9.12.6 package rebuilt |
| 13:45 | `f62e9d1b` | `fix(p2ptunnel)`: `dns-pendiente` on Cloudflare no longer relaunches the tunnel in a loop |
| 13:52 | `3165736c` | `fix(tunnels)`: `dns-pendiente` no longer relaunches in `SupervisorRotacion` nor in `MainWindow` WebNodo validation |
| 14:11 | `90afe8bf` | `fix(session)`: `EsTunelPublicoPropio` normalizes URL/host and `TryParseConnectionTarget` accepts `ws://` and `wss://` (missing island) |
| 14:16 | `778940ee` | **Delivery**: 2.9.12.6 package fifth rebuild (`7def6b65`) with missing-island fix |
| 14:29 | `bd003c86` | **Release** `WoldVirtualP2P3Dv2.9.12.6` published; `release.json` aligned with the real tag |
| 14:41 | `9e8d6213` | **Close**: day's backup uploaded and verified, cleanup (7.24 GiB) and staging removal (plan §13.8) |

---

## How the workday was spent (with code — fragments above)

The day had four legs: **(1)** closing the data lifecycle with ephemeral PSNRL, **(2)** wiring all the Python and C# code into one server, **(3)** the Cloudflare ephemeral tunnel chain and the history-free session, and **(4)** leaving a published, verified and backed-up release. The field failures found while the owner tested the viewer were also fixed.

### 1) Ephemeral PSNRL · weights do not survive the session

`9298f9b5` adds `STM_CH/STM_herramientas/pesos_efimeros.py` (564 lines): on session close PSNRL is scanned, a copy of the weights is retained in process RAM with a SHA-256 digest, a VRAM copy is attempted with the first real GPU backend (torch.cuda or cupy) and an `.md` report is written to `informes_psnrl` (sibling folder, outside PSNRL) before PSNRL is wiped. The H1 ledger is untouched. Honesty by contract: if there is no GPU, it says so — `disponible=False` plus the reason; a transfer that did not happen is never simulated.

### 2) F7 · one C# server wiring all Python and C#

`VSC#/servidor/WoldVirtual.ServidorUnificado.csproj` (Web SDK net8.0, `EnableDefaultCompileItems=false`): `Program.cs` + `Modulos/**/*.cs` source-link the old server's modules and viewer pieces. Twelve modules registered and started in an intentional order; `verificar_servidor.py` exercises them against the real dll with TCP/HTTP doubles and temporary directories (**157/157**). `WVP_IPC_ONLY=1` starts it without a tunnel (local mode); `/api/health` lists the 12 modules.

### 3) F8 · ephemeral tunnel chain `WVP-CADENA-V1`

User 1 creates a tunnel and emits a signed signal; user 2 connects to user 1's tunnel and emits their own; user 3 to user 2's, and so on as an ephemeral blockchain. `RedP2P/CadenaEfimera.cs` (268 lines) chains each link with the previous hash and validates the ECDSA P-256 signature (`SenalTunel`), the parent's normalized URL, anti-replay (`tunel_repetido`) and the cap (`MaximoEslabones`). `CadenaEfimeraModule` serves it over `/api/cadena/*` and IPC. **Open-source lesson:** as in a blockchain block, changing a single field of a link breaks its hash and every later one (`Verificar()` recomputes the chain from `HashGenesis`). 5/5 `CadenaEfimeraTests`, 157/157 server, 129/129 P2P regression.

### 4) Owner decision · straight through Cloudflare Quick Tunnel

On express owner request, the chain flow uses Cloudflare Quick Tunnel only: no rotation to SSH providers and `cloudflared.exe` downloaded on first attempt (`ObtenerSoloCloudflare`, `UmbralFallos: int.MaxValue`, only an explicit 429 cools it for 20 s). The other engines keep the fallback catalog with Cloudflare first and SSH second.

### 5) History-free session · Cloudflare does not recognise the same PC

`RedP2P/Tuneles/EstadoSesionTunel.cs` gives each session its own ephemeral `cloudflared` profile (`cf-sesion-<guid>` in `%TEMP%`) and, on close, wipes all local history: session profile, `~/.cloudflared`, PIDs, node identity, `canal_local.json`, `p2p_session.json` and `session_host.txt`, so no history from a previous session survives.

### 6) Field lessons · failures found while testing the viewer

After the owner's tests, five fixes and five package rebuilds were chained:

- **`dns-pendiente` is not a dead tunnel** (`P2PTunnelManager.cs`): on Cloudflare a freshly created subdomain may take time to propagate; relaunching would only create another subdomain with the same delay and burn quota (429). A notice is logged every 60 s (`HealthAvisoDnsSeg`) and the tunnel stays published; same guard in `SupervisorRotacion` and in the `MainWindow.Red` WebNodo validation.
- **WebNodo and `HEAD`** (`Services/WebNodoService.cs:1024`): HttpListener rejects any byte written on a `HEAD` (length forced to 0) with `ProtocolViolationException`, which returned 500 to tunnel health-checks. Now the announced length is kept but no body is written (`esHead` guards every body write, including 429s and downloads).
- **"The island disappears"** (`MainWindow.Red.cs:507` + `ChunkManager.gd`): the host wrote its own LAN IP as destination in `p2p_session.json`, and Godot entered as an explicit client of a host that did not accept local connections → world without island. `ResolverDestinoSesion` decides the destination: without an explicit invitation it is a local host; an invitation to loopback or to its own public tunnel is also local. `TryParseConnectionTarget` accepts `ws://` and `wss://`; in local mode `ChunkManager.gd` no longer writes `session_host.txt`.
- **`STM_DEF` would not start** (`2d224ee7`): a merge had reintroduced imports of the retired loader; they were removed and the test tree went back to green.

### 7) Delivery · release `WoldVirtualP2P3Dv2.9.12.6`, backup and cleanup

Published with the owner's express authorisation (literal tag without `v`; target `bd003c86`; 2026-12-30 13:29:59Z; `--latest`) with **11 assets**, all digest-verified remotely before cleanup: exe `828,472,800 B` `7def6b65…`, unified server zip `41,697,272 B` `bd1cf074…`, `release.json` 668 B, `SHA256SUMS` 292 B, and 7 backup files (`Respaldo_DevQoderIA_2026-12-30_*`: source 347,573 B `fd39dbc2…`; build parts 1,096,642,922 / 1,367,661,507 / 96,019,617 B `1a138679…` / `fa014520…` / `7360dbfb…`; `MANIFIESTO.tsv` 432,261 B with 1,867 rows `d08e24a8…`; `RESUMEN.json` 2,768 B `0c981dc0…`; `SHA256SUMS.txt` 715 B `f06904fb…`). OTA note: the loose server `.exe` is **not** uploaded as an asset (same 2.9.12.6 version and `ElegirAsset` breaks ties by asset order). Afterwards staging and local package binaries were freed: **7,773,272,556 B (7.24 GiB)**, which added to the morning dust cleanup (29,169,041,113 B, backed up in release `v2.9.12.5`) leaves **≈ 36.9 GB (34.4 GiB) freed today**. The day's technical debt went to issue **#279** (24 rows, ES+EN).

---

## Verification (no makeup)

| Check | Result |
|---|---|
| `pytest tests/STM_test1` | **72 passed, 10 xfailed, 0 failed** |
| `verificar_servidor.py` (real dll + TCP LucIA / HTTP official stubs) | **157/157** |
| `dotnet build -c Release --no-incremental VSC#/servidor` | **0 errors, 0 warnings** |
| `dotnet test` filtered Host/Red/Tuneles/Rotacion/Conexion | **116/116** |
| `dotnet test` full suite (`SkipGodotAssets=true`, `DOTNET_ROLL_FORWARD=Major`) | **261/262** (only failure: `AppExtractorTests.CacheValida_SeReutilizaSinExtraer`, pre-existing environmental) |
| Exe selftests (unrenamed) | `--update-selftest` **4/4** · `--seguridad-selftest` **25/25** · `--webnodo-selftest` **0 failures** |
| Release `WoldVirtualP2P3Dv2.9.12.6` | **11 assets** with SHA-256 digest verified remotely |
| Post-release cleanup | **7,773,272,556 B** freed |

Real-world test pending: the ephemeral chain and the history-free session are verified with doubles (TCP/HTTP) and pure-logic tests; validating them with 2–3 PCs on a real network is exactly what point 3 of the invitation proposes.

---

## Call for the debate and technical-debt monitoring

This close invites the community, `DevQoderIA` and the development and monitoring branches to:

1. **Test the release** [`WoldVirtualP2P3Dv2.9.12.6`](https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6): its ES+EN description includes the 7 test steps.
2. **Monitor the technical debt** in issue [#279](https://github.com/Chicook/WoldVirtualP2P3D/issues/279): 24 verified debts (OTA tag without `v`, `ElegirAsset` tie, manual 5-build release, 2.5 GB backup in the release, two C# servers, stub-based tests, in-RAM chain, double tunnel policy, global `~/.cloudflared` purge, GDScript untested in engine, VRAM not implemented, etc.).
3. **Validate on a real network (2–3 PCs)**: the ephemeral tunnel chain and the identity/session rotation.
4. **Reproduce the measurement** before arguing: run the commands listed in the Spanish section (`git log --oneline 254fac31..9e8d6213 | wc -l`, `verificar_servidor.py`, `gh release view …`).
5. **PR [#190](https://github.com/Chicook/WoldVirtualP2P3D/pull/190) debate**: its body was updated today (ES/EN, no new comments) with the verdict **kept as a report; it does NOT require integration** (`CONFLICTING/DIRTY`, `ahead_by 308`, `behind_by 164`, `diverged`, merge-base `74503cc1`) and the validity table of what was published on 2026-12-04. ⚠️ `origin/DevOpenCodeIA` still contains the dropper `STM_DEF/utils/session.py`: **never re-accept**.

---

## Pending tasks (next workday)

- [ ] **Real-world test with 2–3 PCs** of the `WVP-CADENA-V1` ephemeral chain and the history-free session.
- [ ] **Owner ⚑ decisions** on the P2P protocol versioning debate (P-01…P-08, unimplemented).
- [ ] **Reduce the debt in #279** (24 rows): OTA tag, reproducible release, server without `P2PTunnelManager`, real VRAM, GDScript in engine, etc.
- [ ] **PR #190**: keep it as a report; closing or integrating it is not this branch's job.
- [ ] Minor residue: dead `core_he(*a, **k)` alias in the `celebro_3D` ENRN mirror (shadowed by the real definition below; harmless).
- [ ] `src/VERSION.json` stays `2.9.12` while the published executable is `2.9.12.6` (documented in #279).

---

## Deliverables produced today

- **Release `WoldVirtualP2P3Dv2.9.12.6`:** https://github.com/Chicook/WoldVirtualP2P3D/releases/tag/WoldVirtualP2P3Dv2.9.12.6
- **Technical debt issue (ES/EN):** https://github.com/Chicook/WoldVirtualP2P3D/issues/279
- **PR #190 (ES/EN body updated, no comments):** https://github.com/Chicook/WoldVirtualP2P3D/pull/190
- **Workday plan (§13.1–§13.8):** `VersionDesesion/CONTRRF/RFC/CONTRUCCION/TLLDCD/src/STM_DOC/Otros_documentos/PLAN_DESARROLLO_DEVQODERIA_2026-12-30.md`
- **Release changelog and README:** `TLLDCD/src/VSC#/Visor3Ddesarrollo/Actualizaciones/WoldVirtualP2P3Dv2.9.12.6/`
- **Key commits:** `9298f9b5` (clock-in) · `439350e3` (dust) · `6d1217d0` (F6) · `1e9dffb5` (F7) · `f5ef65a4`, `e5025579` (F8 + Cloudflare) · `85e9ff1e` (session) · `b738dfd7`, `f62e9d1b`, `3165736c`, `90afe8bf`, `778940ee` (viewer fixes) · `bd003c86` (release) · `9e8d6213` (clock-out)
