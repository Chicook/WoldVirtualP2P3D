extends Node3D

## Se emite cuando MI isla está generada y el avatar colocado en ella.
## El Boot la usa para cerrar la ventana de carga.
signal mi_isla_lista
## Se emite cuando el anfitrión cambia el avatar elegido porque ya estaba
## reservado por otro jugador.
signal avatar_asignado(anterior: String, nuevo: String, turno: int, reciclado: bool)
## Resultado de "Registra tu isla" para que la interfaz muestre éxito o error.
signal isla_registrada(exito: bool, mensaje: String)

const Pers = preload("res://gdscrip/Personalizacion.gd")
const Turnos = preload("res://gdscrip/Turnos.gd")
const Red = preload("res://gdscrip/Red.gd")
const Identidad = preload("res://gdscrip/Identidad.gd")
const ISLAND_TERRAIN: PackedScene = preload("res://gltfimport/terrenoblok/ISLA3DCHUNK.gltf")

## Registro exclusivo del anfitrión: UUID estable -> índice de isla.
const REGISTRO_ISLAS := "user://islas_registro.cfg"
## Isla Única LucIA (sede de LucIA y futura DAO): fija en el origen, fuera del
## reparto por índice, por lo que nunca se duplica ni se retira.

@export var chunk_size: float = 199.5

@onready var original_island = $ISLA3DCHUNK
@onready var original_ocean = $Oceano3D
@onready var userbase = $USERBASE
## Constructor opcional: si la escena no lo incluye, la isla no es editable.
@onready var _constructor = get_node_or_null("Constructor")

# La plantilla oculta no debe interceptar rayos: guardamos las capas de sus
# cuerpos para devolvérselas a cada isla duplicada.
var _capas_plantilla: Array = []

## Transporte de red único: WebSocket (TCP). Es el único canal que atraviesa los
## túneles efímeros (cloudflared / serveo / localhost.run) que levanta el Visor C#,
## y también funciona en LAN. ENet (UDP 8910) queda descartado porque ningún
## túnel HTTP transporta UDP, por lo que los clientes remotos nunca conectarían.
const PUERTO_WS := Red.PUERTO_WS
const PUERTO_BEACON := Red.PUERTO_BEACON
var ws_peer: WebSocketMultiplayerPeer = WebSocketMultiplayerPeer.new()
var next_island_index = 0
var active_islands = {} # Diccionario: player_id -> island_index
var owner_names = {} # Diccionario: player_id -> nick del dueño
var island_owners = {} # island_index -> [owner_id, nick, owner_uuid] (vive en TODOS los peers)
var spawned_indices := {} # indices ya instanciados en esta maquina (anti-duplicados)
var island_nodes := {} # island_index -> [nodo_isla, nodo_oceano] para poder retirarlas
var my_own_index := -1 # indice de MI isla (-1 = aun sin asignar)
var pending_claims := {} # peer_id -> indice reclamado al reconectar
var pending_uuids := {} # peer_id -> UUID estable reclamado al reconectar
var _mi_nick := ""
var _mi_uuid := ""
var _mi_isla_guardada := -1
var _mi_isla_anunciada := false
var _registro_islas_ruta := REGISTRO_ISLAS
var _uuid_por_isla := {} # island_index -> UUID estable (todos los peers)
var _islas_por_uuid := {} # UUID estable -> island_index (autoridad del anfitrion)
var _save_pos_timer := 0.0
var _last_saved_pos := Vector3.ZERO
var _last_target_host := "127.0.0.1"
var _last_target_port := PUERTO_WS
var _is_explicit_client := false
var _invitacion := ""   # credencial de sesión exigida por el proxy del anfitrión
var _beacon_udp: PacketPeerUDP = null
var _beacon_timer := 0.0

## --- Migración de anfitrión / roster ---
var _roster := {}              # id -> {order, url, ip, nick}
var _mi_id := 0
var _mi_url := ""
var _mi_ip := ""
var _next_order := 1
var _migrando := false
var _url_poll := 0.0
var _construccion_poll := 0.0
var _conectado_migracion := false
var _fallo_migracion := false

