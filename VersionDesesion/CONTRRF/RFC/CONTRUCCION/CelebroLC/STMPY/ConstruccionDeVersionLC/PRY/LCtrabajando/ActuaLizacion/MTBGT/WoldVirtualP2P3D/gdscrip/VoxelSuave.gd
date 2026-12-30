extends RefCounted
## Terreno voxel suave para el modo construcción.
##
## Adapta la idea de Voxel Tools (Zylann): un campo de distancias (SDF) se
## convierte en malla con surface nets, de modo que la superficie es orgánica y
## continua en vez de una pila de cubos. No se usa el addon nativo: su
## GDExtension pesa ~54 MB y el visor standalone empaqueta el motor oficial, así
## que la extracción se hace aquí en GDScript y el estado viaja como parámetros
## pequeños (forma, semilla, radio, altura) que cada peer regenera igual.
##
## Convención: distancia negativa dentro del sólido, positiva fuera.

const FORMAS := ["isla", "meseta", "arco", "cordillera"]
const NOMBRES := {
	"isla": "Isla",
	"meseta": "Meseta",
	"arco": "Arco",
	"cordillera": "Cordillera",
}

const DETALLE_MIN := 16
const DETALLE_MAX := 44
const DETALLE_DEFECTO := 30
const RADIO_MIN := 2.2
const RADIO_MAX := 30.0
const ALTURA_MAX := 30.0
const BORDE_MIN := 3.6
const FONDO_DEFECTO := 0.8
## Hueco entre el borde natural de la forma y el recorte duro lateral: así el
## ruido nunca llega a la pared del recorte y el contorno queda limpio.
const MARGEN_BORDE := 1.2
## Cuánto puede avanzar el terreno sobre el agua. Solo se usa al crear una
## playa: lo justo para que la arena toque la orilla, nunca para invadir el mar.
const MARGEN_MAR := 0.8

var _prm := {}
var _forma := "isla"
var _radio := 8.0
var _alto := 6.0
var _fondo := FONDO_DEFECTO
var _borde := 10.0
var _playa := 0.0
var _semilla := 0
var _amp := 0.4

var _nx := 0
var _ny := 0
var _nz := 0
var _celda := 0.5
var _cx := 0.0
var _cy := 0.0
var _cz := 0.0
var _dens := PackedFloat32Array()

const _ESQUINAS := [
	Vector3i(0, 0, 0), Vector3i(1, 0, 0), Vector3i(0, 1, 0), Vector3i(1, 1, 0),
	Vector3i(0, 0, 1), Vector3i(1, 0, 1), Vector3i(0, 1, 1), Vector3i(1, 1, 1),
]
const _ARISTAS := [
	[0, 1], [2, 3], [4, 5], [6, 7],
	[0, 2], [1, 3], [4, 6], [5, 7],
	[0, 4], [1, 5], [2, 6], [3, 7],
]


static func params_por_defecto(forma: String) -> Dictionary:
	var f := forma if FORMAS.has(forma) else "isla"
	var radio := 8.0
	var altura := 6.0
	var detalle := DETALLE_DEFECTO
	match f:
		"meseta":
			radio = 7.0
			altura = 5.0
		"arco":
			radio = 7.5
			altura = 9.0
			detalle = 32
		"cordillera":
			radio = 10.0
			altura = 7.0
			detalle = 34
	return {
		"forma": f,
		"semilla": randi(),
		"radio": radio,
		"altura": altura,
		"fondo": FONDO_DEFECTO,
		"detalle": detalle,
		"borde": radio + MARGEN_BORDE + 0.4,
		"playa": 0.0,
	}


static func normalizar_params(d: Dictionary) -> Dictionary:
	var forma := str(d.get("forma", "isla"))
	if not FORMAS.has(forma):
		forma = "isla"
	var radio := clampf(float(d.get("radio", 8.0)), RADIO_MIN, RADIO_MAX)
	var altura := clampf(float(d.get("altura", 6.0)), 1.0, ALTURA_MAX)
	var fondo := clampf(float(d.get("fondo", FONDO_DEFECTO)), 0.2, 4.0)
	var detalle := clampi(int(d.get("detalle", DETALLE_DEFECTO)), DETALLE_MIN, DETALLE_MAX)
	# El borde duro siempre deja sitio al ruido; si el llamante manda menos, se
	# sube en vez de recortar la forma.
	var borde := clampf(float(d.get("borde", radio + MARGEN_BORDE)), radio + 0.9, radio + 14.0)
	var playa := clampf(float(d.get("playa", 0.0)), 0.0, 1.2)
	return {
		"forma": forma,
		"semilla": int(d.get("semilla", 0)),
		"radio": radio,
		"altura": altura,
		"fondo": fondo,
		"detalle": detalle,
		"borde": borde,
		"playa": playa,
	}


