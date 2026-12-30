extends SceneTree

const Sonda = preload("res://gdscrip/Sonda.gd")
const DIR = "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/"

func _initialize() -> void:
	call_deferred("_probar")

func _probar() -> void:
	var base := Node3D.new()
	base.name = "WoldVirtual3DP2P"
	root.add_child(base)
	current_scene = base
	var sonda := Sonda.new()
	sonda.name = "Sonda"
	base.add_child(sonda)
	var host := OS.get_cmdline_user_args().has("--force-host")
	var resultado: Dictionary = await sonda.validar_conexion(10000)
	print("[WEBNODO-RELAY] host=", host, " resultado=", resultado)
	if not resultado.ok:
		quit(1)
		return
	if host:
		var archivo := FileAccess.open(DIR + "webnodo_ssh_host.ready", FileAccess.WRITE)
		archivo.store_string("ok")
		archivo.close()
		await create_timer(30).timeout
	quit(0)
