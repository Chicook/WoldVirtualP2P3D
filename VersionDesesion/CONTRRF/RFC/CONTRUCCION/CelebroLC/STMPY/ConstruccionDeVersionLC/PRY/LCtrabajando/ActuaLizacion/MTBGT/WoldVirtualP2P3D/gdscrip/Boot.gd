extends Node3D
## ES: Arranque del metaverso (demo local, discusión #86):
##     0. RECEPCIÓN EN LA DAO: LucIA recibe en su despacho. Allí se crea la cuenta
##        (un bloque = un hash) o se saluda al que ya la tiene en este PC. No hay
##        contraseña, ni semilla, ni validación de túnel.
##     1. ALTA EN LA DAO: el ciudadano recorre el despacho de LucIA, la plaza
##        de registro, el carrusel, el espejo del avatar y el portal.   [solo alta]
##     2. Ventana de carga hasta que aparece MI isla, ya registrada por el portal.
##     3. Se cierra la carga y queda el mundo jugable en su isla.
##     Si ya hay cuenta (user://cuenta.json) y avatar (user://registro.cfg),
##     se entra directamente a la isla sin pasar por recepción ni alta.
##
## EN: Metaverse bootstrapper (local demo, discussion #86):
##     0. DAO RECEPTION: LucIA greets the user in her office. The account is created
##        there (one block = one hash) or returning users on this PC are welcomed.
##        No password, seed phrase, or tunnel validation is required.
##     1. DAO ONBOARDING: the citizen walks through LucIA's office, the registration
##        plaza, avatar carousel, mirror editor, and portal.         [first-time only]
##     2. Loading overlay until MY island (registered by the portal) is ready.
##     3. Loading closes and the playable world opens on the user's island.
##     If an account (user://cuenta.json) and avatar (user://registro.cfg) already
##     exist, the user enters their island directly, skipping reception/onboarding.

const ONBOARDING_PATH: String = "res://lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.tscn"
const CARRUSEL_PATH: String = "res://avatares/CarruselAvatares.tscn"
const EDITOR_ASPECTO_PATH: String = "res://avatares/EditorAspecto.tscn"
const REGISTRO_PATH: String = "res://ESCENAS/sceneOPTM/constructor/UA/UserAnimados/Import_UserAnimados/ctr_tscn_userBS/scenesconstr/registro.tscn"
const PORTAL_PATH: String = "res://ESCENAS/sceneOPTM/constructor/UA/UserAnimados/Import_UserAnimados/ctr_tscn_userBS/scenesconstr/entornodeprueba.tscn"
const MUNDO_PATH: String = "res://ESCENAS/sceneOPTM/constructor/chunk3DBLOCK/ISLA3Dblock.tscn"
const Sonda = preload("res://gdscrip/Sonda.gd")
const Turnos = preload("res://gdscrip/Turnos.gd")
const Firma = preload("res://gdscrip/AvatarFirma.gd")
const Pers = preload("res://gdscrip/Personalizacion.gd")
const Catalogo = preload("res://avatares/CatalogoAvatares.gd")

const URL_AVATAR := "http://127.0.0.1:8545/avatar-original"

var _escenas_cache: Dictionary = {}

var _carrusel: Node3D
var _editor_aspecto: Node3D
var _registro: Control
var _zona_portal: Node3D
var _mundo: Node3D
var _onboarding: Node3D
var _carga: CanvasLayer
var _carga_label: Label
var _carga_texto := "Conectando a la red P2P"
var _avatar_scene := ""
var _nick := ""
var _cargando := false
var _espera_isla: Timer
var _sonda
var _invitar_lucia := false
var _iniciar_en_dao := false


