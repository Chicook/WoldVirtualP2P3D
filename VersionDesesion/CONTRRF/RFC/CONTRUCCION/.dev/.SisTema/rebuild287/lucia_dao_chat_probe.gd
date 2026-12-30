extends SceneTree

const DIR = "E:/WoldVirtualP2P3D/VersionDesesion/CONTRRF/RFC/CONTRUCCION/.dev/rebuild287/"

func _initialize() -> void:
	call_deferred("_probar")

func _probar() -> void:
	var alta = load("res://lucia3D/IslaUnicaLucIA/ONBOARDING/OnboardingDAO.tscn").instantiate()
	root.add_child(alta)
	current_scene = alta
	var limite := Time.get_ticks_msec() + 120000
	while alta.get_node_or_null("ChatLucIADAO") == null and Time.get_ticks_msec() < limite:
		await process_frame
	var chat = alta.get_node_or_null("ChatLucIADAO")
	if chat == null:
		print("[LUCIA-DAO] No aparece chat; regreso=", alta.get("_regreso"), " fase=", alta.fase_actual())
		quit(1)
		return
	var actor = alta.get("_lucia")
	var jugador = alta.get("_jugador")
	var camara := root.get_camera_3d()
	var correcto: bool = chat.personaje == actor and chat.get_node_or_null("lucIA_BASE") == null and chat.get_node_or_null("Camera3D") == null and chat.get_node_or_null("Oficina") == null
	alta.get("_hud").get_node("BotonHablarLucIA").pressed.emit()
	correcto = correcto and chat.get_node("UI").visible and not jugador.is_processing_input() and root.get_camera_3d() == camara
	limite = Time.get_ticks_msec() + 20000
	while not chat.get("_esta_listo") and Time.get_ticks_msec() < limite:
		await process_frame
	if not chat.get("_esta_listo"):
		print("[LUCIA-DAO] Cerebro no disponible")
		quit(1)
		return
	var voz_pcm := false
	for consulta in ["Hola LucIA, responde en una frase breve: ¿quién eres?", "¿Puedes ayudarme en la DAO? Responde en una frase breve."]:
		chat.call("_al_enviar_texto", consulta)
		limite = Time.get_ticks_msec() + 180000
		while chat.get("_enviando") and Time.get_ticks_msec() < limite:
			var flujo = chat.reproductor.stream
			if flujo is AudioStreamWAV and flujo.data.size() > 0:
				voz_pcm = true
			await process_frame
		var respuesta: String = chat.get("_holo_respuesta")
		print("[LUCIA-DAO] Respuesta=", respuesta, " completo=", not chat.get("_enviando"))
		correcto = correcto and not respuesta.is_empty() and not chat.get("_enviando")
	var cartel: Control = chat.get("_holograma")
	correcto = correcto and cartel.visible and not chat.salida.visible and chat.get("_holo_texto").text.contains(chat.get("_holo_respuesta"))
	var centro: Vector3 = actor.obtener_aabb_mundo().get_center()
	camara.global_position = centro + Vector3(0, 0.5, 5.5)
	camara.look_at(centro + Vector3(0.75, 0, 0))
	await process_frame
	var lucia_pantalla := camara.unproject_position(centro)
	var lateral := cartel.position.x - lucia_pantalla.x
	print("[LUCIA-CARTEL] visible=", cartel.visible, " salida_2d=", chat.salida.visible, " lateral_px=", lateral, " texto=", chat.get("_holo_texto").text.length())
	correcto = correcto and lateral > 20.0 and cartel.size.x <= 320.0 and cartel.size.y <= 210.0
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(DIR + "lucia_dao_second_life_compacto.png")
	var tecla := InputEventKey.new()
	tecla.keycode = KEY_ESCAPE
	tecla.pressed = true
	Input.parse_input_event(tecla)
	await process_frame
	correcto = correcto and not chat.get_node("UI").visible and jugador.is_processing_input() and jugador.is_physics_processing() and root.get_camera_3d() == camara
	tecla = InputEventKey.new()
	tecla.keycode = KEY_T
	tecla.pressed = true
	Input.parse_input_event(tecla)
	await process_frame
	correcto = correcto and chat.get_node("UI").visible and not jugador.is_processing_input()
	print("[LUCIA-DAO] Mismo actor/cámara, botón, dos turnos, Escape/T=", correcto, " voz_pcm=", voz_pcm)
	quit(0 if correcto else 1)
