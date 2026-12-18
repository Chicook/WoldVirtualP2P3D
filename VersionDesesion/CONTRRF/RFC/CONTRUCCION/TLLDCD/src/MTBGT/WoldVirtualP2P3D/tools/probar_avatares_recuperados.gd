extends SceneTree
## Prueba de recuperación de avatares: carga las 24 plazas del carrusel y
## verifica que cada una instancia con mallas reales (MeshInstance3D).

func _init() -> void:
	var turnos := load("res://gdscrip/Turnos.gd")
	var rutas: Array = turnos.AVATARES
	var fallos := 0
	for i in rutas.size():
		var ps := load(rutas[i]) as PackedScene
		if ps == null:
			print("[FALLO] ", turnos.NOMBRES[i], " no carga: ", rutas[i])
			fallos += 1
			continue
		var nodo := ps.instantiate()
		var mallas := nodo.find_children("*", "MeshInstance3D", true, false)
		if mallas.is_empty():
			print("[FALLO] ", turnos.NOMBRES[i], " sin MeshInstance3D")
			fallos += 1
		else:
			print("[OK] ", turnos.NOMBRES[i], " mallas=", mallas.size())
		nodo.free()
	print("RESULTADO: ", rutas.size() - fallos, "/", rutas.size(), " fallos=", fallos)
	quit(1 if fallos > 0 else 0)