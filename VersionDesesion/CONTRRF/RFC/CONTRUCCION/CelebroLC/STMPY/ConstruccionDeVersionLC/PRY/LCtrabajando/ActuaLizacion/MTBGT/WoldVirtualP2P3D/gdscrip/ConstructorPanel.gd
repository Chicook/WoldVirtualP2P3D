extends CanvasLayer
## Panel de construcción (terreno + prims). Solo emite intenciones; la lógica
## y la red viven en Construccion.gd.

signal alternar_solicitado
signal salir_solicitado
signal herramienta_cambiada(herramienta: int)
signal radio_cambiada(metros: float)
signal fuerza_cambiada(metros: float)
signal rez_solicitado(tipo: String)
signal terreno_solicitado(forma: String)
signal duplicar_solicitado
signal borrar_solicitado
signal color_solicitado(color: Color)
signal escala_solicitada(metros: float)
signal snap_cambiada(activo: bool)
signal snap_paso_cambiada(metros: float)
signal eje_escala_cambiada(eje: int)
signal deshacer_solicitado
signal deshacer_paso_solicitado
signal rehacer_paso_solicitado
signal inventario_guardado_solicitado
signal inventario_mostrado
signal forma_solicitada(params: Dictionary)
signal gizmo_modo_cambiada(modo: int)
signal propiedades_solicitadas(props: Dictionary)

const Prims = preload("res://gdscrip/Prims.gd")
const VoxelSuave = preload("res://gdscrip/VoxelSuave.gd")
const PrimGeometria = preload("res://gdscrip/PrimGeometria.gd")
const HERRAMIENTAS := ["Seleccionar", "Subir", "Bajar", "Suavizar", "Aplanar", "Mover",
		"Playa", "Rugosidad", "Revertir"]
const AYUDAS_HERRAMIENTA := [
	"Selecciona objetos (clic)",
	"Levanta el terreno",
	"Hunde el terreno",
	"Redondea el relieve",
	"Aplana a la altura del clic",
	"Arrastra: desplaza el montículo en la dirección del ratón",
	"Aplana a ~1 m sobre el agua y tiñe de arena",
	"Rompe la superficie con un relieve irregular",
	"Devuelve la zona hacia su forma original",
]

var _panel: PanelContainer = null
var _scroll: ScrollContainer = null
var _tabs: TabContainer = null
var _lista_actual: VBoxContainer = null
var _lista_guardado: VBoxContainer = null
var _btn_deshacer: Button = null
var _btn_deshacer_paso: Button = null
var _btn_rehacer_paso: Button = null
var _btn_inventario: Button = null
var _dialogo_deshacer: ConfirmationDialog = null
var _btn_abrir: Button = null
var _lbl_isla: Label = null
var _lbl_estado: Label = null
var _lbl_seleccion: Label = null
var _slider_radio: HSlider = null
var _slider_fuerza: HSlider = null
var _slider_escala: HSlider = null
var _slider_snap_paso: HSlider = null
var _snap: CheckButton = null
var _eje_escala: OptionButton = null
var _tipo: OptionButton = null
var _forma_voxel: OptionButton = null
var _btn_terreno: Button = null
var _grupo: ButtonGroup = null
var _botones_herr: Array[Button] = []
var _valores := {} # HSlider -> Label con el valor formateado
var _sliders_forma := {} # clave -> HSlider
var _etiquetas_forma := {} # clave -> Label
var _forma_actual := {}
var _nombre_edit: LineEdit = null
var _chk_phantom: CheckButton = null
var _chk_temporal: CheckButton = null
var _abierto := false
var _herramienta := 0


func _ready() -> void:
	layer = 110
	_construir()
	visible = true
	_panel.visible = false


func esta_abierto() -> bool:
	return _abierto


func abrir(activo: bool) -> void:
	_abierto = activo
	_panel.visible = activo
	_btn_abrir.text = "Cerrar construcción" if activo else "Construcción (B)"


func herramienta() -> int:
	return _herramienta


func radio() -> float:
	return _slider_radio.value if _slider_radio != null else 8.0


func fuerza() -> float:
	return _slider_fuerza.value if _slider_fuerza != null else 1.0


func escala_objetivo() -> float:
	return _slider_escala.value if _slider_escala != null else 2.0


