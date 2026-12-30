extends Node3D
## Interior de la Isla Única LucIA: atrio de la DAO bajo la cúpula.
##
## Sustituye el interior crudo del GLB (sin suelo ni luz) por un salón
## diseñado: plataforma sobre la meseta, terraza perimetral con rampas,
## despacho de LucIA bajo el óculo, carrusel de avatares y portal.
##
## Todo se construye con primitivas y materiales estándar de Godot, igual que
## `LuciaOficina`, para no depender de assets externos: el GLB sólo aporta la
## isla y la cubierta metálica de la cúpula.

const SUELO_Y := 41.7
const RADIO_ATRIO := 31.0
const RADIO_OFICINA := 7.2
const ALTURA_DAIS := 0.5
const RUTA_LUCIA := "res://lucia3D/GLTF_lucIA/AreaDeTrabajo/Constructor3D_IA/LucIAbsIA.tscn"

const COLOR_ACERO := Color(0.045, 0.055, 0.075)
const COLOR_ACERO_CLARO := Color(0.09, 0.11, 0.145)
const COLOR_ORO := Color(0.72, 0.54, 0.18)
const COLOR_CIAN := Color(0.12, 0.72, 1.0)
const COLOR_MADERA := Color(0.36, 0.26, 0.16)

var _lucia: Node3D = null
var _aro_holo: Node3D = null
var _artefactos: Array[Node3D] = []
var _t := 0.0


func _ready() -> void:
	_construir_suelo()
	_construir_terrazas()
	_construir_pilares()
	_construir_vitrinas()
	_construir_boveda()
	_construir_oficina()
	_construir_iluminacion()
	_cargar_lucia()
	var perfil := ConfigFile.new()
	if perfil.load("user://registro.cfg") == OK and FileAccess.file_exists("user://cuenta.json"):
		var cuenta = JSON.parse_string(FileAccess.get_file_as_string("user://cuenta.json"))
		if cuenta is Dictionary and not str(cuenta.get("cuenta_hash", "")).is_empty() \
				and not str(perfil.get_value("jugador", "avatar_scene", "")).is_empty():
			configurar_asamblea()


func _process(delta: float) -> void:
	_t += delta
	if _aro_holo != null:
		_aro_holo.rotation.y += delta * 0.35
	for artefacto in _artefactos:
		if is_instance_valid(artefacto):
			artefacto.rotation.y += delta * 0.8


# ---------------------------------------------------------------------------
# Materiales y primitivas
# ---------------------------------------------------------------------------

