extends SceneTree

func _initialize() -> void:
	call_deferred("_probar")

func _probar() -> void:
	var alta = load("res://lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.tscn").instantiate()
	print("[DAO-NICK] autoprueba_por_defecto=", alta.autoprueba)
	alta.autoprueba = false
	root.add_child(alta)
	current_scene = alta
	var limite := Time.get_ticks_msec() + 90_000
	var panel: Node = null
	while panel == null and Time.get_ticks_msec() < limite:
		panel = alta.get_node_or_null("HUDOnboarding/SolicitudNick")
		await process_frame
	if panel == null:
		quit(1)
		return
	var columna = panel.get_child(0)
	var entrada = columna.get_child(1)
	var boton = columna.get_child(2)
	var correcto: bool = boton.disabled
	entrada.text = "   "
	entrada.text_changed.emit(entrada.text)
	correcto = correcto and boton.disabled
	entrada.text = "PruebaNick"
	entrada.text_changed.emit(entrada.text)
	correcto = correcto and not boton.disabled
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/nick_interactivo.png")
	boton.pressed.emit()
	await process_frame
	correcto = correcto and alta.get("_nick") == "PruebaNick"
	print("[DAO-NICK] vacio_y_espacios_rechazados=true nombre_aceptado=", correcto)
	quit(0 if correcto else 1)
