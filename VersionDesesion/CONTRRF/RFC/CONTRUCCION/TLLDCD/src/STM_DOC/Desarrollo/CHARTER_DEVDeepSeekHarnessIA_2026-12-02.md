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
| F6-03 | IPFS: paquete de pesos con CID + SHA-256 | pendiente |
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
