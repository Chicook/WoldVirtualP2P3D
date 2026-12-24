extends Node3D
## Sistema de construcción del metaverso: esculpido del terreno de la isla y
## rezado/edición de prims (cubo, esfera, cilindro, cono, toro).
##
## Todo el estado viaja por el mismo WebSocketMultiplayerPeer (8911) que el
## Visor C# publica a través de su túnel HTTP; no se abre ningún canal nuevo.
## El anfitrión valida la propiedad de la isla y difunde los cambios.

const Terreno := preload("res://gdscrip/TerrenoEditable.gd")
const Prims := preload("res://gdscrip/Prims.gd")
const PrimGeometria := preload("res://gdscrip/PrimGeometria.gd")
const GizmoManipulador := preload("res://gdscrip/GizmoManipulador.gd")
const VoxelSuave := preload("res://gdscrip/VoxelSuave.gd")
const PanelConstruccion := preload("res://gdscrip/ConstructorPanel.gd")
const Historial := preload("res://gdscrip/construccion/HistorialEdicion.gd")
const Inventario := preload("res://gdscrip/construccion/InventarioConstruccion.gd")
const Contorno := preload("res://gdscrip/construccion/ContornoIsla.gd")

const CARPETA := "user://construccion"
const CARPETA_INVENTARIO := "user://inventario"
const TIPO_TERRENO := 0
const TIPO_PRIMS := 1
const BLOQUE_BYTES := 6000
const RADIO_ISLA := 95.0
const PASO_PINCEL := 0.05
## Un trazo nunca avanza más de esto por tick aunque el motor dé un salto de
## fotograma: el paso del pincel es proporcional a los segundos transcurridos.
const PASO_MAXIMO := 0.1
## Cadencia de la colisión incremental mientras se esculpe (la completa se
## reconstruye al soltar el botón).
const CADENCIA_COLISION := 0.12

enum Herramienta { SELECCION, SUBIR, BAJAR, SUAVIZAR, APLANAR, MOVER, PLAYA, RUGOSIDAD, REVERTIR }

var _panel = null
var _islas := {}          # indice -> Node3D de la isla
var _terrenos := {}       # indice -> TerrenoEditable
var _contenedores := {}   # indice -> Node3D "Construccion"
var _prims := {}          # indice -> {id: datos}
var _nodos := {}          # indice -> {id: StaticBody3D}
var _siguiente := {}      # indice -> siguiente id
var _seleccionado: Node3D = null
var _sel_isla := -1
var _sel_id := -1
var _modo := false
var _herramienta := Herramienta.SELECCION
var _radio := 8.0
var _fuerza := 1.2
var _snap := true
var _snap_paso := 0.5
var _color_actual: Color = Prims.COLORES[0]
var _pincelando := false
var _pincel_isla := -1
var _pincel_antes := {}
var _ultimo_impacto := Vector3.ZERO
var _impacto_previo := Vector3.ZERO
var _mira: MeshInstance3D = null
var _resalte: MeshInstance3D = null
var _gizmo = null
var _gizmo_modo := 0
var _gizmo_eje := -1
var _gizmo_arrastrando := false
var _gizmo_inicio := {}
var _gizmo_antes := {}
var _gizmo_ultimo_envio := 0
var _recibiendo := {}
var _sucio := {}
var _colision_pendiente := {}
var _guardar_t := 0.0
var _col_t := 0.0
var _ui_t := 0.0
var _mira_t := 0.0
var _pincel_t := 0.0
var _col_parcial_t := 0.0
var _ultimo_envio_ms := 0
var _ultimo_aviso := ""
# Carpeta del inventario; las pruebas la redirigen para no tocar datos reales.
var _carpeta_inventario := CARPETA_INVENTARIO
var _historial = Historial.new()
var _inventario = Inventario.new()
var _contorno = Contorno.new()


