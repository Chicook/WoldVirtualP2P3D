extends Node3D
## SLAV - Selector de Avatares (carrusel 3D giratorio)
##
## Los avatares se agrupan en turnos de `per_turn` (8). El orden de los arrays
## es el orden real del carrusel y debe alternar chico/chica de forma estricta:
## AVH1, AVMJ1, AVH2, AVMJ2... Al pasar del ultimo avatar de un turno se monta
## el siguiente turno; al confirmar se emite la escena jugable elegida.
##
## Interaccion:
## - clic sobre un avatar: lo enfoca (lo trae al frente);
## - arrastrar a izquierda/derecha: gira el anillo de forma circular;
## - rueda del raton y flechas: mismo giro; ENTER confirma.
## El nick es obligatorio y el avatar elegido se guarda como "avatar original"
## del jugador antes de pasar al registro. El anfitrion sigue siendo quien
## reserva la plaza definitiva (cada avatar es unico en el metaverso).

signal avatar_confirmed(scene_path: String)

const Pers = preload("res://gdscrip/Personalizacion.gd")
const Anim := preload("res://gdscrip/AnimacionesCompartidas.gd")

const VERDE := Color(0.45, 0.95, 0.55, 1.0)
const AMBAR := Color(1.0, 0.82, 0.38, 1.0)
const ROJO := Color(1.0, 0.42, 0.38, 1.0)
const PASO_ARRASTRE := 70.0
const NICK_MINIMO := 3

@export var avatar_paths: Array[String] = []
@export var playable_scenes: Array[String] = []
@export var avatar_names: Array[String] = []
## Escala visual base por avatar (1.0 salvo modelos que vienen mas altos).
@export var avatar_scales: Array[float] = []
@export var per_turn := 8
@export var idle_animation := "paradoMJ1_1"
@export var radius := 1.95
@export var y_offset := 0.0
@export var face_offset_deg := 0.0
@export var rotate_speed := 6.0
@export var selected_scale := 1.14
@export var idle_scale := 0.86

var _pivot: Node3D
var _avatars: Array[Node3D] = []
var _index := 0
var _turn := -1
var _target_rot := 0.0
## Indices de avatar ya reservados por otros jugadores. Si los 24 estan
## ocupados se permite elegir igualmente (turno 4: avatar reutilizado).
var ocupados := {}
var _reciclando := false
var _indice_inicial := -1

var _pers: Dictionary = {}
var _variantes: Array[Dictionary] = []
var _indice_con_forma := -1
var _boton_pulsado := false
var _arrastrando := false
var _inicio_raton := Vector2.ZERO
var _arrastre_acum := 0.0

var _nick_edit: LineEdit
var _status: Label
var _boton_confirm: Button
var _hint: Label
var _sliders_shape := {}
var _valores_shape := {}

@onready var _name_label: Label = %NameLabel
@onready var _counter: Label = %Counter
@onready var _camara: Camera3D = $Camera3D


func _ready() -> void:
	_pivot = Node3D.new()
	_pivot.name = "Pivot"
	add_child(_pivot)
	_pers = Pers.leer()
	_cargar_variantes()
	_construir_ui()
	_ir_a(maxi(_indice_inicial, 0), true)


## Marca las plazas ya reservadas por otros jugadores. Llamar antes o despues
## de anadir el nodo al arbol; si aun no se ha montado el carrusel se aplica al
## arrancar.
func set_ocupados(plazas: Array) -> void:
	ocupados.clear()
	for p in plazas:
		var idx := int(p)
		if idx >= 0 and idx < avatar_paths.size():
			ocupados[idx] = true
	_reciclando = not _hay_libres()
	if _pivot != null:
		_ir_a(_index, true)
		_refrescar_ocupados()
	else:
		_indice_inicial = _primer_hueco()
		_index = _indice_inicial


## Coloca el foco en el primer avatar libre (turno 1 con huecos). Si los 24
## estan ocupados se queda en el primero en modo reciclaje.
func abrir_en_primer_hueco() -> void:
	var idx := _primer_hueco()
	if _pivot != null:
		_ir_a(idx, true)
	else:
		_indice_inicial = idx
		_index = idx


func _hay_libres() -> bool:
	return _total_plazas() > 0 and ocupados.size() < _total_plazas()


func _primer_hueco() -> int:
	for i in _total_plazas():
		if not ocupados.has(i):
			return i
	return 0


## Plazas totales: las 24 del catálogo más las variantes del avatar propio.
func _total_plazas() -> int:
	return avatar_paths.size() + _variantes.size()


func _es_variante(indice: int) -> bool:
	return indice >= avatar_paths.size() and indice < _total_plazas()


## Ruta de la escena que hay que instanciar para esa plaza.
func _ruta_de_plaza(indice: int) -> String:
	if indice < 0:
		return ""
	if indice < avatar_paths.size():
		return avatar_paths[indice]
	var j := indice - avatar_paths.size()
	if j >= 0 and j < _variantes.size():
		return str(_variantes[j]["base"])
	return ""


## Aspecto propio de la plaza: el de la variante o el de fábrica.
func _pers_de_plaza(indice: int) -> Dictionary:
	if _es_variante(indice):
		return _variantes[indice - avatar_paths.size()]["pers"]
	return Pers.POR_DEFECTO


