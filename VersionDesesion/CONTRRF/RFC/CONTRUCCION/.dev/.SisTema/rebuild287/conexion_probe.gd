extends SceneTree

const Red = preload("res://gdscrip/Red.gd")
const Sonda = preload("res://gdscrip/Sonda.gd")
const DIR = "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/"

func _initialize() -> void:
	call_deferred("_probar")

func _marca(nombre: String) -> void:
	var archivo := FileAccess.open(DIR + nombre, FileAccess.WRITE)
	archivo.store_string("ok")

func _esperar(nombre: String, segundos: float) -> bool:
	var limite := Time.get_ticks_msec() + int(segundos * 1000)
	while not FileAccess.file_exists(DIR + nombre) and Time.get_ticks_msec() < limite:
		await create_timer(0.1).timeout
	return FileAccess.file_exists(DIR + nombre)

func _probar() -> void:
	var base := Node3D.new()
	base.name = "WoldVirtual3DP2P"
	root.add_child(base)
	current_scene = base
	var sonda := Sonda.new()
	sonda.name = "Sonda"
	base.add_child(sonda)
	var args := OS.get_cmdline_user_args()
	var fallo := args.has("--fallo-prueba")
	var host := args.has("--force-host")
	var resultado: Dictionary = await sonda.validar_conexion(1500)
	print("[CONEXION] host=", host, " resultado=", resultado, " validada=", Red.sesion_validada())
	if fallo:
		quit(0 if not resultado.ok and not Red.sesion_validada() and base.multiplayer.multiplayer_peer == null else 1)
		return
	if not resultado.ok:
		quit(1)
		return
	var peer := base.multiplayer.multiplayer_peer
	var id := base.multiplayer.get_unique_id()
	if host:
		_marca("conexion_host.ready")
		if not await _esperar("conexion_cliente.validado", 25):
			quit(1)
			return
		await create_timer(2).timeout
	else:
		if not resultado.ocupados.is_empty():
			quit(1)
			return
		_marca("conexion_cliente.validado")
		var listo: Dictionary = await sonda.esperar_mundo(30)
		if not listo.ok:
			print("[CONEXION] espera fallida=", listo)
			quit(1)
			return
	sonda.liberar_eco()
	var mundo = load("res://ESCENAS/sceneOPTM/constructor/chunk3DBLOCK/ISLA3Dblock.tscn").instantiate()
	mundo.name = "ISLA3Dblock"
	base.add_child(mundo)
	var limite := Time.get_ticks_msec() + 25000
	while Time.get_ticks_msec() < limite and mundo.island_nodes.size() < 2:
		await create_timer(0.1).timeout
	var correcto: bool = base.multiplayer.multiplayer_peer == peer and base.multiplayer.get_unique_id() == id and mundo.island_nodes.size() == 2
	print("[CONEXION-MUNDO] mismo_peer=", base.multiplayer.multiplayer_peer == peer, " mismo_id=", base.multiplayer.get_unique_id() == id, " islas=", mundo.active_islands, " nombres=", mundo.owner_names, " resultado=", correcto)
	if not host:
		_marca("conexion_cliente.fin")
		await create_timer(1).timeout
	else:
		await _esperar("conexion_cliente.fin", 8)
	quit(0 if correcto else 1)
