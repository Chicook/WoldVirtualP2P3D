class_name MejoraVisualAvatar
extends RefCounted
## [ES] Mejora visual y de vida PBR Forward+ no destructiva para los avatares existentes
##      (AVH1..4, AVMJ1..4 y futuros VRM):
##      1) Materiales PBR: Subsurface Scattering (piel), Clearcoat (ojos) y Anisotropy/Rim (cabello).
##      2) Física secundaria nativa: SpringBoneSimulator3D (pelo, capas y accesorios) si el motor lo soporta.
##      3) Mirada natural nativa: LookAtModifier3D sobre el hueso de la cabeza con límites anatómicos.
##
## [EN] Non-destructive Forward+ PBR and liveliness upgrade for existing avatars
##      (AVH1..4, AVMJ1..4, and future VRM models):
##      1) PBR materials: Subsurface Scattering (skin), Clearcoat (eyes), and Anisotropy/Rim (hair).
##      2) Native secondary physics: SpringBoneSimulator3D (hair, capes, accessories) when supported.
##      3) Native natural gaze: LookAtModifier3D on the head bone with anatomical limits.

## [ES] Palabras clave para identificar superficies de piel, ojos y cabello.
## [EN] Keywords used to identify skin, eye, and hair surfaces.
const CLAVES_PIEL: PackedStringArray = ["skin", "body", "face", "head", "piel", "cara", "cuerpo"]
const CLAVES_OJOS: PackedStringArray = ["eye", "cornea", "iris", "ojo", "pupil"]
const CLAVES_PELO: PackedStringArray = ["hair", "pelo", "cabello", "bangs", "ponytail"]

## [ES] Nombres habituales del hueso de cabeza en rigs Mixamo, Rigify y VRM.
## [EN] Common head bone names across Mixamo, Rigify, and VRM rigs.
const HUESOS_CABEZA: PackedStringArray = [
	"Head", "head", "mixamorig_Head", "mixamorig:Head", "J_Bip_C_Head", "DEF-spine.006"
]

## [ES] Prefijos habituales de huesos secundarios para SpringBoneSimulator3D.
## [EN] Common secondary bone prefixes for SpringBoneSimulator3D.
const CLAVES_SPRING: PackedStringArray = ["hair", "ponytail", "pelo", "cape", "capa", "skirt", "cloth"]