## Variantes del avatar propio (AvatarFirma) como plazas extra del carrusel.
## Se leen de user://, donde las deja el registro al validar el avatar.
func _cargar_variantes() -> void:
	# En el carrusel solo se elige avatar y nick; la personalización del avatar
	# es el paso siguiente (registro). Las variantes del avatar propio siguen
	# generándose en user://avatares_variantes.json para el futuro generador,
	# pero no se ofrecen aquí: eran los avatares "raros" al final del catálogo.
	_variantes.clear()


## Convierte el aspecto guardado (tintes HTML + campos) a diccionario completo.
func _pers_desde_json(datos) -> Dictionary:
	if typeof(datos) != TYPE_DICTIONARY:
		return {}
	var d: Dictionary = Pers.POR_DEFECTO.duplicate()
	for clave in Pers.ORDEN:
		if datos.has(clave):
			d[clave] = Color.html(str(datos[clave]))
	for clave in Pers.CAMPOS:
		if datos.has(clave):
			d[clave] = float(datos[clave])
	return d


func _process(delta: float) -> void:
	if _pivot == null:
		return
	_pivot.rotation.y = lerp_angle(_pivot.rotation.y, _target_rot,
		clampf(delta * rotate_speed, 0.0, 1.0))


# ---------------------------------------------------------------------------
# Entrada: teclado, clic para enfocar y arrastre circular
# ---------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_right"):
		_move(1)
		return
	if event.is_action_pressed("ui_left"):
		_move(-1)
		return
	if event.is_action_pressed("ui_accept"):
		_confirm()
		return
	if event is InputEventMouseButton:
		_evento_raton(event as InputEventMouseButton)
	elif event is InputEventMouseMotion and _boton_pulsado:
		_evento_arrastre(event as InputEventMouseMotion)


func _evento_raton(mb: InputEventMouseButton) -> void:
	match mb.button_index:
		MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_boton_pulsado = true
				_arrastrando = false
				_inicio_raton = mb.position
				_arrastre_acum = 0.0
			else:
				_boton_pulsado = false
				var soltar_sin_arrastrar := not _arrastrando
				_arrastrando = false
				_arrastre_acum = 0.0
				if soltar_sin_arrastrar:
					var idx := _indice_bajo_punto(mb.position)
					if idx >= 0:
						_ir_a(idx, false)
		MOUSE_BUTTON_WHEEL_UP:
			if mb.pressed:
				_move(1)
		MOUSE_BUTTON_WHEEL_DOWN:
			if mb.pressed:
				_move(-1)


## Cada `PASO_ARRASTRE` px de arrastre horizontal equivale a un avatar. Se
## acumula el sobrante para que el giro sea continuo y no se pierda el gesto.
func _evento_arrastre(ev: InputEventMouseMotion) -> void:
	if not _arrastrando and ev.position.distance_to(_inicio_raton) < 6.0:
		return
	_arrastre_acum += -ev.relative.x
	var paso := int(_arrastre_acum / PASO_ARRASTRE)
	if paso == 0:
		return
	_arrastrando = true
	var dir := 1 if paso > 0 else -1
	for _i in absi(paso):
		_move(dir)
	_arrastre_acum -= float(paso) * PASO_ARRASTRE


## Indice (global) del avatar cuyo cuerpo cae bajo el punto de pantalla. Se
## mide la altura proyectada del avatar para que el area de clic crezca con la
## distancia del modelo, igual que el propio cuerpo en pantalla.
func _indice_bajo_punto(punto: Vector2) -> int:
	if _camara == null or _avatars.is_empty():
		return -1
	var mejor := -1
	var mejor_dist := INF
	var inicio := maxi(_turn, 0) * per_turn
	for i in _avatars.size():
		var avatar := _avatars[i]
		if avatar == null or not is_instance_valid(avatar):
			continue
		var base := avatar.global_position
		var alto := maxf(Pers.altura_total(avatar) * avatar.scale.y, 0.5)
		var cima := base + Vector3.UP * alto
		if _camara.is_position_behind(base) and _camara.is_position_behind(cima):
			continue
		var p_base := _camara.unproject_position(base)
		var p_cima := _camara.unproject_position(cima)
		var radio := maxf(p_base.distance_to(p_cima) * 0.55, 28.0)
		var centro := (p_base + p_cima) * 0.5
		var dist := punto.distance_to(centro)
		if dist <= radio and dist < mejor_dist:
			mejor_dist = dist
			mejor = inicio + i
	return mejor


# ---------------------------------------------------------------------------
# Navegacion por turnos
# ---------------------------------------------------------------------------

func _move(dir: int) -> void:
	if avatar_paths.is_empty():
		return
	var total := avatar_paths.size()
	if _hay_libres():
		# Salta las plazas reservadas; da una vuelta completa como maximo.
		var i := _index
		for _paso in total:
			i = wrapi(i + dir, 0, total)
			if not ocupados.has(i):
				_ir_a(i, false)
				return
	_ir_a(_index + dir, false)


func _ir_a(indice: int, instant: bool) -> void:
	if _total_plazas() == 0:
		_index = 0
		_refrescar_textos()
		return
	_index = wrapi(indice, 0, _total_plazas())
	if _es_variante(_index):
		# Al enfocar una variante, su aspecto pasa a ser el del panel editable.
		_pers = _pers_de_plaza(_index).duplicate(true)
	var turno := _index / per_turn
