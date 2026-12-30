# Identidad del visor ante Windows — firma y reputación (2026-12-15)

> Objetivo: que `DAOLCDMWoldVirtualP2P3Dv*` deje de ser tratado como sospechoso
> por Microsoft Defender y SmartScreen, **sin** parches de terceros ni claves
> dentro del repositorio.

## 1. Lo que NO existe (verificado)

**No hay ningún protocolo de firma de código abierto con licencia MIT o Apache
que Windows acepte como ancla de confianza.**

| Protocolo / herramienta | Licencia | ¿Lo verifica Windows? |
|---|---|---|
| Sigstore / cosign | Apache-2.0 | **No** (firmas de suministro, no Authenticode) |
| SLSA | Documento/estándar | **No** (procedencia de build) |
| in-toto | Apache-2.0 | **No** (atestaciones) |
| osslsigncode | **GPL-3.0** (github.com/mtrojnar/osslsigncode) | Firma Authenticode, pero con cert **autofirmado no eleva reputación** |
| signtool (Windows SDK) | Propietaria Microsoft (gratuita) | Firma Authenticode; mismo límite con autofirmados |

El ancla de confianza de Windows es una **CA de code signing pública** o la
**reputación acumulada en Microsoft** (SmartScreen + Defender). La firma
autofirmada demuestra integridad propia, no identidad ante el sistema.

Además, desde 2023 el CA/Browser Forum exige llave en hardware (HSM/token):
**ya no existen certificados de code signing gratuitos de CA pública**.

## 2. Qué resuelve cada capa

| Capa | Qué ataca | Qué lo arregla |
|---|---|---|
| **Defender** (`Trojan:NPM/PolinRider.DS!MTB`) | Heurística de contenido (muestras de test de STM_DEF materializadas en `.dev/tmp`) | **No** la firma: dejar de escribir IOC reales a disco + envío del hash al portal de Microsoft |
| **SmartScreen** | Reputación del binario desconocido | Authenticode con CA pública (**SignPath OSS**, gratis para proyectos open source) + uso |
| **Integridad del ensamblado** | Modificación del DLL/EXE | `SignAssembly` + `WoldVisor.snk` (no se sube al repo) |

## 3. Pasos aplicados en esta rama (código)

1. `Visor3D.csproj`: versiones unificadas a `$(WoldVersion)` (adiós 2.9.5/2.9.6
   duplicados), `Company`, `Copyright`, `NeutralLanguage`, `SignAssembly`
   **condicional** a la existencia de `WoldVisor.snk`.
2. `Directory.Build.props` / `Directory.Build.targets`: XML válido (había texto
   huérfano de merge que rompía el parseo), una sola fuente de versión.
3. `LuciaRuntimePath`: si `rebuild287` no existe, se resuelve `rebuild*/lucia_runtime.zip`.
4. `.dev/modulos/visor_mgr.py`: `firmar_authenticode()` + `localizar_signtool()`
   y flag `gestor.bat reconstruir-visor --firmar`.
   Secretos: `WOLD_SIGN_PFX`, `WOLD_SIGN_PASS`, `WOLD_SIGN_URL` (fuera del repo).

## 4. Pasos operativos gratuitos (no automatizables desde el repo)

### 4.1 Defender — falso positivo (hacer HOY)

Portal: <https://www.microsoft.com/en-us/wdsi/filesubmission>

- Perfil: **Software developer**
- Producto: Microsoft Defender Antivirus (Windows 11)
- Qué crees que es: **Incorrectly detected as malware/malicious**
- Detection name: `Trojan:NPM/PolinRider.DS!MTB`
- Adjuntar el binario del visor (o el `.py` de test ya limpiado) y explicar:
  proyecto open source, muestras eran fixtures de `tests/STM_test3`, ya
  retiradas del disco.

### 4.2 SmartScreen — SignPath OSS (gratis para OSS)

<https://signpath.io/solutions/open-source-community> · alta en
<https://signpath.org/>

- Authenticode con CA pública patrocinada para proyectos open source.
- Integración GitHub Actions documentada en sus docs.
- Requiere que el repo sea público y que la organización/autor sea verificable.
- La reputación de SmartScreen sube con el tiempo de distribución firmada;
  no es instantánea.

### 4.3 Clave fuerte local (integridad, opcional)

```powershell
# Con Windows SDK (sn.exe). La clave NO se sube.
sn -k 2048 "E:\ruta\fueradelrepo\WoldVisor.snk"
# copiar el .snk junto a Visor3D.csproj (queda gitignoreado si se añade)
```

El `.csproj` ya activa `SignAssembly` solo si el `.snk` existe.

## 5. Reglas de oro

- Ninguna clave privada en el repositorio.
- Ningún binario `.exe` trackeado (ya lo cumple `.gitignore`).
- No añadir exclusiones de Defender desde el código (`Add-MpPreference`).
- Los tests de STM_DEF **nunca** vuelven a escribir IOC reales a disco.
