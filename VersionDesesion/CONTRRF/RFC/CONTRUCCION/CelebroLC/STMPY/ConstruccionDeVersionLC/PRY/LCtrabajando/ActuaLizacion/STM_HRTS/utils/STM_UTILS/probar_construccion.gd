extends SceneTree
## Prueba headless del sistema de construccion: terreno editable, prims y
## registro en Construccion. No abre red: los RPC se validan solo por tipos.

const Terreno := preload("res://gdscrip/TerrenoEditable.gd")
const Prims := preload("res://gdscrip/Prims.gd")
const VoxelSuave := preload("res://gdscrip/VoxelSuave.gd")
const Construccion := preload("res://gdscrip/Construccion.gd")

## El glTF de la isla no viaja en el árbol de trabajo (se importa desde el
## paquete del juego), así que la prueba fabrica la misma forma en memoria:
## meseta central, costa y fondo, con la escala ~100 del chunk real.
const MEDIDA_ISLA := 0.72
const PASO_ISLA := 0.02
const ESCALA_ISLA := 100.0

var _ok := 0
var _fallos := 0
var _contexto := ""


class StubChunk:
	extends Node3D
	var island_owners := {}
	var my_own_index := -1
	var _mi_uuid := ""


class AvatarFalso:
	extends CharacterBody3D
	var control_avatar := true


func _initialize() -> void:
	_correr()


func _correr() -> void:
	# El árbol debe estar activo para que los nodos tengan transform global.
	await process_frame
	_probar_terreno()
	_probar_aislamiento()
	_probar_color_mover()
	_probar_prims()
	_probar_voxel()
	_probar_construccion()
	print("RESULTADO CONSTRUCCION: %d OK, %d FALLOS" % [_ok, _fallos])
	quit(0 if _fallos == 0 else 1)


func _check(condicion: bool, mensaje: String) -> void:
	if condicion:
		_ok += 1
	else:
		_fallos += 1
		push_error("[FALLO] %s -> %s" % [_contexto, mensaje])
		print("[FALLO] %s -> %s" % [_contexto, mensaje])


## Altura local de la isla sintética: meseta a 0,52 hasta r=0,42, caída suave
## hasta 0,50 en r=0,55 y playa sumergida hasta 0,30 en r=1,15.
func _altura_isla(x: float, z: float) -> float:
	var r := Vector2(x, z).length()
	if r <= 0.42:
		return 0.52
	if r <= 0.55:
		return lerpf(0.52, 0.50, (r - 0.42) / 0.13)
	return lerpf(0.50, 0.30, clampf((r - 0.55) / 0.60, 0.0, 1.0))


func _malla_isla() -> ArrayMesh:
	var n := int(round(MEDIDA_ISLA * 2.0 / PASO_ISLA)) + 1
	var verts := PackedVector3Array()
	var normales := PackedVector3Array()
	verts.resize(n * n)
	normales.resize(n * n)
	for iz in n:
		for ix in n:
			var x := -MEDIDA_ISLA + float(ix) * PASO_ISLA
			var z := -MEDIDA_ISLA + float(iz) * PASO_ISLA
			var i := iz * n + ix
			verts[i] = Vector3(x, _altura_isla(x, z), z)
			normales[i] = Vector3.UP
	var indices := PackedInt32Array()
	indices.resize((n - 1) * (n - 1) * 6)
	var k := 0
	for iz in n - 1:
		for ix in n - 1:
			var a := iz * n + ix
			var b := a + 1
			var c := a + n
			var d := c + 1
			indices[k] = a
			indices[k + 1] = c
			indices[k + 2] = b
			indices[k + 3] = b
			indices[k + 4] = c
			indices[k + 5] = d
			k += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normales
	arrays[Mesh.ARRAY_INDEX] = indices
	var malla := ArrayMesh.new()
	malla.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return malla


## Colisión trimesh con la misma geometría que la malla sintética.
func _forma_isla(malla: ArrayMesh) -> ConcavePolygonShape3D:
	var arrays := malla.surface_get_arrays(0)
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var caras := PackedVector3Array()
	caras.resize(indices.size())
	for i in indices.size():
		caras[i] = verts[indices[i]]
	var forma := ConcavePolygonShape3D.new()
	forma.set_faces(caras)
	return forma