## --- Reserva de avatares por turnos ---
var _turnos := {}       # indice de avatar -> peer id que lo tiene reservado
var _reciclados := {}   # peer id -> indice de avatar reutilizado (turno 4)
var _sondas := {}       # peer id -> true si solo vino a consultar plazas
var _mi_turno := 0
var _mi_reciclado := false
var _avatar_confirmado := false
var _isla_pendiente := false

## Sustituye el avatar por defecto (userbaseh1) por el avatar elegido en el
## carrusel. Debe llamarse ANTES de add_child() para que "@onready userbase"
## recoja el nodo nuevo, y para que TeleportManager/PlayerSync lo encuentren.
func set_player_avatar(scene_path: String) -> void:
	if scene_path.is_empty() or not ResourceLoader.exists(scene_path):
		return
	var packed := load(scene_path) as PackedScene
	if packed == null:
		return
	var old := get_node_or_null("USERBASE")
	if old == null:
		return
	var nueva := packed.instantiate()
	if nueva == null:
		return
	nueva.name = "USERBASE"
	if old is Node3D:
		(nueva as Node3D).transform = (old as Node3D).transform
	var parent := old.get_parent()
	var idx := old.get_index()
	old.free()
	parent.add_child(nueva)
	parent.move_child(nueva, idx)
	Pers.aplicar(nueva, Pers.leer())
	userbase = nueva
	var tp = get_node_or_null("TeleportManager")
	if tp and "_userbase" in tp:
		tp._userbase = nueva
	var ps = get_node_or_null("PlayerSync")
	if ps and "_userbase" in ps:
		ps._userbase = nueva


## --- Reserva de avatares por turnos (solo el anfitrion decide) -------------

## Avatar elegido en el registro, o "" si el mundo corre sin avatar de catalogo.
func _avatar_local() -> String:
	if userbase != null and is_instance_valid(userbase):
		var ruta := str(userbase.scene_file_path)
		if Turnos.indice(ruta) >= 0:
			return ruta
	var cfg := ConfigFile.new()
	if cfg.load("user://registro.cfg") == OK:
		var guardada := str(cfg.get_value("jugador", "avatar_scene", ""))
		if Turnos.indice(guardada) >= 0:
			return guardada
	return ""


## El cliente anuncia su avatar al conectar; el anfitrion reserva la plaza.
@rpc("any_peer", "reliable")
func _declarar_avatar(ruta: String) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	if id == 0 or id == multiplayer.get_unique_id():
		return
	_asignar_avatar(id, ruta, true)
	# El invitado ya terminó el onboarding en la DAO anfitriona. Avisar para
	# incorporarlo a la sede única; el mundo conserva su isla personal alrededor.
	var dao := get_tree().get_first_node_in_group("isla_unica_lucia")
	if dao != null and dao.has_method("incorporar_vecino_remoto"):
		dao.call("incorporar_vecino_remoto", id, ruta)


## Respuesta del anfitrion: avatar definitivo (puede ser un sustituto).
@rpc("authority", "reliable")
func _avatar_asignado(ruta: String, turno: int, reciclado: bool) -> void:
	_aplicar_asignacion_local({
		"ruta": ruta,
		"indice": Turnos.indice(ruta),
		"turno": turno,
		"reciclado": reciclado,
	})


## Instantanea de plazas para el resto de peers (util tras migracion).
@rpc("authority", "reliable")
func _sync_turnos(datos: Dictionary) -> void:
	_turnos = datos.get("plazas", {})
	_reciclados = datos.get("reciclados", {})


func _asignar_avatar(id: int, ruta: String, avisar: bool) -> void:
	if not multiplayer.is_server():
		return
	_limpiar_turnos_obsoletos()
	var pedida := ruta
	if Turnos.indice(pedida) < 0:
		if pedida.is_empty():
			return
		var libre := Turnos.primera_libre(_turnos)
		pedida = Turnos.AVATARES[libre] if libre >= 0 else Turnos.AVATARES[0]
	var asig := Turnos.reservar(_turnos, id, pedida)
	if asig.is_empty():
		return
	if bool(asig["reciclado"]):
		_reciclados[id] = int(asig["indice"])
	else:
		_reciclados.erase(id)
	_broadcast_turnos()
	if avisar and id != multiplayer.get_unique_id():
		rpc_id(id, "_avatar_asignado", str(asig["ruta"]), int(asig["turno"]), bool(asig["reciclado"]))
	elif id == multiplayer.get_unique_id():
		_aplicar_asignacion_local(asig)


