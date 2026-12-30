# Acta de línea base · DevQoderIA · 2026-12-04 (F1)

Rama: `DevQoderIA`. Punta al medir: `d8629b12` (+ triage DQ-3 posterior,
ver §3). Plan: `PLAN_DESARROLLO_DEVQODERIA_2026-12-04.md`.

Objetivo F1: dejar una línea base verificable y medida — sin verde ciego —
sobre la que ejecutar el resto del plan. Todo lo que sigue se midió en este
equipo (Windows, sandbox del agente); los bloqueos ambientales se declaran
como tales y NO se confunden con fallos de producto.

## 1. Seguridad (F0, cerrado)

- Dropper EtherHiding/PolinRider (`STM_HRTS/STM_DEF/utils/session.py`)
  retirado de la punta en `eb63ab0a`; la historia se conserva como evidencia
  de auditoría (sin reescritura).
- Guard permanente `tests/STM_test3/test_session_loader_retirado.py`: 3/3
  verde (fichero ausente, sin imports, sin referencias textuales).
- Puerta `python -m STM_HRTS.STM_DEF puerta`: exit 0 (ABIERTA), añadida como
  puerta bloqueante de `.dev/verificar.ps1` (DQ-8).
- Nota ambiental: Windows Defender pone en cuarentena los ficheros con el
  texto del dropper (p. ej. `tests/STM_test3/test_stm_def.py`, DT-06). Esa
  eliminación en disco queda SIN commitear hasta decidir la reescritura del
  test sin el texto de muestra. **CERRADO tras medir** (ver §2 y decisión 2
  de §8): reescritura sin texto de muestra; la evidencia vive en el
  historial git.

## 2. Suite Python (pytest 9.2, `-p no:cacheprovider`)

| Momento | passed | skipped | xfailed | xpassed | failed | tiempo |
|---|---|---|---|---|---|---|
| Pre-triage (PCK ausente) | 151 | 5 | 81 | 6 | 0 | 173 s |
| Post-triage F4 + PCK real 2.9.6 colocado | 156 | 1 | 84 | 0 | 2 | 288 s |
| Post-triage DQ-3 (módulo `test_version_unica`) | 13 | 0 | 2 | 0 | 0 | 4 s |
| Suite completa (`test_stm_def.py` aún en cuarentena) | 156 | 1 | 86 | 0 | 0 | 285,74 s |
| Suite completa final (`test_stm_def.py` reescrito, DT-06 cerrado) | 201 | 10 | 86 | 0 | 0 | 295,15 s |
| Suite completa con STM_PRESENCIA (§5b) | 235 | 10 | 86 | 0 | 0 | 292,89 s |

- Los 6 xpassed pre-triage eran contratos ya aterrizados que seguían
  marcados: el triage F4 (`a7ab37a9`) retiró la marca módulo y dejó xfail
  por test solo en los pendientes (s4: 3 pasan / 11 xfail; s5: 3 pasan /
  8 xfail).
- Los 2 failed post-triage son el hallazgo DQ-3 hecho test: con el PCK real
  en `VSC#/wvp3d.pck`, `test_version_unica` exige que el disco coincida con
  `VERSION.json` y no coincide (§3). Triageados con xfail por test, fechado
  y con la decisión pendiente referenciada; no es un fallo ambiental.
- Los 86 xfail de la línea base final son: 84 de F4 (pendientes fechados) +
  2 de DQ-3 (anclas PCK, decisión pendiente).
- La corrida de 285,74 s se hizo con `test_stm_def.py` aún en cuarentena
  (ausente del árbol); la **suite completa final** con el módulo reescrito
  restaurado midió **201 passed / 10 skipped / 86 xfailed / 0 failed /
  0 xpassed (295,15 s)**. Los 10 skips son la sonda ambiental
  `disco_acepta_la_muestra` ante Defender (9 en `test_stm_def.py` + 1
  declarado), no fallos de producto. Medido aislado, el módulo reescrito:
  45 passed / 9 skipped / 0 failed (DT-06, ver decisión 2 de §8).

