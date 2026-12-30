extends Node3D
## ES: Alta de ciudadano dentro de la Isla Única LucIA.
##     Recorre el alta completa con el espacio real de la DAO:
##       1. Despacho de LucIA: el nuevo jugador aparece frente al escritorio.
##       2. Plaza de registro: camina a las cuatro estaciones cardinales y las sella.
##       3. Carrusel: la DAO muestra el carrusel de avatares y el jugador elige uno.
##       4. Bienvenida: LucIA recibe al nuevo ciudadano en el metaverso.
##       5. Espejo: cinemática del avatar elegido caminando al podio, donde el
##          editor de aspecto lo personaliza dentro de la DAO, sin sala aparte.
##       6. Portal: la cámara pasa a su espalda, el jugador toma el mando y cruza el
##          portal; ahí nace su isla y `Boot` monta el mundo.
##     Durante el alta sólo existen la DAO y su mar: las islas de jugador aparecen
##     cuando el portal registra la isla, nunca antes.
##
## EN: Citizen onboarding inside the Unique Island LucIA (DAO).
##     Walks through the full registration inside the real DAO space:
##       1. LucIA's office: the new player spawns in front of the desk.
##       2. Registration plaza: walks to the four cardinal stations and seals them.
##       3. Carousel: the DAO displays the avatar carousel and the player picks one.
##       4. Welcome: LucIA greets the new citizen in the metaverse.
##       5. Mirror: cinematic of the chosen avatar walking to the podium, where the
##          appearance editor customizes it inside the DAO (no separate room).
##       6. Portal: camera moves behind the player, who takes control and crosses
##          the portal; their island is born there and `Boot` mounts the world.
##     During onboarding only the DAO and its sea exist: player islands appear
##     only when the portal registers the island, never before.

signal fase_cambiada(fase: StringName)
signal onboarding_completado(avatar_scene: String)

const RUTA_DAO := "res://lucia3D/IslaUnicaLucIA/ESCENAS/IslaUnicaLucIA.tscn"
const RUTA_MUNDO := "res://WoldVirtual3DP2P.tscn"
const RUTA_BLOQUE := "res://ESCENAS/sceneOPTM/constructor/chunk3DBLOCK/ISLA3Dblock.tscn"
const EDITOR_SCENE: PackedScene = preload("res://avatares/EditorAspecto.tscn")
const VozLucIA = preload("res://lucia3D/IslaUnicaLucIA/ONBOARDING/VozLucIA.gd")
const Catalogo = preload("res://avatares/CatalogoAvatares.gd")
const Identidad = preload("res://gdscrip/Identidad.gd")
const RedSesion = preload("res://gdscrip/Red.gd")

const SUELO_ATRIO := 41.7
const ALTO_DAIS := 42.2
const OFICINA_SPAWN := Vector3(0.0, 42.2, 5.2)

@export var autoprueba := false

var _nick := ""
var _modular_token := ""
var _enlace_invitacion := ""
var _sonda: Node = null
var _ocupados: Array = []
var _dao: Node3D = null
var _interior: Node = null
var _plaza: Node = null
var _carrusel: Node = null
var _portal: Node = null
var _zona: Node3D = null
var _jugador: Node3D = null
var _lucia: Node3D = null
var _lucia_anclaje: Node3D = null
var _lucia_sigue := false
## Cuerpos que el rayo de suelo de LucIA no debe pisar: la malla de la isla
## (su cúpula tiene colisión trimesh) y su propia cápsula estática del despacho.
var _exclusiones_suelo: Array[RID] = []
var _editor: Node3D = null
var _avatar_id := ""
var _cruzando := false
var _fase: StringName = &""
var _regreso := false
var _contenedor_miembros_dao: Node3D = null
var _avatares_miembros_dao: Dictionary = {}
var _servicio_conexion_modular: Node = null

# Sistema Blockchain DAO de 4 bloques en estaciones
var _bloques_dao: Array = []
var _ultimo_hash_bloque := ""
var _panel_estacion: PanelContainer = null
var _btn_aceptar_proteger: Button = null
var _lbl_estacion_hash: Label = null
var _lbl_estacion_info: Label = null
var _confirmado_estacion := false

var _camara: Camera3D = null
var _cam_pos: Node3D = null
var _cam_meta: Node3D = null
var _tween_camara: Tween = null
var _seguir := false
var _offset_seguir := Vector3(4.2, 1.9, -3.6)

