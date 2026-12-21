extends SceneTree

func _init() -> void:
	_recorrer("res://", 0)
	quit()

func _recorrer(dir: String, nivel: int) -> void:
	var d := DirAccess.open(dir)
	if d == null:
		return
	for f in d.get_files():
		print(dir.path_join(f))
	for sub in d.get_directories():
		_recorrer(dir.path_join(sub), nivel + 1)