func _ready() -> void:
	print("================================================================")
	print("[Boot.gd] Arranque WoldVirtualP2P3D iniciado (Godot 4.7.2)")
	print("[Boot.gd] Argumentos motor (get_cmdline_args): ", OS.get_cmdline_args())
	print("[Boot.gd] Argumentos usuario (get_cmdline_user_args): ", OS.get_cmdline_user_args())

	# IMPORTANTE: Boot.gd NO decide el rol de red. El único responsable de resolver
	# y aplicar la topología (Servidor/Cliente + IP/puerto objetivo) es ChunkManager.gd,
	# que lee los mismos argumentos. Aquí solo se registra lo recibido para depurar.
	var _args_net: Array = OS.get_cmdline_args()
	_args_net.append_array(OS.get_cmdline_user_args())
	print("[Boot.gd] Argumentos totales vistos por el motor: ", _args_net)
	print("[Boot.gd] El rol de red (Servidor/Cliente) y la IP objetivo los resuelve ChunkManager.gd.")
	print("================================================================")

	var onboarding_dao_completado := "user://onboarding_dao_completado.flag"
	_iniciar_en_dao = _dao_lobby_solicitado()
	var modo_preview_dao := _dao_preview_solicitado()
	if _iniciar_en_dao:
		_desactivar_carrusel_automatico_dao()
	# ── RESET DE SESIÓN (flag escrito por el visor C# al arrancar) ──────────────
	# Si el visor detectó un reset limpio, borramos el registro para que
	# Godot arranque siempre como primera vez (carrusel + registro de nick).
	var reset_flag_path := OS.get_user_data_dir().path_join("reset_flag.txt")
	if FileAccess.file_exists(reset_flag_path) and not modo_preview_dao:
		if not FileAccess.file_exists(onboarding_dao_completado) \
				and FileAccess.file_exists("user://registro.cfg"):
			DirAccess.remove_absolute(
				OS.get_user_data_dir().path_join("registro.cfg"))
		DirAccess.remove_absolute(reset_flag_path)

	# «Oficina de Lucía 3D» desde el visor: el botón pide reabrir el alta para
	# actualizar cuenta/avatar. La marca abre la recepción de la DAO de forma
	# determinista, sin pasar por la antigua ventana de recepción.
	var marca_cuenta := OS.get_user_data_dir().path_join("abrir_recepcion.flag")
	var recepcion_solicitada := FileAccess.file_exists(marca_cuenta)
	if recepcion_solicitada:
		DirAccess.remove_absolute(marca_cuenta)
		print("[Boot] Oficina de Lucía solicitada desde el visor: alta en la DAO")

	# La sonda existe en todos los peers: el anfitrion responde consultas de
	# plazas y el invitado pregunta antes del carrusel.
	_sonda = Sonda.new()
	_sonda.name = "Sonda"
	add_child(_sonda)
	# H1b: abrir el WebSocket del mundo (8911) al arrancar el visor, antes de cruzar a la isla.
	_iniciar_red_mundo_temprana()

	# Vista previa técnica del visor: usa un avatar de catálogo para mostrar la
	# DAO aunque este perfil de prueba no tenga cuenta local. No guarda ni altera
	# la cuenta/registro del usuario.
	if modo_preview_dao and not recepcion_solicitada:
		_cargar_nick_guardado()
		if _nick.is_empty():
			_nick = "Vecino DAO"
		var cfg := ConfigFile.new()
		if cfg.load("user://registro.cfg") == OK:
			var av: String = str(cfg.get_value("jugador", "avatar_scene", "")).strip_edges()
			if not av.is_empty():
				_avatar_scene = av
		if _avatar_scene.is_empty():
			_avatar_scene = "res://avatares/AVMJ1.tscn"
		print("[Boot] Vista previa del visor: recepción de LucIA en la DAO con avatar (", _avatar_scene, ") nick=", _nick)
		_iniciar_en_dao = true
		_mostrar_onboarding()
		return

	# El botón «Oficina de Lucía 3D» reabre el alta nueva dentro de la DAO.
	# Ignora la marca de alta completada para que el ciudadano pueda volver a
	# pasar por el carrusel y actualizar su avatar o su cuenta.
	if recepcion_solicitada:
		if FileAccess.file_exists(onboarding_dao_completado):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(onboarding_dao_completado))
		_iniciar_en_dao = true
		_cargar_nick_guardado()
		_mostrar_onboarding()
		return

	# El onboarding de la DAO ya guardó nick y avatar antes de cargar este mundo.
	# Consumir la marca evita volver a pedir recepción y continúa con el reparto
	# normal del ChunkManager.
	if FileAccess.file_exists(onboarding_dao_completado):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(onboarding_dao_completado))
		_iniciar_en_dao = false
		print("[Boot] Onboarding DAO completado; cargando directamente la isla personal")
		_continuar_registrado()
		return

	# LucIA recibe SIEMPRE primero (anfitriona), pero la recepción vive en su
	# despacho de la DAO: saludar o crear la cuenta es el arranque del alta.
	#
	# Excepción de autoprueba: el visor ejecuta el motor sin nadie delante y
	# necesita que la isla y el 8911 arranquen. Solo `--startup-selftest` pasa
	# `--sin-recepcion`; una sesión normal nunca lo lleva.
	if _sin_recepcion():
		print("[Boot] --sin-recepcion: entrada directa con el perfil guardado")
		_continuar_registrado()
		return

	print("[Boot] Recepción de LucIA en la DAO: alta en su despacho")
	_cargar_nick_guardado()
	_mostrar_onboarding()


## H1b: Abre la red del mundo (8911) desde el arranque en la DAO para que otros visores
## puedan conectarse al WebSocket del motor incluso antes de salir de la sede de LucIA.
func _iniciar_red_mundo_temprana() -> void:
	if _sonda == null or not is_instance_valid(_sonda):
		return
	var red := preload("res://gdscrip/Red.gd")
	if red.sesion_validada():
		return
	var objetivo: Dictionary = red.resolver_objetivo()
	if bool(objetivo.get("is_client", false)):
		call_deferred("_intentar_conectar_cliente_temprano")
	else:
		objetivo["force_host"] = true
		objetivo["port"] = red.puerto_ws_local()
		var res_host: Dictionary = await _sonda.iniciar_transporte_temprano(objetivo)
		if bool(res_host.get("ok", false)):
			print("[Boot.gd] Red del mundo abierta al arrancar en puerto ", objetivo["port"])


