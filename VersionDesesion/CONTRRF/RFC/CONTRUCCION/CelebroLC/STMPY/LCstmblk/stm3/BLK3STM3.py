"""
BLK3STM3 - Neurona de construccion para el rigging de LucIA 3D con Mixamo.

Que hace (objetivo del antiguo script de Blender rig_lucia.py):
  1. Abre LucIA3D.blend y normaliza la malla "cuerpo" a 1,75 m con los pies en z=0.
  2. Importa el esqueleto Mixamo y corrige las longitudes de hueso que el
     importador glTF deja ~100x mas largas.
  3. Hace el binding con pesos automaticos y normaliza los pesos de piel.
  4. Diagnostica pesos y exporta LucIA_rig.glb con skin, morphs y el clip Mixamo.

Estructura:
  - `NeuronaConstruccionRig`: neurona de construccion con funciones especificas:
    bbox, transformar, corto, continuacion, preparar_malla, importar_esqueleto,
    corregir_longitudes, limpiar_pose, vincular_armadura, normalizar_pesos,
    diagnosticar_pesos, vincular_accion, exportar, construir, ejecutar, cerrar
    y bloque_terminal.
  - `NeuronaConstruccionRig.BufferPesos`: guarda los pesos en un array contiguo
    de RAM y los normaliza en RAM o, si hay CUDA, en VRAM con PyTorch.

Los archivos temporales (blend de trabajo e informe JSON) se crean en ctrmd
solo durante la ejecucion y se borran al cerrar. El GLB final queda en su ruta.

Se puede importar sin Blender: bpy y mathutils se cargan solo al ejecutar.
Uso dentro de Blender: blender --background --python stm3/BLK3STM3.py
"""

# bpy y mathutils solo existen dentro de Blender; pyright no los resuelve.
# pyright: reportMissingImports=false

from __future__ import annotations

import atexit  # borrado de temporales al cerrar
import json  # informe de rigging
from array import array  # buffer contiguo de pesos (RAM)
from pathlib import Path  # rutas de blend, glb y ctrmd
from typing import Any

# ------------------------------------------------------------------ constantes
_BASE = Path(__file__).resolve().parent
_STMPY_DIR = _BASE.parent
_CONSTRUCCION = (_STMPY_DIR.parent
                 if ((_STMPY_DIR.parent / ".dev").is_dir()
                     or (_STMPY_DIR.parent / "python").is_dir())
                 else _STMPY_DIR.parent.parent)
_TLLDCD_SRC = next(
    (c for c in (
        _STMPY_DIR.parents[1] / "TLLDCD" / "src",
        _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
    ) if c.is_dir()),
    _STMPY_DIR / "ConstruccionDeVersionLC" / "RFC" / "TLLDCD" / "src",
)
CTRMD_DIR: Path = _STMPY_DIR / "ConsTructorBKPRCN" / "ctrmd"
LUCIA3D_BASE: Path = (
    _TLLDCD_SRC / "MTBGT" / "WoldVirtualP2P3D" / "lucia3D"
)
BLEND: Path = LUCIA3D_BASE / "GLTF_lucIA" / "AreaDeTrabajo" / "ImportlucIA" / "LucIA3D.blend"
SKEL: Path = LUCIA3D_BASE / "GLTF_lucIA" / "AreaDeTrabajo" / "LucIA3D" / "esqueleto.glb"
OUT: Path = LUCIA3D_BASE / "GLTF_lucIA" / "AreaDeTrabajo" / "LucIA3D" / "LucIA_rig.glb"
WORK: Path = CTRMD_DIR / "rig_lucia_work.blend"
LOG_JSON: Path = CTRMD_DIR / "rig_lucia_informe.json"
ALTO: float = 1.75