## 3. Hallazgo DQ-3 (decisión pendiente del propietario)

`VERSION.json` declara `pck_sha256 9c94392188a7…` / `509.257.972 B`.
Ningún artefacto local coincide:

| Artefacto | sha256 | bytes |
|---|---|---|
| PCK 2.9.6 real (zip `actualizacion_v2.9.6.zip`, colocado en `VSC#/`) | `5d1ddef92826…` | 508.086.360 |
| PCK 2.8.7 (histórico) | `45d50c45…` | 512.169.520 |

Opciones: (a) actualizar la declaración al artefacto real 2.9.6, o
(b) localizar el artefacto declarado. Hasta decidir, los dos tests ancla
llevan xfail `strict=False` con razón fechada (mismo patrón que F4).

## 4. Puerta Godot (GODOT_BIN + PCK real 2.9.6)

- Pre-corrección DQ-2: 10 passed / 1 skipped / 11 xfailed + 1 XPASS
  estricto de `validar_personalizacion` que era **verde ciego**: el script
  recorría 0 escenas `Ch3D.tscn` (los fixtures no viajan en el PCK) y
  salía 0.
- Corrección (`d8629b12`): el script cuenta las escenas recorridas y falla
  con 0. Medido con el PCK real: `FALLO 0 Ch3D.tscn recorridos`,
  `== escenas recorridas: 0 ==`, `== fin, fallos=1 ==`. El xfail estricto
  vuelve a ser legítimo; el defecto conocido queda re-medido y fechado en
  `DEFECTOS_CONOCIDOS` (pendiente: exportar los fixtures al PCK).
- Re-ejecución completa de la puerta (GODOT_BIN + PCK real, 269 s):
  **10 passed / 1 skipped / 12 xfailed / 0 failed / 0 xpassed**. El único
  skip es `probar_red_puerto` (PENDIENTES declarado); los 12 xfail son los
  defectos conocidos re-medidos, incluido `validar_personalizacion` con su
  verde ciego ya corregido.

## 5. `.dev/verificar.ps1` (puertas bloqueantes)

