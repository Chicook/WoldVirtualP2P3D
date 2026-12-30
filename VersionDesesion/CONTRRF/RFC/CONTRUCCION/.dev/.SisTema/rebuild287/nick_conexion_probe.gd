extends SceneTree
const Red = preload("res://gdscrip/Red.gd")
const Sonda = preload("res://gdscrip/Sonda.gd")
const DIR = "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/"
func _initialize() -> void:
	call_deferred("_probar")
func marca(nombre: String) -> void:
	var f := FileAccess.open(DIR + nombre, FileAccess.WRITE)
	f.store_string("ok")
func check(ok: bool, detalle: String) -> bool:
	print("[NICK-CONEXION] ", detalle, "=", ok)
	if not ok:
		quit(1)
	return ok
func foto(nombre: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(DIR + nombre)
func _probar() -> void:
	if OS.get_cmdline_user_args().has("--force-host"):
		var base := Node3D.new()
		base.name = "WoldVirtual3DP2P"
		root.add_child(base)
		current_scene = base
		var sonda := Sonda.new()
		sonda.name = "Sonda"
		base.add_child(sonda)
		var resultado: Dictionary = await sonda.validar_conexion()
		if not check(bool(resultado.ok) and base.multiplayer.is_server(), "host_real"):
			return
		marca("nick_conexion_host.ready")
		while not FileAccess.file_exists(DIR + "nick_conexion_client.done"):
			await create_timer(0.1).timeout
		quit(0)
		return
	var alta = load("res://lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.tscn").instantiate()
	alta.autoprueba = false
	root.add_child(alta)
	current_scene = alta
	var limite := Time.get_ticks_msec() + 120000
	var panel: Node = null
	while panel == null and Time.get_ticks_msec() < limite:
		panel = alta.get_node_or_null("HUDOnboarding/SolicitudNick")
		await process_frame
	if not check(panel != null, "formulario_real"):
		return
	var columna = panel.get_child(0)
	var entrada = columna.get_child(1)
	var boton = columna.get_child(2)
	var estado = columna.get_child(3)
	if not check(boton.disabled and boton.text == "Validar nick y conexión", "vacio_etiqueta"):
		return
	entrada.text = "   "
	entrada.text_changed.emit(entrada.text)
	if not check(boton.disabled, "espacios_rechazados"):
		return
	entrada.text = "PruebaNickConexion"
	entrada.text_changed.emit(entrada.text)
	var objetivo := Red.resolver_objetivo()
	if not check(not boton.disabled and objetivo.host == "127.0.0.1" and objetivo.port == 18919 and objetivo.is_client and not objetivo.force_host, "destino_cliente"):
		return
	await foto("nick_conexion_antes.png")
	boton.pressed.emit()
	if not check(not entrada.editable and boton.disabled and alta.get("_nick") == "", "bloqueo_pendiente"):
		return
	limite = Time.get_ticks_msec() + 15000
	while is_instance_valid(panel) and not entrada.editable and Time.get_ticks_msec() < limite:
		await process_frame
	if not check(is_instance_valid(panel) and entrada.editable and not boton.disabled and alta.get("_nick") == "" and estado.text.contains("Reintenta") and not Red.sesion_validada() and root.multiplayer.multiplayer_peer == null, "error_sin_aceptar_reintento"):
		return
	await foto("nick_conexion_error.png")
	marca("nick_conexion_error.ready")
	limite = Time.get_ticks_msec() + 15000
	while not FileAccess.file_exists(DIR + "nick_conexion_host.ready") and Time.get_ticks_msec() < limite:
		await create_timer(0.1).timeout
	if not check(FileAccess.file_exists(DIR + "nick_conexion_host.ready") and Red.resolver_objetivo() == objetivo, "mismo_destino"):
		return
	boton.pressed.emit()
	if not check(not entrada.editable and boton.disabled, "reintento_bloqueado"):
		return
	limite = Time.get_ticks_msec() + 15000
	while is_instance_valid(panel) and Time.get_ticks_msec() < limite:
		await process_frame
	var peer = root.multiplayer.multiplayer_peer
	if not check(not is_instance_valid(panel) and alta.get("_nick") == "PruebaNickConexion" and Red.sesion_validada() and peer is WebSocketMultiplayerPeer and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED and not root.multiplayer.is_server() and Red.resolver_objetivo() == objetivo, "nick_aceptado_rpc_peer_global_cliente"):
		return
	marca("nick_conexion_client.done")
	quit(0)
