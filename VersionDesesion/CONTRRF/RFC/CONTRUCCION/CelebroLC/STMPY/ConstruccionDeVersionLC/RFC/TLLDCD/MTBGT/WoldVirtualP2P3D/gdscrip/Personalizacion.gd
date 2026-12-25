class_name Personalizacion
extends RefCounted
## Aspecto del avatar elegido, editable sin morph targets.
##
## Los GLB no traen blend shapes, pero:
## - cada prenda es una malla aparte con su material -> se tinta por separado;
## - la malla del cuerpo se puede deformar en espacio de reposo por regiones
##   (nariz, labios, orejas, ojos) y por zonas del cuerpo (torso, brazos,
##   piernas), manteniendo UV, huesos y pesos, asi que la animacion sigue
##   intacta;
## - la altura se aplica escalando el nodo visual del modelo (nunca el
##   CharacterBody3D, para no deformar la capsula de colision).

const SECCION := "personalizacion"
const ORDEN := ["piel", "pelo", "camiseta", "pantalon", "zapatillas"]
const PROPORCIONES := ["altura_cm", "ancho", "cabeza", "hombros", "torso", "brazos", "piernas"]
const ROSTRO := ["nariz", "labios", "orejas", "ojos"]
## Expresiones faciales: shape keys resueltos por codigo, porque los GLB de los
## 24 avatares no traen morph targets (`targets: 0`) y `set_blend_shape_value`
## no tendria nada que mover. Se adaptan los presets de VRM que usa el addon
## V-Sekai/vrm-importer (Asset Library 2031) a deformacion analitica de vertices.
const EXPRESIONES := ["sonrisa", "enfado", "tristeza", "sorpresa", "parpadeo",
	"boca_abierta", "boca_ancha"]
## Claves numericas que se leen, guardan y replican (cuerpo + cara + expresiones).
const CAMPOS := ["altura_cm", "ancho", "cabeza", "hombros", "torso", "brazos", "piernas",
	"nariz", "labios", "orejas", "ojos",
	"sonrisa", "enfado", "tristeza", "sorpresa", "parpadeo", "boca_abierta", "boca_ancha"]
const NOMBRES := {
	"piel": "Piel",
	"pelo": "Pelo",
	"camiseta": "Camiseta",
	"pantalon": "Pantalon",
	"zapatillas": "Zapatillas",
	"altura_cm": "Altura",
	"ancho": "Complexion",
	"cabeza": "Cabeza",
	"hombros": "Hombros",
	"torso": "Torso",
	"brazos": "Brazos",
	"piernas": "Piernas",
	"nariz": "Nariz",
	"labios": "Labios",
	"orejas": "Orejas",
	"ojos": "Ojos",
	"sonrisa": "Sonrisa",
	"enfado": "Enfado",
	"tristeza": "Tristeza",
	"sorpresa": "Sorpresa",
	"parpadeo": "Parpadeo",
	"boca_abierta": "Boca abierta",
	"boca_ancha": "Boca ancha",
}
const POR_DEFECTO := {
	"piel": Color(1, 1, 1),
	"pelo": Color(1, 1, 1),
	"camiseta": Color(1, 1, 1),
	"pantalon": Color(1, 1, 1),
	"zapatillas": Color(1, 1, 1),
	"altura_cm": 0.0,
	"ancho": 1.0,
	"cabeza": 1.0,
	"hombros": 1.0,
	"torso": 1.0,
	"brazos": 1.0,
	"piernas": 1.0,
	"nariz": 0.0,
	"labios": 0.0,
	"orejas": 0.0,
	"ojos": 0.0,
	"sonrisa": 0.0,
	"enfado": 0.0,
	"tristeza": 0.0,
	"sorpresa": 0.0,
	"parpadeo": 0.0,
	"boca_abierta": 0.0,
	"boca_ancha": 0.0,
}
const RANGOS := {
	"altura_cm": Vector2(0, 30),
	"ancho": Vector2(0.85, 1.15),
	"cabeza": Vector2(0.85, 1.15),
	"hombros": Vector2(0.8, 1.25),
	"torso": Vector2(0.8, 1.25),
	"brazos": Vector2(0.8, 1.25),
	"piernas": Vector2(0.8, 1.25),
	"nariz": Vector2(0, 1),
	"labios": Vector2(0, 1),
	"orejas": Vector2(0, 1),
	"ojos": Vector2(0, 1),
	"sonrisa": Vector2(0, 1),
	"enfado": Vector2(0, 1),
	"tristeza": Vector2(0, 1),
	"sorpresa": Vector2(0, 1),
	"parpadeo": Vector2(0, 1),
	"boca_abierta": Vector2(0, 1),
	"boca_ancha": Vector2(0, 1),
}
const ALTURA_REFERENCIA := 1.75

