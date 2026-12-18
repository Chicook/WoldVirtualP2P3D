extends Node
## Arnés temporal de verificación R4 (se elimina tras medir): comprueba que
## `configurar_asamblea()` resuelve CarruselDAO / PortalDAO / ZonaPersonalizacion
## declarados en InteriorDAO.tscn, con el bucle normal (autoloads cargados).

func _ready() -> void:
	var escena := load("res://lucia3D/IslaUnicaLucIA/INTERIOR/InteriorDAO.tscn")
	if escena == null:
		print("[R4] FALLO: no carga InteriorDAO.tscn")
		get_tree().quit(1)
		return
	var dao = escena.instantiate()
	add_child(dao)
	await get_tree().process_frame
	var c = dao.carrusel()
	var p = dao.portal()
	var z = dao.zona_personalizacion()
	print("[R4] CarruselDAO=", c != null, " PortalDAO=", p != null, " ZonaPersonalizacion=", z != null)
	print("[R4] nombres=", (c.name if c != null else "-"), " / ",
			(p.name if p != null else "-"), " / ", (z.name if z != null else "-"))
	get_tree().quit(0)
