extends Node3D
class_name LuciaPersonaje
## Personaje LucIA montado sobre el .glb con rig Mixamo (65 huesos + skin)
## y morph "BOCA" para el lipsync.
##
## Arquitectura (reescrita):
##  - No construye esqueletos ni pesos por código: el .glb ya trae skin real.
##  - Una sola capa de animación (este script) escribe las rotaciones de hueso
##    cada frame. Se elimina el conflicto de tres AnimationPlayer peleando por
##    las mismas pistas y los saltos al detener gestos.
##  - Las rotaciones se piden en ejes del MUNDO y se convierten a la pose local
##    del hueso con `rest_local * (R_global^-1 * Q * R_global)`. Godot guarda la
##    rotación local completa (no un delta), y cada hueso Mixamo tiene su propia
##    orientación: esta fórmula evita depender de esos ejes internos.
##  - IDLE, gestos y parpadeo se componen por suma de cuaterniones con
##    envolventes suaves: no hay saltos al empezar/terminar de hablar.
##  - El lipsync mueve el morph BOCA. Las UVs de los labios se remapean al
##    arte de labios que ya trae el atlas (antes apuntaban a zonas blancas).
##
## API pública usada por lucia_cliente.gd:
##   obtener_aabb_mundo(), fijar_apertura_boca(v),
##   iniciar_gesticulacion(), detener_gesticulacion()

const ALTURA_OBJETIVO := 1.75
# Ciclo de marcha Mixamo ya retargetado al rig de LucIA (rotaciones locales).
const BIBLIOTECA_ANDAR := preload("res://lucia3D/GLTF_lucIA/AreaDeTrabajo/LucIA3D/animaciones_avatar.tres")
const VELOCIDAD_CLIP := 1.25       # m/s que avanza el ciclo original de Mixamo

# --- Zona de la boca en espacio de malla (medida sobre el .glb riggeado)
const BOCA_CENTRO := Vector3(0.0, 1.506, 0.096)
const BOCA_ANCHO := 0.036            # ancho del interior oscuro de boca abierta
const BOCA_ALTO := 0.017

# --- Postura / movimiento
const BRAZO_REPOSO := 1.05         # rad: bajar los brazos desde la T-pose
const CODO_REPOSO := 0.22
const AMP_RESPIRACION := 0.020
const AMP_BALANCEO := 0.018
const AMP_CABEZA := 0.030
const AMP_PARPADEO := 0.055
const DURACION_PARPADEO := 0.16
const GESTO_ATAQUE := 0.30         # s para entrar en gesto
const GESTO_RELEASE := 0.65        # s para salir de gesto
const DURACION_SENTARSE := 0.85    # s para el cruce de pie -> sentada
const ALTURA_SENTADO := 0.420      # descenso de la cadera al sentarse (asiento a 0.45)
const ANGULO_MUSLO_SENTADO := -1.55   # muslo horizontal (si no, los pies se hunden)
const ANGULO_RODILLA_SENTADO := 1.55  # espinilla vertical
const ANGULO_PIE_SENTADO := 0.0       # planta plana
const PASO_CADERA := 0.36           # cuánto retrocede para sentarse en la silla
const AMPLITUD_PASO := 0.42         # rad de balanceo del muslo al andar
const VELOCIDAD_ANDAR := 0.75       # m/s

# Nombres cortos de hueso (se buscan por sufijo para tolerar prefijos Mixamo).
const HUESOS := {
	"cadera": "Hips",
	"columna1": "Spine",
	"columna2": "Spine1",
	"columna3": "Spine2",
	"cuello": "Neck",
	"cabeza": "Head",
	"hombro_i": "LeftShoulder", "brazo_i": "LeftArm",
	"antebrazo_i": "LeftForeArm", "mano_i": "LeftHand",
	"hombro_d": "RightShoulder", "brazo_d": "RightArm",
	"antebrazo_d": "RightForeArm", "mano_d": "RightHand",
	"muslo_i": "LeftUpLeg", "rodilla_i": "LeftLeg",
	"pie_i": "LeftFoot", "dedo_i": "LeftToeBase",
	"muslo_d": "RightUpLeg", "rodilla_d": "RightLeg",
	"pie_d": "RightFoot", "dedo_d": "RightToeBase",
}

@onready var malla: MeshInstance3D = _buscar_malla(self)
@onready var esqueleto: Skeleton3D = _buscar_esqueleto(self)