func _instancia_isla() -> Node3D:
	var raiz := Node3D.new()
	raiz.name = "ISLA3DCHUNK"
	raiz.scale = Vector3.ONE * ESCALA_ISLA
	var malla := MeshInstance3D.new()
	malla.name = "isla3D"
	malla.mesh = _malla_isla()
	malla.material_override = StandardMaterial3D.new()
	raiz.add_child(malla)
	var cuerpo := StaticBody3D.new()
	cuerpo.name = "StaticBody3D"
	var colision := CollisionShape3D.new()
	colision.name = "CollisionShape3D"
	colision.shape = _forma_isla(malla.mesh as ArrayMesh)
	cuerpo.add_child(colision)
	malla.add_child(cuerpo)
	root.add_child(raiz)
	return raiz


## Índice del vértice más cercano a una posición local XZ.
func _indice_cerca(t, lx: float, lz: float) -> int:
	var mejor := 0
	var mejor_d := 1e20
	for i in t.vertices.size():
		var d := Vector2(t.vertices[i].x - lx, t.vertices[i].z - lz).length()
		if d < mejor_d:
			mejor_d = d
			mejor = i
	return mejor


func _altura_cerca(t, lx: float, lz: float) -> float:
	return t.vertices[_indice_cerca(t, lx, lz)].y


## Altura media en un anillo local XZ (la plataforma lejos del montículo).
func _media_anillo(t, r0: float, r1: float) -> float:
	var suma := 0.0
	var n := 0
	for v in t.vertices:
		var r := Vector2(v.x, v.z).length()
		if r >= r0 and r <= r1:
			suma += v.y
			n += 1
	return suma / float(n) if n > 0 else 0.0


## Centro X del exceso de altura sobre `umbral` en una ventana local.
func _centroide_exceso(t, umbral: float, banda_x: float, banda_z: float) -> float:
	var suma := 0.0
	var peso := 0.0
	for v in t.vertices:
		if absf(v.x) > banda_x or absf(v.z) > banda_z:
			continue
		var exceso: float = float(v.y) - umbral
		if exceso <= 0.0:
			continue
		suma += v.x * exceso
		peso += exceso
	return suma / peso if peso > 0.0 else 0.0


## Altura media dentro de una caja local XZ.
func _media_caja(t, x0: float, x1: float, z0: float, z1: float) -> float:
	var suma := 0.0
	var n := 0
	for v in t.vertices:
		if v.x >= x0 and v.x <= x1 and v.z >= z0 and v.z <= z1:
			suma += v.y
			n += 1
	return suma / float(n) if n > 0 else 0.0


## Compara colores con la tolerancia de una cuantización RGBA8.
func _color_cerca(a: Color, b: Color) -> bool:
	var margen := 1.01 / 255.0
	return (absf(a.r - b.r) <= margen and absf(a.g - b.g) <= margen
			and absf(a.b - b.b) <= margen and absf(a.a - b.a) <= margen)


