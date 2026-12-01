class_name MejoraVisualAvatar
extends RefCounted
## Mejora PBR Forward+ no destructiva para los avatares existentes (AVH1..4, AVMJ1..4 y VRM).
## Aplica Subsurface Scattering (piel), Clearcoat (ojos) y Anisotropy/Rim (cabello)
## sobre StandardMaterial3D sin modificar los archivos .glb/.tscn originales.

const CLAVES_PIEL: PackedStringArray = ["skin", "body", "face", "head", "piel", "cara", "cuerpo"]
const CLAVES_OJOS: PackedStringArray = ["eye", "cornea", "iris", "ojo", "pupil"]
const CLAVES_PELO: PackedStringArray = ["hair", "pelo", "cabello", "bangs", "ponytail"]


static func aplicar(modelo: Node3D) -> int:
	if modelo == null or modelo.has_meta("pbr_forward_aplicado"):
		return 0

	var modificados: int = 0
	for nodo: Node in modelo.find_children("*", "MeshInstance3D", true, false):
		var malla: MeshInstance3D = nodo as MeshInstance3D
		if malla == null or malla.mesh == null:
			continue
		var nombre_malla: String = malla.name.to_lower()
		var total_sup: int = malla.mesh.get_surface_count()
		for i: int in range(total_sup):
			var mat: Material = malla.get_active_material(i)
			if not (mat is StandardMaterial3D):
				continue
			var std: StandardMaterial3D = (mat as StandardMaterial3D).duplicate() as StandardMaterial3D
			var clave: String = (std.resource_name + " " + nombre_malla).to_lower()
			if _coincide(clave, CLAVES_OJOS):
				std.clearcoat_enabled = true
				std.clearcoat = 0.9
				std.clearcoat_roughness = 0.08
				std.roughness = minf(std.roughness, 0.14)
				malla.set_surface_override_material(i, std)
				modificados += 1
			elif _coincide(clave, CLAVES_PELO):
				std.anisotropy_enabled = true
				std.anisotropy = 0.35
				std.rim_enabled = true
				std.rim = 0.25
				std.rim_tint = 0.5
				malla.set_surface_override_material(i, std)
				modificados += 1
			elif _coincide(clave, CLAVES_PIEL):
				std.subsurf_scatter_enabled = true
				std.subsurf_scatter_strength = 0.28
				std.subsurf_scatter_skin_mode = true
				std.rim_enabled = true
				std.rim = 0.12
				std.rim_tint = 0.45
				malla.set_surface_override_material(i, std)
				modificados += 1

	modelo.set_meta("pbr_forward_aplicado", true)
	return modificados


static func _coincide(texto: String, claves: PackedStringArray) -> bool:
	for c: String in claves:
		if texto.contains(c):
			return true
	return false
