extends Node3D
## Vista preliminar 2.9.3: oficina de LucIA, alta simple y presencia compartida.

const SERVER_NAME := "WoldVirtualP2P3D.Servidor.exe"
const POLL_SECONDS := 2.0

var _http: HTTPRequest
var _timer: Timer
var _ipc_timer: Timer
var _purpose := ""
var _busy := false
var _stage := "nick"
var _nick := ""
var _avatar := "Ciudadano"
var _token := ""
var _member_id := ""
var _base_url := "http://127.0.0.1:8765"
var _server_pid := 0
var _ipc_root := ""
var _ipc_request_id := ""
var _members_world: Node3D
var _member_count_label: Label

var _panel_body: VBoxContainer
var _nick_input: LineEdit
var _url_input: LineEdit
var _notice: Label
var _connect_button: Button
var _avatar_buttons: Array[Button] = []
var _members_list: VBoxContainer
var _tunnel_label: Label
var _top_tunnel_label: Label

const C_BG := Color("071426")
const C_PANEL := Color(0.025, 0.055, 0.11, 0.94)
const C_CYAN := Color("60e7ef")
const C_MINT := Color("81f2c0")
const C_TEXT := Color("e9f7ff")
const C_MUTED := Color("9fb8cc")


func _ready() -> void:
	_build_dao_room()
	_build_interface()
	_setup_local_ipc()
	_start_local_server()
	_http = HTTPRequest.new()
	_http.timeout = 5.0
	_http.request_completed.connect(_on_request_completed)
	add_child(_http)
	_timer = Timer.new()
	_timer.wait_time = POLL_SECONDS
	_timer.timeout.connect(_poll_services)
	add_child(_timer)
	_timer.start()
	_ipc_timer = Timer.new()
	_ipc_timer.wait_time = 0.08
	_ipc_timer.timeout.connect(_poll_ipc_response)
	add_child(_ipc_timer)
	_ipc_timer.start()
	_poll_services()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_leave_dao()
		if _server_pid > 0 and OS.is_process_running(_server_pid):
			OS.kill(_server_pid)


func _start_local_server() -> void:
	var override_path := OS.get_environment("WVP_SERVER_EXE").strip_edges()
	var exe_dir := OS.get_executable_path().get_base_dir()
	var candidates := [
		override_path,
		exe_dir.path_join("Servidor").path_join(SERVER_NAME),
		exe_dir.path_join(SERVER_NAME)
	]
	for path in candidates:
		if path.is_empty() or not FileAccess.file_exists(path):
			continue
		var args := PackedStringArray(["--urls", "http://0.0.0.0:8765"])
		_server_pid = OS.create_process(path, args, false)
		if _server_pid > 0:
			print("[Visor] Servidor local iniciado (pid=%d)." % _server_pid)
		else:
			push_warning("[Visor] No se pudo iniciar el servidor local: " + path)
		return
	print("[Visor] No hay un servidor junto al visor; se usará el que ya esté activo en localhost.")


func _setup_local_ipc() -> void:
	_ipc_root = OS.get_environment("WVP_IPC_DIR").strip_edges()
	if _ipc_root.is_empty():
		_ipc_root = ProjectSettings.globalize_path("user://wvp-ipc")
		OS.set_environment("WVP_IPC_DIR", _ipc_root)
	DirAccess.make_dir_recursive_absolute(_ipc_root.path_join("requests"))
	DirAccess.make_dir_recursive_absolute(_ipc_root.path_join("responses"))


