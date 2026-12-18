extends SceneTree
## Medidor temporal de R3 (se elimina tras medir): instancia InteriorDAO.tscn
## en headless y cuenta nodos de malla y materiales únicos.

var _mesh := 0
var _multi := 0
var _mats := {}


func _init() -> void:
	var escena := load("res://lucia3D/IslaUnicaLucIA/INTERIOR/InteriorDAO.tscn")
	if escena == null:
		push_error("[R3] no carga InteriorDAO.tscn")
		quit(1)
		return
	var raiz = escena.instantiate()
	get_root().add_child(raiz)
	_contar(raiz)
	print("[R3] MeshInstance3D=", _mesh, " MultiMeshInstance3D=", _multi,
			" materiales_unicos=", _mats.size())
	quit(0)


func _contar(nodo: Node) -> void:
	if nodo is MeshInstance3D:
		_mesh += 1
		if (nodo as MeshInstance3D).material_override != null:
			_mats[(nodo as MeshInstance3D).material_override.get_instance_id()] = true
	elif nodo is MultiMeshInstance3D:
		_multi += 1
		if (nodo as MultiMeshInstance3D).material_override != null:
			_mats[(nodo as MultiMeshInstance3D).material_override.get_instance_id()] = true
	for hijo in nodo.get_children():
		_contar(hijo)