## Encaja la forma en el terreno disponible. `disponible` ya incluye, si
## procede, el margen de mar acotado por el contorno real de la isla. Sin
## `tocar_mar` la forma se queda medio metro dentro de la tierra.
static func ajustar_a_borde(d: Dictionary, disponible: float, tocar_mar := false) -> Dictionary:
	var prm := normalizar_params(d)
	var margen := 0.0 if tocar_mar else -0.5
	var borde := minf(float(prm["borde"]), disponible + margen)
	if borde < BORDE_MIN:
		return {}
	var radio := minf(float(prm["radio"]), borde - MARGEN_BORDE)
	if radio < RADIO_MIN:
		return {}
	prm["borde"] = borde
	prm["radio"] = radio
	if not tocar_mar:
		prm["playa"] = 0.0
	elif float(prm["playa"]) <= 0.02:
		prm["playa"] = 0.6
	return prm


func generar(params: Dictionary) -> ArrayMesh:
	_prm = normalizar_params(params)
	_forma = str(_prm["forma"])
	_radio = float(_prm["radio"])
	_alto = float(_prm["altura"])
	_fondo = float(_prm["fondo"])
	_borde = float(_prm["borde"])
	_playa = float(_prm["playa"])
	_semilla = int(_prm["semilla"])
	_amp = minf(0.42, 0.05 * _radio)
	_preparar_rejilla()
	_muestrear()
	return _extraer()


func _preparar_rejilla() -> void:
	var detalle := int(_prm["detalle"])
	var lado := maxf(2.0 * _borde, _alto * 1.15 + _fondo)
	_celda = lado / float(detalle)
	_nx = int(ceil((2.0 * _borde + 2.0 * _celda) / _celda)) + 1
	_ny = int(ceil((_alto * 1.15 + _fondo + 2.0 * _celda) / _celda)) + 1
	_nz = _nx
	_cx = -_borde - _celda
	_cy = -_fondo - _celda
	_cz = _cx


func _muestrear() -> void:
	_dens.resize(_nx * _ny * _nz)
	for k in _nz:
		var z := _cz + float(k) * _celda
		for j in _ny:
			var y := _cy + float(j) * _celda
			var base := (k * _ny + j) * _nx
			for i in _nx:
				_dens[base + i] = _dist(Vector3(_cx + float(i) * _celda, y, z))


func _indice(i: int, j: int, k: int) -> int:
	return (k * _ny + j) * _nx + i


func _indice_celda(i: int, j: int, k: int) -> int:
	return (k * (_ny - 1) + j) * (_nx - 1) + i


func _dist(p: Vector3) -> float:
	var d := 0.0
	match _forma:
		"meseta":
			d = _sd_meseta(p)
		"arco":
			d = _sd_arco(p)
		"cordillera":
			d = _sd_cordillera(p)
		_:
			d = _sd_isla(p)
	if _playa > 0.02:
		d = minf(d, _sd_playa(p))
	d -= _amp * _ruido(p)
	# Recortes duros: fondo plano (para enterrarlo en la isla) y contorno
	# circular. El segundo es la garantía de que la malla no sale del terreno.
	d = maxf(d, -_fondo - p.y)
	d = maxf(d, Vector2(p.x, p.z).length() - _borde)
	return d


func _sd_isla(p: Vector3) -> float:
	var centro := Vector3(0.0, _alto * 0.34, 0.0)
	var r := Vector3(_radio, _alto * 0.66, _radio)
	return _sd_elipsoide(p - centro, r)


## Faldón de arena: sube `_playa` metros hacia dentro y muere en el borde, justo
## en el nivel del mar. Solo se genera si la pieza se creó junto a la costa.
func _sd_playa(p: Vector3) -> float:
	var r := Vector2(p.x, p.z).length()
	var interior := _radio * 0.78
	var t := clampf((r - interior) / maxf(_borde - interior, 0.05), 0.0, 1.0)
	var altura := _playa * (1.0 - t * t)
	return maxf(p.y - altura, r - _borde)


func _sd_meseta(p: Vector3) -> float:
	var cy := _alto * 0.48
	var hh := _alto * 0.42
	var rr := minf(1.1, _radio * 0.16)
	var q := Vector2(Vector2(p.x, p.z).length() - _radio + rr, absf(p.y - cy) - hh + rr)
	return q.length() - rr


func _sd_arco(p: Vector3) -> float:
	var r := _radio
	var a := _alto
	var br := maxf(0.7, r * 0.16)
	var d := 1e9
	for sx in [-1.0, 1.0]:
		d = _smin(d, _sd_capsula(p,
				Vector3(sx * r * 0.58, -_fondo, 0.0),
				Vector3(sx * r * 0.58, a * 0.30, 0.0), br * 1.25), br * 1.2)
	var previo := Vector3(-r * 0.58, a * 0.28, 0.0)
	for i in range(1, 7):
		var angulo := PI * (1.0 - float(i) / 6.0)
		var punto := Vector3(cos(angulo) * r * 0.58, a * 0.28 + sin(angulo) * a * 0.62, 0.0)
		d = _smin(d, _sd_capsula(p, previo, punto, br), br * 0.9)
		previo = punto
	for sx in [-1.0, 1.0]:
		var pie := Vector3(sx * r * 0.58, a * 0.02, 0.0)
		d = _smin(d, _sd_elipsoide(p - pie, Vector3(r * 0.24, a * 0.2, r * 0.24)),
				br * 1.4)
	return d


func _sd_cordillera(p: Vector3) -> float:
	var r := _radio
	var a := _alto
	var d := _sd_elipsoide(p - Vector3(0.0, a * 0.08, 0.0),
			Vector3(r * 0.86, a * 0.24, r * 0.5))
	var picos := [
		[Vector2(-0.44, 0.08), 0.92, 0.34],
		[Vector2(-0.10, -0.12), 1.0, 0.4],
		[Vector2(0.24, 0.10), 0.82, 0.32],
		[Vector2(0.50, -0.05), 0.6, 0.26],
	]
	for pico in picos:
		var base: Vector2 = pico[0]
		var h: float = float(pico[1])
		var rr: float = float(pico[2])
		var centro := Vector3(base.x * r, a * 0.30 * h, base.y * r)
		var radios := Vector3(r * rr, a * 0.62 * h, r * rr)
		d = _smin(d, _sd_elipsoide(p - centro, radios), r * 0.18)
	return d


func _sd_elipsoide(p: Vector3, r: Vector3) -> float:
	var q := Vector3(p.x / r.x, p.y / r.y, p.z / r.z)
	var k0 := q.length()
	var k1 := Vector3(p.x / (r.x * r.x), p.y / (r.y * r.y), p.z / (r.z * r.z)).length()
	return k0 * (k0 - 1.0) / maxf(k1, 1e-6)


func _sd_capsula(p: Vector3, a: Vector3, b: Vector3, r: float) -> float:
	var pa := p - a
	var ba := b - a
	var h := clampf(pa.dot(ba) / maxf(ba.length_squared(), 1e-6), 0.0, 1.0)
	return (pa - ba * h).length() - r


func _smin(a: float, b: float, k: float) -> float:
	var h := clampf(0.5 + 0.5 * (b - a) / maxf(k, 1e-6), 0.0, 1.0)
	return lerpf(b, a, h) - k * h * (1.0 - h)


## Ruido de valor determinista: la misma semilla y posición dan el mismo
## resultado en todos los peers, sin depender de FastNoiseLite ni del motor.
func _ruido(p: Vector3) -> float:
	var n1 := _vn(p * 0.33 + Vector3(11.7, 5.3, 7.9), _semilla)
	var n2 := _vn(p * 0.78 + Vector3(2.1, 9.4, 3.6), _semilla + 101)
	return 0.68 * n1 + 0.32 * n2