func _intentar_conectar_cliente_temprano() -> void:
	if _sonda == null or not is_instance_valid(_sonda):
		return
	var red := preload("res://gdscrip/Red.gd")
	for intento in 4:
		if not is_inside_tree() or red.sesion_validada():
			return
		while is_inside_tree() and bool(_sonda.get("_abierta")):
			await get_tree().create_timer(0.2).timeout
		if not is_inside_tree() or red.sesion_validada():
			return
		var res: Dictionary = await _sonda.validar_conexion(6000)
		if bool(res.get("ok", false)):
			print("[Boot.gd] Red del mundo conectada tempranamente como cliente en la DAO.")
			return
		await get_tree().create_timer(3.0).timeout


## ¿Arranca para la autoprueba del visor (sin recepción)?
func _sin_recepcion() -> bool:
	var args: Array = OS.get_cmdline_args()
	args.append_array(OS.get_cmdline_user_args())
	return args.has("--sin-recepcion")


func _dao_lobby_solicitado() -> bool:
	var args: Array = OS.get_cmdline_args()
	args.append_array(OS.get_cmdline_user_args())
	return args.has("--dao-lobby")


func _dao_preview_solicitado() -> bool:
	var args: Array = OS.get_cmdline_args()
	args.append_array(OS.get_cmdline_user_args())
	return args.has("--dao-preview")


## El carrusel de registro sigue disponible en la consola del atrio, pero no se
## abre al pasar por allí durante una sesión de un ciudadano ya registrado.
func _desactivar_carrusel_automatico_dao() -> void:
	var sede := get_tree().root.find_child("IslaUnicaLucIA", true, false)
	if sede == null:
		return
	var carrusel := sede.find_child("CarruselDAO", true, false)
	if carrusel != null and carrusel.has_method("set_auto_abrir"):
		carrusel.call("set_auto_abrir", false)


## El registro del jugador (user://avatar_hash.json) guarda la escena que eligió
## al registrarse. Si `avatar_scene` quedó con un sustituto de turno, se vuelve a
## esa elección una sola vez por perfil (`avatar_reparado`), para no pisar un
## cambio de avatar posterior.
func _reparar_avatar(cfg: ConfigFile, guardado: String, nick: String) -> String:
	if bool(cfg.get_value("jugador", "avatar_reparado", false)):
		return guardado
	if not FileAccess.file_exists("user://avatar_hash.json"):
		return guardado
	var datos = JSON.parse_string(FileAccess.get_file_as_string("user://avatar_hash.json"))
	if typeof(datos) != TYPE_DICTIONARY:
		return guardado
	var registro: Dictionary = datos
	if str(registro.get("estado", "")) != "REGISTRADO":
		return guardado
	if str(registro.get("usuario", "")) != nick:
		return guardado
	var elegido := str(registro.get("avatar_scene", ""))
	if Turnos.indice(elegido) < 0:
		# Perfil de una versión anterior: se traduce al avatar nuevo equivalente.
		var id_migrado := Catalogo.id_de_ruta(elegido)
		if not id_migrado.is_empty():
			elegido = Catalogo.escena_de(id_migrado)
	if Turnos.indice(elegido) < 0:
		return guardado
	if elegido != guardado:
		print("[Boot] avatar reparado desde el registro: ", elegido.get_file())
		guardado = elegido
		cfg.set_value("jugador", "avatar_scene", elegido)
	cfg.set_value("jugador", "avatar_reparado", true)
	cfg.save("user://registro.cfg")
	return guardado



func _process(delta: float) -> void:
	if not _cargando or _carga_label == null:
		return
	var puntos := int(Time.get_ticks_msec() / 400) % 4
	_carga_label.text = _carga_texto + ".".repeat(puntos)


## El alta completa se vive dentro de la DAO (despacho, plaza, carrusel, espejo
## y portal). Antes de montar el mundo se libera la DAO del alta: la del mundo
## es la única copia viva de la isla.
func _precargar_en_segundo_plano(ruta: String) -> void:
	if ruta.is_empty() or _escenas_cache.has(ruta):
		return
	var estado: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(ruta)
	if estado == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		ResourceLoader.load_threaded_request(ruta, "PackedScene")


func _cargar_escena(ruta: String) -> PackedScene:
	if ruta.is_empty():
		return null
	if _escenas_cache.has(ruta):
		return _escenas_cache[ruta] as PackedScene
	var estado: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(ruta)
	var escena: PackedScene = null
	if estado == ResourceLoader.THREAD_LOAD_LOADED:
		escena = ResourceLoader.load_threaded_get(ruta) as PackedScene
	else:
		escena = ResourceLoader.load(ruta, "PackedScene") as PackedScene
	if escena != null:
		_escenas_cache[ruta] = escena
	return escena


func _mostrar_onboarding() -> void:
	if _nick.strip_edges().is_empty():
		_nick = "Invitado"