# Cache por malla compartida: las instancias de un GLB reutilizan el recurso.
static var _cache_arreglos := {}
static var _cache_mascaras := {}
static var _cache_geo := {}
static var _cache_cabeza := {}
static var _cache_vertices := {}


static func leer() -> Dictionary:
	var cfg := ConfigFile.new()
	if cfg.load("user://registro.cfg") != OK:
		return POR_DEFECTO.duplicate()
	var d := POR_DEFECTO.duplicate()
	for clave in ORDEN:
		if cfg.has_section_key(SECCION, clave):
			d[clave] = Color.html(str(cfg.get_value(SECCION, clave, "ffffff")))
	for clave in CAMPOS:
		if cfg.has_section_key(SECCION, clave):
			d[clave] = float(cfg.get_value(SECCION, clave, POR_DEFECTO[clave]))
	# Configs antiguas guardaban "altura" como factor 0.9..1.1.
	if not cfg.has_section_key(SECCION, "altura_cm") and cfg.has_section_key(SECCION, "altura"):
		var viejo := float(cfg.get_value(SECCION, "altura", 1.0))
		d["altura_cm"] = clampf((viejo - 1.0) * 175.0, 0.0, 30.0)
	return normalizar(d)


static func guardar(datos: Dictionary) -> void:
	var d := normalizar(datos)
	var cfg := ConfigFile.new()
	cfg.load("user://registro.cfg")
	for clave in ORDEN:
		cfg.set_value(SECCION, clave, d[clave].to_html(false))
	for clave in CAMPOS:
		cfg.set_value(SECCION, clave, d[clave])
	if cfg.has_section_key(SECCION, "altura"):
		cfg.erase_section_key(SECCION, "altura")
	cfg.save("user://registro.cfg")


static func normalizar(datos: Dictionary) -> Dictionary:
	var d := POR_DEFECTO.duplicate()
	for clave in ORDEN:
		var c: Color = POR_DEFECTO[clave]
		if datos.has(clave):
			if datos[clave] is Color:
				c = datos[clave]
			elif datos[clave] is String:
				c = Color.html(str(datos[clave]))
		d[clave] = Color(clampf(c.r, 0.0, 2.0), clampf(c.g, 0.0, 2.0), clampf(c.b, 0.0, 2.0), 1.0)
	for clave in CAMPOS:
		if datos.has(clave):
			var r: Vector2 = RANGOS[clave]
			d[clave] = clampf(float(datos[clave]), r.x, r.y)
	return d


## Texto compacto para replicar el aspecto a los demas peers.
static func codificar(datos: Dictionary) -> String:
	var d := normalizar(datos)
	var partes := PackedStringArray()
	for clave in ORDEN:
		partes.append(d[clave].to_html(false))
	for clave in CAMPOS:
		partes.append("%.3f" % d[clave])
	return "|".join(partes)


static func decodificar(texto: String) -> Dictionary:
	var partes := texto.split("|")
	if partes.size() < ORDEN.size() + 2:
		return POR_DEFECTO.duplicate()
	var d := {}
	for i in ORDEN.size():
		d[ORDEN[i]] = Color.html(partes[i])
	var resto: Array = CAMPOS
	for i in resto.size():
		var pos := ORDEN.size() + i
		if pos < partes.size():
			d[resto[i]] = partes[pos]
	return normalizar(d)


## Aplica tintes, proporciones y rasgos a un avatar ya instanciado.
static func aplicar(avatar: Node, datos: Dictionary) -> void:
	if avatar == null or not is_instance_valid(avatar):
		return
	var d := normalizar(datos)
	_aplicar_tintes(avatar, d)
	_aplicar_figura(avatar, d)


static func _hay_expresion(d: Dictionary) -> bool:
	for clave in EXPRESIONES:
		if float(d[clave]) > 0.001:
			return true
	return false


## Altura visible actual en metros (para colocar etiquetas sobre la cabeza).
static func altura_total(avatar: Node) -> float:
	if avatar == null or not is_instance_valid(avatar):
		return ALTURA_REFERENCIA
	var modelo := _modelo(avatar)
	var base: float = avatar.get_meta("pers_altura_base", ALTURA_REFERENCIA)
	var escala0: Vector3 = avatar.get_meta("pers_escala_base", Vector3.ONE)
	if modelo == null or escala0.y <= 0.00001:
		return base
	return base * (modelo.scale.y / escala0.y)