func _build_dao_room() -> void:
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("071426")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("658cac")
	env.ambient_light_energy = 0.7
	environment.environment = env
	add_child(environment)

	var camera := Camera3D.new()
	camera.position = Vector3(0, 2.4, 8.7)
	camera.fov = 48
	add_child(camera)
	camera.look_at(Vector3(0, 1.55, 0), Vector3.UP)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-43, -27, 0)
	key.light_energy = 1.35
	key.light_color = Color("c9f8ff")
	add_child(key)
	var fill := OmniLight3D.new()
	fill.position = Vector3(0, 3.3, -1.8)
	fill.light_color = C_CYAN
	fill.light_energy = 2.2
	fill.omni_range = 9
	add_child(fill)

	_box(Vector3(24, 0.3, 24), Vector3(0, -0.18, 0), Color("101d37"))
	_box(Vector3(17, 6.5, 0.28), Vector3(0, 3.1, -5.4), Color("0b1932"))
	_box(Vector3(0.28, 6.5, 11), Vector3(-8.5, 3.1, 0), Color("0d1b35"))
	_box(Vector3(0.28, 6.5, 11), Vector3(8.5, 3.1, 0), Color("0d1b35"))
	for x in [-6.9, -3.45, 3.45, 6.9]:
		_box(Vector3(0.06, 4.8, 0.08), Vector3(x, 3.1, -5.18), Color("47bdcf"), true)
		_box(Vector3(0.1, 0.08, 0.12), Vector3(x, 5.62, -5.16), C_CYAN, true)

	# Plataforma de recepción y mostrador de LucIA.
	_box(Vector3(5.7, 0.18, 1.65), Vector3(0, 0.9, -1.15), Color("17304c"))
	_box(Vector3(5.9, 0.12, 1.78), Vector3(0, 1.04, -1.15), Color("3a637c"), true)
	_box(Vector3(5.3, 0.82, 0.17), Vector3(0, 0.55, -0.47), Color("162740"))
	_box(Vector3(4.6, 0.035, 0.04), Vector3(0, 0.91, -0.365), C_CYAN, true)
	for x in [-7.5, 7.5]:
		_box(Vector3(0.42, 5.4, 0.42), Vector3(x, 2.6, -3.0), Color("183c57"))

	# LucIA: figura de bienvenida estilizada para esta previsualización de conexión.
	var lucia := Node3D.new()
	lucia.position = Vector3(0, 1.16, -2.15)
	add_child(lucia)
	var cuerpo := CapsuleMesh.new()
	cuerpo.radius = 0.29
	cuerpo.height = 1.1
	_mesh(lucia, cuerpo, Vector3(0, 0.72, 0), Color("e8f5f7"))
	var cabeza := SphereMesh.new()
	cabeza.radius = 0.235
	cabeza.height = 0.47
	_mesh(lucia, cabeza, Vector3(0, 1.42, 0), Color("e8c9b9"))
	var pelo := SphereMesh.new()
	pelo.radius = 0.25
	pelo.height = 0.42
	_mesh(lucia, pelo, Vector3(0, 1.52, -0.025), Color("25334d"))
	var pelo_cubierta := SphereMesh.new()
	pelo_cubierta.radius = 0.205
	pelo_cubierta.height = 0.3
	_mesh(lucia, pelo_cubierta, Vector3(0, 1.57, 0.09), Color("e8c9b9"))
	_mesh(lucia, cuerpo, Vector3(-0.37, 0.72, 0), Color("e8f5f7"))
	var etiqueta := Label3D.new()
	etiqueta.text = "LUCÍA · ANFITRIONA"
	etiqueta.font_size = 40
	etiqueta.pixel_size = 0.005
	etiqueta.modulate = C_MINT
	etiqueta.position = Vector3(0, 2.0, 0)
	etiqueta.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lucia.add_child(etiqueta)

	# Emblema circular de la DAO en la pared posterior.
	var aro := TorusMesh.new()
	aro.inner_radius = 0.055
	aro.outer_radius = 1.25
	var placa := MeshInstance3D.new()
	placa.mesh = aro
	placa.position = Vector3(0, 4.05, -5.14)
	placa.material_override = _material(C_CYAN, true)
	add_child(placa)
	var emblema := Label3D.new()
	emblema.text = "DAO"
	emblema.font_size = 110
	emblema.pixel_size = 0.006
	emblema.modulate = C_CYAN
	emblema.position = Vector3(0, 4.02, -5.0)
	emblema.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(emblema)
	_members_world = Node3D.new()
	_members_world.name = "ParticipantesDAO"
	add_child(_members_world)


