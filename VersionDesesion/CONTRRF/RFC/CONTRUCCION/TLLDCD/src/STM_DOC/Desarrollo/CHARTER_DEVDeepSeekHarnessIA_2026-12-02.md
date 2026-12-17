# Charter de la rama `DevDeepSeekHarnessIA`

**Fecha:** 2026-12-02 · **Estado:** propuesta del agente, pendiente de ratificación del propietario.

## 1. Propósito

`DevDeepSeekHarnessIA` deja de ser un **sumidero de merges** y pasa a ser la
**pista cognitiva y de calidad** del proyecto:

- LucIA: puente de comandos, servidor 3D, IPFS y modelos locales.
- Calidad: suite, cobertura, seguridad (`STM_DEF`) y documentación de deuda.
- Integración controlada: recibe trabajo de otras ramas por PR, no por merges
  directos sin revisión.

## 2. Alcance propio

| Área | Incluye | No incluye |
|---|---|---|
| LucIA | `puente_3D`, `mainLCSTM`, RFPRMN, IPFS, wallet F9 | Visor WPF y mundo 3D (pistas de Antigravity) |
| Calidad | tests, CI local, cobertura, `STM_DEF` | Producto nuevo sin plan |
| Integración | PRs desde `DevAntigravityIDEIA`/`DevDAO` | Merges directos a ramas ajenas |

## 3. Reglas de trabajo

1. **Un cambio, una evidencia:** ningún “verde” sin log o comando reproducible.
2. **Sin `xfail` nuevo** sin motivo, fecha e issue; `strict=True` obligatorio.
3. **Sin binarios > 5 MB** en el repo (ver `POLITICA_ASSETS_2026-12-02.md`).
4. **Sin merges no fast-forward** hacia esta rama sin PR y suite verde.
5. **No reescribir historia publicada.** Si hace falta, se acuerda y se respalda.
6. **El estado del producto se documenta** en `STM_DOC/Desarrollo/`.

## 4. Compromisos de esta etapa (F6)

| ID | Compromiso | Estado |
|---|---|---|
| F6-01 | Este charter | ✅ |
| F6-02 | Pruebas del puente LucIA con agente falso | ✅ (8 casos) |
| F6-03 | IPFS: paquete de pesos con CID + SHA-256 | ✅ (pruebas Kubo; PCK real pendiente) |
| F6-04 | F9: esquema de alta, AES-GCM, Hashcash, clave pública | pendiente |
| F6-05 | Merge de la línea 3D | ✅ (merge `97279ed2`) |
| F6-06 | Backlog 3D de MTBGT: 3 ítems medibles | pendiente |

## 5. Criterio de cierre de la etapa

- Suite completa verde con la puerta Godot real y cobertura ≥ 28 %.
- `STM_DEF puerta` en verde y sin muestras de malware en `HEAD`.
- Puente LucIA con pruebas que no dependan de Ollama ni de red.
- Un PR de integración aceptado sin conflictos manuales.

## 6. Qué NO es esta rama

- No es la rama de release (`main`/`WoldVirtualP2P3D`).
- No es un cajón para contenido de terceros: los ficheros ajenos se archivan en
  `.dev/CopiaDeReferencia/` o se mueven a su pista.

## 7. Tareas pendientes del plan (2026-12-02)

La deuda viva de esta etapa está registrada en el issue
[#183](https://github.com/Chicook/WoldVirtualP2P3D/issues/183). Este charter
mantiene la lista corta y accionable:

| ID | Tarea pendiente | Prioridad | Criterio de cierre |
|---|---|---|---|
| P0-01 | Decidir el histórico de `session.py` en `DevQoderIA` (purgar, rotar o conservar como evidencia) | P0 | Decisión registrada y guard en CI |
| P1-01 | Activar CI o mantener verificación local: `python .dev/gestor_entorno.py github desplegar` | P1 | Primer run verde con URL archivada |
| P1-02 | Ratificar el layout `.dev/.github` frente a `.dev/SubSistemaRTS/.github` | P1 | Decisión en la invitación al debate |
| P1-03 | Branch protection: checks `python-linux`, `python-windows`, `dotnet-windows`, `stm-def`, cobertura | P1 | Regla activa y push directo prohibido |
| P1-04 | Cobertura por paquete y baseline versionado (hoy 28 % global) | P1 | Umbral por paquete en `.coveragerc`/CI |
| P1-05 | Cerrar o issuear los 9 `xfail` de Godot y los 11 `skip` de antivirus | P1 | 0 deuda sin issue/fecha |
| P2-01 | Bootstrap de `.dev` en clon limpio (`venv` + `requirements.txt` + `coverage`) | P2 | `gestor_entorno.py` idempotente |
| P2-02 | Pre-commit: ruff E9+F821, colisión de mayúsculas, ficheros ausentes y `session.py` prohibido | P2 | Hook instalado y probado |
| P2-03 | SDK exacto en CI y build local documentado (`global.json` en `src`) | P2 | Mismo SDK en CI y local |
| P2-04 | PCK real: export, `pck_sha256` verificado y artefacto de release | P2 | Pipeline reproducible |
| P2-05 | Godot en CI (`GODOT_BIN` o imagen 4.7.2) | P2 | Job verde o skip fechado |
| P2-06 | Arreglar `test_seguridad_zero_trust` (1 fallo preexistente en `.dev/tests`) | P2 | 24/24 en `.dev/tests` |
| F6-04 | F9: Hashcash, `clave_publica`, AES-GCM y esquema de `/alta-cuenta` | P2 | Decisiones de producto + tests |
| F6-06 | Backlog 3D de MTBGT: 3 ítems medibles | P2 | 3 ítems cerrados con evidencia |
| P3-01 | Política LFS/peso del repo (357 binarios, PNG 26,7 MB, `.git` 9,1 GB) | P3 | Decisión escrita y aplicada |
| P3-02 | Link checker para el README y las 85 referencias históricas | P3 | CI o script de enlaces |

**No bloquea el merge actual:** el merge `eeb6275f` está integrado y la rama está
verde; estas tareas son deuda declarada para las siguientes iteraciones. La
invitación al debate y los criterios completos están en
`STM_DOC/Otros_documentos/INVITACION_DEBATE_MERGE_DEVQODERIA_A_DEVDEEPSEEKHARNESSIA_2026-12-02.md`.