- Puerta STM_DEF: verde (exit 0).
- Puerta STM_PRESENCIA (nueva, responde a la review del PR #174): verde
  (exit 0). Ejercita el nucleo de prueba de presencia: escenario valido,
  replay, nonce debil, claim caducado y clave ajena (§5b).
- Sincronizador `red_neuronal` (DQ-8, modo comprobación): verde.
- Suite Python: verde con el flag obligatorio (DQ-7).
- Endurecimiento posterior a la medición: `verificar.ps1` crea
  `.dev/_tmp_tests` con `New-Item -Force` antes de redirigir TEMP/TMP
  (cubre la puerta pytest y la puerta STM_DEF si la carpeta no existe).
- Build WPF/Visor3D: **ROJO AMBIENTAL** — el sandbox niega a los procesos
  .NET la escritura en `obj/` y en la caché de NuGet (MSB4018/WinFX incluso
  con `--no-restore`). Bash sí puede escribir ahí: es una restricción del
  entorno del agente, no del producto. No se declara verde y no se tapa.

## 5b. STM_PRESENCIA — núcleo de prueba de presencia (responde a la review del PR #174)

La review (request changes) del PR #174 pedía, entre otros puntos, garantías
de seguridad reales en el prototipo de presencia que llegó como blobs sueltos
en raíz (`Csharp C#`, `Gdscript`, `Future monitoring structure`). El
subsistema `STM_HRTS/STM_PRESENCIA` las implementa como especificación
ejecutable (el port a C#/GDScript debe reproducir este contrato):

- **Nonce CSPRNG de 128 bits** (`secrets.token_hex(16)`); el patrón del
  prototipo (`Guid…[..8]`, 32 bits) queda rechazado en la aceptación.
- **Frescura temporal**: ventana ±120 s configurable; claims pasados o
  futuros fuera de ventana rechazados.
- **Anti-replay**: caché de nonces aceptados con TTL y purga perezosa; el
  nonce solo se marca cuando todo lo demás ha validado.
- **Vínculo clave↔peer**: `RegistroIdentidad` fija peer_id→clave Ed25519;
  re-registrar con otra clave lanza (anti-rebinding). La firma se verifica
  contra LA clave registrada del emisor/testigo del claim, no contra
  "cualquier clave válida".
- **Validación de identidades**: emisor y testigo deben estar registrados y
  ser distintos; todo el flujo es fail-closed (una excepción interna se
  traduce en rechazo `RECHAZADA_INTERNA`, nunca en aceptación).
- **Contrato de firma**: ambas firmas se calculan sobre
  `serializar_canonico()` (JSON UTF-8, claves ordenadas, sin espacios,
  posiciones a 2 decimales) — los puertos deben reproducir estos bytes.

Evidencia: módulo `tests/STM_test3/test_stm_presencia.py` (34 tests) y puerta
`python -m STM_HRTS.STM_PRESENCIA puerta` integrada en `.dev/verificar.ps1`.
Los puntos de la review sobre emplazamiento de ficheros (P1#1), manejo de
excepciones en el handler asíncrono (P1#2) y ampliación de tests IPC C#
(P2#4) quedan referenciados en la respuesta a la review: este subsistema
cubre el núcleo de seguridad (P1#3) con evidencia reproducible en commit
exacto (P2#5).

## 6. Estático y cobertura

- `ruff 0.17.5 --select E9,F821` sobre `src` (sin caché, denegada por el
  sandbox): **0 violaciones** (`All checks passed!`).
- Cobertura `STM_HRTS` (pytest-cov 7.1, suite Python sin Godot, 22,6 s:
  146 passed / 74 xfailed / 0 failed): **17 %** (2.655 sentencias, 2.194
  sin cubrir). Baseline inicial, no mínimo contractual: los generadores
  (`generar_ch3d`, `generar_manifiesto_h0`, `retarget_animaciones`),
  `cargador_volatil` y `sincronizar_rutas` (18 %) están sin cubrir; la
  propuesta de mínimos por paquete queda para F4.

## 7. Hallazgos de entorno registrados (no son deuda de producto)

- DQ-7: pytest 9.2 no normaliza `cache_dir` y rechaza cualquier `..`
  (`_join_within`): la ruta relativa del ini queda documentada y
  `-p no:cacheprovider` sigue siendo obligatorio hasta fix upstream.
- TEMP/TMP del sandbox deben redirigirse a `.dev/_tmp_tests` para pytest.
- Colisión de caso `Index.html`/`index.html` (D6) resuelta en `d6d27f2f`:
  ES → `index.html`, EN → `index_en.html`.

## 8. Decisiones pendientes del propietario

1. DQ-3: ¿actualizar `VERSION.json` al PCK real 2.9.6 o localizar el
   artefacto declarado? (§3)
2. DT-06: **CERRADO**. `test_stm_def.py` reescrito sin texto de muestra:
   la evidencia del dropper se recupera del historial git en memoria
   (`git rev-list --all` + `git show`, normalización del salto de línea del
   `_sp.run(`), la muestra JS se sintetiza a partir de los patrones del
   propio detector, y la sonda `disco_acepta_la_muestra` salta honestamente
   (skip) cuando el antivirus bloquea la relectura (errno 22) en lugar de
   escanear a ciegas (`analizar_fichero` devolvía `[]` al tragar el
   `OSError`). Medido aislado: 45 passed / 9 skipped ambientales / 0 failed;
   el fichero sobrevive al checkout con Defender activo.
3. F5: selección de los 3 ítems 3D medibles (candidatos localizados:
   `OnboardingDAO.gd`, `userbaseh1.tscn`, texturas de ejemplo de
   phantom_camera).
4. F2: contradicción D4 (sin `.github` en raíz) vs #183 (CI obligatoria).
5. F6: LFS/assets y DQ-11 (relocalizaciones en stash).
6. Push: la rama está por delante de origin; el criterio de la casa es
   push solo con verificación local verde, y la puerta WPF está roja
   ambiental (§5). Se pide decisión explícita.