var _idx := {}                      # nombre corto -> índice de hueso
var _reposo := {}                   # nombre corto -> Quaternion de reposo GLOBAL
var _reposo_local := {}             # nombre corto -> Quaternion de reposo local
var _idx_boca := -1
var _cavidad: MeshInstance3D
var _pesos_boca := {}               # índice de hueso -> peso en la zona de la boca
var _bind_de_hueso := {}            # índice de hueso -> índice de bind del skin

var _t := 0.0
var _apertura := 0.0
var _peso_gesto := 0.0
var _gesto_objetivo := 0.0
var _blink_restante := 0.0
var _proximo_blink := 3.0
var _listo := false

# --- locomoción / silla
var _posicion_base := Vector3.ZERO
var _velocidad_andar := VELOCIDAD_ANDAR
var _destino := Vector3.ZERO
var _caminando := false
var _peso_caminando := 0.0
var _fase_paso := 0.0
var _sentado_objetivo := false
var _peso_sentado := 0.0
var _andar_anim: Animation
var _andar_pistas: Array[Vector2i] = []   # x = hueso, y = pista del clip
var _andar_tiempo := 0.0
var _andar_duracion := 1.0

func _ready() -> void:
	_normalizar_escala()
	_localizar_piezas()
	if esqueleto == null or malla == null:
		push_warning("LucIA: el modelo no tiene skin/esqueleto; se muestra en reposo.")
		return
	_mapear_huesos()
	_preparar_andar()
	_localizar_boca()
	_reparar_uvs_boca()
	_crear_cavidad_boca()
	esqueleto.reset_bone_poses()
	# Aplicar la pose YA: si no, el primer frame (que en D3D12 puede tardar
	# por la compilación de shaders) enseña la T-pose y parece que "sube los brazos".
	_aplicar_pose()
	esqueleto.force_update_all_bone_transforms()
	_actualizar_cavidad()
	_listo = true

# ---------------------------------------------------------------- búsqueda
func _buscar_malla(n: Node) -> MeshInstance3D:
	if n is MeshInstance3D and (n as MeshInstance3D).skin != null:
		return n as MeshInstance3D
	for c in n.get_children():
		var r := _buscar_malla(c)
		if r != null:
			return r
	return null

func _buscar_esqueleto(n: Node) -> Skeleton3D:
	if n is Skeleton3D:
		return n as Skeleton3D
	for c in n.get_children():
		var r := _buscar_esqueleto(c)
		if r != null:
			return r
	return null

func _localizar_piezas() -> void:
	if malla == null:
		malla = _buscar_malla(self)
	if esqueleto == null:
		esqueleto = _buscar_esqueleto(self)

func _mapear_huesos() -> void:
	for alias in HUESOS:
		var sufijo: String = HUESOS[alias]
		var idx := _hueso_por_sufijo(sufijo)
		if idx < 0:
			continue
		_idx[alias] = idx
		var base := esqueleto.get_bone_global_rest(idx).basis.orthonormalized()
		_reposo[alias] = base.get_rotation_quaternion()
		_reposo_local[alias] = esqueleto.get_bone_rest(idx).basis.orthonormalized().get_rotation_quaternion()

func _hueso_por_sufijo(sufijo: String) -> int:
	for i in esqueleto.get_bone_count():
		if str(esqueleto.get_bone_name(i)).ends_with(sufijo):
			return i
	return -1

func _preparar_andar() -> void:
	## La marcha de Mixamo sustituye a la pose procedural de piernas/brazos
	## mientras LucIA camina; el idle, el gesto y el lipsync siguen intactos.
	_andar_anim = BIBLIOTECA_ANDAR.get_animation(&"lucia_caminar")
	if _andar_anim == null:
		push_warning("LucIA: falta el clip lucia_caminar; se usa la marcha procedural.")
		return
	_andar_duracion = maxf(_andar_anim.length, 0.1)
	for i in _andar_anim.get_track_count():
		if _andar_anim.track_get_type(i) != Animation.TYPE_ROTATION_3D:
			continue
		var hueso := str(_andar_anim.track_get_path(i)).get_slice(":", 1)
		var idx := _hueso_por_sufijo(hueso)
		if idx >= 0:
			_andar_pistas.append(Vector2i(idx, i))

func _localizar_boca() -> void:
	var m := malla.mesh
	if m == null:
		return
	for i in m.get_blend_shape_count():
		if str(m.get_blend_shape_name(i)) == "BOCA":
			_idx_boca = i
			break