func _probar_terreno() -> void:
	_contexto = "terreno"
	var isla := _instancia_isla()
	var malla_original := isla.get_node("isla3D") as MeshInstance3D
	var cuerpo_original := malla_original.get_node("StaticBody3D") as StaticBody3D
	var col_original := cuerpo_original.get_node("CollisionShape3D") as CollisionShape3D
	var forma_original := col_original.shape
	var t := Terreno.new()
	_check(t.configurar(isla, 0), "configurar() acepta la malla de la isla")
	_check(t.vertices.size() > 1000, "la malla tiene vertices (%d)" % t.vertices.size())
	_check(t.indices.size() % 3 == 0, "los indices forman triangulos")
	_check(t.forma != null, "la colision trimesh quedo disponible")
	_check(t.forma != forma_original, "la colision se duplico por isla")
	_check(t.normales.size() == t.vertices.size(), "hay una normal por vertice")
	_check(t.material != null, "la malla conserva su material (%s)" % t.material)
	var ymax := -1e20
	for v in t.vertices:
		ymax = maxf(ymax, v.y)
	_check(ymax <= Terreno.ALTURA_MAX + 0.0001, "la malla base cabe en ALTURA_MAX")

	# Un vertice concreto se mueve al aplicar el pincel en su posicion mundial.
	var objetivo := t.vertices.size() / 2
	var antes := t.vertices[objetivo].y
	var mundo := t.malla.to_global(t.vertices[objetivo])
	var t0 := Time.get_ticks_usec()
	var afectados := t.aplicar_pincel(mundo, 6.0, 2.0, 0.05, 0)
	var ms := (Time.get_ticks_usec() - t0) / 1000.0
	print("[terreno] pincel: %d vertices afectados en %.2f ms" % [afectados, ms])
	_check(afectados > 0, "subir afecta a vertices cercanos")
	_check(t.vertices[objetivo].y > antes, "subir aumenta la altura del vertice")

	var tope := 0.0
	for i in 80:
		t.aplicar_pincel(mundo, 6.0, 4.0, 0.05, 0)
	for v in t.vertices:
		tope = maxf(tope, v.y)
	_check(tope <= Terreno.ALTURA_MAX + 0.0001, "subir no supera ALTURA_MAX (%.4f)" % tope)

	for i in 60:
		t.aplicar_pincel(mundo, 6.0, 4.0, 0.05, 1)
	var suelo := 1e20
	for v in t.vertices:
		suelo = minf(suelo, v.y)
	_check(suelo >= Terreno.ALTURA_MIN - 0.0001, "bajar no baja de ALTURA_MIN (%.4f)" % suelo)

	_check(t.aplicar_pincel(mundo, 6.0, 2.0, 0.05, 2) > 0, "suavizar modifica vertices")
	_check(t.aplicar_pincel(mundo, 6.0, 2.0, 0.05, 3) > 0, "aplanar modifica vertices")

	# Mover: el montículo viaja en la dirección del arrastre y deja hueco detrás.
	var isla_m := _instancia_isla()
	var tm := Terreno.new()
	_check(tm.configurar(isla_m, 2), "configurar() prepara la isla para mover")
	var cima := tm.malla.to_global(Vector3(0.0, _altura_cerca(tm, 0.0, 0.0), 0.0))
	var plataforma := _media_anillo(tm, 0.30, 0.45)
	for i in 30:
		tm.aplicar_pincel(cima, 10.0, 4.0, 0.05, Terreno.SUBIR)
	var umbral := plataforma + 0.01
	var centro_antes := _centroide_exceso(tm, umbral, 0.2, 0.2)
	var origen_antes := _media_caja(tm, -0.05, 0.0, -0.05, 0.05)
	_check(tm.aplicar_pincel(cima, 16.0, 4.0, 0.05, Terreno.MOVER) == 0,
			"mover sin arrastre no cambia nada")
	for i in 30:
		tm.aplicar_pincel(cima, 16.0, 4.0, 0.05, Terreno.MOVER, Vector3(0.5, 0.0, 0.0))
	var centro_despues := _centroide_exceso(tm, umbral, 0.2, 0.2)
	var origen_despues := _media_caja(tm, -0.05, 0.0, -0.05, 0.05)
	print("[mover] plataforma=%.4f umbral=%.4f centro %.4f -> %.4f origen %.4f -> %.4f"
			% [plataforma, umbral, centro_antes, centro_despues, origen_antes, origen_despues])
	_check(centro_despues > centro_antes + 0.02,
			"mover desplaza el montículo hacia +X (%.4f -> %.4f)" % [centro_antes, centro_despues])
	_check(origen_despues < origen_antes - 0.01,
			"mover vacía la posición original (%.4f -> %.4f)" % [origen_antes, origen_despues])
	for i in 60:
		tm.aplicar_pincel(cima, 16.0, 4.0, 0.05, Terreno.MOVER, Vector3(2.0, 0.0, 0.0))
	var tope_mover := -1e20
	var suelo_mover := 1e20
	for v in tm.vertices:
		tope_mover = maxf(tope_mover, v.y)
		suelo_mover = minf(suelo_mover, v.y)
	_check(tope_mover <= Terreno.ALTURA_MAX + 0.0001 and suelo_mover >= Terreno.ALTURA_MIN - 0.0001,
			"mover respeta los límites de altura (%.3f..%.3f)" % [suelo_mover, tope_mover])

	# Playa: aplana el borde costero a ~1 m sobre el agua y lo tiñe de arena.
	_check(absf(t.nivel_agua - Terreno.NIVEL_AGUA_DEFECTO) < 0.001,
			"sin océano se usa el nivel de agua por defecto (%.4f)" % t.nivel_agua)
	var costa := _indice_cerca(t, 0.50, 0.0)
	var costa_mundo := t.malla.to_global(t.vertices[costa])
	var objetivo_playa: float = t.nivel_agua + Terreno.MARGEN_PLAYA_M / t.escala
	for i in 60:
		t.aplicar_pincel(costa_mundo, 14.0, 4.0, 0.05, Terreno.PLAYA)
	_check(absf(t.vertices[costa].y - objetivo_playa) < 0.01,
			"playa aplana a agua+1 m (%.4f vs %.4f)" % [t.vertices[costa].y, objetivo_playa])
	_check(_color_cerca(t.colores[costa], Terreno.COLOR_PLAYA),
			"playa tiñe de arena (%s)" % t.colores[costa].to_html(true))

	# Rugosidad: relieve determinista por índice de vértice, idéntico en cada
	# peer porque no viaja estado por la red.