func _mat(color: Color, roughness := 0.7, metal := 0.0,
		emision := Color.BLACK, energia := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	m.metallic = metal
	if emision != Color.BLACK:
		m.emission_enabled = true
		m.emission = emision
		m.emission_energy_multiplier = energia
	return m


func _caja(nombre: String, tam: Vector3, pos: Vector3, mat: Material,
		rot := Vector3.ZERO, padre: Node3D = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nombre
	var caja := BoxMesh.new()
	caja.size = tam
	mi.mesh = caja
	mi.material_override = mat
	mi.position = pos
	mi.rotation = rot
	(padre if padre != null else self).add_child(mi)
	return mi


func _cilindro(nombre: String, radio_sup: float, radio_inf: float, alto: float,
		pos: Vector3, mat: Material, padre: Node3D = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nombre
	var cil := CylinderMesh.new()
	cil.top_radius = radio_sup
	cil.bottom_radius = radio_inf
	cil.height = alto
	cil.radial_segments = 96
	mi.mesh = cil
	mi.material_override = mat
	mi.position = pos
	(padre if padre != null else self).add_child(mi)
	return mi


func _aro(nombre: String, radio_int: float, radio_ext: float, pos: Vector3,
		mat: Material, padre: Node3D = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = nombre
	var toro := TorusMesh.new()
	toro.inner_radius = radio_int
	toro.outer_radius = radio_ext
	toro.rings = 128
	toro.ring_segments = 8
	mi.mesh = toro
	mi.material_override = mat
	mi.position = pos
	(padre if padre != null else self).add_child(mi)
	return mi


func _colision(nombre: String, forma: Shape3D, pos: Vector3, rot := Vector3.ZERO,
		padre: Node3D = null) -> StaticBody3D:
	var cuerpo := StaticBody3D.new()
	cuerpo.name = nombre
	var nodo := CollisionShape3D.new()
	nodo.shape = forma
	cuerpo.add_child(nodo)
	cuerpo.position = pos
	cuerpo.rotation = rot
	(padre if padre != null else self).add_child(cuerpo)
	return cuerpo


func _texto(nombre: String, contenido: String, pos: Vector3, tam: int, color: Color,
		billboard := true, ancho := 0.006) -> Label3D:
	var etiqueta := Label3D.new()
	etiqueta.name = nombre
	etiqueta.text = contenido
	etiqueta.font_size = tam
	etiqueta.pixel_size = ancho
	etiqueta.modulate = color
	etiqueta.outline_modulate = Color(0.01, 0.03, 0.06, 1.0)
	etiqueta.outline_size = 10
	etiqueta.billboard = BaseMaterial3D.BILLBOARD_ENABLED if billboard else BaseMaterial3D.BILLBOARD_DISABLED
	etiqueta.position = pos
	add_child(etiqueta)
	return etiqueta


# ---------------------------------------------------------------------------
# Suelo y terraza
# ---------------------------------------------------------------------------

func _construir_suelo() -> void:
	# Plataforma maciza sobre la meseta: cubre el anillo de terreno que asoma
	# dentro de la cúpula y deja el salón a 1,5 m sobre la isla.
	var piso := _cilindro("PisoAtrio", RADIO_ATRIO, RADIO_ATRIO + 0.5, 1.5,
			Vector3(0.0, SUELO_Y - 0.75, 0.0), _mat(COLOR_ACERO, 0.38, 0.55))
	piso.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var forma := CylinderShape3D.new()
	forma.radius = RADIO_ATRIO
	forma.height = 1.5
	_colision("ColisionPisoAtrio", forma, Vector3(0.0, SUELO_Y - 0.75, 0.0))

	var oro := _mat(COLOR_ORO, 0.28, 0.85, COLOR_ORO, 0.55)
	var cian := _mat(Color(0.02, 0.08, 0.1), 0.3, 0.2, COLOR_CIAN, 2.6)
	_aro("AroOficina", RADIO_OFICINA + 0.15, RADIO_OFICINA + 0.5, Vector3(0.0, SUELO_Y + 0.03, 0.0), oro)
	_aro("AroSalon", 14.05, 14.35, Vector3(0.0, SUELO_Y + 0.03, 0.0), cian)
	_aro("AroTerraza", 21.45, 21.8, Vector3(0.0, SUELO_Y + 0.03, 0.0), oro)
	_aro("AroBorde", 30.35, 30.7, Vector3(0.0, SUELO_Y + 0.03, 0.0), oro)

	# Radial de energía entre el despacho y el carrusel.
	for i in 8:
		var ang := deg_to_rad(22.5 + 45.0 * i)
		var centro := Vector3(sin(ang), 0.0, cos(ang)) * 10.85
		_caja("Radial_%d" % i, Vector3(0.16, 0.03, 6.8),
				Vector3(centro.x, SUELO_Y + 0.04, centro.z), cian, Vector3(0.0, ang, 0.0))


func _construir_terrazas() -> void:
	# Cuatro rampas anchas en los puntos cardinales: suben de la isla a la
	# terraza de la DAO (40,2 -> 41,7) atravesando los accesos de la cúpula.
	var metal := _mat(COLOR_ACERO_CLARO, 0.42, 0.45)
	var oro := _mat(COLOR_ORO, 0.3, 0.85, COLOR_ORO, 0.5)
	# El terreno sube distinto en cada punto cardinal: la rampa de Este arranca
	# en 40,33 y la de Oeste en 41,18. Cada perfil ajusta su pendiente para que
	# el borde alto siga a ras de la terraza y la boca no quede enterrada.
	var perfiles := [
		{"inclinacion": atan2(1.5, 5.0), "y": 40.75, "baranda": 41.05},
		{"inclinacion": asin(1.37 / 5.6), "y": 40.869558, "baranda": 41.169558},
		{"inclinacion": atan2(1.5, 5.0), "y": 40.75, "baranda": 41.05},
		{"inclinacion": asin(0.52 / 5.6), "y": 41.290648, "baranda": 41.590648},
	]
	for i in 4:
		# Las colisiones viven en la escena; el constructor sólo añade lo visual.
		var nombre_rampa: String = ["RampaSur", "RampaEste", "RampaNorte", "RampaOeste"][i]
		var nodo := get_node_or_null(nombre_rampa) as Node3D
		if nodo == null:
			nodo = Node3D.new()
			nodo.name = nombre_rampa
			nodo.rotation.y = [0.0, -PI * 0.5, PI, PI * 0.5][i]
			add_child(nodo)
		var inclinacion: float = perfiles[i]["inclinacion"]
		var y_rampa: float = perfiles[i]["y"]
		var y_baranda: float = perfiles[i]["baranda"]
		# El borde alto queda a ras del suelo del atrio: sin escalón, se sale
		# caminando de la terraza por las cuatro rampas.
		_caja("Superficie", Vector3(7.2, 0.3, 5.6), Vector3(0.0, y_rampa, 33.45), metal,
				Vector3(inclinacion, 0.0, 0.0), nodo)
		if nodo.get_node_or_null("ColisionRampa") == null:
			var forma := BoxShape3D.new()
			forma.size = Vector3(7.2, 0.3, 5.6)
			_colision("ColisionRampa", forma, Vector3(0.0, y_rampa, 33.45),
					Vector3(inclinacion, 0.0, 0.0), nodo)
		for lado in [-3.45, 3.45]:
			_caja("Baranda", Vector3(0.18, 0.26, 5.6), Vector3(lado, y_baranda, 33.45), oro,
					Vector3(inclinacion, 0.0, 0.0), nodo)
		if nodo.get_node_or_null("ColisionBarandas") == null:
			# La baranda visual también frena: ningún borde de rampa queda abierto.
			var barandas := StaticBody3D.new()
			barandas.name = "ColisionBarandas"
			nodo.add_child(barandas)
			for lado in [-3.45, 3.45]:
				var forma_baranda := BoxShape3D.new()
				forma_baranda.size = Vector3(0.18, 0.26, 5.6)
				var baranda := CollisionShape3D.new()
				baranda.name = "BarandaIzq" if lado < 0.0 else "BarandaDer"
				baranda.shape = forma_baranda
				baranda.position = Vector3(lado, y_baranda, 33.45)
				baranda.rotation.x = inclinacion
				barandas.add_child(baranda)

	# Petril de la terraza, con huecos en las cuatro rampas.
	var petril := _mat(COLOR_ACERO_CLARO, 0.4, 0.5, Color(0.02, 0.1, 0.14), 0.6)
	var remate := _mat(COLOR_ORO, 0.3, 0.85, COLOR_ORO, 0.5)
	for i in 32:
		var ang := TAU * float(i) / 32.0
		if i % 8 == 0:
			continue
		var centro := Vector3(sin(ang), 0.0, cos(ang)) * 30.4
		# Los dos tramos que flanquean cada boca se corren hacia fuera: la rampa
		# mide 7,2 m y el hueco de un solo tramo sólo deja 5,97 m.
		var resto := i % 8
		if resto == 1 or resto == 7:
			var tangente := Vector3(cos(ang), 0.0, -sin(ang))
			centro += tangente * (0.55 if resto == 1 else -0.55)
		_caja("Petril_%d" % i, Vector3(5.4, 0.9, 0.45),
				Vector3(centro.x, SUELO_Y + 0.45, centro.z), petril, Vector3(0.0, ang, 0.0))
		_caja("RematePetril_%d" % i, Vector3(5.4, 0.1, 0.55),
				Vector3(centro.x, SUELO_Y + 0.95, centro.z), remate, Vector3(0.0, ang, 0.0))


func _construir_pilares() -> void:
	var metal := _mat(COLOR_ACERO_CLARO, 0.35, 0.7)
	var oro := _mat(COLOR_ORO, 0.3, 0.85, COLOR_ORO, 0.6)
	var cian := _mat(Color(0.02, 0.1, 0.14), 0.3, 0.2, COLOR_CIAN, 2.8)
	for i in 8:
		var ang := deg_to_rad(22.5 + 45.0 * i)
		var centro := Vector3(sin(ang), 0.0, cos(ang)) * 19.8
		_caja("Pilar_%d" % i, Vector3(0.9, 5.2, 0.9),
				Vector3(centro.x, SUELO_Y + 2.6, centro.z), metal)
		_caja("Capitel_%d" % i, Vector3(1.4, 0.18, 1.4),
				Vector3(centro.x, SUELO_Y + 5.29, centro.z), oro)
		var interior := Vector3(-centro.x, 0.0, -centro.z).normalized()
		_caja("Filamento_%d" % i, Vector3(0.14, 4.0, 0.14),
				Vector3(centro.x + interior.x * 0.5, SUELO_Y + 2.5, centro.z + interior.z * 0.5), cian)
		var orbe := _cilindro("Farol_%d" % i, 0.26, 0.34, 0.5,
				Vector3(centro.x, SUELO_Y + 5.85, centro.z),
				_mat(Color(0.4, 0.75, 0.9), 0.2, 0.3, COLOR_CIAN, 2.2))
		orbe.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_caja("Varilla_%d" % i, Vector3(0.05, 1.4, 0.05),
				Vector3(centro.x, SUELO_Y + 6.75, centro.z), metal)


func _construir_vitrinas() -> void:
	# Cuatro vitrinas de la DAO entre los pilares: votación, tesoro,
	# propuestas y registro. Cristal con marco dorado y pieza flotante.
	var cristal := _mat(Color(0.1, 0.35, 0.5, 0.16), 0.08, 0.1, Color(0.1, 0.45, 0.6), 0.6)
	cristal.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var oro := _mat(COLOR_ORO, 0.3, 0.85, COLOR_ORO, 0.7)
	var titulos := ["VOTACIÓN", "TESORO", "PROPUESTAS", "REGISTRO"]
	for i in 4:
		var ang := deg_to_rad(45.0 + 90.0 * i)
		var centro := Vector3(sin(ang), 0.0, cos(ang)) * 18.6
		var base := _caja("VitrinaBase_%d" % i, Vector3(2.6, 0.5, 2.6),
				Vector3(centro.x, SUELO_Y + 0.25, centro.z), _mat(COLOR_ACERO_CLARO, 0.35, 0.6),
				Vector3(0.0, ang, 0.0))
		base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		_caja("VitrinaCristal_%d" % i, Vector3(2.2, 2.4, 2.2),
				Vector3(centro.x, SUELO_Y + 1.7, centro.z), cristal, Vector3(0.0, ang, 0.0))
		for esquina in [Vector2(-1.12, -1.12), Vector2(1.12, -1.12), Vector2(-1.12, 1.12), Vector2(1.12, 1.12)]:
			var desfase := Vector3(esquina.x, 0.0, esquina.y).rotated(Vector3.UP, ang)
			_caja("VitrinaEsquina_%d" % i, Vector3(0.07, 2.4, 0.07),
					Vector3(centro.x + desfase.x, SUELO_Y + 1.7, centro.z + desfase.z), oro)
		_caja("VitrinaTapa_%d" % i, Vector3(2.4, 0.12, 2.4),
				Vector3(centro.x, SUELO_Y + 2.95, centro.z), oro, Vector3(0.0, ang, 0.0))
		var pieza := MeshInstance3D.new()
		pieza.name = "Pieza_%d" % i
		var esfera := SphereMesh.new()
		esfera.radius = 0.34
		esfera.height = 0.68
		esfera.radial_segments = 4
