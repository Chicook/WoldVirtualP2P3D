extends Node3D
## Recepción Oficial de LucIA 3D en el Metaverso P2P (discusión #86).
##
## Idea fuerza: «una cuenta = un bloque = un archivo».
## Al crear la cuenta, el servidor oficial de bloques (STM_BKCH) mina un bloque y
## devuelve su hash. **Ese hash ES la cuenta**: no hay contraseña ni frase
## semilla que recordar. El .zip que se descarga es la copia de ese hash; si se
## pierde, se pierde la cuenta, y aquí se dice a la cara.
##
## Versión Oficial conectada al visor C# y al servidor blockchain oficial (puerto 8545):
## con la cuenta en el PC se entra directamente.

signal recepcion_completada(modo: String)

const ESCENA_LUCIA := preload("res://lucia3D/GLTF_lucIA/AreaDeTrabajo/Constructor3D_IA/LucIA_Interfaz.tscn")
const Identidad = preload("res://gdscrip/Identidad.gd")
const Catalogo = preload("res://avatares/CatalogoAvatares.gd")
const Pers = preload("res://gdscrip/Personalizacion.gd")

const RUTA_CUENTA := "user://cuenta.json"
const RUTA_UBICACION := "user://ubicacion_smtplc.json"

const URL_BASE := "http://127.0.0.1:8545"
const URL_ALTA := URL_BASE + "/alta-cuenta"
const URL_ZIP := URL_BASE + "/descargar-cuenta-zip"

const NICK_MIN := 10
const NICK_MAX := 15

var _lucia: Node3D
var _idle: Node
var _boca: Node
var _movimiento: Node
var _modo := "nuevo"          # "nuevo" = sin cuenta · "existente" = cuenta en este PC
var _cuenta: Dictionary = {}  # contenido de user://cuenta.json cuando existe
var _nick_actual := ""
var _creando := false
var _cuenta_creada := false

var _capa: CanvasLayer
var _titulo: Label
var _sub: Label
var _guia: Label
var _estado: Label
var _nick: LineEdit
var _boton: Button
var _hash_label: Label
var _boton_guardar: Button
var _boton_importar: Button
var _boton_conectar: Button
var _estado_conexion: Label
var _timer_conexion: Timer
var _resultado_mtime := 0

## Túnel DAO — LucIA como HOST abre un segundo túnel Cloudflare (puerto 8766)
## para la DAO como centro de reuniones/asambleas del metaverso.
var _boton_dao: Button
var _estado_dao: Label
var _timer_dao: Timer
var _dao_mtime := 0
var _avatar_caminable := false


func _ready() -> void:
	_detectar_modo()
	print("[Recepcion] modo=", _modo, " · nick=", _nick_actual,
		" · cuenta=", FileAccess.file_exists(RUTA_CUENTA))
	_montar_lucia()
	_montar_formulario()
	_montar_conexion()
	_montar_dao()
	_preparar_avatar_oficina()
	_saludar()


## Nick de la cuenta, para que el Boot lo use en el carrusel y en el saludo.
func nick_cuenta() -> String:
	return _nick_actual


func _detectar_modo() -> void:
	if FileAccess.file_exists(RUTA_CUENTA):
		var crudo := FileAccess.get_file_as_string(RUTA_CUENTA)
		var datos = JSON.parse_string(crudo)
		if typeof(datos) == TYPE_DICTIONARY:
			var hash := str(datos.get("cuenta_hash", "")).strip_edges()
			var nick := str(datos.get("nick", datos.get("usuario", ""))).strip_edges()
			if _hash_valido(hash) and not nick.is_empty():
				_cuenta = datos
				_nick_actual = nick
				_modo = "existente"
				return
	# El visor antiguo guardaba la identidad en credentials.json y
	# user_profile.json, no en cuenta.json. Si la cuenta oficial no está (o está
	# corrupta), se recupera esa identidad para no pedir «crear cuenta» a alguien
	# que ya la tiene.
	if _detectar_identidad_legada():
		return
	_modo = "nuevo"