func _ready() -> void:
	_panel = PanelConstruccion.new()
	_panel.name = "PanelConstruccion"
	add_child(_panel)
	_panel.alternar_solicitado.connect(_alternar_modo)
	_panel.salir_solicitado.connect(func(): _activar_modo(false))
	_panel.herramienta_cambiada.connect(_on_herramienta)
	_panel.radio_cambiada.connect(func(v): _radio = v)
	_panel.fuerza_cambiada.connect(func(v): _fuerza = v)
	_panel.snap_cambiada.connect(func(v): _snap = v)
	_panel.snap_paso_cambiada.connect(func(v): _snap_paso = v)
	_panel.rez_solicitado.connect(_rez)
	_panel.terreno_solicitado.connect(_crear_terreno_voxel)
	_panel.duplicar_solicitado.connect(_duplicar)
	_panel.borrar_solicitado.connect(_borrar)
	_panel.color_solicitado.connect(_aplicar_color)
	_panel.escala_solicitada.connect(_aplicar_escala)
	_panel.eje_escala_cambiada.connect(_on_eje_escala)
	_panel.forma_solicitada.connect(_aplicar_forma)
	_panel.deshacer_solicitado.connect(_deshacer_isla)
	_panel.deshacer_paso_solicitado.connect(_deshacer_paso)
	_panel.rehacer_paso_solicitado.connect(_rehacer_paso)
	_panel.inventario_guardado_solicitado.connect(_guardar_en_inventario)
	_panel.inventario_mostrado.connect(_refrescar_inventario)
	_panel.gizmo_modo_cambiada.connect(_on_gizmo_modo)
	_panel.propiedades_solicitadas.connect(_aplicar_propiedades)
	_crear_mira()
	_gizmo = GizmoManipulador.new()
	_gizmo.name = "GizmoManipulador"
	_gizmo.visible = false
	add_child(_gizmo)
	set_process(true)


func _exit_tree() -> void:
	_guardar_sucios()


# ---------------------------------------------------------------- registro

## Lo llama ChunkManager al crear cada isla (en todos los peers).
func registrar_isla(idx: int, nodo_isla: Node3D) -> void:
	if nodo_isla == null or _islas.has(idx):
		return
	# Un mismo nodo no puede representar dos islas: compartiría terreno y
	# colisión, y esculpir una modificaría la otra.
	for otro in _islas:
		if _islas[otro] == nodo_isla:
			push_warning("[Construccion] La isla %d ya estaba registrada como %s" % [idx, str(otro)])
			return
	_islas[idx] = nodo_isla
	var terreno := Terreno.new()
	if terreno.configurar(nodo_isla, idx):
		_terrenos[idx] = terreno
		if terreno.cuerpo != null:
			terreno.cuerpo.set_meta("isla", idx)
			terreno.cuerpo.set_meta("terreno_editable", true)
		print("[Construccion] Isla ", idx, " preparada: ", terreno.vertices.size(), " vértices")
	var contenedor := Node3D.new()
	contenedor.name = "Construccion"
	nodo_isla.add_child(contenedor)
	_contenedores[idx] = contenedor
	_prims[idx] = {}
	_nodos[idx] = {}
	_siguiente[idx] = 1

	var cargado := false
	if multiplayer.is_server() or _es_mi_isla(idx):
		cargado = _cargar_disco(idx)
	if not multiplayer.is_server():
		if cargado and _es_mi_isla(idx):
			_aportar_estado(idx)
		rpc_id(1, "_pedir_estado", idx)
	_cargar_escena_godot(idx)


## Guarda una copia de la escena creada en Godot dentro de los datos de la isla.
func guardar_escena_godot(idx: int, instancia: Node3D, ruta_origen: String) -> void:
	if instancia == null or idx < 0 or not _islas.has(idx):
		return
	_asegurar_carpeta()
	var escena := "user://construccion/isla_%d_godot.tscn" % idx
	var bytes := FileAccess.get_file_as_bytes(ruta_origen)
	if bytes.is_empty():
		return
	var f := FileAccess.open(escena, FileAccess.WRITE)
	if f == null:
		return
	f.store_buffer(bytes)
	f.close()
	var isla := _islas[idx] as Node3D
	var local := isla.to_local(instancia.global_position) if isla != null else instancia.position
	var datos := {
		"posicion": [local.x, local.y, local.z],
		"rotacion_y": instancia.rotation.y,
		"vacio": not _escena_tiene_contenido(instancia),
	}
	var g := FileAccess.open("user://construccion/isla_%d_godot.json" % idx, FileAccess.WRITE)
	if g != null:
		g.store_string(JSON.stringify(datos))
		g.close()
	print("[Construccion] Escena de Godot guardada en la isla ", idx)


func _escena_tiene_contenido(nodo: Node) -> bool:
	if nodo is GeometryInstance3D:
		return true
	for hijo in nodo.get_children():
		if _escena_tiene_contenido(hijo):
			return true
	return false


