extends SceneTree
## Prueba visual del modo construcción: esculpe el terreno de la isla con las
## cuatro herramientas y reza/edita prims, capturando antes y después.
##
## Uso: python -m STM_HRTS ejecutar capturar_construccion
## Salida: CONSTRUCCION_DIR o user://capturas_construccion (PNG + log).
## Necesita ventana (save_png). No escribe en user://construccion: termina las
## pinceladas sin llamar a _terminar_pincel y limpia _sucio antes de cerrar.

const MUNDO := "res://ESCENAS/sceneOPTM/constructor/chunk3DBLOCK/ISLA3Dblock.tscn"
const CIELO := "res://gdshader/cielo_isla_env.tres"
const Prims := preload("res://gdscrip/Prims.gd")
const Terreno := preload("res://gdscrip/TerrenoEditable.gd")
const VoxelSuave := preload("res://gdscrip/VoxelSuave.gd")

var _ok := 0
var _fallos := 0
var _salida := ""
var _mundo: Node = null
var _c: Node = null
var _t = null
var _cam: Camera3D = null
var _objetivo := Vector3.ZERO


func _initialize() -> void:
	_correr()


func _correr() -> void:
	await process_frame
	_salida = OS.get_environment("CONSTRUCCION_DIR")
	if _salida.is_empty():
		_salida = OS.get_user_data_dir().path_join("capturas_construccion")
	DirAccess.make_dir_recursive_absolute(_salida)

	_mundo = (load(MUNDO) as PackedScene).instantiate()
	get_root().add_child(_mundo)
	get_root().size = Vector2i(1280, 720)

	# El mundo jugable recibe luz y cielo desde Boot; aquí se replican para la
	# captura y se oculta el avatar para no tapar el terreno.
	var avatar := _mundo.get_node_or_null("USERBASE")
	if avatar != null:
		avatar.visible = false
	# El explorador de islas no interviene en la prueba y taparía los prims.
	var explorador := _mundo.get_node_or_null("TeleportPanel")
	if explorador != null:
		explorador.visible = false
	var cielo := WorldEnvironment.new()
	cielo.environment = load(CIELO)
	_mundo.add_child(cielo)
	var sol := DirectionalLight3D.new()
	sol.rotation_degrees = Vector3(-58.0, -38.0, 0.0)
	sol.light_energy = 1.15
	sol.shadow_enabled = true
	_mundo.add_child(sol)

	_c = _mundo.get_node_or_null("Constructor")
	for i in 240:
		if _c != null and _c._terrenos.has(0):
			break
		await process_frame
		await physics_frame
	if _c == null or not _c._terrenos.has(0):
		print("FALLO no se registró el terreno de la isla 0")
		quit(1)
		return
	_t = _c._terrenos[0]
	print("ISLA vértices=", _t.vertices.size(), " escala=", _t.escala)

	# La isla se genera a ~200 m; la meseta central queda a y local ~0.5.
	_objetivo = _t.malla.to_global(Vector3(0.0, _altura_local(0.0, 0.0), 0.0))
	_cam = Camera3D.new()
	_cam.fov = 55.0
	_cam.far = 3000.0
	_mundo.add_child(_cam)
	_cam.global_position = _objetivo + Vector3(78.0, 62.0, 108.0)
	_cam.look_at(_objetivo, Vector3.UP)
	_cam.current = true

	# El bucle propio guarda cada 2 s y reconstruye colisión; la prueba la
	# controla a mano y evita escribir en user://construccion.
	_c.set_process(false)
	_c._activar_modo(true)
	_c._refrescar_estado_ui()
	await _apuntar(_objetivo)
	_c._actualizar_mira()
	await _capturar("00_isla_antes.png")

	var h0: float = _altura_local(0.0, 0.0) * _t.escala
	print("ALTURA base=%.2f m (local %.4f)" % [h0, _altura_local(0.0, 0.0)])
	_estadisticas("base")

	# ---------------------------------------------------------------- subir
	await _fijar_radio_fuerza(24.0, 4.0)
	await _pincel(1, 40, _objetivo)
	var h_subir: float = _altura_local(0.0, 0.0) * _t.escala
	_check(h_subir - h0 > 3.0, "subir eleva el terreno: %+.2f m" % (h_subir - h0))
	_estadisticas("subir")
	await _capturar("01_subir.png")

	# ---------------------------------------------------------------- bajar
	await _restaurar_base()
	await _pincel(2, 40, _objetivo)
	var h_bajar: float = _altura_local(0.0, 0.0) * _t.escala
	_check(h0 - h_bajar > 3.0, "bajar hunde el terreno: %+.2f m" % (h_bajar - h0))
	_estadisticas("bajar")
	await _capturar("02_bajar.png")

	# ------------------------------------------------------------- suavizar
	await _restaurar_base()
	await _fijar_radio_fuerza(8.0, 4.0)
	await _pincel(1, 30, _objetivo)
	var pico_antes: float = _altura_local(0.0, 0.0) * _t.escala
	_estadisticas("pico antes de suavizar")
	await _capturar("03a_antes_suavizar.png")
	await _fijar_radio_fuerza(24.0, 4.0)
	await _pincel(3, 40, _objetivo)
	var pico_despues: float = _altura_local(0.0, 0.0) * _t.escala
	_check(pico_despues < pico_antes - 0.5,
			"suavizar rebaja el pico: %.2f -> %.2f m" % [pico_antes, pico_despues])
	_estadisticas("suavizar")
	await _capturar("03_suavizar.png")

	# -------------------------------------------------------------- aplanar
	await _restaurar_base()
	await _fijar_radio_fuerza(10.0, 4.0)
	await _pincel(1, 30, _objetivo)
	var pico_local := _altura_local(0.0, 0.0)
	var cima: Vector3 = _t.malla.to_global(Vector3(0.0, pico_local, 0.0))
	var dispersion_antes := _dispersion(0.12)
	_estadisticas("antes de aplanar")
	await _capturar("04a_antes_aplanar.png")
	await _fijar_radio_fuerza(24.0, 4.0)
	await _pincel(4, 50, cima)
	var dispersion_despues := _dispersion(0.12)
	_check(dispersion_despues < dispersion_antes * 0.6,
			"aplanar reduce el desnivel del disco: %.2f -> %.2f m"
			% [dispersion_antes * _t.escala, dispersion_despues * _t.escala])
	_estadisticas("aplanar")
	await _capturar("04_aplanar.png")

	# ---------------------------------------------------------------- mover
	await _restaurar_base()
	var origen_base := _media_caja(-0.05, 0.0, -0.05, 0.05)
	await _fijar_radio_fuerza(8.0, 4.0)
	await _pincel(1, 40, _objetivo)
	var plataforma := _media_anillo(0.30, 0.45)
	var umbral := plataforma + 0.01
	var centro_antes := _centroide_exceso(umbral)
	var origen_antes := _media_caja(-0.05, 0.0, -0.05, 0.05)
	print("MATERIAL isla: %s (shader de terreno: %s)" % [
		_t.material.get_class(), _t.material.shader != null])
	print("MOVER montículo: plataforma=%.4f, centro x=%.2f m"
			% [plataforma, centro_antes * _t.escala])
	_cam.global_position = _objetivo + Vector3(-14.0, 26.0, 38.0)
	_cam.look_at(_objetivo + Vector3(10.0, 0.0, 0.0), Vector3.UP)
	await _capturar("08a_antes_mover.png")
	await _fijar_radio_fuerza(20.0, 4.0)
	await _pincel_mover(12, _objetivo, 0.6)
	var centro_despues := _centroide_exceso(umbral)
	var origen_despues := _media_caja(-0.05, 0.0, -0.05, 0.05)
	var levantado := origen_antes - origen_base
	var retirado := origen_antes - origen_despues
	_check((centro_despues - centro_antes) * _t.escala > 1.5,
			"mover desplaza el montículo %.2f m hacia +X"
			% ((centro_despues - centro_antes) * _t.escala))
	_check(levantado > 0.004,
			"mover parte de un montículo levantado (%.1f cm)"
			% (levantado * _t.escala * 100.0))
	_check(retirado >= maxf(0.002, levantado * 0.6),
			"mover vacía la posición original (%.3f -> %.3f, base %.3f)"
			% [origen_antes, origen_despues, origen_base])
	print("MOVER resultado: centro x=%.2f m, origen=%.3f"
			% [centro_despues * _t.escala, origen_despues])
	await _capturar("08_mover.png")

	# ---------------------------------------------------------------- playa
	await _restaurar_base()
	await _fijar_radio_fuerza(14.0, 4.0)
	var costa := _indice_cerca(0.50, 0.0)
	var costa_mundo: Vector3 = _t.malla.to_global(_t.vertices[costa])
	_cam.global_position = costa_mundo + Vector3(-32.0, 22.0, 26.0)
	_cam.look_at(costa_mundo + Vector3(10.0, 0.0, 0.0), Vector3.UP)
	await _capturar("09a_antes_playa.png")
	for i in 60:
		_t.aplicar_pincel(costa_mundo, _c._radio, _c._fuerza, 0.05, Terreno.PLAYA)
	_t.actualizar_colision()
	_c._sucio.clear()
	_c._colision_pendiente.clear()
	var esperado: float = _t.nivel_agua + Terreno.MARGEN_PLAYA_M / _t.escala
	var y_costa: float = _t.vertices[costa].y
	var color_costa: Color = _t.colores[costa]
	_check(absf(y_costa - esperado) < 0.01,
			"playa aplana a agua+1 m (%.3f vs %.3f)" % [y_costa, esperado])
	_check(_color_cerca(color_costa, Terreno.COLOR_PLAYA),
			"playa tiñe de arena (%s)" % color_costa.to_html(true))
	print("PLAYA costa: nivel agua=%.3f, altura=%.3f, esperado=%.3f, color=%s"
			% [_t.nivel_agua, y_costa, esperado, color_costa.to_html(true)])
	await process_frame
	await physics_frame
	await _capturar("09_playa.png")
	_cam.global_position = costa_mundo + Vector3(-10.0, 42.0, 28.0)
	_cam.look_at(costa_mundo + Vector3(8.0, 0.0, 0.0), Vector3.UP)
	await _capturar("09b_playa_aerea.png")

	# -------------------------------------------- mover conserva el color
	await _restaurar_base()
	await _fijar_radio_fuerza(14.0, 4.0)
	# Playa en la costa y un montículo encima: la arena queda en la tierra que
	# se va a desplazar. Si Mover no arrastrara el color, se quedaría atrás.
	var arena_costa := _indice_cerca(0.50, 0.0)
	var arena_mundo: Vector3 = _t.malla.to_global(_t.vertices[arena_costa])
	for i in 60:
		_t.aplicar_pincel(arena_mundo, 14.0, 4.0, 0.05, Terreno.PLAYA)
	for i in 20:
		_t.aplicar_pincel(arena_mundo, 8.0, 4.0, 0.05, Terreno.SUBIR)
	_t.actualizar_colision()
	_c._sucio.clear()
	_c._colision_pendiente.clear()
	var arena_x0 := _centroide_arena()
	var masa0 := _masa_arena()
	_cam.global_position = arena_mundo + Vector3(-34.0, 24.0, 30.0)
	_cam.look_at(arena_mundo + Vector3(6.0, 0.0, 0.0), Vector3.UP)
	await _capturar("11a_antes_mover_color.png")
	await _fijar_radio_fuerza(20.0, 4.0)
	for i in 40:
		_t.aplicar_pincel(arena_mundo, 20.0, 4.0, 0.05, Terreno.MOVER, Vector3(0.5, 0.0, 0.0))
	_t.actualizar_colision()
	_c._sucio.clear()
	_c._colision_pendiente.clear()
	var arena_x1 := _centroide_arena()
	var masa1 := _masa_arena()
	_check((arena_x1 - arena_x0) * _t.escala > 2.0,
			"mover arrastra la arena %.2f m" % ((arena_x1 - arena_x0) * _t.escala))
	_check(absf(masa1 - masa0) < masa0 * 0.25,
			"mover conserva la máscara de arena (%.0f -> %.0f)" % [masa0, masa1])
	var alfa_movida := _max_alfa_cerca(arena_x1)
	_check(alfa_movida > 0.5, "la tierra movida sigue siendo arena (alfa %.2f)" % alfa_movida)
	print("MOVER COLOR arena x=%.2f -> %.2f m, masa %.0f -> %.0f"
			% [arena_x0 * _t.escala, arena_x1 * _t.escala, masa0, masa1])
	var foco: Vector3 = _t.malla.to_global(Vector3(arena_x1, _t.vertices[arena_costa].y, 0.0))
	_cam.global_position = foco + Vector3(-9.0, 11.0, 17.0)
	_cam.look_at(foco, Vector3.UP)
	await _capturar("11_mover_color.png")

	# ---------------------------------------------------------------- prims
	await _restaurar_base()
	await _fijar_radio_fuerza(24.0, 4.0)
	var tipos := ["cubo", "esfera", "cilindro", "cono", "toro"]
	for i in tipos.size():
		var tipo: String = tipos[i]
		var esc := Prims.tamano_por_defecto(tipo)
		var x_m := -8.0 + 4.0 * i
		var h_m: float = _altura_local(x_m / _t.escala, 0.0) * _t.escala
		_c._rez_con_datos(0, tipo, Vector3(x_m, h_m + esc.y * 0.5, 0.0),
				Vector3(0.0, 15.0, 0.0), esc, Prims.COLORES[i + 1])
	await process_frame
	_check(int(_c._prims[0].size()) == 5, "se rezan los 5 tipos de prim")
	var nodos_ok := true
	for id in [1, 2, 3, 4, 5]:
		if not _c._nodos[0].has(id):
			nodos_ok = false
	_check(nodos_ok, "cada prim tiene su nodo en la isla")
	_c._sucio.clear()
	_c._colision_pendiente.clear()

	_cam.global_position = _objetivo + Vector3(78.0, 62.0, 108.0)
	_cam.look_at(_objetivo, Vector3.UP)
	await _capturar("05_prims_amplia.png")

	var centro_prims: Vector3 = _t.malla.to_global(Vector3(0.0, _altura_local(0.0, 0.0), 0.0))
	_cam.global_position = centro_prims + Vector3(0.0, 10.0, 27.0)
	_cam.look_at(centro_prims + Vector3(0.0, 1.0, 0.0), Vector3.UP)
	await _capturar("06_prims_detalle.png")

	# ------------------------------------------------------- editar un prim
	_c._seleccionar(_c._nodos[0][1])
	_check(_c._sel_id == 1, "el cubo queda seleccionado para editar")
	_c._aplicar_escala(4.0)
	_c._aplicar_color(Prims.COLORES[1])
	var esc_cubo: Vector3 = _c._prims[0][1]["escala"]
	_check(esc_cubo.is_equal_approx(Vector3(4.0, 4.0, 4.0)),
			"escalar deja el cubo a 4 m por eje")
	_check((_c._prims[0][1]["color"] as Color).to_html(true)
			== Prims.COLORES[1].to_html(true), "el color se aplica al cubo")
	await process_frame
	await _capturar("07_prim_editado.png")
	_c._seleccionar(null)

	await _probar_voxel_visual()

	# --------------------------------------------------- aislamiento por isla
	# Una segunda isla como las que crea ChunkManager: duplicado de la plantilla
	# oculta, con otra isla y otro dueño.
	var plantilla := _mundo.get_node_or_null("ISLA3DCHUNK") as Node3D
	var isla_ajena := plantilla.duplicate() as Node3D
	isla_ajena.name = "IslaAjena"
	var centro_ajeno: Vector2 = _mundo._centro_isla(1)