## Busca la identidad de versiones anteriores en el perfil local del visor.
## Devuelve true y deja `_modo = "existente"` si encuentra un nick.
func _detectar_identidad_legada() -> bool:
	var local := OS.get_environment("LOCALAPPDATA").replace("\\", "/")
	if local.is_empty():
		local = OS.get_environment("APPDATA").replace("\\", "/")
	var rutas_perfil := [
		"user://user_profile.json",
		local + "/WoldVirtualP2P3D/user/user_profile.json",
		local + "/WoldVirtualP2P3D/credentials.json",
	]
	var nick := ""
	for ruta in rutas_perfil:
		if not FileAccess.file_exists(ruta):
			continue
		var datos = JSON.parse_string(FileAccess.get_file_as_string(ruta))
		if typeof(datos) != TYPE_DICTIONARY:
			continue
		nick = str(datos.get("nombre", datos.get("usuario", datos.get("username", "")))).strip_edges()
		if not nick.is_empty():
			break
	if nick.is_empty():
		return false
	var hash := ""
	for ruta in [local + "/WoldVirtualP2P3D/user/cuenta.json", local + "/WoldVirtualP2P3D/cuenta.json"]:
		if not FileAccess.file_exists(ruta):
			continue
		var datos = JSON.parse_string(FileAccess.get_file_as_string(ruta))
		if typeof(datos) == TYPE_DICTIONARY:
			var h := str(datos.get("cuenta_hash", "")).strip_edges()
			if _hash_valido(h):
				hash = h
				break
	_cuenta = {"nick": nick, "cuenta_hash": hash, "origen": "identidad_legada"}
	_nick_actual = nick
	_modo = "existente"
	print("[Recepcion] identidad antigua recuperada: ", nick, " · hash=", hash.length())
	return true


func _hash_valido(hash: String) -> bool:
	return hash.length() == 64 and hash.is_valid_hex_number()


func _montar_lucia() -> void:
	_lucia = ESCENA_LUCIA.instantiate()
	_lucia.name = "LucIA"
	# El chat de la recepción ya se muestra en 2D; el holograma 3D duplicaría
	# el texto y taparía el formulario.
	_lucia.set("usar_holograma", false)
	add_child(_lucia)
	if _modo == "existente":
		_enfocar_chat_lucia()


func _enfocar_chat_lucia() -> void:
	await get_tree().create_timer(1.5).timeout
	# Con avatar caminable no se roba el foco: WASD debe mover al jugador.
	# El usuario puede hacer clic en el chat cuando quiera escribir.
	if _avatar_caminable:
		return
	if is_instance_valid(_lucia) and _lucia.has_method("enfocar_chat"):
		_lucia.call("enfocar_chat")
	# El GLB de LucIA llega sin material, sin idle y con la boca quieta. Estos
	# cuatro nodos le devuelven el aspecto y la vida que tenía en el taller:
	#   LuciaIdle       -> deja el clip idle en bucle
	#   LuciaBoca       -> mueve el morph de la boca cuando habla
	#   LuciaMovimiento -> gestos con los brazos y caminar
	#   LuciaTexturas   -> aplica la piel sobre la malla
	_idle = preload("res://gdscrip/LuciaIdle.gd").new()
	_idle.name = "LuciaIdle"
	_lucia.add_child(_idle)
	_boca = preload("res://gdscrip/LuciaBoca.gd").new()
	_boca.name = "LuciaBoca"
	_lucia.add_child(_boca)
	_movimiento = preload("res://gdscrip/LuciaMovimiento.gd").new()
	_movimiento.name = "LuciaMovimiento"
	_lucia.add_child(_movimiento)
	# El GLB riggeado ya trae sus materiales y texturas embebidos: aplicar la
	# textura de piel encima dejaba el traje blanco. No se toca.

	# El chat de LucIA se queda visible y compacto en la esquina inferior derecha:
	# así se le puede preguntar cualquier duda sin tapar el formulario de la
	# izquierda. El título grande se oculta porque ya está el de la recepción.
	var titulo := _lucia.get_node_or_null("UI/Raiz/Titulo")
	if titulo:
		(titulo as Control).visible = false
	var panel := _lucia.get_node_or_null("UI/Raiz/Panel") as Control
	if panel:
		panel.visible = true
		panel.anchor_left = 0.56
		panel.anchor_top = 0.60
		panel.anchor_right = 0.98
		panel.anchor_bottom = 0.94
		panel.offset_left = 0
		panel.offset_top = 0
		panel.offset_right = 0
		panel.offset_bottom = 0
		var salida := panel.get_node_or_null("VBox/Salida") as Control
		if salida:
			salida.visible = true
			salida.custom_minimum_size = Vector2(0, 150)
	var estado := _lucia.get_node_or_null("UI/Raiz/Estado") as Control
	if estado:
		estado.visible = true
		estado.anchor_left = 0.56
		estado.anchor_top = 0.515
		estado.anchor_right = 0.98
		estado.anchor_bottom = 0.555
		estado.offset_left = 0
		estado.offset_top = 0
		estado.offset_right = 0
		estado.offset_bottom = 0