## [ES] Aplica mejoras PBR Forward+ a todos los StandardMaterial3D del modelo.
##      Devuelve el número de superficies mejoradas.
## [EN] Applies Forward+ PBR enhancements to all StandardMaterial3D surfaces in the model.
##      Returns the number of upgraded surfaces.
static func aplicar(modelo: Node3D) -> int:
	if modelo == null or modelo.has_meta("pbr_forward_aplicado"):
		return 0

	var modificados: int = 0
	for nodo: Node in modelo.find_children("*", "MeshInstance3D", true, false):
		var malla: MeshInstance3D = nodo as MeshInstance3D
		if malla == null or malla.mesh == null:
			continue
		var nombre_malla: String = malla.name.to_lower()
		var total_sup: int = malla.mesh.get_surface_count()
		for i: int in range(total_sup):
			var mat: Material = malla.get_active_material(i)
			if not (mat is StandardMaterial3D):
				continue
			var std: StandardMaterial3D = (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
			var clave: String = (std.resource_name + " " + nombre_malla).to_lower()
			if _coincide(clave, CLAVES_OJOS):
				std.clearcoat_enabled = true
				std.clearcoat = 0.9
				std.clearcoat_roughness = 0.08
				std.roughness = minf(std.roughness, 0.14)
				malla.set_surface_override_material(i, std)
				modificados += 1
			elif _coincide(clave, CLAVES_PELO):
				std.anisotropy_enabled = true
				std.anisotropy = 0.35
				std.rim_enabled = true
				std.rim = 0.25
				std.rim_tint = 0.5
				malla.set_surface_override_material(i, std)
				modificados += 1
			elif _coincide(clave, CLAVES_PIEL):
				std.subsurf_scatter_enabled = true
				std.subsurf_scatter_strength = 0.28
				std.subsurf_scatter_skin_mode = true
				std.rim_enabled = true
				std.rim = 0.12
				std.rim_tint = 0.45
				malla.set_surface_override_material(i, std)
				modificados += 1

	modelo.set_meta("pbr_forward_aplicado", true)
	return modificados


## [ES] Adjunta un LookAtModifier3D nativo al hueso de la cabeza del Skeleton3D
##      para seguimiento suave de mirada hacia `objetivo`. Devuelve el nodo creado o null.
## [EN] Attaches a native LookAtModifier3D to the Skeleton3D head bone for smooth
##      gaze tracking toward `objetivo`. Returns the created node or null.
static func configurar_look_at(modelo: Node3D, objetivo: Node3D) -> Node:
	if modelo == null or objetivo == null or not ClassDB.class_exists("LookAtModifier3D"):
		return null
	var esqueleto: Skeleton3D = _buscar_esqueleto(modelo)
	if esqueleto == null:
		return null
	var hueso_cabeza: String = _encontrar_hueso_cabeza(esqueleto)
	if hueso_cabeza.is_empty():
		return null

	var existente: Node = esqueleto.get_node_or_null("LookAtCabeza")
	var mod: Node = existente if existente != null else ClassDB.instantiate("LookAtModifier3D") as Node
	if mod == null:
		return null

	if existente == null:
		mod.name = "LookAtCabeza"
		esqueleto.add_child(mod)

	mod.set("bone_name", hueso_cabeza)
	mod.set("target_node", mod.get_path_to(objetivo))
	mod.set("duration", 0.35)
	mod.set("influence", 0.65)
	mod.set("use_angle_limitation", true)
	mod.set("symmetry_limitation", true)
	mod.set("primary_limit_angle", deg_to_rad(55.0))
	mod.set("secondary_limit_angle", deg_to_rad(30.0))
	return mod


## [ES] Configura SpringBoneSimulator3D nativo en cadenas de huesos de pelo/ropa
##      si el esqueleto dispone de ellos. Devuelve el número de cadenas registradas.
## [EN] Configures native SpringBoneSimulator3D on hair/clothing bone chains when
##      present in the skeleton. Returns the number of registered chains.
static func configurar_spring_bones(modelo: Node3D) -> int:
	if modelo == null or modelo.has_meta("spring_bones_aplicados"):
		return 0
	if not ClassDB.class_exists("SpringBoneSimulator3D"):
		return 0
	var esqueleto: Skeleton3D = _buscar_esqueleto(modelo)
	if esqueleto == null:
		return 0

	var raices: Array[int] = []
	for idx: int in range(esqueleto.get_bone_count()):
		var nombre: String = esqueleto.get_bone_name(idx).to_lower()
		if not _coincide(nombre, CLAVES_SPRING):
			continue
		var padre: int = esqueleto.get_bone_parent(idx)
		if padre >= 0 and _coincide(esqueleto.get_bone_name(padre).to_lower(), CLAVES_SPRING):
			continue
		if not esqueleto.get_bone_children(idx).is_empty():
			raices.append(idx)

	modelo.set_meta("spring_bones_aplicados", true)
	if raices.is_empty():
		return 0

	var sim: Node = ClassDB.instantiate("SpringBoneSimulator3D") as Node
	if sim == null:
		return 0
	sim.name = "SpringBoneAvatar"
	esqueleto.add_child(sim)

	var cadenas: int = 0
	for raiz_idx: int in raices:
		var fin_idx: int = _hoja_mas_profunda(esqueleto, raiz_idx)
		if fin_idx == raiz_idx:
			continue
		if sim.has_method("set_setting_count"):
			sim.call("set_setting_count", cadenas + 1)
			sim.call("set_root_bone", cadenas, raiz_idx)
			sim.call("set_end_bone", cadenas, fin_idx)
			sim.call("set_stiffness", cadenas, 0.35)
			sim.call("set_drag", cadenas, 0.45)
			sim.call("set_gravity", cadenas, 0.25)
			cadenas += 1

	return cadenas


## [ES] Busca el primer Skeleton3D dentro del árbol del modelo.
## [EN] Finds the first Skeleton3D inside the model hierarchy.
static func _buscar_esqueleto(modelo: Node3D) -> Skeleton3D:
	for h: Node in modelo.find_children("*", "Skeleton3D", true, false):
		return h as Skeleton3D
	return null


## [ES] Localiza el nombre real del hueso de cabeza en el esqueleto.
## [EN] Locates the actual head bone name in the skeleton.
static func _encontrar_hueso_cabeza(esqueleto: Skeleton3D) -> String:
	for candidato: String in HUESOS_CABEZA:
		if esqueleto.find_bone(candidato) >= 0:
			return candidato
	return ""


## [ES] Recorre los hijos de un hueso hasta encontrar la punta de la cadena.
## [EN] Walks bone children to find the tip of a bone chain.
static func _hoja_mas_profunda(esqueleto: Skeleton3D, idx: int) -> int:
	var actual: int = idx
	var hijos: PackedInt32Array = esqueleto.get_bone_children(actual)
	while not hijos.is_empty():
		actual = hijos[0]
		hijos = esqueleto.get_bone_children(actual)
	return actual


## [ES] Comprueba si `texto` contiene alguna de las subcadenas de `claves`.
## [EN] Checks whether `texto` contains any substring from `claves`.
static func _coincide(texto: String, claves: PackedStringArray) -> bool:
	for c: String in claves:
		if texto.contains(c):
			return true
	return false