func _reparar_uvs_boca() -> void:
	## La geometría de los labios apuntaba a zonas blancas del atlas. La cara
	## pintada (con labios) está en UV ~(0.4945, 0.5575); remapeamos SOLO los
	## vértices del morph BOCA a ese dibujo. No se toca la textura ni el resto
	## de la malla, así que el cambio es reversible y no depende de assets.
	if _idx_boca < 0:
		return
	var m := malla.mesh as ArrayMesh
	if m == null or m.get_surface_count() == 0:
		return
	var formas := m.surface_get_blend_shape_arrays(0)
	if formas.is_empty():
		return
	var arr: Array = m.surface_get_arrays(0)
	var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var uvs: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
	if uvs.size() != verts.size():
		return
	var morph: PackedVector3Array = (formas[0] as Array)[Mesh.ARRAY_VERTEX]
	var n := 0
	for i in verts.size():
		if verts[i].y < 1.3:
			continue
		if (morph[i] - verts[i]).length() <= 0.0002:
			continue
		uvs[i] = Vector2(
			0.4930 + verts[i].x * 0.60,
			0.5572 - (verts[i].y - 1.506) * 0.50)
		n += 1
	if n == 0:
		return
	arr[Mesh.ARRAY_TEX_UV] = uvs
	# `surface_get_blend_shape_arrays()` devuelve posiciones ABSOLUTAS, pero
	# `add_surface_from_arrays()` las espera como DELTAS: si se pasan tal cual,
	# el morph se suma dos veces y al abrir la boca el personaje se escala y la
	# cara se sale de cámara. Convertimos a delta respetando el formato
	# (vértice, normal y tangente) que exige el ArrayMesh.
	var formas_delta: Array = []
	for forma in formas:
		var f: Array = (forma as Array).duplicate(true)
		var fv: PackedVector3Array = f[Mesh.ARRAY_VERTEX]
		for i in fv.size():
			fv[i] = fv[i] - verts[i]
		f[Mesh.ARRAY_VERTEX] = fv
		if f[Mesh.ARRAY_NORMAL] != null and arr[Mesh.ARRAY_NORMAL] != null:
			var fn: PackedVector3Array = f[Mesh.ARRAY_NORMAL]
			var bn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
			for i in mini(fn.size(), bn.size()):
				fn[i] = fn[i] - bn[i]
			f[Mesh.ARRAY_NORMAL] = fn
		if f[Mesh.ARRAY_TANGENT] != null and arr[Mesh.ARRAY_TANGENT] != null:
			var ft: PackedFloat32Array = f[Mesh.ARRAY_TANGENT]
			var bt: PackedFloat32Array = arr[Mesh.ARRAY_TANGENT]
			for i in mini(ft.size(), bt.size()):
				ft[i] = ft[i] - bt[i]
			f[Mesh.ARRAY_TANGENT] = ft
		formas_delta.append(f)
	var nuevo := ArrayMesh.new()
	for b in m.get_blend_shape_count():
		nuevo.add_blend_shape(m.get_blend_shape_name(b))
	nuevo.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr, formas_delta)
	nuevo.surface_set_material(0, m.surface_get_material(0))
	malla.mesh = nuevo

# ---------------------------------------------------------------- boca

# ---------------------------------------------------------------- interior de la boca
func _crear_cavidad_boca() -> void:
	## Interior oscuro DETRÁS de los labios pintados: al abrir el morph se ve
	## la boca, no la malla blanca del interior de la cabeza. Se ancla a la
	## transformación de piel de la zona (mezcla Head/Neck), no a un hueso rígido.
	if _idx_boca < 0:
		return
	_calcular_pesos_boca()
	if _pesos_boca.is_empty():
		return
	_cavidad = MeshInstance3D.new()
	_cavidad.name = "CavidadBoca"
	var plano := QuadMesh.new()
	plano.size = Vector2(BOCA_ANCHO, BOCA_ALTO)
	_cavidad.mesh = plano
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = _textura_ovalo_boca()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_cavidad.material_override = mat
	_cavidad.visible = false
	esqueleto.add_child(_cavidad)
	_actualizar_cavidad()

func _calcular_pesos_boca() -> void:
	var m := malla.mesh
	if m == null or malla.skin == null:
		return
	var arr: Array = m.surface_get_arrays(0)
	var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var huesos: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var pesos: PackedFloat32Array = arr[Mesh.ARRAY_WEIGHTS]
	var skin := malla.skin
	for i in range(0, skin.get_bind_count()):
		# Los skins del glTF usan binds por NOMBRE: get_bind_bone() devuelve -1.
		var nombre := str(skin.get_bind_name(i))
		var hueso := esqueleto.find_bone(nombre)
		if hueso < 0:
			hueso = skin.get_bind_bone(i)
		if hueso >= 0:
			_bind_de_hueso[hueso] = i

	var acum := {}
	for i in verts.size():