func tipo() -> String:
	if _tipo == null or _tipo.selected < 0:
		return "cubo"
	return Prims.TIPOS[_tipo.selected]


func forma_voxel() -> String:
	if _forma_voxel == null or _forma_voxel.selected < 0:
		return "isla"
	return VoxelSuave.FORMAS[_forma_voxel.selected]


## Refleja el tamaño real del objeto seleccionado en el deslizador.
func set_escala_ui(valor: float) -> void:
	if _slider_escala == null:
		return
	_slider_escala.set_value_no_signal(valor)
	if _valores.has(_slider_escala):
		(_valores[_slider_escala] as Label).text = _formato(valor)


func snap_activo() -> bool:
	return _snap.button_pressed if _snap != null else true


## Eje que cambia el deslizador «Tamaño»: 0 uniforme, 1 X, 2 Y, 3 Z.
func eje_escala() -> int:
	return _eje_escala.selected if _eje_escala != null else 0


## Estado de los botones de paso: deshacer/rehacer de la isla activa.
func set_historial(puede_deshacer: bool, puede_rehacer: bool) -> void:
	if _btn_deshacer_paso != null:
		_btn_deshacer_paso.disabled = not puede_deshacer
	if _btn_rehacer_paso != null:
		_btn_rehacer_paso.disabled = not puede_rehacer


func set_isla(texto: String, editable: bool) -> void:
	if _lbl_isla == null:
		return
	_lbl_isla.text = texto
	_lbl_isla.modulate = Color(0.72, 1.0, 0.85) if editable else Color(1.0, 0.75, 0.55)


func set_estado(texto: String) -> void:
	if _lbl_estado != null:
		_lbl_estado.text = texto


func set_seleccion(texto: String) -> void:
	if _lbl_seleccion != null:
		_lbl_seleccion.text = texto


