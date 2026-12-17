class_name IslandNodeFactory
extends RefCounted
## [ES] Fábrica de nodos 3D de una isla y su océano a partir de las plantillas
##      de la escena. Conserva las capas de colisión de la plantilla para
##      reactivarlas en cada copia sin interrogar a la escena en cada spawn.
## [EN] Factory for an island and its ocean 3D nodes from the scene templates.
##      It keeps the template collision layers so each duplicate can restore
##      them without querying the scene on every spawn.

var _plantilla_isla: Node3D = null
var _plantilla_oceano: Node3D = null
var _capas_colision: Array[Dictionary] = []


## [ES] Configura la fábrica y desactiva la colisión de la plantilla oculta.
## [EN] Configures the factory and disables collision on the hidden template.
func configurar(plantilla_isla: Node3D, plantilla_oceano: Node3D) -> void:
	if plantilla_isla == null or plantilla_oceano == null:
		return
	_plantilla_isla = plantilla_isla
	_plantilla_oceano = plantilla_oceano
	_capas_colision = _capturar_capas(plantilla_isla)
	for capa in _capas_colision:
		var ruta: NodePath = capa.get("ruta", NodePath())
		var cuerpo: CollisionObject3D = plantilla_isla.get_node_or_null(ruta) as CollisionObject3D
		if cuerpo != null:
			cuerpo.collision_layer = 0
			cuerpo.collision_mask = 0


## [ES] Crea una isla y su océano en ``padre``, ya posicionados en ``centro``.
##      Devuelve un diccionario con ``isla`` y ``oceano``, o vacío si falla.
## [EN] Creates an island and its ocean under ``padre`` at ``centro``.
##      Returns a dictionary with ``isla`` and ``oceano``, or empty on failure.
func crear(indice: int, padre: Node3D, centro: Vector2) -> Dictionary:
	if padre == null or _plantilla_isla == null or _plantilla_oceano == null:
		return {}
	var isla: Node3D = _plantilla_isla.duplicate() as Node3D
	if isla == null:
		return {}
	isla.show()
	padre.add_child(isla)
	isla.position.x += centro.x
	isla.position.z += centro.y
	_reactivar_colision(isla)
	var oceano: Node3D = _plantilla_oceano.duplicate() as Node3D
	if oceano == null:
		isla.queue_free()
		return {}
	oceano.show()
	padre.add_child(oceano)
	oceano.position.x += centro.x
	oceano.position.z += centro.y
	return {"indice": indice, "isla": isla, "oceano": oceano}


## [ES] Crea el agua compartida de la Isla Única LucIA si aún no existe.
## [EN] Creates the shared water of the LucIA single island when missing.
func crear_oceano_dao(padre: Node3D) -> Node3D:
	if padre == null or _plantilla_oceano == null:
		return null
	if padre.get_node_or_null("OceanoDAO") != null:
		return null
	var oceano: Node3D = _plantilla_oceano.duplicate() as Node3D
	if oceano == null:
		return null
	oceano.name = "OceanoDAO"
	oceano.position = Vector3.ZERO
	oceano.show()
	padre.add_child(oceano)
	return oceano


func _capturar_capas(raiz: Node, base: Node = null) -> Array[Dictionary]:
	if base == null:
		base = raiz
	var salida: Array[Dictionary] = []
	for hijo in raiz.get_children():
		if hijo is CollisionObject3D:
			var cuerpo: CollisionObject3D = hijo as CollisionObject3D
			salida.append({
				"ruta": base.get_path_to(hijo),
				"capa": cuerpo.collision_layer,
				"mascara": cuerpo.collision_mask,
			})
		salida.append_array(_capturar_capas(hijo, base))
	return salida


func _reactivar_colision(raiz: Node) -> void:
	for capa in _capas_colision:
		var ruta: NodePath = capa.get("ruta", NodePath())
		var cuerpo: CollisionObject3D = raiz.get_node_or_null(ruta) as CollisionObject3D
		if cuerpo != null:
			cuerpo.collision_layer = int(capa.get("capa", 0))
			cuerpo.collision_mask = int(capa.get("mascara", 0))