## Aplica en este peer el avatar y turno confirmados por el anfitrion.
## `avatar_scene` no se toca: el anfitrion puede asignar un sustituto temporal
## (plaza ya reservada por otro, migracion de anfitrion) y esa sustitucion no
## puede pisar el avatar que eligio el jugador, que es el que se usa al volver.
func _aplicar_asignacion_local(asig: Dictionary) -> void:
	var ruta := str(asig.get("ruta", ""))
	var idx := Turnos.indice(ruta)
	if idx < 0:
		return
	var anterior := _avatar_local()
	_mi_turno = int(asig.get("turno", 0))
	_mi_reciclado = bool(asig.get("reciclado", false))
	_avatar_confirmado = true
	if ruta == anterior:
		return
	# No reemplazar al avatar visible por una respuesta tardía del anfitrión
	# después de que el jugador ya haya entrado a su isla.
	if _mi_isla_anunciada:
		print("[ChunkManager] Reserva de avatar tardía; se conserva el avatar activo: ", anterior)
		return
	set_player_avatar(ruta)
	if userbase != null and userbase.has_method("snap_camera"):
		userbase.call("snap_camera")
	avatar_asignado.emit(Turnos.nombre_de(Turnos.indice(anterior)), Turnos.nombre_de(idx),
			_mi_turno, _mi_reciclado)


## IDs que ya no estan conectados (p. ej. tras migracion) dejan su plaza libre.
func _limpiar_turnos_obsoletos() -> void:
	var vivos := {}
	vivos[multiplayer.get_unique_id()] = true
	for p in multiplayer.get_peers():
		vivos[int(p)] = true
	Turnos.limpiar(_turnos, vivos)
	for pid in _reciclados.keys():
		if not vivos.has(int(pid)):
			_reciclados.erase(pid)
	var dao := get_tree().get_first_node_in_group("isla_unica_lucia")
	if dao != null and dao.has_method("sincronizar_vecinos_p2p"):
		dao.call("sincronizar_vecinos_p2p", vivos)


## No inicializar la caché RPC del mundo mientras el peer siga en la sonda.
func _difundir_mundo(method: String, args: Array, local: bool = false) -> void:
	for id in multiplayer.get_peers():
		if not _sondas.has(id):
			rpc_id.callv([id, method] + args)
	if local:
		callv(method, args)


func _broadcast_turnos() -> void:
	if not multiplayer.is_server() or multiplayer.get_peers().is_empty():
		return
	_difundir_mundo("_sync_turnos", [{"plazas": _turnos, "reciclados": _reciclados}])


func mi_turno() -> int:
	return _mi_turno


func mi_reciclado() -> bool:
	return _mi_reciclado


func avatar_confirmado() -> bool:
	return _avatar_confirmado


## Plazas ocupadas ahora mismo (indice de avatar -> id). Solo lectura.
func turnos_snapshot() -> Dictionary:
	return _turnos.duplicate()


## Un peer acaba de consultar plazas sin entrar al mundo: no debe registrarse
## ni quedar en el roster. Lo llama la Sonda del anfitrion.
func marcar_sonda(id: int) -> void:
	if not multiplayer.is_server():
		return
	if active_islands.has(id) or pending_claims.has(id):
		return
	_sondas[id] = true
	pending_claims.erase(id)
	if _roster.has(id):
		_roster.erase(id)
		_broadcast_roster()


## Si el anfitrion aun no ha confirmado el avatar, retiene el cierre de la
## pantalla de carga (maximo 2 s) para no entrar con un avatar y cambiarlo luego.
func _esperar_avatar() -> void:
	for _i in 20:
		await get_tree().create_timer(0.1).timeout
		if _avatar_confirmado:
			break
	if not _isla_pendiente:
		return
	_isla_pendiente = false
	if not _avatar_confirmado:
		_mi_turno = Turnos.turno_de(Turnos.indice(_avatar_local()))
		_avatar_confirmado = true
	mi_isla_lista.emit()


func _ready():
	# Garantizar entorno con cielo y nubes si la escena se ejecuta de forma aislada