PREFIJOS = ("mixamorig8:", "mixamorig:", "mixamorig8_", "mixamorig_")
CONTINUA = {
    "Hips": "Spine", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck",
    "Neck": "Head", "Head": "HeadTop_End",
    "LeftShoulder": "LeftArm", "LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand",
    "RightShoulder": "RightArm", "RightArm": "RightForeArm", "RightForeArm": "RightHand",
    "LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot", "LeftFoot": "LeftToeBase", "LeftToeBase": "LeftToe_End",
    "RightUpLeg": "RightLeg", "RightLeg": "RightFoot", "RightFoot": "RightToeBase", "RightToeBase": "RightToe_End",
}
HUESOS_CLAVE = ("Hips", "Spine", "Head", "LeftArm", "LeftForeArm", "LeftHand")
SEGMENTOS = ("Hips", "Spine2", "Head", "LeftArm", "LeftForeArm", "LeftHand")

__all__ = [
    "CTRMD_DIR",
    "BLEND",
    "SKEL",
    "OUT",
    "WORK",
    "LOG_JSON",
    "ALTO",
    "CONTINUA",
    "NeuronaConstruccionRig",
    "main",
]


# ================================================================== clase principal
class NeuronaConstruccionRig:
    """Neurona de construccion que riggea LucIA y acelera sus pesos."""

    class BufferPesos:
        """Pesos de piel en array contiguo de RAM, normalizables en RAM o VRAM."""

        def __init__(self, datos: array, n_vertices: int, n_grupos: int) -> None:
            self.datos = datos
            self.n_vertices = n_vertices
            self.n_grupos = n_grupos
            self._tensor_vram: Any = None
            self.dispositivo = "ram"

        @classmethod
        def cargar(cls, cuerpo: Any, n_grupos: int | None = None) -> "NeuronaConstruccionRig.BufferPesos":
            """Vuelca los pesos de los vertices a un buffer plano contiguo."""
            malla = cuerpo.data
            n_vertices = len(malla.vertices)
            n_grupos = len(cuerpo.vertex_groups) if n_grupos is None else n_grupos
            total = n_vertices * max(n_grupos, 1)
            datos = array("f", [0.0]) * total
            for v in malla.vertices:
                base = v.index * n_grupos
                for g in v.groups:
                    if 0 <= g.group < n_grupos:
                        datos[base + g.group] = float(g.weight)
            return cls(datos, n_vertices, n_grupos)

        def _matriz(self):
            """Vista numpy sin copia sobre el buffer de RAM."""
            import numpy as np

            return np.frombuffer(self.datos, dtype=np.float32).reshape(
                (self.n_vertices, self.n_grupos)
            )

        def bytes_ram(self) -> int:
            """Bytes que ocupa el buffer contiguo en RAM."""
            return len(self.datos) * self.datos.itemsize

        def memoria_ram(self) -> memoryview:
            """Vista de solo lectura del buffer para transferencias rapidas."""
            return memoryview(self.datos).cast("B")

        def _normalizar_ram(self) -> None:
            """Normaliza cada fila (vertice) a suma 1 en RAM."""
            try:
                m = self._matriz()
                sumas = m.sum(axis=1, keepdims=True)
                m[:] = m / sumas.clip(min=1e-9)
                return
            except ImportError:
                pass
            for v in range(self.n_vertices):
                base = v * self.n_grupos
                total = sum(self.datos[base:base + self.n_grupos])
                if total > 1e-9:
                    for g in range(self.n_grupos):
                        self.datos[base + g] = self.datos[base + g] / total

        def _normalizar_vram(self) -> bool:
            """Normaliza en GPU si PyTorch detecta CUDA; si no, devuelve False."""
            try:
                import torch
            except Exception:
                return False
            if not torch.cuda.is_available():
                return False
            m = self._matriz()
            tensor = torch.from_numpy(m).to(device="cuda", dtype=torch.float32)
            sumas = tensor.sum(dim=1, keepdim=True)
            tensor = tensor / sumas.clamp_min(1e-9)
            m[:] = tensor.detach().cpu().numpy()
            self._tensor_vram = tensor
            self.dispositivo = "vram"
            return True

        def normalizar(self, preferir_vram: bool = True) -> dict[str, Any]:
            """Normaliza pesos; devuelve donde se proceso y cuanto ocupa."""
            info: dict[str, Any] = {
                "backend": "ram",
                "vram": False,
                "bytes_ram": self.bytes_ram(),
                "bytes_vram": 0,
                "vertices": self.n_vertices,
                "grupos": self.n_grupos,
            }
            if preferir_vram:
                try:
                    if self._normalizar_vram():
                        info["backend"] = "vram"
                        info["vram"] = True
                        info["bytes_vram"] = (
                            self._tensor_vram.numel() * self._tensor_vram.element_size()
                        )
                        return info
                except Exception as exc:
                    info["vram_error"] = str(exc)
            self._normalizar_ram()
            return info

        def aplicar(self, cuerpo: Any) -> None:
            """Devuelve los pesos normalizados a los VertexGroup del cuerpo."""
            n_grupos = self.n_grupos
            for v in cuerpo.data.vertices:
                base = v.index * n_grupos
                for g in v.groups:
                    if 0 <= g.group < n_grupos:
                        g.weight = float(self.datos[base + g.group])

        def liberar_vram(self) -> int:
            """Suelta el tensor de VRAM y devuelve los bytes liberados."""
            if self._tensor_vram is None:
                return 0
            liberados = self._tensor_vram.numel() * self._tensor_vram.element_size()
            self._tensor_vram = None
            self.dispositivo = "ram"
            try:
                import torch

                torch.cuda.empty_cache()
            except Exception:
                pass
            return int(liberados)

    def __init__(
        self,
        blend: Path | str | None = None,
        skel: Path | str | None = None,
        salida: Path | str | None = None,
        work: Path | str | None = None,
        log_json: Path | str | None = None,
        alto: float = ALTO,
        usar_vram: bool = True,
    ) -> None:
        self.blend = Path(blend) if blend is not None else BLEND
        self.skel = Path(skel) if skel is not None else SKEL
        self.salida = Path(salida) if salida is not None else OUT
        self.work = Path(work) if work is not None else WORK
        self.log_json = Path(log_json) if log_json is not None else LOG_JSON
        self.alto = alto
        self.usar_vram = usar_vram
        self._cerrado = False
        self._registrado = False

    # -------------------------------------------------------------- geometria
    @staticmethod
    def bbox(malla: Any) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """Caja envolvente en una sola pasada (menos RAM que tres listas)."""
        mn = [float("inf")] * 3
        mx = [float("-inf")] * 3
        for v in malla.vertices:
            co = v.co
            for i, c in enumerate((co.x, co.y, co.z)):
                if c < mn[i]:
                    mn[i] = c
                if c > mx[i]:
                    mx[i] = c
        return (mn[0], mn[1], mn[2]), (mx[0], mx[1], mx[2])

    @staticmethod
    def transformar(malla: Any, matriz: Any) -> None:
        """Aplica la matriz a vertices y shape keys en el sitio."""
        for v in malla.vertices:
            v.co = matriz @ v.co
        if malla.shape_keys:
            for kb in malla.shape_keys.key_blocks:
                for pt in kb.data:
                    pt.co = matriz @ pt.co

    @staticmethod
    def corto(nombre: str) -> str:
        """Quita el prefijo mixamorig para comparar huesos."""
        for pre in PREFIJOS:
            if nombre.startswith(pre):
                return nombre[len(pre):]
        return nombre

    @staticmethod
    def continuacion(nombre: str) -> str | None:
        """Devuelve el hueso hijo que marca la longitud real del hueso."""
        c = NeuronaConstruccionRig.corto(nombre)
        if c in CONTINUA:
            return CONTINUA[c]
        if len(c) > 1 and c[-1] in "123":
            return c[:-1] + str(int(c[-1]) + 1)
        return None

    # -------------------------------------------------------------- blender
    @staticmethod
    def _cargar_bpy():
        import bpy
        from mathutils import Matrix, Vector

        return bpy, Matrix, Vector

    def preparar_malla(self, bpy: Any, Matrix: Any, log: dict[str, Any]):
        """Abre el blend, centra la malla en z=0, la escala y registra datos."""
        bpy.ops.wm.open_mainfile(filepath=str(self.blend))
        cuerpo = bpy.data.objects["cuerpo"]
        me = cuerpo.data
        self.transformar(me, cuerpo.matrix_world)
        cuerpo.matrix_world = Matrix.Identity(4)
        mn, mx = self.bbox(me)
        escala = self.alto / (mx[2] - mn[2])
        self.transformar(me, Matrix.Scale(escala, 4) @ Matrix.Translation((0.0, 0.0, -mn[2])))
        bpy.context.view_layer.update()
        mn, mx = self.bbox(me)
        log["malla"] = {
            "min": [round(v, 4) for v in mn],
            "max": [round(v, 4) for v in mx],
        }
        log["shape_keys"] = [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []
        return cuerpo, me

    def importar_esqueleto(self, bpy: Any, cuerpo: Any) -> Any:
        """Importa el GLB Mixamo, borra mallas sobrantes y aplica transformaciones."""
        bpy.ops.import_scene.gltf(filepath=str(self.skel))
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        for o in list(bpy.data.objects):
            if o.type == "MESH" and o is not cuerpo:
                bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        return arm

    def corregir_longitudes(self, bpy: Any, arm: Any, Vector: Any,
                            log: dict[str, Any]) -> int:
        """Ajusta cada hueso a la distancia real hasta su hueso hijo."""
        antes = {self.corto(b.name): round(b.length, 3) for b in arm.data.bones}
        bpy.ops.object.mode_set(mode="EDIT")
        ebs = arm.data.edit_bones
        por_corto = {self.corto(eb.name): eb for eb in ebs}
        corregidos = 0
        for eb in por_corto.values():
            destino = self.continuacion(eb.name)
            destino_eb = por_corto.get(destino) if destino else None
            largo = 0.0
            if destino_eb is not None and destino_eb.parent == eb:
                largo = (destino_eb.head - eb.head).length
            if destino_eb is not None and largo >= 1e-4:
                eb.tail = eb.head + (destino_eb.head - eb.head).normalized() * largo
            else:
                direccion = eb.tail - eb.head
                if direccion.length < 1e-9:
                    direccion = Vector((0.0, 0.0, 1.0))
                eb.tail = eb.head + direccion.normalized() * 0.05
            corregidos += 1
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.context.view_layer.update()
        despues = {self.corto(b.name): round(b.length, 3) for b in arm.data.bones}
        log["huesos_corregidos"] = corregidos
        log["largo_antes"] = {k: antes[k] for k in HUESOS_CLAVE if k in antes}
        log["largo_despues"] = {k: despues[k] for k in HUESOS_CLAVE if k in despues}
        log["largo_max"] = max(despues.values()) if despues else 0.0
        log["segmentos"] = {
            self.corto(b.name): {
                "head": [round(v, 3) for v in b.head_local],
                "tail": [round(v, 3) for v in b.tail_local],
                "len": round(b.length, 3),
            }
            for b in arm.data.bones if self.corto(b.name) in SEGMENTOS
        }
        return corregidos

    @staticmethod
    def limpiar_pose(arm: Any) -> None:
        """Deja el armature en pose neutra sin animacion aplicada."""
        arm.data.pose_position = "POSE"
        arm.animation_data_clear()
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.scale = (1, 1, 1)

    @staticmethod
    def vincular_armadura(bpy: Any, cuerpo: Any, arm: Any) -> None:
        """Hace el parent con pesos automaticos (bone heat)."""
        bpy.ops.object.select_all(action="DESELECT")
        cuerpo.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    def normalizar_pesos(self, bpy: Any, cuerpo: Any, me: Any,
                         log: dict[str, Any]) -> None:
        """Normaliza pesos con buffer RAM/VRAM; si falla usa el operador de Blender."""
        try:
            buffer = self.BufferPesos.cargar(cuerpo)
            info = buffer.normalizar(preferir_vram=self.usar_vram)
            buffer.aplicar(cuerpo)
            log["pesos"] = info
            log["vram_liberada_bytes"] = buffer.liberar_vram()
            bpy.context.view_layer.update()
            return
        except Exception as exc:
            log["normalizar_error"] = str(exc)

        bpy.ops.object.select_all(action="DESELECT")
        cuerpo.select_set(True)
        bpy.context.view_layer.objects.active = cuerpo
        normalizado = False
        try:
            bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
            normalizado = True
        except Exception as exc:
            log["normalizar_error"] = str(exc)
        if not normalizado:
            for v in me.vertices:
                total = sum(g.weight for g in v.groups)
                if total > 1e-9:
                    for g in v.groups:
                        g.weight = g.weight / total
            log["normalizado_manual"] = True
        bpy.context.view_layer.update()

    def diagnosticar_pesos(self, cuerpo: Any, me: Any, log: dict[str, Any]) -> None:
        """Calcula dominio por hueso, cajas y suma de pesos por vertice."""
        grupos = {g.index: g.name.replace("mixamorig8:", "") for g in cuerpo.vertex_groups}
        dominio: dict[str, int] = {}
        cajas: dict[str, list[list[float]]] = {}
        sumas: list[float] = []
        for v in me.vertices:
            mejor_w = -1.0
            mejor_i = -1
            total = 0.0
            for g in v.groups:
                total += g.weight
                if g.weight > mejor_w:
                    mejor_w = g.weight
                    mejor_i = g.group
            sumas.append(total)
            if mejor_i >= 0:
                nombre = grupos[mejor_i]
                dominio[nombre] = dominio.get(nombre, 0) + 1
                co = [v.co[0], v.co[1], v.co[2]]
                if nombre not in cajas:
                    cajas[nombre] = [list(co), list(co)]
                else:
                    for k in range(3):
                        cajas[nombre][0][k] = min(cajas[nombre][0][k], co[k])
                        cajas[nombre][1][k] = max(cajas[nombre][1][k], co[k])
        log["dominio"] = dict(sorted(dominio.items(), key=lambda x: -x[1]))
        log["cajas"] = {
            k: [[round(c, 2) for c in cajas[k][0]], [round(c, 2) for c in cajas[k][1]]]
            for k in cajas
        }
        if sumas:
            log["suma_pesos"] = {
                "min": round(min(sumas), 3),
                "max": round(max(sumas), 3),
                "media": round(sum(sumas) / len(sumas), 3),
            }

    @staticmethod
    def vincular_accion(bpy: Any, arm: Any, log: dict[str, Any]) -> None:
        """Asigna la accion mixamo.com con su slot (Blender 5)."""
        accion = bpy.data.actions.get("mixamo.com")
        if accion is not None:
            anim = arm.animation_data
            if anim is None:
                arm.animation_data_create()
                anim = arm.animation_data
            if anim is not None:
                anim.action = accion
                if hasattr(accion, "slots") and len(accion.slots) > 0:
                    anim.action_slot = accion.slots[0]
            log["accion_mixamo"] = accion.name
            log["accion_frames"] = [round(v, 1) for v in accion.frame_range]
        log["acciones"] = [a.name for a in bpy.data.actions]

    def exportar(self, bpy: Any, cuerpo: Any, arm: Any, log: dict[str, Any]) -> float:
        """Guarda el GLB final con skin, morphs y animaciones."""
        self.salida.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.object.select_all(action="DESELECT")
        cuerpo.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.gltf(
            filepath=str(self.salida), export_format="GLB", use_selection=True,
            export_animations=True, export_animation_mode="ACTIONS",
            export_morph=True, export_skins=True,
            export_apply=False, export_yup=True,
        )
        mb = round(self.salida.stat().st_size / 1024 / 1024, 2)
        log["export_mb"] = mb
        return mb

    # -------------------------------------------------------------- ejecucion
    def construir(self) -> dict[str, Any]:
        """Ejecuta el rigging completo dentro de Blender y escribe el informe."""
        bpy, Matrix, Vector = self._cargar_bpy()
        log: dict[str, Any] = {}
        cuerpo, me = self.preparar_malla(bpy, Matrix, log)
        arm = self.importar_esqueleto(bpy, cuerpo)
        self.corregir_longitudes(bpy, arm, Vector, log)
        self.limpiar_pose(arm)
        self.vincular_armadura(bpy, cuerpo, arm)
        self.normalizar_pesos(bpy, cuerpo, me, log)
        self.diagnosticar_pesos(cuerpo, me, log)

        self.work.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(self.work))
        self.vincular_accion(bpy, arm, log)
        mb = self.exportar(bpy, cuerpo, arm, log)

        self.log_json.parent.mkdir(parents=True, exist_ok=True)
        self.log_json.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
        return {
            "salida": str(self.salida),
            "export_mb": mb,
            "log": log,
            "work": str(self.work),
            "log_json": str(self.log_json),
        }

    def ejecutar(self) -> dict[str, Any]:
        """Construye el rig; registra el borrado de temporales al cerrar."""
        if not self._registrado:
            atexit.register(self.cerrar)
            self._registrado = True
        return self.construir()

    def cerrar(self) -> None:
        """Borra work blend e informe JSON de ctrmd (idempotente)."""
        if self._cerrado:
            return
        self._cerrado = True
        self.work.unlink(missing_ok=True)
        self.log_json.unlink(missing_ok=True)

    def bloque_terminal(self, resultado: dict[str, Any]) -> None:
        """Bloque corto con el objetivo de la neurona y el resultado."""
        log = resultado.get("log", {})
        pesos = log.get("pesos", {})
        vram = "CUDA" if pesos.get("vram") else "RAM (sin CUDA)"
        lineas = (
            "BLK3STM3 · Neurona de construccion: rigging LucIA 3D con Mixamo",
            "Que hace: normaliza la malla a 1,75 m, importa el esqueleto Mixamo,",
            "corrige longitudes de hueso, hace binding, normaliza pesos y exporta GLB.",
            f"Pesos: {pesos.get('vertices', 0)} vertices x {pesos.get('grupos', 0)} huesos "
            f"| backend {vram} | RAM {pesos.get('bytes_ram', 0)} B "
            f"| VRAM {pesos.get('bytes_vram', 0)} B",
            f"Temporales en ctrmd: {Path(resultado.get('work', self.work)).name}, "
            f"{Path(resultado.get('log_json', self.log_json)).name} (se borran al cerrar)",
        )
        if resultado.get("salida"):
            lineas += (f"GLB final: {resultado['salida']} ({resultado.get('export_mb', 0)} MiB)",)
        if resultado.get("error"):
            lineas += (f"Aviso: {resultado['error']}",)
        borde = "=" * 72
        print(borde)
        for linea in lineas:
            print(linea)
        print(borde)


# ================================================================== punto de entrada
def main() -> dict[str, Any]:
    """Punto de entrada; si no hay Blender informa sin lanzar traceback."""
    neurona = NeuronaConstruccionRig()
    try:
        try:
            resultado = neurona.ejecutar()
        except ModuleNotFoundError as exc:
            if exc.name not in {"bpy", "mathutils"}:
                raise
            resultado = {
                "log": {},
                "error": "requiere ejecutarse dentro de Blender headless "
                         "(blender --background --python stm3/BLK3STM3.py)",
            }
        neurona.bloque_terminal(resultado)
        return resultado
    finally:
        neurona.cerrar()


if __name__ == "__main__":
    main()