func _construir() -> void:
	var estilo := StyleBoxFlat.new()
	estilo.bg_color = Color(0.03, 0.06, 0.10, 0.94)
	estilo.border_color = Color(0.18, 0.72, 0.85, 0.85)
	estilo.set_border_width_all(2)
	estilo.set_corner_radius_all(8)
	estilo.content_margin_left = 12.0
	estilo.content_margin_right = 12.0
	estilo.content_margin_top = 10.0
	estilo.content_margin_bottom = 10.0

	_btn_abrir = Button.new()
	_btn_abrir.text = "Construcción (B)"
	_btn_abrir.focus_mode = Control.FOCUS_NONE
	# Debajo de la barra del explorador de islas (que ocupa todo el ancho).
	_btn_abrir.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_btn_abrir.offset_left = -205.0
	_btn_abrir.offset_top = 54.0
	_btn_abrir.offset_right = -10.0
	_btn_abrir.offset_bottom = 90.0
	_btn_abrir.tooltip_text = "Editar terreno y construir objetos (B)"
	_btn_abrir.pressed.connect(func(): alternar_solicitado.emit())
	add_child(_btn_abrir)

	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", estilo)
	_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_panel.offset_left = -362.0
	_panel.offset_top = 96.0
	_panel.offset_right = -10.0
	_panel.offset_bottom = 682.0
	add_child(_panel)

	_tabs = TabContainer.new()
	_tabs.custom_minimum_size = Vector2(336, 570)
	_tabs.tab_changed.connect(_on_tab_cambiada)
	_panel.add_child(_tabs)

	var scroll := ScrollContainer.new()
	scroll.name = "Construir"
	scroll.custom_minimum_size = Vector2(320, 540)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_tabs.add_child(scroll)
	_scroll = scroll

	var caja := VBoxContainer.new()
	caja.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	caja.add_theme_constant_override("separation", 6)
	scroll.add_child(caja)

	caja.add_child(_etiqueta("CONSTRUCCIÓN", 18, Color(0.55, 0.92, 1.0)))
	_lbl_isla = _etiqueta("Isla —", 14, Color(0.85, 0.9, 1.0))
	caja.add_child(_lbl_isla)
	_lbl_estado = _etiqueta("", 12, Color(0.6, 0.78, 0.9))
	_lbl_estado.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caja.add_child(_lbl_estado)
	caja.add_child(HSeparator.new())

	caja.add_child(_etiqueta("TERRENO", 14, Color(0.45, 0.9, 0.8)))
	var rejilla_herr := GridContainer.new()
	rejilla_herr.columns = 4
	rejilla_herr.add_theme_constant_override("h_separation", 3)
	rejilla_herr.add_theme_constant_override("v_separation", 3)
	_grupo = ButtonGroup.new()
	for i in HERRAMIENTAS.size():
		var b := Button.new()
		b.text = HERRAMIENTAS[i]
		b.toggle_mode = true
		b.button_group = _grupo
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(72, 26)
		b.add_theme_font_size_override("font_size", 11)
		b.tooltip_text = AYUDAS_HERRAMIENTA[i]
		b.pressed.connect(_on_herramienta.bind(i))
		rejilla_herr.add_child(b)
		_botones_herr.append(b)
	caja.add_child(rejilla_herr)
	_botones_herr[0].button_pressed = true

	_slider_radio = _deslizador(caja, "Radio", 2.0, 30.0, 1.0, 8.0, _on_radio)
	_slider_fuerza = _deslizador(caja, "Fuerza", 0.2, 4.0, 0.1, 1.2, _on_fuerza)

	var pista := _etiqueta("Arrastra con clic izquierdo sobre tu isla para esculpir. Mover empuja el montículo en la dirección del arrastre; Playa aplana la costa a ~1 m sobre el agua y la tiñe de arena.", 11, Color(0.55, 0.65, 0.75))
	pista.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caja.add_child(pista)

	var fila_hist := HBoxContainer.new()
	fila_hist.add_theme_constant_override("separation", 6)
	_btn_deshacer_paso = _boton("Deshacer")
	_btn_deshacer_paso.tooltip_text = "Deshace el último trazo u objeto creado (Ctrl+Z)"
	_btn_deshacer_paso.disabled = true
	_btn_deshacer_paso.pressed.connect(func(): deshacer_paso_solicitado.emit())
	fila_hist.add_child(_btn_deshacer_paso)
	_btn_rehacer_paso = _boton("Rehacer")
	_btn_rehacer_paso.tooltip_text = "Rehace el último paso deshecho (Ctrl+Y)"
	_btn_rehacer_paso.disabled = true
	_btn_rehacer_paso.pressed.connect(func(): rehacer_paso_solicitado.emit())
	fila_hist.add_child(_btn_rehacer_paso)
	caja.add_child(fila_hist)

	_btn_deshacer = _boton("Deshacer isla")
	_btn_deshacer.tooltip_text = "Deja la isla como recién exportada: borra el relieve esculpido y todos los objetos"
	_btn_deshacer.add_theme_color_override("font_color", Color(1.0, 0.72, 0.62))
	_btn_deshacer.pressed.connect(_on_deshacer)
	caja.add_child(_btn_deshacer)
	caja.add_child(HSeparator.new())

	caja.add_child(_etiqueta("TERRENO VOXEL", 14, Color(0.45, 0.9, 0.8)))
	var fila_voxel := HBoxContainer.new()
	fila_voxel.add_theme_constant_override("separation", 6)
	_forma_voxel = OptionButton.new()
	_forma_voxel.focus_mode = Control.FOCUS_NONE
	_forma_voxel.tooltip_text = "Forma del relieve suave que se va a generar"
	for f in VoxelSuave.FORMAS:
		_forma_voxel.add_item(VoxelSuave.NOMBRES[f])
	_forma_voxel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	fila_voxel.add_child(_forma_voxel)
	_btn_terreno = _boton("Crear terreno")
	_btn_terreno.tooltip_text = "Genera una elevación de malla suave dentro de la tierra firme"
	_btn_terreno.pressed.connect(func(): terreno_solicitado.emit(forma_voxel()))
	fila_voxel.add_child(_btn_terreno)
	caja.add_child(fila_voxel)
	var pista_voxel := _etiqueta("La elevación se recorta al contorno de la isla. Si nace junto a la orilla, la arena avanza lo justo para tocar el agua.", 11, Color(0.55, 0.65, 0.75))
	pista_voxel.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caja.add_child(pista_voxel)
	caja.add_child(HSeparator.new())

	caja.add_child(_etiqueta("OBJETOS", 14, Color(0.45, 0.9, 0.8)))
	var fila_rez := HBoxContainer.new()
	fila_rez.add_theme_constant_override("separation", 6)
	_tipo = OptionButton.new()
	_tipo.focus_mode = Control.FOCUS_NONE