var _hud: CanvasLayer = null
var _dialogo: PanelContainer = null
var _dialogo_nombre: Label = null
var _dialogo_texto: Label = null
var _paso_label: Label = null
var _pista_label: Label = null
var _tween_dialogo: Tween = null

var _voz_oficial: Node = null


func set_nick(nick: String) -> void:
	_nick = nick.strip_edges()


func set_ocupados(plazas: Array) -> void:
	_ocupados = plazas.duplicate()


func _ready() -> void:
	if OS.get_environment("WVP_DAO_FLOW_TEST") == "1":
		autoprueba = true
		print("[OnboardingDAO] Modo de prueba integral activado para este perfil aislado")
	if get_tree().current_scene == self or get_parent() == get_tree().root:
		name = "WoldVirtual3DP2P"
		if get_node_or_null("Sonda") == null:
			var sonda := preload("res://gdscrip/Sonda.gd").new()
			sonda.name = "Sonda"
			add_child(sonda)
	if FileAccess.file_exists("user://abrir_recepcion.flag"):
		DirAccess.remove_absolute(ProjectSettings.globalize_path("user://abrir_recepcion.flag"))
	var perfil := ConfigFile.new()
	if perfil.load("user://registro.cfg") == OK and FileAccess.file_exists("user://cuenta.json"):
		var cuenta = JSON.parse_string(FileAccess.get_file_as_string("user://cuenta.json"))
		_regreso = cuenta is Dictionary and not str(cuenta.get("cuenta_hash", "")).is_empty() \
				and not str(perfil.get_value("jugador", "avatar_scene", "")).is_empty()
	_entorno()
	_mar()
	_montar_dao()
	await get_tree().process_frame
	await get_tree().process_frame
	if _dao == null:
		push_error("[OnboardingDAO] sin Isla Única LucIA; el alta no puede empezar")
		return
	_plaza = _dao.call("plaza_registro") if _dao.has_method("plaza_registro") else null
	_interior = _dao.get_node_or_null("InteriorDAO")
	if _interior != null:
		_carrusel = _interior.call("carrusel")
		_portal = _interior.call("portal")
		_zona = _interior.call("zona_personalizacion")
		_lucia = _interior.call("lucia") if _interior.has_method("lucia") else null
		if _lucia != null:
			_lucia_anclaje = _lucia.get_parent() as Node3D
	_preparar_exclusiones_suelo()
	if _carrusel != null:
		if _carrusel.has_method("set_nick"):
			_carrusel.call("set_nick", _nick)
		if _carrusel.has_method("set_ocupados"):
			_carrusel.call("set_ocupados", _ocupados)
		# La cinemática decide cuándo se abre: la proximidad queda apagada.
		if _carrusel.has_method("set_auto_abrir"):
			_carrusel.call("set_auto_abrir", false)
	if _portal is Area3D:
		# La salida del despacho cruza la vertical del portal; sin monitor no hay
		# cruce accidental durante la cinemática.
		(_portal as Area3D).monitoring = false
	_crear_jugador()
	_crear_camara()
	_construir_hud()
	_voz_oficial = VozLucIA.new()
	_voz_oficial.name = "VozLucIA"
	add_child(_voz_oficial)
	if _portal != null and _portal.has_signal("portal_cruzado"):
		_portal.connect("portal_cruzado", _al_cruzar_portal)
	if _regreso:
		_interior.call("configurar_asamblea")
		if _plaza != null:
			_plaza.hide()
			_plaza.process_mode = Node.PROCESS_MODE_DISABLED
		_recepcion_ciudadano()
	else:
		_secuencia()
	var servicio := _obtener_servicio_conexion_modular()
	if servicio != null and servicio.has_method("habilitado") and servicio.call("habilitado"):
		if servicio.has_signal("miembros_actualizados"):
			var senal: Signal = Signal(servicio, "miembros_actualizados")
			if not senal.is_connected(_actualizar_miembros_dao):
				senal.connect(_actualizar_miembros_dao)
		if servicio.has_method("refrescar_miembros"):
			await servicio.call("refrescar_miembros", _sonda)


# ---------------------------------------------------------------------------
# Montaje del espacio real
# ---------------------------------------------------------------------------