## LucIA saluda al aparecer: un gesto con los brazos y la boca moviéndose.
## Los nodos son opcionales; si el modelo no trae esqueleto o morph, no falla.
func _saludar() -> void:
	await get_tree().create_timer(1.4).timeout
	if not is_inside_tree():
		return
	if is_instance_valid(_boca):
		_boca.call("hablar", 2.2)
	if is_instance_valid(_movimiento):
		_movimiento.call("gesticular")


func _montar_formulario() -> void:
	_capa = CanvasLayer.new()
	_capa.layer = 210
	add_child(_capa)

	var raiz := Control.new()
	raiz.set_anchors_preset(Control.PRESET_FULL_RECT)
	_capa.add_child(raiz)

	_titulo = _etiqueta("LucIA te recibe en Wold Virtual 3D", 26, Color(0.72, 0.94, 1.0, 1.0), 6)
	_titulo.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_titulo.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_titulo.offset_left = 40.0
	_titulo.offset_right = 640.0
	_titulo.offset_top = 18.0
	_titulo.offset_bottom = 56.0
	raiz.add_child(_titulo)

	_sub = _etiqueta(_texto_subtitulo(), 15, Color(0.62, 0.82, 1.0, 1.0), 4)
	_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_sub.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_sub.offset_left = 40.0
	_sub.offset_right = 760.0
	_sub.offset_top = 58.0
	_sub.offset_bottom = 104.0
	raiz.add_child(_sub)

	# La voz de LucIA: guía paso a paso según lo que vaya pasando.
	_guia = _etiqueta("", 14, Color(0.85, 0.95, 1.0, 1.0), 4)
	_guia.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_guia.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_guia.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_guia.offset_left = 40.0
	_guia.offset_right = 900.0
	_guia.offset_top = 106.0
	_guia.offset_bottom = 146.0
	raiz.add_child(_guia)

	# El formulario ocupa la zona del monitor (izquierda), así LucIA queda entera
	# a la vista. Se ancla en proporción para aguantar cambios de tamaño.
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.anchor_right = 0.31
	panel.anchor_bottom = 0.0
	panel.offset_left = 14.0
	panel.offset_top = 150.0
	panel.offset_right = -6.0
	panel.offset_bottom = 150.0
	raiz.add_child(panel)
	_ajustar_alto(panel)

	var estilo := StyleBoxFlat.new()
	estilo.bg_color = Color(0.03, 0.05, 0.10, 0.92)
	estilo.border_color = Color(0.35, 0.8, 1.0, 0.9)
	estilo.set_border_width_all(2)
	estilo.set_corner_radius_all(12)
	estilo.content_margin_left = 20.0
	estilo.content_margin_right = 20.0
	estilo.content_margin_top = 16.0
	estilo.content_margin_bottom = 16.0
	panel.add_theme_stylebox_override("panel", estilo)

	var caja := VBoxContainer.new()
	caja.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	caja.size_flags_vertical = Control.SIZE_EXPAND_FILL
	caja.add_theme_constant_override("separation", 8)
	panel.add_child(caja)

	if _modo == "existente":
		_montar_existente(caja)
	else:
