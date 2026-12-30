class_name IslandGrid
extends RefCounted
## [ES] Geometría compartida del reparto de islas del metaverso.
##      Índice 0 al norte, 1 al este, 2 al oeste, 3 al sur; a partir del cuarto
##      se repite en anillos crecientes alrededor de la Isla Única LucIA.
## [EN] Shared geometry for metaverse island placement.
##      Index 0 north, 1 east, 2 west, 3 south; from index 4 onwards the pattern
##      repeats in growing rings around the LucIA single island.

const ISLAS_POR_ANILLO: int = 4


## [ES] Anillo de reparto al que pertenece el índice (0 = primer anillo).
## [EN] Placement ring for the given index (0 = first ring).
static func anillo(indice: int) -> int:
	return floori(float(maxi(indice, 0)) / float(ISLAS_POR_ANILLO))


## [ES] Posición cardinal dentro del anillo (0..3).
## [EN] Cardinal slot inside the ring (0..3).
static func slot(indice: int) -> int:
	return posmod(maxi(indice, 0), ISLAS_POR_ANILLO)


## [ES] Centro plano (XZ) de la isla para un tamaño de chunk dado.
## [EN] Flat XZ center of the island for a given chunk size.
static func centro(indice: int, tamano_chunk: float) -> Vector2:
	var radio: float = float(anillo(indice) + 1) * maxf(tamano_chunk, 0.0)
	match slot(indice):
		0:
			return Vector2(0.0, -radio)
		1:
			return Vector2(radio, 0.0)
		2:
			return Vector2(-radio, 0.0)
		_:
			return Vector2(0.0, radio)


## [ES] Centro 3D de la isla sobre el plano Y=0.
## [EN] 3D center of the island on the Y=0 plane.
static func centro_mundo(indice: int, tamano_chunk: float) -> Vector3:
	var c: Vector2 = centro(indice, tamano_chunk)
	return Vector3(c.x, 0.0, c.y)