func _entorno() -> void:
	if get_tree().root.find_child("WorldEnvironment", true, false) != null:
		return
	var recurso: Resource = load(RUTA_MUNDO)
	if not (recurso is PackedScene):
		return
	var mundo: Node = (recurso as PackedScene).instantiate()
	var ambiente: Node = mundo.get_node_or_null("WorldEnvironment")
	var sol: Node = mundo.get_node_or_null("DirectionalLight3D")
	if ambiente != null:
		ambiente.owner = null
		mundo.remove_child(ambiente)
		add_child(ambiente)
	if sol != null:
		sol.owner = null
		mundo.remove_child(sol)
		add_child(sol)
	mundo.free()


func _mar() -> void:
	var plantilla: Resource = load(RUTA_BLOQUE)
	if not (plantilla is PackedScene):
		return
	var bloque: Node = (plantilla as PackedScene).instantiate()
	var oceano: Node = bloque.get_node_or_null("Oceano3D")
	if oceano == null:
		bloque.free()
		return
	bloque.remove_child(oceano)
	oceano.owner = null
	var contenedor := Node3D.new()
	contenedor.name = "BloqueDAO"
	add_child(contenedor)
	contenedor.add_child(oceano)
	bloque.free()


func _montar_dao() -> void:
	# La escena principal (WoldVirtual3DP2P) ya trae la sede como hermana del
	# mundo. Instanciar otra la descartaría por duplicada y el alta se quedaría
	# sin DAO; se reutiliza la que ya está viva.
	var existente := get_tree().get_first_node_in_group("isla_unica_lucia") as Node3D
	if existente != null:
		_dao = existente
		return
	var recurso: Resource = load(RUTA_DAO)
	if not (recurso is PackedScene):
		push_error("[OnboardingDAO] no carga " + RUTA_DAO)
		return
	_dao = (recurso as PackedScene).instantiate() as Node3D
	if _dao == null:
		return
	add_child(_dao)


func _crear_jugador() -> void:
	var id := Avatares.id_actual
	if id.is_empty():
		id = str(Catalogo.por_indice(0).get("id", ""))
	if id.is_empty():
		return
	_avatar_id = id
	var nodo: Node3D = Catalogo.crear(id)
	if nodo == null:
		return
	nodo.name = "Jugador"
	nodo.set("es_selector", true)
	nodo.position = OFICINA_SPAWN
	# Aún no hay avatar elegido: el arranque es de LucIA y el avatar se muestra
	# al confirmarse en el carrusel.
	nodo.visible = false
	add_child(nodo)
	# El avatar mira hacia su +Z local: se encara al despacho, no con look_at.
	nodo.rotation.y = atan2(0.0 - OFICINA_SPAWN.x, -0.6 - OFICINA_SPAWN.z)
	_jugador = nodo


const CamaraOnboardingScript = preload("res://lucia3D/IslaUnicaLucIA/ONBOARDING/CamaraOnboarding.gd")

var _cam_ctrl: Node3D = null


func _crear_camara() -> void:
	_cam_ctrl = CamaraOnboardingScript.new()
	_cam_ctrl.name = "CamaraOnboarding"
	add_child(_cam_ctrl)
	_cam_pos = _cam_ctrl.cam_pos
	_cam_meta = _cam_ctrl.cam_meta
	_camara = _cam_ctrl.camara


# ---------------------------------------------------------------------------
# HUD de la cinemática
# ---------------------------------------------------------------------------

func _construir_hud() -> void:
	_hud = CanvasLayer.new()
	_hud.name = "HUDOnboarding"
	_hud.layer = 40
	add_child(_hud)

	var cabecera := Label.new()
	cabecera.text = "SEDE DE LA DAO · ASAMBLEAS" if _regreso else "SEDE DE LA DAO · ALTA DE CIUDADANO"
	cabecera.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cabecera.set_anchors_preset(Control.PRESET_CENTER_TOP)
	cabecera.offset_left = -520.0
	cabecera.offset_right = 520.0
	cabecera.offset_top = 22.0
	cabecera.offset_bottom = 52.0
	cabecera.add_theme_font_size_override("font_size", 20)
	cabecera.add_theme_color_override("font_color", Color(0.95, 0.82, 0.45))
	cabecera.add_theme_color_override("font_outline_color", Color(0.02, 0.04, 0.07))
	cabecera.add_theme_constant_override("outline_size", 6)
	cabecera.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.add_child(cabecera)