static func _aplicar_tintes(avatar: Node, d: Dictionary) -> void:
	var firma := ""
	for clave in ORDEN:
		firma += d[clave].to_html(false) + "|"
	if avatar.get_meta("pers_firma_tintes", "") == firma:
		return
	avatar.set_meta("pers_firma_tintes", firma)

	for nodo in avatar.find_children("*", "MeshInstance3D", true, false):
		var mi := nodo as MeshInstance3D
		if mi.mesh == null:
			continue
		for s in mi.mesh.get_surface_count():
			var parte := _parte_superficie(mi, s)
			if parte == "":
				continue
			var tinte: Color = d[parte]
			var original := mi.mesh.surface_get_material(s)
			if original == null or not (original is BaseMaterial3D) or tinte.is_equal_approx(Color.WHITE):
				mi.set_surface_override_material(s, null)
				continue
			var mat := (original as BaseMaterial3D).duplicate() as BaseMaterial3D
			mat.albedo_color = (original as BaseMaterial3D).albedo_color * tinte
			mi.set_surface_override_material(s, mat)


static func _aplicar_figura(avatar: Node, d: Dictionary) -> void:
	var modelo := _modelo(avatar)
	if modelo == null:
		return
	var sk := _esqueleto(avatar)
	var idx: Dictionary = _indices_huesos(sk) if sk != null else {}
	var cuerpo := _buscar_cuerpo(avatar, idx)
	var pestanas := _buscar_malla(avatar, "eyelas")
	var geo: Dictionary = {}
	if cuerpo != null and cuerpo.mesh != null and sk != null:
		# Los anclajes se miden siempre sobre la malla SIN deformar: los rebuilds
		# sustituyen mi.mesh y medir ahi haria derivar la cara en cada ajuste.
		var malla_base: Mesh = cuerpo.get_meta("pers_mesh_base", cuerpo.mesh)
		var malla_pestanas: Mesh = null
		if pestanas != null:
			malla_pestanas = pestanas.get_meta("pers_mesh_base", pestanas.mesh)
		geo = _geometria(malla_base, malla_pestanas, idx)

	# La malla de algunos GLB no esta en metros, asi que la altura se mide en
	# el esqueleto (HeadTop_End en reposo) y se cachea a escala base.
	var altura_base: float = avatar.get_meta("pers_altura_base", 0.0)
	if altura_base <= 0.0:
		altura_base = _altura_base_mundo(avatar, sk)
		avatar.set_meta("pers_altura_base", altura_base)
	var escala0: Vector3 = avatar.get_meta("pers_escala_base", modelo.scale)
	avatar.set_meta("pers_escala_base", escala0)
	var f: float = (altura_base + float(d["altura_cm"]) / 100.0) / maxf(altura_base, 0.01)
	modelo.scale = Vector3(escala0.x * f * d["ancho"], escala0.y * f, escala0.z * f * d["ancho"])

	if sk != null:
		var i := _hueso(sk, "Head")
		if i >= 0:
			sk.set_bone_pose_scale(i, Vector3.ONE * float(d["cabeza"]))

	if geo.is_empty():
		return
	var hay_expresion := _hay_expresion(d)
	var hay_cara := hay_expresion or float(d["nariz"]) > 0.001 or float(d["labios"]) > 0.001 \
		or float(d["orejas"]) > 0.001 or float(d["ojos"]) > 0.001
	var hay_cuerpo := absf(float(d["torso"]) - 1.0) > 0.001 or absf(float(d["hombros"]) - 1.0) > 0.001 \
		or absf(float(d["brazos"]) - 1.0) > 0.001 or absf(float(d["piernas"]) - 1.0) > 0.001
	var firma := ""
	for clave in ROSTRO + EXPRESIONES + ["hombros", "torso", "brazos", "piernas"]:
		firma += "%.3f|" % d[clave]
	if avatar.get_meta("pers_firma_mallas", "") == firma:
		return
	avatar.set_meta("pers_firma_mallas", firma)
	_reconstruir_mallas(avatar, sk, geo, d, hay_cara, hay_cuerpo, cuerpo)


## Varios avatares agrupan cuerpo, ropa y pelo en una sola malla con varias
## superficies; cada superficie se clasifica por separado.
static func _reconstruir_mallas(avatar: Node, sk: Skeleton3D, geo: Dictionary, d: Dictionary,
		hay_cara: bool, hay_cuerpo: bool, cuerpo: MeshInstance3D) -> void:
	var idx := _indices_huesos(sk)
	for nodo in avatar.find_children("*", "MeshInstance3D", true, false):
		var mi := nodo as MeshInstance3D
		if mi.mesh == null:
			continue
		var base: Mesh = mi.get_meta("pers_mesh_base", mi.mesh)
		mi.set_meta("pers_mesh_base", base)

		var trabajo := false
		for s in base.get_surface_count():
			var parte := _parte_superficie(mi, s)