func _cargar_escena_godot(idx: int) -> void:
	var escena := "user://construccion/isla_%d_godot.tscn" % idx
	if not FileAccess.file_exists(escena) or not _contenedores.has(idx):
		return
	var recurso := load(escena) as PackedScene
	if recurso == null:
		return
	var instancia := recurso.instantiate()
	if instancia == null:
		return
	var marcador_vacio := false
	var meta_vacio := "user://construccion/isla_%d_godot.json" % idx
	if FileAccess.file_exists(meta_vacio):
		var leido = JSON.parse_string(FileAccess.get_file_as_string(meta_vacio))
		if typeof(leido) == TYPE_DICTIONARY:
			marcador_vacio = bool(leido.get("vacio", false))
	# Compatibilidad: si la copia de la isla quedó vacía de una versión
	# anterior, usar la última escena guardada por el editor.
	if not _escena_tiene_contenido(instancia):
		instancia.queue_free()
		if marcador_vacio:
			return
		var ultima := "user://isla_construida.tscn"
		if FileAccess.file_exists(ultima):
			var alternativa := load(ultima) as PackedScene
			if alternativa != null:
				instancia = alternativa.instantiate()
		if instancia == null or not _escena_tiene_contenido(instancia):
			if instancia != null:
				instancia.queue_free()
			return
	var contenedor := _contenedores[idx] as Node3D
	if contenedor == null:
		instancia.queue_free()
		return
	instancia.name = "ConstruccionEditorGuardada"
	instancia.add_to_group("construccion_editor")
	contenedor.add_child(instancia)
	if instancia is Node3D:
		var pos := Vector3(2.2, 0.0, 1.2)
		var rot := 0.0
		var meta := "user://construccion/isla_%d_godot.json" % idx
		if FileAccess.file_exists(meta):
			var leido = JSON.parse_string(FileAccess.get_file_as_string(meta))
			if typeof(leido) == TYPE_DICTIONARY:
				var p = leido.get("posicion", [])
				if p is Array and p.size() >= 3:
					pos = Vector3(float(p[0]), float(p[1]), float(p[2]))
				rot = float(leido.get("rotacion_y", 0.0))
		(instancia as Node3D).position = pos
		(instancia as Node3D).rotation.y = rot
	print("[Construccion] Escena de Godot restaurada en la isla ", idx)


func _cargar_disco(idx: int) -> bool:
	var cargado := false
	var terreno = _terrenos.get(idx)
	var ruta_t := _ruta_terreno(idx)
	if terreno != null and FileAccess.file_exists(ruta_t):
		var f := FileAccess.open(ruta_t, FileAccess.READ)
		if f != null:
			var datos := f.get_buffer(f.get_length())
			f.close()
			cargado = terreno.cargar(datos) or cargado
	var ruta_p := _ruta_prims(idx)
	if FileAccess.file_exists(ruta_p):
		var f2 := FileAccess.open(ruta_p, FileAccess.READ)
		if f2 != null:
			var texto := f2.get_as_text()
			f2.close()
			var leido := Prims.deserializar_isla(texto)
			if not leido.is_empty():
				_prims[idx] = leido["prims"]
				_siguiente[idx] = int(leido["siguiente"])
				for id in _prims[idx]:
					_instanciar_prim(idx, _prims[idx][id])
				cargado = true
	return cargado


func _guardar_isla(idx: int) -> bool:
	if not _puede_guardar(idx):
		return false
	_asegurar_carpeta()
	var terreno = _terrenos.get(idx)
	if terreno != null:
		var f := FileAccess.open(_ruta_terreno(idx), FileAccess.WRITE)
		if f != null:
			f.store_buffer(terreno.serializar())
			f.close()
	var texto := Prims.serializar_isla(_prims.get(idx, {}), int(_siguiente.get(idx, 1)), _uuid_dueno(idx))
	var f2 := FileAccess.open(_ruta_prims(idx), FileAccess.WRITE)
	if f2 != null:
		f2.store_string(texto)
		f2.close()
	return true


## Guarda solo lo que este peer puede escribir. Un cliente conserva sucio lo
## de otras islas para que, si asume como anfitrión, no se pierda el estado.
func _guardar_sucios() -> void:
	for idx in _sucio.keys():
		if _guardar_isla(int(idx)):
			_sucio.erase(idx)