func _build_interface() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(root)

	var top := Label.new()
	top.text = "WOLD VIRTUAL  ·  DAO DE LUCÍA"
	top.position = Vector2(34, 18)
	top.add_theme_font_size_override("font_size", 17)
	top.add_theme_color_override("font_color", C_CYAN)
	root.add_child(top)

	_top_tunnel_label = Label.new()
	_top_tunnel_label.text = "🌐 Túnel efímero: Iniciando..."
	_top_tunnel_label.position = Vector2(34, 46)
	_top_tunnel_label.add_theme_font_size_override("font_size", 12)
	_top_tunnel_label.add_theme_color_override("font_color", C_MINT)
	root.add_child(_top_tunnel_label)

	var pill := Label.new()
	pill.text = "VISTA PRELIMINAR 2.9.3"
	pill.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	pill.offset_left = -270
	pill.offset_right = -34
	pill.offset_top = 22
	pill.offset_bottom = 52
	pill.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	pill.add_theme_color_override("font_color", C_MUTED)
	pill.add_theme_font_size_override("font_size", 14)
	root.add_child(pill)
	_member_count_label = Label.new()
	_member_count_label.text = "DAO · esperando participantes"
	_member_count_label.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_member_count_label.offset_left = -420
	_member_count_label.offset_right = -34
	_member_count_label.offset_top = 60
	_member_count_label.offset_bottom = 84
	_member_count_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_member_count_label.add_theme_color_override("font_color", C_MINT)
	_member_count_label.add_theme_font_size_override("font_size", 14)
	root.add_child(_member_count_label)

	var panel := PanelContainer.new()
	panel.position = Vector2(36, 82)
	panel.custom_minimum_size = Vector2(440, 0)
	panel.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	panel.offset_left = 36
	panel.offset_right = 476
	panel.offset_top = 82
	panel.offset_bottom = -34
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = C_PANEL
	panel_style.border_color = Color(0.24, 0.76, 0.86, 0.86)
	panel_style.set_border_width_all(1)
	panel_style.set_corner_radius_all(16)
	panel_style.content_margin_left = 24
	panel_style.content_margin_right = 24
	panel_style.content_margin_top = 20
	panel_style.content_margin_bottom = 20
	panel.add_theme_stylebox_override("panel", panel_style)
	root.add_child(panel)
	_panel_body = VBoxContainer.new()
	_panel_body.add_theme_constant_override("separation", 10)
	panel.add_child(_panel_body)
	_render_stage()


func _render_stage() -> void:
	for child in _panel_body.get_children():
		child.queue_free()
	_avatar_buttons.clear()
	_members_list = null
	_tunnel_label = null
	_connect_button = null

	var eyebrow := _label("SEDE FIJA · 0, 0, 0", 12, C_CYAN)
	_panel_body.add_child(eyebrow)
	var title := _label("Lucía te recibe en la DAO", 27, C_TEXT)
	_panel_body.add_child(title)
	var description := _label("Vista enfocada en conectar participantes y volver juntos a la sede.", 14, C_MUTED)
	description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_panel_body.add_child(description)
	_panel_body.add_child(_separator())

	_notice = _label("Iniciando los módulos locales…", 13, C_MINT)
	_notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_notice.custom_minimum_size.y = 38
	_panel_body.add_child(_notice)

	if _stage == "nick":
		_panel_body.add_child(_label("1 · ¿Cómo te llamas en el metaverso?", 15, C_TEXT))
		_nick_input = _line_edit(_nick, "Escribe tu nick")
		_nick_input.text_submitted.connect(func(_t): _on_conectar_directo())
		_panel_body.add_child(_nick_input)
		_panel_body.add_child(_label("Dirección de Lucía (localhost para el anfitrión)", 12, C_MUTED))
		_url_input = _line_edit(_base_url, "http://127.0.0.1:8765")
		_url_input.text_submitted.connect(func(_t): _on_conectar_directo())
		_panel_body.add_child(_url_input)
		_connect_button = _button("🏛 CONECTAR A LA DAO", _on_conectar_directo, true)
		_panel_body.add_child(_connect_button)
		_panel_body.add_child(_upcoming_row())
