extends SceneTree

func _initialize() -> void:
	call_deferred("_probar")

func _probar() -> void:
	var alta = load("res://lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.tscn").instantiate()
	alta.autoprueba = OS.get_cmdline_user_args().has("--completo")
	root.add_child(alta)
	current_scene = alta
	if alta.autoprueba:
		var limite_alta := Time.get_ticks_msec() + 480_000
		var fases: Array[StringName] = []
		while current_scene == alta and Time.get_ticks_msec() < limite_alta:
			var fase: StringName = alta.fase_actual()
			if not fase.is_empty() and not fases.has(fase):
				fases.append(fase)
				print("[DAO-FASE] ", fase)
				if DisplayServer.get_name() != "headless":
					await RenderingServer.frame_post_draw
					root.get_texture().get_image().save_png("E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/conexion_completo_" + str(fase) + ".png")
			await process_frame
		var completo: bool = current_scene != alta and fases.has(&"nick") and fases.has(&"carrusel") and fases.has(&"editor")
		if current_scene != alta:
			await create_timer(8.0).timeout
			completo = completo and current_scene.get("_carrusel") == null and current_scene.get("_mundo") != null
			if DisplayServer.get_name() != "headless":
				await RenderingServer.frame_post_draw
				root.get_texture().get_image().save_png("E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/conexion_completo_isla.png")
		print("[DAO-COMPLETO] isla=", current_scene != alta, " fases=", fases, " resultado=", completo)
		quit(0 if completo else 1)
		return
	await create_timer(3.0).timeout
	var regreso: bool = OS.get_cmdline_user_args().has("--regreso")
	var interior = alta.get("_interior")
	var asamblea = interior.get_node_or_null("AsambleaDAO")
	var correcto: bool = (asamblea != null) == regreso
	if regreso:
		correcto = correcto and not interior.get_node("CarruselDAO").visible
		correcto = correcto and not interior.get_node("ZonaPersonalizacion").visible
		correcto = correcto and alta.fase_actual() == &"asamblea"
		interior.configurar_asamblea()
		correcto = correcto and interior.find_children("AsambleaDAO", "Node3D", false, false).size() == 1
	print("[DAO-PRUEBA] regreso=", regreso, " muebles=", asamblea != null, " fase=", alta.fase_actual(), " resultado=", correcto)
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/dao_" + ("asamblea" if regreso else "alta") + ".png")
	if OS.get_cmdline_user_args().has("--portal"):
		alta.autoprueba = true
		alta.call("_al_cruzar_portal")
		var limite := Time.get_ticks_msec() + 60_000
		while current_scene == alta and Time.get_ticks_msec() < limite:
			await process_frame
		await create_timer(8.0).timeout
		var boot = current_scene
		var mundo = boot.get("_mundo") if boot != alta else null
		correcto = correcto and mundo != null and boot.get("_carrusel") == null and not boot.get("_iniciar_en_dao")
		print("[DAO-PORTAL] mundo=", mundo != null, " sin_selector=", boot.get("_carrusel") == null, " resultado=", correcto)
		if DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/dao_isla.png")
	else:
		alta.queue_free()
		await process_frame
	quit(0 if correcto else 1)
